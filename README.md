# ZeiFlow

![ZeiFlow by Zeisss](dashboard/static/assets/zeiflow/zeiflow-github-banner-v1.png)

Identitas visual dan perubahan fork oleh **Zeisss**.

Workspace tahap pertama memakai **Tabler lokal**: Beranda semua akun,
pengaturan fitur per akun dan kontrol Mulai/Jeda/Lanjutkan/Berhenti lewat web.
Mulai melalui `python zeiflow_launcher.py`; panduan update tanpa menghapus
akun ada di [PHASE1.md](PHASE1.md). [Spesifikasi UX](PRODUCT_SPEC.md) membedakan
fitur tahap pertama dari backlog. Pengujian versi baru di Termux nyata masih
perlu dilakukan; bukti sintetis tidak dianggap bukti runtime Discord.

ZeiFlow merupakan fork dari NeuraSelf-UwU oleh Routo, dengan branding gelap–lavender, autentikasi dashboard lokal, Overview dan History dari SQLite, serta tool backup/pemulihan riwayat. Proyek masih dalam pengembangan (`0.1.0-rc.1`), bukan penulisan ulang independen.

## Asal source dan lisensi

Source awal: ZIP `neura-self-main.zip` yang diberikan pengguna; upstream yang tercantum pada source: https://github.com/routo-loop/neura-self.

File `LICENSE` dan pemberitahuan copyright upstream dipertahankan. Header upstream menyatakan GPL versi 3 atau versi berikutnya. Dokumentasi asli tersedia di [UPSTREAM_README.md](UPSTREAM_README.md).

## Status saat ini

