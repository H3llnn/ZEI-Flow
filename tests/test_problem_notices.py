from concurrent.futures import ThreadPoolExecutor
import json
import shlex
import types
import unittest
from unittest.mock import patch

from utils.problem_notices import NoticeRegistry, account_notices, prepare_notice, termux_action


KEY = 'acc_' + 'a' * 24


class ProblemNoticeTests(unittest.TestCase):
    def security(self, key=KEY):
        return types.SimpleNamespace(notification_title='ZeiFlow', bot=types.SimpleNamespace(
            workspace_account_id=key, workspace_account_name='Test synthetic-secret https://private.invalid/x',
            token='synthetic-secret', config={'keep': [False, 42]}))

    def test_duplicate_variants_escalation_resolution_and_accounts(self):
        security = self.security()
        before = json.dumps(security.bot.config)
        first = prepare_notice(security, 'DM Captcha detected!')
        self.assertNotIn('synthetic-secret', first['message'])
        self.assertNotIn('private.invalid', first['message'])
        self.assertIsNone(prepare_notice(security, 'AI Solver failed! Solve manually.'))
        self.assertIsNone(prepare_notice(security, 'Captcha warning 2/3 detected!'))
        self.assertIsNotNone(prepare_notice(security, 'Ban detected!'))
        self.assertIsNone(prepare_notice(security, 'DM Captcha detected!'))
        other = self.security('acc_' + 'b' * 24)
        self.assertIsNotNone(prepare_notice(other, 'Captcha detected!'))
        security._notice_registry.resolve(KEY)
        again = prepare_notice(security, 'Captcha detected!')
        self.assertEqual(first['id'], again['id'])
        self.assertEqual(before, json.dumps(security.bot.config))

    def test_success_is_quiet_and_rearms_verification(self):
        security = self.security()
        self.assertIsNotNone(prepare_notice(security, 'Captcha detected!'))
        self.assertIsNone(prepare_notice(security, 'service solved successfully!'))
        self.assertIsNotNone(prepare_notice(security, 'Captcha detected!'))

    def test_registry_claim_is_thread_safe_and_channels_are_independent(self):
        registry = NoticeRegistry()
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: registry.claim(KEY, 'verification'), range(40)))
        self.assertEqual(sum(results), 1)
        self.assertTrue(registry.claim(KEY, 'verification', 'sound'))
        registry.resolve(KEY, 'verification')
        self.assertFalse(registry.has(KEY, 'verification'))

    def test_action_has_only_fixed_executable_and_validated_account_url(self):
        url = 'http://127.0.0.1:8000/#akun/' + KEY
        with patch('utils.problem_notices.shutil.which', return_value='/termux path/bin/termux-open-url'):
            self.assertEqual(shlex.split(termux_action(url)), ['/termux path/bin/termux-open-url', url])
        for bad in ['https://evil.invalid', url + '; echo BAD', 'http://127.0.0.1:8000/#akun/unknown']:
            with self.assertRaises(ValueError):
                termux_action(bad)

    def test_dashboard_allowlist_and_notices_clear_when_recovered(self):
        rows = [{'id': KEY, 'name': '<script>synthetic-secret</script>', 'status': 'attention', 'reason': 'synthetic-secret', 'raw': 'private'}]
        accounts = [{'token': 'synthetic-secret'}]
        original = json.dumps(rows)
        result = account_notices(rows, accounts)
        self.assertEqual(result[0]['account_id'], KEY)
        self.assertNotIn('synthetic-secret', json.dumps(result))
        self.assertNotIn('raw', result[0])
        self.assertEqual(json.dumps(rows), original)
        self.assertEqual(account_notices([dict(rows[0], status='running')], accounts), [])
