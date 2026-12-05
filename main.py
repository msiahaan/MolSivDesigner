"""Entry point for MolSivDesigner native desktop application."""

from __future__ import annotations

import ctypes
import sys
from pathlib import Path

# Ensure src/ is on sys.path when launched directly via `python main.py`
if not getattr(sys, "frozen", False):
    SRC_DIR = Path(__file__).resolve().parent / "src"
    if str(SRC_DIR) not in sys.path:
        sys.path.insert(0, str(SRC_DIR))

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from molsiv_designer import __version__
from molsiv_designer.models.project import ProjectData
from molsiv_designer.resources import get_app_icon_path
from molsiv_designer.ui.main_window import MainWindow


def _set_windows_app_id() -> None:
    """Assign an explicit Windows AppUserModelID so taskbar displays our custom icon."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            f"ProcessEngineeringTools.MolSivDesigner.{__version__}"
        )
    except Exception:  # noqa: BLE001
        pass


def _run_smoke_test(window: MainWindow, pdf_out: Path | None = None) -> int:
    """Headless/non-interactive verification used during packaging CI checks."""
    assert window.last_result is not None, "Calculation pipeline did not produce results"
    assert window.last_result.sizing.total_sieve_per_bed_kg > 0, "Invalid sieve mass"
    window.open_user_guide_window()
    assert window._user_guide_dialog is not None
    assert window._user_guide_dialog.chapter_list.count() >= 8, "USER_GUIDE.md failed to load"
    window._user_guide_dialog.close()
    if pdf_out is not None:
        from molsiv_designer.reports.exporter import export_datasheet_pdf

        export_datasheet_pdf(window.project, window.last_result, pdf_out)
        assert pdf_out.exists() and pdf_out.stat().st_size > 1500, "PDF export failed"
    window.close()
    return 0


def main() -> int:
    _set_windows_app_id()

    args = sys.argv[1:]
    smoke_test = "--smoke-test" in args
    smoke_pdf: Path | None = None
    file_to_open: Path | None = None

    i = 0
    while i < len(args):
        arg = args[i]
        if arg == "--smoke-test":
            i += 1
            continue
        if arg == "--smoke-pdf" and i + 1 < len(args):
            smoke_pdf = Path(args[i + 1])
            i += 2
            continue
        if not arg.startswith("-") and file_to_open is None:
            candidate = Path(arg)
            if candidate.exists() and candidate.is_file():
                file_to_open = candidate
        i += 1

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName("MolSivDesigner")
    app.setApplicationVersion(__version__)
    app.setOrganizationName("ProcessEngineeringTools")

    icon_path = get_app_icon_path()
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    initial_project: ProjectData | None = None
    load_error: str | None = None
    if file_to_open is not None:
        try:
            initial_project = ProjectData.load_from_file(file_to_open)
        except Exception as exc:  # noqa: BLE001
            load_error = str(exc)

    window = MainWindow(project=initial_project)
    if file_to_open is not None and initial_project is not None:
        window.current_file_path = file_to_open

    if smoke_test:
        return _run_smoke_test(window, pdf_out=smoke_pdf)

    window.showMaximized()
    if load_error is not None and file_to_open is not None:
        QMessageBox.warning(
            window,
            "Could Not Open Project File",
            f"Failed to load '{file_to_open.name}':\n{load_error}",
        )
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
