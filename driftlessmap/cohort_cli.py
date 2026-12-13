"""``driftlessmap-cohort``: a cohort report from a session list, without the GUI.

Exit status 0: every listed session is in the report; 2: the report was
written but some sessions were left out (see coverage.csv); 1: no report.
With ``--check`` nothing is written: each session's status is printed, and
the exit status says whether all of them would be in the report (0) or not (2).
"""

import argparse
import sys
from pathlib import Path

from . import cohort as C
from . import cohort_report as R


def _progress(done, total, text):
    if text:
        print("[{}/{}] {}".format(done + 1, total, text), file=sys.stderr, flush=True)
    return True


def build_parser():
    parser = argparse.ArgumentParser(
        prog="driftlessmap-cohort",
        description="Gather the built probes of many DriftlessMap projects into one report.")
    parser.add_argument("session_list", help="Text file: one project file or session folder "
                        "per line, optionally followed by ' :: ' and the probe's name; or a "
                        "saved cohort (.dmapcohort).")
    parser.add_argument("-o", "--output", help="Report folder (default: 'cohort report' "
                        "beside the list).")
    parser.add_argument("--atlas", help="Processed atlas folder, for anatomy behind the "
                        "tracks; verified against the projects' atlas.")
    parser.add_argument("--colour-by", choices=("animal", "session"), default=None,
                        help="Colour tracks by animal (default) or session.")
    parser.add_argument("--keep-layers", action="store_true", default=None,
                        help="Show cortical layers apart (default: merged into their area).")
    parser.add_argument("--root", action="append", default=None, metavar="FOLDER",
                        help="Where to look for paths written on another computer (for "
                        "example the folder a Windows drive Y: is mounted at); may be "
                        "repeated. Default: every mounted volume or drive.")
    parser.add_argument("--include-out-of-date", action="store_true",
                        help="Include probes that are out of date in their project.")
    parser.add_argument("--no-cache", action="store_true",
                        help="List every folder again instead of using what the last "
                        "search found in folders that have not changed.")
    parser.add_argument("--check", action="store_true",
                        help="Only list each session's status (and why some would be "
                        "left out); write nothing.")
    parser.add_argument("--pages", default=None, metavar="NAMES",
                        help="Comma-separated report pages, among {} (default: all). "
                        "The tables (CSV) are always written.".format(", ".join(R.PAGES)))
    parser.add_argument("--figure-width", type=float, default=None, metavar="MM",
                        help="Write the figure files for a paper, about this many mm wide "
                        "(for example 85 or 180), without page titles and notes.")
    return parser


def _pages(text):
    if text is None:
        return None
    pages = tuple(name.strip() for name in text.split(",") if name.strip())
    unknown = [name for name in pages if name not in R.PAGES]
    if unknown or not pages:
        raise ValueError("unknown page {}; choose among {}".format(
            ", ".join(unknown) or "(none)", ", ".join(R.PAGES)))
    return pages


def print_check(cohort, stream=None):
    """One line per session: whether it is in, its probe and project, and why not."""
    stream = stream or sys.stdout
    width = max((len(s.label) for s in cohort.sessions), default=0)
    for session in cohort.sessions:
        if session in cohort.included:
            state = "in"
        elif session.is_problem:
            state = "OUT"
        else:
            state = "off"
        reason = session.detail if session.is_problem else "; ".join(session.warnings)
        print("{:3}  {:{}}  {}  {}{}".format(
            state, session.label, width, session.probe or "-",
            session.project or session.line.path, "  ({})".format(reason) if reason else ""),
            file=stream)
    print("{} of {} sessions would be in the report ({} tracks).".format(
        len(cohort.included), len(cohort.sessions), len(cohort.tracks)), file=stream)


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        pages = _pages(args.pages)
        if args.figure_width is not None:
            R.check_paper_width(args.figure_width)
    except ValueError as exc:
        parser.error(str(exc))
    list_path = Path(args.session_list)
    saved, settings, atlas_folder = {}, C.clean_settings(None), None
    try:
        if list_path.suffix.lower() == C.COHORT_SUFFIX:
            lines, saved, settings, atlas_folder = C.read_cohort_file(list_path, args.root)
        else:
            lines = C.read_session_list(list_path, args.root)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print("Cannot read {}: {}".format(list_path, exc), file=sys.stderr)
        return 1
    if not lines:
        print("{} lists no sessions.".format(list_path), file=sys.stderr)
        return 1
    cohort = C.load_cohort(lines, progress=_progress,
                           folders=None if args.no_cache or args.check else C.FolderCache.default())
    cohort.source = list_path
    C.apply_saved(cohort.sessions, saved)
    if args.atlas is None and atlas_folder and Path(atlas_folder).is_dir():
        args.atlas = atlas_folder
    if args.include_out_of_date:
        for session in cohort.sessions:
            if session.status == C.INCLUDED and any(w.startswith(C.OUT_OF_DATE) for w in session.warnings):
                session.include = True
                session.selection_source = "manual"
    atlas = None
    if args.atlas:
        cohort.check_atlases(verify=R.verify_atlas(args.atlas))
        if cohort.tracks and not args.check:
            print("Reading the atlas volume ...", file=sys.stderr, flush=True)
            atlas = R.ReportAtlas.load(args.atlas, cohort.reference_atlas.voxel_size_um)
    else:
        cohort.check_atlases()
    if args.check:
        print_check(cohort)
        return 0 if len(cohort.included) == len(cohort.sessions) else 2
    if not cohort.tracks:
        for session in cohort.sessions:
            print("  {}: {} {}".format(session.line.path, session.status, session.detail),
                  file=sys.stderr)
        print("No session has a usable probe track; no report written.", file=sys.stderr)
        return 1
    output = Path(args.output) if args.output else list_path.parent / "cohort report"
    style = R.Style(colour_by=args.colour_by or settings["colour_by"],
                    merge_layers=(not args.keep_layers) if args.keep_layers is not None
                    else settings["merge_layers"])
    try:
        result = R.write_report(cohort, output, atlas=atlas, style=style, pages=pages,
                                figure_width_mm=args.figure_width or settings["figure_width"])
    except (OSError, ValueError) as exc:
        print("Report failed: {}".format(exc), file=sys.stderr)
        return 1
    print("Report: {}".format(result.pdf))
    print("{} of {} sessions included ({} tracks).".format(
        result.included, result.listed, len(cohort.tracks)))
    left_out = [s for s in cohort.sessions if s not in cohort.included]
    for session in left_out:
        print("  left out: {} {}: {}".format(session.animal, session.session,
                                             session.status if session.is_problem
                                             else "; ".join(session.warnings)))
    return 2 if left_out else 0


if __name__ == "__main__":
    sys.exit(main())
