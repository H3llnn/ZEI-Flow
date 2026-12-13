from contextlib import closing
import importlib.util
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "utils/history_tracker.py"


class HistoryCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old_cwd = os.getcwd()
        self.root = Path(self.temp.name) / "project"
        self.data = self.root / "data"
        self.data.mkdir(parents=True)
        self.launch_dir = Path(self.temp.name) / "elsewhere"
        self.launch_dir.mkdir()
        os.chdir(self.launch_dir)
        self.addCleanup(self.cleanup)

    def cleanup(self):
        os.chdir(self.old_cwd)
        self.temp.cleanup()

    def load_tracker(self):
        spec = importlib.util.spec_from_file_location("history_compatibility_test", SOURCE)
        module = importlib.util.module_from_spec(spec)
        module.__file__ = str(self.root / "utils/history_tracker.py")
        spec.loader.exec_module(module)
        return module

    def seed(self, filename, hunts):
        with closing(sqlite3.connect(self.root / filename)) as conn:
            conn.execute("CREATE TABLE sessions (id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT, start_time TEXT, end_time TEXT, hunts INTEGER DEFAULT 0, battles INTEGER DEFAULT 0, commands INTEGER DEFAULT 0, captchas INTEGER DEFAULT 0)")
            conn.execute("INSERT INTO sessions(date, start_time, hunts, commands) VALUES ('2026-12-09','12:00:00',?,?)", (hunts, hunts))
            conn.commit()

    def test_new_install_creates_zeiflow_database(self):
        module = self.load_tracker()
        self.assertEqual(module.HISTORY_FILE, str(self.data / "zeiflow_history.db"))
        self.assertTrue(Path(module.HISTORY_FILE).is_file())
        self.assertEqual(module.get_all_time_stats()["total_sessions"], 0)
        self.assertFalse((self.launch_dir / "data").exists())
        self.assertEqual(module.LEGACY_HISTORY_FILE, str(self.data / "history.json"))

    def test_legacy_database_preserves_history_and_receives_new_writes(self):
        self.seed("data/neura_history.db", 17)
        module = self.load_tracker()
        self.assertEqual(module.HISTORY_FILE, str(self.data / "neura_history.db"))
        self.assertEqual(module.get_all_time_stats()["all_time_hunts"], 17)
        self.assertFalse((self.data / "zeiflow_history.db").exists())
        module.track_cash(amount=123)
        with closing(sqlite3.connect(self.data / "neura_history.db")) as conn:
            self.assertEqual(conn.execute("SELECT amount FROM cash_history").fetchone()[0], 123)
            self.assertEqual(conn.execute("SELECT hunts FROM sessions").fetchone()[0], 17)

    def test_existing_zeiflow_database_stays_selected(self):
        self.seed("data/zeiflow_history.db", 23)
        module = self.load_tracker()
        self.assertEqual(module.get_all_time_stats()["all_time_hunts"], 23)
        self.assertFalse((self.data / "neura_history.db").exists())

    def test_analytics_date_filters_include_boundaries(self):
        self.seed("data/zeiflow_history.db", 23)
        module = self.load_tracker()
        with closing(sqlite3.connect(module.HISTORY_FILE)) as conn:
            conn.executemany("INSERT INTO sessions(date, start_time) VALUES (?, '12:00:00')", [('2026-12-08',), ('2026-12-10',)])
            conn.commit()
        for start, end, expected in [
            (None, '2026-12-09', ['2026-12-09', '2026-12-08']),
            ('2026-12-09', None, ['2026-12-09', '2026-12-10']),
            ('2026-12-09', '2026-12-09', ['2026-12-09']),
            ('2027-01-01', None, []),
        ]:
            with self.subTest(start=start, end=end):
                data = module.get_analytics_data(start, end)
                self.assertEqual([s['date'] for s in data['sessions']], expected)
                self.assertEqual(data['totals']['total_sessions'], 3)

    def test_cash_date_filters_include_whole_days_and_preserve_source(self):
        self.seed("data/zeiflow_history.db", 23)
        module = self.load_tracker()
        timestamps = ['2026-12-08 23:59:59', '2026-12-09 00:00:00',
                      '2026-12-09 12:00:00', '2026-12-09 23:59:59.999',
                      '2026-12-10 00:00:00']
        with closing(sqlite3.connect(module.HISTORY_FILE)) as conn:
            conn.executemany('INSERT INTO cash_history(timestamp, amount) VALUES (?, ?)',
                             [(timestamp, i * 100) for i, timestamp in enumerate(timestamps)])
            conn.commit()
        for start, end, indices in [
            (None, None, [0, 1, 2, 3, 4]),
            ('2026-12-09', None, [1, 2, 3, 4]),
            (None, '2026-12-09', [0, 1, 2, 3]),
            ('2026-12-09', '2026-12-09', [1, 2, 3]),
            ('2026-12-08', '2026-12-09', [0, 1, 2, 3]),
            ('2027-01-01', None, []),
            ('2026-12-10', '2026-12-09', []),
        ]:
            with self.subTest(start=start, end=end):
                data = module.get_analytics_data(start, end)
                self.assertEqual(data['cash_history'],
                                 [{'timestamp': timestamps[i], 'amount': i * 100} for i in indices])
                self.assertEqual(data['totals']['total_sessions'], 1)
        with closing(sqlite3.connect(module.HISTORY_FILE)) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM cash_history').fetchone()[0], 5)

    def test_conflicting_databases_stop_without_modifying_either(self):
        self.seed("data/neura_history.db", 17)
        self.seed("data/zeiflow_history.db", 23)
        before = {p: p.read_bytes() for p in self.data.glob("*.db")}
        with self.assertRaisesRegex(RuntimeError, "Both legacy and ZeiFlow"):
            self.load_tracker()
        for path, content in before.items():
            self.assertEqual(path.read_bytes(), content)
        self.assertEqual(len(list(self.data.iterdir())), 2)

    def test_repeated_analytics_reads_preserve_all_legacy_rows(self):
        self.seed('data/neura_history.db', 17)
        module = self.load_tracker()
        with closing(sqlite3.connect(module.HISTORY_FILE)) as conn:
            before = list(conn.iterdump())
        for start, end in [(None, None), ('2026-12-09', '2026-12-09'), ('2027-01-01', None)]:
            module.get_analytics_data(start, end)
        with closing(sqlite3.connect(module.HISTORY_FILE)) as conn:
            self.assertEqual(list(conn.iterdump()), before)
        self.assertFalse((self.data / 'zeiflow_history.db').exists())


if __name__ == "__main__":
    unittest.main()
