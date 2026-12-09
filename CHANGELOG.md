# Changelog

All notable changes to Sensor Analyzer are recorded here.
Format: `vMAJOR.FEATURE.FIX` (`v00.01.00`).

---

## v00.14.00 (Prompt no. 14) — 2026-12-09

### What Changed
- **Cycles tab — Collapsible day-grouped `Detected AC Cycles` accordion + compact `Time of Day` runtime card (Ideas row 29):**
  - Added pure gap-honest helper `computeCyclesByDay(sensor, res, startTs, endTs)` grouping detected AC cycles by calendar date (`YYYY-MM-DD`) and computing strictly real-reading per-day summaries: **Date**, **Cycles** count (with amber badge for any `gap-cut` or `ongoing` runs), **Total ON & ON %** (strictly of real observed minutes on that date — GAPS STAY GAPS), **Avg ON** (with compact `Min–Max`), **Avg OFF** (with compact `Min–Max`), and **Avg Room Δ** (`Temp / RH / Dew Pt` when a paired room sensor is active).
  - Replaced flat cycle rows in `#cyclesTableWrap` with clickable **Day Header** summary rows (`tr.cycle-day-header`) that expand/collapse each day's individual cycle rows in place (no duplicate second table, keeping all columns and the in-place **`View`** detail popup with Prev/Next/Close).
  - Added **`Expand all`** (`#btnCyclesExpandAll`) and **`Collapse all`** (`#btnCyclesCollapseAll`) controls in the Detected AC Cycles header; defaults **collapsed** when `>1` day is shown (instant By Day summary) and **expanded** when a single day is shown.
  - Added pure helper `computeCyclesTimeOfDay(sensor, res, startTs, endTs)` and a compact, collapsible **`Time of Day`** card (`#cyclesTodCard`, ~120–140px tall) directly above Detected AC Cycles featuring an interactive **24-hour mini bar chart** (`00–23` ON % with hover/tap readout showing hour, ON %, minutes ON, cycles, and avg run) and a slim **4-block footer** (**Overnight** `00–06`, **Morning** `06–12`, **Afternoon** `12–18`, **Evening** `18–24` with ON % and cycle count), strictly from real observed readings.
- **Stats tab — Side-by-side multi-metric columns with pinned on/off toggles (Ideas row 28):**
  - Added Sheet-first `SETTINGS.statsMetrics = ["temp", "rh", "dew", "vpd"]` (and `FALLBACK_SETTINGS.statsMetrics`, Control Sheet `statsMetrics` comma-list override, and clean Sign-Out / Reset Defaults reset).
  - Replaced the single Metric dropdown in the pinned Stats sticky bar (`#statsStickyControls`) with live toggle checkboxes (**Temp**, **RH**, **Dew Pt**, **VPD**; enforces keeping at least 1 metric checked) so metrics can be turned on/off while scrolled down.
  - Updated **`By Hour of Day (00:00 – 23:00)`**, **`By Day`**, **`Active Sensors Summary`**, and **`Overall Summary`** to render all checked metrics side-by-side (bold **Avg** with compact `Min–Max` subtext per metric, alongside Readings / Listed Gaps) inside `.table-wrap` horizontal-scroll containers (`0px` page overflow on `390×844` mobile), while preserving the visual **Range** bar on `By Hour of Day` and the detailed 4-card Overall Summary when a single metric is checked.
- Bumped displayed page version to `v00.14.00`. `apps-script/Code.gs` did **not** change (still `SENSOR SCRIPT 1`).

### What Was Tested
- `node tests/test_apps_script.js` — **PASSED** (`Code.gs` unchanged and verified).
- `python3 tests/test_sensor_analyzer.py` — **PASSED** (0 console/JS errors):
  - Verified `computeCyclesByDay` & `computeCyclesTimeOfDay` gap-honest math (observed minutes match `realObservedMin`, exact per-day Total ON / ON % / gap-cut / Avg Room Δ, exact 24-hr & 4-block ON minutes and cycle starts).
  - Verified multi-day Cycles accordion defaults **collapsed** (2 Day Headers, 0 detail rows visible), clicking a Day Header expands that day's cycles, **`Expand all`** / **`Collapse all`** work, **`1D`** single-day range defaults **expanded**, and **`View`** detail popup works identically.
  - Verified compact **`Time of Day`** card renders 24 interactive hour bars + 4 time-of-day blocks, tapping hour `08` updates the live readout, and **`Hide`/`Show`** collapses/expands cleanly.
  - Verified **Stats** defaults to all 4 metrics side-by-side in `By Hour of Day` and `By Day`, toggling checkboxes while scrolled updates columns live, single-metric mode restores the visual **Range** bar, last-metric guard prevents unchecking all metrics, and mocked Control Sheet `statsMetrics` override applies on Sign-In and resets cleanly on Sign-Out.
  - Verified `0px` page horizontal overflow on `390×844` mobile across Charts, Compare Dates, Stats, and Cycles + desktop & mobile visual screenshot inspection (made-up data only).
  - All existing GAPS STAY GAPS, stay-signed-in `sessionStorage` auth, clamped zoom/pan + `↩ Back` + timeline slider, distinct line colors + live Filters Colors pickers, sticky tab bar, docked crosshair card, Compare Dates, Running/Daily Avg, Raw lines toggle, Gaps, and mocked Drive tests remain passing.

### What Is Left
- Ready for the next prompt on `Sensor Analyzer Brain > Prompts`.

---

## v00.13.00 (Prompt no. 13) — 2026-12-09

### What Changed
- **Distinct high-contrast default line colors + on-the-fly color pickers (Ideas row 25):**
  - Added Sheet-first role colors in `SETTINGS.colors` / `FALLBACK_SETTINGS.colors` (Control Sheet overridable via `colors.dewPoint`, `colors.runningAvg`, `colors.avgLine`, `colors.sensors`):
    - Raw sensor curves: `SETTINGS.colors.sensors` (Sensor 1 `#2563eb` blue, Sensor 2 `#ea580c` orange, etc.)
    - Dew Point line & Dew Avg pill: `colors.dewPoint` (`#0891b2` teal; secondary `#db2777`, `#0d9488`, `#ca8a04` for Sensor 2+)
    - Running / Daily Avg overlay & bullseye hover dots & `Run Avg` readout text: `colors.runningAvg` (`#9333ea` purple; secondary `#059669`, `#7c3aed`, `#e11d48`)
    - Horizontal Overall Avg dashed line & left-axis value pill: `colors.avgLine` (`#d97706` amber; secondary `#4f46e5`, `#b45309`, `#be123c`)
  - Added a compact **`Colors ▾`** toggle (`#btnToggleColors`) inside the **Filters** bar opening an inline swatch tray (`#colorsTray`) with live `<input type="color">` pickers for every loaded sensor's raw line plus **Dew Pt**, **Run / Day Avg**, and **Avg line**, plus a 1-click **`Reset colors`** button (`#btnResetColors`).
  - Mirrored the same color pickers inside the **Settings** modal (`#setColorsTray`), synced live with sensor chips, curves, bullseye dots, horizontal Avg pills, and crosshair cards, and cleanly reset on **Sign Out** / **Reset Defaults**.
- **Sticky tab bar across every tab + pinned Stats `Sensor` / `Metric` controls (Ideas row 27):**
  - Integrated `#tabsBar` (`Charts | Compare Dates | Stats | Gaps | Cycles`) as a slim top row inside the active sticky bar (`#rangeControls` on Charts/Stats/Gaps/Cycles; automatically reparented into `#compareStickyBar` on Compare Dates) so switching tabs stays frozen and 1-tap clickable while scrolled down on desktop and mobile.
  - Moved the Stats tab's **`Sensor`** (`#statsSensor`) and **`Metric`** (`#statsMetric`) dropdowns into `#statsStickyControls` inside sticky `#rangeControls` (visible on Stats tab only) so changing sensor or metric stays pinned while scrolling `By Hour of Day` and `By Day` tables.
