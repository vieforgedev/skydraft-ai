#!/usr/bin/env python3
"""Live 3-Viewport Headless Browser Proof (Desktop 1440x900, Tablet 900x1024, Mobile 390x844)."""

from __future__ import annotations

import json
import sys
import tempfile
import threading
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from server import create_server  # noqa: E402

VIEWPORTS: tuple[tuple[str, int, int], ...] = (
    ("desktop", 1440, 900),
    ("tablet", 900, 1024),
    ("mobile", 390, 844),
)


def main() -> int:
    from playwright.sync_api import sync_playwright

    with tempfile.TemporaryDirectory() as tmpdir:
        srv, _ctx = create_server(host="127.0.0.1", port=0, db_path=Path(tmpdir) / "ui_proof.db")
        port = srv.server_address[1]
        base_url = f"http://127.0.0.1:{port}"
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()

        results: list[dict[str, Any]] = []
        failed = False
        try:
            with sync_playwright() as p:
                try:
                    browser = p.chromium.launch(headless=True, channel="chrome")
                except Exception:  # noqa: BLE001
                    browser = p.chromium.launch(headless=True)
                for label, width, height in VIEWPORTS:
                    console_errors: list[str] = []
                    page_errors: list[str] = []
                    http_errors: list[str] = []

                    page = browser.new_page(viewport={"width": width, "height": height})
                    page.on("console", lambda msg, errs=console_errors: errs.append(msg.text) if msg.type == "error" else None)
                    page.on("pageerror", lambda err, errs=page_errors: errs.append(str(err)))
                    page.on(
                        "response",
                        lambda resp, errs=http_errors: errs.append(f"{resp.status} {resp.url}") if resp.status >= 400 else None,
                    )

                    page.goto(base_url, wait_until="networkidle", timeout=15000)
                    page.wait_for_selector(".rec-card", timeout=10000)

                    # Interactive verification on desktop
                    provenance_opened = False
                    whatif_ran = False
                    mid_draft_ok = False
                    if label == "desktop":
                        page.click("#applyTopRecBtn")
                        page.wait_for_timeout(300)
                        cit_btn = page.locator(".citation-btn").first
                        if cit_btn.count() > 0:
                            cit_btn.click()
                            page.wait_for_selector("#provenanceCard:not(.hidden)", timeout=5000)
                            provenance_opened = True
                        # Open Tab 4 for What-If Simulator
                        page.click('button.deck-tab[data-tab="whatif"]')
                        page.wait_for_timeout(200)
                        page.click("#runWhatIfBtn")
                        page.wait_for_timeout(300)
                        whatif_ran = "Simulated:" in (page.locator("#whatIfOutput").text_content() or "")
                        # Verify v5.0 Calibration Reliability SVG & WCAG Skip Link on Tab 1
                        has_rel_svg = page.locator("#reliabilityChartWrap svg").count() == 1
                        has_skip = page.locator("a.skip-link").count() == 1
                        # Verify 3v4 Mid-Draft (7/10) preset + Comp Radar + Spatial Jungle Heatmaps + Pinch Meter
                        page.click("#demoMidDraftBtn")
                        page.wait_for_timeout(450)
                        turn_txt = page.locator("#activeTurnLabel").text_content() or ""
                        page.click('button.deck-tab[data-tab="comp"]')
                        page.wait_for_timeout(250)
                        has_radar = page.locator("#compRadarContainer svg").count() == 1
                        has_spatial = page.locator("#spatialHeatmapRow svg").count() == 2
                        has_pinch = "Pinch Index" in (page.locator("#pinchMeterBox").text_content() or "")
                        mid_draft_ok = ("7/10 LOCKED" in turn_txt) and has_radar and has_rel_svg and has_spatial and has_pinch and has_skip

                    overflow_px = int(
                        page.evaluate("Math.max(0, document.documentElement.scrollWidth - window.innerWidth)")
                    )
                    lockout_text = page.locator("#lockoutCountBadge").text_content() or ""
                    page.close()

                    vp_ok = (
                        overflow_px == 0
                        and not console_errors
                        and not page_errors
                        and not http_errors
                        and "10 Locked" in lockout_text
                    )
                    if label == "desktop" and (not provenance_opened or not whatif_ran or not mid_draft_ok):
                        vp_ok = False
                    if not vp_ok:
                        failed = True

                    results.append(
                        {
                            "viewport": label,
                            "size": f"{width}x{height}",
                            "overflow_px": overflow_px,
                            "console_errors": console_errors,
                            "page_errors": page_errors,
                            "http_errors": http_errors,
                            "lockout_badge": lockout_text,
                            "provenance_opened": provenance_opened if label == "desktop" else None,
                            "whatif_ran": whatif_ran if label == "desktop" else None,
                            "passed": vp_ok,
                        }
                    )
                browser.close()
        finally:
            srv.shutdown()
            srv.server_close()

        print(json.dumps({"passed": not failed, "viewports": results}, indent=2))
        return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
