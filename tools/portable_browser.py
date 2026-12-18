"""Exercise the actual double-click edition. Only Playwright is needed by the tester."""

import argparse
from pathlib import Path
from time import perf_counter
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from tools.relay_browser import check_fifth, check_relay


def check(playwright, path, browser, shots=None):
    engine = getattr(playwright, browser).launch()
    # WebKit refuses the initial file navigation in airplane mode. Abort
    # network routes and audit every request independently in both engines.
    context = engine.new_context(
        viewport={"width": 1366, "height": 768},
        offline=browser != "webkit",
        reduced_motion="reduce",
        service_workers="block",
    )
    context.route("http**://**", lambda route: route.abort())
    errors, external = [], []
    context.on(
        "request",
        lambda request: (
            external.append(request.url[:180])
            if urlsplit(request.url).scheme not in {"data", "blob"}
            and request.url.split("#")[0] != path.as_uri()
            else None
        ),
    )
    page = context.new_page()
    page.set_default_timeout(6000)
    page.on("pageerror", lambda error: errors.append(str(error)[:320]))
    page.on(
        "console",
        lambda msg: errors.append(msg.text[:320]) if msg.type == "error" else None,
    )
    try:
        start = perf_counter()
        page.goto(path.as_uri(), wait_until="domcontentloaded")
        page.wait_for_selector(".fpRack .fpPanel")
        page.evaluate("document.fonts.ready")
        first = perf_counter() - start
        print(f"{browser} · {first:.3f}s to interactive pairs and fonts", flush=True)
        assert page.evaluate(
            "document.fonts.check('32px Atlas') && document.fonts.check('16px Hanken')"
        )

        def action(name, value=None, root=""):
            val = "" if value is None else f'[data-val="{value}"]'
            return page.locator(f'{root} [data-do="{name}"]{val}').first

        def close():
            page.keyboard.press("Escape")
            expect(page.locator("dialog")).not_to_be_visible()

        def capture(name):
            page.evaluate("document.fonts.ready")
            page.evaluate("Promise.all([...document.images].map(n=>n.decode()))")
            if shots is not None:
                shots.mkdir(exist_ok=True, parents=True)
                page.screenshot(
                    path=shots / (browser + "-" + name + ".png"), full_page=True
                )

        action("rlArchive").click()
        expect(page.locator("dialog")).to_contain_text("Field guide")
        expect(page.locator("dialog details")).to_have_count(7)
        close()
        check_fifth(page, action, close, capture)
        assert page.locator(".rlBrass").evaluate(
            "async n => {await n.decode();return n.naturalWidth>0}"
        )
        check_relay(page, action, close, capture)
        expect(page.locator(".rlAlive")).to_have_count(8)
        print(f"{browser} · walkthrough passed · {len(external)} external requests")
    finally:
        engine.close()
        assert not errors and not external, (errors[:3], external[:3])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("path", type=Path, nargs="?", default=Path("artifacts/METIS.html"))
    cli.add_argument("--shots", type=Path)
    cli.add_argument(
        "--browser", choices=["chromium", "webkit", "firefox"], default="chromium"
    )
    opts = cli.parse_args()
    with sync_playwright() as runtime:
        check(runtime, opts.path.resolve(strict=True), opts.browser, opts.shots)
