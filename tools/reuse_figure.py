"""Plot the featured opening from a checked Kotlin replay (optional Pillow)."""

import argparse
from functools import lru_cache
from pathlib import Path

from tools.check_reuse import OPENINGS, verify

FONTS = Path(__file__).resolve().parents[1] / "metis/public/fonts"
INK, PAPER, LABEL, RULE = "#0e1622", "#fff5e5", "#b5c3ce", "#344152"
SKY, GOLD, CORAL = "#99deef", "#ffd691", "#ff9279"


def series(path):
    """Only chart a complete replay consistent with the independent certificates."""
    verify(path)
    rows = {}
    for row in path.read_text(encoding="utf-8").splitlines():
        key, *values = row.split("\t")
        if key in {"book-0", "line-film", "line-edit"}:
            rows[key] = {tuple(v.split("|")) for v in values}
    base = rows["book-0"]
    follow, edit = base & rows["line-film"], base & rows["line-edit"]
    outside = rows["line-edit"] - base
    reuse = {t for t, _ in base} & {t for t, _ in OPENINGS[0]}
    tops = sorted({t for t, _ in base}, key=lambda t: (t in reuse, t))
    jungles = sorted({j for _, j in base})
    if (
        (len(tops), len(jungles)) != (9, 5)
        or base != {(t, j) for t in tops for j in jungles}
        or reuse != {"Kennen"}
        or follow != {(tops[-1], j) for j in jungles}
        or edit
        or ("K'Sante", "Wukong") not in outside
    ):
        raise ValueError("The shape or conclusion changed. Review the chart labels.")
    return tops, jungles, (base, follow, edit), outside


def plot(source, output):
    from PIL import Image, ImageDraw, ImageFont

    tops, jungles, stages, outside = series(source)
    canvas = Image.new("RGB", (1920, 1080), INK)
    draw = ImageDraw.Draw(canvas)

    @lru_cache
    def font(family, size):
        return ImageFont.truetype(str(FONTS / f"{family}.ttf"), size)

    def label(x, y, text, size, family="geist", fill=PAPER, anchor="ls"):
        draw.text((x, y), text, font=font(family, size), fill=fill, anchor=anchor)

    def rule(y):
        draw.line((92, y, 1828, y), fill=RULE, width=2)

    def diamond(x, y, radius=16):
        draw.polygon(
            [(x, y - radius), (x + radius, y), (x, y + radius), (x - radius, y)], GOLD
        )

    label(92, 83, "MĒTIS   /   CLOUD9  ×  LIQUID", 27, "mono", GOLD)
    label(1828, 83, "INTELLIJ IDEA   /   KOTLIN REPLAY", 27, "mono", LABEL, "rs")
    rule(121)
    headline = "Five ways out."
    label(88, 263, headline, 133, "serif")
    label(
        115 + font("serif", 133).getlength(headline),
        263,
        "One ban.",
        133,
        "italic",
        GOLD,
    )
    label(1828, 214, "FIFTH PAIR", 28, "mono", GOLD, "rs")
    label(1828, 259, "Liquid takes Skarner", 34, "geist", PAPER, "rs")
    rule(315)
    captions = [
        ("Annie can start", "All modeled drafts", SKY),
        ("Annie follows", "The draft in the film", GOLD),
        ("Annie still follows", "Ban Kennen over K’Sante", CORAL),
    ]
    for i, (pairs, (title, sub, color)) in enumerate(zip(stages, captions)):
        x = 92 + i * 600
        if i:
            draw.line((x - 32, 370, x - 32, 812), RULE, 2)
        label(x, 409, title, 43, "medium")
        label(x, 463, sub, 35, "geist", LABEL)
        label(x, 596, str(len(pairs)), 140, "serif", color)
        for col, top in enumerate(tops):
            for row, jungle in enumerate(jungles):
                a, b = x + 23 + col * 59, 654 + row * 39
                selected = (top, jungle) in pairs
                if top == "Kennen":
                    if selected:
                        diamond(a, b)
                    else:
                        for sign in (-1, 1):
                            draw.line(
                                (a - 11, b - 11 * sign, a + 11, b + 11 * sign), CORAL, 5
                            )
                elif selected:
                    draw.ellipse((a - 12, b - 12, a + 12, b + 12), SKY)
                else:
                    draw.ellipse(
                        (a - 10, b - 10, a + 10, b + 10), outline="#53606f", width=3
                    )
    rule(864)
    draw.ellipse((96, 913, 120, 937), SKY)
    label(142, 937, "Two new champions", 32, "geist", PAPER)
    diamond(534, 925)
    label(568, 937, "Reuse Kennen", 32, "geist", GOLD)
    label(1828, 937, "Each mark is one top and jungle pair.", 32, "geist", LABEL, "rs")
    label(
        92,
        1018,
        f"{len(outside)} other pairs answer that last position. None covers the entire draft tree.",
        40,
    )
    canvas.save(output, format="PNG", optimize=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    plot(args.replay, args.output)
