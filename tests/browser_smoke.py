"""Opt-in end-to-end test against a running localhost server using a disposable context."""

import os
import re
from pathlib import Path
import pymupdf
from playwright.sync_api import sync_playwright, expect


def test_local_ui():
    pdf = Path(os.environ["JOBSHIELD_REGRESSION_PDF"])
    with sync_playwright() as tools:
        browser = tools.chromium.launch(channel=os.getenv("JOBSHIELD_BROWSER", "msedge"), headless=True)
        for width, height in ((1366, 900), (390, 844)):
            page = browser.new_page(viewport=dict(width=width, height=height))
            page.set_default_timeout(45000)
            page.goto("http://localhost:8604/Upload_PDF")
            page.locator("input[type=file]").set_input_files(pdf)
            expect(page.get_by_label("Job title", exact=True)).to_have_value(
                "Junior Data Scientist", timeout=30000
            )
            page.get_by_role("button", name=re.compile("Analyze Job")).click()
            expect(page.get_by_text("Suspicious Risk", exact=True)).to_be_visible(timeout=30000)
            expect(page.locator(".risk-ring strong")).to_have_text("45")
            frame = page.locator('[data-testid="stMain"]')
            assert frame.evaluate("el=>el.scrollWidth<=el.clientWidth+1")
            page.get_by_text("Suspicious Risk", exact=True).scroll_into_view_if_needed()
            page.screenshot(
                path=str(Path(os.getenv("JOBSHIELD_SCREEN_DIR", ".")) / f"review-{width}.png")
            )
            with page.expect_download() as event:
                page.get_by_role("button", name=re.compile("Download PDF report")).click()
            with pymupdf.open(event.value.path()) as report:
                text = " ".join(p.get_text() for p in report)
                assert all(
                    v in text
                    for v in [
                        "Rules v4", "45/100",
                        "₹50,000",
                        "₹6,00,000",
                        "Invalid Domain",
                        "Junior Data Scientist",
                    ]
                )
                assert "Demo Candidate" not in text
            page.get_by_role("button", name="Scan another document").click()
            expect(page.get_by_label("Job title", exact=True)).to_have_count(0, timeout=30000)
            page.close()
        browser.close()
