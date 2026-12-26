"""Spreads the colour of a cut-out picture under its transparent pixels, so its reduced copies have no dark outline.

    python scripts/blender/look/bleed.py apps/web/public/textures/tree-cards.webp      # after `look.cjs --cards`
"""

import sys

import numpy as np
from PIL import Image, ImageFilter

path = sys.argv[1]
picture = np.asarray(Image.open(path).convert("RGBA")).astype(np.float32)
alpha = picture[..., 3] / 255
sure = np.where(alpha > 0.9, 1.0, 0.0)  # colours of half-seen pixels are already mixed with black
colour, weight = picture[..., :3] * sure[..., None], sure.copy()
for radius in (2, 6, 18, 60):

    def blur(x: np.ndarray, r: int = radius) -> np.ndarray:
        return np.asarray(Image.fromarray(x.astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32)

    near = blur(sure * 255) / 255
    hole = np.clip(1 - weight * 4, 0, 1)
    colour += np.stack([blur(picture[..., i] * sure) for i in range(3)], -1) * hole[..., None]
    weight += near * hole
flat = np.clip(colour / np.maximum(weight, 1e-4)[..., None], 0, 255)
out = np.dstack([np.where(sure[..., None] > 0, picture[..., :3], flat), np.where(alpha < 0.02, 0, picture[..., 3])]).astype(np.uint8)
Image.fromarray(out, "RGBA").save(path, "WEBP", quality=88, method=6, exact=True)
print(path, out[alpha < 0.02][:, :3].mean(0))
