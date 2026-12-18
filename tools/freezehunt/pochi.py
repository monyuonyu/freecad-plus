"""Builds models by pressing what a person presses: the buttons of the tool strip, the 3D view,
the keys, the buttons of the panels. No command is run by name and no property is set by script
(the model is made the way it is made by hand, so what stops or goes wrong by hand shows).

After each press: how long the press took, the longest stop of the window while it settled,
what came up (a dialog, an error in the report view), and a picture when something is off.

  FreeCAD pochi.py        POCHI_OUT=<folder>  POCHI_SCENARIO=<name>[,<name>…]  POCHI_N=<size>
"""
import glob
import json
import os
import re
import sys
import time
import traceback

import FreeCAD as App
import FreeCADGui as Gui
from PySide import QtCore, QtGui, QtWidgets

try:
    from PySide6 import QtTest
except ImportError:
    from PySide2 import QtTest

OUT = os.environ.get("POCHI_OUT", "/tmp/pochi")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "pochi.jsonl"), "w", encoding="utf-8")
SLOW = float(os.environ.get("POCHI_SLOW", "1.0"))  # a stop longer than this is a finding
SHOTS = os.environ.get("POCHI_SHOTS", "findings")  # all | findings | none
Qt = QtCore.Qt
state = {"n": 0, "findings": 0, "report_len": 0, "answers": [], "answered": [], "english_seen": set(), "cut_seen": set()}


def mw():
    return Gui.getMainWindow()


def pump(seconds):
    """The window runs for a while; the longest time one turn of it took"""
    worst = 0.0
    end = time.perf_counter() + seconds
    while time.perf_counter() < end:
        t = time.perf_counter()
        QtWidgets.QApplication.processEvents()
        # what was to be deleted "later" is deleted when the window gets back to its own loop;
        # the scenario runs inside one turn of it, so it is done here (without it the number
        # fields of the sketch tools stayed on the view, which no person sees)
        QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.DeferredDelete)
        worst = max(worst, time.perf_counter() - t)
        time.sleep(0.004)
    return worst


def report_text():
    w = mw().findChild(QtWidgets.QTextEdit, "Report view") or mw().findChild(QtWidgets.QPlainTextEdit, "Report view")
    if w is None:
        for t in mw().findChildren(QtWidgets.QTextEdit):
            if "Report" in type(t).__name__ or "Report" in t.metaObject().className():
                w = t
                break
    return w.toPlainText() if w is not None else ""


def shot(tag):
    name = "%03d_%s.png" % (state["n"], tag)
    mw().grab().save(os.path.join(OUT, name))
    return name


def dialogs():
    """Modal dialogs and popups that are up: what they say; they are closed"""
    said = []
    for _ in range(4):
        w = QtWidgets.QApplication.activeModalWidget()
        if w is None:
            break
        if state["answers"]:
            # a dialog that is part of the work: answered the way a hand answers it
            answer = state["answers"].pop(0)
            state["answered"].append(w.windowTitle())
            answer(w)
            pump(0.3)
            continue
        text = w.windowTitle()
        if isinstance(w, QtWidgets.QMessageBox):
            text += " | " + w.text()
        else:
            text += " | " + " / ".join(x.text() for x in w.findChildren(QtWidgets.QLabel) if x.text())[:300]
        w.grab().save(os.path.join(OUT, "%03d_dialog%d.png" % (state["n"], len(said))))
        said.append("%s: %s" % (type(w).__name__, text))
        QtTest.QTest.keyClick(w, Qt.Key_Escape)
        pump(0.3)
        if QtWidgets.QApplication.activeModalWidget() is w:
            w.close()
            pump(0.2)
    if (said or state["answered"]) and QtWidgets.QApplication.activeWindow() is None:
        # no window manager under Xvfb gives the window back its keys after a dialog closes
        mw().activateWindow()
        pump(0.2)
    return said


KANA = re.compile("[\u3040-\u30ff\u4e00-\u9fff]")
WORD = re.compile("[A-Za-z]{3,}")
TAG = re.compile("<[^>]+>")
# words that are the same in Japanese (keys, formats, names)
SAME = {"shift", "ctrl", "alt", "esc", "enter", "tab", "freecad", "step", "stp", "dxf", "dwg", "pdf", "svg", "stl",
        "jis", "iso", "fcstd", "python", "claude", "github", "max", "min", "auto"}


