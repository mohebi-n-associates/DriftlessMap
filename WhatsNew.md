## 2.11.0 — 12 December 2026

### Project and cohort saves

- Save protects opened portable archives, older project schemas and legacy files by asking for a separate working project.

- Save portable copy suggests a separate filename and rejects the open project as its destination.

- A failed cohort save now shows the write error and leaves the previous file selection intact.

- The cohort window asks before discarding unsaved edits on close or replacement.

### Reviewing sessions

- Named and renamed bulk exports no longer steer automatic probe selection. Working projects take priority.

- Reload and reopen retain project choices, labels and manual ticks. Stopping Reload restores the previous table. Same-name probes in different projects require a choice by path and keep separate labels and ticks.

- Cohorts check the active section’s saved registration too. A stale shank keeps the entire probe unticked by default, in either shank order.

- CSV-only cohorts report broken exports and block duplicate, mixed-folder or inconsistently numbered shanks.

- An unreadable or incompatible replacement atlas leaves the previous cohort, labels and eligibility together.

### Reports

- Cohort reports publish as complete directories with checksums. Existing folders receive a dated subfolder, keeping earlier runs intact.

- Reports check for changed source files and include a path-free manifest. Changed reconstructions start unticked for review.

### Image display

- Constant-intensity channels keep the same display threshold without a division-by-zero warning.

### Installation and distribution

- Both interfaces avoid a macOS crash when Qt displays a wait cursor during actions such as loading an image.

- Run `driftlessmap --check-install NEW_DIRECTORY` to check startup, embedded image recovery and PDF rendering. The example project and expected orientation remain available for inspection.

- Release candidates now check both interfaces from the installed wheel, Windows ZIP and macOS disk image. Publication reuses the checked files and includes SHA-256 checksums and signing information.

## 2.10.0 — 1 December 2026

- New: cohorts. Gather the built probes of many projects (one per recording
  session) from a session list, project files or a saved cohort, check them in
  a table, see them together on the atlas and in 3D, and write one combined
  report: placement figures, 3D views, regions along each track, a regions
  table, a session key and the sessions left out, as PDF, SVG and CSV.
  Placement and 3D figures draw tracks with plain ends and vary the line
  pattern when colours repeat.
  Projects are only read, never changed. Start screen: Compare sessions; File:
  New cohort from a session list, New cohort from projects, Open cohort.
- Cohort reports open with inclusion and warning counts, then reconstructed
  contact coverage by animal and brain region. Placement panels mark actual
  slice intersections with a line/dot key and trace the native atlas regions as editable vector paths. Report and figure exports preserve text, vector surfaces and heatmap cells. Reports retain the cohort atlas reference and check the
  coordinate frame of every shank, including CSV-only reconstructions.
- Each session shows whether its probe is usable, out of date, mapped from an
  unreviewed registration, or mapped to another atlas (checked by content);
  nothing is inferred for a session that cannot be used.
- A project with several probes: the probe exported into the session folder is
  chosen, or you choose it; ` :: <probe>` in the list names it.
- Session folders are searched completely for project files, and a list
  written on Windows works on a Mac (and the other way round): paths are found
  below the mounted volumes or drive letters.
- A session with no project but a probe's exported CSVs is read from those,
  marked "from exported CSVs (no project)"; its mapping and review cannot be
  checked, and its atlas is checked by voxel size and Bregma.
- `contacts.csv`: every contact of every track (site index, distance from the
  tip, position and region), for placing sorted units by their channels.
- Figures for a paper: Figure files 85 mm or 180 mm (`--figure-width`) draws
  the figures without page titles and notes at that width; `--pages` chooses
  the report's pages.
- `driftlessmap-cohort` writes the same report from a terminal; `--check`
  only lists each session's status.
- Searching the sessions again is quicker: folders that have not changed since
  the last search are not listed again (`--no-cache` lists them all).
- Animal names with one digit (IM-1) are recognised in paths.
- Cohorts are saved as `.dmapcohort` (listed paths, chosen probes, labels, ticks
  and settings).
- A session's project opens in a new window from the cohort (`--open <project>`).
- matplotlib is now a dependency (report figures).

## 2.9.4 — 17 November 2026

- Fix projects that would not open on another computer: the same atlas
  processed there (or by a DriftlessMap older or newer than 1.4.35, which
  changed how atlas files are written) was refused with "checksum differs for
  atlas_axis_info.pkl". The atlas is now checked by its data (axes, regions,
  template and annotation), whatever way its files were written; a different
  atlas is still refused.
- The 3D meshes and region outlines of an atlas are display caches that every
  computer builds a little differently; they no longer decide whether an atlas
  is the project's.
- Opening a project looks for its atlas in the atlas already loaded and the
  one last used on this computer before asking for a folder.
- The "atlas not found" message names the folder the project was saved with,
  and a wrong choice can be corrected without opening the project again.
- New saves record a content checksum of the atlas files, and atlas files are
  written in one fixed format, so later versions cannot split atlases again.

## 2.9.3 — 5 November 2026

- Fix Undo after a pencil, eraser, lasso or magic wand stroke: it now takes back
  point edits and mapping steps too, newest first, instead of stopping.
- Point clicks are instant again: a point step keeps only the point lists, not a
  copy of the whole document (about 0.4 s per click with a 40 MB object in 2.9.2).
- Point edits no longer push Map, Build and other mapping steps out of the
  10-step undo history; they keep their own history of up to 200 steps.
- Undoing a stroke can no longer be silently reversed when a layer's last point
  is removed.

## 2.9.2 — not released separately (published with 2.9.3)

- Add a visible top Undo button; Ctrl/Cmd+Z walks backward through retained
  annotation, mapping, build and plan steps; Ctrl/Cmd+Shift+Z redoes.
- Record probe/cell point edits before mutation, so even the first point can be undone.

- Move object data and creation/deletion into a document-owned, GUI-free model;
  keep the existing controls as adapters.
- Preserve object IDs and the allocation counter across project save/reopen and undo.
- Extract Export all results orchestration from the main window.
- Deduplicate shared arrays within undo snapshots while preserving independent restores.
- Add object-state, legacy compatibility, history memory and workflow regressions.

## 2.9.0 — 5 November 2026

- Correct prism solid containment, overlapping-tip and fixed-device clearance reporting.
- Reuse scientific planning readouts and pair clearances through a bounded, GUI-free service.
- Run spacing with cancellation and stale-result rejection; avoid anatomy computation for trial poses.
- Separate object archive writing from widgets and run it off the GUI thread; build region surfaces in a worker.
- Decode a requested TIFF pyramid level directly without first decoding the full-resolution plane.
- Exclude PyQt6 6.12.0's malformed typing stubs; desktop bundles use Qt/PyQt6 6.11.0.

# What’s New in DriftlessMap

This cumulative release history is maintained as a single document. New
releases are added at the top; earlier release notes remain below them.

## DriftlessMap 2.8.8

Release, 4 November 2026: space out plans that come too close.

- **Space out…** (Plan section and command palette) tilts plans that come
  too close, such as fibers whose ferrules collide, about their tips. Plans
  stay vertical where they can, ML tilts come before AP tilts, and the
  largest tilt is kept as small as possible. Choose which plans may move,
  the gap to keep (0.3 mm) and the largest tilts (30°); one Undo reverses
  it.
- On the Allen atlas, two vertical fibers whose 1.25 mm ferrules touched
  6.7 mm above the brain are splayed to ML +8° and −9° and keep 0.34 mm
  apart, with their tips where they were.

## DriftlessMap 2.8.7

Release, 4 November 2026: a prism's tip is a corner you can find.

- **A prism's tip is the bottom left corner of its imaging face**, as you
  face the face: Tip AP/ML/DV, the entry and the depth give that corner, and
  the face's bottom edge runs from it to your right. Before, the tip was the
  middle of that edge, which is hard to find on the prism itself.
- Plans saved by 2.8.5 and 2.8.6 open with the prism where it was; only
  their tip moves to the corner.
- **New prisms face posterior** by default.
- Snap tip to region and new plans place the face's middle, as before.

## DriftlessMap 2.8.6

Release, 4 November 2026: probe hardware, as in Pinpoint.

- **A planned Neuropixels probe shows its hardware**: the whole shank, the
  probe base, the flex cable, the connector board (1.0) or headstage (2.0),
  and the dovetail adapter, in gray, in 3D and wherever an atlas page cuts
  them. Sizes come from imec's datasheets and Pinpoint's models.
- **Collisions above the brain are reported**: distances between plans
  include the hardware, so bases or adapters that would touch are named.
- **Hardware** (Surgery and more) shows the probe and its backend, the
  probe only (shanks and base), or nothing.

## DriftlessMap 2.8.5

Release, 4 November 2026: plan optical fibers and microprisms, and a start
screen that gets you to a plan.

- **Plan a fiber or a prism** as you plan a probe: tip (or entry and depth),
  tilts, clicks, snapping, steering, craniotomies and the copied coordinates.
  The device's own size is checked: a fiber's rim and a prism's whole
  footprint must keep out of the regions to keep out of and fit through the
  craniotomy, and the distance to other plans is measured to its surface.
- **Fibers have a ferrule**: 3 mm of fiber below a 1.25 mm ferrule by
  default, all set in Settings; it is drawn gray, its height above the brain is
  given, and ferrules that touch each other are reported.
- **Microprisms have a length and a bevelled bottom**: 1.5 × 1.5 × 3 mm by
  default with a 45° bottom, so the imaging window at the bottom of the face
  is 1.5 × 1.5 mm. A planned prism's readout lists what the window looks
  into, and warns when the window reaches above the brain or the prism is
  too short for its depth. **Face** turns the imaging face.
- Planned fibers and prisms are outlined on the atlas views wherever a page
  cuts them, and listed in `probe_plans.csv`.
- **Fibers and prisms are filled in 3D**, and **Region opacity in 3D** (Regions
  tab) makes the checked regions see-through, so tracks and implants inside
  them show.
- **Smooth regions in 3D**: a checked region is one smooth surface around
  it and its sub-regions, not its layers' coarse meshes drawn over each other.
- **Find regions by typing**: a search box above the Regions tree, and in
  Snap tip to region and Propose's Add… a list that narrows as you type.
- **Regions you plan with are shown**: snapping to a region or adding it to
  Record or Keep out of checks it, so it is drawn on the atlas views and in
  3D.
- **The start screen's planning works before an atlas is loaded**: Plan a
  probe…, Plan a fiber… and Plan a prism… ask for the atlas folder and then
  open the plan. Before, the button only said to load an atlas, and the start
  screen was gone once you had.

## DriftlessMap 2.8.4

Fix release, 4 November 2026: the eight findings of the 2.8.3 review
(`reviews/2.8.3`), all fixed.

- **Proposals check every shank.** For four-shank probes each shank must
  enter through the craniotomy, keep out of the regions to keep out of, stay
  on its side and end in the brain, and the recorded length is the shanks'
  windows together. The final check walks each shank's path voxel by voxel.
- **What you see is what is saved.** A plan change shows at once and counts
  as unsaved work; saving, exporting, undoing or another action stores it
  first, and a new or opened project no longer picks up a change from the one
  before.
- **A failed open keeps the atlas's Lambda**, so the Bregma–Lambda scale does
  not change; when the atlas's distance is unknown, coordinates for the
  animal are reported unavailable instead of unscaled.
- **Contradictions are refused**: a region both to record and to keep out of
  (or a target inside an avoided region) is named, not dropped silently.
- **No tip in a gap**: proposals end in labelled tissue, and gaps the track
  crosses are listed before you use the plan.
- **Parent and child targets** are measured the same in any order.
- **Search results belong to their constraints**: changing one clears them.
- **Steering ends** when you leave the Plan section.
- **Look before you use a proposal**: the selected row is drawn on the atlas
  and in a shank view, with its checks; the search shows progress and can be
  stopped.
- The Plan section is narrower and shorter: settings used less often fold
  under Surgery and more.

## DriftlessMap 2.8.3

Release, 4 November 2026: the last part of the new probe planning, proposals.

- **Propose a plan from the regions to record.** Choose the target regions
  (or take those checked in the Regions tree), regions to keep out of, the
  side, a margin from the midline, the tilts the rig allows and, if wanted,
  the probe's craniotomy. Find plans lists straight tracks through the targets
  with their entry, tilts, depth and the length of each target in the
  recording window; Use this plan makes one the probe's plan.
- The best track comes first, with the best straighter options beside it, so
  a vertical approach is offered next to angled ones that record more.
- **When nothing works, it says why**: how many targets the best track
  reaches, the tilt that would allow one line through all of them, or that
  the lines cross a region to avoid, come too close to the midline, enter
  outside the craniotomy, go deeper than the shank or spread the targets
  beyond the recording window.
- A plan keeps its targets; its readout shows the length of each in the
  recording window, for proposed and hand-made plans alike.
- On the Allen 10 µm atlas, prelimbic and infralimbic cortex on the right give
  a 30° track recording PL 1.40 mm and ILA 1.14 mm, a 20° one, and a nearly
  vertical one entering at AP +2.19, ML +0.21 mm (PL 0.97, ILA 1.17 mm), in
  about 1.6 s.
- The search uses the atlas only: vessels, the sinus and the skull are not in
  it. Check every plan.

## DriftlessMap 2.8.2

Release, 4 November 2026: the third part of the new probe planning, for
surgery.

- **Craniotomies.** Make a craniotomy at a probe's entry, tie probes to it,
  and fit it to hold all their entries. The plan warns when its entry lies
  outside its craniotomy; craniotomies are drawn on the horizontal view.
- **Clearance between probes.** Every planned probe is checked against the
  others from 3 mm above the brain to the tip; closer than 0.3 mm is a
  warning, otherwise the closest probe is named.
- **Arm angles.** Enter the tilts as azimuth and elevation instead of AP and
  ML tilts.
