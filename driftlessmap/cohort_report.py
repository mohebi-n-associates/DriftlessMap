"""The combined report of a cohort: figures, tables and a PDF.

GUI-free; draws with matplotlib's Agg/PDF backends (never pyplot, so no
window or global state). Coordinates are millimetres from the atlas's Bregma
(ML right +, AP anterior +, DV dorsal +), as every reconstruction records
them. The atlas volume is optional: without it the slice and 3D pages are
drawn without anatomy behind the tracks, and say so.
"""

import csv
import json
import os
import tempfile
import textwrap
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from . import cohort as C
from .persistence import load_legacy_pickle
from .provenance import sha256_file
from .version import __version__

# Categorical slots in fixed order (validated light-mode palette); animals
# past eight keep the order and change the line pattern, never a generated hue.
SERIES = ("#2a78d6", "#eb6834", "#1baf7a", "#eda100",
          "#e87ba4", "#008300", "#6250d6", "#e34948")
LINE_STYLES = ("-", "--", ":", "-.", (0, (5, 2)), (0, (5, 2, 1, 2, 1, 2)))
INK = "#1f2a33"
MUTED = "#6b7680"
GRID = "#d9dde1"
PAGE = (11.0, 8.5)
TABLE_ROWS = 26
SURFACE_UM = 200.0


# ------------------------------------------------------------------ atlas
@dataclass
class ReportAtlas:
    """The atlas annotation, for slice backgrounds and the brain surface."""
    labels: np.ndarray            # (ML, AP, DV) structure ids, ventral at DV 0
    voxel_size_um: float
    folder: str = ""

    @classmethod
    def load(cls, folder, voxel_size_um):
        data, error = load_legacy_pickle(os.path.join(folder, "segment_pre_made.pkl"))
        if error is not None:
            raise ValueError(error)
        labels = np.asarray(data["data"])
        if labels.ndim != 3:
            raise ValueError("The atlas annotation is not a volume.")
        return cls(labels, float(voxel_size_um), str(folder))


def verify_atlas(folder, known=()):
    """``verify(reference)`` for :func:`cohort.check_atlases`, one check per
    distinct reference; ``known`` checksums were already verified."""
    from .provenance import verify_reference
    results = {key: True for key in known}

    def verify(reference):
        key = reference.get("sha256") or json.dumps(reference, sort_keys=True, default=str)
        if key not in results:
            try:
                results[key] = verify_reference(folder, reference)[0]
            except OSError:
                results[key] = False
        return results[key]
    return verify


