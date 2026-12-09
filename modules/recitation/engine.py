# Recitation mode (visuals/recitation): the guitar speaks a text, a syllable per attack.
# Each frame (tick): the guitar's newest audio -> tools/attacks.py (pick attacks + the envelope) -> the Reciter
# (tools/recitation.py: forgiving double triggers and missed attacks at a breath) -> each new syllable inked in the
# colour of the note that spoke it (op.Analysis pitch, spelled like the chart) -> a data texture (`data` Script TOP)
# that draw.frag reads: the calligram (the text filling the Loog's outline), the colour-wheel headstock, the strings.
# The text itself is two Text TOPs (regular / bold for stressed syllables) laid out once per recitation.
import importlib
import math
import os

import numpy as np

COMP = lambda: op.Visuals.op('recitation')
_MEM = None


def M():
    global _MEM
    if _MEM is None:
        import sys, types                       # runtime state: in memory, not pickled into the .toe (see galaxy/world.py)
        m = sys.modules.get('tdlive_runtime') or sys.modules.setdefault('tdlive_runtime', types.ModuleType('tdlive_runtime'))
        _MEM = m.__dict__.setdefault('rec_mem', {})
    return _MEM


def _tools():
    import recitation as rc
    import attacks as at
    return rc, at


def recitations():
    """(ids, titles) of recitations/*.yaml."""
    rc, _ = _tools()
    ids, titles = [], []
    if os.path.isdir(rc.FOLDER):
        for f in sorted(os.listdir(rc.FOLDER)):
            if f.endswith('.yaml'):
                try:
                    r = rc.load(f[:-5])
                    ids.append(f[:-5])
                    titles.append(r.get('title', f[:-5]))
                except Exception:
                    pass
    return ids or ['none'], titles or ['(no recitations)']


# ---------------------------------------------------------------- layout (once per recitation / format / flow)
def _measure_fn():
    reg, bold = COMP().op('txt_reg'), COMP().op('txt_bold')
    ref = 100.0
    cache = {}

    def measure(text, stressed):
        k = (text, stressed)
        if k not in cache:
            t = bold if stressed else reg
            old = t.par.fontsizex.eval()
            t.par.fontsizex = ref * (1.3 if stressed else 1.0)
            w = t.evalTextSize(text)[0]
            t.par.fontsizex = old
            cache[k] = (w / ref, 1.3 if stressed else 1.0)
        return cache[k]
    return measure


def layout(force=False):
    """Compute (and cache) where every syllable sits, in pixels, and fill the Text TOPs' spec tables."""
    G = COMP()
    rid = G.par.Recitation.eval()
    W, H = int(op.Config.par.Width.eval()), int(op.Config.par.Height.eval())
    key = (rid, G.par.Flow.eval(), W, H)
    m = M()
    if not force and m.get('key') == key and m.get('lay'):
        return m['lay']
    rc, _ = _tools()
    importlib.reload(rc)
    try:
        r = rc.load(rid)
    except Exception:
        m['lay'] = None
        return None
    shape = rc.loog_silhouette()
    measure = _measure_fn()
    flow = G.par.Flow.eval()
    em = rc.fit_calligram(r['atoms'], measure, shape, flow)
    placed, _ = rc.calligram_layout(r['atoms'], measure, shape, em, flow)
    hx, hy, hr = shape['head']
    top = hy + hr * 1.25
    half_max = max(shape['half'](shape['body_top'] * t / 100.0) for t in range(101))
    sc = min((H * 0.94) / top, (W * 0.92) / (2 * half_max))
    X = lambda x: W / 2.0 + x * sc
    Y = lambda y: H * 0.03 + y * sc                         # pixels from the bottom (TouchDesigner's way)
    px = em * sc
    G.op('txt_reg').par.fontsizex = px
    G.op('txt_bold').par.fontsizex = px * 1.3
    spec = {False: G.op('spec_reg'), True: G.op('spec_bold')}
    for t in spec.values():
        t.clear()
        t.appendRow(['text', 'x', 'y'])
    boxes = []
    for a, p in zip(r['atoms'], placed):
        if p is None:
            boxes.append((0, 0, 0, 0))
            continue
        x0, yb = X(p['x']), Y(p['y'])
        size = px * (1.3 if a['stress'] else 1.0)
        w = measure(p['text'], a['stress'])[0] * px
        spec[a['stress']].appendRow([p['text'], round(x0, 1), round(yb, 1)])
        boxes.append((x0 - 2, yb - 0.30 * size, x0 + w + 2, yb + 0.95 * size))     # descenders .. ascenders
    G.op('txt_reg').cook(force=True)
    G.op('txt_bold').cook(force=True)
    # the outline as half-widths along y, for the shader; the soundhole, the strings, the headstock wheel
    ys = np.linspace(0.0, shape['top'], 256)
    halves = [shape['half'](y) * sc / W for y in ys]
    lay = {'r': r, 'atoms': r['atoms'], 'boxes': boxes, 'W': W, 'H': H, 'sc': sc,
           'outline': (Y(0.0) / H, Y(shape['top']) / H, halves),
           'hole': (X(shape['hole'][0]) / W, Y(shape['hole'][1]) / H, shape['hole'][2] * sc),
           'strings': [X(x) / W for x in shape['strings']],
           'string_y': (Y(shape['body_top'] * 0.12) / H, Y(shape['top']) / H),
           'wheel': (X(hx) / W, Y(hy) / H, hr * sc)}
    m['key'], m['lay'] = key, lay
    if r.get('tempo'):                             # the recitation's own tempo (120 for "A Good Life")
        try:
            op.Song.par.Tempo = float(r['tempo'])
        except Exception:
            pass
    reset()
    return lay


