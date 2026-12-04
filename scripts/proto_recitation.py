"""Offline prototype of Recitation mode: still frames of a recitation growing as a plant, spoken by fake attacks.
python scripts/proto_recitation.py [recitation id] -> out/recitation_<id>_sheet.png (+ single frames)."""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import chartlib  # noqa: E402
import recitation as rc  # noqa: E402

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
REF = 100                                   # measuring size (px per em)
STRESS = 1.3                                # stressed syllables are this much bigger
_f = {}


def font(px, bold):
    k = (int(px), bold)
    if k not in _f:
        _f[k] = ImageFont.truetype(BOLD if bold else FONT, int(px))
    return _f[k]


def measure(text, stressed):
    f = font(REF * (STRESS if stressed else 1.0), stressed)
    return f.getlength(text) / REF, (STRESS if stressed else 1.0)


def hexrgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(c, d, t):
    return tuple(int(round(a + (b - a) * t)) for a, b in zip(c, d))


def fit(lay, W, H):
    """em space (y up) -> pixels: scale and offset so the whole grown plant fits the frame."""
    xs, ys = [], []
    for s in lay['syl']:
        th = math.radians(s['angle'])
        for u, v in ((0, 0), (s['w'], 0), (0, s['h']), (s['w'], s['h'])):
            xs.append(s['x'] + u * math.cos(th) - v * math.sin(th))
            ys.append(s['y'] + u * math.sin(th) + v * math.cos(th))
    xs += [lay['top'][0] - 1.2, lay['top'][0] + 1.2, lay['base'][0]]
    ys += [lay['top'][1] + 1.2, lay['base'][1]]
    mx, top, bot = 0.07 * W, 0.12 * H, 0.10 * H
    sc = min((W - 2 * mx) / (max(xs) - min(xs)), (H - top - bot) / (max(ys) - min(ys)))
    cx = (max(xs) + min(xs)) / 2.0
    return lambda x, y: (W / 2.0 + (x - cx) * sc, H - bot - (y - min(ys)) * sc), sc


def draw_text(img, P, sc, s, text, colour, alpha, stressed):
    px = sc * (STRESS if stressed else 1.0)
    f = font(px, stressed)
    w = int(f.getlength(text)) + 4
    h = int(px * 1.3) + 4
    t = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(t).text((2, 2), text, font=f, fill=colour + (int(255 * alpha),))
    r = t.rotate(s['angle'], resample=Image.BICUBIC, expand=True)
    bx, by = P(s['x'], s['y'] + s['h'] * 0.95)             # top-left of the text box (y up -> the box's top)
    th = math.radians(s['angle'])
    # rotate() keeps the centre: place the rotated box so its centre lands where the unrotated centre would
    cxu, cyu = s['x'] + (s['w'] / 2) * math.cos(th) - (s['h'] / 2) * math.sin(th), \
        s['y'] + (s['w'] / 2) * math.sin(th) + (s['h'] / 2) * math.cos(th)
    cx, cy = P(cxu, cyu)
    img.alpha_composite(r, (int(cx - r.width / 2), int(cy - r.height / 2)))


def leaf(d, P, sc, s, colour, side):
    th = math.radians(s['angle'])
    cxu = s['x'] + (s['w'] / 2) * math.cos(th)
    cyu = s['y'] + (s['w'] / 2) * math.sin(th)
    nx, ny = -math.sin(th) * side, math.cos(th) * side
    off = (s['h'] * 1.05) if side > 0 else 0.35
    x, y = P(cxu + nx * off, cyu + ny * off)
    r = sc * 0.18
    pts = []
    a0 = math.radians(-s['angle'] + (35 if side > 0 else -35))
    for k in range(24):
        t = 2 * math.pi * k / 24
        u, v = math.cos(t) * r * 1.8, math.sin(t) * r * 0.75
        pts.append((x + u * math.cos(a0) - v * math.sin(a0), y + u * math.sin(a0) + v * math.cos(a0)))
    d.polygon(pts, fill=colour + (210,))


def bloom(d, P, sc, lay, colours, grow):
    x, y = P(*lay['top'])
    n = max(5, len(colours))
    R = sc * 1.5 * grow
    for k in range(n):
        a = 2 * math.pi * k / n + math.pi / 2
        c = colours[k % len(colours)]
        px, py = x + math.cos(a) * R * 0.55, y + math.sin(a) * R * 0.55
        pts = []
        for j in range(20):
            t = 2 * math.pi * j / 20
            u, v = math.cos(t) * R * 0.55, math.sin(t) * R * 0.2
            pts.append((px + u * math.cos(a) - v * math.sin(a), py + u * math.sin(a) + v * math.cos(a)))
        d.polygon(pts, fill=c + (200,))
    d.ellipse((x - R * 0.16, y - R * 0.16, x + R * 0.16, y + R * 0.16), fill=(250, 236, 200, 255))


