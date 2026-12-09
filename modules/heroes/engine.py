# Heroes mode engine (visuals/heroes): the hero's outline lit by a shape that follows the harmony.
# Each frame (tick, only while the mode shows): the song's place -> local key -> role (home / major-third cohort /
# minor-third cohort / near / far) -> shape (tools/hero_scene: attractor orbit or Calabi-Yau, morphing on a key
# change over Morph bars) -> two accumulation images (light, line) -> data (Script TOP) -> draw.frag tints them.
# Energy comes from the playing (Analysis level), tension from the harmony (tools/journey.tension).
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


def _level():
    try:
        return float(op.Analysis.op('out')['level'].eval())
    except Exception:
        return 0.0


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
    # energy: fast up, slow down (the light blooms on a phrase and settles in the rests)
    target = min(1.0, max(0.0, (_level() - 0.02) * 5.0 * H.par.Response.eval()))
    e = m.get('energy', 0.0)
    e += (target - e) * min(1.0, dt * (12.0 if target > e else 1.2))
    m['energy'] = e
    m['phase'] = m.get('phase', 0.0) + dt * (25.0 + 140.0 * e)
    bar_s = s.beats_per_bar * 60.0 / max(1.0, op.Song.par.Tempo.eval())
    look = H.par.Look.eval()
    S, u = m['morph'](look, role, m['tension_s'], now, H.par.Morph.eval() * bar_s)
    col = _colour(local)
    if m.get('col_to') != col:
        m['col_from'] = m.get('col_shown') or col
        m['col_to'] = col
    cf = m['col_from'] or col
    shown = tuple(cf[i] * (1 - u) + col[i] * u for i in range(3))
    m['col_shown'] = shown
    W = int(op.Config.par.Width.eval() * (0.5 if H.par.Quality == 'half' else 1.0))
    Hh = int(op.Config.par.Height.eval() * (0.5 if H.par.Quality == 'half' else 1.0))
    light, line = sc.splat(look, S, e, m['tension_s'], now, m['phase'], W, Hh)
    nz = light[light > 0]
    pk = float(np.percentile(nz[::5], 99.5)) if nz.size else 1.0
    m['peak'] = m.get('peak', pk) + (pk - m.get('peak', pk)) * min(1.0, dt * 3.0)
    lz = line[line > 0]
    lpk = float(np.percentile(lz, 90)) if lz.size else 1.0
    m['light'], m['line'], m['lpk'] = light, line, max(1e-6, lpk)
    m['info'] = (local, role, look)


def data():
    """RGBA float texture: r light (/ peak), g line, row 0 at the bottom (TouchDesigner's way up)."""
    m = M()
    light = m.get('light')
    if light is None:
        return np.zeros((2, 2, 4), np.float32)
    out = np.zeros(light.shape + (4,), np.float32)
    out[..., 0] = np.flipud(light) / max(1e-6, m.get('peak', 1.0))
    out[..., 1] = np.clip(np.flipud(m['line']) / m['lpk'], 0, 1)
    out[..., 3] = 1.0
    return out


def U(name):
    """Uniforms for draw.frag."""
    m = M()
    if name == 'colour':
        c = m.get('col_shown') or (0.7, 0.7, 0.7)
        return (c[0], c[1], c[2], m.get('energy', 0.0))
    H = COMP()
    look = H.par.Look.eval()
    return (H.par.Brightness.eval(), 8.0, H.par.Linealpha.eval() if look == 'calabiyau' else 0.0, 0.0)


def credit():
    m = M()
    return m.get('credit', '') if COMP().par.Credit.eval() else ''
