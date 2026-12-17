"""An original bronze table piece for the Infernal Drake timing study.

Procedural casting and lighting for tools/relief.py. Dimensions and direction
are illustrative. The piece marks the pit. Its silhouette is not a hitbox.
"""

from math import cos, sin, tau, pi
import bpy
from mathutils import Vector
import numpy as np
from scipy.interpolate import CubicSpline


def set_stage(scene, materials, rgb, look):
    target = Vector((101.0, 45.65, 0.65))
    scene.camera.location = target + Vector((0, -216, 288))
    scene.camera.data.ortho_scale = 36.8
    scene.render.resolution_y = round(scene.render.resolution_x * 2 / 3)
    scene.view_settings.exposure = -0.72
    bpy.data.lights["West light"].energy = 2.15
    bpy.data.lights["Cold reflection"].energy = 1.75
    bpy.data.lights["Edge"].energy = 1.35
    for name, m in materials.items():
        node = m.node_tree.nodes["Principled BSDF"]
        if name == "trim":
            node.inputs["Base Color"].default_value = rgb("b9753b")
        elif name == "agate":
            node.inputs["Base Color"].default_value = rgb("f9b25e")
            node.inputs["Emission Color"].default_value = rgb("de4a12")
            node.inputs["Emission Strength"].default_value = 2
        elif name.startswith("ground") or name == "water":
            ramp = next(n.color_ramp for n in m.node_tree.nodes if n.type == "VALTORGB")
            a, b = ramp.elements
            if name == "water":
                a.color, b.color = rgb("091b30"), rgb("295061")
                node.inputs["Roughness"].default_value = 0.27
            else:
                a.color, b.color = rgb("161c29"), rgb("6a6251")
    look("armour", "925338", 0.68, 0.37)
    look("spine", "dc9457", 0.68, 0.34, 0.085)
    look("ember", "ed7434", 0.4, 0.39, 0.45)
    look("web", "71211a", 0.28, 0.43, 0.20)
    look("unlit", "462422", 0.52, 0.48, 0.07)
    look("chest", "bf5433", 0.48, 0.38, 0.17)
    look("seams", "ffb044", 0.74, 0.36, 0.75)
    look("eye", "ffd888", 0.32, 0.29, 2.4)

    for label, intensity in (("web", 0.34), ("armour", 0.19), ("spine", 0.20)):
        tree = materials[label].node_tree
        surface = tree.nodes["Principled BSDF"]
        noise = tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 7.5
        noise.inputs["Detail"].default_value = 4.5
        tree.links.new(
            tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"],
            noise.inputs["Vector"],
        )
        bump = tree.nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = 0.027
        bump.inputs["Strength"].default_value = intensity
        tree.links.new(noise.outputs[0], bump.inputs["Height"])
        tree.links.new(bump.outputs[0], surface.inputs["Normal"])

    def lamp(name, loc, strength, hue, radius):
        data = bpy.data.lights.new(name, "POINT")
        data.energy = strength
        data.color = rgb(hue)[:3]
        data.shadow_soft_size = radius
        light = bpy.data.objects.new(name, data)
        light.location = loc
        bpy.context.collection.objects.link(light)

    lamp("Coals", (98.6, 44.1, 1.1), 2720, "ff5c17", 1.35)
    lamp("Belly", (97.6, 40.1, 2.45), 790, "ff7723", 1.14)
    lamp("Rim", (99.2, 50, 6.8), 2600, "ffb364", 2)
    lamp("Ash", (104, 41.5, 4.98), 1060, "ff942d", 1)
    lamp("East water", (109, 48.5, 5), 2100, "48bdcb", 2)
    lamp("Gold", (92, 40.65, 9.5), 3150, "ffce8a", 2)


def unit(v):
    return v / np.linalg.norm(v)


def interpolate(points, steps):
    ticks = np.arange(len(points))
    return CubicSpline(ticks, np.asarray(points), bc_type="natural")(
        np.linspace(0, len(points) - 1, steps)
    )


