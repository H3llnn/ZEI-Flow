# Tahap pertama: launcher dan workspace Tabler

11 Desember 2026. Implementasi lokal dengan transport akun sintetis untuk
pengujian. Dashboard menggunakan Tabler 1.8.2 lokal dengan branding ZeiFlow;
tidak memerlukan CDN atau npm pada runtime.

Status terkini dan batas verifikasi: [PROJECT_STATUS.md](PROJECT_STATUS.md).
Jumlah tes pada bagian-bagian berikut merekam tahap implementasi masing-masing,
bukan jumlah tes source terkini.

## Yang tersedia

- Satu launcher membuka dashboard tanpa otomatis menjalankan akun.
  Pemanggilan ulang menggunakan instance yang sama; port milik proses lain
  tidak diambil alih. Launcher bekerja dari direktori pemanggilan mana pun.
- Beranda seluruh akun tersimpan, termasuk akun belum terhubung/nonaktif.
  Filter, pencarian, pemilihan akun dan kontrol massal tidak bergantung pada
  filter tampilan. Status berasal dari lifecycle backend, bukan data demo.
- Mulai memeriksa konfigurasi dan akses channel sebelum mengaktifkan
  aktivitas. Jeda mempertahankan koneksi; Lanjutkan memakai koneksi itu;
  Berhenti menutup koneksi dan tugas akun tetapi dashboard tetap hidup.
- Tambah/edit akun, link channel atau ID, proxy opsional dan token password
  input. Token lama tidak dikembalikan oleh API workspace. Kolom edit kosong
  mempertahankan token. Akun baru tetap berhenti setelah disimpan.
- Detail fitur per akun: form lengkap dikelompokkan per fitur. Boolean memakai
  sakelar, angka memakai input numerik, teks memakai input, dan daftar memakai
  tambah/hapus item. Kredensial disamarkan; editor JSON dihapus. Simpan
  eksplisit, penanda perubahan, dialog Simpan/Buang/Tetap. Penyimpanan saat
  akun terhubung ditolak; setelah disimpan, Mulai menerapkan perubahan.
- Ringkasan akun/channel/fitur sebelum mulai, dengan penanda penggunaan
  cash/inventori. Default akun baru menonaktifkan fitur penggunaan inventori,
  pembelian, gambling dan fitur tambahan; Hunt/Battle/Daily tetap dasar.
  Default akun lama tidak diubah.
- Mulai Semua melewati akun nonaktif dan perlu perhatian. Jeda keamanan
  tidak dilepas dengan Mulai Semua atau edit konfigurasi. Setelah melakukan
  penanganan manual di Discord, pengguna dapat mengonfirmasinya di Detail;
  konfirmasi hanya membuat akun dijeda/berhenti, tidak menjalankan akun dan
  tidak menyelesaikan captcha.
- Navigasi bawah HP, sidebar laptop, label lokasi mesin dan kondisi
  hubungan browser putus. Menutup browser/logout tidak menutup mesin.
- Preferensi tampilan lama menggunakan key localStorage yang sama;
  kontrol teks/kepadatan tersedia di Pengaturan.
- Riwayat dan grafik aktivitas/cash/komposisi menyatu di Tabler, dengan filter
  tanggal/sesi, pencarian dan daftar berpaginasi dari database SQLite lama.
  Halaman legacy tetap di `/legacy` agar fasilitas lama tidak dihapus.

## Pelestarian dan rollback

- Membaca daftar akun/settings atau membuka launcher tidak memigrasikan
  maupun menulis ulang `accounts.json`, `settings.json`, auth atau proxy.
- ID akun legacy diturunkan secara stabil dalam memori; `workspace_id`
  baru ditambahkan pada baris tersebut hanya saat pengguna menyimpan edit.
  Metadata root dan kolom akun yang tidak dikenal tetap dipertahankan.
