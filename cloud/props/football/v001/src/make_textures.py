"""Procedural PBR maps: python make_textures.py OUTDIR [SIZE]. No external images are used."""
import sys
from multiprocessing import get_context
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

from ballmath import CIRC, EDGE, FILL, GRID, R, edge_distance, panels, smooth, to_sphere, unit

SEED = 26
PANELS = panels()
VALVE_PANEL = 17
SIZE = int(sys.argv[2]) if len(sys.argv) > 2 else 4096
rng = np.random.default_rng(SEED)
PERM = rng.permutation(256).astype(np.int32)
GRAD = unit(rng.normal(size=(256, 3))).astype(np.float32)


def grain_tree(spacing=1.25):
    n = int(4 * np.pi * R * R / spacing**2)
    i = np.arange(n) + 0.5
    z, a = 1 - 2 * i / n, i * np.pi * (3 - 5**0.5)
    r = np.sqrt(1 - z * z)
    p = np.stack([r * np.cos(a), r * np.sin(a), z], -1) * R
    return cKDTree(unit(p + rng.normal(size=p.shape) * spacing * 0.33) * R)


TREE = grain_tree()


def perlin(p):
    i = np.floor(p).astype(np.int32)
    f = (p - i).astype(np.float32)
    w = f * f * f * (f * (f * 6 - 15) + 10)
    fx, fy, fz = f[..., 0], f[..., 1], f[..., 2]
    x, y, z = i[..., 0], i[..., 1], i[..., 2]

    def corner(hxy, dx, dy, dz):
        g = GRAD.take(PERM.take((hxy + z + dz) & 255), axis=0)
        return g[..., 0] * (fx - dx) + g[..., 1] * (fy - dy) + g[..., 2] * (fz - dz)

    def lerp(a, b, t):
        return a + t * (b - a)
    ends = []
    for dx in (0, 1):
        hx, rows = PERM.take((x + dx) & 255), []
        for dy in (0, 1):
            hxy = PERM.take((hx + y + dy) & 255)
            rows.append(lerp(corner(hxy, dx, dy, 0), corner(hxy, dx, dy, 1), w[..., 2]))
        ends.append(lerp(*rows, w[..., 1]))
    return lerp(*ends, w[..., 0]) * 1.6


def fbm(p, size, octaves=4, offset=0.0):
    """size: largest feature in mm. Roughly -1..1."""
    p, s, a = p / size + offset + 31.7, 0, 1
    for _ in range(octaves):
        s = s + a * perlin(p)
        p, a = p * 2.03 + 7.1, a * 0.5
    return s


def mix(a, b, t):
    return a + (np.asarray(b) - a) * t[..., None]


