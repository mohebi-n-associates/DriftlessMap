"""The DriftlessMap V2 window.

The shell hosts the 1.x application object as a hidden *engine*: every
scientific operation, file format and dialog is the engine's own, so the new
interface cannot silently change results. The shell moves the engine's image
views, tool options and panels into a task-oriented layout, adds concrete
status, a command palette and a theme, and never keeps its own copy of
scientific state.
"""

import os
from datetime import datetime

from PyQt6.QtCore import QEvent, QSettings, Qt, QTimer, QUrl
from PyQt6.QtGui import QAction, QDesktopServices, QKeySequence, QShortcut, QTextCursor
from PyQt6.QtWidgets import (
    QAbstractSpinBox,
    QApplication,
    QButtonGroup,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QSlider,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressDialog,
    QSizePolicy,
    QSpacerItem,
    QSplitter,
    QStackedWidget,
    QTabWidget,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..app import DriftlessMap
from ..interfaces import start_interface
from ..version import __version__
from . import adopted, state
from .annotate_panel import AnnotatePanel
from .channel_strip import ChannelStrip
from .commands import Command, CommandPalette, CommandRegistry
from .match_panel import MatchPanel
from .project_panel import ProjectPanel
from .register_panel import RegisterPanel
from .results_panel import ResultsPanel
from .section_bar import SectionBar
from .section_panel import SectionPanel
from .theme import stylesheet
from .widgets import Card, button, grid_of, hint_label, respond

STEPS = (
    ("project", "Project", ProjectPanel),
    ("section", "Section", SectionPanel),
    ("match", "Match", MatchPanel),
    ("register", "Register", RegisterPanel),
    ("annotate", "Annotate", AnnotatePanel),
    ("results", "Results", ResultsPanel),
)
VIEWS = (
    ("compare", "Compare", "Atlas and section side by side"),
    ("atlas", "Atlas", "The atlas plane only"),
    ("section", "Section", "The section only"),
    ("3d", "3D", "The atlas in 3D with objects"),
    ("multi", "Multi-plane", "Coronal, sagittal, horizontal and 3D"),
)
WINDOW_LABEL = "DriftlessMap {}".format(__version__)


# Events after which the saved-state check runs at the next refresh.
EDIT_EVENTS = frozenset({QEvent.Type.MouseButtonRelease, QEvent.Type.KeyRelease,
                         QEvent.Type.Wheel, QEvent.Type.Drop, QEvent.Type.TouchEnd})
# User input whose timestamp tells whether it was queued while the window was busy.
PRESS_EVENTS = frozenset({QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease,
                          QEvent.Type.MouseButtonDblClick, QEvent.Type.KeyPress,
                          QEvent.Type.KeyRelease})


class V2Window(QMainWindow):
    def __init__(self, settings=None):
        super().__init__()
        self.settings = settings or QSettings("Mohebi & Associates", "DriftlessMap-V2-preview")
        self.theme = self.settings.value("theme", "dark")
        self.setWindowTitle(WINDOW_LABEL)
        self.resize(1480, 920)
        self.setMinimumSize(1100, 700)

        # The 1.x application is the engine; it stays hidden but alive, and is
        # a child of this window so its dialogs open over it.
        self.engine = DriftlessMap()
        self.engine.setParent(self, Qt.WindowType.Widget)
        self.engine.hide()
        self._wrap_engine_messages()

        engine = self.engine
        self.registry = CommandRegistry()
        self._saved_digest = None
        self._last_message_kind = None
        # The V2 atlas download dialog replaces the 1.x one in this window.
        engine.actionDownload_Allen_Mice_Atlas.triggered.disconnect()
        engine.actionDownload_Allen_Mice_Atlas.triggered.connect(self.download_allen_atlas)
        engine.actionDownload.triggered.disconnect()
        engine.actionDownload.triggered.connect(lambda: self.download_rat_atlas("waxholm"))
        engine.actionDownload_SWC_Female_Rat_Atlas.triggered.disconnect()
        engine.actionDownload_SWC_Female_Rat_Atlas.triggered.connect(
            lambda: self.download_rat_atlas("swc_female_rat"))
        self._build_ui()
        self._register_commands()
        self._build_menus()
        self._build_shortcuts()
        self.apply_theme(self.theme)
        self.go_to("project")
        # Projects remember where the user left off and reopen there.
        engine.interface_state_provider = self.leave_state
        engine.on_project_loaded = self.resume

        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh)
        self._timer.start(600)
        QApplication.instance().installEventFilter(self)
        self._dirty_check_pending = True
        self._dirty_status = False
        self.mark_saved()
        self.refresh()

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        engine = self.engine
        root = QWidget()
        root.setObjectName("V2Root")
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        body = QSplitter(Qt.Orientation.Horizontal)
        body.setChildrenCollapsible(False)
        outer.addWidget(body, 1)

        # Task column: rail and the current step's panel.
        task = QWidget()
        task.setObjectName("TaskColumn")
        task_layout = QHBoxLayout(task)
        task_layout.setContentsMargins(0, 0, 0, 0)
        task_layout.setSpacing(0)
        rail = QFrame()
        rail.setObjectName("Rail")
        rail.setFixedWidth(158)
        rail_layout = QVBoxLayout(rail)
        rail_layout.setContentsMargins(8, 10, 8, 10)
        rail_layout.setSpacing(2)
        brand = QLabel("DriftlessMap")
        brand.setObjectName("CardTitle")
        rail_layout.addWidget(brand)
        release = QLabel(__version__)
        release.setObjectName("Muted")
        rail_layout.addWidget(release)
        self.rail = rail
        self._rail_extras = [brand, release]
        rail_layout.addSpacing(10)
        self.rail_group = QButtonGroup(self)
        self.rail_buttons, self.rail_status, self.panels = {}, {}, {}
        self.stack = QStackedWidget()
        for number, (key, title, panel_class) in enumerate(STEPS, start=1):
            rail_button = QToolButton()
            rail_button.setObjectName("RailButton")
            rail_button.setText("{}  {}".format(number, title))
            rail_button.setCheckable(True)
            rail_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
            rail_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            rail_button.setToolTip("{} (shortcut {})".format(title, number))
            rail_button.clicked.connect(lambda _checked, k=key: self.go_to(k))
            self.rail_group.addButton(rail_button)
            status = QLabel("")
            status.setObjectName("Muted")
            status.setWordWrap(True)
            status.setContentsMargins(12, 0, 4, 6)
            rail_layout.addWidget(rail_button)
            rail_layout.addWidget(status)
            self.rail_buttons[key] = rail_button
            self.rail_status[key] = status
            panel = panel_class(self)
            self.panels[key] = panel
            self.stack.addWidget(panel)
        rail_layout.addStretch(1)
        palette_hint = QLabel("Ctrl/Cmd+K\nsearch commands")
        palette_hint.setObjectName("Muted")
        rail_layout.addWidget(palette_hint)
        self._rail_extras.append(palette_hint)
        self._step_titles = {key: (number, title)
                             for number, (key, title, _panel) in enumerate(STEPS, start=1)}
        task_layout.addWidget(rail)
        self.stack.setMinimumWidth(410)
        task_layout.addWidget(self.stack, 1)
        body.addWidget(task)

        # Canvas: view switcher, tool options and the engine's image views.
        canvas = QWidget()
        canvas.setObjectName("Canvas")
        canvas_layout = QVBoxLayout(canvas)
        canvas_layout.setContentsMargins(0, 0, 0, 0)
        canvas_layout.setSpacing(0)
        header = QFrame()
        header.setObjectName("CanvasHeader")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(10, 6, 10, 6)
        self._header_layout = header_layout
        header_layout.setSpacing(0)
        # Show or hide the step list and step panel (left) and the objects,
        # layers and regions column (right) from beside the images.
        self.task_toggle = QToolButton()
        self.task_toggle.setObjectName("Segment")
        self.task_toggle.setText("Steps")
        self.task_toggle.setCheckable(True)
        self.task_toggle.setChecked(True)
        self.task_toggle.setToolTip("Show or hide the steps and the step panel on the left")
        self.task_toggle.clicked.connect(lambda _checked: self.run("view.task_column"))
        header_layout.addWidget(self.task_toggle)
        # Gaps that narrow windows give back to the view names.
        self._header_gaps = [QSpacerItem(10, 0), QSpacerItem(16, 0)]
        header_layout.addItem(self._header_gaps[0])
        self.view_group = QButtonGroup(self)
        self.view_buttons = {}
        for key, title, tip in VIEWS:
            view_button = QToolButton()
            view_button.setObjectName("Segment")
            view_button.setText(title)
            view_button.setToolTip(tip)
            view_button.setCheckable(True)
            view_button.clicked.connect(lambda _checked, k=key: self.set_view(k))
            # Never narrower than its name: the canvas keeps room for it.
            view_button.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
            self.view_group.addButton(view_button)
            self.view_buttons[key] = view_button
            header_layout.addWidget(view_button)
        header_layout.addItem(self._header_gaps[1])
        self.plane_label = QLabel("")
        self.plane_label.setObjectName("Muted")
        # On a narrow canvas the view buttons keep their names; this label
        # gives way (its text is also in the step list).
        self.plane_label.setSizePolicy(QSizePolicy.Policy.Ignored,
                                       QSizePolicy.Policy.Preferred)
        self.plane_label.setMinimumWidth(0)
        header_layout.addWidget(self.plane_label, 1)
        self.undo_button = QToolButton()
        self.undo_button.setObjectName("Segment")
        self.undo_button.setText("Undo")
        self.undo_button.clicked.connect(lambda: self.run("edit.undo"))
        history_bar = QHBoxLayout()
        history_bar.setContentsMargins(8, 4, 8, 4)
        history_bar.addWidget(self.undo_button)
        self.redo_button = QToolButton()
        self.redo_button.setObjectName("Segment")
        self.redo_button.setText("Redo")
        self.redo_button.clicked.connect(lambda: self.run("edit.redo"))
        history_bar.addWidget(self.redo_button)
        history_button = QToolButton()
        history_button.setObjectName("Segment")
        history_button.setText("History")
        history_button.setToolTip("Show retained undo and redo steps")
        history_button.clicked.connect(self.show_mapping_history)
        history_bar.addWidget(history_button)
        history_bar.addStretch(1)
        outer.insertLayout(0, history_bar)
        self.focus_button = QToolButton()
        self.focus_button.setObjectName("Segment")
        self.focus_button.setText("Focus")
        self.focus_button.setCheckable(True)
        self.focus_button.setToolTip(
            "Hide the step panels and the objects/layers panel to give the images the "
            "whole window ({}); press again to bring them back".format(
                QKeySequence("Ctrl+Shift+F").toString(QKeySequence.SequenceFormat.NativeText)))
        self.focus_button.clicked.connect(lambda _checked: self.run("view.focus"))
        header_layout.addWidget(self.focus_button)
        self.inspector_toggle = QToolButton()
        self.inspector_toggle.setObjectName("Segment")
        self.inspector_toggle.setText("Objects")
        self.inspector_toggle.setCheckable(True)
        self.inspector_toggle.setChecked(True)
        self.inspector_toggle.setToolTip(
            "Show or hide the objects, layers and regions panel on the right")
        self.inspector_toggle.clicked.connect(lambda _checked: self.run("view.inspector"))
        header_layout.addWidget(self.inspector_toggle)
        canvas_layout.addWidget(header)
        # Which section is open, and switching sections, beside the images.
        self.section_bar = SectionBar(self)
        canvas_layout.addWidget(self.section_bar)

        self.tool_options = QFrame()
        self.tool_options.setObjectName("ToolOptions")
        options_layout = QHBoxLayout(self.tool_options)
        options_layout.setContentsMargins(10, 2, 10, 2)
        self.tool_label = QLabel("")
        self.tool_label.setObjectName("Muted")
        options_layout.addWidget(self.tool_label)
        toolbar = engine.toolbar
        engine.removeToolBar(toolbar)
        wraps = set(engine.toolbar_wrap_action_dict.values())
        for action in toolbar.actions():
            if action not in wraps:
                action.setVisible(False)
        toolbar.setParent(self.tool_options)
        toolbar.show()
        options_layout.addWidget(toolbar, 1)
        canvas_layout.addWidget(self.tool_options)

        # Per-channel brightness at the top of the histology view.
        self.channel_strip = ChannelStrip(self)
        grid = engine.image_view_layout
        for widget in (engine.image_view.img_stacks, engine.image_view.page_ctrl):
            grid.removeWidget(widget)
        grid.addWidget(self.channel_strip, 0, 0, 1, 1)
        grid.addWidget(engine.image_view.img_stacks, 1, 0, 1, 1)
        grid.addWidget(engine.image_view.page_ctrl, 2, 0, 1, 1)
        grid.setRowStretch(1, 1)

        views = engine.splitter_3
        views.setParent(canvas)
        canvas_layout.addWidget(views, 1)
        self.views = views
        self.empty_canvas = self._build_empty_canvas()
        canvas_layout.addWidget(self.empty_canvas, 1)
        body.addWidget(canvas)

        # Inspector column: objects, layers and atlas regions.
        inspector = QWidget()
        inspector.setObjectName("InspectorColumn")
        inspector_layout = QVBoxLayout(inspector)
        inspector_layout.setContentsMargins(8, 8, 8, 8)
        self.inspector_tabs = QTabWidget()
        objects = QWidget()
        objects_layout = QVBoxLayout(objects)
        objects_layout.setContentsMargins(0, 6, 0, 0)
        self.objects_empty = hint_label(
            "No objects yet. Parts made in Annotate, built 3D objects and imported "
            "objects appear here.")
        objects_layout.addWidget(self.objects_empty, 0, Qt.AlignmentFlag.AlignTop)
        objects_layout.addWidget(engine.object_ctrl.outer_frame)
        self.inspector_tabs.addTab(objects, "Objects")
        layers = QWidget()
        layers_layout = QVBoxLayout(layers)
        layers_layout.setContentsMargins(0, 6, 0, 0)
        self.layers_empty = hint_label(
            "No layers yet. Loading a section, warp previews and annotations add layers "
            "here.")
        layers_layout.addWidget(self.layers_empty, 0, Qt.AlignmentFlag.AlignTop)
        layers_layout.addWidget(engine.layer_ctrl)
        self.inspector_tabs.addTab(layers, "Layers")
        regions = QWidget()
        regions_layout = QVBoxLayout(regions)
        regions_layout.setContentsMargins(0, 6, 0, 0)
        self.regions_empty = hint_label("Load an atlas to browse its regions.")
        regions_layout.addWidget(self.regions_empty, 0, Qt.AlignmentFlag.AlignTop)
        # Checked regions are highlighted in the atlas and drawn in the 3D view.
        self.regions_in_3d = QCheckBox("Show checked regions in 3D")
        self.regions_in_3d.setChecked(True)
        self.regions_in_3d.toggled.connect(engine.show_small_area_in_3d)
        engine.show_small_area_in_3d(True)
        regions_layout.addWidget(self.regions_in_3d)
        # Lower it to see probe tracks and implants inside the regions (2.8.5).
        opacity_row = QHBoxLayout()
        opacity_row.addWidget(QLabel("Region opacity in 3D"))
        self.region_opacity = QSlider(Qt.Orientation.Horizontal)
        self.region_opacity.setRange(5, 100)
        self.region_opacity.setValue(100)
        self.region_opacity.setToolTip("Below 100% the checked regions are see-through in "
                                       "the 3D view, so tracks and implants inside show")
        self.region_opacity_value = QLabel("100%")
        self.region_opacity.valueChanged.connect(self._region_opacity_changed)
        opacity_row.addWidget(self.region_opacity, 1)
        opacity_row.addWidget(self.region_opacity_value)
        regions_layout.addLayout(opacity_row)
        regions_layout.addWidget(engine.atlas_view.label_tree)
        self.inspector_tabs.addTab(regions, "Regions")
        inspector_layout.addWidget(self.inspector_tabs)
        inspector.setMinimumWidth(280)
        body.addWidget(inspector)
        body.setStretchFactor(0, 0)
        body.setStretchFactor(1, 1)
        body.setStretchFactor(2, 0)
        body.setSizes([570, 640, 280])
        self.body_splitter = body
        self.task_column = task
        self.inspector_column = inspector

        # Status line.
        status = QFrame()
        status.setObjectName("StatusLine")
        status_layout = QHBoxLayout(status)
        status_layout.setContentsMargins(12, 4, 12, 4)
        self.message_label = QLabel("")
        self.message_label.setMinimumWidth(200)
        status_layout.addWidget(self.message_label, 1)
        # Warnings and errors stay listed after later messages replace them.
        self.activity_button = QToolButton()
        self.activity_button.setToolTip("Messages of this session")
        self.activity_button.clicked.connect(self.show_activity)
        self.activity_button.hide()
        status_layout.addWidget(self.activity_button)
        status_layout.addSpacing(8)
        self.context_label = QLabel("")
        self.context_label.setObjectName("Muted")
        status_layout.addWidget(self.context_label)
        status_layout.addSpacing(16)
        self.save_label = QLabel("")
        status_layout.addWidget(self.save_label)
        status_layout.addSpacing(12)
        self.theme_button = QToolButton()
        self.theme_button.clicked.connect(self.toggle_theme)
        status_layout.addWidget(self.theme_button)
        outer.addWidget(status)
        self.setCentralWidget(root)

    def _build_empty_canvas(self):
        """Shown instead of the empty 1.x views until an atlas or section is loaded."""
        frame = QWidget()
        frame.setObjectName("Canvas")
        layout = QVBoxLayout(frame)
        layout.addStretch(1)
        # Three ways to start (review U12).
        card = Card("Get started")
        card.setMaximumWidth(520)
        card.add(self._start_title("1  Map histology to an atlas"))
        card.add(hint_label("Load a processed atlas folder and add your sections, then follow "
                            "the steps on the left: Section, Match, Register, Annotate, "
                            "Results."))
        card.add(grid_of([button("Load atlas folder…", lambda: self.run("atlas.load"),
                                 primary=True),
                          button("Add sections…", lambda: self.run("section.load"))],
                         columns=2))
        card.add(hint_label("No processed atlas yet? Download and process one (once; it is "
                            "then loaded from its folder):"))
        card.add(grid_of([
            button("Allen mouse atlas…", self.download_allen_atlas),
            button("Waxholm rat atlas…", lambda: self.download_rat_atlas("waxholm")),
            button("SWC female rat atlas…", lambda: self.download_rat_atlas("swc_female_rat")),
            button("Your own atlas…", self.engine.actionAtlas_Processor.trigger),
        ], columns=2))
        card.add(self._start_title("2  Plan an implant"))
        card.add(hint_label("With an atlas only: plan where a probe, an optical fiber or a "
                            "microprism goes, before surgery. You choose the atlas folder "
                            "first, then the plan opens."))
        card.add(grid_of([
            button("Plan a probe…", lambda: self.start_probe_plan("probe")),
            button("Plan a fiber…", lambda: self.start_probe_plan("fiber")),
            button("Plan a prism…", lambda: self.start_probe_plan("prism")),
        ], columns=3))
        card.add(self._start_title("3  Compare sessions"))
        card.add(hint_label("Gather the built probes of many projects (one per recording "
                            "session) on one atlas, check them in a table and write a "
                            "combined report. The projects are only read."))
        card.add(grid_of([button("Open session list…", lambda: self.run("cohort.new")),
                          button("Choose projects…", lambda: self.run("cohort.projects")),
                          button("Open cohort…", lambda: self.run("cohort.open"))],
                         columns=3))
        card.add(self._start_title("4  Continue earlier work"))
        card.add(grid_of([button("Open project…", lambda: self.run("project.open"))],
                         columns=2))
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(card)
        row.addStretch(1)
        layout.addLayout(row)
        layout.addStretch(2)
        return frame

    @staticmethod
    def _start_title(text):
        label = QLabel(text)
        label.setObjectName("CardTitle")
        return label

    def _region_opacity_changed(self, value):
        self.region_opacity_value.setText("{}%".format(value))
        self.engine.set_region_opacity(value / 100.0)

    def start_probe_plan(self, kind="probe"):
        """Open a probe, fiber or prism to plan on the atlas: one without a plan or
        sections, or a new one. Without an atlas, the atlas folder is asked for
        first, so the start screen's buttons work before an atlas is loaded."""
        engine = self.engine
        if engine.atlas_view.atlas_data is None:
            self.run("atlas.load")
            if engine.atlas_view.atlas_data is None:
                self.message("Planning needs a volume atlas: load an atlas folder (or "
                             "download one), then plan.", "warn")
                return
        if engine.plan_atlas() is None:
            self.message("Plans need a volume atlas (a slice atlas has no depth to plan in).",
                         "warn")
            return
        self.go_to("annotate")
        self.set_view("atlas" if engine.image_view.current_img is None else "compare")
        card = self.panels["annotate"].implants
        if kind == "probe":
            book = card.probe_card.book
            unplanned = [name for name in book.names()
                         if not book.parts(name) and not book.built(name)
                         and book.plan(name) is None]
            probe = unplanned[0] if unplanned else card.probe_card.new_probe()
            card._select_probe(probe)
            editor = card.probe_card.plan_editor
        else:
            unplanned = [i for i in engine.implants.implants()
                         if i.kind == kind and engine.implant_plan(i.implant_id) is None
                         and not engine.implant_objects(i.implant_id)]
            implant = unplanned[0] if unplanned else engine.add_implant(kind)
            card.refresh(select=implant.implant_id)
            editor = card.plan_editor
        editor.start_plan()

    def space_out_plans(self, kind="fiber"):
        """Space out (2.8.8): tilt plans that come too close, fibers ticked."""
        from .spacing_dialog import SpacingDialog

        if self.engine.plan_atlas() is None:
            self.message("Spacing plans out needs a volume atlas.", "warn")
            return
        self.engine.flush_plan_edits()
        dialog = self.spacing_dialog = SpacingDialog(self, self.engine, kind)
        dialog.exec()
        self.spacing_dialog = None
        self.refresh()

    def _name_undo_steps(self):
        history = self.engine.undo_history
        pending = bool(self.engine.plan_previews)
        _kind, label = self.engine.next_undo()
        self.undo_button.setEnabled(pending or label is not None)
        self.undo_button.setToolTip("Undo {} ({}); repeat for earlier actions".format(
            "plan edit" if pending else label or "(nothing to undo)",
            QKeySequence("Ctrl+Z").toString(QKeySequence.SequenceFormat.NativeText)))
        _kind, redo_label = self.engine.next_redo()
        self.redo_button.setEnabled(redo_label is not None and not pending)
        self.redo_button.setToolTip("Redo {} ({})".format(
            redo_label or "(nothing to redo)",
            QKeySequence("Ctrl+Shift+Z").toString(QKeySequence.SequenceFormat.NativeText)))
        for menu_item, label, verb in ((self.undo_step_item, history.undo_label(), "Undo"),
                                       (self.redo_step_item, history.redo_label(), "Redo")):
            menu_item.setText("{} {}".format(verb, label) if label
                              else "{} mapping step".format(verb))
            menu_item.setEnabled(label is not None)

    def _sync_object_tooltips(self):
        """Name each object's mapping status in its tooltip in the Objects list."""
        o = self.engine.object_ctrl
        _records, statuses = self.engine.mapping_overview()
        for index, (widget, name, status) in enumerate(zip(o.obj_list, o.obj_name, statuses)):
            text = "{} · mapping {}".format(name, state.mapping_status_text(status))
            sections = self.engine.object_section_names(index)
            if sections:
                text += " · from {}".format(", ".join(sections))
            if widget.toolTip() != text:
                widget.setToolTip(text)

    def _sync_empty_states(self):
        engine = self.engine
        view = engine.atlas_view
        has_atlas = view.atlas_data is not None or getattr(view, "slice_image_data", None) is not None
        nothing = not has_atlas and engine.image_view.current_img is None
        self.views.setVisible(not nothing)
        self.empty_canvas.setVisible(nothing)
        no_objects = not engine.object_ctrl.obj_list
        self.objects_empty.setVisible(no_objects)
        engine.object_ctrl.outer_frame.setVisible(not no_objects)
        no_layers = not engine.layer_ctrl.layer_list
        self.layers_empty.setVisible(no_layers)
        engine.layer_ctrl.setVisible(not no_layers)
        self.regions_empty.setVisible(view.atlas_data is None)
        view.label_tree.setVisible(view.atlas_data is not None)
        self.regions_in_3d.setVisible(view.atlas_data is not None)

    # ------------------------------------------------------------ messages
    def _wrap_engine_messages(self):
        engine = self.engine
        original = engine.print_message

        def relay(msg, col):
            self._dirty_check_pending = True
            original(msg, col)
            kind = None
            if col == engine.error_message_color:
                kind = "bad"
            elif col == getattr(engine, "reminder_color", None):
                kind = "warn"
            self._show_message(msg, kind)

        self._relaying = False
        engine.print_message = relay
        engine.statusbar.messageChanged.connect(
            lambda text: self._show_message(text, None) if text and not self._relaying else None)

    def _show_message(self, text, kind):
        text = " ".join(str(text).split())
        if text:
            self._log_activity(text, kind)
        self.message_label.setText(text)
        self.message_label.setToolTip(text)
        colour = {"bad": "error", "warn": "warning", "good": "success"}.get(kind)
        from .theme import TOKENS
        self.message_label.setStyleSheet(
            "color: {};".format(TOKENS[self.theme][colour]) if colour else "")

    def message(self, text, kind=None):
        self._relaying = True
        self._show_message(text, kind)
        self._relaying = False

    # ----------------------------------------------------- session messages
    ACTIVITY_LIMIT = 500

    def _log_activity(self, text, kind):
        log = self.__dict__.setdefault("activity", [])
        if log and log[-1][1:] == (kind, text):
            return
        log.append((datetime.now().strftime("%H:%M:%S"), kind, text))
        del log[:-self.ACTIVITY_LIMIT]
        if kind in ("bad", "warn"):
            self._unseen_issues = getattr(self, "_unseen_issues", 0) + 1
        self._sync_activity_button()

    def _sync_activity_button(self):
        count = getattr(self, "_unseen_issues", 0)
        self.activity_button.setText("⚠ {} message{}".format(count, "" if count == 1 else "s"))
        self.activity_button.setVisible(count > 0)

    def activity_text(self):
        labels = {"bad": "Error", "warn": "Warning", "good": "Done", None: "Note"}
        return "\n".join("{}  {:<7}  {}".format(time, labels.get(kind, "Note"), text)
                         for time, kind, text in getattr(self, "activity", []))

    def mapping_history_text(self):
        undo, redo = self.engine.undo_history.labels()
        lines = ["Undo ({}) takes back, newest first:".format(
            QKeySequence("Ctrl+Z").toString(QKeySequence.SequenceFormat.NativeText))]
        lines += ["  {}. {}".format(n, label) for n, label in enumerate(undo, start=1)] or \
            ["  nothing"]
        lines += ["", "Redo mapping step brings back, next first:"]
        lines += ["  {}. {}".format(n, label) for n, label in enumerate(redo, start=1)] or \
            ["  nothing"]
        points, _redo_points = self.engine.point_history.labels()
        lines += ["", "Before these, Undo first takes back the {} probe, cell and contour "
                  "point edit{} made since the last of them.".format(
                      len(points), "" if len(points) == 1 else "s")]
        lines += ["", "These steps are Map, Update or Remove mapping, Make parts, Build, "
                  "Delete and plan edits. Use the top Undo button or Ctrl/Cmd+Z "
                  "repeatedly; Ctrl/Cmd+Shift+Z redoes. Point edits are kept apart (up to "
                  "200), so they never push these steps out. Opening or removing a section, "
                  "loading an image or opening a project clears this history (a message "
                  "says so); at most 10 steps are kept."]
        return "\n".join(lines)

    def show_mapping_history(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Mapping history")
        dialog.resize(560, 360)
        layout = QVBoxLayout(dialog)
        view = QPlainTextEdit(self.mapping_history_text())
        view.setReadOnly(True)
        layout.addWidget(view)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.exec()

    def show_activity(self):
        """The session's messages, copyable; warnings are no longer counted."""
        dialog = QDialog(self)
        dialog.setWindowTitle("Messages of this session")
        dialog.resize(760, 420)
        layout = QVBoxLayout(dialog)
        view = QPlainTextEdit(self.activity_text())
        view.setReadOnly(True)
        view.moveCursor(QTextCursor.MoveOperation.End)
        layout.addWidget(view)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        copy = buttons.addButton("Copy all", QDialogButtonBox.ButtonRole.ActionRole)
        copy.clicked.connect(lambda: QApplication.clipboard().setText(view.toPlainText()))
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        self._unseen_issues = 0
        self._sync_activity_button()
        dialog.exec()

    # ---------------------------------------------------------- navigation
    def go_to(self, step):
        self.stack.setCurrentWidget(self.panels[step])
        self.rail_buttons[step].setChecked(True)
        self.panels[step].refresh()
        self.panels[step].apply_gates()
        if step in ("annotate", "results") and self.inspector_tabs.currentIndex() != 0:
            self.inspector_tabs.setCurrentIndex(0)

    def set_view(self, key):
        engine = self.engine
        has_volume = engine.atlas_view.atlas_data is not None
        has_slice = engine.current_atlas == "slice"
        has_image = engine.image_view.current_img is not None
        if key == "compare":
            if has_slice:
                engine.show_slice_and_histology()
            elif has_volume and has_image:
                engine.show_2_windows()
            elif has_image:
                engine.show_only_image_window()
            elif has_volume:
                self.set_view("atlas")
                return
        elif key == "atlas":
            if not has_volume:
                self.message("Load a volume atlas to show it.", "warn")
            else:
                {"coronal": engine.show_only_coronal_window,
                 "sagittal": engine.show_only_sagital_window,
                 "horizontal": engine.show_only_horizontal_window}.get(
                    engine.atlas_display, engine.show_only_coronal_window)()
        elif key == "section":
            if not has_image:
                self.message("Load a section to show it.", "warn")
            else:
                engine.show_only_image_window()
        elif key == "3d":
            if not has_volume:
                self.message("Load a volume atlas to show it in 3D.", "warn")
            else:
                engine.show_only_3d_window()
        elif key == "multi":
            if not has_volume:
                self.message("Load a volume atlas to show several planes.", "warn")
            else:
                engine.show_4_windows()
        self._balance_views()
        QTimer.singleShot(0, self._balance_views)
        self._sync_view_buttons()

    def _visible_views(self):
        """Which frames of the view splitter are shown, as a tuple of bools."""
        splitter = self.engine.splitter_3
        shown = []
        for index in range(splitter.count()):
            widget = splitter.widget(index)
            if isinstance(widget, QSplitter):
                visible = any(widget.widget(i).isVisibleTo(splitter)
                              for i in range(widget.count()))
            else:
                visible = widget.isVisibleTo(splitter)
            shown.append(visible)
        return tuple(shown)

    def _balance_views(self):
        """Give the visible view frames equal widths."""
        splitter = self.engine.splitter_3
        shown = self._visible_views()
        total = max(sum(shown), 1)
        width = max(splitter.width(), 600)
        splitter.setSizes([int(width * w / total) for w in shown])
        self._balanced_views = shown

    def _balance_if_views_changed(self):
        # The engine switches layouts itself (loading a section or an atlas
        # shows atlas and section together); a frame shown again would keep
        # the sliver it had while hidden. Widths the user drags stay put
        # until the set of visible frames changes. The splitter ignores sizes
        # for a frame shown in the same pass, so balance once it is laid out.
        shown = self._visible_views()
        if shown != getattr(self, "_balanced_views", None):
            self._balanced_views = shown
            QTimer.singleShot(0, self._balance_views)

    def _sync_view_buttons(self):
        layout = self.engine.current_layout
        key = {"volume-histology": "compare", "slice-histology": "compare",
               "coronal": "atlas", "sagittal": "atlas", "horizontal": "atlas",
               "slice": "atlas", "image": "section", "3d": "3d",
               "four-atlas-windows": "multi", "volume-3d-histology": "multi"}.get(layout)
        for name, view_button in self.view_buttons.items():
            view_button.setChecked(name == key)

    def toggle_tool(self, key):
        action = self.engine.tool_box.checkable_btn_dict["{}_btn".format(key)]
        action.trigger()
        self.refresh()

    def clear_tools(self):
        engine = self.engine
        for key in engine.tool_box.toolbox_btn_keys:
            action = engine.tool_box.checkable_btn_dict[key]
            if action.isChecked():
                action.trigger()
        self.refresh()

    # ------------------------------------------------------------ commands
    def run(self, command_id):
        reason = self.registry.run(command_id)
        self._dirty_check_pending = True
        if reason:
            self.message(reason, "warn")
        self.refresh()

    # Availability checks: None when possible, otherwise the reason.
    def needs_image(self):
        return None if self.engine.image_view.current_img is not None else "Load a section first."

    def needs_volume(self):
        return (None if self.engine.atlas_view.atlas_data is not None
                else "Load a volume atlas first.")

    def needs_both(self):
        if self.needs_volume() and self.needs_image():
            return "Load a volume atlas and a section first."
        return self.needs_volume() or self.needs_image()

    def needs_atlas_and_image(self):
        """Manual landmarks and warping also work on a calibrated slice atlas."""
        view = self.engine.atlas_view
        no_atlas = view.atlas_data is None and getattr(view, "slice_image_data", None) is None
        if no_atlas and self.needs_image():
            return "Load an atlas and a section first."
        return "Load an atlas first." if no_atlas else self.needs_image()

    def command_reason(self, command_id):
        """A check for StepPanel.gate that follows a registered command."""
        return lambda: self.registry.get(command_id).reason_unavailable()

    def needs_either(self):
        if self.needs_volume() and self.needs_image():
            return "Load a volume atlas or a section first."
        return None

    def _register_commands(self):
        engine = self.engine
        add = self.registry.add
        needs_both = self.needs_both

        add(Command("atlas.load", "Load atlas…", engine.actionAtlas.trigger, "Project",
                    ("open atlas", "volume atlas"), "Ctrl+Shift+A"))
        add(Command("section.load", "Add sections…", self.add_sections,
                    "Project", ("load image", "open image", "histology", "add section",
                                "several sections"), "Ctrl+Shift+I"))
        add(Command("section.load_one", "Add one section…", engine.actionSingle_Image.trigger,
                    "Project", ("load image", "single image")))
        add(Command("project.new", "New project", self.new_project, "Project",
                    ("start again", "empty project", "clear everything", "close project"),
                    "Ctrl+N"))
        add(Command("project.new_window", "New window", self.open_new_window, "Project",
                    ("another project", "another atlas", "second window"), "Ctrl+Shift+N"))
        # Without an atlas these ask for one first (the start screen offers them).
        add(Command("probe.plan", "Plan a probe on the atlas", self.start_probe_plan,
                    "Annotate", ("probe planning", "plan track", "neuropixels", "surgery",
                                 "trajectory")))
        add(Command("fiber.plan", "Plan an optical fiber on the atlas",
                    lambda: self.start_probe_plan("fiber"), "Annotate",
                    ("fiber planning", "optogenetics", "photometry", "surgery")))
        add(Command("prism.plan", "Plan a microprism on the atlas",
                    lambda: self.start_probe_plan("prism"), "Annotate",
                    ("prism planning", "two-photon", "imaging", "surgery")))
        add(Command("plan.space", "Space out plans that come too close…",
                    self.space_out_plans, "Annotate",
                    ("collision", "clearance", "ferrules touch", "auto plan", "tilt",
                     "fibers too close")))
        add(Command("project.open", "Open project…", self.open_project, "Project",
                    ("load project",), "Ctrl+O"))
        add(Command("cohort.new", "New cohort from a session list…", self.open_cohort,
                    "Project", ("cohort", "many projects", "sessions", "combined report",
                                "all probes", "probe placement report", "aggregate")))
        add(Command("cohort.projects", "New cohort from projects…",
                    lambda: self.open_cohort("projects"), "Project",
                    ("cohort", "many projects", "combined report")))
        add(Command("cohort.open", "Open cohort…", lambda: self.open_cohort("file"),
                    "Project", ("cohort", "saved cohort", "dmapcohort")))
        add(Command("project.save", "Save project", self.save_project, "Project",
                    ("save",), "Ctrl+S"))
        add(Command("project.save_as", "Save project as…", self.save_project_as, "Project",
                    ("save as", "save a copy", "new file"), "Ctrl+Shift+S"))
        add(Command("project.save_portable", "Save portable copy…",
                    lambda: self.save_project(portable=True), "Project",
                    ("portable project",)))
        add(Command("edit.history", "Mapping history…", self.show_mapping_history, "Edit",
                    ("undo history", "what will be undone", "steps")))
        add(Command("session.messages", "Messages of this session", self.show_activity,
                    "Help", ("log", "warnings", "errors", "activity")))
        add(Command("section.previous", "Open the previous section",
                    lambda: self.section_bar.step(-1), "Section",
                    ("previous section", "section before"), "Ctrl+PgUp"))
        add(Command("section.next", "Open the next section",
                    lambda: self.section_bar.step(1), "Section",
                    ("next section", "section after"), "Ctrl+PgDown"))
        add(Command("section.channels", "Choose registration channels",
                    lambda: self.go_to("section"), "Section",
                    ("registration channels", "dapi", "registration input")))
        add(Command("match.find", "Find atlas section",
                    lambda: engine.suggest_atlas_section(
                        plane=self.panels["match"].chosen_plane()), "Match",
                    ("suggest atlas section", "automatic matching"), available=needs_both))
        add(Command("register.suggest", "Suggest landmarks",
                    engine.propose_registration_landmarks, "Register",
                    ("propose landmarks", "automatic landmarks", "triangulation"),
                    available=needs_both))
        add(Command("register.add_points", "Add or move landmark points",
                    lambda: self.toggle_tool("triang"), "Register",
                    ("triangulation", "landmark tool"), "P"))
        # One availability for the button, the palette and any other route
        # (review F6 of 2.6.0): three pairs and the ticked checklist.
        add(Command("register.review", "Mark review complete", engine.mark_registration_reviewed,
                    "Register", ("review", "confirm registration"),
                    available=self.panels["register"].needs_review_checks))
        add(Command("register.delete_pair", "Delete selected landmark pair",
                    self.panels["register"].delete_selected, "Register",
                    ("remove landmark",), "Delete"))
        add(Command("register.preview_to_atlas", "Preview section on atlas",
                    engine.tool_box.toa_btn.trigger, "Register",
                    ("transform to atlas", "warp", "overlay"), available=needs_both))
        add(Command("register.preview_to_section", "Preview atlas on section",
                    engine.tool_box.toh_btn.trigger, "Register",
                    ("transform to histology", "warp"), available=needs_both))
        add(Command("annotate.map", "Map annotations to atlas", engine.tool_box.check_btn.trigger,
                    "Annotate", ("accept and transfer", "transfer", "map"),
                    available=lambda: None if engine.h2a_transferred else
                    "Preview the section on the atlas first (Register step)."))
        annotate = self.panels["annotate"]
        add(Command("annotate.update_mapping", "Update mapping",
                    lambda: (self.go_to("annotate"), annotate.update_selected()), "Annotate",
                    ("remap", "map again", "out of date"),
                    available=annotate._needs_mapped_selection))
        add(Command("annotate.edit_marks", "Edit mapped marks",
                    lambda: (self.go_to("annotate"), annotate.edit_selected()), "Annotate",
                    ("edit marks",), available=annotate._needs_mapped_selection))
        add(Command("annotate.remove_mapping", "Remove mapping",
                    lambda: (self.go_to("annotate"), annotate.remove_selected()), "Annotate",
                    ("unmap", "delete mapping", "remove mapped marks"),
                    available=annotate._needs_mapped_selection))
        add(Command("annotate.parts", "Make parts from atlas marks",
                    engine.object_ctrl.add_object_btn.click, "Annotate",
                    ("add piece", "pieces", "add object")))
        probes = self.panels["annotate"].probes
        add(Command("probe.new", "New probe", lambda: (self.go_to("annotate"), probes.new_probe()),
                    "Probes", ("add probe", "probe track")))
        add(Command("probe.mark", "Mark probe track", lambda: (self.go_to("annotate"),
                                                               probes.toggle_marking()),
                    "Probes", ("probe marker", "probe tool")))
        add(Command("probe.add_section", "Map this section to the probe",
                    lambda: (self.go_to("annotate"), probes.add_section()), "Probes",
                    ("add this section", "make probe piece", "add piece", "transfer probe")))
        add(Command("annotate.build_probe", "Build 3D probe",
                    lambda: (self.go_to("annotate"), probes.build_probe()), "Probes",
                    ("merge probe", "merge")))
        implants = self.panels["annotate"].implants
        add(Command("implant.add", "Add implant (fiber, microprism, probe)…",
                    lambda: (self.go_to("annotate"), implants.add_implant()), "Implants",
                    ("optical fiber", "microprism", "prism", "cannula", "implant")))
        add(Command("implant.draw", "Draw implant outline",
                    lambda: (self.go_to("annotate"), implants.draw.click()), "Implants",
                    ("outline", "fiber track", "prism footprint")))
        add(Command("implant.map", "Map implant outline on this section",
                    lambda: (self.go_to("annotate"), implants.map_section()), "Implants",
                    ("map fiber", "map prism"), available=self.needs_both))
        add(Command("implant.build", "Build implant",
                    lambda: (self.go_to("annotate"), implants.build()), "Implants",
                    ("fiber tip", "prism bottom", "fit implant")))
        add(Command("implant.export", "Export implant table…", implants.export_table,
                    "Implants", ("implant csv", "fiber csv", "prism csv")))
        add(Command("results.export_all", "Export all results…",
                    lambda: (self.go_to("results"), self.panels["results"].export_all()),
                    "Results", ("export everything", "export project", "save results"),
                    available=self.panels["results"]._needs_anything))
        add(Command("annotate.unmerge", "Edit parts (unmerge)", engine.object_ctrl.unmerge_btn.click,
                    "Annotate", ("unmerge", "split object")))
        add(Command("tool.measure", "Measure", lambda: self.toggle_tool("ruler"), "Tools",
                    ("ruler", "distance"), "M"))
        add(Command("tool.none", "Select (no tool)", self.clear_tools, "Tools",
                    ("pointer", "cancel tool"), "V"))
        add(Command("edit.undo", "Undo", engine.actionUndo.trigger, "Edit", (), "Ctrl+Z"))
        add(Command("edit.redo", "Redo", engine.actionRedo.trigger, "Edit", (), "Ctrl+Shift+Z"))
        add(Command("edit.undo_step", "Undo mapping step", engine.undo_mapping_step, "Edit",
                    ("undo map", "undo build", "undo parts"), "Ctrl+Alt+Z",
                    available=lambda: None if engine.undo_history.undo_label()
                    else "Nothing to undo: Map, Update mapping, Make parts and Build are "
                         "undoable."))
        add(Command("edit.redo_step", "Redo mapping step", engine.redo_mapping_step, "Edit",
                    ("redo map", "redo build"), "Ctrl+Alt+Shift+Z",
                    available=lambda: None if engine.undo_history.redo_label()
                    else "Nothing to redo."))
        add(Command("palette", "Search commands", self.open_palette, "Help", ("command palette",),
                    "Ctrl+K"))
        add(Command("view.theme", "Switch light / dark theme", self.toggle_theme, "View",
                    ("dark mode", "light mode")))
        add(Command("view.boundaries", "Show / hide region boundaries", self.toggle_boundaries,
                    "View", ("outlines", "borders", "structures", "contours on atlas"), "B",
                    available=self.needs_volume))
        add(Command("help.manual", "Open the user manual", self.open_manual, "Help", ("docs",)))
        add(Command("help.shortcuts", "Keyboard shortcuts", self.show_shortcuts, "Help", ()))
        add(Command("help.about", "About DriftlessMap", engine.actionAbout_HERBS.trigger, "Help"))
        add(Command("help.classic", "Open the classic interface", self.open_classic, "Help",
                    ("1.x interface", "stable interface", "old interface")))
        for number, (key, title, _panel) in enumerate(STEPS, start=1):
            add(Command("step." + key, "Go to {}".format(title), lambda k=key: self.go_to(k),
                        "Steps", (title.lower(),), str(number)))
        for key, title, tip in VIEWS:
            add(Command("view." + key, "{} view".format(title), lambda k=key: self.set_view(k),
                        "View", (tip.lower(),)))
        add(Command("view.task_column", "Show or hide the steps (left)",
                    lambda: self.toggle_task_item.toggle(), "View",
                    ("left panel", "step panel", "sidebar", "hide steps", "show steps")))
        add(Command("view.inspector", "Show or hide objects, layers and regions (right)",
                    lambda: self.toggle_inspector_item.toggle(), "View",
                    ("right panel", "inspector", "sidebar", "hide objects", "show objects")))
        add(Command("view.focus", "Focus on images (hide side panels)", self.toggle_focus,
                    "View", ("full screen", "hide panels", "maximise", "maximize", "sidebars"),
                    "Ctrl+Shift+F"))

        # Every 1.x menu command stays reachable, under its 1.x name.
        seen = {id(engine.actionSingle_Image), id(engine.actionAtlas)}
        for action in engine.findChildren(QAction):
            text = action.text().replace("&", "").strip()
            if not text or action.isSeparator() or action.menu() is not None or id(action) in seen:
                continue
            if action.property("classic_only"):
                continue
            seen.add(id(action))
            self.registry.add(Command("legacy.{}".format(action.objectName() or id(action)),
                                      text.rstrip("."), action.trigger, "1.x menu",
                                      (text.lower(),)))

    def _build_menus(self):
        bar = self.menuBar()

        def item(menu, command_id, text=None):
            command = self.registry.get(command_id)
            action = menu.addAction(text or command.name)
            action.triggered.connect(lambda: self.run(command_id))
            return action

        file_menu = bar.addMenu("&File")
        item(file_menu, "project.new")
        item(file_menu, "project.new_window")
        for command_id in ("project.open", "atlas.load", "section.load"):
            item(file_menu, command_id)
        file_menu.addSeparator()
        item(file_menu, "cohort.new")
        item(file_menu, "cohort.projects")
        item(file_menu, "cohort.open")
        file_menu.addSeparator()
        item(file_menu, "project.save")
        item(file_menu, "project.save_as")
        item(file_menu, "project.save_portable")
        file_menu.addSeparator()
        export = file_menu.addMenu("Export")
        for text, action in (("Selected object…", self.engine.actionSave_Current),
                             ("All probes…", self.engine.actionSave_Probes),
                             ("All cells…", self.engine.actionSave_Cells),
                             ("All expression…", self.engine.actionSave_Virus),
                             ("All contours…", self.engine.actionSave_Contours),
                             ("All drawings…", self.engine.actionSave_Drawings),
                             ("Current layer…", self.engine.actionCurrent_Layer),
                             ("All layers…", self.engine.actionAll_Layer),
                             ("Landmarks…", self.engine.actionSave_Triangulation_Points),
                             ("Probe settings…", self.engine.actionSave_Probe_Setting)):
            export.addAction(text, action.trigger)
        imports = file_menu.addMenu("Import")
        for text, action in (("Objects…", self.engine.actionLoad_Objects),
                             ("Layers…", self.engine.actionLoad_Layers),
                             ("External cell points…", self.engine.actionExternal_Cells),
                             ("Landmarks…", self.engine.actionLoad_Triangulation_Points),
                             ("Probe settings…", self.engine.actionLoad_Probe_Setting)):
            imports.addAction(text, action.trigger)
        file_menu.addSeparator()
        quit_action = file_menu.addAction("Quit")
        quit_action.setMenuRole(QAction.MenuRole.QuitRole)
        quit_action.triggered.connect(self.close)

        edit_menu = bar.addMenu("&Edit")
        item(edit_menu, "edit.undo")
        item(edit_menu, "edit.redo")
        edit_menu.addSeparator()
        self.undo_step_item = item(edit_menu, "edit.undo_step")
        self.redo_step_item = item(edit_menu, "edit.redo_step")
        item(edit_menu, "edit.history")
        edit_menu.aboutToShow.connect(self._name_undo_steps)

        view_menu = bar.addMenu("&View")
        for key, _title, _tip in VIEWS:
            item(view_menu, "view." + key)
        view_menu.addSeparator()
        self.boundaries_item = item(view_menu, "view.boundaries", "Show region boundaries")
        self.boundaries_item.setCheckable(True)
        boundary_button = self.engine.atlas_view.show_boundary_btn
        boundary_button.toggled.connect(self.boundaries_item.setChecked)
        self.boundaries_item.setChecked(boundary_button.isChecked())
        # Without an atlas the command does nothing; keep the tick truthful.
        self.boundaries_item.triggered.connect(
            lambda: self.boundaries_item.setChecked(boundary_button.isChecked()))
        item(view_menu, "view.theme")
        view_menu.addSeparator()
        self.focus_item = item(view_menu, "view.focus")
        self.focus_item.setCheckable(True)
        toggle_task = view_menu.addAction("Show task column")
        toggle_task.setCheckable(True)
        toggle_task.setChecked(True)
        toggle_task.toggled.connect(self.task_column.setVisible)
        toggle_task.toggled.connect(lambda _shown: self._sync_focus())
        toggle_inspector = view_menu.addAction("Show objects and layers")
        toggle_inspector.setCheckable(True)
        toggle_inspector.setChecked(True)
        toggle_inspector.toggled.connect(self.inspector_column.setVisible)
        toggle_inspector.toggled.connect(lambda _shown: self._sync_focus())
        toggle_inspector.toggled.connect(self._inspector_toggled)
        self.toggle_task_item, self.toggle_inspector_item = toggle_task, toggle_inspector

        help_menu = bar.addMenu("&Help")
        item(help_menu, "palette")
        item(help_menu, "help.shortcuts")
        item(help_menu, "help.manual")
        help_menu.addSeparator()
        item(help_menu, "help.classic")
        about = item(help_menu, "help.about")
        about.setMenuRole(QAction.MenuRole.AboutRole)

    def _build_shortcuts(self):
        self._shortcuts = []
        for command in self.registry.all():
            if not command.shortcut:
                continue
            shortcut = QShortcut(QKeySequence(command.shortcut), self)
            shortcut.setContext(Qt.ShortcutContext.WindowShortcut)
            single_key = len(command.shortcut) == 1 or command.shortcut == "Delete"
            shortcut.activated.connect(
                lambda c=command.id, s=single_key: self._shortcut(c, s))
            self._shortcuts.append(shortcut)
        backspace = QShortcut(QKeySequence("Backspace"), self)
        backspace.activated.connect(lambda: self._shortcut("register.delete_pair", True))
        escape = QShortcut(QKeySequence("Escape"), self)
        escape.activated.connect(self.clear_tools)
        self._shortcuts += [backspace, escape]

    def _shortcut(self, command_id, single_key):
        # Single keys never fire while text or numbers are being edited.
        if single_key and isinstance(QApplication.focusWidget(),
                                     (QLineEdit, QAbstractSpinBox, QTextEdit, QPlainTextEdit)):
            return
        if command_id == "register.delete_pair" and self.stack.currentWidget() is not \
                self.panels["register"]:
            return
        self.run(command_id)

    # ----------------------------------------------------------- files
    def open_project(self):
        if not self.confirm_discard("open another project"):
            return
        self.engine.load_project_called()

    def open_cohort(self, start="list"):
        """A Cohort window (its own window; the open project is not touched),
        starting from a session list, project files or a saved cohort."""
        from .cohort_window import CohortWindow
        window = CohortWindow(self, self.theme)
        self.cohort_windows = [w for w in getattr(self, "cohort_windows", [])
                               if w.isVisible()] + [window]
        window.show()
        {"projects": window.add_projects, "file": window.open_cohort_file}.get(
            start, window.add_list)()
        return window

    def open_project_path(self, path):
        """Open the project at ``path`` (a new window started with ``--open``)."""
        if not self.confirm_discard("open another project"):
            return
        self.engine.open_project_file(str(path))
        self.refresh()

    # ------------------------------------------------- where the user left off
    def leave_state(self):
        """Where the user is working, saved with the project (see :meth:`resume`)."""
        step = next((key for key, panel in self.panels.items()
                     if panel is self.stack.currentWidget()), "project")
        view = next((key for key, b in self.view_buttons.items() if b.isChecked()), "compare")
        return {"interface": "v2", "step": step, "view": view,
                "implants": self.panels["annotate"].implants.leave_state()}

    def resume(self, state):
        """After a project is opened, return to the step, view and work in progress."""
        state = state if isinstance(state, dict) else {}
        self.clear_tools()
        step = state.get("step") if state.get("step") in self.panels else "project"
        view = state.get("view") if state.get("view") in self.view_buttons else "compare"
        self.set_view(view)
        self.go_to(step)
        self.panels["annotate"].implants.resume(state.get("implants"))
        self.mark_saved()
        self.refresh()
        if state:
            self.message("Opened where you left off.", "good")

    def save_project(self, portable=False):
        """Save to the open project's file (asking only for a new project);
        a portable project is written as a copy."""
        if portable:
            self.engine.save_project_called(portable=True, as_copy=True)
            return
        path = self.engine.current_project_path
        if path and os.path.isdir(os.path.dirname(os.path.abspath(path))):
            saved = self.engine.save_project_called(path=path)
        else:
            saved = self.engine.save_project_called()
        if saved:
            self.mark_saved()   # the engine's message names any notes

    def save_project_as(self):
        if self.engine.save_project_called():
            self.mark_saved()

    def _digest(self):
        return state.scientific_digest(self.engine)

    def eventFilter(self, watched, event):
        # This filter sees every event of the application, so it stays cheap.
        # Do not rescan microscopy rasters on idle timer ticks. User edits
        # request one check at the next refresh; close/open always check in
        # full, including edits performed by scripts or late worker results.
        kind = event.type()
        if kind in PRESS_EVENTS and respond.seen(event):
            return True  # pressed while an action held the window
        if kind in EDIT_EVENTS:
            self._dirty_check_pending = True
        elif kind == QEvent.Type.Show and watched.isWidgetType() and watched.isWindow():
            self._theme_window(watched)
            if respond.running and watched.isModal():
                respond.window_shown()
        return False

    def _theme_window(self, window):
        """Give a separate window (a dialog, menu or tooltip) the current theme.

        The theme is set on this window, not on the application: an
        application stylesheet restyles every widget of the program, hidden
        ones included, which made switching themes slow. Windows parented to
        this one inherit the theme; others receive it when they are shown.
        """
        if window is self:
            return
        parent = window.parentWidget()
        while parent is not None:
            if parent is self:
                return
            parent = parent.parentWidget()
        if window.property("v2_theme") != self.theme:
            window.setProperty("v2_theme", self.theme)
            window.setStyleSheet(stylesheet(self.theme))

    def mark_saved(self):
        try:
            self._saved_digest = self._digest()
            self._dirty_status = False
            self._dirty_check_pending = False
        except Exception:
            self._saved_digest = None
            self._dirty_status = True
            self._dirty_check_pending = False

    def is_dirty(self):
        if getattr(self.engine, "_project_recovery", None) is not None:
            return True
        try:
            return self._digest() != self._saved_digest
        except Exception:
            # A failed check cannot establish that work is saved.
            return True

    def confirm_discard(self, action):
        if not self.is_dirty():
            return True
        reply = QMessageBox.question(
            self, "Unsaved changes",
            "The current work has unsaved changes. Save them before you {}?".format(action),
            QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel, QMessageBox.StandardButton.Save)
        if reply == QMessageBox.StandardButton.Cancel:
            return False
        if reply == QMessageBox.StandardButton.Save:
            if not self.engine.save_project_called():
                return False
            self.mark_saved()
        return True

    def closeEvent(self, event):
        if not self.confirm_discard("close DriftlessMap"):
            event.ignore()
            return
        self._timer.stop()
        QApplication.instance().removeEventFilter(self)
        event.accept()

    # ------------------------------------------------------------- helpers
    def download_allen_atlas(self):
        from .allen_download_dialog import AllenDownloadDialog

        dialog = AllenDownloadDialog(self)
        dialog.exec()
        if dialog.continue_process and dialog.process_finished:
            self.engine._open_downloaded_atlas(dialog)
            self.set_view("compare")

    def download_rat_atlas(self, key):
        from ..rat_atlases import RAT_ATLASES
        from .rat_download_dialog import RatAtlasDownloadDialog

        dialog = RatAtlasDownloadDialog(RAT_ATLASES[key], self)
        dialog.exec()
        if dialog.continue_process and dialog.process_finished:
            self.engine._open_downloaded_atlas(dialog)
            self.set_view("compare")

    def add_sections(self):
        """Add one or more image files as sections, in natural name order."""
        from .. import file_dialogs
        from ..image_reader import HISTOLOGY_IMAGE_FILTER

        engine = self.engine
        paths, _ = file_dialogs.get_open_file_names(
            self, "Add sections (choose one or more images)",
            engine.current_img_path or engine.home_path, HISTOLOGY_IMAGE_FILTER)
        if not paths:
            return
        pages = False
        if any(os.path.splitext(p)[1].lower() in (".tif", ".tiff") for p in paths):
            box = QMessageBox(self)
            box.setWindowTitle("Add sections")
            box.setText("A TIFF with several pages: add each page as its own section?")
            box.setInformativeText("Each page then has its own landmarks, review and "
                                   "mappings. Otherwise the file is one section and you "
                                   "choose the page in the Section step.")
            each = box.addButton("Each page a section", QMessageBox.ButtonRole.AcceptRole)
            box.addButton("One section per file", QMessageBox.ButtonRole.RejectRole)
            box.exec()
            pages = box.clickedButton() is each
        # Progress for the batch, with a safe stop between sections (review F7).
        progress = QProgressDialog("Adding sections…", "Stop after this section", 0,
                                   len(paths), self)
        progress.setWindowTitle("Add sections")
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(400)
        progress.setAutoClose(False)
        progress.setAutoReset(False)
        self.add_sections_progress = progress

        def report(done, total, name):
            if progress.wasCanceled():
                return False
            progress.setMaximum(total)
            progress.setValue(done)
            progress.setLabelText("Adding section {} of {}: {}".format(done + 1, total, name))
            QApplication.processEvents()
            return not progress.wasCanceled()

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            engine.add_sections(paths, pages_as_sections=pages, progress=report)
        finally:
            QApplication.restoreOverrideCursor()
            progress.close()
            progress.deleteLater()
            self.add_sections_progress = None
        self.refresh()

    def new_project(self):
        """Start an empty project in this window, keeping the atlas if the
        user chooses (it is not read again)."""
        engine = self.engine
        if engine.image_view.current_img is None and not engine.can_keep_atlas() \
                and not self.is_dirty():
            self.message("This is already a new, empty project.")
            return
        if not self.confirm_discard("start a new project"):
            return
        keep = False
        if engine.can_keep_atlas():
            box = QMessageBox(self)
            box.setWindowTitle("New project")
            box.setIcon(QMessageBox.Icon.Question)
            box.setText("Start a new project with the same atlas?")
            box.setInformativeText(
                "Every section, landmark, mark, object, layer, implant and probe of the "
                "current project is closed. Keeping the atlas saves loading it again.")
            keep_button = box.addButton("Keep the atlas", QMessageBox.ButtonRole.AcceptRole)
            box.addButton("Close the atlas too", QMessageBox.ButtonRole.DestructiveRole)
            cancel = box.addButton(QMessageBox.StandardButton.Cancel)
            box.setDefaultButton(keep_button)
            self.new_project_box = box
            box.exec()
            self.new_project_box = None
            if box.clickedButton() is cancel or box.clickedButton() is None:
                return
            keep = box.clickedButton() is keep_button
        if engine.start_new_project(keep_atlas=keep):
            self.clear_tools()
            self.go_to("project")
            self.set_view("compare" if keep else "atlas")
            self.mark_saved()
            self.refresh()
            self.message("New project{}. Add sections to start; Save asks where to save "
                         "it.".format(" with the same atlas" if keep else ""), "good")
        else:
            self.message("A new project could not be started; the current project is "
                         "unchanged.", "bad")
        QTimer.singleShot(0, self._balance_views)

    def open_new_window(self):
        """Start another 2.0 window (an empty document) in its own process."""
        if start_interface("preview"):
            self.message("Opening a new DriftlessMap window.")
        else:
            self.message("A new window could not be started.", "bad")

    def open_classic(self):
        """Start the classic interface in its own process and window."""
        if start_interface("classic"):
            self.message("Opening the classic interface in a new window.")
        else:
            self.message("The classic interface could not be started.", "bad")

    # A narrow window cannot fit the task column, the views and the objects and
    # layers column side by side: the last folds away below this width.
    COMPACT_WIDTH = 1360

    # Narrower still, the step list shows only the step numbers.
    COMPACT_RAIL_WIDTH = 1200

    def set_rail_compact(self, compact):
        """The step list as numbers only (titles and status in the tooltips)."""
        self.rail.setFixedWidth(56 if compact else 158)
        for widget in self._rail_extras + list(self.rail_status.values()):
            widget.setVisible(not compact)
        for key, rail_button in self.rail_buttons.items():
            number, title = self._step_titles[key]
            rail_button.setText(str(number) if compact else "{}  {}".format(number, title))
        self._rail_compact = compact
        # Narrow: the side-column buttons give their room to the view names.
        self.task_toggle.setText("◧" if compact else "Steps")
        self.inspector_toggle.setText("◨" if compact else "Objects")
        for gap, width in zip(self._header_gaps, (10, 16)):
            gap.changeSize(2 if compact else width, 0)
        side = 4 if compact else 10
        self._header_layout.setContentsMargins(side, 6, side, 6)
        self._header_layout.invalidate()
        self._sync_rail_tooltips()

    def _sync_rail_tooltips(self):
        compact = getattr(self, "_rail_compact", False)
        for key, rail_button in self.rail_buttons.items():
            number, title = self._step_titles[key]
            status = self.rail_status[key].text()
            rail_button.setToolTip("{} (shortcut {}){}".format(
                title, number, ": " + status if compact and status else ""))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "rail"):
            compact_rail = self.width() < self.COMPACT_RAIL_WIDTH
            if compact_rail != getattr(self, "_rail_compact", False):
                self.set_rail_compact(compact_rail)
        item = getattr(self, "toggle_inspector_item", None)
        if item is None:
            return
        compact = self.width() < self.COMPACT_WIDTH
        if compact == getattr(self, "_compact", False):
            return
        self._compact = compact
        if compact and item.isChecked():
            item.setChecked(False)
            self._inspector_auto_hidden = True
            self.message("The window is narrow, so objects and layers are hidden; the "
                         "Objects button (top right) shows them.")
        elif not compact and getattr(self, "_inspector_auto_hidden", False):
            item.setChecked(True)

    def _inspector_toggled(self, shown):
        # Shown or hidden by hand (or shown again when wide): no longer folded away.
        if shown:
            self._inspector_auto_hidden = False

    def is_focused(self):
        """True while both side columns are hidden."""
        return not self.toggle_task_item.isChecked() and \
            not self.toggle_inspector_item.isChecked()

    def toggle_focus(self):
        """Hide both side columns, or show them again."""
        show = self.is_focused()
        self.toggle_task_item.setChecked(show)
        self.toggle_inspector_item.setChecked(show)
        if not show:
            self.message("Side panels hidden. {} or Focus (top right) brings them "
                         "back.".format(QKeySequence("Ctrl+Shift+F").toString(
                             QKeySequence.SequenceFormat.NativeText)), None)
        # The canvas width changes once the columns are laid out again.
        QTimer.singleShot(0, self._balance_views)

    def _sync_focus(self):
        focused = self.is_focused()
        self.focus_button.setChecked(focused)
        self.focus_item.setChecked(focused)
        self.task_toggle.setChecked(self.toggle_task_item.isChecked())
        self.inspector_toggle.setChecked(self.toggle_inspector_item.isChecked())
        # The canvas width changes once the columns are laid out again.
        QTimer.singleShot(0, self._balance_views)

    def open_palette(self):
        palette = CommandPalette(self.registry, self)
        if palette.exec() and palette.chosen:
            self.run(palette.chosen)

    def open_manual(self):
        here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        manual = os.path.join(here, "MANUAL.md")
        url = QUrl.fromLocalFile(manual) if os.path.exists(manual) else QUrl(
            "https://github.com/mohebi-n-associates/DriftlessMap/blob/main/MANUAL.md")
        QDesktopServices.openUrl(url)

    def show_shortcuts(self):
        lines = ["{:<16} {}".format(c.shortcut, c.name) for c in
                 sorted(self.registry.all(), key=lambda c: c.group) if c.shortcut]
        lines += ["{:<16} {}".format("Escape", "Stop the current tool"),
                  "{:<16} {}".format("Backspace", "Delete selected landmark pair")]
        box = QMessageBox(self)
        box.setWindowTitle("Keyboard shortcuts")
        box.setText("Single-key shortcuts do not fire while you type in a field.")
        box.setDetailedText("\n".join(lines))
        box.setInformativeText("\n".join(lines[:14]))
        box.exec()

    def apply_theme(self, theme):
        self.theme = theme
        self.settings.setValue("theme", theme)
        self.theme_button.setText("Light theme" if theme == "dark" else "Dark theme")
        self.setStyleSheet(stylesheet(theme))
        adopted.restyle(self.engine, theme)
        # Separate windows that already have a theme switch with this one.
        for window in QApplication.topLevelWidgets():
            if window.property("v2_theme") not in (None, theme):
                self._theme_window(window)

    def toggle_theme(self):
        self.apply_theme("light" if self.theme == "dark" else "dark")

    def toggle_boundaries(self, visible=None):
        """Show or hide the region boundaries on the atlas (the 1.x Show Boundary)."""
        button = self.engine.atlas_view.show_boundary_btn
        button.setChecked(not button.isChecked() if visible is None else bool(visible))
        self.engine.vis_atlas_boundary()

    # ------------------------------------------------------------- refresh
    def refresh(self):
        engine = self.engine
        if getattr(engine, "_project_loading", False):
            return
        try:
            statuses = state.step_status(engine)
        except Exception:
            statuses = {}
        for key, label in self.rail_status.items():
            label.setText(statuses.get(key, ""))
        self._sync_rail_tooltips()
        current = self.stack.currentWidget()
        if current is not None:
            current.refresh()
            current.apply_gates()
        self.plane_label.setText(state.plane_summary(engine))
        self._name_undo_steps()
        self.section_bar.refresh()
        self.channel_strip.refresh()
        tool = engine.current_checked_tool
        self.tool_options.setVisible(tool is not None)
        self.tool_label.setText("{} options".format({
            "triang": "Landmark", "loc": "Cell", "magic_wand": "Colour detection",
            "ruler": "Measure", "probe": "Probe", "pencil": "Drawing", "eraser": "Eraser",
            "lasso": "Lasso"}.get(tool, str(tool).capitalize())) if tool else "")
        self._sync_view_buttons()
        self._balance_if_views_changed()
        self._sync_empty_states()
        self._sync_object_tooltips()
        atlas, _ = state.atlas_summary(engine)
        section, _ = state.section_summary(engine)
        self.context_label.setText("{} · {}".format(atlas, section))
        if self._dirty_check_pending:
            self._dirty_status = self.is_dirty()
            self._dirty_check_pending = False
        dirty = self._dirty_status
        self.save_label.setText("Unsaved changes" if dirty else "All changes saved"
                                if engine.current_project_path else "Not saved yet")
        self.save_label.setObjectName("StatusWarn" if dirty else "Muted")
        self.save_label.style().unpolish(self.save_label)
        self.save_label.style().polish(self.save_label)
        name = os.path.basename(engine.current_project_path) if engine.current_project_path \
            else "Untitled"
        self.setWindowTitle("{}{} — {}".format(name, " •" if dirty else "", WINDOW_LABEL))
