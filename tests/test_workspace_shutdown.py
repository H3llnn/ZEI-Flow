import ast
import asyncio
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from dashboard.shutdown import WorkspaceShutdown


class ShutdownTests(unittest.TestCase):
    def setUp(self):
        self.events=[]
        events=self.events
        class Runtime:
            def call(self, operation, timeout):return asyncio.run(operation)
            async def stop_all(self):events.append('stop')
        self.runtime=Runtime()
        self.save=Mock(side_effect=lambda:self.events.append('save') or True)
        self.history=Mock(side_effect=lambda:self.events.append('history'))
        self.close=Mock(side_effect=lambda:self.events.append('server'))
        self.shutdown=WorkspaceShutdown(self.runtime,self.save,self.history,self.close)

    def start_and_wait(self):
        with patch('dashboard.shutdown.threading.Timer') as timer:
            timer.return_value.start.side_effect=lambda:timer.call_args.args[1]()
            thread=self.shutdown.start()
            thread.join(3)
            self.assertFalse(thread.is_alive())

    def test_stops_saves_and_closes_in_order(self):
        self.start_and_wait()
        self.assertEqual(self.events,['stop','save','history','server'])
        self.assertTrue(self.shutdown.saved)
        self.assertEqual(self.shutdown.snapshot()['status'],'closing')
        self.assertIsNone(self.shutdown.start())

    def test_stats_failure_keeps_dashboard_open_and_can_retry(self):
        self.save.side_effect=None
        self.save.return_value=False
        self.start_and_wait()
        self.assertEqual(self.shutdown.snapshot()['status'],'error')
        self.close.assert_not_called()
        self.history.assert_not_called()
        self.assertFalse(self.shutdown.saved)
        self.save.return_value=True
        self.start_and_wait()
        self.close.assert_called_once()

    def test_history_failure_does_not_close_or_claim_success(self):
        self.history.side_effect=OSError('private-secret')
        self.start_and_wait()
        self.close.assert_not_called()
        self.assertFalse(self.shutdown.saved)
        self.assertNotIn('private-secret',json.dumps(self.shutdown.snapshot()))

    def test_account_stop_failure_never_saves_or_closes(self):
        self.runtime.call=Mock(side_effect=lambda operation,timeout:(operation.close(), (_ for _ in ()).throw(RuntimeError()))[1])
        self.start_and_wait()
        self.save.assert_not_called()
        self.close.assert_not_called()


class AtomicStatsTests(unittest.TestCase):
    def test_success_and_failed_replace_keep_old_stats(self):
        source=Path(__file__).resolve().parents[1]/'core/state.py'
        tree=ast.parse(source.read_text(encoding='utf-8'))
        method=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='save_account_stats')
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'data/stats.json'
            namespace={'os':os,'json':json,'tempfile':tempfile,'STATS_FILE':str(path),'account_stats':{'synthetic':{'current_cash':777}}}
            exec(compile(ast.Module(body=[method],type_ignores=[]),str(source),'exec'),namespace)
            self.assertTrue(namespace['save_account_stats']())
            original=path.read_bytes()
            self.assertEqual(json.loads(original)['synthetic']['current_cash'],777)
            namespace['account_stats']['synthetic']['current_cash']=999
            with patch('os.replace',side_effect=OSError('synthetic')),patch('builtins.print'):
                self.assertFalse(namespace['save_account_stats']())
            self.assertEqual(path.read_bytes(),original)
            self.assertEqual(list(path.parent.glob('*.tmp')),[])


if __name__=='__main__':unittest.main()
