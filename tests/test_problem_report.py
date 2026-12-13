import json
from pathlib import Path
import tempfile
import unittest
from functools import wraps
from unittest.mock import Mock, patch

from flask import Flask, redirect, session
from dashboard.diagnostics import build_report
from dashboard.workspace import register_workspace


class ProblemReportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'config'
        self.root.mkdir()
        self.secret = 'synthetic-token-password-123'
        for name in ('accounts.json', 'auth.json', 'settings.json', 'proxies.json'):
            data = {'token': self.secret, 'password': self.secret, 'secret_key': self.secret,
                    'nested': {'webhook': 'https://private.invalid/' + self.secret},
                    'accounts': [{'name': self.secret, 'token': self.secret}]}
            (self.root / name).write_text(json.dumps(data), encoding='utf-8')

    def test_allowlist_excludes_secrets_and_does_not_write(self):
        before = {p.name: p.read_bytes() for p in self.root.iterdir()}
        rows = [{'status': 'running', 'name': self.secret, 'last': self.secret, 'reason': self.secret}]
        with patch('dashboard.diagnostics.subprocess.run', return_value=Mock(returncode=0, stdout=self.secret)):
            report = build_report(self.root, rows)
        self.assertNotIn(self.secret, report)
        self.assertNotIn('private.invalid', report)
        self.assertNotIn(str(self.root.parent), report)
        self.assertIn('[DISAMARKAN]', report)
        self.assertIn('running=1', report)
        self.assertIn('Jumlah akun tersimpan: 1', report)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.root.iterdir()})
        self.assertEqual(list(self.root.parent.iterdir()), [self.root])

    def test_missing_and_corrupt_files_are_fixed_messages(self):
        (self.root / 'auth.json').unlink()
        (self.root / 'settings.json').write_text(self.secret)
        report = build_report(self.root)
        self.assertIn('auth.json: Tidak tersedia', report)
        self.assertIn('settings.json: Tidak dapat dibaca', report)
        self.assertIn('Status runtime: Tidak tersedia', report)
        self.assertNotIn(self.secret, report)

    def test_endpoint_requires_login_and_masks_runtime_failure(self):
        import core.state as state
        app = Flask(__name__)
        app.secret_key = 'test-only'
        def login_required(function):
            @wraps(function)
            def wrapped(*args, **kwargs):
                return function(*args, **kwargs) if session.get('logged_in') else redirect('/login')
            return wrapped
        engine = Mock()
        engine.call.side_effect = RuntimeError(self.secret)
        app.config['ACCOUNT_RUNTIME'] = engine
        register_workspace(app, login_required)
        @app.route('/test-login')
        def login():
            session['logged_in'] = True
            return 'ok'
        client = app.test_client()
        with patch.object(state, 'CONFIG_DIR', str(self.root)):
            self.assertEqual(client.get('/api/workspace/report').status_code, 302)
            client.get('/test-login')
            response = client.get('/api/workspace/report')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers['Cache-Control'], 'no-store')
        self.assertNotIn(self.secret, response.get_data(as_text=True))
        self.assertIn('Status runtime: Tidak tersedia', response.json['report'])
