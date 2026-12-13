"""Summarize only the crashing thread from an Apple CI runner's diagnostic reports."""
import json
from pathlib import Path


def main():
    folder = Path.home() / "Library/Logs/DiagnosticReports"
    for path in folder.glob("DriftlessMap*.ips"):
        with path.open() as stream:
            stream.readline()
            report = json.load(stream)
        print(report.get("exception"))
        for thread in report["threads"]:
            if thread.get("triggered"):
                for frame in thread["frames"][:35]:
                    image = report["usedImages"][frame["imageIndex"]]
                    print(image.get("name"), frame.get("symbol", frame.get("imageOffset")))


if __name__ == "__main__":
    main()
