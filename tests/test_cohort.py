"""Cohorts of projects and their combined report (GUI-free)."""

import tests.settings_isolation  # noqa: F401  (the CLI keeps a folder cache)
import csv
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from driftlessmap import cohort as C
from driftlessmap import cohort_cli
from driftlessmap import cohort_report as R
from driftlessmap import probe_csv
from driftlessmap.mapping_records import MappingLedger, derivation, new_identifier
from driftlessmap.persistence import (REQUIRED_KEYS, load_driftlessmap_file,
                                      save_driftlessmap_file)
from driftlessmap.probe_reconstruction import build_probe_reconstruction

VOXEL = 25.0
SHAPE = (456, 528, 320)                 # ML, AP, DV
BREGMA = np.array([228.0, 263.0, 159.0])
LABELS = {
    "index": np.array([997, 972, 1001, 56, 315]),
    "label": np.array(["root", "Prelimbic area", "Prelimbic area, layer 5",
                       "Nucleus accumbens", "Isocortex"]),
    "abbrev": np.array(["root", "PL", "PL5", "ACB", "Isocortex"]),
    "parent": np.array([0, 315, 972, 997, 997]),
    "color": np.array([[255, 255, 255], [47, 168, 80], [47, 168, 80],
                       [128, 205, 248], [112, 255, 112]]),
    "level_indicator": [1, 3, 4, 2, 2],
}
REFERENCE = {"kind": "directory", "sha256": "ab" * 32, "size_bytes": 1, "files": []}


def merged_probe(ml_mm, ap_mm, depth_mm=4.0, ids=(972, 1001, 56), reference=REFERENCE,
                 samples=41):
    """A merged probe's object data: a vertical track at ML/AP (mm from Bregma)."""
    start = np.array([ml_mm, ap_mm, 0.0]) * 1000 / VOXEL
    end = np.array([ml_mm, ap_mm, -depth_mm]) * 1000 / VOXEL
    track = np.linspace(start, end, samples)
    structure = np.repeat(np.asarray(ids), int(np.ceil(samples / len(ids))))[:samples]
    reconstruction = build_probe_reconstruction(
        insertion_bregma_vox=start, terminus_bregma_vox=end,
        insertion_vox_index=np.rint(start + BREGMA).astype(int),
        terminus_vox_index=np.rint(end + BREGMA).astype(int),
        contact_bregma_vox=[track[-3:]],
        contact_vox_index=[np.rint(track[-3:] + BREGMA).astype(int)],
        contact_structure_ids=[structure[-3:]],
        contact_local_from_tip_base_um=[np.array([[10.0, 0, 0], [30, 0, 0], [50, 0, 0]])],
        track_bregma_vox=track, track_vox_index=np.rint(track + BREGMA).astype(int),
        track_structure_ids=structure,
        track_axial_depth_from_insertion_um=np.linspace(0, depth_mm * 1000, samples),
        probe_length_um=depth_mm * 1000, probe_settings={"probe_type_name": "NP1.0"},
        site_face="Front", voxel_size_um=VOXEL, bregma_herbs_vox=BREGMA,
        herbs_atlas_shape=SHAPE, label_info=LABELS,
        axis_info={"to_HERBS": (2, 0, 1), "from_HERBS": (1, 2, 0),
                   "direction_change": (True, True, False), "size": (528, 320, 456)},
        atlas_identifier="allen_mouse_25um", atlas_reference=reference)
    return {"probe_type_name": "NP1.0", "probe_length": depth_mm * 1000,
            "ap_angle": 0.0, "ml_angle": 0.0, "dv": depth_mm * 1000,
            "reconstruction": reconstruction}


def write_project(path, probes, ledger=None, section_id=None, derivations=None,
                  extra_objects=(), atlas_provenance=None):
    """A minimal project archive holding ``probes`` {object name: data}."""
    names = list(probes) + [name for name, _kind, _data in extra_objects]
    kinds = ["merged probe"] * len(probes) + [kind for _n, kind, _d in extra_objects]
    datas = list(probes.values()) + [data for _n, _k, data in extra_objects]
    payload = {key: None for key in REQUIRED_KEYS["project"]}
    payload.update({
        "object_data": {"obj_name": names, "obj_type": kinds, "obj_data": datas,
                        "obj_derivation": derivations or [[] for _ in names]},
        "software": {"name": "DriftlessMap", "version": "test"},
        "section_id": section_id,
        "mapping_records": ledger.to_list() if ledger is not None else [],
        "atlas_provenance": atlas_provenance,
        # A large raster the cohort must not need to read.
        "working_img_data": {"raster": np.zeros((64, 64), dtype=np.uint8)},
    })
    path.parent.mkdir(parents=True, exist_ok=True)
    save_driftlessmap_file(str(path), payload, "project")
    return path


def session_folder(root, animal, date, probes, exported=None, **kwargs):
    folder = root / animal / "ePhys Sessions" / date
    write_project(folder / "analizedHistology" / "{}_left.dmap".format(animal), probes,
                  **kwargs)
    if exported:
        with open(folder / "analizedHistology" / "{}_trajectory.csv".format(exported), "w",
                  newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=["probe_name", "atlas_name"])
            writer.writeheader()
            writer.writerow({"probe_name": exported, "atlas_name": "x"})
    return folder


def export_folder(root, animal, date, probes, project=False):
    """A session whose probes were exported as CSVs (``probe_csv``), with or
    without its project beside them."""
    folder = root / animal / "ePhys Sessions" / date
    histology = folder / "analizedHistology"
    histology.mkdir(parents=True, exist_ok=True)
    for name, data in probes.items():
        probe_csv.write_probe_csv_files(histology / "{}_probe_export".format(
            name.replace(" ", "_")), name, data)
    if project:
        write_project(histology / "{}.dmap".format(animal), probes)
    return folder


