# Build the stage outputs (run by build_live.py, which provides ensure/page/has/menu_name_for_label/REPORT).
#   stage window .. the visuals only (output/final: what gets recorded), no buttons, no status, no click dot, on a
#                   display of its own (the projector). One display only: a framed window, to check it.
#   share ......... output/final sent to other programs, by NDI (with the guitar) or Spout, sender "TDlive".
#   audio routing . Config > Audio Routing: the guitar inputs and where the click / take playback come out.
#   camera take ... the camera recorded next to every take (Takes/<take>_cam.mov), for the export's Human layouts.
P = op('/project1')
SH = op.Show
C = op.Config
O = op.Output
W, H = 'op.Config.par.Width', 'op.Config.par.Height'

# ---------------------------------------------------------------- settings
if not has(SH, 'Stagedisplay'):
    pg = page(SH, 'Stage')
    pg.appendPulse('Openstage', label='Open Stage Window (visuals only)')
    pg.appendPulse('Closestage', label='Close Stage Window')
    pg.appendInt('Stagedisplay', label='Stage Display (0 = this screen, 1 = the projector...)')
    SH.par.Stagedisplay = 1
if has(SH, 'Spout'):                                     # (first try, 2026-12-01: a toggle; now Share)
    SH.par.Spout.destroy()
if not has(SH, 'Share'):
    pg = page(SH, 'Stage')
    pg.appendMenu('Share', label='Share the Visuals (to OBS etc.)')
    if not has(SH, 'Spoutname'):
        pg.appendStr('Spoutname', label='Sender Name')
        SH.par.Spoutname = 'TDlive'
SH.par.Share.menuNames = ['off', 'ndi', 'spout']
SH.par.Share.menuLabels = ['Off', 'NDI (works on this laptop; OBS: DistroAV plugin)',
                           'Spout (OBS: Spout2 plugin; failed on this GPU 2026-12-01)']

if not has(C, 'Clickouts'):
    pg = page(C, 'Audio Routing')
    pg.appendStr('Clickouts', label='Click Outputs (interface outputs, e.g. 3 4 = headphones)')
    pg.appendStr('Playbackouts', label='Take Playback Outputs (e.g. 1 2)')
    C.par.Clickouts = SH.par.Clickoutputs.eval() if has(SH, 'Clickoutputs') else '1 2'
    C.par.Playbackouts = '1 2'
if not has(C, 'Routinginfo'):
    page(C, 'Audio Routing').appendStr('Routinginfo', label='How it fits')
C.par.Routinginfo = ('Guitar Inputs + Input Gain: Devices page. Kemper main outs -> the PA directly; a second Kemper '
                     'out -> the interface for TDlive to listen. TDlive never carries the guitar to the house.')
C.par.Routinginfo.readOnly = True
if has(SH, 'Clickoutputs'):                     # (the old, unused setting: now Config > Audio Routing)
    SH.par.Clickoutputs.enable = False
    SH.par.Clickoutputs.label = 'Click Outputs: see Config > Audio Routing'


def outs_expr(parname):
    # an Audio Device Out's `outputs` from a list of interface output numbers ('3 4' -> '3:Output_3 4:Output_4')
    # (built from the numbers, not the menu: an inactive device's menu is empty until it opens)
    return "' '.join('%%s:Output_%%s' %% (n, n) for n in op.Config.par.%s.eval().split() if n.isdigit()) or '*'" % parname


op('/project1/click/to_interface').par.outputs.expr = outs_expr('Clickouts')
O.op('playback_out').par.outputs.expr = outs_expr('Playbackouts')

