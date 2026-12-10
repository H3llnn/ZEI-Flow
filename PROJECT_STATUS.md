# Status ZeiFlow

## Perkembangan 11 Desember 2026

Workspace tahap pertama memakai Tabler lokal, launcher satu instance, daftar
seluruh akun tersimpan, tambah/edit tanpa menimpa token kosong,
konfigurasi per akun dan lifecycle terpisah Mulai/Jeda/Lanjutkan/Berhenti.
Panduan, bukti pengujian sintetis dan batas perangkat ada di [PHASE1.md](PHASE1.md).
Keputusan UX ada di [PRODUCT_SPEC.md](PRODUCT_SPEC.md). Backup/update GUI dan
akses antarperangkat tetap backlog. Bagian di bawah merekam baseline kandidat
Windows sebelumnya; jangan menganggap bukti baseline sebagai pengujian baru.

Diperbarui 10 Desember 2026. Tes lokal terbaru: 57 lulus, termasuk bootstrap dari venv kosong dengan seluruh pin versi terpenuhi. CI baseline d10daac sukses pada Python3.10/3.13; hasil CI source kandidat persis dicatat pada manifest artefak. Syarat rilis dirinci di [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md).

## Selesai

- [x] Branding ZeiFlow by Zeisss, tema gelap–lavender, logo dan nama modul/entry point.
- [x] Repository private `H3llnn/ZEI-Flow`, commit/push, serta pengecualian konfigurasi pribadi, database, dan file kerja dari Git.
- [x] Login dashboard lokal: password hash, secret acak, pembatasan percobaan login, penolakan auth legacy plaintext, binding loopback.
- [x] Kompatibilitas SQLite legacy dan lokasi riwayat relatif root proyek; konflik dua database dihentikan.
- [x] Backup/restore riwayat lewat CLI, validasi SQLite dan safety backup sebelum restore.
- [x] Backup sebelum update installer; kegagalan backup membatalkan update.
- [x] History lokal: timeline, pencarian, filter tanggal/sesi, reset, kondisi kosong/error/login kedaluwarsa, toolbar mobile.
- [x] Grafik cash mengikuti filter tanggal inklusif History, dengan label tanggal/waktu dan kondisi kosong; tidak mengikuti pilihan sesi.
- [x] Overview lokal: total sesi/commands/hunts/battles, grafik maksimal 20 sesi terakhir, daftar tiga sesi terbaru, Refresh dan penanganan kegagalan.
- [x] Demo standalone Overview, Profiles, History, dan pengaturan tampilan dengan data sintetis.
- [x] CI Python 3.10/3.13 dan pemeriksaan syntax installer shell.
- [x] Notifikasi/vibrasi/toast/TTS/bunyi Termux memakai subprocess berargumen terpisah tanpa shell; tes regresi tanpa akun Discord lulus. Perangkat Android nyata belum diuji.
- [x] Menghapus override DNS global/per-request dan IP tetap di dashboard; request HTTPS memakai verifikasi TLS aktif. Tes resolver dan kegagalan sertifikat sintetis lulus tanpa koneksi luar.

## Bukti dan batas verifikasi

