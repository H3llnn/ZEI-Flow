import ast
import asyncio
import os
import subprocess
import time
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch


class TermuxNotificationTests(unittest.TestCase):
    def setUp(self):
        # Compile the actual notification methods without importing Discord or bot state.
        source = Path(__file__).resolve().parents[1] / 'cogs/security.py'
        tree = ast.parse(source.read_text(encoding='utf-8'))
        helper = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == '_run_termux_command')
        cog = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'Security')
        methods = [n for n in cog.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                   and n.name in ('_show_desktop_notification', 'play_beep', '_send_webhook')]
        self.notify = Mock()
        self.thread = Mock()
        self.thread.Thread.side_effect = lambda target, **kwargs: types.SimpleNamespace(start=target)
        self.requests = Mock()
        namespace = {'subprocess': subprocess, 'os': os, 'notification': self.notify, 'threading': self.thread, 'requests': self.requests, 'time': time}
        module = ast.Module(body=[helper, *methods], type_ignores=[])
        exec(compile(module, str(source), 'exec'), namespace)
        self.show = namespace['_show_desktop_notification']
        self.beep = namespace['play_beep']
        self.webhook = namespace['_send_webhook']
        self.mobile = {'enabled': True, 'tts': {'enabled': True}}
        self.bot = types.SimpleNamespace(is_mobile=True, config={'security': {'notifications': {'mobile': self.mobile}}})
        self.security = types.SimpleNamespace(bot=self.bot, notifications_enabled=True,
                                              notification_title='Title " ; $(echo title)',
                                              beep_file='/data/example folder/beep " ; test.mp3')

    def test_shell_syntax_and_option_like_messages_remain_single_arguments(self):
        messages = ['normal text', '"; echo BAD; #', '$(echo BAD) `echo BAD` & | > file\nnext', '-h', 'Pesan aman ✓']
        for message in messages:
            with self.subTest(message=message), patch.object(subprocess, 'run') as run, patch.object(os, 'system') as shell:
                from utils.problem_notices import registry_for
                registry_for(self.security).resolve('legacy')
                self.bot.username = message
                self.show(self.security, message)
                self.assertEqual(run.call_count, 4)
                calls = run.call_args_list
                args = calls[0].args[0]
                rendered = args[args.index('--content') + 1]
                self.assertEqual(args[:4], ['termux-notification', '--title', self.security.notification_title, '--content'])
                self.assertIn('Periksa pesan Discord', rendered)
                self.assertIn('--alert-once', args)
                self.assertNotIn(message, args[args.index('--action') + 1])
                self.assertEqual(calls[1].args[0], ['termux-vibrate', '-d', '500'])
                self.assertEqual(calls[2].args[0], ['termux-toast', '-b', 'black', '-c', 'white', '-g', 'middle', '--', rendered])
                self.assertEqual(calls[3].args[0], ['termux-tts-speak', '--', rendered])
                for call in calls:
                    self.assertIs(call.kwargs['shell'], False)
                    self.assertIs(call.kwargs['check'], False)
                shell.assert_not_called()

    def test_missing_command_and_nonzero_exit_do_not_stop_other_notifications(self):
        with patch.object(subprocess, 'run', side_effect=[FileNotFoundError(), types.SimpleNamespace(returncode=1), None, None]) as run:
            self.show(self.security, 'message')
            self.assertEqual(run.call_count, 4)

    def test_disabled_notifications_do_not_launch_commands(self):
        with patch.object(subprocess, 'run') as run:
            self.security.notifications_enabled = False
            self.show(self.security, 'message')
            self.security.notifications_enabled = True
            self.mobile['enabled'] = False
            self.show(self.security, 'message')
            run.assert_not_called()
            self.mobile['enabled'] = True
            self.show(self.security, 'message')
            self.assertGreater(run.call_count, 0)

    def test_optional_channels_respect_settings(self):
        self.mobile.update(vibrate={'enabled': False}, toast={'enabled': False}, tts={'enabled': False})
        with patch.object(subprocess, 'run') as run:
            self.show(self.security, 'message')
            self.assertEqual(run.call_count, 1)
            self.assertEqual(run.call_args.args[0][0], 'termux-notification')

    def test_desktop_notification_stays_on_desktop_backend(self):
        self.bot.is_mobile = False
        with patch.object(subprocess, 'run') as run:
            self.show(self.security, 'desktop message')
            run.assert_not_called()
            self.notify.notify.assert_called_once()
            self.assertIn('Detail: http://127.0.0.1:8000/', self.notify.notify.call_args.kwargs['message'])
            self.assertEqual(self.notify.notify.call_args.kwargs['timeout'], 10)

    def test_beep_path_stays_one_argument_and_missing_file_is_skipped(self):
        with patch.object(subprocess, 'run') as run, patch.object(os.path, 'exists', return_value=True):
            asyncio.run(self.beep(self.security))
            run.assert_called_once_with(['termux-media-player', 'play', self.security.beep_file], shell=False, check=False)
        with patch.object(subprocess, 'run') as run, patch.object(os.path, 'exists', return_value=False):
            asyncio.run(self.beep(self.security))
            run.assert_not_called()

    def test_duplicate_problem_is_quiet_and_click_targets_managed_account(self):
        self.bot.workspace_account_id = 'acc_' + 'a' * 24
        with patch.object(subprocess, 'run') as run:
            self.show(self.security, 'Captcha detected!')
            first = run.call_count
            self.show(self.security, 'DM Captcha detected!')
            self.show(self.security, 'AI Solver failed! Solve manually.')
            self.assertEqual(run.call_count, first)
            args = run.call_args_list[0].args[0]
            self.assertIn('#akun/acc_' + 'a' * 24, args[args.index('--action') + 1])
            self.show(self.security, 'service solved successfully!')
            self.show(self.security, 'Captcha detected!')
            self.assertEqual(run.call_count, first * 2)

    def test_repeated_beep_only_plays_once_until_resolved(self):
        with patch.object(subprocess, 'run') as run, patch.object(os.path, 'exists', return_value=True):
            asyncio.run(self.beep(self.security))
            asyncio.run(self.beep(self.security))
            self.assertEqual(run.call_count, 1)

    def test_webhook_dedup_uses_mock_transport_and_respects_disabled_setting(self):
        self.bot.username = 'Synthetic'
        self.bot.config['security']['webhook'] = {'enabled': False, 'url': 'https://synthetic.invalid/webhook'}
        self.webhook(self.security, 'CAPTCHA WARNING', 'synthetic')
        self.requests.post.assert_not_called()
        self.bot.config['security']['webhook']['enabled'] = True
        self.webhook(self.security, 'CAPTCHA WARNING', 'synthetic')
        self.webhook(self.security, 'DM CAPTCHA', 'different message, same incident')
        self.assertEqual(self.requests.post.call_count, 1)
        self.webhook(self.security, 'BAN DETECTED', 'synthetic escalation')
        self.assertEqual(self.requests.post.call_count, 2)


if __name__ == '__main__':
    unittest.main()