- Konfigurasi `settings_<Discord UID>.json` tetap dibaca. Pengaturan global
  menjadi fallback; perubahan workspace disimpan per akun, tidak disebarkan
  ke semua akun. Mengganti token mempertahankan pengaturan akun sebelumnya.
- Setiap penulisan konfigurasi yang mengganti file membuat backup byte asli
  di `backups/config-writes`, lalu mengganti file secara atomik. Kegagalan
  backup/validasi menghentikan penulisan. File JSON rusak tidak dibuat ulang.
- Bila rollback diperlukan, hentikan semua akun dan launcher. Pulihkan file
  yang bersangkutan dari backup sebelum mencoba versi sebelumnya. Jangan
  menghapus seluruh folder config dan jangan membagikan backup kredensial.
- Kontrol API memerlukan login dan token CSRF sesi. Konfigurasi memakai
  revision check untuk menolak penimpaan dari editor yang kedaluwarsa.

## Update instalasi Termux yang sudah ada

Hentikan proses lama dengan Ctrl+C. Jalankan **satu baris per langkah**;
berhenti jika muncul error. Jangan menjalankan `git reset --hard`.

```bash
cd ~/ZEI-Flow
git pull --ff-only
python zeiflow_launcher.py --install
zeiflow
```

Launcher tidak memasang ulang dependency atau meminta token baru. Jika
login belum dibuat, jalankan setup-only terlebih dahulu seperti panduan
instalasi. Semua akun menunggu tombol Mulai pada dashboard. Jangan
menjalankan `python -m flask` bersamaan pada port yang sama.

Untuk hari berikutnya cukup:

```bash
zeiflow
```

Untuk instalasi baru, shell installer sekarang memakai setup-only lalu
memasang launcher. `--quick` lama tetap tersedia sebagai jalur CLI legacy;
bukan jalur workspace yang dianjurkan. Menjalankan `python zeiflow.py`
langsung diarahkan ke launcher baru.

## Windows

Gunakan environment aplikasi yang sudah disiapkan sesuai WINDOWS_SETUP.md.
Buka `zeiflow.cmd` di folder proyek, atau jalankan:

```powershell
python zeiflow_launcher.py
```

`zeiflow.cmd` mengutamakan `.venv\Scripts\python.exe` bila tersedia. Jika
environment memiliki nama lain, aktifkan environment itu dahulu.
Shortcut Desktop kini tersedia melalui panduan GUIDED_SETUP.md. Layanan Windows belum ditambahkan.

## Bukti pengujian dan batasnya

- Full unittest lokal: 88 tes pada Python 3.10/3.13, tanpa akun Discord nyata.
  Mencakup pelestarian file/kolom/token, konfigurasi per akun, backup,
  revision conflict, CSRF, lifecycle, pencegahan start ganda, security hold,
  penutupan tugas dan kepemilikan lock/command launcher.
- Browser dengan server Flask asli di checkout terisolasi, login sintetis
  dan FakeBot: start/pause/resume/stop, ringkasan, simpan fitur, tambah akun,
  dirty dialog, data tetap ada setelah restart, dan fallback koneksi putus.
- Tabler lokal termuat, tidak ada resource eksternal pada workspace.
  Desktop 1440 px serta emulasi HP 390/320 px tanpa overflow horizontal.
  Preferensi teks besar/kartu ringkas tetap tersimpan sesudah reload.
- Launcher nyata di checkout sementara: health/login/snapshot bekerja,
  seluruh akun tetap berhenti dan pemanggilan kedua memakai server sama.
- Konstruksi/close adapter ZeiFlowBot asli diuji dengan config sintetis dan
  pemblokiran koneksi eksternal; mulai dalam keadaan paused. Ini bukan
  pengujian login/koneksi Discord sesungguhnya.

**Masih perlu uji perangkat:** launcher shell dan lifecycle versi baru pada
Termux Android nyata, koneksi akun Discord, penutupan/restart proses pada
perangkat, serta ketahanan layar terkunci. Uji browser HP di atas adalah
emulasi, bukan hasil perangkat Android.

