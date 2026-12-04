"""Offline prototype of Recitation mode, shape "calligram": the recitation's lines fill the outline of the Loog
Mini (upright, 9:16), flowing around the soundhole; the headstock is a colour wheel that gains a wedge in the
note's colour with every syllable and is complete at the last one.
python scripts/proto_calligram.py [recitation id] -> out/calligram_<id>_sheet.png"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import chartlib  # noqa: E402
import recitation as rc  # noqa: E402
from proto_recitation import font, hexrgb, measure, mix, STRESS  # noqa: E402

W, H = 540, 960
BG = (6, 7, 11)


def frame(r, shape, em, placed, spoken, cols, mint, ghost=0.0, vib=0.0):
    img = Image.new('RGBA', (W, H), BG + (255,))
    d = ImageDraw.Draw(img, 'RGBA')
    hx, hy, hr = shape['head']
    top = hy + hr * 1.25
    half_max = max(shape['half'](shape['body_top'] * t / 100) for t in range(101))
    sc = min((H * 0.94) / top, (W * 0.92) / (2 * half_max))
    P = lambda x, y: (W / 2 + x * sc, H * 0.97 - y * sc)
    # the faint outline: the shape is suggested before the words arrive
    edge = [P(shape['half'](y), y) for y in [shape['top'] * k / 200 for k in range(201)]]
    edge = edge + [P(-x_, y_) for (x_, y_) in [((p[0] - W / 2) / sc, (H * 0.97 - p[1]) / sc) for p in reversed(edge)]]
    d.line(edge + [edge[0]], fill=mint + (38,), width=2)
    cx, cy, cr = shape['hole']
    d.ellipse([P(cx - cr, cy + cr), P(cx + cr, cy - cr)], outline=mint + (60,), width=2)
    # the strings, faint, through the words (the newest syllable's string vibrating with the note)
    newest = placed[spoken - 1] if spoken else None
    near = min(range(len(shape['strings'])), key=lambda s: abs(shape['strings'][s] - newest['x'] - newest['w'] / 2)) \
        if newest else None
    for s, x in enumerate(shape['strings']):
        pts = []
        y0, y1 = shape['body_top'] * 0.12, shape['top']
        for k in range(121):
            y = y0 + (y1 - y0) * k / 120
            dx = vib * 5.0 * math.sin(math.pi * k / 120) * math.sin(k * 0.9) if s == near else 0.0
            pts.append(P(x + dx, y))
        d.line(pts, fill=(220, 226, 220, 70 if s != near or not vib else 170), width=1)
    # the words
    for a in r['atoms']:
        p = placed[a['i']]
        if p is None:
            continue
        px = em * sc * (STRESS if a['stress'] else 1.0)
        f = font(px, a['stress'])
        X, Y = P(p['x'], p['y'])
        if a['i'] < spoken:
            c = mix(cols[a['i']], (255, 255, 255), 0.42)
            d.text((X, Y - px * 1.02), p['text'], font=f, fill=c + (255,))
        elif ghost:
            d.text((X, Y - px * 1.02), p['text'], font=f, fill=(255, 255, 255, int(255 * ghost)))
    # the headstock: a colour wheel gaining a wedge per syllable spoken
    n = len(r['atoms'])
    C = P(hx, hy)
    R = hr * sc
    done = spoken >= n
    if done:                                                   # complete: a soft glow behind it
        glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(glow).ellipse((C[0] - R * 1.5, C[1] - R * 1.5, C[0] + R * 1.5, C[1] + R * 1.5),
                                     fill=(255, 240, 210, 70))
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(R * 0.35)))
        d = ImageDraw.Draw(img, 'RGBA')
    for k in range(n):
        a0, a1 = -90 + 360 * k / n, -90 + 360 * (k + 1) / n
        box = (C[0] - R, C[1] - R, C[0] + R, C[1] + R)
        if k < spoken:
            d.pieslice(box, a0, a1, fill=cols[k] + (235,))
        else:
            d.pieslice(box, a0, a1, outline=mint + (70,), width=1)
    d.ellipse((C[0] - R * 0.26, C[1] - R * 0.26, C[0] + R * 0.26, C[1] + R * 0.26),
              fill=mix(BG, mint, 0.85 if done else 0.35) + (255,))
    # three white tuner buttons on the wheel's rim (the Loog's 3-in-line tuners)
    for k in range(3):
        a = math.radians(200 + 30 * k)
        q = (C[0] + math.cos(a) * R * 1.12, C[1] + math.sin(a) * R * 1.12)
        rr = R * 0.08
        d.ellipse((q[0] - rr, q[1] - rr, q[0] + rr, q[1] + rr), fill=(240, 242, 240, 230 if done else 120))
    return img


def main(rid='good_life'):
    r = rc.load(rid)
    shape = rc.loog_silhouette()
    pal = {k: hexrgb(v['start']) for k, v in chartlib.load_palette()['colors'].items()}
    mint = pal['Db']
    line = ['C', 'Eb', 'G', 'Bb', 'D', 'F', 'Ab', 'C', 'Db', 'F', 'Ab', 'Gb', 'Bb', 'Db', 'E', 'G', 'B', 'D',
            'F#', 'A', 'C#', 'E', 'G', 'Bb', 'D', 'F', 'C']
    cols = [pal.get(line[i % len(line)], (200, 200, 200)) for i in range(len(r['atoms']))]
    ends = [a['i'] + 1 for a in r['atoms'] if a['phrase_end']]
    lay = {}
    for flow in ('up', 'down'):
        em = rc.fit_calligram(r['atoms'], measure, shape, flow)
        lay[flow] = (em, rc.calligram_layout(r['atoms'], measure, shape, em, flow)[0])
    n = len(r['atoms'])
    shots = [frame(r, shape, *lay['up'], ends[1], cols, mint, vib=0.8),
             frame(r, shape, *lay['up'], ends[3], cols, mint, vib=0.5),
             frame(r, shape, *lay['up'], n, cols, mint),
             frame(r, shape, *lay['down'], n, cols, mint),
             frame(r, shape, *lay['up'], ends[2], cols, mint, ghost=0.12)]
    out = os.path.join(ROOT, 'out')
    os.makedirs(out, exist_ok=True)
    sheet = Image.new('RGBA', (W * len(shots) + 8 * (len(shots) - 1), H), (30, 30, 30, 255))
    for k, im in enumerate(shots):
        sheet.paste(im, (k * (W + 8), 0))
    p = os.path.join(out, 'calligram_%s_sheet.png' % rid)
    sheet.convert('RGB').save(p)
    print(p)


if __name__ == '__main__':
    main(*sys.argv[1:])
