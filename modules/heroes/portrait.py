# Script TOP callbacks (visuals/heroes/portrait): the portrait's edges, cooked only when they change.
def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    scriptOp.copyNumpyArray(op('engine').module.portrait_data())
    return
