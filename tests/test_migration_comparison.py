import tempfile
import unittest
from pathlib import Path

from tests.compare_migration import compare


class MigrationComparisonTests(unittest.TestCase):
    def test_units_and_exact_labels(self):
        with tempfile.TemporaryDirectory() as folder:
            old, new = Path(folder) / "a", Path(folder) / "b"
            old.mkdir()
            new.mkdir()
            with self.assertRaises(ValueError):
                compare(old, new, 0)
            header = "site_index,structure_id,ML_mm,depth_um,software_version\n"
            (old / "p.csv").write_text(header + "0,123,1,1000,1\n")
            output = new / "p.csv"
            output.write_text(header + "0,123,1.0001,999.9,2\n")
            self.assertEqual(compare(old, new, 0.11)["rows"], {"p.csv": 1})
            with self.assertRaises(ValueError):
                compare(old, new, 0.09)
            for row in ["0,124,1,1000,2", "1,123,1,1000,2", "0,123,nan,1000,2", ""]:
                output.write_text(header + row)
                with self.assertRaises(ValueError):
                    compare(old, new, 1)
