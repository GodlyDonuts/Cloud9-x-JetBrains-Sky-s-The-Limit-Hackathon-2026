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
    page.on(
        "request",
        lambda request: external.append(request.url) if not request.url.startswith(origin) else None,
    )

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
        expect(page.locator('nav [aria-current="page"]')).to_have_attribute("href", "#" + name)

    def close():
        page.keyboard.press("Escape")
        expect(page.locator("dialog")).not_to_be_visible()

    page.goto(origin, wait_until="networkidle")
    main = page.locator("main")
    dialog = page.locator("dialog")
    expect(main).to_contain_text("Team Liquid")
    expect(main).to_contain_text("Malphite + Wukong")
    capture("opening")
    action("cut").click()
    expect(dialog).to_contain_text("2 of 29 bans")
    expect(dialog).to_contain_text("Gragas + Xin Zhao")
    action("cutDepth", "wide").click()
    expect(dialog).to_contain_text("Only Xin Zhao")
    expect(dialog).to_contain_text("72 enemy pairs")
    capture("intervention")
    page.locator(".blockers summary").nth(1).click()
    expect(dialog).to_contain_text("Morgan played K'Sante")
    action("cutVeto").click()
    expect(dialog).to_contain_text("1 → 0 bans")
    action("cutDepth", "wide").click()
    action("rehearseCut").click()
    expect(main).to_contain_text("One pair to rehearse")
    expect(main).to_contain_text("Annie + Malphite")
    with page.expect_download() as file:
        action("save").click()
    memo = file.value.path().read_text()
    assert "Ban Xin Zhao" in memo and "Blaber · Malphite" in memo
    capture("fixed")
    action("restoreCut").click()
    expect(main).to_contain_text("595 route pairs")
    action("cut").click()
    action("cutDepth", "wide").click()
    action("ability", "Yunara|clear").click()
    expect(dialog).to_contain_text("1 / 42")
    expect(dialog).to_contain_text("41 / 42")
    expect(dialog).to_contain_text("Gwen + Malphite")
    expect(dialog).to_contain_text("Sentinels")
    capture("ability")
    action("abilityRehearse").click()
    expect(main).to_contain_text("Yunara · clear available")
    action("waves").click()
    expect(dialog).to_contain_text("Yunara clears while Twisted Fate rotates")
    close()
    page.emulate_media(media="print")
    expect(page.locator("#coachSheet")).to_be_visible()
    expect(page.locator("#coachSheet")).to_contain_text("Gwen + Malphite")
    page.emulate_media(media="screen")
    action("restoreCut").click()
    expect(main).to_contain_text("595 route pairs")
    action("roster").click()
    expect(dialog).to_contain_text("Thanatos")
    action("observations", "Top|Malphite").click()
    expect(dialog).to_contain_text("1 of 43")
    close()
    action("choose", "Xin Zhao").click()
    expect(page.locator(".controls")).to_contain_text("Side pressure")
    action("scout").click()
    expect(dialog).to_contain_text("1 of 7")
    action("rankReport").click()
    expect(dialog).to_contain_text("42 / 66")
    close()
    action("retry").click()
    action("all").click()
    action("belief").click()
    page.locator("#leak").fill("70")
    expect(dialog).to_contain_text("70%")
    action("useMix").click()
    expect(dialog).to_contain_text("43%")
    capture("belief")
    close()
    action("blind").click()
    expect(main).not_to_contain_text("Malphite + Wukong")
    action("choose", "Wukong").click()
    expect(page.locator(".controls")).to_contain_text("Pantheon")
    action("escape").click()
    expect(dialog).to_contain_text("FlyQuest")
    capture("escape")
    action("veto").click()
    expect(dialog).to_contain_text("3 → 1 / 5")
    action("undoEdit").click()
    expect(main).to_contain_text("595 route pairs")
    action("sequence").click()
    expect(dialog).to_contain_text("Prefer one map plan")
    action("undoEdit").click()
    action("substitution").click()
    expect(dialog).to_contain_text("3 → 4")
    action("choose", "Xin Zhao", "dialog").click()
    expect(page.locator(".controls")).to_contain_text("Side pressure")
    action("retry").click()
    navigate("practice")
    action("waves").click()
    expect(dialog).to_contain_text("No practice timings")
    action("addRep").click()
    expect(dialog).to_contain_text("Enter all seven")
    for i, t in enumerate([8, 9, 11, 8, 7, 13, 11]):
        page.fill(f"#time{i}", str(t))
    action("addRep").click()
    expect(dialog).to_contain_text("wave must die")
    page.fill("#time4", "9")
    action("addRep").click()
    expect(dialog).to_contain_text("Keep separate jobs")
    expect(dialog).to_contain_text("Miss -2.0s")
    with page.expect_download() as export:
        action("exportReps").click()
    rep = export.value.path().read_bytes()
    assert json.loads(rep)["pairs"] == [[8, 9, 11, 8, 9, 13, 11]]
    action("removeRep").click()
    expect(dialog).to_contain_text("No practice timings")
    bad_log = json.loads(rep)
    bad_log["trial"]["patch"] = "other"
    page.set_input_files(
        "#repFile",
        {"name": "timing.json", "mimeType": "application/json", "buffer": json.dumps(bad_log).encode()},
    )
    expect(dialog).to_contain_text("Load a timing log made for this lineup")
    page.set_input_files(
        "#repFile", {"name": "timing.json", "mimeType": "application/json", "buffer": rep}
    )
    expect(dialog).to_contain_text("Miss -2.0s")
    capture("notebook-test-only")
    close()
    with page.expect_download() as d:
        action("save").click()
    memo = d.value.path().read_text()
    assert "Keep separate jobs" in memo and "Thanatos" in memo
    navigate("lab")
    action("case", "151").click()
    expect(main).to_contain_text("17 replies")
    action("pools").click()
    page.select_option("#playerMinimum", "0")
    expect(main).to_contain_text("26 replies")
    close()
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
    page.select_option("#horizon", "4")
    action("reserve").click()
    expect(dialog).to_contain_text("40 slots")
    capture("reserves")
    close()
    action("advance").click()
    expect(main).to_contain_text("Shared series locks · 10")
    expect(action("draft", "Galio")).to_have_count(0)
    action("draft", "Varus").click()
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
    action("restore", root="dialog").click()
    expect(main).to_contain_text("17 replies")
    action("pools").click()
    page.select_option("#playerMinimum", "0")
    expect(main).to_contain_text("26 replies")
    close()
    action("why").click()
    action("sensitivity").click()
    expect(dialog).to_contain_text("3 prior picks")
    action("threshold", "3").click()
    expect(main).to_contain_text("20 replies")
    action("pools").click()
    page.select_option("#minimum", "2")
    expect(main).to_contain_text("26 replies")
    page.fill("#filter", "Malphite")
    page.locator('[data-champ="Malphite"]').uncheck()
    expect(page.locator('[data-champ="Malphite"]')).not_to_be_checked()
    expect(page.locator(".legend")).not_to_contain_text("Galio + Malphite")
    action("resetPools").click()
    expect(main).to_contain_text("Galio + Malphite")
    action("pools").click()
    page.select_option("#playerMinimum", "0")
    expect(main).to_contain_text("26 replies")
    close()
    action("all").click()
    action("choose", "Lee Sin", "dialog").click()
    expect(page.locator(".controls")).to_contain_text("Lee Sin")
    action("retry").click()
    action("reveal").click()
    expect(dialog).to_contain_text("Sion + Anivia")
    close()
    navigate("evidence")
    action("exposure", "0").click()
    expect(dialog).to_contain_text("12 second-seat games")
    close()
    action("tab", "audit").click()
    expect(main).to_contain_text("10 openings")
    action("auditDepth", "0").click()
    expect(main).to_contain_text("23 openings")
    action("auditDepth", "2").click()
    expect(main).to_contain_text("4 openings")
    capture("audit")
    action("tab", "transfer").click()
    action("unseal").click()
    expect(main).to_contain_text("Lucian + Milio")
    capture("transfer")
    action("foresightPage", "roles").click()
    expect(main).to_contain_text("Corki")
    expect(main).not_to_contain_text("2 / 25")
    action("flexReveal").click()
    expect(main).to_contain_text("2 / 25")
    expect(main).to_contain_text("False alarm")
    capture("role-transfer")
    action("tab", "feed").click()
    expect(main).to_contain_text("2 / 5 converged")
    action("window", "0").click()
    expect(dialog.locator(".movement")).to_be_visible()
    capture("movement")
    close()
    page.select_option("#fixtureDate", "2026-10-13")
    expect(main).to_contain_text("4 games")
    sample = page.request.post(origin + "/api/fixture", data={}).json()
    page.set_input_files(
        "#report",
        {"name": "fixture.json", "mimeType": "application/json", "buffer": json.dumps(sample).encode()},
    )
    expect(main).to_contain_text("Unload report")
    action("fixture").click()
    navigate("series")
    capture("series")
    with page.expect_download() as saved:
        action("exportCase").click()
    series_data = saved.value.path().read_bytes()
    assert b"macro" not in series_data
    action("clear").click()
    action("confirmClear").click()
    expect(main).to_contain_text("Turn 1 of 20")
    page.select_option("#first", "Team Liquid")
    expect(main).to_contain_text("Team Liquid to ban")
    page.set_input_files(
        "#loadCase", {"name": "series.json", "mimeType": "application/json", "buffer": series_data}
    )
    expect(main).to_contain_text("Turn 17 of 20")
    action("cases").click()
    action("case", "190", "dialog").click()
    expect(main).to_contain_text("FlyQuest")
    action("pools").click()
    page.select_option("#playerMinimum", "0")
    expect(main).to_contain_text("Role catalog")
    close()
    action("choose", "Aurora").click()
    expect(page.locator(".controls")).to_contain_text("Side pressure")
    action("retry").click()
    action("choose", "Taliyah").click()
    expect(page.locator(".controls")).to_contain_text("River collapse")
    action("cases").click()
    action("case", "132", "dialog").click()
    expect(main).to_contain_text("No supported fork")
    action("reset").click()
    expect(main).to_contain_text("Team Liquid")
    action("cases").click()
    action("caseSeat", "S").click()
    action("case", "150", "dialog").click()
    expect(main).to_contain_text("Gnar on fourth pick")
    expect(main).to_contain_text("46 of 46")
    capture("defense")
    action("defensePair", "Aatrox|K'Sante").click()
    expect(dialog).to_contain_text("6 of 6")
    expect(dialog).to_contain_text("River collapse → Xin Zhao")
    action("defenseLast", "Xin Zhao").click()
    expect(dialog).to_contain_text("Xin Zhao last")
    capture("answer")
    action("defenseLock").click()
    expect(main).to_contain_text("Draft complete")
    expect(page.locator("#first")).to_have_value("LYON")
    action("rewind").click()
    expect(main).to_contain_text("Gnar on fourth pick")
    action("reveal").click()
    expect(dialog).to_contain_text("Cloud9 took Xin Zhao")
    expect(dialog).to_contain_text("last pick fell outside")
    close()
    action("defenseAudit").click()
    expect(dialog).to_contain_text("7 of 24")
    action("defenseAudit", "0", "dialog").click()
    expect(dialog).to_contain_text("19 of 24")
    close()
    action("defend", "Gwen").click()
    expect(main).to_contain_text("Gwen on fourth pick")
    action("defend", "Gnar").click()
    expect(main).to_contain_text("Gnar on fourth pick")
    action("defenseSort", "change").click()
    expect(page.locator("button.opponentRow")).to_have_count(2)
    navigate("evidence")
    expect(main).to_contain_text("LYON with first selection")
    navigate("practice")
    expect(main).to_contain_text("46 of 46 pairs covered")
    page.select_option("#budget", "30")
    expect(main).to_contain_text("45 of 46 pairs covered")
    expect(main).to_contain_text("Malphite + Vi")
    action("defensePair", "Malphite|Vi").click()
    expect(dialog).to_contain_text("Sejuani last")
    close()
    with page.expect_download() as saved:
        action("save").click()
    assert "Malphite + Vi → Outside practice menu" in saved.value.path().read_text()
    page.select_option("#budget", "45")
    expect(main).to_contain_text("Sejuani last")
    capture("defense-practice")
    for size in [320, 390, 768, 1024, 1366]:
        page.set_viewport_size(dict(width=size, height=800))
        for room in ["lab", "practice", "evidence", "series"]:
            navigate(room)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                size,
                room,
                "defense",
            )
    page.set_viewport_size(dict(width=1366, height=768))
    with page.expect_download() as saved:
        action("exportCase").click()
    loaded = json.loads(saved.value.path().read_bytes())
    assert loaded["seatHistory"] == [{"first": "Cloud9", "side": "red"}] * 2
    action("cases").click()
    action("prepare").click()
    expect(main).to_contain_text("Turn 1 of 20")
    expect(main).to_contain_text("30 Aug 2026")
    page.select_option("#newOpponent", "Team Liquid")
    expect(main).to_contain_text("Team Liquid")
    page.select_option("#first", "Team Liquid")
    expect(main).to_contain_text("Team Liquid to ban")
    action("pools").click()
    expect(dialog).to_contain_text("61 earlier games")
    expect(page.locator("#before")).to_have_value("2026-09-01")
    close()
    capture("prospective")
    with page.expect_download() as saved:
        action("exportCase").click()
    prospective = json.loads(saved.value.path().read_bytes())
    assert prospective["settings"]["prospective"] and prospective["settings"]["games"] == [[]]
    action("restore").click()
    expect(main).to_contain_text("Malphite + Wukong")
    for w, h in [(1440, 960), (1280, 720), (1024, 768), (850, 900), (390, 844), (320, 744)]:
        page.set_viewport_size(dict(width=w, height=h))
        for room in ["lab", "series", "practice", "evidence"]:
            navigate(room)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                w,
                room,
                "overflow",
            )
            if w in (390, 1440) and room == "lab":
                capture(room + str(w))
    assert not errors, errors
    assert not external, external
    print(
        "Passed draft replay, opponent picks, flex removal, counterexample repair, pools, exposure, series, holdout, local import, practice, export and six viewports. No external requests."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshots", type=Path)
    parser.add_argument("--webkit", action="store_true")
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    with (
        TemporaryDirectory() as temp,
        ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server,
        sync_playwright() as p,
    ):
        Thread(target=server.serve_forever, daemon=True).start()
        browser = (p.webkit if args.webkit else p.chromium).launch(downloads_path=temp)
        try:
            exercise(
                browser.new_page(viewport=dict(width=1366, height=768), reduced_motion="reduce"),
                f"http://127.0.0.1:{server.server_port}",
                args.screenshots,
            )
        finally:
            browser.close()
            server.shutdown()
