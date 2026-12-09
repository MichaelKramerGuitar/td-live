# Heroes mode engine (visuals/heroes): the hero's edges (points or lines) with a shape floating over them that
# follows the harmony and is lit by the melody.
# Each frame (tick, only while the mode shows): the song's place -> local key -> role (home / major-third cohort /
# minor-third cohort / near / far) -> shape (tools/hero_scene: attractor orbit or Calabi-Yau, morphing on a key
# change over Morph bars). Every note you play (Analysis pitch follower) sends a comet through the shape in its
# palette colour (spelled in the current chord-scale, like the galaxy's whisp). data: r shape, g portrait;
# notes: the comets' colours. draw.frag tints and adds them. Energy from the level, tension from the harmony.
import math
import sys
import time
import types

import numpy as np

COMP = lambda: op.Visuals.op('heroes')


def M():
    """Runtime state, in memory (never in COMP storage: that's pickled into the .toe)."""
    m = sys.modules.get('tdlive_runtime') or sys.modules.setdefault('tdlive_runtime', types.ModuleType('tdlive_runtime'))
    return m.__dict__.setdefault('hero_mem', {})


def E():
    return op.Song.op('engine').module


def reload_menu():
    import heroes
    ids = heroes.ids()
    names = []
    for hid in ids:
        try:
            names.append(heroes.load(hid).get('name', hid))
        except Exception:
            names.append(hid)
    p = COMP().par.Hero
    cur = p.eval()
    p.menuNames = ['auto'] + ids
    p.menuLabels = ["Auto (the chart's composer)"] + names
    if cur not in p.menuNames:
        p.val = 'auto'


def hero_id():
    import heroes
    p = COMP().par.Hero.eval()
    if p and p != 'auto':
        return p
    s = E().song()
    hid = heroes.for_chart(s.chart) if s is not None else None
    if hid is None:
        ids = heroes.ids()
        hid = ids[0] if ids else None
    return hid


def hero_label():
    m = M()
    name = m.get('name') or '—'
    return ('Auto: ' if COMP().par.Hero.eval() == 'auto' else '') + name


def scene():
    m = M()
    hid = hero_id()
    if m.get('hid') != hid or 'scene' not in m:
        import heroes
        import hero_scene as hs
        import portrait
        m['hid'], m['scene'], m['name'], m['credit'] = hid, None, '', ''
        if hid:
            h = heroes.load(hid)
            src = h.get('source') or {}
            m['name'] = h.get('name', hid)
            m['credit'] = 'Photo: %s, %s' % (src.get('author', '?'), src.get('licence', '?'))   # on screen (short);
            m['credit_full'] = h.get('credit', '')                                         # the full line: posts
            path = heroes.portrait_path(h)
            if path:
                o = portrait.outline(path, crop=h.get('crop'))
                m['scene'] = hs.Scene(o)
            else:
                m['credit'] = 'No photo for %s: put it at %s' % (m['name'], h.get('portrait'))
        m['morph'] = hs.Morph()
        m['col_from'] = m['col_to'] = None
        if COMP().par.Creditline.eval() != m['credit']:         # a parameter, so the Text TOP only redraws on change
            COMP().par.Creditline = m['credit']
        m['notes'] = []
    return m['scene']


def _plan(s):
    import journey as j
    m = M()
    sig = (id(s), s.key)
    if m.get('plan_sig') != sig:
        m['plan_sig'], m['plan'] = sig, j.journey_plan(s)
    return m['plan']


def _now_index(s):
    clk = op.Song.op('out')
    if clk['playing'].eval() < 0.5:
        return 0
    bar, beat, phase = int(clk['bar'].eval()), int(clk['beat'].eval()), clk['beat_phase'].eval()
    b = (bar - 1) * s.beats_per_bar + (beat - 1) + phase
    idx = 0
    for i, ev in enumerate(s.events):
        if ev[0] <= b + 1e-6:
            idx = i
        else:
            break
    return idx


def _colour(note):
    import chartlib as cl
    try:
        return tuple(cl.hex_to_rgb(cl.color_for(note, E().palette())))
    except Exception:
        return (0.7, 0.7, 0.7)


def _listen():
    try:
        a = op.Analysis.op('out')
        return float(a['clarity'].eval()), float(a['level'].eval()), float(a['midi'].eval())
    except Exception:
        return 0.0, 0.0, 0.0


def _spell(pc):
    import harmony as h
    tones = op.Song.op('tones')
    names = {h.pc(r[0].val): r[0].val for r in tones.rows()[1:]} if tones is not None and tones.numRows > 1 else {}
    return names.get(pc) or ['C', 'Db', 'D', 'Eb', 'E', 'F', 'Gb', 'G', 'Ab', 'A', 'Bb', 'B'][pc]


