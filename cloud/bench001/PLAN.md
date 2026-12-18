# BENCH-001 v001 · Work dan Codex pada konfigurasi Blender identik

**PROPOSED · Untuk ditinjau · Belum dijalankan.** MASTER_STATE R002 dan
checkpoint R004 (18 Desember 2026, 09.57 WIB) menempatkan BENCH-001 sebagai
usulan. [ENV-001 Codex](../env001/verification/2026-12-18T040608Z.md) dan
hasil Work dalam R004 hanya membuktikan kesiapan masing-masing saat diuji.

**Pertanyaan utama** — Berapa waktu proses Blender untuk satu gambar
diagnostik yang sama pada kedua lingkungan? Bandingkan juga konsumsi CPU,
memori, konsistensi piksel, kegagalan dan kuota. Hasil berlaku untuk pasangan
mesin yang diukur. Jangan mengekstrapolasi ke simulasi, GPU atau film.

## 1. Bekukan masukan sebelum pengukuran

- Setelah peninjauan, siapkan satu .blend mandiri berisi kubus, lantai,
  kamera dan lampu area dari preflight ENV-001 v002. Tanpa aset produksi,
  jaringan, cache simulasi atau dependensi eksternal. Jangan gunakan VFX-002.
- Buat satu gambar referensi dari adegan tersebut pada konfigurasi di bawah,
  di luar pengukuran. Periksa objek, siluet, bayangan dan pencahayaan sebelum
  mengunci referensi. Simpan SHA-256 untuk .blend, referensi, skrip pengukur,
  konfigurasi OCIO, paket Blender beserta pustaka dan executable yang dipakai.
  Catat commit skrip, versi Python, build hash dan dependensi aktual.
- Verifikasi ENV-001 pada runtime yang akan digunakan. Catat OS, CPU/ISA,
  afinitas, CPU logis, batas cgroup CPU/RAM, disk bebas, beban awal dan
  waktu UTC. Gunakan dua thread di kedua sisi. Laporkan perbedaan kapasitas
  sebagai faktor yang dapat memengaruhi waktu.
- Bandingkan hash dan dump pengaturan efektif setelah membuka .blend pada
  kedua sisi. Bila build, masukan atau konfigurasi berbeda, tandai **BLOCKED**
  sampai disamakan. Jangan mengganti versi atau menurunkan resolusi sepihak.

| Parameter tetap | Nilai usulan |
| --- | --- |
| Blender | Debian amd64 4.3.2+dfsg-2, bpy bawaan, headless, factory startup, autoexec mati |
| Cycles | CPU, 2 thread tetap, 4 sampel, seed 42, animated seed, adaptive sampling, denoise dan persistent data mati |
| Kamera dan cahaya | Frame 1, transformasi, lensa, dunia, material, lampu dan batas bounce terkunci dalam .blend |
| Gambar | 1920×1080, 100%, piksel persegi, 24 fps, satu still PNG RGB 8 bit, kompresi 15%, tanpa stamp atau compositing |
| Warna | sRGB, AgX, look None, exposure 0, gamma 1, dither 0 |

## 2. Urutan dan batas biaya

1. Salin input ke disk lokal. Gunakan peluncur identik dan direktori kosong
   per percobaan. Awali setiap proses dengan pengaturan pabrik. Pastikan
   skrip memeriksa konfigurasi, membuka adegan dan menulis tepat satu PNG.
2. Lakukan satu pemanasan per lingkungan. Simpan hasil terpisah. Jangan
   membersihkan cache OS. Ukur lima pasangan berurutan, bergantian
   Work–Codex lalu Codex–Work. Mulai proses Blender baru tiap kali.
   Hindari pekerjaan lain dan transfer file selama pengukuran.
3. Batas per lingkungan adalah enam proses termasuk pemanasan, maksimum
   60 detik per proses. Hentikan jika ada timeout, OOM, keluaran rusak,
   konfigurasi berubah atau batas kuota yang disetujui tercapai. Simpan
   semua kegagalan. Jika perlu koreksi, beri versi baru dan ulangi kedua
   sisi hanya setelah peninjauan. Jangan memilih hasil terbaik saja.

## 3. Pengukuran

