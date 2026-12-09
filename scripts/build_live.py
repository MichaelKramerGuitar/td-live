# Build (or rebuild) the TDlive M1 skeleton inside /project1.  Idempotent: safe to run again.
#
#   exec(open(project.folder + '/scripts/build_live.py').read(), globals())     # from the bridge / textport
#
# Architecture (same idea as td-experiment):
#   config (op.Config) ........ output size, fps, devices, folders
#   sources (op.Sources) ...... audio_in (Focusrite ASIO) -> guitar (mono) + audio_out (for takes); camera -> cam
#   analysis (op.Analysis) .... THE BUS: analysis/out = level, hit, low, mid, high  (all 0..1)
#   visuals (op.Visuals) ...... one COMP per mode, each reads only op.Analysis.op('out') and op.Sources.op('cam')
#   output (op.Output) ........ modes switch -> final (what is recorded); preview = final + countdown/status
#   show (op.Show) ............ Rehearse / Record / Stop / Mode / Camera in shot, countdown, Space bar, TDlive window
# Logic lives in modules/show/*.py (synced Text DATs): edit those files, TD picks them up.

P = op('/project1')
REPORT = {}

# Runtime caches used to live in COMP storage, which is pickled into the .toe; after a reload that failed to save
# ("Can't pickle <class 'harmony.Chord'>"). They're in memory now: drop the old copies from storage.
for _path, _key in (('/project1/visuals/galaxy', 'galaxy_mem'), ('/project1/visuals/recitation', 'rec_mem')):
    _o = op(_path)
    if _o is not None and _key in _o.storage:
        _o.unstore(_key)


def ensure(parent, optype, name, x=None, y=None):
    o = parent.op(name)
    if o is None:
        o = parent.create(optype, name)
    if x is not None:
        o.nodeX, o.nodeY = x, y
    return o


def synced(parent, optype, name, relpath, x=None, y=None):
    """A DAT whose text lives in a repo file (edit in VS Code, TD re-reads it)."""
    d = ensure(parent, optype, name, x, y)
    d.par.file = relpath
    d.par.syncfile = True
    d.par.loadonstartpulse.pulse() if hasattr(d.par, 'loadonstartpulse') else None
    return d


def page(comp, name):
    for p in comp.customPages:
        if p.name == name:
            return p
    return comp.appendCustomPage(name)


def has(comp, parname):
    return hasattr(comp.par, parname)


def menu_name_for_label(par, label, default=None):
    labels = list(par.menuLabels)
    return par.menuNames[labels.index(label)] if label in labels else default


# ---------------------------------------------------------------- config
C = ensure(P, baseCOMP, 'config', 0, 400)
C.par.opshortcut = 'Config'
pg = page(C, 'Config')
if not has(C, 'Preset'):
    pg.appendMenu('Preset', label='Format')
    C.par.Preset.menuNames = ['landscape_720', 'portrait_9x16']
    C.par.Preset.menuLabels = ['Landscape 1280x720 (YouTube)', 'Portrait 720x1280 (Reels)']
    pg.appendInt('Width', label='Width')
    pg.appendInt('Height', label='Height')
    pg.appendInt('Fps', label='FPS')
    pg.appendStr('Takesfolder', label='Takes Folder')
    pg2 = page(C, 'Devices')
    pg2.appendStr('Audiodevice', label='Audio Device (ASIO)')
    pg2.appendStr('Guitarchans', label='Guitar Inputs (e.g. 1 2)')
    pg2.appendFloat('Inputgain', label='Input Gain')
    pg2.appendStr('Camera', label='Camera Device')
    C.par.Fps = 30                                       # steady 30 on this laptop (60 = jittery ~34-42)
    C.par.Takesfolder = 'Takes'
    C.par.Audiodevice = 'Focusrite USB ASIO'
    C.par.Guitarchans = '1 2'
    C.par.Inputgain = 6.0
    C.par.Camera = 'HD Pro Webcam C920'
if not has(C, 'Findinput'):
    pgd = page(C, 'Devices')
    pgd.appendPulse('Findinput', label='Find Guitar Input (play for 6 s)')
    pgd.appendStr('Inputinfo', label='Input Info')
    page(C, 'Export').appendStr('Ffmpeg', label='ffmpeg.exe (blank = find it)')
cacts = synced(C, parameterexecuteDAT, 'actions', 'modules/config/actions.py', 0, 0)
cacts.par.op = C.path
cacts.par.pars = 'Findinput'
cacts.par.onpulse = True
cacts.par.valuechange = False
if not has(C, 'Tuning'):
    page(C, 'Guitar').appendStr('Tuning', label='Tuning (low to high, or standard / DADGCF / drop_D / DADGAD)')
    C.par.Tuning = 'standard'
C.par.Width.expr = "{'landscape_720': 1280, 'portrait_9x16': 720}[me.par.Preset.eval()]"
C.par.Height.expr = "{'landscape_720': 720, 'portrait_9x16': 1280}[me.par.Preset.eval()]"
if C.par.Fps.eval() == 60:                               # 2026-11-21: 30 is steadier on this laptop
    C.par.Fps = 30
project.cookRate = C.par.Fps.eval()

# ---------------------------------------------------------------- sources
S_ = ensure(P, baseCOMP, 'sources', 200, 400)
S_.par.opshortcut = 'Sources'
ain = ensure(S_, audiodeviceinCHOP, 'audio_in', 0, 0)
ain.par.driver = 'asio'
dev = menu_name_for_label(ain.par.device, C.par.Audiodevice.eval())
if dev:
    ain.par.device = dev
REPORT['audio_device'] = dev or 'NOT FOUND: ' + C.par.Audiodevice.eval()
# All inputs by name (selecting by index picked the wrong input on this setup - Michael's find), then choose the
# guitar input(s) by channel name from Config > Guitar Inputs.
ain.par.inputselect = 'byname'
ain.par.inputnames = '*'
ain.par.inputindices.expr = ''
gsel = ensure(S_, selectCHOP, 'guitar_inputs', 100, 0)
gsel.inputConnectors[0].connect(ain)
gsel.par.channames.expr = "' '.join('chan%s' % i for i in op.Config.par.Guitarchans.eval().split())"
gtr = ensure(S_, mathCHOP, 'guitar', 200, 0)            # the guitar input(s) averaged to one channel
gtr.inputConnectors[0].connect(gsel)
gtr.par.chanop = 'avg' if 'avg' in gtr.par.chanop.menuNames else gtr.par.chanop.menuNames[-1]
gl = ensure(S_, renameCHOP, 'take_l', 350, -100)          # what goes into a take: the guitar, on both sides
gl.inputConnectors[0].connect(gtr)
gl.par.renamefrom, gl.par.renameto = '*', 'left'
gr = ensure(S_, renameCHOP, 'take_r', 350, -200)
gr.inputConnectors[0].connect(gtr)
gr.par.renamefrom, gr.par.renameto = '*', 'right'
gst = ensure(S_, mergeCHOP, 'take_stereo', 500, -150)
gst.inputConnectors[0].connect(gl)
gst.inputConnectors[1].connect(gr)
aout = ensure(S_, nullCHOP, 'audio_out', 650, -150)       # never more than 2 channels (20 broke the recorder)
aout.inputConnectors[0].connect(gst)
scan = ensure(S_, audiodeviceinCHOP, 'scan_in', 0, 200)   # every input, only while Find Guitar Input listens
scan.par.driver = 'asio'
if dev:
    scan.par.device = dev
scan.par.inputselect = 'byname'
scan.par.inputnames = '*'
scan.par.active = False
synced(S_, textDAT, 'findinput', 'modules/sources/findinput.py', 200, 200)