| Area | Hasil terverifikasi | Belum dibuktikan |
| --- | --- | --- |
| Tes Python | 57 tes lokal lulus, termasuk di venv kosong hasil batch installer; [CI d10daac sukses](https://github.com/H3llnn/ZEI-Flow/actions/runs/48514051706), Python3.10/3.13,22detik | Runtime akun/bot dan layanan pihak ketiga |
| Dashboard | Flask, endpoint, template, JS/CSS dan Chart.js asli dengan SQLite/config sintetis; login/logout, Overview/History, navigasi; desktop dan mobile 320/390 px | Operasi akun nyata, perubahan konfigurasi pengguna, seluruh fitur setiap halaman |
| Windows installer | Clone/update+backup dengan setup asli --setup-only dan Git lokal; fault injection menghasilkan batch exit1, auth tetap dan akun kosong; sebelumnya lima skenario dengan stub juga lulus | Auto-install Python/Git, dependency-missing bootstrap, peluncuran --quick produksi |
| Dependency Windows | Venv baru Python3.13.17 dan3.10.11: requirements aplikasi + numpy/Pillow/onnxruntime, pip check, 13 import, 34 tes masing-masing lulus dengan Werkzeug2.3.8 | Fitur dependency saat dipakai aplikasi, full setup dan installer Python resmi |
| Setup login | Tujuh skenario metode setup/Rich Prompt asli pada konfigurasi sementara; termasuk terminal Windows, password tidak echo, validasi dan setup ulang tanpa perubahan | Konfigurasi pengguna sebenarnya, Ctrl+C, full setup aplikasi |
| Shell installer | `bash -n` dan pemeriksaan gate backup | Instalasi Termux dan notifikasi perangkat |
| Source | Fork dengan atribusi dan lisensi upstream dipertahankan; audit statis fungsi/path | Implementasi independen atau jaminan kesetaraan runtime terhadap upstream |

## Pekerjaan yang masih terbuka

- [x] Memasang aset lokal Tabler1.8.2 beserta lisensi dan checksum; belum diterapkan ke dashboard aktif.
- Tabler dan perombakan visual ditunda atas keputusan pengguna; prioritas saat ini penyelesaian sistem.
- [ ] Menyamakan tampilan halaman lain; desain Profiles baru masih tersedia di demo terpisah.
- [x] Mengintegrasikan preferensi teks Standar/Besar dan kartu Lega/Ringkas ke dashboard utama, disimpan lokal di browser dengan simpan/reset.
- [x] Memverifikasi instalasi dependency Windows pada venv bersih Python3.13.17; menyelaraskan pin Werkzeug aplikasi dengan CI.
- [x] Memverifikasi dependency aplikasi pada Python3.10.11 dengan interpreter/venv terpisah di D, tanpa PATH/registry/global installer.
- [x] Batch+bootstrap dari venv kosong diuji dalam satu alur setup-only pada checkout sementara D; clone/update/backup/pin/import/57tes lulus. Auto-install Python/Git tidak termasuk cakupan kandidat (prasyarat manual).
- [x] Menegakkan pin versi bootstrap: venv kosong Python3.10.11 selesai exit0, seluruh9pin cocok (rich14.2.0/aiohttp3.12.15), pip check/13 import/57 tes lulus; setup ulang mempertahankan auth dan akun kosong.
- [x] Installer Windows pada checkout sementara dengan setup asli `--setup-only`: clone dan update+backup lulus tanpa token/bot; target/repo/flag hanya diarahkan pada salinan uji.
- [x] Memperbaiki propagasi kegagalan CLI setup: setup awal/quick gagal menghasilkan exit1; setup-only sukses tetap exit0. Fault injection pada batch asli memastikan exit1 dan tidak ada pesan sukses; akun tetap kosong.
- [x] Memverifikasi engine `run_full_setup()` dengan dependency terpasang: normal, ulang, dan bootstrap paksa lulus pada fixture Python3.10.11 tanpa akun/koneksi Discord. Ini belum mencakup entry point installer lengkap atau auto-install saat dependency tidak ada.
- [x] Memverifikasi setup login dengan input subprocess dan terminal Windows asli pada konfigurasi sementara, tanpa token/koneksi Discord.
- Pengujian Termux/Android nyata ditunda oleh pengguna; tetap belum terverifikasi dan di luar dukungan kandidat Windows.
- [x] Cakupan kandidat disetujui: v0.1.0-rc.1, Windows dengan Python/Git manual; Termux dan runtime akun belum terverifikasi. Uji perangkat nyata ditunda pengguna. Panduan dan catatan kandidat tersedia; belum menerbitkan tag/Release.
- [x] Menyusun checklist kandidat, bukti pengujian, cakupan dukungan, pengemasan dan persetujuan publikasi; pelaksanaan rilis belum dilakukan.

Daftar ini mencatat pekerjaan tersisa, bukan persetujuan untuk menjalankan semuanya sekaligus. Lingkup berikutnya dipilih bersama pengguna.

## Usulan tambahan — belum disetujui

- Backup/restore melalui dashboard sebagai alternatif CLI.
- Pemeriksaan kesehatan konfigurasi, database, dan dependency lokal.

## Batas perilaku saat ini

- Overview memakai snapshot ketika halaman dibuka, kembali melalui navigasi, atau Refresh ditekan; tidak ada polling statistik baru.
- Ringkasan History mencakup seluruh waktu; filter tanggal diterapkan pada sesi dan cash. Cash memakai tanggal lokal tersimpan dan tidak terikat pilihan sesi. SQLite sesi belum menyimpan identitas profil.
- Status sesi “Belum tercatat selesai” tidak menjamin sesi masih aktif.
- Restore mengharuskan aplikasi berhenti; `--confirm-stopped` adalah pernyataan pengguna, bukan deteksi proses otomatis.
- Backup hanya melindungi riwayat SQLite; konfigurasi/token tidak ikut. Retensi backup otomatis belum tersedia.

Panduan penggunaan dan batas instalasi tersedia di [README.md](README.md). Riwayat upstream tersedia di [UPSTREAM_README.md](UPSTREAM_README.md).
