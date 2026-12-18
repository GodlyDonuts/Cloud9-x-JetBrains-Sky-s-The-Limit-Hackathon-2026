"""Render an original brass and lapis instrument frame aligned to the relay wheel.

Map, portraits, links and graduations are composed by the interface. This asset
contains only the plate and portrait collets. The slate band spans radii 286–303
for SVG tick marks. Run with a Python environment that supplies Blender (bpy).
"""

from __future__ import annotations

import argparse
from math import cos, radians, sin, tau
from pathlib import Path

import bpy
from mathutils import Vector


CENTER = (326, 322)
PORTRAITS = (
    (326, 322, 84),
    (178, 154, 51),
    (474, 154, 51),
    (474, 490, 51),
    (178, 490, 51),
)
MATERIALS = {}


def rgb(hex_code):
    """Convert sRGB hex to scene-linear RGB."""
    channels = []
    for index in range(0, 6, 2):
        channel = int(hex_code[index : index + 2], 16) / 255
        channels.append(
            channel / 12.92 if channel < 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
        )
    return (*channels, 1)


def surface(name, dark, light, metallic, roughness, scale, relief):
    material = bpy.data.materials.new(name)
    MATERIALS[name] = material
    material.use_nodes = True
    tree = material.node_tree
    graph = tree.nodes
    link = tree.links.new
    shader = graph.get("Principled BSDF")
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    xyz = graph.new("ShaderNodeNewGeometry").outputs["Position"]
    base = graph.new("ShaderNodeTexNoise")
    link(xyz, base.inputs["Vector"])
    base.inputs["Scale"].default_value = scale
    base.inputs["Detail"].default_value = 4
    ramp = graph.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = rgb(dark)
    ramp.color_ramp.elements[1].position = 0.79
    ramp.color_ramp.elements[1].color = rgb(light)
    link(base.outputs["Fac"], ramp.inputs[0])
    link(ramp.outputs["Color"], shader.inputs["Base Color"])
    grain = graph.new("ShaderNodeTexNoise")
    link(xyz, grain.inputs["Vector"])
    grain.inputs["Scale"].default_value = 220
    grain.inputs["Detail"].default_value = 2
    bump = graph.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = relief
    bump.inputs["Strength"].default_value = 0.35
    link(grain.outputs["Fac"], bump.inputs["Height"])
    link(bump.outputs["Normal"], shader.inputs["Normal"])
    return shader


def palette():
    for recipe in (
        ("bronze", "26423d", "896340", 0.79, 0.54, 6, 0.0009),
        ("brass", "755239", "ab8152", 0.82, 0.40, 14, 0.00045),
        ("chamfer", "967044", "dfb579", 0.81, 0.32, 21, 0.00028),
        ("gold", "b08553", "edc995", 0.83, 0.34, 31, 0.00032),
        ("groove", "080e16", "242526", 0.55, 0.48, 30, 0.0005),
        ("lapis", "050a12", "102231", 0.30, 0.56, 14, 0.00030),
        ("patina", "182a29", "43625d", 0.64, 0.51, 17, 0.00065),
        ("stone", "081621", "264f64", 0.23, 0.32, 22, 0.00025),
    ):
        surface(*recipe)


def mesh(name, vertices, polygons, materials, assignments=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], polygons)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    for material in materials:
        data.materials.append(MATERIALS[material])
    if assignments:
        data.polygons.foreach_set("material_index", assignments)
    return obj


def point(center, radius, angle, height):
    """Map a clockwise bearing and draft-wheel units to Blender coordinates."""
    x, y = center
    return (
        (x - CENTER[0] + radius * sin(angle)) / 100,
        (CENTER[1] - y + radius * cos(angle)) / 100,
        height / 100,
    )


def lathe(name, center, profile, segments=512):
    """Turn a radial cross-section from the inner wall to the outer wall."""
    materials = tuple(dict.fromkeys(row[2] for row in profile))
    vertices = [
        point(center, radius, tau * i / segments, height)
        for radius, height, _ in profile
        for i in range(segments)
    ]
    polygons = []
    assignments = []
    for row in range(len(profile)):
        current = row * segments
        following = (row + 1) % len(profile) * segments
        assignments.extend([materials.index(profile[row][2])] * segments)
        for i in range(segments):
            j = (i + 1) % segments
            polygons.append((current + i, current + j, following + j, following + i))
    return mesh(name, vertices, polygons, materials, assignments)


