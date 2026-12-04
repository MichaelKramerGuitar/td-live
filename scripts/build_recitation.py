# Build the "Recitation" mode (visuals/recitation): the guitar speaks a text, a syllable per attack.
# Run by build_live.py (needs its helpers: ensure, synced, page, has).
#   engine (modules/recitation/engine.py): attacks (tools/attacks.py) -> Reciter (tools/recitation.py) -> colours
#   spec_reg / spec_bold -> txt_reg / txt_bold (Text TOPs: every syllable, white, laid out once per text)
#   data (Script TOP: engine.data()) -> draw (GLSL: modules/recitation/draw.frag) -> out1
V = op('/project1/visuals')
R = ensure(V, baseCOMP, 'recitation', 0, -900)
W, H = 'op.Config.par.Width', 'op.Config.par.Height'

if not has(R, 'Recitation'):
    pg = page(R, 'Recitation')
    pg.appendMenu('Recitation', label='Recitation (recitations/*.yaml)')
    pg.appendMenu('Flow', label='Flow')
    pg.appendMenu('View', label='View')
    pg.appendMenu('Births', label='One Attack Gives Birth To')
    pg.appendFloat('Sensitivity', label='Attack Sensitivity')
    pg.appendFloat('Gate', label='Attack Gate (dB: quieter is ignored)')
    pg.appendFloat('Clarity', label='Pitch Confidence for Colour (0..1)')
    pg.appendFloat('Ghost', label='Rehearsal: Text To Come (alpha)')
    pg.appendFloat('Outline', label='Outline (alpha)')
    pg.appendFloat('Vibrate', label='String Vibration')
    pg.appendFloat('Brightness', label='Brightness')
    pg.appendPulse('Restart', label='Restart the Text')
    pg.appendPulse('Nudgeforward', label='Nudge Forward (a syllable)')
    pg.appendPulse('Nudgeback', label='Nudge Back')
    pg.appendPulse('Reload', label='Reload Recitations')
    for k, v in (('Sensitivity', 1.0), ('Gate', -48.0), ('Clarity', 0.6), ('Ghost', 0.12), ('Outline', 0.35),
                 ('Vibrate', 1.0), ('Brightness', 1.0)):
        R.par[k] = v
        R.par[k].default = v
R.par.Flow.menuNames, R.par.Flow.menuLabels = ['down', 'up'], ['Down (reads as a poem)', 'Up (grows toward the headstock)']
R.par.View.menuNames = ['reveal', 'rehearsal', 'secret']
R.par.View.menuLabels = ['Reveal (only what you have played)', 'Rehearsal (the text to come, faint)',
                         'Secret (nothing until the last syllable)']
R.par.Births.menuNames, R.par.Births.menuLabels = ['syllable', 'word'], ['A Syllable', 'A Word']

eng = synced(R, textDAT, 'engine', 'modules/recitation/engine.py', -400, 0)
synced(R, textDAT, 'data_callbacks', 'modules/recitation/data.py', -400, -150)
px = synced(R, parameterexecuteDAT, 'pars', 'modules/recitation/pars.py', -400, 150)
px.par.op = R.path
px.par.pars = '*'
px.par.onpulse = True
px.par.valuechange = True

for nm, ff, y in (('txt_reg', 'C:/Windows/Fonts/segoeui.ttf', 150), ('txt_bold', 'C:/Windows/Fonts/segoeuib.ttf', 0)):
    sp = ensure(R, tableDAT, nm.replace('txt', 'spec'), -200, y)
    t = ensure(R, textTOP, nm, 0, y)
    t.par.outputresolution = 'custom'
    t.par.resolutionw.expr, t.par.resolutionh.expr = W, H
    t.par.fontfile = ff
    t.par.fontsizexunit = 'pixels'
    t.par.alignx, t.par.aligny = 'left', 'bottom'
    t.par.bgalpha = 0
    t.par.fontcolorr = t.par.fontcolorg = t.par.fontcolorb = 1.0
    t.par.text = ''
    t.par.specdat = sp.path
dt = ensure(R, scriptTOP, 'data', 0, -150)
dt.par.callbacks = R.op('data_callbacks').path
dt.par.format = 'rgba32float'
fr = synced(R, textDAT, 'draw_frag', 'modules/recitation/draw.frag', 150, 250)
dr = R.op('draw')
if dr is None:
    dr = R.create(glslTOP, 'draw')
    dr.nodeX, dr.nodeY = 200, 0
dr.par.pixeldat = fr.path
dr.par.outputresolution = 'custom'
dr.par.resolutionw.expr, dr.par.resolutionh.expr = W, H
dr.par.format = 'rgba8fixed'
dr.inputConnectors[0].connect(R.op('txt_reg'))
dr.inputConnectors[1].connect(R.op('txt_bold'))
dr.inputConnectors[2].connect(dt)
o1 = ensure(R, nullTOP, 'out1', 400, 0)
o1.inputConnectors[0].connect(dr)
tk = ensure(R, executeDAT, 'tick', -400, -300)
tk.text = ("# Recitation mode, each frame: listen, advance, colour (only while the mode is showing)\n"
           "def onFrameStart(frame):\n"
           "    if op.Show.par.Mode == 'recitation':\n"
           "        op('engine').module.tick()\n"
           "        op('data').cook(force=True)\n"
           "    return\n")
tk.par.framestart = True
tk.par.active = True
R.op('engine').module.reload_menu()
if not has(R, 'Guard'):
    R.op('engine')                                    # (built above)
    page(R, 'Recitation').appendFloat('Guard', label='Repeat Guard (s: a new attack no sooner than this)')
    R.par.Guard = 0.11
    R.par.Guard.default = 0.11
if not has(R, 'Rhythm'):
    page(R, 'Recitation').appendMenu('Rhythm', label='Rhythm')
R.par.Rhythm.menuNames = ['guided', 'free']
R.par.Rhythm.menuLabels = ["Guided (the recitation's suggested rhythm; your tempo)", 'Free (attacks only)']
new_rubato = not has(R, 'Rubato')
if new_rubato:
    page(R, 'Recitation').appendMenu('Rubato', label='Rubato (how far from TEMPO the playing may go)')
R.par.Rubato.menuNames = ['tight', 'normal', 'loose']
R.par.Rubato.menuLabels = ['Tight (1.3x either way)', 'Normal (1.6x)', 'Loose (2.2x)']
R.par.Rubato.default = 'normal'
if new_rubato or R.par.Rubato.eval() not in ('tight', 'normal', 'loose'):
    R.par.Rubato = 'normal'
REPORT['recitation'] = [o.name + ': ' + o.errors() for o in R.children if o.errors()] or 'ok'
