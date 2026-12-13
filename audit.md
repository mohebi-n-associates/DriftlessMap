# DriftlessMap launch readiness audit

12 December 2026 · DriftlessMap 2.10.0 · commit `785477c`

**Recommendation — hold wider promotion until the save and reporting issues below are fixed and the candidate passes two release checks.** Version 2.10.0 is already published. The next release should protect original files and make cohort results reproducible before adding features. The two missing checks are clean installation of the actual distributions and representative migration with numerical comparisons.

The strongest existing evidence is the 57-session trial in [release_validation.md](release_validation.md#2100-cohorts). For 46 sessions with both sources, project and CSV coordinates agreed within 1e-9 µm. An independent recount matched 144 animal-region pairs. The main risks below concern which data enter a report, what survives a save, and what happens when an operation fails. A correct calculation can still produce a misleading report in those cases.

## Implementation status as of 12 December 2026

The findings below describe the original 2.10.0 review. The implementation
plan at the end and this table track the work on `codex/launch-readiness`.
The findings and implementation work preceded the 2.11.0 version bump.

| Finding | Local changes | Evidence |
| --- | --- | --- |
| 1. Preserve original projects | First save of a protected file requires a separate destination. Copy operations also reject the open file. | Offline two-section portable and older-schema saves, cancellation and reopen tests |
| 2. Failed saves | Archive failures propagate. Closing and replacing check for unsaved changes. | Simulated disk error followed by retry, close cancellation and discard |
| 3. Selection identity | Same-name projects require explicit selection. Saved paths, labels and manual ticks survive reload. A cancelled reload restores the previous table. | Reorder, missing source, cross-platform path, same-name rows and GUI reload tests |
| 4. Incomplete or stale results | CSV errors are surfaced. Active fingerprints and severity across shanks determine freshness. | Damaged CSV, duplicate shank, changed registration and reversed-order tests |
| 5. Bulk exports | An export manifest identifies copies. Older named layouts are recognized. | Named, renamed and generic folder tests plus export integration checks |
| 6. Atlas replacement | Session checks and volume loading are staged together. Shared volumes require a matching load signature. | Read failure and mismatched atlas leave the original cohort and annotation in place |
| Report integrity | Separate runs, output hashes, source-change checks and a path-free manifest | Rerun, interrupted write, changed contacts and private-path tests |
| Release preparation | Tag-based candidate builds, installed-product checks, promotion of checked files, example project and migration comparison | See the [validation record](release_validation.md#local-launch-rehearsal-12-december-2026) |

**Local checks.** The complete rerun passed 668 tests and skipped two real-section tests without their sample inputs. Six focused tests also passed after the constant-channel display fix.

**Remaining decision.** Review the exact versioned artifacts, real-data
comparisons and usability evidence before broader distribution. The local
builds exercise a development snapshot. They are unsuitable for publication.

## Fix before wider launch

### 1. Protect legacy originals and packed sources on ordinary Save

**High · traced through the V2 save path.** Opening a legacy `.herbs` or `.pkl` retains its original path. Ctrl+S passes that path straight to the current archive writer. The writer replaces the file with a modern ZIP under the old extension. The original may then be unusable in the application that created it. The same path upgrades older `.dmap` schemas in place.

There is a second consequence for portable projects. Open a portable copy on another machine, edit it and press Ctrl+S. Ordinary Save defaults to `portable=False`, so it can replace the archive without its packed originals. The working rasters survive. The original source files, including unselected planes, may have existed only in that archive.

Evidence spans [project opening](driftlessmap/app.py#L9984), [path assignment](driftlessmap/project_session.py#L295), [V2 Save](driftlessmap/v2/shell.py#L1199), [source packing](driftlessmap/app.py#L9269), [stored sections](driftlessmap/section_engine.py#L301) and [atomic replacement](driftlessmap/persistence.py#L646). Atomic replacement protects against interrupted writes but still commits an unintended conversion.

**Exit test.** Route the first save of imported legacy formats to a new `.dmap`. Warn before incompatible schema upgrades. Preserve existing attachments by default or require an explicit choice to save a smaller linked copy. Test Ctrl+S with a legacy file and a multi-section portable archive whose external sources are offline. Verify the legacy file hash, reopen the new project in a fresh process, and compare every packed source hash. Cancellation must leave the document dirty and the original untouched.

### 2. Stop reporting failed cohort saves as successful

**High · failure reproduced in memory.** [The archive writer](driftlessmap/persistence.py#L652) returns `(False, message)` on failure. [save_cohort](driftlessmap/cohort.py#L1290) discards that result. [The window](driftlessmap/v2/cohort_window.py#L365) catches exceptions, then updates the path, title and success message on normal return. Injecting a validation failure into the real writer made the wrapper return `None` normally. A user can close the window believing their selections were saved.

**Exit test.** Propagate the failure message and change the displayed path only after success. Simulate write failure on both first save and replacement. Assert that the old archive remains readable, no success message appears, edits survive and retry works. Prompt before closing or replacing a cohort with unsaved edits.

### 3. Keep the same project, probe and exclusions across reloads

**High · traced.** A folder can contain two reconstructions called “Probe 1”. [The chooser](driftlessmap/cohort.py#L890) takes the first matching name. [Save records the selected project](driftlessmap/cohort.py#L1275), but [reopen](driftlessmap/cohort.py#L1309) rebuilds the choice from the listed path and probe, ignoring that project field. Adding a nearer project can silently change the reconstruction behind a saved row. The [GUI picker](driftlessmap/v2/cohort_window.py#L665) also chooses by name alone.

Separately, [Reload](driftlessmap/v2/cohort_window.py#L433) retains original list lines and labels only. A probe chosen in the window can revert, and an intentionally excluded session can be included again when [defaults are recomputed](driftlessmap/cohort.py#L983).

**Exit test.** Store and resolve the chosen project and probe together, show paths for ambiguous names, and flag missing or changed sources for review. Keep manual ticks and choices through Reload while recalculating automatic defaults. Test two same-name projects, a newly added nearer copy, a moved folder and a manual exclusion through both Reload and save/reopen. Compare the GUI and CLI session keys and inclusion counts.

### 4. Make incomplete and stale reconstructions visible before inclusion

**High · partial CSV loss reproduced, remaining cases traced.**

- [CSV import](driftlessmap/cohort.py#L831) retains errors only when every probe fails. With one valid shank and a second simulated parse failure, the summary contained one track, an empty error and an empty probe problem. Duplicate shank IDs also keep the first track silently. This can undercount contacts or combine different export runs.
- [Project import](driftlessmap/cohort.py#L704) keeps the first nonempty shank status unless a later one is `REGISTRATION_CHANGED`. If an unverified shank precedes a remapped one, the remap can be hidden. [Default inclusion](driftlessmap/cohort.py#L1001) then depends on object order.
- [The active section](driftlessmap/cohort.py#L634) skips the registration comparison by design. Map, build, change landmarks and save without switching sections. The cohort reader cannot establish freshness from that section's saved mapping alone. A historical review does not establish present agreement.

**Exit test.** Retain file-level errors, identify conflicting exports and require review of incomplete sets. Compute status from all shanks with a fixed severity order. Save the active registration fingerprint alongside stored summaries, with an explicit unknown state for older projects. Test missing companions, conflicting duplicates, reversed shank order and a landmark edit before versus after switching sections. Require the same exclusion decision in the window, CLI and report.

### 5. Separate export copies from evidence of probe selection

**High · naming mismatch reproduced.** [Export all results](driftlessmap/v2/results_panel.py#L107) creates folders such as `Mouse7 results 2026-12-12 1200`. [The scanner](driftlessmap/cohort.py#L50) recognizes only the prefix `DriftlessMap results`. The example failed the actual matcher. [Discovery](driftlessmap/cohort.py#L329) therefore treats a named project's copy as an ordinary candidate and its bulk CSVs as evidence of an intentional probe export. That can undo a unique choice or favor an older copy. [Existing fixtures](tests/test_cohort.py#L248) exercise the generic prefix.

**Exit test.** Write an export manifest and share the detection logic between writer and reader. Recognize older named exports using their layout as well as their names. Generate a real named export beside a working project and one deliberately exported probe. Assert that the working project wins and only the deliberate export influences selection.

### 6. Keep the atlas being displayed consistent with the verified cohort

**High · conditional failure path traced.** [use_atlas](driftlessmap/v2/cohort_window.py#L502) changes session eligibility and the reference before reading the new volume. A read or shape failure returns with the prior volume still installed. [Report generation](driftlessmap/v2/cohort_window.py#L833) can then pass that old volume with the new cohort. [The report writer](driftlessmap/cohort_report.py#L853) checks dimensions and voxel size, which cannot distinguish two different annotations on the same grid. The shared-volume fast path also checks only folder path and shape, so replacing files in place can leave stale in-memory labels.

**Exit test.** Stage verification, eligibility and volume loading together. Commit them together or restore the prior state. Compare the loaded atlas identity before sharing memory. Test same-shape atlases with distinct labels, force the second load to fail, and ensure export either uses the entire prior state or is disabled.

## Release checks that still need evidence

The [validation ledger](release_validation.md#remaining-gates-for-stable-20) records a historical waiver and outstanding work. Treat these as evidence gaps. The audit did not establish that the installers fail.

| Owner | Required check | Evidence to retain |
| --- | --- | --- |
| Release engineering | Install the exact Windows x64 ZIP and Apple Silicon DMG on clean machines. Launch V2 and classic. Exercise atlas loading, registration, mapping, build, export, save, reopen and cohort PDF generation. Test a Mac-authored session list on Windows. Install the wheel outside the checkout and exercise all three entry points. | Artifact hashes, source commit, OS, signing status, logs and a sample report. Record each platform separately. |
| Scientific lead | Run copied HERBS and older DriftlessMap projects with brightfield, fluorescence, OME-TIFF and CZI. Include relocation, offline recovery, multiple sections and a stale result. | Agree tolerances before testing. Compare orientation, coordinates, region IDs, site counts and exports with reviewed baselines. Investigate every unexpected difference. |

[CI](.github/workflows/ci.yml) already covers Python 3.10–3.14 on Linux, static checks and the editable source suite. [PyPI](.github/workflows/release.yml) and [desktop distribution](.github/workflows/desktop-builds.yml) run independently after publication. Neither workflow demonstrates that the final installed products launch. Manual desktop dispatch also accepts a release tag for upload without using that input to select the checkout. A rerun can attach builds from the wrong revision.

Build candidates before announcing them. Resolve and compare the tag, checkout commit, package version and bundle version before upload. Smoke-test the exact artifacts, then promote those same bytes. Publish checksums and signing status. Keep the prior verified downloads available and document how to withdraw a bad build without asking users to downgrade an upgraded project.

## Next improvements, in order

1. **Publish each report as one complete run.** The [CLI default](driftlessmap/cohort_cli.py#L140) reuses a sibling folder called `cohort report`. [The writer](driftlessmap/cohort_report.py#L960) replaces PDF, figures, CSVs and JSON in sequence. A failed rerun can mix generations. A reduced page selection can leave obsolete figures. Stage in a fresh directory, publish after success and list output hashes in the manifest. Test two lists in one directory and interrupt the second write.
2. **Make reports safe to share and easy to reproduce.** [Report JSON](driftlessmap/cohort_report.py#L1020) includes local paths and records project size and modification time at report generation. If the project changed after loading, those values can describe a different file. Capture identity when reading, include all CSV companions, flag later changes and offer a shareable manifest with relative paths or pseudonymous IDs.
3. **Measure real workloads and onboarding.** Record peak memory, disk use, load/save/reopen times and interaction latency on a large CZI and a multi-section TIFF. Include a network share and compare with the documented baseline. Have new and experienced users independently complete a tutorial, recover a stale result and verify hemisphere orientation. Record assistance, errors and time on small displays, with keyboard navigation and both themes.
4. **Clarify release expectations.** [Package metadata](pyproject.toml#L24) says Beta. [Installation guidance](README.md#installation) describes unsigned releases. State the intended support level, tested OS versions, known limitations and a short bug-report checklist alongside each download. Include a small reference project with expected output so users can verify their own installation.
5. **Keep refactoring focused.** Extract save policy and cohort selection into GUI-independent functions with explicit success, failure and provenance results. Reuse them across GUI and CLI. Defer a broad rewrite while the regression cases above remain open.

## Audit scope and confidence

Reviewed the local source, release workflows, packaging, validation ledger, documentation and selected tests. Compiled 182 Python files under `driftlessmap/` and `tests/` in memory. **42 tests passed** across `test_mapping_records`, `test_triangulation`, `test_probe_mapping` and `test_coordinate_validation` on Python 3.13. The agent guides matched and the initial tracked diff was clean. Three focused checks used the real folder matcher, an injected archive validation failure and a simulated mixed-success CSV read.

The two available DriftlessMap environments lacked Matplotlib. No dependencies were installed. The full GUI/report suite, real-data migrations, native installers, published assets and remote CI results were not verified. Findings marked traced describe reachable code paths and proposed regression tests. No original user files were opened for migration or overwritten.

## Implementation plan for the next release

Work on a local branch, with regression coverage and one commit per independent fix. The original audit and implementation used version 2.10.0.

| Order | Deliverable | Acceptance |
| --- | --- | --- |
| 1 | Protect imported, older and portable projects | First save goes to a distinct current-format file. Original bytes and offline attachments survive. |
| 2 | Cohort save failures and unsaved changes | Failure is visible, retry works, closing or replacing edited rows requires a decision. |
| 3 | Preserve project identity, probe and manual selection | Same-name ambiguity, relocation, reload and reopen tests agree. |
| 4 | Validate CSV sets, shank status and active registration | Partial imports and stale results cannot masquerade as current. |
| 5 | Identify bulk exports | A named export cannot choose a probe or outrank the working project. |
| 6 | Make atlas changes transactional | Failed replacement cannot mix old labels with a new reference. |
| 7 | Publish complete reports and capture provenance | Interrupted and repeated reports stay separate. Detect changed inputs and offer a shareable manifest. |
| 8 | Verify release candidates | Bind builds to a revision, test installed artifacts, record checksums and signing evidence. |
| 9 | Prepare evaluation and support materials | Reproducible example, workload and usability protocols, migration comparison and rollback checklist. |
| 10 | Run available checks and record remaining gates | Review test results and real-machine evidence before versioning, merging and publishing. |

Keep save policy and cohort decisions testable without Qt. Document changes in the manual, both release logs and both contributor guides. Record actual validation separately from proposed checks.