- **Bregma–Lambda scaling.** Enter the animal's measured Bregma–Lambda
  distance (and the atlas's, when the atlas does not record Lambda) to see the
  entry and depth scaled to the animal.
- The copied coordinates and `probe_plans.csv` include the arm angles, the
  craniotomy, the closest probe and the scaled coordinates.
- On the Allen 10 µm atlas, probes to the left and right prelimbic cortex are
  0.90 mm apart; their fitted craniotomy is 1.40 mm across.

## DriftlessMap 2.8.1

Release, 4 November 2026: the second part of the new probe planning.

- **Entry and depth.** Edit a plan by its entry on the brain surface (AP and
  ML) and its depth, as a stereotaxic frame is set; the tilts then turn the
  probe about the entry. Editing by the tip turns it about the tip.
- **Recording window.** Choose the bank of 384 channels a Neuropixels probe
  records (counted from the tip) or every site; the readout gives the
  window's depth range, its sites in the brain, and the length and sites in
  each region.
- **The shank to scale.** Shank and probe plane shows the atlas in the plane
  of the shank's face with the probe drawn in it, and beside it the shank
  from the entry down with its regions, contacts and recording window. Hover
  for names and depths.
- **Steer with keys.** W/S, A/D and Q/E move the tip; Z/X go deeper or
  shallower along the probe; I/K, J/L and U/O turn it; − and + change the
  step; Esc stops.
- **Tip to surface** along the probe or straight down, to set the depth from
  there.
- The copied coordinates and `probe_plans.csv` include the recording window.
- On the Allen 10 µm atlas a probe to prelimbic cortex, 10° medial, 1.97 mm
  deep, records MOs1, MOs2/3, MOs5, ACAd5 and 0.72 mm of PL5 with bank 0 (178
  of its 384 sites in the brain).

## DriftlessMap 2.8.0

Feature release, 4 November 2026: the first part of a new way to plan probes
(`probe_planning_design.md`).

- **Plan a probe by its position and angles.** A planned probe is now a tip
  position (AP, ML, DV from Bregma), an AP tilt, an ML tilt and a roll, set in
  the probe's new **Plan** section in Annotate. Type the numbers, click the
  entry and the tip on any atlas view (the track can now cross slices), or
  snap the tip to a region's centre. There is no Add or Build step.
- **See the plan as you change it.** The entry where the probe first touches
  the brain, the depth to advance from there, the tip and its region, the
  tilt in words, which way the contacts face, and the regions along the
  shank with their lengths, with warnings when the tip is outside the brain,
  the probe is deeper than its shank or it crosses the midline.
- **Drawn on the atlas and in 3D.** Each plan is drawn on every atlas view and
  built as the probe *"<probe> plan"*, with its Region table and exports.
  **Copy coordinates** copies one line for surgery notes; **Export all
  results** writes `probe_plans.csv`.
- Plans are saved with the project and each change can be undone. A probe can
  have a plan and a track from sections, built side by side for comparison.
- On the Allen 10 µm atlas, snapping a plan to the prelimbic area puts the tip
  at AP +2.30, ML +0.43, DV −2.33 mm (layer 5) under MOs and ACAd; the
  readout updates in about a millisecond.

## DriftlessMap 2.7.0

Feature release, 3 November 2026.

- **New project in the same window.** New project in the Project step (and
  File > New project, Ctrl+N) closes the current project, asking to save
  unsaved work first. You can keep the loaded atlas, which is not read again,
  or close it too. File > New window moved to Ctrl+Shift+N.
- **Plan a probe after loading an atlas.** The start screen's Plan a probe
  went away once an atlas was loaded. The Project step's Atlas card now has
  Plan a probe on this atlas…, which goes to Annotate with a probe ready to
  mark.
- **Brightness per channel above the section image.** A strip above the
  histology image has one brightness slider per channel, with Auto and Reset.
  It stays in step with the Section step's controls and is saved with the
  project.
- **Show and hide the side panels.** Steps (left of the view bar) and Objects
  (right) show or hide the side columns one at a time; Focus still hides both.
- **Fix: Brightness ran backwards.** In the Section step, moving Brightness to
  the right made the image darker; it now makes it brighter.

## DriftlessMap 2.6.3

Fix release, 3 November 2026; the last fix from the 2.6.0 review.

- **TIFF pages are read once.** Adding each page of a stack as its own section
  read the whole stack again for every page. It is now read once; on a
  60-page, 480 MiB test stack this took 5.0 s instead of 11.4 s, and the peak
  memory used was about half.
- **Progress and Stop for Add sections.** A progress window names each section
  as it is added; Stop after this section ends the batch safely. If the file
  changes while its pages are added, the rest are not added.

## DriftlessMap 2.6.2

Fix release, 3 November 2026; more fixes from the 2.6.0 review.

- **Checkerboard no longer changes the saved preview.** With Checkerboard on,
  saving the project or exporting the layer stored the checkerboard instead of
  the warped section. Blink and Checkerboard now only change what is shown;
  they end when you leave the Register step.
- **Repair keeps the object selected.** In Results, Update mapping selected
  the remade part instead of the object being repaired, which hid Build again.
  The object now stays selected through every repair step, also when the
  section changes.
- **Repair moves from section to section.** When several sections changed,
  Update mapping kept returning to the first one. It now takes each changed
  section once, in order, says which is next and how many are left, and offers
  Build again when all are mapped again. A part whose mapping no longer exists
  no longer hides a section that changed.
- **The review checklist applies everywhere.** Mark review complete from the
  command palette no longer skips the checklist.

## DriftlessMap 2.6.1

Fix release, 3 November 2026; the first fixes from the 2.6.0 review.

- **A changed atlas folder cannot replace the loaded atlas.** If the loaded
  atlas's files were replaced in their folder, loading that folder again
  accepted the new files under the project's results (they were compared with
  themselves). Now nothing replaces the loaded atlas once its own files have
  changed or gone; restore them, or save and reopen the project.
- **Results from older stored sections are "not verified", not "current".** A
  section stored by 2.5.2 or earlier has no record of its registration, so its
  results were shown as current. They are now marked not verified, in Results,
  the step list and exports, until you open that section once.

## DriftlessMap 2.6.0

Feature release, 3 November 2026: the usability improvements from the 2.5.0
review.

- **A section bar above the images** shows which section is open (and which
  page of a multi-page file) and switches sections without leaving the step
  you are in (Ctrl+PgUp / Ctrl+PgDown).
- **One annotation pipeline.** For cells, expression, contours and drawings,
  Annotate shows Mark → check registration → map → make parts → build →
  inspect, and one button does the next step.
- **Repair out-of-date results from Results**: it lists the sections an
  object came from, with their status, and offers Open the section, Review
  registration, Update mapping and Build again.
- **Smaller windows**: the step list shows only numbers below 1200 pixels.
- **Long operations**: rat atlas processing names its stages, failed
  downloads can be retried, and a folder whose processing stopped part-way is
  recognised.
- **Add several sections at once**, in natural name order, and optionally
  each page of a multi-page TIFF as its own section.
- **Visual review**: a short checklist before Mark review complete, and Blink
  and Checkerboard to compare the warped section with the atlas.
- **Channel controls**: All / None for Adjust, Show and Register; colour names.
- **Predictable undo**: Edit > Mapping history lists what Undo and Redo would
  take back, and you are told when switching sections clears it.
- **Getting started**: the empty window offers three ways to start, every
  atlas download is visible, and the manual opens with a quick start.

## DriftlessMap 2.5.8

Release of 3 November 2026, the last of the fixes from the 2.5.0 review.

- **Save saves.** In the 2.0 interface, **Save project** (Ctrl+S) now saves to
  the open project's file without asking, as in other applications; **Save
  project as…** (Ctrl+Shift+S) is new. **Save portable copy…** writes a copy
  and leaves the open project's file as it is (it used to make the copy the
  open project), and it no longer has Ctrl+Shift+S.
- **Warnings are kept.** A warning used to vanish as soon as a later message
  (often "saved") replaced it. Warnings and errors are now counted at the
  bottom (*⚠ 2 messages*); click the count, or choose *Messages of this
  session*, to read and copy every message of the session.
- **Small windows.** At the smallest window size the Annotate step was wider
  than its column, so some buttons were cut off; button rows now wrap, and in
  a window narrower than 1360 pixels the objects and layers column folds away
  (View > Show objects and layers brings it back). The view buttons keep
  their names.

## DriftlessMap 2.5.7

Fix release, 3 November 2026. **Probe planning.**

- **Four-shank probes facing Left or Right are placed correctly.** With the
  sites facing sideways, the four Neuropixels 2.0 shanks lie one behind the
  other (along AP in a coronal view), as the preview showed, but the planned
  parts were made side by side across the view. They are now made where the
  preview puts them. The preview also mirrors custom layouts correctly for the
  *In* face.
- **Re-planning a probe replaces its plan.** Adding new points to a planned
  probe gave it a second part, and building then failed; the new points now
  replace the earlier plan.
- **The site face shown is the one used.** After loading a section, the probe
  could keep using the planning face while showing an after-surgery face.
- **Changing the site face clears placed points**, as changing the probe type
  does; they used to stay, hidden, and were still used.
- **Linear-silicon probes need their design.** Selecting Linear-silicon used
  the previous type's geometry until the designer was opened; points can now
  be added only after the probe is described.
- **Neuropixels 2.0's four-shank layout is not reused for another type** with
  the multi-shank switch on.

## DriftlessMap 2.5.6

Fix release, 3 November 2026.

- **Portable copies treat every section's original alike.** If the original
  image of a section that was not open had changed on disk, a portable copy
  was saved without it, and the warning was replaced by "saved successfully".
  Now the portable save is refused for any section whose original changed
  (as it already was for the open section), naming the section; a normal
  save keeps its saved image. Notes from a save (an original that could not
  be found, a changed file not linked) now stay in the final message.
- **Suggest landmarks gives the same landmarks every time** for the same
  section and atlas slice. They varied slightly between runs because of how
  the registration library used several processor threads. It now takes
  about 10 s instead of 4 s for a 1600 × 1200 section.

## DriftlessMap 2.5.5

Fix release, 3 November 2026. **A project keeps the atlas its results were
made with.** Loading a different atlas into a project that already had
landmarks, mappings or objects replaced the atlas under them: the results kept
their coordinates but were then reported, and exported, as belonging to the
new atlas (even one of the same size with other voxels or regions). That is
now refused with an explanation. Loading the same atlas again, or an identical
copy of it from another folder, still works. To use another atlas, save the
project and start a new one with **File > New window** (Ctrl+N), new in the
2.0 interface.

## DriftlessMap 2.5.4

Fix release, 3 November 2026.

- **An unfinished implant outline stays with its section.** An outline left
  unfinished on one section could be finished on another after switching
  sections. Now opening another section pauses it, and it continues when you
  open its own section again, also after saving and reopening.
- **Another page of an image file is another registration.** For a TIFF with
  several pages (or a file with several scenes or planes), moving to another
  page kept the review and the mappings current, although the anatomy shown
  had changed. They are now out of date until you return to that page.
  Reviews and mappings of such files made earlier did not record the page and
  show as out of date once; review them again. Single images are unaffected.

## DriftlessMap 2.5.3

Fix release, 3 November 2026. **Out-of-date results stay out of date when you
open another section.** If a section's landmarks, page or tilt changed after
it was mapped, the objects built from it were flagged only while that section
was open: opening another section (or saving with another section open) made
them look current, and exports gave no warning. Each section's registration is
now kept when it is put away, so the objects stay flagged, and the message
says to open that section, update its mapping and build again. Sections saved
by earlier versions are checked once they have been opened and put away again.

## DriftlessMap 2.5.2

Fix release, 3 November 2026; the first fixes from the 2.5.0 review.

- **Removing a section keeps the other sections' parts.** Removing a section
  with its results deleted a whole built object made from several sections,
  so the other sections' parts were lost until mapped again. The built object
  is now taken apart and only the removed section's part goes; build it again
  from the rest.
- **Rat atlas files are checked by their bytes.** Files already in the folder
  were trusted because an earlier download had recorded the right checksum;
  now each file is hashed against the published release before it is reused
  or processed (about half a second for the Waxholm files), in both
  interfaces.
- **Escape no longer closes a busy download dialog** (rat and Allen); it now
  asks you to wait, as the Close button does.

## DriftlessMap 2.5.1

Fix release, 3 November 2026.

- **Probes and cell points on the rat atlases.** Building a probe or loading
  external cell points on a Waxholm or SWC atlas stopped with "The atlas has no
  axis metadata" (the Waxholm download never wrote that file, also under
  HERBS). Processing now writes it. For a rat atlas folder processed earlier,
  open its download again, choose the folder and click **Process and open
  atlas**; the downloaded files are reused.
- **Cropped slice-atlas plates** no longer turn black.
- **The Atlas Processor** accepts a mask stored with one extra fourth frame,
  such as the Waxholm brain mask.
- **Every tutorial is updated** for the 2.0 interface, with new screenshots:
  atlases (rat downloads, your own atlas, slice atlas plates, coordinates),
  automatic section matching and landmarks, the five probe tutorials, external
  cell points and installation. See the [tutorial index](Tutorial/README.md).

## DriftlessMap 2.5.0

Feature release, 3 November 2026. **Rat atlases.**

- **Waxholm v4.01.** The Waxholm Space rat atlas download now fetches the
  newest annotation, version 4.01 (224 regions, Kleven et al. 2023), with its
  own region hierarchy. NITRC asks you to accept its terms (CC BY 4.0; cite
  the atlas) before downloading, and the dialog shows them.
- **SWC female rat atlas.** A new download: the Sainsbury Wellcome Centre
  female rat template (serial two-photon microscopy, Lister Hooded) registered
  to Waxholm Space, with the same Waxholm regions, Bregma and Lambda. Its
  template looks more like a histology section than the MRI template.
- **New download dialogs** in the 2.0 interface (Project > Atlas tools), like
  the Allen one: choose a folder, see each file's progress, skip files already
  downloaded, then process and open the atlas.
- Every rat atlas file is checked against a known SHA-256 checksum.
- The Allen download dialog no longer squeezes its download rows on top of each
  other.
- Folders downloaded earlier (Waxholm v4) keep working; download v4.01 into a
  new folder. A new tutorial, *Downloading the rat atlases*, walks through
  both with screenshots.

## DriftlessMap 2.4.4

Fix release, 3 November 2026. **Deleting mapped marks leaves nothing behind.**
If you put mapped marks back on the section with Edit marks, deleted all of
them and mapped again, nothing happened: the old mapping, its part and any
object built from it stayed and were still shown as current. Now that removes
the mapping and the parts made from it, for cells, probes, drawings, contours,
expression and implant outlines. A built object that contained one of those
parts (a probe or implant built from several sections, for example) is taken
apart into its remaining parts, so building it again cannot bring the removed
part back. The new **Remove mapping** button under *Mapped marks on this
section* does the same directly. Undo mapping step brings everything back.

