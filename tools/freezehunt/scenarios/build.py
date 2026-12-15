# 板を作り、切り抜き・丸め・穴・並べる・複製まで手の操作で進める筋書き（pochi.py）。
#   POCHI_DIR=<このフォルダと pochi.py を置いた所> POCHI_OUT=<出力先> freecad build.py
# pochi.py とこのフォルダの .py を同じフォルダに置いて使う。
import sys, os
sys.path.insert(0, os.environ["POCHI_DIR"])
from pochi import *
def plate():
    step("☰ 新しい部品", lambda: menu("新しい部品"), settle=2.0)
    step("XY 面をクリック", lambda: click((12, 12, 0)), settle=2.0)
    step("長方形", lambda: press_text("長方形"), settle=0.8)
    step("角 1", lambda: click((0, 0, 0)), settle=0.5)
    step("角 2", lambda: click((15, 10, 0)), settle=1.0)
    step("Esc", lambda: key(Qt.Key_Escape), settle=0.6)
    step("寸法", lambda: press_text("寸法"), settle=0.6)
    step("下の辺", lambda: click((8, 0, 0)), settle=0.6)
    step("寸法を置く 120", lambda: click((8, -4, 0)), settle=1.0, answers=[type_and_enter("120")])
    step("Esc", lambda: key(Qt.Key_Escape), settle=0.6)
    step("✓ 終わる", lambda: press_text("✓ 終わる"), settle=2.0)
    step("押し出す", lambda: press("PartDesign_Pad"), settle=2.0)
    step("10", lambda: keys("10"), settle=1.0)
    step("Enter", lambda: key(Qt.Key_Return), settle=2.0, expect=lambda r: None if App.ActiveDocument.Pad.Shape.BoundBox.ZLength == 10 else "the pad is not 10 high")
def pocket():
    step("上の面をクリック", lambda: click((100, 70, 10)), settle=0.8, expect=lambda r: None if Gui.Selection.getSelectionEx() and "Face" in str(Gui.Selection.getSelectionEx()[0].SubElementNames) else "no face is selected")
    step("新しいスケッチ", lambda: press("PartDesign_NewSketch"), settle=2.5, expect=lambda r: None if r["edit"] else "not in a sketch")
    step("円", lambda: press_text("円（中心から）"), settle=0.8)
    step("中心", lambda: click((30, 40, 10)), settle=0.5)
    step("半径", lambda: click((38, 40, 10)), settle=1.0)
    step("Esc", lambda: key(Qt.Key_Escape), settle=0.6)
    step("✓ 終わる", lambda: press_text("✓ 終わる"), settle=2.0)
    step("切り抜く", lambda: press("PartDesign_Pocket"), settle=2.0, expect=lambda r: None if r["panel"] else "no panel")
    step("Enter", lambda: key(Qt.Key_Return), settle=2.0, expect=lambda r: None if not r["panel"] else "the panel is still open")
def fillet():
    step("上の辺をクリック", lambda: click((60, 0, 10)), settle=0.8)
    step("丸め", lambda: press("PartDesign_Fillet"), settle=2.0, expect=lambda r: None if r["panel"] else "no panel")
    step("2", lambda: keys("2"), settle=1.0)
    step("Enter", lambda: key(Qt.Key_Return), settle=2.0, expect=lambda r: None if not r["panel"] else "the panel is still open")
    step("別の辺をクリック", lambda: click((60, 80, 10)), settle=0.8)
    step("面取り", lambda: press("PartDesign_Chamfer"), settle=2.0, expect=lambda r: None if r["panel"] else "no panel")
    step("Enter", lambda: key(Qt.Key_Return), settle=2.0, expect=lambda r: None if not r["panel"] else "the panel is still open")
def hole():
    step("上の面をクリック", lambda: click((100, 20, 10)), settle=0.8)
    step("穴", lambda: press("Unified_Hole"), settle=2.5)
    step("見る", lambda: None, settle=0.3)
def look(tag):
    state["n"] += 1; shot(tag)
