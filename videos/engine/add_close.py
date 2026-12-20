"""Adds a close-up (head and shoulders) of the Pehlwan for broll cutaways ("close" in a line's broll list).

usage: python3 engine/add_close.py <name> <white-background png> [--th 232]
Cuts the white background out (only white joined to the picture's edge, so teeth and eyes stay),
adds the white sticker outline and writes engine/assets/close/<name>.png."""
import os, sys
from collections import deque
import numpy as np
from PIL import Image, ImageFilter

ENGINE = os.path.dirname(os.path.abspath(__file__))
name, src = sys.argv[1], sys.argv[2]
TH = int(sys.argv[sys.argv.index("--th") + 1]) if "--th" in sys.argv else 232
im = Image.open(src).convert("RGB"); a = np.asarray(im).astype(int); h, w, _ = a.shape
white = (a.min(axis=2) > TH) & ((a.max(axis=2) - a.min(axis=2)) < 20)
bg = np.zeros((h, w), bool); q = deque()
for x in range(w):
    if white[0, x]: bg[0, x] = True; q.append((0, x))
for y in range(h):
    for x in (0, w - 1):
        if white[y, x] and not bg[y, x]: bg[y, x] = True; q.append((y, x))
while q:
    y, x = q.popleft()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ny, nx = y + dy, x + dx
        if 0 <= ny < h and 0 <= nx < w and white[ny, nx] and not bg[ny, nx]: bg[ny, nx] = True; q.append((ny, nx))
alpha = Image.fromarray(np.where(bg, 0, 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
rgba = im.convert("RGBA"); rgba.putalpha(alpha)
box = alpha.point(lambda v: 255 if v > 20 else 0).getbbox(); rgba = rgba.crop((box[0], box[1], box[2], h))
pad = 24
canvas = (rgba.width + pad * 2, rgba.height + pad)
A = Image.new("L", canvas, 0); A.paste(rgba.split()[3], (pad, pad))
stroke = A.filter(ImageFilter.MaxFilter(13)).point(lambda v: 255 if v > 40 else 0)
out = Image.new("RGBA", canvas, (255, 255, 255, 0)); out.putalpha(stroke)
layer = Image.new("RGBA", canvas, (0, 0, 0, 0)); layer.paste(rgba, (pad, pad), rgba)
out = Image.alpha_composite(out, layer)
os.makedirs(f"{ENGINE}/assets/close", exist_ok=True)
out.save(f"{ENGINE}/assets/close/{name}.png", optimize=True)
print(name, out.size)
