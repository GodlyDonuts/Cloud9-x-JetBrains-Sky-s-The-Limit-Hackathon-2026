"""Optional Playwright interaction tests against a disposable loopback server."""
import argparse
import json
import sys
from pathlib import Path
from threading import Thread
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from metis.server import Handler, ThreadingHTTPServer  # noqa: E402


def exercise(page, origin, screenshots):
    errors, external = [], []
    page.set_default_timeout(6000)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.on("request", lambda request: external.append(request.url) if not request.url.startswith(origin) else None)

    def action(name, value=None, root=""):
        v = "" if value is None else f'[data-val="{value}"]'
        return page.locator(f'{root} [data-do="{name}"]{v}').first

    def capture(name):
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(150)
        if screenshots:
            page.screenshot(path=str(screenshots / f"{name}.png"), full_page=True)

    def navigate(name):
        page.locator(f'nav [href="#{name}"]').click()
        expect(page.locator('nav [aria-current="page"]')).to_have_attribute("href", "#"+name)

    def close():
        page.keyboard.press("Escape")
        expect(page.locator("dialog")).not_to_be_visible()

    page.goto(origin, wait_until="networkidle")
    main = page.locator("main")
    dialog = page.locator("dialog")
    expect(main).to_contain_text("Team Liquid")
    expect(main).to_contain_text("Malphite + Wukong")
    capture("opening")
    action("blind").click()
    expect(main).not_to_contain_text("Malphite + Wukong")
    action("choose","Wukong").click()
    expect(page.locator(".controls")).to_contain_text("Pantheon")
    action("retry").click()
    action("sequence").click()
    expect(dialog).to_contain_text("Prefer one map plan")
    action("undoEdit").click()
    action("substitution").click()
    expect(dialog).to_contain_text("1 → 3")
    action("choose","Wukong","dialog").click()
    expect(page.locator(".controls")).to_contain_text("Side pressure")
    action("retry").click()
    action("case","151").click()
    expect(main).to_contain_text("Galio + Malphite")
    action("view", "1").click()
    expect(page.locator(".caption")).to_contain_text("K'Sante top")
    action("choose", "Galio").click()
    expect(page.locator(".controls")).to_contain_text("Side pressure")
    action("answers").click()
    action("answer", "Vi").click()
    expect(page.locator(".controls")).to_contain_text("Vi")
    capture("pivot")
    action("practice").click()
    expect(main).to_contain_text("One block left")
    page.select_option("#budget", "30")
    page.select_option("#priority", "side")
    expect(main).to_contain_text("Hold four")
    with page.expect_download() as d:
        action("save").click()
    assert "K'Sante" in d.value.path().read_text()
    capture("practice")
    navigate("lab")
    action("lock").click()
    expect(main).to_contain_text("Draft complete")
    page.select_option("#horizon","4")
    action("reserve").click()
    expect(dialog).to_contain_text("40 slots")
    capture("reserves")
    close()
    action("advance").click()
    expect(main).to_contain_text("Shared series locks · 10")
    expect(action("draft","Galio")).to_have_count(0)
    action("draft","Varus").click()
    expect(main).to_contain_text("Current bans · 1 / 10")
    action("undo").click()
    expect(main).to_contain_text("Current bans · 0 / 10")
    action("undo").click()
    expect(main).to_contain_text("Draft complete")
    action("rewind").click()
    expect(main).to_contain_text("Take their seat")
    action("hinge").click()
    expect(dialog).to_contain_text("Ryze top")
    capture("flex")
    action("challenge").click()
    expect(dialog).to_contain_text("19 legal fourth picks")
    action("undoEdit").click()
    expect(main).to_contain_text("26 replies")
    action("attack").click()
    expect(dialog).to_contain_text("Both exact finishes")
    action("repair").click()
    expect(dialog).to_contain_text("After the ban change")
    action("restore",root="dialog").click()
    expect(main).to_contain_text("26 replies")
    action("why").click()
    action("sensitivity").click()
    expect(dialog).to_contain_text("3 prior picks")
    action("threshold","3").click()
    expect(main).to_contain_text("20 replies")
    action("pools").click()
    page.select_option("#minimum","2")
    expect(main).to_contain_text("26 replies")
    page.fill("#filter","Malphite")
    page.locator('[data-champ="Malphite"]').uncheck()
    expect(page.locator('[data-champ="Malphite"]')).not_to_be_checked()
    expect(page.locator(".legend")).not_to_contain_text("Galio + Malphite")
    action("resetPools").click()
    expect(main).to_contain_text("Galio + Malphite")
    action("all").click()
    action("choose","Lee Sin","dialog").click()
    expect(page.locator(".controls")).to_contain_text("Lee Sin")
    action("retry").click()
    action("reveal").click()
    expect(dialog).to_contain_text("Sion + Anivia")
    close()
    navigate("evidence")
    action("exposure","0").click()
    expect(dialog).to_contain_text("12 second-seat games")
    close()
    action("tab","audit").click()
    expect(main).to_contain_text("23 openings")
    capture("audit")
    action("tab","transfer").click()
    action("unseal").click()
    expect(main).to_contain_text("Lucian + Milio")
    capture("transfer")
    action("tab","feed").click()
    expect(main).to_contain_text("2 / 5 converged")
    action("window","0").click()
    expect(dialog.locator(".movement")).to_be_visible()
    capture("movement")
    close()
    page.select_option("#fixtureDate","2026-10-13")
    expect(main).to_contain_text("4 games")
    sample = page.request.post(origin+"/api/fixture",data={}).json()
    page.set_input_files("#report",{"name":"fixture.json","mimeType":"application/json",
                                    "buffer":json.dumps(sample).encode()})
    expect(main).to_contain_text("Unload report")
    action("fixture").click()
    navigate("series")
    capture("series")
    with page.expect_download() as saved:
        action("exportCase").click()
    series_data=saved.value.path().read_bytes()
    assert b'macro' not in series_data
    action("clear").click()
    action("confirmClear").click()
    expect(main).to_contain_text("Turn 1 of 20")
    page.select_option("#first","Team Liquid")
    expect(main).to_contain_text("Team Liquid to ban")
    page.set_input_files("#loadCase",{"name":"series.json","mimeType":"application/json",
                                     "buffer":series_data})
    expect(main).to_contain_text("Turn 17 of 20")
    action("cases").click()
    action("case","190","dialog").click()
    expect(main).to_contain_text("FlyQuest")
    action("choose","Aurora").click()
    expect(page.locator(".controls")).to_contain_text("Side pressure")
    action("retry").click()
    action("choose","Taliyah").click()
    expect(page.locator(".controls")).to_contain_text("River collapse")
    action("cases").click()
    action("case","132","dialog").click()
    expect(main).to_contain_text("No supported fork")
    action("reset").click()
    expect(main).to_contain_text("Team Liquid")
    for w,h in [(1440,960),(1280,720),(1024,768),(850,900),(390,844),(320,744)]:
        page.set_viewport_size(dict(width=w,height=h))
        for room in ["lab","series","practice","evidence"]:
            navigate(room)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (w,room,"overflow")
            if w in (390,1440) and room=="lab":
                capture(room+str(w))
    assert not errors,errors
    assert not external,external
    print("Passed draft replay, opponent picks, flex removal, counterexample repair, pools, exposure, series, holdout, local import, practice, export and six viewports. No external requests.")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshots",type=Path)
    parser.add_argument("--webkit",action="store_true")
    args=parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as temp, ThreadingHTTPServer(("127.0.0.1",0),Handler) as server, sync_playwright() as p:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=(p.webkit if args.webkit else p.chromium).launch(downloads_path=temp)
        try:
            exercise(browser.new_page(viewport=dict(width=1366,height=768),reduced_motion="reduce"),
                     f"http://127.0.0.1:{server.server_port}",args.screenshots)
        finally:
            browser.close()
            server.shutdown()
