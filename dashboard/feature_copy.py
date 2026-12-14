"""Preview and explicitly confirm a protected multi-account feature copy."""
import copy
import json
import os
import re
import tempfile
from pathlib import Path

from dashboard.account_store import ConflictError, account_key, revision


GROUPS = ('commands', 'stealth', 'reactionBot', 'boss', 'level_grind', 'utilities', 'gambling')
PROTECTED = {'channel', 'channels', 'channelid', 'channelids', 'token', 'password', 'proxy', 'proxyid',
             'security', 'auth', 'secret', 'apikey', 'webhook', 'url'}


def protected(key):
    name = re.sub(r'[^a-z0-9]', '', key.lower())
    return name in PROTECTED or any(value in name for value in ('token', 'password', 'secret', 'apikey', 'webhook', 'proxy'))


def copy_known(target, source, template, path=()):
    changes = []
    for key, example in template.items():
        if key not in source or protected(key):
            continue
        value = source[key]
        current = target.get(key)
        location = path + (key,)
        if isinstance(example, dict):
            if not isinstance(value, dict):
                raise ValueError('Struktur fitur sumber tidak valid. Perbaiki sumber sebelum menyalin.')
            child = copy.deepcopy(current) if isinstance(current, dict) else {}
            changed = copy_known(child, value, example, location)
            if changed:
                target[key] = child
                changes.extend(changed)
        else:
            valid = type(value) is type(example)
            if type(example) is float:
                valid = type(value) in (float, int)
            if not valid:
                raise ValueError('Tipe pengaturan fitur sumber tidak valid.')
            if value != current or type(value) is not type(current):
                target[key] = copy.deepcopy(value)
                changes.append('.'.join(location))
    return changes


class FeatureCopy:
    def __init__(self, store):
        self.store = store

    def build(self, source, targets):
        if (not isinstance(source, str) or not isinstance(targets, list) or not targets or
                any(not isinstance(key, str) for key in targets) or len(set(targets)) != len(targets) or source in targets):
            raise ValueError('Pilih satu sumber dan tujuan berbeda tanpa duplikat.')
        doc = self.store.document()
        known = {account_key(account): account for account in doc['accounts']}
        if source not in known or any(key not in known for key in targets):
            raise ValueError('Akun sumber/tujuan tidak ditemukan. Muat ulang daftar akun.')
        for key in [source, *targets]:
            if self.store.settings_path(known[key]).is_symlink():
                raise ValueError('File pengaturan symlink tidak diproses.')
        source_cfg = self.store.settings(source)
        template = self.store._read(self.store.root / 'settings.example.json')
        allowed = {key: template[key] for key in GROUPS if key in template}
        results, writes, fingerprint = [], [], [revision(doc), revision(source_cfg)]
        for key in targets:
            current = self.store.settings(key)
            updated = copy.deepcopy(current)
            changes = copy_known(updated, source_cfg, allowed)
            # Always use an independent file: legacy UID settings may be shared.
            path = self.store.root / ('settings_' + key + '.json')
            if path.is_symlink():
                raise ValueError('File tujuan symlink tidak ditimpa.')
            fingerprint.append([key, revision(current), path.read_bytes().hex() if path.exists() else None])
            results.append({'id': key, 'name': known[key].get('name', 'Akun'), 'changes': changes,
                            'count': len(changes)})
            if changes:
                original_path = self.store.settings_path(known[key])
                stored = self.store._read(original_path, {})
                # Copy only changed feature leaves into existing overrides.
                # Global security/channel inheritance must remain inheritance.
                for location in changes:
                    parts = location.split('.')
                    value = updated
                    destination = stored
                    for part in parts[:-1]:
                        value = value[part]
                        if not isinstance(destination.get(part), dict):
                            destination[part] = {}
                        destination = destination[part]
                    destination[parts[-1]] = copy.deepcopy(value[parts[-1]])
                writes.append((path, stored))
        return {'source': source, 'source_name': known[source].get('name', 'Akun'), 'targets': results,
                'plan': revision(fingerprint)}, writes

    def preview(self, source, targets):
        with self.store.lock:
            return self.build(source, targets)[0]

    def apply(self, payload):
        if payload.get('confirmation') != 'SALIN':
            raise ValueError('Tinjau dan konfirmasikan pratinjau sebelum menyalin.')
        with self.store.lock:
            preview, writes = self.build(payload.get('source'), payload.get('targets'))
            if payload.get('plan') != preview['plan']:
                raise ConflictError('Sumber, tujuan atau konfigurasi berubah. Buat pratinjau baru; belum ada file yang disalin.')
            if not writes:
                return {'changed': 0, 'backup': None}
            directory = self.store.root.parent / 'backups' / 'feature-copy'
            directory.mkdir(parents=True, exist_ok=True, mode=0o700)
            backup = Path(tempfile.mkdtemp(prefix='copy-', dir=directory))
            originals = {path: path.read_bytes() if path.exists() else None for path, _ in writes}
            for path, data in originals.items():
                if data is not None:
                    target = backup / path.name
                    target.write_bytes(data)
                    target.chmod(0o600)
            (backup / 'manifest.json').write_text(json.dumps({path.name: data is not None for path, data in originals.items()}))
            try:
                for path, cfg in writes:
                    self.store._write(path, cfg)
            except OSError:
                failed = False
                for path, data in originals.items():
                    try:
                        if data is None:
                            path.unlink(missing_ok=True)
                        else:
                            temporary = None
                            try:
                                with tempfile.NamedTemporaryFile(dir=self.store.root, delete=False) as stream:
                                    temporary = Path(stream.name)
                                    stream.write(data)
                                    stream.flush()
                                    os.fsync(stream.fileno())
                                os.replace(temporary, path)
                            finally:
                                if temporary:
                                    temporary.unlink(missing_ok=True)
                    except OSError:
                        failed = True
                message = 'Pemulihan sebagian gagal; periksa backup ' if failed else 'Penyalinan gagal; perubahan dibatalkan. Backup: '
                raise RuntimeError(message + backup.name) from None
            return {'changed': len(writes), 'backup': backup.name}