class TestSelectiveLoading(unittest.TestCase):
    def test_keys_read_only_named_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_project(Path(tmp) / "p.dmap", {"probeA": merged_probe(0.3, 1.8)})
            data, error = load_driftlessmap_file(str(path), keys=("object_data", "absent"))
            self.assertIsNone(error)
            self.assertEqual(set(data), {"object_data"})
            light, error = load_driftlessmap_file(str(path), keys=("working_img_data",),
                                                  without_arrays=("working_img_data",))
            self.assertIsNone(error)
            self.assertEqual(light, {"working_img_data": {"raster": None}})
            full, error = load_driftlessmap_file(str(path), expected_kind="project")
            self.assertIsNone(error)
            self.assertIn("working_img_data", full)


class TestSessionList(unittest.TestCase):
    def test_parsing(self):
        text = ("﻿# comment\n\n\"/data/a b/s1\"\nrel/s2 :: probe 2\n"
                "/data/a b/s1\n'/x/y.dmap'\n")
        lines = C.parse_session_list(text, "/base")
        self.assertEqual([str(line.path) for line in lines],
                         ["/data/a b/s1", "/base/rel/s2", "/x/y.dmap"])
        self.assertEqual(lines[1].probe, "probe 2")
        self.assertEqual(lines[1].line_number, 4)

    def test_paths_from_another_computer(self):
        with tempfile.TemporaryDirectory() as tmp:
            mount = Path(tmp) / "esther"
            session = mount / "Data" / "IM-1055" / "ePhys Sessions" / "2025-09-12"
            session.mkdir(parents=True)
            text = ("Y:\\Data\\IM-1055\\ePhys Sessions\\2025-09-12 \n"
                    "\\\\nas\\esther\\Data\\IM-1055\\ePhys Sessions\\2025-09-12\n"
                    "/Volumes/other/Data/IM-1055/ePhys Sessions/2025-09-12\n"
                    "Y:\\Data\\IM-1055\\ePhys Sessions\\2025-09-99\n")
            lines = C.parse_session_list(text, roots=[Path(tmp) / "x", mount])
            self.assertEqual([line.path for line in lines][:1], [session])
            self.assertEqual(len(lines), 2)      # three spellings of one session
            missing = lines[1]
            self.assertFalse(missing.path.exists())
            self.assertEqual(C.guess_labels(missing.path), ("IM-1055", "2025-09-99"))
        self.assertEqual(C.path_tail("Y:\\Data\\a"), ("Data", "a"))
        self.assertEqual(C.path_tail("\\\\nas\\share\\Data\\a"), ("Data", "a"))
        self.assertEqual(C.path_tail("/Volumes/esther/Data/a"), ("Data", "a"))
        self.assertEqual(C.path_tail("/media/me/esther/Data/a"), ("Data", "a"))
        self.assertEqual(C.path_tail("rel\\a"), ("rel", "a"))

    def test_labels_from_path(self):
        self.assertEqual(C.guess_labels(Path("/Volumes/x/Data/IM-1055/ePhys Sessions/2025-09-12")),
                         ("IM-1055", "2025-09-12"))
        self.assertEqual(C.guess_labels(Path("/a/M12/histo/run.dmap"))[1], "run")


