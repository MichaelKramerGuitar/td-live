"""Heroes mode, look 2 (offline prototype): Calabi-Yau cross-sections lit along a hero's outline.

Andrew J. Hanson's picture of the quintic's 2D cross-section: the complex surface z1^n + z2^n = 1 in C^2, built
from n x n patches (k1, k2), each patch parameterised by z = x + iy, x in [-1, 1], y in [0, pi/2]:
    z1 = exp(2 pi i k1 / n) cosh(z) ^ (2/n)
    z2 = exp(2 pi i k2 / n) (-i sinh(z)) ^ (2/n)
projected to 3D as (Re z1, Re z2, cos(a) Im z1 + sin(a) Im z2). The angle a turns the hidden dimensions into view.

Physics' picture is a tiny Calabi-Yau curled up at every point of space; here it's at every point of the hero's
outline. The key area's relation to home picks n (the same five roles as the galaxy's attractors, tools/attractors):
home 5 (the famous quintic), major-third cohort 3, minor-third cohort 4, near 2, far 6. Tension turns a.
"""
import numpy as np

N_FOR_ROLE = {'home': 5, 'major_third': 3, 'minor_third': 4, 'near': 2, 'far': 6}


def n_for(home, local, table=None):
    import attractors
    return (table or N_FOR_ROLE)[attractors.role_of_key(home, local)]


def surface(n, res=16, a=np.pi / 4, xr=1.0):
    """-> (P (M, 3) points, patch (M,) patch index), centred, longest half-extent 1."""
    x = np.linspace(-xr, xr, res); y = np.linspace(0, np.pi / 2, res)
    X, Y = np.meshgrid(x, y); z = (X + 1j * Y).ravel()
    c = np.power(np.cosh(z), 2.0 / n); s = np.power(-1j * np.sinh(z), 2.0 / n)
    pts, pid = [], []
    for k1 in range(n):
        for k2 in range(n):
            z1 = np.exp(2j * np.pi * k1 / n) * c
            z2 = np.exp(2j * np.pi * k2 / n) * s
            pts.append(np.stack([z1.real, z2.real, np.cos(a) * z1.imag + np.sin(a) * z2.imag], 1))
            pid.append(np.full(len(z), k1 * n + k2))
    P = np.vstack(pts); P -= P.mean(0)
    return P / np.abs(P).max(), np.concatenate(pid)


def rotate(P, yaw, pitch):
    cy, sy, cp, sp = np.cos(yaw), np.sin(yaw), np.cos(pitch), np.sin(pitch)
    R = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    return P @ R.T


def _tint(acc, colour, energy):
    acc = np.log1p(acc) / np.log1p(acc.max() + 1e-9)
    glow = acc ** (1.3 - 0.5 * energy)
    base = np.array([int(colour[i:i + 2], 16) for i in (1, 3, 5)]) / 255.0
    lit = base / max(base.max(), 1e-6)
    rgb = glow[..., None] * lit + (glow[..., None] ** 3) * (1 - lit) * 0.85
    return np.clip(rgb * (0.75 + 0.5 * energy), 0, 1)


def render_surface(n, colour='#5B2C3C', size=400, tension=0.3, yaw=0.6, pitch=0.5):
    """One big surface on its own (to judge the shapes and the mapping)."""
    P, _ = surface(n, res=60, a=np.pi / 4 + tension * np.pi / 2)
    Q = rotate(P, yaw, pitch)
    depth = (Q[:, 2] - Q[:, 2].min()) / np.ptp(Q[:, 2])
    ix = ((Q[:, 0] * 0.45 + 0.5) * (size - 1)).astype(int); iy = ((0.5 - Q[:, 1] * 0.45) * (size - 1)).astype(int)
    acc = np.bincount(iy * size + ix, weights=0.35 + 0.65 * depth, minlength=size * size).reshape(size, size)
    return _tint(acc, colour, 0.5)


def render(points, weight, size, n=5, tension=0.3, energy=0.3, colour='#5B2C3C', width=900, seed=3, spacing=0.035,
           kind=None):
    """The outline lit by Calabi-Yau surfaces: a faint line of light on every outline point, and a chain of larger
    surfaces about `spacing` apart along it (big enough to read their shape). energy 0..1 grows them; tension turns
    the hidden dimensions (the projection angle) and tilts them. -> float RGB (H, W, 3)."""
    W = width; H = int(round(width * size[1] / size[0]))
    rng = np.random.default_rng(seed)
    pts = np.asarray(points); wts = np.asarray(weight)
    homes = []                                       # greedy thinning: keep points at least `spacing` apart
    order = rng.permutation(len(pts)) if kind is None else np.nonzero(np.asarray(kind) == 0)[0]  # silhouette only:
    for i in order:                                  # the inner features (eye, ear, beard) stay a fine line
        if all(np.hypot(*(pts[i] - pts[j])) >= spacing for j in homes[-400:]):
            homes.append(i)
    P, _ = surface(n, res=16, a=np.pi / 4 + tension * np.pi / 2)
    r = spacing * (0.55 + 0.6 * energy)
    xs, ys, ws = [pts[:, 0]], [pts[:, 1]], [wts * (6.0 if kind is None else np.where(np.asarray(kind) == 1, 14.0, 6.0))]
    for i in homes:
        Q = rotate(P, 0.5 + tension * 1.2 + rng.normal(0, 0.3), 0.4 + rng.normal(0, 0.3))
        depth = (Q[:, 2] + 1) * 0.5
        rr = r * wts[i] * (0.8 + 0.4 * rng.random())
        xs.append(pts[i, 0] + rr * Q[:, 0]); ys.append(pts[i, 1] - rr * Q[:, 1])
        ws.append(wts[i] * (0.25 + 0.75 * depth))
    px = np.concatenate(xs); py = np.concatenate(ys); pw = np.concatenate(ws)
    ix = (px / size[0] * (W - 1)).astype(int); iy = (py / size[1] * (H - 1)).astype(int)
    ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
    acc = np.bincount(iy[ok] * W + ix[ok], weights=pw[ok], minlength=H * W)
    out = _tint(acc.reshape(H, W), colour, energy)
    if kind is not None:                             # the inner features as their own soft line (own brightness)
        f = np.asarray(kind) == 1
        fx = (pts[f, 0] / size[0] * (W - 1)).astype(int); fy = (pts[f, 1] / size[1] * (H - 1)).astype(int)
        line = np.zeros((H, W), np.float32)
        okf = (fx >= 0) & (fx < W) & (fy >= 0) & (fy < H)
        np.add.at(line, (fy[okf], fx[okf]), 1.0)
        import cv2
        line = cv2.GaussianBlur(line, (0, 0), max(0.6, W / 900))
        line = np.clip(line / (np.percentile(line[line > 0], 90) + 1e-9), 0, 1) * 0.6
        base = np.array([int(colour[i:i + 2], 16) for i in (1, 3, 5)]) / 255.0
        lit = base / max(base.max(), 1e-6) * 0.8 + 0.2              # the key's hue, a touch lifted
        out = np.maximum(out, line[..., None] * lit)
    return out
