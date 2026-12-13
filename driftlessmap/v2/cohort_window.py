"""The Cohort window: many projects' probes side by side, and their report.

A cohort is read-only: projects are read (only the fields a cohort needs) and
never changed, so the window has no Undo, no unsaved-project state and no
engine. The scientific work is in ``cohort`` and ``cohort_report``
(GUI-free); this window lists the sessions for review, draws them on the
atlas and writes the report.
"""

import os
import threading
from pathlib import Path

import numpy as np
import pyqtgraph as pg
from PyQt6.QtCore import QObject, QRectF, Qt, QThread, QUrl, pyqtSignal
from PyQt6.QtGui import QColor, QDesktopServices
from PyQt6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QGridLayout, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QMainWindow, QMessageBox, QProgressBar, QSlider, QSplitter,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from .. import cohort as C
from .. import cohort_report as R
from .. import file_dialogs
from ..background import run_in_background
from ..provenance import ATLAS_IDENTITY_FILES, path_stat_signature
from ..interfaces import start_interface
from ..user_settings import load_last_atlas_path

FIGURE_WIDTHS = (("Figure files: report pages", None),
                 ("Figure files: 85 mm (one column)", 85),
                 ("Figure files: 180 mm (two columns)", 180))
from .theme import TOKENS, stylesheet
from .widgets import Card, button, hint_label, set_status, status_label

COLUMNS = ("Use", "No.", "Animal", "Session", "Probe", "Status", "Length (mm)", "Project")
USE, NUMBER, ANIMAL, SESSION, PROBE, STATUS, LENGTH, PROJECT = range(len(COLUMNS))
PLANE_ORDER = ("sagittal", "coronal", "horizontal")


class _Loader(QObject):
    """Reads sessions on a worker thread, one signal per session."""
    session_ready = pyqtSignal(int, object)
    finished = pyqtSignal()

    def __init__(self, lines, cache, folders=None):
        super().__init__()
        self.lines, self.cache, self.folders = lines, cache, folders
        self.stop = threading.Event()

    def run(self):
        for index, session in C.resolve_all(self.lines, cache=self.cache, stop=self.stop,
                                            folders=self.folders):
            self.session_ready.emit(index, session)
        if self.folders is not None:
            self.folders.save()
        self.finished.emit()


class SlicePlot(QWidget):
    """One plane: the atlas page, tracks projected faintly and where each
    track crosses the page."""

    def __init__(self, window, plane):
        super().__init__()
        self.window, self.plane = window, plane
        fixed, across, up, (xlabel, ylabel) = R.PLANES[plane]
        self.fixed, self.across, self.up = fixed, across, up
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        self.title = QLabel(plane.capitalize())
        self.title.setObjectName("CardTitle")
        layout.addWidget(self.title)
        self.plot = pg.PlotWidget()
        self.plot.setAspectLocked(True)
        self.plot.setLabel("bottom", xlabel)
        self.plot.setLabel("left", ylabel)
        if plane == "sagittal":
            self.plot.getViewBox().invertX(True)   # anterior to the left
        layout.addWidget(self.plot, 1)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.valueChanged.connect(self._moved)
        layout.addWidget(self.slider)
        self.image = pg.ImageItem(axisOrder="col-major")
        self.image.setZValue(-10)
        self.plot.addItem(self.image)
        self.items = []
        self.position_mm = 0.0

    # The slider counts atlas pages, or 10 um steps without an atlas.
    def step_mm(self):
        atlas = self.window.atlas
        return atlas.voxel_size_um / 1000.0 if atlas is not None else 0.01

    def configure(self, centre_mm, low_mm, high_mm):
        self.slider.blockSignals(True)
        step = self.step_mm()
        self.slider.setRange(int(np.floor(low_mm / step)), int(np.ceil(high_mm / step)))
        self.slider.setValue(int(round(centre_mm / step)))
        self.slider.blockSignals(False)
        self.position_mm = self.slider.value() * step
        self.redraw(background=True)

    def _moved(self, value):
        self.position_mm = value * self.step_mm()
        self.redraw(background=True)

    def redraw(self, background=False):
        window = self.window
        self.title.setText("{}   {} = {:.2f} mm".format(
            self.plane.capitalize(), R.AXIS_NAMES[self.fixed], self.position_mm))
        if background:
            self._draw_background()
        for item in self.items:
            self.plot.removeItem(item)
        self.items = []
        projections = window.show_projections.isChecked()
        selected = window.selected_session()
        width = 2.0
        for session, track in window.cohort.tracks:
            colour = QColor(window.style.colour(session))
            points = track.bregma_um / 1000.0
            emphasis = selected is None or session is selected
            if projections:
                faint = QColor(colour)
                faint.setAlphaF(0.75 if (selected is session) else 0.3)
                line = pg.PlotDataItem(points[:, self.across], points[:, self.up],
                                       pen=pg.mkPen(faint, width=width if emphasis else 1.0))
                self.plot.addItem(line)
                self.items.append(line)
            hits = R.crossings(points, self.fixed, self.position_mm)
            if len(hits):
                dots = pg.ScatterPlotItem(hits[:, self.across], hits[:, self.up], size=9,
                                          brush=pg.mkBrush(colour),
                                          pen=pg.mkPen("w", width=1.0))
                dots.setToolTip("{} {}".format(session.label, session.probe))
                self.plot.addItem(dots)
                self.items.append(dots)

    def _draw_background(self):
        window = self.window
        atlas = window.atlas
        if atlas is None or window.bregma_vox is None:
            self.image.clear()
            return
        index = R.slice_index(atlas, self.plane, self.position_mm, window.bregma_vox)
        ids = R.slice_labels(atlas, self.plane, index)
        rgb = (R.label_rgb(np.ascontiguousarray(ids), window.regions) * 255).astype(np.uint8)
        self.image.setImage(rgb, levels=(0, 255))
        left, right, bottom, top = R.slice_extent(atlas, self.plane, window.bregma_vox)
        self.image.setRect(QRectF(left, bottom, right - left, top - bottom))


