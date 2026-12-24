"""Shared maths for a 32-panel football (truncated icosahedron). Units: mm unless noted."""
import numpy as np

R = 110.0                                   # size-5 ball radius
D5 = 0.5 * np.sqrt((125 + 41 * 5**0.5) / 10)  # pentagon plane distance, edge = 1
D6 = 0.5 * np.sqrt(1.5 * (7 + 3 * 5**0.5))    # hexagon plane distance, edge = 1
CIRC = 2.4780186590676156
EDGE = R / CIRC                             # panel edge length in mm
GRID = 6                                    # 6 x 6 UV atlas, 32 cells used
FILL = 0.94                                 # hexagon diameter / cell size


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def panels():
    """List of dicts: c (centre dir), e1, e2 (tangent frame, right handed), n, d, corners (2D)."""
    p = (1 + 5**0.5) / 2
    ico = unit(np.array([v for a in (-1, 1) for b in (-p, p)
                         for v in ((0, a, b), (a, b, 0), (b, 0, a))], float))
    g = ico @ ico.T
    near = g > 0.4
    np.fill_diagonal(near, False)
    faces = [unit(ico[i] + ico[j] + ico[k]) for i in range(12) for j in range(i + 1, 12)
             for k in range(j + 1, 12) if near[i, j] and near[j, k] and near[i, k]]
    verts = np.array([(2 * ico[i] + ico[j]) / 3 for i in range(12) for j in range(12) if near[i, j]])
    verts = unit(verts) * CIRC
    out = []
    for c, n, d in [(c, 5, D5) for c in ico] + [(c, 6, D6) for c in faces]:
        idx = np.argsort(-(verts @ c))[:n]
        assert np.allclose(verts[idx] @ c, d, atol=1e-6)
        e1 = unit(verts[idx[0]] - c * d)
        e2 = np.cross(c, e1)
        ang = np.arctan2(verts[idx] @ e2, verts[idx] @ e1)
        o = idx[np.argsort(ang)]
        out.append(dict(c=c, e1=e1, e2=e2, n=n, d=d,
                        corners=np.stack([verts[o] @ e1, verts[o] @ e2], -1)))
    assert len(out) == 32
    cs, ds = np.array([q["c"] for q in out]), np.array([q["d"] for q in out])
    for i, q in enumerate(out):
        nb = np.argsort(-(cs @ q["c"]))[1:7]
        q["nb_plane"] = unit(q["c"] / q["d"] - cs[nb] / ds[nb, None])
        q["nb_axis"] = unit(np.cross(np.broadcast_to(q["c"], (6, 3)), cs[nb]))
    return out


def to_sphere(q, xy):
    """Panel-plane coordinates (edge = 1) to unit sphere directions."""
    return unit(q["c"] * q["d"] + xy[..., :1] * q["e1"] + xy[..., 1:] * q["e2"])


def edge_distance(q, p):
    """Signed distance to the closest seam and symmetric coordinate along it, in mm."""
    a = np.arcsin(np.clip(p @ q["nb_plane"].T, -1, 1)) * R
    k = a.argmin(-1)
    s = np.arcsin(np.clip(np.einsum("...i,...i", p, q["nb_axis"][k]), -1, 1)) * R
    return np.take_along_axis(a, k[..., None], -1)[..., 0], s


def uv(i, xy):
    cell = np.array([i % GRID, i // GRID])
    return (cell + 0.5 + xy * FILL / 2) / GRID


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def macro_height(d):
    """Inflated panel shoulder that rolls into the seam. Real geometry, not in the normal map."""
    x = np.clip(np.abs(d) / 3.6, 0, 1)
    return -1.7 * (1 - np.sqrt(1 - (1 - x) ** 2)) + 0.55 * smooth(0, 20, np.abs(d))
