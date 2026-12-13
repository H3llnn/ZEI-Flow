"""Preserving, revision-checked proxy editing for the Tabler workspace."""
import copy
from datetime import datetime, timezone
import re
import secrets

from dashboard.account_store import ConflictError, account_key, revision


class ProxyStore:
    def __init__(self, store):
        self.store = store
        self.path = store.root / 'proxies.json'

    def document(self):
        doc = self.store._read(self.path, {'proxies': []})
        proxies = doc.get('proxies')
        if not isinstance(proxies, list) or any(not isinstance(p, dict) or not isinstance(p.get('id'), str) for p in proxies):
            raise ValueError('Format proxies.json tidak valid; file lama tidak diubah.')
        if len({p['id'] for p in proxies}) != len(proxies):
            raise ValueError('ID proxy duplikat. Periksa konfigurasi sebelum menyimpan.')
        return doc

    def find(self, key):
        for proxy in self.document()['proxies']:
            if proxy['id'] == key:
                return proxy
        raise ValueError('Proxy tidak ditemukan.')

    def snapshot(self):
        doc = self.document()
        accounts = self.store.document()['accounts']
        safe = []
        for proxy in doc['proxies']:
            item = {key: proxy.get(key) for key in ('id', 'label', 'type', 'host', 'port', 'username', 'enabled', 'status', 'last_check')}
            item['has_password'] = bool(proxy.get('password'))
            item['accounts'] = [{'id': account_key(a), 'name': a.get('name', 'Akun')} for a in accounts if a.get('proxy_id') == proxy['id']]
            safe.append(item)
        return {'proxies': safe, 'revision': revision(doc)}

    def save(self, payload):
        with self.store.lock:
            doc = self.document()
            if payload.get('revision') != revision(doc):
                raise ConflictError('Daftar proxy berubah. Muat ulang sebelum menyimpan.')
            key = payload.get('id')
            previous = self.find(key) if key else None
            proxy = copy.deepcopy(previous) if previous else {'id': 'px_' + secrets.token_hex(4), 'assigned_to': None}
            host = payload.get('host', '')
            if not isinstance(host, str) or not re.fullmatch(r'[A-Za-z0-9._-]{1,253}', host):
                raise ValueError('Isi hostname atau IPv4 tanpa URL, spasi, maupun kredensial.')
            port = payload.get('port')
            if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
                raise ValueError('Port harus berupa angka 1 sampai 65535.')
            kind = payload.get('type')
            if kind not in ('http', 'https', 'socks4', 'socks5'):
                raise ValueError('Jenis proxy tidak didukung.')
            username, password, label = payload.get('username', ''), payload.get('password', ''), payload.get('label', '')
            if any(not isinstance(v, str) for v in (username, password, label)) or len(label) > 100:
                raise ValueError('Label atau kredensial proxy tidak valid.')
            if not isinstance(payload.get('enabled'), bool) or not isinstance(payload.get('clear_password', False), bool):
                raise ValueError('Enabled dan hapus password harus boolean.')
            if payload.get('clear_password'):
                proxy['password'] = ''
            elif password:
                proxy['password'] = password
            else:
                proxy.setdefault('password', '')
            proxy.update(host=host, port=port, type=kind, username=username, label=label.strip() or f'{host}:{port}', enabled=payload['enabled'])
            # A changed endpoint/credential needs a fresh connection check.
            if not previous or any(proxy.get(k) != previous.get(k) for k in ('host', 'port', 'type', 'username', 'password')):
                proxy.update(status='unknown', last_check=None)
            if previous:
                doc['proxies'][doc['proxies'].index(previous)] = proxy
            else:
                doc['proxies'].append(proxy)
            self.store._write(self.path, doc)
            return proxy['id']

    def delete(self, key, expected_revision):
        with self.store.lock:
            doc = self.document()
            if expected_revision != revision(doc):
                raise ConflictError('Daftar proxy berubah. Muat ulang sebelum menghapus.')
            proxy = self.find(key)
            if any(a.get('proxy_id') == key for a in self.store.document()['accounts']):
                raise ValueError('Proxy masih dipakai akun. Ubah penugasan akun dahulu; koneksi tidak dialihkan otomatis ke direct.')
            doc['proxies'].remove(proxy)
            self.store._write(self.path, doc)

    async def test(self, key, expected_revision):
        import asyncio
        from utils.proxy_manager import _request_through_proxy
        with self.store.lock:
            doc = self.document()
            if revision(doc) != expected_revision:
                raise ConflictError('Daftar proxy berubah. Muat ulang sebelum menguji.')
            proxy = copy.deepcopy(self.find(key))
            if not proxy.get('enabled', True):
                raise ValueError('Aktifkan proxy sebelum menguji koneksi.')
        try:
            ok = await asyncio.wait_for(_request_through_proxy(proxy, timeout=5), timeout=8)
        except Exception:
            ok = False
        with self.store.lock:
            if revision(self.document()) != expected_revision:
                raise ConflictError('Proxy berubah saat pengujian. Hasil lama tidak disimpan.')
            saved = next(p for p in doc['proxies'] if p['id'] == key)
            saved.update(status='ok' if ok else 'fail', last_check=datetime.now(timezone.utc).isoformat())
            self.store._write(self.path, doc)
        return {'ok': bool(ok), 'message': 'Uji koneksi berhasil.' if ok else 'Uji koneksi gagal. Periksa alamat, kredensial atau jaringan.'}
