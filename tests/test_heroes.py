import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))
import chartlib as cl  # noqa: E402
import heroes  # noqa: E402


def test_every_hero_file_is_complete():
    assert heroes.ids()
    for hid in heroes.ids():
        assert heroes.check(heroes.load(hid)) == [], hid


def test_voyage_finds_its_hero():
    c = cl.load_chart(os.path.join(cl.ROOT, 'charts', 'voyage.yaml'))
    assert heroes.for_chart(c) == 'kenny_barron'
    assert heroes.for_chart({'composer': 'Kenny Barron'}) == 'kenny_barron'      # by composer, no hero: field
    assert heroes.for_chart({'composer': 'Sam Rivers'}) is None


def test_only_shareable_portraits_are_committed():
    """Photos stay out of git unless their licence allows sharing them and a hero file credits them."""
    import subprocess
    ignore = open(os.path.join(heroes.ROOT, '.gitignore'), encoding='utf-8').read()
    assert 'heroes/images/*' in ignore
    allowed = [l[1:].strip() for l in ignore.splitlines() if l.startswith('!heroes/images/')]
    credited = {heroes.load(h)['portrait']: heroes.load(h) for h in heroes.ids()}
    for path in allowed:
        assert path in credited, path + ' is committed but no hero file credits it'
        assert heroes.shareable(credited[path]), path + ' is committed but its licence does not allow sharing'
    try:
        tracked = subprocess.run(['git', 'ls-files', 'heroes/images'], cwd=heroes.ROOT, capture_output=True,
                                 text=True).stdout.split()
    except OSError:
        return
    assert set(tracked) <= set(allowed)


def test_outline_traces_the_portrait():
    import sys
    sys.path.insert(0, os.path.join(heroes.ROOT, 'tools'))
    import portrait
    h = heroes.load('kenny_barron')
    path = os.path.join(heroes.ROOT, h['portrait'])
    if not os.path.exists(path):
        return
    o = portrait.outline(path, crop=(0, 0, 0.66, 1))
    assert len(o['points']) > 1500 and (o['kind'] == 0).sum() == 900
    assert 0.2 < (o['mask'] > 0).mean() < 0.7          # the figure, not the whole frame or a speck


def test_calabi_yau_mapping_and_surface():
    import sys
    sys.path.insert(0, os.path.join(heroes.ROOT, 'tools'))
    import calabi_yau as cy
    # Voyage visits every role: F home, Db major-third cohort, D minor-third cohort, Eb near, E far
    assert [cy.n_for('F', k) for k in ('F', 'Db', 'D', 'Eb', 'E')] == [5, 3, 4, 2, 6]
    P, pid = cy.surface(5, res=8)
    assert P.shape == (25 * 64, 3) and pid.max() == 24
    import numpy as np
    assert np.isfinite(P).all() and abs(np.abs(P).max() - 1) < 1e-9
