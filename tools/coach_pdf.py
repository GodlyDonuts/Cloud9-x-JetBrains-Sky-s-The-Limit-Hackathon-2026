"""Render the app's print mode from a disposable local server. Playwright is optional."""

import argparse
import re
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
        page.goto(
            server
            + (
                "#infernal"
                if scenario == "infernal"
                else "#wave"
                if scenario in ("wave", "contact")
                else "#lab"
            ),
            wait_until="networkidle",
        )

        def click(key, v=None):
            where = "dialog" if page.locator("dialog[open]").count() else "main"
            field = "" if not v else f'[data-val="{v}"]'
            page.locator(f"{where} [data-do={key}]{field}").first.click()

        if scenario == "infernal":
            if budget and budget != 15:
                raise ValueError("The Infernal drill takes 15 minutes.")
            click("inCall", "0")
            click("inFrame", "4")
            click("inModel")
            click("inRaise")
            click("inEdge")
            click("inStress", "1")
            expect(page.locator(".inProbe b")).to_have_text(["Exposed", "Pass", "Short"])
            click("inPractice")
            expect(page.locator(".inPractice")).to_contain_text("One order passes")
            expect(page.locator("#coachSheet")).to_contain_text("passes only at 3,716")
        elif scenario in ("wave", "contact"):
            if budget and budget != 30:
                raise ValueError("The paired wave test takes 30 minutes.")
            click("wvFirst", "Annie")
            click("wvTiming", "sequential")
            click("wvPlay")
            if scenario == "contact":
                click("wvDuel")
                expect(page.locator("dialog[open] .wvPressure")).to_be_visible(
                    timeout=20000
                )
                click("wvToggleTop", "0")
                expect(page.locator(".wvPressure")).to_contain_text("One finish holds.")
                click("wvAdopt")
                expect(page.locator("dialog")).not_to_be_visible()
                click("wvOcean")
                click("wvCover")
                click("wvBind")
                expect(page.locator(".wvProtocol")).to_contain_text("Staff only")
            else:
                click("wvDrill")
            expect(page.locator(".wvNotebook")).to_contain_text("Who clears mid?")
        elif scenario == "repair":
            if budget and budget > 60:
                raise ValueError(
                    "The repaired playbook contains four 15-minute drills."
                )
            click("book")
            click("bkAttack")
            click("bkSwap")
            click("bkDrill")
            click("bkSend")
            expect(page.locator("#runTest h3")).to_have_text("Pantheon + Renekton")
        elif scenario == "evidence":
            click("rpGo", "0")
            click("rpRoute", "1")
            click("rpPractice")
            expect(page.locator("main")).to_contain_text("Who covers bottom?")
        elif scenario == "defense":
            click("cases")
            click("caseSeat", "S")
            click("case", "150")
            expect(page.locator("main")).to_contain_text("Gnar on fourth pick")
            click("practice")
        elif scenario == "roles":
            click("cases")
            click("vsInspect", "209")
            expect(page.locator(".vsInstrument")).to_be_visible()
            click("vsPick", "Ambessa")
            click("vsApply", "both")
            click("practiceFixed")
            expect(page.locator(".runAgenda")).to_contain_text("Sejuani + Sylas")
        elif scenario == "reply":
            click("cases")
            click("case", "203")
            expect(page.locator("dialog")).not_to_be_visible(timeout=20000)
            click("choose", "Malphite")
            click("practice")
            expect(page.locator("#runTest")).to_contain_text("Lock Ambessa + Ryze.")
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
        numbers = (
            [budget] if budget else range(15, 61 if scenario == "repair" else 91, 15)
        )
        if scenario in ("wave", "contact"):
            numbers = [30]
        elif scenario == "infernal":
            numbers = [15]
        for number in numbers:
            destination = path if budget else path.with_name(f"{scenario}-{number}.pdf")
            page.emulate_media(media="screen")
            if scenario not in ("wave", "contact", "infernal"):
                page.select_option("#budget", str(number))
            page.emulate_media(media="print")
            expect(page.locator("#coachSheet")).to_be_visible()
            page.evaluate("document.fonts.ready")
            pdf = page.pdf(
                path=str(destination),
                format="A4",
                print_background=True,
                prefer_css_page_size=True,
            )
            # Chromium PDF page entries are distinct from /Pages and /PageLabels.
            pages = len(re.findall(rb"/Type\s*/Page\b", pdf))
            print(f"{destination} · {pages} page(s)", flush=True)
            if pages != 1:
                errors.append(f"{scenario} at {number} minutes spans {pages} pages")
        browser.close()
        if errors:
            raise AssertionError(errors)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("path", type=Path)
    cli.add_argument(
        "--scenario",
        choices=[
            "repair",
            "fork",
            "reply",
            "ability",
            "ban",
            "defense",
            "evidence",
            "roles",
            "wave",
            "contact",
            "infernal",
            "all",
        ],
        default="repair",
    )
    cli.add_argument("--minutes", type=int, choices=range(15, 91, 15))
    opts = cli.parse_args()
    if opts.scenario == "all":
        for scenario in (
            "repair",
            "fork",
            "reply",
            "ability",
            "ban",
            "defense",
            "evidence",
            "roles",
            "wave",
            "contact",
            "infernal",
        ):
            render(opts.path / "sheet.pdf", scenario, None)
    else:
        render(
            opts.path,
            opts.scenario,
            opts.minutes
            or (
                15
                if opts.scenario == "infernal"
                else 30
                if opts.scenario in ("wave", "contact")
                else 45
            ),
        )
