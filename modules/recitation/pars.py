# Parameter Execute DAT on visuals/recitation: the pulses, and a fresh layout when the text or its flow changes.
def E():
    return op('engine').module


def onPulse(par):
    n = par.name
    if n == 'Restart':
        E().reset()
    elif n == 'Reload':
        E().reload_menu()
        E().layout(force=True)
    elif n == 'Nudgeforward':
        E().nudge(+1)
    elif n == 'Nudgeback':
        E().nudge(-1)
    return


def onValueChange(par, prev):
    if par.name in ('Recitation', 'Flow'):
        E().layout(force=True)
    elif par.name in ('Rhythm', 'Births', 'Rubato'):
        E().reset()
    return
