"""Recitations: a text as syllables, spoken by the guitar (Recitation mode, after Victor Wooten's story of the
Flecktones playing the rhythm of the Pledge of Allegiance in the middle of a tune).

A recitation file (recitations/<id>.yaml) carries the text as written and the same text in a one-line
"syllable notation" that the player can edit by hand:

    text:      Living a good life is to strive to fill the world ...
    syllables: LIV-ing a GOOD LIFE | is to STRIVE | to FILL the WORLD ...

- `-` splits a word into syllables, a space splits words, `|` marks a phrase (a breath).
- UPPERCASE = a stressed syllable (sentence stress, as you'd say it), lowercase = unstressed.

`propose()` drafts the notation from plain text (pyphen for the written split, the CMU pronouncing dictionary for
lexical stress, function words unstressed); it's a draft to correct by ear. `Reciter` follows attacks.
"""
import math
import os
import re

import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
FOLDER = os.path.join(ROOT, 'recitations')

FUNCTION_WORDS = set("""a an the and or but nor so yet if of to in on at by for from with as is am are was were be been
being it its it's that this these those than then there their they them he she his her him we us our you your i me
my not do does did have has had will would shall should can could may might must""".split())


# ---------------------------------------------------------------- the notation
def parse(notation, text=''):
    """-> list of syllables: dict(i, text, said, stress, word, phrase, word_start, phrase_start, phrase_end).
    `text` (as written) supplies the display spelling (case, apostrophes, punctuation) when the words line up."""
    shown = [w for w in re.findall(r"[^\s]+", text)] if text else []
    out = []
    w_i = 0
    for p_i, phrase in enumerate([p.strip() for p in notation.split('|') if p.strip()]):
        for w_n, word in enumerate(phrase.split()):
            parts = word.split('-')
            spelled = shown[w_i] if w_i < len(shown) else word
            core = re.sub(r"^[^\w']+|[^\w']+$", '', spelled)
            if core.lower().replace("'", '') != ''.join(parts).lower().replace("'", ''):
                core = ''.join(parts).lower()                        # (the words don't line up: show the notation)
                spelled = core
            pieces, k = [], 0
            for j, s in enumerate(parts):
                n = len(s.replace("'", '')) + core[k:k + len(s)].count("'")
                piece = core[k:k + n] if j < len(parts) - 1 else core[k:]
                k += len(piece)
                pieces.append(piece)
            lead = spelled[:spelled.find(core)] if core in spelled else ''
            trail = spelled[spelled.find(core) + len(core):] if core in spelled else ''
            for j, s in enumerate(parts):
                out.append({'i': len(out), 'text': (lead if j == 0 else '') + pieces[j] + (trail if j == len(parts) - 1 else ''),
                            'said': s.lower(), 'stress': any(c.isupper() for c in s),
                            'word': w_i, 'phrase': p_i, 'word_start': j == 0,
                            'phrase_start': w_n == 0 and j == 0, 'phrase_end': False})
            w_i += 1
        out[-1]['phrase_end'] = True
    return out


def propose(text):
    """A first draft of the syllable notation for plain text (to correct by ear)."""
    import pyphen
    import cmudict
    d = cmudict.dict()
    h = pyphen.Pyphen(lang='en_US')
    phrases = [p for p in re.split(r'[,;:.!?]+', text) if p.strip()]
    out = []
    for ph in phrases:
        words = []
        for w in ph.split():
            key = re.sub(r"[^\w']", '', w).lower()
            parts = h.inserted(key.replace("'", '')).split('-') if key else [key]
            if "'" in key and len(parts) > 1 and key.endswith("n't"):
                parts = parts[:-1] + [parts[-1][:-2] + "n't"] if parts[-1].endswith('nt') else parts
            pron = d.get(key) or d.get(key.replace("'", ''))
            stresses = [ph_[-1] == '1' for ph_ in pron[0] if ph_[-1].isdigit()] if pron else [True] * len(parts)
            if len(stresses) != len(parts):
                stresses = ([True] + [False] * (len(parts) - 1)) if stresses and any(stresses) else [False] * len(parts)
            if key in FUNCTION_WORDS:
                stresses = [False] * len(parts)
            words.append('-'.join(p.upper() if s else p for p, s in zip(parts, stresses)))
        out.append(' '.join(words))
    return ' | '.join(out)


