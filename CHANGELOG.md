# Changelog

All notable changes to Sensor Analyzer are recorded here.
Format: `vMAJOR.FEATURE.FIX` (`v00.01.00`).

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
