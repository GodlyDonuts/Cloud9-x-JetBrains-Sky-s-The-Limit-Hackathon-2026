"""Draw a topographic index of Gao et al.'s base-terrain navigation cells.

This is contextual cartography. Relief is illustration based on gaps in the
sampled cells, never a collision mask, terrain height or feature of the study.
"""

import argparse
import csv
import hashlib
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from metis.movement import DIGESTS  # noqa: E402


def data(directory, name):
    path = directory / Path(name).name
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGESTS[name]:
        raise ValueError("Unexpected navigation data")
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def smooth(value):
    t = np.clip(value, 0, 1)
    return t * t * (3 - 2 * t)


def shade(directory, scale=9):
    size = 150 * scale
    y, x = (np.mgrid[:size, :size].astype("float32") + 0.5) / scale
    y = 150 - y
    rng = np.random.default_rng(2648)
    mask = np.zeros((150, 150))
    for r in data(directory, "navgraph/nav_nodes.csv"):
        i, j = int(r["cell_i"]), int(r["cell_j"])
        mask[j, i] = int(r["position_count"])

    def field(values):
        return map_coordinates(values, [y - 0.5, x - 0.5], order=3, mode="nearest").astype("float32")

    wall = 1 - field(gaussian_filter((mask > 0).astype(float), 0.85))
    height = 1 - field(gaussian_filter((mask > 0).astype(float), 2.7))
    base = field(gaussian_filter(np.log1p(mask), 0.58))

    def noise(n):
        grid = rng.normal(size=(n, n)).astype("float32")
        return map_coordinates(grid, [y * n / 150, x * n / 150], order=3, mode="reflect")

    # River is sketched from landmarks. Its center line and width are illustrative.
    axis = np.array(
        [
            (15, 128),
            (28, 121),
            (39, 112),
            (50, 97),
            (64, 88),
            (74, 73),
            (88, 65),
            (100, 51),
            (106, 39),
            (120, 28),
            (133, 21),
        ]
    )
    river = np.abs(y - np.interp(x, axis[:, 0], axis[:, 1]))
    region = smooth((x - 18) / 13) * smooth((131 - x) / 12)
    water = smooth((12 - river) / 6) * region
    texture = 0.075 * noise(25) + 0.047 * noise(70) + 0.029 * noise(145) + 0.017 * noise(320)
    h = smooth((wall + 0.1 + texture) / 1.1) * (0.66 + 0.45 * height + texture) + texture * 0.16
    dy, dx = np.gradient(gaussian_filter(h, 0.8))
    light = np.clip((1.15 * dy + 0.77 * dx) * scale * 2.3, -0.86, 1)
    # A traced contour around unsampled areas keeps dense paths legible.
    outline = np.exp(-(((wall - 0.50) / 0.052) ** 2))
    lines = np.exp(-(((np.mod(h * 6.2, 1) - 0.5) / 0.105) ** 2))
    shadow = np.roll(gaussian_filter(h, scale * 0.7), (scale, scale), axis=(0, 1))
    # Keep the out-of-bounds corners low and let the broad approach lanes read
    # from the map's observed support. Intensity is not event frequency.
    edge = smooth((np.minimum.reduce([x, y, 150 - x, 150 - y])) / 8)
    intensity = (
        h * 0.52 + light * 0.56 - shadow * 0.25 + outline * 0.30 + lines * 0.20 * smooth(wall * 2)
    )
    intensity += np.minimum(0.14, smooth(base / 5) * 0.14) + 0.031 * rng.normal(size=x.shape)
    rgb = np.array([16, 24, 27]) + intensity[:, :, None] * np.array([74, 93, 88])
    rgb += (water * smooth(1 - wall))[:, :, None] * np.array([0, 22, 29])
    rgb = np.array([13, 20, 23]) + (rgb - np.array([13, 20, 23])) * (0.13 + 0.87 * edge)[:, :, None]
    image = Image.fromarray(np.clip(rgb, 0, 255).astype("uint8"))
    d = ImageDraw.Draw(image, "RGBA")
    for i in range(5, 150, 10):
        for j in range(5, 150, 10):
            x0 = i * scale
            y0 = j * scale
            size0 = scale * 0.32
            d.line((x0 - size0, y0, x0 + size0, y0), fill=(193, 227, 228, 80), width=1)
            d.line((x0, y0 - size0, x0, y0 + size0), fill=(193, 227, 228, 80), width=1)
    for p in data(directory, "manifests/building_positions.csv"):
        x0, y0 = float(p["x"]) * scale / 100, (150 - float(p["y"]) / 100) * scale
        r = scale * (0.82 if p["b"] == "TOWER_BUILDING" else 1.2)
        ink = (137, 191, 202, 148) if p["team"] == "100" else (220, 178, 142, 151)
        d.polygon(
            ((x0 - r, y0), (x0, y0 - r), (x0 + r, y0), (x0, y0 + r)),
            fill=(12, 25, 29, 236),
            outline=ink,
            width=2,
        )
        if p["b"] == "TOWER_BUILDING":
            d.ellipse((x0 - 2, y0 - 2, x0 + 2, y0 + 2), fill=ink)
    return image


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--output", type=Path, default=ROOT / "metis/public/river-map.webp")
    args = cli.parse_args()
    shade(args.directory).save(args.output, quality=94, method=6)
