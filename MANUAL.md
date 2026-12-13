# DriftlessMap User Manual

This manual applies to **DriftlessMap 2.10.0**. Section 2 explains how to
install it.

DriftlessMap - Histological E-data Registration in Brain Space - is a desktop
application for aligning rodent histology with a reference atlas, reconstructing
experimental objects in atlas space, and inspecting the result in two and three
dimensions. It supports pre-surgical probe planning, post-surgical probe
reconstruction, virus or tracer expression, cell locations, tissue contours,
and user-drawn lines or areas of interest.

DriftlessMap grew out of HERBS, now a legacy project; the
[HERBS legacy note](ORIGINS.md) records the connection and what is kept for
compatibility with HERBS data.

## Contents

- [Quick start in the 2.0 interface](#quick-start-in-the-20-interface)
1. [What DriftlessMap does](#1-what-driftlessmap-does)
2. [Installation and launching](#2-installation-and-launching)
3. [Concepts and coordinate systems](#3-concepts-and-coordinate-systems)
4. [The DriftlessMap interface](#4-the-driftlessmap-interface)
5. [Downloading, processing, and loading atlases](#5-downloading-processing-and-loading-atlases)
6. [Processing a custom volume atlas](#6-processing-a-custom-volume-atlas)
7. [Loading and preparing histological images](#7-loading-and-preparing-histological-images)
8. [Registering histology to an atlas](#8-registering-histology-to-an-atlas)
9. [Working with layers](#9-working-with-layers)
10. [Working with object pieces and merged objects](#10-working-with-object-pieces-and-merged-objects)
11. [Pre-surgical probe planning](#11-pre-surgical-probe-planning)
12. [Post-surgical probe reconstruction](#12-post-surgical-probe-reconstruction)
13. [Virus, tracer, lesion, and expression registration](#13-virus-tracer-lesion-and-expression-registration)
14. [Cell registration and counting](#14-cell-registration-and-counting)
15. [Drawings, regions of interest, contours, and measurements](#15-drawings-regions-of-interest-contours-and-measurements)
16. [External point data](#16-external-point-data)
17. [Using a two-dimensional slice atlas](#17-using-a-two-dimensional-slice-atlas)
18. [Saving, loading, and exporting](#18-saving-loading-and-exporting)
19. [Menu and shortcut reference](#19-menu-and-shortcut-reference)
20. [Troubleshooting](#20-troubleshooting)
21. [Python API and development](#21-python-api-and-development)
22. [Reproducibility checklist](#22-reproducibility-checklist)

## Quick start in the 2.0 interface

DriftlessMap opens in the 2.0 interface: a list of steps on the left (Project,
Section, Match, Register, Annotate, Results), the images in the middle and the
objects and layers on the right. Until something is loaded, the middle shows
three ways to start:

1. **Map histology to an atlas.** Load a processed atlas folder (**Load atlas
   folder…**) and **Add sections…**, then go through the steps. If you have no
   processed atlas yet, download one once: the Allen mouse atlas, the Waxholm
   or SWC female rat atlas
   ([tutorial](Tutorial/Atlas_Related/download_rat_atlases.md)), or process
   your own (Section 6). Match finds the atlas page
   ([tutorial](Tutorial/Registration_Related/automatic_section_and_landmarks.md)),
   Register pairs landmarks and records your review, Annotate marks and maps
   implants, probes, cells and other annotations, and Results exports them.
2. **Plan an implant.** With an atlas alone, plan where a probe, an optical
   fiber or a microprism goes before surgery
   (Section 11 and the [probe tutorials](Tutorial/Probe_Related/1-Important_to_know_before_you_start.md)).
   **Plan a probe…**, **Plan a fiber…** and **Plan a prism…** ask for the
   atlas folder first, load it and open Annotate with a plan to move into
   place (since 2.8.5; before, they only said to load an atlas, and this start
   screen then went away). Once an atlas is loaded, **Plan on this atlas** in
   the Project step's Atlas card (or "plan a probe", "plan an optical fiber",
   "plan a microprism" in Ctrl/Cmd+K) does the same (Section 11.0).
3. **Continue earlier work.** **Open project…**; it reopens where you left off.

Ctrl/Cmd+K searches every command. The rest of this manual describes each part
in detail, the classic interface (`driftlessmap --classic`) included; the
[tutorials](Tutorial/README.md) walk through common tasks with screenshots.

## 1. What DriftlessMap does

DriftlessMap combines four related activities in one application:

- **Plan:** select a target in a volume atlas and calculate a prospective probe
  trajectory before surgery.
- **Prepare:** load, orient, crop, recolor, and mask a histological image.
- **Register:** pair landmarks in a histological section and atlas slice, then
  use a validated piecewise-affine mesh to transform images and experimental
  annotations between them.
- **Analyze and visualize:** convert annotations into three-dimensional objects,
  assign atlas regions, inspect measurements, compare probes, and export data.

DriftlessMap includes workflows for the Waxholm Space Sprague Dawley rat atlas
(v4.01), the SWC female rat atlas in Waxholm Space, and Allen Mouse CCFv3 2017. It can also process another three-dimensional atlas when
the user supplies an intensity volume, matching segmentation volume, label
table, voxel size, and source-axis directions.

### 1.1 Volume-atlas and slice-atlas workflows

A **volume atlas** is a three-dimensional template and annotation volume. It
supports arbitrary coronal, sagittal, and horizontal sections, limited plane
rotation, atlas-region lookup, three-dimensional meshes, probe reconstruction,
and object analysis.

A **slice atlas** is a calibrated image of one atlas plate. It is useful when a
volume atlas is unavailable, but it does not contain a three-dimensional label
volume. DriftlessMap can register a histological image to it and use its physical
scale, Bregma point, and ruler measurements. Volumetric object reconstruction
and region-aware probe merging are not available in this mode.

### 1.2 Pre-surgical and post-surgical work

The practical distinction is:

- With a volume atlas loaded and no histological image loaded, the Probe Marker
  creates a **pre-surgical plan**. A planned trajectory must contain exactly two
  points.
- With both a volume atlas and histological image loaded, probe points represent
  an observed track. After registration and transfer, DriftlessMap performs a
  **post-surgical reconstruction** from two or more points, potentially collected
  across several sections.

### 1.3 Layers versus objects

This distinction is central to DriftlessMap:

- A **layer** is editable two-dimensional working data in an atlas or histology
  window. Examples are `img-mask`, `img-probe`, `atlas-cells`, and
  `atlas-overlay`.
- An **object piece** is a three-dimensional sample created from the current
  atlas-layer data. It normally represents one section or one part of a longer
  experiment.
- A **merged object** combines related pieces. Merging calculates region
  assignments and the data used by information windows and 3D rendering.

Saving a layer, saving an object, and saving a project therefore serve different
purposes. See [Saving, loading, and exporting](#18-saving-loading-and-exporting).

## 2. Installation and launching

### 2.1 Requirements

DriftlessMap 2.8.5 requires:

- A 64-bit operating system and 64-bit Python 3.10 or newer.
- Python 3.10-3.14 for the core application.
- OpenGL-capable graphics for the 3D view.
- Enough memory for the selected atlas resolution and histology images.

Python 3.14 is recommended for a new core installation. Zeiss CZI support uses
the optional `aicspylibczi` dependency, whose available builds currently limit
the CZI environment to Python 3.10-3.13. Use Python 3.13 when CZI support is
needed.

### 2.2 Desktop installation for end users

Download the Windows ZIP or the macOS DMG from the official GitHub Releases
page. The macOS DMG (`-macOS-arm64.dmg`) is built for Apple Silicon; on an Intel
Mac, use the developer installation below.
The desktop builds include Python and all runtime dependencies. Windows users
extract the entire ZIP and run `DriftlessMap.exe`; macOS users open the DMG and
drag `DriftlessMap.app` to Applications. The 2.8.5 downloads are named
`DriftlessMap-2.8.5-Windows-x64.zip` and `DriftlessMap-2.8.5-macOS-arm64.dmg`.
Release builds are unsigned unless the release notes say otherwise, so the first
launch may require Windows SmartScreen confirmation or Control-clicking the
macOS app and choosing **Open**.

### 2.3 Conda and pip installation for developers

Create an isolated environment so Qt, NumPy, OpenCV, and OpenGL packages do not
conflict with unrelated software:

```bash
conda create --name DriftlessMap python=3.14 -y
conda activate DriftlessMap
python -m pip install --upgrade pip
python -m pip install driftlessmap
```

Use the following environment instead when opening CZI files is required:

```bash
conda create --name DriftlessMap-CZI python=3.13 -y
conda activate DriftlessMap-CZI
python -m pip install --upgrade pip
python -m pip install "driftlessmap[czi]"
```

For source development, clone the repository and use an editable installation:

```bash
git clone https://github.com/mohebi-n-associates/DriftlessMap.git
cd DriftlessMap
python -m pip install -e ".[test]"
```

DriftlessMap installs no top-level `herbs` package or `herbs` command. It can
therefore be installed alongside the original HERBS distribution without
overwriting HERBS-owned files.

### 2.4 Confirming the installation

Check that the selected Python and installed DriftlessMap refer to the intended
environment:

```bash
python --version
python -m pip --version
python -c "import driftlessmap; print(driftlessmap.__version__)"
```

The final command prints the installed version, `2.8.5`.

### 2.5 Launching DriftlessMap

Any of the following launches the same GUI:

```bash
driftlessmap
```

```bash
python -m driftlessmap
```

```python
import driftlessmap

driftlessmap.run()
```

`driftlessmap.run_driftlessmap()` is retained as an alias for `driftlessmap.run()`.

Activate the environment again in each new terminal:

```bash
conda activate DriftlessMap
```

Use `DriftlessMap-CZI` instead if that is the environment you created.

### 2.5 Updating

Update a PyPI installation with:

```bash
conda activate DriftlessMap
python -m pip install --upgrade driftlessmap
```

For a development checkout, run `git pull` before reinstalling the editable
package. Restart DriftlessMap after updating. Read
[What’s New in DriftlessMap](WhatsNew.md) before resuming an important project,
particularly when probe reconstruction or registration behavior has changed.

## 3. Concepts and coordinate systems

### 3.1 Pixels, voxels, and physical coordinates

- A **pixel** is a location in a two-dimensional image.
- A **voxel** is a location in a three-dimensional atlas.
- Physical distances are reported in micrometres (`um`) or millimetres (`mm`)
  using the atlas voxel size or the calibrated slice dimensions.

Histology clicks begin as pixels. Landmark registration maps them to an atlas
slice, and DriftlessMap then converts the registered two-dimensional location into a
three-dimensional atlas voxel.

### 3.2 DriftlessMap internal axes

DriftlessMap stores atlas-space points using these internal axes:

| Position | Axis | Positive direction |
| --- | --- | --- |
| 1 | LR/ML | Right |
| 2 | AP | Anterior |
| 3 | DV | Superior/dorsal |

Many user-facing reports label these values `(ML, AP, DV)`. Configured
Bregma-relative DV values in the internal data are positive dorsally. Some CSV
columns also provide `configured_DV_ventral_mm`, where the sign is inverted so
positive values point ventrally. Always read the column name rather than
assuming a DV convention.

The atlas viewer rearranges and sometimes reverses axes to display conventional
coronal, sagittal, and horizontal sections. Do not manually reinterpret a
display-window `(x, y)` coordinate as a native-atlas coordinate.

### 3.3 Source-atlas coordinates

Every processed volume atlas includes `atlas_axis_info.pkl`, which describes:

- The source volume shape.
- The transpose from source axes into DriftlessMap axes.
- Which source axes were reversed.
- The inverse transformation back to source-atlas voxels.

This metadata is used for external points, self-contained probe reconstruction,
drawing ROI reports, and CSV exports. If it is missing, reprocess the atlas;
do not guess a conversion.

Continuous voxel coordinates use the voxel-edge convention: voxel `i` spans
`[i, i + 1)`, and `floor(value)` is the voxel that holds a point. Exported
source-voxel coordinates such as `allen_DV_vox` follow the same rule, so
`floor(allen_DV_vox)` is the source voxel whose label DriftlessMap reported.
Integer coordinates, such as a slice position or an imported integer point
file, are treated as voxel indices and map to the matching voxel index.

### 3.4 Allen CCFv3 coordinates and estimated Bregma

Allen CCFv3 source voxels use `(AP, DV, ML)` order. DriftlessMap recognizes the
standard 10, 25, and 50 um CCFv3 2017 volumes from their shape, voxel size, and
axis transform. For recognized volumes, information windows and CSV exports
include:

- Raw Allen source voxels.
- Estimated AP and ML coordinates relative to Bregma.
- Depth measured from the local dorsal brain surface.
- An affine DV estimate that is explicitly marked as unsuitable for targeting.

The estimated transform uses a community-derived CCF Bregma location, sagittal
tilt, and DV scale. It is **not ground truth**. For surgical targeting, use
measured depth from the brain surface and validate the convention against the
experimental protocol.

The Allen downloader pre-fills the nearest source voxel to the current
estimated Bregma:

| Resolution | Estimated source voxel `(AP, DV, ML)` |
| --- | --- |
| 10 um | `(540, 44, 570)` |
| 25 um | `(216, 18, 228)` |
| 50 um | `(108, 9, 114)` |

Changing the resolution updates these defaults. If the fields are edited, record
the values used with the experiment.

### 3.5 Configured Bregma and brain-surface depth

For a non-Allen atlas, DriftlessMap reports coordinates relative to the Bregma voxel
stored during atlas processing. In the custom atlas processor, a zero in a
Bregma coordinate means “unspecified for this axis”; DriftlessMap substitutes the
midpoint of that source axis before applying flips and transposition.

Brain-surface depth is calculated locally from the atlas annotation mask. It is
measured from the top face of the dorsal-most labeled voxel directly above the
point, so a point inside that voxel has a depth between zero and one voxel. It is
different from the DV displacement relative to Bregma and from the total length
of an oblique probe.

## 4. The DriftlessMap interface

The application has five main areas:

1. **Menu bar:** file, editing, image, atlas, object, display, and help commands.
2. **Toolbar:** window layouts, drawing and selection tools, registration
   transforms, and context-specific options.
3. **Sidebar:** atlas, segmentation, image, layer, and object controllers.
4. **Plot windows:** atlas sections, histology, slice atlas, and 3D rendering.
5. **Status bar:** current operation, errors, hover coordinates, brain region,
   and coordinate reports.

### 4.1 Plot windows

The View menu and the first toolbar group can show:

- Coronal, sagittal, or horizontal volume-atlas window.
- Histological image only.
- 3D view only.
- Volume atlas plus histology.
- Slice atlas plus histology.
- Four volume-atlas windows: three orthogonal slices and 3D.
- A three-window layout used during atlas/histology/3D work.

The last layout is exposed by the toolbar even though it is not a separate View
menu item.

### 4.2 Sidebar tabs

Use the mouse or `Ctrl+1` through `Ctrl+5`:

#### Ctrl+1 - Atlasing Controller

- Choose coronal, sagittal, or horizontal display.
- Set atlas-label opacity.
- Toggle region boundaries.
- Set horizontal and vertical tilt for each section plane.
- Keep slice angles when changing planes.
- Turn linked crosshair navigation on or off.

Atlas rotation is intended to compensate for an oblique tissue plane. Check all
three views when using rotation; a plausible match in one plane can still be
anatomically wrong in 3D.

#### Ctrl+2 - Segmentation View Controller

- Expand the atlas hierarchy.
- Check a structure to display it and its descendants.
- Change a structure color.
- Reset label colors.

Region colors start from the atlas's own colors, with one change: regions that
touch get clearly different colors. Atlases color related regions alike (in the
Allen atlas the prelimbic and infralimbic areas, which touch, are both green), so
when two touching areas' colors are too close (a CIE color difference below 30),
the smaller area moves to the nearest color that is far enough from all its
neighbors. An area's layers keep one color. About 75 of the Allen atlas's areas
change, mostly to a nearby shade; the rest keep the atlas color. **Reset label
colors** returns to these colors. The 2D views, 3D meshes and the region colors
in probe exports use them.
- Show selected structures in 3D (**Show in 3D view**). Checking a structure
  checks its subregions, so a structure the atlas draws as its layers
  (prelimbic as PL1-PL6b) appears as those meshes.
- Choose `opaque`, `translucent`, or `additive` 3D composition.

#### Ctrl+3 - Image View Controller

- Choose CZI scene and loading scale.
- Load all CZI scenes.
- Move through pages in a grayscale TIFF stack.
- Adjust black and white points, gamma, linear mapping, or spline mapping.
- Enable or disable channels and change their display colors.

At least one image channel remains visible. Grayscale cell selection and
detection require exactly one visible channel.

#### Ctrl+4 - Layer View Controller

- Select one or more working layers.
- Toggle visibility or delete a layer.
- Set opacity.
- Set pixel composition to `Plus`, `Multiply`, `Overlay`, or `SourceOver`.
- Add a placeholder layer or delete the selected layers.

Composition affects blendable pixel layers. It does not change the underlying
scientific values.

#### Ctrl+5 - Object View Controller

- Select, show, recolor, rename, link, or delete object entries.
- Add current atlas annotations as pieces.
- Merge probe, virus, cell, drawing, or contour pieces.
- Unmerge a merged object.
- Open the information window.
- Locate a supported object in 2D.
- Compare linked probes.
- Set merged-object opacity, size/width, and 3D composition.

### 4.3 Toolbar tools

Only one of the main editing tools is active at a time. Selecting a tool reveals
its controls to the right.

| Tool | Purpose and important controls |
| --- | --- |
| Ruler | Two-point length measurement (um when the pixel size is known, see 7.1); color and line width. |
| Pencil | Draw an open line or closed area; color, width, and path type. |
| Eraser | Delete points or erase within the current editable layer; color and radius. |
| Polygon Lasso | Select an inside or outside region for cropping or deletion. |
| Magic Wand | Select pixels by tolerance; optionally clean the mask with rectangular, elliptical, or cross-shaped morphology; convert the mask to virus or contour data. |
| Probe Marker | Mark a probe plan or observed track; choose probe type, site face, multi-shank mode, contact display, and color. |
| Triangulation | Add paired registration landmarks; display the mesh, match boundary rectangles, set boundary-point count and the landmark color (red by default; projects that kept the earlier gray default open red), and inspect mesh quality. |
| Cell Selector | Add cells manually or define a representative cell for blob detection; choose color and inspect counts. |

The transform actions are:

- **Transform to Atlas Slice Window:** warp histology into atlas-slice space.
- **Transform to Histological Image Window:** warp atlas data into histology
  space.
- **Accept and Transfer:** transfer the current probe, virus, cell, drawing, or
  contour annotations through the accepted registration. The transferred
  section marks are kept in a mapping record (see **Kept marks** below) and stay
  visible on the section as faint, read-only marks.

Clicking an active transform action again removes its overlay so landmarks can
be edited.

### 4.4 Status bar

Watch the status bar throughout a workflow. It reports more than completion:
invalid inputs, unmatched landmarks, unavailable tools, current pixel
coordinates, atlas voxels, region hierarchy, configured Bregma coordinates,
estimated Allen AP/ML coordinates, and surface depth can all appear there.


### 4.5 The 2.0 interface

The redesigned 2.0 interface opens by default, from
`driftlessmap`, `driftlessmap-v2`, `python -m driftlessmap.v2` and the desktop
application. It runs on the same engine as the classic interface, reads and
writes the same project files, and keeps its preferences separate.

A button shows the busy cursor as soon as it is clicked, and longer work opens
a progress window within a fraction of a second, so there is no need to click
again. Clicks and key presses made while the window is busy are ignored
instead of repeating the action afterwards.

To start the classic interface instead:

```bash
driftlessmap --classic
```

In the desktop application, pass `--classic` (for example in a Windows
shortcut's target) or set the environment variable
`DRIFTLESSMAP_INTERFACE=classic`. A command-line flag wins over the variable.
In the 2.0 interface, **Help > Open the classic interface** opens the classic
one in a new window; in the classic interface, **Help > Open the 2.0 Preview**
does the reverse. Open a copy of a project
when trying the preview: projects it saves use payload schema 3, which
DriftlessMap 1.6 and earlier refuse.

The window has four areas:

- **Steps** on the left: Project, Section, Match, Register, Annotate and
  Results. Each step shows its current state under its name (for example
  "registers on DAPI only" or "10 pairs · review pending"). Steps are not a
  wizard; move between them freely. Keys 1 to 6 switch steps.
- **The canvas** in the middle, with Compare, Atlas, Section, 3D and
  Multi-plane views. When a tool is active, its options appear in the row
  above the image.
- **Objects, Layers and Regions** on the right. Checked regions are
  highlighted in the atlas and, with **Show checked regions in 3D** (on by
  default), drawn in the 3D view. Type in **Find a region** above the tree
  to narrow it to the regions whose acronym or name holds every word you
  type (with their parents); Enter selects the best match (since 2.8.5).
  **Region opacity in 3D** below it makes the checked regions see-through, so
  probe tracks and implants inside them show (100% draws them solid). A
  checked region is drawn in 3D as one smooth surface around it and all its
  sub-regions, built from the atlas labels when first shown (since 2.8.5;
  before, a region such as PL showed as its layers' coarse meshes, one over
  another).
- **The status line** at the bottom: the last message, the atlas and section,
  and whether there are unsaved changes. Changing views, zooming or selecting
  never counts as a change; adding a probe, even before marking it, does.

**Stopping half-way.** Save the project whenever you need to stop, even in the
middle of a step. Opening it again returns you to where you left off: the
same step and view, the selected implant or probe, probes you added but have
not mapped yet, track points marked but not yet mapped, **Mark track**
switched on again if it was on, and an outline you were still drawing (keep
clicking to finish it). Landmarks, marks, mapped sections, parts and built
objects are all part of the project as always. Save prompts include these edits,
implant settings, probe planning and every annotation, even edits that leave an
image's dimensions or total intensity unchanged. Navigation and selection alone
do not mark the project dirty. If opening a different project fails, the previous
project and its unsaved work and undo history are restored from memory. If a
widget failure also prevents recovery, DriftlessMap preserves a recovery `.dmap`
when possible, reports its location, and disables saving the partial session;
open the recovery project before continuing.

What each step does:

| Step | Main actions |
| --- | --- |
| Project | Load atlas; the project's **Sections** (add, open, rename, order, remove; Section 7.7); open, save, save a portable copy; atlas download and slice-atlas tools |
| Section | Per-channel name, colour, visibility and display range; brightness, contrast, gamma and Auto (ImageJ-style, saturating 0.35% of samples) for the channels ticked under **Adjust** (those on screen unless you choose; Section 7.4); **Register** ticks that choose the registration channels, with a preview of the registration input; under the Adjust, Show and Register columns, **All** / **None** ticks or unticks the whole column (Show offers only All: one channel always stays visible), and each colour swatch names its colour in its tooltip (since 2.6.0); the **pixel size** (from the file, or entered with **Pixel size...**), used by the scale bar, the ruler and Find atlas section; rotation, flips, crop and clean-up |
| Match | Find atlas section in the chosen **Section plane** with the chosen channels, at the section's real size; for sagittal pages the hemisphere and distance from the midline, with **Other hemisphere**; the plane, depth and tilt controls of the 1.x Atlasing Controller |
| Register | Suggest landmarks; add, move and delete pairs; a list of pairs marked Outline, Internal, Edited or Manual; mesh check; **Mark review complete**, enabled once the four-point checklist is ticked (hemisphere and orientation, internal anatomy, region boundaries, torn or missing tissue; the ticks clear when the registration changes; since 2.6.0); warp preview in either direction, with **Blink** (the warped section flips on and off) and **Checkerboard** (section and atlas in alternating squares) to compare edges; both only change what is shown, never the saved or exported preview, and end when you leave the step (since 2.6.2). Mark review complete needs the checklist from the command palette too |
| Annotate | **Implants:** one list of optical fibers, microprisms and probes, added with **Add implant…**. A fiber or prism: outline each section, **Map this section**, **Build**; reports the fiber tip or the prism bottom and ML edges (Section 12.7). A probe: for each section that shows its track, **Mark track**, click along it, **Map this section** (this maps the marks with the current registration and files them under the probe); **Build** one probe from all its sections, **Rebuild** after adding more; **Delete…** removes a probe with its parts, built object, mapping records and any marks still being placed for it; **Probe settings** holds multi-probe layouts and saved probe settings. Cells, colour detection, drawing, erasing, lasso and measuring. **Map annotations to atlas** shows where cells, expression, contours and drawings are (Mark → check registration → map → make parts → build → inspect) and offers the next step as one button (since 2.6.0); mapping prepares the warp preview itself. The individual Make parts / Build / Edit parts buttons remain |
| Results | Region tables, show on plane, compare, 3D options, export and import. **Export all results…** writes everything available into one new folder (below); the single-kind exports stay under **Individual files** |

Probes are grouped by name, so the sections of one probe combine and different
probes stay separate without renaming parts. Probe names cannot contain "-".
In pre-surgical planning (no section loaded), click the entry point and the tip
on the atlas instead.

Buttons that cannot run yet are greyed out; hover over one to see what is
missing (an atlas, a section, landmark pairs or a selected pair). Match and
Register show a banner when the atlas or section is missing. Until something
is loaded, the canvas shows buttons to load an atlas, load a section, open a
project or download the Allen mouse atlas.

Display settings (colour, visibility, brightness, contrast, gamma, curves)
change only how the image looks; the pixel values, registration input and
coordinates stay the same. Channels are coloured at the resolution the screen
shows, so display changes stay quick on whole-slide images; zooming in shows
full resolution. Mapping without a review is allowed and is recorded
as not reviewed. Review fingerprints also identify the triangle connectivity,
and, for an image file with several pages, scenes or planes, which one is shown
(since 2.5.4): moving to another page makes the review and the mappings of the
section out of date until you return to that page. (Reviews and mappings of
such files made before 2.5.4 did not record the page and show as out of date
once; review them again.)
Projects reviewed before 2.0.0a26 need a fresh review; their stored results are
preserved, and marks mapped with the same landmarks, page, tilt and image stay
current. If a project's probe settings cannot be restored, the project still
opens without them and says so below the image.

**Ctrl+K** (Cmd+K on macOS) opens a command search. It finds every 2.0
command and every 1.x menu command by its old name, for example "merge" or
"triangulation". Single-key shortcuts (P add or move landmark points,
M measure, V no tool, B region boundaries, Delete remove the selected landmark
pair) do not fire while you type in a field; Escape stops the current tool.

**Steps** (left end of the view bar) shows or hides the step list and step
panel; **Objects** (right end) shows or hides the objects, layers and regions
panel. In a narrow window they show as ◧ and ◨. The View menu's **Show task
column** and **Show objects and layers** do the same (since 2.7.0).

**Focus** (top right of the view bar), **View > Focus on images** or
**Ctrl+Shift+F** (Shift+Cmd+F on macOS) hides the step list, the step panel
and the objects/layers panel so the atlas and section views fill the window;
the same again brings them back. Tool options above the image stay available
while focused. **View > Show task column** and **Show objects and layers**
hide one side only. In a window narrower than 1360 pixels the objects and
layers column folds away by itself (a message says so) and returns when the
window is widened; showing or hiding it by hand overrides this. Narrower than
1200 pixels, the step list shows only the step numbers; each number's tooltip
gives the step and its status (since 2.6.0).

Messages appear at the bottom left. Warnings and errors are also counted
there (*⚠ 2 messages*); click the count, or choose **Messages of this
session** (Ctrl/Cmd+K), to read every message of the session and copy them.

**View > Show region boundaries** (B) outlines the atlas regions on the atlas
view, without names. The lines are drawn in a light blue that stays visible on
the dark atlas template and on a bright brightfield section previewed with
Section on atlas, which makes it easy to judge how well the warped section
follows the anatomy. It is the same switch as **Show Boundary** in the 1.x
atlas controls.

Known limits of the preview:

- Building still replaces parts with the object (Edit parts restores them).
  The interface says so before you act.

## 5. Downloading, processing, and loading atlases

### 5.1 Atlas storage rules

Use one dedicated folder per processed atlas.

Do not:

- Store an atlas inside the DriftlessMap source or installed package directory.
- Put two atlas resolutions or species in the same folder.
- Move, rename, or partially copy a processed atlas folder during a project.
- Edit the generated `.pkl` caches manually.

Atlas processing creates large implementation-specific caches and meshes. Keep
the original downloaded files and processed output together, and back up the
entire folder.

### 5.2 Rat atlases

Two rat atlases can be downloaded. Both are in Waxholm Space (WHS): the same
512 × 1024 × 512 grid of 39.0625 um voxels, the same Bregma and Lambda, and
the same region numbers, so coordinates and regions compare directly between
them.

- **Waxholm Space rat brain atlas (v4.01).** Sprague Dawley rat; an MRI (T2*)
  template with 224 regions (Kleven et al. 2023), from NITRC. NITRC asks you to
  accept its terms (CC BY 4.0, and cite the atlas) before downloading; the
  dialog shows them and downloads only after you tick *I agree*. About 950 MB.
- **SWC female rat brain atlas (in Waxholm Space).** Lister Hooded female rats;
  a serial two-photon microscopy template from the Sainsbury Wellcome Centre,
  registered to Waxholm Space, with the Waxholm v4.01 regions, as packaged by
  BrainGlobe. Its template looks more like a histology section than the MRI
  template does. Regions are labelled only where the template has tissue (a
  few, such as parts of the spinal cord, are left out). About 200 MB.

In the 2.0 interface choose **Project > Atlas tools > Download Waxholm rat
atlas (v4.01)…** or **Download SWC female rat atlas…** (classic: **Atlas >
Download Waxholm Rat Atlas** / **Download SWC Female Rat Atlas**):

1. For Waxholm, read the terms and tick *I agree*.
2. Choose an empty folder, or one with an earlier download of the same atlas
   (files already there with the right checksum are not downloaded again).
3. Click **Download** and wait for every file to finish.
4. Click **Process and open atlas**, and leave the dialog open until
   processing completes; the atlas then opens.

Every file is checked against its published SHA-256 checksum; a changed
upstream file is refused instead of processed. If a download fails, the button
becomes **Retry failed downloads** and fetches only what is missing. While
processing, the dialog names the stage (for example *Building region meshes:
120 of 224*). If processing in a folder stopped part-way (the dialog was
closed, or the program quit), choosing that folder says so, and **Process and
open atlas** starts it again with the downloaded files (since 2.6.0). The region hierarchy comes from
the downloaded atlas itself. Processing also writes `atlas_axis_info.pkl`, which
probe building and external cell points need; rat atlas folders processed by
2.5.0 or earlier lack it, so open the same download again, choose the folder
and click **Process and open atlas** (the downloaded files are reused). Folders
downloaded before 2.5.0 (Waxholm v4) keep working with the labels they were
processed with; download v4.01 into a new folder. A project records the content of its atlas, so the other rat atlas or
another Waxholm release is not accepted in its place. The tutorial
[Downloading the rat atlases](Tutorial/Atlas_Related/download_rat_atlases.md)
walks through both downloads with screenshots.

Downloads are written atomically and use HTTPS. A failed or incomplete download
does not replace an existing valid file.

### 5.3 Allen mouse atlas

1. Select **Atlas > Download Allen Mice Atlas**.
2. Choose 10, 25, or 50 um resolution.
3. Review the estimated Bregma source voxel `(AP, DV, ML)`.
4. Click **Download**, choose a dedicated destination folder, and wait for the
   template and annotation downloads.
5. Click **Download Meshes** and wait for all structure meshes.
6. Click **Process**. If the dialog was reopened, select the folder containing
   the raw volume, annotation, label table, and complete downloaded meshes.
7. Load the processed folder with **File > Load Atlas**.

Resolution trade-offs:

- **10 um:** finest sampling and largest memory/storage cost.
- **25 um:** a practical balance for many workflows.
- **50 um:** fastest and smallest, with coarser spatial sampling.

Processing must complete for the selected resolution. Do not combine a 25 um
annotation with a 10 um template or meshes from another folder.

### 5.4 Loading and navigating a processed volume atlas

Use **File > Load Atlas** and select the folder, not an individual file. The
toolbar’s atlas icon loads the previously selected folder from user
preferences. If that folder was moved, DriftlessMap asks for a new location.

A project's landmarks, mappings and objects are in the coordinates and regions
of the atlas they were made with. Once a project has any of them, loading a
different atlas is refused (since 2.5.5); loading the same atlas again, or a
copy of it from another folder, is allowed, also when that copy was processed
on another computer (since 2.9.4; see "The same atlas on another computer"
under Save Project). If the loaded atlas's own
files changed or disappeared after loading, nothing can be compared with
them, so any replacement is refused (since 2.6.1); restore the files, or save
and reopen the project, which checks the atlas by its saved checksum. To work with another
atlas, save the project and start a new one: **New project** in the Project
step's Project file card, or **File > New project** (Ctrl+N, Cmd+N on macOS),
in the 2.0 interface. It asks to save unsaved work, then whether to keep the
loaded volume atlas: **Keep the atlas** starts the new project with it, without
reading it again; **Close the atlas too** returns to the start screen. Every
section, landmark, mark, object, layer, implant and probe of the old project,
and its undo history, go; the project file on disk is unchanged, and the new
project is saved only when you save it, under a new name (since 2.7.0).
**File > New window** (Ctrl+Shift+N) opens an empty second window instead. In
the classic interface, start DriftlessMap again.

After loading:

1. Choose the section plane in the Atlasing Controller.
2. Use the page slider or its slow/fast arrow buttons.
3. When a slice window has keyboard focus, the Left and Right arrow keys move
   by one page.
4. Adjust atlas intensity with the vertical LUT control beside the image.
5. Toggle **Show Boundary** for region outlines (drawn in light blue, so they
   stay visible over a warped brightfield section).
6. Select structures in the Segmentation View Controller.
7. Use **Navigation** in the four-window layout to link the orthogonal
   crosshairs.
8. Use the View menu for the 3D mesh and plane/axis controls.

Programmatic page changes update immediately; rapid dragging coalesces
intermediate renders and shows the latest selected page.

### 5.5 Expected processed-atlas files

A complete folder normally contains at least:

| File | Purpose |
| --- | --- |
| `atlas_pre_made.pkl` | Normalized intensity volume and atlas metadata. |
| `segment_pre_made.pkl` | Integer annotation volume and unique labels. |
| `atlas_labels.pkl` | Region IDs, names, acronyms, hierarchy, and colors. |
| `atlas_meshdata.pkl` | Whole-brain mesh. |
| `atlas_small_meshdata.pkl` | Per-region meshes. |
| `atlas_axis_info.pkl` | Invertible source-to-DriftlessMap axis transform. |

Processed atlases may also contain orientation-specific boundary caches and
raw source files. DriftlessMap can load the core volumes without eagerly loading the
large boundary caches, but meshes are required for the normal 3D workflow.

## 6. Processing a custom volume atlas

Select **Atlas > Atlas Processor**.

### 6.1 Required source data

| Input | Requirement |
| --- | --- |
| Volume | A non-empty 3D NIfTI (`.nii`, including compressed NIfTI accepted by nibabel) or NRRD (`.nrrd`) intensity volume. |
| Segmentation | A 3D NIfTI or NRRD integer-label volume with exactly the same shape. |
| Mask | Optional 3D mask, or a 4D mask with one trailing singleton channel, with the same spatial shape. |
| Label information | CSV or Excel `.xlsx` table. Only the first Excel sheet is read. |
| Voxel size | Positive finite value in micrometres. |
| Axis directions | One non-duplicated anatomical direction for each source x, y, and z axis. |

All source files selected in one processor session should be in the same
folder. The processed files are written into that folder.

### 6.2 Label table

Column names are case-insensitive. These columns are required:

| Column | Meaning |
| --- | --- |
| `id` | Integer value stored in the segmentation volume. |
| `name` | Full structure name. |
| `acronym` | Short structure label. |
| `parent_id` | Parent structure ID; use a negative value for a root. |
| `structure_id_path` | Slash-delimited hierarchy such as `/997/8/567/`. |

`color_hex_triplet` is optional. If it is absent, DriftlessMap assigns random colors.
For reproducibility, provide six-digit hexadecimal colors and keep the label
table with the source atlas.

Every nonzero label used by the segmentation should have a corresponding table
row. Label `0` is conventionally background.

### 6.3 Bregma, axis directions, and mesh factor

Enter Bregma as three **source-volume voxel coordinates** before any DriftlessMap axis
conversion. A zero component is treated as unspecified and replaced by that
source axis’s midpoint.

For each source dimension, choose one of:

- Left hemisphere to right hemisphere.
- Right hemisphere to left hemisphere.
- Posterior to anterior.
- Anterior to posterior.
- Superior to inferior.
- Inferior to superior.

Each anatomical axis group must be used exactly once. DriftlessMap applies the same
flips and transpose to intensity data, segmentation, and Bregma, then writes
the inverse mapping to `atlas_axis_info.pkl`.

The **Factor** controls mesh downsampling. It must be an integer of at least 2
and cannot exceed any volume dimension. Larger values reduce mesh detail and
processing cost. Start with 2 unless the volume is too large to process
practically.

The dialog includes Lambda fields for forward compatibility; current custom
atlas processing and coordinate reports use the configured Bregma.

### 6.4 Processing sequence and validation

1. Select the intensity, segmentation, optional mask, and label files.
2. Enter Bregma, voxel size, factor, and all source-axis directions.
3. Click **Start Process**.
4. Keep the dialog open until it reaches 100% and closes.
5. Load the output folder and visually check all three planes, region labels,
   Bregma location, and 3D mesh.

Processing stops if volume shapes differ, the label table is incomplete, the
factor is invalid, or a file cannot be read. Do not use an atlas merely because
its intensity image looks correctly oriented; confirm segmentation and Bregma
alignment as well.

## 7. Loading and preparing histological images

### 7.1 Supported image types

Use **File > Load Image** or the histology-image toolbar button.

| Type | Current behavior |
| --- | --- |
| TIFF `.tif`, `.tiff` | 8- or 16-bit grayscale, RGB, channel-last/channel-described data, or a grayscale page stack. Multi-series and unsupported layouts are rejected. |
| CZI `.czi` | Optional dependency; grayscale or RGB, scene selection, mosaics/non-mosaics, and scaled loading. |
| JPEG `.jpg`, `.jpeg` | Loaded as 8-bit RGB. |
| PNG `.png` | Loaded as 8-bit RGB. |
| BMP `.bmp` | Loaded as 8-bit RGB. |

**Pixel size and scale bars.** The histology view and the atlas views show a
scale bar in the bottom-right corner that keeps a round length (1, 2 or 5 x
10^n um) as you zoom. The atlas bar uses the atlas voxel size; a slice atlas
shows one once its width is registered. The histology bar uses the image's
pixel size: CZI files record it, and TIFF files when they carry OME
`PhysicalSizeX`, ImageJ calibration (for example "micron") or resolution in
centimetres. Resolution in inches is used only when finer than 20 um, because
editors write 72-600 dpi regardless of the image; a resolution without a unit
is ignored. When the file records no size, use **Image > Pixel Size...** (2.0
interface: Section step, **Pixel size...**) to enter micrometres per pixel of
the full-resolution image; the entry is saved in the project, and the last
value you typed is offered for the next image. **Use the file's value** returns
to the recorded size. The ruler measures in um whenever a pixel size is known.

DriftlessMap supports up to 16 non-RGB image channels, kept at their native 8-
or 16-bit depth. Images with more channels are refused rather than truncated.
An RGB image has three display channels but is treated as one RGB cell-count
category.

### 7.2 CZI scenes and scale

Before loading a CZI file:

- Set **Scale** to the percentage needed for registration.
- Enable **Load ALL Scenes** only if all scenes are required immediately.

If all scenes are not loaded, use the Scene slider later; DriftlessMap reads a scene
when first selected. Changing the scale rereads the current CZI scene. Begin
with a modest scale for landmark placement, then increase it if cell or boundary
work needs more detail. Higher scale increases time and memory use.

### 7.3 TIFF pages and channels

A grayscale TIFF page stack shows page navigation under the image. RGB TIFF,
multi-channel TIFF, and page-stack TIFF are intentionally distinct:

- RGB samples display as three color channels. An alpha channel is not shown,
  and DriftlessMap says so when it loads the file.
- A channel axis displays up to 16 independent grayscale channels, at their
  native bit depth.
- A page axis displays one section at a time. In a hyperstack (for example
  ZCYX from ImageJ or OME-TIFF), Z is browsed as pages and every channel is
  kept. If the file has a further axis, such as time, one plane of it is used
  (the first by default) and DriftlessMap reports which. In the 2.0 interface,
  the Section step's Image card shows a plane box for each such axis; choose
  a plane and press **Read plane**. This loads the section again, which
  clears its landmarks. The chosen plane is saved in the project and read
  again when the project reopens from the original file.
- Several series in one file become scenes, read when first shown. They must
  share one bit depth and channel layout.
- Pyramidal TIFFs (for example OME-TIFF whole-slide images with stored
  sub-resolutions) open at full resolution. The **Scale** slider, shown for
  such files as for CZI, reads a lower level instead: it snaps to the coarsest
  stored level that keeps at least the chosen resolution. The level read is
  saved in the project and read again when the project reopens from the
  original file. Pyramids of page stacks are read at full resolution only.
- Channel names and colours are read from OME-TIFF or ImageJ metadata when the
  file has them. A named channel without a stored colour gets its conventional
  colour (DAPI and Hoechst blue; GFP, YFP, FITC and 488 green; tdTomato,
  mCherry, RFP, Cy3 and 555–594 red; Cy5 and 647 magenta; brightfield grey),
  each colour once. A coloured channel without a stored name (an ImageJ
  composite, for example) is named after its colour, such as Blue or Orange;
  channels with neither are named Gray, Red, Green, Blue, as in 1.x. Colours
  and names are display settings and can be changed per channel.

If a TIFF is rejected, the message names the reason. Inspect the file's axes,
series, sample type and channel count in the exporting microscopy software.

### 7.4 Display adjustments

In the Image View Controller:

1. Toggle channels to isolate the anatomy or signal of interest.
2. Change a channel’s display color if needed.
3. Adjust Black and White to set the displayed intensity interval.
4. Use Gamma for nonlinear brightness adjustment.
5. Choose `linear` or `spline` for manual curve control.
6. Use **Reset** to restore the mapping.

In the 2.0 interface's Section step, the **Channels** card has an **Adjust**
tick on each row. Brightness, Contrast, Min, Max, Gamma, **Auto** and **Reset**
change every ticked channel. The ticks follow **Show** (the channels on screen)
until you tick or untick one yourself; loading another section makes them follow
**Show** again. With several channels ticked, Brightness and Contrast move each
channel's window while keeping its own contrast or brightness, Min, Max and
Gamma set the same value on each, and Auto and Reset compute each channel's own
range. The line above the sliders names the adjusted channels, marks hidden ones
and says whose values are shown when they differ. **Auto all** sets every
channel. Brightness is brighter to the right (before 2.7.0 it ran the other
way).

Above the section image, a **Brightness** strip has one slider per channel, in
the channel's colour, so each channel can be brightened while you look at the
image in any step. A slider moves its channel's display window and keeps its
contrast, like Brightness in the Section step, and both show the same values.
**Auto** and **Reset** on the strip set every channel as Auto all and Reset do.
Hidden channels' sliders are greyed. Click **Brightness** to fold the strip
away (since 2.7.0).

These controls change the display lookup table. When scientific intensity
values matter, preserve the original source image and document display
settings rather than treating a screenshot as quantitative data.

### 7.5 Orientation and cropping

The Image menu provides 180-degree, 90-degree, and one-degree rotations plus
horizontal and vertical flips. A reliable sequence is:

1. Load the image.
2. Use large rotations or flips to establish orientation.
3. Turn on View grids if helpful.
4. Use one-degree rotations for fine adjustment.
5. With Polygon Lasso, click around the retained region. Clicking on or near
   the first point (within about 12 screen pixels) closes the lasso; clicking
   any other drawn point leaves it unchanged.
6. Choose **Image > Crop** (**Crop to lasso** in the Section step). An open
   lasso of three or more points is closed for you.

Crop uses the lasso’s rectangular bounding box. It does not create an arbitrary
non-rectangular image boundary. A click after a lasso is closed starts a new one.

### 7.6 Creating a process layer and removing background

Choose **Image > Process** to make the current image editable as an
`img-process` layer.

To remove a color/intensity-selected background:

1. Activate Magic Wand.
2. Choose a visible selection color and a tolerance.
3. Click the background. Hold Shift while clicking to union additional
   selections.
4. Optionally select a morphology kernel and size to remove small islands and
   close small gaps.
5. Select the `img-process` layer.
6. Press Delete or Backspace to remove the current mask from the process image.
7. Repeat, or use Eraser for local cleanup.

To limit deletion geometrically, close a Polygon Lasso, select whether to keep
inside or outside, activate the target `img-process` or `img-mask` layer, and
press Delete/Backspace.

Use **Image > Reset** to discard processed-image changes and return to the
loaded image state.

### 7.7 Several sections in one project

A project keeps every section you load. **Add sections…** (Project step;
**File > Load Image** in the classic interface) loads images as new sections
and keeps the open one. Since 2.6.0 you can choose several files at once; they
are added in natural name order (s1, s2, s10). If one is a TIFF with several
pages, you are asked whether each page should be its own section (named
*stack.tif · page 2*, with its own landmarks, review and mappings) or the file
one section whose page you choose in the Section step. A stack's pages are read
once for all its sections, and a progress window names each section as it is
added; **Stop after this section** ends the batch with the sections added so
far (since 2.6.3). If the file changes while its pages are added, the rest are
not added. Each section has its own image (after rotations, flips
and crops), display and registration channels, pixel size, landmarks and mesh,
review, the atlas plane, page and tilt it was matched to, its marks and layers,
and its unmapped implant outlines. The atlas, objects, mapping records,
implants and probes belong to the project and are shared by all sections.

The **section bar** above the images (2.0 interface, since 2.6.0) shows which
section is open, its position (*2/5 · pfc-2.tif*) and, for an image file
with several pages, scenes or planes, which one is shown (*page 2*). Choose
another section from its list, or use ◀ ▶ (Ctrl+PgUp / Ctrl+PgDown), to open
it without leaving the step you are in.

The **Sections** card in the Project step lists the sections in order with
their plane and page, landmark pairs, review state and what was mapped from
them; the open one is marked. **Open** (or a double-click) switches to the
selected section exactly as it was left; its mappings are current again, so
**Edit marks**, **Update mapping** and mapping once more (which replaces that
section's earlier part, not the other sections') work as before. Undo history
is cleared when you switch. **Rename…** and **Move up/down** change only the
list. **Remove…** deletes a section's image, landmarks and marks; when
something was mapped from it, you choose whether its mapped results (and the
parts made from them) are kept or removed. Removing them takes apart a built
object that used them, such as a fiber built from several sections; the parts
the other sections contributed stay, so build it again from them (since
2.5.2). Removing a section clears the Undo mapping step history. In the
classic interface, **File > Sections…** does the same.

Implants, probes and other objects are built from the mapped parts of all
sections. The step list shows "section 2 of 3", Annotate names the other
sections with mappings, the Implants list says how many sections an implant
was built from, and each object's tooltip names the sections its parts came
from. Projects saved before 2.4 open as one section; results mapped from their
earlier sections are kept and listed as sections without a stored image.

Every section's image is saved in the project, so a project with several large
sections is correspondingly larger (two sections of 276 MB and 6 MB: 162 MB).
When a section is opened, DriftlessMap looks for its original file by checksum,
also next to the project if the folder moved; if the file is missing or
changed, it opens the section's saved image. A portable copy packs every
section's original file. Sections that are not open are kept in temporary
memory-mapped files rather than in memory.

## 8. Registering histology to an atlas

Registration creates a shared triangle mesh from paired atlas and histology
landmarks. That same topology is used for both image-warp directions and for
probe, virus, cell, contour, and drawing transfer.

### 8.1 Prepare the two views

1. Load and orient the volume or slice atlas.
2. Select the correct section and, for a volume atlas, the correct plane tilt.
3. Load and prepare the corresponding histological image.
4. Show **Volume + Histology** or **Slice + Histology**.
5. Avoid resizing or rotating the source image after placing landmarks.

### 8.2 Suggest the section and landmarks automatically

DriftlessMap can propose a starting point for registration with a volume
atlas. Both steps are suggestions: always review the result before
transferring anything.

**Choosing the registration channels.** Both assistants use the channels chosen
with **Atlas > Registration Channels...**, not what is visible on screen. For a
multichannel image, choose them before the first run (DriftlessMap asks if you
have not): for example DAPI only, so a bright tracer channel does not change
the tissue outline or the match. Each chosen channel is scaled between its
0.5th and 99.5th percentile and the chosen channels are averaged. **Legacy**
uses every channel exactly as DriftlessMap 1.6 did, and is used for RGB images
and for projects saved before this option existed. The choice is saved with
the project.

**Atlas > Suggest Atlas Section...** compares the loaded histology with the
atlas and ranks candidate sections:

1. Load the volume atlas and the histology section. A single, whole section
   on a plain background works best; the tissue outline is found by
   thresholding. Brightfield sections (dark tissue on a bright slide) are
   recognised from their bright border: uneven illumination is flattened,
   and the section is compared as bright tissue on a black background, like
   the atlas template. Suggest Landmarks prepares the section the same way.
   Coronal and sagittal sections are kept upright (dorsal side on top)
   unless a rotated or flipped orientation matches the outline clearly
   better (by more than 0.05); otherwise close orientations are told apart by
   internal anatomy. Of two mirror images the unflipped one is shown: the
   side is your choice below.
2. Choose **Atlas > Suggest Atlas Section...** (in the 2.0 interface, choose
   the **Section plane** in the Match step and press **Find atlas section**).
   Say which plane the section is cut in: coronal, sagittal or horizontal.
   The search then stays in that plane. The outline is compared without its
   physical size, so a small slice of one plane can resemble a whole section
   of another; choose **Not sure** only to compare all three planes. The
   plane starts at your last answer, or at the plane named in the image file
   name (`..._coronal_...`, `sagittal`/`sagital`, `horizontal`/`axial`).
   If the image has no recorded pixel size (see 7.1), you are asked for it
   first; **I don't know** carries on with a guessed size (see below).
   The comparison runs in the background and takes about 15-30 seconds.
   Fine atlases (for example Allen 10 µm) are searched on a copy sampled to
   at most 560 voxels per side (30 µm for Allen 10 µm); each suggested depth
   is then refined page by page at full resolution.

   **Real size and partial sections.** Depth and tilt are found by placing
   the section, at its real size, *inside* each atlas slice. Fixed tissue
   shrinks and flattens, so the section may be enlarged by 0.9-1.5x and
   stretched in height by 0.8-1.3x; the dialog shows the result as "tissue at
   N % of atlas size". The fit charges each point of the section's outline
   its distance to the atlas outline, capped at 180 µm, so a cut or torn edge
   inside the brain costs little, and penalises tissue lying outside the
   brain. A section missing part of the brain (often the ventral part) is
   therefore placed where it belongs instead of being stretched over the
   whole slice. On sections cut from the Allen 10 µm atlas with 35 % of the
   ventral part removed, depth was found within 110 µm (also with the
   tissue shrunk to 78 %); comparing outlines scaled to fill the slice had
   missed by up to 5.2 mm. Without a pixel size the section is sized to each
   slice's width and allowed to be narrower; such suggestions are at most
   **medium** confidence.
3. The dialog reports the most likely plane (coronal, sagittal or horizontal)
   and how clearly it was preferred (**clear**, **uncertain** or
   **ambiguous**), the orientation the section needs, and up to six candidate
   sections. Each shows your section on the left and the atlas on the right,
   with its depth, cutting-angle tilt, score, **confidence** (high, medium
   or low, with a number out of 100; hover for the reasons) and, when the pixel size is known, the
   tissue size relative to the atlas ("tissue at 78 % of atlas size"). The score only ranks the candidates
   against each other. Confidence is the lowest of: how well the section's
   internal anatomy agrees with the atlas (below 0.5 is medium, below 0.3
   low), how far apart the depths that fit about as well lie (more than
   0.5 mm is medium, more than 1 mm low), at most medium when the pixel size
   was unknown, and, when the plane was detected, how clearly it won. The outline alone is not used: wrong pages often fit
   the outline well. The number puts each of these on one scale, where the
   medium limit is 50 and the high limit 80, and shows the weakest: below 50
   is low, 50-79 medium, 80 and above high. It is a scale, not a probability.
   Anatomy agreement counts only as much of the section as lies inside the
   slice's brain, so a slice at the edge of the brain that holds a sliver of
   it cannot win on a few well-matching pixels. On low confidence, check carefully or place the section
   by hand. The thresholds were set on sections cut from the atlas, where
   the answer is known; they are not yet checked on real sections with
   known positions.
4. Pick the candidate that looks best. Brain outlines are left-right
   symmetric, so the side cannot be detected; choose it from what you know
   about the tissue, such as the injected or implanted side. For coronal and
   horizontal sections the choice says where the **animal's right side** is
   in your section as currently shown (for example "toward the left of your
   section"). For sagittal sections it names the **Right** or **Left
   hemisphere**. The atlas convention is that positive medio-lateral
   coordinates are on the animal's right, as in the probe exports.
   For sagittal sections the 2.0 interface's Match step also names the
   hemisphere of the page shown, and its distance from the midline, under
   **Plane, depth and tilt** and in the canvas header. **Other hemisphere**
   moves to the page at the same distance on the other side. When the file
   name says left or right and the page shown is in the other hemisphere,
   the Match step points it out.
5. Leave **Apply the suggested cutting-angle tilt** on to use the tilt, and
   **Rotate/flip the histology to match** on to orient the image. Rotating
   the histology resets its landmarks.
6. Press **Apply**. DriftlessMap switches to the plane, shows the section and
   sets the tilt. For coronal and horizontal sections the sagittal pivot is
   moved to the midline.

The plane is found from the outline, the depth from the placed outline and
internal anatomy, and the tilt from a small search of about ±6°. Sections with
more than one piece of tissue, strong non-uniform distortion and strongly
uneven staining make suggestions less reliable; partial sections are handled
when the pixel size is known.

**Atlas > Propose Landmarks** then fits the displayed atlas slice to the
section and fills the Triangulation tool with paired landmarks. The same
section, atlas slice and settings give the same landmarks every time (since
2.5.6; it takes about 10 s for a 1600 × 1200 section):

1. Show the matching atlas slice and orient the histology to it, for example
   with **Suggest Atlas Section...**. Remove any transform overlay first.
2. Choose **Atlas > Propose Landmarks**. If landmarks already exist, you are
   asked before they are replaced.
3. DriftlessMap fits the outlines, then refines the fit on the image
   intensities where that improves the match. The refinement is fitted three
   times on slightly different samplings of the section and keeps only the
   movement the three fits agree on, so the same section gives nearly the
   same landmarks however it is scaled. It suggests up to 10 landmarks:
   up to 5 at the sharpest tips and notches of the outline, snapped onto the
   section outline, and the rest on strong internal edges that both images
   show, such as the corpus callosum. It moves the boundary anchors with the
   same fit. The landmarks are suggestions to confirm and edit. Sections
   larger than 2048 pixels per side are analysed on a reduced copy (finer
   than the atlas for whole-brain sections), so whole-slide images take
   seconds; the landmarks are placed in the section's full resolution.
4. The status bar reports how many pairs are on the outline and how many are
   on internal edges, and the outline overlap. The
   Triangulation tool opens so you can check the mesh. Drag any landmark that
   is off, add more where the anatomy needs them, and check mesh quality
   (Section 8.5) before transferring.

The fit follows the outline and the overall shape well, but internal
boundaries can still be several voxels off. Treat the proposal as a first
draft of the manual landmarks, not as a finished registration.

The tutorial [Automatic Section Matching and Landmark Proposal](Tutorial/Registration_Related/automatic_section_and_landmarks.md)
walks through both steps on a real section, with screenshots, and explains
how each stage works.

### 8.3 Place paired landmarks

1. Activate Triangulation.
2. Choose a point color visible in both windows.
3. Leave **Points Number** at 2 initially unless more automatic boundary
   anchors are needed. It must be at least 2.
4. Click an anatomical landmark in the atlas.
5. Click the corresponding landmark in histology.
6. Continue in the same order.

Interior landmarks are numbered. The atlas and histology must contain the same
number of points, and point `n` must identify the same anatomy in both.

Good landmarks are:

- Distributed around the section rather than clustered in one area.
- At recognizable outer extrema and internal structures.
- Away from tears, folds, missing tissue, glare, and uncertain borders.
- Sufficient to describe local shape without creating very narrow triangles.

Ten to twenty carefully distributed pairs is a useful starting range for many
whole-section registrations, but image complexity matters more than count.

Landmarks can be dragged. With Eraser active, clicking a numbered landmark
deletes the corresponding point in both windows and renumbers the remaining
pairs.

### 8.4 Match boundary rectangles

The automatically generated outer points (the frame: corners and side points)
define the warp domain. They are not anatomy: they pin the section's edges to
the atlas, and the tissue between your outermost landmarks and the image edge
is placed by triangles that reach out to them. Pinning image corner to image
corner would contradict the landmarks whenever the section covers only part of
the atlas slice, stretching that tissue (on a 1600 × 1200 prefrontal section,
37% of the tissue landed outside the atlas brain).

Since 2.4.3 the frame follows the landmarks. Once three pairs spread across the
section are placed (and whenever pairs are proposed, added, moved or deleted),
each axis is fitted as *atlas = scale × section + offset* to the pairs; the
section frame is the part of the section image that this fit places inside the
atlas image, and the atlas frame is where the fit puts it. On the same section
the tissue outside the atlas brain fell to 2.5%. Areas outside the frame (atlas
beyond the section image, or section beyond the atlas image) are not mapped.
Projects keep their saved frame until their landmarks are edited.
**Match Boundaries** (V2: **Fit frame to tissue**) applies the same fit; with
fewer than three usable pairs it matches the landmarks' bounding rectangles as
before.

For a volume atlas, boundary matching can derive the atlas extent from the
nonzero label area. A slice atlas requires interior landmarks in both images.

### 8.5 Evaluate mesh quality

The Triangulation controls report:

- **Good / green:** no detected fold or strong-shape warning.
- **Review / yellow:** a narrow or highly stretched triangle needs inspection.
- **Invalid / red:** duplicate, collapsed, folded, out-of-image, or otherwise
  unsafe geometry.

Enable triangle display and hover the quality label for details. Folded or
collapsed triangles block transfer. A yellow mesh can transfer, but it should
be reviewed against known anatomy.

To repair a mesh:

- Move a landmark away from its neighbor.
- Delete an uncertain pair.
- Add a pair in a large unsupported region.
- Reduce local stretching.
- Confirm that pair order has not been confused.
- Recheck the atlas slice and tilt.

### 8.6 Create and refine an overlay

To overlay histology onto the atlas:

1. Click **Transform to Atlas Slice Window**.
2. Inspect internal structures and the outer boundary.
3. In the Layer View Controller, change the `atlas-overlay` opacity or use
   `Plus`/`Overlay` composition.
4. Click the transform action again to remove the overlay if refinement is
   needed.
5. Move, add, or delete paired points and transform again.

To overlay atlas data onto histology, use **Transform to Histological Image
Window** instead. Only one transform direction is active at a time.

During landmark dragging, DriftlessMap rewarps the original overlay instead of
repeatedly warping an already transformed preview, preventing accumulated blur.
Atlas labels and masks use nearest-neighbor mapping where discrete values must
be preserved; histology display uses smooth interpolation.

### 8.7 Transfer annotations

Once the registration is accepted:

1. Create a probe, virus, cell, drawing, or contour annotation in the
   histology window.
2. Click **Accept and Transfer**.
3. Confirm that the corresponding `atlas-*` layer appears.
4. Read the status bar for points that fell outside the mesh.
5. Add the atlas-layer data as an object piece in the Object View Controller.

Object pieces are always made from atlas-layer data. Annotations that are
still only in the histology window are not converted by **Make Pieces**; the
status bar lists them so they can be transferred first.

**Kept marks (2.0 development preview).** Transferring keeps a copy of the
section marks in a *mapping record*: one per kind of mark on the section (cells,
drawing, contour, expression) and, in the 2.0 interface, one per named probe. The
section shows them as faint, read-only marks; the editable marks are cleared as
before, so the next annotation starts empty. Records are saved with the project.
Pieces made from transferred marks remember which record they came from:
transferring the same kind again replaces its record, and making pieces again
from it replaces the earlier pieces instead of adding duplicates. Marks added
or moved on the atlas after transferring are no longer tied to the record, and
pieces made from them have no recorded origin.

**Out of date.** A mapping of the loaded section is *out of date* when its
landmarks, frame points, triangle connectivity, atlas plane, page or tilt have changed since it was
mapped; returning them to the mapped values makes it current again. Pieces and
built objects are out of date when their mapping is, or when the same marks
were mapped again after they were made. Display changes (brightness, colours,
visibility, theme) never make anything out of date. Loading or opening another
section does not change a mapping, so a probe built from several sections is not
flagged when the next section is loaded. A section that changed after mapping
keeps its mappings out of date while another section is open, and after the
project is saved and opened again (since 2.5.3); open it, update the mapping and
build again. A stored section saved by 2.5.2 or earlier has no record of its
registration, so results made from it show as **not verified** (in Results,
the step list and exports; since 2.6.1) until you open that section once:
then they are current or out of date as usual. A section removed with its
results kept cannot change, and its results stay as mapped. Objects made before 2.0.0a8, imported
objects and pieces made from marks placed on the atlas show *origin not
recorded*. Out-of-date objects can still be exported; the exported file records
`mapping_status`, and the export message names each one with the reason and the
section it concerns, for example *Fiber 1: the landmarks, page or tilt of
1108-pfc-2 changed after it was mapped; update its mapping in Annotate, then
build it again*. In the 2.0 interface, Annotate
lists the section's mapped marks with their status, Results shows the selected
object's status (with the same reason), and each object's tooltip in the Objects list names it.
Results also lists every section the selected object was made from, with that
section's status and whether its registration was reviewed, and, for an
out-of-date object, repairs it step by step (since 2.6.0): **Open** the
affected section, **Review registration**, **Update mapping** (which also
makes the part again) and **Build again**. When several sections changed,
Update mapping takes them one at a time in section order, naming the next one
and how many are left; Build again is offered once every changed section is
mapped again, and the object stays selected throughout (since 2.6.2). A part
whose mapping no longer exists does not hide a section that changed.
Changing a fiber's or prism's specifications also makes its built result out of
date: **Build** it again to use the new settings. Its previous report remains
available, explicitly labelled as out of date. The implant CSV's `status` column
identifies stale results; its dimensions and coordinates describe the stored build.
Renaming a probe preserves its mapping identity and updates retained part names,
so **Update mapping**, **Edit parts** and **Build** continue under the new name.

**Update mapping and Edit marks (2.0 interface, Annotate step).** Select a mapping
in *Mapped marks on this section*:

- **Update mapping** maps the kept marks again with the current registration.
  Only that mapping changes; other unmapped marks on the section stay as they
  are. For a probe, the section's part is replaced at once; build the probe
  again to use it. For other kinds, make parts again to replace the earlier
  parts. When building, parts that a newer mapping of the same marks replaced
  are left out, also after Edit parts restores an earlier build.
- **Edit marks** puts the kept marks back on the section as editable marks
  (refused while the section has unmapped marks of the same kind). Mapping
  them again replaces the mapping. For a probe, the probe is selected so that
  Map this section files the edited track under it. If you delete all of
  them (or clear an implant's outline) and map, the mapping is removed, as
  with Remove mapping; the probe's or implant's button then reads *Remove
  this section's mapping*.
- **Remove mapping** (since 2.4.4) removes the mapping, its kept marks, the
  parts made from it and its atlas marks not yet made into parts. A built
  object that contains one of its parts (a probe, implant, cells or other
  object built from several sections) is taken apart into its remaining
  parts, because building it again would otherwise bring the removed part
  back; build it again from what is left. A probe left without sections stays
  listed. Undo mapping step brings everything back.

All three need the section the marks were mapped from to be loaded. Nothing
mapped is left behind when you delete marks this way, delete a probe or an
implant, or remove a section with its results.

**Undoing mapping steps.** Accept and Transfer (Map), Update mapping, Make
Pieces (Make parts) and the Merge/Build actions can be undone and redone as
whole steps: undo restores the section marks, atlas marks, mapping records,
pieces, built objects and review state together. Use the top **Undo** button or
**Ctrl/Cmd+Z**, and **Ctrl/Cmd+Shift+Z** to redo. The legacy mapping-step shortcuts
(Ctrl+Alt+Z and Ctrl+Alt+Shift+Z) remain available; the menu names the
step, for example "Undo Map cells", and **Edit > Mapping history…** (2.0
interface, since 2.6.0) lists every step Undo and Redo would take back.
Opening or removing a section, or adding an image, clears this history; the
message then says how many steps were cleared. The last 10 steps are kept, within 500 MB;
masks are stored compressed. A step too large for that budget says so and is not
undoable; a change that cannot be retained clears earlier undo and redo history.
Undo and redo share the 500 MB budget. If an inverse state cannot fit, the requested
step can still be restored, but further history is cleared. Steps that change
nothing are not recorded. Loading a section or
opening a project starts a new history, and the history is not saved. The
probe/cell point edits now share this history, including the first point. Older
raster/drawing tools keep their separate shorter history; a transaction step
clears that older history because its snapshots describe the state replaced.
In the 2.0 interface the probe and implant controls say this in their tooltips
(hover over **Mark track**, **Map this section**, **Build** or **Delete…**),
and a line under the probe buttons repeats it. On macOS the shortcuts use Cmd
and Option in place of Ctrl and Alt.

Points outside the registration mesh cannot be assigned a valid atlas
coordinate. DriftlessMap preserves or rejects them according to the data type and
reports the count; do not silently treat them as registered.

### 8.8 Save registration landmarks

Use:

- **Atlas > Save Triangulation Points** to write `.dmaptri`.
- **Atlas > Load Triangulation Points** to restore them.

Current files include paired landmarks and shared triangle connectivity.
Legacy `.pkl` landmark files can be loaded with the restricted legacy reader.
A landmark file is meaningful only for the corresponding atlas slice,
orientation, and image geometry.

## 9. Working with layers

### 9.1 Common layer names

| Histology layer | Atlas layer | Meaning |
| --- | --- | --- |
| `img-process` | `atlas-slice` | Editable base image or processed slice. |
| `img-overlay` | `atlas-overlay` | Transformed image overlay. |
| `img-mask` | `atlas-mask` | Magic-wand selection. |
| `img-probe` | `atlas-probe` | Probe track points. |
| `img-virus` | `atlas-virus` | Expression/tracer pixels or transferred points. |
| `img-cells` | `atlas-cells` | Cell centers and metadata. |
| `img-drawing` | `atlas-drawing` | Open line or closed area. |
| `img-contour` | `atlas-contour` | Tissue boundary. |

Not every layer has a useful counterpart in every workflow.

### 9.2 Selecting and editing

Click a layer to make it current. Some operations require exactly one selected
layer; DriftlessMap reports an error when none or multiple are selected.

Use the eye to toggle display and the trash icon to delete. Deleting a
scientific layer clears the associated working data. Deleting an overlay also
resets the corresponding transfer state.

### 9.3 Translation and rotation

The Edit menu can translate or rotate compatible selected layers:

1. Choose **Edit > Translation > Distance Setting** to set the movement step.
2. Use Up, Down, Left, or Right.
3. Choose **Edit > Rotation > Angle Setting** to set the rotation step.
4. Use Clockwise or Counter Clockwise.

Transformations are applied only to valid layer types and are recorded in the
recent undo history. DriftlessMap retains a bounded history of the six most recent
recorded actions, so project saves are the durable recovery mechanism.

Shortcuts:

- `Ctrl+Z`: Undo.
- `Ctrl+Shift+Z`: Redo.

**Edit > Clear** clears working layers while preserving the loaded base image
or atlas slice where appropriate. Save the project before using it.

### 9.4 Opacity and composition

Opacity affects display only. Pixel composition modes are:

- `Plus`: additive display, useful for bright boundaries or fluorescence.
- `Multiply`: emphasizes shared dark structure.
- `Overlay`: contrast-preserving overlay and the default for new layers.
- `SourceOver`: conventional alpha compositing.

Choose a mode that makes anatomical mismatch visible; do not use blending to
hide a poor registration.

## 10. Working with object pieces and merged objects

### 10.1 Creating a piece

After registered data appear in an atlas layer:

1. Open the Object View Controller (`Ctrl+5`).
2. Click **Add Object Piece**.
3. DriftlessMap converts all eligible current atlas annotations into one or more
   three-dimensional pieces and clears their temporary atlas-layer data.

The four-window layout cannot create or merge pieces. Switch to a single atlas
slice or atlas-plus-histology layout first.

### 10.2 Naming and grouping

DriftlessMap groups pieces during merge using the text before the first hyphen. The
default name `probe - piece`, for example, belongs to the group `probe`.

To keep two experiments separate, rename their pieces before merging:

```text
left probe - section 01
left probe - section 02
right probe - section 01
right probe - section 02
```

This produces `left probe` and `right probe` merged objects. Use consistent,
descriptive prefixes and keep at least one hyphen in the piece name.

### 10.3 Merging and unmerging

Use the type-specific bottom button to merge all available pieces of that type.
Merging removes the source pieces and adds calculated merged objects. Probe
merging additionally fits the trajectory, finds the brain-surface entry,
models contacts, samples region labels, and embeds coordinate metadata.

Select a merged object and click **Unmerge** to recover its named pieces.
Re-merge after changing piece membership, probe settings, or atlas metadata.

### 10.4 Object controls

For a selected merged object:

- Eye: toggle 3D visibility.
- Color swatch: choose display color.
- Link: include the object in comparison.
- Information: open region and measurement details.
- 2D locate: currently supported for a selected merged probe.
- Opacity, size/width, composition: adjust 3D rendering.
- Trash: delete the object.

Probe comparison requires at least two linked merged probes. Other object-type
comparisons are not currently implemented.

## 11. Pre-surgical probe planning

### 11.0 Plan a probe by its position and angles (2.0 interface, since 2.8.0)

In the 2.0 interface a planned probe is a position and two angles, shown and
changed in the probe's **Plan** section (Annotate, Implants card, select the
probe). Everything a surgeon needs is shown as you change it; there is no
Add or Build step.

1. Load a volume atlas. **Plan on this atlas > A probe…** (Project step, Atlas
   card, or "plan a probe" in Ctrl/Cmd+K) adds a probe and gives it a plan
   to start from: vertical, 1 mm right of Bregma, 3 mm below the brain
   surface. For an existing probe, **Plan this probe** does the same.
2. Put it where you want it, in any of these ways:
   - Type the **tip** (AP, ML, DV in mm from Bregma; ML + is the animal's
     right, DV + is dorsal), the **AP tilt** and **ML tilt** (degrees from
     vertical in the sagittal and coronal planes; + puts the tip anterior of,
     or to the animal's right of, the entry) and the **roll** (0: the contacts
     face anterior; 90: they face the animal's right). **Depth** slides the
     tip along the probe from the same entry.
   - **Set from clicks**: click the entry and then the tip on any atlas view.
     The plan runs through both points, so it can cross slices; the entry is
     where that line meets the brain.
   - **Snap tip to region…**: the tip moves to a region's centre on the tip's
     side of the brain (a region and its sub-regions, for example PL and its
     layers), keeping the angles. Type part of the acronym or name to find
     it (the list starts at the region selected in the Regions tree). The
     region is then checked in the Regions tree, so it is shown on the atlas
     views and in 3D; so are the regions added to Record and Keep out of in
     Propose… (since 2.8.5). Uncheck them in the tree to hide them.
3. Read the plan as it changes: **Entry** (where the probe first touches the
   brain, from Bregma), **Depth** along the probe from that entry (what you
   advance after zeroing at the brain surface), **Tip** and its region, the
   **tilt** in words, which way the contacts face, the regions **along the
   shank** with their lengths, and warnings (the tip is outside the brain or at
   its surface, the probe is deeper than its shank, it crosses the midline).
4. The plan is drawn on every atlas view (dashed, solid within 100 µm of the
   shown slice, entry open and tip filled) and built in 3D as the object
   *"<probe> plan"*, a probe like any other: **Region table…** shows its
   regions, contacts and coordinates, and it is exported with the other
   probes. **Show on atlas** moves the pages through the tip.
5. **Copy coordinates** copies one line naming the atlas, the frame, the
   entry, depth, tip, angles, roll, probe, regions and recording window, for
   surgery notes.

Since 2.8.1:

- **Edit by: Entry and depth** shows the entry on the brain surface instead of
  the tip. Type its AP and ML (its DV follows from the surface) and the depth;
  the tilts then turn the probe about the entry, as a stereotaxic arm does.
  **Edit by: Tip** turns them about the tip.
- **Record** chooses the recording window: a bank of 384 channels counted from
  the tip (Neuropixels: Bank 0 at the tip, Bank 1, Bank 2) or Every site. The
  readout gives the window's depth range, how many of its sites are in the
  brain, and the length and sites in each region.
- **Shank and probe plane** draws the plan to scale: left, the atlas in the
  plane of the shank's face, with each shank, the entry (open circle), the
  tip and the window (yellow); right, the shank from the entry down, its
  regions, contacts (ticks) and window (bracket). Hover over either side for
  the region and the depth.
- **Steer with keys** moves the plan with the keyboard while it is on: W/S AP,
  A/D ML, Q/E DV, Z/X deeper or shallower along the probe, I/K AP tilt, J/L
  ML tilt, U/O roll. The step (10, 50, 100 or 500 µm; 1° or 5°) is shown and
  changed with − and +; Shift takes the largest step; Esc stops. Keys typed
  into a field are left to the field.
- **Tip to surface** puts the tip on the brain surface along the probe, or
  straight down at the same AP and ML; then set the depth to go in. Until it
  has a depth the plan is not built.

Since 2.8.2 (surgery):

- **Craniotomies.** Surgery > New craniotomy at this entry makes a 1 mm
  opening centred on the probe's entry and puts the probe through it; the
  **Craniotomy** list ties any probe to any craniotomy (or none). The readout
  gives the entry's distance from the centre and warns when it lies outside
  the opening. Surgery > Fit the craniotomy to its probes centres and sizes it
  to hold every entry (every shank) with 0.25 mm to spare (at least 0.5 mm
  across); Edit and Remove are in the same menu (removing it keeps the probes
  where they are). Craniotomies are drawn as dashed circles on the horizontal
  view.
- **Clearance.** Each planned probe is checked against every other, from 3 mm
  above its entry down to its tip, shank by shank. Closer than 0.3 mm is a
  warning naming the other probe and where they come closest (in the brain or
  above it); otherwise the readout names the closest probe and its distance.
- **Angles** chooses how the tilts are entered: AP/ML tilts, or arm angles,
  azimuth (the direction the tip leans, from anterior, 0°, towards the
  animal's right, 90°) and elevation (from vertical). Both describe the same
  probe; the choice is remembered.
- **Bregma–Lambda distance…** (the Surgery menu, under **Surgery and more**)
  scales the coordinates to the animal: enter its measured Bregma–Lambda
  distance and the atlas's. Atlases that record Lambda (the rat atlases) fill
  in the atlas's distance; for others (the Allen atlas) enter it from the
  atlas's documentation. The readout then adds the entry and depth for this
  animal (the atlas coordinates times the ratio); the plan itself stays in
  atlas coordinates. If the animal's distance is set but the atlas's is not
  known, no coordinates for the animal are given and the readout and exports
  say so (since 2.8.4; before, they were silently left unscaled).
- Since 2.8.4 the Angles and Craniotomy settings, Tip to surface, the Surgery
  menu, Region table… and Show in 3D are under **Surgery and more**, folded
  away, and the readout follows the fields.
- The copied line and `probe_plans.csv` add the arm angles, the craniotomy,
  the closest probe and, when scaled, the coordinates for this animal.

Since 2.8.3 (proposals):

- **Propose…** (or **Propose a plan…** for a probe without a plan) opens a
  search for tracks that record chosen regions. Under **Record** add the
  target regions (Add… picks one; Checked regions takes those checked in the
  Regions tree, each with its sub-regions); under **Keep out of** the regions
  the probe must not pass through. Choose the side of the brain, the midline
  margin (default 0.2 mm; the sinus is not in the atlas), the largest AP and
  ML tilts the rig allows (0 for vertical), and whether the entry must lie in
  the probe's craniotomy.
- **Find plans** searches straight tracks through the targets within those
  tilts, sliding the probe's recording window (its bank) to the best depth on
  each, and lists the best: entry, tilts, depth, the length of each target in
  the window and the checks. A progress window shows the search; **Stop**
  keeps the best found so far.
- **Every shank counts** (since 2.8.4). For a four-shank probe each shank,
  at the plan's roll, must enter through the craniotomy, keep out of the
  regions to keep out of, stay on the chosen side and outside the midline
  margin, and end in the brain; the length of each target is summed over the
  shanks' recording windows (selecting a row lists it per shank).
- **Ranking.** First the tracks recording the most targets; then the most of
  the window in the targets, less 10 µm for every degree from vertical, so of
  two nearly equal tracks the straighter comes first; then the shallowest tip.
  The list also keeps the best track of each band of tilts (under 5°, 5-15°,
  15-25°, 25° and over), so a straighter track may be listed below an angled
  one that records more.
- **Look before you use it.** Selecting a row draws that proposal on the atlas
  in white (the pages move to its tip) and shows it in the shank view in the
  dialog, with its checks: every candidate listed has passed them on every
  shank; notes (for example, the track crossing a gap in the atlas's labels)
  are listed too. **Use this plan** (or a double click) makes it the probe's
  plan, which you can then adjust; Edit > Undo mapping step takes it back.
- **Results belong to their search.** Changing any constraint (a region, the
  side, the margin, a tilt limit, the craniotomy) clears the list; search
  again before using a plan.
- **Contradictions are refused.** A region both to record and to keep out of,
  or a target inside a region to keep out of, stops the search with the
  regions named. Keeping out of a part of a target is allowed (record HPF,
  keep out of DG).
- **Tips are in tissue.** No proposal ends where the atlas has no label; a
  track may cross an unlabelled gap above its tip, and the note says how long.
- When no track records every target the dialog says what this search found,
  since it samples tracks and can miss some: how many targets the best track
  found reaches; that no line through them was found within the tilt limits
  (and the tilt at which one was found) or at any tilt up to 80° (consider one
  probe per target); or that the lines it found through them cross a region to
  keep out of, come too close to the midline, enter outside the craniotomy,
  need more than the shank, or spread the targets over more than the
  recording window.
- A plan keeps its targets and regions to keep out of; the readout then gives
  **Targets in the window**, the length of each target the windows record
  (summed over the shanks; marked missed below 0.1 mm), and warns when any
  shank passes through a region to keep out of, for proposed, edited and
  hand-made plans alike. The side, the midline margin and the tilt limits are
  search settings, not kept with the plan: after adjusting a proposal, search
  again to check them.
- The search uses the atlas only; check every plan against your own
  knowledge of the animal.

Each change shows at once and counts as unsaved work; it is stored and built
once you stop changing it (half a second, or Enter), or at once when you save,
export, undo, start another action or open another section, so what you see
is what is saved (since 2.8.4). Starting a new project or opening another one
drops a change not yet stored (after asking to save it). Edit > Undo mapping
step takes changes back one at a time. Steer with keys ends when you leave the
Plan section (another step, another probe, the task column hidden). The
probe type (Neuropixels 1.0, 2.0 with one or four shanks, or the current
probe settings, for a designed linear silicon probe) is chosen in the Plan
section. Renaming a probe renames its plan; deleting it deletes the plan;
**Remove plan** forgets only the plan. Plans are saved with the project, and
**Export all results** writes `probe_plans.csv` (one row per plan). A probe
can have a plan and a track marked on sections; the two are built as separate
objects (*"<probe> plan"* and *"<probe>"*), so the plan and the result can be
compared.

Positions are relative to the atlas's Bregma, which for the Allen CCFv3 is an
estimate; real brains differ from the atlas.

#### Probe hardware (since 2.8.6)

A planned Neuropixels 1.0 or 2.0 probe is drawn, as in Pinpoint, with what
sits above its shank, in gray: the whole shank, the probe base, the flex
cable, the connector board (1.0) or headstage (2.0) at the flex's end, and
the dovetail adapter on the back of the base. They follow the plan's tilts
and roll (the base lies behind the contacts). Distances between plans include
them, so probes whose bases or adapters collide above the brain are reported
("touches"); for these flat parts the distance can be up to 0.25 mm more
than the true gap. **Hardware** (Surgery and more) chooses what is drawn:
**Probe and backend** (all of it, the default), **Probe only** (the shanks
and base, without the flex, connector board or headstage and adapter) or
**None**; the choice is remembered. Distances always include all of it.
A probe of another design (Current probe settings) has none.

| Part | NP1.0 (mm) | NP2.0 (mm) | Source |
| --- | --- | --- | --- |
| Shank | 10 × 0.07 × 0.024 | 10 × 0.07 × 0.024 each | imec datasheets |
| Probe base | 10.7 × 6.2 × 1.2 | 7.8 × 3.5 × 1.28 | imec datasheets |
| Flex cable | 30 × 4.3 × 0.08 | 42 × 3.5 × 0.08 | width imec; NP1.0 length Pinpoint |
| Connector board / headstage | 11.4 × 10.9 × 1.0 | 14 × 10 × 3.7 | Pinpoint / imec |
| Dovetail adapter | 55 × 8 × 8 | 55 × 8 × 8 | Pinpoint |

Lengths run up the probe from the top of the shank; the flex is drawn
straight. How a rig mounts the flex, headstage and adapter varies; treat
them as a guide, and the shank and base as accurate.

#### Planning an optical fiber or a microprism (since 2.8.5)

Fibers and microprisms are planned the same way, from the same Plan section:
select the fiber or prism in the Implants card (or use **Plan a fiber…** /
**Plan a prism…**, which add one). The fields, clicks, Snap tip to region,
Steer with keys, Tip to surface, craniotomies, the Bregma–Lambda scale, undo
and saving work as for a probe; a probe's design, recording window and
proposals do not apply.

- **The device's own size counts.** A fiber is checked along its axis and its
  rim (its diameter); a prism over its whole footprint. A region to keep out
  of that the rim or footprint touches, a craniotomy the device does not fit
  through, a tip or bottom outside the brain, and the distance to other plans
  (measured to the device's surface) are reported as for a probe.
- **A prism** is set by the bottom left corner of its imaging face as you
  face it (since 2.8.7): the face's bottom edge, its deepest edge, runs from
  that corner to your right. Facing a posterior face (from behind the
  prism), the corner is the face's end on the animal's left. The Imaging
  face view draws the face from the tip line to the right. **Face** turns the
  imaging face about the prism's axis (0°: it looks anterior; 90°: the
  animal's right); a new plan looks the way the prism's Imaging face setting
  says (posterior by default since 2.8.7), with the face's middle where a
  probe plan would start, and Snap tip to region puts the face's middle on
  the region's centre. Plans saved by 2.8.5-2.8.6, which gave the edge's
  middle, open with the prism where it was and the tip moved to the corner. Its size is width (along the face) ×
  depth (away from the face) × length (the face's long edge), 1.5 × 1.5 × 3 mm
  by default, with the bottom bevelled at 45° (the mirror), deepest at the
  face; set them with **Settings…** in the Implants card (Bottom angle 90° is
  a flat bottom). The **imaging window** is the bottom of the face, as wide
  as the prism and as high as the bevel reflects (the depth, at 45°): 1.5 ×
  1.5 mm by default, drawn solid in the Imaging face view with the rest of
  the face dashed above it. The readout lists what the window looks into
  (the tissue up to 0.2 mm in front of it, as shares of the view), warns when
  the window reaches above the brain surface (the face's bottom must be at
  least the window's height deep), and when the prism is too short for its
  depth (its top would be below the brain surface).
- **A fiber** is set by the middle of its tip; its diameter comes from its
  settings. The readout gives its entry, depth, tip region and the regions
  along it (the light cone is not estimated). It is drawn with its
  **ferrule**: by default 3 mm of fiber stick out below a ferrule 1.25 mm
  across and 6.4 mm long (Settings: Fiber below ferrule, Ferrule diameter,
  Ferrule length); the ferrule is drawn gray. The readout gives the ferrule's height above the brain
  and warns when it would go into the brain; distances to other plans
  include the ferrules, so ferrules that touch above the skull are reported.
  A new fiber plan keeps its ferrule 0.5 mm above the brain.

Fibers and prisms, planned or built, are drawn filled (see-through) in the
3D view with their edges. The plan is drawn on the atlas views as the device's cross-section (dashed)
wherever a page cuts it, and built as the object *"<name> plan"* (a planned
fiber or prism; its information window is its report), apart from the fiber
or prism built from mapped sections. Renaming the implant renames its plan,
changing its settings changes the plan at once, and deleting it deletes the
plan. The plans are saved with the project (apart from probe plans, so
earlier versions leave them out) and listed in `probe_plans.csv` with the
columns `device`, `device_settings` and `imaging_regions`.

#### Space out plans that come too close (since 2.8.8)

When plans come too close, for example two fibers whose ferrules would
collide above the skull, **Space out…** (in the Plan section, or Space out
plans in the command palette) tilts them apart about their tips, which stay
on their targets:

- Plans stay vertical where they can. ML tilts are used first; AP tilts
  only when ML tilts up to their limit cannot help.
- The largest tilt is kept as small as possible, so two fibers are splayed
  about evenly rather than one tilted a lot.
- Every plan keeps **Keep apart by** (0.3 mm by default) from every other,
  measured between surfaces: fibers and their ferrules, prisms, probe shanks
  and Neuropixels hardware. Parts that reach the tips keep only what the tips
  allow when they are closer than that.
- **Largest ML tilt** and **Largest AP tilt** (30° each by default) bound
  the tilts. Afterwards each tilt is turned back towards where it started as
  far as the plans stay apart.

Tick the plans that may move; the plans of the kind you are editing are
ticked and those too close are marked. Unticked plans stay where they are
and are kept clear of. The result, or the pairs still too close, are given
in the dialog, and Undo mapping step reverses the whole change. Tilting moves
the entries, so check the craniotomy and the regions along each plan
afterwards.

The sections below describe planning in the classic interface.

### 11.1 Standard single-shank plan

1. Load a processed volume atlas. Do not load histology.
2. Choose the target plane, slice, and tilt.
3. Activate Probe Marker.
4. Choose `Neuropixel 1.0`, `Neuropixel 2.0`, `Linear-silicon`, or `Tetrode`.
5. Choose the site-face direction:
   - `Out`: contacts face the viewer.
   - `In`: contacts face away from the viewer.
   - `Left` or `Right`: contacts face the corresponding screen direction.
6. Click the intended surface/insertion point.
7. Click the intended tip/target point.
8. Add the probe piece in the Object View Controller.
9. Merge probe pieces.
10. Open the Probe Information Window and inspect trajectory, coordinates,
    regions, contacts, and mapping quality.

A pre-surgical planned probe must be one two-point piece. If a group contains
multiple pieces, DriftlessMap refuses to merge it as a plan.

### 11.2 Neuropixels 2.0 four-shank plan

Choose `Neuropixel 2.0` and enable the Multi-shanks switch. The built-in model
uses four shank offsets across the probe's width. One two-point center
trajectory generates the planned shank pieces. Add and merge them as above.
The site face turns the probe: with `Out` or `In` the shanks lie across the
view (the preview shows all four); with `Left` or `Right` they lie one behind
the other, perpendicular to the view, and the preview shows only the clicked
track (since 2.5.7; earlier the pieces were made across the view for every
face). This layout belongs to Neuropixel 2.0 and is not used for another type.
Adding new points to a planned probe replaces its earlier plan (since 2.5.7).

### 11.3 Custom linear silicon probe

1. Choose `Linear-silicon`. Points cannot be added until the probe is
   described in the designer (since 2.5.7).
2. Open the Linear Silicon Designer.
3. Enter:
   - Overall probe length.
   - Probe thickness.
   - Tip length.
   - Contact height and width.
   - Number of contact columns.
   - Contacts per column.
   - Contact spacing.
   - X and Y bias for each column.
4. Confirm the design.
5. Save it with **Objects > Save Probe Setting** if it will be reused.

Tip length must lie within the probe length. Contact height and width must be
nonzero before a valid plan can be made.

Load a saved design with **Objects > Load Probe Setting** and verify every
field before merging.

### 11.4 Multi-probe planning

Use **Objects > Multi-Probe Planning** to define several probes or shanks by:

- X offset in micrometres.
- Y offset in micrometres.
- Face direction for each probe.

The positive out-of-plane convention depends on the planned orientation. The
dialog’s preview and face fields are the authoritative setup; inspect the
result in 3D before accepting surgical coordinates.

### 11.5 Interpreting a planned probe

The Probe Information Window distinguishes:

- AP and ML tilt from the dorsoventral axis.
- Insertion-to-tip track length.
- Vertical DV change.
- Insertion and tip relative to configured Bregma.
- Source-atlas voxels.
- Modeled physical contacts per region.
- Path length along the shank per region.

For recognized Allen CCFv3, AP and ML Bregma values are estimated. Surface
depth, not affine transformed DV, is the targeting-relevant depth measure.

## 12. Post-surgical probe reconstruction

### 12.1 Single-section trajectory

1. Load the volume atlas and histological section.
2. Register the image to the correct atlas slice.
3. Activate Probe Marker and select the physical probe type.
4. Choose the after-surgery site face (`Up`, `Down`, `Left`, or `Right`) based
   on how the probe was held.
5. Click at least two points along the visible track. More points can describe a
   noisy trace, but they should represent one straight probe.
6. Click **Accept and Transfer**.
7. Confirm `atlas-probe` and add an object piece.
8. Merge the probe.
9. Inspect the fit-quality section before export.

For a generic electrode or injection trajectory without modeled contacts,
`Tetrode` can be used as a simple linear trajectory type.

### 12.2 Multi-section trajectory

For a probe visible in several sections:

1. Register the first section.
2. Mark and transfer its visible probe segment.
3. Add a probe piece.
4. Rename it using a stable group prefix, such as
   `probe A - section 01`.
5. Load and register the next section.
6. Repeat with `probe A - section 02`, and so on.
7. Merge after all sections are represented.

All pieces with the same prefix are fit together in 3D.

### 12.3 Reconstructing a multi-shank probe after surgery

Do not treat the built-in multi-shank pre-plan as a substitute for observed
tracks. Trace each visible shank independently in each relevant section:

```text
shank 0 - section 01
shank 0 - section 02
shank 1 - section 01
shank 1 - section 02
```

Merging creates one reconstructed probe per unique prefix.

### 12.4 Robust fit and mapping diagnostics

DriftlessMap uses an outlier-resistant orthogonal 3D line fit. It reports:

- Total and retained point count.
- RMS deviation of retained points.
- Maximum deviation across all points.
- Straight-line explained fraction.
- Method used to find the insertion at the 3D atlas brain-mask surface.

Quality is classified relative to atlas voxel size:

- Good: retained RMS at most 1.5 voxels.
- Review: retained RMS above 1.5 and at most 3 voxels.
- Poor: retained RMS above 3 voxels.

The robust fit can reject an isolated misplaced point, but it cannot fix a
wrong atlas section, reversed image, confused shank identity, or systematic
curvature. Review the reconstructed track in all views.

### 12.5 Contact and region interpretation

Contacts are physical modeled recording sites, not acquisition-channel IDs.
The embedded contact table is column-major; within each column, index zero is
nearest the geometric tip in the DriftlessMap model.

`Merge sites` changes the schematic display of contacts at the same depth. It
does not remove contacts from the self-contained reconstruction table.

Region summaries distinguish:

- **Contacts:** modeled physical sites assigned to the structure.
- **Path:** length along the shank within the structure, averaged over the
  site columns that pass through it. The shank ends at the tip base, so the
  tip itself is not included; the labelled track in `_track.csv` covers the
  full insertion-to-tip length, including the tip.

### 12.6 Probe CSV export

Open a merged probe’s information window and click
**Export probe localization files**.
Choosing one base name creates:

- `*_contacts.csv`: one row per physical contact, deepest first.
- `*_track.csv`: labeled centerline samples ordered from insertion to tip.
- `*_trajectory.csv`: one row containing insertion, tip, angles, length, fit
  quality, atlas identity, and coordinate-system metadata.
- `*_regions.csv`: one row per traversed region with contact count and path
  length.

Important contact columns:

- `axial_distance_up_from_tip_um`: smallest at the deepest contact and
  increases toward the surface.
- `axial_depth_from_insertion_um`: increases from insertion toward the tip.
- `site_index`, `column_index`, `index_in_column`: stable model indexes.

The track table is the appropriate input for downstream per-unit localization.
It records distance from insertion and tip, atlas coordinates, and the atlas
structure assigned at each centerline sample. Samples are spaced no farther
apart than one atlas voxel.

Probe objects created by older versions may lack the `reconstruction` block.
Load their original project with the same atlas, unmerge/re-merge the probe,
and save a new `.dmapobj` before exporting CSV.

### 12.7 Optical fibers and microprisms (2.0 interface)

The **Implants** card at the top of the 2.0 interface's Annotate step locates
optical fibers and microprisms. You outline what the implant left in each
section that shows it; DriftlessMap maps the outlines to the atlas and fits
the device's known shape to them. Probes are added and listed in the same
card; selecting one shows the probe controls in place of the outline
controls, and probes keep their own workflow (Section 12): points along the
track instead of an outline.

**1. Add the implant.** Click **Add implant…**, choose the type and enter its
specifications:

- *Optical fiber*: core diameter (default 200 µm; 100, 105 and 400 µm are
  offered) and NA (default 0.39). NA is stored for a later light-cone
  estimate; the reported tip does not depend on it.
- *Microprism*: width along the imaging face, depth away from it (default
  1500 × 1500 µm), and which side is the imaging face (medial, lateral,
  anterior or posterior; posterior by default since 2.8.7). For a medial or lateral face the depth is the
  prism's ML size.

**Settings…** changes these later (build again to use them); names cannot
contain "-".

**2. Outline the implant on the section.** With the implant selected:

- **Draw outline**: click around the track or footprint; click the first
  point again to close it. Drag corners to correct it, or click an edge to
  add a corner. An outline left unfinished stays with its section: opening
  another section pauses it, and it continues when you open its section
  again (also after saving and reopening the project).
- **Propose**: click inside a bright track; DriftlessMap outlines the
  connected region of similar brightness, kept inside the brain even where
  the track opens at the surface. Always check and correct it. Tears and
  bubbles look like tracks, so DriftlessMap never decides on its own what
  the track is; where the track is as bright as the tissue around it,
  Propose declines and you draw it instead.
- **Mark tip** (fiber) or **Mark bottom edge** (prism): optional; click the
  deepest point. When given, it is reported instead of the deepest outline
  point, together with the distance between the two.

**3. Map this section.** The outline is resampled (at most 2 pixels between
points, because the registration bends straight edges), mapped with the
current registration and placed in 3D, coronal, sagittal or tilted. Mapping
needs the volume atlas; the warp preview is switched on if needed, and every
point of the outline must lie inside the landmark mesh. Each mapping makes
the section's part straight away and is kept as a mapping record: the outline
stays on the section as a dashed line, goes out of date when the registration
changes, and can be updated, edited and undone like other mapped marks
(Section 4.5). Repeat on every section that shows the implant.

**4. Build.** **Build** fits the device to all mapped sections:

- *Fiber*: the axis is fitted through the outlines; the **tip** is the
  deepest outline point along it (or your marked tip). The report gives the
  tip's ML, AP and DV and region, the entry point at the brain surface, the
  depth below the surface along the axis, and the tilt.
- *Microprism*: the insertion axis is the outline side closest to vertical.
  The report gives the **bottom** (DV of the bottom-edge centre and corners),
  the **ML of the medial edge, lateral edge, centre and imaging face**, the
  AP extent, the regions just outside the imaging face, the depth below the
  surface and the tilt.

Coordinates are relative to the atlas Bregma voxel, with ML positive to the
animal's right, AP positive anterior and DV positive ventral. For the Allen
CCF, an estimated stereotaxic coordinate is added, as for probes.

The report warns when:

- only one section was mapped (the tilt out of that plane is unknown);
- a fiber outline is more than 1.5 × the diameter wide (tissue damage, or a
  tear included in the outline);
- every fiber outline is narrower than half the diameter (no section passed
  near the fiber's centre);
- a prism outline differs from its specified size by more than 20 %;
- sections cannot show an extent directly: coronal sections give AP only from
  the first and last sections that contain the implant, and sagittal sections
  give ML that way, so these are only as precise as the section spacing.

**Results.** **Report…** opens the full report; **Show in 3D** shows the fitted
cylinder or block with the mapped outlines. On the atlas views, a built fiber
or prism is outlined and lightly filled in its colour wherever the page shown
cuts it, in every plane and at any tilt, and follows the pages as they change;
hide it with its eye in the Objects list. **Show on atlas** moves the atlas
pages to the fiber's tip or the prism's bottom centre. **Export table…** writes one CSV
row per built implant (type, specifications, tip or bottom coordinates and
region, stereotaxic estimate, depth, prism edges and face, tilt and
warnings); each built probe adds a summary row (tip, region, depth below the
surface from its entry point, tilt), while its per-site results stay in the
probe's own CSVs. Results > Export also saves fibers and prisms as `.dmapobj`
files; importing one into another project adds it to that project's
implants. Projects save the implants, their unmapped outlines, mapping
records and built objects; projects from 2.0.0a12 and earlier open with no
implants.

### 12.8 Export all results (2.0 interface)

**Results > Export all results…** asks for a location and creates one new
folder there, named after the project and the date and time, containing:

| Item | Contents |
| --- | --- |
| `<project>.dmap` | A copy of the project. The project you are working on keeps its own file |
| `objects/` | Every built object as `.dmapobj` (fibers, prisms, probes, cells, expression, contours, drawings) |
| `probes/` | Each built probe's localisation CSVs (contacts, labeled track, trajectory, regions) |
| `implants.csv` | The implant table: one row per built fiber, prism and probe |
| `sections/` | Every section's working image as a lossless TIFF (channels first, with channel names and pixel size), its landmark pairs as CSV, and `sections.json` with each section's atlas plane, page and tilt, pixel size, channels and original source |
| `layers/` | Every layer as `.dmaplayer` (image layers add a `.jpg` preview) |

Items that do not exist are skipped. Unbuilt parts are only in the project
copy; older probes without reconstruction data must be built again first.
Out-of-date objects are exported with that status recorded, as by the
individual exports, which remain available under **Individual files**.

### 12.9 Many sessions: cohorts and the combined report (2.10.0)

A **cohort** gathers the built probes of many projects, usually one project
per recording session, to check them side by side on one atlas and write one
combined report. The projects are only read: a cohort never changes them, and
opening one does not affect the project in the main window.

**Starting.** On the start screen, under **Compare sessions**, or from
**File**: **New cohort from a session list…** (a text file), **New cohort from
projects…** (choose `.dmap` files) or **Open cohort…** (a saved `.dmapcohort`).
Each opens a separate Cohort window.

**The session list** has one session per line: a project file or a session
folder. Blank lines and lines starting with `#` are ignored; quotes, a UTF-8
BOM and paths relative to the list's own folder work, and a line listed twice
is read once. To name the probe of a project that holds several, add ` :: `
and the probe's name:

```text
# Esther 2026
/Volumes/esther/Data/IM-1055/ePhys Sessions/2025-09-12
/Volumes/esther/Data/IM-1112/ePhys Sessions/2026-03-06 :: probe1112DILl3
```

Every project file anywhere below a session folder is found (nearest first;
bulk export copies are fallback choices only when there is no working
project with probes). Keep `driftlessmap-export.json` with renamed export folders. When the projects hold several built probes, the probe whose CSVs were
exported into the session folder (`<probe>_trajectory.csv`, outside Export all
results folders) is chosen; otherwise the session asks you to choose one.
Sessions are read eight at a time, and each depth of a session's folders is
listed at once, which matters on a network share.

If a trajectory or its track cannot be read, separate or repair the CSV
sets before retrying. Duplicate shanks, gaps in shank numbering and shanks
split between folders block that probe. A missing optional contacts file
means contact coverage is unknown. Keep one export run per folder.

**Searching again is quick.** What each search found in a folder (its
sub-folders and its project and probe-export files) is kept, with the
folder's modification time, in `cohort_folders.json` in DriftlessMap's
settings folder. A folder changes its time whenever something is added,
removed or renamed directly inside it, so on the next search a folder whose
time has not changed is not listed again; on the lab share a second search of
57 sessions took 22 s instead of 156 s. Projects themselves are always read again.
The command line's `--no-cache` lists every folder again.

**Sessions with exported CSVs but no project.** When a session folder has no
usable project but holds a probe's exported CSVs (`<name>_trajectory.csv`
with its `_track.csv`, and `_contacts.csv` if present, as **Export probe**
writes them, outside Export all results folders), the probe is read from
those, marked *from exported CSVs (no project)*. The coordinates are the
exported reconstruction's own; for the 46 sessions of the lab cohort that
have both, they equal the project's. What the CSVs cannot say is reported,
never filled in: whether the probe is out of date or its registration was
reviewed is unknown, and its atlas is checked only by voxel size and Bregma
(*atlas not verified*); its region tree (for merging layers and colours) comes
from the cohort's projects. When the folder holds several exported probes,
choose one in the table or name it with ` :: `.

**Lists written on another computer.** A path written on Windows
(`Y:\Data\IM-1055\...`, `\\server\share\Data\...`) is found on a Mac or
Linux computer below each mounted volume (`/Volumes/<name>/Data/IM-1055/...`),
and a Mac path on Windows below each drive letter: the part below the drive or
volume must be the same. The first match is used; a session with no match is
reported missing under the path as written. The command line's `--root
FOLDER` (repeatable) names where to look instead.

**Checking the table.** Rows appear as each project is read (Stop keeps those
read so far). Each row shows the animal and session (guessed from the path;
double-click to correct them), the probe (a list when there is a choice), its
status and track length. Untick a session to leave it out.

| Status | Meaning |
| --- | --- |
| ok | Usable, no warnings |
| source mapping history not recorded | Built before mapping records (2.0.0): whether it is current cannot be checked |
| registration not reviewed | It was mapped from a registration that was not marked reviewed |
| out of date | Its section was mapped again, or a stored section's registration changed, after it was built. Unticked until you tick it |
| atlas not verified | Its atlas was not checked against an atlas folder (load one). Probes built before reconstructions recorded the atlas checksum are checked with the atlas their project was saved with |
| from exported CSVs (no project) | Read from the probe's exported CSVs: mapping and review cannot be checked, its atlas only by voxel size and Bregma. Double-clicking it opens its folder |
| file missing, no project found, cannot be read, no built probe, choose a probe, probe not in project, no track data, different atlas | The session cannot be used; the tooltip says why. Probes built before reconstruction data was recorded must be built again |

New saves record the active registration fingerprint. Older projects without
it show “not verified” for mappings from that section. Any remapped shank
or changed registration makes the probe out of date.
Double-click a row's project to open it in a new window, fix it, save it, then
**Reload**.

**The atlas.** A failed replacement keeps the previous atlas and session checks together.
The window looks for the atlas the projects were mapped to (the
one loaded in the main window, then the one last used) and checks it by
content; otherwise **Load atlas folder…**. Sessions mapped to another atlas
are marked *different atlas*. Without an atlas, tracks are drawn without
anatomy.

**The views.** Sagittal, coronal and horizontal views show the atlas page
selected by each view's slider, every ticked track projected faintly, and a
dot where each track crosses the page shown. Select a row to emphasise its
track. The 3D view shows the brain surface and the tracks. Colours follow the
animal (or the session): eight colours in a fixed order. Report figures draw tracks as lines with plain
ends and vary the line pattern when colours repeat.

**The report.** **Generate report…** creates a dated subfolder inside the
selected directory. The command line uses the requested path if new and
a dated subfolder if it already exists. Each run appears only after all files
are complete. The JSON lists SHA-256 checksums for the PDF, figures and tables.
The report contains these files:

| File | Contents |
| --- | --- |
| `cohort_report.pdf` | Inclusion and warnings by session and animal; contact coverage by animal and region; placement on three planes and close-ups; four 3D views; regions along each track; regions table (sessions, animals and track length per region); session key; sessions left out and why |
| `figures/` | The figure pages as SVG and PDF. With **Figure files: 85 mm** or **180 mm** (one or two journal columns), the figures are drawn for a paper: exactly that wide, without page titles, notes and page numbers, text at 6-7 pt; narrower than 120 mm, the placement figure puts a row per plane |
| `session_key.csv` | Track number, animal, session, probe, shank, length, tip (mm from Bregma), warnings, project and listed path |
| `track_regions.csv` | Each track's runs through regions (start and end, mm from the insertion) |
| `track_points.csv` | Every track sample: depth, ML/AP/DV (um from Bregma), atlas voxel and region |
| `contacts.csv` | Every contact of every track, deepest first: the reconstruction's site index, distance up from the tip, depth from the insertion, offset across the probe, ML/AP/DV (um from Bregma) and region, as each probe's own contacts export. To place sorted units, match each unit's peak channel to its site with your recording's channel map |
| `region_summary.csv` | Per-region centreline sessions, animals and length, plus contact-positive sessions and animals |
| `contact_coverage.csv` | One row per animal and region with included, crossing, contact-positive and evaluable session counts |
| `coverage.csv` | Every session left out, with its status |
| `cohort_report.json` | Private record with paths, read-time sizes and dates, CSV companions, reconstruction digests and status |
| `cohort_share.json` | Path-free manifest with row numbers, digests, settings and output checksums. Other files can contain names and paths. Review them before sharing. |

Coordinates are in millimetres from the atlas's Bregma (ML right +, AP
anterior +, DV dorsal +), as each probe's reconstruction records them. The
region bars describe tissue along each track, not unit locations. **Merge
cortical layers into their area** (on by default) counts PL5 as PL, and so on.
Report PDFs and standalone SVG/PDF figures use vector shapes for atlas regions, tracks, the 3D surface and coverage cells. SVG labels remain text; PDF labels use embedded TrueType fonts. Each region in a placement panel is an editable compound path following the native voxel edges, including holes and islands. The key identifies projected tracks and slice crossings. Placement uses the atlas slice nearest the median track midpoint. Faint paths
show projections, dots mark true intersections, and each plane counts the
intersecting tracks. A track lying in the plane has dots at both ends.

Contact coverage pools shanks within each session. A session counts as positive
if any reconstructed site lies in the area. A negative requires contact data on
every included shank. Cells show positive / evaluable sessions; a question mark
means none could be evaluated. The Cross and Site columns total sessions across
all animals. The live table filter shows visible session and animal counts;
ticked sessions determine report inclusion. The inclusion page counts warnings
separately, so one session can appear on several warning rows.

**Saving.** Closing or opening another cohort asks about unsaved changes.
**Save cohort…** writes a `.dmapcohort` with the listed paths, the
probe chosen for each session, your labels and ticks, the display settings and
the atlas folder. The projects are read again when it is opened, so their
latest saved state is used. Reload and reopen retain the chosen project and
probe. When two projects have the same probe name, choose by path. If the
chosen project disappears, review the row before including a replacement.
A changed reconstruction starts unticked for review. If an included input changes during review, reload before generating a report.
Only ticks you changed are put back; a session
you never ticked or unticked gets its tick from its current state, so one
left out as out of date and mapped again since is included.

**Without the window.** The same report from a terminal:

```bash
driftlessmap-cohort sessions.txt -o "cohort report" --atlas /path/to/processed/atlas
```

The input can also be a `.dmapcohort`. Options: `--colour-by animal|session`,
`--keep-layers`, `--include-out-of-date`, `--root FOLDER`, `--no-cache`,
`--figure-width MM` (figures for a paper, for example 85 or 180) and `--pages`
(a comma-separated choice among `inclusion`, `contact_coverage`, `placement`, `views`, `depth`, `regions`,
`key`, `left_out`; the tables are always written). The exit status is 0 when every
listed session is in the report, 2 when some were left out (see
`coverage.csv`), 1 when no report was written.

**Checking a list before a report.** `--check` writes nothing; it prints one
line per session (`in`, `off` when unticked by a warning, `OUT` for a problem),
with its probe, project and the reason, so missing projects can be fixed
before the report is made:

```bash
driftlessmap-cohort sessions.txt --check
```

## 13. Virus, tracer, lesion, and expression registration

The virus workflow is appropriate for pixel-defined regions such as viral
expression, tracer spread, lesions, or degeneration. It estimates occupied
atlas voxels rather than individual labeled cells.

For each section:

1. Register histology to the atlas.
2. Activate Magic Wand.
3. Set a contrasting selection color and a tolerance.
4. Click the signal. Hold Shift and click to union disconnected components.
5. Optionally use a morphology kernel to clean speckle or small gaps.
6. Use Polygon Lasso and Delete/Backspace to remove false-positive areas.
7. Click the Magic Wand **virus registration** button to create `img-virus`.
8. Click **Accept and Transfer** to create `atlas-virus`.
9. Add a virus object piece.
10. Rename it with a shared experimental prefix.

Repeat for every section, then click **Merge Virus**. The information window
reports each affected atlas region, sampled volume in stack voxels, and
proportion of the merged expression.

Magic Wand is intensity/tolerance based. Results depend on image scaling,
channel visibility, background correction, and morphology. Keep the source
images and document the settings used.

## 14. Cell registration and counting

### 14.1 Manual selection

1. Register histology to the atlas.
2. Activate Cell Selector.
3. Choose a display color.
4. Enable manual selection.
5. For a grayscale/multichannel image, leave exactly one channel visible.
6. Click each cell center.
7. Erase mistaken cell points with the Eraser tool.
8. Click **Accept and Transfer**.
9. Add a cell piece and rename it.
10. Repeat for other sections or channels, then click **Merge Cells**.

RGB images use one total cell category. Non-RGB images retain a separate
category for each selected channel.

### 14.2 Similar-cell blob detection

DriftlessMap includes an interactive detector seeded from a representative cell:

1. Activate Cell Selector.
2. For multichannel data, leave exactly one channel visible.
3. Enable the target/aim control.
4. Click around the boundary of one representative cell to define its shape
   and intensity range.
5. Click the radar control to search the current image for similar blobs.
6. Inspect every detected point and erase false positives.

The detector derives area, circularity, threshold, convexity, and inertia
settings from the sample. It is a convenience tool, not a validated universal
cell classifier. Uneven illumination, overlapping cells, changing scale, and
mixed phenotypes can materially affect its output.

### 14.3 Cell information

A merged cell object reports counts by atlas structure. Counts outside the
atlas or outside a valid registration mesh should be reviewed rather than
assigned to a nearby structure.

External points can enter the same object-piece and merge workflow; see
[External point data](#16-external-point-data).

## 15. Drawings, regions of interest, contours, and measurements

### 15.1 Open line and closed area drawings

1. Register histology.
2. Activate Pencil.
3. Choose color, width, and open/closed path mode.
4. Click to start, move along the desired path, and click to stop.
5. Click **Accept and Transfer**.
6. Add a drawing piece.
7. Repeat across sections and merge if needed.

An open drawing is analyzed as a line. A closed drawing is filled and analyzed
as a sampled area.

### 15.2 Drawing ROI information and CSV

Select either a drawing piece or merged drawing and click Information. For a
loaded volume atlas, the report includes:

- Sampled point count.
- Line length or sampled area.
- Coordinate basis.
- AP/ML centroid and range.
- Configured DV where meaningful.
- Local dorsal surface-depth summary.
- Distribution across atlas structures.

Click **Export coordinates as CSV** for one row per sampled coordinate. The
file includes piece and point indexes, Bregma-relative DriftlessMap voxels, configured
coordinates, surface depth, and anatomical assignment. Recognized Allen CCFv3
adds source voxels, estimated AP/ML, and clearly labeled non-targeting affine
DV.

Out-of-bounds samples are exported as structure `0`, “Outside atlas /
unlabeled,” rather than being wrapped to the opposite side of an array.

### 15.3 Tissue contours

1. Use Magic Wand to select the tissue region.
2. Choose a tolerance high enough to cover the intended tissue but not
   background.
3. Click the contour-registration control to create `img-contour`.
4. Transfer to `atlas-contour`.
5. Add one contour piece per section.
6. Merge contours for 3D display.

Contour merging creates a 3D line representation. It is not a watertight
surface-reconstruction pipeline.

### 15.4 Ruler

Activate Ruler and click two endpoints. In a calibrated slice atlas, the
reported length uses the registered width and height. In histology, the ruler
uses available image scaling metadata. Confirm the active view and units before
recording a value.

For a 2D book atlas, the ruler is the recommended way to measure how much of a
planned path lies in a manually identified region.

## 16. External point data

Use **File > Load External Data > Cells** to load cell or point coordinates
generated by another program.

Requirements:

- A volume atlas must already be loaded.
- The atlas folder must contain valid `atlas_axis_info.pkl`.
- The file must be `.npy`; legacy inert `.pkl` is also accepted.
- The payload must be a non-empty numeric NumPy array with shape `(N, 3)`.
- Coordinates must be in the **source atlas’s native voxel order and
  directions**, not DriftlessMap display-window coordinates.
- Values should fall within the source atlas shape.

DriftlessMap applies the saved flips and transpose, subtracts configured Bregma, and
adds the data as a `cells piece` named `loaded point data`. Rename and merge it
as needed.

For integer voxel indices, valid coordinates satisfy `0 <= coordinate <
axis_size`. A value equal to an axis size is outside the volume.

## 17. Using a two-dimensional slice atlas

Use this workflow only when you have the right to use the atlas image.

### 17.1 Load and register the plate

1. Choose **Atlas > Load Slice**.
2. Select JPEG, PNG, `.dmapslice`, or a legacy slice `.pkl`.
3. For a raw image, choose **Atlas > Register Slice Info**.
4. Enter:
   - Plane: coronal, sagittal, or horizontal.
   - Physical width in mm.
   - Physical height in mm.
   - Signed distance from Bregma in mm.
5. Choose **Atlas > Bregma Picker** and click the 2D Bregma location.
6. If the image has a margin, close a Polygon Lasso around the useful plate and
   choose **Atlas > Crop**.
7. Choose **Atlas > Create Slice Layer**.
8. Save the calibrated result with **Atlas > Save Processed Slice**.

Width and height must be positive finite values. Distance can be positive,
negative, or exactly zero. Bregma must be a finite two-coordinate point.

### 17.2 Register histology

Show **Slice + Histology**, place paired landmarks, evaluate the mesh, and
create the desired overlay just as for a volume-atlas slice.

### 17.3 Limitations

The slice atlas has no volumetric label array or per-region 3D meshes:

- The volume-atlas controller and segmentation tree are disabled.
- Object-piece creation and region-aware probe merging are disabled.
- Multiple slice merging is currently unavailable.
- Use the ruler and known printed labels for regional path measurements.

If both volume and slice atlases have been loaded, **Atlas > Switch Atlas**
changes the active atlas type.

## 18. Saving, loading, and exporting

### 18.1 DriftlessMap file formats

| Extension | Payload | Portability and dependencies |
| --- | --- | --- |
| `.dmap` | Complete working project state, with every section (project schema 4). | Embeds every section's working raster and verifies linked atlas/source data by checksum. A portable save also embeds each section's original source. 2.3 and earlier cannot open schema-4 projects. |
| `.dmaplayer` | One 2D layer. | Must match the target image dimensions and required layer metadata. |
| `.dmapobj` | One object or merged object. | Load an appropriate atlas first. Current merged probes embed self-contained reconstruction metadata. |
| `.dmapslice` | Calibrated 2D atlas slice. | Contains image, plane, physical dimensions, distance, and Bregma point. |
| `.dmaptri` | Paired registration landmarks and topology. | Reuse only with matching atlas slice and histology geometry. |
| `.dmapprobe` | Probe geometry and planning state. | Includes face, multi-probe offsets, merge-sites choice, and validation state. |
| `.dmapcohort` | A cohort: listed sessions, chosen probes, labels, ticks and display settings. | Links the projects by path and reads them again on opening; no project data is copied. |

These are versioned ZIP-based DriftlessMap archives containing a JSON manifest and
NumPy arrays written with pickling disabled. Saves are atomic: DriftlessMap writes a
temporary archive and replaces the destination only after a complete save.

Legacy `.pkl` files are read with a restricted unpickler that accepts the inert
built-in and NumPy structures used by older HERBS releases and rejects
executable or unsupported globals. After opening an important legacy file,
save it in the current DriftlessMap format.

DriftlessMap also reads the safe HERBS extensions `.herbs`, `.herbslayer`,
`.herbsobj`, `.herbsslice`, and `.herbstri`. New saves use the DriftlessMap
extensions in the table above and identify their manifest format as
`DriftlessMap`.

Internal processed-atlas `.pkl` files are a separate implementation detail.
Only use caches created by DriftlessMap or obtained from a trusted atlas source.

### 18.2 Saving and loading a project

Use **File > Save Project** frequently. A project records:

- Relocatable atlas and histology path hints plus content checksums.
- Atlas identity, source/version when known, voxel size, dimensions, and axis metadata.
- Current atlas type, slice, plane, and tilt.
- Histology scene, scale, channels, and display controls.
- Processed images and current layers.
- Paired landmarks and registration topology.
- Tool settings.
- Probe design, face, multi-probe plan, and merge-sites choice.
- Object pieces and merged objects.
- Current layout and related state.
- In the 2.0 interface, where you left off: step, view, selection, probes not
  yet mapped, Mark track and an outline still being drawn. Projects without
  it open as before.

**Save Project** creates a linked project. The processed volume atlas is not
embedded because it is large, but the files that are the atlas (its axes,
regions, template and annotation) are identified by SHA-256 checksums of both
the files and the data in them. DriftlessMap first tries a project-relative
path, then the recorded absolute path, then the atlas that is loaded and the
one last used on this computer. If none holds the project's atlas, it names
the folder the project was saved with, asks for the atlas folder, and says why
a selection is not that atlas; you can choose again.

**The same atlas on another computer (2.9.4).** A project made on one computer
opens on another that has the same atlas, without copying the atlas folder
along: download or process the atlas there as usual. The atlas is accepted
when its data are identical, however its files were written. This matters
because DriftlessMap 1.4.35 changed the way atlas files are written, so an
atlas processed before it and one processed after it never had the same file
checksums, and earlier versions refused the project ("checksum differs for
atlas_axis_info.pkl"). The 3D meshes and region outlines in an atlas folder
are display caches built from the annotation; they differ slightly between
computers and are not part of the check. A different atlas (another
resolution, another annotation, one changed voxel) is still refused. Checking
an atlas written the other way reads its template and annotation once, which
takes some seconds for a 10 um atlas. Projects saved by 2.9.4 open in earlier
versions as before.

The lossless active histology raster is always embedded, along with source
scene/page, channel, curve, and scale metadata. If the original source cannot
be found, DriftlessMap can therefore restore the exact active registration
raster. Other scenes/pages from the original source are not available in this
fallback mode.

Use **File > Save Portable Project** when the archive must also contain the
original histology file (including CZI), or every image used by a folder-based
source. Portable projects can be much larger. The volume atlas remains linked
and verified rather than duplicated.

In the 2.0 interface (since 2.5.8), **File > Save project** (Ctrl+S) saves to
the open project's file without asking, and asks for a destination for new projects.
When opening a legacy file, a project from an older schema or a portable
archive, Save asks for a different `.dmap` to preserve the original. The
working copy embeds the section images and links available originals. Choose
**Save portable copy…** to pack source files again. After a normal save, **Save project as…** (Ctrl+Shift+S) saves under a new name, which
becomes the open project. **Save portable copy…** writes a portable copy and
leaves the open project's file as it is. Any notes from a save (an original
that could not be packed, a changed file not linked) stay in its final
message.

When loading another project over active work, DriftlessMap asks whether to save the
current project first.

For a synthetic project with expected orientation and pixel checks, see the
[installation self-test](README.md#verify-an-installation).

### 18.3 Saving and loading layers

Use **File > Save Layer > Current Layer** when exactly one layer is selected, or
**All Layers** to write every layer using a chosen base name. DriftlessMap appends the
layer name to create separate `.dmaplayer` files. Some pixel layers also
produce a JPEG preview/export beside the DriftlessMap file.

Use **File > Load Layers** after loading the matching image or atlas. Pixel
layers must match the current dimensions; process layers also require valid
size, level, and data metadata. Invalid files are rejected instead of being
partially displayed.

### 18.4 Exporting and importing objects

Use:

- **File > Export Object > Current** for the selected entry.
- A type-specific Export Object command to save every merged object of that type
  into a selected folder.
- **File > Import Objects** to select one or more `.dmapobj` files.

Projects already contain every object piece and merged object; object export is
only for sharing, reuse, and downstream analysis. Exported objects record their
coordinate frame, software version, and checksummed atlas identity. Load the
intended atlas first and use a single atlas-slice layout. DriftlessMap rejects an
object whose recorded atlas content does not match the loaded atlas. Legacy
objects without provenance retain the older coordinate-bounds validation.

### 18.5 Information-window exports

Current structured CSV exports are:

- Three companion probe CSVs from Probe Information.
- One drawing-coordinate CSV from Drawing ROI Information.

Virus and cell information is available in their dialogs and saved objects,
but there is no equivalent dedicated CSV action in their current information
windows.

### 18.6 Configuration file

File dialogs (open, save, export, choose folder) start in the folder you last
chose in any of them, instead of your home folder; a dialog that starts at the
current image's or project's folder keeps that. The last folder is remembered
between sessions. It and the last atlas folder are stored in:

- Windows: `%APPDATA%\DriftlessMap\settings.json`
- macOS: `~/Library/Application Support/DriftlessMap/settings.json`
- Linux: `${XDG_CONFIG_HOME:-~/.config}/DriftlessMap/settings.json`

Set `DRIFTLESSMAP_CONFIG_DIR` before launching to use another configuration directory.
The preference file is written atomically. If it is corrupt, DriftlessMap ignores it
and asks for an atlas folder.

For compatibility, `HERBS_CONFIG_DIR` and an existing HERBS settings file are
still read when a DriftlessMap setting has not been created.

## 19. Menu and shortcut reference

### 19.1 File

| Command | Function |
| --- | --- |
| Load Atlas | Select a processed volume-atlas folder. |
| Load Image | Select a supported histological image. |
| Save Project / Load Project | Write or restore linked, checksummed `.dmap` project state. |
| Save Portable Project | Also embed the original histology source in `.dmap`. |
| Save Layer > Current Layer / All Layers | Write `.dmaplayer` files. |
| Export Object > Current | Write the selected `.dmapobj`. |
| Export Object > Probes/Virus/Cells/Contours/Drawings | Export all merged objects of that type to a folder. |
| Load Layers / Import Objects | Restore matching saved layers or objects. |
| Load External Data > Cells | Import source-atlas `(N, 3)` point data. |
| New cohort from a session list / from projects, Open cohort (2.0 interface) | Open a Cohort window: many projects' probes on one atlas and a combined report (section 12.9). |

### 19.2 Edit

| Command | Function |
| --- | --- |
| Undo / Redo | Move through recent recorded actions. |
| Translation > Up/Down/Left/Right | Move compatible selected layers by the configured distance. |
| Translation > Distance Setting | Set movement step. |
| Rotation > Clockwise/Counter Clockwise | Rotate compatible selected layers. |
| Rotation > Angle Setting | Set rotation step. |
| Clear | Clear working layers. |

### 19.3 Image

| Command | Function |
| --- | --- |
| 180 / 90 Clockwise / 90 Counter Clockwise | Coarse image rotation. |
| 1 Clockwise / 1 Counter Clockwise | Fine image rotation. |
| Flip Horizontal / Flip Vertical | Mirror image. |
| Hide | Toggle loaded image display. |
| Process | Create editable `img-process`. |
| Crop | Crop to the closed lasso bounding rectangle. |
| Reset | Restore loaded image state. |

### 19.4 Atlas

| Command | Function |
| --- | --- |
| Download Waxholm Rat Atlas | Download/process the Waxholm v4.01 rat atlas. |
| Download SWC Female Rat Atlas | Download/process the SWC female rat atlas in Waxholm Space. |
| Download Allen Mice Atlas | Download/process Allen 10, 25, or 50 um atlas. |
| Atlas Processor | Process a custom volume atlas. |
| Suggest Atlas Section... | Rank atlas plane, section, tilt and orientation for the loaded histology. |
| Propose Landmarks | Fit the shown atlas slice to the histology and fill in registration landmarks. |
| Save/Load Triangulation Points | Write/read `.dmaptri`. |
| Load Slice | Load a raw or processed 2D atlas plate. |
| Register Slice Info | Set plane, dimensions, and Bregma distance. |
| Create Slice Layer | Make the calibrated plate active. |
| Crop | Crop the slice atlas with a lasso. |
| Bregma Picker | Select the 2D Bregma point. |
| Save Processed Slice | Write `.dmapslice`. |
| Switch Atlas | Switch between loaded volume and slice atlases. |

### 19.5 Objects

| Command | Function |
| --- | --- |
| Save Probe Setting | Save complete probe-planning state as `.dmapprobe`. |
| Load Probe Setting | Restore probe geometry, face, multi-probe plan, and related choices. |
| Multi-Probe Planning | Configure multi-probe offsets and faces. |

### 19.6 View

Commands select individual atlas, histology, and 3D windows; volume-plus-
histology or slice-plus-histology layouts; and the four-window layout. Display
commands switch 2D/3D dark or light mode, atlas planes, 3D axes, and 2D grids.
The menu text changes to show the resulting on/off state.

### 19.7 Help

**About DriftlessMap** displays the current version and project information.

### 19.8 Keyboard and mouse reference

| Input | Action |
| --- | --- |
| `Ctrl+1` ... `Ctrl+5` | Select the five sidebar controllers. |
| `Ctrl+Z` | Undo. |
| `Ctrl+Shift+Z` | Redo. |
| Left/Right Arrow | Move a focused volume-atlas plane one page. |
| Delete or Backspace | Delete using the active layer/tool context. |
| Shift+Magic Wand click | Union another pixel selection into the mask. |
| Click-drag | Pan where supported or move a movable registration point. |
| Mouse wheel | Zoom in plot windows. |

## 20. Troubleshooting

### DriftlessMap imports in one terminal but not another

Activate the same Conda environment and verify:

```bash
conda activate DriftlessMap
which python
python -m pip --version
python -c "import driftlessmap; print(driftlessmap.__version__)"
```

On Windows use `where python` instead of `which python`.

### CZI support is not installed

Use Python 3.13 or earlier and install the optional extra:

```bash
python -m pip install "driftlessmap[czi]"
```

Do not add PyQt5 to the environment; DriftlessMap is a PyQt6 application.

### "Atlas processing in this folder did not finish"

Atlas processing and downloads mark their folder while they write cache files
and remove the mark only when they succeed. If processing was interrupted,
the folder may mix new and old files, so DriftlessMap refuses to load it.
Process or download the atlas into the folder again. The mark is the hidden
file `.driftlessmap-processing`.

### The application starts but the 3D window is blank or OpenGL fails

- Update the graphics driver.
- Confirm that OpenGL is available to the desktop session.
- Avoid launching through a remote session without OpenGL forwarding.
- On Linux, confirm the required system OpenGL libraries are installed.
- Test with a smaller atlas resolution to separate graphics from memory issues.

### Atlas loading says a core file or mesh is missing

Select the processed atlas folder, not the raw download folder or an individual
file. If `atlas_pre_made.pkl`, `segment_pre_made.pkl`,
`atlas_meshdata.pkl`, or `atlas_small_meshdata.pkl` is absent or corrupt,
rerun the correct downloader’s Process step or the custom Atlas Processor.

### The wrong atlas loads from the toolbar

Use **File > Load Atlas** and select the correct folder. DriftlessMap updates the
remembered path. Delete or relocate the user `settings.json` only if the
preference itself is corrupt.

### A 10 um Allen atlas is slow or uses too much memory

Close other memory-intensive applications, avoid loading unnecessary high-
resolution CZI scenes, or process/load the 25 or 50 um atlas in a separate
folder.

### An image is rejected

Check:

- Supported extension and readable file.
- TIFF uses `uint8` or `uint16`.
- TIFF has one series.
- It is a supported RGB, grayscale, channel, or page-stack layout.
- It contains no more than four non-RGB channels.
- CZI support is installed and the CZI has a supported pixel type.

Re-export from the microscopy application as a conventional TIFF when needed.

### Magic Wand selects too much or too little

- Isolate the relevant channel.
- Adjust black/white only for visibility; adjust Magic Wand tolerance for the
  actual selection.
- Click without Shift to replace the selection.
- Hold Shift to add regions.
- Use morphology carefully; large kernels can remove real signal.
- Clean the result with lasso and eraser before transfer.

### Registration says the mesh is invalid

- Ensure the landmark counts match.
- Confirm pair order.
- Separate duplicate or near-duplicate points.
- Move points inside their images.
- Remove crossings/folds.
- Add support in a large empty area.
- Revisit the atlas plane and tilt.

Do not bypass an invalid mesh; transfer is blocked to prevent corrupt
coordinates.

### A transferred object is incomplete

Some source points were probably outside the triangle mesh. Expand boundary
coverage, add suitable landmarks, rebuild the transform, and repeat the
transfer. Check the status-bar count.

### Probe merging fails

Check:

- A volume atlas, not only a slice atlas, is active.
- `atlas_axis_info.pkl` exists.
- The current layout is not the four-window view.
- A pre-plan has exactly one two-point piece per group.
- A reconstruction has at least two points.
- Piece prefixes group the intended sections/shanks.
- Custom probe contact dimensions are nonzero.
- Points remain within atlas bounds.

### Probe CSV export says to re-merge

The object predates self-contained reconstruction metadata. Load the original
project with the same atlas, unmerge and re-merge it in DriftlessMap 1.2.0 or later,
then save a new object.

### A project cannot find its image or atlas

Projects retain resource paths. Restore the files to their original paths or
recreate the project after loading them from the new locations. A saved project
is not a substitute for archiving source images and the entire processed atlas
folder.

### A saved layer or object does not match

Load the same source image dimensions and atlas/resolution used when it was
created. DriftlessMap intentionally rejects out-of-range objects and incompatible
pixel layers.

### Reporting a problem

Open an issue at
<https://github.com/mohebi-n-associates/DriftlessMap/issues> and include:

- DriftlessMap version.
- Python version and operating system.
- Installation command.
- Atlas species and resolution.
- Image type, bit depth, axes/series/channel information.
- Exact steps.
- Full error text and a screenshot.
- Whether the problem reproduces in a new project.

Do not attach confidential or unpublished experimental data unless it is safe
to share.

## 21. Python API and development

### 21.1 Supported public package surface

DriftlessMap is primarily a GUI application. The small public package surface is:

```python
import driftlessmap

print(driftlessmap.__version__)
driftlessmap.run()
driftlessmap.run_driftlessmap()  # alias
```

`CZIReader` is lazily available when the CZI extra is installed:

```python
from driftlessmap import CZIReader

reader = CZIReader("section.czi")
reader.read_data(scale=0.1, scene_index=0)
```

Importing `driftlessmap` does not eagerly import the complete GUI or optional
CZI stack. DriftlessMap intentionally does not provide the legacy `herbs`
Python namespace or command. Internal modules provide testable atlas,
triangulation, persistence, probe, and ROI helpers, but they are not currently
declared as a stable public API. Pin a DriftlessMap version if external code
imports them.

### 21.2 Running the test suite

Install the test extra, then run:

```bash
python -m pytest
python -m ruff check .
python -m mypy
```

`mypy` checks the GUI-free scientific and persistence modules listed in
`pyproject.toml`.

The regression suite covers packaging, resource paths, image contracts, atlas
transforms and loading, safe persistence, layers, slice validation,
triangulation, probe mapping/reconstruction/CSV export, cell detection, and
drawing ROI analysis.

### 21.3 Package resources and working directory

DriftlessMap resolves icons, UI files, QSS styles, and packaged label data relative to
the installed package. Launching it does not change the process working
directory. This matters when embedding the launcher in a notebook or another
Python program.

## 22. Reproducibility checklist

Before acquiring or analyzing experimental data:

- Record DriftlessMap and Python versions.
- Record atlas name, release, resolution, folder, and source files.
- Record Bregma source voxel and axis directions.
- Keep `atlas_axis_info.pkl` with the processed atlas.
- Keep raw histology unchanged.
- Record CZI scene and loading scale.
- Save triangulation points and the complete project.
- Inspect mesh quality and registration in more than one anatomical feature.
- Use stable piece names before merging.
- Inspect probe fit diagnostics and 3D position.
- Export structured CSVs, not only screenshots.
- Preserve source image, atlas folder, project, objects, and exports together.
- For Allen coordinates, label AP/ML as estimates and do not use affine DV for
  surgical targeting.

For a new analysis, a practical archive layout is:

```text
experiment/
├── atlas-reference.txt
├── histology/
├── projects/
├── triangulation/
├── objects/
├── csv/
└── notes/
```

The processed atlas itself can remain in a shared read-only location, provided
its absolute path remains stable and the experiment records exactly which atlas
folder was used.

### Spacing conflict reporting (2.9.0)

Space out also reports conflicts between plans that were left fixed. Select
one of those plans to let it move. Overlapping fixed tips remain a conflict:
tilting cannot separate coincident tips, so move a tip or change the device
dimensions.

Space out runs in a worker and offers Cancel; cancelled or stale results do not
change plan poses. Prism clearance includes the solid interior and its actual
length. Planning readouts are reused until their atlas or pose changes.
Requested TIFF pyramid levels are decoded directly, and object exports and
region-surface generation run outside the GUI thread.

### Object state and history (2.9.2, released in 2.9.3)

Object identities are retained across saving and reopening, including deleted
ID gaps. Older projects receive identities when opened. Undo snapshots share
repeated references to the same array within each snapshot, while separate
snapshots remain independent. Save formats and normal object workflows stay
compatible with older versions.

### Multi-step Undo (2.9.2, revised in 2.9.3)

Click **Undo** above the canvas, or press **Ctrl+Z** (Windows/Linux) or **Cmd+Z**
(macOS). Repeat to take back earlier actions, newest first, whatever kind they
are: probe, cell and atlas contour points, pencil, eraser, lasso and magic wand
strokes, and mapping steps (Map, Update or Remove mapping, Make parts, Build,
Delete and plan edits). The button tooltip names the next action;
**Ctrl/Cmd+Shift+Z** redoes, oldest first. The first probe/cell point is
undoable too. A new edit discards the redo branch.

Point edits keep their own history of up to 200 steps, holding only the point
lists, so a click stays instant however large the project is and point edits
never push mapping steps out. Mapping steps keep up to 10 steps within a 500 MB
budget; points marked before a mapping step that has left that history can no
longer be undone. Pencil, eraser, lasso and wand strokes keep the six most recent
(the oldest of them cannot be taken back on its own). Edit > Mapping history
lists the retained mapping steps and how many point edits come before them.
Opening/changing sections or projects clears history; file, display and
registration changes are not undo operations. Text fields keep their own normal
Undo.

In 2.9.2, a pencil, eraser, lasso or wand stroke stopped Undo from reaching
point edits and mapping steps; each point click took a snapshot of the whole
document (about 0.4 s with a 40 MB object), and ten point clicks pushed a Build
out of the undo history. 2.9.3 fixes all three.
