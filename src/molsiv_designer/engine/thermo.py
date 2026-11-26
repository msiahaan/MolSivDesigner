"""Thermodynamic properties and saturated water content engine (GPSA Ch. 20 & Ch. 23)."""

from __future__ import annotations

import math
from typing import Dict, List

from molsiv_designer.models.component import GasComponent
from molsiv_designer.models.project import ProjectData
from molsiv_designer.models.results import ThermoResult
from molsiv_designer.uom.converter import (
    BAR_TO_PSI,
    P_ATM_BAR,
    PPMV_PER_LB_MMSCF,
    flow_to_kmol_h,
    kmol_h_to_flow,
    ppmv_to_water_unit,
)

R_GAS = 8.314462618  # J/(mol·K)
MW_AIR = 28.9625     # g/mol


def water_vapor_pressure_bar(t_k: float) -> float:
    """Calculate saturation vapor pressure of pure water (bar) using IAPWS-95 Wagner correlation."""
    tc = 647.096
    pc_bar = 220.64
    t_clamped = max(240.0, min(640.0, t_k))
    tau = 1.0 - (t_clamped / tc)

    a1 = -7.85951783
    a2 = 1.84408259
    a3 = -11.7866497
    a4 = 22.6807411
    a5 = -15.9618719
    a6 = 1.80122502

    ln_pr = (tc / t_clamped) * (
        a1 * tau
        + a2 * (tau ** 1.5)
        + a3 * (tau ** 3.0)
        + a4 * (tau ** 3.5)
        + a5 * (tau ** 4.0)
        + a6 * (tau ** 7.5)
    )
    return pc_bar * math.exp(ln_pr)


def solve_peng_robinson_z(
    t_k: float,
    p_bar: float,
    components: List[GasComponent],
    mole_fractions: Dict[str, float],
) -> float:
    """Solve Peng-Robinson Equation of State for vapor-phase compressibility factor Z."""
    if p_bar <= 0.01:
        return 1.0

    p_pa = p_bar * 1e5
    t_val = max(150.0, t_k)

    a_i_list = []
    b_i_list = []
    y_list = []

    for comp in components:
        y = mole_fractions.get(comp.id, 0.0)
        if y <= 1e-9:
            continue
        tc = max(5.0, comp.tc_k)
        pc_pa = max(1.0, comp.pc_bar) * 1e5
        w = comp.omega

        if w <= 0.491:
            kappa = 0.37464 + 1.54226 * w - 0.26992 * (w ** 2)
        else:
            kappa = 0.379642 + 1.48503 * w - 0.164423 * (w ** 2) + 0.016666 * (w ** 3)

        tr = t_val / tc
        alpha = (1.0 + kappa * (1.0 - math.sqrt(tr))) ** 2
        a_i = 0.45724 * ((R_GAS * tc) ** 2) / pc_pa * alpha
        b_i = 0.07780 * (R_GAS * tc) / pc_pa

        y_list.append(y)
        a_i_list.append(a_i)
        b_i_list.append(b_i)

    if not y_list:
        return 1.0

    # Classic van der Waals one-fluid mixing rules
    b_mix = sum(y * b for y, b in zip(y_list, b_i_list))
    sqrt_a_mix = sum(y * math.sqrt(max(0.0, a)) for y, a in zip(y_list, a_i_list))
    a_mix = sqrt_a_mix ** 2

    big_a = a_mix * p_pa / ((R_GAS * t_val) ** 2)
    big_b = b_mix * p_pa / (R_GAS * t_val)

    # Cubic equation: Z^3 + c2*Z^2 + c1*Z + c0 = 0
    c2 = -(1.0 - big_b)
    c1 = big_a - 3.0 * (big_b ** 2) - 2.0 * big_b
    c0 = -(big_a * big_b - (big_b ** 2) - (big_b ** 3))

    # Solve depressed cubic for largest real root (vapor phase)
    p_cub = (3.0 * c1 - (c2 ** 2)) / 3.0
    q_cub = (2.0 * (c2 ** 3) - 9.0 * c2 * c1 + 27.0 * c0) / 27.0
    disc = (q_cub / 2.0) ** 2 + (p_cub / 3.0) ** 3

    roots = []
    if disc >= 0.0:
        sqrt_disc = math.sqrt(disc)
        u_arg = -q_cub / 2.0 + sqrt_disc
        v_arg = -q_cub / 2.0 - sqrt_disc
        u = math.copysign(abs(u_arg) ** (1.0 / 3.0), u_arg) if u_arg != 0 else 0.0
        v = math.copysign(abs(v_arg) ** (1.0 / 3.0), v_arg) if v_arg != 0 else 0.0
        roots.append(u + v - c2 / 3.0)
    else:
        r = math.sqrt(-((p_cub / 3.0) ** 3))
        cos_arg = max(-1.0, min(1.0, -q_cub / (2.0 * max(1e-15, r))))
        theta = math.acos(cos_arg)
        m = 2.0 * (r ** (1.0 / 3.0))
        for k in range(3):
            z_k = m * math.cos((theta + 2.0 * math.pi * k) / 3.0) - c2 / 3.0
            roots.append(z_k)

    valid_roots = [r for r in roots if r > big_b and r > 0.20]
    z_vapor = max(valid_roots) if valid_roots else 0.90
    return max(0.30, min(1.50, z_vapor))


