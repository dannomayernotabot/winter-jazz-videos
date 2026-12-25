"""Makes the frames between rendered key images of a static scene.
A key is a render of the scene without the sleigh (linear colour and its Depth pass, best at twice the output size) and its camera. For a camera in between, the two neighbouring keys are
drawn as depth surfaces into the new view, checked against each other, blended by place on the path and by sharpness, and reduced to the output size.
    w = Warp(1280, 720); k = Key.load(key.exr, cam); rgb, depth, mist = w.view(cam, [k0, k1], s)      s: 0 at k0 ... 1 at k1
cam = dict(M=4x4 camera to world, lens=mm on a 36 mm sensor, W=, H=)"""
import os, sys, math, ctypes as ct, subprocess, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); SO = os.path.join(HERE, '..', 'build', 'warp.so'); _lib = None; THREADS = int(os.environ.get('WARP_THREADS', 0)) or os.cpu_count()
def lib():
    global _lib
    if _lib is None:
        src = os.path.join(HERE, 'warp.c')
        if not os.path.exists(SO) or os.path.getmtime(SO) < os.path.getmtime(src): os.makedirs(os.path.dirname(SO), exist_ok=True); tmp = f'{SO}.{os.getpid()}'; subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-w', src, '-o', tmp, '-lm'], check=True); os.replace(tmp, SO)
        os.environ.setdefault('OMP_WAIT_POLICY', 'passive'); _lib = ct.CDLL(SO); _lib.blend.restype = ct.c_long; _lib.omp_set_num_threads(THREADS)
    return _lib
fp = lambda a: a.ctypes.data_as(ct.POINTER(ct.c_float)); f = ct.c_float; F4 = lambda *s: np.empty(s, 'f4')
def exr(path):
    """{'Combined': rgba, 'Depth': ..., 'Mist': ...} from a multilayer file"""
    import OpenEXR; o = {}
    for p in OpenEXR.File(path).parts:
        for k, c in p.channels.items():
            n = (p.header.get('name', '') + '.' + k).split('.'); v = c.pixels.astype('f4'); name = next((q for q in ('Combined', 'Depth', 'Mist') if any(q in s for s in n)), n[-1])
            if v.ndim == 3: o[name] = v
            else: o.setdefault(name + '#', {})[n[-1]] = v
    for k in [k for k in o if k.endswith('#')]: d = o.pop(k); o[k[:-1]] = np.stack([d[c] for c in 'RGBA' if c in d], -1) if 'R' in d else next(iter(d.values()))
    return {k: v[..., 0] if k != 'Combined' and v.ndim == 3 else v for k, v in o.items()}
