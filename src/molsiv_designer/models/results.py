"""Result dataclasses for thermodynamic, sizing, hydraulic, and regeneration calculations."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class ThermoResult:
    """Thermodynamic and water content evaluation results."""

    # Normalized composition (Component ID -> mole fraction 0..1)
    mole_fractions: Dict[str, float]
    raw_total_mol_pct: float

    # Gas Mixture Properties at Feed P & T
    mw_mix: float                  # g/mol (kg/kmol)
    sg_mix: float                  # Specific gravity vs air (MW / 28.9625)
    tpc_k: float                   # Pseudocritical temperature (K)
    ppc_bar: float                 # Pseudocritical pressure (bar abs)
    z_factor: float                # Compressibility factor Z at feed (P, T)
    z_std_iso: float               # Compressibility factor at 15°C, 1.01325 bara
    density_kg_m3: float           # Actual operating gas density (kg/m³)
    viscosity_cp: float            # Dynamic viscosity at feed (P, T) in cP (mPa·s)
    cp_molar_j_molk: float         # Mixture molar heat capacity (J/(mol·K))
    cp_mass_kj_kgk: float          # Mixture mass heat capacity (kJ/(kg·K))

    # Flowrates in all standard & actual bases
    molar_flow_kmol_h: float       # Total molar flowrate (kmol/h)
    mass_flow_kg_h: float          # Total mass flowrate (kg/h)
    std_flow_sm3_h: float          # ISO standard volumetric flow (15°C, 1.01325 bara)
    norm_flow_nm3_h: float         # Normal volumetric flow (0°C, 1.01325 bara)
    field_flow_mmscfd: float       # US Field volumetric flow (60°F, 14.696 psia)
    actual_flow_m3_h: float        # Actual volumetric flow at operating P & T (m³/h)

    # Water Content
    saturated_water_ppmv: float    # Calculated saturated water content at Feed P & T (ppmv)
    saturated_water_mg_sm3: float  # Calculated saturated water content (mg/Sm³)
    saturated_water_lb_mmscf: float# Calculated saturated water content (lb/MMscf)
    inlet_water_ppmv: float        # Active inlet water content used for sizing (ppmv)
    inlet_water_mg_sm3: float      # Active inlet water content (mg/Sm³)
    inlet_water_lb_mmscf: float    # Active inlet water content (lb/MMscf)
    inlet_water_ppmw: float        # Active inlet water content (ppm by weight)
    relative_saturation_pct: float # Inlet relative saturation RS = W_in / W_sat * 100 (%)

    product_water_ppmv: float      # Outlet water content specification (ppmv)
    product_water_mg_sm3: float    # Outlet water content (mg/Sm³)
    product_water_lb_mmscf: float  # Outlet water content (lb/MMscf)
    product_water_ppmw: float      # Outlet water content (ppmw)

    # Fraction summaries
    y_hc: float                    # Total hydrocarbon mole fraction
    y_heavy_hc: float              # Total C4+ heavy hydrocarbon mole fraction
    y_co2: float                   # CO2 mole fraction
    y_h2s: float                   # H2S + mercaptan mole fraction
    y_inert: float                 # Inert/non-HC mole fraction
    gravity_correction_cg: float   # GPSA gas gravity correction factor C_G


@dataclass
class SizingResult:
    """Adsorption bed sizing results."""

    # Water Removal Load
    water_removed_kg_h: float      # Total water removal rate across unit (kg/h)
    water_removed_lb_h: float      # Total water removal rate (lb/hr)
    water_load_per_bed_kg: float   # Water load per online bed over adsorption cycle (kg)
    water_load_per_bed_lb: float   # Water load per online bed (lb)

    # Sieve Capacity Factors
    fresh_capacity_wt_frac: float  # Base fresh equilibrium capacity (kg H2O / kg sieve)
    aging_factor: float            # User aging / fouling factor (e.g., 0.65)
    ct_temp_factor: float          # GPSA temperature correction factor C_T
    css_sat_factor: float          # GPSA relative saturation correction factor C_SS
    coadsorption_factor: float     # Sieve pore-size co-adsorption modifier f_coads
    effective_capacity_wt_frac: float  # Net design equilibrium capacity (kg H2O / kg sieve)

    # Vessel Geometry & Bed Zones (per bed)
    vessel_id_m: float             # User input internal diameter D_i (m)
    bed_area_m2: float             # Cross-sectional area per bed A_bed (m²)
    sieve_mass_ez_kg: float        # Sieve mass in Equilibrium Zone (kg)
    ez_height_m: float             # Equilibrium Zone height L_EZ (m)
    mtz_spec_factor: float         # Outlet water spec MTZ modifier f_spec
    mtz_coads_factor: float        # Co-adsorption MTZ modifier f_MTZ,coads
    mtz_height_m: float            # Mass Transfer Zone height L_MTZ (m)
    sieve_mass_mtz_kg: float       # Sieve mass in Mass Transfer Zone (kg)

    total_bed_height_m: float      # Active molecular sieve bed height L_bed = L_EZ + L_MTZ (m)
    total_sieve_per_bed_kg: float  # Total molecular sieve mass per vessel (kg)
    total_sieve_all_beds_kg: float # Total molecular sieve mass for all vessels (kg)
    bed_volume_per_bed_m3: float   # Active sieve volume per vessel (m³)

    support_balls_height_m: float  # Top + bottom inert ceramic support balls height (m)
    freeboard_height_m: float      # Inlet/outlet distributor freeboard allowance (m)
    tangent_to_tangent_m: float    # Estimated vessel tangent-to-tangent height L_T-T (m)
    ld_ratio: float                # Active bed L_bed / D_i ratio (-)
    tt_ld_ratio: float             # Vessel L_T-T / D_i ratio (-)

    # Particle-size layer split (for single-size or 1/8" + 1/16" mixed-size beds)
    layer_1_8_mass_kg: float = 0.0
    layer_1_8_height_m: float = 0.0
    layer_1_16_mass_kg: float = 0.0
    layer_1_16_height_m: float = 0.0


@dataclass
class HydraulicsResult:
    """Adsorption bed hydraulics and modified Ergun pressure drop results."""

    superficial_velocity_m_min: float    # Actual superficial velocity v_s (m/min)
    superficial_velocity_ft_min: float   # Actual superficial velocity v_s (ft/min)
    max_velocity_m_min: float            # Maximum allowable velocity at 0.333 psi/ft (m/min)
    max_velocity_ft_min: float           # Maximum allowable velocity (ft/min)
    velocity_utilization_pct: float      # v_s / v_max * 100 (%)

    dp_per_m_kpa: float                  # Specific pressure drop dP/L (kPa/m)
    dp_per_ft_psi: float                 # Specific pressure drop dP/L (psi/ft)
    max_dp_per_m_kpa: float              # GPSA limit 7.53 kPa/m (0.333 psi/ft)
    total_bed_dp_bar: float              # Clean bed pressure drop across L_bed (bar)
    total_bed_dp_psi: float              # Clean bed pressure drop across L_bed (psi)
    fouled_bed_dp_bar: float             # Estimated end-of-life fouled bed dP (1.4x clean) (bar)

    min_vessel_id_mm: float              # Minimum recommended internal diameter D_min (mm)
    min_vessel_id_ft: float              # Minimum recommended internal diameter D_min (ft)
    momentum_rho_v2_pa: float            # Gas momentum rho * v_s^2 (Pa)


@dataclass
class RegenResult:
    """Thermal regeneration and cooling calculation results."""

    # Timing breakdown
    total_regen_window_hr: float         # Total offline window per bed (hr)
    depress_time_hr: float
    heating_time_hr: float
    cooling_time_hr: float
    repress_time_hr: float

    # Vessel Steel & Wall Thickness
    design_pressure_barg: float          # Vessel mechanical design pressure (bar(g))
    wall_thickness_mm: float             # Active wall thickness used for steel mass (mm)
    vessel_steel_mass_kg: float          # Estimated steel shell + heads weight per vessel (kg)

    # Heat Duties (kJ and MMBtu per regeneration cycle)
    q_water_kj: float                    # Water & co-adsorbate desorption heat Q_w (kJ)
    q_sieve_kj: float                    # Molecular sieve sensible heat Q_si (kJ)
    q_steel_kj: float                    # Vessel steel sensible heat Q_st (kJ)
    q_loss_kj: float                     # 10% heat loss allowance Q_hl (kJ)
    trachsel_factor: float               # Heat transfer efficiency multiplier (2.5)
    q_total_heater_kj: float             # Total heater heat load over heating step (kJ)
    heater_duty_kw: float                # Average regeneration heater duty during heating (kW)
    heater_duty_mmbtu_hr: float          # Average regeneration heater duty (MMBtu/hr)

    # Regeneration Gas Flow & Hydraulics
    regen_pressure_barg: float           # Regeneration operating pressure (bar(g))
    regen_inlet_temp_c: float            # Hot regeneration gas temperature (°C)
    min_required_regen_temp_c: float     # Minimum regen temp required for product water spec (°C)
    regen_gas_density_kg_m3: float       # Regen gas density at P_regen and T_regen (kg/m³)
    regen_mass_flow_kg_h: float          # Required regeneration gas mass flowrate (kg/h)
    regen_std_flow_sm3_h: float          # Required regeneration gas standard flow (Sm³/h)
    regen_field_flow_mmscfd: float       # Required regeneration gas flow (MMSCFD)
    regen_slipstream_pct: float          # % of total feed gas required for regeneration (%)

    regen_velocity_m_min: float          # Upward superficial velocity during hot regen (m/min)
    regen_dp_per_m_kpa: float            # Regeneration dP/L (kPa/m)
    regen_dp_per_ft_psi: float           # Regeneration dP/L (psi/ft)
    regen_total_dp_bar: float            # Total bed pressure drop during regeneration (bar)
    channeling_check_passed: bool        # True if dP/L >= 0.01 psi/ft (0.226 kPa/m)


@dataclass
class ValidationIssue:
    """Engineering design rule check alert."""

    severity: str   # "INFO" | "WARNING" | "ERROR"
    category: str   # "Hydraulics" | "Bed Geometry" | "Adsorbent" | "Regeneration" | "Thermo"
    title: str
    message: str


@dataclass
class FullEvaluationResult:
    """Bundled output of the complete dehydration sizing calculation pipeline."""

    thermo: ThermoResult
    sizing: SizingResult
    hydraulics: HydraulicsResult
    regen: RegenResult
    issues: List[ValidationIssue] = field(default_factory=list)
