import os
import shutil
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))
import exportgraph as eg  # noqa: E402


def test_graph_shapes():
    g, lab = eg.build(1080, 1920)
    assert lab == 'vout' and '[1:v]' not in g and 'drawtext' not in g
    g, _ = eg.build(1080, 1920, layout='split', title='title_line', has_camera=True)
    assert 'vstack' in g and g.count('drawtext') == 2
    g, _ = eg.build(1920, 1080, layout='split', has_camera=True)
    assert 'hstack' in g
    g, _ = eg.build(1080, 1920, layout='ghost', has_camera=False)        # no camera file: no human layout
    assert '[1:v]' not in g


def test_title_stays_above_reels_captions():
    f = eg.title_filters(1080, 1920, 'lower', 1.0, 6.0, True)
    ys = [int(x.split(':')[0]) for x in f.split(':y=')[1:]]
    assert max(ys) < 1920 * 0.76


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='ffmpeg not installed')
def test_ffmpeg_accepts_every_combination(tmp_path):
    run = lambda *a: subprocess.run(['ffmpeg', '-loglevel', 'error', '-y'] + list(a), cwd=tmp_path, check=True)
    run('-f', 'lavfi', '-i', 'testsrc2=s=360x640:r=10:d=1', 'take.mp4')
    run('-f', 'lavfi', '-i', 'smptebars=s=320x240:r=10:d=1', 'cam.mp4')
    font = next((f for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',) if os.path.exists(f)), None)
    if font is None:
        pytest.skip('no font')
    for n in ('title', 'line'):
        shutil.copyfile(font, tmp_path / (n + '.ttf'))
        (tmp_path / (n + '.txt')).write_text("Solar · 100% it's")
    for layout in eg.LAYOUTS:
        for title in eg.TITLES:
            g, lab = eg.build(540, 960, layout, title, seconds=1, has_camera=True)
            run('-i', 'take.mp4', '-i', 'cam.mp4', '-filter_complex', g, '-map', '[%s]' % lab, '-frames:v', '1',
                '%s_%s.png' % (layout, title))


def test_recitation_areas_keep_title_and_inset_clear():
    import recitation as rc
    w, h = 1080, 1920
    areas = rc.free_areas(w, h)
    x, y, iw, ih, b = eg.inset_box(w, h, eg.SHARE['inset'], 'top_right', areas['right'])
    x0, y0, x1, y1 = areas['right']
    assert x0 <= x and x + iw + 2 * b <= x1 and y0 <= y and y + ih + 2 * b <= y1
    g = eg.title_layout(w, h, 'lower', 1.0, True, None, areas['left'], (11, 17))
    lx0, ly0, lx1, ly1 = areas['left']
    assert g['x'] >= lx0 and g['x'] + eg.TITLE_EM * 11 * g['fs_title'] <= lx1 + 1
    assert ly0 <= g['y_title'] and g['y_line'] + g['fs_line'] <= ly1
