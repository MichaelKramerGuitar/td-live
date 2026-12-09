# Build the "Heroes" mode (visuals/heroes): a hero's portrait outline, lit by a shape that follows the harmony.
# Run by build_live.py (needs its helpers: ensure, synced, page, has).
#   engine (modules/heroes/engine.py, tools/hero_scene.py): song place -> key role -> shape (morphing) -> light
#   data (Script TOP, RGBA8 a frame: the shape + the melody's comets) + portrait (Script TOP: the edges, only on change)
#     -> draw (GLSL: modules/heroes/draw.frag) -> glow -> + credit -> out1
V = op('/project1/visuals')
HR = ensure(V, baseCOMP, 'heroes', 0, -1000)
W, H = 'op.Config.par.Width', 'op.Config.par.Height'

if not has(HR, 'Hero'):
    pg = page(HR, 'Heroes')
    pg.appendMenu('Hero', label='Hero')
    pg.appendMenu('Look', label='Look')
    pg.appendFloat('Morph', label='Morph On A Key Change (bars; 0 = on the chord)')
    pg.appendFloat('Response', label='Response To The Playing')
    pg.appendFloat('Brightness', label='Brightness')
    pg.appendFloat('Glow', label='Glow')
    pg.appendFloat('Linealpha', label='Calabi-Yau: Inner Lines (alpha)')
    pg.appendToggle('Credit', label='Photo Credit')
    pg.appendMenu('Quality', label='Quality')
    pg.appendPulse('Reload', label='Reload Heroes')
    for k, v in (('Morph', 1.0), ('Response', 1.0), ('Brightness', 1.0), ('Glow', 0.5), ('Linealpha', 0.6),
                 ('Credit', True)):
        HR.par[k] = v
        HR.par[k].default = v
if not has(HR, 'Edges'):
    pg = page(HR, 'Heroes')
    pg.appendMenu('Edges', label='Portrait Edges')
    pg.appendFloat('Portraitalpha', label='Portrait (alpha)')
    pg.appendFloat('Shapesize', label='Shape Size (of the frame)')
    pg.appendFloat('Shapealpha', label='Shape (alpha)')
    pg.appendFloat('Clarity', label='Melody: Pitch Confidence Needed (0..1)')
    for k, v in (('Portraitalpha', 0.65), ('Shapesize', 0.8), ('Shapealpha', 0.8), ('Clarity', 0.6)):
        HR.par[k] = v
        HR.par[k].default = v
    HR.par.Edges = 'lines'
if not has(HR, 'Seep'):
    page(HR, 'Heroes').appendFloat('Seep', label='Melody Into The Portrait (0 = none)')
    HR.par.Seep = 0.7
    HR.par.Seep.default = 0.7
if not has(HR, 'Creditline'):
    page(HR, 'Heroes').appendStr('Creditline', label='Photo Credit Line (set by the engine)')
if has(HR, 'Linealpha'):
    HR.par.Linealpha.destroy()
HR.par.Edges.menuNames, HR.par.Edges.menuLabels = ['lines', 'points'], ['Lines', 'Points']
HR.par.Look.menuNames, HR.par.Look.menuLabels = ['attractor', 'calabiyau'], ['Attractors', 'Calabi-Yau']
HR.par.Quality.menuNames, HR.par.Quality.menuLabels = ['half', 'full'], ['Half resolution (fast)', 'Full resolution']

eng = synced(HR, textDAT, 'engine', 'modules/heroes/engine.py', -400, 0)
synced(HR, textDAT, 'data_callbacks', 'modules/heroes/data.py', -400, -150)
dt_ = ensure(HR, scriptTOP, 'data', 0, 0)
dt_.par.callbacks = HR.op('data_callbacks').path
dt_.par.format = 'rgba8fixed'
for old in ('notes', 'notes_callbacks'):                  # (before: a float texture of the comets every frame)
    if HR.op(old) is not None:
        HR.op(old).destroy()
synced(HR, textDAT, 'portrait_callbacks', 'modules/heroes/portrait.py', -400, -450)
nt_ = ensure(HR, scriptTOP, 'portrait', 0, -150)
nt_.par.callbacks = HR.op('portrait_callbacks').path
nt_.par.format = 'rgba8fixed'
fr = synced(HR, textDAT, 'draw_frag', 'modules/heroes/draw.frag', 150, 250)
dr = HR.op('draw')
if dr is None:
    dr = HR.create(glslTOP, 'draw')
    dr.nodeX, dr.nodeY = 200, 0
