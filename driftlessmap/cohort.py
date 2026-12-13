"""Cohorts: built probes gathered from many projects, for one combined report.

GUI-free. A cohort is a list of sessions, each a project file (or a folder
holding one) and the probe of that project recorded in the session. Projects
are read, never changed: only the fields a cohort needs are decoded
(``persistence.load_driftlessmap_file(keys=...)``), so a project's rasters
are not read.

Each session gets a status. A *problem* keeps it out of the cohort (the file
is missing, it has no built probe, the probe cannot be chosen, its atlas
differs, ...); a *warning* (not reviewed, out of date, origin not recorded)
is shown and the user decides. Nothing is inferred: a session without a
usable reconstruction is reported, never filled in from another one.

A session with no project but probe CSVs that DriftlessMap exported
(``<name>_trajectory.csv`` with its ``_track`` and ``_contacts`` files) is
read from those (:func:`read_exports`), with the warning ``FROM_EXPORT``:
the coordinates are the exported reconstruction's own, but its mapping and
review cannot be checked and its atlas only by frame (voxel size, Bregma).

Coordinates are the reconstruction's own: ``bregma_um`` (ML right +, AP
anterior +, DV dorsal +, from the atlas's Bregma) and ``herbs_vox`` (the
processed atlas volume's voxel indexes, axes ML, AP, DV with ventral at 0).
"""

import csv
import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Optional

import numpy as np

from .state_digest import state_digest
from .export_workflow import BULK_MANIFEST
from .mapping_records import (
    NOT_RECORDED, OTHER_SECTION, REGISTRATION_CHANGED, REMAPPED, UNVERIFIED,
    MappingLedger, valid_derivation,
)
from .persistence import load_driftlessmap_file, save_driftlessmap_file

PROJECT_SUFFIXES = (".dmap", ".herbs")
# Fields of a project a cohort reads.
PROJECT_FIELDS = ("object_data", "mapping_records", "section_id", "sections",
                  "software", "saved_at", "project_schema_version",
                  "atlas_provenance", "registration_review", "active_registration")
# Folder names that only group a session's files (not animal names).
HISTOLOGY_FOLDERS = ("analizedHistology", "analyzedHistology", "anatomy",
                     "histology", "driftlessmap")
# Folders that hold copies written by Export all results.
EXPORT_FOLDER = re.compile(r"^DriftlessMap results\b")
PROBE_SEPARATOR = " :: "
TRAJECTORY_SUFFIX = "_trajectory.csv"

# Problems: the session is left out of the cohort.
FILE_MISSING = "file missing"
NO_PROJECT = "no project found"
UNREADABLE = "cannot be read"
NO_PROBE = "no built probe"
CHOOSE_PROBE = "choose a probe"
PROBE_NOT_FOUND = "probe not in project"
NO_TRACK = "no track data"
DIFFERENT_ATLAS = "different atlas"
PROBLEMS = (FILE_MISSING, NO_PROJECT, UNREADABLE, NO_PROBE, CHOOSE_PROBE,
            PROBE_NOT_FOUND, NO_TRACK, DIFFERENT_ATLAS)
# Warnings: shown, the user decides.
OUT_OF_DATE = "out of date"
NOT_REVIEWED = "registration not reviewed"
ORIGIN_NOT_RECORDED = "source mapping history not recorded"
NOT_VERIFIED = "not verified"
ATLAS_NOT_VERIFIED = "atlas not verified"
FROM_EXPORT = "from exported CSVs (no project)"
INCLUDED = "included"

ANIMAL_NAME = re.compile(r"^[A-Za-z]{1,8}[-_ ]?\d+[A-Za-z]?$")
GENERIC_FOLDERS = {"data", "ephys sessions", "sessions", "ephys", "raw histology",
                   "rawhistology", "histology"} | {name.lower() for name in HISTOLOGY_FOLDERS}


# ----------------------------------------------------------------- the list
@dataclass(frozen=True)
class ListLine:
    """One session of a session list: a path and, optionally, its probe."""
    text: str
    path: Path
    probe: Optional[str] = None
    line_number: int = 0
    project: Optional[Path] = None


def _unquote(text):
    text = text.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        return text[1:-1].strip()
    return text


WINDOWS_DRIVE = re.compile(r"^[A-Za-z]:[\\/]")
MOUNT_PARENTS = ("/Volumes", "/mnt", "/media")


def _looks_windows(text):
    return bool(WINDOWS_DRIVE.match(text)) or text.startswith("\\\\") or (
        "\\" in text and "/" not in text)


def path_tail(text):
    """The parts of a path below its drive, share or mount point.

    ``Y:\\Data\\IM-1``, ``\\\\nas\\esther\\Data\\IM-1`` and
    ``/Volumes/esther/Data/IM-1`` all give ``("Data", "IM-1")``; a path with
    no such root gives its parts after ``/``.
    """
    if _looks_windows(text):
        windows = PureWindowsPath(text)
        # Below the drive or \\server\share\ (a relative path keeps every part).
        return tuple(windows.parts[1:] if windows.anchor else windows.parts)
    parts = PurePosixPath(text).parts
    if len(parts) > 2 and parts[0] == "/" and "/" + parts[1] in MOUNT_PARENTS:
        # /Volumes/<volume>/..., /mnt/<volume>/..., /media/<user>/<volume>/...
        return tuple(parts[4:] if parts[1] == "media" else parts[3:])
    return tuple(parts[1:]) if parts and parts[0] == "/" else tuple(parts)


def mounted_roots():
    """Where shared drives appear on this computer: mounted volumes on macOS
    and Linux, drive letters on Windows."""
    roots = []
    if os.name == "nt":
        for letter in "CDEFGHIJKLMNOPQRSTUVWXYZ":
            root = Path("{}:\\".format(letter))
            if root.exists():
                roots.append(root)
        return roots
    for parent in MOUNT_PARENTS:
        for child in _children(Path(parent)):
            roots.extend(_children(child) if parent == "/media" else [child])
    return roots


def _children(folder):
    try:
        return sorted(p for p in folder.iterdir() if p.is_dir())
    except OSError:
        return []


def locate(text, base_dir=None, roots=None):
    """The path a listed line names on this computer.

    A path written on another system (``Y:\\Data\\...`` on a Mac,
    ``/Volumes/esther/Data/...`` on Windows) is looked for below each of
    ``roots`` (default: :func:`mounted_roots`) by its parts below the drive
    or mount point; the first that exists is used. When none exists the
    path is returned as written, separators made native, so the session is
    reported missing under its own name.
    """
    text = os.path.expanduser(text)
    native = text.replace("\\", "/") if os.name != "nt" and _looks_windows(text) else text
    path = Path(native)
    if not path.is_absolute() and not WINDOWS_DRIVE.match(text) \
            and not text.startswith("\\\\") and base_dir is not None:
        path = Path(base_dir) / path
    if path.exists():
        return path
    tail = path_tail(text)
    if tail:
        for root in (mounted_roots() if roots is None else list(roots)):
            candidate = Path(root).joinpath(*tail)
            if candidate.exists():
                return candidate
    return path


