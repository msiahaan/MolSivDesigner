"""Adsorption bed hydraulics and modified Ergun pressure drop engine (GPSA Eq. 20-12)."""

from __future__ import annotations

import math

from molsiv_designer.data.custom_components import get_layered_sieves
from molsiv_designer.models.project import ProjectData
from molsiv_designer.models.results import HydraulicsResult, SizingResult, ThermoResult
from molsiv_designer.uom.converter import BAR_TO_PSI, M_TO_FT

# 1 psi/ft = 6.894757 kPa / 0.3048 m = 22.62059 kPa/m
PSI_PER_FT_TO_KPA_PER_M = 22.62059
# 1 kg/m³ = 0.06242796 lb/ft³
KG_M3_TO_LB_FT3 = 0.06242796
# GPSA maximum design pressure drop gradient during adsorption: 0.333 psi/ft (7.533 kPa/m)
MAX_DP_PSI_PER_FT = 0.333


def modified_ergun_dp_psi_per_ft(
    v_ft_min: float,
    mu_cp: float,
    rho_lb_ft3: float,
    ergun_b: float,
    ergun_c: float,
) -> float:
    """Calculate pressure drop per foot (psi/ft) using GPSA Eq. 20-12:
    dP/L (psi/ft) = B * mu_cP * v_ft/min + C * rho_lb/ft3 * v_ft/min^2
    """
    v = max(0.0, v_ft_min)
    return ergun_b * mu_cp * v + ergun_c * rho_lb_ft3 * (v ** 2)


def solve_max_velocity_ft_min(
    mu_cp: float,
    rho_lb_ft3: float,
    ergun_b: float,
    ergun_c: float,
    max_dp_psi_ft: float = MAX_DP_PSI_PER_FT,
) -> float:
    """Solve quadratic GPSA Ergun equation for v_max (ft/min) at (dP/L)_max = 0.333 psi/ft."""
    a_coef = max(1e-9, ergun_c * max(0.001, rho_lb_ft3))
    b_coef = ergun_b * max(0.001, mu_cp)
    disc = (b_coef ** 2) + 4.0 * a_coef * max_dp_psi_ft
    v_max = (-b_coef + math.sqrt(disc)) / (2.0 * a_coef)
    return max(1.0, v_max)


def evaluate_hydraulics(
    project: ProjectData,
    thermo: ThermoResult,
    sizing: SizingResult,
) -> HydraulicsResult:
    """Evaluate superficial velocity, Ergun bed pressure drop, V_max, and D_min."""
    ez_sieve, mtz_sieve = get_layered_sieves(project.sieve_id, project.mix_particle_sizes)
    n_online = max(1, int(project.online_beds))
    l_bed = max(1e-6, sizing.total_bed_height_m)
    if project.mix_particle_sizes:
        f_ez = sizing.layer_1_8_height_m / l_bed
        f_mtz = sizing.layer_1_16_height_m / l_bed
    else:
        f_ez = sizing.ez_height_m / l_bed
        f_mtz = sizing.mtz_height_m / l_bed
    ergun_b = f_ez * float(ez_sieve["ergun_b"]) + f_mtz * float(mtz_sieve["ergun_b"])
    ergun_c = f_ez * float(ez_sieve["ergun_c"]) + f_mtz * float(mtz_sieve["ergun_c"])

    # Superficial velocity
    v_s_m_min = thermo.actual_flow_m3_h / (60.0 * n_online * sizing.bed_area_m2)
    v_s_ft_min = v_s_m_min * M_TO_FT

    rho_lb_ft3 = thermo.density_kg_m3 * KG_M3_TO_LB_FT3
    mu_cp = thermo.viscosity_cp

    # Specific pressure drop dP/L
    dp_per_ft_psi = modified_ergun_dp_psi_per_ft(
        v_ft_min=v_s_ft_min,
        mu_cp=mu_cp,
        rho_lb_ft3=rho_lb_ft3,
        ergun_b=ergun_b,
        ergun_c=ergun_c,
    )
    dp_per_m_kpa = dp_per_ft_psi * PSI_PER_FT_TO_KPA_PER_M
    max_dp_per_m_kpa = MAX_DP_PSI_PER_FT * PSI_PER_FT_TO_KPA_PER_M

    # Total bed pressure drop across L_bed
    l_bed_ft = sizing.total_bed_height_m * M_TO_FT
    total_bed_dp_psi = dp_per_ft_psi * l_bed_ft
    total_bed_dp_bar = total_bed_dp_psi / BAR_TO_PSI
    fouled_bed_dp_bar = total_bed_dp_bar * 1.40

    # Maximum allowable superficial velocity & Minimum Recommended Vessel Diameter D_min
    v_max_ft_min = solve_max_velocity_ft_min(
        mu_cp=mu_cp,
        rho_lb_ft3=rho_lb_ft3,
        ergun_b=ergun_b,
        ergun_c=ergun_c,
        max_dp_psi_ft=MAX_DP_PSI_PER_FT,
    )
    v_max_m_min = v_max_ft_min / M_TO_FT
    velocity_utilization_pct = (v_s_m_min / max(1e-6, v_max_m_min)) * 100.0

    # Required area per bed at v_max
    a_min_m2 = thermo.actual_flow_m3_h / (60.0 * n_online * v_max_m_min)
    d_min_m = math.sqrt((4.0 * a_min_m2) / math.pi)
    min_vessel_id_mm = d_min_m * 1000.0
    min_vessel_id_ft = d_min_m * M_TO_FT

    v_s_m_s = v_s_m_min / 60.0
    momentum_rho_v2_pa = thermo.density_kg_m3 * (v_s_m_s ** 2)

    return HydraulicsResult(
        superficial_velocity_m_min=v_s_m_min,
        superficial_velocity_ft_min=v_s_ft_min,
        max_velocity_m_min=v_max_m_min,
        max_velocity_ft_min=v_max_ft_min,
        velocity_utilization_pct=velocity_utilization_pct,
        dp_per_m_kpa=dp_per_m_kpa,
        dp_per_ft_psi=dp_per_ft_psi,
        max_dp_per_m_kpa=max_dp_per_m_kpa,
        total_bed_dp_bar=total_bed_dp_bar,
        total_bed_dp_psi=total_bed_dp_psi,
        fouled_bed_dp_bar=fouled_bed_dp_bar,
        min_vessel_id_mm=min_vessel_id_mm,
        min_vessel_id_ft=min_vessel_id_ft,
        momentum_rho_v2_pa=momentum_rho_v2_pa,
    )
