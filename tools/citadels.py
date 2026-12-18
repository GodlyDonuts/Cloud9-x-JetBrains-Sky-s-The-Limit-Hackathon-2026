"""Build the two miniature citadels for the original MĒTIS relief."""

from math import cos, pi, sin, sqrt


def citadels(mesh, centers, look):
    """Add the citadels to a relief.Mesh in the board's original coordinates."""
    for name, color, metal, rough, emission in (
        ("gold", "e0b15e", 0.58, 0.32, 0.09),
        ("bronze", "836043", 0.49, 0.43, 0),
        ("iron", "172632", 0.31, 0.48, 0),
        ("recess", "252633", 0.10, 0.64, 0),
        ("window", "ffbd60", 0.06, 0.43, 0.88),
        ("ivory", "ded5c0", 0.08, 0.55, 0),
        ("limestone", "a39e90", 0.07, 0.68, 0),
        ("pearl", "f0e4c9", 0.10, 0.49, 0),
        ("plaster", "c0b6a3", 0.08, 0.60, 0),
        ("blue roof", "1f3c51", 0.30, 0.44, 0),
        ("blue seam", "54778a", 0.29, 0.45, 0),
        ("blue glass", "77d3ee", 0.15, 0.38, 0.88),
        ("red stone", "77757a", 0.09, 0.62, 0),
        ("red shade", "5a5f6a", 0.07, 0.66, 0),
        ("red ashlar", "93928d", 0.10, 0.58, 0),
        ("red chalk", "b6a597", 0.11, 0.52, 0),
        ("red roof", "60493f", 0.35, 0.49, 0),
        ("red seam", "94725b", 0.40, 0.44, 0),
        ("red glass", "fa895b", 0.15, 0.39, 0.92),
    ):
        look("citadel " + name, color, metal, rough, emission)

    for center, red in zip(centers, (False, True)):
        Citadel(mesh, center, red).build()