# ----------------------------------------------------------------- styling
@dataclass
class Style:
    """How tracks are told apart: by animal (default) or by session."""
    colour_by: str = "animal"
    merge_layers: bool = True
    colours: dict = field(default_factory=dict)

    def assign(self, cohort):
        keys = cohort.animals() if self.colour_by == "animal" \
            else [s.label for s in cohort.included]
        self.colours = {}
        for index, key in enumerate(keys):
            self.colours[key] = (SERIES[index % len(SERIES)],
                                 LINE_STYLES[(index // len(SERIES)) % len(LINE_STYLES)])
        return self

    def key(self, session):
        return session.animal if self.colour_by == "animal" else session.label

    def colour(self, session):
        return self.colours.get(self.key(session), (MUTED, "-"))[0]

    def line_style(self, session):
        return self.colours.get(self.key(session), (MUTED, "-"))[1]


FIGURE_PAGES = ("placement", "views", "depth")
TABLE_PAGES = ("regions", "key", "left_out")
PAGES = ("inclusion", "contact_coverage") + FIGURE_PAGES + TABLE_PAGES
PAPER_WIDTHS_MM = (40.0, 400.0)
NARROW_MM = 120.0         # one journal column: panels stacked, not side by side
PAPER_FONT = 7.0          # pt, paper figures' text


def check_paper_width(width_mm):
    width_mm = float(width_mm)
    if not PAPER_WIDTHS_MM[0] <= width_mm <= PAPER_WIDTHS_MM[1]:
        raise ValueError("A figure width must be {:g}-{:g} mm.".format(*PAPER_WIDTHS_MM))
    return width_mm


def _figure(title, subtitle):
    from matplotlib.figure import Figure
    figure = Figure(figsize=PAGE)
    figure.text(0.045, 0.94, title, fontsize=19, color=INK, ha="left")
    figure.text(0.045, 0.905, subtitle, fontsize=9.5, color=MUTED, ha="left")
    figure.add_artist(_rule(figure))
    return figure


def _rule(figure):
    from matplotlib.lines import Line2D
    return Line2D([0.045, 0.955], [0.89, 0.89], transform=figure.transFigure,
                  color=GRID, linewidth=0.8)


def _footer(figure, notes, page):
    for index, note in enumerate(notes):
        figure.text(0.045, 0.05 - index * 0.018, note, fontsize=7, color=MUTED)
    figure.text(0.955, 0.03, str(page), fontsize=7, color=MUTED, ha="right")


def _style_axes(axes):
    for side in ("top", "right"):
        axes.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        axes.spines[side].set_color(MUTED)
        axes.spines[side].set_linewidth(0.6)
    axes.tick_params(colors=MUTED, labelsize=7, width=0.6, length=3)
    axes.xaxis.label.set_color(INK)
    axes.yaxis.label.set_color(INK)
    axes.xaxis.label.set_size(8)
    axes.yaxis.label.set_size(8)


def _legend_handles(style):
    from matplotlib.lines import Line2D
    return [Line2D([], [], color=colour, linestyle=pattern, linewidth=1.6,
                   label=key or "(no name)") for key, (colour, pattern) in style.colours.items()]


def _legend(figure, style, cohort, y=0.115):
    handles = _legend_handles(style)
    if handles:
        figure.legend(handles=handles, loc="center", bbox_to_anchor=(0.5, y),
                      ncol=min(len(handles), 8), frameon=False, fontsize=8,
                      labelcolor=INK, handlelength=2.2)


def _fitting_legend(figure, handles, **options):
    """A legend under a constrained-layout figure, in as many columns as fit
    its width (a paper figure is only as wide as asked)."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    if not handles:
        return None
    renderer = FigureCanvasAgg(figure).get_renderer()
    columns = min(len(handles), 8)
    while True:
        legend = figure.legend(handles=handles, loc="outside lower center", ncol=columns,
                               frameon=False, fontsize=PAPER_FONT, labelcolor=INK,
                               columnspacing=1.0, **options)
        if columns == 1 or legend.get_window_extent(renderer).width <= figure.bbox.width:
            return legend
        legend.remove()
        columns -= 1


# ------------------------------------------------------- slice geometry
PLANES = {
    # plane: (fixed axis, horizontal axis, vertical axis, labels)
    "sagittal": (0, 1, 2, ("AP (mm from Bregma)", "DV (mm from Bregma)")),
    "coronal": (1, 0, 2, ("ML (mm from Bregma)", "DV (mm from Bregma)")),
    "horizontal": (2, 0, 1, ("ML (mm from Bregma)", "AP (mm from Bregma)")),
}
AXIS_NAMES = ("ML", "AP", "DV")


def _lighten(rgb, amount=0.72):
    return 1.0 - (1.0 - np.asarray(rgb, dtype=float)) * (1.0 - amount)


def slice_index(atlas, plane, position_mm, bregma_vox):
    """The atlas page of ``plane`` at ``position_mm`` from Bregma."""
    fixed = PLANES[plane][0]
    index = int(round(position_mm * 1000.0 / atlas.voxel_size_um + bregma_vox[fixed]))
    return int(np.clip(index, 0, atlas.labels.shape[fixed] - 1))


def slice_labels(atlas, plane, index):
    """Structure ids of a page as an (across, up) array (see PLANES)."""
    # The remaining axes keep their order; in every plane ``across`` is the
    # lower-numbered of them, so the result is (across, up).
    return np.take(atlas.labels, index, axis=PLANES[plane][0])


def label_rgb(ids, regions):
    """Light region colours, white outside the brain, darker borders."""
    unique, inverse = np.unique(ids, return_inverse=True)
    colours = np.array([(1.0, 1.0, 1.0) if value == 0 else _lighten(regions.rgb(value))
                        for value in unique])
    rgb = colours[inverse.reshape(ids.shape)]
    edges = np.zeros(ids.shape, dtype=bool)
    edges[1:, :] |= ids[1:, :] != ids[:-1, :]
    edges[:, 1:] |= ids[:, 1:] != ids[:, :-1]
    rgb[edges] = rgb[edges] * 0.82
    return rgb


def slice_extent(atlas, plane, bregma_vox):
    """(left, right, bottom, top) of a page in mm from Bregma (voxel edges)."""
    _fixed, across, up, _labels = PLANES[plane]
    size = atlas.voxel_size_um / 1000.0
    return ((-bregma_vox[across] - 0.5) * size,
            (atlas.labels.shape[across] - bregma_vox[across] - 0.5) * size,
            (-bregma_vox[up] - 0.5) * size,
            (atlas.labels.shape[up] - bregma_vox[up] - 0.5) * size)


def slice_image(atlas, regions, plane, position_mm, bregma_vox):
    """An RGB image of the atlas through ``position_mm`` (rows from the top)
    and its extent (mm), for matplotlib's ``imshow``."""
    index = slice_index(atlas, plane, position_mm, bregma_vox)
    ids = slice_labels(atlas, plane, index)
    rgb = label_rgb(np.ascontiguousarray(ids.T[::-1]), regions)
    return rgb, slice_extent(atlas, plane, bregma_vox)


def _region_paths(ids, origin, step):
    """Trace the directed edges of labelled voxels, retaining islands and holes."""
    from collections import defaultdict
    from matplotlib.path import Path as MplPath
    graph = defaultdict(lambda: defaultdict(list))
    for axis, labels in enumerate((ids, ids.T)):
        padded = np.pad(labels, ((1, 1), (0, 0)))
        for i, j in zip(*np.nonzero(padded[:-1] != padded[1:])):
            before, after = padded[i, j], padded[i + 1, j]
            # Edges wind counterclockwise around tissue, clockwise around holes.
            start, end = ((i, j), (i, j + 1)) if axis == 0 else ((j + 1, i), (j, i))
            if before:
                graph[int(before)][start].append(end)
            if after:
                graph[int(after)][end].append(start)
    paths = {}
    for region, edges in graph.items():
        vertices, codes = [], []
        while edges:
            start = next(iter(edges))
            ring = [start]
            point = start
            while True:
                destinations = edges[point]
                following = destinations.pop()
                if not destinations:
                    del edges[point]
                point = following
                if point == start:
                    break
                ring.append(point)
            coords = np.asarray(ring)
            # Only turning points are needed to describe the exact voxel perimeter.
            turns = np.any(coords - np.roll(coords, 1, axis=0) !=
                           np.roll(coords, -1, axis=0) - coords, axis=1)
            corners = coords[turns]
            vertices.extend(corners)
            vertices.append(corners[0])
            codes.extend([MplPath.MOVETO] + [MplPath.LINETO] * (len(corners) - 1) + [MplPath.CLOSEPOLY])
        paths[region] = MplPath(np.asarray(vertices) * step + origin, codes)
    return paths


def _placement_slice(atlas, plane, position, bregma_vox, regions):
    ids = slice_labels(atlas, plane, slice_index(atlas, plane, position, bregma_vox))
    extent = slice_extent(atlas, plane, bregma_vox)
    paths = _region_paths(ids, [extent[0], extent[2]], atlas.voxel_size_um / 1000)
    return [(region, path, _lighten(regions.rgb(region))) for region, path in paths.items()]


def _draw_placement_slice(axes, background):
    from matplotlib.patches import PathPatch
    panel = axes.figure.axes.index(axes)
    for region, path, fill in background:
        patch = PathPatch(path, facecolor=fill, edgecolor="#adbab9", linewidth=0.21,
                          joinstyle="round", zorder=0)
        patch.set_gid("panel-{}-region-{}".format(panel, region))
        axes.add_patch(patch)


def _placement_key():
    from matplotlib.lines import Line2D
    return [Line2D([], [], color=MUTED, linewidth=1, label="Projected track"),
            Line2D([], [], color=INK, linestyle="none", marker="o", markersize=3.5,
                   label="Track crosses this slice")]


def crossings(points_mm, axis, position_mm):
    """Where a polyline crosses the plane ``axis == position_mm``: (K, 3)."""
    values = points_mm[:, axis] - position_mm
    # Include exact touches and the ends of coplanar runs, once in track order.
    if not len(values):
        return np.empty((0, 3))
    on = np.isclose(values, 0, atol=1e-10, rtol=0)
    ends = on & (~np.r_[False, on[:-1]] | ~np.r_[on[1:], False])
    events = [(float(i), points_mm[i]) for i in np.flatnonzero(ends)]
    for i in np.flatnonzero((~on[:-1]) & (~on[1:]) & (np.signbit(values[:-1]) != np.signbit(values[1:]))):
        t = values[i] / (values[i] - values[i + 1])
        events.append((i + t, points_mm[i] + t * (points_mm[i + 1] - points_mm[i])))
    return np.asarray([p for _, p in sorted(events, key=lambda event: event[0])]).reshape(-1, 3)


def _plane_position(atlas, plane, centre, bregma_vox):
    fixed = PLANES[plane][0]
    if atlas is None:
        return centre[fixed]
    index = slice_index(atlas, plane, centre[fixed], bregma_vox)
    return (index - bregma_vox[fixed]) * atlas.voxel_size_um / 1000


def _brain_extent(atlas, bregma_vox, axis):
    occupied = np.flatnonzero(np.any(atlas.labels[::4, ::4, ::4] > 0,
                                     axis=tuple(a for a in range(3) if a != axis)))
    if occupied.size == 0:
        return None
    size = atlas.voxel_size_um / 1000.0
    return ((occupied[0] * 4 - bregma_vox[axis]) * size,
            (occupied[-1] * 4 + 4 - bregma_vox[axis]) * size)


def _draw_tracks(axes, cohort, style, across, up, width, fixed, position):
    count = 0
    for session, track in cohort.tracks:
        points = track.bregma_um / 1000.0
        colour = style.colour(session)
        axes.plot(points[:, across], points[:, up], color=colour, linewidth=width,
                  linestyle=style.line_style(session), solid_capstyle="round", alpha=0.58, zorder=3)
        hits = crossings(points, fixed, position)
        if len(hits):
            count += 1
            axes.scatter(hits[:, across], hits[:, up], s=6, color=colour, edgecolor="white",
                         linewidth=0.25, zorder=4)
    return count


def _track_bounds(cohort, margin_mm=0.5):
    points = np.vstack([track.bregma_um for _s, track in cohort.tracks]) / 1000.0
    return points.min(axis=0) - margin_mm, points.max(axis=0) + margin_mm


def track_width(count):
    """Line width (pt): thinner as tracks are added, 0.45-1.1 pt."""
    return float(np.clip(1.6 / np.sqrt(max(count, 1)) * 3.0, 0.45, 1.1))


# ----------------------------------------------------------------- pages
def placement_page(cohort, style, regions, atlas, bregma_vox, header, notes, page):
    figure = _figure("Probe placement", header)
    tracks = cohort.tracks
    midpoints = np.array([t.bregma_um[len(t.bregma_um) // 2] for _s, t in tracks]) / 1000.0
    centre = np.median(midpoints, axis=0)
    low, high = _track_bounds(cohort)
    width = track_width(len(tracks))
    grid = figure.add_gridspec(2, 3, left=0.07, right=0.97, top=0.81, bottom=0.2,
                               hspace=0.45, wspace=0.28)
    for column, plane in enumerate(("sagittal", "coronal", "horizontal")):
        fixed, across, up, (xlabel, ylabel) = PLANES[plane]
        position = _plane_position(atlas, plane, centre, bregma_vox)
        background = _placement_slice(atlas, plane, position, bregma_vox, regions) if atlas is not None else None
        for row in (0, 1):
            axes = figure.add_subplot(grid[row, column])
            _style_axes(axes)
            if background is not None:
                _draw_placement_slice(axes, background)
            count = _draw_tracks(axes, cohort, style, across, up, width, fixed, position)
            axes.set_aspect("equal")
            if row == 1 or atlas is None:
                axes.set_xlim(low[across], high[across])
                axes.set_ylim(low[up], high[up])
            else:
                for axis, setter in ((across, axes.set_xlim), (up, axes.set_ylim)):
                    span = _brain_extent(atlas, bregma_vox, axis)
                    if span is not None:
                        setter(*span)
            if plane == "sagittal":
                axes.invert_xaxis()   # anterior to the left
            axes.set_xlabel(xlabel)
            axes.set_ylabel(ylabel)
            axes.set_anchor("N")
            title = "{} · {} {:.2f} mm".format(plane.capitalize(), AXIS_NAMES[fixed], position)
            if row:
                title = "Close-up · {}/{} tracks cross".format(count, len(tracks))
            axes.set_title(title, fontsize=9, color=INK, loc="center")
    figure.legend(handles=_placement_key(), loc="upper center", bbox_to_anchor=(0.5, 0.89),
                  ncol=2, frameon=False, fontsize=8)
    _legend(figure, style, cohort)
    _footer(figure, ["Faint lines project every track. Dots mark intersections with the plane nearest the median track midpoint."] + notes, page)
    return figure


def brain_surface(atlas):
    """Vertices (atlas voxels) and faces of the brain's outer surface."""
    from pyqtgraph.functions import isosurface
    step = max(1, int(round(SURFACE_UM / atlas.voxel_size_um)))
    mask = np.ascontiguousarray(atlas.labels[::step, ::step, ::step] > 0, dtype=np.float32)
    mask = np.pad(mask, 1)
    vertices, faces = isosurface(mask, 0.5)
    vertices = (np.asarray(vertices) - 1.0) * step
    return vertices, np.asarray(faces)


def brain_surface_mm(atlas, bregma_vox):
    """(triangles, vertices) of the brain surface in mm from Bregma."""
    vertices, faces = brain_surface(atlas)
    mm = (vertices - bregma_vox) * atlas.voxel_size_um / 1000.0
    return mm[faces], mm


VIEWS = (("Anterior oblique", 22, -58), ("Posterior oblique", 22, 122),
         ("Dorsal", 90, -90), ("Lateral (from the left)", 0, 180))


def _view_axes(axes, title, elevation, azimuth, cohort, style, surface, mm, font=7.0):
    """One orthographic 3D view of the tracks (and the brain surface)."""
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    width = track_width(len(cohort.tracks))
    if surface is not None:
        collection = Poly3DCollection(surface, facecolor="#8c96a0", alpha=0.07,
                                      linewidth=0, rasterized=False)
        axes.add_collection3d(collection)
        low, high = mm.min(axis=0), mm.max(axis=0)
    else:
        low, high = _track_bounds(cohort, 1.0)
    for session, track in cohort.tracks:
        p = track.bregma_um / 1000.0
        axes.plot(p[:, 0], p[:, 1], p[:, 2], color=style.colour(session), linewidth=width,
                  linestyle=style.line_style(session), solid_capstyle="round")
    axes.set_xlim(low[0], high[0])
    axes.set_ylim(low[1], high[1])
    axes.set_zlim(low[2], high[2])
    axes.set_box_aspect(high - low)
    axes.view_init(elev=elevation, azim=azimuth)
    axes.set_proj_type("ortho")
    axes.grid(False)
    axes.set_xlabel("ML (mm)", fontsize=font, color=INK, labelpad=-6)
    axes.set_ylabel("AP (mm)", fontsize=font, color=INK, labelpad=-6)
    axes.set_zlabel("DV (mm)", fontsize=font, color=INK, labelpad=-6)
    axes.tick_params(labelsize=font - 1, colors=MUTED, pad=-2)
    for pane in (axes.xaxis.pane, axes.yaxis.pane, axes.zaxis.pane):
        pane.set_facecolor((1, 1, 1, 0))
        pane.set_edgecolor((1, 1, 1, 0))
    hidden = {90: axes.zaxis, 0: axes.xaxis}.get(elevation)
    if hidden is not None:
        # The axis seen end-on: no ticks or label to pile up.
        hidden.set_ticks([])
        hidden.label.set_visible(False)
    axes.set_title(title, fontsize=font + 1.5, color=INK, loc="left")


def views_page(cohort, style, atlas, bregma_vox, header, notes, page, surface_mm=None):
    figure = _figure("3D views", header)
    surface, mm = surface_mm if surface_mm is not None else (None, None)
    if surface is None and atlas is not None:
        surface, mm = brain_surface_mm(atlas, bregma_vox)
    positions = ((0.07, 0.5), (0.53, 0.5), (0.07, 0.15), (0.53, 0.15))
    for (title, elevation, azimuth), (x, y) in zip(VIEWS, positions):
        axes = figure.add_axes((x, y, 0.4, 0.34), projection="3d")
        _view_axes(axes, title, elevation, azimuth, cohort, style, surface, mm)
    _legend(figure, style, cohort, y=0.11)
    _footer(figure, ["Brain surface sampled every {:.0f} um.".format(SURFACE_UM)
                     if surface is not None else "No atlas volume: tracks only."] + notes,
            page)
    return figure


def _depth_bars(axes, cohort, style, regions, label_size, label_every=1):
    """The regions along each track as stacked bars; the regions used."""
    from matplotlib.patches import Rectangle
    used = []
    deepest = 0.0
    tracks = cohort.tracks
    for number, (session, track) in enumerate(tracks, start=1):
        for region, start, end in C.track_segments(track, regions, style.merge_layers):
            if region not in used:
                used.append(region)
            axes.add_patch(Rectangle((number - 0.36, start / 1000.0), 0.72,
                                     (end - start) / 1000.0, facecolor=regions.rgb(region),
                                     edgecolor="white", linewidth=0.5))
            deepest = max(deepest, end / 1000.0)
        axes.plot([number - 0.36, number + 0.36], [-0.06, -0.06],
                  linestyle=style.line_style(session), linewidth=1.3, color=style.colour(session))
    axes.set_xlim(0.4, len(tracks) + 0.6)
    axes.set_ylim(deepest * 1.02 + 0.05, -0.12)
    numbers = list(range(1, len(tracks) + 1))
    axes.set_xticks(numbers)
    axes.set_xticklabels(["{:02d}".format(n) if (n - 1) % label_every == 0 else ""
                          for n in numbers], fontsize=label_size)
    axes.set_xlabel("Track (numbers in the session key)")
    axes.set_ylabel("Distance from insertion (mm)")
    return used


def _region_handles(regions, used):
    from matplotlib.patches import Patch
    return [Patch(facecolor=regions.rgb(r), edgecolor="none", label=regions.label(r))
            for r in used]


def depth_page(cohort, style, regions, header, notes, page):
    figure = _figure("Regions along each track", header)
    axes = figure.add_axes((0.08, 0.36, 0.88, 0.48))
    _style_axes(axes)
    used = _depth_bars(axes, cohort, style, regions,
                       6.5 if len(cohort.tracks) < 40 else 5)
    handles = _region_handles(regions, used)
    if handles:
        figure.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.52, 0.27),
                      ncol=min(10, max(1, (len(handles) + 3) // 4)), frameon=False,
                      fontsize=7, labelcolor=INK, handlelength=1.0)
    _footer(figure, ["Tissue along each reconstructed centreline, coloured by atlas region"
                     "{}; not unit locations.".format(
                         ", cortical layers merged into their area" if style.merge_layers
                         else "")] + notes, page)
    return figure


# ------------------------------------------------------- paper figures
def _paper_figure(width_mm, aspect, legend_handles, **legend_options):
    """A constrained-layout figure exactly ``width_mm`` wide whose height is
    ``aspect`` times its width plus room for its legend's rows."""
    from matplotlib.figure import Figure
    width_in = check_paper_width(width_mm) / 25.4
    figure = Figure(figsize=(width_in, width_in * aspect), layout="constrained")
    figure.get_layout_engine().set(w_pad=0.02, h_pad=0.02, wspace=0.04, hspace=0.04)
    legend = _fitting_legend(figure, legend_handles, **legend_options)
    if legend is not None:
        rows = int(np.ceil(len(legend_handles) / legend._ncols))
        figure.set_size_inches(width_in, width_in * aspect + rows * PAPER_FONT * 1.7 / 72)
    return figure


def _paper_axes(axes):
    _style_axes(axes)
    axes.tick_params(labelsize=PAPER_FONT - 1)
    axes.xaxis.label.set_size(PAPER_FONT)
    axes.yaxis.label.set_size(PAPER_FONT)


def paper_placement(cohort, style, regions, atlas, bregma_vox, width_mm):
    """The placement figure for a paper: the three planes, whole and close-up;
    in one column (narrower than ``NARROW_MM``) a row per plane."""
    narrow = width_mm < NARROW_MM
    rows, columns = (3, 2) if narrow else (2, 3)
    figure = _paper_figure(width_mm, 1.45 if narrow else 0.67, _placement_key() + _legend_handles(style),
                           handlelength=1.6)
    grid = figure.subplots(rows, columns)
    tracks = cohort.tracks
    midpoints = np.array([t.bregma_um[len(t.bregma_um) // 2] for _s, t in tracks]) / 1000.0
    centre = np.median(midpoints, axis=0)
    low, high = _track_bounds(cohort)
    width = track_width(len(tracks))
    for index, plane in enumerate(("sagittal", "coronal", "horizontal")):
        fixed, across, up, (xlabel, ylabel) = PLANES[plane]
        position = _plane_position(atlas, plane, centre, bregma_vox)
        background = _placement_slice(atlas, plane, position, bregma_vox, regions) if atlas is not None else None
        for close in (0, 1):
            axes = grid[index, close] if narrow else grid[close, index]
            _paper_axes(axes)
            if background is not None:
                _draw_placement_slice(axes, background)
            count = _draw_tracks(axes, cohort, style, across, up, width, fixed, position)
            axes.set_aspect("equal")
            if close or atlas is None:
                axes.set_xlim(low[across], high[across])
                axes.set_ylim(low[up], high[up])
            else:
                for axis, setter in ((across, axes.set_xlim), (up, axes.set_ylim)):
                    span = _brain_extent(atlas, bregma_vox, axis)
                    if span is not None:
                        setter(*span)
            if plane == "sagittal":
                axes.invert_xaxis()
            axes.set_xlabel(xlabel.replace(" from Bregma", ""))
            axes.set_ylabel(ylabel.replace(" from Bregma", ""))
            title = "{}\n{} {:.2f} mm".format(plane.capitalize(), AXIS_NAMES[fixed], position)
            if close:
                title = "Close-up\n{}/{} tracks cross".format(count, len(tracks))
            axes.set_title(title, fontsize=PAPER_FONT, color=INK)
    return figure


def paper_views(cohort, style, surface, mm, width_mm):
    """The four 3D views for a paper."""
    narrow = width_mm < NARROW_MM
    figure = _paper_figure(width_mm, 1.0 if narrow else 0.85, _legend_handles(style),
                           handlelength=1.6)
    # Constrained layout does not see 3D axes' tick labels: leave them room.
    figure.get_layout_engine().set(h_pad=0.12 if narrow else 0.06, hspace=0.08)
    for index, (title, elevation, azimuth) in enumerate(VIEWS):
        axes = figure.add_subplot(2, 2, index + 1, projection="3d")
        _view_axes(axes, title, elevation, azimuth, cohort, style, surface, mm,
                   font=PAPER_FONT - 1)
    return figure


def paper_depth(cohort, style, regions, width_mm):
    """The regions along each track for a paper; track numbers are thinned
    to every few when they would not fit."""
    count = len(cohort.tracks)
    used = []
    for _session, track in cohort.tracks:
        for region, _start, _end in C.track_segments(track, regions, style.merge_layers):
            if region not in used:
                used.append(region)
    figure = _paper_figure(width_mm, 0.5, _region_handles(regions, used), handlelength=1.0)
    axes = figure.subplots()
    _paper_axes(axes)
    room_pt = width_mm / 25.4 * 72 * 0.85 / max(count, 1)
    every = max(1, int(np.ceil((PAPER_FONT - 1) * 1.4 / room_pt)))
    _depth_bars(axes, cohort, style, regions, PAPER_FONT - 1, every)
    axes.set_xlabel("Track")
    axes.set_ylabel("Depth along track (mm)")
    return figure


def _table_pages(title, header, columns, rows, notes, first_page, colours=None,
                 widths=None):
    from matplotlib.lines import Line2D
    figures = []
    chunks = [rows[i:i + TABLE_ROWS] for i in range(0, len(rows), TABLE_ROWS)] or [[]]
    widths = widths or [1.0 / len(columns)] * len(columns)
    for index, chunk in enumerate(chunks):
        figure = _figure(title + (" (continued)" if index else ""), header)
        x_positions = 0.045 + np.concatenate([[0], np.cumsum(widths)[:-1]]) * 0.91
        y = 0.86
        for x, name in zip(x_positions, columns):
            figure.text(x, y, name, fontsize=8.5, color=MUTED)
        for row_number, row in enumerate(chunk):
            y = 0.83 - row_number * 0.028
            absolute = index * TABLE_ROWS + row_number
            if colours is not None:
                colour, pattern = colours[absolute]
                x = x_positions[0]
                figure.add_artist(Line2D([x - 0.027, x - 0.005], [y + 0.004] * 2,
                                         transform=figure.transFigure, color=colour,
                                         linestyle=pattern, linewidth=1.4))
            for x, value in zip(x_positions, row):
                figure.text(x, y, str(value), fontsize=8, color=INK)
        if not chunk:
            figure.text(0.045, 0.83, "None.", fontsize=9, color=INK)
        _footer(figure, notes, first_page + index)
        figures.append(figure)
    return figures


# ----------------------------------------------------------------- tables
def contact_coverage(cohort, regions, merge_layers):
    """One animal/region row. An absent contact table leaves negative observations unknown."""
    observations = []
    all_regions = set()
    for session in cohort.included:
        paths, sites = set(), set()
        complete = True
        for track in session.tracks:
            paths.update(int(i) for i in np.unique(track.structure_id))
            sites.update(int(i) for i in np.unique(track.contact_structure_id))
            complete &= bool(len(track.contact_structure_id))
        if merge_layers:
            paths = {regions.area(i) for i in paths}
            sites = {regions.area(i) for i in sites}
        all_regions.update(paths | sites)
        observations.append((session.animal, paths, sites, complete))
    rows = []
    for region in sorted(all_regions - {0}):
        for animal in cohort.animals():
            subset = [(paths, sites, complete) for a, paths, sites, complete in observations if a == animal]
            rows.append(dict(structure_id=region, acronym=regions.label(region), animal=animal,
                             included_sessions=len(subset),
                             crossing_sessions=sum(region in paths for paths, _, _ in subset),
                             contact_sessions=sum(region in sites for _, sites, _ in subset),
                             evaluable_sessions=sum(complete or region in sites for _, sites, complete in subset)))
    return rows


def coverage_panels(rows, animals, columns):
    totals = {}
    for row in rows:
        region = row["structure_id"]
        totals[region] = totals.get(region, 0) + row["crossing_sessions"]
    ordered = sorted(totals, key=lambda r: (-totals[r], r))
    for i in range(0, max(1, len(ordered)), 14):
        for j in range(0, len(animals), columns):
            yield ordered[i:i + 14], animals[j:j + columns]


def coverage_figure(rows, ids, animals, header, page, width=None):
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.figure import Figure
    paper = width is not None
    if paper:
        figure = Figure(figsize=(width / 25.4, 1.1 + 0.20 * len(ids)), layout="constrained")
    else:
        figure = _figure("Reconstructed contact coverage", header)
        _footer(figure, ["Cells count sessions with contacts / evaluable sessions. Missing contact data leave coverage unknown.",
                         "Cross and Site total sessions across all animals. Contacts describe anatomical sites; active channels and units require acquisition data."], page)
    if not ids:
        figure.text(0.08, 0.5, "No labelled brain regions.", fontsize=8)
        return figure
    axes = figure.subplots() if paper else figure.add_axes((0.12, 0.22, 0.81, 0.55))
    lookup = {(r["structure_id"], r["animal"]): r for r in rows}
    cells = np.full((len(ids), len(animals) + 2), np.nan)
    cmap = LinearSegmentedColormap.from_list(
        "contact_fraction", ["#f1f5f4", "#106958"]).with_extremes(bad="#ffffff")
    labels = []
    for i, region in enumerate(ids):
        for j, animal in enumerate(animals):
            row = lookup[region, animal]
            hits, known = row["contact_sessions"], row["evaluable_sessions"]
            if known:
                cells[i, j] = hits / known
            label = "{}/{}".format(hits, known) if known else "?"
            axes.text(j, i, label, ha="center", va="center", fontsize=6.5 if paper else 8,
                      color="white" if cells[i, j] > 0.65 else INK)
        labels.append(row["acronym"])
        for k, column in enumerate(("crossing_sessions", "contact_sessions")):
            total = sum(r[column] for r in rows if r["structure_id"] == region)
            axes.text(len(animals) + k, i, str(total), ha="center", va="center", fontsize=7 if paper else 9)
    axes.pcolormesh(np.arange(cells.shape[1] + 1) - 0.5, np.arange(len(ids) + 1) - 0.5,
                    cells, cmap=cmap, vmin=0, vmax=1, shading="flat", zorder=0)
    axes.set_ylim(len(ids) - 0.5, -0.5)
    axes.set_xticks(range(len(animals) + 2), [a or "(unnamed)" for a in animals] + ["Cross", "Site"],
                    rotation=55, ha="right")
    axes.set_yticks(range(len(ids)), labels)
    axes.tick_params(length=0, labelsize=7 if paper else 9)
    for spine in axes.spines.values():
        spine.set_visible(False)
    axes.set_title("Sessions with reconstructed contacts / evaluable sessions", loc="left",
                   fontsize=7 if paper else 12, wrap=True)
    return figure


def inclusion_rows(cohort, excluded):
    def counts(label, sessions):
        return label, len(sessions), len({s.animal for s in sessions})
    included = cohort.included
    rows = [counts("Listed", cohort.sessions), counts("Included", included),
            counts("Included with no recorded warnings", [s for s in included if not s.warnings])]
    for warning in sorted({w for s in included for w in s.warnings}):
        rows.append(counts(warning, [s for s in included if warning in s.warnings]))
    for reason in sorted({r["status"] for r in excluded}):
        subset = [r for r in excluded if r["status"] == reason]
        rows.append(("Excluded · " + reason, len(subset), len({r["animal"] for r in subset})))
    return rows


def session_key_rows(cohort):
    rows = []
    for number, (session, track) in enumerate(cohort.tracks, start=1):
        rows.append({
            "track": number,
            "animal": session.animal,
            "session": session.session,
            "probe": session.probe,
            "shank": track.shank,
            "length_mm": round(track.length_um / 1000.0, 3),
            "samples": int(len(track.depth_um)),
            "tip_ML_mm": round(float(track.tip_um[0]) / 1000.0, 3),
            "tip_AP_mm": round(float(track.tip_um[1]) / 1000.0, 3),
            "tip_DV_mm": round(float(track.tip_um[2]) / 1000.0, 3),
            "probe_type": track.probe_type,
            "warnings": "; ".join(session.warnings),
            "project": str(session.project),
            "listed": str(session.line.path),
        })
    return rows


def coverage_rows(cohort):
    rows = []
    for session in cohort.sessions:
        if session in cohort.included:
            continue
        if session.is_problem:
            status = session.status
        elif session.selection_source == "default" and any(w.startswith(C.OUT_OF_DATE) for w in session.warnings):
            status = "out of date (default exclusion)"
        elif session.selection_source == "saved":
            status = "excluded in saved cohort"
        else:
            status = "left out by choice"
        detail = session.detail or "; ".join(session.warnings)
        rows.append({"animal": session.animal, "session": session.session,
                     "status": status, "detail": detail,
                     "listed": str(session.line.path)})
    return rows


def write_csv(path, rows, fields=None):
    fields = fields or (list(rows[0]) if rows else [])
    with open(path, "w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


# ----------------------------------------------------------------- report
@dataclass
class ReportResult:
    folder: Path
    pdf: Path
    files: list
    included: int
    listed: int
    notes: list


def _header(cohort, atlas_name):
    return "{} tracks  |  {} of {} listed sessions  |  {} animals  |  {}".format(
        len(cohort.tracks), len(cohort.included), len(cohort.sessions), len(cohort.animals()), atlas_name)


def write_report(cohort, folder, atlas=None, style=None, title=None, pages=None,
                 figure_width_mm=None):
    """Publish a complete directory on the same filesystem, never merge runs."""
    destination = Path(folder)
    if destination.is_dir():
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
        destination /= "Cohort " + stamp
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".dmap-") as temp:
        stage = Path(temp) / "report"
        for session in cohort.included:
            C.check_inputs(session.inputs)
        result = _render_report(cohort, stage, atlas, style, title, pages, figure_width_mm)
        files = [destination / path.relative_to(stage) for path in result.files]
        for session in cohort.included:
            C.check_inputs(session.inputs)
        stage.rename(destination)
    return ReportResult(destination, destination / result.pdf.name, files,
                        result.included, result.listed, result.notes)


def _render_report(cohort, folder, atlas, style, title, pages, figure_width_mm):
    """Write the report of ``cohort`` into ``folder``; a ReportResult.

    ``pages`` (names from ``PAGES``) limits the report to those pages; the
    tables (CSV) are always written. ``figure_width_mm`` writes the figure
    files (``figures/``) for a paper: exactly that wide, without title, notes
    and page number, text at ``PAPER_FONT`` points (``paper_placement``,
    ``paper_views``, ``paper_depth``).
    """
    from matplotlib.backends.backend_pdf import PdfPages
    if not cohort.tracks:
        raise ValueError("No session of the cohort has a usable track.")
    pages = tuple(PAGES if pages is None else pages)
    unknown = [name for name in pages if name not in PAGES]
    if unknown or not pages:
        raise ValueError("Pages must be among {}.".format(", ".join(PAGES)))
    paper = check_paper_width(figure_width_mm) if figure_width_mm else None
    folder = Path(folder)
    (folder / "figures").mkdir(parents=True, exist_ok=True)
    style = (style or Style()).assign(cohort)
    first = C.cohort_atlas(cohort)
    if any(not (t.source_atlas or t.atlas).same_frame(first) for _, t in cohort.tracks):
        raise ValueError("An included track has a different atlas coordinate frame.")
    regions = C.Regions(first.label_lookup)
    bregma_vox = np.asarray(first.bregma_herbs_vox, dtype=float)
    atlas_name = " ".join(part for part in (first.source_name or first.identifier,
                                            first.source_version) if part)
    header = _header(cohort, atlas_name)
    notes = ["Histology estimates, mm from the atlas's Bregma (ML right +, AP anterior +, "
             "DV dorsal +). DriftlessMap {}.".format(__version__)]
    if atlas is not None and atlas.voxel_size_um != first.voxel_size_um:
        raise ValueError("The atlas voxel size differs from the reconstruction coordinate frame.")
    if atlas is not None and first.herbs_shape \
            and tuple(atlas.labels.shape) != tuple(first.herbs_shape):
        raise ValueError("The atlas volume {} is not the reconstructions' frame {}.".format(
            atlas.labels.shape, first.herbs_shape))
    surface = brain_surface_mm(atlas, bregma_vox) \
        if atlas is not None and "views" in pages else None
    surface_mm = surface if surface is not None else (None, None)
    drawers = {
        "placement": ("01_placement", lambda page: placement_page(
            cohort, style, regions, atlas, bregma_vox, header, notes, page),
            lambda: paper_placement(cohort, style, regions, atlas, bregma_vox, paper)),
        "views": ("02_3d_views", lambda page: views_page(
            cohort, style, atlas, bregma_vox, header, notes, page, surface),
            lambda: paper_views(cohort, style, surface_mm[0], surface_mm[1], paper)),
        "depth": ("03_regions_along_tracks", lambda page: depth_page(
            cohort, style, regions, header, notes, page),
            lambda: paper_depth(cohort, style, regions, paper)),
    }
    figures, standalone = [], []
    page = 1
    cover = coverage_rows(cohort)
    coverage = contact_coverage(cohort, regions, style.merge_layers)
    if "inclusion" in pages:
        for figure in _table_pages("Cohort inclusion", header, ("Selection or warning", "Sessions", "Animals"),
                                   inclusion_rows(cohort, cover),
                                   ["Included warning categories can overlap. Each animal is counted once per row."] + notes,
                                   page, widths=(0.65, 0.15, 0.20)):
            figures.append(("inclusion", figure))
            page += 1
    if "contact_coverage" in pages:
        animals = cohort.animals()
        for index, (ids, group) in enumerate(coverage_panels(coverage, animals, 12), 1):
            figure = coverage_figure(coverage, ids, group, header, page)
            stem = "04_contact_coverage_{:02d}".format(index)
            figures.append((stem, figure))
            if paper is None:
                standalone.append((stem, figure))
            page += 1
        if paper is not None:
            columns = max(1, min(12, int((paper - 35) / 9)))
            for index, (ids, group) in enumerate(coverage_panels(coverage, animals, columns), 1):
                standalone.append(("04_contact_coverage_{:02d}".format(index),
                                   coverage_figure(coverage, ids, group, header, None, paper)))
    for name in FIGURE_PAGES:
        if name not in pages:
            continue
        stem, draw, draw_paper = drawers[name]
        figure = draw(page)
        figures.append((stem, figure))
        standalone.append((stem, draw_paper() if paper is not None else figure))
        page += 1
    summary = C.region_summary(cohort, regions, style.merge_layers)
    site_counts = {}
    for row in coverage:
        totals = site_counts.setdefault(row["structure_id"], [0, 0])
        totals[0] += row["contact_sessions"]
        totals[1] += int(row["contact_sessions"] > 0)
    crossed = {r for r, _, _, _ in summary}
    summary.extend((r, 0, 0, 0.0) for r in site_counts if r not in crossed)
    if "regions" in pages:
        region_rows = [(regions.label(r), textwrap.shorten(regions.name.get(r, ""), width=58, placeholder="…"), n, a,
                        *site_counts[r], "{:.2f}".format(length / 1000.0))
                       for r, n, a, length in summary]
        for figure in _table_pages("Regions", header,
                                   ("Region", "Name", "Track sessions", "Track animals",
                                    "Site sessions", "Site animals", "Track mm"),
                                   region_rows, ["Track counts use centreline crossings. Site counts use reconstructed contacts. Track mm sums length in the region."] + notes,
                                   page, widths=(0.08, 0.37, 0.12, 0.12, 0.12, 0.11, 0.08)):
            figures.append(("{:02d}_regions".format(page), figure))
            page += 1
    key_rows = session_key_rows(cohort)
    if "key" in pages:
        table = [("{:02d}".format(r["track"]), r["animal"], r["session"],
                  r["probe"] + (" shank {}".format(r["shank"]) if r["shank"] else ""),
                  "{:.3f}".format(r["length_mm"]), r["warnings"] or "-") for r in key_rows]
        colours = [(style.colour(s), style.line_style(s)) for s, _t in cohort.tracks]
        for figure in _table_pages("Session key", header,
                                   ("No.", "Animal", "Session", "Probe", "Length (mm)",
                                    "Warnings"),
                                   table, ["Track numbers match the region bars."] + notes,
                                   page, colours=colours,
                                   widths=(0.06, 0.12, 0.14, 0.24, 0.1, 0.34)):
            figures.append(("{:02d}_session_key".format(page), figure))
            page += 1
    if "left_out" in pages:
        for figure in _table_pages("Sessions left out", header,
                                   ("Animal", "Session", "Status", "Detail"),
                                   [(r["animal"], r["session"], r["status"], r["detail"][:70])
                                    for r in cover],
                                   ["No placement is inferred for a session left out. Full "
                                    "paths are in coverage.csv."] + notes, page,
                                   widths=(0.12, 0.16, 0.18, 0.54)):
            figures.append(("{:02d}_left_out".format(page), figure))
            page += 1

    pdf_path = folder / "cohort_report.pdf"
    files = [pdf_path]
    metadata = {"Title": title or "DriftlessMap cohort report",
                "Creator": "DriftlessMap {}".format(__version__)}
    from matplotlib import rc_context
    with rc_context({"pdf.fonttype": 42, "svg.fonttype": "none"}):
        with PdfPages(pdf_path, metadata=metadata) as pdf:
            for _name, figure in figures:
                pdf.savefig(figure)
        for name, figure in standalone:
            for suffix in ("svg", "pdf"):
                path = folder / "figures" / "{}.{}".format(name, suffix)
                figure.savefig(path)
                files.append(path)

    write_csv(folder / "session_key.csv", key_rows)
    write_csv(folder / "coverage.csv", cover,
              ["animal", "session", "status", "detail", "listed"])
    write_csv(folder / "contact_coverage.csv", coverage,
              ["structure_id", "acronym", "animal", "included_sessions", "crossing_sessions",
               "contact_sessions", "evaluable_sessions"])
    write_csv(folder / "region_summary.csv",
              [{"structure_id": r, "acronym": regions.label(r),
                "name": regions.name.get(r, ""), "sessions": n, "animals": a,
                "track_length_mm": round(length / 1000.0, 4),
                "contact_sessions": site_counts[r][0], "contact_animals": site_counts[r][1]}
               for r, n, a, length in summary],
              ["structure_id", "acronym", "name", "sessions", "animals", "track_length_mm",
               "contact_sessions", "contact_animals"])
    segment_rows, point_rows = [], []
    for number, (session, track) in enumerate(cohort.tracks, start=1):
        for region, start, end in C.track_segments(track, regions, style.merge_layers):
            segment_rows.append({"track": number, "animal": session.animal,
                                 "session": session.session, "probe": session.probe,
                                 "shank": track.shank, "structure_id": region,
                                 "acronym": regions.label(region),
                                 "start_mm": round(start / 1000.0, 4),
                                 "end_mm": round(end / 1000.0, 4)})
        for sample in range(len(track.depth_um)):
            point_rows.append({
                "track": number, "sample": sample,
                "depth_from_insertion_um": round(float(track.depth_um[sample]), 3),
                "ML_um": round(float(track.bregma_um[sample, 0]), 3),
                "AP_um": round(float(track.bregma_um[sample, 1]), 3),
                "DV_um": round(float(track.bregma_um[sample, 2]), 3),
                "atlas_ML_vox": round(float(track.herbs_vox[sample, 0]), 3),
                "atlas_AP_vox": round(float(track.herbs_vox[sample, 1]), 3),
                "atlas_DV_vox": round(float(track.herbs_vox[sample, 2]), 3),
                "structure_id": int(track.structure_id[sample]),
                "acronym": regions.label(track.structure_id[sample])})
    write_csv(folder / "track_regions.csv", segment_rows,
              ["track", "animal", "session", "probe", "shank", "structure_id", "acronym",
               "start_mm", "end_mm"])
    write_csv(folder / "track_points.csv", point_rows,
              ["track", "sample", "depth_from_insertion_um", "ML_um", "AP_um", "DV_um",
               "atlas_ML_vox", "atlas_AP_vox", "atlas_DV_vox", "structure_id", "acronym"])
    write_csv(folder / "contacts.csv", contact_rows(cohort, regions), CONTACT_FIELDS)
    for name in ("session_key.csv", "coverage.csv", "region_summary.csv", "contact_coverage.csv",
                 "track_regions.csv", "track_points.csv", "contacts.csv"):
        files.append(folder / name)
    record = {
        "outputs_sha256": {p.relative_to(folder).as_posix(): sha256_file(p) for p in files},
        "software": {"name": "DriftlessMap", "version": __version__},
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "list": str(cohort.source) if cohort.source else None,
        "atlas": {"name": atlas_name, "identifier": first.identifier,
                  "voxel_size_um": first.voxel_size_um,
                  "reference_sha256": first.reference_sha256,
                  "volume_folder": atlas.folder if atlas is not None else None},
        "settings": {"colour_by": style.colour_by, "merge_layers": style.merge_layers,
                     "pages": list(pages), "figure_width_mm": figure_width_mm},
        "tracks": len(cohort.tracks),
        "sessions": [{
            "listed": str(s.line.path), "animal": s.animal, "session": s.session,
            "project": str(s.project) if s.project else None,
            **_source_record(s),
            "probe": s.probe, "status": s.status, "warnings": s.warnings,
            "included": s in cohort.included, "selection_source": s.selection_source, "detail": s.detail,
            "saved_with": s.software} for s in cohort.sessions],
    }
    # A separate allowlist avoids leaking paths in error details and labels.
    share = {k: record[k] for k in ("software", "created_at", "settings", "tracks", "outputs_sha256")}
    share["atlas_sha256"] = first.reference_sha256
    share["sessions"] = [
        {"row": i, "included": s in cohort.included, "status": s.status,
         "reconstruction_digest": s.reconstruction_digest}
        for i, s in enumerate(cohort.sessions, 1)]
    shared_path = folder / "cohort_share.json"
    shared_path.write_text(json.dumps(share, indent=2), encoding="utf-8")
    files.append(shared_path)
    json_path = folder / "cohort_report.json"
    json_path.write_text(json.dumps(record, indent=2), encoding="utf-8")
    files.append(json_path)
    return ReportResult(folder, pdf_path, files, len(cohort.included),
                        len(cohort.sessions), [])


CONTACT_FIELDS = ["track", "animal", "session", "probe", "shank", "site_index",
                  "distance_from_tip_um", "depth_from_insertion_um", "lateral_um",
                  "ML_um", "AP_um", "DV_um", "structure_id", "acronym"]


def contact_rows(cohort, regions):
    """Every contact of every included track, deepest first per track: the
    reconstruction's site index, distance up from the tip, offset across
    the probe, Bregma um and region (as the probe's own contacts export)."""
    rows = []
    for number, (session, track) in enumerate(cohort.tracks, start=1):
        count = len(track.contact_depth_um)
        if len(track.contact_site) != count:
            continue
        order = np.lexsort((track.contact_site, track.contact_tip_um))
        for index in order:
            rows.append({
                "track": number, "animal": session.animal, "session": session.session,
                "probe": session.probe, "shank": track.shank,
                "site_index": int(track.contact_site[index]),
                "distance_from_tip_um": round(float(track.contact_tip_um[index]), 3),
                "depth_from_insertion_um": round(float(track.contact_depth_um[index]), 3),
                "lateral_um": round(float(track.contact_lateral_um[index]), 3),
                "ML_um": round(float(track.contact_bregma_um[index, 0]), 3),
                "AP_um": round(float(track.contact_bregma_um[index, 1]), 3),
                "DV_um": round(float(track.contact_bregma_um[index, 2]), 3),
                "structure_id": int(track.contact_structure_id[index]),
                "acronym": regions.label(track.contact_structure_id[index])})
    return rows


def _source_record(session):
    stamp = session.inputs.get(session.project)
    return {
        "project_size_bytes": stamp[0] if stamp else None,
        "project_mtime": datetime.fromtimestamp(stamp[1] / 1e9, timezone.utc).isoformat()
        if stamp else None,
        "reconstruction_digest": session.reconstruction_digest,
        "inputs": [{"path": str(path), "size_bytes": value[0] if value else None,
                    "mtime_ns": value[1] if value else None}
                   for path, value in session.inputs.items()],
    }
