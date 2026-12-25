"""Quiet movement laid over the finished picture: cars on the valley streets, two snow groomers on the slope below the crest, chimney smoke, mist on the river, breath of the reindeer, a few windows
switching on, slow cloud, thin haze, a slight shimmer of the town's lights, a little snow lifting off the crest. Nothing here is rendered: each part is placed in the world, projected through the
film's camera and hidden behind whatever is nearer in the picture's own depth, so the still town needs only one render for the whole resting shot.
    rgb = life.overlay(rgb, depth, t, cam)      rgb: linear H x W x 3, before grade.py; depth: view depth in metres (the renderer's Depth pass, or what warp.py returns; not the Mist pass, which ends at 400 m)
    t: seconds of the film; cam: journey.camera(t) or a warp.py camera dict. only='cars smoke' limits the parts.
Everything repeats after PERIOD seconds: 60, the length of journey.LOOP, or a whole number of those, set with LIFE_PERIOD=300 in the environment (grade.py's snowfall reads the same). The sleigh's own
layer goes on repeating every 60 s under it. In a longer period nothing is simply played again: every car has its own route, time, pace and colour, the groomers work the slope lane by lane. Order: town + sleigh + life, then grade.py (its snowfall and glow go on top).
    python3 life.py bake [out.npz]     collects chimneys, dark windows, streets and river from terrain.py, once (half a minute, 1.5 GB); overlay does it by itself when build/life.npz is missing"""
import os, sys, math, subprocess, functools, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import journey as J
SLEIGH = 60.; PERIOD = float(os.environ.get('LIFE_PERIOD') or SLEIGH); MIN = round(PERIOD / SLEIGH); assert MIN >= 1 and MIN * SLEIGH == PERIOD, 'LIFE_PERIOD must be whole minutes'
DATA = os.environ.get('LIFE_DATA') or os.path.join(HERE, '..', 'build', 'life.npz'); PARTS = 'clouds haze shimmer lantern windows cars groomers river smoke hearth spindrift breath'.split(); PI = math.pi
ss = lambda x, a, b: (lambda q: q * q * (3 - 2 * q))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)); once = functools.lru_cache(None)
AIR = np.array([.35, .85])          # evening air in the valley, m/s (x, y): to the right in the resting shot and a little towards the camera
WARM, COOL = np.array([1, .84, .60]), np.array([.074, .078, .165])       # lamp light on snow; air lit by the dusk sky

def whole(n, i=0):
    """Swings in PERIOD for a movement of n swings a minute: whole, and in a longer period not the same again after any minute"""
    return n if MIN == 1 else n * MIN + 1 + i % (MIN - 1 or 1)

# ---------- what the renderer needs to know ----------
def build(col): return []            # no objects: all of it is laid over the picture
def pose(t): return None
def still(t0, t1):
    """What changes between t0 and t1. render: objects of the scene to draw again for each frame (none of them come from here). overlay: the parts to be laid over every frame.
    boxes: for the resting shot, the areas of the picture (x0, y0, x1, y1, 0..1 from the top left) that the overlay may change; None while the camera moves."""
    rest = bool(t0 >= J.KEY[-1, 0] + 4); return dict(render=[], overlay=list(PARTS), period=PERIOD, camera_still=rest, boxes=[(0, 0, 1, .75), (.17, .75, 1, 1)] if rest else None)

# ---------- places, collected once ----------
# streets the cars take: way points (s, d); minutes on the road; start time of each car stream in s (one car a minute in each stream); > along the list, < against it
TRIPS = [('parkway', [(549, 394), (946, 206), (1381, 295)], '>4 <31'), ('seventh', [(711, 60), (711, -233), (711, -363), (720, -588), (696, -825), (733, -1133), (781, -1199), (737, -1471)], '>22 <47'), ('avenue', [(1059, -449), (1061, 0), (1178, 0), (1411, 42), (1892, 513)], '>9 <38'),
         ('fishcreek', [(1060, -119), (1178, -118), (1467, -320), (1576, -415), (1938, -705)], '>15'), ('eighth', [(366, 118), (597, 118), (597, 0), (596, -235), (598, -364), (594, -587)], '>36'), ('ninth', [(300, -540), (482, -236), (483, 0), (483, 119), (366, 118)], '<12')]
QUIET = (420, 640, -440, -300)       # stretch of the opening shot (s, s, d, d): nothing is added to its houses
def names(): import re; text = open(os.path.join(HERE, 'film.py')).read(); return [n for n in ('aspen', 'oldtown', 'valley') if re.search(rf'\b{n}\b', text)]
def detailed():
    """The detailed quarters that film.py builds in place of terrain.py's plain houses, as modules: whichever of these names its text mentions"""
    import importlib; return {n: importlib.import_module('blocks.' + n) for n in names()}