def engraving(name, center, strokes, metal):
    """Stack small inlay strokes in a single round filigree mesh."""
    vertices = []
    faces = []
    for path, width, height in strokes:
        offset = len(vertices)
        for radius, angle in path:
            for edge in (-1, 1):
                vertices.append(point(center, radius + edge * width / 2, angle, height))
        faces.extend(
            (i, i + 1, i + 3, i + 2) for i in range(offset, len(vertices) - 2, 2)
        )
    mesh(name, vertices, faces, [metal])


def guilloche(name, center, radius, amplitude, oscillations, width, height, metal):
    strokes = []
    for offset in (0, tau / 2):
        path = []
        for i in range(oscillations * 20 + 1):
            angle = tau * i / (oscillations * 20)
            path.append(
                (radius + sin(angle * oscillations + offset) * amplitude, angle)
            )
        strokes.append((path, width, height))
    engraving(name, center, strokes, metal)


def lozenge(name, x, y, bearing, width, length, height, relief, metals):
    direction = (sin(bearing), cos(bearing))
    rotation = (direction[1], -direction[0])
    corners = [(0, length / 2), (width / 2, 0), (0, -length / 2), (-width / 2, 0)]
    vertices = [
        (
            (x + side * rotation[0] + axis * direction[0]) / 100,
            (y + side * rotation[1] + axis * direction[1]) / 100,
            height / 100,
        )
        for side, axis in corners
    ]
    vertices.append((x / 100, y / 100, (height + relief) / 100))
    return mesh(
        name, vertices, [(4, (i + 1) % 4, i) for i in range(4)], metals, [0, 1, 0, 1]
    )


def ornament():
    """Twelve engraved cartouches interrupt the engine turning."""
    strokes = []
    for index in range(12):
        center = tau * index / 12
        for polarity in (-1, 1):
            for loop in (-1, 1):
                path = []
                for i in range(31):
                    phase = i / 30
                    # The two opposed cuts enclose a tapered leaf.
                    angle = center + polarity * radians(1.25 + 6.6 * phase)
                    radius = 307.6 + loop * 1.45 * sin(tau * phase / 2)
                    path.append((radius, angle))
                strokes.append((path, 0.39, 4.60))
    engraving("Chased leaf cartouches", CENTER, strokes, "gold")

    for index in range(12):
        angle = index * tau / 12
        cardinal = index % 3 == 0
        radius = 309.5 if cardinal else 307.55
        x, y = radius * sin(angle), radius * cos(angle)
        dims = (15, 23, 6.5) if cardinal else (5.5, 5.8, 4.55)
        width, length, height = dims
        lozenge(
            "Radiant brass setting",
            x,
            y,
            angle,
            width,
            length,
            height,
            1.45,
            ("chamfer", "brass"),
        )
        if cardinal:
            lozenge(
                "Claw-cut lapis", x, y, angle, 8.3, 13, 7.5, 1.65, ("stone", "lapis")
            )
            for flank in (-1, 1):
                index = angle + radians(2.35 * flank)
                lozenge(
                    "Granulated pin",
                    311 * sin(index),
                    311 * cos(index),
                    index,
                    3.1,
                    5.3,
                    6.6,
                    1.0,
                    ("gold", "brass"),
                )


def rim():
    lathe(
        "Turned brass and lapis main plate",
        CENTER,
        (
            (281, -4, "bronze"),
            (281, 1.3, "bronze"),
            (282, 3.0, "chamfer"),
            (283.4, 4.2, "brass"),
            (284.5, 4.2, "groove"),
            (285.2, 3, "chamfer"),
            (286, 3, "lapis"),
            (303, 3, "groove"),
            (304, 4, "brass"),
            (305, 4.5, "patina"),
            (310, 4.5, "brass"),
            (311, 5.5, "gold"),
            (312, 6.3, "chamfer"),
            (313, 6.5, "brass"),
            (314.2, 6.5, "groove"),
            (314.6, 5.9, "gold"),
            (315.2, 6.5, "brass"),
            (316.1, 6.2, "chamfer"),
            (317.6, 4.7, "bronze"),
            (318.3, 3.7, "bronze"),
            (318.3, -4, "bronze"),
        ),
    )
    guilloche(
        "Engine-turned outer fillet", CENTER, 307.55, 1.9, 72, 0.43, 4.55, "chamfer"
    )
    ornament()


