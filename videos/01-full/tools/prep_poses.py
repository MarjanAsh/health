"""Copies one character's poses into assets/ and writes assets/poses.json.

usage: python3 tools/prep_poses.py 3d        (new faceless 3D character, with a blue rim glow)
       python3 tools/prep_poses.py cartoon   (old cartoon character)
A pose that does not exist falls back to the stand pose. Body points are fractions of the
pose image (without the glow padding) and place the fat spots and muscle labels."""
import json, os, sys
from PIL import Image, ImageFilter, ImageOps
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHAR = sys.argv[1] if len(sys.argv) > 1 else "3d"
SRC = os.path.join(ROOT, "..", "..", {"3d": "character2", "cartoon": "character"}[CHAR], "poses")
POSES = ["thinking", "stand", "squat", "pushup", "plank", "walking", "flex"]
PAD = 50
POINTS = {
  "3d": {"stand": {"face": (0.50, 0.065), "armL": (0.12, 0.27), "armR": (0.88, 0.27), "belly": (0.50, 0.36), "thighL": (0.39, 0.68), "thighR": (0.61, 0.68)},
         "squat": {"muscle": (0.613, 0.609)}, "pushup": {"muscle": (0.24, 0.50)}, "plank": {"muscle": (0.323, 0.46)}},
  "cartoon": {"stand": {"face": (0.50, 0.10), "armL": (0.14, 0.35), "armR": (0.86, 0.35), "belly": (0.50, 0.43), "thighL": (0.35, 0.66), "thighR": (0.65, 0.66)},
              "squat": {"muscle": (0.45, 0.58)}, "pushup": {"muscle": (0.22, 0.50)}, "plank": {"muscle": (0.35, 0.52)}},
}[CHAR]
# mirrored so the head sits at the far left, away from the text column
FLIP = {"3d": set(), "cartoon": {"pushup"}}[CHAR]
info = {"char": CHAR, "poses": {}}
for p in POSES:
    src = os.path.join(SRC, f"{p}.png"); real = os.path.exists(src)
    c = Image.open(src if real else os.path.join(SRC, "stand.png")).convert("RGBA")
    if p in FLIP: c = ImageOps.mirror(c)
    W, H = c.width + 2 * PAD, c.height + 2 * PAD
    A = Image.new("L", (W, H), 0); A.paste(c.split()[3], (PAD, PAD))
    if CHAR == "3d":
        glow = A.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(min(255, v * 1.25)))
        g = Image.new("RGBA", (W, H), (120, 170, 255, 0)); g.putalpha(glow)
        rim = Image.new("RGBA", (W, H), (195, 218, 255, 0)); rim.putalpha(A.filter(ImageFilter.MaxFilter(5)))
        out = Image.alpha_composite(g, rim)
    else:
        sh = A.filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * 0.5))
        out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.putalpha(sh)
    out.alpha_composite(c, (PAD, PAD))
    out.save(os.path.join(ROOT, "assets", f"{p}.png"), optimize=True)
    pts = POINTS.get(p if real else "stand", {})
    if p == "thinking" and not real: pts = POINTS["stand"]
    info["poses"][p] = {"w": W, "h": H, "pad": PAD, "real": real,
                        "pts": {k: [(x * c.width + PAD) / W, (y * c.height + PAD) / H] for k, (x, y) in pts.items()}}
    print(p, (W, H), "real" if real else "fallback: stand")
json.dump(info, open(os.path.join(ROOT, "assets", "poses.json"), "w"), indent=1)
