"""Optional Playwright interaction tests against a disposable loopback server."""

import argparse
import json
import random
import re
from itertools import combinations
import sys
from pathlib import Path
from threading import Thread
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from metis.server import Handler, ThreadingHTTPServer  # noqa: E402
from tools.relay_browser import check_fifth, check_relay  # noqa: E402


def check_allocations(page):
    """Independent enumerator for shared risks, reserved tests and time cuts."""
    rng = random.Random(1003)
    rows = []
    expected = []
    for n in range(1, 9):
        for case in range(6):
            weights = {str(i): rng.randint(0, 5) for i in range(n + 2)}
            drills = [
                dict(
                    risks=[str(i), str(n + i % 2)],
                    cost=rng.choice([15, 30]),
                    pinned=i == 0 and case % 2 == 0,
                )
                for i in range(n)
            ]
            if drills[0]["pinned"]:
                drills[0]["cost"] = 15
            span = 15 * case
            sets = []
            for size in range(n + 1):
                for items in combinations(range(n), size):
                    minutes = sum(drills[i]["cost"] for i in items)
                    if (
                        minutes > span
                        or span
                        and drills[0]["pinned"]
                        and 0 not in items
                    ):
                        continue
                    points = sum(
                        weights[t]
                        for t in {t for i in items for t in drills[i]["risks"]}
                    )
                    sets.append(
                        (points, -minutes, -sum(2**i for i in items), list(items))
                    )
            for j in range(-1, n):
                forced = [entry for entry in sets if j in entry[3]]
                points, negative, _, indices = max(forced or sets)
                rows.append([drills, weights, span, str(j) if j >= 0 else None])
                expected.append([points, -negative, indices, j >= 0 and not forced])
    actual = page.evaluate(
        """async rows=>{
      const {allocate}=await import('/rehearsal.js')
      return rows.map(row=>{
        const result=allocate(...row)
        return [result.score,result.minutes,result.selected.map(x=>row[0].indexOf(x)),!!result.missed]
      })
    }""",
        rows,
    )
    assert actual == expected, next(
        (row, a, b) for row, a, b in zip(rows, actual, expected) if a != b
    )


def check_contact(page):
    """Verify all assignments, retargeting and every minimal repair independently."""
    from itertools import permutations, product
    from collections import Counter

    answers = page.evaluate("""async()=>{
       const {contact}=await import('/contact.js')
       return Array.from({length:64},(_,i)=>contact(i))
    }""")
    assert len(answers) == 64

    def options(mask, j):
        return {
            u
            for u, v in permutations((0, 1))
            if (mask >> (3 * u)) & 1 and (mask >> (3 * v + j)) & 1
        }

    def fixed(mask):
        return options(mask, 1) & options(mask, 2)

    for mask, result in enumerate(answers):
        left, right = (options(mask, j) for j in (1, 2))
        early = fixed(mask)
        assert result["kind"] == (
            "early" if early else "react" if left and right else "stop"
        )
        assert early == set(result["fixed"])
        assert [set(entry["valid"]) for entry in result["entries"]] == [left, right]
        if result["kind"] != "stop":
            a, b = result["calls"]
            assert a in left and b in right and (a == b) == bool(early)
        possible = [n for n in range(64) if n & mask == mask and fixed(n)]
        size = min((n ^ mask).bit_count() for n in possible)
        assert result["cost"] == size
        expected = {n for n in possible if (n ^ mask).bit_count() == size and n != mask}
        assert {x["next"] for x in result["repairs"]} == expected
    assert Counter(r["kind"] for r in answers) == {"stop": 47, "early": 15, "react": 2}
    runs = [
        dict(wave=w, leave=9, arrive=12, set=max(w, p), contact=c, confirm=t, exit=e)
        for w, c, t, e, p in product(
            (6, 12, 14),
            (10, 12, 13),
            (None, 11, 12, 13, 14),
            ("caught", "clear", "uncertain"),
            (12, 13, 15),
        )
    ]
    results = page.evaluate(
        """async runs=>{
      const {measureRun}=await import('/wave-notebook.js')
      return runs.map(r=>measureRun(r,0).status)
    }""",
        runs,
    )
    for r, status in zip(runs, results):
        lag = min(
            [
                r["contact"] - r[k]
                for k in ("wave", "arrive", "set", "confirm")
                if r[k] is not None
            ]
        )
        if r["exit"] == "caught" or lag < 0 or r["confirm"] is None:
            assert status == "Failed"
        elif not lag or r["exit"] == "uncertain":
            assert status == "Review"
        else:
            assert status == "Passed"

    assert page.evaluate("""async()=>{
      const {measureRun}=await import('/wave-notebook.js')
      const run={wave:5,leave:7,arrive:11,set:12,contact:14,confirm:13,exit:'clear'}
      return [{exit:'void'},{exit:'failed'},{exit:'concede'},{exit:'caught'},
         {...run,set:10},{...run,exit:'void'}, {...run,arrive:7}, {...run,leave:4}, {...run,confirm:9.11},
         {...run,exit:'concede'}, {...run,set:15}].map(r=>{
           try{return measureRun(r,1).status}catch{return 'Invalid'}
         })
    }""") == [
        "Void",
        "Failed",
        "Conceded",
        "Failed",
        *["Invalid"] * 5,
        "Conceded",
        "Failed",
    ]


def check_probes(page):
    """Independent cue, action and exit order on every script for each trigger."""
    from itertools import product

    rows, expected = [], []
    for trigger, mask, decision, exit_type in product(
        ("early", "late"),
        range(4),
        ("river", "jungle", "hold", "out"),
        ("clear", "caught", "uncertain"),
    ):
        commit = decision in {"river", "jungle"}
        cast = 1 if trigger == "early" else 5
        common = dict(choice=decision, exit=exit_type, cast=cast, wave=4, gate=6)
        if mask >= 2:
            for spent in ("yes", "no"):
                rows.append([mask, trigger, dict(**common, spent=spent)])
                if spent == "yes" or commit:
                    expected.append("False alarm")
                else:
                    expected.append(
                        dict(clear="Held", caught="Failed", uncertain="Review")[
                            exit_type
                        ]
                    )
            continue
        correct = decision == ("river", "jungle")[mask]
        for cue, ready in product(
            (None, 6, 7, 8), (None, 10, 11, 12) if commit else (None,)
        ):
            rows.append(
                [
                    mask,
                    trigger,
                    dict(
                        **common,
                        origin="none" if cue is None else "vision",
                        seen=cue,
                        call=7 if commit else None,
                        ready=ready,
                        danger=11,
                    ),
                ]
            )
            if not commit:
                expected.append(
                    dict(clear="Stood down", caught="Failed", uncertain="Review")[
                        exit_type
                    ]
                )
            elif not correct or exit_type == "caught" or ready in {None, 12}:
                expected.append("Failed")
            elif cue in {None, 8}:
                expected.append("Unverified")
            elif cue == 7 or ready == 11 or exit_type == "uncertain":
                expected.append("Review")
            else:
                expected.append("Answered")
    results = page.evaluate(
        """async rows=>{
       const {scriptFor,scoreProbe,breakdown}=await import('/read-test.js')
       const log=rows.map(([m,k,r])=>{const script=scriptFor(m,k);return {script,...scoreProbe(script,r)}})
       const ref={wave:4,cast:3,gate:5,origin:'destiny',seen:6,choice:'river',call:7,ready:10,danger:11,exit:'clear'}
       const reasons=[{seen:1},{gate:null},{seen:4.31},{gate:2},{call:11},{origin:'none'},
         {wave:3},{wave:2},{gate:3.5},{void:'missing'},{void:'garbage'}]
       const outcomes=reasons.map(r=>{
         try{return scoreProbe(scriptFor(0,'early'),{...ref,...r}).status}catch{return 'Invalid'}
       })
       return {status:log.map(d=>d.status),early:breakdown(log,'early'),late:breakdown(log,'late'),outcomes}
    }""",
        rows,
    )
    assert results["status"] == expected, next(
        (row, a, b) for row, a, b in zip(rows, results["status"], expected) if a != b
    )
    assert results["outcomes"] == [*["Invalid"] * 6, *["Void"] * 4, "Invalid"]
    for trigger in ("early", "late"):
        counts = results[trigger]
        group = [s for (_, k, _), s in zip(rows, expected) if k == trigger]
        assert counts["total"] == len(group)
        assert counts["falseAlarms"] == group.count("False alarm")
        assert counts["answered"] == group.count("Answered")
        assert counts["real"] + counts["controls"] == len(group)


def check_atlas(page, layer):
    """Compare actual screen-space targets to independent camera coordinates."""
    points = page.locator(".wvMap .rift").evaluate(
        """
        (svg,layer) => {
          const box=svg.querySelector(':scope > image').getBoundingClientRect()
          const center=(sel,X,Y)=>{
            const mark=svg.querySelector(sel)
            const pt=new DOMPoint(0,0).matrixTransform(mark.getScreenCTM())
            let x,y
            if(layer===1) {
              x=(X+120)/14990
              y=(14980-Y)/15100
            } else if(layer===2) {
              x=X/15000
              y=1-Y/15000
            } else {
              // Camera is above the southwest diagonal, aimed at mid lane.
              const pitch=174/Math.hypot(220,220,174)
              x=.5+(X-Y)/Math.SQRT2/22200
              y=.5+(15000-X-Y)/Math.SQRT2*pitch/14800
            }
            return Math.hypot(box.left+box.width*x-pt.x,box.top+box.height*y-pt.y)
          }
          if(box.width<100||box.height<100)throw Error('Missing map')
          return [
            center('.pin.river circle',9860,4410),
            center('.pin.side circle',4318,13875),
            center('.pin.side[transform]',7500,7500)
          ]
        }
    """,
        layer,
    )
    assert max(points) < 0.65, (layer, points)


