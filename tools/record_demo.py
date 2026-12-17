"""Film the real match study in Chromium, render English titles, and mux a local voice track.

See docs/DEMO.md. No browser state, keys, footage or game results are injected.
The edit omits loading time. Source images are taken from the running application.
"""

import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
import textwrap
import wave
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.coach_pdf import example_server  # noqa: E402

FPS, RATE = 25, 48000
WIDTH, HEIGHT, SCALE = 1500, 800, 1.2
# The caption plate renders in a second tab. It never covers the application.
PLATE = """<!doctype html><meta charset="utf-8" lang="en"><style>
@font-face{font-family:Hanken;src:url(fonts/hanken.woff2);font-weight:100 900}
@font-face{font-family:Bodoni;src:url(fonts/bodoni-italic.woff2);font-style:italic}
@font-face{font-family:Plex;src:url(fonts/mono.ttf)}
*{box-sizing:border-box}
body{margin:0;background:#091823;color:#fbf5e7;width:1920px;display:flex;align-items:center;
  height:120px;padding:0 120px;gap:62px;border-top:solid 1px #384148}
div{width:270px;flex:none;border-right:1px solid #655943}
small{display:block;font:18px Plex;letter-spacing:1.7px;white-space:nowrap;color:#ebca90;margin-bottom:7px}
strong{display:block;font:italic 39px/1.06 Bodoni;letter-spacing:-1.2px}
p{font:510 33px/1.2 Hanken;margin:0;letter-spacing:.1px;text-wrap:balance}
</style><div><small></small><strong></strong></div><p></p>"""


def run(*command):
    return subprocess.run(command, check=True, stdout=subprocess.PIPE).stdout


def duration(path):
    return float(
        run(
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "csv=p=0",
            path,
        )
    )


