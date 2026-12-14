# Salin fitur ke beberapa akun

Di Beranda, tekan **Salin fitur ke beberapa akun**. Pilihan checkbox kartu akun
di Beranda menjadi pilihan awal tujuan, tetapi tetap diperiksa pada dialog.

1. Pilih satu akun sumber. Hanya pengaturan yang sudah disimpan yang dipakai;
   simpan atau buang perubahan form lain terlebih dahulu.
2. Centang akun tujuan. Akun sumber tidak bisa menjadi tujuan dan tidak ada
   tujuan yang dilewati diam-diam. Hentikan seluruh akun tujuan; Jeda belum cukup.
   Akun sumber tidak harus dihentikan bila tidak termasuk tujuan.
3. Tekan **Buat pratinjau**. Ringkasan setiap tujuan menampilkan fitur dan jumlah
   pengaturan yang berubah. Belum ada file yang disimpan pada langkah ini.
4. Periksa pilihan tujuan dan ringkasan. Salinan dapat mengaktifkan fitur yang
   memakai cash/inventori; tinjau pengaturan sumber bila perlu.
5. Centang persetujuan lalu **Konfirmasi dan simpan salinan**. Akun tetap berhenti;
   penyalinan tidak menjalankan akun, melepas security hold, atau mengonfirmasi
   penanganan keamanan.

Mengubah sumber/tujuan membatalkan pratinjau dan persetujuan lama. Jika source,
akun, konfigurasi global/tujuan atau file tujuan berubah setelah pratinjau,
server menolak penyimpanan sebelum menulis dan meminta pratinjau baru.

## Yang disalin dan dipertahankan

Hanya leaf pengaturan fitur yang dikenali `settings.example.json` pada kelompok
commands, stealth, reactionBot, boss, level_grind, utilities dan gambling yang
disalin. Pengaturan fitur custom yang tidak dikenali tetap milik tujuan.

Token, channel utama, channel giveaway/field channel lain, proxy, core/prefix,
auth, security, API key, password, secret, webhook dan URL tidak disalin.
Field sensitif diperiksa rekursif di server. Pratinjau mengirim nama/path dan
jumlah perubahan, bukan isi konfigurasi atau nilai kredensial.

Keamanan, identitas dan channel tujuan dipertahankan, termasuk nilai yang masih
diwarisi dari konfigurasi global. File global, sumber, accounts.json, auth.json,
proxies.json dan akun yang tidak dipilih tidak ditulis. Tujuan yang berbagi file
legacy UID diberi file `settings_acc_....json` sendiri; file legacy tidak ditimpa.
Status runtime serta penanda keamanan tidak direset. Bila fitur sudah sama,
file tujuan tidak ditulis ulang dan tidak dibuat backup baru untuk no-op tersebut.

Proteksi channel/kredensial juga diterapkan pada salinan satu tujuan di editor
fitur; daftar channel giveaway tujuan kini dipertahankan saat memakai tombol lama.

## Backup dan kegagalan

Sebelum penulisan, file tujuan yang sudah ada dicadangkan ke folder unik
`backups/feature-copy/copy-...`. Manifest mencatat file mana yang sebelumnya ada.
Backup konfigurasi berisi data sensitif; jangan dibagikan. Mekanisme atomic write
config yang sudah ada juga tetap membuat backup file lama.

Kegagalan I/O biasa membatalkan batch dan mencoba memulihkan seluruh byte file
awal, serta menghapus hanya file baru yang dibuat batch itu. Jika rollback turut
gagal, pesan menampilkan ID backup untuk pemeriksaan/pemulihan manual.
Tidak ada transaksi atomik lintas file saat listrik/proses terputus; simpan backup
dan periksa file tujuan sebelum melanjutkan setelah gangguan seperti itu.

## Pengujian

Tes sintetis mencakup pratinjau tanpa write, konfirmasi/CSRF/login, stale revision,
tujuan aktif, payload config palsu, keamanan/channel/identitas, pewarisan global,
file legacy bersama, no-op, kegagalan file kedua, rollback file lama/baru, serta
pelestarian status security hold. Tes Node memeriksa pemilihan, pratinjau,
persetujuan, perubahan pilihan, respons terlambat, error dan rendering teks.
Tidak menjalankan akun Discord atau mengubah konfigurasi pengguna. Inspeksi
visual dan penggunaan pada HP/laptop nyata masih perlu dilakukan.