def exercise_wave(page, action, close, capture):
    """Walk the study, including discarded branches, cue checks and scope."""
    main = page.locator("main")
    dialog = page.locator("dialog")

    def click(name, value=None):
        action("wv" + name, value, "dialog" if dialog.is_visible() else "main").click()
        expect(main).not_to_have_attribute("aria-busy", "true", timeout=30000)

    def check_layout(what):
        for w in (320, 390, 540, 731, 820, 999, 1000, 1120, 1366, 1440, 1920):
            page.set_viewport_size({"width": w, "height": 900})
            assert page.evaluate("""() => {
               const nav=[...document.querySelectorAll('nav a')]
               return document.documentElement.scrollWidth<=innerWidth &&
                 nav.every(e=>e.getBoundingClientRect().right<=innerWidth+1)
            }"""), (what, w)
            if w == 390:
                capture(what + "-mobile")
        page.set_viewport_size({"width": 1366, "height": 768})
        page.evaluate("scrollTo(0,0)")
        capture(what)

    expect(main).to_contain_text("Which ban breaks both plans?")
    expect(main).to_contain_text("9 ways to finish")
    expect(page.locator("nav [aria-current=page]")).to_have_attribute("href", "#wave")
    check_contact(page)
    check_probes(page)
    click("Ocean")
    expect(main).to_contain_text("Two Yeons.")
    expect(main.locator(".ocSurvey text").filter(has_text="TLAW Yeon")).to_have_count(2)
    expect(main.locator(".ocFoot a").first).to_have_attribute(
        "href", "https://www.youtube.com/watch?v=SO-B2H9Pko4&t=1188s"
    )
    check_layout("ocean")
    for i in range(7):
        click("Frame", i)
        expect(action("wvFrame", i)).to_have_attribute("aria-pressed", "true")
        for w, h in (
            (320, 640),
            (390, 844),
            (999, 750),
            (1103, 664),
            (1366, 768),
            (1500, 800),
            (1512, 700),
            (1920, 740),
            (1920, 1080),
        ):
            page.set_viewport_size(dict(width=w, height=h))
            # Catch partial markers and labels under the clock or observer note.
            obscured = page.evaluate("""() => {
              const area=e=>e.getBoundingClientRect()
              const boundary=area(document.querySelector('.ocFilm'))
              const previous=[...document.querySelectorAll('.ocTime,.ocNote')].map(area)
              const trouble=[]
              for(const el of document.querySelectorAll('.ocSurvey rect')){
                const name=el.nextElementSibling.textContent
                const label=area(el)
                const dot=area(el.parentNode.parentNode.querySelector('circle'))
                for(const box of [label,dot]){
                  if(box.left<boundary.left||box.right>boundary.right||
                    box.top<boundary.top||box.bottom>boundary.bottom) trouble.push([name,'crop'])
                  if(previous.some(a=>box.top<a.bottom&&box.bottom>a.top&&
                    box.left<a.right&&box.right>a.left))trouble.push([name,'overlap'])
                }
                if(area(el.nextElementSibling).width>label.width+0.5)trouble.push([name,'width'])
                previous.push(label,dot)
              }
              return trouble
            }""")
            assert not obscured, (i, w, h, obscured)
        page.set_viewport_size(dict(width=1366, height=768))
    expect(main).to_contain_text("Liquid took Ocean Drake at 13:19.")
    click("Footage")
    expect(dialog.locator(".ocRefs a")).to_have_count(7)
    close()
    click("SetLine")
    expect(main).to_contain_text("Who calls Neeko?")
    check_layout("coverage")
    click("Permit", 8)
    expect(main).to_contain_text("Leave river.")
    expect(main.locator("[data-do=wvBind]")).to_have_count(0)
    click("Case")
    expect(dialog).to_contain_text("Smallest changes")
    click("Repair")
    expect(main).to_contain_text("One call holds.")
    click("Posture", 43)
    click("Angle", 1)
    expect(main).to_contain_text("Jungle entry · Lulu covers Wukong")
    click("Bind")
    expect(main).to_contain_text("Staff only")
    expect(main).to_contain_text("Jungle entry")
    check_layout("pressure-practice")

    def download(k):
        with page.expect_download() as receipt:
            click(k)
        return receipt.value.path().read_text(encoding="utf-8")

    player1 = download("LogPlayer")
    staff = download("LogSave")
    assert (
        "Jungle entry" in player1
        and "River entry" in player1
        and "Staff only" not in player1
    )
    assert "Jungle entry" in staff and "River entry" not in staff
    assert player1.count("\n") > 8
    click("LogProbe")
    expect(main).to_contain_text("The false flank.")
    check_layout("blind")
    click("LogProbeNotes")
    expect(dialog).to_contain_text("independently")
    close()
    click("LogProbeTiming", "early")
    click("LogProbeDraw")
    title = main.locator(".rdSpread .wvPaper h2")
    original = title.text_content()
    route = "river" if "River" in original else "jungle"
    clone = "Clone" in original
    assert route.title() in original and ("Commit" in original or clone)
    expect(main.locator(".rdPlate")).to_be_visible()
    assert main.locator(".rdPlate").bounding_box()["width"] > 300
    click("LogProbeHide")
    expect(title).to_have_text("Script hidden.")
    expect(main.locator(".rdPlate")).to_have_attribute(
        "aria-label", "Proposed approaches to dragon. No entry disclosed."
    )
    assert player1 == download("LogPlayer")
    click("LogProbeBack")
    assert "Awaiting review" in download("LogSave")
    click("LogProbe")
    expect(title).to_have_text("Script hidden.")
    click("LogProbeShow")
    assert title.text_content() == original
    click("LogProbeScore")
    click("LogProbeSave")
    expect(dialog.locator("#rdError")).to_contain_text("Gate")
    fields = dict(cast=1, wave=2, gate=4)
    choices = dict(choice="hold" if clone else route, exit="clear")
    if clone:
        choices["spent"] = "no"
    else:
        fields.update(seen=1.5, call=3, ready=10, danger=12)
        choices["origin"] = "destiny"
    for k, v in fields.items():
        dialog.locator(f'input[name="{k}"]').fill(str(v))
    for k, v in choices.items():
        dialog.locator(f'select[name="{k}"]').select_option(v)
    dialog.locator("[name=note]").fill("<i>review</i> & comms")
    click("LogProbeSave")
    expect(main.locator(".rdLevel")).to_contain_text("Held" if clone else "Answered")
    click("LogProbeReview")
    expect(dialog).to_contain_text("<i>review</i> & comms")
    click("LogProbeCorrect")
    expect(dialog.locator("[name=note]")).to_have_value("<i>review</i> & comms")
    if clone:
        dialog.locator("[name=spent]").select_option("yes")
    else:
        dialog.locator("[name=seen]").fill("3.1")
    click("LogProbeUpdate")
    expect(main.locator(".rdLevel")).to_contain_text(
        "False alarm" if clone else "Unverified"
    )
    click("LogProbeReview")
    expect(dialog).to_contain_text("Superseded")
    close()
    click("LogProbeDraw")
    click("LogProbeVoid")
    click("LogProbeDiscard", "route")
    expect(main.locator(".rdLevel")).to_contain_text("Void")
    click("LogProbeBack")
    assert player1 == download("LogPlayer")
    staff = download("LogSave")
    assert "Entry script changed" in staff and "Superseded" in staff
    click("LogNew")
    dialog.locator("[name=exit0]").select_option("void")
    dialog.locator("[name=exit1]").select_option("concede")
    click("LogAdd")
    expect(main).to_contain_text("A untested · B passed 0/1")
    expect(main.locator(".wvBars")).to_contain_text("Conceded")
    click("LogRead")
    click("LogUndo")
    click("LogNew")
    for i in range(2):
        for key, v in zip(
            ("wave", "leave", "arrive", "set", "contact", "confirm"),
            (5, 7, 11, 11, 13, 14),
        ):
            dialog.locator(f'input[name="{key}{i}"]').fill(str(v))
        dialog.locator(f'select[name="exit{i}"]').select_option("clear")
    dialog.locator("input[name=missed1]").check()
    click("LogAdd")
    expect(dialog).to_contain_text("Clear the call time")
    dialog.locator("input[name=confirm1]").fill("")
    click("LogAdd")
    expect(main).to_contain_text("A passed 0/1 · B passed 0/1")
    expect(main.locator(".wvBars")).to_contain_text("No call")
    assert "No correct call" in download("LogSave")
    assert player1 == download("LogPlayer")
    click("Cover")
    click("Angle", 0)
    click("Bind")
    expect(main).to_contain_text("No paired reps")
    assert player1 == download("LogPlayer")
    click("Cover")
    click("Angle", 1)
    click("Bind")
    expect(main).to_contain_text("A passed 0/1")
    click("LogRead")
    click("LogUndo")
    click("Unbind")
    expect(main).not_to_contain_text("Staff only")
    click("Reset")
    check_layout("match")
    for w, h in (
        (320, 640),
        (390, 844),
        (731, 740),
        (1121, 720),
        (1440, 900),
        (1920, 1080),
    ):
        page.set_viewport_size(dict(width=w, height=h))
        page.evaluate("scrollTo(0,0)")
        assert page.evaluate("""() => {
          const choices=[...document.querySelectorAll('.wvCandidate')]
          return choices.length===3&&choices.every(e=>e.getBoundingClientRect().bottom<=innerHeight &&
            e.scrollWidth<=e.clientWidth+1)&&document.documentElement.scrollWidth<=innerWidth
        }"""), (w, h)
    page.set_viewport_size(dict(width=1366, height=768))
    candidates = main.locator(".wvCandidate")
    river = main.locator(".plan.river .wvTallyText")
    side = main.locator(".plan.side .wvTallyText")
    candidates.nth(0).hover()
    expect(side).to_have_text("0 of 3 left")
    expect(river).to_have_text("6 of 6 left")
    capture("cut-side")
    page.mouse.move(2, 2)
    expect(side).to_have_text("3 finishes")
    candidates.nth(1).focus()
    expect(river).to_have_text("3 of 6 left")
    candidates.nth(2).focus()
    expect(river).to_have_text("2 of 6 left")
    expect(side).to_have_text("3 of 3 left")
    click("First", "Pantheon")
    expect(main).to_contain_text("25 of 27 Cloud9 bans")
    click("Reset")
    click("Map", 1)
    expect(page.locator(".wvMap .rift>image")).to_have_attribute(
        "href", "riot/map11.png"
    )
    check_atlas(page, 1)
    click("Map", 2)
    expect(page.locator(".wvMap .rift>image")).to_have_attribute("href", "survey.webp")
    check_atlas(page, 2)
    click("Map", 0)
    check_atlas(page, 0)
    click("History")
    expect(dialog).to_contain_text("20 champions unavailable")
    expect(dialog).not_to_contain_text("Jayce banned")
    close()
    click("Route", 0)
    expect(dialog.locator(".wvPairs button")).to_have_count(6)
    dialog.locator("[data-do=wvRow]").first.click()
    expect(dialog).to_contain_text("Cloud9 before")
    close()
    click("Firsts")
    expect(dialog.locator(".wvOption")).to_have_count(28)
    click("First", "Wukong")
    expect(main).to_contain_text("one reply.")
    expect(page.locator(".wvTimeline")).to_contain_text("Xin Zhao")
    click("Find")
    expect(main).to_contain_text("No ban is enough.")
    expect(main.locator(".wvTrackLine")).to_have_count(9)
    expect(main.locator(".wvTrackLine.closed")).to_have_count(6)
    expect(main.locator(".wvOutcome.failed")).to_have_count(3)
    check_layout("denial")
    main.locator(".wvTrackLine.side").first.click()
    expect(dialog).to_contain_text("Fails against")
    close()
    click("Wide")
    expect(main).to_contain_text("151 pairs")
    expect(main.locator(".wvTrackLine")).to_have_count(13)
    capture("wider")
    click("Wide")
    expect(main.locator(".wvTrackLine")).to_have_count(9)
    click("Timing", "yunara_clear")
    expect(main).to_contain_text("Only Gragas.")
    expect(main.locator(".wvOrder")).to_contain_text("Yunara")
    click("Timing", "sequential")
    expect(main.locator(".wvOrder")).to_contain_text("then")
    expect(main.locator(".wvResult")).to_contain_text("3 vs 2")
    check_layout("timing")
    click("Seconds")
    expect(dialog.locator(".wvOption")).to_have_count(27)
    click("Second", "Jax")
    expect(main).to_contain_text("gets through")
    click("Play")
    expect(main).to_contain_text("No complete answer")
    expect(main.locator(".wvLosses")).to_be_visible()
    click("Second", "Gragas")
    expect(main).to_contain_text("One jungler.")
    expect(main.locator(".wvMarker")).to_have_count(5)
    check_layout("call")
    click("Picks")
    expect(dialog.locator(".wvOption")).to_have_count(18)
    click("Fourth", "Wukong")
    expect(main).to_contain_text("One jungler.")
    # The opponent can precommit two picks. The local roster and the
    # conditional permission must never share a rehearsal or an exit test.
    click("Credit", 0)
    expect(main.locator(".wvInspect")).to_contain_text("Ambessa + Xin Zhao")
    expect(main.locator(".wvPaper")).to_contain_text("1 pair holds")
    check_layout("deny-ambessa")
    click("Credit", 1)
    expect(main.locator(".prCore")).to_contain_text("0 / 60")
    expect(main.locator(".prRing path[stroke]")).to_have_count(60)
    expect(main.locator(".prCounts")).to_contain_text("20 fall short on peel")
    expect(main.locator("[data-do=wvDrill],[data-do=wvPartners]")).to_have_count(0)
    check_layout("fixed-order")
    click("LedgerPairs")
    expect(dialog.locator(".prAudit tbody tr")).to_have_count(60)
    expect(dialog.locator("tbody tr").filter(has_text="Short on peel")).to_have_count(20)
    expect(dialog).to_contain_text("Jungle + Mid")
    close()
    click("ScriptBook")
    expect(dialog).to_contain_text("3 orders cover 137 bans")
    expect(dialog).to_contain_text("1 of 137 bans covered")
    expect(dialog.locator("[data-do=wvTryBan]")).to_have_count(27)
    click("TryBan", "Wukong")
    expect(main.locator(".prImage")).to_contain_text("Sejuani")
    expect(main.locator(".wvTape")).to_contain_text("Sejuani")
    expect(main.locator(".prPrior")).to_contain_text("1 of 45")
    click("TryBan", "Gragas")
    click("Reserve")
    expect(main).to_contain_text("17 of 18 fourth picks covered")
    expect(main.locator("[data-do=wvRunGrant]")).to_have_count(0)
    expect(main.locator(".wvTape")).to_contain_text("Jax")
    expect(main.locator(".rcStrip .missing")).to_have_attribute("data-val", "Wukong")
    check_layout("grant-check")
    click("Trials")
    expect(dialog).to_contain_text("0 of 137")
    expect(dialog).to_contain_text("Who can stop the four")
    close()
    click("TryGrant", "permit")
    expect(main.locator(".rcFigure")).to_contain_text("150 checked endings")
    expect(main.locator(".rcPolicy")).to_contain_text("Ambessa + Gragas")
    expect(main.locator(".rcPolicy")).to_contain_text("Malphite + Wukong")
    expect(main.locator(".rcStrip .river")).to_have_count(17)
    expect(main.locator(".rcStrip .side")).to_have_count(1)
    check_layout("conditional-plan")
    click("Oppose", "Gragas")
    expect(main).to_contain_text("Where is Gragas?")
    click("RevealRole", "Jungle")
    expect(main.locator(".mxSignal b")).to_have_text(["3", "0", "1"])
    click("Back")
    expect(main.locator(".rcFigure")).to_contain_text("150 checked endings")
    click("Branch", "Wukong")
    expect(dialog).to_contain_text("6 legal last picks")
    expect(dialog).to_contain_text("0 earlier Cloud9 games")
    close()
    click("Branch", "Aatrox")
    expect(dialog).to_contain_text("Malphite + Wukong")
    close()
    click("Grant", "reset")
    expect(main).to_contain_text("No second exit")
    expect(main.locator("[data-do=wvRunGrant]")).to_have_count(0)
    click("Trials")
    expect(dialog).to_contain_text("All 6 last picks")
    close()
    click("Grant", "permit")
    click("Grant", "start")
    expect(main.locator(".rcPolicy")).to_contain_text("Ambessa + Xin Zhao")
    click("RunGrant")
    expect(main).to_contain_text("Do not count Gragas as engage on either team")
    expect(main).not_to_contain_text("Staff exception")
    click("Back")
    click("Grant", "start")
    click("Grant", "reset")
    click("Grant", "permit")
    click("SelectDrill")
    expect(dialog.locator("[data-do=wvDrillLast]")).to_have_count(6)
    click("DrillLast", "Shen")
    click("RunGrant")
    expect(main).to_contain_text("Stop if Cask is spent before the exit")
    expect(main).to_contain_text("Ambessa + Gragas into Shen last")
    expect(main).to_contain_text("No paired reps recorded")
    page.emulate_media(media="print")
    expect(page.locator("#coachSheet")).to_contain_text("Staff exception")
    expect(page.locator("#coachSheet")).to_contain_text("Malphite + Wukong")
    page.emulate_media(media="screen")
    with page.expect_download() as event:
        click("LogSave")
    note = event.value.path().read_text(encoding="utf-8")
    assert "Staff exception" in note and "0 starts in 43 local games" in note
    assert "Ambessa + Gragas into Shen" in note and "Annie → Jax" in note
    click("Back")
    click("Back")
    expect(main.locator(".prCore")).to_contain_text("0 / 60")
    click("Credit", "reset")
    expect(main.locator(".wvInspect")).to_contain_text("K'Sante + Xin Zhao")
    click("Credit", 1)
    expect(main.locator(".prCore")).to_contain_text("0 / 60")
    click("Reserve")
    click("Grant", "permit")
    click("SelectDrill")
    expect(dialog.locator("[data-do=wvPin]")).to_have_count(3)
    click("Pin", 1)
    expect(dialog.locator("[data-do=wvPin][aria-pressed=true]")).to_contain_text("Gwen")
    click("DrillLast", "Ambessa")
    click("RunGrant")
    expect(main).to_contain_text("Gragas + Gwen")
    expect(main).to_contain_text("Count Jax as engage")
    click("Back")
    click("Back")
    click("Back")
    click("Pairs")
    expect(dialog.locator("[data-do=wvPair]")).to_have_count(3)
    dialog.locator("[data-do=wvPair]").filter(has_text="K'Sante").click()
    click("Lasts")
    expect(dialog.locator(".wvOption")).to_have_count(7)
    click("Last", "Jax")
    expect(main.locator(".wvInspect")).to_contain_text("Jax")
    click("Flip")
    expect(main.locator(".wvHold")).to_contain_text("Yunara")
    expect(main.locator(".wvInspect")).to_contain_text("Jax")
    click("Duel")
    expect(dialog).to_contain_text("3 finishes hold")
    click("ToggleTop", 1)
    expect(dialog).to_contain_text("No finish holds")
    expect(dialog.locator(".wvCross .miss")).to_have_count(3)
    expect(dialog.locator("[data-do=wvAdopt]")).to_have_count(0)
    capture("jax")
    click("ToggleTop", 1)
    expect(dialog).to_contain_text("3 finishes hold")
    click("ToggleTop", 0)
    expect(dialog).to_contain_text("One finish holds")
    expect(dialog.locator("[data-do=wvAdopt]")).to_have_count(1)
    expect(dialog.locator(".wvCross .miss")).to_have_count(2)
    capture("ambessa")
    click("Adopt")
    expect(main.locator(".wvInspect")).to_contain_text("Ambessa + Xin Zhao")
    expect(main.locator(".wvInspect")).to_contain_text("Jax")
    click("Flip")
    click("Drill")
    expect(main).to_contain_text("Count Ambessa as engage")
    expect(page.locator("#coachSheet")).to_be_hidden()
    page.emulate_media(media="print")
    expect(page.locator("#coachSheet")).to_be_visible()
    expect(page.locator("#coachSheet")).to_contain_text("Count Ambessa as engage")
    page.emulate_media(media="screen")
    check_layout("paired")
    click("LogNew")
    expect(dialog).to_contain_text("A then B")
    click("LogAdd")
    expect(dialog).to_contain_text("Enter all five times")
    for i in range(2):
        for key, v in zip(
            ("wave", "leave", "arrive", "set", "contact"), (7, 5, 10, 10, 10 + i)
        ):
            dialog.locator(f'input[name="{key}{i}"]').fill(str(v))
        dialog.locator(f'select[name="exit{i}"]').select_option("clear")
    click("LogAdd")
    expect(dialog).to_contain_text("must finish the wave")
    dialog.locator('input[name="leave1"]').fill("8")
    click("LogAdd")
    expect(main).to_contain_text("A passed 0/1 · B passed 1/1")
    expect(main.locator(".wvBars")).to_contain_text("Review")
    click("LogNew")
    expect(dialog).to_contain_text("B then A")
    close()
    with page.expect_download() as event:
        click("LogSave")
    record = event.value.path().read_text(encoding="utf-8")
    assert "Count Ambessa as engage" in record and "Margin +1.0s" in record
    click("LogRead")
    click("LogUndo")
    expect(main).to_contain_text("No paired reps recorded.")
    click("Back")
    click("Stress")
    expect(dialog).to_contain_text("Count Jax as engage")
    click("Variant", "viktor_start")
    expect(dialog).to_contain_text("No covering ban")
    close()
    click("Reset")
    expect(main).to_contain_text("Which ban")
    click("Actual")
    expect(dialog).to_contain_text("Liquid banned Jayce.")
    expect(dialog).to_contain_text("Sejuani + Ambessa")
    close()
    click("Audit")
    expect(dialog).to_contain_text("15 of 43", timeout=30000)
    expect(dialog).to_contain_text("changes 1 opening")
    capture("reach")
    close()
    click("First", "Annie")
    click("Timing", "sequential")
    click("Play")
    click("Drill")
    expect(main).to_contain_text("No paired reps recorded.")
    expect(main).not_to_contain_text("Count Ambessa as engage")
    capture("paired-original")
    click("Reset")


def check_flex(page, action, close, capture):
    """Challenge the extra role from a cold link and from a played draft."""
    main, dialog = page.locator("main"), page.locator("dialog")

    def click(key, value=None):
        action("wv" + key, value, "dialog" if dialog.is_visible() else "main").click()
        expect(main).not_to_have_attribute("aria-busy", "true")

    main.locator('a[href="#wave/flex"]').click()
    expect(main.locator("h2")).to_contain_text("Where is Gragas?")
    expect(main.locator(".wvTape")).to_contain_text("Jax")
    page.reload(wait_until="networkidle")
    expect(main.locator(".mxFork")).to_contain_text("Josedeodo")
    expect(main.locator(".mxFork")).to_contain_text("10 possible last picks")
    expect(main.locator(".mxFork")).to_contain_text("7 possible last picks")
    expect(page.locator('nav [aria-current="page"]')).to_have_attribute("href", "#wave")
    click("Context")
    expect(dialog).to_contain_text("Everything after Renekton")
    expect(dialog).to_contain_text("Ambessa and Jax")
    close()
    capture("hidden-role")

    def hold(key):
        target = main.locator("[data-do=wvLock]").filter(has_text=key)
        target.focus()
        page.keyboard.press("Enter")

    hold("Malphite")
    expect(main.locator(".mxFinish")).to_contain_text("K'Sante")
    expect(main.locator(".mxFinish")).to_contain_text("Josedeodo · Jungle")
    expect(main.locator(".mxSignal b")).to_have_text(["3", "0", "1"])
    expect(main.locator(".wvPaper")).to_contain_text("No pair holds.")
    capture("role-counter")
    click("Old")
    expect(dialog).to_contain_text("25 June 2021")
    expect(dialog).to_contain_text("Disguised")
    click("Breadth")
    expect(dialog).to_contain_text("6 of 6 critical league roles")
    close()
    click("ProofNote")
    with page.expect_download() as event:
        click("SaveCounter")
    text = event.value.path().read_text(encoding="utf-8")
    assert "137 of 137" in text and "Known top · 3 pairs" in text
    assert "K'Sante" in text and "Naafiri" in text and "32260" in text
    close()
    hold("Ambessa")
    expect(main.locator(".mxFinish")).to_contain_text("Naafiri")
    expect(main.locator(".mxFinish")).to_contain_text("Morgan · Top")
    click("RevealRole", "Top")
    expect(main.locator(".wvPaper")).to_contain_text("3 pairs hold")
    expect(main.locator(".wvPaper")).to_contain_text("Malphite + Wukong")
    click("RevealRole", "Jungle")
    expect(main.locator(".wvPaper")).to_contain_text("1 pair holds")
    expect(main.locator(".wvPaper")).to_contain_text("Ambessa + Xin Zhao")
    click("RevealRole", "Hidden")
    click("AllPairs")
    expect(dialog.locator("[data-do=wvLock]")).to_have_count(69)
    dialog.locator("[data-do=wvLock]").filter(has_text="Ambessa + Wukong").click()
    expect(main.locator(".wvPaper")).to_contain_text("stops every plan")
    click("Jobs")
    click("Veto", "start")
    expect(main.locator(".wvPaper")).to_contain_text("3 pairs hold")
    hold("switching plans")
    expect(main.locator(".wvPaper")).to_contain_text("14 other replies")
    click("Answers")
    expect(dialog.locator("tbody tr")).to_have_count(15)
    expect(dialog.locator("tbody tr").filter(has_text="K'Sante").locator("td")).to_have_text(
        ["K'Sante", "Stop", "Hold"]
    )
    expect(dialog.locator("tbody tr").filter(has_text="Naafiri").locator("td")).to_have_text(
        ["Naafiri", "Hold", "Stop"]
    )
    capture("wait-for-last")
    close()
    for veto in ("reset", "anchor", ""):
        click("Jobs")
        click("Veto", veto)
        expect(main.locator(".wvPaper")).to_contain_text(
            "3 pairs hold" if veto else "No pair holds"
        )
    click("Oppose", "Kennen")
    expect(main.locator(".mxFinish")).to_contain_text("Kennen")
    expect(main.locator(".wvTape")).to_contain_text("Wukong")
    expect(main).to_contain_text("0 of 101")
    click("Old")
    expect(dialog).to_contain_text("Dplus KIA")
    close()
    click("Jobs")
    click("Veto", "start")
    expect(main.locator(".wvPaper")).to_contain_text("1 pair holds")
    click("Context")
    click("Back")
    expect(main.locator(".rcFigure")).to_contain_text("150 checked endings")
    assert page.url.endswith("#wave")
    click("Reset")
    expect(main).to_contain_text("Which ban breaks both plans?")
    # Leaving a shortcut restores the calling view, including browser Back.
    main.locator('a[href="#wave/flex"]').click()
    expect(main.locator(".mxFork")).to_be_visible()
    page.go_back()
    expect(main).to_contain_text("Which ban breaks both plans?")


