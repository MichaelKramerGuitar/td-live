"""Heroes mode, the live scene (pure numpy, no TouchDesigner). Two layers:

  portrait  the hero's edges, kept simple: points or lines (silhouette + inner features), drawn once and cached.
  shape     one large form floating over the portrait, following the harmony: the key role's attractor orbit
            (tools/attractors.ROLES) or its Calabi-Yau cross-section (tools/calabi_yau, n by key role). It turns
            slowly; tension turns the hidden dimensions into view; energy breathes it.
  melody    every note you play sends a comet of light through the shape, in the note's palette colour: where it
            starts follows the register (low notes low in the shape's path, high notes high), how bright and how
            long it lives follow how hard you played. So the shape is lit by your line, not just by loudness.
            The same note also runs a comet around the portrait's silhouette (`seep`), and (in draw.frag) the
            portrait's lines take on the colour of any comet passing near them: one melody through both layers.
A key change MORPHS the shape: every shape is M points, so the old one blends into the new over `morph` seconds
(0 = switch on the chord). A new look switches.
"""
import math

import numpy as np

import attractors as at
import calabi_yau as cy

M = 6144                                    # points per shape (every shape, so any two can blend)
LOOKS = ('attractor', 'calabiyau')
EDGES = ('points', 'lines')
_CACHE = {}


def resample(P, m=M):
    return P[np.linspace(0, len(P) - 1, m).round().astype(int)]


def shape(look, role, tension=0.0):
    """(M, 3) points, about unit radius, in path order (a comet runs along consecutive points)."""
    if look == 'attractor':
        key = ('attractor', role)
        if key not in _CACHE:
            name = at.ROLES[role]
            c, R, _ = at.norm(name)
            _CACHE[key] = resample((at._SEEDS[name] - c) / R, M)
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
        self.frm = None
        self.t0 = 0.0
        self.dur = 0.0
        self.last = None

    def __call__(self, look, role, tension, now, seconds):
        tgt = (look, role)
        S = shape(look, role, tension)
        if self.target is None:
            self.target, self.last = tgt, S
            return S, 1.0
        if tgt[0] != self.target[0]:                     # a new LOOK: switch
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


class Note:
    """A comet of light through the shape: one per note you play."""
    __slots__ = ('t0', 'rgb', 'start', 'level', 'life')

    def __init__(self, t0, rgb, midi, level):
        self.t0, self.rgb, self.level = t0, tuple(rgb), max(0.05, min(1.0, level))
        reg = min(1.0, max(0.0, (midi - 40.0) / 48.0))          # low E .. 4 octaves up
        self.start = int(reg * (M - 1))
        self.life = 0.9 + 2.2 * self.level


