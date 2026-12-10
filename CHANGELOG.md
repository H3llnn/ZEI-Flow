# Changelog

## Branding awal â€” 2026-12-09

- Identitas tampilan ZeiFlow, by Zeisss.
- Logo, favicon, banner GitHub dan tema utama gelapâ€“lavender.
- Tautan komunitas upstream di sidebar diganti kredit Zeisss; tautan baru belum diberikan.
- README upstream disimpan terpisah; lisensi dan copyright asal dipertahankan.
- Nama modul, entry point, installer, dan komponen internal masih upstream.

- Overview berlabel Demo, grafik SVG, profil dan log contoh.
- Navigasi preview desktop/mobile dan gaya sidebar diperbarui.
- Konfigurasi lokal dan file kerja dikecualikan dari Git; ditambahkan contoh konfigurasi tanpa kredensial.

## Autentikasi lokal

- Binding dashboard khusus loopback.
- Setup meminta password baru dan menyimpan hash; plaintext lama memerlukan setup ulang.
- Session secret acak tanpa fallback tetap; login menolak konfigurasi tidak valid.
- Perbaikan penghitung percobaan login dan validasi JSON login.

## Perlindungan file installer

- Windows menolak folder tujuan non-Git yang sudah ada, tanpa menghapus isinya.
- Windows dan shell memperbarui repository dengan `git pull --ff-only`.

## Kompatibilitas riwayat

- Gunakan database SQLite lama jika belum ada database ZeiFlow.
- Hentikan startup bila database lama dan baru sama-sama ada; tidak menggabungkan atau menghapus file.

- Path riwayat diikat ke folder proyek, termasuk history.json lama; tes memakai folder peluncuran berbeda.

## Backup riwayat lokal

- CLI backup/restore SQLite dengan snapshot konsisten, validasi schema/integritas, dan backup pengaman sebelum restore.
- Restore meminta --confirm-stopped. Folder backups dikecualikan dari Git.

- Installer membuat backup riwayat sebelum git pull; update berhenti bila backup gagal atau database berkonflik. Tanpa database, backup dilewati.