cam_in = S_.op('camera')
if cam_in is None:                                      # never replace a camera that's already working
    cam_in = ensure(S_, videodeviceinTOP, 'camera', 0, -400)
    cam_in.par.library = 'directshow'
    cdev = menu_name_for_label(cam_in.par.device, C.par.Camera.eval()) if C.par.Camera.eval() else None
    if cdev:
        cam_in.par.device = cdev
    # The C920's HD modes (its MJPEG formats) stall at "Initializing..." in TD 2025.32820 here; 640x480 works.
    if 'f640x480p-30.00hz' in cam_in.par.signalformat.menuNames:
        cam_in.par.signalformat = 'f640x480p-30.00hz'
REPORT['camera_choices'] = list(cam_in.par.device.menuLabels)
REPORT['camera'] = [cam_in.width, cam_in.height, cam_in.warnings()]
nocam = ensure(S_, constantTOP, 'no_camera', 0, -550)
nocam.par.colorr, nocam.par.colorg, nocam.par.colorb = 0.0, 0.0, 0.0
nocam.par.resolutionw, nocam.par.resolutionh = 1280, 720
camsw = ensure(S_, switchTOP, 'camera_or_black', 200, -450)
camsw.inputConnectors[0].connect(nocam)
camsw.inputConnectors[1].connect(cam_in)
camsw.par.index.expr = "1 if op.Show.par.Camerainshot and op('camera').width > 32 and not op('camera').errors() else 0"
cam = ensure(S_, fitTOP, 'cam', 400, -450)               # camera fitted to the output format
cam.inputConnectors[0].connect(camsw)
cam.par.outputresolution = 'custom'
cam.par.resolutionw.expr = 'op.Config.par.Width'
cam.par.resolutionh.expr = 'op.Config.par.Height'
cam.par.fit = 'fill'

# ---------------------------------------------------------------- analysis (the bus)
A = ensure(P, baseCOMP, 'analysis', 400, 400)
A.par.opshortcut = 'Analysis'
src = ensure(A, selectCHOP, 'guitar', 0, 0)
src.par.chop = op.Sources.op('guitar').path


def rms_chain(name, x, y, upstream):
    an = ensure(A, analyzeCHOP, name + '_rms', x, y)
    an.inputConnectors[0].connect(upstream)
    an.par.function = 'rmspower'
    g = ensure(A, mathCHOP, name + '_gain', x + 150, y)
    g.inputConnectors[0].connect(an)
    g.par.gain.expr = 'op.Config.par.Inputgain'
    lim = ensure(A, limitCHOP, name + '_lim', x + 300, y)
    lim.inputConnectors[0].connect(g)
    lim.par.type = 'clamp'
    lim.par.min, lim.par.max = 0, 1
    rn = ensure(A, renameCHOP, name, x + 450, y)
    rn.inputConnectors[0].connect(lim)
    rn.par.renamefrom = '*'
    rn.par.renameto = name
    return rn


raw = rms_chain('raw', 150, 0, src)
lvl_lag = ensure(A, lagCHOP, 'level', 800, 0)            # smooth: quick up, slower down
lvl_lag.inputConnectors[0].connect(raw)
lvl_lag.par.lag1, lvl_lag.par.lag2 = 0.02, 0.25
rnl = ensure(A, renameCHOP, 'level_name', 950, 0)
rnl.inputConnectors[0].connect(lvl_lag)
rnl.par.renamefrom, rnl.par.renameto = '*', 'level'

bands = []
for i, (bname, ftype, cutoff) in enumerate((('low', 'lowpass', 250), ('mid', 'bandpass', 1000), ('high', 'highpass', 3000))):
    y = -150 * (i + 1)
    f = ensure(A, audiofilterCHOP, 'filt_' + bname, 150, y)
    f.inputConnectors[0].connect(src)
    f.par.filter = ftype
    f.par.cutofffrequency = cutoff
    r = rms_chain('b_' + bname, 300, y, f)
    lg = ensure(A, lagCHOP, bname + '_lag', 950, y)
    lg.inputConnectors[0].connect(r)
    lg.par.lag1, lg.par.lag2 = 0.03, 0.3
    rn = ensure(A, renameCHOP, bname, 1100, y)
    rn.inputConnectors[0].connect(lg)
    rn.par.renamefrom, rn.par.renameto = '*', bname
    bands.append(rn)

# onset ("hit"): how far the level jumps above its own slow average
slow = ensure(A, lagCHOP, 'slow', 800, 150)
slow.inputConnectors[0].connect(raw)
slow.par.lag1, slow.par.lag2 = 0.35, 0.35
jump = ensure(A, mathCHOP, 'jump', 950, 150)
jump.inputConnectors[0].connect(raw)
jump.inputConnectors[1].connect(slow)
jump.par.chopop = 'sub' if 'sub' in jump.par.chopop.menuNames else jump.par.chopop.menuNames[2]
trig = ensure(A, triggerCHOP, 'hit_trigger', 1100, 150)
trig.inputConnectors[0].connect(jump)
trig.par.threshold = 0.08
trig.par.attack, trig.par.peak, trig.par.decay = 0.0, 1.0, 0.35
trig.par.sustain, trig.par.release = 0.0, 0.0
hit = ensure(A, renameCHOP, 'hit', 1250, 150)
hit.inputConnectors[0].connect(trig)
hit.par.renamefrom, hit.par.renameto = '*', 'hit'

# pitch follower (single-note lines): midi, clarity (0..1), freq - see modules/analysis/pitch.py
if not has(A, 'Pitchgate'):
    page(A, 'Pitch').appendFloat('Pitchgate', label='Pitch Gate (input RMS)')
    A.par.Pitchgate, A.par.Pitchgate.default = 0.004, 0.004
pcb = synced(A, textDAT, 'pitch_callbacks', 'modules/analysis/pitch.py', 1100, 350)
pitch = ensure(A, scriptCHOP, 'pitch', 1250, 300)
pitch.par.callbacks = pcb.path
merge = ensure(A, mergeCHOP, 'merge', 1400, 0)
for i, o in enumerate([rnl, hit] + bands + [pitch]):
    merge.inputConnectors[i].connect(o)
bus = ensure(A, nullCHOP, 'out', 1550, 0)
bus.inputConnectors[0].connect(merge)

# ---------------------------------------------------------------- visuals
V = ensure(P, baseCOMP, 'visuals', 600, 400)
V.par.opshortcut = 'Visuals'
W, H = 'op.Config.par.Width', 'op.Config.par.Height'

# Mode 1 - Mirror: just the camera (framing check, or a clean shot)
mir = ensure(V, baseCOMP, 'mirror', 0, 0)
m_sel = ensure(mir, selectTOP, 'cam', 0, 0)
m_sel.par.top = op.Sources.op('cam').path
m_out = ensure(mir, outTOP, 'out1', 200, 0)
m_out.inputConnectors[0].connect(m_sel)

