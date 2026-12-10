# Melengkapi konfigurasi Termux

Jika Configuration hanya menampilkan Core/Monitor Bot Id dan dua pengaturan
Gambling, installer lama telah membuat settings.json minimal.

Hentikan server dashboard dengan Ctrl+C di sesi Termux yang menjalankannya.
Jangan jalankan akun selama perubahan konfigurasi.

```bash
cd ~/ZEI-Flow
mkdir -p backups
umask 077
backup_dir=$(mktemp -d backups/config-before-settings-XXXXXXXX)
cp -R config "$backup_dir/"
git pull --ff-only
python settings_config.py
```

Jalankan setiap baris secara berurutan; berhenti jika salah satu gagal.
Backup berisi kredensial: simpan lokal, jangan unggah atau bagikan.
Perintah repair hanya memproses `config/settings.json` dan template
`config/settings.example.json`. Akun, proxy, auth dan konfigurasi per akun tidak
ditulis. Key yang sudah ada, termasuk false, daftar dan nilai custom,
dipertahankan; hanya key yang hilang ditambahkan secara rekursif.
Default fitur yang ditambahkan mengikuti template, jadi periksa Configuration
sebelum mengaktifkan akun.

Jika settings berubah, lokasi backup settings sebelumnya dicetak. Pengulangan
repair tidak menulis file atau membuat backup baru bila sudah lengkap.
JSON rusak atau root selain object menyebabkan exit 1 tanpa menimpa settings.

Buka kembali dashboard:

```bash
python -m flask --app dashboard.app run --host 127.0.0.1 --port 8000
```

Refresh browser dan periksa Configuration serta Accounts. Ini tidak menjalankan
akun Discord. Bila perlu rollback, hentikan dashboard dan salin file backup
settings yang dicetak repair ke `config/settings.json`; file akun tidak perlu
dipulihkan karena repair tidak mengubahnya.