- Bumped displayed page version to `v00.13.00`. `apps-script/Code.gs` did **not** change (still `SENSOR SCRIPT 1`).

### What Was Tested
- `node tests/test_apps_script.js` — **PASSED** (`Code.gs` unchanged and verified).
- `python3 tests/test_sensor_analyzer.py` — **PASSED** (0 console/JS errors):
  - Verified 4 distinct default role colors on `#canvasTemp` (Raw `#2563eb`, Dew Point `#0891b2`, Running Avg `#9333ea`, Horizontal Avg `#d97706`) and matching bullseye hover dot color.
  - Verified inline **Filters > `Colors`** tray opens, live color picker edits immediately update Running Avg, Horizontal Avg, and Dew Point colors on charts, and **`Reset colors`** restores defaults.
  - Verified mocked Control Sheet overrides (`colors.dewPoint`, `colors.runningAvg`, `colors.avgLine`) apply on Sign-In and cleanly reset to defaults on Sign-Out.
  - Verified sticky `#tabsBar` stays pinned and clickable at the top while scrolling on Charts, Compare Dates, Stats, and Cycles (desktop `1280×900` & mobile `390×844`), and Stats `Sensor` & `Metric` stay pinned and interactive while scrolled down, with `0px` mobile horizontal overflow and docked crosshair card bounds (`cardTop >= chartCardTop` & `cardBottom <= canvasTopGridClientY`).
  - Visually inspected desktop & mobile screenshots (made-up synthetic data only).
  - All existing GAPS STAY GAPS, stay-signed-in `sessionStorage` auth, clamped zoom/pan + `↩ Back` + timeline slider, frozen Charts & Cycles KPI strips, Compare Dates, Running/Daily Avg, Raw lines toggle, Gaps, Vent Cycles v2, and mocked Drive tests remain passing.

### What Is Left
- Ready for the next prompt on `Sensor Analyzer Brain > Prompts`.

---

## v00.12.00 (Prompt no. 12) — 2026-12-07

### What Changed
- **Crosshair readout card docked strictly ABOVE the chart grid (0px plot overlap, stays inside `.chart-card`):**
  - Replaced the in-plot `v00.11.00` vertical card (which sat over the middle of the graph on phones) with a compact `pointer-events: none` stacked readout card docked strictly above the top gridline (`bottom = topGridY - 3px`, `0px` overlap with the plot area and `0px` layout shift), using a tight 2×2 metric grid for 3–4 metrics so it stays compact (`~50–67px` tall) and never protrudes above `.chart-card` or under the sticky bar.
  - Visually hides the redundant gray `.readout-bar` on the hovered chart while keeping DOM text accessible and height fixed, connects cleanly down to the vertical crosshair line with a crisp stem, clamps horizontally inside plot bounds on desktop and `390×844` mobile, and honors red **`No reading (gap)`** inside gaps.
- **Crosshair bullseye dot + exact Running Avg / Daily Avg value on hover:**
  - When **`Running avg`** is enabled (Cumulative or Day-by-day), hovering draws a distinct bullseye ring/dot right where the vertical crosshair intersects each Running Avg / Daily Avg line (strictly skipping inside missing-minute gaps — GAPS STAY GAPS).
  - Displays exact **`Run Avg ...`** or **`Day Avg ...`** values directly inside the docked crosshair card and readout bar (promoting them to the primary readout when **`Raw lines`** is unchecked).
- **`Raw lines` toggle + 1-tap Cumulative/Day-by-day switcher in Filters + filter-aware crosshair metrics:**
  - Added Sheet-first `SETTINGS.showRawLines = true` (with `FALLBACK_SETTINGS`, Control Sheet `showRawLines` override, Settings modal checkbox `#setShowRawLines`, and Filters bar checkbox `#chkRawLines`) so raw noisy curves can be hidden to inspect Running/Daily Avg + horizontal Avg lines cleanly.
  - Added a compact inline mode dropdown (`#selRunningAvgMode`: **Cumulative** / **Day-by-day**) right beside **`Running avg`** in the **Filters** bar, two-way synced with the **Settings** modal dropdown.
  - Filtered unified crosshair readout metrics against active **Filters** checkboxes (`Temp`, `Dew Pt`, `RH`, `VPD`) so unchecking a chart/metric automatically omits it from the crosshair card.
- Bumped displayed page version to `v00.12.00`. `apps-script/Code.gs` did **not** change (still `SENSOR SCRIPT 1`).