def english():
    """What is in sight in English only, new since the last look (the window is Japanese:
    a line of English is one whose translation is missing). The names of the user's things
    (the tree, lists) are not looked at."""
    if os.environ.get("POCHI_ENGLISH") == "0":
        return []
    found = []

    def look(text):
        text = TAG.sub(" ", text or "").replace("&", "").strip()
        if not text or KANA.search(text) or text in state["english_seen"]:
            return
        words = [x for x in WORD.findall(text) if x.lower() not in SAME]
        if len(words) >= 2 or (len(words) == 1 and len(words[0]) >= 5 and len(text) < 40):
            state["english_seen"].add(text)
            found.append(text[:160])

    look(mw().statusBar().currentMessage())
    popup = QtWidgets.QApplication.activePopupWidget()
    if isinstance(popup, QtWidgets.QMenu):
        for action in popup.actions():
            look(action.text())
            look(action.toolTip())
    roots = [mw()] + [w for w in QtWidgets.QApplication.topLevelWidgets() if w.isVisible() and w is not mw()]
    for root in roots:
        for w in root.findChildren(QtWidgets.QWidget):
            if not w.isVisible():
                continue
            if w.toolTip() and not isinstance(w, QtWidgets.QAbstractItemView):
                look(w.toolTip())
            if isinstance(w, (QtWidgets.QLabel, QtWidgets.QAbstractButton)):
                look(w.text())
            elif isinstance(w, QtWidgets.QGroupBox):
                look(w.title())
            elif isinstance(w, QtWidgets.QLineEdit):
                look(w.placeholderText())
            elif isinstance(w, QtWidgets.QComboBox):
                if w.findText("English") >= 0 and w.findText("日本語") >= 0:
                    continue  # the languages, each by its own name
                for k in range(min(w.count(), 60)):
                    if len(WORD.findall(w.itemText(k))) >= 3:
                        look(w.itemText(k))
            elif isinstance(w, QtWidgets.QTabBar) and not isinstance(w.parent(), QtWidgets.QMdiArea):
                for k in range(w.count()):
                    look(w.tabText(k))
            elif isinstance(w, QtWidgets.QTreeWidget) and not w.isHeaderHidden():
                for k in range(w.columnCount()):
                    look(w.headerItem().text(k))
    return found


def survey():
    """Every entry of the menus and of the tool bars, shown or not: its name and what it says
    when the mouse rests on it. One record, with those that are in English only."""
    seen, untold, count = set(), [], 0

    def look(text, where):
        text = TAG.sub(" ", text or "").replace("&", "").strip()
        if not text or KANA.search(text) or text in seen:
            return
        seen.add(text)
        words = [x for x in WORD.findall(text) if x.lower() not in SAME]
        if len(words) >= 2 or (len(words) == 1 and len(words[0]) >= 5 and len(text) < 40):
            untold.append("%s | %s" % (where, text[:200]))

    def walk(actions, where):
        nonlocal count
        for action in actions:
            if action.isSeparator():
                continue
            count += 1
            name = action.objectName() or where
            if "/" in action.text() or "\\" in action.text():
                continue  # a file opened lately, by its path
            look(action.text(), name)
            look(action.toolTip(), name)
            look(action.statusTip(), name)
            if action.menu() is not None:
                walk(action.menu().actions(), name)

    walk(mw().menuBar().actions(), "menu")
    for bar in mw().findChildren(QtWidgets.QToolBar):
        walk(bar.actions(), bar.objectName())
    state["n"] += 1
    rec = {"n": state["n"], "what": "survey of the menus and tool bars", "entries": count, "english": untold}
    if untold:
        rec["finding"] = True
        state["findings"] += 1
    LOG.write(json.dumps(rec, ensure_ascii=False) + "\n")
    LOG.flush()
    return rec