class TestSessions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def resolve(self, path, probe=None):
        return C.resolve_session(C.ListLine(str(path), Path(path), probe))

    def test_saved_project_identity_and_conflicting_names(self):
        folder = self.root / "session"
        old = write_project(folder / "nested" / "p.dmap", {"p": merged_probe(0.3, 1.8)})
        chosen = self.resolve(folder)
        payload = C.cohort_payload(C.Cohort([chosen]))
        write_project(folder / "new.dmap", {"p": merged_probe(0.5, 1.8)})
        self.assertEqual(self.resolve(folder, "p").status, C.CHOOSE_PROBE)
        lines, _ = C.saved_choices(payload)
        self.assertEqual(C.resolve_session(lines[0]).project, old)
        old.unlink()
        self.assertEqual(C.resolve_session(lines[0]).status, C.CHOOSE_PROBE)
        moved = {"sessions": [{"path": "Y:/session", "project": "Y:/session/new.dmap",
                              "probe": "p"}]}
        lines, _ = C.saved_choices(moved, roots=[self.root])
        self.assertEqual(C.resolve_session(lines[0]).project, folder / "new.dmap")

    def test_single_probe(self):
        folder = session_folder(self.root, "IM-1", "2025-01-01",
                                {"probeA": merged_probe(0.3, 1.8)})
        session = self.resolve(folder)
        self.assertEqual(session.status, C.INCLUDED)
        self.assertEqual((session.animal, session.session, session.probe),
                         ("IM-1", "2025-01-01", "probeA"))
        track = session.tracks[0]
        np.testing.assert_allclose(track.bregma_um[0], [300, 1800, 0], atol=1e-6)
        np.testing.assert_allclose(track.bregma_um[-1], [300, 1800, -4000], atol=1e-6)
        np.testing.assert_allclose(track.herbs_vox[0], [240, 335, 159], atol=1e-6)
        self.assertEqual(session.warnings, [C.ORIGIN_NOT_RECORDED])
        self.assertTrue(session.include)

    def test_exported_csv_chooses_the_probe(self):
        probes = {"probeA": merged_probe(0.3, 1.8), "probeB": merged_probe(0.5, 1.9)}
        folder = session_folder(self.root, "IM-1", "2025-01-02", probes, exported="probeB")
        self.assertEqual(self.resolve(folder).probe, "probeB")
        bare = session_folder(self.root, "IM-2", "2025-01-02", probes)
        session = self.resolve(bare)
        self.assertEqual(session.status, C.CHOOSE_PROBE)
        self.assertFalse(session.include)
        self.assertEqual(self.resolve(bare, "probeA").probe, "probeA")
        self.assertEqual(self.resolve(bare, "nope").status, C.PROBE_NOT_FOUND)

    def test_multi_shank_probe_is_one_session(self):
        folder = session_folder(self.root, "IM-1", "2025-01-03", {
            "p shank 2": merged_probe(0.55, 1.8), "p shank 1": merged_probe(0.3, 1.8)})
        session = self.resolve(folder)
        self.assertEqual(session.probe, "p")
        self.assertEqual([t.shank for t in session.tracks], [1, 2])

    def test_problems(self):
        self.assertEqual(self.resolve(self.root / "absent").status, C.FILE_MISSING)
        (self.root / "empty").mkdir()
        self.assertEqual(self.resolve(self.root / "empty").status, C.NO_PROJECT)
        bad = self.root / "bad" / "x.dmap"
        bad.parent.mkdir()
        bad.write_bytes(b"\0" * 64)
        self.assertEqual(self.resolve(bad.parent).status, C.UNREADABLE)
        plan = merged_probe(0.3, 1.8)
        plan["plan_of"] = "probeA"
        none = write_project(self.root / "n" / "n.dmap", {"probeA plan": plan})
        self.assertEqual(self.resolve(none).status, C.NO_PROBE)
        old = write_project(self.root / "o" / "o.dmap", {"probeA": {"probe_length": 1.0}})
        session = self.resolve(old)
        self.assertEqual(session.status, C.NO_TRACK)
        self.assertTrue(session.is_problem)

    def test_older_probes_take_the_projects_atlas_record(self):
        project_ref = dict(REFERENCE, sha256="ef" * 32)
        old = merged_probe(0.3, 1.8, reference=None)
        provenance = {"reference": project_ref, "voxel_size_um": VOXEL,
                      "driftlessmap_shape_vox": (SHAPE[2], SHAPE[0], SHAPE[1])}
        path = write_project(self.root / "a" / "a.dmap", {"probeA": old},
                             atlas_provenance=provenance)
        self.assertEqual(self.resolve(path).tracks[0].atlas.reference_sha256, "ef" * 32)
        other = dict(provenance, voxel_size_um=10.0)     # another atlas: not used
        path = write_project(self.root / "b" / "b.dmap", {"probeA": old},
                             atlas_provenance=other)
        self.assertIsNone(self.resolve(path).tracks[0].atlas.reference_sha256)
        recorded = write_project(self.root / "c" / "c.dmap",
                                 {"probeA": merged_probe(0.3, 1.8)},
                                 atlas_provenance=provenance)
        self.assertEqual(self.resolve(recorded).tracks[0].atlas.reference_sha256,
                         REFERENCE["sha256"])

    def test_export_copies_only_when_alone(self):
        folder = self.root / "IM-3" / "2025-01-04"
        write_project(folder / "analizedHistology" / "DriftlessMap results 2026-01-01 1200"
                      / "project.dmap", {"probeA": merged_probe(0.3, 1.8)})
        self.assertEqual(len(C.find_projects(folder)), 1)
        write_project(folder / "deep" / "er" / "main.dmap", {"probeA": merged_probe(0.3, 1.8)})
        write_project(folder / "top.dmap", {"probeA": merged_probe(0.3, 1.8)})
        # Every project anywhere below, nearest first, export copies last.
        self.assertEqual([p.name for p in C.find_projects(folder)],
                         ["top.dmap", "main.dmap", "project.dmap"])

    def test_export_folders_do_not_name_the_probe(self):
        probes = {"probeA": merged_probe(0.3, 1.8), "probeB": merged_probe(0.5, 1.9)}
        folder = session_folder(self.root, "IM-4", "2025-01-05", probes, exported="probeB")
        results = folder / "analizedHistology" / "DriftlessMap results 2026-01-01 1200"
        results.mkdir()
        (results / "probeA_trajectory.csv").write_text("probe_name\nprobeA\n")
        self.assertEqual(C.exported_probe_names(folder), ["probeB"])
        self.assertEqual(self.resolve(folder).probe, "probeB")

    def test_named_and_renamed_bulk_exports_are_fallback_only(self):
        probes = {"A": merged_probe(0.3, 1.8), "B": merged_probe(0.5, 1.9)}
        folder = session_folder(self.root, "IM-4", "s", probes, exported="B")
        for name in ("Mouse7 results 2026-12-12 1200", "renamed"):
            bulk = folder / name
            write_project(bulk / "Mouse7.dmap", probes)
            if name == "renamed":
                (bulk / C.BULK_MANIFEST).write_text("{}")
            (bulk / "probes").mkdir()
            (bulk / "probes" / "A_trajectory.csv").write_text("probe_name\nA\n")
        self.assertEqual(C.exported_probe_names(folder), ["B"])
        session = self.resolve(folder)
        self.assertEqual(session.probe, "B")
        self.assertEqual(session.project.name, "IM-4_left.dmap")

    def test_remapped_shank_always_wins(self):
        ledger = MappingLedger()
        section = new_identifier()
        points = {"points": np.array([[1.0, 2.0], [3.0, 4.0]])}
        record = ledger.record(section, "probe", points, "f" * 64, "reviewed", "t", probe="p")
        old = derivation([record])
        ledger.record(section, "probe", points, "e" * 64, "reviewed", "t", probe="p")
        for entries in [[[], old], [old, []]]:
            path = write_project(self.root / "s.dmap",
                                 {"p shank 1": merged_probe(0.2, 1.8),
                                  "p shank 2": merged_probe(0.3, 1.8)},
                                 ledger=ledger, section_id=section, derivations=entries)
            self.assertFalse(self.resolve(path).include)

    def test_mapping_status(self):
        ledger = MappingLedger()
        open_section, other = new_identifier(), new_identifier()
        points = {"points": np.array([[1.0, 2.0], [3.0, 4.0]])}
        current = ledger.record(open_section, "probe", points, "f" * 64, "reviewed", "t",
                                probe="probeA")
        stale = ledger.record(other, "probe", points, "e" * 64, "not reviewed", "t",
                              probe="probeB")
        stored = {"stored": [{"section_id": other, "summary": {"registration": "d" * 64}}]}
        path = write_project(self.root / "m" / "m.dmap",
                             {"probeA": merged_probe(0.3, 1.8),
                              "probeB": merged_probe(0.5, 1.8)},
                             ledger=ledger, section_id=open_section,
                             derivations=[derivation([current]), derivation([stale])])
        # Stored sections come from the saved index; add it to the archive.
        data, _ = load_driftlessmap_file(str(path))
        data["sections"] = stored
        save_driftlessmap_file(str(path), data, "project")
        a = self.resolve(path, "probeA")
        self.assertEqual(a.warnings, [C.NOT_VERIFIED])
        self.assertTrue(a.include)
        data["active_registration"] = "f" * 64
        save_driftlessmap_file(str(path), data, "project")
        self.assertEqual(self.resolve(path, "probeA").warnings, [])
        data["active_registration"] = "b" * 64
        save_driftlessmap_file(str(path), data, "project")
        self.assertFalse(self.resolve(path, "probeA").include)
        b = self.resolve(path, "probeB")
        self.assertTrue(any(w.startswith(C.OUT_OF_DATE) for w in b.warnings))
        self.assertIn(C.NOT_REVIEWED, b.warnings)
        self.assertFalse(b.include)


