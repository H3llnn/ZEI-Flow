"""Opt-in IPv4 LAN access; account/auth configuration is never rewritten."""
import hashlib
import ipaddress
import json
import threading


PRIVATE_NETWORKS = tuple(ipaddress.ip_network(value) for value in
                         ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16'))


def private_ipv4(value):
    try:
        address = ipaddress.IPv4Address(value)
        return str(address) if any(address in network for network in PRIVATE_NETWORKS) else None
    except (ValueError, TypeError, ipaddress.AddressValueError):
        return None


def load_network(path):
    if path.is_symlink():
        raise ValueError('Pengaturan jaringan symlink tidak diproses.')
    if not path.exists():
        return {'enabled': False, 'address': ''}
    with path.open(encoding='utf-8') as stream:
        value = json.load(stream)
    if (not isinstance(value, dict) or type(value.get('enabled')) is not bool or
            not isinstance(value.get('address'), str) or
            (value['address'] and not private_ipv4(value['address'])) or
            (value['enabled'] and not value['address'])):
        raise ValueError('Pengaturan jaringan tidak valid.')
    return value


def allowed_request(remote, host, enabled, address):
    # Trust the TCP peer only; never trust X-Forwarded-For/Host from clients.
    try:
        local = ipaddress.ip_address(remote).is_loopback
    except (ValueError, TypeError):
        return False
    hostname = host.lower().split(':')[0]
    hosts = {'localhost', '127.0.0.1'}
    if enabled:
        hosts.add(address)
    return hostname in hosts and (local or (enabled and private_ipv4(remote) is not None))


class WorkspaceNetwork:
    def __init__(self, store, effective, restart):
        self.store = store
        self.effective = dict(effective)
        self.restart = restart
        self.restarting = False

    @property
    def path(self):
        return self.store.root / 'network.json'

    def revision(self):
        if self.path.is_symlink():
            raise ValueError('Pengaturan jaringan symlink tidak diproses.')
        return hashlib.sha256(self.path.read_bytes() if self.path.exists() else b'').hexdigest()

    def snapshot(self):
        error = False
        try:
            configured = load_network(self.path)
        except (OSError, ValueError):
            configured = {'enabled': False, 'address': ''}
            error = True
        return {'enabled': self.effective['enabled'], 'address': self.effective['address'],
                'configured_enabled': configured['enabled'], 'configured_address': configured['address'],
                'revision': self.revision(), 'restarting': self.restarting, 'config_error': error,
                'url': ('http://' + self.effective['address'] + ':8000') if self.effective['enabled'] else '',
                'managed': True}

    def apply(self, payload):
        enabled, address = payload.get('enabled'), payload.get('address', '')
        if type(enabled) is not bool or not isinstance(address, str):
            raise ValueError('Pilihan akses dan IPv4 tidak valid.')
        address = address.strip()
        if (address and not private_ipv4(address)) or (enabled and not address):
            raise ValueError('Isi IPv4 lokal HP, misalnya 192.168.1.20. IPv6/alamat publik tidak didukung.')
        if enabled and payload.get('confirmation') != 'WIFI':
            raise ValueError('Konfirmasi Wi-Fi tepercaya diperlukan.')
        with self.store.lock:
            if self.restarting:
                raise ValueError('Restart jaringan sedang diproses.')
            if payload.get('revision') != self.revision():
                raise ValueError('Pengaturan jaringan berubah. Muat ulang sebelum menyimpan.')
            if self.path.is_symlink():
                raise ValueError('Pengaturan jaringan symlink tidak ditimpa.')
            try:
                value = load_network(self.path)
            except ValueError:
                value = {}
            value.update(enabled=enabled, address=address)
            self.store._write(self.path, value)
            self.restarting = True
            timer = threading.Timer(1.5, self.restart)
            timer.daemon = True
            timer.start()
        return self.snapshot()
