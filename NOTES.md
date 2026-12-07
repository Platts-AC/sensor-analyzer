# Sensor Analyzer — Decisions & Rules (NOTES)

This file records binding user rules and architectural decisions so any future session can pick up the project cold.

---

## 1. GAPS STAY GAPS (Highest-Priority Rule)
- **Real clock time only:** Every reading is placed at its actual clock timestamp on the X-axis, never by row number or array index.
- **No bridging, filling, or smoothing:** If a sensor is missing `11:36` to `11:41`, that span stays empty: the line MUST break after `11:35` and restart at `11:42` without connecting them. Even a single missing minute breaks the line.
- **Multi-sensor time alignment:** When comparing multiple sensors, they share the same true clock-time axis so the same clock time is always at the same horizontal position across all sensors, even if one sensor has a gap and another does not.
- **Honest statistics:** Averages, minimums, and maximums are calculated strictly over real recorded readings. Missing minutes are never treated as zero, interpolated, or guessed.
- **Compare Dates alignment:** Line 1 and Line 2 align by **elapsed time** (`timestamp - rangeStart`), never by row index, and each line preserves its own gaps independently.
- **Gap listing vs. line breaks:** By default, gaps of **5 minutes or more** are listed in the Gaps view and highlighted with gap shading (configurable in `SETTINGS` and the UI), while **any missing minute** breaks the plotted line.
- **Honest hover/tap readout:** When the cursor sits inside a gap for a sensor, show `"No reading (gap)"` for that sensor rather than snapping across the gap to a distant value.

## 2. Privacy & Repository Hygiene
- **100% browser-only:** Files are read strictly in-browser via File API. Nothing is ever uploaded or sent to any server.
- **Never commit real exports:** The repository is public. `.gitignore` excludes `*.csv`, `*.CSV`, and `data/`.
- **Synthetic tests only:** All tests use made-up numbers generated outside the repo (never real sensor data).

## 3. Single-File, Zero-Dependency Architecture
- Entire app lives in one self-contained `index.html` with no server, no build step, and no external CDN scripts, so it works on GitHub Pages and offline.
- Charts use custom HTML5 Canvas 2D with gap-aware pixel-column min/max downsampling.

## 4. Settings First, Code as Fallback
- One top-level plain-data `SETTINGS` block at the top of `<script>` in `index.html` holds:
  - version string, units, sensor display-name overrides, sensor & metric colors, comfort ranges, default range preset, gap threshold & visual options, and every user-facing UI string.
- Keep `SETTINGS` pure JSON-compatible data so it can later be loaded from a Google Sheet without code changes.
- Code defaults act strictly as fallbacks if a key is omitted from `SETTINGS`.

## 5. Units, Formulas & Defaults
- **Temperature:** Default `°F` with live `°F` / `°C` toggle.
- **VPD:** Calculated in `kPa` via Tetens saturation vapor pressure:
  - `SVP(T_c) = 0.61078 * exp((17.27 * T_c) / (T_c + 237.3))`
  - `VPD = max(0, SVP * (1 - RH / 100))`
- **Dew Point:** Calculated via Magnus-Tetens (`a = 17.625`, `b = 243.04`).
- **Default comfort ranges** (in `SETTINGS`):
  - Temp: `68–76 °F` (`20.0–24.4 °C`)
  - Relative Humidity: `40–60 %`
  - VPD: `0.8–1.2 kPa`
- **Default gap list threshold:** `5` minutes.

## 6. CSV Format Quirks & Timestamp Handling
- Real Govee exports have a UTF-8 BOM (`\uFEFF`), CRLF endings, and non-breaking spaces (`\u00A0`) inside the first column header (`Timestamp for sample frequency every 1 min min`).
- Parser strips BOM, normalizes `\u00A0` to space, detects Fahrenheit vs. Celsius headers, and extracts sensor names from the substring before `_export_`.
- **Wall-clock UTC representation:** Export timestamps (`YYYY-MM-DD HH:MM:SS`) have no timezone offset. We parse them with `Date.UTC(...)` and format all axes/readouts/tables using UTC getters so timestamps display verbatim regardless of the viewer's browser timezone and never suffer phantom DST gaps or collisions.

## 7. Versioning & Process
- Version displayed on page in `vXX.YY.ZZ` format (`big redesign . feature . fix`), starting at `v00.01.00`.
- Update `CHANGELOG.md` after every round with: what changed, what was tested, and what is left.
- Keep automated tests in `tests/` (`tests/test_sensor_analyzer.py`), generating made-up CSVs on the fly in a system temp folder (never real data, never inside the repo). Run before every commit and push to `main`.

