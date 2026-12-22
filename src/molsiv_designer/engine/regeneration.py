"""Thermal regeneration and cooling calculation engine (GPSA Chapter 20)."""

from __future__ import annotations

import math

from molsiv_designer.data.custom_components import get_layered_sieves
from molsiv_designer.engine.hydraulics import (
    KG_M3_TO_LB_FT3,
    PSI_PER_FT_TO_KPA_PER_M,
    modified_ergun_dp_psi_per_ft,
)
from molsiv_designer.engine.thermo import (
    R_GAS,
    calculate_gas_viscosity_cp,
    solve_peng_robinson_z,
)
from molsiv_designer.models.project import ProjectData
from molsiv_designer.models.results import RegenResult, SizingResult, ThermoResult
from molsiv_designer.uom.converter import (
    BAR_TO_PSI,
    KW_TO_MMBTU_HR,
    M_TO_FT,
    P_ATM_BAR,
    kmol_h_to_flow,
)

DELTA_H_WATER_KJ_KG = 4186.8   # 1800 Btu/lb desorption latent heat of water on molecular sieve
CP_STEEL_KJ_KGK = 0.502        # 0.12 Btu/(lb·°F) specific heat of carbon steel
RHO_STEEL_KG_M3 = 7850.0       # Density of carbon steel (kg/m³)
TRACHSEL_FACTOR = 2.50         # GPSA / Trachsel heat transfer efficiency factor


def estimate_asme_wall_thickness_mm(design_p_barg: float, vessel_id_mm: float) -> float:
    """Estimate vessel shell wall thickness (mm) per ASME Sec. VIII Div. 1 hoop stress
    using SA-516 Gr. 70 (allowable stress S = 138 MPa = 1380 bar, E = 1.0, CA = 3.0 mm).
    """
    p_bar = max(1.0, design_p_barg)
    r_i_mm = 0.5 * max(150.0, vessel_id_mm)
    s_bar = 1380.0
    e_weld = 1.0
    ca_mm = 3.0

    t_mm = (p_bar * r_i_mm) / max(100.0, s_bar * e_weld - 0.6 * p_bar) + ca_mm
    return max(10.0, round(t_mm, 1))


def minimum_required_regen_temp_c(product_water_ppmv: float, sieve_type: str) -> float:
    """Determine minimum recommended hot regeneration gas inlet temperature (°C)
    required to achieve the target downstream product water content specification.
    """
    w_out = max(0.005, product_water_ppmv)
    if w_out <= 0.10:
        base_t = 285.0  # Cryogenic LNG / NGL turboexpander (<0.1 ppmv)
    elif w_out <= 1.0:
        base_t = 260.0  # Standard < 1 ppmv dehydration
    elif w_out <= 10.0:
        base_t = 235.0
    else:
        base_t = 215.0  # Pipeline specification

    if sieve_type.upper() == "3A":
        # 3A typically regenerates slightly cooler (230-260°C) to avoid thermal crystal damage
        return min(260.0, base_t)
    return base_t


