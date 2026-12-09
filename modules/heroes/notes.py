# Script TOP callbacks (visuals/heroes/notes): the melody's comets as a float texture for draw.frag.
def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    scriptOp.copyNumpyArray(op('engine').module.notes_data())
    return
