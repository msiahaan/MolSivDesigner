"""Adsorption bed sizing engine (GPSA Chapter 20)."""

from __future__ import annotations

import math

from molsiv_designer.data.custom_components import get_layered_sieves
from molsiv_designer.models.project import ProjectData
from molsiv_designer.models.results import SizingResult, ThermoResult
from molsiv_designer.uom.converter import KG_TO_LB, MW_WATER

V_REF_M_MIN = 10.668  # 35.0 ft/min reference velocity in GPSA Eq. 20-16


def calculate_ct_temperature_factor(t_c: float) -> float:
    """GPSA Fig. 20-88 temperature correction factor C_T for molecular sieve water capacity.
    Reference 1.00 at 24°C (75°F).
    """
    if t_c <= 24.0:
        return min(1.03, 1.00 + 0.0015 * (24.0 - t_c))
    dt = t_c - 24.0
    # Smooth polynomial fit to GPSA Fig. 20-88 curve (24°C to 100°C)
    ct = 1.00 - 0.0045 * dt - 0.000045 * (dt ** 2)
    return max(0.45, min(1.03, ct))


def calculate_css_saturation_factor(rs_pct: float) -> float:
    """GPSA Fig. 20-87 relative saturation correction factor C_SS for molecular sieve.
    Molecular sieves have a very favorable Type I isotherm, retaining ~80% capacity even at 25% RS.
    """
    rs_clamped = max(1.0, min(100.0, rs_pct))
    if rs_clamped >= 98.0:
        return 1.00
    css = (rs_clamped / 100.0) ** 0.165
    return max(0.45, min(1.00, css))


def calculate_coadsorption_modifiers(
    sieve_type: str,
    y_h2s: float,
    y_co2: float,
    y_heavy_hc: float,
) -> tuple[float, float]:
    """Return (capacity_coads_factor, mtz_coads_factor) based on sieve pore size and feed gas.
    - 3A excludes H2S, CO2, and C4+ hydrocarbons by pore size (3 Å).
    - 4A, 5A, and 13X experience some competitive co-adsorption near the MTZ/outlet.
    """
    st = sieve_type.upper()
    if st == "3A":
        return 1.00, 1.00

    if st == "4A":
        penalty = 1.6 * y_h2s + 0.55 * y_co2 + 0.25 * y_heavy_hc
    elif st == "5A":
        penalty = 2.1 * y_h2s + 0.80 * y_co2 + 0.55 * y_heavy_hc
    else:  # 13X
        penalty = 2.4 * y_h2s + 0.95 * y_co2 + 1.05 * y_heavy_hc

    f_cap = max(0.72, 1.0 / (1.0 + penalty))
    f_mtz = min(1.30, 1.0 + 0.45 * penalty)
    return f_cap, f_mtz


def calculate_mtz_spec_factor(product_water_ppmv: float) -> float:
    """Calculate MTZ height modifier f_spec based on required product water content specification.
    - 1.0 ppmv is the GPSA cryogenic baseline (f_spec = 1.00)
    - 0.1 ppmv requires a deeper MTZ capture tail (f_spec = 1.12)
    - > 50 ppmv (e.g. 7 lb/MMscf pipeline spec) allows slightly shorter effective MTZ (f_spec = 0.88).
    """
    w_out = max(0.01, min(500.0, product_water_ppmv))
    factor = 1.00 - 0.052 * math.log10(w_out)
    return max(0.85, min(1.20, factor))


