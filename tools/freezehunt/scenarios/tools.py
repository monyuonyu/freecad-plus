import os
import sys, os
src = open(os.environ["POCHI_DIR"] + "/build.py").read().rsplit("\nQtCore.QTimer", 1)[0]
exec(src)
def try_tool(label, command, setup=None, inside=None, settle=2.5):
    if setup:
        setup()
    step(label, lambda: press(command), settle=settle)
    look(command)
    if inside:
        inside()
    leave()
    if Gui.Selection.getSelection():
        step("何もないところをクリック", lambda: click(QtCore.QPoint(viewport().width() - 30, viewport().height() - 30)), settle=0.5)
top = lambda: step("上の面をクリック", lambda: click((100, 70, 10)), settle=0.8)
def tools():
    try_tool("厚み", "PartDesign_Thickness", top)
    try_tool("回す", "PartDesign_Revolution")
    try_tool("円に並べる", "PartDesign_PolarPattern", lambda: step("ツリーで 切り抜き", lambda: tree_click("切り抜き"), settle=0.8))
    try_tool("測る", "Std_Measure", None, top)
    try_tool("面をくっつける", "Unified_SnapFaces", top)
    try_tool("密着させる", "Unified_SnapContact", top)
    try_tool("ねじを置く", "Unified_PlaceFastener", top)
    try_tool("部品を置く", "Unified_PlacePart")
    try_tool("部品の棚", "Unified_PartsShelf")
    try_tool("その他の道具", "Unified_OtherTools")
    try_tool("変更を見張る", "Unified_WatchChanges")
    try_tool("図面を描く", "Unified_NewDrawing", settle=6.0)
QtCore.QTimer.singleShot(3000, lambda: run({"plate": plate, "pocket": pocket, "fillet": fillet, "tools": tools}))