## Tetap tahap berikutnya

Akses Wi-Fi, shortcut terpandu dan laporan masalah sudah ditambahkan;
pengujian perangkat terbaru masih terbuka. Backup/pemulihan/update GUI, History, Security, proxy dan
pengaturan sesi login telah ditambahkan; rinciannya ada pada bagian berikutnya.
Teks backlog pada tab terkait tidak menyatakan fitur tersebut sudah aktif.

## Kelola akun: hapus dan salin fitur

Detail akun menyediakan Hapus akun dengan konfirmasi nama persis. Koneksi
aktif dihentikan sebelum baris akun dihapus secara atomik, disertai backup.
Riwayat dan berkas pengaturan lama dipertahankan untuk pemulihan; ini bukan
penghapusan seluruh jejak kredensial dari backup.

Salin fitur memilih akun sumber, menyalin pilihan commands, typing/jeda,
reaction, boss, level, utilitas dan gambling ke draft akun tujuan. Pengguna
meninjau lalu menekan Simpan fitur. Keamanan/kredensial layanan, prefix,
token akun, channel, proxy dan status tidak disalin. Salinan independen.

## Backup & Pemulihan workspace

Halaman Backup & Update kini menyediakan Buat Backup, daftar tanggal/ukuran/
isi, serta Pulihkan dengan konfirmasi. Semua akun harus berhenti (bukan hanya
jeda). Backup mencakup accounts.json, proxies.json, settings.json, konfigurasi
per akun dan snapshot SQLite riwayat jika ada. Login/auth tetap tidak diganti.
Backup mengandung kredensial; file tetap lokal di backups/workspace dan tidak
tersedia untuk unduhan tanpa sengaja melalui API.

Checksum dan struktur setiap file diperiksa sebelum pemulihan. ID backup
bukan path bebas. Sistem membuat backup before-restore, lalu memulihkan file
yang tercantum. Berkas lain tidak dihapus. Kegagalan penulisan mencoba rollback;
bila rollback gagal, pesan menyebut ID backup pengaman untuk pemulihan manual.
Putus listrik/proses crash saat pemulihan belum menyediakan transaksi atomik
lintas semua file; backup pengaman tetap diperlukan. Akun tidak otomatis
berjalan setelah pemulihan. Update aplikasi dari web dijelaskan pada bagian berikutnya.

Verifikasi: 97 tes Python lokal lulus, termasuk round-trip SQLite/config,
pelestarian auth, penolakan checksum rusak/path traversal/DB korup, rollback
fault injection, penolakan akun aktif, CSRF dan konfirmasi pemulihan. Form dan
salin fitur JavaScript tetap lulus. UI pada perangkat Termux masih perlu diuji.

## Update aplikasi dari dashboard

Backup & Update menyediakan Periksa pembaruan, ringkasan maksimal 15 commit,
dan Pasang pembaruan. Pemeriksaan mengambil origin/main; pemasangan hanya
memakai target commit yang sudah ditinjau. Origin harus persis repository
ZeiFlow HTTPS dan branch main; source lokal berubah atau file untracked
membatalkan operasi tanpa reset/hapus. Tidak ada URL/perintah bebas dari web.

Semua akun wajib berhenti sebelum pemasangan. Mesin membuat backup workspace
berlabel before-update, melakukan merge --ff-only, lalu menjalankan setup-only
melalui interpreter yang sama. Output Git/setup tidak dikembalikan ke browser.
Mutasi akun/config diblokir selama pemeriksaan/update. Setelah berhasil,
launcher menutup server/runtime lalu mengeksekusi ulang dirinya; browser
mencoba tersambung kembali. Akun tetap berhenti dan login tetap tersedia.

