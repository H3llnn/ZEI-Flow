import asyncio
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from dashboard.updater import WorkspaceUpdater


OLD='a'*40
NEW='b'*40


class Runtime:
    def __init__(self):
        self.records = {'old': {}}
        self.events=[]
        self.active=False

    def call(self, operation, timeout=5):
        return asyncio.run(operation)

    async def backup_operation(self, service, kind='manual'):
        if self.active:
            raise ValueError('Hentikan semua akun dahulu.')
        self.events.append('backup')
        return {'id':'workspace-test-safety'}


class UpdaterTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.runtime=Runtime()
        self.restart=Mock()
        self.updater=WorkspaceUpdater(self.root,self.runtime,Mock(),self.restart)
        self.head=OLD
        self.dirty=False
        self.origin=self.updater.ORIGIN
        self.commands=[]
        def command(args, timeout=60):
            self.commands.append(args)
            if args[0]!='git':
                self.runtime.events.append('setup')
                return ''
            values=args[1:]
            if values[:2]==['remote','get-url']:return self.origin
            if values[:1]==['branch']:return 'main'
            if values[:1]==['status']:return ' M source.py' if self.dirty else ''
            if values==['rev-parse','HEAD']:return self.head
            if values[:1]==['rev-parse']:return NEW
            if values[:1]==['log']:return 'A sample update\nAnother fix'
            if values[:1]==['merge']:
                self.runtime.events.append('merge')
                self.head=NEW
            return ''
        self.updater.command=command

    def check(self):
        thread=self.updater.start('check')
        thread.join(3)
        self.assertFalse(thread.is_alive())

    def install(self):
        thread=self.updater.start('install',NEW)
        thread.join(3)
        self.assertFalse(thread.is_alive())

    def test_check_then_update_backups_before_merge_and_setup(self):
        self.check()
        self.assertEqual(self.updater.snapshot()['status'],'ready')
        self.assertTrue(self.updater.snapshot()['available'])
        self.assertFalse(self.restart.called)
        self.install()
        self.assertEqual(self.runtime.events,['backup','merge','setup'])
        self.restart.assert_called_once()
        state=json.loads(self.updater.result_file.read_text())
        self.assertEqual(state['status'],'restarting')
        self.assertEqual(state['backup'],'workspace-test-safety')
        self.assertEqual(self.runtime.records,{})

    def test_no_install_without_checked_target(self):
        with self.assertRaises(ValueError):self.updater.start('install',NEW)
        self.check()
        with self.assertRaises(ValueError):self.updater.start('install',OLD)

    def test_dirty_source_or_wrong_remote_blocks_fetch(self):
        for field,value in [('dirty',True),('origin','https://example.invalid/repo')]:
            with self.subTest(field=field):
                setattr(self,field,value)
                self.check()
                self.assertEqual(self.updater.snapshot()['status'],'error')
                self.assertFalse(any('fetch' in cmd for cmd in self.commands))
                self.dirty=False
                self.origin=self.updater.ORIGIN

    def test_active_account_blocks_install_before_merge(self):
        self.check()
        self.runtime.active=True
        self.install()
        self.assertEqual(self.updater.snapshot()['status'],'error')
        self.assertEqual(self.runtime.events,[])
        self.restart.assert_not_called()

    def test_setup_failure_keeps_backup_and_does_not_restart(self):
        self.check()
        original=self.updater.command
        def fail_setup(args,timeout=60):
            if args[0]!='git':raise OSError('synthetic-secret-in-error')
            return original(args,timeout)
        self.updater.command=fail_setup
        self.install()
        state=self.updater.snapshot()
        self.assertEqual(state['status'],'error')
        self.assertEqual(state['backup'],'workspace-test-safety')
        self.assertNotIn('synthetic-secret',json.dumps(state))
        self.restart.assert_not_called()

    def test_command_uses_fixed_argv_and_does_not_expose_output(self):
        updater=WorkspaceUpdater(self.root,self.runtime,Mock(),self.restart)
        with patch('dashboard.updater.subprocess.run',return_value=Mock(returncode=1,stdout='private-token',stderr='private-token')) as run:
            with self.assertRaises(ValueError) as error:updater.git('fetch','origin','main')
        self.assertNotIn('private-token',str(error.exception))
        self.assertEqual(run.call_args.args[0],['git','fetch','origin','main'])
        self.assertFalse(run.call_args.kwargs.get('shell',False))

    def test_interrupted_update_is_reported_after_restart(self):
        self.updater.set_state(persist=True,status='updating',backup='workspace-test-safety')
        restarted=WorkspaceUpdater(self.root,self.runtime,Mock(),self.restart)
        self.assertEqual(restarted.snapshot()['status'],'error')
        self.assertEqual(restarted.snapshot()['backup'],'workspace-test-safety')


if __name__=='__main__':unittest.main()
