"""Unit tests for thermodynamic mixture properties, custom components, and saturated water content."""

from __future__ import annotations

from molsiv_designer.engine.thermo import evaluate_thermo
from molsiv_designer.models.component import GasComponent, estimate_kesler_lee_properties
from molsiv_designer.models.project import ProjectData
from molsiv_designer.uom.converter import (
    convert_flow_between_units,
    unit_to_barg,
    unit_to_c,
)


def test_bukacek_gpsa_benchmark_1000psia_100f() -> None:
    """Verify saturated water content against GPSA Fig. 20-4 / Bukacek benchmark:
    Sweet natural gas at 1000 psia (985.3 psig) and 100 °F (37.78 °C) holds ~61 lb/MMscf.
    """
    proj = ProjectData(
        feed_pressure_barg=unit_to_barg(1000.0, "psia"),
        feed_temperature_c=unit_to_c(100.0, "°F"),
        assume_water_saturated=True,
    )
    res = evaluate_thermo(proj)
    assert 57.0 <= res.saturated_water_lb_mmscf <= 65.0
    assert abs(res.inlet_water_ppmv - res.saturated_water_ppmv) < 1e-6
    assert abs(res.relative_saturation_pct - 100.0) < 1e-4


def test_manual_water_content_override() -> None:
    """When assume_water_saturated is False, manual inlet water is used and RS% is computed."""
    proj = ProjectData(
        feed_pressure_barg=65.0,
        feed_temperature_c=35.0,
        assume_water_saturated=False,
        manual_inlet_water_ppmv=400.0,
    )
    res = evaluate_thermo(proj)
    assert abs(res.inlet_water_ppmv - 400.0) < 1e-6
    assert res.relative_saturation_pct < 100.0


def test_custom_component_recalculates_mixture_and_saturated_water() -> None:
    """Adding a custom component must recalculate mixture MW, SG, Z, density, viscosity,
    and saturated water content.
    """
    base_proj = ProjectData()
    base_res = evaluate_thermo(base_proj)

    # Estimate properties of a heavy C9 condensate cut (MW=128, SG=0.75) via Kesler-Lee
    kl = estimate_kesler_lee_properties(mw=128.0, liquid_sg=0.75)
    c9_custom = GasComponent(
        id="C9_Cut",
        name="C9 Condensate Fraction",
        formula="C9H20",
        mw=128.0,
        tc_k=kl["tc_k"],
        pc_bar=kl["pc_bar"],
        omega=kl["omega"],
        cp_a_j_molk=kl["cp_a_j_molk"],
        cp_b_j_molk2=kl["cp_b_j_molk2"],
        family="heavy_hc",
        is_custom=True,
    )

    custom_proj = ProjectData()
    custom_proj.custom_components.append(c9_custom)
    custom_proj.composition_mol_pct["C9_Cut"] = 5.0
    custom_res = evaluate_thermo(custom_proj)

    # Mixture MW and SG must increase significantly with 5 mol% C9
    assert custom_res.mw_mix > base_res.mw_mix + 3.5
    assert custom_res.sg_mix > base_res.sg_mix + 0.12
    assert custom_res.z_factor < base_res.z_factor
    assert custom_res.density_kg_m3 > base_res.density_kg_m3
    # Heavy hydrocarbon gravity correction C_G reduces saturated water content slightly
    assert custom_res.gravity_correction_cg < base_res.gravity_correction_cg
    assert custom_res.saturated_water_ppmv != base_res.saturated_water_ppmv


def test_sour_gas_increases_saturated_water_content() -> None:
    """Adding H2S and CO2 increases saturated water content at elevated pressure (GPSA Eq. 20-4)."""
    sweet = ProjectData(feed_pressure_barg=75.0, feed_temperature_c=40.0)
    sweet_res = evaluate_thermo(sweet)

    sour = ProjectData(feed_pressure_barg=75.0, feed_temperature_c=40.0)
    sour.composition_mol_pct["CH4"] = 70.0
    sour.composition_mol_pct["H2S"] = 15.0
    sour.composition_mol_pct["CO2"] = 10.0
    sour_res = evaluate_thermo(sour)

    assert sour_res.saturated_water_lb_mmscf > sweet_res.saturated_water_lb_mmscf * 1.10


def test_standard_volumetric_reference_conditions() -> None:
    """Verify distinct reference temperatures between Sm3/h (15°C), Nm3/h (0°C), and MMSCFD (60°F)."""
    sm3_h = 100000.0
    nm3_h = convert_flow_between_units(sm3_h, "Sm3/h", "Nm3/h", mw_mix=18.0)
    # 273.15 / 288.15 = 0.94794 -> Nm3/h must be ~5.2% smaller numerically for same molar flow
    assert abs(nm3_h / sm3_h - (273.15 / 288.15)) < 1e-3

    mmscfd = convert_flow_between_units(sm3_h, "Sm3/h", "MMSCFD", mw_mix=18.0)
    back_sm3_h = convert_flow_between_units(mmscfd, "MMSCFD", "Sm3/h", mw_mix=18.0)
    assert abs(back_sm3_h - sm3_h) < 1e-4
