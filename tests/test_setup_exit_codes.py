import argparse
import ast
import asyncio
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch


class SetupExitCodeTests(unittest.TestCase):
    def setUp(self):
        source = Path(__file__).resolve().parents[1] / 'zeiflow_setup.py'
        tree = ast.parse(source.read_text(encoding='utf-8'))
        functions = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                     and n.name in ('main', 'quick_start')]
        self.engine = Mock()
        self.console = Mock()
        self.account_manager = Mock()
        self.namespace = {'argparse': argparse, 'asyncio': asyncio, 'sys': sys,
                          'engine': self.engine, 'console': self.console,
                          'subprocess': Mock(), 'account_manager': self.account_manager}
        exec(compile(ast.Module(body=functions, type_ignores=[]), str(source), 'exec'), self.namespace)

    def invoke(self, flag):
        with patch.object(sys, 'argv', ['zeiflow_setup.py', flag]), patch.dict(sys.modules, {'rich': types.ModuleType('rich')}):
            with self.assertRaises(SystemExit) as result:
                self.namespace['main']()
        return result.exception.code

    def test_failed_initial_setup_exits_nonzero_without_continuing(self):
        self.engine.environment_healthy.return_value = False
        self.engine.run_full_setup.return_value = False
        for flag in ['--setup-only', '--quick']:
            with self.subTest(flag=flag):
                self.assertEqual(self.invoke(flag), 1)
        self.engine.load_accounts.assert_not_called()
        self.account_manager.assert_not_called()
        self.assertFalse(any('Setup completed' in str(call) for call in self.console.print.call_args_list))

    def test_successful_initial_setup_only_exits_zero(self):
        self.engine.environment_healthy.return_value = False
        self.engine.run_full_setup.return_value = True
        self.assertEqual(self.invoke('--setup-only'), 0)
        self.engine.run_full_setup.assert_called_once_with(force_bootstrap=True)
        self.engine.load_accounts.assert_not_called()

    def test_healthy_setup_only_exits_zero_without_reinstall(self):
        self.engine.environment_healthy.return_value = True
        self.assertEqual(self.invoke('--setup-only'), 0)
        self.engine.run_full_setup.assert_not_called()
        self.engine.ensure_config_files.assert_called_once()

    def test_healthy_environment_still_rejects_failed_config_check(self):
        self.engine.environment_healthy.return_value = True
        self.engine.ensure_config_files.return_value = False
        self.assertEqual(self.invoke('--setup-only'), 1)
        self.engine.run_full_setup.assert_not_called()

    def test_quick_setup_failure_after_healthy_check_exits_nonzero(self):
        self.engine.environment_healthy.return_value = True
        self.engine.run_full_setup.return_value = False
        self.assertEqual(self.invoke('--quick'), 1)
        self.engine.load_accounts.assert_not_called()

    def test_quick_without_accounts_exits_nonzero_without_launch(self):
        self.engine.environment_healthy.return_value = True
        self.engine.run_full_setup.return_value = True
        self.engine.load_accounts.return_value = []
        async def cancel_accounts(**kwargs):
            return None
        self.namespace['account_manager'] = cancel_accounts
        self.assertEqual(self.invoke('--quick'), 1)
        self.engine.load_proxies.assert_not_called()


if __name__ == '__main__':
    unittest.main()
