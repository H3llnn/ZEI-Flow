"""Local, validated workspace snapshots; no credentials returned to the browser."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import tempfile
import uuid

from history_backup import copy_database, inspect_database


class WorkspaceBackups:
    def __init__(self, config_dir, data_dir=None):
        self.config = Path(config_dir)
        self.data = Path(data_dir) if data_dir else self.config.parent / 'data'
        self.root = self.config.parent / 'backups' / 'workspace'

    @staticmethod
    def allowed(name):
        return name in ('accounts.json', 'proxies.json', 'settings.json') or bool(re.fullmatch(r'settings_[A-Za-z0-9_-]+\.json', name))

    def history(self):
        paths = [p for p in (self.data / 'zeiflow_history.db', self.data / 'neura_history.db') if p.exists()]
        if any(p.is_symlink() for p in paths):
            raise ValueError('Database symlink tidak diproses oleh backup dashboard.')
        if len(paths) > 1:
            raise ValueError('Ada dua database riwayat. Selesaikan konflik sebelum backup atau pemulihan.')
        return paths[0] if paths else self.data / 'zeiflow_history.db'

    def read(self, identifier):
        if not isinstance(identifier, str) or not re.fullmatch(r'workspace-[0-9TZ-]+-[a-f0-9]{8}', identifier):
            raise ValueError('ID backup tidak valid.')
        folder = self.root / identifier
        if folder.is_symlink() or not folder.is_dir():
            raise ValueError('Backup tidak ditemukan.')
        if (folder / 'manifest.json').is_symlink():
            raise ValueError('Manifest symlink tidak diizinkan.')
        manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
        if manifest.get('version') != 1 or manifest.get('id') != identifier or not isinstance(manifest.get('files'), dict):
            raise ValueError('Manifest backup tidak valid.')
        if not manifest['files']:
            raise ValueError('Backup kosong.')
        for name, digest in manifest['files'].items():
            if name != 'history.sqlite3' and not self.allowed(name):
                raise ValueError('Backup berisi nama file yang tidak diizinkan.')
            path = folder / name
            if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError('Integritas backup tidak cocok. Tidak ada data yang dipulihkan.')
            if name == 'history.sqlite3':
                inspect_database(path)
            else:
                value = json.loads(path.read_text(encoding='utf-8'))
                if not isinstance(value, dict):
                    raise ValueError('Konfigurasi backup bukan JSON object.')
                if name == 'accounts.json' and (not isinstance(value.get('accounts'), list) or any(not isinstance(a, dict) for a in value['accounts'])):
                    raise ValueError('Daftar akun pada backup tidak valid.')
        return folder, manifest

    def list(self):
        if not self.root.exists():
            return []
        rows = []
        for folder in sorted(self.root.glob('workspace-*'), reverse=True):
            try:
                _, manifest = self.read(folder.name)
                rows.append(self.summary(manifest))
            except (OSError, ValueError, sqlite3.Error):
                rows.append({'id': folder.name, 'valid': False, 'message': 'Backup tidak valid; pemulihan dinonaktifkan.'})
        return rows

    @staticmethod
    def summary(manifest):
        return {'id': manifest['id'], 'created': manifest['created'], 'bytes': manifest['bytes'],
                'files': list(manifest['files']), 'kind': manifest['kind'], 'valid': True,
                'credentials': True, 'login_included': False}

    def create(self, kind='manual'):
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
        identifier = 'workspace-' + stamp + '-' + uuid.uuid4().hex[:8]
        temporary = Path(tempfile.mkdtemp(prefix='.workspace-', dir=self.root))
        try:
            hashes = {}
            for source in sorted(self.config.glob('*.json')):
                if not self.allowed(source.name):
                    continue
                if source.is_symlink():
                    raise ValueError('Konfigurasi symlink tidak dicadangkan.')
                data = source.read_bytes()
                value = json.loads(data)
                if not isinstance(value, dict):
                    raise ValueError('Konfigurasi bukan JSON object; backup dibatalkan.')
                if source.name == 'accounts.json' and (not isinstance(value.get('accounts'), list) or any(not isinstance(a, dict) for a in value['accounts'])):
                    raise ValueError('Daftar akun tidak valid; backup dibatalkan.')
                destination = temporary / source.name
                with destination.open('xb') as stream:
                    os.chmod(destination, 0o600)
                    stream.write(data)
                hashes[source.name] = hashlib.sha256(data).hexdigest()
            history = self.history()
            if history.exists():
                copy_database(history, temporary / 'history.sqlite3')
                inspect_database(temporary / 'history.sqlite3')
                os.chmod(temporary / 'history.sqlite3', 0o600)
                hashes['history.sqlite3'] = hashlib.sha256((temporary / 'history.sqlite3').read_bytes()).hexdigest()
            if not hashes:
                raise ValueError('Belum ada konfigurasi atau riwayat yang dapat dicadangkan.')
            manifest = {'version': 1, 'id': identifier, 'kind': kind,
                        'created': datetime.now(timezone.utc).isoformat(), 'files': hashes,
                        'bytes': sum((temporary / name).stat().st_size for name in hashes)}
            (temporary / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
            temporary.rename(self.root / identifier)
            self.read(identifier)
            return self.summary(manifest)
        finally:
            if temporary.exists():
                shutil.rmtree(temporary)

    def replace_config(self, name, data):
        self.config.mkdir(parents=True, exist_ok=True)
        path = None
        try:
            with tempfile.NamedTemporaryFile(dir=self.config, prefix='.restore-', suffix='.tmp', delete=False) as stream:
                path = Path(stream.name)
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(path, self.config / name)
        finally:
            if path and path.exists():
                path.unlink()

    def restore(self, identifier):
        folder, manifest = self.read(identifier)
        if any((self.config / name).is_symlink() for name in manifest['files'] if name != 'history.sqlite3'):
            raise ValueError('Tujuan konfigurasi symlink tidak dipulihkan.')
        history = self.history()
        # Validate destination before any writes; never replace a corrupt database.
        if history.exists():
            inspect_database(history)
        safety = self.create('before-restore')
        originals = {name: (self.config / name).read_bytes() if (self.config / name).exists() else None
                     for name in manifest['files'] if name != 'history.sqlite3'}
        changed = []
        history_changed = False
        try:
            if 'history.sqlite3' in manifest['files']:
                history.parent.mkdir(parents=True, exist_ok=True)
                copy_database(folder / 'history.sqlite3', history)
                history_changed = True
                inspect_database(history)
            for name in originals:
                self.replace_config(name, (folder / name).read_bytes())
                changed.append(name)
        except Exception as error:
            try:
                for name in changed:
                    if originals[name] is None:
                        (self.config / name).unlink(missing_ok=True)
                    else:
                        self.replace_config(name, originals[name])
                if history_changed:
                    safety_folder, safety_manifest = self.read(safety['id'])
                    if 'history.sqlite3' in safety_manifest['files']:
                        copy_database(safety_folder / 'history.sqlite3', history)
                    else:
                        history.unlink(missing_ok=True)
            except Exception:
                raise RuntimeError('Pemulihan gagal dan rollback perlu diperiksa. Backup pengaman: ' + safety['id']) from error
            raise RuntimeError('Pemulihan gagal; perubahan dikembalikan. Backup pengaman: ' + safety['id']) from error
        return {'safety_backup': safety['id'], 'message': 'Pemulihan selesai. Login tetap sama dan akun tetap berhenti.'}
