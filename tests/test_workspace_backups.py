from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from dashboard.backups import WorkspaceBackups
from history_backup import REQUIRED_COLUMNS


class WorkspaceBackupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.config = self.root / 'config'
        self.config.mkdir()
        self.service = WorkspaceBackups(self.config)
        self.original = {'accounts.json': b'{"accounts":[{"name":"synthetic","token":"synthetic-secret"}]}',
                         'settings.json': b'{"custom":false}', 'proxies.json': b'{"proxies":[]}',
                         'settings_acc_test.json': b'{"custom":0}', 'auth.json': b'{"secret":"keep-login"}'}
        for name, data in self.original.items():
            (self.config / name).write_bytes(data)

    def database(self):
        self.service.data.mkdir()
        path = self.service.history()
        with closing(sqlite3.connect(path)) as conn:
            for table, columns in REQUIRED_COLUMNS.items():
                conn.execute('CREATE TABLE "' + table + '" (' + ','.join('"'+c+'" TEXT' for c in columns) + ')')
            conn.execute("INSERT INTO cash_history(id,amount) VALUES ('1','777')")
            conn.commit()
        return path

    def test_backup_round_trip_preserves_login_and_creates_safety(self):
        db = self.database()
        backup = self.service.create()
        self.assertNotIn('auth.json', backup['files'])
        self.assertNotIn('synthetic-secret', json.dumps(self.service.list()))
        (self.config / 'settings.json').write_bytes(b'{"changed":true}')
        with closing(sqlite3.connect(db)) as conn:
            conn.execute("UPDATE cash_history SET amount='999'")
            conn.commit()
        result = self.service.restore(backup['id'])
        self.assertNotEqual(result['safety_backup'], backup['id'])
        for name, value in self.original.items():
            self.assertEqual((self.config / name).read_bytes(), value)
        with closing(sqlite3.connect(db)) as conn:
            self.assertEqual(conn.execute('SELECT amount FROM cash_history').fetchone()[0], '777')
        safety_folder, _ = self.service.read(result['safety_backup'])
        self.assertEqual((safety_folder / 'settings.json').read_bytes(), b'{"changed":true}')

    def test_tampering_and_traversal_are_rejected_without_writes(self):
        backup = self.service.create()
        folder = self.service.root / backup['id']
        (folder / 'settings.json').write_bytes(b'{}')
        with self.assertRaises(ValueError):
            self.service.restore(backup['id'])
        self.assertEqual((self.config / 'settings.json').read_bytes(), self.original['settings.json'])
        with self.assertRaises(ValueError):
            self.service.read('../config')
        self.assertFalse(self.service.list()[0]['valid'])

    def test_partial_write_failure_rolls_back_files_and_history(self):
        db = self.database()
        backup = self.service.create()
        changed = b'{"accounts":[],"changed":true}'
        (self.config / 'accounts.json').write_bytes(changed)
        with closing(sqlite3.connect(db)) as conn:
            conn.execute("UPDATE cash_history SET amount='999'")
            conn.commit()
        original_replace = self.service.replace_config
        count = 0
        def failing_replace(name, data):
            nonlocal count
            count += 1
            if count == 2:
                raise OSError('synthetic failure')
            return original_replace(name, data)
        with patch.object(self.service, 'replace_config', failing_replace):
            with self.assertRaisesRegex(RuntimeError, 'dikembalikan'):
                self.service.restore(backup['id'])
        self.assertEqual((self.config / 'accounts.json').read_bytes(), changed)
        with closing(sqlite3.connect(db)) as conn:
            self.assertEqual(conn.execute('SELECT amount FROM cash_history').fetchone()[0], '999')

    def test_conflicting_or_corrupt_history_prevents_writes(self):
        backup = self.service.create()
        self.service.data.mkdir()
        (self.service.data / 'zeiflow_history.db').write_bytes(b'not sqlite')
        with self.assertRaises(sqlite3.Error):
            self.service.restore(backup['id'])
        self.assertEqual((self.config / 'accounts.json').read_bytes(), self.original['accounts.json'])

    def test_unrelated_files_remain_and_no_history_is_created_if_not_in_backup(self):
        backup = self.service.create()
        extra = self.config / 'settings_extra.json'
        extra.write_bytes(b'{"keep":true}')
        self.service.restore(backup['id'])
        self.assertEqual(extra.read_bytes(), b'{"keep":true}')
        self.assertFalse(self.service.history().exists())


if __name__ == '__main__':
    unittest.main()