## DriftlessMap 2.4.3

Fix release, 2 November 2026. **The frame follows your landmarks.** The four
corner points (and side points) used to pin the section's image corners to the
atlas image corners, which contradicts the landmarks whenever the section
covers only part of the atlas slice: the tissue between the outermost
landmarks and the edge was stretched far outside the brain. The frame is now
placed where the landmarks put the section's edges, once three pairs are
placed and whenever pairs are proposed, added, moved or deleted. On the two
prefrontal test sections, the share of warped tissue outside the atlas brain
fell from 46% and 35% to under 4%. Match Boundaries / Fit frame to tissue uses
the same fit. Saved projects keep their frame until their landmarks change.

## DriftlessMap 2.4.2

Fix release, 2 November 2026.

- **Landmark dots are red** by default, so they stand out on brightfield
  sections; they were gray. Projects that kept the old gray default open red;
  a color you chose is kept.
- **Touching regions get clearly different colors.** The atlas colors related
  regions alike (the prelimbic and infralimbic areas, which touch, were both
  green). Regions whose colors are too close to a touching region's now move to
  the nearest clearly different color; most regions keep the atlas color, and
  an area's layers keep one color.

## DriftlessMap 2.4.1

Fix release, 2 November 2026. When exported results are out of date, the
export message (and the Results step) now says why for each object and which
section it concerns: the landmarks, page or tilt of a named section changed
after it was mapped, a section was mapped again after the object was built, or
the implant's settings changed. Each reason says what to do. Everything listed
for 2.4.0 below is included.

## DriftlessMap 2.4.0

Feature release, 2 November 2026. The first release since 2.0.0: it also
contains everything listed below for 2.0.1 to 2.3.0, which were not published
separately.

**Several sections in one project.** A project now keeps every section you
load instead of replacing the previous one. Each section keeps its own image
(after rotations, flips and crops), display, registration channels, pixel
size, landmarks and mesh, review, atlas plane, page and tilt, marks and layers.
The Project step's **Sections** card lists them. **Add section…** adds one;
**Open** returns to a section exactly as you left it, so **Edit marks**,
**Update mapping** and mapping again (which replaces that section's earlier
part) work as for the open section. **Rename…**, **Move up/down** and
**Remove…** are also there; Remove asks whether to keep the section's mapped
results. The classic interface has **File > Sections…**. Implants, probes and
objects are built from the mapped parts of all sections.

Projects save every section, with its exact image, and find each section's
original file again by checksum when it is opened. Portable copies carry every
section's original. **Export all results** adds each section's working image
(lossless TIFF), its landmarks and its atlas placement (`sections/`). Projects
from earlier versions open as one section; results mapped from their earlier
sections are kept. Projects saved by 2.4 use project schema 4, which 2.3 and
earlier cannot open: keep a copy of important projects.

## DriftlessMap 2.3.0

Feature release, 2 November 2026.

Built fibers and microprisms appear on the atlas. Wherever the page shown in the
coronal, sagittal or horizontal atlas view cuts a built implant, its
cross-section is outlined and lightly filled in the implant's colour. This works
at any tilt and follows the pages as you move through them. **Show on atlas** in
the Implants card moves the pages to the fiber's tip or the prism's bottom. The
eye in the Objects list hides the drawing.

## DriftlessMap 2.2.0

Feature release, 2 November 2026.

**Focus** gives the atlas and section the whole window. The Focus button (top
right of the view bar), View > Focus on images, or Shift+Cmd+F on macOS
(Ctrl+Shift+F elsewhere) hides the step list, the step panel and the
objects/layers panel. The same again brings them back. Tool options above the
image stay available, so you can mark points while focused.

## DriftlessMap 2.1.2

Fix release, 2 November 2026.

- Find atlas section no longer ranks first a slice at the edge of the brain
  that holds only a sliver of it. Such a slice could win on a few well-matching
  pixels: in a reported sagittal case it lay 5.16 mm lateral and came first,
  rated medium. Internal anatomy now counts only as much of the section as lies
  inside the slice's brain. On sections cut from the atlas, where the right
  page is known, sagittal errors fell from up to 4.7 mm to 0.17-1.2 mm;
  coronal results were unchanged.
- Each candidate shows its confidence as a number out of 100 with the level
  ("confidence: medium (62/100)"), on its own line so it is no longer cut off.
  Below 50 is low, 50-79 medium, 80 and above high.

## DriftlessMap 2.1.1

Fix release, 2 November 2026.

The probe and implant controls say how to take work back. **Mark track** and
the point count say that Undo (Cmd+Z on macOS, Ctrl+Z elsewhere) removes the
last point, one at a time. **Map this section** and **Build** name **Undo
mapping step** (Edit menu) and **Edit marks**. **Delete…** says that Undo
mapping step restores a deleted probe or implant. A line under the probe buttons
repeats this.

## DriftlessMap 2.1.0

Feature release, 2 November 2026.

