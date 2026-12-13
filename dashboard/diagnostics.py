"""Read-only support report. Never serialize configuration values or raw logs."""
from collections import Counter
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
import json
import os
import platform
import re
import subprocess


STATUSES = ('running', 'paused', 'stopped', 'attention', 'connecting', 'stopping', 'disabled')


def build_report(root, rows=None):
    lines = ['Laporan masalah ZeiFlow',
             'Waktu UTC: ' + datetime.now(timezone.utc).isoformat(timespec='seconds'),
             'Platform: ' + ('Termux' if 'TERMUX_VERSION' in os.environ or 'com.termux' in os.environ.get('PREFIX', '') else ('Windows' if os.name == 'nt' else 'Linux/Unix')),
             'Python: ' + platform.python_version()]
    try:
        result = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=root.parent,
                                capture_output=True, text=True, timeout=3, shell=False)
        sha = result.stdout.strip()
        commit = sha if result.returncode == 0 and re.fullmatch(r'[a-f0-9]{40}', sha) else 'Tidak tersedia'
    except (OSError, subprocess.TimeoutExpired):
        commit = 'Tidak tersedia'
    lines.append('Commit: ' + commit)
    for package in ('Flask', 'Werkzeug', 'aiohttp'):
        try:
            installed = version(package)
            value = installed if re.fullmatch(r'[0-9][0-9a-zA-Z.+-]{0,50}', installed) else 'Tidak diketahui'
        except PackageNotFoundError:
            value = 'Tidak terpasang'
        lines.append(package + ': ' + value)
    account_count = None
    for filename in ('accounts.json', 'settings.json', 'proxies.json', 'auth.json'):
        try:
            with (root / filename).open(encoding='utf-8') as stream:
                document = json.load(stream)
            state = 'JSON object terbaca' if isinstance(document, dict) else 'Struktur tidak valid'
            if filename == 'accounts.json' and isinstance(document, dict) and isinstance(document.get('accounts'), list):
                account_count = len(document['accounts'])
        except FileNotFoundError:
            state = 'Tidak tersedia'
        except (OSError, ValueError):
            state = 'Tidak dapat dibaca'
        lines.append(filename + ': ' + state)
    lines.append('Jumlah akun tersimpan: ' + (str(account_count) if account_count is not None else 'Tidak diketahui'))
    if rows is None:
        lines.append('Status runtime: Tidak tersedia')
    else:
        counts = Counter(row.get('status') for row in rows if row.get('status') in STATUSES)
        lines.append('Status runtime: ' + ', '.join(key + '=' + str(counts[key]) for key in STATUSES))
    for filename in ('zeiflow_history.db', 'neura_history.db'):
        lines.append(filename + ': ' + ('Ada (integritas belum diperiksa)' if (root.parent / 'data' / filename).is_file() else 'Tidak tersedia'))
    lines.extend(['Token / password / API key / secret: [DISAMARKAN]',
                  'Nama/ID akun, channel, host, proxy, URL, isi config dan log mentah: tidak disertakan.',
                  'Laporan ini hanya pratinjau lokal; tidak dikirim otomatis.',
                  'Saat membagikan, jelaskan gejala dan langkah reproduksi tanpa kredensial.'])
    return '\n'.join(lines)