Hasil disimpan di data/workspace-update.json, bukan hanya status browser.
Update terputus dilaporkan sebagai error pada startup berikutnya; status
sukses setelah restart memerlukan HEAD sama dengan commit tujuan. Kegagalan
setup setelah merge tidak otomatis mereset source atau dependency: pesan
error mempertahankan ID backup dan versi sebelumnya untuk pemulihan manual.
Backup workspace mencadangkan data, bukan seluruh environment Python/source.
Restart otomatis yang gagal mungkin memerlukan membuka launcher kembali.

Verifikasi mencakup tes update dengan mock transport/perintah, CSRF,
pembatasan mutasi, error setup dan backup; Git nyata juga diuji memakai dua
repository sementara lokal di D, setup subprocess sintetis dan backup nyata.
Source berubah ke commit tujuan, akun byte-identik, dan restart callback
dipanggil tanpa autostart. Restart proses os.execv dan tampilan progres pada
Termux nyata belum diuji; jangan dianggap sebagai bukti perangkat.

## History dan grafik Tabler

Menu Riwayat baru membaca /api/history/analytics yang sama dengan versi lama.
Tidak ada migrasi, reset, delete atau penggantian database. Pemilihan database
legacy tetap mengikuti aturan lama; dua database yang konflik tidak digabung.

Tersedia tanggal awal/akhir inklusif, pilihan sesi, pencarian tanggal/nomor/
status, reset filter, ringkasan seluruh waktu dan ringkasan hasil filter.
Grafik aktivitas memuat Hunt/Battle/captcha untuk maksimal 30 sesi terbaru;
komposisi merangkum semua sesi yang cocok. Perintah lain dihitung dari
commands dikurangi Hunt dan Battle; captcha disajikan terpisah.

Grafik cash menampilkan maksimal 500 catatan terakhir pada rentang tanggal.
Sumbu X adalah urutan pencatatan (bukan durasi antarcatatan), dan label serta
catatan menjelaskan hal ini. Cash tidak mengikuti pilihan sesi/pencarian
karena tabel lama tidak mempunyai session ID. Semua sesi dan catatan cash
tersedia pada daftar berpaginasi 30 baris; pembatasan grafik tidak menghapus
data. Waktu sesi ditampilkan mengikuti wall time yang dikodekan endpoint,
tanpa pergeseran zona waktu browser. Data lama tidak memiliki identitas akun
per sesi sehingga filter per akun tidak dibuat seolah-olah tersedia.

Grafik memakai SVG lokal dengan label/tooltip dan tabel nilai yang dapat
dibaca; tidak menambah CDN/dependency. Loading/error/empty state menyembunyikan
hasil lama, dan respons request lama tidak menimpa filter baru.

Verifikasi: 106 tes Python lulus pada environment 3.13; 7 tes kompatibilitas
riwayat juga lulus pada 3.10. Tes SQLite sintetis membandingkan dump seluruh
baris legacy sebelum/sesudah analytics berulang, tanpa membuat database baru.
Tes Node mencakup filter/query, agregasi, grafik, escaping, controller DOM
sintetis, pagination, isolasi cash/sesi, empty/error dan respons berbalapan.
Alat browser timeout saat menyambung; inspeksi visual perangkat belum lulus
atau diklaim. Fixture preview di work/history-tabler-check memakai data contoh.

## Pemantauan Security di Tabler

Pengaturan kini memuat panel Pemantauan Security untuk seluruh akun,
Refresh dan pembaruan otomatis setiap 5 detik hanya saat halaman Pengaturan
terbuka. Panel menampilkan status runtime, pemantauan aktif/nonaktif, statistik
warning/ban/captcha tersimpan dan maksimal 10 kejadian keamanan dari log proses.
Tautan lama /legacy#security diganti panel lokal ini.

