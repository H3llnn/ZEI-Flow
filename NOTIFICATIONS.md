# Notifikasi masalah akun

Dashboard menampilkan **Notifikasi** pada bilah atas. Daftar hanya memuat masalah
yang masih memerlukan tindakan: pemeriksaan keamanan, pembatasan yang terdeteksi,
channel tidak dapat diakses, atau kegagalan koneksi. Tekan **Buka Detail akun**
untuk memeriksa akun terkait; tindakan ini tidak menjalankan atau melanjutkan akun.
Perubahan form yang belum disimpan harus diselesaikan dahulu sebelum berpindah akun.

## Pencegahan pengulangan

- Pesan captcha, warning dan kegagalan penanganan untuk akun yang sama digabung
  sebagai satu masalah verifikasi. Perubahan teks pesan tidak memicu notifikasi baru.
- Notifikasi sistem, getaran/toast/TTS, bunyi dan webhook dibatasi per akun,
  jenis masalah dan kanal pengiriman. Pembatasan/ban tetap dapat memicu notifikasi
  tersendiri sebagai eskalasi. Webhook tetap memakai tujuan/payload yang sudah
  dikonfigurasi; pengiriman duplikat saja yang dibatasi.
- Setelah kondisi runtime pulih atau pengguna mengonfirmasi penanganan manual,
  kejadian baru boleh memberi notifikasi lagi. Konfirmasi tidak melanjutkan aktivitas.
- Daftar dashboard mengikuti status aktual. Toast ringkasan hanya muncul untuk
  masalah baru, bukan setiap polling; koneksi dashboard terputus tidak dianggap
  sebagai bukti masalah akun telah pulih.
- Pembatasan disimpan di memori proses. Setelah aplikasi restart, pengingat bisa
  muncul kembali. Toast browser dibatasi selama halaman terbuka; memuat ulang
  halaman dapat menampilkan pengingat sekali lagi. Tidak ada file config yang diubah.

## Termux

Notifikasi sistem memakai ID stabil per akun/jenis masalah, `--alert-once`, dan
aksi membuka browser lokal ke Detail akun. Opsi dan perilaku action mengacu pada
[skrip resmi termux-notification](https://github.com/termux/termux-api-package/blob/master/scripts/termux-notification.in).
Action hanya berisi executable pembuka browser dan URL lokal yang divalidasi;
nama akun/pesan tidak dimasukkan ke perintah action. Argumen notifikasi tetap
dikirim sebagai daftar dengan `shell=False`.

Termux:API dan paket perintah yang sesuai harus tersedia serta izin notifikasi
Android diaktifkan. Pilihan mobile, getaran, toast dan TTS yang sudah tersimpan
tetap dihormati. Tidak ada instalasi atau perubahan izin otomatis.

Ketukan membuka `http://127.0.0.1:8000/#akun/acc_...`. Jika belum login, pengguna
harus login dahulu lalu Detail akun dibuka. Link tidak berisi token akun.
Dashboard yang telah dimatikan perlu dinyalakan melalui launcher/widget dahulu;
notifikasi tidak menyalakan mesin atau akun secara otomatis. Notifikasi lama pada
Android dapat tetap terlihat setelah masalah pulih; Detail menunjukkan status terkini.

## Windows dan browser laptop

Panel Notifikasi dashboard menyediakan tombol Detail, termasuk ketika browser
laptop terhubung ke mesin HP melalui Wi-Fi. Link tetap menuju mesin yang sama.
Notifikasi native Windows tetap memakai backend plyer lama dan menyertakan alamat
Detail sebagai teks; klik native menuju browser tidak dijamin oleh backend tersebut.
Gunakan tombol Detail di panel dashboard untuk akses yang langsung tersedia.

## Pelestarian data dan batas pengujian

Tidak ada migrasi config atau penulisan akun/auth/settings/proxy oleh fitur ini.
Pesan sistem/dashboard memakai ringkasan tetap, bukan jawaban captcha atau error
mentah; nama akun disanitasi dan token akun disamarkan. Lisensi/atribusi sumber
tetap dipertahankan. Pengaturan keamanan, deteksi dan penanganan verifikasi tidak
diganti oleh fitur notifikasi ini.

Tes menggunakan akun/transport sintetis: variasi pesan yang sama, eskalasi ban,
pemulihan, akun berbeda, concurrent claim, pengiriman nonaktif, argumen Termux,
webhook mock, bunyi, pelestarian byte config, tautan akun tervalidasi, rendering
teks dan kondisi browser offline. Tidak ada notifikasi/perintah Termux atau
webhook nyata yang dikirim dalam pengujian. Ketukan notifikasi HP, rendering
visual serta notifikasi native pada perangkat pengguna masih perlu diverifikasi.
