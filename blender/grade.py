"""Camera finish on the linear render: haze, falling snow, lens glow, AgX film curve. usage: grade.py in.exr out.png frame"""
import sys, math, os, numpy as np, OpenEXR
from scipy.ndimage import gaussian_filter, maximum_filter, minimum_filter, zoom
rg = np.random.default_rng(5); NF = 5200; FL = rg.random((NF, 3)); FS = rg.random((NF, 4)); BOX = np.array([26, 32, 11.0])
def agx(x):
    """AgX base curve (public polynomial fit of Troy Sobotka's transform), linear Rec.709 in, display sRGB out."""
    A = np.array([[.842479062253094, .0423282422610123, .0423756549057051], [.0784335999999992, .878468636469772, .0784336], [.0792237451477643, .0791661274605434, .879142973793104]]); B = np.array([[1.19687900512017, -.0528968517574562, -.0529716355144438], [-.0980208811401368, 1.15190312990417, -.0980434501171241], [-.0990297440797205, -.0989611768448433, 1.15107367264116]])
    v = np.clip(np.log2(np.maximum(x @ A, 1e-10)), -12.47393, 4.026069); v = (v + 12.47393) / 16.5; v = 15.5 * v ** 6 - 40.14 * v ** 5 + 31.96 * v ** 4 - 6.868 * v ** 3 + .4298 * v ** 2 + .1191 * v - .00232; return np.clip(v @ B, 0, 1)
def soft(a, s):
    """Gaussian blur of an H x W x 3 picture. A wide one is made on a reduced picture and drawn up again: five times faster, the same to within a fraction of one step of the finished picture"""
    n = int(s / 5); H, W = a.shape[:2]
    if n < 2: return gaussian_filter(a, (s, s, 0))
    h, w = -(-H // n), -(-W // n); b = np.pad(a, ((0, h * n - H), (0, w * n - W), (0, 0)), 'symmetric').reshape(h, n, w, n, 3).mean((1, 3)); v = math.sqrt(max(s * s - (n * n - 1) / 12 - n * n / 6, 0)) / n; b = gaussian_filter(b, (v, v, 0))      # what averaging and drawing up blur by themselves is taken off
    def up(b, m, ax): x = np.clip((np.arange(m) + .5) / n - .5, 0, b.shape[ax] - 1); i = np.minimum(x.astype(int), b.shape[ax] - 2); f = (x - i).astype('f4').reshape((-1, 1, 1) if ax == 0 else (1, -1, 1)); return np.take(b, i, ax) * (1 - f) + np.take(b, i + 1, ax) * f
    return up(up(b, H, 0), W, 1).astype(a.dtype)
CYCLE = float(os.environ.get('LIFE_PERIOD') or 60)   # seconds after which the snowfall repeats exactly, the same as life.py's: the length of journey.LOOP or whole times that; every flake makes whole trips through the box in that time
def flakes(img, dist, cam, t, lens):
    """Falling snow fixed in the world: a box of flakes that wraps round the travelling camera. cam(t) -> position, target, lens."""
    H, W = dist.shape; F = lens / 36 * W; dt = 1 / 48; r1, r2 = (np.round((1 + 2 * FS[:, k]) * CYCLE / 6.2831853) * 6.2831853 / CYCLE for k in (2, 1)); drift = np.maximum(np.round(np.array([.5, .15]) * CYCLE / BOX[:2]), 1) * BOX[:2] / CYCLE; fall = np.maximum(np.round((1.1 + 1.1 * FS[:, 0]) * CYCLE / BOX[2]), 1) * BOX[2] / CYCLE
    def pos(q): return FL * BOX + np.stack([drift[0] * q + .25 * np.sin(q * r1 + 6.28 * FS[:, 3]), drift[1] * q + .2 * np.cos(q * r2 + 6.28 * FS[:, 3]), -fall * q], 1)
    def basis(q): c, g, _ = cam(q); f = (g - c) / np.linalg.norm(g - c); r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); return c, f, r, np.cross(r, f)
    B0, B1 = basis(t), basis(t + dt); ce = B0[0] + B0[1] * 13; p = (pos(t) - ce + BOX / 2) % BOX + ce - BOX / 2; q = p + pos(t + dt) - pos(t); add = np.zeros((H, W), 'f4')
    pr = lambda p, b: (lambda d: (W / 2 + F * (d @ b[2]) / np.maximum(d @ b[1], .1), H / 2 - F * (d @ b[3]) / np.maximum(d @ b[1], .1), d @ b[1]))(p - b[0])
    x, y, z = pr(p, B0); x2, y2, _ = pr(q, B1); foc = 9.
    for i in np.where((z > 1.6) & (x > -40) & (x < W + 40) & (y > -40) & (y < H + 40))[0]:
        rad = max(.55, F * (.0042 + .004 * FS[i, 3]) / z[i]); coc = abs(1 / z[i] - 1 / foc) * W * .010; s = math.hypot(rad, coc); L = min(W * .03, math.hypot(x2[i] - x[i], y2[i] - y[i])); a = min(.9, .95 * (rad / s) ** 2 / (1 + L / (2.5 * s))) * min(1, (z[i] - 1.6) / 1.2); R = int(s * 2.2 + L / 2 + 2); X, Y = int(x[i]), int(y[i]); x0, x1, y0, y1 = max(0, X - R), min(W, X + R + 1), max(0, Y - R), min(H, Y + R + 1)
        if x0 >= x1 or y0 >= y1 or a < .01: continue
        gy, gx = np.mgrid[y0:y1, x0:x1]; dx, dy = x2[i] - x[i], y2[i] - y[i]; n = math.hypot(dx, dy) + 1e-6; dx, dy = dx / n, dy / n; al = (gx - x[i]) * dx + (gy - y[i]) * dy; pe = (gx - x[i]) * -dy + (gy - y[i]) * dx; e = np.maximum(np.abs(al) - L / 2, 0); add[y0:y1, x0:x1] = np.maximum(add[y0:y1, x0:x1], a * np.exp(-((e ** 2 + pe ** 2) / (s * s)) * 1.2) * (dist[y0:y1, x0:x1] > z[i]))
    lit = soft(img, H / 14); c = lit * 1.25 + np.array([.10, .13, .20]); return img * (1 - add[..., None]) + c * add[..., None]