def parse_session_list(text, base_dir=None, roots=None):
    """The sessions of a session list's text.

    One session per line: a project file or a session folder, optionally
    followed by ``" :: "`` and the probe's name. Blank lines and ``#``
    comments are ignored; quotes, a UTF-8 BOM and paths relative to
    ``base_dir`` work; a session listed twice is kept once. Paths written
    on another system are found on this one (:func:`locate`).
    """
    base = Path(base_dir) if base_dir is not None else None
    lines, seen = [], set()
    for number, raw in enumerate(text.lstrip("﻿").splitlines(), start=1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        probe = None
        if PROBE_SEPARATOR in stripped:
            stripped, probe = stripped.split(PROBE_SEPARATOR, 1)
            probe = _unquote(probe) or None
        path = locate(_unquote(stripped), base, roots)
        key = (os.path.normcase(os.path.normpath(str(path))), probe)
        if key in seen:
            continue
        seen.add(key)
        lines.append(ListLine(raw.strip(), path, probe, number))
    return lines


def read_session_list(path, roots=None):
    path = Path(path)
    with open(path, encoding="utf-8-sig") as stream:
        return parse_session_list(stream.read(), path.parent, roots)


# --------------------------------------------------------- finding projects
FOLDER_CACHE_VERSION = 2
LISTERS = 16      # folders listed at once: each listing on a network share waits


def _relevant(name):
    return (name == BULK_MANIFEST or Path(name).suffix.lower() in PROJECT_SUFFIXES
            or name.endswith(TRAJECTORY_SUFFIX))


class FolderCache:
    """What a session search found in each folder, kept between runs.

    A folder's modification time changes whenever an entry is added,
    removed or renamed directly inside it, so a folder whose time is the
    one recorded is not listed again: a second search of a session costs
    one ``stat`` per folder, all sent at once, instead of a listing each
    (about 50 ms apiece on the lab share). Only folder names and the names
    of project and exported-probe files are kept, as JSON.
    """

    def __init__(self, path=None):
        self.path = Path(path) if path else None
        self.folders = {}
        self.changed = False
        if self.path is not None:
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                data = None
            if isinstance(data, dict) and data.get("version") == FOLDER_CACHE_VERSION \
                    and isinstance(data.get("folders"), dict):
                self.folders = data["folders"]

    @classmethod
    def default(cls):
        from .user_settings import user_config_directory
        return cls(user_config_directory() / "cohort_folders.json")

    def lookup(self, folder, mtime_ns):
        entry = self.folders.get(os.path.normcase(str(folder)))
        if isinstance(entry, dict) and entry.get("mtime_ns") == mtime_ns:
            return entry.get("dirs") or [], entry.get("files") or []
        return None

    def store(self, folder, mtime_ns, dirs, files):
        self.folders[os.path.normcase(str(folder))] = {
            "mtime_ns": mtime_ns, "dirs": dirs, "files": [f for f in files if _relevant(f)]}
        self.changed = True

    def save(self):
        if self.path is None or not self.changed:
            return
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix(".tmp")
            temporary.write_text(json.dumps({"version": FOLDER_CACHE_VERSION,
                                             "folders": self.folders}), encoding="utf-8")
            os.replace(temporary, self.path)
            self.changed = False
        except OSError:
            pass       # a cache: the next search lists the folders again


def _list(folder, cache=None):
    """(sub-folder names, file names) of a folder, sorted; ([], []) if unreadable."""
    mtime = None
    if cache is not None:
        try:
            mtime = os.stat(folder).st_mtime_ns
        except OSError:
            return [], []
        found = cache.lookup(folder, mtime)
        if found is not None:
            return found
    dirs, files = [], []
    try:
        entries = sorted(os.scandir(folder), key=lambda entry: entry.name.lower())
    except OSError:
        return [], []
    for entry in entries:
        if entry.name.startswith("."):
            continue
        try:
            if entry.is_dir(follow_symlinks=False):
                dirs.append(entry.name)
            elif entry.is_file():
                files.append(entry.name)
        except OSError:
            continue
    if cache is not None:
        cache.store(folder, mtime, dirs, files)
    return dirs, files


_LISTER = None


def _lister():
    global _LISTER
    if _LISTER is None:
        from concurrent.futures import ThreadPoolExecutor
        _LISTER = ThreadPoolExecutor(max_workers=LISTERS, thread_name_prefix="cohort-list")
    return _LISTER


def _walk(folder, cache=None):
    """(directory, file names, inside an export folder) below ``folder``,
    shallowest first; hidden folders are skipped, links not followed. Each
    depth's folders are listed at once (``LISTERS``); with a ``cache`` only
    file names it keeps (projects, exported probes) are reported."""
    level = [(Path(folder), False)]
    while level:
        listings = list(_lister().map(lambda item: _list(item[0], cache), level))
        following = []
        for (current, exported), (dirs, files) in zip(level, listings):
            # Older named exports had a timestamp and a project copy or result folders.
            named = re.fullmatch(r"(.+) results [0-9-]{10} [0-9]{4}(?: [(][0-9]+[)])?", current.name)
            exported = exported or BULK_MANIFEST in files or bool(
                named and (named[1] + ".dmap" in files or set(dirs) & {"probes", "sections", "objects"}))
            yield current, files, exported
            following.extend((current / name, exported or bool(EXPORT_FOLDER.match(name)))
                             for name in dirs)
        level = following


def scan_session(path, cache=None, *, copies_out=None):
    """(project files, exported probe names, exported trajectory CSVs) of a
    listed path, from one search of its folder (see :func:`find_projects`,
    :func:`exported_probe_names`). Export all results folders are not
    searched for CSVs: they hold every probe of a project."""
    path = Path(path)
    if path.is_file():
        exports = _exports_in(path.parent)
        return [path], _names_of(exports), exports
    if not path.is_dir():
        return [], [], []
    found, copies, exports = [], [], []
    for folder, files, exported in _walk(path, cache):
        for name in files:
            if Path(name).suffix.lower() in PROJECT_SUFFIXES:
                (copies if exported else found).append(folder / name)
            elif name.endswith(TRAJECTORY_SUFFIX) and not exported:
                exports.append(folder / name)
    if copies_out is not None:
        copies_out.update(copies)
    return _unique(found + copies), _names_of(exports), exports


def _exports_in(folder):
    try:
        return sorted(Path(folder) / name for name in os.listdir(folder)
                      if name.endswith(TRAJECTORY_SUFFIX))
    except OSError:
        return []


def _names_of(exports):
    names = []
    for path in exports:
        probe = _exported_name(path)
        probe = probe_and_shank(probe)[0] if probe else probe
        if probe and probe not in names:
            names.append(probe)
    return names


def find_projects(path):
    """Every project file of a listed path, most likely first.

    A file is itself. A folder is searched completely: projects nearer the
    listed folder come first, and copies that Export all results wrote
    (``DriftlessMap results ...`` folders) after all others.
    """
    return scan_session(path)[0]


def _unique(found):
    unique, seen = [], set()
    for item in found:
        key = os.path.normcase(str(item.resolve()))
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


def _exported_name(csv_path):
    try:
        with open(csv_path, newline="", encoding="utf-8-sig") as stream:
            row = next(csv.DictReader(stream), None)
    except (OSError, UnicodeDecodeError, csv.Error):
        return None
    return (row or {}).get("probe_name") or None


def exported_probe_names(path, recursive=True):
    """Names of probes whose CSVs were exported into a session's folder.

    DriftlessMap probe exports (``<name>_trajectory.csv``) name their probe
    in the ``probe_name`` column; these say which probe of a project with
    several the session recorded with. The whole folder is searched except
    Export all results folders, which hold every probe of a project.
    """
    path = Path(path)
    folder = path if path.is_dir() else path.parent
    names = []
    for current, files, exported in _walk(folder):
        if exported:
            continue
        for name in files:
            if name.endswith(TRAJECTORY_SUFFIX):
                probe = _exported_name(current / name)
                probe = probe_and_shank(probe)[0] if probe else probe
                if probe and probe not in names:
                    names.append(probe)
        if not recursive:
            break
    return names


def guess_labels(path):
    """(animal, session) named by a listed path, for the user to correct."""
    path = Path(path)
    if path.suffix.lower() in PROJECT_SUFFIXES:
        session = path.stem
        start = path.parent
    else:
        session = path.name
        start = path.parent
    animal = ""
    for parent in [start, *start.parents]:
        name = parent.name
        if name.lower() in GENERIC_FOLDERS or not name:
            continue
        if ANIMAL_NAME.match(name):
            animal = name
            break
    if not animal:
        for parent in [start, *start.parents]:
            if parent.name and parent.name.lower() not in GENERIC_FOLDERS:
                animal = parent.name
                break
    return animal, session


# ------------------------------------------------------------ probe tracks
@dataclass
class AtlasInfo:
    """The atlas a reconstruction was made in, as the reconstruction records it."""
    identifier: str
    voxel_size_um: float
    herbs_shape: tuple
    bregma_herbs_vox: np.ndarray
    reference: dict
    label_lookup: dict
    source_name: str = ""
    source_version: str = ""

    @property
    def reference_sha256(self):
        return (self.reference or {}).get("sha256")

    @property
    def complete(self):
        """Whether it records the volume's shape and the region names
        (exported CSVs record neither)."""
        return bool(self.herbs_shape) and "parent" in (self.label_lookup or {})

    def same_frame(self, other):
        """Same voxel size, Bregma and (when both record it) volume shape."""
        if self.voxel_size_um != other.voxel_size_um:
            return False
        if self.herbs_shape and other.herbs_shape \
                and tuple(self.herbs_shape) != tuple(other.herbs_shape):
            return False
        return bool(np.allclose(self.bregma_herbs_vox, other.bregma_herbs_vox,
                                rtol=0, atol=1e-6))


@dataclass
class Track:
    """One reconstructed shank: its labelled centreline and contacts."""
    name: str
    shank: int
    bregma_um: np.ndarray        # (N, 3) ML right, AP anterior, DV dorsal
    herbs_vox: np.ndarray        # (N, 3) atlas volume voxels
    depth_um: np.ndarray         # (N,) along the probe from the insertion
    structure_id: np.ndarray     # (N,)
    contact_depth_um: np.ndarray
    contact_structure_id: np.ndarray
    length_um: float
    probe_type: str
    atlas: AtlasInfo
    # Per contact (same order as contact_depth_um): the probe's site index,
    # distance up from the tip, offset across the probe and Bregma um.
    contact_site: np.ndarray = field(default_factory=lambda: np.zeros(0, np.int64))
    contact_tip_um: np.ndarray = field(default_factory=lambda: np.zeros(0))
    contact_lateral_um: np.ndarray = field(default_factory=lambda: np.zeros(0))
    contact_bregma_um: np.ndarray = field(default_factory=lambda: np.zeros((0, 3)))

    source_atlas: Optional[AtlasInfo] = None  # before borrowing the cohort region tree

    @property
    def insertion_um(self):
        return self.bregma_um[0]

    @property
    def tip_um(self):
        return self.bregma_um[-1]


def _matching_reference(provenance, atlas, voxel):
    """The project's atlas reference when its atlas has the reconstruction's
    voxel size and shape, else None."""
    if not isinstance(provenance, dict) or not isinstance(provenance.get("reference"), dict):
        return None
    try:
        same_voxel = float(provenance.get("voxel_size_um")) == voxel
        shape = provenance.get("driftlessmap_shape_vox")
        # The project records the display volume's axis order, the
        # reconstruction DriftlessMap's (ML, AP, DV): compare the sizes.
        same_shape = shape is None or sorted(int(v) for v in shape) == sorted(
            int(v) for v in atlas.get("herbs_shape_vox", ()))
    except (TypeError, ValueError):
        return None
    return provenance["reference"] if same_voxel and same_shape else None


SHANK = re.compile(r"^(?P<probe>.+?) shank (?P<shank>\d+)$")


def probe_and_shank(object_name):
    group = str(object_name).split("-")[0].strip()
    match = SHANK.match(group)
    return (match.group("probe"), int(match.group("shank"))) if match else (group, 0)


def _array(values, dtype=float):
    return np.asarray(values, dtype=dtype)


def track_from_object(name, data, project_reference=None):
    """The Track of a merged probe object; ValueError when it has none.

    Probes built before reconstructions recorded the atlas checksum take the
    project's (``project_reference``), the atlas the project was saved with;
    the reconstruction's voxel size, shape and Bregma must still agree."""
    reconstruction = data.get("reconstruction") if isinstance(data, dict) else None
    if not isinstance(reconstruction, dict):
        raise ValueError("built before reconstruction data was recorded; build it again")
    coordinates = reconstruction.get("coordinates") or {}
    track = coordinates.get("track")
    if not isinstance(track, dict) or int(track.get("count", 0)) < 2:
        raise ValueError("it has no labelled centreline; build it again")
    atlas = reconstruction.get("atlas") or {}
    voxel = float(atlas["voxel_size_um"])
    bregma_um = _array(track["bregma_um"]).reshape(-1, 3)
    herbs_vox = _array(track["herbs_vox"]).reshape(-1, 3)
    depth = _array(track["axial_depth_from_insertion_um"]).ravel()
    ids = _array(track["structure_id"], np.int64).ravel()
    count = int(track["count"])
    if not (len(bregma_um) == len(herbs_vox) == len(depth) == len(ids) == count):
        raise ValueError("its track arrays have different lengths")
    if not (np.all(np.isfinite(bregma_um)) and np.all(np.isfinite(depth))):
        raise ValueError("its track has non-finite coordinates")
    if np.any(np.diff(depth) < 0):
        raise ValueError("its track samples are not ordered from the insertion")
    contacts = coordinates.get("contacts") or {}
    contact_depth = _array(contacts.get(
        "axial_depth_from_insertion_um", contacts.get("distance_from_insertion_um", []))).ravel()
    contact_ids = _array(contacts.get("structure_id", []), np.int64).ravel()
    count = len(contact_depth)
    sites = _array(contacts.get("site_index", []), np.int64).ravel()
    tip = _array(contacts.get("axial_distance_up_from_tip_um",
                              contacts.get("distance_from_tip_um", []))).ravel()
    local = _array(contacts.get("probe_local_um", np.zeros((0, 3)))).reshape(-1, 3)
    contact_bregma = _array(contacts.get("bregma_um", np.zeros((0, 3)))).reshape(-1, 3)
    if len(contact_ids) != count:
        contact_depth, contact_ids, count = np.zeros(0), np.zeros(0, np.int64), 0
    if not (len(sites) == len(tip) == len(local) == len(contact_bregma) == count):
        sites, tip, local, contact_bregma = (np.zeros(0, np.int64), np.zeros(0),
                                             np.zeros((0, 3)), np.zeros((0, 3)))
    settings = (reconstruction.get("probe") or {}).get("settings") or {}
    info = AtlasInfo(
        identifier=str(atlas.get("identifier") or atlas.get("source_name") or "atlas"),
        voxel_size_um=voxel,
        herbs_shape=tuple(int(v) for v in atlas.get("herbs_shape_vox", ())),
        bregma_herbs_vox=_array(atlas.get("bregma_herbs_vox", (np.nan,) * 3)),
        reference=atlas.get("content_reference") or _matching_reference(
            project_reference, atlas, voxel) or {},
        label_lookup=atlas.get("label_lookup") or {},
        source_name=str(atlas.get("source_name") or ""),
        source_version=str(atlas.get("source_version") or ""),
    )
    probe, shank = probe_and_shank(name)
    length = data.get("probe_length")
    return Track(
        name=str(name), shank=shank, bregma_um=bregma_um, herbs_vox=herbs_vox,
        depth_um=depth, structure_id=ids, contact_depth_um=contact_depth,
        contact_structure_id=contact_ids,
        length_um=float(length) if length is not None else float(depth[-1] - depth[0]),
        probe_type=str(settings.get("probe_type_name") or data.get("probe_type_name") or ""),
        atlas=info, contact_site=sites, contact_tip_um=tip, contact_lateral_um=local[:, 1],
        contact_bregma_um=contact_bregma)


# ----------------------------------------------------------------- projects
@dataclass
class ProjectProbe:
    """A built probe of a project: its shanks' tracks, or why there are none."""
    name: str
    tracks: list = field(default_factory=list)
    problem: str = ""
    status: str = ""          # mapping status (mapping_records)
    review: str = ""          # review state of the registration it was mapped from
    inputs: dict = field(default_factory=dict)
    exports: list = field(default_factory=list)   # trajectory CSVs it was read from


@dataclass
class ProjectSummary:
    path: Path
    probes: dict = field(default_factory=dict)
    software: str = ""
    saved_at: str = ""
    error: str = ""
    exported: bool = False    # read from exported CSVs, not a project

    @property
    def probe_names(self):
        return list(self.probes)


MAPPING_PRIORITY = ("", UNVERIFIED, NOT_RECORDED, REMAPPED, REGISTRATION_CHANGED)


def _mapping_status(entries, ledger, section_id, stored, active=None):
    """Compare each mapped unit with the fingerprint saved for its section."""
    if not entries:
        return NOT_RECORDED
    found = set()
    for unit_id, revision in entries:
        record = ledger.by_unit(unit_id)
        if record is None:
            found.add(NOT_RECORDED)
            continue
        if record.revision != revision:
            found.add(REMAPPED)
            continue
        if record.section_id == section_id and not (
                isinstance(active, str) and re.fullmatch("[0-9a-f]{64}", active)):
            found.add(UNVERIFIED)
            continue
        status = record.status(section_id, active, stored)
        if status == REGISTRATION_CHANGED:
            return REGISTRATION_CHANGED
        if status != OTHER_SECTION:
            found.add(status)
    for status in (REMAPPED, NOT_RECORDED, UNVERIFIED):
        if status in found:
            return status
    return ""


def _stored_registrations(sections):
    if not isinstance(sections, dict):
        return {}
    stored = {}
    for entry in sections.get("stored") or ():
        if isinstance(entry, dict) and entry.get("section_id"):
            stored[entry["section_id"]] = (entry.get("summary") or {}).get("registration")
    return stored


def _reviews(entries, ledger):
    states = []
    for unit_id, _revision in entries or ():
        record = ledger.by_unit(unit_id)
        if record is not None and record.review not in states:
            states.append(record.review)
    return states


def input_stamp(path):
    """Cheap change detection without reading embedded microscopy images."""
    try:
        info = path.stat()
    except FileNotFoundError:
        return None
    return (info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def check_inputs(inputs):
    for path, stamp in inputs.items():
        if input_stamp(path) != stamp:
            raise ValueError("Source changed. Reload the cohort before reporting: {}".format(path))


def read_project(path):
    """A ProjectSummary of a project file; its error says why it cannot be read."""
    path = Path(path)
    summary = ProjectSummary(path)
    if not path.is_file():
        summary.error = FILE_MISSING
        return summary
    stamp = input_stamp(path)
    # Stored sections carry their images; only their summaries are needed.
    data, error = load_driftlessmap_file(str(path), keys=PROJECT_FIELDS,
                                         without_arrays=("sections",))
    if error is not None or not isinstance(data, dict):
        summary.error = error or "not a project"
        return summary
    if input_stamp(path) != stamp:
        summary.error = "Project changed while reading. Reload the cohort."
        return summary
    software = data.get("software") or {}
    summary.software = str(software.get("version") or "") if isinstance(software, dict) else ""
    summary.saved_at = str(data.get("saved_at") or "")
    objects = data.get("object_data") or {}
    if not isinstance(objects, dict):
        return summary
    ledger, _problems = MappingLedger.from_list(data.get("mapping_records"))
    section_id = data.get("section_id")
    stored = _stored_registrations(data.get("sections"))
    names = list(objects.get("obj_name") or ())
    kinds = list(objects.get("obj_type") or ())
    datas = list(objects.get("obj_data") or ())
    derivations = list(objects.get("obj_derivation") or ())
    derivations += [[]] * (len(names) - len(derivations))
    for name, kind, item, derivation in zip(names, kinds, datas, derivations):
        if kind != "merged probe":
            continue
        if isinstance(item, dict) and item.get("plan_of") is not None:
            continue  # a planned probe, not a reconstruction
        probe_name, _shank = probe_and_shank(name)
        probe = summary.probes.setdefault(probe_name, ProjectProbe(probe_name))
        probe.inputs[path] = stamp
        entries = valid_derivation(derivation)
        status = _mapping_status(entries, ledger, section_id, stored,
                                 data.get("active_registration"))
        probe.status = max(probe.status, status, key=MAPPING_PRIORITY.index)
        for state in _reviews(entries, ledger):
            if state != "reviewed" or not probe.review:
                probe.review = state
        try:
            probe.tracks.append(track_from_object(name, item, data.get("atlas_provenance")))
        except (KeyError, TypeError, ValueError) as exc:
            probe.problem = "{}: {}".format(name, exc)
    for probe in summary.probes.values():
        probe.tracks.sort(key=lambda track: track.shank)
    return summary


# ---------------------------------------------------------- exported CSVs
def _float(row, key):
    value = float(row[key])
    if not np.isfinite(value):
        raise ValueError("{} is not finite".format(key))
    return value


def _rows(path):
    with open(path, newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def _export_part(trajectory, suffix):
    return trajectory.with_name(trajectory.name[:-len(TRAJECTORY_SUFFIX)] + suffix)


def track_from_export(trajectory_path):
    """(probe name as exported, Track) from DriftlessMap's probe CSVs
    (``probe_csv.write_probe_csv_files``); ValueError when they cannot be used.

    The track CSV holds the labelled centreline exactly as the
    reconstruction did (``herbs_*_vox``, ``configured_*_mm`` = Bregma mm with
    DV ventral +); the contacts CSV the contacts. Exports record neither the
    atlas checksum nor the volume's shape: Bregma is recovered from the
    track (``herbs_vox - bregma_um / voxel``), and region names from the
    labels the samples carry.
    """
    trajectory_path = Path(trajectory_path)
    rows = _rows(trajectory_path)
    if len(rows) != 1:
        raise ValueError("{} has {} rows, not one".format(trajectory_path.name, len(rows)))
    summary = rows[0]
    name = summary.get("probe_name") or ""
    if not name:
        raise ValueError("{} names no probe".format(trajectory_path.name))
    track_path = _export_part(trajectory_path, "_track.csv")
    if not track_path.is_file():
        raise ValueError("{} is missing".format(track_path.name))
    samples = _rows(track_path)
    if any(row.get("probe_name") != name for row in samples):
        raise ValueError("{} contains a different probe".format(track_path.name))
    if len(samples) < 2:
        raise ValueError("{} has no labelled centreline for {}".format(track_path.name, name))
    voxel = _float(summary, "atlas_voxel_size_um")
    herbs = np.array([[_float(r, "herbs_ML_vox"), _float(r, "herbs_AP_vox"),
                       _float(r, "herbs_DV_dorsal_vox")] for r in samples])
    bregma_um = np.array([[_float(r, "configured_ML_mm") * 1000.0,
                           _float(r, "configured_AP_mm") * 1000.0,
                           -_float(r, "configured_DV_ventral_mm") * 1000.0] for r in samples])
    depth = np.array([_float(r, "axial_depth_from_insertion_um") for r in samples])
    ids = np.array([int(r["structure_id"]) for r in samples], dtype=np.int64)
    if np.any(np.diff(depth) < 0):
        raise ValueError("its track samples are not ordered from the insertion")
    bregma_vox = herbs - bregma_um / voxel
    if np.ptp(bregma_vox, axis=0).max() > 1e-3:
        raise ValueError("its Bregma and voxel coordinates do not agree")
    lookup = {}
    contact_depth, contact_ids = np.zeros(0), np.zeros(0, np.int64)
    contacts_path = _export_part(trajectory_path, "_contacts.csv")
    contacts = _rows(contacts_path) if contacts_path.is_file() else []
    if any(row.get("probe_name") != name for row in contacts):
        raise ValueError("{} contains a different probe".format(contacts_path.name))
    for row in samples + contacts:
        lookup.setdefault(int(row["structure_id"]),
                          (row.get("structure_acronym") or "", row.get("structure_name") or ""))
    sites, tip, lateral = np.zeros(0, np.int64), np.zeros(0), np.zeros(0)
    contact_bregma = np.zeros((0, 3))
    if contacts:
        contact_depth = np.array([_float(r, "axial_depth_from_insertion_um") for r in contacts])
        contact_ids = np.array([int(r["structure_id"]) for r in contacts], dtype=np.int64)
        sites = np.array([int(r["site_index"]) for r in contacts], dtype=np.int64)
        tip = np.array([_float(r, "axial_distance_up_from_tip_um") for r in contacts])
        lateral = np.array([_float(r, "probe_lateral_um") for r in contacts])
        contact_bregma = np.array([[_float(r, "configured_ML_mm") * 1000.0,
                                    _float(r, "configured_AP_mm") * 1000.0,
                                    -_float(r, "configured_DV_ventral_mm") * 1000.0]
                                   for r in contacts])
    region_ids = sorted(i for i in lookup if i != 0)
    info = AtlasInfo(
        identifier=str(summary.get("atlas_identifier") or summary.get("atlas_name") or "atlas"),
        voxel_size_um=voxel, herbs_shape=(),
        bregma_herbs_vox=np.round(bregma_vox.mean(axis=0), 6),
        reference={},
        label_lookup={"index": region_ids,
                      "abbrev": [lookup[i][0] for i in region_ids],
                      "label": [lookup[i][1] for i in region_ids]},
        source_name=str(summary.get("atlas_name") or ""),
        source_version=str(summary.get("atlas_version") or ""))
    length = summary.get("insertion_to_tip_length_um")
    _probe, shank = probe_and_shank(name)
    return name, Track(
        name=name, shank=shank, bregma_um=bregma_um, herbs_vox=herbs, depth_um=depth,
        structure_id=ids, contact_depth_um=contact_depth, contact_structure_id=contact_ids,
        length_um=float(length) if length else float(depth[-1] - depth[0]),
        probe_type=str(summary.get("probe_type") or ""), atlas=info,
        contact_site=sites, contact_tip_um=tip, contact_lateral_um=lateral,
        contact_bregma_um=contact_bregma)


def read_exports(trajectories):
    """A ProjectSummary (``exported`` True) of exported probe CSVs: one probe
    per exported name, its shanks as their exports name them. Its path is
    the first trajectory CSV's."""
    trajectories = [Path(p) for p in trajectories]
    summary = ProjectSummary(trajectories[0] if trajectories else Path(), exported=True)
    problems = []
    for path in trajectories:
        try:
            inputs = {p: input_stamp(p) for p in (
                path, _export_part(path, "_track.csv"), _export_part(path, "_contacts.csv"))}
            name, track = track_from_export(path)
            check_inputs(inputs)
        except (OSError, UnicodeDecodeError, csv.Error, KeyError, TypeError,
                ValueError) as exc:
            problems.append("{}: {}".format(path, exc))
            continue
        probe_name, _shank = probe_and_shank(name)
        probe = summary.probes.setdefault(probe_name, ProjectProbe(probe_name))
        probe.inputs.update(inputs)
        probe.exports.append(path)
        if any(t.shank == track.shank for t in probe.tracks):
            probe.problem = "Duplicate shank in {}".format(", ".join(map(str, probe.exports)))
        elif path.parent != probe.exports[0].parent:
            probe.problem = "Shanks from different folders: {}".format(
                ", ".join(map(str, probe.exports)))
        else:
            probe.tracks.append(track)
    for probe in summary.probes.values():
        probe.tracks.sort(key=lambda track: track.shank)
        numbers = [t.shank for t in probe.tracks]
        if numbers != [0] and numbers != list(range(1, len(numbers) + 1)):
            probe.problem = probe.problem or "Missing or conflicting shanks for {}".format(probe.name)
    # A broken trajectory can lack even its probe name. Never infer membership.
    if problems:
        summary.error = "; ".join(problems)
    return summary


# ----------------------------------------------------------------- sessions
@dataclass
class Session:
    """One row of a cohort."""
    line: ListLine
    animal: str = ""
    session: str = ""
    project: Optional[Path] = None
    probe: Optional[str] = None
    candidates: list = field(default_factory=list)   # (project path, probe name)
    tracks: list = field(default_factory=list)
    status: str = ""
    detail: str = ""
    warnings: list = field(default_factory=list)
    include: bool = False
    software: str = ""
    selection_source: str = "default"
    inputs: dict = field(default_factory=dict)
    reconstruction_digest: str = ""
    before_atlas_exclusion: bool = False
    order: tuple = (0, 0)     # where the window lists it

    @property
    def is_problem(self):
        return self.status in PROBLEMS

    @property
    def length_um(self):
        return max((track.length_um for track in self.tracks), default=0.0)

    @property
    def label(self):
        return " ".join(part for part in (self.animal, self.session) if part)


def _choose(candidates, wanted, exported):
    """The (project, probe) of a session among its candidates, or None."""
    if wanted is not None:
        candidates = [c for c in candidates if c[1] == wanted]
    elif exported:
        matches = [c for c in candidates if c[1] in exported]
        if matches:
            candidates = matches
    return candidates[0] if len(candidates) == 1 else None


def resolve_session(line, read=read_project, cache=None, folders=None):
    """A Session for a list line: its project, probe, tracks and status."""
    animal, session_name = guess_labels(line.path)
    session = Session(line, animal=animal, session=session_name)
    if not line.path.exists():
        session.status, session.detail = FILE_MISSING, str(line.path)
        return session
    copies = set()
    projects, exported, exports = scan_session(line.path, folders, copies_out=copies)
    if line.project is not None and line.project.suffix.lower() == ".csv":
        if line.project not in exports:
            session.status, session.detail = FILE_MISSING, str(line.project)
            return session
        return _resolve_exports(session, line, exports, exported, cache)
    if not projects:
        if exports and line.project is None:
            return _resolve_exports(session, line, exports, exported, cache)
        session.status = NO_PROJECT
        session.detail = "No project file or exported probe CSVs in the folder or below it."
        return session
    summaries = []
    for project in projects:
        key = os.path.normcase(str(project.resolve()))
        if cache is not None and key in cache:
            summary = cache[key]
        else:
            summary = read(project)
            if cache is not None:
                cache[key] = summary
        summaries.append(summary)
    readable = [s for s in summaries if not s.error]
    if not readable:
        if exports and line.project is None:
            return _resolve_exports(session, line, exports, exported, cache)
        session.status = UNREADABLE
        session.detail = "; ".join("{}: {}".format(s.path.name, s.error) for s in summaries)
        return session
    working = [s for s in readable if s.path not in copies and s.probes]
    if working and line.project is None:
        readable = working
    session.candidates = [(s.path, name) for s in readable for name in s.probe_names]
    if not session.candidates:
        if exports and line.project is None:
            return _resolve_exports(session, line, exports, exported, cache)
        session.status = NO_PROBE
        session.detail = "No built probe in {}.".format(
            ", ".join(s.path.name for s in readable))
        return session
    candidates = session.candidates
    if line.project is not None:
        candidates = [c for c in candidates if c[0] == line.project]
        if not candidates:
            session.status = CHOOSE_PROBE
            session.detail = "Saved project unavailable. Choose a replacement for {}".format(line.project)
            return session
    chosen = _choose(candidates, line.probe, exported)
    if chosen is None:
        if line.probe is not None and not any(c[1] == line.probe for c in candidates):
            session.status = PROBE_NOT_FOUND
            session.detail = "No built probe named {!r}; the project has {}.".format(
                line.probe, ", ".join(sorted({c[1] for c in session.candidates})))
        else:
            session.status = CHOOSE_PROBE
            session.detail = "Choose a project and probe. " + ", ".join(
                "{} ({})".format(name, path) for path, name in candidates)
        return session
    return apply_choice(session, chosen, {s.path: s for s in readable})


def _resolve_exports(session, line, exports, exported, cache=None):
    """A session without a usable project, from its exported probe CSVs."""
    summary = read_exports(exports)
    if cache is not None and not summary.error:
        cache[os.path.normcase(str(summary.path.resolve()))] = summary
    if summary.error or not summary.probes:
        session.status = NO_PROJECT
        session.detail = "No project; its exported CSVs cannot be read ({}).".format(
            summary.error or "no probe")
        return session
    session.candidates = [(summary.path, name) for name in summary.probe_names]
    # The exports are the candidates here, so they cannot say which one it is.
    chosen = _choose(session.candidates, line.probe, ())
    if chosen is None:
        names = ", ".join(sorted(summary.probe_names))
        if line.probe is not None:
            session.status = PROBE_NOT_FOUND
            session.detail = "No exported probe named {!r}; the exports have {}.".format(
                line.probe, names)
        else:
            session.status = CHOOSE_PROBE
            session.detail = "Several exported probes: {}.".format(names)
        return session
    return apply_choice(session, chosen, {summary.path: summary})


def apply_choice(session, chosen, summaries):
    """Set a session's project and probe and work out its status."""
    session.selection_source = "default"
    project, probe_name = chosen
    summary = summaries[project]
    probe = summary.probes[probe_name]
    session.project, session.probe = project, probe_name
    session.software = summary.software
    session.inputs = probe.inputs
    session.reconstruction_digest = ""
    session.tracks, session.warnings = [], []
    if probe.problem or not probe.tracks:
        session.status = NO_TRACK
        session.detail = probe.problem or "No shank of {} has track data.".format(probe_name)
        session.include = False
        return session
    session.tracks = list(probe.tracks)
    session.reconstruction_digest = state_digest([
        ({key: value for key, value in vars(t).items() if key not in ("atlas", "source_atlas")},
         (t.source_atlas or t.atlas).reference_sha256) for t in session.tracks])
    if summary.exported:
        session.project = probe.exports[0] if probe.exports else project
        session.warnings.append(FROM_EXPORT)
    if probe.status in (REGISTRATION_CHANGED, REMAPPED):
        session.warnings.append("{} ({})".format(OUT_OF_DATE, probe.status))
    elif probe.status == NOT_RECORDED:
        session.warnings.append(ORIGIN_NOT_RECORDED)
    elif probe.status == UNVERIFIED:
        session.warnings.append(NOT_VERIFIED)
    if probe.review and probe.review != "reviewed":
        session.warnings.append(NOT_REVIEWED if probe.review == "not reviewed"
                                else "{} ({})".format(NOT_REVIEWED, probe.review))
    session.status = INCLUDED
    session.detail = ""
    session.include = not any(w.startswith(OUT_OF_DATE) for w in session.warnings)
    return session


# ------------------------------------------------------------------- atlas
def atlas_groups(sessions):
    """Sessions with tracks grouped by the atlas they were reconstructed in
    (reference checksum), largest group first."""
    groups = {}
    for session in sessions:
        if not session.tracks:
            continue
        key = session.tracks[0].atlas.reference_sha256 or session.tracks[0].atlas.identifier
        groups.setdefault(key, []).append(session)
    return sorted(groups.values(), key=len, reverse=True)


def check_atlases(sessions, verify=None):
    """Mark sessions whose atlas is not the cohort's.

    ``verify(reference)`` -> bool checks a reference against the atlas the
    report uses (``provenance.verify_reference`` on its folder); it is called
    once per distinct reference. Without it, references with other
    checksums whose frame (voxel size, shape, Bregma) is the same as the
    largest group's are kept with a warning, others are left out. The
    cohort's atlas is the largest group's that records its volume (exported
    CSVs do not); sessions without a reference (exported CSVs, old probes)
    are compared by frame, kept with a warning, and take the cohort atlas's
    shape and region tree.
    """
    groups = atlas_groups(sessions)
    if not groups:
        return None
    verified = {}

    def matches_folder(atlas):
        if verify is None or not atlas.reference:
            return False
        key = atlas.reference_sha256 or json.dumps(atlas.reference, sort_keys=True)
        if key not in verified:
            verified[key] = bool(verify(atlas.reference))
        return verified[key]

    # Group size breaks ties. Prefer a complete, verified reference when possible.
    candidates = [s.tracks[0].source_atlas or s.tracks[0].atlas
                  for group in groups for s in group]
    main = max(candidates, key=lambda a: (matches_folder(a), a.complete, bool(a.reference)))
    folder_mismatch = verify is not None and bool(main.reference) and not matches_folder(main)
    for session in sessions:
        if not session.tracks:
            continue
        if session.status == DIFFERENT_ATLAS:
            session.status, session.detail = INCLUDED, ""
            session.include = session.before_atlas_exclusion
        session.warnings = [w for w in session.warnings if w != ATLAS_NOT_VERIFIED]
        warn = False
        for track in session.tracks:
            atlas = track.source_atlas or track.atlas
            track.atlas = atlas
            if folder_mismatch or not atlas.same_frame(main) or (
                    verify is not None and atlas.reference and not matches_folder(atlas)):
                session.before_atlas_exclusion = session.include
                session.status = DIFFERENT_ATLAS
                session.detail = "{} has a different atlas reference or coordinate frame.".format(track.name)
                session.include = False
                break
            if not atlas.reference or (verify is None and (len(groups) > 1 or
                    atlas.reference_sha256 != main.reference_sha256)):
                warn = True
            if main.complete and not atlas.complete:
                track.source_atlas = atlas
                track.atlas = _completed(atlas, main)
        else:
            if warn:
                session.warnings.append(ATLAS_NOT_VERIFIED)
    return main


def _completed(atlas, main):
    """An exported track's atlas with the cohort atlas's shape and regions."""
    from dataclasses import replace
    return replace(atlas, herbs_shape=main.herbs_shape, label_lookup=main.label_lookup,
                   source_name=main.source_name or atlas.source_name,
                   source_version=main.source_version or atlas.source_version)


def cohort_atlas(cohort):
    """The selected reference, or the best available atlas for an unchecked cohort."""
    if cohort.reference_atlas is not None:
        return cohort.reference_atlas
    atlases = [track.atlas for _session, track in cohort.tracks]
    return max(atlases, key=lambda a: (a.complete, bool(a.reference)), default=None)


@dataclass
class Cohort:
    sessions: list = field(default_factory=list)
    source: Optional[Path] = None
    reference_atlas: Optional[AtlasInfo] = None

    def check_atlases(self, verify=None):
        self.reference_atlas = check_atlases(self.sessions, verify)
        return self.reference_atlas

    @property
    def included(self):
        return [s for s in self.sessions if s.include and not s.is_problem and s.tracks]

    @property
    def excluded(self):
        return [s for s in self.sessions if s not in self.included]

    @property
    def tracks(self):
        return [(s, t) for s in self.included for t in s.tracks]

    def animals(self):
        seen = []
        for session in self.included:
            if session.animal not in seen:
                seen.append(session.animal)
        return seen


READERS = 8   # sessions read at once: listing folders on a network share is slow


def resolve_all(lines, read=read_project, cache=None, stop=None, folders=None):
    """(index, Session) for each line as it is read, ``READERS`` at a time;
    ``stop`` (a threading.Event) ends it early."""
    from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
    cache = {} if cache is None else cache
    pending, queue = set(), list(enumerate(lines))
    with ThreadPoolExecutor(max_workers=READERS) as pool:
        while queue or pending:
            while queue and len(pending) < READERS and not (stop and stop.is_set()):
                index, line = queue.pop(0)
                future = pool.submit(_resolve_safely, line, read, cache, folders)
                future.index = index
                pending.add(future)
            if not pending:
                break
            done, pending = wait(pending, return_when=FIRST_COMPLETED)
            for future in sorted(done, key=lambda f: f.index):
                yield future.index, future.result()


def _resolve_safely(line, read, cache, folders=None):
    try:
        return resolve_session(line, read=read, cache=cache, folders=folders)
    except Exception as exc:   # reported in the session, never lost
        return Session(line, status=UNREADABLE, detail=str(exc))


def load_cohort(lines, progress=None, read=read_project, folders=None):
    """A Cohort for list lines, in list order; ``progress(done, total, text)``
    returning False stops reading (the sessions read so far are kept)."""
    import threading
    stop = threading.Event()
    found = {}
    for index, session in resolve_all(lines, read=read, stop=stop, folders=folders):
        found[index] = session
        if progress is not None and progress(len(found) - 1, len(lines),
                                             str(session.line.path)) is False:
            stop.set()
    cohort = Cohort([found[i] for i in sorted(found)])
    if folders is not None:
        folders.save()
    if progress is not None:
        progress(len(found), len(lines), "")
    return cohort


# ---------------------------------------------------------------- regions
LAYER_SUFFIX = re.compile(r"^\d[\d/ab]*$")


class Regions:
    """Region names, colours and the area a layer belongs to, from a
    reconstruction's label lookup (the atlas's ``label_info``)."""

    def __init__(self, label_lookup):
        lookup = label_lookup or {}
        ids = np.asarray(lookup.get("index", []), dtype=np.int64).ravel()
        self.acronym = {int(i): str(a) for i, a in zip(ids, np.ravel(lookup.get("abbrev", [])))}
        self.name = {int(i): str(a) for i, a in zip(ids, np.ravel(lookup.get("label", [])))}
        self.parent = {int(i): int(p) for i, p in zip(ids, np.ravel(lookup.get("parent", [])))}
        colors = np.asarray(lookup.get("color", np.zeros((0, 3))), dtype=float).reshape(-1, 3)
        self.color = {int(i): tuple(c / 255.0) for i, c in zip(ids, colors)}

    def area(self, region_id):
        """The region a cortical layer belongs to (PL5 -> PL); others are themselves."""
        region_id = int(region_id)
        parent = self.parent.get(region_id)
        acronym, parent_acronym = self.acronym.get(region_id), self.acronym.get(parent)
        if acronym and parent_acronym and acronym.startswith(parent_acronym) \
                and LAYER_SUFFIX.match(acronym[len(parent_acronym):]):
            return parent
        return region_id

    def label(self, region_id):
        if int(region_id) == 0:
            return "outside brain"
        return self.acronym.get(int(region_id), str(int(region_id)))

    def rgb(self, region_id):
        if int(region_id) == 0:
            return (0.85, 0.85, 0.85)
        return self.color.get(int(region_id), (0.6, 0.6, 0.6))


def track_segments(track, regions=None, merge_layers=False):
    """Runs of one region along a track: (region id, start um, end um) from
    the insertion, each sample covering half the way to its neighbours."""
    ids = np.asarray(track.structure_id, dtype=np.int64)
    if merge_layers and regions is not None:
        ids = np.array([regions.area(i) for i in ids], dtype=np.int64)
    depth = np.asarray(track.depth_um, dtype=float)
    if len(depth) == 0:
        return []
    edges = np.concatenate([[depth[0]], (depth[1:] + depth[:-1]) / 2, [depth[-1]]])
    segments = []
    start = 0
    for index in range(1, len(ids) + 1):
        if index == len(ids) or ids[index] != ids[start]:
            segments.append((int(ids[start]), float(edges[start]), float(edges[index])))
            start = index
    return segments


def region_summary(cohort, regions, merge_layers=False):
    """Per region: sessions, animals and total track length (um) inside it."""
    rows = {}
    for session, track in cohort.tracks:
        for region, start, end in track_segments(track, regions, merge_layers):
            if region == 0:
                continue
            row = rows.setdefault(region, {"sessions": set(), "animals": set(),
                                           "length_um": 0.0})
            row["sessions"].add(id(session))
            row["animals"].add(session.animal)
            row["length_um"] += end - start
    return sorted(((region, len(r["sessions"]), len(r["animals"]), r["length_um"])
                   for region, r in rows.items()), key=lambda item: (-item[1], -item[3]))


# ------------------------------------------------------------ cohort files
COHORT_SUFFIX = ".dmapcohort"
COHORT_SCHEMA_VERSION = 1
SETTINGS = {"colour_by": ("animal", "session"), "merge_layers": (True, False),
            "projections": (True, False), "figure_width": (None, 85, 180)}


def _session_key(path, probe, project=None):
    return (os.path.normcase(os.path.normpath(str(path))), probe,
            os.path.normcase(os.path.normpath(str(project))) if project else None)


def cohort_payload(cohort, settings=None, atlas_folder=None):
    """Save a cohort (``.dmapcohort``): the listed paths, the probe chosen for
    each, the labels and ticks the user set and the display settings. The
    projects themselves are not copied; they are read again on opening."""
    sessions = []
    for session in cohort.sessions:
        sessions.append({
            "path": str(session.line.path),
            "probe": session.probe if session.probe is not None else session.line.probe,
            "animal": session.animal, "session": session.session,
            "include": session.before_atlas_exclusion if session.status == DIFFERENT_ATLAS else bool(session.include),
            "reconstruction_digest": session.reconstruction_digest,
            "selection_source": session.selection_source,
            "project": str(session.project or session.line.project or "") or None,
        })
    payload = {
        "cohort_schema_version": COHORT_SCHEMA_VERSION,
        "sessions": sessions,
        "source": str(cohort.source) if cohort.source else None,
        "settings": clean_settings(settings),
        "atlas_folder": str(atlas_folder) if atlas_folder else None,
    }
    return payload


def save_cohort(path, cohort, settings=None, atlas_folder=None):
    payload = cohort_payload(cohort, settings, atlas_folder)
    success, error = save_driftlessmap_file(str(path), payload, "cohort")
    if not success:
        raise OSError(error)


def clean_settings(settings):
    settings = settings if isinstance(settings, dict) else {}
    return {key: settings.get(key) if settings.get(key) in allowed else allowed[0]
            for key, allowed in SETTINGS.items()}


def read_cohort_file(path, roots=None):
    """(list lines, saved labels and ticks, settings, atlas folder) of a
    ``.dmapcohort``; ValueError when it is not one."""
    data, error = load_driftlessmap_file(str(path), expected_kind="cohort")
    if error is not None:
        raise ValueError(error)
    version = data.get("cohort_schema_version")
    if not isinstance(version, int) or version > COHORT_SCHEMA_VERSION:
        raise ValueError("This cohort was saved by a newer DriftlessMap.")
    folder = data.get("atlas_folder")
    lines, saved = saved_choices(data, Path(path).parent, roots)
    return lines, saved, clean_settings(data.get("settings")), (
        folder if isinstance(folder, str) else None)


def saved_choices(data, base=None, roots=None):
    """Resolve the same selections for a disk open and an in-window reload."""
    lines, saved = [], {}
    for number, item in enumerate(data.get("sessions") or (), start=1):
        if not isinstance(item, dict) or not isinstance(item.get("path"), str):
            continue
        probe = item.get("probe") if isinstance(item.get("probe"), str) else None
        listed = locate(item["path"], base, roots)
        project = item.get("project")
        chosen = None
        if isinstance(project, str) and project:
            kind = PureWindowsPath if _looks_windows(item["path"]) else PurePosixPath
            try:
                relative = kind(project).relative_to(kind(item["path"]))
                chosen = listed.joinpath(*relative.parts)
            except ValueError:
                chosen = locate(project, base, roots)
        line = ListLine(item["path"], listed, probe, number, chosen)
        lines.append(line)
        saved[_session_key(line.path, probe, line.project)] = {
            "animal": str(item.get("animal") or ""), "session": str(item.get("session") or ""),
            "include": bool(item.get("include", True)),
            "reconstruction_digest": item.get("reconstruction_digest"),
            "selection_source": item.get("selection_source") if item.get("selection_source")
            in ("default", "manual", "saved") else "saved"}
    return lines, saved


def apply_saved(sessions, saved):
    """Put back the labels and ticks a cohort file recorded (a problem stays
    unticked; a session that is now out of date stays as the user left it).
    A tick the user never set (``selection_source`` "default") is not put
    back: the session keeps the default worked out now, so a session mapped
    again since the cohort was saved is no longer left out."""
    for session in sessions:
        record = saved.get(_session_key(session.line.path, session.line.probe, session.line.project))
        if record is None:
            continue
        session.animal = record["animal"] or session.animal
        session.session = record["session"] or session.session
        prior = record.get("reconstruction_digest")
        if prior and session.reconstruction_digest and prior != session.reconstruction_digest:
            session.warnings.append("reconstruction changed since last review")
            session.include = False
            session.selection_source = "manual"
            continue
        source = record.get("selection_source", "saved")
        if source == "default":
            session.selection_source = "default"
            continue
        session.selection_source = source
        session.include = record["include"] and not session.is_problem