# Mode 2 - Ripples: every attack drops a ring that spreads out; sustained playing keeps a faint glow.
rip = ensure(V, baseCOMP, 'ripples', 0, -200)
r_cam = ensure(rip, selectTOP, 'cam', 0, 200)
r_cam.par.top = op.Sources.op('cam').path
r_mono = ensure(rip, monochromeTOP, 'cam_mono', 150, 200)
r_mono.inputConnectors[0].connect(r_cam)
r_lvl = ensure(rip, levelTOP, 'cam_dim', 300, 200)
r_lvl.inputConnectors[0].connect(r_mono)
r_lvl.par.brightness1.expr = "0.35 + 0.6 * op.Analysis.op('out')['level']"
ring = ensure(rip, circleTOP, 'ring', 0, 0)
ring.par.outputresolution = 'custom'
ring.par.resolutionw.expr, ring.par.resolutionh.expr = W, H
ring.par.radiusx.expr = ring.par.radiusy.expr = '0.035'
ring.par.fillalpha = 0.0
ring.par.borderwidth = 0.005
ring.par.bgalpha = 0.0
ring.par.borderr.expr = "0.75 + 0.25 * op.Analysis.op('out')['low']"
ring.par.borderg.expr = "0.75 + 0.25 * op.Analysis.op('out')['mid']"
ring.par.borderb.expr = "0.8 + 0.2 * op.Analysis.op('out')['high']"
ring.par.borderalpha.expr = "min(1, op.Analysis.op('out')['hit'] + 0.25 * op.Analysis.op('out')['level'])"
fb = ensure(rip, feedbackTOP, 'feedback', 150, -150)
grow = ensure(rip, transformTOP, 'spread', 300, -150)
grow.inputConnectors[0].connect(fb)
grow.par.sx = grow.par.sy = 1.012
grow.par.extend = 'zero'
fade = ensure(rip, levelTOP, 'fade', 450, -150)
fade.inputConnectors[0].connect(grow)
fade.par.opacity = 0.982
acc = ensure(rip, compositeTOP, 'rings', 600, 0)
acc.inputConnectors[0].connect(ring)
acc.inputConnectors[1].connect(fade)
acc.par.operand = 'add'
fb.inputConnectors[0].connect(ring)
fb.par.top = acc.path
mix = ensure(rip, compositeTOP, 'with_camera', 750, 100)
mix.inputConnectors[0].connect(acc)
mix.inputConnectors[1].connect(r_lvl)
mix.par.operand = 'add'
r_out = ensure(rip, outTOP, 'out1', 900, 100)
r_out.inputConnectors[0].connect(mix)

# ---------------------------------------------------------------- song (chart, key, tempo, form clock)
SG = ensure(P, baseCOMP, 'song', 700, 200)
SG.par.opshortcut = 'Song'
if not has(SG, 'Chart'):
    pg = page(SG, 'Song')
    pg.appendMenu('Chart', label='Chart')
    pg.appendMenu('Key', label='Key')
    pg.appendFloat('Tempo', label='Tempo (bpm)')
    pg.appendInt('Countinbars', label='Count-in Bars')
    pg.appendInt('Frets', label='Frets')
    pg.appendPulse('Reloadcharts', label='Reload Charts')
    SG.par.Tempo = 120
    SG.par.Countinbars = 1
    SG.par.Frets = 19
METERS = [('chart', "Chart's meter"), ('3', '3/4'), ('4', '4/4'), ('5:3+2', '5/4 (3+2)'), ('5:2+3', '5/4 (2+3)'),
          ('6:3+3', '6/4 (3+3)'), ('7:4+3', '7/4 (4+3)'), ('7:3+4', '7/4 (3+4)'), ('7:2+2+3', '7/4 (2+2+3)'),
          ('9:2+2+2+3', '9/4 (2+2+2+3)')]
new_meter = not has(SG, 'Meter')
if new_meter:
    page(SG, 'Song').appendMenu('Meter', label='Meter (performance: chords re-fit, accents on the groups)')
SG.par.Meter.menuNames = [m for m, _ in METERS]
SG.par.Meter.menuLabels = [l for _, l in METERS]
if new_meter:
    SG.par.Meter = 'chart'
SG.par.Key.menuNames = ['default', 'C', 'G', 'D', 'A', 'E', 'B', 'F#', 'C#', 'F', 'Bb', 'Eb', 'Ab', 'Db', 'Gb', 'Cb']
SG.par.Key.menuLabels = ["Chart's key"] + list(SG.par.Key.menuNames)[1:]
synced(SG, textDAT, 'engine', 'modules/song/engine.py', 0, 0)
synced(SG, textDAT, 'setup', 'modules/song/setup.py', 0, -150)
sp = synced(SG, parameterexecuteDAT, 'params', 'modules/song/params.py', 0, -300)
sp.par.op = SG.path
sp.par.pars = 'Chart Reloadcharts'
sp.par.onpulse = True
sp.par.valuechange = True
for n in ('now', 'tones', 'positions'):
    ensure(SG, tableDAT, n, 250, {'now': 0, 'tones': -150, 'positions': -300}[n])
clk = ensure(SG, constantCHOP, 'clock', 450, 0)
sgo = ensure(SG, nullCHOP, 'out', 600, 0)
sgo.inputConnectors[0].connect(clk)
SG.op('setup').module.refresh_menu()
REPORT['charts'] = list(SG.par.Chart.menuNames)

# ---------------------------------------------------------------- show control
SH = ensure(P, baseCOMP, 'show', 800, 400)
SH.par.opshortcut = 'Show'
if not has(SH, 'Mode'):
    pg = page(SH, 'Show')
    pg.appendPulse('Rehearse', label='Rehearse (countdown, no take)')
    pg.appendPulse('Record', label='Record (countdown, take)')
    pg.appendPulse('Stop', label='Stop')
    pg.appendMenu('Armed', label='Space Starts')
    SH.par.Armed.menuNames = ['rehearse', 'record']
    SH.par.Armed.menuLabels = ['Rehearse', 'Record']
    pg.appendMenu('Mode', label='Mode')
    pg.appendToggle('Camerainshot', label='Me In Shot (camera)')
    pg.appendInt('Countdown', label='Countdown (s)')
    pg.appendPulse('Openwindow', label='Open TDlive Window')
    pg.appendPulse('Closewindow', label='Close TDlive Window')
    pg.appendStr('Status', label='Status')
    SH.par.Countdown = 4
    SH.par.Camerainshot = True
MODES = [('mirror', 'Mirror (camera)'), ('ripples', 'Ripples'), ('landscape', 'Fretboard Landscape'),
         ('notation', 'Notation (three circles)'), ('galaxy', 'Harmony Galaxy'), ('recitation', 'Recitation'), ('heroes', 'Heroes')]
SH.par.Mode.menuNames = [m for m, _ in MODES]
SH.par.Mode.menuLabels = [l for _, l in MODES]
SH.par.Mode.readOnly = False

logic = synced(SH, textDAT, 'logic', 'modules/show/logic.py', 0, 0)
synced(SH, textDAT, 'playback', 'modules/show/playback.py', 0, 150)
synced(SH, textDAT, 'export', 'modules/show/export.py', 0, 300)
acts = synced(SH, parameterexecuteDAT, 'actions', 'modules/show/actions.py', 0, -150)
acts.par.op = SH.path
acts.par.pars = '*'
acts.par.onpulse = True
acts.par.valuechange = False
tick = synced(SH, executeDAT, 'tick', 'modules/show/tick.py', 0, -300)
tick.par.framestart = True
tick.par.start = True                                   # onStart: open the TDlive window
if not has(SH, 'Endkeys'):
    pg = page(SH, 'Keys')
    pg.appendStr('Endkeys', label='End Keys (play the ending; a pedal sending one of these works too)')
    SH.par.Endkeys = 'e pagedown'
kb = ensure(SH, keyboardinCHOP, 'keyboard', 200, -450)
kb.par.keys.expr = "'space esc r h pageup left right ' + parent().par.Endkeys"
kb.par.keys.mode = ParMode.EXPRESSION
keys = synced(SH, chopexecuteDAT, 'keys', 'modules/show/keys.py', 400, -450)
keys.par.chop = kb.path
keys.par.offtoon = True
keys.par.ontooff = keys.par.whileon = keys.par.whileoff = keys.par.valuechange = False

# ---------------------------------------------------------------- mode: fretboard landscape
exec(open(project.folder + '/scripts/build_landscape.py', encoding='utf-8').read(), globals())
exec(open(project.folder + '/scripts/build_notation.py', encoding='utf-8').read(), globals())   # three circles
exec(open(project.folder + '/scripts/build_galaxy.py', encoding='utf-8').read(), globals())     # harmony galaxy
exec(open(project.folder + '/scripts/build_recitation.py', encoding='utf-8').read(), globals())  # recitation
exec(open(project.folder + '/scripts/build_heroes.py', encoding='utf-8').read(), globals())      # heroes
REPORT['landscape'] = landscape_report

