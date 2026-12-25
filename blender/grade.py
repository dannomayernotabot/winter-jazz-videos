"""Camera finish on the linear render: haze, falling snow, lens glow, AgX film curve. usage: grade.py in.exr out.png frame
The work on the pixels is done by grade.c (compiled on first use into build/grade.so, one core); finish() does it to a picture in memory, grade() from file to file."""
import sys, math, os, ctypes, subprocess, numpy as np
rg = np.random.default_rng(5); NF = 5200; FL = rg.random((NF, 3)); FS = rg.random((NF, 4)); BOX = np.array([26, 32, 11.0])
def agx(x):
    """AgX base curve (public polynomial fit of Troy Sobotka's transform), linear Rec.709 in, display sRGB out."""
    A = np.array([[.842479062253094, .0423282422610123, .0423756549057051], [.0784335999999992, .878468636469772, .0784336], [.0792237451477643, .0791661274605434, .879142973793104]]); B = np.array([[1.19687900512017, -.0528968517574562, -.0529716355144438], [-.0980208811401368, 1.15190312990417, -.0980434501171241], [-.0990297440797205, -.0989611768448433, 1.15107367264116]])
    v = np.clip(np.log2(np.maximum(x @ A, 1e-10)), -12.47393, 4.026069); v = (v + 12.47393) / 16.5; v = 15.5 * v ** 6 - 40.14 * v ** 5 + 31.96 * v ** 4 - 6.868 * v ** 3 + .4298 * v ** 2 + .1191 * v - .00232; return np.clip(v @ B, 0, 1)
_so = None
def lib():
    global _so
    if _so is None:
        here = os.path.dirname(os.path.abspath(__file__)); src, so = f'{here}/grade.c', f'{here}/../build/grade.so'
        if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src): os.makedirs(os.path.dirname(so), exist_ok=True); t = f'{so}.{os.getpid()}'; subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', '-w', src, '-o', t, '-lm'], check=True); os.replace(t, so)
        _so = ctypes.CDLL(os.path.abspath(so)); fp = ctypes.POINTER(ctypes.c_float); _so.finish.restype = None; _so.finish.argtypes = [ctypes.c_int, ctypes.c_int, fp, fp, ctypes.c_int, fp, ctypes.c_float, fp, ctypes.POINTER(ctypes.c_ubyte)]
    return _so
CYCLE = float(os.environ.get('LIFE_PERIOD') or 60)   # seconds after which the snowfall repeats exactly, the same as life.py's: the length of journey.LOOP or whole times that; every flake makes whole trips through the box in that time
def flakes(W, H, cam, t, lens):
    """Falling snow fixed in the world: a box of flakes that wraps round the travelling camera. cam(t) -> position, target, lens. Gives for every flake in the picture x, y, view depth, direction of its streak x, y, length, blur, strength."""
    F = lens / 36 * W; dt = 1 / 48; r1, r2 = (np.round((1 + 2 * FS[:, k]) * CYCLE / 6.2831853) * 6.2831853 / CYCLE for k in (2, 1)); drift = np.maximum(np.round(np.array([.5, .15]) * CYCLE / BOX[:2]), 1) * BOX[:2] / CYCLE; fall = np.maximum(np.round((1.1 + 1.1 * FS[:, 0]) * CYCLE / BOX[2]), 1) * BOX[2] / CYCLE
    def pos(q): return FL * BOX + np.stack([drift[0] * q + .25 * np.sin(q * r1 + 6.28 * FS[:, 3]), drift[1] * q + .2 * np.cos(q * r2 + 6.28 * FS[:, 3]), -fall * q], 1)
    def basis(q): c, g, _ = cam(q); f = (g - c) / np.linalg.norm(g - c); r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); return c, f, r, np.cross(r, f)
    B0, B1 = basis(t), basis(t + dt); ce = B0[0] + B0[1] * 13; p = (pos(t) - ce + BOX / 2) % BOX + ce - BOX / 2; q = p + pos(t + dt) - pos(t)
    pr = lambda p, b: (lambda d: (W / 2 + F * (d @ b[2]) / np.maximum(d @ b[1], .1), H / 2 - F * (d @ b[3]) / np.maximum(d @ b[1], .1), d @ b[1]))(p - b[0])
    x, y, z = pr(p, B0); x2, y2, _ = pr(q, B1); foc = 9.
    i = np.where((z > 1.6) & (x > -40) & (x < W + 40) & (y > -40) & (y < H + 40))[0]; x, y, z, x2, y2 = (v[i] for v in (x, y, z, x2, y2)); dx, dy = x2 - x, y2 - y; n = np.hypot(dx, dy)
    rad = np.maximum(.55, F * (.0042 + .004 * FS[i, 3]) / z); s = np.hypot(rad, abs(1 / z - 1 / foc) * W * .010); L = np.minimum(W * .03, n); a = np.minimum(.9, .95 * (rad / s) ** 2 / (1 + L / (2.5 * s))) * np.minimum(1, (z - 1.6) / 1.2); n = n + 1e-6
    return np.ascontiguousarray(np.stack([x, y, z, dx / n, dy / n, L, s, a], 1)[a >= .01], 'f4')
