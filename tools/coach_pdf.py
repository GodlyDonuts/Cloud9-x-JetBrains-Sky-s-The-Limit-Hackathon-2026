"""Render the app's print mode from a disposable local server. Playwright is optional."""

import argparse
from contextlib import contextmanager
from pathlib import Path
import sys
from threading import Thread

from playwright.sync_api import sync_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from metis.server import Handler, ThreadingHTTPServer  # noqa: E402


@contextmanager
def example_server():
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as httpd:
        t = Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        try:
            yield f"http://127.0.0.1:{httpd.server_port}"
        finally:
            httpd.shutdown()
            t.join()


def render(path, scenario, budget):
    path.parent.mkdir(parents=True, exist_ok=True)
    with example_server() as server, sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_default_timeout(6000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(server, wait_until="networkidle")

        def click(key, v=None):
            where = "dialog" if page.locator("dialog[open]").count() else "main"
            field = "" if not v else f'[data-val="{v}"]'
            page.locator(f"{where} [data-do={key}]{field}").first.click()

        if scenario == "defense":
            click("cases")
            click("caseSeat", "S")
            click("case", "150")
            expect(page.locator("main")).to_contain_text("Gnar on fourth pick")
            click("practice")
        elif scenario == "fork":
            page.locator("nav a[href='#practice']").click()
        else:
            click("cut")
            click("cutDepth", "wide")
            if scenario == "ability":
                click("ability", "Yunara|clear")
                click("abilityRehearse")
            else:
                click("rehearseCut")
        page.select_option("#budget", str(budget))
        page.emulate_media(media="print")
        expect(page.locator("#coachSheet")).to_be_visible()
        page.evaluate("document.fonts.ready")
        page.pdf(path=str(path), format="A4", print_background=True, prefer_css_page_size=True)
        browser.close()
        if errors:
            raise AssertionError(errors)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("path", type=Path)
    cli.add_argument("--scenario", choices=["fork", "ability", "ban", "defense"], default="ability")
    cli.add_argument("--minutes", type=int, choices=range(15, 91, 15), default=60)
    opts = cli.parse_args()
    render(opts.path, opts.scenario, opts.minutes)
