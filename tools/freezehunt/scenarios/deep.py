# 道具のパネルの中まで手で操作する筋書き: 板を作って複製し、ねじ・棚・くっつける・密着・測る・並べる・
# 図面・検査・保存・開き直し・名前の変更・表示の切り替え・元に戻す、まで。
#   POCHI_DIR=<このフォルダと pochi.py を置いた所> POCHI_OUT=<出力先> POCHI_WORK=<保存先のフォルダ> freecad deep.py
import os, json
os.environ.setdefault("POCHI_N", "6")
src = open(os.environ["POCHI_DIR"] + "/build.py").read().rsplit("\nQtCore.QTimer", 1)[0]
exec(src)
WORK = os.environ.get("POCHI_WORK") or OUT
WORDS = open(OUT + "/words.txt", "w")
def dump(tag):
    WORDS.write("== %s\n" % tag)
    for row in panel_words():
        WORDS.write("   %s\n" % json.dumps(row, ensure_ascii=False))
    WORDS.flush()
def nothing():
    leave()
    if Gui.Selection.getSelection():
        step("何もないところをクリック", lambda: click(QtCore.QPoint(viewport().width() - 30, viewport().height() - 30)), settle=0.5)
def on(i, p):
    """A point of the i-th part, where the part is now"""
    v = bodies()[i].Placement.multVec(App.Vector(*p))
    return (v.x, v.y, v.z)
def fit():
    nothing()
    step("全体を見る", lambda: Gui.SendMsgToActiveView("ViewFit"), settle=1.5)
def grew(n):
    return lambda r: None if r["objects"] > n else "nothing was made (%d objects)" % r["objects"]
def count():
    return len(App.ActiveDocument.Objects)