def intr(cam, W, H, ss=1): F = cam['lens'] / 36 * W * ss; return np.array([F, W * ss / 2, H * ss / 2], 'f4')
def relative(a, b): m = np.linalg.inv(np.array(b['M'], float)) @ np.array(a['M'], float); return m[:3, :3].astype('f4').copy(), m[:3, 3].astype('f4').copy()
class Key:
    def __init__(s, rgb, z, cam, base=4.):
        h, w = rgb.shape[:2]; sub = z.shape[1] // w; assert z.shape == (h * sub, w * sub), (rgb.shape, z.shape); L = lib(); s.w, s.h, s.cam = w, h, cam; s.K = intr(cam, w, h); s.im = np.ones((h, w, 4), 'f4'); s.im[..., :3] = rgb[..., :3]
        s.inv, s.corner, s.conf = F4(h, w), F4(h, w, 4), F4(h, w); L.prep(w, h, sub, fp(np.ascontiguousarray(z, 'f4')), fp(s.im), f(float(s.K[0])), f(base), fp(s.inv), fp(s.corner), fp(s.conf)); s.half = F4(h // 2, w // 2, 4); L.half(w, h, fp(s.im), fp(s.half))
    @staticmethod
    def load(path, cam, depth=None, base=4.): e = exr(path); return Key(e['Combined'], exr(depth)['Depth'] if depth else e['Depth'], cam, base)
class Warp:
    def __init__(s, W=1280, H=720, ss=2, sigma=.32, far=400.): s.W, s.H, s.ss, s.sigma, s.far = W, H, ss, sigma, far; s.map = [F4(H * ss, W * ss, 4) for _ in range(2)]; s.rgb, s.inv = F4(H * ss, W * ss, 3), F4(H * ss, W * ss)
    def view(s, cam, keys, t=.5, weights=None):
        """keys: the two neighbours in order of travel, then optional helpers that only fill what those cannot see. Returns colour, view depth (m), mist (distance / far, up to 1)"""
        L = lib(); W, H = s.W * s.ss, s.H * s.ss; T = intr(cam, s.W, s.H, s.ss); n = len(keys); tw = np.array(weights if weights is not None else [1 - t, t][:n] + [0] * (n - 2), 'f4')
        while len(s.map) < n: s.map.append(F4(H, W, 4))
        for k, m in zip(keys, s.map): M, v = relative(k.cam, cam); L.raster(k.w, k.h, fp(k.corner), fp(k.K), fp(M), fp(v), W, H, fp(T), fp(m))
        P = ct.POINTER(ct.c_float) * n; I = ct.c_int * n; px = float(T[0] / keys[0].K[0]); s.holes = L.blend(n, I(*[k.w for k in keys]), I(*[k.h for k in keys]), P(*[fp(k.im) for k in keys]), P(*[fp(k.half) for k in keys]), P(*[fp(m) for m in s.map[:n]]), P(*[fp(k.conf) for k in keys]), P(*[fp(k.inv) for k in keys]), fp(tw), W, H, f(px), fp(s.rgb), fp(s.inv))
        o, d, m = F4(s.H, s.W, 3), F4(s.H, s.W), F4(s.H, s.W); L.down(W, H, s.ss, fp(s.rgb), fp(s.inv), fp(T), f(s.far), f(s.sigma), fp(o), fp(d), fp(m)); return o, d, m
def spread(u, n):
    """Which of n keys in a row to use at place u (0 = first key, 1 = second ...; fractions by distance along the path), and how much of each: [(number, weight)], strongest first.
    With only the two neighbours a frame that falls on a key is one clean picture and the frames beside it are mixtures: fine things like lit trees
    pulse once per key. Here a third key always takes part and every weight changes smoothly.  o = spread(u, len(K)); w.view(cam, [K[i] for i, _ in o], weights=[q for _, q in o])"""
    w = {}
    for i in range(math.floor(u) - 1, math.floor(u) + 3): d = abs(u - i); q = .75 - d * d if d < .5 else .5 * max(0, 1.5 - d) ** 2; j = min(max(i, 0), n - 1); w[j] = w.get(j, 0) + q
    return sorted(((i, q) for i, q in w.items() if q > 1e-4), key=lambda e: -e[1])
def dof(rgb, depth, cam, fstop=3.2, focus=9.): h, w = depth.shape; o = F4(h, w, 3); lib().dof(w, h, fp(rgb), fp(depth), f(cam['lens'] / 36 * w), f(cam['lens'] / 1000 / fstop), f(focus), fp(o)); return o
def shutter(rgb, depth, cam0, cam1, taps=16):
    """Blur of the still scene while the shutter is open; cam0, cam1: cameras at its opening and closing (0.5 frames apart for a normal film look)"""
    h, w = depth.shape; o = F4(h, w, 3); M, t = relative(cam0, cam1); lib().shutter(w, h, fp(rgb), fp(depth), fp(intr(cam0, w, h)), fp(M), fp(t), taps, fp(o)); return o
def save(path, rgb, depth, mist):
    """Written with the names grade.py looks for"""
    import OpenEXR; OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION, 'type': OpenEXR.scanlineimage}, {'Combined.' + c: rgb[..., i].astype('f2') for i, c in enumerate('RGB')} | {'Mist.V': mist.astype('f4'), 'Depth.V': depth.astype('f4')}).write(path)
