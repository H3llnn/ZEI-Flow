"""One event loop owns bot lifecycles; web requests never run bot coroutines."""
import asyncio
import threading
import time

from dashboard.account_store import account_key

READY_TIMEOUT = 60.0


class AccountRuntime:
    def __init__(self, store, bot_factory=None):
        from utils.problem_notices import NoticeRegistry
        self.notice_registry = NoticeRegistry()
        self.store = store
        self.bot_factory = bot_factory
        self.loop = asyncio.new_event_loop()
        self.records = {}
        self.shutting_down = False
        self.thread = threading.Thread(target=self.loop.run_forever, daemon=True, name='zeiflow-accounts')
        self.thread.start()

    def call(self, coroutine, timeout=5):
        return asyncio.run_coroutine_threadsafe(coroutine, self.loop).result(timeout)

    def _record(self, key):
        return self.records.setdefault(key, {'status': 'stopped', 'reason': '', 'bot': None,
                                            'task': None, 'manual_pause': False, 'started': None,
                                            'elapsed': None, 'security_hold': False,
                                            'baseline_hunt': 0, 'baseline_battle': 0,
                                            'last': 'Belum dijalankan', 'hunt': None, 'battle': None})

    async def snapshot(self):
        import core.state as state
        result = []
        for account in self.store.document()['accounts']:
            key = account_key(account)
            record = self._record(key)
            bot = record['bot']
            status = record['status']
            reason = record['reason']
            uid = str(bot.user.id) if bot is not None and bot.user else None
            stats = state.account_stats.get(uid, {}) if uid else {}
            if bot is not None and status not in ('stopping', 'attention'):
                if getattr(bot, 'paused', False) and ((record['started'] is not None and not record['manual_pause']) or getattr(bot, 'throttle_until', 0) == float('inf') or stats.get('current_captcha')):
                    status = 'attention'
                    reason = 'Akun dijeda oleh sistem keamanan. Periksa pesan Discord dan tangani verifikasi secara manual.'
                    record.update(security_hold=True, reason=reason)
                elif not getattr(bot, 'is_ready', False):
                    status = 'connecting'
                else:
                    status = 'paused' if record['manual_pause'] else 'running'
            logs = [entry for entry in state.command_logs if uid and str(entry.get('bot_id')) == uid]
            if status not in ('attention', 'connecting', 'stopping') and not record['security_hold']:
                self.notice_registry.resolve(key)
            if stats:
                record['hunt'] = max(0, stats.get('session_hunt_count', 0) - record['baseline_hunt'])
                record['battle'] = max(0, stats.get('session_battle_count', 0) - record['baseline_battle'])
            result.append({'id': key, 'name': account.get('name', 'Akun'),
                           'enabled': account.get('enabled', True), 'status': status,
                           'reason': reason, 'channels': account.get('channels', []),
                           'security_hold': record['security_hold'],
                           'notice_kind': 'ban' if self.notice_registry.has(key, 'ban') else None,
                           'channel': record.get('channel_name') or str(account.get('channels', ['—'])[0] if account.get('channels') else '—'),
                           'server': record.get('server_name', ''),
                           'hunt': record['hunt'], 'battle': record['battle'],
                           'duration': int(time.time() - record['started']) if bot is not None and record['started'] else record['elapsed'],
                           'last': str(logs[0].get('message', record['last']) if logs and status == 'running' else record['last']).replace(account.get('token', '') or '\x00', '[disamarkan]'),
                           'busy': status in ('connecting', 'stopping')})
        return result

    async def _ready_check(self, key, bot):
        import core.state as state
        record = self._record(key)
        record['security_uid'] = str(bot.user.id)
        try:
            for identifier in self.store.find(key)['channels']:
                channel = bot.get_channel(int(identifier))
                if channel is None:
                    channel = await bot.fetch_channel(int(identifier))
                if hasattr(channel, 'permissions_for'):
                    permissions = channel.permissions_for(channel.guild.me)
                    if not permissions.view_channel or not permissions.send_messages:
                        raise PermissionError()
                if int(identifier) == int(bot.channel_id):
                    record['channel_name'] = getattr(channel, 'name', str(identifier))
                    record['server_name'] = getattr(getattr(channel, 'guild', None), 'name', '')
        except Exception:
            record.update(status='attention', reason='Channel tidak dapat diakses. Periksa ID dan izin akun.')
            bot.paused = True
            return False
        stats = state.account_stats.get(str(bot.user.id), {})
        held = (record['security_hold'] or getattr(bot, 'throttle_until', 0) == float('inf') or
                bool(stats.get('current_captcha')) or
                (getattr(bot, '_already_ready', False) and bot.paused and not record['manual_pause']))
        if held:
            record['security_hold'] = True
        bot.paused = bool(record['manual_pause'] or held)
        if record['started'] is None:
            record['baseline_hunt'] = stats.get('session_hunt_count', 0)
            record['baseline_battle'] = stats.get('session_battle_count', 0)
        return True

    async def security_snapshot(self):
        import core.state as state
        rows = await self.snapshot()
        for row in rows:
            record = self._record(row['id'])
            bot = record['bot']
            if bot is not None and bot.user:
                record['security_uid'] = str(bot.user.id)
            uid = record.get('security_uid')
            stats = state.account_stats.get(uid) if uid else None
            cfg = self.store.settings(row['id']).get('security', {})
            # Return only explicit monitoring fields. Never return message bodies,
            # challenge URLs, provider keys, tokens or webhook configuration.
            events = []
            titles = {'ALARM': 'Peringatan keamanan', 'SECURITY': 'Kejadian keamanan'}
            for entry in state.command_logs:
                if uid and str(entry.get('bot_id')) == uid and entry.get('type') in titles:
                    events.append({'time': str(entry.get('time', ''))[:30], 'title': titles[entry['type']]})
                    if len(events) == 10:
                        break
            row.update(monitoring_enabled=cfg.get('enabled', True),
                       counters={key: stats.get(source, 0) if stats is not None else None for key, source in
                                 [('warnings', 'warnings_detected'), ('bans', 'bans_detected'), ('captchas', 'captchas_solved')]},
                       events=events, observed=stats is not None)
        return [{key: row[key] for key in ('id', 'name', 'status', 'reason', 'security_hold', 'monitoring_enabled', 'counters', 'events', 'observed')} for row in rows]

    async def _run(self, key, account, config):
        import core.state as state
        record = self._record(key)
        connection = None
        bot = None
        try:
            if self.bot_factory is None:
                from core.bot import ZeiFlowBot
                from utils.proxy_manager import resolve_account_proxy
                proxy_url, proxy_auth, proxy_label = resolve_account_proxy(account)
                if account.get('proxy_id') and not proxy_url:
                    raise ValueError('proxy unavailable')
                factory = ZeiFlowBot
                extra = {'proxy_url': proxy_url, 'proxy_auth': proxy_auth, 'proxy_label': proxy_label}
            else:
                factory = self.bot_factory
                extra = {}
            bot = factory(token=account['token'], channels=account['channels'], managed_config=config, **extra)
            bot.workspace_account_id = key
            bot.workspace_account_name = account.get('name', 'Akun')
            bot.workspace_notice_registry = self.notice_registry
            bot.paused = True
            bot._managed_ready_check = lambda instance: self._ready_check(key, instance)
            record['bot'] = bot
            state.bot_instances.append(bot)
            connection = asyncio.create_task(bot.run_bot())
            deadline = self.loop.time() + READY_TIMEOUT
            while not getattr(bot, 'is_ready', False):
                if record['status'] == 'attention':
                    return
                if connection.done():
                    await connection
                    raise ConnectionError()
                if self.loop.time() >= deadline:
                    raise TimeoutError()
                await asyncio.sleep(.1)
            record.update(status='running', started=time.time(), last='Akun terhubung')
            await connection
            if record['status'] != 'stopping':
                record.update(status='attention', reason='Koneksi akun berakhir. Periksa koneksi lalu coba lagi.')
        except asyncio.CancelledError:
            raise
        except Exception:
            # Exceptions from transports may contain credentials. Never expose them.
            record.update(status='attention', reason='Tidak dapat menghubungkan akun. Periksa token, proxy, dan koneksi.')
        finally:
            if bot is not None:
                if bot.user and record['started']:
                    stats = state.account_stats.get(str(bot.user.id), {})
                    record['hunt'] = max(0, stats.get('session_hunt_count', 0) - record['baseline_hunt'])
                    record['battle'] = max(0, stats.get('session_battle_count', 0) - record['baseline_battle'])
                    record['elapsed'] = int(time.time() - record['started'])
                bot.paused = True
                bot.active = False
                try:
                    await asyncio.wait_for(bot.close(), timeout=10)
                except Exception:
                    record['reason'] = 'Koneksi sudah dihentikan; pemeriksaan penutupan mengalami kendala.'
                    record['unclosed_bot'] = bot
                if bot in state.bot_instances:
                    state.bot_instances.remove(bot)
            if connection is not None:
                connection.cancel()
                await asyncio.gather(connection, return_exceptions=True)
            record['bot'] = None

    async def control(self, action, keys=None):
        if self.shutting_down and action != 'stop':
            raise ValueError('ZeiFlow sedang ditutup. Akun tidak dapat dimulai lagi.')
        if action not in ('start', 'pause', 'resume', 'stop'):
            raise ValueError('Tindakan tidak dikenal.')
        accounts = self.store.document()['accounts']
        known = {account_key(a) for a in accounts}
        if keys is not None and (not isinstance(keys, list) or any(not isinstance(k, str) or k not in known for k in keys)):
            raise ValueError('Pilihan akun tidak valid.')
        before = {row['id']: row for row in await self.snapshot()}
        results = []
        for account in accounts:
            key = account_key(account)
            if keys is not None and key not in keys:
                continue
            record = self._record(key)
            status = before[key]['status']
            changed = False
            if action == 'start' and account.get('enabled', True) and status == 'stopped':
                if not account.get('token') or not account.get('channels'):
                    record.update(status='attention', reason='Token dan channel wajib diisi sebelum memulai.')
                else:
                    from dashboard.account_store import channel_ids
                    try:
                        channel_ids(account['channels'])
                        config = self.store.settings(key)
                        record.update(status='connecting', reason='', manual_pause=False, started=None,
                                      elapsed=None, hunt=None, battle=None, last='Memeriksa kesiapan akun…')
                        record['task'] = asyncio.create_task(self._run(key, account, config))
                        changed = True
                    except (OSError, ValueError):
                        record.update(status='attention', reason='Konfigurasi akun tidak valid. Periksa channel dan pengaturan fitur.')
            elif action in ('start', 'resume') and status == 'paused' and account.get('enabled', True):
                record['manual_pause'] = False
                record['bot'].paused = False
                record.update(status='running', last='Aktivitas dilanjutkan')
                changed = True
            elif action == 'pause' and status == 'running':
                record['manual_pause'] = True
                record['bot'].paused = True
                record.update(status='paused', last='Dijeda oleh pengguna')
                changed = True
            elif action == 'stop' and record['status'] != 'stopping' and (record['bot'] is not None or record.get('unclosed_bot') is not None or record['status'] == 'connecting' or (status == 'attention' and not record['security_hold'])):
                # Stop never clears a security hold into a state Mulai Semua can resume.
                held = record['security_hold']
                reason = before[key]['reason']
                record['status'] = 'stopping'
                if record['task'] is not None:
                    record['task'].cancel()
                    await asyncio.gather(record['task'], return_exceptions=True)
                if record.get('unclosed_bot') is not None:
                    try:
                        await asyncio.wait_for(record['unclosed_bot'].close(), timeout=10)
                    except Exception:
                        record.update(status='attention', reason='Koneksi lama belum selesai ditutup. Coba Berhenti lagi sebelum Mulai.')
                        raise ValueError(record['reason']) from None
                    record.pop('unclosed_bot', None)
                record.update(status='attention' if held else 'stopped', reason=reason if held else '',
                              last='Koneksi akun dihentikan', manual_pause=False)
                changed = True
            results.append({'id': key, 'changed': changed})
        return results

    async def reset_after_edit(self, key):
        record = self._record(key)
        if record['bot'] is not None:
            raise ValueError('Hentikan akun sebelum mengubah akun atau pengaturannya.')
        if record['security_hold']:
            record.update(status='attention', last='Pengaturan tersimpan. Penanganan keamanan masih diperlukan.')
        else:
            record.update(status='stopped', reason='', last='Pengaturan diperbarui; belum dijalankan')

    async def acknowledge_security(self, key):
        self.store.find(key)
        record = self._record(key)
        if not record['security_hold']:
            raise ValueError('Akun tidak sedang menunggu penanganan keamanan.')
        # This is an explicit user acknowledgement, never a solver or auto-resume.
        bot = record['bot']
        if bot is not None:
            import core.state as state
            bot.paused = True
            bot.throttle_until = 0
            if bot.user:
                state.account_stats.get(str(bot.user.id), {}).update(current_captcha=None)
        record.update(security_hold=False, status='paused' if bot else 'stopped',
                      manual_pause=bool(bot), reason='', last='Penanganan manual dikonfirmasi; aktivitas belum dilanjutkan')
        self.notice_registry.resolve(key)

    async def save_account(self, payload):
        key = payload.get('id')
        if key:
            record = self._record(key)
            if record['bot'] is not None or record['status'] in ('connecting', 'stopping'):
                raise ValueError('Hentikan akun sebelum mengubah pengaturannya.')
        key = self.store.save_account(payload)
        await self.reset_after_edit(key)
        return key

    async def save_settings(self, key, cfg, expected_revision):
        record = self._record(key)
        if record['bot'] is not None or record['status'] in ('connecting', 'stopping'):
            raise ValueError('Hentikan akun sebelum menyimpan fitur. Pengaturan berlaku saat Mulai berikutnya.')
        self.store.save_settings(key, cfg, expected_revision)
        await self.reset_after_edit(key)

    async def copy_features(self, service, payload):
        if self.shutting_down:
            raise ValueError('ZeiFlow sedang ditutup atau restart. Tunggu sebelum menyalin fitur.')
        targets = payload.get('targets')
        if not isinstance(targets, list) or any(not isinstance(key, str) for key in targets):
            raise ValueError('Daftar tujuan tidak valid.')
        for key in targets:
            record = self._record(key)
            if record['status'] in ('running', 'paused', 'connecting', 'stopping') or record['bot'] is not None or record.get('unclosed_bot') is not None or (record['task'] is not None and not record['task'].done()):
                raise ValueError('Hentikan seluruh akun tujuan dahulu. Tidak ada akun yang dilewati atau ditimpa diam-diam.')
        return service.apply(payload)

    async def delete_account(self, key, name, expected_revision):
        from dashboard.account_store import revision
        if revision(self.store.document()) != expected_revision:
            raise ValueError('Daftar akun berubah. Muat ulang sebelum menghapus.')
        if self.store.find(key).get('name') != name:
            raise ValueError('Nama konfirmasi tidak cocok.')
        await self.control('stop', [key])
        record = self._record(key)
        if record['bot'] is not None or (record['task'] and not record['task'].done()):
            raise ValueError('Akun belum selesai berhenti. Coba lagi setelah status diperbarui.')
        self.store.delete_account(key, name, expected_revision)
        self.records.pop(key, None)

    async def proxy_operation(self, action, payload):
        from dashboard.proxies import ProxyStore
        service = ProxyStore(self.store)
        key = payload.get('id')
        if key and action != 'test':
            for account in self.store.document()['accounts']:
                if account.get('proxy_id') == key:
                    record = self._record(account_key(account))
                    if record['bot'] is not None or record['status'] in ('connecting', 'stopping'):
                        raise ValueError('Hentikan akun yang memakai proxy ini sebelum mengubahnya.')
        if action == 'save':
            return {'id': service.save(payload), 'message': 'Proxy disimpan. Penugasan akun tetap dipertahankan.'}
        if action == 'delete':
            service.delete(key, payload.get('revision'))
            return {'message': 'Proxy dihapus. Akun tidak diubah.'}
        if action == 'test':
            return await service.test(key, payload.get('revision'))
        raise ValueError('Tindakan proxy tidak valid.')

    async def network_operation(self, service, payload):
        if any(r['bot'] is not None or (r['task'] is not None and not r['task'].done()) for r in self.records.values()):
            raise ValueError('Hentikan semua akun dahulu sebelum restart jaringan. Jeda saja belum cukup.')
        service.apply(payload)
        self.shutting_down = True

    async def backup_operation(self, service, identifier=None, kind='manual'):
        if any(r['bot'] is not None or (r['task'] is not None and not r['task'].done()) for r in self.records.values()):
            raise ValueError('Hentikan semua akun dahulu. Jeda saja belum cukup untuk backup atau pemulihan.')
        with self.store.lock:
            result = service.restore(identifier) if identifier else service.create(kind)
            if identifier:
                self.records.clear()
            return result

    async def stop_all(self):
        self.shutting_down = True
        for record in self.records.values():
            if record['bot'] is not None:
                record['bot'].paused = True
            if record['task'] is not None and not record['task'].done() and record['status'] != 'stopping':
                record['status'] = 'stopping'
                record['task'].cancel()
        await asyncio.gather(*(r['task'] for r in self.records.values() if r['task'] is not None), return_exceptions=True)
        for record in self.records.values():
            if record.get('unclosed_bot') is not None:
                await asyncio.wait_for(record['unclosed_bot'].close(), timeout=10)
                record.pop('unclosed_bot', None)
            if record['bot'] is None and record['status'] == 'stopping':
                record['status'] = 'stopped'

    def close(self):
        try:
            self.call(self.stop_all(), timeout=20)
        finally:
            self.loop.call_soon_threadsafe(self.loop.stop)
            self.thread.join(timeout=5)
            if not self.thread.is_alive():
                self.loop.close()
