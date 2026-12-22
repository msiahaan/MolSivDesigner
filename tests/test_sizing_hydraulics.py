"""Unit tests for adsorption bed sizing, hydraulics, Ergun pressure drop, and design validation."""

from __future__ import annotations

from molsiv_designer.engine import evaluate_project
from molsiv_designer.models.project import ProjectData


def test_adsorption_bed_sizing_and_hydraulics() -> None:
    """Verify EZ height, MTZ height, sieve weight, Ergun dP/L, and D_min on baseline project."""
    proj = ProjectData(
        feed_pressure_barg=65.0,
        feed_temperature_c=35.0,
        flowrate_value=150000.0,
        flowrate_unit="Sm3/h",
        vessel_id_mm=2400.0,
        product_water_ppmv=0.10,
    )
    res = evaluate_project(proj)

    assert res.sizing.water_removed_kg_h > 50.0
    assert res.sizing.water_load_per_bed_kg > 600.0
    assert 0.08 <= res.sizing.effective_capacity_wt_frac <= 0.16
    assert res.sizing.ez_height_m > 1.0
    assert 0.40 <= res.sizing.mtz_height_m <= 0.85
    assert abs(res.sizing.total_bed_height_m - (res.sizing.ez_height_m + res.sizing.mtz_height_m)) < 1e-6
    assert res.sizing.tangent_to_tangent_m > res.sizing.total_bed_height_m + 0.60

    # Hydraulics checks
    assert res.hydraulics.superficial_velocity_m_min > 1.0
    assert res.hydraulics.max_velocity_m_min > 5.0
    assert res.hydraulics.dp_per_ft_psi > 0.01
    assert res.hydraulics.min_vessel_id_mm > 1000.0


def test_undersized_vessel_diameter_triggers_hydraulic_error() -> None:
    """If user enters an internal vessel diameter smaller than D_min, validator flags an ERROR."""
    proj = ProjectData(
        feed_pressure_barg=65.0,
        feed_temperature_c=35.0,
        flowrate_value=250000.0,
        flowrate_unit="Sm3/h",
        vessel_id_mm=1200.0,  # Intentionally undersized
    )
    res = evaluate_project(proj)
    assert res.hydraulics.velocity_utilization_pct > 100.0
    assert res.hydraulics.min_vessel_id_mm > 1200.0
    assert any(i.severity == "ERROR" and i.category == "Hydraulics" for i in res.issues)


def test_3a_vs_4a_coadsorption_and_cos_warning() -> None:
    """When H2S and CO2 are present, 4A experiences co-adsorption penalty and triggers COS warning,
    whereas 3A excludes H2S/CO2 (f_coads = 1.0) and has no COS warning.
    """
    proj_4a = ProjectData(sieve_id="4A_1_8_bead")
    proj_4a.composition_mol_pct["H2S"] = 1.5
    proj_4a.composition_mol_pct["CO2"] = 4.0
    res_4a = evaluate_project(proj_4a)

    proj_3a = ProjectData(sieve_id="3A_1_8_bead")
    proj_3a.composition_mol_pct["H2S"] = 1.5
    proj_3a.composition_mol_pct["CO2"] = 4.0
    res_3a = evaluate_project(proj_3a)

    assert res_4a.sizing.coadsorption_factor < 1.0
    assert res_3a.sizing.coadsorption_factor == 1.0
    assert any("COS Formation" in i.title for i in res_4a.issues)
    assert not any("COS Formation" in i.title for i in res_3a.issues)


def test_product_water_spec_affects_mtz_and_min_regen_temp() -> None:
    """Stricter product water spec (0.05 ppmv vs 50 ppmv) requires a deeper MTZ and higher regen temp."""
    cryo = ProjectData(product_water_ppmv=0.05)
    pipe = ProjectData(product_water_ppmv=50.0)

    res_cryo = evaluate_project(cryo)
    res_pipe = evaluate_project(pipe)

    assert res_cryo.sizing.mtz_height_m > res_pipe.sizing.mtz_height_m
    assert res_cryo.regen.min_required_regen_temp_c > res_pipe.regen.min_required_regen_temp_c


def test_all_16_sieve_combinations_exist() -> None:
    """Verify all 4 grades x 2 sizes x 2 shapes resolve cleanly."""
    from molsiv_designer.data.custom_components import find_sieve

    for grade in ("3A", "4A", "5A", "13X"):
        for size in ('1/8"', '1/16"'):
            for shape in ("Bead", "Pellet"):
                s = find_sieve(grade, size, shape)
                assert s["sieve_type"] == grade
                assert s["nominal_size"] == size
                assert s["shape"] == shape


def test_mixed_particle_sizes_layered_bed() -> None:
    """Verify mixed particle size bed (1/8\" EZ + 1/16\" MTZ) has shorter MTZ than pure 1/8\"
    and lower pressure drop than pure 1/16\".
    """
    p_1_8 = ProjectData(sieve_id="4A_1_8_bead", mix_particle_sizes=False)
    p_1_16 = ProjectData(sieve_id="4A_1_16_bead", mix_particle_sizes=False)
    p_mix = ProjectData(sieve_id="4A_1_8_bead", mix_particle_sizes=True)

    r_1_8 = evaluate_project(p_1_8)
    r_1_16 = evaluate_project(p_1_16)
    r_mix = evaluate_project(p_mix)

    assert r_mix.sizing.mtz_height_m < r_1_8.sizing.mtz_height_m
    assert abs(r_mix.sizing.mtz_height_m - r_1_16.sizing.mtz_height_m) < 1e-6
    assert abs(r_mix.sizing.layer_1_16_mass_kg - 2.5 * r_mix.sizing.sieve_mass_mtz_kg) < 1e-6
    assert abs((r_mix.sizing.layer_1_8_mass_kg + r_mix.sizing.layer_1_16_mass_kg) - r_mix.sizing.total_sieve_per_bed_kg) < 1e-6
    assert r_1_8.hydraulics.dp_per_m_kpa < r_mix.hydraulics.dp_per_m_kpa < r_1_16.hydraulics.dp_per_m_kpa
    assert r_mix.hydraulics.total_bed_dp_bar < r_1_16.hydraulics.total_bed_dp_bar
