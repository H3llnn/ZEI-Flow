# ZeiFlow — spesifikasi pengalaman pengguna

Tanggal keputusan: 11 Desember 2026. Status: **disepakati untuk rancangan**,
bukan klaim seluruh perilaku sudah diimplementasikan.

Implementasi tahap pertama dan batas pengujiannya dicatat di [PHASE1.md](PHASE1.md).
Tabler lokal disetujui pengguna untuk implementasi setelah peninjauan mockup.

Dokumen ini merangkum brainstorming pengguna. Acuan fungsi yang sudah ada
tetap [FEATURE_STATUS.md](FEATURE_STATUS.md); bukti pengujian lama tetap
berlaku pada versi yang dicatat, bukan otomatis pada desain baru.

## 1. Tujuan dan prinsip

**Praktis digunakan**: sedikit langkah, tidak perlu memahami terminal,
jelas tindakan berikutnya. Bahasa Indonesia sebagai default. Nama fitur
Hunt, Battle dan Gems dipertahankan dengan penjelasan Indonesia.

Brand: **ZeiFlow by Zeisss**, tema gelap dan lavender yang sudah dipakai.
Status memakai teks dan ikon selain warna. GPL dan atribusi upstream tetap
dipertahankan. Kelengkapan fungsi upstream adalah acuan audit; keberadaan
source tidak membuktikan kesetaraan runtime.

Mockup [Beranda semua akun](demo/beranda-v2/index.html) merupakan prototipe
lokal dengan data sintetis, terpisah dari dashboard produksi. Semua aksi
di dalamnya hanya mengubah data contoh dalam memori.

## 2. Membuka dan menutup aplikasi

| ID | Keputusan |
| --- | --- |
| L01 | Termux: ketik `zeiflow`; mesin berjalan dan dashboard dibuka di browser. |
| L02 | Setelah dashboard terbuka, tambah akun, atur fitur, kontrol, log, backup dan update dilakukan dari dashboard. Termux dibiarkan di belakang. |
| L03 | Menjalankan launcher lagi hanya membuka dashboard aktif; tidak membuat proses atau koneksi akun duplikat. |
| L04 | Saat mesin baru dinyalakan, akun menunggu pengguna menekan Mulai. Setelah proses mati/HP restart, konfigurasi tetap ada tetapi akun tidak otomatis dijalankan. |
| L05 | Menutup browser atau logout tidak menghentikan mesin/akun. Membuka kembali menampilkan keadaan sebenarnya. |
| L06 | Berhenti akun/semua akun tidak mematikan dashboard. |
| L07 | Matikan ZeiFlow di Pengaturan memerlukan konfirmasi; menghentikan akun, menyimpan riwayat, mematikan server. Halaman menyampaikan bahwa aplikasi dimatikan. |
| L08 | Windows: shortcut Desktop membuka mesin dan dashboard; jika sudah hidup, hanya membuka dashboard yang sama. |
| L09 | HP: panduan tambah shortcut dashboard ke layar utama. Shortcut browser tidak boleh dianggap mampu menyalakan proses Termux yang sudah mati. |
| L10 | Instalasi pertama menggunakan satu perintah setelah Termux siap, menampilkan kemajuan dan petunjuk kegagalan. Pengulangan memeriksa/melanjutkan tanpa menghapus data pengguna. |

Ketahanan proses Android tidak dijamin hanya oleh dashboard. Setelah Android
menghentikan proses atau perangkat restart, mungkin perlu membuka Termux
dan menjalankan launcher kembali. Instalasi Windows dan Termux tetap perlu
verifikasi masing-masing.

## 3. Struktur menu dan perangkat

Empat menu utama:

1. **Beranda**: seluruh akun, ringkasan status, tambah akun dan kontrol.
2. **Riwayat**: aktivitas dan statistik.
3. **Backup & Update**: pencadangan, pemulihan dan pembaruan.
4. **Pengaturan**: tampilan, notifikasi, login dan pengaturan aplikasi.

