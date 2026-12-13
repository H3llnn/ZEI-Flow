"""Fixed-origin fast-forward updates, explicitly triggered by a local user."""
import copy
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading


class WorkspaceUpdater:
    ORIGIN = 'https://github.com/H3llnn/ZEI-Flow.git'

    def __init__(self, root, runtime, backups, restart):
        self.root = Path(root)
        self.runtime, self.backups, self.restart = runtime, backups, restart
        self.lock = threading.Lock()
        self.state = {'status': 'idle', 'message': 'Belum diperiksa.'}
        self.checked = None
        self.result_file = self.root / 'data' / 'workspace-update.json'
        if self.result_file.exists():
            try:
                result = json.loads(self.result_file.read_text(encoding='utf-8'))
                if result.get('status') == 'restarting':
                    if self.git('rev-parse', 'HEAD') == result.get('target'):
                        result.update(status='complete', message='Update selesai. Akun tetap berhenti.')
                    else:
                        result.update(status='error', message='Versi setelah restart tidak cocok dengan tujuan update. Periksa source dan backup pengaman.')
                elif result.get('status') == 'updating':
                    result.update(status='error', message='Update sebelumnya terputus. Periksa versi dan backup pengaman sebelum mencoba lagi.')
                self.state = result
            except (OSError, ValueError):
                self.state = {'status': 'error', 'message': 'Catatan update tidak dapat dibaca. Periksa instalasi sebelum update.'}

    def snapshot(self):
        with self.lock:
            return copy.deepcopy(self.state)

    def busy(self):
        return self.snapshot()['status'] in ('checking', 'updating', 'restarting')

    def command(self, args, timeout=60):
        env = dict(os.environ, GIT_TERMINAL_PROMPT='0', GCM_INTERACTIVE='Never')
        result = subprocess.run(args, cwd=self.root, env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, encoding='utf-8', errors='replace', timeout=timeout)
        if result.returncode:
            # Never expose git/pip output: URLs and transport errors may contain secrets.
            raise ValueError('Perintah update gagal. Periksa koneksi, Git, atau dependency. Tidak ada output kredensial yang ditampilkan.')
        return result.stdout.strip()

    def git(self, *args):
        return self.command(['git', *args])

    def validate(self):
        if self.git('remote', 'get-url', 'origin').rstrip('/') != self.ORIGIN:
            raise ValueError('Origin repository berbeda. Update otomatis hanya untuk repository ZeiFlow resmi instalasi ini.')
        if self.git('branch', '--show-current') != 'main':
            raise ValueError('Update dashboard hanya mendukung branch main.')
        if self.git('status', '--porcelain', '--untracked-files=normal'):
            raise ValueError('Ada perubahan source atau file belum dilacak. Simpan pekerjaan terlebih dahulu; tidak ada file yang dihapus.')

    def set_state(self, persist=False, **values):
        with self.lock:
            self.state.update(values)
            snapshot = copy.deepcopy(self.state)
        if persist:
            self.result_file.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.result_file.with_suffix('.tmp')
            temporary.write_text(json.dumps(snapshot), encoding='utf-8')
            os.replace(temporary, self.result_file)

    def start(self, action, expected=None):
        if action not in ('check', 'install'):
            raise ValueError('Tindakan update tidak valid.')
        with self.lock:
            if self.state['status'] in ('checking', 'updating', 'restarting'):
                raise ValueError('Update masih diproses.')
            if action == 'install' and (not self.checked or expected != self.checked['target'] or not self.checked['available']):
                raise ValueError('Periksa pembaruan dahulu dan konfirmasi versi yang ditampilkan.')
            self.state = {'status': 'checking' if action == 'check' else 'updating',
                          'message': 'Memeriksa pembaruan…' if action == 'check' else 'Membuat backup sebelum update…'}
        thread = threading.Thread(target=self._work, args=(action,), daemon=True, name='zeiflow-update')
        thread.start()
        return thread

    def _work(self, action):
        try:
            self.validate()
            current = self.git('rev-parse', 'HEAD')
            if action == 'check':
                self.git('fetch', 'origin', 'main')
                target = self.git('rev-parse', 'refs/remotes/origin/main')
                self.git('merge-base', '--is-ancestor', current, target)
                changes = self.git('log', '--format=%s', '-15', current + '..' + target).splitlines()
                self.checked = {'current': current, 'target': target, 'available': current != target, 'changes': changes}
                self.set_state(status='ready', message='Pembaruan tersedia.' if current != target else 'Versi sudah terbaru.', **self.checked)
                return
            checked = copy.deepcopy(self.checked)
            if current != checked['current'] or self.git('rev-parse', 'refs/remotes/origin/main') != checked['target']:
                raise ValueError('Versi source berubah sejak pemeriksaan. Periksa pembaruan kembali.')
            if not re.fullmatch(r'[a-f0-9]{40}', checked['target']):
                raise ValueError('Commit tujuan tidak valid.')
            # Same event loop as controls: no account can start between the guard and update.
            self.runtime.call(self._install(checked), timeout=600)
            self.set_state(persist=True, status='restarting', message='Update terpasang. Dashboard sedang dimulai ulang.',
                           current=checked['target'], previous=checked['current'], target=checked['target'])
            self.restart()
        except Exception as error:
            message = str(error) if type(error) is ValueError else 'Update gagal atau terputus. Periksa backup pengaman dan source sebelum mencoba lagi.'
            self.set_state(persist=True, status='error', message=message)

    async def _install(self, checked):
        safety = await self.runtime.backup_operation(self.backups, kind='before-update')
        self.set_state(persist=True, backup=safety['id'], status='updating', message='Backup siap. Memasang source…', previous=checked['current'], target=checked['target'])
        self.git('merge', '--ff-only', checked['target'])
        self.set_state(persist=True, message='Memeriksa dependency dan konfigurasi…')
        self.command([sys.executable, 'zeiflow_setup.py', '--setup-only'], timeout=240)
        self.runtime.records.clear()
