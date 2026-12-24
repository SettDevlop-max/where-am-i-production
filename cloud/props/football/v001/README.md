# Bola sepak PBR v001

Prop mandiri: bola kulit 32 panel, diameter 220 mm, skala asli. Bukan bagian
dari kanon film dan belum disetujui untuk shot mana pun. Semua tekstur dibuat
prosedural dari kode, tanpa gambar, merek, atau aset pihak ketiga.

## Menjalankan ulang

Diuji dengan `bpy` 5.2.6 LTS dari PyPI (Python 3.13) di venv terpisah, Cycles CPU.
Blender 4.3.2 bawaan produksi belum diuji dengan skrip ini.

```bash
python3.13 -m venv venv && venv/bin/pip install bpy==5.2.6 scipy pillow
venv/bin/python src/make_textures.py OUT/textures 4096
venv/bin/python src/build_scene.py OUT OUT/textures
venv/bin/python src/render.py OUT/football.blend CAM_Hero OUT/hero.png 100 112
venv/bin/python src/render.py OUT/football.blend CAM_Macro OUT/macro.png 100 96
```

`OUT` harus berada di luar repo. Simpan render, tekstur, `.blend` dan `.glb` di Drive.

## Isi

| Berkas | Fungsi |
| --- | --- |
| `src/ballmath.py` | Geometri panel, jarak ke jahitan, atlas UV |
| `src/make_textures.py` | Basecolor, roughness, normal (OpenGL), AO, metallic, ORM, height 16-bit |
| `src/build_scene.py` | Mesh, material, rumput, cahaya, kamera, ekspor GLB, laporan baca ulang |
| `src/render.py` | Render satu kamera |

Lekuk panel dan alur jahitan adalah geometri. Butiran kulit, tarikan benang,
goresan dan katup ada di normal map. Untuk mesin bergaya DirectX, balik kanal
hijau normal map.