Endpoint GET /api/workspace/security membutuhkan login dan mengembalikan
field monitoring yang dibatasi. Tidak memanggil provider, webhook, solver,
verifikasi captcha atau mengirim pesan Discord. Token, konfigurasi layanan,
URL challenge dan isi pesan mentah tidak dikirim oleh endpoint ini. Nama
kejadian bersifat kategori, bukan salinan pesan. Belum ada statistik ditulis
Belum tersedia, bukan nol/aman. Setelah koneksi dihentikan, statistik terakhir
pada proses yang sama tetap dapat ditampilkan. Log bukan riwayat keamanan
persisten lintas restart. Nol tidak menjamin akun bebas risiko.

Pembacaan tidak menyimpan ulang settings.json, settings per akun, proxy atau
auth. Tombol Buka Detail akun memakai alur pengaturan/manual acknowledgement
yang sudah ada; monitor tidak otomatis melepas jeda atau mengubah keamanan.
Kegagalan request menghapus snapshot panel dan menandai status belum diketahui.

Verifikasi: 108 tes Python lokal lulus pada environment 3.13, ditambah syntax
workspace.js dan regresi Node History/form/salin fitur. Tes Security memeriksa
login wajib, data belum tersedia, perbedaan akun, statistik setelah Stop,
penghilangan kredensial dan pembandingan byte seluruh JSON konfigurasi sebelum/
sesudah pembacaan. Tampilan langsung serta notifikasi Termux versi ini masih
perlu diuji pada perangkat; tidak diklaim lulus dari tes sintetis.

## Pengelolaan proxy di Tabler

Pengaturan memuat daftar proxy, penugasan akun, tambah/edit, uji koneksi dan
hapus. Akun memilih proxy melalui Detail → Ubah akun → Pengaturan lanjutan.
Penugasan lama tetap dipakai; daftar akun pengguna proxy dibaca dari accounts,
bukan hanya field assigned_to legacy yang bisa kedaluwarsa.

Password tidak dikembalikan oleh API workspace. Edit kosong mempertahankannya;
Hapus password tersimpan harus dipilih eksplisit. Perubahan membuat backup
atomik, mempertahankan metadata root/kolom tambahan, serta menolak revision
lama. Edit proxy milik akun terhubung ditolak. Proxy yang masih ditugaskan
tidak bisa dihapus; akun harus dipindah terlebih dahulu agar tidak otomatis
beralih ke direct. Tidak ada auto-assign atau penghapusan massal baru.

Form mendukung hostname/IPv4 dan HTTP/HTTPS/SOCKS4/SOCKS5. Uji koneksi melakukan
GET gateway publik Discord melalui proxy tanpa token akun, timeout terbatas.
Hanya HTTP 200 dianggap berhasil; respons 407/gagal tidak dianggap sehat.
Kredensial SOCKS di-encode pada URL konektor. Hasil uji tidak menjamin stabilitas,
keamanan proxy, bebas ban atau keberhasilan seluruh operasi akun. Proxy nyata
dan perangkat HP belum diuji oleh agent pada tugas ini.

Verifikasi: 119 tes Python lokal lulus pada 3.13, termasuk password kosong,
hapus password eksplisit, backup/pelestarian metadata, penugasan, active guard,
CSRF/login, konflik hasil test, encoding SOCKS dan penolakan HTTP407. Sembilan
tes proxy juga lulus di 3.10. Transport koneksi dimock; tidak memakai layanan
proxy atau kredensial pengguna. Regresi Node History/form/copy dan syntax JS
lulus. Tampilan fisik di HP masih perlu diperiksa.

## Matikan ZeiFlow dari dashboard

Pengaturan menyediakan Matikan ZeiFlow dengan konfirmasi. Berbeda dari
Berhenti Semua, tindakan ini menutup aplikasi/server setelah seluruh akun
berhenti dan statistik serta sesi riwayat berhasil disimpan. API membutuhkan
login, CSRF dan konfirmasi MATIKAN; hanya tersedia melalui launcher.

