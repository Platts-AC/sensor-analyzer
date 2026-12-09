"""
End-to-end Playwright test suite for Sensor Analyzer.

Generates synthetic (made-up) Govee CSV files in a temporary directory outside
the repository and removes them automatically when the test exits.
Covers both local file loading AND mocked multi-user Google Drive / Sheet loading.
"""

import json
import math
import os
import pathlib
import tempfile
from datetime import datetime, timedelta
from playwright.sync_api import sync_playwright

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
INDEX_URL = (REPO_ROOT / "index.html").as_uri()
MOCK_WEBAPP_URL = "https://script.google.com/macros/s/mock-sensor-analyzer/exec"

# Matches real Govee header quirks: UTF-8 BOM, non-breaking spaces (\u00a0), CRLF
GOVEE_HEADER = (
    "\ufeffTimestamp\u00a0for\u00a0sample\u00a0frequency\u00a0every\u00a01 min\u00a0min,"
    "Temperature_Fahrenheit,Relative_Humidity\r\n"
)


def generate_synthetic_csvs(tmpdir: str):
    """Create 3 made-up Govee CSVs (2 overlapping for Test Alpha + 1 continuous for Test Beta)."""
    start = datetime(2026, 1, 1, 0, 0, 0)
    total_mins = 48 * 60

    alpha_p1_lines = [GOVEE_HEADER]
    alpha_p2_lines = [GOVEE_HEADER]
    beta_lines = [GOVEE_HEADER]
    alpha_real_jan2_11h_temps = []

    for m in range(total_mins):
        dt = start + timedelta(minutes=m)
        ts_str = dt.strftime("%Y-%m-%d %H:%M:%S")
        hour_frac = dt.hour + dt.minute / 60.0
        alpha_t = 75.0 + 2.0 * math.sin(hour_frac / 24.0 * 2 * math.pi)
        beta_t = 68.5 + 1.5 * math.sin(hour_frac / 24.0 * 2 * math.pi)
        alpha_rh = 48.0 - 4.0 * math.sin(hour_frac / 24.0 * 2 * math.pi)
        beta_rh = 54.0 - 3.0 * math.sin(hour_frac / 24.0 * 2 * math.pi)

        # Synchronized spikes on both sensors at Jan 2 11:30 and 11:50 to prove alignment
        if dt.day == 2 and dt.hour == 11 and dt.minute in (30, 50):
            alpha_t += 3.0
            beta_t += 3.0

        # Gaps in Test Alpha only:
        #   1) 11:36..11:41 (6 missing mins -> listed at 5-min default AND breaks line)
        #   2) 14:11..14:12 (2 missing mins -> below 5-min list default, STILL breaks line)
        is_alpha_gap = (
            (dt.day == 2 and dt.hour == 11 and 36 <= dt.minute <= 41)
            or (dt.day == 2 and dt.hour == 14 and 11 <= dt.minute <= 12)
        )

        if not is_alpha_gap:
            row_a = f"{ts_str},{alpha_t:.2f},{alpha_rh:.1f}\r\n"
            # Overlap 6 hours (Jan 2 00:00..06:00 = 361 timestamps) between two files
            if dt <= datetime(2026, 1, 2, 6, 0, 0):
                alpha_p1_lines.append(row_a)
            if dt >= datetime(2026, 1, 2, 0, 0, 0):
                alpha_p2_lines.append(row_a)
            if dt.day == 2 and dt.hour == 11:
                alpha_real_jan2_11h_temps.append(alpha_t)

        # Test Beta has zero gaps across the full 48 hours
        beta_lines.append(f"{ts_str},{beta_t:.2f},{beta_rh:.1f}\r\n")

    f_a1 = os.path.join(tmpdir, "Test Alpha_export_202601020600.csv")
    f_a2 = os.path.join(tmpdir, "Test Alpha_export_202601022359.csv")
    f_b = os.path.join(tmpdir, "Test Beta_export_202601022359.csv")

    contents = {}
    for path, lines in ((f_a1, alpha_p1_lines), (f_a2, alpha_p2_lines), (f_b, beta_lines)):
        text = "".join(lines)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        contents[os.path.basename(path)] = text

    return [f_a1, f_a2, f_b], contents, alpha_real_jan2_11h_temps


def generate_synthetic_vent_csv(tmpdir: str):
    """Create a made-up multi-day sawtooth supply vent CSV with 4 complete cycles, 1 mid-cycle gap, and 1 multi-day OFF stretch containing a 15-min gap."""
    start = datetime(2026, 1, 2, 8, 0, 0)
    lines = [GOVEE_HEADER]

    for m in range(2881):  # 48 hours: Jan 2 08:00 through Jan 4 08:00 inclusive
        # Gap 1 (mid-cycle): omit m=149..168 (20 missing minutes during Cycle 4!)
        # Gap 2 (inside multi-day OFF stretch): omit m=1681..1695 (15 missing minutes on Jan 3 12:01..12:15)
        if (149 <= m <= 168) or (1681 <= m <= 1695):
            continue

        dt = start + timedelta(minutes=m)
        ts_str = dt.strftime("%Y-%m-%d %H:%M:%S")
        temp_f = 72.0
        rh = 50.0

        # Cycle 1 (Complete, 12 min ON: m=10..22, 1-min drop trigger, sharp rebound)
        if m == 11:
            temp_f = 68.0
        elif m == 12:
            temp_f = 60.0
        elif 13 <= m <= 22:
            temp_f = 54.0
        elif m == 23:
            temp_f = 56.0
        elif 24 <= m <= 30:
            temp_f = 56.0 + (72.0 - 56.0) * ((m - 23) / 7.0)

        # Cycle 2 (Complete, 15 min ON: m=42..57, 2-min drop trigger, +-0.1F jitter, gradual rebound)
        elif m == 43:
            temp_f = 70.6  # -1.4F (below 1-min threshold)
        elif m == 44:
            temp_f = 69.2  # -1.4F (2-min drop = -2.8F <= -2.5F -> pins start to m=42)
        elif m == 45:
            temp_f = 60.0
        elif 46 <= m <= 57:
            temp_f = 53.9 if m % 3 == 0 else 54.0
        elif m == 58:
            temp_f = 54.6  # gradual rebound (+0.7F above 53.9, not yet >= +1.0F)
        elif m == 59:
            temp_f = 55.4  # confirms STOP -> pins stop to m=57 (last cold minute)
        elif 60 <= m <= 66:
            temp_f = 55.4 + (72.0 - 55.4) * ((m - 59) / 7.0)

        # Cycle 3 (Complete, 10 min ON: m=82..92, 1-min drop trigger)
        elif m == 83:
            temp_f = 66.0
        elif 84 <= m <= 92:
            temp_f = 54.0
        elif m == 93:
            temp_f = 56.5
        elif 94 <= m <= 100:
            temp_f = 56.5 + (72.0 - 56.5) * ((m - 93) / 7.0)

        # Cycle 4 (Gap-interrupted: starts m=140, last cold reading before gap is m=148 -> 8 min pre-gap)
        elif m == 141:
            temp_f = 67.0
        elif 142 <= m <= 148:
            temp_f = 54.0

        # Cycle 5 (Complete, 12 min ON: Jan 4 07:10..07:22 => m=2830..2842, after ~1.8-day OFF stretch)
        elif m == 2831:
            temp_f = 67.5
        elif m == 2832:
            temp_f = 59.0
        elif 2833 <= m <= 2842:
            temp_f = 54.0
        elif m == 2843:
            temp_f = 56.2
        elif 2844 <= m <= 2850:
            temp_f = 56.2 + (72.0 - 56.2) * ((m - 2843) / 7.0)

        lines.append(f"{ts_str},{temp_f:.2f},{rh:.1f}\r\n")

    path = os.path.join(tmpdir, "Test Supply Vent_export_202601040800.csv")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("".join(lines))
    return path


def generate_synthetic_room_pair_csv(tmpdir: str):
    """Create a made-up paired Room Sensor CSV spanning Jan 2 08:00..Jan 4 08:00 with known cooling/dehum deltas and 1 gap across Cycle 3."""
    start = datetime(2026, 1, 2, 8, 0, 0)
    lines = [GOVEE_HEADER]

    for m in range(2881):
        # Real missing-minute gap in room sensor right across Cycle 3 (m=80..95) -> must show "—" (GAPS STAY GAPS!)
        if 80 <= m <= 95:
            continue

        dt = start + timedelta(minutes=m)
        ts_str = dt.strftime("%Y-%m-%d %H:%M:%S")
        temp_f = 74.0
        rh = 56.0

        # Cycle 1 (m=10..22): Temp 74.0 -> 72.0 (dT=-2.0F), RH 56.0 -> 52.0 (dRH=-4.0%)
        if 10 <= m <= 22:
            frac = (m - 10) / 12.0
            temp_f = 74.0 - 2.0 * frac
            rh = 56.0 - 4.0 * frac
        # Cycle 2 (m=42..57): Temp 74.5 -> 71.5 (dT=-3.0F), RH 58.0 -> 52.0 (dRH=-6.0%)
        elif 42 <= m <= 57:
            frac = (m - 42) / 15.0
            temp_f = 74.5 - 3.0 * frac
            rh = 58.0 - 6.0 * frac
        # Cycle 4 (m=140..148, gap-interrupted in vent): Temp 75.0 -> 73.8, RH 57.0 -> 55.0 (excluded from complete Avg Room Impact)
        elif 140 <= m <= 148:
            frac = (m - 140) / 8.0
            temp_f = 75.0 - 1.2 * frac
            rh = 57.0 - 2.0 * frac
        # Cycle 5 (m=2830..2842): Temp 73.0 -> 72.0 (dT=-1.0F), RH 55.0 -> 53.0 (dRH=-2.0%)
        elif 2830 <= m <= 2842:
            frac = (m - 2830) / 12.0
            temp_f = 73.0 - 1.0 * frac
            rh = 55.0 - 2.0 * frac

        lines.append(f"{ts_str},{temp_f:.2f},{rh:.1f}\r\n")

    path = os.path.join(tmpdir, "Test Living Room_export_202601040800.csv")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("".join(lines))
    return path


