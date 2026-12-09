"""Copies the 3D character's poses into assets/ with a soft blue rim glow baked in.
A pose that is not made yet falls back to the stand pose. Writes assets/poses.json."""
import json, os
from PIL import Image, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "..", "..", "character2", "poses")
POSES = ["thinking", "stand", "squat", "pushup", "plank", "walking", "flex"]
PAD = 50
info = {}
for p in POSES:
    src = os.path.join(SRC, f"{p}.png")
    real = os.path.exists(src)
    c = Image.open(src if real else os.path.join(SRC, "stand.png")).convert("RGBA")
    a = c.split()[3]; W, H = c.width + 2 * PAD, c.height + 2 * PAD
    A = Image.new("L", (W, H), 0); A.paste(a, (PAD, PAD))
    glow = A.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(min(255, v * 1.25)))
    g = Image.new("RGBA", (W, H), (120, 170, 255, 0)); g.putalpha(glow)
    rim = Image.new("RGBA", (W, H), (195, 218, 255, 0)); rim.putalpha(A.filter(ImageFilter.MaxFilter(5)))
    out = Image.alpha_composite(g, rim); out.alpha_composite(c, (PAD, PAD))
    out.save(os.path.join(ROOT, "assets", f"{p}.png"), optimize=True)
    info[p] = {"w": W, "h": H, "pad": PAD, "real": real}
    print(p, (W, H), "real" if real else "fallback: stand")
json.dump(info, open(os.path.join(ROOT, "assets", "poses.json"), "w"), indent=1)
