import sys

from .interfaces import PREVIEW_FLAGS, requested_interface, without_interface_flags
from .version import __version__


def run():
    arguments = sys.argv[1:]
    if "--check-install" in arguments:
        from .install_check import check
        args = without_interface_flags(sys.argv)[1:]
        if len(args) != 2 or args[0] != "--check-install":
            raise SystemExit("Usage: driftlessmap [--classic] --check-install NEW_DIRECTORY")
        return check(args[1], requested_interface())
    # A plain --version prints only the version, whichever interface is the default.
    if (any(argument in {"--version", "-V"} for argument in arguments)
            and not any(argument in PREVIEW_FLAGS for argument in arguments)):
        print(__version__)
        return 0
    if requested_interface() == "preview":
        from .v2 import main as preview_main

        return preview_main(without_interface_flags(sys.argv))

    from .app import main

    sys.argv = without_interface_flags(sys.argv)
    return main()