dr.par.pixeldat = fr.path
dr.par.outputresolution = 'custom'
dr.par.resolutionw.expr, dr.par.resolutionh.expr = W, H
dr.par.format = 'rgba16float'
dr.inputConnectors[0].connect(dt_)
dr.inputConnectors[1].connect(nt_)
nb = ensure(HR, blurTOP, 'notes_near', 200, -250)              # how near a comet is (the portrait takes its colour)
nb.inputConnectors[0].connect(dt_)
nb.par.size.expr = 'max(2, 0.012 * op.Config.par.Height)'
dr.inputConnectors[2].connect(nb)
dr.par.vec0name, dr.par.vec1name, dr.par.vec2name = 'uColour', 'uTone', 'uSeep'
for i, nm in ((0, 'colour'), (1, 'tone'), (2, 'seep')):
    for j, ch in enumerate('xyzw'):
        getattr(dr.par, 'vec%dvalue%s' % (i, ch)).expr = "op('engine').module.U(%r)[%d] if absTime.frame else 0" % (nm, j)
bl = ensure(HR, blurTOP, 'glow_blur', 400, -120)
bl.inputConnectors[0].connect(dr)
bl.par.size.expr = "max(1, 0.005 * op.Config.par.Height * parent().par.Glow)"   # x4 (preshrink 2)
bl.par.preshrink = 2                                    # blur a quarter-size copy: the glow is soft anyway
bl.par.outputresolution = 'half'
lv = ensure(HR, levelTOP, 'glow_level', 550, -120)
lv.inputConnectors[0].connect(bl)
lv.par.opacity.expr = 'parent().par.Glow'
ad = ensure(HR, compositeTOP, 'glow_add', 700, 0)
ad.par.operand = 'add'
ad.inputConnectors[0].connect(dr)
ad.inputConnectors[1].connect(lv)
cr = ensure(HR, textTOP, 'credit', 700, -250)
cr.par.outputresolution = 'custom'
cr.par.resolutionw.expr, cr.par.resolutionh.expr = W, H
cr.par.font = 'Segoe UI'
cr.par.fontsizexunit = 'pixels'
cr.par.fontsizex.expr = 'max(11, 0.016 * min(op.Config.par.Width, op.Config.par.Height))'
cr.par.alignx, cr.par.aligny = 'right', 'bottom'
cr.par.positionunit = 'pixels'
cr.par.positionx.expr = '-0.025 * min(op.Config.par.Width, op.Config.par.Height)'
cr.par.positiony.expr = '0.025 * min(op.Config.par.Width, op.Config.par.Height)'
cr.par.fontcolorr = cr.par.fontcolorg = cr.par.fontcolorb = 0.55
cr.par.bgalpha = 0
cr.par.text.expr = "parent().par.Creditline.eval() if parent().par.Credit else ''"   # changes only with the hero
ov = ensure(HR, compositeTOP, 'with_credit', 850, 0)
ov.par.operand = 'over'
ov.inputConnectors[0].connect(cr)
ov.inputConnectors[1].connect(ad)
o1 = ensure(HR, nullTOP, 'out1', 1000, 0)
o1.inputConnectors[0].connect(ov)
tk = ensure(HR, executeDAT, 'tick', -400, -300)
tk.text = ("# Heroes mode, each frame: the light (only while the mode is showing)\n"
           "def onFrameStart(frame):\n"
           "    if op.Show.par.Mode == 'heroes':\n"
           "        op('engine').module.tick()\n"
           "        op('data').cook(force=True)\n"
           "        m = op('engine').module.M()\n"
           "        if m.pop('portrait_dirty', False):\n"
           "            op('portrait').cook(force=True)\n"
           "    return\n")
tk.par.framestart = True
tk.par.active = True
px = ensure(HR, parameterexecuteDAT, 'pars', -400, 150)
px.text = ("def onPulse(par):\n"
           "    if par.name == 'Reload':\n"
           "        op('engine').module.reload_menu()\n"
           "        op('engine').module.M().pop('hid', None)\n"
           "    return\n")
px.par.op = HR.path
px.par.pars = 'Reload'
px.par.onpulse = True
HR.op('engine').module.reload_menu()
REPORT['heroes'] = [o.name + ': ' + o.errors() for o in HR.children if o.errors()] or 'ok'
