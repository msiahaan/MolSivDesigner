"""Modern SaaS Web-App Card for Feed Gas Conditions & Water Content Specification."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from molsiv_designer.models.project import ProjectData
from molsiv_designer.models.results import ThermoResult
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
    convert_flow_between_units,
    ppmv_to_water_unit,
    unit_to_barg,
    unit_to_c,
    water_unit_to_ppmv,
)


class FeedPanel(QFrame):
    """Card 1: Feed Gas Operating Conditions & Inlet/Product Water Content (Web-App Card Style)."""

    changed = Signal()

    FLOW_UNITS = [
        ("Sm3/h", "Sm³/h (15°C)"),
        ("Nm3/h", "Nm³/h (0°C)"),
        ("MMSCFD", "MMSCFD (60°F)"),
        ("kg/h", "kg/h"),
        ("lb/hr", "lb/hr"),
    ]
    WATER_UNITS = [
        ("mg/Sm3", "mg/Sm³"),
        ("ppmv", "ppmv"),
        ("lb/MMscf", "lb/MMscf"),
        ("ppmw", "ppmw"),
    ]

    def __init__(self, project: ProjectData, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("webCard")
        self.project = project
        self._updating = False
        self._theme_mode = "LIGHT"
        self._last_mw_mix = 18.0
        self._last_z_std = 0.998
        self._last_rs_pct = 100.0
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
        title = QLabel("Feed Gas & Moisture Spec")
        title.setObjectName("cardTitle")
        sub = QLabel("Operating P, T, flowrate & downstream moisture")
        sub.setObjectName("cardSubtitle")
        sub.setWordWrap(True)
        title_col.addWidget(title)
        title_col.addWidget(sub)
        hdr.addLayout(title_col)
        hdr.addStretch()

        self.rs_badge = QLabel("100.0% Sat.")
        hdr.addWidget(self.rs_badge)
        root.addLayout(hdr)

        # Case / Project Name (Full width)
        self.project_name_edit = QLineEdit()
        self.project_name_edit.setPlaceholderText("Enter case or unit tag name...")
        self.project_name_edit.textChanged.connect(self._on_input_changed)
        root.addWidget(make_field_box("Project / Case Name", self.project_name_edit))

        # 2-Column Web Grid for Feed Pressure & Temperature
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(6)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)

        self.pressure_spin = QDoubleSpinBox()
        strip_spinbox_buttons(self.pressure_spin)
        self.pressure_spin.setRange(1.0, 3000.0)
        self.pressure_spin.setDecimals(2)
        self.pressure_unit_label = QLabel("bar(g)")
        self.pressure_unit_label.setObjectName("unitBadge")
        self.pressure_spin.valueChanged.connect(self._on_input_changed)
        p_group = make_merged_input_unit(self.pressure_spin, self.pressure_unit_label)
        grid.addWidget(make_field_box("Feed Pressure", p_group), 0, 0)

        self.temp_spin = QDoubleSpinBox()
        strip_spinbox_buttons(self.temp_spin)
        self.temp_spin.setRange(-40.0, 250.0)
        self.temp_spin.setDecimals(1)
        self.temp_unit_label = QLabel("°C")
        self.temp_unit_label.setObjectName("unitBadge")
        self.temp_spin.valueChanged.connect(self._on_input_changed)
        t_group = make_merged_input_unit(self.temp_spin, self.temp_unit_label)
        grid.addWidget(make_field_box("Feed Temperature", t_group), 0, 1)

        # Feed Flowrate (Spanning 2 columns with embedded unit selector)
        self.flow_spin = QDoubleSpinBox()
        strip_spinbox_buttons(self.flow_spin)
        self.flow_spin.setRange(1.0, 1e8)
        self.flow_spin.setDecimals(1)
        self.flow_unit_combo = QComboBox()
        guard_combobox(self.flow_unit_combo, 110)
        for code, label in self.FLOW_UNITS:
            self.flow_unit_combo.addItem(label, code)
        self.flow_spin.valueChanged.connect(self._on_input_changed)
        self.flow_unit_combo.currentIndexChanged.connect(self._on_flow_unit_changed)
        q_row = QHBoxLayout()
        q_row.setContentsMargins(0, 0, 0, 0)
        q_row.setSpacing(6)
        q_row.addWidget(self.flow_spin, 3)
        q_row.addWidget(self.flow_unit_combo, 2)
        q_wrap = QWidget()
        q_wrap.setLayout(q_row)
        grid.addWidget(make_field_box("Feed Gas Flowrate", q_wrap), 1, 0, 1, 2)

        # Pill Toggle Switch: Assume Water Saturated
        self.saturated_chk = ToggleSwitch("Assume Feed Gas is Water Saturated at Feed P & T", checked=True)
        self.saturated_chk.toggled.connect(self._on_saturated_toggled)
        grid.addWidget(self.saturated_chk, 2, 0, 1, 2)

        # Inlet Water & Product Water Spec side-by-side
        self.inlet_water_spin = QDoubleSpinBox()
        strip_spinbox_buttons(self.inlet_water_spin)
        self.inlet_water_spin.setRange(0.01, 200000.0)
        self.inlet_water_spin.setDecimals(1)
        set_spin_readonly(self.inlet_water_spin, True)
        self.inlet_water_unit_combo = QComboBox()
        guard_combobox(self.inlet_water_unit_combo, 88)
        for code, label in self.WATER_UNITS:
            self.inlet_water_unit_combo.addItem(label, code)
        self.inlet_water_spin.valueChanged.connect(self._on_input_changed)
        self.inlet_water_unit_combo.currentIndexChanged.connect(self._on_inlet_water_unit_changed)
        win_row = QHBoxLayout()
        win_row.setContentsMargins(0, 0, 0, 0)
        win_row.setSpacing(4)
        win_row.addWidget(self.inlet_water_spin, 1)
        win_row.addWidget(self.inlet_water_unit_combo)
        win_wrap = QWidget()
        win_wrap.setLayout(win_row)
        grid.addWidget(make_field_box("Inlet Water Content", win_wrap), 3, 0)

        self.product_water_spin = QDoubleSpinBox()
        strip_spinbox_buttons(self.product_water_spin)
        self.product_water_spin.setRange(0.001, 5000.0)
        self.product_water_spin.setDecimals(3)
        self.product_water_unit_combo = QComboBox()
        guard_combobox(self.product_water_unit_combo, 88)
        for code, label in self.WATER_UNITS:
            self.product_water_unit_combo.addItem(label, code)
        self.product_water_spin.valueChanged.connect(self._on_input_changed)
        self.product_water_unit_combo.currentIndexChanged.connect(self._on_product_water_unit_changed)
        wout_row = QHBoxLayout()
        wout_row.setContentsMargins(0, 0, 0, 0)
        wout_row.setSpacing(4)
        wout_row.addWidget(self.product_water_spin, 1)
        wout_row.addWidget(self.product_water_unit_combo)
        wout_wrap = QWidget()
        wout_wrap.setLayout(wout_row)
        grid.addWidget(make_field_box("Product Water Spec", wout_wrap), 3, 1)

        root.addLayout(grid)
        self._style_rs_badge()

    def _style_rs_badge(self) -> None:
        is_dark = self._theme_mode == "DARK"
        if self._last_rs_pct > 100.5:
            if is_dark:
                self.rs_badge.setStyleSheet(
                    "background-color: #7f1d1d; color: #fecaca; border: 1px solid #ef4444; "
                    "border-radius: 10px; padding: 3px 9px; font-size: 8pt; font-weight: 700;"
                )
            else:
                self.rs_badge.setStyleSheet(
                    "background-color: #fee2e2; color: #b91c1c; border: 1px solid #fca5a5; "
                    "border-radius: 10px; padding: 3px 9px; font-size: 8pt; font-weight: 700;"
                )
        else:
            if is_dark:
                self.rs_badge.setStyleSheet(
                    "background-color: #0c4a6e; color: #7dd3fc; border: 1px solid #0284c7; "
                    "border-radius: 10px; padding: 3px 9px; font-size: 8pt; font-weight: 700;"
                )
            else:
                self.rs_badge.setStyleSheet(
                    "background-color: #e0f2fe; color: #0369a1; border: 1px solid #bae6fd; "
                    "border-radius: 10px; padding: 3px 9px; font-size: 8pt; font-weight: 700;"
                )

    def set_theme(self, mode: str) -> None:
        self._theme_mode = mode.upper()
        self.saturated_chk.set_theme(self._theme_mode)
        apply_card_shadow(self, self._theme_mode)
        self._style_rs_badge()

    def load_from_project(self) -> None:
        self._updating = True
        try:
            self.project_name_edit.setText(self.project.project_name)
            is_metric = self.project.unit_system == "METRIC"
            p_unit = "bar(g)" if is_metric else "psig"
            t_unit = "°C" if is_metric else "°F"

            self.pressure_unit_label.setText(p_unit)
            self.temp_unit_label.setText(t_unit)

            self.pressure_spin.setValue(barg_to_unit(self.project.feed_pressure_barg, p_unit))
            self.temp_spin.setValue(c_to_unit(self.project.feed_temperature_c, t_unit))

            f_idx = self.flow_unit_combo.findData(self.project.flowrate_unit)
            if f_idx >= 0:
                self.flow_unit_combo.setCurrentIndex(f_idx)
            self.flow_spin.setValue(self.project.flowrate_value)

            self.saturated_chk.setChecked(self.project.assume_water_saturated)
            set_spin_readonly(self.inlet_water_spin, self.project.assume_water_saturated)

            in_idx = self.inlet_water_unit_combo.findData(self.project.inlet_water_unit)
            if in_idx >= 0:
                self.inlet_water_unit_combo.setCurrentIndex(in_idx)
            self.inlet_water_spin.setValue(
                ppmv_to_water_unit(
                    self.project.manual_inlet_water_ppmv,
                    self.project.inlet_water_unit,
                    mw_mix=self._last_mw_mix,
                )
            )

            out_idx = self.product_water_unit_combo.findData(self.project.product_water_unit)
            if out_idx >= 0:
                self.product_water_unit_combo.setCurrentIndex(out_idx)
            self.product_water_spin.setValue(
                ppmv_to_water_unit(
                    self.project.product_water_ppmv,
                    self.project.product_water_unit,
                    mw_mix=self._last_mw_mix,
                )
            )
        finally:
            self._updating = False

    def switch_unit_system(self, new_system: str) -> None:
        """Fix #1: Sync pressure, temperature, flowrate, inlet water, and product water units & values."""
        self._updating = True
        try:
            self.project.unit_system = new_system
            is_metric = new_system == "METRIC"
            p_unit = "bar(g)" if is_metric else "psig"
            t_unit = "°C" if is_metric else "°F"

            self.pressure_unit_label.setText(p_unit)
            self.temp_unit_label.setText(t_unit)
            self.pressure_spin.setValue(barg_to_unit(self.project.feed_pressure_barg, p_unit))
            self.temp_spin.setValue(c_to_unit(self.project.feed_temperature_c, t_unit))

            target_flow_unit = "Sm3/h" if is_metric else "MMSCFD"
            if self.project.flowrate_unit in ("Sm3/h", "MMSCFD"):
                new_q = convert_flow_between_units(
                    self.project.flowrate_value,
                    self.project.flowrate_unit,
                    target_flow_unit,
                    mw_mix=self._last_mw_mix,
                    z_std_iso=self._last_z_std,
                )
                self.project.flowrate_unit = target_flow_unit
                self.project.flowrate_value = new_q
                idx = self.flow_unit_combo.findData(target_flow_unit)
                if idx >= 0:
                    self.flow_unit_combo.setCurrentIndex(idx)
                self.flow_spin.setValue(new_q)

            target_w_unit = "mg/Sm3" if is_metric else "lb/MMscf"
            if self.project.inlet_water_unit in ("mg/Sm3", "lb/MMscf"):
                self.project.inlet_water_unit = target_w_unit
                w_idx = self.inlet_water_unit_combo.findData(target_w_unit)
                if w_idx >= 0:
                    self.inlet_water_unit_combo.setCurrentIndex(w_idx)
            self.inlet_water_spin.setValue(
                ppmv_to_water_unit(
                    self.project.manual_inlet_water_ppmv,
                    self.project.inlet_water_unit,
                    mw_mix=self._last_mw_mix,
                )
            )

            if self.project.product_water_unit in ("mg/Sm3", "lb/MMscf"):
                self.project.product_water_unit = target_w_unit
                out_idx = self.product_water_unit_combo.findData(target_w_unit)
                if out_idx >= 0:
                    self.product_water_unit_combo.setCurrentIndex(out_idx)
            self.product_water_spin.setValue(
                ppmv_to_water_unit(
                    self.project.product_water_ppmv,
                    self.project.product_water_unit,
                    mw_mix=self._last_mw_mix,
                )
            )
        finally:
            self._updating = False

    def update_from_thermo(self, thermo: ThermoResult) -> None:
        self._last_mw_mix = thermo.mw_mix
        self._last_z_std = thermo.z_std_iso
        self._last_rs_pct = thermo.relative_saturation_pct
        self._updating = True
        try:
            in_unit = str(self.inlet_water_unit_combo.currentData())
            if self.project.assume_water_saturated:
                val = ppmv_to_water_unit(thermo.saturated_water_ppmv, in_unit, mw_mix=thermo.mw_mix)
                self.inlet_water_spin.setValue(val)
                self.project.manual_inlet_water_ppmv = thermo.saturated_water_ppmv
            self.rs_badge.setText(f"{thermo.relative_saturation_pct:.1f}% Sat.")
            self._style_rs_badge()
        finally:
            self._updating = False

    def _on_saturated_toggled(self, checked: bool) -> None:
        if self._updating:
            return
        self.project.assume_water_saturated = checked
        set_spin_readonly(self.inlet_water_spin, checked)
        self.changed.emit()

    def _on_flow_unit_changed(self) -> None:
        if self._updating:
            return
        new_unit = str(self.flow_unit_combo.currentData())
        old_unit = self.project.flowrate_unit
        if new_unit != old_unit:
            self._updating = True
            try:
                converted = convert_flow_between_units(
                    self.flow_spin.value(),
                    old_unit,
                    new_unit,
                    mw_mix=self._last_mw_mix,
                    z_std_iso=self._last_z_std,
                )
                self.project.flowrate_unit = new_unit
                self.project.flowrate_value = converted
                self.flow_spin.setValue(converted)
            finally:
                self._updating = False
            self.changed.emit()

    def _on_inlet_water_unit_changed(self) -> None:
        if self._updating:
            return
        new_unit = str(self.inlet_water_unit_combo.currentData())
        self.project.inlet_water_unit = new_unit
        self._updating = True
        try:
            self.inlet_water_spin.setValue(
                ppmv_to_water_unit(
                    self.project.manual_inlet_water_ppmv,
                    new_unit,
                    mw_mix=self._last_mw_mix,
                )
            )
        finally:
            self._updating = False
        self.changed.emit()

    def _on_product_water_unit_changed(self) -> None:
        if self._updating:
            return
        new_unit = str(self.product_water_unit_combo.currentData())
        self.project.product_water_unit = new_unit
        self._updating = True
        try:
            self.product_water_spin.setValue(
                ppmv_to_water_unit(
                    self.project.product_water_ppmv,
                    new_unit,
                    mw_mix=self._last_mw_mix,
                )
            )
        finally:
            self._updating = False
        self.changed.emit()

    def _on_input_changed(self) -> None:
        if self._updating:
            return
        is_metric = self.project.unit_system == "METRIC"
        p_unit = "bar(g)" if is_metric else "psig"
        t_unit = "°C" if is_metric else "°F"

        self.project.project_name = self.project_name_edit.text().strip() or "Dehydration Case"
        self.project.feed_pressure_barg = unit_to_barg(self.pressure_spin.value(), p_unit)
        self.project.feed_temperature_c = unit_to_c(self.temp_spin.value(), t_unit)
        self.project.flowrate_value = self.flow_spin.value()
        self.project.flowrate_unit = str(self.flow_unit_combo.currentData())

        if not self.project.assume_water_saturated:
            in_unit = str(self.inlet_water_unit_combo.currentData())
            self.project.manual_inlet_water_ppmv = water_unit_to_ppmv(
                self.inlet_water_spin.value(), in_unit, mw_mix=self._last_mw_mix
            )

        out_unit = str(self.product_water_unit_combo.currentData())
        self.project.product_water_ppmv = water_unit_to_ppmv(
            self.product_water_spin.value(), out_unit, mw_mix=self._last_mw_mix
        )
        self.changed.emit()