# ---------------------------------------------------------------- output
O = ensure(P, baseCOMP, 'output', 1000, 400)
O.par.opshortcut = 'Output'
exec(open(project.folder + '/scripts/build_click.py', encoding='utf-8').read(), globals())   # click (never recorded)
sw = ensure(O, switchTOP, 'modes', 0, 0)
for i, (m, _) in enumerate(MODES):
    s = ensure(O, selectTOP, 'mode_' + m, -200, -120 * i)
    s.par.top = op.Visuals.op(m).op('out1').path
    sw.inputConnectors[i].connect(s)
sw.par.index.expr = 'op.Show.par.Mode.menuIndex'
fit = ensure(O, fitTOP, 'fit', 150, 0)
fit.inputConnectors[0].connect(sw)
fit.par.outputresolution = 'custom'
fit.par.resolutionw.expr, fit.par.resolutionh.expr = W, H
final = ensure(O, nullTOP, 'final', 300, 0)              # <- exactly what gets recorded
final.inputConnectors[0].connect(fit)

ct = ensure(O, textTOP, 'count_text', 300, -200)          # preview-only overlays
ct.par.outputresolution = 'custom'
ct.par.resolutionw.expr, ct.par.resolutionh.expr = W, H
ct.par.fontsizex.expr = 'min(op.Config.par.Width, op.Config.par.Height) * 0.45'
ct.par.alignx, ct.par.aligny = 'center', 'center'
ct.par.bgalpha = 0
st_ = ensure(O, textTOP, 'status_text', 300, -350)
st_.par.outputresolution = 'custom'
st_.par.resolutionw.expr, st_.par.resolutionh.expr = W, H
st_.par.fontsizex.expr = 'min(op.Config.par.Width, op.Config.par.Height) * 0.045'
st_.par.alignx, st_.par.aligny = 'left', 'top'
st_.par.positionx.expr = 'min(op.Config.par.Width, op.Config.par.Height) * 0.03'
st_.par.positiony.expr = '-min(op.Config.par.Width, op.Config.par.Height) * 0.03'
st_.par.bgalpha = 0
# playback of takes (preview only; the recorder keeps recording `final`)
pbk = ensure(O, moviefileinTOP, 'playback', 300, 250)
pbk.par.playmode = 'sequential'                           # plays from the cue point while Play is on
pbk.par.index.expr = ''
pbk.par.play.expr = "op.Show.fetch('playback', False)"
if hasattr(pbk.par, 'extendright'):
    pbk.par.extendright = 'hold' if 'hold' in pbk.par.extendright.menuNames else pbk.par.extendright.eval()
pfit = ensure(O, fitTOP, 'playback_fit', 450, 250)
pfit.inputConnectors[0].connect(pbk)
pfit.par.outputresolution = 'custom'
pfit.par.resolutionw.expr, pfit.par.resolutionh.expr = W, H
mon_src = ensure(O, switchTOP, 'monitor_source', 450, 100)
mon_src.inputConnectors[0].connect(final)
mon_src.inputConnectors[1].connect(pfit)
mon_src.par.index.expr = "1 if op.Show.fetch('playback', False) else 0"
if O.op('playback_audio') is not None and O.op('playback_audio').OPType != 'audiomovieCHOP':
    O.op('playback_audio').destroy()
pam = ensure(O, audiomovieCHOP, 'playback_audio', 450, 400)   # the take's sound, following the movie player
pam.par.moviefileintop = pbk.path
pao = ensure(O, audiodeviceoutCHOP, 'playback_out', 600, 400)
pao.inputConnectors[0].connect(pam)
pao.par.driver = 'asio'
_dev = menu_name_for_label(pao.par.device, op.Config.par.Audiodevice.eval())
if _dev:
    pao.par.device = _dev
pao.par.active.expr = "op.Show.fetch('playback', False)"
pao.par.active.mode = ParMode.EXPRESSION                  # (setting .expr alone left it CONSTANT = off: silent playback)

ov = ensure(O, compositeTOP, 'preview', 500, -100)
for c_ in list(ov.inputConnectors):                     # status line now lives in the window header
    c_.disconnect()
ov.inputConnectors[0].connect(ct)
if O.op('beat_dot') is not None:
    ov.inputConnectors[1].connect(O.op('beat_dot'))
    ov.inputConnectors[2].connect(mon_src)
else:
    ov.inputConnectors[1].connect(mon_src)
ov.par.operand = 'over'

rec = ensure(O, moviefileoutTOP, 'recorder', 500, 100)
rec.inputConnectors[0].connect(final)
rec.par.type = 'movie'
rec.par.videocodec = 'hap'                               # GPU-cheap: ~32 fps while recording vs ~15 with MJPEG
rec.par.audiochop = op.Sources.op('audio_out').path
rec.par.record = False
if O.op('take_wav') is not None:
    O.op('take_wav').destroy()

exec(open(project.folder + '/scripts/build_stage.py', encoding='utf-8').read(), globals())   # stage window, spout, routing, camera takes, export add-ons

# ---------------------------------------------------------------- the TDlive window (header, monitor, controls)
# Layout, top to bottom: header (status, export progress) | monitor (the preview) | controls in three rows, each
# a set of groups. Every button is sized to the widest text it can show, then rows stretch the 'grow' buttons to
# fill the width. Valued controls get a small caption above (CHART, KEY...), so their text is just the value.
PANEL_W, MON_H, HEAD_H = 960, 540, 34
PAD, CAP_H, BTN_H, ROW_GAP, GAP, GROUP_GAP = 12, 15, 34, 6, 6, 22
FONT, FONT_SIZE = 'Segoe UI', 15
BG = (0.055, 0.058, 0.07)
CAP = {'btn_hhero': 'HERO', 'btn_hlook': 'LOOK', 'btn_hmorph': 'MORPH (KEY CHANGE)', 'btn_hcredit': 'PHOTO CREDIT', 'btn_hedges': 'PORTRAIT EDGES', 'btn_hseep': 'MELODY IN PORTRAIT', 'btn_rtext': 'RECITATION', 'btn_rview': 'VIEW', 'btn_rbirth': 'ONE ATTACK =', 'btn_rflow': 'FLOW', 'btn_rrhythm': 'RHYTHM', 'btn_rsens': 'SENSITIVITY', 'btn_rguard': 'REPEAT GUARD', 'btn_rrestart': 'TEXT', 'btn_xtitle': 'TITLE', 'btn_xhuman': 'HUMAN', 'btn_stage': 'STAGE', 'btn_spout': 'SHARE', 'btn_meter': 'METER', 'btn_chart': 'CHART', 'btn_key': 'KEY', 'btn_tempo': 'TEMPO', 'btn_mode': 'MODE', 'btn_me': 'ME',
       'btn_camera': 'CAMERA', 'btn_format': 'FORMAT', 'btn_take': 'TAKE', 'btn_clickv': 'CLICK',
       'btn_clickevery': 'EVERY', 'btn_ncaption': 'CAPTION', 'btn_nmap': 'HARMONIC MAP', 'btn_nnames': 'NOTE NAMES',
       'btn_ndo': 'HARMONY CIRCLES', 'btn_nphrasing': 'PHRASING', 'btn_gview': 'CAMERA', 'btn_gprot': 'TRAVELLER', 'btn_ggrid': 'GRID',
       'btn_gtether': 'TETHER', 'btn_gnames': 'NAMES', 'btn_gcaption': 'CAPTION', 'btn_gtex': 'TEXTURE', 'btn_gmedium': 'MEDIUM',
       'btn_gpstyle': 'PARTICLES', 'btn_gaview': 'SHOW',
       'btn_mthick': 'THICKNESS', 'btn_mpress': 'PRESSURE', 'btn_mair': 'AIR POCKETS', 'btn_mswirl': 'SWIRL',
       'btn_mhawk': 'HAWKING RADIATION', 'btn_mhole': 'BLACK HOLE SIZE'}