def check_maokai(page, action, close, capture):
    """Keep later records, hidden plans and role vetoes in separate states."""
    main, dialog = page.locator("main"), page.locator("dialog")

    def click(name, value=None):
        action("qe" + name, value, "dialog" if dialog.is_visible() else "main").click()

    def cover(value):
        expect(main.locator(".qeSignalHead strong")).to_have_text(value)

    events = []

    def observe(request):
        if "/api/liquid-review" in request.url:
            events.append(request.url)

    page.on("request", observe)
    main.locator('a[href="#wave/flex"]').click()
    action("wvLock", 55, "main").click()
    main.locator('a[href="#qiyana"]').click()
    cover("37 / 38")
    page.reload(wait_until="networkidle")
    cover("37 / 38")
    expect(main.locator(".qeSignals button")).to_have_count(38)
    expect(main.locator(".qeZero")).to_have_attribute("data-val", "Maokai")
    expect(main.locator(".qeFirst")).to_contain_text("Rumble")
    capture("jungle-exception")
    click("Board")
    expect(dialog).to_contain_text("20 locked")
    click("History")
    expect(dialog).to_contain_text("KeSPA Cup", timeout=15000)
    expect(dialog).to_contain_text("180 orders")
    close()
    click("SignalList")
    expect(dialog.locator(".qePickList button")).to_have_count(38)
    click("Fourth", "Poppy")
    expect(main.locator(".qeCopy")).to_contain_text("Poppy")
    click("Lock", 11)
    expect(main.locator(".qeCopy")).to_contain_text("holds.")
    click("Fourth", "Maokai")
    expect(main.locator("h1")).to_contain_text("Maokai")
    click("Lock", 30)
    expect(main.locator("h1")).to_contain_text("K’Sante")
    click("Qualifier")
    expect(dialog).to_contain_text("Liquid already played Maokai")
    expect(dialog).to_contain_text("136 of 137")
    expect(dialog.locator(".qePoolTable tbody tr")).to_have_count(6)
    for index, example in enumerate(
        ("Malphite + Qiyana", "Jax and K’Sante", "Jax top and Gragas jungle", "Gragas top and Poppy jungle")
    ):
        click("QualifierCase", index)
        expect(dialog.locator(".qeQualifierCase")).to_contain_text(example)
        expect(dialog.locator(".qeQualifierCase h4")).to_be_focused()
    close()
    click("Notice")
    expect(dialog).to_contain_text("8 of 8")
    expect(dialog).to_contain_text("K’Sante is the only name")
    click("Ask", "Jax")
    expect(dialog).to_contain_text("No common answer")
    close()
    click("Lock", 11)
    expect(main.locator("h1")).to_contain_text("Jax")
    capture("maokai-reply")
    click("Pairs")
    expect(dialog).to_contain_text("78 pairs")
    expect(dialog.locator(".qeTrialList button")).to_have_count(32)
    close()
    click("Detail")
    expect(dialog).to_contain_text("Jax and K’Sante")
    close()
    click("Veto", "jax")
    cover("38 / 38")
    expect(main.locator("h1")).to_contain_text("holds.")
    click("Rules")
    click("Veto", "none")
    cover("37 / 38")
    click("Ban")
    cover("36 / 38")
    expect(main.locator("h1")).to_contain_text("Gragas")
    click("Notice")
    expect(dialog).to_contain_text("7 of 8")
    close()
    assert not events
    click("Review")
    cover("1 / 41")
    assert len(events) == 1
    page.remove_listener("request", observe)
    expect(main.locator("h1")).to_contain_text("113 days")
    expect(main.locator(".qeScore")).to_contain_text("Loss")
    expect(main.locator(".qeGames button")).to_have_count(41)
    capture("later-final")
    click("Game", 33)
    expect(main.locator(".qeScore")).to_contain_text("Cloud9")
    click("Window")
    expect(dialog).to_contain_text("5 of 16")
    dialog.get_by_text("Post-window evidence", exact=False).click()
    expect(dialog).to_contain_text("Blaber played Qiyana jungle with Thanatos on Rumble top")
    close()
    click("Game", 39)
    click("Compare")
    expect(dialog.locator(".qeOrder")).to_have_count(2)
    click("Replay", "K'Sante")
    cover("36 / 38")
    click("Ban")
    cover("37 / 38")
    click("Page", 3)
    expect(main.locator(".qeProgram button")).to_have_count(3)
    click("Veto", "neeko")
    cover("38 / 38")
    expect(main.locator(".qeProgram button")).to_have_count(2)
    expect(main.locator(".qeProgram")).not_to_contain_text("Qiyana")
    capture("deny-neeko")
    main.locator(".qeProgram button").first.click()
    click("TestPlan")
    expect(main.locator("h1")).to_contain_text("holds.")
    click("Page", 3)
    with page.expect_download() as downloaded:
        click("Export")
    data = downloaded.value.path().read_text(encoding="utf-8")
    assert "38 / 38" in data and "Neeko cannot start" in data
    click("Drill")
    click("Ocean")
    expect(main.locator(".ocTime b")).to_have_text("13:17")
    page.reload(wait_until="networkidle")
    expect(main).to_contain_text("Which ban breaks both plans?")


def check_may(page, action, close, capture):
    """Rewind the recorded bans, attack the line, change both clubs' criteria."""
    main, dialog = page.locator("main"), page.locator("dialog")

    def click(name, value=None):
        action("mb" + name, value, "dialog" if dialog.is_visible() else "main").click()

    def numbers(answers, guarantees):
        expect(main.locator(".mbValue b")).to_have_text(str(answers))
        expect(main.locator(".mbWheel path.yes")).to_have_count(answers)
        expect(main.locator(".mbTests strong")).to_have_text(f"{guarantees} / 148")

    main.locator('a[href="#wave/flex"]').click()
    main.locator('a[href="#may"]').click()
    expect(main.locator("h1")).to_contain_text("Who bans Gnar?")
    page.reload(wait_until="networkidle")
    numbers(1, 1)
    expect(page.locator("nav [aria-current=page]")).to_have_attribute("href", "#wave")
    expect(main.locator(".mbWheel path")).to_have_count(147)
    expect(main.locator(".mbPlay")).to_contain_text("Ambessa → K'Sante")
    capture("ban-ring")
    click("Inspect")
    expect(dialog).to_contain_text("15 Feb 2026")
    expect(dialog.locator("tbody tr")).to_have_count(63)
    click("List")
    expect(dialog.locator(".mbLines button")).to_have_count(24)
    expect(dialog.locator(".mbGood")).to_have_count(9)
    dialog.locator(".mbLines button:not(.mbGood)").first.click()
    expect(dialog).to_contain_text("Check the finish")
    close()
    click("Own")
    numbers(147, 1)
    expect(main.locator("#mbFirst")).to_have_value("Gnar")
    expect(main.locator("#mbSecond")).to_have_value("Naafiri")
    click("Reply")
    expect(main.locator(".mbPlay")).to_contain_text("Gwen → Malphite")
    expect(main.locator("h1")).to_contain_text("backup")
    click("Inspect")
    expect(dialog).to_contain_text("12 Apr 2026")
    close()
    with page.expect_download() as event:
        click("Note")
    text = event.value.path().read_text(encoding="utf-8")
    assert "Gwen → Malphite" in text and "Cloud9 bans Gnar" in text
    assert "Liquid bans Ambessa" in text and "147 / 147" in text
    click("Rule", "traps")
    numbers(0, 0)
    expect(main.locator(".mbPage")).to_contain_text("No ban")
    click("Reset")
    numbers(1, 1)
    click("Rule", "mega")
    numbers(147, 148)
    click("Rule", "mega")
    numbers(1, 1)
    main.locator("#mbFamiliar").select_option("both")
    numbers(147, 148)
    main.locator("#mbFamiliar").select_option("cloud9")
    numbers(1, 1)
    main.locator("#mbSecond").select_option("Vi")
    expect(main.locator(".mbPlay")).to_contain_text("Blocked")
    click("Inspect")
    expect(dialog).to_contain_text("3 of 64 replies")
    close()
    click("Atlas")
    expect(dialog.locator("tbody tr")).to_have_count(148)
    click("Own", "Gnar")
    numbers(147, 1)
    click("Method")
    expect(dialog).to_contain_text("20 equally short menus")
    click("Film")
    expect(dialog.locator(".mbFilm")).to_contain_text("Nocturne")
    expect(dialog.locator(".mbFilm")).to_contain_text("Sion")
    close()
    click("Reset")
    numbers(1, 1)
    main.locator('a[href="#wave"]').click()
    expect(main).to_contain_text("Which ban breaks both plans?")


def change_matchup(page, action, navigate, close, capture):
    """Keep user-entered actions and copied drafts distinct from history."""
    main = page.locator("main")
    dialog = page.locator("dialog")
    action("cases").click()
    page.select_option("#opponent", "FlyQuest")
    expect(dialog).to_be_visible()
    action("prepare").click()
    expect(main).to_contain_text("Turn 1 of 20")
    expect(page.locator("#newOpponent")).to_have_value("FlyQuest")
    action("pools").click()
    page.fill("#before", "2026-05-01")
    page.dispatch_event("#before", "change")
    expect(main).to_contain_text("before 1 May 2026 UTC")
    page.fill("#before", "2026-09-01")
    page.dispatch_event("#before", "change")
    expect(main).to_contain_text("through 30 Aug 2026")
    close()
    page.select_option("#first", "FlyQuest")
    expect(main).to_contain_text("FlyQuest to ban")

    def enter(name, number):
        page.fill("#draftSearch", name)
        page.press("#draftSearch", "Enter")
        expect(main).to_contain_text(f"Turn {number + 1} of 20")
        expect(page.locator("#draftSearch")).to_be_focused()

    names = "Akali Ahri Anivia Ashe Bard Corki Ezreal Yunara Lulu Neeko Viktor".split()
    names += ["Twisted Fate", "Azir", "Gnar", "Lucian", "Maokai"]
    for i, name in enumerate(names, 1):
        enter(name, i)
    expect(main).to_contain_text("Hypothetical picks")
    expect(main).not_to_contain_text("Observed picks")
    capture("fresh-actions")
    page.select_option("#newOpponent", "Dignitas")
    expect(dialog).to_contain_text("16 actions")
    close()
    expect(page.locator("#newOpponent")).to_have_value("FlyQuest")
    page.select_option("#first", "Cloud9")
    expect(dialog).to_contain_text("Change first selection")
    close()
    expect(page.locator("#first")).to_have_value("FlyQuest")
    page.select_option("#newOpponent", "Dignitas")
    action("reuseDraft").click()
    expect(main).to_contain_text("Copied from the FlyQuest matchup")
    navigate("series")
    action("history").click()
    expect(dialog).to_contain_text(
        "Hypothetical sequence copied from the FlyQuest draft"
    )
    close()
    page.select_option("#first", "Cloud9")
    action("copySeat").click()
    expect(main).to_contain_text("Draft actions have been reassigned")
    page.select_option("#first", "Dignitas")
    action("newSeat").click()
    expect(main).to_contain_text("Turn 1 of 20")
    expect(page.locator("#first")).to_have_value("Dignitas")
    expect(main).not_to_contain_text("Copied from the FlyQuest matchup")
    expect(main).not_to_contain_text("Draft actions have been reassigned")
    action("restore").click()
    expect(main).to_contain_text("Malphite + Wukong")


def check_last(page, action, close, capture):
    """The sixth action stays out until the coach requests the reveal."""
    main = page.locator("main")
    dialog = page.locator("dialog")
    calls = []

    def watch(request):
        if request.url.endswith("/api/last-record"):
            calls.append(json.loads(request.post_data))

    page.on("request", watch)

    def press(key, value=None, root=""):
        action("lp" + key, value, root).click()

    page.locator('main [href="#last"]').first.click()
    expect(main.locator("h1")).to_contain_text("The fourth")
    expect(main.locator(".lpChoice")).to_have_count(6)
    capture("fourth-partner")
    press("Draft")
    expect(dialog).to_contain_text("Withheld")
    close()
    press("Missing", "Sion")
    expect(dialog).to_contain_text("Turn 18")
    close()
    press("Choose", "Camille")
    press("Depth", "2")
    expect(main.locator(".lpChoice")).to_have_count(2)
    expect(main.locator("[data-do=lpReveal]")).to_have_count(0)
    press("Scout")
    press("Scout", "Shen", "dialog")
    expect(dialog).to_contain_text("Lee Sin")
    expect(dialog).to_contain_text("Nocturne")
    press("History", root="dialog")
    expect(dialog).to_contain_text("Shen · Dr. Mundo")
    press("Scout", root="dialog")
    press("Scout", "Shen", "dialog")
    press("Choose", "Shen", "dialog")
    expect(main.locator("[data-do=lpReveal]")).to_contain_text("Lock Shen")
    assert not calls
    press("Reveal")
    expect(main.locator("h1")).to_contain_text("It was Shen")
    assert calls == [{"id": 153}]
    expect(main).to_contain_text("Match")
    expect(main.locator(".lpChain>div")).to_have_count(3)
    capture("turn-twenty")
    press("Swap", "Shen")
    expect(main.locator("h1")).to_contain_text("Jax is open")
    expect(main.locator("#lpBan option")).to_have_count(134)
    expect(main).to_contain_text("Opens Jax. Removes Shen.")
    capture("ban-shen")
    page.locator("#lpBan").select_option(label="Gragas")
    expect(main).to_contain_text("Removes Gragas.")
    press("Branch")
    expect(dialog).to_contain_text("Wukong")
    close()
    press("Back")
    press("Reset")
    viewport = page.viewport_size
    try:
        for width in (320, 390, 768, 900, 1100, 1440):
            page.set_viewport_size(dict(width=width, height=844))
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                width
            )
        page.set_viewport_size(dict(width=390, height=844))
        press("Choose", "Gragas")
        press("Reveal")
        expect(main.locator(".lpCaption")).to_contain_text("Miss")
        capture("fourth-mobile")
        press("Swap", "Shen")
        expect(main.locator("h1")).to_contain_text("Jax")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        press("Reset")
    finally:
        page.set_viewport_size(viewport)
        page.remove_listener("request", watch)
    page.locator('nav [href="#wave"]').click()
    expect(main.locator(".waveStudy")).to_be_visible()


def check_partners(page, action, close, capture):
    """Exercise the closed pair across the remaining last picks and both seats."""
    main = page.locator("main")
    dialog = page.locator("dialog")

    def choose(key, value=None, root=""):
        action("pt" + key, value, root).click()

    page.locator("main [href='#last']").first.click()
    action("lpSkip").click()
    action("lpSwap", "Shen").click()
    action("lpBranch").click()
    action("lpFork", "Wukong", "dialog").click()
    expect(main.locator(".ptCell")).to_have_count(67)
    expect(main.locator(".ptProof")).to_contain_text("their tops?")
    expect(main.locator(".ptProof")).to_contain_text("5 replies break")
    expect(main.locator(".ptMast")).to_contain_text("Shen")
    expect(main.locator(".ptCo")).to_contain_text("2 prior games")
    expect(main.locator(".ptCell.ptWin")).to_have_count(3)
    expect(main.locator(".ptTrackGroup")).to_have_count(3)
    capture("both-tops")
    choose("History")
    expect(dialog).to_contain_text("First seat")
    choose("SameHistory", root="dialog")
    expect(dialog).to_contain_text("Other seat only")
    close()
    expect(main).to_contain_text("No familiar")
    choose("Same")
    choose("Proof")
    choose("Last", "Gragas", "dialog")
    expect(dialog.locator(".ptTrial")).to_contain_text("Enemy engage · 3")
    choose("Lineup", root="dialog")
    expect(dialog).to_contain_text("Gragas at 20")
    close()
    choose("Seats")
    expect(dialog).to_contain_text("2 prior co-starts")
    choose("Seat", "0,0", "dialog")
    expect(dialog).to_contain_text("Peel on four")
    close()
    choose("Pick")
    expect(main.locator(".ptProof")).to_contain_text("7 replies covered")
    expect(main.locator(".ptRisk")).to_contain_text("Twisted Fate top · 1 prior start")
    expect(main.locator(".ptPlate")).to_contain_text("Annie")
    capture("allow-partners")
    choose("All", "all")
    choose("All", "both", "dialog")
    expect(dialog.locator(".ptRow")).to_have_count(1)
    close()
    cell = main.locator('.ptCell[tabindex="0"]')
    cell.focus()
    page.keyboard.press("Home")
    expect(cell).to_have_attribute("data-val", "0")
    page.keyboard.press("ArrowRight")
    expect(cell).to_have_attribute("data-val", "1")
    page.keyboard.press("End")
    expect(cell).to_have_attribute("data-val", "66")
    choose("Audit")
    expect(dialog).to_contain_text("28 drafts lack simultaneous lineups")
    choose("Audit", "bothTwo", "dialog")
    expect(dialog).to_contain_text("182")
    close()
    choose("Fourth")
    choose("Change", "Naafiri", "dialog")
    expect(main.locator(".ptTopline")).to_contain_text("Naafiri")
    expect(main).to_contain_text("No familiar")
    page.locator(".ptMast a").click()
    expect(main.locator("#lpBan")).to_have_value("Shen")
    action("lpReset").click()
    page.locator('nav a[href="#wave"]').click()
    action("wvFirst", "Annie").click()
    action("wvTiming", "sequential").click()
    action("wvPlay").click()
    action("wvPartners").click()
    expect(main.locator(".ptCell")).to_have_count(60)
    expect(main.locator(".ptProof")).to_contain_text("6 replies break")
    expect(main.locator(".ptCell.ptWin")).to_have_count(3)
    choose("Pick")
    expect(main.locator(".ptPlate")).to_contain_text("Xin Zhao")
    viewport = page.viewport_size
    try:
        for width in (320, 390, 650, 770, 1080, 1520):
            page.set_viewport_size(dict(width=width, height=844))
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                width
            )
        page.set_viewport_size(dict(width=390, height=844))
        choose("All", "all")
        assert page.evaluate(
            "document.querySelector('dialog').scrollWidth<=document.querySelector('dialog').clientWidth+1"
        )
        close()
        capture("partners-mobile")
    finally:
        page.set_viewport_size(viewport)
    page.locator(".ptMast a").click()
    action("wvReset").click()
    page.locator('nav [href="#series"]').click()
    action("workPartners").click()
    expect(main.locator(".ptMast a")).to_contain_text("Series room")
    page.locator(".ptMast a").click()
    expect(main.locator("#draftSearch")).to_be_visible()
    page.locator('nav [href="#wave"]').click()