STILL = lambda q: (np.zeros(3), np.array([0., 10., 0.]), 35.)
def finish(img, dist, t=0., cam=STILL, byte=True):
    """img: linear H x W x 3, dist: distance in metres H x W (400 = far away). Gives the finished picture as bytes, or as numbers from 0 to 1."""
    # haze: cool distance fog, carrying the scattered glow of the street; it only ever thickens with distance (the pass ends at 400 m, so it levels off before that)
    # a pixel half roof, half sky has a mean distance that belongs to neither: the two hazes are mixed, not the distances. The haze follows the edges of the finished picture, not the grain of the distance pass, which is not denoised
    img = np.array(img, 'f4', order='C'); dist = np.ascontiguousarray(dist, 'f4'); H, W = dist.shape; assert img.shape == (H, W, 3); fl = flakes(W, H, cam, t, cam(t)[2]); out = np.empty((H, W, 3), 'u1' if byte else 'f4'); p = lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_ubyte if a.dtype == 'u1' else ctypes.c_float))
    lib().finish(W, H, p(img), p(dist), len(fl), p(fl), 2 ** .75, None if byte else p(out), p(out) if byte else None); return out
def grade(src, dst, t=0., cam=STILL):
    from PIL import Image; import OpenEXR
    ch = {f"{p.header.get('name', '')}|{k}": v.pixels.astype('f4') for p in OpenEXR.File(src).parts for k, v in p.channels.items()}
    def g(k):
        c = {n: v for n, v in ch.items() if k in n}; one = next(iter(c.values())); return one if one.ndim == 3 or len(c) == 1 else np.stack([next(v for n, v in c.items() if n.endswith('.' + q) or n.endswith('|' + q)) for q in 'RGB'], -1)
    img = g('Combined')[..., :3]; m = g('Mist'); m = m[..., 0] if m.ndim == 3 else m
    if str(dst).endswith('.jpg'): out = finish(img, m * 400, t, cam, False); Image.fromarray((out * 255 + .5 * np.random.default_rng(1).random(out.shape)).clip(0, 255).astype('u1')).save(dst, quality=96)
    else: Image.fromarray(finish(img, m * 400, t, cam)).save(dst, compress_level=2)       # a tenth larger than the usual 6 and six times as fast
if __name__ == '__main__':  # with a fourth argument of 1 (test stills) the camera stands still; otherwise frame number at 24 fps of the film
    if sys.argv[4:] == ['1']: grade(sys.argv[1], sys.argv[2])
    else: sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import journey; grade(sys.argv[1], sys.argv[2], int(sys.argv[3]) / journey.FPS, journey.camera)
