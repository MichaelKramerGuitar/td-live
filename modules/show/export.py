# Export (Text DAT /project1/show/export, synced to this file).
# Takes are Hap .mov: perfect for recording, but most players can't open them. Export turns the selected take
# into an H.264 + AAC .mp4 in Exports/, upscaled to 1080p (1920x1080 landscape, 1080x1920 portrait), playable
# anywhere and ready for YouTube / Instagram. Add-ons (Config > Export, buttons TITLE and HUMAN): the tune's title and
# one line fading in at the start, and the camera recorded next to the take as an inset, a split or a ghost
# (tools/exportgraph.py builds the ffmpeg graph). Uses ffmpeg (Config > Ffmpeg, or found automatically), running in
# the background so TouchDesigner keeps going.
import glob
import os
import shutil
import subprocess
import threading
import time

_JOB = {'proc': None, 'out': '', 'done_at': 0, 'error': '', 'dur': 0.0, 'pos': 0.0, 'started': 0.0}


def find_ffmpeg():
    p = op.Config.par.Ffmpeg.eval().strip()
    if p and os.path.exists(p):
        return p
    home = os.path.expanduser('~')
    for c in [shutil.which('ffmpeg')] + \
            glob.glob(home + '/AppData/Local/Microsoft/WinGet/Links/ffmpeg.exe') + \
            glob.glob(home + '/AppData/Local/Microsoft/WinGet/Packages/*FFmpeg*/*/bin/ffmpeg.exe') + \
            glob.glob('C:/ffmpeg*/bin/ffmpeg.exe') + glob.glob('C:/Program Files/ffmpeg*/bin/ffmpeg.exe'):
        if c and os.path.exists(c):
            return c
    return None


def busy():
    return _JOB['proc'] is not None and _JOB['proc'].poll() is None


def export_selected():
    if busy():
        return
    sel = op.Show.op('playback').module.selected()
    if not sel:
        return
    ff = find_ffmpeg()
    if not ff:
        _JOB['error'] = 'need ffmpeg'
        _JOB['done_at'] = time.time()
        return
    src = os.path.join(project.folder, sel)
    folder = os.path.join(project.folder, 'Exports')
    os.makedirs(folder, exist_ok=True)
    portrait = 'portrait' in os.path.basename(sel)
    w, h = (1080, 1920) if portrait else (1920, 1080)
    graph, cwd, tag, cam = addons(sel, w, h)
    out = os.path.join(folder, os.path.basename(sel)[:-4] + '_%dx%d%s.mp4' % (w, h, tag))
    cmd = [ff, '-y', '-loglevel', 'error', '-nostats', '-progress', 'pipe:1', '-i', src]
    if cam:
        cmd += ['-i', cam]
    cmd += ['-filter_complex', graph, '-map', '[vout]', '-map', '0:a?',
            '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-profile:v', 'high',
            '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', out]
    flags = 0x08000000 if os.name == 'nt' else 0     # CREATE_NO_WINDOW: no console popping up
    proc = subprocess.Popen(cmd, creationflags=flags, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            stdin=subprocess.DEVNULL, text=True, bufsize=1, cwd=cwd)
    _JOB.update(proc=proc, out=out, error='', done_at=0, dur=_duration(ff, src), pos=0.0, started=time.time())
    threading.Thread(target=_watch, args=(proc,), daemon=True).start()


# ---------------------------------------------------------------- add-ons: the title, the human
FONTS = {'title': ['C:/Windows/Fonts/segoeuib.ttf', 'C:/Windows/Fonts/arialbd.ttf'],
         'line': ['C:/Windows/Fonts/segoeuil.ttf', 'C:/Windows/Fonts/segoeui.ttf', 'C:/Windows/Fonts/arial.ttf']}


