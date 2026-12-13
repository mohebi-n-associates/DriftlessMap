import tests.settings_isolation  # noqa: F401  (before the app reads settings)
import os
import subprocess
import sys
import tempfile
import time
import unittest
from functools import wraps
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
CHILD = os.environ.get("DRIFTLESSMAP_COHORT_TEST_CHILD") == "1"

import numpy as np

from tests.test_cohort import BREGMA, SHAPE, VOXEL, merged_probe, session_folder


def isolated(test):
    """Each case in its own Qt process (OpenGL teardown is fragile)."""

    @wraps(test)
    def wrapper(self):
        if CHILD:
            return test(self)
        environment = dict(os.environ, DRIFTLESSMAP_COHORT_TEST_CHILD="1")
        result = subprocess.run(
            [sys.executable, "-m", "unittest",
             "tests.test_cohort_window.{}".format(test.__qualname__)],
            check=False, capture_output=True, text=True, env=environment)
        self.assertEqual(result.returncode, 0, "{}\n{}".format(result.stdout, result.stderr))
    return wrapper


def wait_for(condition, timeout=30.0):
    from PyQt6.QtWidgets import QApplication
    end = time.monotonic() + timeout
    while not condition():
        QApplication.processEvents()
        if time.monotonic() > end:
            raise AssertionError("timed out")
        time.sleep(0.01)


