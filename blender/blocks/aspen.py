"""Aspen Street between 9th and 8th: a quiet residential block of Old Town at snowy dusk, where the film begins.
World: x = d (Aspen's centreline is x = -362), y = s, z = height; the road surface is journey.ZA(y).
    te = terrain collection:  terrain.town(te, exclude=aspen.EXCLUDE);  aspen.carve(te)
    aspen.ground(col);  aspen.street(col);  aspen.homes(col)
carve() lowers terrain's coarse ground under the detailed one and takes its stand-in cars, lamps and yard trees off this block.
height(x, y) = finished snow surface. The plot in LOT is filled by blocks/aspen_house.py; if that module has PATHS, a list of
([(x, y), ...], half width), those walks and drives are cleared through the snow here.
Street layout, slopes and house outlines are map data; what the houses, trees and poles look like is invented."""
import bpy, math, random, functools, numpy as np
from mathutils import Vector, Matrix
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import RegularGridInterpolator
import journey as J, terrain as te, street as ST, facade
from kit import *
from street import bulbs, light, icicles, GOLD, XM, WARM
from facade import Mt, MATS, clap, paint
from village import Net
from blocks.streetscape import Mk, shared, inst, place, pn, dim, sm, carmesh, CAR, COLORS, signgeo
from blocks.b500 import Fr, sash, casing, rod, poly, lit, littree
once = functools.lru_cache(None); PI = math.pi; AX = -362.; RECT = (-430., -298., 350., 614.); LOT = (505., 517., -406., -371.)
NOTREES = (350, 640, -462, -270)
WHITE = [(1, .66, .33)]; TRIM = (.70, .68, .63); DARK = (.085, .06, .045); CEDAR = (.34, .17, .075)

# ---- roads, walks and drives ----------------------------------------------------------------------------------------
def curve(pts, soft=2.5, step=.25): q = te.resample(pts, step)[0]; return gaussian_filter1d(q, soft / step, axis=0, mode='nearest') if soft else q
ROADS = dict(main=([(AX, 690), (AX, 600), (AX, 487), (-362.6, 479), (-365.2, 468), (-370, 455), (-379, 439), (-399, 408), (-440, 374), (-490, 337)], 4.25, 3.), crawford=([(-473, 420), (-440, 374), (-410, 335), (-380, 297)], 4., 2.), ninth=([(AX, 481), (-270, 481)], 4.0, 0), eighth=([(-470, 598), (-270, 598)], 4.0, 0), alley=([(AX, 540.5), (-270, 540.5)], 1.9, 0))
@once
def _line(p, soft):
    q = curve(p, soft); t = np.gradient(q, axis=0); return q, t / np.linalg.norm(t, axis=1, keepdims=True), cKDTree(q)
def near_(p, soft, x, s, reach=10.):
    """Distance to a line, signed offset across it and distance along it; 99 beyond reach."""
    q, t, T = _line(tuple(map(tuple, p)), soft); r, l, a = np.full(x.shape, 99.), np.full(x.shape, 99.), np.zeros(x.shape); (x0, y0), (x1, y1) = q.min(0) - reach, q.max(0) + reach; m = (x > x0) & (x < x1) & (s > y0) & (s < y1)
    if m.any(): P = np.stack([x[m], s[m]], -1); d, i = T.query(P, distance_upper_bound=reach); ok = i < len(q); i = np.where(ok, i, 0); e = P - q[i]; r[m] = np.where(ok, d, 99.); l[m] = np.where(ok, e[:, 0] * t[i, 1] - e[:, 1] * t[i, 0], 99.); a[m] = i * .25
    return r, l, a
@once
def tracks():
    """Centrelines of cars that have come by: two ruts each. (points, softness, strength)"""
    a = [([(AX - 1.25, 690), (AX - 1.25, 487), (-363.8, 479), (-366.4, 468), (-371.2, 455), (-380, 439), (-400, 408), (-441, 374.6), (-490, 338)], 3., 1.), ([(AX + 1.2, 690), (AX + 1.2, 487), (-361.4, 479), (-364, 468), (-368.8, 455), (-377.8, 439), (-397.6, 408), (-438, 373.6), (-488, 336)], 3., .9), ([(AX + .1, 690), (AX - .3, 560), (AX + .35, 520), (AX - .1, 487), (-362.8, 479), (-365.3, 468), (-370.2, 455), (-379, 439), (-399, 408), (-440, 374), (-475, 420)], 4., .55)]
    a += [([(AX + 1.6, 520), (AX + 1.5, 492), (-359, 483.2), (-350, 482.2), (-270, 482.2)], 3., .8), ([(AX - 1.1, 512), (AX - .8, 490), (-357.5, 480.6), (-347, 479.7), (-270, 479.7)], 3., .7), ([(-470, 599.3), (-270, 599.3)], 0, 1.), ([(-470, 596.8), (-270, 596.8)], 0, .9), ([(AX - 1.4, 575), (AX - 1.6, 589), (-366, 596), (-376, 596.8), (-470, 596.8)], 3., .7), ([(AX + 1.3, 570), (AX + 1.7, 588), (-357, 596), (-346, 596.9), (-270, 596.8)], 3., .7), ([(AX, 555), (AX + 1.2, 546), (-356.5, 541), (-350, 540.5), (-270, 540.6)], 1.8, .9)]
    for p, hw in paths():
        if hw > 1.2: (x0, y0), (x1, y1) = p[0], p[-1]; dx = math.copysign(1, AX - x1); g = 1 if y1 < 500 else -1; a.append(([(x0, y0), (x1, y1), (x1 + dx * 3.6, y1 + g * 1.2), (AX - dx * 1.2, y1 + g * 9), (AX - dx * 1.2, y1 + g * 22)] if abs(x1 - AX) < 9 else [(x0, y0), (x1, y1)], 1.6, .75))
    return a
@once
def paths():
    """Shovelled walks and ploughed drives: (points from the house to the road, half width)."""
    P = [([(-379.4, 524.65), (-374, 524.7), (-365.8, 524.4)], .62), ([(-380., 538.6), (-366, 538.4)], 1.55), ([(-374.2, 572.85), (-366, 572.7)], .6), ([(-379.0, 582.4), (-366, 582.2)], 1.6), ([(-402.3, 483.4), (-399.5, 490.5)], .65), ([(-413.6, 487.5), (-404, 491.8), (-390, 490.2), (-366.3, 485.2)], 1.8), ([(-342, 498.), (-350.5, 498.), (-352.5, 494.), (-353, 485)], .6), ([(-340.5, 515.), (-358, 515.)], .6), ([(-343.5, 527.5), (-358., 527.5)], .6), ([(-345.0, 566.), (-358, 566.)], .6), ([(-337.8, 536.), (-337.8, 540.)], 1.5), ([(-343.5, 431.5), (-355, 438.4), (-372, 447.)], 1.45)]
    for i, q in enumerate(feet((RECT[0] - 6, RECT[1], RECT[2], 441))):      # neighbours on the bend: a walk each, a drive for some
        if abs(np.ptp(q[:, 0]) * np.ptp(q[:, 1])) < 75: continue
        m, v, n, half, _ = facing(q); a = m + v * (half + 2.3); L = float(np.dot(n - a, v)); L = float(np.clip(L, 0, 26)); b = a + v * L * .5
        if L > 3:
            t = np.array([-v[1], v[0]]) * (-1) ** i * 7.5; new = [([tuple(a), tuple(b), tuple(n + (a - n) * .02)], .6)] + ([([tuple(a + t - v * 2), tuple(b + t), tuple(n + t)], 1.5)] if i % 3 != 1 else [])
            for w, hw in new:                                  # none through somebody else's house or yard wall
                c = curve(w, 1.); own = te.inside(q + (q - q.mean(0)) * .25, c[:, 1], c[:, 0]); far = np.hypot(*(c - np.array(w[0])).T) > 4
                if not any((te.inside(o + (o - o.mean(0)) * .12, c[:, 1], c[:, 0]) & far).any() for o in feet((RECT[0] - 6, RECT[1], RECT[2], 441)) if o is not q): P.append((w, hw))
    P.append(([(-345.5, 392.), (-347., 399.), (-357., 404.), (-369., 408.8), (-381., 412.), (-392., 418.)], 1.5))      # lane to the houses in the second row
    try: from blocks import aspen_house as h; P += [(p, w) for p, w in getattr(h, 'PATHS', [])]
    except Exception: pass
    return P
def feet(box=RECT): return [q for q, b in te.foot() if box[2] - 14 < q[:, 0].mean() < box[3] + 6 and box[0] - 8 < q[:, 1].mean() < box[1] + 2]
def facing(q):
    """Middle of a footprint, the direction its front looks (towards the nearest road), the nearest road point, half depth, side letter."""
    P, X, Y, w, l, _ = te.rect(q[:, ::-1]); X, Y, P = (np.asarray(e, float) for e in (X, Y, P))
    if X[0] * Y[1] - X[1] * Y[0] < 0: P = P + X * w; X = -X
    m = P + X * w / 2 + Y * l / 2; d, n = min(((float(np.hypot(*(z - m).T).min()), z[np.hypot(*(z - m).T).argmin()]) for z in roadlines()), key=lambda e: e[0]); v = (n - m) / (d + 1e-6); D = dict(E=X, W=-X, S=Y, N=-Y); k = max('EWSN', key=lambda k: float(np.dot(v, D[k]))); return m, D[k], n, (w if k in 'EW' else l) / 2, k
@once
def roadlines(): return [curve(p, 0, 2.) for p, _, _ in ROADS.values()] + [q for q in (np.array([(d, s) for s, d in te.resample(r, 4)[0]]) for _, r in te.lines('roads', ('residential', 'tertiary'))) if len(q)]
def isl(q): c = q.mean(0); return 505 < c[0] < 517 and -406 < c[1] < -380
@once
def coarse():
    """terrain.py's own ground mesh, as an interpolator (s, d)."""
    s = np.unique(np.round(np.r_[np.arange(te.S0, te.S1 + 1, 6.), 329.9, 331, 999, 1000.1, *[(c - 7.3, c - 6.6, c + 6.6, c + 7.3) for c in te.CROSS]], 2)); d = np.arange(te.D0, -106, 6.); return s, d, RegularGridInterpolator((s, d), te.H(*np.meshgrid(s, d, indexing='ij'), under=True))
def datum(x, s):
    """Bare ground or road height without snow relief: exactly J.ZA on Aspen, terrain's mesh at the edges of RECT."""
    c = coarse()[2](np.stack([np.clip(s, -600, 2200), x], -1)); w = (1 - te.ss(np.abs(x - AX), 4.7, 13)) * te.ss(s, 464, 478); e = np.minimum(np.minimum(x - RECT[0], RECT[1] - x), np.minimum(s - RECT[2], RECT[3] - s)); b = te.ss(e, 0, 9); return c * (1 - w * b) + J.ZA(s) * w * b, b