def load(rid):
    with open(os.path.join(FOLDER, rid + '.yaml'), encoding='utf-8') as f:
        r = yaml.safe_load(f)
    r['atoms'] = parse(r['syllables'], r.get('text', ''))
    r['notes'] = parse_rhythm(r['rhythm'])[0] if r.get('rhythm') else None
    return r


def check(r):
    """Problems with a recitation file (empty list = fine)."""
    errs = []
    for k in ('id', 'title', 'text', 'syllables'):
        if not r.get(k):
            errs.append('missing ' + k)
    atoms = parse(r.get('syllables', ''), r.get('text', ''))
    shown = ' '.join(a['text'] for a in atoms if a['word_start'])
    written = len(re.findall(r"[^\s]+", r.get('text', '')))
    words = len({a['word'] for a in atoms})
    if written != words:
        errs.append('text has %d words, syllables has %d' % (written, words))
    if r.get('rhythm'):
        try:
            notes, bars = parse_rhythm(r['rhythm'])
        except ValueError as e:
            return errs + [str(e)]
        if len(notes) != len(atoms):
            errs.append('rhythm has %d notes, the text %d syllables' % (len(notes), len(atoms)))
        meter = r.get('meter')
        if meter and any(abs(b - meter) > 1e-6 for b in bars):
            errs.append('rhythm bars %s are not %s quarters' % (bars, meter))
    return errs


# ---------------------------------------------------------------- a suggested rhythm
DURATIONS = {'w': 4.0, 'h': 2.0, 'q': 1.0, 'e': 0.5, 's': 0.25}
_TOKEN = re.compile(r'^([whqes])(\.?)(r?)(~?)$')


def parse_rhythm(text):
    """Michael's rhythm notation -> list of notes [{'q': quarters until the next note (rests after it included),
    'free': a rest or a fermata follows / it is held freely}], and the bars' lengths in quarters.
    `w h q e s` = whole .. sixteenth, `.` dotted, `r` a rest, `~` a fermata, `|` a bar line."""
    notes, bars, cur = [], [], 0.0
    for tok in text.replace('|', ' | ').split():
        if tok == '|':
            bars.append(cur)
            cur = 0.0
            continue
        mt = _TOKEN.match(tok)
        if not mt:
            raise ValueError('rhythm: %r is not a note (w h q e s, . r ~)' % tok)
        q = DURATIONS[mt.group(1)] * (1.5 if mt.group(2) else 1.0)
        cur += q
        if mt.group(3):                                  # a rest: it lengthens the gap before the next note
            if notes:
                notes[-1]['q'] += q
                notes[-1]['free'] = True
            continue
        notes.append({'q': q, 'free': bool(mt.group(4))})
    if cur:
        bars.append(cur)
    return notes, bars


