# MolSivDesigner — User Guide & Engineering Manual

**MolSivDesigner** is a desktop engineering application for sizing, rating, and verifying fixed-bed molecular sieve gas dehydration units in accordance with the **GPSA Engineering Data Book (Chapter 20 — Dehydration)**.

Every change you make to operating conditions, gas composition, vessel geometry, or cycle timing immediately recalculates the thermodynamic vapor-liquid equilibrium (VLE), equilibrium and mass-transfer zones, modified Ergun bed hydraulics, thermal regeneration heat balance, and engineering design checks in real time.

---

## Table of Contents

1. [Launching & Installing the Application](#1-launching--installing-the-application)
2. [Workspace & Navigation Overview](#2-workspace--navigation-overview)
3. [Step-by-Step Sizing Workflow](#3-step-by-step-sizing-workflow)
   - [Step 1: Feed Gas & Moisture Specification](#step-1-feed-gas--moisture-specification)
   - [Step 2: Feed Gas Composition & Custom Components](#step-2-feed-gas-composition--custom-components)
   - [Step 3: Vessel Geometry, Sieve Grade & Cycle Timing](#step-3-vessel-geometry-sieve-grade--cycle-timing)
   - [Step 4: Thermal Regeneration & Mechanical Wall Sizing](#step-4-thermal-regeneration--mechanical-wall-sizing)
4. [Reading the Results Dashboard & 2D Vessel Blueprint](#4-reading-the-results-dashboard--2d-vessel-blueprint)
5. [Inspecting Step-by-Step Equations & Datasheet Preview](#5-inspecting-step-by-step-equations--datasheet-preview)
6. [Worked Example Walkthrough (`cases/dehydration_case_1.msiv`)](#6-worked-example-walkthrough-casesdehydration_case_1msiv)
7. [Troubleshooting Guide: All 9 Design Validation Alerts](#7-troubleshooting-guide-all-9-design-validation-alerts)
8. [Saving Projects & Exporting Process Datasheets](#8-saving-projects--exporting-process-datasheets)

---

## 1. Launching & Installing the Application

### Option A: Packaged Desktop Releases (Windows & macOS)
Pre-built installers and portable bundles are available from the project's GitHub Releases (or `dist/` when built locally):
* **Windows Installer (`MolSivDesigner-<version>-Setup.exe`)**: Standard setup wizard supporting per-user or all-users installation, Start Menu / Desktop shortcuts, `.msiv` file association (double-click any `.msiv` file to open it directly), and bundled sample cases.
* **Windows Portable (`MolSivDesigner-Portable.exe`)**: Single-file standalone Windows executable requiring no installation.
* **macOS Apple Silicon (`MolSivDesigner-<version>-macOS-arm64.dmg` or `-Portable.zip`)**: Drag `MolSivDesigner.app` into `/Applications` (or run directly from the unzipped portable bundle).

### Option B: Running from Source
From the project root directory, run the application using the configured virtual environment:

```powershell
.venv\Scripts\python.exe main.py
```

You can also pass a `.msiv` project file path on the command line to open it on startup:

```powershell
.venv\Scripts\python.exe main.py cases\dehydration_case_1.msiv
```

The main window opens maximized and loads a default sweet natural gas cryogenic dehydration case (`65.0 bar(g)`, `35.0 °C`, `110,000 Sm³/h`, `0.1 ppmv` product moisture specification).

---

## 2. Workspace & Navigation Overview

The interface is organized into three primary regions:

### A. Top Navigation Bar
* **Theme Switcher (`🌙 Dark` / `☀ Light`)**: Toggles the entire application, including the 2D CAD vessel schematic and open dialogs, between high-contrast Light Mode and Dark Mode.
* **Global Unit System Switcher**: Converts all inputs, badges, schematic callouts, and KPI cards in place between:
  * **Metric Engineering (Default)**: `bar(g)`, `°C`, `Sm³/h (15°C)`, `mm`, `m`, `kg`, `mg/Sm³`, `ppmv`, `kW`.
  * **US Field Units**: `psig`, `°F`, `MMSCFD (60°F)`, `ft`, `in`, `lb`, `lb/MMscf`, `ppmv`, `MMBtu/hr`.
* **Project File Controls**:
  * **`New`**: Resets all parameters to the default baseline project.
  * **`Open`**: Loads a saved `.msiv` or `.json` project file.
  * **`Save`**: Saves the current project state (including any user-defined custom gas components) to a `.msiv` or `.json` file.
* **`📖 User Guide`**: Opens this formatted User Guide & Engineering Manual in a searchable reader window.
* **`Calculations ↗`** *(also accessible via **`View Detailed Calculations ↗`** above the schematic)*: Opens a multi-tab window containing all intermediate GPSA Chapter 20 calculation factors, equations, dual-unit tables, and a live Process Datasheet preview.
* **`Export PDF`**: Exports a formatted **Process Sizing Datasheet** as a printable A4 `.pdf` document (or standalone `.html` file).

### B. Left Input Sidebar (Segmented Tabs)
Use the pill tabs at the top of the left sidebar to switch between:
1. **`⚡ 1. Process & Vessel Setup`**: Contains the **Feed Gas & Moisture Spec** card, the **Vessel, Sieve & Regeneration** card, and a quick summary chip of the active gas mixture (`Edit Gas →`).
2. **`🧪 2. Gas Composition (16+)`**: Contains the full component mole-percentage editor, quick gas presets, normalization button, custom component creator, and live mixture property card.

### C. Right Main Dashboard
* **Top Row — 4 Hero KPI Cards**: Real-time summary of **Sieve Mass / Vessel**, **Active Bed Height ($L_{bed}$)**, **Superficial Velocity ($v_s$)**, and **Clean Bed $\Delta P$ & Regen Duty**.
* **Lower Card — Adsorber Vessel Schematic & Stream Summary**: Displays the overall design health status badge (`✓ ALL CHECKS PASSED`, `⚠ ADVISORY NOTE(S)`, or `✕ DESIGN LIMIT EXCEEDED`), active alert descriptions, and the interactive 2D CAD vessel cross-section.

---

## 3. Step-by-Step Sizing Workflow

### Step 1: Feed Gas & Moisture Specification

In the **`⚡ 1. Process & Vessel Setup`** tab, start with the top **Feed Gas & Moisture Spec** card:

| Input Field | Description & Practical Engineering Guidance |
| :--- | :--- |
| **Project / Case Name** | Descriptive tag or case title (e.g., `Train A Mole Sieve Dehydration - Summer Max`). Appears in the title block of exported PDF datasheets. |
| **Feed Pressure** | Operating pressure at the adsorber inlet (`bar(g)` or `psig`). Higher pressure reduces the saturated water vapor fraction in the feed gas and increases gas density. |
| **Feed Temperature** | Operating temperature at the adsorber inlet (`°C` or `°F`). **Best Practice:** Keep feed gas below `35–40 °C (95–104 °F)` whenever possible. Warmer feed gas holds exponentially more saturated water and lowers the sieve's equilibrium capacity factor ($C_T$). |
| **Feed Gas Flowrate** | Total unit inlet gas flowrate. You can select any of five flow bases from the dropdown: **`Sm³/h (15°C)`**, **`Nm³/h (0°C)`**, **`MMSCFD (60°F)`**, **`kg/h`**, or **`lb/hr`**. Changing the flow unit automatically converts the numerical value using the current gas mixture molecular weight ($MW$) and standard compressibility ($Z_{std}$). |
| **Assume Feed Gas is Water Saturated at Feed P & T** | **ON (Recommended Default):** Automatically calculates saturated inlet water content using the **Bukacek correlation (GPSA Eq. 20-3)**, **GPSA Fig. 20-5 Gas Gravity Correction ($C_G$)**, **Sour Gas ($\text{CO}_2 / \text{H}_2\text{S}$) Corrections (GPSA Eq. 20-4)**, and **Poynting/Fugacity VLE** for inerts.<br>**OFF (Manual Override):** Unlocks the **Inlet Water Content** box so you can enter a known undersaturated moisture level (e.g., downstream of an upstream TEG unit or cold separator). |
| **Inlet Water Content** | Displays the calculated saturated moisture (when the toggle is ON) or accepts a manual value (when OFF) in **`mg/Sm³`**, **`ppmv`**, **`lb/MMscf`**, or **`ppmw`**. Check the top-right **Relative Saturation badge** (`100.0% Sat.`): if a manual entry exceeds `100.5% Sat.`, the badge turns red to warn that free liquid water droplets are present. |
| **Product Water Spec** | Target maximum moisture content in the dry outlet gas (`mg/Sm³`, `ppmv`, `lb/MMscf`, or `ppmw`).<br>• **Cryogenic NGL / LNG / Turboexpander:** `0.1 ppmv`<br>• **Deep Refrigeration / Petrochemical:** `1.0 ppmv`<br>• **Pipeline Transmission Spec:** `~50–150 ppmv` (`4–7 lb/MMscf` / `65–112 mg/Sm³`) |

---

### Step 2: Feed Gas Composition & Custom Components

Click the **`🧪 2. Gas Composition (16+)`** tab (or click **`Edit Gas →`** at the bottom of Tab 1) to define the feed gas mixture:

1. **Quick Presets**: Click **`Sweet Gas`**, **`Sour Gas`**, **`Rich Gas`**, or **`Inert N₂`** to load a typical baseline composition in one click.
2. **Entering Component Mole Percentages**:
   * Enter mole percentages (`%`) for any of the **16 built-in components** ($\text{CH}_4$, $\text{C}_2\text{H}_6$, $\text{C}_3\text{H}_8$, $i\text{-C}_4\text{H}_{10}$, $n\text{-C}_4\text{H}_{10}$, $i\text{-C}_5\text{H}_{12}$, $n\text{-C}_5\text{H}_{12}$, $\text{C}_6^+$, $\text{N}_2$, $\text{CO}_2$, $\text{H}_2\text{S}$, $\text{H}_2$, $\text{O}_2$, $\text{Ar}$, $\text{CO}$, $\text{He}$).
   * The top-right sum badge displays the current raw total. If the sum differs from `100.00%` by more than `0.05%`, the badge turns amber and the engine automatically normalizes mole fractions during calculation. Click **`Normalize 100%`** to scale your entered inputs to exactly `100.000%`.
3. **Adding Custom Components (`+ Add Component (CoolProp / PyFluids / Kesler-Lee)`)**:
   Click the button below the component list to open the **Add Gas Component** modal dialog, which supports three methods:
   * **Option A • CoolProp / PyFluids & Extended Chemical Catalog**: Search and browse **136 pure CoolProp / PyFluids fluids** (defaulting to **Process & Gas Fluids**, with category toggles for **All CoolProp Fluids**, **Refrigerants & Specialty**, or **Built-in Catalog Only** such as `Methyl Mercaptan / CH3SH`). Selecting a fluid or clicking **`⚡ Estimate Critical Properties via CoolProp / PyFluids`** automatically retrieves $MW$, $T_c$, $P_c$, acentric factor $\omega$, ideal-gas heat capacity $C_p(25\text{ °C})$, temperature slope $dC_p/dT$, normal boiling point $T_b$, and infers the chemical family.
   * **Option B • Kesler-Lee Pseudo-Component Estimator**: For undefined condensate cuts or petroleum fractions (e.g., `C7+`, `C9+`) not listed in CoolProp / PyFluids, enter the **Molecular Weight (MW)**, **Liquid Specific Gravity (`60°F/60°F`)**, and optional **Normal Boiling Point (`°C`)**, then click **`⚡ Estimate Critical Properties via Kesler-Lee`**.
   * **Manual Entry & Chemical Family Classification**: You can manually inspect or edit any critical property and select the **Chemical Family**, which controls how the component interacts with water VLE and sieve pores:
     * *Heavy Hydrocarbon ($\text{C}_4^+$ / Aromatic / Condensate)*: Applies heavy-HC co-adsorption factors on `4A`/`5A`/`13X` sieves.
     * *Light Hydrocarbon (Paraffin / Olefin)*: Treated as sweet hydrocarbon in Bukacek water VLE.
     * *Sour Acid Gas ($\text{H}_2\text{S}$ / COS / Mercaptan-like)*: Applies $\text{H}_2\text{S}$ sour water capacity enhancement and checks for $\text{COS}$ catalysis on `4A`/`5A` sieves.
     * *Acid Gas ($\text{CO}_2$ / $\text{SO}_2$-like)*: Applies $\text{CO}_2$ water solubility enhancement and co-adsorption modifiers.
     * *Inert / Non-Hydrocarbon Gas*: Uses real-gas Poynting + fugacity VLE.
   * Custom components appear in the table with a `• CoolProp`, `• Kesler-Lee`, or `• Custom` tag and an **`✕`** button so you can remove them at any time.
4. **Sticky Mixture Summary Card**: At the bottom of the composition panel, inspect the live mixture properties: Molecular Weight ($MW$), Specific Gravity ($SG$), Peng-Robinson Compressibility ($Z$), Operating Gas Density ($\rho$), Lee-Gonzalez-Eakin Viscosity ($\mu$), and Saturated Water Content across all unit bases.

---

### Step 3: Vessel Geometry, Sieve Grade & Cycle Timing

Return to **`⚡ 1. Process & Vessel Setup`** and configure the lower **Vessel, Sieve & Regeneration** card:

#### 1. Internal Vessel Diameter ($D_i$) & Velocity Gauge
* **Internal Vessel ID ($D_i$)**: Enter the internal shell diameter in `mm` (Metric) or `ft` (US Field).
* **Velocity Utilization Bar & $D_{min}$**: Next to $D_i$, the progress bar shows the superficial gas velocity as a percentage of the GPSA maximum crushing/fluidization velocity limit ($V_{max}$, where modified Ergun $\Delta P/L = 0.333\text{ psi/ft} = 7.53\text{ kPa/m}$):
  * **Green (`≤ 90% of V_max`)**: Healthy hydraulic margin.
  * **Amber (`90% – 100% of V_max`)**: Operating near maximum velocity limit.
  * **Red (`> 100% of V_max`)**: Vessel is undersized ($D_i < D_{min}$); risks bed attrition or high pressure drop.
* **One-Click `⚡ Auto D_min` Button**: Click **`⚡ Auto D_min`** in the top-right corner of the card to automatically snap $D_i$ to the recommended minimum internal diameter rounded up to the next `50 mm` standard manufacturing increment.

#### 2. Molecular Sieve Grade, Shape, Particle Size & Bed Layering
Select your adsorbent using the three structured dropdowns and optional **Bed Layering** checkbox (**16 industrial molecular sieve grades** covering all `4 grades × 2 shapes × 2 particle sizes`):
* **Molecular Sieve Grade**: `Type 3A`, `Type 4A`, `Type 5A`, or `Type 13X`
* **Particle Shape**: `Beads` or `Pellets / Extrudates`
* **Particle Size**: `1/8" (3.2 mm)` or `1/16" (1.6 mm)`
* **Bed Layering (`Mix particle sizes (1/8" + 1/16")`)**: Check this option to design a **dual-layer composite bed** using **`1/8"` particles on top** (bulk Equilibrium Zone) and **`1/16"` particles on the bottom** (Mass Transfer Zone polish layer).
  * The bottom `1/16"` layer is sized to **`2.5 × MTZ`** (`min(total sieve per bed, 2.5 × M_MTZ)`), and the top `1/8"` layer takes the remaining sieve mass.
  * This configuration achieves the shorter Mass Transfer Zone of `1/16"` particles while keeping overall bed pressure drop significantly lower than a full `1/16"` bed. When checked, the Particle Size dropdown locks to `1/8" (3.2 mm)` as the base grade.

Use the table below to select the appropriate sieve type for your service:

| Sieve Type | Pore Size | Particle Options | Recommended Service & Engineering Notes |
| :---: | :---: | :---: | :--- |
| **Type 4A** | `4 Å` | `1/8" (3.2 mm)` Beads or Pellets<br>`1/16" (1.6 mm)` Beads or Pellets | **Standard General-Purpose Dehydration:** Highest water capacity (`21.5–22.0 wt%` fresh) for sweet natural gas with minimal $\text{H}_2\text{S}$. |
| **Type 3A** | `3 Å` | `1/8" (3.2 mm)` Beads or Pellets<br>`1/16" (1.6 mm)` Beads or Pellets | **Sour Gas ($\text{H}_2\text{S} + \text{CO}_2$) & Cracked Gas / Olefins:** The small `3 Å` pore admits $\text{H}_2\text{O}$ (`2.8 Å`) while excluding $\text{H}_2\text{S}$, $\text{CO}_2$, and hydrocarbons—**preventing Carbonyl Sulfide ($\text{COS}$) formation** ($\text{H}_2\text{S} + \text{CO}_2 \rightleftharpoons \text{COS} + \text{H}_2\text{O}$) and coking. |
| **Type 5A** | `5 Å` | `1/8" (3.2 mm)` Beads or Pellets<br>`1/16" (1.6 mm)` Beads or Pellets | **Simultaneous Dehydration & Light Acid Gas Removal:** Co-adsorbs water along with $\text{H}_2\text{S}$, $\text{CO}_2$, and methyl/ethyl mercaptans. |
| **Type 13X** | `10 Å` | `1/8" (3.2 mm)` Beads or Pellets<br>`1/16" (1.6 mm)` Beads or Pellets | **Simultaneous Dehydration & Heavy Mercaptan / Aromatics Removal:** Large `10 Å` pore (`24.0 wt%` fresh water capacity) used when heavy sulfur compounds must be co-adsorbed. |

> **Bead vs. Pellet & `1/8"` vs. `1/16"` Tip:**
> * **`1/8" (3.2 mm)`** particles have lower pressure drop per meter of bed and are the primary bulk fill for most vessels.
> * **`1/16" (1.6 mm)`** particles cut the Mass Transfer Zone ($L_{MTZ}$) height in half ($Z_{ref} = 0.259\text{ m}$ vs. $0.518\text{ m}$), which is useful in short beds or ultra-tight product specs, at the cost of roughly $2.5\times$ higher specific pressure drop ($\Delta P/L$). Enable **`Mix particle sizes (1/8" + 1/16")`** to get the best of both worlds.

#### 3. Aging Factor & Cycle Timing
* **Aging Factor ($f_{age}$)**: Accounts for hydrothermal crystalline loss and carbonaceous fouling over the multi-year service life of the bed (`Range: 0.35 – 1.00`):
  * **`0.65` (Default)**: Standard GPSA 3-to-5 year end-of-life design basis.
  * **`0.75 – 0.80`**: Clean, sweet dry-gas feed or shorter replacement interval (2–3 years).
  * **`0.55 – 0.60`**: Rich gas with heavy hydrocarbons ($\text{C}_6^+$), compressor lube oil carryover risk, or 5+ year target life.
  * **`1.00`**: Beginning-of-run (fresh sieve rating only—do not use for new vessel sizing).
* **Adsorption Time ($t_{ads}$)**: Duration (in `hours`, typically `8`, `12`, `16`, or `24 hr`) that a single bed remains online adsorbing moisture before switching to thermal regeneration.
* **Total Adsorbers ($N_{total}$) & Online Adsorbers ($N_{online}$)**:
  * The app enforces $N_{online} \le N_{total} - 1$ so that at least one vessel is always offline for regeneration.
  * Common configurations:
    * **2 Total / 1 Online (`1 Online + 1 Regen`)**: Standard configuration for small-to-medium flowrates. The offline regeneration window equals $t_{ads}$.
    * **3 Total / 2 Online (`2 Parallel Online + 1 Regen`)**: Splits feed gas across two parallel vessels (cutting per-vessel flow in half and reducing vessel diameter by $\sim 30\%$). The offline regeneration window for each bed is $t_{regen} = t_{ads} / 2$ (e.g., `16 hr` adsorption gives an `8 hr` regeneration window).
    * **4 Total / 3 Online (`3 Parallel Online + 1 Regen`)**: Used for large LNG/gas processing trains; offline regeneration window is $t_{regen} = t_{ads} / 3$.

---

### Step 4: Thermal Regeneration & Mechanical Wall Sizing

In the bottom half of the **Vessel, Sieve & Regeneration** card:

1. **Hot Regen Gas Temp**: Temperature of the hot regeneration gas entering the bed (`°C` or `°F`).
   * For **`≤ 0.1 ppmv`** cryogenic spec with `4A`/`5A`/`13X`: use **`285 – 300 °C (545 – 572 °F)`**.
   * For **`≤ 1.0 ppmv`** spec: use **`260 – 280 °C (500 – 536 °F)`**.
   * For **Type 3A** sieve: `230 – 260 °C (450 – 500 °F)` is typically recommended to prevent crystal degradation.
2. **Regen Gas Pressure & `Auto Regen Pressure` Toggle**:
   * **ON (Default):** Automatically sets regeneration pressure to $35\%$ of feed pressure (clamped between `1.0` and `22.0 bar(g)`). Regenerating at reduced pressure increases the actual volumetric velocity of the upward regeneration gas stream, preventing flow channeling across the bed without requiring excessive regeneration gas mass flow.
   * **OFF:** Allows you to specify full-pressure regeneration (e.g., `Feed P - 1.5 bar`) or a specific fuel/tail-gas header pressure.
3. **Vessel Wall Thickness & `Auto ASME Wall` Toggle**:
   * Why wall thickness matters: During thermal regeneration, the hot gas must heat not only the molecular sieve and adsorbed water, but also the steel cylindrical shell and heads ($Q_{st}$, GPSA Eq. 20-19).
   * **ON (Default):** Automatically calculates wall thickness per **ASME Section VIII Div. 1** hoop stress using `SA-516 Gr. 70` carbon steel ($S = 138\text{ MPa}$, weld efficiency $E = 1.0$, corrosion allowance $3.0\text{ mm}$) at a design pressure of $\max(1.10 \times P_{feed},\; P_{feed} + 2.0\text{ bar})$.
   * **OFF:** Enter the exact mechanical shell thickness (`mm` or `in`) from your mechanical vessel drawing.
4. **Sub-Cycle Mode (`Auto Heat/Cool Split`)**:
   * **ON (Default):** Reserves `0.25 hr` (15 min) for depressurization and `0.25 hr` (15 min) for repressurization, then splits the remaining offline regeneration window into **`60% Heating`** and **`40% Cooling`**.
   * **OFF:** Unlocks **Heating Step Duration (`hr heat`)** and **Cooling Step Duration (`hr cool`)** for manual control. Shortening the heating duration increases peak heater duty ($\text{kW}$) and regeneration gas flowrate ($\text{Sm}^3\text{/h}$).

---

## 4. Reading the Results Dashboard & 2D Vessel Blueprint

### A. The 4 Hero KPI Cards
At the top of the right-hand dashboard, four KPI cards summarize the active design:
1. **`SIEVE MASS / VESSEL`**: Total molecular sieve mass required per adsorber (`kg` or `lb`), with a subtitle showing the combined sieve charge across all vessels and the active bed volume per vessel (`m³`).
2. **`ACTIVE BED HEIGHT (L_BED)`**: Combined height of the Equilibrium Zone ($L_{EZ}$) plus Mass Transfer Zone ($L_{MTZ}$), with a subtitle displaying the active bed **$L/D$ ratio** (recommended range: `1.0 – 4.5`) and estimated vessel **Tangent-to-Tangent height ($L_{T-T}$)**.
3. **`SUPERFICIAL VELOCITY`**: Actual operating gas superficial velocity ($v_s$ in `m/min` or `ft/min`), colored **green**, **amber**, or **red** based on utilization against $V_{max}$, along with the calculated minimum vessel diameter $D_{min}$.
4. **`CLEAN BED ΔP & REGEN`**: Total clean-bed pressure drop ($\Delta P_{bed}$ in `bar` or `psi`), with a subtitle showing the required regeneration gas flowrate (`Sm³/h` or `MMSCFD`) and regeneration heater duty (`kW` or `MMBtu/h`).

### B. Interactive 2D Vessel & Bed Zone Blueprint
The lower canvas renders a proportional cross-section of a single adsorber vessel:
* **Interactive Hover Tooltips**: Move your mouse cursor over any internal layer in the vessel schematic to highlight that zone and view a tooltip with exact engineering metrics:
  * **Top Inert Ceramic Support Layer (`150 mm`)**: Protects the top of the molecular sieve bed against inlet gas jet momentum and any entrained mist.
  * **Unified Active Sieve Bed (`Mix particle sizes` OFF)**: Displays a single blue bed zone with total active height ($L_{bed}$), sieve mass, $L_{EZ} / L_{MTZ}$ breakdown, and effective water capacity ($\text{wt\%}$).
  * **Dual-Layer Composite Bed (`Mix particle sizes` ON)**: Displays **Blue `1/8" PARTICLES (TOP)`** above **Amber `1/16" PARTICLES (BOTTOM, 2.5 × MTZ)`**, with individual hover tooltips showing each layer's height and sieve mass.
  * **Bottom Inert Ceramic Support Layer (`150 mm`)**: Supports the molecular sieve above the bottom outlet support grid.
* **Left-Side CAD Dimension Lines**: Shows both the overall vessel tangent-to-tangent height ($L_{T-T}$, which includes $L_{bed} + 0.30\text{ m}$ ceramic support balls $+ \text{inlet/outlet freeboard}$) and the active sieve bed height ($L_{bed}$).
* **Right-Side Stream Callout Cards**:
  * **`▼ WET FEED GAS INLET (TOP)`**: Downflow adsorption inlet pressure, temperature, standard & mass flowrate, and inlet moisture concentration.
  * **`◆ ADSORPTION BED & WALL`**: Hourly and per-cycle water removal load, effective equilibrium capacity ($\text{wt\%}$), ASME steel wall thickness, and end-of-run fouled pressure drop ($1.40 \times \text{clean }\Delta P_{bed}$).
  * **`▼ DRY PRODUCT OUTLET / ▲ HOT REGEN INLET`**: Downflow dry product specification and counter-current (upflow) hot regeneration gas flowrate, temperature, heater duty, and slipstream percentage.

---

## 5. Inspecting Step-by-Step Equations & Datasheet Preview

Click **`Detailed Calculations ↗`** in the top navbar (or **`View Detailed Calculations ↗`** above the vessel schematic) to open the **Detailed Engineering Calculations** dialog. It contains four tabs:

1. **`1. Adsorption Bed Sizing & Factors`**: Displays side-by-side Metric Engineering and US Field values for saturated water content, water load per bed, fresh capacity ($Cap_{fresh}$), aging factor ($f_{age}$), temperature factor ($C_T$, GPSA Fig. 20-88), saturation factor ($C_{SS}$, GPSA Fig. 20-87), co-adsorption factor ($f_{coads}$), effective capacity ($Cap_{eff}$), Equilibrium Zone ($M_{EZ}, L_{EZ}$), Mass Transfer Zone ($L_{MTZ}, M_{MTZ}$, GPSA Eq. 20-16), and $L_{T-T}$. When **`Mix particle sizes (1/8" + 1/16")`** is enabled, it also reports the `1/8"` top layer and `1/16"` bottom layer (`2.5 × MTZ`) heights and masses.
2. **`2. Hydraulics & Ergun Equation`**: Shows Peng-Robinson EOS compressibility ($Z$ and $Z_{std}$), pseudocritical properties ($T_{pc}, P_{pc}$ with Wichert-Aziz sour gas adjustment), Lee-Gonzalez-Eakin viscosity ($\mu$), superficial velocity ($v_s$), maximum velocity ($v_{max}$), minimum diameter ($D_{min}$), modified Ergun specific pressure drop ($\Delta P/L$, GPSA Eq. 20-12 with height-weighted particle constants $B$ and $C$ for mixed beds), clean bed $\Delta P_{bed}$, and $1.40\times$ fouled end-of-run $\Delta P$.
3. **`3. Thermal Regeneration & Heat Duty`**: Lists the offline regeneration window breakdown, ASME vessel steel mass (cylindrical shell + two 2:1 elliptical heads), the 4 heat duty terms—water desorption heat ($Q_w$, GPSA Eq. 20-17), sieve sensible heat ($Q_{si}$, GPSA Eq. 20-18), steel sensible heat ($Q_{st}$, GPSA Eq. 20-19), and $10\%$ heat loss ($Q_{hl}$, GPSA Eq. 20-20)—total heater duty with the **$2.5\times$ Trachsel heat-transfer factor** (GPSA Eq. 20-21), required regeneration gas flowrate, and upward channeling check ($\Delta P/L \ge 0.010\text{ psi/ft}$).
4. **`4. Process Datasheet Preview`**: Renders a live preview of the printable engineering datasheet before exporting to PDF or HTML.

---

## 6. Worked Example Walkthrough (`cases/dehydration_case_1.msiv`)

The repository includes a sample project file, **[cases/dehydration_case_1.msiv](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/cases/dehydration_case_1.msiv)**, representing a **3-bed natural gas dehydration unit (`2 Online / 1 Regenerating`)** operating at `50.0 bar(g)` and `20.0 °C`.

Follow these steps to load, inspect, and verify the case:

### Step 1: Open the Project File
1. Click **`Open`** in the top navigation bar.
2. Select **[cases/dehydration_case_1.msiv](file:///c:/Users/micos/OneDrive/Documents/Projects/MolSivDesigner/cases/dehydration_case_1.msiv)** from the `cases/` directory.

### Step 2: Verify the Loaded Inputs
Once loaded, confirm the input parameters in **`⚡ 1. Process & Vessel Setup`**:
* **Unit System**: `Metric Engineering (bar(g), °C, Sm³/h, mm)`
* **Feed Pressure & Temperature**: `50.00 bar(g)` (`725.2 psig`) at `20.0 °C` (`68.0 °F`)
* **Feed Gas Flowrate**: `110,000.0 Sm³/h` (`93.42 MMSCFD` / `85,565 kg/h`)
* **Moisture Basis**: `Water Saturated` (`100.0% Sat.`) → Calculated inlet moisture = **`463.1 mg/Sm³`** (`607.8 ppmv` / `28.85 lb/MMscf`)
* **Product Water Spec**: `0.100 ppmv` (`0.0762 mg/Sm³`)
* **Internal Vessel ID ($D_i$)**: `1750 mm` (`5.74 ft`)
* **Molecular Sieve Selection**: `Type 4A` • `Beads` • `1/8" (3.2 mm)` (`Mix particle sizes` unchecked) with Aging Factor `0.65`
* **Adsorber Lineup & Cycle**: `3 Total Adsorbers`, `2 Online Adsorbers (parallel)`, `16.0 hours` adsorption time
* **Regeneration Setup**: `290 °C` hot gas inlet temperature, `Auto Regen Pressure` ON (`17.5 bar(g)`), `Auto ASME Wall` ON (`38.7 mm`), `Auto Heat/Cool Split` ON (`4.50 hr` heating / `3.00 hr` cooling out of an `8.00 hr` offline regeneration window)

### Step 3: Review the Calculated Engineering Outputs
Verify that the status badge displays **`✓ ALL CHECKS PASSED`** and compare your dashboard and **`Detailed Calculations ↗`** tables against the reference results below:

| Parameter | Metric Engineering Result | US Field Equivalent | Engineering Basis / Notes |
| :--- | :---: | :---: | :--- |
| **Gas Mixture $MW$ / $SG$ / $Z$** | `18.33 g/mol` / `Z = 0.8923` | `SG = 0.6328` | Sweet natural gas (`89.5% CH4`, `5.2% C2H6`, `0.8% CO2`) |
| **Water Removal Rate (Total Unit)** | `51.10 kg/h` | `112.66 lb/hr` | Total moisture removed across the 2 online beds |
| **Water Load per Online Bed** | `408.8 kg / cycle` | `901.3 lb / cycle` | Over `16.0 hr` adsorption (`2` parallel beds online) |
| **Effective Sieve Capacity ($Cap_{eff}$)** | `14.28 wt%` | `14.28 lb / 100 lb` | $22.0\% \times 0.65\ (f_{age}) \times 1.006\ (C_T) \times 1.00\ (C_{SS}) \times 0.993\ (f_{coads})$ |
| **Equilibrium Zone ($L_{EZ}$ & Mass)** | `1.65 m` (`2,862 kg`) | `5.42 ft` (`6,310 lb`) | Active equilibrium water adsorption zone per vessel |
| **Mass Transfer Zone ($L_{MTZ}$ & Mass)** | `0.47 m` (`822 kg`) | `1.56 ft` (`1,813 lb`) | GPSA Eq. 20-16 with $f_{spec} = 1.05$ for `0.1 ppmv` |
| **Total Active Bed Height ($L_{bed}$)** | **`2.13 m`** | **`6.98 ft`** | Active Bed $L/D = 1.22$ |
| **Sieve Mass per Vessel / All 3 Beds** | **`3,685 kg`** / **`11,054 kg`** | **`8,123 lb`** / **`24,369 lb`** | Active bed volume = `5.12 m³` per vessel |
| **Estimated Vessel Height ($L_{T-T}$)** | **`3.14 m`** | **`10.30 ft`** | Includes `0.30 m` support balls + `0.71 m` freeboard |
| **Superficial Velocity ($v_s$)** | **`6.64 m/min`** (`61.7% of V_max`) | **`21.78 ft/min`** | Minimum required diameter $D_{min} = 1374\text{ mm}$ (`4.51 ft`) |
| **Clean / Fouled Bed Pressure Drop** | **`0.064 bar`** / `0.090 bar` | **`0.93 psi`** / `1.30 psi` | Modified Ergun gradient = `3.016 kPa/m` (`0.1333 psi/ft`) |
| **Regen Heater Duty & Flowrate** | **`589.8 kW`** / **`3,879 Sm³/h`** | **`2.01 MMBtu/hr`** / **`3.29 MMSCFD`** | `3.5%` slipstream of feed gas; upward $\Delta P/L = 0.0175\text{ psi/ft}$ (PASS) |

### Step 4: Experiment with What-If Adjustments
* Click **`⚡ Auto D_min`** on the **Vessel, Sieve & Regeneration** card: watch $D_i$ snap from `1750 mm` down to `1400 mm` (just above $D_{min} = 1374\text{ mm}$), increasing the active bed $L/D$ ratio from `1.22` to `1.88` and utilizing `96.4% of V_max`.
* Switch the top navbar dropdown from **Metric Engineering** to **US Field Units**: verify that all inputs and results seamlessly convert to `psig`, `°F`, `MMSCFD`, `ft`, and `lb`.

---

## 7. Troubleshooting Guide: All 9 Design Validation Alerts

Whenever a process or mechanical parameter falls outside GPSA Chapter 20 best-practice boundaries, an alert banner appears above the 2D vessel schematic with specific corrective instructions. The table below documents all **9 automated engineering checks**:

| Alert Title & Category | Severity | Trigger Condition | Engineering Consequence | How to Fix It in MolSivDesigner |
| :--- | :---: | :--- | :--- | :--- |
| **1A. Superficial Velocity Exceeds Crushing Limit ($D_i < D_{min}$)**<br>*(Hydraulics)* | `ERROR` | $v_s > v_{max}$ (`Velocity Utilization > 100%`, where $\Delta P/L > 0.333\text{ psi/ft}$ / $7.53\text{ kPa/m}$) | Excessive downward gas momentum causes rapid sieve bead attrition, dust generation, and mechanical bed crushing. | Click **`⚡ Auto D_min`** to increase **Internal Vessel ID ($D_i$)** to at least $D_{min}$, or increase **Online Adsorbers** (e.g., from `1` to `2` parallel beds). |
| **1B. High Superficial Velocity (>90% of Maximum)**<br>*(Hydraulics)* | `WARNING` | `90% < Velocity Utilization ≤ 100%` | Leaves minimal hydraulic margin for plant flow surges or pressure drops below design. | Increase **Internal Vessel ID ($D_i$)** by `100–150 mm` (`0.3–0.5 ft`) above $D_{min}$ to operate in the `70–85%` velocity range. |
| **2. High Total Clean-Bed Pressure Drop**<br>*(Hydraulics)* | `WARNING` | Clean bed $\Delta P_{bed} > 0.55\text{ bar}$ (`> 8.0 psi`) | As sieve ages and accumulates fines ($1.40\times$ fouling factor), end-of-run $\Delta P$ may exceed `0.77 bar (11+ psi)`, increasing compression costs or risking support grid overload. | Increase **Internal Vessel ID ($D_i$)** (which lowers both velocity and bed height), switch from `1/16"` to `1/8"` sieve beads, or shorten **Adsorption Time**. |
| **3A. Low Bed L/D Ratio (< 1.0) — Maldistribution Risk**<br>*(Bed Geometry)* | `WARNING` | Active sieve bed $L_{bed} / D_i < 1.0$ | Shallow, wide beds suffer from poor gas flow distribution and channeling, leading to premature moisture breakthrough before the EZ is fully utilized. | Reduce **Internal Vessel ID ($D_i$)** (while keeping $D_i \ge D_{min}$) or increase **Adsorption Time** (e.g., from `8 hr` to `12–16 hr`) to deepen the Equilibrium Zone. |
| **3B. High Bed L/D Ratio (> 4.5)**<br>*(Bed Geometry)* | `WARNING` | Active sieve bed $L_{bed} / D_i > 4.5$ | Tall, slender beds create high total pressure drop and require expensive, tall pressure vessels. | Increase **Internal Vessel ID ($D_i$)**, shorten **Adsorption Time**, or add a parallel online adsorber (`3 Total / 2 Online`). |
| **4. COS Formation Risk with 4A/5A Sieve in $\text{H}_2\text{S} + \text{CO}_2$ Service**<br>*(Adsorbent)* | `WARNING` | Feed contains both $\text{H}_2\text{S}$ (`> 10 ppmv`) and $\text{CO}_2$ (`> 100 ppmv`) while **Type 4A** or **Type 5A** sieve is selected | `4A` and `5A` pores admit both $\text{H}_2\text{S}$ and $\text{CO}_2$ and catalytically convert them into **Carbonyl Sulfide ($\text{COS}$)** plus water ($\text{H}_2\text{S} + \text{CO}_2 \rightleftharpoons \text{COS} + \text{H}_2\text{O}$), causing product sulfur/moisture off-spec. | Change **Molecular Sieve Grade** to **Type 3A** (`1/8"` or `1/16"`, Beads or Pellets). The `3 Å` pore excludes $\text{H}_2\text{S}$ and $\text{CO}_2$, preventing $\text{COS}$ formation. |
| **5. Feed Water Content Exceeds 100% Saturation (Free Liquid Water Present)**<br>*(Thermo)* | `ERROR` | Manual inlet water content $> 100.5\%$ of calculated saturation at Feed $P, T$ | Direct contact with free liquid water droplets shatters molecular sieve beads via rapid exothermic hydration (decrepitation). | Enable **`Assume Feed Gas is Water Saturated`**, reduce manual inlet water content below saturation, or install an upstream inlet separator/coalescer. |
| **6. High Feed Gas Temperature Reduces Sieve Capacity**<br>*(Thermo)* | `WARNING` | **Feed Temperature** $> 50.0\text{ °C}$ (`> 122 °F`) | Above `50 °C`, saturated feed water content rises sharply while the sieve temperature capacity factor ($C_T$) drops significantly, requiring much larger beds. | Add or optimize an upstream feed gas cooler (plus knockout separator) to cool the inlet gas to `25–38 °C`. |
| **7. Regeneration Temperature Below Recommended Minimum for Product Spec**<br>*(Regeneration)* | `WARNING` | **Hot Regen Gas Temp** $< T_{regen, min}$ (`285 °C` for `≤ 0.1 ppmv`, `260 °C` for `≤ 1.0 ppmv`, capped at `260 °C` for Type `3A`) | Insufficient thermal regeneration leaves residual water loading on the bottom of the bed (the MTZ outlet), preventing the bed from achieving ultra-low moisture specs during the next adsorption cycle. | Increase **Hot Regen Gas Temp** to at least the recommended minimum temperature shown in the alert message. |
| **8. Low Regeneration Gas Velocity — Thermal Channeling Risk**<br>*(Regeneration)* | `WARNING` | Upward regeneration pressure gradient $\Delta P/L < 0.010\text{ psi/ft}$ (`< 0.226 kPa/m`) | At very low upward regeneration velocity, hot gas channels through paths of least resistance, leaving cold, unregenerated pockets in the bed. | Enable **`Auto Regen Pressure`** (or manually lower **Regen Gas Pressure** to increase actual gas volume), or switch off **`Auto Heat/Cool Split`** and shorten **Heating Step Duration** to boost regeneration flowrate. |
| **9. Feed Composition Automatically Normalized**<br>*(Thermo)* | `INFO` | Raw sum of entered component mole percentages differs from `100.00%` by `> 0.05%` | Informational notice only—the engine automatically normalizes mole fractions to `100.00%` for all calculations. | Open **`🧪 2. Gas Composition (16+)`** and click **`Normalize 100%`** to scale the displayed input percentages to `100.00%`. |

---

## 8. Saving Projects & Exporting Process Datasheets

### Saving and Re-Opening `.msiv` Project Files
* Click **`Save`** in the top navigation bar to store your complete project design as a `.msiv` (or `.json`) file.
* `.msiv` files are human-readable JSON documents that preserve your unit system preference, operating conditions, cycle setup, manual/auto toggle states, and all custom gas components.

### Exporting Printable PDF or HTML Process Datasheets
1. Click **`Export PDF`** in the top navigation bar (or click **`Export PDF / HTML Datasheet...`** inside the **`Detailed Calculations ↗`** dialog).
2. Choose your output format in the Save dialog:
   * **`PDF Document (*.pdf)`**: Generates a high-resolution (`300 DPI`) A4 portrait **Process Sizing Datasheet** ready for engineering review packages or client submittals.
   * **`HTML Datasheet (*.html)`**: Saves a standalone, print-styled HTML report that can be opened in any web browser.
3. Every exported datasheet includes:
   * Project title block, active unit basis, and timestamp.
   * Feed gas & moisture specification table (both Metric Engineering and US Field values).
   * Adsorbent & vessel geometry summary ($L_{EZ}$, $L_{MTZ}$, $L_{bed}$, $L_{T-T}$, sieve mass per bed and total charge).
   * Bed hydraulics & modified Ergun pressure drop verification.
   * Thermal regeneration heat balance ($Q_w, Q_{si}, Q_{st}, Q_{hl}$, $2.5\times$ Trachsel heater duty, regeneration gas flowrate, and upward channeling check).
   * Active normalized feed gas composition breakdown and design validation status summary.
