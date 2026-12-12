"""Verify the primary mix workflow on actual Chromium."""
import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

MIX = b"cement,slag,fly_ash,water,superplasticizer,coarse,fine,age\n540,0,0,162,2.5,1040,676,28"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--chromium")
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--ignore-https-errors", action="store_true")
    args = parser.parse_args()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 1040}, ignore_https_errors=args.ignore_https_errors)
        errors = []
        page.on("pageerror", lambda exception: errors.append(str(exception)))
        page.goto(args.url, wait_until="domcontentloaded")
        page.get_by_role("heading", name="Mix composition").wait_for()
        page.get_by_role("button", name="Estimate strength").click()
        page.get_by_role("heading", name="Strength estimate").wait_for()
        page.evaluate("document.fonts.ready")
        if args.captures:
            args.captures.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=args.captures / "workspace.png")
        page.get_by_role("button", name="Pin selected sample for comparison").click()
        page.get_by_role("button", name="Estimate strength").click()
        page.get_by_role("heading", name="Pinned sample comparison").wait_for()
        page.locator("input[type=file]").set_input_files({"name": "mix.csv", "mimeType": "text/csv", "buffer": MIX})
        assert page.get_by_role("spinbutton", name="Cement").input_value() == "540"
        page.locator("input[type=file]").set_input_files({"name": "mix.csv", "mimeType": "text/csv", "buffer": b"invalid"})
        assert "exactly one composition row" in page.get_by_role("alert").inner_text()
        with page.expect_download() as export:
            page.get_by_role("button", name="Export estimates").click()
        assert export.value.suggested_filename == "materialmind-estimates.json"
        page.get_by_role("link", name="Literature", exact=True).click()
        page.get_by_role("textbox", name="Search papers and guidance").fill("curing hydration")
        page.get_by_role("button", name="Search", exact=True).click()
        page.get_by_role("link", name="Guide for Curing of Portland Cement Concrete Pavements").wait_for()
        page.get_by_role("link", name="Overview").click()
        page.get_by_role("heading", name="Explore how mix design shapes strength.").wait_for()
        if args.captures:
            page.screenshot(path=args.captures / "overview.png")
        page.set_viewport_size({"width": 390, "height": 844})
        page.get_by_role("link", name="Open mix studio").click()
        page.get_by_role("button", name="Estimate strength").click()
        page.get_by_role("heading", name="Strength estimate").wait_for()
        assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
        if args.captures:
            page.screenshot(path=args.captures / "mobile.png")
        assert not errors, errors
        browser.close()
    print("Desktop and mobile workflows passed.")


if __name__ == "__main__":
    main()