def cut_off():
    """What is cut off at the right: something of the panel of a tool that reaches past the
    card, a panel that scrolls sideways, a button or a line of words wider than its place"""
    found = []

    def say(text):
        if text not in state["cut_seen"]:
            state["cut_seen"].add(text)
            found.append(text)

    dock = mw().findChild(QtWidgets.QDockWidget, "Tasks")
    kinds = (QtWidgets.QLabel, QtWidgets.QAbstractButton, QtWidgets.QComboBox, QtWidgets.QAbstractSpinBox,
             QtWidgets.QLineEdit, QtWidgets.QAbstractItemView)
    if dock is not None and dock.isVisible():
        right = dock.mapToGlobal(QtCore.QPoint(dock.width(), 0)).x()
        for w in dock.findChildren(QtWidgets.QWidget):
            if isinstance(w, kinds) and w.isVisible() and w.width() > 0:
                over = w.mapToGlobal(QtCore.QPoint(w.width(), 0)).x() - right
                if over > 2:
                    name = w.text() if hasattr(w, "text") and not isinstance(w, QtWidgets.QAbstractSpinBox) else ""
                    say("past the card by %d: %s %s" % (over, type(w).__name__, TAG.sub("", name or "")[:24]))
        for area in dock.findChildren(QtWidgets.QScrollArea):
            bar = area.horizontalScrollBar()
            if area.isVisible() and bar.maximum() > 0:
                say("the panel scrolls sideways by %d" % bar.maximum())
    for w in mw().findChildren(QtWidgets.QWidget):
        if not w.isVisible() or w.width() < 4:
            continue
        if isinstance(w, QtWidgets.QLabel) and not w.wordWrap() and w.text() and "<" not in w.text() and w.pixmap() is None:
            need = w.fontMetrics().horizontalAdvance(w.text().split("\n")[0])
            if need > w.width() + 2:
                say("words wider than their place by %d: %s" % (need - w.width(), w.text()[:30]))
        elif isinstance(w, (QtWidgets.QPushButton, QtWidgets.QCheckBox, QtWidgets.QRadioButton)) and w.text():
            need = w.fontMetrics().horizontalAdvance(w.text().replace("&", ""))
            if need > w.width():
                say("a button narrower than its words by %d: %s" % (need - w.width(), w.text()[:30]))
    return found


def panel():
    """The dock the panel of the tool in hand is in"""
    return mw().findChild(QtWidgets.QDockWidget, "Tasks")


def panel_words():
    """What the open panel shows, for writing a scenario: (kind, name, words) of what is in sight"""
    out = []
    dock = panel()
    for w in (dock.findChildren(QtWidgets.QWidget) if dock else []):
        if not w.isVisible():
            continue
        kind = type(w).__name__
        words = ""
        if isinstance(w, (QtWidgets.QAbstractButton, QtWidgets.QLabel, QtWidgets.QGroupBox)):
            words = (w.text() if hasattr(w, "text") else w.title()) or ""
        elif isinstance(w, QtWidgets.QComboBox):
            words = w.currentText() + " ▾ " + " / ".join(w.itemText(i) for i in range(min(w.count(), 12)))
        elif isinstance(w, QtWidgets.QAbstractSpinBox):
            words = w.text()
        elif isinstance(w, QtWidgets.QLineEdit):
            words = w.text() or ("(" + w.placeholderText() + ")")
        elif isinstance(w, (QtWidgets.QListWidget, QtWidgets.QTreeWidget)):
            words = "%d rows" % (w.count() if isinstance(w, QtWidgets.QListWidget) else w.topLevelItemCount())
        else:
            continue
        out.append([kind, w.objectName(), words.replace("\n", " ")[:90]])
    return out


def set_number(name_or_index, text):
    """A number field of the open panel typed over as a hand would: clicked, all selected, typed, Tab"""
    boxes = [w for w in panel().findChildren(QtWidgets.QAbstractSpinBox) if w.isVisible() and w.isEnabled()]
    box = boxes[name_or_index] if isinstance(name_or_index, int) else next(w for w in boxes if w.objectName() == name_or_index)
    QtTest.QTest.mouseClick(box, Qt.LeftButton)
    QtTest.QTest.keyClick(box, Qt.Key_A, Qt.ControlModifier)
    QtTest.QTest.keyClicks(box, text)
    QtTest.QTest.keyClick(box, Qt.Key_Tab)