## 8. Multi-User Google Drive & Control Sheet Rules (`v00.03.00+`)
- **Account to use:** Create the Control Sheet, identity-only Google Cloud Client ID, and Apps Script Web App under **the Google account that owns the `Readings` folder**.
- **Zero IDs in `apps-script/Code.gs`:** `Code.gs` reads `readings_folder_id` and `google_client_id` directly from the `Settings` tab of the bound Control Sheet (`readings_folder_id` is kept server-side and never returned to browser clients). Updating `Code.gs` is always a plain copy-paste with nothing to edit.
- **Script version line:** Line 1 of `apps-script/Code.gs` MUST follow `// SENSOR SCRIPT <n> - <YYYY-MM-DD> - <what changed>`. Whenever `Code.gs` changes, every report MUST state that plainly, give the update steps (**Deploy > Manage deployments > edit > New version > Deploy**), and include the raw GitHub URL.
- **Access & `sensors` enforcement:** The `Access` tab columns are `email | name | role | active | sensors`. Blank `sensors` = user sees every sensor; comma-separated sensor names = user sees ONLY those sensors. `Code.gs` enforces `Access` live on every call and enforces `sensors` + `readings_folder_id` folder membership on both `init` and `batch`.
- **Browser config & RAM-only readings:** `index.html` holds `SETTINGS.googleBackend.clientId` and `SETTINGS.googleBackend.webAppUrl` (neither grants access without a verified Google ID token on `Access`). Sheet `Settings` overrides code `SETTINGS` (Sheet first, code as fallback). Sensor readings stay strictly in browser RAM only (zero device storage); only the short-lived Google Sign-In ID token (~1 hr) may be cached in `sessionStorage` to keep users signed in across refreshes (cleared automatically on tab close, Sign Out, expiry, or backend rejection; never `localStorage`). Local **Choose Folder / Add Files** stay as a fallback.

## 9. How this project is run
- **Shared notebook:** Google Sheet **`Sensor Analyzer Brain`** (`Start here`, `Prompts`, `Ideas`, `Done`). Always read `Start here` first when picking up a prompt.
- **Owner & communication:** Danny decides everything. Keep replies to Danny short — he reads on a phone.
- **Times (US Eastern only):** Every time written in prompts, reports, and the Brain sheet MUST be **US Eastern (`America/New_York`)**, formatted like `13:37 ET`. The builder's environment clock is Pacific and must convert to ET.
- **Roles:**
  - **OVERSEER & BRAINSTORM (Gemini):** talks with Danny, writes ideas on `Ideas` and numbered prompts on `Prompts`, checks the builder's plans and reports, and keeps the Brain sheet current. Reads the repository and Brain sheet; never changes code and never edits the control sheet.
  - **BUILDER (Antigravity, repo `Platts-AC/sensor-analyzer`):** the **ONLY** one that changes code. Reads its prompt on `Prompts`, plans first, builds after Danny says `proceed`, and writes its report. Works one builder at a time.
  - **REVIEWER (Claude):** reviewer only when Danny asks; may write a `Notes` cell.
- **The build loop:**
  1. Danny talks to the overseer / brainstorm chat.
  2. Overseer adds a numbered row on `Prompts` (`Status` = `Written`, not sent) and hands Danny the one-line prompt message to paste into Antigravity.
  3. Danny pastes that line into the builder: `Check the Sensor Analyzer Brain sheet, Prompts tab, no. N` (each prompt starts with `PLANNING` or `EXECUTE`; always plan first and wait for `proceed`).
  4. Builder writes its plan into the row's **`Report back`** cell (using ET times) and sets **`Status`** to **`Plan - waiting for proceed`**.
  5. Wait for Danny's **`proceed`** before changing any code.
  6. Builder implements, runs all tests in `tests/`, commits and pushes to `main`, appends the final report **below** the plan in `Report back` (**never delete the plan**), sets **`Status`** to **`Done`**, sets **`Version`**, and appends a summary row to the **`Done`** tab.
- **What every report MUST say:**
  - `START` and `DONE` time (in **ET**, e.g. `13:53 ET`)
  - Version (`vXX.YY.ZZ`, where first = big redesign, middle = feature/visible change, last = fix)
  - What changed
  - What was tested (naming the tests run from `tests/`)
  - Anything skipped or left
  - Whether `apps-script/Code.gs` changed — if **yes**, include its new line 1 (`// SENSOR SCRIPT <n> - <date> - <what changed>`), the raw GitHub link (`https://raw.githubusercontent.com/Platts-AC/sensor-analyzer/main/apps-script/Code.gs`), and the exact update steps (**Deploy > Manage deployments > edit > Version: New version > Deploy**)
  - Anything Danny must do, with exact button names
- **Control sheet is LIVE CONFIG (never edit):** The builder **never** edits `"Sensor Analyzer Control"` (`Access` and `Settings` tabs). Only Danny (or the reviewer when Danny asks) edits it.
- **Core engineering rules (cross-referenced above):**
  - **DATA RULE:** Real readings never go into the repository, Brain sheet, tests, or chats. Tests generate made-up data on the fly. The page keeps readings in browser memory only (nothing stored on the device).
  - **GAPS STAY GAPS:** Real clock time only; never stitch, fill, or smooth over missing minutes; multi-sensor alignment by clock time; stats over real readings only.
  - **Sheet first, code as fallback:** Control sheet `Settings` overrides `index.html`'s `SETTINGS` block; code values are only fallbacks.
  - **Verify before stating:** Read the code, sheet, or page before stating how something works; if not checked, say *"not checked"*.
