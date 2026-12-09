"""Heroes (Heroes mode): whose portrait a tune's outline belongs to.

heroes/<id>.yaml holds the hero's name, aliases (matched against a chart's composer), the portrait's LOCAL path
(heroes/images/ is git-ignored: photos never go in the public repo), where the photo came from, its licence and
the credit line to put with anything made from it. A chart can name its `hero:`; otherwise its composer picks one.
"""
import os

import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
FOLDER = os.path.join(ROOT, 'heroes')
REQUIRED = ('id', 'name', 'portrait', 'source', 'credit')


def ids():
    return sorted(f[:-5] for f in os.listdir(FOLDER) if f.endswith('.yaml')) if os.path.isdir(FOLDER) else []


def load(hid):
    with open(os.path.join(FOLDER, hid + '.yaml'), encoding='utf-8') as f:
        return yaml.safe_load(f)


def check(h):
    errs = ['missing ' + k for k in REQUIRED if not h.get(k)]
    src = h.get('source') or {}
    for k in ('page', 'author', 'licence'):
        if not src.get(k):
            errs.append('source: missing ' + k)
    if h.get('portrait') and not str(h['portrait']).replace('\\', '/').startswith('heroes/images/'):
        errs.append('portrait must live in heroes/images/ (git-ignored)')
    if h.get('outline') not in (None, 'edges', 'alpha'):
        errs.append('outline: edges or alpha')
    return errs


def for_chart(chart):
    """The hero id for a chart: its `hero:`, else the first hero whose name or alias matches its composer."""
    if chart.get('hero'):
        return chart['hero']
    comp = (chart.get('composer') or '').strip().lower()
    for hid in ids():
        h = load(hid)
        names = [h.get('name', '')] + list(h.get('aliases') or [])
        if comp and any(n.strip().lower() == comp for n in names):
            return hid
    return None


def portrait_path(h):
    p = os.path.join(ROOT, h['portrait'])
    return p if os.path.exists(p) else None
