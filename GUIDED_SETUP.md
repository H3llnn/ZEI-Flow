# Setup dan shortcut terpandu

Panduan ini tidak menjalankan akun Discord secara otomatis dan tidak mereset
akun atau konfigurasi yang sudah tersimpan. Python 3.10+ dan Git tetap prasyarat;
Windows tidak memasang Python/Git secara global melalui panduan ini.

## Termux

Di folder proyek yang sudah di-clone (contohnya `~/ZEI-Flow`), jalankan:

```sh
cd ~/ZEI-Flow
python zeiflow_onboarding.py
```

Panduan menanyakan tiga langkah, masing-masing boleh dilewati:

1. Jalankan setup-only untuk dependency, login pertama dan key config yang hilang.
   Sebelum setup, config yang sudah ada disalin ke folder unik
   `backups/guided-setup/config-.../config`. Backup sensitif; jangan dibagikan.
   Setup gagal membatalkan langkah berikutnya. Dashboard yang masih berjalan
   membuat langkah setup dilewati; matikan lewat web dahulu jika perlu repair.
2. Pasang perintah `zeiflow` pada `$PREFIX/bin` dan skrip
   `~/.shortcuts/ZeiFlow` untuk **Termux:Widget**. File milik aplikasi lain
   ditolak, bukan ditimpa. Pemasangan ulang shortcut ZeiFlow diperbolehkan.
3. Pilih membuka dashboard. Login yang valid tetap memakai password lama;
   akun tetap menunggu tombol Mulai.

Untuk ikon/widget layar utama, pasang **Termux:Widget dari sumber yang sama
dengan Termux** (misalnya keduanya F-Droid). Tambahkan widget Termux:Widget
melalui menu widget Android, lalu pilih **ZeiFlow**. Pilihan menu bisa berbeda
antar launcher Android. File shortcut tidak memasang aplikasi/widget otomatis.

Hari berikutnya cukup ketuk widget ZeiFlow atau jalankan `zeiflow`.
Jika mesin sudah berjalan, launcher membuka instance yang sama.
Shortcut Chrome ke `http://127.0.0.1:8000` hanya membuka halaman web;
shortcut itu tidak menyalakan server yang sudah dimatikan.

Panduan tidak menyalakan autostart saat boot, tidak mengubah pengaturan baterai,
dan tidak menjamin Android mempertahankan proses ketika layar dikunci.
Jika HP mati, jalankan kembali dari widget setelah HP menyala.

## Windows

Di folder proyek, klik dua kali **setup_zeiflow.cmd**. File ini memilih Python
di `.venv` bila tersedia, atau perintah `python` yang aktif. Alternatif terminal:

```powershell
python zeiflow_onboarding.py
```

Tiga langkahnya sama. Pada langkah shortcut, panduan menawarkan **ZeiFlow.lnk**
di Desktop Windows yang diketahui sistem (termasuk Desktop yang dialihkan).
Shortcut memakai interpreter yang menjalankan panduan, path launcher dan working
directory proyek. Shortcut asing dengan nama sama tidak ditimpa; buat shortcut
manual dengan nama lain atau pindahkan shortcut milikmu sendiri terlebih dahulu.

Penggunaan harian cukup klik shortcut Desktop; `zeiflow.cmd` tetap tersedia.
Biarkan jendela mesin terbuka, boleh diminimalkan. Untuk berhenti sepenuhnya,
pilih **Matikan ZeiFlow** melalui dashboard. Jika Python/folder proyek dipindah,
jalankan panduan lagi untuk memperbarui shortcut.

Shortcut laptop membuka instalasi Windows sendiri. Akses dashboard HP dari laptop
melalui Wi-Fi dapat diaktifkan dari Pengaturan pada mesin HP; default instalasi
baru tetap loopback. Lihat [WIFI_ACCESS.md](WIFI_ACCESS.md).

## Installer dan penggunaan ulang

Installer `.bat`/`.sh` yang sudah menyelesaikan setup-only meneruskan panduan
dengan `--finish-setup`: hanya menawarkan shortcut dan membuka dashboard,
tanpa mengulangi setup dependency. Flag ini tidak membuktikan dependency sehat;
untuk repair gunakan panduan biasa. `python zeiflow_launcher.py --setup` juga
membuka panduan lengkap. Perintah launcher `--install` lama tetap tersedia.

Menolak pilihan membuka dashboard mengakhiri panduan tanpa menjalankan mesin.
Ctrl+C/EOF membatalkan langkah berikutnya; shortcut/backup yang sudah dibuat
tetap ada. Tidak ada penghapusan otomatis backup atau konfigurasi. Pemulihan
manual memakai file backup yang sesuai, bukan menghapus seluruh folder config.

## Bukti dan batas pengujian

Tes membandingkan byte config sebelum/sesudah, backup unik, setup gagal,
setup dilewati saat dashboard aktif, shortcut berulang, path dengan spasi,
penolakan file asing dan peluncuran hanya dashboard. Shortcut Windows diuji
dengan WScript.Shell/PowerShell asli pada Desktop sementara di D, bukan Desktop
pengguna. Skrip Termux diuji pada folder sintetis; pemasangan Termux:Widget,
pengetukan widget dan seluruh alur perangkat masih perlu diuji di HP nyata.
