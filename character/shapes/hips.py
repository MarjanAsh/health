"""Forearm plank with the hips out of line (the wrong form): bends the plank picture at the hips.
usage: hips.py <out.png> <amount px>   (amount > 0: hips sag down, "kamar latki";
                                         amount < 0: hips up in the air, "kooley upar")
The shoulders (x 450) and the feet (x 1800) stay where they are; the hips (x 1080) move most."""
import sys
import numpy as np
from PIL import Image
SRC = "/home/user/health/character/canva-export/plank_2.png"
A = float(sys.argv[2])
im = np.asarray(Image.open(SRC).convert("RGB")).astype(np.float32)
H0, W, _ = im.shape
PAD = int(abs(A)) + 60
im = np.pad(im, ((PAD, 0), (0, 0), (0, 0)) if A < 0 else ((0, PAD), (0, 0), (0, 0)), constant_values=255)
H = H0 + PAD
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
x0, x1, xp = 450.0, 1800.0, 1080.0
u = np.clip(np.where(X < xp, (X - x0) / (xp - x0), (x1 - X) / (x1 - xp)), 0, 1)
D = A * (np.sin(u * np.pi / 2) ** 2)
sx, sy = X, Y - D
x0_ = np.floor(sx).astype(int); y0_ = np.floor(sy).astype(int)
fx = (sx - x0_)[..., None]; fy = (sy - y0_)[..., None]
def px(xx, yy):
    ok = (xx >= 0) & (xx < W) & (yy >= 0) & (yy < H)
    v = np.full(xx.shape + (3,), 255, np.float32); v[ok] = im[yy[ok], xx[ok]]; return v
out = (px(x0_, y0_) * (1 - fx) * (1 - fy) + px(x0_ + 1, y0_) * fx * (1 - fy)
       + px(x0_, y0_ + 1) * (1 - fx) * fy + px(x0_ + 1, y0_ + 1) * fx * fy)
# the white shoes: grey 238 at most, so add_pose does not cut their insides out as background
top = 520 + (PAD if A < 0 else 0)
out[top:top + 400, 1550:] = np.minimum(out[top:top + 400, 1550:], 238)
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(sys.argv[1]); print("saved", sys.argv[1], out.shape)
