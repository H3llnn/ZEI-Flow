import asyncio
import base64
import json
from pathlib import Path
import tempfile
import time
import types
import unittest
from unittest.mock import AsyncMock, Mock, patch

from flask import Flask, redirect, session
from functools import wraps

from dashboard.account_store import AccountStore, ConflictError, account_key, revision
from dashboard.runtime import AccountRuntime
from dashboard.workspace import register_workspace
from zeiflow_launcher import InstanceLock, install_command, open_dashboard


class StoreFixture(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'config'
        self.root.mkdir()
        self.store = AccountStore(self.root)
        self.config = {'core': {'prefix': 'owo '}, 'commands': {'hunt': {'enabled': True, 'cooldown': [15, 18]},
                       'battle': {'enabled': True}, 'gems': {'enabled': True, 'tiers': {'rare': True}},
                       'shop': {'enabled': True}, 'sell_sac': {'sell': {'enabled': True}}},
                       'security': {'enabled': True}, 'custom': {'preserve': [1, 2]}}
        self.accounts = {'owner_metadata': {'keep': True}, 'accounts': [
            {'name': 'Legacy', 'token': 'synthetic-secret-one', 'channels': ['123456789'], 'enabled': True,
             'unknown_column': {'keep': 42}},
            {'name': 'Disabled', 'token': 'synthetic-secret-two', 'channels': ['123456790'], 'enabled': False}]}
        for name, value in [('settings.json', self.config), ('accounts.json', self.accounts),
                            ('auth.json', {'synthetic': 'auth'}), ('proxies.json', {'proxies': []})]:
            (self.root / name).write_text(json.dumps(value), encoding='utf-8')
        self.key = account_key(self.accounts['accounts'][0])

    def account_payload(self, **changes):
        payload = {'id': self.key, 'revision': revision(self.store.document()), 'name': 'Renamed',
                   'channels': 'https://discord.com/channels/111111111/123456789', 'token': '', 'enabled': True}
        payload.update(changes)
        return payload

class AccountStoreTests(StoreFixture):
    def test_delete_requires_name_revision_and_preserves_other_data(self):
        original = (self.root / 'accounts.json').read_bytes()
        cfg = (self.root / 'settings.json').read_bytes()
        with self.assertRaises(ValueError):
            self.store.delete_account(self.key, 'wrong', revision(self.store.document()))
        self.assertEqual((self.root / 'accounts.json').read_bytes(), original)
        self.store.delete_account(self.key, 'Legacy', revision(self.store.document()))
        doc = self.store.document()
        self.assertEqual(doc['accounts'], [self.accounts['accounts'][1]])
        self.assertEqual(doc['owner_metadata'], self.accounts['owner_metadata'])
        self.assertEqual((self.root / 'settings.json').read_bytes(), cfg)
        self.assertEqual(next((self.root.parent / 'backups/config-writes').glob('accounts-*.bak')).read_bytes(), original)

    def test_reads_preserve_every_file_byte_for_byte(self):
        before = {p.name: p.read_bytes() for p in self.root.iterdir()}
        self.store.document()
        self.store.settings(self.key)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.root.iterdir()})

    def test_edit_preserves_token_unknown_columns_and_other_files_with_backup(self):
        before = {p.name: p.read_bytes() for p in self.root.iterdir()}
        self.store.save_account(self.account_payload())
        doc = self.store.document()
        account = doc['accounts'][0]
        self.assertEqual(account['token'], 'synthetic-secret-one')
        self.assertEqual(account['unknown_column'], {'keep': 42})
        self.assertEqual(doc['owner_metadata'], {'keep': True})
        self.assertEqual(doc['accounts'][1], self.accounts['accounts'][1])
        self.assertEqual(account['channels'], ['123456789'])
        for name in ('auth.json', 'proxies.json', 'settings.json'):
            self.assertEqual((self.root / name).read_bytes(), before[name])
        self.assertEqual(next((self.root.parent / 'backups/config-writes').glob('accounts-*.bak')).read_bytes(), before['accounts.json'])

    def test_settings_are_independent_and_legacy_values_survive_partial_save(self):
        cfg = self.store.settings(self.key)
        self.store.save_settings(self.key, {'commands': {'hunt': {'enabled': False}}}, revision(cfg))
        self.assertFalse(self.store.settings(self.key)['commands']['hunt']['enabled'])
        self.assertEqual(self.store.settings(self.key)['commands']['hunt']['cooldown'], [15, 18])
        self.assertTrue(self.store.settings(account_key(self.accounts['accounts'][1]))['commands']['hunt']['enabled'])
        self.assertEqual(self.store._read(self.root / 'settings.json'), self.config)

    def test_legacy_uid_settings_and_replacement_token_preserved(self):
        token = base64.b64encode(b'123456789').decode().rstrip('=') + '.synthetic'
        account = self.accounts['accounts'][0]
        account['token'] = token
        (self.root / 'accounts.json').write_text(json.dumps(self.accounts), encoding='utf-8')
        legacy = self.root / 'settings_123456789.json'
        original = b'{"custom":{"legacy":42},"commands":{"hunt":{"enabled":false}}}'
        legacy.write_bytes(original)
        self.key = account_key(account)
        self.assertFalse(self.store.settings(self.key)['commands']['hunt']['enabled'])
        self.store.save_account(self.account_payload(token='new-synthetic-secret'))
        self.assertEqual(legacy.read_bytes(), original)
        self.assertEqual(self.store.settings(self.key)['custom']['legacy'], 42)

    def test_new_account_defaults_do_not_spend_cash_or_inventory(self):
        key = self.store.save_account(self.account_payload(id=None, name='New', token='synthetic-new'))
        cfg = self.store.settings(key)
        self.assertTrue(cfg['commands']['hunt']['enabled'])
        self.assertFalse(cfg['commands']['gems']['enabled'])
        self.assertFalse(cfg['commands']['shop']['enabled'])
        self.assertFalse(cfg['commands']['sell_sac']['sell']['enabled'])
        self.assertTrue(cfg['security']['enabled'])
        self.assertEqual(self.store._read(self.root / 'settings.json'), self.config)

    def test_conflicts_and_invalid_channels_do_not_overwrite(self):
        original = (self.root / 'accounts.json').read_bytes()
        with self.assertRaises(ConflictError):
            self.store.save_account(self.account_payload(revision='stale'))
        with self.assertRaises(ValueError):
            self.store.save_account(self.account_payload(channels='not-a-channel'))
        self.assertEqual((self.root / 'accounts.json').read_bytes(), original)

    def test_corrupt_account_file_is_not_recreated(self):
        (self.root / 'accounts.json').write_bytes(b'{broken')
        with self.assertRaises(ValueError):
            self.store.document()
        self.assertEqual((self.root / 'accounts.json').read_bytes(), b'{broken')

    def test_failed_replace_keeps_original(self):
        before = (self.root / 'accounts.json').read_bytes()
        with patch('dashboard.account_store.os.replace', side_effect=OSError('synthetic')):
            with self.assertRaises(OSError):
                self.store.save_account(self.account_payload())
        self.assertEqual((self.root / 'accounts.json').read_bytes(), before)
        self.assertFalse(list(self.root.glob('*.tmp')))