Shutdown menolak start/resume baru, menjeda pengiriman, membatalkan/menunggu
tugas akun dan menutup koneksi. Kegagalan close atau penyimpanan membuat
server tetap terbuka dengan status error dan pilihan mencoba lagi. Statistik
ditulis ke tempfile lalu diganti atomik; kegagalan tidak menimpa statistik lama.
Koneksi SQLite end_session ditutup juga ketika commit gagal. Akun/config tidak
dihapus atau ditulis ulang oleh tombol ini.

Browser menunggu hasil penyimpanan dan konfirmasi bahwa server tidak lagi
terjangkau sebelum menampilkan ZeiFlow sudah dimatikan. Putus jaringan tanpa
hasil penyimpanan tidak dianggap sukses. Buka kembali melalui launcher;
akun tetap menunggu Mulai. Shutdown tidak berjalan bersamaan dengan update.

Verifikasi: 127 tes Python lokal lulus (3.13), lima tes shutdown/save atomik
juga lulus di 3.10; syntax dan regresi Node tetap lulus. Pengujian launcher
nyata pada checkout sementara D melalui HTTP loopback dengan login/database
sintetis: exit0, stats tersimpan, end_time sesi terisi, jumlah riwayat dan byte
konfigurasi tetap sama. Tidak ada akun Discord dijalankan. Uji penutupan
koneksi akun memakai FakeBot. Tampilan layar akhir dan lifecycle akun nyata
di Termux masih perlu diuji pengguna.

## Pengaturan login dashboard

Halaman login menyediakan Ingat perangkat ini (30 hari). Tanpa pilihan ini,
cookie bersifat sesi browser dan masa akses dibatasi 8 jam. Batas dihitung
sejak login, bukan diperpanjang tanpa batas oleh aktivitas. Browser tertentu
dapat memulihkan cookie sesi setelah dibuka kembali; gunakan Logout jika
perangkat dipakai bersama. Password tidak disimpan di localStorage.

Pengaturan → Login dashboard menyediakan Ganti password dan Keluar semua
perangkat. Keduanya membutuhkan password saat ini, CSRF dan konfirmasi;
percobaan password salah memakai pembatasan login yang sama. Password baru
minimal 12 karakter dan harus sama dengan konfirmasi. Seluruh sesi, termasuk
browser yang melakukan perubahan, dicabut. Akun Discord tidak dihentikan.

Pencabutan memakai versi sesi yang diperiksa terhadap auth.json pada setiap
request terproteksi. Berkas auth legacy tidak dimigrasikan saat dibaca/login;
versi lama diturunkan di memori. Sesi browser versi sebelum perubahan ini
memerlukan login sekali lagi. Username, secret signing dan kolom auth tambahan
dipertahankan saat perubahan; password di-hash dengan salt baru. Berkas auth
sebelumnya dicadangkan secara lokal di backups/auth sebelum atomic replace.
Backup ini sensitif dan tidak dimasukkan dalam backup workspace yang dipulihkan
melalui web. Tidak ada akun/config/proxy/history yang ditulis oleh fitur login.

Verifikasi: 133 tes Python lulus (3.13) dan enam tes sesi juga lulus di 3.10.
Dua klien Flask membuktikan logout-all/password change mencabut semua sesi;
remember/tanpa remember menghasilkan cookie berbeda; sesi kedaluwarsa/legacy,
CSRF salah/password salah/konfirmasi invalid ditolak; metadata dan file lain
serta auth lama saat penulisan gagal tetap dipertahankan. Syntax JavaScript
serta regresi History/form/copy lulus. Tampilan fisik dan pengujian browser
HP/laptop pengguna belum dilakukan pada fitur ini.


## Laporan masalah lokal

Pengaturan menyediakan Buat/perbarui pratinjau dan Salin laporan yang ditampilkan.
Endpoint GET /api/workspace/report memerlukan login dan memakai Cache-Control:
no-store. Tidak ada pengiriman otomatis, penulisan config, atau penyimpanan laporan.

