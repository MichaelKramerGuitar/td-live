import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))
import recitation as rc  # noqa: E402


def good_life():
    return rc.load('good_life')


def play(r, phrase_lengths, eighth=0.25, breath=0.8, drop=(), double=()):
    """Fake attacks: 8th notes, a breath between phrases; drop / double the attacks at these indices."""
    t, k, events = 0.0, 0, []
    for n in phrase_lengths:
        for _ in range(n):
            if k not in drop:
                events.append(t)
                if k in double:
                    events.append(t + 0.03)
            t += eighth
            k += 1
        t += breath
    rec = rc.Reciter(r['atoms'])
    for e in events:
        rec.onset(e)
    return rec


def lengths(r):
    out = {}
    for a in r['atoms']:
        out[a['phrase']] = out.get(a['phrase'], 0) + 1
    return [out[p] for p in sorted(out)]


def test_file_is_clean():
    r = good_life()
    assert rc.check(r) == []
    assert len(r['atoms']) == 27
    assert lengths(r) == [5, 3, 4, 6, 5, 4]
    shown = ' '.join(a['text'] for a in r['atoms'])
    assert shown.startswith('Liv ing a good life') and shown.endswith("would n't be there if we were gone.")
    assert [a['text'] for a in r['atoms'] if a['stress']][:4] == ['Liv', 'good', 'life', 'strive']


def test_clean_performance():
    r = good_life()
    rec = play(r, lengths(r))
    assert rec.done and [e[1] for e in rec.log] == list(range(27))


def test_double_trigger_counts_once():
    r = good_life()
    rec = play(r, lengths(r), double={3, 10})
    assert rec.done and len(rec.log) == 27


def test_missed_attack_resyncs_at_the_breath():
    r = good_life()
    rec = play(r, lengths(r), drop={7})               # the last syllable of "is to STRIVE"
    assert rec.done                                   # the breath after it caught us up
    assert 7 not in [e[1] for e in rec.log] and 7 in rec.filled     # ... and it is filled in, not left blank


def test_a_pause_inside_a_phrase_never_goes_back():
    r = good_life()
    rec = rc.Reciter(r['atoms'])
    for k, t in enumerate([0.0, 0.25, 0.5, 0.75, 1.0, 1.8, 3.0]):   # "Liv-ing a good life | is", pause, "to"
        rec.onset(t)
    assert rec.pos == 7 and [e[1] for e in rec.log] == list(range(7))


def test_the_last_words_are_never_skipped():
    r = good_life()
    rec = rc.Reciter(r['atoms'])
    for k in range(25):                                    # up to "if we", then a long pause
        rec.onset(k * 0.25)
    assert rec.onset(25 * 0.25 + 2.0) == 25                 # "were" ...
    assert rec.onset(26 * 0.25 + 2.0) == 26 and rec.done    # ... "gone." still spoken


def test_nudge():
    r = good_life()
    rec = rc.Reciter(r['atoms'])
    rec.onset(0.0)
    rec.nudge(+2)
    assert rec.onset(0.3) == 3
    rec.nudge(-1)
    assert rec.pos == 3


def test_propose_drafts_the_notation():
    r = good_life()
    try:
        d = rc.propose(r['text'])
    except ImportError:
        return
    assert d.startswith('LIV-ing a GOOD LIFE') and "WOULD-n't" in d


def test_guitar_layout_climbs_the_strings():
    r = good_life()
    meas = lambda text, stressed: (0.6 * len(text) * (1.3 if stressed else 1.0), 1.3 if stressed else 1.0)
    lay = rc.guitar_layout(r['atoms'], meas, 'loog_mini')
    first = {}
    for a in r['atoms']:
        first.setdefault(a['phrase'], lay['syl'][a['i']])
    assert [first[p]['string'] for p in range(6)] == [0, 1, 2, 0, 1, 2]      # G B E, then G B E up the neck
    assert all(first[p]['xa'] < first[p + 3]['xa'] for p in range(3))       # breaths 4-6 nearer the headstock
    for a in r['atoms']:                                                     # every syllable stays on the strings
        s = lay['syl'][a['i']]
        assert 0 < s['xa'] < s['xb'] < lay['guitar']['scale']


def test_calligram_fills_the_guitar():
    r = good_life()
    meas = lambda text, stressed: (0.6 * len(text) * (1.3 if stressed else 1.0), 1.3 if stressed else 1.0)
    shape = rc.loog_silhouette()
    for flow in ('down', 'up'):
        em = rc.fit_calligram(r['atoms'], meas, shape, flow)
        placed, ok = rc.calligram_layout(r['atoms'], meas, shape, em, flow)
        assert ok and all(p is not None for p in placed)
        assert not rc.calligram_layout(r['atoms'], meas, shape, em * 1.15, flow)[1]     # the largest size that fits
        for a, p in zip(r['atoms'], placed):                    # inside the outline, clear of the soundhole
            slack = rc.OVERHANG * p['w'] + 1e-6                 # a lone syllable may overhang the faint outline
            assert any(x0 - slack <= p['x'] and p['x'] + p['w'] <= x1 + slack for x0, x1 in shape['spans'](*p['band']))
    down = rc.calligram_layout(r['atoms'], meas, shape, rc.fit_calligram(r['atoms'], meas, shape, 'down'), 'down')[0]
    assert down[0]['y'] > down[-1]['y']                          # down: "Living" at the top, "gone." at the bottom
