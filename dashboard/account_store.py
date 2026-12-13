"""Compatibility-preserving account/settings writes for the web workspace."""
import base64
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import tempfile
import threading


class ConflictError(ValueError):
    pass


def revision(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def account_key(account):
    key = str(account.get('workspace_id', ''))
    if re.fullmatch(r'acc_[a-f0-9]{24}', key):
        return key
    # Stable for legacy rows without changing the accounts file on read/startup.
    return 'acc_' + hashlib.sha256(str(account.get('token', '')).encode()).hexdigest()[:24]


def channel_ids(value):
    values = value.split() if isinstance(value, str) else value
    if not isinstance(values, list) or not values:
        raise ValueError('Isi setidaknya satu Channel ID atau link channel Discord.')
    result = []
    for item in values:
        item = str(item).strip()
        match = re.fullmatch(r'https://(?:www\.)?discord(?:app)?\.com/channels/(?:\d+|@me)/(\d+)/?', item)
        item = match.group(1) if match else item
        if not re.fullmatch(r'\d{5,22}', item):
            raise ValueError('Channel harus berupa ID angka atau link channel Discord.')
        if item not in result:
            result.append(item)
    return result


class AccountStore:
    def __init__(self, config_dir):
        self.root = Path(config_dir)
        self.lock = threading.RLock()

    def _read(self, path, default=None):
        if not path.exists() and default is not None:
            return copy.deepcopy(default)
        value = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(value, dict):
            raise ValueError('Konfigurasi harus berupa JSON object; file lama tidak diubah.')
        return value

    def document(self):
        doc = self._read(self.root / 'accounts.json', {'accounts': []})
        if not isinstance(doc.get('accounts'), list) or any(not isinstance(a, dict) for a in doc['accounts']):
            raise ValueError('Format accounts.json tidak valid; file lama tidak diubah.')
        keys = [account_key(a) for a in doc['accounts']]
        if len(keys) != len(set(keys)):
            raise ValueError('Akun duplikat ditemukan. Periksa konfigurasi lama sebelum melanjutkan.')
        return doc

    def find(self, key):
        for account in self.document()['accounts']:
            if account_key(account) == key:
                return account
        raise KeyError('Akun tidak ditemukan.')

    def settings_path(self, account):
        path = self.root / ('settings_' + account_key(account) + '.json')
        if path.exists():
            return path
        # Preserve settings_<discord uid>.json created by the old runtime.
        uid = str(account.get('user_id', account.get('id', '')))
        if not uid.isdigit():
            try:
                part = account.get('token', '').split('.')[0]
                uid = base64.b64decode(part + '=' * (-len(part) % 4)).decode('ascii')
            except (ValueError, UnicodeError):
                uid = ''
        legacy = self.root / f'settings_{uid}.json'
        return legacy if uid.isdigit() and legacy.exists() else path

    def settings(self, key):
        account = self.find(key)
        cfg = self._read(self.root / 'settings.json', {})
        path = self.settings_path(account)
        if path.exists():
            self._merge(cfg, self._read(path))
        return cfg

    @staticmethod
    def _merge(target, value):
        for key, item in value.items():
            if isinstance(item, dict) and isinstance(target.get(key), dict):
                AccountStore._merge(target[key], item)
            else:
                target[key] = copy.deepcopy(item)

    def _write(self, path, value):
        self.root.mkdir(parents=True, exist_ok=True)
        original = path.read_bytes() if path.exists() else None
        if original is not None:
            backup_dir = self.root.parent / 'backups' / 'config-writes'
            backup_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
            with tempfile.NamedTemporaryFile(prefix=path.stem + '-', suffix='.bak', dir=backup_dir, delete=False) as backup:
                backup.write(original)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=self.root, prefix=path.stem + '-', suffix='.tmp', delete=False) as stream:
                temporary = Path(stream.name)
                json.dump(value, stream, indent=4, ensure_ascii=False)
                stream.write('\n')
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        finally:
            if temporary is not None and temporary.exists():
                temporary.unlink()

    def save_account(self, payload):
        with self.lock:
            doc = self.document()
            if payload.get('revision') != revision(doc):
                raise ConflictError('Daftar akun berubah. Muat ulang sebelum menyimpan.')
            key = payload.get('id')
            existing = self.find(key) if key else None
            account = copy.deepcopy(existing) if existing else {}
            name = payload.get('name', '')
            if not isinstance(name, str) or not name.strip() or len(name) > 80:
                raise ValueError('Nama akun wajib diisi, maksimal 80 karakter.')
            token = payload.get('token', '')
            if not isinstance(token, str):
                raise ValueError('Format token tidak valid.')
            if token.strip():
                account['token'] = token.strip()
            if not account.get('token'):
                raise ValueError('Token diperlukan untuk akun baru.')
            enabled = payload.get('enabled', True)
            if not isinstance(enabled, bool):
                raise ValueError('Enabled harus bernilai boolean.')
            account.update(name=name.strip(), channels=channel_ids(payload.get('channels')), enabled=enabled)
            if 'proxy_id' in payload:
                if payload['proxy_id'] is not None and not isinstance(payload['proxy_id'], str):
                    raise ValueError('Proxy tidak valid.')
                account['proxy_id'] = payload['proxy_id'] or None
            account['workspace_id'] = key if existing else 'acc_' + secrets.token_hex(12)
            if existing and account['token'] != existing.get('token'):
                # Keep a legacy UID-specific configuration when replacing a token.
                preserved = self.settings(key)
                self._write(self.root / ('settings_' + key + '.json'), preserved)
            if existing:
                doc['accounts'][doc['accounts'].index(existing)] = account
            else:
                doc['accounts'].append(account)
            new_settings = None
            if not existing:
                cfg = self._read(self.root / 'settings.json', {})
                def disable(node):
                    if isinstance(node, dict):
                        for field, value in node.items():
                            if field == 'enabled':
                                node[field] = False
                            else:
                                disable(value)
                disable(cfg.get('commands', {}))
                for feature in ('hunt', 'battle', 'daily'):
                    if isinstance(cfg.get('commands', {}).get(feature), dict):
                        cfg['commands'][feature]['enabled'] = True
                for section in ('boss', 'reactionBot', 'level_grind'):
                    if isinstance(cfg.get(section), dict):
                        cfg[section]['enabled'] = False
                disable(cfg.get('utilities', {}))
                new_settings = self.root / ('settings_' + account_key(account) + '.json')
                self._write(new_settings, cfg)
            try:
                self._write(self.root / 'accounts.json', doc)
            except OSError:
                if new_settings is not None:
                    new_settings.unlink(missing_ok=True)
                raise
            return account_key(account)

    def save_settings(self, key, cfg, expected_revision):
        if not isinstance(cfg, dict):
            raise ValueError('Pengaturan harus berupa JSON object.')
        with self.lock:
            current = self.settings(key)
            if revision(current) != expected_revision:
                raise ConflictError('Pengaturan berubah di perangkat lain. Muat ulang sebelum menyimpan.')
            # Keep unknown/legacy keys even when a partial editor sends updates.
            self._merge(current, cfg)
            self._write(self.settings_path(self.find(key)), current)
            return revision(current)

    def delete_account(self, key, name, expected_revision):
        with self.lock:
            doc = self.document()
            if revision(doc) != expected_revision:
                raise ConflictError('Daftar akun berubah. Muat ulang sebelum menghapus.')
            account = self.find(key)
            if name != account.get('name'):
                raise ValueError('Ketik nama akun persis untuk mengonfirmasi penghapusan.')
            # Account removal is one atomic write. Settings are retained for recovery,
            # including legacy files which may be shared by duplicate Discord IDs.
            doc['accounts'].remove(account)
            self._write(self.root / 'accounts.json', doc)
