# Dashboard HP dari laptop melalui Wi-Fi

Instalasi baru tetap hanya membuka `127.0.0.1:8000`. Akun/config/login lama
tidak direset. Pengaturan jaringan disimpan terpisah di `config/network.json`
yang tidak ikut Git. Akses perangkat lain hanya aktif setelah disimpan pengguna.

## Mengaktifkan

1. Hubungkan HP dan laptop ke Wi-Fi tepercaya yang sama. Buka dashboard di HP
   melalui launcher, bukan server Flask manual.
2. Hentikan semua akun melalui **Berhenti Semua**. Jeda saja belum cukup.
3. Temukan IPv4 HP di rincian jaringan Wi-Fi Android, misalnya `192.168.1.20`.
   Gunakan IP HP, bukan alamat router, IPv6, atau IP internet.
4. Buka **Pengaturan → Akses dari laptop lewat Wi-Fi**, centang izin perangkat
   lain dan isi IPv4 HP. Tekan **Simpan dan restart dashboard**, lalu konfirmasi.
5. Setelah restart, akun tetap berhenti. Muat ulang halaman HP jika perlu;
   alamat untuk laptop tampil pada bagian yang sama.
6. Di browser laptop, buka alamat tersebut, misalnya `http://192.168.1.20:8000`.
   Login memakai username/password dashboard yang sudah ada. Browser laptop
   mempunyai sesi login sendiri; menutup browser tidak mematikan mesin HP.

Kedua browser kini mengelola mesin dan data yang sama di HP. Instalasi ZeiFlow
mandiri pada laptop tetap punya data terpisah. IP yang dimasukkan divalidasi sebagai
IPv4 privat, tetapi tidak membuktikan alamat itu benar-benar milik HP; periksa
rincian Wi-Fi. Bila DHCP mengganti IP HP, perbarui pengaturan dari browser HP.

## Mematikan akses perangkat lain

Hentikan semua akun, hilangkan centang izin perangkat lain, lalu Simpan/restart.
Server kembali hanya loopback. Jika dilakukan dari laptop, sambungannya akan
terputus; buka dashboard melalui browser HP, bukan `127.0.0.1` pada laptop.

Pengaturan yang sudah diaktifkan tetap berlaku pada startup berikutnya sampai
dinonaktifkan. Tidak ada perubahan mode otomatis hanya karena shortcut dibuka.

Untuk pemulihan lokal, setelah mesin dimatikan:

```sh
zeiflow --local
```

Atau dari folder proyek:

```sh
python zeiflow_launcher.py --local
```

Flag itu memaksa loopback untuk proses tersebut tanpa menimpa file pengaturan.
Gunakan Pengaturan untuk memperbaiki atau menyimpan mode lokal secara permanen.
File jaringan rusak ditolak saat startup normal; pemulihan lokal memungkinkan
perbaikan eksplisit dengan backup file lama. Proses lain yang masih berjalan
tidak dimatikan oleh launcher; hentikan dahulu jika ingin mengganti mode.

## Batas jaringan dan keamanan

- HTTP belum mengenkripsi password, cookie atau data. Gunakan hanya Wi-Fi
  tepercaya. Jangan membuka port router, tunnel publik atau reverse proxy publik.
  HTTPS belum termasuk fitur ini.
- Mode LAN memakai listener IPv4 `0.0.0.0`, dengan filter peer loopback/RFC1918
  (`10/8`, `172.16/12`, `192.168/16`) dan Host yang diizinkan. Ini bukan firewall
  atau pembuktian bahwa klien berada di SSID/subnet yang sama; VPN/interface
  privat lain bisa menjangkau server jika jaringan mengizinkannya.
- IPv6 dan alamat publik tidak didukung oleh pengaturan ini. Hostname asing dan
  IP publik sumber ditolak. Header forwarded tidak dipercaya untuk alamat klien.
- Login/sesi tetap wajib. Endpoint debug lama kini juga memerlukan login.
  Saat LAN aktif, mutasi API memerlukan CSRF; Origin berbeda atau request browser
  cross-site ditolak. Gunakan workspace Tabler: editor legacy yang belum mengirim
  CSRF tidak dapat melakukan mutasi pada mode LAN.
- Perubahan jaringan memerlukan akun berhenti dan membekukan mutasi selama
  restart. File akun/auth/settings/proxy tidak ditulis oleh pengaturan jaringan;
  perubahan file network membuat backup sebelum atomic replace.
- Backup/pemulihan workspace tidak memulihkan `network.json`, seperti auth,
  agar restore tidak menyalakan akses jaringan tanpa pilihan pengguna.
- Tidak ada perubahan firewall/izin Android/router secara otomatis. Guest Wi-Fi,
  client isolation, VPN, firewall dan penghematan baterai dapat menghambat akses.

Jika laptop gagal terhubung, periksa alamat HP dan Wi-Fi yang sama, pastikan mesin
masih berjalan dan izin jaringan aktif, lalu periksa client isolation/router atau
firewall. Jangan menonaktifkan firewall secara keseluruhan. Akses dari Windows
mungkin memerlukan aturan aplikasi pada jaringan privat yang disetujui pengguna.

## Bukti pengujian

Tes sintetis memeriksa default loopback, binding LAN opt-in, login, CSRF,
penolakan peer publik/Host asing/forwarded palsu, konflik revisi, akun aktif,
backup, config rusak dan pelestarian byte konfigurasi lama. Tes Node memeriksa
form, restart, pemutusan akses remote saat mode lokal, error dan perubahan form
yang tidak boleh ditimpa respons terlambat.

Proses launcher nyata pada checkout sementara di D berhasil melalui
loopback → LAN → loopback dengan restart exec, login tetap berlaku, akun tetap
berhenti, konfigurasi fixture byte-identik, lalu shutdown selesai. Request uji
memakai TCP loopback; ini bukan bukti koneksi HP ke laptop melalui Wi-Fi nyata.
Pengujian perangkat, firewall dan inspeksi visual HP/laptop masih perlu dilakukan.
