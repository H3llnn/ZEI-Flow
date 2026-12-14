# Status ZeiFlow

Diperbarui 14 Desember 2026. Repository public: [H3llnn/ZEI-Flow](https://github.com/H3llnn/ZEI-Flow).
Status ini menggantikan daftar baseline 10 Desember; bukti lama tidak otomatis berlaku untuk fitur baru.

## Sudah diimplementasikan

- Launcher satu instance, dashboard Tabler lokal untuk HP/laptop, tanpa otomatis menjalankan akun.
- Beranda seluruh akun; Mulai/Jeda/Lanjutkan/Berhenti; tambah/edit/hapus dengan konfirmasi; token kosong saat edit mempertahankan token tersimpan.
- Form lengkap pengaturan fitur per akun, pemeriksaan perubahan belum disimpan, dan salin fitur dari satu akun sumber tanpa menyalin identitas akun.
- Pelengkapan konfigurasi yang hilang tanpa mengganti nilai lama; backup sebelum penulisan konfigurasi.
- History dan grafik SQLite dalam Tabler, filter tanggal/sesi/pencarian, serta kompatibilitas database legacy.
- Pemantauan Security dan pengelolaan proxy melalui Tabler; password proxy disamarkan.
- Backup/pemulihan workspace melalui dashboard, checksum dan backup pengaman; akun wajib berhenti, auth dashboard tidak dipulihkan.
- Update melalui dashboard: pemeriksaan Git, backup, fast-forward, setup-only dan permintaan restart; akun tetap berhenti.
- Matikan ZeiFlow melalui web: hentikan akun, simpan statistik/akhir sesi, lalu tutup server; kegagalan ditampilkan.
- Login dengan opsi ingat perangkat, ganti password dan keluarkan semua sesi dashboard. Logout dashboard tidak menghentikan akun.
- Preferensi ukuran teks/kepadatan kartu lokal di browser; notifikasi Termux memakai subprocess tanpa shell; DNS/TLS normal.
- Branding ZeiFlow by Zeisss; lisensi dan atribusi upstream dipertahankan. Proyek tetap fork, bukan implementasi independen.

Rincian perilaku, prosedur update, dan batas fitur: [PHASE1.md](PHASE1.md).
Keputusan desain: [PRODUCT_SPEC.md](PRODUCT_SPEC.md). Audit struktur upstream: [FEATURE_STATUS.md](FEATURE_STATUS.md).

## Bukti verifikasi

- Source `d8230077ef22a80103d54cd2f0201acc69cac617`: [CI sukses](https://github.com/H3llnn/ZEI-Flow/actions/runs/49090105012), kedua job Python 3.10/3.13. Workflow menjalankan tes Python, syntax shell, syntax JavaScript dan tes form/History Node; tidak menjalankan akun Discord atau browser.
- Suite lokal Windows Python3.13 terbaru: 184 tes (183 lulus, satu tes POSIX dilewati). Lima puluh tes event reconnect/workspace fokus lulus pada Python3.10; tes Node form, salin massal, notifikasi, jaringan, laporan dan History juga lulus. Bukti tiap tahap ada di PHASE1.
- Launcher shutdown diuji sebagai proses nyata dengan HTTP loopback dan data sintetis. Updater diuji dengan Git lokal nyata dan setup sintetis; restart melalui exec pada perangkat belum dibuktikan.
- Pengguna melaporkan versi sebelumnya berjalan di Termux, dashboard dapat login, akun tetap tersimpan, serta History/statistik bertambah. Ini bukan verifikasi setiap fitur terbaru atau seluruh modul upstream.
- Inspeksi browser fitur terbaru terhambat timeout alat. Tes sintetis tidak menggantikan pemeriksaan visual/perangkat.
- Dependency/bootstrap Windows pernah diuji pada environment terisolasi Python 3.10/3.13; auto-install Python/Git belum dibuktikan. Prasyarat kandidat tetap manual.

## Masih terbuka

- [ ] Pengujian perangkat terbaru: form, proxy, Security, History, backup/restore, update/restart, shutdown, login dan sesi. Pengguna menunda pengujian perangkat.
- [x] Akses IPv4 privat opt-in melalui Pengaturan, login wajib, default instalasi baru tetap loopback; restart memerlukan akun berhenti. Lihat WIFI_ACCESS.md. Pengujian HP–laptop nyata masih tertunda.
- [x] Setup/shortcut terpandu Windows dan Termux, backup sebelum setup, widget Termux dan Desktop .lnk. Petunjuk ada di GUIDED_SETUP.md; pengujian widget/klik shortcut pada perangkat pengguna masih tertunda.
- [x] Laporan masalah lokal dengan pratinjau dan penanda kredensial [DISAMARKAN]; hanya informasi diagnosis yang diizinkan, salin atas tindakan pengguna. Pengujian clipboard perangkat masih tertunda.
- [x] Notifikasi masalah dengan dedup per akun/jenis/kanal, panel Detail di dashboard dan deep link Termux; lihat NOTIFICATIONS.md. Ketukan/visual perangkat belum diuji.
- [x] Salin fitur ke beberapa akun dengan pratinjau, persetujuan dan revisi server; channel/token/proxy/security serta security hold dipertahankan. Backup/rollback dan legacy sharing diuji sintetis; lihat FEATURE_COPY.md. Visual perangkat masih tertunda.
- [x] Verifikasi transport sintetis reconnect/timeout/stop, SDK pinned serta perbaikan readiness/pause/statistik/pengiriman antrean. Lihat RECONNECT.md.
- [ ] Kebijakan batas jumlah retry/jeda dan tombol Coba lagi sesuai spesifikasi; angkanya belum ditetapkan. SDK saat ini masih mencoba ulang tanpa batas jumlah.
- [ ] Verifikasi Android saat layar terkunci dan kehilangan/pergantian jaringan nyata.
- [ ] Peninjauan kandidat terbaru, pengemasan ulang dan persetujuan sebelum tag/GitHub Release.

## Batas penting

History sesi belum memiliki identitas akun; cash mengikuti rentang tanggal, bukan pilihan sesi. Grafik membatasi cuplikan dan memberi label batas tersebut. Backup workspace mengandung kredensial akun/proxy; simpan lokal. Restore memiliki rollback dan backup pengaman, tetapi bukan transaksi atomik lintas file saat listrik mati. Retensi backup otomatis belum tersedia.

Kandidat lama v0.1.0-rc.1 tidak mewakili seluruh source terbaru. Lihat [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md); belum ada tag atau GitHub Release.
