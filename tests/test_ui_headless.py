"""Headless UI integration tests for PySide6 MainWindow, SaaS Web-App Split-Dashboard,
Light & Dark Mode theme switcher, Segmented Pill Tabs, UOM switching, custom components,
2D vessel drawing interactive zones, and secondary Detailed Calculations window.
"""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QAbstractSpinBox, QApplication

from molsiv_designer.models.component import GasComponent
from molsiv_designer.ui.main_window import MainWindow
from molsiv_designer.ui.widgets.custom_component_dialog import CustomComponentDialog


def _get_app() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app  # type: ignore[return-value]


def test_main_window_startup_metric_and_unit_switching(tmp_path: Path) -> None:
    """Verify MainWindow starts in Metric Engineering & Light Mode, supports Dark Mode toggle,
    Segmented Pill Tabs, US Field unit conversion (including wall thickness mm/in and water units),
    sub-cycle heating/cooling toggle, and secondary Detailed Calculations window.
    """
    _get_app()
    win = MainWindow()
    win.show()

    # 1. Verify startup default is Metric Engineering & Light Mode
    assert win.project.unit_system == "METRIC"
    assert win.theme_mode == "LIGHT"
    assert win.feed_panel.pressure_unit_label.text() == "bar(g)"
    assert win.feed_panel.temp_unit_label.text() == "°C"
    assert win.vessel_panel.diameter_unit_label.text() == "mm"
    assert win.vessel_panel.wall_unit_label.text() == "mm"
    assert win.last_result is not None

    # Verify spinboxes render their internal QLineEdit with a valid non-collapsed width (> 30 px)
    app = _get_app()
    app.processEvents()
    assert win.feed_panel.pressure_spin.lineEdit().width() > 30
    assert win.feed_panel.flow_spin.lineEdit().width() > 30
    assert win.vessel_panel.diameter_spin.lineEdit().width() > 30

    # Verify read-only inputGroup cue on auto-managed fields (Fix #6)
    inlet_group = win.feed_panel.inlet_water_spin.property("_parentGroup")
    wall_group = win.vessel_panel.wall_spin.property("_parentGroup")
    assert wall_group.property("readOnly") == "true"

    # Verify sub-cycle timing controls exist and toggle read-only state (Fix #3)
    assert win.vessel_panel.heating_spin.isReadOnly()
    assert win.vessel_panel.cooling_spin.isReadOnly()
    win.vessel_panel.auto_subcycle_chk.setChecked(False)
    assert not win.vessel_panel.heating_spin.isReadOnly()
    assert not win.vessel_panel.cooling_spin.isReadOnly()
    win.vessel_panel.auto_subcycle_chk.setChecked(True)

    # Verify main window displays the 4 Hero KPI cards and 2D vessel drawing directly
    assert win.results_panel.vessel_diagram.isVisible()
    assert not hasattr(win.results_panel, "sizing_table")

    # 2. Test Segmented Pill Tabs on Left Sidebar ("1. Process & Vessel" <-> "2. Gas Composition")
    assert win.input_stack.currentIndex() == 0
    win.switch_input_tab(1)
    assert win.input_stack.currentIndex() == 1
    win.switch_input_tab(0)
    assert win.input_stack.currentIndex() == 0

    # 3. Test Light Mode <-> Dark Mode Theme Toggle & CustomComponentDialog (Fix #4 & #5)
    win.toggle_theme()
    assert win.theme_mode == "DARK"
    assert win.results_panel.vessel_diagram._theme_mode == "DARK"
    cc_dlg = CustomComponentDialog(win, theme_mode=win.theme_mode)
    cc_dlg.show()
    app.processEvents()
    assert cc_dlg.mw_spin.lineEdit().width() > 30
    cc_dlg.close()
    win.toggle_theme()
    assert win.theme_mode == "LIGHT"

    base_molar_flow = win.last_result.thermo.molar_flow_kmol_h
    base_sieve_mass = win.last_result.sizing.total_sieve_per_bed_kg

    # 4. Switch to US Field Units (Fix #1 & #2)
    us_idx = win.uom_combo.findData("US_FIELD")
    win.uom_combo.setCurrentIndex(us_idx)
    assert win.project.unit_system == "US_FIELD"
    assert win.feed_panel.pressure_unit_label.text() == "psig"
    assert win.feed_panel.temp_unit_label.text() == "°F"
    assert win.vessel_panel.diameter_unit_label.text() == "ft"
    assert win.vessel_panel.wall_unit_label.text() == "in"

    # Physical molar flow and sieve mass must remain invariant across unit system switch
    assert win.last_result is not None
    assert abs(win.last_result.thermo.molar_flow_kmol_h - base_molar_flow) / base_molar_flow < 1e-3
    assert abs(win.last_result.sizing.total_sieve_per_bed_kg - base_sieve_mass) / base_sieve_mass < 1e-3

    # 5. Switch back to Metric Engineering
    metric_idx = win.uom_combo.findData("METRIC")
    win.uom_combo.setCurrentIndex(metric_idx)
    assert win.project.unit_system == "METRIC"
    assert win.feed_panel.pressure_unit_label.text() == "bar(g)"
    assert win.vessel_panel.wall_unit_label.text() == "mm"

    # 6. Click "View Detailed Calculations ↗" button to open the secondary window
    win.results_panel.details_btn.click()
    dlg = win.results_panel._details_dialog
    assert dlg is not None
    assert dlg.isVisible()
    assert dlg.sizing_table.rowCount() >= 12
    assert dlg.hydraulics_table.rowCount() >= 8
    assert dlg.regen_table.rowCount() >= 8

    # 7. Add a custom component and verify live UI recalculation updates both main window and open dialog
    old_mw = win.last_result.thermo.mw_mix
    win.project.custom_components.append(
        GasComponent(
            id="C8H18",
            name="n-Octane",
            formula="n-C8H18",
            mw=114.231,
            tc_k=568.7,
            pc_bar=24.9,
            omega=0.3996,
            cp_a_j_molk=188.9,
            cp_b_j_molk2=0.425,
            family="heavy_hc",
            is_custom=True,
        )
    )
    win.project.composition_mol_pct["C8H18"] = 3.0
    win.comp_panel.rebuild_table()
    win.recalculate()
    assert win.last_result.thermo.mw_mix > old_mw + 2.0

    # 8. Test Auto D_min button
    win.vessel_panel._on_apply_dmin()
    assert win.last_result.hydraulics.velocity_utilization_pct <= 100.5

    # 8b. Test separated Sieve Grade, Shape, Size, and Mix Particle Sizes checkbox
    vp = win.vessel_panel
    assert not vp.mix_sizes_chk.isChecked()
    assert vp.size_combo.isEnabled()

    vp.grade_combo.setCurrentIndex(vp.grade_combo.findData("3A"))
    vp.shape_combo.setCurrentIndex(vp.shape_combo.findData("Pellet"))
    vp.size_combo.setCurrentIndex(vp.size_combo.findData('1/16"'))
    assert win.project.sieve_id == "3A_1_16_pellet"

    # Single size: diagram should render unified BED zone (not split EZ/MTZ)
    win.results_panel.vessel_diagram.repaint()
    zone_ids_single = [z[0] for z in win.results_panel.vessel_diagram._interactive_zones]
    assert "BED" in zone_ids_single
    assert "EZ" not in zone_ids_single

    # Enable Mix Particle Sizes: size_combo disables, diagram splits into EZ (1/8") and MTZ (1/16")
    vp.mix_sizes_chk.setChecked(True)
    assert win.project.mix_particle_sizes is True
    assert not vp.size_combo.isEnabled()
    assert win.project.sieve_id == "3A_1_8_pellet"
    win.results_panel.vessel_diagram.repaint()
    zone_ids_mixed = [z[0] for z in win.results_panel.vessel_diagram._interactive_zones]
    assert "EZ" in zone_ids_mixed and "MTZ" in zone_ids_mixed
    assert "BED" not in zone_ids_mixed

    # Reset back to unchecked
    vp.mix_sizes_chk.setChecked(False)
    assert vp.size_combo.isEnabled()

    # Verify window minimumSizeHint fits comfortably inside a 1280px screen after recalculation
    app.processEvents()
    assert win.minimumSizeHint().width() <= 1200

    # 9. Test PDF export
    pdf_file = tmp_path / "test_datasheet.pdf"
    from molsiv_designer.reports.exporter import export_datasheet_pdf
    export_datasheet_pdf(win.project, win.last_result, pdf_file)
    assert pdf_file.exists()
    assert pdf_file.stat().st_size > 1500

    # 10. Test "📖 User Guide" button & UserGuideDialog window
    win.user_guide_btn.click()
    ug_dlg = win._user_guide_dialog
    assert ug_dlg is not None
    assert ug_dlg.isVisible()
    assert ug_dlg.chapter_list.count() >= 8
    html_text = ug_dlg.browser.toHtml()
    assert "MolSivDesigner" in html_text
    assert "\\text{" not in html_text
    # Switch chapters and test search
    ug_dlg.chapter_list.setCurrentRow(3)
    ug_dlg.search_edit.setText("Ergun")
    ug_dlg._find_next_match()
    ug_dlg.close()

    dlg.close()
    win.close()
