# Verifikasi reconnect dan retry

Audit 14 Desember 2026. Dependency yang diperiksa adalah discord.py-self
`2.1.0a5097+g20ae80b3`, sesuai commit
`20ae80b398ec83fa272f0a96812140e14868c88` pada requirements.txt.
Source Client.connect, state.parse_resumed dan ExponentialBackoff diperiksa
pada instalasi dependency terisolasi di D; bukan asumsi perilaku SDK versi lain.

## Perilaku yang diverifikasi

- Startup menunggu kesiapan awal maksimal 60 detik. Timeout menjadi masalah
  akun dan membersihkan koneksi; runtime tidak membuat loop bot baru sendiri.
- SDK menangani reconnect koneksi yang sudah berjalan. Simulasi empat percobaan
  memakai jeda injeksi 1/2/4 detik tanpa menunggu waktu nyata. Probe algoritma
  backoff aktual memastikan batas atas jitter naik 2/4/8 hingga 1024 detik.
  Nilai tersebut batas atas, bukan jadwal tetap atau jumlah percobaan maksimal.
- Penghentian ketika backoff timeout membatalkan task; tidak ada percobaan baru
  setelah task dibatalkan. Stop saat initial connecting juga menutup bot.
- RESUMED dan READY berulang memulihkan readiness dengan pemeriksaan channel,
  mempertahankan jeda manual/security hold serta baseline statistik; tidak
  menjalankan ulang inisialisasi scheduler. Event terlambat setelah Stop diabaikan.
- Putus koneksi baru yang terjadi saat pemeriksaan RESUMED berlangsung membuat
  hasil pemeriksaan lama tidak boleh menandai akun siap.
- Pesan yang masih menunggu channel/delay tidak dikirim saat readiness sudah
  hilang. Fallback pengiriman juga memeriksa status siap, pause dan active.

## Temuan yang diperbaiki

1. Handler RESUMED aplikasi sebelumnya belum tersedia; status custom is_ready
   dapat tertahan false setelah SDK berhasil melanjutkan sesi.
2. Pemeriksaan ulang kesiapan dapat mereset baseline statistik atau membatalkan
   pause. Kini baseline hanya diatur pada koneksi awal dan hold tetap dijaga.
3. Pause awal yang memang dipasang saat connecting dapat salah diklasifikasikan
   sebagai security hold sebelum akun pertama kali siap.
4. Antrean yang melewati await fetch/delay dapat mengirim setelah disconnect.
   Guard readiness ditambahkan pada jalur tersebut.
5. Kegagalan koneksi nonkeamanan yang bot-nya sudah ditutup tidak dapat direset
   lewat Stop. Kini Stop mengembalikannya ke stopped sehingga Mulai bisa dicoba
   lagi; security hold tetap tidak dibersihkan. Penutupan yang gagal harus
   dibersihkan dahulu sebelum percobaan baru, agar koneksi tidak berlipat.

Untuk mencoba ulang kegagalan nonkeamanan dari UI sekarang: pilih akun dan
**Berhenti**, lalu **Mulai** setelah masalah koneksi/channel/config diperbaiki.
Untuk masalah keamanan, tangani pemeriksaan manual seperti sebelumnya.
Perbaikan tidak mengubah token, akun, proxy, settings atau kebijakan solver.

## Batas yang masih terbuka

SDK saat ini tidak menetapkan batas jumlah reconnect setelah koneksi berjalan.
Timeout 60 detik hanya berlaku pada kesiapan awal, bukan batas total reconnect
sepanjang sesi. PRODUCT_SPEC.md menghendaki berhenti setelah beberapa kegagalan
dan menyediakan Coba lagi, tetapi jumlah percobaan/durasi jeda belum disetujui.
Kebijakan pembatasan dan tombol khusus tersebut belum diimplementasikan oleh
tugas verifikasi ini. Tidak ada angka kebijakan baru yang dipilih diam-diam.

Uji memakai transport/akun sintetis dan mock pengiriman. Probe SDK lokal
melarang socket.connect; tidak login atau menghubungi Discord. Tes event aplikasi
mengompilasi method source aktual secara terisolasi; ini bukan uji gateway nyata.
Hasil probe lokal ada di work/reconnect-check/sdk-probe.json (tidak ikut Git).

Android layar terkunci, kehilangan Wi-Fi nyata, pergantian jaringan, pembatasan
baterai, dan perilaku layanan Discord nyata masih perlu diverifikasi pada
perangkat pengguna. Bukti sintetis tidak dianggap sebagai hasil perangkat.