class FakeBot:
    instances = []

    def __init__(self, token, channels, managed_config):
        self.token, self.channels, self.config = token, channels, managed_config
        self.channel_id = int(channels[0])
        self.is_ready, self.paused, self.active, self.closed = False, True, True, False
        self.throttle_until = 0
        self.user = None
        self.finished = asyncio.Event()
        self.instances.append(self)

    def get_channel(self, identifier):
        if identifier == 999999999:
            return None
        return types.SimpleNamespace(name='channel-test', guild=types.SimpleNamespace(name='Test', me=object()),
                                     permissions_for=lambda me: types.SimpleNamespace(view_channel=True, send_messages=True))

    async def fetch_channel(self, identifier):
        raise PermissionError('synthetic')

    async def run_bot(self):
        if self.token == 'invalid-synthetic-secret':
            raise ValueError(self.token)
        self.user = types.SimpleNamespace(id='12345')
        if await self._managed_ready_check(self):
            self.is_ready = True
        await self.finished.wait()

    async def close(self):
        self.closed = True
        self.is_ready = False
        self.finished.set()


class RuntimeTests(StoreFixture):
    def test_initial_connection_pause_is_not_a_security_hold(self):
        async def connect_without_ready(bot):
            await bot.finished.wait()
        with patch.object(FakeBot, 'run_bot', new=connect_without_ready):
            self.engine.call(self.engine.control('start', [self.key]))
            time.sleep(.03)
            row = self.rows()[0]
            self.assertEqual(row['status'], 'connecting')
            self.assertFalse(row['security_hold'])
            self.engine.call(self.engine.control('stop', [self.key]))
        self.assertTrue(FakeBot.instances[0].closed)
        self.assertEqual(self.state.bot_instances, [])

    def test_initial_ready_timeout_closes_connection_without_restart_loop(self):
        async def no_ready(bot):
            await bot.finished.wait()
        with patch.object(FakeBot, 'run_bot', new=no_ready), patch('dashboard.runtime.READY_TIMEOUT', .01):
            self.engine.call(self.engine.control('start', [self.key]))
            self.wait_status('attention')
        deadline = time.time() + 2
        while not FakeBot.instances[0].closed and time.time() < deadline:
            time.sleep(.01)
        self.assertTrue(FakeBot.instances[0].closed)
        self.assertEqual(len(FakeBot.instances), 1)
        self.assertEqual(self.state.bot_instances, [])

    def test_failed_attempt_can_be_stopped_then_retried_without_editing_config(self):
        self.store.save_account(self.account_payload(token='invalid-synthetic-secret'))
        before = {p.name: p.read_bytes() for p in self.root.iterdir()}
        for _ in range(2):
            self.engine.call(self.engine.control('start', [self.key]))
            self.wait_status('attention')
            deadline = time.time() + 2
            while self.engine.records[self.key]['bot'] is not None and time.time() < deadline:
                time.sleep(.01)
            self.assertNotIn('invalid-synthetic-secret', self.rows()[0]['reason'])
            self.engine.call(self.engine.control('stop', [self.key]))
            self.assertEqual(self.rows()[0]['status'], 'stopped')
        self.assertEqual(len(FakeBot.instances), 2)
        self.assertTrue(all(bot.closed for bot in FakeBot.instances))
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.root.iterdir()})

    def test_reconnect_ready_check_keeps_manual_pause_hold_and_counter_baselines(self):
        self.engine.call(self.engine.control('start', [self.key]))
        self.wait_status('running')
        bot = FakeBot.instances[0]
        bot._already_ready = True
        record = self.engine.records[self.key]
        deadline = time.time() + 2
        while record['started'] is None and time.time() < deadline:
            time.sleep(.01)
        self.assertIsNotNone(record['started'])
        record.update(manual_pause=True, baseline_hunt=3, baseline_battle=2)
        self.state.account_stats['12345'] = {'session_hunt_count': 10, 'session_battle_count': 8}
        bot.paused = True
        self.assertTrue(self.engine.call(self.engine._ready_check(self.key, bot)))
        self.assertTrue(bot.paused)
        self.assertEqual((record['baseline_hunt'], record['baseline_battle']), (3, 2))
        self.assertFalse(record['security_hold'])
        record.update(manual_pause=False, security_hold=True)
        bot.throttle_until = float('inf')
        self.engine.call(self.engine._ready_check(self.key, bot))
        self.assertTrue(bot.paused)
        self.assertTrue(record['security_hold'])

    def test_shutdown_disconnects_all_and_prevents_new_starts(self):
        self.engine.call(self.engine.control('start',[self.key]))
        self.wait_status('running')
        bot=FakeBot.instances[0]
        self.engine.call(self.engine.stop_all())
        self.assertTrue(bot.closed)
        self.assertEqual(self.state.bot_instances,[])
        with self.assertRaises(ValueError):self.engine.call(self.engine.control('start'))

    def test_failed_connection_close_prevents_shutdown_until_retry_succeeds(self):
        self.engine.call(self.engine.control('start',[self.key]))
        self.wait_status('running')
        bot=FakeBot.instances[0]
        with patch.object(bot,'close',new=AsyncMock(side_effect=RuntimeError('synthetic close failure'))):
            with self.assertRaises(RuntimeError):self.engine.call(self.engine.stop_all())
        self.engine.call(self.engine.stop_all())
        self.assertTrue(bot.closed)
        self.assertNotIn('unclosed_bot',self.engine.records[self.key])

    def test_failed_close_blocks_manual_restart_until_stop_cleanup_succeeds(self):
        self.engine.call(self.engine.control('start',[self.key]))
        self.wait_status('running')
        bot = FakeBot.instances[0]
        with patch.object(bot, 'close', new=AsyncMock(side_effect=RuntimeError('synthetic-close-secret'))):
            with self.assertRaises(ValueError):
                self.engine.call(self.engine.control('stop', [self.key]))
            self.assertEqual(self.rows()[0]['status'], 'attention')
            self.engine.call(self.engine.control('start', [self.key]))
            self.assertEqual(len(FakeBot.instances), 1)
            self.assertNotIn('synthetic-close-secret', self.rows()[0]['reason'])
        self.engine.call(self.engine.control('stop', [self.key]))
        self.assertEqual(self.rows()[0]['status'], 'stopped')
        self.assertNotIn('unclosed_bot', self.engine.records[self.key])

    def test_editing_proxy_used_by_running_account_is_rejected(self):
        (self.root / 'proxies.json').write_text('{"proxies":[{"id":"px_test","host":"proxy.test","port":8080,"type":"http","enabled":true}]}',encoding='utf-8')
        self.store.save_account(self.account_payload(proxy_id='px_test'))
        self.engine.call(self.engine.control('start',[self.key]))
        self.wait_status('running')
        with self.assertRaises(ValueError):self.engine.call(self.engine.proxy_operation('save',{'id':'px_test'}))

    def test_security_monitor_is_read_only_and_does_not_expose_secrets(self):
        cfg = self.store.settings(self.key)
        cfg['security'].update(webhook={'url':'private-webhook'},captcha_solver={'service':'private-provider','api_key':'private-provider-key'})
        self.store.save_settings(self.key,cfg,revision(self.store.settings(self.key)))
        self.engine.call(self.engine.control('start',[self.key]))
        self.wait_status('running')
        before={p.name:p.read_bytes() for p in self.root.glob('*.json')}
        bot=FakeBot.instances[0]
        self.state.account_stats['12345']={'warnings_detected':2,'bans_detected':1,'captchas_solved':3,'current_captcha':{'secret':'private-challenge'}}
        original_logs=self.state.command_logs
        self.state.command_logs=[{'bot_id':'12345','type':'ALARM','time':'12:00:00','message':'synthetic-secret-one private-provider-key private-webhook'},
                                 {'bot_id':'other','type':'ALARM','time':'12:01:00','message':'other-account'}]
        self.addCleanup(setattr,self.state,'command_logs',original_logs)
        bot.paused=True
        bot.throttle_until=float('inf')
        rows=self.engine.call(self.engine.security_snapshot())
        self.assertTrue(rows[0]['security_hold'])
        self.assertEqual(rows[0]['status'],'attention')
        self.assertEqual(rows[0]['counters'],{'warnings':2,'bans':1,'captchas':3})
        self.assertEqual(len(rows[0]['events']),1)
        serialized=json.dumps(rows)
        for secret in ('synthetic-secret-one','private-provider','private-webhook','private-challenge','other-account'):
            self.assertNotIn(secret,serialized)
        self.assertIsNone(rows[1]['counters']['warnings'])
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.root.glob('*.json')})
        self.engine.call(self.engine.control('stop',[self.key]))
        self.assertEqual(self.engine.call(self.engine.security_snapshot())[0]['counters']['warnings'],2)

    def test_backup_rejected_while_account_connected(self):
        from dashboard.backups import WorkspaceBackups
        self.engine.call(self.engine.control('start', [self.key]))
        self.wait_status('running')
        with self.assertRaises(ValueError):
            self.engine.call(self.engine.backup_operation(WorkspaceBackups(self.root)))

    def test_delete_running_account_closes_connection_before_removal(self):
        self.engine.call(self.engine.control('start', [self.key]))
        self.wait_status('running')
        bot = FakeBot.instances[0]
        self.engine.call(self.engine.delete_account(self.key, 'Legacy', revision(self.store.document())))
        self.assertTrue(bot.closed)
        self.assertEqual(len(self.store.document()['accounts']), 1)
        self.assertNotIn(self.key, self.engine.records)

    def setUp(self):
        super().setUp()
        FakeBot.instances = []
        import core.state as state
        self.state = state
        self.old_bots, self.old_stats = state.bot_instances, state.account_stats
        state.bot_instances, state.account_stats = [], {}
        self.engine = AccountRuntime(self.store, FakeBot)
        self.addCleanup(self.restore_runtime)

    def restore_runtime(self):
        self.engine.close()
        self.state.bot_instances, self.state.account_stats = self.old_bots, self.old_stats

    def rows(self):
        return self.engine.call(self.engine.snapshot())

    def wait_status(self, status):
        deadline = time.time() + 3
        while time.time() < deadline:
            row = self.rows()[0]
            if row['status'] == status:
                return row
            time.sleep(.03)
        self.fail('Expected ' + status + ', got ' + str(self.rows()))

    def test_starts_stopped_and_global_control_skips_disabled(self):
        self.assertTrue(all(a['status'] == 'stopped' for a in self.rows()))
        self.assertEqual(FakeBot.instances, [])
        self.engine.call(self.engine.control('start'))
        self.wait_status('running')
        self.assertEqual(len(FakeBot.instances), 1)
        self.assertEqual(self.rows()[1]['status'], 'stopped')

    def test_pause_resume_stop_and_restart_have_distinct_lifecycles(self):
        self.engine.call(self.engine.control('start', [self.key]))
        self.engine.call(self.engine.control('start', [self.key]))
        self.wait_status('running')
        bot = FakeBot.instances[0]
        self.assertEqual(len(FakeBot.instances), 1)
        self.engine.call(self.engine.control('pause', [self.key]))
        self.assertEqual(self.rows()[0]['status'], 'paused')
        self.assertFalse(bot.closed)
        self.engine.call(self.engine.control('resume', [self.key]))
        self.assertEqual(self.rows()[0]['status'], 'running')
        self.engine.call(self.engine.control('stop', [self.key]))
        self.assertTrue(bot.closed)
        self.assertEqual(self.rows()[0]['status'], 'stopped')
        self.assertEqual(self.state.bot_instances, [])
        self.engine.call(self.engine.control('start', [self.key]))
        self.wait_status('running')
        self.assertEqual(len(FakeBot.instances), 2)

    def test_security_hold_is_not_resumed_by_start_all_or_config_edit(self):
        self.engine.call(self.engine.control('start'))
        self.wait_status('running')
        bot = FakeBot.instances[0]
        bot.paused = True
        bot.throttle_until = float('inf')
        self.assertEqual(self.rows()[0]['status'], 'attention')
        self.engine.call(self.engine.control('start'))
        self.assertTrue(bot.paused)
        self.engine.call(self.engine.control('stop'))
        self.assertTrue(bot.closed)
        self.engine.call(self.engine.reset_after_edit(self.key))
        self.assertEqual(self.rows()[0]['status'], 'attention')

    def test_unreachable_channel_is_attention_without_ready_or_commands(self):
        self.store.save_account(self.account_payload(channels='999999999'))
        self.engine.call(self.engine.control('start'))
        self.wait_status('attention')
        self.assertFalse(FakeBot.instances[0].is_ready)

    def test_settings_write_is_rejected_while_running(self):
        self.engine.call(self.engine.control('start'))
        self.wait_status('running')
        cfg = self.store.settings(self.key)
        with self.assertRaises(ValueError):
            self.engine.call(self.engine.save_settings(self.key, cfg, revision(cfg)))

    def test_unknown_id_does_not_control_first_account(self):
        with self.assertRaises(ValueError):
            self.engine.call(self.engine.control('start', ['unknown']))
        self.assertEqual(FakeBot.instances, [])

    def test_explicit_manual_acknowledgement_keeps_activity_paused(self):
        self.engine.call(self.engine.control('start'))
        self.wait_status('running')
        bot = FakeBot.instances[0]
        bot.paused = True
        bot.throttle_until = float('inf')
        self.assertEqual(self.rows()[0]['status'], 'attention')
        self.engine.call(self.engine.acknowledge_security(self.key))
        self.assertTrue(bot.paused)
        self.assertEqual(self.rows()[0]['status'], 'paused')

    def test_notice_registry_is_shared_and_acknowledgement_preserves_config(self):
        before = {p.name: p.read_bytes() for p in self.root.iterdir()}
        self.engine.call(self.engine.control('start'))
        self.wait_status('running')
        bot = FakeBot.instances[0]
        self.assertIs(bot.workspace_notice_registry, self.engine.notice_registry)
        self.assertEqual(bot.workspace_account_id, self.key)
        bot.paused = True
        bot.throttle_until = float('inf')
        self.rows()
        self.assertTrue(self.engine.notice_registry.claim(self.key, 'verification'))
        self.assertFalse(self.engine.notice_registry.claim(self.key, 'verification'))
        self.engine.call(self.engine.acknowledge_security(self.key))
        self.assertTrue(self.engine.notice_registry.claim(self.key, 'verification'))
        self.assertTrue(bot.paused)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.root.iterdir()})