def check_switch(page, action, close, capture):
    """Exercise both sides of the practice-cost reversal without changing the fourth."""
    main = page.locator("main")
    dialog = page.locator("dialog")

    def press(k, v=None, drawer=False):
        action("sw" + k, v, "dialog" if drawer else "main").click()

    main.locator(".swPortal:visible,.swMobile:visible").first.click()
    expect(main.locator("h1")).to_contain_text("Ban Xin Zhao.")
    expect(main.locator(".swChoices button")).to_have_count(17)
    expect(main.locator(".swTurn").last).to_contain_text("Wukong")
    capture("ban-xin")
    press("Book")
    expect(dialog).to_contain_text("2 plans, 0 new pairs")
    press("Compare", drawer=True)
    expect(dialog).to_contain_text("Malphite jungle")
    press("Role", 12, True)
    expect(dialog).to_contain_text("10 May")
    expect(dialog).to_contain_text("16 fourths covered")
    close()
    press("First")
    expect(dialog.locator("#swFirstSelect option")).to_have_count(138)
    close()
    press("Second")
    expect(dialog.locator("#swSecondSelect option")).to_have_count(137)
    dialog.locator("#swSecondSelect").select_option("Jax")
    expect(main.locator(".swPath")).to_contain_text("Jax")
    expect(main.locator(".swReply.new")).to_have_count(3)
    press("Line", "Wukong")
    expect(dialog).to_contain_text("Wukong at 17")
    close()
    press("Incoming", "Annie")
    expect(main.locator("h1")).to_contain_text("Keep Xin Zhao.")
    expect(main.locator(".swPath")).to_contain_text("Gragas")
    expect(main.locator(".swTurn").last).to_contain_text("Wukong")
    expect(main.locator(".swEnd")).to_contain_text("Gwen")
    capture("keep-xin")
    press("Proof")
    expect(dialog).to_contain_text("133 incoming names")
    expect(dialog).to_contain_text("3 of 13")
    press("Variant", "jax_start", True)
    expect(main.locator(".swBreak")).to_contain_text("no passing answer")
    expect(main.locator(".swReply.out")).to_have_count(1)
    capture("no-xin")
    press("Rules")
    press("Variant", "sequential", True)
    expect(main.locator("h1")).to_contain_text("Keep Xin Zhao.")
    press("Incoming", "Jayce")
    press("Risk")
    press("Variant", "player_two", True)
    expect(main.locator(".swMast")).to_contain_text("Two role starts")
    press("Second")
    dialog.locator("#swSecondSelect").select_option("Xin Zhao")
    expect(main.locator(".swReply.out")).to_have_count(9)
    press("Reset")
    expect(main.locator("h1")).to_contain_text("Ban Xin Zhao.")
    press("Rules")
    press("Objective", "cover", True)
    expect(main.locator("h1")).to_contain_text("tie.")
    press("Proof")
    expect(dialog).to_contain_text("0 reversals")
    close()
    press("Reset")
    expect(main.locator("h1")).to_contain_text("Ban Xin Zhao.")
    press("Select", "Vi")
    expect(main.locator(".swEnd")).to_contain_text("Wukong")
    press("Select", "Wukong")
    expect(main.locator(".swEnd")).to_contain_text("Vi")
    press("Line", "Wukong")
    press("Route", 11, True)
    expect(dialog).to_contain_text("Resets · Gragas")
    close()
    viewport = page.viewport_size
    try:
        for w in (320, 355, 390, 540, 715, 768, 825, 944, 990, 1121, 1366, 1920):
            page.set_viewport_size(dict(width=w, height=800))
            assert page.evaluate("""()=>document.documentElement.scrollWidth<=innerWidth&&
            [...document.querySelectorAll('.swBody,.swBench,.swArt,.swChoices,.swRow,.swCall')].every(a=>a.scrollWidth<=a.clientWidth+1)"""), (
                w
            )
            if w == 390:
                capture("switch-mobile")
    finally:
        page.set_viewport_size(viewport)
    press("Prep")
    expect(main.locator(".pbStage h1")).to_contain_text("One new pair.")


def check_preparation(page, action, close, capture):
    main = page.locator("main")
    dialog = page.locator("dialog")

    def press(k, v=None, drawer=False):
        action("pb" + k, v, "dialog" if drawer else "main").click()

    def save():
        with page.expect_download() as task:
            press("Export")
        return task.value.path().read_text(encoding="utf-8")

    expect(main.locator(".pbCell")).to_have_count(28)
    expect(main.locator(".pbDuo")).to_have_count(4)
    capture("one-new-pair")
    report = save()
    assert "138 of 138" in report and "Annie → Gragas" in report and "Plan 4" in report
    assert len(report.splitlines()) > 70
    press("Duty", 22)
    expect(dialog).to_contain_text("No single new plan")
    close()
    press("Ties")
    expect(dialog.locator(".ptRow")).to_have_count(6)
    press("Choose", 5, True)
    expect(main.locator(".pbList")).to_contain_text("Pantheon")
    press("Undo")
    expect(main.locator(".pbList")).to_contain_text("Ambessa")
    press("Ban", "Annie")
    expect(dialog).to_contain_text("Annie → Gragas")
    dialog.locator("[data-do=pbDetail]").filter(has_text="Wukong").click()
    expect(dialog).to_contain_text("Gwen + Xin Zhao")
    expect(dialog).to_contain_text("All 8 supported last picks")
    close()
    press("Remove", 22)
    expect(main.locator(".pbTrouble")).to_contain_text("Three bans")
    expect(main.locator(".pbGap")).to_have_count(3)
    expect(main.locator(".pbBottom")).to_contain_text("4 plans · 2 new pairs")
    capture("delete-gwen")
    report = save()
    assert (
        "135 of 138" in report and "UNANSWERED" in report and "Annie    try" in report
    )
    press("Gaps")
    expect(dialog).to_contain_text("Galio + Wukong")
    press("Fix", drawer=True)
    expect(main.locator(".pbDuo")).to_have_count(5)
    expect(main.locator(".pbGap")).to_have_count(0)
    press("Undo")
    expect(main.locator(".pbGap")).to_have_count(3)
    press("Rebuild")
    expect(main.locator(".pbDuo")).to_have_count(4)
    expect(main.locator(".pbGap")).to_have_count(0)
    expect(main.locator(".pbList")).not_to_contain_text("Gwen + Xin Zhao")
    press("Reset")
    expect(main.locator(".pbList")).to_contain_text("Gwen + Xin Zhao")
    press("Mode", "minimumBook")
    expect(main.locator(".pbDuo")).to_have_count(3)
    expect(main.locator(".pbList")).to_contain_text("Annie + Malphite")
    capture("fewest-plans")
    press("Edit")
    press("Toggle", 22, True)
    expect(dialog).to_contain_text("136 of 138")
    close()
    press("Assume")
    press("Rule", "jax_start", True)
    expect(main.locator(".pbTrouble")).to_contain_text("One ban")
    press("Gaps")
    expect(dialog).to_contain_text("Wukong")
    close()
    press("Reset")
    expect(main.locator(".pbStage h1")).to_contain_text("One new pair")
    viewport = page.viewport_size
    try:
        for w in (
            320,
            380,
            390,
            515,
            609,
            716,
            768,
            866,
            980,
            1062,
            1180,
            1281,
            1366,
            1920,
        ):
            page.set_viewport_size(dict(width=w, height=800))
            assert page.evaluate("""()=>document.documentElement.scrollWidth<=innerWidth&&
            [...document.querySelectorAll('.pbGrid,.pbDuo,.pbCells,.pbScreens,.pbReport')].every(a=>a.scrollWidth<=a.clientWidth+1)"""), (
                w
            )
            if w == 390:
                capture("prep-mobile")
    finally:
        page.set_viewport_size(viewport)
    press("Trial")
    expect(main.locator(".wvPaper")).to_contain_text("Gwen + Xin Zhao")
    expect(main.locator(".wvPaper")).to_contain_text("Shen")
    action("wvDrill").click()
    expect(main.locator(".wvRoster")).to_contain_text("Gwen")
    with page.expect_download() as task:
        action("wvLogSave").click()
    rehearsal = task.value.path().read_text(encoding="utf-8")
    assert (
        "Annie → Gragas" in rehearsal
        and "Lock Gwen + Xin Zhao into Shen last" in rehearsal
    )
    assert "Liquid takes Wukong" in rehearsal
    action("wvBack").click()
    action("wvReturn").click()
    expect(main.locator(".pbStage h1")).to_contain_text("One new pair")
    press("Ban", "Jayce")
    press("Branch", "Jayce", True)
    expect(main.locator("h1")).to_contain_text("Ban Xin Zhao.")
    page.locator("nav [href='#wave']").click()
    action("wvReset").click()


def check_travel(page, action, close, capture):
    """Carry the same contested role into the repair, its evidence and export."""
    main, drawer = page.locator("main"), page.locator("dialog")

    def click(key, v=None, overlay=False):
        action("tr" + key, v, "dialog" if overlay else "main").click()

    def note(which="trSave"):
        with page.expect_download() as task:
            action(which, None, "main").click()
        return task.value.path().read_text(encoding="utf-8")

    def fit():
        previous = page.viewport_size
        try:
            for w in (
                320,
                345,
                384,
                390,
                520,
                561,
                640,
                720,
                768,
                840,
                960,
                1090,
                1150,
                1279,
                1366,
                1600,
                1920,
            ):
                page.set_viewport_size(dict(width=w, height=800))
                assert page.evaluate("""()=>document.documentElement.scrollWidth<=innerWidth&&
                [...document.querySelectorAll('.trDesk,.trHero,.trTitle,.trTapeDesk,.trFlow,.trGame,.trWrite,.trPrice,.trRisk,.trNotes,dialog[open]')].every(a=>a.scrollWidth<=a.clientWidth+2)"""), (
                    w,
                    page.url,
                )
        finally:
            page.set_viewport_size(previous)

    action("pbTravel").click()
    expect(main.locator("h1")).to_contain_text("Whose Gwen?")
    expect(main.locator(".trYear .trTape path")).to_have_count(146)
    expect(main.locator(".trYear .trRead").first).to_contain_text("0 / 45")
    expect(main.locator(".trYear .trRead").last).to_contain_text("6 / 101")
    capture("whose-gwen")
    fit()
    click("History")
    expect(drawer.locator(".trLog>div")).to_have_count(6)
    expect(drawer).to_contain_text("DN SOOPers")
    click("Season", overlay=True)
    expect(drawer.locator(".trLog>div")).to_have_count(101)
    close()
    click("Proof")
    expect(drawer.locator(".trEvidence>div")).to_have_count(3)
    expect(drawer).to_contain_text("Liquid can take Ambessa fourth")
    click("Permute", "all", True)
    expect(drawer.locator(".trEvidence>div")).to_have_count(20)
    click("Bans", overlay=True)
    expect(drawer).to_contain_text("137 Cloud9 bans")
    close()
    click("Permit", "Gwen")
    expect(main.locator("h1")).to_contain_text("TL takes Gwen.")
    expect(main.locator(".trTake")).to_contain_text("Gwen")
    expect(main.locator(".trVeto")).to_contain_text("Gwen taken")
    expect(main.locator(".trOutcome")).to_contain_text("One new pair becomes two")
    capture("they-take-gwen")
    saved = note()
    assert "INCOMPLETE" in saved and "uncovered Gwen" in saved
    assert "Add Galio + Wukong" in saved and "Add Malphite + Wukong" in saved
    fit()
    click("Order")
    expect(drawer).to_contain_text("41 of 45")
    expect(drawer.locator(".trTwo .trOrdinal")).to_have_count(2)
    expect(drawer.locator(".trTwo a")).to_have_count(4)
    expect(drawer.locator(".trTwo")).to_contain_text("Sejuani")
    expect(drawer.locator(".trTwo")).to_contain_text("Nocturne")
    capture("gwen-order")
    drawer.locator("summary").click()
    expect(drawer.locator("details .trOrdinal")).to_have_count(10)
    fit()
    click("Timing", "late", True)
    expect(main.locator("h1")).to_contain_text("Gwen waits.")
    expect(main.locator(".trTake")).to_contain_text("Wukong")
    expect(main.locator(".trOutcome")).to_contain_text("original 6")
    assert "Gwen timing    Last pick only" in note()
    capture("gwen-waits")
    fit()
    click("Proof")
    expect(drawer).to_contain_text("Holding Gwen")
    close()
    click("Book")
    expect(main.locator(".pbGap")).to_have_count(0)
    expect(main.locator(".pbTransfer")).to_contain_text("Gwen (last only)")
    saved = note("pbExport")
    assert "Gwen (last only)" in saved and "138 of 138" in saved
    main.locator(".pbMast a").click()
    click("Timing", "both")
    expect(main.locator(".trVeto")).to_contain_text("Gwen taken")
    click("Order")
    click("Timing", "never", True)
    expect(main.locator("h1")).to_contain_text("Whose Gwen?")
    click("Permit", "Gwen")
    expect(main.locator(".trTake")).to_contain_text("Gwen")
    click("Book")
    expect(main.locator(".pbGap")).to_have_count(1)
    expect(main.locator(".pbTransfer")).to_contain_text("Gwen")
    expect(main.locator(".pbTrouble")).to_contain_text("One ban")
    assert "137 of 138" in note("pbExport")
    main.locator(".pbMast a").click()
    click("Repair")
    expect(main.locator("h1")).to_contain_text("Galio in")
    expect(main.locator(".trCandidate button")).to_have_count(2)
    fit()
    click("Role")
    expect(drawer).to_contain_text("0 earlier games with these exact five")
    close()
    click("Line")
    expect(drawer).to_contain_text("9 supported last picks")
    close()
    click("Budget", "preserve")
    expect(main.locator(".trCandidate button")).to_have_count(4)
    expect(main.locator("h2").first).to_contain_text("Add a fifth")
    click("Budget", "change")
    click("Pick", 1)
    expect(main.locator("h1")).to_contain_text("Malphite in")
    expect(main.locator(".trCall")).to_contain_text("Twisted Fate mid")
    capture("one-change")
    assert "SELECTED REPAIR" in note()
    click("Book")
    expect(main.locator(".pbGap")).to_have_count(0)
    expect(main.locator(".pbDuo")).to_have_count(4)
    expect(main.locator(".pbList")).to_contain_text("Malphite + Wukong")
    saved = note("pbExport")
    assert "Morgan extra tops · Gwen" in saved and "138 of 138" in saved
    assert "Malphite + Wukong" in saved
    action("pbBan", "Annie").click()
    drawer.locator("[data-do=pbDetail]").filter(has_text="Gwen").click()
    expect(drawer).to_contain_text("All 9 supported last picks")
    close()
    main.locator(".pbMast a").click()
    click("Back")
    click("Pool")
    click("Scope", "all", True)
    expect(drawer.locator("[data-do=trToggle][aria-pressed=true]")).to_have_count(5)
    expect(drawer.locator(".trQuota")).to_contain_text("2 new pairs")
    click("Toggle", "Gwen", True)
    expect(drawer.locator(".trQuota")).to_contain_text("1 new pair")
    click("Summary", overlay=True)
    expect(drawer.locator(".trTable>div")).to_have_count(9, timeout=10000)
    close()
    click("Reset")
    expect(main.locator(".trMast")).to_contain_text("Liquid starts only")
    click("Rules")
    click("Join", "Shen", True)
    expect(drawer).to_contain_text("No full menu")
    close()
    expect(main.locator("h1")).to_contain_text("No safe exit")
    capture("shen-joins")
    click("Line")
    expect(drawer).to_contain_text("One threat gets through")
    expect(drawer.locator(".lpRecord")).to_have_count(3)
    close()
    click("Reset")
    expect(main.locator("h1")).to_contain_text("Whose Gwen?")
    page.locator('nav [href="#wave"]').click()


