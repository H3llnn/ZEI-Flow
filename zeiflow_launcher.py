"""Start a single local dashboard; accounts start only from the web controls."""
import argparse
import os
from pathlib import Path
import shlex
import shutil
import socket
import subprocess
import sys
import threading
import urllib.error
import urllib.request
import webbrowser


ROOT = Path(__file__).resolve().parent
URL = 'http://127.0.0.1:8000'


def open_dashboard():
    command = shutil.which('termux-open-url') if 'TERMUX_VERSION' in os.environ or 'com.termux' in os.environ.get('PREFIX', '') else None
    if command:
        try:
            subprocess.run([command, URL], check=False, timeout=10)
            return
        except (OSError, subprocess.TimeoutExpired):
            pass
    webbrowser.open(URL)


class InstanceLock:
    def __init__(self, path):
        self.path = Path(path)
        self.stream = None

    def acquire(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.stream = self.path.open('a+b')
        if self.path.stat().st_size == 0:
            self.stream.write(b'0')
            self.stream.flush()
        self.stream.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(self.stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            self.stream.close()
            self.stream = None
            return False

    def close(self):
        if self.stream is not None:
            self.stream.close()
            self.stream = None


def existing_dashboard():
    try:
        import json
        # Do not route a loopback health check through environment proxies.
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(URL + '/api/launcher/health', timeout=2) as response:
            return json.load(response).get('application') == 'ZeiFlow-workspace'
    except (OSError, ValueError, urllib.error.URLError):
        return False


def install_command():
    if os.name == 'nt':
        print('Buka zeiflow.cmd di folder proyek. Jika memakai venv, aktifkan venv dahulu.')
        return
    directory = Path(os.environ['PREFIX']) / 'bin' if os.environ.get('PREFIX') else Path.home() / '.local/bin'
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / 'zeiflow'
    marker = '# ZeiFlow workspace launcher'
    if target.exists() and marker not in target.read_text(encoding='utf-8'):
        raise ValueError('Perintah zeiflow sudah dimiliki file lain; tidak ditimpa.')
    content = '#!/bin/sh\n' + marker + '\nexec ' + shlex.quote(sys.executable) + ' ' + shlex.quote(str(ROOT / 'zeiflow_launcher.py')) + ' "$@"\n'
    target.write_text(content, encoding='utf-8')
    target.chmod(0o700)
    print('Launcher terpasang: ' + str(target))
    if str(directory) not in os.environ.get('PATH', '').split(os.pathsep):
        print('Direktori launcher belum ada di PATH; buka melalui path di atas.')


def restart_launcher(local_only=False):
    args = [sys.executable, str(ROOT / 'zeiflow_launcher.py'), '--no-browser']
    if local_only:
        args.append('--local')
    if os.name == 'nt':
        # Windows CRT execv does not quote argv entries containing spaces.
        args = [subprocess.list2cmdline([value]) for value in args]
    os.execv(sys.executable, args)


def serve(open_browser=True, local_only=False):
    os.chdir(ROOT)
    from dashboard.account_store import AccountStore
    from dashboard.runtime import AccountRuntime
    from dashboard.app import app
    from dashboard.auth import load_auth
    from werkzeug.serving import make_server
    import core.state as state

    from dashboard.network import load_network, WorkspaceNetwork
    try:
        network_config = {'enabled': False, 'address': ''} if local_only else load_network(Path(state.CONFIG_DIR) / 'network.json')
    except (OSError, ValueError):
        print('Pengaturan jaringan tidak valid. Buka dengan --local untuk memperbaikinya melalui Pengaturan; akun/config lama tidak dihapus.')
        return 1
    bind_host = '0.0.0.0' if network_config['enabled'] else '127.0.0.1'

    if not load_auth(Path(state.CONFIG_DIR) / 'auth.json'):
        print('Login dashboard belum tersedia. Jalankan python zeiflow_setup.py --setup-only dahulu.')
        return 1
    lock = InstanceLock(Path(state.DATA_DIR) / 'workspace.lock')
    if not lock.acquire():
        if existing_dashboard():
            if open_browser:
                open_dashboard()
            print('ZeiFlow sudah berjalan. Dashboard: ' + URL)
            return 0
        print('Proses ZeiFlow lain masih memulai atau sedang menutup. Coba lagi sebentar.')
        return 1
    engine = None
    server = None
    restart_requested = threading.Event()
    try:
        # Reject an occupied port before creating any bot/event-loop resources.
        probe = socket.socket()
        try:
            probe.bind((bind_host, 8000))
        except OSError:
            print('Port 8000 sedang digunakan. Hentikan server dashboard lama dahulu; proses lain tidak dimatikan.')
            return 1
        finally:
            probe.close()
        store = AccountStore(state.CONFIG_DIR)
        store.document()  # Fail safely on malformed legacy data, never recreate it.
        state.load_account_stats()
        engine = AccountRuntime(store)
        app.config['WORKSPACE_STORE'] = store
        app.config['ACCOUNT_RUNTIME'] = engine

        if 'launcher_health' not in app.view_functions:
            app.add_url_rule('/api/launcher/health', 'launcher_health', lambda: {'application': 'ZeiFlow-workspace'})
        server = make_server(bind_host, 8000, app, threaded=True)
        from dashboard.backups import WorkspaceBackups
        from dashboard.updater import WorkspaceUpdater
        def restart_server():
            restart_requested.set()
            # Called on the update worker, not the serve_forever thread.
            server.shutdown()
        app.config['WORKSPACE_NETWORK'] = WorkspaceNetwork(store, network_config, restart_server)
        app.config['WORKSPACE_UPDATER'] = WorkspaceUpdater(ROOT, engine, WorkspaceBackups(store.root), restart_server)
        from dashboard.shutdown import WorkspaceShutdown
        app.config['WORKSPACE_SHUTDOWN'] = WorkspaceShutdown(engine, state.save_account_stats, state.ht.end_session, server.shutdown)
        if open_browser:
            threading.Thread(target=open_dashboard, daemon=True).start()
        print('ZeiFlow siap: ' + URL + '\nAkun belum dijalankan. Gunakan tombol Mulai di dashboard.')
        if network_config['enabled']:
            print('Akses Wi-Fi: http://' + network_config['address'] + ':8000 (HTTP, hanya Wi-Fi tepercaya; login wajib).')
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        if restart_requested.is_set():
            server.server_close()
            server = None
            engine.close()
            engine = None
            lock.close()
            restart_launcher(local_only and not app.config['WORKSPACE_NETWORK'].restarting)
        return 0
    except (OSError, ValueError):
        print('Launcher gagal membaca konfigurasi atau membuka server. File akun tidak diubah.')
        return 1
    finally:
        if server is not None:
            server.server_close()
        if engine is not None:
            engine.close()
            shutdown = app.config.get('WORKSPACE_SHUTDOWN')
            if not shutdown or not shutdown.saved:
                state.save_account_stats()
                try:
                    state.ht.end_session()
                except Exception:
                    pass
        lock.close()


def main():
    parser = argparse.ArgumentParser(description='ZeiFlow local workspace')
    parser.add_argument('--install', action='store_true', help='Install the zeiflow shell command')
    parser.add_argument('--no-browser', action='store_true', help='Serve without opening a browser')
    parser.add_argument('--setup', action='store_true', help='Panduan setup dan shortcut tanpa reset akun')
    parser.add_argument('--local', action='store_true', help='Paksa loopback untuk sesi ini tanpa mengubah pengaturan jaringan')
    args = parser.parse_args()
    if args.setup:
        from zeiflow_onboarding import run_guided
        try:
            return run_guided()
        except (OSError, ValueError, EOFError, KeyboardInterrupt, subprocess.TimeoutExpired):
            print('Panduan belum selesai. Akun/config tidak direset; lihat GUIDED_SETUP.md.')
            return 1
    if args.install:
        try:
            install_command()
            return 0
        except (OSError, ValueError) as error:
            print(str(error))
            return 1
    return serve(not args.no_browser, local_only=args.local)


if __name__ == '__main__':
    raise SystemExit(main())
