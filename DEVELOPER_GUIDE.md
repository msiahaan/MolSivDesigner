# MolSivDesigner — Developer Guide & Technical Architecture Reference

This document provides a complete code-level and mathematical reference for **MolSivDesigner**. It explains the software architecture, data flow, canonical unit conventions, and every function and method in the application—with an in-depth algorithmic and mathematical breakdown of all **non-UX core engineering functions** (`engine/`, `models/`, `uom/`, `data/`, `reports/`, and `resources.py`), followed by a complete method-by-method reference for the **PySide6 UI layer** (`ui/`) and the **packaging/CI pipeline** (`packaging/`, `.github/`).

---

## Table of Contents

1. [System Architecture & Calculation Data Flow](#1-system-architecture--calculation-data-flow)
2. [Core Calculation Engine (`src/molsiv_designer/engine/`)](#2-core-calculation-engine-srcmolsiv_designerengine)
   - [2.1 Pipeline Orchestrator (`engine/__init__.py`)](#21-pipeline-orchestrator-engine__init__py)
   - [2.2 Thermodynamics, Peng-Robinson EOS & Water VLE (`engine/thermo.py`)](#22-thermodynamics-peng-robinson-eos--water-vle-enginethermopy)
   - [2.3 Adsorption Bed Equilibrium & MTZ Sizing (`engine/sizing.py`)](#23-adsorption-bed-equilibrium--mtz-sizing-enginesizingpy)
   - [2.4 Packed-Bed Hydraulics & Modified Ergun Solver (`engine/hydraulics.py`)](#24-packed-bed-hydraulics--modified-ergun-solver-enginehydraulicspy)
   - [2.5 Thermal Regeneration, ASME Wall & Upflow Hydraulics (`engine/regeneration.py`)](#25-thermal-regeneration-asme-wall--upflow-hydraulics-engineregenerationpy)
   - [2.6 Engineering Design Rule Validator (`engine/validator.py`)](#26-engineering-design-rule-validator-enginevalidatorpy)
3. [Data Models & Pseudo-Component Property Estimator (`src/molsiv_designer/models/`)](#3-data-models--pseudo-component-property-estimator-srcmolsiv_designermodels)
   - [3.1 Gas Component Model & Kesler-Lee Estimator (`models/component.py`)](#31-gas-component-model--kesler-lee-estimator-modelscomponentpy)
   - [3.2 Project State & `.msiv` Serialization (`models/project.py`)](#32-project-state--msiv-serialization-modelsprojectpy)
   - [3.3 Calculation Output Dataclasses (`models/results.py`)](#33-calculation-output-dataclasses-modelsresultspy)
4. [Catalog, CoolProp & Resource Loaders (`src/molsiv_designer/data/` & `resources.py`)](#4-catalog-coolprop--resource-loaders-srcmolsiv_designerdata--resourcespy)
5. [Bi-Directional Unit of Measure (UOM) Engine (`src/molsiv_designer/uom/converter.py`)](#5-bi-directional-unit-of-measure-uom-engine-srcmolsiv_designeruomconverterpy)
6. [Datasheet Report Renderer & PDF Exporter (`src/molsiv_designer/reports/exporter.py`)](#6-datasheet-report-renderer--pdf-exporter-srcmolsiv_designerreportsexporterpy)
7. [UI Layer & Entry Point Method Reference (`main.py` & `src/molsiv_designer/ui/`)](#7-ui-layer--entry-point-method-reference-mainpy--srcmolsiv_designerui)
8. [Extending the Codebase & Running the Test Suite](#8-extending-the-codebase--running-the-test-suite)

---

## 1. System Architecture & Calculation Data Flow

### 1.1 Package Structure

```text
MolSivDesigner/
├── main.py                                    # Application entry point (QApplication, CLI args, --smoke-test, MainWindow)
├── pyproject.toml                             # Build metadata (v1.0.1), CoolProp/pyfluids/PySide6 deps, pytest config
├── USER_GUIDE.md                              # End-user operational & engineering manual
├── DEVELOPER_GUIDE.md                         # Developer architecture & function-level manual
├── .github/workflows/build-release.yml        # GitHub Actions CI/CD (Windows & macOS builds + Release)
├── cases/
│   └── dehydration_case_1.msiv                # Worked example 3-bed natural gas dehydration project
├── packaging/
│   ├── build_windows.ps1                      # Automated Windows icon, PyInstaller & Inno Setup build script
│   ├── generate_icon.py                       # Programmatic multi-resolution .ico / .iconset icon generator
│   ├── molsiv_designer.iss                    # Inno Setup 6 installer script (file assoc, shortcuts, uninstaller)
│   ├── molsiv_designer.spec                   # PyInstaller Windows onedir spec
│   ├── molsiv_designer_portable.spec          # PyInstaller Windows single-file portable .exe spec
│   ├── molsiv_designer_macos.spec             # PyInstaller macOS arm64 .app bundle spec
│   └── version_info.txt                       # Windows PE version resource metadata
├── src/molsiv_designer/
│   ├── resources.py                           # Dev vs. PyInstaller (_MEIPASS) frozen resource path resolver
│   ├── data/
│   │   ├── components.json                    # 16 default gas components + 9 extended catalog species
│   │   ├── sieves.json                        # 16 molecular sieve grades (3A/4A/5A/13X × Bead/Pellet × 1/8"/1/16")
│   │   ├── custom_components.py               # JSON database loaders, sieve lookups & layered-bed helpers
│   │   └── coolprop_catalog.py                # CoolProp/PyFluids 136+ pure-fluid catalog & property estimator
│   ├── models/
│   │   ├── component.py                       # GasComponent dataclass + Kesler-Lee property estimator
│   │   ├── project.py                         # ProjectData input state + .msiv JSON serialization
│   │   └── results.py                         # Immutable output dataclasses for all engine stages
│   ├── uom/
│   │   └── converter.py                       # Bi-directional Metric <-> US Field & molar flow converters
│   ├── engine/
│   │   ├── __init__.py                        # Top-level evaluate_project() pipeline orchestrator
│   │   ├── thermo.py                          # Peng-Robinson EOS, Wichert-Aziz, LGE viscosity, Bukacek VLE
│   │   ├── sizing.py                          # Water load, C_T, C_SS, f_coads, EZ/MTZ & mixed-bed sizing
│   │   ├── hydraulics.py                      # Height-weighted modified Ergun dP/L, quadratic V_max, D_min
│   │   ├── regeneration.py                    # ASME wall thickness, 4-term heat duty, Trachsel factor, regen flow
│   │   └── validator.py                       # 9 GPSA Chapter 20 design rule checks
│   ├── reports/
│   │   ├── template.html.j2                   # Jinja2 HTML/CSS template for Process Sizing Datasheet
│   │   └── exporter.py                        # HTML renderer and PySide6 QPdfWriter 300-DPI PDF exporter
│   └── ui/
│       ├── theme.py                           # Light/Dark palettes, QSS generator, WheelGuard, ToggleSwitch
│       ├── main_window.py                     # MainWindow split-dashboard controller
│       └── widgets/
│           ├── feed_panel.py                  # Feed Gas & Moisture Spec input card
│           ├── composition_table.py           # Gas Composition editor, presets & live mixture card
│           ├── custom_component_dialog.py     # Modal dialog for CoolProp / Catalog / Kesler-Lee / Manual species
│           ├── vessel_cycle_panel.py          # Vessel ID, 3-dropdown sieve selector, bed layering, cycle & regen card
│           ├── results_panel.py               # 4 Hero KPI cards + status banner + 2D schematic container
│           ├── vessel_diagram.py              # Interactive QPainter 2D CAD adsorber vessel blueprint
│           ├── calculation_details_dialog.py  # 4-tab step-by-step equations & datasheet preview window
│           └── user_guide_dialog.py           # Built-in Markdown-to-HTML documentation reader with search
└── tests/
    ├── test_thermo.py                         # Unit tests for VLE, EOS, sour gas, custom components & UOM
    ├── test_coolprop_components.py            # Unit & UI tests for CoolProp/PyFluids catalog & property estimation
    ├── test_sizing_hydraulics.py              # Unit tests for EZ, MTZ, 16 sieves, mixed-bed layering & Ergun dP
    ├── test_regeneration.py                   # Unit tests for thermal regeneration, .msiv I/O & HTML export
    └── test_ui_headless.py                    # Offscreen PySide6 UI integration tests
```

### 1.2 Stateless Calculation Pipeline & Data Flow

The calculation engine is strictly decoupled from the PySide6 UI. All user inputs reside in a single `ProjectData` instance, which is passed into the pure functional pipeline `evaluate_project(project: ProjectData) -> FullEvaluationResult`:

```mermaid
flowchart TD
    PD["ProjectData (Canonical Metric State)"]
    DB["components.json & sieves.json"]
    EP["engine.evaluate_project(project)"]

    TH["1. evaluate_thermo(project)<br/>→ ThermoResult"]
    SZ["2. evaluate_sizing(project, thermo)<br/>→ SizingResult"]
    HY["3. evaluate_hydraulics(project, thermo, sizing)<br/>→ HydraulicsResult"]
    RG["4. evaluate_regeneration(project, thermo, sizing)<br/>→ RegenResult"]
    VL["5. validate_design(project, thermo, sizing, hydraulics, regen)<br/>→ List[ValidationIssue]"]

    RES["FullEvaluationResult"]
    UI["MainWindow & Child Panels<br/>(FeedPanel, CompositionPanel, VesselCyclePanel, ResultsPanel, CalculationDetailsDialog)"]
    PDF["reports.exporter<br/>(render_datasheet_html / export_datasheet_pdf)"]

    PD --> EP
    DB --> TH
    DB --> SZ
    DB --> HY
    DB --> RG
    DB --> VL

    EP --> TH
    TH --> SZ
    TH --> HY
    SZ --> HY
    TH --> RG
    SZ --> RG
    TH --> VL
    SZ --> VL
    HY --> VL
    RG --> VL

    VL --> RES
    RES --> UI
    RES --> PDF
```

### 1.3 Canonical Internal Unit Convention

Regardless of whether the user selects **Metric Engineering** (`"METRIC"`) or **US Field Units** (`"US_FIELD"`) in the UI, `ProjectData` stores physical parameters in canonical internal base units:
* **Pressure**: `bar(g)` (gauge pressure in bar, where standard atmospheric pressure $P_{\text{atm}} = 1.01325\text{ bar}$)
* **Temperature**: `°C` (converted to Kelvin $T_{\text{K}} = T_{^\circ\text{C}} + 273.15$ inside thermodynamic routines)
* **Vessel Diameter & Wall Thickness**: `mm`
* **Moisture Concentration**: `ppmv` (parts per million by volume / molar ppm, $10^{-6}\text{ mol H}_2\text{O / mol gas}$)
* **Flowrate**: Stored as `(flowrate_value, flowrate_unit)` so the user's explicit reference basis (`Sm3/h`, `Nm3/h`, `MMSCFD`, `kg/h`, or `lb/hr`) is preserved and converted to canonical molar flowrate (`kmol/h`) via `flow_to_kmol_h()`.

---

## 2. Core Calculation Engine (`src/molsiv_designer/engine/`)

### 2.1 Pipeline Orchestrator ([engine/__init__.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/engine/__init__.py))

#### `evaluate_project(project: ProjectData) -> FullEvaluationResult`
* **Purpose**: Executes the complete five-stage GPSA Chapter 20 molecular sieve dehydration calculation pipeline in deterministic dependency order.
* **Parameters**:
  * `project` (`ProjectData`): Complete user input model.
* **Execution Steps**:
  1. Calls `thermo = evaluate_thermo(project)` to compute normalized gas composition, real-gas properties ($MW, SG, Z, \rho_g, \mu_g, C_p$), multi-basis flowrates, and saturated/active water contents.
  2. Calls `sizing = evaluate_sizing(project, thermo)` to compute water removal load, effective equilibrium capacity ($Cap_{\text{eff}}$), Equilibrium Zone ($L_{EZ}, M_{EZ}$), Mass Transfer Zone ($L_{MTZ}, M_{MTZ}$), and vessel heights ($L_{\text{bed}}, L_{T-T}$).
  3. Calls `hydraulics = evaluate_hydraulics(project, thermo, sizing)` to compute downward adsorption superficial velocity ($v_s$), modified Ergun pressure drop ($\Delta P/L, \Delta P_{\text{bed}}$), maximum allowable velocity ($v_{\max}$), and minimum vessel diameter ($D_{\min}$).
  4. Calls `regen = evaluate_regeneration(project, thermo, sizing)` to compute offline sub-cycle timings, ASME vessel wall thickness and steel mass, 4-term desorption/sensible heat duties with the $2.5\times$ Trachsel factor, required regeneration gas flowrate, and upward channeling pressure drop.
  5. Calls `issues = validate_design(project, thermo, sizing, hydraulics, regen)` to evaluate all 9 engineering rule checks.
* **Returns**: A populated `FullEvaluationResult` dataclass containing `(thermo, sizing, hydraulics, regen, issues)`.

---

### 2.2 Thermodynamics, Peng-Robinson EOS & Water VLE ([engine/thermo.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/engine/thermo.py))

**Module Constants**:
* `R_GAS = 8.314462618` — Universal gas constant $R$ in $\text{J/(mol}\cdot\text{K)}$ (equivalently $\text{kJ/(kmol}\cdot\text{K)}$).
* `MW_AIR = 28.9625` — Standard molecular weight of dry air in $\text{g/mol}$.

---

#### `water_vapor_pressure_bar(t_k: float) -> float`
* **Purpose**: Computes the pure-water saturation vapor pressure $P_w^{\text{sat}}$ ($\text{bar abs}$) at temperature $T$ ($\text{K}$) using the international standard **IAPWS-95 six-term Wagner equation**.
* **Parameters**:
  * `t_k` (`float`): Absolute temperature in Kelvin (clamped internally to $[240.0, 640.0]\text{ K}$ to prevent supercritical divergence).
* **Mathematical Formulation**:
  Using water critical constants $T_c = 647.096\text{ K}$ and $P_c = 220.64\text{ bar}$, with dimensionless temperature distance $\tau = 1 - \frac{T}{T_c}$:
  $$\ln\left(\frac{P_w^{\text{sat}}}{P_c}\right) = \frac{T_c}{T}\left(a_1 \tau + a_2 \tau^{1.5} + a_3 \tau^{3.0} + a_4 \tau^{3.5} + a_5 \tau^{4.0} + a_6 \tau^{7.5}\right)$$
  where:
  * $a_1 = -7.85951783$, $a_2 = 1.84408259$, $a_3 = -11.7866497$
  * $a_4 = 22.6807411$, $a_5 = -15.9618719$, $a_6 = 1.80122502$
* **Returns**: Saturation vapor pressure of pure liquid water in $\text{bar(a)}$.

---

#### `solve_peng_robinson_z(t_k: float, p_bar: float, components: List[GasComponent], mole_fractions: Dict[str, float]) -> float`
* **Purpose**: Analytically solves the **Peng-Robinson (1976 / 1978) cubic Equation of State (EOS)** for the vapor-phase compressibility factor $Z$ of a multi-component gas mixture at $(T, P)$.
* **Parameters**:
  * `t_k` (`float`): Absolute temperature $T$ in $\text{K}$.
  * `p_bar` (`float`): Absolute pressure $P$ in $\text{bar(a)}$ (converted internally to Pascals $P_{\text{Pa}} = P_{\text{bar}} \times 10^5$).
  * `components` (`List[GasComponent]`): Active component definitions (default + custom).
  * `mole_fractions` (`Dict[str, float]`): Normalized component mole fractions $y_i$ ($\sum y_i = 1$).
* **Algorithm & Equations**:
  1. **Pure-Component Attraction ($a_i$) and Co-Volume ($b_i$) Parameters**:
     For each component $i$ with $y_i > 10^{-9}$, the Pitzer acentric factor polynomial $\kappa_i(\omega_i)$ is evaluated using the 1978 Robinson-Peng heavy-hydrocarbon extension:
     $$\kappa_i = \begin{cases} 0.37464 + 1.54226\,\omega_i - 0.26992\,\omega_i^2 & \text{if } \omega_i \le 0.491 \\ 0.379642 + 1.48503\,\omega_i - 0.164423\,\omega_i^2 + 0.016666\,\omega_i^3 & \text{if } \omega_i > 0.491 \end{cases}$$
     With reduced temperature $T_{r,i} = T / T_{c,i}$:
     $$\alpha_i(T_{r,i}) = \left[1 + \kappa_i\left(1 - \sqrt{T_{r,i}}\right)\right]^2$$
     $$a_i = 0.45724\,\frac{R^2 T_{c,i}^2}{P_{c,i}}\,\alpha_i, \qquad b_i = 0.07780\,\frac{R T_{c,i}}{P_{c,i}}$$
  2. **Van der Waals One-Fluid Mixing Rules**:
     $$b_{\text{mix}} = \sum_i y_i b_i, \qquad a_{\text{mix}} = \left(\sum_i y_i \sqrt{a_i}\right)^2$$
  3. **Dimensionless Cubic EOS Formulation**:
     $$A = \frac{a_{\text{mix}} P}{R^2 T^2}, \qquad B = \frac{b_{\text{mix}} P}{R T}$$
     $$Z^3 + c_2 Z^2 + c_1 Z + c_0 = 0$$
     where:
     $$c_2 = -(1 - B), \qquad c_1 = A - 3B^2 - 2B, \qquad c_0 = -(AB - B^2 - B^3)$$
  4. **Analytical Depressed Cubic Root Solver**:
     Transforms the cubic via $p_{\text{cub}} = \frac{3c_1 - c_2^2}{3}$, $q_{\text{cub}} = \frac{2c_2^3 - 9c_2 c_1 + 27c_0}{27}$, and discriminant $\Delta = \left(\frac{q_{\text{cub}}}{2}\right)^2 + \left(\frac{p_{\text{cub}}}{3}\right)^3$:
     * If $\Delta \ge 0$ (single real root), solves via Cardano's cube-root formula.
     * If $\Delta < 0$ (three real roots), solves via trigonometric Viete substitution $\theta = \arccos\left(\frac{-q_{\text{cub}}}{2\sqrt{-(p_{\text{cub}}/3)^3}}\right)$.
     * Filters physically valid roots ($Z > B$ and $Z > 0.20$), selects the **maximum real root** (representing the vapor phase), and clamps to $[0.30, 1.50]$.
* **Returns**: Vapor-phase compressibility factor $Z$ (`float`).

---

#### `calculate_gas_viscosity_cp(t_k: float, rho_kg_m3: float, mw_mix: float) -> float`
* **Purpose**: Calculates the dynamic viscosity $\mu_g$ ($\text{cP} = \text{mPa}\cdot\text{s}$) of the gas mixture at operating temperature and density using the **Lee-Gonzalez-Eakin (1966)** correlation (standard petroleum engineering viscosity method in GPSA Chapter 23).
* **Parameters**:
  * `t_k` (`float`): Absolute temperature in $\text{K}$ (converted internally to Rankine $T_R = 1.8\,T_K$).
  * `rho_kg_m3` (`float`): Operating gas density in $\text{kg/m}^3$ (converted to $\rho_{\text{g/cm}^3} = \rho_{\text{kg/m}^3} / 1000$).
  * `mw_mix` (`float`): Gas mixture molecular weight in $\text{g/mol}$.
* **Mathematical Formulation**:
  $$K = \frac{(9.379 + 0.01607\,MW)\,T_R^{1.5}}{209.2 + 19.26\,MW + T_R}$$
  $$X = 3.448 + \frac{986.4}{T_R} + 0.01009\,MW, \qquad Y = 2.447 - 0.2224\,X$$
  $$\mu_g\,(\text{cP}) = 10^{-4}\,K \exp\left(X \cdot \rho_{\text{g/cm}^3}^{\,Y}\right)$$
* **Returns**: Dynamic gas viscosity $\mu_g$ in $\text{cP}$, clamped to $[0.005, 0.15]\text{ cP}$.

---

#### `bukacek_saturated_water_lb_mmscf(p_bara: float, t_k: float, sg_mix: float, y_hc: float, y_co2: float, y_h2s: float, y_inert: float) -> tuple[float, float]`
* **Purpose**: Computes the saturated water content $W_{\text{sat}}$ ($\text{lb/MMscf}$) and gas gravity correction factor $C_G$ of a multi-component sweet, sour, heavy-hydrocarbon, or inert gas stream in accordance with **GPSA Chapter 20 (Eqs. 20-3 & 20-4, Figs. 20-4, 20-5, 20-8 & 20-9)**.
* **Parameters**:
  * `p_bara` (`float`): Operating absolute pressure in $\text{bar(a)}$ ($P_{\text{psia}} = 14.5037738\,P_{\text{bara}}$).
  * `t_k` (`float`): Operating absolute temperature in $\text{K}$ ($T_R = 1.8(T_K - 273.15) + 491.67$).
  * `sg_mix` (`float`): Gas specific gravity relative to air ($MW_{\text{mix}} / 28.9625$).
  * `y_hc`, `y_co2`, `y_h2s`, `y_inert` (`float`): Summed mole fractions of hydrocarbon, $\text{CO}_2$-family, $\text{H}_2\text{S}$-family, and inert components.
* **Algorithm & Equations**:
  1. **Sweet Hydrocarbon Base Correlation — Bukacek (GPSA Eq. 20-3)**:
     $$W_{\text{HC}} = 47484\,\left(\frac{P_w^{\text{sat}}(\text{psia})}{P_{\text{psia}}}\right) + B, \qquad \log_{10}(B) = -\frac{3083.87}{T(^\circ\text{R})} + 6.69449$$
  2. **Heavy Hydrocarbon Gas Gravity Correction $C_G$ (GPSA Fig. 20-5)**:
     Referenced to a $0.60$ specific gravity sweet natural gas baseline:
     $$C_G = 1.0 - 0.085\,\left(SG_{\text{eff}} - 0.60\right)\left(0.4 + 0.6\,\min\left(1.0, \frac{P_{\text{bara}}}{140.0}\right)\right)$$
     clamped to $[0.82, 1.04]$.
  3. **Sour Gas ($\text{CO}_2$ and $\text{H}_2\text{S}$) Effective Water Content (GPSA Eq. 20-4, Figs. 20-8 & 20-9)**:
     At elevated pressures, acid gases hold significantly more dissolved water vapor than methane:
     $$W_{\text{CO}_2} = W_{\text{HC}}\left[1.0 + 0.55\left(\frac{P_{\text{bara}}}{70.0}\right)^{0.85}\right], \qquad W_{\text{H}_2\text{S}} = W_{\text{HC}}\left[1.0 + 1.45\left(\frac{P_{\text{bara}}}{70.0}\right)^{0.90}\right]$$
  4. **Inert / Non-Hydrocarbon Real-Gas VLE (Poynting + Fugacity Enhancement)**:
     Using liquid water molar volume $v_w^L = 1.805 \times 10^{-5}\text{ m}^3\text{/mol}$:
     $$\mathcal{P}_{\text{Poynting}} = \exp\left(\frac{v_w^L\,(P_{\text{bara}} - P_w^{\text{sat}})\times 10^5}{R\,T_K}\right)$$
     $$\phi_w = \max\left(0.75,\; 1.0 - 0.0014\,P_{\text{bara}}\left(\frac{300.0}{T_K}\right)^{1.5}\right)$$
     $$y_{w,\text{inert}} = \frac{P_w^{\text{sat}}}{P_{\text{bara}}}\,\frac{\mathcal{P}_{\text{Poynting}}}{\phi_w}, \qquad W_{\text{inert}} = \frac{y_{w,\text{inert}}\times 10^6}{21.06524}$$
  5. **Molar-Weighted Combination & Gravity Adjustment**:
     $$W_{\text{mix, uncorr}} = \frac{y_{\text{HC}} W_{\text{HC}} + y_{\text{CO}_2} W_{\text{CO}_2} + y_{\text{H}_2\text{S}} W_{\text{H}_2\text{S}} + y_{\text{inert}} W_{\text{inert}}}{y_{\text{total}}}$$
     $$C_{G,\text{applied}} = 1.0 - \frac{y_{\text{HC}}}{y_{\text{total}}}(1.0 - C_G), \qquad W_{\text{sat}} = W_{\text{mix, uncorr}} \cdot C_{G,\text{applied}}$$
* **Returns**: Tuple `(w_sat_lb_mmscf, cg_applied)`.

---

#### `evaluate_thermo(project: ProjectData) -> ThermoResult`
* **Purpose**: Master thermodynamic evaluation function that computes all gas mixture properties, flowrate conversions, and moisture specifications for `project`.
* **Execution Steps**:
  1. **Mole Fraction Normalization**: Sums positive mole percentages across `project.all_components()` (`raw_total`). Normalizes $y_i = \text{mol\%}_i / \text{raw\_total}$ (falls back to $100\%\text{ CH}_4$ if all inputs are zero).
  2. **Mixture $MW$, $SG$, Ideal-Gas $C_p$, and Kay's Pseudocriticals**:
     $$MW_{\text{mix}} = \sum_i y_i MW_i, \quad SG_{\text{mix}} = \frac{MW_{\text{mix}}}{28.9625}, \quad T_{pc} = \sum_i y_i T_{c,i}, \quad P_{pc} = \sum_i y_i P_{c,i}$$
  3. **Wichert-Aziz (1972) Sour Gas Pseudocritical Correction**:
     When acid gases $A_{\text{sour}} = y_{\text{H}_2\text{S}} + y_{\text{CO}_2} > 10^{-4}$ (with $B_{\text{sour}} = y_{\text{H}_2\text{S}}$), adjusts $T_{pc}$ and $P_{pc}$:
     $$\varepsilon_R\,(^\circ\text{R}) = 120\left(A_{\text{sour}}^{0.9} - A_{\text{sour}}^{1.6}\right) + 15\left(B_{\text{sour}}^{0.5} - B_{\text{sour}}^{4.0}\right), \qquad \varepsilon_K = \frac{\varepsilon_R}{1.8}$$
     $$T_{pc}' = T_{pc} - \varepsilon_K, \qquad P_{pc}' = \frac{P_{pc}\,T_{pc}'}{T_{pc} + B_{\text{sour}}(1 - B_{\text{sour}})\varepsilon_K}$$
  4. **Compressibility, Density, Viscosity & High-Pressure Heat Capacity**:
     * Calls `solve_peng_robinson_z()` at operating $(T_K, P_{\text{bara}})$ for `z_factor` and at ISO standard conditions ($288.15\text{ K}, 1.01325\text{ bara}$) for `z_std_iso`.
     * Real-gas density:
       $$\rho_g\,(\text{kg/m}^3) = \frac{P_{\text{Pa}}\,(MW_{\text{mix}} / 1000)}{Z \cdot R \cdot T_K}$$
     * Calls `calculate_gas_viscosity_cp()` for dynamic viscosity $\mu_g$.
     * Adds real-gas residual heat capacity departure $\Delta C_{p,\text{res}} = \min\left(28.0,\; 1.45\,R\,\frac{P_r}{T_r^{2.6}}\right)$ to ideal-gas molar $C_p$.
  5. **Flowrate Conversions**: Converts user input flowrate to `molar_flow_kmol_h` via `flow_to_kmol_h()`, then computes `mass_flow_kg_h`, `std_flow_sm3_h`, `norm_flow_nm3_h`, `field_flow_mmscfd`, and `actual_flow_m3_h` ($\dot{m} / \rho_g$).
  6. **Moisture & Relative Saturation**: Calls `bukacek_saturated_water_lb_mmscf()`, converts saturated and active inlet/product water contents across `ppmv`, `mg/Sm3`, `lb/MMscf`, and `ppmw`, and computes:
     $$RS\,(\%) = \frac{W_{\text{in, ppmv}}}{W_{\text{sat, ppmv}}} \times 100\%$$
* **Returns**: `ThermoResult`.

---

### 2.3 Adsorption Bed Equilibrium & MTZ Sizing ([engine/sizing.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/engine/sizing.py))

**Module Constant**:
* `V_REF_M_MIN = 10.668` — Reference superficial velocity ($35.0\text{ ft/min} = 10.668\text{ m/min}$) in the GPSA Eq. 20-16 Mass Transfer Zone correlation.

---

#### `calculate_ct_temperature_factor(t_c: float) -> float`
* **Purpose**: Evaluates the **GPSA Fig. 20-88 temperature correction factor ($C_T$)** for molecular sieve equilibrium water capacity, referenced to $C_T = 1.00$ at $24.0\text{ °C}$ ($75\text{ °F}$).
* **Mathematical Formulation**:
  $$C_T(T_{^\circ\text{C}}) = \begin{cases} \min\left(1.03,\; 1.00 + 0.0015\,(24.0 - T_{^\circ\text{C}})\right) & \text{if } T_{^\circ\text{C}} \le 24.0 \\ \max\left(0.45,\; 1.00 - 0.0045\,\Delta T - 0.000045\,\Delta T^2\right) & \text{if } T_{^\circ\text{C}} > 24.0 \quad (\Delta T = T_{^\circ\text{C}} - 24.0) \end{cases}$$
* **Returns**: Dimensionless temperature multiplier $C_T \in [0.45, 1.03]$.

---

#### `calculate_css_saturation_factor(rs_pct: float) -> float`
* **Purpose**: Evaluates the **GPSA Fig. 20-87 relative saturation correction factor ($C_{SS}$)** for molecular sieve equilibrium water capacity when the feed gas is undersaturated ($RS < 100\%$). Because zeolites exhibit a strongly favorable Type I adsorption isotherm, they retain $\sim 80\%$ of their saturation capacity even at $25\%$ relative saturation.
* **Mathematical Formulation**:
  $$C_{SS}(RS) = \begin{cases} 1.00 & \text{if } RS \ge 98.0\% \\ \max\left(0.45,\; \left(\frac{\max(1.0, RS)}{100.0}\right)^{0.165}\right) & \text{if } RS < 98.0\% \end{cases}$$
* **Returns**: Dimensionless saturation multiplier $C_{SS} \in [0.45, 1.00]$.

---

#### `calculate_coadsorption_modifiers(sieve_type: str, y_h2s: float, y_co2: float, y_heavy_hc: float) -> tuple[float, float]`
* **Purpose**: Computes the equilibrium capacity modifier $f_{\text{coads}}$ and Mass Transfer Zone lengthening factor $f_{\text{MTZ,coads}}$ due to competitive co-adsorption of $\text{H}_2\text{S}$, $\text{CO}_2$, and heavy hydrocarbons ($\text{C}_4^+$) as a function of zeolite pore aperture.
* **Mathematical Formulation**:
  * **Type 3A (`3 Å` pore)**: Excludes $\text{H}_2\text{S}$, $\text{CO}_2$, and $\text{C}_4^+$ molecules by size exclusion $\implies (f_{\text{coads}}, f_{\text{MTZ,coads}}) = (1.00, 1.00)$.
  * **Types 4A (`4 Å`), 5A (`5 Å`), and 13X (`10 Å`)**: Computes a weighted competitive adsorption penalty $P_{\text{coads}}$:
    $$P_{\text{coads}} = \begin{cases} 1.6\,y_{\text{H}_2\text{S}} + 0.55\,y_{\text{CO}_2} + 0.25\,y_{\text{heavy,HC}} & \text{for 4A} \\ 2.1\,y_{\text{H}_2\text{S}} + 0.80\,y_{\text{CO}_2} + 0.55\,y_{\text{heavy,HC}} & \text{for 5A} \\ 2.4\,y_{\text{H}_2\text{S}} + 0.95\,y_{\text{CO}_2} + 1.05\,y_{\text{heavy,HC}} & \text{for 13X} \end{cases}$$
    $$f_{\text{coads}} = \max\left(0.72,\; \frac{1}{1 + P_{\text{coads}}}\right), \qquad f_{\text{MTZ,coads}} = \min\left(1.30,\; 1.0 + 0.45\,P_{\text{coads}}\right)$$
* **Returns**: Tuple `(f_cap, f_mtz)`.

---

#### `calculate_mtz_spec_factor(product_water_ppmv: float) -> float`
* **Purpose**: Computes the Mass Transfer Zone depth modifier $f_{\text{spec}}$ as a function of the target downstream product water specification $W_{\text{out}}$ ($\text{ppmv}$), anchored at $f_{\text{spec}} = 1.00$ for a $1.0\text{ ppmv}$ specification.
* **Mathematical Formulation**:
  $$f_{\text{spec}} = \text{clamp}_{[0.85,\,1.20]}\Big(1.00 - 0.052\,\log_{10}\big(\text{clamp}_{[0.01,\,500.0]}(W_{\text{out, ppmv}})\big)\Big)$$
  *(For example: $W_{\text{out}} = 0.1\text{ ppmv} \implies f_{\text{spec}} = 1.052$; $W_{\text{out}} = 0.01\text{ ppmv} \implies f_{\text{spec}} = 1.104$; $W_{\text{out}} = 100\text{ ppmv} \implies f_{\text{spec}} = 0.896$.)*
* **Returns**: Dimensionless MTZ height multiplier $f_{\text{spec}}$.

---

#### `evaluate_sizing(project: ProjectData, thermo: ThermoResult) -> SizingResult`
* **Purpose**: Calculates the water load, effective equilibrium capacity, Equilibrium Zone ($EZ$), Mass Transfer Zone ($MTZ$), optional mixed-particle layered bed split (`1/8"` top + `1/16"` bottom), sieve charge weights, and vessel tangent-to-tangent height.
* **Algorithm & Equations**:
  1. **Sieve Layer Resolution**:
     Calls `ez_sieve, mtz_sieve = get_layered_sieves(project.sieve_id, project.mix_particle_sizes)`. When `mix_particle_sizes` is `False`, `ez_sieve == mtz_sieve`. When `True`, `ez_sieve` is the `1/8"` grade and `mtz_sieve` is the matching `1/16"` grade (`same sieve_type` and `shape`).
  2. **Net Water Removal Rate & Cycle Water Load per Online Bed**:
     $$\dot{m}_{w,\text{removed}}\,(\text{kg/h}) = \dot{n}_{\text{feed}}\,(\text{kmol/h}) \times \max(0,\; W_{\text{in, ppmv}} - W_{\text{out, ppmv}}) \times 10^{-6} \times 18.01528$$
     $$M_{w,\text{bed}}\,(\text{kg/cycle}) = \frac{\dot{m}_{w,\text{removed}} \times t_{\text{ads}}}{N_{\text{online}}}$$
  3. **Effective Design Equilibrium Capacity ($Cap_{\text{eff}}$)**:
     $$Cap_{\text{eff}}\,\left(\frac{\text{kg H}_2\text{O}}{\text{kg sieve}}\right) = \max\Big(0.03,\; Cap_{\text{fresh}, EZ} \cdot f_{\text{age}} \cdot C_T \cdot C_{SS} \cdot f_{\text{coads}}\Big)$$
  4. **Vessel Cross-Sectional Area & Superficial Velocity**:
     $$D_i = \frac{D_{i,\text{mm}}}{1000}, \qquad A_{\text{bed}} = \frac{\pi}{4} D_i^2, \qquad v_s\,(\text{m/min}) = \frac{Q_{\text{actual}}\,(\text{m}^3\text{/h})}{60 \cdot N_{\text{online}} \cdot A_{\text{bed}}}$$
  5. **Equilibrium Zone ($EZ$) Mass & Height**:
     $$M_{EZ}\,(\text{kg}) = \frac{M_{w,\text{bed}}}{Cap_{\text{eff}}}, \qquad L_{EZ}\,(\text{m}) = \frac{M_{EZ}}{\rho_{\text{bulk}, EZ} \cdot A_{\text{bed}}}$$
  6. **Mass Transfer Zone ($MTZ$) Height & Mass (GPSA Eq. 20-16)**:
     Using `mtz_sieve` reference length $Z_{\text{ref}}$ ($0.518\text{ m} = 1.70\text{ ft}$ for $1/8''$ particles; $0.259\text{ m} = 0.85\text{ ft}$ for $1/16''$ particles) and `mtz_sieve` bulk density $\rho_{\text{bulk}, MTZ}$:
     $$L_{MTZ}\,(\text{m}) = Z_{\text{ref}} \cdot \left(\frac{v_s}{10.668}\right)^{0.30} \cdot f_{\text{spec}} \cdot f_{\text{MTZ,coads}}$$
     $$M_{MTZ}\,(\text{kg}) = L_{MTZ} \cdot A_{\text{bed}} \cdot \rho_{\text{bulk}, MTZ}$$
  7. **Physical Bed Layering & Total Active Bed Height**:
     * **Total Sieve Mass per Bed**: $M_{\text{sieve, bed}} = M_{EZ} + M_{MTZ}$, $M_{\text{sieve, total}} = N_{\text{total}} \cdot M_{\text{sieve, bed}}$.
     * **If `project.mix_particle_sizes` is `True`** (industrial composite bed with a minimum $2.5 \times MTZ$ `1/16"` bottom polish layer):
       $$M_{1/16''} = \min\big(M_{\text{sieve, bed}},\; 2.5 \cdot M_{MTZ}\big), \qquad L_{1/16''} = \frac{M_{1/16''}}{\rho_{\text{bulk}, MTZ} \cdot A_{\text{bed}}}$$
       $$M_{1/8''} = \max\big(0.0,\; M_{\text{sieve, bed}} - M_{1/16''}\big), \qquad L_{1/8''} = \frac{M_{1/8''}}{\rho_{\text{bulk}, EZ} \cdot A_{\text{bed}}}$$
       $$L_{\text{bed}} = L_{1/8''} + L_{1/16''}$$
     * **If `project.mix_particle_sizes` is `False`**: $L_{\text{bed}} = L_{EZ} + L_{MTZ}$, with $M_{1/8''} = M_{\text{sieve, bed}}, L_{1/8''} = L_{\text{bed}}, M_{1/16''} = 0, L_{1/16''} = 0$ for `1/8"` grades (or vice versa for `1/16"` grades).
  8. **Tangent-to-Tangent Vessel Height ($L_{T-T}$)**:
     Adding $0.15\text{ m}$ top + $0.15\text{ m}$ bottom inert ceramic support ball layers ($L_{\text{balls}} = 0.30\text{ m}$) and inlet distributor / outlet collector freeboard ($L_{\text{free}} = 0.45 + 0.15\,D_i$):
     $$L_{T-T}\,(\text{m}) = L_{\text{bed}} + 0.30 + (0.45 + 0.15\,D_i)$$
     $$\left(\frac{L}{D}\right)_{\text{bed}} = \frac{L_{\text{bed}}}{D_i}, \qquad \left(\frac{L}{D}\right)_{T-T} = \frac{L_{T-T}}{D_i}$$
* **Returns**: `SizingResult`.

---

### 2.4 Packed-Bed Hydraulics & Modified Ergun Solver ([engine/hydraulics.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/engine/hydraulics.py))

**Module Constants**:
* `PSI_PER_FT_TO_KPA_PER_M = 22.62059` — Conversion factor from $\text{psi/ft}$ to $\text{kPa/m}$.
* `KG_M3_TO_LB_FT3 = 0.06242796` — Conversion factor from $\text{kg/m}^3$ to $\text{lb/ft}^3$.
* `MAX_DP_PSI_PER_FT = 0.333` — GPSA maximum allowable downward adsorption pressure gradient ($0.333\text{ psi/ft} = 7.533\text{ kPa/m}$) to prevent sieve attrition and crushing.

---

#### `modified_ergun_dp_psi_per_ft(v_ft_min: float, mu_cp: float, rho_lb_ft3: float, ergun_b: float, ergun_c: float) -> float`
* **Purpose**: Computes the packed-bed frictional pressure gradient $\frac{\Delta P}{L}$ ($\text{psi/ft}$) using the **GPSA Eq. 20-12 modified Ergun equation**, which combines laminar viscous drag (linear in velocity) and turbulent inertial loss (quadratic in velocity).
* **Mathematical Formulation**:
  $$\frac{\Delta P}{L}\,\left(\frac{\text{psi}}{\text{ft}}\right) = B \cdot \mu_g\,(\text{cP}) \cdot v_s\,\left(\frac{\text{ft}}{\text{min}}\right) + C \cdot \rho_g\,\left(\frac{\text{lb}}{\text{ft}^3}\right) \cdot \left[v_s\,\left(\frac{\text{ft}}{\text{min}}\right)\right]^2$$
  where the empirical GPSA packed-bed constants $(B, C)$ stored in `sieves.json` are:

  | Particle Type & Nominal Size | $B$ Constant | $C$ Constant |
  | :--- | :---: | :---: |
  | `1/8" (3.2 mm)` Spherical Beads | `0.0560` | `0.0000889` |
  | `1/16" (1.6 mm)` Spherical Beads | `0.1520` | `0.0001360` |
  | `1/8" (3.2 mm)` Cylindrical Pellets / Extrudates | `0.0722` | `0.0001240` |
  | `1/16" (1.6 mm)` Cylindrical Pellets / Extrudates | `0.2380` | `0.0002100` |

* **Returns**: Specific pressure drop gradient in $\text{psi/ft}$.

---

#### `solve_max_velocity_ft_min(mu_cp: float, rho_lb_ft3: float, ergun_b: float, ergun_c: float, max_dp_psi_ft: float = 0.333) -> float`
* **Purpose**: Solves the quadratic modified Ergun equation for the maximum allowable superficial gas velocity $v_{\max}$ ($\text{ft/min}$) corresponding to the GPSA maximum pressure drop gradient $(\Delta P/L)_{\max} = 0.333\text{ psi/ft}$.
* **Mathematical Formulation**:
  Setting $a = C\,\rho_g$ and $b = B\,\mu_g$ in $a\,v_{\max}^2 + b\,v_{\max} - (\Delta P/L)_{\max} = 0$:
  $$v_{\max}\,\left(\frac{\text{ft}}{\text{min}}\right) = \frac{-b + \sqrt{b^2 + 4\,a\,(\Delta P/L)_{\max}}}{2\,a}$$
* **Returns**: Maximum superficial velocity $v_{\max}$ in $\text{ft/min}$.

---

#### `evaluate_hydraulics(project: ProjectData, thermo: ThermoResult, sizing: SizingResult) -> HydraulicsResult`
* **Purpose**: Evaluates operating superficial velocity, clean and fouled bed pressure drops, velocity utilization against crushing limits, and the minimum recommended internal vessel diameter $D_{\min}$.
* **Algorithm & Equations**:
  1. Computes height-weighted effective Ergun constants $(B_{\text{eff}}, C_{\text{eff}})$ from `get_layered_sieves(project.sieve_id, project.mix_particle_sizes)`:
     $$f_{EZ} = \begin{cases} L_{1/8''} / L_{\text{bed}} & \text{if mixed} \\ L_{EZ} / L_{\text{bed}} & \text{otherwise} \end{cases}, \qquad f_{MTZ} = 1 - f_{EZ}$$
     $$B_{\text{eff}} = f_{EZ} B_{EZ} + f_{MTZ} B_{MTZ}, \qquad C_{\text{eff}} = f_{EZ} C_{EZ} + f_{MTZ} C_{MTZ}$$
  2. Computes superficial velocity $v_s$ in $\text{m/min}$ and $\text{ft/min}$.
  3. Calls `modified_ergun_dp_psi_per_ft()` with $(B_{\text{eff}}, C_{\text{eff}})$ for $\Delta P/L$ ($\text{psi/ft}$ and $\text{kPa/m}$).
  4. **Clean & End-of-Run Fouled Bed Pressure Drops**:
     $$\Delta P_{\text{bed, clean}} = \left(\frac{\Delta P}{L}\right) \cdot L_{\text{bed}}, \qquad \Delta P_{\text{bed, fouled}} = 1.40 \times \Delta P_{\text{bed, clean}}$$
  5. **Maximum Velocity Utilization & Minimum Recommended Vessel Diameter ($D_{\min}$)**:
     Calls `solve_max_velocity_ft_min()` with $(B_{\text{eff}}, C_{\text{eff}})$ for $v_{\max}$ and computes:
     $$\text{Utilization}\,(\%) = \frac{v_s}{v_{\max}} \times 100\%$$
     $$A_{\min}\,(\text{m}^2) = \frac{Q_{\text{actual}}\,(\text{m}^3\text{/h})}{60 \cdot N_{\text{online}} \cdot v_{\max}\,(\text{m/min})}, \qquad D_{\min}\,(\text{mm}) = 1000\,\sqrt{\frac{4\,A_{\min}}{\pi}}$$
  6. Computes superficial gas momentum $\rho_g v_{s,\text{m/s}}^2$ ($\text{Pa}$).
* **Returns**: `HydraulicsResult`.

---

### 2.5 Thermal Regeneration, ASME Wall & Upflow Hydraulics ([engine/regeneration.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/engine/regeneration.py))

**Module Constants**:
* `DELTA_H_WATER_KJ_KG = 4186.8` — Latent heat of desorption of water from molecular sieve zeolite pores ($1800\text{ Btu/lb} = 4186.8\text{ kJ/kg}$).
* `CP_STEEL_KJ_KGK = 0.502` — Specific heat capacity of carbon steel vessel wall ($0.12\text{ Btu/(lb}\cdot^\circ\text{F)} = 0.502\text{ kJ/(kg}\cdot\text{K)}$).
* `RHO_STEEL_KG_M3 = 7850.0` — Density of carbon steel ($\text{kg/m}^3$).
* `TRACHSEL_FACTOR = 2.50` — GPSA / Trachsel heat-transfer inefficiency multiplier ($2.5\times$) accounting for the diminishing temperature driving force between the hot regeneration gas and the vessel outlet over the heating step.

---

#### `estimate_asme_wall_thickness_mm(design_p_barg: float, vessel_id_mm: float) -> float`
* **Purpose**: Estimates the pressure-retaining cylindrical shell thickness $t_w$ ($\text{mm}$) per **ASME Boiler and Pressure Vessel Code, Section VIII, Division 1** hoop-stress formula.
* **Parameters & Design Basis**:
  * Material basis: **SA-516 Grade 70** carbon steel with maximum allowable stress $S = 138\text{ MPa} = 1380\text{ bar}$, full radiography weld joint efficiency $E = 1.0$, and internal corrosion allowance $CA = 3.0\text{ mm}$.
  * Internal radius $R_i = 0.5\,D_{i,\text{mm}}$.
* **Mathematical Formulation**:
  $$t_w\,(\text{mm}) = \max\left(10.0,\; \frac{P_{\text{design}}\,R_i}{S \cdot E - 0.6\,P_{\text{design}}} + CA\right)$$
* **Returns**: Estimated vessel shell thickness in $\text{mm}$ (rounded to $0.1\text{ mm}$).

---

#### `minimum_required_regen_temp_c(product_water_ppmv: float, sieve_type: str) -> float`
* **Purpose**: Determines the minimum recommended hot regeneration gas inlet temperature $T_{\text{regen, min}}$ ($\text{°C}$) required to reduce residual water loading on the outlet end of the bed sufficiently to meet `product_water_ppmv` during the subsequent adsorption cycle.
* **Logic**:
  * $W_{\text{out}} \le 0.10\text{ ppmv} \implies 285.0\text{ °C}$ (cryogenic LNG / NGL turboexpander service)
  * $0.10 < W_{\text{out}} \le 1.0\text{ ppmv} \implies 260.0\text{ °C}$
  * $1.0 < W_{\text{out}} \le 10.0\text{ ppmv} \implies 235.0\text{ °C}$
  * $W_{\text{out}} > 10.0\text{ ppmv} \implies 215.0\text{ °C}$
  * If `sieve_type == "3A"`, caps the recommended minimum at $260.0\text{ °C}$ to protect Type 3A potassium-exchanged crystal structure from thermal hydrothermal sintering.
* **Returns**: Minimum recommended regeneration inlet temperature in $\text{°C}$.

---

#### `evaluate_regeneration(project: ProjectData, thermo: ThermoResult, sizing: SizingResult) -> RegenResult`
* **Purpose**: Computes the regeneration time window, sub-cycle durations, ASME vessel steel mass, 4-term GPSA regeneration heat balance, heater power rating, required regeneration gas flowrate, and upward channeling check.
* **Algorithm & Equations**:
  1. **Offline Regeneration Window & Sub-Cycle Split**:
     With $N_{\text{regen}} = \max(1, N_{\text{total}} - N_{\text{online}})$ beds regenerating offline:
     $$t_{\text{regen, window}}\,(\text{hr}) = t_{\text{ads}} \times \frac{N_{\text{regen}}}{N_{\text{online}}}$$
     When `project.auto_subcycle_times` is `True`, reserves $t_{\text{depress}} = 0.25\text{ hr}$ and $t_{\text{repress}} = 0.25\text{ hr}$, and splits the remaining window into:
     $$t_{\text{heat}} = 0.60\,(t_{\text{regen, window}} - 0.50), \qquad t_{\text{cool}} = 0.40\,(t_{\text{regen, window}} - 0.50)$$
  2. **Vessel Design Pressure, Wall Thickness & Steel Mass ($M_{\text{steel}}$)**:
     $$P_{\text{design}} = \max\left(1.10\,P_{\text{feed}},\; P_{\text{feed}} + 2.0\text{ bar(g)}\right)$$
     Computes steel volume as the sum of the cylindrical shell ($L_{T-T}$) plus two $2:1$ semi-ellipsoidal heads:
     $$V_{\text{shell}} = \pi\,(D_i + t_w)\,t_w\,L_{T-T}, \qquad V_{\text{heads}} = 2 \times 1.084\,D_i^2\,t_w$$
     $$M_{\text{steel}}\,(\text{kg}) = 7850.0 \times \left(V_{\text{shell}} + V_{\text{heads}}\right)$$
  3. **Four-Term Regeneration Heat Balance (GPSA Eqs. 20-17 to 20-21)**:
     At the end of the heating step, the bed average temperature reaches approximately $27.8\text{ °C}$ ($50\text{ °F}$) below the hot regeneration gas inlet temperature $T_{\text{hot}}$:
     $$T_{\text{bed, final}} = \max\left(T_{\text{feed}} + 30.0,\; T_{\text{hot}} - 27.8\right), \qquad \Delta T_{\text{bed}} = T_{\text{bed, final}} - T_{\text{feed}}$$
     * **Term 1 — Water & Co-Adsorbate Desorption Latent Heat ($Q_w$, GPSA Eq. 20-17)**:
       $$Q_w\,(\text{kJ}) = M_{w,\text{bed}} \times 4186.8 \times \left[1 + 0.5\,(1 - f_{\text{coads}})\right]$$
     * **Term 2 — Molecular Sieve Sensible Heat ($Q_{si}$, GPSA Eq. 20-18)**:
       $$Q_{si}\,(\text{kJ}) = M_{\text{sieve, bed}} \cdot C_{p,\text{sieve}} \cdot \Delta T_{\text{bed}}$$
     * **Term 3 — Vessel Steel Shell & Heads Sensible Heat ($Q_{st}$, GPSA Eq. 20-19)**:
       $$Q_{st}\,(\text{kJ}) = M_{\text{steel}} \cdot 0.502 \cdot \Delta T_{\text{bed}}$$
     * **Term 4 — $10\%$ Ambient Heat Loss Allowance ($Q_{hl}$, GPSA Eq. 20-20)**:
       $$Q_{hl}\,(\text{kJ}) = 0.10 \times \left(Q_w + Q_{si} + Q_{st}\right)$$
     * **Total Heater Load & Duty with $2.5\times$ Trachsel Factor (GPSA Eq. 20-21)**:
       $$Q_{\text{total, heater}}\,(\text{kJ}) = 2.50 \times \left(Q_w + Q_{si} + Q_{st} + Q_{hl}\right)$$
       $$\dot{Q}_{\text{heater}}\,(\text{kW}) = \frac{Q_{\text{total, heater}}}{3600 \cdot t_{\text{heat}}}$$
  4. **Regeneration Gas Properties & Required Flowrate**:
     * When `auto_regen_pressure` is `True`, sets $P_{\text{regen}} = \text{clamp}_{[1.0,\,22.0]}(0.35\,P_{\text{feed}})$.
     * Evaluates Peng-Robinson $Z_{\text{regen}}$, density $\rho_{\text{regen}}$, viscosity $\mu_{\text{regen}}$ at $(T_{\text{hot}}, P_{\text{regen}})$, and mixture specific heat $C_{p,\text{regen}}$ at the mean temperature $T_{\text{avg}} = 0.5\,(T_{\text{hot}} + T_{\text{feed}})$.
     * Required regeneration gas mass flowrate:
       $$\dot{m}_{\text{regen}}\,(\text{kg/h}) = \frac{Q_{\text{total, heater}}}{C_{p,\text{regen}} \cdot (T_{\text{hot}} - T_{\text{feed}}) \cdot t_{\text{heat}}}$$
     * Converts $\dot{m}_{\text{regen}}$ to `Sm3/h`, `MMSCFD`, and percentage of feed gas (`regen_slipstream_pct`).
  5. **Upward Regeneration Velocity & Channeling Verification**:
     Computes actual upward velocity $v_{\text{regen}} = \frac{\dot{m}_{\text{regen}} / \rho_{\text{regen}}}{60 \cdot A_{\text{bed}}}$, evaluates $(\Delta P/L)_{\text{regen}}$ via `modified_ergun_dp_psi_per_ft()` using the same height-weighted effective Ergun constants $(B_{\text{eff}}, C_{\text{eff}})$ from `get_layered_sieves()`, and checks the GPSA minimum flow distribution threshold:
     $$\text{channeling\_check\_passed} \iff \left(\frac{\Delta P}{L}\right)_{\text{regen}} \ge 0.010\text{ psi/ft}\;\;(0.226\text{ kPa/m})$$
* **Returns**: `RegenResult`.

---

### 2.6 Engineering Design Rule Validator ([engine/validator.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/engine/validator.py))

#### `validate_design(project: ProjectData, thermo: ThermoResult, sizing: SizingResult, hydraulics: HydraulicsResult, regen: RegenResult) -> List[ValidationIssue]`
* **Purpose**: Audits the completed calculation results against **9 GPSA Chapter 20 engineering design rules** and returns a list of structured `ValidationIssue(severity, category, title, message)` alerts:
  1. **Superficial Velocity vs. $V_{\max}$**: Flags `ERROR` if `velocity_utilization_pct > 100.0%` ($D_i < D_{\min}$); flags `WARNING` if `90.0% < velocity_utilization_pct <= 100.0%`.
  2. **Total Clean-Bed Pressure Drop**: Flags `WARNING` if `total_bed_dp_bar > 0.55 bar` (`> 8.0 psi`).
  3. **Active Bed $L/D$ Aspect Ratio**: Flags `WARNING` if `ld_ratio < 1.0` (gas maldistribution risk) or `ld_ratio > 4.5` (excessive vessel height/$\Delta P$).
  4. **Carbonyl Sulfide ($\text{COS}$) Catalysis Check**: Flags `WARNING` if `y_h2s > 1e-5` and `y_co2 > 1e-4` when `sieve_type` is `"4A"` or `"5A"`, recommending Type `3A`.
  5. **Free Liquid Water Check**: Flags `ERROR` if `not project.assume_water_saturated` and `relative_saturation_pct > 100.5%`.
  6. **High Feed Temperature Check**: Flags `WARNING` if `feed_temperature_c > 50.0 °C`.
  7. **Minimum Regeneration Temperature Check**: Flags `WARNING` if `regen_inlet_temp_c < min_required_regen_temp_c`.
  8. **Upward Regeneration Channeling Check**: Flags `WARNING` if `not regen.channeling_check_passed` ($\Delta P/L < 0.010\text{ psi/ft}$).
  9. **Composition Sum Check**: Flags `INFO` if `abs(raw_total_mol_pct - 100.0) > 0.05%`.

---

## 3. Data Models & Pseudo-Component Property Estimator (`src/molsiv_designer/models/`)

### 3.1 Gas Component Model & Kesler-Lee Estimator ([models/component.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/models/component.py))

#### `class GasComponent` (Dataclass)
Represents a pure chemical species or petroleum pseudo-component with fields `id`, `name`, `formula`, `mw` ($\text{g/mol}$), `tc_k` ($\text{K}$), `pc_bar` ($\text{bar abs}$), `omega` ($-$), `cp_a_j_molk` ($\text{J/(mol}\cdot\text{K)}$ at $298.15\text{ K}$), `cp_b_j_molk2` ($\text{J/(mol}\cdot\text{K}^2)$), `family` (`"hydrocarbon" | "heavy_hc" | "sour_co2" | "sour_h2s" | "inert"`), `is_default`, `is_custom`, `source` (`"default" | "coolprop" | "catalog" | "kesler_lee" | "manual"`), and `coolprop_name` (backing CoolProp identifier, if any).

* **`cp_molar_at_t(self, t_k: float) -> float`**:
  Evaluates the linear ideal-gas molar heat capacity correlation at temperature $T_K$:
  $$C_{p,i}^{\text{ig}}(T_K) = \max\Big(20.0,\; C_{p,a,i} + C_{p,b,i} \cdot \text{clamp}_{[-150,\,600]}(T_K - 298.15)\Big)$$
* **`to_dict(self) -> Dict[str, Any]`**: Converts the dataclass to a JSON-serializable dictionary via `dataclasses.asdict()`.
* **`from_dict(cls, data: Dict[str, Any]) -> GasComponent`** *(classmethod)*: Deserializes a `GasComponent` dictionary with safe fallback defaults.

---

#### `estimate_kesler_lee_properties(mw: float, liquid_sg: float | None = None, tb_k: float | None = None) -> Dict[str, float]`
* **Purpose**: Estimates the critical temperature ($T_c$), critical pressure ($P_c$), Pitzer acentric factor ($\omega$), normal boiling point ($T_b$), and ideal-gas heat capacity ($C_p$) of a heavy hydrocarbon fraction or user-defined pseudo-component from its Molecular Weight ($MW$), liquid Specific Gravity ($SG$ at $60^\circ\text{F}/60^\circ\text{F}$), and optional Normal Boiling Point ($T_b$ in $\text{K}$) using the **Kesler-Lee (1976)** and **Whitson / Soreide** petroleum correlations.
* **Algorithm & Equations**:
  1. **Liquid Specific Gravity Fallback (Whitson Paraffin/Naphthene Correlation)**:
     If `liquid_sg` is omitted, estimates $SG = \text{clamp}_{[0.50,\,1.10]}(0.2855 + 0.095\,\ln MW)$.
  2. **Normal Boiling Point $T_b$ Estimation (Soreide / Whitson Correlation)**:
     If `tb_k` is omitted or $\le 0$, computes $T_{b,R}$ in Rankine ($T_{b,K} = T_{b,R} / 1.8$):
     $$T_{b,R} = 1928.3 - 1.695\times 10^5\,MW^{-0.03522}\,SG^{3.266}\exp\left(-4.922\times 10^{-3}\,MW - 4.7685\,SG + 3.462\times 10^{-3}\,MW\cdot SG\right)$$
  3. **Kesler-Lee (1976) Critical Temperature ($T_c$)**:
     $$T_{c,R} = 341.7 + 811.0\,SG + (0.4244 + 0.1174\,SG)\,T_{b,R} + \frac{(0.4669 - 3.2623\,SG)\times 10^5}{T_{b,R}}, \qquad T_{c,K} = \frac{T_{c,R}}{1.8}$$
  4. **Kesler-Lee (1976) Critical Pressure ($P_c$)**:
     $$\ln P_{c,\text{psia}} = 8.3634 - \frac{0.0566}{SG} - \left(0.24244 + \frac{2.2898}{SG} + \frac{0.11857}{SG^2}\right)10^{-3}T_{b,R} + \left(1.4685 + \frac{3.648}{SG} + \frac{0.47227}{SG^2}\right)10^{-7}T_{b,R}^2 - \left(0.42019 + \frac{1.6977}{SG^2}\right)10^{-10}T_{b,R}^3$$
     $$P_{c,\text{bar}} = 0.06894757\,\exp\left(\ln P_{c,\text{psia}}\right)$$
  5. **Edmister / Lee-Kesler Acentric Factor ($\omega$)**:
     With reduced boiling point $T_{br} = T_{b,K} / T_{c,K}$ and Watson characterization factor $K_W = T_{b,R}^{1/3} / SG$:
     $$\omega = \begin{cases} \frac{3}{7}\left(\frac{T_{br}}{1 - T_{br}}\right)\log_{10}\left(\frac{P_{c,\text{bar}}}{1.01325}\right) - 1.0 & \text{if } T_{br} < 0.80 \\ -7.904 + 0.1352\,K_W - 0.007465\,K_W^2 + 8.359\,T_{br} + \frac{1.408 - 0.01063\,K_W}{T_{br}} & \text{if } T_{br} \ge 0.80 \end{cases}$$
  6. **Ideal-Gas Heat Capacity Parameters**:
     $$C_{p,a} = \max(35.0,\; 1.65\,MW)\text{ J/(mol}\cdot\text{K)}, \qquad C_{p,b} = \max(0.05,\; 0.0038\,MW)\text{ J/(mol}\cdot\text{K}^2)$$
* **Returns**: Dictionary `{"tc_k", "pc_bar", "omega", "cp_a_j_molk", "cp_b_j_molk2", "tb_k", "sg"}`.

---

### 3.2 Project State & `.msiv` Serialization ([models/project.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/models/project.py))

#### `class ProjectData` (Dataclass)
Holds the entire user-configurable state of a sizing project (including `sieve_id`, `mix_particle_sizes: bool = False`, feed conditions, cycle timings, and `custom_components`).

| Method | Signature | Description |
| :--- | :--- | :--- |
| **`all_components`** | `all_components(self) -> List[GasComponent]` | Loads the 16 built-in components from `components.json` via `load_default_components()` and appends any user-added `self.custom_components` whose `id` does not collide with a built-in component. |
| **`to_dict`** | `to_dict(self) -> Dict[str, Any]` | Serializes `ProjectData` to a plain Python dictionary, recursively converting `custom_components` via `GasComponent.to_dict()`. |
| **`from_dict`** | `from_dict(cls, data: Dict[str, Any]) -> ProjectData` | Classmethod that reconstructs `ProjectData` from a parsed JSON dictionary, filtering unknown keys for forward/backward compatibility and rehydrating `GasComponent` objects. |
| **`save_to_file`** | `save_to_file(self, path: str \| Path) -> None` | Writes `self.to_dict()` as formatted (`indent=2`), UTF-8 encoded JSON to a `.msiv` or `.json` file. |
| **`load_from_file`** | `load_from_file(cls, path: str \| Path) -> ProjectData` | Classmethod that reads a `.msiv` or `.json` file from disk and returns `cls.from_dict(raw)`. |

---

### 3.3 Calculation Output Dataclasses ([models/results.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/models/results.py))

Defines six structured dataclasses (containing no mutating methods) that transport results between the engine, UI widgets, and report exporter:
* **`ThermoResult`**: 36 fields covering normalized `mole_fractions`, `mw_mix`, `sg_mix`, `tpc_k`, `ppc_bar`, `z_factor`, `z_std_iso`, `density_kg_m3`, `viscosity_cp`, `cp_molar_j_molk`, `cp_mass_kj_kgk`, 6 flowrate bases, saturated/inlet/product water in 4 units, `relative_saturation_pct`, chemical family mole fractions, and `gravity_correction_cg`.
* **`SizingResult`**: 31 fields covering water removal rates (`kg/h`, `lb/hr`, per-bed cycle load), capacity factors (`fresh_capacity_wt_frac`, `aging_factor`, `ct_temp_factor`, `css_sat_factor`, `coadsorption_factor`, `effective_capacity_wt_frac`), vessel geometry (`vessel_id_m`, `bed_area_m2`), zone dimensions and masses (`sieve_mass_ez_kg`, `ez_height_m`, `mtz_spec_factor`, `mtz_coads_factor`, `mtz_height_m`, `sieve_mass_mtz_kg`, `layer_1_8_mass_kg`, `layer_1_8_height_m`, `layer_1_16_mass_kg`, `layer_1_16_height_m`, `total_bed_height_m`, `total_sieve_per_bed_kg`, `total_sieve_all_beds_kg`, `bed_volume_per_bed_m3`), internals (`support_balls_height_m`, `freeboard_height_m`, `tangent_to_tangent_m`), and aspect ratios (`ld_ratio`, `tt_ld_ratio`).
* **`HydraulicsResult`**: 14 fields covering `superficial_velocity_m_min`, `superficial_velocity_ft_min`, `max_velocity_m_min`, `max_velocity_ft_min`, `velocity_utilization_pct`, `dp_per_m_kpa`, `dp_per_ft_psi`, `max_dp_per_m_kpa`, `total_bed_dp_bar`, `total_bed_dp_psi`, `fouled_bed_dp_bar`, `min_vessel_id_mm`, `min_vessel_id_ft`, and `momentum_rho_v2_pa`.
* **`RegenResult`**: 29 fields covering sub-cycle timing breakdown, mechanical design (`design_pressure_barg`, `wall_thickness_mm`, `vessel_steel_mass_kg`), heat duty terms (`q_water_kj`, `q_sieve_kj`, `q_steel_kj`, `q_loss_kj`, `trachsel_factor`, `q_total_heater_kj`, `heater_duty_kw`, `heater_duty_mmbtu_hr`), regeneration gas flowrates/slipstream, and upward regeneration hydraulics (`regen_velocity_m_min`, `regen_dp_per_m_kpa`, `regen_dp_per_ft_psi`, `regen_total_dp_bar`, `channeling_check_passed`).
* **`ValidationIssue`**: `severity` (`"INFO" | "WARNING" | "ERROR"`), `category`, `title`, and `message`.
* **`FullEvaluationResult`**: Top-level bundle holding `thermo`, `sizing`, `hydraulics`, `regen`, and `issues`.

---

## 4. Catalog, CoolProp & Resource Loaders (`src/molsiv_designer/data/` & `resources.py`)

### 4.1 JSON Component & Sieve Loaders ([src/molsiv_designer/data/custom_components.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/data/custom_components.py))

| Function | Signature | Description |
| :--- | :--- | :--- |
| **`load_default_components`** | `load_default_components() -> List[GasComponent]` | Reads `data/components.json` via `get_data_dir()` and parses `"default_components"` into 16 `GasComponent` instances (`CH4` through `He`) with `source="default"`. |
| **`load_catalog_components`** | `load_catalog_components() -> List[GasComponent]` | Reads `data/components.json`, parses `"catalog_components"` (9 extended species such as `n-Heptane`, `Benzene`, `Methyl Mercaptan`, `Methanol`, `SO2`), sets `is_custom=True` and `source="catalog"`, and returns them for the Custom Component Dialog. |
| **`load_sieves_catalog`** | `load_sieves_catalog() -> List[Dict[str, Any]]` | Reads `data/sieves.json` and returns all **16** molecular sieve grade dictionaries (`3A`, `4A`, `5A`, `13X` × `Bead` / `Pellet` × `1/8"` / `1/16"`). |
| **`get_sieve_by_id`** | `get_sieve_by_id(sieve_id: str) -> Dict[str, Any]` | Searches `load_sieves_catalog()` for a sieve matching `sieve_id`; falls back safely to `sieves[0]` (`4A_1_8_bead`). |
| **`find_sieve`** | `find_sieve(sieve_type: str, nominal_size: str, shape: str) -> Dict[str, Any]` | Resolves a sieve entry from `(sieve_type, nominal_size, shape)` (case-insensitive), falling back to matching `sieve_type` or `sieves[0]`. |
| **`get_layered_sieves`** | `get_layered_sieves(sieve_id: str, mix_particle_sizes: bool) -> Tuple[Dict[str, Any], Dict[str, Any]]` | Returns `(ez_sieve, mtz_sieve)`. When `mix_particle_sizes=True`, resolves the `1/8"` grade for the top EZ layer and the matching `1/16"` grade (`same sieve_type` and `shape`) for the bottom MTZ polish layer. |
| **`format_sieve_label`** | `format_sieve_label(sieve_id: str, mix_particle_sizes: bool = False) -> str` | Formats a human-readable sieve label for the 2D schematic header and datasheets (e.g., `"4A — Mixed 1/8\" + 1/16\" Beads (3.2 + 1.6 mm)"` when layered). |

### 4.2 CoolProp / PyFluids Pure-Fluid Catalog ([src/molsiv_designer/data/coolprop_catalog.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/data/coolprop_catalog.py))

Integrates **CoolProp** (`CoolProp.CoolProp`) and **PyFluids** (`pyfluids.FluidsList`) to provide **136+ pure fluids** with automated critical and ideal-gas heat capacity estimation:

| Symbol | Signature / Role | Description |
| :--- | :--- | :--- |
| **`CoolPropFluidEntry`** *(Dataclass)* | `coolprop_name`, `display_name`, `formula`, `aliases`, `category`, `family` | Catalog metadata entry for a CoolProp pure fluid (`category`: `"process"` or `"refrigerant"`). |
| **`CoolPropEstimatedProperties`** *(Dataclass)* | `coolprop_name`, `display_name`, `formula`, `mw`, `tc_k`, `pc_bar`, `omega`, `cp_a_j_molk`, `cp_b_j_molk2`, `tb_k`, `family` | Holds extracted properties; `.to_gas_component(custom_id=None)` constructs a `GasComponent` with `source="coolprop"`. |
| **`is_coolprop_available`** | `is_coolprop_available() -> bool` | Checks whether `CoolProp` and `pyfluids` can be imported at runtime. |
| **`list_coolprop_fluids`** | `list_coolprop_fluids() -> List[CoolPropFluidEntry]` | Cached (`@lru_cache`) enumerator over `FluidsList`, filtering out incompressible/brine/pseudo-pure mixtures, resolving formulas and chemical families, and sorting process fluids before refrigerants. |
| **`estimate_properties_from_coolprop`** | `estimate_properties_from_coolprop(fluid_key: str) -> CoolPropEstimatedProperties` | Queries CoolProp `PropsSI` for `M`, `Tcrit`, `Pcrit`, `acentric`, `T_reducing` / normal boiling point `T(P=1 atm, Q=0)`, and evaluates `_estimate_ideal_gas_cp()` to build `CoolPropEstimatedProperties`. |
| **`_estimate_ideal_gas_cp`** | `_estimate_ideal_gas_cp(fluid_name: str, mw_g_mol: float, tc_k: float) -> Tuple[float, float]` | Evaluates ideal-gas `Cp0mass` (or low-pressure vapor `Cpmass` fallback) at `T_low = max(T_min + 5 K, 248.15 K)` and `T_high = max(T_low + 40 K, 348.15 K)` to fit $C_{p,a}(298.15\text{ K})$ and slope $C_{p,b}$ safely even for high-melting cyclic fluids like cyclohexane. |
| **`_infer_family` / `_classify_category` / `_make_safe_id`** | Internal helpers | Infer chemical family (`sour_h2s`, `sour_co2`, `heavy_hc`, `hydrocarbon`, `inert`), UI category (`process` vs. `refrigerant`), and collision-free component IDs (e.g., `m_xylene` vs. `p_xylene`). |

### 4.3 Frozen & Development Resource Resolver ([src/molsiv_designer/resources.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/resources.py))

Provides PyInstaller (`_MEIPASS`) and source-tree path resolution so data files, Jinja2 templates, `USER_GUIDE.md`, and icons resolve identically in development and packaged executables:

| Function | Signature | Description |
| :--- | :--- | :--- |
| **`is_frozen`** | `is_frozen() -> bool` | Returns `True` when running inside a PyInstaller frozen bundle (`getattr(sys, "frozen", False)`). |
| **`get_bundle_root`** | `get_bundle_root() -> Path` | Returns `Path(sys._MEIPASS)` when frozen, or the repository root directory when running from source. |
| **`get_package_dir`** | `get_package_dir() -> Path` | Returns `get_bundle_root() / "molsiv_designer"` (frozen) or `Path(__file__).resolve().parent` (source). |
| **`get_data_dir`** | `get_data_dir() -> Path` | Returns `get_package_dir() / "data"` (`components.json`, `sieves.json`). |
| **`get_reports_dir`** | `get_reports_dir() -> Path` | Returns `get_package_dir() / "reports"` (`template.html.j2`). |
| **`get_user_guide_path`** | `get_user_guide_path() -> Path` | Returns `get_bundle_root() / "USER_GUIDE.md"` (with fallback to `Path.cwd() / "USER_GUIDE.md"`). |
| **`get_app_icon_path`** | `get_app_icon_path() -> Path` | Returns the platform-appropriate icon path (`assets/molsiv_designer.icns` on macOS, `assets/molsiv_designer.ico` on Windows/Linux). |

---

## 5. Bi-Directional Unit of Measure (UOM) Engine ([src/molsiv_designer/uom/converter.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/uom/converter.py))

### 5.1 Physical & Standard Reference Volume Constants

* `MW_WATER = 18.01528` ($\text{kg/kmol}$)
* `P_ATM_BAR = 1.01325` ($\text{bar}$), `P_ATM_PSI = 14.6959488` ($\text{psi}$), `BAR_TO_PSI = 14.5037738`
* `M_TO_FT = 3.280839895`, `MM_TO_IN = 1 / 25.4`, `MM_TO_FT = 1 / 304.8`, `KG_TO_LB = 2.20462262185`, `KW_TO_MMBTU_HR = 0.00341214163`
* **Standard Molar Volumes**:
  * **ISO Standard (`Sm³`)** at $15^\circ\text{C}\;(288.15\text{ K}),\; 1.01325\text{ bara}$:
    $$V_{m,\text{ISO}} = \frac{R\,T_{\text{ISO}}}{P_{\text{atm}}} = 23.64449\text{ Sm}^3\text{/kmol}$$
  * **Normal Standard (`Nm³`)** at $0^\circ\text{C}\;(273.15\text{ K}),\; 1.01325\text{ bara}$:
    $$V_{m,\text{Norm}} = \frac{R\,T_{\text{Norm}}}{P_{\text{atm}}} = 22.41397\text{ Nm}^3\text{/kmol}$$
  * **US Field Standard (`MMSCFD`)** at $60^\circ\text{F}\;(288.7056\text{ K}),\; 14.696\text{ psia}$ ($379.4835\text{ scf/lbmol}$):
    $$\text{KMOL\_H\_PER\_MMSCFD} = \frac{10^6\text{ scf/day}}{24\text{ h/day} \times 379.4835\text{ scf/lbmol} \times 2.2046226\text{ lbmol/kmol}} = 49.79761\;\frac{\text{kmol/h}}{\text{MMSCFD}}$$
* **Moisture Conversion Factors (relative to `1 ppmv`)**:
  * `MG_SM3_PER_PPMV` $= \frac{18.01528}{23.64449} = 0.761923\;\frac{\text{mg/Sm}^3}{\text{ppmv}}$
  * `PPMV_PER_LB_MMSCF` $= 21.06524\;\frac{\text{ppmv}}{\text{lb/MMscf}}$, `LB_MMSCF_PER_PPMV` $= 0.0474716\;\frac{\text{lb/MMscf}}{\text{ppmv}}$

### 5.2 Conversion Functions Reference

| Function | Signature | Mathematical Formula / Behavior |
| :--- | :--- | :--- |
| **`barg_to_unit`** | `barg_to_unit(p_barg: float, unit: str) -> float` | Converts canonical `bar(g)` to `"bar(g)"`, `"psig"` ($P \times 14.50377$), `"MPa(g)"` ($P \times 0.1$), `"bar(a)"` ($P + 1.01325$), or `"psia"` ($(P + 1.01325) \times 14.50377$). |
| **`unit_to_barg`** | `unit_to_barg(val: float, unit: str) -> float` | Exact inverse of `barg_to_unit()`; converts any supported pressure unit back to canonical `bar(g)`. |
| **`c_to_unit`** | `c_to_unit(t_c: float, unit: str) -> float` | Converts canonical `°C` to `"°C"`, `"°F"` ($1.8\,T_{^\circ\text{C}} + 32$), or `"K"` ($T_{^\circ\text{C}} + 273.15$). |
| **`unit_to_c`** | `unit_to_c(val: float, unit: str) -> float` | Exact inverse of `c_to_unit()`; converts `"°C"`, `"°F"`, or `"K"` back to canonical `°C`. |
| **`mm_to_unit`** | `mm_to_unit(length_mm: float, unit: str) -> float` | Converts canonical `mm` to `"mm"`, `"m"` ($L / 1000$), `"in"` ($L / 25.4$), or `"ft"` ($L / 304.8$). |
| **`unit_to_mm`** | `unit_to_mm(val: float, unit: str) -> float` | Exact inverse of `mm_to_unit()`; converts `"mm"`, `"m"`, `"in"`, or `"ft"` back to canonical `mm`. |
| **`ppmv_to_water_unit`** | `ppmv_to_water_unit(ppmv: float, unit: str, mw_mix: float = 18.0) -> float` | Converts canonical molar moisture `ppmv` to `"ppmv"`, `"mg/Sm3"` ($\text{ppmv} \times 0.761923$), `"lb/MMscf"` ($\text{ppmv} \times 0.0474716$), or weight-basis `"ppmw"` ($\text{ppmv} \times \frac{18.01528}{MW_{\text{mix}}}$). |
| **`water_unit_to_ppmv`** | `water_unit_to_ppmv(val: float, unit: str, mw_mix: float = 18.0) -> float` | Exact inverse of `ppmv_to_water_unit()`; converts any moisture unit back to canonical `ppmv`. |
| **`flow_to_kmol_h`** | `flow_to_kmol_h(flow_value: float, flow_unit: str, mw_mix: float = 18.0, z_std_iso: float = 0.998) -> float` | Converts user flowrate into canonical molar flowrate $\dot{n}$ ($\text{kmol/h}$) using real-gas standard compressibility $Z_{\text{ref}} = \text{clamp}_{[0.85,\,1.05]}(Z_{\text{std, ISO}})$:<br>• `"Sm3/h"`: $\dot{n} = \frac{Q}{23.64449 \cdot Z_{\text{ref}}}$<br>• `"Nm3/h"`: $\dot{n} = \frac{Q}{22.41397 \cdot Z_{\text{ref}}}$<br>• `"MMSCFD"`: $\dot{n} = \frac{Q \times 49.79761}{Z_{\text{ref}}}$<br>• `"kg/h"`: $\dot{n} = \frac{\dot{m}}{MW_{\text{mix}}}$<br>• `"lb/hr"`: $\dot{n} = \frac{\dot{m} / 2.2046226}{MW_{\text{mix}}}$ |
| **`kmol_h_to_flow`** | `kmol_h_to_flow(kmol_h: float, flow_unit: str, mw_mix: float = 18.0, z_std_iso: float = 0.998) -> float` | Exact inverse of `flow_to_kmol_h()`; converts canonical molar flowrate $\dot{n}$ ($\text{kmol/h}$) into any target volumetric or mass flowrate unit. |
| **`convert_flow_between_units`** | `convert_flow_between_units(flow_value: float, from_unit: str, to_unit: str, mw_mix: float = 18.0, z_std_iso: float = 0.998) -> float` | Chains `flow_to_kmol_h()` and `kmol_h_to_flow()` to convert a flowrate value losslessly between any two flow bases while preserving exact physical molar flow. |

---

## 6. Datasheet Report Renderer & PDF Exporter ([src/molsiv_designer/reports/exporter.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/reports/exporter.py))

#### `render_datasheet_html(project: ProjectData, result: FullEvaluationResult) -> str`
* **Purpose**: Renders the complete engineering **Process Sizing Datasheet** as a self-contained HTML string using the Jinja2 template [template.html.j2](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/reports/template.html.j2).
* **Execution Steps**:
  1. Loads `template.html.j2` from `get_reports_dir()` with `autoescape=True` and formats the sieve label via `format_sieve_label(project.sieve_id, project.mix_particle_sizes)`.
  2. Filters `project.all_components()` to collect all active gas species ($y_i > 10^{-6}$) with their normalized mole percentages.
  3. Computes dual-unit US Field equivalents (`feed_p_psig`, `feed_t_f`, `mass_flow_lb_h`, `vessel_id_ft`, `vessel_id_in`, `ez_height_ft`, `sieve_ez_lb`, `mtz_height_ft`, `sieve_mtz_lb`, `total_bed_ft`, `total_sieve_bed_lb`, `tt_height_ft`, `regen_p_psig`, `regen_t_f`) and renders the Jinja2 context.
* **Returns**: Complete HTML document string.

#### `export_datasheet_pdf(project: ProjectData, result: FullEvaluationResult, output_path: str | Path) -> Path`
* **Purpose**: Exports the rendered Process Sizing Datasheet to disk as either a standalone `.html` file or a high-resolution A4 `.pdf` document.
* **Execution Steps**:
  1. Calls `html = render_datasheet_html(project, result)`.
  2. If `output_path` ends with `.html` or `.htm`, writes the UTF-8 HTML string directly to disk.
  3. Otherwise, instantiates PySide6 `QPdfWriter(str(out))` configured for **A4 Portrait** page layout, `10 mm` margins, and **`300 DPI`** resolution, loads `html` into a `QTextDocument`, and prints it to the PDF writer via `doc.print_(writer)`.
* **Returns**: Resolved `Path` to the written file.

---

## 7. UI Layer & Entry Point Method Reference (`main.py` & `src/molsiv_designer/ui/`)

The tables below provide a concise explanation of every function, class, and method in the PySide6 desktop presentation layer.

### 7.1 Application Entry Point ([main.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/main.py))

| Function | Description |
| :--- | :--- |
| **`_set_windows_app_id() -> None`** | Sets `ProcessEngineeringTools.MolSivDesigner.<version>` via `SetCurrentProcessExplicitAppUserModelID` on Windows so the taskbar displays the custom application icon. |
| **`_run_smoke_test(window, pdf_out) -> int`** | Non-interactive CI verification hook (`--smoke-test`, optional `--smoke-pdf <path>`) that validates calculation output, `UserGuideDialog` chapter loading, and PDF export. |
| **`main() -> int`** | Parses CLI arguments (`--smoke-test`, `--smoke-pdf`, or a `.msiv` file path to open), creates `QApplication` with `"Fusion"` style and `get_app_icon_path()`, instantiates `MainWindow(project)`, shows it maximized, and runs `app.exec()`. |

### 7.2 Theme Engine & Form Helpers ([ui/theme.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/ui/theme.py))

| Function / Class & Method | Description |
| :--- | :--- |
| **`ThemePalette`** *(Dataclass)* | Immutable color token bundle (`LIGHT_PALETTE` and `DARK_PALETTE`) defining background, border, text, accent, and blueprint canvas hex colors. |
| **`get_palette(mode: str = "LIGHT") -> ThemePalette`** | Returns `LIGHT_PALETTE` or `DARK_PALETTE` matching `mode`. |
| **`get_app_stylesheet(mode: str = "LIGHT") -> str`** | Dynamically generates the full application Qt Style Sheet (QSS) parameterized by the active `ThemePalette`. |
| **`_WheelGuardFilter.eventFilter(obj, event) -> bool`** | Intercepts `QEvent.Type.Wheel` on spinboxes and comboboxes, ignoring wheel events unless the widget currently has active keyboard focus. |
| **`guard_wheel_scroll(widget: QWidget) -> None`** | Sets `StrongFocus` and installs `_WHEEL_GUARD` on `widget` to prevent accidental parameter changes while scrolling panels. |
| **`apply_card_shadow(widget: QWidget, mode: str) -> None`** | Attaches a theme-tuned `QGraphicsDropShadowEffect` to card frames. |
| **`strip_spinbox_buttons(spin: QAbstractSpinBox) -> None`** | Configures spinboxes for modern web-card grids, hides up/down arrow buttons via QSS subcontrols, and attaches `guard_wheel_scroll()`. |
| **`guard_combobox(combo: QComboBox, min_width: int) -> None`** | Enforces a minimum width to prevent text truncation and attaches `guard_wheel_scroll()`. |
| **`make_field_box(label_text, control_widget, parent) -> QWidget`** | Wraps an input control inside a vertical layout with a styled uppercase field label above it. |
| **`make_merged_input_unit(input_widget, unit_widget) -> QFrame`** | Embeds a spinbox and a right-hand unit badge inside a unified `#inputGroup` frame with focus and read-only border styling. |
| **`set_spin_readonly(spin: QAbstractSpinBox, readonly: bool) -> None`** | Toggles `spin.setReadOnly(readonly)` and updates the parent `#inputGroup` dynamic property (`readOnly="true"` / `"false"`) to show a dashed border when auto-calculated. |
| **`ToggleSwitch`** (`isChecked`, `setChecked`, `setText`, `text`, `set_theme`, `mousePressEvent`, `paintEvent`) | Custom iOS/Tailwind-style animated pill toggle widget emitting `toggled(bool)` and rendering with theme-adaptive `QPainter` graphics. |

### 7.3 Main Application Window ([ui/main_window.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/ui/main_window.py))

| Method | Description |
| :--- | :--- |
| **`MainWindow.__init__(self, project)`** | Initializes state (`project`, `last_result`, `theme_mode`), sizes the window, builds the split-dashboard UI, and runs the initial `recalculate()`. |
| **`_fit_to_available_screen(self)`** | Queries the primary display's `availableGeometry()` and centers the window at 96% width / 94% height (up to `1460×900`). |
| **`_build_ui(self)`** | Constructs the top SaaS navigation bar, the left input sidebar with segmented pill tabs (`QStackedWidget`), and the right `ResultsPanel` inside a horizontal `QSplitter`. |
| **`switch_input_tab(self, index: int)`** | Switches the left sidebar stack between Page 0 (`Process & Vessel Setup`) and Page 1 (`Gas Composition`) and repolishes the active tab button style. |
| **`toggle_theme(self)` / `set_theme(self, mode: str)`** | Switches between `"LIGHT"` and `"DARK"` mode and propagates the theme update to all cards, panels, the 2D schematic, and open dialogs. |
| **`open_user_guide_window(self)`** | Instantiates or raises the built-in `UserGuideDialog` documentation reader window. |
| **`recalculate(self)`** | Calls `evaluate_project(self.project)` and pushes the resulting `FullEvaluationResult` to `feed_panel`, `comp_panel`, `vessel_panel`, `results_panel`, and the quick gas summary chip. |
| **`_on_unit_system_changed(self)`** | Triggered by the navbar unit system dropdown; converts all panel inputs between `"METRIC"` and `"US_FIELD"` and triggers `recalculate()`. |
| **`_reload_all_panels(self)`** | Synchronizes all child panels and comboboxes after creating a new project or opening a `.msiv` file. |
| **`action_new_project` / `action_open_project` / `action_save_project` / `action_export_datasheet`** | File dialog handlers for resetting `ProjectData`, loading/saving `.msiv` JSON files, and exporting PDF/HTML datasheets via `export_datasheet_pdf()`. |

### 7.4 Left Input Panels & Custom Component Dialog (`ui/widgets/`)

| Class & File | Methods | Description |
| :--- | :--- | :--- |
| **`FeedPanel`**<br>([feed_panel.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/ui/widgets/feed_panel.py)) | `_build_ui`, `_style_rs_badge`, `set_theme`, `load_from_project`, `switch_unit_system`, `update_from_thermo`, `_on_saturated_toggled`, `_on_flow_unit_changed`, `_on_inlet_water_unit_changed`, `_on_product_water_unit_changed`, `_on_input_changed` | Manages project name, feed $P$ and $T$, flowrate and flow unit conversion, the `Assume Feed Gas is Water Saturated` toggle, inlet/product water specs, and the live Relative Saturation (`% Sat.`) badge. Emits `changed` on any user edit. |
| **`CompositionPanel`**<br>([composition_table.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/ui/widgets/composition_table.py)) | `_build_ui`, `set_theme`, `rebuild_table`, `_on_mol_pct_changed`, `_apply_preset`, `normalize_composition`, `_open_add_custom_component`, `_delete_custom_by_id`, `update_from_thermo` | Renders component rows with chemical family formula badges, proportional mole-% progress bars, spinboxes, 4 gas presets (`Sweet Gas`, `Sour Gas`, `Rich Gas`, `Inert N₂`), `Normalize 100%`, custom component add/remove buttons, and the sticky bottom mixture VLE summary card. |
| **`CustomComponentDialog`**<br>([custom_component_dialog.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/ui/widgets/custom_component_dialog.py)) | `_build_ui`, `_refresh_catalog_dropdown`, `_on_search_changed`, `_on_category_changed`, `_on_catalog_selected`, `_run_coolprop_estimate`, `_run_kesler_lee`, `_build_custom_id`, `_on_accept`, `get_component` | Modal dialog supporting Option A (**136+ CoolProp / PyFluids fluids** + 9 extended catalog species with live search & category filtering), Option B (**Kesler-Lee** pseudo-component estimator), and manual critical property fields to build a custom `GasComponent`. |
| **`VesselCyclePanel`**<br>([vessel_cycle_panel.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/ui/widgets/vessel_cycle_panel.py)) | `_build_ui`, `set_theme`, `_sync_sieve_selectors_from_id`, `load_from_project`, `switch_unit_system`, `update_from_results`, `_on_apply_dmin`, `_on_mix_sizes_toggled`, `_on_sieve_selector_changed`, `_on_beds_changed`, `_on_auto_toggled`, `_on_input_changed` | Manages internal diameter $D_i$, the live `% of V_max` velocity bar, one-click `⚡ Auto D_min`, the 3-dropdown sieve selector (`Grade`, `Shape`, `Particle Size`) + `Mix particle sizes (1/8" + 1/16")` checkbox, aging factor, bed counts ($N_{\text{online}} \le N_{\text{total}} - 1$), regeneration $T$ & $P$, ASME wall thickness, and heating/cooling sub-cycle durations. |

### 7.5 Right Dashboard, 2D Vessel Canvas & Dialogs (`ui/widgets/`)

| Class & File | Methods | Description |
| :--- | :--- | :--- |
| **`HeroStatCard` & `ResultsPanel`**<br>([results_panel.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/ui/widgets/results_panel.py)) | `HeroStatCard.set_theme`, `HeroStatCard.set_content`, `ResultsPanel._build_ui`, `ResultsPanel.set_theme`, `ResultsPanel.update_results`, `ResultsPanel.open_calculation_details_window` | Updates the 4 top Hero KPI cards, formats the design health status pill (`✓ ALL CHECKS PASSED` / `⚠ ADVISORY NOTE(S)` / `✕ DESIGN LIMIT EXCEEDED`) and alert banner, updates `VesselDiagramWidget`, and manages the `CalculationDetailsDialog`. |
| **`VesselDiagramWidget`**<br>([vessel_diagram.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/ui/widgets/vessel_diagram.py)) | `set_theme`, `set_data`, `mouseMoveEvent`, `leaveEvent`, `_draw_dim_line`, `_draw_support_balls_pattern`, `paintEvent`, `_draw_callout_card` | Custom `QPainter` 2D blueprint canvas drawing the cylindrical metallic vessel shell, 2:1 elliptical heads, flanged nozzles, top/bottom ceramic support ball layers, either a unified active bed (`BED`) or dual-layer `1/8"` + `1/16" (2.5 × MTZ)` zones (`EZ` + `MTZ`) when mixed particle sizes are enabled, CAD dimension lines ($L_{T-T}, L_{\text{bed}}$), 3 stream callout cards, and interactive hover tooltips. |
| **`CalculationDetailsDialog`**<br>([calculation_details_dialog.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/ui/widgets/calculation_details_dialog.py)) | `set_theme`, `_build_ui`, `_create_table`, `_populate_table`, `populate_data`, `_on_export` | Secondary window displaying 4 tabs: dual-unit step-by-step tables for (1) Adsorption Bed Sizing (including `1/8"` / `1/16"` layer breakdown when mixed), (2) Hydraulics & Ergun Equation, (3) Thermal Regeneration & Heat Duty, and (4) live HTML Process Datasheet Preview with PDF/HTML export. |
| **`UserGuideDialog` & Helpers**<br>([user_guide_dialog.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/ui/widgets/user_guide_dialog.py)) | `_convert_latex_math_to_html`, `_format_inline_markdown`, `markdown_to_styled_html`, `split_markdown_sections`, `UserGuideDialog._load_markdown_file`, `_build_ui`, `_style_chapter_list`, `set_theme`, `_on_chapter_selected`, `_render_current_section`, `_on_search_text_changed`, `_find_next_match` | Parses `USER_GUIDE.md`, converts Markdown tables, code blocks, alerts, and inline LaTeX math (`$...$`) into theme-adaptive HTML/CSS, and presents an interactive reader with a chapter navigation sidebar and full-text search. |

---

## 8. Extending the Codebase & Running the Test Suite

### 8.1 Adding a New Molecular Sieve Grade
Open [src/molsiv_designer/data/sieves.json](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/data/sieves.json) and append a new dictionary entry to the `"sieves"` array:
```json
{
  "id": "4A_custom_grade",
  "label": "4A — High-Density 1/8\" Beads (3.2 mm)",
  "sieve_type": "4A",
  "shape": "Bead",
  "nominal_size": "1/8\"",
  "particle_diameter_mm": 3.2,
  "pore_size_angstrom": 4.0,
  "bulk_density_kg_m3": 745.0,
  "fresh_capacity_wt_frac": 0.225,
  "specific_heat_kj_kgk": 0.963,
  "ergun_b": 0.0560,
  "ergun_c": 0.0000889,
  "z_ref_m": 0.518,
  "notes": "Custom high-density 4A bead."
}
```
The new grade will automatically appear in the **Molecular Sieve Grade / Shape / Size** selectors on startup.

### 8.2 Adding a New Built-In or Catalog Gas Component
Open [src/molsiv_designer/data/components.json](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/data/components.json):
* Add to `"default_components"` if the component should appear permanently in the main composition list for all projects.
* Add to `"catalog_components"` if the component should appear as a template inside the **Add Custom Gas Component** dialog.

### 8.3 Adding a New Design Validation Rule
Open [src/molsiv_designer/engine/validator.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/src/molsiv_designer/engine/validator.py) and append a `ValidationIssue` inside `validate_design()`:
```python
if regen.regen_slipstream_pct > 15.0:
    issues.append(
        ValidationIssue(
            severity="WARNING",
            category="Regeneration",
            title="High Regeneration Gas Slipstream (> 15% of Feed)",
            message=(
                f"Regeneration requires {regen.regen_slipstream_pct:.1f}% of feed gas. "
                f"Consider lengthening the adsorption cycle or heating step duration."
            ),
        )
    )
```

### 8.4 Running the Automated Test Suite
Run all unit and headless UI integration tests via `pytest`:

```powershell
.venv\Scripts\python.exe -m pytest -v
```

* **[tests/test_thermo.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/tests/test_thermo.py)**: Verifies the GPSA Fig. 20-4 Bukacek benchmark (`1000 psia`, `100 °F` sweet gas $\approx 61\text{ lb/MMscf}$), manual water override, Kesler-Lee custom component addition, sour gas water capacity increase, and `Sm3/h` $\leftrightarrow$ `Nm3/h` $\leftrightarrow$ `MMSCFD` standard reference conversions.
* **[tests/test_coolprop_components.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/tests/test_coolprop_components.py)**: Verifies CoolProp/PyFluids catalog availability (`≥ 130` pure fluids), benchmark critical/Cp estimates (`n-Heptane`, `Benzene`, `CarbonylSulfide`, `CycloHexane`), full-catalog finite-value sweep, `.msiv` persistence of `source`/`coolprop_name`, and `CustomComponentDialog` headless UI integration.
* **[tests/test_sizing_hydraulics.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/tests/test_sizing_hydraulics.py)**: Verifies Equilibrium Zone, Mass Transfer Zone, modified Ergun pressure drop, undersized vessel `ERROR` detection ($D_i < D_{\min}$), Type 3A vs. Type 4A $\text{COS}$ formation warning, product water specification sensitivity, all 16 `(grade, size, shape)` sieve combinations, and `mix_particle_sizes` layered-bed sizing (`2.5 × MTZ` `1/16"` bottom layer + height-weighted Ergun $\Delta P$).
* **[tests/test_regeneration.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/tests/test_regeneration.py)**: Verifies the 4-term regeneration heat duty balance ($Q_w, Q_{si}, Q_{st}, Q_{hl}$, and $2.5\times$ Trachsel multiplier), `.msiv` project file round-trip serialization with custom components, and HTML datasheet rendering.
* **[tests/test_ui_headless.py](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/tests/test_ui_headless.py)**: Runs offscreen PySide6 integration checks verifying `MainWindow` startup, Light/Dark theme toggling, Metric $\leftrightarrow$ US Field physical invariance, `CalculationDetailsDialog`, `UserGuideDialog`, and PDF export.

### 8.5 Packaging, Executables & CI/CD Release Pipeline
* **Local Windows Build ([packaging/build_windows.ps1](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/packaging/build_windows.ps1))**:
  Generates the application icon (`packaging/generate_icon.py`), builds the PyInstaller onedir bundle (`packaging/molsiv_designer.spec`), builds the standalone portable `.exe` (`packaging/molsiv_designer_portable.spec`), and compiles the Inno Setup 6 installer (`packaging/molsiv_designer.iss`) into `dist/installer/`:
  ```powershell
  powershell -ExecutionPolicy Bypass -File packaging\build_windows.ps1
  ```
* **GitHub Actions CI/CD ([.github/workflows/build-release.yml](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/.github/workflows/build-release.yml))**:
  Triggered on `v*` tag pushes or manual `workflow_dispatch`. Runs `pytest -q` on both `windows-latest` and `macos-15` (arm64), builds Windows (Setup `.exe` + Portable `.exe`) and macOS (ad-hoc signed `.app`, `.dmg`, and `-Portable.zip`) artifacts, smoke-tests every binary with `QT_QPA_PLATFORM=offscreen ... --smoke-test`, computes `SHA256SUMS.txt`, and publishes a GitHub Release.
