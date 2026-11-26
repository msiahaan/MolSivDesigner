"""Bi-directional Unit of Measure (UOM) conversion module.

Supports seamless switching between Metric Engineering ("METRIC") and US Field ("US_FIELD")
units as well as explicit per-property unit conversions.
"""

from __future__ import annotations

MW_WATER = 18.01528        # kg/kmol
P_ATM_BAR = 1.01325        # Standard atmospheric pressure (bar)
P_ATM_PSI = 14.6959488     # Standard atmospheric pressure (psi)
BAR_TO_PSI = 14.5037738    # psi per bar
M_TO_FT = 3.280839895      # ft per m
MM_TO_IN = 1.0 / 25.4      # in per mm
MM_TO_FT = 1.0 / 304.8     # ft per mm
KG_TO_LB = 2.20462262185   # lb per kg
KW_TO_MMBTU_HR = 0.00341214163  # MMBtu/hr per kW

# Ideal gas molar volumes at standard reference conditions
# ISO Standard: 15°C (288.15 K), 1.01325 bara -> 23.6445 Sm³/kmol
VM_ISO_SM3_PER_KMOL = 23.64449
# Normal Standard: 0°C (273.15 K), 1.01325 bara -> 22.41397 Nm³/kmol
VM_NORM_NM3_PER_KMOL = 22.41397
# US Field Standard: 60°F (288.7056 K), 14.696 psia -> 23.6901 std m³/kmol (379.48 scf/lbmol)
# 1 MMSCFD = 1e6 scf/day / (24 hr/day * 379.4835 scf/lbmol * 2.2046226 lbmol/kmol) = 49.7976 kmol/h
KMOL_H_PER_MMSCFD = 49.79761

# Water Content conversions relative to ppmv (1e-6 mol H2O / mol gas)
# 1 ppmv = 18.01528 / 23.64449 = 0.761923 mg/Sm³ (at 15°C, 1.01325 bara)
MG_SM3_PER_PPMV = MW_WATER / VM_ISO_SM3_PER_KMOL  # 0.761923
# 1 lb/MMscf = (1e6 / 379.4835 lbmol gas) -> 1 / (18.01528 * 2635.16) = 21.0652 ppmv
PPMV_PER_LB_MMSCF = 21.06524
LB_MMSCF_PER_PPMV = 1.0 / PPMV_PER_LB_MMSCF       # 0.0474716


# --- Pressure Conversions (Base: bar(g)) ---
def barg_to_unit(p_barg: float, unit: str) -> float:
    if unit == "bar(g)":
        return p_barg
    if unit == "psig":
        return p_barg * BAR_TO_PSI
    if unit == "MPa(g)":
        return p_barg * 0.1
    if unit == "bar(a)":
        return p_barg + P_ATM_BAR
    if unit == "psia":
        return (p_barg + P_ATM_BAR) * BAR_TO_PSI
    return p_barg


def unit_to_barg(val: float, unit: str) -> float:
    if unit == "bar(g)":
        return val
    if unit == "psig":
        return val / BAR_TO_PSI
    if unit == "MPa(g)":
        return val * 10.0
    if unit == "bar(a)":
        return val - P_ATM_BAR
    if unit == "psia":
        return (val / BAR_TO_PSI) - P_ATM_BAR
    return val


# --- Temperature Conversions (Base: °C) ---
def c_to_unit(t_c: float, unit: str) -> float:
    if unit == "°C":
        return t_c
    if unit == "°F":
        return t_c * 1.8 + 32.0
    if unit == "K":
        return t_c + 273.15
    return t_c


def unit_to_c(val: float, unit: str) -> float:
    if unit == "°C":
        return val
    if unit == "°F":
        return (val - 32.0) / 1.8
    if unit == "K":
        return val - 273.15
    return val


# --- Length / Diameter Conversions (Base: mm) ---
def mm_to_unit(length_mm: float, unit: str) -> float:
    if unit == "mm":
        return length_mm
    if unit == "m":
        return length_mm / 1000.0
    if unit == "in":
        return length_mm * MM_TO_IN
    if unit == "ft":
        return length_mm * MM_TO_FT
    return length_mm