def choose(name_or_index, words):
    """A row of a combo box of the open panel chosen by its words, with the keys: the list
    opened by a click, Home, down to the row, Enter"""
    boxes = [w for w in panel().findChildren(QtWidgets.QComboBox) if w.isVisible() and w.isEnabled()]
    box = boxes[name_or_index] if isinstance(name_or_index, int) else next(w for w in boxes if w.objectName() == name_or_index)
    i = next(i for i in range(box.count()) if words in box.itemText(i))
    QtTest.QTest.mouseClick(box, Qt.LeftButton)
    pump(0.4)
    view = box.view()
    QtTest.QTest.keyClick(view, Qt.Key_Home)
    for _ in range(i):
        QtTest.QTest.keyClick(view, Qt.Key_Down)
    QtTest.QTest.keyClick(view, Qt.Key_Return)
    pump(0.2)
    if box.currentIndex() != i:
        raise RuntimeError("the box says %s, not %s" % (box.currentText(), words))


def close_check():
    """The list of the check closed by its own button"""
    dock = mw().findChild(QtWidgets.QDockWidget, "UnifiedDesignCheck")
    if dock is not None and dock.isVisible():
        press_text("閉じる", within=dock)


def facts():
    doc = App.ActiveDocument
    f = {"objects": len(doc.Objects) if doc else 0}
    try:
        f["panel"] = bool(Gui.Control.activeDialog())
        f["edit"] = Gui.ActiveDocument.getInEdit().Object.Name if Gui.ActiveDocument and Gui.ActiveDocument.getInEdit() else None
    except Exception:
        pass
    if doc:
        f["broken"] = [o.Name for o in doc.Objects if "Invalid" in o.State or "Error" in o.State][:6]
        f["undo"] = doc.UndoCount
    fw = QtWidgets.QApplication.focusWidget()
    f["focus"] = type(fw).__name__ if fw is not None else None
    f["active"] = QtWidgets.QApplication.activeWindow() is not None
    return f


def type_and_enter(text):
    """An answer to a dialog that asks for a value"""
    def answer(dialog):
        w = QtWidgets.QApplication.focusWidget() or dialog
        QtTest.QTest.keyClick(w, Qt.Key_A, Qt.ControlModifier)
        QtTest.QTest.keyClicks(w, text)
        QtTest.QTest.keyClick(w, Qt.Key_Return)
    return answer


