"""Exercise a packaged installation, isolated from user settings."""

import json
import os
from pathlib import Path

from .version import __version__


def check(destination, interface):
    """Create a new example directory and leave a receipt only on success."""
    root = Path(destination).absolute()
    root.mkdir()
    os.environ["DRIFTLESSMAP_CONFIG_DIR"] = str(root / "settings")
    from PyQt6.QtCore import QSettings
    from PyQt6.QtWidgets import QApplication
    import cv2
    import numpy as np
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib.figure import Figure

    app = QApplication(["DriftlessMap"])
    if interface == "classic":
        from .app import DriftlessMap
        window = engine = DriftlessMap()
    else:
        from .v2.shell import V2Window
        window = V2Window(QSettings(str(root / "check.ini"), QSettings.Format.IniFormat))
        engine = window.engine
    window.show()
    app.processEvents()

    # An asymmetric test pattern makes a flip or transpose obvious.
    image = np.zeros((192, 320, 3), dtype=np.uint8)
    image[16:80, 16:80, 2] = 255
    image[112:176, 192:304, 1] = 255
    image[88:104, 152:168, 0] = 255
    source = root / "orientation.png"
    project = root / "orientation.dmap"
    if not cv2.imwrite(str(source), image) or not engine.load_single_image_file(str(source), ".png"):
        raise RuntimeError("Cannot load the orientation pattern")
    expected = engine.image_view.current_img.copy()
    if not engine.save_project_called(path=str(project)):
        raise RuntimeError("Cannot save the example project")
    source.unlink()
    from .app import DriftlessMap
    reopened = DriftlessMap()
    reopened.open_project_file(str(project))
    if not np.array_equal(reopened.image_view.current_img, expected):
        raise RuntimeError("Embedded project image did not round-trip")
    figure = Figure(figsize=(5, 3))
    figure.subplots().imshow(image[:, :, ::-1])
    with PdfPages(root / "orientation.pdf") as pdf:
        pdf.savefig(figure)
    (root / "check.json").write_text(json.dumps({
        "version": __version__, "interface": interface,
        "shape": list(expected.shape), "embedded": True,
    }), encoding="utf-8")
    from PyQt6.QtCore import QTimer
    window.hide()
    for widget in (reopened, window):
        widget.deleteLater()
    QTimer.singleShot(0, app.quit)
    return app.exec()