def unit_to_mm(val: float, unit: str) -> float:
    if unit == "mm":
        return val
    if unit == "m":
        return val * 1000.0
    if unit == "in":
        return val / MM_TO_IN
    if unit == "ft":
        return val / MM_TO_FT
    return val


# --- Water Content Conversions (Base: ppmv) ---
def ppmv_to_water_unit(ppmv: float, unit: str, mw_mix: float = 18.0) -> float:
    if unit == "ppmv":
        return ppmv
    if unit == "mg/Sm3":
        return ppmv * MG_SM3_PER_PPMV
    if unit == "lb/MMscf":
        return ppmv * LB_MMSCF_PER_PPMV
    if unit == "ppmw":
        return ppmv * (MW_WATER / max(2.0, mw_mix))
    return ppmv


def water_unit_to_ppmv(val: float, unit: str, mw_mix: float = 18.0) -> float:
    if unit == "ppmv":
        return val
    if unit == "mg/Sm3":
        return val / MG_SM3_PER_PPMV
    if unit == "lb/MMscf":
        return val * PPMV_PER_LB_MMSCF
    if unit == "ppmw":
        return val * (max(2.0, mw_mix) / MW_WATER)
    return val


# --- Flowrate Conversions (via Molar Flow kmol/h) ---
def flow_to_kmol_h(
    flow_value: float,
    flow_unit: str,
    mw_mix: float = 18.0,
    z_std_iso: float = 0.998,
) -> float:
    """Convert user flowrate in explicit reference conditions to molar flowrate (kmol/h)."""
    z_ref = max(0.85, min(1.05, z_std_iso))
    if flow_unit == "Sm3/h":
        # ISO Standard: 15°C (288.15 K), 1.01325 bara
        return flow_value / (VM_ISO_SM3_PER_KMOL * z_ref)
    if flow_unit == "Nm3/h":
        # Normal Standard: 0°C (273.15 K), 1.01325 bara
        return flow_value / (VM_NORM_NM3_PER_KMOL * z_ref)
    if flow_unit == "MMSCFD":
        # US Field Standard: 60°F, 14.696 psia
        return (flow_value * KMOL_H_PER_MMSCFD) / z_ref
    if flow_unit == "kg/h":
        return flow_value / max(2.0, mw_mix)
    if flow_unit == "lb/hr":
        return (flow_value / KG_TO_LB) / max(2.0, mw_mix)
    return flow_value / (VM_ISO_SM3_PER_KMOL * z_ref)


def kmol_h_to_flow(
    kmol_h: float,
    flow_unit: str,
    mw_mix: float = 18.0,
    z_std_iso: float = 0.998,
) -> float:
    """Convert molar flowrate (kmol/h) to target flowrate unit."""
    z_ref = max(0.85, min(1.05, z_std_iso))
    if flow_unit == "Sm3/h":
        return kmol_h * (VM_ISO_SM3_PER_KMOL * z_ref)
    if flow_unit == "Nm3/h":
        return kmol_h * (VM_NORM_NM3_PER_KMOL * z_ref)
    if flow_unit == "MMSCFD":
        return (kmol_h * z_ref) / KMOL_H_PER_MMSCFD
    if flow_unit == "kg/h":
        return kmol_h * max(2.0, mw_mix)
    if flow_unit == "lb/hr":
        return kmol_h * max(2.0, mw_mix) * KG_TO_LB
    return kmol_h * (VM_ISO_SM3_PER_KMOL * z_ref)


def convert_flow_between_units(
    flow_value: float,
    from_unit: str,
    to_unit: str,
    mw_mix: float = 18.0,
    z_std_iso: float = 0.998,
) -> float:
    """Convert flowrate value directly from one flow unit to another."""
    if from_unit == to_unit:
        return flow_value
    kmol_h = flow_to_kmol_h(flow_value, from_unit, mw_mix=mw_mix, z_std_iso=z_std_iso)
    return kmol_h_to_flow(kmol_h, to_unit, mw_mix=mw_mix, z_std_iso=z_std_iso)