def clock(frame):
    s, millis = divmod(frame * 1000 // FPS, 1000)
    m, s = divmod(s, 60)
    return f"00:{m:02}:{s:02},{millis:03}"


def timed_cues(folder, tracks):
    cues = json.loads((ROOT / "tools" / "demo.json").read_text())
    frame = 0
    srt = []
    with wave.open(str(folder / "voice.wav"), "wb") as stream:
        stream.setparams((1, 2, RATE, 0, "NONE", "NONE"))
        for i, cue in enumerate(cues, 1):
            if "chapter" in cue:
                title = cue["chapter"]
            if "label" in cue:
                provenance = cue["label"]
            cue["title"] = title
            cue["provenance"] = provenance
            src = tracks / f"{i:02}.wav"
            pcm = run(
                "ffmpeg",
                "-v",
                "error",
                "-i",
                src,
                "-ar",
                str(RATE),
                "-ac",
                "1",
                "-f",
                "s16le",
                "-",
            )
            lead = 18 if i == 1 else 4
            tail = 32 if i == len(cues) else 9
            count = math.ceil(len(pcm) * FPS / (2 * RATE))
            cue.update(frame=frame, length=lead + count + tail)
            srt += [
                str(i),
                f"{clock(frame)} --> {clock(frame + lead + count + tail - 1)}",
                textwrap.fill(cue["caption"], width=68, break_on_hyphens=False),
                "",
            ]
            stream.writeframes(
                bytes(lead * 2 * RATE // FPS)
                + pcm
                + bytes((count + tail) * 2 * RATE // FPS - len(pcm))
            )
            frame += cue["length"]
    (folder / "titles.srt").write_text("\n".join(srt))
    print(f"{len(cues)} cues · {frame / FPS:.2f} seconds", flush=True)
    if frame >= 179 * FPS:
        raise ValueError("Shorten the story before recording.")
    return cues, frame


def render_titles(browser, folder, url, cues):
    page = browser.new_page(viewport={"width": 1920, "height": 120})
    page.route(url + "/captions", lambda r: r.fulfill(body=PLATE, content_type="text/html"))
    page.goto(url + "/captions")
    for index, cue in enumerate(cues):
        size = page.evaluate(
            """async c=>{
           for(const [tag,k] of [['small','provenance'],['strong','title'],['p','caption']])
             document.querySelector(tag).textContent=c[k]
           document.body.offsetHeight
           await document.fonts.ready
           return ['p','strong'].map(k=>document.querySelector(k).offsetHeight)
             .concat(document.querySelector('small').scrollWidth)
        }""",
            cue,
        )
        if size[0] > 90 or size[1] > 58 or size[2] > 270:
            raise ValueError(f"Title overflow {size} at {cue['caption']}")
        page.screenshot(path=folder / f"title{index}.png")
    page.close()
    return [(c["frame"], f"title{i}.png") for i, c in enumerate(cues)]


def perform(page, command):
    if command == "Close":
        return page.locator("dialog[open] button").first
    name, _, value = command.partition(":")
    location = "dialog[open]" if page.locator("dialog[open]").count() else "main"
    option = f'[data-val="{value}"]' if value else ""
    return page.locator(f'{location} [data-do="wv{name}"]{option}').first


# Mark an actual click with a cursor halo during the edit. Both the position
# and the subsequent action are taken from the visible element.
def show_click(page, x, y, t):
    page.evaluate(
        """([x,y,t])=>{
        let e=document.querySelector('#filmTarget')
        if(!e){
          e=document.createElement('span')
          e.id='filmTarget'
          e.setAttribute('popover','manual')
          e.style.cssText='border:2px solid #fff3cc;outline:1.5px solid #261807b0;'+
            'position:fixed;width:38px;height:38px;border-radius:50%;padding:0;margin:0;'+
            'background:#f4bd5830;box-shadow:0 0 0 1px #1e131299 inset;'+
            'pointer-events:none;transform-origin:center;inset:auto'
          document.body.append(e)
          e.showPopover()
        }
        e.style.left=(x-19)+'px'
        e.style.top=(y-19)+'px'
        e.style.opacity=Math.min(1,4*t)
        e.style.transform='scale('+(1.4-.95*t*t)+')'
    }""",
        [x, y, t],
    )


def film(browser, folder, url, cues, check):
    page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=SCALE)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on(
        "request",
        lambda r: errors.append("External request") if not r.url.startswith(url + "/") else None,
    )
    page.set_default_timeout(16000)
    page.goto(url + "/#wave", wait_until="networkidle")
    page.evaluate("document.fonts.ready")
    page.locator("[data-do=wvOcean]").first.click()
    expect(page.locator(".ocSurvey text").filter(has_text="TLAW Yeon")).to_have_count(2)
    frames = []

    def snap(when, label):
        if frames and when <= frames[-1][0]:
            raise ValueError(f"Shots out of order at {when}")
        page.screenshot(path=folder / (label + ".png"))
        frames.append((when, label + ".png"))

    # Step the browser's native CSS animations. This preserves the app's
    # intended speed regardless of PNG encode or search latency.
    def animate(start, label, span):
        animations = page.evaluate("""()=> {
          window.filmed ??= new WeakSet()
          window.filmAnimations=document.getAnimations().filter(a=>a.animationName && !filmed.has(a) &&
            Number.isFinite(a.effect.getComputedTiming().endTime))
          for(const a of filmAnimations) { filmed.add(a); a.pause() }
          return filmAnimations.map(a=>a.effect.getComputedTiming().endTime)
        }""")
        end = min(span, math.ceil(max(animations, default=0) * FPS / 1000))
        for j in range(end if not check else 0):
            page.evaluate("t=>filmAnimations.forEach(a=>a.currentTime=t)", j * 1000 / FPS)
            snap(start + j, f"{label}-{j}")
        page.evaluate("()=>filmAnimations.forEach(a=>a.finish())")
        snap(start + end, label)

    snap(0, "scene01")
    for i, cue in enumerate(cues, 1):
        if not cue["action"]:
            continue
        actions = cue["action"].split("|")
        for j, command in enumerate(actions):
            when = cue["frame"] + j * 54
            target = perform(page, command)
            target.scroll_into_view_if_needed()
            target.hover()
            box = target.bounding_box()
            x = box["x"] + box["width"] * 0.88
            y = box["y"] + box["height"] * 0.5
            if x < 0 or y < 0 or x >= WIDTH or y >= HEIGHT:
                raise ValueError(f"Click out of frame at {command}")
            label = f"scene{i:02}" + ("pre" if j < len(actions) - 1 else "")
            if not check:
                for k in range(10):
                    show_click(page, x, y, (k + 1) / 10)
                    snap(when - 6 + k, f"{label}-click{k}")
                page.evaluate("document.querySelector('#filmTarget').remove()")
            target.click(position={"x": box["width"] * 0.88, "y": box["height"] * 0.5})
            if command == "Close":
                expect(page.locator("dialog")).not_to_be_visible()
            page.mouse.move(2, 2)
            expect(page.locator("main")).not_to_have_attribute("aria-busy", "true", timeout=30000)
            if command == "Audit":
                expect(page.locator("dialog")).to_contain_text(
                    "Staggering the jobs changes", timeout=30000
                )
            if command == "Duel":
                expect(page.locator(".wvPressure")).to_contain_text("3 finishes hold")
            if command.startswith("ToggleTop"):
                expect(page.locator(".wvPressure")).to_contain_text(
                    "No finish holds"
                    if command == "ToggleTop:1" and len(actions) == 1
                    else "One finish holds"
                )
            if command == "LogProbe":
                expect(page.locator(".rdSpread")).to_contain_text("The false flank.")
            if command == "Bind":
                expect(page.locator(".wvProtocol")).to_contain_text("Staff only")
            page.wait_for_timeout(200)
            page.evaluate("document.fonts.ready")
            print(i, command, round(y), "px", flush=True)
            animate(
                when + 4,
                label,
                min(cue["length"] - 14, 40 if len(actions) > 1 else 130),
            )
    expect(page.locator(".wvProtocol")).to_contain_text("Staff only")
    if errors:
        raise RuntimeError(errors)
    page.close()
    return frames


def timecode(folder, label, contents, length):
    items = ["ffconcat version 1.0"]
    for (start, filename), stop in zip(contents, [v[0] for v in contents[1:]] + [length]):
        items += [f"file '{filename}'", f"duration {(stop - start) / FPS:.2f}"]
    items.append(f"file '{contents[-1][1]}'")
    path = folder / f"{label}.ffconcat"
    path.write_text("\n".join(items) + "\n")
    return path


def assemble(folder, frames, plates, length, out):
    out.parent.mkdir(parents=True, exist_ok=True)
    main_file = timecode(folder, "app", frames, length)
    plate_file = timecode(folder, "captions", plates, length)
    # Convert the variable holds to constant-rate video before stacking.
    run(
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "concat",
        "-i",
        main_file,
        "-f",
        "concat",
        "-i",
        plate_file,
        "-i",
        folder / "voice.wav",
        "-filter_complex",
        f"[0:v]fps={FPS},pad=1920:960:(ow-iw)/2:0:color=0x050e18[top];"
        f"[1:v]fps={FPS}[band];[top][band]vstack=inputs=2[v]",
        "-map",
        "[v]",
        "-map",
        "2:a",
        "-af",
        "loudnorm=I=-16:TP=-1.5:LRA=9",
        "-ar",
        str(RATE),
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-threads",
        "5",
        "-crf",
        "14",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-movflags",
        "+faststart",
        "-t",
        str(length / FPS),
        out,
    )
    shutil.copyfile(folder / "titles.srt", out.with_suffix(".srt"))
    if abs(duration(out) - length / FPS) > 0.05:
        raise ValueError("Unexpected running time")
    print(out, flush=True)


def make(opts, folder):
    folder.mkdir(parents=True, exist_ok=True)
    cues, n = timed_cues(folder, opts.voice)
    with example_server() as url, sync_playwright() as p:
        browser = p.chromium.launch()
        plates = render_titles(browser, folder, url, cues)
        frames = film(browser, folder, url, cues, opts.check)
        browser.close()
    if not opts.check:
        assemble(folder, frames, plates, n, opts.out)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("voice", type=Path)
    cli.add_argument("--out", default=Path("artifacts/metis-walkthrough.mp4"), type=Path)
    cli.add_argument("--work", type=Path)
    cli.add_argument(
        "--check",
        action="store_true",
        help="Exercise actions, timing and typography, skip encode.",
    )
    options = cli.parse_args()
    if options.work:
        make(options, options.work)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            make(options, Path(tmp))
