# Tabler lokal

Paket `@tabler/core` versi **1.8.2**, dipakai oleh template `workspace.html` untuk Beranda dan form dashboard tahap pertama. Aset dilayani lokal. Template legacy tetap memakai style sebelumnya agar tidak berbenturan.

Sumber: https://github.com/tabler/tabler dan https://www.npmjs.com/package/@tabler/core.

## Pemakaian pada template terpisah

```html
<link rel="stylesheet" href="/static/vendor/tabler/tabler.min.css">
<script src="/static/vendor/tabler/tabler.min.js"></script>
```

Jangan mencampurkan CSS ini ke layout aktif sebelum memeriksa benturan style. JavaScript Tabler sudah membawa komponen Bootstrap; jangan menambahkan bundle Bootstrap kedua.

`manifest.json` mencatat versi, sumber tarball, SHA-512 paket, SHA-256 file lokal, sumber lisensi, dan perubahan yang dilakukan. Hanya komentar referensi source map dilepas; header copyright tetap. File source map dan plugin opsional tidak dipasang. Tidak memerlukan npm/Node pada runtime Flask.

Lisensi MIT terdapat pada [LICENSE](LICENSE); lisensi utama ZeiFlow tetap berlaku untuk source proyek. Tarball npm tidak menyertakan lisensi utama Tabler, sehingga salinan lisensi diambil dari branch upstream `dev` dan dicatat dalam manifest.

Pemeriksaan: checksum paket cocok dengan registry npm; checksum aset lokal tervalidasi; `node --check` lulus; browser memuat style dan menjalankan collapse, tanpa error console atau overflow pada 320px. Halaman uji lokal tersedia di `work/tabler-install/smoke.html` (tidak dipublikasikan).
