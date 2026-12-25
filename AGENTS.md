# DriftlessMap agent guide

- Desktop application for histology registration, atlas mapping, probe
  reconstruction, anatomical annotation, and data export.
- Python package: `driftlessmap`; GUI: PyQt6 + pyqtgraph/OpenGL.
- Supported Python: 3.10-3.14. CZI support currently requires 3.10-3.13.
- OpenCV uses the headless wheel because PyQt6 owns the GUI and Qt plugin
  runtime; do not reintroduce the GUI OpenCV wheel.
- DriftlessMap grew out of HERBS, now a legacy project. `ORIGINS.md` (the
  HERBS legacy note) is the one place describing the connection; HERBS
  developers are credited as acknowledgements, not authors (package metadata,
  `CITATION.cff`, `AUTHOR.txt`, `CONTRIBUTORS.md`, About dialog). Keep the
  HERBS copyright notice in `LICENSE.txt` (MIT condition), and preserve legacy
  HERBS file compatibility and coordinate field names where documented.
- The version lives in `driftlessmap/version.py`. Fixes to a release are 2.0.N, features
  2.N.0; never give V2 work 1.x numbers. Past releases:
  [`AGENTS_HISTORY.md`](AGENTS_HISTORY.md).

## Code map

Everything is under `driftlessmap/`. Before changing an area, read its section in
[`AGENTS_REFERENCE.md`](AGENTS_REFERENCE.md) (search for the module name), then open only
the files the task needs.

| Area | Main modules | Reference section |
|---|---|---|
| Main window, workflow, project payload | `app.py`, `project_io.py`, `project_session.py`, `document_state.py` | App, projects and saved state |
| File format, change detection, input identity | `persistence.py`, `state_digest.py`, `provenance.py` | App, projects and saved state; Persistence contract |
| Undo and redo | `undo_engine.py`, `transactions.py` | Undo |
| Image readers and display | `image_reader.py`, `czi_reader.py`, `image_view.py` | Images, atlases and matching |
| Atlases, section matching | `atlas_loader.py`, `atlas_view.py`, `atlas_matching.py`, `rat_atlases.py`, `region_colors.py` | Images, atlases and matching |
| Registration, review, mapped marks | `registration_input.py`, `registration_review.py`, `auto_registration.py`, `triangulation.py`, `landmarks.py`, `mapping_records.py` | Registration and mapping |
| Fibers, prisms, probes, objects | `implants.py`, `implant_engine.py`, `probe_reconstruction.py`, `probe_csv.py`, `object_control.py` | Implants, probes and objects |
| Multi-section projects | `sections.py`, `section_engine.py` | Sections |
| Planned probes and spacing | `probe_plans.py`, `probe_plan_engine.py`, `plan_service.py`, `probe_hardware.py`, `solid_geometry.py` | Probe planning |
| Comparing projects | `cohort.py`, `cohort_report.py`, `cohort_cli.py`, `v2/cohort_window.py` | Cohorts and reports |
| Default interface | `v2/` (`shell.py`, `state.py`, `commands.py`, `*_panel.py`) | V2 interface |
| Worker threads, dialogs, geometry helpers | `background.py`, `file_dialogs.py`, `layer_geometry.py`, `utils.py` | Shared helpers |
| Menus, builds, workflows | `main_window.ui`, `packaging/`, `.github/workflows/` | Packaging, CI and documents |

Boundaries that hold across the code:

- `v2/shell.V2Window` hosts a hidden `DriftlessMap` as its engine and calls its methods. The
  shell never holds its own copy of scientific state. `--classic` starts the 1.x interface.
- `document_state.DocumentState.objects` is the canonical object state. Keep pose edits in the
  engine (`stage_probe_plan`), never only in the plan editor.
- Wrap new mapping, part or build entry points in `DriftlessMap.undoable(label)`.
- Commit atlas kind, path and fingerprint only through `DriftlessMap._commit_atlas`. Do not
  call `_restore_project_payload` outside loading and recovery.
- Run hashing, large writes and warps through `background.run_in_background`, and never touch
  widgets from that work.
- Display settings never enter the registration input. Cohorts never change a project.
- Planned shank offsets are probe-frame x (across) and y (face normal); never swap them for a
  face. Tilted matches must stay identical to `AtlasView.rotate_*_current_slice`.
