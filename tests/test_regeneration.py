"""Unit tests for thermal regeneration, project file serialization, and datasheet export."""

from __future__ import annotations

from pathlib import Path

from molsiv_designer.engine import evaluate_project
from molsiv_designer.models.component import GasComponent
from molsiv_designer.models.project import ProjectData
from molsiv_designer.reports.exporter import export_datasheet_pdf, render_datasheet_html


def test_regeneration_heat_duties_and_flowrate() -> None:
    """Verify regeneration heat duty breakdown (water, sieve, steel, loss, 2.5x Trachsel) and gas flow."""
    proj = ProjectData()
    res = evaluate_project(proj)
    rg = res.regen

    assert rg.q_water_kj > 1e5
    assert rg.q_sieve_kj > 1e5
    assert rg.q_steel_kj > 1e5
    expected_loss = 0.10 * (rg.q_water_kj + rg.q_sieve_kj + rg.q_steel_kj)
    assert abs(rg.q_loss_kj - expected_loss) < 1.0
    expected_total = 2.50 * (rg.q_water_kj + rg.q_sieve_kj + rg.q_steel_kj + rg.q_loss_kj)
    assert abs(rg.q_total_heater_kj - expected_total) < 1.0

    assert rg.heater_duty_kw > 50.0
    assert rg.regen_std_flow_sm3_h > 1000.0
    assert 2.0 <= rg.regen_slipstream_pct <= 25.0


def test_project_save_and_load_with_custom_components(tmp_path: Path) -> None:
    """Verify .msiv project serialization preserves custom components and all settings."""
    proj = ProjectData(project_name="Custom Component Serialization Test", unit_system="US_FIELD")
    proj.custom_components.append(
        GasComponent(
            id="C7H16",
            name="n-Heptane",
            formula="C7H16",
            mw=100.204,
            tc_k=540.2,
            pc_bar=27.4,
            omega=0.3495,
            cp_a_j_molk=166.0,
            cp_b_j_molk2=0.375,
            family="heavy_hc",
            is_custom=True,
        )
    )
    proj.composition_mol_pct["C7H16"] = 1.25

    msiv_path = tmp_path / "case1.msiv"
    proj.save_to_file(msiv_path)

    loaded = ProjectData.load_from_file(msiv_path)
    assert loaded.project_name == "Custom Component Serialization Test"
    assert loaded.unit_system == "US_FIELD"
    assert len(loaded.custom_components) == 1
    assert loaded.custom_components[0].id == "C7H16"
    assert abs(loaded.composition_mol_pct["C7H16"] - 1.25) < 1e-6


def test_html_datasheet_rendering(tmp_path: Path) -> None:
    """Verify process datasheet renders clean HTML and writes output file."""
    proj = ProjectData()
    res = evaluate_project(proj)
    html = render_datasheet_html(proj, res)
    assert "MOLECULAR SIEVE DEHYDRATION UNIT" in html
    assert "Equilibrium Zone" in html

    out_html = tmp_path / "datasheet.html"
    export_datasheet_pdf(proj, res, out_html)
    assert out_html.exists()
    assert out_html.stat().st_size > 1000