def surface(x, s):
    """Snow height over the datum, wear, dirt and the distance outside the road's edge."""
    x, s = np.asarray(x, float), np.asarray(s, float); K = [near_(p, sf, x, s)[0] - hw for p, hw, sf in ROADS.values()]; k = K[0]
    for b in K[1:]: h = np.clip(.5 + .5 * (b - k) / 3.2, 0, 1); k = b * (1 - h) + k * h - 3.2 * h * (1 - h)      # rounded corners
    k = k + .22 * pn(x, s, .35, 21) + .1 * pn(x, s, 1.4, 22); on = sm(k, -.05, .5); n1, n4 = pn(x, s, .9), pn(x, s, 3.7, 1); rut = np.zeros_like(x)
    for i, (p, sf, a) in enumerate(tracks()):
        r, l, t = near_(p, sf, x, s, 2.2); near = r < 2.2
        if not near.any(): continue
        l = l + .16 * pn(t, 0 * t, .05, 30 + i) + .05 * pn(t, 0 * t, .3, 50 + i)
        for w in (-.78, .78): rut = np.maximum(rut, a * np.exp(-(np.abs(l - w) / .155) ** 3) * near * (.7 + .6 * pn(x, s, .22, 60 + i)))
    rut = np.clip(rut, 0, 1); road = .018 * n1 + .010 * n4 + .004 * pn(x, s, 9, 2) - .030 * rut + .014 * sm(rut, .03, .3) * (1 - sm(rut, .3, .8)) + .05 * sm(k, -1.1, 0)
    yard = .34 + .20 * pn(x, s, .11, 3) + .10 * pn(x, s, .42, 4) + .035 * n1 + .012 * n4; m = np.exp(-(np.abs(k - .75) / .85) ** 2.4); wide = sm(pn(x, s, .16, 5), -.3, .3); bank = m * np.maximum(0, .38 + .34 * wide + .34 * pn(x, s, .33, 9) + .20 * pn(x, s, 1.3, 10)) + m * (np.abs(pn(x, s, 2.6, 11)) * .24 + np.abs(pn(x, s, 6.5, 12)) * .13 + np.abs(pn(x, s, 13, 15)) * .05 - .08)
    view = sm(s, 482, 494) * (1 - sm(s, 531, 541)); bank = bank * (1 - view * np.where(x > AX, .68, .38))      # kept low where the film opens
    lot = (s > LOT[0] - 1) & (s < LOT[1]) & (x > LOT[2]) & (x < -369.6); yard = np.where(lot, .30 + .06 * pn(x, s, .2, 3) + .015 * n1, yard); h = road * (1 - on) + on * yard + bank; dirt = np.clip(.75 * rut + .5 * (1 - on) * sm(pn(x, s, .5, 8) + .3 * n4, -.2, .5) + m * sm(-k + .9 + .3 * n4, 0, .9) * .55, 0, 1); wear = rut * (1 - on)
    for p, hw in paths():                                   # cleared walks and drives
        r = near_(p, .5, x, s, 5.)[0] - hw + .06 * pn(x, s, 1.5, 17); w = sm(r, 0, .28); g = sm(k, -.3, .4); low = .045 + .02 * n1 + .012 * n4 - .03 * rut; h = np.where(k > -.5, h * w + low * (1 - w), h) + .13 * np.exp(-((r - .42) / .24) ** 2) * g * (1 + 1.2 * pn(x, s, 1.7, 18)); dirt = np.maximum(dirt * np.where(k > 0, w, 1), (1 - w) * .30 * g * sm(pn(x, s, 1.3, 19), -.3, .3))
    for i, q in enumerate(TRAILS):                          # trodden tracks across the yards, half blown in again
        r, l, a = near_(q, 1., x, s, 2.); n = r < 2.
        if not n.any(): continue
        l, a, u, v = l[n], a[n], x[n], s[n]; d = np.abs(l + .55 * pn(a, 0 * a, .13, 60 + i) + .22 * pn(a, 0 * a, .45, 70 + i)); w = np.clip(.62 + 1.5 * pn(u, v, 1.9, 27), .1, 1.3) * sm(a, 0, 2.5) * (1 - sm(a, a.max() - 2.5, a.max())) * sm(k[n], .3, 1.2); h[n] += w * (-.125 * np.exp(-(d / .19) ** 2) + .03 * np.exp(-((d - .42) / .16) ** 2))
    for i, (fx, fy, a, dp) in enumerate(steps()):           # boot prints
        near = (np.abs(x - fx) < .5) & (np.abs(s - fy) < .5)
        if near.any(): u, v = x[near] - fx, s[near] - fy; u, v = u * math.cos(a) + v * math.sin(a), -u * math.sin(a) + v * math.cos(a); e = np.hypot(u / .17, v / .075); h[near] += -dp * (1 - sm(e, .75, 1.25)) + .022 * np.exp(-((e - 1.6) / .35) ** 2)
    for q in feet():                                        # never through a floor
        c = q.mean(0); near = (np.abs(s - c[0]) < 30) & (np.abs(x - c[1]) < 30); ins = np.zeros(x.shape, bool); ins[near] = near.any() and te.inside(c + (q - c) * (1 - .7 / np.maximum(np.linalg.norm(q - c, axis=1), 1))[:, None], s[near], x[near]); h = np.where(ins, np.minimum(h, .05 if isl(q) else -.35), h)
    return h, wear, dirt, k
TRAILS = [[(-346., 446.), (-351., 451.5), (-355.5, 459.), (-359., 465.)], [(-347.5, 429.8), (-352.5, 424.), (-357., 419.5), (-361., 418.5)], [(-343.5, 447.5), (-341.5, 456.), (-342.5, 466.), (-347., 474.)], [(-351.5, 455.), (-357.5, 451.), (-361.5, 452.5)]]
@once
def steps():
    """Someone cut across the corner yard to the road, and back along the bank: (x, y, direction, depth)."""
    out = []; g = np.random.default_rng(2)
    for p, dp in (([(-347.5, 510.5), (-350.2, 507.2), (-353.8, 505.6), (-357.4, 506.9)], .17), ([(-348.6, 503.), (-351.5, 508.2), (-354.5, 511.), (-357.4, 512.5)], .16), ([(-357., 516.4), (-354.6, 520.), (-354.4, 531.), (-355.5, 537.5)], .12), ([(-357.8, 508.7), (-361., 512.5), (-364.6, 511.6)], .018)):
        q = curve(p, 1., .05); t = np.gradient(q, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
        for j, i in enumerate(range(4, len(q) - 4, 14)): sg = (-1) ** j; out.append((q[i, 0] - t[i, 1] * .11 * sg + g.normal(0, .03), q[i, 1] + t[i, 0] * .11 * sg + g.normal(0, .03), math.atan2(t[i, 1], t[i, 0]) + g.normal(0, .12) + .12 * sg, dp * g.uniform(.8, 1.15)))
    return out
def height(x, y): x, y = np.broadcast_arrays(np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))); z, b = datum(x, y); r = z + surface(x, y)[0] * b; return r if r.size > 1 else float(r[0])
def groundmat():
    def f(N):
        g = N.n('NewGeometry').outputs['Position']; A = lambda k: N.attr(k).outputs['Fac']; mul, add = (lambda *a: functools.reduce(lambda p, q: N.m('MULTIPLY', p, q), a)), (lambda *a: functools.reduce(lambda p, q: N.m('ADD', p, q), a)); wear, dirt, rd, ed = A('wear'), A('dirt'), A('rd'), A('ed'); c, r, b = scan(N, 'snow_02', 1.1, .8, .03); c2, r2, b2 = scan(N, 'asphalt_snow', 1.3, .7, .015); n = N.noise(1.7, 6, .66, g); nf = N.noise(12, 5, .65, g)
        st = N.noise(1., 5, .7, N.n('Mapping', Vector=g, Scale=(7., .45, 1.)).outputs[0]); fine = N.n('Bump', Strength=.45, Distance=.010, Height=N.noise(70, 4, .65, g), Normal=b); crust = N.n('Bump', Strength=.6, Distance=.05, Height=N.noise(1., 3, .55, N.n('Mapping', Vector=g, Rotation=(0, 0, .5), Scale=(1.3, 5.5, 1.)).outputs[0]), Normal=fine).outputs[0]; soft = N.n('Bump', Strength=.6, Distance=.05, Height=N.noise(5, 5, .6, g), Normal=crust); white = principled(N, Base_Color=N.mix(.78, c, (.86, .90, .97, 1)), Roughness=.58, Normal=soft.outputs[0], Sheen_Weight=.1, Specular_IOR_Level=.4)
        tread = N.n('Bump', Strength=N.m('MULTIPLY', wear, .7), Distance=.012, Height=N.noise(1., 4, .6, N.n('Mapping', Vector=g, Scale=(26., 11., 1.)).outputs[0]), Normal=b2); rough = N.n('Bump', Strength=.5, Distance=.02, Height=st, Normal=tread.outputs[0]); grit = N.step(N.m('ADD', mul(n, .55), mul(nf, .45)), .38, .64); base = N.mix(N.step(st, .3, .7), (.60, .635, .70, 1), (.76, .80, .87, 1)); base = N.mix(mul(dirt, grit, .85), base, (.30, .275, .25, 1)); base = N.mix(mul(N.step(N.noise(34, 3, .7, g), .62, .7), rd, .55), base, (.16, .14, .12, 1))      # packed snow with strewn grit
        base = N.mix(mul(N.step(add(wear, mul(N.m('SUBTRACT', n, .5), 1.6), mul(N.m('SUBTRACT', nf, .5), .8)), .75, 1.2), .6), base, N.mix(.5, c2, (.20, .21, .24, 1))); pack = principled(N, Base_Color=base, Roughness=N.m('SUBTRACT', .52, mul(wear, .24)), Normal=rough.outputs[0], Specular_IOR_Level=.55); m = N.n('MixShader', i0=N.m('MAXIMUM', rd, mul(dirt, .5, grit)), i1=white, i2=pack)
        em = N.n('Emission', Color=(.86, .57, .29, 1), Strength=mul(ed, .62)); N.out(N.n('AddShader', i0=m, i1=em))                       # towards the edge: the lamp light terrain.py paints on its snow
    return te.nosample(mat('aspenground', f))
def ground(col, fine=1.):
    """One sheet with narrow meshes where the opening camera looks along the road; its rim lies on terrain.py's ground."""
    st = lambda a, b, d: list(np.linspace(a, b, max(1, round((b - a) / d / fine)), endpoint=False)); c = coarse(); kn = lambda v, a, b: v[(v > a) & (v < b)]
    xs = np.unique(np.r_[st(-430, -404, .8), st(-404, -386, .35), st(-386, -371, .16), st(-371, -365.5, .075), st(-365.5, -358, .075), st(-358, -349, .055), st(-349, -340, .16), st(-340, -298, .6), -298., kn(c[1], -430, -298)]); ys = np.unique(np.r_[st(350, 424, .42), st(424, 440, .2), st(440, 470, .14), st(470, 492, .16), st(492, 503, .10), st(503, 532, .065), st(532, 556, .13), st(556, 580, .22), st(580, 614, .32), 614., kn(c[0], 350, 614)])
    x, y = np.meshgrid(xs, ys); z, b = datum(x, y); h, wear, dirt, k = surface(x, y); z = z + h * b; L = np.clip(te.at(te.rasters()[1], y, x), 0, 3) * (1 - te.ss(np.minimum(np.minimum(x + 430, -298 - x), np.minimum(y - 350, 614 - y)), 0, 16)); i = np.arange(x.size).reshape(x.shape); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    o = te.mesh(col, 'aspen_ground', np.stack([x, y, z], -1).reshape(-1, 3), [q], [groundmat()], attrs=dict(wear=wear.ravel(), dirt=dirt.ravel(), rd=(1 - sm(k + .25 * pn(x, y, 2.2, 23), -.35, .35)).ravel(), ed=L.ravel()), smooth=True); clods(col); return o
