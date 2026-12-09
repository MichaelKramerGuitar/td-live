# Panel Execute DAT on the TDlive window's buttons. Each button is a small Container COMP;
# its name says what it does.
def L():
    return op.Show.op('logic').module


# Harmony Galaxy › Medium (Image 2): each button steps through a few levels of one setting.
_STD = [(0.0, 'Off'), (0.5, 'Low'), (1.0, 'Normal'), (2.0, 'High'), (3.0, 'Max')]
MEDIUM_LEVELS = {
    'btn_mthick': ('Thickness', _STD), 'btn_mpress': ('Pressure', _STD), 'btn_mair': ('Air', _STD),
    'btn_mswirl': ('Tensionswirl', _STD), 'btn_mhawk': ('Hawking', _STD),
    'btn_mhole': ('Horizon', [(0.03, 'Small'), (0.045, 'Normal'), (0.065, 'Large'), (0.09, 'Huge')]),
}


def _level(name):
    par, levels = MEDIUM_LEVELS[name]
    v = getattr(op.Visuals.op('galaxy').par, par).eval()
    return min(range(len(levels)), key=lambda i: abs(levels[i][0] - v))


def medium_label(name):
    return MEDIUM_LEVELS[name][1][_level(name)][1]


MORPH = [(0.0, 'On the chord'), (0.5, '\u00bd bar'), (1.0, '1 bar'), (2.0, '2 bars'), (4.0, '4 bars')]


def morph_label():
    v = op.Visuals.op('heroes').par.Morph.eval()
    return min(MORPH, key=lambda m: abs(m[0] - v))[1]


SEEP = [(0.0, 'Off'), (0.35, 'Low'), (0.7, 'Normal'), (1.2, 'High'), (2.0, 'Max')]


def seep_label():
    v = op.Visuals.op('heroes').par.Seep.eval()
    return min(SEEP, key=lambda m: abs(m[0] - v))[1]


SENS = [(0.5, 'Low'), (1.0, 'Normal'), (1.6, 'High'), (2.5, 'Max')]


GUARD = [(0.08, 'Short'), (0.11, 'Normal'), (0.16, 'Long'), (0.22, 'Longest')]


def guard_label():
    v = op.Visuals.op('recitation').par.Guard.eval()
    return min(GUARD, key=lambda g: abs(g[0] - v))[1]


def sens_label():
    v = op.Visuals.op('recitation').par.Sensitivity.eval()
    return min(SENS, key=lambda s: abs(s[0] - v))[1]


