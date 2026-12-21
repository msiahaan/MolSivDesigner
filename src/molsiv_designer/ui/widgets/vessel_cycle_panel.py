"""Modern SaaS Web-App Card for Vessel Diameter, Adsorbent Grade, Cycle & Regeneration."""

from __future__ import annotations

import math

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from molsiv_designer.data.custom_components import find_sieve, get_sieve_by_id
from molsiv_designer.models.project import ProjectData
from molsiv_designer.models.results import HydraulicsResult, RegenResult
from molsiv_designer.ui.theme import (
    ToggleSwitch,
    apply_card_shadow,
    guard_combobox,
    make_field_box,
    make_merged_input_unit,
    set_spin_readonly,
    strip_spinbox_buttons,
)
from molsiv_designer.uom.converter import (
    barg_to_unit,
    c_to_unit,
    mm_to_unit,
    unit_to_barg,
    unit_to_c,
    unit_to_mm,
)


class VesselCyclePanel(QFrame):
    """Card 2: Vessel Internal Diameter, Molecular Sieve Grade, Cycle & Regeneration (Web-App Card Style)."""

    changed = Signal()

    def __init__(self, project: ProjectData, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("webCard")
        self.project = project
        self._updating = False
        self._last_d_min_mm = 1800.0
        self._build_ui()
        apply_card_shadow(self, "LIGHT")
        self.load_from_project()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 10, 14, 10)
        root.setSpacing(6)

        # Card Header
        hdr = QHBoxLayout()
        title_col = QVBoxLayout()
        title_col.setSpacing(0)
        title = QLabel("Vessel, Sieve & Regeneration")
        title.setObjectName("cardTitle")
        sub = QLabel("Internal vessel ID (D_i), sieve grade, cycle & regen")
        sub.setObjectName("cardSubtitle")
        sub.setWordWrap(True)
        title_col.addWidget(title)
        title_col.addWidget(sub)
        hdr.addLayout(title_col)
        hdr.addStretch()

        self.apply_dmin_btn = QPushButton("⚡ Auto D_min")
        self.apply_dmin_btn.setObjectName("pillBtn")
        self.apply_dmin_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.apply_dmin_btn.setToolTip("Snap internal vessel diameter to recommended minimum diameter D_min")
        self.apply_dmin_btn.clicked.connect(self._on_apply_dmin)
        hdr.addWidget(self.apply_dmin_btn)
        root.addLayout(hdr)

        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(6)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)

        # 1. Internal Vessel Diameter (D_i) + Velocity Utilization Gauge
        self.diameter_spin = QDoubleSpinBox()
        strip_spinbox_buttons(self.diameter_spin)
        self.diameter_spin.setRange(0.5, 15000.0)
        self.diameter_spin.setDecimals(0)
        self.diameter_unit_label = QLabel("mm")
        self.diameter_unit_label.setObjectName("unitBadge")
        self.diameter_spin.valueChanged.connect(self._on_input_changed)
        d_group = make_merged_input_unit(self.diameter_spin, self.diameter_unit_label)
        grid.addWidget(make_field_box("Internal Vessel ID (D_i)", d_group), 0, 0)

        vel_box = QWidget()
        vel_col = QVBoxLayout(vel_box)
        vel_col.setContentsMargins(0, 0, 0, 0)
        vel_col.setSpacing(3)
        self.dmin_label = QLabel("VELOCITY (D_MIN: 1930 MM)")
        self.dmin_label.setObjectName("fieldLabel")
        self.dmin_label.setWordWrap(True)
        self.vel_bar = QProgressBar()
        self.vel_bar.setRange(0, 130)
        self.vel_bar.setValue(80)
        self.vel_bar.setFormat("%v% of V_max")
        vel_col.addWidget(self.dmin_label)
        vel_col.addWidget(self.vel_bar)
        grid.addWidget(vel_box, 0, 1)

        # 2. Molecular Sieve Grade, Shape, Particle Size & Mix Particle Sizes
        self.grade_combo = QComboBox()
        guard_combobox(self.grade_combo, 120)
        for grade_val, grade_lbl in (
            ("3A", "3A (3 Å — Excludes H2S/CO2/HC)"),
            ("4A", "4A (4 Å — General Dehydration)"),
            ("5A", "5A (5 Å — Dehydration + Acid Gas)"),
            ("13X", "13X (10 Å — Dehydration + Mercaptans)"),
        ):
            self.grade_combo.addItem(grade_lbl, grade_val)
        self.grade_combo.currentIndexChanged.connect(self._on_input_changed)
        grid.addWidget(make_field_box("Molecular Sieve Grade", self.grade_combo), 1, 0)

        self.shape_combo = QComboBox()
        guard_combobox(self.shape_combo, 120)
        self.shape_combo.addItem("Beads", "Bead")
        self.shape_combo.addItem("Pellets / Extrudates", "Pellet")
        self.shape_combo.currentIndexChanged.connect(self._on_input_changed)
        grid.addWidget(make_field_box("Particle Shape", self.shape_combo), 1, 1)

        self.size_combo = QComboBox()
        guard_combobox(self.size_combo, 120)
        self.size_combo.addItem('1/8" (3.2 mm)', '1/8"')
        self.size_combo.addItem('1/16" (1.6 mm)', '1/16"')
        self.size_combo.currentIndexChanged.connect(self._on_input_changed)
        grid.addWidget(make_field_box("Particle Size", self.size_combo), 2, 0)

        self.mix_sizes_chk = QCheckBox('Mix particle sizes (1/8" + 1/16")')
        self.mix_sizes_chk.setCursor(Qt.CursorShape.PointingHandCursor)
        self.mix_sizes_chk.setToolTip(
            'Layered composite bed: 1/8" particles in Equilibrium Zone (lower ΔP) '
            'and 1/16" particles in Mass Transfer Zone (shorter MTZ).'
        )
        self.mix_sizes_chk.toggled.connect(self._on_mix_sizes_toggled)
        grid.addWidget(make_field_box("Bed Layering", self.mix_sizes_chk), 2, 1)

        # 3. Aging Factor & Adsorption Cycle Time
        self.aging_spin = QDoubleSpinBox()
        strip_spinbox_buttons(self.aging_spin)
        self.aging_spin.setRange(0.35, 1.00)
        self.aging_spin.setDecimals(2)
        self.aging_spin.valueChanged.connect(self._on_input_changed)
        age_badge = QLabel("0.65 = 3-5 yr")
        age_badge.setObjectName("unitBadge")
        age_group = make_merged_input_unit(self.aging_spin, age_badge)
        grid.addWidget(make_field_box("Aging Factor", age_group), 3, 0)

        self.ads_time_spin = QDoubleSpinBox()
        strip_spinbox_buttons(self.ads_time_spin)
        self.ads_time_spin.setRange(2.0, 72.0)
        self.ads_time_spin.setDecimals(1)
        self.ads_time_spin.valueChanged.connect(self._on_input_changed)
        hr_badge = QLabel("hours")
        hr_badge.setObjectName("unitBadge")
        ads_group = make_merged_input_unit(self.ads_time_spin, hr_badge)
        grid.addWidget(make_field_box("Adsorption Time", ads_group), 3, 1)

        # 4. Total Vessels & Parallel Online Adsorbers
        self.total_beds_spin = QSpinBox()
        strip_spinbox_buttons(self.total_beds_spin)
        self.total_beds_spin.setRange(2, 8)
        self.total_beds_spin.valueChanged.connect(self._on_beds_changed)
        tot_badge = QLabel("vessels")
        tot_badge.setObjectName("unitBadge")
        tot_group = make_merged_input_unit(self.total_beds_spin, tot_badge)
        grid.addWidget(make_field_box("Total Adsorbers", tot_group), 4, 0)

        self.online_beds_spin = QSpinBox()
        strip_spinbox_buttons(self.online_beds_spin)
        self.online_beds_spin.setRange(1, 7)
        self.online_beds_spin.valueChanged.connect(self._on_beds_changed)
        on_badge = QLabel("parallel")
        on_badge.setObjectName("unitBadge")
        on_group = make_merged_input_unit(self.online_beds_spin, on_badge)
        grid.addWidget(make_field_box("Online Adsorbers", on_group), 4, 1)

        # 5. Hot Regeneration Gas Temperature & Regeneration Pressure
        self.regen_temp_spin = QDoubleSpinBox()
        strip_spinbox_buttons(self.regen_temp_spin)
        self.regen_temp_spin.setRange(150.0, 700.0)
        self.regen_temp_spin.setDecimals(0)
        self.regen_temp_unit_label = QLabel("°C")
        self.regen_temp_unit_label.setObjectName("unitBadge")
        self.regen_temp_spin.valueChanged.connect(self._on_input_changed)
        rt_group = make_merged_input_unit(self.regen_temp_spin, self.regen_temp_unit_label)
        grid.addWidget(make_field_box("Hot Regen Gas Temp", rt_group), 5, 0)

        self.regen_p_spin = QDoubleSpinBox()
        strip_spinbox_buttons(self.regen_p_spin)
        self.regen_p_spin.setRange(0.5, 3000.0)
        self.regen_p_spin.setDecimals(1)
        self.regen_p_unit_label = QLabel("bar(g)")
        self.regen_p_unit_label.setObjectName("unitBadge")
        self.regen_p_spin.valueChanged.connect(self._on_input_changed)
        rp_group = make_merged_input_unit(self.regen_p_spin, self.regen_p_unit_label)
        grid.addWidget(make_field_box("Regen Gas Pressure", rp_group), 5, 1)

        # 6. Auto Regen Pressure & Auto ASME Wall Toggles + Wall Thickness (mm / in UOM-aware)
        self.auto_regen_p_chk = ToggleSwitch("Auto Regen Pressure", checked=True)
        self.auto_regen_p_chk.toggled.connect(self._on_auto_toggled)
        grid.addWidget(self.auto_regen_p_chk, 6, 0)

        self.auto_wall_chk = ToggleSwitch("Auto ASME Wall", checked=True)
        self.auto_wall_chk.toggled.connect(self._on_auto_toggled)
        grid.addWidget(self.auto_wall_chk, 6, 1)

        self.wall_spin = QDoubleSpinBox()
        strip_spinbox_buttons(self.wall_spin)
        self.wall_spin.setRange(0.1, 250.0)
        self.wall_spin.setDecimals(1)
        self.wall_unit_label = QLabel("mm")
        self.wall_unit_label.setObjectName("unitBadge")
        self.wall_spin.valueChanged.connect(self._on_input_changed)
        wall_group = make_merged_input_unit(self.wall_spin, self.wall_unit_label)
        grid.addWidget(make_field_box("Vessel Wall Thickness", wall_group), 7, 0)

        # 7. Fix #3: Auto Sub-Cycle Timing Toggle + Heating / Cooling Hours
        self.auto_subcycle_chk = ToggleSwitch("Auto Heat/Cool Split", checked=True)
        self.auto_subcycle_chk.toggled.connect(self._on_auto_toggled)
        grid.addWidget(make_field_box("Sub-Cycle Mode", self.auto_subcycle_chk), 7, 1)

        self.heating_spin = QDoubleSpinBox()
        strip_spinbox_buttons(self.heating_spin)
        self.heating_spin.setRange(0.5, 48.0)
        self.heating_spin.setDecimals(2)
        self.heating_spin.valueChanged.connect(self._on_input_changed)
        heat_badge = QLabel("hr heat")
        heat_badge.setObjectName("unitBadge")
        heat_group = make_merged_input_unit(self.heating_spin, heat_badge)
        grid.addWidget(make_field_box("Heating Step Duration", heat_group), 8, 0)

        self.cooling_spin = QDoubleSpinBox()
        strip_spinbox_buttons(self.cooling_spin)
        self.cooling_spin.setRange(0.5, 48.0)
        self.cooling_spin.setDecimals(2)
        self.cooling_spin.valueChanged.connect(self._on_input_changed)
        cool_badge = QLabel("hr cool")
        cool_badge.setObjectName("unitBadge")
        cool_group = make_merged_input_unit(self.cooling_spin, cool_badge)
        grid.addWidget(make_field_box("Cooling Step Duration", cool_group), 8, 1)

        root.addLayout(grid)

    def set_theme(self, mode: str) -> None:
        self.auto_regen_p_chk.set_theme(mode)
        self.auto_wall_chk.set_theme(mode)
        self.auto_subcycle_chk.set_theme(mode)
        apply_card_shadow(self, mode)

    def load_from_project(self) -> None:
        self._updating = True
        try:
            is_metric = self.project.unit_system == "METRIC"
            d_unit = "mm" if is_metric else "ft"
            w_unit = "mm" if is_metric else "in"
            t_unit = "°C" if is_metric else "°F"
            p_unit = "bar(g)" if is_metric else "psig"

            self.diameter_unit_label.setText(d_unit)
            self.diameter_spin.setDecimals(0 if is_metric else 2)
            self.diameter_spin.setValue(mm_to_unit(self.project.vessel_id_mm, d_unit))

            sieve = get_sieve_by_id(self.project.sieve_id)
            g_idx = self.grade_combo.findData(sieve["sieve_type"])
            if g_idx >= 0:
                self.grade_combo.setCurrentIndex(g_idx)
            sh_idx = self.shape_combo.findData(sieve["shape"])
            if sh_idx >= 0:
                self.shape_combo.setCurrentIndex(sh_idx)
            sz_idx = self.size_combo.findData(sieve["nominal_size"])
            if sz_idx >= 0:
                self.size_combo.setCurrentIndex(sz_idx)
            self.mix_sizes_chk.setChecked(self.project.mix_particle_sizes)
            self.size_combo.setEnabled(not self.project.mix_particle_sizes)

            self.aging_spin.setValue(self.project.aging_factor)
            self.total_beds_spin.setValue(self.project.total_beds)
            self.online_beds_spin.setValue(self.project.online_beds)
            self.ads_time_spin.setValue(self.project.adsorption_time_hr)

            self.regen_temp_unit_label.setText(t_unit)
            self.regen_temp_spin.setValue(c_to_unit(self.project.regen_temperature_c, t_unit))

            self.auto_regen_p_chk.setChecked(self.project.auto_regen_pressure)
            set_spin_readonly(self.regen_p_spin, self.project.auto_regen_pressure)
            self.regen_p_unit_label.setText(p_unit)
            self.regen_p_spin.setValue(barg_to_unit(self.project.regen_pressure_barg, p_unit))

            self.auto_wall_chk.setChecked(self.project.auto_wall_thickness)
            set_spin_readonly(self.wall_spin, self.project.auto_wall_thickness)
            self.wall_unit_label.setText(w_unit)
            self.wall_spin.setDecimals(1 if is_metric else 2)
            self.wall_spin.setValue(mm_to_unit(self.project.manual_wall_thickness_mm, w_unit))

            self.auto_subcycle_chk.setChecked(self.project.auto_subcycle_times)
            set_spin_readonly(self.heating_spin, self.project.auto_subcycle_times)
            set_spin_readonly(self.cooling_spin, self.project.auto_subcycle_times)
            self.heating_spin.setValue(self.project.heating_time_hr)
            self.cooling_spin.setValue(self.project.cooling_time_hr)
        finally:
            self._updating = False

    def switch_unit_system(self, new_system: str) -> None:
        self.project.unit_system = new_system
        self.load_from_project()

    def update_from_results(self, hydraulics: HydraulicsResult, regen: RegenResult) -> None:
        self._last_d_min_mm = hydraulics.min_vessel_id_mm
        is_metric = self.project.unit_system == "METRIC"
        w_unit = "mm" if is_metric else "in"

        if is_metric:
            self.dmin_label.setText(f"VELOCITY (D_MIN: {hydraulics.min_vessel_id_mm:.0f} MM)")
        else:
            self.dmin_label.setText(f"VELOCITY (D_MIN: {hydraulics.min_vessel_id_ft:.2f} FT)")

        util = int(round(hydraulics.velocity_utilization_pct))
        self.vel_bar.setMaximum(max(100, util + 10))
        self.vel_bar.setValue(util)
        self.vel_bar.setFormat(f"{hydraulics.velocity_utilization_pct:.1f}% of V_max")
        if hydraulics.velocity_utilization_pct > 100.0:
            self.vel_bar.setStyleSheet("QProgressBar::chunk { background-color: #ef4444; border-radius: 5px; }")
        elif hydraulics.velocity_utilization_pct > 90.0:
            self.vel_bar.setStyleSheet("QProgressBar::chunk { background-color: #f59e0b; border-radius: 5px; }")
        else:
            self.vel_bar.setStyleSheet("QProgressBar::chunk { background-color: #10b981; border-radius: 5px; }")

        self._updating = True
        try:
            if self.project.auto_regen_pressure:
                p_unit = "bar(g)" if is_metric else "psig"
                self.regen_p_spin.setValue(barg_to_unit(regen.regen_pressure_barg, p_unit))
                self.project.regen_pressure_barg = regen.regen_pressure_barg
            if self.project.auto_wall_thickness:
                self.project.manual_wall_thickness_mm = regen.wall_thickness_mm
                self.wall_spin.setValue(mm_to_unit(regen.wall_thickness_mm, w_unit))
            if self.project.auto_subcycle_times:
                self.project.heating_time_hr = regen.heating_time_hr
                self.project.cooling_time_hr = regen.cooling_time_hr
                self.heating_spin.setValue(regen.heating_time_hr)
                self.cooling_spin.setValue(regen.cooling_time_hr)
        finally:
            self._updating = False

    def _on_apply_dmin(self) -> None:
        recommended_mm = math.ceil(self._last_d_min_mm / 50.0) * 50.0
        self.project.vessel_id_mm = max(300.0, float(recommended_mm))
        self.load_from_project()
        self.changed.emit()

    def _on_beds_changed(self) -> None:
        if self._updating:
            return
        total = self.total_beds_spin.value()
        online = self.online_beds_spin.value()
        if online >= total:
            online = total - 1
            self._updating = True
            self.online_beds_spin.setValue(online)
            self._updating = False
        self.project.total_beds = total
        self.project.online_beds = online
        self.changed.emit()

    def _on_auto_toggled(self) -> None:
        if self._updating:
            return
        self.project.auto_regen_pressure = self.auto_regen_p_chk.isChecked()
        set_spin_readonly(self.regen_p_spin, self.project.auto_regen_pressure)

        self.project.auto_wall_thickness = self.auto_wall_chk.isChecked()
        set_spin_readonly(self.wall_spin, self.project.auto_wall_thickness)

        self.project.auto_subcycle_times = self.auto_subcycle_chk.isChecked()
        set_spin_readonly(self.heating_spin, self.project.auto_subcycle_times)
        set_spin_readonly(self.cooling_spin, self.project.auto_subcycle_times)
        self.changed.emit()

    def _on_mix_sizes_toggled(self, checked: bool) -> None:
        if self._updating:
            return
        self.size_combo.setEnabled(not checked)
        self._on_input_changed()

    def _on_input_changed(self) -> None:
        if self._updating:
            return
        is_metric = self.project.unit_system == "METRIC"
        d_unit = "mm" if is_metric else "ft"
        w_unit = "mm" if is_metric else "in"
        t_unit = "°C" if is_metric else "°F"
        p_unit = "bar(g)" if is_metric else "psig"

        self.project.vessel_id_mm = unit_to_mm(self.diameter_spin.value(), d_unit)
        grade = str(self.grade_combo.currentData())
        shape = str(self.shape_combo.currentData())
        mix_sizes = self.mix_sizes_chk.isChecked()
        nominal_size = '1/8"' if mix_sizes else str(self.size_combo.currentData())
        selected_sieve = find_sieve(grade, nominal_size, shape)
        self.project.sieve_id = str(selected_sieve["id"])
        self.project.mix_particle_sizes = mix_sizes
        self.project.aging_factor = self.aging_spin.value()
        self.project.adsorption_time_hr = self.ads_time_spin.value()
        self.project.regen_temperature_c = unit_to_c(self.regen_temp_spin.value(), t_unit)

        if not self.project.auto_regen_pressure:
            self.project.regen_pressure_barg = unit_to_barg(self.regen_p_spin.value(), p_unit)
        if not self.project.auto_wall_thickness:
            self.project.manual_wall_thickness_mm = unit_to_mm(self.wall_spin.value(), w_unit)
        if not self.project.auto_subcycle_times:
            self.project.heating_time_hr = self.heating_spin.value()
            self.project.cooling_time_hr = self.cooling_spin.value()

        self.changed.emit()
