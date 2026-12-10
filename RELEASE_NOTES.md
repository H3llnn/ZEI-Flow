# ZeiFlow v0.1.0-rc.1 — kandidat, belum diterbitkan

Cakupan yang disetujui: Windows dengan Python/Git dipasang manual. Prioritas kandidat adalah setup-only, dashboard lokal, statistik SQLite dan backup/pemulihan. Tidak ada tag/GitHub Release yang dibuat oleh dokumen ini.

## Perubahan

- Branding ZeiFlow by Zeisss dan dashboard gelap–lavender; proyek tetap fork dengan atribusi/lisensi upstream dipertahankan.
- Login lokal dengan hash password/secret acak dan pembatasan percobaan; auth plaintext legacy ditolak.
- Overview/History SQLite, filter tanggal cash, kondisi kosong/gagal/expired, preferensi tampilan lokal di browser.
- Kompatibilitas riwayat legacy, backup/restore CLI dan backup sebelum update installer.
- Setup meneruskan kegagalan sebagai exitnonzero dan menegakkan pin requirements, termasuk rich14.2.0/aiohttp3.12.15.
- DNS/TLS normal serta notifikasi Termux tanpa interpretasi shell. Perbaikan Termux baru diverifikasi melalui tes, bukan perangkat nyata.

## Keterbatasan kandidat

- Runtime akun Discord/OwO, layanan captcha dan operasi akun nyata belum diuji. Tidak ada klaim fitur tersebut siap produksi.
- Android/Termux nyata ditunda; auto-install Python/Git tidak termasuk jalur kandidat. Gunakan [panduan Windows](WINDOWS_SETUP.md).
- Tabler sudah tersedia sebagai aset lokal, tetapi penerapan desain ditunda.
- Statistik Overview adalah snapshot; skema sesi belum memiliki identitas profil. Backup otomatis tidak mencakup konfigurasi/token dan tidak menghapus backup lama.
- Tidak ada feed update otomatis, lockfile penuh seluruh dependency transitif, atau jaminan instalasi offline. Dashboard aktif masih menggunakan CDN/font eksternal.
- Otomatisasi akun pengguna dapat melanggar aturan Discord/OwO. Rahasia dan data pengguna tidak disertakan dalam arsip source.

## Verifikasi

Baseline d10daac: CI Python3.10/3.13 sukses. Uji gabungan batch+bootstrap asli dari venv kosong Python3.10.11 pada kandidat: 57tes,9pin,13import/pipcheck lulus; update menjaga auth/accounts kosong, backup/restoreSQLite memulihkan nilai sintetis777. Dashboard dari perintah panduan berhasil login dan menampilkan versi kandidat tanpa errorconsole. Tidak memakai akun Discord. Salinan batch mengganti target/repo dan --quick menjadi --setup-only; auto-install tidak diuji.

Arsip source lokal dibuat dari gitarchive, diaudit nama file dan pola token/privatekey, diperiksa integritasZIP serta checksum vendor/lisensi. Gunakan hash commit, hasil CI dan SHA256 pada manifest artefak lokal untuk mengidentifikasi source persis; nomor versi saja tidak cukup. Hasil scan bukan jaminan mendeteksi semua kemungkinan rahasia.