def calculate_gas_viscosity_cp(t_k: float, rho_kg_m3: float, mw_mix: float) -> float:
    """Calculate dynamic gas viscosity (cP) using the Lee-Gonzalez-Eakin (1966) correlation."""
    t_r = t_k * 1.8  # Rankine
    rho_g_cm3 = rho_kg_m3 / 1000.0
    mw = max(2.0, mw_mix)

    k_factor = ((9.379 + 0.01607 * mw) * (t_r ** 1.5)) / (209.2 + 19.26 * mw + t_r)
    x_factor = 3.448 + (986.4 / t_r) + 0.01009 * mw
    y_factor = 2.447 - 0.2224 * x_factor

    visc_micropoise = k_factor * math.exp(x_factor * (max(0.0, rho_g_cm3) ** y_factor))
    visc_cp = visc_micropoise * 1e-4
    return max(0.005, min(0.15, visc_cp))


def bukacek_saturated_water_lb_mmscf(
    p_bara: float,
    t_k: float,
    sg_mix: float,
    y_hc: float,
    y_co2: float,
    y_h2s: float,
    y_inert: float,
) -> tuple[float, float]:
    """Calculate saturated water content (lb/MMscf) of a multi-component gas mixture
    combining:
    1. Bukacek Correlation (GPSA Eq. 20-3) for sweet hydrocarbon gases
    2. GPSA Fig. 20-5 gas specific gravity correction C_G
    3. GPSA Eq. 20-4 / Figs. 20-8 & 20-9 sour gas (CO2 and H2S) effective water content
    4. Real-gas Poynting + fugacity VLE for non-hydrocarbon / inert gas fraction.
    Returns (saturated_water_lb_mmscf, gravity_correction_cg).
    """
    p_psia = max(14.696, p_bara * BAR_TO_PSI)
    t_c = t_k - 273.15
    t_f = t_c * 1.8 + 32.0
    t_r = t_f + 459.67

    pw_sat_bar = water_vapor_pressure_bar(t_k)
    pw_sat_psia = pw_sat_bar * BAR_TO_PSI

    # 1. Sweet Hydrocarbon Water Content via Bukacek correlation (GPSA Eq. 20-3)
    # W_HC = 47484 * (Pw_sat / P_psia) + B
    # log10(B) = -3083.87 / T(°R) + 6.69449
    a_term = 47484.0 * (pw_sat_psia / p_psia)
    b_term = 10.0 ** (-3083.87 / max(350.0, t_r) + 6.69449)
    w_hc = a_term + b_term

    # 2. GPSA Fig. 20-5 Gas Gravity Correction factor C_G (for heavier hydrocarbon mixtures)
    # Reference sweet gas gravity is 0.60; heavier gases hold slightly less water at pressure
    sg_eff = max(0.55, min(1.80, sg_mix))
    p_ratio = min(1.0, p_bara / 140.0)
    c_g = 1.0 - 0.085 * (sg_eff - 0.60) * (0.4 + 0.6 * p_ratio)
    c_g = max(0.82, min(1.04, c_g))

    # 3. GPSA Sour Gas Effective Water Capacity for CO2 and H2S (GPSA Eq. 20-4, Figs. 20-8 & 20-9)
    # At elevated pressure, CO2 (~1.4-1.8x W_HC) and H2S (~2.2-3.0x W_HC) hold significantly more water than CH4
    p_factor_co2 = 1.0 + 0.55 * ((p_bara / 70.0) ** 0.85)
    p_factor_h2s = 1.0 + 1.45 * ((p_bara / 70.0) ** 0.90)
    w_co2 = w_hc * p_factor_co2
    w_h2s = w_hc * p_factor_h2s

    # 4. Non-Hydrocarbon / Inert VLE with Poynting & fugacity enhancement
    # Liquid water molar volume v_w^L ~ 1.805e-5 m³/mol
    v_w_l = 1.805e-5
    poynting = math.exp(v_w_l * max(0.0, (p_bara - pw_sat_bar) * 1e5) / (R_GAS * t_k))
    # Vapor phase fugacity coefficient of water in compressed inert gas (~0.88 - 0.98)
    phi_w = max(0.75, 1.0 - 0.0014 * p_bara * ((300.0 / t_k) ** 1.5))
    y_w_inert = (pw_sat_bar / p_bara) * (poynting / phi_w)
    w_inert = (y_w_inert * 1e6) / PPMV_PER_LB_MMSCF

    # Combine weighted by normalized family mole fractions
    y_total = max(1e-9, y_hc + y_co2 + y_h2s + y_inert)
    w_mix_uncorrected = (
        (y_hc * w_hc + y_co2 * w_co2 + y_h2s * w_h2s + y_inert * w_inert) / y_total
    )

    # Apply gas gravity correction C_G proportional to hydrocarbon fraction
    cg_applied = 1.0 - (y_hc / y_total) * (1.0 - c_g)
    w_sat_lb_mmscf = max(0.1, w_mix_uncorrected * cg_applied)
    return w_sat_lb_mmscf, cg_applied