class CohortWindow(QMainWindow):
    """Sessions of many projects, reviewed in a table, drawn on the atlas."""

    def __init__(self, shell=None, theme="dark"):
        super().__init__()
        self.shell, self.theme = shell, theme
        self.setWindowTitle("Cohort")
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.cohort = C.Cohort()
        self.cache = {}                 # project path -> ProjectSummary
        self.atlas = None
        self.atlas_folder = None
        self.bregma_vox = None
        self.regions = C.Regions({})
        self.style = R.Style()
        self.loader = self.thread = None
        self.view3d = None
        self._filling = False
        self._build()
        self._saved_state = self._state()
        self.setStyleSheet(stylesheet(theme))
        self.resize(1500, 900)

    # ------------------------------------------------------------ layout
    def _build(self):
        central = QWidget()
        outer = QVBoxLayout(central)
        outer.setContentsMargins(10, 10, 10, 10)
        outer.setSpacing(8)
        bar = QHBoxLayout()
        for text, handler, tip in (
                ("Add list…", self.add_list,
                 "A text file with one project file or session folder per line"),
                ("Add projects…", self.add_projects, "Project files to add as sessions"),
                ("Remove", self.remove_selected, "Remove the selected sessions"),
                ("Reload", self.reload, "Read the projects again"),
                ("Open cohort…", self.open_cohort_file, "Open a saved cohort (.dmapcohort)"),
                ("Save cohort…", self.save_cohort_file,
                 "Save the sessions, chosen probes, labels and ticks (.dmapcohort)")):
            bar.addWidget(button(text, handler, tooltip=tip))
        bar.addSpacing(12)
        self.filter = QLineEdit()
        self.filter.setPlaceholderText("Filter (animal, session, probe, status)")
        self.filter.textChanged.connect(self.apply_filter)
        bar.addWidget(self.filter, 1)
        self.progress = QProgressBar()
        self.progress.setMaximumWidth(200)
        self.progress.setVisible(False)
        bar.addWidget(self.progress)
        self.stop_button = button("Stop", self.stop_loading)
        self.stop_button.setVisible(False)
        bar.addWidget(self.stop_button)
        outer.addLayout(bar)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.itemChanged.connect(self._item_changed)
        self.table.itemSelectionChanged.connect(self.redraw)
        self.table.cellDoubleClicked.connect(self._double_clicked)
        left_layout.addWidget(self.table, 1)
        self.counts = QLabel("No sessions yet. Add a session list.")
        self.counts.setObjectName("Hint")
        left_layout.addWidget(self.counts)
        splitter.addWidget(left)

        views = QWidget()
        grid = QGridLayout(views)
        grid.setContentsMargins(0, 0, 0, 0)
        self.slices = {plane: SlicePlot(self, plane) for plane in PLANE_ORDER}
        grid.addWidget(self.slices["sagittal"], 0, 0)
        grid.addWidget(self.slices["coronal"], 0, 1)
        grid.addWidget(self.slices["horizontal"], 1, 0)
        grid.addWidget(self._make_3d(), 1, 1)
        splitter.addWidget(views)

        side = QWidget()
        side.setMaximumWidth(300)
        side_layout = QVBoxLayout(side)
        side_layout.setContentsMargins(0, 0, 0, 0)
        atlas_card = Card("Atlas")
        self.atlas_status = status_label("Not loaded: tracks are drawn without anatomy.")
        atlas_card.add(self.atlas_status)
        atlas_card.add(button("Load atlas folder…", self.choose_atlas,
                              tooltip="The processed atlas the projects were mapped to; "
                                      "it is checked against them"))
        side_layout.addWidget(atlas_card)
        display = Card("Display")
        self.colour_by = QComboBox()
        self.colour_by.addItems(["Colour by animal", "Colour by session"])
        self.colour_by.currentIndexChanged.connect(self._style_changed)
        display.add(self.colour_by)
        self.show_projections = QCheckBox("Show projected tracks")
        self.show_projections.setChecked(True)
        self.show_projections.toggled.connect(self.redraw)
        display.add(self.show_projections)
        display.add(hint_label("Dots mark where each track crosses the page shown; move "
                               "the slider under a view to step through the atlas."))
        side_layout.addWidget(display)
        report = Card("Report")
        self.merge_layers = QCheckBox("Merge cortical layers into their area")
        self.merge_layers.setChecked(True)
        report.add(self.merge_layers)
        self.figure_width = QComboBox()
        for label, width in FIGURE_WIDTHS:
            self.figure_width.addItem(label, width)
        self.figure_width.setToolTip("The figure files (SVG, PDF) beside the report: whole "
                                     "report pages, or figures for a paper without page "
                                     "titles and notes, about this wide")
        report.add(self.figure_width)
        report.add(button("Generate report…", self.generate_report, primary=True,
                          tooltip="A PDF, figures (SVG, PDF) and tables (CSV) of the "
                                  "ticked sessions"))
        self.report_status = status_label("")
        report.add(self.report_status)
        side_layout.addWidget(report)
        side_layout.addStretch(1)
        splitter.addWidget(side)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 5)
        splitter.setStretchFactor(2, 0)
        splitter.setSizes([620, 820, 280])
        outer.addWidget(splitter, 1)
        self.setCentralWidget(central)

    def _make_3d(self):
        holder = QWidget()
        layout = QVBoxLayout(holder)
        layout.setContentsMargins(0, 0, 0, 0)
        title = QLabel("3D")
        title.setObjectName("CardTitle")
        layout.addWidget(title)
        try:
            import pyqtgraph.opengl as gl
            self.view3d = gl.GLViewWidget()
            self.view3d.setBackgroundColor(TOKENS[self.theme]["canvas"])
            self.view3d.setCameraPosition(distance=18, elevation=22, azimuth=-58)
            layout.addWidget(self.view3d, 1)
        except Exception as exc:  # no OpenGL: the slices still work
            self.view3d = None
            layout.addWidget(hint_label("3D is unavailable here ({}).".format(exc)), 1)
        self.items3d = []
        self.brain3d = None
        return holder

    # ----------------------------------------------------------- loading
    def add_list(self):
        path, _filter = file_dialogs.get_open_file_name(
            self, "Open a session list", "", "Session list (*.txt *.csv *.tsv);;All files (*)")
        if path:
            self.load_list(path)

    def load_list(self, path):
        try:
            lines = C.read_session_list(path)
        except (OSError, UnicodeDecodeError) as exc:
            QMessageBox.warning(self, "Cohort", "The list could not be read: {}".format(exc))
            return
        if self.cohort.source is None:
            self.cohort.source = Path(path)
            self.setWindowTitle("Cohort: {}".format(Path(path).stem))
        self.start_loading(lines)

    def _settings(self):
        return {"colour_by": self.style.colour_by,
                "merge_layers": self.merge_layers.isChecked(),
                "projections": self.show_projections.isChecked(),
                "figure_width": self.figure_width.currentData()}

    def _state(self):
        return C.cohort_payload(self.cohort, self._settings(), self.atlas_folder)

    def _can_replace(self):
        if self.thread is not None:
            self.stop_loading()
            set_status(self.report_status, "Stopping. Try again when loading finishes.", "warn")
            return False
        if self._saved_state == self._state():
            return True
        buttons = QMessageBox.StandardButton
        answer = QMessageBox.question(
            self, "Unsaved cohort", "Save changes to this cohort?",
            buttons.Save | buttons.Discard | buttons.Cancel, buttons.Save)
        return answer == buttons.Discard or (answer == buttons.Save and self.save_cohort_file())

    def open_cohort_file(self, path=None):
        if not path:
            path, _filter = file_dialogs.get_open_file_name(
                self, "Open a cohort", "", "DriftlessMap cohort (*{})".format(C.COHORT_SUFFIX))
        if not path:
            return
        if not self._can_replace():
            return
        try:
            lines, saved, settings, atlas_folder = C.read_cohort_file(path)
        except ValueError as exc:
            QMessageBox.warning(self, "Cohort", "The cohort could not be opened: {}".format(exc))
            return
        self.cache.clear()
        self.atlas = self.atlas_folder = self.brain3d = None
        self.cohort = C.Cohort(source=Path(path))
        self.table.setRowCount(0)
        self.cohort_path = Path(path)
        self.setWindowTitle("Cohort: {}".format(Path(path).stem))
        self.colour_by.setCurrentIndex(0 if settings["colour_by"] == "animal" else 1)
        self.merge_layers.setChecked(settings["merge_layers"])
        self.show_projections.setChecked(settings["projections"])
        self.figure_width.setCurrentIndex(max(0, self.figure_width.findData(
            settings["figure_width"])))
        self._saved, self._saved_atlas = saved, atlas_folder
        if lines:
            self.start_loading(lines)
        else:
            self._saved = self._saved_atlas = None
            self._saved_state = self._state()
            self.refresh_table()
            self.reset_views()

    def save_cohort_file(self):
        if self.thread is not None:
            set_status(self.report_status, "Wait until loading finishes before saving.", "warn")
            return
        start = str(getattr(self, "cohort_path", "") or (
            self.cohort.source.with_suffix(C.COHORT_SUFFIX) if self.cohort.source else ""))
        path, _filter = file_dialogs.get_save_file_name(
            self, "Save cohort", start, "DriftlessMap cohort (*{})".format(C.COHORT_SUFFIX))
        if not path:
            return
        if not path.lower().endswith(C.COHORT_SUFFIX):
            path += C.COHORT_SUFFIX
        settings = self._settings()
        try:
            C.save_cohort(path, self.cohort, settings, self.atlas_folder)
        except (OSError, ValueError, TypeError) as exc:
            set_status(self.report_status, "Not saved: {}".format(exc), "bad")
            return
        self.cohort_path = Path(path)
        self.setWindowTitle("Cohort: {}".format(Path(path).stem))
        self._saved_state = self._state()
        set_status(self.report_status, "Cohort saved: {}".format(Path(path).name), "good")

        return True

    _saved, _saved_atlas = None, None
    _before_reload = None

    def add_projects(self):
        paths, _filter = file_dialogs.get_open_file_names(
            self, "Add projects", "", "DriftlessMap project (*.dmap)")
        if paths:
            self.start_loading([C.ListLine(p, Path(p)) for p in paths])

    def start_loading(self, lines):
        if self.thread is not None:
            return
        known = {(str(s.line.path), s.line.probe) for s in self.cohort.sessions}
        lines = [line for line in lines if (str(line.path), line.probe) not in known]
        if not lines:
            return
        self._batch = getattr(self, "_batch", 0) + 1
        self.progress.setRange(0, len(lines))
        self.progress.setValue(0)
        self.progress.setVisible(True)
        self.stop_button.setVisible(True)
        self.table.setEnabled(False)
        self.thread = QThread()
        self.loader = _Loader(lines, self.cache, C.FolderCache.default())
        self.loader.moveToThread(self.thread)
        self.thread.started.connect(self.loader.run)
        self.loader.session_ready.connect(self._session_ready)
        self.loader.finished.connect(self._loading_finished)
        self.thread.start()

    def stop_loading(self):
        if self.loader is not None:
            self.loader.stop.set()

    def _session_ready(self, index, session):
        session.order = (self._batch, index)     # list order, restored when done
        self.cohort.sessions.append(session)
        self.progress.setValue(self.progress.value() + 1)
        self._add_row(session)
        self._update_counts()

    def _loading_finished(self):
        stopped = self.loader.stop.is_set()
        self.thread.quit()
        self.thread.wait()
        self.thread = self.loader = None
        self.progress.setVisible(False)
        self.stop_button.setVisible(False)
        self.table.setEnabled(True)
        previous, self._before_reload = self._before_reload, None
        if previous is not None and stopped:
            self.cohort, self.cache = previous
            self._saved = None
            self.refresh_table()
            self.reset_views()
            set_status(self.report_status, "Reload stopped. Kept the previous sessions.", "warn")
            return
        self.cohort.sessions.sort(key=lambda s: s.order)
        opening = self._saved is not None
        if opening:
            C.apply_saved(self.cohort.sessions, self._saved)
            self._saved = None
        saved_atlas, self._saved_atlas = self._saved_atlas, None
        if saved_atlas and self.atlas_folder is None and os.path.isdir(saved_atlas):
            self.use_atlas(saved_atlas)
            if self.atlas is None:
                self.check_atlas()
        else:
            self.check_atlas()
        self.refresh_table()
        self.reset_views()

        if opening and not stopped and previous is None:
            self._saved_state = self._state()

    def reload(self):
        if self.thread is not None or not self.cohort.sessions:
            return
        lines, self._saved = C.saved_choices(self._state())
        self._before_reload = self.cohort, self.cache
        self.cohort = C.Cohort(source=self.cohort.source)
        self.cache = {}
        self.table.setRowCount(0)
        self.start_loading(lines)

    def remove_selected(self):
        if self.thread is not None:
            return
        rows = sorted({index.row() for index in self.table.selectedIndexes()})
        if not rows:
            return
        remove = {id(self.table.item(row, USE).data(Qt.ItemDataRole.UserRole))
                  for row in rows}
        self.cohort.sessions = [s for s in self.cohort.sessions if id(s) not in remove]
        self.check_atlas()
        self.refresh_table()
        self.reset_views()

    def closeEvent(self, event):
        if not self._can_replace():
            event.ignore()
            return
        if self.shell is not None and self in getattr(self.shell, "cohort_windows", []):
            self.shell.cohort_windows.remove(self)
        super().closeEvent(event)

    # ------------------------------------------------------------- atlas
    def _atlas_candidates(self):
        candidates = []
        engine = getattr(self.shell, "engine", None)
        for path in (getattr(engine, "volume_atlas_path", None), load_last_atlas_path()):
            if path and path not in candidates:
                candidates.append(path)
        return candidates

    def check_atlas(self):
        """Group sessions by atlas; find and load the atlas when it can be verified."""
        if self.atlas_folder is not None:
            try:
                if self._signature == path_stat_signature(self.atlas_folder, ATLAS_IDENTITY_FILES):
                    self.cohort.check_atlases(verify=R.verify_atlas(self.atlas_folder, self._verified))
                    return
            except OSError:
                pass
            self.atlas = self.atlas_folder = self.brain3d = None
            set_status(self.atlas_status, "Atlas files changed. Checking again.", "warn")
        main = self.cohort.check_atlases()
        if main is None or not main.reference:
            return
        from ..provenance import resolve_reference
        try:
            folder, _error = run_in_background(
                self, "Looking for the atlas the projects were mapped to…",
                resolve_reference, main.reference, None, self._atlas_candidates())
        except OSError:
            folder = None
        if folder:
            self.use_atlas(folder, verified=(main.reference_sha256,))
        else:
            set_status(self.atlas_status, "The projects' atlas was not found where it was "
                       "last used. Load its folder to draw anatomy.", "warn")

    def choose_atlas(self):
        if self.thread is not None:
            return
        folder = file_dialogs.get_existing_directory(self, "Processed atlas folder", "")
        if folder:
            self.use_atlas(folder)

    _verified = ()

    def use_atlas(self, folder, verified=()):
        if not self.cohort.tracks and not any(s.tracks for s in self.cohort.sessions):
            set_status(self.atlas_status, "Add sessions first: the atlas is checked "
                       "against their projects.", "warn")
            return
        from dataclasses import replace
        # Borrow immutable arrays. Only the copied rows and track metadata may
        # change until both verification and loading succeed.
        candidate = replace(self.cohort, sessions=[
            replace(s, tracks=[replace(t) for t in s.tracks]) for s in self.cohort.sessions])
        known = tuple(v for v in verified if v)
        try:
            signature = path_stat_signature(folder, ATLAS_IDENTITY_FILES)
            run_in_background(self, "Checking the atlas against the projects…",
                              candidate.check_atlases, R.verify_atlas(folder, known))
            if not any(s.tracks and not s.is_problem for s in candidate.sessions):
                raise ValueError("No track matches this atlas.")
            first = C.cohort_atlas(candidate)
            atlas = self._shared_atlas(folder, first, signature) or run_in_background(
                self, "Reading the atlas…", R.ReportAtlas.load, folder, first.voxel_size_um)
            if first.herbs_shape and tuple(atlas.labels.shape) != tuple(first.herbs_shape):
                raise ValueError("The atlas volume has a different shape.")
            if signature != path_stat_signature(folder, ATLAS_IDENTITY_FILES):
                raise ValueError("The atlas changed during loading.")
        except (OSError, ValueError, KeyError) as exc:
            set_status(self.atlas_status, "Atlas unchanged. {}".format(exc), "bad")
            return
        self.cohort = candidate
        self._signature, self._verified = signature, known
        self.atlas, self.atlas_folder = atlas, str(folder)
        set_status(self.atlas_status, "{} ({:g} um), checked against the projects.".format(
            os.path.basename(str(folder).rstrip("/\\")), atlas.voxel_size_um), "good")
        self.brain3d = None
        self.refresh_table()
        self.reset_views()

    def _shared_atlas(self, folder, first, signature):
        """The main window's annotation when it has this atlas open (no second copy)."""
        engine = getattr(self.shell, "engine", None)
        if engine is None or getattr(engine, "volume_atlas_path", None) is None:
            return None
        if os.path.normcase(os.path.abspath(engine.volume_atlas_path)) != \
                os.path.normcase(os.path.abspath(folder)):
            return None
        if getattr(engine, "_loaded_atlas_signatures", {}).get(os.path.abspath(folder)) != signature:
            return None
        labels = getattr(engine.atlas_view, "atlas_label", None)
        if labels is None or tuple(np.shape(labels)) != tuple(first.herbs_shape):
            return None
        return R.ReportAtlas(labels, first.voxel_size_um, str(folder))

    # ------------------------------------------------------------- table
    def _add_row(self, session):
        self._filling = True
        row = self.table.rowCount()
        self.table.insertRow(row)
        self._fill_row(row, session)
        self._filling = False

    def refresh_table(self):
        self._filling = True
        self.table.setRowCount(0)
        for session in self.cohort.sessions:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self._fill_row(row, session)
        self._filling = False
        self.style.assign(self.cohort)
        self._number_rows()
        self.apply_filter()

    def _fill_row(self, row, session):
        tokens = TOKENS[self.theme]
        use = QTableWidgetItem()
        use.setData(Qt.ItemDataRole.UserRole, session)
        flags = Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled
        if not session.is_problem and session.tracks:
            flags |= Qt.ItemFlag.ItemIsUserCheckable
        use.setFlags(flags)
        use.setCheckState(Qt.CheckState.Checked if session.include and not session.is_problem
                          else Qt.CheckState.Unchecked)
        self.table.setItem(row, USE, use)
        self.table.setItem(row, NUMBER, self._fixed(""))
        for column, text in ((ANIMAL, session.animal), (SESSION, session.session)):
            item = QTableWidgetItem(text)
            item.setToolTip("Double-click to edit")
            self.table.setItem(row, column, item)
        choices = session.candidates
        if len(choices) > 1 or (choices and session.probe is None):
            combo = QComboBox()
            if session.probe is None:
                combo.addItem("Choose…")
            for path, name in choices:
                label = name
                if sum(n == name for _, n in choices) > 1:
                    label = "{} — {}".format(name, path)
                combo.addItem(label, (path, name))
                if name == session.probe and (session.project == path or path.suffix == ".csv"):
                    combo.setCurrentIndex(combo.count() - 1)
            combo.currentIndexChanged.connect(
                lambda index, s=session: self._probe_chosen(s, combo.itemData(index)))
            self.table.setCellWidget(row, PROBE, combo)
            self.table.setItem(row, PROBE, self._fixed(""))
        else:
            self.table.removeCellWidget(row, PROBE)
            self.table.setItem(row, PROBE, self._fixed(session.probe or ""))
        if session.is_problem:
            text, colour = session.status, tokens["error"]
        elif session.warnings:
            text, colour = "; ".join(session.warnings), tokens["warning"]
        else:
            text, colour = "ok", tokens["success"]
        status = self._fixed(text)
        status.setForeground(QColor(colour))
        status.setToolTip(session.detail or text)
        self.table.setItem(row, STATUS, status)
        self.table.setItem(row, LENGTH, self._fixed(
            "{:.2f}".format(session.length_um / 1000.0) if session.tracks else ""))
        project = self._fixed(session.project.name if session.project else
                              str(session.line.path))
        project.setToolTip("{}\nDouble-click to open it in a new window.".format(
            session.project or session.line.path))
        self.table.setItem(row, PROJECT, project)

    @staticmethod
    def _fixed(text):
        item = QTableWidgetItem(text)
        item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)
        return item

    def session_at(self, row):
        item = self.table.item(row, USE)
        return item.data(Qt.ItemDataRole.UserRole) if item is not None else None

    def _number_rows(self):
        numbers = {}
        for number, (session, _track) in enumerate(self.cohort.tracks, start=1):
            numbers.setdefault(id(session), []).append(number)
        self._filling = True
        for row in range(self.table.rowCount()):
            session = self.session_at(row)
            found = numbers.get(id(session), [])
            item = self.table.item(row, NUMBER)
            item.setText(", ".join("{:02d}".format(n) for n in found))
            if found:
                item.setForeground(QColor(self.style.colour(session)))
        self._filling = False

    def _item_changed(self, item):
        if self._filling:
            return
        session = self.session_at(item.row())
        if session is None:
            return
        if item.column() == USE:
            session.selection_source = "manual"
            session.include = item.checkState() == Qt.CheckState.Checked
        elif item.column() == ANIMAL:
            session.animal = item.text().strip()
        elif item.column() == SESSION:
            session.session = item.text().strip()
        else:
            return
        self.style.assign(self.cohort)
        self._number_rows()
        self.apply_filter()
        self.redraw()
        self._draw_3d()

    def _probe_chosen(self, session, choice):
        if choice is None:
            return
        summaries = {path: self.cache[os.path.normcase(str(Path(path).resolve()))]
                     for path, _name in session.candidates}
        C.apply_choice(session, choice, summaries)
        self.check_atlas()
        self.refresh_table()
        self.reset_views()

    def _double_clicked(self, row, column):
        if column != PROJECT:
            return
        session = self.session_at(row)
        if session is not None and session.project is not None:
            if session.project.suffix.lower() == ".csv":   # exported CSVs: show the folder
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(session.project.parent)))
                return
            if start_interface("preview", ("--open", str(session.project))):
                self.report_status.setText("Opening {} in a new window.".format(
                    session.project.name))

    def apply_filter(self, *_args):
        text = self.filter.text().strip().lower()
        for row in range(self.table.rowCount()):
            cells = [self.table.item(row, c).text() if self.table.item(row, c) else ""
                     for c in range(len(COLUMNS))]
            session = self.session_at(row)
            if session is not None and session.probe:
                cells.append(session.probe)
            self.table.setRowHidden(row, bool(text) and text not in " ".join(cells).lower())

        self._update_counts()

    def _update_counts(self):
        total = len(self.cohort.sessions)
        if not total:
            self.counts.setText("No sessions yet. Add a session list.")
            return
        problems = sum(1 for s in self.cohort.sessions if s.is_problem)
        text = "{} of {} sessions ticked · {} animals · {} tracks · {} unusable".format(
            len(self.cohort.included), total, len(self.cohort.animals()), len(self.cohort.tracks), problems)
        if self.filter.text().strip():
            visible = [self.session_at(r) for r in range(self.table.rowCount())
                       if not self.table.isRowHidden(r)]
            text += " · Filter shows {} sessions, {} animals".format(
                len(visible), len({s.animal for s in visible if s.animal}))
        self.counts.setText(text)

    def selected_session(self):
        rows = {index.row() for index in self.table.selectedIndexes()}
        return self.session_at(min(rows)) if len(rows) == 1 else None

    # ------------------------------------------------------------- views
    def _style_changed(self, index):
        self.style.colour_by = "animal" if index == 0 else "session"
        self.style.assign(self.cohort)
        self._number_rows()
        self.redraw()
        self._draw_3d()

    def reset_views(self):
        tracks = self.cohort.tracks
        if tracks:
            first = C.cohort_atlas(self.cohort)
            self.bregma_vox = np.asarray(first.bregma_herbs_vox, dtype=float)
            self.regions = C.Regions(first.label_lookup)
        self.style.assign(self.cohort)
        if not tracks:
            for plot in self.slices.values():
                plot.redraw(background=True)
            self._draw_3d()
            return
        points = np.vstack([t.bregma_um for _s, t in tracks]) / 1000.0
        midpoints = np.array([t.bregma_um[len(t.bregma_um) // 2] for _s, t in tracks])
        centre = np.median(midpoints, axis=0) / 1000.0
        for plot in self.slices.values():
            axis = plot.fixed
            if self.atlas is not None:
                size = self.atlas.voxel_size_um / 1000.0
                low = -self.bregma_vox[axis] * size
                high = (self.atlas.labels.shape[axis] - 1 - self.bregma_vox[axis]) * size
            else:
                low, high = points[:, axis].min() - 1.0, points[:, axis].max() + 1.0
            plot.configure(centre[axis], low, high)
            low_view = points.min(axis=0) - 0.8
            high_view = points.max(axis=0) + 0.8
            plot.plot.setXRange(low_view[plot.across], high_view[plot.across], padding=0)
            plot.plot.setYRange(low_view[plot.up], high_view[plot.up], padding=0)
        self._draw_3d()
        self._frame_3d()

    def _frame_3d(self):
        """Point the 3D camera at the brain (or, without an atlas, the tracks)."""
        if self.view3d is None:
            return
        if self.brain3d is not None:
            points = self.brain3d.opts["meshdata"].vertexes()
        elif self.cohort.tracks:
            points = np.vstack([t.bregma_um for _s, t in self.cohort.tracks]) / 1000.0
        else:
            return
        low, high = points.min(axis=0), points.max(axis=0)
        centre = (low + high) / 2.0
        import pyqtgraph as pg
        self.view3d.opts["center"] = pg.Vector(*(float(v) for v in centre))
        # Fits the largest extent in the default 60-degree field of view.
        self.view3d.setCameraPosition(distance=float(np.max(high - low)) * 1.25)

    def redraw(self):
        for plot in self.slices.values():
            plot.redraw()
        self._draw_3d()

    def _draw_3d(self):
        if self.view3d is None:
            return
        import pyqtgraph.opengl as gl
        for item in self.items3d:
            self.view3d.removeItem(item)
        self.items3d = []
        if self.atlas is not None and self.bregma_vox is not None:
            if self.brain3d is None:
                vertices, faces = R.brain_surface(self.atlas)
                mm = (vertices - self.bregma_vox) * self.atlas.voxel_size_um / 1000.0
                from OpenGL import GL
                # Drawn first and without the depth test (so writing no depth):
                # tracks inside the brain stay visible, and the overlapping
                # translucent faces blend evenly instead of in speckles.
                self.brain3d = gl.GLMeshItem(
                    meshdata=gl.MeshData(vertexes=mm.astype(np.float32), faces=faces),
                    color=(0.75, 0.78, 0.82, 0.035), smooth=False, shader=None,
                    glOptions={GL.GL_DEPTH_TEST: False, GL.GL_BLEND: True,
                               GL.GL_CULL_FACE: False,
                               "glBlendFunc": (GL.GL_SRC_ALPHA, GL.GL_ONE_MINUS_SRC_ALPHA)})
                self.brain3d.setDepthValue(-10)
            if self.brain3d not in self.view3d.items:
                self.view3d.addItem(self.brain3d)
        selected = self.selected_session()
        for session, track in self.cohort.tracks:
            colour = QColor(self.style.colour(session))
            emphasis = selected is None or session is selected
            line = gl.GLLinePlotItem(
                pos=(track.bregma_um / 1000.0).astype(np.float32),
                color=(colour.redF(), colour.greenF(), colour.blueF(),
                       1.0 if emphasis else 0.25),
                width=3.0 if selected is session else 1.5, antialias=True,
                glOptions="translucent")
            self.view3d.addItem(line)
            self.items3d.append(line)

    # ------------------------------------------------------------ report
    def generate_report(self):
        if self.thread is not None:
            set_status(self.report_status, "Wait until loading finishes before reporting.", "warn")
            return
        if not self.cohort.tracks:
            set_status(self.report_status, "Tick at least one usable session first.", "warn")
            return
        start = str(self.cohort.source.parent) if self.cohort.source else ""
        folder = file_dialogs.get_existing_directory(self, "Folder for the report", start)
        if not folder:
            return
        style = R.Style(colour_by=self.style.colour_by,
                        merge_layers=self.merge_layers.isChecked())
        try:
            result = run_in_background(self, "Writing the report…", R.write_report,
                                       self.cohort, folder, self.atlas, style, None, None,
                                       self.figure_width.currentData())
        except (OSError, ValueError) as exc:
            set_status(self.report_status, "No report: {}".format(exc), "bad")
            return
        set_status(self.report_status, "Report written: {} sessions, {} tracks in {}".format(
            result.included, len(self.cohort.tracks), result.folder), "good")
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(result.pdf)))
