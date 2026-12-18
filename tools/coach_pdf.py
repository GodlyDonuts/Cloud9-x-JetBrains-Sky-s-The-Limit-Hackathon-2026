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


RELAY = ("relay", "last-pick", "clock", "wall")


def render(path, scenario, budget):
    path.parent.mkdir(parents=True, exist_ok=True)
    with example_server() as server, sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_default_timeout(6000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        starts = {
            "wall": "#relay/wall",
            "clock": "#relay/clock?phase=program",
            "last-pick": "#relay/last",
            "relay": "#relay/practice",
            "fifth": "#relay/fifth",
            "infernal": "#infernal",
            "wave": "#wave",
            "contact": "#wave",
        }
        page.goto(server + starts.get(scenario, "#lab"), wait_until="networkidle")

        def click(key, v=None):
            where = "dialog" if page.locator("dialog[open]").count() else "main"
            field = "" if not v else f'[data-val="{v}"]'
            page.locator(f"{where} [data-do={key}]{field}").first.click()

        if scenario in RELAY:
            if scenario == "wall":
                click("rlWallEdit", "restore")
                click("rlWallEdit", "250")
                click("rlWallEdit", "restore")
                page.locator(".rlChapters [data-do=rlPage][data-val='3']").click()
                expect(page.locator("#coachSheet")).to_contain_text("Aim −11°")
            elif scenario == "clock":
                click("rlUseOrder", "Poppy|K'Sante")
                expect(page.locator(".rlMedal")).to_contain_text("Team rule")
                page.locator(".rlChapters [data-do=rlPage][data-val='3']").click()
                expect(page.locator("#coachSheet")).to_contain_text("10 / 10")
            elif scenario == "last-pick":
                click("rlChooseCall", "react")
                page.locator(".rlChapters [data-do=rlPage][data-val='3']").click()
                expect(page.locator("#coachSheet")).to_contain_text("7 / 7")
            else:
                expect(page.locator("#coachSheet")).to_contain_text("34 / 36")
        elif scenario == "fifth":
            click("rlFScene", "try")
            click("rlFScene", "fix")
            click("rlFField", "2")
            expect(page.locator("main .rlField")).to_contain_text("Jayce")
            click("rlPage", "3")
            sheet = page.locator("#coachSheet")
            for cue in (
                "First contact",
                "3 / 3",
                "Skarner",
                "Frog · Jayce",
                "Blaber · Wukong",
                "Annie first",
                "Wukong first",
                "+2,257",
                "−1,137",
            ):
                expect(sheet).to_contain_text(cue)
        elif scenario == "infernal":
            if budget and budget != 15:
                raise ValueError("The Infernal drill takes 15 minutes.")
            click("inCall", "0")
            click("inFrame", "4")
            click("inModel")
            click("inRaise")
            click("inEdge")
            click("inStress", "1")
            expect(page.locator(".inProbe b")).to_have_text(
                ["Exposed", "Pass", "Short"]
            )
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
        if scenario in RELAY:
            numbers = [budget] if budget else [1, 2, 3]
        elif scenario == "fifth":
            numbers = [None]
        elif scenario in ("wave", "contact"):
            numbers = [30]
        elif scenario == "infernal":
            numbers = [15]
        for number in numbers:
            destination = (
                path
                if budget or scenario == "fifth"
                else path.with_name(f"{scenario}-{number}.pdf")
            )
            page.emulate_media(media="screen")
            if scenario in RELAY:
                click("rlBudget", str(number))
                expect(
                    page.locator("main .rlConstraint button[aria-pressed=true]").first
                ).to_have_text(str(number))
            elif scenario not in ("wave", "contact", "infernal", "fifth"):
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
                unit = "slots" if scenario in RELAY else "minutes"
                limit = f" at {number} {unit}" if number else ""
                errors.append(f"{scenario}{limit} spans {pages} pages")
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
            *RELAY,
            "fifth",
            "all",
        ],
        default="repair",
    )
    cli.add_argument("--minutes", type=int, choices=range(15, 91, 15))
    cli.add_argument(
        "--slots",
        type=int,
        choices=[1, 2, 3],
        help="Lineup or scrim limit in the roster exercises.",
    )
    opts = cli.parse_args()
    if (
        opts.slots
        and opts.scenario not in RELAY
        or opts.minutes
        and opts.scenario in (*RELAY, "fifth")
    ):
        cli.error(
            "Use --slots for relay, last-pick, clock or wall and --minutes for the archive. "
            "The fifth sheet uses a fixed protocol."
        )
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
            *RELAY,
        ):
            render(opts.path / "sheet.pdf", scenario, None)
        render(opts.path / "fifth.pdf", "fifth", None)
    elif opts.scenario == "fifth":
        render(opts.path, opts.scenario, None)
    elif opts.scenario in RELAY:
        render(opts.path, opts.scenario, opts.slots or 2)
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
