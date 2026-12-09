# Script TOP callbacks (visuals/heroes/data): the light as a float texture for draw.frag.
def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    scriptOp.copyNumpyArray(op('engine').module.data())
    return
