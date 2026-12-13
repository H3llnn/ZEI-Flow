# Kelengkapan fitur ZeiFlow

Acuan: routo-loop/neura-self, commit
`9caf93a9806cd04b670476d63815d1b1205ce69b` (audit 10 Desember 2026).

## Hasil pemeriksaan source

- Seluruh 22 modul `cogs` upstream tersedia di ZeiFlow: grinding,
  cooldown, pergantian channel, quest, gems, huntbot, sell/sacrifice,
  daily, cookie, pray/curse, gambling, shop, auto-open, boss, giveaway,
  reaction, response handling, kontrol, kutipan level dan security.
- Tidak ada file fitur yang hilang pada direktori cogs, core, modules,
  utils, models, config dan beeps setelah nama file branding dipetakan.
- Seluruh 182 path key konfigurasi upstream tersedia pada
  `config/settings.example.json`. Ini pemeriksaan struktur, bukan bukti
  bahwa setiap nilai atau fitur bekerja saat runtime.
- File aset dan modul bermerek lama dipetakan ke nama ZeiFlow. Branding
  produk diganti; lisensi GPL dan atribusi penulis sumber dipertahankan.
- Source tidak disalin ulang secara keseluruhan: perubahan autentikasi,
  DNS/TLS normal, subprocess notifikasi, riwayat lokal dan backup tetap ada.

## Perbaikan yang diselesaikan

Installer lama membuat settings minimal dan tidak melengkapinya pada setup
ulang. Installer kini memakai template lengkap, menambahkan key yang hilang
tanpa mengganti nilai lama, membuat backup unik sebelum perubahan, dan
menghentikan setup jika konfigurasi gagal diproses. Repair terpisah tersedia
melalui `python settings_config.py`; lihat `TERMUX_SETTINGS.md`.

## Batas verifikasi

User melaporkan setup, login dashboard, navigasi dan penyimpanan pengaturan
tampilan berhasil di HP Termux. Wake lock aktif; ketahanan jangka panjang
saat layar terkunci belum dibuktikan.

Pengguna kemudian melaporkan runtime versi sebelumnya berjalan di Termux dan
History/statistik bertambah. Agent tidak menguji akun Discord nyata; quest,
inventori, scheduler, proxy dan solver belum diverifikasi pada perangkat. Keberadaan modul tidak berarti semuanya teruji.
Uji perangkat dan fitur harus dilaporkan terpisah dari tes lokal sintetis.
