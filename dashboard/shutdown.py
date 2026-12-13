"""Graceful, observable shutdown. Saving failures keep the dashboard alive."""
import threading


class WorkspaceShutdown:
    def __init__(self, runtime, save_stats, end_history, stop_server):
        self.runtime = runtime
        self.save_stats, self.end_history, self.stop_server = save_stats, end_history, stop_server
        self.lock = threading.Lock()
        self.state = {'status': 'idle', 'message': 'ZeiFlow masih berjalan.'}
        self.saved = False

    def snapshot(self):
        with self.lock:
            return dict(self.state)

    def busy(self):
        return self.snapshot()['status'] in ('stopping', 'closing')

    def start(self):
        with self.lock:
            if self.state['status'] in ('stopping', 'closing'):
                return None
            self.state = {'status': 'stopping', 'message': 'Menghentikan semua akun dan menyimpan riwayat…'}
        thread = threading.Thread(target=self._work, daemon=True, name='zeiflow-shutdown')
        thread.start()
        return thread

    def _work(self):
        try:
            self.runtime.call(self.runtime.stop_all(), timeout=60)
            if self.save_stats() is not True:
                raise OSError('Statistics not saved')
            self.end_history()
            with self.lock:
                self.saved = True
                self.state = {'status': 'closing', 'message': 'Semua akun dihentikan dan riwayat tersimpan. Menutup ZeiFlow…'}
            # Allow the browser to read the saved result before the server closes.
            timer = threading.Timer(1.5, self.stop_server)
            timer.daemon = True
            timer.start()
        except Exception:
            with self.lock:
                self.state = {'status': 'error', 'message': 'Penutupan belum selesai. Akun tidak akan dimulai lagi; dashboard tetap terbuka. Periksa penyimpanan lalu coba Matikan ZeiFlow kembali.'}