Pengaturan fitur/proxy berada di **Detail akun**; nama akun selalu terlihat
di halaman pengaturannya. Konfigurasi tidak boleh tampak seolah global bila
sebenarnya berlaku pada satu akun.

| ID | Keputusan |
| --- | --- |
| D01 | HP: satu kolom kartu dan empat navigasi bawah dengan ikon serta label. |
| D02 | Laptop: beberapa kolom kartu dan navigasi kiri; fungsi tetap lengkap. |
| D03 | Mendukung mesin langsung di laptop dan browser laptop yang mengontrol mesin di HP. |
| D04 | Akses perangkat lain nonaktif secara default; pengguna mengaktifkannya di Pengaturan, lalu mendapat alamat untuk perangkat pada Wi-Fi yang sama. Login tetap wajib. |
| D05 | Tampilkan lokasi mesin dan nama perangkat: Berjalan di HP / Berjalan di laptop. Perubahan pada browser laptop yang terhubung HP berlaku di mesin HP. |
| D06 | Instalasi mandiri pada HP dan laptop memiliki data terpisah, tanpa sinkronisasi otomatis. |
| D07 | Status terbarui di browser HP/laptop yang terhubung ke mesin sama. |
| D08 | Jika konfigurasi diedit bersamaan, jangan menimpa diam-diam: tampilkan perubahan dari perangkat lain dan kesempatan memuat versi terbaru sebelum menyimpan kembali. |
| D09 | Koneksi browser terputus: tampilkan perangkat yang tidak terjangkau, waktu data terakhir, status belum diketahui, nonaktifkan kontrol dan coba tersambung kembali. Jangan menyimpulkan akun berhenti. |

## 4. Beranda semua akun

Urutan tampilan:

1. Identitas ZeiFlow, lokasi mesin, indikator hubungan browser ke mesin.
2. Judul Beranda dan tombol **Tambah Akun**.
3. Ringkasan klik untuk Semua, Berjalan, Dijeda, Berhenti, Perlu perhatian.
4. Kontrol massal dan pencarian nama akun.
5. Kartu semua akun; akun perlu perhatian didahulukan.

Tidak memenuhi Beranda dengan grafik atau konfigurasi detail.

Setiap kartu memuat nama, status teks/ikon, channel aktif, jumlah Hunt dan
Battle sesi, aktivitas terakhir, kontrol sesuai keadaan, serta **Detail**.
Sertakan durasi sesi bila tersedia. Statistik berlabel **Sesi ini**; angka
harian/keseluruhan tersedia di Detail. Data belum tersedia ditulis demikian,
bukan dianggap nol. Akun berhenti boleh memiliki angka 0 bila sesi memang
belum dimulai; antarmuka wajib menjelaskan cakupannya.

Pencarian nama langsung memfilter kartu, bisa digabung filter status.
Pilihan awal Semua akun. Bila tidak ada hasil, sediakan hapus filter.

### Kontrol dan status

| Keadaan | Tindakan dan makna |
| --- | --- |
| Berhenti | Mulai memeriksa kesiapan lalu menghubungkan akun. Dashboard tetap hidup. |
| Menghubungkan | Tindakan sedang diproses, tombol tidak dapat ditekan berulang. |
| Berjalan | Jeda menghentikan pengiriman perintah; koneksi akun dan pemantauan tetap aktif. |
| Dijeda | Lanjutkan mengaktifkan kembali aktivitas. Berhenti memutus koneksi. |
| Perlu perhatian | Alasan dan tindakan spesifik; tidak dilanjutkan oleh Mulai Semua. |
| Nonaktif | Tidak disertakan dalam Mulai Semua; jelaskan status nonaktif. Pengaktifan dilakukan dari Detail. |
| Hubungan dashboard terputus | Status aktual belum diketahui, tampilkan snapshot terakhir sebagai data lama dan nonaktifkan kontrol. |