def clods(col, n=9000):
    """Lumps the plough has thrown along the foot of the banks."""
    g = np.random.default_rng(5); y = np.r_[g.uniform(484, 592, n), g.uniform(415, 484, n // 3)]; sd = g.choice((-1, 1), len(y)); o = 4.35 + .55 + g.gamma(1.7, .30, len(y)) * g.choice((-1, 1), len(y), p=(.55, .45)); m = curve(*ROADS['main'][::2]); j = np.array([np.argmin(np.abs(m[:, 1] - v)) for v in y]); x = m[j, 0] + sd * o; _, _, _, k = surface(x, y); r = np.min([near_(p, .5, x, y, 5.)[0] - hw for p, hw in paths()], 0); ok = (k > -.9) & (k < 2.2) & (r > .3); x, y = x[ok], y[ok]; z = height(x, y); r = np.minimum(.014 + g.gamma(1.5, .015, len(x)), .12); v = 2 * PI * np.arange(6) / 6
    b = np.concatenate([[(0, 0, .8)], np.stack([np.cos(v) * .75, np.sin(v) * .75, v * 0 + .5], 1), np.stack([np.cos(v + .5), np.sin(v + .5), v * 0 - .2], 1)]); P = b[None] * g.uniform(.65, 1.3, (len(x), 13, 3)) * r[:, None, None] + np.stack([x, y, z], 1)[:, None]; e = 13 * np.arange(len(x))[:, None, None]; te.mesh(col, 'aspen_clods', P.reshape(-1, 3), [(np.array([(0, 1 + i, 1 + (i + 1) % 6) for i in range(6)]) + e).reshape(-1, 3), (np.array([(1 + i, 7 + i, 7 + (i + 1) % 6, 1 + (i + 1) % 6) for i in range(6)]) + e).reshape(-1, 4)], [SNOW()], smooth=True)
def carve(col):
    """Makes room in terrain.py's collection: coarse ground down under RECT, stand-in cars, lamps and yard trees out of the block."""
    x0, x1, y0, y1 = RECT; e = .05; a, b, c, d = NOTREES
    for o in col.all_objects:
        if o.type != 'MESH': continue
        me = o.data; n = len(me.vertices); v = np.empty(n * 3, 'f'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
        if o.name.startswith('ground_town'): k = (v[:, 0] > x0 + e) & (v[:, 0] < x1 - e) & (v[:, 1] > y0 + e) & (v[:, 1] < y1 - e); v[k, 2] -= 2.5
        elif o.name.startswith('townhouses'):                # quads with their own corners each; whole objects lie well inside
            q = v.reshape(-1, 4, 3); m = q.mean(1); k = (m[:, 1] > a) & (m[:, 1] < b) & (m[:, 0] > c) & (m[:, 0] < d) & ~np.any([(np.abs(m[:, 1] - f[:, 0].mean()) < np.ptp(f[:, 0]) / 2 + 1.5) & (np.abs(m[:, 0] - f[:, 1].mean()) < np.ptp(f[:, 1]) / 2 + 1.5) for f in kept()] or [np.zeros(len(m), bool)], 0); q[k] = (0, 0, -900)
        elif o.name.startswith('yard_'): k = (v[:, 1] > a) & (v[:, 1] < b) & (v[:, 0] > c) & (v[:, 0] < d); v[k, 2] -= 900
        else: continue
        me.vertices.foreach_set('co', v.ravel()); me.update()

# ---- houses ---------------------------------------------------------------------------------------------------------
GUT = lambda: plain((.10, .095, .09), .45, .5)
def roofsnow(col, M, W, v0, v1, zr, pitch, axis, thick=.42, res=.13, seed=0, lip=.09):
    """A winter's snow on a gable roof: one blanket over both slopes, scoured at the ridge, rolled at the edges."""
    ed = np.array([0, .025, .07, .14, .23]); ax = lambda a, b: np.unique(np.round(np.r_[a + ed, np.linspace(a + .32, b - .32, max(3, int((b - a) / res))), b - ed], 4)); c, v = np.meshgrid(ax(-W - lip, W + lip), ax(v0 - lip, v1 + lip), indexing='ij'); e = np.minimum(W + lip - np.abs(c), np.minimum(v - v0 + lip, v1 + lip - v)); r = np.clip(e / .30, 0, 1); pf = np.sqrt(np.maximum(0, 1 - (1 - r) ** 2)); o = seed * 7.7; k = math.sqrt(1 + pitch * pitch)
    T = thick * k * (.88 + .42 * pn(c + o, v, .38, 3) + .22 * pn(c, v + o, 1.4, 4) + .06 * pn(c + o, v, 5, 5)); z = zr - pitch * np.sqrt(c * c + .22 ** 2) + np.maximum(T, .1) * pf - (1 - r) * (.05 + .13 * np.maximum(0, pn(c + o, v, 1.1, 6) + .1)); p = np.stack([c, v, z] if axis == 'y' else [v, -c, z], -1).reshape(-1, 3); A = np.array(M); i = np.arange(c.size).reshape(c.shape); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); return te.mesh(col, 'roofsnow', p @ A[:3, :3].T + A[:3, 3], [q], [SNOW()], smooth=True)
def along(a, b, step): n = max(2, int((b - a).length / step)); return [a.lerp(b, (i + .5) / n) for i in range(n)]
def fieldstone():
    """Laid stone: long flat pieces 15 to 40 cm wide with sunk joints, each its own shade."""
    def f(N):
        g = N.n('NewGeometry').outputs['Position']; mp = N.n('Mapping', Vector=N.n('VectorMath', {'operation': 'ADD'}, i0=g, i1=N.n('VectorMath', {'operation': 'SCALE'}, i0=N.n('TexNoise', Vector=g, Scale=3., Detail=2.).outputs['Color'], Scale=.10).outputs[0]).outputs[0], Scale=(3.4, 3.4, 8.2)).outputs[0]
        c, r, b = scan(N, 'stone_wall', 1., .6, .02); ed = N.n('TexVoronoi', {'feature': 'DISTANCE_TO_EDGE'}, Vector=mp, Scale=1., Randomness=.75).outputs['Distance']; cell = N.n('SeparateColor', Color=N.n('TexVoronoi', Vector=mp, Scale=1., Randomness=.75).outputs['Color']).outputs; face = N.step(ed, .015, .09)
        tone = N.mix(cell[0], (.20, .155, .115, 1), (.50, .42, .33, 1)); tone = N.mix(N.m('MULTIPLY', cell[1], .45), tone, (.25, .26, .28, 1)); tone = N.mix(.35, tone, c); col = N.mix(face, (.13, .118, .105, 1), tone); h = N.m('ADD', N.m('MULTIPLY', face, N.m('ADD', .7, N.m('MULTIPLY', cell[2], .5))), N.m('MULTIPLY', N.noise(14, 4, .6, g), .25))
        N.out(principled(N, Base_Color=col, Roughness=.85, Normal=N.n('Bump', Strength=.9, Distance=.035, Height=h, Normal=b)))
    return mat('aspen_fieldstone', f)
class House:
    """Built from gabled wings in a local frame M (metres, z = 0 at the ground floor). lod 0 is for the ones the film looks at."""
    def __init__(s, col, z, M=None, seed=1, trim=TRIM, roof=DARK, lights=GOLD, lod=0, glow_=.88):
        s.col, s.M, s.seed, s.lod, s.trim, s.lights, s.on = col, Matrix.Translation((0, 0, z)) @ (M or Matrix()), seed, lod, Mt(trim), lights, glow_; s.b = Build(col, 'home'); s.b.M = s.M; s.soff = scanmat('dark_wooden_planks', roof, keep=.2, bump=.4); s.R = random.Random(seed); facade.R.seed(seed); ST.R.seed(seed); s.F = []
    def P(s, *p): return s.M @ Vector(p)
    def face(s, r, side):
        x0, x1, y0, y1 = r; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; x, y, a, w = dict(E=(x1, cy, 0, y1 - y0), W=(x0, cy, PI, y1 - y0), S=(cx, y1, PI / 2, x1 - x0), N=(cx, y0, -PI / 2, x1 - x0))[side]; f = Fr(s.col, s.M @ Matrix.Translation((x, y, 0)) @ Matrix.Rotation(a - PI / 2, 4, 'Z'), w, 'home', s.seed + ord(side)); s.F.append(f); return f
    def wing(s, r, h, ridge, pitch, wall, gable=None, op={}, z0=0., over=.45, rake=.40, ends='both', stone=None, snow=.42, lights=True, skip='', corner=True):
        """r = (x0, x1, y0, y1); op: side -> openings. ('w', u, z, w, h, cols), ('d', u, colour), ('g', u, w, colour), ('G', z, w, h) in the gable."""
        x0, x1, y0, y1 = r; w = (x1 - x0) if ridge == 'y' else (y1 - y0); zr = h + pitch * w / 2; out = {}
        for sd in 'ENWS':
            if sd in skip: continue
            f = s.face(r, sd); o = op.get(sd, []); H = []; gb = (sd in 'NS') == (ridge == 'y')
            for q in o:
                if q[0] == 'w': H.append((q[1] - q[3] / 2, q[1] + q[3] / 2, q[2], q[2] + q[4]))
                if q[0] == 'd': H.append((q[1] - .5, q[1] + .5, 0, 2.13))
                if q[0] == 'g': H.append((q[1] - q[2] / 2, q[1] + q[2] / 2, -.25, 2.25))
            lo = -.9 if z0 == 0 else z0; f.wall(wall, 0, f.w, lo, h, H)
            if stone and z0 == 0:
                sh, us = stone[1], sorted([(a, b) for a, b, c, d in H if c < stone[1]]); a = -.05
                for p, q in us + [(f.w + .05, 0)]:
                    if p > a + .05: f.box(a, p, -.02, .075, -.9, sh, stone[0], .02); f.box(a, p, -.02, .12, sh, sh + .06, 'stonetrim', .01); s.lod or snow_slab(s.col, f.T((a + p) / 2, .08, sh + .06), p - a, .10, .05, .06, s.seed + p, .02)
                    a = q
                for p, q, b_ in [(H_[0], H_[1], H_[2]) for H_ in H if .3 < H_[2] < sh]: f.box(p - .055, q + .055, -.02, .072, -.9, b_ - .1, stone[0], .02)
            if gb:
                g = next((q for q in o if q[0] == 'G'), None); gm = gable or wall; c = f.w / 2; top = lambda u: h + pitch * (c - abs(u - c)) - .02
                if g: _, gz, gw, gh = g[:4]; a, b = c - gw / 2, c + gw / 2; f.prof(gm, [(0, h), (a, top(a))], h - .0); f.prof(gm, [(b, top(b)), (f.w, h)], h); f.box(a, b, -.3, 0, h, h + gz, gm, 0); f.prof(gm, [(a, max(top(a), h + gz + gh + .01)), (c, top(c)), (b, max(top(b), h + gz + gh + .01))], h + gz + gh); s.window(f, c, h + gz, gw, gh, g[4] if len(g) > 4 else 2)
                else: f.prof(gm, [(0, h), (c, top(c)), (f.w, h)], h)
                if gable: f.box(-.01, f.w + .01, -.02, .05, h - .10, h + .10, s.trim)
            if corner: [f.box(a, b, -.05, .028, max(lo, stone[1] + .07 if stone else lo), h, s.trim) for a, b in ((0, .13), (f.w - .13, f.w))]
            for q in o: s.opening(f, q)
            out[sd] = f
        s.roof(r, h, ridge, pitch, over, rake, ends, snow, lights); return out
    def window(s, f, u, z, w, h, cols=2):
        k = 2 if s.R.random() > s.on else s.R.choice((0, 0, 1, 1, 3)); sash(f, u, z, w, h, s.trim, rec=.09, lit=k, cols=cols, t=.055, blind=1. if k == 2 else .3 if s.lod else .10, meet=cols < 3); casing(f, u, z, w, h, s.trim, wd=.11)
        if s.lod == 0 and k != 2: s.furnish(f, u, z, w, h)
        if s.lod and k != 2 and z < 2 and s.R.random() < .5: l = light(s.col, f.P(u, .3, z + h * .6), 34 * w, w, (1, .60, .29), rot=f.M.to_3x3().to_4x4() @ Matrix.Rotation(math.radians(62), 4, 'X'), sy=h); l.visible_camera = l.visible_glossy = False
        if k != 2 and s.lod == 0: l = light(s.col, f.P(u, .12, z + h * .55), 11 * w * h, w * .8, (1, .60, .29), rot=f.M.to_3x3().to_4x4() @ Matrix.Rotation(math.radians(72), 4, 'X'), sy=h * .7); l.visible_camera = l.visible_glossy = False
    def furnish(s, f, u, z, w, h):
        """What one makes out through a lit window from the street: a lamp, a picture, the back of a sofa, books, a plant."""
        r = random.Random(round(u * 91 + z * 37 + w * 11) + s.seed); a, c = u - w / 2, u + w / 2; y0, y1 = -1.16, -.62; dk = plain((.07, .035, .02), .6); tone = lambda: plain(r.choice(((.25, .05, .04), (.05, .10, .12), (.30, .22, .13), (.10, .12, .07), (.16, .10, .08))), .85)
        if h > 1.2: f.box(a - .1, a + w * r.uniform(.5, .75), y0 + .12, y1, z - .19, z + r.uniform(.12, .28), tone(), .06)                         # sofa or chair backs
        x = c - w * r.uniform(.14, .26) if r.random() < .6 else a + w * r.uniform(.14, .26); t = z + h * r.uniform(.34, .46); f.box(x - .16, x + .16, y0 + .1, y1 + .1, z - .19, z + .02, dk, .01); f.box(x - .025, x + .025, y1 - .12, y1 - .07, z + .02, t, plain((.45, .30, .12), .35, .8), .008); n = 12; X = f.X(x); f.b.mesh([(X + q * math.cos(i * 2 * PI / n), y1 - .095 + q * math.sin(i * 2 * PI / n), t + e) for q, e in ((.135, 0), (.085, .21)) for i in range(n)], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], dim(glow((1, .60, .27), 5.5)))
        if w > 1.2: q = a + w * r.uniform(.3, .6) if x > u else c - w * r.uniform(.3, .6); pw = r.uniform(.17, .28); f.box(q - pw, q + pw, y0, y0 + .03, z + h * .48, z + h * .48 + pw * 1.5, dk, .005); f.box(q - pw + .04, q + pw - .04, y0 + .032, y0 + .036, z + h * .48 + .04, z + h * .48 + pw * 1.5 - .04, tone(), 0)
        if w > 1.7:                                          # a bookcase at the side
            q = a - .02 if x > u else c - .42; f.box(q, q + .44, y0, y0 + .24, z - .19, z + h * .92, dk, .005)
            for i in range(4):
                zz, xx = z - .1 + i * h * .25, q + .03
                while xx < q + .38: d = r.uniform(.02, .05); f.box(xx, xx + d, y0 + .1, y0 + .26, zz, zz + r.uniform(.14, .23), tone(), 0); xx += d + .003
    def opening(s, f, q):
        if q[0] == 'w': s.window(f, *q[1:])
        if q[0] == 'd':
            u, c = q[1], q[2]; D = scanmat('wood_peeling_paint_weathered', c, keep=.08, bump=.25, dist=.004); [f.box(a, b, -.16, .03, 0, 2.13, s.trim) for a, b in ((u - .62, u - .5 + .02), (u + .5 - .02, u + .62))]; f.box(u - .66, u + .66, -.16, .045, 2.11, 2.28, s.trim); f.box(u - .5, u + .5, -.15, -.1, 0, 1.12, D); f.box(u - .5, u - .30, -.15, -.1, 1.12, 2.13, D); f.box(u + .30, u + .5, -.15, -.1, 1.12, 2.13, D); f.box(u - .5, u + .5, -.15, -.1, 1.88, 2.13, D)
            [f.box(u + a, u + a + .30, -.1, -.085, .22, .92, D) for a in (-.36, .06)]; f.b.quad([(f.X(u + a), -.13, zz) for a, zz in ((.3, 1.12), (-.3, 1.12), (-.3, 1.88), (.3, 1.88))], dim(glow((1, .56, .24), 1.5))); f.box(u + .40, u + .44, -.1, -.03, .95, 1.10, plain((.6, .45, .2), .3, 1)); f.box(u - .55, u + .55, -.3, .12, -.09, .0, s.trim)
            if s.lod == 0: ST.wreath(s.col, f.M @ TRS(f.X(u), -.05, 1.48, PI), .20)
            s.sconce(f, u + .92, 1.75)
        if q[0] == 'g':
            u, w, c = q[1:4]; D = scanmat('wood_peeling_paint_weathered', c, keep=.08, bump=.25, dist=.004); a = u - w / 2; f.box(a - .13, a, -.18, .035, -.25, 2.25, s.trim); f.box(a + w, a + w + .13, -.18, .035, -.25, 2.25, s.trim); f.box(a - .18, a + w + .18, -.18, .05, 2.25, 2.45, s.trim); n = max(2, round(w / .62)); f.box(a, a + w, -.2, -.14, -.3, 2.25, D)
            for i in range(n):
                p = a + w * i / n
                for j in range(3): f.box(p + .05, p + w / n - .05, -.15, -.12, -.18 + j * .62, .32 + j * .62, D)
                f.b.quad([(f.X(uu), -.13, zz) for uu, zz in ((p + w / n - .08, 1.74), (p + .08, 1.74), (p + .08, 2.12), (p + w / n - .08, 2.12))], plain((.02, .025, .035), .08, coat=.5)); f.box(p + .05, p + w / n - .05, -.15, -.128, 1.68, 1.74, D)
            [s.sconce(f, a + e, 1.9) for e in ((-.42, w + .42) if w > 3 else (-.42,))]
    def sconce(s, f, u, z, e=16):
        """Lantern beside a door, with a real lamp in it."""
        m = plain((.02, .02, .02), .4, .5); f.box(u - .05, u + .05, 0, .03, z - .1, z + .16, m); f.box(u - .015, u + .015, .02, .14, z + .13, z + .16, m); f.box(u - .075, u + .075, .065, .215, z + .10, z + .13, m); f.box(u - .06, u + .06, .08, .20, z - .13, z - .11, m); f.box(u - .045, u + .045, .095, .185, z - .11, z + .10, dim(glow((1, .62, .30), 14))); l = light(s.col, f.P(u, .34, z), e, .05, (1, .60, .28), 'POINT'); l.visible_camera = False
    def roof(s, r, h, ridge, pitch, over, rake, ends, snow, lights):
        x0, x1, y0, y1 = r; c, w, v0, v1 = ((x0 + x1) / 2, x1 - x0, y0, y1) if ridge == 'y' else (-(y0 + y1) / 2, y1 - y0, x0, x1); W = w / 2 + over; zr = h + pitch * w / 2; ze = h - pitch * over; th = .17; T = Matrix.Translation((c, 0, 0)) if ridge == 'y' else Matrix.Translation((0, -c, 0)); a0, a1 = v0 - (rake if ends in ('both', 'lo') else -.02), v1 + (rake if ends in ('both', 'hi') else -.02); L = lambda u, v, z: (c + u, v, z) if ridge == 'y' else (v, -c - u, z)
        V = [L(u, v, z) for v in (a0, a1) for u, z in ((-W, ze), (0, zr), (W, ze), (W, ze + th), (0, zr + th), (-W, ze + th))]; fc = [(0, 1, 7, 6), (1, 2, 8, 7), (3, 4, 10, 9), (4, 5, 11, 10), (2, 3, 9, 8), (5, 0, 6, 11), (1, 0, 5, 4), (2, 1, 4, 3), (6, 7, 10, 11), (7, 8, 9, 10)]; fc = fc if ridge == 'y' else [q[::-1] for q in fc]; s.b.mesh(V, [q[::-1] for q in fc], s.soff)
        def bar(u0, v0_, z0, u1, v1_, z1, z2=None):
            p = [L(u, v, z) for u, z in ((u0, z0), (u1, z0), (u1, z1), (u0, z1)) for v in (v0_, v1_)]; q = [(0, 2, 3, 1), (2, 4, 5, 3), (4, 6, 7, 5), (6, 0, 1, 7), (0, 6, 4, 2), (1, 3, 5, 7)]; s.b.mesh(p, q if ridge == 'x' else [i[::-1] for i in q], s.trim, .004)
        for g in (-1, 1):                                    # fascia at the eaves, boards up the rakes
            a, b = sorted((g * (W - .004), g * (W + .032))); bar(a, a0 - .02, ze - .05, b, a1 + .02, ze + th + .012)
            for v, on, o in ((a0, ends in ('both', 'lo'), -1), (a1, ends in ('both', 'hi'), 1)):
                if on: p = [L(g * u, vv, z) for vv in (v - .003 * o, v + .035 * o) for u, z in ((0, zr - .07), (W, ze - .07), (W, ze + th + .01), (0, zr + th + .01))]; s.b.mesh(p, [q if (g * o > 0) == (ridge == 'x') else q[::-1] for q in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (3, 2, 6, 7), (1, 5, 6, 2), (0, 3, 7, 4))], s.trim, .004)
        if snow: roofsnow(s.col, s.M @ T, W, a0, a1, zr + th, pitch, ridge, snow, .13 if s.lod == 0 else .3, s.seed + x0 * .3 + h)
        E = [(s.P(*L(g * (W + .05), a0, ze - .03)), s.P(*L(g * (W + .05), a1, ze - .03))) for g in (-1, 1)]; [icicles(s.col, a, b, 2.2 if s.lod else 4, .42) for a, b in E]
        if lights and s.lights:
            q = []; [q.extend(along(a, b, .30 if not s.lod else .45)) for a, b in E]
            for v, on, o in ((a0, ends in ('both', 'lo'), -1), (a1, ends in ('both', 'hi'), 1)):
                if on: q += [p for g in (-1, 1) for p in along(s.P(*L(g * (W + .02), v + .06 * o, ze - .04)), s.P(*L(0, v + .06 * o, zr - .04)), .30 if not s.lod else .45)]
            bulbs(s.col, q, s.lights, .026 if not s.lod else .034)
    def porch(s, f, u0, u1, dep, top=2.42, drop=.62, posts=3, step=None, rail=True, m=None, base=None, garland_=False, e=30):
        """Covered porch on wall frame f: deck, posts, railing, shed roof with its load of snow, steps, a ceiling lamp."""
        base = base or fieldstone(); m = Mt(m or s.trim); wd = scanmat('dark_wooden_planks', (.36, .30, .24), keep=.4); b = f.box; b(u0, u1, .004, dep, -.10, -.012, wd, .004); b(u0 + .05, u1 - .05, .004, dep - .06, -.95, -.10, base, .01); w = u1 - u0; P = [u0 + .09 + (w - .18) * i / (posts - 1) for i in range(posts)]
        for p in P: b(p - .08, p + .08, dep - .22, dep - .06, 0, top, m); b(p - .11, p + .11, dep - .25, dep - .03, 0, .16, m); b(p - .11, p + .11, dep - .25, dep - .03, top - .14, top, m); [poly(f, [(p + q * .08, top - .02), (p + q * .08, top - .45), (p + q * .45, top - .02)][::q], dep - .18, dep - .10, m) for q in (-1, 1) if u0 < p + q * .45 < u1]
        b(u0 - .02, u1 + .02, dep - .24, dep - .04, top, top + .2, m); z1 = top + .2 + drop; y1 = dep + .32; z0 = top + .2 - .32 * drop / dep + .03
        X = f.X; V = [(X(u), y, z) for u in (u0 - .28, u1 + .28) for y, z in ((.004, z1), (y1, z0), (y1, z0 + .13), (.004, z1 + .13))]; f.b.mesh(V, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3)], s.soff); b(u0 - .30, u1 + .30, y1 - .004, y1 + .03, z0 - .06, z0 + .145, s.trim); ln = math.hypot(y1, z1 - z0); snow_slab(s.col, f.T((u0 + u1) / 2, y1 / 2 + .03, (z0 + z1) / 2 + .13) @ Matrix.Rotation(math.atan2(z1 - z0, y1), 4, 'X'), w + .56, ln - .02, .36, .09 if not s.lod else .2, s.seed + u0, .07); icicles(s.col, f.P(u0 - .28, y1 + .02, z0 - .05), f.P(u1 + .28, y1 + .02, z0 - .05), 4, .38)
        if s.lights: bulbs(s.col, along(f.P(u0 - .3, y1 + .055, z0 + .03), f.P(u1 + .3, y1 + .055, z0 + .03), .30), s.lights, .026)
        sw = 1.5; step = (P[0] + P[1]) / 2 if step is None else step
        if rail:
            for a, c in zip(P, P[1:]):
                if a < step < c: continue
                b(a, c, dep - .19, dep - .09, .92, .98, m, .006); b(a, c, dep - .165, dep - .115, .12, .17, m, 0); n = int((c - a - .16) / .125); [b(a + .08 + (c - a - .16) * (i + .5) / n - .017, a + .08 + (c - a - .16) * (i + .5) / n + .017, dep - .157, dep - .123, .17, .92, m, 0) for i in range(n)]; s.lod or snow_slab(s.col, f.T((a + c) / 2, dep - .14, .98), c - a - .18, .10, .08, .05, a, .015)
                if garland_: ST.garland(s.col, f.P(a + .08, dep - .06, .97), f.P(c - .08, dep - .06, .97), .10, 13, .11)
        for i in range(3): b(step - sw / 2, step + sw / 2, dep + .002 + i * .29, dep + .31 + i * .29, -.95, -.17 - .16 * i, wd, .008)
        q = f.P((u0 + u1) / 2, dep * .5, top + .12); bulbs(s.col, [q], [(1, .64, .32)], .07); l = light(s.col, q - Vector((0, 0, .16)), e, .12, (1, .62, .31), 'POINT'); l.visible_camera = False; snow_slab(s.col, f.T((u0 + u1) / 2, dep - .02, -.012), w - .1, .3, .10, .07, s.seed + 9, .0)
    def chimney(s, x, y, top, w=.75, d=.55, m=None, z=1.):
        m = m or fieldstone()
        s.b.box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, top, Mt(m), .02); s.b.box(x - w / 2 - .07, x + w / 2 + .07, y - d / 2 - .07, y + d / 2 + .07, top, top + .1, Mt('stonetrim'), .015); s.b.box(x - .13, x + .13, y - .13, y + .13, top + .1, top + .42, plain((.05, .05, .05), .5, .6)); snow_slab(s.col, s.M @ TRS(x, y, top + .1), w + .14, d + .14, .22, .06, x, .03); snow_slab(s.col, s.M @ TRS(x, y, top + .42), .3, .3, .1, .04, y, .02)
    def done(s): s.b.finish(); [f.done() for f in s.F]
