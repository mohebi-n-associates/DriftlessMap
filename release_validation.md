# DriftlessMap 2.0 release validation

Stable release: **2.0.0**, 29 October 2026 (PyPI, and a GitHub release with
Windows and macOS builds), after release candidates 2.0.0rc1 (published) to
2.0.0rc16. Current release: 2.11.0, 12 December 2026 (protected saves and cohort integrity). Previously 2.10.0, 1 December 2026 (cohorts: many projects' built probes in one window and combined report); previously 2.9.4, 17 November 2026 (atlas identity by content: a project opens with the same atlas processed on another computer); 2.9.3, 5 November 2026 (multi-step Undo and object state from 2.9.2, with the 2.9.3 Undo fixes); 2.9.0, the same day (service extraction and performance); 2.8.8, 4 November 2026 (Space out: tilting plans that come too close; 2.8.7, the same day, put a prism's tip at its imaging face's bottom left corner; 2.8.6, the same day, published probe planning, Phases 1-4, the fixes from `reviews/2.8.3`, planned fibers and prisms, and probe hardware with 2.8.0-2.8.5; 2.7.0, 3 November 2026, was the one before); the waiver below
applies to it as well. Passing automated tests does not satisfy the native-installation or
user-evaluation gates.

## Local launch rehearsal, 12 December 2026

Development branch `codex/launch-readiness`, still reporting 2.10.0. These
are local checks on Apple Silicon macOS 27.2.1 with Python 3.13.15. The
working environment used a temporary dependency directory. The native build
used an isolated environment with the desktop constraints.

- The initial suite caught an outdated implant-export file list after
  adding the manifest. After correcting the expectation, all 670 collected
  tests ran in four disjoint pytest batches via `tests/run_test_suite.py`.
  **668 passed, 2 skipped**, with 69 passing subtests. The real-section
  matching and registration cases require `DRIFTLESSMAP_SAMPLE_SECTION`
  and `DRIFTLESSMAP_SAMPLE_ATLAS`, which were unavailable. The constant
  channel warning seen during that run was fixed in `1ec4bbf`. Both
  affected test modules passed separately with runtime warnings treated
  as errors (6 tests). Third-party deprecation warnings remain.
- Python compilation, Qt UI loading, Ruff, mypy (41 source files), matching
  agent guides and the whitespace check passed.
- At `4513691`, a locally built wheel installed into a separate directory
  passed the classic and V2 startup, embedded raster and PDF checks outside
  the checkout. All three console entry points ran. SHA-256
  `775e7b75ab366c615cedc95c6b74e8e59301028d3ff2e94cbb0b5cd3d72eab59`.
- The earlier `73776c5` application snapshot built with the PyInstaller spec.
  Both interfaces passed the synthetic checks from the app and directly
  from the read-only mounted, unsigned DMG. SHA-256
  `9fb78a2c6d6bd922ce97a8cabeef82faca9b47c1e5492733f17b87eb663e66f8`.
  This was an offscreen check, with expected OpenGL warnings. The developer
  machine and this temporary disk image do not establish clean-install,
  signing, interactive 3D or final-candidate readiness.
- Synthetic benchmarks during development, with other checks running.
  Exact digest median 35.4 ms for 6 MiB and 181.1 ms for 192 MiB. Importing
  40 × 1024 × 1024 uint16 TIFF pages took 4.26 s with one full-stack decode,
  225.4 MiB traced peak and 768.6 MiB peak resident size. These are
  observations under load, unsuitable for setting performance budgets.
- Workflow files were parsed and Bash steps syntax-checked locally. No
  hosted workflow, signing service, PyPI upload or GitHub release ran.
  Windows, a clean Mac, representative migration data and user trials
  remain outstanding. Repeat validation after the version change.

## Candidate and promotion procedure

1. Confirm that the reviewed commit, version metadata, citation, release notes
   and expected filenames agree. A manual **Build release candidates** run
   on a branch is a rehearsal only. Push the approved version tag
   (v followed by the package version) to build a promotable candidate.
   For a manual rebuild select that tag as the workflow ref. If a fix
   requires a different commit before publication, retain the failed tag
   and add a build suffix such as `+build.2` to the new tag. The full tag
   identifies the candidate. The package version and filenames stay the
   same. Always increment the package version after publication.
2. Inspect the successful candidate artifact for that commit. Read
   `revision.txt`, `windows-signing.txt` and `macos-signing.txt`. Verify
   `SHA256SUMS` against the downloaded files. Keep a copy of the run ID,
   checksums, reviewer and clean-machine results. A new build invalidates
   earlier artifact sign-off. Check the latest successful tag run again
   before publishing. Avoid concurrent rebuilds.
3. Complete the platform and scientific checks below. State any remaining
   limitations and signing status in the release notes. Publish the GitHub
   release for the existing tag only after review. The published event
   selects a successful candidate on that tag and commit, checks its revision,
   filenames and checksums, attaches the assets, then publishes the same
   wheel and source archive via the PyPI environment. Missing or expired
   artifacts require a new reviewed tag run. No fallback rebuild occurs.
4. Verify downloads and installed version on both channels. If attachment
   succeeds but PyPI fails, retry only the failed job after inspecting the
   published version. Never overwrite an existing release asset or retarget
   an existing tag. For a regression, flag the release, point people to the
   last verified downloads, consider yanking the affected package version,
   preserve originals and publish a corrected patch. Use pre-upgrade copies
   with the previous version.

## Candidate evidence sheet

Use a fresh copy of this table for each build. Keep raw case identifiers
and source paths private. Record one row per OS, interface and case.

| Case | Candidate SHA-256 and OS | Baseline version and dataset ID | Expected and observed results | Reviewer and date | Pass or issue |
| --- | --- | --- | --- | --- | --- |
| Clean installation | | | | | |
| Legacy migration and relocation | | | | | |
| Large-file timing and memory | | | | | |
| New and experienced user trials | | | | | |
| Tutorial and recovery walkthroughs | | | | | |

- **Install.** On clean Windows x64 and macOS arm64 systems check signatures,
  launch classic and V2 from the downloaded artifact, and run the
  [orientation check](README.md#verify-an-installation). Open, register,
  map, build, export, save and reopen. Compare a cohort across machines in
  both path directions. Verify PDF labels, slices, 3D and contact totals.
- **Migrate.** Use copies from supported HERBS and DriftlessMap 1.x versions.
  Include brightfield, fluorescence, CZI and OME-TIFF. Keep original hashes.
  Agree absolute coordinate tolerance in µm before comparing. For equivalent
  export layouts run `python tests/compare_migration.py BEFORE AFTER
  --tolerance-um VALUE` on probe CSV directories. It checks all rows in order,
  applies the tolerance to columns ending in _mm or _um and compares other
  values exactly except software_version. Inspect any format differences
  separately. A missing baseline or different schema requires manual review.
  Independently check orientation, registration, cell counts, region labels,
  review state and pixel equality after relocating the atlas and disconnecting
  original images. Repeat Ctrl+S and verify portable originals remain identical.
- **Measure.** Record CPU, RAM, OS, storage, free space, dimensions, channels
  and compression. Use the same inputs on 1.6.1 and the candidate, locally
  and on a network share. Separate cold start from three warm runs. Record
  median load, warp, save, reopen and interaction latency, peak resident
  memory and scratch disk use. Set budgets from the baseline before testing.
- **Observe.** Follow [Section 17](version2_redesign.md#17-validation-and-acceptance).
  Record time to first anatomically correct result, assistance and mistakes.
  Aim for under 15 minutes for new users and investigate expert median
  regressions above 10%. Include keyboard-only, enlarged text, both themes,
  a small window, DAPI-only registration, stale remapping and undo.
- **Walk through.** Follow each [tutorial](Tutorial/README.md) in the installers.
  Save and reopen at each result, including implant and probe rebuilds. Link
  screenshots, case outputs and unresolved limitations to the corresponding row.

## Gates waived for 2.0.0

On 29 October 2026 the project owner chose to release 2.0.0 while every gate in
"Remaining gates for stable 2.0" below was still pending, after being told which
ones lacked evidence. No installer was tried on a clean machine (the only
Windows build tried, 2.0.0rc1, could not save; the cause was fixed in rc7 but not
retried on Windows), no real 1.x/HERBS project or real-data numerical comparison
was recorded, and no performance or user evaluation was done. These gates are
**waived, not passed**: record evidence for them against 2.0.x as it is
gathered, and fix what they find in 2.0.N releases.

Recorded 2.0.0 automated result (macOS arm64, Python 3.13.9): 412 tests run,
410 passed, 2 skipped; ruff, mypy, UI parsing and guide equality passed; CI on
Python 3.10-3.14 passed for the release commit.

## Correctness checks added in a26

| Risk | Executable evidence |
| --- | --- |
| Unsaved edits missed by partial summaries | `tests/test_state_digest.py`; V2 shell test `test_saved_work_edits_are_dirty_and_idle_refresh_does_not_rescan` |
| Review survives changed triangle connectivity | `tests/test_registration_review.py` (explicit and implicit topology) |
| Failed open destroys the active document | Project-persistence tests `test_failed_project_restore_rolls_back_unsaved_work_without_sources` and `test_failed_load_into_an_empty_session_stays_empty` |
| Rename breaks probe rebuilding and mapping ownership | Probe-book test `test_renaming_a_build_preserves_mapping_units_and_rebuilds` |
| Implant report appears current after specifications change | Implant-engine test `test_specs_invalidate_build_through_save_reopen_export_and_rebuild` |
| History exceeds its budget or crosses unrecorded edits | Transaction-history tests and implant-engine test `test_unrecordable_mutation_clears_both_history_directions` |

## Reproduce automated validation

Use Python 3.10–3.14 and a dedicated environment, installing `.[test]` from this
checkout. CZI needs the optional dependency and Python 3.10–3.13. The old absolute
HERBS environment path is not a prerequisite.

```bash
python -m venv .venv
.venv/bin/python -m pip install -e ".[test]"
QT_API=pyqt6 QT_QPA_PLATFORM=offscreen .venv/bin/python tests/run_test_suite.py unittest
.venv/bin/python -m ruff check .
.venv/bin/python -m mypy
.venv/bin/python -m compileall -q driftlessmap tests
cmp AGENTS.md CLAUDE.md
git diff --check
```

Use the existing Xvfb/XCB workflow for Linux GUI tests. On Windows use the venv's
`Scripts/python` and set Qt environment variables in PowerShell. A mixed Conda/pip
Qt installation may require `QT_QPA_PLATFORM_PLUGIN_PATH` pointing to the active
PyQt6 installation's `Qt6/plugins/platforms`; do not change application imports to
accommodate a broken local Qt setup.

Local validation uses Python 3.13.9, NumPy 2.3.5, pyqtgraph 0.14.0 and SimpleITK
2.6.3 on macOS arm64. It is not evidence for the other CI Python versions or for
a packaged installer.

Recorded 2.0.0rc1 result: **378 tests run, 376 passed, 2 skipped** (122 seconds).
Both skips require an externally configured real section/atlas fixture. Ruff,
mypy (31 modules), Python compilation, Qt UI parsing, guide equality and
`git diff --check` passed. Recovery archive creation and reopening, failed-load
rollback, same-name implant rebuild undo/redo, and loaded-document navigation
were exercised by the regression suite.

## Digest performance observation

Run `python tests/benchmark_project_state.py`. It hashes uint16 rasters and 10,000
cell points, with the same raster referenced twice. Results are medians of three
runs; shared arrays are read once per digest. No cache survives between mutable
edits. Measurements on an Apple M3 Max with 48 GiB RAM, macOS 26.1 arm64:

| Raster | Raster memory | Exact digest time |
| --- | ---: | ---: |
| 1024 × 1024 × 3 | 6 MiB | 21 ms |
| 4096 × 4096 × 6 | 192 MiB | 98 ms |

The shell does not rescan these arrays on idle 600 ms refreshes. Close/open
decisions always check the full state. These measurements exclude load, warp,
save/reopen and peak application memory; they are not a complete performance gate.

## TIFF pages as sections (2.6.3)

Run `QT_QPA_PLATFORM=offscreen python tests/benchmark_tiff_pages.py PAGES SIDE`.
It writes a PAGES × SIDE × SIDE uint16 ZYX stack, adds every page as a section
(`add_sections(..., pages_as_sections=True)`), and reports full-stack decodes,
elapsed time, the traced (tracemalloc) allocation peak and the process's
resident peak; one run per process. Apple M3 Max, 48 GiB RAM, macOS 26.1
arm64, Python 3.13.9, NumPy 2.5.4, tifffile 2026.10.15, offscreen:

| Stack | Version | Full-stack decodes | Time | Traced peak | Resident peak |
| --- | --- | ---: | ---: | ---: | ---: |
| 40 × 1024², 80 MiB | 2.6.2 | 40 | 2.2 s | 362 MiB | 1,112 MiB |
| 60 × 2048², 480 MiB | 2.6.2 | 60 | 11.4 s | 1,811 MiB | 3,506 MiB |
| 60 × 2048², 480 MiB | 2.6.3 | 1 | 5.0 s | 952 MiB | 2,438 MiB |

2.6.3 reads the stack once and lets the sections share it read-only. Synthetic
data on one machine; not a measurement of real-data registration or saving.

## Remaining gates for stable 2.0

| Priority | Gate | Required evidence | Status |
| --- | --- | --- | --- |
| 1 | Native Windows and macOS installers | Install on clean machines; launch both interfaces; open → register → map → build → export → save/reopen; record artifact version, OS and results | Pending |
| 1 | Representative migration and numerical agreement | Copied supported 1.x/HERBS projects and brightfield/fluorescence/CZI/OME-TIFF cases; compare coordinates, labels, contacts and exports with declared tolerances; exercise source relocation and embedded recovery | Automated fixtures exist; real-data trials pending |
| 2 | Large-file performance | Record machine, dataset dimensions and peak memory; compare load, warp, save/reopen and interactive latency to 1.6.1; establish budgets | Digest observation above only; full comparison pending |
| 2 | User evaluation | New and experienced users, keyboard access, both themes, small windows; record assistance, anatomical correctness and task times against Section 17 of `version2_redesign.md` | Pending |
| 2 | Tutorials and capability coverage | Execute each documented workflow in the installers and attach the results; include multichannel registration, stale-result recovery and implant/probe rebuilding | Pending |
| 3 | Architecture follow-up | Continue extracting scientific orchestration from `app.py` behind shared services; consider stable probe IDs with legacy-name migration; avoid a broad rewrite before correctness gates pass | Project collection/recovery extracted in a26; further work incremental |

Do not mark a pending gate complete based on synthetic tests, digest timings, or
successful source execution alone. Record concrete artifacts and outcomes here
as those checks are performed.

## 2.9.0 refactoring validation

See `reviews/2.9.0/IMPLEMENTATION.md` for changed boundaries, regression
coverage and measured synthetic performance. Ruff and mypy (36 modules) pass
with PyQt6 6.11.0. The 6.12.0 stubs have invalid parameter ordering and that
version is excluded. Existing real-data/native installation gates stay pending.

## 2.9.2 source-only refactoring

2.9.2 was not released on its own; it was published with 2.9.3. See
`reviews/2.9.2/IMPLEMENTATION.md` for the object model, stable identity payload
fields, extracted export workflow, undo memory comparison and remaining work.
Synthetic benchmarks do not close real-data or clean-install gates.

## 2.10.0 cohorts

Checked on real data: a 57-line session list written on Windows
(`conversion_address_All_windows.txt`, Y: paths) read on macOS from the lab
share mounted at /Volumes/esther, with the Allen CCFv3 10 um atlas. 49 of 57
sessions are included; the 8 left out are 7 sessions with neither a project nor
exported probe CSVs and one probe out of date in its project. For the 46
sessions with both a project and exported CSVs, the tracks and contacts read
from the CSVs equal the project's (differences below 1e-9 um); the CSV-only
sessions match their export exactly. `contact_coverage.csv` matches an
independent recount from `contacts.csv` (144 animal-region pairs). A second
run with the folder cache took 22 s instead of 156 s with an identical
result. The review window was checked in the running application (table,
atlas check, slices, 3D). Not tested: the Windows desktop build reading a
list written on macOS.

## 2.9.4 atlas identity across computers

Reported with real data: a schema-2 project saved on Windows against an Allen
CCFv3 10 um atlas processed in August 2026 (pickle protocol 4) would not open
on a Mac whose copy of the atlas was processed in October 2026 (protocol 5,
after 1.4.35). Evidence, 17 November 2026, macOS arm64, Python 3.14, NumPy
2.5.4: the Mac's axis info, template, annotation, three outline volumes and
brain mesh, written again with protocol 4, have exactly the sizes and SHA-256
checksums the project recorded (`atlas_labels.pkl` was already identical);
only `atlas_small_meshdata.pkl` differs in content. With 2.9.4 the project's
reference verifies against the Mac's atlas in 18 s, the project opens through
File > Open without asking (probe object, 13 landmark pairs, embedded raster),
a 25 um atlas is refused at once, one changed annotation voxel is refused, and
a reference saved by 2.9.4 verifies against the protocol-4 files. Not tested:
opening on the Windows computer itself. Not covered: a project saved before
2.9.4 against an atlas written by NumPy 1.x (HERBS), whose files name another
NumPy module, still needs that folder (no NumPy 1.x file was available to
check an emulation against); once saved by 2.9.4 it opens anywhere.

## 2.9.3 Undo fixes

Fixes three regressions found reviewing 2.9.2, each reproduced in the real
engine before and covered by tests after: a per-tool stroke blocked Undo from
reaching points and mapping steps; a point click snapshotted the whole document
(375 ms with a 40 MB object, now about 1 ms); point clicks pushed mapping steps
out of the 10-step history. Real-data trials remain pending as above.
