"""Adds a character pose from a white-background picture (a Canva export) to the engine.

usage: python3 engine/add_pose.py <pose name> <white-background png> [--th 228] [--flip]
Writes character/canva-export/<pose>_2.png (the source), character/poses/<pose>.png (sticker:
background cut out, white outline, hard shadow), engine/assets/short/<pose>.png (the same) and
engine/assets/full/<pose>.png (padded, soft shadow) with its entry in assets/full/poses.json.
--flip mirrors the pose (e.g. so a side view faces the text). Then add the pose to BOX in
build_short.py and build_full.py and to IDLE in motion.py."""
import json, os, shutil, sys
from collections import deque
import numpy as np
from PIL import Image, ImageFilter, ImageOps

ENGINE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(ENGINE))
pose, src = sys.argv[1], sys.argv[2]
TH = int(sys.argv[sys.argv.index("--th") + 1]) if "--th" in sys.argv else 228
im = Image.open(src).convert("RGB")
if "--flip" in sys.argv: im = ImageOps.mirror(im)
os.makedirs(f"{ROOT}/character/canva-export", exist_ok=True)
im.save(f"{ROOT}/character/canva-export/{pose}_2.png", optimize=True)

# background: near-white pixels joined to the border, plus big pure-white islands (gaps between arm and body)
a = np.asarray(im).astype(int); h, w, _ = a.shape
white = (a.min(axis=2) > TH) & ((a.max(axis=2) - a.min(axis=2)) < 22)
bg = np.zeros((h, w), bool); q = deque()
for x in range(w):
    for y in (0, h - 1):
        if white[y, x] and not bg[y, x]: bg[y, x] = True; q.append((y, x))
for y in range(h):
    for x in (0, w - 1):
        if white[y, x] and not bg[y, x]: bg[y, x] = True; q.append((y, x))
while q:
    y, x = q.popleft()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ny, nx = y + dy, x + dx
        if 0 <= ny < h and 0 <= nx < w and white[ny, nx] and not bg[ny, nx]: bg[ny, nx] = True; q.append((ny, nx))
strict = (a.min(axis=2) > 240) & ((a.max(axis=2) - a.min(axis=2)) < 10) & ~bg
seen = np.zeros_like(strict)
for sy, sx in zip(*np.nonzero(strict)):
    if seen[sy, sx]: continue
    comp = [(sy, sx)]; seen[sy, sx] = True; i = 0
    while i < len(comp):
        y, x = comp[i]; i += 1
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and strict[ny, nx] and not seen[ny, nx]: seen[ny, nx] = True; comp.append((ny, nx))
    if len(comp) > 1500:
        ys, xs = zip(*comp); bg[list(ys), list(xs)] = True

alpha = Image.fromarray(np.where(bg, 0, 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
rgba = im.convert("RGBA"); rgba.putalpha(alpha)
rgba = rgba.crop(alpha.point(lambda v: 255 if v > 20 else 0).getbbox())

# sticker: white outline and a hard shadow, like the first seven poses
pad = 40
canvas = (rgba.width + pad * 2, rgba.height + pad * 2)
Ab = Image.new("L", canvas, 0); Ab.paste(rgba.split()[3], (pad, pad))
stroke = Ab.filter(ImageFilter.MaxFilter(17)).point(lambda v: 255 if v > 40 else 0)
shadow = Image.new("RGBA", canvas, (20, 20, 20, 0)); sh = Image.new("L", canvas, 0); sh.paste(stroke, (10, 12))
shadow.putalpha(sh.point(lambda v: int(v * 0.85)))
outline = Image.new("RGBA", canvas, (255, 255, 255, 0)); outline.putalpha(stroke)
out = Image.alpha_composite(shadow, outline)
layer = Image.new("RGBA", canvas, (0, 0, 0, 0)); layer.paste(rgba, (pad, pad), rgba)
out = Image.alpha_composite(out, layer)
out.save(f"{ROOT}/character/poses/{pose}.png", optimize=True)
shutil.copy(f"{ROOT}/character/poses/{pose}.png", f"{ENGINE}/assets/short/{pose}.png")

# full video: 50 px padding and a soft shadow (as videos/01-full/tools/prep_poses.py)
PAD = 50; c = out
W, H = c.width + 2 * PAD, c.height + 2 * PAD
A = Image.new("L", (W, H), 0); A.paste(c.split()[3], (PAD, PAD))
full = Image.new("RGBA", (W, H), (0, 0, 0, 0)); full.putalpha(A.filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * 0.5)))
full.alpha_composite(c, (PAD, PAD))
full.save(f"{ENGINE}/assets/full/{pose}.png", optimize=True)
pj = json.load(open(f"{ENGINE}/assets/full/poses.json"))
pj["poses"][pose] = {"w": W, "h": H, "pad": PAD, "real": True, "pts": {}}
json.dump(pj, open(f"{ENGINE}/assets/full/poses.json", "w"), indent=1)
print(pose, "sticker", out.size, "full", (W, H))
