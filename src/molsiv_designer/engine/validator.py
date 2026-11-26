"""Engineering design rule validator for molecular sieve dehydration units."""

from __future__ import annotations

from typing import List

from molsiv_designer.data.custom_components import get_sieve_by_id
from molsiv_designer.models.project import ProjectData
from molsiv_designer.models.results import (
    HydraulicsResult,
    RegenResult,
    SizingResult,
    ThermoResult,
    ValidationIssue,
)


def validate_design(
    project: ProjectData,
    thermo: ThermoResult,
    sizing: SizingResult,
    hydraulics: HydraulicsResult,
    regen: RegenResult,
) -> List[ValidationIssue]:
    """Run comprehensive GPSA Chapter 20 engineering rule checks."""
    issues: List[ValidationIssue] = []
    sieve = get_sieve_by_id(project.sieve_id)
    sieve_type = str(sieve["sieve_type"]).upper()

    # 1. Superficial Velocity & Specific Pressure Drop Check (User D_i vs D_min)
    if hydraulics.velocity_utilization_pct > 100.0:
        issues.append(
            ValidationIssue(
                severity="ERROR",
                category="Hydraulics",
                title="Superficial Velocity Exceeds Crushing Limit (D_i < D_min)",
                message=(
                    f"Superficial velocity ({hydraulics.superficial_velocity_m_min:.2f} m/min) is "
                    f"{hydraulics.velocity_utilization_pct:.1f}% of maximum allowable velocity "
                    f"({hydraulics.max_velocity_m_min:.2f} m/min at 7.53 kPa/m / 0.333 psi/ft). "
                    f"Increase internal vessel diameter to at least {hydraulics.min_vessel_id_mm:.0f} mm "
                    f"({hydraulics.min_vessel_id_ft:.2f} ft) or add a parallel online adsorber."
                ),
            )
        )
    elif hydraulics.velocity_utilization_pct > 90.0:
        issues.append(
            ValidationIssue(
                severity="WARNING",
                category="Hydraulics",
                title="High Superficial Velocity (>90% of Maximum)",
                message=(
                    f"Vessel operates at {hydraulics.velocity_utilization_pct:.1f}% of max allowable velocity. "
                    f"Consider a slightly larger diameter above {hydraulics.min_vessel_id_mm:.0f} mm for flow surge margin."
                ),
            )
        )

    # 2. Total Clean Bed Pressure Drop Check
    if hydraulics.total_bed_dp_bar > 0.55:  # > 8 psi clean bed
        issues.append(
            ValidationIssue(
                severity="WARNING",
                category="Hydraulics",
                title="High Total Clean-Bed Pressure Drop",
                message=(
                    f"Clean-bed pressure drop is {hydraulics.total_bed_dp_bar:.2f} bar "
                    f"({hydraulics.total_bed_dp_psi:.1f} psi), exceeding the typical 0.35–0.55 bar (5–8 psi) "
                    f"clean design limit (fouled end-of-run dP estimated at {hydraulics.fouled_bed_dp_bar:.2f} bar)."
                ),
            )
        )

    # 3. Bed L/D Ratio Check
    if sizing.ld_ratio < 1.0:
        issues.append(
            ValidationIssue(
                severity="WARNING",
                category="Bed Geometry",
                title="Low Bed L/D Ratio (< 1.0) — Maldistribution Risk",
                message=(
                    f"Active sieve bed L/D ratio is {sizing.ld_ratio:.2f} (L_bed = {sizing.total_bed_height_m:.2f} m, "
                    f"D_i = {sizing.vessel_id_m:.2f} m). Shallow beds (< 1.0 L/D) risk poor gas flow distribution "
                    f"and early moisture breakthrough. Consider reducing D_i or increasing adsorption cycle time."
                ),
            )
        )
    elif sizing.ld_ratio > 4.5:
        issues.append(
            ValidationIssue(
                severity="WARNING",
                category="Bed Geometry",
                title="High Bed L/D Ratio (> 4.5)",
                message=(
                    f"Active sieve bed L/D ratio is {sizing.ld_ratio:.2f}. Tall slender beds (> 4.5 L/D) result in "
                    f"high pressure drop and tall vessels. Consider increasing internal diameter D_i or adding a parallel online bed."
                ),
            )
        )

    # 4. COS Formation Check (H2S + CO2 on 4A/5A Sieve)
    if thermo.y_h2s > 1e-5 and thermo.y_co2 > 1e-4 and sieve_type in ("4A", "5A"):
        issues.append(
            ValidationIssue(
                severity="WARNING",
                category="Adsorbent",
                title=f"COS Formation Risk with {sieve_type} Sieve in H2S + CO2 Service",
                message=(
                    f"Feed contains both H2S ({thermo.y_h2s * 100:.3f} mol%) and CO2 ({thermo.y_co2 * 100:.2f} mol%). "
                    f"Type {sieve_type} catalyzes carbonyl sulfide formation (H2S + CO2 <-> COS + H2O). "
                    f"Select Type 3A molecular sieve (3 Å pore excludes H2S and CO2) to prevent COS formation."
                ),
            )
        )

    # 5. Free Liquid Water Check (Relative Saturation > 100%)
    if not project.assume_water_saturated and thermo.relative_saturation_pct > 100.5:
        issues.append(
            ValidationIssue(
                severity="ERROR",
                category="Thermo",
                title="Feed Water Content Exceeds 100% Saturation (Free Liquid Water Present)",
                message=(
                    f"Manual inlet water content ({thermo.inlet_water_ppmv:.1f} ppmv) is "
                    f"{thermo.relative_saturation_pct:.1f}% of saturation ({thermo.saturated_water_ppmv:.1f} ppmv). "
                    f"Free liquid water droplets rapidly destroy molecular sieve beads; an upstream inlet separator/coalescer is required."
                ),
            )
        )

    # 6. Feed Temperature High Limit Check
    if project.feed_temperature_c > 50.0:
        issues.append(
            ValidationIssue(
                severity="WARNING",
                category="Thermo",
                title="High Feed Gas Temperature Reduces Sieve Capacity",
                message=(
                    f"Feed gas temperature is {project.feed_temperature_c:.1f} °C (C_T = {sizing.ct_temp_factor:.2f}). "
                    f"Pre-cooling the feed gas below 35–40 °C significantly reduces inlet water load and increases sieve equilibrium capacity."
                ),
            )
        )

    # 7. Regeneration Temperature vs. Product Water Spec Check
    if regen.regen_inlet_temp_c < regen.min_required_regen_temp_c:
        issues.append(
            ValidationIssue(
                severity="WARNING",
                category="Regeneration",
                title="Regeneration Temperature Below Recommended Minimum for Product Spec",
                message=(
                    f"Achieving {thermo.product_water_ppmv:.2g} ppmv product water with {sieve_type} sieve requires "
                    f"a hot regeneration gas inlet temperature of at least {regen.min_required_regen_temp_c:.0f} °C "
                    f"(currently set to {regen.regen_inlet_temp_c:.0f} °C)."
                ),
            )
        )

    # 8. Regeneration Upward Flow Channeling Check (dP/L >= 0.01 psi/ft)
    if not regen.channeling_check_passed:
        issues.append(
            ValidationIssue(
                severity="WARNING",
                category="Regeneration",
                title="Low Regeneration Gas Velocity — Thermal Channeling Risk",
                message=(
                    f"Regeneration bed pressure gradient ({regen.regen_dp_per_m_kpa:.3f} kPa/m / "
                    f"{regen.regen_dp_per_ft_psi:.4f} psi/ft) is below the GPSA minimum 0.226 kPa/m (0.010 psi/ft) threshold. "
                    f"Lower the regeneration pressure or shorten the heating step duration to increase superficial velocity."
                ),
            )
        )

    # 9. Composition Sum Check
    if abs(thermo.raw_total_mol_pct - 100.0) > 0.05:
        issues.append(
            ValidationIssue(
                severity="INFO",
                category="Thermo",
                title="Feed Composition Automatically Normalized",
                message=(
                    f"Entered component mole percentages sum to {thermo.raw_total_mol_pct:.2f}%. "
                    f"Calculations automatically normalized composition to 100.00% (click 'Normalize to 100%' in the table to update inputs)."
                ),
            )
        )

    return issues
