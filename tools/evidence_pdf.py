"""Print the one-page evidence brief for the reviewed Fifth Pair dossier.

Run from the project root after building artifacts/METIS.html. See
docs/SUBMISSION.md for optional PDF dependencies. Like the demo script,
the editorial copy is specific to this release and sample.
"""

from tempfile import TemporaryDirectory
from pathlib import Path

from fontTools.ttLib import TTFont as SourceFont
from fontTools.varLib.instancer import instantiateVariableFont
from playwright.sync_api import sync_playwright, expect
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from pypdf import PdfReader


def materials(folder):
    for filename, name, weight in (
        ("bodoni", "display", 480),
        ("bodoni-italic", "em", 480),
        ("hanken", "body", 450),
        ("hanken", "bold", 710),
    ):
        font = SourceFont(Path("metis/public/fonts") / (filename + ".woff2"))
        font.flavor = None
        if "fvar" in font:
            font = instantiateVariableFont(font, {"wght": weight})
        # Avoid ReportLab caching both Hanken weights under the same name.
        if name == "bold":
            for rec in font["name"].names:
                if rec.nameID == 6:
                    rec.string = "HankenGrotesk-MetisBold".encode(rec.getEncoding())
        font.save(folder / (name + ".ttf"))
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(
            offline=True,
            reduced_motion="reduce",
            viewport={"width": 1600, "height": 950},
            device_scale_factor=2,
        )
        page.goto(
            Path("artifacts/METIS.html").resolve().as_uri() + "#relay/fifth?scene=fix",
            wait_until="domcontentloaded",
        )
        expect(page.locator(".fpPanel")).to_have_count(5)
        expect(page.locator(".fpPanel.is-current")).to_contain_text("Wukong")
        page.evaluate("document.fonts.ready")
        page.evaluate("Promise.all([...document.images].map(i=>i.decode()))")
        page.locator(".fpRack").screenshot(path=folder / "final.png")
        page.locator(".brand img").screenshot(path=folder / "owl.png")
        browser.close()


