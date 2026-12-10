"""Local SQLite history backups. Never imports or starts the bot."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import tempfile
import time
import uuid

DEFAULT_BACKUP_DIR = Path(__file__).resolve().parent / "backups"
REQUIRED_COLUMNS = {
    "sessions": {"id", "date", "start_time", "end_time", "hunts", "battles", "commands", "captchas"},
    "cash_history": {"id", "timestamp", "amount"},
    "command_logs": {"id", "timestamp", "log_type", "message"},
}


def inspect_database(path):
    path = Path(path).resolve(strict=True)
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=2)) as conn:
        if conn.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("SQLite integrity check failed")
        for table, columns in REQUIRED_COLUMNS.items():
            actual = {row[1] for row in conn.execute(f'PRAGMA table_info("{table}")')}
            if not columns.issubset(actual):
                raise ValueError(f"Not a compatible history database: {table}")
        return {table: conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
                for table in REQUIRED_COLUMNS}


def copy_database(source, destination):
    """SQLite rolls back a failed backup transaction on the destination."""
    deadline = time.monotonic() + 30

    def progress(status, remaining, total):
        if status != sqlite3.SQLITE_DONE and time.monotonic() > deadline:
            raise TimeoutError("Database backup timed out; stop the application and retry")

    with closing(sqlite3.connect(Path(source).resolve(strict=True).as_uri() + "?mode=ro", uri=True, timeout=2)) as src:
        with closing(sqlite3.connect(destination, timeout=2)) as dst:
            src.backup(dst, pages=128, progress=progress, sleep=0.05)


def backup_database(source, output_dir=DEFAULT_BACKUP_DIR):
    source = Path(source).resolve(strict=True)
    output_dir = Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    final = output_dir / f"history-{stamp}-{uuid.uuid4().hex[:8]}.sqlite3"
    with tempfile.TemporaryDirectory(prefix=".history-backup-", dir=output_dir) as folder:
        staged = Path(folder) / "snapshot.sqlite3"
        copy_database(source, staged)
        inspect_database(staged)
        staged.replace(final)
    return final


def restore_database(backup, destination, output_dir=DEFAULT_BACKUP_DIR, *, confirm_stopped=False):
    if not confirm_stopped:
        raise ValueError("Stop ZeiFlow first and pass --confirm-stopped; active readers cannot be reliably detected")
    backup = Path(backup).resolve(strict=True)
    destination = Path(destination).resolve()
    if backup == destination:
        raise ValueError("Backup and destination must be different files")
    inspect_database(backup)
    destination.parent.mkdir(parents=True, exist_ok=True)
    existed = destination.exists()
    # Validate a stable snapshot before touching the destination.
    with tempfile.TemporaryDirectory(prefix=".history-restore-", dir=destination.parent) as folder:
        snapshot = backup_database(backup, folder)
        safety = backup_database(destination, output_dir) if existed else None
        try:
            copy_database(snapshot, destination)
            inspect_database(destination)
        except Exception as error:
            # A failed SQLite backup rolls back its destination transaction.
            # Preserve the safety backup and report it explicitly for recovery.
            raise RuntimeError(f"Restore failed. Safety backup: {safety or 'destination did not previously exist'}") from error
    return safety


def backup_before_update(project_dir=Path(__file__).resolve().parent):
    project_dir = Path(project_dir).resolve()
    current = project_dir / "data/zeiflow_history.db"
    legacy = project_dir / "data/neura_history.db"
    if current.exists() and legacy.exists():
        raise ValueError("Both history databases exist; resolve the conflict before updating")
    source = current if current.exists() else legacy
    if not source.exists():
        return None
    return backup_database(source, project_dir / "backups")


def main():
    parser = argparse.ArgumentParser(description="ZeiFlow local history backup and restore")
    commands = parser.add_subparsers(dest="command", required=True)
    backup = commands.add_parser("backup", help="Create a consistent SQLite snapshot")
    backup.add_argument("database", type=Path)
    backup.add_argument("--output-dir", type=Path, default=DEFAULT_BACKUP_DIR)
    restore = commands.add_parser("restore", help="Restore history; ZeiFlow must be stopped")
    restore.add_argument("backup", type=Path)
    restore.add_argument("database", type=Path)
    restore.add_argument("--output-dir", type=Path, default=DEFAULT_BACKUP_DIR)
    restore.add_argument("--confirm-stopped", action="store_true")
    commands.add_parser("before-update", help="Back up existing project history before updating; skip if absent")
    args = parser.parse_args()
    try:
        if args.command == "before-update":
            result = backup_before_update()
            print(json.dumps({"backup": str(result) if result else None, "skipped": result is None}, indent=2))
        elif args.command == "backup":
            result = backup_database(args.database, args.output_dir)
            print(json.dumps({"backup": str(result), "rows": inspect_database(result)}, indent=2))
        else:
            safety = restore_database(args.backup, args.database, args.output_dir, confirm_stopped=args.confirm_stopped)
            print(json.dumps({"restored": str(args.database.resolve()), "safety_backup": str(safety) if safety else None,
                              "rows": inspect_database(args.database)}, indent=2))
    except (OSError, sqlite3.Error, ValueError, RuntimeError, TimeoutError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
