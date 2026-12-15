import os
src = open(os.environ["POCHI_DIR"] + "/tools.py").read().rsplit("\nQtCore.QTimer", 1)[0]
exec(src)
def sv():
    survey()
def sv2():
    step("XY 面をクリック", lambda: click((12, 12, 0)), settle=2.0)
    survey()
QtCore.QTimer.singleShot(3000, lambda: run({"sv": sv, "plate": plate, "pocket": pocket, "fillet": fillet, "tools": tools, "sv_end": sv}))