def check_box(words):
    for b in panel().findChildren(QtWidgets.QCheckBox):
        if b.isVisible() and words in b.text():
            QtTest.QTest.mouseClick(b, Qt.LeftButton, Qt.NoModifier, QtCore.QPoint(8, b.height() // 2))
            return
    raise RuntimeError("no check box says %s" % words)
def screws():
    nothing()
    step("上の面をクリック", lambda: click(on(0, (100, 70, 10))), settle=0.8)
    n = count()
    step("ねじを置く", lambda: press("Unified_PlaceFastener"), settle=2.5, expect=opened)
    step("呼び M4", lambda: choose(1, "M4"), settle=1.0)
    step("平座金", lambda: check_box("平座金"), settle=1.0)
    step("ナット", lambda: check_box("ナット"), settle=1.0)
    dump("ねじを置く"); look("screw")
    step("✓ 終わる", lambda: press_text("✓ 終わる"), settle=2.5, expect=lambda r: closed(r) or grew(n)(r))
def shelf():
    nothing()
    n = count()
    step("部品の棚", lambda: press("Unified_PartsShelf"), settle=2.5, expect=opened)
    step("穴のふちをクリック", lambda: click(on(0, (38, 40, 10))), settle=2.5)
    dump("部品の棚"); look("shelf")
    step("✓ 終わる", lambda: press_text("✓ 終わる"), settle=2.0, expect=closed)
def stick():
    nothing()
    moved = bodies()[1]
    was = moved.Placement.Base
    step("2 つ目の部品の上の面をクリック", lambda: click(on(1, (100, 70, 10))), settle=0.8)
    step("面をくっつける", lambda: press("Unified_SnapFaces"), settle=2.0, expect=opened)
    step("相手の面をクリック", lambda: click(on(2, (100, 70, 10))), settle=2.0)
    step("向きを反転", lambda: check_box("向きを反転"), settle=1.5)
    step("すき間 5", lambda: set_number(0, "5"), settle=1.5)
    dump("面をくっつける"); look("stick")
    step("✓ 終わる", lambda: press_text("✓ 終わる"), settle=2.0,
         expect=lambda r: closed(r) or (None if moved.Placement.Base != was else "the part did not move"))
    step("元に戻す", lambda: key(Qt.Key_Z, Qt.ControlModifier), settle=1.5,
         expect=lambda r: None if moved.Placement.Base == was else "undo did not put the part back")
def touch():
    nothing()
    step("密着させる（何も選ばずに）", lambda: press("Unified_SnapContact"), settle=1.0,
         expect=lambda r: None if KANA.search(mw().statusBar().currentMessage()) else "it did not say what to pick")
    moved, other = bodies()[3], bodies()[4]
    was = moved.Placement.Base
    step("ツリーで 4 つ目の部品", lambda: tree_click(moved.Label), settle=0.8)
    step("Ctrl+ツリーで 5 つ目の部品", lambda: tree_click(other.Label, Qt.ControlModifier), settle=0.8)
    step("密着させる", lambda: press("Unified_SnapContact"), settle=5.0,
         expect=lambda r: None if moved.Placement.Base != was else "the part did not move: %s" % mw().statusBar().currentMessage())
    look("touch")
    step("元に戻す", lambda: press("Std_Undo"), settle=1.5,
         expect=lambda r: None if moved.Placement.Base == was else "undo did not put the part back")
def measure():
    nothing()
    step("測る", lambda: press("Std_Measure"), settle=1.5, expect=opened)
    step("面をクリック", lambda: click(on(0, (60, 60, 10))), settle=1.0)
    step("Ctrl+別の部品の面をクリック", lambda: click(on(1, (60, 60, 10)), modifier=Qt.ControlModifier), settle=1.5)
    dump("測る"); look("measure")
    result = [w.text() for w in panel().findChildren(QtWidgets.QLineEdit) if w.isVisible() and w.isReadOnly()]
    step("結果を見る", lambda: None, settle=0.2, expect=lambda r: None if any(t.strip("- ") for t in result) else "no result is shown: %s" % result)
    step("閉じる", lambda: press_text("閉じる", within=panel()), settle=1.0, expect=closed)
def row():
    nothing()
    step("ツリーで 切り抜き", lambda: tree_click("切り抜き"), settle=0.8)
    n = count()
    step("まっすぐ並べる", lambda: press("PartDesign_LinearPattern"), settle=2.5, expect=opened)
    dump("まっすぐ並べる")
    step("個数 3", lambda: set_number("spinOccurrences", "3"), settle=1.5)
    look("row")
    step("✓ 終わる", lambda: press_text("✓ 終わる"), settle=2.5, expect=lambda r: closed(r) or grew(n)(r))
def tab(words):
    for bar in mw().findChildren(QtWidgets.QTabBar):
        if not bar.isVisible():
            continue
        for i in range(bar.count()):
            if words in bar.tabText(i):
                QtTest.QTest.mouseClick(bar, Qt.LeftButton, Qt.NoModifier, bar.tabRect(i).center())
                return
    raise RuntimeError("no tab says %s" % words)
def front():
    sub = mw().findChild(QtWidgets.QMdiArea).activeSubWindow()
    return sub.windowTitle() if sub else ""
def drawing():
    nothing()
    n = count()
    step("図面を描く", lambda: press("Unified_NewDrawing"), settle=8.0, expect=grew(n))
    look("drawing")
    title = App.ActiveDocument.Label
    step("モデルのタブへ戻る", lambda: tab(title), settle=2.0,
         expect=lambda r: None if "View3D" in type(Gui.ActiveDocument.ActiveView).__name__ else "the model is not in front")
    step("少し待つ（図面に戻されないこと）", lambda: None, settle=3.0,
         expect=lambda r: None if "View3D" in type(Gui.ActiveDocument.ActiveView).__name__ else "the model was pushed behind the sheet")
def check():
    nothing()
    step("検査", lambda: press_text("検査"), settle=10.0)
    look("check")
    step("検査の一覧を閉じる", close_check, settle=1.0)
def save():
    path = os.path.join(WORK, "板と部品（試験）.FCStd")
    def name_it(dialog):
        edit = dialog.findChild(QtWidgets.QLineEdit, "fileNameEdit") or QtWidgets.QApplication.focusWidget()
        QtTest.QTest.keyClick(edit, Qt.Key_A, Qt.ControlModifier)
        edit.insert(path)  # typed by the input method on a real desk; the keys of the test have no kana
        QtTest.QTest.keyClick(edit, Qt.Key_Return)
    step("Ctrl+S", lambda: key(Qt.Key_S, Qt.ControlModifier), settle=3.0, answers=[name_it],
         expect=lambda r: None if os.path.exists(path) else "no file at %s" % path)
    step("保存のあと少し待つ", lambda: None, settle=4.0,
         expect=lambda r: None if not Gui.ActiveDocument.Modified else "the file just saved is marked as changed")
    n = count()
    step("☰ 閉じる", lambda: key(Qt.Key_W, Qt.ControlModifier), settle=2.0,
         expect=lambda r: None if App.ActiveDocument is None or App.ActiveDocument.FileName != path else "the file is still open")
    step("開き直す", lambda: Gui.runCommand("Std_RecentFiles", 0), settle=8.0,
         expect=lambda r: None if r["objects"] == n else "%d objects came back of %d" % (r["objects"], n))
    look("reopened")
def tell():
    d = App.ActiveDocument
    open(OUT + "/tell.txt", "w").write("\n".join("%s %s %s %s %s" % (o.Name, o.Label, o.TypeId, o.State, getattr(o, "Placement", "")) for o in d.Objects if not o.TypeId.startswith("App::")))
    state["n"] += 1; shot("end")
def tree():
    nothing()
    part = bodies()[0]
    step("ツリーで最初の部品をクリック", lambda: tree_click(part.Label), settle=0.6)
    step("F2", lambda: key(Qt.Key_F2), settle=0.8)
    def rename():
        edit = QtWidgets.QApplication.focusWidget()
        QtTest.QTest.keyClick(edit, Qt.Key_A, Qt.ControlModifier)
        edit.insert("土台の板（試験）")
        QtTest.QTest.keyClick(edit, Qt.Key_Return)
    step("名前を入れて Enter", rename, settle=1.0, expect=lambda r: None if part.Label == "土台の板（試験）" else "the label is %s" % part.Label)
    step("Space（隠す）", lambda: key(Qt.Key_Space), settle=1.0, expect=lambda r: None if not part.Visibility else "it is still shown")
    step("Space（出す）", lambda: key(Qt.Key_Space), settle=1.0, expect=lambda r: None if part.Visibility else "it is still hidden")
    look("tree")
def back_and_forth():
    for k in range(5):
        step("元に戻す %d" % (k + 1), lambda: press("Std_Undo"), settle=1.2)
    for k in range(5):
        step("やり直す %d" % (k + 1), lambda: press("Std_Redo"), settle=1.2)
    look("end")
QtCore.QTimer.singleShot(3000, lambda: run({
    "plate": plate, "pocket": pocket, "fillet": fillet, "hole": hole, "more": more, "copies": copies, "fit": fit,
    "screws": screws, "shelf": shelf, "stick": stick, "touch": touch, "measure": measure, "row": row,
    "drawing": drawing, "check": check, "back_and_forth": back_and_forth, "save": save, "tree": tree, "tell": tell}))