def base_z(q, lift=.48): return float(np.median(datum(q[:, 1], q[:, 0])[0])) + lift
@once
def table(): return {k: min(te.foot(), key=lambda e: np.hypot(*(e[0].mean(0) - c)))[0] for k, c in dict(next=(525, -387), cabin=(573, -380), barn=(573, -422), court=(567, -446), lodge=(477, -401), shed=(473, -422), far8a=(623, -378), corner=(498, -334), n23=(514, -334), n14=(528, -336), n16=(567, -338), bend=(438, -335), n25=(461, -313)).items()}

def nextdoor(col):
    """Centre of the opening picture: a steep-roofed mountain cottage, stone below and cedar above, next to the opening cottage."""
    q = table()['next']; z = base_z(q); h = House(col, z, seed=11, trim=(.13, .085, .055), roof=(.16, .09, .05), lights=WHITE); st = (fieldstone(), .95); W = clap((.36, .19, .09), .16); sh = 'shake'
    a = h.wing((-395.2, -385.7, 516.95, 524.6), 2.95, 'x', 1.02, W, sh, dict(E=[('w', 3.4, .85, 2.0, 1.45, 3), ('G', .75, 1.5, 1.5, 3)]), over=.38, stone=st)
    b = h.wing((-389.6, -381.75, 523.4, 535.6), 2.95, 'y', .95, W, sh, dict(E=[('d', 1.25, (.10, .20, .17)), ('w', 4.55, .8, 2.1, 1.5, 3), ('w', 9.2, .8, 2.7, 1.5, 4)], S=[('w', 2.2, .9, 1.2, 1.35), ('w', 5.4, .9, 1.2, 1.35), ('G', .8, 1.3, 1.3)]), stone=st)
    d = h.wing((-386.5, -381.72, 530.8, 534.4), 4.8, 'x', 1., W, sh, dict(E=[('w', 1.8, 3.62, 1.9, 1.05, 3)]), z0=2.7, over=.32, rake=.45, ends='hi', skip='W')
    h.porch(b['E'], .15, 6.2, 2.15, posts=4, m=(.20, .115, .06), garland_=True); h.chimney(-390.6, 526.9, 8.2, 1.25, .8); h.done(); e = b['E']
    c = e.P(9.2, -.75, .75); tr = lib('fir_sapling_medium')['fir_sapling_medium_c_LOD1']; put(col, tr, Matrix.Translation(c - Vector((0, 0, .35))) @ Matrix.Diagonal((.30, .30, .40, 1))); rr = random.Random(4); P = []      # their tree, in the big window
    for i in range(170): u = rr.random() ** 1.3; t = i * 2.4; r = .58 * (1 - u) ** .9; P.append(c + Vector((r * math.cos(t), r * math.sin(t), -.1 + 1.6 * u)))
    bulbs(col, P, [(1, .62, .25), (1, .62, .25), (1, .12, .05), (.15, .5, 1)], .016)