- **Mulai Semua** hanya menjalankan akun diaktifkan yang siap; tidak
  melanjutkan jeda verifikasi/masalah atau akun nonaktif. Akun siap tidak
  tertahan oleh kegagalan akun lain.
- Jeda Semua dan Berhenti Semua tetap berlaku pada seluruh akun yang
  memenuhi syarat walau tampilan sedang difilter.
- Memilih checkbox kartu mengubah cakupan menjadi akun terpilih, ditulis
  jelas, misalnya **Jeda 3 akun terpilih**. Filter bukan pemilihan akun.
- Tombol memproses berlaku untuk Mulai, Simpan, Berhenti, Backup dan Update;
  hasil sukses baru ditampilkan setelah operasi selesai.
- Akun yang koneksinya terputus sementara mencoba kembali dengan jeda.
  Setelah beberapa kali gagal, berhenti mencoba dan berikan Coba lagi.
  Jeda/Berhenti manual tidak dibatalkan oleh reconnect otomatis.
- Jumlah percobaan dan durasi jeda belum ditetapkan; tidak boleh diasumsikan
  sebagai keputusan yang sudah disetujui.

### Masalah dan pemeriksaan kesiapan

Saat Mulai: periksa konfigurasi, koneksi akun dan akses channel.
Contoh tindakan: koneksi terputus → Hubungkan ulang; channel tidak dapat
diakses → Ubah channel; verifikasi manual → jeda sampai ditangani.
Kegagalan satu akun tidak menghentikan akun lain.

## 5. Akun dan pengaturan fitur

| ID | Keputusan |
| --- | --- |
| A01 | Form awal: nama akun, token disamarkan setelah disimpan, channel tujuan. Proxy berada di Pengaturan lanjutan. |
| A02 | Akun baru berstatus Belum dijalankan dan tidak otomatis terhubung setelah disimpan. |
| A03 | Channel menerima link Discord atau ID. Setelah akses diperiksa, tampilkan nama server/channel. Pemeriksaan tidak mengirim pesan. |
| A04 | Pilihan fitur berupa sakelar dengan penjelasan efeknya. Fitur memakai cash, menjual barang atau mengubah inventori nonaktif secara default. |
| A05 | Detail cooldown dan pilihan item di Pengaturan lanjutan. |
| A06 | Tombol Simpan eksplisit dengan penanda perubahan belum disimpan. Meninggalkan halaman menawarkan Simpan / Buang perubahan / Tetap di sini. |
| A07 | Setelah Simpan, jelaskan apakah langsung berlaku atau perlu restart akun; beri tombol restart bila perlu. Pemetaan setting yang memerlukan restart harus diverifikasi terhadap implementasi. |
| A08 | Akun tambahan bisa memakai pengaturan dasar atau menyalin fitur dari akun lain. Tidak menyalin token, channel, proxy atau status proses. Salinan independen setelah dibuat. |
| A09 | Terapkan ke akun lain: pilih tujuan dan periksa ringkasan sebelum konfirmasi. |
| A10 | Hapus akun di Detail, konfirmasi nama. Hentikan akun lalu hapus token/pengaturannya dari konfigurasi aktif. Riwayat tetap berlabel Akun dihapus; backup lama masih mengandung salinan sampai dihapus. |
| A11 | Beranda kosong berisi Tambahkan akun pertamamu dan tombol Tambah Akun. Panduan fitur → kesiapan → Mulai bisa ditutup dan dilanjutkan. |
| A12 | Mulai pertama kali menampilkan ringkasan akun, channel, fitur aktif dan penggunaan cash/inventori. Berikutnya cukup satu tekan, kecuali channel atau fitur berpengaruh pada cash/inventori berubah. |

Token tidak ditampilkan pada Beranda, laporan atau log. Mockup tidak
menerima kredensial asli. Penanganan rahasia dan pengamanan akses jaringan
perlu diverifikasi sebelum fitur akses perangkat lain diaktifkan.

## 6. Riwayat, notifikasi dan bantuan