def check_seating(page, action, close, capture):
    """Keep legal picks, observed roles and reversible permissions distinct."""
    drawer, main = page.locator("dialog"), page.locator("main")
    def press(k, value=None, area="dialog"):
        action("rg"+k, value, area).click()

    def fit():
        previous = page.viewport_size
        try:
            for w in (320, 390, 560, 680, 810, 925, 1140, 1366, 1630):
                page.set_viewport_size(dict(width=w, height=800))
                assert page.evaluate("""()=>document.documentElement.scrollWidth<=innerWidth&&
                [...document.querySelectorAll('.rgHead,.lineup,.rgReview,.rgOptions,.rgFlow,.rgRemedies,.opportunity,dialog[open]')].every(a=>a.scrollWidth<=a.clientWidth+2)"""), w
        finally:
            page.set_viewport_size(previous)

    def opportunity(field):
        return drawer.locator(f'.opportunity [name="{field}"]')

    expect(main.locator(".rgInspect").first).to_contain_text("2 lineups")
    press("Open","F","main")
    expect(drawer.locator(".rgCurrent")).to_have_count(3)
    expect(drawer.locator(".rgOther")).to_have_count(1)
    expect(drawer.locator(".rgPosition").first).to_contain_text("Twisted Fate")
    fit()
    capture("two-live-roles")
    press("Shift","F-1")
    expect(drawer.locator(".rgPosition").nth(2)).to_contain_text("Twisted Fate")
    press("History","F-2")
    for name, value in [("champion","Twisted Fate"),("bench","F"),("phase","1"),("game","3")]:
        expect(opportunity(name)).to_have_value(value)
    expect(drawer.locator(".opp-record")).to_be_visible()
    close()
    action("draft","Aatrox","main").click()
    expect(main.locator(".rgHead.rgMissing")).to_contain_text("1 gap")
    press("Open","S","main")
    expect(drawer).to_contain_text("Aatrox has no approved role")
    expect(drawer.locator(".rgRemedies>div")).to_have_count(2)
    expect(drawer.locator(".rgEdge").first).to_contain_text("Morgan · 0 prior starts")
    fit()
    capture("role-gap")
    press("Apply","S-0")
    expect(drawer.locator(".rgPosition").first).to_contain_text("Aatrox")
    expect(drawer.locator(".rgPill").last).to_contain_text("0 starts · Edited")
    expect(drawer).to_contain_text("No starts added")
    close()
    press("Open","S","main")
    press("Undo","S")
    expect(drawer).to_contain_text("Aatrox has no approved role")
    close()
    action("undo", None, "main").click()
    expect(main.locator(".rgHead.rgMissing")).to_have_count(0)
    page.fill("#draftSearch", "orianna")
    press("History",None,"main")
    for name,value in [("champion","Orianna"),("bench","S"),("phase","3"),("game","3")]:
        expect(opportunity(name)).to_have_value(value)
    expect(drawer.locator(".opp-score")).to_contain_text("No comparable drafts")
    expect(drawer.locator(".opp-game")).to_have_count(10)
    drawer.locator(".opp-game.opp-locked").first.click()
    expect(drawer.locator(".opp-record")).to_contain_text("Lock source")
    expect(drawer.locator(".opp-record h4")).to_be_focused()
    drawer.locator("[data-opp-back]").click()
    expect(drawer.locator(".opp-game[aria-pressed=true]")).to_be_focused()
    opportunity("champion").select_option("Jarvan IV")
    opportunity("phase").select_option("1")
    expect(drawer.locator(".opp-kicker").first).to_contain_text("Opening picks")
    capture("opportunities")
    fit()
    opportunity("seat").select_option("F")
    expect(drawer.locator(".opp-record-meta")).to_contain_text("First seat")
    opportunity("game").select_option("5")
    expect(drawer.locator(".opp-context")).to_contain_text("1 draft")
    opportunity("seat").select_option("S")
    expect(drawer.locator(".opp-context")).to_contain_text("0 drafts")
    expect(drawer.locator(".opp-record")).not_to_be_visible()
    close()
    page.fill("#draftSearch","")


def check_infernal(page, action, close, capture):
    """The result stays hidden until a call or an explicit skip."""
    main, drawer = page.locator("main"), page.locator("dialog")

    def pick(name, value=None, root=None):
        action(
            "in" + name, value, root or ("dialog" if drawer.is_visible() else "main")
        ).click()

    def fits():
        saved = page.viewport_size
        for w in (320, 390, 620, 735, 736, 820, 980, 981, 1024, 1280, 1366, 1920):
            page.set_viewport_size(dict(width=w, height=768))
            assert page.evaluate("""()=>document.documentElement.scrollWidth<=innerWidth &&
              [...document.querySelectorAll('.inProbe,.inHandoff,.inCommands,.inSpread,.inBottom,.inTools,.inNotes,.inPath,.inCommands>div,.inAnswer,.inPaper,.inSession')].every(el=>el.scrollWidth<=el.clientWidth+2)"""), (
                page.url,
                w,
            )
        page.set_viewport_size(saved)

    main.locator(".rtInfernal").click()
    expect(main.locator(".inClock")).to_contain_text("34:05")
    expect(main.locator(".inStack")).to_contain_text("3,716")
    expect(main).not_to_contain_text("The steal")
    expect(main.locator(".inChoices button")).to_have_count(3)
    fits()
    capture("infernal")
    pick("Sources")
    expect(drawer).to_contain_text("remaining film notes")
    expect(drawer).not_to_contain_text("1,802")
    close()
    pick("Frame", 0)
    expect(main.locator(".inClock")).to_contain_text("24:16")
    pick("Frame", 1)
    pick("Call", 0)
    expect(main.locator(".inClock")).to_contain_text("34:09")
    expect(main.locator(".inCallLine")).to_contain_text("Finish")
    pick("Frame", 3)
    expect(main.locator(".inPaper")).to_contain_text("402 HP")
    pick("Frame", 4)
    expect(main.locator(".inPaper")).to_contain_text("Vi steals Infernal")
    capture("infernal-steal")
    pick("Model", root=".inPaper")
    expect(main.locator(".inAnswer")).to_contain_text("496 HP")
    expect(main.locator(".inAnswer")).to_contain_text("632 more")
    fits()
    capture("infernal-gap")
    pick("Raise")
    expect(main.locator(".inAnswer")).to_contain_text("1,399.71 HP")
    expect(main.locator(".inChecks")).to_contain_text("1,783")
    pick("Edge")
    expect(main.locator(".inAnswer")).to_contain_text("One order passes")
    expect(main.locator(".inPath")).to_have_count(2)
    expect(main.locator(".inChecks")).to_contain_text("1,400.64")
    fits()
    capture("infernal-order")
    pick("Stress", 1)
    expect(main.locator(".inProbe b")).to_have_text(["Exposed", "Pass", "Short"])
    expect(main.locator(".inHandoff")).to_have_text(
        ["1,399.64 HP", "1,400.64 HP", "1,401.64 HP"]
    )
    expect(main.locator(".inProbe").last).to_contain_text("0.71 HP left")
    fits()
    capture("infernal-window")
    pick("Stress", 50)
    expect(main.locator(".inBound")).to_contain_text("3,012")
    expect(main.locator(".inBound")).to_contain_text("1,910")
    pick("Calibrate", 50)
    expect(main.locator(".inProbe b")).to_have_text(["Pass", "Pass", "Pass"])
    expect(main.locator(".inAnswer")).to_contain_text("Passes the range")
    fits()
    pick("Stress", 100)
    expect(main.locator(".inProbe b")).to_have_text(["Exposed", "Pass", "Short"])
    pick("Formula")
    expect(drawer).to_contain_text("P + E < HP ≤ P + F")
    close()
    pick("Practice")
    expect(main.locator(".inBottom")).to_contain_text("3,666–3,766")
    pick("Back")
    expect(main.locator(".inChecks")).to_contain_text("1,847")
    pick("Baseline")
    pick("Raise")
    pick("Edge")
    pick("Edge", 1782)
    expect(main.locator(".inAnswer")).to_contain_text("Vi can answer")
    expect(main.locator(".inVulnerable")).to_have_count(2)
    pick("Access", 0)
    expect(main.locator(".inAnswer")).to_contain_text("Passes this check")
    pick("Sample", 1)
    expect(main.locator(".inRule")).to_contain_text("1,802")
    pick("Settings")
    expect(drawer.locator("#in-rend")).to_have_count(0)
    expect(drawer.locator("#in-damage")).to_have_value("402")
    close()
    pick("Sample", 0)
    expect(main.locator(".inRule")).to_contain_text("3,716")
    pick("Settings")
    drawer.locator("#in-smite").select_option("1000")
    drawer.locator("#in-damage").fill("1000")
    drawer.locator("#in-rend").fill("1050")
    pick("Apply")
    expect(drawer.locator(".inMessage")).to_contain_text("part of")
    drawer.locator("#in-damage").fill("20001")
    pick("Apply")
    expect(drawer.locator(".inMessage")).to_contain_text("20,000")
    drawer.locator("#in-damage").fill("20000")
    drawer.locator("#in-rend").fill("20000")
    drawer.locator("#in-access").uncheck()
    drawer.locator("#in-lost").check()
    pick("Apply")
    expect(main.locator(".inAnswer")).to_contain_text("2,716 HP")
    pick("Raise")
    expect(main.locator(".inAnswer")).to_contain_text("Passes this check")
    pick("Settings")
    expect(drawer.locator("#in-damage")).to_have_value("23457")
    close()
    pick("Baseline")
    expect(main.locator(".inAnswer")).to_contain_text("496 HP")
    pick("Raise")
    pick("Practice")
    expect(main.locator(".inSession")).to_contain_text("No trials recorded")
    fits()
    capture("infernal-practice")
    pick("Entry", 0)
    expect(drawer).to_contain_text("Vi denied")
    close()
    pick("Entry", 1)
    expect(drawer).to_contain_text("Vi returns")
    for field, choice in (
        ("call", "Finish"),
        ("access", "Yes"),
        ("owner", "Cloud9"),
        ("loss", "None"),
    ):
        drawer.locator("#inLog-" + field).select_option(choice)
    drawer.locator("#inLog-at").fill("15:36")
    drawer.locator("#inLog-hp").fill("1390")
    drawer.locator("#inLog-access").select_option("No")
    pick("Log", 1)
    expect(drawer.locator(".inMessage")).to_contain_text("only for a Vi window")
    drawer.locator("#inLog-access").select_option("Yes")
    pick("Log", 1)
    expect(main.locator(".inRecord")).to_contain_text("Exposed")
    fits()
    with page.expect_download() as event:
        pick("Save")
    saved = event.value.path().read_text()
    assert "Exposed" in saved and "Drake Cloud9" in saved and "2,948" in saved
    assert "15:36" in saved and "1390 HP" in saved
    pick("Reset")
    pick("Model")
    pick("Practice")
    expect(main.locator(".inRecord")).to_contain_text("Exposed")
    pick("Undo")
    expect(main.locator(".inSession")).to_contain_text("No trials recorded")
    main.locator('.inTools a[href="#returns"]').click()
    expect(main.locator(".rtMine")).to_have_text("Vi")


def check_returns(page, action, close, capture):
    """Only one chosen name, a result-free prefix and a separate scenario test."""
    main, drawer = page.locator("main"), page.locator("dialog")

    def pick(key, value=None):
        action("rt" + key, value, "dialog" if drawer.is_visible() else "main").click()

    def fits():
        saved = page.viewport_size
        for w in (320, 390, 620, 621, 768, 900, 980, 1024, 1280, 1366, 1920):
            page.set_viewport_size(dict(width=w, height=800))
            assert page.evaluate("""()=>document.documentElement.scrollWidth<=innerWidth &&
              [...document.querySelectorAll('.rtBanRow,.rtPlays,.rtMemory,.rtType,.rtBar,.rtEnd,.rtMenu,.rtTitle')].every(el=>el.scrollWidth<=el.clientWidth+2)"""), (
                page.url,
                w,
            )
        page.set_viewport_size(saved)

    page.locator("main .rtPortal").first.click()
    expect(main.locator(".rtHero")).to_contain_text("Choose Vi")
    expect(main).to_contain_text("Ashe")
    expect(main).not_to_contain_text("KC took Vi")
    expect(main.locator(".rtBanRow .rtFree")).to_have_count(2)
    expect(page.locator("nav [aria-current]")).to_have_text("Scout")
    fits()
    capture("return")
    pick("Locks")
    expect(drawer).to_contain_text("Miss Fortune")
    close()
    pick("Mask", "Vi")
    expect(main.locator(".rtExperiment")).to_contain_text("Skarner replaces Vi")
    capture("return-mask")
    pick("Mask", "Skarner")
    expect(main.locator(".rtExperiment")).to_contain_text("Ashe replaces Vi")
    pick("All")
    expect(main.locator(".rtSwitch[aria-pressed=false]")).to_have_count(0)
    pick("All")
    expect(main.locator(".rtSwitch[aria-pressed=false]")).to_have_count(6)
    pick("Detail")
    expect(drawer).to_contain_text("17 and 10")
    close()
    pick("All")
    expect(main.locator(".rtSwitch[aria-pressed=false]")).to_have_count(0)
    pick("Study")
    expect(drawer).to_contain_text("The simple rule tied")
    expect(drawer).not_to_contain_text("Largest correction")
    with page.expect_download() as event:
        pick("Export")
    result = json.loads(event.value.path().read_text())
    assert (
        not result["verdict"]["primary"]
        and result["counts"]["all"]["hits"]["series"] == 58
    )
    assert "decisions" not in result
    close()
    pick("Call", "Vi")
    expect(main).to_contain_text("KC took Vi")
    expect(main).to_contain_text("Cassiopeia")
    expect(main.locator(".rtMine")).to_have_text("Vi")
    fits()
    capture("return-vi")
    check_infernal(page, action, close, capture)
    pick("Go")
    expect(main.locator(".rtTitle")).to_contain_text("FURIA")
    expect(main).not_to_contain_text("Largest new miss")
    pick("Call", "Caitlyn")
    expect(main).to_contain_text("Caitlyn missed")
    expect(main.locator(".rtActual").first).to_contain_text("Ryze")
    capture("return-caitlyn")
    pick("Study")
    expect(drawer).to_contain_text("FURIA")
    capture("return-score")
    pick("Menu")
    expect(drawer.locator(".rtMenu button")).to_have_count(182)
    field = drawer.locator(".rtSearch")
    field.fill("Cloud9 KC")
    expect(drawer.locator(".rtMenu button:visible")).to_have_count(8)
    field.fill("invalid")
    expect(drawer).to_contain_text("No matching drafts.")
    field.fill("")
    pick("Go", 1)
    expect(main.locator(".rtHero")).to_contain_text("Both models agree")
    fits()
    capture("return-agree")
    pick("Own")
    field.fill("invalid")
    expect(drawer.locator(".rtNoMatches")).to_be_visible()
    field.fill("")
    pick("Call")
    expect(main.locator(".rtResult")).to_contain_text("Your call")
    pick("Menu")
    pick("Go", 27)
    expect(main.locator(".rtHero")).to_contain_text("Renata Glasc")
    main.locator(".rtType").first.hover()
    fits()
    pick("Reveal")
    expect(main).to_contain_text("The opening six.")
    pick("Go")
    expect(main).to_contain_text("KC took Vi.")
    page.locator("nav a[href='#forecast']").click()
    expect(page.locator("#scoutTeam")).to_have_value("LYON")


