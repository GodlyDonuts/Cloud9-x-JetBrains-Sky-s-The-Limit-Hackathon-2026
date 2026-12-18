"""Build the MĒTIS miniature. Optional Blender dependencies, see docs/ART.md.

The terrain shares coordinates with tools.relief. The angled camera sits lower.
The scale for terrain, stonework and timber is 100 game units to one scene unit.
No rendered pixel is a player location, collision boundary or path estimate.
"""

from __future__ import annotations

import argparse
from math import sin, cos, pi, tau
from pathlib import Path
from random import Random

import bpy
import numpy as np
from scipy.spatial import cKDTree

from tools import relief
from tools.relief import (
    LOWER,
    UPPER,
    NEXUS,
    ROADS,
    RIVER,
    MATS,
    Mesh,
    look,
    rgb,
    smooth,
    sun,
    load,
)

QUARTER = pi / 4


def palette():
    """Local material contrast keeps the landmarks visible at projector size."""
    relief.palette()
    for name, series in (
        ("ground", "395757 476a66 597c68 839469 96a464"),
        ("basalt", "1e2b3d 293c55 475967 68737e 9c9a86"),
        ("pine", "122726 14392a 235339 496741 6e8a52 a2a259"),
        ("lane", "635b50 746b5a 817565 918469 a19370"),
        ("paver", "7a6e63 8e816e aa9a81 b7a68d c4b390"),
        ("bluff", "19283c 243847 384652 57686a 788d86"),
        ("patch", "3d5d53 547661 65794c 809762 b8ad67"),
    ):
        for i, code in enumerate(series.split()):
            look(f"{name}{i}", code, 0.14, 0.61)
    look("bone", "e4d4af", 0.20, 0.48)
    look("stone", "b6a98e", 0.23, 0.61)
    look("sienna", "96623b", 0.32, 0.51)
    look("oxide", "394955", 0.43, 0.36)
    look("wire", "f3bd67", 0.70, 0.23, 0.17)
    look("edge", "ffd987", 0.54, 0.27, 0.25)
    look("signal blue", "75dcff", 0.25, 0.30, 1.00)
    look("signal red", "ff9c5d", 0.28, 0.31, 1.08)
    look("spark", "ffe8a4", 0.11, 0.23, 1.35)
    look("pool", "1a6579", 0.29, 0.29, 0.10)
    look("wave", "98e0e0", 0.40, 0.21, 0.36)
    look("foam", "dffbff", 0.11, 0.36, 0.46)
    look("copper", "a27546", 0.61, 0.39)
    look("rim", "e9c48a", 0.51, 0.37)
    for name in (
        "pool",
        "stone",
        "bone",
        "wire",
        "rim",
        *[f"paver{i}" for i in range(5)],
    ):
        surface(name)


def surface(name):
    """Enamel in the river, etched marble in the lanes."""
    tree = MATS[name].node_tree
    bsdf = tree.nodes["Principled BSDF"]
    water = name == "pool"
    xyz = tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"]

    def noise(scale, roughness):
        tex = tree.nodes.new("ShaderNodeTexNoise")
        tree.links.new(xyz, tex.inputs["Vector"])
        tex.inputs["Scale"].default_value = scale
        tex.inputs["Roughness"].default_value = roughness
        tex.inputs["Detail"].default_value = 5.0
        return tex.outputs["Fac"]

    if water:
        ramp = tree.nodes.new("ShaderNodeValToRGB")
        a, b = ramp.color_ramp.elements
        a.position = 0.23
        b.position = 0.79
        a.color = rgb("07435c")
        b.color = rgb("95e7d4")
        ramp.color_ramp.elements.new(0.50).color = rgb("1c8798")
        tree.links.new(noise(0.22, 0.61), ramp.inputs[0])
        tree.links.new(ramp.outputs[0], bsdf.inputs["Base Color"])
    bump = tree.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.18 if water else 0.09
    bump.inputs["Strength"].default_value = 0.57 if water else 0.52
    tree.links.new(noise(1.9 if water else 3.1, 0.60), bump.inputs["Height"])
    tree.links.new(bump.outputs[0], bsdf.inputs["Normal"])