def take_info(sel):
    import json
    try:
        with open(os.path.join(project.folder, sel[:-4] + '.json'), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def camera_file(sel):
    p = os.path.join(project.folder, sel[:-4] + '_cam.mov')
    return p if os.path.exists(p) and os.path.getsize(p) > 0 else None


def addons(sel, w, h):
    """-> (filtergraph, scratch folder ffmpeg runs in, file-name tag, camera file or None)."""
    import exportgraph as eg
    C = op.Config
    info = take_info(sel)
    title = C.par.Exporttitle.eval()
    layout = C.par.Exporthuman.eval()
    cam = camera_file(sel) if layout != 'off' else None
    tmp = os.path.join(project.folder, 'Exports', '_addons')
    os.makedirs(tmp, exist_ok=True)
    if title != 'off':
        text = C.par.Exporttitletext.eval().strip() or info.get('title') or op.Song.par.Chart.eval().replace('_', ' ').title()
        line = C.par.Exportline.eval().strip() or info.get('composer', '')
        if title == 'title_line' and not line:
            title = 'title'
        for name, txt in (('title', text), ('line', line)):
            with open(os.path.join(tmp, name + '.txt'), 'w', encoding='utf-8') as f:
                f.write(txt)
            for font in FONTS[name]:
                if os.path.exists(font):
                    shutil.copyfile(font, os.path.join(tmp, name + '.ttf'))
                    break
    portrait = h > w
    corner = C.par.Exportcorner.eval()
    areas, chars = None, (12, 20)
    if info.get('mode') == 'recitation':              # keep clear of the calligram: beside its neck
        import recitation as rc
        areas = rc.free_areas(w, h)
    if title != 'off':
        chars = (len(text), len(line) if title == 'title_line' else 1)
    graph, _ = eg.build(w, h, layout=layout if cam else 'off', title=title, place=C.par.Exportplace.eval(),
                        size=C.par.Exporttitlesize.eval(), seconds=C.par.Exportseconds.eval(), corner=corner,
                        amount=None, has_camera=bool(cam), areas=areas, chars=chars)
    tag = ('_' + layout if cam else '') + ('_titled' if title != 'off' else '')
    return graph, tmp, tag, cam


def preview_text(which):
    """The title / line the window's preview shows: your text, else the chart's tune / composer."""
    C = op.Config
    ch = {}
    try:
        ch = op.Song.op('engine').module.song().chart or {}
    except Exception:
        pass
    if op.Show.par.Mode == 'recitation':                     # a recitation's title, and its author as the line
        E = op.Visuals.op('recitation').op('engine').module
        ch = {'title': E.title(), 'composer': E.author()}
    if which == 'title':
        return C.par.Exporttitletext.eval().strip() or ch.get('title') or op.Song.par.Chart.eval().replace('_', ' ').title()
    if C.par.Exporttitle.eval() != 'title_line':
        return ''
    return C.par.Exportline.eval().strip() or ch.get('composer', '')


def _areas(w, h):
    if op.Show.par.Mode == 'recitation':
        import recitation as rc
        return rc.free_areas(w, h)
    return None


def preview_geom(key):
    """Title geometry for the preview, in the preview's pixels (same rules as the export)."""
    import exportgraph as eg
    C = op.Config
    w, h = int(C.par.Width.eval()), int(C.par.Height.eval())
    layout = C.par.Exporthuman.eval()
    line = preview_text('line')
    g = eg.title_layout(w, h, C.par.Exportplace.eval(), C.par.Exporttitlesize.eval(), bool(line),
                        eg.visuals_area(w, h, layout), (_areas(w, h) or {}).get('left'),
                        (len(preview_text('title')), max(1, len(line))))
    return g[key]


def preview_uniform():
    import exportgraph as eg
    C = op.Config
    layout = C.par.Exporthuman.eval()
    return (['off', 'inset', 'split', 'ghost'].index(layout),
            ['top_right', 'top_left', 'bottom_right', 'bottom_left'].index(C.par.Exportcorner.eval()),
            eg.SHARE.get(layout, 0.0), 1.0 if C.par.Exporttitle.eval() != 'off' else 0.0)


def preview_inset():
    """The inset's rectangle in the preview: x, y (from the top left), width, height of the picture, in pixels."""
    import exportgraph as eg
    C = op.Config
    w, h = int(C.par.Width.eval()), int(C.par.Height.eval())
    cam = op.Sources.op('camera')
    asp = cam.width / max(1.0, cam.height) if cam is not None and cam.height else 4 / 3.0
    x, y, iw, ih, b = eg.inset_box(w, h, eg.SHARE['inset'], C.par.Exportcorner.eval(), (_areas(w, h) or {}).get('right'), asp)
    return (x + b, y + b, iw, ih)


def addons_label():
    """Short text for the window: what the next export adds."""
    C = op.Config
    t = {'off': '', 'title': 'title', 'title_line': 'title + line'}[C.par.Exporttitle.eval()]
    hmn = C.par.Exporthuman.eval()
    return ' + '.join(x for x in (t, hmn if hmn != 'off' else '') if x) or 'plain'


def _duration(ff, src):
    # Length of the take in seconds, via ffprobe (installed next to ffmpeg).
    probe = os.path.join(os.path.dirname(ff), 'ffprobe' + ('.exe' if ff.lower().endswith('.exe') else ''))
    if not os.path.exists(probe):
        probe = shutil.which('ffprobe') or probe
    try:
        r = subprocess.run([probe, '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src],
                           capture_output=True, text=True, timeout=10,
                           creationflags=0x08000000 if os.name == 'nt' else 0)
        return float(r.stdout.strip())
    except Exception:
        return 0.0


def _watch(proc):
    # Background thread: ffmpeg's -progress lines ("out_time_us=12345678") -> _JOB['pos'] in seconds.
    for line in proc.stdout:
        k, _, v = line.strip().partition('=')
        if k in ('out_time_us', 'out_time_ms'):          # both are microseconds (ffmpeg quirk)
            try:
                _JOB['pos'] = max(0.0, int(v) / 1e6)
            except ValueError:
                pass


def progress():
    # 0..1 while exporting, -1 when idle.
    if not busy():
        return -1.0
    if _JOB['dur'] <= 0:
        return 0.0
    return min(1.0, _JOB['pos'] / _JOB['dur'])


def eta():
    f = progress()
    if f <= 0.02:
        return ''
    left = (time.time() - _JOB['started']) * (1 - f) / f
    return '%d:%02d' % (left // 60, left % 60)


def status():
    # Long form for the progress bar under the buttons.
    f = progress()
    if f < 0:
        return ''
    e = eta()
    return 'Exporting %s  %d%%%s' % (os.path.basename(_JOB['out']), round(f * 100), ('  ~' + e + ' left') if e else '')


def label():
    if busy():
        f = progress()
        return 'Export %d%%' % round(f * 100) if _JOB['dur'] > 0 else 'Exporting...'
    p = _JOB['proc']
    if p is not None and _JOB['done_at'] == 0:
        _JOB['done_at'] = time.time()
        if p.returncode != 0:
            _JOB['error'] = 'export failed'
    if time.time() - _JOB['done_at'] < 6:
        if _JOB['error']:
            return 'Export: ' + _JOB['error']
        if p is not None:
            return 'Exported \u2713'
    return 'Export'
