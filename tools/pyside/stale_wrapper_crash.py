# PySide 6.11.2: a QObject made in Python and deleted by C++ crashes in Shiboken::Object::destroy()
# when another wrapper is still registered for the address the QObject was allocated at.
import sys
from PySide6 import QtCore
import shiboken6

app = QtCore.QCoreApplication(sys.argv)
stale = "--no-stale" not in sys.argv
keep = []
for n in range(200):
    first = QtCore.QTimer()
    address = shiboken6.getCppPointer(first)[0]
    shiboken6.delete(first)          # the C++ object is gone, its address is free again
    del first
    if stale:
        # a wrapper that still points there: what is left of any C++ object that was
        # deleted without its wrapper being told (a QLayoutItem, a QListWidgetItem, ...)
        keep.append(shiboken6.wrapInstance(address, QtCore.QEvent))
    # makes a QTimer in Python, gives it to C++, and has it delete itself after it fired;
    # malloc hands out the address that was just freed
    QtCore.QTimer.singleShot(2, lambda: None)
    loop = QtCore.QEventLoop()
    QtCore.QTimer.singleShot(0, loop.quit)
    end = QtCore.QDeadlineTimer(30)
    while not end.hasExpired():
        app.processEvents(QtCore.QEventLoop.AllEvents, 5)
print("no crash in 200 rounds")
