"""Unit and headless UI tests for CoolProp / PyFluids gas component catalog and critical property estimation."""

from __future__ import annotations

import math
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from molsiv_designer.data.coolprop_catalog import (
    estimate_properties_from_coolprop,
    is_coolprop_available,
    list_coolprop_fluids,
)
from molsiv_designer.engine.thermo import evaluate_thermo
from molsiv_designer.models.component import GasComponent
from molsiv_designer.models.project import ProjectData
from molsiv_designer.ui.main_window import MainWindow
from molsiv_designer.ui.widgets.custom_component_dialog import CustomComponentDialog


def _get_app() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app  # type: ignore[return-value]


def test_coolprop_catalog_availability_and_listing() -> None:
    assert is_coolprop_available()
    fluids = list_coolprop_fluids()
    assert len(fluids) >= 130

    cp_names = {f.coolprop_name for f in fluids}
    for expected in (
        "n-Heptane",
        "n-Octane",
        "Benzene",
        "Toluene",
        "CycloHexane",
        "CarbonylSulfide",
        "SulfurDioxide",
        "Ammonia",
        "Ethylene",
        "Propylene",
        "m-Xylene",
        "p-Xylene",
    ):
        assert expected in cp_names

    process_count = sum(1 for f in fluids if f.category == "process")
    refrig_count = sum(1 for f in fluids if f.category == "refrigerant")
    assert process_count >= 50
    assert refrig_count >= 50


def test_coolprop_critical_property_estimation_benchmarks() -> None:
    heptane = estimate_properties_from_coolprop("n-Heptane")
    assert 99.8 <= heptane.mw <= 100.5
    assert 538.0 <= heptane.tc_k <= 542.0
    assert 27.0 <= heptane.pc_bar <= 27.8
    assert 0.33 <= heptane.omega <= 0.37
    assert 155.0 <= heptane.cp_a_j_molk <= 175.0
    assert heptane.family == "heavy_hc"

    benzene = estimate_properties_from_coolprop("Benzene")
    assert 77.8 <= benzene.mw <= 78.4
    assert 560.0 <= benzene.tc_k <= 564.0
    assert 48.5 <= benzene.pc_bar <= 49.5
    assert 0.20 <= benzene.omega <= 0.22
    assert benzene.formula == "C6H6"
    assert benzene.family == "heavy_hc"

    cos = estimate_properties_from_coolprop("CarbonylSulfide")
    assert 59.8 <= cos.mw <= 60.3
    assert 375.0 <= cos.tc_k <= 382.0
    assert 62.0 <= cos.pc_bar <= 66.0
    assert cos.family == "sour_h2s"

    # High-melting cyclic hydrocarbon where 248.15 K would be below Tmelt
    cyc = estimate_properties_from_coolprop("CycloHexane")
    assert 83.8 <= cyc.mw <= 84.5
    assert 551.0 <= cyc.tc_k <= 556.0
    assert cyc.cp_a_j_molk > 95.0


def test_coolprop_estimation_all_pure_fluids_no_errors() -> None:
    fluids = list_coolprop_fluids()
    for entry in fluids:
        est = estimate_properties_from_coolprop(entry.coolprop_name)
        assert math.isfinite(est.mw) and est.mw > 1.5
        assert math.isfinite(est.tc_k) and est.tc_k > 4.0
        assert math.isfinite(est.pc_bar) and est.pc_bar > 1.0
        assert math.isfinite(est.omega) and -0.45 <= est.omega <= 1.50
        assert math.isfinite(est.cp_a_j_molk) and est.cp_a_j_molk >= 18.0
        assert math.isfinite(est.cp_b_j_molk2) and est.cp_b_j_molk2 >= 0.0


