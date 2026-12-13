"""Verify the exact distribution in a clean working directory before promotion."""

import argparse
import json
import os
import re
from pathlib import Path
import runpy
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = runpy.run_path(str(ROOT / "driftlessmap" / "version.py"))["__version__"]


def check_tag(tag):
    # A failed build keeps its immutable tag. Rebuilds before publication
    # use SemVer build metadata without changing the Python package version.
    if not re.fullmatch(re.escape("v" + VERSION) + r"(?:[+]build[.][1-9][0-9]*)?", tag):
        raise ValueError(f"Tag {tag!r} does not match v{VERSION}")


def smoke(executable):
    executable = Path(executable).resolve()
    with tempfile.TemporaryDirectory() as work:
        for flag, name in [("--v2", "preview"), ("--classic", "classic")]:
            output = Path(work) / name
            subprocess.run([str(executable), flag, "--check-install", str(output)],
                           cwd=work, check=True, timeout=180)
            record = json.loads((output / "check.json").read_text(encoding="utf-8"))
            if record != {"version": VERSION, "interface": name,
                          "shape": [192, 320, 3], "embedded": True}:
                raise ValueError(f"Unexpected result for {name}: {record}")
            for suffix in ("pdf", "dmap"):
                if not (output / f"orientation.{suffix}").stat().st_size:
                    raise ValueError(f"Empty {suffix} from {name}")
            print(record)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--executable")
    args = parser.parse_args()
    if os.environ.get("GITHUB_REF_TYPE") == "tag":
        check_tag(os.environ["GITHUB_REF_NAME"])
    if args.executable:
        smoke(args.executable)
