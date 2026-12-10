# Mockup Beranda semua akun

Prototipe responsif ZeiFlow; data sintetis dan aksi lokal dalam memori.
Tidak memakai token, database, koneksi Discord atau API produksi.
Tidak memodifikasi dashboard aktif.

Buka `index.html` langsung di browser. Semua gambar dan ikon berasal dari
aset lokal repository. Alternatif pratinjau dari root repository:

```bash
python -m http.server 8769 --bind 127.0.0.1
```

Lalu buka `http://127.0.0.1:8769/demo/beranda-v2/`.
Hentikan server pratinjau dengan Ctrl+C saat selesai.

Yang bisa dicoba:

- Filter ringkasan status dan pencarian nama.
- Mulai/Jeda/Berhenti Semua, termasuk saat daftar difilter.
- Checkbox akun untuk mengubah cakupan kontrol.
- Detail, pengaktifan akun contoh, dan perbaikan channel contoh.
- Tambah akun contoh tanpa token dan tanpa otomatis menjalankannya.
- Pilihan Pratinjau: semua akun, koneksi putus, belum ada akun, mesin laptop.
- Reset mengembalikan data contoh; reload juga menghapus perubahan simulasi.

Menu Riwayat, Backup & Update dan Pengaturan hanya menampilkan keterangan
lingkup rancangan. Ini bukan implementasi halamannya. Lihat
`../../PRODUCT_SPEC.md` untuk seluruh keputusan yang disepakati.