def cell(i):
    q, n = PANELS[i], SIZE // GRID + 2
    r = np.random.default_rng(SEED * 1000 + i)
    px = 2 / FILL * GRID / SIZE                     # panel units per texel
    x0, y0 = (i % GRID) * SIZE // GRID - 1, (i // GRID) * SIZE // GRID - 1
    gx, gy = np.meshgrid(np.arange(n) + x0 + 0.5, np.arange(n) + y0 + 0.5)
    xy = np.stack([(gx / SIZE * GRID - i % GRID - 0.5), (gy / SIZE * GRID - i // GRID - 0.5)], -1) * 2 / FILL
    u = to_sphere(q, xy)
    p = u * R
    d, s = edge_distance(q, u)
    ad = np.abs(d)
    pent = q["n"] == 5

    # --- height (mm) ---
    dist, _ = TREE.query(p, k=2)
    crease = 1 - smooth(0.0, 0.55, dist[..., 1] - dist[..., 0])      # valleys between grain cells
    worn = smooth(0.1, 0.9, fbm(p, 60, 4, 3.0))                      # polished high-contact zones
    grain = 0.080 * (1 - 0.55 * worn) * smooth(1.0, 3.5, ad)
    h = -grain * crease + 0.012 * fbm(p, 0.9, 2, 9.0) + 0.10 * fbm(p, 14, 3, 5.0)
    stitch = 0.5 + 0.5 * np.cos(2 * np.pi * s / 4.4)
    pull = np.exp(-(ad / 2.1) ** 2)
    h -= 0.20 * stitch**2 * pull + 0.35 * np.exp(-ad / 0.45)
    # Radial wrinkles where the thread pulls on the shoulder
    h += 0.05 * np.cos(2 * np.pi * s / 2.2 + 2 * fbm(p, 6, 2, 4.0)) * np.exp(-((ad - 3) / 1.8) ** 2)

    scr = np.zeros_like(d)
    for _ in range(int(r.integers(9, 17))):          # fine scratches and longer scuffs
        a, o = r.uniform(0, np.pi), r.uniform(-0.8, 0.8, 2)
        v = xy - o
        t, w = v @ (np.cos(a), np.sin(a)), v @ (-np.sin(a), np.cos(a))
        L = r.uniform(0.08, 0.5)
        w = w + r.uniform(-0.25, 0.25) * t * t
        scr = np.maximum(scr, r.uniform(0.25, 1) * np.exp(-(w * EDGE / r.uniform(0.07, 0.22)) ** 2)
                         * smooth(L, L * 0.6, np.abs(t)) if L else 0)
    scr *= smooth(-0.35, 0.35, fbm(p, 2.5, 2, 6.0)) * smooth(1.5, 3, ad)
    scuff = smooth(0.35, 0.95, fbm(p, 26, 5, 12.0)) * smooth(-0.1, 0.55, fbm(p * (1, 1, 3.5), 5, 3, 2.0))
    h -= 0.03 * scr + 0.02 * scuff * (0.5 + fbm(p, 0.7, 2, 1.0))

    # --- colour ---
    if pent:
        col = np.broadcast_to(np.array([0.030, 0.031, 0.034]), p.shape).copy()
        col *= (1 + 0.18 * fbm(p, 22, 4, 8.0))[..., None]
        col = mix(col, (0.17, 0.165, 0.155), 0.55 * scuff)
        col = mix(col, (0.26, 0.25, 0.235), 0.55 * scr)
    else:
        col = np.broadcast_to(np.array([0.76, 0.745, 0.70]), p.shape).copy()
        col = mix(col, (0.70, 0.655, 0.56), 0.55 * smooth(-0.5, 0.8, fbm(p, 45, 4, 8.0)))
        col = mix(col, (0.50, 0.45, 0.375), 0.34 * scuff)
        col = mix(col, (0.36, 0.33, 0.29), 0.50 * scr)
    # Dirt collects in seams, grain valleys and a few smeared patches
    n1 = fbm(p, 18, 5, 20.0)
    seam_dirt = np.exp(-ad / 1.5) * 0.85 + np.exp(-ad / 6) * 0.42 * smooth(-0.4, 0.6, n1)
    patch = smooth(0.25, 1.05, fbm(p, 55, 6, 40.0)) * smooth(-0.6, 0.5, fbm(p, 3, 3, 41.0))
    dirt = np.clip(seam_dirt + 0.55 * patch + crease * (0.13 + 0.35 * patch), 0, 1)
    col = mix(col, (0.115, 0.082, 0.050), dirt * (0.55 if pent else 0.80))
    col = col * (1 - 0.80 * np.exp(-(ad / 0.55) ** 2))[..., None]      # thread gap in the seam
    grass = smooth(0.45, 1.0, fbm(p * (1, 2.5, 1), 34, 5, 60.0)) * smooth(-0.3, 0.5, fbm(p, 2.5, 2, 61.0))
    col = mix(col, (0.16, 0.20, 0.055), 0.38 * grass)

    # --- roughness, ambient occlusion ---
    rough = 0.36 + 0.07 * fbm(p, 30, 4, 70.0) - 0.09 * worn + 0.10 * crease + 0.04 * fbm(p, 1.5, 2, 71.0)
    rough += 0.20 * scuff + 0.12 * scr + 0.10 * grass
    rough = rough + (0.88 - rough) * dirt * 0.85
    ao = (1 - 0.62 * np.exp(-ad / 1.3)) * (1 - 0.14 * crease)

    if i == VALVE_PANEL:                             # flush rubber valve with a needle hole
        rv = np.linalg.norm(xy, axis=-1) * EDGE
        rubber, hole = smooth(4.3, 4.0, rv), smooth(1.0, 0.7, rv)
        ring = np.exp(-((rv - 4.15) / 0.28) ** 2)
        h = h * (1 - rubber) + 0.22 * rubber * np.sqrt(np.clip(1 - (rv / 5) ** 2, 0, 1)) - 0.4 * ring - 0.9 * hole
        col = mix(mix(col, (0.022, 0.022, 0.022), rubber), (0.004, 0.004, 0.004), hole)
        rough = rough * (1 - rubber) + 0.62 * rubber
        ao = ao * (1 - 0.5 * ring) * (1 - 0.9 * hole)

    mm = px * EDGE * q["d"] / CIRC * 1.04            # mean surface texel size in mm
    gyh, gxh = np.gradient(h, mm)
    nrm = unit(np.stack([-gxh, -gyh, np.ones_like(h)], -1))  # OpenGL, +Y up
    c = slice(1, -1)
    return i, x0 + 1, y0 + 1, [m[c, c] for m in (col, rough, nrm, ao, h)]


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    A = [np.full((SIZE, SIZE, 3), 0.1, np.float32), np.full((SIZE, SIZE), 0.6, np.float32),
         np.broadcast_to(np.array([0, 0, 1], np.float32), (SIZE, SIZE, 3)).copy(),
         np.ones((SIZE, SIZE), np.float32), np.zeros((SIZE, SIZE), np.float32)]
    with get_context("fork").Pool(4) as pool:
        for i, x, y, maps in pool.imap_unordered(cell, range(32)):
            for a, m in zip(A, maps):
                h, w = min(m.shape[0], SIZE - y), min(m.shape[1], SIZE - x)
                a[y:y + h, x:x + w] = m[:h, :w]
    dither = np.random.default_rng(1).uniform(-0.5, 0.5, (SIZE, SIZE))

    def save(name, a):                               # arrays are bottom-up like UV space
        dd = dither[..., None] if a.ndim == 3 else dither
        Image.fromarray(np.clip(a * 255 + 0.5 + dd, 0, 255).astype(np.uint8)[::-1]).save(
            out / f"football_{name}.png", compress_level=4)

    col, rough, nrm, ao, h = A
    save("basecolor", srgb(col))
    save("roughness", np.clip(rough, 0.08, 1))
    save("normal_gl", nrm * 0.5 + 0.5)
    save("ao", ao)
    save("metallic", np.zeros_like(ao))
    save("orm", np.stack([ao, np.clip(rough, 0.08, 1), np.zeros_like(ao)], -1))
    lo, hi = h.min(), h.max()
    Image.fromarray(((h - lo) / (hi - lo) * 65535).astype(np.uint16)[::-1]).save(out / "football_height16.png")
    print(f"textures {SIZE}px height range mm {lo:.3f} {hi:.3f}")


if __name__ == "__main__":
    main()
