import importlib
import json
import os
import socket
import sys
import types
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from dashboard.auth import hash_password, load_auth, save_auth, verify_password


class DashboardAuthTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "auth.json"

    def test_password_hash_has_random_salt(self):
        one = hash_password("a long test password")
        two = hash_password("a long test password")
        self.assertNotEqual(one, two)
        self.assertTrue(verify_password("a long test password", one))
        self.assertFalse(verify_password("wrong password", one))

    def test_short_password_rejected_without_overwriting(self):
        self.path.write_text("original")
        with self.assertRaises(ValueError):
            save_auth(self.path, "admin", "short")
        self.assertEqual(self.path.read_text(), "original")

    def test_saved_credentials_have_no_plaintext_and_stable_secret(self):
        saved = save_auth(self.path, "admin", "a long test password")
        self.assertNotIn("password", saved)
        self.assertNotIn("a long test password", self.path.read_text())
        self.assertEqual(len(saved["secret_key"]), 64)
        self.assertEqual(load_auth(self.path), saved)
        self.assertFalse(self.path.with_suffix(".json.tmp").exists())

    def test_legacy_missing_and_malformed_auth_rejected(self):
        self.assertIsNone(load_auth(self.path))
        for text in ['{}', '[]', 'invalid', '{"username":"admin","password":"legacy"}']:
            self.path.write_text(text)
            self.assertIsNone(load_auth(self.path))

    def test_malformed_password_hash_rejected(self):
        for encoded in [None, "plaintext", "pbkdf2_sha256$9999999999$00$00", "pbkdf2_sha256$600000$zz$ff"]:
            self.assertFalse(verify_password("test", encoded))


class DashboardLoginTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.old_cwd = os.getcwd()
        os.chdir(cls.temp.name)
        Path("data").mkdir()
        # Authentication tests must not open a real history database.
        cls.history_patch = patch.dict(sys.modules, {"utils.history_tracker": types.ModuleType("utils.history_tracker")})
        cls.history_patch.start()
        import core.state as state
        cls.old_config = state.CONFIG_DIR
        state.CONFIG_DIR = cls.temp.name
        original_dns = socket.getaddrinfo
        cls.resolver_before_import = original_dns
        try:
            cls.web = importlib.import_module("dashboard.app")
            cls.resolver_after_import = socket.getaddrinfo
        finally:
            socket.getaddrinfo = original_dns
            state.CONFIG_DIR = cls.old_config
        assert Path(cls.web.AUTH_FILE) == Path(cls.temp.name) / "auth.json"
        cls.web.app.config.update(TESTING=True)

    @classmethod
    def tearDownClass(cls):
        cls.history_patch.stop()
        os.chdir(cls.old_cwd)
        cls.temp.cleanup()

    def setUp(self):
        self.path = Path(self.temp.name) / "auth.json"
        self.path.unlink(missing_ok=True)
        self.web.LOGIN_ATTEMPTS.clear()
        self.client = self.web.app.test_client()

    def test_missing_auth_denies_login(self):
        response = self.client.post("/login", json={"username":"admin", "password":"anything"})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(self.client.get("/api/accounts/list").status_code, 302)

    def test_import_preserves_system_dns_resolver(self):
        self.assertIs(type(self).resolver_after_import, type(self).resolver_before_import)

    def test_history_requires_login_and_forwards_date_filters(self):
        self.assertEqual(self.client.get('/api/history/analytics').status_code, 302)
        save_auth(self.path, 'admin', 'a long test password')
        login = self.client.post('/login', json={'username': 'admin', 'password': 'a long test password'})
        self.assertEqual(login.status_code, 200)
        tracker = sys.modules['utils.history_tracker']
        data = {'sessions': [], 'totals': {}, 'cash_history': []}
        with patch.object(tracker, 'get_analytics_data', return_value=data, create=True) as read:
            response = self.client.get('/api/history/analytics?end_date=2026-12-09')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['sessions'], [])
        read.assert_called_once_with(start_date=None, end_date='2026-12-09')

    def test_login_logout_and_failed_password(self):
        save_auth(self.path, "admin", "a long test password")
        with patch.dict(self.web.app.config, {"SECRET_KEY": load_auth(self.path)["secret_key"]}):
            response = self.client.post("/login", json={"username":"admin", "password":"wrong"})
            self.assertFalse(response.json["success"])
            response = self.client.post("/login", json={"username":"admin", "password":"a long test password"})
            self.assertTrue(response.json["success"])
            self.assertIn("HttpOnly", response.headers["Set-Cookie"])
            self.assertIn("SameSite=Lax", response.headers["Set-Cookie"])
            self.assertEqual(self.client.get("/api/accounts/list").status_code, 200)
            self.client.get("/logout")
            self.assertEqual(self.client.get("/api/accounts/list").status_code, 302)

    def test_invalid_json_rejected(self):
        for kwargs in [{"data":"not json", "content_type":"application/json"}, {"json":[]}, {"json":None}]:
            self.assertEqual(self.client.post("/login", **kwargs).status_code, 400)

    def test_login_attempt_limit_preserved(self):
        save_auth(self.path, "admin", "a long test password")
        for _ in range(5):
            self.client.post("/login", json={"username":"admin", "password":"wrong"})
        response = self.client.post("/login", json={"username":"admin", "password":"a long test password"})
        self.assertFalse(response.json["success"])
        self.assertIn("Too many", response.json["error"])


class DashboardSetupTests(unittest.TestCase):
    def test_setup_prompts_once_and_preserves_valid_config(self):
        # Exercise the real setup method without importing its dependency installer.
        import ast
        import types
        source = Path(__file__).resolve().parents[1] / "zeiflow_engines/setup_engine.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "ZeiFlowSetupEngine")
        method = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "ensure_config_files")
        module = ast.fix_missing_locations(ast.Module(body=[method], type_ignores=[]))
        with tempfile.TemporaryDirectory() as folder:
            from settings_config import complete_settings
            template = source.parents[1] / 'config/settings.example.json'
            (Path(folder) / 'settings.example.json').write_bytes(template.read_bytes())
            prompt = unittest.mock.Mock()
            prompt.ask.side_effect = ["admin", "a long test password", "a long test password"]
            namespace = {"os":os, "json":json, "load_auth":load_auth, "save_auth":save_auth,
                         "Prompt":prompt, "state":types.SimpleNamespace(CONFIG_DIR=folder),
                         "complete_settings":complete_settings}
            exec(compile(module, str(source), "exec"), namespace)
            engine = types.SimpleNamespace(_console_log=lambda *args:None)
            self.assertTrue(namespace["ensure_config_files"](engine))
            auth = Path(folder) / "auth.json"
            before = auth.read_bytes()
            self.assertTrue(verify_password("a long test password", load_auth(auth)["password_hash"]))
            namespace["ensure_config_files"](engine)
            self.assertEqual(auth.read_bytes(), before)
            self.assertEqual(prompt.ask.call_count, 3)

    def test_dashboard_binds_only_loopback(self):
        import ast
        source = Path(__file__).resolve().parents[1] / "zeiflow.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        function = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "run_dashboard")
        call = function.body[0].value
        self.assertEqual(next(k.value.value for k in call.keywords if k.arg == "host"), "127.0.0.1")


if __name__ == "__main__":
    unittest.main()