class Scene:
    def __init__(self, outline):
        self.o = outline
        self.pts = np.asarray(outline['points'], np.float64)
        self.kind = np.asarray(outline['kind'])
        self.size = outline['size']
        self.contour = self.pts[self.kind == 0]                        # the silhouette, in order
        self._portrait = {}

    def placement(self, W, H, fill=0.92):
        """Outline units -> pixels: fit inside the frame (16:9 or 9:16), centred."""
        s = fill * min(H / self.size[1], W / self.size[0])
        return s, (W - self.size[0] * s) / 2.0, (H - self.size[1] * s) / 2.0

    def portrait(self, style, W, H):
        """The edges, (H, W) float32 in 0..1, row 0 at the TOP. Points: the sampled outline; lines: the silhouette
        as one closed line and the inner edges as drawn lines. Cached per size and style."""
        key = (style, W, H)
        if key not in self._portrait:
            import cv2
            s, x0, y0 = self.placement(W, H)
            img = np.zeros((H, W), np.float32)
            if style == 'lines':
                c = self.pts[self.kind == 0]
                poly = np.round(np.stack([c[:, 0] * s + x0, c[:, 1] * s + y0], 1) * 4).astype(np.int32)
                cv2.polylines(img, [poly], True, 1.0, 1, cv2.LINE_AA, shift=2)
                e = self.o['edges']
                k = s * self.o['scale']                      # edge-image pixels -> frame pixels
                e2 = cv2.resize(e, (max(1, int(round(e.shape[1] * k))), max(1, int(round(e.shape[0] * k)))),
                                interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
                ex, ey = int(round(x0)), int(round(y0))
                h2, w2 = min(e2.shape[0], H - ey), min(e2.shape[1], W - ex)
                if h2 > 0 and w2 > 0:
                    img[ey:ey + h2, ex:ex + w2] = np.maximum(img[ey:ey + h2, ex:ex + w2],
                                                             np.clip(e2[:h2, :w2] * 2.2, 0, 1) * 0.7)
            else:
                ix = (self.pts[:, 0] * s + x0).astype(int); iy = (self.pts[:, 1] * s + y0).astype(int)
                ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
                img[iy[ok], ix[ok]] = np.where(self.kind[ok] == 0, 1.0, 0.7)
                img = cv2.GaussianBlur(img, (0, 0), 0.6) * 2.0
            self._portrait[key] = np.clip(img, 0, 1)
        return self._portrait[key]

    def frame(self, S, energy, tension, t, notes, W, H, size=0.8, seep=0.7):
        """-> (shape light (H, W), notes rgb (H, W, 3)), float32, row 0 at the TOP."""
        s, x0, y0 = self.placement(W, H)
        cx, cy_ = x0 + self.size[0] * s / 2.0, y0 + self.size[1] * s / 2.0
        energy = min(1.0, max(0.0, energy))
        rad = size * 0.5 * min(W, H) * (1.0 + 0.06 * energy)
        R = _rot(0.5 + tension * 1.2 + 0.09 * t, 0.35 + 0.2 * math.sin(0.05 * t))
        Q = S @ R.T
        px = cx + rad * Q[:, 0]; py = cy_ - rad * Q[:, 1]
        depth = (np.clip(Q[:, 2], -1, 1) + 1) * 0.5
        maxlen = 0.12 * rad
        X, Y, Wd = self._curve(px, py, 0.3 + 0.7 * depth, 5, maxlen)
        light = self._acc(X, Y, Wd, W, H)
        # the melody: comets along the shape's path, in each note's colour
        xs, ys, ws, cols = [], [], [], []
        for nt in notes:
            age = t - nt.t0
            if age < 0 or age > nt.life:
                continue
            fade = (1.0 - age / nt.life) ** 1.6
            L = int(40 + 160 * nt.level)
            head = nt.start + int(age * (500 + 900 * nt.level))
            idx = (head - np.arange(L)) % M
            tail = np.linspace(1.0, 0.0, L) ** 1.5
            X, Y, Wd = self._curve(px[idx], py[idx], fade * nt.level * tail * (0.5 + 0.5 * depth[idx]), 6, maxlen)
            xs.append(X); ys.append(Y); ws.append(Wd)
            cols.append(np.repeat([nt.rgb], len(X), 0))
        if seep > 0 and len(self.contour):                             # ... and around the silhouette
            cx_, cy2 = self.contour[:, 0] * s + x0, self.contour[:, 1] * s + y0
            nc = len(self.contour)
            for nt in notes:
                age = t - nt.t0
                if age < 0 or age > nt.life:
                    continue
                fade = (1.0 - age / nt.life) ** 1.6
                L = int(nc * (0.04 + 0.08 * nt.level))
                head = int(nt.start / M * nc) + int(age * nc * (0.18 + 0.3 * nt.level))
                idx = (head - np.arange(L)) % nc
                tail = np.linspace(1.0, 0.0, L) ** 1.3
                X, Y, Wd = self._curve(cx_[idx], cy2[idx], fade * nt.level * tail * 1.4 * seep, 4, 0.1 * min(W, H))
                xs.append(X); ys.append(Y); ws.append(Wd)
                cols.append(np.repeat([nt.rgb], len(X), 0))
        rgb = np.zeros((H, W, 3), np.float32)
        if xs:
            X, Y, Wt, C = np.concatenate(xs), np.concatenate(ys), np.concatenate(ws), np.concatenate(cols)
            for ch in range(3):
                rgb[..., ch] = self._acc(X, Y, Wt * C[:, ch], W, H)
        return light, rgb

    @staticmethod
    def _curve(px, py, w, k, maxlen, closed=False):
        """Fill in k points between consecutive points of a path (skipping jumps longer than maxlen pixels), so
        a path of points draws as a continuous curve."""
        x2 = np.append(px[1:], px[:1]) if closed else px[1:]
        y2 = np.append(py[1:], py[:1]) if closed else py[1:]
        x1, y1 = px[:len(x2)], py[:len(x2)]
        w1 = np.asarray(w)[:len(x2)] if np.ndim(w) else np.full(len(x2), float(w))
        ok = np.hypot(x2 - x1, y2 - y1) < maxlen
        f = np.linspace(0, 1, k, endpoint=False)[None, :]
        X = (x1[ok, None] + (x2 - x1)[ok, None] * f).ravel()
        Y = (y1[ok, None] + (y2 - y1)[ok, None] * f).ravel()
        return X, Y, np.repeat(w1[ok], k)

    @staticmethod
    def _acc(px, py, pw, W, H):
        ix = np.ravel(px).astype(np.int64)
        iy = np.ravel(py).astype(np.int64)
        pw = np.broadcast_to(np.asarray(pw, np.float64), np.shape(px)).ravel()
        ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
        a = np.bincount(iy[ok] * W + ix[ok], weights=pw[ok], minlength=W * H)
        return a.reshape(H, W).astype(np.float32)