# ---------------------------------------------------------------- stage window: the visuals only
sfit = ensure(O, fitTOP, 'stage_fit', 650, 0)            # the take's picture, letterboxed to the display
sfit.inputConnectors[0].connect(O.op('final'))
sfit.par.outputresolution = 'custom'
DISP = "min(int(op.Show.par.Stagedisplay), len(monitors) - 1)"
sfit.par.resolutionw.expr = "monitors[%s].width if len(monitors) > 1 else 960" % DISP
sfit.par.resolutionh.expr = "monitors[%s].height if len(monitors) > 1 else 540" % DISP
sfit.par.fit = 'fitbest'
scont = ensure(SH, containerCOMP, 'stage', 650, -150)    # a container showing the fitted picture
scont.par.w.expr = "op.Output.op('stage_fit').width"
scont.par.h.expr = "op.Output.op('stage_fit').height"
scont.par.top = sfit.path
swin = ensure(SH, windowCOMP, 'stage_window', 650, -300)
swin.par.winop = scont.path
swin.par.title = 'TDlive stage'
swin.par.justifyoffsetto = 'specifydisplay'
swin.par.display.expr = DISP
swin.par.justifyh, swin.par.justifyv = 'center', 'center'
swin.par.size.expr = "'fill' if len(monitors) > 1 else 'custom'"      # a projector: fill it; one screen: a window
swin.par.borders.expr = "len(monitors) < 2"
swin.par.winw, swin.par.winh = 960, 540
swin.par.cursorvisible = 'cursoronmove'

# ---------------------------------------------------------------- spout: the visuals to OBS
sp = ensure(O, syphonspoutoutTOP, 'spout_out', 650, 150)
sp.inputConnectors[0].connect(O.op('final'))
sp.par.sendername.expr = 'op.Show.par.Spoutname'
sp.par.active.expr = "op.Show.par.Share == 'spout'"
nd = ensure(O, ndioutTOP, 'ndi_out', 650, 225)          # NDI: works where Spout can't share the GPU texture
nd.inputConnectors[0].connect(O.op('final'))
nd.par.name.expr = 'op.Show.par.Spoutname'
nd.par.active.expr = "op.Show.par.Share == 'ndi'"
if hasattr(nd.par, 'audiochop'):
    nd.par.audiochop = op.Sources.op('audio_out').path     # the guitar, so OBS gets picture and sound together
REPORT['share'] = [sp.errors(), nd.errors()]

# ---------------------------------------------------------------- the camera, recorded next to each take
if O.op('cam_take') is not None and O.op('cam_take').OPType != 'selectTOP':
    O.op('cam_take').destroy()
ccam = ensure(O, selectTOP, 'cam_take', 650, 300)         # the camera as it is (not the in-shot switch, not cropped;
ccam.par.top = op.Sources.op('camera').path               # the export frames it per layout). A Select: wires can't
                                                          # cross from sources/ into output/.
crec = ensure(O, moviefileoutTOP, 'cam_recorder', 800, 300)
crec.inputConnectors[0].connect(ccam)
crec.par.type = 'movie'
crec.par.videocodec = 'hap'
crec.par.audiochop = ''
crec.par.record = False
if not has(C, 'Recordcamera'):
    page(C, 'Export').appendToggle('Recordcamera', label='Record the Camera Next to Each Take (for Human layouts)')
    C.par.Recordcamera = True

# ---------------------------------------------------------------- export add-ons (modules/show/export.py)
if not has(C, 'Exporttitle'):
    pg = page(C, 'Export')
    pg.appendMenu('Exporttitle', label='Title')
    pg.appendStr('Exporttitletext', label='Title Text (blank = the tune)')
    pg.appendStr('Exportline', label='One Line (blank = the composer)')
    pg.appendMenu('Exportplace', label='Title Place')
    pg.appendFloat('Exporttitlesize', label='Title Size')
    pg.appendFloat('Exportseconds', label='Title Seconds (0 = whole take)')
    pg.appendMenu('Exporthuman', label='Human (the camera recorded with the take)')
    pg.appendMenu('Exportcorner', label='Inset Corner')
    C.par.Exporttitlesize, C.par.Exportseconds = 1.0, 6.0
C.par.Exporttitle.menuNames = ['off', 'title', 'title_line']
C.par.Exporttitle.menuLabels = ['Off', 'Title', 'Title + One Line']
C.par.Exportplace.menuNames = ['lower', 'upper', 'center']
C.par.Exportplace.menuLabels = ['Lower (above the Reels/Shorts captions)', 'Upper', 'Center']
C.par.Exporthuman.menuNames = ['off', 'inset', 'split', 'ghost']
C.par.Exporthuman.menuLabels = ['Off', 'Inset (a corner window)', 'Split (visuals above / beside you)',
                                'Ghost (you faintly behind the visuals)']