def evaluate_sizing(project: ProjectData, thermo: ThermoResult) -> SizingResult:
    """Calculate water load, equilibrium zone, MTZ, sieve weight, and vessel heights."""
    ez_sieve, mtz_sieve = get_layered_sieves(project.sieve_id, project.mix_particle_sizes)
    n_online = max(1, int(project.online_beds))
    n_total = max(n_online, int(project.total_beds))
    t_ads_hr = max(1.0, float(project.adsorption_time_hr))

    # 1. Net water removal rate (kg/h)
    delta_ppmv = max(0.0, thermo.inlet_water_ppmv - thermo.product_water_ppmv)
    water_removed_kg_h = thermo.molar_flow_kmol_h * (delta_ppmv * 1e-6) * MW_WATER
    water_removed_lb_h = water_removed_kg_h * KG_TO_LB

    # Per-online-bed water load over adsorption cycle
    water_load_per_bed_kg = (water_removed_kg_h * t_ads_hr) / n_online
    water_load_per_bed_lb = water_load_per_bed_kg * KG_TO_LB

    # 2. Effective Equilibrium Capacity (kg H2O / kg sieve)
    fresh_cap = float(ez_sieve["fresh_capacity_wt_frac"])
    f_age = max(0.30, min(1.00, float(project.aging_factor)))
    ct = calculate_ct_temperature_factor(project.feed_temperature_c)
    css = calculate_css_saturation_factor(thermo.relative_saturation_pct)
    f_coads, f_mtz_coads = calculate_coadsorption_modifiers(
        sieve_type=str(ez_sieve["sieve_type"]),
        y_h2s=thermo.y_h2s,
        y_co2=thermo.y_co2,
        y_heavy_hc=thermo.y_heavy_hc,
    )

    eff_cap = max(0.03, fresh_cap * f_age * ct * css * f_coads)

    # 3. Vessel Internal Area & Superficial Velocity
    vessel_id_m = max(0.15, float(project.vessel_id_mm) / 1000.0)
    bed_area_m2 = 0.25 * math.pi * (vessel_id_m ** 2)
    v_s_m_min = thermo.actual_flow_m3_h / (60.0 * n_online * bed_area_m2)

    # 4. Equilibrium Zone (EZ) Sieve Mass and Height
    rho_bulk_ez = float(ez_sieve["bulk_density_kg_m3"])
    sieve_mass_ez_kg = water_load_per_bed_kg / eff_cap
    ez_height_m = sieve_mass_ez_kg / (rho_bulk_ez * bed_area_m2)

    # 5. Mass Transfer Zone (MTZ) Height and Sieve Mass (GPSA Eq. 20-16)
    rho_bulk_mtz = float(mtz_sieve["bulk_density_kg_m3"])
    z_ref_m = float(mtz_sieve["z_ref_m"])
    mtz_spec_factor = calculate_mtz_spec_factor(thermo.product_water_ppmv)
    v_ratio = max(0.05, v_s_m_min / V_REF_M_MIN)
    mtz_height_m = z_ref_m * (v_ratio ** 0.30) * mtz_spec_factor * f_mtz_coads
    sieve_mass_mtz_kg = mtz_height_m * bed_area_m2 * rho_bulk_mtz

    # 6. Particle-Size Layer Split, Total Active Bed Height, Sieve Mass & T-T Height
    total_sieve_per_bed_kg = sieve_mass_ez_kg + sieve_mass_mtz_kg
    total_sieve_all_beds_kg = total_sieve_per_bed_kg * n_total

    if project.mix_particle_sizes:
        # Industry practice: 1/16" bottom layer is minimum 2.5 x MTZ; 1/8" top layer takes the remainder
        layer_1_16_mass_kg = min(total_sieve_per_bed_kg, 2.5 * sieve_mass_mtz_kg)
        layer_1_8_mass_kg = max(0.0, total_sieve_per_bed_kg - layer_1_16_mass_kg)
        layer_1_8_height_m = layer_1_8_mass_kg / (rho_bulk_ez * bed_area_m2)
        layer_1_16_height_m = layer_1_16_mass_kg / (rho_bulk_mtz * bed_area_m2)
        total_bed_height_m = layer_1_8_height_m + layer_1_16_height_m
    else:
        total_bed_height_m = ez_height_m + mtz_height_m
        if str(ez_sieve["nominal_size"]) == '1/16"':
            layer_1_8_mass_kg = 0.0
            layer_1_8_height_m = 0.0
            layer_1_16_mass_kg = total_sieve_per_bed_kg
            layer_1_16_height_m = total_bed_height_m
        else:
            layer_1_8_mass_kg = total_sieve_per_bed_kg
            layer_1_8_height_m = total_bed_height_m
            layer_1_16_mass_kg = 0.0
            layer_1_16_height_m = 0.0

    bed_volume_per_bed_m3 = total_bed_height_m * bed_area_m2

    # Top (150 mm) + bottom (150 mm) ceramic inert support ball layers = 0.30 m
    support_balls_height_m = 0.30
    # Inlet distributor + bottom outlet collector freeboard allowance
    freeboard_height_m = 0.45 + 0.15 * vessel_id_m
    tangent_to_tangent_m = total_bed_height_m + support_balls_height_m + freeboard_height_m

    ld_ratio = total_bed_height_m / vessel_id_m
    tt_ld_ratio = tangent_to_tangent_m / vessel_id_m

    return SizingResult(
        water_removed_kg_h=water_removed_kg_h,
        water_removed_lb_h=water_removed_lb_h,
        water_load_per_bed_kg=water_load_per_bed_kg,
        water_load_per_bed_lb=water_load_per_bed_lb,
        fresh_capacity_wt_frac=fresh_cap,
        aging_factor=f_age,
        ct_temp_factor=ct,
        css_sat_factor=css,
        coadsorption_factor=f_coads,
        effective_capacity_wt_frac=eff_cap,
        vessel_id_m=vessel_id_m,
        bed_area_m2=bed_area_m2,
        sieve_mass_ez_kg=sieve_mass_ez_kg,
        ez_height_m=ez_height_m,
        mtz_spec_factor=mtz_spec_factor,
        mtz_coads_factor=f_mtz_coads,
        mtz_height_m=mtz_height_m,
        sieve_mass_mtz_kg=sieve_mass_mtz_kg,
        total_bed_height_m=total_bed_height_m,
        total_sieve_per_bed_kg=total_sieve_per_bed_kg,
        total_sieve_all_beds_kg=total_sieve_all_beds_kg,
        bed_volume_per_bed_m3=bed_volume_per_bed_m3,
        support_balls_height_m=support_balls_height_m,
        freeboard_height_m=freeboard_height_m,
        tangent_to_tangent_m=tangent_to_tangent_m,
        ld_ratio=ld_ratio,
        tt_ld_ratio=tt_ld_ratio,
        layer_1_8_mass_kg=layer_1_8_mass_kg,
        layer_1_8_height_m=layer_1_8_height_m,
        layer_1_16_mass_kg=layer_1_16_mass_kg,
        layer_1_16_height_m=layer_1_16_height_m,
    )