class Ground:
    def __init__(self, directory, n):
        records = load(directory, "navgraph/nav_nodes.csv")
        x, y, z, shade, density = relief.survey(records, n)
        self.sites = load(directory, "manifests/building_positions.csv")
        self.units = n / 150
        self.n = n
        self.roads = cKDTree(np.vstack(ROADS))
        self.water = cKDTree(RIVER)
        self.pits = cKDTree([LOWER, UPPER])
        self.centers = cKDTree(NEXUS)
        self.buildings = cKDTree(
            [(float(e["x"]) / 100, float(e["y"]) / 100) for e in self.sites]
        )
        self.edge = np.minimum.reduce((x, y, 150 - x, 150 - y))
        z = z.copy()
        # Increase the physical relief while leaving flat paths and water flat.
        z += np.maximum(z - 0.86, 0) * 0.47
        phase = (
            np.sin(x * 0.56) * np.cos(y * 0.39) * 1.19
            + np.sin(x * 1.39 + y * 0.45) * 0.39
            + np.cos(x * 5.42 - y * 0.86) * 0.22
        )
        cut = self.edge - phase
        # Carve a bevel below the terrain. Only the survey's outer margin
        # is affected. The corners and court foundations remain supported.
        z -= smooth((3.51 - cut) / 3.1) * (1.54 + np.abs(phase))
        shade = np.where(cut < 2.6, 10 + np.remainder(shade, 5), shade)
        self.xyz = (x, y, z, shade, density)
        self.z = z
        self.density = density
        self.shade = shade

    def at(self, x, y):
        i = min(self.n, max(0, round(y * self.units)))
        j = min(self.n, max(0, round(x * self.units)))
        return self.z[i, j]

    def distances(self, xy):
        return [
            t.query(xy)[0]
            for t in (self.roads, self.water, self.pits, self.centers, self.buildings)
        ]


def ledge(mesh, p, base, h, r, theta, rng, mat, top=None, sides=6):
    """Irregular courses taper and drift in a single direction, like cleaved rock."""
    x, y = p
    drift = 0.15 * r * rng.random()
    ring = [
        (cos(a) * b, sin(a) * b)
        for a, b in (
            (tau * i / sides + theta, r * rng.uniform(0.76, 1.09)) for i in range(sides)
        )
    ]
    refs = [rng.uniform(0.79, 1.08) for _ in ring]
    last = None
    for fac, step in ((1.1, 0), (1.0, 0.67), (0.84, 1.0)):
        loop = mesh.ring(
            [
                (x + fac * dx + drift * step, y + fac * dy, base + h * rise * step)
                for (dx, dy), rise in zip(ring, refs)
            ]
        )
        if last is not None:
            mesh.bridge(last, loop, mat)
        last = loop
    mesh.face(last, top or mat)


