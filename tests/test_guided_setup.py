import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from zeiflow_onboarding import backup_config, run_guided, termux_shortcuts, windows_shortcut


class GuidedSetupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'project with spaces'
        self.root.mkdir()
        self.config = self.root / 'config'
        self.config.mkdir()
        for name in ('accounts.json', 'auth.json', 'settings.json', 'proxies.json'):
            (self.config / name).write_text(json.dumps({'private': 'synthetic-secret', 'custom': [False, 42]}))
        self.before = {p.name: p.read_bytes() for p in self.config.iterdir()}

    def assert_preserved(self):
        self.assertEqual(self.before, {p.name: p.read_bytes() for p in self.config.iterdir()})

    def test_backup_is_unique_and_exact_without_config_changes(self):
        first, second = backup_config(self.root), backup_config(self.root)
        self.assertNotEqual(first, second)
        for name, value in self.before.items():
            self.assertEqual((first / 'config' / name).read_bytes(), value)
        self.assert_preserved()

    def test_termux_repeat_install_quotes_paths_and_rejects_foreign_shortcut(self):
        prefix, home = self.root / 'usr', self.root / 'home'
        python = prefix / 'bin' / 'python'
        targets = termux_shortcuts(self.root, python, prefix, home)
        content = [p.read_bytes() for p in targets]
        termux_shortcuts(self.root, python, prefix, home)
        self.assertEqual(content, [p.read_bytes() for p in targets])
        self.assertIn(b"'", content[0])
        self.assertIn(b'"$@"', content[1])
        self.assertNotIn(b'--quick', content[1])
        targets[1].write_text('foreign file')
        targets[0].write_text('# ZeiFlow workspace launcher\noriginal')
        with self.assertRaises(ValueError):
            termux_shortcuts(self.root, python, prefix, home)
        self.assertEqual(targets[1].read_text(), 'foreign file')
        self.assertEqual(targets[0].read_text(), '# ZeiFlow workspace launcher\noriginal')
        self.assert_preserved()

    def test_setup_failure_stops_before_shortcuts_and_launch(self):
        with patch('zeiflow_launcher.existing_dashboard', return_value=False), patch('builtins.input', return_value='y'), patch('builtins.print'), patch('zeiflow_onboarding.subprocess.run', return_value=Mock(returncode=1)) as run:
            self.assertEqual(run_guided(self.root), 1)
        self.assertEqual(run.call_count, 1)
        self.assertIn('--setup-only', run.call_args.args[0])
        self.assertEqual(len(list((self.root / 'backups/guided-setup').iterdir())), 1)
        self.assert_preserved()

    def test_running_dashboard_skips_setup_and_can_decline_all_writes(self):
        with patch('zeiflow_launcher.existing_dashboard', return_value=True), patch('builtins.input', return_value='n'), patch('builtins.print'), patch('zeiflow_onboarding.subprocess.run') as run:
            self.assertEqual(run_guided(self.root), 0)
        run.assert_not_called()
        self.assertFalse((self.root / 'backups').exists())
        self.assert_preserved()

    def test_windows_paths_are_environment_data_not_powershell_source(self):
        desktop = self.root / 'desktop'
        python = self.root / 'python.exe'
        with patch('zeiflow_onboarding.subprocess.run', return_value=Mock(returncode=0, stdout='shortcut')) as run:
            windows_shortcut(self.root, python, desktop)
        kwargs = run.call_args.kwargs
        self.assertFalse(kwargs['shell'])
        self.assertEqual(kwargs['env']['ZEIFLOW_SHORTCUT_ROOT'], str(self.root))
        self.assertNotIn(str(self.root), run.call_args.args[0][-1])

    def test_installer_finish_skips_setup_and_allows_shortcuts_without_launch(self):
        prefix, home = self.root / 'usr', self.root / 'home'
        with patch.dict(os.environ, {'TERMUX_VERSION': 'test', 'PREFIX': str(prefix)}), patch('zeiflow_onboarding.Path.home', return_value=home), patch('builtins.input', side_effect=['y', 'n']), patch('builtins.print'), patch('zeiflow_onboarding.subprocess.run') as run:
            self.assertEqual(run_guided(self.root, setup_complete=True), 0)
        run.assert_not_called()
        self.assertTrue((prefix / 'bin/zeiflow').is_file())
        self.assertTrue((home / '.shortcuts/ZeiFlow').is_file())
        self.assert_preserved()

    def test_shortcut_launch_only_invokes_dashboard_launcher(self):
        with patch('builtins.input', return_value='y'), patch('builtins.print'), patch('zeiflow_onboarding.windows_shortcut'), patch.dict(os.environ, {'TERMUX_VERSION': 'test', 'PREFIX': str(self.root / 'usr')}), patch('zeiflow_onboarding.Path.home', return_value=self.root / 'home'), patch('zeiflow_onboarding.subprocess.run', return_value=Mock(returncode=0)) as run:
            self.assertEqual(run_guided(self.root, setup_complete=True), 0)
        self.assertEqual(run.call_count, 1)
        self.assertEqual(run.call_args.args[0], [sys.executable, str(self.root / 'zeiflow_launcher.py')])
        self.assertNotIn('--quick', run.call_args.args[0])
        self.assert_preserved()

    @unittest.skipIf(os.name == 'nt', 'POSIX shell execution; Windows COM tested separately')
    def test_generated_shell_wrappers_forward_arguments_without_shell_expansion(self):
        (self.root / 'zeiflow_launcher.py').write_text('import json,sys\nprint(json.dumps(sys.argv[1:]))\n')
        targets = termux_shortcuts(self.root, sys.executable, self.root / 'usr', self.root / 'home')
        arguments = ['argument with spaces', '$(must-not-execute)', "a'b"]
        for target in targets:
            result = subprocess.run(['sh', str(target), *arguments], capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(result.stdout), arguments)
        self.assert_preserved()

    @unittest.skipUnless(os.name == 'nt', 'Windows COM integration only')
    def test_real_windows_shortcut_in_temporary_desktop_only(self):
        desktop = self.root / 'temporary desktop'
        desktop.mkdir()
        windows_shortcut(self.root, sys.executable, desktop)
        target = desktop / 'ZeiFlow.lnk'
        self.assertTrue(target.is_file())
        env = os.environ.copy()
        env['ZEIFLOW_TEST_LINK'] = str(target)
        result = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command',
                                 "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:ZEIFLOW_TEST_LINK); @{target=$s.TargetPath;args=$s.Arguments;root=$s.WorkingDirectory}|ConvertTo-Json"],
                                capture_output=True, text=True, env=env, check=True)
        info = json.loads(result.stdout)
        self.assertEqual(Path(info['target']), Path(sys.executable))
        self.assertEqual(info['args'], subprocess.list2cmdline([str(self.root / 'zeiflow_launcher.py')]))
        self.assertEqual(Path(info['root']), self.root)
        windows_shortcut(self.root, sys.executable, desktop)
        target.write_bytes(b'foreign shortcut')
        with self.assertRaises(ValueError):
            windows_shortcut(self.root, sys.executable, desktop)
        self.assertEqual(target.read_bytes(), b'foreign shortcut')
        self.assert_preserved()