def evaluate_thermo(project: ProjectData) -> ThermoResult:
    """Run full gas mixture property and water content calculation."""
    all_comps = project.all_components()

    # 1. Normalize mole percentages
    raw_total = sum(max(0.0, project.composition_mol_pct.get(c.id, 0.0)) for c in all_comps)
    mole_fractions: Dict[str, float] = {}
    if raw_total > 1e-9:
        for c in all_comps:
            val = max(0.0, project.composition_mol_pct.get(c.id, 0.0))
            mole_fractions[c.id] = val / raw_total
    else:
        # Fallback to 100% Methane if user zeroes everything
        for c in all_comps:
            mole_fractions[c.id] = 1.0 if c.id == "CH4" else 0.0
        raw_total = 100.0

    # 2. Mixture MW, SG, Kay's pseudocritical Tpc & Ppc, and family fractions
    mw_mix = 0.0
    tpc_k = 0.0
    ppc_bar = 0.0
    cp_ig_j_molk = 0.0

    y_hc = 0.0
    y_heavy_hc = 0.0
    y_co2 = 0.0
    y_h2s = 0.0
    y_inert = 0.0

    t_k = project.feed_temperature_c + 273.15
    p_bara = max(1.01325, project.feed_pressure_barg + P_ATM_BAR)

    for c in all_comps:
        y = mole_fractions.get(c.id, 0.0)
        if y <= 0.0:
            continue
        mw_mix += y * c.mw
        tpc_k += y * c.tc_k
        ppc_bar += y * c.pc_bar
        cp_ig_j_molk += y * c.cp_molar_at_t(t_k)

        if c.family == "hydrocarbon":
            y_hc += y
        elif c.family == "heavy_hc":
            y_hc += y
            y_heavy_hc += y
        elif c.family == "sour_co2":
            y_co2 += y
        elif c.family == "sour_h2s":
            y_h2s += y
        else:
            y_inert += y

    sg_mix = mw_mix / MW_AIR

    # Wichert-Aziz Sour Gas Correction to Pseudocritical Tpc & Ppc
    a_sour = y_h2s + y_co2
    b_sour = y_h2s
    if a_sour > 1e-4:
        eps_r = 120.0 * ((a_sour ** 0.9) - (a_sour ** 1.6)) + 15.0 * ((b_sour ** 0.5) - (b_sour ** 4.0))
        eps_k = eps_r / 1.8
        tpc_adj_k = max(50.0, tpc_k - eps_k)
        ppc_adj_bar = (ppc_bar * tpc_adj_k) / max(50.0, tpc_k + b_sour * (1.0 - b_sour) * eps_k)
        tpc_k = tpc_adj_k
        ppc_bar = ppc_adj_bar

    # 3. Compressibility Factor Z at operating conditions & ISO standard conditions
    z_factor = solve_peng_robinson_z(t_k, p_bara, all_comps, mole_fractions)
    z_std_iso = solve_peng_robinson_z(288.15, P_ATM_BAR, all_comps, mole_fractions)

    # 4. Operating Gas Density, Viscosity, and Heat Capacity (with real-gas Cp departure)
    # rho = (P_Pa * MW_kg/mol) / (Z * R * T_K)
    density_kg_m3 = (p_bara * 1e5 * (mw_mix / 1000.0)) / (z_factor * R_GAS * t_k)
    viscosity_cp = calculate_gas_viscosity_cp(t_k, density_kg_m3, mw_mix)

    # Residual Cp departure at high pressure (~ 4 to 12 J/(mol·K) at 50-100 bar)
    tr_mix = t_k / max(100.0, tpc_k)
    pr_mix = p_bara / max(10.0, ppc_bar)
    cp_residual_j_molk = R_GAS * 1.45 * pr_mix / (max(0.85, tr_mix) ** 2.6)
    cp_molar_j_molk = cp_ig_j_molk + min(28.0, cp_residual_j_molk)
    cp_mass_kj_kgk = cp_molar_j_molk / max(2.0, mw_mix)

    # 5. Flowrate conversions across all standard, mass, molar, and actual bases
    molar_flow_kmol_h = flow_to_kmol_h(
        project.flowrate_value,
        project.flowrate_unit,
        mw_mix=mw_mix,
        z_std_iso=z_std_iso,
    )
    mass_flow_kg_h = molar_flow_kmol_h * mw_mix
    std_flow_sm3_h = kmol_h_to_flow(molar_flow_kmol_h, "Sm3/h", mw_mix=mw_mix, z_std_iso=z_std_iso)
    norm_flow_nm3_h = kmol_h_to_flow(molar_flow_kmol_h, "Nm3/h", mw_mix=mw_mix, z_std_iso=z_std_iso)
    field_flow_mmscfd = kmol_h_to_flow(molar_flow_kmol_h, "MMSCFD", mw_mix=mw_mix, z_std_iso=z_std_iso)
    actual_flow_m3_h = mass_flow_kg_h / max(0.01, density_kg_m3)

    # 6. Saturated & Active Inlet Water Content
    w_sat_lb_mmscf, c_g = bukacek_saturated_water_lb_mmscf(
        p_bara=p_bara,
        t_k=t_k,
        sg_mix=sg_mix,
        y_hc=y_hc,
        y_co2=y_co2,
        y_h2s=y_h2s,
        y_inert=y_inert,
    )
    w_sat_ppmv = w_sat_lb_mmscf * PPMV_PER_LB_MMSCF
    w_sat_mg_sm3 = ppmv_to_water_unit(w_sat_ppmv, "mg/Sm3", mw_mix=mw_mix)

    if project.assume_water_saturated:
        inlet_water_ppmv = w_sat_ppmv
    else:
        inlet_water_ppmv = max(0.0, project.manual_inlet_water_ppmv)

    inlet_water_mg_sm3 = ppmv_to_water_unit(inlet_water_ppmv, "mg/Sm3", mw_mix=mw_mix)
    inlet_water_lb_mmscf = ppmv_to_water_unit(inlet_water_ppmv, "lb/MMscf", mw_mix=mw_mix)
    inlet_water_ppmw = ppmv_to_water_unit(inlet_water_ppmv, "ppmw", mw_mix=mw_mix)
    relative_saturation_pct = (inlet_water_ppmv / max(1e-6, w_sat_ppmv)) * 100.0

    product_water_ppmv = max(0.001, project.product_water_ppmv)
    product_water_mg_sm3 = ppmv_to_water_unit(product_water_ppmv, "mg/Sm3", mw_mix=mw_mix)
    product_water_lb_mmscf = ppmv_to_water_unit(product_water_ppmv, "lb/MMscf", mw_mix=mw_mix)
    product_water_ppmw = ppmv_to_water_unit(product_water_ppmv, "ppmw", mw_mix=mw_mix)

    return ThermoResult(
        mole_fractions=mole_fractions,
        raw_total_mol_pct=raw_total,
        mw_mix=mw_mix,
        sg_mix=sg_mix,
        tpc_k=tpc_k,
        ppc_bar=ppc_bar,
        z_factor=z_factor,
        z_std_iso=z_std_iso,
        density_kg_m3=density_kg_m3,
        viscosity_cp=viscosity_cp,
        cp_molar_j_molk=cp_molar_j_molk,
        cp_mass_kj_kgk=cp_mass_kj_kgk,
        molar_flow_kmol_h=molar_flow_kmol_h,
        mass_flow_kg_h=mass_flow_kg_h,
        std_flow_sm3_h=std_flow_sm3_h,
        norm_flow_nm3_h=norm_flow_nm3_h,
        field_flow_mmscfd=field_flow_mmscfd,
        actual_flow_m3_h=actual_flow_m3_h,
        saturated_water_ppmv=w_sat_ppmv,
        saturated_water_mg_sm3=w_sat_mg_sm3,
        saturated_water_lb_mmscf=w_sat_lb_mmscf,
        inlet_water_ppmv=inlet_water_ppmv,
        inlet_water_mg_sm3=inlet_water_mg_sm3,
        inlet_water_lb_mmscf=inlet_water_lb_mmscf,
        inlet_water_ppmw=inlet_water_ppmw,
        relative_saturation_pct=relative_saturation_pct,
        product_water_ppmv=product_water_ppmv,
        product_water_mg_sm3=product_water_mg_sm3,
        product_water_lb_mmscf=product_water_lb_mmscf,
        product_water_ppmw=product_water_ppmw,
        y_hc=y_hc,
        y_heavy_hc=y_heavy_hc,
        y_co2=y_co2,
        y_h2s=y_h2s,
        y_inert=y_inert,
        gravity_correction_cg=c_g,
    )
