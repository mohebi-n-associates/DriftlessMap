"""Compare two probe export directories without changing either one."""

import argparse
import csv
from itertools import zip_longest
import json
import math
from pathlib import Path


def _exports(root):
    return {path.relative_to(root) for path in root.rglob("*.csv") if path.is_file()}


def _equal(field, old, new, tolerance_um):
    if field == "software_version":
        return True
    if not field.endswith(("_mm", "_um")) or not old or not new:
        return old == new
    try:
        left, right = float(old), float(new)
    except ValueError:
        return False
    scale = 1000 if field.endswith("_mm") else 1
    return math.isfinite(left) and math.isfinite(right) and abs(left - right) * scale <= tolerance_um


def compare(before, after, tolerance_um):
    """Require matching file sets, headers, row order, labels and site IDs."""
    if not math.isfinite(tolerance_um) or tolerance_um < 0:
        raise ValueError("Specify a finite, nonnegative tolerance in micrometres.")
    expected, actual = _exports(before), _exports(after)
    if not expected or expected != actual:
        raise ValueError("Empty baseline or different CSV sets. Differing files: " +
                         ", ".join(map(str, sorted(expected ^ actual))))
    counts = {}
    for name in sorted(expected):
        with (before / name).open(encoding="utf-8-sig", newline="") as left, \
                (after / name).open(encoding="utf-8-sig", newline="") as right:
            a, b = csv.reader(left), csv.reader(right)
            header = next(a, None)
            if not header or header != next(b, None) or len(set(header)) != len(header):
                raise ValueError(f"{name} has missing, duplicate or different columns")
            count = 0
            for count, (x, y) in enumerate(zip_longest(a, b), 1):
                if x is None or y is None or len(x) != len(header) or len(y) != len(header):
                    raise ValueError(f"{name} has missing or malformed data row {count}")
                for field, old, new in zip(header, x, y):
                    if not _equal(field, old, new, tolerance_um):
                        raise ValueError(f"{name} row {count}, {field} differs")
            counts[str(name)] = count
    if not any(counts.values()):
        raise ValueError("No data rows to compare")
    return {"rows": counts, "absolute_tolerance_um": tolerance_um}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--tolerance-um", type=float, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(compare(args.before, args.after, args.tolerance_um), indent=2))
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