C.par.Exportcorner.menuNames = ['top_right', 'top_left', 'bottom_right', 'bottom_left']
C.par.Exportcorner.menuLabels = ['Top Right', 'Top Left', 'Bottom Right', 'Bottom Left']

# ---------------------------------------------------------------- the add-ons, previewed in the window's monitor
import os
# What the next export will look like (title, the camera's layout), drawn over the monitor picture only: takes
# record output/final, which never passes through here.
X = "op.Show.op('export').module"
pcam = ensure(O, selectTOP, 'addon_cam', 650, -250)
pcam.par.top = op.Sources.op('camera').path
texts = []
for i, (nm, which, bold) in enumerate((('addon_title', 'title', True), ('addon_line', 'line', False))):
    t = ensure(O, textTOP, nm, 650, -400 - 120 * i)
    t.par.outputresolution = 'custom'
    t.par.resolutionw.expr, t.par.resolutionh.expr = W, H
    t.par.bgalpha = 0
    t.par.alignx, t.par.aligny = 'left', 'top'
    t.par.text.expr = "%s.preview_text(%r) + ('' if absTime.frame else '')" % (X, which)
    ff = next((f for f in op.Show.op('export').module.FONTS[which] if os.path.exists(f)), '')
    t.par.fontfile = ff                                    # the export's own font files: same look
    t.par.bold = False
    key = 'fs_title' if which == 'title' else 'fs_line'
    t.par.fontsizexunit = 'pixels'                         # (ffmpeg's fontsize is pixels; TD defaults to points)
    t.par.fontsizex.expr = "%s.preview_geom(%r)" % (X, key)
    t.par.positionx.expr = "%s.preview_geom('x')" % X
    t.par.positiony.expr = "-%s.preview_geom(%r)" % (X, 'y_title' if which == 'title' else 'y_line')
    if hasattr(t.par, 'fontcolorr'):
        t.par.fontcolorr = t.par.fontcolorg = t.par.fontcolorb = 1.0
    texts.append(t)
tcomp = ensure(O, compositeTOP, 'addon_text', 800, -450)
tcomp.inputConnectors[0].connect(texts[0])
tcomp.inputConnectors[1].connect(texts[1])
tcomp.par.operand = 'over'
pv = O.op('addon_view')
if pv is not None and pv.OPType != 'glslTOP':
    pv.destroy()
    pv = None
if pv is None:
    pv = O.create(glslTOP, 'addon_view')
    pv.nodeX, pv.nodeY = 650, -100
src = ensure(O, textDAT, 'addon_view_frag', 800, -100)
src.text = open(project.folder + '/modules/show/addon_preview.frag', encoding='utf-8').read()
pv.par.pixeldat = src.path
pv.par.outputresolution = 'custom'
pv.par.resolutionw.expr, pv.par.resolutionh.expr = W, H
pv.inputConnectors[0].connect(O.op('monitor_source'))
pv.inputConnectors[1].connect(pcam)
pv.inputConnectors[2].connect(tcomp)
pv.par.vec0name, pv.par.vec1name = 'uL', 'uRes'
for k, ch in enumerate('xyzw'):
    getattr(pv.par, 'vec0value' + ch).expr = "%s.preview_uniform()[%d] + 0 * absTime.frame" % (X, k)
pv.par.vec1valuex.expr, pv.par.vec1valuey.expr = W, H
pv.par.vec1valuez.expr = "op.Sources.op('camera').width"
pv.par.vec1valuew.expr = "op.Sources.op('camera').height"
pv.par.vec2name = 'uBox'
for k, ch in enumerate('xyzw'):
    getattr(pv.par, 'vec2value' + ch).expr = "%s.preview_inset()[%d] + 0 * absTime.frame" % (X, k)
# the monitor shows the preview; the recorder still records output/final
ov = O.op('preview')
for c_ in ov.inputConnectors:
    if c_.connections and c_.connections[0].owner == O.op('monitor_source'):
        c_.connect(pv)
REPORT['addon_preview'] = pv.errors() or 'ok'
