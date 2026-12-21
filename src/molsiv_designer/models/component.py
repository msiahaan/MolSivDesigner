"""Gas component model and Kesler-Lee pseudo-component property estimator."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any, Dict


@dataclass
class GasComponent:
    """Thermodynamic and chemical properties of a gas component."""

    id: str
    name: str
    formula: str
    mw: float                 # g/mol (kg/kmol)
    tc_k: float               # Critical temperature (K)
    pc_bar: float             # Critical pressure (bar abs)
    omega: float              # Pitzer acentric factor (-)
    cp_a_j_molk: float        # Ideal gas Cp at 298.15 K (J/(mol·K))
    cp_b_j_molk2: float       # Linear Cp temperature slope dCp/dT (J/(mol·K²))
    family: str = "hydrocarbon"  # hydrocarbon | heavy_hc | sour_co2 | sour_h2s | inert
    is_default: bool = False
    is_custom: bool = False
    source: str = "manual"       # default | coolprop | catalog | kesler_lee | manual
    coolprop_name: str = ""      # Original CoolProp fluid identifier when sourced from CoolProp

    def cp_molar_at_t(self, t_k: float) -> float:
        """Return ideal gas molar heat capacity Cp (J/(mol·K)) at temperature t_k."""
        dt = max(-150.0, min(600.0, t_k - 298.15))
        return max(20.0, self.cp_a_j_molk + self.cp_b_j_molk2 * dt)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GasComponent":
        is_default = bool(data.get("is_default", False))
        default_source = "default" if is_default else "manual"
        return cls(
            id=str(data["id"]),
            name=str(data["name"]),
            formula=str(data.get("formula", data["id"])),
            mw=float(data["mw"]),
            tc_k=float(data["tc_k"]),
            pc_bar=float(data["pc_bar"]),
            omega=float(data.get("omega", 0.15)),
            cp_a_j_molk=float(data.get("cp_a_j_molk", 60.0)),
            cp_b_j_molk2=float(data.get("cp_b_j_molk2", 0.12)),
            family=str(data.get("family", "hydrocarbon")),
            is_default=is_default,
            is_custom=bool(data.get("is_custom", False)),
            source=str(data.get("source", default_source)),
            coolprop_name=str(data.get("coolprop_name", "")),
        )


def estimate_kesler_lee_properties(
    mw: float,
    liquid_sg: float | None = None,
    tb_k: float | None = None,
) -> Dict[str, float]:
    """Estimate critical properties (Tc, Pc, omega, Cp) of a hydrocarbon or pseudo-component
    using Kesler-Lee (1976) and Whitson correlations from Molecular Weight (MW) and
    liquid Specific Gravity (SG) or Normal Boiling Point (Tb in K).
    """
    mw_clamped = max(16.0, min(500.0, float(mw)))

    # Estimate liquid SG (60°F/60°F) if not provided, using Whitson paraffin/naphthene correlation
    if liquid_sg is None or liquid_sg <= 0:
        sg = 0.2855 + 0.095 * math.log(mw_clamped)
        sg = max(0.50, min(1.10, sg))
    else:
        sg = max(0.45, min(1.25, float(liquid_sg)))

    # Estimate normal boiling point Tb (Rankine) via Soreide / Whitson correlation if not provided
    if tb_k is None or tb_k <= 0:
        # Tb in Kelvin from MW and SG
        tb_r = (
            1928.3
            - 1.695e5 * (mw_clamped ** -0.03522) * (sg ** 3.266)
            * math.exp(-4.922e-3 * mw_clamped - 4.7685 * sg + 3.462e-3 * mw_clamped * sg)
        )
        tb_r = max(300.0, min(1600.0, tb_r))
        tb_k_val = tb_r / 1.8
    else:
        tb_k_val = max(100.0, min(1000.0, float(tb_k)))
        tb_r = tb_k_val * 1.8

    # Kesler-Lee (1976) Critical Temperature Tc (Rankine -> Kelvin)
    tc_r = (
        341.7
        + 811.0 * sg
        + (0.4244 + 0.1174 * sg) * tb_r
        + (0.4669 - 3.2623 * sg) * 1e5 / tb_r
    )
    tc_k = max(tb_k_val + 20.0, tc_r / 1.8)

    # Kesler-Lee (1976) Critical Pressure Pc (psia -> bar)
    ln_pc_psia = (
        8.3634
        - 0.0566 / sg
        - (0.24244 + 2.2898 / sg + 0.11857 / (sg ** 2)) * 1e-3 * tb_r
        + (1.4685 + 3.648 / sg + 0.47227 / (sg ** 2)) * 1e-7 * (tb_r ** 2)
        - (0.42019 + 1.6977 / (sg ** 2)) * 1e-10 * (tb_r ** 3)
    )
    pc_psia = math.exp(max(4.0, min(7.5, ln_pc_psia)))
    pc_bar = pc_psia * 0.06894757

    # Edmister / Kesler-Lee Acentric Factor (omega)
    tbr = tb_k_val / tc_k
    if tbr < 0.8:
        denom = 1.0 - tbr
        omega = (3.0 / 7.0) * (tbr / max(0.08, denom)) * math.log10(max(1.5, pc_bar / 1.01325)) - 1.0
    else:
        watson_k = (tb_r ** (1.0 / 3.0)) / sg
        omega = -7.904 + 0.1352 * watson_k - 0.007465 * (watson_k ** 2) + 8.359 * tbr + (1.408 - 0.01063 * watson_k) / tbr
    omega = max(0.01, min(1.20, omega))

    # Ideal gas heat capacity at 298.15 K (J/(mol·K)) and slope
    # Specific heat of hydrocarbon vapor at 25°C is ~ 1.65 kJ/(kg·K)
    cp_a_j_molk = max(35.0, 1.65 * mw_clamped)
    cp_b_j_molk2 = max(0.05, 0.0038 * mw_clamped)

    return {
        "tc_k": round(tc_k, 2),
        "pc_bar": round(pc_bar, 2),
        "omega": round(omega, 4),
        "cp_a_j_molk": round(cp_a_j_molk, 2),
        "cp_b_j_molk2": round(cp_b_j_molk2, 4),
        "tb_k": round(tb_k_val, 2),
        "sg": round(sg, 4),
    }
