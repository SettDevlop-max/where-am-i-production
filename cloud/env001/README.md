# WHERE AM I? — ENV-001

**Lulus untuk pengujian lokal Cycles CPU.** Pengujian hanya memakai adegan
bawaan Blender. Persetujuan produksi dan pengujian CGI lanjutan masih
menunggu verifikasi catatan privat di Drive sesuai [AGENTS.md](../../AGENTS.md).

## Konfigurasi cloud

Gunakan checkout `main` pada image cloud Debian 13 amd64 yang diuji.
Isi `install_script` berikut dapat dijalankan kembali dari sesi baru.

```bash
set -eu
cd /workspace/where-am-i-production
bash cloud/env001/setup.sh
```

Gunakan [START.md](START.md) sebagai `start_skill`. Tidak ada daemon yang
perlu dipertahankan. Untuk menjalankan uji manual dari akar repositori:

```bash
bash cloud/env001/setup.sh && bash cloud/env001/smoke.sh
```

- Paket Debian yang diuji adalah `blender` dan `blender-data`
  versi `4.3.2+dfsg-2`, serta `ffmpeg` versi `7:7.1.5-0+deb13u1`
  (termasuk ffprobe dan dukungan libx264). Blender menyediakan bpy 4.3.2
  dengan Python 3.13.5. Selalu jalankan smoke.py melalui Blender.
- Jika semua paket cocok, setup tidak memakai jaringan atau sudo. Paket
  yang hilang dipasang beserta dependensinya melalui APT bertanda tangan.
  Jalur ini memerlukan root atau sudo noninteraktif dan repositori Debian
  yang masih menyediakan versi tersebut. Versi berbeda menghentikan setup
  agar image dapat dipulihkan atau versi baru diuji secara terpisah.
- Gunakan snapshot cloud untuk mempertahankan dependensi transitif.
  Instalasi dari sistem kosong dan pemulihan pada mesin cloud baru belum
  diuji. Jangan menonaktifkan validasi TLS atau tanda tangan APT.
- Hasil ditulis ke direktori unik di /workspace atau direktori induk
  yang sudah ada dalam ENV001_ROOT. Simpan di luar repo. Periksa kode keluar
  0 dan status PASS pada result.json dari eksekusi tersebut. Jika gagal,
  simpan run.log dan keluaran parsial untuk diagnosis.

## Laporan pengujian

Basis sebelum penambahan alat adalah `b9c1877ca3c6bed39ecc0e42bbe3a021603240e3`.
Setup berhasil dua kali berturut-turut tanpa perubahan paket. Pengujian kedua
menggunakan salinan bersih berkas dari indeks Git, HOME kosong dan lingkungan
minimal pada mesin yang sama.

| Pemeriksaan | Hasil kedua pengujian |
| --- | --- |
| Blender headless, bpy, Cycles | 4.3.2, CPU, 4 thread, 4 sampel |
| Simpan dan baca ulang | Berkas .blend berisi kamera, Cycles CPU dan 24 fps |
| Render tunggal 16:9 | PNG 1920×1080 dibaca ulang, rentang kanal merah melebihi 0,05 |
| FFmpeg dan ffprobe | Dua salinan PNG menjadi H.264 1920×1080, 24/1 fps, 2 frame terbaca |
| GPU | Hanya CPU terdeteksi oleh Cycles. Render GPU tidak diuji. |

Bukti terukur tersimpan di [hasil pertama](smoke-result.json) dan
[hasil HOME bersih](clean-home-result.json). Waktu UTC berasal dari mesin.
SHA-256 mengidentifikasi skrip dan artefak tiap eksekusi. Metadata waktu dan
jalur berkas dapat mengubah hash keluaran antar-eksekusi. Gunakan pemeriksaan
fungsional untuk membandingkan hasil. Berkas .blend, PNG, MP4 dan log mentah
tetap lokal. Tidak ada aset atau kanon film yang dipakai atau diubah.

## Diagnosis Drive

Saat pengujian, kebijakan keluar aktif berstatus restricted/enforced dan
tidak mengizinkan `drive.google.com`. Permintaan baca folder proyek dan
MASTER_STATE menghasilkan CONNECT 403, HTTP tujuan 000, curl 56, termasuk
saat pemeriksaan ulang di luar sandbox. Proksi menolak pembuatan terowongan
sebelum respons Google. Izin akun dan akses berkas belum dapat dinilai.

Draf membatasi tambahan izin keluar ke `drive.google.com`. Terapkan pada
instance yang digunakan dan periksa daftar izin efektif. Untuk diagnosis
ulang dari akar repositori tanpa menampilkan isi, cookie, atau URL:

```bash
while read -r url; do
    curl -q -sS --max-time 12 -o /dev/null \
        -w 'CONNECT=%{http_connect} HTTP=%{response_code}\n' "$url"
done < <(grep -Eo 'https://drive\.google\.com/[^[:space:]]+' AGENTS.md)
```

Periksa akses baca privat dengan identitas yang berwenang setelah koneksi
berhasil. Halaman login atau pengalihan belum membuktikan akses dokumen.
Pertahankan izin berbagi privat. Baca START_HERE, MASTER_STATE dan checkpoint
terbaru sebelum pekerjaan produksi. Tidak ada perubahan ACL atau kredensial.
