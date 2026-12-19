"""Capture judge-facing stills of the real exercise, plus two title plates.

Run python3 -m tools.press with Playwright and its Chromium binary installed.
The title plates reuse the live repair rack. No match results are injected.
"""

import argparse
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from tools.coach_pdf import example_server


# Use the same player art, turn numbers, fonts and masks as the application.
# Only the cover has a custom composition. The gallery is unaltered UI.
COVER = """
#plate {position:fixed;inset:0;background:#090e18;overflow:hidden;
  display:flex;align-items:center;z-index:1000;isolation:isolate;pointer-events:none}
#plate .fpRack {position:absolute;width:51%;right:4%;height:100%;display:block}
#plate .fpPanel {position:absolute;width:24%;left:calc(var(--n)*15%);top:50%;
  translate:0 -50%;transform-origin:50% 83%;rotate:calc(-12deg + var(--n)*4deg);
  filter:drop-shadow(0 8px 18px #03060e);pointer-events:none}
#plate .fpPanel.is-current {width:35%;left:60%;rotate:7deg}
#plate .is-current .fpFrame {filter:brightness(1.25) drop-shadow(0 0 17px #ec953654)}
#plate .fpWhy, #plate .is-off .fpName {display:none}
#plate .is-off .fpWindow img {filter:saturate(.55) brightness(.73)}
#plate .is-off .fpFrame {filter:saturate(.62) brightness(.86)}
#plate .is-off .fpTaken:after {background:none}
#plate .fpRack:before,#plate .fpRack:after {content:'';position:absolute;
  inset:50% auto auto 48%;translate:-50% -50%;width:95%;aspect-ratio:1;
  border-radius:50%;border:1px solid #a8864a65}
#plate .fpRack:after {width:102%;border:1px dashed #a8864a70;z-index:-1}
#plate .sign {display:flex;color:var(--rlIvory);gap:1.2vw;font:500 3.1vw/1 var(--rlType);
  align-items:center;letter-spacing:.14em}
#plate .sign img{display:block;width:4.4vw}
#plate .caption {display:block;position:absolute;left:5%;width:39%;z-index:5;text-align:left;color:var(--rlIvory)}
#plate .caption p {margin:3.5vw 0 4.2vw;font:430 9.45vw/.94 var(--rlType);
  color:var(--rlIvory);letter-spacing:-.067em;text-align:left}
#plate .caption em {font-style:italic;color:var(--rlGold)}
#plate .caption small {display:flex;align-items:center;gap:1.1vw;
  font:500 1.23vw/1 var(--mono);letter-spacing:.15em;text-transform:uppercase;color:var(--rlAsh)}
#plate .caption small:before{content:'';display:block;width:3.6vw;border-top:2px solid #d9ad73}
"""


def capture(folder):
    folder.mkdir(exist_ok=True, parents=True)
    with example_server() as server, sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(
            reduced_motion="reduce", viewport={"width": 1600, "height": 960}
        )
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_default_timeout(12000)
        page.goto(server + "/#relay/fifth", wait_until="networkidle")

        def shot(name):
            page.mouse.move(0, 0)
            page.evaluate("window.scrollTo(0,0)")
            page.evaluate("document.fonts.ready")
            page.evaluate("Promise.all([...document.images].map(i=>i.decode()))")
            page.screenshot(
                path=folder / (name + ".png"),
                animations="disabled",
                full_page="cover" not in name and name != "04-replacements",
            )

        def click(key, value="", root=".fpButtons"):
            attr = f'[data-val="{value}"]' if value else ""
            page.locator(f'{root} [data-do="rl{key}"]{attr}:visible').first.click()
            expect(page.locator("main")).not_to_have_attribute("aria-busy", "true")

        expect(page.locator(".fpPanel")).to_have_count(4)
        shot("01-four")
        click("FScene", "try")
        click("FScene", "file")
        expect(page.locator(".fpHistorical")).to_contain_text("LYON")
        shot("02-one-game")
        click("FScene", "cut")
        click("FBest")
        expect(page.locator(".fpPanel.is-current")).to_contain_text("Wukong")
        shot("03-five")
        click("FifthAlternatives", root=".fpAssist")
        expect(page.locator(".fpFresh .fpCell")).to_have_count(40)
        expect(page.locator(".fpReuse .fpCell")).to_have_count(5)
        shot("04-replacements")
        page.keyboard.press("Escape")
        click("FScene", "echo")
        click("FVote", "show")
        shot("05-opposite-results")
        click("FField", "2")
        click("Step", "2", "main")
        expect(page.locator(".rlInstructions")).to_contain_text("Wukong")
        shot("06-river")
        click("Page", "3", "main")
        expect(page.locator("#coachSheet")).to_contain_text("Annie first")
        shot("07-practice")

        page.goto(server + "/#relay/fifth?scene=fix", wait_until="networkidle")
        expect(page.locator(".fpPanel")).to_have_count(5)
        page.add_style_tag(content=COVER)
        page.evaluate("""() => {
            const cover = document.createElement('div')
            cover.id = 'plate'
            cover.innerHTML = '<div class="caption"><div class="sign"><img src="mark.svg" alt="">MĒTIS</div>' +
              '<p>The fifth<br><em>pair.</em></p><small>Fearless draft laboratory</small></div>'
            const rack = document.querySelector('.fpRack').cloneNode(true)
            Array.from(rack.children).forEach((n,i) => n.style.setProperty('--n',i))
            cover.append(rack)
            document.body.append(cover)
        }""")
        for name, w, h in (("cover", 1800, 1200), ("video-cover", 1920, 1080)):
            page.set_viewport_size({"width": w, "height": h})
            shot(name)
        browser.close()
        if errors:
            raise RuntimeError(errors)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path, nargs="?", default=Path("artifacts/press"))
    capture(cli.parse_args().directory)