def cabin(col):
    """1920s gable-front cottage in sage clapboard with a full front porch, coloured lights."""
    q = table()['cabin']; h = House(col, base_z(q), seed=21, trim=(.74, .72, .66), lights=XM); W = clap((.24, .31, .24)); a = h.wing((-386.0, -376.4, 568.1, 577.7), 3.05, 'x', .92, W, 'shake2', dict(E=[('w', 1.9, .75, 1.3, 1.55), ('d', 4.6, (.30, .035, .03)), ('w', 7.4, .75, 1.6, 1.55, 2), ('G', .9, 1.7, 1.45, 2)], N=[('w', 2.5, .9, 1.1, 1.4), ('w', 6.5, .9, 1.1, 1.4)], S=[('w', 5, .9, 1.1, 1.4)]))
    h.porch(a['E'], .1, 9.5, 2.0, posts=5, step=4.75); h.chimney(-382.5, 571.2, 7.6, .7, .6, 'red'); h.done(); g = House(col, base_z(q) - .25, seed=22, trim=(.74, .72, .66), lights=XM); g.wing((-389.5, -381.2, 580.4, 585.0), 2.65, 'x', .8, W, None, dict(E=[('g', 2.3, 2.8, (.70, .68, .62))])); g.done()
def lodge(col):
    """Newer timber and stone house on the bend of the road; three wings round a court, turned 21.7 degrees."""
    q = table()['lodge']; u = Vector((21.1, 8.4, 0)).normalized(); v = Vector((-u.y, u.x, 0)); M = Matrix(((u.x, v.x, 0, -407.5), (u.y, v.y, 0, 466.2), (0, 0, 1, 0), (0, 0, 0, 1)))
    h = House(col, base_z(q), M, seed=31, trim=(.15, .10, .07), roof=(.15, .09, .055), lights=WHITE); st = (fieldstone(), 1.25); W = scanmat('weathered_plank_siding', (.40, .23, .12), keep=.35, bump=.8); D = clap((.15, .16, .16), .18)
    m = h.wing((0, 22.7, 0, 10.1), 4.9, 'x', .70, W, D, dict(E=[('w', 2.3, .8, 1.7, 1.6, 2), ('w', 6.4, .8, 2.6, 1.7, 4), ('w', 2.3, 3.2, 1.4, 1.35, 2), ('w', 6.4, 3.2, 2.0, 1.35, 3), ('G', .7, 1.7, 1.3, 3)], S=[('d', 12.7, (.30, .10, .04)), ('w', 9.3, .8, 2.0, 1.6, 3), ('w', 16.0, .8, 1.6, 1.6, 2), ('w', 9.3, 3.2, 1.5, 1.35, 2), ('w', 12.7, 3.2, 1.5, 1.35, 2), ('w', 16.0, 3.2, 1.5, 1.35, 2)], N=[('w', u, z, 1.5, 1.45, 2) for u in (2.5, 7, 11.5, 16, 20) for z in (.8, 3.2)], W=[('w', 3.7, .8, 1.8, 1.6, 3), ('w', 6.6, 3.2, 1.6, 1.35, 2)]), stone=st, over=.6, rake=.65)
    r = h.wing((15.8, 22.1, 4, 13.8), 4.9, 'y', .9, D, W, dict(E=[('w', 7.9, .8, 1.7, 1.6, 2), ('w', 7.9, 3.2, 1.4, 1.35, 2)], S=[('w', 3.15, .8, 2.8, 1.7, 4), ('w', 3.15, 3.2, 2.2, 1.4, 3), ('G', .7, 1.4, 1.2, 2)], W=[('w', 2.0, .8, 1.2, 1.6, 2)]), over=.42, rake=.6, ends='hi', skip='N', stone=st); l = h.wing((-1.7, 4.7, 7.5, 20.4), 3.1, 'y', .85, W, D, dict(E=[('w', 5.5, .8, 1.5, 1.45, 2), ('w', 10, .8, 1.5, 1.45, 2)], W=[('w', 4, .8, 1.5, 1.45, 2)], S=[('g', 3.2, 4.4, (.22, .13, .075)), ('G', .7, 1.3, 1.2, 2)]), over=.5, ends='hi', skip='N', stone=st)
    [h.sconce(m['E'], u, 2.0, 24) for u in (4.4, 8.9)]; [h.sconce(r['S'], u, 2.0, 20) for u in (.7, 5.6)]; h.porch(m['S'], 7.6, 17.6, 1.8, posts=5, step=12.7, top=2.5, drop=.5, m=(.22, .13, .07)); h.chimney(9.0, 3.0, 9.4, 1.3, .9); h.done()
def bend(col):
    """Cottage under the flight path, seen mostly from above."""
    q = table()['bend']; u = Vector((-331.8 + 342.6, 431.3 - 434.5, 0)).normalized(); v = Vector((-u.y, u.x, 0)); M = Matrix(((u.x, v.x, 0, -342.6), (u.y, v.y, 0, 434.5), (0, 0, 1, 0), (0, 0, 0, 1))); h = House(col, base_z(q), M, seed=41, trim=(.72, .70, .65), lights=GOLD); W = clap((.40, .10, .07)); a = h.wing((0, 11.0, .3, 9.2), 3.0, 'x', .85, W, 'shake', dict(W=[('w', 2.2, .8, 1.3, 1.5), ('d', 5.0, (.62, .58, .48)), ('w', 7.4, .8, 1.2, 1.5), ('G', .8, 1.6, 1.4)], S=[('w', 3, .8, 1.2, 1.4), ('w', 8, .8, 1.6, 1.4, 3)], N=[('w', 3.2, .8, 1.6, 1.4, 3), ('w', 8, .8, 1.2, 1.4)]))
    h.wing((6.0, 14.2, 3.0, 8.0), 2.8, 'x', .8, W, 'shake', dict(E=[('w', 2.5, .8, 1.6, 1.4, 3)]), ends='hi', skip='W'); h.porch(a['W'], .2, 8.6, 1.9, posts=4, step=4.8); h.chimney(6.2, 3.2, 7.3, .75, .6, 'red'); h.done()
