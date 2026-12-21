"""Modern SaaS Web-App Modal Dialog for adding a custom gas component (CoolProp / PyFluids, Catalog, or Kesler-Lee)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional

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
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from molsiv_designer.data.coolprop_catalog import (
    DEFAULT_COOLPROP_ID_MAP,
    CoolPropFluidEntry,
    estimate_properties_from_coolprop,
    is_coolprop_available,
    list_coolprop_fluids,
)
from molsiv_designer.data.custom_components import load_catalog_components
from molsiv_designer.models.component import GasComponent, estimate_kesler_lee_properties
from molsiv_designer.ui.theme import (
    apply_card_shadow,
    get_app_stylesheet,
    get_palette,
    guard_combobox,
    make_field_box,
    make_merged_input_unit,
    strip_spinbox_buttons,
)


@dataclass
class _PickerItem:
    """Unified item representing either a CoolProp/PyFluids pure fluid or a built-in catalog component."""

    kind: str  # "coolprop" | "catalog"
    category: str  # "process" | "refrigerant" | "catalog"
    display_label: str
    search_blob: str
    coolprop_entry: Optional[CoolPropFluidEntry] = None
    catalog_comp: Optional[GasComponent] = None


class CustomComponentDialog(QDialog):
    """Modal dialog enabling users to add components from CoolProp/PyFluids, Catalog, or Kesler-Lee."""

    def __init__(self, parent: QWidget | None = None, theme_mode: str = "LIGHT") -> None:
        super().__init__(parent)
        self._theme_mode = theme_mode.upper()
        self.setWindowTitle("Add Gas Component (CoolProp / PyFluids / Kesler-Lee)")
        self.setMinimumWidth(560)
        self._fit_dialog_to_screen()
        self.setStyleSheet(get_app_stylesheet(self._theme_mode))

        self._catalog = load_catalog_components()
        self._coolprop_fluids = list_coolprop_fluids() if is_coolprop_available() else []
        self._all_items = self._build_picker_items()

        self._active_source = "coolprop" if self._coolprop_fluids else "catalog"
        self._active_coolprop_name = ""
        self._active_cp_b: Optional[float] = None
        self._updating_fields = False
        self._result_component: Optional[GasComponent] = None

        self._build_ui()
        self._populate_filtered_combo()

    def _fit_dialog_to_screen(self) -> None:
        screen = self.screen()
        if screen is not None:
            avail = screen.availableGeometry()
            w = min(640, max(560, int(avail.width() * 0.48)))
            h = min(740, max(560, int(avail.height() * 0.88)))
            self.resize(w, h)
        else:
            self.resize(610, 690)

    def _build_picker_items(self) -> List[_PickerItem]:
        items: List[_PickerItem] = []
        seen_formulas_in_cp: set[str] = set()

        for entry in self._coolprop_fluids:
            seen_formulas_in_cp.add(entry.formula.lower())
            cas_txt = f" [{entry.cas}]" if entry.cas else ""
            default_txt = f" • Standard ({entry.default_id_match})" if entry.default_id_match else ""
            label = f"{entry.display_name} ({entry.formula}) — CoolProp{cas_txt}{default_txt}"
            blob = " ".join(
                [
                    entry.display_name,
                    entry.coolprop_name,
                    entry.pyfluids_enum_name,
                    entry.formula,
                    entry.cas,
                ]
            ).lower()
            items.append(
                _PickerItem(
                    kind="coolprop",
                    category=entry.category,
                    display_label=label,
                    search_blob=blob,
                    coolprop_entry=entry,
                )
            )

        # Merge built-in JSON catalog entries (e.g., Methyl Mercaptan CH3SH not in CoolProp HEOS)
        for comp in self._catalog:
            cp_dup = comp.formula.replace("-", "").lower() in seen_formulas_in_cp
            if self._coolprop_fluids and cp_dup and comp.id != "CH3SH":
                # Keep catalog-only items like CH3SH always; also keep non-duplicate formulas
                continue
            label = f"{comp.name} ({comp.formula}) — Built-in Catalog (MW {comp.mw:.2f})"
            blob = f"{comp.name} {comp.formula} {comp.id} catalog".lower()
            items.append(
                _PickerItem(
                    kind="catalog",
                    category="process",
                    display_label=label,
                    search_blob=blob,
                    catalog_comp=comp,
                )
            )

        items.sort(key=lambda it: (0 if it.category == "process" else 1, it.display_label.lower()))
        return items

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 14, 14, 14)
        outer.setSpacing(10)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(2, 2, 6, 2)
        layout.setSpacing(12)

        # 1. Option A Card: CoolProp / PyFluids & Extended Chemical Catalog
        cat_card = QFrame()
        cat_card.setObjectName("webCard")
        apply_card_shadow(cat_card, self._theme_mode)
        cat_layout = QVBoxLayout(cat_card)
        cat_layout.setContentsMargins(14, 12, 14, 12)
        cat_layout.setSpacing(8)

        t1 = QLabel("Option A • CoolProp / PyFluids & Chemical Catalog")
        t1.setObjectName("cardTitle")
        s1_text = (
            f"Browse {len(self._coolprop_fluids)} pure CoolProp / PyFluids fluids + built-in catalog to auto-estimate critical & Cp properties"
            if self._coolprop_fluids
            else "Pre-fill from built-in extended chemical catalog (CoolProp/PyFluids not detected)"
        )
        s1 = QLabel(s1_text)
        s1.setObjectName("cardSubtitle")
        s1.setWordWrap(True)
        cat_layout.addWidget(t1)
        cat_layout.addWidget(s1)

        filter_grid = QGridLayout()
        filter_grid.setHorizontalSpacing(10)
        filter_grid.setVerticalSpacing(6)
        filter_grid.setColumnStretch(0, 3)
        filter_grid.setColumnStretch(1, 2)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search name, formula, or CAS (e.g. Benzene, COS, C7H8)...")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self._populate_filtered_combo)
        filter_grid.addWidget(make_field_box("Search Fluid Catalog", self.search_edit), 0, 0)

        self.category_combo = QComboBox()
        guard_combobox(self.category_combo, 150)
        self.category_combo.addItem("Process & Gas Fluids", "process")
        self.category_combo.addItem("All CoolProp Fluids + Catalog", "all")
        self.category_combo.addItem("Refrigerants & Specialty", "refrigerant")
        self.category_combo.addItem("Built-in Catalog Only", "catalog")
        self.category_combo.currentIndexChanged.connect(self._populate_filtered_combo)
        filter_grid.addWidget(make_field_box("Category Filter", self.category_combo), 0, 1)
        cat_layout.addLayout(filter_grid)

        self.catalog_combo = QComboBox()
        guard_combobox(self.catalog_combo, 220)
        self.catalog_combo.currentIndexChanged.connect(self._on_catalog_selected)
        cat_layout.addWidget(make_field_box("Select Component", self.catalog_combo))

        est_row = QHBoxLayout()
        est_row.setSpacing(8)
        self.cp_estimate_btn = QPushButton("⚡ Estimate Critical Properties via CoolProp / PyFluids")
        self.cp_estimate_btn.setObjectName("detailsBtn")
        self.cp_estimate_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.cp_estimate_btn.setEnabled(bool(self._coolprop_fluids))
        self.cp_estimate_btn.clicked.connect(self._run_coolprop_estimate)
        est_row.addWidget(self.cp_estimate_btn, 1)
        cat_layout.addLayout(est_row)

        self.source_badge = QLabel("Ready — select a fluid or run Kesler-Lee estimation below")
        self.source_badge.setObjectName("cardSubtitle")
        self.source_badge.setWordWrap(True)
        cat_layout.addWidget(self.source_badge)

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
        s2 = QLabel("For undefined hydrocarbon cuts (e.g. C9+ condensate) not listed in CoolProp / PyFluids")
        s2.setObjectName("cardSubtitle")
        s2.setWordWrap(True)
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
        self.kl_btn.setObjectName("secondaryBtn")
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
        self.formula_edit = QLineEdit("C7H16")
        p_grid.addWidget(make_field_box("Component Name", self.name_edit), 0, 0)
        p_grid.addWidget(make_field_box("Formula / Symbol", self.formula_edit), 0, 1)

        self.family_combo = QComboBox()
        guard_combobox(self.family_combo, 200)
        self.family_combo.addItem("Heavy Hydrocarbon (C4+ / Aromatic / Condensate)", "heavy_hc")
        self.family_combo.addItem("Light Hydrocarbon (Paraffin / Olefin)", "hydrocarbon")
        self.family_combo.addItem("Sour Acid Gas (H2S / COS / Mercaptan-like)", "sour_h2s")
        self.family_combo.addItem("Acid Gas (CO2 / SO2-like)", "sour_co2")
        self.family_combo.addItem("Inert / Non-Hydrocarbon Gas", "inert")
        p_grid.addWidget(
            make_field_box("Chemical Family (Water Solubility & Sieve Behavior)", self.family_combo), 1, 0, 1, 2
        )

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
        self.omega_spin.setRange(-0.45, 1.50)
        self.omega_spin.setDecimals(4)
        self.omega_spin.setValue(0.3495)
        om_badge = QLabel("ω (-)")
        om_badge.setObjectName("unitBadge")
        p_grid.addWidget(make_field_box("Acentric Factor (ω)", make_merged_input_unit(self.omega_spin, om_badge)), 2, 1)

        self.tc_spin = QDoubleSpinBox()
        strip_spinbox_buttons(self.tc_spin)
        self.tc_spin.setRange(-270.0, 900.0)
        self.tc_spin.setDecimals(2)
        self.tc_spin.setValue(267.05)
        tc_badge = QLabel("°C")
        tc_badge.setObjectName("unitBadge")
        p_grid.addWidget(make_field_box("Critical Temp (Tc)", make_merged_input_unit(self.tc_spin, tc_badge)), 3, 0)

        self.pc_spin = QDoubleSpinBox()
        strip_spinbox_buttons(self.pc_spin)
        self.pc_spin.setRange(1.0, 300.0)
        self.pc_spin.setDecimals(3)
        self.pc_spin.setValue(27.40)
        pc_badge = QLabel("bar(a)")
        pc_badge.setObjectName("unitBadge")
        p_grid.addWidget(make_field_box("Critical Pressure (Pc)", make_merged_input_unit(self.pc_spin, pc_badge)), 3, 1)

        self.cp_spin = QDoubleSpinBox()
        strip_spinbox_buttons(self.cp_spin)
        self.cp_spin.setRange(15.0, 1200.0)
        self.cp_spin.setDecimals(2)
        self.cp_spin.setValue(166.0)
        cp_badge = QLabel("J/(mol·K)")
        cp_badge.setObjectName("unitBadge")
        p_grid.addWidget(
            make_field_box("Ideal Gas Heat Capacity Cp (at 25 °C)", make_merged_input_unit(self.cp_spin, cp_badge)),
            4,
            0,
            1,
            2,
        )

        # Clear _active_cp_b if user manually edits Cp
        self.cp_spin.valueChanged.connect(self._on_manual_prop_edited)

        prop_layout.addLayout(p_grid)
        layout.addWidget(prop_card)
        layout.addStretch()

        scroll.setWidget(body)
        outer.addWidget(scroll, 1)

        # Sticky Action Buttons Row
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
        outer.addLayout(btn_row)

    def _populate_filtered_combo(self) -> None:
        query = self.search_edit.text().strip().lower()
        cat_filter = str(self.category_combo.currentData() or "process")

        self.catalog_combo.blockSignals(True)
        try:
            self.catalog_combo.clear()
            self.catalog_combo.addItem("-- Custom / User-Defined Component --", None)

            matched: List[_PickerItem] = []
            for item in self._all_items:
                if cat_filter == "process" and item.category != "process":
                    continue
                elif cat_filter == "refrigerant" and item.category != "refrigerant":
                    continue
                elif cat_filter == "catalog" and item.kind != "catalog":
                    continue
                if query and query not in item.search_blob:
                    continue
                matched.append(item)

            for item in matched:
                self.catalog_combo.addItem(item.display_label, item)

            # Auto-select first real match when user is typing a search query or on initial load
            if matched and query:
                self.catalog_combo.setCurrentIndex(1)
            elif matched and not query:
                # Default to n-Heptane if present in process filter, else first match
                preferred_idx = 1
                for i in range(1, self.catalog_combo.count()):
                    it: Optional[_PickerItem] = self.catalog_combo.itemData(i)
                    if it and it.coolprop_entry and it.coolprop_entry.coolprop_name == "n-Heptane":
                        preferred_idx = i
                        break
                self.catalog_combo.setCurrentIndex(preferred_idx)
        finally:
            self.catalog_combo.blockSignals(False)

        if self.catalog_combo.currentIndex() > 0:
            self._on_catalog_selected(self.catalog_combo.currentIndex())

    def _set_source_badge(self, text: str, tone: str = "info") -> None:
        p = get_palette(self._theme_mode)
        if tone == "warn":
            bg = "#78350f" if self._theme_mode == "DARK" else "#fef3c7"
            fg = "#fde68a" if self._theme_mode == "DARK" else "#b45309"
        elif tone == "ok":
            bg = "#064e3b" if self._theme_mode == "DARK" else "#dcfce7"
            fg = "#6ee7b7" if self._theme_mode == "DARK" else "#15803d"
        else:
            bg = p.accent_soft_bg
            fg = p.accent_soft_text
        self.source_badge.setStyleSheet(
            f"background-color: {bg}; color: {fg}; border-radius: 6px; "
            f"padding: 5px 8px; font-size: 8.2pt; font-weight: 600;"
        )
        self.source_badge.setText(text)

    def _on_catalog_selected(self, index: int) -> None:
        item: Optional[_PickerItem] = self.catalog_combo.itemData(index)
        if item is None:
            self._active_source = "manual"
            self._active_coolprop_name = ""
            self._active_cp_b = None
            self.cp_estimate_btn.setEnabled(False)
            self._set_source_badge("Manual / custom component mode — enter properties below or use Kesler-Lee.", "info")
            return

        if item.kind == "coolprop" and item.coolprop_entry is not None:
            self.cp_estimate_btn.setEnabled(True)
            self._apply_coolprop_entry(item.coolprop_entry.coolprop_name)
        elif item.kind == "catalog" and item.catalog_comp is not None:
            self.cp_estimate_btn.setEnabled(False)
            self._apply_catalog_comp(item.catalog_comp)

    def _apply_coolprop_entry(self, fluid_key: str) -> None:
        try:
            est = estimate_properties_from_coolprop(fluid_key)
        except Exception as exc:  # noqa: BLE001
            self._set_source_badge(f"CoolProp lookup error for '{fluid_key}': {exc}", "warn")
            return

        self._updating_fields = True
        try:
            self.name_edit.setText(est.display_name)
            self.formula_edit.setText(est.formula)
            self.mw_spin.setValue(est.mw)
            self.tc_spin.setValue(est.tc_k - 273.15)
            self.pc_spin.setValue(est.pc_bar)
            self.omega_spin.setValue(est.omega)
            self.cp_spin.setValue(est.cp_a_j_molk)
            fam_idx = self.family_combo.findData(est.family)
            if fam_idx >= 0:
                self.family_combo.setCurrentIndex(fam_idx)
        finally:
            self._updating_fields = False

        self._active_source = "coolprop"
        self._active_coolprop_name = est.coolprop_name
        self._active_cp_b = est.cp_b_j_molk2

        tb_txt = f"  •  Tb: {est.tb_k - 273.15:.1f} °C" if est.tb_k is not None else ""
        if est.default_id_match:
            self._set_source_badge(
                f"Source: CoolProp / PyFluids{tb_txt}  •  Note: '{est.default_id_match}' is already in the 16 standard components list.",
                "warn",
            )
        else:
            self._set_source_badge(
                f"Source: CoolProp / PyFluids (HEOS){tb_txt}  •  dCp/dT: {est.cp_b_j_molk2:.4f} J/(mol·K²)",
                "ok",
            )

    def _apply_catalog_comp(self, comp: GasComponent) -> None:
        self._updating_fields = True
        try:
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
        finally:
            self._updating_fields = False

        self._active_source = "catalog"
        self._active_coolprop_name = ""
        self._active_cp_b = comp.cp_b_j_molk2
        self._set_source_badge(
            f"Source: Built-in Extended Catalog  •  dCp/dT: {comp.cp_b_j_molk2:.4f} J/(mol·K²)",
            "ok",
        )

    def _run_coolprop_estimate(self) -> None:
        item: Optional[_PickerItem] = self.catalog_combo.currentData()
        if item and item.kind == "coolprop" and item.coolprop_entry is not None:
            self._apply_coolprop_entry(item.coolprop_entry.coolprop_name)
        elif self._active_coolprop_name:
            self._apply_coolprop_entry(self._active_coolprop_name)

    def _run_kesler_lee(self) -> None:
        mw = self.mw_spin.value()
        sg = self.kl_sg_spin.value()
        tb_c = self.kl_tb_spin.value()
        tb_k = (tb_c + 273.15) if tb_c > 0.0 else None

        est = estimate_kesler_lee_properties(mw=mw, liquid_sg=sg, tb_k=tb_k)
        self._updating_fields = True
        try:
            self.tc_spin.setValue(est["tc_k"] - 273.15)
            self.pc_spin.setValue(est["pc_bar"])
            self.omega_spin.setValue(est["omega"])
            self.cp_spin.setValue(est["cp_a_j_molk"])
        finally:
            self._updating_fields = False

        self._active_source = "kesler_lee"
        self._active_coolprop_name = ""
        self._active_cp_b = est["cp_b_j_molk2"]
        self._set_source_badge(
            f"Source: Kesler-Lee Correlation  •  Est. Tb: {est['tb_k'] - 273.15:.1f} °C  •  dCp/dT: {est['cp_b_j_molk2']:.4f} J/(mol·K²)",
            "ok",
        )

    def _on_manual_prop_edited(self) -> None:
        if not self._updating_fields:
            self._active_cp_b = None
            if self._active_source == "coolprop":
                self._active_source = "manual"

    def _on_accept(self) -> None:
        name = self.name_edit.text().strip()
        formula = self.formula_edit.text().strip() or name
        if not name:
            QMessageBox.warning(self, "Missing Name", "Please enter a component name.")
            return

        if self._active_coolprop_name and self._active_coolprop_name in DEFAULT_COOLPROP_ID_MAP:
            clean_id = DEFAULT_COOLPROP_ID_MAP[self._active_coolprop_name]
        elif self._active_coolprop_name:
            clean_id = re.sub(r"[^A-Za-z0-9_]+", "_", self._active_coolprop_name).strip("_") or "CustomComp"
        else:
            clean_id = re.sub(r"[^A-Za-z0-9_]+", "_", name if name != formula else formula).strip("_") or "CustomComp"
        tc_k = self.tc_spin.value() + 273.15
        cp_a = self.cp_spin.value()
        cp_b = self._active_cp_b if self._active_cp_b is not None else max(0.01, 0.0022 * cp_a)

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
            source=self._active_source,
            coolprop_name=self._active_coolprop_name,
        )
        self.accept()

    def get_component(self) -> Optional[GasComponent]:
        return self._result_component