def check_read(page, action, close, capture):
    """Follow the hit and miss, the blind practice boundary and the registered score."""
    main, drawer = page.locator("main"), page.locator("dialog")

    def press(key, value=None, root="main"):
        action("fc" + key, value, root).click()

    def layout():
        previous = page.viewport_size
        try:
            for w in (320, 390, 580, 730, 835, 960, 1180, 1366, 1710):
                page.set_viewport_size({"width": w, "height": 790})
                assert page.evaluate("""() => document.documentElement.scrollWidth <= innerWidth+1 &&
                  [...document.querySelectorAll('.fcPaper,.fcStage,.fcDesk,.fcOriginal,.fcBoard,.fcTest,.fcStudy,.fcMast,.fcFactor,.fcKey,.fcMethods,.fcCaseList,.fcGateList,.fcGateSwings,.fcGateScore,dialog[open]')].every(a=>a.scrollWidth<=a.clientWidth+2)"""), (
                    page.url,
                    w,
                )
        finally:
            page.set_viewport_size(previous)

    def note(key):
        with page.expect_download() as event:
            press(key)
        return Path(event.value.path()).read_text(encoding="utf-8")

    page.locator('nav a[href="#wave"]').click()
    main.locator(".fcPortal:visible,.fcMobile:visible").first.click()
    expect(main.locator(".fcPanel strong").first).to_contain_text("Rumble")
    expect(main.locator(".fcCaption strong")).to_have_text(["Rumble", "Ornn"])
    expect(main.locator(".fcSlot.vacant")).to_have_count(3)
    expect(main.locator(".fcSquad .current")).to_contain_text("Yone")
    expect(main.locator(".fcFoot a")).to_have_attribute("href", re.compile("2660s$"))
    saved = note("Save")
    assert "Rumble / Ornn" in saved and "Recorded ending" not in saved
    assert "Jhin" not in saved
    layout()
    capture("two-names")
    press("Board")
    expect(drawer.locator(".fcTurn")).to_have_count(20)
    expect(drawer.locator(".fcTurn i")).to_have_count(3)
    expect(drawer.locator(".fcLocks .lpUnit")).to_have_count(10)
    layout()
    close()
    press("Model")
    expect(drawer).to_contain_text("Morgan · Top · 4 starts")
    expect(drawer.locator(".fcEvidence tr.lead")).to_have_count(2)
    layout()
    press("Methods", root="dialog")
    expect(drawer.locator(".fcMethods>div")).to_have_count(5)
    expect(drawer.locator(".fcMethods .correct")).to_have_count(0)
    layout()
    press("Compare", root="dialog")
    expect(drawer.locator(".fcDiff")).to_contain_text("+0.344")
    expect(drawer.locator(".fcFactor")).to_have_count(6)
    expect(drawer.locator("#fcPickB option")).to_have_count(141)
    press("Swap", root="dialog")
    expect(drawer.locator(".fcDiff")).to_contain_text("−0.344")
    drawer.locator("#fcPickA").select_option("Gnar")
    expect(drawer.locator(".fcScales")).to_contain_text("Gnar")
    layout()
    close()
    press("Advance")
    expect(main.locator(".fcTaken")).to_contain_text("Rumble")
    expect(main.locator(".fcSlot.vacant")).to_have_count(1)
    expect(main.locator(".fcFoot a")).to_have_attribute("href", re.compile("2690s$"))
    press("Advance")
    expect(main.locator(".fcActual")).to_contain_text("Ornn")
    expect(main.locator(".fcPaper")).to_contain_text("All four simpler rules missed")
    expect(main.locator(".fcSlot.vacant")).to_have_count(0)
    layout()
    capture("hit")
    assert "Recorded ending · Ornn · Hit · rank 2" in note("Save")
    press("Open")
    expect(main.locator(".fcCaption strong")).to_have_text(["K'Sante", "Ambessa"])
    expect(main.locator(".fcRank").first).to_contain_text("Needs 2 picks")
    press("Gate")
    expect(drawer.locator(".fcGateReview")).to_have_count(0)
    expect(drawer.locator(".fcGateList>div").nth(1)).to_contain_text("Shen")
    expect(drawer.locator(".fcRight")).to_have_count(0)
    layout()
    close()
    assert "Below two team picks" in note("Save")
    press("Advance")
    expect(main.locator(".fcTaken")).to_contain_text("Ambessa")
    expect(main.locator(".fcPaper")).to_contain_text("1 earlier")
    press("Advance")
    expect(main.locator(".fcActual")).to_contain_text("Shen")
    expect(main.locator(".fcPaper")).to_contain_text("Rank 3")
    capture("miss")
    press("Compare")
    expect(drawer.locator(".fcDiff")).to_contain_text("+0.023")
    expect(drawer.locator("#fcPickB")).to_have_value("Shen")
    layout()
    capture("ambessa-margin")
    close()
    press("Gate")
    expect(drawer.locator(".fcGateReview")).to_contain_text("1 gained, 7 lost")
    expect(drawer.locator(".fcGateScore b")).to_have_text(["10", "4", "11"])
    expect(drawer.locator(".fcRight")).to_have_count(2)
    expect(drawer.locator(".fcGateSwings button")).to_have_count(7)
    layout()
    capture("roster-veto")
    press("Open", "c163", "dialog")
    expect(main.locator(".fcRank").first).to_contain_text("Check first four")
    press("Gate")
    expect(drawer.locator(".fcGate")).to_contain_text("Syndra · 0 prior team picks")
    expect(drawer.locator(".fcGateList .fcVacant")).to_have_count(2)
    close()
    press("Advance")
    expect(main.locator(".stage1")).to_be_visible()
    press("Advance")
    expect(main.locator(".fcActual")).to_contain_text("Gnar")
    press("Gate")
    expect(drawer.locator(".fcGate h3").first).to_contain_text("Gnar drops out")
    close()
    assert "Check all five 4/43" in note("Save")
    main.locator('a[href="#read/test"]').click()
    expect(main.locator(".fcColumn")).to_have_count(161)
    expect(main.locator(".fcMark:visible")).to_have_count(435)
    expect(main.locator(".fcStudy")).to_contain_text("+27")
    expect(main.locator(".fcKey")).to_contain_text("MĒTIS only 71")
    layout()
    capture("score")
    assert note("TestNote").count("#read/t") == 420
    press("TestMethod")
    expect(drawer).to_contain_text("167/438")
    expect(drawer).to_contain_text("86 names")
    layout()
    close()
    main.locator('.fcStudies a[href="#read/retest"]').click()
    expect(main.locator(".fcColumn")).to_have_count(279)
    expect(main.locator(".fcMark:visible")).to_have_count(745)
    expect(main.locator(".fcStudy")).to_contain_text("+70")
    expect(main.locator(".fcStudy")).to_contain_text("+9.40")
    expect(main.locator(".fcStudy")).to_contain_text("492")
    expect(main.locator(".fcKey")).to_contain_text("Team in role only 59")
    layout()
    capture("replication")
    assert note("TestNote").count("#read/r") == 725
    press("TestMethod")
    expect(drawer).to_contain_text("eight tests")
    expect(drawer).to_contain_text("Kiwoom DRX Challengers")
    layout()
    close()
    press("Pairs")
    expect(drawer).to_contain_text("64 of 558")
    expect(drawer).to_contain_text("Corki and Ryze")
    press("Pairs","alone","dialog")
    expect(drawer).to_contain_text("Xin Zhao and Yunara")
    expect(drawer).to_contain_text("267 eligible pairs")
    layout()
    capture("first-pairs")
    close()
    press("Seats")
    expect(drawer).to_contain_text("Red picked first 414 times")
    press("Filter","disputed","dialog")
    expect(main.locator(".fcMark:not(.faint)")).to_have_count(43)
    press("Third")
    expect(drawer).to_contain_text("26.9 extra")
    layout()
    capture("third-name")
    press("Filter","extra","dialog")
    expect(main.locator(".fcMark:not(.faint)")).to_have_count(27)
    cursor = main.locator(".fcMark[aria-pressed=true]")
    cursor.focus()
    page.keyboard.press("End")
    expect(cursor).to_be_focused()
    press("Filter","role")
    expect(main.locator(".fcMark:not(.faint)")).to_have_count(59)
    press("Third")
    press("Open", "r722", "dialog")
    expect(main.locator(".fcCaption strong")).to_have_text(["Seraphine","Alistar"])
    press("Advance")
    expect(main.locator(".fcTaken")).to_contain_text("Seraphine")
    press("Advance")
    expect(main.locator(".fcActual")).to_contain_text("Shen")
    expect(main.locator(".fcPaper")).to_contain_text("Rank 3")
    press("Compare")
    expect(drawer.locator("#fcPickB")).to_have_value("Shen")
    close()
    main.locator('.fcTestLink').click()
    expect(main.locator(".fcColumn")).to_have_count(279)
    main.locator('.fcStudies a[href="#read/test"]').click()
    expect(main.locator(".fcColumn")).to_have_count(161)
    for f, n in (
        ("both", 96),
        ("neither", 209),
        ("model", 71),
        ("missing", 15),
        ("role", 44),
    ):
        press("Filter", f)
        expect(main.locator(".fcMark:not(.faint)")).to_have_count(n)
        if f == "missing":
            expect(main.locator(".fcCursor")).to_contain_text("Why no call?")
            expect(main.locator(".fcCursor [data-do=fcTarget]")).to_have_count(0)
    cursor = main.locator(".fcMark[aria-pressed=true]")
    cursor.focus()
    before = cursor.get_attribute("data-val")
    page.keyboard.press("ArrowRight")
    expect(cursor).to_be_focused()
    assert cursor.get_attribute("data-val") != before
    press("Browse")
    expect(drawer.locator(".fcCaseList button")).to_have_count(44)
    drawer.locator(".fcSearch").fill("unplayed")
    expect(drawer.locator(".fcNone")).to_be_visible()
    drawer.locator(".fcSearch").fill("")
    expect(drawer.locator(".fcNone")).not_to_be_visible()
    close()
    press("Target")
    expect(main.locator(".fcSlot.vacant")).to_have_count(3)
    press("Advance")
    expect(main.locator(".stage1")).to_be_visible()
    press("Advance")
    expect(main.locator(".fcPaper")).to_contain_text("We missed")
    press("Methods")
    expect(drawer.locator(".fcMethods>div").nth(1)).to_contain_text("Hit")
    close()
    press("Blind")
    expect(drawer.locator(".fcCaseList button")).to_have_count(1223)
    drawer.locator("#fcFind").fill("2026-06-13 Liquid")
    expect(drawer.locator(".fcCaseList button:visible")).to_have_count(3)
    layout()
    press("ChooseBlind", "c152", "dialog")
    expect(main.locator(".fcCandidateList button")).to_have_count(141)
    expect(main.locator(".fcPanel")).to_have_count(0)
    expect(action("fcLock")).to_be_disabled()
    layout()
    page.fill("#fcChampion", "oRnn")
    expect(main.locator(".fcCandidateList button:visible")).to_have_count(1)
    press("Add", "Ornn")
    page.fill("#fcChampion", "")
    press("Add", "Gnar")
    expect(action("fcAdd", "Rumble")).to_be_disabled()
    capture("your-call")
    press("Lock")
    expect(main.locator(".fcMine")).to_contain_text("Ornn")
    press("Advance")
    expect(main.locator(".stage1")).to_be_visible()
    press("Advance")
    expect(main.locator(".fcMine")).to_contain_text("Your hit")
    press("Rewind")
    expect(main.locator(".fcSlot.vacant")).to_have_count(3)
    page.locator('nav a[href="#wave"]').click()


def check_working_read(page, action, close, capture):
    """Changes after 17 never replace either model name in the Series room."""
    drawer = page.locator("dialog")
    expect(action("fcWork")).to_have_count(0)
    action("draft", "Naafiri").click()
    for i, c in enumerate((None, "Sejuani", "Ambessa")):
        if c:
            action("draft", c, "main").click()
        action("fcWork").click()
        expect(drawer.locator(".fcCaption strong")).to_have_text(
            ["K'Sante", "Ambessa"], timeout=12000
        )
        expect(drawer.locator(".fcTaken")).to_have_count(int(i == 2))
        if i == 2:
            expect(drawer).to_contain_text("2 of 2 earlier games")
            capture("working-read")
            action("fcCompare", root="dialog").click()
            drawer.locator("#fcPickB").select_option("Shen")
            expect(drawer.locator(".fcScales")).to_contain_text("Shen")
            expect(drawer.locator(".fcDiff")).to_contain_text("+0.297")
        close()
    for _ in range(3):
        action("undo", root="main").click()
    expect(action("fcWork")).to_have_count(0)