def render(R):
    materials(R)

    for name in ("body", "bold", "display", "em", "mono"):
        fn = (
            R / (name + ".ttf")
            if name != "mono"
            else Path("metis/public/fonts/mono.ttf")
        )
        pdfmetrics.registerFont(TTFont(name, str(fn)))
    W, H = A4
    dest = "output/pdf/metis-evidence-brief.pdf"
    c = canvas.Canvas(dest, pagesize=A4, pageCompression=True, invariant=True)
    c.setTitle("MĒTIS / The fifth pair / Evidence brief")
    c.setAuthor("MĒTIS")
    c.setSubject("Cloud9 vs Team Liquid, Fearless Draft, League of Legends")
    dark = "#0a0e18"
    ink = "#101c2b"
    light = "#fff9eb"
    gold = "#ffda9b"
    warm = "#8a4c16"
    gray = "#435364"
    line = "#c7ced4"
    red = "#a23e26"
    blue = "#185674"
    left = 33
    r = W - left

    def rect(x, y, w, h, fill):
        c.setFillColor(HexColor(fill))
        c.rect(x, H - y - h, w, h, fill=1, stroke=0)

    def rule(y, x=left, right=r, stroke=line, width=0.6):
        c.setStrokeColor(HexColor(stroke))
        c.setLineWidth(width)
        c.line(x, H - y, right, H - y)

    def text(x, y, s, size=11, f="body", color=ink, align="left", space=0, limit=None):
        w = pdfmetrics.stringWidth(s, f, size) + space * (len(s) - 1)
        if align == "r":
            x -= w
        if align == "c":
            x -= w / 2
        if x < left - 2 or x + w > r + 2 or (limit and w > limit + 0.3):
            raise ValueError(f"Check width of {s[:44]}")
        t = c.beginText(x, H - y)
        t.setFillColor(HexColor(color))
        t.setFont(f, size)
        t.setCharSpace(space)
        t.textOut(s)
        c.drawText(t)
        return w

    def cap(x, y, s, color=warm, size=8.6):
        return text(x, y, s, size, "mono", color, space=0.52)

    def para(x, y, s, width, sz=11.35, leading=14.6, font="body", color=ink):
        row = ""
        for w in s.split():
            if pdfmetrics.stringWidth((row + " " + w).strip(), font, sz) > width:
                text(x, y, row, sz, font, color)
                y += leading
                row = w
            else:
                row = (row + " " + w).strip()
        if row:
            text(x, y, row, sz, font, color)
        return y

    def image(p, x, y, w):
        f = ImageReader(R / p)
        iw, ih = f.getSize()
        h = ih * w / iw
        c.drawImage(f, x, H - y - h, w, h, mask="auto")
        return y + h

    def anchor(x, y, label, url):
        w = text(x, y, label, 8.5, "bold", blue)
        rule(y + 1, x, x + w, blue, 0.4)
        c.linkURL(url, (x, H - y - 3, x + w, H - y + 8), relative=0, thickness=0)
        return x + w

    rect(0, 0, W, 221, dark)
    image("owl.png", left, 13, 22)
    text(61, 31, "METIS", 17.4, "display", light, space=1.6)
    p = 61 + pdfmetrics.stringWidth("M", "display", 17.4) + 1.6
    rule(16.7, p + 1, p + 10, light, 0.82)
    text(
        r,
        29,
        "CLOUD9   /   TEAM LIQUID        GAME 03    ·    FEARLESS",
        8.5,
        "mono",
        gold,
        "r",
        0.55,
    )
    rule(44, stroke="#434347")
    text(left, 105, "The fifth", 49, "display", light, space=-2)
    text(left, 151, "pair.", 53, "em", gold, space=-1.25)
    text(left, 181, "One Skarner game takes Cloud9", 12.5, "bold", light)
    text(left, 198, "from four pairs to five.", 12.5, "bold", light)
    image("final.png", 250, 54, r - 250)
    cap(left, 246, "01   /   PREPARATION MODEL")
    text(
        r, 246, "JUNE 13, 2026 BOARD    ·    2027 ROSTERS", 8.4, "mono", gray, "r", 0.3
    )
    text(left, 276, "What can Liquid take away?", 23, "display", ink, space=-0.52)
    para(
        left,
        296,
        "Freeze the first ten turns and twenty Fearless lockouts. Give Loki Annie at turn 11 alongside Yunara and Lulu. Choose the top and jungle pairs to practice before Liquid acts. After Liquid’s fourth pick, one prepared pair must cover every supported last pick in the river model.",
        r - left,
    )
    rule(341, stroke=ink, width=1)
    cap(left, 356, "PLAYER EVIDENCE")
    text(413, 356, "PASSING SETS OF FOUR", 8.1, "mono", gray, "r", 0.3)
    text(r, 356, "MINIMUM PAIRS", 8.1, "mono", gray, "r", 0.3)
    for i, (a, b, d) in enumerate(
        [
            ("Two starts in role, with Poppy exceptions", "6", "4"),
            ("Allow Josedeodo’s one Skarner start", "0", "5"),
            ("Also allow Blaber to initiate on Lillia", "6", "4"),
        ]
    ):
        y = 379 + 24 * i
        if i == 1:
            rect(left - 5, y - 16, r - left + 10, 24, "#f6ebdc")
        rule(y - 16)
        text(left, y, a, 11.3, "bold" if i == 1 else "body", warm if i == 1 else ink)
        for x, z in [(413, b), (r, d)]:
            text(x, y, z, 12.2, "bold", warm if i == 1 else ink, "r")
    rule(435)
    para(
        left,
        452,
        "Liquid can take Gnar, ban Jax and K’Sante, then take Skarner. If Cloud9 bans Skarner first, Blaber still loses him. Ask Yeon and CoreJJ about his May 10 start. Both played on Josedeodo’s side that day.",
        r - left,
        11.05,
        14.3,
    )
    cap(left, 495, "02   /   RECORDED MATCHES")
    text(r, 495, "GOLD VS OPPOSITE ROLE    ·    15 MIN", 8.4, "mono", gray, "r", 0.3)
    text(left, 525, "Same five. Opposite results.", 23, "display", ink, space=-0.5)
    para(
        left,
        544,
        "Of 40 additions using two new champions, four had a prior game with the full lineup. Only Jayce and Wukong had two. Both faced Viktor. Both led at 15. The team with the richer Yunara lost.",
        r - left,
    )
    for x, s in [
        (left, "QUALIFIER"),
        (310, "YUNARA"),
        (452, "ANNIE + WUKONG"),
        (r, "TEAM"),
    ]:
        text(x, 585, s, 8.2, "mono", gray, "r" if x != left else "left", 0.38)
    rule(591, stroke=ink, width=0.9)
    for i, (name, date, vals) in enumerate(
        [
            ("LYON", "14 APR    WON", ["+1,196", "+1,545", "+3,455"]),
            ("Nongshim", "25 MAY    LOST", ["+2,257", "−1,137", "+1,935"]),
        ]
    ):
        y = 609 + 24 * i
        text(left, y, name, 11.5, "bold")
        text(left + 82, y, date, 8.9, "mono", gray)
        for j, (x, a) in enumerate(zip([310, 452, r], vals)):
            text(x, y, a, 11.4, "mono", red if a.startswith("−") else blue, "r")
        rule(y + 7)
    cap(left, 664, "03   /   PROPOSED SCRIM")
    text(left, 693, "Who can go first?", 23, "display", ink, space=-0.5)
    para(
        left,
        712,
        "Hold waves, vision and resources fixed. Start once with Annie, once with Wukong. In both trials, demand a visible defensive response and a safe way in for Yunara. Repeat with the starters behind. If either order fails, delay or give the objective.",
        r - left,
    )
    rule(755, stroke=ink, width=0.95)
    para(
        left,
        771,
        "Coverage depends on the assigned jobs. Player evidence includes games after June. Prior lineups come from 5,528 validated 2026 games before June 13 UTC. Different opponents and patches prevent a causal claim.",
        r - left,
        9.35,
        11.8,
        "body",
        gray,
    )
    links = [
        ("ChainCC data", "https://chaincc.lol/free/data"),
        ("May 10", "https://gol.gg/game/stats/77748/page-fullstats/"),
        ("LYON", "https://gol.gg/game/stats/78154/page-fullstats/"),
        ("Nongshim", "https://gol.gg/game/stats/78578/page-fullstats/"),
    ]
    x = left
    for what, url in links:
        x = anchor(x, 813, what, url) + 14
    text(
        r,
        813,
        "Full method in docs/FIFTH.md   ·   Art © Riot Games",
        8.55,
        "body",
        gray,
        "r",
    )
    c.showPage()
    c.save()
    page = PdfReader(dest)
    assert len(page.pages) == 1 and len(page.pages[0]["/Annots"]) == 4
    assert all(
        x in page.pages[0].extract_text()
        for x in ("Skarner", "5,528", "1,137", "Jayce")
    )


if __name__ == "__main__":
    Path("output/pdf").mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory() as working:
        render(Path(working))
