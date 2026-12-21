"""Modern Web-App Gas Composition Card with Visual Mole-% Bars, Preset Pills & Custom Components."""

from __future__ import annotations

from typing import Dict

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from molsiv_designer.models.project import ProjectData
from molsiv_designer.models.results import ThermoResult
from molsiv_designer.ui.theme import (
    apply_card_shadow,
    get_palette,
    strip_spinbox_buttons,
)
from molsiv_designer.ui.widgets.custom_component_dialog import CustomComponentDialog


class CompositionPanel(QFrame):
    """Web-App Gas Composition Card: Formula badges, visual mole-% bars, presets & custom components."""

    changed = Signal()

    PRESETS: Dict[str, Dict[str, float]] = {
        "Sweet Gas": {
            "CH4": 89.50, "C2H6": 5.20, "C3H8": 2.10, "iC4H10": 0.40,
            "nC4H10": 0.50, "iC5H12": 0.15, "nC5H12": 0.15, "C6_plus": 0.10,
            "N2": 1.10, "CO2": 0.80,
        },
        "Sour Gas": {
            "CH4": 82.00, "C2H6": 4.80, "C3H8": 1.90, "iC4H10": 0.35,
            "nC4H10": 0.45, "iC5H12": 0.15, "nC5H12": 0.15, "C6_plus": 0.20,
            "N2": 1.50, "CO2": 6.00, "H2S": 2.50,
        },
        "Rich Gas": {
            "CH4": 76.50, "C2H6": 10.50, "C3H8": 6.20, "iC4H10": 1.40,
            "nC4H10": 1.80, "iC5H12": 0.65, "nC5H12": 0.65, "C6_plus": 0.50,
            "N2": 0.80, "CO2": 1.00,
        },
        "Inert N₂": {
            "N2": 99.50, "O2": 0.20, "Ar": 0.30,
        },
    }

    FAMILY_BADGE_COLORS_LIGHT: Dict[str, tuple[str, str]] = {
        "hydrocarbon": ("#dbeafe", "#1d4ed8"),
        "heavy_hc": ("#fef3c7", "#b45309"),
        "sour_co2": ("#fce7f3", "#be185d"),
        "sour_h2s": ("#fee2e2", "#b91c1c"),
        "inert": ("#e2e8f0", "#334155"),
    }

    FAMILY_BADGE_COLORS_DARK: Dict[str, tuple[str, str]] = {
        "hydrocarbon": ("#1e3a8a", "#93c5fd"),
        "heavy_hc": ("#78350f", "#fde68a"),
        "sour_co2": ("#831843", "#f9a8d4"),
        "sour_h2s": ("#7f1d1d", "#fecaca"),
        "inert": ("#334155", "#e2e8f0"),
    }

    def __init__(self, project: ProjectData, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("webCard")
        self.project = project
        self._updating = False
        self._theme_mode = "LIGHT"
        self._spinboxes: Dict[str, QDoubleSpinBox] = {}
        self._bars: Dict[str, QProgressBar] = {}
        self._build_ui()
        apply_card_shadow(self, "LIGHT")
        self.rebuild_table()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        # 1. Card Header + Sum Pill + Normalize Button
        hdr = QHBoxLayout()
        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        title = QLabel("Feed Gas Composition")
        title.setObjectName("cardTitle")
        sub = QLabel("16 standard + custom components • Live VLE")
        sub.setObjectName("cardSubtitle")
        sub.setWordWrap(True)
        title_col.addWidget(title)
        title_col.addWidget(sub)
        hdr.addLayout(title_col)
        hdr.addStretch()

        self.sum_label = QLabel("100.00%")
        self.sum_label.setStyleSheet(
            "background-color: #dcfce7; color: #15803d; border: 1px solid #86efac; "
            "border-radius: 10px; padding: 3px 9px; font-size: 8.5pt; font-weight: 800;"
        )
        self.norm_btn = QPushButton("Normalize 100%")
        self.norm_btn.setObjectName("pillBtn")
        self.norm_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.norm_btn.clicked.connect(self.normalize_composition)

        hdr.addWidget(self.sum_label)
        hdr.addWidget(self.norm_btn)
        root.addLayout(hdr)

        # 2. Quick Preset Pill Buttons Row
        preset_row = QHBoxLayout()
        preset_row.setSpacing(6)
        preset_lbl = QLabel("PRESETS:")
        preset_lbl.setObjectName("fieldLabel")
        preset_row.addWidget(preset_lbl)
        for preset_name in self.PRESETS:
            btn = QPushButton(preset_name)
            btn.setObjectName("pillBtn")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _checked=False, name=preset_name: self._apply_preset(name))
            preset_row.addWidget(btn)
        preset_row.addStretch()
        root.addLayout(preset_row)

        # 3. Scrollable Modern Web Component List
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.rows_container = QWidget()
        self.rows_layout = QVBoxLayout(self.rows_container)
        self.rows_layout.setContentsMargins(0, 0, 4, 0)
        self.rows_layout.setSpacing(6)
        self.scroll.setWidget(self.rows_container)
        root.addWidget(self.scroll, 1)

        # 4. Add Custom Component Button
        action_row = QHBoxLayout()
        self.add_comp_btn = QPushButton("+ Add Component (CoolProp / PyFluids / Kesler-Lee)")
        self.add_comp_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_comp_btn.clicked.connect(self._open_add_custom_component)
        action_row.addWidget(self.add_comp_btn)
        root.addLayout(action_row)

        # 5. Sticky Bottom Live Mixture Properties & Saturated Water Sub-Card
        mix_card = QFrame()
        mix_card.setObjectName("subCard")
        mix_layout = QVBoxLayout(mix_card)
        mix_layout.setContentsMargins(12, 8, 12, 8)
        self.mix_summary_label = QLabel()
        self.mix_summary_label.setWordWrap(True)
        self.mix_summary_label.setStyleSheet("font-size: 8.5pt; background: transparent; border: none;")
        mix_layout.addWidget(self.mix_summary_label)
        root.addWidget(mix_card)

    def set_theme(self, mode: str) -> None:
        self._theme_mode = mode.upper()
        apply_card_shadow(self, mode)
        self.rebuild_table()

    def rebuild_table(self) -> None:
        """Build modern web component rows with formula pill badge, mole-% bar, and borderless % input."""
        self._updating = True
        try:
            while self.rows_layout.count():
                item = self.rows_layout.takeAt(0)
                w = item.widget()
                if w is not None:
                    w.deleteLater()

            self._spinboxes.clear()
            self._bars.clear()
            p = get_palette(self._theme_mode)

            for comp in self.project.all_components():
                val = self.project.composition_mol_pct.get(comp.id, 0.0)
                row_frame = QFrame()
                row_frame.setObjectName("subCard")
                row_layout = QHBoxLayout(row_frame)
                row_layout.setContentsMargins(10, 6, 10, 6)
                row_layout.setSpacing(8)

                # Formula Pill Badge (Theme-adaptive for Light & Dark Mode)
                badge_map = (
                    self.FAMILY_BADGE_COLORS_DARK
                    if self._theme_mode == "DARK"
                    else self.FAMILY_BADGE_COLORS_LIGHT
                )
                bg_c, fg_c = badge_map.get(comp.family, ("#334155", "#e2e8f0"))
                badge = QLabel(comp.formula)
                badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
                badge.setFixedWidth(68)
                badge.setStyleSheet(
                    f"background-color: {bg_c}; color: {fg_c}; border-radius: 6px; "
                    f"padding: 3px 4px; font-size: 8pt; font-weight: 800;"
                )
                row_layout.addWidget(badge)

                # Name + MW + Proportional Mole-% Bar
                mid_col = QVBoxLayout()
                mid_col.setSpacing(3)
                if comp.source == "coolprop":
                    tag = " • CoolProp"
                elif comp.source == "kesler_lee":
                    tag = " • Kesler-Lee"
                elif comp.is_custom:
                    tag = " • Custom"
                else:
                    tag = ""
                name_lbl = QLabel(f"{comp.name} <span style='color:{p.text_muted}; font-size:8pt;'>({comp.mw:.1f} g/mol{tag})</span>")
                name_lbl.setTextFormat(Qt.TextFormat.RichText)
                name_lbl.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
                name_lbl.setStyleSheet("font-weight: 600; font-size: 8.8pt; background: transparent; border: none;")

                bar = QProgressBar()
                bar.setRange(0, 1000)
                bar.setValue(int(min(1000, round(val * 10))))
                bar.setTextVisible(False)
                bar.setFixedHeight(5)
                bar.setStyleSheet(
                    f"QProgressBar {{ background-color: {p.bg_badge}; border-radius: 2px; border: none; }}"
                    f"QProgressBar::chunk {{ background-color: {p.accent_primary}; border-radius: 2px; }}"
                )
                mid_col.addWidget(name_lbl)
                mid_col.addWidget(bar)
                row_layout.addLayout(mid_col, 1)

                # Borderless Web % Spinbox
                spin = QDoubleSpinBox()
                strip_spinbox_buttons(spin)
                spin.setRange(0.0, 100.0)
                spin.setDecimals(3)
                spin.setSuffix(" %")
                spin.setFixedWidth(84)
                spin.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
                spin.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                spin.setValue(val)
                spin.valueChanged.connect(self._on_mol_pct_changed)
                row_layout.addWidget(spin)

                # Delete button for custom components
                if comp.is_custom:
                    del_btn = QPushButton("✕")
                    del_btn.setObjectName("pillBtn")
                    del_btn.setFixedWidth(26)
                    del_btn.setToolTip(f"Remove custom component {comp.name}")
                    del_btn.clicked.connect(lambda _c=False, cid=comp.id: self._delete_custom_by_id(cid))
                    row_layout.addWidget(del_btn)

                self._spinboxes[comp.id] = spin
                self._bars[comp.id] = bar
                self.rows_layout.addWidget(row_frame)

            self.rows_layout.addStretch()
        finally:
            self._updating = False

    def _on_mol_pct_changed(self) -> None:
        if self._updating:
            return
        for comp_id, spin in self._spinboxes.items():
            v = spin.value()
            self.project.composition_mol_pct[comp_id] = v
            if comp_id in self._bars:
                self._bars[comp_id].setValue(int(min(1000, round(v * 10))))
        self.changed.emit()

    def _apply_preset(self, preset_name: str) -> None:
        preset_map = self.PRESETS.get(preset_name, {})
        self._updating = True
        try:
            for comp_id, spin in self._spinboxes.items():
                val = preset_map.get(comp_id, 0.0)
                self.project.composition_mol_pct[comp_id] = val
                spin.setValue(val)
                if comp_id in self._bars:
                    self._bars[comp_id].setValue(int(min(1000, round(val * 10))))
        finally:
            self._updating = False
        self.changed.emit()

    def normalize_composition(self) -> None:
        total = sum(spin.value() for spin in self._spinboxes.values())
        if total <= 1e-9:
            return
        self._updating = True
        try:
            for comp_id, spin in self._spinboxes.items():
                norm_val = round((spin.value() / total) * 100.0, 3)
                self.project.composition_mol_pct[comp_id] = norm_val
                spin.setValue(norm_val)
                if comp_id in self._bars:
                    self._bars[comp_id].setValue(int(min(1000, round(norm_val * 10))))
        finally:
            self._updating = False
        self.changed.emit()

    def _open_add_custom_component(self) -> None:
        dlg = CustomComponentDialog(self, theme_mode=self._theme_mode)
        if dlg.exec() == CustomComponentDialog.DialogCode.Accepted:
            new_comp = dlg.get_component()
            if new_comp is None:
                return
            existing_ids = {c.id for c in self.project.all_components()}
            if new_comp.id in existing_ids:
                for idx, c in enumerate(self.project.custom_components):
                    if c.id == new_comp.id:
                        self.project.custom_components[idx] = new_comp
                        break
                else:
                    QMessageBox.information(
                        self,
                        "Component Already Exists",
                        f"'{new_comp.name}' ({new_comp.id}) is already in the 16 standard components list. "
                        f"Adjust its mole-% directly in the table above.",
                    )
                    return
            else:
                self.project.custom_components.append(new_comp)
                self.project.composition_mol_pct.setdefault(new_comp.id, 0.50)

            self.rebuild_table()
            self.changed.emit()

    def _delete_custom_by_id(self, comp_id: str) -> None:
        self.project.custom_components = [c for c in self.project.custom_components if c.id != comp_id]
        self.project.composition_mol_pct.pop(comp_id, None)
        self.rebuild_table()
        self.changed.emit()

    def update_from_thermo(self, thermo: ThermoResult) -> None:
        self.sum_label.setText(f"{thermo.raw_total_mol_pct:.2f}%")
        is_dark = self._theme_mode == "DARK"
        if abs(thermo.raw_total_mol_pct - 100.0) > 0.05:
            self.sum_label.setStyleSheet(
                "background-color: #78350f; color: #fde68a; border: 1px solid #f59e0b; "
                "border-radius: 10px; padding: 3px 9px; font-size: 8.5pt; font-weight: 800;"
                if is_dark
                else "background-color: #fef3c7; color: #b45309; border: 1px solid #fde68a; "
                "border-radius: 10px; padding: 3px 9px; font-size: 8.5pt; font-weight: 800;"
            )
        else:
            self.sum_label.setStyleSheet(
                "background-color: #064e3b; color: #6ee7b7; border: 1px solid #059669; "
                "border-radius: 10px; padding: 3px 9px; font-size: 8.5pt; font-weight: 800;"
                if is_dark
                else "background-color: #dcfce7; color: #15803d; border: 1px solid #86efac; "
                "border-radius: 10px; padding: 3px 9px; font-size: 8.5pt; font-weight: 800;"
            )

        self.mix_summary_label.setText(
            f"<b>Gas Mixture:</b> MW <b>{thermo.mw_mix:.2f}</b> g/mol  •  "
            f"SG <b>{thermo.sg_mix:.4f}</b>  •  Z <b>{thermo.z_factor:.4f}</b>  •  "
            f"ρ <b>{thermo.density_kg_m3:.2f}</b> kg/m³  •  μ <b>{thermo.viscosity_cp:.4f}</b> cP<br>"
            f"<b>Saturated H₂O @ Feed P, T:</b> "
            f"<b>{thermo.saturated_water_mg_sm3:.1f}</b> mg/Sm³  |  "
            f"<b>{thermo.saturated_water_ppmv:.1f}</b> ppmv  |  "
            f"<b>{thermo.saturated_water_lb_mmscf:.2f}</b> lb/MMscf"
        )
