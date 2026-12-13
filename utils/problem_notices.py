"""In-memory notification incidents; never persists account configuration."""
import hashlib
import re
import shlex
import shutil
import threading


MESSAGES = {
    'verification': ('Perlu pemeriksaan', 'Periksa pesan Discord dan tangani verifikasi secara manual. Buka Detail akun; aktivitas tidak dilanjutkan otomatis.'),
    'ban': ('Pembatasan akun terdeteksi', 'Periksa status akun di Discord. Buka Detail akun sebelum mengambil tindakan.'),
    'connection': ('Koneksi akun bermasalah', 'Periksa koneksi, token atau proxy melalui Detail akun, lalu coba Mulai kembali.'),
    'channel': ('Channel tidak dapat diakses', 'Periksa ID channel dan izin akun melalui Detail akun, lalu coba Mulai kembali.'),
}


class NoticeRegistry:
    def __init__(self):
        self.seen = set()
        self.lock = threading.Lock()

    def claim(self, key, kind, channel='system'):
        item = (key, kind, channel)
        with self.lock:
            if item in self.seen:
                return False
            self.seen.add(item)
            return True

    def resolve(self, key, kind=None):
        with self.lock:
            self.seen = {item for item in self.seen if item[0] != key or (kind is not None and item[1] != kind)}

    def has(self, key, kind):
        with self.lock:
            return any(item[0] == key and item[1] == kind for item in self.seen)


def registry_for(security):
    registry = getattr(security.bot, 'workspace_notice_registry', None)
    if registry is None:
        registry = getattr(security, '_notice_registry', None)
        if registry is None:
            registry = security._notice_registry = NoticeRegistry()
    return registry


def safe_name(value, token=''):
    value = str(value)
    if token:
        value = value.replace(str(token), '[DISAMARKAN]')
    value = re.sub(r'https?://\S+', '[URL disamarkan]', value)
    return ''.join(char for char in value if char.isprintable())[:80] or 'Akun'


def prepare_notice(security, message):
    bot = security.bot
    key = getattr(bot, 'workspace_account_id', 'legacy')
    registry = registry_for(security)
    lowered = str(message).lower()
    if 'solved successfully' in lowered or 'captcha solved:' in lowered:
        registry.resolve(key, 'verification')
        return None
    kind = 'ban' if 'ban detected' in lowered else 'verification'
    if kind == 'verification' and registry.has(key, 'ban'):
        return None
    if not registry.claim(key, kind):
        return None
    name = safe_name(getattr(bot, 'workspace_account_name', getattr(bot, 'username', 'Akun')), getattr(bot, 'token', ''))
    title, action = MESSAGES[kind]
    url = 'http://127.0.0.1:8000/'
    if re.fullmatch(r'acc_[a-f0-9]{24}', key):
        url += '#akun/' + key
    identifier = str(int(hashlib.sha256((key + kind).encode()).hexdigest()[:8], 16) & 0x7fffffff)
    return {'title': safe_name(getattr(security, 'notification_title', 'ZeiFlow'), getattr(bot, 'token', '')),
            'message': name + ' · ' + title + '. ' + action, 'url': url, 'id': identifier}


def termux_action(url):
    # Termux executes --action via dash -c. Only a fixed validated URL and
    # an executable path are included; never account names or message content.
    if not re.fullmatch(r'http://127\.0\.0\.1:8000/(?:#akun/acc_[a-f0-9]{24})?', url):
        raise ValueError('Alamat notifikasi tidak valid.')
    return shlex.join([shutil.which('termux-open-url') or 'termux-open-url', url])


def account_notices(rows, accounts):
    tokens = {account.get('token', '') for account in accounts if account.get('token')}
    notices = []
    for row in rows:
        if row.get('status') != 'attention' and not row.get('security_hold'):
            continue
        key = row['id']
        if not re.fullmatch(r'acc_[a-f0-9]{24}', key):
            continue
        kind = 'ban' if row.get('notice_kind') == 'ban' else ('verification' if row.get('security_hold') else 'connection')
        if kind == 'connection' and row.get('reason') == 'Channel tidak dapat diakses. Periksa ID dan izin akun.':
            kind = 'channel'
        title, message = MESSAGES[kind]
        name = str(row.get('name', 'Akun'))
        for token in tokens:
            name = name.replace(token, '[DISAMARKAN]')
        notices.append({'id': key + ':' + kind, 'account_id': key, 'name': safe_name(name),
                        'title': title, 'message': message, 'href': '/#akun/' + key})
    return notices