WALLS = [((.30, .33, .34), (.72, .71, .67)), ((.44, .36, .22), (.72, .70, .62)), ((.17, .21, .26), (.70, .70, .68)), ((.33, .10, .07), (.70, .67, .60)), ((.58, .56, .50), (.16, .20, .19)), ((.27, .16, .09), (.12, .08, .055)), ((.20, .26, .21), (.70, .68, .60)), ((.62, .60, .56), (.24, .05, .04))]
def plainhome(col, q, i, lod=1, front=None):
    """A believable cottage on any footprint: gabled main roof on its smallest rectangle, porch and door towards the road."""
    A = .5 * abs(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])); P, X, Y, w, l, Ar = te.rect(q[:, ::-1]); rr = random.Random(i * 13 + 5); X, Y, P = np.asarray(X, float), np.asarray(Y, float), np.asarray(P, float)
    if X[0] * Y[1] - X[1] * Y[0] < 0: P = P + X * w; X = -X
    M = Matrix(((X[0], Y[0], 0, P[0]), (X[1], Y[1], 0, P[1]), (0, 0, 1, 0), (0, 0, 0, 1))); g = float(np.median(te.H(q[:, 0], q[:, 1]))); c, t = WALLS[i % len(WALLS)]; small = A < 45; big = A > 260; li = None if small or rr.random() < .35 else rr.choice((WHITE, GOLD, XM)); h = House(col, g + (.25 if small else .48), M, 50 + i, t, lights=li, lod=lod, glow_=.7); W = clap(c) if rr.random() < .7 else scanmat('weathered_plank_siding', c, keep=.3, bump=.8); e = 2.5 if small else 5.3 if big else rr.choice((3.0, 3.1, 4.2)); pt = rr.uniform(.66, .95) if w < 11 else .56; in_ = .12; op = {}; st = (fieldstone(), rr.uniform(.6, .75)) if not small and rr.random() < .45 else None
    front = front or facing(q)[4]
    for k in 'EWSN':
        L = l if k in 'EW' else w; n = max(1, int(L / 3.1)); us = [L * (j + .5) / n for j in range(n)]
        if small: op[k] = [('g', L / 2, min(2.6, L - 1.2), t)] if k == front and L > 3.6 else []; continue
        o = [('w', u + rr.uniform(-.35, .35), .8, rr.choice((.9, 1.1, 1.3, 1.7)), 1.45, 2) for u in us]
        if k == front: o[len(o) // 2] = ('d', us[len(o) // 2], rr.choice(((.28, .03, .03), (.05, .12, .10), (.06, .09, .20), (.30, .16, .07))))
        if k != front and len(o) > 2: o.pop(rr.randrange(len(o)))
        if e > 3.9: o += [('w', u, 2.75, rr.choice((.9, 1.1)), 1.05 if e < 5 else 1.4, 2) for u in us if rr.random() < .85]
        if k in 'NS' and w > 6: o.append(('G', .6, 1.2, 1.1, 2))
        op[k] = o
    f = h.wing((in_, w - in_, in_, l - in_), e, 'y', pt, W, 'shake' if rr.random() < .3 and not small else None, op, snow=.42, stone=st, corner=not small)
    side = 'W' if front == 'W' else 'E'
    if not small and l > 9 and pt * w / 2 > 2.95:                  # gabled dormers break up the long roofs
        for c_ in ((.24, .76) if l > 17 else (.5,)):
            y = l * c_; h.wing((w / 2, w - in_ + .03, y - 1.55, y + 1.55) if side == 'E' else (in_ - .03, w / 2, y - 1.55, y + 1.55), e + 1.7, 'x', .75, 'shake' if rr.random() < .5 else W, None, {side: [('w', 1.55, e + .72, 1.5, .85, 2)]}, z0=e - .25, over=.28, rake=.38, ends='hi' if side == 'E' else 'lo', skip='W' if side == 'E' else 'E', corner=False, snow=.36)
    if not small:
        fr = f[front]; u = [o[1] for o in op[front] if o[0] == 'd'][0]; a, b = max(.1, u - rr.uniform(1.6, 3)), min(fr.w - .1, u + rr.uniform(1.6, 3)); h.porch(fr, a, b, 1.7, posts=3 if b - a > 4 else 2, step=u if b - a <= 4 else None, rail=False, e=22); h.chimney(w * (.3 if side == 'E' else .7), l * rr.uniform(.25, .7), e + pt * w / 2 + .75, .7, .6, rr.choice(('red', fieldstone())))
    h.done()
SPECIAL = ('next', 'cabin', 'lodge', 'bend')
def kept():
    """Footprints inside NOTREES that stay with terrain.py."""
    a, b, c, d = NOTREES; mine = lambda c_: any(e[0] < c_[0] < e[1] and e[2] < c_[1] < e[3] for e in EXCLUDE); return [q for q, _ in te.foot() if a - 5 < q[:, 0].mean() < b + 5 and c - 5 < q[:, 1].mean() < d + 5 and not mine(q.mean(0)) and not te.modelled(q)]
EXCLUDE = [(340., 640., -475., -285.)]
def homes(col, only=None):
    """Every real footprint inside EXCLUDE except that plot. only: names or indices, for quick looks."""
    T = table(); sp = {tuple(T[k].mean(0)) for k in SPECIAL}; [f(col) for k, f in dict(next=nextdoor, cabin=cabin, lodge=lodge, bend=bend).items() if only is None or k in only]; n = 0
    for i, (q, _) in enumerate(te.foot()):
        c = q.mean(0)
        if te.modelled(q) or not any(e[0] < c[0] < e[1] and e[2] < c[1] < e[3] for e in EXCLUDE) or isl(q) or tuple(c) in sp or (only is not None and i not in only): continue
        A = .5 * abs(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]))
        if A < 9: continue
        plainhome(col, q, i); n += 1
    ST.MERGE.flush(col); snowy(); return n
FIRMATS = ('fir_tree_01_twig', 'fir_tree_01_bark', 'fir_tree_01_dead_branches', 'fir_sapling_medium_twigs', 'fir_sapling_medium_branches')
def snowy():
    """Snow on the scanned firs. West of x = -285, where they are seen from 20 to 60 m, it lies in clumps of a bough's size: snow that
    follows single needles, as on the trees by the avenue, turns to grey sparkle at that distance and flickers when the camera moves."""
    ST.snowify(list(FIRMATS))
    for m in bpy.data.materials:
        if not m.name.startswith(FIRMATS) or m.get('clumped'): continue
        b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None); c = b and b.inputs['Base Color']
        if not c or not c.links or c.links[0].from_node.type != 'MIX': continue
        N = Net(m.node_tree); near = c.links[0].from_socket; q = near.node.inputs[6]; raw = q.links[0].from_socket if q.links else tuple(q.default_value); g = N.n('NewGeometry').outputs['Position']; x, y, z = N.n('SeparateXYZ', Vector=g).outputs
        up = N.m('ABSOLUTE', N.n('SeparateXYZ', Vector=N.n('NewGeometry').outputs['True Normal']).outputs[2]); lay = N.noise(1., 3, .5, N.n('Mapping', Vector=g, Scale=(1.5, 1.5, 3.4)).outputs[0]); f = N.m('MULTIPLY', N.step(N.m('ADD', lay, N.m('MULTIPLY', up, .07)), .50, .60), .80)
        far = N.mix(f, N.mix(1., raw, (.62, .70, .66, 1), 'MULTIPLY'), (.80, .85, .94, 1)); m.node_tree.links.new(N.mix(N.step(x, -285., -284.), far, near), c); m['clumped'] = 1

# ---- trees ----------------------------------------------------------------------------------------------------------
def barkm(kind):
    def f(N):
        g = N.n('TexCoord').outputs['Object']
        if kind == 'aspen': c, r, b = scan(N, 'bark_willow', .8, .3, .004); n = N.noise(1., 5, .7, N.n('Mapping', Vector=g, Scale=(5., 5., 22.)).outputs[0]); eye = N.step(N.noise(1., 2, .5, N.n('Mapping', Vector=g, Scale=(7., 7., 3.4)).outputs[0]), .66, .72); base = N.mix(N.m('MAXIMUM', N.step(n, .60, .68), eye), (.50, .50, .43, 1), (.05, .045, .04, 1))
        else: c, r, b = scan(N, 'bark_willow', .9, 1., .025); base = N.mix(1., c, (.80, .72, .64, 1), 'MULTIPLY')
        N.out(snow_layer(N, principled(N, Base_Color=base, Roughness=.88, Normal=b), .80, .15))
    return mat(f'aspenbark{kind}', f)
def treemesh(kind, v):
    """Bare broadleaf tree down to the twigs, with a line of snow along the upper side of each branch. kind: cotton, aspen or shrub."""
    r = np.random.default_rng(dict(cotton=300, aspen=400, shrub=500)[kind] + v); k = Mk(); bark, sn = barkm('aspen' if kind == 'aspen' else 'cotton'), SNOW(); UP = np.array((0, 0, 1.))
    def limb(p, d, L, r0, r1, n, wob, up, sides):
        P = [np.array(p, float)]; d = np.array(d, float) / np.linalg.norm(d)
        for i in range(n): d = d + r.normal(0, wob, 3) + UP * up; d /= np.linalg.norm(d); P.append(P[-1] + d * L / n)
        p = np.array(P); t = np.linspace(0, 1, n + 1); rr = r0 + (r1 - r0) * t ** .8; k.tube(p, rr, bark, sides)
        if r0 > .008:
            T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); fl = np.clip(1.12 - np.abs(T[:, 2]) * 1.25, 0, 1) * (.7 + .6 * r.random(n + 1)); w = rr * .75 + .007
            if fl.max() > .15: k.tube(p + UP * (rr * .72 + .004)[:, None], np.maximum(.0015, w * fl), sn, 5 if r0 > .03 else 4)
        return p, rr
    at = lambda p, rr, t: (lambda i, f: (p[i] * (1 - f) + p[i + 1] * f, rr[i] * (1 - f) + rr[i + 1] * f, p[i + 1] - p[i]))(*(lambda g: (min(int(g), len(p) - 2), g - min(int(g), len(p) - 2)))(t * (len(p) - 1)))
    def off(d, ang, az): d = d / np.linalg.norm(d); e = np.cross(d, UP if abs(d[2]) < .95 else (1., 0, 0)); e /= np.linalg.norm(e); return d * math.cos(ang) + math.sin(ang) * (math.cos(az) * e + math.sin(az) * np.cross(d, e))
    def twigs(p, rr, L, n, lvl):
        """Side branches of side branches, alternating round the limb."""
        a = r.random() * 6
        for j in range(n):
            t = .16 + .82 * (j + r.random() * .7) / n; o, w, d = at(p, rr, t); l = L * (.62 - .34 * t) * r.uniform(.7, 1.25); thin = lvl == 0; q, wq = limb(o, off(d, r.uniform(.40, .85), a + j * 2.4 + r.normal(0, .3)), l, max(.0035, w * (.55 if lvl else .6)), .0022 if thin else .0045, 2 if thin else 3 + lvl, .12, .05, 3 if thin else 4 + lvl)
            if lvl: twigs(q, wq, l, (9, 11, 12)[lvl - 1] if l > .45 else 5, lvl - 1)
    if kind == 'cotton':
        H = (14., 12.5, 15.)[v % 3]; f0 = (2.9, 2.4, 3.4)[v % 3]; r0 = .30 * H / 14; k.tube([(0, 0, -.5), (0, 0, 0), (0, 0, .25), (0, 0, .7)], [r0 * 1.7, r0 * 1.5, r0 * 1.2, r0 * 1.05], bark, 14); p, rr = limb((0, 0, .65), (r.normal(0, .06), r.normal(0, .06), 1), f0, r0 * 1.05, r0 * .85, 6, .04, .05, 14); n = 6 + v % 2; az = r.random() * 6
        for i in range(n): o, w, d = at(p, rr, .99 if i < n - 1 else .7); th = .12 if i == 0 else r.uniform(.35, .75); a = az + i * 2 * PI / (n - 1); q, wq = limb(o - np.array((0, 0, .15)), (math.cos(a) * math.sin(th), math.sin(a) * math.sin(th), math.cos(th)), (H - f0) * (.95 if i == 0 else r.uniform(.70, .9)), w * (.66 if i == 0 else .5), .02, 10, .085, .05, 9); twigs(q, wq, (H - f0) * .60, 13, 2)
    elif kind == 'aspen':
        H = (10.5, 9., 11.5, 8.)[v % 4]; r0 = .012 * H; p, rr = limb((0, 0, -.4), (r.normal(0, .05), r.normal(0, .05), 1), H + .4, r0 * 1.1, .012, 14, .022, .03, 10); a = r.random() * 6
        for j in range(24): t = .34 + .64 * (j + r.random() * .6) / 24; o, w, d = at(p, rr, t); l = H * (.30 - .22 * t) * r.uniform(.7, 1.2); q, wq = limb(o, off(d, r.uniform(.6, 1.0), a + j * 2.4), l, max(.006, w * .42), .004, 5, .09, .06, 5); twigs(q, wq, l, 7, 1)
    else:
        for j in range(26): th = r.uniform(.05, .75); a = j * 2.4; l = r.uniform(.8, 1.5) * (1.1 - .3 * th); q, wq = limb((.12 * math.cos(a), .12 * math.sin(a), -.1), (math.cos(a) * math.sin(th), math.sin(a) * math.sin(th), math.cos(th)), l, .011, .003, 5, .10, .02, 4); twigs(q, wq, l * .8, 7, 0)
    if kind != 'shrub':                                      # snow banked up round the foot, higher on the weather side
        th = np.linspace(0, 2 * PI, 25); f = r.uniform(0, 6); k.grid([[(q * math.cos(b), q * math.sin(b), z * (1 + .45 * math.cos(b - f)) + .035 * pn(np.array([q * 3 * math.cos(b) + v * 9]), np.array([q * 3 * math.sin(b)]), 1., 33)[0] * (e > 0) - .03 * (e == 4)) for b in th] for e, (q, z) in enumerate(((r0 * .8, .42), (r0 * 1.35, .36), (r0 * 2.2, .245), (r0 * 3.8, .155), (r0 * 6.5, .085)))], sn, flip=True)
    me = k.mesh(f'{kind}{v}'); me.attributes.remove(me.attributes['lit']); return me