def border():
    """A broken contour at the edge of the cut stone, with fine brass strata."""
    rng = Random(613)
    mesh = Mesh("Cut edge")
    perimeter = []
    for side in range(4):
        for t in np.linspace(0, 150, 148, endpoint=False):
            x, y = [(t, 0), (150, t), (150 - t, 150), (0, 150 - t)][side]
            perimeter.append((x, y))
            r = rng.uniform(0.65, 1.73)
            depth = rng.uniform(-4.6, -2.2)
            n = rng.randrange(4, 8)
            ledge(
                mesh,
                (x, y),
                depth,
                rng.uniform(-0.32, 1.54) - depth,
                r,
                rng.uniform(0.1, 1.4),
                rng,
                "bluff" + str(rng.randrange(4)),
                "bluff" + str(rng.randrange(1, 5)),
                n,
            )
    # Projecting shelves break up the sheer edge of the lower slopes.
    # The same border is seen from directly overhead in the survey.
    for side in range(4):
        for t in np.linspace(0, 150, 489, endpoint=False):
            cov = (
                sin(t * 0.33 + side) * 0.51
                + sin(t * 0.908) * 0.13
                + cos(t * 1.68 + side * 0.35) * 0.13
            )
            spread = max(0.53, 2.11 + cov)
            dist = rng.uniform(0.37, spread + 0.36) * min(
                (t + 5) / 12, (155 - t) / 12, 1
            )
            x, y = [
                (t, -dist),
                (150 + dist, t),
                (150 - t, 150 + dist),
                (-dist, 150 - t),
            ][side]
            depth = rng.uniform(-5.03, -3.51)
            top = 1.4 - 1.5 * dist + rng.uniform(-1.56, 0.87) + cov * 0.76
            r = rng.uniform(0.39, 1.15)
            hue = rng.choice((0, 1, 1, 2, 2, 3))
            ledge(
                mesh,
                (x, y),
                depth,
                max(0.26, top - depth),
                r,
                rng.uniform(0, 2),
                rng,
                "basalt" + str(hue),
                "bluff" + str(hue + 1),
                rng.randrange(4, 7),
            )
    prev = None
    for radius, height, surface_name in (
        (0.98, -4.61, "ink"),
        (0.99, -4.39, "slate"),
        (0.99, -4.28, "wire"),
        (0.989, -4.19, "ink"),
        (0.997, -3.1, "slate"),
        (0.998, -2.7, "copper"),
        (1, -0.5, "basalt0"),
    ):
        loop = mesh.ring(
            [
                (75 + (x - 75) * radius, 75 + (y - 75) * radius, height)
                for x, y in perimeter
            ]
        )
        if prev is not None:
            mesh.bridge(prev, loop, surface_name)
        prev = loop
    mesh.finish()


def arc_path(point, a0, a1, r, z, n=72):
    x, y = point
    return [(x + r * cos(a), y + r * sin(a), z) for a in np.linspace(a0, a1, n)]


def drum(mesh, xy, angle, radius, width, span, z, h, mat):
    """A sector of a round wall with a cap and cut stone on both sides."""
    outer = radius + width * 0.5
    inner = radius - width * 0.5
    x, y = xy
    p = [
        (x + r * cos(a), y + r * sin(a))
        for r, a in (
            (inner, angle - 0.5 * span),
            (outer, angle - 0.5 * span),
            (outer, angle + 0.5 * span),
            (inner, angle + 0.5 * span),
        )
    ]
    base = mesh.ring([(u, v, z) for u, v in p])
    cap = mesh.ring([(u, v, z + h) for u, v in p])
    mesh.bridge(base, cap, mat)
    mesh.face(cap, mat)


def cliffs(ground):
    rng = Random(75)
    ridge = Mesh("Fissures and scree")
    points = np.random.default_rng(75).uniform(1.8, 148.2, size=(10700, 2))
    road, water, pit, base, site = ground.distances(points)
    for n, (x, y) in enumerate(points):
        z = ground.at(x, y)
        if road[n] < 4.5 or site[n] < 2 or base[n] < 17.5 or pit[n] < 7.3:
            continue
        if z > 1.24:
            stone = rng.randrange(4)
            r = rng.uniform(0.37, 0.99)
            # Narrow fluted seams in slate on the unsampled ridges.
            h = rng.uniform(0.29, 1.44)
            ledge(
                ridge,
                (x, y),
                z - h - 0.3 + r * 0.9,
                h + 0.66 * r,
                r,
                rng.uniform(-0.35, 0.35),
                rng,
                "bluff" + str(stone),
                "basalt" + str(min(stone + 1, 4)),
                rng.randrange(4, 7),
            )
        elif z > 0.02 and (water[n] < 5 or rng.random() < 0.10):
            r = rng.uniform(0.12, 0.52)
            rock = rng.randrange(3)
            ledge(
                ridge,
                (x, y),
                z - 0.42 * r,
                1.46 * r,
                r,
                rng.random() * pi,
                rng,
                "bluff" + str(rock),
                "bluff" + str(rock + 1),
                5,
            )
    ridge.finish()