class WorkspaceApiTests(StoreFixture):
    def test_bulk_feature_copy_requires_login_csrf_preview_and_confirmation(self):
        self.assertEqual(self.client.post('/api/workspace/features/copy', json={}).status_code, 302)
        data = self.authenticate()
        (self.root / 'settings.example.json').write_text(json.dumps(self.config))
        targets = [account_key(self.accounts['accounts'][1])]
        payload = {'action': 'preview', 'source': self.key, 'targets': targets}
        self.assertEqual(self.client.post('/api/workspace/features/copy', json=payload).status_code, 403)
        headers = {'X-ZeiFlow-CSRF': data['csrf']}
        preview = self.client.post('/api/workspace/features/copy', json=payload, headers=headers)
        self.assertEqual(preview.status_code, 200)
        payload.update(action='apply', plan=preview.json['preview']['plan'])
        self.assertEqual(self.client.post('/api/workspace/features/copy', json=payload, headers=headers).status_code, 400)
        payload['confirmation'] = 'SALIN'
        self.assertEqual(self.client.post('/api/workspace/features/copy', json=payload, headers=headers).status_code, 200)

    def test_shutdown_requires_auth_csrf_confirmation_and_blocks_other_writes(self):
        self.assertEqual(self.client.post('/api/workspace/shutdown').status_code,302)
        data=self.authenticate()
        shutdown=Mock()
        shutdown.busy.return_value=False
        shutdown.snapshot.return_value={'status':'idle'}
        self.client.application.config['WORKSPACE_SHUTDOWN']=shutdown
        self.assertEqual(self.client.post('/api/workspace/shutdown',json={'confirmation':'MATIKAN'}).status_code,403)
        headers={'X-ZeiFlow-CSRF':data['csrf']}
        self.assertEqual(self.client.post('/api/workspace/shutdown',json={'confirmation':'wrong'},headers=headers).status_code,400)
        shutdown.start.assert_not_called()
        self.assertEqual(self.client.post('/api/workspace/shutdown',json={'confirmation':'MATIKAN'},headers=headers).status_code,200)
        shutdown.start.assert_called_once()
        shutdown.busy.return_value=True
        self.assertEqual(self.client.post('/api/workspace/accounts',json=self.account_payload(),headers=headers).status_code,409)

    def test_proxy_api_requires_auth_csrf_and_omits_password(self):
        self.assertEqual(self.client.get('/api/workspace/proxies').status_code,302)
        self.authenticate()
        (self.root / 'proxies.json').write_text('{"proxies":[{"id":"px_test","password":"private-proxy-secret"}]}',encoding='utf-8')
        response=self.client.get('/api/workspace/proxies')
        self.assertEqual(response.status_code,200)
        self.assertNotIn('private-proxy-secret',json.dumps(response.json))
        self.assertEqual(self.client.post('/api/workspace/proxies',json={'action':'save'}).status_code,403)

    def test_security_monitor_requires_login_and_keeps_config_unchanged(self):
        self.assertEqual(self.client.get('/api/workspace/security').status_code,302)
        self.authenticate()
        before={p.name:p.read_bytes() for p in self.root.glob('*.json')}
        response=self.client.get('/api/workspace/security')
        self.assertEqual(response.status_code,200)
        self.assertEqual(len(response.json['accounts']),2)
        self.assertIsNone(response.json['accounts'][0]['counters']['captchas'])
        self.assertNotIn('synthetic-secret',json.dumps(response.json))
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.root.glob('*.json')})

    def test_updater_api_requires_csrf_and_blocks_mutations_when_busy(self):
        from unittest.mock import Mock
        data = self.authenticate()
        updater = Mock()
        updater.busy.return_value = False
        updater.snapshot.return_value = {'status': 'idle'}
        self.client.application.config['WORKSPACE_UPDATER'] = updater
        response = self.client.post('/api/workspace/update', json={'action':'check'})
        self.assertEqual(response.status_code, 403)
        response = self.client.post('/api/workspace/update', json={'action':'check'}, headers={'X-ZeiFlow-CSRF':data['csrf']})
        self.assertEqual(response.status_code, 200)
        updater.start.assert_called_once_with('check', None)
        updater.busy.return_value = True
        self.assertEqual(self.client.post('/api/workspace/accounts',json=self.account_payload(),headers={'X-ZeiFlow-CSRF':data['csrf']}).status_code,409)
        self.assertEqual(self.client.get('/api/workspace/update').status_code,200)

    def test_backup_api_requires_csrf_and_exact_restore_confirmation(self):
        data = self.authenticate()
        self.assertEqual(self.client.post('/api/workspace/backups', json={'action': 'create'}).status_code, 403)
        headers = {'X-ZeiFlow-CSRF': data['csrf']}
        created = self.client.post('/api/workspace/backups', json={'action': 'create'}, headers=headers)
        self.assertEqual(created.status_code, 200)
        key = created.json['result']['id']
        self.assertNotIn('synthetic-secret', json.dumps(self.client.get('/api/workspace/backups').json))
        self.assertEqual(self.client.post('/api/workspace/backups', json={'action': 'restore', 'id': key}, headers=headers).status_code, 400)
        result = self.client.post('/api/workspace/backups', json={'action': 'restore', 'id': key, 'confirmation': key}, headers=headers)
        self.assertEqual(result.status_code, 200)

    def setUp(self):
        super().setUp()
        import core.state as state
        self.old_config = state.CONFIG_DIR
        state.CONFIG_DIR = str(self.root)
        self.addCleanup(setattr, state, 'CONFIG_DIR', self.old_config)
        app = Flask(__name__)
        app.secret_key = 'synthetic-test-secret'
        app.config.update(TESTING=True, WORKSPACE_STORE=self.store)
        def login_required(function):
            @wraps(function)
            def wrapper(*args, **kwargs):
                return function(*args, **kwargs) if session.get('logged_in') else redirect('/login')
            return wrapper
        register_workspace(app, login_required)
        @app.route('/test-login', methods=['POST'])
        def test_login():
            session['logged_in'] = True
            return {'ok': True}
        self.client = app.test_client()

    def authenticate(self):
        self.client.post('/test-login')
        return self.client.get('/api/workspace').json

    def test_auth_required_and_no_tokens_returned(self):
        self.assertEqual(self.client.get('/api/workspace').status_code, 302)
        data = self.authenticate()
        self.assertNotIn('synthetic-secret', json.dumps(data))
        self.assertEqual(len(data['accounts']), 2)
        self.assertFalse(data['managed'])

    def test_csrf_and_unknown_account_are_rejected(self):
        self.authenticate()
        response = self.client.post('/api/workspace/accounts', json=self.account_payload())
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.get('/api/workspace/accounts/unknown/settings').status_code, 404)

    def test_save_preserves_blank_token_and_handles_conflict(self):
        data = self.authenticate()
        response = self.client.post('/api/workspace/accounts', json=self.account_payload(), headers={'X-ZeiFlow-CSRF': data['csrf']})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.store.find(self.key)['token'], 'synthetic-secret-one')
        response = self.client.post('/api/workspace/accounts', json=self.account_payload(revision='old'), headers={'X-ZeiFlow-CSRF': data['csrf']})
        self.assertEqual(response.status_code, 409)

    def test_control_cannot_claim_success_without_runtime(self):
        data = self.authenticate()
        response = self.client.post('/api/workspace/control', json={'action': 'start'}, headers={'X-ZeiFlow-CSRF': data['csrf']})
        self.assertEqual(response.status_code, 503)


