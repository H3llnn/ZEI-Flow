# Checklist rilis ZeiFlow

Diperbarui 10 Desember 2026. **Status: kandidat Windows v0.1.0-rc.1 disiapkan untuk ditinjau, bukan rilis penuh.** Cakupan dipilih pengguna: Python/Git manual; Termux dan runtime akun belum terverifikasi. Hash dan hasil CI source kandidat persis dicatat pada manifest arsip lokal. Belum ada tag atau GitHub Release.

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

- [x] Pengguna memilih kandidat Windows untuk setup-only/dashboard/SQLite/backup; runtime akun dan layanan pihak ketiga belum terverifikasi dan tidak diklaim siap produksi.
- [x] Android/Termux nyata ditunda pengguna dan tidak dinyatakan didukung kandidat; bukan pengujian yang lulus.
- [x] Python/Git menjadi prasyarat manual. Panduan kandidat tidak memakai auto-install atau --quick; kode installer lama masih tersedia dengan batas yang dijelaskan.
- [x] Nomor kandidat dipilih pengguna: v0.1.0-rc.1. Hash source persis akan dicatat pada laporan artefak; belum membuat tag.

## Hasil dan batas pengujian kandidat

Temuan versi rich/aiohttp yang sebelumnya meleset sudah diperbaiki dan diuji ulang dari venv kosong. Bukti bootstrap ini memakai CLI asli `--setup-only`; alur installer produksi dan auto-install Python/Git tetap dibedakan. Exit0 saja tidak cukup: periksa pin, import dan tes.

| Pekerjaan | Hasil/cakupan | Bukti |
| --- | --- | --- |
| Batch+bootstrap dengan dependency kosong | Lulus setup-only pada Python3.10.11; pin/import/57tes sesuai, update dan backup menjaga data sintetis | Laporan lokal combined-installer-check, hash setup, initial packages, logs |
| Auto-install Python/Git | Tidak berlaku untuk dukungan kandidat: dipilih prasyarat manual, bukan hasil uji lulus | WINDOWS_SETUP.md dan pilihan cakupan pengguna |
| Jalur pengguna | CLI setup-only dan dashboard dari panduan diuji; batch diuji dengan target/repo lokal dan flagsetup-only. Quick launch/bot tidak termasuk dukungan terverifikasi | Perbedaan harness, hash source, login/dashboard fixture |
| Termux nyata | Ditunda pengguna, belum terverifikasi dan tidak didukung kandidat Windows ini | Catatan batas pada README/release notes; belum ada laporan perangkat |
| CI source kandidat persis | Wajib sukses sebelum penyerahan arsip; hasil direkam pada manifest artefak agar cocok dengan hash source | Hash commit, tautan CI, SHA256 arsip pada manifest lokal |

## Pengemasan dan dokumentasi kandidat

- [x] Versi UI produk, demo dan log diselaraskan ke0.1.0-rc.1; perubahan/cakupan/keterbatasan dicatat pada RELEASE_NOTES.md.
- [x] WINDOWS_SETUP.md memuat prasyarat manual, checkout/venv diD, setup-only, dashboard loopback, config/data, exitcode, update dan pemulihan. Perintah dashboard diuji pada checkout hasil installer dengan auth sintetis dan akun kosong.
- [x] Backup dan restore CLI diuji lagi pada database sintetis terpisah (nilai777 kembali); rollback source/dependency didokumentasikan terpisah dari restoreSQLite. Backup tidak mencakup konfigurasi/token.
- [x] Audit source kandidat memeriksa daftar file terlarang, pola token/privatekey, lisensi dan checksumvendor. Arsip dibuat hanya dari gitarchive, diperiksa integritas/daftarfile dan diberi SHA256. Cakupan scan bukan jaminan mendeteksi setiap rahasia.
- [x] LICENSE/atribusi upstream dan lisensi Tabler dipertahankan; dokumentasi menyatakan proyek fork.
- [x] README, PROJECT_STATUS, WINDOWS_SETUP dan RELEASE_NOTES membedakan hasil fixture dari runtime akun/Android/auto-install yang belum terverifikasi. Hasil CI persis source arsip dilampirkan pada manifest lokal sebelum kandidat diserahkan.
- [ ] Dapatkan persetujuan pengguna atas kandidat dan catatan rilis sebelum membuat tag atau menerbitkan GitHub Release. Repository tetap private kecuali pengguna mengubah keputusan.

Uji gabungan terbaru: venv awal hanya pip/setuptools, batch clone lalu setup asli --setup-only memasang dependency; 9pin cocok,13import/pipcheck/57tes lulus. Pemanggilan ulang melakukan backup dan mempertahankan auth/accounts kosong. Salinan batch tetap hanya mengganti target/repo dan --quick ke--setup-only; tidak menjalankan akun/bot. Auto-install Python/Git dan Termux dikeluarkan dari dukungan kandidat berdasarkan pilihan pengguna, bukan ditandai lulus.

## Ditunda dan bukan syarat rilis saat ini

- Tabler dan perombakan visual, termasuk desain Profiles baru: ditunda oleh pengguna.
- Backup/restore melalui dashboard dan pemeriksaan kesehatan lokal: usulan tambahan, belum disetujui.
- Feed update otomatis dan retensi backup: belum tersedia; rilis dapat memakai prosedur manual jika lingkup tersebut disetujui serta didokumentasikan. Bukan fitur yang harus ditambahkan otomatis.

## Cara menutup checklist

Tandai item selesai hanya setelah ada bukti, atau keputusan eksplisit untuk mengeluarkannya dari cakupan. Catat tanggal, commit dan hasil; item yang tidak berlaku harus disertai alasannya. Tidak menjalankan akun Discord atau mengubah instalasi global sebagai bagian dari checklist tanpa lingkup yang sesuai.

Status fitur: [PROJECT_STATUS.md](PROJECT_STATUS.md). Panduan yang tersedia: [README.md](README.md).