Laporan hanya menyertakan waktu UTC, kelompok platform, versi Python/dependency,
SHA Git tervalidasi bila tersedia, keterbacaan empat JSON config, jumlah akun,
agregat status runtime dan keberadaan database (bukan pemeriksaan integritas).
Nama/ID akun, channel, hostname, alamat proxy, URL, konfigurasi dan log mentah
tidak disertakan. Kredensial diberi penanda [DISAMARKAN]; bukan ekspor config
mentah yang sekadar diberi regex. Error runtime menjadi status tidak tersedia.

Pratinjau readonly menggunakan nilai teks, bukan HTML. Clipboard baru ditulis
setelah pengguna menekan Salin; kegagalan clipboard memilih teks untuk salin
manual. Kegagalan pembuatan laporan menghapus pratinjau lama dan menonaktifkan
Salin. Gejala dan langkah reproduksi ditambahkan pengguna saat membagikan laporan.
Tes Python menggunakan kredensial sintetis dan membandingkan byte config;
tes Node memeriksa urutan pratinjau/salin, kegagalan request dan fallback clipboard.
Tampilan dan clipboard pada HP/laptop nyata masih perlu diverifikasi.


## Setup dan shortcut terpandu

Lihat [GUIDED_SETUP.md](GUIDED_SETUP.md). Entry point baru
`python zeiflow_onboarding.py`, `setup_zeiflow.cmd`, atau launcher `--setup`
menawarkan setup-only, shortcut dan membuka dashboard secara terpisah.
Config yang sudah ada dicadangkan sebelum setup; key/nilai lama tetap mengikuti
aturan pelestarian engine setup. Akun tidak otomatis dijalankan.

Termux memasang perintah zeiflow dan skrip ~/.shortcuts/ZeiFlow untuk
Termux:Widget, tanpa memasang widget/boot service otomatis. Windows membuat
ZeiFlow.lnk melalui WScript.Shell, dengan interpreter aktif dan path terpisah
dari kode PowerShell. File shortcut asing tidak ditimpa. Installer lama
meneruskan --finish-setup setelah setup-only sukses agar dependency tidak
setup dua kali. Dashboard Pengaturan memuat petunjuk kedua platform.

Tes memakai config sintetis, shortcut Windows COM asli di folder sementara D,
dan wrapper Termux di folder sintetis. Widget/perangkat, klik shortcut Desktop
pengguna dan instalasi dependency penuh versi ini masih perlu diverifikasi;
bukan klaim pengujian akun Discord atau akses LAN.

Verifikasi lokal akhir: 145 tes Python3.13 (144 lulus, satu POSIX dilewati),
delapan tes terpandu Python3.10 lulus sebelum penambahan tes POSIX; tes Node
laporan/form/History, tautan dokumentasi dan bash -n installer lulus.


## Akses Wi-Fi opt-in

Pengaturan menyediakan izin perangkat lain, IPv4 HP dan Simpan/restart.
Instalasi baru tetap loopback, login wajib, semua akun harus berhenti sebelum
perubahan. Lihat [WIFI_ACCESS.md](WIFI_ACCESS.md) untuk batas HTTP, filter peer/Host,
CSRF, pemulihan --local dan backup file network terpisah. Auth/akun/config fitur
lama tidak direset. Network tidak dipulihkan oleh backup workspace.

Uji proses nyata di checkout sementara D berhasil loopback → LAN → loopback,
login tetap berlaku, akun menunggu Mulai dan config fixture byte-identik.
Perbaikan quoting execv Windows dibuktikan pada path dengan spasi. Uji ini
memakai TCP loopback, bukan perangkat Android atau akses laptop ke HP nyata.

Bukti akhir jaringan: suite Python3.13 152 tes (151 lulus, satu POSIX
dilewati di Windows), tujuh tes jaringan Python3.10, tes Node jaringan/laporan/
form/History dan syntax JS lulus. Pengujian UI perangkat belum dilakukan.