def estuary(ground):
    rng = Random(33)
    mesh = Mesh("River, rapids and carved pits")
    mesh.face(
        mesh.ring([(5, 5, -0.02), (145, 5, -0.02), (145, 145, -0.02), (5, 145, -0.02)]),
        "pool",
    )
    for i in range(3000):
        j = rng.randrange(6, len(RIVER) - 8)
        x, y = RIVER[j]
        dx, dy = (RIVER[j + 1] - RIVER[j - 1]) * 2
        d = rng.uniform(-4.65, 4.65)
        x += dy * d
        y -= dx * d
        if ground.at(x, y) > -0.06:
            continue
        # Sinuous flecks catch the light instead of a perfectly flat channel.
        sparkle = abs(d) > 3.2 or rng.random() < 0.11
        length = rng.uniform(0.20, 1.49) if sparkle else rng.uniform(0.12, 1.14)
        positions = []
        for t in [0, 0.5, 1]:
            f = length * t
            positions.append(
                (
                    x + f * dx + 0.13 * t * (1 - t),
                    y + f * dy + 0.07 * t,
                    0.002 + 0.016 * rng.random(),
                )
            )
        mesh.road(
            positions,
            rng.uniform(0.03, 0.144) if sparkle else rng.uniform(0.02, 0.075),
            "foam" if sparkle else "wave",
        )
    for site, opening in [(UPPER, -1.37), (LOWER, 1.79)]:
        first, last = opening + 1.0, opening + tau - 1.0
        # Concentric recessed steps. Their increasingly narrow rings mark the
        # pit mouth without changing the surveyed objective location.
        for n, r, z, w, mat in (
            (28, 6.2, 0.04, 1.1, "basalt4"),
            (31, 6.9, 0.45, 0.79, "stone"),
            (31, 7.5, 1.06, 0.63, "stone"),
            (34, 8.18, 1.84, 1.2, "rim"),
        ):
            step = (last - first) / n
            for i in range(n):
                a = first + (i + 0.5) * step
                plinth = (cos(a - opening - pi) + 1) / 2
                dh = 0.6 * plinth if z > 1 else 0.10
                height = dh + 0.65 + rng.uniform(-0.05, 0.09)
                drum(
                    mesh,
                    site,
                    a,
                    r,
                    w,
                    0.99 * step,
                    -0.15,
                    z + height,
                    mat if i % 3 or z < 0.3 else "paver3",
                )
                if r > 7:
                    drum(
                        mesh,
                        site,
                        a,
                        r,
                        w * 1.01,
                        0.97 * step,
                        z + height - 0.15,
                        0.12,
                        "edge",
                    )
        for j, a in enumerate(np.linspace(first, last, 18)):
            x = site[0] + 8.21 * cos(a)
            y = site[1] + 8.21 * sin(a)
            h = (
                3.35 if j in (0, 17) else 2.45 + 1.9 * (cos(a - opening - pi) + 1) / 2
            ) + rng.uniform(-0.12, 0.10)
            mesh.cylinder(x, y, -0.1, 0.67, h, "bluff3", 7, 0.43, a)
            mesh.cylinder(x, y, h - 0.32, 0.55, 0.23, "bone", 7, 0.58, a)
            mesh.cylinder(x, y, h - 0.09, 0.58, 0.22, "edge", 7, 0.38, a)
            if j in (0, 17):
                mesh.cylinder(x, y, h + 0.13, 0.33, 1.45, "spark", 5, 0.03, a)
        for z, r, w, m in ((0.09, 5.6, 0.115, "wire"), (0.058, 5.05, 0.06, "edge")):
            mesh.road(arc_path(site, first, last, r, z), w, m)
    mesh.finish()