# ---------------------------------------------------------------- performance state
def reset():
    rc, at = _tools()
    importlib.reload(at)
    m = M()
    lay = m.get('lay')
    G = COMP()
    m['det'] = at.Attacks(rate=_rate(), sensitivity=G.par.Sensitivity.eval(), gate_db=G.par.Gate.eval(),
                          min_gap=G.par.Guard.eval() if hasattr(G.par, 'Guard') else 0.11)
    guided = G.par.Rhythm.eval() == 'guided' if hasattr(G.par, 'Rhythm') else True
    notes = lay['r'].get('notes') if (lay and guided) else None
    m['rec'] = rc.Reciter(lay['atoms'], rhythm=notes, unit=G.par.Births.eval(), tempo=_tempo(),
                          rubato=_rubato()) if lay else None
    m['births'] = {}                       # syllable -> (audio time born, colour, final colour fixed?)
    m['last_col'] = (0.85, 0.85, 0.85)
    m['vib'] = (0, 0.0)


RUBATO = {'tight': 1.3, 'normal': 1.6, 'loose': 2.2}


def _tempo():
    """The quarter note's home: the window's TEMPO (set from the recitation's file when it's chosen)."""
    try:
        return float(op.Song.par.Tempo.eval()) or 120.0
    except Exception:
        return 120.0


def _rubato():
    G = COMP()
    return RUBATO.get(G.par.Rubato.eval(), 1.6) if hasattr(G.par, 'Rubato') else 1.6


def _rate():
    g = op.Sources.op('guitar')
    try:
        return int(g.rate) if g.rate > 1000 else 44100
    except Exception:
        return 44100


def nudge(d):
    m = M()
    if m.get('rec'):
        m['rec'].nudge(d)
        for i in [k for k in m['births'] if k >= m['rec'].pos]:
            del m['births'][i]
        for j in m['rec'].take_filled():
            m['births'].setdefault(j, [m['det'].t if m.get('det') else 0.0, m['last_col'], True, 0.4])


