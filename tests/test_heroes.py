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


def test_portraits_never_in_git():
    ignore = open(os.path.join(heroes.ROOT, '.gitignore'), encoding='utf-8').read()
    assert 'heroes/images/' in ignore
