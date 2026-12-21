"""Project input data models and .msiv JSON serialization."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List

from molsiv_designer.data.custom_components import load_default_components
from molsiv_designer.models.component import GasComponent


@dataclass
class ProjectData:
    """Complete user input state for a molecular sieve dehydration sizing project.

    Internal canonical storage uses Metric Engineering base units:
    - Pressure: bar(g) (with atmospheric pressure = 1.01325 bar)
    - Temperature: °C
    - Standard Volumetric Flowrate: stored as (flowrate_value, flowrate_unit) where
      flowrate_unit is one of: 'Sm3/h', 'Nm3/h', 'MMSCFD', 'kg/h', 'lb/hr'
    - Internal Vessel Diameter: mm
    - Water Content: stored canonically in ppmv (molar/volume ppm), with UI conversion
      to/from mg/Sm3, lb/MMscf, ppmv, ppmw.
    """

    project_name: str = "Natural Gas Dehydration Unit - Case 1"
    engineer_name: str = "Process Engineer"
    unit_system: str = "METRIC"  # "METRIC" (Metric Engineering) or "US_FIELD"

    # 1. Feed Gas & Product Spec
    feed_pressure_barg: float = 65.0          # bar(g) (~942.7 psig)
    feed_temperature_c: float = 35.0          # °C (95 °F)
    flowrate_value: float = 110000.0          # Default 110,000 Sm3/h (~93.4 MMSCFD)
    flowrate_unit: str = "Sm3/h"              # 'Sm3/h' | 'Nm3/h' | 'MMSCFD' | 'kg/h' | 'lb/hr'

    assume_water_saturated: bool = True
    manual_inlet_water_ppmv: float = 850.0    # Used only when assume_water_saturated is False
    inlet_water_unit: str = "mg/Sm3"          # 'mg/Sm3' | 'ppmv' | 'lb/MMscf' | 'ppmw'

    product_water_ppmv: float = 0.10          # Downstream water spec in ppmv (0.1 ppmv cryogenic)
    product_water_unit: str = "ppmv"          # 'ppmv' | 'mg/Sm3' | 'lb/MMscf' | 'ppmw'

    # 2. Feed Gas Composition (Component ID -> Mole %)
    composition_mol_pct: Dict[str, float] = field(
        default_factory=lambda: {
            "CH4": 89.50,
            "C2H6": 5.20,
            "C3H8": 2.10,
            "iC4H10": 0.40,
            "nC4H10": 0.50,
            "iC5H12": 0.15,
            "nC5H12": 0.15,
            "C6_plus": 0.10,
            "N2": 1.10,
            "CO2": 0.80,
            "H2S": 0.00,
            "H2": 0.00,
            "O2": 0.00,
            "Ar": 0.00,
            "CO": 0.00,
            "He": 0.00,
        }
    )
    custom_components: List[GasComponent] = field(default_factory=list)

    # 3. Vessel, Adsorbent & Cycle Configuration
    vessel_id_mm: float = 2100.0              # Internal vessel diameter D_i in mm (~6.89 ft)
    sieve_id: str = "4A_1_8_bead"             # Selected sieve from sieves.json
    mix_particle_sizes: bool = False          # Layered bed: 1/8" in EZ + 1/16" in MTZ
    aging_factor: float = 0.65                # Default 0.65 (3-5 yr end-of-life capacity factor)

    total_beds: int = 2                       # Total number of adsorber vessels (e.g., 2 or 3)
    online_beds: int = 1                      # Number of beds in parallel adsorption (N_online)
    adsorption_time_hr: float = 16.0          # Adsorption duration per bed (hours)

    # Vessel Wall Thickness (for steel regeneration sensible heat Q_st)
    auto_wall_thickness: bool = True
    manual_wall_thickness_mm: float = 38.0

    # 4. Thermal Regeneration & Sub-Cycle Configuration
    regen_temperature_c: float = 290.0        # Hot regeneration gas inlet temperature (°C, ~554 °F)
    auto_regen_pressure: bool = True          # Defaults to Feed Pressure - 1.0 bar
    regen_pressure_barg: float = 64.0         # Regeneration operating pressure (bar(g))

    auto_subcycle_times: bool = True
    depress_time_hr: float = 0.25
    heating_time_hr: float = 6.90
    cooling_time_hr: float = 4.60
    repress_time_hr: float = 0.25

    def all_components(self) -> List[GasComponent]:
        """Return the 16 default components plus any user-added custom components."""
        defaults = load_default_components()
        existing_ids = {c.id for c in defaults}
        extras = [c for c in self.custom_components if c.id not in existing_ids]
        return defaults + extras

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["custom_components"] = [c.to_dict() for c in self.custom_components]
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ProjectData":
        custom_raw = data.get("custom_components", [])
        custom_objs = [GasComponent.from_dict(c) for c in custom_raw]
        filtered = {
            k: v
            for k, v in data.items()
            if k in cls.__dataclass_fields__ and k != "custom_components"
        }
        return cls(**filtered, custom_components=custom_objs)

    def save_to_file(self, path: str | Path) -> None:
        p = Path(path)
        with p.open("w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2)

    @classmethod
    def load_from_file(cls, path: str | Path) -> "ProjectData":
        p = Path(path)
        with p.open("r", encoding="utf-8") as f:
            raw = json.load(f)
        return cls.from_dict(raw)