class TestFolderCache(unittest.TestCase):
    def test_unchanged_folders_are_not_listed_again(self):
        import os
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = session_folder(root, "IM-1", "2025-01-01",
                                    {"probeA": merged_probe(0.3, 1.8)})
            (folder / "ePhys" / "deep").mkdir(parents=True)
            (folder / "ePhys" / "deep" / "big.bin").write_bytes(b"x")
            cache = C.FolderCache(root / "cache.json")
            first = C.scan_session(folder, cache)
            cache.save()
            self.assertTrue((root / "cache.json").is_file())
            again = C.FolderCache(root / "cache.json")
            with mock.patch.object(C.os, "scandir", side_effect=AssertionError("listed")):
                self.assertEqual(C.scan_session(folder, again), first)
            # A new project below changes its folder's time: that folder is listed.
            late = folder / "ePhys" / "deep" / "late.dmap"
            write_project(late, {"probeA": merged_probe(0.3, 1.8)})
            stamp = (folder / "ePhys" / "deep").stat().st_mtime_ns + 10 ** 9
            os.utime(folder / "ePhys" / "deep", ns=(stamp, stamp))
            projects, _names, _exports = C.scan_session(folder, again)
            self.assertIn(late, projects)
            entry = again.folders[os.path.normcase(str(folder / "ePhys" / "deep"))]
            self.assertEqual(entry["files"], ["late.dmap"])     # only relevant names kept
            self.assertEqual(C.scan_session(folder), (projects, _names, _exports))
            (root / "cache.json").write_text("not json", encoding="utf-8")
            self.assertEqual(C.FolderCache(root / "cache.json").folders, {})