def evaluate_regeneration(
    project: ProjectData,
    thermo: ThermoResult,
    sizing: SizingResult,
) -> RegenResult:
    """Calculate regeneration heat duty breakdown, required regen gas flowrate, and regen hydraulics."""
    ez_sieve, mtz_sieve = get_layered_sieves(project.sieve_id, project.mix_particle_sizes)
    sieve = ez_sieve
    n_online = max(1, int(project.online_beds))
    n_total = max(n_online + 1, int(project.total_beds))
    n_regen_beds = max(1, n_total - n_online)

    # 1. Total available offline window per regenerating bed
    total_regen_window_hr = (project.adsorption_time_hr * n_regen_beds) / n_online

    if project.auto_subcycle_times:
        depress_hr = 0.25
        repress_hr = 0.25
        rem_hr = max(1.0, total_regen_window_hr - depress_hr - repress_hr)
        heating_hr = round(0.60 * rem_hr, 2)
        cooling_hr = round(0.40 * rem_hr, 2)
    else:
        depress_hr = max(0.05, project.depress_time_hr)
        heating_hr = max(0.50, project.heating_time_hr)
        cooling_hr = max(0.50, project.cooling_time_hr)
        repress_hr = max(0.05, project.repress_time_hr)

    # 2. Vessel Design Pressure, Wall Thickness & Steel Mass
    design_pressure_barg = max(project.feed_pressure_barg * 1.10, project.feed_pressure_barg + 2.0)
    if project.auto_wall_thickness:
        wall_thickness_mm = estimate_asme_wall_thickness_mm(design_pressure_barg, project.vessel_id_mm)
    else:
        wall_thickness_mm = max(6.0, float(project.manual_wall_thickness_mm))

    d_i_m = sizing.vessel_id_m
    t_w_m = wall_thickness_mm / 1000.0
    l_tt_m = sizing.tangent_to_tangent_m

    # Cylindrical shell volume + two 2:1 elliptical heads
    vol_shell_m3 = math.pi * (d_i_m + t_w_m) * t_w_m * l_tt_m
    vol_heads_m3 = 2.0 * 1.084 * (d_i_m ** 2) * t_w_m
    vessel_steel_mass_kg = RHO_STEEL_KG_M3 * (vol_shell_m3 + vol_heads_m3)

    # 3. Heat Duties (GPSA Eq. 20-17 to 20-21)
    # Bed reaches ~28°C (50°F) below hot regeneration gas inlet temperature
    t_hot_c = float(project.regen_temperature_c)
    t_bed_final_c = max(project.feed_temperature_c + 30.0, t_hot_c - 27.8)
    delta_t_bed_k = max(20.0, t_bed_final_c - project.feed_temperature_c)

    # Desorption heat of water + co-adsorbed H2S/CO2/HC allowance
    coads_heat_multiplier = 1.0 + 0.5 * (1.0 - sizing.coadsorption_factor)
    q_water_kj = sizing.water_load_per_bed_kg * DELTA_H_WATER_KJ_KG * coads_heat_multiplier

    cp_sieve = float(sieve["specific_heat_kj_kgk"])
    q_sieve_kj = sizing.total_sieve_per_bed_kg * cp_sieve * delta_t_bed_k
    q_steel_kj = vessel_steel_mass_kg * CP_STEEL_KJ_KGK * delta_t_bed_k
    q_loss_kj = 0.10 * (q_water_kj + q_sieve_kj + q_steel_kj)

    # GPSA Eq. 20-21 applies the 2.5x heat transfer factor across the regeneration heating step
    q_total_heater_kj = TRACHSEL_FACTOR * (q_water_kj + q_sieve_kj + q_steel_kj + q_loss_kj)
    heater_duty_kw = q_total_heater_kj / (heating_hr * 3600.0)
    heater_duty_mmbtu_hr = heater_duty_kw * KW_TO_MMBTU_HR

    # 4. Regeneration Gas Properties at (P_regen, T_hot)
    if project.auto_regen_pressure:
        regen_pressure_barg = max(1.0, min(22.0, round(project.feed_pressure_barg * 0.35, 1)))
    else:
        regen_pressure_barg = max(0.5, project.regen_pressure_barg)

    p_regen_bara = regen_pressure_barg + P_ATM_BAR
    t_hot_k = t_hot_c + 273.15
    t_avg_k = 0.5 * (t_hot_k + (project.feed_temperature_c + 273.15))

    all_comps = project.all_components()
    z_regen = solve_peng_robinson_z(t_hot_k, p_regen_bara, all_comps, thermo.mole_fractions)
    regen_gas_density_kg_m3 = (p_regen_bara * 1e5 * (thermo.mw_mix / 1000.0)) / (z_regen * R_GAS * t_hot_k)
    regen_visc_cp = calculate_gas_viscosity_cp(t_hot_k, regen_gas_density_kg_m3, thermo.mw_mix)

    # Mixture Cp at average regeneration temperature
    cp_ig_regen_j_molk = sum(
        thermo.mole_fractions.get(c.id, 0.0) * c.cp_molar_at_t(t_avg_k) for c in all_comps
    )
    cp_regen_kj_kgk = max(1.0, (cp_ig_regen_j_molk / max(2.0, thermo.mw_mix)) * 1.04)

    # Required regeneration gas mass flowrate (kg/h) per GPSA Eq. 20-21
    delta_t_gas_k = max(30.0, t_hot_c - project.feed_temperature_c)
    regen_mass_flow_kg_h = q_total_heater_kj / (cp_regen_kj_kgk * delta_t_gas_k * heating_hr)

    regen_kmol_h = regen_mass_flow_kg_h / max(2.0, thermo.mw_mix)
    regen_std_flow_sm3_h = kmol_h_to_flow(
        regen_kmol_h, "Sm3/h", mw_mix=thermo.mw_mix, z_std_iso=thermo.z_std_iso
    )
    regen_field_flow_mmscfd = kmol_h_to_flow(
        regen_kmol_h, "MMSCFD", mw_mix=thermo.mw_mix, z_std_iso=thermo.z_std_iso
    )
    regen_slipstream_pct = (regen_mass_flow_kg_h / max(1.0, thermo.mass_flow_kg_h)) * 100.0

    # 5. Upward Regeneration Velocity & Channeling Check (dP/L >= 0.01 psi/ft = 0.226 kPa/m)
    regen_actual_m3_h = regen_mass_flow_kg_h / max(0.01, regen_gas_density_kg_m3)
    regen_velocity_m_min = regen_actual_m3_h / (60.0 * sizing.bed_area_m2)
    regen_velocity_ft_min = regen_velocity_m_min * M_TO_FT

    l_bed = max(1e-6, sizing.total_bed_height_m)
    if project.mix_particle_sizes:
        f_ez = sizing.layer_1_8_height_m / l_bed
        f_mtz = sizing.layer_1_16_height_m / l_bed
    else:
        f_ez = sizing.ez_height_m / l_bed
        f_mtz = sizing.mtz_height_m / l_bed
    ergun_b_eff = f_ez * float(ez_sieve["ergun_b"]) + f_mtz * float(mtz_sieve["ergun_b"])
    ergun_c_eff = f_ez * float(ez_sieve["ergun_c"]) + f_mtz * float(mtz_sieve["ergun_c"])

    regen_dp_per_ft_psi = modified_ergun_dp_psi_per_ft(
        v_ft_min=regen_velocity_ft_min,
        mu_cp=regen_visc_cp,
        rho_lb_ft3=regen_gas_density_kg_m3 * KG_M3_TO_LB_FT3,
        ergun_b=ergun_b_eff,
        ergun_c=ergun_c_eff,
    )
    regen_dp_per_m_kpa = regen_dp_per_ft_psi * PSI_PER_FT_TO_KPA_PER_M
    regen_total_dp_bar = (regen_dp_per_ft_psi * (sizing.total_bed_height_m * M_TO_FT)) / BAR_TO_PSI
    channeling_check_passed = regen_dp_per_ft_psi >= 0.010

    min_req_temp_c = minimum_required_regen_temp_c(
        thermo.product_water_ppmv, str(sieve["sieve_type"])
    )

    return RegenResult(
        total_regen_window_hr=total_regen_window_hr,
        depress_time_hr=depress_hr,
        heating_time_hr=heating_hr,
        cooling_time_hr=cooling_hr,
        repress_time_hr=repress_hr,
        design_pressure_barg=design_pressure_barg,
        wall_thickness_mm=wall_thickness_mm,
        vessel_steel_mass_kg=vessel_steel_mass_kg,
        q_water_kj=q_water_kj,
        q_sieve_kj=q_sieve_kj,
        q_steel_kj=q_steel_kj,
        q_loss_kj=q_loss_kj,
        trachsel_factor=TRACHSEL_FACTOR,
        q_total_heater_kj=q_total_heater_kj,
        heater_duty_kw=heater_duty_kw,
        heater_duty_mmbtu_hr=heater_duty_mmbtu_hr,
        regen_pressure_barg=regen_pressure_barg,
        regen_inlet_temp_c=t_hot_c,
        min_required_regen_temp_c=min_req_temp_c,
        regen_gas_density_kg_m3=regen_gas_density_kg_m3,
        regen_mass_flow_kg_h=regen_mass_flow_kg_h,
        regen_std_flow_sm3_h=regen_std_flow_sm3_h,
        regen_field_flow_mmscfd=regen_field_flow_mmscfd,
        regen_slipstream_pct=regen_slipstream_pct,
        regen_velocity_m_min=regen_velocity_m_min,
        regen_dp_per_m_kpa=regen_dp_per_m_kpa,
        regen_dp_per_ft_psi=regen_dp_per_ft_psi,
        regen_total_dp_bar=regen_total_dp_bar,
        channeling_check_passed=channeling_check_passed,
    )