- Riwayat menggabungkan akun dengan nama akun, waktu, aktivitas dan hasil.
  Filter akun, tanggal dan jenis aktivitas; error ditandai, log teknis di Detail.
- Notifikasi HP hanya untuk kebutuhan tindakan: putus koneksi, error dan
  verifikasi manual. Aktivitas rutin masuk riwayat. Notifikasi menyebut nama
  akun, masalah dan tautan Detail; duplikat masalah yang sama dibatasi.
- Error menjelaskan masalah dan langkah berikutnya. Salin laporan masalah
  memuat versi, perangkat dan log terkait; token/password/kredensial proxy
  disamarkan dan laporan dapat ditinjau sebelum dibagikan.
- Pengaturan keamanan dan penghentian untuk verifikasi manual tetap
  dipertahankan; antarmuka tidak boleh menjanjikan bebas ban.

## 7. Backup, update dan login

### Update

Update tersedia → lihat perubahan → Update → backup otomatis → hentikan
aktivitas akun → pasang pembaruan → tampilkan hasil. Akun tetap berhenti
setelahnya sampai Mulai. Jika gagal, tampilkan alasan/pilihan pemulihan.
Detail mekanisme mempertahankan halaman dashboard selama server restart
belum diimplementasikan; hasil harus diverifikasi sesudah tersambung kembali.

### Backup dan pemulihan

Daftar backup memuat waktu, ukuran dan jenis data. Buat Backup satu tombol.
Pulihkan memerlukan ringkasan data yang diganti dan backup keadaan saat ini
sebelum perubahan. Akun tetap berhenti setelah pemulihan. Backup kredensial
ditandai **Mengandung kredensial—simpan pribadi**. Backup riwayat CLI saat
ini tidak boleh diasumsikan sudah mencakup seluruh konfigurasi ini.

### Login

Pilihan Ingat perangkat ini pada perangkat pribadi; Ganti password dan
Keluar dari semua perangkat di Pengaturan. Logout hanya mengakhiri akses
browser, tidak menghentikan akun. Durasi sesi dan masa berlaku Ingat
perangkat belum ditetapkan.

## 8. Urutan implementasi yang disepakati

### Tahap 1: alur utama lengkap

`zeiflow` → dashboard → tambah akun → atur fitur → pemeriksaan →
Mulai / Jeda / Lanjutkan / Berhenti, dengan status akurat dan tampilan HP/laptop.

Selesai bila pengguna dapat:

- [ ] Membuka aplikasi lewat launcher tanpa proses ganda.
- [ ] Menambah akun dan mengatur fitur dari dashboard.
- [ ] Mengontrol proses dengan status sesuai kenyataan.
- [ ] Menutup/membuka browser tanpa mengganggu proses akun.
- [ ] Menggunakan alur yang sama di HP dan laptop tanpa kehilangan akun/settings.

### Tahap berikutnya

Keputusan di dokumen ini tetap menjadi backlog: akses antarperangkat,
konflik edit, login multi-perangkat, update/backup GUI, laporan, salin fitur,
shortcut/pemasang terpandu dan kelengkapan lainnya. Urutan rinci setelah
tahap 1 belum disepakati. Ini tidak memperluas kriteria selesai tahap 1.

## 9. Mockup Beranda dan batas tugas saat ini

Prototipe mencakup HP/laptop responsif, seluruh status kartu, label lokasi
mesin, filter/pencarian, kontrol massal/terpilih, status memproses, Detail,
form penambahan data contoh, keadaan kosong dan hubungan browser terputus.
Kondisi contoh dapat dipilih dari kontrol Pratinjau. Data reset saat reload.

Mockup tidak melakukan login, koneksi Discord, pengiriman perintah,
penyimpanan konfigurasi asli, update aplikasi atau akses jaringan. Menu
selain Beranda hanya menjelaskan tujuan; rancangan halamannya belum dibuat.
Hasil inspeksi visual dan skenario interaksi dicatat di
[MOCKUP_REVIEW.md](MOCKUP_REVIEW.md).
