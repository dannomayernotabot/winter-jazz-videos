"""Camera finish on the linear render: haze, falling snow, lens glow, AgX film curve. usage: grade.py in.exr out.png frame total"""
import sys, math, os, numpy as np, OpenEXR
from scipy.ndimage import gaussian_filter, zoom
P = 96.0; rg = np.random.default_rng(5); NF = 5200; FL = rg.random((NF, 3)); FS = rg.random((NF, 4)); BOX = np.array([26, 32, 11.0])
def agx(x):
    """AgX base curve (public polynomial fit of Troy Sobotka's transform), linear Rec.709 in, display sRGB out."""
    A = np.array([[.842479062253094, .0423282422610123, .0423756549057051], [.0784335999999992, .878468636469772, .0784336], [.0792237451477643, .0791661274605434, .879142973793104]]); B = np.array([[1.19687900512017, -.0528968517574562, -.0529716355144438], [-.0980208811401368, 1.15190312990417, -.0980434501171241], [-.0990297440797205, -.0989611768448433, 1.15107367264116]])
    v = np.clip(np.log2(np.maximum(x @ A, 1e-10)), -12.47393, 4.026069); v = (v + 12.47393) / 16.5; v = 15.5 * v ** 6 - 40.14 * v ** 5 + 31.96 * v ** 4 - 6.868 * v ** 3 + .4298 * v ** 2 + .1191 * v - .00232; return np.clip(v @ B, 0, 1)
def flakes(img, dist, cam, tgt, u, lens=29):
    """Snow in a box that wraps round the camera; whole numbers of wraps per loop keep it seamless."""
    H, W = dist.shape; f = (tgt - cam) / np.linalg.norm(tgt - cam); r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); up = np.cross(r, f); F = lens / 36 * W; k = np.array([0, 0, -np.round(3 + 3 * FS[:, 0])], dtype=object); fall = np.round(3 + 3 * FS[:, 0]); drift = np.round(FS[:, 1] * 2 - 1)
    def pos(v, c): sw = .25 * np.sin(2 * np.pi * (np.round(4 + 6 * FS[:, 2]) * v + FS[:, 3])); return np.stack([FL[:, 0] * BOX[0] + drift * BOX[0] * v + sw, FL[:, 1] * BOX[1] + sw * .7, FL[:, 2] * BOX[2] - fall * BOX[2] * v], 1)
    ce = cam + f * 13; ce[2] = 4.2; w = lambda p: (p - ce + BOX / 2) % BOX + ce - BOX / 2; p = w(pos(u, cam)); q = p + pos(u + .0006, cam) - pos(u, cam)
    add = np.zeros((H, W), 'f4')
    pr = lambda p, c: (lambda d: (W / 2 + F * (d @ r) / np.maximum(d @ f, .1), H / 2 - F * (d @ up) / np.maximum(d @ f, .1), d @ f))(p - c)
    x, y, z = pr(p, cam); x2, y2, _ = pr(q, cam + np.array([0, P * .0006, 0]))
    for i in np.where((z > 1.6) & (x > -40) & (x < W + 40) & (y > -40) & (y < H + 40))[0]:
        rad = max(.55, F * (.0042 + .004 * FS[i, 3]) / z[i]); coc = abs(1 / z[i] - 1 / 7.6) * W * .010; s = math.hypot(rad, coc); L = min(18., math.hypot(x2[i] - x[i], y2[i] - y[i])); a = min(.9, .95 * (rad / s) ** 2 / (1 + L / (2.5 * s))) * min(1, (z[i] - 1.6) / 1.2); R = int(s * 2.2 + L / 2 + 2); X, Y = int(x[i]), int(y[i]); x0, x1, y0, y1 = max(0, X - R), min(W, X + R + 1), max(0, Y - R), min(H, Y + R + 1)
        if x0 >= x1 or y0 >= y1 or a < .01: continue
        gy, gx = np.mgrid[y0:y1, x0:x1]; dx, dy = x2[i] - x[i], y2[i] - y[i]; n = math.hypot(dx, dy) + 1e-6; dx, dy = dx / n, dy / n; al = (gx - x[i]) * dx + (gy - y[i]) * dy; pe = (gx - x[i]) * -dy + (gy - y[i]) * dx; e = np.maximum(np.abs(al) - L / 2, 0); add[y0:y1, x0:x1] = np.maximum(add[y0:y1, x0:x1], a * np.exp(-((e ** 2 + pe ** 2) / (s * s)) * 1.2) * (dist[y0:y1, x0:x1] > z[i]))
    lit = gaussian_filter(img, (H / 14, H / 14, 0)); c = lit * 1.25 + np.array([.10, .13, .20]); return img * (1 - add[..., None]) + c * add[..., None]
def grade(src, dst, u):
    from PIL import Image
    ch = {f"{p.header.get('name', '')}|{k}": v.pixels.astype('f4') for p in OpenEXR.File(src).parts for k, v in p.channels.items()}
    def g(k):
        c = {n: v for n, v in ch.items() if k in n}; one = next(iter(c.values())); return one if one.ndim == 3 or len(c) == 1 else np.stack([next(v for n, v in c.items() if n.endswith('.' + q) or n.endswith('|' + q)) for q in 'RGB'], -1)
    img = g('Combined')[..., :3]; m = g('Mist'); m = m[..., 0] if m.ndim == 3 else m; dist = m * 400; H, W = m.shape
    # haze: cool distance fog, carrying the scattered glow of the street
    fg = 1 - np.exp(-(np.minimum(dist, 330) / 210) ** 1.3); fg *= np.where(dist > 395, .55, 1); hz = np.linspace(0, 1, H)[:, None]; sky = np.array([.030, .046, .090]); wide = gaussian_filter(img, (H / 9, H / 9, 0)); img = img * (1 - fg[..., None] * .82) + (sky + wide * .55) * (fg[..., None] * .82)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); y = P * u; s = lambda k, p=0: math.sin(2 * math.pi * (k * u + p)); sx = .22 * s(1, .1); cam = np.array([sx * .5 + 1.05 + .75 * s(1, .3), y - 7.0 - .5 * s(1, .55), 3.15 + .2 * s(2, .2)]); tgt = np.array([sx * .6 - .1 + .35 * s(1, .6), y + 5., 1.35 + .08 * s(2)]); img = flakes(img, dist, cam, tgt, u)
    # lens glow
    hot = np.minimum(img, 30); lum = hot.max(-1, keepdims=True); hot = hot * np.clip((lum - .8) / 1.2, 0, 1); bl = sum(wt * gaussian_filter(hot, (H * r, H * r, 0)) for r, wt in ((.0025, .16), (.008, .10), (.025, .065), (.07, .04))); img = img + bl; img = img * 2 ** .75
    yy, xx = np.mgrid[0:H, 0:W]; v = ((xx / W - .5) ** 2 + ((yy / H - .5) * .8) ** 2); img = img * (1 - .75 * v)[..., None]; out = agx(img); out = out + .55 * (out - .5) * (1 - np.abs(2 * out - 1)); l = out.mean(-1, keepdims=True); out = np.clip(l + (out - l) * 1.22, 0, 1)
    Image.fromarray((out * 255 + .5 * np.random.default_rng(1).random(out.shape)).clip(0, 255).astype('u1')).save(dst, quality=96) if str(dst).endswith('.jpg') else Image.fromarray((out * 255 + .5).astype('u1')).save(dst)
if __name__ == '__main__': grade(sys.argv[1], sys.argv[2], int(sys.argv[3]) / int(sys.argv[4]))
