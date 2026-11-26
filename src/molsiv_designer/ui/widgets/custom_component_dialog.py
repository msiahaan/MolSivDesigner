"""Modern SaaS Web-App Modal Dialog for adding a custom gas component (Catalog, Manual, or Kesler-Lee)."""

from __future__ import annotations

import re
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from molsiv_designer.data.custom_components import load_catalog_components
from molsiv_designer.models.component import GasComponent, estimate_kesler_lee_properties
from molsiv_designer.ui.theme import (
    apply_card_shadow,
    get_app_stylesheet,
    guard_combobox,
    make_field_box,
    make_merged_input_unit,
    strip_spinbox_buttons,
)


class CustomComponentDialog(QDialog):
    """Modal dialog enabling users to add a new component beyond the 16 default gas components."""

    def __init__(self, parent: QWidget | None = None, theme_mode: str = "LIGHT") -> None:
        super().__init__(parent)
        self._theme_mode = theme_mode.upper()
        self.setWindowTitle("Add Custom Gas Component")
        self.setMinimumWidth(520)
        self.setStyleSheet(get_app_stylesheet(self._theme_mode))
        self._catalog = load_catalog_components()
        self._result_component: Optional[GasComponent] = None
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # 1. Option A Card: Pre-Fill from Extended Chemical Catalog
        cat_card = QFrame()
        cat_card.setObjectName("webCard")
        apply_card_shadow(cat_card, self._theme_mode)
        cat_layout = QVBoxLayout(cat_card)
        cat_layout.setContentsMargins(14, 12, 14, 12)
        cat_layout.setSpacing(6)

        t1 = QLabel("Option A • Pre-Fill from Extended Chemical Catalog")
        t1.setObjectName("cardTitle")
        self.catalog_combo = QComboBox()
        guard_combobox(self.catalog_combo, 200)
        self.catalog_combo.addItem("-- Custom / User-Defined Component --", None)
        for comp in self._catalog:
            self.catalog_combo.addItem(f"{comp.name} ({comp.formula}) — MW {comp.mw:.2f}", comp)
        self.catalog_combo.currentIndexChanged.connect(self._on_catalog_selected)
        cat_layout.addWidget(t1)
        cat_layout.addWidget(make_field_box("Chemical Catalog Template", self.catalog_combo))
        layout.addWidget(cat_card)

        # 2. Option B Card: Kesler-Lee Pseudo-Component Estimator
        kl_card = QFrame()
        kl_card.setObjectName("webCard")
        apply_card_shadow(kl_card, self._theme_mode)
        kl_layout = QVBoxLayout(kl_card)
        kl_layout.setContentsMargins(14, 12, 14, 12)
        kl_layout.setSpacing(8)

        t2 = QLabel("Option B • Kesler-Lee Pseudo-Component Estimator")
        t2.setObjectName("cardTitle")
        s2 = QLabel("Auto-estimate Tc, Pc, ω & Cp from Molecular Weight and Specific Gravity / Boiling Point")
        s2.setObjectName("cardSubtitle")
        kl_layout.addWidget(t2)
        kl_layout.addWidget(s2)

        kl_grid = QGridLayout()
        kl_grid.setHorizontalSpacing(10)
        kl_grid.setColumnStretch(0, 1)
        kl_grid.setColumnStretch(1, 1)

        self.kl_sg_spin = QDoubleSpinBox()
        strip_spinbox_buttons(self.kl_sg_spin)
        self.kl_sg_spin.setRange(0.45, 1.25)
        self.kl_sg_spin.setDecimals(4)
        self.kl_sg_spin.setValue(0.7300)
        sg_badge = QLabel("60°F/60°F")
        sg_badge.setObjectName("unitBadge")
        kl_grid.addWidget(
            make_field_box("Liquid Specific Gravity", make_merged_input_unit(self.kl_sg_spin, sg_badge)), 0, 0
        )

        self.kl_tb_spin = QDoubleSpinBox()
        strip_spinbox_buttons(self.kl_tb_spin)
        self.kl_tb_spin.setRange(0.0, 650.0)
        self.kl_tb_spin.setDecimals(1)
        self.kl_tb_spin.setSpecialValueText("Auto from MW & SG")
        self.kl_tb_spin.setValue(0.0)
        tb_badge = QLabel("°C")
        tb_badge.setObjectName("unitBadge")
        kl_grid.addWidget(
            make_field_box("Normal Boiling Point (Opt.)", make_merged_input_unit(self.kl_tb_spin, tb_badge)), 0, 1
        )
        kl_layout.addLayout(kl_grid)

        self.kl_btn = QPushButton("⚡ Estimate Critical Properties via Kesler-Lee")
        self.kl_btn.setObjectName("detailsBtn")
        self.kl_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.kl_btn.clicked.connect(self._run_kesler_lee)
        kl_layout.addWidget(self.kl_btn)
        layout.addWidget(kl_card)

        # 3. Component Thermodynamic & Chemical Properties Card
        prop_card = QFrame()
        prop_card.setObjectName("webCard")
        apply_card_shadow(prop_card, self._theme_mode)
        prop_layout = QVBoxLayout(prop_card)
        prop_layout.setContentsMargins(14, 12, 14, 12)
        prop_layout.setSpacing(8)

        t3 = QLabel("Component Identification & Critical Properties")
        t3.setObjectName("cardTitle")
        prop_layout.addWidget(t3)

        p_grid = QGridLayout()
        p_grid.setHorizontalSpacing(10)
        p_grid.setVerticalSpacing(8)
        p_grid.setColumnStretch(0, 1)
        p_grid.setColumnStretch(1, 1)

        self.name_edit = QLineEdit("n-Heptane")
        self.formula_edit = QLineEdit("n-C7H16")
        p_grid.addWidget(make_field_box("Component Name", self.name_edit), 0, 0)
        p_grid.addWidget(make_field_box("Formula / Symbol", self.formula_edit), 0, 1)

        self.family_combo = QComboBox()
        guard_combobox(self.family_combo, 200)
        self.family_combo.addItem("Heavy Hydrocarbon (C4+ / Aromatic / Condensate)", "heavy_hc")
        self.family_combo.addItem("Light Hydrocarbon (Paraffin / Olefin)", "hydrocarbon")
        self.family_combo.addItem("Sour Acid Gas (H2S / Mercaptan-like)", "sour_h2s")
        self.family_combo.addItem("Acid Gas (CO2 / SO2-like)", "sour_co2")
        self.family_combo.addItem("Inert / Non-Hydrocarbon Gas", "inert")
        p_grid.addWidget(make_field_box("Chemical Family (Water Solubility & Sieve Behavior)", self.family_combo), 1, 0, 1, 2)

        self.mw_spin = QDoubleSpinBox()
        strip_spinbox_buttons(self.mw_spin)
        self.mw_spin.setRange(2.0, 500.0)
        self.mw_spin.setDecimals(3)
        self.mw_spin.setValue(100.204)
        mw_badge = QLabel("g/mol")
        mw_badge.setObjectName("unitBadge")
        p_grid.addWidget(make_field_box("Molecular Weight (MW)", make_merged_input_unit(self.mw_spin, mw_badge)), 2, 0)

        self.omega_spin = QDoubleSpinBox()
        strip_spinbox_buttons(self.omega_spin)
        self.omega_spin.setRange(-0.40, 1.50)
        self.omega_spin.setDecimals(4)
        self.omega_spin.setValue(0.3495)
        om_badge = QLabel("ω (-)")
        om_badge.setObjectName("unitBadge")
        p_grid.addWidget(make_field_box("Acentric Factor (ω)", make_merged_input_unit(self.omega_spin, om_badge)), 2, 1)

        self.tc_spin = QDoubleSpinBox()
        strip_spinbox_buttons(self.tc_spin)
        self.tc_spin.setRange(-260.0, 800.0)
        self.tc_spin.setDecimals(2)
        self.tc_spin.setValue(267.05)
        tc_badge = QLabel("°C")
        tc_badge.setObjectName("unitBadge")
        p_grid.addWidget(make_field_box("Critical Temp (Tc)", make_merged_input_unit(self.tc_spin, tc_badge)), 3, 0)

        self.pc_spin = QDoubleSpinBox()
        strip_spinbox_buttons(self.pc_spin)
        self.pc_spin.setRange(1.0, 300.0)
        self.pc_spin.setDecimals(2)
        self.pc_spin.setValue(27.40)
        pc_badge = QLabel("bar(a)")
        pc_badge.setObjectName("unitBadge")
        p_grid.addWidget(make_field_box("Critical Pressure (Pc)", make_merged_input_unit(self.pc_spin, pc_badge)), 3, 1)

        self.cp_spin = QDoubleSpinBox()
        strip_spinbox_buttons(self.cp_spin)
        self.cp_spin.setRange(15.0, 800.0)
        self.cp_spin.setDecimals(2)
        self.cp_spin.setValue(166.0)
        cp_badge = QLabel("J/(mol·K)")
        cp_badge.setObjectName("unitBadge")
        p_grid.addWidget(make_field_box("Ideal Gas Heat Capacity Cp (at 25 °C)", make_merged_input_unit(self.cp_spin, cp_badge)), 4, 0, 1, 2)

        prop_layout.addLayout(p_grid)
        layout.addWidget(prop_card)

        # Action Buttons Row
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("secondaryBtn")
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_btn.clicked.connect(self.reject)

        add_btn = QPushButton("+ Add Component to Gas Stream")
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.clicked.connect(self._on_accept)

        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(add_btn)
        layout.addLayout(btn_row)

    def _on_catalog_selected(self, index: int) -> None:
        comp: Optional[GasComponent] = self.catalog_combo.itemData(index)
        if comp is None:
            return
        self.name_edit.setText(comp.name)
        self.formula_edit.setText(comp.formula)
        self.mw_spin.setValue(comp.mw)
        self.tc_spin.setValue(comp.tc_k - 273.15)
        self.pc_spin.setValue(comp.pc_bar)
        self.omega_spin.setValue(comp.omega)
        self.cp_spin.setValue(comp.cp_a_j_molk)
        fam_idx = self.family_combo.findData(comp.family)
        if fam_idx >= 0:
            self.family_combo.setCurrentIndex(fam_idx)

    def _run_kesler_lee(self) -> None:
        mw = self.mw_spin.value()
        sg = self.kl_sg_spin.value()
        tb_c = self.kl_tb_spin.value()
        tb_k = (tb_c + 273.15) if tb_c > 0.0 else None

        est = estimate_kesler_lee_properties(mw=mw, liquid_sg=sg, tb_k=tb_k)
        self.tc_spin.setValue(est["tc_k"] - 273.15)
        self.pc_spin.setValue(est["pc_bar"])
        self.omega_spin.setValue(est["omega"])
        self.cp_spin.setValue(est["cp_a_j_molk"])

    def _on_accept(self) -> None:
        name = self.name_edit.text().strip()
        formula = self.formula_edit.text().strip() or name
        if not name:
            QMessageBox.warning(self, "Missing Name", "Please enter a component name.")
            return

        clean_id = re.sub(r"[^A-Za-z0-9_]+", "_", formula).strip("_") or "CustomComp"
        tc_k = self.tc_spin.value() + 273.15
        cp_a = self.cp_spin.value()
        cp_b = max(0.01, 0.0022 * cp_a)

        self._result_component = GasComponent(
            id=clean_id,
            name=name,
            formula=formula,
            mw=self.mw_spin.value(),
            tc_k=tc_k,
            pc_bar=self.pc_spin.value(),
            omega=self.omega_spin.value(),
            cp_a_j_molk=cp_a,
            cp_b_j_molk2=cp_b,
            family=str(self.family_combo.currentData()),
            is_default=False,
            is_custom=True,
        )
        self.accept()

    def get_component(self) -> Optional[GasComponent]:
        return self._result_component