def run_local_tests(browser, files, expected_alpha_11h):
    console_errors = []
    context = browser.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=2)
    page = context.new_page()
    page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
    page.on("pageerror", lambda err: console_errors.append(str(err)))
    # Stub external Google GSI script so tests run 100% offline/hermetically
    page.route("https://accounts.google.com/**", lambda route: route.fulfill(status=200, content_type="application/javascript", body=""))

    page.goto(INDEX_URL)
    version_text = page.locator("#versionBadge").text_content().strip()
    assert version_text == "v00.14.00", f"Expected v00.14.00, got {version_text}"
    assert page.locator("#driveSignInBox").is_visible(), "Google Sign-In box should be visible when SETTINGS.googleBackend is wired"

    # 1. Load 3 made-up CSVs (2 overlapping for Test Alpha + 1 continuous for Test Beta)
    page.set_input_files("#inputFiles", files)
    page.wait_for_selector("#workspace:not(.hidden)")

    # 1b. Verify compact defaults: Account/Files drawer & Filters collapsed, frozen inline Summary expanded inside #rangeControls
    assert page.locator("#accountDrawer").is_hidden(), "Account/Files drawer should start collapsed"
    assert page.locator("#filtersPanel").is_hidden(), "Filters panel should start collapsed"
    assert page.locator("#kpiGrid").is_visible(), "Frozen inline Summary strip should start expanded"
    assert page.evaluate("() => document.getElementById('rangeControls').contains(document.getElementById('summarySection'))"), (
        "Summary strip must live inside #rangeControls so it stays frozen on scroll"
    )
    assert page.evaluate("() => document.getElementById('rangeControls').contains(document.getElementById('tabsBar'))"), (
        "Tabs bar must live inside sticky #rangeControls on Charts tab"
    )

    # Toggle Account/Files drawer open & closed
    page.click("#btnAccountDrawer")
    assert page.locator("#accountDrawer").is_visible()
    assert page.locator("#btnChooseFolder").is_visible()
    page.click("#btnAccountDrawer")
    assert page.locator("#accountDrawer").is_hidden()

    # Toggle Summary collapse & expand
    page.click("#btnToggleSummary")
    assert page.locator("#kpiGrid").is_hidden()
    page.click("#btnToggleSummary")
    assert page.locator("#kpiGrid").is_visible()

    # Verify sticky bar, tabs bar AND inline Summary strip stay pinned at top when scrolling down on desktop
    page.evaluate("() => window.scrollTo(0, 500)")
    page.wait_for_timeout(80)
    sticky_rect = page.evaluate(
        """() => {
        const bar = document.getElementById('rangeControls').getBoundingClientRect();
        const tabs = document.getElementById('tabsBar').getBoundingClientRect();
        const sum = document.getElementById('summarySection').getBoundingClientRect();
        return { barTop: bar.top, barBottom: bar.bottom, tabsTop: tabs.top, tabsBottom: tabs.bottom, sumTop: sum.top, sumBottom: sum.bottom };
    }"""
    )
    assert -1 <= sticky_rect["barTop"] <= 2, f"Sticky bar did not stay pinned on desktop scroll: {sticky_rect}"
    assert sticky_rect["tabsTop"] >= sticky_rect["barTop"] - 1 and sticky_rect["tabsTop"] <= 14, (
        f"Tabs bar did not stay pinned at top of sticky bar on desktop scroll: {sticky_rect}"
    )
    assert sticky_rect["sumTop"] >= sticky_rect["barTop"] and sticky_rect["sumBottom"] <= sticky_rect["barBottom"] + 2, (
        f"Inline Summary strip did not stay frozen inside sticky bar: {sticky_rect}"
    )
    page.evaluate("() => window.scrollTo(0, 0)")

    # 1c. Clamped zoom/pan + Undo zoom + horizontal timeline pan slider
    bounds = page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getGlobalBounds()")
    min_ts, max_ts = bounds["minTs"], bounds["maxTs"]
    # Initial 1W preset on 48h synthetic data is strictly clamped to [min_ts, max_ts]
    st0 = page.evaluate("() => ({ s: window.__SENSOR_ANALYZER_TEST__.getState().rangeStart, e: window.__SENSOR_ANALYZER_TEST__.getState().rangeEnd })")
    assert st0["s"] >= min_ts and st0["e"] <= max_ts, f"Initial preset drifted past data bounds: {st0} vs {bounds}"
    assert page.locator("#btnPanLeft").is_disabled() and page.locator("#btnPanRight").is_disabled()
    assert page.locator("#btnZoomBack").is_disabled()
    assert page.locator("#timelineScrubberRow").is_hidden()

    # Zoom to 1H -> timeline slider appears, Undo Back enabled, right pan disabled at maxTs, left pan enabled
    range_before = page.locator("#activeRangeLabel").text_content().strip()
    page.click('#presetGroup [data-preset="1H"]')
    page.wait_for_timeout(60)
    range_1h = page.locator("#activeRangeLabel").text_content().strip()
    assert range_1h != range_before and "–" in range_1h, f"Active range label did not update on 1H preset: {range_before} -> {range_1h}"
    assert page.locator("#timelineScrubberRow").is_visible(), "Timeline pan slider should appear when zoomed in"
    assert not page.locator("#btnZoomBack").is_disabled(), "Undo Back should be enabled after zooming to 1H"
    assert page.locator("#btnPanRight").is_disabled(), "Right pan should be disabled at maxTs edge"

    # Pan left stays clamped & updates label
    page.click("#btnPanLeft")
    page.wait_for_timeout(60)
    range_panned = page.locator("#activeRangeLabel").text_content().strip()
    assert range_panned != range_1h, f"Active range label did not update on pan left: {range_1h} -> {range_panned}"

    # Horizontal timeline slider smoothly shifts window left/right while keeping exact window width and clamping inside [minTs, maxTs]
    span_before_slide = page.evaluate("() => { const st = window.__SENSOR_ANALYZER_TEST__.getState(); return st.rangeEnd - st.rangeStart; }")
    page.locator("#timelineSlider").evaluate(
        """el => { el.value = '0'; el.dispatchEvent(new Event('input', { bubbles: true })); }"""
    )
    page.wait_for_timeout(60)
    st_slide_left = page.evaluate("() => ({ s: window.__SENSOR_ANALYZER_TEST__.getState().rangeStart, e: window.__SENSOR_ANALYZER_TEST__.getState().rangeEnd })")
    assert abs(st_slide_left["s"] - min_ts) <= 60_000, f"Slider at 0 did not land at minTs: {st_slide_left} vs {min_ts}"
    assert abs((st_slide_left["e"] - st_slide_left["s"]) - span_before_slide) <= 60_000, "Slider changed window width"
    assert page.locator("#btnPanLeft").is_disabled(), "Left pan should be disabled at minTs edge"

    page.locator("#timelineSlider").evaluate(
        """el => { el.value = '500'; el.dispatchEvent(new Event('input', { bubbles: true })); }"""
    )
    page.wait_for_timeout(60)
    st_slide_mid = page.evaluate("() => ({ s: window.__SENSOR_ANALYZER_TEST__.getState().rangeStart, e: window.__SENSOR_ANALYZER_TEST__.getState().rangeEnd })")
    assert st_slide_mid["s"] > min_ts and st_slide_mid["e"] < max_ts
    assert abs((st_slide_mid["e"] - st_slide_mid["s"]) - span_before_slide) <= 60_000

    # Highlight drag-zoom on canvas -> Undo Back steps cleanly back to exact pre-drag range
    pre_drag = page.evaluate("() => ({ s: window.__SENSOR_ANALYZER_TEST__.getState().rangeStart, e: window.__SENSOR_ANALYZER_TEST__.getState().rangeEnd })")
    drag_box = page.locator("#canvasTemp").bounding_box()
    drag_y = drag_box["y"] + drag_box["height"] / 2
    drag_x1 = drag_box["x"] + 54 + 0.25 * (drag_box["width"] - 54 - 14)
    drag_x2 = drag_box["x"] + 54 + 0.65 * (drag_box["width"] - 54 - 14)
    page.mouse.move(drag_x1, drag_y)
    page.mouse.down()
    page.mouse.move(drag_x2, drag_y, steps=5)
    page.mouse.up()
    page.wait_for_timeout(80)
    post_drag = page.evaluate("() => ({ s: window.__SENSOR_ANALYZER_TEST__.getState().rangeStart, e: window.__SENSOR_ANALYZER_TEST__.getState().rangeEnd })")
    assert (post_drag["e"] - post_drag["s"]) < (pre_drag["e"] - pre_drag["s"]) * 0.6, f"Drag-zoom did not zoom in: {pre_drag} -> {post_drag}"

    # Undo zoom via '↩ Back' restores pre_drag cleanly
    page.click("#btnZoomBack")
    page.wait_for_timeout(80)
    post_undo = page.evaluate("() => ({ s: window.__SENSOR_ANALYZER_TEST__.getState().rangeStart, e: window.__SENSOR_ANALYZER_TEST__.getState().rangeEnd })")
    assert abs(post_undo["s"] - pre_drag["s"]) <= 2000 and abs(post_undo["e"] - pre_drag["e"]) <= 2000, (
        f"Undo zoom did not restore pre-drag window: {pre_drag} vs {post_undo}"
    )

    # Repeated zoom-out clamps strictly to [minTs, maxTs] (never drifts into empty dates)
    page.click("#btnToggleFilters")
    for _ in range(8):
        page.click("#btnZoomOut")
    page.wait_for_timeout(80)
    st_zoomed_out = page.evaluate("() => ({ s: window.__SENSOR_ANALYZER_TEST__.getState().rangeStart, e: window.__SENSOR_ANALYZER_TEST__.getState().rangeEnd })")
    assert st_zoomed_out["s"] == min_ts and st_zoomed_out["e"] == max_ts, (
        f"Zoom-out drifted outside [minTs, maxTs]: {st_zoomed_out} vs {bounds}"
    )
    page.click('#presetGroup [data-preset="ALL"]')
    page.wait_for_timeout(60)
    assert page.locator("#btnZoomBack").is_disabled(), "All preset should clear Undo zoom history"
    page.click("#btnToggleFilters")

    # 2. Verify inline Summary chips clearly label Avg alongside Min and Max
    kpi_cards = page.locator("#kpiGrid .kpi-card")
    assert kpi_cards.count() == 4
    for i in range(4):
        card_text = kpi_cards.nth(i).text_content()
        assert "Avg" in card_text, f"Card {i} missing 'Avg' label: {card_text}"
        assert "Min:" in card_text and "Max:" in card_text

    # 3. Verify overlap merge, deduplication, gap counts, VPD/Dew Point, and zero device storage
    info = page.evaluate(
        """() => {
        const api = window.__SENSOR_ANALYZER_TEST__;
        const st = api.getState();
        const alpha = st.sensors.get("Test Alpha");
        const beta = st.sensors.get("Test Beta");
        return {
            sensorCount: st.sensors.size,
            dups: st.duplicatesDropped,
            alphaLen: alpha.ts.length,
            betaLen: beta.ts.length,
            alphaAllGaps: alpha.allGaps.length,
            alphaListed5: api.getListedGaps(alpha, 5).length,
            alphaListed1: api.getListedGaps(alpha, 1).length,
            betaAllGaps: beta.allGaps.length,
            vpdSample: api.calcVpdKpa(20, 50),
            dewSample: api.calcDewPointC(20, 50),
            localStorageLen: window.localStorage.length,
            sessionStorageLen: window.sessionStorage.length
        };
    }"""
    )
    assert info["sensorCount"] == 2
    assert info["dups"] == 361
    assert info["betaLen"] == 2880
    assert info["alphaLen"] == 2872
    assert info["betaAllGaps"] == 0
    assert info["alphaAllGaps"] == 2
    assert info["alphaListed5"] == 1
    assert info["alphaListed1"] == 2
    assert abs(info["vpdSample"] - 1.169) < 0.01
    assert abs(info["dewSample"] - 9.26) < 0.15
    assert info["localStorageLen"] == 0 and info["sessionStorageLen"] == 0

    # Expand Filters panel to use custom From/To pickers and chart checkboxes
    page.click("#btnToggleFilters")
    assert page.locator("#filtersPanel").is_visible()

    # 4. Pixel-level proof: GAPS STAY GAPS + two-sensor clock alignment (6-min gap 11:36..11:41)
    page.fill("#rangeStart", "2026-01-02T11:20")
    page.fill("#rangeEnd", "2026-01-02T11:55")
    page.click("#btnApplyRange")
    assert "11:20" in page.locator("#activeRangeLabel").text_content() and "11:55" in page.locator("#activeRangeLabel").text_content()
    page.uncheck("#chkDew")
    page.uncheck("#chkGaps")
    page.uncheck("#chkComfort")
    page.uncheck("#chkAvgLine")
    page.wait_for_timeout(150)

    pixel_proof = page.evaluate(
        """() => {
        const canvas = document.getElementById("canvasTemp");
        const ctx = canvas.getContext("2d");
        const dpr = canvas.width / canvas.getBoundingClientRect().width;
        const padLeft = 54, padRight = 14, padTop = 28, padBottom = 26;
        const cssW = canvas.width / dpr, cssH = canvas.height / dpr;
        const plotW = cssW - padLeft - padRight, plotH = cssH - padTop - padBottom;
        const xMin = Date.UTC(2026, 0, 2, 11, 20, 0);
        const xMax = Date.UTC(2026, 0, 2, 11, 55, 0);
        const toPxX = ts => Math.round((padLeft + ((ts - xMin) / (xMax - xMin)) * plotW) * dpr);

        function countColor(ts1, ts2, rgb) {
            const x1 = toPxX(ts1), x2 = toPxX(ts2);
            const y1 = Math.round(padTop * dpr), y2 = Math.round((padTop + plotH) * dpr);
            const img = ctx.getImageData(x1, y1, Math.max(1, x2 - x1), y2 - y1).data;
            let hits = 0;
            for (let i = 0; i < img.length; i += 4) {
                if (Math.abs(img[i]-rgb[0])<35 && Math.abs(img[i+1]-rgb[1])<35 && Math.abs(img[i+2]-rgb[2])<35 && img[i+3]>180) hits++;
            }
            return hits;
        }
        const BLUE = [37, 99, 235];
        const ORANGE = [234, 88, 12];
        return {
            gapAlphaBlue: countColor(Date.UTC(2026,0,2,11,37,0), Date.UTC(2026,0,2,11,40,30), BLUE),
            gapBetaOrange: countColor(Date.UTC(2026,0,2,11,37,0), Date.UTC(2026,0,2,11,40,30), ORANGE),
            at1130Blue: countColor(Date.UTC(2026,0,2,11,29,30), Date.UTC(2026,0,2,11,30,30), BLUE),
            at1130Orange: countColor(Date.UTC(2026,0,2,11,29,30), Date.UTC(2026,0,2,11,30,30), ORANGE),
            at1150Blue: countColor(Date.UTC(2026,0,2,11,49,30), Date.UTC(2026,0,2,11,50,30), BLUE),
            at1150Orange: countColor(Date.UTC(2026,0,2,11,49,30), Date.UTC(2026,0,2,11,50,30), ORANGE)
        };
    }"""
    )
    assert pixel_proof["gapAlphaBlue"] == 0, f"Alpha bridged 6-min gap: {pixel_proof}"
    assert pixel_proof["gapBetaOrange"] > 20
    assert pixel_proof["at1130Blue"] > 10 and pixel_proof["at1130Orange"] > 10
    assert pixel_proof["at1150Blue"] > 10 and pixel_proof["at1150Orange"] > 10

    # 5. Pixel-level proof: 2-min gap (below 5-min list threshold) STILL breaks Alpha's line
    page.fill("#rangeStart", "2026-01-02T14:05")
    page.fill("#rangeEnd", "2026-01-02T14:18")
    page.click("#btnApplyRange")
    page.wait_for_timeout(150)

    pixel_proof_2m = page.evaluate(
        """() => {
        const canvas = document.getElementById("canvasTemp");
        const ctx = canvas.getContext("2d");
        const dpr = canvas.width / canvas.getBoundingClientRect().width;
        const padLeft = 54, padRight = 14, padTop = 28, padBottom = 26;
        const cssW = canvas.width / dpr, cssH = canvas.height / dpr;
        const plotW = cssW - padLeft - padRight, plotH = cssH - padTop - padBottom;
        const xMin = Date.UTC(2026, 0, 2, 14, 5, 0);
        const xMax = Date.UTC(2026, 0, 2, 14, 18, 0);
        const toPxX = ts => Math.round((padLeft + ((ts - xMin) / (xMax - xMin)) * plotW) * dpr);
        const x1 = toPxX(Date.UTC(2026, 0, 2, 14, 11, 0));
        const x2 = toPxX(Date.UTC(2026, 0, 2, 14, 12, 0));
        const y1 = Math.round(padTop * dpr), y2 = Math.round((padTop + plotH) * dpr);
        const img = ctx.getImageData(x1, y1, Math.max(1, x2 - x1), y2 - y1).data;
        let blue = 0, orange = 0;
        for (let i = 0; i < img.length; i += 4) {
            if (Math.abs(img[i]-37)<35 && Math.abs(img[i+1]-99)<35 && Math.abs(img[i+2]-235)<35 && img[i+3]>180) blue++;
            if (Math.abs(img[i]-234)<35 && Math.abs(img[i+1]-88)<35 && Math.abs(img[i+2]-12)<35 && img[i+3]>180) orange++;
        }
        return { blue, orange };
    }"""
    )
    assert pixel_proof_2m["blue"] == 0, f"Alpha bridged 2-min gap: {pixel_proof_2m}"
    assert pixel_proof_2m["orange"] > 10

    # 5b. Dynamic Avg line tests: zoom recalc, Dew Pt Avg line, gap exclusion, zero-point skip, Settings modal & toolbar toggle
    page.check("#chkAvgLine")
    page.check("#chkDew")
    page.check("#chkGaps")
    page.check("#chkComfort")

    # (a) Avg recalculates live across different zoomed windows AND includes Dew Point Avg line when Dew Pt is ON
    page.fill("#rangeStart", "2026-01-02T04:00")
    page.fill("#rangeEnd", "2026-01-02T08:00")
    page.click("#btnApplyRange")
    page.wait_for_timeout(120)
    avgs_morning = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRenderedAvgLines("canvasTemp")')
    assert len(avgs_morning) == 4, f"Expected 4 Avg lines (Temp + Dew Pt for 2 sensors), got {avgs_morning}"
    alpha_morning = next(a for a in avgs_morning if a["label"] == "Test Alpha")
    alpha_dew_morning = next(a for a in avgs_morning if a["label"] == "Test Alpha Dew")
    assert alpha_morning["avg"] > 76.5, f"Expected morning warm peak avg > 76.5, got {alpha_morning}"
    assert alpha_dew_morning["isDashed"] is True and alpha_dew_morning["tagText"] == "Dew Avg"
    for i in range(1, len(avgs_morning)):
        assert avgs_morning[i]["yLabel"] - avgs_morning[i - 1]["yLabel"] >= 15.5, (
            f"Temp/Dew Avg pills collided: {avgs_morning}"
        )

    # Unchecking Dew Point removes Dew Point Avg lines cleanly (leaving 2 Temp Avg lines)
    page.uncheck("#chkDew")
    page.wait_for_timeout(80)
    avgs_no_dew = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRenderedAvgLines("canvasTemp")')
    assert [a["label"] for a in avgs_no_dew] == ["Test Alpha", "Test Beta"], f"Expected only Temp Avg lines when Dew Pt off, got {avgs_no_dew}"
    page.check("#chkDew")
    page.wait_for_timeout(80)

    page.fill("#rangeStart", "2026-01-02T16:00")
    page.fill("#rangeEnd", "2026-01-02T20:00")
    page.click("#btnApplyRange")
    page.wait_for_timeout(120)
    avgs_evening = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRenderedAvgLines("canvasTemp")')
    alpha_evening = next(a for a in avgs_evening if a["label"] == "Test Alpha")
    assert alpha_evening["avg"] < 73.5, f"Expected evening trough avg < 73.5, got {alpha_evening}"
    assert alpha_morning["avg"] - alpha_evening["avg"] > 3.0

    # (b) Avg strictly excludes gaps (Jan 2 11:00..11:59 has 54 real readings for Alpha)
    expected_avg = sum(expected_alpha_11h) / len(expected_alpha_11h)
    page.fill("#rangeStart", "2026-01-02T11:00")
    page.fill("#rangeEnd", "2026-01-02T11:59")
    page.click("#btnApplyRange")
    page.wait_for_timeout(120)
    avgs_gap_hour = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRenderedAvgLines("canvasTemp")')
    alpha_gap_avg = next(a for a in avgs_gap_hour if a["label"] == "Test Alpha")
    assert alpha_gap_avg["count"] == 54, f"Expected 54 real readings in Avg line, got {alpha_gap_avg}"
    assert abs(alpha_gap_avg["avg"] - expected_avg) < 0.01

    # Inside Alpha's gap only (11:37..11:40): Alpha has 0 real readings -> NO Temp or Dew Avg line for Alpha, only Beta!
    page.fill("#rangeStart", "2026-01-02T11:37")
    page.fill("#rangeEnd", "2026-01-02T11:40")
    page.click("#btnApplyRange")
    page.wait_for_timeout(120)
    avgs_inside_gap = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRenderedAvgLines("canvasTemp")')
    assert [a["label"] for a in avgs_inside_gap] == ["Test Beta", "Test Beta Dew"], (
        f"Expected only Test Beta Temp & Dew Avg lines inside Alpha's gap, got {avgs_inside_gap}"
    )

    # (d) Toolbar & Settings modal toggles hide/show Avg line
    page.fill("#rangeStart", "2026-01-02T11:20")
    page.fill("#rangeEnd", "2026-01-02T11:55")
    page.click("#btnApplyRange")
    page.wait_for_timeout(100)
    assert len(page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRenderedAvgLines("canvasTemp")')) == 4
    page.click("#btnSettings")
    page.uncheck("#setShowAvgLine")
    page.click("#btnSaveSettings")
    page.wait_for_timeout(100)
    assert page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRenderedAvgLines("canvasTemp")') == []
    assert not page.locator("#chkAvgLine").is_checked()
    page.check("#chkAvgLine")
    page.wait_for_timeout(100)
    assert len(page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRenderedAvgLines("canvasTemp")')) == 4

    # 5c. Dew Point comfort band ON & VPD comfort band OFF by default + Y-axis keeps Dew Point band visible even when data sits above it
    comfort_cfg = page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().comfort")
    assert comfort_cfg["dewF"] == [50, 55], f"Unexpected default dewF: {comfort_cfg}"
    assert comfort_cfg["showDewBand"] is True
    assert comfort_cfg["showVpdBand"] is False
    assert "dew comfort 50–55°F" in page.locator("#subChartTemp").text_content()
    assert "comfort" not in page.locator("#subChartVpd").text_content().lower()

    # Verify default Dew Point band (50-55°F) stays strictly within Temp Y-axis bounds
    temp_yrange = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getChartYAxisRange("canvasTemp")')
    assert temp_yrange["yAxisMin"] <= 50 and temp_yrange["yAxisMax"] >= 55, (
        f"Dew Point band clipped off Temp Y-axis: {temp_yrange}"
    )

    # Set Dew Point band strictly below all synthetic data (42-47°F vs >50°F readings) -> Y-axis MUST expand down <= 42°F!
    page.click("#btnSettings")
    page.fill("#setDewLow", "42")
    page.fill("#setDewHigh", "47")
    page.click("#btnSaveSettings")
    page.wait_for_timeout(100)
    temp_yrange_low = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getChartYAxisRange("canvasTemp")')
    assert temp_yrange_low["yAxisMin"] <= 42, (
        f"Main Temp Y-axis clipped low Dew Point band [42,47] when data > 50°F: {temp_yrange_low}"
    )

    # Toggle VPD band ON and Dew band OFF via Settings modal (and restore dewF 50-55)
    page.click("#btnSettings")
    assert page.locator("#setShowDewBand").is_checked()
    assert not page.locator("#setShowVpdBand").is_checked()
    page.fill("#setDewLow", "50")
    page.fill("#setDewHigh", "55")
    page.uncheck("#setShowDewBand")
    page.check("#setShowVpdBand")
    page.click("#btnSaveSettings")
    page.wait_for_timeout(100)
    assert "dew comfort" not in page.locator("#subChartTemp").text_content().lower()
    assert "comfort 0.8–1.2 kpa" in page.locator("#subChartVpd").text_content().lower()

    # Restore defaults via Settings modal (Dew ON, VPD OFF)
    page.click("#btnSettings")
    page.check("#setShowDewBand")
    page.uncheck("#setShowVpdBand")
    page.click("#btnSaveSettings")
    page.wait_for_timeout(100)
    assert "dew comfort 50–55°F" in page.locator("#subChartTemp").text_content()
    assert "comfort" not in page.locator("#subChartVpd").text_content().lower()

    # 6. Honest hover readout & compact docked crosshair card strictly ABOVE chart grid (0px plot overlap, cardTop >= chartCardTop)
    box = page.locator("#canvasTemp").bounding_box()
    plot_w = box["width"] - 54 - 14

    def assert_docked_above_grid(pill, label):
        assert pill["visible"] is True, f"{label} card not visible: {pill}"
        assert pill["layout"] == "vertical" and pill["docked"] == "above-grid", f"{label} expected docked vertical card: {pill}"
        assert pill["cardBottom"] <= pill["canvasTopGridClientY"] + 0.5 and pill["y"] + pill["height"] <= pill["topGridY"] + 0.5, (
            f"{label} card intruded into chart plot area: {pill}"
        )
        assert pill["cardTop"] >= pill["chartCardTop"] - 0.5, (
            f"{label} card protruded above .chart-card (risk of clipping under sticky bar): {pill}"
        )
        assert pill["x"] >= pill["leftBound"] - 1 and pill["x"] + pill["width"] <= pill["rightBound"] + 1, (
            f"{label} card clipped horizontally outside plot bounds: {pill}"
        )

    # Left edge hover -> docked card clamps cleanly to leftBound strictly above grid
    page.mouse.move(box["x"] + 55, box["y"] + box["height"] / 2)
    page.wait_for_timeout(100)
    pill_left = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getSlidingPill("canvasTemp")')
    assert_docked_above_grid(pill_left, "Desktop left-edge")

    # Center hover at 11:38 (gap for Alpha, real reading for Beta)
    hover_x = box["x"] + 54 + (18.0 / 35.0) * plot_w
    page.mouse.move(hover_x, box["y"] + box["height"] / 2)
    page.wait_for_timeout(120)
    readout_text = page.locator("#readoutTemp").text_content()
    assert "2026-01-02 11:38" in readout_text
    assert "No reading (gap)" in readout_text
    assert "Test Beta:" in readout_text and "°F" in readout_text

    pill_mid = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getSlidingPill("canvasTemp")')
    assert_docked_above_grid(pill_mid, "Desktop mid-gap")
    assert pill_mid["x"] > pill_left["x"], f"Docked card did not track right with pointer: {pill_left} -> {pill_mid}"
    assert "11:38" in pill_mid["timestamp"] and "No reading (gap)" in pill_mid["text"], f"Gap card missing honest text: {pill_mid}"
    # Default unified ("all") mode shows Temp, Dew Pt, RH, VPD in configured order
    t_txt = pill_mid["text"]
    assert all(k in t_txt for k in ("Temp ", "Dew Pt ", "RH ", "VPD ")), f"Docked card missing metric rows: {pill_mid}"
    assert t_txt.index("Temp ") < t_txt.index("Dew Pt ") < t_txt.index("RH ") < t_txt.index("VPD "), f"Docked card metric order wrong: {pill_mid}"
    # Non-hovered chart (#canvasRh) stays clean with slim synced value-only horizontal pill (no repeated timestamp)
    pill_rh_sync = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getSlidingPill("canvasRh")')
    assert pill_rh_sync["visible"] is True and pill_rh_sync["mode"] == "value-only" and pill_rh_sync["layout"] == "horizontal", (
        f"Non-hovered RH pill should be slim value-only horizontal pill: {pill_rh_sync}"
    )
    assert "11:38" not in pill_rh_sync["text"] and "No reading (gap)" in pill_rh_sync["text"] and "%" in pill_rh_sync["text"], (
        f"Non-hovered RH pill text unexpected: {pill_rh_sync}"
    )

    # Filter-aware crosshair card: unchecking VPD & Dew Pt in Filters automatically removes them from the crosshair readout!
    page.uncheck("#chkVpd")
    page.uncheck("#chkDew")
    page.wait_for_timeout(100)
    page.mouse.move(hover_x, box["y"] + box["height"] / 2)
    page.wait_for_timeout(100)
    pill_filtered = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getSlidingPill("canvasTemp")')
    assert_docked_above_grid(pill_filtered, "Desktop filtered")
    assert "Temp " in pill_filtered["text"] and "RH " in pill_filtered["text"]
    assert "VPD " not in pill_filtered["text"] and "Dew Pt " not in pill_filtered["text"], (
        f"Unchecked Filters metrics should be omitted from crosshair card: {pill_filtered}"
    )
    page.check("#chkVpd")
    page.check("#chkDew")
    page.wait_for_timeout(80)

    # Customize metric order in Settings modal: move Dew Point above Temp & uncheck VPD
    page.click("#btnSettings")
    page.wait_for_selector("#settingsModal.open")
    page.locator('#setPillMetricsList button[data-move="up"][data-metric="dew"]').click()
    page.locator('#setPillMetricsList input[value="vpd"]').uncheck()
    page.click("#btnSaveSettings")
    page.wait_for_timeout(100)
    page.mouse.move(hover_x, box["y"] + box["height"] / 2)
    page.wait_for_timeout(100)
    pill_reordered = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getSlidingPill("canvasTemp")')
    assert_docked_above_grid(pill_reordered, "Desktop reordered")
    assert "Dew Pt " in pill_reordered["text"] and "Temp " in pill_reordered["text"] and "RH " in pill_reordered["text"]
    assert "VPD " not in pill_reordered["text"], f"Unchecked VPD should be omitted from docked card: {pill_reordered}"
    assert pill_reordered["text"].index("Dew Pt ") < pill_reordered["text"].index("Temp "), f"Reordered Dew Pt should precede Temp: {pill_reordered}"

    # Switch to per-chart mode -> Temp card STILL includes Dew Point, RH shows timestamp + RH
    page.click("#btnSettings")
    page.wait_for_selector("#settingsModal.open")
    page.select_option("#setPillMode", "per-chart")
    page.click("#btnSaveSettings")
    page.wait_for_timeout(100)
    page.mouse.move(hover_x, box["y"] + box["height"] / 2)
    page.wait_for_timeout(100)
    pill_temp_per = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getSlidingPill("canvasTemp")')
    pill_rh_per = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getSlidingPill("canvasRh")')
    assert "11:38" in pill_temp_per["text"] and "Dew Pt " in pill_temp_per["text"] and "RH " not in pill_temp_per["text"], (
        f"Per-chart Temp card must include Temp + Dew Pt without RH: {pill_temp_per}"
    )
    assert "11:38" in pill_rh_per["text"] and "%" in pill_rh_per["text"], f"Per-chart RH pill must include timestamp + RH: {pill_rh_per}"

    # Switch layout to "horizontal" -> verify classic top-strip horizontal pill strictly above plot grid (y + h <= 25)
    page.click("#btnSettings")
    page.wait_for_selector("#settingsModal.open")
    page.select_option("#setPillMode", "all")
    page.select_option("#setPillLayout", "horizontal")
    page.locator('#setPillMetricsList button[data-move="up"][data-metric="temp"]').click()
    page.locator('#setPillMetricsList input[value="vpd"]').check()
    page.click("#btnSaveSettings")
    page.wait_for_timeout(100)
    page.mouse.move(hover_x, box["y"] + box["height"] / 2)
    page.wait_for_timeout(100)
    pill_horiz = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getSlidingPill("canvasTemp")')
    assert pill_horiz["visible"] is True and pill_horiz["layout"] == "horizontal"
    assert pill_horiz["y"] < 28 and pill_horiz["y"] + pill_horiz["height"] <= 25, f"Horizontal pill intruded into plot grid: {pill_horiz}"
    assert all(k in pill_horiz["text"] for k in ("Temp ", "Dew ", "RH ", "VPD "))

    # Restore default vertical docked layout
    page.click("#btnSettings")
    page.wait_for_selector("#settingsModal.open")
    page.select_option("#setPillLayout", "vertical")
    page.click("#btnSaveSettings")
    page.wait_for_timeout(100)

    # Right edge hover -> docked card tracks right and stays strictly clamped inside rightBound & above grid
    page.mouse.move(box["x"] + 54 + plot_w - 1, box["y"] + box["height"] / 2)
    page.wait_for_timeout(100)
    pill_right = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getSlidingPill("canvasTemp")')
    assert_docked_above_grid(pill_right, "Desktop right-edge")
    assert pill_right["x"] > pill_mid["x"], f"Docked card did not track right toward rightBound: {pill_mid} -> {pill_right}"

    # 6b. Toggleable Cumulative & Day-by-Day Running Average overlay + crosshair dot & value + Raw lines toggle + 1-tap mode switcher
    assert page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRenderedRunningAvg("canvasTemp")') == [], (
        "Running avg overlay should be OFF by default"
    )
    page.check("#chkRunningAvg")
    page.wait_for_timeout(100)
    run_temp = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRenderedRunningAvg("canvasTemp")')
    run_rh = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRenderedRunningAvg("canvasRh")')
    run_vpd = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRenderedRunningAvg("canvasVpd")')
    assert len(run_temp) == 4 and len(run_rh) == 2 and len(run_vpd) == 2, (
        f"Expected running avg on Temp+Dew (4), RH (2), VPD (2); got {len(run_temp)}, {len(run_rh)}, {len(run_vpd)}"
    )
    alpha_run = next(s for s in run_temp if s["label"] == "Test Alpha" and s["metric"] == "temp")
    beta_run = next(s for s in run_temp if s["label"] == "Test Beta" and s["metric"] == "temp")
    assert alpha_run["mode"] == "cumulative"
    # Active window 11:20–11:55 contains Test Alpha's 6m gap (11:36–11:41) -> MUST break into 2 separate segments (never bridge gap!)
    assert alpha_run["segmentCount"] == 2, f"Alpha cumulative running avg bridged gap! {alpha_run}"
    assert beta_run["segmentCount"] == 1, f"Continuous Beta should have 1 segment: {beta_run}"
    seg0, seg1 = alpha_run["segments"][0], alpha_run["segments"][1]
    assert seg0["endTs"] < seg1["startTs"] - 5 * 60000, f"Gap break missing between Alpha running avg segments: {alpha_run}"

    # Hover at 11:38 (Alpha in gap, Beta live) with Running avg ON -> bullseye dot ONLY for Beta (skipped inside Alpha's gap!) + Run Avg value in card
    page.mouse.move(hover_x, box["y"] + box["height"] / 2)
    page.wait_for_timeout(100)
    run_dots_gap = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRunningAvgHoverDots("canvasTemp")')
    assert len(run_dots_gap) == 2, f"Expected 2 Running Avg hover dots for Beta (Temp & Dew) and 0 for Alpha in gap: {run_dots_gap}"
    assert all("Test Beta" in d["label"] for d in run_dots_gap), f"Must NOT draw Running Avg dot inside Alpha's gap: {run_dots_gap}"
    pill_with_run = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getSlidingPill("canvasTemp")')
    assert_docked_above_grid(pill_with_run, "Desktop with Run Avg")
    assert "Run Avg " in pill_with_run["text"] and "No reading (gap)" in pill_with_run["text"], (
        f"Crosshair card missing Run Avg value or honest gap text: {pill_with_run}"
    )
    assert "Run Avg " in page.locator("#readoutTemp").text_content(), "Readout bar should also include Run Avg value"

    # Uncheck "Raw lines" -> hides raw curves while keeping Running Avg curves & hover dots visible!
    page.uncheck("#chkRawLines")
    page.wait_for_timeout(100)
    draw_state_off = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getChartDrawState("canvasTemp")')
    assert draw_state_off["rawLinesDrawn"] is False and draw_state_off["runningAvgCount"] == 4, (
        f"Unchecking Raw lines must hide raw lines while keeping Running Avg: {draw_state_off}"
    )
    page.mouse.move(hover_x, box["y"] + box["height"] / 2)
    page.wait_for_timeout(80)
    assert len(page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRunningAvgHoverDots("canvasTemp")')) == 2
    pill_raw_off = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getSlidingPill("canvasTemp")')
    assert_docked_above_grid(pill_raw_off, "Desktop Raw lines OFF")
    assert "Run Avg " in pill_raw_off["text"]
    page.check("#chkRawLines")
    page.wait_for_timeout(80)
    assert page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getChartDrawState("canvasTemp")["rawLinesDrawn"]') is True

    # Cumulative final value must equal exact real-reading mean over [11:20, 11:55]
    alpha_slice_avg = page.evaluate(
        """() => {
        const api = window.__SENSOR_ANALYZER_TEST__;
        const s = api.getState().sensors.get("Test Alpha");
        const valsF = Array.from(s.tempC, c => c * 9/5 + 32);
        return api.computeStatsForSlice(s.ts, valsF, Date.UTC(2026,0,2,11,20,0), Date.UTC(2026,0,2,11,55,0), 60).avg;
    }"""
    )
    assert abs(alpha_run["lastVal"] - alpha_slice_avg) < 0.01, (
        f"Cumulative final value {alpha_run['lastVal']} != exact slice avg {alpha_slice_avg}"
    )

    # Zooming into post-gap sub-range (11:42–11:55) recalculates cumulative running avg live with 1 contiguous segment
    page.fill("#rangeStart", "2026-01-02T11:42")
    page.fill("#rangeEnd", "2026-01-02T11:55")
    page.click("#btnApplyRange")
    page.wait_for_timeout(100)
    run_zoom = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRenderedRunningAvg("canvasTemp")')
    alpha_zoom = next(s for s in run_zoom if s["label"] == "Test Alpha" and s["metric"] == "temp")
    assert alpha_zoom["segmentCount"] == 1 and alpha_zoom["pointCount"] == 14, f"Zoomed running avg did not recalculate: {alpha_zoom}"

    # 1-tap mode switch in Filters (#selRunningAvgMode -> "daily") over full 2-day ALL range without opening Settings!
    page.click('button[data-preset="ALL"]')
    page.select_option("#selRunningAvgMode", "daily")
    page.wait_for_timeout(120)
    run_daily = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRenderedRunningAvg("canvasTemp")')
    alpha_daily = next(s for s in run_daily if s["label"] == "Test Alpha" and s["metric"] == "temp")
    assert alpha_daily["mode"] == "daily" and len(alpha_daily["dailyStats"]) == 2, f"Expected 2 calendar days in daily avg: {alpha_daily}"
    # Day 1 (Jan 1) + Day 2 split by gaps -> at least 3 segments, never bridging midnight or gaps
    assert alpha_daily["segmentCount"] >= 3, f"Daily avg should break at midnight and gaps: {alpha_daily}"
    # Hover in Daily mode -> shows Day Avg value in docked card & renders Daily Avg hover dots!
    page.mouse.move(box["x"] + 54 + plot_w * 0.25, box["y"] + box["height"] / 2)
    page.wait_for_timeout(100)
    pill_day = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getSlidingPill("canvasTemp")')
    assert_docked_above_grid(pill_day, "Desktop Daily Avg hover")
    assert "Day Avg " in pill_day["text"], f"Expected Day Avg value in crosshair card in daily mode: {pill_day}"
    day_dots = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRunningAvgHoverDots("canvasTemp")')
    assert len(day_dots) == 4 and all(d["mode"] == "daily" for d in day_dots), f"Expected 4 daily hover dots: {day_dots}"

    # 6c. Distinct default line colors (Raw Temp, Dew Point, Running/Daily Avg, Horizontal Avg) + on-the-fly Filters Colors picker
    draw_colors = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getChartDrawState("canvasTemp").seriesColors')
    alpha_temp_col = next(s for s in draw_colors if s["label"] == "Test Alpha" and s["metric"] == "temp")
    alpha_dew_col = next(s for s in draw_colors if s["label"] == "Test Alpha Dew" and s["metric"] == "dew")
    assert alpha_temp_col["color"] == "#2563eb", f"Expected default Sensor 1 raw blue, got {alpha_temp_col}"
    assert alpha_dew_col["color"] == "#0891b2", f"Expected default Dew Point teal, got {alpha_dew_col}"
    assert alpha_temp_col["runColor"] == "#9333ea", f"Expected default Running Avg purple, got {alpha_temp_col}"
    assert alpha_temp_col["avgColor"] == "#d97706", f"Expected default Horizontal Avg amber, got {alpha_temp_col}"
    assert len({alpha_temp_col["color"], alpha_dew_col["color"], alpha_temp_col["runColor"], alpha_temp_col["avgColor"]}) == 4, (
        "All 4 line roles (Raw, Dew Point, Running Avg, Horizontal Avg) must have distinct default colors"
    )
    assert any(d["label"] == "Test Alpha" and d["color"] == "#9333ea" for d in day_dots), (
        f"Running Avg hover bullseye dot must use role color #9333ea: {day_dots}"
    )

    # Open inline Filters Colors tray, customize role colors live, verify chart updates, then 1-click Reset colors
    assert page.locator("#colorsTray").is_hidden()
    page.click("#btnToggleColors")
    assert page.locator("#colorsTray").is_visible()
    page.fill("#pickColorRunAvg", "#16a34a")
    page.dispatch_event("#pickColorRunAvg", "input")
    page.fill("#pickColorAvgLine", "#dc2626")
    page.dispatch_event("#pickColorAvgLine", "input")
    page.fill("#pickColorDew", "#0284c7")
    page.dispatch_event("#pickColorDew", "input")
    page.wait_for_timeout(100)
    custom_run = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRenderedRunningAvg("canvasTemp")')
    custom_avgs = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRenderedAvgLines("canvasTemp")')
    custom_series = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getChartDrawState("canvasTemp").seriesColors')
    assert next(s for s in custom_run if s["label"] == "Test Alpha" and s["metric"] == "temp")["color"] == "#16a34a"
    assert next(a for a in custom_avgs if a["label"] == "Test Alpha" and a["metric"] == "temp")["color"] == "#dc2626"
    assert next(s for s in custom_series if s["label"] == "Test Alpha Dew")["color"] == "#0284c7"

    page.click("#btnResetColors")
    page.wait_for_timeout(100)
    reset_series = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getChartDrawState("canvasTemp").seriesColors')
    reset_alpha = next(s for s in reset_series if s["label"] == "Test Alpha" and s["metric"] == "temp")
    reset_dew = next(s for s in reset_series if s["label"] == "Test Alpha Dew")
    assert reset_alpha["runColor"] == "#9333ea" and reset_alpha["avgColor"] == "#d97706" and reset_dew["color"] == "#0891b2", (
        f"Reset colors failed to restore defaults: {reset_alpha} / {reset_dew}"
    )
    page.click("#btnToggleColors")
    assert page.locator("#colorsTray").is_hidden()

    day_check = page.evaluate(
        """() => {
        const api = window.__SENSOR_ANALYZER_TEST__;
        const s = api.getState().sensors.get("Test Alpha");
        const valsF = Array.from(s.tempC, c => c * 9/5 + 32);
        return api.computeStatsForSlice(s.ts, valsF, Date.UTC(2026,0,1,0,0,0), Date.UTC(2026,0,1,23,59,0), 60).avg;
    }"""
    )
    assert abs(alpha_daily["dailyStats"][0]["avg"] - day_check) < 0.01, (
        f"Day 1 daily avg {alpha_daily['dailyStats'][0]['avg']} != exact Day 1 mean {day_check}"
    )

    # Restore Running avg OFF & cumulative mode via Filters controls
    page.select_option("#selRunningAvgMode", "cumulative")
    page.uncheck("#chkRunningAvg")
    page.wait_for_timeout(100)
    assert page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRenderedRunningAvg("canvasTemp")') == []

    # 7. Honest stats (strictly real readings only) + pinned Stats Sensor/Metric & sticky tabs on scroll
    page.fill("#rangeStart", "2026-01-02T11:00")
    page.fill("#rangeEnd", "2026-01-02T11:59")
    page.click("#btnApplyRange")
    page.click("#tabStats")
    page.wait_for_timeout(120)
    assert page.locator("#statsStickyControls").is_visible(), "Pinned Stats Sensor/Metric bar must be visible on Stats tab"
    assert page.evaluate("() => document.getElementById('rangeControls').contains(document.getElementById('statsStickyControls'))"), (
        "Stats Sensor/Metric controls must live inside sticky #rangeControls"
    )
    page.evaluate("() => window.scrollTo(0, 600)")
    page.wait_for_timeout(80)
    stats_pin = page.evaluate(
        """() => {
        const bar = document.getElementById('rangeControls').getBoundingClientRect();
        const tabs = document.getElementById('tabsBar').getBoundingClientRect();
        const sc = document.getElementById('statsStickyControls').getBoundingClientRect();
        return { barTop: bar.top, barBottom: bar.bottom, tabsTop: tabs.top, scTop: sc.top, scBottom: sc.bottom };
    }"""
    )
    assert -1 <= stats_pin["barTop"] <= 2 and stats_pin["tabsTop"] <= 14, f"Tabs bar not pinned on Stats desktop scroll: {stats_pin}"
    assert stats_pin["scTop"] >= stats_pin["barTop"] - 1 and stats_pin["scBottom"] <= stats_pin["barBottom"] + 2, (
        f"Stats Sensor/Metric controls did not stay pinned inside sticky bar on desktop scroll: {stats_pin}"
    )
    # Verify all 4 metrics render side-by-side by default in By Hour & By Day tables, and pinned checkboxes toggle live while scrolled!
    hour_cols_all = page.evaluate('() => Array.from(document.querySelectorAll("#statsHourTable th[data-stats-col]")).map(el => el.dataset.statsCol)')
    day_cols_all = page.evaluate('() => Array.from(document.querySelectorAll("#statsDayTable th[data-stats-col]")).map(el => el.dataset.statsCol)')
    assert hour_cols_all == ["temp", "rh", "dew", "vpd"], f"Expected 4 side-by-side metrics in By Hour, got {hour_cols_all}"
    assert day_cols_all == ["temp", "rh", "dew", "vpd"], f"Expected 4 side-by-side metrics in By Day, got {day_cols_all}"
    assert page.locator("#statsOverallGrid [data-stats-overall-metric]").count() == 4
    assert "kPa" in page.locator("#statsHourTable").text_content() and "%" in page.locator("#statsHourTable").text_content()

    # Toggle off Dew Pt & VPD while scrolled down -> only Temp & RH remain side-by-side
    page.uncheck("#chkStatsDew")
    page.uncheck("#chkStatsVpd")
    page.wait_for_timeout(60)
    hour_cols_2 = page.evaluate('() => Array.from(document.querySelectorAll("#statsHourTable th[data-stats-col]")).map(el => el.dataset.statsCol)')
    day_cols_2 = page.evaluate('() => Array.from(document.querySelectorAll("#statsDayTable th[data-stats-col]")).map(el => el.dataset.statsCol)')
    assert hour_cols_2 == ["temp", "rh"] and day_cols_2 == ["temp", "rh"], f"Expected Temp+RH side-by-side, got {hour_cols_2}/{day_cols_2}"

    # Toggle off Temp -> single-metric RH mode restores visual Range bar on By Hour of Day
    page.uncheck("#chkStatsTemp")
    page.wait_for_timeout(60)
    assert page.locator("#statsHourTable .range-bar-track").count() >= 1, "Single-metric Stats mode must render visual Range bar"
    assert "%" in page.locator("#statsHourTable").text_content()

    # Guard: cannot uncheck the last active metric
    page.click("#chkStatsRh")
    page.wait_for_timeout(60)
    assert page.locator("#chkStatsRh").is_checked(), "Must keep at least one Stats metric checked"

    # Restore all 4 metrics checked
    page.check("#chkStatsTemp")
    page.check("#chkStatsDew")
    page.check("#chkStatsVpd")
    page.wait_for_timeout(60)
    page.evaluate("() => window.scrollTo(0, 0)")

    stats_check = page.evaluate(
        """() => {
        const api = window.__SENSOR_ANALYZER_TEST__;
        const alpha = api.getState().sensors.get("Test Alpha");
        const valsF = Array.from(alpha.tempC, c => c * 9/5 + 32);
        return api.computeStatsForSlice(alpha.ts, valsF, Date.UTC(2026,0,2,11,0,0), Date.UTC(2026,0,2,11,59,0), 60);
    }"""
    )
    assert stats_check["count"] == 54
    assert abs(stats_check["avg"] - expected_avg) < 0.01

    # 8. Gaps tab list & threshold filter
    page.click("#tabGaps")
    page.wait_for_timeout(120)
    gaps_text = page.locator("#gapsTableWrap").text_content()
    assert "2026-01-02 11:36" in gaps_text and "2026-01-02 11:41" in gaps_text and "6 min" in gaps_text
    assert "14:11" not in gaps_text
    page.click('[data-gap-quick="1"]')
    page.wait_for_timeout(80)
    assert "14:11" in page.locator("#gapsTableWrap").text_content()
    page.click('[data-gap-quick="5"]')

    # 9. Compare Dates: sticky bar + tabs bar stay pinned on scroll, All renders 4 charts + Dew Point band visible on Y-axis + Avg lines + sliding pill
    page.click("#tabCompare")
    page.wait_for_timeout(120)
    assert page.locator("#compareFiltersPanel").is_hidden(), "Compare Dates pickers panel should start collapsed"
    assert page.locator("#cmpActiveSensorLabel").text_content().strip() == "Test Alpha"
    assert "–" in page.locator("#cmpActiveL1Label").text_content()
    assert "–" in page.locator("#cmpActiveL2Label").text_content()
    assert page.evaluate("() => document.getElementById('compareStickyBar').contains(document.getElementById('tabsBar'))"), (
        "Tabs bar must reparent into #compareStickyBar on Compare Dates tab"
    )

    # Verify Compare Dates sticky bar & tabs bar stay pinned on desktop scroll
    page.evaluate("() => window.scrollTo(0, 600)")
    page.wait_for_timeout(80)
    cmp_sticky_desktop = page.evaluate(
        """() => ({
        barTop: document.getElementById('compareStickyBar').getBoundingClientRect().top,
        tabsTop: document.getElementById('tabsBar').getBoundingClientRect().top
    })"""
    )
    assert -1 <= cmp_sticky_desktop["barTop"] <= 2 and cmp_sticky_desktop["tabsTop"] <= 14, (
        f"Compare Dates sticky bar / tabs did not stay pinned on desktop scroll: {cmp_sticky_desktop}"
    )
    page.evaluate("() => window.scrollTo(0, 0)")

    # Expand Dates / Metric panel to change sensor/dates
    page.click("#btnToggleCompareFilters")
    assert page.locator("#compareFiltersPanel").is_visible()
    assert "Dew Pt" in page.locator("#optCmpMetricAll").text_content()
    page.select_option("#cmpSensor", "Test Alpha")
    page.fill("#cmpL1Start", "2026-01-02T11:20")
    page.fill("#cmpL1End", "2026-01-02T11:55")
    page.dispatch_event("#cmpL1End", "change")
    page.click("#btnCmpPrevDay")
    page.wait_for_timeout(150)

    assert "11:20 – 11:55" in page.locator("#cmpActiveL1Label").text_content()
    assert "11:20 – 11:55" in page.locator("#cmpActiveL2Label").text_content()

    cmp_canvas_ids = page.evaluate(
        '() => Array.from(document.querySelectorAll("#compareChartsStack canvas")).map(c => c.id)'
    )
    assert cmp_canvas_ids == ["cmpCanvas_temp", "cmpCanvas_rh", "cmpCanvas_dew", "cmpCanvas_vpd"], (
        f"Compare Dates All should render 4 charts in default order, got {cmp_canvas_ids}"
    )
    assert "comfort 50–55°F" in page.locator("#cmpSub_dew").text_content()
    assert "comfort" not in page.locator("#cmpSub_vpd").text_content().lower()

    # Verify Compare Dates Dew Point chart Y-axis includes 50-55°F band even though Alpha Dew Pt sits ~54-57°F
    cmp_dew_yrange = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getChartYAxisRange("cmpCanvas_dew")')
    assert cmp_dew_yrange["yAxisMin"] <= 50 and cmp_dew_yrange["yAxisMax"] >= 55, (
        f"Compare Dates Dew Point band clipped off Y-axis: {cmp_dew_yrange}"
    )

    # Verify Compare Dates renders BOTH Line 1 & Line 2 Avg lines and prevents overlapping left-axis pills!
    cmp_avgs = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRenderedAvgLines("cmpCanvas_temp")')
    assert len(cmp_avgs) == 2, f"Expected Line 1 & Line 2 Avg lines in Compare Dates, got {cmp_avgs}"
    assert set(a["label"] for a in cmp_avgs) == {"Line 1", "Line 2"}
    assert abs(cmp_avgs[1]["yLabel"] - cmp_avgs[0]["yLabel"]) >= 15.5, f"Compare Dates Avg pills overlapped: {cmp_avgs}"

    # Verify Compare Dates toolbar toggle hides/shows both Avg lines
    page.uncheck("#chkCmpAvgLine")
    page.wait_for_timeout(80)
    assert page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRenderedAvgLines("cmpCanvas_temp")') == []
    page.check("#chkCmpAvgLine")
    page.wait_for_timeout(80)
    assert len(page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRenderedAvgLines("cmpCanvas_temp")')) == 2

    # Collapse Dates / Metric panel back
    page.click("#btnToggleCompareFilters")
    assert page.locator("#compareFiltersPanel").is_hidden()

    cbox = page.locator("#cmpCanvas_temp").bounding_box()
    chover_x = cbox["x"] + 54 + (18.0 / 35.0) * (cbox["width"] - 54 - 14)
    page.mouse.move(chover_x, cbox["y"] + cbox["height"] / 2)
    page.wait_for_timeout(120)
    cmp_readout = page.locator("#cmpReadout_temp").text_content()
    assert "+18m" in cmp_readout and "No reading (gap)" in cmp_readout
    assert "2026-01-01 11:38" in cmp_readout

    cmp_pill = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getSlidingPill("cmpCanvas_temp")')
    assert cmp_pill["visible"] is True and cmp_pill["y"] < 28, f"Compare sliding pill missing or misplaced: {cmp_pill}"
    assert "+18m" in cmp_pill["text"] and "No reading (gap)" in cmp_pill["text"], f"Compare sliding pill text wrong: {cmp_pill}"
    assert cmp_pill["x"] >= cmp_pill["leftBound"] and cmp_pill["x"] + cmp_pill["width"] <= cmp_pill["rightBound"]

    # 10. Units toggle (°F <-> °C)
    page.click("#btnUnitC")
    page.wait_for_timeout(80)
    assert "°C" in page.locator("#cmpSummaryTable").text_content()
    assert "°C" in page.locator("#cmpSub_dew").text_content()
    page.click("#btnUnitF")

    # 11. Mobile layout (390x844): sticky bars + tabs stay pinned on Charts, Compare Dates & Stats, 0px horizontal overflow, sliding pill clamped
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(120)

    # Check Compare Dates mobile sticky bar & 0px overflow first while on Compare Dates
    cmp_mob_overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
    assert cmp_mob_overflow <= 1, f"Compare Dates mobile horizontal overflow: {cmp_mob_overflow}px"
    page.evaluate("() => window.scrollTo(0, 500)")
    page.wait_for_timeout(80)
    cmp_sticky_mobile = page.evaluate(
        """() => ({
        barTop: document.getElementById('compareStickyBar').getBoundingClientRect().top,
        tabsTop: document.getElementById('tabsBar').getBoundingClientRect().top
    })"""
    )
    assert -1 <= cmp_sticky_mobile["barTop"] <= 2 and cmp_sticky_mobile["tabsTop"] <= 14, (
        f"Compare Dates sticky bar / tabs did not stay pinned on mobile scroll: {cmp_sticky_mobile}"
    )
    # Tap Stats tab directly from the sticky tab bar while scrolled down on mobile!
    page.click("#tabStats")
    page.wait_for_timeout(120)
    stats_mob_overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
    assert stats_mob_overflow <= 1, f"Stats mobile horizontal overflow: {stats_mob_overflow}px"
    page.evaluate("() => window.scrollTo(0, 500)")
    page.wait_for_timeout(80)
    stats_mob_pin = page.evaluate(
        """() => {
        const bar = document.getElementById('rangeControls').getBoundingClientRect();
        const tabs = document.getElementById('tabsBar').getBoundingClientRect();
        const sc = document.getElementById('statsStickyControls').getBoundingClientRect();
        return { barTop: bar.top, barBottom: bar.bottom, tabsTop: tabs.top, scBottom: sc.bottom };
    }"""
    )
    assert -1 <= stats_mob_pin["barTop"] <= 2 and stats_mob_pin["tabsTop"] <= 14 and stats_mob_pin["scBottom"] <= stats_mob_pin["barBottom"] + 2, (
        f"Stats sticky bar / tabs / pickers did not stay pinned on mobile scroll: {stats_mob_pin}"
    )
    page.evaluate("() => window.scrollTo(0, 0)")

    page.click("#tabCharts")
    page.click("#btnToggleFilters")  # collapse Filters back to compact state
    page.wait_for_timeout(150)
    assert page.locator("#filtersPanel").is_hidden()
    overflow_collapsed = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
    assert overflow_collapsed <= 1, f"Mobile horizontal overflow (collapsed): {overflow_collapsed}px"

    # Scroll down on mobile and assert sticky bar, tabs bar AND inline Summary strip stay pinned at top
    page.evaluate("() => window.scrollTo(0, 450)")
    page.wait_for_timeout(80)
    mob_sticky = page.evaluate(
        """() => {
        const bar = document.getElementById('rangeControls').getBoundingClientRect();
        const tabs = document.getElementById('tabsBar').getBoundingClientRect();
        const sum = document.getElementById('summarySection').getBoundingClientRect();
        return { barTop: bar.top, barBottom: bar.bottom, tabsTop: tabs.top, sumTop: sum.top, sumBottom: sum.bottom };
    }"""
    )
    assert -1 <= mob_sticky["barTop"] <= 2 and mob_sticky["tabsTop"] <= 14, f"Sticky bar / tabs did not stay pinned on mobile scroll: {mob_sticky}"
    assert mob_sticky["sumTop"] >= mob_sticky["barTop"] and mob_sticky["sumBottom"] <= mob_sticky["barBottom"] + 2, (
        f"Inline Summary strip did not stay frozen inside mobile sticky bar: {mob_sticky}"
    )
    page.evaluate("() => window.scrollTo(0, 0)")

    # Mobile hover docked crosshair card stays strictly ABOVE chart grid and INSIDE .chart-card (0px plot overlap)
    mbox = page.locator("#canvasTemp").bounding_box()
    page.mouse.move(mbox["x"] + mbox["width"] - 20, mbox["y"] + mbox["height"] / 2)
    page.wait_for_timeout(100)
    mob_pill = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getSlidingPill("canvasTemp")')
    assert_docked_above_grid(mob_pill, "Mobile 390x844")

    # Expand Filters + Colors tray & Account drawer on mobile and verify still 0px horizontal overflow
    page.click("#btnToggleFilters")
    page.click("#btnToggleColors")
    page.click("#btnAccountDrawer")
    page.wait_for_timeout(100)
    overflow_expanded = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
    assert overflow_expanded <= 1, f"Mobile horizontal overflow (expanded): {overflow_expanded}px"
    page.click("#btnToggleColors")
    page.click("#btnToggleFilters")
    page.click("#btnAccountDrawer")

    tab_bg = page.eval_on_selector("#tabCharts", "el => getComputedStyle(el).backgroundColor")
    assert tab_bg == "rgb(15, 23, 42)", f"Active tab background broken on hover: {tab_bg}"
    mob_avgs = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRenderedAvgLines("canvasTemp")')
    assert len(mob_avgs) == 4
    for i in range(1, len(mob_avgs)):
        assert mob_avgs[i]["yLabel"] - mob_avgs[i - 1]["yLabel"] >= 15.5

    assert not console_errors, f"Local test console/JS errors: {console_errors}"
    context.close()


def run_mocked_drive_backend_tests(browser, csv_contents):
    """Test multi-user Google Sign-In + batched Apps Script loading + Sheet settings + Access enforcement."""
    console_errors = []
    batch_calls = []

    file_records = {
        "id_a1": ("Test Alpha_export_202601020600.csv", csv_contents["Test Alpha_export_202601020600.csv"]),
        "id_a2": ("Test Alpha_export_202601022359.csv", csv_contents["Test Alpha_export_202601022359.csv"]),
        "id_b1": ("Test Beta_export_202601022359.csv", csv_contents["Test Beta_export_202601022359.csv"]),
    }

    cors_headers = {"Access-Control-Allow-Origin": "*"}

    def mock_apps_script_route(route):
        req = json.loads(route.request.post_data or "{}")
        action = req.get("action")
        token = req.get("idToken")

        if token == "mock_token_denied":
            route.fulfill(
                status=200,
                headers=cors_headers,
                content_type="application/json",
                body=json.dumps({
                    "ok": False,
                    "code": "ACCESS_DENIED",
                    "error": "Access denied for intruder@example.com. Ask the owner to add your email."
                }),
            )
            return

        if token == "mock_token_restricted":
            allowed_ids = ["id_a1", "id_a2"]
            user_obj = {
                "email": "bob@example.com",
                "name": "Bob Viewer",
                "role": "viewer",
                "restrictedSensors": ["Test Alpha"],
            }
        else:
            allowed_ids = ["id_a1", "id_a2", "id_b1"]
            user_obj = {
                "email": "owner@example.com",
                "name": "Owner",
                "role": "admin",
                "restrictedSensors": None,
            }

        if action == "init":
            route.fulfill(
                status=200,
                headers=cors_headers,
                content_type="application/json",
                body=json.dumps({
                    "ok": True,
                    "user": user_obj,
                    "settings": {
                        "text.title": "Platts Sensor Dashboard",
                        "gap.listMinMinutes": 2,
                        "avgLine.enabled": "false",
                        "layout.summaryCollapsed": "true",
                        "layout.compareFiltersCollapsed": "false",
                        "chartOrder.charts": "vpd,rh,temp",
                        "chartOrder.compare": "dew,vpd,temp,rh",
                        "comfort.showVpdBand": "true",
                        "comfort.showDewBand": "false",
                        "sensorNames.Test Alpha": "Hallway Alpha",
                        "ventCycles.ventSensors": "Test Beta",
                        "ventCycles.compareSensor": "Hallway Alpha",
                        "ventCycles.startDropPerMinF": 2.2,
                        "showRawLines": "false",
                        "runningAvg.enabled": "true",
                        "runningAvg.mode": "daily",
                        "crosshairPill.mode": "per-chart",
                        "crosshairPill.layout": "horizontal",
                        "crosshairPill.metrics": "dew,temp,rh",
                        "colors.dewPoint": "#0284c7",
                        "colors.runningAvg": "#e11d48",
                        "colors.avgLine": "#0f766e",
                        "statsMetrics": "temp,dew",
                    },
                    "files": [
                        {"id": fid, "name": file_records[fid][0], "size": len(file_records[fid][1])}
                        for fid in allowed_ids
                    ],
                }),
            )
            return

        if action == "batch":
            batch_calls.append(req.get("fileIds", []))
            out_files = []
            for fid in req.get("fileIds", []):
                if fid in allowed_ids:
                    name, content = file_records[fid]
                    out_files.append({"id": fid, "name": name, "content": content})
            route.fulfill(
                status=200,
                headers=cors_headers,
                content_type="application/json",
                body=json.dumps({"ok": True, "files": out_files, "skipped": []}),
            )
            return

        route.fulfill(status=400, headers=cors_headers, content_type="application/json", body='{"ok":false}')

    context = browser.new_context(viewport={"width": 1280, "height": 900})
    page = context.new_page()
    page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
    page.on("pageerror", lambda err: console_errors.append(str(err)))
    page.route("https://accounts.google.com/**", lambda route: route.fulfill(status=200, content_type="application/javascript", body=""))
    page.route("https://script.google.com/macros/s/**", mock_apps_script_route)
    page.route(MOCK_WEBAPP_URL, mock_apps_script_route)

    page.goto(INDEX_URL)
    # Configure mocked backend (batchMaxFiles=2 forces 2 separate batch requests for 3 files)
    page.evaluate(
        """(url) => {
        window.__SENSOR_ANALYZER_TEST__.configureBackendForTest({
            clientId: "mock-client.apps.googleusercontent.com",
            webAppUrl: url,
            batchMaxFiles: 2
        });
    }""",
        MOCK_WEBAPP_URL,
    )

    # Sign-in box should appear when backend is configured
    assert page.locator("#driveSignInBox").is_visible()

    # Case A: Unauthorized user -> error banner shown, zero sensors loaded, zero storage written
    page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.handleGoogleCredentialResponse({ credential: "mock_token_denied" })')
    page.wait_for_selector("#authErrorBanner:not(.hidden)")
    assert "Access denied" in page.locator("#authErrorText").text_content()
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getState().sensors.size") == 0
    assert page.evaluate("() => window.localStorage.length + window.sessionStorage.length") == 0

    # Case B: Authorized full-access user -> batched load, Sheet settings override code defaults, ONLY auth token in sessionStorage (zero readings on device)
    batch_calls.clear()
    page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.handleGoogleCredentialResponse({ credential: "mock_token_owner" })')
    page.wait_for_selector("#workspace:not(.hidden)")
    page.wait_for_selector("#driveProgressCard.hidden", state="attached")

    assert len(batch_calls) == 2, f"Expected 2 batched requests for 3 files (batchMaxFiles=2), got {batch_calls}"
    assert page.locator("#txtTitle").text_content() == "Platts Sensor Dashboard"
    assert "Hallway Alpha" in page.locator("#sensorStrip").text_content()
    assert page.locator("#btnQuickRefresh").is_visible(), "Quick refresh icon should appear in slim header when signed in"
    assert page.locator("#kpiGrid").is_hidden(), "Sheet override layout.summaryCollapsed=true should collapse Summary"
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().gap.listMinMinutes") == 2
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().avgLine.enabled") is False
    assert page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRenderedAvgLines("canvasTemp")') == []
    assert not page.locator("#chkAvgLine").is_checked()

    # Verify Sheet overrides for ventCycles, runningAvg & crosshairPill (including compareSensor by display name)
    assert page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.isVentSensor("Test Beta")') is True
    assert page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.isVentSensor("Test Alpha")') is False
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().ventCycles.startDropPerMinF") == 2.2
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getState().cyclesCompareSensorKey") == "Test Alpha"
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().showRawLines") is False
    assert not page.locator("#chkRawLines").is_checked()
    assert page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getChartDrawState("canvasTemp")["rawLinesDrawn"]') is False
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().runningAvg.enabled") is True
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().runningAvg.mode") == "daily"
    assert page.locator("#chkRunningAvg").is_checked()
    assert page.locator("#selRunningAvgMode").input_value() == "daily"
    sheet_run_avg = page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.getRenderedRunningAvg("canvasTemp")')
    assert len(sheet_run_avg) > 0 and sheet_run_avg[0]["mode"] == "daily", f"Sheet runningAvg override did not render: {sheet_run_avg}"
    assert sheet_run_avg[0]["color"] == "#e11d48", f"Sheet colors.runningAvg override did not apply: {sheet_run_avg[0]}"
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().colors.dewPoint") == "#0284c7"
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().colors.avgLine") == "#0f766e"
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getState().statsMetrics") == ["temp", "dew"]
    page.click("#tabStats")
    page.wait_for_timeout(80)
    sheet_stats_cols = page.evaluate('() => Array.from(document.querySelectorAll("#statsHourTable th[data-stats-col]")).map(el => el.dataset.statsCol)')
    assert sheet_stats_cols == ["temp", "dew"], f"Sheet statsMetrics override did not apply to Stats table: {sheet_stats_cols}"
    page.click("#tabCharts")
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().crosshairPill.mode") == "per-chart"
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().crosshairPill.layout") == "horizontal"
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().crosshairPill.metrics") == ["dew", "temp", "rh"]

    # Verify Sheet overrides for chartOrder & Dew/VPD comfort bands
    main_card_order = page.evaluate('() => Array.from(document.querySelectorAll("#chartsStack .chart-card")).map(el => el.id)')
    assert main_card_order == ["cardVpd", "cardRh", "cardTemp"], f"Expected Sheet chartOrder.charts override, got {main_card_order}"
    assert "comfort 0.8–1.2 kpa" in page.locator("#subChartVpd").text_content().lower()
    assert "dew comfort" not in page.locator("#subChartTemp").text_content().lower()

    page.click("#tabCompare")
    page.wait_for_timeout(120)
    assert page.locator("#compareFiltersPanel").is_visible(), "Sheet override layout.compareFiltersCollapsed=false should expand Compare panel"
    cmp_override_order = page.evaluate('() => Array.from(document.querySelectorAll("#compareChartsStack canvas")).map(c => c.id)')
    assert cmp_override_order == ["cmpCanvas_dew", "cmpCanvas_vpd", "cmpCanvas_temp", "cmpCanvas_rh"], (
        f"Expected Sheet chartOrder.compare override, got {cmp_override_order}"
    )
    assert "comfort" not in page.locator("#cmpSub_dew").text_content().lower()
    assert "comfort 0.8–1.2 kpa" in page.locator("#cmpSub_vpd").text_content().lower()
    page.click("#tabCharts")

    # Verify DATA RULE storage invariant: 0 localStorage, sessionStorage holds ONLY the short-lived auth token (zero sensor readings)
    storage_audit = page.evaluate(
        """() => ({
        localLen: window.localStorage.length,
        sessionKeys: Object.keys(window.sessionStorage),
        sessionToken: window.sessionStorage.getItem(window.__SENSOR_ANALYZER_TEST__.authSessionKey)
    })"""
    )
    assert storage_audit["localLen"] == 0, f"localStorage must remain empty: {storage_audit}"
    assert storage_audit["sessionKeys"] == ["sensor_analyzer_id_token"], f"Only ID token may be in sessionStorage: {storage_audit}"
    assert storage_audit["sessionToken"] == "mock_token_owner"

    # Case B2: Reload page -> Drive session auto-restores cleanly from sessionStorage without re-clicking Sign-In!
    page.reload()
    page.wait_for_selector("#workspace:not(.hidden)")
    page.wait_for_selector("#driveProgressCard.hidden", state="attached")
    assert page.locator("#txtTitle").text_content() == "Platts Sensor Dashboard", "Auto-restore on reload failed to reload Drive & Sheet settings"
    assert "Hallway Alpha" in page.locator("#sensorStrip").text_content()

    # Open Account/Files drawer to inspect user info and Sign Out
    page.click("#btnAccountDrawer")
    assert page.locator("#accountDrawer").is_visible()
    assert "Owner" in page.locator("#authUserInfo").text_content()

    # Case C: Sign Out clears readings from RAM, clears sessionStorage completely, and resets Sheet overrides back to code defaults
    page.click("#btnSignOut")
    page.wait_for_selector("#emptyState:not(.hidden)")
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getState().sensors.size") == 0
    assert page.evaluate("() => window.localStorage.length + window.sessionStorage.length") == 0, (
        "Sign Out must clear sessionStorage token completely"
    )
    assert page.locator("#txtTitle").text_content() == "Sensor Analyzer"
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().avgLine.enabled") is True
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().showRawLines") is True
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getState().showRawLines") is True
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().runningAvg.enabled") is False
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().runningAvg.mode") == "cumulative"
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getState().showRunningAvg") is False
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().colors.dewPoint") == "#0891b2"
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().colors.runningAvg") == "#9333ea"
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().colors.avgLine") == "#d97706"
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().statsMetrics") == ["temp", "rh", "dew", "vpd"]
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getState().statsMetrics") == ["temp", "rh", "dew", "vpd"]
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().layout.summaryCollapsed") is False
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().layout.compareFiltersCollapsed") is True
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().comfort.showDewBand") is True
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().comfort.showVpdBand") is False
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().chartOrder.compare") == ["temp", "rh", "dew", "vpd"]
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().ventCycles.ventSensors") == []
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().ventCycles.compareSensor") == ""
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().ventCycles.startDropPerMinF") == 1.5
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().crosshairPill.mode") == "all"
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().crosshairPill.layout") == "vertical"
    assert page.evaluate("() => window.__SENSOR_ANALYZER_TEST__.getConfig().crosshairPill.metrics") == ["temp", "dew", "rh", "vpd"]

    # Case C2: Revoked/denied token in sessionStorage on reload -> cleared cleanly, shows Sign-In & Access denied
    page.evaluate('() => window.sessionStorage.setItem("sensor_analyzer_id_token", "mock_token_denied")')
    page.reload()
    page.wait_for_selector("#authErrorBanner:not(.hidden)")
    assert "Access denied" in page.locator("#authErrorText").text_content()
    assert page.evaluate("() => window.sessionStorage.length") == 0, "Rejected token must be purged from sessionStorage"

    # Case D: Sensor-restricted viewer -> sees ONLY Test Alpha (renamed Hallway Alpha), never Test Beta
    page.evaluate(
        """(url) => {
        window.__SENSOR_ANALYZER_TEST__.configureBackendForTest({
            clientId: "mock-client.apps.googleusercontent.com",
            webAppUrl: url,
            batchMaxFiles: 2
        });
        window.__SENSOR_ANALYZER_TEST__.handleGoogleCredentialResponse({ credential: "mock_token_restricted" });
    }""",
        MOCK_WEBAPP_URL,
    )
    page.wait_for_selector("#workspace:not(.hidden)")
    sensors_loaded = page.evaluate("() => Array.from(window.__SENSOR_ANALYZER_TEST__.getState().sensors.keys())")
    assert sensors_loaded == ["Test Alpha"], f"Restricted user should only see Test Alpha, got {sensors_loaded}"
    assert "Sensors: Test Alpha" in page.locator("#authUserInfo").text_content()
    assert page.evaluate("() => window.localStorage.length") == 0
    assert page.evaluate("() => Object.keys(window.sessionStorage)") == ["sensor_analyzer_id_token"]

    assert not console_errors, f"Drive backend test console/JS errors: {console_errors}"
    context.close()


def run_vent_cycles_tests(browser, vent_file: str, room_file: str):
    """End-to-end verification of Cycles v2: multi-day gap-annotated OFF stretches, Total ON/OFF/Observed KPIs, paired room deltas, in-place Cycle Detail modal, and mobile layout."""
    console_errors = []
    context = browser.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=2)
    page = context.new_page()
    page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
    page.on("pageerror", lambda err: console_errors.append(str(err)))
    page.route("https://accounts.google.com/**", lambda route: route.fulfill(status=200, content_type="application/javascript", body=""))

    page.goto(INDEX_URL)
    # Load Vent sensor FIRST and Room sensor SECOND to prove room-stats protection excludes vent sensors even when first!
    page.set_input_files("#inputFiles", [vent_file, room_file])
    page.wait_for_selector("#workspace:not(.hidden)")

    # 1. Auto-detection of Vent sensor by name ("vent") + Vent badge on sensor strip
    assert page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.isVentSensor("Test Supply Vent")') is True
    assert page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.isVentSensor("Test Living Room")') is False
    strip_text = page.locator("#sensorStrip").text_content()
    assert "Vent" in strip_text, f"Expected Vent badge in sensor strip, got: {strip_text}"

    # 2. Room-stats protection: Charts Summary KPI must reflect room sensor Test Living Room (~74F), NOT cold vent sensor
    btn_summary_title = page.locator("#btnToggleSummary").get_attribute("title") or ""
    assert "Test Living Room" in btn_summary_title, f"Expected Charts Summary KPI to pick Test Living Room, got title: {btn_summary_title}"
    first_kpi_avg = page.locator("#kpiGrid .kpi-card").first.locator(".kpi-avg").text_content()
    assert "73." in first_kpi_avg or "74." in first_kpi_avg, f"Expected room Temp avg ~74°F (not vent sensor), got: {first_kpi_avg}"

    # 3. Switch to Cycles tab -> auto-selects Test Supply Vent and Compare Room Sensor = Test Living Room
    page.click("#tabCycles")
    page.wait_for_selector("#viewCycles:not(.hidden)")
    assert page.locator("#cyclesSensor").input_value() == "Test Supply Vent"
    assert page.locator("#cyclesCompareSensor").input_value() == "Test Living Room"
    assert page.locator("#chkCyclesIsVent").is_checked()

    # Programmatic verification of exact detectVentCycles + room enrichment math
    res = page.evaluate(
        """() => {
        const st = window.__SENSOR_ANALYZER_TEST__.getState();
        const v = st.sensors.get("Test Supply Vent");
        const r = st.sensors.get("Test Living Room");
        const out = window.__SENSOR_ANALYZER_TEST__.detectVentCycles(v, v.minTs, v.maxTs);
        return window.__SENSOR_ANALYZER_TEST__.enrichCyclesWithRoomSensor(out, r);
    }"""
    )
    assert res["completeCount"] == 4, f"Expected 4 complete cycles, got {res}"
    assert res["gapInterruptedCount"] == 1, f"Expected 1 gap-interrupted cycle, got {res}"
    assert res["ongoingCount"] == 0, f"Expected 0 ongoing cycles, got {res}"
    assert [round(c["durationMin"], 1) for c in res["cycles"]] == [12.0, 15.0, 10.0, 8.0, 12.0], f"Unexpected durations: {res['cycles']}"
    assert [c["status"] for c in res["cycles"]] == ["complete", "complete", "complete", "gap-interrupted", "complete"]
    assert abs(res["onAvgMin"] - (49.0 / 4.0)) < 0.05, f"Clean ON avg must exclude gap-interrupted cycle: {res['onAvgMin']}"
    assert res["onMinMin"] == 10.0 and res["onMaxMin"] == 15.0

    # Multi-day OFF stretch fix: Cycle 4 -> Cycle 5 spans 2682 clock min with 20m + 15m gaps (= 35m missing, 37 interval min dropped) => 2645 real OFF min!
    assert [round(c["offAfterMin"], 1) if c["offAfterMin"] is not None else None for c in res["cycles"]] == [20.0, 25.0, 48.0, 2645.0, None], (
        f"Unexpected OFF durations: {res['cycles']}"
    )
    assert [round(c["offAfterGapMin"], 1) for c in res["cycles"]] == [0.0, 0.0, 0.0, 35.0, 0.0]
    assert abs(res["offMaxMin"] - 2645.0) < 0.1, f"Max OFF must preserve multi-day stretch with gap: {res['offMaxMin']}"
    assert abs(res["offMaxGapMin"] - 35.0) < 0.1

    # Total ON / Total OFF / Total Observed (%) strictly over real readings (2880 - 21 - 16 = 2843 real observed min)
    assert abs(res["realObservedMin"] - 2843.0) < 0.1, f"Expected 2843 real observed min, got {res['realObservedMin']}"
    assert abs(res["totalOnMin"] - 57.0) < 0.1
    assert abs(res["totalOffMin"] - 2786.0) < 0.1
    assert abs((res["totalOnMin"] + res["totalOffMin"]) - res["realObservedMin"]) < 0.01
    assert abs((res["onPct"] + res["offPct"]) - 100.0) < 0.01
    assert abs(res["onPct"] - (57.0 / 2843.0 * 100.0)) < 0.05

    # Paired Room Sensor deltas & strict gap honesty:
    # Cycle 1: dT=-2.0F, dRH=-4.0%; Cycle 2: dT=-3.0F, dRH=-6.0%; Cycle 3: room gap -> None; Cycle 4: gap-interrupted (excluded from avg); Cycle 5: dT=-1.0F, dRH=-2.0%
    assert abs(res["cycles"][0]["room"]["dTempF"] - (-2.0)) < 0.05
    assert abs(res["cycles"][0]["room"]["dRh"] - (-4.0)) < 0.05
    assert res["cycles"][0]["room"]["dDewF"] < -2.5
    assert abs(res["cycles"][1]["room"]["dTempF"] - (-3.0)) < 0.05
    assert res["cycles"][2]["room"]["start"] is None and res["cycles"][2]["room"]["dTempF"] is None, "Room gap across Cycle 3 must stay null (GAPS STAY GAPS)"
    assert abs(res["cycles"][4]["room"]["dTempF"] - (-1.0)) < 0.05
    assert res["roomImpact"]["count"] == 3, f"Expected 3 complete cycles with room data (Cycles 1, 2, 5), got {res['roomImpact']}"
    assert abs(res["roomImpact"]["avgDTempF"] - (-2.0)) < 0.05
    assert abs(res["roomImpact"]["avgDRh"] - (-4.0)) < 0.05

    # 4. Verify Cycles KPI strip (Total ON/OFF/Observed, Max OFF gap tag, Avg Room Impact) and Table UI
    assert page.locator("#kpiCyclesCount").text_content().strip() == "4"
    assert "2.0%" in page.locator("#kpiCyclesDuty").text_content()
    assert "98.0%" in page.locator("#kpiCyclesOffPct").text_content()
    assert "1d 23h 23m" in page.locator("#kpiCyclesObserved").text_content()
    assert "incl. 35m gap" in page.locator("#kpiCyclesOffMinMax").text_content()
    assert "-2.0°F" in page.locator("#kpiCyclesRoomImpact").text_content()
    assert "-4.0% RH" in page.locator("#kpiCyclesRoomImpactSub").text_content()

    # 4b. Programmatic verification of computeCyclesByDay & computeCyclesTimeOfDay (gap-honest!)
    day_and_tod = page.evaluate(
        """() => {
        const api = window.__SENSOR_ANALYZER_TEST__;
        const v = api.getState().sensors.get("Test Supply Vent");
        const r = api.getState().sensors.get("Test Living Room");
        const res = api.enrichCyclesWithRoomSensor(api.detectVentCycles(v, v.minTs, v.maxTs), r);
        return {
            days: api.computeCyclesByDay(v, res, v.minTs, v.maxTs),
            tod: api.computeCyclesTimeOfDay(v, res, v.minTs, v.maxTs),
            realObservedMin: res.realObservedMin
        };
    }"""
    )
    days_data = day_and_tod["days"]
    tod_data = day_and_tod["tod"]
    assert [d["date"] for d in days_data] == ["2026-01-02", "2026-01-04"], f"Expected 2 cycle days, got {days_data}"
    assert days_data[0]["totalCount"] == 4 and days_data[0]["gapInterruptedCount"] == 1
    assert abs(days_data[0]["totalOnMin"] - 45.0) < 0.1
    assert abs(days_data[0]["roomImpact"]["avgDTempF"] - (-2.5)) < 0.05
    assert days_data[1]["totalCount"] == 1 and abs(days_data[1]["totalOnMin"] - 12.0) < 0.1
    assert abs(days_data[1]["roomImpact"]["avgDTempF"] - (-1.0)) < 0.05
    assert len(tod_data["hours"]) == 24 and len(tod_data["blocks"]) == 4
    assert abs(tod_data["totalObservedMin"] - day_and_tod["realObservedMin"]) < 0.1, (
        f"Time-of-Day observed min must match realObservedMin (GAPS STAY GAPS): {tod_data['totalObservedMin']} vs {day_and_tod['realObservedMin']}"
    )
    morning_block = next(b for b in tod_data["blocks"] if b["key"] == "morning")
    assert morning_block["cycleStarts"] == 5 and abs(morning_block["onMin"] - 57.0) < 0.1

    # 4c. Compact collapsible Time-of-Day card UI: 24 bars + 4 blocks + hover/tap readout + Hide/Show toggle
    assert page.locator("#cyclesTodCard").is_visible()
    tod_box = page.locator("#cyclesTodCard").bounding_box()
    assert tod_box and tod_box["height"] <= 170, f"Time-of-Day card should stay compact (~120-140px), got {tod_box['height']}px"
    assert page.locator("#cyclesTodBars .tod-bar-col").count() == 24
    assert page.locator("#cyclesTodBlocks .tod-block").count() == 4
    assert "5 cyc" in page.locator('#cyclesTodBlocks [data-tod-block="morning"]').text_content()
    page.locator('#cyclesTodBars [data-tod-hour="8"]').click()
    page.wait_for_timeout(40)
    tod_readout = page.locator("#readoutCyclesTod").text_content()
    assert "08:00" in tod_readout and "2 cycles" in tod_readout and "ON" in tod_readout, f"Unexpected Time-of-Day readout: {tod_readout}"
    page.click("#btnToggleCyclesTod")
    assert page.locator("#cyclesTodBody").is_hidden()
    page.click("#btnToggleCyclesTod")
    assert page.locator("#cyclesTodBody").is_visible()

    # 4d. Day-grouped collapsible Detected AC Cycles accordion:
    # Multi-day range defaults COLLAPSED (2 Day Headers visible, 0 cycle detail rows visible)
    assert page.locator("#cyclesTableWrap tbody tr.cycle-day-header").count() == 2
    assert page.locator("#cyclesTableWrap tbody tr.cycle-detail-row").count() == 5
    assert page.locator("#cyclesTableWrap tbody tr.cycle-detail-row:not(.hidden)").count() == 0, (
        "Multi-day Cycles accordion must default to collapsed"
    )
    day1_hdr = page.locator('#cyclesTableWrap tr.cycle-day-header[data-cycle-day="2026-01-02"]')
    day1_text = day1_hdr.text_content()
    assert "2026-01-02" in day1_text and "4" in day1_text and "1 gap-cut" in day1_text and "45 min" in day1_text and "-2.5°F" in day1_text

    # Clicking Day 1 header expands Day 1's 4 cycles while keeping Day 2 collapsed
    day1_hdr.click()
    page.wait_for_timeout(50)
    assert day1_hdr.get_attribute("aria-expanded") == "true"
    assert page.locator('#cyclesTableWrap tbody tr.cycle-detail-row[data-cycle-day="2026-01-02"]:not(.hidden)').count() == 4
    assert page.locator('#cyclesTableWrap tbody tr.cycle-detail-row[data-cycle-day="2026-01-04"]:not(.hidden)').count() == 0

    # Expand all / Collapse all buttons work cleanly
    page.click("#btnCyclesExpandAll")
    assert page.locator("#cyclesTableWrap tbody tr.cycle-detail-row:not(.hidden)").count() == 5
    page.click("#btnCyclesCollapseAll")
    assert page.locator("#cyclesTableWrap tbody tr.cycle-detail-row:not(.hidden)").count() == 0

    # Single-day range (1D preset -> only 2026-01-04) defaults EXPANDED automatically!
    page.click('#presetGroup [data-preset="1D"]')
    page.wait_for_timeout(80)
    assert page.locator("#cyclesTableWrap tbody tr.cycle-day-header").count() == 1
    assert page.locator("#cyclesTableWrap tbody tr.cycle-detail-row:not(.hidden)").count() == 1, (
        "Single-day Cycles accordion must default to expanded"
    )

    # Restore full multi-day range and expand all for detail-row & View modal checks
    page.click('#presetGroup [data-preset="ALL"]')
    page.wait_for_timeout(80)
    assert page.locator("#cyclesTableWrap tbody tr.cycle-detail-row:not(.hidden)").count() == 0
    page.click("#btnCyclesExpandAll")

    table_text = page.locator("#cyclesTableWrap").text_content()
    assert "Room Start" in table_text and "Room Δ" in table_text
    assert "(incl. 35m gap)" in table_text
    assert "Gap-interrupted" in table_text and "Complete" in table_text
    # Verify Cycle 3 row displays "—" for Room Start and Room Δ because of room sensor gap
    cycle3_cells = page.locator("#cyclesTableWrap tbody tr.cycle-detail-row").nth(2).locator("td").all_text_contents()
    assert cycle3_cells[7].strip() == "—" and cycle3_cells[8].strip() == "—", f"Cycle 3 room gap cells must be '—', got {cycle3_cells}"

    canvas_box = page.locator("#canvasCycles").bounding_box()
    assert canvas_box and canvas_box["width"] > 300 and canvas_box["height"] > 150

    # 5. In-place Cycle Detail Modal: View opens modal right over Cycles (NO tab jump, preserves scroll), Prev/Next/Close/Esc work
    page.evaluate("() => window.scrollTo(0, 420)")
    page.wait_for_timeout(60)
    scroll_before = page.evaluate("() => window.scrollY")
    page.locator('#cyclesTableWrap [data-view-cycle="0"]').click()
    page.wait_for_selector("#cycleDetailModal.open")
    assert page.locator("#viewCycles").is_visible(), "View must keep user on Cycles tab (not jump to Charts)"
    assert page.locator("#viewCharts").is_hidden()
    assert abs(page.evaluate("() => window.scrollY") - scroll_before) <= 5, "View modal must preserve Cycles scroll position"
    assert page.locator("#cycleDetailTitle").text_content().strip() == "Cycle #1 of 5"
    assert page.locator("#btnCyclePrev").is_disabled()
    assert not page.locator("#btnCycleNext").is_disabled()
    vent_mini = page.locator("#canvasCycleDetailVent").bounding_box()
    room_mini = page.locator("#canvasCycleDetailRoom").bounding_box()
    assert vent_mini and vent_mini["width"] > 200 and vent_mini["height"] > 100
    assert room_mini and room_mini["width"] > 200 and room_mini["height"] > 100
    assert "-2.0°F" in page.locator("#cycleDetailStats").text_content()

    # Next -> Cycle #2, Next -> Cycle #3 (room gap shows "—"), Prev -> Cycle #2
    page.click("#btnCycleNext")
    assert page.locator("#cycleDetailTitle").text_content().strip() == "Cycle #2 of 5"
    assert "-3.0°F" in page.locator("#cycleDetailStats").text_content()
    page.click("#btnCycleNext")
    assert page.locator("#cycleDetailTitle").text_content().strip() == "Cycle #3 of 5"
    assert "No real room reading at Start" in page.locator("#cycleDetailStats").text_content()
    page.click("#btnCycleNext")
    assert page.locator("#cycleDetailTitle").text_content().strip() == "Cycle #4 of 5"
    assert "(incl. 35m gap)" in page.locator("#cycleDetailStats").text_content()
    page.click("#btnCyclePrev")
    assert page.locator("#cycleDetailTitle").text_content().strip() == "Cycle #3 of 5"

    # Escape key closes modal while staying on Cycles tab
    page.keyboard.press("Escape")
    page.wait_for_timeout(60)
    assert not page.locator("#cycleDetailModal").evaluate("el => el.classList.contains('open')")
    assert page.locator("#viewCycles").is_visible()

    # Re-open Cycle #1 and close with Close button
    page.locator('#cyclesTableWrap [data-view-cycle="0"]').click()
    page.wait_for_selector("#cycleDetailModal.open")
    page.click("#btnCloseCycleDetail")
    assert not page.locator("#cycleDetailModal").evaluate("el => el.classList.contains('open')")

    # 6. Compare Room Sensor = None hides Room columns and Room mini-chart
    page.select_option("#cyclesCompareSensor", "__NONE__")
    page.wait_for_timeout(60)
    assert "Room Start" not in page.locator("#cyclesTableWrap").text_content()
    page.locator('#cyclesTableWrap [data-view-cycle="0"]').click()
    page.wait_for_selector("#cycleDetailModal.open")
    assert page.locator("#cycleDetailRoomWrap").is_hidden()
    page.click("#btnCloseCycleDetail")
    page.select_option("#cyclesCompareSensor", "Test Living Room")
    page.wait_for_timeout(60)

    # 7. Unit toggle to °C -> cycle detection in °F stays identical
    page.click("#btnUnitC")
    page.wait_for_timeout(60)
    assert page.locator("#kpiCyclesCount").text_content().strip() == "4", "Cycle count must not change in °C mode"
    assert "°C" in page.locator("#cyclesTableWrap").text_content()
    page.click("#btnUnitF")
    page.wait_for_timeout(60)

    # 8. Live threshold tuner recalculates immediately
    page.fill("#inputCycleStartDrop", "15")
    page.dispatch_event("#inputCycleStartDrop", "change")
    page.fill("#inputCycleStartDrop2", "25")
    page.dispatch_event("#inputCycleStartDrop2", "change")
    page.wait_for_timeout(60)
    assert page.locator("#kpiCyclesCount").text_content().strip() == "0", "Strict threshold should drop cycle count to 0"
    page.fill("#inputCycleStartDrop", "1.5")
    page.dispatch_event("#inputCycleStartDrop", "change")
    page.fill("#inputCycleStartDrop2", "2.5")
    page.dispatch_event("#inputCycleStartDrop2", "change")
    page.wait_for_timeout(60)
    assert page.locator("#kpiCyclesCount").text_content().strip() == "4", "Restoring threshold should restore 4 complete cycles"
    page.click("#btnCyclesExpandAll")

    # 9. Settings modal Vent sensor untag / re-tag updates room-stats & sensor strip
    page.click("#btnSettings")
    page.wait_for_selector("#settingsModal.open")
    vent_chk = page.locator('#setVentSensorsList input[value="Test Supply Vent"]')
    assert vent_chk.is_checked()
    vent_chk.uncheck()
    page.click("#btnSaveSettings")
    page.wait_for_timeout(60)
    assert page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.isVentSensor("Test Supply Vent")') is False
    assert not page.locator("#chkCyclesIsVent").is_checked()
    page.locator("#chkCyclesIsVent").check()
    page.wait_for_timeout(60)
    assert page.evaluate('() => window.__SENSOR_ANALYZER_TEST__.isVentSensor("Test Supply Vent")') is True

    # 10. Frozen Cycles KPI strip inside sticky #rangeControls + Summary toggle (desktop)
    assert page.evaluate('() => document.getElementById("rangeControls").contains(document.getElementById("cyclesKpiGrid"))') is True, (
        "Cycles KPI grid must live inside sticky #rangeControls"
    )
    assert page.locator("#btnToggleSummary").is_visible(), "Summary toggle must be visible on Cycles tab"
    assert page.locator("#cyclesSummarySection").is_visible()
    page.evaluate("() => window.scrollTo(0, 500)")
    page.wait_for_timeout(80)
    pin_desktop = page.evaluate(
        """() => {
        const bar = document.getElementById("rangeControls").getBoundingClientRect();
        const tabs = document.getElementById("tabsBar").getBoundingClientRect();
        const strip = document.getElementById("cyclesSummarySection").getBoundingClientRect();
        return { scrollY: window.scrollY, barTop: bar.top, barBottom: bar.bottom, tabsTop: tabs.top, stripTop: strip.top, stripBottom: strip.bottom };
    }"""
    )
    assert pin_desktop["barTop"] <= 2 and pin_desktop["tabsTop"] <= 14 and pin_desktop["stripTop"] >= pin_desktop["barTop"] - 1 and pin_desktop["stripBottom"] <= pin_desktop["barBottom"] + 2, (
        f"Cycles tabs/KPI strip not frozen inside sticky #rangeControls on desktop scroll: {pin_desktop}"
    )
    # Summary button collapses & expands the frozen Cycles KPI strip cleanly
    page.click("#btnToggleSummary")
    page.wait_for_timeout(60)
    assert page.locator("#cyclesSummarySection").is_hidden()
    page.click("#btnToggleSummary")
    page.wait_for_timeout(60)
    assert page.locator("#cyclesSummarySection").is_visible()
    page.evaluate("() => window.scrollTo(0, 0)")

    # 11. Mobile 390x844 layout & scroll-pin check on Cycles tab AND open Cycle Detail modal: 0px horizontal overflow
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(120)
    mobile_overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
    assert mobile_overflow <= 0, f"Cycles tab horizontal overflow on 390px mobile: {mobile_overflow}px"
    page.evaluate("() => window.scrollTo(0, 450)")
    page.wait_for_timeout(80)
    pin_mobile = page.evaluate(
        """() => {
        const bar = document.getElementById("rangeControls").getBoundingClientRect();
        const tabs = document.getElementById("tabsBar").getBoundingClientRect();
        const strip = document.getElementById("cyclesSummarySection").getBoundingClientRect();
        return { scrollY: window.scrollY, barTop: bar.top, barBottom: bar.bottom, tabsTop: tabs.top, stripTop: strip.top, stripBottom: strip.bottom };
    }"""
    )
    assert pin_mobile["barTop"] <= 2 and pin_mobile["tabsTop"] <= 14 and pin_mobile["stripBottom"] <= pin_mobile["barBottom"] + 2, (
        f"Cycles tabs/KPI strip not frozen inside sticky #rangeControls on mobile scroll: {pin_mobile}"
    )
    page.evaluate("() => window.scrollTo(0, 0)")
    page.locator('#cyclesTableWrap [data-view-cycle="0"]').click()
    page.wait_for_selector("#cycleDetailModal.open")
    page.wait_for_timeout(100)
    modal_overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
    assert modal_overflow <= 0, f"Cycle Detail modal horizontal overflow on 390px mobile: {modal_overflow}px"
    page.click("#btnCloseCycleDetail")

    assert not console_errors, f"Vent Cycles test console/JS errors: {console_errors}"
    context.close()


def run_tests():
    with tempfile.TemporaryDirectory(prefix="sensor_analyzer_test_") as tmpdir:
        files, csv_contents, expected_alpha_11h = generate_synthetic_csvs(tmpdir)
        vent_file = generate_synthetic_vent_csv(tmpdir)
        room_pair_file = generate_synthetic_room_pair_csv(tmpdir)
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            run_local_tests(browser, files, expected_alpha_11h)
            run_mocked_drive_backend_tests(browser, csv_contents)
            run_vent_cycles_tests(browser, vent_file, room_pair_file)
            browser.close()

    print("ALL SENSOR ANALYZER PLAYWRIGHT TESTS PASSED (v00.14.00)!")


if __name__ == "__main__":
    run_tests()