GROW = {'btn_hseep', 'btn_hedges', 'btn_hhero', 'btn_hlook', 'btn_hmorph', 'btn_hcredit', 'btn_rtext', 'btn_xtitle', 'btn_xhuman', 'btn_mthick', 'btn_mpress', 'btn_mair', 'btn_mswirl', 'btn_mhawk', 'btn_mhole', 'btn_gtex', 'btn_gmedium', 'btn_gpstyle', 'btn_gaview', 'btn_gprot', 'btn_gview', 'btn_ggrid', 'btn_gtether', 'btn_gnames', 'btn_gcaption', 'btn_chart', 'btn_mode', 'btn_take', 'btn_record', 'btn_rehearse', 'btn_me', 'btn_ncaption', 'btn_nmap',
        'btn_nnames', 'btn_ndo', 'btn_nphrasing'}
ROWS = [   # groups of buttons per row
    [['btn_chart', 'btn_key', 'btn_tempo_down', 'btn_tempo', 'btn_tempo_up', 'btn_meter'], ['btn_rehearse', 'btn_record']],
    [['btn_mode', 'btn_me', 'btn_camera', 'btn_format'], ['btn_clickv', 'btn_clicka', 'btn_clickevery']],
    [['btn_take', 'btn_play', 'btn_export', 'btn_delete'], ['btn_xtitle', 'btn_xhuman'], ['btn_stage', 'btn_spout']],
    {   # the mode row: each mode lays out its own controls in the same place
        'notation': [['btn_ncaption', 'btn_nmap', 'btn_nnames', 'btn_ndo', 'btn_nphrasing']],
        'galaxy': [['btn_gtex', 'btn_gmedium', 'btn_gpstyle', 'btn_gaview'],
                   ['btn_gview', 'btn_gprot', 'btn_ggrid', 'btn_gtether', 'btn_gnames', 'btn_gcaption']],
        'recitation': [['btn_rtext', 'btn_rview', 'btn_rbirth', 'btn_rflow'], ['btn_rrhythm', 'btn_rsens', 'btn_rguard', 'btn_rrestart']],
        'heroes': [['btn_hhero', 'btn_hlook', 'btn_hmorph'], ['btn_hedges', 'btn_hseep', 'btn_hcredit']],
    },
    {   # a second mode row (Harmony Galaxy: the Medium's settings, shown when Texture = Fluid and Medium = Harmony)
        'galaxy': [['btn_mthick', 'btn_mpress', 'btn_mair', 'btn_mswirl', 'btn_mhawk', 'btn_mhole']],
    },
]
SHOW_IF = {b: "op.Visuals.op('galaxy').par.Texture == 'fluid' and op.Visuals.op('galaxy').par.Medium == 'harmony'"
           for b in ('btn_mthick', 'btn_mpress', 'btn_mair', 'btn_mswirl', 'btn_mhawk', 'btn_mhole')}
MODE_ONLY = {}
for _row in ROWS:
    if isinstance(_row, dict):
        for _mode, _groups in _row.items():
            for _g in _groups:
                for _b in _g:
                    MODE_ONLY[_b] = _mode
WIDEST = {   # the widest text each button can show (sets its width)
    'btn_hhero': ['Auto: Kenny Barron'], 'btn_hlook': ['Calabi-Yau', 'Attractors'], 'btn_hmorph': ['On the chord', '4 bars'],
    'btn_hcredit': ['On', 'Off'], 'btn_hedges': ['Points', 'Lines'], 'btn_hseep': ['Normal'],
    'btn_rtext': ['A Good Life xx'], 'btn_rview': ['Rehearsal'], 'btn_rbirth': ['Syllable'], 'btn_rflow': ['Down', 'Up'],
    'btn_rrhythm': ['Guided'], 'btn_rsens': ['Normal'], 'btn_rguard': ['Longest'], 'btn_rrestart': ['Restart'],
    'btn_chart': list(op.Song.par.Chart.menuLabels) or ['no chart'],
    'btn_key': ['Gb (chart)', 'C#'],
    'btn_tempo_down': ['−'], 'btn_tempo_up': ['+'], 'btn_tempo': ['000 bpm'],
    'btn_rehearse': ['Rehearse', '■ Stop'], 'btn_record': ['● Record', '■ Stop'],
    'btn_mode': list(SH.par.Mode.menuLabels),
    'btn_me': ['Negative', 'Outline', 'Tile ↖'], 'btn_camera': ['Off'], 'btn_format': ['16:9'],
    'btn_take': ['Sep 30 · 23:59', 'none'], 'btn_play': ['▶ Play', '■ Stop'],
    'btn_export': ['Export 100%', 'Exported ✓'], 'btn_delete': ['Delete?'],
    'btn_xtitle': ['Title + line'], 'btn_xhuman': ['Inset', 'Split', 'Ghost'], 'btn_stage': ['Closed'], 'btn_spout': ['Spout', 'NDI'],
    'btn_meter': ['7/4 2+2+3', '9/4 2+2+2+3', '4/4'],
    'btn_clickv': ['Visual'], 'btn_clicka': ['Audio'], 'btn_clickevery': ['Beat', 'Bar', 'Form'],
    'btn_ncaption': ['On', 'Off'], 'btn_nmap': ['On', 'Off'], 'btn_nnames': ['On', 'Off'],
    'btn_ndo': ['Fixed do', 'Movable do'],
    'btn_gview': ['Body cam', 'Follow', 'Above'], 'btn_gprot': ['Whisp', 'Comet'],
    'btn_gtex': ['Attractor', 'Lines', 'Fluid'], 'btn_gmedium': ['Harmony', 'Off'], 'btn_gpstyle': ['Points', 'Trails', 'Both'], 'btn_gaview': ['Stars', 'Abstract'], 'btn_ggrid': ['On', 'Off'], 'btn_gtether': ['On', 'Off'],
    'btn_mthick': ['Normal'], 'btn_mpress': ['Normal'], 'btn_mair': ['Normal'], 'btn_mswirl': ['Normal'],
    'btn_mhawk': ['Normal'], 'btn_mhole': ['Normal'],
    'btn_gnames': ['On', 'Off'], 'btn_gcaption': ['On', 'Off'], 'btn_nphrasing': ['8+2 \u00b7 4', 'Alternate', 'as written'],
}
CTRL_H = PAD * 2 + len(ROWS) * (CAP_H + BTN_H) + (len(ROWS) - 1) * ROW_GAP
pn = ensure(SH, containerCOMP, 'panel', 200, 0)
pn.par.w, pn.par.h = PANEL_W, CTRL_H + MON_H + HEAD_H
pn.par.bgcolorr, pn.par.bgcolorg, pn.par.bgcolorb = BG
for old in [c for c in pn.children if c.name.startswith(('btn_', 'cap_')) or c.name in ('export_status', 'header', 'picker')]:
    old.destroy()

mon = ensure(pn, containerCOMP, 'monitor', 0, 0)
mon.par.top = op.Output.op('preview').path
mon.par.h = MON_H
mon.par.w.expr = '%d * op.Config.par.Width / op.Config.par.Height' % MON_H
mon.par.x.expr = '(%d - me.par.w) / 2' % PANEL_W
mon.par.y = CTRL_H

# header: what's happening (left) and export progress (right)
hd = pn.create(containerCOMP, 'header')
hd.nodeX, hd.nodeY = 0, 200
hd.par.x, hd.par.y, hd.par.w, hd.par.h = 0, CTRL_H + MON_H, PANEL_W, HEAD_H
hl = hd.create(textTOP, 'left')
hr = hd.create(textTOP, 'right')
for t, side in ((hl, 'left'), (hr, 'right')):
    t.par.outputresolution = 'custom'
    t.par.resolutionw, t.par.resolutionh = PANEL_W, HEAD_H
    t.par.font = FONT
    t.par.fontsizex = 14
    t.par.alignx, t.par.aligny = side, 'center'
    t.par.positionx = PAD if side == 'left' else -PAD
    t.par.bgalpha = 0