def bezels():
    for x, y, r in PORTRAITS:
        center = (x, y)
        broad = 1.35 if center == CENTER else 1
        profile = (
            (r - 1.6, -2, "groove"),
            (r - 1.6, 2.8, "bronze"),
            (r - 0.3, 3.8, "chamfer"),
            (r + 1.5 * broad, 4.8, "gold"),
            (r + 2.6 * broad, 4.4, "groove"),
            (r + 3.4 * broad, 3.5, "patina"),
            (r + 6.0 * broad, 3.5, "brass"),
            (r + 6.7 * broad, 3.75, "chamfer"),
            (r + 7.8 * broad, 2.3, "bronze"),
            (r + 8.3 * broad, 0.9, "bronze"),
            (r + 8.3 * broad, -2, "groove"),
        )
        lathe("Portrait collet", center, profile, segments=224)
        guilloche(
            "Chased bezel",
            center,
            r + 4.7 * broad,
            0.85 * broad,
            48 if center == CENTER else 32,
            0.42,
            3.56,
            "gold",
        )
        if center == CENTER:
            for angle in (0, tau / 4, 3 * tau / 4):
                radius = r + 9
                x = radius * sin(angle)
                y = radius * cos(angle)
                lozenge(
                    "Radial bezel keeper",
                    x,
                    y,
                    angle,
                    9,
                    9,
                    3.89,
                    1.5,
                    ("chamfer", "brass"),
                )
                lozenge(
                    "Bezel keeper inlay",
                    x,
                    y,
                    angle,
                    5,
                    5,
                    4.76,
                    0.95,
                    ("stone", "lapis"),
                )


def area(name, position, energy, radius, color, target):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "DISK"
    data.energy = energy
    data.size = radius
    data.color = color
    lamp = bpy.data.objects.new(name, data)
    lamp.location = position
    lamp.rotation_euler = (
        (Vector(target) - lamp.location).to_track_quat("-Z", "Y").to_euler()
    )
    bpy.context.collection.objects.link(lamp)


def render(path, scale, samples, inlay=bezels):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    palette()
    rim()
    inlay()
    camera = bpy.data.cameras.new("Orthographic wheel registration")
    camera.type = "ORTHO"
    camera.ortho_scale = 6.52
    obj = bpy.data.objects.new("Zenith", camera)
    obj.location = (0, 0, 7)
    bpy.context.collection.objects.link(obj)
    scene = bpy.context.scene
    scene.camera = obj
    world = bpy.data.worlds.new("Studio")
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (0.38, 0.48, 0.68, 1)
    background.inputs["Strength"].default_value = 0.16
    scene.world = world
    area("Large warm overhead", (-2.2, 1.8, 4.8), 460, 4.2, (1, 0.84, 0.69), (0, 0, 0))
    area("Cool northern strip", (2.3, 3.3, 2.8), 155, 2.7, (0.69, 0.85, 1), (0, 0.9, 0))
    area(
        "Low western kicker",
        (-3.1, -0.9, 1.7),
        105,
        2.1,
        (0.98, 0.74, 0.46),
        (-1.2, 0, 0),
    )
    area("Large neutral return", (1.5, -3.3, 4.1), 190, 4.5, (0.8, 0.86, 1), (0, 0, 0))
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.seed = 133
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "AgX"
    scene.render.resolution_x = 652 * scale
    scene.render.resolution_y = 644 * scale
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = (
        "WEBP" if path.suffix.lower() == ".webp" else "PNG"
    )
    scene.render.image_settings.quality = 97
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Output .png or .webp")
    parser.add_argument("--scale", type=int, choices=(1, 2, 3), default=3)
    parser.add_argument("--samples", type=int, default=40)
    options = parser.parse_args()
    path = options.output.resolve()
    if path.suffix.lower() not in (".png", ".webp"):
        parser.error("output must end in .png or .webp")
    if options.samples < 1:
        parser.error("samples must be positive")
    path.parent.mkdir(parents=True, exist_ok=True)
    render(path, options.scale, options.samples)


if __name__ == "__main__":
    main()
