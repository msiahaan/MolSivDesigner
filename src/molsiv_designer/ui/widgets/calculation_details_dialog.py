"""Secondary dialog window displaying full step-by-step engineering calculations and datasheet preview."""

from __future__ import annotations

from typing import List, Tuple

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from molsiv_designer.data.custom_components import format_sieve_label, get_sieve_by_id
from molsiv_designer.models.project import ProjectData
from molsiv_designer.models.results import FullEvaluationResult
from molsiv_designer.reports.exporter import export_datasheet_pdf, render_datasheet_html
from molsiv_designer.ui.theme import get_app_stylesheet
from molsiv_designer.uom.converter import (
    BAR_TO_PSI,
    KG_TO_LB,
    M_TO_FT,
    MM_TO_FT,
    MM_TO_IN,
    c_to_unit,
)


class CalculationDetailsDialog(QDialog):
    """Dedicated window showing all intermediate GPSA Chapter 20 calculations and datasheet preview."""

    def __init__(
        self,
        project: ProjectData,
        result: FullEvaluationResult,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.project = project
        self.result = result
        self._theme_mode = "LIGHT"
        self.setWindowTitle(f"Detailed Engineering Calculations — {project.project_name}")
        self.resize(1040, 720)
        self._build_ui()
        self.populate_data(project, result)

    def set_theme(self, mode: str) -> None:
        self._theme_mode = mode.upper()
        self.setStyleSheet(get_app_stylesheet(self._theme_mode))

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        # Header Strip
        hdr = QFrame()
        hdr.setStyleSheet(
            "QFrame { background-color: #0f172a; color: #ffffff; border-radius: 8px; padding: 8px 12px; }"
        )
        hdr_layout = QHBoxLayout(hdr)
        self.hdr_title = QLabel("GPSA Chapter 20 — Step-by-Step Sizing, Hydraulics & Regeneration Calculations")
        self.hdr_title.setStyleSheet("color: #ffffff; font-size: 11pt; font-weight: 700;")

        self.export_btn = QPushButton("Export PDF / HTML Datasheet...")
        self.export_btn.setStyleSheet(
            "background-color: #2563eb; color: #ffffff; border: none; padding: 6px 14px; border-radius: 6px; font-weight: 700;"
        )
        self.export_btn.clicked.connect(self._on_export)

        hdr_layout.addWidget(self.hdr_title)
        hdr_layout.addStretch()
        hdr_layout.addWidget(self.export_btn)
        layout.addWidget(hdr)

        # Tabs
        self.tabs = QTabWidget()
        self.sizing_table = self._create_table()
        self.hydraulics_table = self._create_table()
        self.regen_table = self._create_table()
        self.datasheet_browser = QTextBrowser()
        self.datasheet_browser.setStyleSheet(
            "QTextBrowser { background-color: #ffffff; color: #1e293b; border: 1px solid #cbd5e1; border-radius: 8px; padding: 8px; }"
        )

        self.tabs.addTab(self.sizing_table, "1. Adsorption Bed Sizing & Factors")
        self.tabs.addTab(self.hydraulics_table, "2. Hydraulics & Ergun Equation")
        self.tabs.addTab(self.regen_table, "3. Thermal Regeneration & Heat Duty")
        self.tabs.addTab(self.datasheet_browser, "4. Process Datasheet Preview")
        layout.addWidget(self.tabs, 1)

        # Footer Close Button
        footer = QHBoxLayout()
        footer.addStretch()
        close_btn = QPushButton("Close Window")
        close_btn.setObjectName("secondaryBtn")
        close_btn.clicked.connect(self.accept)
        footer.addWidget(close_btn)
        layout.addLayout(footer)

    @staticmethod
    def _create_table() -> QTableWidget:
        tbl = QTableWidget(0, 4)
        tbl.setAlternatingRowColors(True)
        tbl.setWordWrap(True)
        tbl.setTextElideMode(Qt.TextElideMode.ElideNone)
        tbl.setHorizontalHeaderLabels(
            ["Calculation Parameter / Factor", "Metric Engineering", "US Field Units", "Equation / Engineering Basis"]
        )
        hdr = tbl.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        vhdr = tbl.verticalHeader()
        vhdr.setVisible(False)
        vhdr.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        return tbl

    @staticmethod
    def _populate_table(tbl: QTableWidget, rows: List[Tuple[str, str, str, str]]) -> None:
        tbl.setRowCount(len(rows))
        for r_idx, (param, metric_v, field_v, note) in enumerate(rows):
            items = [
                QTableWidgetItem(param),
                QTableWidgetItem(metric_v),
                QTableWidgetItem(field_v),
                QTableWidgetItem(note),
            ]
            items[1].setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            items[2].setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            for c_idx, it in enumerate(items):
                it.setFlags(it.flags() & ~Qt.ItemFlag.ItemIsEditable)
                tbl.setItem(r_idx, c_idx, it)
        tbl.resizeRowsToContents()

    def populate_data(self, project: ProjectData, res: FullEvaluationResult) -> None:
        self.project = project
        self.result = res
        th = res.thermo
        sz = res.sizing
        hy = res.hydraulics
        rg = res.regen
        sieve = get_sieve_by_id(project.sieve_id)
        sieve_label = format_sieve_label(project.sieve_id, project.mix_particle_sizes)

        sizing_rows = [
            (
                "Saturated Water Content @ Feed P & T",
                f"{th.saturated_water_mg_sm3:.1f} mg/Sm³ ({th.saturated_water_ppmv:.1f} ppmv)",
                f"{th.saturated_water_lb_mmscf:.2f} lb/MMscf",
                f"Bukacek (GPSA Eq. 20-3) + Sour Gas + Gravity C_G = {th.gravity_correction_cg:.3f}",
            ),
            (
                "Active Inlet Water Content",
                f"{th.inlet_water_mg_sm3:.1f} mg/Sm³ ({th.inlet_water_ppmv:.1f} ppmv)",
                f"{th.inlet_water_lb_mmscf:.2f} lb/MMscf",
                f"{'Saturated' if project.assume_water_saturated else 'Manual Override'} (Relative Saturation = {th.relative_saturation_pct:.1f}%)",
            ),
            (
                "Product / Downstream Water Specification",
                f"{th.product_water_ppmv:.3g} ppmv ({th.product_water_mg_sm3:.3g} mg/Sm³)",
                f"{th.product_water_lb_mmscf:.4g} lb/MMscf",
                f"Mass fraction = {th.product_water_ppmw:.3g} ppmw",
            ),
            (
                "Water Removal Rate (Total Unit)",
                f"{sz.water_removed_kg_h:.2f} kg/h",
                f"{sz.water_removed_lb_h:.2f} lb/hr",
                f"n_feed ({th.molar_flow_kmol_h:,.1f} kmol/h) × (y_in - y_out) × 18.015",
            ),
            (
                "Water Load per Online Bed per Cycle",
                f"{sz.water_load_per_bed_kg:.1f} kg",
                f"{sz.water_load_per_bed_lb:.1f} lb",
                f"Over {project.adsorption_time_hr:.1f} hr adsorption ({project.online_beds} online bed(s))",
            ),
            (
                "Fresh Equilibrium Water Capacity (Cap_fresh)",
                f"{sz.fresh_capacity_wt_frac * 100:.1f} wt%",
                f"{sz.fresh_capacity_wt_frac * 100:.1f} lb / 100 lb",
                f"{sieve_label} (Bulk Density = {sieve['bulk_density_kg_m3']:.0f} kg/m³)",
            ),
            (
                "Aging / Fouling Factor (f_age)",
                f"{sz.aging_factor:.2f}",
                f"{sz.aging_factor:.2f}",
                "End-of-life hydrothermal deactivation factor (0.65 = 3-5 yr)",
            ),
            (
                "Temperature & Saturation Factors (C_T, C_SS)",
                f"C_T = {sz.ct_temp_factor:.3f}",
                f"C_SS = {sz.css_sat_factor:.3f}",
                "GPSA Fig. 20-88 (temperature) & Fig. 20-87 (relative saturation)",
            ),
            (
                "Co-Adsorption Capacity Modifier (f_coads)",
                f"{sz.coadsorption_factor:.3f}",
                f"{sz.coadsorption_factor:.3f}",
                f"Pore size {sieve['pore_size_angstrom']} Å allowance for H2S/CO2/C4+",
            ),
            (
                "Effective Design Equilibrium Capacity (Cap_eff)",
                f"{sz.effective_capacity_wt_frac * 100:.2f} wt%",
                f"{sz.effective_capacity_wt_frac * 100:.2f} lb / 100 lb",
                "Cap_fresh × f_age × C_T × C_SS × f_coads",
            ),
            (
                "Equilibrium Zone (EZ) Sieve Mass & Height",
                f"{sz.sieve_mass_ez_kg:,.0f} kg  |  L_EZ = {sz.ez_height_m:.2f} m",
                f"{sz.sieve_mass_ez_kg * KG_TO_LB:,.0f} lb  |  L_EZ = {sz.ez_height_m * M_TO_FT:.2f} ft",
                f"M_EZ = M_water / Cap_eff  |  A_bed = {sz.bed_area_m2:.2f} m²",
            ),
            (
                "Mass Transfer Zone (MTZ) Height & Sieve Mass",
                f"L_MTZ = {sz.mtz_height_m:.2f} m  |  {sz.sieve_mass_mtz_kg:,.0f} kg",
                f"L_MTZ = {sz.mtz_height_m * M_TO_FT:.2f} ft  |  {sz.sieve_mass_mtz_kg * KG_TO_LB:,.0f} lb",
                f"GPSA Eq. 20-16: Z_ref × (v_s / 10.67)^0.3 × f_spec({sz.mtz_spec_factor:.2f}) × f_coads({sz.mtz_coads_factor:.2f})",
            ),
            (
                "Total Active Sieve Bed Height (L_bed) & Mass / Bed",
                f"L_bed = {sz.total_bed_height_m:.2f} m  |  {sz.total_sieve_per_bed_kg:,.0f} kg",
                f"L_bed = {sz.total_bed_height_m * M_TO_FT:.2f} ft  |  {sz.total_sieve_per_bed_kg * KG_TO_LB:,.0f} lb",
                f"Active Bed L/D = {sz.ld_ratio:.2f}  |  All {project.total_beds} Beds = {sz.total_sieve_all_beds_kg:,.0f} kg",
            ),
        ]
        if project.mix_particle_sizes:
            sizing_rows.append(
                (
                    "Mixed-Bed Particle Split (1/8\" Top / 1/16\" Bottom)",
                    f"1/8\": {sz.layer_1_8_mass_kg:,.0f} kg ({sz.layer_1_8_height_m:.2f} m)  |  1/16\": {sz.layer_1_16_mass_kg:,.0f} kg ({sz.layer_1_16_height_m:.2f} m)",
                    f"1/8\": {sz.layer_1_8_mass_kg * KG_TO_LB:,.0f} lb ({sz.layer_1_8_height_m * M_TO_FT:.2f} ft)  |  1/16\": {sz.layer_1_16_mass_kg * KG_TO_LB:,.0f} lb ({sz.layer_1_16_height_m * M_TO_FT:.2f} ft)",
                    "1/16\" layer = min 2.5 × MTZ mass; 1/8\" layer = total bed mass - 1/16\" mass",
                )
            )
        sizing_rows.append(
            (
                "Estimated Vessel Tangent-to-Tangent Height (L_T-T)",
                f"{sz.tangent_to_tangent_m:.2f} m",
                f"{sz.tangent_to_tangent_m * M_TO_FT:.2f} ft",
                f"L_bed + {sz.support_balls_height_m:.2f} m support balls + {sz.freeboard_height_m:.2f} m freeboard (T-T L/D = {sz.tt_ld_ratio:.2f})",
            )
        )
        self._populate_table(self.sizing_table, sizing_rows)

        hyd_rows = [
            (
                "Feed Gas Mixture MW, SG & Z-Factor",
                f"MW = {th.mw_mix:.2f} kg/kmol  |  Z = {th.z_factor:.4f}",
                f"SG = {th.sg_mix:.4f}  |  Z_std = {th.z_std_iso:.4f}",
                f"Peng-Robinson EOS (T_pc = {th.tpc_k:.1f} K, P_pc = {th.ppc_bar:.1f} bar)",
            ),
            (
                "Operating Gas Density & Viscosity",
                f"ρ = {th.density_kg_m3:.2f} kg/m³  |  μ = {th.viscosity_cp:.4f} cP",
                f"ρ = {th.density_kg_m3 * 0.062428:.3f} lb/ft³  |  μ = {th.viscosity_cp:.4f} cP",
                "Lee-Gonzalez-Eakin (1966) correlation",
            ),
            (
                "Actual Operating Volumetric Flowrate",
                f"{th.actual_flow_m3_h:,.1f} m³/h",
                f"{th.actual_flow_m3_h * (M_TO_FT**3) / 60.0:,.1f} ACFM",
                f"Standard flow = {th.std_flow_sm3_h:,.0f} Sm³/h ({th.field_flow_mmscfd:.2f} MMSCFD)",
            ),
            (
                "Internal Vessel Diameter (D_i) & Bed Area",
                f"D_i = {project.vessel_id_mm:.0f} mm  |  A = {sz.bed_area_m2:.2f} m²",
                f"D_i = {project.vessel_id_mm * MM_TO_FT:.2f} ft  |  A = {sz.bed_area_m2 * (M_TO_FT**2):.1f} ft²",
                "User-specified internal diameter constraint",
            ),
            (
                "Superficial Gas Velocity (v_s)",
                f"{hy.superficial_velocity_m_min:.2f} m/min",
                f"{hy.superficial_velocity_ft_min:.2f} ft/min",
                f"Q_actual / (60 × N_online × A_bed) — {hy.velocity_utilization_pct:.1f}% of V_max",
            ),
            (
                "Maximum Allowable Superficial Velocity (v_max)",
                f"{hy.max_velocity_m_min:.2f} m/min",
                f"{hy.max_velocity_ft_min:.2f} ft/min",
                "Solved from GPSA Ergun limit at (ΔP/L)_max = 0.333 psi/ft (7.53 kPa/m)",
            ),
            (
                "Minimum Recommended Vessel Diameter (D_min)",
                f"{hy.min_vessel_id_mm:.0f} mm ({hy.min_vessel_id_mm / 1000.0:.2f} m)",
                f"{hy.min_vessel_id_ft:.2f} ft ({hy.min_vessel_id_ft * 12.0:.1f} in)",
                "Minimum diameter required to keep v_s <= v_max",
            ),
            (
                "Modified Ergun Specific Pressure Drop (ΔP/L)",
                f"{hy.dp_per_m_kpa:.3f} kPa/m",
                f"{hy.dp_per_ft_psi:.4f} psi/ft",
                f"GPSA Eq. 20-12 (B={sieve['ergun_b']}, C={sieve['ergun_c']})",
            ),
            (
                "Total Clean Bed Pressure Drop (ΔP_bed)",
                f"{hy.total_bed_dp_bar:.3f} bar ({hy.total_bed_dp_bar * 100:.1f} kPa)",
                f"{hy.total_bed_dp_psi:.2f} psi",
                "(ΔP/L) × L_bed (clean new bed condition)",
            ),
            (
                "End-of-Run Fouled Bed Pressure Drop",
                f"{hy.fouled_bed_dp_bar:.3f} bar ({hy.fouled_bed_dp_bar * 100:.1f} kPa)",
                f"{hy.fouled_bed_dp_bar * BAR_TO_PSI:.2f} psi",
                "1.40 × clean ΔP_bed allowance for end-of-life dust/fines",
            ),
        ]
        self._populate_table(self.hydraulics_table, hyd_rows)

        regen_rows = [
            (
                "Offline Regeneration Window & Sub-Cycle Split",
                f"Total = {rg.total_regen_window_hr:.2f} hr",
                f"Heat: {rg.heating_time_hr:.2f} h | Cool: {rg.cooling_time_hr:.2f} h",
                f"Depress: {rg.depress_time_hr:.2f} h | Repress: {rg.repress_time_hr:.2f} h",
            ),
            (
                "Regeneration Operating Pressure & Hot Gas Temp",
                f"{rg.regen_pressure_barg:.1f} bar(g) @ {rg.regen_inlet_temp_c:.0f} °C",
                f"{rg.regen_pressure_barg * BAR_TO_PSI:.1f} psig @ {c_to_unit(rg.regen_inlet_temp_c, '°F'):.0f} °F",
                f"Min recommended temp for {th.product_water_ppmv:.3g} ppmv spec = {rg.min_required_regen_temp_c:.0f} °C",
            ),
            (
                "Vessel Design Pressure, Wall Thickness & Steel Mass",
                f"{rg.design_pressure_barg:.1f} bar(g) | t_w = {rg.wall_thickness_mm:.1f} mm | {rg.vessel_steel_mass_kg:,.0f} kg",
                f"{rg.design_pressure_barg * BAR_TO_PSI:.0f} psig | t_w = {rg.wall_thickness_mm * MM_TO_IN:.2f} in | {rg.vessel_steel_mass_kg * KG_TO_LB:,.0f} lb",
                "ASME Sec. VIII Div. 1 hoop stress (SA-516 Gr. 70) + 2:1 elliptical heads",
            ),
            (
                "1. Water & Co-Adsorbate Desorption Heat (Q_w)",
                f"{rg.q_water_kj / 1000.0:,.1f} MJ",
                f"{rg.q_water_kj / 1055055.85:.3f} MMBtu",
                "GPSA Eq. 20-17 (ΔH_des = 4187 kJ/kg = 1800 Btu/lb H2O)",
            ),
            (
                "2. Molecular Sieve Sensible Heat (Q_si)",
                f"{rg.q_sieve_kj / 1000.0:,.1f} MJ",
                f"{rg.q_sieve_kj / 1055055.85:.3f} MMBtu",
                f"GPSA Eq. 20-18 (Cp_sieve = {sieve['specific_heat_kj_kgk']} kJ/(kg·K))",
            ),
            (
                "3. Vessel Steel Shell & Heads Sensible Heat (Q_st)",
                f"{rg.q_steel_kj / 1000.0:,.1f} MJ",
                f"{rg.q_steel_kj / 1055055.85:.3f} MMBtu",
                "GPSA Eq. 20-19 (Cp_steel = 0.502 kJ/(kg·K) = 0.12 Btu/(lb·°F))",
            ),
            (
                "4. Heat Loss Allowance (Q_hl = 10%)",
                f"{rg.q_loss_kj / 1000.0:,.1f} MJ",
                f"{rg.q_loss_kj / 1055055.85:.3f} MMBtu",
                "GPSA Eq. 20-20 (10% of Q_w + Q_si + Q_st)",
            ),
            (
                "Total Heater Duty (with 2.5x Trachsel Factor)",
                f"{rg.q_total_heater_kj / 1000.0:,.1f} MJ  ({rg.heater_duty_kw:.1f} kW)",
                f"{rg.q_total_heater_kj / 1055055.85:.2f} MMBtu  ({rg.heater_duty_mmbtu_hr:.3f} MMBtu/hr)",
                "GPSA Eq. 20-21 (2.5 × [Q_w + Q_si + Q_st + Q_hl])",
            ),
            (
                "Required Regeneration Gas Flowrate",
                f"{rg.regen_std_flow_sm3_h:,.1f} Sm³/h  ({rg.regen_mass_flow_kg_h:,.1f} kg/h)",
                f"{rg.regen_field_flow_mmscfd:.3f} MMSCFD  ({rg.regen_mass_flow_kg_h * KG_TO_LB:,.0f} lb/hr)",
                f"{rg.regen_slipstream_pct:.1f}% slipstream of total feed gas",
            ),
            (
                "Upward Regen Velocity & Channeling Check",
                f"{rg.regen_velocity_m_min:.2f} m/min  |  ΔP/L = {rg.regen_dp_per_m_kpa:.3f} kPa/m",
                f"{rg.regen_velocity_m_min * M_TO_FT:.1f} ft/min  |  ΔP/L = {rg.regen_dp_per_ft_psi:.4f} psi/ft",
                "PASS (>= 0.010 psi/ft)" if rg.channeling_check_passed else "WARNING (< 0.010 psi/ft channeling limit)",
            ),
        ]
        self._populate_table(self.regen_table, regen_rows)

        self.datasheet_browser.setHtml(render_datasheet_html(project, res))

    def _on_export(self) -> None:
        path_str, _ = QFileDialog.getSaveFileName(
            self,
            "Export Process Sizing Datasheet",
            "MolSiv_Process_Datasheet.pdf",
            "PDF Document (*.pdf);;HTML Datasheet (*.html)",
        )
        if not path_str:
            return
        try:
            out_path = export_datasheet_pdf(self.project, self.result, path_str)
            QMessageBox.information(
                self,
                "Datasheet Exported",
                f"Process Sizing Datasheet exported to:\n{out_path}",
            )
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Export Failed", f"Could not export datasheet:\n{exc}")