def centerpiece(mesh, center):
    origin = np.array([*center, 0])

    def sweep(nodes, material, n=8, q=2, squash=1):
        """Generalized cylinder with a transported normal and tapered ends."""
        curve = interpolate(nodes, q * (len(nodes) - 1) + 1)
        prev = None
        normal = np.array([0.0, 0.0, 1.0])
        for row, derivative in zip(curve, np.gradient(curve, axis=0)):
            t = unit(derivative[:3])
            if abs(t @ normal) > 0.98:
                normal = np.array([1.0, 0.0, 0.0])
            binormal = unit(np.cross(t, normal))
            normal = unit(np.cross(binormal, t))
            radius = max(0.002, row[3])
            points = [
                (
                    origin
                    + row[:3]
                    + radius * (cos(a) * normal * squash + sin(a) * binormal)
                ).tolist()
                for a in np.arange(n) * (tau / n)
            ]
            ring = mesh.ring(points)
            if prev is None:
                mesh.face(reversed(ring), material)
            else:
                mesh.bridge(prev, ring, material)
            prev = ring
        mesh.face(prev, material)

    def blade(a, b, c, material):
        mesh.face(
            mesh.ring([(origin + np.array(p)).tolist() for p in (a, b, c)]), material
        )

    def wing(s):
        root = np.array([s * 0.56, 0.45, 2.24])
        elbow = np.array([s * 2.32, 0.53, 3.14])
        hand = np.array([s * 3.35, 2.4, 5.02])
        tips = np.array(
            [
                [8.6, 3.6, 4.2],
                [7.95, 0.72, 3.3],
                [6.72, -1.13, 2.94],
                [4.78, -2.17, 2.5],
                [2.98, -1.98, 1.95],
                [0.76, -1.03, 1.63],
            ],
            dtype=float,
        )
        tips[:, 0] *= s
        fingers = []
        for j, p in enumerate(tips):
            mid = 0.46 * hand + 0.54 * p + np.array([0.27 * s, 0.2, 0.67])
            if j == len(tips) - 1:
                mid = elbow
            finger = interpolate([hand, mid, p], 17)
            fingers.append(finger)
        for j, (left, right) in enumerate(zip(fingers, fingers[1:])):
            # Finger-supported membrane with a bowed trailing edge and U-shaped scallops.
            grid = []
            for i in range(17):
                row = []
                for k in range(11):
                    t = k / 10
                    f = i / 16
                    arc = 4 * t * (1 - t)
                    reach = f * (1 - 0.145 * arc * f)
                    a = int(min(15, 16 * reach))
                    offset = 16 * reach - a
                    p = (1 - t) * (
                        (1 - offset) * left[a] + offset * left[a + 1]
                    ) + t * ((1 - offset) * right[a] + offset * right[a + 1])
                    p = p + np.array([s * 0.04, 0, -0.34]) * arc * sin(pi * f)
                    row.append(p)
                grid.append(row)
            for i in range(16):
                for k in range(10):
                    mat = (
                        "chest"
                        if i in (14, 15) or k in (0, 9)
                        else "unlit"
                        if j == 4
                        else "web"
                    )
                    side = [
                        grid[i][k],
                        grid[i][k + 1],
                        grid[i + 1][k + 1],
                        grid[i + 1][k],
                    ]
                    mesh.face(
                        mesh.ring([(origin + p).tolist() for p in side[::s]]), mat
                    )
            for idx in (13, 16):
                sweep(
                    [(*p, 0.02 if idx == 13 else 0.04) for p in grid[idx]],
                    "spine",
                    5,
                    q=1,
                )
        for j, finger in enumerate(fingers):
            sweep(
                [
                    (*p, (1 - i / 17) * (0.15 if j else 0.24) + 0.023)
                    for i, p in enumerate(finger)
                ],
                "armour",
                8,
                1,
            )
            sweep(
                [
                    (*(p + [0, 0, 0.155 * (1 - i / 17)]), 0.035)
                    for i, p in enumerate(finger)
                ],
                "spine",
                5,
                1,
            )
        sweep(
            [
                (*root, 0.34),
                (*elbow, 0.25),
                (*hand, 0.18),
                (s * 3.45, 3.28, 5.98, 0.01),
            ],
            "spine",
        )
        blade(root, elbow, tips[-1], "unlit")
        for step in np.arange(0.15, 0.94, 0.17):
            p = (1 - step) * elbow + step * hand
            sweep(
                [(*p, 0.146), (*(p + np.array([s * 0.72, 0.05, 0.42])), 0.01)],
                "spine",
                5,
            )

    for s in (-1, 1):
        wing(s)
        # Folded rear legs and grasping foreclaws.
        sweep(
            [
                (s * 0.47, 1.13, 1.44, 0.49),
                (s * 1.29, 0.44, 1.15, 0.36),
                (s * 1.96, 1.6, 0.8, 0.22),
                (s * 2.04, 1.25, 0.14, 0.19),
            ],
            "armour",
        )
        leg = [
            (s * 0.44, -0.31, 2.09, 0.52),
            (s * 1.23, -0.43, 1.67, 0.42),
            (s * 1.86, -0.72, 1.46, 0.39),
            (s * 2.02, -1.23, 1.03, 0.27),
            (s * 2.21, -1.93, 0.58, 0.244),
            (s * 2.49, -2.22, 0.25, 0.315),
        ]
        sweep(leg, "armour")
        for x, y, z, r in interpolate(leg, 10)[2:-1]:
            sweep(
                [
                    (x, y, z, r * 0.97),
                    (x + s * 0.09, y + 0.04, z + 0.12, r * 1.18),
                    (x + s * 0.32, y + 0.29, z + 0.38, 0.008),
                ],
                "armour",
                7,
            )
        for k in range(4):
            u = (k - 1.5) / 1.5
            sweep(
                [
                    (s * 2.43, -2.1, 0.22, 0.14),
                    (s * (2.57 + 0.26 * u), -2.46, 0.29, 0.138),
                    (s * (2.59 + 0.38 * u), -2.74 + abs(u) * 0.18, 0.22, 0.095),
                    (s * (2.6 + 0.42 * u), -2.92 + abs(u) * 0.16, 0.05, 0.006),
                ],
                "spine",
                7,
            )
    # Tail, trunk, arched neck, head and dropped jaw.
    body = [
        (1.96, 5.06, 2.26, 0.005),
        (3.22, 4.8, 1.21, 0.11),
        (3.41, 3.43, 0.96, 0.16),
        (2.41, 2.68, 1.05, 0.2),
        (0.73, 3.1, 1.26, 0.28),
        (-0.22, 2.51, 1.23, 0.37),
        (-0.44, 1.7, 1.45, 0.58),
        (0.04, 1.06, 1.86, 0.87),
        (0.28, 0.19, 2.24, 1.03),
        (0.39, -0.59, 2.55, 0.95),
        (0.41, -1.21, 3.14, 0.82),
        (0.53, -1.77, 4.03, 0.61),
        (0.43, -2.38, 4.95, 0.54),
        (-0.05, -2.92, 5.69, 0.54),
        (-0.98, -3.01, 6.12, 0.55),
        (-1.62, -3.41, 6.32, 0.68),
    ]
    sweep(body, "unlit", 12, 6)
    # Overlapping plates and a ridged belly, transported down the centreline.
    spine = interpolate(body, 48)
    up = np.array([0.0, 0.0, 1.0])
    for n, (row, derivative) in enumerate(zip(spine, np.gradient(spine, axis=0))):
        xyz = row[:3]
        r = max(0.025, row[3])
        t = unit(derivative[:3])
        side = unit(np.cross(t, up))
        up = unit(np.cross(side, t))
        if up[2] < -0.5:
            up = -up
        if n > 2:
            for j in range(12):
                a = tau * (j + 0.18 * (n % 2)) / 12
                direction = cos(a) * up + sin(a) * side
                lateral = unit(np.cross(direction, t))
                v = xyz + direction * r
                pts = [
                    v + t * 0.09 + direction * 0.075 * r,
                    v + lateral * 0.32 * r - t * 0.076,
                    v - direction * 0.036 * r - t * (0.15 + 0.27 * r),
                    v - lateral * 0.32 * r - t * 0.076,
                ]
                center = v + direction * 0.19 * r - t * 0.096
                for k, p in enumerate(pts):
                    blade(
                        p,
                        center,
                        pts[(k + 1) % 4],
                        "spine"
                        if (j == 0 or j == 1 or j == 11 or k == 1 and n % 3 == 1)
                        else "armour"
                        if j % 3
                        else "chest",
                    )
        if n % 3 == 1 and n > 3:
            base = xyz + (up * 0.86 - 0.05 * t) * r
            sweep(
                [
                    (*base, r * 0.29),
                    (*(base + (up * 0.62 - 0.11 * t) * r), r * 0.22),
                    (*(base + (up * 1.04 - 0.75 * t) * r), 0.008),
                ],
                "spine",
                6,
            )
    # Brow, muzzle and angular crown.
    head = np.array([-1.62, -3.41, 6.32])
    forward = unit(np.array([-0.74, -0.63, -0.26]))
    flank = unit(np.cross(forward, [0, 0, 1]))
    crown = np.cross(flank, forward)

    def H(f, x, z, r):
        return (*(head + forward * f + flank * x + crown * z), r)

    sweep(
        [
            H(-0.48, 0, -0.05, 0.55),
            H(0.08, 0, 0, 0.86),
            H(0.61, 0, 0, 0.74),
            H(1.18, 0, -0.05, 0.49),
            H(1.83, 0, -0.11, 0.46),
            H(2.03, 0, -0.17, 0.41),
        ],
        "armour",
        8,
        3,
        0.82,
    )
    sweep(
        [
            H(0.26, 0, -0.26, 0.65),
            H(0.8, 0, -0.47, 0.51),
            H(1.3, 0, -0.63, 0.42),
            H(2.04, 0, -0.73, 0.21),
        ],
        "unlit",
        8,
        3,
        0.57,
    )
    for s in (1, -1):
        sweep(
            [
                H(-0.26, s * 0.48, 0.39, 0.31),
                H(-0.8, s * 0.81, 0.91, 0.24),
                H(-1.34, s * 1.06, 1.06, 0.145),
                H(-1.97, s * 1.09, 1.69, 0.005),
            ],
            "spine",
            8,
            4,
        )
        sweep(
            [
                H(0, s * 0.7, 0, 0.25),
                H(-0.55, s * 1.28, 0.18, 0.16),
                H(-1.22, s * 1.98, 0.45, 0.01),
            ],
            "armour",
            6,
        )
        sweep(
            [
                H(0.76, s * 0.54, 0.49, 0.2),
                H(0.16, s * 0.73, 0.48, 0.21),
                H(-0.36, s * 0.95, 0.74, 0.02),
            ],
            "spine",
            6,
        )
        sweep([H(0.66, s * 0.61, 0.37, 0.13), H(0.39, s * 0.77, 0.36, 0.09)], "unlit")
        sweep([H(0.75, s * 0.665, 0.38, 0.12), H(0.4, s * 0.83, 0.39, 0.068)], "eye", 7)
        sweep(
            [
                H(0.84, s * 0.42, 0.24, 0.12),
                H(1.57, s * 0.27, 0.28, 0.084),
                H(1.96, s * 0.26, 0.13, 0.055),
            ],
            "spine",
            7,
        )
        sweep(
            [
                H(0.66, s * 0.6, -0.31, 0.09),
                H(1.65, s * 0.49, -0.35, 0.06),
                H(1.95, s * 0.4, -0.42, 0.04),
            ],
            "spine",
            6,
        )
        for k in range(5):
            x = 0.78 + 0.26 * k
            offset = 0.5 - k * 0.033
            sweep(
                [
                    H(x, s * offset, -0.26, 0.084),
                    H(
                        x - 0.035,
                        s * (offset + 0.01),
                        -0.52 - (0.13 if k == 3 else 0),
                        0.005,
                    ),
                ],
                "spine",
                5,
            )
    for k in range(4):
        sweep(
            [
                H(0.48 - 0.29 * k, 0, 0.42, 0.25),
                H(0.18 - 0.37 * k, 0, 0.79 + 0.115 * k, 0.135),
                H(-0.52 - 0.38 * k, 0, 1.08 + 0.1 * k, 0.005),
            ],
            "spine",
            5,
        )
    # Turn the crest off the central axis as a cast miniature would sit.
    turn = -0.24
    rot = np.array(((cos(turn), sin(turn), 0), (-sin(turn), cos(turn), 0), (0, 0, 1)))
    mesh.vertices = ((np.array(mesh.vertices) - origin) @ rot + origin).tolist()
    for r in (2.7, 3.42):
        mesh.road(
            [
                (origin[0] + cos(a) * r, origin[1] + sin(a) * r, 0.078)
                for a in np.linspace(0, tau, 120)
            ],
            0.06,
            "ember",
        )
    mesh.finish()