def step(what, action, settle=0.6, expect=None, answers=()):
    """One press. action() does it; expect(facts) says None when what should have happened did.
    answers: what is done with the dialogs the press brings up (the others are findings)"""
    state["n"] += 1
    state["answers"] = list(answers)
    state["answered"] = []
    rec = {"n": state["n"], "what": what}
    # a dialog the press brings up would keep the press from returning: it is seen from a timer
    seen = []
    timer = QtCore.QTimer()
    timer.setInterval(400)
    timer.timeout.connect(lambda: seen.extend(dialogs()))
    timer.start()
    # while the press goes on: the longest time the window did not answer, and whether the card
    # that says what is being done (with the bar) was seen
    held = {"last": time.perf_counter(), "max": 0.0, "card": False}

    def beat():
        now = time.perf_counter()
        held["max"] = max(held["max"], now - held["last"])
        held["last"] = now
        if not held["card"]:
            from PySide import QtWidgets as _W
            import FreeCADGui as _G
            for c in _G.getMainWindow().findChildren(_W.QFrame, "BackgroundWorkCard"):
                if c.isVisible():
                    held["card"] = True

    heart = QtCore.QTimer()
    heart.setProperty("runsWhileHeld", True)
    heart.setInterval(10)
    heart.timeout.connect(beat)
    heart.start()
    smp = None
    if os.environ.get("SMP_AT") and os.environ["SMP_AT"] in what:
        import ctypes
        smp = ctypes.CDLL("/tmp/np/smp/libsmp4.so")
        smp.smp_start(2000)
    t = time.perf_counter()
    try:
        action()
    except Exception:
        rec["driver_error"] = traceback.format_exc()[-600:]
    rec["press"] = round(time.perf_counter() - t, 3)
    if smp:
        smp.smp_stop(("/tmp/pochi/smp_%d.txt" % state["n"]).encode())
    beat()
    heart.stop()
    rec["held"] = round(held["max"], 3)
    rec["card"] = held["card"]
    rec["stop"] = round(pump(settle), 3)
    timer.stop()
    seen.extend(dialogs())
    text = report_text()
    new = text[state["report_len"]:] if len(text) >= state["report_len"] else text
    state["report_len"] = len(text)
    said = [line for line in new.splitlines() if line.strip()]
    bad = [line[:300] for line in said if any(k in line for k in (
        "Error", "error", "Traceback", "Exception", "エラー", "失敗", "できません", "例外"))]
    rec.update(facts())
    if seen:
        rec["dialogs"] = seen
    if state["answered"]:
        rec["answered"] = state["answered"]
    if state["answers"]:
        rec["missed"] = "a dialog that was to come up did not"
        state["answers"] = []
    if bad:
        rec["report"] = bad[:8]
    untold = english()
    if untold:
        rec["english"] = untold[:10]
    cut = cut_off()
    if cut:
        rec["cut"] = cut[:10]
    if expect is not None:
        try:
            miss = expect(rec)
        except Exception as e:
            miss = "expect raised %r" % (e,)
        if miss:
            rec["missed"] = miss
    finding = bool(seen or bad or untold or cut or rec.get("missed") or rec.get("driver_error")
                   or rec["press"] > SLOW or rec["stop"] > SLOW or rec.get("broken"))
    if finding:
        state["findings"] += 1
        rec["finding"] = True
    if SHOTS == "all" or (SHOTS == "findings" and finding):
        rec["shot"] = shot("f" if finding else "s")
    LOG.write(json.dumps(rec, ensure_ascii=False) + "\n")
    LOG.flush()
    return rec


# ----------------------------------------------------------------------------- what a hand does
def button_of(command):
    """The button of a command that is in sight (the tool strip, the band, a panel)"""
    try:
        actions = Gui.Command.get(command).getAction()
    except Exception:
        actions = []
    for action in actions:
        objs = action.associatedObjects() if hasattr(action, "associatedObjects") else action.associatedWidgets()
        for w in objs:
            if isinstance(w, QtWidgets.QToolBar):
                w = w.widgetForAction(action)
            if isinstance(w, QtWidgets.QAbstractButton) and w.isVisible():
                return w
    for b in mw().findChildren(QtWidgets.QToolButton):
        if b.isVisible() and b.defaultAction() is not None and b.defaultAction().objectName() == command:
            return b
    return None


def press(command):
    b = button_of(command)
    if b is None:
        raise RuntimeError("no button in sight for %s" % command)
    if not b.isEnabled():
        raise RuntimeError("the button of %s is greyed" % command)
    QtTest.QTest.mouseClick(b, Qt.LeftButton)


def press_text(*texts, within=None):
    """A button that says one of the texts (of a panel, the band, a dialog)"""
    root = within or mw()
    for t in texts:  # the first of the texts that a button says
        for b in root.findChildren(QtWidgets.QAbstractButton):
            if b.isVisible() and b.isEnabled() and t in b.text().replace("&", ""):
                QtTest.QTest.mouseClick(b, Qt.LeftButton)
                return b.text()
    raise RuntimeError("no button says %s" % (texts,))


def viewport():
    return Gui.ActiveDocument.ActiveView.graphicsView().viewport()


def at(point):
    """Where a point of the model is on the view"""
    view = Gui.ActiveDocument.ActiveView
    x, y = view.getPointOnViewport(App.Vector(*point))
    vp = viewport()
    return QtCore.QPoint(int(x), int(vp.height() - y))


def click(point, button=Qt.LeftButton, modifier=Qt.NoModifier):
    p = at(point) if not isinstance(point, QtCore.QPoint) else point
    vp = viewport()
    if not vp.rect().contains(p):
        raise RuntimeError("the point %s is not in the view (%d, %d)" % (point, p.x(), p.y()))
    QtTest.QTest.mouseMove(vp, p)
    pump(0.15)
    QtTest.QTest.mouseClick(vp, button, modifier, p)


