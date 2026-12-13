"""Wait feedback shared by both interfaces."""

from contextlib import contextmanager

from PyQt6.QtCore import QThread, Qt
from PyQt6.QtWidgets import QApplication


def push_wait_cursor():
    """Return whether the caller owns a cursor override to restore."""
    app = QApplication.instance()
    if app is None or QThread.currentThread() != app.thread():
        return False
    # Qt 6.11 Cocoa can crash in QImage::toCGImage creating the wait cursor.
    if app.platformName() == "cocoa":
        return False
    QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
    return True


@contextmanager
def busy_cursor():
    pushed = push_wait_cursor()
    try:
        yield
    finally:
        if pushed:
            QApplication.restoreOverrideCursor()
