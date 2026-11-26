"""Entry point for MolSivDesigner native desktop application."""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure src/ is on sys.path when launched directly via `python main.py`
SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from PySide6.QtWidgets import QApplication

from molsiv_designer.ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName("MolSivDesigner")
    app.setOrganizationName("ProcessEngineeringTools")

    window = MainWindow()
    window.showMaximized()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
