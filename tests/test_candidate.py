import runpy
import unittest
from pathlib import Path

from driftlessmap.version import __version__


class CandidateTests(unittest.TestCase):
    def test_release_tag_must_match_source(self):
        helpers = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                                     "packaging" / "check_candidate.py"))
        helpers["check_tag"]("v" + __version__)
        helpers["check_tag"]("v" + __version__ + "+build.2")
        for tag in ("v0.0.0", "main", __version__, "v" + __version__ + "+other",
                    "v" + __version__ + "+build.0", "v0.0.0+build.2"):
            with self.assertRaises(ValueError):
                helpers["check_tag"](tag)