class Citadel:
    def __init__(self, mesh, center, red):
        self.mesh = mesh
        self.x, self.y = center
        self.axis = (-1 if red else 1) / sqrt(2)
        self.red = red
        self.stone = "red stone" if red else "ivory"
        self.shade = "red shade" if red else "limestone"
        self.ashlar = "red ashlar" if red else "plaster"
        self.edge = "red chalk" if red else "pearl"
        self.roof = "red roof" if red else "blue roof"
        self.seam = "red seam" if red else "blue seam"
        self.glass = "red glass" if red else "blue glass"

    def ring(self, points):
        return self.mesh.ring(
            [
                (self.x + (u + v) * self.axis, self.y + (v - u) * self.axis, z)
                for u, v, z in points
            ]
        )

    def face(self, face, mat):
        self.mesh.face(face, "citadel " + mat)

    def bridge(self, a, b, mat):
        self.mesh.bridge(a, b, "citadel " + mat)

    def profile(self, u, v, rows, angle=0):
        """A stack of chamfered octagonal courses, with full width and depth."""
        previous = None
        for z, width, depth, mat in rows:
            w, d = width / 2, depth / 2
            c = min(w, d) * 0.29
            corners = [
                (w, -d + c),
                (w, d - c),
                (w - c, d),
                (-w + c, d),
                (-w, d - c),
                (-w, -d + c),
                (-w + c, -d),
                (w - c, -d),
            ]
            current = self.ring(
                [
                    (
                        u + a * cos(angle) - b * sin(angle),
                        v + a * sin(angle) + b * cos(angle),
                        z,
                    )
                    for a, b in corners
                ]
            )
            if previous is not None:
                self.bridge(previous, current, mat)
            previous = current
        self.face(current, mat)

    def block(self, u, v, z, width, depth, height, mat, angle=0):
        self.profile(
            u,
            v,
            [(z, width, depth, mat), (z + height, width, depth, mat)],
            angle,
        )

    def plaque(self, point, outline, depth, mat):
        """Extrude a CCW profile on a façade."""
        back = self.ring([point(a, b, 0) for a, b in outline])
        front = self.ring([point(a, b, depth) for a, b in outline])
        self.bridge(back, front, mat)
        self.face(front, mat)

    @staticmethod
    def pointed(width, height):
        # A taller, two-centred arch with a straight spring and a sharp crown.
        return [
            (-width / 2, 0),
            (width / 2, 0),
            (width / 2, height * 0.62),
            (width * 0.42, height * 0.76),
            (width * 0.19, height * 0.91),
            (0, height),
            (-width * 0.19, height * 0.91),
            (-width * 0.42, height * 0.76),
            (-width / 2, height * 0.62),
        ]

    @staticmethod
    def plane(u, v, z, angle):
        normal_u, normal_v = cos(angle), sin(angle)

        def point(a, b, depth):
            return (
                u + a * normal_v + depth * normal_u,
                v - a * normal_u + depth * normal_v,
                z + b,
            )

        return point

    def lancet(self, u, v, z, angle, w, h, mat="window", mullion=False):
        point = self.plane(u, v, z, angle)
        self.plaque(point, self.pointed(w, h), 0.11, self.edge)
        inner = [(a * 0.76, b * 0.87 + h * 0.058) for a, b in self.pointed(w, h)]
        self.plaque(point, inner, 0.119, "recess")
        glass = [(a * 0.56, b * 0.74 + h * 0.13) for a, b in self.pointed(w, h)]
        self.plaque(point, glass, 0.13, mat)
        if mullion:
            a = w * 0.045
            self.plaque(
                point,
                [(-a, h * 0.10), (a, h * 0.10), (a, h * 0.79), (-a, h * 0.79)],
                0.151,
                "bronze",
            )
        su, sv, sz = point(0, -0.1, 0.04)
        self.block(su, sv, sz, w * 1.22, 0.23, 0.13, self.shade, angle - pi / 2)

    def quoins(self, u, v, z, w, d, h):
        for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            for course in range(int(h / 0.49)):
                cut = 0.66 if course % 2 else 0.43
                self.block(
                    u + sx * (w / 2 - 0.28),
                    v + sy * (d / 2 - 0.27),
                    z + course * 0.49,
                    cut,
                    cut,
                    0.45,
                    self.ashlar if (course + int(sx == sy)) % 3 else self.edge,
                    sx * sy * pi / 4,
                )

    def steep_roof(self, u, v, z, w, d, h):
        self.profile(
            u,
            v,
            [
                (z - 0.18, w * 0.93, d * 0.93, self.shade),
                (z - 0.025, w * 1.13, d * 1.13, self.edge),
                (z + 0.09, w * 1.13, d * 1.13, "gold"),
                (z + 0.32, w * 0.99, d * 0.99, self.roof),
                (z + h * 0.50, w * 0.48, d * 0.48, self.roof),
                (z + h * 0.86, w * 0.13, d * 0.13, self.roof),
                (z + h, 0.055, 0.055, "gold"),
            ],
        )
        for side in (-1, 1):
            for pitch in (-1, 1):
                # Standing seams sit over the chamfered corner of each pitch.
                runs = []
                for dz, scale in (
                    (0.09, 1.13),
                    (0.32, 0.99),
                    (h * 0.50, 0.48),
                    (h * 0.86, 0.13),
                ):
                    a, b = side * w * 0.433 * scale, pitch * d * 0.438 * scale
                    runs.append(
                        self.ring(
                            [
                                (u + a - 0.027, v + b, z + dz + 0.04),
                                (u + a + 0.027, v + b, z + dz + 0.04),
                            ]
                        )
                    )
                for low, high in zip(runs, runs[1:]):
                    self.face((low[0], low[1], high[1], high[0]), self.seam)
        self.profile(
            u,
            v,
            [(z + h - 0.39, 0.19, 0.19, "gold"), (z + h + 0.15, 0.07, 0.07, "gold")],
        )

    def finial(self, u, v, z, w, tip):
        self.profile(
            u,
            v,
            [
                (z, w * 1.16, w * 1.16, self.shade),
                (z + 0.13, w, w, self.edge),
                (z + (tip - z) * 0.42, w * 0.59, w * 0.59, self.edge),
                (z + (tip - z) * 0.47, w * 0.61, w * 0.61, "gold"),
                (tip, 0.043, 0.043, "gold"),
            ],
        )

    def spire(self, u, v, z, w, shoulder, peak, lantern=False):
        drum = w * 0.72
        self.profile(
            u,
            v,
            [
                (z, w * 1.22, w * 1.22, self.shade),
                (z + 0.24, w * 1.16, w * 1.16, self.shade),
                (z + 0.39, w, w, self.edge),
                (z + 0.79, w, w, self.stone),
                (z + 0.93, w * 1.06, w * 1.06, self.edge),
                (z + 1.12, w * 0.88, w * 0.88, self.shade),
                (max(z + 1.22, shoulder - 1.96), w * 0.88, w * 0.88, self.stone),
                (shoulder - 1.72, w * 1.05, w * 1.05, self.edge),
                (shoulder - 1.59, w * 1.06, w * 1.06, "gold"),
                (shoulder - 1.45, drum, drum, self.shade),
                (shoulder - 0.20, drum, drum, self.stone),
                (shoulder, w * 0.84, w * 0.84, self.edge),
            ],
        )
        for i in range(4):
            angle = i * pi / 2
            a, b = cos(angle), sin(angle)
            self.lancet(
                u + a * drum / 2,
                v + b * drum / 2,
                shoulder - 1.35,
                angle,
                drum * 0.49,
                1.04,
                self.glass if lantern else "window",
            )
            if shoulder - z > 4.9:
                self.lancet(
                    u + a * w * 0.44,
                    v + b * w * 0.44,
                    shoulder - 3.69,
                    angle,
                    w * 0.29,
                    1.27,
                )
            for side in (-1, 1):
                base_u = u + a * w * 0.46 + side * b * w * 0.27
                base_v = v + b * w * 0.46 - side * a * w * 0.27
                self.block(
                    base_u,
                    base_v,
                    z + 1.19,
                    w * 0.12,
                    w * 0.12,
                    shoulder - z - 3.03,
                    self.ashlar,
                )
        self.steep_roof(u, v, shoulder, w * 0.85, w * 0.85, peak - shoulder)
        if lantern:
            for a, b in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
                self.finial(
                    u + a * w * 0.45,
                    v + b * w * 0.45,
                    shoulder - 1.62,
                    w * 0.24,
                    shoulder + 0.71,
                )

    def portal(self, u, v, z, sign, width, height):
        """An open porch with built voussoirs and a gabled canopy."""
        angle = sign * pi / 2
        point = self.plane(u, v, z, angle)
        outline = self.pointed(width, height)
        path = outline[1:] + outline[:1]
        for i, ((a, b), (c, d)) in enumerate(zip(path, path[1:])):
            wall = [
                (a, b),
                (c, d),
                (c * 1.25, d + 0.24 * d / height),
                (a * 1.25, b + 0.24 * b / height),
            ]
            if i in (0, len(path) - 2):
                # Below the spring, the jambs project just past the arch stones.
                self.plaque(point, list(reversed(wall)), 1.12, self.stone)
            else:
                self.plaque(
                    point,
                    list(reversed(wall)),
                    0.99,
                    self.edge if i % 3 else self.ashlar,
                )
            moulding = [(x * 1.115, y + 0.065 * y / height) for x, y in wall[:2]]
            moulding += [
                (x * 1.045, y + 0.06 * y / height) for x, y in reversed(moulding[:2])
            ]
            self.plaque(point, list(reversed(moulding)), 1.13, "gold")
        for sx in (-1, 1):
            x = u + sx * width * 0.68
            self.profile(
                x,
                v + sign * 0.73,
                [
                    (z, 0.65, 0.93, self.shade),
                    (z + 0.24, 0.60, 0.89, self.edge),
                    (z + 0.49, 0.41, 0.74, self.stone),
                    (z + height * 0.64, 0.37, 0.62, self.stone),
                    (z + height * 0.70, 0.63, 0.76, self.edge),
                ],
            )
            self.finial(
                x, v + sign * 0.98, z + height * 0.70, 0.49, z + height * 0.70 + 1.64
            )
        self.gable(
            u, v + sign * 0.44, z + height * 0.67, width * 1.58, 1.84, height * 0.53
        )

    def gable(self, u, v, z, width, depth, rise):
        # Cap a roofmaker's triangle, keeping a pale fascia in front of the tiles.
        overhang = 0.11
        for sign in (-1, 1):
            p = self.plane(u, v + sign * depth / 2, z, sign * pi / 2)
            self.plaque(
                p, [(-width / 2, 0), (width / 2, 0), (0, rise)], overhang, self.ashlar
            )
        for side in (-1, 1):
            a = self.ring(
                [
                    (u + side * width * 0.53, v - depth / 2 - overhang, z + 0.028),
                    (u + side * width * 0.53, v + depth / 2 + overhang, z + 0.028),
                    (u, v + depth / 2 + overhang, z + rise + 0.19),
                    (u, v - depth / 2 - overhang, z + rise + 0.19),
                ]
            )
            self.face(a if side > 0 else reversed(a), self.roof)
            for sign in (-1, 1):
                y = v + sign * (depth / 2 + overhang + 0.012)
                fascia = self.ring(
                    [
                        (u + side * width * 0.53, y, z + 0.015),
                        (u, y, z + rise + 0.17),
                        (u, y, z + rise + 0.28),
                        (u + side * width * 0.53, y, z + 0.125),
                    ]
                )
                self.face(fascia if sign * side > 0 else reversed(fascia), "gold")

    def buttress(self, u, v, z, side, h):
        self.profile(
            u + side * 1.43,
            v,
            [
                (z, 0.97, 1.15, self.shade),
                (z + 0.25, 0.87, 1.04, self.shade),
                (z + 0.36, 0.67, 0.92, self.edge),
                (z + h * 0.67, 0.51, 0.68, self.stone),
                (z + h * 0.71, 0.67, 0.73, self.edge),
            ],
        )
        self.finial(u + side * 1.43, v, z + h * 0.71, 0.49, z + h * 0.71 + 1.31)
        # Two flying ribs spring to separate ledges on the wall.
        for level in (0.32, 0.60):
            for offset in (-0.22, 0.22):
                point = self.plane(u, v + offset, z + h * level, pi / 2)
                outline = [
                    (0, 0.96),
                    (0.30, 0.88),
                    (0.68, 0.46),
                    (1.41, 0),
                    (1.41, 0.31),
                    (0.80, 0.73),
                    (0.41, 1.19),
                    (0, 1.29),
                ]
                if side < 0:
                    outline = [(-x, y) for x, y in reversed(outline)]
                self.plaque(point, outline, 0.18, self.ashlar)

    def hall(self, u, v, base, w, d, eave, rise, front_portal=False):
        self.profile(
            u,
            v,
            [
                (base - 0.15, w + 0.95, d + 0.84, self.shade),
                (base + 0.28, w + 0.95, d + 0.84, self.shade),
                (base + 0.44, w + 0.65, d + 0.62, self.edge),
                (base + 0.87, w + 0.57, d + 0.55, self.ashlar),
                (base + 1.04, w + 0.61, d + 0.61, self.edge),
                (base + 1.23, w, d, self.shade),
                (eave - 0.83, w, d, self.stone),
                (eave - 0.75, w + 0.42, d + 0.39, self.edge),
                (eave - 0.57, w + 0.42, d + 0.39, self.ashlar),
                (eave - 0.50, w, d, self.stone),
                (eave - 0.27, w + 0.41, d + 0.37, self.edge),
                (eave - 0.14, w + 0.51, d + 0.49, "bronze"),
                (eave, w + 0.52, d + 0.51, self.edge),
            ],
        )
        self.quoins(u, v, base + 1.27, w, d, eave - base - 2.08)
        self.gable(u, v, eave, w + 0.65, d + 0.61, rise)
        for sign in (-1, 1):
            for proportion in (-0.51, 0.51):
                self.lancet(
                    u + sign * w / 2,
                    v + d / 2 * proportion,
                    base + 1.55,
                    0 if sign > 0 else pi,
                    0.71,
                    min(2.49, eave - base - 2.33),
                    mullion=True,
                )
            if front_portal:
                for side in (-1, 1):
                    self.lancet(
                        u + side * w * 0.32,
                        v + sign * d / 2,
                        base + 1.49,
                        sign * pi / 2,
                        0.78,
                        2.47,
                        mullion=True,
                    )
                self.lancet(
                    u,
                    v + sign * d / 2,
                    base + 0.63,
                    sign * pi / 2,
                    2.34,
                    3.46,
                    self.glass,
                    mullion=True,
                )
                self.portal(
                    u, v + sign * d / 2 + sign * 0.18, base + 0.45, sign, 2.23, 3.62
                )
            else:
                self.lancet(
                    u,
                    v + sign * d / 2,
                    base + 1.39,
                    sign * pi / 2,
                    0.93,
                    min(1.80, eave - base - 2.14),
                    mullion=True,
                )
            # Small rose opening stands above each gable's spring line.
            wy = v + sign * (d / 2 + 0.33)
            self.lancet(
                u,
                wy,
                eave + rise * 0.12,
                sign * pi / 2,
                0.65,
                rise * 0.57,
                self.glass if front_portal else "window",
            )
        self.block(u, v, eave + rise + 0.14, 0.16, d + 0.87, 0.18, "gold")

    def approach(self, u, entry, sign):
        for i in range(5):
            self.block(
                u,
                entry + sign * (0.44 - i * 0.21),
                0.64,
                3.31 - i * 0.10,
                1.11,
                0.10 + i * 0.12,
                self.edge if i % 2 else self.ashlar,
            )
        for side in (-1, 1):
            self.profile(
                u + side * 1.94,
                entry + sign * 0.22,
                [
                    (0.64, 0.66, 0.70, self.shade),
                    (0.82, 0.59, 0.64, self.edge),
                    (1.17, 0.42, 0.48, self.ashlar),
                    (1.30, 0.61, 0.60, self.edge),
                    (1.49, 0.37, 0.40, self.glass),
                    (1.68, 0.23, 0.24, "gold"),
                ],
            )

    def build(self):
        # The keep sits back from the fork in the roads. The stepped skyline
        # rises through its transepts, roof lantern and narrow corner spires.
        v = -2.74
        self.hall(0, v, 0.70, 6.78, 6.14, 6.33, 3.31, front_portal=True)
        self.approach(0, v + 4.37, 1)
        self.approach(0, v - 4.37, -1)
        self.hall(0.18 if self.red else -0.42, v - 2.12, 5.99, 3.44, 2.43, 9.83, 1.92)

        offset = 0.47 if self.red else -0.65
        self.spire(
            offset,
            v - 1.91,
            8.27,
            1.98,
            13.61,
            17.67 if self.red else 18.44,
            lantern=True,
        )
        for side in (-1, 1):
            right = side == 1
            secondary = right != self.red
            u = side * (3.78 if secondary else 3.57)
            # Taller towers are deliberately offset front to back.
            tower_v = v + (1.13 if secondary else 0.17)
            shoulder = 8.08 if secondary else 9.49
            self.spire(
                u,
                tower_v,
                0.59,
                2.31,
                shoulder,
                shoulder + (3.96 if secondary else 4.67),
                lantern=True,
            )
            wing_u = side * (5.64 if secondary else 5.34)
            wing_v = v - (2.25 if secondary else 2.95)
            self.hall(
                wing_u,
                wing_v,
                0.65,
                3.92,
                3.55,
                4.70 if secondary else 5.40,
                1.67 if secondary else 2.27,
            )
            self.buttress(wing_u + side * 1.70, wing_v - 0.23, 0.66, side, 3.55)
            self.spire(
                side * (4.27 if secondary else 4.78),
                v - 4.57,
                0.60,
                1.83,
                6.94 if secondary else 6.23,
                10.88 if secondary else 9.77,
            )
            self.spire(
                side * (6.24 if secondary else 6.29),
                wing_v + 0.17,
                4.33,
                1.12,
                7.41 if secondary else 8.37,
                9.25 if secondary else 10.90,
            )
