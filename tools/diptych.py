"""Turn a two-window instrument for the Annie rehearsal.

The 200 x 500 registration is shared with the live front plate. The round
black cartouche carries an index when both roles remain and the denial
turn when either is lost. All portraits and numbers belong to the browser.
"""

import argparse
from math import cos, pi, sin
from pathlib import Path

import bpy

from .astrolabe import CENTER, area, lathe, lozenge, mesh, palette


def point(x, y, z):
    return (x / 100, y / 100, z / 100)


def curve(t, d, h):
    return point(
        (83 + d) * sin(t),
        158 + (68 + d) * cos(t) * (1 - 0.34 * sin(t)),
        h,
    )


def outline(d, h):
    first = [curve(pi / 2 * k / 80, d, h) for k in range(81)]
    right = first + [(x, -y, z) for x, y, z in reversed(first)]
    return right + [(-x, y, z) for x, y, z in reversed(right[1:-1])]


def molding(name, rings):
    metals = list(dict.fromkeys(m for _, _, m in rings))
    verts = []
    faces = []
    colors = []
    for d, h, _ in rings:
        verts.extend(outline(d, h))
    n = len(verts) // len(rings)
    for a in range(len(rings)):
        b = (a + 1) % len(rings)
        for k in range(n):
            m = (k + 1) % n
            faces.append((a * n + k, a * n + m, b * n + m, b * n + k))
            colors.append(metals.index(rings[a][2]))
    mesh(name, verts, faces, metals, colors)


def stroke(name, points, radius, z, surface, *, closed=False):
    # A narrow rounded bead, tapered by the user-supplied weight.
    n = 8
    verts, faces = [], []
    for i, (x, y, size) in enumerate(points):
        pre = points[i - 1 if i or closed else 0]
        post = points[(i + 1) % len(points) if closed else min(i + 1, len(points) - 1)]
        dx, dy = post[0] - pre[0], post[1] - pre[1]
        mag = max((dx * dx + dy * dy) ** 0.5, 0.001)
        for j in range(n):
            phi = 2 * pi * j / n
            r = radius * size * cos(phi) / mag
            verts.append(point(x - r * dy, y + r * dx, z + radius * size * sin(phi)))
        if i:
            for j in range(n):
                k = (j + 1) % n
                faces.append(((i - 1) * n + j, (i - 1) * n + k, i * n + k, i * n + j))
    mesh(name, verts, faces, [surface])


def gem(x, y, w, h, z, angle=0):
    for step in range(3):
        factor = (1, 0.78, 0.43)[step]
        colors = [("chamfer", "gold"), ("groove", "lapis"), ("stone", "patina")][step]
        lozenge(
            "Table cut enamel",
            x,
            y,
            angle,
            w * factor,
            h * factor,
            z + step * 1.2,
            1.7,
            colors,
        )


def pin(x, y, r, z):
    center = (CENTER[0] + x, CENTER[1] - y)
    lathe(
        "Fluted fastener",
        center,
        [
            (r * 0.01, z, "brass"),
            (r * 0.01, z + 2.2, "gold"),
            (r * 0.45, z + 2.2, "chamfer"),
            (r * 0.65, z + 1.5, "groove"),
            (r * 0.73, z + 1.6, "chamfer"),
            (r * 0.9, z + 1.8, "brass"),
            (r, z + 0.8, "bronze"),
            (r, z, "groove"),
        ],
        36,
    )


def leaf(x, y, tx, ty, gap, z, metal):
    path = []
    for i in range(40):
        t = i / 39
        path.append(
            (
                x + (tx - x) * t,
                y + (ty - y) * t + gap * sin(t * pi),
                0.2 + sin(pi * t) ** 0.8,
            )
        )
    stroke("Hammered leaves", path, 0.62, z, metal)


def crest():
    for v in (-1, 1):
        gem(0, v * 227, 24, 41, 6)
        lozenge("Star at the cusp", 0, v * 227, 0, 5.2, 17, 7, 1.05, ("gold", "chamfer"))
        for h in (-1, 1):
            leaf(0, 237 * v, 46 * h, 216 * v, v * 0.5, 6.0, "chamfer")
            leaf(0, 220 * v, 40 * h, 212 * v, v * 1.6, 5.2, "gold")
            leaf(0, 217 * v, 40 * h, 212 * v, -v * 1.4, 5.5, "brass")
            lozenge(
                "Gothic shoulder",
                h * 13,
                228 * v,
                h * v * 1.23,
                6,
                23,
                6.6,
                1.5,
                ("brass", "chamfer"),
            )
            for j in range(3):
                lozenge(
                    "Pendant florets",
                    h * (14.5 + j * 3.2),
                    v * (220 - j * 1.7),
                    h * v * 1.26,
                    4.5,
                    14,
                    7,
                    1.15,
                    ("gold", "chamfer"),
                )
            lozenge(
                "Shoulder base",
                h * 88,
                v * 158,
                0,
                14,
                46,
                4.1,
                2.4,
                ("brass", "chamfer"),
            )
            gem(h * 88, v * 158, 11.5, 29, 6)
            pin(h * 88, v * 136, 1.9, 4.65)
            for step in range(9):
                x, y, _ = curve((step + 1) * pi / 24 + 0.2, 5, 0)
                pin(x * 100 * h, y * 100 * v, 1.32, 4.65)