def trees(ground):
    """Miniature cedar stands leave the three roads and both pits unobscured."""
    rng = Random(1013)
    mesh = Mesh("Cedar and juniper")
    points = np.random.default_rng(614).uniform(1.1, 148.9, size=(33000, 2))
    road, water, pit, base, site = ground.distances(points)
    n = ground.n + 1
    used = np.zeros((n, n), bool)
    planted = 0
    for k, (x, y) in enumerate(points):
        a, b = round(ground.units * y), round(ground.units * x)
        z = ground.z[a, b]
        if (
            used[a, b]
            or road[k] < 3.98
            or site[k] < 2.55
            or base[k] < 18
            or pit[k] < 9.24
            or z < 0.34
        ):
            continue
        chance = ground.density[a, b] * 0.89
        if min(x, y, 150 - x, 150 - y) < 3:
            chance += 0.30
        if 0.35 < z < 1.33 and water[k] > 5.15:
            chance += 0.035
        if rng.random() > chance:
            continue
        planted += 1
        t = round(0.59 * ground.units)
        used[max(a - t, 0) : a + t + 1, max(b - t, 0) : b + t + 1] = True
        hue = rng.choices((0, 1, 2, 3), (19, 37, 30, 14))[0]
        if sin(x * 0.29) + cos(y * 0.51) > 1.22:
            hue = min(3, hue + 1)
        height = rng.uniform(1.28, 4.37)
        if z < 1.0 and road[k] < 7:
            height *= 0.68
        z -= 0.5
        lean = rng.uniform(-0.29, 0.29)
        theta = rng.uniform(0, tau)
        for shift, rise, r, v in (
            (0.09, 0.52, 0.23, 0),
            (0.31, 0.49, 0.182, 1),
            (0.52, 0.48, 0.13, 2),
        ):
            head = mesh.ring([(x + lean, y, z + height * (shift + rise))])[0]
            skirt = []
            for j in range(10):
                angle = theta + j * tau / 10
                stretch = r * height * (0.62 if j % 2 else 1) * rng.uniform(0.85, 1.20)
                q = shift + 0.09 * (j % 2)
                skirt.append(
                    (
                        x + shift * lean + stretch * cos(angle),
                        y + stretch * sin(angle),
                        z + height * q,
                    )
                )
            ring = mesh.ring(skirt)
            for j in range(10):
                mesh.face((ring[j - 1], ring[j], head), "pine" + str(hue + v))
            theta += 0.37
    print("Trees", planted, flush=True)
    mesh.finish()


def precincts():
    from tools.citadels import citadels

    m = Mesh("Both citadels")
    citadels(m, NEXUS, look)
    m.finish()


def span(mesh, xy, u, v, w, z, h, mat):
    """One raised rectangular slab oriented along the tangent u."""
    x, y = xy
    dx, dy = u
    corners = [
        (x + a * dx - b * dy, y + a * dy + b * dx)
        for a, b in ((-v, -w), (v, -w), (v, w), (-v, w))
    ]
    lo = mesh.ring([(a, b, z) for a, b in corners])
    hi = mesh.ring([(a, b, z + h) for a, b in corners])
    mesh.bridge(lo, hi, mat)
    mesh.face(hi, mat)