def straw(col):
    """Dead grass and stalks standing out of the snow: in the corner yard near the first camera position, and along fences and walls."""
    def geo(v):
        g = np.random.default_rng(70 + v); k = Mk(); m = mat('straw', lambda N: N.out(principled(N, Base_Color=N.mix(N.noise(9, 2, .5, N.n('NewGeometry').outputs['Position']), (.20, .13, .065, 1), (.42, .31, .17, 1)), Roughness=.8)))
        for _ in range(34):
            a, L, b = g.uniform(0, 6.3), g.uniform(.22, .62), g.uniform(.08, .5); o = g.normal(0, .07, 2); T = np.linspace(0, 1, 5); P = np.stack([o[0] + math.cos(a) * L * b * T ** 1.8, o[1] + math.sin(a) * L * b * T ** 1.8, L * T * (1 - .25 * b * T) - .1], 1); k.tube(P, .0026 * (1 - .75 * T), m, 3)
            if g.random() < .25: k.tube(P[-1] + np.array([(0, 0, 0), (0, 0, .02), (0, 0, .05)]), (.003, .008, .002), m, 4)
        return k.mesh('straw')
    g = np.random.default_rng(8); C = [(-351.2, 504.6), (-352.6, 503.7), (-350.7, 507.4), (-353.4, 509.6), (-354.8, 503.2), (-349.9, 511.4), (-352.0, 513.2), (-354.9, 515.4), (-371.7, 519.), (-371.7, 522.3), (-371.6, 531.), (-372.4, 540.9), (-370.9, 541.2)]
    for i, (x, y) in enumerate(C):
        for j in range(int(g.integers(2, 6))): a, b = x + g.normal(0, .28), y + g.normal(0, .28); s = g.uniform(.6, 1.1); inst(col, shared(f'straw{(i + j) % 4}', lambda v=(i + j) % 4: geo(v)), Matrix.Translation((a, b, height(a, b))) @ Matrix.Rotation(g.uniform(0, 6), 4, 'Z') @ Matrix.Scale(s, 4))
def soil(x, y): return height(x, y) if RECT[0] < x < RECT[1] and RECT[2] < y < RECT[3] else float(te.H(y, x))
def tree(col, kind, x, y, v=0, s=1., rot=0.): return inst(col, shared((kind, v), lambda: treemesh(kind, v)), Matrix.Translation((x, y, soil(x, y) - .12)) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Scale(s, 4))
def fir(col, x, y, k='a', s=1., rot=0.):
    """Photo-scanned spruce, branched to the ground: tall tree sunk past its bare trunk, a young one as the skirt."""
    z = soil(x, y); wd = dict(a=1.22, b=1.1, c=1.0)[k]; put(col, lib('fir_tree_01')[f'fir_tree_01_{k}_LOD1'], TRS(x, y, z - dict(a=6.4, b=6.2, c=6.2)[k] * s, rot, (s * wd, s * wd, s))); t = lib('fir_sapling_medium')['fir_sapling_medium_a_LOD1']; put(col, t, TRS(x, y, z + 2.3 * s, rot + 2.7, (1.05 * s, 1.05 * s, .72 * s))); put(col, t, TRS(x, y, z - .15, rot + 1, (1.36 * s, 1.36 * s, .8 * s)))
def beyond(col, n=135):
    """Yard trees between the houses the camera flies over next, clear of roofs, roads and the flight path."""
    g = np.random.default_rng(17); F_ = np.concatenate([np.array([(d, s) for s, d in te.resample(np.r_[q, q[:1]], 1.)[0]]) for q in feet((-460, -285, 345, 470))]); RL = cKDTree(np.concatenate(roadlines())); T = [J.camera(t)[0] for t in np.arange(18, 40, .5)] + [J.sleigh(t)[0] for t in np.arange(14, 40, .5)]; got = []
    for _ in range(2600):
        if len(got) >= n: break
        x, y = g.uniform(-455, -285), g.uniform(345, 474); k = g.choice(('cotton', 'aspen', 'fir', 'shrub'), p=(.28, .28, .28, .16)); s = g.uniform(.55, .85) if k == 'cotton' else g.uniform(.6, .95) if k == 'aspen' else g.uniform(.6, 1.15); z = float(te.H(y, x)); top = z + dict(cotton=14.5, aspen=11, fir=9, shrub=1.6)[k] * s; rad = dict(cotton=5.5, aspen=2., fir=2., shrub=.6)[k] * s
        if np.hypot(*(F_ - (x, y)).T).min() < rad * .75 + 1.2 or RL.query((x, y))[0] < 6 or any(math.hypot(x - a[0], y - a[1]) < rad + 1 for a in got) or any(math.hypot(x - p[0], y - p[1]) < rad + 4.4 and p[2] < top + 4.4 for p in T) or any(near_(p, .5, np.array([x]), np.array([y]), 5.)[0][0] < hw + 1.2 for p, hw in paths()): continue
        got.append((x, y)); i = len(got); fir(col, x, y, 'abc'[i % 3], s, i) if k == 'fir' else [tree(col, k, x + a, y + b, (i + j) % 3, s * c, i + j) for j, (a, b, c) in enumerate(((0, 0, 1), (1.4, .8, .85), (-.6, 1.7, .9)) if k == 'aspen' else ((0, 0, 1),))]
COTTON = [(-377.5, 498.2, 0, 1.0, 1.), (-371.6, 553.5, 1, .95, 2.), (-371.8, 562.5, 2, .9, 4.), (-352.2, 536.5, 2, .85, .5), (-352.0, 556., 0, .95, 3.), (-352.3, 578., 1, 1., 5.), (-391., 560., 0, .9, 2.5), (-398., 548., 1, 1.05, .7), (-384., 446., 1, .9, 1.), (-343., 470., 2, .8, 2.), (-412., 497., 0, 1., 4.4), (-372., 604.8, 2, .9, 1.7), (-396., 591., 1, .9, 3.3)]
ASPENS = [(-376.6, 542.8, 0, .8), (-378.2, 544.1, 1, .85), (-377.0, 545.6, 3, .9), (-379.6, 542.6, 2, .7), (-380.2, 545.4, 0, .75), (-387., 496.2, 1, .8), (-385.4, 497.9, 0, .75), (-388.6, 498.2, 3, .9), (-374.4, 588.4, 2, .8), (-375.9, 589.8, 1, .8), (-345., 507., 3, .7), (-380.5, 476.0, 3, .85), (-379.2, 474.2, 1, .7)]
FIRS = [(-399.5, 541.5, 'a', 1.25, 0.), (-404., 533.5, 'c', 1.4, 2.), (-392.5, 551.8, 'b', 1.0, 4.), (-399.5, 498.5, 'b', 1.2, 1.), (-393.5, 582.5, 'c', 1.15, 3.), (-333., 455.5, 'a', .8, 5.)]
BACK = [(-411, 508), (-416, 513), (-410.5, 519), (-418, 521), (-411, 527), (-421, 529), (-413, 535), (-424, 511), (-428, 519), (-409, 545), (-417, 543), (-427, 536), (-432, 527), (-406, 556), (-412, 561), (-437, 512), (-440, 523), (-419, 500), (-428, 497), (-436, 541), (-426, 551), (-402, 596 - 10), (-315, 470), (-322, 490), (-309, 531), (-347, 588), (-402, 443), (-420, 452), (-417, 464), (-440, 470), (-433, 482)]
SHRUBS = [(-380.2, 519.8), (-381.4, 521.6), (-383.9, 518.2), (-379.7, 532.4), (-379.9, 534.4), (-372.9, 575.8), (-373.1, 577.4), (-372.8, 567.9), (-371.4, 528.6), (-376.5, 492.6), (-374.8, 493.8), (-371.2, 491.6)]

# ---- poles, wires, signs, cars --------------------------------------------------------------------------------------
UP_ = [(-370.7, 541.6), (-370.9, 566.8), (-370.8, 591.2), (-371., 626.)]; ALLEY_ = [(-350.6, 543.4), (-326., 543.6), (-300., 543.6)]
def polegeo(t, can):
    k = Mk(); w = mat('polewood', lambda N: (lambda c, r, b: N.out(principled(N, Base_Color=N.mix(1., c, (.62, .50, .40, 1), 'MULTIPLY'), Roughness=.9, Normal=b)))(*scan(N, 'bark_willow', 1.4, .5, .008))); gl = plain((.42, .44, .46), .25, coat=.4); st = plain((.34, .35, .36), .45, .7); k.tube([(0, 0, -.8), (0, 0, 3), (0, 0, 9.6)], (.155, .14, .105), w, 14, cap=True); [k.box(-1.15, 1.15, -.17, -.07, z, z + .12, w) for z in (8.95,)]; [k.tube([(q * .62, -.12, 8.98), (q * .08, -.12, 8.35)], .018, st) for q in (-1, 1)]; k.lathe([(0, 9.6), (.10, 9.6), (.115, 9.66), (.08, 9.76), (0, 9.79)], SNOW(), 10)
    for x in (-1.05, -.45, 1.05): k.lathe([(.02, 0), (.045, .03), (.03, .06), (.05, .09), (.03, .13), (0, .15)], gl, 10, (x, -.12, 9.07)); k.grid([[(x + a, -.12 + .07 * math.cos(b), 9.07 + .012 + .05 * max(0, math.sin(b))) for b in np.linspace(0, PI, 5)] for a in np.linspace(-.2, .2, 3)], SNOW())
    k.box(-.09, .09, -.2, -.11, 6.6, 6.9, st)
    if can: k.lathe([(0, 7.35), (.23, 7.35), (.23, 8.2), (.19, 8.27), (0, 8.29)], plain((.30, .32, .33), .5, .3), 18, (0, .37, 0)); k.lathe([(.23, 8.2), (.24, 8.3), (.16, 8.42), (0, 8.45)], SNOW(), 14, (0, .37, 0)); [k.lathe([(.03, 8.3), (.05, 8.38), (.03, 8.44), (0, 8.56)], gl, 8, (q, .37, 0)) for q in (-.1, .1)]; k.box(-.05, .05, .1, .2, 7.6, 8.0, st)
    t.objects.link(bpy.data.objects.new('utilpole', k.mesh('utilpole')))