class TestExportedSessions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def resolve(self, path, probe=None):
        return C.resolve_session(C.ListLine(str(path), Path(path), probe))

    def test_track_read_from_exports_equals_the_projects(self):
        data = merged_probe(0.3, 1.8)
        folder = export_folder(self.root, "IM-1", "2025-01-01", {"probeA": data})
        session = self.resolve(folder)
        self.assertEqual(session.status, C.INCLUDED)
        self.assertEqual(session.probe, "probeA")
        self.assertIn(C.FROM_EXPORT, session.warnings)
        self.assertTrue(session.include)
        self.assertTrue(str(session.project).endswith("_trajectory.csv"))
        exported = session.tracks[0]
        original = C.track_from_object("probeA", data)
        np.testing.assert_allclose(exported.bregma_um, original.bregma_um, rtol=0,
                                   atol=1e-9)
        np.testing.assert_array_equal(exported.herbs_vox, original.herbs_vox)
        np.testing.assert_array_equal(exported.depth_um, original.depth_um)
        np.testing.assert_array_equal(exported.structure_id, original.structure_id)
        np.testing.assert_allclose(exported.atlas.bregma_herbs_vox, BREGMA, atol=1e-6)
        self.assertEqual(exported.atlas.herbs_shape, ())
        self.assertFalse(exported.atlas.complete)
        self.assertEqual(exported.length_um, original.length_um)
        order = np.argsort(original.contact_tip_um)
        for name in ("contact_site", "contact_tip_um", "contact_depth_um",
                     "contact_lateral_um", "contact_structure_id"):
            self.assertEqual(sorted(getattr(exported, name)),
                             sorted(getattr(original, name)[order]), name)
        np.testing.assert_allclose(np.sort(exported.contact_bregma_um, axis=0),
                                   np.sort(original.contact_bregma_um, axis=0), atol=1e-9)

    def test_project_wins_over_exports(self):
        folder = export_folder(self.root, "IM-1", "2025-01-02",
                               {"probeA": merged_probe(0.3, 1.8)}, project=True)
        session = self.resolve(folder)
        self.assertNotIn(C.FROM_EXPORT, session.warnings)
        self.assertEqual(session.project.suffix, ".dmap")

    def test_multi_shank_and_choice(self):
        folder = export_folder(self.root, "IM-1", "2025-01-03", {
            "p shank 2": merged_probe(0.55, 1.8), "p shank 1": merged_probe(0.3, 1.8),
            "q": merged_probe(0.7, 1.8)})
        session = self.resolve(folder)
        self.assertEqual(session.status, C.CHOOSE_PROBE)
        chosen = self.resolve(folder, "p")
        self.assertEqual([t.shank for t in chosen.tracks], [1, 2])
        self.assertEqual(self.resolve(folder, "r").status, C.PROBE_NOT_FOUND)

    def test_partial_and_duplicate_exports_are_blocked(self):
        folder = export_folder(self.root, "IM", "s", {
            "p shank 1": merged_probe(0.3, 1.8), "p shank 2": merged_probe(0.5, 1.8)})
        paths = sorted(folder.rglob("*_trajectory.csv"))
        summary = C.read_exports([paths[0], paths[0]])
        self.assertIn("Duplicate", summary.probes["p"].problem)
        C._export_part(paths[1], "_track.csv").unlink()
        session = self.resolve(folder)
        self.assertFalse(session.include)
        self.assertIn("missing", session.detail)

    def test_broken_exports_are_reported(self):
        folder = self.root / "IM-1" / "s"
        folder.mkdir(parents=True)
        (folder / "x_trajectory.csv").write_text("probe_name\nx\n", encoding="utf-8")
        session = self.resolve(folder)
        self.assertEqual(session.status, C.NO_PROJECT)
        self.assertIn("x_track.csv is missing", session.detail)

    def test_exports_take_the_cohort_atlas(self):
        project = session_folder(self.root, "IM-1", "2025-01-01",
                                 {"probeA": merged_probe(0.3, 1.8)})
        exports = export_folder(self.root, "IM-2", "2025-01-02",
                                {"probeB": merged_probe(0.5, 1.9)})
        sessions = [self.resolve(exports), self.resolve(project)]
        main = C.check_atlases(sessions)
        self.assertEqual(main.herbs_shape, SHAPE)
        track = sessions[0].tracks[0]
        self.assertEqual(track.atlas.herbs_shape, SHAPE)
        self.assertTrue(track.atlas.complete)
        self.assertIn(C.ATLAS_NOT_VERIFIED, sessions[0].warnings)
        self.assertIs(C.cohort_atlas(C.Cohort(sessions)), main)
        # Verified against an atlas folder: kept by frame, with the warning.
        sessions = [self.resolve(exports), self.resolve(project)]
        C.check_atlases(sessions, verify=lambda reference: True)
        self.assertEqual(sessions[0].status, C.INCLUDED)
        self.assertIn(C.ATLAS_NOT_VERIFIED, sessions[0].warnings)
        self.assertNotIn(C.ATLAS_NOT_VERIFIED, sessions[1].warnings)
        # Another Bregma is another frame.
        sessions = [self.resolve(exports), self.resolve(project)]
        sessions[0].tracks[0].atlas.bregma_herbs_vox = BREGMA + 1
        C.check_atlases(sessions)
        self.assertEqual(sessions[0].status, C.DIFFERENT_ATLAS)

    def test_export_frame_checked_even_with_shared_identifier(self):
        project = session_folder(self.root, "IM-1", "2025-01-01", {"p": merged_probe(0.3, 1.8)})
        exported = export_folder(self.root, "IM-2", "2025-01-02", {"p": merged_probe(0.5, 1.9)})
        good, bad = self.resolve(exported), self.resolve(exported)
        bad.tracks[0].atlas.bregma_herbs_vox = BREGMA + 1
        cohort = C.Cohort([good, bad, self.resolve(project)])
        for _ in range(2):  # a borrowed shape must not change the result on recheck
            cohort.check_atlases(lambda ref: True)
            self.assertEqual(good.status, C.INCLUDED)
            self.assertEqual(bad.status, C.DIFFERENT_ATLAS)
            self.assertEqual(cohort.reference_atlas.reference_sha256, REFERENCE["sha256"])

    def test_report_of_exports_only(self):
        exports = export_folder(self.root, "IM-2", "2025-01-02",
                                {"probeB": merged_probe(0.5, 1.9)})
        cohort = C.Cohort([self.resolve(exports)])
        C.check_atlases(cohort.sessions)
        result = R.write_report(cohort, self.root / "out")
        self.assertTrue(result.pdf.is_file())
        with open(self.root / "out" / "region_summary.csv", newline="") as stream:
            acronyms = {r["acronym"] for r in csv.DictReader(stream)}
        self.assertIn("PL5", acronyms)         # names from the exported samples


