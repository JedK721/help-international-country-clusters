"""Screenshot every page of the running dashboard (default http://localhost:8599), full height.
Usage: python screenshot_pages.py <output folder> [port] [light|dark]   (needs the playwright package and its browser)"""
import glob
import os
import sys

from playwright.sync_api import sync_playwright

out = sys.argv[1]
port = sys.argv[2] if len(sys.argv) > 2 else "8599"
scheme = sys.argv[3] if len(sys.argv) > 3 else "light"
PAGES = ["", "country", "groups", "explore", "need_score", "checks", "about"]
exe = glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell"))[0]
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=exe)
    page = browser.new_page(viewport={"width": 1440, "height": 900}, color_scheme=scheme)
    for i, path in enumerate(PAGES):
        page.goto(f"http://localhost:{port}/{path}", wait_until="domcontentloaded")
        page.wait_for_selector("[data-testid=stMainBlockContainer]", timeout=60000)
        page.wait_for_timeout(7000)
        height = page.evaluate("document.querySelector('[data-testid=stMain]').scrollHeight")
        page.set_viewport_size({"width": 1440, "height": max(900, height + 40)})
        page.wait_for_timeout(3000)
        page.screenshot(path=f"{out}/{i}_{path or 'overview'}_{scheme}.png", full_page=True)
        page.set_viewport_size({"width": 1440, "height": 900})
        print("shot", path or "overview", height, flush=True)
    browser.close()