def paths(ground):
    mesh = Mesh("Ribbons of limestone")
    rng = Random(49)
    for idx, path in enumerate(ROADS):
        vectors = np.gradient(path, axis=0)
        vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
        normals = np.column_stack((-vectors[:, 1], vectors[:, 0]))
        paving = ground.centers.query(path)[0]
        water = ground.water.query(path)[0]
        span_bridge = idx == 1

        def height(i):
            base = max(0.57, ground.at(*path[i]) + 0.083)
            return base + 1.25 * smooth((9.8 - water[i]) / 7.9) if span_bridge else base

        heights = [height(j) for j in range(len(path))]
        mesh.road([(*p, heights[j] - 0.037) for j, p in enumerate(path)], 3.85, "stone")
        for i in range(2, len(path) - 5, 4):
            if paving[i] < 6:
                continue
            x, y = path[i]
            u = vectors[i]
            # A staggered route of irregularly spaced flagstones leads the eye.
            rise = rng.uniform(0.004, 0.032)
            for j in (-1, 0, 1):
                cx, cy = path[i] + normals[i] * (j * 1.09)
                z = heights[i] + rise
                length = rng.uniform(0.45, 0.50)
                span(
                    mesh,
                    (cx, cy),
                    u,
                    length,
                    0.517,
                    z - 0.19,
                    0.21,
                    "paver" + str(rng.choices([0, 1, 2, 3, 4], [2, 7, 15, 17, 5])[0]),
                )
        for direction in (-1, 1):
            for offset, width, rise, color in (
                (1.73, 0.095, 0.04, "wire"),
                (1.99, 0.25, 0.012, "sienna"),
                (2.16, 0.08, 0.034, "edge"),
            ):
                course = path + normals * direction * offset
                mesh.road(
                    [(*xy, h + rise) for xy, h in zip(course, heights)], width, color
                )
            if not span_bridge:
                continue
            # The short raised crossing has two delicate gold parapets.
            zone = [i for i in range(len(water)) if water[i] < 7.6]
            track = path + normals * direction * 1.90
            for z, width, col in ((0.32, 0.44, "bone"), (0.78, 0.27, "wire")):
                mesh.road([(*track[i], heights[i] + z) for i in zone], width, col)
            for i in zone[2:-1:6]:
                x, y = track[i]
                mesh.cylinder(x, y, -0.3, 0.3, heights[i] + 1.09, "stone", 8, 0.24)
                mesh.cylinder(x, y, heights[i] + 0.79, 0.36, 0.31, "edge", 8, 0.16)
            for end in (zone[2], zone[-2]):
                x, y = track[end]
                mesh.cylinder(x, y, -0.15, 0.38, 2.18, "stone", 6, 0.32)
                mesh.cylinder(x, y, 2, 0.38, 0.28, "wire", 6, 0.34)
                mesh.cylinder(x, y, 2.28, 0.2, 0.71, "spark", 6, 0.02)
    mesh.finish()


def spire(m, x, y, z, height, scale, signal, stone):
    for level, r1, r2, h, mat in (
        (-0.11, 1.42, 1.28, 0.26, "bluff2"),
        (0.15, 1.28, 1.11, 0.06, "wire"),
        (0.21, 0.98, 0.7, 0.32, stone),
        (0.53, 0.76, 0.83, 0.045, "copper"),
        (0.575, 0.76, 0.89, 0.05, "wire"),
        (0.625, 0.76, 0.62, 0.14, "oxide"),
        (0.765, 0.93, 0.87, 0.048, "edge"),
        (0.81, 0.81, 0.22, 0.26, stone),
        (1.07, 0.32, 0.11, 0.08, "wire"),
        (1.15, 0.11, 0.01, 0.13, signal),
    ):
        m.cylinder(
            x, y, z + height * level, r1 * scale, h * height, mat, 8, r2 * scale, pi / 8
        )
    for j in range(6):
        angle = tau * j / 6
        u = x + 0.7 * scale * cos(angle)
        v = y + 0.7 * scale * sin(angle)
        m.cylinder(
            u,
            v,
            z + height * 0.625,
            0.152 * scale,
            height * 0.16,
            signal,
            5,
            0.106 * scale,
            angle,
        )
        m.cylinder(
            x + scale * 0.85 * cos(angle),
            y + scale * 0.85 * sin(angle),
            z + height * 0.19,
            0.177 * scale,
            height * 0.37,
            "rim",
            5,
            0.092 * scale,
            angle,
        )


