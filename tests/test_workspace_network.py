import importlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from flask import Flask
from dashboard.account_store import AccountStore
from dashboard.auth import save_auth
from dashboard.network import WorkspaceNetwork, allowed_request, load_network, private_ipv4
from dashboard.runtime import AccountRuntime


class NetworkTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.config = self.root / 'config'
        self.config.mkdir()
        self.store = AccountStore(self.config)
        for name, value in [('accounts.json', {'accounts': []}), ('settings.json', {'custom': False}), ('proxies.json', {'proxies': []})]:
            (self.config / name).write_text(json.dumps(value))
        self.auth = save_auth(self.config / 'auth.json', 'admin', 'synthetic-passphrase-123')
        self.before = {p.name: p.read_bytes() for p in self.config.iterdir()}
        self.restart = Mock()
        self.service = WorkspaceNetwork(self.store, {'enabled': False, 'address': ''}, self.restart)

    def payload(self, **values):
        result = {'enabled': True, 'address': '192.168.1.20', 'confirmation': 'WIFI', 'revision': self.service.revision()}
        result.update(values)
        return result

    def assert_existing_preserved(self):
        for name, value in self.before.items():
            self.assertEqual((self.config / name).read_bytes(), value)

    def test_default_validation_and_peer_host_filter(self):
        self.assertFalse(load_network(self.service.path)['enabled'])
        self.assertFalse(self.service.path.exists())
        for value in ('8.8.8.8', '0.0.0.0', '127.0.0.1', '::1', '169.254.1.2', 'https://example.com', '192.168.1.20:8000'):
            self.assertIsNone(private_ipv4(value))
        self.assertTrue(allowed_request('127.0.0.1', 'localhost:8000', False, ''))
        self.assertFalse(allowed_request('192.168.1.5', '192.168.1.20:8000', False, ''))
        self.assertTrue(allowed_request('192.168.1.5', '192.168.1.20:8000', True, '192.168.1.20'))
        for remote, host in [('8.8.8.8', '192.168.1.20:8000'), ('192.168.1.5', 'evil.example:8000'), ('invalid', 'localhost')]:
            self.assertFalse(allowed_request(remote, host, True, '192.168.1.20'))
        self.assert_existing_preserved()

    def test_explicit_save_backup_revision_and_no_account_changes(self):
        for changes in ({'confirmation': ''}, {'address': '8.8.8.8'}, {'revision': 'stale'}, {'enabled': 'true'}):
            with self.assertRaises(ValueError):
                self.service.apply(self.payload(**changes))
        self.assertFalse(self.service.path.exists())
        with patch('dashboard.network.threading.Timer') as timer:
            self.service.apply(self.payload())
            timer.return_value.start.assert_called_once()
            self.restart.assert_not_called()
        self.assertTrue(load_network(self.service.path)['enabled'])
        self.assertFalse(self.service.snapshot()['enabled'])  # Binding changes only after restart.
        self.service.restarting = False
        before = self.service.path.read_bytes()
        with patch('dashboard.network.threading.Timer'):
            self.service.apply(self.payload(enabled=False, confirmation=''))
        backup = next((self.root / 'backups/config-writes').glob('network-*.bak'))
        self.assertEqual(backup.read_bytes(), before)
        self.assert_existing_preserved()

    def test_corrupt_config_fails_closed_and_explicit_repair_keeps_backup(self):
        self.service.path.write_text('invalid-json')
        with self.assertRaises(ValueError):
            load_network(self.service.path)
        self.assertTrue(self.service.snapshot()['config_error'])
        with patch('dashboard.network.threading.Timer'):
            self.service.apply(self.payload(enabled=False, address=''))
        self.assertFalse(load_network(self.service.path)['enabled'])
        self.assertEqual(next((self.root / 'backups/config-writes').glob('network-*.bak')).read_text(), 'invalid-json')

    def test_active_accounts_block_save_without_stopping_them(self):
        runtime = AccountRuntime(self.store)
        record = runtime._record('synthetic')
        record['bot'] = Mock()
        try:
            with self.assertRaises(ValueError):
                runtime.call(runtime.network_operation(self.service, self.payload()))
            self.assertFalse(self.service.path.exists())
            record['bot'] = None
            with patch('dashboard.network.threading.Timer'):
                runtime.call(runtime.network_operation(self.service, self.payload()))
            self.assertTrue(runtime.shutting_down)
        finally:
            record['bot'] = None
            runtime.close()
        self.assert_existing_preserved()

    def test_actual_login_csrf_host_and_remote_rules(self):
        import core.state as state
        web = importlib.import_module('dashboard.app')
        runtime = AccountRuntime(self.store)
        self.addCleanup(runtime.close)
        service = WorkspaceNetwork(self.store, {'enabled': True, 'address': '192.168.1.20'}, self.restart)
        with patch.object(web, 'AUTH_FILE', str(self.config / 'auth.json')), patch.object(state, 'CONFIG_DIR', str(self.config)), patch.dict(web.app.config, {'SECRET_KEY': self.auth['secret_key'], 'TESTING': True, 'WORKSPACE_NETWORK': service, 'ACCOUNT_RUNTIME': runtime, 'WORKSPACE_UPDATER': None, 'WORKSPACE_SHUTDOWN': None}):
            web.LOGIN_ATTEMPTS.clear()
            client = web.app.test_client()
            base = 'http://192.168.1.20:8000'
            peer = {'REMOTE_ADDR': '192.168.1.5'}
            self.assertEqual(client.get('/api/workspace', base_url=base, environ_overrides=peer).status_code, 302)
            self.assertEqual(client.get('/api/debug_status', base_url=base, environ_overrides=peer).status_code, 302)
            login = client.post('/login', base_url=base, environ_overrides=peer, json={'username': 'admin', 'password': 'synthetic-passphrase-123'})
            self.assertTrue(login.json['success'])
            snapshot = client.get('/api/workspace', base_url=base, environ_overrides=peer).json
            self.assertIn('csrf', snapshot)
            url = '/api/workspace/network'
            self.assertEqual(client.post(url, base_url=base, environ_overrides=peer, json={}).status_code, 403)
            headers = {'X-ZeiFlow-CSRF': snapshot['csrf'], 'Origin': 'http://evil.example'}
            self.assertEqual(client.post(url, base_url=base, environ_overrides=peer, json={}, headers=headers).status_code, 403)
            self.assertEqual(client.get(url, base_url=base, environ_overrides={'REMOTE_ADDR': '8.8.8.8'}, headers={'X-Forwarded-For': '192.168.1.5'}).status_code, 403)
            self.assertEqual(client.get(url, base_url='http://evil.example', environ_overrides=peer).status_code, 403)
            with patch('dashboard.network.threading.Timer'):
                saved = client.post(url, base_url=base, environ_overrides=peer, json=self.payload(enabled=False), headers={'X-ZeiFlow-CSRF': snapshot['csrf']})
            self.assertEqual(saved.status_code, 200)
        self.assert_existing_preserved()

    def test_launcher_binds_loopback_by_default_and_lan_only_when_enabled(self):
        import core.state as state
        web = importlib.import_module('dashboard.app')
        from zeiflow_launcher import serve
        cwd = Path.cwd()
        self.addCleanup(os.chdir, cwd)
        for enabled, force_local, expected in [(False, False, '127.0.0.1'), (True, False, '0.0.0.0'), (True, True, '127.0.0.1')]:
            self.service.path.write_text(json.dumps({'enabled': enabled, 'address': '192.168.1.20' if enabled else ''}))
            with patch('zeiflow_launcher.ROOT', self.root), patch.object(state, 'CONFIG_DIR', str(self.config)), patch.object(state, 'DATA_DIR', str(self.root / 'data')), patch.object(state, 'ht'), patch.object(state, 'load_account_stats'), patch.object(state, 'save_account_stats'), patch.object(web, 'app', Flask('network-test')), patch('dashboard.runtime.AccountRuntime'), patch('zeiflow_launcher.socket.socket') as socket, patch('werkzeug.serving.make_server') as server, patch('builtins.print'):
                self.assertEqual(serve(False, local_only=force_local), 0)
                self.assertEqual(server.call_args.args[:2], (expected, 8000))
                socket.return_value.bind.assert_called_once_with((expected, 8000))
        self.assert_existing_preserved()

    def test_real_exec_restart_preserves_paths_with_spaces_and_local_override(self):
        target = self.root / 'restart with spaces'
        target.mkdir()
        output = target / 'argv.json'
        (target / 'zeiflow_launcher.py').write_text('import json,sys\nfrom pathlib import Path\nPath(__file__).with_name("argv.json").write_text(json.dumps(sys.argv[1:]))\n')
        source = Path(__file__).resolve().parents[1]
        code = ('import sys\nfrom pathlib import Path\nsys.path.insert(0, ' + repr(str(source)) + ')\n'
                'import zeiflow_launcher as launcher\nlauncher.ROOT=Path(' + repr(str(target)) + ')\nlauncher.restart_launcher(True)\n')
        subprocess.run([sys.executable, '-c', code], check=True, capture_output=True, timeout=15)
        until = time.monotonic() + 5
        while not output.exists() and time.monotonic() < until:
            time.sleep(.05)
        self.assertEqual(json.loads(output.read_text()), ['--no-browser', '--local'])
        self.assert_existing_preserved()
