# Tests

Automated Playwright browser tests for `index.html`.

- Generates made-up Govee CSV files on the fly inside a system temp folder (`tempfile.TemporaryDirectory`) and cleans them up automatically. Never uses or commits real sensor exports.
- Verifies **GAPS STAY GAPS** (pixel-level proof), two-sensor clock alignment across gaps, overlap deduplication, VPD/Dew Point math, `Avg`/`Min`/`Max` KPI labels, Compare Dates elapsed alignment, Stats, Gaps list, zero device storage, and mobile layout.

## Run
```bash
python3 tests/test_sensor_analyzer.py
```
(Requires Python 3 and Playwright with Chromium installed.)
