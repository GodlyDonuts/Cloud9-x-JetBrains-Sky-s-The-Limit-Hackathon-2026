"""Turn a separate bezel with 137 enamel channels for the fixed turn-16 display.

The browser draws the marks from solver results. The render contains no text,
champions, colors indicating outcomes or claims about the draft.
"""

from math import cos, sin, tau

from .astrolabe import CENTER, engraving, guilloche, lathe, lozenge, mesh, point, render


def teeth(count):
    verts = []
    faces = []
    materials = []
    for k in range(count):
        slot = tau * k / count
        base = len(verts)
        for radius, span, rise in [
            (240, 0.21, 3.6),
            (243, 0.25, 5.5),
            (251, 0.31, 6),
            (268, 0.38, 6.2),
            (271, 0.43, 5.7),
            (275, 0.46, 3.9),
        ]:
            for edge, h in [
                (-1, 2.4),
                (-1, rise - 0.9),
                (-0.76, rise),
                (0.76, rise),
                (1, rise - 0.9),
                (1, 2.4),
            ]:
                verts.append(point(CENTER, radius, slot + edge * span * tau / count, h))
        for i in range(5):
            for j in range(5):
                a = base + i * 6 + j
                faces.append((a, a + 1, a + 7, a + 6))
                materials.append((0, 1, 2 if i > 0 and i < 4 else 0, 0, 0)[j])
    mesh("Cut ebony registers", verts, faces, ["bronze", "chamfer", "lapis"], materials)


def rose():
    for i in range(4):
        phase = i * tau / 4

        def dart(theta, r, w, length, z, a, b):
            lozenge(
                "Polished compass bearing",
                r * sin(theta),
                r * cos(theta),
                theta,
                w,
                length,
                z,
                1.4,
                (a, b),
            )

        dart(phase, 228, 20, 37, 9.1, "gold", "brass")
        dart(phase, 229, 12, 26, 10.5, "stone", "lapis")
        dart(phase, 227.4, 5, 15, 12, "gold", "chamfer")
        for side in (-1, 1):
            for j in range(1, 4):
                dart(
                    phase + side * tau * 0.008 * j,
                    230,
                    6 - j,
                    23 - j * 5,
                    8.4,
                    "gold",
                    "chamfer",
                )
    lines = []
    for i in range(12):
        for hand in (-1, 1):
            for row in (-1, 1):
                path = []
                for j in range(44):
                    t = j / 43
                    a = tau / 12 * (i + hand * (0.055 + 0.36 * t))
                    path.append((294.4 + row * 3 * sin(t * tau / 2), a))
                lines.append((path, 0.5, 3.3))
    engraving("Celestial cartouches", CENTER, lines, "chamfer")


def plate():
    lathe(
        "Inlaid dial well",
        CENTER,
        (
            (220, -5, "groove"),
            (220, 1, "groove"),
            (221.8, 4, "bronze"),
            (224, 7, "chamfer"),
            (224.7, 7.35, "gold"),
            (226, 7.35, "groove"),
            (226.6, 7, "brass"),
            (227.5, 6.7, "patina"),
            (234.8, 6.7, "bronze"),
            (236, 7, "chamfer"),
            (237.6, 7.7, "gold"),
            (238.2, 7.7, "brass"),
            (239.5, 7.1, "bronze"),
            (241.5, 3.5, "groove"),
            (242, 2.4, "groove"),
            (274, 2.4, "patina"),
            (275, 4.2, "chamfer"),
            (276, 5.4, "gold"),
            (277, 5.8, "brass"),
            (278, 5.5, "bronze"),
            (279, 4, "patina"),
            (282, 4, "brass"),
            (282, -5, "groove"),
        ),
    )
    guilloche("Engine turned braid", CENTER, 231.2, 2.65, 103, 0.62, 6.8, "gold")
    guilloche("Inlaid crown lattice", CENTER, 294.4, 6.5, 72, 0.55, 3.09, "brass")
    guilloche("Rosette braid", CENTER, 294.4, 5.9, 48, 0.65, 3.17, "patina")
    teeth(137)
    rose()


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--scale", type=int, choices=[1, 2, 3], default=3)
    parser.add_argument("--samples", type=int, default=40)
    opt = parser.parse_args()
    path = opt.output.resolve()
    if path.suffix.lower() not in (".png", ".webp") or opt.samples < 1:
        parser.error("Use a .webp or .png destination and positive sample count")
    path.parent.mkdir(parents=True, exist_ok=True)
    render(path, opt.scale, opt.samples, plate)
