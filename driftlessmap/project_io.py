"""GUI-free helpers for assembling and restoring DriftlessMap projects."""

import json
import os
import re

import numpy as np

from .provenance import describe_atlas_path, describe_path

from .image_reader import MAX_CHANNELS

# Cell counts: index 0 counts manual cells, index k counts cells found on
# channel k.
CELL_COUNT_SLOTS = MAX_CHANNELS + 1

# Project payload schema. 3 adds the registration-input recipe; projects with
# schema 1 or 2 are read with Legacy registration input.
PROJECT_SCHEMA_VERSION = 4


def protected_project_reason(path, payload):
    """Opening a document must not silently convert the original on Save."""
    if not str(path).lower().endswith(".dmap"):
        return "legacy project"
    if payload.get("portable_sources") or payload.get("portable"):
        return "portable project"
    if int(payload.get("project_schema_version", 1)) < PROJECT_SCHEMA_VERSION:
        return "older project"
    return ""


def same_destination(first, second):
    try:
        return os.path.samefile(first, second)
    except OSError:
        return os.path.normcase(os.path.realpath(first)) == os.path.normcase(os.path.realpath(second))


def prefingerprint_inputs(atlas_path, histology_path):
    """Warm the provenance checksum cache for the inputs a save will link."""
    for path, describe in (
        (atlas_path, describe_atlas_path),
        (histology_path, describe_path),
    ):
        if not path or not os.path.exists(path):
            continue
        try:
            describe(path)
        except (OSError, ValueError):
            # The provenance step reports the problem on the GUI thread.
            pass


def object_file_names(names):
    """Return unique, filesystem-safe file stems for object names."""
    stems = []
    used = set()
    for name in names:
        stem = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "_", str(name)).strip(" .")
        stem = stem or "object"
        candidate = stem
        counter = 2
        while candidate.lower() in used:
            candidate = "{} ({})".format(stem, counter)
            counter += 1
        used.add(candidate.lower())
        stems.append(candidate)
    return stems


def default_working_img_data():
    return {
        "img-overlay": None,
        "img-mask": None,
        "img-probe": [],
        "img-cells": [],
        "img-contour": [],
        "img-virus": None,
        "img-drawing": [],
        "img-blob": [],
        "cell_count": [0] * CELL_COUNT_SLOTS,
        "cell_size": [],
        "cell_symbol": [],
        "cell_layer_index": [],
        "lasso_path": [],
        "ruler_path": [],
    }


def default_working_atlas_data():
    return {
        "atlas-overlay": None,
        "atlas-mask": None,
        "atlas-probe": [],
        "atlas-cells": [],
        "atlas-contour": [],
        "atlas-virus": [],
        "atlas-drawing": [],
        "cell_count": [0] * CELL_COUNT_SLOTS,
        "cell_size": [],
        "cell_symbol": [],
        "cell_layer_index": [],
        "lasso_path": [],
        "ruler_path": [],
    }


def with_defaults(defaults, saved):
    """Overlay saved working data on defaults, keeping only known keys."""
    merged = dict(defaults)
    if isinstance(saved, dict):
        for key in defaults:
            if key in saved:
                merged[key] = saved[key]
    merged["cell_count"] = padded_cell_count(merged.get("cell_count"))
    return merged


def layer_points(data):
    """Point-layer display data as an (n, 2) float array.

    A layer can be saved while its tool has placed nothing yet (for example a
    pencil click without a stroke), which older versions stored as
    ``[None, None]``; such data is read as an empty layer.
    """
    try:
        points = np.asarray(data, dtype=float)
    except (TypeError, ValueError):
        return np.zeros((0, 2))
    if points.ndim != 2 or points.shape[1] != 2:
        return np.zeros((0, 2))
    return points


def plot_points(xy):
    """``PlotDataItem.getData()`` / ``ScatterPlotItem.getData()`` as a list of [x, y]."""
    x, y = xy if xy is not None else (None, None)
    if x is None or y is None:
        return []
    return list(layer_points(np.asarray([x, y], dtype=float).T))


# Where the user left off in the interface (step, view, selection, a drawing
# in progress). Plain JSON values only, bounded so a damaged file cannot
# carry anything large; anything else is dropped and the project still opens.
INTERFACE_STATE_LIMIT = 200_000


def clean_interface_state(state):
    """``state`` as plain JSON values, or {} when it is absent or unusable."""
    def plain(value):
        if isinstance(value, np.ndarray):
            return plain(value.tolist())
        if isinstance(value, np.generic):
            return value.item()
        if isinstance(value, dict):
            return {str(k): plain(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [plain(v) for v in value]
        if value is None or isinstance(value, (bool, int, float, str)):
            return value
        raise TypeError(type(value).__name__)

    if not isinstance(state, dict):
        return {}
    try:
        state = plain(state)
        if len(json.dumps(state, allow_nan=False)) > INTERFACE_STATE_LIMIT:
            return {}
    except (TypeError, ValueError):
        return {}
    return state


def padded_cell_count(cell_count):
    """Cell counts with CELL_COUNT_SLOTS entries.

    Projects before 2.0 stored five entries; shorter lists are padded with
    zeros, and anything invalid is reset.
    """
    if not isinstance(cell_count, (list, tuple)) or len(cell_count) > CELL_COUNT_SLOTS:
        return [0] * CELL_COUNT_SLOTS
    try:
        counts = [int(value) for value in cell_count]
    except (TypeError, ValueError):
        return [0] * CELL_COUNT_SLOTS
    return counts + [0] * (CELL_COUNT_SLOTS - len(counts))