def frame(r, lay, spoken, colours_by_syl, W=540, H=960, ghost=0.0):
    img = Image.new('RGBA', (W, H), (6, 7, 11, 255))
    d = ImageDraw.Draw(img, 'RGBA')
    P, sc = fit(lay, W, H)
    atoms = r['atoms']
    n = len(atoms)
    cur_phrase = atoms[min(spoken, n) - 1]['phrase'] if spoken else -1
    stem = (78, 104, 74)
    lw = max(2, int(sc * 0.06))
    # the stem, up to the node of the phrase being spoken (to the bloom when done)
    if spoken:
        top = lay['top'] if spoken >= n else lay['nodes'][cur_phrase]
        d.line([P(*lay['base']), P(top[0], top[1] if spoken >= n else top[1] + 0.2)], fill=stem + (255,), width=lw)
    for p in range(cur_phrase + 1):
        x0, y0, x1, y1, sx, sy = lay['lines'][p]
        side = lay['syl'][[a['i'] for a in atoms if a['phrase'] == p][0]]['side']
        if side == 0:
            continue
        ex, ey = (x0, y0) if side > 0 else (x1, y1)               # the end of the line nearest the stem
        pts = []
        for k in range(17):
            t = k / 16
            mx, my = (sx + ex) / 2, sy + 0.05
            bx = (1 - t) ** 2 * sx + 2 * (1 - t) * t * mx + t * t * ex
            by = (1 - t) ** 2 * sy + 2 * (1 - t) * t * my + t * t * (ey - 0.15)
            pts.append(P(bx, by))
        d.line(pts, fill=stem + (255,), width=max(1, lw - 1))
    for a in atoms:
        s = lay['syl'][a['i']]
        if a['i'] < spoken:
            c = colours_by_syl[a['i']]
            if a['stress']:
                leaf(d, P, sc, s, c, 1 if a['i'] % 2 == 0 else -1)
            draw_text(img, P, sc, s, a['text'], mix(c, (255, 255, 255), 0.45), 1.0, a['stress'])
        elif ghost:
            draw_text(img, P, sc, s, a['text'], (255, 255, 255), ghost, a['stress'])
    if spoken >= n:
        seen = []
        for c in colours_by_syl:
            if c not in seen:
                seen.append(c)
        bloom(d, P, sc, lay, seen, 1.0)
    return img


def main(rid='good_life'):
    r = rc.load(rid)
    lay = rc.grow_layout(r['atoms'], measure, aspect=(960 * 0.78) / (540 * 0.86))
    pal = {k: hexrgb(v['start']) for k, v in chartlib.load_palette()['colors'].items()}
    line = ['C', 'Eb', 'G', 'Bb', 'D', 'F', 'Ab', 'C', 'Db', 'F', 'Ab', 'Gb', 'Bb', 'Db', 'E', 'G', 'B', 'D',
            'F#', 'A', 'C#', 'E', 'G', 'Bb', 'D', 'F', 'C']               # a made-up line, spelled
    cols = [pal.get(line[i % len(line)], (200, 200, 200)) for i in range(len(r['atoms']))]
    out = os.path.join(ROOT, 'out')
    os.makedirs(out, exist_ok=True)
    stops = [r['atoms'][i]['i'] + 1 for i in range(len(r['atoms'])) if r['atoms'][i]['phrase_end']]
    shots = [stops[0], stops[2], stops[4], len(r['atoms'])]
    frames = [frame(r, lay, n, cols) for n in shots] + [frame(r, lay, stops[1], cols, ghost=0.12)]
    W, H = frames[0].size
    sheet = Image.new('RGBA', (W * len(frames) + 8 * (len(frames) - 1), H), (30, 30, 30, 255))
    for k, f in enumerate(frames):
        sheet.paste(f, (k * (W + 8), 0))
        f.convert('RGB').save(os.path.join(out, 'recitation_%s_%02d.png' % (rid, shots[k] if k < len(shots) else 99)))
    p = os.path.join(out, 'recitation_%s_sheet.png' % rid)
    sheet.convert('RGB').save(p)
    print(p)


if __name__ == '__main__':
    main(*sys.argv[1:])
