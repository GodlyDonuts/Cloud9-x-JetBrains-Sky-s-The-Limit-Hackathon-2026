"""Generate the illustrative relief under the plan overlays. Optional art build only."""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom

scale = 3
height, width = 440 * scale, 660 * scale
y, x = np.mgrid[:height, :width] / scale
u = ((x - 330) / 294 + (220 - y) / 183 + 1) / 2
v = u - (x - 330) / 294
rng = np.random.default_rng(490)


def noise(n):
    values = rng.normal(size=(n, n))
    return zoom(values, (height/n, width/n), order=3)


def smooth(t):
    a = np.clip(t, 0, 1)
    return a*a*(3-2*a)


# Arbitrary relief. Lanes are corridors and the river is an east-west valley.
limit = np.minimum.reduce([u, v, 1-u, 1-v])
d = u - v
river = abs(u + v - 1 + .028*np.sin(10*d) + .017*np.sin(21*d))
edge = np.minimum.reduce([abs(limit-.07), abs(d)*.66, river*.57])
hill = (noise(14)*.37 + noise(27)*.2 + noise(54)*.105 + noise(108)*.055 + noise(230)*.024)
# Carve an original network of passes connecting the three lanes.
passes = np.minimum.reduce([
    abs(np.minimum(u,1-u)-.26+.025*np.sin(18*v)),
    abs(np.minimum(v,1-v)-.26+.025*np.sin(18*u)),
    abs(np.minimum(u,1-u)+np.minimum(v,1-v)-.57+.026*np.cos(19*d))
])
edge = np.minimum(edge, .92*passes+.008)
relief = smooth((edge-.012)/.042) * smooth(limit/.043) * np.clip(.53+hill*.32, .05, .98)
relief += .025*noise(127) + .008*noise(293)
dy, dx = np.gradient(gaussian_filter(relief, 2.3))
light = np.clip((dy + dx*.56)*38, -.8, .9)
contour = np.exp(-((np.mod(gaussian_filter(relief, 2)*9, 1)-.5)/.105)**2)
glint = (relief*.53 + light*.45 + contour*.53*relief + .075*rng.normal(size=x.shape))
base = np.array([21.,34.,38.])
color = base + glint[:, :, None] * np.array([88, 111, 108])
water = (1-smooth((river-.032)/.04)) * smooth(limit/.12)
color += water[:, :, None] * np.array([6.,43.,51.])
alpha = smooth((limit+.002)/.004)
img = np.dstack((np.clip(color, 0, 255), alpha*255)).astype('uint8')
dest = Path(__file__).resolve().parents[1] / 'metis/public/terrain.webp'
Image.fromarray(img).save(dest, quality=93, method=6)