def made(new): return repr((TRIPS, QUIET, CAT, sorted(new), TOUR, MORE))       # what a file of places was collected from; data() collects again when it is not this
def bake(path=DATA, new=None):
    import bpy, heapq, terrain as T; from scipy.ndimage import gaussian_filter1d as G; rec = {}; new = detailed() if new is None else new; out_of = sum((list(m.EXCLUDE) for m in new.values()), [])
    class Q(T.Quads):
        def beam(s, a, b, r, c, e=0., top=None): s.be = getattr(s, 'be', []); s.be.append((*b, r)); super().beam(a, b, r, c, e, top)
        def done(s, col, name, m, light=True): rec[name] = s
    old = T.Quads, T.scatter, T.sheet, T.snowfield, T.townmat; T.Quads, T.scatter, T.sheet, T.snowfield, T.townmat = Q, *[lambda *a, **k: None] * 4; col = bpy.data.collections.new('x'); T.town(col, exclude=out_of); T.Quads, T.scatter, T.sheet, T.snowfield, T.townmat = old; B = rec['townhouses']; b = np.array(B.be); R = np.random.default_rng(3)
    quiet = lambda x, y: (y > QUIET[0]) & (y < QUIET[1]) & (x > QUIET[2]) & (x < QUIET[3]); ch = b[np.isclose(b[:, 3], .38), :3]; ch = ch[~quiet(ch[:, 0], ch[:, 1])]
    if 'oldtown' in new: o = new['oldtown']; hs = o.houses(); bag = o.Bag(); [o.house(bag, h) for h in hs]; ch = np.r_[ch, [p for h in hs for p in h.chim if not quiet(p[0], p[1])]]
    v, c, e, u = np.concatenate(B.v), np.concatenate(B.c)[:, 0], np.concatenate(B.e)[:, 0], np.concatenate(B.u)[:, 1, 0] > .5; w = v[u & (e == 0) & (c[:, 2] > .04)]; w = w[~quiet(w[:, 0, 0], w[:, 0, 1])]
    if 'aspen' in new:          # what aspen.carve() takes away of terrain.py's houses has neither windows nor smoke
        a, b_, c0, c1 = new['aspen'].NOTREES; K = new['aspen'].kept(); gone = lambda x, y: (y > a) & (y < b_) & (x > c0) & (x < c1) & ~np.any([(abs(y - f[:, 0].mean()) < np.ptp(f[:, 0]) / 2 + 1.5) & (abs(x - f[:, 1].mean()) < np.ptp(f[:, 1]) / 2 + 1.5) for f in K] or [np.zeros(len(x), bool)], 0); w = w[~gone(*w.mean(1)[:, :2].T)]
    def ground(s, d):
        z = np.array(T.H(s, d))
        if 'valley' in new: x0, x1, y0, y1 = new['valley'].RECT; k = (d > x0) & (d < x1) & (s > y0) & (s < y1); k.any() and z.__setitem__(k, new['valley'].height(d[k], s[k]))
        return z
    g, xy = {}, {}; key = lambda p: (round(p[0]), round(p[1]))
    for r, q in T.lines('roads', ('trunk', 'secondary', 'tertiary', 'residential', 'unclassified')):
        q = T.resample(q, 4)[0]; k = [key(p) for p in q]
        for a, b_, i, j in zip(k, k[1:], q, q[1:]): xy[a], xy[b_] = i, j; l = float(np.hypot(*(i - j))) + 1e-3; g.setdefault(a, {})[b_] = l; g.setdefault(b_, {})[a] = l
    N = list(xy); A = np.array([xy[n] for n in N]); at = lambda p: N[int(np.argmin(np.hypot(*(A - p).T)))]
    def way(a, b):
        D, P, h = {a: 0.}, {}, [(0., a)]
        while h:
            d, n = heapq.heappop(h)
            if n == b: break
            if d > D[n]: continue
            for m, l in g[n].items():
                if d + l < D.get(m, 1e9): D[m] = d + l; P[m] = n; heapq.heappush(h, (d + l, m))
        o = [b]
        while o[-1] != a: o.append(P[o[-1]])
        return [xy[n] for n in o[::-1]]
    def lay(q):
        q = T.resample(np.array(q), 1.)[0]; q = np.c_[G(q[:, 0], 3.5, mode='nearest'), G(q[:, 1], 3.5, mode='nearest')]; z = ground(q[:, 0], q[:, 1])
        for (s0, d0), (s1, d1), zz in T.bridges(): L = math.hypot(s1 - s0, d1 - d0); t = ((q[:, 0] - s0) * (s1 - s0) + (q[:, 1] - d0) * (d1 - d0)) / L; o = np.abs((q[:, 0] - s0) * (d1 - d0) - (q[:, 1] - d0) * (s1 - s0)) / L; z = np.where((t > -2) & (t < L + 2) & (o < 8), np.maximum(z, zz), z)
        return q, G(z, 3)
    out = {}
    for n, W, _ in TRIPS:
        q = [xy[at(W[0])]]
        for a, b_ in zip(W, W[1:]): q += way(at(a), at(b_))[1:]
        q, z = lay(q); out['r_' + n] = np.c_[q[:, 1], q[:, 0], z]
    AR = [n for n in N if 330 < n[0] < 1850 and -1450 < n[1] < 430]; Q = np.random.default_rng(17); kept = [set(map(tuple, (out['r_' + n][::4, :2] // 12).astype(int))) for n, *_ in TRIPS]; k = 0       # further routes for a long period: from somewhere to somewhere, none much like another
    for _ in range(4000):
        if k == MORE: break
        a, b_ = (AR[i] for i in Q.integers(0, len(AR), 2))
        if not 380 < math.hypot(a[0] - b_[0], a[1] - b_[1]) < 1300: continue
        try: q = way(a, b_)
        except KeyError: continue          # no road between them
        q, z = lay(q); c = set(map(tuple, (np.c_[q[::4, 1], q[::4, 0]] // 12).astype(int)))
        if not 420 < len(q) < 1700 or max(len(c & o) for o in kept) > .5 * len(c): continue
        kept.append(c); out[f'r_x{k:02d}'] = np.c_[q[:, 1], q[:, 0], z]; k += 1
    p = tour(); out['tour'] = np.c_[p, T.H(p[:, 1], p[:, 0])]
    p = _oval(CAT); out['cat'] = np.c_[p, T.H(p[:, 1], p[:, 0])]
    m, wd, zw = T.yampa(); k = (m[:, 0] > 380) & (m[:, 0] < 1420); i = np.sort(R.choice(np.where(k)[0], 70, False)); out['river'] = np.c_[m[i, 1], m[i, 0], zw[i]]
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True); tmp = f'{path}.{os.getpid()}.npz'; np.savez(tmp, chimneys=ch, windows=w, made=made(new), **out); os.replace(tmp, path); print('life:', len(ch), 'chimneys', len(w), 'dark windows', {k: len(v) for k, v in out.items()}, flush=True)
CAT = ((721., 582.), (713., 692.), 6.)     # the groomers' round on the lit slope, clear of the trees and lamp posts of terrain.py: lower and upper end of the middle line (s, d), half the distance between the lanes
MORE = 26             # further routes for the cars of a long period
TOUR = [(-9, 596, 3, 700), (-6.5, 588, 6, 716), (-4, 600, 9, 692), (-7.5, 586, 12, 722), (-2.5, 594, 14, 706)]      # the long round, lap by lap: metres beside CAT's middle line going up, its lower end (d), the same going down, upper end
def tour():
    """closed round of five laps, 1 m steps, (x, y): every lap on fresh lanes, wide turns between them"""
    a, b = np.array(CAT[0])[::-1], np.array(CAT[1])[::-1]; v = (b - a) / np.linalg.norm(b - a); n = np.array([-v[1], v[0]]); at = lambda o, d: a + v * ((d - a[0]) / v[0]) + n * o; P = []; k = np.linspace(0, PI, 40)[:, None]; n = n * (1 if n[1] > 0 else -1)
    turn = lambda p, q, w: (p + q) / 2 + (p - q) / 2 * np.cos(k) + w * np.linalg.norm(p - q) / 2 * np.sin(k)
    for i, (u, lo, w, hi) in enumerate(TOUR): u2, lo2 = TOUR[(i + 1) % len(TOUR)][:2]; P += [at(u, np.linspace(lo, hi, 60)[:, None]), turn(at(u, hi), at(w, hi), v), at(w, np.linspace(hi, lo2, 60)[:, None]), turn(at(w, lo2), at(u2, lo2), -v)]
    p = np.concatenate(P); p = np.r_[p, p[:1]]; l = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; q = np.linspace(0, l[-1], int(l[-1]) + 1); from scipy.ndimage import gaussian_filter1d as G; p = np.stack([G(np.interp(q, l, p[:, i])[:-1], 3., mode='wrap') for i in (0, 1)], 1); return np.r_[p, p[:1]]
CREST = np.array([(802, 598, 136.1), (812, 607, 135.9), (817, 613, 135.6), (831, 622.4, 136.2), (833, 628, 134.9), (837.5, 633.4, 134.2), (842.5, 638.5, 133.7), (848, 643, 133.2)])     # edge of the snow towards town, as the resting camera sees it (x, y, z)
def _oval(C):
    """closed round, 1 m steps, (x, y): up one lane, a wide turn, down the other"""
    a, b, r = np.array(C[0])[::-1], np.array(C[1])[::-1], C[2]; v = (b - a) / np.linalg.norm(b - a); n = np.array([-v[1], v[0]]); k = np.linspace(0, PI, 40)[:, None]; p = np.r_[[a + n * r, b + n * r], b + n * r * np.cos(k) + v * r * np.sin(k), [b - n * r, a - n * r], a - n * r * np.cos(k) - v * r * np.sin(k)]
    l = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; q = np.linspace(0, l[-1], int(l[-1]) + 1); return np.c_[np.interp(q, l, p[:, 0]), np.interp(q, l, p[:, 1])]
@once
def data():
    now = made(names()); old = str(np.load(DATA)['made']) if os.path.exists(DATA) and 'made' in np.load(DATA) else ''
    if old != now: subprocess.run([sys.executable, os.path.abspath(__file__), 'bake', DATA], check=True, stdout=subprocess.DEVNULL)
    return dict(np.load(DATA))

# ---------- drawing ----------
class View:
    def __init__(s, cam, depth):
        s.H, s.W = depth.shape
        if isinstance(cam, dict): M = np.asarray(cam['M'], float); s.c, s.r, s.u, s.f, lens = M[:3, 3], M[:3, 0], M[:3, 1], -M[:3, 2], cam['lens']
        else: s.c, l, lens = np.asarray(cam[0], float), np.asarray(cam[1], float), cam[2]; s.f = (l - s.c) / np.linalg.norm(l - s.c); s.r = np.cross(s.f, (0, 0, 1)); s.r /= np.linalg.norm(s.r); s.u = np.cross(s.r, s.f)
        s.F = lens / 36 * s.W; s.D = depth
    def pt(s, P): q = np.asarray(P, float) - s.c; z = q @ s.f; k = s.F / np.maximum(z, .05); return s.W / 2 + k * (q @ s.r), s.H / 2 - k * (q @ s.u), z
    def world(s, x0, x1, y0, y1):
        """world position of the picture's surface in a window"""
        D = s.D[y0:y1, x0:x1, None]; X = ((np.arange(x0, x1) + .5 - s.W / 2) / s.F)[None, :, None]; Y = ((np.arange(y0, y1) + .5 - s.H / 2) / s.F)[:, None, None]; return (s.c + D * (s.f + X * s.r - Y * s.u)).astype('f4')
    def seen(s, x, y, z, r=1.2, slack=1.):
        """0..1: how much of a small light shows between the nearer things, soft at their edges"""
        X, Y = np.floor(x).astype(int), np.floor(y).astype(int); o = np.zeros(len(x)); W = np.zeros(len(x))
        for j in range(-2, 3):
            for i in range(-2, 3): w = np.exp(-((X + i + .5 - x) ** 2 + (Y + j + .5 - y) ** 2) / (2 * r * r)); a, b = X + i, Y + j; ok = (a >= 0) & (a < s.W) & (b >= 0) & (b < s.H); o += w * ok * (s.D[b.clip(0, s.H - 1), a.clip(0, s.W - 1)] > z * .997 - slack); W += w
        return o / W
RS = (3, 5, 8, 13, 21, 34, 55, 89, 144)
def splat(V, buf, x, y, sx, sy, a, z=None, soft=1.):
    """Adds soft spots to buf (H x W, or H x W x 3 with a: n x 3). z: distance of each spot; what is nearer in the picture hides it."""
    x, y, a = np.asarray(x, float), np.asarray(y, float), np.asarray(a, float); sx, sy = np.broadcast_to(sx, x.shape), np.broadcast_to(sy, x.shape); bx, by = np.searchsorted(RS[:-1], 2.7 * sx), np.searchsorted(RS[:-1], 2.7 * sy); on = (x > -RS[-1]) & (x < V.W + RS[-1]) & (y > -RS[-1]) & (y < V.H + RS[-1]); flat = buf.reshape(-1, *buf.shape[2:]); D = V.D.reshape(-1)
    for b in np.unique((bx * 16 + by)[on]):
        k = np.where(on & (bx * 16 + by == b))[0]; ax, ay = np.arange(-RS[b >> 4], RS[b >> 4] + 1), np.arange(-RS[b & 15], RS[b & 15] + 1)
        for k in np.array_split(k, max(1, len(k) * len(ax) * len(ay) // 400000)):
            X, Y = np.floor(x[k]).astype(int)[:, None] + ax, np.floor(y[k]).astype(int)[:, None] + ay; f = lambda P, p, s_, R: np.exp(-.5 * ((P + .5 - p[k][:, None]) / s_[k][:, None]) ** 2) * np.clip(6 * (1 - np.abs(P + .5 - p[k][:, None]) / (R + .5)), 0, 1); ex, ey = f(X, x, sx, ax[-1]) * ((X >= 0) & (X < V.W)), f(Y, y, sy, ay[-1]) * ((Y >= 0) & (Y < V.H)); w = ey[:, :, None] * ex[:, None, :]; m = w > 1e-3; i = (Y.clip(0, V.H - 1)[:, :, None] * V.W + X.clip(0, V.W - 1)[:, None, :])[m]; w = w[m]; q = np.broadcast_to(k[:, None, None], m.shape)[m]
            if z is not None: w = w * np.clip((D[i] - z[q]) / soft + .5, 0, 1)
            if buf.ndim == 3: [np.add.at(flat[:, c], i, (w * a[q, c]).astype('f4')) for c in range(3)]
            else: np.add.at(flat, i, (w * a[q]).astype('f4'))
def veil(V, rgb, tau, col):
    """Lays thin air of optical thickness tau and colour col over the picture. The depth pass is one sample per pixel, all or nothing on twigs and antlers: a mean over 3 x 3 pixels keeps that from showing as dots."""
    from scipy.ndimage import uniform_filter; r = np.where(tau.max(1) > 1e-4)[0]
    if len(r): y = slice(max(r[0] - 1, 0), r[-1] + 2); tau[y] = uniform_filter(tau[y], 3); a = (1 - np.exp(-tau[y]))[..., None]; rgb[y] += (np.asarray(col, 'f4') - rgb[y]) * a
def poly(V, rgb, P, col, k=1.):
    """Filled convex outline of world points P with clean edges, hidden by nearer things"""
    x, y, z = V.pt(P)
    if z.min() < 1: return
    q = np.c_[x, y]; q = hull(q); x0, y0 = np.floor(q.min(0) - 1).astype(int); x1, y1 = np.ceil(q.max(0) + 2).astype(int); x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, V.W), min(y1, V.H)
    if x0 >= x1 or y0 >= y1 or len(q) < 3: return
    gx, gy = np.arange(x0, x1) + .5, (np.arange(y0, y1) + .5)[:, None]; c = np.ones((y1 - y0, x1 - x0)); thin = 1.
    for a, b in zip(q, np.roll(q, -1, 0)): e = b - a; L = math.hypot(*e); d = ((gx - a[0]) * e[1] - (gy - a[1]) * e[0]) / max(L, 1e-9); c = np.minimum(c, np.clip(.5 - d, 0, 1)); thin = min(thin, max(-((q[:, 0] - a[0]) * e[1] - (q[:, 1] - a[1]) * e[0]) / max(L, 1e-9)))
    from scipy.ndimage import uniform_filter; c = c * uniform_filter((V.D[y0:y1, x0:x1] > z.mean() - 1.6).astype('f4'), 3) * k; s = rgb[y0:y1, x0:x1]; s += (np.asarray(col, 'f4') - s) * c[..., None].astype('f4')
def hull(q):
    """convex outline, in the order that puts the inside on the negative side of poly's edges"""
    p = sorted(map(tuple, q)); f = lambda it: functools.reduce(lambda h, r: _turn(h, r), it, []); a, b = f(p), f(p[::-1]); return np.array(a[:-1] + b[:-1])
def _turn(h, r):
    while len(h) > 1 and (h[-1][0] - h[-2][0]) * (r[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (r[0] - h[-2][0]) <= 0: h.pop()
    return h + [r]
def block(V, rgb, o, h, up, a0, a1, w, z0, z1, side, top, front=None, k=1.):
    """Box in a vehicle's own axes: a0..a1 along heading h, half width w, height z0..z1"""
    n = np.cross(h, up); c = lambda a, b, z: o + h * a + n * b + up * z; B = [c(a, b, z) for a in (a0, a1) for b in (-w, w) for z in (z0, z1)]; poly(V, rgb, B, side, k); poly(V, rgb, [c(a0, -w, z1), c(a1, -w, z1), c(a1, w, z1), c(a0, w, z1)], top, k)
    if front is not None:
        for a, s, co in ((a1, 1, front[0]), (a0, -1, front[1])):
            if co is not None and s * float((V.c - c(a, 0, z0)) @ h) > 0: poly(V, rgb, [c(a, -w, z0), c(a, w, z0), c(a, w, z1), c(a, -w, z1)], co, k)
def beam(V, rgb, o, h, reach, wide, E, col, a0=0., side=1.6, near=3., lift=1.1):
    """Light on the ground (and on whatever stands there) ahead of a lamp at o looking along h: world positions come from the picture's own depth"""
    n = np.array([h[1], -h[0], 0]); n /= np.linalg.norm(n); m = np.array([o + h * a + n * b for a in (a0 - 2, reach * 3.2) for b in (-1, 1) for b in (b * (side * 2 + (wide * a * 2 if a > 0 else 0)),)]); x, y, z = V.pt(m)
    if z.min() < 4: return
    x0, x1, y0, y1 = int(max(0, x.min() - 2)), int(min(V.W, x.max() + 3)), int(max(0, y.min() - 4)), int(min(V.H, y.max() + 3))
    if x0 >= x1 or y0 >= y1: return
    q = V.world(x0, x1, y0, y1) - o; a = q @ h; b = q @ n; dz = q[..., 2] - a * h[2]; foot = .35 * z.mean() / V.F / max(.08, -float((o - V.c) @ (0, 0, 1)) / np.linalg.norm(o - V.c)); s = side + wide * np.maximum(a, 0); s2 = np.hypot(s, foot)
    g = ss(a, a0, a0 + near) / (1 + (np.maximum(a, 0) / reach) ** 2) ** 1.6 * np.exp(-np.minimum((b / s2) ** 2, 40)) * (s / s2) * np.exp(-np.maximum(np.abs(dz) - lift, 0) / .8) * ss(a, reach * 3.2, reach * 2); from scipy.ndimage import uniform_filter; g = uniform_filter(g, 3); i = rgb[y0:y1, x0:x1]
    i += (g[..., None] * (E * np.asarray(col))).astype('f4') * np.minimum(1, .12 + i.max(-1, keepdims=True) / .13)       # dark walls and trees take less of it than snow

# ---------- the parts ----------
@once
def _tile(seed, n=512, p=2.1, lo=2, hi=90, ay=1.):
    """seamless cloudy noise, mean 0, deviation 1"""
    R = np.random.default_rng(seed); f = np.fft.fftfreq(n, 1 / n); X, Y = np.meshgrid(f, f); k = np.hypot(X, Y * ay); a = np.where((k >= lo) & (k < hi), np.maximum(k, 1.) ** -p, 0); q = np.fft.ifft2(a * np.exp(2j * PI * R.random((n, n)))).real; return ((q - q.mean()) / q.std()).astype('f4')
def _look(T, x, y): from scipy.ndimage import map_coordinates; return map_coordinates(T, [y, x], order=1, mode='grid-wrap')
def _drift(T, x, y, vx, vy, t):
    """Noise that moves steadily (vx, vy: steps a minute) and still repeats after PERIOD: three copies, each fading in and out once a period at its own time; the sum keeps the same mean and strength throughout."""
    o = 0
    for k in range(3): p = (t / PERIOD + k / 3) % 1; o = o + math.sin(PI * p) ** 2 * _look(T, x + 171 * k - vx * MIN * (p - .5), y + 97 * k - vy * MIN * (p - .5))
    return o * (math.sqrt(2) * 2 / 3)
_grow = lambda a, h, w: __import__('scipy.ndimage', fromlist=['zoom']).zoom(a, (h / a.shape[0], w / a.shape[1]), order=1, mode='nearest', grid_mode=True)[:h, :w]
def clouds(V, rgb, t):
    sky = V.D > 25000; r = np.where(sky.any(1))[0]
    if not len(r): return
    n = 6; h = min(V.H, r[-1] + 1); Y, X = np.meshgrid(np.arange(n / 2, h + n, n), np.arange(n / 2, V.W, n), indexing='ij'); d = V.f + ((X - V.W / 2) / V.F)[..., None] * V.r - ((Y - V.H / 2) / V.F)[..., None] * V.u; e = np.maximum(d[..., 2], 0) / np.hypot(d[..., 0], d[..., 1]) + .11; x, y = d[..., 0] / e * 62, d[..., 1] / e * 62
    q = _drift(_tile(1, p=1.75, lo=3), x, y, 5, 17, t); c = np.where(q > 0, q, q * .75) * .115 * ss(e, .11, .15); m = _grow(c.astype('f4'), len(c) * n, V.W)[:h] * sky[:h]; rgb[:h] *= 1 + m[..., None] * np.array([1.12, 1., .86], 'f4')
def haze(V, rgb, t):
    """thin smoke-blue layer that lies in the bottom of the valley behind the town"""
    n = 4; D = np.ascontiguousarray(V.D[n // 2::n, n // 2::n]); r = np.where((D > 1100).any(1) & (D < 25000).any(1))[0]
    if not len(r): return
    y0, y1 = r[0] * n, min(V.H, (r[-1] + 1) * n); X = (np.arange(n / 2, V.W, n) - V.W / 2) / V.F; Y = (np.arange(y0 + n / 2, y1, n) - V.H / 2) / V.F; q = np.where(D < 25000, D, 0)[r[0]:r[-1] + 1][:len(Y), :len(X)]; w = V.c + q[..., None] * (V.f + X[None, :, None] * V.r - Y[:, None, None] * V.u); z = w[..., 2]
    a = ss(q, 1000, 2600) * np.exp(-((z - 95) / 75) ** 2) * (.13 + .085 * np.clip(_drift(_tile(2, p=1.6, lo=3), w[..., 0] / 11, w[..., 1] / 11, 5, 21, t), -1.5, 2)); a = _grow(a.astype('f4'), len(a) * n, V.W)[:y1 - y0] * ss(V.D[y0:y1], 900, 1100).astype('f4') * (V.D[y0:y1] < 25000); s = rgb[y0:y1]; s += (np.array([.085, .083, .165], 'f4') - s) * a[..., None]
WAVES = ((3, .035), (7, .022), (13, .022), (19, .016))         # whole swings a minute and their depth
def shimmer(V, rgb, t):
    """The lights of the town breathe very slightly, each group of lamps in its own time (cold air over a warm town)."""
    l = rgb.max(-1); y, x = np.where((l > .45) & (V.D > 140) & (V.D < 25000))
    if not len(y): return
    D = V.D[y, x][:, None]; p = V.c + D * (V.f + ((x + .5 - V.W / 2) / V.F)[:, None] * V.r - ((y + .5 - V.H / 2) / V.F)[:, None] * V.u); i = np.floor(p[:, :2] / 5).astype(int) % 128; R = np.random.default_rng(8).random((len(WAVES), 128, 128)) * 2 * PI; g = sum(a * np.sin(2 * PI * whole(n, k) * t / PERIOD + R[k][i[:, 0], i[:, 1]]) for k, (n, a) in enumerate(WAVES)) * ss(l[y, x], .45, 1.2); rgb[y, x] *= (1 + g)[:, None].astype('f4')
def _sleigh(t):
    p, yaw, pitch, roll, ph, air = J.sleigh(t); c, s = math.cos, math.sin; Z = np.array([[c(yaw), -s(yaw), 0], [s(yaw), c(yaw), 0], [0, 0, 1]]); X = np.array([[1, 0, 0], [0, c(pitch), -s(pitch)], [0, s(pitch), c(pitch)]]); Y = np.array([[c(roll), 0, s(roll)], [0, 1, 0], [-s(roll), 0, c(roll)]]); return p + np.array([0, 0, .015]), Z @ X @ Y
def lantern(V, rgb, t):
    """the flame of the sleigh's lanterns: the warm part of the light around it swells and sinks by a few per cent"""
    p, M = _sleigh(t); x, y, z = V.pt(p + M @ np.array([0, .82, .9])); r = 3.6 * V.F / max(z, 1)
    if z < 3: return
    x0, x1, y0, y1 = (int(np.clip(v, 0, m)) for v, m in ((x - r, V.W), (x + r, V.W), (y - r, V.H), (y + r, V.H)))
    if x0 >= x1 or y0 >= y1: return
    g = sum(a * math.sin(2 * PI * whole(n, i) * t / PERIOD + f) for i, (n, a, f) in enumerate(((11, .03, 0), (17, .025, 2), (31, .02, 4), (47, .012, 1)))); q = rgb[y0:y1, x0:x1]; gy, gx = np.ogrid[y0:y1, x0:x1]; w = np.clip(1 - ((gx - x) ** 2 + (gy - y) ** 2) / r ** 2, 0, 1) * (np.abs(V.D[y0:y1, x0:x1] - z) < 5) * np.clip((q[..., 0] - .55 * q[..., 2]) / np.maximum(q[..., 0], 1e-4), 0, 1); q *= (1 + g * w)[..., None].astype('f4')
LAMP = np.array([(1, .60, .28), (1, .66, .36), (1, .74, .48), (1, .54, .22)])
def windows(V, rgb, t):
    """Now and then somebody comes into a dark room and puts the light on, or leaves it."""
    w = data()['windows']; R = np.random.default_rng(21); k = R.random(len(w)) < (.008 if MIN == 1 else .0045 * MIN); q, on, col = w[k], R.random(k.sum()) * PERIOD, LAMP[R.integers(0, 4, k.sum())] * R.uniform(.9, 2.2, k.sum())[:, None]; dur = R.uniform(16, 44, len(on)) if MIN == 1 else R.uniform(25, min(200, .7 * PERIOD), len(on)); a = (t - on) % PERIOD; b = ss(a, 0, .35) * ss(a, dur + .35, dur); c = q.mean(1); x, y, z = V.pt(c); k = (b > 0) & (z > 60) & (x > 0) & (x < V.W) & (y > 0) & (y < V.H); n = np.cross(q[:, 1] - q[:, 0], q[:, 3] - q[:, 0])
    for i in np.where(k)[0]:
        if n[i] @ (V.c - c[i]) > 0: poly(V, rgb, q[i], col[i], b[i] * float(ss(z[i], 60, 90)))
@once
def _trip(n):
    P = data()['r_' + n]; h = np.unwrap(np.arctan2(*np.gradient(P[:, :2], axis=0).T[::-1])); from scipy.ndimage import gaussian_filter1d as G; k = np.abs(G(np.gradient(h), 3)); top = dict(parkway=10.5, avenue=13, avenue2=13, fishcreek=12).get(n, 8.5); l = np.arange(len(P)); v = np.minimum(top, 3.2 / np.sqrt(np.maximum(k, .02)) ** 1.); v = np.minimum(v, np.sqrt(1.5 + 2 * 1.2 * np.minimum(l, l[::-1])))
    for i in range(1, len(v)): v[i] = min(v[i], math.sqrt(v[i - 1] ** 2 + 2 * 1.3))
    for i in range(len(v) - 2, -1, -1): v[i] = min(v[i], math.sqrt(v[i + 1] ** 2 + 2 * 1.6))
    s = np.r_[0, np.cumsum(2 / (v[1:] + v[:-1]))]; m = max(1, round(s[-1] / SLEIGH)); return P, s * (m * SLEIGH / s[-1]), m * SLEIGH
CLOSE = 200.
_cam = once(lambda i: J.camera(float(i)))
@once
def plan():
    """Every car: route, direction, second of the period at which it sets out, pace, look. One minute: a car a minute in each stream of TRIPS. Longer: ten a minute at no fixed distance, none on another's route."""
    if MIN == 1: return [(n, w[0], -float(w[1:]) % PERIOD, 1., int(w[1:])) for n, _, st in TRIPS for w in st.split()]
    R = np.random.default_rng(23); S = [(n, w[0]) for n, _, st in TRIPS for w in st.split()] + [(f'x{i:02d}', d) for i in range(MORE) for d in '><']; S = [S[i] for i in R.permutation(len(S))][:10 * MIN]; T = (np.arange(len(S)) + R.uniform(-.8, .8, len(S))) * PERIOD / len(S)
    return [(n, d, float(t) % PERIOD, float(R.uniform(.86, 1.14)), int(R.integers(0, 60))) for (n, d), t in zip(S, T)]
@once
def _absent(n, d, pace, start, end):
    """A car that the travelling camera would have in the picture nearer than CLOSE stays off the road for that whole trip: these simple cars hold up from a distance only, and must not melt away in view."""
    if end > J.LOOP[0] or start < 0 and end < 2: return False          # the resting shot sees them all from afar and must repeat
    for i in range(math.ceil(max(start, 0)), math.floor(end) + 1):
        p = _on(n, d, min(i, end) - start, pace)[0]; c, l, f = _cam(i); a = p - c; v = (l - c) / np.linalg.norm(l - c); z = a @ v; u = np.cross(v, (0, 0, 1)); u /= np.linalg.norm(u)
        if 3 < z < CLOSE and abs(a @ u) / z < 19.5 / f and abs(a @ np.cross(u, v)) / z < 11 / f: return True
    return False
def _on(n, w, q, pace=1.):
    """A car on route n, direction w, q seconds after it set out: position, heading (unit), 0..1 lights"""
    P, s, D = _trip(n); q = q * pace; fade = float(ss(min(q, D - q), .3, 2.6)); d = 1 if w == '>' else -1; q = q if d > 0 else D - q; l = float(np.interp(q, s, np.arange(len(P)))); f = lambda a: np.array([np.interp(l + a, np.arange(len(P)), P[:, i]) for i in range(3)]); h = (f(2.2) - f(-2.2)) * d; h /= np.linalg.norm(h) + 1e-9; return f(0) + np.array([h[1], -h[0], 0]) * 1.2, h, fade          # parked cars leave about two metres on each side of the middle
def _cars(t, film=None):
    """position, heading, lights, look of every car on the road; film: seconds of the film, where that differs from t by whole periods"""
    o = []
    for n, w, dep, pace, look in plan():
        D = _trip(n)[2] / pace; q = (t - dep) % PERIOD
        while q < D:
            a = round((t if film is None else film) - q, 3)
            if not _absent(n, w, pace, a, a + D): o.append((*_on(n, w, q, pace), look))
            q += PERIOD
    return o
PAINT = np.array([(.30, .03, .03), (.05, .07, .13), (.35, .36, .38), (.03, .03, .035), (.42, .42, .41), (.06, .09, .07)])
def cars(V, rgb, t):
    up = np.array([0, 0, 1.]); C = [(p, h, k, i, *V.pt(p)) for p, h, k, i in _cars(t, V.t)]; C = [c for c in C if c[6] > 110 and c[2] > .01 and -160 < c[4] < V.W + 160 and -30 < c[5] < V.H + 30]; X = []
    for p, h, k, i, x, y, z in C: k = k * float(ss(z, 110, 190)); beam(V, rgb, p + h * 2.2, h, 13., .22, .46 * k, WARM, a0=.3); beam(V, rgb, p - h * 2.4, -h, 2.6, .3, .035 * k, (1, .06, .03), near=1.)
    for p, h, k, i, x, y, z in sorted(C, key=lambda c: -c[6]):
        near = float(ss(z, 110, 190)); n = np.array([h[1], -h[0], 0]); to = (V.c - p) / np.linalg.norm(V.c - p); c = PAINT[i * 7 % 6] * (.055, .064, .16); roof = np.array([.058, .068, .172]) * (.35 if i % 3 else .95); block(V, rgb, p, h, up, -2.2, 2.2, .9, .3, .95, c, roof * .9 + c * .1, None, k * near); block(V, rgb, p, h, up, -1.7, .7, .75, .95, 1.5, (.006, .008, .018), roof, None, k * near)
        f = float(h @ to); hd = k * near * (30 * max(f, 0) ** 3 + 1.1 * float(ss(f, -.25, .3))); tl = k * near * 2.4 * float(ss(-f, -.1, .6)); g = max(.62, .11 * V.F / z)
        for b in (-.68, .68): X += [(p + h * 2.22 + n * b + up * .68, hd * np.array([1, .88, .68]), g), (p - h * 2.22 + n * b + up * .8, tl * np.array([1, .05, .025]), g * .95)]
    if not X: return
    P, A, G_ = (np.array(v) for v in zip(*X)); x, y, z = V.pt(P); s = V.seen(x, y, z, slack=2.) * np.minimum(1, (.13 * V.F / z / .62) ** 2 / .25 + .25); splat(V, rgb, x, y, G_, G_, A * s[:, None])
def groomers(V, rgb, t):
    """Two snow groomers on the same round, half a round apart, so each takes the other's place after a period: a plain oval in a minute, five laps on ten different lanes in a longer one."""
    P = data()['cat' if MIN == 1 else 'tour']; n = len(P) - 1; at = lambda l: np.array([np.interp(l % n, np.arange(n + 1), P[:, i]) for i in range(3)]); G = []
    for j in (0, 1): u = (t / PERIOD + j) / 2 % 1; l = n * (u + .016 / MIN * math.sin(4 * PI * MIN * u + .6)); h = at(l + 3) - at(l - 3); h /= np.linalg.norm(h); p = at(l); G.append((p, h, *V.pt(p)))
    G = [g for g in sorted(G, key=lambda g: -g[4]) if g[4] > 60 and -200 < g[2] < V.W + 200 and -100 < g[3] < V.H + 100]; L = []
    for p, h, x, y, z in G:
        k = float(ss(z, 60, 100)); beam(V, rgb, p + h * 2.6, h, 15., .42, .50 * k, (1, .90, .72), a0=1.0, side=2.6, near=4.); beam(V, rgb, p - h * 3.2, -h, 6., .35, .22 * k, (1, .90, .72), a0=.6, side=2.4, near=2.)
    for p, h, x, y, z in G:
        k = float(ss(z, 60, 100)); m = np.cross(h, (0, 0, 1.)); m /= np.linalg.norm(m); up = np.cross(m, h); am = np.array([.075, .083, .20]); red = np.array([.42, .035, .03]) * am * 1.5; dk = np.array([.03, .03, .035]) * am; B = lambda *a, **q: block(V, rgb, p, h, up, *a, k=k, **q)
        away = float((V.c - p) @ h) < 0; order = [lambda: B(3.0, 3.35, 2.6, .05, 1.0, red * .6, red, front=((.075, .068, .070), (.05, .04, .035))), lambda: (B(-2.7, 2.7, 2.1, .0, .95, dk, dk * 2), B(-2.5, 2.4, 1.25, .8, 1.45, red, red * 1.6), B(.2, 2.0, 1.1, 1.45, 2.85, (.030, .022, .016), am * .7, front=((.11, .075, .04), (.06, .042, .025)))), lambda: B(-4.6, -3.1, 2.5, .05, .55, dk * 2, am * .5)]
        for f in (order if away else order[::-1]): f()
        to = (V.c - p) / np.linalg.norm(V.c - p); f = float(h @ to); c = lambda a, b, e: p + h * a + m * b + up * e
        L += [(c(2.0, b, 2.95), np.array([1, .90, .74]) * (34 * max(f, 0) ** 2 + 1.6 * float(ss(f, -.25, .25))), 1.) for b in (-.95, -.35, .35, .95)] + [(c(2.7, b, 1.3), np.array([1, .88, .70]) * (20 * max(f, 0) ** 2 + .5 * float(ss(f, -.25, .25))), 1.) for b in (-1., 1.)] + [(c(.1, b, 2.95), np.array([1, .90, .74]) * (17 * max(-f, 0) ** 2 + .8 * float(ss(-f, -.25, .25))), 1.) for b in (-.8, .8)] + [(c(.9, 0, 3.1), np.array([1, .42, .05]) * 2.6, .9)]
        L = [(a, b * k if len(q) == 0 else b, s) for a, b, s, *q in L]
    if L: P_, A, S = (np.array(v) for v in zip(*L)); x, y, z = V.pt(P_); g = np.maximum(.62, .085 * V.F / z) * S; splat(V, rgb, x, y, g, g, A * V.seen(x, y, z, slack=2.)[:, None])
@once
def _puffs(seed, n, m): R = np.random.default_rng(seed); return R.random((n, m, 6))
def _sway(t, a, p):
    """How far air that left p a seconds ago was carried by the slow swelling and turning of the wind; whole swings a minute, so it repeats"""
    f = (p[:, 0] * .012 + p[:, 1] * .007)[:, None] + np.array([0, 1.9]); return sum(k * (np.cos(w * (t - a)[:, None] + f * j) - np.cos(w * t + f * j)) / w for n, k, j in ((1, .16, 1), (3, .24, 1.7), (7, .16, 2.9)) for w in (2 * PI * whole(n, n // 3) / PERIOD,))
def smoke(V, rgb, t, step=1.5, life=39.):
    """Wood smoke: rises from the chimney, bends over with the air and lies down in a thin layer above the roofs."""
    ch = data()['chimneys']; R = np.random.default_rng(5); k = R.random(len(ch)) < .24; ph, st = R.random(len(ch)) * step, R.uniform(.45, 1.3, len(ch)); lee = R.uniform(.4, 1.3, len(ch)); low = float(ss(V.c[2], 20, 110)); x, y, z = V.pt(ch); k &= (z > 30) & (z < 1500) & (x > -.15 * V.W) & (x < 1.1 * V.W) & (y > -.1 * V.H) & (y < 1.3 * V.H); i = np.where(k)[0]
    if not len(i): return
    m = int(PERIOD / step); a = (t - ph[i][:, None] - np.arange(m) * step) % PERIOD; r = _puffs(6, len(ch), m)[i]; on = a < life; I, j = np.where(on); a = a[on]; r = r[on]; b = i[I]; w = 1 - np.exp(-a / 5.); up = (6 + 10 * st[b]) * (1 - np.exp(-a / 10)) + .05 * a; side = AIR * lee[b][:, None]; p = ch[b] + np.c_[side * (a - 3.2 * w)[:, None] + _sway(t, a, ch[b]) + (r[:, :2] - .5) * (.25 + .075 * a)[:, None], up + (r[:, 2] - .5) * (.1 + .05 * a)]
    s = .30 + .30 * np.sqrt(a) + .035 * a; x, y, z = V.pt(p); f = V.F / np.maximum(z, 1); T = st[b] * (.25 + 1.5 * r[:, 3]) * 1.7 * ss(a, 0, .8) * ss(a, life, life * .35) / (s / .45) ** 1.25 * ss(z, 30, 60) * (low + (1 - low) * ss(z, 1100, 350)); q = np.maximum(s * f, .75); tau = np.zeros((V.H, V.W), 'f4'); splat(V, tau, x, y, q * 1.15, np.maximum(q * .8, .7), T * np.minimum(1, (s * f / .75) ** 2), z, soft=3.); veil(V, rgb, tau, np.array([.250, .208, .275]) * (.6 + .4 * low))      # seen from the street it stands in less light, and the far rows of it are left out
HEARTH = np.array([-388.55, 510.28, 9.25])       # top of the opening house's chimney: aspen_house.O + (chimney x + .2, y, top + .15). film.py leaves its own sheets of smoke out of the still pictures
def hearth(V, rgb, t, step=.4, life=12.):
    """Smoke of the opening house, seen from 25 to 40 m: a thin plume of small puffs. smoke() is made for chimneys that are far away and leaves out what is nearer than 30 m."""
    z = V.pt(HEARTH[None])[2][0]
    if not 2 < z < 150: return
    m = round(PERIOD / step); r = _puffs(21, 1, m)[0]; a = (t - np.arange(m) * step) % PERIOD; k = a < life; a, r = a[k], r[k]; q = a / life
    p = HEARTH + np.c_[-.35 * a * q + (r[:, 0] - .5) * .10 * a, .30 * a * (.25 + q) + (r[:, 1] - .5) * .10 * a, .62 * a ** .95 + (r[:, 2] - .5) * .05 * a] + np.c_[np.sin(a * .9 - t * PI * 2 * 9 / 60), np.cos(a * .7 - t * PI * 2 * 7 / 60), 0 * a] * (.035 * a)[:, None]
    x, y, z = V.pt(p); f = V.F / np.maximum(z, 1); s = .11 + .075 * a; tau = np.zeros((V.H, V.W), 'f4'); splat(V, tau, x, y, np.minimum(s * f, 50), np.minimum(s * 1.15 * f, 50), (.03 + .26 * r[:, 3] ** 2) * ss(a, 0, .5) * ss(a, life, life * .25), z, soft=1.); veil(V, rgb, tau * float(ss(z.mean(), 150, 90)), np.array([.185, .178, .275]))
def river(V, rgb, t, life=24.):
    """Mist off the open water; the Yampa is fed by warm springs in town."""
    e = data()['river']; n = len(e); m = 5 * MIN; r = _puffs(9, n, m); a = (t - r[..., 4] * 12 - np.arange(m) * 12.) % PERIOD; on = a < life; b = np.where(on)[0]; a, r = a[on], r[on]; w = ss(a, 0, 7) * ss(a, life, life - 9); p = e[b] + np.c_[(r[:, :2] - .5) * 16 + AIR * .55 * a[:, None], .7 + .05 * a]; x, y, z = V.pt(p); f = V.F / np.maximum(z, 1); s = 5 + 4.5 * r[:, 2] + .16 * a; tau = np.zeros((V.H, V.W), 'f4'); k = (z > 120) & (z < 2200); splat(V, tau, x[k], y[k], np.minimum(s * f, 50)[k], np.maximum((.9 + .05 * a) * f, 1.1)[k], (w * (.09 + .20 * r[:, 3]) * ss(z, 120, 220))[k], z[k], soft=8.); veil(V, rgb, tau, (.180, .165, .245))
def spindrift(V, rgb, t, step=.25, life=3.4):
    """A light breath of wind takes some loose snow over the crest, twice a minute."""
    G_ = np.random.default_rng(4); gusts = ((14, 3.4, 1.), (41, 4.5, .75), (28, 2.5, .3)) if MIN == 1 else [(i * PERIOD / (2 * MIN + 1) + G_.uniform(0, 17), G_.uniform(2.2, 5.5), G_.uniform(.25, 1.)) for i in range(2 * MIN + 1)]
    c = CREST; l = np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]; m = int(PERIOD / step); r = _puffs(12, 1, m * 5)[0]; e = np.repeat(np.arange(m) * step, 5); a = (t - e) % PERIOD; u = (e * 3.1 / 60 * 2 + r[:, 0] * .55) % 1 * (l[-1] - 9); g = sum(np.exp(-(((e - q + PERIOD / 2) % PERIOD - PERIOD / 2) / w) ** 2) * k for q, w, k in gusts) * (a < life) * (r[:, 1] ** 1.5); k = np.where(g > .01)[0]
    if not len(k): return
    a, g, r, u = a[k], g[k], r[k], u[k]; p = np.stack([np.interp(u + (1.6 + .9 * r[:, 3]) * a, l, c[:, i]) for i in range(3)], 1) + np.c_[(.1 - .4 * r[:, 2]) * a, 0 * a, .04 + (.03 + .10 * r[:, 4]) * a]; x, y, z = V.pt(p); f = V.F / np.maximum(z, 1); s = .18 + .24 * a; tau = np.zeros((V.H, V.W), 'f4'); n = z > 8; splat(V, tau, x[n], y[n], np.minimum(s * 1.5 * f, 53)[n], (.07 + .07 * a)[n] * f[n], (g * .36 * ss(u + 2 * a, l[-1], l[-1] - 14) * ss(a, 0, .5) * ss(a, life, life * .4))[n], z[n], soft=1.); veil(V, rgb, tau, (.30, .285, .38))
def _nose(t, ph):
    """Nose in a reindeer's own space, for the standing movements of film.idle"""
    w = 2 * PI * (t - J.LOOP[0]) / SLEIGH; f = 1 + int(ph * 97) % 3; dip, look = max(0, math.cos(w + ph * 40)) ** 14, max(0, math.cos(w + ph * 40 + 2.4)) ** 10; on = 1 - J.gait(t); a, b = on * (.05 * math.sin(f * w + ph * 25) - .42 * dip + .10 * look), on * (.06 * math.sin((f + 1) * w + ph * 31) - .25 * dip + .12 * look)
    def turn(p, o, a): y, z = p[1] - o[0], p[2] - o[1]; return np.array([p[0], o[0] + y * math.cos(a) - z * math.sin(a), o[1] + y * math.sin(a) + z * math.cos(a)])
    d = turn(turn(np.array([0, 1.38, 1.325]), (.93, 1.46), b), (.48, 1.1), a); v = np.array([0, math.cos(a + b - .35), math.sin(a + b - .35)]); return d, v
NOSE = ((-.67, 4.40, .97), (.64, 4.51, .92), (-.69, 7.00, 1.00), (.58, 7.02, .88), (-.31, 9.64, .89), (.45, 9.67, .99), (-.62, 12.14, .77), (.75, 12.28, .97))          # measured on hero.team at rest, in the sleigh's space
TEAM = [((x, y - 1.38, z - 1.325), (k // 2 * .19 + .07 * (k % 2)) % 1) for k, (x, y, z) in enumerate(NOSE)]        # where _nose starts from, and the stride phase
def breath(V, rgb, t, life=2.6, n=20):
    """Warm breath of the eight reindeer, and of Santa, in the frosty air: leaves the nose, slows, widens and is gone after two or three seconds."""
    p0, _ = _sleigh(t); d = np.linalg.norm(p0 - V.c)
    if d > 70: return
    ts = np.linspace(t - 4.2, t, 9); S = [_sleigh(max(q, 0)) for q in ts] if t < J.ARR + 4.5 else [_sleigh(t)] * 9; X = []; R = np.random.default_rng(31).random((9, 15 * MIN, n, 5)); per = (5, 4, 5, 6, 4, 5, 6, 5, 6)
    for i in range(9):
        T = per[i]; u = (t + i * 2.37) % T; b = int(((t + i * 2.37) % PERIOD) // T)
        for j in range(n):
            a = u - j * .055
            if not .02 < a < life: continue
            q = np.clip((t - a - ts[0]) / (ts[1] - ts[0]), 0, 8); k = min(int(q), 7); r = R[i, b % (15 * MIN), j]; o, M = S[k + (q - k > .5)]; o = S[k][0] + (S[k + 1][0] - S[k][0]) * (q - k)
            if i < 8: at, ph = TEAM[i]; e, v = _nose(t - a, ph); e = e + np.array(at) + (0, 0, .02); v = np.array([math.copysign(.62, at[0]), v[1] * .72, v[2] - .12]); g = 1.       # out to the side, clear of the one in front
            else: e, v, g = np.array([0, .24, 1.62]), np.array([0, .95, -.15]), .55
            v = v + (r[:3] - .5) * .5; go = (.62 - .017 * j) * (1 - math.exp(-a / .5)) * (.75 + .5 * r[3]); X.append((*(o + M @ (e + v * go) + np.array([.16 * (1 if i > 7 else math.copysign(1, TEAM[i][0][0])), .05, .10]) * a ** 1.3), .016 + .070 * a ** .7 + .03 * a, g * (.6 + .8 * r[4]) * float(ss(a, 0, .3)) * float(ss(a, life, .25)) * math.sin(PI * (j + 1.5) / (n + 2)), a))
    if not X: return
    q = np.array(X); x, y, z = V.pt(q[:, :3]); v = J.speed(t); q[:, 4] /= 1 + (v / 2.5) ** 2; q[:, 3] += .035 * v * np.minimum(q[:, 5], 1) ** .5; s = q[:, 3] * V.F / np.maximum(z, 1); k = z > 2.5; tau = np.zeros((V.H, V.W), 'f4'); splat(V, tau, x[k], y[k], np.minimum(s, 53)[k], np.minimum(s, 53)[k], (q[:, 4] * .125 / (q[:, 3] / .09) ** 1.1)[k], z[k], soft=.25); veil(V, rgb, .45 * (1 - np.exp(-tau / .6)), (.21, .205, .30))        # never denser than a third: the head behind it stays visible
def overlay(rgb, depth, t, cam, only=None):
    """See the top of the file. Returns a new picture; the input stays as it is."""
    rgb = np.array(rgb[..., :3], 'f4'); depth = np.where(np.isfinite(depth) & (depth > 0), depth, 1e9).astype('f4'); V = View(cam, depth); V.t = float(t); tp = round(V.t % PERIOD, 6) % PERIOD
    for n in only.split() if isinstance(only, str) else only or PARTS: globals()[n](V, rgb, t if n in ('breath', 'lantern') else tp)
    return rgb
if __name__ == '__main__' and sys.argv[1:2] == ['bake']: bake(*sys.argv[2:3])
