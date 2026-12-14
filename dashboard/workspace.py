"""Authenticated APIs for the first-stage account workspace."""
import concurrent.futures
import os
import platform
import secrets
import sqlite3

from flask import jsonify, render_template, request, session

from dashboard.account_store import AccountStore, ConflictError, account_key, revision


def register_workspace(app, login_required):
    @app.before_request
    def protect_update_operation():
        network = app.config.get('WORKSPACE_NETWORK')
        if network and network.restarting and request.method not in ('GET', 'HEAD', 'OPTIONS'):
            return jsonify(error='Dashboard sedang restart untuk pengaturan jaringan.'), 409
        shutdown = app.config.get('WORKSPACE_SHUTDOWN')
        if shutdown and shutdown.busy() and request.method not in ('GET', 'HEAD', 'OPTIONS') and request.path != '/api/workspace/shutdown':
            return jsonify(error='ZeiFlow sedang ditutup. Tunggu sampai proses selesai.'), 409
        updater = app.config.get('WORKSPACE_UPDATER')
        if updater and updater.busy() and request.method not in ('GET', 'HEAD', 'OPTIONS') and request.path != '/login':
            return jsonify(error='Pemeriksaan atau update sedang berjalan. Tunggu sampai selesai.'), 409

    def store():
        import core.state as state
        current = app.config.get('WORKSPACE_STORE')
        if current is None or str(current.root) != str(state.CONFIG_DIR):
            current = AccountStore(state.CONFIG_DIR)
            app.config['WORKSPACE_STORE'] = current
        return current

    def runtime():
        return app.config.get('ACCOUNT_RUNTIME')

    def protected_write():
        token = session.get('workspace_csrf', '')
        if not token or not secrets.compare_digest(request.headers.get('X-ZeiFlow-CSRF', ''), token):
            raise PermissionError('Sesi berubah. Muat ulang halaman dan coba lagi.')

    def failure(error):
        if isinstance(error, PermissionError):
            code, message = 403, str(error)
        elif isinstance(error, ConflictError):
            code, message = 409, str(error)
        elif isinstance(error, KeyError):
            code, message = 404, 'Akun tidak ditemukan.'
        elif isinstance(error, (OSError, concurrent.futures.TimeoutError)):
            code, message = 503, 'Operasi belum selesai atau file tidak dapat diakses. Muat ulang status sebelum mencoba lagi.'
        elif isinstance(error, RuntimeError):
            code, message = 503, str(error)
        else:
            code, message = 400, str(error) if type(error) is ValueError else 'Konfigurasi tidak valid; file lama tidak diubah.'
        return jsonify(error=message), code

    @app.before_request
    def protect_network_access():
        network = app.config.get('WORKSPACE_NETWORK')
        if network:
            from dashboard.network import allowed_request
            if not allowed_request(request.remote_addr, request.host, network.effective['enabled'], network.effective['address']):
                return jsonify(error='Akses hanya tersedia melalui alamat lokal yang diizinkan.'), 403
            if network.effective['enabled'] and request.method not in ('GET', 'HEAD', 'OPTIONS'):
                origin = request.headers.get('Origin')
                if (origin and origin != request.host_url.rstrip('/')) or request.headers.get('Sec-Fetch-Site') == 'cross-site':
                    return jsonify(error='Permintaan harus berasal dari dashboard yang sama.'), 403
                if request.path.startswith('/api/'):
                    try:
                        protected_write()
                    except PermissionError as error:
                        return failure(error)

    @app.route('/api/workspace/network', methods=['GET', 'POST'])
    @login_required
    def workspace_network():
        service = app.config.get('WORKSPACE_NETWORK')
        if service is None:
            return jsonify(state={'managed': False, 'enabled': False, 'url': ''})
        try:
            if request.method == 'POST':
                protected_write()
                payload = request.get_json(silent=True)
                if not isinstance(payload, dict):
                    raise ValueError('Pengaturan jaringan diperlukan.')
                if runtime() is None:
                    raise ValueError('Gunakan launcher untuk mengubah akses jaringan.')
                runtime().call(runtime().network_operation(service, payload))
            response = jsonify(state=service.snapshot())
            response.headers['Cache-Control'] = 'no-store'
            return response
        except (OSError, ValueError, PermissionError, concurrent.futures.TimeoutError) as error:
            return failure(error)

    @app.route('/api/workspace/report')
    @login_required
    def workspace_report():
        from dashboard.diagnostics import build_report
        rows = None
        if runtime():
            try:
                rows = runtime().call(runtime().snapshot())
            except Exception:
                # Raw transport exceptions may contain credentials or URLs.
                rows = None
        response = jsonify(report=build_report(store().root, rows))
        response.headers['Cache-Control'] = 'no-store'
        return response

    @app.route('/api/workspace/shutdown', methods=['GET', 'POST'])
    @login_required
    def workspace_shutdown():
        shutdown = app.config.get('WORKSPACE_SHUTDOWN')
        if shutdown is None:
            return jsonify(error='Matikan ZeiFlow hanya tersedia melalui launcher.'), 503
        try:
            if request.method == 'POST':
                protected_write()
                payload = request.get_json(silent=True)
                if not isinstance(payload, dict) or payload.get('confirmation') != 'MATIKAN':
                    raise ValueError('Konfirmasi Matikan ZeiFlow diperlukan.')
                shutdown.start()
            return jsonify(state=shutdown.snapshot())
        except (OSError, ValueError, PermissionError) as error:
            return failure(error)

    @app.route('/api/workspace/proxies', methods=['GET', 'POST'])
    @login_required
    def workspace_proxies():
        from dashboard.proxies import ProxyStore
        service = ProxyStore(store())
        try:
            if request.method == 'GET':
                return jsonify(service.snapshot())
            protected_write()
            payload = request.get_json(silent=True)
            if not isinstance(payload, dict) or payload.get('action') not in ('save', 'delete', 'test'):
                raise ValueError('Tindakan proxy tidak valid.')
            if runtime():
                result = runtime().call(runtime().proxy_operation(payload['action'], payload), timeout=15)
            else:
                import core.state as state
                if state.bot_instances:
                    raise ValueError('Hentikan akun pada proses lama dahulu.')
                if payload['action'] == 'save':
                    result = {'id': service.save(payload), 'message': 'Proxy disimpan.'}
                elif payload['action'] == 'delete':
                    service.delete(payload.get('id'), payload.get('revision'))
                    result = {'message': 'Proxy dihapus.'}
                else:
                    import asyncio
                    result = asyncio.run(service.test(payload.get('id'), payload.get('revision')))
            return jsonify(result=result)
        except (OSError, ValueError, KeyError, PermissionError, concurrent.futures.TimeoutError) as error:
            return failure(error)

    @app.route('/api/workspace/security')
    @login_required
    def workspace_security():
        try:
            if runtime():
                accounts = runtime().call(runtime().security_snapshot())
            else:
                accounts = []
                for account in store().document()['accounts']:
                    key = account_key(account)
                    accounts.append({'id': key, 'name': account.get('name', 'Akun'), 'status': 'stopped',
                                     'reason': 'Launcher belum aktif; status runtime tidak tersedia.',
                                     'security_hold': False, 'monitoring_enabled': store().settings(key).get('security', {}).get('enabled', True),
                                     'counters': {'warnings': None, 'bans': None, 'captchas': None}, 'events': [], 'observed': False})
            return jsonify(accounts=accounts, managed=runtime() is not None)
        except (OSError, ValueError, KeyError, concurrent.futures.TimeoutError) as error:
            return failure(error)

    @app.route('/api/workspace/update', methods=['GET', 'POST'])
    @login_required
    def workspace_update():
        updater = app.config.get('WORKSPACE_UPDATER')
        if updater is None:
            return jsonify(state={'status': 'unavailable', 'message': 'Buka melalui launcher zeiflow untuk memakai update dashboard.'})
        try:
            if request.method == 'POST':
                protected_write()
                payload = request.get_json(silent=True)
                if not isinstance(payload, dict):
                    raise ValueError('JSON object diperlukan.')
                updater.start(payload.get('action'), payload.get('target'))
            return jsonify(state=updater.snapshot())
        except (OSError, ValueError, PermissionError) as error:
            return failure(error)

    @app.route('/api/workspace/backups', methods=['GET', 'POST'])
    @login_required
    def workspace_backups():
        from dashboard.backups import WorkspaceBackups
        service = WorkspaceBackups(store().root)
        try:
            if request.method == 'GET':
                return jsonify(backups=service.list())
            protected_write()
            payload = request.get_json(silent=True)
            if not isinstance(payload, dict) or payload.get('action') not in ('create', 'restore'):
                raise ValueError('Pilih tindakan backup yang valid.')
            identifier = None
            if payload['action'] == 'restore':
                identifier = payload.get('id')
                if payload.get('confirmation') != identifier or not identifier:
                    raise ValueError('Konfirmasi ID backup diperlukan sebelum pemulihan.')
                service.read(identifier)
            engine = runtime()
            if engine:
                result = engine.call(engine.backup_operation(service, identifier), timeout=120)
            else:
                import core.state as state
                if state.bot_instances:
                    raise ValueError('Hentikan akun pada proses lama sebelum melanjutkan.')
                with store().lock:
                    result = service.restore(identifier) if identifier else service.create()
            return jsonify(result=result)
        except (OSError, ValueError, KeyError, PermissionError, RuntimeError, sqlite3.Error, concurrent.futures.TimeoutError) as error:
            return failure(error)

    @app.route('/legacy')
    @login_required
    def legacy_workspace():
        return render_template('index.html')

    @app.route('/api/workspace')
    @login_required
    def workspace_snapshot():
        try:
            session.setdefault('workspace_csrf', secrets.token_hex(24))
            doc = store().document()
            engine = runtime()
            if engine is not None:
                accounts = engine.call(engine.snapshot())
            else:
                accounts = [{'id': account_key(a), 'name': a.get('name', 'Akun'),
                             'enabled': a.get('enabled', True), 'channels': a.get('channels', []),
                             'status': 'stopped', 'reason': '', 'channel': str(a.get('channels', ['—'])[0] if a.get('channels') else '—'),
                             'server': '', 'hunt': None, 'battle': None, 'duration': None,
                             'last': 'Jalankan launcher zeiflow untuk mengaktifkan kontrol akun.', 'busy': False} for a in doc['accounts']]
            proxies = store()._read(store().root / 'proxies.json', {'proxies': []}).get('proxies', [])
            from utils.problem_notices import account_notices
            return jsonify(accounts=accounts, notifications=account_notices(accounts, doc['accounts']), revision=revision(doc), csrf=session['workspace_csrf'],
                           managed=engine is not None, host={'mobile': 'TERMUX_VERSION' in os.environ or 'com.termux' in os.environ.get('PREFIX', ''), 'name': platform.node()},
                           proxies=[{'id': p.get('id'), 'label': p.get('label', 'Proxy')} for p in proxies if p.get('enabled', True)])
        except (OSError, ValueError, KeyError, concurrent.futures.TimeoutError) as error:
            return failure(error)

    @app.route('/api/workspace/accounts', methods=['POST'])
    @login_required
    def workspace_account_save():
        try:
            protected_write()
            payload = request.get_json(silent=True)
            if not isinstance(payload, dict):
                raise ValueError('JSON object diperlukan.')
            key = payload.get('id')
            engine = runtime()
            key = engine.call(engine.save_account(payload)) if engine else store().save_account(payload)
            return jsonify(id=key, message='Akun disimpan. Belum dijalankan.')
        except (OSError, ValueError, KeyError, PermissionError, concurrent.futures.TimeoutError) as error:
            return failure(error)

    @app.route('/api/workspace/accounts/<key>/settings', methods=['GET', 'POST'])
    @login_required
    def workspace_account_settings(key):
        try:
            cfg = store().settings(key)
            if request.method == 'POST':
                protected_write()
                payload = request.get_json(silent=True)
                if not isinstance(payload, dict):
                    raise ValueError('JSON object diperlukan.')
                engine = runtime()
                if engine:
                    engine.call(engine.save_settings(key, payload.get('settings'), payload.get('revision')))
                else:
                    store().save_settings(key, payload.get('settings'), payload.get('revision'))
                return jsonify(message='Fitur disimpan. Berlaku saat akun dimulai kembali.')
            account = store().find(key)
            return jsonify(settings=cfg, revision=revision(cfg), account={'id': key, 'name': account.get('name', 'Akun'),
                           'channels': account.get('channels', []), 'enabled': account.get('enabled', True),
                           'proxy_id': account.get('proxy_id'), 'has_token': bool(account.get('token'))})
        except (OSError, ValueError, KeyError, PermissionError, concurrent.futures.TimeoutError) as error:
            return failure(error)

    @app.route('/api/workspace/features/copy', methods=['POST'])
    @login_required
    def workspace_feature_copy():
        from dashboard.feature_copy import FeatureCopy
        try:
            protected_write()
            payload = request.get_json(silent=True)
            if not isinstance(payload, dict) or payload.get('action') not in ('preview', 'apply'):
                raise ValueError('Pilih pratinjau atau konfirmasi salin yang valid.')
            service = FeatureCopy(store())
            if payload['action'] == 'preview':
                return jsonify(preview=service.preview(payload.get('source'), payload.get('targets')))
            if runtime():
                result = runtime().call(runtime().copy_features(service, payload), timeout=30)
            else:
                import core.state as state
                if state.bot_instances:
                    raise ValueError('Hentikan akun pada proses lama dahulu.')
                result = service.apply(payload)
            return jsonify(result=result, message='Salinan disimpan. Akun tujuan tidak otomatis dijalankan.')
        except (OSError, ValueError, KeyError, PermissionError, RuntimeError, concurrent.futures.TimeoutError) as error:
            return failure(error)

    @app.route('/api/workspace/accounts/<key>', methods=['DELETE'])
    @login_required
    def workspace_delete(key):
        try:
            protected_write()
            payload = request.get_json(silent=True)
            if not isinstance(payload, dict):
                raise ValueError('JSON object diperlukan.')
            if runtime():
                runtime().call(runtime().delete_account(key, payload.get('name'), payload.get('revision')), timeout=20)
            else:
                store().delete_account(key, payload.get('name'), payload.get('revision'))
            return jsonify(message='Akun dihapus dari daftar aktif. Riwayat, backup dan berkas fitur lama dipertahankan untuk pemulihan.')
        except (OSError, ValueError, KeyError, PermissionError, concurrent.futures.TimeoutError) as error:
            return failure(error)

    @app.route('/api/workspace/control', methods=['POST'])
    @login_required
    def workspace_control():
        try:
            protected_write()
            if runtime() is None:
                return jsonify(error='Kontrol belum aktif. Buka aplikasi melalui launcher zeiflow.'), 503
            payload = request.get_json(silent=True)
            if not isinstance(payload, dict):
                raise ValueError('JSON object diperlukan.')
            return jsonify(results=runtime().call(runtime().control(payload.get('action'), payload.get('ids'))))
        except (OSError, ValueError, KeyError, PermissionError, concurrent.futures.TimeoutError) as error:
            return failure(error)

    @app.route('/api/workspace/accounts/<key>/acknowledge', methods=['POST'])
    @login_required
    def workspace_acknowledge(key):
        try:
            protected_write()
            payload = request.get_json(silent=True)
            if not isinstance(payload, dict) or payload.get('confirmed') is not True:
                raise ValueError('Konfirmasi penanganan manual diperlukan.')
            if runtime() is None:
                raise ValueError('Launcher belum aktif.')
            runtime().call(runtime().acknowledge_security(key))
            return jsonify(message='Konfirmasi dicatat. Akun tetap dijeda atau berhenti sampai kamu melanjutkannya.')
        except (OSError, ValueError, KeyError, PermissionError, concurrent.futures.TimeoutError) as error:
            return failure(error)
