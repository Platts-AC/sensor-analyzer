# Changelog

All notable changes to Sensor Analyzer are recorded here.
Format: `vMAJOR.FEATURE.FIX` (`v00.01.00`).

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
