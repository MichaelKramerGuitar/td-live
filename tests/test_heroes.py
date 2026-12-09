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