def exercise(page, origin, screenshots):
    errors, external = [], []
    page.set_default_timeout(6000)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "console", lambda msg: errors.append(msg.text) if msg.type == "error" else None
    )
    page.on(
        "request",
        lambda request: (
            external.append(request.url) if not request.url.startswith(origin) else None
        ),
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
        expect(page.locator('nav [aria-current="page"]')).to_have_attribute(
            "href", "#" + name
        )

    def close():
        page.keyboard.press("Escape")
        expect(page.locator("dialog")).not_to_be_visible()

    page.goto(origin, wait_until="networkidle")
    main = page.locator("main")
    dialog = page.locator("dialog")
    check_fifth(page, action, close, capture)
    check_relay(page, action, close, capture)
    action("rlArchive").click()
    dialog.locator('a[href="#wave"]').click()
    exercise_wave(page, action, close, capture)
    check_flex(page, action, close, capture)
    check_may(page, action, close, capture)
    check_maokai(page, action, close, capture)
    check_last(page, action, close, capture)
    check_partners(page, action, close, capture)
    check_switch(page, action, close, capture)
    check_preparation(page, action, close, capture)
    main.locator(".swPortal:visible,.swMobile:visible").first.click()
    action("swPrep").click()
    check_travel(page, action, close, capture)
    check_read(page, action, close, capture)
    navigate("lab")
    expect(main).to_contain_text("Team Liquid")
    expect(main).to_contain_text("Malphite + Wukong")
    check_allocations(page)
    expect(page.locator(".firstRead")).to_contain_text("Fixed 2/5")
    expect(page.locator(".bkShortcut")).to_contain_text(
        "Thanatos on Twisted Fate top (1 prior start)"
    )
    capture("opening")
    action("cases").click()
    action("vsInspect", 209, "dialog").click()
    expect(main).to_contain_text("Where does Ornn go?")
    expect(main).to_contain_text("7 of 13 fourth picks")
    expect(page.locator(".vsStrings path")).to_have_count(48)
    expect(page.locator(".vsKeys button")).to_have_count(13)
    expect(page.locator(".vsSafety")).to_contain_text("Sejuani + Sylas")
    capture("ornn")
    for width in (320, 390, 705, 900, 1000, 1280, 1440, 1920):
        page.set_viewport_size({"width": width, "height": 900})
        assert page.evaluate("""() => {
          const mid=document.querySelector('.inkFixture>em').getBoundingClientRect()
          const bands=[...document.querySelectorAll('.inkSide')].map(e=>e.querySelectorAll('button,.inkPicks>span'))
          return document.documentElement.scrollWidth<=innerWidth&&bands.every((band,i)=>
            [...band].every(el=>i?el.getBoundingClientRect().left>=mid.right-1:el.getBoundingClientRect().right<=mid.left+1))
        }"""), width
        if width == 390:
            capture("ornn-mobile")
    page.set_viewport_size({"width": 1440, "height": 900})
    action("vsSource", 1).click()
    expect(dialog).to_contain_text("one player, Inspired")
    expect(dialog).to_contain_text("Contractz has 0 starts")
    close()
    action("vsQuiz").click()
    expect(page.locator(".vsSpread")).not_to_be_visible()
    for i in range(13):
        fourth = dialog.locator("h3").inner_text().strip().removesuffix(" fourth")
        expected = (
            "Top"
            if fourth in ("Skarner", "Wukong")
            else (
                "Jungle"
                if fourth in ("Ambessa", "Renekton", "Gnar", "Sion")
                else "Both roles"
            )
        )
        action("vsAnswer", expected, "dialog").click()
        expect(dialog).to_contain_text("Correct.")
        if i < 12:
            action("vsNext", root="dialog").click()
    expect(dialog).to_contain_text("13 correct in 13 calls")
    action("vsQuiz", root="dialog").click()
    action("vsAnswer", "Top", "dialog").click()
    action("vsTrace", root="dialog").click()
    expect(dialog).not_to_be_visible()
    action("vsRead", 0).click()
    expect(page.locator(".vsSafety")).to_contain_text("Ambessa + Sylas")
    action("vsRead", "both").click()
    action("vsPick", "Azir").click()
    expect(main).to_contain_text("Both roles stay open")
    expect(page.locator(".vsStrings path.live")).to_have_count(7)
    action("vsPick", "Ambessa").click()
    expect(main).to_contain_text("Ornn must go jungle")
    expect(page.locator(".vsStrings .vLine0 path.live")).to_have_count(0)
    expect(page.locator(".vsStrings .vLine1 path.live")).to_have_count(7)
    capture("role-denial")
    action("vsApply", "both").click()
    expect(page.locator(".controls")).to_contain_text("Poppy + Sylas")
    action("practiceFixed").click()
    expect(page.locator(".runAgenda")).to_contain_text("Sejuani + Sylas")
    action("runPick", "read").click()
    expect(page.locator("#runTest")).to_contain_text("Ornn jungle")
    action("runPick", "execution").click()
    expect(page.locator("#runTest")).to_contain_text("give them Mel")
    capture("role-drill")
    action("restoreCut").click()
    action("vsBack").click()
    expect(main).to_contain_text("Ornn must go jungle")
    action("vsReveal").click()
    expect(dialog).to_contain_text("Fudge played Ornn top")
    expect(dialog).to_contain_text("outside the combined pool")
    close()
    action("vsAudit").click()
    expect(dialog).to_contain_text("43 openings · 23 series")
    action("vsPeriod", "playoffs", "dialog").click()
    expect(dialog).to_contain_text("6 openings · 3 series")
    action("vsPeriod", "all", "dialog").click()
    action("vsFilter", "ties", "dialog").click()
    capture("role-audit")
    action("vsInspect", 92, "dialog").click()
    expect(main).to_contain_text("Where does Aurora go?")
    expect(page.locator(".vsStrings path")).to_have_count(5)
    action("vsReveal").click()
    expect(dialog).to_contain_text("Zinie played Aurora mid")
    expect(dialog).to_contain_text("Neither placement admitted Leona")
    close()
    page.goto(origin + "#replay/59")
    expect(main).to_contain_text("Caitlyn")
    expect(page.locator(".vsSources")).to_contain_text("0 LCS series")
    action("vsApply", "catalog").click()
    expect(page.locator(".vsBack")).to_contain_text("Caitlyn bot")
    action("vsBack").click()
    expect(main).to_contain_text("No supported fork")
    action("reset").click()
    expect(main).to_contain_text("Team Liquid")
    navigate("series")
    check_working_read(page, action, close, capture)
    check_seating(page, action, close, capture)
    expect(page.locator(".spent")).to_have_count(3)
    page.locator(".spent summary").nth(1).click()
    expect(page.locator(".spent[open]")).to_contain_text("Rakan")
    expect(page.locator(".spent[open]")).to_contain_text("Seraphine")
    page.fill("#draftSearch", "rakan")
    expect(page.locator("#draftExcluded")).to_contain_text("Locked")
    expect(page.locator("#draftExcluded")).to_contain_text("Game 1")
    page.fill("#draftSearch", "Gnar")
    expect(page.locator("#draftExcluded")).to_contain_text("Banned this game")
    page.fill("#draftSearch", "twistedfate")
    expect(page.locator("#draftExcluded")).to_contain_text("Already picked")
    page.fill("#draftSearch", "ksante")
    expect(page.locator("#draftResults button:visible")).to_have_text("K'Sante")
    navigate("lab")
    action("rpGo", 0).click()
    expect(main).to_contain_text("Under other names.")
    expect(page.locator(".rpStory")).to_contain_text("14 of 45")
    expect(page.locator(".rpView")).to_contain_text("LYON")
    expect(page.locator(".rpOpens .rpBars i.lit")).to_have_count(15)
    action("rpRoute", 1).click()
    expect(page.locator(".rpStory")).to_contain_text("1 of 45")
    expect(page.locator(".rpView")).to_contain_text("Dignitas")
    expect(page.locator(".rpView")).to_contain_text("6 of 6 tests")
    expect(page.locator(".rpTasks b")).to_have_text(
        ["Press side", "Rotate", "Rotate", "Disengage"]
    )
    expect(page.locator(".rpWires path")).to_have_count(8)
    capture("equivalent")
    page.select_option("#rpFilter", "other")
    expect(page.locator(".rpStory")).to_contain_text("0 of 38")
    page.select_option("#rpCap", "1")
    expect(page.locator(".rpStory")).to_contain_text("2 of 38")
    page.select_option("#rpFilter", "strict")
    expect(page.locator(".rpStory")).to_contain_text("1 of 5")
    page.select_option("#rpHeld", "Top")
    expect(main).to_contain_text("No comparison.")
    action("rpReset").click()
    page.select_option("#rpOld", "0")
    expect(page.locator(".rpProof")).to_contain_text("need")
    action("rpMiss").click()
    expect(page.locator(".rpProof")).to_contain_text("need")
    page.select_option("#rpOld", "7")
    page.select_option("#rpScript", "0")
    action("rpFilm").click()
    expect(dialog).to_contain_text("Dignitas")
    action("rpFrame", 1).click()
    expect(dialog).to_contain_text("under the bottom outer turret")
    expect(dialog.locator("a").first).to_have_attribute(
        "href", re.compile("watch.*964s")
    )
    capture("liquid-clip")
    action("rpDelay").click()
    expect(page.locator(".rpStory")).to_contain_text("8 of 45")
    expect(page.locator(".rpStory")).to_contain_text("2 tests")
    expect(page.locator(".rpView")).to_contain_text("Dignitas")
    expect(page.locator(".rpCrewRow.absent")).to_contain_text("Pantheon")
    action("rpReset").click()
    action("rpPractice").click()
    expect(main).to_contain_text("Who covers bottom?")
    action("runSwap").click()
    action("runForce", "side").click()
    expect(page.locator(".runRows")).to_contain_text("Hold four, push one")
    page.select_option("#budget", "15")
    expect(main).to_contain_text("Who covers bottom?")
    expect(main).to_contain_text("Hold four, push one no longer fits.")
    expect(page.locator(".runStep")).to_have_count(1)
    action("runRelease").click()
    with page.expect_download() as report:
        action("save").click()
    draft = report.value.path().read_text()
    assert "Dignitas" in draft and "10:21" in draft and "t=962s" in draft
    action("rpClear").click()
    expect(main).not_to_contain_text("Who covers bottom?")
    page.select_option("#budget", "60")
    expect(page.locator(".runCount")).to_contain_text("8 / 15 priority points")
    expect(page.locator(".runTime")).to_have_text(["00—30", "30—60"])
    action("runPick", "side").click()
    expect(page.locator("#runTest")).to_contain_text("K'Sante")
    action("runJudge").click()
    page.fill("#runNote", "Review the wave <bottom> & trade.")
    action("runStamp", "Revise").click()
    expect(page.locator(".runSign")).to_contain_text(
        "Review the wave <bottom> & trade."
    )
    expect(page.locator("bottom")).to_have_count(0)
    page.emulate_media(media="print")
    expect(page.locator("#coachSheet")).to_contain_text("Staff · Revise")
    page.emulate_media(media="screen")
    with page.expect_download() as brief:
        action("save").click()
    assert "Revise\nReview the wave <bottom> & trade." in brief.value.path().read_text()
    action("runSwap").click()
    expect(dialog).to_contain_text(
        "Drop Hold four, push one. Also add Verify the substitute."
    )
    capture("run-options")
    action("runForce", "sequence").click()
    expect(page.locator(".runRows")).to_contain_text("Verify the substitute")
    expect(page.locator(".runRows")).not_to_contain_text("Hold four")
    expect(page.locator("#runTest")).to_contain_text("Race the wave")
    page.select_option("#budget", "30")
    expect(page.locator(".runCount")).to_contain_text("30 / 30 min")
    action("runRelease").click()
    page.select_option("#budget", "60")
    action("runPick", "side").click()
    expect(page.locator(".runSign")).to_contain_text("Review the wave")
    action("runJudge").click()
    action("runForget").click()
    expect(page.locator(".runSign")).to_contain_text("Staff decision pending")
    capture("run-sheet")
    navigate("evidence")
    action("rpRules").click()
    action("rpAudit").click()
    expect(dialog).to_contain_text("7 / 13")
    expect(page.locator(".rpSamples button")).to_have_count(15)
    action("rpInspect", "153|1").click()
    expect(page.locator(".rpStory")).to_contain_text("0 of 38")
    action("rpReset").click()
    navigate("lab")
    expect(main.locator(".inkPicks .portrait")).to_have_count(6)
    action("map", 1).click()
    expect(page.locator(".rift image")).to_have_attribute("href", "riot/map11.png")
    expect(page.locator(".plateNote")).to_contain_text("Illustrative routes")
    action("view", 1).click()
    expect(page.locator(".rift")).to_have_class(re.compile(".*show-side.*"))
    capture("riot-rift")
    action("view", 1).click()
    action("map", 0).click()
    expect(page.locator(".rift image")).to_have_attribute("href", "board.webp")
    action("map", 2).click()
    expect(page.locator(".rift image")).to_have_attribute("href", "survey.webp")
    action("map", 0).click()
    action("resources", "wukong-pantheon").click()
    expect(dialog).to_contain_text("0.91 pp")
    expect(dialog).to_contain_text("5 series")
    action("resourceMode", "reference").click()
    expect(dialog).to_contain_text("265 series")
    action("resourceCard", "malphite-ksante").click()
    expect(dialog).to_contain_text("5.24 pp")
    dialog.locator(".rv-validation summary").click()
    expect(dialog).to_contain_text("prediction threshold")
    capture("resource-comparison")
    close()
    page.evaluate("scrollTo(0,0)")
    # One registered role changes a pre-ban decision. Rewind, test a legal
    # counter, preserve the selected practice budget, then carry all 20 turns.
    action("book").click()
    expect(main).to_contain_text("Four is the minimum")
    expect(main).to_contain_text("469 smaller sets fail")
    expect(main).to_contain_text("One pick short")
    action("bkPick", "Pantheon").click()
    expect(main).to_contain_text("group at river")
    action("bkPick", "Wukong").click()
    expect(main).to_contain_text("pressure side")
    action("bkProof").click()
    expect(dialog).to_contain_text("Ban Annie and Gnar, then take Wukong")
    expect(dialog).to_contain_text("Take Pantheon")
    expect(dialog).to_contain_text("15 still leave both bans free")
    close()
    action("bkVeto").click()
    expect(main).to_contain_text("No playbook holds")
    action("bkVeto").click()
    expect(main).to_contain_text("Four is the minimum")
    action("bkFront").click()
    expect(main).to_contain_text("No playbook holds")
    action("bkBase").click()
    expect(main).to_contain_text("One pick short")
    capture("four-finishes")
    action("bkAttack").click()
    expect(main).to_contain_text("K'Sante breaks it")
    expect(main).to_contain_text("2/5 into Xin Zhao")
    capture("one-off")
    action("bkDuties").click()
    expect(dialog.locator(".exMetrics")).to_contain_text("844 / 26,539")
    expect(dialog.locator(".exMetrics")).to_contain_text("2/5")
    action("exRule", "respond").click()
    expect(dialog.locator(".exMetrics")).to_contain_text("0 / 26,539")
    expect(dialog.locator(".exMetrics")).to_contain_text("3/5")
    capture("exchange")
    dialog.locator('[data-ex-detail="mix"] summary').click()
    expect(dialog).to_contain_text("Exact value 5/2")
    action("exPractice").click()
    action("exRep", "late").click()
    expect(dialog).to_contain_text("1 rep recorded")
    with page.expect_download() as run:
        action("exExport").click()
    assert "Read came too late" in run.value.path().read_text()
    action("exUndo").click()
    expect(dialog).to_contain_text("No reps recorded")
    close()
    action("bkScope").click()
    expect(dialog).to_contain_text("6 Jun 2026 vs FlyQuest G3")
    action("bkAudit", root="dialog").click()
    expect(dialog).to_contain_text("8 of 43")
    expect(dialog).to_contain_text("Naafiri + Shen")
    action("bkAudit", 77, "dialog").click()
    expect(dialog).to_contain_text("Galio + Yorick")
    expect(dialog).to_contain_text("The same set fails")
    page.locator(".replayMethods summary").click()
    expect(page.locator(".replayMethods")).to_contain_text("46.1%")
    close()
    action("bkCard", 0).click()
    expect(dialog).to_contain_text("Lowest score 2/5 into Xin Zhao")
    action("bkLast", "0|Sejuani").click()
    expect(dialog).to_contain_text("Against Sejuani")
    close()
    action("bkFix").click()
    expect(main).to_contain_text("Spend one ban")
    expect(main).to_contain_text("clears 3/5")
    action("bkAttack").click()
    action("bkRepairs").click()
    expect(dialog).to_contain_text("Renekton")
    expect(dialog).to_contain_text("8 player starts")
    action("bkSwap", 0, "dialog").click()
    expect(main).to_contain_text("Renekton replaces K'Sante")
    action("bkDrill").click()
    expect(dialog).to_contain_text("26,539 / 26,539")
    action("bkBudget", 30).click()
    expect(dialog).to_contain_text("15,187 / 26,539")
    with page.expect_download() as rep:
        action("bkSave").click()
    memo = rep.value.path().read_text()
    assert "30 MINUTES" in memo and "Pantheon + Renekton" in memo
    capture("book-drill")
    action("bkSend").click()
    expect(page.locator(".runBook")).to_contain_text("15,187")
    expect(page.locator("#runTest h3")).to_have_text("Pantheon + Renekton")
    expect(page.locator("#runTest")).to_contain_text("Concede if Vi or Neeko")
    expect(page.locator(".runCount")).to_contain_text("110 enemy pairs")
    page.select_option("#budget", "60")
    expect(page.locator(".runBookSettings")).to_contain_text("26,539 / 26,539")
    expect(page.locator(".runRows")).to_contain_text("Annie + Vi")
    page.select_option("#budget", "45")
    expect(page.locator(".runBookSettings")).to_contain_text("23,755 / 26,539")
    expect(page.locator(".runRows")).not_to_contain_text("Annie + Vi")
    expect(page.locator(".runFoot")).to_contain_text("After Pantheon fourth")
    expect(page.locator(".runWitness")).to_contain_text("8,568 states lost")
    capture("book-handoff")
    action("runJudge").click()
    page.fill("#runNote", "Repeat first contact before committing.")
    action("runStamp", "Revise").click()
    with page.expect_download() as scheduled:
        action("save").click()
    decision = scheduled.value.path().read_text()
    assert (
        "23755 of 26539" in decision
        and "Repeat first contact before committing." in decision
    )
    assert "Galio / Ambessa / Gnar / Xin Zhao" in decision and "Vi or Neeko" in decision
    page.emulate_media(media="print")
    expect(page.locator("#coachSheet")).to_contain_text("23,755 / 26,539")
    expect(page.locator("#coachSheet")).to_contain_text("Staff · Revise")
    expect(page.locator("#coachSheet")).not_to_contain_text("Annie + Vi into")
    page.emulate_media(media="screen")
    action("reviewGap").click()
    expect(main).to_contain_text("Missing a reply")
    navigate("practice")
    expect(page.locator(".runBookSettings")).to_contain_text("23,755 / 26,539")
    expect(page.locator(".runSign")).to_contain_text("Repeat first contact")
    page.select_option("#budget", "30")
    action("reviewGap").click()
    expect(main).to_contain_text("Missing a reply")
    action("bkDrill").click()
    expect(dialog).to_contain_text("15,187 / 26,539")
    expect(dialog).to_contain_text("Keep an answer to K'Sante")
    close()
    for w, h in [
        (1440, 960),
        (1280, 720),
        (1024, 768),
        (850, 900),
        (390, 844),
        (320, 744),
    ]:
        page.set_viewport_size(dict(width=w, height=h))
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
            w,
            "playbook",
        )
        assert page.evaluate(
            """[...document.querySelectorAll('.bkSlot,.bkMove,.bkPoint')].every(e=>e.scrollWidth<=e.clientWidth+1)"""
        ), (w, "book labels")
        if w == 390:
            capture("repairs-mobile")
    page.set_viewport_size(dict(width=1366, height=768))
    action("bkCard", 3).click()
    expect(dialog).to_contain_text("Pantheon + Renekton")
    action("bkApply").click()
    expect(main).to_contain_text("Draft complete")
    expect(main).to_contain_text("Renekton")
    action("book").click()
    expect(main).to_contain_text("Second ban phase")
    action("bkReset").click()
    expect(main).to_contain_text("Choose an opposing ban")

    def book_move(name):
        action("bkMore").click()
        action("bkMove", name, "dialog").click()
        expect(main.locator("#playbook")).to_have_attribute("aria-busy", "false")

    book_move("Gnar")
    book_move("Naafiri")
    book_move("Wukong")
    book_move("Xin Zhao")
    expect(main).to_contain_text("Make them commit")
    action("bkMore").click()
    action("bkPick", "K'Sante", "dialog").click()
    expect(main).to_contain_text("Cloud9 can lock")
    action("bkBack", 3).click()
    expect(main).to_contain_text("Protect a reply")
    action("bkMore").click()
    page.select_option("#bkNeutral", index=1)
    action("bkOther").click()
    expect(main).to_contain_text("Make them commit")
    navigate("lab")
    expect(main).to_contain_text("Rewind to turn 17")
    action("reset").click()
    expect(main).to_contain_text("Malphite + Wukong")
    # A targeted challenge must keep the original book fixed and admit only
    # the chosen role edges. One new prior opponent pick does not explain all losses.
    action("book").click()
    action("bkFault").click()
    expect(dialog.locator(".faultMast")).to_contain_text("Team Liquid")
    dialog.locator(".faultJump").click()
    expect(dialog.locator(".faultMast")).to_contain_text("Sentinels")
    dialog.locator("#fault-yorick").click()
    expect(dialog.locator(".faultHolds")).to_have_count(3)
    for k in range(3):
        dialog.locator(".faultSwitch").nth(k).click()
    expect(dialog.locator(".faultBreaks")).to_have_count(3)
    expect(dialog).to_contain_text("41 possible opponent finishes")
    capture("three-approvals")
    action("bkFaultLine", root="dialog").click()
    expect(main).to_contain_text("The book breaks")
    expect(main).to_contain_text("Selected additions · 41 opposing pairs")
    expect(main).to_contain_text("Gnar + Sivir at 2/5 into Taliyah")
    action("bkFault", root=".bkPanel").click()
    expect(dialog.locator(".faultBreaks")).to_have_count(3)
    dialog.locator(".faultFoot summary").first.click()
    dialog.locator("#fault-game-153").click()
    dialog.locator(".faultSwitch").first.click()
    expect(dialog).to_contain_text("Open the repaired branch")
    action("bkFaultLine", root=".faultDefense").click()
    expect(main).to_contain_text("This line holds")
    action("bkCard", root=".bkPanel").click()
    action("bkApply", root="dialog").click()
    expect(main).to_contain_text("Draft complete")
    navigate("lab")
    action("reset").click()
    expect(main).to_contain_text("Malphite + Wukong")
    # Each game-four witness carries picks only. Approving a one-off
    # changes the width of the threat but does not silently edit the replay.
    action("carry").click()
    expect(dialog).to_contain_text("1,151 combinations")
    expect(dialog).to_contain_text("4 approvals")
    expect(dialog).to_contain_text("1 approval")
    expect(dialog).to_contain_text("Alistar · Karma · Nami")
    capture("carry")
    action("carryFirst", "F").click()
    expect(dialog).to_contain_text("Cloud9 first · 3 removals")
    action("carryFirst", "S").click()
    action("carryScope", "side").click()
    expect(dialog).to_contain_text("15 compatible enemy pairs")
    expect(dialog).to_contain_text("3 approvals")
    action("carryScope", "all").click()
    expect(dialog).to_contain_text("1,151 combinations")
    with page.expect_download() as file:
        action("carryDownload").click()
    assert "Support · 3 left · add at least 2" in file.value.path().read_text()
    action("carryProof", 4).click()
    expect(dialog).to_contain_text("Even with Braum")
    action("carryPlay", "4|0").click()
    expect(main).to_contain_text("Testing Braum")
    expect(main).to_contain_text("30 locked")
    action("returnCarry").click()
    expect(main).to_contain_text("595 route pairs")
    action("why").click()
    action("tacticStudy").click()
    expect(main).to_contain_text("220 counterexamples")
    expect(main).to_contain_text("Below the useful margin")
    capture("model-check")
    action("tab", "archive").click()
    action("test", "Xin Zhao").click()
    expect(page.locator(".controls")).to_contain_text("Side pressure")
    expect(page.locator(".controls h2")).to_be_focused()
    action("retry").click()
    navigate("forecast")
    expect(main).not_to_contain_text("13 of 32 calls")
    action("nominee", "3").focus()
    action("nominee", "3").press("Enter")
    expect(main).to_contain_text("186 days")
    expect(main).to_contain_text("Camille + Galio")
    expect(action("nominee", "3")).to_be_focused()
    capture("forecast")
    action("reserveSources").click()
    expect(dialog).to_contain_text("LOLTMNT03_351308")
    expect(dialog).not_to_contain_text("Later opportunity")
    close()
    action("scoutGames").click()
    action("scoutGame", 220).click()
    expect(main).to_contain_text("Holdout replay")
    expect(main).to_contain_text("The opening exceeds the player record")
    action("acknowledge").click()
    expect(main).to_contain_text("164")
    action("approveWatch").click()
    expect(main).to_contain_text("15 compatible pairs with Camille")
    expect(main).to_contain_text("179")
    action("defend", "Xin Zhao").click()
    expect(main).to_contain_text("Xin Zhao on fourth pick")
    page.locator(".watchBanner [data-do=defensePair]").click()
    expect(dialog).to_contain_text("Camille + Galio")
    expect(dialog).to_contain_text("2 of 10 last picks")
    expect(action("defenseLast", "Jax")).to_have_count(0)
    capture("forecast-stress")
    close()
    action("reveal").click()
    expect(dialog).to_contain_text("Cloud9 took Xin Zhao")
    expect(dialog).to_contain_text("Jax")
    expect(dialog).to_contain_text("last pick fell outside")
    expect(dialog.locator(".recordLink a").first).to_have_attribute(
        "href", "https://www.youtube.com/watch?v=T_xCmDG0huA&t=197s"
    )
    capture("forecast-finish")
    action("film").click()
    expect(main).to_contain_text("Who can cross first?")
    expect(main).not_to_contain_text("5 losses")
    for width in (320, 390, 768, 1024, 1366):
        page.set_viewport_size(dict(width=width, height=768))
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
            width,
            "film",
        )
    capture("film")
    action("filmSources").click()
    expect(dialog).to_contain_text("21:45")
    close()
    action("resources", "film").click()
    expect(dialog).to_contain_text("Jax")
    action("resourceMode", "lcs").click()
    expect(dialog).to_contain_text("4.76 pp")
    expect(dialog).to_contain_text(re.compile("Prior to 1 Sept? 2026"))
    close()
    action("filmCall", "0").click()
    expect(main).to_contain_text("Contact")
    action("filmFrame", "4").click()
    expect(main).to_contain_text("5 losses in 17 seconds")
    expect(page.locator(".filmEvents li")).to_have_count(5)
    capture("film-reveal")
    action("filmDrill").click()
    expect(dialog).to_contain_text("No coach observations yet")
    action("filmLog").click()
    expect(dialog).to_contain_text("Enter losses")
    # This is a disposable UI test. No test result is shipped.
    page.select_option("#clipOwner", "ours")
    page.select_option("#clipResult", "failed")
    page.fill("#clipLosses", "2")
    action("filmLog").click()
    expect(dialog).to_contain_text("1 failed the call")
    with page.expect_download() as saved:
        action("filmSave").click()
    note = saved.value.path().read_text()
    assert "2 deaths" in note and "objective Cloud9" in note
    assert "T_xCmDG0huA&t=1305s" in note
    action("filmUndo").click()
    expect(dialog).to_contain_text("No coach observations yet")
    close()
    action("filmScene", "1").click()
    expect(main).to_contain_text("Leave Jax")
    action("filmCall", "2").click()
    action("filmFrame", "4").click()
    expect(main).to_contain_text("57 seconds later")
    expect(main).to_contain_text("Cloud Drake")
    for width in (320, 390, 768, 1024, 1366):
        page.set_viewport_size(dict(width=width, height=768))
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
            width,
            "film timeline",
        )
    action("filmScene", "0").click()
    action("lab").click()
    expect(main).to_contain_text("Xin Zhao on fourth pick")
    navigate("forecast")
    action("openReserve").click()
    expect(main).to_contain_text("13 of 32 calls")
    expect(main).to_contain_text("3 / 4 eligible series")
    expect(main).to_contain_text("228 later uses in 400 checks")
    capture("forecast-reveal")
    action("reserveControl").click()
    expect(dialog).to_contain_text("7.47 later hits")
    close()
    action("openFailure").click()
    expect(main).to_contain_text("Skarner")
    expect(page.locator("#scoutTeam")).to_have_value("FlyQuest")
    page.select_option("#scoutTeam", "LYON")
    expect(main).to_contain_text("4 hits")
    action("openReserve").click()
    expect(main).not_to_contain_text("False alarm")
    check_returns(page, action, close, capture)
    action("about").click()
    action("reset").click()
    expect(main).to_contain_text("595 route pairs")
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
        {
            "name": "timing.json",
            "mimeType": "application/json",
            "buffer": json.dumps(bad_log).encode(),
        },
    )
    expect(dialog).to_contain_text("Load a timing log made for this lineup")
    page.set_input_files(
        "#repFile",
        {"name": "timing.json", "mimeType": "application/json", "buffer": rep},
    )
    expect(dialog).to_contain_text("Miss -2.0s")
    capture("notebook-test-only")
    close()
    with page.expect_download() as d:
        action("save").click()
    memo = d.value.path().read_text()
    assert "Keep separate jobs" in memo and "Thanatos" in memo
    navigate("lab")
    # Keep the selected counter on the first scrim, with all secondary drills
    # explicitly scoped to their own draft.
    action("cases").click()
    action("case", "203", "dialog").click()
    expect(dialog).not_to_be_visible(timeout=20000)
    action("choose", "Malphite", "main").click()
    expect(page.locator(".controls")).to_contain_text("Ambessa + Ryze")
    action("practice").click()
    expect(page.locator("#runTest")).to_contain_text(
        "Give them Malphite on S4. Lock Ambessa + Ryze. Ask for Akali"
    )
    expect(page.locator("#runTest")).to_contain_text("Ziggs clears mid. Ryze rotates.")
    expect(page.locator("#runTest")).to_contain_text("disengage and duelist matchup")
    expect(page.locator(".runFoot")).to_contain_text("Ryze rotates")
    expect(page.locator(".runStep").first).to_have_attribute("aria-pressed", "true")
    expect(page.locator(".runStep").first).to_contain_text("Malphite")
    page.emulate_media(media="print")
    expect(page.locator("#coachSheet .sheetDrill").first).to_contain_text(
        "Lock Ambessa + Ryze."
    )
    expect(page.locator("#coachSheet .sheetFive").first).to_contain_text("vs Malphite")
    expect(page.locator("#coachSheet .sheetFive").first).to_contain_text("Ambessa")
    expect(page.locator("#coachSheet .sheetFive").nth(1)).to_contain_text("vs Ryze")
    expect(page.locator("#coachSheet .pageDecision")).to_contain_text("Malphite fourth")
    page.emulate_media(media="screen")
    with page.expect_download() as b:
        action("save").click()
    selected = b.value.path().read_text()
    assert "Test Ambessa + Ryze into Akali" in selected
    assert "1. Hold four, push one" in selected
    assert selected.index("side · vs Malphite") < selected.index("river · vs Ryze")
    capture("selected-counter")
    page.select_option("#budget", "15")
    expect(main).to_contain_text("Hold four, push one no longer fits.")
    page.select_option("#budget", "30")
    expect(page.locator("#runTest")).to_contain_text("Malphite on S4")
    page.select_option("#budget", "60")
    action("runPick", "river").click()
    expect(page.locator("#runTest")).to_contain_text("Alternate draft")
    navigate("lab")
    action("cases").click()
    action("case", "151", "dialog").click()
    expect(dialog).not_to_be_visible(timeout=20000)
    expect(main).to_contain_text("17 replies")
    action("pools").click()
    page.select_option("#playerMinimum", "0")
    expect(main).to_contain_text("26 replies")
    close()
    expect(main).to_contain_text("Galio + Malphite")
    action("view", "1").click()
    expect(page.locator(".plateNote")).to_contain_text("K'Sante top")
    action("choose", "Galio").click()
    expect(page.locator(".controls")).to_contain_text("Side pressure")
    action("answers").click()
    action("answer", "Vi").click()
    expect(page.locator(".controls")).to_contain_text("Vi")
    capture("pivot")
    action("practice").click()
    expect(main).to_contain_text("One block left")
    expect(page.locator("#runTest")).to_contain_text("Give them Galio on S4.")
    expect(page.locator("#runTest")).to_contain_text("Ask for Vi on S5.")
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
    expect(main).to_contain_text("What would you deny?")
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
    expect(page.locator(".routeLabels")).not_to_contain_text("Galio + Malphite")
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
    expect(dialog.locator(".movement")).to_have_count(2)
    expect(dialog.locator(".movement").first).to_be_visible()
    expect(dialog.locator(".sampleDot")).to_have_count(10)
    expect(dialog.locator('.samplePair image[href="survey.webp"]')).to_have_count(2)
    dialog.locator('.sampleRow[data-val="2"]').click()
    expect(dialog.locator(".sampleRow[aria-pressed=true]")).to_contain_text("Ahri")
    expect(dialog.locator(".sampleDot.quietDot")).to_have_count(8)
    action("sampleMap").click()
    expect(dialog.locator('.samplePair image[href="riot/map11.png"]')).to_have_count(2)
    expect(dialog.locator(".sampleDot.quietDot")).to_have_count(8)
    capture("movement")
    close()
    page.select_option("#fixtureDate", "2026-10-13")
    expect(main).to_contain_text("4 games")
    sample = page.request.post(origin + "/api/fixture", data={}).json()
    page.evaluate(
        """async report=>{
      const {validateWindows}=await import('/feed-view.js')
      validateWindows(report)
      for(const mutate of [
         w=>w.lower_river_after++,
         w=>w.positions[0].after.second-=6,
         w=>w.positions[0].after.second++,
         w=>w.positions[1].after.x=1.5,
         w=>w.positions.pop(),
         w=>w.supports=!w.supports
      ]){
         const changed=JSON.parse(JSON.stringify(report))
         mutate(changed.macro.dragon_setup.examples[0])
         let accepted=true
         try{validateWindows(changed)}catch{accepted=false}
         if(accepted)throw Error('inconsistent sample accepted')
      }
    }""",
        sample,
    )
    page.set_input_files(
        "#report",
        {
            "name": "fixture.json",
            "mimeType": "application/json",
            "buffer": json.dumps(sample).encode(),
        },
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
        "#loadCase",
        {"name": "series.json", "mimeType": "application/json", "buffer": series_data},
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
    assert prospective["settings"]["prospective"] and prospective["settings"][
        "games"
    ] == [[]]
    action("restore").click()
    expect(main).to_contain_text("Malphite + Wukong")
    change_matchup(page, action, navigate, close, capture)
    # Retrospective drill. Test without allowing estimates to settle a verdict.
    navigate("motion")
    expect(main).to_contain_text("Top Esports")
    expect(main).to_contain_text("G2 Esports starts closer")
    expect(main.locator('[data-do="mtOrder"]')).to_have_count(0)
    expect(main.locator('[data-do="mtOrders"]')).to_have_count(0)
    action("mtCall", "blue").click()
    expect(page.locator(".mtAtEnd .cool")).to_contain_text("4 / 5")
    expect(page.locator(".mtAtEnd .warm")).to_contain_text("1 / 5")
    action("mtOrder").click()
    expect(main).to_contain_text("All five ranks reversed.")
    expect(main).to_contain_text("2,861–5,237")
    expect(main).to_contain_text("Top Esports took Baron at 27:27")
    expect(page.locator(".ordCap b")).to_have_text(["0", "2", "4", "1"])
    expect(page.locator(".ordRank")).to_have_count(20)
    expect(page.locator(".ordSquare .sample")).to_have_count(0)
    capture("all-ranks")
    for w, h in [(320, 744), (390, 844), (820, 1024), (1024, 780), (1366, 768)]:
        page.set_viewport_size(dict(width=w, height=h))
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
            w,
            "order",
        )
        assert page.locator(".ordRanking").evaluate(
            """grid=>Array.from(grid.querySelectorAll('.ordRank')).every((el,i)=>{
            let a=el.getBoundingClientRect()
            let b=grid.querySelectorAll('.ordRankHead')[i%4].getBoundingClientRect()
            return Math.abs(a.x-b.x)<1&&a.top>=b.bottom-.01&&el.scrollWidth<=el.clientWidth+1
            })"""
        ), (w, "rank layout")
    action("mtMap", 0).click()
    expect(page.locator('.ordSquare image[href="riot/map11.png"]')).to_have_count(2)
    sweep = page.locator("#mtSweep")
    action("mtSweep", 2861).click()
    expect(sweep).to_have_value("2861")
    expect(page.locator("#mtAfter .glyph.inside")).to_have_count(4)
    sweep.press("ArrowLeft")
    expect(sweep).to_be_focused()
    expect(sweep).to_have_value("2860")
    expect(page.locator("#mtAfter .glyph.inside")).to_have_count(3)
    action("mtSweep", 5238).click()
    expect(page.locator("#mtAfter .ordCap b")).to_have_text(["5", "4"])
    sweep.press("ArrowLeft")
    expect(page.locator("#mtAfter .ordCap b")).to_have_text(["5", "3"])
    sweep.press("Home")
    expect(page.locator(".ordCap b")).to_have_text(["0"] * 4)
    sweep.press("End")
    expect(page.locator(".ordCap b")).to_have_text(["5"] * 4)
    action("mtSweep", 2500).click()
    expect(page.locator("#mtDistance")).to_have_text("2,500 u")
    action("mtPractice").click()
    with page.expect_download() as sheet:
        action("mtSave").click()
    report = sheet.value.path().read_text()
    assert "2,500 units" in report and "2,861–5,237" in report and "27:27" in report
    close()
    action("mtOrders").click()
    expect(dialog).to_contain_text("19–60 of 130")
    expect(dialog).to_contain_text("18–43 of 129")
    cases = page.locator(".ordCases button")
    expect(cases).to_have_count(19)
    page.locator("#mtSplit").check()
    expect(cases).to_have_count(4)
    page.locator("#mtLater").check()
    expect(cases).to_have_count(2)
    capture("order-cohort")
    cases.first.click()
    expect(main).to_contain_text("All five ranks reversed.")
    expect(sweep).to_have_value("3000")
    action("mtBack").click()
    expect(page.locator("#mtScrub")).to_be_visible()
    action("mtMap", 1).click()
    action("mtTie").click()
    expect(main).to_contain_text("Fnatic")
    expect(main).to_contain_text("Who gets four to Baron?")
    expect(page.locator("#mtScrub")).to_have_count(0)
    expect(page.locator(".mtBar")).to_have_count(10)
    capture("fourth-player")

    def marker_layout():
        return page.locator("#mtMap .glyph").evaluate_all(
            "nodes => nodes.map(node => node.getAttribute('transform'))"
        )

    coordinates = marker_layout()
    expect(page.locator("#mtMap image")).to_have_attribute("href", "survey.webp")
    action("mtMap", 0).click()
    expect(page.locator("#mtMap image")).to_have_attribute("href", "riot/map11.png")
    assert len(coordinates) == 10 and marker_layout() == coordinates
    action("mtMap", 1).click()
    page.locator(".mtBar").nth(1).click()
    expect(page.locator(".mtBar").nth(1)).to_have_attribute("aria-pressed", "true")
    action("mtClear").click()
    action("mtCall", "blue").click()
    expect(main).to_contain_text("Matched your call")
    expect(page.locator(".mtAtEnd .cool")).to_contain_text("5 / 5")
    expect(page.locator(".mtAtEnd .warm")).to_contain_text("0 / 5")
    page.locator(".mtBar").nth(1).click()
    action("mtPractice").click()
    expect(dialog).to_contain_text("jungle on Fnatic")
    close()
    action("mtClear").click()
    action("mtScrub", "0").click()
    expect(page.locator("#mtTime")).to_have_text("24:00")
    page.locator("#mtScrub").press("ArrowRight")
    expect(page.locator("#mtTime")).to_have_text("24:02")
    expect(page.locator("#mtSource")).to_contain_text("Detector estimates")
    action("mtPlay").click()
    expect(page.locator("#mtTime")).not_to_have_text("24:02")
    action("mtPlay").click()
    action("mtScrub", "60").click()
    expect(page.locator("#mtSource")).to_contain_text("Minute anchors")
    expect(page.locator(".mtTheatre .sample").first).to_be_visible()
    action("mtTrail").click()
    expect(page.locator(".mtTheatre .sample")).to_have_count(0)
    action("mtTrail").click()
    action("mtRadius", "2500").click()
    expect(main).to_contain_text("Radius changed")
    expect(page.locator(".mtAtEnd .cool")).to_contain_text("4 / 5")
    action("mtRadius", "3000").click()
    capture("fourth-player-reveal")
    action("mtPractice").click()
    expect(dialog).to_contain_text("delayed release")
    with page.expect_download() as sheet:
        action("mtSave").click()
    text = sheet.value.path().read_text()
    assert "5 – 0" in text and "CC BY-SA" in text and "Your call" in text
    close()
    action("mtCompare").click()
    expect(dialog).to_contain_text("Bilibili Gaming")
    expect(dialog).to_contain_text("3 – 0")
    page.locator('[data-do="mtInspect"]').nth(1).click()
    expect(main).to_contain_text("Vivo Keyd Stars")
    action("mtStudy").click()
    expect(dialog).to_contain_text("0.1298")
    action("mtSources", root="dialog").click()
    expect(dialog).to_contain_text("detector estimates")
    close()
    action("mtBrowse").click()
    expect(page.locator(".mtArchive button")).to_have_count(321)
    page.select_option("#mtFilter-group", "split")
    expect(page.locator(".mtArchive button")).to_have_count(11)
    page.select_option("#mtFilter-group", "flip")
    expect(page.locator(".mtArchive button")).to_have_count(31)
    page.select_option("#mtFilter-group", "lost")
    action("mtPick").click()
    action("mtCall", "both").click()
    expect(page.locator("#mtVerdict")).to_contain_text("Unresolved")
    action("mtStart").click()
    action("mtBegin").click()
    for i in range(5):
        expect(main).to_contain_text(f"Call {i + 1} of 5")
        expect(page.locator("#mtVerdict")).to_have_count(0)
        action("mtCall", "neither").click()
        expect(page.locator("#mtVerdict")).not_to_contain_text("Unresolved")
        if i < 4:
            action("mtNext").click()
    action("mtResults").click()
    expect(dialog).to_contain_text("5 of 5 answered")
    expect(page.locator('[data-do="mtReview"]')).to_have_count(5)
    action("mtReview").click()
    action("mtResults").click()
    action("mtLeave").click()
    navigate("lab")
    for w, h in [
        (1440, 960),
        (1280, 720),
        (1024, 768),
        (850, 900),
        (390, 844),
        (320, 744),
    ]:
        page.set_viewport_size(dict(width=w, height=h))
        for room in ["lab", "series", "practice", "evidence", "forecast", "motion"]:
            navigate(room)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                w,
                room,
                "overflow",
            )
            if w in (390, 1440) and room in ("lab", "forecast"):
                capture(room + str(w))
    assert not errors, errors
    assert not external, external
    print(
        "Passed the Fifth Pair counter, archive comparison and practice handoff, the Worlds ban replay, Infernal damage and staff log, paired scrim, blind draws and cue scoring, 64 permission patterns, fourth-player calls, counterexamples, blind sets, minimum playbooks, one-off repairs, budget cuts, resource comparisons, frozen scouting, replication, holdout reveal, next-game proofs, model check, draft replay, opponent picks, flex removal, counterexample repair, pools, exposure, series, holdout, local import, practice, export and six viewports. No external requests."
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
                browser.new_page(
                    viewport=dict(width=1366, height=768), reduced_motion="reduce"
                ),
                f"http://127.0.0.1:{server.server_port}",
                args.screenshots,
            )
        finally:
            browser.close()
            server.shutdown()
