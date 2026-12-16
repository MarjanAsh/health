"""Body-shape variants of the Pehlwan by liquify-style warps of the white-background stand picture.
usage: warp.py <variant> <out.png>   variants: patla, mota, murgi (upar pehlwan, neeche patli taangein)
Coordinates are in the 1080x1920 source; the picture is padded 220 px left/right first."""
import sys
import numpy as np
from PIL import Image

v = sys.argv[1]
SRC = "/home/user/health/character/canva-export/" + ("surprised_2.png" if v == "mota" else "stand_2.png")
PAD = 220
im = np.asarray(Image.open(SRC).convert("RGB")).astype(np.float32)
H, W0, _ = im.shape
im = np.pad(im, ((0, 0), (PAD, PAD), (0, 0)), constant_values=255)
W = W0 + 2 * PAD
CX = (790 if v == "mota" else 540) + PAD

def ss(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

def lerp_rows(y, table):
    ys = np.array([r[0] for r in table], float)
    return [np.interp(y, ys, np.array([r[i] for r in table], float)) for i in range(1, len(table[0]))]

def sample(img, sx, sy):
    x0 = np.floor(sx).astype(int); y0 = np.floor(sy).astype(int)
    fx = (sx - x0)[..., None]; fy = (sy - y0)[..., None]
    out = np.zeros(sx.shape + (3,), np.float32)
    def px(xx, yy):
        ok = (xx >= 0) & (xx < W) & (yy >= 0) & (yy < H)
        v = np.full(xx.shape + (3,), 255, np.float32)
        v[ok] = img[yy[ok], xx[ok]]
        return v
    out = (px(x0, y0) * (1 - fx) * (1 - fy) + px(x0 + 1, y0) * fx * (1 - fy)
           + px(x0, y0 + 1) * (1 - fx) * fy + px(x0 + 1, y0 + 1) * fx * fy)
    return out

def row_map(X, Y, table):
    """table rows: (y, T_src half-width of the torso, torso scale, arm thickness factor).
    Output torso half-width = T*ts; beyond it the arms are scaled by fa (thinner < 1)."""
    T, ts, fa = lerp_rows(Y[:, 0], table)
    T = T[:, None]; ts = ts[:, None]; fa = fa[:, None]
    r = np.abs(X - CX); sgn = np.sign(X - CX)
    To = T * ts
    rs = np.where(r < To, r / ts, T + (r - To) / fa)
    return CX + sgn * rs

def legs_map(X, Y, f, y0=1330, y1=1385, y2=1600, y3=1655, centers=(330, 750), hw=105):
    w = (ss(y0, y1, Y) * (1 - ss(y2, y3, Y)))
    fe = 1 + (f - 1) * w
    out = X.copy()
    for i, c in enumerate(centers):
        c = c + PAD
        side = (X < CX) if i == 0 else (X >= CX)
        d = np.abs(X - c); s = np.sign(X - c)
        ho = hw * fe
        src = np.where(d < ho, d / fe, hw + (d - ho))
        out = np.where(side, c + s * src, out)
    return out

def bulge(X, Y, cx, cy, R, k, sy=1.0):
    dx = X - cx; dy = (Y - cy) / sy
    d = np.sqrt(dx * dx + dy * dy)
    t = np.clip(1 - d / R, 0, 1)
    f = 1 - k * t * t
    return cx + dx * f, cy + dy * sy * f

Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
if v == "patla":
    # y, torso half-width, torso scale, arm factor
    tab = [(0, 230, 1, 1), (330, 230, 1, 1), (420, 235, .80, .46), (900, 205, .80, .46),
           (1000, 260, .86, .55), (1080, 300, .88, 1), (1340, 315, .88, 1), (1400, 315, 1, 1), (1920, 315, 1, 1)]
    sx = row_map(X, Y, tab)
    sx = legs_map(sx, Y, .5)
    sy = Y
elif v == "mota":
    bx, by = bulge(X, Y, CX, 1000, 540, .5, sy=.9)          # round belly
    fx_, fy_ = bulge(bx, by, CX, 390, 190, .13)             # fuller cheeks
    tab = [(0, 300, 1, 1), (560, 300, 1, 1), (800, 240, 1.12, 1), (1000, 215, 1.22, 1), (1100, 215, 1.18, 1),
           (1300, 300, 1.08, 1), (1560, 330, 1.0, 1), (2245, 330, 1, 1)]
    sx = row_map(fx_, fy_, tab)
    sx = legs_map(sx, fy_, 1.3, y0=1560, y1=1610, y2=1900, y3=1950, centers=(545, 1025), hw=135)
    sy = fy_
elif v == "murgi":
    tab = [(0, 230, 1, 1), (330, 230, 1, 1), (430, 235, 1.07, 1.16), (900, 205, 1.02, 1.16),
           (1000, 260, 1.0, 1.08), (1080, 300, 1, 1), (1920, 300, 1, 1)]
    sx = row_map(X, Y, tab)
    sx = legs_map(sx, Y, .40, y0=1325, y1=1365)
    sy = Y
else:
    sys.exit("unknown variant")
out = sample(im, sx, sy)
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(sys.argv[2])
print("saved", sys.argv[2], out.shape)