def onOffToOn(panelValue):
    name = panelValue.owner.name
    S = op.Show
    P = S.op('picker').module                      # dropdowns (modules/show/picker.py)
    if name.startswith('pick_row'):
        P.pick_row(int(name[8:]))
        return
    if P.is_open():
        was = P.M()['open']
        P.close()
        if was == name:                            # the same button again: just close
            return
    if P.open_for(name):
        return
    if name == 'btn_rehearse':
        L().stop() if L().state() != 'idle' else L().start('rehearse')
    elif name == 'btn_record':
        L().stop() if L().state() != 'idle' else L().start('record')
    elif name == 'btn_mode':
        S.par.Mode.menuIndex = (S.par.Mode.menuIndex + 1) % len(S.par.Mode.menuNames)
    elif name == 'btn_camera':
        S.par.Camerainshot = not S.par.Camerainshot.eval()
    elif name == 'btn_chart' and L().state() == 'idle':
        p = op.Song.par.Chart
        p.menuIndex = (p.menuIndex + 1) % len(p.menuNames)
        op.Song.op('setup').module.chart_changed()
    elif name == 'btn_key' and L().state() == 'idle':
        p = op.Song.par.Key
        p.menuIndex = (p.menuIndex + 1) % len(p.menuNames)
    elif name == 'btn_meter' and L().state() == 'idle':
        p = op.Song.par.Meter
        p.menuIndex = (p.menuIndex + 1) % len(p.menuNames)
    elif name == 'btn_tempo_down' and L().state() == 'idle':
        op.Song.par.Tempo = max(30, op.Song.par.Tempo.eval() - 2)
    elif name == 'btn_tempo_up' and L().state() == 'idle':
        op.Song.par.Tempo = min(400, op.Song.par.Tempo.eval() + 2)
    elif name == 'btn_tempo' and L().state() == 'idle':     # back to the chart's tempo
        op.Song.op('setup').module.chart_changed(keep_key=True)
    elif name == 'btn_me':                          # background styles, then corner tiles
        L_ = op.Visuals.op('landscape')
        combos = [('outline', 'background'), ('ghost', 'background'), ('negative', 'background'),
                  ('outline', 'top_left'), ('outline', 'top_right'), ('outline', 'bottom_left'),
                  ('outline', 'bottom_right')]                  # tiles use the outline look (Tile Look: styled)
        cur = (L_.par.Mestyle.eval(), L_.par.Meplace.eval())
        if cur[1] != 'background':
            cur = ('outline', cur[1])
        i = (combos.index(cur) + 1) % len(combos) if cur in combos else 0
        L_.par.Mestyle, L_.par.Meplace = combos[i]
    elif name in ('btn_clickv', 'btn_clicka'):        # toggle the visual / audio click (the window follows)
        S = op.Show
        v = S.par.Click.eval() in ('visual', 'both')
        a = S.par.Click.eval() in ('audio', 'both')
        if name == 'btn_clickv':
            v = not v
        else:
            a = not a
        S.par.Click = {(0, 0): 'off', (1, 0): 'visual', (0, 1): 'audio', (1, 1): 'both'}[(int(v), int(a))]
        win = op.Click.op('window')
        if name == 'btn_clickv':
            (win.par.winopen if v else win.par.winclose).pulse()
    elif name in ('btn_ncaption', 'btn_nmap', 'btn_nnames'):     # Notation mode toggles
        N = op.Visuals.op('notation')
        par = {'btn_ncaption': N.par.Labels, 'btn_nmap': N.par.Allchords, 'btn_nnames': N.par.Names}[name]
        par.val = not par.eval()
    elif name in ('btn_ggrid', 'btn_gtether', 'btn_gnames', 'btn_gcaption'):     # Harmony Galaxy toggles
        G = op.Visuals.op('galaxy')
        par = {'btn_ggrid': G.par.Grid, 'btn_gtether': G.par.Tether, 'btn_gnames': G.par.Names,
               'btn_gcaption': G.par.Labels}[name]
        par.val = not par.eval()
    elif name in ('btn_gtex', 'btn_gpstyle', 'btn_gaview', 'btn_gmedium'):     # Harmony Galaxy: textures
        G = op.Visuals.op('galaxy')
        par = {'btn_gtex': G.par.Texture, 'btn_gpstyle': G.par.Particlestyle, 'btn_gaview': G.par.Attractorview,
               'btn_gmedium': G.par.Medium}[name]
        names = list(par.menuNames)
        par.val = names[(names.index(par.eval()) + 1) % len(names)]
    elif name in ('btn_rtext', 'btn_rview', 'btn_rbirth', 'btn_rflow', 'btn_rrhythm'):        # Recitation
        R = op.Visuals.op('recitation')
        par = {'btn_rtext': R.par.Recitation, 'btn_rview': R.par.View, 'btn_rbirth': R.par.Births,
               'btn_rflow': R.par.Flow, 'btn_rrhythm': R.par.Rhythm}[name]
        par.menuIndex = (par.menuIndex + 1) % len(par.menuNames)
    elif name in ('btn_hhero', 'btn_hlook', 'btn_hedges'):       # Heroes
        HR = op.Visuals.op('heroes')
        par = {'btn_hhero': HR.par.Hero, 'btn_hlook': HR.par.Look, 'btn_hedges': HR.par.Edges}[name]
        par.menuIndex = (par.menuIndex + 1) % len(par.menuNames)
    elif name == 'btn_hmorph':
        HR = op.Visuals.op('heroes')
        k = [l for _, l in MORPH].index(morph_label())
        HR.par.Morph = MORPH[(k + 1) % len(MORPH)][0]
    elif name == 'btn_hseep':
        HR = op.Visuals.op('heroes')
        k = [l for _, l in SEEP].index(seep_label())
        HR.par.Seep = SEEP[(k + 1) % len(SEEP)][0]
    elif name == 'btn_hcredit':
        HR = op.Visuals.op('heroes')
        HR.par.Credit = not HR.par.Credit.eval()
    elif name == 'btn_rsens':
        R = op.Visuals.op('recitation')
        k = [l for _, l in SENS].index(sens_label())
        R.par.Sensitivity = SENS[(k + 1) % len(SENS)][0]
    elif name == 'btn_rguard':                                     # how soon a new attack may count
        R = op.Visuals.op('recitation')
        k = [l for _, l in GUARD].index(guard_label())
        R.par.Guard = GUARD[(k + 1) % len(GUARD)][0]
    elif name == 'btn_rrestart':
        op.Visuals.op('recitation').op('engine').module.reset()
    elif name in ('btn_xtitle', 'btn_xhuman'):                    # export add-ons
        par = op.Config.par.Exporttitle if name == 'btn_xtitle' else op.Config.par.Exporthuman
        par.menuIndex = (par.menuIndex + 1) % len(par.menuNames)
    elif name == 'btn_stage':                                      # the visuals-only window (projector)
        w = op.Show.op('stage_window')
        w.par.winclose.pulse() if w.isOpen else w.par.winopen.pulse()
    elif name == 'btn_spout':                                      # share the visuals: off / NDI / Spout
        S.par.Share.menuIndex = (S.par.Share.menuIndex + 1) % len(S.par.Share.menuNames)
    elif name in MEDIUM_LEVELS:
        par, levels = MEDIUM_LEVELS[name]
        getattr(op.Visuals.op('galaxy').par, par).val = levels[(_level(name) + 1) % len(levels)][0]
    elif name == 'btn_gprot':
        G = op.Visuals.op('galaxy')
        G.par.Protagonist = 'comet' if G.par.Protagonist == 'whisp' else 'whisp'
    elif name == 'btn_gview':
        G = op.Visuals.op('galaxy')
        names = list(G.par.View.menuNames)
        G.par.View = names[(names.index(G.par.View.eval()) + 1) % len(names)]
    elif name == 'btn_ndo':
        N = op.Visuals.op('notation')
        N.par.Do = 'fixed' if N.par.Do == 'movable' else 'movable'
    elif name == 'btn_nphrasing':
        N = op.Visuals.op('notation')
        names = list(N.par.Phrasing.menuNames)
        N.par.Phrasing = names[(names.index(N.par.Phrasing.eval()) + 1) % len(names)]
    elif name == 'btn_clickevery':
        S = op.Show
        names = list(S.par.Clickevery.menuNames)
        S.par.Clickevery = names[(names.index(S.par.Clickevery.eval()) + 1) % len(names)]
    elif name == 'btn_export' and L().state() == 'idle':
        op.Show.op('export').module.export_selected()
    elif name == 'btn_take' and L().state() == 'idle':
        op.Show.op('playback').module.select_next()
    elif name == 'btn_delete' and L().state() == 'idle':
        op.Show.op('playback').module.delete_selected()
    elif name == 'btn_play' and L().state() == 'idle':
        op.Show.op('playback').module.toggle()
    elif name == 'btn_format' and L().state() == 'idle':   # never change size mid-take
        C = op.Config
        C.par.Preset.menuIndex = (C.par.Preset.menuIndex + 1) % len(C.par.Preset.menuNames)
    return