class TestCohortFile(unittest.TestCase):
    def test_labels_distinguish_projects_sharing_a_folder_and_probe(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            records = []
            for name, ml in (("first", 0.3), ("second", 0.5)):
                project = write_project(folder / (name + ".dmap"), {"p": merged_probe(ml, 1.8)})
                records.append({"path": str(folder), "project": str(project), "probe": "p",
                                "animal": name, "include": name == "first"})
            lines, saved = C.saved_choices({"sessions": records})
            cohort = C.load_cohort(lines)
            C.apply_saved(cohort.sessions, saved)
            self.assertEqual([(s.animal, s.include) for s in cohort.sessions],
                             [("first", True), ("second", False)])

    def test_round_trip_keeps_choices_labels_and_ticks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            probes = {"probeA": merged_probe(0.3, 1.8), "probeB": merged_probe(0.5, 1.9)}
            one = session_folder(root, "IM-1", "2025-01-01", probes)
            two = session_folder(root, "IM-2", "2025-01-02", {"probeA": merged_probe(0.4, 1.8)})
            cohort = C.load_cohort(C.parse_session_list("{}\n{}\n{}".format(
                one, two, root / "gone")))
            first, second, gone = cohort.sessions
            self.assertEqual(first.status, C.CHOOSE_PROBE)
            summaries = {first.candidates[0][0]: C.read_project(first.candidates[0][0])}
            C.apply_choice(first, (first.candidates[0][0], "probeB"), summaries)
            first.animal = "Mouse 1"
            second.include = False
            second.selection_source = "manual"
            path = root / "c.dmapcohort"
            C.save_cohort(path, cohort, {"colour_by": "session", "merge_layers": False,
                                         "projections": "bogus"}, "/atlas")
            lines, saved, settings, atlas = C.read_cohort_file(path)
            self.assertEqual(settings, {"colour_by": "session", "merge_layers": False,
                                        "projections": True, "figure_width": None})
            self.assertEqual(atlas, "/atlas")
            again = C.load_cohort(lines)
            C.apply_saved(again.sessions, saved)
            a, b, c = again.sessions
            self.assertEqual((a.probe, a.animal, a.include), ("probeB", "Mouse 1", True))
            self.assertFalse(b.include)
            self.assertEqual(b.selection_source, "manual")
            self.assertEqual(c.status, C.FILE_MISSING)
            self.assertFalse(c.include)
            # The CLI reads it too and keeps the saved choices.
            out = root / "r"
            self.assertEqual(cohort_cli.main([str(path), "-o", str(out)]), 2)
            with open(out / "session_key.csv", newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual([(r["animal"], r["probe"]) for r in rows], [("Mouse 1", "probeB")])

    def test_rejects_other_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = write_project(Path(tmp) / "p.dmap", {"probeA": merged_probe(0.3, 1.8)})
            with self.assertRaises(ValueError):
                C.read_cohort_file(project)


class TestAtlasAndRegions(unittest.TestCase):
    def session(self, reference=REFERENCE, ml=0.3):
        data = merged_probe(ml, 1.8, reference=reference)
        session = C.Session(C.ListLine("x", Path("x")), animal="A", session="s",
                            status=C.INCLUDED, include=True)
        session.tracks = [C.track_from_object("p", data)]
        return session

    def test_atlas_groups(self):
        same, other = self.session(), self.session(dict(REFERENCE, sha256="cd" * 32))
        main = self.session()
        C.check_atlases([main, same, other])
        self.assertEqual(other.status, C.INCLUDED)          # same frame: kept, warned
        self.assertIn(C.ATLAS_NOT_VERIFIED, other.warnings)
        checked = [self.session(), self.session(dict(REFERENCE, sha256="cd" * 32))]
        calls = []
        C.check_atlases(checked, verify=lambda ref: calls.append(ref) or
                        ref["sha256"] == REFERENCE["sha256"])
        self.assertEqual([s.status for s in checked], [C.INCLUDED, C.DIFFERENT_ATLAS])
        self.assertEqual(len(calls), 2)

    def test_atlas_checks_every_shank_and_preserves_reference(self):
        main, exported, bad = self.session(), self.session(), self.session()
        for session in (exported, bad):
            session.tracks[0].atlas.reference = {}
        bad.tracks.append(self.session().tracks[0])
        bad.tracks[-1].atlas.bregma_herbs_vox = BREGMA + 1
        cohort = C.Cohort([exported, bad, main])
        cohort.check_atlases(lambda ref: True)
        self.assertEqual(bad.status, C.DIFFERENT_ATLAS)
        main.include = False
        self.assertEqual(C.cohort_atlas(cohort).reference_sha256, REFERENCE["sha256"])
        self.assertEqual(cohort.included, [exported])
        cohort.check_atlases(lambda ref: False)
        self.assertFalse(cohort.included)
        cohort.check_atlases(lambda ref: True)
        self.assertEqual(cohort.included, [exported])

    def test_contacts_distinguish_missing_from_zero_and_pool_shanks(self):
        first, missing = self.session(), self.session()
        first.tracks.append(self.session().tracks[0])
        missing.tracks[0].contact_structure_id = np.array([])
        first.tracks[0].contact_structure_id = np.array([1001, 1001])
        first.tracks[1].contact_structure_id = np.array([972])
        rows = R.contact_coverage(C.Cohort([first, missing]), C.Regions(LABELS), True)
        rows = {row["structure_id"]: row for row in rows}
        self.assertEqual((rows[972]["contact_sessions"], rows[972]["evaluable_sessions"],
                          rows[972]["included_sessions"]), (1, 1, 2))
        self.assertEqual((rows[56]["crossing_sessions"], rows[56]["contact_sessions"],
                          rows[56]["evaluable_sessions"]), (2, 0, 1))

    def test_exclusion_source(self):
        session = self.session()
        session.include = False
        session.warnings = [C.OUT_OF_DATE]
        cohort = C.Cohort([session])
        self.assertEqual(R.coverage_rows(cohort)[0]["status"], "out of date (default exclusion)")
        session.selection_source = "manual"
        self.assertEqual(R.coverage_rows(cohort)[0]["status"], "left out by choice")
        session.selection_source = "saved"
        self.assertEqual(R.coverage_rows(cohort)[0]["status"], "excluded in saved cohort")

    def test_saved_default_tick_follows_the_current_status(self):
        # Saved while out of date (left out by default), mapped again since.
        session = self.session()
        key = C._session_key(session.line.path, session.line.probe)
        saved = {key: {"animal": "Renamed", "session": "", "include": False,
                       "selection_source": "default"}}
        session.include = True
        C.apply_saved([session], saved)
        self.assertTrue(session.include)
        self.assertEqual((session.animal, session.selection_source), ("Renamed", "default"))
        # A tick the user set, or one from an older file, is put back.
        for source in ("manual", "saved"):
            session.include = True
            saved[key]["selection_source"] = source
            C.apply_saved([session], saved)
            self.assertFalse(session.include)
            self.assertEqual(session.selection_source, source)

    def test_crossings_touch_endpoints_and_coplanar_runs(self):
        points = np.array([[1., 0, 0], [0., 1, 0], [0., 2, 0], [0., 3, 0],
                           [1., 4, 0], [-1., 5, 0], [0., 6, 0]])
        np.testing.assert_allclose(R.crossings(points, 0, 0)[:, 1], [1, 3, 4.5, 6])

    def test_regions_and_segments(self):
        regions = C.Regions(LABELS)
        self.assertEqual(regions.area(1001), 972)       # PL5 -> PL
        self.assertEqual(regions.area(972), 972)        # PL stays (not a layer of Isocortex)
        track = self.session().tracks[0]
        merged = C.track_segments(track, regions, merge_layers=True)
        self.assertEqual([s[0] for s in merged], [972, 56])
        self.assertAlmostEqual(merged[0][1], 0.0)
        self.assertAlmostEqual(merged[-1][2], 4000.0)
        apart = C.track_segments(track, regions)
        self.assertEqual([s[0] for s in apart], [972, 1001, 56])
        total = sum(end - start for _r, start, end in apart)
        self.assertAlmostEqual(total, 4000.0)


class TestReport(unittest.TestCase):
    def test_report_preserves_input_identity_and_detects_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = export_folder(root, "private-animal", "session", {"p": merged_probe(0.3, 1.8)})
            cohort = C.load_cohort(C.parse_session_list(str(folder)))
            out = R.write_report(cohort, root / "out", pages=["key"]).folder
            private = json.loads((out / "cohort_report.json").read_text())
            self.assertEqual(len(private["sessions"][0]["inputs"]), 3)
            public = (out / "cohort_share.json").read_text()
            self.assertNotIn("private-animal", public)
            self.assertNotIn(tmp, public)
            next(folder.rglob("*_contacts.csv")).unlink()
            with self.assertRaisesRegex(ValueError, "Reload"):
                R.write_report(cohort, root / "again", pages=["key"])
            self.assertFalse((root / "again").exists())
            lines, saved = C.saved_choices(C.cohort_payload(cohort))
            again = C.load_cohort(lines)
            C.apply_saved(again.sessions, saved)
            self.assertFalse(again.included)

    def test_cli_writes_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for index, animal in enumerate(("IM-1", "IM-1", "IM-2")):
                session_folder(root, animal, "2025-01-0{}".format(index + 1),
                               {"probeA": merged_probe(0.3 + index * 0.1, 1.8)})
            listing = root / "sessions.txt"
            listing.write_text("\n".join([
                str(root / "IM-1" / "ePhys Sessions" / "2025-01-01"),
                str(root / "IM-1" / "ePhys Sessions" / "2025-01-02"),
                str(root / "IM-2" / "ePhys Sessions" / "2025-01-03"),
                str(root / "IM-9" / "missing")]), encoding="utf-8")
            out = root / "report"
            status = cohort_cli.main([str(listing), "-o", str(out)])
            self.assertEqual(status, 2)          # one session left out
            self.assertTrue((out / "cohort_report.pdf").stat().st_size > 1000)
            for name in ("session_key.csv", "coverage.csv", "region_summary.csv",
                         "track_regions.csv", "track_points.csv",
                         "figures/01_placement.svg", "figures/03_regions_along_tracks.pdf"):
                self.assertTrue((out / name).is_file(), name)
            with open(out / "session_key.csv", newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual([r["animal"] for r in rows], ["IM-1", "IM-1", "IM-2"])
            self.assertEqual(rows[2]["tip_ML_mm"], "0.5")
            self.assertEqual(rows[2]["tip_DV_mm"], "-4.0")
            with open(out / "coverage.csv", newline="") as stream:
                cover = list(csv.DictReader(stream))
            self.assertEqual([(r["animal"], r["status"]) for r in cover],
                             [("IM-9", C.FILE_MISSING)])
            with open(out / "region_summary.csv", newline="") as stream:
                regions = {r["acronym"]: r for r in csv.DictReader(stream)}
            self.assertEqual(regions["PL"]["sessions"], "3")
            self.assertEqual(regions["PL"]["animals"], "2")
            self.assertIn("contact_animals", regions["PL"])
            self.assertTrue((out / "figures/04_contact_coverage_01.svg").is_file())
            self.assertTrue((out / "contact_coverage.csv").is_file())
            record = json.loads((out / "cohort_report.json").read_text())
            self.assertEqual(record["tracks"], 3)
            self.assertEqual(record["outputs_sha256"]["contacts.csv"], R.sha256_file(out / "contacts.csv"))
            from unittest.mock import patch
            before = set(out.iterdir())
            with patch.object(R, "write_csv", side_effect=OSError("disk full")):
                self.assertEqual(cohort_cli.main([str(listing), "-o", str(out), "--pages", "key"]), 1)
            self.assertEqual(set(out.iterdir()), before)
            self.assertEqual(cohort_cli.main([str(listing), "-o", str(out), "--pages", "key"]), 2)
            again, = set(out.iterdir()) - before
            self.assertTrue((again / "cohort_report.pdf").is_file())
            self.assertFalse((again / "figures/01_placement.svg").exists())

    def test_vector_region_preserves_voxel_area_holes_and_islands(self):
        from matplotlib.path import Path as MplPath
        ids = np.ones((8, 7), dtype=int)
        ids[2:6, 2:5] = 0
        ids[3, 3] = 1
        ids[0, 0] = 2
        step = 0.025
        for region, path in R._region_paths(ids, [-1.5, 2.0], step).items():
            rings = np.split(path.vertices, np.flatnonzero(path.codes == MplPath.MOVETO)[1:])
            area = sum(np.dot(r[:-1, 0], r[1:, 1]) - np.dot(r[:-1, 1], r[1:, 0])
                       for r in rings) / 2
            self.assertAlmostEqual(area, (ids == region).sum() * step ** 2)
            if region == 1:
                self.assertEqual(len(rings), 3)

    def test_report_with_atlas_volume(self):
        labels = np.zeros(SHAPE, dtype=np.int32)
        labels[40:420, 40:500, 40:300] = 56
        labels[180:280, 280:400, 160:300] = 972
        atlas = R.ReportAtlas(labels, VOXEL, "synthetic")
        session = C.Session(C.ListLine("x", Path("x")), animal="A", session="s",
                            status=C.INCLUDED, include=True, probe="p")
        session.tracks = [C.track_from_object("p", merged_probe(0.3, 1.8))]
        cohort = C.Cohort([session])
        with tempfile.TemporaryDirectory() as tmp:
            result = R.write_report(cohort, tmp, atlas=atlas)
            self.assertTrue(result.pdf.is_file())
            import xml.etree.ElementTree as ET
            for svg in (result.folder / "figures").glob("*.svg"):
                root = ET.parse(svg).getroot()
                self.assertFalse(root.findall(".//{*}image"), svg.name)
                self.assertTrue(root.findall(".//{*}text"), svg.name)
            placement = (result.folder / "figures/01_placement.svg").read_text()
            self.assertIn("panel-0-region-", placement)
            self.assertIn("Track crosses this slice", placement)
        rgb, extent = R.slice_image(atlas, C.Regions(LABELS), "coronal", 1.8, BREGMA)
        self.assertEqual(rgb.shape, (SHAPE[2], SHAPE[0], 3))
        self.assertAlmostEqual(extent[0], -(BREGMA[0] + 0.5) * VOXEL / 1000)
        wrong = R.ReportAtlas(labels[:-1], VOXEL)
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(ValueError):
            R.write_report(cohort, tmp, atlas=wrong)

    def test_contacts_table(self):
        data = merged_probe(0.3, 1.8)
        session = C.Session(C.ListLine("x", Path("x")), animal="A", session="s",
                            status=C.INCLUDED, include=True, probe="p")
        session.tracks = [C.track_from_object("p", data)]
        rows = R.contact_rows(C.Cohort([session]), C.Regions(LABELS))
        contacts = data["reconstruction"]["coordinates"]["contacts"]
        self.assertEqual(len(rows), len(contacts["site_index"]))
        self.assertEqual([r["distance_from_tip_um"] for r in rows],
                         sorted(r["distance_from_tip_um"] for r in rows))
        self.assertEqual(sorted(r["site_index"] for r in rows),
                         sorted(int(i) for i in contacts["site_index"]))
        self.assertEqual({r["acronym"] for r in rows},
                         {C.Regions(LABELS).label(i) for i in contacts["structure_id"]})

    def test_pages_and_paper_figures(self):
        session = C.Session(C.ListLine("x", Path("x")), animal="A", session="s",
                            status=C.INCLUDED, include=True, probe="p")
        session.tracks = [C.track_from_object("p", merged_probe(0.3, 1.8))]
        cohort = C.Cohort([session])
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            out = R.write_report(cohort, out, pages=("depth", "key"), figure_width_mm=85).folder
            self.assertEqual(sorted(p.name for p in (out / "figures").iterdir()),
                             ["03_regions_along_tracks.pdf", "03_regions_along_tracks.svg"])
            self.assertTrue((out / "contacts.csv").is_file())
            svg = (out / "figures" / "03_regions_along_tracks.svg").read_text()
            width = float(svg.split('width="', 1)[1].split("pt", 1)[0])
            self.assertAlmostEqual(width / 72 * 25.4, 85, places=3)
            self.assertNotIn("Regions along each track", svg)   # no page title
            from matplotlib.backends.backend_pdf import PdfPages  # noqa: F401
            record = json.loads((out / "cohort_report.json").read_text())
            self.assertEqual(record["settings"]["pages"], ["depth", "key"])
            with self.assertRaises(ValueError):
                R.write_report(cohort, out, pages=("nope",))
            with self.assertRaises(ValueError):
                R.write_report(cohort, out, figure_width_mm=10)

    def test_cli_check_writes_nothing(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            session_folder(root, "IM-1", "2025-01-01", {"probeA": merged_probe(0.3, 1.8)})
            listing = root / "sessions.txt"
            listing.write_text("\n".join([str(root / "IM-1" / "ePhys Sessions" / "2025-01-01"),
                                          str(root / "IM-9" / "missing")]), encoding="utf-8")
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed):
                status = cohort_cli.main([str(listing), "--check"])
            self.assertEqual(status, 2)
            text = printed.getvalue()
            self.assertIn("1 of 2 sessions would be in the report", text)
            self.assertIn("OUT", text)
            self.assertFalse((root / "cohort report").exists())
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                cohort_cli.main([str(listing), "--pages", "nope"])

    def test_colours_never_generated(self):
        sessions = []
        for index in range(10):
            session = C.Session(C.ListLine("x", Path("x")), animal="A{}".format(index),
                                status=C.INCLUDED, include=True)
            session.tracks = [C.track_from_object("p", merged_probe(0.3, 1.8))]
            sessions.append(session)
        style = R.Style().assign(C.Cohort(sessions))
        pairs = [style.colours["A{}".format(i)] for i in range(10)]
        self.assertTrue(all(colour in R.SERIES for colour, _m in pairs))
        self.assertEqual(len(set(pairs)), 10)


if __name__ == "__main__":
    unittest.main()