Dashboard Tabler menyediakan Beranda semua akun, form fitur per akun, History/grafik,
Security, proxy, backup/pemulihan, update, shutdown dan pengaturan sesi login.
Pada Pengaturan, Laporan masalah menampilkan pratinjau diagnosis tanpa kredensial
sebelum disalin; tidak mengirim laporan otomatis.
Repository [H3llnn/ZEI-Flow](https://github.com/H3llnn/ZEI-Flow) kini public.

Source `d823007` lulus [CI Python 3.10/3.13](https://github.com/H3llnn/ZEI-Flow/actions/runs/49090105012).
Suite Python dan pemeriksaan Node menggunakan fixture sintetis; rincian hasil tiap tahap ada di PHASE1.md.
Tes menggunakan data/transport sintetis; CI tidak menjalankan akun Discord atau browser.
Pengguna melaporkan versi sebelumnya berjalan di Termux dan History bertambah;
pengujian seluruh fitur terbaru pada perangkat masih ditunda.

Status dan pekerjaan tersisa: [PROJECT_STATUS.md](PROJECT_STATUS.md).
Panduan workspace/update: [PHASE1.md](PHASE1.md).
[Checklist rilis](RELEASE_CHECKLIST.md) membedakan kandidat Windows lama dari source terbaru.
Belum ada tag atau GitHub Release; kandidat tetap memakai Python/Git manual.

Otomatisasi akun pengguna dapat melanggar aturan Discord dan OwO serta berisiko menyebabkan akun dibatasi. Jangan commit token, API key, data akun pribadi, atau log sensitif.

## Palet

Dashboard aktif memakai [Tabler 1.8.2 lokal](dashboard/static/vendor/tabler/README.md), tanpa CDN pada workspace.

Background `#0C0B12`, panel `#19151F`, border `#352A43`, teks `#F7F4FF`, teks sekunder `#B4AEBE`, aksen `#C995FF`, gradasi `#D0A1FF` ke `#A56BEF`.

## Setup dan shortcut terpandu

Termux: jalankan `python zeiflow_onboarding.py` dari folder proyek.
Windows: buka `setup_zeiflow.cmd`. Panduan menawarkan backup/setup, shortcut,
lalu membuka dashboard; tidak mereset akun/config atau menjalankan akun otomatis.
Penggunaan harian lewat widget ZeiFlow (Termux:Widget) atau shortcut Desktop Windows.
Petunjuk dan batas perangkat: [GUIDED_SETUP.md](GUIDED_SETUP.md).

## Akses dari laptop lewat Wi-Fi

Default tetap lokal. Dari dashboard HP, hentikan semua akun lalu buka
**Pengaturan → Akses dari laptop lewat Wi-Fi**, isi IPv4 HP dan simpan/restart.
Login tetap wajib; akun/config lama tidak direset. HTTP hanya untuk Wi-Fi
tepercaya, bukan port forwarding internet. Petunjuk aktivasi, mematikan dan
pemulihan `--local`: [WIFI_ACCESS.md](WIFI_ACCESS.md).

## Notifikasi masalah akun

Panel **Notifikasi** menampilkan masalah aktif dan tombol Detail akun. Masalah
berulang dibatasi per akun/jenis/kanal; ketukan notifikasi Termux membuka Detail
setelah login, tanpa menjalankan akun. Windows native tetap memakai backend lama.
Pengaturan lama dipertahankan; batas perangkat dan pengujian: [NOTIFICATIONS.md](NOTIFICATIONS.md).

## Salin fitur massal

Beranda menyediakan **Salin fitur ke beberapa akun**: pilih sumber dan tujuan,
buat pratinjau, centang persetujuan lalu konfirmasi. Tujuan harus berhenti;
token, channel, proxy dan keamanan tetap milik tiap akun. Tidak ada auto-start.
Cakupan fitur, backup dan batas pemulihan: [FEATURE_COPY.md](FEATURE_COPY.md).

## Reconnect dan batas retry

Koneksi sementara dipulihkan oleh SDK; kesiapan, pause dan baseline statistik
kini diuji dengan transport sintetis. SDK masih belum memiliki batas jumlah
reconnect; kebijakan batas retry pada spesifikasi belum ditetapkan. Bukti dan
prosedur Stop → Mulai: [RECONNECT.md](RECONNECT.md).

## Konfigurasi lokal

File `config/accounts.json`, `config/proxies.json`, `config/auth.json`, `config/settings.json`, dan `config/settings_*.json` merupakan konfigurasi lokal dan dikecualikan dari Git. Konfigurasi referensi lain tetap disertakan. Contoh tanpa kredensial tersedia sebagai `*.example.json`. Jangan menggunakan file contoh auth sebagai konfigurasi login siap pakai: username, password, dan secret masih kosong.

Folder `work/`, `outputs/`, catatan kerja `PROJECT_CONTEXT.md`, file `.env`, dan log tidak termasuk source yang dipublikasikan. Preview lokal masih berada di `work/branding-preview/`.

## Sebelum rilis

- Verifikasi setup Windows penuh dan auto-install Python/Git; instalasi dependency terisolasi Python 3.13.17 dan 3.10.11 sudah lulus.
- Verifikasi instalasi serta notifikasi Termux pada perangkat nyata.
- Tinjau konfigurasi lokal dan buat kredensial pengguna baru. Setup login sudah diuji pada konfigurasi sementara dengan prompt/terminal asli; auth legacy plaintext harus diganti melalui setup.
- Tetapkan prosedur rilis; jangan menganggap tes dashboard terisolasi sebagai bukti runtime bot berjalan.

## Bukti historis installer

Bootstrap kini memeriksa pin `==` dari requirements sebelum melewati paket yang sudah tersedia, memasang ulang versi yang salah, dan memvalidasi pin setelah pemasangan. Instalasi awal rich juga memakai pin14.2.0. Paket tanpa pin tetap mengikuti ketentuan upstream; ini bukan lockfile seluruh dependency transitif. Setelah mengubah dependency, mulai ulang aplikasi agar modul yang telah dimuat memakai instalasi baru.

Uji ulang setup-only asli dari venv kosong Windows Python3.10.11: exit0, seluruh9pin cocok (termasuk rich14.2.0 dan aiohttp3.12.15), pip check, 13 import dan 57 tes lulus. Setup ulang tidak memasang paket lagi, auth tetap identik, dan accounts kosong. Kegagalan pip atau pin akhir yang tetap salah diuji melalui tes regresi dan menghasilkan kegagalan bootstrap. Tidak menjalankan token atau bot.

Uji installer dengan checkout sementara dan setup asli `--setup-only` sudah lulus untuk clone serta update dengan backup. Salinan batch uji mengubah target/repo dan flag `--quick` menjadi `--setup-only` agar tidak menjalankan akun/bot. Propagasi kegagalan sudah diperbaiki: setup awal gagal, quick setup gagal, atau quick setup tidak mendapatkan akun menghasilkan exit1; setup-only sukses tetap exit0. Fault injection pada batch asli membuktikan kegagalan engine diteruskan sampai batch tanpa pesan sukses, dengan auth tetap dan akun kosong. Auto-install Python/Git dan peluncuran bot pada alur `--quick` produksi belum diverifikasi.

Engine `run_full_setup()` telah diuji pada fixture Python3.10.11 dengan dependency yang sudah terpasang: setup normal, setup ulang tanpa perubahan auth, dan bootstrap paksa semuanya lulus. Pemeriksaan bootstrap memakai salinan requirements asli. Tidak menjalankan akun Discord; hasil ini belum membuktikan seluruh entry point installer atau auto-install Python/Git/dependency yang belum tersedia.

`install_zeiflow.bat` dan `install_zeiflow.sh` menunjuk `H3llnn/ZEI-Flow` dan memakai backup riwayat sebelum `git pull --ff-only`. Installer Windows mempertahankan folder non-Git yang sudah ada.

Pengujian Windows terisolasi memakai `cmd.exe`, Git lokal, Python, SQLite, dan setup stub: clone baru, update dengan backup, pembatalan saat database rusak, perlindungan folder non-Git, serta propagasi kegagalan setup semuanya lulus. Instalasi dependency diuji terpisah pada venv Python3.13.17 dan3.10.11; auto-install Python/Git dan setup aplikasi penuh belum dibuktikan. Installer shell diperiksa dengan `bash -n`; eksekusi Termux belum diuji. Dokumentasi upstream disimpan untuk riwayat.

## Nama entry point

Entry point lokal adalah `zeiflow.py`, setup `zeiflow_setup.py`, dan paket internal memakai nama ZeiFlow. Import/path hasil rename diperiksa secara statis; runtime bot dari entry point belum diverifikasi. Dashboard Flask sudah diuji terpisah dengan fixture lokal. Aset gambar historis yang tidak dipakai tidak ikut repository.

Pemeriksaan update upstream lama dinonaktifkan. Update workspace memakai repository ZeiFlow melalui dashboard, bukan feed rilis upstream. Identitas versi pengembangan: `0.1.0-rc.1`. Referensi NeuraSelf/Routo pada atribusi, lisensi, dan riwayat sengaja dipertahankan.

## Autentikasi dashboard lokal

Default instalasi baru terikat pada `127.0.0.1:8000`; akses Wi-Fi harus diaktifkan melalui Pengaturan. Setup pertama meminta username, password minimal 12 karakter, dan konfirmasi password. Password disimpan sebagai PBKDF2-SHA256 (600.000 iterasi) dengan salt acak; session secret 32 byte dibuat secara acak dan disimpan lokal bersama konfigurasi auth.

Konfigurasi lama dengan `password` plaintext ditolak oleh login. Jalankan setup untuk membuat kredensial baru; konfigurasi valid tidak ditimpa saat setup ulang. File `auth.example.json` yang kosong bukan kredensial siap pakai. Jangan membagikan `config/auth.json`.

Verifikasi setup login terisolasi pada Windows Python3.13.17: tujuh skenario lulus, mencakup kredensial baru, setup ulang tanpa perubahan, password pendek, konfirmasi tidak cocok, penggantian auth legacy, input EOF, dan terminal asli dengan password tidak terlihat pada output. Pengujian menggunakan konfigurasi sementara, tanpa token atau koneksi Discord; bukan verifikasi seluruh setup aplikasi.

Cookie memakai HttpOnly dan SameSite=Lax; Secure tidak diaktifkan karena dashboard lokal berjalan melalui HTTP. Ganti password dan keluarkan semua sesi tersedia pada Pengaturan. Rotasi secret signing dan HTTPS belum diimplementasikan. Akses LAN tersedia secara opt-in dari Pengaturan; lihat WIFI_ACCESS.md.

Koneksi HTTPS keluar dari dashboard memakai resolver DNS normal dan verifikasi sertifikat TLS aktif; override resolver/IP tetap lama serta `verify=False` sudah dilepas. Kegagalan verifikasi tidak dicoba ulang dengan TLS nonaktif. Tes menggunakan transport sintetis, bukan koneksi akun atau pemeriksaan sertifikat layanan nyata. Ini terpisah dari server dashboard lokal yang tetap memakai HTTP loopback.

Tes lokal dari folder proyek, dalam environment pengujian terpisah (tidak menjalankan bot):

```shell
python -m pip install -r tests/requirements.txt
python -m unittest discover -s tests -v
```

## Pemeriksaan otomatis

Notifikasi Termux (notification, vibrate, toast, TTS, media player) memakai daftar argumen `subprocess` dengan `shell=False`. Pesan diperlakukan sebagai data; toast/TTS juga memakai `--` sebelum teks agar pesan berawalan `-` tidak dianggap opsi. Kegagalan atau ketiadaan satu executable tidak menghentikan percobaan notifikasi berikutnya. Tes memeriksa argumen, teks bersintaks shell, pengaturan nonaktif, jalur desktop, dan path bunyi tanpa akun Discord atau perintah Termux nyata. Pengujian perangkat Android tetap diperlukan.

Workflow `Dashboard auth` menjalankan seluruh tes Python di `tests/` pada Python 3.10 dan 3.13, pemeriksaan sintaks installer shell/JavaScript, serta tes Node form dan History. Dependency pengujian terpisah di `tests/requirements.txt`; workflow tidak menjalankan bot atau uji browser. Hasil terbaru tersedia pada [Actions](https://github.com/H3llnn/ZEI-Flow/actions).

## Preferensi tampilan dashboard

Pada workspace, buka **Pengaturan** lalu bagian **Tampilan** untuk memilih teks **Standar/Besar** dan kartu **Lega/Ringkas**, lalu tekan **Simpan tampilan**. Kepadatan mengatur kartu Overview, kartu statistik, dan timeline History. **Reset ke default** menghapus hanya preferensi dashboard.

Preferensi disimpan pada localStorage dengan key `zeiflow.dashboard.appearance.v1`, berlaku untuk browser/origin yang sama dan digunakan bersama oleh pengguna browser tersebut. Preferensi demo memakai key terpisah. Pengaturan ini tidak dikirim ke backend atau disimpan ke konfigurasi akun. Jika storage ditolak, tampilan berlaku selama sesi; JSON rusak memakai default. Warna gelap–lavender tetap.

## Demo frontend tanpa backend

Buka `demo/index.html` langsung di browser setelah clone. Demo memuat Overview, Profiles dengan pencarian/filter, serta Settings tampilan lokal (ukuran teks dan kepadatan kartu). Preferensi tampilan disimpan di localStorage browser dan bisa di-reset; jika penyimpanan diblokir, perubahan hanya berlaku selama sesi. Seluruh profil dan statistik adalah data contoh; demo tidak menggunakan token, menyimpan kredensial, atau menghubungi backend.

Demo juga menyediakan History & Activity Log: cuplikan enam event sintetis bertanggal 9 Desember 2026, pencarian pesan, filter profil/jenis, dan reset filter. Ini bukan riwayat akun nyata atau seluruh event statistik Overview.

## Kompatibilitas riwayat lama

Jika hanya `data/neura_history.db` yang tersedia, ZeiFlow tetap memakai database tersebut untuk mempertahankan riwayat. Instalasi baru memakai `data/zeiflow_history.db`. File lama tidak dipindah atau dihapus otomatis.

Jika kedua database tersedia, startup dihentikan sebelum inisialisasi database. Cadangkan keduanya dan tentukan riwayat yang ingin dipakai sebelum melanjutkan. Tidak ada penggabungan otomatis; pemeriksaan ini tidak membuktikan file database sehat atau kompatibel dengan perubahan schema lain.

Path riwayat SQLite dan `history.json` lama kini dihitung dari folder proyek (`data/`), bukan current working directory. Menjalankan entry point dari folder lain tidak mengubah lokasi riwayat.

## Backup dan pemulihan riwayat lokal

Tool `history_backup.py` hanya memakai Python standard library dan tidak menjalankan bot. Tentukan file SQLite yang benar secara eksplisit; untuk instalasi lama gunakan `data/neura_history.db`.

Dari folder proyek, buat backup konsisten:

```shell
python history_backup.py backup data/zeiflow_history.db
```

Hasil disimpan sebagai file unik di `backups/`, disertai hasil validasi dan jumlah baris. Folder ini tidak ikut Git. `--output-dir` dapat menentukan lokasi backup lain. Backup menggunakan SQLite Backup API untuk menyertakan data WAL yang sudah committed; transaksi yang belum committed tidak disertakan.

Untuk restore, **hentikan seluruh proses ZeiFlow yang memakai database itu dahulu**. Restore mengganti isi database tujuan. Flag berikut merupakan pernyataan pengguna bahwa aplikasi sudah berhenti, bukan deteksi otomatis:

```shell
python history_backup.py restore backups/NAMA-BACKUP.sqlite3 data/zeiflow_history.db --confirm-stopped
```

Tool memvalidasi integritas dan kolom tabel backup, menyiapkan snapshot, serta membuat backup pengaman database tujuan yang sudah ada sebelum restore. Output menampilkan path backup pengaman. Jika terjadi kegagalan, simpan file backup pengaman untuk pemulihan; jangan langsung menjalankan ulang aplikasi tanpa memeriksa hasilnya.

Batasan: backup harus berupa SQLite riwayat yang kompatibel, bukan ekspor JSON. Database tujuan yang sudah ada juga harus dapat dibaca dan dibackup; tool menolak menimpa database rusak yang tidak bisa dicadangkan. Restore ke path baru dapat digunakan tanpa menimpa file yang rusak. Backup otomatis sebelum update melalui installer tersedia; retensi/penghapusan backup otomatis belum diterapkan.

### Backup sebelum update melalui installer

Pada instalasi yang sudah ada, `install_zeiflow.bat` dan `install_zeiflow.sh` menjalankan `python history_backup.py before-update` sebelum `git pull --ff-only`.

- Database yang tersedia dicadangkan ke `backups/` menggunakan nama unik.
- Tanpa database riwayat, langkah ini dilewati tanpa membuat database baru.
- Backup gagal, database rusak/tidak cocok, atau dua nama database berkonflik: update dibatalkan.
- Checkout lama yang belum memiliki helper atau belum mendukung `before-update` tidak akan diperbarui otomatis jika gate gagal. Lakukan backup manual dengan tool terbaru terlebih dahulu, lalu update source secara manual; jangan menghapus database untuk melewati pemeriksaan.
- Backup ini hanya melindungi riwayat SQLite, bukan token atau konfigurasi akun. File backup lama tidak dihapus otomatis.
- `git pull` yang dijalankan langsung di luar installer tidak melewati gate backup ini.

Tool backup manual sudah diperiksa dengan SQLite WAL aktif. Backup workspace melalui web berbeda: mencakup konfigurasi akun/proxy/settings dan SQLite, tanpa auth; lihat PHASE1.md. Update/restart terbaru pada perangkat masih perlu diverifikasi.

## History lokal

Halaman History pada dashboard login menampilkan timeline sesi dari SQLite melalui `/api/history/analytics`, dengan pencarian ID/tanggal/status, pilihan sesi, serta filter tanggal inklusif. Ringkasan statistik tetap mencakup seluruh waktu; grafik cash mengikuti tanggal awal/akhir yang dipilih, termasuk seluruh hari pada kedua batas. Tanpa filter tanggal, seluruh riwayat cash yang masih tersimpan ditampilkan. Cash memakai tanggal lokal pada timestamp pencatatan, tanpa konversi timezone; pilihan sesi tidak membatasi cash karena tabelnya tidak memiliki ID sesi. Nama profil tidak ditampilkan karena skema sesi belum menyimpannya. Status "Belum tercatat selesai" tidak menjamin sesi masih aktif.

`demo/index.html` tetap merupakan demo terpisah dengan data sintetis. Integrasi lokal menangani data kosong, gagal memuat, dan login kedaluwarsa tanpa menampilkan hasil lama sebagai data baru.

## Overview lokal legacy

Overview pada dashboard login menggunakan endpoint analytics SQLite yang sama dengan History. Kartu menampilkan total sesi, commands, hunts, dan battles seluruh waktu. Grafik menampilkan commands per sesi untuk maksimal 20 ID sesi terakhir; daftar menampilkan tiga sesi terbaru. Identitas profil dan uptime contoh sudah dilepas dari halaman ini karena tidak tersedia dalam statistik SQLite.

Data dimuat saat dashboard dibuka, saat kembali ke Overview, atau saat **Refresh Overview** ditekan; bukan pembaruan otomatis berkala. Database kosong menampilkan nol dan pesan kosong. Kegagalan memuat/login kedaluwarsa menghapus angka lama. Bila Chart.js tidak tersedia, statistik teks tetap dapat dibaca. Demo standalone tetap menggunakan data sintetis.