### What Was Tested
- `node tests/test_apps_script.js` — **PASSED** (`Code.gs` unchanged and verified).
- `python3 tests/test_sensor_analyzer.py` — **PASSED** (0 console/JS errors):
  - Verified docked crosshair card satisfies `cardBottom <= canvasTopGridClientY` (0px plot overlap) AND `cardTop >= chartCardTop` (never protrudes above `.chart-card` / under sticky bar) and clamps horizontally on both desktop (`1280×900`) and mobile (`390×844`).
  - Verified hovering with **`Running avg`** ON renders bullseye hover dots ONLY on real readings (skipped inside Alpha's gap) and shows exact `Run Avg` / `Day Avg` values in the docked card and readout bar.
  - Verified unchecking **`Raw lines`** hides raw lines while keeping Running/Daily Avg curves and hover dots visible, plus mocked Control Sheet `showRawLines = false` override and Sign-Out reset.
  - Verified 1-tap `#selRunningAvgMode` switcher toggles Cumulative ↔ Day-by-day cleanly without opening Settings, unchecking VPD/Dew Pt in Filters removes them from the unified crosshair card, `0px` mobile horizontal overflow, plus desktop & mobile visual screenshot inspection.
  - All existing GAPS STAY GAPS, stay-signed-in `sessionStorage` auth, clamped zoom/pan + `↩ Back` + timeline slider, frozen Charts & Cycles KPI strips, Compare Dates, Avg lines, Dew Point comfort band, Stats, Gaps, Vent Cycles v2, and mocked Drive tests remain passing.

### What Is Left
- Ready for the next prompt on `Sensor Analyzer Brain > Prompts`.

---

## v00.11.00 (Prompt no. 11) — 2026-12-07

### What Changed
- **Toggleable Cumulative / Running Average overlay (`Charts` mode):**
  - Added Sheet-first `SETTINGS.runningAvg` (`enabled: false`, `mode: "cumulative"`, `dash: [6, 2, 2, 2]`, `lineWidth: 2`, `alpha: 0.92`) to `SETTINGS` and `FALLBACK_SETTINGS` with Control Sheet `Settings` override support (`runningAvg.enabled`, `runningAvg.mode`).
  - Added a **`Running avg`** checkbox (`#chkRunningAvg`) in the **Filters** bar plus a checkbox (`#setShowRunningAvg`) and **Running Average Mode** selector (`#setRunningAvgMode`: **Cumulative (window-to-date)** vs **Day-by-day average**) inside the **Settings** modal.
  - Added pure helper `computeRunningAvgSegments(ts, vals, xMin, xMax, breakMs, mode)` rendering on Temp (plus Dew Point when enabled), RH, and VPD:
    - **`cumulative`** mode draws a distinct dash-dot curve (with crisp white halo) tracking the exact evolving mean of all real readings in `[xMin, t]`, recalculating live on every zoom/pan/range change.
    - **`daily`** mode draws each calendar day's exact mean strictly over real readings inside `[xMin, xMax]` as clean horizontal daily steps with end-cap ticks.
    - **GAPS STAY GAPS:** missing minutes are never filled or weighted, and plotted running-average lines cleanly break across any gap > `breakMs` (and across midnight in daily mode).
- **Compact vertical stacked crosshair readout card (`Charts` mode):**
  - Added Sheet-first `SETTINGS.crosshairPill.layout = "vertical"` (default; Control Sheet overridable via `crosshairPill.layout` and switchable between **Compact vertical card beside crosshair** and **Horizontal pill above chart** via `#setPillLayout` in **Settings**).
  - Anchors a sleek semi-opaque vertical card right beside the vertical crosshair line on the hovered chart: timestamp header (`YYYY-MM-DD HH:MM`) on top + cleanly aligned stacked rows below for each selected metric in `SETTINGS.crosshairPill.metrics` order (default: `Temp`, `Dew Pt`, `RH`, `VPD`), color-coded cleanly and showing honest red **`No reading (gap)`** whenever a reading is missing.
  - Smart edge positioning automatically flips from right to left of the crosshair line near the right edge and clamps strictly inside the plot bounds on both desktop and `390×844` mobile; non-hovered charts stay clean with slim synced value-only horizontal pills.
- Bumped displayed page version to `v00.11.00`. `apps-script/Code.gs` did **not** change (still `SENSOR SCRIPT 1`).

### What Was Tested
- `node tests/test_apps_script.js` — **PASSED** (`Code.gs` unchanged and verified).
- `python3 tests/test_sensor_analyzer.py` — **PASSED** (0 console/JS errors):
  - Verified toggling **`Running avg`** ON renders cumulative running-average curves on Temp (+ Dew Point), RH, and VPD, matches exact real-reading slice averages, recalculates live when zooming into a sub-range, and strictly breaks across gaps (never bridging a gap).
  - Verified switching to **`daily`** mode computes exact per-calendar-day averages and breaks cleanly across midnight and gaps.
  - Verified compact vertical stacked crosshair card renders timestamp header + aligned `Temp` / `Dew Pt` / `RH` / `VPD` rows in configured order, respects Settings modal metric reorder/uncheck and `per-chart` mode, flips automatically from right to left near the right edge, clamps cleanly inside plot bounds on desktop (`1280×900`) and mobile (`390×844`), shows red `"No reading (gap)"` inside gaps, and still supports switching back to `"horizontal"` layout.
  - Verified mocked Control Sheet overrides (`runningAvg.enabled`, `runningAvg.mode`, `crosshairPill.layout`) apply on sign-in and reset cleanly to defaults on Sign Out, plus `0px` mobile horizontal overflow and visual desktop/mobile screenshot inspection.
  - All existing GAPS STAY GAPS, stay-signed-in `sessionStorage` auth, clamped zoom/pan + `↩ Back` + timeline slider, frozen Charts & Cycles KPI strips, Compare Dates, Avg lines, Dew Point comfort band, Stats, Gaps, Vent Cycles v2, and mocked Drive tests remain passing.

### What Is Left
- Ready for the next prompt on `Sensor Analyzer Brain > Prompts`.

---

## v00.10.00 (Prompt no. 10) — 2026-12-07

### What Changed
- **Frozen Cycle KPI strip inside sticky `#rangeControls` on the `Cycles` tab:**
  - Moved `#cyclesKpiGrid` into `#cyclesSummarySection` directly inside the sticky `#rangeControls` bar (removing the scrolling duplicate in `#viewCycles`) using ultra-compact inline `.kpi-inline-top` chips (4-col desktop × 2 rows, 2-col mobile) so all 8 Cycle KPIs stay pinned at the top while scrolling down the Detected AC Cycles table.
  - Enabled the existing **`Summary ▴/▾`** button (`#btnToggleSummary`) on both `Charts` and `Cycles` tabs, honoring Sheet-first `SETTINGS.layout.summaryCollapsed`.
- **Unified sliding crosshair pill (Temp / Dew Pt / RH / VPD — selectable & orderable):**
  - Added Sheet-first `SETTINGS.crosshairPill` (`mode: "all"`, `metrics: ["temp", "dew", "rh", "vpd"]`) to `SETTINGS` and `FALLBACK_SETTINGS` with Control Sheet `Settings` override support (`crosshairPill.mode`, `crosshairPill.metrics`).
  - In default **`Unified ("all")`** mode, hovering any chart displays the timestamp + all selected metrics in your chosen order on the hovered chart's sliding pill (honoring real readings & red `"No reading (gap)"` per sensor), while non-hovered charts display a slim synced value-only pill without repeating the timestamp.
  - In **`Per-chart`** mode, each chart shows timestamp + its own metric(s), always including **Dew Point** right alongside **Temp** on the Temperature chart whenever Dew Point is enabled.
  - Progressive compact fallback on narrow `390×844` phones keeps the pill cleanly clamped inside plot bounds and strictly above the plot grid (`y + height <= 25`).
  - Added **`Sliding Crosshair Pill Mode (Charts)`** dropdown (`#setPillMode`) and **`Unified Crosshair Pill Metrics & Order`** checklist with **`↑`/`↓`** reorder buttons (`#setPillMetricsList`) inside the **Settings** modal.
- **Tightened vertical spacing between charts:**
  - Reduced `.charts-stack` gap (`10px -> 6px`), `.chart-card` padding (`7px 10px 5px`), `.chart-header` margin (`3px`), `.readout-bar` padding/height (`min-height: 22px`), and `.canvas-wrap` height (`248px -> 228px` desktop, `218px -> 200px` mobile) so more charts fit on screen at once on both `Charts` and `Compare Dates`.
- Bumped displayed page version to `v00.10.00`. `apps-script/Code.gs` did **not** change (still `SENSOR SCRIPT 1`).

### What Was Tested
- `node tests/test_apps_script.js` — **PASSED** (`Code.gs` unchanged and verified).
- `python3 tests/test_sensor_analyzer.py` — **PASSED** (0 console/JS errors):
  - Verified unified sliding crosshair pill shows `Temp`, `Dew`, `RH`, and `VPD` in configured order + honest `"No reading (gap)"` on hovered chart while non-hovered charts render slim `"value-only"` synced pills without repeating timestamps.
  - Verified Settings modal pill metric reordering (`↑`/`↓`), unchecking `VPD`, switching to `"per-chart"` mode (Temp chart still showing Dew Point alongside Temp, RH chart showing timestamp + RH), and restoring defaults.
  - Verified mocked Control Sheet overrides `crosshairPill.mode = "per-chart"` and `crosshairPill.metrics = "dew,temp,rh"` apply on sign-in and reset cleanly to defaults on Sign Out.
  - Verified frozen Cycles KPI strip lives inside sticky `#rangeControls`, toggles via **`Summary`**, stays strictly pinned on scroll on both desktop (`1280×900`) and mobile (`390×844`) with `0px` horizontal overflow, plus visual desktop & mobile screenshot inspection.
  - All existing GAPS STAY GAPS, stay-signed-in `sessionStorage` auth, clamped zoom/pan + `↩ Back` + timeline slider, Compare Dates, Avg lines, Dew Point comfort band, Stats, Gaps, Vent Cycles v2, and mocked Drive tests remain passing.

### What Is Left
- Ready for the next prompt on `Sensor Analyzer Brain > Prompts`.

---

## v00.09.00 (Prompt no. 9) — 2026-12-06

### What Changed
- **Fixed multi-day OFF stretches dropped by small gaps + added Total ON / Total OFF / Total Observed (%) KPIs:**
  - Updated `detectVentCycles()` so OFF periods between consecutive cycles compute strictly real observed OFF minutes (summing contiguous non-gap reading intervals only, never counting missing minutes as OFF time) even when a gap occurred inside the OFF stretch or ended the prior cycle.
  - Multi-day idle stretches with small gaps are now preserved in **OFF Avg/Min/Max** and the table, honestly annotated with a subtle amber **`(incl. Xm gap)`** badge whenever missing minutes fell inside that OFF stretch (strictly respecting GAPS STAY GAPS).
  - Upgraded the Cycles KPI strip (4-column desktop / 2-column mobile) to show **Cycles**, **Frequency (`/hr` & `/day`)**, **ON Duration (Avg + Min/Max)**, **OFF Duration (Avg + Min/Max + gap note)**, **Total ON (time + ON %)**, **Total OFF (time + OFF %)**, **Total Observed (real time, excl. gaps)**, and **Avg Room Impact / Cycle**.
- **Paired Room Sensor impact per cycle (`Room Start` & `ΔTemp / ΔRH / ΔDew Pt`):**
  - Added Sheet-first `SETTINGS.ventCycles.compareSensor` (default `""` = auto-pick first non-vent room sensor; Control Sheet overridable) and a **`Compare Room Sensor`** dropdown (`#cyclesCompareSensor`, with `"None"` option) right next to the Vent Sensor selector on the `Cycles` tab.
  - Added strict real-reading snapshot lookup (`lookupRoomSnapshotAt`, within ±1 min of exact Start/Stop timestamps, never interpolating across gaps; missing reading displays `"—"`).
  - Added **`Room Start`** (Temp / RH / Dew Pt) and **`Room Δ (T / RH / Dew)`** columns to the Detected AC Cycles table when a room sensor is selected, plus the **`Avg Room Impact`** KPI tile across complete cycles with real room data (respecting °F / °C toggle).
- **Replaced tab-jumping `View` with an in-place Cycle Detail popup modal (`#cycleDetailModal`):**
  - Clicking **`View`** on any cycle row now opens a Cycle Detail modal directly over the Cycles table without switching to Charts or losing scroll position.
  - Shows `Cycle #N of M` + Status pill, **`◀ Prev`** / **`Next ▶`** cycle navigation, **`✕ Close`** (plus `Esc` and backdrop click), a focused ±15 min Vent Temp mini-chart (shaded ON band + Start/Stop/Gap-cutoff dots + synchronized hover readout), a synchronized Room Temp & Dew Point mini-chart over the exact same clock window when a paired room sensor is selected, and a full cycle + paired room stats grid.
- Bumped displayed page version to `v00.09.00`. `apps-script/Code.gs` did **not** change (still `SENSOR SCRIPT 1`).

### What Was Tested
- `node tests/test_apps_script.js` — **PASSED** (`Code.gs` unchanged and verified).
- `python3 tests/test_sensor_analyzer.py` — **PASSED** (0 console/JS errors):
  - Generated synthetic multi-day vent + paired room sensor CSVs (`Test Supply Vent_export_202601040800.csv` & `Test Living Room_export_202601040800.csv`) in a temporary directory containing 4 complete cycles (`12m`, `15m`, `10m`, `12m`), 1 mid-cycle 20m gap (`8m` pre-gap), a 44.7-hour multi-day OFF stretch containing a 15m gap (`2645` real OFF min with `35m` total missing gap annotated `(incl. 35m gap)`), and a room sensor gap across Cycle 3.
  - Verified multi-day OFF stretch preservation in Max OFF & table, `Total ON + Total OFF == Total Observed` (`2.0% + 98.0% = 100.0%`), exact paired Room Start & `ΔTemp / ΔRH / ΔDew Pt` (`-2.0°F` / `-4.0% RH` avg across Cycles 1, 2, 5), `"—"` on Cycle 3 where room readings are missing, in-place Cycle Detail modal (`View`, scroll preserved, `Next ▶` / `◀ Prev`, `Esc` / `✕ Close`, `"None"` hiding room columns & mini-chart), Control Sheet `ventCycles.compareSensor` override + Sign-Out reset, and `0px` horizontal overflow on `390×844` mobile for both the Cycles tab and open Cycle Detail modal + visual desktop & mobile screenshot inspection.
  - All existing GAPS STAY GAPS, stay-signed-in `sessionStorage` auth, clamped zoom/pan + `↩ Back` + timeline slider, frozen Summary strip, Compare Dates sticky bar & 4-chart `"All"`, Avg lines, Dew Point comfort band, Stats, Gaps, and mocked Drive tests remain passing.

### What Is Left
- Ready for the next prompt on `Sensor Analyzer Brain > Prompts`.

---

## v00.08.00 (Prompt no. 8) — 2026-12-06

### What Changed
- **Vent / Runtime sensor tagging (Sheet-first) & room-stats protection:**
  - Added `SETTINGS.ventCycles` (`ventSensors`, `autoDetectNamePattern: "vent"`, `startDropPerMinF: 1.5`, `startDrop2MinF: 2.5`, `stopReboundF: 1.0`, `minCycleMinutes: 2`) to `SETTINGS` and `FALLBACK_SETTINGS` with full Control Sheet `Settings` override support (`ventCycles.ventSensors`, `ventCycles.startDropPerMinF`, etc.).
  - Sensors whose names contain `"vent"` (case-insensitive) auto-detect as Vent / Runtime sensors when no explicit list is set; any sensor can be tagged or untagged in **Settings** (`#setVentSensorsList`) or directly on the **Cycles** tab (`Tag as Vent sensor`).
  - Vent-tagged sensors display a subtle **`Vent`** pill on their sensor chip and are excluded from the default Charts frozen Summary KPI averages whenever any non-vent room sensor is active, while remaining fully plottable on Charts.
- **Rate-of-change AC cycle detection engine (`detectVentCycles` — strictly GAPS STAY GAPS):**
  - Evaluates strictly consecutive real readings in °F internally (never interpolates across missing minutes; produces identical cycle results in °F and °C display modes).
  - Marks **AC START** on a sharp 1-min drop (`≤ -1.5°F/min`) or 2-min cumulative drop while falling (`≤ -2.5°F`), tracks the cold trough + last cold plateau minute (with `±0.15°F` tolerance for Govee jitter), and confirms **AC STOP** on rebound (`≥ +1.0°F` above trough) pinned cleanly to the exact last cold minute right before warming; discards micro-blips shorter than `minCycleMinutes`.
  - Any missing-minute gap while ON immediately closes and flags that cycle as **`Gap-interrupted`** (excluded from clean Avg/Min/Max ON durations, listed transparently in the cycle table). OFF durations omit intervals spanning a gap, and **Duty Cycle %** is computed strictly over real observed reading minutes (excluding gap time).
- **New `Cycles` mode tab (`Charts | Compare Dates | Stats | Gaps | Cycles`):**
  - Shares the frozen sticky range bar (presets, `◀`/`▶` pan, `↩ Back`, horizontal timeline slider).
  - Includes Vent sensor picker, `Tag as Vent sensor` toggle, live threshold tuner inputs (`Start drop`, `2-min drop`, `Stop rebound`, `Min run`), 6 compact KPI tiles (`Cycles`, `Frequency /hr & /day`, `ON Duration Avg/Min/Max`, `OFF Duration Avg/Min/Max`, `Total ON Time`, `Duty Cycle % excl. gaps`), verification Canvas chart (`#canvasCycles`) with shaded ON bands (blue for Complete/Ongoing, amber for Gap-interrupted), Start (green) / Stop (red) / Gap-cutoff (amber) markers, drag-zoom, and a cycle-by-cycle log table with `Status` pills and 1-tap **`View`** jump to Charts.
  - Polished mobile tabs bar so all 5 tabs fit cleanly on a `390px` phone screen with `0px` horizontal overflow.
- Bumped displayed page version to `v00.08.00`. `apps-script/Code.gs` did **not** change (still `SENSOR SCRIPT 1`).

### What Was Tested
- `node tests/test_apps_script.js` — **PASSED** (`Code.gs` unchanged and verified).
- `python3 tests/test_sensor_analyzer.py` — **PASSED** (0 console/JS errors):
  - Generated synthetic sawtooth supply vent CSV (`Test Supply Vent_export_202601021200.csv`) in a temporary directory with 3 known complete AC cycles (`12m`, `15m` via 2-min drop + `±0.1°F` jitter + gradual rebound, `10m`), known OFF times (`20m`, `25m`, `48m`), and 1 mid-cycle 20-minute gap (`8m` pre-gap).
  - Verified Vent auto-detection + `Vent` pill, room-stats protection (Charts Summary KPI keeps room sensor avg even when vent sensor loads first), exact cycle counts (`3` complete + `1` `Gap-interrupted`), exact ON/OFF durations, Duty Cycle % strictly excluding the 20-min gap (`45 / 219 = 20.5%`), identical cycle counts in °C mode, live threshold tuner recalculation, Settings modal untag/re-tag, 1-tap `View` jump to Charts, Control Sheet `ventCycles` overrides + Sign-Out reset, and `0px` horizontal overflow on `390×844` mobile with visual desktop & mobile screenshot inspection.
  - All existing GAPS STAY GAPS, stay-signed-in `sessionStorage` auth, clamped zoom/pan + `↩ Back` + timeline slider, frozen Summary strip, Compare Dates sticky bar & 4-chart `"All"`, Avg lines, Dew Point comfort band, Stats, Gaps, and mocked Drive tests remain passing.

### What Is Left
- Ready for the next prompt on `Sensor Analyzer Brain > Prompts`.

---

## v00.07.00 (Prompt no. 7) — 2026-12-06

### What Changed
- **Stay signed in across page refreshes / version updates (zero `Code.gs` change; readings stay 100% RAM-only):**
  - Caches **only** the short-lived Google Sign-In ID token (~1 hr) in `sessionStorage` (`sensor_analyzer_id_token`; never `localStorage`, and never any sensor readings).
  - On page load, if an unexpired ID token exists in `sessionStorage`, automatically restores the Drive session without forcing a re-click. If expired or rejected by `Code.gs` (`ACCESS_DENIED`, `TOKEN_EXPIRED`, `UNAUTHORIZED`), clears `sessionStorage` cleanly and shows Sign-In.
  - Enabled Google Identity Services `auto_select: true` (One Tap) when not explicitly signed out so reloads after expiry can silently re-authenticate when signed into Chrome. Clicking **Sign Out** clears `sessionStorage`, calls `google.accounts.id.disableAutoSelect()`, and wipes RAM.
  - Updated `NOTES.md` Section 8 to document the RAM-only readings rule alongside short-lived `sessionStorage` auth token caching.
- **Clamped zoom/pan + Undo zoom + smooth horizontal timeline pan slider (Charts mode):**
  - Strictly clamps all presets, `◀`/`▶` pan, `＋`/`－` zoom, highlight drag-zoom, custom `Apply`, Gaps `View` jump, and slider moves inside real loaded data bounds `[dataMin, dataMax]` so charts never drift into empty days past the data (disabling `◀`/`▶` at edges).
  - Added a zoom history stack (`state.zoomHistory`) and compact **`↩ Back`** (`SETTINGS.text.btnZoomBack`) button in the sticky bar so every zoom step can be undone in 1 tap (`All` resets to `[dataMin, dataMax]` and clears history).
  - Added a slim horizontal timeline scrubber / pan slider (`#timelineSlider`) inside the sticky bar (shown in Charts whenever zoomed narrower than full data span) to slide the zoomed window smoothly left/right across `[dataMin, dataMax]` while keeping window width constant.
- **Ultra-compact frozen inline Summary strip inside `#rangeControls`:**
  - Replaced the 4 tall scrolling Summary KPI cards with a single ultra-compact frozen inline 4-chip strip inside `#rangeControls` (1 slim row on desktop, 2 tight rows on phone), keeping Temp, RH, Dew Pt, and VPD `Avg` + `Min:`/`Max:` always visible while scrolling through charts, with 1-tap **`Summary ▴/▾`** toggle (`SETTINGS.layout.summaryCollapsed` Sheet-first override still supported).
- Bumped displayed page version to `v00.07.00`. `apps-script/Code.gs` did **not** change (still `SENSOR SCRIPT 1`).

### What Was Tested
- `node tests/test_apps_script.js` — **PASSED** (`Code.gs` unchanged and verified).
- `python3 tests/test_sensor_analyzer.py` — **PASSED** (0 console/JS errors):
  - Verified `localStorage` remains empty (`0` items) and `sessionStorage` holds **only** `sensor_analyzer_id_token` (0 sensor readings stored) during an active Drive session, auto-restores Drive & Sheet settings across a full `page.reload()` without re-clicking, and purges `sessionStorage` completely on **Sign Out** or `ACCESS_DENIED` rejection.
  - Verified presets, pan (`◀`/`▶`), and repeated zoom-out clamp strictly inside `[minTs, maxTs]` with edge-disabled pan buttons.
  - Verified mouse highlight drag-zoom zooms in accurately and **`↩ Back`** steps back cleanly to the exact pre-drag range (`All` clears history).
  - Verified `#timelineSlider` slides the zoomed window smoothly to `minTs` and mid-range while keeping window width constant and clamped.
  - Verified frozen inline Summary strip stays pinned inside `#rangeControls` on scroll at both desktop (`1280×900`) and mobile (`390×844`) with `0px` horizontal overflow, plus visual screenshot inspection of desktop & mobile top/scrolled views.
  - All existing GAPS STAY GAPS, Avg line (Temp + Dew Pt), Dew Point comfort band Y-axis, sliding crosshair pill, Compare Dates sticky bar & 4-chart `"All"`, Stats, Gaps, and mocked Drive tests remain passing.

### What Is Left
- Ready for the next prompt on `Sensor Analyzer Brain > Prompts`.

---

## v00.06.01 (Prompt no. 6) — 2026-12-06

### What Changed
- **Frozen sticky top bar on Compare Dates + clearer sticky separation:**
  - Replaced the non-sticky controls card on Compare Dates with a slim frozen sticky bar (`#compareStickyBar`, `position: sticky; top: 0`) that stays pinned while scrolling through Temp, RH, Dew Point, VPD, and Summary (1 row on desktop, 2 compact rows ~70px tall on `390×844` mobile), showing active sensor name, Line 1 date span (blue dot), Line 2 date span (orange dot), and a **`Dates / Metric ▾`** toggle (`SETTINGS.text.btnCmpFilters`) for the collapsible pickers panel (collapsed by default via `SETTINGS.layout.compareFiltersCollapsed = true`, Sheet-first overridable).
  - Upgraded `.sticky-bar` on both Charts and Compare Dates with a clearer bottom border (`1.5px`) and subtle layered drop shadow so it separates cleanly from scrolling cards underneath.
- **Keep Dew Point comfort band (`50–55°F` / `°C` equiv.) always visible on Y-axis:**
  - Whenever the Dew Point comfort band is enabled and drawn (Compare Dates Dew Point chart, and main Temperature chart when Dew Pt + Comfort bands + `comfort.showDewBand` are ON), Y-axis min/max auto-scaling now includes the Dew Point comfort band bounds so the cool-teal band is never clipped off when readings sit above `55°F`.
- **Dew Point horizontal dashed Avg line on main Temperature chart:**
  - When Dew Point and Avg line are ON on the main Temperature chart, draws a color-matched horizontal dashed Avg line (`Dew Avg` inner tag, softer alpha/weight) + left-axis pill for Dew Point alongside Temperature (real readings only, live on zoom/pan, reusing anti-overlap spacing `>= 16px` so Temp and Dew Pt pills never collide).
- Bumped displayed page version to `v00.06.01`. `apps-script/Code.gs` did **not** change (still `SENSOR SCRIPT 1`).

### What Was Tested
- `node tests/test_apps_script.js` — **PASSED** (`Code.gs` unchanged and verified).
- `python3 tests/test_sensor_analyzer.py` — **PASSED** (0 console/JS errors):
  - Verified Compare Dates sticky bar stays pinned (`top <= 2px`) on scroll at both desktop (`1280×900`) and mobile (`390×844`), shows active sensor + Line 1/Line 2 date ranges, toggles `Dates / Metric`, respects Control Sheet `layout.compareFiltersCollapsed = false` override (resetting on Sign Out), and keeps `0px` horizontal overflow on mobile.
  - Verified Dew Point comfort band stays strictly within rendered Y-axis bounds on both main Temperature and Compare Dates Dew Point charts — including when set to `42–47°F` strictly below all synthetic readings (`> 50°F`).
  - Verified Dew Point dashed Avg line (`Dew Avg`) + anti-overlap left-axis pills render on the main Temperature chart when Dew Point is ON, disappear when Dew Point is OFF, and omit sensors with 0 real readings inside a gap (`11:37–11:40`).
  - Visual screenshot verification confirmed desktop Charts, desktop Compare Dates scrolled, and mobile Compare Dates scrolled (`69.7px` 2-row sticky bar).
  - All existing GAPS STAY GAPS, sliding crosshair pill, Compare Dates 4-chart `"All"`, Stats, Gaps, and mocked Drive tests remain passing.

### What Is Left
- Ready for the next prompt on `Sensor Analyzer Brain > Prompts`.

---

## v00.06.00 (Prompt no. 5) — 2026-12-06

### What Changed
- **Compare Dates `"All"` includes Dew Point + configurable `SETTINGS.chartOrder`:**
  - Updated Compare Dates `"All"` option label to **`All (Temp, RH, Dew Pt, VPD)`** (driven by `SETTINGS.text.cmpMetricAll`) and rendered all 4 charts (`temp`, `rh`, `dew`, `vpd`) in Compare Dates `"All"` mode (plus matching summary table row order).
  - Added `SETTINGS.chartOrder = { charts: ["temp", "rh", "vpd"], compare: ["temp", "rh", "dew", "vpd"] }` with Control Sheet comma-list override support (`chartOrder.charts`, `chartOrder.compare`) so chart order can be customized from the Control Sheet without editing code.
- **Cool-teal Dew Point comfort band + optional VPD comfort band (off by default):**
  - Added `SETTINGS.comfort.dewF = [50, 55]` (auto-converted for °C), `SETTINGS.comfort.showDewBand = true`, `SETTINGS.comfort.showVpdBand = false` (residential HVAC default), and cool-teal colors (`dewComfortBand`, `dewComfortBorder`) in `SETTINGS.colors`.
  - Draws the cool-teal Dew Point comfort band on the Compare Dates Dew Point chart (when Comfort bands & `showDewBand` are ON) and on the main Temperature chart alongside the green Temperature band (when Dew Pt, Comfort bands, and `showDewBand` are all ON).
  - Hides the VPD comfort band and `· comfort 0.8–1.2 kPa` subtitle by default unless turned on in **Settings** (`Show VPD comfort band`) or the Control Sheet (`comfort.showVpdBand = true`).
  - Added Dew Pt Low/High (°F) inputs and **Show Dew Point comfort band** / **Show VPD comfort band** checkboxes to the **Settings** modal.
- **Sliding crosshair readout pill in the top strip above every chart grid:**
  - Expanded canvas top padding (`pad.top = 28`, `.canvas-wrap` `248px` desktop / `218px` mobile so plot height stays identical) and added a compact rounded pill that slides horizontally with the crosshair across both **Charts** and **Compare Dates**, connected down to the top gridline by a short stem and strictly clamped inside `[pad.left, pad.left + plotW - pillW]` (never clips at edges, never covers curves).
  - Shows timestamp + color-coded dot/value pairs for 1–2 primary series (and honest red **`No reading (gap)`** inside gaps), falling back cleanly to a compact sliding timestamp pill for 3+ primary series or narrow screens while the readout bar above keeps the full breakdown.
- Bumped displayed page version to `v00.06.00`. `apps-script/Code.gs` did **not** change (still `SENSOR SCRIPT 1`).

### What Was Tested
- `node tests/test_apps_script.js` — **PASSED** (`Code.gs` unchanged and verified).
- `python3 tests/test_sensor_analyzer.py` — **PASSED** (0 console/JS errors):
  - Verified Compare Dates `"All"` renders 4 canvases (`temp`, `rh`, `dew`, `vpd`) in default order and reorders cleanly via mocked Control Sheet overrides (`chartOrder.charts` and `chartOrder.compare`, resetting on Sign Out).
  - Verified Dew Point comfort band (`50–55°F`, auto-converting for °C) is ON by default and VPD comfort band is OFF by default, toggling cleanly via both the Settings modal and mocked Control Sheet overrides (`comfort.showVpdBand`, `comfort.showDewBand`).
  - Verified the sliding crosshair pill renders inside the top strip (`y < 28`, `y + height <= 25`), tracks pointer movement left → center → right, clamps cleanly inside plot bounds on desktop and `390×844` mobile, and displays `"No reading (gap)"` inside gaps on both Charts and Compare Dates.
  - Verified `0px` horizontal overflow on `390×844` mobile plus visual screenshot inspection of desktop Charts, desktop Compare Dates (all 4 charts), and mobile Charts.
  - All existing GAPS STAY GAPS pixel proofs, Avg line, sticky layout, Stats, Gaps, and mocked Drive tests remain passing.

### What Is Left
- Ready for the next prompt on `Sensor Analyzer Brain > Prompts`.

---

## v00.05.00 (Prompt no. 4) — 2026-12-06

### What Changed
- **Slim 1-line header + collapsible `Account / Files` drawer:** Keeps title, `v00.05.00`, `°F`/`°C`, quick `↻` Drive Refresh (when signed in), `Settings`, and `Account / Files ▾` (with green signed-in indicator dot) on one compact bar. Once data is loaded, `Choose Folder`, `Add Files`, `Clear`, privacy note, user/role/sensor scope, `Sign Out`, and load status tuck inside `#accountDrawer` (collapsed by default). First-load Sign-In and local file buttons remain immediately visible before data loads.
- **Frozen sticky top bar (`position: sticky; top: 0`):** Stays pinned while scrolling through Temp, RH, and VPD charts (1 slim row on desktop, 2 tight rows on mobile), showing the live active date/time span (`#activeRangeLabel`), quick presets (`1H/1D/1W/1M/1Y/All`), `◀`/`▶` pan buttons, and a **`Filters ▾`** toggle.
- **Collapsible `Filters` panel:** Collapsed by default; 1 tap expands custom `From`/`To` datetime pickers + `Apply`, `＋`/`－` zoom buttons, and chart visibility checkboxes (`Temp`, `Dew Pt`, `RH`, `VPD`, `Gap markers`, `Comfort bands`, `Avg line`).
- **Compact sensor pills & compact collapsible `Summary` strip:** Single-line scrollable sensor pills and tightened 4-tile KPI strip (keeping `Avg`, `Min:`, `Max:` clearly labeled) with 1-tap `Hide ▴` / `Show ▾` toggle so the full Temperature chart fits above the fold on a phone.
- **Sheet-first settings:** Added `SETTINGS.layout` (`accountDrawerCollapsed`, `filtersCollapsed`, `summaryCollapsed`) and new `SETTINGS.text` labels (`btnDrawer`, `btnFilters`, `lblSummary`, `btnHide`, `btnShow`), with Control Sheet `Settings` override support.
- Bumped displayed page version to `v00.05.00`. `apps-script/Code.gs` did **not** change (still `SENSOR SCRIPT 1`).

### What Was Tested
- `node tests/test_apps_script.js` — **PASSED** (`Code.gs` unchanged and verified).
- `python3 tests/test_sensor_analyzer.py` — **PASSED** (0 console/JS errors):
  - Verified sticky bar stays pinned at `top <= 2px` on scroll at both desktop (`1280×900`) and mobile (`390×844`).
  - Verified `#activeRangeLabel` updates live on presets (`1H`), pan (`◀`), and custom `Apply`.
  - Verified `Account / Files` drawer, `Filters` panel, and `Summary` strip expand/collapse cleanly and respect Control Sheet `layout.summaryCollapsed = true` override (resetting cleanly on Sign Out).
  - Verified `0px` horizontal overflow on `390×844` mobile both collapsed and expanded, plus visual screenshot inspection of desktop, mobile top, and mobile mid-scroll.
  - All existing GAPS STAY GAPS, Avg line, Compare Dates, Stats, Gaps, and mocked Drive tests remain passing.

### What Is Left
- Ready for Prompt no. 5 on `Sensor Analyzer Brain > Prompts`.

---

## v00.04.00 (Prompt no. 3) — 2026-12-06

### What Changed
- Added live **horizontal dashed Average (`Avg`) lines** across Temperature, Relative Humidity, and VPD charts in both **Charts** mode (one color-matched line per active sensor; secondary dashed Dew Point overlay skipped to avoid clutter) and **Compare Dates** mode (color-matched lines for both Line 1 and Line 2).
- Strictly follows **GAPS STAY GAPS**: computes each line's average over real recorded readings inside the currently displayed window only, recalculating live on every zoom, pan, drag-zoom, preset, custom range, unit toggle, or Compare Dates change (draws nothing if a sensor has 0 real readings in view).
- Added color-matched left-axis Avg value pills (widened left axis margin to `54px`) with anti-overlap spacing (`>= 16px`), tiny connector ticks when nudged, suppression of colliding gray Y-axis ticks, and a subtle `"Avg"` tag at the left inside edge of each dashed line.
- Added **Sheet-first** settings in `SETTINGS.avgLine` (`enabled`, `dash`, `lineWidth`, `alpha`, `showLineTag`, plus `SETTINGS.text.optAvgLine` and `SETTINGS.text.setShowAvgLine`), synced live with toolbar **`Avg line`** toggles on Charts & Compare Dates, the **Settings** modal checkbox, and Control Sheet `Settings` overrides (`avgLine.enabled`).
- Bumped displayed page version to `v00.04.00`. `apps-script/Code.gs` did **not** change (still `SENSOR SCRIPT 1`).

### What Was Tested
- `node tests/test_apps_script.js` — **PASSED** (`Code.gs` unchanged and verified).
- `python3 tests/test_sensor_analyzer.py` — **PASSED** (0 console/JS errors):
  - Verified Avg line recalculates live across zoomed sub-ranges (warm morning window vs cool evening window).
  - Verified Avg strictly excludes gaps (`54` real readings in `11:00–11:59`) and omits the Avg line when a sensor has `0` real readings in view (`11:37–11:40`).
  - Verified Compare Dates renders both Line 1 and Line 2 Avg lines with non-overlapping left-axis pills (`>= 15.5px` separation).
  - Verified toggling Avg line off/on via toolbar, Settings modal, Compare Dates toggle, and mocked Control Sheet `avgLine.enabled = false` override (with Sign Out resetting back to `true`).
  - Verified clean rendering at desktop and `390×844` mobile viewports (0 px horizontal overflow, visual screenshot inspection confirmed zero clipping/overlap).

### What Is Left
- Ready for Prompt no. 4 on `Sensor Analyzer Brain > Prompts`.

---

## v00.03.01 (docs — Prompt no. 1) — 2026-12-06

### What Changed
- Added Section 9 (`How this project is run`) to `NOTES.md` capturing the `Sensor Analyzer Brain` workflow, roles, loop, report checklist, live-config boundary, and core rules.
- No changes to `index.html` (page stays `v00.03.01`) or `apps-script/Code.gs` (still `SENSOR SCRIPT 1`).
- Added an `Open` row on the Brain sheet's `Ideas` tab for moving the remaining hardcoded UI strings and page CSS theme colors into `SETTINGS` / Control Sheet `Settings`.

### What Was Tested
- Ran `node tests/test_apps_script.js` — **PASSED**.
- Ran `python3 tests/test_sensor_analyzer.py` — **PASSED** (0 JS errors).

### What Is Left
- Ready for Prompt no. 2 on `Sensor Analyzer Brain > Prompts`.

---

## v00.03.01 — 2026-12-06

### What Changed
- Wired the owner's Google Cloud Web Client ID and deployed Apps Script Web App URL into `SETTINGS.googleBackend` in `index.html` and bumped displayed version to `v00.03.01`.
- `apps-script/Code.gs` did **not** change (still `SENSOR SCRIPT 1`).
- Updated `apps-script/SETUP.md` with the Google Auth Platform **Branding** fields required to unlock **Publish App**.

### What Was Tested
- `node tests/test_apps_script.js` — **PASSED** (`Code.gs` unchanged and verified).
- `python3 tests/test_sensor_analyzer.py` — **PASSED** (verified `v00.03.01` badge, `#driveSignInBox` visible on load with wired `SETTINGS.googleBackend`, all GAPS STAY GAPS & mocked multi-user Drive tests passing, 0 console/JS errors).

### What Is Left
- Owner tests live sign-in on https://platts-ac.github.io/sensor-analyzer/ (in Testing mode first).
- Owner completes the **Branding** page in Google Cloud and clicks **Publish App** so other users added to the `Access` sheet can sign in without being added as Google Cloud test users.

---

## v00.03.00 — 2026-12-06

### What Changed
- **Apps Script (`apps-script/Code.gs`) — NEW (`SENSOR SCRIPT 1`):**
  - Added `apps-script/Code.gs` with line-1 version header `// SENSOR SCRIPT 1 - 2026-12-06 - Initial multi-user Drive loader, Access + sensors enforcement, Settings tab`.
  - Zero IDs hardcoded in `Code.gs`: reads `readings_folder_id` and `google_client_id` from the bound Control Sheet's `Settings` tab (never sends `readings_folder_id` to clients).
  - Verifies Google Sign-In ID tokens (`aud === google_client_id`, verified email, unexpired) and checks the `Access` tab (`email | name | role | active | sensors`) live on every request.
  - Enforces the `sensors` column (blank = all sensors; comma list = only those sensors) AND `readings_folder_id` folder containment on both `init` and `batch`.
- **Web App (`index.html` — `v00.03.00`):**
  - Added identity-only Google Sign-In UI, signed-in user bar (`Refresh from Drive`, `Sign Out`, role & sensor-scope display), access-denied error banner, and batched Drive loader (~4 MB / up to 10 files per batch) with live progress bar.
  - Added Sheet-first `Settings` merger (`applyFlatSheetSettings`) applying Control Sheet `Settings` overrides on top of code `SETTINGS` (Sheet first, code as fallback).
  - Lazy-loads Google Identity Services script only when `SETTINGS.googleBackend` is configured so offline/local use makes zero external network requests.
  - Kept **Choose Folder** and **Add Files** as fallback; readings and auth tokens stay in RAM only (zero device storage).
- **Docs & Tests:**
  - Added `apps-script/SETUP.md` (explicitly using the Google account that owns `Readings`).
  - Added `tests/test_apps_script.js` (Node unit tests executing `Code.gs` directly) and expanded `tests/test_sensor_analyzer.py` with mocked multi-user Google Sign-In, batched loading, Sheet `Settings` overrides, sensor restriction, access denial, and Sign Out RAM clearing.

### What Was Tested
1. `node tests/test_apps_script.js` — **PASSED**:
   - Line-1 `SENSOR SCRIPT` header format, reading IDs from `Settings` tab, never leaking `readings_folder_id`.
   - Rejects wrong Client ID audience, unknown email, disabled user, file IDs outside `Readings`, and unauthorized sensor IDs requested directly via `batch`.
   - Verifies immediate revocation when a user's `active` status changes to `no` even with a cached token signature.
2. `python3 tests/test_sensor_analyzer.py` — **PASSED** (0 console/JS errors):
   - All local CSV tests (KPI `Avg`/`Min`/`Max`, GAPS STAY GAPS pixel proof on 6-min & 2-min gaps, 2-sensor clock alignment, overlap dedup, Compare Dates, Stats, Gaps, mobile layout).
   - Mocked Drive backend tests: unauthorized user error banner, full-access batched load (2 batches for 3 files), Sheet `Settings` override (`text.title`, `gap.listMinMinutes`, `sensorNames`), Sign Out RAM clear + settings reset, sensor-restricted viewer seeing only allowed sensor, and 0 bytes stored in `localStorage`/`sessionStorage`.

### What Is Left
- User completes the one-time setup in `apps-script/SETUP.md` (Control Sheet, identity-only Client ID, Deploy `Code.gs`) and adds `clientId` and `webAppUrl` to `SETTINGS.googleBackend` in `index.html`.

---

## v00.02.00 — 2026-12-06

### What Changed
- Added clear **`Avg`** label next to the big average value on all 4 top KPI cards (alongside `Min` and `Max`), driven from `SETTINGS.text` (`labelAvg`, `labelMin`, `labelMax`).
- Added automated Playwright test suite directly in the repository under `tests/test_sensor_analyzer.py` + `tests/README.md`, generating made-up Govee CSVs on the fly in a temporary folder outside the repo and cleaning them up after each run.
- Bumped displayed version to `v00.02.00`.

### What Was Tested
Ran `python3 tests/test_sensor_analyzer.py` in headless Chromium (all passed, 0 console/JS errors):
- Verified `v00.02.00` badge and `Avg` / `Min:` / `Max:` labels on all 4 top KPI cards.
- Verified overlap merge & deduplication (361 overlapping duplicate timestamps dropped), VPD/Dew Point formulas, and zero device storage (`localStorage` and `sessionStorage` length 0).
- Verified pixel-level **GAPS STAY GAPS** (0 Alpha pixels inside both the 6-min `11:36–11:41` and 2-min `14:11–14:12` gaps while continuous `Test Beta` runs right through) and vertical clock-time alignment at `11:30` and `11:50`.
- Verified hover readout (`No reading (gap)` vs real reading), real-readings-only Stats (`54` real readings in `11:00–11:59`), Gaps threshold filter (`5 min` vs `1 min`), Compare Dates elapsed alignment, `°F`/`°C` toggle, and `390×844` mobile layout (0 px overflow, crisp active tab contrast).

### What Is Left
- Multi-user Google Drive (`Readings` folder) + Google Sheet (`Access` + `Settings`) integration via Google Apps Script (`Code.gs` + Google Sign-In ID token verification) — planned and awaiting user "proceed".

---

## v00.01.00 — 2026-12-06

### What Changed
- Added self-contained single-file web app (`index.html`) with zero build step and zero external dependencies, ready for GitHub Pages and offline use.
- Added top-level plain-data `SETTINGS` block (units, colors, comfort limits, gap threshold, default range, sensor name overrides, and all UI text) with internal code fallbacks.
- Implemented browser-only Govee CSV parser handling UTF-8 BOM, CRLF, non-breaking spaces in headers, `°F` and `°C` exports, sensor naming before `_export_`, folder + multi-file loading, drag-and-drop, and per-sensor overlap merging with duplicate timestamp removal.
- Calculated VPD (kPa, Tetens) and Dew Point (Magnus-Tetens) from temperature and relative humidity.
- Built custom HTML5 Canvas 2D charts for Temperature (+ optional Dew Point), Relative Humidity, and VPD with **GAPS STAY GAPS** enforcement:
  - Every reading plots at its true clock time (wall-clock UTC, immune to DST/timezone shifts).
  - Any missing minute breaks the plotted line (never bridged, filled, or smoothed).
  - Multi-sensor views align strictly by clock time even when one sensor has a gap and another does not.
  - Gaps ≥ configured threshold (default 5 min) are shaded on charts and listed in the Gaps tab with one-tap Jump to Chart.
  - Tap/hover crosshair shows exact real readings or `No reading (gap)` inside gaps.
- Added zoom presets (`1H`, `1D`, `1W`, `1M`, `1Y`, `All`), pan/zoom controls, drag-to-zoom, and custom date range picker.
- Added **Compare Dates** (Line 1 vs Line 2 for one sensor aligned by elapsed time, preserving each line's own gaps, with delta readout and summary table).
- Added **Stats** (Avg, Min, Max strictly over real readings: overall, multi-sensor comparison, by hour of day 00–23, and by calendar day).
- Added live Settings modal with `Copy SETTINGS JSON` export for future Google Sheet integration.
- Added `.gitignore` (`*.csv`, `*.CSV`, `data/`), `PLAN.md`, `NOTES.md`, and `CHANGELOG.md`.

### What Was Tested
Automated headless Chromium (Playwright) tests using made-up synthetic Govee CSVs (stored outside the repo, never committed):
1. **Overlap merging & deduplication:** Loaded two overlapping exports for `Test Alpha` (6h overlap = 361 duplicate timestamps) plus continuous `Test Beta`; verified 361 duplicates dropped cleanly and exact unique counts preserved (`2,872` for Alpha, `2,880` for Beta).
2. **GAPS STAY GAPS & two-sensor clock alignment:** `Test Alpha` had a 6-min missing window (`11:36–11:41`) and a 2-min missing window (`14:11–14:12`); `Test Beta` had zero gaps, with synchronized spikes on both sensors at `11:30` and `11:50`. Pixel-level canvas check verified **0** Alpha line pixels inside both the 6-min and 2-min gaps while Beta ran continuously across them, and both sensors aligned vertically at `11:30` and `11:50`.
3. **Honest hover readout:** Hovering at `11:38` inside Alpha's gap reported `No reading (gap)` for `Test Alpha` and the exact real reading (`68.6°F`) for `Test Beta`.
4. **Honest statistics:** Verified `11:00–11:59` stats for `Test Alpha` used strictly the 54 real readings (90% coverage) with exact average match.
5. **Gaps list & threshold:** Verified default `5 min` threshold lists only `11:36–11:41` (`6 min`), and lowering to `1 min` lists both `6 min` and `2 min` gaps.
6. **Compare Dates:** Compared Jan 2 `11:20–11:55` (Line 1, with gap) vs Jan 1 `11:20–11:55` (Line 2, continuous); hovering at `+18m` showed `No reading (gap)` for Line 1 and `75.2°F (2026-01-01 11:38)` for Line 2.
7. **Units, physics & mobile layout:** Verified VPD & Dew Point math against reference values at 20°C / 50% RH, tested `°F`/`°C` toggle, checked 390×844 mobile viewport (0 px horizontal overflow, fixed active-tab hover contrast bug caught during visual inspection), and confirmed 0 console/JS errors.

### What Is Left
- User testing with real Govee exports from desktop and phone.
- Optional future round: loading the `SETTINGS` JSON block from a Google Sheet if desired.
