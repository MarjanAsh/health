"""Push-up with sagging hips (kamar latki): bends the pushup picture down at the hips.
usage: sag.py <out.png> [amount px]"""
import sys
import numpy as np
from PIL import Image
SRC = "/home/user/health/character/canva-export/pushup_2.png"
A = float(sys.argv[2]) if len(sys.argv) > 2 else 170
im = np.asarray(Image.open(SRC).convert("RGB")).astype(np.float32)
H0, W, _ = im.shape
# floor shadow between the feet and the hands goes (it would bend with the body)
y, x = np.mgrid[0:H0, 0:W]
grey = (im.max(axis=2) - im.min(axis=2) < 14) & (im.min(axis=2) > 150) & (((y > 860) & (x > 300)) | ((y > 905) & (x > 150))) & (x < 1290)
im[grey] = 255
PADB = 260
im = np.pad(im, ((0, PADB), (0, 0), (0, 0)), constant_values=255)
H = H0 + PADB
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
# downward bump: 0 at the feet (x 180) and the shoulders (x 1330), deepest at the hips (x ~850)
x0, x1, xp = 180.0, 1330.0, 860.0
u = np.where(X < xp, (X - x0) / (xp - x0), (x1 - X) / (x1 - xp))
u = np.clip(u, 0, 1)
D = A * (np.sin(u * np.pi / 2) ** 2)
sy = Y - D
def sample(img, sx, sy):
    x0_ = np.floor(sx).astype(int); y0_ = np.floor(sy).astype(int)
    fx = (sx - x0_)[..., None]; fy = (sy - y0_)[..., None]
    def px(xx, yy):
        ok = (xx >= 0) & (xx < W) & (yy >= 0) & (yy < H)
        v = np.full(xx.shape + (3,), 255, np.float32); v[ok] = img[yy[ok], xx[ok]]; return v
    return (px(x0_, y0_) * (1 - fx) * (1 - fy) + px(x0_ + 1, y0_) * fx * (1 - fy)
            + px(x0_, y0_ + 1) * (1 - fx) * fy + px(x0_ + 1, y0_ + 1) * fx * fy)
out = sample(im, X, sy)
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(sys.argv[1]); print("saved", sys.argv[1])
