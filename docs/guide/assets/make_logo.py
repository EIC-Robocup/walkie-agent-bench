"""Enlarge the small RoboCup 2027 logo for print: python make_logo.py <source.png>

The source is about 300 x 350 px of flat black and red. Enlarged as it is, its edges
blur on paper, so the edge is sharpened again at the new size. Shapes are unchanged."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

K = 6
src = Image.open(sys.argv[1]).convert("RGB")
inked = np.asarray(src).min(axis=2) < 235
ys, xs = np.where(inked)
src = src.crop((xs.min() - 3, ys.min() - 3, xs.max() + 4, ys.max() + 4))
a = np.asarray(src.resize((src.width * K, src.height * K), Image.BICUBIC)).astype(float)
cover = np.clip((255 - a[..., 1]) / 225, 0, 1)                       # black and red both absorb green
red = 255 - (255 - a[..., 0]) / np.maximum(cover, 0.05) > 105
alpha = np.clip((cover - 0.5) * 3.5 + 0.5, 0, 1)
out = np.zeros((*alpha.shape, 4), np.uint8)
out[red, :3] = (210, 35, 42)
out[..., 3] = (alpha * 255).round()
Image.fromarray(out).save(Path(__file__).with_name("robocup2027.png"), optimize=True)
