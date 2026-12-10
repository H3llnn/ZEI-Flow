import ast
import os
import types
import unittest
from importlib.metadata import PackageNotFoundError
from pathlib import Path
from unittest.mock import Mock


ROOT = Path(__file__).resolve().parents[1]


class DependencyPinTests(unittest.TestCase):
    def setUp(self):
        source = ROOT / 'zeiflow_engines/setup_engine.py'
        tree = ast.parse(source.read_text(encoding='utf-8'))
        original = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'ZeiFlowSetupEngine')
        methods = [n for n in original.body if isinstance(n, ast.FunctionDef) and n.name in
                   ('_package_version_ok', '_pins_satisfied', 'run_bootstrap', 'environment_healthy')]
        cls = ast.ClassDef(name='Engine', bases=[], keywords=[], body=methods, decorator_list=[])
        self.versions = {}
        def installed_version(name):
            if name not in self.versions:
                raise PackageNotFoundError(name)
            return self.versions[name]
        self.process = Mock()
        namespace = {'os': os, 'version': installed_version, 'PackageNotFoundError': PackageNotFoundError,
                     'subprocess': self.process, 'sys': types.SimpleNamespace(executable='isolated-python'),
                     'time': Mock(), 'is_termux': lambda: False, 'load_auth': lambda path: {'configured': True},
                     'state': types.SimpleNamespace(CONFIG_DIR='synthetic')}
        exec(compile(ast.fix_missing_locations(ast.Module(body=[cls], type_ignores=[])), str(source), 'exec'), namespace)
        self.engine = namespace['Engine']()
        self.engine._read_requirements = Mock(return_value=[('aiohttp', 'aiohttp==3.12.15'), ('rich', 'rich==14.2.0')])
        self.engine._installed_packages = Mock(return_value={'aiohttp', 'rich'})
        self.engine._package_import_ok = Mock(return_value=True)
        self.engine._console_log = Mock()
        self.engine.check_python = Mock(return_value=True)
        self.engine.verify_imports = Mock(return_value=True)
        def install(args, **kwargs):
            name, value = args[4].split('==')
            self.versions[name] = value
            return types.SimpleNamespace(returncode=0)
        self.process.run.side_effect = install

    def test_importable_wrong_versions_are_installed_to_pins(self):
        self.versions.update(aiohttp='3.14.5', rich='15.0.0')
        self.assertTrue(self.engine.run_bootstrap())
        self.assertEqual(self.versions, {'aiohttp': '3.12.15', 'rich': '14.2.0'})
        self.assertEqual(self.process.run.call_count, 2)
        self.engine._package_import_ok.assert_not_called()

    def test_matching_pins_skip_reinstallation(self):
        self.versions.update(aiohttp='3.12.15', rich='14.2.0')
        self.assertTrue(self.engine.run_bootstrap())
        self.process.run.assert_not_called()

    def test_missing_pinned_metadata_requires_installation(self):
        self.assertTrue(self.engine.run_bootstrap())
        self.assertEqual(self.process.run.call_count, 2)

    def test_unpinned_existing_package_keeps_existing_behavior(self):
        self.engine._read_requirements.return_value = [('nopecha', 'nopecha')]
        self.assertTrue(self.engine.run_bootstrap())
        self.process.run.assert_not_called()

    def test_pip_success_with_wrong_final_versions_is_failure(self):
        self.versions.update(aiohttp='3.14.5', rich='15.0.0')
        self.process.run.side_effect = lambda *args, **kwargs: types.SimpleNamespace(returncode=0)
        self.assertFalse(self.engine.run_bootstrap())

    def test_failed_installation_is_not_reported_as_success(self):
        self.process.run.side_effect = lambda *args, **kwargs: types.SimpleNamespace(returncode=1)
        self.assertFalse(self.engine.run_bootstrap())
        self.assertEqual(self.process.run.call_count, 4)

    def test_environment_with_importable_wrong_versions_is_unhealthy(self):
        self.versions.update(aiohttp='3.14.5', rich='15.0.0')
        self.assertFalse(self.engine.environment_healthy())
        self.engine.verify_imports.assert_not_called()

    def test_rich_bootstrap_fallback_matches_requirements_pin(self):
        pin = next(line.strip() for line in (ROOT / 'requirements.txt').read_text().splitlines() if line.startswith('rich=='))
        for name in ['zeiflow_setup.py', 'zeiflow_engines/setup_engine.py']:
            tree = ast.parse((ROOT / name).read_text(encoding='utf-8'))
            installs = [n.args[0] for n in ast.walk(tree) if isinstance(n, ast.Call)
                        and isinstance(n.func, ast.Attribute) and n.func.attr == 'run' and n.args
                        and isinstance(n.args[0], ast.List)]
            fallbacks = [args.elts[-1].value for args in installs if isinstance(args.elts[-1], ast.Constant)
                         and isinstance(args.elts[-1].value, str) and args.elts[-1].value.startswith('rich')]
            self.assertEqual(fallbacks, [pin], name)


if __name__ == '__main__':
    unittest.main()
