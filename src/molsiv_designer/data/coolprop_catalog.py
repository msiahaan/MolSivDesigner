"""CoolProp / PyFluids pure-fluid catalog and critical property estimator."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Dict, List, Optional

from molsiv_designer.models.component import GasComponent

try:
    import CoolProp.CoolProp as _CP
    import pyfluids as _PF

    _COOLPROP_AVAILABLE = True
except Exception:  # pragma: no cover - fallback when CoolProp/pyfluids is absent
    _CP = None  # type: ignore[assignment]
    _PF = None  # type: ignore[assignment]
    _COOLPROP_AVAILABLE = False


# Mapping from CoolProp fluid key to MolSivDesigner's 16 built-in standard component IDs.
# Note: n-Hexane is intentionally NOT mapped to C6_plus (which is a Hexanes+ pseudo-cut),
# so users can add pure n-Hexane separately if needed.
DEFAULT_COOLPROP_ID_MAP: Dict[str, str] = {
    "Methane": "CH4",
    "Ethane": "C2H6",
    "n-Propane": "C3H8",
    "IsoButane": "iC4H10",
    "n-Butane": "nC4H10",
    "Isopentane": "iC5H12",
    "n-Pentane": "nC5H12",
    "Nitrogen": "N2",
    "CarbonDioxide": "CO2",
    "HydrogenSulfide": "H2S",
    "Hydrogen": "H2",
    "Oxygen": "O2",
    "Argon": "Ar",
    "CarbonMonoxide": "CO",
    "Helium": "He",
}

# Process / oil & gas / petrochemical relevant CoolProp pure fluids shown in the default filter.
_PROCESS_FLUID_KEYS: set[str] = {
    "Acetone",
    "Air",
    "Ammonia",
    "Argon",
    "Benzene",
    "1-Butene",
    "CarbonDioxide",
    "CarbonMonoxide",
    "CarbonylSulfide",
    "Chlorine",
    "cis-2-Butene",
    "CycloHexane",
    "CycloPentane",
    "CycloPropane",
    "Dichloroethane",
    "DiethylEther",
    "DimethylCarbonate",
    "DimethylEther",
    "Ethane",
    "Ethanol",
    "EthylBenzene",
    "Ethylene",
    "EthyleneOxide",
    "Fluorine",
    "Helium",
    "Hydrogen",
    "HydrogenChloride",
    "HydrogenSulfide",
    "IsoButane",
    "IsoButene",
    "Isohexane",
    "Isopentane",
    "Krypton",
    "m-Xylene",
    "Methane",
    "Methanol",
    "n-Butane",
    "n-Decane",
    "n-Dodecane",
    "n-Heptane",
    "n-Hexane",
    "n-Nonane",
    "n-Octane",
    "n-Pentane",
    "n-Propane",
    "n-Undecane",
    "Neon",
    "Neopentane",
    "Nitrogen",
    "NitrousOxide",
    "o-Xylene",
    "Oxygen",
    "p-Xylene",
    "Propylene",
    "PropyleneGlycol",
    "Propyne",
    "SulfurDioxide",
    "SulfurHexafluoride",
    "Tetrahydrofuran",
    "Toluene",
    "trans-2-Butene",
    "VinylChloride",
    "Water",
    "Xenon",
}

_HYDROCARBON_EXTRA_KEYS: set[str] = {
    "Methane",
    "Ethane",
    "Ethylene",
    "n-Propane",
    "Propylene",
    "Propyne",
    "CycloPropane",
    "n-Butane",
    "IsoButane",
    "1-Butene",
    "IsoButene",
    "cis-2-Butene",
    "trans-2-Butene",
    "n-Pentane",
    "Isopentane",
    "Neopentane",
    "CycloPentane",
    "n-Hexane",
    "Isohexane",
    "CycloHexane",
    "Benzene",
    "n-Heptane",
    "Toluene",
    "n-Octane",
    "EthylBenzene",
    "m-Xylene",
    "o-Xylene",
    "p-Xylene",
    "n-Nonane",
    "n-Decane",
    "n-Undecane",
    "n-Dodecane",
}


@dataclass(frozen=True)
class CoolPropFluidEntry:
    """Lightweight catalog metadata for a CoolProp / PyFluids pure fluid."""

    coolprop_name: str
    pyfluids_enum_name: str
    display_name: str
    formula: str
    cas: str
    category: str          # "process" | "refrigerant"
    family: str            # "hydrocarbon" | "heavy_hc" | "sour_co2" | "sour_h2s" | "inert"
    default_id_match: Optional[str] = None


@dataclass(frozen=True)
class CoolPropEstimatedProperties:
    """Critical and thermophysical properties estimated from CoolProp / PyFluids."""

    coolprop_name: str
    display_name: str
    formula: str
    cas: str
    mw: float              # g/mol
    tc_k: float            # K
    pc_bar: float          # bar abs
    omega: float           # Pitzer acentric factor (-)
    cp_a_j_molk: float     # Ideal gas Cp at 298.15 K (J/(mol·K))
    cp_b_j_molk2: float    # Linear dCp/dT slope (J/(mol·K²))
    tb_k: Optional[float]  # Normal boiling point at 101.325 kPa (K), if defined
    family: str
    default_id_match: Optional[str] = None

    def to_gas_component(
        self,
        comp_id: Optional[str] = None,
        name: Optional[str] = None,
        formula: Optional[str] = None,
        family: Optional[str] = None,
    ) -> GasComponent:
        clean_formula = formula or self.formula or self.coolprop_name
        cid = comp_id or re.sub(r"[^A-Za-z0-9_]+", "_", clean_formula).strip("_") or self.coolprop_name
        return GasComponent(
            id=cid,
            name=name or self.display_name,
            formula=clean_formula,
            mw=self.mw,
            tc_k=self.tc_k,
            pc_bar=self.pc_bar,
            omega=self.omega,
            cp_a_j_molk=self.cp_a_j_molk,
            cp_b_j_molk2=self.cp_b_j_molk2,
            family=family or self.family,
            is_default=False,
            is_custom=True,
            source="coolprop",
            coolprop_name=self.coolprop_name,
        )


def is_coolprop_available() -> bool:
    """Return True if CoolProp and pyfluids are importable."""
    return _COOLPROP_AVAILABLE


def _clean_formula(raw_formula: str, fallback: str) -> str:
    cleaned = raw_formula.replace("_{", "").replace("}", "").strip()
    return cleaned or fallback


def _pretty_fluid_name(coolprop_name: str) -> str:
    special = {
        "CycloHexane": "Cyclohexane",
        "CycloPentane": "Cyclopentane",
        "CycloPropane": "Cyclopropane",
        "IsoButane": "Isobutane",
        "IsoButene": "Isobutene",
    }
    if coolprop_name in special:
        return special[coolprop_name]
    if "-" in coolprop_name or (coolprop_name.startswith("R") and any(ch.isdigit() for ch in coolprop_name)):
        return coolprop_name
    # Split CamelCase while keeping acronyms together (e.g. CarbonylSulfide -> Carbonyl Sulfide)
    spaced = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", coolprop_name)
    spaced = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", spaced)
    return spaced.strip()


def _infer_family(coolprop_name: str, formula: str, mw: float) -> str:
    if coolprop_name in {"HydrogenSulfide", "CarbonylSulfide"}:
        return "sour_h2s"
    if coolprop_name in {"CarbonDioxide", "SulfurDioxide"}:
        return "sour_co2"
    # Check pure C-H hydrocarbons
    is_hc = coolprop_name in _HYDROCARBON_EXTRA_KEYS or bool(re.fullmatch(r"C\d*H\d+", formula))
    if is_hc:
        return "hydrocarbon" if mw < 52.0 else "heavy_hc"
    return "inert"


def _infer_category(coolprop_name: str) -> str:
    if coolprop_name in _PROCESS_FLUID_KEYS:
        return "process"
    return "refrigerant"


@lru_cache(maxsize=1)
def _enum_by_coolprop_name() -> Dict[str, Any]:
    if not _COOLPROP_AVAILABLE:
        return {}
    heos_lower = {
        name.strip().lower()
        for name in _CP.get_global_param_string("FluidsList").split(",")
        if name.strip()
    }
    mapping: Dict[str, Any] = {}
    for member in _PF.FluidsList:
        cp_name = getattr(member, "coolprop_name", "")
        if (
            getattr(member, "pure", False)
            and getattr(member, "coolprop_backend", "") == "HEOS"
            and not cp_name.endswith(".mix")
            and cp_name.lower() in heos_lower
        ):
            mapping[cp_name] = member
    return mapping


@lru_cache(maxsize=1)
def list_coolprop_fluids() -> List[CoolPropFluidEntry]:
    """Return sorted catalog entries for all pure HEOS fluids in CoolProp / PyFluids."""
    if not _COOLPROP_AVAILABLE:
        return []

    enum_map = _enum_by_coolprop_name()
    entries: List[CoolPropFluidEntry] = []

    for cp_name, member in enum_map.items():
        try:
            raw_formula = _CP.get_fluid_param_string(cp_name, "formula")
        except Exception:
            raw_formula = cp_name
        formula = _clean_formula(raw_formula, cp_name)
        try:
            cas = _CP.get_fluid_param_string(cp_name, "CAS").strip()
        except Exception:
            cas = ""
        try:
            mw_kg = float(_CP.PropsSI("molemass", cp_name))
            mw = mw_kg * 1000.0
        except Exception:
            mw = 50.0

        entries.append(
            CoolPropFluidEntry(
                coolprop_name=cp_name,
                pyfluids_enum_name=member.name,
                display_name=_pretty_fluid_name(cp_name),
                formula=formula,
                cas=cas,
                category=_infer_category(cp_name),
                family=_infer_family(cp_name, formula, mw),
                default_id_match=DEFAULT_COOLPROP_ID_MAP.get(cp_name),
            )
        )

    # Sort process fluids alphabetically first, then specialty/refrigerants
    entries.sort(key=lambda e: (0 if e.category == "process" else 1, e.display_name.lower()))
    return entries


def _safe_float(val: Any) -> Optional[float]:
    try:
        f = float(val)
        return f if math.isfinite(f) else None
    except Exception:
        return None


def _estimate_ideal_gas_cp(coolprop_name: str, mw: float, tc_k: float) -> tuple[float, float]:
    """Evaluate ideal-gas molar Cp (298.15 K) and linear slope dCp/dT via CoolProp HEOS."""
    t_triple = _safe_float(_CP.PropsSI("Ttriple", coolprop_name)) if _COOLPROP_AVAILABLE else None
    t_min_eos = _safe_float(_CP.PropsSI("Tmin", coolprop_name)) if _COOLPROP_AVAILABLE else None
    p_triple = _safe_float(_CP.PropsSI("ptriple", coolprop_name)) if _COOLPROP_AVAILABLE else None
    p_crit = _safe_float(_CP.PropsSI("Pcrit", coolprop_name)) if _COOLPROP_AVAILABLE else None

    # Pick safe baseline temperatures strictly above melting/triple/EOS-min limits
    t_floor = max(
        t_triple or 0.0,
        t_min_eos or 0.0,
        200.0,
    )
    t_ref = max(298.15, t_floor + 3.0)
    t_lo = max(248.15, t_floor + 2.0)
    if t_lo >= t_ref - 5.0:
        t_lo = t_ref
        t_hi = min(max(t_ref + 50.0, 348.15), max(450.0, tc_k * 1.6))
    else:
        t_hi = max(348.15, t_ref + 40.0)

    # Choose pressure safely above p_triple when needed to keep PropsSI flash happy
    p_eval = 101325.0
    if p_triple is not None and p_crit is not None and p_triple > p_eval and p_triple < p_crit:
        p_eval = min(p_crit * 0.85, p_triple * 1.10)

    cp_ref = None
    cp_lo = None
    cp_hi = None

    for candidate_p in (p_eval, 1000.0, 101325.0):
        try:
            cp_ref = _safe_float(_CP.PropsSI("CP0MOLAR", "T", t_ref, "P", candidate_p, coolprop_name))
            cp_lo = _safe_float(_CP.PropsSI("CP0MOLAR", "T", t_lo, "P", candidate_p, coolprop_name))
            cp_hi = _safe_float(_CP.PropsSI("CP0MOLAR", "T", t_hi, "P", candidate_p, coolprop_name))
            if cp_ref is not None and cp_hi is not None and cp_lo is not None:
                break
        except Exception:
            continue

    # Secondary fallback via AbstractState vapor saturation if PropsSI PT flash struggled
    if (cp_ref is None or cp_hi is None) and tc_k > t_ref + 15.0:
        try:
            st = _CP.AbstractState("HEOS", coolprop_name)
            st.update(_CP.QT_INPUTS, 1.0, t_ref)
            cp_ref = _safe_float(st.cpmolar())
            st.update(_CP.QT_INPUTS, 1.0, min(tc_k - 5.0, t_ref + 35.0))
            cp_hi = _safe_float(st.cpmolar())
            t_lo = t_ref
            cp_lo = cp_ref
            t_hi = min(tc_k - 5.0, t_ref + 35.0)
        except Exception:
            pass

    if cp_ref is not None and cp_ref > 10.0:
        if cp_hi is not None and cp_lo is not None and t_hi > t_lo + 1.0:
            slope = max(0.0, min(1.5, (cp_hi - cp_lo) / (t_hi - t_lo)))
        else:
            slope = max(0.0, 0.0022 * cp_ref)
        # Extrapolate back gently if t_ref was lifted above 298.15 K (e.g., heavy waxy compounds)
        cp_298 = max(20.0, cp_ref - slope * max(0.0, t_ref - 298.15))
        return round(cp_298, 2), round(slope, 4)

    # Fallback correlation if CoolProp has no ideal-gas Cp curve
    cp_fallback = max(25.0, 1.65 * mw)
    return round(cp_fallback, 2), round(max(0.002, 0.0038 * mw), 4)


@lru_cache(maxsize=256)
def estimate_properties_from_coolprop(fluid_key: str) -> CoolPropEstimatedProperties:
    """Retrieve and estimate critical & thermophysical properties using PyFluids and CoolProp."""
    if not _COOLPROP_AVAILABLE:
        raise RuntimeError("CoolProp and pyfluids are not installed in this Python environment.")

    enum_map = _enum_by_coolprop_name()
    member = enum_map.get(fluid_key)
    if member is None:
        # Also allow matching by pyfluids enum name (e.g. 'nHeptane' -> 'n-Heptane')
        for entry_name, enum_obj in enum_map.items():
            if enum_obj.name.lower() == fluid_key.lower() or entry_name.lower() == fluid_key.lower():
                member = enum_obj
                fluid_key = entry_name
                break
    if member is None:
        raise ValueError(f"Fluid '{fluid_key}' was not found in CoolProp / PyFluids pure fluids list.")

    # Use pyfluids Fluid for critical temperature (°C), critical pressure (Pa), and molar mass (kg/mol),
    # with CoolProp PropsSI fallback if any attribute is None.
    fluid = _PF.Fluid(member)
    mw_kg = fluid.molar_mass
    if mw_kg is None:
        mw_kg = _CP.PropsSI("molemass", fluid_key)
    mw = float(mw_kg) * 1000.0

    tc_c = fluid.critical_temperature
    if tc_c is None:
        tc_k = float(_CP.PropsSI("Tcrit", fluid_key))
    else:
        tc_k = float(tc_c) + 273.15

    pc_pa = fluid.critical_pressure
    if pc_pa is None:
        pc_pa = _CP.PropsSI("Pcrit", fluid_key)
    pc_bar = float(pc_pa) / 1e5

    # Normal boiling point Tb at 101.325 kPa (when defined between triple & critical pressure)
    tb_k: Optional[float] = None
    try:
        tb_val = _safe_float(_CP.PropsSI("T", "P", 101325.0, "Q", 0.0, fluid_key))
        if tb_val is not None and tb_val < tc_k:
            tb_k = round(tb_val, 2)
    except Exception:
        tb_k = None

    # Acentric factor from CoolProp (with Edmister fallback if unavailable)
    omega_val = None
    try:
        omega_val = _safe_float(_CP.PropsSI("acentric", fluid_key))
    except Exception:
        omega_val = None

    if omega_val is None:
        if tb_k is not None and tb_k < tc_k * 0.92:
            tbr = tb_k / tc_k
            omega_val = (3.0 / 7.0) * (tbr / max(0.08, 1.0 - tbr)) * math.log10(max(1.5, pc_bar / 1.01325)) - 1.0
        else:
            omega_val = 0.15
    omega_val = max(-0.45, min(1.50, omega_val))

    # Ideal-gas molar heat capacity Cp(298.15 K) and dCp/dT
    cp_a, cp_b = _estimate_ideal_gas_cp(fluid_key, mw=mw, tc_k=tc_k)

    try:
        raw_formula = _CP.get_fluid_param_string(fluid_key, "formula")
    except Exception:
        raw_formula = fluid_key
    formula = _clean_formula(raw_formula, fluid_key)

    try:
        cas = _CP.get_fluid_param_string(fluid_key, "CAS").strip()
    except Exception:
        cas = ""

    return CoolPropEstimatedProperties(
        coolprop_name=fluid_key,
        display_name=_pretty_fluid_name(fluid_key),
        formula=formula,
        cas=cas,
        mw=round(mw, 3),
        tc_k=round(tc_k, 2),
        pc_bar=round(pc_bar, 3),
        omega=round(omega_val, 4),
        cp_a_j_molk=cp_a,
        cp_b_j_molk2=cp_b,
        tb_k=tb_k,
        family=_infer_family(fluid_key, formula, mw),
        default_id_match=DEFAULT_COOLPROP_ID_MAP.get(fluid_key),
    )