hl.par.text.expr = "op.Show.fetch('ui_status', '')"
hl.par.fontcolorr = 0.92
hl.par.fontcolorg.expr = "0.42 if op.Show.fetch('ui_rec', False) else 0.92"
hl.par.fontcolorb.expr = "0.45 if op.Show.fetch('ui_rec', False) else 0.92"
hr.par.text.expr = "op.Show.op('export').module.status()"
hr.par.fontcolorr, hr.par.fontcolorg, hr.par.fontcolorb = 0.55, 0.72, 1.0
hr.inputConnectors[0].connect(hl)
hb = hd.create(constantTOP, 'bg')
hb.par.resolutionw, hb.par.resolutionh = 8, 8
hb.par.colorr, hb.par.colorg, hb.par.colorb = 0.035, 0.037, 0.045
hl.inputConnectors[0].connect(hb)
hd.par.top = hr.path

# thin bars between monitor and controls: input level (green, red when clipping) and export progress (blue)
meter = ensure(pn, containerCOMP, 'meter', 0, -400)
mc = ensure(meter, constantTOP, 'fill', 0, 0)
mc.par.resolutionw, mc.par.resolutionh = 8, 8
mc.par.colorr.expr = "0.9 if op.Analysis.op('out')['level'] > 0.95 else 0.25"
mc.par.colorg.expr = "0.3 if op.Analysis.op('out')['level'] > 0.95 else 0.8"
mc.par.colorb = 0.35
meter.par.top = mc.path
meter.par.x, meter.par.y, meter.par.h = 0, CTRL_H - 3, 3
meter.par.w.expr = "max(1, %d * op.Analysis.op('out')['level'])" % PANEL_W
exb = ensure(pn, containerCOMP, 'export_bar', 0, -500)
ef = ensure(exb, constantTOP, 'fill', 0, 0)
ef.par.resolutionw, ef.par.resolutionh = 8, 8
ef.par.colorr, ef.par.colorg, ef.par.colorb = 0.35, 0.6, 0.95
exb.par.top = ef.path
exb.par.x, exb.par.y, exb.par.h = 0, CTRL_H + MON_H, 3
exb.par.w.expr = "max(1, %d * op.Show.op('export').module.progress())" % PANEL_W
exb.par.display.expr = "op.Show.op('export').module.progress() >= 0"

# button colours: (base, active) and when 'active' applies
IDLE = "op.Show.op('logic').module.state() == 'idle'"
ACTIVE = {
    'btn_record': ("op.Show.op('logic').module.state() != 'idle' and op.Show.op('logic').module.kind() == 'record'", (0.78, 0.20, 0.25)),
    'btn_rehearse': ("op.Show.op('logic').module.state() != 'idle' and op.Show.op('logic').module.kind() == 'rehearse'", (0.13, 0.50, 0.55)),
    'btn_play': ("op.Show.op('playback').module.playing()", (0.16, 0.50, 0.30)),
    'btn_delete': ("op.Show.op('playback').module.delete_armed()", (0.80, 0.45, 0.12)),
    'btn_export': ("op.Show.op('export').module.progress() >= 0", (0.20, 0.36, 0.62)),
    'btn_clickv': ("op.Show.par.Click.eval() in ('visual', 'both')", (0.30, 0.34, 0.50)),
    'btn_clicka': ("op.Show.par.Click.eval() in ('audio', 'both')", (0.30, 0.34, 0.50)),
    'btn_ncaption': ("op.Visuals.op('notation').par.Labels", (0.30, 0.34, 0.50)),
    'btn_nmap': ("op.Visuals.op('notation').par.Allchords", (0.30, 0.34, 0.50)),
    'btn_nnames': ("op.Visuals.op('notation').par.Names", (0.30, 0.34, 0.50)),
    'btn_ggrid': ("op.Visuals.op('galaxy').par.Grid", (0.30, 0.34, 0.50)),
    'btn_gtether': ("op.Visuals.op('galaxy').par.Tether", (0.30, 0.34, 0.50)),
    'btn_hcredit': ("op.Visuals.op('heroes').par.Credit", (0.30, 0.34, 0.50)),
    'btn_gnames': ("op.Visuals.op('galaxy').par.Names", (0.30, 0.34, 0.50)),
    'btn_gcaption': ("op.Visuals.op('galaxy').par.Labels", (0.30, 0.34, 0.50)),
    'btn_xtitle': ("op.Config.par.Exporttitle != 'off'", (0.30, 0.34, 0.50)),
    'btn_xhuman': ("op.Config.par.Exporthuman != 'off'", (0.30, 0.34, 0.50)),
    'btn_stage': ("op.Show.op('stage_window').isOpen and absTime.frame > 0", (0.16, 0.50, 0.30)),
    'btn_spout': ("op.Show.par.Share != 'off'", (0.16, 0.50, 0.30)),
}
ARMED = {'btn_record': "op.Show.par.Armed == 'record'", 'btn_rehearse': "op.Show.par.Armed == 'rehearse'"}
IDLE_ONLY = {'btn_meter', 'btn_chart', 'btn_key', 'btn_tempo_down', 'btn_tempo', 'btn_tempo_up', 'btn_format', 'btn_take',
             'btn_play', 'btn_delete', 'btn_export'}
BASE, HOVER, EDGE = (0.135, 0.145, 0.175), (0.19, 0.20, 0.24), (0.23, 0.24, 0.29)

probe = ensure(SH, textTOP, 'ui_measure', 600, -500)       # measures text widths for the layout
probe.par.font, probe.par.fontsizex = FONT, FONT_SIZE
cap_probe = ensure(SH, textTOP, 'ui_measure_cap', 600, -600)
cap_probe.par.font, cap_probe.par.fontsizex = FONT, 10.5
def natural(bn):
    w = max(probe.evalTextSize(s)[0] for s in WIDEST[bn]) + 30
    if bn in CAP:
        w = max(w, cap_probe.evalTextSize(CAP[bn])[0] + 10)      # room for the caption too
    return max(36, w)

BUTTONS = []
CHART_CHARS = [40]                                      # how many characters of the chart title fit
JOBS = []
for r, row in enumerate(ROWS):
    for groups in (row.values() if isinstance(row, dict) else [row]):
        JOBS.append((r, groups))