def _note_colour():
    """The colour of the note sounding now (pitch from op.Analysis, spelled from the chart's current chord)."""
    a = op.Analysis.op('out')
    try:
        clar, midi = a['clarity'].eval(), a['midi'].eval()
    except Exception:
        return None
    if clar < COMP().par.Clarity.eval() or midi <= 0:
        return None
    pc = int(round(midi)) % 12
    names = {}
    try:
        import harmony as h
        for row in op.Song.op('tones').rows()[1:]:
            names[h.pc(row[0].val)] = row[0].val
    except Exception:
        pass
    nm = names.get(pc) or ['C', 'Db', 'D', 'Eb', 'E', 'F', 'Gb', 'G', 'Ab', 'A', 'Bb', 'B'][pc]
    import chartlib as cl
    pal = M().setdefault('palette', {k: v['start'] for k, v in cl.load_palette()['colors'].items()})
    hx = pal.get(nm, '#d0d0d0').lstrip('#')
    return tuple(int(hx[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def tick():
    """Each frame, in Recitation mode: listen, advance, colour."""
    lay = layout()
    m = M()
    if not lay:
        return
    if m.get('det') is None or m.get('rec') is None:
        reset()
    G = COMP()
    det, rec = m['det'], m['rec']
    det.sensitivity, det.gate_db, det.min_gap = G.par.Sensitivity.eval(), G.par.Gate.eval(), G.par.Guard.eval()
    anchor = 60.0 / _tempo()                       # TEMPO / Rubato changed while playing: follow, no restart
    if rec.anchor and abs(rec.anchor - anchor) > 1e-6:
        rec.anchor, rec.samples = anchor, []
        rec.beat = anchor
    rec.rubato = _rubato()
    g = op.Sources.op('guitar')
    hits = []
    if g is not None and g.numChans and g.numSamples:
        hits = det.feed(g.numpyArray()[0])
    fakes = m.pop('fake_hits', 0)
    for t, strength in hits + [(det.t + 1e-3 * k, 1.0) for k in range(fakes)]:
        born = rec.onset(t)                        # a syllable, or a word; [] = a double (or the end)
        if not born:
            continue
        for j in born:
            m['births'][j] = [t, m['last_col'], False, strength]
        m['vib'] = (_string_of(lay, born[0]), 1.0)
    for j in rec.take_filled():                    # passed over (a missed attack, the pedal): still shown
        m['births'].setdefault(j, [det.t, m['last_col'], True, 0.4])
    col = _note_colour()
    if col is not None:
        m['last_col'] = col
        for j, b in m['births'].items():           # pitch arrives a little after the attack: fix the colour
            if not b[2] and det.t - b[0] < 0.25:
                b[1] = col
            if det.t - b[0] >= 0.25:
                b[2] = True
    s, a = m['vib']
    m['vib'] = (s, det.level())


def _string_of(lay, i):
    b = lay['boxes'][i]
    cx = (b[0] + b[2]) / 2.0 / lay['W']
    return min(range(len(lay['strings'])), key=lambda k: abs(lay['strings'][k] - cx))


def fake_attack(n=1):
    """Testing without a guitar: n attacks now."""
    M()['fake_hits'] = M().get('fake_hits', 0) + n


# ---------------------------------------------------------------- what the shader reads
def data():
    """rgba32float, 5 rows x max(N, 256): 0 boxes (uv), 1 colour + state (1 = spoken, +2 = stressed), 2 life (scale,
    glow, ring, ghost), 3 the outline's half-widths, 4 the settings (uniforms(), in order)."""
    lay = layout()
    m = M()
    if not lay:
        return np.zeros((5, 256, 4), np.float32)
    G = COMP()
    N = len(lay['atoms'])
    Wd = max(N, 256)
    d = np.zeros((5, Wd, 4), np.float32)
    W, H = lay['W'], lay['H']
    det = m.get('det')
    now = det.t if det else 0.0
    phase = det.phase if det else 'silent'
    level = det.level() if det else 0.0
    view = G.par.View.eval()
    rec = m.get('rec')
    spoken = rec.pos if rec else 0
    done = spoken >= N
    newest = max(m['births']) if m.get('births') else -1
    for i, a in enumerate(lay['atoms']):
        x0, y0, x1, y1 = lay['boxes'][i]
        d[0, i] = (x0 / W, y0 / H, x1 / W, y1 / H)
        b = m.get('births', {}).get(i)
        stress = 2.0 if a['stress'] else 0.0
        if b is not None and (view != 'secret' or done):
            age = max(0.0, now - b[0])
            c = b[1]
            scale, glow = 1.0, 0.0
            if i == newest and not done:
                if age < 0.06 or phase == 'attack':
                    scale, glow = 1.0 + 0.45 * b[3], 1.0
                elif phase == 'sustain':
                    scale, glow = 1.0 + 0.15 * level, 0.6 * level
                else:
                    scale, glow = 1.0 + 0.05 * level, 0.2 * level
                scale = 1.0 + (scale - 1.0) * min(1.0, 1.0 - math.exp(-age / 0.02) + 0.5)
            ring = max(0.0, 1.0 - age / 0.35)
            d[1, i] = (c[0], c[1], c[2], 1.0 + stress)
            d[2, i] = (scale, glow, ring, 0.0)
        else:
            gh = G.par.Ghost.eval() if view == 'rehearsal' else 0.0
            d[1, i] = (1.0, 1.0, 1.0, stress)
            d[2, i] = (1.0, 0.0, 0.0, gh)
    o = lay['outline']
    d[3, :256, 0] = np.array(o[2], np.float32)
    for k, v in enumerate(uniforms().values()):              # row 4: the shader's settings
        d[4, k] = v
    return d


def uniforms():
    """For draw.frag (as plain numbers; set as expressions on the GLSL TOP)."""
    lay = layout()
    m = M()
    if not lay:
        return {}
    G = COMP()
    rec = m.get('rec')
    N = len(lay['atoms'])
    spoken = rec.pos if rec else 0
    done = spoken >= N
    vs, va = m.get('vib', (0, 0.0))
    o = lay['outline']
    return {
        'uN': (N, spoken if (G.par.View.eval() != 'secret' or done) else 0, absTime.seconds, 1.0 if done else 0.0),
        'uShape': (o[0], o[1], lay['hole'][0], lay['hole'][1]),
        'uHole': (lay['hole'][2] / lay['W'], lay['hole'][2] / lay['H'], G.par.Outline.eval(), 0.0),
        'uStr': (lay['strings'][0], lay['strings'][1], lay['strings'][2], vs),
        'uStr2': (lay['string_y'][0], lay['string_y'][1], va * G.par.Vibrate.eval(), absTime.seconds),
        'uWheel': (lay['wheel'][0], lay['wheel'][1], lay['wheel'][2] / lay['H'], lay['W'] / lay['H']),
        'uMint': _mint() + (G.par.Brightness.eval(),),
    }


def _mint():
    import chartlib as cl
    hx = cl.load_palette()['colors']['Db']['start'].lstrip('#')        # the Loog: Michael's Db
    return tuple(int(hx[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def reload_menu():
    ids, titles = recitations()
    p = COMP().par.Recitation
    p.menuNames, p.menuLabels = ids, titles
    if p.eval() not in ids:
        p.val = ids[0]


def title():
    lay = layout()
    return lay['r'].get('title', '') if lay else ''


def author():
    lay = layout()
    return lay['r'].get('author', '') if lay else ''