class LauncherLockTests(unittest.TestCase):
    def test_termux_browser_open_uses_separate_arguments(self):
        with patch.dict('os.environ', {'TERMUX_VERSION': 'test'}), patch('zeiflow_launcher.shutil.which', return_value='/test/termux-open-url'), patch('zeiflow_launcher.subprocess.run') as run:
            open_dashboard()
        run.assert_called_once_with(['/test/termux-open-url', 'http://127.0.0.1:8000'], check=False, timeout=10)

    def test_second_launcher_cannot_own_same_lock(self):
        with tempfile.TemporaryDirectory() as folder:
            first, second = InstanceLock(Path(folder) / 'workspace.lock'), InstanceLock(Path(folder) / 'workspace.lock')
            try:
                self.assertTrue(first.acquire())
                self.assertFalse(second.acquire())
                first.close()
                self.assertTrue(second.acquire())
            finally:
                first.close()
                second.close()

    def test_shell_command_install_is_repeatable_and_does_not_replace_foreign_file(self):
        import os
        with tempfile.TemporaryDirectory() as folder:
            fake_os = types.SimpleNamespace(name='posix', environ={'PREFIX': folder, 'PATH': ''}, path=os.path, pathsep=os.pathsep)
            with patch('zeiflow_launcher.os', fake_os), patch('builtins.print'):
                install_command()
                target = Path(folder) / 'bin/zeiflow'
                first = target.read_bytes()
                self.assertIn(b'zeiflow_launcher.py', first)
                install_command()
                self.assertEqual(target.read_bytes(), first)
                target.write_bytes(b'#!/bin/sh\n# owned by another program\n')
                with self.assertRaises(ValueError):
                    install_command()
                self.assertEqual(target.read_bytes(), b'#!/bin/sh\n# owned by another program\n')


