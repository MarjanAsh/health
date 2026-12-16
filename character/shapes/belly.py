"""Round belly for the 'mota' picture: the stretched black tank top bulges out over the shorts.
usage: belly.py in.png out.png cx cy rx ry"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
src, out = sys.argv[1], sys.argv[2]
CX, CY, RX, RY = map(int, sys.argv[3:7])
im = Image.open(src).convert("RGB"); A = np.asarray(im).astype(int); H, W, _ = A.shape
S = 2
lay = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
box = lambda cx, cy, rx, ry: [(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S]
d.ellipse(box(CX, CY, RX, RY), fill=(8, 8, 8, 255))                      # outline
d.ellipse(box(CX, CY, RX - 10, RY - 10), fill=(24, 24, 26, 255))          # shirt
# roundness: a soft grey shine up-left and a darker band low on the belly
sh = Image.new("RGBA", lay.size, (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
ds.arc(box(CX - 20, CY - 10, RX - 70, RY - 55), 195, 255, fill=(92, 92, 98, 255), width=22 * S)
ds.ellipse(box(CX - RX * 0.45, CY - RY * 0.42, 34, 20), fill=(110, 110, 116, 255))
sh = sh.filter(ImageFilter.GaussianBlur(9 * S))
lay = Image.alpha_composite(lay, Image.composite(sh, Image.new("RGBA", lay.size, (0, 0, 0, 0)), lay.split()[3]))
d = ImageDraw.Draw(lay)
d.arc(box(CX, CY + 40, 18, 12), 200, 340, fill=(0, 0, 0, 255), width=5 * S)  # navel dent in the stretched shirt
lay = lay.resize((W, H), Image.LANCZOS)
# keep the arms in front: do not paint over green skin above the elbows' bottom
g = (A[..., 1] > A[..., 0] + 25) & (A[..., 1] > A[..., 2] + 60)
keep = np.ones((H, W), bool); keep[: CY - 20][g[: CY - 20]] = False
al = np.asarray(lay.split()[3]).astype(float) * keep
lay.putalpha(Image.fromarray(al.astype(np.uint8)))
im.paste(lay, (0, 0), lay)
im.save(out); print("saved", out)