for r, groups in JOBS:
    names = [b for g in groups for b in g]
    widths = {b: natural(b) for b in names}
    used = sum(widths.values()) + sum(GAP * (len(g) - 1) for g in groups) + GROUP_GAP * (len(groups) - 1)
    spare = PANEL_W - 2 * PAD - used
    growers = [b for b in names if b in GROW]
    if spare > 0 and growers:
        tot = sum(widths[b] for b in growers)
        for b in growers:
            widths[b] += int(spare * widths[b] / tot)
    elif spare < 0 and 'btn_chart' in widths:        # too wide: the chart title gives way (it shortens with ...)
        widths['btn_chart'] = max(120, widths['btn_chart'] + spare)
    CHART_CHARS[0] = max(8, int((widths.get('btn_chart', 0) - 26) / (FONT_SIZE * 0.58))) if 'btn_chart' in widths else CHART_CHARS[0]
    y = CTRL_H - PAD - (r + 1) * (CAP_H + BTN_H) - r * ROW_GAP        # bottom of this row's buttons
    x = PAD
    for gi, g in enumerate(groups):
        if gi:
            x += GROUP_GAP
        for i, bn in enumerate(g):
            if i:
                x += GAP
            w = widths[bn]
            b = pn.create(containerCOMP, bn)
            b.nodeX, b.nodeY = 130 * len(BUTTONS), -200
            b.par.x, b.par.y, b.par.w, b.par.h = x, y, w, BTN_H
            bg = b.create(rectangleTOP, 'bg')
            bg.par.outputresolution = 'custom'
            bg.par.resolutionw, bg.par.resolutionh = w, BTN_H
            bg.par.sizeunit = 'fraction'
            bg.par.sizex = bg.par.sizey = 1
            bg.par.cornerradiusunit = 'pixels'
            bg.par.cornerradius = 7
            bg.par.borderwidthunit = 'pixels'
            bg.par.borderwidth = 1.5 if bn in ARMED else 1
            bg.par.bgcolorr, bg.par.bgcolorg, bg.par.bgcolorb = BG
            bg.par.bgalpha = 1
            act, col = ACTIVE.get(bn, ('False', BASE))
            for k, ch in enumerate('rgb'):
                getattr(bg.par, 'fillcolor' + ch).expr = '%r if (%s) else (%r if parent().panel.rollover else %r)' % (
                    col[k], act, HOVER[k], BASE[k])
                edge = EDGE[k]
                if bn in ARMED:
                    armcol = ACTIVE[bn][1]
                    getattr(bg.par, 'border' + ch).expr = '%r if (%s) else %r' % (min(1, armcol[k] * 1.25), ARMED[bn], edge)
                else:
                    getattr(bg.par, 'border' + ch).val = edge
            t = b.create(textTOP, 'label')
            t.inputConnectors[0].connect(bg)
            t.par.outputresolution = 'custom'
            t.par.resolutionw, t.par.resolutionh = w, BTN_H
            t.par.font, t.par.fontsizex = FONT, FONT_SIZE
            t.par.alignx, t.par.aligny = 'center', 'center'
            t.par.bgalpha = 0
            dim = ('0.42 if not (%s) else 0.93' % IDLE) if bn in IDLE_ONLY else '0.93'
            for ch in 'rgb':
                getattr(t.par, 'fontcolor' + ch).expr = dim
            if bn == 'btn_record':                       # the record dot stays red
                t.par.fontcolorg.expr = t.par.fontcolorb.expr = "0.93 if (%s) else 0.45" % ACTIVE[bn][0]
            b.par.top = t.path
            if bn in MODE_ONLY:
                b.par.display.expr = "op.Show.par.Mode == %r" % MODE_ONLY[bn] + (' and (%s)' % SHOW_IF[bn] if bn in SHOW_IF else '')
            if bn in CAP:
                c = pn.create(containerCOMP, 'cap_' + bn[4:])
                c.nodeX, c.nodeY = 130 * len(BUTTONS), -350
                c.par.x, c.par.y, c.par.w, c.par.h = x + 2, y + BTN_H, w, CAP_H
                ct_ = c.create(textTOP, 'label')
                ct_.par.outputresolution = 'custom'
                ct_.par.resolutionw, ct_.par.resolutionh = w, CAP_H
                ct_.par.font, ct_.par.fontsizex = FONT, 10.5
                ct_.par.alignx, ct_.par.aligny = 'left', 'bottom'
                ct_.par.fontcolorr, ct_.par.fontcolorg, ct_.par.fontcolorb = 0.50, 0.53, 0.60
                ct_.par.bgalpha = 0
                ct_.par.text = CAP[bn]
                c.par.top = ct_.path
                if bn in MODE_ONLY:
                    c.par.display.expr = "op.Show.par.Mode == %r" % MODE_ONLY[bn] + (' and (%s)' % SHOW_IF[bn] if bn in SHOW_IF else '')
            BUTTONS.append((bn, bn))
            x += w
LABELS = {
    'btn_rehearse': "'\\u25a0 Stop' if op.Show.op('logic').module.state() != 'idle' and op.Show.op('logic').module.kind() == 'rehearse' else 'Rehearse'",
    'btn_record': "'\\u25a0 Stop' if op.Show.op('logic').module.state() != 'idle' and op.Show.op('logic').module.kind() == 'record' else '\\u25cf Record'",
    'btn_chart': ("(lambda t: t if len(t) <= %d else t[:%d].rstrip() + '\\u2026')"
                  "(op.Song.par.Chart.menuLabels[op.Song.par.Chart.menuIndex])" % (CHART_CHARS[0], CHART_CHARS[0] - 1)),
    'btn_key': "(op.Song.op('engine').module.song().key + ' (chart)' if op.Song.par.Key == 'default' and op.Song.op('engine').module.song() else op.Song.par.Key.eval())",
    'btn_tempo_down': "'\\u2212'",
    'btn_tempo': "'%d bpm' % round(op.Song.par.Tempo.eval())",
    'btn_tempo_up': "'+'",
    'btn_mode': "op.Show.par.Mode.menuLabels[op.Show.par.Mode.menuIndex]",
    'btn_me': "(op.Visuals.op('landscape').par.Mestyle.eval().capitalize() if op.Visuals.op('landscape').par.Meplace == 'background' else 'Tile ' + {'top_left': '\\u2196', 'top_right': '\\u2197', 'bottom_left': '\\u2199', 'bottom_right': '\\u2198'}[op.Visuals.op('landscape').par.Meplace.eval()])",
    'btn_camera': "'On' if op.Show.par.Camerainshot else 'Off'",
    'btn_format': "'16:9' if op.Config.par.Preset == 'landscape_720' else '9:16'",
    'btn_take': "op.Show.op('playback').module.label()",
    'btn_play': "'\\u25a0 Stop' if op.Show.op('playback').module.playing() else '\\u25b6 Play'",
    'btn_delete': "'Delete?' if op.Show.op('playback').module.delete_armed() else 'Delete'",
    'btn_export': "op.Show.op('export').module.label()",
    'btn_meter': "op.Song.op('engine').module.meter_label()",
    'btn_clickv': "'Visual'",
    'btn_clicka': "'Audio'",
    'btn_clickevery': "op.Show.par.Clickevery.eval().capitalize()",
    'btn_ncaption': "'On' if op.Visuals.op('notation').par.Labels else 'Off'",
    'btn_nmap': "'On' if op.Visuals.op('notation').par.Allchords else 'Off'",
    'btn_nnames': "'On' if op.Visuals.op('notation').par.Names else 'Off'",
    'btn_ndo': "'Movable do' if op.Visuals.op('notation').par.Do == 'movable' else 'Fixed do'",
    'btn_nphrasing': "op.Visuals.op('notation').op('prims_callbacks').module.phrasing_label()",
    'btn_gview': "{'bodycam': 'Body cam', 'follow': 'Follow', 'overview': 'Above'}.get(op.Visuals.op('galaxy').par.View.eval(), '?')",
    'btn_gtex': "op.Visuals.op('galaxy').par.Texture.eval().capitalize()",
    'btn_gmedium': "op.Visuals.op('galaxy').par.Medium.eval().capitalize()",
    'btn_rtext': "op.Visuals.op('recitation').par.Recitation.menuLabels[op.Visuals.op('recitation').par.Recitation.menuIndex][:14] if op.Visuals.op('recitation').par.Recitation.menuLabels else ''",
    'btn_rview': "op.Visuals.op('recitation').par.View.eval().capitalize()",
    'btn_hhero': "op.Visuals.op('heroes').op('engine').module.hero_label()[:20]",
    'btn_hlook': "op.Visuals.op('heroes').par.Look.menuLabels[op.Visuals.op('heroes').par.Look.menuIndex]",
    'btn_hmorph': "op.Show.op('buttons').module.morph_label()",
    'btn_hcredit': "'On' if op.Visuals.op('heroes').par.Credit else 'Off'",
    'btn_hedges': "op.Visuals.op('heroes').par.Edges.eval().capitalize()",
    'btn_hseep': "op.Show.op('buttons').module.seep_label()",
    'btn_rbirth': "op.Visuals.op('recitation').par.Births.eval().capitalize()",
    'btn_rflow': "op.Visuals.op('recitation').par.Flow.eval().capitalize()",
    'btn_rrhythm': "op.Visuals.op('recitation').par.Rhythm.eval().capitalize()",
    'btn_rsens': "op.Show.op('buttons').module.sens_label()",
    'btn_rguard': "op.Show.op('buttons').module.guard_label()",
    'btn_rrestart': "'Restart'",
    'btn_xtitle': "{'off': 'Off', 'title': 'Title', 'title_line': 'Title + line'}[op.Config.par.Exporttitle.eval()]",
    'btn_xhuman': "op.Config.par.Exporthuman.eval().capitalize()",
    'btn_stage': "('Open' if op.Show.op('stage_window').isOpen else 'Closed') if absTime.frame else ''",
    'btn_spout': "{'off': 'Off', 'ndi': 'NDI', 'spout': 'Spout'}[op.Show.par.Share.eval()]",
    'btn_mthick': "op.Show.op('buttons').module.medium_label('btn_mthick')",
    'btn_mpress': "op.Show.op('buttons').module.medium_label('btn_mpress')",
    'btn_mair': "op.Show.op('buttons').module.medium_label('btn_mair')",
    'btn_mswirl': "op.Show.op('buttons').module.medium_label('btn_mswirl')",
    'btn_mhawk': "op.Show.op('buttons').module.medium_label('btn_mhawk')",
    'btn_mhole': "op.Show.op('buttons').module.medium_label('btn_mhole')",
    'btn_gpstyle': "op.Visuals.op('galaxy').par.Particlestyle.eval().capitalize()",
    'btn_gaview': "'Stars' if op.Visuals.op('galaxy').par.Attractorview == 'stars' else 'Abstract'",
    'btn_gprot': "'Whisp' if op.Visuals.op('galaxy').par.Protagonist == 'whisp' else 'Comet'",
    'btn_ggrid': "'On' if op.Visuals.op('galaxy').par.Grid else 'Off'",
    'btn_gtether': "'On' if op.Visuals.op('galaxy').par.Tether else 'Off'",
    'btn_gnames': "'On' if op.Visuals.op('galaxy').par.Names else 'Off'",
    'btn_gcaption': "'On' if op.Visuals.op('galaxy').par.Labels else 'Off'",
}
for bn, ex in LABELS.items():
    pn.op(bn).op('label').par.text.expr = ex
