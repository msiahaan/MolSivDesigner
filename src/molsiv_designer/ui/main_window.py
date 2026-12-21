"""Main application window for MolSivDesigner (Modern SaaS Split-Dashboard with Light & Dark Mode)."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from molsiv_designer.engine import evaluate_project
from molsiv_designer.models.project import ProjectData
from molsiv_designer.models.results import FullEvaluationResult
from molsiv_designer.reports.exporter import export_datasheet_pdf
from molsiv_designer.ui.theme import apply_card_shadow, get_app_stylesheet, guard_combobox
from molsiv_designer.ui.widgets.composition_table import CompositionPanel
from molsiv_designer.ui.widgets.feed_panel import FeedPanel
from molsiv_designer.ui.widgets.results_panel import ResultsPanel
from molsiv_designer.ui.widgets.user_guide_dialog import UserGuideDialog
from molsiv_designer.ui.widgets.vessel_cycle_panel import VesselCyclePanel


class MainWindow(QMainWindow):
    """MolSivDesigner Modern SaaS Web-App Style Main Window with Light & Dark Mode."""

    def __init__(self, project: Optional[ProjectData] = None) -> None:
        super().__init__()
        self.project = project or ProjectData()
        self.last_result: Optional[FullEvaluationResult] = None
        self.current_file_path: Optional[Path] = None
        self.theme_mode: str = "LIGHT"
        self._user_guide_dialog: Optional[UserGuideDialog] = None

        self.setWindowTitle("MolSivDesigner — Molecular Sieve Dehydration Sizing Studio")
        self._fit_to_available_screen()
        self.setStyleSheet(get_app_stylesheet(self.theme_mode))

        self._build_ui()
        self.recalculate()

    def _fit_to_available_screen(self) -> None:
        """Size window to fit cleanly within the user's available desktop work area."""
        screen = self.screen()
        if screen is not None:
            avail = screen.availableGeometry()
            target_w = min(1460, max(1100, int(avail.width() * 0.96)))
            target_h = min(900, max(700, int(avail.height() * 0.94)))
            self.resize(target_w, target_h)
            self.move(
                avail.x() + (avail.width() - target_w) // 2,
                avail.y() + (avail.height() - target_h) // 2,
            )
        else:
            self.resize(1360, 800)

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(14, 8, 14, 10)
        root_layout.setSpacing(8)

        # 1. Top SaaS Navigation Bar
        self.navbar = QFrame()
        self.navbar.setObjectName("navbar")
        apply_card_shadow(self.navbar, self.theme_mode)
        nav_layout = QHBoxLayout(self.navbar)
        nav_layout.setContentsMargins(10, 6, 10, 6)
        nav_layout.setSpacing(6)

        # Brand Logo Pill + Title
        logo_badge = QLabel("◆")
        logo_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_badge.setFixedSize(34, 34)
        logo_badge.setStyleSheet(
            "background-color: #4f46e5; color: #ffffff; border-radius: 9px; font-size: 14pt; font-weight: 900;"
        )
        nav_layout.addWidget(logo_badge)

        brand_col = QVBoxLayout()
        brand_col.setSpacing(0)
        title_lbl = QLabel("MolSivDesigner")
        title_lbl.setObjectName("cardTitle")
        subtitle_lbl = QLabel("Molecular Sieve Gas Dehydration Studio • GPSA Ch. 20")
        subtitle_lbl.setObjectName("cardSubtitle")
        subtitle_lbl.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        brand_col.addWidget(title_lbl)
        brand_col.addWidget(subtitle_lbl)
        nav_layout.addLayout(brand_col, 1)

        # Light / Dark Mode Switcher Pill Button
        self.theme_btn = QPushButton("🌙 Dark")
        self.theme_btn.setObjectName("secondaryBtn")
        self.theme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.theme_btn.setToolTip("Toggle between Light Mode and Dark Mode")
        self.theme_btn.clicked.connect(self.toggle_theme)
        nav_layout.addWidget(self.theme_btn)

        # Unit System Switcher (Default: Metric Engineering)
        self.uom_combo = QComboBox()
        guard_combobox(self.uom_combo, 120)
        self.uom_combo.addItem("Metric Engineering (bar(g), °C, Sm³/h, mm)", "METRIC")
        self.uom_combo.addItem("US Field Units (psig, °F, MMSCFD, ft)", "US_FIELD")
        idx = self.uom_combo.findData(self.project.unit_system)
        if idx >= 0:
            self.uom_combo.setCurrentIndex(idx)
        self.uom_combo.currentIndexChanged.connect(self._on_unit_system_changed)
        nav_layout.addWidget(self.uom_combo)

        # Action Buttons
        self.new_btn = QPushButton("New")
        self.new_btn.setObjectName("secondaryBtn")
        self.new_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.open_btn = QPushButton("Open")
        self.open_btn.setObjectName("secondaryBtn")
        self.open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_btn = QPushButton("Save")
        self.save_btn.setObjectName("secondaryBtn")
        self.save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.user_guide_btn = QPushButton("📖 User Guide")
        self.user_guide_btn.setObjectName("secondaryBtn")
        self.user_guide_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.user_guide_btn.setToolTip("Open the formatted MolSivDesigner User Guide & Engineering Manual")
        self.calc_details_btn = QPushButton("Calculations ↗")
        self.calc_details_btn.setObjectName("detailsBtn")
        self.calc_details_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.export_btn = QPushButton("Export PDF")
        self.export_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        self.new_btn.clicked.connect(self.action_new_project)
        self.open_btn.clicked.connect(self.action_open_project)
        self.save_btn.clicked.connect(self.action_save_project)
        self.user_guide_btn.clicked.connect(self.open_user_guide_window)
        self.export_btn.clicked.connect(self.action_export_datasheet)

        nav_layout.addWidget(self.new_btn)
        nav_layout.addWidget(self.open_btn)
        nav_layout.addWidget(self.save_btn)
        nav_layout.addWidget(self.user_guide_btn)
        nav_layout.addWidget(self.calc_details_btn)
        nav_layout.addWidget(self.export_btn)
        root_layout.addWidget(self.navbar)

        # 2. Main Split-Dashboard Workspace:
        # Left Input Sidebar (35% width, Segmented Pill Tabs) | Right Hero Dashboard (65% width)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(12)
        splitter.setChildrenCollapsible(False)

        # Left Input Sidebar Container
        left_pane = QWidget()
        left_pane.setMinimumWidth(380)
        left_layout = QVBoxLayout(left_pane)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(10)

        # Segmented Pill Tab Bar
        self.seg_bar = QFrame()
        self.seg_bar.setObjectName("webCard")
        apply_card_shadow(self.seg_bar, self.theme_mode)
        seg_layout = QHBoxLayout(self.seg_bar)
        seg_layout.setContentsMargins(6, 6, 6, 6)
        seg_layout.setSpacing(6)

        self.tab_process_btn = QPushButton("⚡  1. Process & Vessel Setup")
        self.tab_process_btn.setObjectName("segTabBtn")
        self.tab_process_btn.setProperty("active", "true")
        self.tab_process_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        self.tab_comp_btn = QPushButton("🧪  2. Gas Composition (16+)")
        self.tab_comp_btn.setObjectName("segTabBtn")
        self.tab_comp_btn.setProperty("active", "false")
        self.tab_comp_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        self.tab_process_btn.clicked.connect(lambda: self.switch_input_tab(0))
        self.tab_comp_btn.clicked.connect(lambda: self.switch_input_tab(1))

        seg_layout.addWidget(self.tab_process_btn, 1)
        seg_layout.addWidget(self.tab_comp_btn, 1)
        left_layout.addWidget(self.seg_bar)

        # Stacked Input Pages
        self.input_stack = QStackedWidget()

        # Page 0: Process & Vessel Inputs + Quick Gas Summary Chip (Responsive vertical scroll for laptop displays)
        page0_scroll = QScrollArea()
        page0_scroll.setWidgetResizable(True)
        page0_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        page0_widget = QWidget()
        page0_layout = QVBoxLayout(page0_widget)
        page0_layout.setContentsMargins(0, 0, 2, 0)
        page0_layout.setSpacing(10)

        self.feed_panel = FeedPanel(self.project)
        self.vessel_panel = VesselCyclePanel(self.project)

        # Quick Gas Composition Summary Card on Page 0 with 1-click jump to Tab 2
        self.quick_gas_card = QFrame()
        self.quick_gas_card.setObjectName("webCard")
        apply_card_shadow(self.quick_gas_card, self.theme_mode)
        qg_layout = QHBoxLayout(self.quick_gas_card)
        qg_layout.setContentsMargins(14, 10, 14, 10)
        self.quick_gas_label = QLabel("Gas Mixture: MW 18.33 • SG 0.633")
        self.quick_gas_label.setObjectName("cardSubtitle")
        self.quick_gas_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        edit_gas_btn = QPushButton("Edit Gas →")
        edit_gas_btn.setObjectName("pillBtn")
        edit_gas_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        edit_gas_btn.clicked.connect(lambda: self.switch_input_tab(1))
        qg_layout.addWidget(self.quick_gas_label, 1)
        qg_layout.addWidget(edit_gas_btn)

        page0_layout.addWidget(self.feed_panel)
        page0_layout.addWidget(self.vessel_panel)
        page0_layout.addWidget(self.quick_gas_card)
        page0_layout.addStretch()
        page0_scroll.setWidget(page0_widget)

        # Page 1: Full-Height Modern Web Gas Composition Card
        self.comp_panel = CompositionPanel(self.project)

        self.input_stack.addWidget(page0_scroll)
        self.input_stack.addWidget(self.comp_panel)
        left_layout.addWidget(self.input_stack, 1)

        # Right Main Dashboard (65% width)
        self.results_panel = ResultsPanel()
        self.results_panel.setMinimumWidth(520)
        self.calc_details_btn.clicked.connect(self.results_panel.open_calculation_details_window)

        self.feed_panel.changed.connect(self.recalculate)
        self.comp_panel.changed.connect(self.recalculate)
        self.vessel_panel.changed.connect(self.recalculate)

        splitter.addWidget(left_pane)
        splitter.addWidget(self.results_panel)
        splitter.setStretchFactor(0, 35)
        splitter.setStretchFactor(1, 65)
        splitter.setSizes([430, 820])
        root_layout.addWidget(splitter, 1)

    def switch_input_tab(self, index: int) -> None:
        """Switch the left input sidebar between '1. Process & Vessel' and '2. Gas Composition'."""
        self.input_stack.setCurrentIndex(index)
        self.tab_process_btn.setProperty("active", "true" if index == 0 else "false")
        self.tab_comp_btn.setProperty("active", "true" if index == 1 else "false")
        self.tab_process_btn.style().unpolish(self.tab_process_btn)
        self.tab_process_btn.style().polish(self.tab_process_btn)
        self.tab_comp_btn.style().unpolish(self.tab_comp_btn)
        self.tab_comp_btn.style().polish(self.tab_comp_btn)

    def toggle_theme(self) -> None:
        """Toggle between Light Mode and Dark Mode."""
        new_mode = "DARK" if self.theme_mode == "LIGHT" else "LIGHT"
        self.set_theme(new_mode)

    def set_theme(self, mode: str) -> None:
        """Apply Light Mode or Dark Mode across the entire application."""
        self.theme_mode = mode.upper()
        self.setStyleSheet(get_app_stylesheet(self.theme_mode))
        if self.theme_mode == "DARK":
            self.theme_btn.setText("☀ Light")
        else:
            self.theme_btn.setText("🌙 Dark")

        apply_card_shadow(self.navbar, self.theme_mode)
        apply_card_shadow(self.seg_bar, self.theme_mode)
        apply_card_shadow(self.quick_gas_card, self.theme_mode)
        self.feed_panel.set_theme(self.theme_mode)
        self.vessel_panel.set_theme(self.theme_mode)
        self.comp_panel.set_theme(self.theme_mode)
        self.results_panel.set_theme(self.theme_mode)
        if self._user_guide_dialog is not None:
            self._user_guide_dialog.set_theme(self.theme_mode)

    def open_user_guide_window(self) -> None:
        """Open the dedicated formatted User Guide & Engineering Manual window."""
        if self._user_guide_dialog is None:
            self._user_guide_dialog = UserGuideDialog(self, theme_mode=self.theme_mode)
        else:
            self._user_guide_dialog.set_theme(self.theme_mode)
        self._user_guide_dialog.show()
        self._user_guide_dialog.raise_()
        self._user_guide_dialog.activateWindow()

    def recalculate(self) -> None:
        """Run full GPSA Ch. 20 calculation pipeline and refresh all UI cards."""
        res = evaluate_project(self.project)
        self.last_result = res

        self.feed_panel.update_from_thermo(res.thermo)
        self.comp_panel.update_from_thermo(res.thermo)
        self.vessel_panel.update_from_results(res.hydraulics, res.regen)
        self.results_panel.update_results(self.project, res)

        n_comp = sum(1 for v in res.thermo.mole_fractions.values() if v > 1e-6)
        self.quick_gas_label.setText(
            f"<b>Active Gas ({n_comp} comps):</b> MW {res.thermo.mw_mix:.2f}  •  "
            f"SG {res.thermo.sg_mix:.3f}  •  Z {res.thermo.z_factor:.3f}"
        )

    def _on_unit_system_changed(self) -> None:
        new_sys = str(self.uom_combo.currentData())
        self.feed_panel.switch_unit_system(new_sys)
        self.vessel_panel.switch_unit_system(new_sys)
        self.recalculate()

    def _reload_all_panels(self) -> None:
        idx = self.uom_combo.findData(self.project.unit_system)
        if idx >= 0:
            self.uom_combo.blockSignals(True)
            self.uom_combo.setCurrentIndex(idx)
            self.uom_combo.blockSignals(False)
        self.feed_panel.project = self.project
        self.comp_panel.project = self.project
        self.vessel_panel.project = self.project
        self.feed_panel.load_from_project()
        self.comp_panel.rebuild_table()
        self.vessel_panel.load_from_project()
        self.recalculate()

    def action_new_project(self) -> None:
        self.project = ProjectData()
        self.current_file_path = None
        self._reload_all_panels()

    def action_open_project(self) -> None:
        path_str, _ = QFileDialog.getOpenFileName(
            self,
            "Open MolSivDesigner Project",
            "",
            "MolSiv Project Files (*.msiv *.json);;All Files (*)",
        )
        if not path_str:
            return
        try:
            self.project = ProjectData.load_from_file(path_str)
            self.current_file_path = Path(path_str)
            self._reload_all_panels()
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Error Opening Project", f"Could not load project file:\n{exc}")

    def action_save_project(self) -> None:
        default_name = str(self.current_file_path or "dehydration_case.msiv")
        path_str, _ = QFileDialog.getSaveFileName(
            self,
            "Save MolSivDesigner Project",
            default_name,
            "MolSiv Project Files (*.msiv);;JSON Files (*.json)",
        )
        if not path_str:
            return
        try:
            self.project.save_to_file(path_str)
            self.current_file_path = Path(path_str)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Error Saving Project", f"Could not save project file:\n{exc}")

    def action_export_datasheet(self) -> None:
        if self.last_result is None:
            self.recalculate()
        assert self.last_result is not None
        path_str, _ = QFileDialog.getSaveFileName(
            self,
            "Export Process Sizing Datasheet",
            "MolSiv_Process_Datasheet.pdf",
            "PDF Document (*.pdf);;HTML Datasheet (*.html)",
        )
        if not path_str:
            return
        try:
            out_path = export_datasheet_pdf(self.project, self.last_result, path_str)
            QMessageBox.information(
                self,
                "Datasheet Exported",
                f"Process Sizing Datasheet exported to:\n{out_path}",
            )
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Export Failed", f"Could not export datasheet:\n{exc}")