def test_coolprop_component_thermo_and_msiv_persistence(tmp_path: Path) -> None:
    base_proj = ProjectData()
    base_res = evaluate_thermo(base_proj)

    toluene = estimate_properties_from_coolprop("Toluene").to_gas_component()
    cos = estimate_properties_from_coolprop("CarbonylSulfide").to_gas_component()
    assert toluene.source == "coolprop"
    assert toluene.coolprop_name == "Toluene"

    proj = ProjectData()
    proj.custom_components.extend([toluene, cos])
    proj.composition_mol_pct[toluene.id] = 2.0
    proj.composition_mol_pct[cos.id] = 1.0

    res = evaluate_thermo(proj)
    assert res.mw_mix > base_res.mw_mix + 1.5
    assert res.sg_mix > base_res.sg_mix
    assert res.z_factor < base_res.z_factor
    assert res.density_kg_m3 > base_res.density_kg_m3
    assert res.saturated_water_ppmv != base_res.saturated_water_ppmv

    # Round-trip save/load preserves source and coolprop_name
    msiv_path = tmp_path / "coolprop_case.msiv"
    proj.save_to_file(msiv_path)
    loaded = ProjectData.load_from_file(msiv_path)
    assert len(loaded.custom_components) == 2
    assert loaded.custom_components[0].source == "coolprop"
    assert loaded.custom_components[0].coolprop_name == "Toluene"

    # Legacy component dict without source/coolprop_name still loads cleanly
    legacy_comp = GasComponent.from_dict(
        {
            "id": "LegacyComp",
            "name": "Legacy Cut",
            "formula": "C10H22",
            "mw": 142.28,
            "tc_k": 617.7,
            "pc_bar": 21.1,
            "omega": 0.49,
            "cp_a_j_molk": 230.0,
            "cp_b_j_molk2": 0.50,
            "family": "heavy_hc",
            "is_custom": True,
        }
    )
    assert legacy_comp.source == "manual"
    assert legacy_comp.coolprop_name == ""


def test_custom_component_dialog_coolprop_search_and_add_to_main_window() -> None:
    app = _get_app()
    win = MainWindow()
    win.show()
    app.processEvents()

    old_mw = win.last_result.thermo.mw_mix
    old_wsat = win.last_result.thermo.saturated_water_ppmv

    # Open dialog, search for Toluene, verify CoolProp values populate, click Estimate, and accept
    dlg = CustomComponentDialog(win, theme_mode=win.theme_mode)
    assert dlg.category_combo.currentData() == "process"
    assert dlg.catalog_combo.count() >= 50

    dlg.search_edit.setText("Toluene")
    app.processEvents()
    assert dlg.catalog_combo.count() >= 2
    assert "Toluene" in dlg.name_edit.text()
    assert dlg.formula_edit.text() == "C7H8"
    assert 91.5 <= dlg.mw_spin.value() <= 92.6
    assert 310.0 <= dlg.tc_spin.value() <= 325.0  # ~318.6 °C

    dlg.cp_estimate_btn.click()
    dlg._on_accept()
    comp_toluene = dlg.get_component()
    assert comp_toluene is not None
    assert comp_toluene.source == "coolprop"
    assert comp_toluene.coolprop_name == "Toluene"

    # Verify isomer IDs don't collide even when sharing formula C8H10
    dlg.search_edit.setText("m-Xylene")
    app.processEvents()
    dlg._on_accept()
    comp_mx = dlg.get_component()

    dlg.search_edit.setText("p-Xylene")
    app.processEvents()
    dlg._on_accept()
    comp_px = dlg.get_component()
    assert comp_mx is not None and comp_px is not None
    assert comp_mx.id != comp_px.id

    # Add Toluene into MainWindow project and verify mixture + water recalculation
    win.project.custom_components.append(comp_toluene)
    win.project.composition_mol_pct[comp_toluene.id] = 3.0
    win.comp_panel.rebuild_table()
    win.recalculate()

    assert win.last_result.thermo.mw_mix > old_mw + 1.8
    assert win.last_result.thermo.saturated_water_ppmv != old_wsat

    dlg.close()
    win.close()