# ---------------------------------------------------------------- dropdowns (modules/show/picker.py)
PK = synced(SH, textDAT, 'picker', 'modules/show/picker.py', 600, 0).module
PROWS, PROW_H, PLIST_W = PK.ROWS, PK.ROW_H, PK.LIST_W
pk = pn.create(containerCOMP, 'picker')
pk.nodeX, pk.nodeY = 0, 400
pk.par.w, pk.par.h = PLIST_W, (PROWS + 1) * PROW_H + 8
pk.par.display = False
if hasattr(pk.par, 'layer'):
    pk.par.layer = 10
pbg = pk.create(rectangleTOP, 'bg')
pbg.par.outputresolution = 'custom'
pbg.par.resolutionw, pbg.par.resolutionh = PLIST_W, (PROWS + 1) * PROW_H + 8
pbg.par.sizeunit = 'fraction'
pbg.par.sizex = pbg.par.sizey = 1
pbg.par.cornerradiusunit = 'pixels'
pbg.par.cornerradius = 8
pbg.par.borderwidthunit = 'pixels'
pbg.par.borderwidth = 1
pbg.par.fillcolorr, pbg.par.fillcolorg, pbg.par.fillcolorb = 0.075, 0.08, 0.10
pbg.par.borderr, pbg.par.borderg, pbg.par.borderb = 0.30, 0.32, 0.40
pbg.par.bgalpha = 0
pk.par.top = pbg.path
PH = (PROWS + 1) * PROW_H + 8
PICK_ROWS = []
for i in range(-1, PROWS):
    nm = 'pick_search' if i < 0 else 'pick_row%d' % i
    rw = pk.create(containerCOMP, nm)
    rw.nodeX, rw.nodeY = 150 * (i + 1), 0
    rw.par.x, rw.par.y, rw.par.w, rw.par.h = 4, PH - 4 - (i + 2) * PROW_H, PLIST_W - 8, PROW_H
    rb = rw.create(rectangleTOP, 'bg')
    rb.par.outputresolution = 'custom'
    rb.par.resolutionw, rb.par.resolutionh = PLIST_W - 8, PROW_H
    rb.par.sizeunit = 'fraction'
    rb.par.sizex = rb.par.sizey = 1
    rb.par.cornerradiusunit = 'pixels'
    rb.par.cornerradius = 5
    rb.par.bgalpha = 0
    rt = rw.create(textTOP, 'label')
    rt.inputConnectors[0].connect(rb)
    rt.par.outputresolution = 'custom'
    rt.par.resolutionw, rt.par.resolutionh = PLIST_W - 8, PROW_H
    rt.par.font, rt.par.fontsizex = FONT, FONT_SIZE - 1
    rt.par.alignx, rt.par.aligny = 'left', 'center'
    rt.par.positionunit = 'pixels'
    rt.par.positionx = 10
    rt.par.bgalpha = 0
    rw.par.top = rt.path
    if i < 0:
        rb.par.fillcolorr, rb.par.fillcolorg, rb.par.fillcolorb = 0.11, 0.12, 0.15
        rt.par.text.expr = "op.Show.op('picker').module.search_text() if absTime.frame else ''"
        for ch in 'rgb':
            getattr(rt.par, 'fontcolor' + ch).expr = "0.93 if op.Show.op('picker').module.M()['query'] else 0.5"
    else:
        rt.par.text.expr = "op.Show.op('picker').module.row_label(%d) if absTime.frame else ''" % i
        st = "op.Show.op('picker').module.row_state(%d)" % i
        for k, ch in enumerate('rgb'):
            getattr(rb.par, 'fillcolor' + ch).expr = '%r if %s == 2 else (%r if parent().panel.rollover else %r)' % (
                (0.20, 0.36, 0.62)[k], st, HOVER[k], (0.075, 0.08, 0.10)[k])
            getattr(rt.par, 'fontcolor' + ch).val = 0.93
        rw.par.display.expr = '%s > 0 if absTime.frame else False' % st
        PICK_ROWS.append(rw)
pkeys = ensure(SH, keyboardinDAT, 'picker_keys', 600, -150)
pkeys.par.maxlines = 20
pkx = ensure(SH, datexecuteDAT, 'picker_keyexec', 800, -150)
pkx.text = ("# Keys for an open dropdown (modules/show/picker.py): the newest row of picker_keys, on key down.\n"
            "def onTableChange(dat):\n"
            "    P = op.Show.op('picker').module\n"
            "    if dat.numRows < 2 or not P.is_open():\n"
            "        return\n"
            "    r = {dat[0, c].val: dat[dat.numRows - 1, c].val for c in range(dat.numCols)}\n"
            "    if str(r.get('state', '1')).lower() in ('0', 'up', 'false'):\n"
            "        return\n"
            "    P.key(r.get('key', ''), r.get('character', ''))\n"
            "    return\n")
pkx.par.dat = pkeys.path
pkx.par.tablechange = True
btns = synced(SH, panelexecuteDAT, 'buttons', 'modules/show/buttons.py', 400, 0)
btns.par.panels = ' '.join([pn.op(bn).path for bn, _ in BUTTONS] + [r.path for r in PICK_ROWS])
btns.par.panelvalue = 'select'
btns.par.offtoon = True
win = ensure(SH, windowCOMP, 'window', 400, -150)
win.par.winop = pn.path
win.par.title = 'TDlive'
win.par.winw, win.par.winh = PANEL_W, CTRL_H + MON_H + HEAD_H
win.par.size = 'custom' if 'custom' in win.par.size.menuNames else win.par.size.eval()

op('/').time.play = True
SH.op('logic').module.watchdog()                       # keeps the timeline playing from now on
REPORT['errors'] = {o.path: o.errors() for o in P.findChildren(depth=None) if o.errors() and 'mcp_webserver' not in o.path}
REPORT['warnings'] = {o.path: o.warnings() for o in P.findChildren(depth=None) if o.warnings() and 'mcp_webserver' not in o.path}
build_report = REPORT