closed = lambda r: None if not r["panel"] else "the panel is still open"
opened = lambda r: None if r["panel"] else "no panel came up"
def more():
    step("✓ 終わる（穴）", lambda: press_text("✓ 終わる"), settle=2.0, expect=closed)
    step("ツリーで 穴 をクリック", lambda: tree_click("穴"), settle=0.8)
    step("まっすぐ並べる", lambda: press("PartDesign_LinearPattern"), settle=2.5, expect=opened)
    step("Enter（キーはツリー）", lambda: key(Qt.Key_Return), settle=2.0, expect=closed)
    step("ツリーで 切り抜き をクリック", lambda: tree_click("切り抜き"), settle=0.8)
    step("鏡に映す", lambda: press("PartDesign_Mirrored"), settle=2.5, expect=opened)
    look("mirror")
    step("Esc（キーはツリー）", lambda: key(Qt.Key_Escape), settle=2.0, expect=closed)
def tasks():
    return mw().findChild(QtWidgets.QDockWidget, "Tasks")
def field(n, text):
    """The n-th number field of the open panel: clicked, typed over, Tab"""
    boxes = [w for w in tasks().findChildren(QtWidgets.QAbstractSpinBox) if w.isVisible()]
    w = boxes[n]
    QtTest.QTest.mouseClick(w, Qt.LeftButton)
    pump(0.1)
    QtTest.QTest.keyClick(w, Qt.Key_A, Qt.ControlModifier)
    QtTest.QTest.keyClicks(w, text)
    QtTest.QTest.keyClick(w, Qt.Key_Tab)
def leave():
    if Gui.Control.activeDialog():
        step("Esc", lambda: key(Qt.Key_Escape), settle=0.8)
    if Gui.Control.activeDialog():
        step("終わる/やめる/閉じる", lambda: press_text("やめる", "閉じる", "終わる"), settle=1.0, expect=closed)
def bodies():
    return [o for o in App.ActiveDocument.Objects if o.isDerivedFrom("PartDesign::Body")]
def copies():
    n_copies = int(os.environ.get("POCHI_N", "3"))
    for k in range(1, n_copies + 1):
        have = len(bodies())
        step("ツリーで 部品 をクリック (%d)" % k, lambda: tree_click("部品"), settle=0.6)
        step("Ctrl+C", lambda: key(Qt.Key_C, Qt.ControlModifier), settle=0.6,
             answers=[lambda w: press_text("OK", within=w)] if os.environ.get("POCHI_COPY_ASKS") else ())
        step("Ctrl+V", lambda: key(Qt.Key_V, Qt.ControlModifier), settle=2.0, expect=lambda r: None if len(bodies()) == have + 1 else "no part was pasted (%d bodies)" % len(bodies()))
        new = bodies()[-1]
        step("動かす", lambda: press("Std_TransformManip"), settle=1.5, expect=opened)
        step("U に %d" % (130 * (k % 8)), lambda: field(2, str(130 * (k % 8))), settle=0.8)
        step("V に %d" % (90 * (k // 8)), lambda: field(3, str(90 * (k // 8))), settle=0.8)
        step("✓ 終わる", lambda: press_text("✓ 終わる"), settle=1.5, expect=closed)
        if k % 5 == 0:
            step("元に戻す", lambda: key(Qt.Key_Z, Qt.ControlModifier), settle=1.5)
            step("やり直す", lambda: press("Std_Redo"), settle=1.5)
            step("測る", lambda: press("Std_Measure"), settle=1.5, expect=opened)
            step("面をクリック", lambda: click((60, 40, 10)), settle=1.0)
            leave()
            step("検査", lambda: press_text("検査", "チェック"), settle=6.0)
            step("検査の一覧を閉じる", close_check, settle=1.0)
        if k % 10 == 0:
            look("at%d" % k)
    look("copies")
def tell():
    d = App.ActiveDocument
    open(OUT + "/tell.txt", "w").write("\n".join("%s %s %s %s" % (o.Name, o.Label, o.TypeId, o.State) for o in d.Objects if not o.TypeId.startswith("App::")))
    state["n"] += 1; shot("end")
QtCore.QTimer.singleShot(3000, lambda: run({"plate": plate, "pocket": pocket, "fillet": fillet, "hole": hole, "more": more, "copies": copies, "tell": tell}))
