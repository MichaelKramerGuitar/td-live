"""Offline prototype of Recitation mode, shape "guitar": the text climbs the strings of a 3D Loog Mini and the
headstock blooms. Stills: the camera following the words up the neck, the pull-back with the bloom, and one
syllable's life (attack / sustain / release). python scripts/proto_guitar.py [recitation id] -> out/*.png"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import chartlib  # noqa: E402
import recitation as rc  # noqa: E402
from proto_recitation import font, hexrgb, measure, mix, STRESS  # noqa: E402

W, H = 540, 960
BG = (6, 7, 11, 255)


# ---------------------------------------------------------------- the guitar as 2D outlines in its own plane (mm)
def body_outline(g):
    """A small acoustic, as the smooth union of a lower and an upper bout (circles), x from the bridge."""
    x0, x1 = g['body_start'], g['neck_joint'] + 6
    span = x1 - x0
    bouts = [(x0 + 0.36 * span, g['width'] / 2), (x0 + 0.80 * span, g['width'] / 2 * 0.80)]
    pts = []
    for k in range(161):
        x = x0 + span * k / 160
        hs = [math.sqrt(max(0.0, r * r - (x - c) ** 2)) for c, r in bouts]
        k_ = 0.06                                       # smooth max: a gentle waist between the bouts
        h = k_ * math.log(sum(math.exp(v / (g['width'] * k_)) for v in hs)) * g['width'] if any(hs) else 0.0
        h = max(0.0, min(h, g['width'] / 2)) * (1 - 0.06 * math.exp(-((x - (x0 + 0.60 * span)) / 18) ** 2))
        pts.append((x, h))
    return [(x, y) for x, y in pts] + [(x, -y) for x, y in reversed(pts)]


def circle(cx, cy, r, n=48):
    return [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


# ---------------------------------------------------------------- camera
class Cam:
    """The guitar lies in its plane (x along the neck, y across), turned by `turn` degrees in the frame, seen by
    a perspective camera tilted `tilt` degrees off straight-down, framed on `region` (x0, y0, x1, y1 in mm)."""

    def __init__(self, turn=48.0, tilt=28.0, dist=900.0, focus=(200.0, 0.0), region=None, zoom_pad=1.12):
        self.turn, self.tilt, self.dist, self.focus = math.radians(turn), math.radians(tilt), dist, focus
        self._fit = None
        self.region = region
        self.pad = zoom_pad

    def world(self, x, y, z=0.0):
        c, s = math.cos(self.turn), math.sin(self.turn)
        fx, fy = self.focus
        X, Y = (x - fx) * c - (y - fy) * s, (x - fx) * s + (y - fy) * c
        return X, Y, z

    def raw(self, x, y, z=0.0):
        X, Y, Z = self.world(x, y, z)
        # tilt about the frame's horizontal axis: the top of the frame (headstock side) comes nearer
        ct, st = math.cos(self.tilt), math.sin(self.tilt)
        Yc, Zc = Y * ct - Z * st, Y * st + Z * ct
        depth = self.dist - Zc + Yc * 0.0 + (-Y * st)        # nearer at the top of the frame
        f = self.dist / max(depth, 50.0)
        return X * f, Yc * f

    def fit(self, pts):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
        sc = min(W / ((max(xs) - min(xs)) * self.pad), H / ((max(ys) - min(ys)) * self.pad))
        self._fit = (cx, cy, sc)

    def P(self, x, y, z=0.0):
        u, v = self.raw(x, y, z)
        cx, cy, sc = self._fit
        return W / 2 + (u - cx) * sc, H / 2 - (v - cy) * sc


def perspective_coeffs(dst, src):
    """PIL PERSPECTIVE coefficients mapping output (dst) points to input (src) points."""
    A, b = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); b.append(v)
    return np.linalg.solve(np.array(A, float), np.array(b, float)).tolist()


def text_on(img, cam, s, text, colour, alpha, stressed, lift=0.0, scale=1.0, z=1.0):
    """Lay a syllable flat on the guitar: its box (xa..xb along the string, y..y+h across) in perspective."""
    px = 120
    f = font(px * (STRESS if stressed else 1.0), stressed)
    tw = int(f.getlength(text)) + 8
    th = int(px * (STRESS if stressed else 1.0) * 1.25) + 8
    t = Image.new('RGBA', (tw, th), (0, 0, 0, 0))
    dt = ImageDraw.Draw(t)
    for ox, oy in ((-3, 3), (3, 3), (0, 5), (0, 0)):              # a soft dark rim: legible on the mint body
        dt.text((4 + ox, 2 + oy), text, font=f, fill=(4, 6, 8, int(150 * alpha)))
    dt.text((4, 2), text, font=f, fill=colour + (int(255 * alpha),))
    xa, xb, y0, h = s['xa'], s['xb'], s['y'] + lift, s['h']
    if scale != 1.0:
        cxm, cym = (xa + xb) / 2, y0 + h / 2
        xa, xb = cxm + (xa - cxm) * scale, cxm + (xb - cxm) * scale
        y0, h = cym + (y0 - cym) * scale, h * scale
    # the text's top edge is toward +y (across the guitar, the low string's side): upright in the frame
    dst = [cam.P(xa, y0 + h, z), cam.P(xb, y0 + h, z), cam.P(xb, y0, z), cam.P(xa, y0, z)]
    src = [(0, 0), (tw, 0), (tw, th), (0, th)]
    xs, ys = [p[0] for p in dst], [p[1] for p in dst]
    if max(xs) < 0 or min(xs) > W or max(ys) < 0 or min(ys) > H:
        return
    warped = t.transform((W, H), Image.PERSPECTIVE, perspective_coeffs(dst, src), Image.BICUBIC)
    img.alpha_composite(warped)


def draw_guitar(img, cam, g, mint, played_colours, vib=None, bloom=0.0):
    d = ImageDraw.Draw(img, 'RGBA')
    L = g['scale']
    poly = lambda pts, z=0.0: [cam.P(x, y, z) for x, y in pts]
    body = body_outline(g)
    d.polygon(poly(body), fill=mix(BG[:3], mint, 0.55) + (255,), outline=mint + (255,))
    # pickguard (white) under the soundhole, the soundhole, the bridge
    sh = (g['neck_joint'] - 40.0, 0.0)
    pg = [(sh[0] - 6 + 30 * math.cos(a), -44 + 15 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 30)]
    d.polygon(poly(pg), fill=(236, 240, 238, 200))          # the white pickguard, below the strings
    d.polygon(poly(circle(sh[0], sh[1], 26)), fill=(3, 4, 6, 255), outline=mint + (200,))
    d.polygon(poly([(-14, -34), (10, -34), (10, 34), (-14, 34)]), fill=mix(BG[:3], mint, 0.35) + (255,))
    # neck and headstock
    nw_j, nw_n = 46.0, 40.0
    neck = [(g['neck_joint'] - 4, nw_j / 2), (L, nw_n / 2), (L, -nw_n / 2), (g['neck_joint'] - 4, -nw_j / 2)]
    d.polygon(poly(neck), fill=mix(BG[:3], (232, 214, 170), 0.30) + (255,), outline=mint + (200,))   # maple
    hx = L + g['headstock']
    head = [(L, 24), (L + 12, 30), (hx, 34), (hx + 6, 26), (hx + 6, -22), (hx - 6, -26), (L + 10, -24), (L, -20)]
    d.polygon(poly(head), fill=mix(BG[:3], mint, 0.60) + (255,), outline=mint + (255,))
    # frets and dots
    for f in range(1, g['frets'] + 1):
        x = L - L / 2 ** (f / 12)
        x = L - x                                     # distance from the bridge: L / 2^(f/12)
        x = L / 2 ** (f / 12)
        if x < g['neck_joint'] - 4:
            continue
        w = nw_n + (nw_j - nw_n) * (L - x) / (L - g['neck_joint'])
        d.line([cam.P(x, w / 2, 0.5), cam.P(x, -w / 2, 0.5)], fill=(200, 205, 200, 150), width=1)
    for f in (3, 5, 7, 9, 12, 15):
        x = (L / 2 ** ((f - 1) / 12) + L / 2 ** (f / 12)) / 2
        if x > g['neck_joint']:
            r = 2.6
            q = cam.P(x, 0, 0.6)
            d.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=(240, 242, 240, 180))
    # tuners: 3-in-line white buttons on the top side; they light up in the bloom
    pegs = [(L + 22 + k * 22, 35) for k in range(g['tuners'])]
    for k, (x, y) in enumerate(pegs):
        c = played_colours[k * len(played_colours) // max(1, g['tuners'])] if (bloom > 0 and played_colours) else (235, 238, 236)
        q = cam.P(x, y, 2)
        r = 6 + 4 * bloom
        d.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=c + (255,))
    # strings (nut -> bridge), the sounding one vibrating
    for s in range(len(g['strings'])):
        pts = []
        for k in range(161):
            x = L * k / 160
            y = rc_string_y(g, s, x)
            if vib and vib[0] == s:
                amp = vib[1] * 4.0 * math.sin(math.pi * x / L)
                y += amp * math.sin(2 * math.pi * x / L * 9 + vib[2])
            pts.append(cam.P(x, y, 3.0))
        tip = pegs[s]
        pts.append(cam.P(tip[0], tip[1] - 12, 3.0))
        d.line(pts, fill=(225, 228, 222, 200 if not (vib and vib[0] == s) else 255), width=2 if vib and vib[0] == s else 1)
    # the bloom: a colour wheel opening around the headstock, petals in every colour played (lying on the guitar's
    # plane, so it's in perspective too)
    if bloom > 0 and played_colours:
        cx, cy = L + g['headstock'] * 0.5, 4.0
        n = len(played_colours)
        R = 78.0 * bloom
        for k, c in enumerate(played_colours):
            a = 2 * math.pi * k / n
            px, py = cx + math.cos(a) * R * 0.62, cy + math.sin(a) * R * 0.62
            pet = []
            for j in range(20):
                t = 2 * math.pi * j / 20
                u, v = math.cos(t) * R * 0.42, math.sin(t) * R * 0.13
                pet.append((px + u * math.cos(a) - v * math.sin(a), py + u * math.sin(a) + v * math.cos(a)))
            d.polygon([cam.P(x, y, 6) for x, y in pet], fill=c + (int(185 * bloom),))
        d.polygon([cam.P(x, y, 7) for x, y in circle(cx, cy, R * 0.16)], fill=(250, 240, 210, 235))


def rc_string_y(g, s, x):
    S = len(g['strings'])
    sp = g['spacing_bridge'] + (g['spacing_nut'] - g['spacing_bridge']) * x / g['scale']
    return ((S - 1) / 2.0 - s) * sp


def scene(r, lay, spoken, cols, region, life=None, bloom=0.0, ghost=0.0):
    """life: (syllable index, phase 'attack'|'sustain'|'release') for the newest syllable."""
    g = lay['guitar']
    img = Image.new('RGBA', (W, H), BG)
    cam = Cam(region=region)
    x0, y0, x1, y1 = region
    cam.fit([cam.raw(x, y) for x in (x0, x1) for y in (y0, y1)])
    pal = {k: hexrgb(v['start']) for k, v in chartlib.load_palette()['colors'].items()}
    mint = pal[g['colour']]
    played = []
    for c in cols[:spoken]:
        if c not in played:
            played.append(c)
    vib = None
    if life and life[1] in ('attack', 'sustain'):
        vib = (lay['syl'][life[0]]['string'], 1.0 if life[1] == 'attack' else 0.55, 1.3)
    draw_guitar(img, cam, g, mint, played, vib=vib, bloom=bloom)
    for a in r['atoms']:
        s = lay['syl'][a['i']]
        if a['i'] < spoken:
            c = cols[a['i']]
            alpha, scale, lift, tone = 1.0, 1.0, 0.0, 0.45
            if life and a['i'] == life[0]:
                if life[1] == 'attack':
                    alpha, scale, lift, tone = 1.0, 1.45, 3.0, 0.75
                elif life[1] == 'sustain':
                    alpha, scale, lift, tone = 1.0, 1.15, 1.5, 0.6
            if life and life[1] == 'attack' and a['i'] == life[0]:
                d = ImageDraw.Draw(img, 'RGBA')       # the attack's burst: a ring at the syllable's start
                q = cam.P(s['xa'] + (s['xb'] - s['xa']) * 0.5, s['y'] + s['h'] * 0.5, 2)
                R = 26
                d.ellipse((q[0] - R, q[1] - R, q[0] + R, q[1] + R), outline=c + (200,), width=3)
            text_on(img, cam, s, a['text'], mix(c, (255, 255, 255), tone), alpha, a['stress'], lift, scale, z=4.0)
        elif ghost:
            text_on(img, cam, s, a['text'], (255, 255, 255), ghost, a['stress'], z=4.0)
    return img


def main(rid='good_life'):
    r = rc.load(rid)
    lay = rc.guitar_layout(r['atoms'], measure)
    g = lay['guitar']
    pal = {k: hexrgb(v['start']) for k, v in chartlib.load_palette()['colors'].items()}
    line = ['C', 'Eb', 'G', 'Bb', 'D', 'F', 'Ab', 'C', 'Db', 'F', 'Ab', 'Gb', 'Bb', 'Db', 'E', 'G', 'B', 'D',
            'F#', 'A', 'C#', 'E', 'G', 'Bb', 'D', 'F', 'C']
    cols = [pal.get(line[i % len(line)], (200, 200, 200)) for i in range(len(r['atoms']))]
    ends = [a['i'] + 1 for a in r['atoms'] if a['phrase_end']]
    L = g['scale']
    whole = (g['body_start'] - 10, -g['width'] / 2 - 10, L + g['headstock'] + 90, g['width'] / 2 + 10)
    body = (-20, -60, 200, 60)
    neck = (150, -45, L + 20, 45)
    head = (240, -95, L + g['headstock'] + 90, 95)
    shots = [
        ('1_body', scene(r, lay, ends[0], cols, body)),                       # breath 1, close on the body
        ('2_body3', scene(r, lay, ends[2], cols, body)),                      # breaths 1-3 over the body
        ('3_neck', scene(r, lay, ends[4], cols, neck)),                       # climbing the neck
        ('4_head', scene(r, lay, len(r['atoms']), cols, head, bloom=1.0)),     # "gone." and the bloom
        ('5_whole', scene(r, lay, len(r['atoms']), cols, whole, bloom=1.0)),   # pull back
    ]
    out = os.path.join(ROOT, 'out')
    os.makedirs(out, exist_ok=True)
    sheet = Image.new('RGBA', (W * len(shots) + 8 * (len(shots) - 1), H), (30, 30, 30, 255))
    for k, (n, im) in enumerate(shots):
        sheet.paste(im, (k * (W + 8), 0))
    p1 = os.path.join(out, 'guitar_%s_sheet.png' % rid)
    sheet.convert('RGB').save(p1)
    # one syllable's life: "STRIVE" (attack, sustain, release), close up
    i = [a['i'] for a in r['atoms'] if a['said'] == 'strive'][0]
    s = lay['syl'][i]
    reg = (s['xa'] - 70, s['y'] - 40, s['xb'] + 70, s['y'] + 40)
    life = [scene(r, lay, i + 1, cols, reg, life=(i, ph)) for ph in ('attack', 'sustain', 'release')]
    strip = Image.new('RGBA', (W * 3 + 16, H), (30, 30, 30, 255))
    for k, im in enumerate(life):
        strip.paste(im, (k * (W + 8), 0))
    p2 = os.path.join(out, 'guitar_%s_asr.png' % rid)
    strip.convert('RGB').save(p2)
    print(p1)
    print(p2)


if __name__ == '__main__':
    main(*sys.argv[1:])