| Aspek | Cara ukur dan satuan |
| --- | --- |
| Runtime utama | Jam monoton peluncur dari sebelum proses dibuat sampai proses keluar, detik. Pisahkan waktu buka .blend dan panggilan render termasuk tulis PNG dengan perf_counter_ns. Keluarkan unduh, antrean, verifikasi dan unggah dari waktu utama. |
| Sumber daya | GNU time -v dengan locale C atau wait4 Linux yang sama di kedua sisi. Catat user + system dalam detik CPU, peak RSS KiB / 1024 dalam MiB dan ukuran PNG dalam byte. Catat delta throttling cgroup jika terisolasi. Pisahkan batas RAM dari penggunaan aktual. |
| Stabilitas dan reproduksibilitas | Simpan kode keluar, stderr, jumlah sukses per percobaan, hash berkas serta SHA-256 byte RGB hasil dekode berurutan. Bandingkan antarpengulangan dalam setiap lingkungan dan per pasangan. Bedakan perubahan metadata PNG dari perbedaan piksel. |
| Kualitas dan akurasi | Dekode semua PNG dengan decoder versi sama. Periksa ukuran, variasi intensitas dan objek. Bandingkan dengan referensi dan antarplatform. Hitung MAE dan selisih absolut maksimum seluruh kanal RGB dalam skala 0–255 sesudah konversi ke bilangan bertanda. Tinjau gambar selisih serta crop identik pada tepi kubus dan bayangan secara buta A/B. |
| Kuota | Jika penghitung resmi tersedia, catat jenis, unit, presisi, waktu reset, waktu UTC serta nilai sebelum pemanasan, setelah pemanasan dan setelah batch terukur. Tunggu pembaruan meter. Hitung delta pemakaian atau penurunan saldo, lalu bagi delta batch dengan jumlah gambar valid bila batch lengkap. Pisahkan kuota sesi dari komputasi. |

Jika meter tidak tersedia, dipakai bersama, melintasi reset atau tidak cukup
presisi, tandai **N/A** beserta alasannya. Jangan menganggapnya nol atau
menaksir kredit dari waktu CPU. Bandingkan hanya unit dan cakupan setara.

## 4. Keputusan yang diusulkan untuk ditinjau

- Laporkan **identik** jika semua hash RGB sama dengan referensi.
  Jika berbeda, laporkan **setara dalam toleransi** hanya bila setiap
  perbandingan memiliki MAE ≤ 0,5, selisih maksimum ≤ 3 dan tidak ada
  cacat visual. Selisih lain memerlukan investigasi sebelum pemeringkatan.
- Syarat perbandingan waktu adalah lima pasangan valid, semua uji kualitas
  lulus dan konfigurasi cocok. Sajikan nilai mentah, median dan rentang
  min–maks per platform, median RSS, RSS maksimum dan detik CPU median.
  Hitung median rasio berpasangan waktu Codex / Work. Nilai di bawah 1
  berarti Codex lebih cepat. Laporkan juga berapa pasangan yang searah.
- Sebut indikasi keunggulan hanya jika rasio di luar 0,90–1,10 dan sedikitnya
  empat pasangan konsisten. Selain itu simpulkan belum meyakinkan.
  Lima pasangan hanya cukup untuk studi awal. Jangan menyimpulkan
  signifikansi statistik atau migrasi platform.

## 5. Bukti yang diharapkan setelah pelaksanaan

Simpan manifest versi dan hash, konfigurasi aktual, log, hasil QC, matriks
selisih, catatan meter tanpa identitas akun dan ringkasan keterbatasan.
Gunakan folder terpisah per platform dan percobaan. Simpan biner di Drive
privat sesuai START_HERE R002 dan skrip serta laporan di GitHub. Baca ulang
dan periksa hash sebelum menetapkan status. Contoh header CSV per proses:

```csv
platform,pair,order,warmup,utc,manifest_sha256,exit,wall_s,load_s,render_write_s,cpu_s,rss_mib,png_bytes,png_sha256,rgb_sha256,mae_ref,max_ref,qc,notes
```

Tinjauan yang diminta mencakup pilihan adegan ringan, batas enam proses,
ambang kualitas, batas waktu, aturan interpretasi dan ketersediaan meter.
Belum ada angka hasil BENCH-001 atau persetujuan eksekusi.
