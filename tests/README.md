# Tests

Automated tests for both `index.html` and `apps-script/Code.gs`. All made-up CSVs are generated on the fly in a system temp folder and deleted after the run (never committed).

## Run All Tests
```bash
node tests/test_apps_script.js
python3 tests/test_sensor_analyzer.py
```

## What Is Covered
- **`tests/test_apps_script.js`**: Tests `apps-script/Code.gs` directly — line-1 version header, reading `readings_folder_id` and `google_client_id` from the `Settings` tab (zero hardcoded IDs), never leaking `readings_folder_id`, `Access` enforcement, `sensors` allow-list enforcement on both `init` and `batch`, blocking file IDs outside `Readings`, and immediate revocation.
- **`tests/test_sensor_analyzer.py`**: End-to-end headless Chromium tests — **GAPS STAY GAPS** pixel-level proof on 6-min & 2-min gaps, two-sensor clock alignment, overlap deduplication, `Avg`/`Min`/`Max` KPI labels, VPD/Dew Point math, Compare Dates, Stats, Gaps, mobile layout, mocked multi-user Google Sign-In + batched Drive loading + Sheet `Settings` overrides + Sign Out RAM clearing, and zero device storage.
