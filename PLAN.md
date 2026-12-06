# Sensor Analyzer — Plan

## Goal
A single, self-contained browser web page (`index.html`, no server, no build step, hosted on GitHub Pages) to analyze Govee temperature and humidity CSV exports locally in the browser.

## Verified Govee CSV Format
Studied from a real export (never committed):
- **Encoding & line endings:** UTF-8 with BOM (`\uFEFF`), CRLF (`\r\n`).
- **Columns:**
  1. `Timestamp for sample frequency every 1 min min` (uses non-breaking spaces `\u00A0` in header)
  2. `Temperature_Fahrenheit` (parser also supports `Temperature_Celsius`)
  3. `Relative_Humidity`
- **Timestamp format:** `YYYY-MM-DD HH:MM:SS` (1-minute steps).
- **Sensor naming:** Taken from filename before `_export_` (e.g., `Room Name_export_202612061034.csv` -> `Room Name`).
- **Overlaps:** Multiple exports for the same sensor merge into one continuous timeline with duplicate timestamps removed.

## Core Rule: GAPS STAY GAPS
- Every reading is plotted at its exact clock time (never by row index).
- Any missing minute breaks the line immediately — points before and after a gap are never joined, estimated, or smoothed.
- Multi-sensor views share one true clock-time X-axis so identical clock times align vertically across sensors even when one has a gap.
- Averages, mins, and maxes use only real readings.
- Compare Dates (Line 1 vs Line 2) aligns ranges by elapsed time from range start and preserves each range's own gaps.
- Gaps ≥ configured threshold (default 5 min) are listed in the Gaps view and optionally shaded on charts; any missing minute breaks the chart line.

## Page Layout (Phone + Desktop)
1. **Header:** Title, version (`v00.01.00`), **Choose Folder** and **Add Files** buttons, `°F`/`°C` toggle, Settings button, local-only privacy badge.
2. **Sensor Strip:** Scrollable sensor chips (color dot, name, date span, reading/gap counts, show/hide toggle).
3. **Mode Tabs:** `Charts` · `Compare Dates` · `Stats` · `Gaps`.
4. **Range Bar:** `1H`, `1D`, `1W`, `1M`, `1Y`, `All`, `<`/`>` pan buttons, and custom start/end pickers.
5. **KPI Row:** Avg / Min / Max for active range (Temp, RH, VPD, Dew Point).
6. **Main Views:**
   - **Charts:** Stacked synchronized HTML5 Canvas 2D charts for Temperature (+ optional Dew Point), Relative Humidity, and VPD (kPa), with comfort bands, gap shading, multi-sensor overlay, and tap/hover crosshair readout.
   - **Compare Dates:** Single sensor, Line 1 vs Line 2 date ranges aligned by elapsed time, with delta readout and summary table.
   - **Stats:** Avg / Min / Max overall, by hour of day (0–23), and by calendar day.
   - **Gaps:** Filterable list per sensor (missing window, last→next reading, duration) with one-tap jump to view the gap on the chart.

## Chart Method
- **Custom HTML5 Canvas 2D** built directly into `index.html` (zero external libraries or CDNs).
- Uses gap-aware pixel-column min/max downsampling so 1-year 1-minute files (500k+ points) render smoothly while preserving exact peaks, dips, and every gap break.

## Architecture & Rules
- **Settings First, Code as Fallback:** One top-level plain-data `SETTINGS` JSON-compatible object at the top of `index.html` holds sensor names, units, colors, comfort bands, default ranges, gap threshold, and all UI text (ready for future Google Sheet loading).
- **Privacy:** 100% client-side in-browser parsing; no uploads; `.gitignore` blocks `*.csv` and `data/`.
- **Versioning:** `v00.01.00` format (`MAJOR.FEATURE.FIX`) shown on the page and tracked in `CHANGELOG.md`.

## Delivery Phases
- **v00.01.00:** Full working single-page app with folder/file loading, overlap merge/dedup, VPD & Dew Point calculation, gap-faithful Canvas charts, zoom/pan/custom range, multi-sensor alignment, Compare Dates (Line 1/Line 2), Stats (overall, hourly, daily), Gaps list with chart jump, Settings panel, synthetic test verification, and GitHub Pages deployment.