Sagittal sections show their hemisphere. A sagittal page has no left-right axis
within it, so the page alone decides the hemisphere. The Match step and the
canvas header now name it (for example "Right hemisphere, 0.11 mm from the
midline"). **Other hemisphere** jumps to the page at the same distance on the
other side. When the section's file name says left or right and the page shown
is in the other hemisphere, the Match step says so.

## DriftlessMap 2.0.2

Fix release, 2 November 2026.

- Atlas and section are shown at equal widths when a section or an atlas is
  loaded. Until now the section view could open as a narrow strip beside the
  atlas until it was dragged wider.
- Channels that a file colours but does not name, as in an ImageJ composite, are
  named after their colours (for example Blue, Green, Orange, Red). Until now
  they got the 1.x names Gray, Red, Green and Blue, which did not match their
  colours. Files with neither names nor colours keep those 1.x names.

## DriftlessMap 2.0.1

Fix release, 2 November 2026.

Brightness and contrast in the Section step now change the channels you see.
Until now they changed one selected row, the first channel unless another was
picked, so with that channel hidden nothing on screen moved. Each row now has an
**Adjust** tick. The ticks follow **Show** until you choose yourself, and with
several ticked, Brightness, Contrast, Min, Max, Gamma, Auto and Reset change them
all together. The window title and step list show the version instead of
"2.0 preview (development build)".

## DriftlessMap 2.0.0

Stable release, 29 October 2026.

DriftlessMap 2.0 brings the redesigned interface, which opens by default and
guides each section through Project, Section, Match, Register, Annotate and
Results. It reads multichannel microscopy directly (up to 16 channels, TIFF
hyperstacks and series) and registers on explicitly chosen channels. It suggests
the matching atlas section at the section's real size, so sections missing a part
are placed where they belong, with a confidence level for each candidate, and
proposes starting landmarks. It records human review of each registration and
what every result was mapped with, and offers undo for mapping and building.
Optical fibers and microprisms are reconstructed with probes in one Implants
list, and Results > Export all results writes everything into one folder. The
histology and atlas views show scale bars, and TIFF pixel sizes are read from the
file. Projects reopen where you left off, and projects from 1.6.1 open unchanged.

This release combines release candidates 2.0.0rc1 to 2.0.0rc16, listed below.
Install with `pip install driftlessmap`, or download the Windows ZIP or macOS DMG
from the 2.0.0 release on GitHub. The classic interface remains available with
`--classic`. Projects saved by 2.0 use project schema 3, which 1.6.1 and earlier
cannot open: keep a copy of important 1.x projects. The installers and real-data
migration have not yet been validated on clean machines (see
`release_validation.md`); please report problems on GitHub.

DriftlessMap grew out of HERBS, now a legacy project. Its developers are
acknowledged in the [HERBS legacy note](ORIGINS.md), which also lists what is
kept for HERBS data; the HERBS CookBook is no longer included.

## DriftlessMap 2.0.0rc16

Release-candidate fix, 29 October 2026.

Find atlas section copes with sections missing part of the brain. Until now the
section's outline was scaled to fill each atlas slice, so a section that had lost
its ventral part was stretched over the whole slice and the suggested depth could
be millimetres off. The section is now placed inside each slice at its real size,
allowing for tissue shrinkage (up to about a third) and flattening; a cut or torn
edge costs little. On sections cut from the atlas with 35 % of the ventral part
removed, the depth was found within 110 µm (previously off by up to 5.2 mm). If
the image records no pixel size you are asked for it; with I don't know the
section is sized to each slice instead and confidence is at most medium. The
dialog shows the tissue size relative to the atlas. A search now takes about 15-25
seconds. Not yet checked on real sections with known positions.

## DriftlessMap 2.0.0rc15

Release-candidate fix, 29 October 2026.

The histology and atlas views show a scale bar that keeps a round length as you
zoom. DriftlessMap now reads the pixel size recorded in TIFF files (OME, ImageJ
calibration, or resolution in centimetres), so the ruler measures in micrometres
for TIFFs too. When a file records no size, Image > Pixel Size (Section step:
Pixel size…) lets you enter it; the entry is saved in the project and offered
again for the next image. Default 72-600 dpi tags written by image editors are not
mistaken for a pixel size.

## DriftlessMap 2.0.0rc14

Release-candidate fix, 28 October 2026.

Each suggested atlas section now shows a confidence level (high, medium or low)
next to its score, with the reasons when you hover over it. The score only ranks
candidates against each other; confidence says whether the best one can be
trusted, from how well the internal anatomy agrees with the atlas and how narrowly
the depth is determined. A good outline fit alone no longer looks convincing,
since wrong pages often fit the outline well. The thresholds come from sections
cut from the atlas and still need checking on real sections with known positions.

## DriftlessMap 2.0.0rc13

Release-candidate fix, 28 October 2026.

Propose Landmarks gives nearly the same landmarks for the same section. The
intensity refinement could settle on quite different fits for practically the
same image, so landmarks on a whole-slide sagittal section moved by up to
0.8 mm when the section was analysed at a slightly different size. The
refinement is now fitted three times on slightly different samplings of the
section and keeps only the movement the fits agree on; the same points now
move by a few pixels. Accuracy on a known deformation is about the same
(slightly better on average). Proposing landmarks takes a few seconds longer.

## DriftlessMap 2.0.0rc12

Release-candidate fix, 28 October 2026.

The section no longer disappears after Crop to lasso or Make cleaned copy. The new
image layer started in the Overlay blend mode, which turned the whole section
black; it now adds its channels like the original image. The blend mode can still
be changed in the Layers list.

## DriftlessMap 2.0.0rc11

Release-candidate fix, 28 October 2026.

Brightness, contrast, range and gamma respond smoothly on large images. Each
slider step on a 5990 x 4147 section took over half a second because every pixel
was recoloured; channels are now coloured at the resolution the screen shows
(about ten times faster), and zooming in still shows full resolution. Images with
more than four channels now show every channel added together; channels five and
up were drawn over the others.

## DriftlessMap 2.0.0rc10

Release-candidate fix, 28 October 2026.

File dialogs remember where you work. Open, save, export and folder dialogs start
in the folder you last chose in any of them, also after restarting DriftlessMap,
instead of your home folder. Dialogs that start at the current image's or
project's folder keep doing so.

## DriftlessMap 2.0.0rc9

Release-candidate fix, 28 October 2026.

Regions checked in the Regions list appear in the 3D view, for example prelimbic
as its layers. The 2.0 interface has a Show checked regions in 3D option, on by
default; the classic Show in 3D view button now also shows regions checked before
it was pressed and hides them again when it is released.

## DriftlessMap 2.0.0rc8

Release-candidate fix, 28 October 2026.

Saving works on Windows again. Projects, layers and Export all results failed
there with "Unable to save DriftlessMap file: [Errno 9] Bad file descriptor".
Switching the 3D view between dark and light mode no longer raises an error.

## DriftlessMap 2.0.0rc7

Release-candidate fix, 28 October 2026.

Deleting a probe removes its marks from the screen. Marks that had been mapped
stayed drawn on the section and the atlas although they were gone from the
project, which made further editing confusing. Mapped marks now leave the live
drawing (the kept-marks overlay shows them), parts take their atlas marks off the
atlas, and deleting a probe also discards the marks still being placed for it.

## DriftlessMap 2.0.0rc6

Release-candidate fix, 28 October 2026.

Suggest Landmarks is fast on whole-slide sections. A 11520 x 5990 three-channel
sagittal section took several gigabytes of memory and could run for a minute or
fail on smaller computers; it now takes about two seconds, because large sections
are analysed on a copy of at most 2048 pixels per side (finer than a 10 um atlas
for a whole brain) while landmarks are still placed at full resolution. Preparing
registration channels is faster for large images too.

## DriftlessMap 2.0.0rc5

Release-candidate fix, 28 October 2026.

Buttons respond the moment they are clicked. The busy cursor appears at once,
progress windows open within a fraction of a second, and Suggest Landmarks and
Find atlas section prepare large images behind their progress window instead of
freezing the window first. Clicks made while DriftlessMap is busy are ignored
instead of running the action again afterwards.

## DriftlessMap 2.0.0rc4

Release-candidate fix, 28 October 2026.

Finding the atlas section asks which plane the section is cut in (coronal,
sagittal or horizontal) and searches only that plane. Comparing outlines alone had
matched a frontal coronal section to the edge of a sagittal slice. In the 2.0
interface the Section plane is chosen in the Match step and is read from the file
name when it says coronal, sagittal or horizontal; Not sure still compares all
three planes.

## DriftlessMap 2.0.0rc3

Release-candidate fix, 28 October 2026.

Crop to lasso works as expected. Clicking on or near the first point of a lasso
closes it at any zoom, clicking another drawn point no longer erases the lasso,
and Crop to lasso closes an open lasso of three or more points itself instead of
doing nothing. Without a lasso it says what to do. The same applies to the slice-
atlas crop.

## DriftlessMap 2.0.0rc2

Release-candidate fix, 28 October 2026.

Switching between the light and dark themes is about five times faster. The theme
is now applied to the DriftlessMap window instead of to the whole program, which
had restyled every hidden menu and colour dialog on each switch; dialogs and other
separate windows take the theme when they open and follow later switches.

## DriftlessMap 2.0.0rc1

Release candidate, 28 October 2026. The stable release remains 1.6.1 until 2.0.0.

DriftlessMap 2.0 brings the redesigned interface, which now opens by default and
guides each section through Project, Section, Match, Register, Annotate and
Results. It reads multichannel microscopy directly (up to 16 channels, TIFF
hyperstacks and series) and registers on explicitly chosen channels. It suggests
the matching atlas section (brightfield included) and starting landmarks, records
human review of each registration and what every result was mapped with, and
offers undo for mapping and building. Optical fibers and microprisms are
reconstructed with probes in one Implants list, and Results > Export all results
writes everything into one folder. Projects reopen where you left off, and projects
from 1.6.1 open unchanged. Propose Landmarks is more accurate and gives the same
result on every computer.

Install with `pip install --pre driftlessmap`, or download the Windows ZIP or
macOS DMG from the 2.0.0rc1 pre-release on GitHub. The classic interface remains
available with `--classic`. Projects saved by 2.0 use project schema 3, which 1.6.1
and earlier cannot open: keep a copy of important 1.x projects.

## DriftlessMap 2.0.0a27

Development preview, 28 October 2026 (`v2-implants` branch; not a stable release)

**The 2.0 interface opens by default.** Starting DriftlessMap, from the command
line or the desktop application, now opens the redesigned interface. To use the
classic interface, start with `--classic`, set `DRIFTLESSMAP_INTERFACE=classic`, or
choose Help > Open the classic interface.

## DriftlessMap 2.0.0a26

Development preview, 28 October 2026 (`v2-implants` branch; not a stable release)

**Protect unsaved work.** Save prompts now check the complete saved work, including
implant specifications and outlines, unfinished outlines, probe planning, object
contents, every annotation and exact image samples. Idle status refreshes no longer
scan large rasters. If a project cannot be opened completely, the previous document,
unsaved edits and undo history are restored from memory, even when its source image
is unavailable. Probe settings that cannot be restored no longer stop a project
opening; the rest of the project opens and a message says so.

**Keep scientific status accurate.** Registration review and mapping status now
include triangle connectivity. Earlier review fingerprints require a fresh review;
existing results remain available, and marks mapped in earlier previews stay current
while their registration is unchanged. Changing an implant's specifications marks its
built result out of date until rebuilt. The implant table includes a `status` column,
and object exports retain the stale status.

**Reliable rename and undo.** Renaming a probe updates its retained part names and
mapping records, so rebuilding and updating the section keep the renamed probe.
Undo and redo share their memory budget; an operation too large to retain establishes
a history barrier instead of exposing snapshots from before that operation.

## DriftlessMap 2.0.0a25

Development preview, 28 October 2026 (`v2-implants` branch; not a release)

**Pick up exactly where you left off.** Saving a project half-way through now reopens it in the same place: the same step and view, the selected implant or probe, probes added but not yet mapped, track points marked but not yet mapped, Mark track switched back on, and an outline you were still drawing (keep clicking to finish it). Adding a probe now counts as an unsaved change.

**Fixed: a project could not be reopened completely** after a drawing or contour tool had created an empty layer (for example a pencil click without a stroke); opening stopped part-way with an `isfinite` error. Such projects, including ones saved by earlier versions, now open, and new saves store the empty layer correctly.

## DriftlessMap 2.0.0a24

Development preview, 28 October 2026 (`v2-implants` branch; not a release)

**Region boundaries on the atlas.** **View > Show region boundaries** (shortcut B) outlines the atlas regions, without names, on the atlas view. The outlines are now drawn as light-blue lines instead of being added to the image as white, so they stay visible over a bright brightfield section warped onto the atlas (Section on atlas), and the 1.x **Show Boundary** button gets the same lines.

## DriftlessMap 2.0.0a23

Development preview, 27 October 2026 (`v2-implants` branch; not a release)

**One Implants list, one export.** Probes are now added and listed in the Implants card with fibers and microprisms; selecting a probe shows its controls (Mark track, Map this section, Build, Probe settings) in the same card, and the separate Probes card is gone. The implant table adds a summary row for each built probe (tip, region, depth, tilt). **Results > Export all results…** writes everything available into one new folder: a copy of the project, every built object, each probe's localisation CSVs, the implant table and the layers; the single exports remain under Individual files. The Add implant dialog no longer clips its text.

## DriftlessMap 2.0.0a22

Development preview, 27 October 2026 (`v2-implants` branch; not a release)

No more "numba library could not be loaded" warnings in the terminal: pyqtgraph's optional numba acceleration is now only turned on when numba is installed (it is not a DriftlessMap requirement, and is often unavailable for the newest Python).

## DriftlessMap 2.0.0a21

Development preview, 27 October 2026 (`v2-implants` branch; not a release)

Dragging the atlas page slider now follows the mouse: pages are drawn during a continuous drag instead of only when the mouse pauses, and each page is copied out of the atlas once, so a page of the 10 µm atlas draws in about 25 ms instead of over 250 ms.

## DriftlessMap 2.0.0a20

Development preview, 27 October 2026 (`v2-implants` branch; not a release)

- **Fixed: the suggestion dialog showed and offered the wrong orientation.**
  Its header, section thumbnails and "Rotate/flip the histology" checkbox used
  the orientation with the best outline alone (for example "rotate 180°"),
  while the suggestions used the orientation chosen afterwards. The report
  now carries the chosen orientation, so the dialog shows and applies the
  same one.
- **Upright by default.** Coronal and sagittal sections are kept upright
  unless a rotated or flipped orientation matches the outline better by more
  than 0.05; smaller differences are noise. Of two mirror images the
  unflipped one is used, since the hemisphere is chosen in the dialog.

## DriftlessMap 2.0.0a19

Development preview, 27 October 2026 (`v2-implants` branch; not a release)

- **Checked on the Allen 25 µm atlas** with a brightfield frontal section:
  the suggestion is now upright (it was upside down) and lands among the
  anterior pages where the lateral ventricles sit low near the midline.
- **Faster depth ranking.** Depth is ranked in two passes: every few pages,
  then page by page around the best eight. Close orientations are told apart
  on every few pages before the winner is ranked in full. On the Allen 25 µm
  atlas the search takes about 12 s.

## DriftlessMap 2.0.0a18

Development preview, 27 October 2026 (`v2-implants` branch; not a release)

- **Upside-down suggestions.** Find atlas section chose the section's
  orientation from its outline alone, and many outlines (frontal sections in
  particular) look nearly the same upside down. Orientations whose outlines
  match within 0.03 are now compared by internal anatomy, and the upright one
  (dorsal side on top, possibly mirrored) is preferred unless another matches
  clearly better.
- **Smooth atlas slider at 10 µm.** Reading one coronal page of a 10 µm atlas
  takes 70–130 ms, because coronal pages are scattered through the volume.
  While the slider is dragged, a page sampled to at most 400 pixels is shown
  (about 2 ms); the full page is drawn when the slider is released.

## DriftlessMap 2.0.0a17

Development preview, 27 October 2026 (`v2-implants` branch; not a release)

- **Brightfield sections in Find atlas section and Suggest landmarks.** The
  tissue outline was found by assuming tissue is brighter than the
  background, as in fluorescence. On brightfield sections (dark tissue on a
  white slide) the whole image was taken as tissue, so every outline
  comparison, and the suggestions, were meaningless. Brightfield sections are
  now recognised from their bright border, uneven illumination is flattened
  (a smooth background surface is fitted and subtracted), and the section is
  compared as bright tissue on a black background, like the atlas template.
- **Fixed:** sections whose tissue touches two opposite image edges had the
  background on one side counted as tissue when holes were filled.

## DriftlessMap 2.0.0a16

Development preview, 27 October 2026 (`v2-implants` branch; not a release)

- **Faster Find atlas section on fine atlases.** The search now runs on a
  copy of the atlas sampled to at most 560 voxels per side (a 10 µm Allen
  atlas is searched at 30 µm), because every comparison is made on a small
  normalised image anyway. Each suggested depth is then refined page by page
  at full resolution, so suggestions are still full-resolution pages. On a
  synthetic atlas the size of Allen 10 µm the search went from 49 s to 6 s
  with the same suggested page. Atlases of 25 µm and coarser are searched
  exactly as before.

## DriftlessMap 2.0.0a15

Development preview, 27 October 2026 (`v2-implants` branch; not a release)

- **Implants card (2.0 preview, Annotate step).** Add optical fibers and
  microprisms with their specifications (Neuropixels probes are listed too and
  keep their Probes card). For each section: **Draw outline** (click around
  the track, click the first point to close, drag corners to correct) or
  **Propose** (click inside a bright track; the outline stays inside the
  brain and is declined where the track is as bright as the tissue), then
  optionally **Mark tip** / **Mark bottom edge**, and **Map this section**.
  **Build** shows the report in the card; **Report…**, **Show in 3D** and
  **Export table…** follow.
- Mapped implant outlines stay on the section as dashed lines and appear in
  the mapped-marks list with their status; the step rail counts implants and
  unmapped outlines. Results > Export saves all fibers or prisms and the
  implant table. Commands: Add implant, Draw implant outline, Map implant
  outline, Build implant, Export implant table.
- See Manual Section 12.7 and `implants_design.md`.

## DriftlessMap 2.0.0a14

Development preview, 27 October 2026 (`v2-implants` branch; not a release)

- **Implants in the engine.** Fibers and microprisms are mapped from outlines
  on the loaded section: the outline is resampled, mapped with the current
  registration and placed in 3D, recorded as a mapping record (so it is kept,
  labelled out of date, updated, edited and undone like other mapped marks),
  and the section's part is made at once; mapping again replaces it.
- **Build** fits the implant to all its parts as a `merged fiber` or
  `merged prism` object carrying the full report; rebuilding restores and
  reuses the parts. Building, mapping and deleting an implant are undoable.
- Projects save the implants and their unmapped outlines; older projects open
  with none. Fibers and prisms show in 3D as a cylinder or block with their
  mapped outlines, have their own icons and report window, export as
  `.dmapobj` (importing one adds it to the project's implants), and export
  to a one-row-per-implant CSV.

## DriftlessMap 2.0.0a13

Development preview, 27 October 2026 (`v2-implants` branch; not a release)

- **Implant model: optical fibers and microprisms.** A new GUI-free module
  (`driftlessmap/implants.py`) defines fibers (diameter, NA) and microprisms
  (width, depth, imaging face) with validated specifications, and fits them to
  section outlines mapped to the atlas, from coronal or sagittal sections.
- **Fiber fit:** the axis through the outlines and the tip (the deepest
  outline point along it, or a marked tip), with its ML/AP/DV and region,
  entry point, depth below the brain surface and tilt.
- **Microprism fit:** the bottom DV (centre and corners), the ML of the
  medial edge, lateral edge, centre and imaging face, the AP extent and the
  regions just outside the face.
- Reports warn about single sections, outlines much wider or narrower than
  the fiber, prism outlines off their specified size, and extents limited by
  section spacing. Mapping records accept implant outlines (kinds `fiber` and
  `prism`).

## DriftlessMap 2.0.0a12

Development preview, 27 October 2026 (`v2-redesign` branch; not a release)

- **Undo and redo mapping steps.** Map (Accept and Transfer), Update mapping,
  Make parts and Build can be undone and redone as whole steps: section marks,
  atlas marks, mapping records, parts, built objects and review state are
  restored together. **Edit > Undo** *step* (Ctrl+Alt+Z) and **Redo** *step*
  (Ctrl+Alt+Shift+Z) name the step, for example "Undo Map cells".
- The last 10 steps are kept within 500 MB, with masks compressed; a step too
  large for the budget says so. Steps that change nothing are not recorded.
  Loading a section or opening a project starts a new history, which is not
  saved. The existing Ctrl+Z history for drawing and erasing is cleared by a
  mapping step, since it describes marks that step replaced.
- This completes the Phase 3 design (`phase3_mapping_design.md`).

## DriftlessMap 2.0.0a11

Development preview, 27 October 2026 (`v2-redesign` branch; not a release)

- **Update mapping.** In the 2.0 preview's Annotate step, select a mapped
  unit and map its kept marks again with the current registration. Other
  unmapped marks on the section are not touched. For probes the section's
  part is replaced at once; for other kinds, making parts again replaces the
  earlier parts.
- **Edit marks** puts a mapping's kept marks back on the section for editing;
  mapping them again replaces that mapping.
- **No stale duplicates when rebuilding.** Building leaves out parts that a
  newer mapping of the same marks replaced, including parts restored by Edit
  parts from an earlier build.
- **Fixed:** Edit parts on a built contour failed because contours did not
  store their part names. New contours store them; older ones restore their
  parts as "<name> - piece".

## DriftlessMap 2.0.0a10

Development preview, 27 October 2026 (`v2-redesign` branch; not a release)

- **Out-of-date labels.** A mapping is out of date when the section's
  landmarks, frame points, atlas plane, page or tilt change after mapping;
  pieces and built objects are out of date when their mapping is, or when the
  same marks were mapped again. Display changes never count. Mappings of
  sections that are no longer loaded stay valid, so probes built from several
  sections are not flagged.
- In the 2.0 preview, Annotate lists the section's mapped marks with their
  status, the step rail counts out-of-date mappings and objects, Results shows
  the selected object's status, and the Objects list names it in a tooltip.
- Out-of-date objects remain exportable: object files record
  `mapping_status`, and the status bar names out-of-date objects after an
  export.

## DriftlessMap 2.0.0a9

Development preview, 27 October 2026 (`v2-redesign` branch; not a release)

- **Mapping keeps the section's marks.** Map to atlas (Accept and Transfer)
  still copies the marks onto the atlas with the same coordinates, but now
  keeps the section's marks in a mapping record: one per kind of mark on the
  section, and one per named probe in the 2.0 preview. They stay visible on
  the section as faint, read-only marks; the editable marks are cleared as
  before, so the next annotation, or the next probe, starts empty.
- **No duplicates.** Mapping the same kind again replaces its record. Parts
  made from mapped marks remember their record, and making parts again from
  it replaces the earlier parts. In the 2.0 preview, adding a section to a
  probe again replaces that section's part.
- Records and the origin of the current atlas marks are saved with the
  project.

## DriftlessMap 2.0.0a8

Development preview, 27 October 2026 (`v2-redesign` branch; not a release)

- **Projects record where mapped results came from.** Each loaded section
  gets an identity, and projects now save mapping records and, for every
  object, which mapping it was made from. Building keeps this for each part,
  so **Edit parts** restores it. Nothing changes in mapping yet; this is the
  saved groundwork for keeping section marks, out-of-date labels and undo
  (see `phase3_mapping_design.md`).
- Projects from earlier versions open with no records; their objects are
  shown as "origin not recorded", never as current. Damaged records are left
  out with a message instead of stopping the project from opening.

## DriftlessMap 2.0.0a7

Development preview, 27 October 2026 (`v2-redesign` branch; not a release)

- **Read large pyramidal TIFFs at a lower resolution.** For TIFFs that store
  sub-resolution levels (such as whole-slide OME-TIFFs), the **Scale** slider
  now appears as it does for CZI files and reads the coarsest stored level that
  keeps at least the chosen resolution. Files open at full resolution, as
  before. The level read is saved in the project (through the existing image
  scale) and read again on reopening from the original file; measurements use
  the level's scale, as for CZI.
- Pyramids of page stacks are still read at full resolution only.

## DriftlessMap 2.0.0a6

Development preview, 27 October 2026 (`v2-redesign` branch; not a release)

- **Try the 2.0 preview from the desktop application.** **Help > Open the
  2.0 Preview** opens the preview in a new window, and the preview's **Help >
  Open the classic interface** goes back. The desktop application still starts
  the stable interface; `--v2` on the command line (or
  `DRIFTLESSMAP_INTERFACE=v2`) starts the preview directly, also with
  `driftlessmap --v2` in a Python install.
- Each interface runs in its own process with its own preferences. Use a copy
  of a project to try the preview: its saves use payload schema 3.

## DriftlessMap 2.0.0a5

Development preview, 27 October 2026 (`v2-redesign` branch; not a release)

- **The 2.0 preview's light theme now covers the 1.x controls it reuses.**
  Tool options above the image, the plane, opacity, Show Boundary and tilt
  controls of the Match step, and the Regions tree follow the light and dark
  themes. Their white icons are recoloured to the theme's text colour, so
  they stay visible on light backgrounds; coloured parts of icons are kept.
  Region names, which were white on white in the light theme, are readable.

## DriftlessMap 2.0.0a4

Development preview, 27 October 2026 (`v2-redesign` branch; not a release)

- **Choose the time point (or other plane) of a TIFF.** When a TIFF has an
  axis beyond its channels and Z, such as time, DriftlessMap used only its
  first plane. The 2.0 preview's Section step now shows a plane box for each
  such axis; **Read plane** loads the chosen plane. As with loading a section,
  this clears the section's landmarks; the registration channels are kept.
- The chosen plane is saved in the project (`plane_selection`) and read again
  when the project reopens from the original file. Projects without it use the
  first plane, as before. A plane outside the file's range is refused with a
  message.

## DriftlessMap 2.0.0a3

Development preview, 27 October 2026 (`v2-redesign` branch; not a release)

- **Channel colours from channel names.** When a TIFF or CZI file names its
  channels but does not store their colours, recognised names get their
  conventional colour: DAPI and Hoechst blue; GFP, YFP, FITC and 488 green;
  tdTomato, mCherry, RFP, Cy3 and 555–594 red; Cy5 and 647 magenta;
  brightfield grey. Each colour is used once; other channels keep the earlier
  defaults. Before, a channel named GFP could appear red.
- Colours stored in the file, and colours saved in projects, are unchanged.
  Pixel values and the registration input are unaffected. The new defaults do
  also colour the composite made by **Make cleaned copy** (Image > Process
  Image) for newly loaded files, as the file's colours always have.

## DriftlessMap 2.0.0a2

Development preview, 27 October 2026 (`v2-redesign` branch; not a release)

- **Find atlas section names the side.** Instead of "As suggested" and
  "Other hemisphere", the choice now says where the animal's right side is in
  your section (for example "toward the left of your section") for coronal
  and horizontal sections, and names the Right or Left hemisphere for
  sagittal sections. The result of each choice is unchanged. This applies to
  Atlas > Suggest Atlas Section... in the stable interface and to Find atlas
  section in the 2.0 preview.

## DriftlessMap 2.0.0a1

Development preview, 27 October 2026 (`v2-redesign` branch; not a release)

Changes to the 2.0 preview interface (`driftlessmap-v2`). The stable interface
is unchanged.

- **Unavailable actions are greyed out:** buttons that need an atlas, a
  section, landmark pairs or a selected pair are disabled until they can run.
  Hover over one to see what is missing.
- **Match and Register say what they need:** when the atlas or section is
  missing, a banner at the top of the step says so, with a button that opens
  the Project step. Manual landmarks and warp previews also accept a slice
  atlas; finding the atlas section and suggesting landmarks need a volume
  atlas.
- **A starting card instead of empty views:** with nothing loaded, the canvas
  offers Load atlas, Load section, Open project and the Allen atlas download
  instead of an empty atlas view with its intensity bar and slider.
- **Clearer side panels:** Objects, Layers and Regions explain what will appear
  there instead of showing empty lists and their controls.
- **Mark review complete** is available once there are at least three complete
  landmark pairs, matching what the review requires.

## DriftlessMap 2.0 preview: first preview (before 2.0.0a1)

A development preview of the redesigned interface. It is not a release; the
stable application is unchanged.

- **New interface:** `driftlessmap-v2` opens a task-oriented window organised
  as Project, Section, Match, Register, Annotate and Results, with a command
  search (Ctrl/Cmd+K), light and dark themes and clear status. It runs on the
  same engine and saves the same project files. See Section 4.5 of the manual.
- **Register on chosen channels:** automatic matching and landmark
  suggestion can use DAPI (or any chosen channels) alone, independent of what
  is visible. Also in the stable interface: Atlas > Registration Channels….
- **Native multichannel microscopy input:** up to 16 channels at 8 or 16 bits,
  ImageJ/OME hyperstacks, several series as scenes, and channel names and
  colours from the file's metadata.
- **Brightness and contrast per channel,** with ImageJ-style Auto, without
  changing the pixel values.
- **Probes by name:** create named probes, add each section's track to the
  right probe in one step, and build one probe at a time. No more renaming
  parts by hand to keep probes apart.
- **Registration review:** mark a registration reviewed; any change to its
  landmarks or plane clears the review.
- Projects are saved with payload schema 3. DriftlessMap 1.x refuses them with
  a clear message rather than opening them without the new information.

## DriftlessMap 1.6.1

Release date: 28 September 2026

### Fixed

- **Show Boundary** now draws atlas region boundaries in white. Since the
  boundary images were stored as one byte per pixel, they had been drawn
  almost black, so the button appeared to do nothing.

### Changed

- **Propose Landmarks** now suggests up to 10 landmarks instead of about 36,
  each on a feature you can see and check in both images:
  - up to 5 at the sharpest tips and notches of the brain outline, snapped
    onto the section outline;
  - the rest on strong internal edges that both images show, such as the
    corpus callosum and the ventricles.

  An edge seen in only one image is never chosen: an atlas region border in
  uniform-looking tissue, or a dye track in the section. The status bar says
  how many points are on the outline and how many are internal. Confirm or
  drag each point, and add more by hand where the anatomy needs them.

### Documentation

- A new tutorial, [Automatic Section Matching and Landmark Proposal](Tutorial/Registration_Related/automatic_section_and_landmarks.md),
  walks through **Suggest Atlas Section...** and **Propose Landmarks** on a
  real sagittal section and explains how each stage works.

## DriftlessMap 1.6.0

Release date: 27 September 2026

This release adds two assistants for volume-atlas registration. They suggest
where a section sits in the atlas and propose starting landmarks. You review
and confirm every suggestion; nothing is transferred automatically. Files
saved by 1.5.0 open unchanged, and nothing needs to be re-exported.

### Suggest Atlas Section

**Atlas > Suggest Atlas Section...** compares the loaded histology with the
volume atlas and suggests the section it came from:

- the plane (coronal, sagittal or horizontal), found from the tissue outline,
  with a note on how clearly it was preferred;
- the orientation the histology needs (rotation and flip);
- the depth, ranked mainly by internal anatomy;
- a small cutting-angle tilt, searched within about ±6°.

A dialog shows up to six candidates as side-by-side thumbnails. Choose one and
press **Apply**: DriftlessMap switches the plane, shows the section and sets
the tilt, and can also rotate or flip the histology to match. Because brain
outlines are left-right symmetric, you choose the hemisphere yourself.

### Propose Landmarks

**Atlas > Propose Landmarks** fits the displayed atlas slice to the section.
It first fits the outlines, then refines the fit on image intensities where
that improves the match. It then fills the Triangulation tool with about 36
paired landmarks and moves the boundary anchors with the same fit. Drag,
add or delete landmarks as usual before transferring. Existing landmarks are
replaced only after you confirm.

The fit follows the outline and overall shape well. Internal boundaries can
still be several voxels off, so treat the proposal as a first draft.

### Other changes

- DriftlessMap now requires SimpleITK, which the desktop builds and a normal
  `pip install` include.
- The Registering chapter of the manual gains Section 8.2, which describes
  both assistants. Later sections in that chapter are renumbered.

## DriftlessMap 1.5.0

Release date: 27 September 2026

This release comes from a full review of DriftlessMap 1.4.0. It corrects
several scientific calculations and closes two security holes. It stops
several ways of losing work, fixes many crashes, and keeps the window
responsive during long operations. Projects, layers, objects and legacy
HERBS files saved by earlier versions still open.

### Action required: re-export if…

Some corrected calculations change reported numbers. Regenerate results made
with an earlier version if they fall into any of these cases:

| If you… | Then… |
| --- | --- |
| Reconstructed probes **after surgery** with site face **In** or **Right** on a tilted track | Re-merge the probe and re-export its CSVs. Contact positions were wrong. |
| Exported probe, cell or drawing CSVs using **source-atlas or Allen voxel columns** (`allen_DV_vox`, `allen_AP_vox`, `source_axis_*_vox`) or the Bregma-estimated mm derived from them | Re-export. On mirrored axes the values were about one voxel off the labelled voxel. |
| Merged **tilted probes**, especially under overhanging tissue such as the cortex near the colliculi or cerebellum | Re-merge. The brain entry point, and with it probe length and contact depths, could come from the wrong tissue. |
| Used **per-region path lengths** (`_regions.csv`) for multi-column probes | Re-merge. Regions crossed by only some columns were under-reported. |
| Measured with the **histology ruler** after reopening a project, or on a **non-mosaic CZI** read below 100% | Repeat the measurement. Lengths were off by 10× to 100×. |
| Made **virus, cell, contour, probe or drawing pieces directly from histology annotations** without Accept and Transfer | Transfer the annotations to the atlas and make the pieces again. Virus pixels were transposed and cells could be dropped. |
| Quantified **warped overlays or virus layers** where histology and atlas resolutions differ a lot | Re-transfer. Warps were offset by up to half an atlas voxel from transferred points. |
| Relied on exact **region counts near boundaries**, or on **drawing ROI surface depths** | Re-merge virus, cell and drawing objects and re-export ROI CSVs. Coordinates on the negative side of Bregma were rounded toward it, and depths were up to one voxel too shallow. |

Results not listed here are unaffected.

### Scientific corrections

- **Site-face frames.** Site faces **In** and **Right** now use frames
  perpendicular to the shank at any tilt. Lateral site offsets used to leak
  into contact depth.
- **Voxel mirroring.** Coordinates on mirrored source axes follow one rule
  everywhere: `floor(exported value)` is always the voxel whose label was
  reported. This applies to exports, hover readouts and imported points, and
  is documented in the manual.
- **Brain entry.** The surface entry follows the tissue continuous with the
  traced track, not the first tissue the extended line touches.
- **Region path length.** It is averaged only over the site columns that pass
  through the region. The value is now correctly described as the length
  along the shank, excluding the tip.
- **Image scale.** Projects store the true image scale; the ruler, embedded
  rasters and non-mosaic CZI files use it.
- **Pixel centres.** Image warps and point transfers use the same convention.
  Points in the last pixel row or column are no longer dropped.
- **Flooring.** Voxel indexes are floored, not truncated, so points just
  outside the atlas no longer take edge labels.
- **Surface depth.** It is measured from the top face of the brain surface.
- **Pieces from atlas data only.** **Make Pieces** uses atlas-frame
  annotations only, and lists any histology annotations still waiting to be
  transferred.
- **Probe display.** Untilted probes are drawn at their AP position in the
  sagittal view.
- **Multi-probe faces.** Face settings pair with the right shank when there
  are more than ten probes.
- **Drawing mode.** Drawings remember whether they are areas or lines, so a
  renamed area still reports an area.

### Security

- **Mesh caches.** Mesh cache files in atlas folders are read with a
  restricted reader. Opening a crafted atlas folder, including one shared
  with a project, could previously run arbitrary code.
- **Archive sizes.** Array sizes declared in project, layer and object files
  are checked before memory is reserved. A file of a few hundred bytes could
  demand about 137 GB.
- **Downloads.** Every download redirect must use HTTPS. Each downloaded file
  is recorded with its SHA-256 in `download_manifest.json`, so a changed
  upstream file is detected instead of being mixed into an existing atlas.

### Protecting your work and provenance

- **Load Project** no longer deletes the current objects before a new project
  has been chosen and verified. Its save prompt now offers **Cancel**.
- A failed merge no longer deletes the pieces being merged; the reason is
  shown in plain language.
- A failed atlas load no longer replaces the current atlas's path,
  fingerprint or layers.
- Loading triangulation points no longer wipes the landmarks just loaded.
  Files for a different slice size, boundary-point setting or topology are
  rejected with an explanation.
- Cancel in the probe-geometry dialogs discards edits. Added linear-silicon
  columns no longer put site count and spacing in each other's rows.
- The correct atlas is recorded after **Switch Atlas** and after a Waxholm or
  Allen download. A changed or unverified histology or slice file is never
  linked on save.
- Merged probes record the atlas's SHA-256 content identity, exported as
  `atlas_sha256`.
- **Save Portable Project** verifies the checksum of the bytes it packs.
  Atlas verification also catches identity files added later and tampered
  file lists.
- Saves keep normal file permissions, are flushed to disk before replacing
  the old file, and clean up after interruption.
- Atlas cache files are written atomically. An interrupted processing run
  marks its folder so mismatched caches are never loaded together.
- Imported objects and atlas layers are validated against the current atlas.
  Older projects get defaults for newer fields.
- Undo history holds independent snapshots and survives layer deletion.

### Crashes and broken features fixed

- Features that did not work at all now work again:
  - Loading a slice atlas from an image.
  - The **Process Raw Atlas Data** dialog.
  - Double-click renaming of objects.
- Fixed crashes:
  - Changing a region colour on atlases with sparse IDs, such as the Allen
    CCF.
  - Changing the pencil colour or size.
  - Virus registration and **Edit > Clear** with a slice atlas.
  - Rotating point layers.
  - The eraser on overlay layers.
  - Clearing a size or tolerance field while typing.
  - Merging short tracks or atlases with unknown labels.
  - Importing objects with only a slice atlas loaded.
  - Loading nearly black images.
  - Switching CZI scenes.
  - Unexpected errors in atlas workers.
- Other fixes:
  - Shifting layers on non-square slices.
  - A two-sided magic-wand band.
  - Hidden channels staying hidden after reload.
  - Histogram state carried over between images.
  - Accumulating colour swatches.
  - Stack-wide flips and rotations without cumulative blur.
  - Settings dialogs that now prefill their values and honour Cancel.
- Input:
  - Non-ASCII paths on Windows.
  - Folders of TIFF sections keep their native bit depth.
  - CZI files with sparse metadata open.
  - The Atlas Processor keeps full file paths.

### Responsiveness

Fingerprinting inputs, writing project archives, verifying atlases, warping
overlays and detecting cells now run in the background behind a progress
dialog, so the window no longer freezes. The registration is built once per
landmark change, and region volumes are counted without indexing the whole
atlas.

### Other changes

- **Downloads.** The macOS download is now `DriftlessMap-1.5.0-macOS-arm64.dmg`,
  built for Apple Silicon. Intel Macs should use the Conda/pip installation.
- **Menus.** The disabled **Atlas > Merge Slices** item and an unused export
  action are removed.
- **Dependencies.** `numba` is no longer required. Two unused label tables and
  the README screenshot are no longer installed with the package.
- **For developers:**
  - `driftlessmap/uuuuuu.py` is renamed `driftlessmap/utils.py`.
  - All wildcard imports are replaced.
  - New modules: `landmarks.py`, `project_io.py`, `background.py` and
    `layer_geometry.py`.
  - Ruff enforces all pyflakes and bugbear checks, and mypy checks the
    scientific core.
  - The test suite grew from 126 to 233 tests.
- **Release process.**
  - One CI workflow now gates PyPI and desktop releases.
  - Actions are pinned to commit SHAs and kept current by Dependabot.
  - Only a separate upload job can write to the repository.
  - Desktop bundles use exact dependency versions.
  - Code signing runs once signing secrets are configured.
  - `CONTRIBUTING.md` describes the development workflow.

---

## DriftlessMap 1.4.0

Release date: 27 August 2026

This release adds native desktop distribution for Windows and macOS. Official
GitHub releases can now include a Windows ZIP containing `DriftlessMap.exe` and
a macOS DMG containing `DriftlessMap.app`, built reproducibly on native GitHub
Actions runners with PyInstaller. Both bundles include the application runtime,
optional CZI support, and a new DriftlessMap application icon.

The running version is now visible in both the main-window title and the
dashboard status bar, and the application exposes its name, version,
organization, and icon through Qt desktop metadata. The README and manual now
separate the no-Python desktop installation intended for end users from the
Conda/pip workflow intended for developers.

---

## DriftlessMap 1.3.0

Release date: 27 August 2026

This release makes project persistence suitable for reproducible scientific
work. Projects now record software/schema metadata, relative and absolute path
hints, SHA-256 identities for source histology and processed atlas resources,
complete registration topology, complete probe-planning state, and all object
pieces and merged objects.

The exact active histology raster remains embedded in every project and can be
restored when the original source has moved. **Save Portable Project** also
packages the original histology source for multi-scene or future reprocessing
work. Processed volume atlases remain external to avoid very large duplicate
archives, but they are verified before use and can be relocated interactively.

Object files now carry atlas and coordinate-frame provenance. The former Save
Object/Load Objects wording is now Export Object/Import Objects to clarify that
objects are already included in a project. Standalone `.dmapprobe` save/load is
implemented for probe geometry, face, multi-probe offsets, and merge choices.

---

## DriftlessMap 1.2.0

Release date: 27 July 2026

This release adds a versioned probe-localization export designed for
downstream electrophysiology and NWB workflows.

### Probe-localization export schema 2

The **Export probe localization files** action now creates four companion
files:

- `_contacts.csv` contains physical probe contacts, ordered deepest to
  shallowest, with atlas coordinates and anatomical assignments.
- `_track.csv` contains labeled samples along the fitted centerline, ordered
  from insertion to tip and spaced no farther apart than one atlas voxel. This
  is the appropriate input for localizing continuously estimated unit depths.
- `_trajectory.csv` records insertion, tip, angles, fit quality, atlas and
  coordinate-system metadata, export schema, software version, and the
  probe-model tip-to-contact offset.
- `_regions.csv` summarizes region IDs, names, acronyms, contact totals, and
  reconstructed path lengths.

Track samples include distance from insertion and tip, atlas-space
coordinates, and the structure ID, acronym, and name at each point. For
recognized Allen CCFv3 atlases, the export includes Allen voxel coordinates
and physical coordinates alongside the existing explicitly qualified
estimated Bregma values.

### Upgrade notes

Downstream tools that assign unit locations should require schema 2 and use
the track table rather than inferring region boundaries from the contact or
region summaries. Re-merge probes saved by older versions to generate the
complete reconstruction and export metadata.

---

## DriftlessMap 1.1.0

Release date: 27 July 2026

This release establishes DriftlessMap as an independently maintained
continuation of HERBS while preserving the original project's license,
authorship, publication credit, Git history, and user compatibility.

### Project identity and attribution

- Renames the product and installable Python distribution to `driftlessmap`.
- Adds the `driftlessmap` command, `python -m driftlessmap`, and
  `import driftlessmap` public API.
- Preserves the original HERBS copyright notice and adds a separate notice for
  subsequent DriftlessMap modifications.
- Adds a detailed project-lineage statement in `ORIGINS.md` and
  machine-readable citation metadata in `CITATION.cff`.
- Credits Mohebi & Associates as the maintaining organization and links the
  organization and project lead in contributor and package metadata.
- Credits and links the original HERBS repository and eLife publication
  throughout the public documentation and About dialog.
- States explicitly that DriftlessMap is independently maintained and is not
  affiliated with or endorsed by the original HERBS developers.

### Compatibility

- Uses only the `driftlessmap` Python package and command, avoiding file and
  executable collisions when original HERBS is installed in the same
  environment.
- Continues to support `HERBS_CONFIG_DIR` for existing configurations.
- Reads legacy HERBS projects, layers, objects, slices, triangulation files,
  restricted legacy pickle files, and existing atlas preferences.
- Writes newly branded `.dmap`, `.dmaplayer`, `.dmapobj`, `.dmapslice`, and
  `.dmaptri` files with a `DriftlessMap` archive manifest.
- Retains legacy persisted coordinate field names where renaming them would
  break research datasets or downstream analysis.

### Upgrade

Create or activate the DriftlessMap environment, then reinstall:

```bash
conda activate DriftlessMap
python -m pip install . --upgrade
driftlessmap
```

Back up important research projects before saving them in the new DriftlessMap
format. DriftlessMap can read HERBS files, but the original HERBS application
may not be able to open files newly written by DriftlessMap.

---

## HERBS 1.0.5

Release date: 25 July 2026

HERBS 1.0.5 makes probe reconstruction more robust, easier to evaluate, and
ready for contact-level analysis outside HERBS.

### Highlights

- Uses an outlier-resistant orthogonal 3D fit so an isolated misplaced control
  point does not pull the reconstructed probe away from the remaining track.
- Finds insertion at the fitted trajectory’s true three-dimensional
  intersection with the atlas brain mask, including for oblique probes.
- Reports retained points, RMS and maximum deviation, and straight-line
  agreement in the Probe Information Window.
- Clearly distinguishes tilt, insertion-to-tip length, vertical depth change,
  physical contact count, and anatomical path length.
- Labels the probe schematic with region acronyms and contact counts.
- Exports separate contact, trajectory, and region CSV files so every row has
  one consistent meaning and schema.
- Orders exported contacts from deepest to shallowest and uses explicit axial
  tip-distance and insertion-depth column names.
- Correctly summarizes probes whose reconstructed path remains entirely
  within one anatomical region.

### More robust trajectory mapping

Merged probes now use an outlier-resistant orthogonal 3D line fit. An isolated
misplaced probe point is excluded from the trajectory instead of pulling the
estimated insertion, angle, contacts, and tip away from the remaining track.
HERBS records the retained-point count, retained-point RMS deviation,
all-point maximum deviation, and straight-line agreement so the reconstruction
can be reviewed rather than silently accepted.

Insertion correction now follows the fitted oblique trajectory through the
three-dimensional atlas label mask and selects its first brain intersection.
Earlier versions estimated the surface from a vertical label column, which
could shift the insertion point for angled probes. Tracks contained entirely
within one anatomical region are also handled correctly instead of failing
while their region summary is assembled.

### Clearer probe information

The Probe Information Window now distinguishes:

- AP and ML tilt measured from the dorsoventral axis.
- Insertion-to-tip track length from vertical depth change.
- Physical contact counts from centerline path length in each brain region.
- Internal HERBS atlas coordinates from estimated Allen-Bregma AP/ML values.

The probe schematic labels each region with its acronym and contact count.
Mapping quality is classified as good, review, or poor relative to the atlas
voxel size, while the underlying measurements remain visible.

### Probe CSV exports

The new **Export probe CSV files** action creates three companion files:

- `_contacts.csv` contains only physical contacts and their coordinates and
  anatomical assignments. Rows are ordered deepest to shallowest. The
  `axial_distance_up_from_tip_um` value is smallest near the deepest physical
  tip and increases toward the surface; `axial_depth_from_insertion_um` starts
  at the insertion surface and increases deeper. The original `site_index`,
  `column_index`, and `index_in_column` remain available.
- `_trajectory.csv` contains one row with the insertion, tip, angles, length,
  fit quality, surface correction, and coordinate-system metadata.
- `_regions.csv` contains only region IDs, names, acronyms, contact totals, and
  reconstructed path lengths.

Coordinate columns are included only when meaningful for the loaded atlas.
For recognized Allen CCFv3 atlases, the contact and trajectory files include
raw Allen voxels, estimated Bregma AP/ML, and the affine DV value explicitly
marked as unsuitable for targeting.

### Upgrade notes

Re-merge an existing probe to calculate its trajectory with the new robust fit
and three-dimensional surface intersection. Probe objects that already contain
embedded reconstruction coordinates can be exported, although old objects do
not gain the new fit diagnostics. Older legacy objects without embedded
reconstruction data must be re-merged before contact-level CSV export.

Install or update HERBS from the repository:

```bash
conda activate HERBS
git pull
python -m pip install . --upgrade
```

Restart HERBS after upgrading.

---

## HERBS 1.0.4

Release date: 25 July 2026

HERBS 1.0.4 makes manual atlas registration reproducible, easier to inspect,
and smoother to adjust.

### Highlights

- Uses one atlas-defined Delaunay topology for atlas-to-histology image
  warping, histology-to-atlas image warping, masks, and transferred objects.
- Persists that triangle connectivity in projects and triangulation-point
  files, while continuing to load files created by older HERBS versions.
- Adds a live mesh-quality indicator to the triangulation toolbar.
- Colors displayed triangles green when healthy, yellow when they need review,
  and red when folded, collapsed, or severely distorted.
- Prevents transfer through folded or collapsed triangles and explains which
  mesh problem must be corrected.
- Replaces independent per-triangle image copies with a single dense remap,
  removing shared-edge seams and transfer-direction diagonal changes.
- Re-renders landmark-drag previews from the original image so repeated edits
  do not accumulate blur.
- Coalesces rapid drag events to keep landmark movement responsive while still
  rendering the latest position.
- Deletes corresponding atlas and histology landmarks together and renumbers
  the remaining pairs.
- Uses the same validated mesh for contour, probe, drawing, cell, and virus
  transfer; out-of-mesh points are counted and reported.

### Reproducible shared topology

Earlier versions built an OpenCV Delaunay mesh independently in the destination
window for each transfer direction. Four or more landmarks can admit more than
one valid diagonal, so atlas-to-histology and histology-to-atlas operations
could silently use different triangles. Moving a point could also cause the
topology to flip.

HERBS now constructs the connectivity once from the atlas landmarks, assigns
every triangle by landmark index, and reuses those exact indexes in both
directions. Moving a paired landmark changes its geometry but not its
connectivity. New projects store the topology in their settings, and
`.herbstri` files include it when paired landmarks are available. The new
fields are optional on load, so existing projects and triangulation files
remain supported.

Boundary-only alignment now also goes through this shared registration engine
instead of a separate crop-and-resize path.

### Mesh validation and quality feedback

The triangulation toolbar reports whether the mesh is **good**, needs
**review**, or is **invalid**. Hover over the status for the triangle count,
fold count, smallest angle, and largest local anisotropy.

When triangle lines are visible:

- Green indicates a well-shaped local transform.
- Yellow indicates a narrow or highly stretched triangle worth reviewing.
- Red indicates a folded, collapsed, or severely distorted triangle.

Duplicate or out-of-image landmarks are rejected. Folded and collapsed
triangles block image and object transfer rather than creating a corrupted
result. Severe but geometrically valid distortion remains visible for the user
to review.

### Smoother and cleaner warping

Image registration now creates one inverse coordinate map and applies it with
OpenCV remapping. Shared triangle edges are assigned once, avoiding the cracks
and overwrites produced by repeated triangle copies. Histology images use
cubic interpolation, while atlas labels and virus masks use nearest-neighbor
interpolation so discrete regions do not acquire blended IDs.

During landmark dragging, HERBS always warps the original overlay rather than
warping the already transformed preview. Rapid movement events are coalesced
at a short interval, reducing UI stalls without losing the final landmark
position.

### Landmark and object safety

The eraser now treats numbered atlas and histology landmarks as pairs: deleting
one removes its corresponding point in the other window and renumbers the
remaining landmarks. This prevents an unnoticed index shift from pairing the
wrong anatomical locations.

Point objects use the same barycentric triangle transform as the image warp.
HERBS reports how many points fall outside the registration mesh. When cells
are filtered this way, their size, symbol, layer index, and count metadata are
filtered with the same mask and remain aligned.

### Upgrade notes

Install or update HERBS from the repository:

```bash
conda activate HERBS
git pull
python -m pip install . --upgrade
```

Restart HERBS after upgrading. Existing projects and `.herbstri` files do not
need conversion; connectivity is generated automatically when it is absent.

---

## HERBS 1.0.3

Release date: 25 July 2026

HERBS 1.0.3 adds estimated stereotaxic reporting for recognized Allen CCFv3
atlases and fixes atlas interaction at exact image boundaries.

### Highlights

- Shows a concise live report with estimated Bregma AP/ML and depth from the
  visible brain surface.
- Prefills the Allen downloader with the nearest estimated Bregma voxel for
  the selected 10, 25, or 50 µm resolution.
- Keeps the raw Allen voxel and affine DV estimate out of the live status line
  while preserving them in reconstruction exports.
- Uses Left and Right Arrow to move one slice backward or forward in the
  focused coronal, sagittal, or horizontal atlas view.
- Adds an ROI information window and coordinate CSV export for individual and
  merged drawing objects.
- Prevents mouse release from accessing a deleted plot curve when a click
  updates or clears a drawing, trajectory, or triangulation overlay.
- Adds the estimated coordinates and transform metadata to probe
  reconstruction exports without replacing existing coordinate fields.
- Prevents hover and click events at the right or bottom image edge from
  producing an out-of-bounds `IndexError`.
- Corrects horizontal slice index conversion at the volume boundary.

### Estimated Allen stereotaxic coordinates

For recognized Allen CCFv3 2017 volumes, HERBS centers the source coordinates
at `(5400, 440, 5700)` µm in `(AP, DV, ML)`, applies a 5° AP–DV rotation with
the anterior CCF tilted ventrally, scales the rotated DV coordinate by
`0.9434`, and negates AP so positive AP means anterior.

The conversion is deliberately labeled **estimated**. The
[Allen community discussion](https://community.brain-map.org/t/how-to-transform-ccf-x-y-z-coordinates-into-stereotactic-coordinates/1858)
states that the Bregma position, tilt, and scale are estimates with biological
variance. Allen also explains that the
[CCF has no single ground-truth Bregma](https://community.brain-map.org/t/why-doesnt-the-3d-mouse-brain-atlas-have-bregma-coordinates/158)
because it is an ex-cranio average of many fixed brains.

Interactive reports now show only estimated Bregma AP, estimated Bregma ML,
and positive depth measured from the brain surface. The raw Allen voxel and
affine DV estimate are omitted from the live status line to keep it readable.
Probe reconstruction exports retain the original HERBS and Allen CCF
coordinates, add `estimated_stereotaxic_bregma_mm`, and embed the transform
parameters and targeting caveat. Custom atlases continue using their configured
Bregma without the Allen-specific conversion.

### Allen downloader defaults

The downloader labels its three Bregma fields as `(AP, DV, ML)` and fills them
with the nearest source-atlas voxel to the estimated CCF location:

| Resolution | AP | DV | ML |
| --- | ---: | ---: | ---: |
| 10 µm | 540 | 44 | 570 |
| 25 µm | 216 | 18 | 228 |
| 50 µm | 108 | 9 | 114 |

Changing the selected resolution updates all three defaults. The 25 and 50 µm
DV values are rounded to the nearest available voxel.

These defaults establish the coordinate origin in the processed HERBS atlas.
They do not replace the estimated stereotaxic transform, which additionally
applies the 5° AP–DV rotation and `0.9434` DV scale.

### Atlas keyboard navigation

After clicking a coronal, sagittal, or horizontal atlas image, press Left Arrow
for the previous slice or Right Arrow for the next slice. In the four-window
layout, the shortcut advances only the atlas plane that has focus. Arrow-key
editing in text and numeric fields is unaffected.

### Drawing ROI information

Select an individual drawing piece or a merged drawing in the Object View
Controller and click the **Info** (`i`) button. HERBS now reports:

- The ROI centroid and AP/ML coordinate ranges.
- Mean and range of depth from the local dorsal brain surface.
- Sampled area for a closed drawing, or line length for an open drawing.
- The number and percentage of sampled points in each brain region.

For recognized Allen CCFv3 atlases, AP and ML use the same estimated Bregma
transform as the live atlas report. The dialog labels these values as estimates
and uses surface depth as the practical depth measurement. Custom atlases use
their configured Bregma voxel.

The **Export coordinates as CSV** action writes every sampled ROI point with
its piece and point number, HERBS coordinates, configured-Bregma coordinates,
surface depth, and structure ID/name/acronym. Allen exports additionally
include raw CCF voxels, estimated AP/ML, and the affine DV value in a column
explicitly marked as not for targeting.

### Plot interaction stability

Background clicks in histology and atlas views now claim the pyqtgraph click
before notifying HERBS. Some click handlers immediately update or remove an
overlay curve. Previously, pyqtgraph could continue dispatching that same click
through an already computed list of items and access a curve after Qt had
deleted it, producing:

```text
RuntimeError: wrapped C/C++ object of type PlotCurveItem has been deleted
```

The click now stops after the background image handles it, so deleted overlay
items are not revisited during mouse release. Temporary console messages from
drawing clicks and triangulation-point indexes have also been removed.

### Atlas boundary handling

Mouse hover and click positions are checked against the displayed slice before
HERBS reads atlas intensity or label data. Qt may report the exact right or
bottom boundary during pointer movement; those coordinates lie outside
NumPy’s valid zero-based index range and are now ignored.

The horizontal view now consistently uses `size - 1 - index` when translating
between displayed slices and volume coordinates, avoiding an off-by-one result
at the edge of the atlas.

### Upgrade notes

Install or update HERBS from the repository:

```bash
conda activate HERBS
git pull
python -m pip install . --upgrade
```

Restart HERBS after upgrading so the new package version and coordinate
reporting code are loaded.

---

## HERBS 1.0.2

Release date: 25 July 2026

HERBS 1.0.2 is a maintenance release focused on reliable Allen Mouse Brain
Atlas setup, particularly for the 10 µm CCFv3 2017 atlas.

### Highlights

- Prevents the 10 µm mesh downloader from appearing frozen while it discovers
  atlas structure IDs.
- Scans compressed annotation data in bounded chunks instead of loading and
  sorting the entire 1.2-billion-voxel volume for label discovery.
- Reports progress while scanning the annotation and while downloading each
  mesh.
- Displays the current processing phase and item counts during mesh conversion,
  large cache writes, fallback mesh generation, and boundary construction.
- Resumes mesh setup by preserving and skipping mesh files that were already
  downloaded successfully.
- Handles the Allen hierarchy root's intentionally missing parent ID without a
  NumPy invalid-cast warning.
- Loads atlas label caches created with pandas 3 string arrays while preserving
  the restricted legacy-file security boundary.
- Makes TIFF the default histology image type in the open dialog.
- Makes Overlay the default composition mode for newly created layers.
- Adds `herbs.run()` as the primary Python launcher while retaining
  `herbs.run_herbs()` as a compatibility alias.
- Makes 10 µm slice navigation responsive by compacting atlas volumes,
  replacing sparse Allen-ID color tables with a compact display map, and
  coalescing rapid slider updates.

### Allen mesh downloads

The previous mesh-download worker loaded the complete annotation volume and
called `numpy.unique` before creating the mesh folder or updating the progress
bar. At 10 µm resolution, the annotation contains 1,203,840,000 voxels. The
operation could consume several gigabytes of memory and spend a long time
sorting while the user interface continued to show 0%.

HERBS now scans the compressed NRRD annotation incrementally. Only a small
chunk is decompressed and inspected at a time, while the set of discovered
structure IDs remains in memory. The same bounded scan is used during Allen
atlas processing to avoid the previous whole-volume sort.

The mesh progress bar now covers both phases:

1. Scanning atlas structure IDs.
2. Downloading the required structure meshes.

The status area also displays the current mesh number and Allen structure ID.
If setup is restarted, existing non-empty `.obj` files are retained and
skipped. Atlas intensity and annotation files do not need to be downloaded
again.

During processing, the status area now names long-running operations instead of
leaving the percentage as the only feedback. Mesh conversion and packing show
item counts, fallback mesh generation reports its internal phase, and sagittal,
coronal, and horizontal boundary construction report their current slice.
Large cache writes are identified explicitly because their underlying pickle
operation does not expose byte-level progress.

### 10 µm atlas performance

The Allen atlas uses sparse structure IDs, including IDs as large as
614,454,277. The previous label display allocated color tables up to the
largest ID, even though the atlas contains only about 1,300 described
structures. Those dense tables could consume more than 11 GB by themselves.

HERBS now maps original Allen IDs to compact display-only indexes. Original
structure IDs remain unchanged for region descriptions, probe reconstruction,
and 3D meshes.

Atlas intensities now use `float32`, segmentation IDs use `int32`, and boundary
data uses one-byte values. Existing caches are converted to these runtime
formats while they load; newly processed caches are saved in the compact
formats. The GUI also avoids loading the three full boundary volumes and
computes the currently displayed boundary only when **Show Boundary** is
enabled.

While a slice slider is dragged, rapid intermediate positions are coalesced
over a short interval. The page number follows the pointer immediately and the
latest requested slice is always rendered when dragging pauses or ends.
Single-step buttons and programmatic page changes remain immediate.

### Allen label hierarchy

The Allen root structure has no parent, so its `parent_structure_id` field is
empty in the structure table. HERBS now maps that one missing parent to `0`
before converting the parent column to integers. This removes the following
warning without changing the hierarchy:

```text
RuntimeWarning: invalid value encountered in cast
```

New Allen and custom-atlas label caches now store label, abbreviation, color,
and structure-path fields as plain NumPy arrays. This prevents internal pandas
array implementations from leaking into the cache format.

Atlas label caches already created with pandas 3 may contain serialized
`StringArray` fields. The restricted legacy loader now recognizes only the
specific pandas string-array reconstruction records required by those caches,
maps them to inert local stand-ins, validates their state, and returns plain
NumPy string arrays. It does not invoke pandas' serialized reconstruction
function or permit arbitrary pandas globals.

### Interface defaults

The histology image dialog now opens with TIFF (`.tif` and `.tiff`) as its
default file filter. CZI, JPEG, PNG, and BMP remain available.

New layers now use the **Overlay** composition mode by default. Composition
modes restored from saved projects remain unchanged.

### Python launcher

The documented Python API is now:

```python
import herbs
herbs.run()
```

The `herbs` terminal command and `python -m herbs` use the same launcher.
Existing scripts that call `herbs.run_herbs()` continue to work because the old
name remains an alias.

### Upgrade notes

Install or update HERBS from the repository:

```bash
conda activate HERBS
git pull
python -m pip install . --upgrade
```

An interrupted atlas setup can reuse its existing folder. Open the Allen atlas
downloader, choose **Download Meshes**, and select the folder containing
`average_template_10.nrrd` and `annotation_10.nrrd`. HERBS will scan the
annotation and continue with any missing meshes.

---

## HERBS 1.0.1

Release date: 25 July 2026

HERBS 1.0.1 is a maintenance release focused on reliable Allen Mouse Brain
Atlas setup, particularly for the 10 µm CCFv3 2017 atlas.

### Highlights

- Prevents the 10 µm mesh downloader from appearing frozen while it discovers
  atlas structure IDs.
- Scans compressed annotation data in bounded chunks instead of loading and
  sorting the entire 1.2-billion-voxel volume for label discovery.
- Reports progress while scanning the annotation and while downloading each
  mesh.
- Displays the current processing phase and item counts during mesh conversion,
  large cache writes, fallback mesh generation, and boundary construction.
- Resumes mesh setup by preserving and skipping mesh files that were already
  downloaded successfully.
- Handles the Allen hierarchy root's intentionally missing parent ID without a
  NumPy invalid-cast warning.

### Allen mesh downloads

The previous mesh-download worker loaded the complete annotation volume and
called `numpy.unique` before creating the mesh folder or updating the progress
bar. At 10 µm resolution, the annotation contains 1,203,840,000 voxels. The
operation could consume several gigabytes of memory and spend a long time
sorting while the user interface continued to show 0%.

HERBS now scans the compressed NRRD annotation incrementally. Only a small
chunk is decompressed and inspected at a time, while the set of discovered
structure IDs remains in memory. The same bounded scan is used during Allen
atlas processing to avoid the previous whole-volume sort.

The mesh progress bar now covers both phases:

1. Scanning atlas structure IDs.
2. Downloading the required structure meshes.

The status area also displays the current mesh number and Allen structure ID.
If setup is restarted, existing non-empty `.obj` files are retained and
skipped. Atlas intensity and annotation files do not need to be downloaded
again.

During processing, the status area now names long-running operations instead of
leaving the percentage as the only feedback. Mesh conversion and packing show
item counts, fallback mesh generation reports its internal phase, and sagittal,
coronal, and horizontal boundary construction report their current slice.
Large cache writes are identified explicitly because their underlying pickle
operation does not expose byte-level progress.

### Allen label hierarchy

The Allen root structure has no parent, so its `parent_structure_id` field is
empty in the structure table. HERBS now maps that one missing parent to `0`
before converting the parent column to integers. This removes the following
warning without changing the hierarchy:

```text
RuntimeWarning: invalid value encountered in cast
```

### Upgrade notes

Install or update HERBS from the repository:

```bash
conda activate HERBS
git pull
python -m pip install . --upgrade
```

An interrupted atlas setup can reuse its existing folder. Open the Allen atlas
downloader, choose **Download Meshes**, and select the folder containing
`average_template_10.nrrd` and `annotation_10.nrrd`. HERBS will scan the
annotation and continue with any missing meshes.

---

## HERBS 1.0.0

HERBS 1.0 moves the desktop application to the current Python and Qt
ecosystem.

### Highlights

- Supports Python 3.10 through Python 3.14.
- Migrates the user interface from PyQt5 to PyQt6.
- Updates pyqtgraph to 0.14 and supports NumPy 2 and OpenCV 5.
- Replaces the unmaintained QtRangeSlider package with the Python 3.14-ready
  `superqt` range slider.
- Uses modern `pyproject.toml` package metadata and declares a `herbs` command.
- Keeps application imports lightweight so importing `herbs` does not start or
  eagerly load the GUI.

### CZI support

Zeiss CZI reading is now an optional installation extra:

```bash
python -m pip install ".[czi]"
```

The upstream `aicspylibczi` project currently provides wheels through Python
3.13. Use Python 3.13 when CZI support is required; the rest of HERBS supports
Python 3.14.

### Upgrade notes

Create a fresh environment for HERBS 1.0. Environments containing PyQt5 or
pyqtgraph 0.12 should not be upgraded in place because Qt binding selection can
be affected by packages already imported into a Python process.

---

## HERBS 0.2.8.1

Release date: 18 July 2026

HERBS 0.2.8.1 is a reliability, security, and maintainability release. It does not intentionally change the core registration workflow. Instead, it corrects coordinate-processing errors, prevents several GUI crashes, makes file and network operations safer, improves installation behavior, and adds automated regression coverage.

### Highlights

- Correct and consistent atlas, segmentation, boundary, Bregma, and probe coordinates.
- Self-contained merged-probe exports with complete atlas and contact-coordinate metadata.
- A safe, versioned HERBS archive format for user-created project and data files.
- Deterministic image and atlas loading with clearer failure handling.
- Atomic, HTTPS-only atlas downloads that do not replace valid files with partial data.
- Fixed label, layer, cell-detection, probe-eraser, and slice-registration behavior.
- Supported packaging for Python 3.8.10 through 3.11, including a console launcher.
- Package resources and preferences no longer depend on or modify the process working directory.
- 58 regression tests plus continuous integration across all supported Python versions.

### Atlas and Coordinate Correctness

### Custom-atlas transforms

Custom atlas intensity data, segmentation labels, and Bregma coordinates now receive the same axis flips and transposition. Previously, an atlas could appear correctly oriented while its labels or Bregma remained in a different coordinate system, producing incorrect region and probe results.

An unspecified Bregma coordinate is now converted to the midpoint of the original source volume before the volume transform is applied. This preserves the intended anatomical location after axes are reordered or reversed.

### Probe-coordinate bounds

Probe insertion points, shank columns, and recording sites are now validated against every atlas dimension. Negative coordinates and coordinates equal to an axis size are rejected instead of being accepted by NumPy as wrapped or out-of-range indexes.

This prevents probes near an atlas edge from silently sampling the wrong anatomy or raising an indexing exception later in the calculation.

### Self-contained probe reconstruction

New merged-probe objects contain a versioned `reconstruction` block so the probe can be analyzed later without reopening the original HERBS project. It records:

- HERBS version, probe settings, site face, and contact-order definition.
- Atlas identifier, voxel resolution, HERBS and source-atlas shapes, the selected Bregma, and the complete invertible axis transform.
- The atlas label lookup used during reconstruction.
- Insertion and geometric-tip positions in HERBS voxels, Bregma-relative micrometres, source-atlas voxels, and source-atlas micrometres.
- An always-unmerged contact table with stable flat indexes, column and within-column indexes, probe-local positions, distance from the geometric tip and insertion point, anatomical structure IDs and names, and both HERBS and source-atlas coordinates.

For a standard Allen CCFv3 2017 atlas, the source coordinate fields are also exposed explicitly as `allen_ccf_vox` and `allen_ccf_um` in `[AP, DV, LR]` order. Contact ordering is column-major, and `index_in_column == 0` identifies the contact nearest the geometric tip. This ordering describes the HERBS geometric model; it intentionally does not claim to be a Neuropixels acquisition-channel or physical-electrode ID.

The reconstruction table retains every modeled contact even when the display option to merge sites at the same depth is enabled. The full atlas intensity and annotation volumes are not duplicated into every probe file; the exact coordinate transform, label lookup, and annotation sampled at every contact are included because those are sufficient to reconstruct the exported probe coordinates and regions.

### Allen atlas boundaries

Processed sagittal, coronal, and horizontal Allen boundary volumes are now returned under the keys expected by the atlas viewer. A shape check ensures the three boundary volumes remain aligned.

### Atlas loading and processing

Atlas loaders now have deterministic success and failure contracts:

- Data fields are initialized before reading begins.
- Core file failures cannot be overwritten by a later successful optional-boundary read.
- Raw-processing functions always return the documented six-item result.
- Atlas, segmentation, mask, and boundary shapes are validated.
- Both three-dimensional masks and four-dimensional masks with one trailing channel are supported.
- Constant-valued atlas volumes normalize to zero without producing `NaN` values.
- A failed worker remains in a failure state and reports the actual error.

Custom-atlas mesh downsampling factors must now be integers of at least 2 and must fit all three volume dimensions. Processing stops after reporting an invalid factor rather than continuing with bad state. The factor input also no longer connects a no-argument Qt signal to a slot that requires text.

### Atlas slices at Bregma

A registered slice at `0 mm` from Bregma is now considered valid. The previous readiness check treated zero as missing data, which prevented processing of the anatomically central slice. Width, height, distance, and the two-dimensional Bregma point are now validated independently, with positive dimensions and finite coordinates required.

### Safer HERBS Files

### New archive format

New user-created files are saved as versioned HERBS archives instead of general-purpose Python pickles. The following formats use the new archive implementation:

- Projects: `.herbs`
- Layers: `.herbslayer`
- Objects: `.herbsobj`
- Atlas slices: `.herbsslice`
- Triangulation data: `.herbstri`

Each archive contains a JSON manifest and NumPy arrays written with pickling disabled. The loader verifies the format name, schema version, payload kind, required fields, referenced array entries, duplicate archive members, manifest size, and total expanded size.

Writes are atomic: HERBS writes a temporary file beside the destination and replaces the destination only after the complete archive has been created. A failed save therefore does not destroy the last valid file.

### Legacy-file compatibility

Legacy `.pkl` files can still be opened when they contain the inert built-in and NumPy data types used by older HERBS saves. They are read with a restricted unpickler that rejects executable or unsupported Python globals.

The restricted reader recognizes the inert `_frombuffer` array constructor used by NumPy 2 highest-protocol pickles, under both the historical `numpy.core` and current `numpy._core` module names. Atlas label caches created with NumPy 2 therefore remain readable on NumPy 1 as well as NumPy 2, without weakening the rejection of executable pickle globals.

After opening a legacy file, save it again in the corresponding new HERBS format. Some legacy files containing arbitrary custom Python or Qt objects will now be rejected intentionally rather than executed.

The safe archive format applies to user-created project, layer, object, slice, and triangulation files. Internal atlas preprocessing caches remain implementation-specific and should only be obtained from trusted atlas processing or download sources.

### Consistent loading results

Invalid, missing, corrupt, or unsupported HERBS files now return the same `(data, error)` result shape. Callers can report a useful error without failing while unpacking a different return type.

### Image Loading

Image readers now expose a consistent data and metadata contract:

- An 8-bit grayscale TIFF is treated as one grayscale channel, not RGB.
- RGB TIFF data and multi-page grayscale stacks are distinguished using TIFF axes.
- Channel-axis TIFF data is moved into the channel position expected by the viewer.
- Images with more than four channels are rejected before fixed-size GUI channel controls are indexed.
- Multi-series or unsupported TIFF data returns a defined error state.
- Folder-based image scenes are filtered and sorted deterministically.
- Folder readers populate scene count, scale, channel, pixel-type, and filename metadata.
- CZI `gray8` and non-mosaic images use the same normalized contracts.
- Image-stack opacity is applied consistently.

These changes prevent silent channel swaps, incorrect color controls, uninitialized attributes, and failures that depended on filesystem ordering.

### GUI and Tool Fixes

### Labels

- Label-tree construction uses the supported PyQt5 header-resize API.
- Label colors retain the `#` required for current pyqtgraph color parsing.
- Default colors are stored as `QColor` values, so Reset Colors no longer passes an incompatible string to the color setter.
- Lookup-table size is based on the largest label ID, including label tables whose ordering or parent structure is unusual.
- Empty label tables fail with a clear error.

### Layers

- Saved non-contiguous selections are restored using their actual indexes rather than selecting the first *n* layers.
- Empty saved layer lists no longer index a missing final widget.
- Saved property-list lengths and unique layer links are validated.
- Add Layer supplies the required color argument.
- The toolbar Delete button removes the selected layers instead of treating its Qt `checked` boolean as a layer ID.
- Add and Delete controls are included in the layer-control layout.
- Opacity and blend controls are restored for a single selected layer.

### Cell detector and probe eraser

Cell detection no longer references an undefined mode variable. Grayscale and RGB inputs select a defined detection channel, contour data is normalized safely, and 16-bit inputs are handled without overflowing the expected processing range.

The probe eraser now returns its result consistently instead of reaching a path with no return value.

### Restored layer validation

Loaded pixel layers must match the current image dimensions and include all required metadata. Negative or out-of-range processing levels and mismatched declared sizes are rejected before display. Invalid layers abort the operation instead of partially modifying the image view.

### Atlas Downloads

Atlas downloads now share one hardened implementation:

- Only HTTPS URLs and HTTPS redirects are accepted.
- Requests have connection and read timeouts.
- HTTP error statuses are reported.
- Content length is checked when the server provides it.
- SHA-256 verification is performed when an expected digest is supplied.
- Empty, cancelled, incomplete, or failed downloads are removed.
- Existing destination files are replaced atomically only after verification.
- Progress reaches 100% only after the final file is in place.

Downloader worker threads are retained for their full lifetime, errors propagate back to the dialog, and the GUI no longer performs a blocking preliminary `HEAD` request. This prevents partial atlas files, silent background-thread failures, and avoidable interface freezes.

### Installation and Runtime Behavior

### Supported versions and dependencies

Package metadata now consistently supports Python `>=3.8.10,<3.12`, and PyQt5 5.15.5 or newer is installed for every supported Python version, including Python 3.11.

NumPy is constrained below version 2 while HERBS remains on PyQtGraph 0.12.3. That PyQtGraph release calls the deprecated `np.product` alias during affine atlas slicing; NumPy 2 removed the alias, causing every atlas-rotation update to fail. OpenCV is correspondingly constrained below 4.12 because OpenCV 4.12 and later require NumPy 2 on supported HERBS Python versions. These compatible bounds allow the installer to select NumPy 1.26 and OpenCV 4.11 instead of producing an internally inconsistent environment.

The unused `h5py` and `tables` dependencies were removed. HERBS did not import either library, while `tables` could force an unnecessary native HDF5 build and prevent installation on otherwise supported systems.

The package, installer metadata, and About dialog now obtain `0.2.8.1` from one canonical version value. Project and issue links point to the current `mohebi-n-associates/HERBS` repository.

### Launch options

HERBS can be launched using any of the following:

```bash
herbs
python -m herbs
```

```python
import herbs
herbs.run_herbs()
```

Importing `herbs` no longer imports the complete GUI and CZI stack immediately. The heavier GUI imports occur when the application is launched or the CZI reader is requested.

### Resources and preferences

Icons, stylesheets, UI files, and bundled data now resolve relative to the installed HERBS package. The launcher no longer changes the caller’s process-wide working directory, so relative paths in notebooks, scripts, and embedding applications continue to work normally.

Relative `url(icons/...)` references embedded inside Qt stylesheets are now rewritten to absolute package-resource paths when each stylesheet is loaded. This prevents missing spinbox arrows, splitter dots, tree icons, and combo-box icons when HERBS is launched from a home directory, notebook, or another working directory.

The last selected atlas path is stored atomically in the user configuration directory instead of `herbs/data/atlas_path.txt` inside the installation:

- Windows: `%APPDATA%\HERBS\settings.json`
- macOS: `~/Library/Application Support/HERBS/settings.json`
- Linux: `${XDG_CONFIG_HOME:-~/.config}/HERBS/settings.json`

`HERBS_CONFIG_DIR` can override the configuration directory. Because the old package-local preference was removed, HERBS may ask you to select the atlas folder once after upgrading.

### Maintainability and Verification

Focused modules were extracted for atlas transforms, coordinate checks, slice and layer validation, persistence, download handling, cell-channel selection, package resources, and user settings. This reduces the amount of safety-critical logic embedded directly in the main GUI controller and makes it independently testable.

Version 0.2.8.1 includes:

- 58 automated regression tests.
- Headless GUI construction and resource-path smoke testing.
- Python source compilation checks.
- Targeted Ruff checks for syntax errors and undefined names.
- Wheel-build and package-content verification.
- GitHub Actions coverage for Python 3.8, 3.9, 3.10, and 3.11.

### Upgrade Notes

1. Pull the latest source and reinstall HERBS:

   ```bash
   git pull
   python -m pip install . --upgrade
   ```

2. If prompted, select your atlas folder once so it can be saved in the new user configuration file.

3. Open important legacy `.pkl` project or data files and save them in the new HERBS format.

   A previously merged probe does not contain the new atlas reconstruction metadata. Load its project with the same atlas and merge the probe pieces again before exporting a new `.herbsobj`.

4. If you automate HERBS file handling, update filters and scripts to recognize the new extensions listed above.

5. Use Python 3.8.10 through 3.11. Python 3.12 and later are not declared supported by this release.

### Implementation References

The changes were kept as separate issue-level commits:

| Commit | Change |
| --- | --- |
| `3241b11` | Fix custom atlas coordinate transforms |
| `879b17f` | Reject probe coordinates outside atlas bounds |
| `4583fab` | Expose processed Allen atlas boundaries |
| `4f54836` | Validate restored image layers before display |
| `4071edd` | Return consistent errors for invalid HERBS files |
| `01fb3ba` | Replace executable user files with safe archives |
| `01e56a2` | Make atlas loading failures deterministic |
| `4bc5a66` | Normalize image reader contracts and channel handling |
| `8fe7c3a` | Prevent cell detector and probe eraser crashes |
| `b2ecbaf` | Make atlas downloads atomic and failure-aware |
| `56994ec` | Fix label color reset state |
| `3912cc5` | Restore saved layer selections exactly |
| `cb1765e` | Allow atlas slices at Bregma |
| `db374d4` | Validate custom atlas downsampling factors |
| `9d2f8e7` | Align Python and PyQt package metadata |
| `4828645` | Keep runtime state outside the package tree |
| `99886a2` | Use one canonical HERBS version |
| `c0bc2d9` | Add regression test CI |
| `f6d20ff` | Remove unused HDF5 runtime dependencies |
| `00b5368` | Bump HERBS version to 0.2.8.1 |