class CohortWindowTests(unittest.TestCase):
    def make(self, root):
        from PyQt6.QtWidgets import QApplication
        from driftlessmap.v2.cohort_window import CohortWindow
        self.app = QApplication.instance() or QApplication([])
        session_folder(root, "IM-1", "2025-01-01", {"probeA": merged_probe(0.3, 1.8)})
        session_folder(root, "IM-2", "2025-01-02",
                       {"probeA": merged_probe(0.4, 1.9), "probeB": merged_probe(0.6, 2.0)})
        listing = root / "list.txt"
        listing.write_text("\n".join([
            str(root / "IM-1" / "ePhys Sessions" / "2025-01-01"),
            str(root / "IM-2" / "ePhys Sessions" / "2025-01-02"),
            str(root / "missing")]), encoding="utf-8")
        window = CohortWindow(None, "dark")
        window.show()
        with mock.patch.object(window, "check_atlas"):
            window.load_list(str(listing))
            wait_for(lambda: window.thread is None)
        return window

    @isolated
    def test_review_choose_and_report(self):
        from PyQt6.QtCore import Qt
        from driftlessmap import cohort as C
        from driftlessmap.v2 import cohort_window as W
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            window = self.make(root)
            self.assertEqual(window.table.rowCount(), 3)
            statuses = [window.session_at(r).status for r in range(3)]
            self.assertEqual(statuses, [C.INCLUDED, C.CHOOSE_PROBE, C.FILE_MISSING])
            self.assertEqual(len(window.cohort.tracks), 1)
            # A problem row cannot be ticked.
            flags = window.table.item(2, W.USE).flags()
            self.assertFalse(flags & Qt.ItemFlag.ItemIsUserCheckable)
            # Choosing the probe of the second session includes it.
            combo = window.table.cellWidget(1, W.PROBE)
            combo.setCurrentText("probeB")
            self.assertEqual(window.session_at(1).probe, "probeB")
            self.assertEqual(len(window.cohort.tracks), 2)
            # Unticking leaves it out; editing the animal renames it.
            window.table.item(0, W.USE).setCheckState(Qt.CheckState.Unchecked)
            self.assertEqual(len(window.cohort.tracks), 1)
            window.table.item(1, W.ANIMAL).setText("IM-22")
            self.assertEqual(window.session_at(1).animal, "IM-22")
            previous = window.cohort
            window.reload()
            window.stop_loading()
            wait_for(lambda: window.thread is None)
            self.assertIs(window.cohort, previous)
            self.assertEqual(window.session_at(1).animal, "IM-22")
            with mock.patch.object(window, "check_atlas"):
                window.reload()
                wait_for(lambda: window.thread is None)
            self.assertFalse(window.session_at(0).include)
            self.assertEqual(window.session_at(1).probe, "probeB")
            self.assertEqual(window.session_at(1).animal, "IM-22")
            # The filter hides other rows.
            window.filter.setText("im-22")
            self.assertEqual([window.table.isRowHidden(r) for r in range(3)],
                             [True, False, True])
            window.filter.setText("")
            # The (vertical) ticked track crosses the horizontal page at its ML, AP.
            horizontal = window.slices["horizontal"]
            horizontal.slider.setValue(int(round(-2.0 / horizontal.step_mm())))
            dots = [i for i in horizontal.items
                    if i.__class__.__name__ == "ScatterPlotItem"]
            self.assertEqual(len(dots), 1)
            x, y = dots[0].getData()
            self.assertAlmostEqual(float(x[0]), 0.6, places=6)
            self.assertAlmostEqual(float(y[0]), 2.0, places=6)
            out = root / "report"
            out.mkdir()
            with mock.patch.object(W.file_dialogs, "get_existing_directory",
                                   return_value=str(out)), \
                    mock.patch.object(W.QDesktopServices, "openUrl") as opened:
                window.generate_report()
            out, = out.iterdir()
            self.assertTrue((out / "cohort_report.pdf").is_file())
            opened.assert_called_once()
            with open(out / "session_key.csv", newline="") as stream:
                self.assertIn("IM-22", stream.read())
            # Saved and reopened, the choices, labels and ticks come back.
            saved = root / "c.dmapcohort"
            with mock.patch.object(W.file_dialogs, "get_save_file_name",
                                   return_value=(str(saved), "")), mock.patch.object(
                    W.C, "save_driftlessmap_file", return_value=(False, "disk full")):
                window.save_cohort_file()
            self.assertIn("disk full", window.report_status.text())
            self.assertIsNone(getattr(window, "cohort_path", None))
            self.assertFalse(saved.exists())
            with mock.patch.object(W.file_dialogs, "get_save_file_name",
                                   return_value=(str(root / "c"), "")):
                window.save_cohort_file()
            self.assertTrue(saved.is_file())
            other = W.CohortWindow(None, "light")
            with mock.patch.object(other, "check_atlas"):
                other.open_cohort_file(str(saved))
                wait_for(lambda: other.thread is None)
            sessions = [other.session_at(r) for r in range(3)]
            self.assertEqual([(s.animal, s.probe, s.include) for s in sessions[:2]],
                             [("IM-1", "probeA", False), ("IM-22", "probeB", True)])
            self.assertEqual((sessions[2].probe, sessions[2].include), (None, False))
            other.close()
            window.close()

    @isolated
    def test_atlas_drawn_and_checked(self):
        from driftlessmap import cohort_report as R
        with tempfile.TemporaryDirectory() as tmp:
            window = self.make(Path(tmp))
            labels = np.zeros(SHAPE, dtype=np.int32)
            labels[40:420, 40:500, 40:300] = 56
            atlas = R.ReportAtlas(labels, VOXEL, "synthetic")
            with mock.patch.object(R.ReportAtlas, "load", return_value=atlas), \
                    mock.patch.object(R, "verify_atlas",
                                      return_value=lambda reference: True):
                window.use_atlas(tmp)
            self.assertIs(window.atlas, atlas)
            np.testing.assert_allclose(window.bregma_vox, BREGMA)
            image = window.slices["coronal"].image.image
            self.assertEqual(image.shape[:2], (SHAPE[0], SHAPE[2]))
            # Both a failed read and a mismatch preserve the displayed cohort.
            previous = window.cohort
            with mock.patch.object(R.ReportAtlas, "load", side_effect=ValueError("broken")), \
                    mock.patch.object(R, "verify_atlas", return_value=lambda reference: True):
                window.use_atlas(tmp)
            self.assertIs(window.cohort, previous)
            self.assertIs(window.atlas, atlas)
            self.assertIn("broken", window.atlas_status.text())
            with mock.patch.object(R, "verify_atlas", return_value=lambda reference: False):
                window.use_atlas(tmp)
            self.assertIs(window.cohort, previous)
            self.assertTrue(window.cohort.tracks)
            from PyQt6.QtWidgets import QMessageBox
            with mock.patch.object(QMessageBox, "question", side_effect=[
                    QMessageBox.StandardButton.Cancel, QMessageBox.StandardButton.Discard]):
                self.assertFalse(window.close())
                self.assertTrue(window.close())

    @isolated
    def test_shell_opens_cohort_window(self):
        from PyQt6.QtWidgets import QApplication
        from driftlessmap.v2 import cohort_window as W
        from driftlessmap.v2.shell import V2Window
        self.app = QApplication.instance() or QApplication([])
        shell = V2Window()
        self.assertEqual([c.id for c in shell.registry.search("combined report")][:2],
                         ["cohort.new", "cohort.projects"])
        with mock.patch.object(W.file_dialogs, "get_open_file_name", return_value=("", "")):
            self.assertIsNone(shell.registry.run("cohort.new"))
        window = shell.cohort_windows[-1]
        self.assertIn(window, shell.cohort_windows)
        window.close()
        self.assertNotIn(window, shell.cohort_windows)
        shell.close()


class OpenFlagTests(unittest.TestCase):
    def test_open_flag(self):
        from driftlessmap.v2 import opened_path
        self.assertEqual(opened_path(["x", "--open", "/a/b.dmap"]), "/a/b.dmap")
        self.assertIsNone(opened_path(["x", "--open"]))
        self.assertIsNone(opened_path(["x"]))


if __name__ == "__main__":
    unittest.main()