def turrets(ground):
    m = Mesh("Brazen towers")
    for e in ground.sites:
        x, y = float(e["x"]) / 100, float(e["y"]) / 100
        signal = "signal blue" if e["team"] == "100" else "signal red"
        stone = "bone" if e["team"] == "100" else "rim"
        z = max(ground.at(x, y) + 0.09, 0.79)
        tower = e["b"] == "TOWER_BUILDING"
        if tower:
            spire(m, x, y, z, 4.89, 1.2, signal, stone)
        else:
            m.cylinder(x, y, z - 0.21, 1.93, 0.49, "oxide", 10, 1.87)
            m.cylinder(x, y, z + 0.28, 1.87, 0.24, "wire", 10, 1.63)
            m.cylinder(x, y, z + 0.52, 1.21, 0.77, stone, 8, 1.04)
            m.cylinder(x, y, z + 1.29, 1.09, 0.29, "edge", 8, 1.21)
            m.cylinder(x, y, z + 1.58, 0.83, 1.56, signal, 5, 0.075, QUARTER)
        for r in (1.89, 2.13):
            m.road(arc_path((x, y), 0, tau, r, z + 0.03, 28), 0.132, "edge")
    m.finish()


def courts(ground):
    m = Mesh("Gatehouses and steps")
    rng = Random(990)
    for team, (x, y) in enumerate(NEXUS):
        face = pi * team
        stone = "stone" if team else "bone"
        cap = "rim" if team else "silver"
        signal = "signal red" if team else "signal blue"
        # Carry the paving clear through an open ring of three gates.
        for z, r, w, mat in (
            (0.70, 16.8, 0.18, "wire"),
            (0.72, 15.8, 0.08, "rim"),
            (0.74, 15.3, 0.29, "copper"),
            (0.72, 12.6, 0.12, "wire"),
            (0.71, 11.5, 0.35, "rim"),
            (0.72, 10.9, 0.18, "edge"),
            (0.72, 7.1, 0.16, "rim"),
            (0.72, 8, 0.1, "wire"),
        ):
            a0, a1 = (-0.66, pi / 2 + 0.66) if r > 13.7 else (0, tau)
            m.road(arc_path((x, y), a0 + face, a1 + face, r, z, 110), w, mat)
        for i in range(64):
            a = i * tau / 64
            drum(
                m,
                (x, y),
                a,
                9.2,
                2.8 if i % 4 == 0 else 0.92,
                0.014,
                0.685,
                0.06,
                "edge",
            )
        for i in range(33):
            a = face + QUARTER + (i - 16) * 0.086
            if min(abs(a - face - d) for d in (0, QUARTER, pi * 0.5)) < 0.175:
                continue
            drum(
                m,
                (x, y),
                a,
                14,
                2.25,
                0.080,
                0.656,
                0.043,
                "bluff2" if i % 2 else "bluff3",
            )
        for i in range(6):
            a = face + QUARTER + (i % 3 - 1) * 0.91
            a += 0.2 if i < 3 else -0.2
            u, v = x + 19.99 * cos(a), y + 19.99 * sin(a)
            spire(m, u, v, 0.7, 4.4, 1.06, signal, stone)
        for lo, hi in [(-0.69, -0.31), (0.074, 0.592), (0.977, 1.512), (1.88, 2.275)]:
            n = round(15 * (hi - lo))
            step = (hi - lo) / n
            for j in range(n):
                a = face + lo + (j + 0.5) * step
                drum(m, (x, y), a, 19.8, 1.85, step, 0.42, 2.26, stone)
                drum(m, (x, y), a, 19.8, 2.1, step, 2.66, 0.37, "wire")
                drum(m, (x, y), a, 19.8, 1.99, step, 3.03, 0.3, cap)
                drum(m, (x, y), a, 19.8, 1.76, step * 0.54, 3.33, 0.52, stone)
                drum(m, (x, y), a, 19.8, 1.8, step * 0.56, 3.85, 0.13, "rim")
            for a in (face + lo, face + hi):
                u, v = x + 19.8 * cos(a), y + 19.8 * sin(a)
                m.cylinder(u, v, 0.54, 0.81, 3.9, stone, 8, 0.63)
                m.cylinder(u, v, 4.44, 0.88, 0.35, "edge", 8, 0.72)
                m.cylinder(u, v, 4.79, 0.77, 1.99, "oxide", 8, 0.01)
                m.cylinder(u, v, 6.78, 0.12, 0.36, "wire", 5, 0.02)
        for j in range(44):
            a = face + QUARTER + rng.choice((-1, 1)) * rng.uniform(0.45, 2.97)
            r = rng.uniform(9.4, 17.0)
            u, v = x + r * cos(a), y + r * sin(a)
            if (
                min(u, v, 150 - u, 150 - v) < 1.5
                or ground.roads.query((u, v))[0] < 4.05
            ):
                continue
            h = 0.88 + rng.random() * 2.08
            span(m, (u, v), (cos(a), sin(a)), 0.98, 0.76, 0.5, h, stone)
            span(m, (u, v), (cos(a), sin(a)), 1.0, 0.79, 0.45 + h, 0.16, "wire")
            m.cylinder(u, v, h + 0.52, 1.36, 1.57, "oxide", 4, 0.035, a + QUARTER)
    m.finish()