# ---------------------------------------------------------------- following the guitar
class Reciter:
    """Moves through the recitation, one unit (a syllable, or a word) per attack, forgiving the live guitar.

    Free (no rhythm): attacks closer than `min_gap` count once; a breath right after the second-to-last syllable
    of a phrase fills in the missed last one. Never backwards, never past the end.

    Guided (a suggested rhythm, `rhythm` = parse_rhythm notes, one per syllable): the tempo follows the player
    (the beat = recent gaps / their notated lengths, so rubato, accelerando and ritardando are fine). An attack
    that comes far too soon for the unit being spoken (under `early` of its expected gap) is a double, ignored; a
    gap that clearly fits two units (and not one) means one was missed: both are born. Rests and fermatas are
    free: any length, no tempo learned from them, nothing caught up across them. `tempo` (bpm, the quarter): the
    beat starts there and stays within `rubato` x of it.
    nudge(+1 / -1) from a key or pedal. Units passed over wait in `filled` for the visuals to give them a colour."""

    def __init__(self, atoms, min_gap=0.07, breath=0.6, slack=1, resync=True, rhythm=None, unit='syllable',
                 early=0.4, catch_up=True, tempo=None, rubato=1.6):
        self.atoms, self.min_gap, self.breath, self.slack, self.resync = atoms, min_gap, breath, slack, resync
        self.rhythm = rhythm if rhythm and len(rhythm) == len(atoms) else None
        self.unit, self.early, self.catch_up = unit, early, catch_up
        self.pos = 0                      # syllables spoken so far
        self.last = None                  # time of the last unit's attack
        self.last_unit = None             # (first syllable, end) of the last unit spoken
        # the selected tempo anchors the quarter note (guided): the player's tempo is followed, but only within
        # `rubato` x of it either way, so a misfire can't drag the beat somewhere absurd
        self.anchor = 60.0 / tempo if tempo else None
        self.rubato = max(1.05, rubato)
        self.beat = self.anchor           # seconds per quarter (guided)
        self.samples = []
        self.log = []                     # (time, syllable index, note) per spoken syllable
        self.filled = []                  # syllables passed over without an attack (missed, nudged)

    @property
    def done(self):
        return self.pos >= len(self.atoms)

    def _phrase_starts(self):
        return [a['i'] for a in self.atoms if a['phrase_start']] + [len(self.atoms)]

    def _unit_end(self, i):
        j = i + 1
        if self.unit == 'word':
            while j < len(self.atoms) and not self.atoms[j]['word_start']:
                j += 1
        return j

    def _span(self, i, j):
        """Notated quarters from syllable i to syllable j, and whether a rest / fermata lies inside."""
        notes = self.rhythm[i:j]
        return sum(n['q'] for n in notes), any(n['free'] for n in notes)

    def onset(self, t, note=None):
        """An attack at time t (seconds). Returns the syllables it gave birth to (a list; empty = not counted)."""
        if self.last is not None and t - self.last < self.min_gap:
            return []
        gap = None if self.last is None else t - self.last
        if self.rhythm and gap is not None and self.last_unit and not self.done:
            a, b = self.last_unit
            q, free = self._span(a, b)
            if self.beat:
                expect = q * self.beat
                floor = 0.3 * self.beat if free else self.early * expect
                if gap < floor:
                    return []                                 # far too soon for this note: a double
                if self.catch_up and not free and gap > 1.6 * expect:
                    e2 = self._unit_end(b)
                    q2, free2 = self._span(a, e2)
                    two = q2 * self.beat
                    if not free2 and e2 < len(self.atoms) and abs(math.log(gap / two)) < 0.18 \
                            and abs(math.log(gap / two)) < abs(math.log(gap / expect)) - 0.3:
                        self.filled += list(range(b, e2))     # one was missed: born with this one
                        self.pos = e2
            sample = gap / q
            ok = not free and gap >= self.min_gap and (not self.beat or 0.5 < gap / (q * self.beat) < 2.0)
            if self.anchor:
                ok = ok and self.anchor / self.rubato <= sample <= self.anchor * self.rubato
            if ok:
                self.samples = (self.samples + [sample])[-4:]
                self.beat = sorted(self.samples)[len(self.samples) // 2]
        elif not self.rhythm and self.resync and gap is not None and gap >= self.breath \
                and 0 < self.pos < len(self.atoms):
            nxt = min(s for s in self._phrase_starts() if s >= self.pos)
            if 0 < nxt - self.pos <= self.slack and nxt < len(self.atoms):
                self.filled += list(range(self.pos, nxt))     # missed the end of a phrase: fill it in
                self.pos = nxt
        if self.done:
            return []
        self.last = t
        i = self.pos
        j = self._unit_end(i)
        self.pos = j
        self.last_unit = (i, j)
        self.log = [e for e in self.log if e[1] < i] + [(t, k, note) for k in range(i, j)]
        return list(range(i, j))

    def nudge(self, d):
        new = max(0, min(len(self.atoms), self.pos + d))
        if new > self.pos:
            self.filled += list(range(self.pos, new))
        self.pos = new
        self.log = [e for e in self.log if e[1] < self.pos]
        self.filled = [i for i in self.filled if i < self.pos]
        self.last_unit = (max(0, self.pos - 1), self.pos) if self.pos else None

    def take_filled(self):
        out, self.filled = self.filled, []
        return out


# ---------------------------------------------------------------- the shape: grow (a plant you can read)
def grow_layout(atoms, measure, tilt=14.0, row=4.2, pad=0.6, aspect=None):
    """Positions for every syllable, in an abstract space (y up, units = the font's em), before fitting to a frame.
    A stem grows straight up; each breath (phrase) is a leaf-line on alternate sides, tilted up and away from the
    stem, always read left to right; the last breath crowns the stem, with the bloom above it.
    `measure(text, stressed)` -> (width, height). `aspect` (height / width of the frame): space the rows so the grown
    plant fills a frame of that shape (a tall 9:16 plant, a wide 16:9 one). Returns dict(syl=[per atom: x, y, angle, w, h, side],
    nodes=[(x, y) stem node per phrase], lines=[(x0, y0, x1, y1, stem_x, stem_y) per phrase], top=(x, y) bloom)."""
    import math
    phrases = sorted({a['phrase'] for a in atoms})
    sp = measure(' ', False)[0]
    if aspect and len(phrases) > 1:
        lens = []
        for p in phrases:
            ph = [a for a in atoms if a['phrase'] == p]
            lens.append(sum(measure(a['text'], a['stress'])[0] + (sp if (a['word_start'] and a is not ph[0]) else 0)
                            for a in ph) * math.cos(math.radians(tilt)))
        right = max([L for k, L in enumerate(lens[:-1]) if k % 2 == 0] + [lens[-1] / 2]) + pad
        left = max([L for k, L in enumerate(lens[:-1]) if k % 2 == 1] + [lens[-1] / 2]) + pad
        want = (right + left) * aspect - 6.0              # the bloom above, the ground below
        row = max(row, want / (len(phrases) - 1))
    syl = [None] * len(atoms)
    nodes, lines = [], []
    for k, p in enumerate(phrases):
        ph = [a for a in atoms if a['phrase'] == p]
        parts = [(a, (sp if (a['word_start'] and a is not ph[0]) else 0.0)) + measure(a['text'], a['stress']) for a in ph]
        L = sum(g + w for _, g, w, _ in parts)
        y = k * row
        last = k == len(phrases) - 1
        if last:                                    # the crown: centred on the stem
            side, ang = 0, 0.0
            x0, y0 = -L / 2.0, y
        elif k % 2 == 0:                            # right of the stem, rising to the right
            side, ang = 1, tilt
            x0, y0 = pad, y
        else:                                       # left of the stem, read toward it (rising to the left)
            side, ang = -1, -tilt
            th = math.radians(ang)
            x0, y0 = -pad - L * math.cos(th), y - L * math.sin(th)
        th = math.radians(ang)
        d = (math.cos(th), math.sin(th))
        s = 0.0
        for a, g, w, h in parts:
            s += g
            syl[a['i']] = {'x': x0 + d[0] * s, 'y': y0 + d[1] * s, 'angle': ang, 'w': w, 'h': h, 'side': side,
                           'phrase': p}
            s += w
        x1, y1 = x0 + d[0] * L, y0 + d[1] * L
        sx = 0.0
        sy = y - 0.35 if not last else y - 0.5
        nodes.append((sx, sy))
        lines.append((x0, y0, x1, y1, sx, sy))
    top = (0.0, (len(phrases) - 1) * row + 3.4)
    return {'syl': syl, 'nodes': nodes, 'lines': lines, 'top': top, 'base': (0.0, -1.2)}


# ---------------------------------------------------------------- the shape: guitar (the text climbs the strings)
GUITARS = {
    # Loog Mini acoustic (Michael's "Db guitar": mint creme, white pickguard): 3 strings G B E, 390 mm scale,
    # 15 frets, 565 x 176.5 mm, 3-in-line white tuners. Millimetres; x from the bridge saddle toward the headstock.
    'loog_mini': {'strings': ['G', 'B', 'E'], 'scale': 390.0, 'frets': 15, 'length': 565.0, 'width': 176.5,
                  'colour': 'Db', 'spacing_bridge': 17.0, 'spacing_nut': 11.0, 'neck_joint': 168.0,
                  'body_start': -70.0, 'headstock': 80.0, 'tuners': 3},
}


def guitar_layout(atoms, measure, model='loog_mini', fill=0.9):
    """Where each syllable sits on the guitar: breath k runs along string k % strings, in section k // strings of
    the strings' length (bridge -> nut), so the sentence climbs toward the headstock. Each syllable lies flat on
    the guitar just above its string, read toward the headstock. Returns dict(syl=[per atom: string, xa, xb,
    y (baseline, mm across the neck, + toward the low string's side), h (text height, mm)], guitar=model)."""
    g = GUITARS[model]
    S = len(g['strings'])
    L = g['scale']
    phrases = sorted({a['phrase'] for a in atoms})
    sections = -(-len(phrases) // S)
    lo, hi = 8.0, L - 6.0
    sp = measure(' ', False)[0]

    def spacing(x):
        return g['spacing_bridge'] + (g['spacing_nut'] - g['spacing_bridge']) * x / L

    def string_y(s, x):                    # s = 0 is the lowest string (G), drawn on the top side (+y)
        return ((S - 1) / 2.0 - s) * spacing(x)

    syl = [None] * len(atoms)
    for k, p in enumerate(phrases):
        s, sec = k % S, k // S
        xa0 = lo + (hi - lo) * sec / sections
        xb0 = lo + (hi - lo) * (sec + 1) / sections
        ph = [a for a in atoms if a['phrase'] == p]
        ems = [(a, (sp if (a['word_start'] and a is not ph[0]) else 0.0)) + measure(a['text'], a['stress'])
               for a in ph]
        total = sum(g_ + w for _, g_, w, _ in ems)
        mid = (xa0 + xb0) / 2
        em = min(0.62 * spacing(mid), (xb0 - xa0) * fill / total)     # mm per em: fit the lane and the section
        x = xa0 + ((xb0 - xa0) - total * em) / 2
        for a, g_, w, h in ems:
            x += g_ * em
            xa, xb = x, x + w * em
            yb = string_y(s, (xa + xb) / 2) + 0.12 * spacing((xa + xb) / 2)
            syl[a['i']] = {'string': s, 'xa': xa, 'xb': xb, 'y': yb, 'h': h * em, 'phrase': p, 'em': em}
            x = xb
    return {'syl': syl, 'guitar': g, 'model': model, 'string_y': string_y}


# ---------------------------------------------------------------- the shape: calligram (the text IS the guitar)
def loog_silhouette(stretch=1.7, neck_stretch=2.2):
    """The Loog Mini's outline, upright, as horizontal spans: millimetres, x = 0 on the centre line, y up from the
    tail of the body to the nut. `stretch` widens the body (looseness, so lines are long enough to read);
    `neck_stretch` widens the neck the same way. Returns dict(spans(y0, y1) -> [(x0, x1)], hole (cx, cy, r),
    strings [x...], top (nut y), body_top, head (cx, cy, r) for the colour wheel)."""
    import math
    g = GUITARS['loog_mini']
    body_len = g['neck_joint'] - g['body_start'] + 6          # 244 mm
    w = g['width'] * stretch
    # two bouts as ellipses (stretched across, so the lines are long enough to read): the lower one from the tail,
    # the upper one up to the neck joint, meeting at a waist
    al, au = 0.31 * body_len, 0.25 * body_len
    bouts = [(al, w / 2, al), (body_len - au, w / 2 * 0.80, au)]      # (centre y, half width, half height)
    neck_w = 44.0 * neck_stretch
    nut = body_len + (g['scale'] - g['neck_joint'])           # the neck above the body, to the nut

    def half(y):
        if y < 0 or y > nut:
            return 0.0
        hs = [b * math.sqrt(max(0.0, 1 - ((y - c) / a) ** 2)) for c, b, a in bouts]
        body = max(hs)
        if body > 0:
            k = 0.05                                           # smooth union of the bouts: a soft waist
            body = min(w / 2, k * w * math.log(sum(math.exp(v / (w * k)) for v in hs)))
            body = max(body, max(hs))
        return max(body if y <= body_len else 0.0, neck_w / 2 if y >= body_len - 2 * au else 0.0)

    hole = (0.0, body_len - au * 0.95, 26.0 * stretch * 0.95)

    def spans(y0, y1):
        h = min(half(y0 + (y1 - y0) * t) for t in (0.0, 0.25, 0.5, 0.75, 1.0))
        if h <= 0:
            return []
        out = [(-h, h)]
        cx, cy, r = hole
        yy = min(max(cy, y0), y1)                              # the hole's widest point inside the band
        if abs(yy - cy) < r:
            c = math.sqrt(r * r - (yy - cy) ** 2) + 4.0
            out = [(a, b) for a, b in ((-h, cx - c), (cx + c, h)) if b - a > 8.0]
        return out

    S = len(g['strings'])
    sp = 11.0 * neck_stretch
    return {'spans': spans, 'half': half, 'hole': hole, 'top': nut, 'body_top': body_len,
            'strings': [((S - 1) / 2.0 - s) * sp for s in range(S)],
            'head': (0.0, nut + 0.55 * neck_w + 30.0, 0.55 * neck_w + 22.0)}


OVERHANG = 0.15        # a lone syllable may cross the (faint) outline by this share of its width


def calligram_layout(atoms, measure, shape, em, flow='up', lead=1.32, margin=6.0):
    """Lines of the recitation filling the shape at `em` mm per em (lines read left to right; `flow` 'up' stacks
    them from the tail toward the nut, 'down' from the nut toward the tail). Words break between syllables, with a
    hyphen. Returns (placed, fits): placed = per atom dict(x, y (baseline), text (with a hyphen when broken), line)
    or None when it ran out of room; fits = whether every syllable found room."""
    lh = lead * em * 1.3                                       # room for stressed (1.3x) syllables
    y = margin if flow == 'up' else shape['top'] - margin - lh
    placed = [None] * len(atoms)
    i, line = 0, 0
    sp = measure(' ', False)[0] * em
    hy = measure('-', False)[0] * em
    while i < len(atoms):
        if (flow == 'up' and y + lh > shape['top'] - margin) or (flow == 'down' and y < margin):
            return placed, False
        for (x0, x1) in shape['spans'](y, y + lh):
            row = []
            x = 0.0
            while i < len(atoms):
                a = atoms[i]
                gap = sp if (a['word_start'] and row) else 0.0
                w = measure(a['text'], a['stress'])[0] * em
                cont = i + 1 < len(atoms) and not atoms[i + 1]['word_start']
                need = gap + w + (hy if cont else 0.0)
                if x + need > (x1 - x0) and row:
                    break
                if x + need > (x1 - x0) and (x1 - x0) < (1.0 - OVERHANG) * w:
                    break                                      # too narrow even for this syllable: the next span
                row.append([a, x + gap, w])
                x += gap + w
                i += 1
            if not row:
                continue
            free = (x1 - x0) - x
            gaps = [k for k, (a, _, _) in enumerate(row) if k and a['word_start']]
            if gaps and free / len(gaps) < 2.2 * sp and i < len(atoms):
                for k, r in enumerate(row):                    # justify: the shape's edge stays crisp
                    r[1] += free * sum(1 for g in gaps if g <= k) / len(gaps)
                off = 0.0
            else:
                off = free / 2                                 # centre a short line
            for k, (a, xo, w) in enumerate(row):
                text = a['text']
                last = k == len(row) - 1
                if last and i < len(atoms) and not atoms[i]['word_start']:
                    text += '-'
                placed[a['i']] = {'x': x0 + off + xo, 'y': y + 0.18 * lh, 'text': text, 'line': line, 'w': w,
                                  'band': (y, y + lh)}
        y = y + lh if flow == 'up' else y - lh
        line += 1
    return placed, True


def fit_calligram(atoms, measure, shape, flow='up', lo=2.0, hi=60.0):
    """The largest em (mm) at which the whole recitation fits the shape."""
    for _ in range(30):
        mid = (lo + hi) / 2
        if calligram_layout(atoms, measure, shape, mid, flow)[1]:
            lo = mid
        else:
            hi = mid
    return lo


def calligram_frame(W, H):
    """How the calligram sits in a W x H frame (the engine draws it this way): (scale px/mm, x(mm) -> px,
    y(mm) -> px from the BOTTOM, the shape)."""
    shape = loog_silhouette()
    hx, hy, hr = shape['head']
    top = hy + hr * 1.25
    half_max = max(shape['half'](shape['body_top'] * t / 100.0) for t in range(101))
    sc = min((H * 0.94) / top, (W * 0.92) / (2 * half_max))
    return sc, (lambda x: W / 2.0 + x * sc), (lambda y: H * 0.03 + y * sc), shape


def free_areas(W, H, pad=0.025):
    """The clear areas the calligram leaves, beside the neck between the colour wheel and the body (where an
    export's title and inset camera go): dict(left=(x0, y0, x1, y1), right=...), pixels from the TOP left."""
    sc, X, Y, shape = calligram_frame(W, H)
    hx, hy, hr = shape['head']
    neck = shape['half'](shape['top'] - 1.0)
    p = pad * min(W, H)
    top = H - Y(hy - hr * 1.05) + p                    # just below the wheel
    bottom = H - Y(shape['body_top']) - p             # just above the body
    return {'left': (0.05 * W, top, X(-neck) - 2 * p, bottom), 'right': (X(neck) + 2 * p, top, 0.95 * W, bottom)}
