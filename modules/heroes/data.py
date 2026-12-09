# Script TOP callbacks (visuals/heroes/data): the shape's light + the melody's comets, one RGBA8 texture a frame.
def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    scriptOp.copyNumpyArray(op('engine').module.data())
    return
