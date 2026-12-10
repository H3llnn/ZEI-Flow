from contextlib import closing
from pathlib import Path
import json
import subprocess
import sys
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from history_backup import backup_database, inspect_database, restore_database, copy_database, backup_before_update


class HistoryBackupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source.db"
        self.destination = self.root / "destination.db"
        self.backups = self.root / "backups"

    def seed(self, path, amount):
        with closing(sqlite3.connect(path)) as conn:
            conn.executescript("""
                CREATE TABLE sessions (id INTEGER PRIMARY KEY, date TEXT, start_time TEXT, end_time TEXT, hunts INTEGER, battles INTEGER, commands INTEGER, captchas INTEGER);
                CREATE TABLE cash_history (id INTEGER PRIMARY KEY, timestamp TEXT, amount INTEGER);
                CREATE TABLE command_logs (id INTEGER PRIMARY KEY, timestamp TEXT, log_type TEXT, message TEXT);
            """)
            conn.execute("INSERT INTO sessions VALUES(1,'2026-12-10','10:00','10:01',1,2,3,0)")
            conn.execute("INSERT INTO cash_history VALUES(1,'2026-12-10 10:00',?)", (amount,))
            conn.execute("INSERT INTO command_logs VALUES(1,'2026-12-10 10:00','TEST','synthetic')")
            conn.commit()

    def amount(self, path):
        with closing(sqlite3.connect(path)) as conn:
            return conn.execute("SELECT amount FROM cash_history ORDER BY id").fetchall()

    def test_backup_snapshots_committed_wal_without_uncommitted_writes(self):
        self.seed(self.source, 17)
        with closing(sqlite3.connect(self.source)) as writer:
            writer.execute("PRAGMA journal_mode=wal")
            writer.execute("INSERT INTO cash_history VALUES(2,'test',23)")
            writer.commit()
            writer.execute("INSERT INTO cash_history VALUES(3,'uncommitted',99)")
            snapshot = backup_database(self.source, self.backups)
            self.assertEqual(self.amount(snapshot), [(17,), (23,)])
            self.assertEqual(inspect_database(snapshot), {"sessions":1,"cash_history":2,"command_logs":1})
            writer.rollback()
        self.assertEqual(self.amount(self.source), [(17,), (23,)])

    def test_restore_preserves_original_destination_in_safety_backup(self):
        self.seed(self.source, 17)
        self.seed(self.destination, 99)
        snapshot = backup_database(self.source, self.backups)
        safety = restore_database(snapshot, self.destination, self.backups, confirm_stopped=True)
        self.assertEqual(self.amount(self.destination), [(17,)])
        self.assertEqual(self.amount(safety), [(99,)])
        self.assertEqual(self.amount(snapshot), [(17,)])

    def test_restore_into_new_destination(self):
        self.seed(self.source, 17)
        safety = restore_database(self.source, self.destination, self.backups, confirm_stopped=True)
        self.assertIsNone(safety)
        self.assertEqual(self.amount(self.destination), [(17,)])

    def test_restore_requires_explicit_stopped_confirmation(self):
        self.seed(self.source, 17)
        self.seed(self.destination, 99)
        with self.assertRaisesRegex(ValueError, "Stop ZeiFlow"):
            restore_database(self.source, self.destination, self.backups)
        self.assertEqual(self.amount(self.destination), [(99,)])
        self.assertFalse(self.backups.exists())

    def test_invalid_backup_never_changes_destination(self):
        self.source.write_bytes(b"not sqlite")
        self.seed(self.destination, 99)
        with self.assertRaises(sqlite3.DatabaseError):
            restore_database(self.source, self.destination, self.backups, confirm_stopped=True)
        self.assertEqual(self.amount(self.destination), [(99,)])

    def test_wrong_schema_is_not_published_as_backup(self):
        with closing(sqlite3.connect(self.source)) as conn:
            conn.execute("CREATE TABLE unrelated(id INTEGER)")
        with self.assertRaisesRegex(ValueError, "compatible history"):
            backup_database(self.source, self.backups)
        self.assertEqual(list(self.backups.iterdir()), [])

    def test_failed_restore_keeps_safety_backup_and_destination(self):
        self.seed(self.source, 17)
        self.seed(self.destination, 99)
        calls = 0
        def fail_restore(source, destination):
            nonlocal calls
            calls += 1
            if calls == 3:
                raise sqlite3.OperationalError("simulated restore failure")
            copy_database(source, destination)
        with patch("history_backup.copy_database", side_effect=fail_restore):
            with self.assertRaisesRegex(RuntimeError, "Safety backup"):
                restore_database(self.source, self.destination, self.backups, confirm_stopped=True)
        self.assertEqual(self.amount(self.destination), [(99,)])
        saved = list(self.backups.glob("*.sqlite3"))
        self.assertEqual(len(saved), 1)
        self.assertEqual(self.amount(saved[0]), [(99,)])

    def test_missing_source_does_not_create_empty_database(self):
        with self.assertRaises(FileNotFoundError):
            backup_database(self.source, self.backups)
        self.assertFalse(self.source.exists())

    def test_restore_rejects_same_path(self):
        self.seed(self.source, 17)
        with self.assertRaisesRegex(ValueError, "different files"):
            restore_database(self.source, self.source, self.backups, confirm_stopped=True)
        self.assertEqual(self.amount(self.source), [(17,)])

    def test_interrupted_sqlite_copy_rolls_back_existing_destination(self):
        self.seed(self.source, 17)
        self.seed(self.destination, 99)
        with closing(sqlite3.connect(self.source)) as conn:
            conn.execute("INSERT INTO command_logs VALUES(2,'test','TEST',?)", ("x" * 2_000_000,))
            conn.commit()
        with patch("history_backup.time.monotonic", side_effect=[0, 31]):
            with self.assertRaises(TimeoutError):
                copy_database(self.source, self.destination)
        self.assertEqual(self.amount(self.destination), [(99,)])
        self.assertEqual(inspect_database(self.destination)["command_logs"], 1)

    def test_command_line_backup_and_restore(self):
        self.source = self.root / "source history.db"
        self.seed(self.source, 17)
        script = Path(__file__).resolve().parents[1] / "history_backup.py"
        backup = subprocess.run([sys.executable, str(script), "backup", str(self.source), "--output-dir", str(self.backups)], capture_output=True, text=True)
        self.assertEqual(backup.returncode, 0, backup.stderr)
        snapshot = json.loads(backup.stdout)["backup"]
        restored = subprocess.run([sys.executable, str(script), "restore", snapshot, str(self.destination), "--confirm-stopped", "--output-dir", str(self.backups)], capture_output=True, text=True)
        self.assertEqual(restored.returncode, 0, restored.stderr)
        self.assertEqual(json.loads(restored.stdout)["rows"]["cash_history"], 1)
        self.assertEqual(self.amount(self.destination), [(17,)])

    def test_before_update_without_history_skips_without_creating_files(self):
        self.assertIsNone(backup_before_update(self.root))
        self.assertEqual(list(self.root.iterdir()), [])

    def test_before_update_backs_up_current_history(self):
        database = self.root / "data/zeiflow_history.db"
        database.parent.mkdir()
        self.seed(database, 17)
        snapshot = backup_before_update(self.root)
        self.assertEqual(self.amount(snapshot), [(17,)])
        self.assertEqual(self.amount(database), [(17,)])

    def test_before_update_backs_up_legacy_history(self):
        database = self.root / "data/neura_history.db"
        database.parent.mkdir()
        self.seed(database, 23)
        snapshot = backup_before_update(self.root)
        self.assertEqual(self.amount(snapshot), [(23,)])
        self.assertFalse((database.parent / "zeiflow_history.db").exists())

    def test_before_update_conflict_stops_without_backup(self):
        data = self.root / "data"
        data.mkdir()
        self.seed(data / "zeiflow_history.db", 17)
        self.seed(data / "neura_history.db", 23)
        with self.assertRaisesRegex(ValueError, "Both history"):
            backup_before_update(self.root)
        self.assertFalse(self.backups.exists())

    def test_before_update_corrupt_history_fails(self):
        data = self.root / "data"
        data.mkdir()
        database = data / "zeiflow_history.db"
        database.write_bytes(b"corrupt test database")
        with self.assertRaises(sqlite3.DatabaseError):
            backup_before_update(self.root)
        self.assertEqual(database.read_bytes(), b"corrupt test database")

    def test_installer_backup_gate_precedes_git_pull(self):
        root = Path(__file__).resolve().parents[1]
        for name in ["install_zeiflow.bat", "install_zeiflow.sh"]:
            script = (root / name).read_text(encoding="utf-8")
            self.assertLess(script.index("history_backup.py before-update"), script.index("git pull --ff-only"))
            self.assertIn("Backup helper missing", script)


if __name__ == "__main__":
    unittest.main()
