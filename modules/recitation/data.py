# Script TOP callbacks (visuals/recitation/data): the engine's state as a small float texture for draw.frag.
def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    scriptOp.copyNumpyArray(op('engine').module.data())
    return
