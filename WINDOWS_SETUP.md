# Panduan kandidat Windows v0.1.0-rc.1

Kandidat ini memprioritaskan setup tanpa akun, dashboard lokal, statistik SQLite dan backup/pemulihan. Runtime akun Discord/OwO dan Termux belum terverifikasi. Tabler belum diterapkan. Repository tetap private; belum ada tag atau GitHub Release.

## Prasyarat manual

Pasang Git dan Python64-bit sendiri sebelum mulai. Dependency aplikasi telah diuji pada Windows dengan Python3.10.11 dan3.13.17. Pastikan `python --version` dan `git --version` berhasil pada PowerShell. Pengujian ini tidak membuktikan setiap versi Python3.10+ kompatibel.

Jalur kandidat yang didokumentasikan adalah setup manual `--setup-only`. Installer `.bat` masih menyediakan auto-install/`--quick`; jangan menggunakannya sebagai jalur kandidat tanpa akun. Mode tersebut bukan cakupan dukungan kandidat ini.

## Instalasi dari folder baru di D

Gunakan target yang belum ada. Untuk repository private, Git memerlukan akses GitHub yang sudah diotorisasi. Ganti nama folder jika target berikut sudah dipakai; jangan menimpa instalasi lama.

```powershell
git clone https://github.com/H3llnn/ZEI-Flow.git D:\ZeiFlow-RC
if ($LASTEXITCODE -ne 0) { throw 'Clone gagal' }
Set-Location D:\ZeiFlow-RC
New-Item -ItemType Directory -Force work\temp | Out-Null
$env:TEMP = (Resolve-Path work\temp).Path
$env:TMP = $env:TEMP
$env:TMPDIR = $env:TEMP
$env:PIP_CACHE_DIR = Join-Path (Get-Location).Path 'work\pip-cache'
python -m venv .venv
if ($LASTEXITCODE -ne 0) { throw 'Pembuatan venv gagal' }
.\.venv\Scripts\python.exe zeiflow_setup.py --setup-only
if ($LASTEXITCODE -ne 0) { throw 'Setup gagal; periksa data\setup.log' }
.\.venv\Scripts\python.exe -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Dependency tidak konsisten' }
git rev-parse HEAD
```

Setup memasang dependency secara otomatis dari requirements dan tambahan setup. Masukkan username serta password baru minimal12karakter dengan konfirmasi. Token Discord tidak diperlukan; `config/accounts.json` tetap berisi daftar akun kosong. Versi yang dipin diperiksa sebelum bootstrap dianggap sukses. Paket tanpa pin/dependency transitif dapat berubah di masa depan.

Exit0 berarti setup berhasil; exitnonzero berarti berhenti dan periksa log. Jangan lanjut berdasarkan teks “selesai” saja. Setelah perubahan dependency, mulai ulang proses aplikasi.

## Dashboard lokal tanpa bot

```powershell
.\.venv\Scripts\python.exe -m flask --app dashboard.app run --host 127.0.0.1 --port 8000
```

Buka http://127.0.0.1:8000 dan login dengan kredensial setup. Jangan menambahkan akun/token untuk pemeriksaan kandidat. Overview/History memakai SQLite lokal; pada instalasi baru statistik nol adalah kondisi normal. Tampilan menyimpan preferensi di browser, bukan config akun. Demo `demo/index.html` dapat dibuka langsung dan tetap berisi data sintetis.

Ctrl+C menghentikan server. Jangan menggunakan `--debug` atau mengubah binding ke LAN dalam prosedur ini. Koneksi CDN/font dashboard memerlukan internet; Tabler lokal belum menggantikannya.

## Lokasi data

- `config/auth.json`: hash password dan secret sesi. `config/accounts.json`, `proxies.json`, `settings.json`, `settings_*.json`: konfigurasi lokal.
- `data/zeiflow_history.db`: riwayat baru. Jika hanya `data/neura_history.db` tersedia, database legacy tetap digunakan. Jika keduanya tersedia, hentikan proses dan tinjau keduanya; jangan menghapus data untuk melewati pemeriksaan.
- `backups/`: backup SQLite. `data/setup.log`: log setup. `work/`: file kerja lokal. Lokasi tersebut tidak termasuk arsip source kandidat.

## Update manual

Hentikan aplikasi. Simpan hash source sebelumnya dan salinan konfigurasi secara lokal. Backup SQLite tidak mencakup konfigurasi/token. Gunakan folder backup konfigurasi baru agar tidak menimpa salinan sebelumnya.

```powershell
git rev-parse HEAD | Set-Content work\update-from.txt
.\.venv\Scripts\python.exe history_backup.py before-update
if ($LASTEXITCODE -ne 0) { throw 'Backup gagal; update dibatalkan' }
git pull --ff-only
if ($LASTEXITCODE -ne 0) { throw 'Update gagal; jangan paksa merge/reset' }
.\.venv\Scripts\python.exe zeiflow_setup.py --setup-only
if ($LASTEXITCODE -ne 0) { throw 'Setup versi baru gagal' }
```

Jika menggunakan arsip source, ekstrak ke folder D baru dan pertahankan instalasi lama; jangan menganggap arsip sebagai installer. Cadangkan data sebelum menyalin konfigurasi/riwayat ke instalasi baru dan hindari dua nama database sekaligus.

## Pemulihan

Hentikan seluruh proses yang memakai database. Pilih file backup yang benar; perintah berikut memakai placeholder yang wajib diganti:

```powershell
.\.venv\Scripts\python.exe history_backup.py restore backups\NAMA-BACKUP.sqlite3 data\zeiflow_history.db --confirm-stopped
if ($LASTEXITCODE -ne 0) { throw 'Restore gagal; periksa output dan safety backup' }
```

Tool memvalidasi backup dan mencadangkan tujuan yang valid sebelum penggantian. Untuk instalasi legacy, gunakan path database legacy yang benar. Restore ke file baru diperlukan jika tujuan rusak dan tidak dapat dicadangkan. Flag `--confirm-stopped` bukan deteksi proses otomatis.

Rollback source berbeda dari restore database: gunakan commit yang dicatat sebelum update, pada checkout terpisah agar instalasi sekarang tetap tersedia. Buat venv baru untuk requirements versi lama; mengganti commit saja tidak memulihkan dependency. Pulihkan konfigurasi dari cadangan lokal bila diperlukan. Jangan memakai `git reset --hard` untuk mengatasi perubahan/data yang belum ditinjau.

## Bukti dan keterbatasan

Tes otomatis dan uji fixture tidak menjamin nol bug. Periksa [PROJECT_STATUS.md](PROJECT_STATUS.md), [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md), serta [RELEASE_NOTES.md](RELEASE_NOTES.md). Uji perangkat nyata ditunda oleh pengguna; Android/Termux tidak dinyatakan didukung oleh kandidat ini.


## Panduan dan shortcut terbaru

Buka `setup_zeiflow.cmd` dari folder checkout untuk setup terpandu dan pembuatan
shortcut Desktop tanpa reset akun/config. Panduan menggunakan `.venv` bila ada;
Python/Git tetap prasyarat manual. Lihat [GUIDED_SETUP.md](GUIDED_SETUP.md).