## Notifikasi masalah dan Detail akun

Lihat [NOTIFICATIONS.md](NOTIFICATIONS.md). Registry memori milik runtime dibagi
ke bot akun untuk dedup sistem/bunyi/webhook. Varian pesan verifikasi tidak
menghasilkan alert berulang, ban dapat eskalasi, pemulihan/ack manual membuka
kesempatan notifikasi kejadian baru. Tidak mengubah deteksi/solver atau config.

Workspace snapshot menyediakan notifikasi allowlist. Panel atas memakai teks DOM,
tombol Detail dan toast ringkasan baru; offline tidak menyatakan masalah pulih.
Hash #akun/acc_... tervalidasi dan dipertahankan melalui login. Termux memakai ID
stabil, --alert-once dan action URL lokal aman; native Windows mencantumkan URL
teks dan panel dashboard menyediakan tombol Detail.

Suite Python3.13 sebelum tes webhook tambahan: 160 tes (159 lulus, satu POSIX
skip). Empat belas tes notifikasi fokus lulus pada Python3.10, termasuk webhook
mock tambahan. Tes Node notifikasi, jaringan, laporan, form dan History lulus.
Inspeksi visual/ketukan Termux dan notifikasi Windows nyata belum dilakukan.


## 14 Desember 2026 — salin fitur massal

Beranda menyediakan pemilihan sumber/tujuan, preview jumlah perubahan per fitur,
persetujuan dan konfirmasi terpisah. Endpoint POST /api/workspace/features/copy
memerlukan login/CSRF. Server membentuk salinan dari konfigurasi tersimpan,
memverifikasi fingerprint source/global/targets/accounts dan mengabaikan payload
config dari klien. Tujuan aktif diblokir sebelum batch ditulis.

Hanya leaf fitur template yang dikenali disalin; channel (termasuk giveaway),
kredensial dan security dilindungi rekursif. File target independen mencegah
perubahan akun lain yang berbagi UID legacy. Override nonfitur dan pewarisan
security global tetap dipertahankan, tanpa reset status runtime/security hold.
Backup batch, atomic per-file write dan rollback I/O tersedia; crash lintas-file
masih memerlukan pemeriksaan backup. Lihat [FEATURE_COPY.md](FEATURE_COPY.md).

Verifikasi akhir: suite Python3.13 173 tes (172 lulus, satu POSIX dilewati),
11 tes salin fitur fokus Python3.10 dan seluruh tes Node relevan lulus.
Pengujian visual/perangkat belum dilakukan.


## 14 Desember 2026 — verifikasi reconnect/retry

Probe SDK pinned discord.py-self 2.1.0a5097+g20ae80b3 memakai WebSocket sintetis
membuktikan empat percobaan dengan jeda injeksi 1/2/4, pembatalan saat backoff,
dan batas atas algoritma backoff aktual 1024 detik. Socket jaringan dilarang.
Tidak menambah kebijakan jumlah retry: SDK tetap unlimited; spesifikasi belum
menetapkan jumlah/jeda sehingga pembatasan dan Coba lagi masih terbuka.

Reproduksi source-event menemukan RESUMED tanpa handler, pause connecting
salah security hold, baseline ter-reset saat readiness ulang, pesan tertunda
mengirim sesudah disconnect, serta Stop gagal mereset error nonkeamanan.
Perbaikan menjaga pause/hold/baseline, menolak hasil resume yang usang dan
mencegah duplikasi koneksi jika penutupan sebelumnya gagal.

Suite Python3.13: 184 tes (183 lulus, satu POSIX skip). Lima tes reconnect event
dan 45 tes workspace lulus pada Python3.10. Semua tes Node relevan lulus.
Tidak menjalankan akun Discord; Android layar terkunci/jaringan nyata belum
diuji. Rincian build, bukti dan batas: [RECONNECT.md](RECONNECT.md).
