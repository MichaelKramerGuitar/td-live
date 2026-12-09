# The TDlive window's dropdowns. A button with three or more options (a chart, a key, a mode, a look, a take...)
# opens a list over the monitor instead of stepping to the next option. Type to filter it (any part of the name,
# upper or lower case); Up / Down and Enter, or a click, picks; Esc, or a click anywhere else, closes it.
# Buttons with two options (On / Off and the like) still just flip.
# Keys come from show/picker_keys (Keyboard In DAT) via picker_keyexec; while a list is open the show's own keys
# (Space, R, H, the pedal) are ignored, so typing a name never starts a take.
import sys
import types

ROWS = 12            # rows visible at once (type to narrow a longer list)
ROW_H = 28
LIST_W = 340


def M():
    m = sys.modules.get('tdlive_runtime') or sys.modules.setdefault('tdlive_runtime', types.ModuleType('tdlive_runtime'))
    return m.__dict__.setdefault('picker', {'open': None, 'query': '', 'hi': 0})


def L():
    return op.Show.op('logic').module


def _menu(par, after=None, idle=False, labels=None):
    names = list(par.menuNames)
    labs = labels or list(par.menuLabels) or names

    def setter(v):
        par.val = v
        if after:
            after()
    return [(n, l) for n, l in zip(names, labs)], par.eval(), setter, idle


def _levels(levels, current, setter):
    return [(v, l) for v, l in levels], current, setter, False


def source(bn):
    """-> (options [(value, label)], current value, set(value), idle only) for a list button, else None."""
    B = op.Show.op('buttons').module
    V = op.Visuals
    if bn == 'btn_chart':
        return _menu(op.Song.par.Chart, lambda: op.Song.op('setup').module.chart_changed(), idle=True)
    if bn == 'btn_key':
        return _menu(op.Song.par.Key, idle=True)
    if bn == 'btn_meter':
        return _menu(op.Song.par.Meter, idle=True)
    if bn == 'btn_mode':
        return _menu(op.Show.par.Mode)
    if bn == 'btn_format':
        return _menu(op.Config.par.Preset, idle=True)
    if bn == 'btn_clickevery':
        return _menu(op.Show.par.Clickevery)
    if bn == 'btn_spout':
        return _menu(op.Show.par.Share)
    if bn == 'btn_xtitle':
        return _menu(op.Config.par.Exporttitle)
    if bn == 'btn_xhuman':
        return _menu(op.Config.par.Exporthuman)
    if bn in ('btn_gtex', 'btn_gpstyle', 'btn_gview', 'btn_gmedium', 'btn_gaview'):
        G = V.op('galaxy')
        return _menu({'btn_gtex': G.par.Texture, 'btn_gpstyle': G.par.Particlestyle, 'btn_gview': G.par.View,
                      'btn_gmedium': G.par.Medium, 'btn_gaview': G.par.Attractorview}[bn])
    if bn == 'btn_nphrasing':
        return _menu(V.op('notation').par.Phrasing)
    if bn in ('btn_rtext', 'btn_rview', 'btn_rbirth', 'btn_rflow', 'btn_rrhythm'):
        R = V.op('recitation')
        return _menu({'btn_rtext': R.par.Recitation, 'btn_rview': R.par.View, 'btn_rbirth': R.par.Births,
                      'btn_rflow': R.par.Flow, 'btn_rrhythm': R.par.Rhythm}[bn])
    if bn in ('btn_hhero', 'btn_hlook', 'btn_hedges'):
        HR = V.op('heroes')
        return _menu({'btn_hhero': HR.par.Hero, 'btn_hlook': HR.par.Look, 'btn_hedges': HR.par.Edges}[bn])
    if bn == 'btn_hmorph':
        HR = V.op('heroes')
        return _levels(B.MORPH, min(B.MORPH, key=lambda m: abs(m[0] - HR.par.Morph.eval()))[0],
                       lambda v: setattr(HR.par, 'Morph', v))
    if bn == 'btn_hseep':
        HR = V.op('heroes')
        return _levels(B.SEEP, min(B.SEEP, key=lambda m: abs(m[0] - HR.par.Seep.eval()))[0],
                       lambda v: setattr(HR.par, 'Seep', v))
    if bn == 'btn_rsens':
        R = V.op('recitation')
        return _levels(B.SENS, min(B.SENS, key=lambda m: abs(m[0] - R.par.Sensitivity.eval()))[0],
                       lambda v: setattr(R.par, 'Sensitivity', v))
    if bn == 'btn_rguard':
        R = V.op('recitation')
        return _levels(B.GUARD, min(B.GUARD, key=lambda m: abs(m[0] - R.par.Guard.eval()))[0],
                       lambda v: setattr(R.par, 'Guard', v))
    if bn in B.MEDIUM_LEVELS:
        par, levels = B.MEDIUM_LEVELS[bn]
        G = V.op('galaxy')
        return _levels(levels, levels[B._level(bn)][0], lambda v: setattr(G.par, par, v))
    if bn == 'btn_me':
        L_ = V.op('landscape')
        combos = [(('outline', 'background'), 'Outline'), (('ghost', 'background'), 'Ghost'),
                  (('negative', 'background'), 'Negative'), (('outline', 'top_left'), 'Tile ↖'),
                  (('outline', 'top_right'), 'Tile ↗'), (('outline', 'bottom_left'), 'Tile ↙'),
                  (('outline', 'bottom_right'), 'Tile ↘')]
        cur = (L_.par.Mestyle.eval(), L_.par.Meplace.eval())
        if cur[1] != 'background':
            cur = ('outline', cur[1])

        def set_me(v):
            L_.par.Mestyle, L_.par.Meplace = v
        return combos, cur, set_me, False
    if bn == 'btn_take':
        P = op.Show.op('playback').module
        return ([(t, P.label(t)) for t in P.takes()], P.selected(),
                lambda v: op.Show.store('take_selected', v), True)
    return None


