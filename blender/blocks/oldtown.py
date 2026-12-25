"""Old Town from the air: the blocks the sleigh crosses between Aspen Street and Lincoln (journey seconds 14 to 82).
World: x = d, y = s, z = height, as everywhere.
    te_col = terrain collection:  terrain.town(te_col, exclude=aspen.EXCLUDE + oldtown.EXCLUDE);  oldtown.carve(te_col)  (after aspen.carve)
    oldtown.ground(col);  oldtown.build(col)          build(col, near=...) can be limited to one view for tests
ground() replaces terrain's coarse snow inside ZONE, except aspen.RECT and the avenue sheet of streetscape.py, and meets both at their own height.
soil(x, y) = finished snow surface. chimneys() = tops of the chimneys, for smoke.
Map data: outlines and sizes of the buildings, streets, alleys, relief. Invented: roof shapes, windows, colours, yards, trees, poles, cars, lights."""
import bpy, math, random, functools, numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter, map_coordinates
from scipy.interpolate import RegularGridInterpolator
from scipy.spatial import cKDTree
import journey as J, terrain as te
from kit import mat, plain, principled, glow, scan, SNOW, snow_slab
from village import Net
from street import light
from blocks import aspen, streetscape as sc
from blocks.streetscape import Mk, shared, inst, place, dim, carmesh, COLORS
once = functools.lru_cache(None); PI = math.pi
sm = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x) - a) / (b - a), 0, 1))      # keeps single precision
ZONE = (194., 614., -430., 60.)                                      # s0, s1, d0, d1: on terrain.py's grid lines
EXCLUDE = [(140., 340., -480., 70.), (340., 366., -285., 70.), (366., 640., -285., -8.)]
AV = (330., -72.)                                                    # streetscape.ground begins at this s, and at this d
RS = .125                                                            # metres per pixel of the ground maps
FIRS = True                                                          # False: no scanned trees, for tests in little memory. Every fourth one near the path is a scan; the others carry visible pads of snow
WARM = (1, .60, .28); SNOWC = (.86, .90, .97)

# ---- flight ---------------------------------------------------------------------------------------------------------
@once
def flight(): t = np.arange(12, 84, .5); c = [J.camera(v) for v in t]; p = np.array([e[0] for e in c]); d = np.array([e[1] for e in c]) - p; return p, d / np.linalg.norm(d, axis=1)[:, None], np.array([J.sleigh(v)[0] for v in t])
def seen(x, y, z=None, half=46.):
    """Nearest distance from which the first flight's camera has a point in or near the picture (999: never)."""
    p, d, _ = flight(); z = float(te.H(y, x)) + 3 if z is None else z; v = np.array([x, y, z]) - p; r = np.linalg.norm(v, axis=1); k = ((v * d).sum(1) > np.cos(np.radians(half)) * r) | (r < 14); return float(r[k].min()) if k.any() else 999.
@once
def _air(): t = np.arange(11, 84, .2); return np.array([J.camera(v)[0] for v in t]), np.array([J.sleigh(v)[0] for v in t])
def flyable(x, y, top, rad):
    """False where something of this height and radius would come near the camera or the team (which is 12 m long)."""
    c, s = _air(); return not ((np.hypot(c[:, 0] - x, c[:, 1] - y) < rad + 3.) & (c[:, 2] < top + 2.5)).any() and not ((np.hypot(s[:, 0] - x, s[:, 1] - y) < rad + 9.) & (s[:, 2] < top + 4.5)).any()

# ---- streets --------------------------------------------------------------------------------------------------------
HALF = dict(residential=4.9, tertiary=5.9, secondary=6, trunk=8, unclassified=4., service=2.3, unknown=2.2)
@once
def streets():
    """Every road piece in reach: (class, half width, points (x, y) every metre)."""
    out = []
    for r, q in te.lines('roads'):
        if r['class'] in HALF and r['class'] != 'trunk':
            p = te.resample(q, 1.)[0][:, ::-1]; k = (p[:, 1] > ZONE[0] - 30) & (p[:, 1] < ZONE[1] + 30) & (p[:, 0] > ZONE[2] - 30) & (p[:, 0] < ZONE[3] + 30)
            if k.sum() > 4: out.append((r['class'], HALF[r['class']], p))
    out.append(('service', 1.9, np.c_[np.linspace(-298, -236, 63), np.full(63, 540.5)])); return out
@once
def _roads(alley):
    P = [p for c, _, p in streets() if (c in ('service', 'unknown')) == alley]; P += [] if alley else [np.c_[np.full(140, 1.25), np.linspace(190, 600, 140)]]; P = np.concatenate(P); return P, cKDTree(P)
def nearest(p, alley=False): P, T = _roads(alley); d, i = T.query(p); return float(d), P[i]

# ---- houses: outline -> wings -----------------------------------------------------------------------------------------
class W:
    """A wing in the house's own frame: box x0..x1, y0..y1, eaves at h, pitch p, ridge along ax; low = side a shed roof slopes down to; att = side that dies into its parent."""
    def __init__(s, r, h, p=0., t='gable', ax='y', low='E', att=None, o=.5, rk=.4, walls=True, z=0., T=.42): s.r = tuple(map(float, r)); s.h, s.p, s.t, s.ax, s.low, s.att, s.o, s.rk, s.walls, s.z, s.T = h, p, t, ax, low, att, o, rk, walls, z, T; s.lit = None; s.slid = None; s.th = .16; s.metal = None
    def ov(s, sd):
        if s.t == 'flat' or sd == s.att: return 0.
        if s.t == 'hip': return s.o
        if s.t == 'shed': return s.o if sd == s.low else (0. if sd == OPP[s.low] else s.rk)
        return s.o if (sd in 'EW') == (s.ax == 'y') else s.rk
    @property
    def e(s): x0, x1, y0, y1 = s.r; return x0 - s.ov('W'), x1 + s.ov('E'), y0 - s.ov('N'), y1 + s.ov('S')
    def under(s, x, y, soft=0.):
        """Underside of the roof plane, extended without end."""
        x0, x1, y0, y1 = s.r; ab = (lambda v: np.sqrt(v * v + soft * soft)) if soft else np.abs; X = (x1 - x0) / 2 - ab(x - (x0 + x1) / 2); Y = (y1 - y0) / 2 - ab(y - (y0 + y1) / 2)
        if s.t == 'flat': return s.h + 0 * X
        if s.t == 'hip': return s.h + s.p * (np.minimum(X, Y) if not soft else -soft * np.logaddexp(-X / soft, -Y / soft))
        if s.t == 'shed': return s.h + s.p * dict(E=x1 - x, W=x - x0, S=y1 - y, N=y - y0)[s.low]
        return s.h + s.p * (X if s.ax == 'y' else Y)
    @property
    def top(s): x0, x1, y0, y1 = s.r; return float(s.under(np.array([x0, x1, (x0 + x1) / 2]), np.array([y0, y1, (y0 + y1) / 2])).max())
    def has(s, x, y, m=0.): x0, x1, y0, y1 = s.r; return (x > x0 + m) & (x < x1 - m) & (y > y0 + m) & (y < y1 - m)
OPP = dict(E='W', W='E', N='S', S='N'); NRM = dict(E=(1, 0), W=(-1, 0), N=(0, -1), S=(0, 1))
def bigrect(M):
    """Largest all-true rectangle of a mask: (area, i0, i1, j0, j1)."""
    n, m = M.shape; H = np.zeros(m, int); best = (0, 0, 0, 0, 0)
    for i in range(n):
        H = np.where(M[i], H + 1, 0); st = []; h = H.tolist() + [0]
        for j, v in enumerate(h):
            a = j
            while st and st[-1][1] >= v:
                a, u = st.pop(); A = u * (j - a)
                if A > best[0]: best = (A, i - u + 1, i + 1, a, j)
            st.append((a, v))
    return best
def split(q):
    """Outline in its own frame cut into rectangles, largest first: [(x0, x1, y0, y1, attached side, parent)]."""
    lo, hi = q.min(0), q.max(0); g = float(np.clip(math.sqrt(np.prod(hi - lo)) / 42, .22, .5)); a, b = np.arange(lo[0] + g / 2, hi[0], g), np.arange(lo[1] + g / 2, hi[1], g); A, B = np.meshgrid(a, b, indexing='ij'); M = te.inside(q, A, B); left = M.copy(); own = np.full(M.shape, -1); out = []
    for k in range(7):
        n, i0, i1, j0, j1 = bigrect(left)
        if n * g * g < (4. if k else 0) or min(i1 - i0, j1 - j0) * g < 1.1: break
        R = [i0, i1, j0, j1]; att = par = None
        if k:
            sides = dict(W=own[i0 - 1, j0:j1] if i0 > 0 else None, E=own[i1, j0:j1] if i1 < len(a) else None, N=own[i0:i1, j0 - 1] if j0 > 0 else None, S=own[i0:i1, j1] if j1 < len(b) else None); c = {}
            for sd, v in sides.items():
                if v is not None and (v >= 0).any(): w = np.bincount(v[v >= 0]); c[sd] = (w.max() / len(v), int(w.argmax()))
            if c:
                sd = max(c, key=lambda e: c[e][0])
                if c[sd][0] > .6: att, par = sd, c[sd][1]
        own[i0:i1, j0:j1] = k; left[i0:i1, j0:j1] = False; r = [lo[0] + i0 * g, lo[0] + i1 * g, lo[1] + j0 * g, lo[1] + j1 * g]
        for e, v in ((0, lo[0]), (1, hi[0]), (2, lo[1]), (3, hi[1])): r[e] = v if abs(r[e] - v) < g else r[e]
        out.append((*r, att, par))
    return out