def hover(point):
    QtTest.QTest.mouseMove(viewport(), at(point))


def drag(a, b, steps=8):
    vp = viewport()
    pa, pb = at(a), at(b)
    QtTest.QTest.mouseMove(vp, pa)
    QtTest.QTest.mousePress(vp, Qt.LeftButton, Qt.NoModifier, pa)
    for k in range(1, steps + 1):
        p = QtCore.QPoint(pa.x() + (pb.x() - pa.x()) * k // steps, pa.y() + (pb.y() - pa.y()) * k // steps)
        QtTest.QTest.mouseMove(vp, p)
        pump(0.03)
    QtTest.QTest.mouseRelease(vp, Qt.LeftButton, Qt.NoModifier, pb)


def keys(text):
    """Typed where the keys go"""
    w = QtWidgets.QApplication.focusWidget() or mw()
    QtTest.QTest.keyClicks(w, text)


def key(k, modifier=Qt.NoModifier):
    w = QtWidgets.QApplication.focusWidget() or mw()
    QtTest.QTest.keyClick(w, k, modifier)


def tree_click(label, modifier=Qt.NoModifier):
    for tree in mw().findChildren(QtWidgets.QTreeWidget):
        if not tree.isVisible():
            continue
        for item in tree.findItems(label, Qt.MatchExactly | Qt.MatchRecursive, 0):
            rect = tree.visualItemRect(item)
            tree.scrollToItem(item)
            QtTest.QTest.mouseClick(tree.viewport(), Qt.LeftButton, modifier, tree.visualItemRect(item).center())
            return
    raise RuntimeError("the tree has no %s" % label)


def menu(*path):
    """"☰" and then the entries, each pressed where it is"""
    b = mw().findChild(QtWidgets.QToolButton, "UnifiedMenuButton")
    if b is not None and b.isVisible():
        QtTest.QTest.mouseClick(b, Qt.LeftButton)
    else:
        bar = mw().menuBar()
        QtTest.QTest.mouseClick(bar, Qt.LeftButton, Qt.NoModifier, bar.actionGeometry(bar.actions()[0]).center())
    pump(0.4)
    for text in path:
        popup = QtWidgets.QApplication.activePopupWidget()
        if not isinstance(popup, QtWidgets.QMenu):
            raise RuntimeError("no menu is open for %s" % text)
        for action in popup.actions():
            if text in action.text().replace("&", ""):
                if not action.isEnabled():
                    key(Qt.Key_Escape)
                    raise RuntimeError("the menu entry %s is greyed" % text)
                QtTest.QTest.mouseMove(popup, popup.actionGeometry(action).center())
                pump(0.1)
                QtTest.QTest.mouseClick(popup, Qt.LeftButton, Qt.NoModifier, popup.actionGeometry(action).center())
                pump(0.4)
                break
        else:
            said = [x.text() for x in popup.actions()]
            popup.close()
            raise RuntimeError("the menu has no %s: %s" % (text, said))


def run(scenarios):
    names = [n for n in os.environ.get("POCHI_SCENARIO", "").split(",") if n] or list(scenarios)
    try:
        # translations made from the sources (a tree whose Python is newer than its build)
        for qm in sorted(glob.glob(os.path.join(os.environ.get("POCHI_QM", ""), "*.qm"))) if os.environ.get("POCHI_QM") else ():
            t = QtCore.QTranslator(QtWidgets.QApplication.instance())
            if t.load(qm):
                QtWidgets.QApplication.installTranslator(t)
        mw().resize(int(os.environ.get("POCHI_W", "1500")), int(os.environ.get("POCHI_H", "950")))
        pump(1.0)
        for name in names:
            LOG.write(json.dumps({"scenario": name}, ensure_ascii=False) + "\n")
            try:
                scenarios[name]()
            except Exception:
                state["n"] += 1
                LOG.write(json.dumps({"n": state["n"], "scenario_error": traceback.format_exc()[-900:],
                                      "shot": shot("x")}, ensure_ascii=False) + "\n")
        LOG.write(json.dumps({"done": True, "steps": state["n"], "findings": state["findings"]}) + "\n")
    finally:
        LOG.flush()
        os._exit(0)