def lantern(name, location, intensity, radius, color):
    """Bounce light off the gatehouses and a low side light along the bank."""
    data = bpy.data.lights.new(name, "POINT")
    data.energy = intensity
    data.color = rgb(color)[:3]
    data.shadow_soft_size = radius
    lamp = bpy.data.objects.new(name, data)
    lamp.location = location
    bpy.context.collection.objects.link(lamp)


def render(args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = args.samples
    scene.cycles.seed = 851
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    scene.render.threads_mode = "FIXED"
    scene.render.threads = args.threads
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = args.width
    scene.render.resolution_y = (
        args.width if args.overhead else round(args.width * 2 / 3)
    )
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.39
    world = bpy.data.worlds.new("Morning over the valley")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = rgb("9eb0c8")
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.68
    scene.world = world
    relief.camera(scene, args.overhead)
    if not args.overhead:
        from mathutils import Vector

        delta = Vector((-220, -220, 174))
        scene.camera.location = delta + Vector((75, 75, 0.8))
        scene.camera.rotation_euler = (-delta).to_track_quat("-Z", "Y").to_euler()
    sun("Low sun", 11.4, (16, 4, 6.8), "ffce86", 3.5)
    sun("North window", 1.92, (-16, -3, 12), "b9e4ff", 17.0)
    sun("Rim", 2.5, (4, 18, 6.6), "ffd4a2", 6.0)
    lantern("Western horizon", (124, 20, 8), 17900, 3.6, "ffad46")
    lantern("Northern court", (116, 124, 14), 11600, 4.3, "ffe0aa")
    lantern("Sun on the ridge", (116, 47, 11), 22400, 2.25, "ffb246")
    lantern("Blue hour", (36, 95, 10), 7100, 5.9, "8ccacd")
    lantern("Southern court", (13, -5, 16), 13600, 4.9, "caeaff")
    palette()
    land = Ground(args.directory, args.grid)
    relief.landscape(land.xyz)
    border()
    cliffs(land)
    estuary(land)
    trees(land)
    paths(land)
    courts(land)
    turrets(land)
    precincts()
    scene.render.image_settings.file_format = (
        "WEBP" if args.output.suffix == ".webp" else "PNG"
    )
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.quality = 97
    scene.render.filepath = str(args.output.resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--width", type=int, default=2460)
    parser.add_argument("--samples", type=int, default=26)
    parser.add_argument("--grid", type=int, default=700)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--overhead", action="store_true")
    render(parser.parse_args())