- `probe_hardware.py` was measured from Pinpoint's GPL models; never copy those models.

## Persistence rules

Read "Persistence contract" in the reference before changing what is saved, loaded or
exported.

- New files are atomic ZIP archives of JSON and `.npy` data, never executable pickles. Write a
  temporary archive, then `os.replace`.
- Read legacy `.herbs*`, `.pkl` and processed-atlas caches only through the restricted
  unpicklers, never `pickle.load`.
- Archive format is version 1 and the project payload is schema 4
  (`project_io.PROJECT_SCHEMA_VERSION`). Do not bump either without a backward-compatible
  reader or migration path.
- Every project embeds the exact lossless active histology raster and all user-created
  scientific work. Loading falls back to that raster when the source is missing or mismatched.
- If a source changes after loading, never associate the in-memory work with the changed
  bytes. Loading rejects mismatched atlas content; verified relocation is allowed.
- Imported, older and portable projects save to a separate `.dmap`; an `as_copy` save must
  target a different file, including through hard links.

## Change rules

1. Preserve backward loading of valid DriftlessMap v1 archives and supported
   HERBS files unless a task explicitly requires a breaking migration.
2. New persisted scientific state needs validation, a default for old files,
   round-trip tests, and documentation.
3. Never identify an atlas or source by basename/path alone. Use provenance
   content identity and coordinate-frame metadata.
4. Do not embed the processed volume atlas in normal or portable projects.
5. Do not require separately exported layers/objects to restore a project.
6. Keep large file handling streaming and ZIP64-compatible.
7. Update `MANUAL.md` for user-visible behavior and `WhatsNew.md`/`UpdateLog.md`
   for release behavior. Keep version references synchronized across
   `driftlessmap/version.py`, `CITATION.cff`, tests, and docs.
8. Edit this guide and the matching reference section when architecture, behavior,
   commands, formats, dependencies or important workflows change. Rules that apply to
   every task belong here; detail belongs in `AGENTS_REFERENCE.md`.
9. Preserve unrelated user changes in a dirty worktree.
10. Desktop builds are native: use the PowerShell builder on Windows and the
    shell builder on macOS. Keep the canonical version, PyInstaller bundle
    metadata, release filenames, GUI display, and installation docs in sync.

## Releases

Read `release_validation.md` before publishing, and keep recording evidence there for the
gates that were waived at 2.0.0. A version tag starts the release candidate workflow. Publish
the GitHub release only after checking the matching candidate; `release.yml` then promotes
those bytes to GitHub and PyPI, and only it attaches assets.

## Testing and validation

Fast targeted tests:

```bash
python -m unittest tests.test_persistence tests.test_provenance \
  tests.test_image_reader tests.test_probe_mapping
```

Use a dedicated environment with the declared dependencies:

```bash
python -m venv .venv
.venv/bin/python -m pip install -e ".[test]"
QT_API=pyqt6 QT_QPA_PLATFORM=offscreen .venv/bin/python tests/run_test_suite.py unittest
```

On Windows use `.venv\Scripts\python` and set the environment variables in
PowerShell. Do not run against an unrelated HERBS environment with pyqtgraph 0.12
or missing SimpleITK; the application requires the versions in `pyproject.toml`.
`tests/compare_migration.py BEFORE AFTER --tolerance-um VALUE` checks comparable probe CSV exports.
On a headless Linux machine run GUI tests under `xvfb-run` with `QT_QPA_PLATFORM=xcb`; see
"Testing notes" in the reference for the libraries and for the comparison and benchmark tools.

Before handoff, run the relevant tests and:

```bash
python -m ruff check .
python -m mypy
python -m py_compile driftlessmap/*.py
python - <<'PY'
from PyQt6.uic import loadUiType
loadUiType('driftlessmap/main_window.ui')
print('UI valid')
PY
git diff --check
```

Persistence changes should cover at least: safe round trip, legacy read,
wrong-kind rejection, duplicate-array storage, streamed attachment extraction,
relative relocation, checksum mismatch, embedded-raster fallback, portable
source restoration, and complete probe-planning round trip.
