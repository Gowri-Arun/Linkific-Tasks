"""Capture genuine local dashboard states with Playwright."""
from pathlib import Path
from playwright.sync_api import sync_playwright

base = "http://127.0.0.1:8000"
out = Path(__file__).with_name("screenshots")
out.mkdir(exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1440, "height": 960}, device_scale_factor=1)
    page.goto(base, wait_until="networkidle")
    page.screenshot(path=out / "01_overview.png", full_page=False)
    page.locator("#playground").scroll_into_view_if_needed()
    page.screenshot(path=out / "02_failure_playground.png", full_page=False)
    page.select_option("#failure", "api_timeout")
    page.locator("#run").click()
    page.locator("#trace").scroll_into_view_if_needed()
    page.screenshot(path=out / "03_execution_trace.png", full_page=False)
    page.locator("#evaluation").scroll_into_view_if_needed()
    page.screenshot(path=out / "04_evaluation_lab.png", full_page=False)
    page.locator("#architecture").scroll_into_view_if_needed()
    page.screenshot(path=out / "05_architecture.png", full_page=False)
    page.locator("#evaluation").scroll_into_view_if_needed()
    page.screenshot(path=out / "06_test_results.png", full_page=False)
    browser.close()
