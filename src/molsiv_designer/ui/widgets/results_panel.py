"""Modern SaaS Right-Hand Dashboard: 4 Hero KPI Cards on Top + Spacious 2D Vessel Visualizer Below."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from molsiv_designer.models.project import ProjectData
from molsiv_designer.models.results import FullEvaluationResult
from molsiv_designer.ui.theme import apply_card_shadow, get_palette
from molsiv_designer.ui.widgets.calculation_details_dialog import CalculationDetailsDialog
from molsiv_designer.ui.widgets.vessel_diagram import VesselDiagramWidget
from molsiv_designer.uom.converter import KG_TO_LB, M_TO_FT


class HeroStatCard(QFrame):
    """SaaS Web-App Hero KPI Stat Card with colored top accent bar and soft elevation shadow."""

    def __init__(self, label: str, accent_hex: str = "#4f46e5", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("webCard")
        self._accent_hex = accent_hex
        self._theme_mode = "LIGHT"

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 12)
        layout.setSpacing(4)

        # Colored Top Accent Pill Bar
        self.accent_bar = QFrame()
        self.accent_bar.setFixedHeight(4)
        self.accent_bar.setStyleSheet(
            f"background-color: {accent_hex}; border-radius: 2px; border: none;"
        )
        layout.addWidget(self.accent_bar)

        self.title_lbl = QLabel(label.upper())
        self.title_lbl.setObjectName("fieldLabel")
        self.title_lbl.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.val_lbl = QLabel("--")
        self.val_lbl.setStyleSheet("font-size: 15pt; font-weight: 800; background: transparent; border: none;")
        self.val_lbl.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.sub_lbl = QLabel("")
        self.sub_lbl.setObjectName("cardSubtitle")
        self.sub_lbl.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

        layout.addWidget(self.title_lbl)
        layout.addWidget(self.val_lbl)
        layout.addWidget(self.sub_lbl)
        apply_card_shadow(self, "LIGHT")

    def set_theme(self, mode: str) -> None:
        self._theme_mode = mode.upper()
        apply_card_shadow(self, self._theme_mode)

    def set_content(self, main_value: str, sub_text: str, value_color: Optional[str] = None) -> None:
        p = get_palette(self._theme_mode)
        fg = value_color or p.text_primary
        self.val_lbl.setText(main_value)
        self.val_lbl.setStyleSheet(
            f"color: {fg}; font-size: 15pt; font-weight: 800; background: transparent; border: none;"
        )
        self.sub_lbl.setText(sub_text)


class ResultsPanel(QWidget):
    """Main SaaS Dashboard Right Pane: 4 Hero KPI Cards + 2D Vessel Visualizer Card + Details Modal Button."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._project: Optional[ProjectData] = None
        self._result: Optional[FullEvaluationResult] = None
        self._details_dialog: Optional[CalculationDetailsDialog] = None
        self._theme_mode: str = "LIGHT"
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        # 1. Top Row: 4 Hero KPI Stat Cards
        hero_row = QHBoxLayout()
        hero_row.setSpacing(12)

        self.hero_sieve = HeroStatCard("Sieve Mass / Vessel", "#4f46e5")
        self.hero_height = HeroStatCard("Active Bed Height (L_bed)", "#0284c7")
        self.hero_vel = HeroStatCard("Superficial Velocity", "#10b981")
        self.hero_dp = HeroStatCard("Clean Bed ΔP & Regen", "#f59e0b")

        for card in (self.hero_sieve, self.hero_height, self.hero_vel, self.hero_dp):
            hero_row.addWidget(card, 1)
        layout.addLayout(hero_row)

        # 2. Main Lower Card: Vessel Visualizer Header + Alerts + 2D Canvas
        self.canvas_card = QFrame()
        self.canvas_card.setObjectName("webCard")
        apply_card_shadow(self.canvas_card, "LIGHT")
        card_layout = QVBoxLayout(self.canvas_card)
        card_layout.setContentsMargins(16, 14, 16, 16)
        card_layout.setSpacing(10)

        # Card Header with Design Health Status Pill & "View Detailed Calculations ↗" Button
        hdr_row = QHBoxLayout()
        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        title = QLabel("Adsorber Vessel Schematic & Stream Summary")
        title.setObjectName("cardTitle")
        title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        sub = QLabel("Live GPSA Chapter 20 visual rating • Click 'View Detailed Calculations ↗' for full equations")
        sub.setObjectName("cardSubtitle")
        sub.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        title_col.addWidget(title)
        title_col.addWidget(sub)

        self.status_pill = QLabel("✓ ALL CHECKS PASSED")
        self.status_pill.setStyleSheet(
            "background-color: #dcfce7; color: #15803d; border: 1px solid #86efac; "
            "border-radius: 12px; padding: 5px 12px; font-size: 8.5pt; font-weight: 800;"
        )

        self.details_btn = QPushButton("View Detailed Calculations ↗")
        self.details_btn.setObjectName("detailsBtn")
        self.details_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.details_btn.clicked.connect(self.open_calculation_details_window)

        hdr_row.addLayout(title_col, 1)
        hdr_row.addWidget(self.status_pill)
        hdr_row.addSpacing(6)
        hdr_row.addWidget(self.details_btn)
        card_layout.addLayout(hdr_row)

        # Compact Alert Strip (Only shown if warnings/errors exist)
        self.alerts_label = QLabel()
        self.alerts_label.setWordWrap(True)
        self.alerts_label.setTextFormat(Qt.TextFormat.RichText)
        card_layout.addWidget(self.alerts_label)

        # 2D Vessel Visualizer Canvas
        self.vessel_diagram = VesselDiagramWidget()
        card_layout.addWidget(self.vessel_diagram, 1)

        layout.addWidget(self.canvas_card, 1)

    def set_theme(self, mode: str) -> None:
        self._theme_mode = mode.upper()
        for card in (self.hero_sieve, self.hero_height, self.hero_vel, self.hero_dp):
            card.set_theme(self._theme_mode)
        apply_card_shadow(self.canvas_card, self._theme_mode)
        self.vessel_diagram.set_theme(self._theme_mode)
        if self._details_dialog is not None:
            self._details_dialog.set_theme(self._theme_mode)
        if self._project is not None and self._result is not None:
            self.update_results(self._project, self._result)

    def update_results(self, project: ProjectData, res: FullEvaluationResult) -> None:
        self._project = project
        self._result = res

        is_metric = project.unit_system == "METRIC"
        is_dark = self._theme_mode == "DARK"
        sz = res.sizing
        hy = res.hydraulics
        rg = res.regen

        vel_color = "#ef4444" if hy.velocity_utilization_pct > 100.0 else (
            "#f59e0b" if hy.velocity_utilization_pct > 90.0 else ("#34d399" if is_dark else "#059669")
        )
        dp_color = "#ef4444" if hy.dp_per_m_kpa > 7.54 else None
        sieve_color = "#818cf8" if is_dark else "#4f46e5"

        if is_metric:
            self.hero_sieve.set_content(
                f"{sz.total_sieve_per_bed_kg:,.0f} kg",
                f"All {project.total_beds} Beds: {sz.total_sieve_all_beds_kg:,.0f} kg  •  {sz.bed_volume_per_bed_m3:.1f} m³",
                sieve_color,
            )
            self.hero_height.set_content(
                f"{sz.total_bed_height_m:.2f} m",
                f"Bed L/D: {sz.ld_ratio:.2f}  •  Vessel T-T: {sz.tangent_to_tangent_m:.2f} m",
            )
            self.hero_vel.set_content(
                f"{hy.superficial_velocity_m_min:.2f} m/min",
                f"{hy.velocity_utilization_pct:.1f}% of V_max  •  D_min: {hy.min_vessel_id_mm:.0f} mm",
                vel_color,
            )
            self.hero_dp.set_content(
                f"{hy.total_bed_dp_bar:.3f} bar",
                f"Regen: {rg.regen_std_flow_sm3_h:,.0f} Sm³/h  •  {rg.heater_duty_kw:.0f} kW",
                dp_color,
            )
        else:
            self.hero_sieve.set_content(
                f"{sz.total_sieve_per_bed_kg * KG_TO_LB:,.0f} lb",
                f"All {project.total_beds} Beds: {sz.total_sieve_all_beds_kg * KG_TO_LB:,.0f} lb",
                sieve_color,
            )
            self.hero_height.set_content(
                f"{sz.total_bed_height_m * M_TO_FT:.2f} ft",
                f"Bed L/D: {sz.ld_ratio:.2f}  •  Vessel T-T: {sz.tangent_to_tangent_m * M_TO_FT:.2f} ft",
            )
            self.hero_vel.set_content(
                f"{hy.superficial_velocity_ft_min:.1f} ft/min",
                f"{hy.velocity_utilization_pct:.1f}% of V_max  •  D_min: {hy.min_vessel_id_ft:.2f} ft",
                vel_color,
            )
            self.hero_dp.set_content(
                f"{hy.total_bed_dp_psi:.2f} psi",
                f"Regen: {rg.regen_field_flow_mmscfd:.2f} MMSCFD  •  {rg.heater_duty_mmbtu_hr:.2f} MMBtu/h",
                dp_color,
            )

        # Status Pill & Alert Strip
        if not res.issues:
            self.status_pill.setText("✓ ALL CHECKS PASSED")
            if is_dark:
                self.status_pill.setStyleSheet(
                    "background-color: #064e3b; color: #6ee7b7; border: 1px solid #059669; "
                    "border-radius: 12px; padding: 5px 12px; font-size: 8.5pt; font-weight: 800;"
                )
            else:
                self.status_pill.setStyleSheet(
                    "background-color: #dcfce7; color: #15803d; border: 1px solid #86efac; "
                    "border-radius: 12px; padding: 5px 12px; font-size: 8.5pt; font-weight: 800;"
                )
            self.alerts_label.hide()
        else:
            has_err = any(i.severity == "ERROR" for i in res.issues)
            if has_err:
                self.status_pill.setText(f"✕ {len(res.issues)} DESIGN LIMIT EXCEEDED")
                self.status_pill.setStyleSheet(
                    "background-color: #7f1d1d; color: #fecaca; border: 1px solid #ef4444; "
                    "border-radius: 12px; padding: 5px 12px; font-size: 8.5pt; font-weight: 800;"
                    if is_dark
                    else "background-color: #fee2e2; color: #b91c1c; border: 1px solid #fca5a5; "
                    "border-radius: 12px; padding: 5px 12px; font-size: 8.5pt; font-weight: 800;"
                )
            else:
                self.status_pill.setText(f"⚠ {len(res.issues)} ADVISORY NOTE(S)")
                self.status_pill.setStyleSheet(
                    "background-color: #78350f; color: #fde68a; border: 1px solid #f59e0b; "
                    "border-radius: 12px; padding: 5px 12px; font-size: 8.5pt; font-weight: 800;"
                    if is_dark
                    else "background-color: #fef3c7; color: #b45309; border: 1px solid #fde68a; "
                    "border-radius: 12px; padding: 5px 12px; font-size: 8.5pt; font-weight: 800;"
                )

            if is_dark:
                bg = "#450a0a" if has_err else "#451a03"
                bd = "#dc2626" if has_err else "#d97706"
                fg = "#fecaca" if has_err else "#fde68a"
            else:
                bg = "#fef2f2" if has_err else "#fffbeb"
                bd = "#fecaca" if has_err else "#fde68a"
                fg = "#991b1b" if has_err else "#92400e"

            self.alerts_label.setStyleSheet(
                f"background-color: {bg}; border: 1px solid {bd}; border-radius: 8px; padding: 7px 10px; color: {fg}; font-size: 8.6pt;"
            )
            lines = [f"<b>• [{i.category}] {i.title}:</b> {i.message}" for i in res.issues]
            self.alerts_label.setText("<br>".join(lines))
            self.alerts_label.show()

        self.vessel_diagram.set_data(project, res)

        if self._details_dialog is not None and self._details_dialog.isVisible():
            self._details_dialog.populate_data(project, res)

    def open_calculation_details_window(self) -> None:
        if self._project is None or self._result is None:
            return
        if self._details_dialog is None:
            self._details_dialog = CalculationDetailsDialog(self._project, self._result, self)
            self._details_dialog.set_theme(self._theme_mode)
        else:
            self._details_dialog.set_theme(self._theme_mode)
            self._details_dialog.populate_data(self._project, self._result)
        self._details_dialog.show()
        self._details_dialog.raise_()
        self._details_dialog.activateWindow()
