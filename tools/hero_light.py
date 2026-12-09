"""Heroes mode, look 1 (offline prototype): chaos attractors lit along a hero's outline.

Every outline point is a home. Around each home runs a short orbit of a Peter de Jong attractor (the same family
as the galaxy skeleton): quiet playing keeps the orbits tight, so the portrait reads as a crisp line of light;
louder / denser playing widens them and the line blooms into filaments. The attractor's own parameters drift with
the harmony (a, b, c, d), so a chord change re-shapes every orbit at once. Light is accumulated additively and
tinted with the key's colour from synesthesia/palette.yaml (the root dominates), brightening toward white where
it's densest.
"""
import numpy as np

DEJONG = (1.641, 1.902, 0.316, 1.525)


def dejong_orbit(n, a, b, c, d, seed=0.1):
    x = np.empty(n); y = np.empty(n)
    px, py = seed, -seed
    for i in range(n):
        px, py = np.sin(a * py) - np.cos(b * px), np.sin(c * px) - np.cos(d * py)
        x[i] = px; y[i] = py
    return x / 2.0, y / 2.0                                    # roughly within [-1, 1]


def render(points, weight, size, energy=0.3, params=DEJONG, colour='#5B2C3C', width=900, orbit=160, seed=3):
    """-> float RGB image (H, W, 3) in [0, 1]. energy 0..1: how hard the playing is (orbit radius, brightness)."""
    W = width; H = int(round(width * size[1] / size[0]))
    rng = np.random.default_rng(seed)
    ox, oy = dejong_orbit(orbit * 8, *params)
    acc = np.zeros((H, W))
    r = (0.004 + 0.022 * energy ** 1.5)                         # orbit radius, in outline units
    for (hx, hy), w in zip(points, weight):
        k = rng.integers(0, len(ox) - orbit)                    # each home starts somewhere else on the orbit
        rot = rng.uniform(0, 2 * np.pi); c, s = np.cos(rot), np.sin(rot)
        x = ox[k:k + orbit]; y = oy[k:k + orbit]
        rr = r * w * (0.6 + 0.8 * rng.random())
        px = hx + rr * (c * x - s * y); py = hy + rr * (s * x + c * y)
        ix = (px / size[0] * (W - 1)).astype(int); iy = (py / size[1] * (H - 1)).astype(int)
        ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
        np.add.at(acc, (iy[ok], ix[ok]), w)
    acc = np.log1p(acc) / np.log1p(acc.max() + 1e-9)
    glow = acc ** (1.4 - 0.6 * energy)
    base = np.array([int(colour[i:i + 2], 16) for i in (1, 3, 5)]) / 255.0
    lit = base / max(base.max(), 1e-6)                          # the hue at full brightness
    rgb = glow[..., None] * lit[None, None, :] + (glow[..., None] ** 3) * (1 - lit)[None, None, :] * 0.85
    return np.clip(rgb * (0.75 + 0.5 * energy), 0, 1)
