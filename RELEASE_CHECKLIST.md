# Checklist rilis ZeiFlow

Diperbarui 13 Desember 2026. Belum ada tag atau GitHub Release. Nomor kandidat yang disetujui tetap v0.1.0-rc.1, dengan Python/Git manual pada Windows. Arsip dan manifest kandidat lama adalah bukti historis; belum dikemas ulang untuk seluruh perubahan Tabler terbaru. Repository kini public sesuai keputusan pengguna.

## Bukti tersedia

- [x] CI source `d8230077ef22a80103d54cd2f0201acc69cac617` sukses pada Python 3.10/3.13: [run 49090105012](https://github.com/H3llnn/ZEI-Flow/actions/runs/49090105012).
- [x] Tes lokal terbaru: 133 tes Python pada Python 3.13; tes Node form dan History lulus. Batas masing-masing pemeriksaan dicatat pada PHASE1.
- [x] Uji sintetis pelestarian akun/config, backup/restore, autentikasi, History, Security, proxy, update dan shutdown tersedia.
- [x] Uji bootstrap/dependency Windows terisolasi sebelumnya tersedia; bukan bukti auto-install Python/Git atau runtime akun.
- [x] Lisensi GPL/atribusi upstream dan lisensi Tabler dipertahankan.

## Sebelum menyerahkan kandidat terbaru

- [ ] Tetapkan SHA source kandidat dan periksa CI tepat untuk SHA tersebut.
- [ ] Verifikasi alur launcher/setup terbaru pada checkout Windows bersih dengan Python/Git manual, tanpa akun Discord.
- [ ] Tinjau perangkat HP/laptop untuk fitur baru; bila tetap ditunda, nyatakan secara eksplisit sebagai belum terverifikasi dalam catatan kandidat.
- [ ] Perbarui RELEASE_NOTES dan panduan instalasi untuk source kandidat; bedakan dukungan Windows, laporan pengguna Termux, dan fitur yang belum dibuktikan.
- [ ] Uji backup/pemulihan kandidat pada data sintetis serta prosedur pemulihan jika update/setup gagal; jangan memakai data pengguna.
- [ ] Audit file yang akan dipaketkan: tidak ada config pribadi, token, auth, database, backup, log atau folder kerja; pertahankan lisensi vendor/upstream.
- [ ] Buat arsip dari source terlacak, periksa isi dan integritas, lalu catat SHA256 arsip, SHA source, hasil tes dan tautan CI pada manifest baru.
- [ ] Dapatkan persetujuan pengguna terhadap kandidat/catatan rilis sebelum membuat tag atau menerbitkan GitHub Release.

## Batas cakupan

Auto-install Python/Git belum diverifikasi dan bukan prasyarat dukungan kandidat. Agent tidak menguji akun Discord nyata atau layanan captcha/proxy nyata. Pengguna melaporkan runtime versi sebelumnya di Termux berhasil; pengujian fitur terbaru pada perangkat ditunda, bukan dinyatakan lulus.

Backup GUI/update GUI dan Tabler sudah diimplementasikan; tidak lagi dicatat sebagai usulan tertunda. Akses LAN, shortcut terpandu dan laporan masalah sudah diimplementasikan; verifikasi perangkat dan pekerjaan produk lain tetap mengikuti [PROJECT_STATUS.md](PROJECT_STATUS.md), bukan ditambahkan otomatis demi rilis.

Tandai selesai hanya dengan bukti untuk source yang sesuai atau keputusan eksplisit mengeluarkan item dari cakupan. Rincian verifikasi historis: [PHASE1.md](PHASE1.md). Panduan umum: [README.md](README.md).