def clasp():
    # Bridge the windows with a raised stripe and a central die.
    verts, faces, colors = [], [], []
    profile = [
        (0, 4.2, "lapis"),
        (2.35, 4.2, "patina"),
        (2.9, 5, "gold"),
        (3.7, 5, "brass"),
        (4.7, 3.8, "groove"),
        (5.6, 3.6, "chamfer"),
        (6.2, 3.6, "bronze"),
        (7, 1.5, "groove"),
    ]
    metals = list(dict.fromkeys(m for _, _, m in profile))
    for side in [-1, 1]:
        for i, (y, z, m) in enumerate(profile):
            j = len(verts)
            verts.extend([point(-90, side * y, z), point(90, side * y, z)])
            if i:
                row = (j - 2, j - 1, j + 1, j)
                faces.append(row if side == 1 else row[::-1])
                colors.append(metals.index(profile[i - 1][2]))
    mesh("Midrail", verts, faces, metals, colors)
    lathe(
        "Onyx number die",
        CENTER,
        [
            (0.1, 5.9, "lapis"),
            (0.1, 7.3, "lapis"),
            (18.6, 7.3, "bronze"),
            (19, 8.4, "chamfer"),
            (19.6, 8.8, "gold"),
            (20.3, 8.8, "groove"),
            (20.9, 8.2, "groove"),
            (21.6, 8.3, "chamfer"),
            (22.4, 9.3, "gold"),
            (24, 9.3, "chamfer"),
            (25, 7.6, "brass"),
            (26, 5.5, "groove"),
            (26, 2, "bronze"),
            (0.1, 2, "groove"),
        ],
        160,
    )
    for sign in (-1, 1):
        for j in (-1, 1):
            leaf(sign * 12, j * 18, sign * 60, j * 5, -j * 3, 6, "gold")
            leaf(sign * 18, j * 16, sign * 66, j * 5, -j * 2, 5.5, "brass")
            leaf(sign * 24, j * 13, sign * 65, j * 5, -j * 4, 5.5, "chamfer")
            lozenge(
                "Spur",
                sign * 25,
                9 * j,
                sign * j * 1.90,
                5.5,
                24,
                6.2,
                1.7,
                ("gold", "brass"),
            )
        lozenge("Compass", sign * 31, 0, pi / 2, 8, 20, 7, 1, ("gold", "chamfer"))
        pin(sign * 46, 0, 2.4, 4.2)
        gem(sign * 87, 0, 22, 43, 6)
        pin(sign * 87, 0, 3, 9.5)
        gem(0, sign * 24, 9, 14, 8.6)


def plate():
    molding(
        "Milled and burnished surround",
        [
            (-0.9, -2, "groove"),
            (-0.9, 1.4, "chamfer"),
            (-0.2, 2.3, "gold"),
            (0.45, 2.3, "bronze"),
            (1.2, 2, "groove"),
            (1.8, 2.1, "chamfer"),
            (2.55, 4.5, "gold"),
            (3.75, 4.5, "brass"),
            (4.4, 3.2, "lapis"),
            (6.5, 3.2, "chamfer"),
            (7.15, 5.55, "gold"),
            (8.4, 5.55, "chamfer"),
            (9.5, 4, "brass"),
            (10.5, 2.7, "bronze"),
            (10.5, -2, "groove"),
        ],
    )
    for side in [-1, 1]:
        for k in range(-13, 14):
            if not k:
                continue
            lozenge(
                "Chased side",
                side * 88.6,
                9.7 * k,
                0,
                1.4,
                7.6,
                3.25,
                0.78,
                ("brass", "chamfer"),
            )
    crest()
    clasp()


def render(path, scale, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    palette()
    plate()
    camera = bpy.data.cameras.new("Portrait frame")
    camera.type = "ORTHO"
    camera.ortho_scale = 5
    obj = bpy.data.objects.new("Zenith", camera)
    obj.location = (0, 0, 7)
    bpy.context.collection.objects.link(obj)
    scene = bpy.context.scene
    scene.camera = obj
    world = bpy.data.worlds.new("Atelier")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.38, 0.44, 0.68, 1)
    bg.inputs["Strength"].default_value = 0.16
    scene.world = world
    area("Warm upper softbox", (-1.8, 2.1, 4.8), 390, 3.9, (1, 0.83, 0.63), (0, 0, 0))
    area("Edge light", (2.1, 1.4, 2.1), 114, 2, (0.64, 0.78, 1), (0, 1.3, 0))
    area("Brass return", (-2.6, -0.75, 1.4), 81, 1.8, (1, 0.7, 0.44), (0, 0, 0))
    area("Neutral bank", (1.6, -3.3, 4.1), 168, 4.1, (0.82, 0.86, 1), (0, 0, 0))
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.seed = 173
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "AgX"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.render.resolution_x = 200 * scale
    scene.render.resolution_y = 500 * scale
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = (
        "WEBP" if path.suffix == ".webp" else "PNG"
    )
    scene.render.image_settings.quality = 98
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument("--scale", type=int, choices=(1, 2, 3, 4), default=3)
    args = parser.parse_args()
    render(args.path.resolve(), args.scale, args.samples)
