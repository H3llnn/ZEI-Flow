import ast
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from settings_config import complete_settings


class SettingsConfigTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.defaults = json.loads((Path(__file__).resolve().parents[1] / 'config/settings.example.json').read_text(encoding='utf-8'))
        (self.root / 'settings.example.json').write_text(json.dumps(self.defaults), encoding='utf-8')
        self.target = self.root / 'settings.json'

    def test_new_install_uses_complete_template(self):
        changed, backup = complete_settings(self.root)
        self.assertTrue(changed)
        self.assertIsNone(backup)
        self.assertEqual(json.loads(self.target.read_text(encoding='utf-8')), self.defaults)

    def test_minimal_settings_completed_preserving_values_and_private_files(self):
        old = {'core': {'monitor_bot_id': 'custom'}, 'commands': {'hunt': {'enabled': False, 'cooldown': [99, 100]}},
               'gambling': {'bet_strategy': 'flat', 'max_bet': 100000}, 'custom': None}
        original = json.dumps(old).encode()
        self.target.write_bytes(original)
        private = {'accounts.json': b'{"accounts":[{"token":"synthetic-test-only"}]}',
                   'proxies.json': b'{"proxies":[]}', 'auth.json': b'synthetic-auth-bytes',
                   'settings_custom.json': b'private-account-settings'}
        for name, data in private.items():
            (self.root / name).write_bytes(data)
        changed, backup = complete_settings(self.root)
        self.assertTrue(changed)
        self.assertEqual(backup.read_bytes(), original)
        result = json.loads(self.target.read_text(encoding='utf-8'))
        self.assertEqual(result['core']['monitor_bot_id'], 'custom')
        self.assertFalse(result['commands']['hunt']['enabled'])
        self.assertEqual(result['commands']['hunt']['cooldown'], [99, 100])
        for key, value in old['gambling'].items():
            self.assertEqual(result['gambling'][key], value)
        self.assertIsNone(result['custom'])
        self.assertEqual(set(result), set(self.defaults) | {'custom'})
        for name, data in private.items():
            self.assertEqual((self.root / name).read_bytes(), data)
        completed = self.target.read_bytes()
        self.assertEqual(complete_settings(self.root), (False, None))
        self.assertEqual(self.target.read_bytes(), completed)
        self.assertEqual(len(list(self.root.glob('*.bak'))), 1)

    def test_invalid_existing_json_or_root_is_not_replaced(self):
        for data in [b'{broken', b'[]', b'null']:
            with self.subTest(data=data):
                self.target.write_bytes(data)
                with self.assertRaises(ValueError):
                    complete_settings(self.root)
                self.assertEqual(self.target.read_bytes(), data)
                self.assertEqual(list(self.root.glob('*.bak')), [])

    def test_failed_replace_preserves_original_and_backup(self):
        original = b'{"commands":{}}'
        self.target.write_bytes(original)
        with patch('settings_config.os.replace', side_effect=OSError('synthetic failure')):
            with self.assertRaises(OSError):
                complete_settings(self.root)
        self.assertEqual(self.target.read_bytes(), original)
        self.assertEqual(next(self.root.glob('*.bak')).read_bytes(), original)
        self.assertEqual(list(self.root.glob('*.tmp')), [])

    def test_setup_stops_when_config_completion_fails(self):
        source = Path(__file__).resolve().parents[1] / 'zeiflow_engines/setup_engine.py'
        tree = ast.parse(source.read_text(encoding='utf-8'))
        method = next(node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == 'run_full_setup')
        namespace = {}
        exec(compile(ast.Module(body=[method], type_ignores=[]), str(source), 'exec'), namespace)
        engine = Mock()
        engine.ensure_config_files.return_value = False
        self.assertFalse(namespace['run_full_setup'](engine))
        engine.environment_healthy.assert_not_called()
        engine.run_bootstrap.assert_not_called()


if __name__ == '__main__':
    unittest.main()
