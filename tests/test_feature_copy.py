import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from dashboard.account_store import AccountStore, ConflictError, account_key
from dashboard.feature_copy import FeatureCopy
from dashboard.runtime import AccountRuntime


class FeatureCopyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'config'
        self.root.mkdir()
        self.store = AccountStore(self.root)
        self.service = FeatureCopy(self.store)
        template = json.loads((Path(__file__).resolve().parents[1] / 'config/settings.example.json').read_text())
        self.write('settings.example.json', template)
        self.write('settings.json', template)
        self.accounts = [{'name': 'Synthetic ' + str(i), 'token': 'synthetic-token-' + str(i), 'channels': [str(123456780+i)], 'proxy_id': 'proxy-' + str(i)} for i in range(4)]
        self.keys = [account_key(account) for account in self.accounts]
        self.write('accounts.json', {'accounts': self.accounts, 'keep': False})
        self.write('auth.json', {'private': 'auth-fixture'})
        self.write('proxies.json', {'proxies': [], 'keep': 42})
        for index, key in enumerate(self.keys):
            self.write('settings_' + key + '.json', {
                'commands': {'hunt': {'enabled': index == 0, 'custom': 'own-' + str(index)},
                             'giveaway': {'enabled': index == 0, 'channels': ['own-channel-' + str(index)]}},
                'security': {'webhook': {'url': 'private-' + str(index)}, 'custom': index},
                'core': {'prefix': 'own-' + str(index)}, 'custom': {'keep': index}})

    def write(self, name, value):
        (self.root / name).write_text(json.dumps(value), encoding='utf-8')

    def files(self):
        return {p.name: p.read_bytes() for p in self.root.iterdir()}

    def preview(self, targets=None):
        return self.service.preview(self.keys[0], targets or self.keys[1:3])

    def payload(self, preview=None, targets=None):
        preview = preview or self.preview(targets)
        return {'source': self.keys[0], 'targets': targets or self.keys[1:3], 'plan': preview['plan'], 'confirmation': 'SALIN'}

    def test_preview_is_read_only_and_does_not_expose_values(self):
        before = self.files()
        preview = self.preview()
        self.assertEqual(len(preview['targets']), 2)
        self.assertGreater(preview['targets'][0]['count'], 0)
        text = json.dumps(preview)
        for value in ('synthetic-token', 'private-', 'own-channel', 'auth-fixture'):
            self.assertNotIn(value, text)
        self.assertEqual(before, self.files())
        self.assertFalse((self.root.parent / 'backups').exists())

    def test_copy_preserves_identity_channels_security_unknown_fields_and_source(self):
        before = self.files()
        configs = {key: self.store.settings(key) for key in self.keys}
        payload = self.payload()
        payload['settings'] = {'security': {'enabled': False}, 'token': 'tampered'}
        result = self.service.apply(payload)
        self.assertEqual(result['changed'], 2)
        for key in self.keys[1:3]:
            cfg = self.store.settings(key)
            self.assertTrue(cfg['commands']['hunt']['enabled'])
            self.assertEqual(cfg['commands']['giveaway']['channels'], configs[key]['commands']['giveaway']['channels'])
            self.assertEqual(cfg['security'], configs[key]['security'])
            self.assertEqual(cfg['core'], configs[key]['core'])
            self.assertEqual(cfg['custom'], configs[key]['custom'])
            self.assertEqual(cfg['commands']['hunt']['custom'], configs[key]['commands']['hunt']['custom'])
        allowed = {'settings_' + key + '.json' for key in self.keys[1:3]}
        for name, data in before.items():
            if name not in allowed:
                self.assertEqual((self.root / name).read_bytes(), data)

    def test_stale_preview_and_missing_confirmation_write_nothing(self):
        payload = self.payload()
        with self.assertRaises(ValueError):
            self.service.apply(dict(payload, confirmation=''))
        path = self.root / ('settings_' + self.keys[1] + '.json')
        cfg = json.loads(path.read_text());cfg['security']['custom'] = 'edited elsewhere'
        self.write(path.name, cfg)
        before = self.files()
        with self.assertRaises(ConflictError):
            self.service.apply(payload)
        self.assertEqual(self.files(), before)
        self.assertFalse((self.root.parent / 'backups').exists())

    def test_bad_selection_is_rejected(self):
        for targets in ([], [self.keys[0]], [self.keys[1], self.keys[1]], ['unknown'], 'not-list'):
            with self.subTest(targets=targets), self.assertRaises(ValueError):
                self.service.preview(self.keys[0], targets)

    def test_shared_legacy_config_is_not_modified_for_unselected_account(self):
        for index in (1, 3):
            (self.root / ('settings_' + self.keys[index] + '.json')).unlink()
            self.accounts[index]['user_id'] = '42'
        self.write('accounts.json', {'accounts': self.accounts})
        self.write('settings_42.json', {'commands': {'hunt': {'enabled': False}}, 'security': {'custom': 'legacy'}})
        legacy = (self.root / 'settings_42.json').read_bytes()
        self.service.apply(self.payload(targets=[self.keys[1]]))
        self.assertEqual((self.root / 'settings_42.json').read_bytes(), legacy)
        self.assertTrue(self.store.settings(self.keys[1])['commands']['hunt']['enabled'])
        self.assertFalse(self.store.settings(self.keys[3])['commands']['hunt']['enabled'])

    def test_write_failure_rolls_back_exact_bytes(self):
        before = self.files()
        real_write = self.store._write
        calls = 0
        def fail_second(path, value):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError('synthetic failure')
            return real_write(path, value)
        with patch.object(self.store, '_write', side_effect=fail_second), self.assertRaises(RuntimeError):
            self.service.apply(self.payload())
        self.assertEqual(before, self.files())

    def test_failed_batch_removes_only_new_files_it_created(self):
        for key in self.keys[1:3]:
            (self.root / ('settings_' + key + '.json')).unlink()
        path = self.root / ('settings_' + self.keys[0] + '.json')
        source = json.loads(path.read_text());source['commands']['hunt']['enabled'] = False
        self.write(path.name, source)
        before = self.files()
        real_write = self.store._write
        calls = 0
        def fail_second(target, cfg):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError('synthetic')
            real_write(target, cfg)
        with patch.object(self.store, '_write', side_effect=fail_second), self.assertRaises(RuntimeError):
            self.service.apply(self.payload())
        self.assertEqual(before, self.files())

    def test_active_target_prevents_entire_batch(self):
        runtime = AccountRuntime(self.store)
        before = self.files()
        record = runtime._record(self.keys[2]);record['bot'] = object()
        try:
            with self.assertRaises(ValueError):
                runtime.call(runtime.copy_features(self.service, self.payload()))
            self.assertEqual(before, self.files())
        finally:
            record['bot'] = None
            runtime.close()

    def test_security_hold_and_runtime_status_are_not_cleared_by_copy(self):
        runtime = AccountRuntime(self.store)
        record = runtime._record(self.keys[1])
        record.update(status='attention', security_hold=True, reason='Needs manual handling')
        before = dict(record)
        try:
            result = runtime.call(runtime.copy_features(self.service, self.payload()))
            self.assertEqual(result['changed'], 2)
            self.assertEqual(before, record)
        finally:
            runtime.close()

    def test_noop_does_not_rewrite_file_or_create_backup(self):
        self.service.apply(self.payload())
        before = self.files()
        result = self.service.apply(self.payload())
        self.assertEqual(result, {'changed': 0, 'backup': None})
        self.assertEqual(before, self.files())

    def test_inherited_security_stays_inherited_in_new_target_file(self):
        target = self.keys[1]
        (self.root / ('settings_' + target + '.json')).unlink()
        source_path = self.root / ('settings_' + self.keys[0] + '.json')
        source = json.loads(source_path.read_text());source['commands']['hunt']['enabled'] = False
        self.write(source_path.name, source)
        self.service.apply(self.payload(targets=[target]))
        stored = json.loads((self.root / ('settings_' + target + '.json')).read_text())
        self.assertNotIn('security', stored)
        self.assertNotIn('core', stored)
        self.assertNotIn('channels', stored['commands'].get('giveaway', {}))
        global_cfg = json.loads((self.root / 'settings.json').read_text())
        global_cfg['security']['enabled'] = False
        self.write('settings.json', global_cfg)
        self.assertFalse(self.store.settings(target)['security']['enabled'])