def wires(col):
    k = Mk(); m = plain((.02, .02, .022), .6); z = lambda p: float(height(*p)); E = lambda p, u, h: (lambda: None)
    def span(a, b, sag, r): t = np.linspace(0, 1, 15)[:, None]; a, b = np.array(a, float), np.array(b, float); p = a * (1 - t) + b * t; p[:, 2] -= sag * 4 * (t * (1 - t))[:, 0]; k.tube(p, r, m, 4)
    for L, ax in ((UP_, 0), ([UP_[0]] + ALLEY_, 1)):
        for a, b in zip(L, L[1:]):
            za, zb = z(a), z(b)
            for q in (-1.05, -.45, 1.05): e = (q, -.12) if ax == 0 else (.12, q); span((a[0] + e[0], a[1] + e[1], za + (9.2 if ax == 0 or a != UP_[0] else 8.6)), (b[0] + e[0], b[1] + e[1], zb + 9.2), .45, .007)
            span((a[0], a[1] - .2, za + 6.8), (b[0], b[1] - .2, zb + 6.8), .55, .016); span((a[0], a[1] - .2, za + 7.4), (b[0], b[1] - .2, zb + 7.4), .5, .011)
    span((*UP_[0], z(UP_[0]) + 7.3), (-381.9, 534.8, z((-376, 540)) + 6.0), .35, .012); span((*UP_[1], z(UP_[1]) + 7.3), (-376., 573., z((-374, 565)) + 6.8), .2, .012); me = k.mesh('wires'); col.objects.link(bpy.data.objects.new('wires', me))
def streetlight(col, x, y, a, e=520, own=True, reach=2.2):
    """Plain cobra-head lamp on a galvanised pole; a = direction of the arm."""
    z = height(x, y); k = Mk(); g = plain((.30, .31, .32), .42, .8); own and k.tube([(0, 0, -.5), (0, 0, 4), (0, 0, 7.6)], (.095, .08, .06), g, 14, cap=True); k.tube([(0, 0, 7.0), (.5, 0, 7.5), (1.2, 0, 7.75), (reach, 0, 7.82)], .03, g, 8); k.box(reach - .1, reach + .55, -.13, .13, 7.77, 7.87, g); k.lathe([(0, .0), (.12, .0), (.14, .05), (.1, .12), (0, .14)], SNOW(), 10, (reach + .25, 0, 7.86)); k.add([(reach + .08, -.09, 7.765), (reach + .5, -.09, 7.765), (reach + .5, .09, 7.765), (reach + .08, .09, 7.765)], [(0, 3, 2, 1)], dim(glow((1, .74, .46), 40)), flat=True); M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, 'Z'); inst(col, k.mesh('cobra'), M); l = light(col, M @ Vector((reach + .3, 0, 7.6)), e, .16, (1, .70, .42), 'SPOT'); l.data.spot_size = math.radians(150); l.data.spot_blend = .8
def signpost(col, x, y):
    """The street sign: one green blade."""
    z = height(x, y); t = bpy.data.collections.new('tmpsign'); b = Build(col, 'signpost'); b.M = Matrix.Translation((x, y, z)); b.box(-.028, .028, -.028, .028, -.4, 2.525, plain((.36, .37, .38), .4, .8), .004); b.box(-.03, .03, -.016, .016, 2.715, 2.745, plain((.36, .37, .38), .4, .8), .003); g = plain((.012, .15, .07), .4, coat=.2); wh = plain((.85, .87, .88), .5)
    for txt, rz, zz in (('Aspen St', PI / 2, 2.62),):
        w = .82 if len(txt) > 6 else .66; R_ = Matrix.Translation((x, y, z + zz)) @ Matrix.Rotation(rz, 4, 'Z'); b.M = R_; b.box(-w / 2, w / 2, -.006 - .03 * 0, .006, -.1, .1, g, .003); snow_slab(col, R_ @ TRS(0, 0, .1), w, .03, .07, .025, zz, .012)
        for sd in (-1, 1):
            [b.box(-w / 2 + .012, w / 2 - .012, *sorted((sd * .0062, sd * .0075)), q - .003, q + .003, wh, 0) for q in (-.088, .088)]; c = bpy.data.curves.new('t', 'FONT'); c.body = txt; c.size = .155; c.extrude = .0008; c.align_x = c.align_y = 'CENTER'; c.font = bpy.data.fonts.load(os.path.join(A, 'fonts', 'BebasNeue-Regular.ttf'), check_existing=True); c.materials.append(wh); o = bpy.data.objects.new('t', c); o.matrix_world = R_ @ Matrix.Rotation(0 if sd < 0 else PI, 4, 'Z') @ Matrix.Translation((0, -.0075, 0)) @ Matrix.Rotation(PI / 2, 4, 'X'); col.objects.link(o)
    b.finish(); bpy.data.collections.remove(t)
def boxgeo(t, c):
    b = Build(t, 'mailbox'); b.box(-.05, .05, -.05, .05, -.3, 1.02, scanmat('weathered_plank_siding', (.30, .22, .15)), .006); b.box(-.07, .07, -.24, .24, 1.0, 1.04, scanmat('weathered_plank_siding', (.30, .22, .15)), .004); n = 9; o = [(-.09, 0)] + [(-.09 * math.cos(i * PI / (n - 1)), .11 + .09 * math.sin(i * PI / (n - 1))) for i in range(n)] + [(.09, 0)]; m = len(o); b.mesh([(x, y, 1.04 + z) for y in (-.25, .25) for x, z in o], [tuple(range(m)), tuple(range(2 * m - 1, m - 1, -1))] + [(i, m + i, m + (i + 1) % m, (i + 1) % m) for i in range(m)], plain(c, .35, .4), .004); b.box(.092, .1, .02, .035, 1.12, 1.34, plain((.5, .02, .02), .4)); b.box(.092, .1, .035, .10, 1.27, 1.34, plain((.5, .02, .02), .4)); b.finish(); snow_slab(t, TRS(0, 0, 1.225), .17, .5, .16, .035, c[0] * 50, .02)
def fence(col, pts, gap=()):
    """Split-rail fence with snow lying on posts and rails."""
    k = Mk(); m = scanmat('weathered_plank_siding', (.33, .26, .19), keep=.5); P = te.resample(pts, 2.45)[0]; g = np.random.default_rng(3); Zs = [float(soil(x, y)) for x, y in P]
    for i, ((x, y), z) in enumerate(zip(P, Zs)):
        if any(a < y < b for a, b in gap): continue
        k.tube([(x, y, z - .5), (x, y, z + .82)], .065, m, 7, cap=True); k.lathe([(.075, 0), (.09, .04), (.06, .13), (0, .16)], SNOW(), 9, (x, y, z + .81))
        if i + 1 < len(P) and not any(a < P[i + 1][1] < b or a < (y + P[i + 1][1]) / 2 < b for a, b in gap):
            for h in (.28, .64): t = np.linspace(-.04, 1.04, 7)[:, None]; q = np.array([x, y, z + h]) * (1 - t) + np.array([*P[i + 1], Zs[i + 1] + h]) * t + g.normal(0, .008, (7, 3)); k.tube(q, .042 + g.normal(0, .003, 7), m, 6, cap=True); k.tube(q + (0, 0, .045), np.r_[.01, g.uniform(.03, .05, 5), .01], SNOW(), 7, cap=True)
    col.objects.link(bpy.data.objects.new('fence', k.mesh('fence')))
CARS = [('wagon', -365.0, 547.2, -PI / 2, 0, 1), ('suv', -365.1, 556.6, -PI / 2, 5, 1), ('pickup', -358.9, 552.5, PI / 2, 7, 1), ('sedan', -358.8, 573.5, PI / 2, 2, 1), ('suvbox', -377.4, 582.35, PI, 6, 0), ('pickup', -397.0, 491.2, .10, 3, 1), ('wagon', -337.8, 537.9, PI / 2, 8, 1), ('sedan', -334., 483.75, 0, 1, 1), ('suv', -350.4, 435.6, 2.60, 5, 1), ('wagon', -381.9, 418.7, 2.64, 2, 1), ('pickup', -346.45, 396.2, 1.78, 4, 1)]
YARDS = [[(-349.6, 429.), (-350.2, 416.), (-350.6, 408.2)], [(-341., 449.5), (-327., 453.), (-325.5, 471.)], [(-338., 404.), (-322., 408.5), (-309.5, 412.), (-306.8, 427.)]]      # rail fences between the back yards the camera flies over
HEDGE = [(-346.5, 452.), (-346.2, 473.5), (-318., 398.), (-300., 402.)]
def seat(x, y, a):
    """Where a car stands at (x, y) with heading a: on its wheels, tilted with the ground."""
    c, s = math.cos(a), math.sin(a); z = lambda u, v: float(datum(np.array([x + u * c - v * s]), np.array([y + u * s + v * c]))[0][0]); f, b, l, r = z(1.4, 0), z(-1.4, 0), z(0, .8), z(0, -.8); return Matrix.Translation((x, y, (f + b) / 2 + .03)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(-math.atan2(f - b, 2.8), 4, 'Y') @ Matrix.Rotation(math.atan2(l - r, 1.6), 4, 'X')
def street(col):
    """Everything outdoors that is not a house: trees, poles and wires, corner lamps, sign, letter boxes, fence, parked cars."""
    [tree(col, 'cotton', x, y, v, s, r) for x, y, v, s, r in COTTON]; [tree(col, 'aspen', x, y, v, s, i * 1.7) for i, (x, y, v, s) in enumerate(ASPENS)]; [tree(col, 'shrub', x, y, i % 2, .8 + .1 * (i % 4), i * 1.3) for i, (x, y) in enumerate(SHRUBS)]; [fir(col, *f) for f in FIRS]
    g = np.random.default_rng(9); [fir(col, x, y, 'abc'[i % 3], g.uniform(1.0, 1.75), i * 1.1) for i, (x, y) in enumerate(BACK)]; beyond(col)
    littree(col, -381.5, 552.2, height(-381.5, 552.2) - .1, 'c', .92, 'warm'); snowy()
    for i, p in enumerate(UP_ + ALLEY_): x, y = p; zz = height(x, y) if y < RECT[3] else float(te.H(y, x)); place(col, f'util{i in (0, 2)}', lambda t, c=i in (0, 2): polegeo(t, c), Matrix.Translation((x, y, zz)) @ Matrix.Rotation(0 if i < len(UP_) else PI / 2, 4, 'Z'))
    wires(col); straw(col); streetlight(col, -352.7, 489.6, 2.75, 2000); streetlight(col, *UP_[2], -PI / 4, own=False); signpost(col, -368.9, 489.4)
    for i, (x, y, c) in enumerate(((-366.55, 526.4, (.05, .06, .07)), (-366.6, 568.6, (.30, .31, .32)), (-357.2, 547.6, (.04, .08, .16)), (-357.25, 567.7, (.05, .06, .07)))): place(col, f'mail{c}', lambda t, c=c: boxgeo(t, c), Matrix.Translation((x, y, height(x, y) - .10)) @ Matrix.Rotation((PI / 2 if x < AX else -PI / 2) + .06 * (-1) ** i, 4, 'Z'))
    fence(col, [(-371.9, 517.6), (-371.9, 536.2)], [(523.4, 526.)]); [fence(col, l) for l in YARDS]
    for (x0, y0), (x1, y1) in zip(HEDGE[::2], HEDGE[1::2]): [tree(col, 'shrub', x0 + (x1 - x0) * i / 15 + .2 * (-1) ** i, y0 + (y1 - y0) * i / 15, i % 2, .85 + .12 * (i * 7 % 4), i * 1.9) for i in range(16)]
    for kd, x, y, a, c, dp in CARS: inst(col, shared(('car', kd, dp), lambda: carmesh(kd, dp)), seat(x, y, a), COLORS[c])
