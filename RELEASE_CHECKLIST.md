# Checklist rilis ZeiFlow

Diperbarui 10 Desember 2026. Baseline kode terverifikasi: `078663f`. **Status: belum siap dinyatakan rilis penuh.** Dokumen ini tidak menerbitkan release, mengganti versi, atau menyetujui fitur tambahan.

## Bukti yang sudah tersedia

- [x] 49 tes Python lokal lulus pada Python3.10.11; [CI baseline sukses](https://github.com/H3llnn/ZEI-Flow/actions/runs/48483665453) pada Python3.10/3.13, dua job, 23 detik. CI menggunakan dependency tes, bukan instalasi dependency aplikasi penuh.
- [x] Dependency aplikasi + tambahan setup dipasang pada venv Windows Python3.10.11 dan3.13.17; `pip check` dan 13 import lulus. Bukti instalasi ini mendahului penambahan tes terbaru; bukan klaim 49 tes dijalankan pada kedua venv saat itu.
- [x] Login, Overview/History, filter cash, preferensi tampilan dan kondisi gagal diuji dengan Flask/SQLite sintetis; desktop serta mobile320/390px diperiksa.
- [x] Kompatibilitas database, backup/restore dan pembatalan update saat backup gagal diuji dengan SQLite sintetis.
- [x] Batch Windows dengan setup asli lulus untuk clone dan update+backup pada checkout sementara; auth tetap, accounts kosong. Salinan batch memakai target/repo lokal dan `--setup-only`, bukan peluncuran `--quick`.
- [x] Kegagalan setup diteruskan sebagai exit1 dari CLI hingga batch; sukses setup-only tetap exit0. Diuji dengan fault injection dan tanpa akun/bot.
- [x] Perbaikan shell Termux dan DNS/TLS memiliki tes regresi; tidak ada `os.system()` pada notifikasi, override resolver/IP tetap, atau `verify=False` pada kode aplikasi yang diaudit.
- [x] Bootstrap CLI asli dari venv kosong Python3.10.11 lulus setelah penegakan pin: seluruh9pin cocok, pip check/13 import/57 tes lulus; setup ulang menjaga auth dan akun kosong. CI untuk perubahan penegakan pin belum diperiksa.

## Keputusan wajib sebelum memilih kandidat

- [ ] Tetapkan cakupan fitur dan platform yang akan dinyatakan didukung. Jangan mengklaim runtime akun/bot atau layanan pihak ketiga teruji; belum ada bukti pengujian tersebut.
- [ ] Putuskan apakah Android/Termux masuk rilis ini. Jika tidak, nyatakan belum didukung/eksperimental pada catatan rilis, bukan menandai pengujiannya selesai.
- [ ] Putuskan dukungan auto-install Python/Git: verifikasi pada lingkungan bersih, atau tetapkan prasyarat pemasangan manual dan sesuaikan prosedur sebelum rilis. Jangan mengubah installer tanpa persetujuan lingkup.
- [ ] Tentukan nomor versi, jenis rilis (misalnya prerelease), serta commit kandidat. Versi saat ini masih `0.1.0-dev`.

## Pengujian yang masih terbuka

Temuan versi rich/aiohttp yang sebelumnya meleset sudah diperbaiki dan diuji ulang dari venv kosong. Bukti bootstrap ini memakai CLI asli `--setup-only`; alur installer produksi dan auto-install Python/Git tetap dibedakan. Exit0 saja tidak cukup: periksa pin, import dan tes.

| Pekerjaan | Kriteria selesai | Bukti yang disimpan |
| --- | --- | --- |
| Installer Windows saat dependency belum ada | Pada lingkungan bersih dan target D, pemasangan dependency lewat setup asli berhasil dan semua pin requirements dipenuhi; kegagalan instalasi menghasilkan nonzero; tidak menyentuh akun/token pengguna | Versi OS/Python, commit, log installer/setup, pemeriksaan pin, pip check, exit code |
| Auto-install Python/Git, bila didukung | Berhasil dan gagal diuji tanpa mengganggu instalasi pengguna; lokasi pemasangan dan perubahan sistem terdokumentasi | Log VM/lingkungan uji dan perubahan yang terjadi |
| Alur installer produksi | Jalur yang akan didokumentasikan untuk pengguna diuji sesuai cakupan rilis. Hasil setup-only tidak dianggap bukti quick launch/bot | Perintah/flag, perbedaan harness, hasil, batas pengujian |
| Termux, bila didukung | Instalasi perangkat nyata; notification/vibrate/toast/TTS/media-player berhasil, kanal nonaktif dihormati, dan API yang tidak tersedia tidak merusak alur | Versi Android/Termux/Termux:API, izin, log dan hasil tiap fitur; tanpa akun Discord |
| Kandidat final | CI pada commit kandidat sukses dan pemeriksaan terkait perubahan baru lulus; gunakan bukti yang masih cocok, ulangi jika kode/dependency/lingkungan berubah | Hash commit, tautan CI, laporan uji terkait |

## Pengemasan dan dokumentasi kandidat

- [ ] Selaraskan nomor versi pada UI produk, demo dan log versi dengan keputusan rilis; catat perubahan pada release notes.
- [ ] Siapkan petunjuk mulai dari checkout bersih: prasyarat, instalasi, setup login, lokasi config/data, dan penanganan exit code gagal. Pisahkan demo, dashboard lokal dan runtime yang belum teruji.
- [ ] Dokumentasikan update serta rollback kode dan riwayat SQLite. Backup otomatis hanya mencakup SQLite; konfigurasi/token harus dipertahankan terpisah. Uji pemulihan pada fixture, bukan data pengguna.
- [ ] Periksa daftar file kandidat/arsip: tidak ada token, API key, auth pengguna, config akun/proxy, database/WAL/SHM, backups, log, work atau cache. `.gitignore` saja bukan bukti artefak bersih.
- [ ] Pertahankan LICENSE/atribusi upstream dan lisensi vendor Tabler; pastikan dokumentasi jujur bahwa ZeiFlow merupakan fork.
- [ ] Tinjau konsistensi README, PROJECT_STATUS dan release notes terhadap bukti kandidat; semua keterbatasan tetap terlihat.
- [ ] Dapatkan persetujuan pengguna atas kandidat dan catatan rilis sebelum membuat tag atau menerbitkan GitHub Release. Repository tetap private kecuali pengguna mengubah keputusan.

## Ditunda dan bukan syarat rilis saat ini

- Tabler dan perombakan visual, termasuk desain Profiles baru: ditunda oleh pengguna.
- Backup/restore melalui dashboard dan pemeriksaan kesehatan lokal: usulan tambahan, belum disetujui.
- Feed update otomatis dan retensi backup: belum tersedia; rilis dapat memakai prosedur manual jika lingkup tersebut disetujui serta didokumentasikan. Bukan fitur yang harus ditambahkan otomatis.

## Cara menutup checklist

Tandai item selesai hanya setelah ada bukti, atau keputusan eksplisit untuk mengeluarkannya dari cakupan. Catat tanggal, commit dan hasil; item yang tidak berlaku harus disertai alasannya. Tidak menjalankan akun Discord atau mengubah instalasi global sebagai bagian dari checklist tanpa lingkup yang sesuai.

Status fitur: [PROJECT_STATUS.md](PROJECT_STATUS.md). Panduan yang tersedia: [README.md](README.md).
