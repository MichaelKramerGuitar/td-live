"""Heroes mode, the live scene (pure numpy, no TouchDesigner): a hero's outline lit by a shape that follows the harmony.

Two looks, one idea (every outline point is a home; the shape supplies the light around it):
  attractor  - every home carries a short stretch of the key role's attractor orbit (tools/attractors.ROLES), and
               the stretch slides along the orbit, so light flows. Quiet: a crisp line; louder: filaments.
  calabiyau  - a chain of Calabi-Yau cross-sections along the silhouette (tools/calabi_yau, n by key role), slowly
               turning; tension turns the hidden dimensions into view; the inner features stay a fine line.
A key change MORPHS the shape: every shape is M points, so the old one blends into the new over `morph` seconds
(0 = switch on the chord). Output: two accumulation images (light, line) for draw.frag to tone-map and tint.
"""
import math

import numpy as np

import attractors as at
import calabi_yau as cy

M = 2048                                    # points per shape (every shape, so any two can blend)
LOOKS = ('attractor', 'calabiyau')
_CACHE = {}


def resample(P, m=M):
    return P[np.linspace(0, len(P) - 1, m).round().astype(int)]


def shape(look, role, tension=0.0):
    """(M, 3) points, about unit radius. Attractor: one ordered orbit (so a slice is a stretch of path)."""
    if look == 'attractor':
        key = ('attractor', role)
        if key not in _CACHE:
            name = at.ROLES[role]
            c, R, _ = at.norm(name)
            S = (at._SEEDS[name] - c) / R
            _CACHE[key] = resample(S[:2 * M], M)
        return _CACHE[key]
    n = cy.N_FOR_ROLE[role]
    res = int(math.ceil(math.sqrt(M) / n)) + 1
    P, _ = cy.surface(n, res=res, a=math.pi / 4 + tension * math.pi / 2)
    return resample(P, M)


def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


class Morph:
    """Blends from the shape that was showing to the current target over `seconds`."""

    def __init__(self):
        self.target = None                   # (look, role)
        self.frm = None                      # frozen points we're leaving
        self.t0 = 0.0
        self.dur = 0.0
        self.last = None                     # what was drawn last frame

    def __call__(self, look, role, tension, now, seconds):
        tgt = (look, role)
        S = shape(look, role, tension)
        if self.target is None:
            self.target, self.last = tgt, S
            return S, 1.0
        if tgt[0] != self.target[0]:                     # a new LOOK: switch (the two looks place points differently)
            self.target, self.frm = tgt, None
        elif tgt != self.target:
            self.frm = self.last if self.last is not None else S
            self.target, self.t0, self.dur = tgt, now, max(0.0, seconds)
        u = 1.0 if self.frm is None or self.dur <= 0 else smooth((now - self.t0) / self.dur)
        out = S if u >= 1.0 else self.frm * (1 - u) + S * u
        if u >= 1.0:
            self.frm = None
        self.last = out
        return out, u


def _rot(yaw, pitch):
    cy_, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    return np.array([[cy_, 0, sy], [0, 1, 0], [-sy, 0, cy_]]) @ np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])


class Scene:
    def __init__(self, outline, spacing=0.035, seed=3, snippet=48):
        self.pts = np.asarray(outline['points'], np.float64)
        self.w = np.asarray(outline['weight'], np.float64)
        self.kind = np.asarray(outline['kind'])
        self.size = outline['size']
        self.spacing, self.L = spacing, snippet
        rng = np.random.default_rng(seed)
        N = len(self.pts)
        self.ang = rng.uniform(0, 2 * math.pi, N)                 # attractor look: every home
        self.radj = 0.6 + 0.8 * rng.random(N)
        self.off = rng.integers(0, M, N)
        chain = []                                                 # Calabi-Yau look: a chain along the silhouette
        for i in np.nonzero(self.kind == 0)[0]:
            if all(np.hypot(*(self.pts[i] - self.pts[j])) >= spacing for j in chain[-400:]):
                chain.append(i)
        self.chain = np.array(chain, int)
        self.jit = np.stack([_rot(rng.normal(0, 0.3), rng.normal(0, 0.3)) for _ in chain]) if chain else np.zeros((0, 3, 3))
        self.cj = 0.8 + 0.4 * rng.random(len(chain))

    def placement(self, W, H, fill=0.92):
        """Outline units -> pixels: fit inside the frame (16:9 or 9:16), centred."""
        s = fill * min(H / self.size[1], W / self.size[0])
        return s, (W - self.size[0] * s) / 2.0, (H - self.size[1] * s) / 2.0

    def splat(self, look, S, energy, tension, t, phase, W, H):
        """-> (light (H, W), line (H, W)) float32, row 0 at the TOP (y down)."""
        s, x0, y0 = self.placement(W, H)
        energy = min(1.0, max(0.0, energy))
        R = _rot(0.5 + tension * 1.2 + 0.12 * t, 0.4 + 0.25 * math.sin(0.07 * t))
        if look == 'attractor':
            idx = (self.off[:, None] + int(phase) + np.arange(self.L)[None, :]) % len(S)
            P = S[idx] @ R.T                                       # (N, L, 3)
            c, sn = np.cos(self.ang)[:, None], np.sin(self.ang)[:, None]
            r = ((0.004 + 0.022 * energy ** 1.5) * self.w * self.radj)[:, None]
            px = self.pts[:, :1] + r * (c * P[..., 0] - sn * P[..., 1])
            py = self.pts[:, 1:] + r * (sn * P[..., 0] + c * P[..., 1])
            pw = self.w[:, None] * (0.35 + 0.65 * (P[..., 2] + 1) * 0.5)
            line_x, line_y, line_w = self.pts[:0, 0], self.pts[:0, 1], self.w[:0]
        else:
            Q = np.einsum('hij,mj->hmi', self.jit, S @ R.T)         # (Hc, M, 3)
            r = (self.spacing * (0.55 + 0.6 * energy) * self.w[self.chain] * self.cj)[:, None]
            hp = self.pts[self.chain]
            px = hp[:, :1] + r * Q[..., 0]
            py = hp[:, 1:] - r * Q[..., 1]
            pw = self.w[self.chain][:, None] * (0.25 + 0.75 * (np.clip(Q[..., 2], -1, 1) + 1) * 0.5)
            line_x, line_y = self.pts[:, 0], self.pts[:, 1]
            line_w = np.where(self.kind == 1, 1.0, 0.35)
        return self._acc(px, py, pw, s, x0, y0, W, H), self._acc(line_x, line_y, line_w, s, x0, y0, W, H)

    @staticmethod
    def _acc(px, py, pw, s, x0, y0, W, H):
        ix = (np.ravel(px) * s + x0).astype(np.int64)
        iy = (np.ravel(py) * s + y0).astype(np.int64)
        ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
        a = np.bincount(iy[ok] * W + ix[ok], weights=np.ravel(pw)[ok], minlength=W * H)
        return a.reshape(H, W).astype(np.float32)