def guided(fg, img, r=2, eps=2e-4):
    """The haze follows the edges of the finished picture, not the grain of the distance pass, which is not denoised (guided filter of He, Sun and Tang on the logarithm of the colours)."""
    from scipy.ndimage import uniform_filter as U
    g = np.log2(np.maximum(img, 1e-3)).astype('f4') / 12; u = lambda x: U(x, 2 * r + 1, mode='nearest'); m = [u(g[..., i]) for i in range(3)]; mf = u(fg); c = np.stack([u(g[..., i] * fg) - m[i] * mf for i in range(3)], -1); S = {}
    for i in range(3):
        for j in range(i, 3): S[i, j] = u(g[..., i] * g[..., j]) - m[i] * m[j]
    p, q, r_, s, t, v = (S[k].astype('f8') + eps * (k[0] == k[1]) for k in ((0, 0), (0, 1), (0, 2), (1, 1), (1, 2), (2, 2))); A, B, C, D, E, F = s * v - t * t, r_ * t - q * v, q * t - r_ * s, p * v - r_ * r_, q * r_ - p * t, p * s - q * q; x, y, z = (c[..., i] for i in range(3))     # the symmetric 3 x 3 system of every pixel, solved by its inverse
    a = (np.stack([A * x + B * y + C * z, B * x + D * y + E * z, C * x + E * y + F * z], -1) / (p * A + q * B + r_ * C)[..., None]).astype('f4'); b = mf - sum(a[..., i] * m[i] for i in range(3)); return (sum(u(a[..., i]) * g[..., i] for i in range(3)) + u(b)).clip(0, .6)
STILL = lambda q: (np.zeros(3), np.array([0., 10., 0.]), 35.)
def grade(src, dst, t=0., cam=STILL):
    from PIL import Image
    ch = {f"{p.header.get('name', '')}|{k}": v.pixels.astype('f4') for p in OpenEXR.File(src).parts for k, v in p.channels.items()}
    def g(k):
        c = {n: v for n, v in ch.items() if k in n}; one = next(iter(c.values())); return one if one.ndim == 3 or len(c) == 1 else np.stack([next(v for n, v in c.items() if n.endswith('.' + q) or n.endswith('|' + q)) for q in 'RGB'], -1)
    img = g('Combined')[..., :3]; m = g('Mist'); m = m[..., 0] if m.ndim == 3 else m; dist = m * 400; H, W = m.shape
    # haze: cool distance fog, carrying the scattered glow of the street; it only ever thickens with distance (the pass ends at 400 m, so it levels off before that)
    # a pixel half roof, half sky has a mean distance that belongs to neither: mix the two hazes, not the distances
    fog = lambda d: .52 * (1 - np.exp(-(d / 135) ** 1.4)); lo, hi = minimum_filter(dist, 5), maximum_filter(dist, 5); k = (dist - lo) / np.maximum(hi - lo, 1e-3); fg = fog(lo) * (1 - k) + fog(hi) * k; fg = guided(fg, img)
    hz = np.linspace(0, 1, H)[:, None]; sky = np.array([.030, .046, .090]); wide = soft(img, H / 9); img = img * (1 - fg[..., None] * .82) + (sky + wide * .55) * (fg[..., None] * .82)
    img = flakes(img, dist, cam, t, cam(t)[2])
    # lens glow
    hot = np.minimum(img, 30); lum = hot.max(-1, keepdims=True); hot = hot * np.clip((lum - .8) / 1.2, 0, 1); bl = sum(wt * soft(hot, H * r) for r, wt in ((.0025, .16), (.008, .10), (.025, .065), (.07, .04))); img = img + bl; img = img * 2 ** .75
    yy, xx = np.mgrid[0:H, 0:W]; v = ((xx / W - .5) ** 2 + ((yy / H - .5) * .8) ** 2); img = img * (1 - .75 * v)[..., None]; out = agx(img); out = out + .55 * (out - .5) * (1 - np.abs(2 * out - 1)); l = out.mean(-1, keepdims=True); out = np.clip(l + (out - l) * 1.22, 0, 1)
    Image.fromarray((out * 255 + .5 * np.random.default_rng(1).random(out.shape)).clip(0, 255).astype('u1')).save(dst, quality=96) if str(dst).endswith('.jpg') else Image.fromarray((out * 255 + .5).astype('u1')).save(dst)
if __name__ == '__main__':  # with a fourth argument of 1 (test stills) the camera stands still; otherwise frame number at 24 fps of the film
    if sys.argv[4:] == ['1']: grade(sys.argv[1], sys.argv[2])
    else: sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import journey; grade(sys.argv[1], sys.argv[2], int(sys.argv[3]) / journey.FPS, journey.camera)
