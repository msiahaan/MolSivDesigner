# MolSivDesigner — Molecular Sieve Dehydration Unit Sizing App

A native Python/PySide6 desktop application for sizing and rating fixed-bed molecular sieve gas dehydration units in accordance with **GPSA Engineering Data Book (Chapter 20 — Dehydration)**.

## Key Features
- **Default Metric Engineering & Bi-Directional US Field Unit Switching**: Starts in Metric Engineering (`bar(g)`, `°C`, `Sm³/h`, `mm`, `mg/Sm³`, `ppmv`) with instant in-place conversion to and from US Field units (`psig`, `°F`, `MMSCFD`, `ft/in`, `lb/MMscf`).
- **Auto-Saturated vs. Manual Feed Water Content**: Automatically computes saturated feed water content via the **Bukacek correlation** (GPSA Eq. 20-3), **GPSA Fig. 20-5 Gas Gravity Correction ($C_G$)**, **GPSA Sour Gas ($\text{H}_2\text{S} / \text{CO}_2$) Corrections**, and **Real-Gas Poynting/Fugacity VLE** for non-hydrocarbon fractions—or allows manual water content input.
- **16 Built-in Components + CoolProp / PyFluids (136+ Fluids) + Unlimited Custom Components**: Add new components from **136 pure CoolProp / PyFluids fluids**, an extended chemical catalog, manual critical properties ($MW, T_c, P_c, \omega, C_p$), or the **Kesler-Lee Auto-Estimator** (from $MW$ and Specific Gravity / Boiling Point), immediately recalculating mixture properties ($MW, SG, Z, \rho_g, \mu_g, C_p$) and saturated water content.
- **16 Molecular Sieve Grades & Mixed-Particle Bed Layering**: Select across all `4 grades (3A/4A/5A/13X) × 2 shapes (Beads/Pellets) × 2 sizes (1/8"/1/16")` with optional **`Mix particle sizes (1/8" + 1/16")`** composite bed sizing (`2.5 × MTZ` `1/16"` bottom polish layer + `1/8"` top bulk layer) and height-weighted Ergun hydraulics.
- **Fixed Vessel Internal Diameter ($D_i$) Rating & Helper**: Computes Equilibrium Zone ($L_{EZ}$), Mass Transfer Zone ($L_{MTZ}$), active bed height ($L_{bed}$), estimated vessel tangent-to-tangent height ($L_{T-T}$), superficial velocity ($v_s$), modified Ergun pressure drop ($\Delta P/L$ and $\Delta P_{bed}$), and minimum recommended diameter ($D_{min}$) with a one-click **Apply $D_{min}$** button.
- **Thermal Regeneration & Cooling Sizing**: Calculates desorption heat ($Q_w$), molecular sieve sensible heat ($Q_{si}$), ASME steel shell & heads sensible heat ($Q_{st}$), 10% heat loss ($Q_{hl}$), $2.5\times$ Trachsel factor heater duty, required regeneration gas flowrate, and upward channeling check ($\Delta P/L \ge 0.01\text{ psi/ft}$).
- **Save/Load `.msiv` Project Files & Printable PDF/HTML Process Datasheet Export**.

## Quick Start

```powershell
.venv\Scripts\python.exe main.py
```

## Windows Executables & Installer

Pre-built Windows distribution artifacts (generated in `dist/`):
- **Windows Installer (`dist/installer/MolSivDesigner-1.0.0-Setup.exe`)**: Standard Windows setup wizard (per-user or all-users, Start Menu & optional Desktop shortcuts, `.msiv` file association, sample cases, and Add/Remove Programs uninstaller).
- **Standalone Portable Executable (`dist/MolSivDesigner-Portable.exe`)**: Single-file Windows `.exe` requiring no installation.
- **Unpacked Executable Folder (`dist/MolSivDesigner/MolSivDesigner.exe`)**: Fast-launch unpacked directory bundle.

To rebuild the icon, executables, and installer from source (requires `.venv` with `pyinstaller` and Inno Setup 6):

```powershell
powershell -ExecutionPolicy Bypass -File packaging\build_windows.ps1
```

## Documentation

- **[User Guide & Engineering Manual (USER_GUIDE.md)](USER_GUIDE.md)**: Step-by-step operational walkthrough, molecular sieve selection matrix, worked example (`cases/dehydration_case_1.msiv`), and design alert troubleshooting reference.
- **[Developer Guide & Technical Architecture Reference (DEVELOPER_GUIDE.md)](DEVELOPER_GUIDE.md)**: System architecture, calculation pipeline data flow, in-depth mathematical and algorithmic reference for every core non-UX function (`engine/`, `models/`, `uom/`, `data/`, `reports/`, `resources.py`), UI class/method reference tables, packaging/CI workflow, and extension/testing guide.