def _hear(m, now, clarity, level, midi):
    """A new note (a new pitch, or the same pitch struck again) -> a comet in its colour."""
    import hero_scene as hs
    notes = m.setdefault('notes', [])
    prev = m.get('prev_level', 0.0)
    m['prev_level'] = level
    if clarity < COMP().par.Clarity.eval() or level < 0.04 or midi <= 0:
        m['last_pc'] = None
        return
    pc = int(round(midi)) % 12
    last_t = notes[-1].t0 if notes else -9.0
    struck = level > prev * 1.6 and now - last_t > 0.12
    if pc != m.get('last_pc') or struck:
        lv = min(1.0, level * 3.0 * COMP().par.Response.eval())
        notes.append(hs.Note(now, _colour(_spell(pc)), midi, lv))
        m['last_pc'] = pc
    m['notes'] = [n for n in notes if now - n.t0 < n.life][-64:]


def tick():
    import attractors as at
    import journey as j
    m = M()
    sc = scene()
    s = E().song()
    H = COMP()
    now = time.time()
    dt = min(0.1, now - m.get('t_last', now))
    m['t_last'] = now
    if sc is None or s is None:
        m['light'] = None
        return
    plan = _plan(s)
    idx = _now_index(s)
    info = plan[idx]
    home, local = s.key, info['local']
    cur = s.events[idx][2]
    role = at.role_of_key(home, local)
    tension = min(1.0, j.tension(home, local, cur.symbol.split('/')[0], depth=info['depth'])[0] / 6.0)
    m['tension_s'] = m.get('tension_s', tension) + (tension - m.get('tension_s', tension)) * min(1.0, dt * 2.0)
    # energy: fast up, slow down (the shape breathes with a phrase and settles in the rests)
    clarity, level, midi = _listen()
    _hear(m, now, clarity, level, midi)
    target = min(1.0, max(0.0, (level - 0.02) * 5.0 * H.par.Response.eval()))
    e = m.get('energy', 0.0)
    e += (target - e) * min(1.0, dt * (12.0 if target > e else 1.2))
    m['energy'] = e
    bar_s = s.beats_per_bar * 60.0 / max(1.0, op.Song.par.Tempo.eval())
    look = H.par.Look.eval()
    S, u = m['morph'](look, role, m['tension_s'], now, H.par.Morph.eval() * bar_s)
    col = _colour(local)
    if m.get('col_to') != col:
        m['col_from'] = m.get('col_shown') or col
        m['col_to'] = col
    cf = m['col_from'] or col
    m['col_shown'] = tuple(cf[i] * (1 - u) + col[i] * u for i in range(3))
    q = 0.5 if H.par.Quality == 'half' else 1.0
    W, Hh = int(op.Config.par.Width.eval() * q), int(op.Config.par.Height.eval() * q)
    light, rgb = sc.frame(S, e, m['tension_s'], now, m['notes'], W, Hh, size=H.par.Shapesize.eval(),
                          seep=H.par.Seep.eval())
    nz = light[light > 0]
    pk = float(np.percentile(nz[::5], 99.5)) if nz.size else 1.0
    m['peak'] = m.get('peak', pk) + (pk - m.get('peak', pk)) * min(1.0, dt * 3.0)
    m['light'], m['rgb'] = light, rgb
    por = sc.portrait(H.par.Edges.eval(), W, Hh)
    if por is not m.get('portrait'):                        # a new hero / size / EDGES: upload it once
        m['portrait'] = por
        m['portrait_dirty'] = True
    m['info'] = (local, role, look)


def data():
    """One small RGBA8 texture a frame (uploading float textures every frame cost more than drawing them):
    r = sqrt(the shape's light / peak / 2) (draw.frag squares it back: detail where it's dim), gba = the melody's
    comets in their colours, already tone-mapped. Row 0 at the bottom."""
    m = M()
    light = m.get('light')
    if light is None:
        return np.zeros((2, 2, 4), np.uint8)
    H, W = light.shape
    buf = m.get('buf')
    if buf is None or buf.shape[:2] != (H, W):
        buf = m['buf'] = np.zeros((H, W, 4), np.uint8)
    pk = max(1e-6, m.get('peak', 1.0))
    buf[::-1, :, 0] = (np.sqrt(np.clip(light * (0.5 / pk), 0.0, 1.0)) * 255.0).astype(np.uint8)
    rgb = m['rgb']
    buf[::-1, :, 1:] = ((1.0 - np.exp(-1.3 * rgb)) * 255.0).astype(np.uint8)
    return buf


def portrait_data():
    """The portrait's edges (changes only with the hero, the size or EDGES): r. Cooked only when it changes."""
    m = M()
    p = m.get('portrait')
    if p is None:
        return np.zeros((2, 2, 4), np.uint8)
    out = np.zeros(p.shape + (4,), np.uint8)
    out[::-1, :, 0] = (p * 255.0).astype(np.uint8)
    out[..., 3] = 255
    return out


def U(name):
    """Uniforms for draw.frag."""
    m = M()
    if name == 'colour':
        c = m.get('col_shown') or (0.7, 0.7, 0.7)
        return (c[0], c[1], c[2], m.get('energy', 0.0))
    H = COMP()
    if name == 'seep':
        return (H.par.Seep.eval() * 3.0, 0.0, 0.0, 0.0)
    return (H.par.Brightness.eval(), 8.0, H.par.Portraitalpha.eval(), H.par.Shapealpha.eval())


def credit():
    m = M()
    return m.get('credit', '') if COMP().par.Credit.eval() else ''
