"""Render original editorial cartography for the draft and film room.

The geometry is built from the open navigation-cell survey and building manifest
in MOVEMENT.md. Zero samples are sculpted up to make route boundaries legible.
They are not measured height or pathfinding data. Roads, vegetation, light,
inlays and architecture are illustrative. No game artwork or meshes are used.

Optional isolated renderer. See docs/ART.md for dependencies and make commands.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import math
from math import cos, sin, pi, tau
from pathlib import Path
import random
import sys

import bpy
import numpy as np
from mathutils import Vector
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from metis.movement import DIGESTS  # noqa: E402

# XY units of 100 LoL game units, Z purely artistic. The surveyed map and
# objective coordinates stay exactly fixed between orthographic projections.
UPPER = (50, 104.70)
LOWER = (98.60, 44.10)
NEXUS = [(14.5, 14.5), (134.6, 134.6)]
RNG = random.Random(27)
MATS = {}


def load(directory, name):
    path = directory / Path(name).name
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != DIGESTS[name]:
        raise ValueError("Unrecognized release " + name)
    return list(csv.DictReader(content.decode("utf-8-sig").splitlines()))


def smooth(x):
    t = np.clip(x, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def rgb(hex_color):
    srgb = [int(hex_color[k : k + 2], 16) / 255 for k in (0, 2, 4)]
    return tuple(
        v / 12.92 if v < 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in srgb
    ) + (1.0,)


def look(name, color, metal=0.0, rough=0.55, emission=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    node = m.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value = rgb(color)
    node.inputs["Roughness"].default_value = rough
    node.inputs["Metallic"].default_value = metal
    if emission:
        node.inputs["Emission Color"].default_value = rgb(color)
        node.inputs["Emission Strength"].default_value = emission
    MATS[name] = m


def palette():
    look("slate", "172332", 0.45, 0.30)
    look("trim", "e4af56", 0.64, 0.35, 0.09)
    look("dark brass", "7e552a", 0.75, 0.38)
    look("verdigris", "427778", 0.65, 0.43)
    look("silver", "849fab", 0.48, 0.41)
    look("ink", "091727", 0.32, 0.4)
    look("water", "0a576e", 0.05, 0.73, 0.22)
    MATS["water"].node_tree.nodes["Principled BSDF"].inputs[
        "Specular IOR Level"
    ].default_value = 0.08
    look("water light", "6fb9c5", 0.22, 0.57, 0.11)
    look("agate", "63d4fc", 0.28, 0.31, 0.54)
    look("amber", "ff8148", 0.31, 0.29, 0.50)
    look("sandstone", "a08a6a", 0.3)
    look("chalk", "dfcfa8", 0.28)
    for label, swatches in {
        "ground": "325256 466561 51726b 557771 5f7970",
        "lane": "625e50 6a695b 797360 81765d 7b7e67",
        "basalt": "101e30 1a2d3c 223747 34505b 45626e",
        "pine": "092734 0e4146 0f3740 102f3e 154044 38705f",
    }.items():
        for j, color in enumerate(swatches.split()):
            look(label + str(j), color, 0.14, 0.62)


class Mesh:
    """Batch thousands of static elements into a few render objects."""

    def __init__(self, name):
        self.name = name
        self.vertices = []
        self.faces = []
        self.slots = {}
        self.labels = []

    def ring(self, points):
        start = len(self.vertices)
        self.vertices.extend(points)
        return range(start, len(self.vertices))

    def face(self, v, material):
        self.faces.append(tuple(v))
        self.labels.append(self.slots.setdefault(material, len(self.slots)))

    def bridge(self, bottom, top, mat):
        for i in range(len(bottom)):
            j = (i + 1) % len(bottom)
            self.face((bottom[i], bottom[j], top[j], top[i]), mat)

    def cylinder(self, x, y, z, r, h, mat, n=12, r2=None, theta=0.0):
        if r2 is None:
            r2 = r

        def loop(level, d):
            return self.ring(
                [
                    (
                        x + d * cos(tau * i / n + theta),
                        y + d * sin(tau * i / n + theta),
                        level,
                    )
                    for i in range(n)
                ]
            )

        a, b = loop(z, r), loop(z + h, r2)
        self.bridge(a, b, mat)
        self.face(b, mat)

    def road(self, xyz, width, mat):
        points = np.asarray(xyz)
        dir = np.gradient(points[:, :2], axis=0)
        normals = np.column_stack([-dir[:, 1], dir[:, 0], np.zeros(len(dir))])
        delta = normals / np.linalg.norm(normals, axis=1, keepdims=True) * width * 0.5
        a = self.ring((points - delta).tolist())
        b = self.ring((points + delta).tolist())
        for i in range(1, len(a)):
            self.face((a[i - 1], a[i], b[i], b[i - 1]), mat)

    def finish(self):
        if not self.vertices:
            return
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.vertices, [], self.faces)
        for key in self.slots:
            mesh.materials.append(MATS[key])
        mesh.polygons.foreach_set(
            "material_index", np.array(self.labels, dtype="int32")
        )
        mesh.update()
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        print(self.name, len(mesh.polygons), "faces", flush=True)


def spline(points, step=0.25):
    p = np.asarray(points, dtype=float)
    length = np.r_[0, np.linalg.norm(np.diff(p, axis=0), axis=1).cumsum()]
    return CubicSpline(length, p, bc_type="natural")(np.arange(0, length[-1], step))


TOP = spline(
    [
        (15, 15),
        (11, 20),
        (12, 41),
        (11, 67),
        (10, 101),
        (12, 117),
        (18, 129),
        (29, 136),
        (50, 139),
        (76, 138),
        (106, 137),
        (131, 135),
    ]
)
BOT = TOP[:, ::-1].copy()
MID = spline(
    [(13, 13), (34, 34), (60, 60.7), (75, 75), (90, 89.2), (112, 112), (135, 135)]
)
RIVER = spline(
    [
        (19, 129),
        (30, 117),
        (37, 106),
        (42, 98),
        (51, 95),
        (60, 90),
        (70, 80),
        (77, 72),
        (88, 62),
        (100, 56),
        (108, 50),
        (112, 40),
        (120, 30),
        (131, 20),
    ]
)
ROADS = [TOP, MID, BOT]


def survey(points, n):
    x, y = np.meshgrid(np.linspace(0, 150, n + 1), np.linspace(0, 150, n + 1))
    data = np.zeros((150, 150))
    for p in points:
        data[int(p["cell_j"]), int(p["cell_i"])] = int(p["position_count"])

    def field(mask, blur):
        return map_coordinates(
            gaussian_filter(mask.astype(float), blur),
            (y - 0.5, x - 0.5),
            order=3,
            mode="nearest",
        )

    def distance(points):
        grid = np.column_stack([x.ravel(), y.ravel()])
        return cKDTree(points).query(grid)[0].reshape(x.shape)

    def random_plane(k):
        return map_coordinates(
            random.normal(size=(k + 1, k + 1)),
            (y * k / 150, x * k / 150),
            order=3,
            mode="mirror",
        )

    random = np.random.default_rng(439)
    broad = random_plane(27)
    mid = random_plane(75)
    grain = random_plane(193)
    grit = random_plane(327)
    texture = broad * 0.50 + mid * 0.26 + grain * 0.16 + grit * 0.08
    flatness = field(data > 0, 0.70)
    height = 1.0 - field(data > 0, 2.6)
    edge = np.minimum.reduce([x, y, 150 - x, 150 - y])
    base = np.minimum(np.hypot(x - 14, y - 14), np.hypot(x - 135, y - 135))
    pit = np.minimum(
        np.hypot(x - UPPER[0], y - UPPER[1]), np.hypot(x - LOWER[0], y - LOWER[1])
    )
    road = distance(np.concatenate(ROADS))
    river = distance(RIVER)
    lane = smooth((5.7 - road + 0.48 * mid) / 2.3)
    banks = np.minimum(river - 4.24 + texture * 1.08, pit - 6.85)
    cut = 1.0 - flatness
    cliff = smooth((cut - 0.23 + texture * 0.13 + 0.05 * grain) / 0.56)
    cliff *= (
        smooth((road - 3) / 2.7) * smooth((base - 21) / 7.0) * smooth((pit - 6.1) / 1.5)
    )
    cliff *= smooth((banks + 0.76) / 2.0)
    cliff *= smooth(edge / 2.75)
    bank = smooth((1.95 - banks) / 3.1)
    elevation = (1.62 + height * 1.49 + texture * 0.87 + grit * 0.23) * cliff
    ground = 0.52 + texture * 0.19 + 0.027 * grit
    ground = ground * (1 - lane) + 0.5 * lane
    ground = ground * (1 - smooth((23 - base) / 5)) + 0.67 * smooth((23 - base) / 5)
    z = ground + elevation - bank * 1.02
    z *= smooth((edge - 0.59) / 1.1)
    density = (
        smooth((cut - 0.30) / 0.54)
        * smooth((road - 5) / 2.3)
        * smooth((base - 23) / 7)
        * smooth((pit - 9) / 1.9)
        * smooth((edge - 2.5) / 3.5)
    )
    density *= np.clip(0.55 + 0.32 * broad + 0.27 * mid, 0.0, 1.0)
    color = np.rint(2.0 + 0.65 * broad + 0.49 * mid + 0.46 * grain + 0.42 * grit)
    color = np.clip(color, 0, 4).astype(int)
    material = np.where(lane > 0.45, 1, 0)
    material = np.where(base < 23.3, 2, material)
    material = np.where(cliff > 0.18, 2, material)
    shade = 5 * material + color
    shade = np.where((edge < 0.60), 15, shade)
    # An oval court at each end is cut into darker stone.
    shade = np.where((base < 22.8) & (edge > 1.3), 10 + np.minimum(3, color + 1), shade)
    return x, y, z, shade, density


def landscape(land):
    x, y, z, shade, density = land
    side = len(z)
    verts = np.column_stack((x.ravel(), y.ravel(), z.ravel()))
    i = np.arange(side * side).reshape(z.shape)[:-1, :-1].ravel()
    faces = np.column_stack((i, i + 1, i + side + 1, i + side))
    mesh = bpy.data.meshes.new("Survey")
    mesh.from_pydata(verts.tolist(), [], faces.tolist())
    materials = [
        key + str(i) for key in ("ground", "lane", "basalt") for i in range(5)
    ] + ["slate"]
    for m in materials:
        mesh.materials.append(MATS[m])
    mesh.polygons.foreach_set("material_index", shade[:-1, :-1].ravel().astype("int32"))
    mesh.update()
    bpy.context.collection.objects.link(bpy.data.objects.new("Survey", mesh))
    print("Survey", len(faces), "quads", flush=True)


def plinth():
    board = Mesh("Plinth")

    def border(d, h):
        return board.ring(
            [(d, d, h), (150 - d, d, h), (150 - d, 150 - d, h), (d, 150 - d, h)]
        )

    prev = border(1, -5.5)
    for d, h, m in [
        (0.25, -4.65, "ink"),
        (0.20, -4.25, "trim"),
        (0.20, -1.0, "slate"),
        (-0.23, -0.56, "dark brass"),
        (-0.23, -0.30, "trim"),
        (0.0, 0.0, "ink"),
        (0.28, 0.16, "trim"),
        (0.47, 0.06, "slate"),
    ]:
        r = border(d, h)
        board.bridge(prev, r, m)
        prev = r
    # Level water is visible only in the channels cut into the survey mesh.
    board.face(border(2.0, -0.02), "water")
    board.finish()


def close_materials():
    """Cast stone with a mottled enamel surface at the scale of the river."""
    for name, mat in MATS.items():
        tree = mat.node_tree
        node = tree.nodes["Principled BSDF"]
        water = name == "water"
        ground = name.startswith("ground")
        stone = name.startswith("basalt")
        brass = name in ("trim", "dark brass")
        if not (water or ground or stone or brass or name == "water light"):
            continue
        if name == "water light":
            node.inputs["Base Color"].default_value = rgb("78b6b7")
            node.inputs["Emission Strength"].default_value = 0.0
            continue
        if water:
            node.inputs["Emission Strength"].default_value = 0.09
            node.inputs["Metallic"].default_value = 0.32
            node.inputs["Roughness"].default_value = 0.42
            node.inputs["Specular IOR Level"].default_value = 0.28
        xyz = tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"]

        def noise(f, d):
            n = tree.nodes.new("ShaderNodeTexNoise")
            tree.links.new(xyz, n.inputs["Vector"])
            n.inputs["Scale"].default_value = f
            n.inputs["Detail"].default_value = d
            n.inputs["Roughness"].default_value = 0.62
            return n.outputs[0]

        if ground or water:
            ramp = tree.nodes.new("ShaderNodeValToRGB")
            lo, hi = ramp.color_ramp.elements
            lo.position = 0.22
            hi.position = 0.79
            lo.color = rgb("092d44" if water else "18303e")
            hi.color = rgb("31898c" if water else "6e8274")
            tree.links.new(noise(0.27 if water else 0.46, 5.2), ramp.inputs[0])
            tree.links.new(ramp.outputs[0], node.inputs["Base Color"])
        bump = tree.nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = 0.048 if water or brass else 0.135
        bump.inputs["Strength"].default_value = 0.26 if brass else 0.63
        tree.links.new(noise(2.7 if water else 4.2, 3), bump.inputs["Height"])
        tree.links.new(bump.outputs[0], node.inputs["Normal"])


def details(land, buildings, close=False):
    _, _, z, _, density = land
    f = (len(z) - 1) / 150

    def level(x, y):
        j = int(round(y * f))
        i = int(round(x * f))
        return z[min(len(z) - 1, max(0, j)), min(len(z) - 1, max(0, i))]

    terrain = Mesh("River and roads")

    def inlay(line, width, elev, name, offset=0):
        d = np.gradient(line, axis=0)
        normal = np.column_stack((-d[:, 1], d[:, 0])) / np.linalg.norm(
            d, axis=1, keepdims=True
        )
        path = line + offset * normal
        terrain.road([(x, y, elev(x, y)) for x, y in path], width, name)

    for path in ROADS:

        def paving(x, y):
            return max(0.03, level(x, y) + 0.078)

        inlay(path, 2.8, paving, "sandstone")
        inlay(path, 0.125, lambda x, y: paving(x, y) + 0.03, "trim")
        for offset in (-2.3, 2.3):
            inlay(path, 0.19, lambda x, y: paving(x, y) + 0.05, "trim", offset)
        for i in range(10, len(path) - 5, 11):
            p = path[i]
            v = path[i + 1] - p
            d = np.array([-v[1], v[0]])
            begin = p - 6.0 * d
            end = p + 6.0 * d
            terrain.road(
                [(*begin, paving(*p) + 0.045), (*end, paving(*p) + 0.045)],
                0.105,
                "dark brass",
            )
    for _ in range(1380):
        i = RNG.randrange(15, len(RIVER) - 14)
        v = RIVER[i + 1] - RIVER[i]
        p = RIVER[i] + RNG.uniform(-19, 19) * np.array([-v[1], v[0]])
        if level(*p) > -0.04:
            continue
        end = p + v * RNG.uniform(0.9, 6)
        terrain.road(
            [(*p, 0), (*end, 0)],
            RNG.uniform(0.028, 0.094) * (0.4 if close else 1),
            "water light",
        )
    # Groups of shallow inlays follow local banks; their positions carry
    # no movement information. Leave the pit entrance and all lanes clear.
    for r in [-4.4, -3.89, 4.35, 4.93]:
        inlay(RIVER, 0.085, lambda x, y: 0.016, "water light", r)
    for location, open_angle in [(UPPER, -pi * 0.54), (LOWER, pi * 0.49)]:
        k = 26
        for j in range(k):
            a = open_angle + 1.15 + (tau - 2.3) * j / (k - 1)
            x = location[0] + 7.7 * cos(a)
            y = location[1] + 7.7 * sin(a)
            h = RNG.uniform(2.3, 3.6)
            terrain.cylinder(x, y, -0.1, 1.08, h, "basalt3", 7, 0.82, a)
            if close:
                terrain.cylinder(x, y, h - 0.18, 0.88, 0.25, "trim", 7, 0.86, a)
                terrain.cylinder(x, y, h + 0.07, 0.80, 0.12, "slate", 7, 0.61, a)
                terrain.cylinder(x, y, h + 0.19, 0.26, 0.07, "trim", 4, 0.23, pi / 4)
                if j in (0, k - 1):
                    terrain.cylinder(x, y, h + 0.26, 0.28, 1.1, "agate", 6, 0.01)
            else:
                terrain.cylinder(x, y, h - 0.13, 0.85, 0.12, "trim", 7, 0.85, a)
        for i in range(3):
            theta = [
                open_angle + 1.08 + s * (tau - 2.16) for s in np.linspace(0, 1, 80)
            ]
            r = 4.85 + 0.61 * i
            terrain.road(
                [
                    (location[0] + r * cos(a), location[1] + r * sin(a), 0.03)
                    for a in theta
                ],
                0.11,
                "trim",
            )
    if close:
        x, y = LOWER
        for j in range(36):
            a = tau * j / 36
            terrain.road(
                [
                    (x + r * cos(a), y + r * sin(a), 0.06)
                    for r in (4.08 if j % 3 else 3.86, 4.52)
                ],
                0.072,
                "trim",
            )
        for r in (3.51, 3.66):
            terrain.road(
                [
                    (x + r * cos(a), y + r * sin(a), 0.04)
                    for a in np.linspace(0, tau, 90)
                ],
                0.054,
                "trim",
            )
        # Tiny irregular boulders soften the cut edge of the navigation grid.
        stone = random.Random(75)
        _, _, levels, shade, _ = land
        for _ in range(10400):
            u = stone.uniform(79, 138)
            v = stone.uniform(24, 74)
            i, j = round(u * f), round(v * f)
            h = levels[j, i]
            if h < 0 or h > 2.26:
                continue
            if h > 0.45 and h < 0.69 and stone.random() < 0.945:
                continue
            r = stone.uniform(0.09, 0.23 if h < 1 else 0.53)
            terrain.cylinder(
                u,
                v,
                h - 0.6 * r,
                r,
                stone.uniform(0.7, 1.5) * r,
                "basalt" + str(stone.randrange(1, 5)),
                6,
                0.61 * r,
                stone.uniform(0, tau),
            )
    terrain.finish()

    forest = Mesh("Cypress and basalt")
    total = 0
    for j in np.arange(2, 148, 0.95):
        for i in np.arange(2, 148, 0.95):
            x = i + RNG.uniform(-0.52, 0.52)
            y = j + RNG.uniform(-0.52, 0.52)
            p = density[round(y * f), round(x * f)]
            if RNG.random() > p * 0.76:
                continue
            h = level(x, y) - 0.39
            scale = RNG.uniform(0.53, 1.21)
            if RNG.random() < 0.25:
                forest.cylinder(
                    x,
                    y,
                    h - 0.85,
                    1.02 * scale,
                    1.72 * scale,
                    "basalt" + str(RNG.randrange(1, 5)),
                    6,
                    scale * 0.72,
                    RNG.random() * tau,
                )
                continue
            total += 1
            shade = RNG.randrange(4)
            theta = RNG.random() * tau
            for dh, rise, r, ms in (
                (0, 1.65, 0.74, 0),
                (0.84, 1.53, 0.58, 1),
                (1.6, 1.65, 0.44, 2),
            ):
                forest.cylinder(
                    x,
                    y,
                    h + dh * scale,
                    r * scale,
                    rise * scale,
                    "pine" + str(shade + ms),
                    6,
                    0.024,
                    theta + dh,
                )
    print("Trees", total, flush=True)
    forest.finish()

    sites = Mesh("Watchtowers and courts")
    for e in buildings:
        r = 1 if e["b"] == "TOWER_BUILDING" else 1.32
        x, y = float(e["x"]) / 100, float(e["y"]) / 100
        team = e["team"] == "100"
        crystal = "agate" if team else "amber"
        body = "silver" if team else "sandstone"
        z0 = level(x, y) + 0.07
        top = r == 1
        for dh, r0, h, m, r1, n in [
            (-0.6, 1.69, 1.05, "slate", 1.51, 12),
            (0.45, 1.51, 0.18, "trim", 1.51, 12),
            (0.63, 1.27, 0.32, body, 0.85, 8),
            (0.93, 0.87, 2.12 if top else 0.35, body, 0.62, 8),
        ]:
            sites.cylinder(x, y, z0 + dh, r0 * r, h, m, n, r * r1, pi / 8)
        crest = z0 + (3.05 if top else 1.25)
        sites.cylinder(
            x, y, crest - 0.18, r * 0.73, 0.52, "dark brass", 8, r * 1.15, pi / 8
        )
        sites.cylinder(x, y, crest + 0.34, r * 1.16, 0.22, "trim", 8, theta=pi / 8)
        sites.cylinder(x, y, crest + 0.55, r * 0.89, 0.48, crystal, 6, r * 0.59)
        sites.cylinder(x, y, crest + 1.0, r * 0.59, 1.35, crystal, 6, 0.05)
        if top:
            for j in range(5):
                a = tau * j / 5
                u = x + 0.87 * cos(a)
                v = y + 0.87 * sin(a)
                sites.cylinder(u, v, z0 + 0.73, 0.18, 3.12, "dark brass", 5, 0.12, a)
                sites.cylinder(u, v, crest + 0.47, 0.24, 0.79, "trim", 5, 0.023, a)
            sites.cylinder(x, y, z0 + 1.32, 0.9, 0.18, "trim", 10, 0.86)
            sites.cylinder(x, y, z0 + 2.17, 0.75, 0.26, "trim", 10, 0.78)
    for k, (x, y) in enumerate(NEXUS):
        body = "sandstone" if k else "silver"
        glow = "amber" if k else "agate"
        for h, r, r2, g, m in [
            (0.0, 6.6, 6.0, 1.0, "slate"),
            (1.0, 6.0, 5.68, 0.31, "trim"),
            (1.31, 5.68, 4.9, 0.59, body),
            (1.9, 4.91, 4.89, 0.3, "slate"),
            (2.2, 4.7, 3.8, 1.11, "trim"),
            (3.31, 2.66, 1.85, 3.34, glow),
            (6.65, 1.85, 0.07, 4.7, glow),
        ]:
            sites.cylinder(x, y, h, r, g, m, 12, r2)
        for i in range(8):
            a = tau * (i + 0.5) / 8
            u = x + 4.48 * cos(a)
            v = y + 4.48 * sin(a)
            sites.cylinder(u, v, 1.45, 0.93, 2.6, body, 6, 0.69)
            sites.cylinder(u, v, 4.05, 0.82, 2.75, "trim", 6, 0.025)
        # A crenellated boundary with the three gates left open.
        arch = 0 if not k else pi
        for start, end in [(-0.53, -0.34), (0.14, 0.65), (0.92, 1.4), (1.86, 2.08)]:
            arc = np.linspace(start + arch, end + arch, round(34 * (end - start)))

            def ring(r, h):
                return [(x + r * cos(a), y + r * sin(a), h) for a in arc]

            for r, h in [(19.5, 0.91), (21.0, 0.96), (18.45, 1.02)]:
                sites.road(ring(r, h), 0.22, "trim")
            for i, a in enumerate(arc):
                u = x + 20.25 * cos(a)
                v = y + 20.25 * sin(a)
                h = 2.8 if i in (0, len(arc) - 1) else 1.56
                sites.cylinder(u, v, 0.35, 0.72, h, body, 8, 0.47, a)
                sites.cylinder(u, v, h + 0.36, 0.54, 0.21, "trim", 8, 0.51, a)
        # Inlaid concentric seals mark the base. Their phase differs by side.
        for j in range(32):
            a = arch + tau * j / 32
            r0 = 8.9
            r1 = 10.4 if j % 4 else 11.9
            sites.road(
                [(x + d * cos(a), y + d * sin(a), 1.14) for d in (r0, r1)], 0.17, "trim"
            )
        for r, h in [(8, 1.06), (8.4, 1.09), (11.0, 1.04)]:
            sites.road(
                [(x + r * cos(a), y + r * sin(a), h) for a in np.linspace(0, tau, 94)],
                0.13,
                "trim",
            )
    sites.finish()


def camera(scene, overhead, pit=False):
    camera = bpy.data.cameras.new("Orthographic")
    camera.type = "ORTHO"
    camera.ortho_scale = 150.0 if overhead else 222.0
    camera.clip_end = 1000
    obj = bpy.data.objects.new("Camera", camera)
    bpy.context.collection.objects.link(obj)
    if pit:
        camera.ortho_scale = 56
        target = Vector((108.6, 49.1, 0.2))
        obj.location = target + Vector((0, -216, 288))
        obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()
    elif overhead:
        obj.location = (75, 75, 300)
        obj.rotation_euler = (0, 0, 0)
    else:
        target = Vector((75, 75, 0.8))
        obj.location = target + Vector((-220, -220, 234))
        obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = obj


def sun(name, power, position, color, angle):
    data = bpy.data.lights.new(name, "SUN")
    data.energy = power
    data.color = rgb(color)[:3]
    data.angle = math.radians(angle)
    obj = bpy.data.objects.new(name, data)
    obj.location = position
    obj.rotation_euler = (-Vector(position)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(obj)


def render(args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = args.samples
    scene.cycles.seed = 1124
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
    scene.view_settings.exposure = -0.32
    world = bpy.data.worlds.new("Blue hour")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = rgb("8197b5")
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.77
    scene.world = world
    close = args.pit or args.infernal
    camera(scene, args.overhead, close)
    sun("West light", 4.28, (-14, 5, 9), "ffdfaa", 9)
    sun("Cold reflection", 2.2, (10, -6, 7), "98cffa", 16)
    sun("Edge", 3.75, (7, 12, 4.55), "ffc375", 9)
    palette()
    if close:
        close_materials()
    if args.infernal:
        from tools.dragon_plate import set_stage

        set_stage(scene, MATS, rgb, look)
    land = survey(load(args.directory, "navgraph/nav_nodes.csv"), args.grid)
    landscape(land)
    plinth()
    details(land, load(args.directory, "manifests/building_positions.csv"), close)
    if args.infernal:
        from tools.dragon_plate import centerpiece

        centerpiece(Mesh("The return"), LOWER)
    scene.render.image_settings.file_format = (
        "WEBP" if args.output.suffix == ".webp" else "PNG"
    )
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.quality = 96
    scene.render.filepath = str(args.output.resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--grid", type=int, default=525)
    views = parser.add_mutually_exclusive_group()
    views.add_argument("--overhead", action="store_true")
    views.add_argument("--pit", action="store_true")
    views.add_argument("--infernal", action="store_true")
    parser.add_argument("--samples", type=int, default=20)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--width", type=int, default=2040)
    render(parser.parse_args())
