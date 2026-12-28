"""Render a 48-exposure studio lighting atlas in the Higgsfield media sandbox."""

import numpy as np
from PIL import Image

h, w = 108, 192
y, x = np.mgrid[:h, :w] / h
atlas = np.zeros((h * 6, w * 8), np.uint8)
for i in range(48):
    p = i / 47
    t = p * p * (3 - 2 * p)
    a = x + 0.54 * y
    key = np.exp(-(((a - 0.15 - 1.84 * t) / 0.34) ** 2))
    rim = np.exp(-(((a - 0.53 - 1.84 * t) / 0.052) ** 2))
    falloff = np.exp(-((y - 0.23) ** 2 * 2 + (x - 0.95) ** 2 * 0.48))
    glint = np.exp(-(((x - 0.32 * y - 1.7 + 0.64 * t) / 0.25) ** 2))
    field = falloff * (0.23 + 0.55 * key + 0.08 * rim) + 0.18 * glint
    atlas[i // 8 * h : (i // 8 + 1) * h, i % 8 * w : (i % 8 + 1) * w] = np.clip(255 * field, 0, 255)
Image.fromarray(atlas).save("studio.png", optimize=True)