class PauseSendGateTests(unittest.TestCase):
    def test_disconnect_during_typing_does_not_send(self):
        from modules.zeiflow_human import ZeiFlowHuman
        bot = self.bot()
        class Typing:
            async def __aenter__(self): return self
            async def __aexit__(self, *args): return False
        channel = types.SimpleNamespace(send=AsyncMock(), typing=lambda: Typing())
        async def disconnect(delay):
            bot.is_ready = False
        with patch('modules.zeiflow_human.asyncio.sleep', disconnect):
            self.assertFalse(asyncio.run(ZeiFlowHuman.zeiflow_send(bot, channel, '')))
        channel.send.assert_not_awaited()

    def bot(self, typing=True):
        return types.SimpleNamespace(paused=False, active=True, is_ready=True, log=lambda *args: None,
            config={'stealth': {'typing_enabled': typing, 'human_break': {'enabled': False},
                               'speed_custom': {'enabled': True, 'reaction_min': 0, 'reaction_max': 0,
                                                'key_delay_min': 0, 'key_delay_max': 0,
                                                'enter_delay_min': 0, 'enter_delay_max': 0}}})

    def test_paused_without_typing_does_not_send(self):
        from modules.zeiflow_human import ZeiFlowHuman
        bot = self.bot(False)
        bot.paused = True
        channel = types.SimpleNamespace(send=AsyncMock())
        self.assertFalse(asyncio.run(ZeiFlowHuman.zeiflow_send(bot, channel, 'synthetic')))
        channel.send.assert_not_awaited()

    def test_pause_during_final_delay_does_not_send(self):
        from modules.zeiflow_human import ZeiFlowHuman
        bot = self.bot()
        class Typing:
            async def __aenter__(self): return self
            async def __aexit__(self, *args): return False
        channel = types.SimpleNamespace(send=AsyncMock(), typing=lambda: Typing())
        async def pause(delay):
            bot.paused = True
        with patch('modules.zeiflow_human.asyncio.sleep', pause):
            self.assertFalse(asyncio.run(ZeiFlowHuman.zeiflow_send(bot, channel, '')))
        channel.send.assert_not_awaited()

    def test_fallback_does_not_send_after_stop(self):
        from modules.zeiflow_human import ZeiFlowHuman
        bot = self.bot()
        def fail_typing():
            bot.active = False
            raise RuntimeError('synthetic typing failure')
        channel = types.SimpleNamespace(send=AsyncMock(), typing=fail_typing)
        self.assertFalse(asyncio.run(ZeiFlowHuman.zeiflow_send(bot, channel, 'synthetic')))
        channel.send.assert_not_awaited()


if __name__ == '__main__':
    unittest.main()