# ---------------------------------------------------------------- state
def is_open():
    return M()['open'] is not None


def open_for(bn):
    """Open the list for a button (if it is a list of three or more). -> True if it opened."""
    src = source(bn)
    if src is None or len(src[0]) < 3:
        return False
    if src[3] and L().state() != 'idle':
        return True                              # a list that can't change mid-take: swallow the click
    m = M()
    m.update(open=bn, query='', hi=0, top=0)
    opts = filtered()
    cur = src[1]
    for i, (v, _) in enumerate(opts):
        if v == cur:
            m['hi'] = i
    _scroll()
    _place(bn)
    return True


def close():
    M().update(open=None, query='', hi=0, top=0)
    p = op.Show.op('panel').op('picker')
    if p is not None:
        p.par.display = False


def filtered():
    m = M()
    if not m['open']:
        return []
    src = source(m['open'])
    if src is None:
        return []
    q = m['query'].lower()
    return [o for o in src[0] if q in str(o[1]).lower() or q in str(o[0]).lower()]


def _scroll():
    m = M()
    n = len(filtered())
    m['hi'] = max(0, min(m['hi'], n - 1))
    top = m.get('top', 0)
    if m['hi'] < top:
        top = m['hi']
    elif m['hi'] >= top + ROWS:
        top = m['hi'] - ROWS + 1
    m['top'] = max(0, min(top, max(0, n - ROWS)))


def _place(bn):
    pn = op.Show.op('panel')
    p, b = pn.op('picker'), pn.op(bn)
    if p is None or b is None:
        return
    W = pn.par.w.eval()
    h = (ROWS + 1) * ROW_H + 8
    x = min(max(4, b.par.x.eval()), W - LIST_W - 4)
    y = b.par.y.eval() + b.par.h.eval() + 18                 # just above the button (and its caption)
    y = min(y, pn.par.h.eval() - h - 4)
    p.par.x, p.par.y, p.par.w, p.par.h = x, y, LIST_W, h
    p.par.display = True


def pick_row(i):
    m = M()
    opts = filtered()
    k = m.get('top', 0) + i
    if 0 <= k < len(opts):
        _choose(opts[k][0])


def _choose(v):
    m = M()
    src = source(m['open'])
    close()
    if src is not None:
        src[2](v)


def key(k, ch):
    """A key while the list is open."""
    m = M()
    if not m['open']:
        return
    k = (k or '').lower()
    if k in ('esc', 'escape'):
        close()
    elif k in ('enter', 'return', 'numpadenter'):
        opts = filtered()
        if opts:
            _choose(opts[m['hi']][0])
    elif k == 'up':
        m['hi'] -= 1
        _scroll()
    elif k == 'down':
        m['hi'] += 1
        _scroll()
    elif k == 'pageup':
        m['hi'] -= ROWS
        _scroll()
    elif k == 'pagedown':
        m['hi'] += ROWS
        _scroll()
    elif k == 'backspace':
        m['query'] = m['query'][:-1]
        m['hi'] = 0
        _scroll()
    elif ch and len(ch) == 1 and ch.isprintable():
        m['query'] += ch
        m['hi'] = 0
        m['top'] = 0
        _scroll()


# ---------------------------------------------------------------- what the rows show (expressions)
def search_text():
    m = M()
    if not m['open']:
        return ''
    q = m['query']
    n = len(filtered())
    return ('⌕ ' + q + '▏    ' + ('%d' % n)) if q else '⌕ type to search   ·   Esc closes'


def row_label(i):
    m = M()
    opts = filtered()
    k = m.get('top', 0) + i
    if k >= len(opts):
        return ''
    src = source(m['open'])
    cur = src[1] if src else None
    lab = str(opts[k][1])
    if i == ROWS - 1 and len(opts) > m.get('top', 0) + ROWS:
        lab = '… %d more (type to narrow)' % (len(opts) - m.get('top', 0) - ROWS + 1)
    return ('●  ' if opts[k][0] == cur else '    ') + lab


def row_state(i):
    """0 empty, 1 a row, 2 the highlighted row."""
    m = M()
    k = m.get('top', 0) + i
    n = len(filtered())
    if k >= n:
        return 0
    return 2 if k == m['hi'] else 1