PAL = [((.34, .37, .38), (.72, .71, .67)), ((.46, .38, .24), (.70, .68, .60)), ((.17, .21, .27), (.70, .70, .68)), ((.33, .09, .06), (.70, .67, .60)), ((.60, .58, .52), (.16, .20, .19)), ((.27, .155, .085), (.12, .08, .055)), ((.21, .27, .21), (.70, .68, .60)), ((.64, .62, .57), (.24, .05, .04)), ((.50, .42, .33), (.30, .20, .13)), ((.12, .14, .15), (.50, .30, .16)), ((.40, .22, .11), (.10, .12, .10)), ((.55, .47, .24), (.72, .70, .64)), ((.25, .33, .38), (.74, .73, .70))]
ROOFM = [(.05, .055, .06), (.10, .035, .025), (.03, .07, .05), (.09, .07, .055), (.16, .165, .17), (.045, .05, .055)]
WHITE, GOLD, MULTI = [(1, .70, .38)], [(1, .56, .20)], [(1, .56, .20), (1, .05, .03), (.06, .75, .14), (.08, .28, 1), (1, .30, .04)]
class Hs:
    """One building: footprint i of terrain.foot(), its frame, wings and style. Same result every time (own random numbers)."""
    def __init__(s, i, q, b):
        s.i = i; R = s.R = random.Random(i * 7919 + 13); s.c = q.mean(0)[::-1]; P, X, Y, w, l, Ar = te.rect(q[:, ::-1]); X, Y, P = (np.asarray(e, float) for e in (X, Y, P))
        if X[0] * Y[1] - X[1] * Y[0] < 0: P = P + X * w; X = -X
        s.P, s.X, s.Y, s.w, s.l = P, X, Y, w, l; s.A = .5 * abs(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])); s.q = q; L = np.stack([(q[:, ::-1] - P) @ X, (q[:, ::-1] - P) @ Y], 1)
        s.gz = te.H(q[:, 0], q[:, 1]); s.g = float(np.median(s.gz)); s.low = float(s.gz.min()) - 1.; s.D = min(seen(*s.c), *(seen(e[1], e[0]) for e in q[::2])); s.lod = 0 if s.D < 85 else 1 if s.D < 165 else 2
        s.dr, n = nearest(s.c); s.da, m = nearest(s.c, True); s.kind = 'shed' if s.A < 30 else 'garage' if s.A < 62 else 'shop' if s.A > 430 or (s.c[0] > -112 and s.A > 200) else 'big' if s.A > 235 else 'home'; hb = b['height'] or 0
        if s.kind in ('shed', 'garage') and s.da < s.dr: n = m
        s.face = s.side(n - s.c); s.back = OPP[s.face]; s.wall, s.trim = R.choice(PAL); s.metal = R.choice(ROOFM); s.skin = R.choices(('clap', 'shake', 'batten', 'log', 'stucco', 'brick'), (5, 2, 2, .8, .6, .5) if s.kind != 'shop' else (1.4, .3, 1, 0, 1.6, 3))[0]
        if s.skin == 'brick': s.wall = R.choice(((.36, .12, .075), (.30, .13, .09), (.42, .20, .12), (.40, .30, .22)))
        if s.skin == 'log': s.wall, s.trim = (.30, .16, .075), (.16, .09, .05)
        s.lights = None if s.kind == 'shed' or R.random() > dict(garage=.16, shop=.36).get(s.kind, .5) else R.choices((WHITE, GOLD, MULTI), (3, 3, 2.2))[0]; s.floor = .15 if s.kind in ('shed', 'garage', 'shop') else .5; s.T = R.uniform(.36, .52)
        e = 2.35 if s.kind == 'shed' else 2.6 if s.kind == 'garage' else R.uniform(3.6, 4.3) if s.kind == 'shop' and hb < 6.5 else R.uniform(6.2, 7.2) if s.kind == 'shop' else 5.3 if hb >= 6.8 or (s.kind == 'big' and R.random() < .6) else R.choice((3.3, 3.9)) if hb >= 4.6 or R.random() < .28 else 2.8; s.eave = e; s.wings = []; rs = split(L); s.flat = s.kind == 'shop' and R.random() < .74
        for k, (x0, x1, y0, y1, att, par) in enumerate(rs):
            d = .035 * k; r = (x0 + .06 + d, x1 - .06 - d, y0 + .06 + d, y1 - .06 - d); a, c = x1 - x0, y1 - y0
            if s.flat: s.wings.append(W(r, e + (0 if k == 0 else R.choice((-.9, -.5, .45, .8)) if e > 4 else R.choice((-.45, .4, .7))), t='flat', T=s.T, z=0)); continue
            if k == 0: ax = 'y' if c >= a else 'x'; ax = ax if max(a, c) > 1.25 * min(a, c) or R.random() < .5 else ('x' if ax == 'y' else 'y'); sp = a if ax == 'y' else c; p = R.uniform(.70, 1.) if sp < 8 else R.uniform(.5, .74) if sp < 12 else R.uniform(.32, .42); t = 'hip' if R.random() < (.24 if s.kind in ('home', 'big') else .12) and max(a, c) > min(a, c) + .8 else 'gable'; p = p if t == 'gable' else min(p, .62); s.wings.append(W(r, e, p, t, ax, T=s.T, o=R.uniform(.4, .62), rk=R.uniform(.3, .5) if s.A > 30 else .2)); continue
            q_ = s.wings[par] if par is not None and par < len(s.wings) else None
            if q_ is None or q_.t == 'shed': s.wings.append(W(r, min(e, 2.7), .55, 'gable', 'y' if c >= a else 'x', T=s.T)); continue
            dep, wid = (a, c) if att in 'EW' else (c, a); ax = 'x' if att in 'EW' else 'y'; h = q_.h if q_.h < 4.5 or R.random() < .45 else 2.8; peak = q_.top; end = q_.t != 'gable' or q_.ax != ax
            if dep < 3.4 and wid > dep * 1.15 or not end:      # lean-to; also where the parent shows its gable end
                hi = min(q_.h, 2.9 + .22 * dep) - .02 if end else min(h + .1, 3.1); lo_ = max(2.05, hi - .42 * dep); r = list(r); j = dict(W=0, E=1, N=2, S=3)[att]; r[j] += (-.25 if j % 2 == 0 else .25); s.wings.append(W(r, lo_, (hi - lo_) / (dep + .25), 'shed', ax, low=OPP[att], att=att, T=s.T * .9, rk=.25)); continue
            p = min(q_.p if q_.t == 'gable' else .6, (peak - .35 - h) * 2 / wid) if h > q_.h - .5 else min(.7, (q_.h - h + 1.2) * 2 / wid); p = max(p, .22); r = list(r); j = dict(W=0, E=1, N=2, S=3)[att]; px = (q_.r[0] + q_.r[1]) / 2 if ax == 'x' else (q_.r[2] + q_.r[3]) / 2; r[j] = px if h > q_.h - .5 else r[j] + (-.3 if j % 2 == 0 else .3); s.wings.append(W(r, h, p, 'gable', ax, att=att, T=s.T, o=s.wings[0].o * .9, rk=s.wings[0].rk))
        m = s.wings[0]
        if s.kind in ('home', 'big') and m.t == 'gable' and 3.1 < e and (s.lod < 2 or R.random() < .5): s.dormers(m)
        if not s.flat and s.lod < 2 and R.random() < .10:           # a metal roof has let go of part of its load
            for u in s.wings: u.slid = (R.choice((-1, 1)), R.uniform(.22, .5), i) if u.t == 'gable' else None
        for u in s.wings:
            u.metal = s.metal
            if s.lights and u.walls: u.lit = s.lights
        s.feat = []; s.win = []; s.plan()
    def side(s, v): v = np.asarray(v, float); a, b = float(v @ s.X), float(v @ s.Y); return ('E' if a > 0 else 'W') if abs(a) * s.l > abs(b) * s.w else ('S' if b > 0 else 'N')
    def w2(s, x, y): return s.P + s.X * x + s.Y * y
    def dormers(s, m):
        R = s.R; x0, x1, y0, y1 = m.r; L = (y1 - y0) if m.ax == 'y' else (x1 - x0); sp = (x1 - x0) if m.ax == 'y' else (y1 - y0); big = m.h > 4.8; n = 1 if L < 9 else R.choice((1, 2, 2)) if L < 16 else int(L / 6)
        for sg in ((s.face,) if R.random() < .6 else (s.face, s.back)):
            if (sg in 'EW') != (m.ax == 'y') or sp * m.p < 3.2: continue
            wd = R.uniform(2.1, 2.7) if not big else R.uniform(3., 4.4); shed = R.random() < .22 and not big; wd = wd * 1.7 if shed else wd
            for j in range(n):
                c = L * (j + .5) / n; bk = .0 if big else .55; h = m.h + (m.p * bk + 1.3 if not big else .25); hs = sp / 2; top = m.h + m.p * hs - .25
                if h + .4 > top: continue
                a, b = (bk + (.03 if big else 0), hs) if sg in 'WN' else (sp - hs, sp - bk - (.03 if big else 0)); p = min(.85, (top - h) * 2 / wd)
                r = (x0 + a, x0 + b, y0 + c - wd / 2, y0 + c + wd / 2) if sg in 'EW' else (x0 + c - wd / 2, x0 + c + wd / 2, y0 + a, y0 + b)
                d = W(r, h, p if not shed else .16, 'shed' if shed else 'gable', 'x' if sg in 'EW' else 'y', low=sg, att=OPP[sg], o=.24, rk=.3, z=m.h - .1, T=s.T * .85); d.dormer = sg; s.wings.append(d)
    def wallrun(s, w, sd):
        """Left end, direction to the right (seen from outside) and length of a wing's wall."""
        x0, x1, y0, y1 = w.r; return dict(E=((x1, y0), (0, 1), y1 - y0), W=((x0, y1), (0, -1), y1 - y0), N=((x0, y0), (1, 0), x1 - x0), S=((x1, y1), (-1, 0), x1 - x0))[sd]
    def free(s, w, x, y, z0, z1):
        """No other wing of the house in front of a wall patch at (x, y), z0..z1."""
        for o in s.wings:
            if o is w: continue
            a, b, c, d = o.e
            if a - .1 < x < b + .1 and c - .1 < y < d + .1 and (o.walls or z1 > o.under(x, y) - .25) and z0 < float(o.under(np.float64(x), np.float64(y))) + .75: return False
        return True
    def plan(s):
        """Doors, garage doors, porch, windows; in the house frame. win: (wing, side, u, z, w, h, brightness, style)."""
        R = s.R; m = s.wings[0]; fl = s.floor; main = [w for w in s.wings if w.walls and not hasattr(w, 'dormer')]; done = False; drive = None
        def spot(w, sd, u, off=.45): (ax, ay), (dx, dy), L = s.wallrun(w, sd); n = NRM[sd]; return ax + dx * u + n[0] * off, ay + dy * u + n[1] * off
        want = 1 if s.kind == 'garage' else 0 if s.kind in ('shed', 'shop') else int(R.random() < (.5 if s.A > 125 else .1)); used = {}
        cand = [(w, sd) for w in main[::-1] for sd in 'EWNS' if sd != w.att]; toroad = lambda w, sd: nearest(s.w2(*spot(w, sd, s.wallrun(w, sd)[2] / 2, 4)), False)[0]; toalley = lambda w, sd: nearest(s.w2(*spot(w, sd, s.wallrun(w, sd)[2] / 2, 4)), True)[0]
        if want:
            best = []
            for w, sd in cand:
                L = s.wallrun(w, sd)[2]; g = min(5.0 if L > 6.2 else 2.7, L - .5)
                if g < 2.4 or not s.free(w, *spot(w, sd, L / 2, .8), 0, 2.4): continue
                best.append((min(toroad(w, sd), toalley(w, sd) + 1) + R.random() * 2 + (3 if w is m and s.kind != 'garage' else 0), len(best), w, sd, L, g))
            if best: _, _, w, sd, L, g = min(best); used.setdefault((id(w), sd), []).append((L / 2 - g / 2 - .35, L / 2 + g / 2 + .35)); s.feat.append(('gdoor', w, sd, L / 2, g)); drive = (w, sd, L / 2, g)
        if s.kind in ('home', 'big', 'shop'):
            best = []
            for w, sd in cand:
                L = s.wallrun(w, sd)[2]
                if L < 2.6: continue
                for f in (.5, .3, .7):
                    u = L * f
                    if any(k[0] - .7 < u < k[1] + .7 for k in used.get((id(w), sd), ())) or not s.free(w, *spot(w, sd, u, 1.2), 0, 2.6): continue
                    best.append((nearest(s.w2(*spot(w, sd, u, 3)))[0] + (0 if sd == s.face else 5) + R.random(), len(best), w, sd, u, L)); break
            if best:
                _, _, w, sd, u, L = min(best); s.feat.append(('door', w, sd, u, R.choice(((.28, .03, .03), (.05, .12, .10), (.06, .09, .20), (.30, .16, .07), (.45, .30, .05))))); used.setdefault((id(w), sd), []).append((u - .75, u + .75))
                if s.kind != 'shop' and w.h > 2.6 and R.random() < .82:        # covered porch
                    a, b = max(.05, u - R.uniform(1.4, 4)), min(L - .05, u + R.uniform(1.4, 4)); d = R.uniform(1.6, 2.4); (ax, ay), (dx, dy), _ = s.wallrun(w, sd); n = NRM[sd]; c = [(ax + dx * v + n[0] * e, ay + dy * v + n[1] * e) for v in (a, b) for e in (.02, d)]; c = np.array(c)
                    if all(s.free(w, *spot(w, sd, v, d), 0, 2.4) for v in (a, b)): lo_ = fl + 2.05; p = W((*sorted((c[:, 0].min(), c[:, 0].max())), *sorted((c[:, 1].min(), c[:, 1].max()))), lo_, min(.45, (min(w.h, 3.4) - .12 - lo_) / d) if w.h < 3.4 else .32, 'shed', 'x', low=sd, att=OPP[sd], o=.28, rk=.22, walls=False, T=s.T * .85); p.metal = s.metal; p.lit = s.lights; p.porch = True; s.wings.append(p)
                s.door = (w, sd, u)
        if s.kind == 'shed': w, sd = m, s.face; L = s.wallrun(w, sd)[2]; s.feat.append(('door', w, sd, L / 2, tuple(.6 * v for v in s.wall))) if L > 1.6 else None; return
        shop = s.kind == 'shop'; on = .30 if s.kind == 'garage' else R.uniform(.35, .8) if not shop else R.uniform(.5, .9); st = R.choice((1.0, 1.2, 1.35)); tall = R.choice((1.25, 1.4, 1.5)); cc = R.random()
        Q = random.Random(s.i * 13 + 5); un = Q.choice((2, 2, 3, 4)); rooms = [Q.choice((1.35, 1.1, .9, .35, .22, 0.)) for _ in range(47)]      # tenants side by side: some at work, some with a night light, some gone home
        for w in main:
            nf = max(1, int((w.h - fl + .55) / 2.62)) if not shop else max(1, int((w.h - fl + .3) / 3.1)); fh = 2.62 if not shop else 3.3
            for sd in 'EWNS':
                if sd == w.att: continue
                L = s.wallrun(w, sd)[2]
                if L < 1.7: continue
                ks = used.get((id(w), sd), ()); road = nearest(s.w2(*spot(w, sd, L / 2, 6)))[0] < 26
                for f in range(nf):
                    front = shop and f == 0 and road and sd in (s.face, 'E' if s.face in 'NS' else 'S'); step = R.uniform(2.3, 3.3) if not shop else 3.4 if front else R.uniform(2.6, 3.4); n = max(1, int(L / step)) if s.kind != 'garage' else 1
                    for j in range(n):
                        if R.random() < (.14 if not front else .04) and n > 1: continue
                        ww, hh, z = (2.6, 2.0, fl + .45) if front else (R.choice((st, st, st * 1.5, .7)), tall, fl + .82); u = L * (j + .5) / n; z = z + f * fh; ww = min(ww, L / n - .45); hh = min(hh, w.h - .22 - z)
                        if ww < .5 or hh < .5 or f == 0 and any(k[0] - ww / 2 - .1 < u < k[1] + ww / 2 + .1 for k in ks) or not s.free(w, *spot(w, sd, u), z, z + hh): continue
                        s.win.append((w, sd, u, z, ww, hh, (R.uniform(.7, 1.5) if R.random() < (on + .15 if front else on) else 0.) * (rooms[(len(rooms) // 2 + 31 * 'EWNS'.index(sd) + 7 * f + j // un) % len(rooms)] if shop else 1.), (R.random() * .5 + cc * .5, R.random())))
                if w.t in ('gable',) and (sd in 'NS') == (w.ax == 'y') and w.p * L / 2 > 1.9:     # window in the gable
                    gh = min(1.3, w.p * L / 2 * .5); gw = min(1.5, L * .3); z = w.h + .22 if nf * fh + fl < w.h + .9 else w.h + .5
                    if z + gh < w.h + w.p * (L / 2 - gw / 2) - .25 and s.free(w, *spot(w, sd, L / 2), z, z + gh): s.win.append((w, sd, L / 2, z, gw, gh, R.uniform(.7, 1.4) if R.random() < on else 0., (cc, R.random())))
        for w in s.wings:
            if hasattr(w, 'dormer'): L = s.wallrun(w, w.dormer)[2]; z = w.h - 1.02 if w.h > s.wings[0].h + .9 else w.h - .2; hh = min(.98 if w.h > s.wings[0].h + .9 else 1.15, w.under(*[(w.r[0] + w.r[1]) / 2, (w.r[2] + w.r[3]) / 2]) - z - .2); hh > .45 and s.win.append((w, w.dormer, L / 2, z, min(L - .8, 1.5) if w.t == 'gable' else L - .9, hh, R.uniform(.7, 1.4) if R.random() < on + .1 else 0., (cc, R.random())))
        s.drive = drive
    door = drive = None
    def wp(s, w, sd, u, off): (ax, ay), (dx, dy), L = s.wallrun(w, sd); n = NRM[sd]; return s.w2(ax + dx * u + n[0] * off, ay + dy * u + n[1] * off)
    def nw(s, sd): n = NRM[sd]; return s.X * n[0] + s.Y * n[1]
@once
def houses():
    """Everything inside EXCLUDE that no other module builds."""
    out = []; inb = lambda c, E: any(e[0] < c[0] < e[1] and e[2] < c[1] < e[3] for e in E)
    for i, (q, b) in enumerate(te.foot()):
        c = q.mean(0)
        if inb(c, EXCLUDE) and not inb(c, aspen.EXCLUDE) and not te.modelled(q) and b['class'] != 'roof':
            h = Hs(i, q, b)
            if h.A >= 9 and h.wings: out.append(h)
    return out
def chimneys(): return np.array([c for h in houses() for c in getattr(h, 'chim', [])])

# ---- ground maps ------------------------------------------------------------------------------------------------------
NS, NX = int((ZONE[1] - ZONE[0]) / RS), int((ZONE[3] - ZONE[2]) / RS)
pix = lambda P: [((x - ZONE[2]) / RS, (y - ZONE[0]) / RS) for x, y in P]
def nz(f, seed, rows=NS, cols=NX, rs=RS):
    """Smooth noise with bumps of about 1/f metres, mean 0, spread about .35; as a whole map."""
    a, b = max(2, int(rows * rs * f * 2) + 3), max(2, int(cols * rs * f * 2) + 3); g = np.random.default_rng(seed).standard_normal((a, b)).astype('f4') * .42; return np.asarray(Image.fromarray(g).resize((cols, rows), Image.BICUBIC))
def draw(polys=(), lines=(), lo=None):
    im = Image.new('L', (NX, NS)); d = ImageDraw.Draw(im); [d.polygon(pix(p), fill=255) for p in polys]
    for p, hw in lines: d.line(pix(p), fill=255, width=max(1, round(2 * hw / RS)), joint='curve')
    return np.asarray(im) > 127
@once
def outlines():
    """Floor plans in the world, as rectangles, of my own houses and (as outlines) everybody else's."""
    out = [[h.w2(x, y) for x, y in ((r[0], r[2]), (r[1], r[2]), (r[1], r[3]), (r[0], r[3]))] for h in houses() for w in h.wings if w.walls and not hasattr(w, 'dormer') for r in (w.r,)]; mine = {h.i for h in houses()}
    return out + [q[:, ::-1] for i, (q, _) in enumerate(te.foot()) if i not in mine and ZONE[0] - 20 < q[:, 0].mean() < ZONE[1] + 20 and ZONE[2] - 20 < q[:, 1].mean() < ZONE[3] + 40]
@once
def solid(): return draw(outlines())
def hit(p, pad=0.):
    """Does a line of points (x, y) touch a building?"""
    p = np.asarray(p); i, j = ((p[:, 1] - ZONE[0]) / RS).astype(int).clip(0, NS - 1), ((p[:, 0] - ZONE[2]) / RS).astype(int).clip(0, NX - 1); return solid()[i, j]
@once
def pads():
    """Parking bays ploughed along the alleys behind shops and larger houses: (corners, middle, angle of a car standing in it)."""
    out = []; sol = solid(); H = np.array([h.c for h in houses() if h.kind in ('shop', 'big')]); free_ = lambda P: not hit(P).any()
    for n, (c, hw, p) in enumerate(streets()):
        if c not in ('service', 'unknown') or len(p) < 14: continue
        t = np.gradient(p, axis=0)
        for g in (-1, 1):
            for j, i in enumerate(np.arange(5., len(p) - 5, 2.85)):
                if random.Random(n * 97 + g * 13 + j // 7).random() > (.75 if p[int(i)][0] > -112 else .3): continue
                q = np.array([np.interp(i, np.arange(len(p)), p[:, k]) for k in (0, 1)]); v = t[int(i)]; v = v / (np.hypot(*v) + 1e-9); m = np.array([-v[1], v[0]]) * g; C = [q + m * a + v * b for a, b in ((hw - .4, -1.6), (hw - .4, 1.6), (hw + 5.6, 1.6), (hw + 5.6, -1.6))]; mid = q + m * (hw + 2.75)
                if np.hypot(*(H - mid).T).min() > 34 or not free_([a + (b - a) * f for a, b in zip(C, C[1:] + C[:1]) for f in (0, .3, .7)] + [mid, mid + m * 3.6]) or nearest(mid)[0] < 11: continue
                out.append((C, mid, math.atan2(m[1], m[0])))
    return out
@once
def paths():
    """Walks and drives: (points, half width, 'walk' or 'drive')."""
    out = []; R = random.Random(8)
    for h in houses():
        if h.lod > 1 and h.D > 260: continue
        if h.drive:
            w, sd, u, g = h.drive; a = h.wp(w, sd, u, .1); n = h.nw(sd); b = a + n * 5; d, e = min((nearest(b), nearest(b, True)), key=lambda v: v[0]); f = b + n * max(0, float((e - b) @ n)) if float((e - b) @ n) > .8 * d else e
            if d < 34:
                p = te.resample(np.array([a, b, f]), .5)[0]
                if not hit(p[4:]).any(): out.append((p, g / 2 + .2, 'drive')); h.dr_ = p
        if h.door:
            w, sd, u = h.door; a = h.wp(w, sd, u, .4); n = h.nw(sd); d, e = nearest(a); k = float((e - a) @ n); b = a + n * 3.2; f = a + n * k if k > .75 * d else e
            if d < 36:
                p = te.resample(np.array([a, b, f]), .5)[0]
                if not hit(p[8:]).any(): out.append((p, .55 if h.kind != 'shop' else .9, 'walk')); h.wk_ = p
    return out
@once
def trails():
    """Trodden lines through deep snow: back doors to sheds, short cuts between houses, along fences."""
    out = []; R = np.random.default_rng(77); H = [h for h in houses() if h.D < 170 and h.kind != 'shop']; small = [h for h in H if h.kind in ('shed', 'garage')]; hom = [h for h in H if h.kind in ('home', 'big')]
    for h in hom:
        o = [g for g in small if np.hypot(*(g.c - h.c)) < 32] or [g for g in hom if g is not h and np.hypot(*(g.c - h.c)) < 30]
        for g in o[:2]:
            if R.random() < .25: continue
            v = g.c - h.c; a, b = h.c + v * .1, g.c - v * .05; m = (a + b) / 2 + R.normal(0, 3.5, 2); t = np.linspace(0, 1, 60)[:, None]; p = a * (1 - t) ** 2 + 2 * m * t * (1 - t) + b * t * t; k = ~hit(p)
            if k.sum() > 20 and (~k[20:40]).sum() == 0: out.append(p[k])
    for h in [h for h in houses() if h.D < 230 and h.door]:                # out of the door and across the yard: to the neighbours, round the house, to the street
        for _ in range(int(R.integers(1, 4))):
            w, sd, u = h.door; a = h.wp(w, sd, u, 1.5); v = h.nw(sd) * R.uniform(-9, 14) + h.nw('E' if sd in 'NS' else 'S') * R.choice((-1, 1)) * R.uniform(11, 27); b = a + v; m = a + v * R.uniform(.2, .8) + h.nw(sd) * R.uniform(2, 9); t = np.linspace(0, 1, 70)[:, None]; p = a * (1 - t) ** 2 + 2 * m * t * (1 - t) + b * t * t; p = p + np.c_[np.sin(t * 9 + h.i), np.cos(t * 7 + h.i)] * .5; k = hit(p); n = int(k.argmax()) if k.any() else len(p); n > 18 and out.append(p[:n - 1])
    return out
@once
def base():
    """terrain.py's own coarse mesh as an interpolator (y, x): what my sheet has to meet along its outer edges."""
    s = np.unique(np.round(np.r_[np.arange(te.S0, te.S1 + 1, 6.), 329.9, 331, 999, 1000.1, *[(c - 7.3, c - 6.6, c + 6.6, c + 7.3) for c in te.CROSS]], 2)); d = np.unique(np.r_[np.arange(te.D0, -106, 6.), np.arange(-106, -73, 3.), -72.1, -71, -55, -40, -28, -20, -13, -8, 0, 8, 13, 20, 28, 40, 50, 60]); return RegularGridInterpolator((s, d), te.H(*np.meshgrid(s, d, indexing='ij')))
@once
def maps():
    """Everything painted on or pressed into the snow, as pictures of the whole zone (rows y, columns x)."""
    X = (ZONE[2] + (np.arange(NX) + .5) * RS).astype('f4'); Y = (ZONE[0] + (np.arange(NS) + .5) * RS).astype('f4'); L = [(p, hw) for c, hw, p in streets()]; av = [(-9.8, 180.), (12.3, 180.), (12.3, 640.), (-9.8, 640.)]
    fl = [c for c, _, _ in pads()] + [[(-72, c - 7.4), (-72, c + 7.4), (-100, c + 4.9), (-100, c - 4.9)] for c in (366, 483, 597)] + [av]; m = draw(fl, L); o = edt(~m, sampling=RS).astype('f4') < 3.2; k = edt(o, sampling=RS).astype('f4') - 3.2; ins = k > 0; del o; k = np.where(ins, -k, 0).astype('f4'); k = np.where(ins, k, edt(~ins, sampling=RS)).astype('f4'); k += .55 * nz(.35, 21) * .6 + .28 * nz(1.4, 22); n1, n4 = nz(.9, 1), nz(3.7, 2); on = sm(k, -.05, .5).astype('f4')
    rut = np.zeros((NS, NX), 'f4'); rough = np.zeros((NS, NX), 'f4'); yy, xx = np.where(k < .2); P = np.stack([X[xx], Y[yy]], 1)
    def lay(p, offs, hw, a, seed, reach):
        q = te.resample(p, .5)[0]; t = np.gradient(q, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; near = (P[:, 0] > q[:, 0].min() - reach) & (P[:, 0] < q[:, 0].max() + reach) & (P[:, 1] > q[:, 1].min() - reach) & (P[:, 1] < q[:, 1].max() + reach); idx = np.where(near)[0]
        if not len(idx) or len(q) < 4: return
        d, i = cKDTree(q).query(P[idx], distance_upper_bound=reach); ok = i < len(q); idx, i = idx[ok], i[ok]; e = P[idx] - q[i]; l = e[:, 0] * t[i, 1] - e[:, 1] * t[i, 0]; g = np.random.default_rng(seed); w = gaussian_filter(g.standard_normal(len(q) + 80), 16)[40:40 + len(q)]; w = w / (np.abs(w).max() + 1e-6)
        r = np.zeros(len(idx), 'f4')
        for j, (c, s_) in enumerate(offs): v = np.interp(np.arange(len(q)), np.arange(0, len(q) + 30, 30), g.uniform(.45, 1, len(range(0, len(q) + 30, 30)))); [np.maximum(r, s_ * v[i] * np.exp(-(np.abs(l - c - w[i] * .30 * (1 + .4 * j) - b) / .16) ** 3), out=r) for b in (-.77, .77)]
        rut[yy[idx], xx[idx]] = np.maximum(rut[yy[idx], xx[idx]], a * r)
    for n, (c, hw, p) in enumerate(streets()): lay(p, ((-1.7, 1.), (1.6, .95), (-1.25, .6), (.35, .5)) if c in ('residential',) else ((-1.9, 1.), (1.9, 1.), (-2.3, .7), (2.2, .75), (.1, .35)) if c == 'tertiary' else ((0., 1.), (.35, .7), (-.3, .5)), hw, 1. if c != 'unknown' else .7, 40 + n, hw + 1.5)
    lay(np.array([(1.25, 180.), (1.25, 332.)]), [(q * 3.46, 1.) for q in (-2, -1, 1, 2)] + [(q * 3.46 + .3, .7) for q in (-2, -1, 1, 2)], 11, 1., 9, 11.5)
    g = np.random.default_rng(5); C = [(a, b) for a, b in ((-236, 483), (-235, 253.5), (-176, 483), (-119, 483), (-119, 366), (-119, 249), (-236, 540), (-176, 597), (-236, 597), (-119, 597), (-60, 366), (-60, 483), (-176, 250))]
    for n, (a, b) in enumerate(C):                               # cars turning the corners
        for u, v in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            if g.random() < .7: f = np.linspace(0, PI / 2, 14); r = g.uniform(6, 8); q = np.c_[a + u * (r + 1.4) - u * r * np.sin(f), b + v * (r + 1.4) - v * r * np.cos(f)]; q = np.r_[[q[0] + (u * 7, 0)], q, [q[-1] + (0, v * 7)]] if True else q; lay(q, ((0., .8),), 3, .8, 300 + 9 * n + u + 2 * v, 1.6)
    pd = np.full((NS, NX), 9., 'f4'); wd = np.full((NS, NX), 9., 'f4'); D = [(p, hw) for p, hw, t in paths() if t == 'drive']; Wk = [(p, hw) for p, hw, t in paths() if t == 'walk']
    pd = np.minimum(edt(~draw([], D), sampling=RS), 9).astype('f4') + .3 * n1 + .1 * n4 if D else pd; wd = np.minimum(edt(~draw([], Wk), sampling=RS), 9).astype('f4') + .12 * n4 if Wk else wd; k0 = k; kk = k
    yy, xx = np.where((pd < .3) & (k0 > -.5)); P = np.stack([X[xx], Y[yy]], 1); rut2 = rut; [lay(p, ((-1.2, .8), (1.2, .7)) if hw > 2 else ((0, .9),), hw, .8, 500 + i, hw + .3) for i, (p, hw) in enumerate(D)]
    sol = solid(); f = np.minimum(edt(~sol, sampling=RS), 12).astype('f4'); clear = np.minimum(pd, wd)
    yard = .38 + .42 * nz(.11, 3) + .24 * nz(.42, 4) + .05 * n1 + .018 * n4; drift = .16 * np.exp(-(f / .5) ** 2) - .12 * np.exp(-((f - .9) / .5) ** 2) + .34 * np.exp(-((f - 1.5) / .55) ** 2) * sm(nz(.12, 6) + .3 * nz(.8, 7), -.1, .45); wide = sm(nz(.16, 5), -.3, .3); bk = np.exp(-(np.abs(kk - .85) / .95) ** 2.4); bank = bk * np.maximum(0, .42 + .40 * wide + .42 * nz(.33, 9) + .26 * nz(1.3, 10)) + bk * (np.abs(nz(2.6, 11)) * .30 + np.abs(nz(5.5, 12)) * .12 - .07)
    h = (.026 * n1 + .012 * n4 - .035 * rut + .016 * sm(rut, .03, .3) * (1 - sm(rut, .3, .8)) + .05 * sm(kk, -1.1, 0)) * (1 - on) + on * (yard + drift) + bank; del drift, yard, wide
    step = np.zeros((NS, NX), 'f4')
    for p in trails():                                            # one foot before the other
        q = te.resample(p, .1)[0]; t = np.gradient(q, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
        for j, i in enumerate(range(3, len(q) - 3, 4)):
            sg = (-1) ** j; x, y = q[i] + np.array([-t[i, 1], t[i, 0]]) * .13 * sg + g.normal(0, .05, 2); a, b = int((y - ZONE[0]) / RS), int((x - ZONE[2]) / RS)
            if 4 < a < NS - 5 and 4 < b < NX - 5: v, u = np.mgrid[-3:4, -3:4] * RS; r = np.hypot(u, v); step[a - 3:a + 4, b - 3:b + 4] = np.maximum(step[a - 3:a + 4, b - 3:b + 4], np.exp(-(r / .17) ** 2) * g.uniform(.75, 1.1))
        im = gaussian_filter(draw([], [(p[::6], .2)])[(sl := slice(max(0, int((p[:, 1].min() - ZONE[0]) / RS) - 9), int((p[:, 1].max() - ZONE[0]) / RS) + 9)), (sj := slice(max(0, int((p[:, 0].min() - ZONE[2]) / RS) - 9), int((p[:, 0].max() - ZONE[2]) / RS) + 9))].astype('f4'), 1.3); step[sl, sj] = np.maximum(step[sl, sj], .45 * im)
    h -= .20 * step * on
    for d, lo in ((pd, .05), (wd, .06)): c = sm(d, 0, .34) if d is wd else sm(d, 0, .5); low = lo + .025 * n1 + .012 * n4 - .035 * rut; e = sm(kk, -.3, .4); h = np.where(kk > -.6, h * c + low * (1 - c), h) + (.16 if d is wd else .26) * np.exp(-((d - .5) / .30) ** 2) * e * np.clip(1 + 2.2 * nz(1.2, 18), .2, 2) * (clear > .3)
    h = np.where(sol, -.45, h).astype('f4'); worn = np.maximum(1 - on, np.maximum(1 - sm(pd, -.1, .4), .75 * (1 - sm(wd, -.05, .3)))).astype('f4')
    dirt = np.clip(.62 * rut + .5 * (1 - on) * sm(nz(.5, 8) * 1.3 + .3 * n4, -.25, .5) + bk * sm(-kk + 1.1 + .6 * n4, 0, .9) * .6 + (1 - sm(pd, 0, .4)) * .35 * sm(n1, -.3, .4), 0, 1) * np.where(sol, 0, 1); worn = np.maximum(worn, .40 * step * on * (np.maximum(kk, 0) > 1)).astype('f4')
    return dict(h=h, rut=rut, worn=worn, dirt=dirt, k=kk, f=f, clear=clear, X=X, Y=Y)
@once
def joined():
    """Snow relief over the bare height, faded out where it has to meet the neighbours' sheets, and the smooth part the mesh carries."""
    m = maps(); X, Y = m['X'], m['Y']; e = np.minimum(np.minimum(X[None] - ZONE[2], ZONE[3] - X[None]), np.minimum(Y[:, None] - ZONE[0], ZONE[1] - Y[:, None])); x0, x1, y0, y1 = aspen.RECT; r = np.hypot(np.maximum(np.maximum(x0 - X[None], X[None] - x1), 0), np.maximum(np.maximum(y0 - Y[:, None], Y[:, None] - y1), 0)); e = np.minimum(e, r); r = np.hypot(np.maximum(AV[1] - X[None], 0), np.maximum(AV[0] - Y[:, None], 0)); return sm(e, 0, 5).astype('f4'), sm(r, 0, 4).astype('f4')
@once
def mesh_h(): return gaussian_filter(maps()['h'], .28 / RS)
def _px(A, x, y): v = map_coordinates(A, [(np.atleast_1d(np.asarray(y, float)) - ZONE[0]) / RS - .5, (np.atleast_1d(np.asarray(x, float)) - ZONE[2]) / RS - .5], order=1, mode='nearest'); return v if np.ndim(x) else float(v[0])
@once
def _edge():
    """Height of streetscape's sheet along my side of its rim."""
    s = np.arange(AV[0], ZONE[1] + .1, .25); x = np.arange(AV[1], ZONE[3] + .1, .25); a = sc.surface(*np.meshgrid(np.array([AV[1], AV[1] + .1]), s))[0][:, 0] + J.Z(s); b = sc.surface(*np.meshgrid(x, np.array([AV[0], AV[0] + .1])))[0][0] + float(J.Z(AV[0])); return s, a, x, b
def soil(x, y):
    """Finished snow surface at points (x, y), whoever made it."""
    x, y = np.broadcast_arrays(np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))); e, v = (_px(A, x, y) for A in joined()); z = te.H(y, x) + _px(mesh_h(), x, y); s, a, xx, b = _edge(); z = z * e + base()(np.stack([y, np.clip(x, -1400, 60)], -1)) * (1 - e); rim = np.where((y > AV[0]) & (x <= AV[1]), np.interp(y, s, a), np.where(x > AV[1], np.interp(x, xx, b), a[0])); z = z * v + rim * (1 - v)
    av = (y > AV[0]) & (x > AV[1]); z = np.where(av, J.Z(y) + .22, z); x0, x1, y0, y1 = aspen.RECT; ar = (x > x0) & (x < x1) & (y > y0) & (y < y1)
    if ar.any(): z[ar] = aspen.height(x[ar], y[ar])
    out = (y < ZONE[0]) | (y > ZONE[1]) | (x < ZONE[2]) | (x > ZONE[3]); z = np.where(out, te.H(y, x), z); return z if z.size > 1 else float(z[0])
def spill():
    """Lamp and window light painted on the snow, half a metre fine: no noise, no cost. Returned in units of the emission."""
    rs = .25; n, m = int((ZONE[1] - ZONE[0]) / rs), int((ZONE[3] - ZONE[2]) / rs); G = np.zeros((n, m), 'f4')
    def dab(x, y, h, e, nrm=None, reach=15.):
        i0, i1 = max(0, int((y - reach - ZONE[0]) / rs)), min(n, int((y + reach - ZONE[0]) / rs)); j0, j1 = max(0, int((x - reach - ZONE[2]) / rs)), min(m, int((x + reach - ZONE[2]) / rs))
        if i0 >= i1 or j0 >= j1: return
        dy, dx = (ZONE[0] + (np.arange(i0, i1) + .5) * rs - y)[:, None], (ZONE[2] + (np.arange(j0, j1) + .5) * rs - x)[None]; r2 = dx * dx + dy * dy; f = h * h / (r2 + h * h + .15) ** 2 if nrm is None else h * np.maximum(0, dx * nrm[0] + dy * nrm[1]) / (r2 + h * h + .3) ** 2; G[i0:i1, j0:j1] += (e * f * sm(np.sqrt(r2), reach, reach * .55)).astype('f4')
    for h in houses():
        for w, sd, u, z, ww, hh, b, _ in h.win:
            if b: p = h.wp(w, sd, u, .1); zz = max(1.5 if h.kind != 'shop' else 3.1, z + hh * .5 + .1); dab(*p, zz, 1.45 * b * ww * hh, h.nw(sd), 11. if h.kind != 'shop' else 13.)      # a long shop front has windows at one pitch: from its true height each would draw its own fan on the ploughed bank
        if h.door: w, sd, u = h.door; dab(*h.wp(w, sd, u, .9), 2.0, .75, None, 9.)
        if h.kind in ('garage',) and h.drive: w, sd, u, g = h.drive; dab(*h.wp(w, sd, u, .5), 2.2, .5, None, 9.)
        if h.lights:
            for w in h.wings:
                if w.lit is None or hasattr(w, 'dormer'): continue
                for a, b_ in edges(w):
                    a, b_ = h.w2(*a[:2]), h.w2(*b_[:2]); L = np.hypot(*(b_ - a))
                    for t in np.arange(1, L, 2.): dab(*(a + (b_ - a) * t / L), max(2., w.h - .5), .17, None, 7.)
    for (x, y), v in lampspots(): dab(x + v[0] * 2.2, y + v[1] * 2.2, 7., 15., None, 26.)
    return G
@once
def lampspots():
    """Street lamps: terrain.py's positions, so their pools agree with those further off. ((x, y), unit vector to the road)"""
    out = []; x0, x1, y0, y1 = aspen.RECT
    for s, d, *_ in te.lamps():
        if not (ZONE[0] < s < ZONE[1] and ZONE[2] < d < ZONE[3]) or (x0 < d < x1 and y0 < s < y1) or hit([(d, s)])[0]: continue
        r, n = nearest((d, s))
        if r < 14: v = (n - (d, s)) / (r + 1e-6); out.append(((float(d), float(s)), v))
    return out

# ---- ground -----------------------------------------------------------------------------------------------------------
def groundmat():
    def f(N):
        import functools as ft; m = maps(); mul, add = (lambda *a: ft.reduce(lambda p, q: N.m('MULTIPLY', p, q), a)), (lambda *a: ft.reduce(lambda p, q: N.m('ADD', p, q), a)); fine = np.clip((m['h'] - mesh_h()) / .24 + .5, 0, 1); fine = np.where(solid(), .5, fine); I = te.picture('oldtown_a', np.stack([np.maximum(m['worn'] * .55, 0) + .45 * m['rut'], m['dirt'], fine], -1).astype('f4')); I2 = te.picture('oldtown_b', np.sqrt(np.clip(spill() / 4., 0, 1))[..., None].repeat(3, 2))
        g = N.n('NewGeometry').outputs['Position']; p = N.n('SeparateXYZ', Vector=g); uv = N.n('CombineXYZ', X=N.n('MapRange', {'clamp': False}, i0=p.outputs[0], i1=ZONE[2], i2=ZONE[3]).outputs[0], Y=N.n('MapRange', {'clamp': False}, i0=p.outputs[1], i1=ZONE[0], i2=ZONE[1]).outputs[0]); t = N.n('SeparateColor', i0=N.n('TexImage', {'image': I, 'extension': 'EXTEND', 'interpolation': 'Cubic'}, Vector=uv).outputs[0]).outputs; s = N.n('SeparateColor', i0=N.n('TexImage', {'image': I2, 'extension': 'EXTEND'}, Vector=uv).outputs[0]).outputs[0]
        pack, dirt, ht = N.step(t[0], .12, .42), t[1], t[2]; wear = N.step(t[0], .60, .98); n, nf = N.noise(1.7, 6, .66, g), N.noise(12, 5, .65, g); c, r, b = scan(N, 'snow_02', 1.1, .6, .03); b1 = N.n('Bump', Strength=1., Distance=.24, Height=ht, Normal=b); b2 = N.n('Bump', Strength=.5, Distance=.05, Height=N.noise(5, 5, .6, g), Normal=b1); b3 = N.n('Bump', Strength=.45, Distance=.25, Height=N.noise(1.1, 3, .5, N.n('Mapping', Vector=g, Rotation=(0, 0, .5), Scale=(.7, 2.6, 1.)).outputs[0]), Normal=b2).outputs[0]
        tone = N.mix(N.step(N.noise(.07, 4, .6, g), .3, .7), (.74, .80, .91, 1), (.885, .92, .98, 1)); white = principled(N, Base_Color=N.mix(.80, c, tone), Roughness=.6, Normal=b3, Sheen_Weight=.1, Specular_IOR_Level=.35)
        grit = N.step(add(mul(n, .55), mul(nf, .45)), .36, .64); road = N.mix(N.step(n, .3, .7), (.36, .385, .43, 1), (.60, .635, .70, 1)); sub = lambda a, q: N.m('MAXIMUM', N.m('SUBTRACT', a, q), 0.); to = N.m('SQRT', add(N.m('POWER', sub(AV[1], p.outputs[0]), 2.), N.m('POWER', sub(AV[0], p.outputs[1]), 2.))); lin = N.step(to, 75., 4.)
        road = N.mix(mul(lin, .92), road, N.mix(N.step(n, .3, .7), (.70, .735, .80, 1), (.82, .855, .93, 1)))      # paler towards Lincoln, to meet the snow of streetscape.py
        road = N.mix(mul(dirt, grit, N.m('SUBTRACT', .9, mul(lin, .35))), road, (.20, .185, .175, 1)); road = N.mix(mul(N.step(add(wear, mul(N.m('SUBTRACT', n, .5), .75), mul(N.m('SUBTRACT', nf, .5), .4)), .50, 1.05), N.m('SUBTRACT', .78, mul(lin, .38))), road, (.075, .075, .08, 1)); hard = principled(N, Base_Color=road, Roughness=N.m('SUBTRACT', .55, mul(wear, .26)), Normal=b2.outputs[0], Specular_IOR_Level=.5)
        k = N.m('MAXIMUM', pack, mul(dirt, .55, grit)); base_ = N.mix(k, tone, road); em = N.n('Emission', Color=N.mix(1., base_, (*WARM, 1), 'MULTIPLY'), Strength=mul(s, s, 4.)); N.out(te.cheap(N, te.haze(N, N.n('AddShader', i0=N.n('MixShader', i0=k, i1=white, i2=hard), i1=em))))
    return te.nosample(mat('oldtown_ground', f))
def ground(col, near=None):
    """Tiles of 12 m with a skirt under each kept edge, finer the closer the camera comes; near = (x, y, radius) builds only a part."""
    V, F, n = [], [], 0; x0, x1, y0, y1 = aspen.RECT; sol = solid()
    for a in np.arange(ZONE[0], ZONE[1] - 1, 12.):
        for c in np.arange(ZONE[2], ZONE[3] - 1, 12.):
            b, d = min(a + 12, ZONE[1]), min(c + 12, ZONE[3]); m = ((c + d) / 2, (a + b) / 2)
            if near and math.hypot(m[0] - near[0], m[1] - near[1]) > near[2]: continue
            D = min(seen(*m), seen(c, a), seen(d, b)); st = .4 if D < 62 else .6 if D < 105 else 1. if D < 190 else 2. if D < 500 else 3.
            xs, ys = np.linspace(c, d, round((d - c) / st) + 1), np.linspace(a, b, round((b - a) / st) + 1); cut = lambda v, *k: np.unique(np.r_[v, [e for e in k if v[0] < e < v[-1]]]); xs, ys = cut(xs, x0, x1, AV[1]), cut(ys, y0, y1, AV[0]); X, Y = np.meshgrid(xs, ys); Z = soil(X, Y); mx, my = (X[1:, 1:] + X[:-1, :-1]) / 2, (Y[1:, 1:] + Y[:-1, :-1]) / 2; keep = ~((mx > x0) & (mx < x1) & (my > y0) & (my < y1)) & ~((my > AV[0]) & (mx > AV[1]))
            pi = lambda y, x: sol[((y - ZONE[0]) / RS).astype(int).clip(0, NS - 1), ((x - ZONE[2]) / RS).astype(int).clip(0, NX - 1)]; s_ = pi(Y, X); keep &= ~(s_[1:, 1:] & s_[:-1, :-1] & s_[1:, :-1] & s_[:-1, 1:] & pi(my, mx))
            if not keep.any(): continue
            i = np.arange(X.size).reshape(X.shape); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1)[keep]; v = np.stack([X, Y, Z], -1).reshape(-1, 3); V.append(v); F.append(q + n); n += X.size
            for r, kp in ((i[0], keep[0]), (i[:, -1], keep[:, -1]), (i[-1, ::-1], keep[-1, ::-1]), (i[::-1, 0], keep[::-1, 0])): L = len(r); j = np.flatnonzero(kp); V.append(np.r_[v[r], v[r] - (0, 0, .35)]); F.append(np.stack([j, j + L, j + L + 1, j + 1], -1) + n); n += 2 * L
    return te.mesh(col, 'oldtown_ground', np.concatenate(V), [np.concatenate(F)], [groundmat()], smooth=True)
def carve(col):
    """Takes terrain.py's coarse ground, lamps, cars and yard trees out of the zone."""
    s0, s1, d0, d1 = ZONE; e = .05; x0, x1, y0, y1 = aspen.RECT
    for o in col.all_objects:
        if o.type != 'MESH': continue
        me = o.data; n = len(me.vertices); v = np.empty(n * 3, 'f'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); I = lambda x, y, m=0.: (x > d0 + m) & (x < d1 - m) & (y > s0 + m) & (y < s1 - m); A = lambda x, y: (x > x0 - e) & (x < x1 + e) & (y > y0 - e) & (y < y1 + e)
        if o.name.startswith('ground_town'): k = I(v[:, 0], v[:, 1], e) & ~A(v[:, 0], v[:, 1]) & ~((v[:, 1] > AV[0]) & (v[:, 0] > AV[1])); v[k, 2] -= 2.5
        elif o.name.startswith('townhouses'): q = v.reshape(-1, 4, 3); m = q.mean(1); k = I(m[:, 0], m[:, 1], 1.) & ~((m[:, 1] > 366) & (m[:, 0] > -14)); q[k] = (0, 0, -900)
        elif o.name.startswith('yard_'): k = I(v[:, 0], v[:, 1], -4.); v[k, 2] -= 900
        else: continue
        me.vertices.foreach_set('co', v.ravel()); me.update()

# ---- materials of the houses --------------------------------------------------------------------------------------------
def skins():
    """Outer walls: colour from the attribute c, pattern from the uv (metres along and up the wall)."""
    def make(kind):
        def f(N):
            uv = N.n('UVMap').outputs[0]; s = N.n('SeparateXYZ', Vector=uv); u, v = s.outputs[0], s.outputs[1]; g = N.n('NewGeometry').outputs['Position']; c = N.attr('c').outputs['Color']; mul = lambda a, b: N.m('MULTIPLY', a, b); wear = N.noise(1.3, 6, .65, g); c = N.mix(.75, c, N.n('CombineColor', i0=N.n('MapRange', i0=wear, i1=.3, i2=.7, i3=.62, i4=1.2).outputs[0], i1=N.n('MapRange', i0=wear, i1=.3, i2=.7, i3=.62, i4=1.2).outputs[0], i2=N.n('MapRange', i0=wear, i1=.3, i2=.7, i3=.64, i4=1.18).outputs[0]).outputs[0], 'MULTIPLY'); near = N.step(N.n('CameraData').outputs['View Distance'], 170, 70); rough = .8
            if kind == 'clap': h = N.m('FRACT', mul(v, 1 / .15)); ln = N.step(h, .80, .97)
            elif kind == 'batten': a = N.m('ABSOLUTE', N.m('SUBTRACT', N.m('FRACT', mul(u, 1 / .4)), .5)); h = N.step(a, .10, .06); ln = mul(N.step(a, .06, .09), N.step(a, .17, .10))
            elif kind == 'log': a = N.m('SUBTRACT', N.m('FRACT', mul(v, 1 / .28)), .5); h = N.m('SQRT', N.m('SUBTRACT', .26, mul(a, a))); ln = N.step(N.m('ABSOLUTE', a), .40, .48)
            elif kind == 'stucco': h = N.noise(9, 4, .6, g); ln = 0.
            else:
                br = N.n('TexBrick', {'offset': .5}, Vector=uv, Color1=(1, 1, 1, 1), Color2=(.55, .55, .55, 1), Mortar=(0, 0, 0, 1), Scale=1., Mortar_Size=.012 if kind == 'brick' else .008, Brick_Width=.23 if kind == 'brick' else .16, Row_Height=.078 if kind == 'brick' else .18); b = N.n('SeparateColor', i0=br.outputs[0]).outputs[0]; h = b; ln = N.m('SUBTRACT', 1, N.step(b, .0, .4)); c = N.mix(.5, c, N.mix(1., c, br.outputs[0], 'MULTIPLY'))
            c = N.mix(mul(near, mul(ln, .55)), c, (.012, .012, .014, 1)) if ln != 0. or kind != 'stucco' else c; c = N.mix(N.m('MULTIPLY', N.step(N.m('ADD', v, mul(wear, .9)), .95, .45), .75), c, (*SNOWC, 1)); b_ = principled(N, Base_Color=c, Roughness=rough, Specular_IOR_Level=.3, Normal=N.n('Bump', Strength=mul(near, .6), Distance=.02, Height=h).outputs[0]); N.out(te.haze(N, b_))
        return lambda: mat('ot_' + kind, f)
    return {k: make(k) for k in ('clap', 'batten', 'log', 'stucco', 'brick', 'shake')}
def tinted(key, rough=.6, metal=0., spec=.4):
    return mat(key, lambda N: N.out(te.haze(N, principled(N, Base_Color=N.attr('c').outputs['Color'], Roughness=rough, Metallic=metal, Specular_IOR_Level=spec))))
def metalroof():
    def f(N): uv = N.n('UVMap').outputs[0]; s = N.n('SeparateXYZ', Vector=uv); a = N.m('ABSOLUTE', N.m('SUBTRACT', N.m('FRACT', N.m('MULTIPLY', s.outputs[0], 1 / .42)), .5)); r = N.step(a, .42, .47); c = N.attr('c').outputs['Color']; fr = N.step(N.noise(1., 3, .5, N.n('Mapping', Vector=uv, Scale=(1.6, .35, 1.)).outputs[0]), .30, .75); N.out(te.haze(N, principled(N, Base_Color=N.mix(N.m('MULTIPLY', fr, .45), c, (.42, .47, .55, 1)), Roughness=.42, Metallic=.3, Normal=N.n('Bump', Strength=.5, Distance=.02, Height=r).outputs[0])))
    return mat('ot_metal', f)
def panes():
    """A lit room seen through a window: curtains, blind, a lamp somewhere, furniture below; dark ones mirror the dusk. w = (character, strength, blind)."""
    def f(N):
        uv = N.n('SeparateXYZ', Vector=N.n('UVMap').outputs[0]); u, v = uv.outputs[0], uv.outputs[1]; w = N.n('SeparateColor', i0=N.attr('w').outputs['Color']).outputs; r, e, bl = w; mul = lambda *a: functools.reduce(lambda p, q: N.m('MULTIPLY', p, q), a); sub, add = (lambda a, b: N.m('SUBTRACT', a, b)), (lambda a, b: N.m('ADD', a, b)); g = N.n('NewGeometry').outputs['Position']; frac = lambda k, o: N.m('FRACT', add(mul(r, k), o))
        side = N.m('ABSOLUTE', sub(u, .5)); cur = N.step(side, add(.24, mul(frac(7.3, .1), .26)), add(.29, mul(frac(7.3, .1), .26))); fold = add(.6, mul(N.m('SINE', mul(u, 60.)), .25)); shade = N.m('GREATER_THAN', v, sub(1.02, mul(frac(3.7, bl), .75))); room = N.n('MapRange', i0=N.noise(2.3, 3, .6, g), i1=.3, i2=.7, i3=.30, i4=1.2).outputs[0]
        d = N.m('SQRT', add(N.m('POWER', mul(sub(u, add(.2, mul(frac(11.1, .2), .6))), 1.3), 2.), N.m('POWER', sub(v, .42), 2.))); lamp = mul(N.step(d, .30, .02), 2.2, N.m('GREATER_THAN', frac(5.1, bl), .45)); low = N.n('MapRange', i0=v, i1=.02, i2=.45, i3=.35, i4=1.).outputs[0]; lum = mul(add(room, lamp), low); lum = N.m('ADD', mul(lum, sub(1, cur)), mul(cur, fold, .42)); lum = N.m('ADD', mul(lum, sub(1, shade)), mul(shade, .62))
        bar = lambda x, p, h: N.step(N.m('ABSOLUTE', sub(x, p)), h * 1.7, h); fr = N.m('MAXIMUM', bar(v, .52, .022), mul(bar(u, .5, .022), N.m('GREATER_THAN', frac(2.9, 0.), .3))); fr = N.m('MAXIMUM', fr, N.m('MAXIMUM', N.step(side, .455, .475), N.step(N.m('ABSOLUTE', sub(v, .5)), .46, .478)))
        c = N.mix(frac(4.3, .4), (1, .47, .15, 1), (1, .66, .34, 1)); c = N.mix(mul(cur, .5), c, (1, .36, .12, 1)); c = N.mix(N.m('GREATER_THAN', frac(9.7, bl), .93), c, (.45, .62, 1, 1)); em = N.n('Emission', Color=c, Strength=mul(lum, e, 2.3)); dark = principled(N, Base_Color=(.012, .016, .024, 1), Roughness=.08, Specular_IOR_Level=.7); frame = principled(N, Base_Color=N.attr('c').outputs['Color'], Roughness=.5); N.out(te.haze(N, N.n('MixShader', i0=fr, i1=N.n('AddShader', i0=dark, i1=em), i2=frame)))
    return te.nosample(mat('ot_panes', f))
def roofsnowmat():
    def f(N):
        g = N.n('NewGeometry').outputs['Position']; near = N.step(N.n('CameraData').outputs['View Distance'], 160, 40); b1 = N.n('Bump', Strength=N.m('MULTIPLY', near, .6), Distance=.05, Height=N.noise(7, 5, .6, g)); b2 = N.n('Bump', Strength=.7, Distance=.25, Height=N.noise(1.1, 4, .55, g), Normal=b1); c = N.mix(N.step(N.noise(.35, 4, .6, g), .3, .7), (.80, .855, .945, 1), (.885, .92, .98, 1)); e = N.attr('lit').outputs['Fac']; t = N.mix(N.step(N.noise(1.7, 1, .5, g), .35, .65), (1, .50, .20, 1), (1, .62, .30, 1)); N.out(te.haze(N, N.n('AddShader', i0=principled(N, Base_Color=c, Roughness=.6, Specular_IOR_Level=.35, Sheen_Weight=.12, Normal=b2.outputs[0]), i1=N.n('Emission', Color=t, Strength=e))))
    return te.nosample(mat('ot_snow', f))
def bulbmat(): return te.nosample(mat('ot_bulb', lambda N: N.out(N.n('Emission', Color=N.attr('c').outputs['Color'], Strength=24.))))
def icemat(): return mat('ot_ice', lambda N: N.out(principled(N, Base_Color=(.62, .74, .86, 1), Roughness=.12, Specular_IOR_Level=.8)))

# ---- building ---------------------------------------------------------------------------------------------------------
class Bag:
    """Collects quads of all houses by material; one mesh each at the end. A quad's corners run anticlockwise seen from outside."""
    def __init__(s): s.q = {}; s.g = []; s.h = None; s.n = 0
    def quad(s, m, p, c=(1, 1, 1), uv=None, w=(0, 0, 0)): s.q.setdefault(m, ([], [], [], [])); a = s.q[m]; a[0].append((s.h, p)); a[1].append(c); a[2].append(uv or ((0, 0), (1, 0), (1, 1), (0, 1))); a[3].append(w)
    def box(s, m, x0, x1, y0, y1, z0, z1, c, bottom=False):
        f = [((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)), ((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)), ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)), ((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)), ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
        if bottom: f.append(((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)))
        for q in f: a, b = np.array(q[1]) - q[0], np.array(q[3]) - q[0]; L, H = float(np.linalg.norm(a)), float(np.linalg.norm(b)); s.quad(m, q, c, ((0, 0), (L, 0), (L, H), (0, H)))
    def sheet(s, V, F, lit): s.g.append((V, F + s.n, lit)); s.n += len(V)
    def flush(s, col, mats):
        for m, (P, C, U, Wd) in s.q.items():
            H = [h for h, _ in P]; p = np.array([q for _, q in P], float); z = np.array([h.g if h else 0 for h in H])[:, None]; A = np.array([(*h.P, *h.X, *h.Y) if h else (0, 0, 1, 0, 0, 1) for h in H]); v = np.stack([A[:, None, 0] + p[..., 0] * A[:, None, 2] + p[..., 1] * A[:, None, 4], A[:, None, 1] + p[..., 0] * A[:, None, 3] + p[..., 1] * A[:, None, 5], p[..., 2] + z], -1).reshape(-1, 3); n = len(P); at = dict(c=np.repeat(np.array(C, float), 4, 0)); at.update(dict(w=np.repeat(np.array(Wd, float), 4, 0)) if m == 'panes' else {})
            te.mesh(col, 'ot_' + m, v, [np.arange(4 * n).reshape(-1, 4)], [mats[m]()], attrs=at, uv=np.array(U, float).reshape(-1, 2))
        if s.g: te.mesh(col, 'ot_roofsnow', np.concatenate([a for a, _, _ in s.g]), [np.concatenate([b for _, b, _ in s.g])], [roofsnowmat()], attrs=dict(lit=np.concatenate([c for _, _, c in s.g])), smooth=True)
def edges(w):
    """Roof edges that carry lights: eaves and rakes, as pairs of points in the house frame."""
    x0, x1, y0, y1 = w.e; u = lambda x, y: float(w.under(np.float64(x), np.float64(y))); P = lambda x, y: (x, y, u(x, y)); out = []
    if w.t == 'flat': return [((x0, y0, w.h + .5), (x1, y0, w.h + .5)), ((x1, y0, w.h + .5), (x1, y1, w.h + .5)), ((x1, y1, w.h + .5), (x0, y1, w.h + .5)), ((x0, y1, w.h + .5), (x0, y0, w.h + .5))]
    cx, cy = (w.r[0] + w.r[1]) / 2, (w.r[2] + w.r[3]) / 2
    for sd, a, b, m in (('N', (x0, y0), (x1, y0), (cx, y0)), ('S', (x1, y1), (x0, y1), (cx, y1)), ('W', (x0, y1), (x0, y0), (x0, cy)), ('E', (x1, y0), (x1, y1), (x1, cy))):
        if sd == w.att or w.t == 'shed' and sd == OPP[w.low]: continue
        if w.t == 'gable' and (sd in 'NS') == (w.ax == 'y'): out += [(P(*a), P(*m)), (P(*m), P(*b))]
        else: out.append((P(*a), P(*b)))
    return out
def pnv(x, y, f, k): return sc.pn(x, y, f, k)
def snowtop(h, w, x, y, plain_=False):
    """Top of the snow on a wing at (x, y) in the house frame; -99 where the wing has no roof."""
    x0, x1, y0, y1 = w.e; lip = .07; px, py = np.clip(x, x0, x1), np.clip(y, y0, y1); X0, X1, Y0, Y1 = x0 - lip, x1 + lip, y0 - lip, y1 + lip; dW, dE, dN, dS = x - X0, X1 - x, y - Y0, Y1 - y; ok = (dW > -.001) & (dE > -.001) & (dN > -.001) & (dS > -.001); big = 9.; e = np.minimum(np.minimum(dW if w.att != 'W' else big, dE if w.att != 'E' else big), np.minimum(dN if w.att != 'N' else big, dS if w.att != 'S' else big)); o = h.i * 3.7
    nn = pnv(x + o, y, .33, 3) * .42 + pnv(x, y + o, 1.1, 4) * .17
    if w.t == 'flat': r = np.clip(e / .22, 0, 1); pf = np.sqrt(np.maximum(0, 1 - (1 - r) ** 2)); cap = .5 + .17 * pf * (1 + nn); inn = .34 * (1 + .9 * nn) + .30 * np.exp(-np.maximum(e - .3, 0) / .8); return np.where(ok, w.h + cap * (1 - sm(e, .33, .46)) + np.minimum(cap, inn) * sm(e, .33, .46), -99.)
    z = w.under(px, py, .20) + w.th; k = math.sqrt(1 + w.p ** 2); r = np.clip(e / .32, 0, 1); pf = np.sqrt(np.maximum(0, 1 - (1 - r) ** 2)); T = w.T * k * (.92 + nn)
    if w.t == 'gable': half = (x1 - x0) / 2 if w.ax == 'y' else (y1 - y0) / 2; c = (x - (x0 + x1) / 2) if w.ax == 'y' else (y - (y0 + y1) / 2); f = 1 - np.abs(c) / half; T = T * (1 - .22 * np.exp(-(np.abs(c) / .7) ** 2)); T = T * (1.06 - .16 * f)
    if w.slid: sg, cut, sd = w.slid; al = y if w.ax == 'y' else x; g = f - cut - .22 * pnv(al, 0 * al + sd, .45, 8) - .10 * pnv(al, 0 * al + sd, 1.6, 9); T = np.where(c * sg > 0, T * sm(g, 0, .05) - .16 * (1 - sm(g, 0, .05)), T)
    return np.where(ok, z + T * pf - (1 - r) * (.05 + .10 * np.maximum(0, pnv(x + o, y, 1.1, 6) + .1)), -99.)
def roof(B, h, w):
    """Slab, fascia, soffit and the snow of one wing."""
    x0, x1, y0, y1 = w.e; cx, cy = (w.r[0] + w.r[1]) / 2, (w.r[2] + w.r[3]) / 2; u = lambda x, y: float(w.under(np.float64(x), np.float64(y))); th = w.th; Lx, Ly = x1 - x0, y1 - y0
    if w.t == 'flat':
        [B.box('trim', *b, w.h + .30, w.h + .5, h.trim, True) for b in ((x0 - .06, x1 + .06, y0 - .06, y0 + .30), (x0 - .06, x1 + .06, y1 - .30, y1 + .06), (x0 - .06, x0 + .30, y0 + .301, y1 - .301), (x1 - .30, x1 + .06, y0 + .301, y1 - .301))]; pl = []
    elif w.t == 'gable': pl = [[(x0, y1), (x0, y0), (cx, y0), (cx, y1)], [(x1, y0), (x1, y1), (cx, y1), (cx, y0)]] if w.ax == 'y' else [[(x0, y0), (x1, y0), (x1, cy), (x0, cy)], [(x1, y1), (x0, y1), (x0, cy), (x1, cy)]]
    elif w.t == 'shed': pl = [dict(E=[(x1, y0), (x1, y1), (x0, y1), (x0, y0)], W=[(x0, y1), (x0, y0), (x1, y0), (x1, y1)], N=[(x0, y0), (x1, y0), (x1, y1), (x0, y1)], S=[(x1, y1), (x0, y1), (x0, y0), (x1, y0)])[w.low]]
    elif Lx <= Ly: a, b = y0 + Lx / 2, y1 - Lx / 2; pl = [[(x0, y1), (x0, y0), (cx, a), (cx, b)], [(x1, y0), (x1, y1), (cx, b), (cx, a)], [(x0, y0), (x1, y0), (cx, a), (cx, a)], [(x1, y1), (x0, y1), (cx, b), (cx, b)]]
    else: a, b = x0 + Ly / 2, x1 - Ly / 2; pl = [[(x0, y0), (x1, y0), (b, cy), (a, cy)], [(x1, y1), (x0, y1), (a, cy), (b, cy)], [(x0, y1), (x0, y0), (a, cy), (a, cy)], [(x1, y0), (x1, y1), (b, cy), (b, cy)]]
    soff = tuple(.55 * c for c in h.trim) if h.trim[0] > .4 else h.trim
    for q in pl:
        P = [(*p, u(*p)) for p in q]; L = math.dist(q[0], q[1]); H = math.dist(P[1], P[2]); B.quad('metal', [(x, y, z + th) for x, y, z in P], w.metal, ((0, 0), (L, 0), (L, H), (0, H))); B.quad('soffit', P[::-1], soff)
    if pl and h.lod < 2 or w.t != 'flat':
        for a, b in edges(w):                                                 # boards along the edges, 3 cm proud of the slab
            v = np.array(b) - a; n = np.array([v[1], -v[0], 0]) / (math.hypot(v[0], v[1]) + 1e-9) * .03; a, b = np.array(a) + n, np.array(b) + n; dn, up = np.array([0, 0, -.07]), np.array([0, 0, th + .01]); B.quad('trim', (a + dn, b + dn, b + up, a + up), h.trim); B.quad('trim', (a + up, b + up, b + up - n * 2.4, a + up - n * 2.4), h.trim); B.quad('trim', (b + dn, a + dn, a + dn - n * 1.6, b + dn - n * 1.6), h.trim)
    st = (.26, .42, .8)[h.lod] if h.D < 260 else 1.3; ed = np.array([0, .03, .09, .18, .30]) if h.lod < 2 else np.array([0, .06, .28]); ed = np.r_[ed, .34, .46] if w.t == 'flat' else ed; lip = .07
    ax = lambda a, b, la, lb, m: np.unique(np.round(np.r_[a - lip + ed if la else a, np.linspace(a + .34, b - .34, max(3, int((b - a) / st))), b + lip - ed if lb else b, m], 4)); X = ax(x0, x1, w.att != 'W', w.att != 'E', cx if w.t in ('hip',) or w.ax == 'y' else x0 + .36); Y = ax(y0, y1, w.att != 'N', w.att != 'S', cy if w.t in ('hip',) or w.ax == 'x' else y0 + .36); x, y = np.meshgrid(X, Y, indexing='ij'); z = snowtop(h, w, x, y); z0 = z.copy(); bury = np.zeros(z.shape, bool)
    for j, o in enumerate(h.wings):
        if o is w: continue
        a, b, c, d = o.e
        if a > X[-1] or b < X[0] or c > Y[-1] or d < Y[0]: continue
        s = snowtop(h, o, x, y); un = np.where(s > -90, o.under(x, y), 99.); ins = o.has(x, y, .12) & (o.z - .1 < z0) if o.walls else np.zeros(z.shape, bool); bury |= (ins & (z0 < s)) | ((un < z0) & (z0 < s - .02))
        k = .28; m = (s > -90) & (np.abs(s - z0) < k); z = np.where(m, np.maximum(z, np.maximum(z0, s) + (k - np.abs(s - z0)) ** 2 / (4 * k) - .004 * (j + 1)), z)
    i = np.arange(x.size).reshape(x.shape); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1); keep = ~(bury[:-1, :-1] & bury[1:, :-1] & bury[1:, 1:] & bury[:-1, 1:]); q = q[keep]
    if not len(q): return
    lit = np.zeros(x.shape)
    if w.lit: dd = [d for sd, d in (('W', x - x0), ('E', x1 - x), ('N', y - y0), ('S', y1 - y)) if sd != w.att]; lit = .20 * np.exp(-np.maximum(np.minimum.reduce(dd), 0) / .22)
    us, inv = np.unique(q, return_inverse=True); V = np.stack([x, y, z], -1).reshape(-1, 3)[us]; Wd = np.c_[h.P[0] + V[:, 0] * h.X[0] + V[:, 1] * h.Y[0], h.P[1] + V[:, 0] * h.X[1] + V[:, 1] * h.Y[1], V[:, 2] + h.g]; B.sheet(Wd, inv.reshape(-1, 4), lit.ravel()[us])
def walls(B, h, w):
    base_ = h.low - h.g if w.z == 0 else w.z
    for sd in 'EWNS':
        if sd == w.att: continue
        (ax, ay), (dx, dy), L = h.wallrun(w, sd); P = lambda u, z: (ax + dx * u, ay + dy * u, z); z1 = w.h + (.32 if w.t == 'flat' else 0); top = lambda u: float(w.under(np.float64(ax + dx * u), np.float64(ay + dy * u))) if w.t != 'flat' else z1; us = [0, L / 2, L] if w.t == 'gable' and (sd in 'NS') == (w.ax == 'y') else [0, L]
        for a, b in zip(us, us[1:]): ta, tb = top(a + 1e-6), top(b - 1e-6); B.quad(h.skin, (P(a, base_), P(b, base_), P(b, tb), P(a, ta)), h.wall, ((a, base_ - h.floor), (b, base_ - h.floor), (b, tb - h.floor), (a, ta - h.floor)))
        n = NRM[sd]; O = lambda u, z, o: (ax + dx * u + n[0] * o, ay + dy * u + n[1] * o, z)
        if h.lod < 2 and w.z == 0 and h.skin != 'log':                         # corner boards and the plinth
            for a, b in ((-.02, .14), (L - .14, L + .02)): B.quad('trim', (O(a, base_, .022), O(b, base_, .022), O(b, w.h - .01, .022), O(a, w.h - .01, .022)), h.trim)
            B.quad('trim', (O(0, base_, .03), O(L, base_, .03), O(L, h.floor - .06, .03), O(0, h.floor - .06, .03)), (.20, .19, .18))
def opening(B, h, w, sd, u, z, ww, hh, b, ch):
    (ax, ay), (dx, dy), L = h.wallrun(w, sd); n = NRM[sd]; O = lambda a, c, o: (ax + dx * a + n[0] * o, ay + dy * a + n[1] * o, c); u0, u1, z1 = u - ww / 2, u + ww / 2, z + hh; f = .11; t = h.trim; B.quad('panes', (O(u0, z, .012), O(u1, z, .012), O(u1, z1, .012), O(u0, z1, .012)), t, None, (ch[0], b, ch[1]))
    if h.lod > 1: B.quad('trim', (O(u0 - f, z - f, .006), O(u1 + f, z - f, .006), O(u1 + f, z1 + f, .006), O(u0 - f, z1 + f, .006)), t); return
    o = .065; I = [(u0, z), (u1, z), (u1, z1), (u0, z1)]; E = [(u0 - f, z - f), (u1 + f, z - f), (u1 + f, z1 + f * 1.2), (u0 - f, z1 + f * 1.2)]
    for j in range(4): a, c, d, e = E[j], E[(j + 1) % 4], I[(j + 1) % 4], I[j]; B.quad('trim', (O(*a, o), O(*c, o), O(*d, o), O(*e, o)), t); B.quad('trim', (O(*e, o), O(*d, o), O(*d, .012), O(*e, .012)), t); B.quad('trim', (O(*c, o), O(*a, o), O(*a, 0), O(*c, 0)), t)
    if h.lod == 0: a, c = u0 - f, u1 + f; p = z - f + .005; [B.quad('sill', q, SNOWC) for q in ((O(a, p, .15), O(c, p, .15), O(c, p + .08, .12), O(a, p + .08, .12)), (O(a, p + .08, .12), O(c, p + .08, .12), O(c, p + .15, .02), O(a, p + .15, .02)))]
def house(B, h):
    R = random.Random(h.i * 31 + 7); B.h = h; h.chim = []
    for w in h.wings:
        roof(B, h, w)
        if w.walls: walls(B, h, w)
    for v in h.win: opening(B, h, *v)
    for v in h.feat:
        w, sd, u = v[1:4]; (ax, ay), (dx, dy), L = h.wallrun(w, sd); n = NRM[sd]; O = lambda a, c, o: (ax + dx * a + n[0] * o, ay + dy * a + n[1] * o, c); fl = h.floor if h.kind not in ('garage', 'shed') else .02
        def slab(a, b, z0, z1, o, c, m='trim', uv=None): B.quad(m, (O(a, z0, o), O(b, z0, o), O(b, z1, o), O(a, z1, o)), c, uv); [B.quad('trim', q, c) for q in ((O(b, z0, o), O(b, z0, 0), O(b, z1, 0), O(b, z1, o)), (O(a, z0, 0), O(a, z0, o), O(a, z1, o), O(a, z1, 0)), (O(a, z1, o), O(b, z1, o), O(b, z1, 0), O(a, z1, 0)))]
        if v[0] == 'door': slab(u - .62, u + .62, fl, fl + 2.24, .05, h.trim); slab(u - .47, u + .47, fl, fl + 2.08, .075, v[4]); h.kind != 'shed' and B.quad('panes', (O(u - .28, fl + 1.2, .082), O(u + .28, fl + 1.2, .082), O(u + .28, fl + 1.9, .082), O(u - .28, fl + 1.9, .082)), v[4], None, (.3, .9, .9)); h.kind != 'shed' and B.box('lampg', *sorted((O(u + .85, 0, .1)[0] - .06, O(u + .85, 0, .1)[0] + .06)), *sorted((O(u + .85, 0, .1)[1] - .06, O(u + .85, 0, .1)[1] + .06)), fl + 1.75, fl + 1.98, (1, .62, .3))
        else:
            g = v[4]; c = h.trim if R.random() < .6 else tuple(.7 * e for e in h.wall); slab(u - g / 2 - .14, u + g / 2 + .14, -.6, 2.32, .05, h.trim); B.quad('gdoor', (O(u - g / 2, -.5, .056), O(u + g / 2, -.5, .056), O(u + g / 2, 2.15, .056), O(u - g / 2, 2.15, .056)), c, ((0, 0), (round(g / .62), 0), (round(g / .62), 4.2), (0, 4.2))); [B.box('lampg', O(a, 0, .1)[0] - .06, O(a, 0, .1)[0] + .06, O(a, 0, .1)[1] - .06, O(a, 0, .1)[1] + .06, 1.85, 2.08, (1, .62, .3)) for a in (u - g / 2 - .4, u + g / 2 + .4) if .1 < a < L - .1]
    m = h.wings[0]; x0, x1, y0, y1 = m.r; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; along = lambda f, off: (cx + off, y0 + (y1 - y0) * f) if m.ax == 'y' else (x0 + (x1 - x0) * f, cy + off)
    for w in h.wings:                                                       # posts, deck and steps of porches
        if not getattr(w, 'porch', False): continue
        a, b, c, d = w.r; t = h.trim; B.box('trim', a + .02, b - .02, c + .02, d - .02, -.6, h.floor - .03, (.22, .16, .11)); n = NRM[w.low]; L = (d - c) if n[0] else (b - a); k = max(2, round(L / 2.2) + 1)
        for j in range(k): q = .1 + (L - .2) * j / (k - 1); px, py = ((b - .1 if n[0] > 0 else a + .1), c + q) if n[0] else (a + q, (d - .1 if n[1] > 0 else c + .1)); B.box('trim', px - .07, px + .07, py - .07, py + .07, h.floor - .03, float(w.under(np.float64(px), np.float64(py))) - .01, t)
        if h.lod < 2 and L > 3.4:
            for z in (h.floor + .38, h.floor + .85): (B.box('trim', *((b - .12, b - .07) if n[0] > 0 else (a + .07, a + .12)), c + .1, c + L * .36, z, z + .06, t), B.box('trim', *((b - .12, b - .07) if n[0] > 0 else (a + .07, a + .12)), d - L * .30, d - .1, z, z + .06, t)) if n[0] else (B.box('trim', a + .1, a + L * .36, *((d - .12, d - .07) if n[1] > 0 else (c + .07, c + .12)), z, z + .06, t), B.box('trim', b - L * .30, b - .1, *((d - .12, d - .07) if n[1] > 0 else (c + .07, c + .12)), z, z + .06, t))
    def cap(x, y, z, a, b, t):                                                     # a pillow of snow
        for (e, f, g, k) in ((0, 0, 1, .55), (.55, .86, .86, 1.)): o0, o1 = 1.08 - .18 * (e > 0), .62 * (e > 0) + (1 - .1) * (e == 0); z0, z1 = z + t * e, z + t * k; p = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; [B.quad('sill', ((x + p[j][0] * a * o0, y + p[j][1] * b * o0, z0), (x + p[(j + 1) % 4][0] * a * o0, y + p[(j + 1) % 4][1] * b * o0, z0), (x + p[(j + 1) % 4][0] * a * o1, y + p[(j + 1) % 4][1] * b * o1, z1), (x + p[j][0] * a * o1, y + p[j][1] * b * o1, z1)), SNOWC) for j in range(4)]
        q = .62; B.quad('sill', ((x - a * q, y - b * q, z + t), (x + a * q, y - b * q, z + t), (x + a * q, y + b * q, z + t), (x - a * q, y + b * q, z + t)), SNOWC)
    if h.kind in ('home', 'big') and m.t != 'flat' and R.random() < .82:        # chimney
        f, off = R.uniform(.18, .82), R.uniform(-.9, .9); x, y = along(f, off); t = m.top + R.uniform(.7, 1.15); a, b = R.uniform(.36, .52), R.uniform(.28, .4); c = R.choice(((.30, .11, .07), (.26, .13, .09), (.24, .22, .20))); B.box('brick', x - a, x + a, y - b, y + b, m.h, t, c); B.box('trim', x - a - .06, x + a + .06, y - b - .06, y + b + .06, t, t + .1, (.33, .31, .29), True); B.box('trim', x - .13, x + .13, y - .13, y + .13, t + .1, t + .38, (.06, .055, .05)); cap(x - a * .55, y, t + .1, a * .42, b * .95, .16); cap(x + a * .6, y, t + .1, a * .36, b * .95, .13); h.chim.append((*h.w2(x, y), h.g + t + .4))
    if m.t != 'flat' and h.kind != 'shed' and h.lod < 2:                      # vents standing out of the snow
        for _ in range(R.choice((1, 2, 2, 3)) if h.kind != 'garage' else 1): x, y = along(R.uniform(.12, .88), R.choice((-1, 1)) * R.uniform(.12, .3) * min(x1 - x0, y1 - y0)); z = float(snowtop(h, m, np.array([x]), np.array([y]))[0]); r = R.choice((.05, .06, .11)); B.box('trim', x - r, x + r, y - r, y + r, z - .4, z + R.uniform(.12, .4), (.10, .10, .105)); cap(x, y, z + .28, r * 1.3, r * 1.3, .10)
    if m.t == 'flat':
        for w in h.wings:                                                    # machines, ducts, hatches and skylights on flat roofs
            a, b, c, d = w.r; A = (b - a) * (d - c)
            for _ in range(int(min(9, A / 55)) if A > 30 else 0):
                k = R.random(); s, t, z = (R.uniform(.9, 1.5), R.uniform(.7, 1.1), R.uniform(1., 1.5)) if k < .45 else (.6, .6, .5) if k < .7 else (.16, .16, .9); x, y = R.uniform(a + s + 1.2, b - s - 1.2) if b - a > 2 * s + 3 else (a + b) / 2, R.uniform(c + t + 1.2, d - t - 1.2) if d - c > 2 * t + 3 else (c + d) / 2
                if any(o is not w and o.has(x, y, -1) for o in h.wings): continue
                B.box('trim', x - s, x + s, y - t, y + t, w.h + .1, w.h + .35 + z, (.30, .31, .32) if k < .45 else (.18, .18, .19)); cap(x, y, w.h + .35 + z, s, t, .26 if k < .7 else .1); k < .45 and h.lod < 2 and B.quad('trim', ((x - s * .7, y - t - .006, w.h + .6), (x + s * .7, y - t - .006, w.h + .6), (x + s * .7, y - t - .006, w.h + .15 + z), (x - s * .7, y - t - .006, w.h + .15 + z)), (.07, .07, .075))
def strings(h):
    """Bulbs along the roof edges, clear of other wings: positions (world) and colours."""
    P, C = [], []; st = .45 if h.D < 60 else .6 if h.D < 110 else .95; n = 0
    for w in h.wings:
        if not w.lit: continue
        for a, b in edges(w):
            a, b = np.array(a), np.array(b); L = np.linalg.norm(b - a); v = (b - a) / L; o = np.array([v[1], -v[0], 0]) / (math.hypot(v[0], v[1]) + 1e-9)
            for t in np.arange(st / 2, L, st):
                p = a + v * t + o * .075 + (0, 0, .02 - .03 * abs(math.sin(t * 3)))
                if any(q is not w and q.e[0] < p[0] < q.e[1] and q.e[2] < p[1] < q.e[3] and (q.walls or p[2] > q.under(p[0], p[1])) and p[2] < float(q.under(p[0], p[1])) + .55 for q in h.wings): continue
                n += 1; P.append((*h.w2(p[0], p[1]), p[2] + h.g)); C.append(w.lit[n % len(w.lit)])
    return P, C
def ices(h, R):
    """Icicles on the eaves of near houses: tips and roots."""
    out = []
    for w in h.wings:
        if w.t == 'flat' or R.random() < .3: continue
        for a, b in edges(w):
            if abs(a[2] - b[2]) > .05: continue
            a, b = np.array(a), np.array(b); L = np.linalg.norm(b - a); o = np.array([b[1] - a[1], a[0] - b[0], 0]) / L * .05
            for _ in range(int(L * 3.2)): t = R.random(); p = a + (b - a) * t + o; out.append((*h.w2(p[0], p[1]), p[2] + h.g - .05, .08 + .5 * R.random() ** 2.4 * (.5 + .5 * math.sin(t * L * 1.3 + h.i))))
    return out
def gdoormat():
    def f(N): uv = N.n('SeparateXYZ', Vector=N.n('UVMap').outputs[0]); a, b = (N.m('ABSOLUTE', N.m('SUBTRACT', N.m('FRACT', uv.outputs[i]), .5)) for i in (0, 1)); d = N.step(N.m('MAXIMUM', a, b), .36, .46); N.out(principled(N, Base_Color=N.mix(N.m('MULTIPLY', d, .6), N.attr('c').outputs['Color'], (.02, .02, .02, 1)), Roughness=.5, Normal=N.n('Bump', Strength=.6, Distance=.02, Height=d).outputs[0]))
    return mat('ot_gdoor', f)
def pillow(): return mat('ot_pillow', lambda N: N.out(te.haze(N, principled(N, Base_Color=(*SNOWC, 1), Roughness=.6, Specular_IOR_Level=.35, Normal=N.n('Bump', Strength=.6, Distance=.06, Height=N.noise(5, 4, .6, N.n('NewGeometry').outputs['Position'])).outputs[0]))))
MATS = {**skins(), 'trim': lambda: tinted('ot_trim'), 'soffit': lambda: tinted('ot_soffit', .8), 'metal': metalroof, 'panes': panes, 'gdoor': gdoormat, 'sill': pillow, 'lampg': lambda: te.nosample(mat('ot_lantern', lambda N: N.out(N.n('Emission', Color=(1, .62, .30, 1), Strength=12.))))}

# ---- yards, trees, poles, cars ------------------------------------------------------------------------------------------
def clearof(x, y, r, f=None):
    """Distance checks on the ground maps: r metres from walls, 1 m from roads, clear of walks and drives."""
    m = maps(); return _px(m['f'], x, y) > r and _px(m['k'], x, y) > 1.2 and _px(m['clear'], x, y) > .9
def inzone(x, y): x0, x1, y0, y1 = aspen.RECT; return ZONE[0] + 1 < y < ZONE[1] - 1 and ZONE[2] + 1 < x < ZONE[3] - 1 and not (x0 - 1 < x < x1 + 1 and y0 - 1 < y < y1 + 1) and not (y > 366 and x > -72)
@once
def planting():
    """Yard and street trees: (kind, x, y, scale, turn, variant). Kinds: cotton, aspen, shrub (aspen.py's meshes), spruce."""
    R = np.random.default_rng(31); out = []; cell = {}; H = houses(); T = np.array([h.c for h in H])
    def add(kind, x, y, s, gap):
        z = float(te.H(y, x)); top = z + dict(cotton=14.5, aspen=11., spruce=14., shrub=1.6)[kind] * s; rad = dict(cotton=4.6, aspen=1.6, spruce=2.5, shrub=.7)[kind] * s
        if not inzone(x, y) or not clearof(x, y, dict(cotton=2.2, aspen=1.4, spruce=2.1, shrub=.7)[kind]) or not flyable(x, y, top, rad): return
        if any(math.hypot(x - a, y - b) < gap + r_ for i in range(-1, 2) for j in range(-1, 2) for a, b, r_ in cell.get((int(x // 8) + i, int(y // 8) + j), ())): return
        cell.setdefault((int(x // 8), int(y // 8)), []).append((x, y, rad * .5)); out.append((kind, x, y, s, R.uniform(0, 6.3), int(R.integers(0, 4))))
    for c, hw, p in streets():                                              # rows of old cottonwoods along the residential streets
        if c not in ('residential', 'tertiary'): continue
        t = np.gradient(p, axis=0)
        for i in range(8, len(p) - 6, 9):
            for g in (-1, 1):
                if R.random() < .52: n = np.array([-t[i, 1], t[i, 0]]) / (np.hypot(*t[i]) + 1e-9); q = p[i] + n * g * (hw + 2.6 + R.random() * .9) + t[i] * R.uniform(-2, 2); add('cotton', *q, R.uniform(.62, 1.02), 4.)
    for _ in range(9000):
        x, y = R.uniform(ZONE[2], ZONE[3] - 30), R.uniform(ZONE[0], ZONE[1]); k = R.choice(('spruce', 'cotton', 'aspen', 'shrub'), p=(.42, .19, .17, .22))
        if x > -108 and k != 'shrub' and R.random() < .5: continue
        if len(out) > 900: break
        if k == 'aspen': [add('aspen', x + a, y + b, R.uniform(.6, .95), .9) for a, b in R.normal(0, 1.7, (int(R.integers(2, 6)), 2))]
        elif k == 'spruce': [add('spruce', x + a, y + b, R.uniform(.38, 1.05) * (1.1 if j == 0 else .75), 1.6) for j, (a, b) in enumerate(np.r_[[(0, 0)], R.normal(0, 3., (int(R.integers(0, 3)), 2))])]
        elif k == 'shrub': n = int(R.integers(2, 6)); a = R.choice((0, PI / 2)); [add('shrub', x + math.cos(a) * j * 1.3, y + math.sin(a) * j * 1.3, R.uniform(.7, 1.1), .3) for j in range(n)]
        else: add(k, x, y, R.uniform(.55, .95), 3.)
    return out
def lights_on(kind, h, R):
    """Bulbs scattered over a decorated tree of height h."""
    u = R.random(int(150 * h / 6)) ** 1.35; t = np.arange(len(u)) * 2.4; r = h * .17 * (1 - u) ** .85 + .06; return np.c_[r * np.cos(t), r * np.sin(t), h * (.10 + .88 * u)]
def fir(col, x, y, s, a, v):
    """Photo-scanned spruce for the nearer yards, put together as in aspen.py (same meshes, no extra memory); s = 1 is about 10 m."""
    from kit import put, lib, TRS
    k = 'abc'[v % 3]; z = float(soil(x, y)); wd = dict(a=1.22, b=1.1, c=1.0)[k]; put(col, lib('fir_tree_01')[f'fir_tree_01_{k}_LOD1'], TRS(x, y, z - dict(a=6.4, b=6.2, c=6.2)[k] * s, a, (s * wd, s * wd, s))); t = lib('fir_sapling_medium')['fir_sapling_medium_a_LOD1']; put(col, t, TRS(x, y, z + 2.3 * s, a + 2.7, (1.05 * s, 1.05 * s, .72 * s))); put(col, t, TRS(x, y, z - .15, a + 1, (1.36 * s, 1.36 * s, .8 * s)))
def clumps():
    """aspen.snowy() lays the snow on scanned firs in clumps only west of x = -285; my trees need that up to the avenue. From the air the tops of
    the boughs are what one sees, and they carry more: a second, heavier load north of s = 462, away from the close views on Aspen Street."""
    aspen.snowy()
    for m in bpy.data.materials:
        if not m.get('clumped'): continue
        for n in m.node_tree.nodes:
            if n.type == 'MAP_RANGE' and abs(n.inputs[1].default_value + 285) < .01: n.inputs[1].default_value, n.inputs[2].default_value = -62., -61.
        if m.get('laden') or 'bark' in m.name or 'branches' in m.name: continue
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); c, no = b.inputs['Base Color'], b.inputs['Normal']; raw = c.links[0].from_socket; N = Net(m.node_tree); G = N.n('NewGeometry'); g = G.outputs['Position']; x, y, z = N.n('SeparateXYZ', Vector=g).outputs; mul = lambda p, q: N.m('MULTIPLY', p, q)
        here = mul(N.step(x, -61., -62.), N.m('MAXIMUM', N.step(y, 466., 458.), N.step(x, -285., -284.))); pad = N.noise(1., 4, .62, N.n('Mapping', Vector=g, Scale=(1.25, 1.25, 3.2)).outputs[0]); f = mul(here, mul(N.step(pad, .40, .53), .93))
        n0 = no.links[0].from_socket if no.links else G.outputs['Normal']; up = N.n('VectorMath', {'operation': 'NORMALIZE'}, i0=N.n('VectorMath', {'operation': 'ADD'}, i0=n0, i1=N.n('CombineXYZ', X=0., Y=0., Z=mul(f, 1.6)).outputs[0]).outputs[0]).outputs[0]
        m.node_tree.links.new(N.mix(f, raw, (.86, .90, .97, 1)), c); m.node_tree.links.new(up, no); m['laden'] = 1
def polegeo(can): return lambda t: aspen.polegeo(t, can)
@once
def lines_():
    """Pole lines: down the alleys, one house depth behind the streets. Lists of (x, y)."""
    f = lambda x, ys: [(x, y) for y in ys]; g = lambda y, xs: [(x, y) for x in xs]; L = [f(-173.6, (260, 296, 334, 372, 411, 449, 487, 525, 563, 602)), f(-240.8, (262, 300, 338, 376, 414, 452, 488)), g(543.6, (-300, -272, -243)), f(-62.6, (262, 296, 327))]; ok = []
    for l in L: ok.append([p for p in l if flyable(*p, float(te.H(p[1], p[0])) + 9.8, .8) and _px(maps()['f'], *p) > .5])
    return ok
def wirework(col):
    k = Mk(); m = plain((.02, .02, .022), .6); z = lambda p: float(soil(*p)); H = [h for h in houses() if h.kind in ('home', 'big', 'shop')]
    def span(a, b, sag, r): t = np.linspace(0, 1, 13)[:, None]; a, b = np.array(a, float), np.array(b, float); p = a * (1 - t) + b * t; p[:, 2] -= sag * 4 * (t * (1 - t))[:, 0]; k.tube(p, r, m, 3)
    for l in lines_():
        for a, b in zip(l, l[1:]):
            if math.dist(a, b) > 60: continue
            v = np.array(b) - a; v = v / np.hypot(*v); n = np.array([-v[1], v[0]]); za, zb = z(a), z(b); [span((*(np.array(a) + n * q), za + 9.2), (*(np.array(b) + n * q), zb + 9.2), .5, .012) for q in (-1.05, -.45, 1.05)]; span((*a, za + 7.2), (*b, zb + 7.2), .6, .019); span((*a, za + 6.6), (*b, zb + 6.6), .7, .014)
        for p in l:
            for h in sorted(H, key=lambda h: np.hypot(*(h.c - p)))[:2]:
                d = np.hypot(*(h.c - p))
                if 8 < d < 27: w = h.wings[0]; c = h.w2((w.r[0] + w.r[1]) / 2, (w.r[2] + w.r[3]) / 2); v = (np.array(p) - c) / np.hypot(*(np.array(p) - c)); e = c + v * min(w.r[1] - w.r[0], w.r[3] - w.r[2]) * .5; span((*p, z(p) + 7.0), (*e, h.g + w.h + .5), .35, .013)
    if k.V: me = k.mesh('ot_wires'); me.attributes.remove(me.attributes['lit']); col.objects.link(bpy.data.objects.new('ot_wires', me))
def lampgeo():
    k = Mk(); g = plain((.10, .105, .11), .45, .6); k.tube([(0, 0, -.5), (0, 0, 4), (0, 0, 7.2)], (.10, .085, .06), g, 8, cap=True); k.tube([(0, 0, 6.8), (.5, 0, 7.25), (1.2, 0, 7.45), (2.1, 0, 7.5)], .032, g, 6); k.box(2., 2.6, -.13, .13, 7.45, 7.56, g); k.lathe([(0, .0), (.14, .0), (.15, .06), (.1, .13), (0, .15)], SNOW(), 8, (2.3, 0, 7.55)); k.add([(2.06, -.10, 7.44), (2.55, -.10, 7.44), (2.55, .10, 7.44), (2.06, .10, 7.44)], [(0, 3, 2, 1)], dim(glow((1, .72, .44), 45)), flat=True); return k.mesh('ot_lamp')
def fences(col):
    """Back-yard fences with snow on them: rails, pickets or boards, broken where a drive, a wall or a road is in the way."""
    B = Bag(); R = random.Random(5); n = 0
    for h in houses():
        if h.kind not in ('home', 'big') or h.D > 150 or R.random() < .35: continue
        a, b = (0, h.w), (0, h.l); m = [R.uniform(2, 5) for _ in range(2)]; dp = R.uniform(6, 13); f = h.back; kd = R.choices(('rail', 'picket', 'board'), (3, 1.3, 1.5))[0]; c = (.30, .23, .16) if kd == 'rail' else (.62, .61, .57) if kd == 'picket' and R.random() < .6 else (.33, .235, .15)
        x0, x1, y0, y1 = (-m[0], h.w + m[1], h.l * .6, h.l + dp) if f == 'S' else (-m[0], h.w + m[1], -dp, h.l * .4) if f == 'N' else (h.w * .6, h.w + dp, -m[0], h.l + m[1]) if f == 'E' else (-dp, h.w * .4, -m[0], h.l + m[1]); C = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; sk = dict(S=0, N=2, E=3, W=1)[f]
        for j in range(4):
            if j == sk: continue
            p, q = h.w2(*C[j]), h.w2(*C[(j + 1) % 4]); L = np.hypot(*(q - p)); k = max(2, round(L / 2.4)); P = [p + (q - p) * i / k for i in range(k + 1)]
            for u, v in zip(P, P[1:]):
                w = (u + v) / 2
                if not all(inzone(*e) and _px(maps()['f'], *e) > .35 and _px(maps()['k'], *e) > 1.4 and _px(maps()['clear'], *e) > .5 for e in (u, w, v)): continue
                d = (v - u) / np.hypot(*(v - u)); s = np.array([-d[1], d[0]]); za, zb = float(soil(*u)) - .05, float(soil(*v)) - .05; n += 1; hh = dict(rail=.95, picket=1.05, board=1.65)[kd]
                def slab(e0, e1, z0, z1, t, col_, mt='trim', za=za, zb=zb):      # board between two places along the span
                    p0, p1 = u + d * e0, u + d * e1; l = np.hypot(*(v - u)); a0, a1 = za + (zb - za) * e0 / l, za + (zb - za) * e1 / l; A = [(p0 - s * t, a0), (p1 - s * t, a1), (p1 + s * t, a1), (p0 + s * t, a0)]
                    for i_ in range(4): (pa, ga), (pb, gb) = A[i_], A[(i_ + 1) % 4]; B.quad(mt, ((*pa, ga + z0), (*pb, gb + z0), (*pb, gb + z1), (*pa, ga + z1)), col_)
                    B.quad(mt, [(*pp, gg + z1) for pp, gg in A], col_)
                l = float(np.hypot(*(v - u))); slab(-.06, .06, -.4, hh + .08, .06, c); slab(-.09, .09, hh + .085, hh + .21, .085, SNOWC, 'sill')
                if kd == 'rail': [slab(.03, l - .03, z, z + .11, .035, c) for z in (.35, .72)]; [slab(.1, l - .1, z + .113, z + .19, .05, SNOWC, 'sill') for z in (.35, .72)]
                elif kd == 'board': slab(.03, l - .03, -.1, hh, .02, c, 'batten'); slab(.05, l - .05, hh + .003, hh + .13, .07, SNOWC, 'sill')
                else: [slab(.03, l - .03, z, z + .08, .02, c) for z in (.3, .78)]; [slab(e, e + .08, .0, hh - .04, .032, c) for e in np.arange(.16, l - .1, .17 if h.D < 90 else .3)]; slab(.08, l - .08, .863, .93, .035, SNOWC, 'sill')
    B.flush(col, MATS); return n
@once
def parked():
    """Cars and pickups: along the kerbs, in the drives, nose-in behind the shops. (kind, x, y, angle, colour, how deep in snow)"""
    R = np.random.default_rng(14); out = []; kinds = ('suv', 'suvbox', 'wagon', 'sedan', 'pickup'); paths(); pick = lambda: str(R.choice(kinds, p=(.29, .1, .19, .14, .28))); C = lambda: int(R.integers(0, len(COLORS)))
    def ok(x, y, gap=5.2): return inzone(x, y) and not any(math.hypot(x - o[1], y - o[2]) < gap for o in out) and _px(maps()['f'], x, y) > 1.3 and flyable(x, y, float(te.H(y, x)) + 1.9, 2.4)
    for h in houses():
        p = getattr(h, 'dr_', None)
        if p is not None and len(p) > 13 and R.random() < .72:
            j = 6 if len(p) < 22 else int(R.integers(6, len(p) - 10)); v = p[j + 1] - p[j - 1]; g = h.drive[3]; n = np.array([-v[1], v[0]]) / (np.hypot(*v) + 1e-9); q = p[j] + n * (g / 4 if g > 4 else 0) * R.choice((-1, 1)); ok(*q) and out.append((pick(), *q, math.atan2(v[1], v[0]) + (PI if R.random() < .6 else 0) + R.normal(0, .04), C(), int(R.random() < .55)))
    for c, hw, p in streets():
        t = np.gradient(p, axis=0)
        if c in ('residential', 'tertiary'):
            for i in range(14, len(p) - 14, 7):
                for g in (-1, 1):
                    if R.random() > .30: continue
                    v = t[i] / (np.hypot(*t[i]) + 1e-9); q = p[i] + np.array([-v[1], v[0]]) * g * (hw - 1.05);
                    if _px(maps()['k'], *(p[i] + np.array([-v[1], v[0]]) * g * (hw + 1.3))) > .3 and _px(maps()['clear'], *(p[i] + np.array([-v[1], v[0]]) * g * (hw + .8))) > .8 and ok(*q, 6.2): out.append((pick(), *q, math.atan2(v[1], v[0]) + (PI if g > 0 else 0) + R.normal(0, .03), C(), int(R.random() < .6)))
    for C_, q, a in pads():
        if R.random() < .56 and inzone(*q) and not any(math.hypot(q[0] - o[1], q[1] - o[2]) < (2.6 if abs(math.cos(o[3] - a)) > .95 else 5.2) for o in out) and flyable(*q, float(te.H(q[1], q[0])) + 1.9, 2.4): out.append((pick(), *(q + R.normal(0, .12, 2)), a + (PI if R.random() < .22 else 0) + R.normal(0, .035), C(), int(R.random() < .7)))
    return out
def clutter(col, near=None):
    """What lies about in yards: buried benches and trampolines, wood piles, bins, a snowman or two."""
    k = Mk(); R = np.random.default_rng(3); wood, dk, gr = plain((.20, .12, .065), .85), plain((.03, .035, .04), .6), plain((.05, .09, .07), .5); sn = SNOW(); n = 0
    def mound(x, y, z, a, b, h, ang, m=sn):
        t = np.linspace(0, 2 * PI, 15)[:-1]; pr = [(0, 1.), (.45, .96), (.78, .72), (.96, .30), (1.04, -.12)]; c, s = math.cos(ang), math.sin(ang); k.grid([[(x + (c * r * a * math.cos(q) - s * r * b * math.sin(q)), y + (s * r * a * math.cos(q) + c * r * b * math.sin(q)), z + h * e * (1 + .12 * math.sin(3 * q + x))) for q in t] for r, e in pr], m, True, flip=False)
    for h in houses():
        if h.kind not in ('home', 'big') or h.D > 120 or near and math.hypot(h.c[0] - near[0], h.c[1] - near[1]) > near[2]: continue
        for _ in range(int(R.integers(1, 5))):
            v = h.nw(h.back) * R.uniform(3, 9) + h.nw('E' if h.back in 'NS' else 'S') * R.uniform(-7, 7); x, y = h.c + h.nw(h.back) * (h.l if h.back in 'NS' else h.w) * .5 + v
            if not inzone(x, y) or not clearof(x, y, 1.7): continue
            z = float(soil(x, y)); q = R.random(); a = math.atan2(h.X[1], h.X[0]); n += 1
            if q < .2: mound(x, y, z + .82, 1.75, 1.75, .26, 0); k.lathe([(1.72, .72), (1.8, .76), (1.8, .84), (1.72, .84)], dk, 20, (x, y, z)); [k.tube([(x + 1.6 * math.cos(e), y + 1.6 * math.sin(e), z - .2), (x + 1.6 * math.cos(e), y + 1.6 * math.sin(e), z + .8)], .03, dk, 5) for e in np.arange(4) * PI / 2 + .4]
            elif q < .45: mound(x, y, z + .62, 1.0, .55, .24, a); [k.tube([(x + math.cos(a) * e, y + math.sin(a) * e, z - .2), (x + math.cos(a) * e, y + math.sin(a) * e, z + .66)], .06, wood, 5) for e in (-.7, .7)]
            elif q < .65: mound(x, y, z - .1, R.uniform(.7, 1.3), R.uniform(.6, .9), R.uniform(.5, .9), a)
            elif q < .8: [k.lathe([(0, 0), (.30, 0), (.36, .9), (.38, .95), (0, 1.)], g_, 8, (x + e * .85 * math.cos(a), y + e * .85 * math.sin(a), z - .15)) for e, g_ in ((0, gr), (1, dk))]; [mound(x + e * .85 * math.cos(a), y + e * .85 * math.sin(a), z + .84, .38, .38, .2, 0) for e in (0, 1)]
            else: [mound(x + dx, y + dy, z - .1, .6, .55, .55 + .1 * dx, a) for dx, dy in R.normal(0, .7, (3, 2))]
    if n: me = k.mesh('ot_clutter'); me.attributes.remove(me.attributes['lit']); col.objects.link(bpy.data.objects.new('ot_clutter', me))
    return n
def build(col, near=None, say=lambda *a: None):
    """Houses, yards, trees, poles, lamps, cars. near = (x, y, radius) limits it to a part, for quick looks."""
    ok = lambda x, y, r=0.: not near or math.hypot(x - near[0], y - near[1]) < near[2] + r; B = Bag(); P, C, S, I = [], [], [], []; H = [h for h in houses() if ok(*h.c)]; R = random.Random(2)
    for h in H:
        house(B, h)
        if h.lights and h.D < 330: p, c = strings(h); P += p; C += c; S += [max(.03, min(.09, h.D * .00048))] * len(p)
        if h.lod == 0: I += ices(h, R)
        if h.door and h.D < 150: w, sd, u = h.door; p = h.wp(w, sd, u + .85, .32); l = light(col, Vector((*p, h.g + h.floor + 1.85)), 20 if h.kind != 'shop' else 40, .06, (1, .60, .28), 'POINT'); l.visible_camera = False
        if h.kind == 'garage' and h.drive and h.D < 100 and R.random() < .6: w, sd, u, g = h.drive; l = light(col, Vector((*h.wp(w, sd, u, .5), h.g + 2.4)), 22, .06, (1, .62, .32), 'POINT'); l.visible_camera = False
    B.h = None; B.flush(col, MATS); say('houses', len(H), 'snow quads', sum(len(f) for _, f, _ in B.g))
    if not near or near[2] > 60: fences(col)
    clutter(col, near)
    T = [t for t in planting() if ok(t[1], t[2])]; Rn = np.random.default_rng(12); lit = [t for t in T if t[0] == 'spruce' and seen(t[1], t[2]) < 110 and .45 < t[3] < .85][::7][:8]
    nf = 0
    for t in T:
        kind, x, y, s, a, v = t; z = float(soil(x, y)) - .12; far = seen(x, y) > 190
        if FIRS and kind == 'spruce' and seen(x, y) < 95 and v == 0: nf += 1; fir(col, x, y, s * 1.25, a, v); continue
        me = [o for k, o in te.species().items() if k.startswith('spruce')][v % 4].data if kind == 'spruce' else [o for k, o in te.species().items() if k.startswith(kind)][v % 2].data if far and kind != 'shrub' else shared((kind, v % (2 if kind == 'shrub' else 3)), lambda: aspen.treemesh(kind, v % (2 if kind == 'shrub' else 3))); inst(col, me, Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Diagonal((s * 1.12, s * 1.12, s, 1)) if kind == 'spruce' else Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Scale(s, 4))
        if t in lit: q = lights_on(kind, 14 * s, Rn) + (x, y, z); c = [WHITE, GOLD, MULTI][int(x) % 3]; P += q.tolist(); C += [c[j % len(c)] for j in range(len(q))]; S += [.045] * len(q); l = light(col, Vector((x, y, z + 4.2 * s)), 60, .8, (1, .6, .28), 'POINT'); l.visible_camera = l.visible_glossy = False
    if nf: clumps()
    say('trees', len(T), 'lit', len(lit), 'scanned firs', nf)
    if P: V, F = sc.octs(np.array(P), 1.); V = (V - np.repeat(np.array(P), 6, 0)) * np.repeat(np.array(S), 6)[:, None] + np.repeat(np.array(P), 6, 0); te.mesh(col, 'ot_bulbs', V, [F], [bulbmat()], attrs=dict(c=np.repeat(np.array(C, float), 6, 0)))
    if I: I = np.array(I); a = np.array([0, 2.094, 4.189]); r = .014 + .03 * I[:, 3]; V = np.concatenate([np.stack([I[:, None, 0] + r[:, None] * np.cos(a), I[:, None, 1] + r[:, None] * np.sin(a), np.repeat(I[:, 2:3], 3, 1)], -1), (I[:, :3] - np.c_[0 * I[:, :2], I[:, 3]])[:, None]], 1).reshape(-1, 3); te.mesh(col, 'ot_icicles', V, [(np.array([(0, 3, 1), (1, 3, 2), (2, 3, 0)])[None] + 4 * np.arange(len(I))[:, None, None]).reshape(-1, 3)], [icemat()])
    for l in lines_():
        for j, p in enumerate(l):
            if ok(*p): q = l[j + 1] if j + 1 < len(l) else l[j - 1]; a = math.atan2(q[1] - p[1], q[0] - p[0]) - PI / 2; place(col, f'util{j % 3 == 1}', polegeo(j % 3 == 1), Matrix.Translation((*p, float(soil(*p)))) @ Matrix.Rotation(a, 4, 'Z'))
    wirework(col)
    for (x, y), v in lampspots():
        if not ok(x, y, 30): continue
        a = math.atan2(v[1], v[0]); M = Matrix.Translation((x, y, float(soil(x, y)))) @ Matrix.Rotation(a, 4, 'Z'); inst(col, shared('ot_lamp', lampgeo), M)
        if seen(x, y) < 210: l = light(col, M @ Vector((2.3, 0, 7.3)), 520, .16, (1, .68, .38), 'SPOT'); l.data.spot_size = math.radians(150); l.data.spot_blend = .9; l.visible_camera = False
    K = [c for c in parked() if ok(c[1], c[2])]
    for kd, x, y, a, c, dp in K: inst(col, shared(('car', kd, dp), lambda: carmesh(kd, dp)), Matrix.Translation((x, y, float(soil(x, y)) + .01)) @ Matrix.Rotation(a, 4, 'Z'), COLORS[c])
    if not near: [f.cache_clear() for f in (maps, joined, mesh_h, solid)]            # 600 MB of drawing paper; ground() has to come before build()
    say('cars', len(K), 'bulbs', len(P), 'icicles', len(I)); return dict(houses=len(H), trees=len(T), cars=len(K))
