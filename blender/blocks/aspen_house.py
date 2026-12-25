"""The small house of the opening picture, and its yard. An invented cottage on a real outline.
house(col)  the building with porch, rooms, roof snow, lights and chimney smoke        yard(col)  snow, walk, lanterns, snowman, spruce, fence
settle()    call after both yard() and aspen.ground() exist, whichever came last (yard() calls it too)
tick(t)     optional: moves the chimney smoke along, call it once per frame with the time in seconds
AREA        (s0, s1, d0, d1) covered by yard(); other ground there must stay below snow_h(s, d), town() should leave it out.

What is known: the outline of the building on the map and its average height, 4.5 m. EVERYTHING ELSE IS A GUESS until photographs are at hand.
Whatever a photograph could change is in STYLE; the geometry follows it.

Local frame used throughout: origin at the front left corner of the footprint, x = out towards the street, y = along the street to the
right (as seen from the street), z = up from the lawn."""
import bpy, math, random, numpy as np
from mathutils import Vector, Matrix, noise
import street, kit, terrain
from kit import *
from street import light, icicles
from facade import MATS
from blocks.streetscape import Mk, pn, inst, dim
PI = math.pi; tan = lambda a: math.tan(math.radians(a))

STYLE = dict(
    # --- outside walls. kinds: lap, batten, shingle, scallop, log, brick, stone, stucco (brick, stone and stucco take a facade.MATS name as colour)
    wall='lap', wall_color=(.225, .300, .245), lap=.115,           # painted lap siding, exposure of one board in metres
    gable='scallop', gable_color=(.62, .57, .46),                  # what fills the front gable above the porch roof
    trim=(.80, .77, .70), sash=(.80, .77, .70), door=(.25, .018, .016), base='ledge', base_h=.42,
    # --- body, in metres above the lawn (snow lies about .35 deep on it)
    floor=.60, plate=3.20,                                         # ground floor level; top of the side walls: 3.2 = one and a half storeys, about 5.8 = two
    roof='gable', pitch=38, eave=.45, rake=.50,                    # gable (ridge runs back from the street), shed (falls to the left), gambrel; degrees; overhangs at the sides and at the front
    ridge_y=.5,                                                    # where the ridge lies across the width, 0..1
    # --- front porch, inside the footprint. post: tapered, square; pediment: small gable over the steps (y centre, half width, pitch) or None
    porch=2.25, porch_roof=(3.38, 2.88), post='tapered', posts=(.22, 3.35, 5.45, 7.48), rail=.88, steps=(4.40, 1.70), pediment=(4.40, 1.42, 27),
    # --- openings. front: (y centre, sill above floor, width, height, units side by side, (panes across, panes up) per unit)
    front=[(2.25, .55, 2.25, 1.60, 3, (1, 2)), (6.55, .62, .86, 1.50, 1, (1, 2))],
    attic=[(3.85, 3.42, 1.62, 1.02, 2, (2, 2))],                   # in the front gable; same meaning, sill still counted from the ground floor
    front_door=(4.75, .94, 2.08),                                  # y centre, width, height
    left=[(-4.9, .62, .95, 1.45), (-14.3, .8, .9, 1.25), (-17.6, .8, .9, 1.25)], right=[(-5.2, .62, .95, 1.45), (-10., .8, .9, 1.25), (-15.5, .8, .9, 1.25)], back=[(2.2, .8, 1., 1.25), (5.6, .8, 1., 1.25)],   # x or y centre, sill, width, height
    bay=dict(x0=-11.65, x1=-6.55, y=-1.20, window=(-9.1, .55, 1.7, 1.5, 2, (1, 2)), attic=(-9.1, 3.05, .62, .8, 1, (2, 2))),   # the step in the outline on the left side: shown as a small cross gable; None to leave out
    chimney=dict(x=-6.4, y=2.75, w=.95, d=.70, top=7.15, mat='ledge', smoke=True),
    garage=None,                                                   # none on the map outline; a door in the right hand part would be dict(y=.., w=.., h=..)
    # --- dressing
    lights=(1, .56, .21), snow=.44, curtains=(.78, .70, .56), fence=True, tree=dict(x=1.6, y=-6.6, kind='c', scale=.74, style='warm'))

W, L = 7.70, 21.05                                                 # footprint: width along the street, depth
S0, D0 = 507.53, -382.35; Z0 = float(terrain.H(511., -381.)); O = Vector((D0, S0, Z0)); AREA = (499.0, 516.35, -406.6, -368.95)
WARM2 = (1, .60, .29); GOLD = [STYLE['lights']]; at = lambda *p: O + Vector(p)
FRONT = lambda x: Matrix(((0, 1, 0, x), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))        # wall planes: (along, out, up) -> local
LEFT = lambda y: Matrix(((1, 0, 0, 0), (0, -1, 0, y), (0, 0, 1, 0), (0, 0, 0, 1)))
RIGHT = lambda y: Matrix(((1, 0, 0, 0), (0, 1, 0, y), (0, 0, 1, 0), (0, 0, 0, 1)))
BACK = lambda x: Matrix(((0, -1, 0, x), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
wood = lambda c, k=.25: scanmat('weathered_plank_siding', c, keep=k, bump=.5)
def paint(c):
    """House paint, a few winters old: even colour, faint streaks and brush marks."""
    def f(N):
        g = N.n('NewGeometry').outputs['Position']; b = scan(N, 'wood_peeling_paint_weathered', 1.4, .22, .003)[2]; n = N.m('ADD', N.m('MULTIPLY', N.noise(1.1, 4, .6, g), .6), N.m('MULTIPLY', N.noise(9, 4, .65, g), .4)); k = N.n('MapRange', i0=n, i1=.32, i2=.68, i3=.84, i4=1.06).outputs[0]; N.out(principled(N, Base_Color=N.mix(1., (*c, 1), N.n('CombineColor', i0=k, i1=k, i2=k).outputs[0], 'MULTIPLY'), Roughness=.52, Normal=b))
    return mat(f'housepaint{c}', f)
def velvet(c=(.42, .008, .012)): return mat(f'ribbon{c}', lambda N: N.out(principled(N, Base_Color=(*c, 1), Roughness=.42, Sheen_Weight=.5)))
def lampglow(c=WARM2, e=6): return dim(glow(c, e))

# ---- walls --------------------------------------------------------------------------------------------------------
def span(top, z):
    """Part of a wall that still exists at height z, for an outline [(along, z), ...] with one peak."""
    a = None; e = None
    for (u0, z0), (u1, z1) in zip(top, top[1:]):
        if max(z0, z1) < z: continue
        p, q = u0, u1
        if z0 < z: p = u0 + (u1 - u0) * (z - z0) / (z1 - z0)
        if z1 < z: q = u0 + (u1 - u0) * (z - z0) / (z1 - z0)
        a = p if a is None else a; e = q
    return (a, e) if a is not None else (0, 0)
def strips(top, z0, z1, cuts, holes):
    """Horizontal strips between the cuts, minus the openings: yields za, zb, [(along at za left, right, along at zb left, right)]."""
    zs = sorted({round(v, 4) for v in [z0, z1, *cuts, *[v for h in holes for v in h[2:4]], *[p[1] for p in top]] if z0 <= v <= z1})
    for a, b in zip(zs, zs[1:]):
        if b - a < .002: continue
        (p0, p1), (q0, q1) = span(top, a + 1e-4), span(top, b - 1e-4); out = [(p0, p1, q0, q1)]
        for h in holes:
            if h[2] <= a + 1e-3 and h[3] >= b - 1e-3: out = [w for l0, l1, u0, u1 in out for w in (((l0, l1, u0, u1),) if h[1] <= min(l0, u0) or h[0] >= max(l1, u1) else ((l0, h[0], u0, h[0]), (h[1], l1, h[1], u1)))]
        yield a, b, [w for w in out if w[1] - w[0] > .004]
def wall(b, P, kind, color, top, z0, z1, holes=(), step=None, inner=True, seed=0):
    """A clad wall: structure with real openings, and boards, logs or shingles as geometry. holes: (from, to, bottom, top)."""
    keep = b.M; b.M = keep @ P; r = random.Random(seed); solid = kind in ('brick', 'stone', 'stucco'); m = MATS[color]() if isinstance(color, str) else paint(color); lin = plain((.62, .52, .40), .85); step = step or dict(lap=STYLE['lap'], log=.21, shingle=.14, scallop=.135).get(kind, 9.)
    for a, c, w in strips(top, z0, z1, (), holes):
        for l0, l1, u0, u1 in w:
            b.quad([(l0, -.004 if solid else -.014, a), (l1, -.004 if solid else -.014, a), (u1, -.004 if solid else -.014, c), (u0, -.004 if solid else -.014, c)], m)
            if inner: b.quad([(l0, -.17, a), (l1, -.17, a), (u1, -.17, c), (u0, -.17, c)], lin)
    if kind in ('lap', 'log'):
        n = int((z1 - z0) / step) + 2; cuts = [z0 + i * step for i in range(n)] + ([z0 + (i + f) * step for i in range(n) for f in (.1, .3, .7, .9)] if kind == 'log' else [])
        for a, c, w in strips(top, z0, z1, cuts, holes):
            fr = lambda z: ((z - z0) / step) % 1; fa = fr(a + 1e-3); fb = min(1, fa + (c - a) / step); o = (lambda f: .003 + .014 * (1 - f)) if kind == 'lap' else (lambda f: -.012 + .085 * math.sqrt(max(0, 1 - (2 * f - 1) ** 2)))
            for l0, l1, u0, u1 in w:
                x = l0; nx = l0 + r.uniform(1, 4.2) if kind == 'lap' else l1                                  # butt joints between boards
                while x < l1 - 1e-3:
                    e = l1 if nx > l1 - .4 else nx; g = .0015 if e < l1 else 0; f = lambda v: u0 + (v - l0) / (l1 - l0) * (u1 - u0); j = r.uniform(-.0012, .0012) if kind == 'lap' else 0; b.quad([(x, o(fa) + j, a), (e - g, o(fa) + j, a), (f(e) - g, o(fb) + j, c), (f(x), o(fb) + j, c)], m)
                    if fa < .05 and kind == 'lap': b.quad([(x, -.012, a), (e - g, -.012, a), (e - g, o(0) + j, a), (x, o(0) + j, a)], m)
                    x = e; nx = e + 3.66
    if kind in ('shingle', 'scallop'):
        n = int((z1 - z0) / step) + 1; k = 7 if kind == 'scallop' else 1
        for i in range(n):
            za = z0 + i * step; zb = za + step * 1.25; x = span(top, za + .001)[0] - (.07 if i % 2 else 0)
            while x < span(top, za + .001)[1]:
                wd = .14 if kind == 'scallop' else r.uniform(.08, .19); s0, s1 = span(top, min(zb, max(p[1] for p in top) - .01)); lo, hi = max(x + .002, s0), min(x + wd - .002, s1); mid = za + step * .5
                if hi - lo > .02 and not any(h[0] < (lo + hi) / 2 < h[1] and h[2] < mid < h[3] for h in holes):
                    t = r.uniform(0, .003); arc = [(x + wd / 2 - math.cos(PI * q / k) * (wd / 2 - .002), za + (.065 * (1 - math.sin(PI * q / k)) if k > 1 else 0)) for q in range(k + 1)]; V = [(min(max(u, s0), s1), .018 + t, z) for u, z in arc]; V += [(min(max(u, s0), s1), .004, z) for u, z in arc]; nn = k + 1; T = len(V); V += [(lo, .002 + t, zb), (hi, .002 + t, zb)]; b.mesh(V, [(*range(nn), T + 1, T)] + [(q, q + 1, nn + q + 1, nn + q) for q in range(k)], m)
                x += wd
    if kind == 'batten':
        u, e = top[0][0] + .15, top[-1][0]
        while u < e: 
            zt = max((z0_ + (z1_ - z0_) * (u - a) / (c - a)) for (a, z0_), (c, z1_) in zip(top, top[1:]) if a <= u <= c); z = z0
            for h in sorted((h for h in holes if h[0] < u < h[1] and h[2] < z1), key=lambda h: h[2]): h[2] < z1 and b.box(u - .024, u + .024, -.01, .02, z, h[2], m, .003); z = min(h[3], z1)
            min(zt, z1) > z + .01 and b.box(u - .024, u + .024, -.01, .02, z, min(zt, z1), m, .003); u += .30
    b.M = keep
def glassy():
    """Window glass: a clear view into the room, a faint reflection of the dusk, frost only in the lower corners."""
    def f(N):
        lp = N.n('LightPath'); fr = N.n('Fresnel', IOR=1.45); w = N.n('Bump', Strength=.05, Distance=.02, Height=N.noise(1.6, 1)); g = N.n('BsdfAnisotropic', Color=(1, 1, 1, 1), Roughness=.03, Normal=w.outputs[0]); t = N.n('BsdfTransparent', Color=(.95, .96, .95, 1)); cam = N.m('MULTIPLY', N.m('MULTIPLY', fr.outputs[0], .7), lp.outputs['Is Camera Ray'], clamp=True)
        s = N.n('SeparateXYZ', Vector=N.n('UVMap').outputs[0]); e = N.m('ADD', N.m('MULTIPLY', N.m('MINIMUM', s.outputs[0], N.m('SUBTRACT', 1, s.outputs[0])), 1.3), s.outputs[1]); fros = N.m('MULTIPLY', N.step(N.m('ADD', e, N.m('MULTIPLY', N.noise(9, 6, .7), .22)), .30, .12), .7)
        N.out(N.n('MixShader', i0=fros, i1=N.n('MixShader', i0=cam, i1=t, i2=g), i2=N.n('MixShader', i0=.45, i1=N.n('BsdfTranslucent', Color=(.85, .92, 1, 1)), i2=N.n('BsdfDiffuse', Color=(.8, .87, .95, 1)))))
    return mat('clearglass', f)
def cloth(c, tr=.5): return mat(f'curtain{c}{tr}', lambda N: N.out(N.n('MixShader', i0=tr, i1=N.n('BsdfDiffuse', Color=(*c, 1)), i2=N.n('BsdfTranslucent', Color=(*c, 1)))))
hole = lambda u, z, w, h, *_: (u - w / 2, u + w / 2, STYLE['floor'] + z, STYLE['floor'] + z + h)
def window(b, col, P, u, z, w, h, units=1, lites=(1, 2), curtain=.2, candle=True, snow=True, blind=0.):
    """Casing, head, sill with snow, sashes set back in the wall, thin glazing bars, curtains and an electric candle on the sill."""
    keep = b.M; b.M = keep @ P; z += STYLE['floor']; T, S = paint(STYLE['trim']), paint(STYLE['sash']); a, e = u - w / 2, u + w / 2; c = .105
    b.box(a - c, a, -.05, .034, z - .02, z + h + .003, T); b.box(e, e + c, -.05, .034, z - .02, z + h + .003, T); b.box(a - c - .02, e + c + .02, -.05, .040, z + h, z + h + .14, T); b.box(a - c - .05, e + c + .05, -.05, .075, z + h + .14, z + h + .175, T, .01); b.box(a - c - .04, e + c + .04, -.16, .085, z - .055, z - .002, T, .01); b.box(a - c, e + c, -.02, .028, z - .15, z - .052, T)
    for q in (a, e - .012): b.box(q, q + .012, -.165, -.05, z, z + h, T, 0)
    b.box(a, e, -.165, -.05, z + h - .012, z + h - .001, T, 0); wu = w / units
    for i in range(units):
        p, q = a + i * wu, a + (i + 1) * wu
        if i: b.box(p - .045, p + .045, -.13, .03, z, z + h, T)
        p, q = p + (.045 if i else .012), q - (.045 if i < units - 1 else .012); f = .042
        for x0, x1 in ((p, p + f), (q - f, q)): b.box(x0, x1, -.095, -.055, z + .002, z + h - .013, S, .004)
        for z0, z1 in ((z + .002, z + .07), (z + h - .055, z + h - .013)): b.box(p + f, q - f, -.095, -.055, z0, z1, S, .004)
        for k in range(1, lites[1]): v = z + h * k / lites[1] + (.06 * h if lites == (1, 2) else 0); b.box(p + f, q - f, -.092, -.058, v - (.02 if lites[0] == 1 else .010), v + (.02 if lites[0] == 1 else .010), S, .003)
        for k in range(1, lites[0]): v = p + (q - p) * k / lites[0]; b.box(v - .010, v + .010, -.090, -.060, z + .07, z + h - .055, S, .002)
        b.quad([(p, -.075, z), (q, -.075, z), (q, -.075, z + h), (p, -.075, z + h)], glassy())
    if curtain:
        for s in (-1, 1):                                          # linen, gathered to the sides and tied back
            n = 44; rows = 14; V = []; 
            for j in range(rows + 1):
                v = j / rows; op = curtain * (1.25 - .75 * math.exp(-((v - .34) / .16) ** 2))
                for k in range(n + 1): x = k / n; V.append((u + s * (w / 2 + .05 - x * w * op), -.27 + .026 * math.sin(x * 34 + 1.5 * math.sin(v * 3)) * (.5 + .5 * abs(v - .34)), z - .22 + v * (h + .34)))
            b.mesh(V, [(j * (n + 1) + k, j * (n + 1) + k + 1, (j + 1) * (n + 1) + k + 1, (j + 1) * (n + 1) + k) for j in range(rows) for k in range(n)], cloth(STYLE['curtains']))
        b.box(a - .15, e + .15, -.29, -.26, z + h + .10, z + h + .125, plain((.12, .08, .05), .4), .01)
    if blind: b.box(a + .02, e - .02, -.135, -.130, z + h * (1 - blind), z + h, cloth((.74, .68, .56), .35), 0)
    M = O_(b); bl = []
    if candle:
        for i in range(units): c0 = a + (i + .5) * wu; b.box(c0 - .035, c0 + .035, -.17, -.10, z + .004, z + .02, plain((.55, .38, .12), .3, .9)); b.box(c0 - .011, c0 + .011, -.146, -.124, z + .02, z + .19, plain((.8, .76, .66), .5)); bl.append(M @ Vector((c0, -.135, z + .215)))
        flames(col, bl)
    if snow: snow_slab(col, M @ TRS(u, .005, z - .003), w + .2, .15, .075, .03, u * 7 + z)
    b.M = keep
O_ = lambda b: b.M.copy()
ceiling = lambda: min(STYLE['plate'] - .22, STYLE['floor'] + 2.60)      # of the ground floor; a taller wall gets a second floor above it
storey = lambda sill: STYLE['floor'] if sill < 2.2 else ceiling() + .3
def flames(col, pts, r=.013, c=(1, .56, .18), e=16): bulb(col, pts, c, r, e, 1.9)
def bulb(col, pts, c, r=.02, e=13, tall=1.):
    """Small glowing bulbs that are not aimed at as lamps; real lamps next to them do the lighting."""
    if not pts: return
    s = [(0, 0, tall), *[(.87 * math.cos(a * PI / 3), .87 * math.sin(a * PI / 3), .35 * tall) for a in range(6)], *[(.80 * math.cos(a * PI / 3 + .5), .80 * math.sin(a * PI / 3 + .5), -.45 * tall) for a in range(6)], (0, 0, -.9 * tall)]; V = (np.array(pts)[:, None] + np.array(s)[None] * r).reshape(-1, 3)
    F = [(0, 1 + a, 1 + (a + 1) % 6) for a in range(6)] + [(1 + a, 7 + a, 1 + (a + 1) % 6) for a in range(6)] + [(1 + (a + 1) % 6, 7 + a, 7 + (a + 1) % 6) for a in range(6)] + [(13, 7 + (a + 1) % 6, 7 + a) for a in range(6)]; k = Mk(); k.add(V, (np.array(F)[None] + 14 * np.arange(len(pts))[:, None, None]).reshape(-1, 3), dim(glow(c, e))); inst(col, k.mesh('bulbs'), Matrix(), None, False)
def strand(col, path, step=.30, r=.021, colors=None, drop=.03, wire=True, seed=0):
    """Roof-edge lights: bulbs in sockets clipped at even steps to a dark wire that sags a little between the clips."""
    rr = random.Random(seed); P, C = [], []; colors = colors or GOLD; k = Mk(); g = plain((.012, .03, .016), .5)
    for a, c in zip(path, path[1:]):
        n = max(1, round((c - a).length / step)); pts = [a.lerp(c, i / n) + Vector((rr.uniform(-.006, .006), rr.uniform(-.006, .006), 0)) for i in range(n + 1)]
        for i, p in enumerate(pts[:-1] if c is not path[-1] else pts): d = Vector((rr.uniform(-.3, .3), rr.uniform(-.3, .3), -1)).normalized(); k.tube([p, p + d * .035], .0085, g, 5, cap=True); P.append(p + d * (.035 + r * .9))
        if wire: q = [p for i, (u, v) in enumerate(zip(pts, pts[1:])) for p in (u, u.lerp(v, .5) - Vector((0, 0, .018)))] + [pts[-1]]; k.tube(q, .0035, g, 4)
    inst(col, k.mesh('lightwire'), Matrix(), None, False)
    for i, c in enumerate(colors): bulb(col, P[i::len(colors)], c, r)
    return P
def glowline(col, a, c, watt, off=(0, 0, 0), color=WARM2, w=.12):
    """A long thin lamp that stands for a whole row of bulbs."""
    a, c = Vector(a) + Vector(off), Vector(c) + Vector(off); d = c - a; q = d.to_track_quat('X', 'Z').to_matrix().to_4x4()
    for s in (0, 1): o = light(col, (a + c) / 2, watt * d.length / 2, d.length, color, rot=q @ Matrix.Rotation(PI * s, 4, 'X'), sy=w); o.visible_camera = o.visible_glossy = False

# ---- roofs --------------------------------------------------------------------------------------------------------
def roofline():
    """Outline of the main roof across the house: [(y, z), ...] at the outside of the walls."""
    p, h, t = STYLE['plate'], STYLE['ridge_y'] * W, tan(STYLE['pitch'])
    if STYLE['roof'] == 'shed': return [(0, p), (W, p + W * tan(min(STYLE['pitch'], 18)))]
    if STYLE['roof'] == 'gambrel': a = W * .17; return [(0, p), (a, p + a * tan(62)), (h, p + a * tan(62) + (h - a) * tan(24)), (W - a, p + a * tan(62)), (W, p)]
    k = max(h, W - h) * t; return [(0, p), (h, p + k), (W, p)]
def widen(top, o):
    """The same outline carried on past the walls."""
    (a, za), (c, zc) = top[:2]; (e, ze), (g, zg) = top[-2:]; return [(a - o, za - o * (zc - za) / (c - a)), *top[1:-1], (g + o, zg + o * (zg - ze) / (g - e))]
def roof(b, col, F_, top, l0, l1, ov, snow, fascia=.19, tails=True, soffit=(.50, .40, .28), free=(True, True), ends=(True, True), melt=(), seed=0, lip=.16, light_=None):
    """Deck, boards and a sculpted load of snow. F_ maps (across, along, up) to local coordinates; top = outline at the walls; free: has an eave on the first / second side; ends: open rake at l0 / l1."""
    keep = b.M; b.M = keep @ F_; M = O_(b); T = paint(STYLE['trim']); dk = plain((.10, .085, .07), .8); so = paint(soffit); t = .10; q = widen(top, ov) if all(free) else ([(top[0][0] - (ov if free[0] else 0), top[0][1] - (ov * (top[1][1] - top[0][1]) / (top[1][0] - top[0][0]) if free[0] else 0)), *top[1:-1], (top[-1][0] + (ov if free[1] else 0), top[-1][1] + (ov * (top[-1][1] - top[-2][1]) / (top[-1][0] - top[-2][0]) if free[1] else 0))])
    for (u0, z0), (u1, z1) in zip(q, q[1:]):
        b.mesh([(u, l, z + dz) for dz in (.004, t) for u, z, l in ((u0, z0, l0 + .02), (u1, z1, l0 + .02), (u1, z1, l1 - .02), (u0, z0, l1 - .02))], [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], so); b.quad([(u0, l0 + .02, z0 + t), (u1, l0 + .02, z1 + t), (u1, l1 - .02, z1 + t), (u0, l1 - .02, z0 + t)], dk)
        n = math.hypot(u1 - u0, z1 - z0); c = fascia
        for k, (l, sg) in enumerate(((l0, -1), (l1, 1))):         # rake boards with a narrow moulding on top
            if ends[k]: [b.mesh([(u, l + sg * o, z + dz) for o in (o0, o1) for u, z, dz in ((u0, z0, lo), (u1, z1, lo), (u1, z1, hi), (u0, z0, hi))], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], T, .006) for o0, o1, lo, hi in ((-.022, .022, t - c, t), (.018, .05, t - .045, t + .012))]
    for k, (u, z) in enumerate((q[0], q[-1])):
        if not free[k]: continue
        s = 1 if k else -1; b.box(*sorted((u + s * .002, u + s * .03)), l0 + .02, l1 - .02, z - .09, z + t + .01, T, .006)
        if tails and ov > .3: n = int((l1 - l0) / .61); sl = abs((q[1][1] - q[0][1]) / (q[1][0] - q[0][0])); [b.mesh([(u - s * x, l, z + x * sl + dz) for l in (l_ - .022, l_ + .022) for x, dz in ((.03, -.11), (ov + .02, -.13), (ov + .02, -.0), (.03, -.0))], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 1, 5, 4), (3, 0, 4, 7)], T) for l_ in [l0 + .3 + i * (l1 - l0 - .6) / max(1, n) for i in range(n + 1)]]
    b.M = keep
    if snow: roofsnow(col, M, [(u, z + t) for u, z in q], l0, l1, snow, lip, free, ends, melt, seed)
    return q
def roofsnow(col, M, q, l0, l1, H, lip, free, ends, melt, seed, res=.065):
    """Snow that has settled for weeks: rounded over the ridge, waves from the wind, a drooping rolled lip past the eaves, thin where the chimney is warm."""
    q = [np.array(p, float) for p in q]; d0 = (q[0] - q[1]) / np.linalg.norm(q[0] - q[1]); d1 = (q[-1] - q[-2]) / np.linalg.norm(q[-1] - q[-2]); P = np.array(([q[0] + d0 * lip] if free[0] else []) + q + ([q[-1] + d1 * lip] if free[1] else [])); cum = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; T = cum[-1]; nt = max(8, int(T / res)); e = min(.35, T / 8)
    t = np.r_[0, .012, .03, .06, np.linspace(.1, T - .1, nt), T - .06, T - .03, T - .012, T]; g = np.r_[0, .012, .03, .06, np.linspace(.1, l1 - l0 + 2 * lip - .1, max(6, int((l1 - l0) / res))), l1 - l0 + 2 * lip - np.array([.06, .03, .012, 0])]; l_ = l0 - (lip if ends[0] else 0) + g * ((l1 - l0 + lip * sum(ends)) / (l1 - l0 + 2 * lip)); U = np.interp(t, cum, P[:, 0]); Z = np.interp(t, cum, P[:, 1])
    from scipy.ndimage import gaussian_filter1d as G; tt, ll = np.meshgrid(t, l_, indexing='ij'); uu = np.interp(tt, cum, P[:, 0]); zz = np.interp(tt, cum, P[:, 1]); s = seed * 3.7
    h = H * (1 + .55 * pn(uu + s, ll, .45, 3) + .30 * pn(uu, ll + s, 1.1, 5) + .16 * pn(uu, ll, 2.7, 7)); fine = .026 * pn(uu * .6, ll, 6.5, 9) + .030 * pn(uu, ll * .55, 3.6, 10)
    r = H * .95; ed = np.full_like(tt, 9.); ed = np.minimum(ed, tt) if free[0] else ed; ed = np.minimum(ed, T - tt) if free[1] else ed
    if ends[0]: ed = np.minimum(ed, (ll - l_[0]) * 1.15)
    if ends[1]: ed = np.minimum(ed, (l_[-1] - ll) * 1.15)
    k = np.clip(ed / r, 0, 1); prof = np.sqrt(np.maximum(0, 1 - (1 - k) ** 2)); hh = np.maximum(.012, h * prof + fine * k)
    for mu, ml, mr in melt: hh *= .12 + .88 * terrain.ss(np.hypot(uu - mu, ll - ml), mr * .75, mr * 1.7)
    zs = np.interp(t, cum, P[:, 1]); w = np.linspace(-.5, .5, 41); smz = np.array([np.mean(np.interp(np.clip(x + w * min(1.1, T / 5), 0, T), cum, P[:, 1])) for x in t]); inner = terrain.ss(np.minimum(t, T - t), 0, .8); zs = zs * (1 - inner) + np.maximum(zs - .1, smz) * inner      # the drift bridges the ridge in a soft curve
    over = np.zeros_like(tt); wob = lip * (.9 * pn(ll, 0 * ll + s, .8, 11) + .5 * pn(ll, 0 * ll + s, 2.6, 12)); sgn = np.zeros_like(tt)
    for k_, dist, d in ((0, tt, d0), (1, T - tt, d1)):
        if free[k_]: f = np.clip(1 - dist / (lip * 2.2), 0, 1) ** 1.5; over += f * (-.075 - .10 * np.maximum(0, pn(ll, 0 * ll + s, .55, 13))); uu = uu + f * wob * np.sign(d[0])
    top = zs[:, None] + over + hh; bot = zz + over * .9 - .004; n, m = tt.shape; V = np.r_[np.stack([uu, ll, top], -1).reshape(-1, 3), np.stack([uu, ll, bot], -1).reshape(-1, 3)]; i = np.arange(n * m).reshape(n, m); F = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); rim = np.r_[i[0], i[1:, -1], i[-1, ::-1][1:], i[::-1, 0][1:]]; S_ = np.stack([rim[:-1], rim[1:], rim[1:] + n * m, rim[:-1] + n * m], -1); k = Mk()
    Vw = V; k.add(Vw, F, roofsnowmat()); k.add(Vw, np.r_[F[:, ::-1] + n * m, S_], roofsnowmat()); return inst(col, k.mesh('roofsnow'), M)
def roofsnowmat():
    def f(N):
        g = N.n('NewGeometry').outputs['Position']; c, r, bm = scan(N, 'snow_02', 1.4, .8, .035); fine = N.n('Bump', Strength=.6, Distance=.014, Height=N.noise(48, 5, .68, g), Normal=bm); big = N.n('Bump', Strength=.6, Distance=.08, Height=N.noise(3.2, 4, .5, g), Normal=fine.outputs[0]); sp = N.step(N.noise(800, 0, .5, g), .70, .78)
        N.out(principled(N, Base_Color=N.mix(.85, c, (.86, .90, .97, 1)), Roughness=N.m('SUBTRACT', .6, N.m('MULTIPLY', sp, .4)), Normal=big.outputs[0], Specular_IOR_Level=N.m('ADD', .3, N.m('MULTIPLY', sp, .8)), Sheen_Weight=.12))
    return mat('roofsnow', f)

# ---- rooms --------------------------------------------------------------------------------------------------------
def stand(col, o, M, z=0.):
    bb = [Vector(c) for c in o.bound_box]; c = (sum(v.x for v in bb) / 8, sum(v.y for v in bb) / 8, min(v.z for v in bb)); return put(col, o, M @ Matrix.Translation((-c[0], -c[1], -c[2] + z)))
def cell(b, x0, x1, y0, y1, z0, z1, c, floor=True, ceil=True, skip=''):
    """Bare room: walls (leave out sides named in skip: f front, b back, l left, r right), floor and ceiling, each a hand's breadth clear of the house walls."""
    m = plain(c, .85); w = .03
    if 'f' not in skip: b.box(x1 - w, x1, y0, y1, z0, z1, m, 0)
    if 'b' not in skip: b.box(x0, x0 + w, y0, y1, z0, z1, m, 0)
    if 'l' not in skip: b.box(x0 + w, x1 - w, y0, y0 + w, z0, z1, m, 0)
    if 'r' not in skip: b.box(x0 + w, x1 - w, y1 - w, y1, z0, z1, m, 0)
    if floor: b.box(x0, x1, y0, y1, z0 - .05, z0 - .002, scanmat('dark_wooden_planks', (.42, .25, .13), keep=.4), 0)
    if ceil: b.box(x0, x1, y0, y1, z1 + .002, z1 + .05, plain((.66, .60, .50), .85), 0)
def tablelamp(col, x, y, z, w=22, h=.52, r=.17):
    k = Mk(); k.lathe([(0, 0), (.07, 0), (.075, .015), (.03, .04), (.065, .12), (.06, .2), (.018, .27), (.012, h - .05)], plain((.25, .13, .06), .25, coat=.5), 14); shade = dim(mat('lampshade', lambda N: N.out(N.n('AddShader', i0=N.n('BsdfTranslucent', Color=(.8, .62, .4, 1)), i1=N.n('Emission', Color=(1, .55, .24, 1), Strength=1.25))))); k.lathe([(r, h - .24), (r * .66, h)], shade, 20); inst(col, k.mesh('lamp'), Matrix.Translation(at(x, y, z)), None, False); L_ = light(col, at(x, y, z + h - .1), w, .07, WARM2, 'POINT'); L_.visible_camera = False
def picture(col, x, y, z, s, face, k=0): [put(col, o, Matrix.Translation(at(x, y, z)) @ Matrix.Rotation(face, 4, 'Z') @ Matrix.Diagonal((s, s, s * (1 + .3 * k), 1))) for o in lib('fancy_picture_frame_01').values()]
def livingroom(b, col):
    """The front room as it looks from the street: tree in the window, fire, lamps, shelves, supper table on the right."""
    x1, x0 = -STYLE['porch'] - .18, -7.3; z = STYLE['floor']; zc = ceiling(); r = random.Random(4); lr = plain((.20, .055, .04), .8)
    cell(b, x0, x1, .19, W - .19, z, zc, (.60, .46, .30), skip='flr'); b.box(x0 + .03, x1, .19, .195, z, z + .16, paint((.7, .65, .55)), 0)
    # hearth on the back wall
    st = MATS['ledge'](); hy = 3.05; b.box(x0 + .03, x0 + .5, hy - .85, hy - .42, z, z + 1.12, st, .02); b.box(x0 + .03, x0 + .5, hy + .42, hy + .85, z, z + 1.12, st, .02); b.box(x0 + .03, x0 + .5, hy - .85, hy + .85, z + .80, z + 1.12, st, .02); b.box(x0 + .03, x0 + .40, hy - .75, hy + .75, z + 1.2, zc - .01, st, .02); b.box(x0 + .03, x0 + .62, hy - 1., hy + 1., z + 1.12, z + 1.20, wood((.26, .13, .06)), .01); b.box(x0 + .03, x0 + .06, hy - .42, hy + .42, z, z + .8, plain((.02, .015, .012), .9), 0)
    bulb(col, [at(x0 + .28 + r.uniform(-.08, .08), hy + r.uniform(-.2, .2), z + .12 + r.random() * .22) for _ in range(26)], (1, .36, .07), .035, 14, 2.2); light(col, at(x0 + .55, hy, z + .35), 40, .3, (1, .42, .14), 'POINT').visible_camera = False
    for i in range(4):                                             # stockings
        y = hy - .55 + i * .36; q = [(0, 0), (.12, 0), (.125, .24), (.24, .30), (.23, .39), (.05, .38), (0, .27)]; n = len(q); V = [(x0 + .63 + t, y + u, z + 1.10 - v) for t in (0, .05) for u, v in q]; b.mesh(V, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)], velvet((.4, .02, .02)) if i % 2 else velvet((.03, .13, .06)), .015); b.box(x0 + .625, x0 + .69, y - .005, y + .13, z + 1.06, z + 1.13, plain((.85, .82, .75), .9), .01)
    bulb(col, [at(x0 + .55, hy - .95 + i * .1, z + 1.23 + .02 * (i % 2)) for i in range(20)], (1, .56, .21), .012); picture(col, x0 + .42, hy, z + 1.75, 1.5, PI / 2)
    # shelves, sofa, side table
    [stand(col, o, Matrix.Translation(at(x0 + .36, y, z)) @ Matrix.Rotation(PI / 2, 4, 'Z')) for o in lib('wooden_bookshelf_worn').values() for y in (1.1, 5.25)]; bk = [o for n, o in lib('book_encyclopedia_set_01').items() if 'book' in n]
    for y in (1.1, 5.25):
        for lv in (.42, .84, 1.26, 1.68):
            v = y - .55
            while v < y + .5: stand(col, r.choice(bk), Matrix.Translation(at(x0 + .4, v, z + lv)) @ Matrix.Rotation(PI / 2, 4, 'Z'), 0); v += .05 if r.random() < .9 else .25
    b.box(-6.1, -5.2, 1.2, 3.2, z + .12, z + .44, lr, .06); b.box(-5.42, -5.2, 1.2, 3.2, z + .3, z + .84, lr, .08); [b.box(-6.1, -5.2, y, y + .2, z + .12, z + .62, lr, .07) for y in (1.0, 3.2)]; b.box(-5.26, -5.17, 1.6, 2.5, z + .45, z + .862, scanmat('knitted_fleece', (.72, .66, .54), keep=.2), .02)
    b.box(-5.7, -5.3, 3.62, 4.0, z + .52, z + .56, wood((.3, .17, .08))); b.box(-5.52, -5.48, 3.79, 3.83, z, z + .52, plain((.05, .04, .03), .5)); tablelamp(col, -5.5, 3.81, z + .56, 17); b.box(-3.35, -2.95, 3.0, 3.3, z, z + .5, wood((.3, .17, .08))); tablelamp(col, -3.12, 3.14, z + .5, 9, .5, .15)
    # the tree
    tx, ty = -3.35, 1.62; k = 1.62; stand(col, lib('fir_sapling')['fir_sapling_a'], Matrix.Translation(at(tx, ty, z + .16)) @ Matrix.Rotation(.7, 4, 'Z') @ Matrix.Diagonal((k * 1.05, k * 1.05, k, 1))); C = [(1, .56, .21), (1, .56, .21), (1, .10, .04), (.15, .85, .25), (.16, .38, 1), (1, .56, .21)]; P = [[] for _ in C]; Q = [[], [], []]
    for i in range(300): u = r.random() ** 1.25; a = i * 2.39996; q = .66 * (1 - u) ** .85 * r.uniform(.72, 1.02) + .03; p = at(tx + q * math.cos(a), ty + q * math.sin(a), z + .42 + 1.72 * u); (Q[i % 3] if i % 5 == 0 else P[i % 6]).append(p)
    [bulb(col, p, c, .0115, 14) for c, p in zip(C, P)]
    for p, c, met in zip(Q, ((.5, .01, .015), (.62, .40, .10), (.55, .55, .56)), (.2, .9, 1.)):
        g = Mk(); [g.lathe([(.034 * math.sin(a * PI / 8) + 1e-4, -.034 * math.cos(a * PI / 8)) for a in range(9)], plain(c, .12, met, .6), 10, v) for v in p]; inst(col, g.mesh('baubles'), Matrix())
    star(col, Matrix.Translation(at(tx, ty, z + 2.30)) @ Matrix.Rotation(PI / 2 - .3, 4, 'Z'), .13, 14); light(col, at(tx + .5, ty - .25, z + 1.2), 11, .35, (1, .60, .28), 'POINT').visible_camera = False
    for i in range(7): s = r.uniform(.16, .3); gift(b, tx + .15 + r.uniform(-.65, .45), ty + r.uniform(-.7, .7), z, s, s * r.uniform(.7, 1.2), r.uniform(.12, .24), r)
    # table under a pendant lamp
    [stand(col, o, Matrix.Translation(at(-4.3, 6.35, z)) @ Matrix.Diagonal((.85, .85, .78, 1))) for n, o in lib('round_wooden_table_01').items() if 'bolts' not in n]; [stand(col, lib('WoodenChair_01')['WoodenChair_01'], Matrix.Translation(at(-4.3 + .85 * math.cos(a), 6.35 + .7 * math.sin(a), z)) @ Matrix.Rotation(a - PI / 2, 4, 'Z') @ Matrix.Scale(.44, 4)) for a in (.3, 2.6, 4.2)]; [stand(col, o, Matrix.Translation(at(-4.3 + dx, 6.35 + dy, z + .78))) for (n, o), dx, dy in zip([i for i in lib('tea_set_01').items() if 'lid' not in i[0]], (.2, -.2, .05, -.1), (.1, .2, -.25, 0))]; flames(col, [at(-4.3, 6.35 + i * .1, z + 1.03) for i in (-1, 0, 1)], .012); [b.box(-4.315, -4.285, 6.335 + i * .1, 6.365 + i * .1, z + .78, z + .99, plain((.75, .7, .6), .5)) for i in (-1, 0, 1)]
    k = Mk(); k.lathe([(.02, .24), (.09, .2), (.2, .02), (.205, 0)], plain((.02, .05, .035), .3, coat=.6), 20); k.lathe([(.185, .01), (0, .02)], lampglow((1, .66, .34), 7), 20); k.tube([(0, 0, .22), (0, 0, zc - z - 1.72)], .006, plain((.02, .02, .02), .5), 5); inst(col, k.mesh('pendant'), Matrix.Translation(at(-4.3, 6.35, z + 1.72)), None, False); light(col, at(-4.3, 6.35, z + 1.66), 55, .28, WARM2)
    picture(col, x0 + .05, 4.35, z + 1.55, .9, PI / 2); picture(col, x0 + .05, 6.6, z + 1.5, 1.2, PI / 2, 1)
    light(col, at(-4.9, 3.2, zc - .06), 60, 1.6, WARM2, sy=2.8)
def rooms(b, col):
    """The other rooms: simple, but with a lamp, a picture and something to stand on behind every lit window."""
    S = STYLE; z = S['floor']; zc = ceiling(); r = random.Random(8); top = roofline(); by = S['bay']
    livingroom(b, col)
    for y0, y1, lst, face in ((.19, 3.2, S['left'], -1), (W - 3.2, W - .19, S['right'], 1)):
        for i, (x, sill, w, h) in enumerate(lst):
            z = storey(sill); zc = ceiling() if z == S['floor'] else S['plate'] - .15
            if x > -7.3 and z == S['floor'] or x > -5: continue
            cell(b, x - 1.5, x + 1.5, y0, y1, z, zc, ((.52, .44, .32), (.40, .42, .36))[i % 2], skip='l' if face < 0 else 'r'); lit = (i + (face > 0)) % 2; yy = y0 + 1.9 if face < 0 else y1 - 1.9; b.box(x - .7, x + .7, yy - .25, yy + .25, z, z + .75, wood((.3, .18, .09)), .01)
            if lit: tablelamp(col, x + .3, yy, z + .75, 30); picture(col, x - .5, y1 - .04 if face < 0 else y0 + .04, z + 1.5, 1.1, 0 if face < 0 else PI)
            else: light(col, at(x, (y0 + y1) / 2, zc - .1), 5, .5, WARM2)
    for y, sill, w, h in S['back']: z = storey(sill); zc = ceiling() if z == S['floor'] else S['plate'] - .15; cell(b, -L + .19, -L + 1.8, y - 1.2, y + 1.2, z, zc, (.5, .42, .3), skip='b'); light(col, at(-L + 1., y, zc - .1), 14, .5, WARM2)
    z, zc = S['floor'], ceiling()
    if S['plate'] > z + 4.4: q = -S['porch'] - .18; cell(b, q - 3., q, .19, W - .19, zc + .3, S['plate'] - .15, (.58, .46, .32), skip='flr'); tablelamp(col, q - 1.6, 2.3, zc + 1., 20); picture(col, q - 2.95, 5.2, zc + 1.7, 1.2, PI / 2); light(col, at(q - 1.4, W / 2, S['plate'] - .25), 45, 1.4, WARM2, sy=3.)
    if by:
        cell(b, by['x0'] + .19, by['x1'] - .19, by['y'] + .19, 2.6, z, zc, (.46, .30, .18), skip='l'); x = by['window'][0]; b.box(x - 1.3, x + 1.3, 1.6, 2.4, z, z + .5, scanmat('knitted_fleece', (.5, .42, .3), keep=.2), .06); b.box(x - 1.3, x + 1.3, 2.4, 2.5, z, z + 1.2, wood((.28, .15, .07)), .02); [b.box(x - 1.1 + i * 1.2, x - .1 + i * 1.2, 2.0, 2.38, z + .5, z + .68, plain((.8, .77, .7), .9), .06) for i in (0, 1)]; tablelamp(col, x - 1.75, 2.0, z + .62, 34); b.box(x - 2.0, x - 1.5, 1.8, 2.3, z, z + .62, wood((.3, .18, .09)), .01); picture(col, x + .1, 2.56, z + 1.65, 1.5, 0); light(col, at(x, .6, zc - .08), 34, 1.2, WARM2)
        if by.get('attic'): c = by['attic'][0]; cell(b, c - 1.0, c + 1.0, by['y'] + .19, 1.0, S['plate'] + .02, S['plate'] + 1.35, (.5, .4, .28), skip='l'); light(col, at(c, .2, S['plate'] + 1.25), 13, .5, WARM2)
    # under the roof: the boarded slopes of the roof itself are the ceiling
    p = S['plate']; x1 = -S['porch'] - .18; h = top[1][0]; q = [(y, z_ - .03) for y, z_ in top]; b.mesh([(x1 - 3.0, y, z_) for y, z_ in q], [tuple(range(len(q)))], plain((.56, .43, .28), .85)); b.box(x1 - 3, x1, .2, W - .2, p - .1, p - .002, scanmat('dark_wooden_planks', (.42, .25, .13), keep=.4), 0)
    if S['attic']: b.box(x1 - 2.7, x1 - 2.4, h - .9, h + .9, p, p + .85, wood((.36, .2, .1)), .02); tablelamp(col, x1 - 2.5, h + .45, p + .85, 18); picture(col, x1 - 2.94, h - .35, p + 1.45, 1.0, PI / 2); light(col, at(x1 - 1.4, h, p + 1.95), 30, .7, WARM2)
    if S['attic']: star(col, Matrix.Translation(at(x1 - .16, h, p + .86 + .62)) @ Matrix.Rotation(PI / 2, 4, 'Z'), .2, 5, (1, .50, .20), 4)
def star(col, M, r, n_=10, c=(1, .66, .28), e=9):
    """Folded five-pointed star that glows."""
    o = [(math.cos(PI / 2 + i * PI / 5) * r * (1 if i % 2 == 0 else .42), math.sin(PI / 2 + i * PI / 5) * r * (1 if i % 2 == 0 else .42)) for i in range(10)]; k = Mk(); k.add([(x, 0, z) for x, z in o] + [(0, r * .22, 0), (0, -r * .22, 0)], [(i, (i + 1) % 10, 10 + s) for i in range(10) for s in (0, 1)], lampglow(c, e), flat=True); inst(col, k.mesh('star'), M, None, False)

# ---- things -------------------------------------------------------------------------------------------------------
def bow(b, M, s=.1, m=None, tails=True):
    """Tied ribbon: two loops, a knot, two tails. Faces -y of M; s = length of one loop."""
    keep = b.M; b.M = M; m = m or velvet(); w = s * .34
    for q in (-1, 1):
        n = 14; V = []
        for i in range(n + 1): a = i / n * 2 * PI; rr = s * .5 * (1 - math.cos(a)); x = q * rr * 1.0; z = s * .34 * math.sin(a) * (1 - .25 * math.cos(a)) + s * .10 * rr / s; [V.append((x, -.012 - t * w - .1 * rr, z + .02 * t * s)) for t in (0, 1)]
        b.mesh(V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], m)
        if tails: V = [(q * s * (.05 + .42 * t + (.17 if e else 0)), -.02 - .03 * math.sin(t * 5), -s * 1.55 * t - (0 if e else .10 * s if t == 1 else 0)) for t in (0, .33, .66, 1) for e in (0, 1)]; b.mesh(V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(3)], m)
    b.box(-s * .14, s * .14, -.02 - w * .9, -.005, -s * .13, s * .15, m, s * .05); b.M = keep
PAPER = [((.42, .012, .015), (.74, .58, .26)), ((.72, .68, .58), (.42, .01, .015)), ((.03, .16, .07), (.74, .58, .26)), ((.05, .10, .24), (.78, .78, .78)), ((.55, .38, .20), (.42, .01, .015)), ((.62, .46, .16), (.03, .16, .07))]
def gift(b, x, y, z, w, d, h, r, a=None):
    """Wrapped parcel with ribbon and bow, slightly turned."""
    keep = b.M; b.M = keep @ TRS(x, y, z, r.uniform(-.5, .5) if a is None else a); p, q = r.choice(PAPER); rb = velvet(q) if q[0] < .5 else plain(q, .25, .7); t = min(.018, w * .07); e = .003; b.box(-w / 2, w / 2, -d / 2, d / 2, 0, h, plain(p, .32, coat=.25), .006); b.box(-t, t, -d / 2 - e, d / 2 + e, .002, h + e, rb, 0); b.box(-w / 2 - e, w / 2 + e, -t, t, .002, h + 2 * e, rb, 0); bow(b, b.M @ Matrix.Translation((0, 0, h + .012)) @ Matrix.Rotation(r.random() * 3, 4, 'Z') @ Matrix.Rotation(-.9, 4, 'X'), min(.11, w * .32), rb, False); b.M = keep
def lantern(col, M, s=1., watt=3.):
    """Small black candle lantern with a peaked top."""
    def g():
        k = Mk(); m = plain((.02, .02, .022), .4, .5); a, h = .075, .22; k.box(-a - .01, a + .01, -a - .01, a + .01, 0, .018, m); k.box(-a - .008, a + .008, -a - .008, a + .008, h, h + .014, m); [k.box(x - .006, x + .006, y - .006, y + .006, .018, h, m) for x in (-a, a) for y in (-a, a)]; [k.box(*q, .115, .121, m) for q in ((-a, a, -a - .003, -a + .003), (-a, a, a - .003, a + .003), (-a - .003, -a + .003, -a, a), (a - .003, a + .003, -a, a))]; V = [(x, y, h + .014) for x, y in ((-a - .015, -a - .015), (a + .015, -a - .015), (a + .015, a + .015), (-a - .015, a + .015))] + [(x, y, h + .075) for x, y in ((-.02, -.02), (.02, -.02), (.02, .02), (-.02, .02))]; k.add(V, [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)] + [(4, 5, 6, 7)], m, flat=True); k.tube([(.035 * math.cos(t), 0, h + .10 + .04 * math.sin(t)) for t in np.linspace(-.5, PI + .5, 12)], .0035, m, 5)
        k.lathe([(0, .02), (.028, .02), (.028, .10), (0, .10)], dim(mat('candlewax', lambda N: N.out(principled(N, Base_Color=(.85, .75, .6, 1), Roughness=.5, Emission_Color=(1, .44, .13, 1), Emission_Strength=1.3)))), 12); k.lathe([(0, .102), (.009, .115), (.007, .13), (0, .152)], lampglow((1, .52, .17), 26), 8); return k.mesh('lantern')
    from blocks.streetscape import shared; o = inst(col, shared('aspen_lantern', g), M @ Matrix.Scale(s, 4)); o.visible_shadow = False
    if watt: l = light(col, M @ Vector((0, 0, .15 * s)), watt, .03, (1, .55, .22), 'POINT'); l.visible_camera = l.visible_glossy = False
def ski(b, M, c, l=1.72):
    keep = b.M; b.M = M; n = 18; V = []; m = plain(c, .18, coat=.7)
    for i in range(n + 1): t = i / n; w = .040 + .016 * (2 * t - 1) ** 2; w *= math.sqrt(max(.02, 1 - max(0, (t - .92) / .08) ** 2)); y = -.17 * max(0, (t - .84) / .16) ** 2 + .012 * math.sin(PI * t); V += [(-w, y, t * l), (w, y, t * l), (w, y + .012, t * l), (-w, y + .012, t * l)]
    b.mesh(V, [(4 * i + a, 4 * i + (a + 1) % 4, 4 * i + 4 + (a + 1) % 4, 4 * i + 4 + a) for i in range(n) for a in range(4)] + [(0, 1, 2, 3)], m); b.box(-.03, .03, -.05, .0, l * .42, l * .42 + .22, plain((.03, .03, .03), .4), .01); b.M = keep
def sled(b, col, M):
    """Old wooden runner sled standing on its end, slats towards the street."""
    keep = b.M; b.M = M; w = wood((.52, .33, .15), .4); red = plain((.38, .02, .018), .3, .2, .4)
    for x in (-.2, -.1, 0, .1, .2): b.box(x - .042, x + .042, -.012, .008, .14 + abs(x) * .3, 1.12 - abs(x) * .5, w, .004)
    for z in (.3, .62, .92): b.box(-.23, .23, .009, .035, z - .025, z + .025, w, .004)
    b.box(-.33, .33, -.03, -.005, 1.05, 1.10, w, .008); b.M = keep; k = Mk()
    for s in (-1, 1): k.tube([(s * .24, .15, .02), (s * .24, .16, .3), (s * .24, .16, .8), (s * .23, .13, 1.1), (s * .2, .05, 1.24), (s * .14, -.0, 1.25)], .011, red, 6); [k.tube([(s * .24, .16, z), (s * .2, .03, z)], .009, red, 5) for z in (.3, .62, .92)]
    k.tube([(-.3, -.03, 1.07), (-.16, -.07, .8), (0, -.08, .68), (.16, -.07, .8), (.3, -.03, 1.07)], .006, plain((.6, .52, .38), .9), 5); inst(col, k.mesh('sled'), M)
def firewood(col, M, w, h, r, d=.40):
    """Split logs in a neat stack, cut ends to the street."""
    k = Mk(); bk = scanmat('bark_willow', (.16, .11, .08), keep=.5, scale=.6); en = [plain(c, .85, bump=.003) for c in ((.60, .42, .24), (.52, .34, .18), (.66, .49, .30))]; z = 0; row = 0
    while z < h:
        x = r.uniform(0, .04); hh = 0
        while x < w - .05:
            R_ = r.uniform(.045, .078); n = 9; cut = r.random() < .65; a0 = r.random() * 6.28; o = []; flat = r.randrange(4)
            for i in range(n): a = a0 + i * 2 * PI / n; q = R_ * r.uniform(.92, 1.06); u, v = q * math.cos(a), q * math.sin(a); t = R_ * r.uniform(.1, .25); u, v = (u, v) if not cut else (min(u, t), v) if flat == 0 else (u, min(v, t)) if flat == 1 else (max(u, -t), v) if flat == 2 else (min(u, t), max(v, -t)); o.append((x + R_ + u, z + R_ + v))
            j = r.uniform(-.03, .03); k.grid([[(u, y + j, v) for u, v in o] for y in (0, d)], bk, True); k.add([(u, j, v) for u, v in o], [tuple(range(n))], en[r.randrange(3)], flat=True); x += R_ * (1.62 if cut and flat != 1 else 2.02); hh = max(hh, R_ * 1.72)
        z += hh; row += 1
    inst(col, k.mesh('firewood'), M); return z
def twigs(col, a, c, sag, lights=True, dens=40, r=.10, seed=0):
    """Fir garland hung between two points with lights in it."""
    rs = street.R.getstate(); street.R.seed(seed); K = street.bulbs; street.bulbs = lambda col, pts, colors, r_=.02: None; street.garland(col, a, c, sag, dens / 1.8, r); street.bulbs = K; street.R.setstate(rs); rr = random.Random(seed); n = int((c - a).length * 6.5)
    if lights: bulb(col, [a.lerp(c, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) + Vector((rr.uniform(.2, 1), rr.uniform(-.7, .7), rr.uniform(-.8, .8))) * r * .8 for i in range(n + 1)], (1, .56, .21), .0125)
def wreath(b, col, M, r=.27):
    rs = street.R.getstate(); street.R.seed(3); T = [lib('fir_tree_01')[f'fir_tree_01_twig_tip_{k}_LOD1'] for k in 'ab']; R_ = street.R
    for i in range(86): a = i / 86 * 2 * PI; street.MERGE.add(R_.choice(T), M @ Matrix.Rotation(a, 4, 'Y') @ Matrix.Translation((r * R_.uniform(.86, 1.12), R_.uniform(-.05, .02), 0)) @ Matrix.Rotation(R_.uniform(-.5, .5), 4, 'Y') @ Matrix.Rotation(PI / 2 + R_.uniform(-.4, .4), 4, 'X') @ Matrix.Scale(R_.uniform(.20, .30), 4))
    street.R.setstate(rs); bulb(col, [M @ Vector((math.cos(i * .52 + .2) * r * (1 + .12 * (-1) ** i), -.075, math.sin(i * .52 + .2) * r * (1 + .12 * (-1) ** i))) for i in range(12)], (1, .56, .21), .011); g = Mk(); [g.lathe([(.017 * math.sin(a * PI / 6) + 1e-4, -.017 * math.cos(a * PI / 6)) for a in range(7)], plain((.5, .01, .015), .2, coat=.5), 8, (math.cos(i * 1.26) * r, -.07, math.sin(i * 1.26) * r)) for i in range(5)]; inst(col, g.mesh('berries'), M); bow(b, M @ Matrix.Translation((0, -.075, -r * .98)), r * .56)

# ---- porch --------------------------------------------------------------------------------------------------------
def porch(b, col):
    S = STYLE; T = paint(S['trim']); fl = S['floor']; D = S['porch']; x0 = -D; r = random.Random(12); st = MATS[S['base']](); tim = wood((.30, .17, .085)); zt, ze = S['porch_roof']; sl = (zt - ze) / (D + .32); under = lambda x: zt - sl * (x + D)
    n = int(W / .118); dkm = scanmat('weathered_plank_siding', (.34, .29, .24), keep=.35, bump=.5)
    for i in range(n): b.box(x0 + .02, .05, W * i / n + .0025, W * (i + 1) / n - .0025, fl - .035 - r.random() * .0015, fl - r.random() * .0015, dkm, .003)
    b.box(-.05, .012, .03, W - .03, fl - .24, fl - .037, T); b.box(-.12, -.055, .03, W - .03, -.3, fl - .24, st, 0); [b.box(x0, -.12, y0, y1, -.3, fl - .037, st, 0) for y0, y1 in ((.03, .09), (W - .09, W - .03))]
    bm = under(-.02) - .03; b.box(-.17, .02, .04, W - .04, bm - .24, bm, T, .008); [b.box(x0 + .02, -.17, y - .07, y + .07, bm - .2, bm - .004, T) for y in (.12, W - .12)]
    [b.box(x0 + .02, -.19, .2 + i * .1, .2 + (i + 1) * .1 - .003, bm - .165, bm - .15, paint((.50, .43, .33)), 0) for i in range(int((W - .4) / .1))]        # boarded ceiling
    for y in S['posts']:
        if S['post'] == 'tapered':
            b.box(-.29, .12, y - .205, y + .205, -.3, fl + S['rail'] - .02, st, .012); b.box(-.325, .155, y - .24, y + .24, fl + S['rail'] - .02, fl + S['rail'] + .045, plain((.36, .34, .31), .8, bump=.004), .012); z0, z1 = fl + S['rail'] + .045, bm - .24; a, c = .135, .095; V = [(-.085 + sx * q, y + sy * q, z) for z, q in ((z0, a), (z1, c)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; b.mesh(V, [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], T, .006); [b.box(-.085 - q, -.085 + q, y - q, y + q, z, z + .05, T) for q, z in ((.155, z0), (.125, z1 - .055))]; snow_slab(col, Matrix.Translation(at(.02, y, fl + S['rail'] + .045)), .25, .44, .07, .03, y)
        else: b.box(-.16, -.01, y - .075, y + .075, fl, bm - .24, T); [b.box(-.17, 0, y - .085, y + .085, z, z + .1, T) for z in (fl, bm - .34)]
    def rail(p, q, side=None):
        z0, z1 = fl + .1, fl + S['rail'] - .06; n = max(2, int((q - p) / .115))
        f = (lambda a, c, e, g, z, y, m, v: b.box(e, g, a, c, z, y, m, v)) if side is None else (lambda a, c, e, g, z, y, m, v: b.box(a, c, side + e, side + g, z, y, m, v)); o = -.085 if side is None else 0
        f(p, q, o - .045, o + .045, z1, z1 + .045, T, .008); f(p, q, o - .03, o + .03, z0, z0 + .05, T, .006); [f(p + (q - p) * (i + .5) / n - .016, p + (q - p) * (i + .5) / n + .016, o - .016, o + .016, z0 + .05, z1, T, .002) for i in range(n)]
        if side is None: snow_slab(col, Matrix.Translation(at(-.085, (p + q) / 2, z1 + .044)), .095, q - p - .02, .055, .03, p * 3); m = (p + q) / 2; Z = z1 + .02; [twigs(col, at(-.02, u, Z), at(-.02, v, Z), .13, seed=int(u * 10)) for u, v in ((p + .02, m), (m, q - .02))]; bow(b, Matrix.Translation(at(.03, m, Z + .02)) @ Matrix.Rotation(PI / 2, 4, 'Z'), .12)
    c, w = S['steps']; P = S['posts']
    for p, q in zip(P, P[1:]):
        if not p < c < q: rail(p + .205, q - .205)
    rail(x0 + .06, -.31, .12); rail(x0 + .06, -.31, W - .12)
    k = 4; rise = fl / k; tread = .30                              # steps down to the walk, swept but not bare
    for i in range(1, k): z = fl - rise * i; b.box(.05 + tread * (i - 1), .05 + tread * i + .03, c - w / 2, c + w / 2, z - .04, z, dkm, .006); b.box(.05 + tread * (i - 1) - .02, .05 + tread * (i - 1), c - w / 2 + .02, c + w / 2 - .02, z - .3, z + rise - .042, T, 0); [snow_slab(col, Matrix.Translation(at(.07 + tread * (i - .5), c + s * (w / 2 - .14), z)), .24, .20, .05, .02, i + s) for s in (-1, 1)]
    for s in (-1, 1):
        y = c + s * (w / 2 + .03); b.mesh([(x, y + o, z) for o in (-.02, .02) for x, z in ((.0, fl - .04), (.0, -.2), (tread * 3 + .08, -.2), (tread * 3 + .08, rise * .6))], [(0, 1, 2, 3), (7, 6, 5, 4), (3, 0, 4, 7), (2, 3, 7, 6)], T); b.box(tread * 3 - .02, tread * 3 + .07, y - .045, y + .045, -.2, rise + .92, T); g = Mk(); g.tube([(.02, y, fl + .84), (tread * 3 + .03, y, rise + .86)], .028, T, 8); inst(col, g.mesh('handrail'), Matrix.Translation(O)); snow_slab(col, Matrix.Translation(at(tread * 3 + .025, y, rise + .92)), .1, .1, .06, .012, y)
    # roof over it, and the small gable over the steps
    F_ = Matrix(((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))); roof(b, col, F_, [(x0 + .02, zt), (.0, under(0))], -.22, W + .22, .32, S['snow'] * .82, .16, False, free=(False, True), seed=2, lip=.13)
    e = under(.32); pts = [at(.36, -.2, e + .03), at(.36, W + .2, e + .03)]
    if S['pediment']:
        y, hw, a = S['pediment']; ze = e + .01; top = [(y - hw + .16, ze + .16 * tan(a)), (y, ze + hw * tan(a)), (y + hw - .16, ze + .16 * tan(a))]; F2 = Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))); q = roof(b, col, F2, top, x0 + .02, .52, .16, S['snow'] * .72, .15, False, ends=(False, True), seed=5, lip=.05); wall(b, FRONT(.30), S['gable'], S['gable_color'], top, ze + .10, top[1][1], step=.10, inner=False); b.box(.18, .345, y - hw + .1, y + hw - .1, ze - .10, ze + .10, T, .008)
        E = [at(.575, u, z + .005) for u, z in q]; strand(col, E, .24, seed=3); pts = [[pts[0], at(.36, y - hw - .02, e + .03)], [at(.36, y + hw + .02, e + .03), pts[1]]]
    else: pts = [pts]
    for i, p in enumerate(pts): strand(col, p, .27, seed=i); glowline(col, *p, 1.9, (.10, 0, -.05))
    for y0, y1 in ((.0, 2.7), (6.1, W)): icicles(col, at(.44, y0, e + .03), at(.44, y1, e + .03), 5, .42)
    # lamps
    lz = bm - .62; y = c + .1; lantern(col, Matrix.Translation(at(-.95, y, lz)), 1.75, 0); g = Mk(); g.tube([(0, 0, .55), (0, 0, .70)], .005, plain((.02, .02, .02), .5), 5); inst(col, g.mesh('chain'), Matrix.Translation(at(-.95, y, lz))); l = light(col, at(-.95, y, lz + .2), 34, .09, (1, .60, .28), 'POINT'); l.visible_camera = False
    dy, dw, dh = S['front_door']; sx = x0 + .12; M = Matrix.Translation(at(sx, dy - dw / 2 - .30, fl + 1.62)); lantern(col, M, 1.15, 9); b.box(x0, sx - .07, dy - dw / 2 - .34, dy - dw / 2 - .26, fl + 1.72, fl + 1.86, plain((.02, .02, .022), .4, .5))
    for y in (1.3, 6.5): l = light(col, at(-1.0, y, bm - .06), 9, .5, WARM2); l.visible_camera = False
    # what lives on the porch
    zf = fl + .001; fw = firewood(col, Matrix.Translation(at(x0 + .50, .20, zf)) @ Matrix.Rotation(PI / 2, 4, 'Z') @ Matrix.Diagonal((1, 1, 1, 1)), .70, .95, r); lean = lambda x, y, a, q=0: Matrix.Translation(at(x, y, zf)) @ Matrix.Rotation(PI / 2 + q, 4, 'Z') @ Matrix.Rotation(-a, 4, 'X')
    for y, c_ in ((5.52, (.05, .20, .34)), (5.64, (.05, .20, .34)), (5.86, (.50, .06, .03))): ski(b, lean(x0 + .42, y, .17, r.uniform(-.06, .06)), c_, 1.72 if y < 5.8 else 1.5)
    g = Mk(); [g.tube([(x0 + .36, y, fl), (x0 + .08, y - .06, fl + 1.2)], .008, plain((.55, .55, .56), .25, 1), 6) or g.tube([(x0 + .11, y - .054, fl + 1.08), (x0 + .08, y - .06, fl + 1.2)], .016, plain((.03, .03, .03), .7), 6) for y in (5.74, 5.80)]; inst(col, g.mesh('poles'), Matrix.Translation(O)); sled(b, col, lean(x0 + .40, 3.80, .20))
    b.box(x0 + .30, x0 + .85, dy - .42, dy + .42, fl, fl + .014, scanmat('knitted_fleece', (.22, .15, .09), keep=.3), .004)
    for w_, d_, h_, x, y, z, a in ((.46, .36, .28, -1.42, 5.62, 0, .15), (.36, .30, .22, -1.40, 5.58, .28, -.3), (.22, .20, .16, -1.40, 5.60, .50, .5), (.34, .42, .20, -1.02, 5.30, 0, .4), (.24, .24, .24, -1.00, 5.78, 0, -.2), (.40, .30, .34, -1.75, 5.36, 0, .1), (.30, .26, .15, -1.05, 5.32, .20, .1), (.30, .34, .26, -1.55, 3.98, 0, -.3), (.20, .24, .13, -1.55, 3.98, .26, .3)): gift(b, x, y, zf + z, d_, w_, h_, r, a)
    bn = lib('painted_wooden_bench')['painted_wooden_bench']; stand(col, bn, Matrix.Translation(at(x0 + .36, 6.72, zf)) @ Matrix.Rotation(PI / 2, 4, 'Z') @ Matrix.Scale(.86, 4)); [stand(col, o, Matrix.Translation(at(x0 + .34, 6.52 + i * .42, zf + .39)) @ Matrix.Rotation(PI / 2 + .1 * i, 4, 'Z') @ Matrix.Rotation(-.25, 4, 'X') @ Matrix.Scale(.8, 4)) for i, o in enumerate(list(lib('throw_pillows_01').values())[:2])]
    [snow_slab(col, Matrix.Translation(at(-.08, (p + q) / 2, fl - .002)), .30, q - p, .05, .03, p) for p, q in ((.45, 3.12), (5.7, 7.25))]
def frontdoor(b, col):
    S = STYLE; y, w, h = S['front_door']; f = S['floor']; keep = b.M; b.M = keep @ FRONT(-S['porch']); T = paint(S['trim']); D = paint(S['door']); a, e = y - w / 2, y + w / 2; z1 = f + h
    for p, q in ((a - .11, a), (e, e + .11)): b.box(p, q, -.16, .036, f, z1 + .003, T)
    b.box(a - .13, e + .13, -.16, .042, z1, z1 + .15, T); b.box(a - .16, e + .16, -.10, .08, z1 + .15, z1 + .185, T, .01); b.box(a, e, -.16, .03, f, f + .02, plain((.25, .2, .15), .5, .4)); st = .12; g0, g1 = f + 1.10, z1 - .16; o0, o1 = -.09, -.045
    for p, q, u, v in ((a + .004, a + st, f + .022, z1 - .004), (e - st, e - .004, f + .022, z1 - .004), (a + st, e - st, f + .022, f + .24), (a + st, e - st, f + .92, g0), (a + st, e - st, g1, z1 - .004)): b.box(p, q, o0, o1, u, v, D, .005)
    m = (a + e) / 2; b.box(a + st, e - st, o0 + .012, o1 - .016, f + .24, f + .92, D, 0); [b.box(p, q, o1 - .017, o1 - .004, f + .30, f + .86, D, .008) for p, q in ((a + st + .04, m - .03), (m + .03, e - st - .04))]; b.quad([(a + st, -.068, g0), (e - st, -.068, g0), (e - st, -.068, g1), (a + st, -.068, g1)], glassy()); [b.box(p - .009, p + .009, -.08, -.052, g0, g1, D, .002) for p in (m - .115, m + .115)]
    b.box(e - .085, e - .045, o1, o1 + .012, f + .92, f + 1.12, plain((.62, .44, .16), .25, 1)); g = Mk(); g.tube([(-S['porch'] + o1 + .01, e - .065, f + 1.0), (-S['porch'] + o1 + .06, e - .065, f + 1.0), (-S['porch'] + o1 + .062, e - .15, f + 1.0)], .010, plain((.62, .44, .16), .25, 1), 8, cap=True); inst(col, g.mesh('handle'), Matrix.Translation(O)); b.M = keep
    x = -S['porch'] + .075; wreath(b, col, Matrix.Translation(at(x - .06, m, f + 1.46)) @ Matrix.Rotation(PI / 2, 4, 'Z'), .25)
    for p, q, s in ((at(x, a - .06, f + .5), at(x, a - .06, z1 + .10), 0), (at(x, e + .06, f + .5), at(x, e + .06, z1 + .10), 0), (at(x + .02, a - .12, z1 + .12), at(x + .02, e + .12, z1 + .12), .0)): twigs(col, p, q, s, r=.085, seed=int(p.y * 9 + p.z))

def garagedoor(b, g):
    keep = b.M; b.M = keep @ FRONT(-STYLE['porch']); T, D = paint(STYLE['trim']), paint(STYLE['door']); a, e = g['y'] - g['w'] / 2, g['y'] + g['w'] / 2; z = STYLE['base_h']; h = g['h'] / 4; n = max(2, round(g['w'] / .6)); [b.box(p, q, -.05, .036, z, z + g['h'], T) for p, q in ((a - .12, a), (e, e + .12))]; b.box(a - .12, e + .12, -.05, .04, z + g['h'], z + g['h'] + .15, T)
    for i in range(4): b.box(a, e, -.10, -.06, z + h * i + .003, z + h * (i + 1) - .003, D, .004); [b.box(a + (e - a) * (k + .12) / n, a + (e - a) * (k + .88) / n, -.061, -.045, z + h * (i + .2), z + h * (i + .8), D, .01) for k in range(n)]
    b.M = keep
# ---- house --------------------------------------------------------------------------------------------------------
def house(col):
    S = STYLE; b = Build(col, 'home'); b.M = Matrix.Translation(O); f = S['floor']; p = S['plate']; T = paint(S['trim']); top = roofline(); D = S['porch']; by = S['bay']; st = MATS[S['base']](); K = S['wall']; C = S['wall_color']; rj = {}
    side = [(-L, p), (-D, p)]; y, w, h = S['front_door']; H_ = lambda q: [hole(*o) for o in q]
    fz = S['porch_roof'][0] + .05; fz = p if p > fz + .6 else fz; g = S['garage']; holes = H_(S['front']) + H_(S['attic']) + [(y - w / 2, y + w / 2, f, f + h)] + ([(g['y'] - g['w'] / 2, g['y'] + g['w'] / 2, S['base_h'], S['base_h'] + g['h'])] if g else [])
    wall(b, FRONT(-D), K, C, top, S['base_h'], min(fz, max(q[1] for q in top)), holes, seed=1); wall(b, FRONT(-D), S['gable'], S['gable_color'], top, fz, max(q[1] for q in top) - .02, holes, seed=2)
    gap = [(by['x0'] + .15, by['x1'] - .15, f, p)] if by else []; wall(b, LEFT(0), K, C, side, S['base_h'], p, H_(S['left']) + gap, seed=3); wall(b, RIGHT(W), K, C, side, S['base_h'], p, H_(S['right']), seed=4); wall(b, BACK(-L), K, C, top, S['base_h'], max(q[1] for q in top) - .02, H_(S['back']), seed=5)
    for a in ((-D - .16, -D + .03, -.03, W + .03), (-L - .03, -L + .16, -.03, W + .03), (-L + .16, -D - .16, -.03, .16), (-L + .16, -D - .16, W - .16, W + .03)): b.box(*a, -.4, S['base_h'], st, .0)
    if K in ('lap', 'batten', 'shingle'):                          # corner boards
        for x, s in ((-D, 1), (-L, -1)):
            for yy, t in ((0, -1), (W, 1)): b.box(*sorted((x + s * .026, x - s * .10)), *sorted((yy + t * .002, yy + t * .028)), S['base_h'], p, T, .004); b.box(*sorted((x + s * .002, x + s * .027)), *sorted((yy - t * .11, yy + t * .001)), S['base_h'], p, T, .004)
    for i, o in enumerate(S['front']): window(b, col, FRONT(-D), *o, curtain=.17 if o[4] > 1 else .24, candle=o[4] == 1, snow=False)
    for o in S['attic']: window(b, col, FRONT(-D), *o, curtain=.15, candle=False)
    for P, lst in ((LEFT(0), S['left']), (RIGHT(W), S['right']), (BACK(-L), S['back'])): [window(b, col, P, *o, blind=.4 * (i % 2)) for i, o in enumerate(lst)]
    frontdoor(b, col); rooms(b, col); g and garagedoor(b, g)
    # main roof and its lights
    ch = S['chimney']; F2 = Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))); fx = -D + S['rake']; q = roof(b, col, F2, top, -L - .4, fx, S['eave'], S['snow'], melt=[(ch['y'], ch['x'], .75)] if ch else (), seed=1)
    E = [at(fx + .06, u, z - .075) for u, z in q]; strand(col, E, .28, seed=7); zl = q[0][1] - .02
    for k in range(len(E) - 1): glowline(col, E[k], E[k + 1], 1.6, (.12, 0, -.08))
    for (u, z), s in ((q[0], -1), (q[-1], 1)):
        a, c = at(fx, u + s * .045, z - .02), at(-L - .4, u + s * .045, z - .02); cut = [at(by['x1'] + .45, u + s * .045, z - .02), at(by['x0'] - .45, u + s * .045, z - .02)] if by and s < 0 else None
        for g in ([(a, cut[0]), (cut[1], c)] if cut else [(a, c)]): strand(col, list(g), .30, seed=int(abs(g[0].x)) + s); glowline(col, *g, 1.4, (0, s * .12, -.08)); icicles(col, g[0] + Vector((0, s * .06, 0)), g[1] + Vector((0, s * .06, 0)), 3.5, .5)
    # small cross gable over the step in the outline
    if by:
        c = (by['x0'] + by['x1']) / 2; hw = (by['x1'] - by['x0']) / 2; t2 = [(by['x0'], p), (c, p + hw * tan(S['pitch'])), (by['x1'], p)]; wall(b, LEFT(by['y']), K, C, t2, S['base_h'], p + .02, H_([by['window']]), seed=6); wall(b, LEFT(by['y']), S['gable'], S['gable_color'], t2, p + .02, t2[1][1] - .02, H_([by['attic']]) if by.get('attic') else (), seed=7)
        for x, P in ((by['x1'], FRONT), (by['x0'], BACK)): wall(b, P(x), K, C, [(by['y'], p), (-.0, p)], S['base_h'], p, seed=8); b.box(*sorted((x - .16 * (1 if P is FRONT else -1), x + .03 * (1 if P is FRONT else -1))), by['y'] - .03, .0, -.4, S['base_h'], st, 0)
        b.box(by['x0'] + .16, by['x1'] - .16, by['y'] - .03, by['y'] + .16, -.4, S['base_h'], st, 0); window(b, col, LEFT(by['y']), *by['window'], curtain=.2)
        if by.get('attic'): window(b, col, LEFT(by['y']), *by['attic'], curtain=.18)
        for x, s in ((by['x0'], -1), (by['x1'], 1)): b.box(*sorted((x + s * .028, x - s * .10)), by['y'] - .027, by['y'] - .002, S['base_h'], p, T, .004); b.box(*sorted((x + s * .002, x + s * .027)), by['y'] - .001, by['y'] + .11, S['base_h'], p, T, .004)
        r1 = t2[1][1]; back = top[0][0] + (r1 - p) / max(.01, (top[1][1] - top[0][1]) / (top[1][0] - top[0][0])); qb = roof(b, col, Matrix(((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))), t2, by['y'] - .42, back - .15, .35, S['snow'] * .95, ends=(True, False), tails=False, seed=9); E = [at(u, by['y'] - .48, z - .075) for u, z in qb]; strand(col, E, .28, seed=11); [glowline(col, E[k], E[k + 1], 1.5, (0, -.12, -.08)) for k in range(2)]
    porch(b, col)
    if ch:
        x, y, w, d, zt = ch['x'], ch['y'], ch['w'], ch['d'], ch['top']; z0 = p + .3; m = MATS[ch['mat']](); cap = plain((.34, .33, .31), .85, bump=.006); b.box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z0, zt - .16, m, .015); b.box(x - w / 2 - .06, x + w / 2 + .06, y - d / 2 - .06, y + d / 2 + .06, zt - .16, zt - .06, cap, .015); [b.box(x + s * .2 - .11, x + s * .2 + .11, y - .11, y + .11, zt - .06, zt + .14, plain((.42, .20, .11), .8), .02) for s in (-1, 1)]; [snow_slab(col, Matrix.Translation(at(x + a, y + c_, zt - .06)), e, g, .12, .04, a) for a, c_, e, g in ((0, -d / 2 + .06, w + .06, .2), (0, d / 2 - .06, w + .06, .2), (w / 2 - .01, 0, .13, d - .2), (-w / 2 + .01, 0, .13, d - .2))]
        if ch['smoke']: smoke(col, at(x + .2, y, zt + .15)); light(col, at(x + .55, y - .5, zt + .5), 5, .3, (1, .55, .25), 'POINT').visible_camera = False
    b.finish(); street.MERGE.flush(col); snowfir()
def snowfir(): street.snowify(['fir_tree_01_twig', 'fir_tree_01_bark', 'fir_tree_01_dead_branches', 'fir_sapling_medium_twigs', 'fir_sapling_medium_branches'])
def smoke(col, p):
    """Wood smoke: a few soft sheets turned to the street, lit warmly at the flue and by the dusk above. No volume."""
    def f(N):
        s = N.n('SeparateXYZ', Vector=N.n('UVMap').outputs[0]); u, v = s.outputs[0], s.outputs[1]; mp = N.n('Mapping', Vector=N.n('TexCoord').outputs['Object']); mp.name = 'drift'; warp = N.noise(1.3, 2, .5, mp.outputs[0], 1); q = N.n('VectorMath', {'operation': 'ADD'}, i0=mp.outputs[0], i1=N.n('VectorMath', {'operation': 'SCALE'}, i0=warp, Scale=.55).outputs[0]).outputs[0]
        c = N.m('ABSOLUTE', N.m('SUBTRACT', N.m('MULTIPLY', u, 2), 1)); body = N.step(N.m('ADD', c, N.m('MULTIPLY', N.m('SUBTRACT', N.noise(1.6, 4, .55, q), .5), 1.5)), .85, .05); wisp = N.step(N.noise(2.2, 5, .6, q), .34, .72); a = N.m('MULTIPLY', N.m('MULTIPLY', body, N.step(c, 1., .55)), N.m('MULTIPLY', wisp, N.m('MULTIPLY', N.step(v, 0, .04), N.step(v, 1., .25)))); a = N.m('MULTIPLY', a, .50)
        e = N.n('Emission', Color=N.mix(N.step(v, 0, .3), (1, .60, .34, 1), (.55, .62, .80, 1)), Strength=N.n('MapRange', i0=v, i1=0, i2=.35, i3=.55, i4=.23).outputs[0]); N.out(N.n('MixShader', i0=a, i1=N.n('BsdfTransparent'), i2=N.n('AddShader', i0=e, i1=N.n('BsdfTranslucent', Color=(.5, .52, .56, 1)))))
    m = dim(mat('smoke', f)); w = Vector((.25, .97, 0)); k = [Mk() for _ in range(3)]
    for j, g in enumerate(k):
        n = 22; V = []; U = []; ww = Matrix.Rotation((j - 1) * .35, 3, 'Z') @ w
        for i in range(n + 1): t = i / n; c = Vector((-1.2 * t ** 1.6, 2.6 * t ** 1.7 + .12 * math.sin(t * 9 + j * 2), 4.6 * t ** .85)) + Vector((.12 * j, .05 * j, 0)); h = .13 + 1.0 * t ** .9; V += [c - ww * h, c, c + ww * h]; U += [(0, t), (.5, t), (1, t)]
        g.add(V, [(3 * i + q, 3 * i + q + 1, 3 * i + q + 4, 3 * i + q + 3) for i in range(n) for q in (0, 1)], m); me = g.mesh('smoke'); li = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', li); me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(U, 'f')[li].ravel()); o = inst(col, me, Matrix.Translation(p), None, False); o.visible_diffuse = o.visible_glossy = False
def tick(t):
    """Chimney smoke at time t (seconds)."""
    m = bpy.data.materials.get('smoke')
    if m: m.node_tree.nodes['drift'].inputs['Location'].default_value = (.10 * t, -.16 * t, -.55 * t)

# ---- yard ---------------------------------------------------------------------------------------------------------
WALK = STYLE['steps'][0]; MAN = (6.6, -2.7)
PATHS = [([(D0 + 12., S0 + WALK), (-365.8, S0 + WALK)], .60)]        # where blocks/aspen.py clears its snow: the walk goes on through the bank to the road
def prints():
    """Footprints as (x, y, direction, size): children round the snowman, one trail across the lawn to the lit spruce, one round to the side door."""
    r = random.Random(6); out = []
    def trail(P, size=1., gait=.36, spread=.10):
        P = [Vector(p) for p in P]; side = 1; carry = 0.
        for a, c in zip(P, P[1:]):
            d = (c - a).normalized(); n = Vector((-d.y, d.x)); t = carry
            while t < (c - a).length: q = a + d * t + n * side * spread * r.uniform(.8, 1.2); out.append((q.x + r.uniform(-.02, .02), q.y, math.atan2(d.y, d.x) + side * -.12 + r.uniform(-.12, .12), size * r.uniform(.95, 1.05))); side = -side; t += gait * r.uniform(.9, 1.1)
            carry = t - (c - a).length
    trail([(9.2, WALK - .7), (8.6, 2.2), (7.7, -.6), (7.2, -1.7)]); trail([(7.5, -3.6), (6.2, -4.7), (4.4, -5.0)]); trail([(5.6, -1.6), (4.9, .6), (5.2, 2.6), (6.0, WALK - .7)], .8, .28, .08); trail([(3.0, WALK - .7), (2.3, 1.2), (1.6, -1.2), (-1.5, -2.5), (-5.8, -2.9)])
    for i in range(16): a = r.random() * 6.28; q = r.uniform(.7, 1.25); out.append((MAN[0] + q * math.cos(a), MAN[1] + q * math.sin(a), r.random() * 6.28, r.uniform(.7, 1.)))
    return out
def snow_local(x, y):
    """Snow surface in the yard, local coordinates (arrays), and how trodden it is."""
    x, y = np.asarray(x, float), np.asarray(y, float); s, d = y + S0, x + D0; g = terrain.H(s, d) - Z0; ss = terrain.ss
    h = .36 + .16 * pn(x, y, .16, 1) + .07 * pn(x, y, .45, 2) + .022 * pn(x, y, 1.7, 3) + .008 * pn(x, y, 5.5, 4)
    front = -STYLE['porch']; dx = np.maximum(np.maximum(-L - x, x - (front + 0.)), 0); dy = np.maximum(np.maximum(-y, y - W), 0); near_ = np.where((x < front) & (x > -L), dy, 9.); h += .25 * np.exp(-((near_ - .75) / .45) ** 2) * (1 + .5 * pn(x, y, .9, 6)) * ss(front - x, 0, 3.) - .10 * np.exp(-(near_ / .22) ** 2)      # what slid off the roof
    t = ss(np.exp(-((x - 12.9) / .9) ** 2), .1, 1) * .16; h += t * (1 + pn(x, y, .8, 5))
    # shovelled walk with thrown-up edges
    c = WALK + .10 * pn(x, 0 * x, .22, 8); a = np.abs(y - c); on = ss(x, -.12, .0); hw = .60 + .33 * ss(1.75 - x, 0, .6) + .05 * pn(x, 0 * x + np.sign(y - c), .8, 9); k = ss(a, hw + .10, hw - .05) * on; h += .15 * np.exp(-((a - hw - .30) / .20) ** 2) * on * (1 + 1.6 * pn(x, y, 1.6, 10)) + .05 * np.exp(-((a - hw - .30) / .3) ** 2) * on * np.abs(pn(x, y, 5, 11)); fl = .055 + .012 * pn(x, y, 2.2, 12) + .010 * pn(x, y, 7, 13); h = h * (1 - k) + fl * k; pack = k
    for px, py, a_, z in prints():
        m = (np.abs(x - px) < .3) & (np.abs(y - py) < .3)
        if not m.any(): continue
        u, v = x[m] - px, y[m] - py; u, v = u * math.cos(a_) + v * math.sin(a_), -u * math.sin(a_) + v * math.cos(a_); e = np.hypot(u / (.155 * z), v / (.066 * z * (1 + .25 * np.tanh(u * 14)))); h[m] += (-.115 * (1 - ss(e, .72, 1.12)) + .022 * np.exp(-((e - 1.35) / .25) ** 2)) * (1 - k[m])
    r = np.hypot(x - MAN[0], y - MAN[1]); h -= .05 * np.exp(-(r / 1.0) ** 2)
    r = np.hypot(x - STYLE['tree']['x'], y - STYLE['tree']['y']); h += .10 * np.exp(-((r - 1.9) / .7) ** 2) - .12 * np.exp(-(r / .9) ** 2)
    e = np.minimum(np.minimum(s - AREA[0], AREA[1] - s), np.minimum(d - AREA[2], AREA[3] - d)); m = (e < 1.6) & (e > -.01); A = street_ground()
    if A and m.any(): w = ss(e[m], .05, 1.5); h[m] = h[m] * w + (A(d[m], s[m]) - Z0 - g[m] - .006) * (1 - w)                       # meets the snow of blocks/aspen.py at the rim
    elif not A: h = h * ss(e, 0, .7) - .10 * (1 - ss(e, 0, .25))
    inn = np.minimum(np.minimum(x + L - .12, .0 - .10 - x), np.minimum(y - .12, W - .12 - y)); h = np.where(inn > 0, np.minimum(h, .12 - .4 * ss(inn, 0, .3)), h)
    b = STYLE['bay']
    if b: inn = np.minimum(np.minimum(x - b['x0'] - .1, b['x1'] - .1 - x), np.minimum(y - b['y'] - .1, 1 - y)); h = np.where(inn > 0, np.minimum(h, .12 - .4 * ss(inn, 0, .3)), h)
    return g + h, pack
def street_ground():
    try: from blocks import aspen; return aspen.height
    except Exception: return None
def settle(inset=.45):
    """Lowers the ground of blocks/aspen.py inside AREA, so that only the snow of yard() shows there. yard() does this itself when that ground already exists."""
    for o in bpy.data.objects:
        if o.name.startswith('aspen_ground') and not o.get('settled'):
            n = len(o.data.vertices); v = np.empty(n * 3, 'f'); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); k = (v[:, 1] > AREA[0] + inset) & (v[:, 1] < AREA[1] - inset) & (v[:, 0] > AREA[2] + inset) & (v[:, 0] < AREA[3] - inset); v[k, 2] -= 1.; o.data.vertices.foreach_set('co', v.ravel()); o.data.update(); o['settled'] = 1
def snow_h(s, d):
    """Snow surface in the yard in world coordinates."""
    return snow_local(np.atleast_1d(np.asarray(d, float) - D0), np.atleast_1d(np.asarray(s, float) - S0))[0] + Z0
zat = lambda x, y: float(snow_local(np.array([x]), np.array([y]))[0][0])
def yardsnow():
    def f(N):
        g = N.n('NewGeometry').outputs['Position']; c, r, bm = scan(N, 'snow_02', 1.2, 1., .045); c2, r2, b2 = scan(N, 'asphalt_snow', 1, .8, .015); pk = N.m('MULTIPLY', N.attr('lit').outputs['Fac'], N.step(N.noise(1.5, 5, .62, g), .36, .60)); fine = N.n('Bump', Strength=.5, Distance=.010, Height=N.noise(55, 4, .65, g), Normal=bm); sp = N.step(N.noise(800, 0, .5, g), .70, .78)
        N.out(principled(N, Base_Color=N.mix(N.m('MULTIPLY', pk, .8), N.mix(.82, c, (.86, .90, .97, 1)), N.mix(.45, c2, (.52, .56, .65, 1))), Roughness=N.m('SUBTRACT', .6, N.m('MULTIPLY', sp, .4)), Normal=fine.outputs[0], Sheen_Weight=.1, Specular_IOR_Level=N.m('ADD', .32, N.m('MULTIPLY', sp, .8))))
    return mat('yardsnow', f)
def yard(col):
    S = STYLE; x0, x1, y0, y1 = AREA[2] - D0, AREA[3] - D0, AREA[0] - S0, AREA[1] - S0; r = random.Random(2)
    X = np.r_[np.arange(x0, -2.6, .13), np.arange(-2.6, x1, .042), x1]; Y = np.arange(y0, y1 + .02, .046); gx, gy = np.meshgrid(X, Y, indexing='ij'); h, pk = snow_local(gx, gy); k = Mk(); k.grid(np.stack([gx, gy, h], -1), yardsnow(), lit=pk.ravel()); inst(col, k.mesh('yard'), Matrix.Translation(O))
    # clods thrown up by the shovel
    ico = np.array([(0, 0, 1), (.89, 0, .45), (.28, .85, .45), (-.72, .53, .45), (-.72, -.53, .45), (.28, -.85, .45), (.72, .53, -.45), (-.28, .85, -.45), (-.89, 0, -.45), (-.28, -.85, -.45), (.72, -.53, -.45), (0, 0, -1)]); IF = np.array([(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5), (0, 5, 1), (1, 6, 2), (2, 7, 3), (3, 8, 4), (4, 9, 5), (5, 10, 1), (2, 6, 7), (3, 7, 8), (4, 8, 9), (5, 9, 10), (1, 10, 6), (11, 7, 6), (11, 8, 7), (11, 9, 8), (11, 10, 9), (11, 6, 10)]); rg = np.random.default_rng(3); n = 520; cx = rg.uniform(1.4, x1 - .5, n); cy = WALK + rg.choice((-1, 1), n) * (.66 + np.abs(rg.normal(.18, .20, n))); cr = .018 + .055 * rg.random(n) ** 2.6; cz = snow_local(cx, cy)[0]; V = (np.stack([cx, cy, cz + cr * .3], -1)[:, None] + ico[None] * rg.uniform(.7, 1.25, (n, 12, 1)) * cr[:, None, None]).reshape(-1, 3); k = Mk(); k.add(V, (IF[None] + 12 * np.arange(n)[:, None, None]).reshape(-1, 3), SNOW()); inst(col, k.mesh('clods'), Matrix.Translation(O))
    for i in range(5):                                             # lanterns on the banks of the walk
        for s in (-1, 1): x = 2.3 + i * 2.35 + s * .12; y = WALK + s * (.98 + r.uniform(-.05, .05)); lantern(col, Matrix.Translation(at(x, y, zat(x, y) - .015)) @ Matrix.Rotation(r.uniform(-.4, .4), 4, 'Z'), 1.1, 2.8)
    snowman(col); shrubs(col); t = S['tree']
    if t: spruce(col, t)
    if S['fence']: fence(col)
    snowfir(); settle()
def blob(k, c, r, m, sq=.94, seed=0, n=44, lump=.05):
    """Hand-rolled snowball."""
    a = np.linspace(0, PI, n // 2 + 1); th = np.arange(n) * 2 * PI / n; A, T_ = np.meshgrid(a, th, indexing='ij'); q = r * (1 + lump * pn(np.cos(T_) * np.sin(A) * 2.2 + seed, np.sin(T_) * np.sin(A) * 2.2 + np.cos(A) * 1.7, 1., 21) + lump * .5 * pn(np.cos(T_) * np.sin(A) * 6 + seed, np.sin(T_) * np.sin(A) * 6 + np.cos(A) * 4, 1., 22)); k.grid(np.stack([c[0] + q * np.sin(A) * np.cos(T_), c[1] + q * np.sin(A) * np.sin(T_), c[2] + q * sq * np.cos(A)], -1), m, True)
def snowman(col, face=-.28):
    """Three rolled balls, coal, a carrot, stick arms, a red scarf and an old felt hat. Local x = the way he looks."""
    k = Mk(); sn = SNOW(); coal = plain((.012, .012, .013), .5); z = zat(*MAN) - .06; M = Matrix.Translation(at(*MAN, z)) @ Matrix.Rotation(face, 4, 'Z'); blob(k, (0, 0, .38), .45, sn, .92, 1); blob(k, (.02, .02, .98), .33, sn, .92, 4); blob(k, (.0, .0, 1.44), .225, sn, .96, 7); rr = random.Random(1)
    def dot(a, e, c, r, s=.022): p = (c[0] + r * math.cos(e) * math.cos(a), c[1] + r * math.cos(e) * math.sin(a), c[2] + r * math.sin(e)); blob(k, p, s * rr.uniform(.85, 1.15), coal, .9, rr.random() * 9, 8, .3)
    hc = (0, 0, 1.44); [dot(a, .22, hc, .222, .024) for a in (-.36, .36)]; [dot(a, -.42 - .16 * (1 - (a / .5) ** 2), hc, .222, .015) for a in (-.5, -.25, 0, .25, .5)]; [dot(0, e, (.02, .02, .98), .325, .023) for e in (.42, .1, -.22)]
    k.tube([(.18, 0, 1.45), (.30, .005, 1.447), (.44, .02, 1.43)], [.030, .021, .003], plain((.62, .19, .025), .6, bump=.003), 9, cap=True); br = plain((.10, .07, .05), .9)
    for s in (-1, 1): e = (.10, s * .82, 1.32 if s > 0 else 1.18); k.tube([(0, s * .26, 1.02), (.05, s * .55, 1.12), e], [.015, .012, .007], br, 6); [k.tube([e, (e[0] + dx, e[1] + s * dy, e[2] + dz)], [.007, .003], br, 5) for dx, dy, dz in ((.02, .10, .10), (.05, .13, .0), (-.02, .05, .13))]
    sc = scanmat('knitted_fleece', (.50, .02, .022), keep=.08); a = np.linspace(0, 2 * PI, 25); k.grid([[(1.0 * q * math.cos(t), q * math.sin(t), 1.262 + dz + .012 * math.sin(3 * t)) for q, dz in ((.17, .05), (.225, .055), (.245, .0), (.225, -.05), (.17, -.055))] for t in a], sc); [k.add([(.245 + .20 * t * (1 - .35 * t), y + dy + .03 * math.sin(t * 5), 1.24 - .42 * t * ln) for t in (0, .25, .5, .75, 1) for dy in (-.045, .045)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(4)], sc) for y, ln in ((.09, 1.), (.15, .78))]
    fe = plain((.035, .030, .028), .85, bump=.002); k.lathe([(0, 1.862), (.115, 1.858), (.135, 1.835), (.146, 1.70), (.156, 1.645)], fe, 22, (-.02, 0, 0)); k.lathe([(.156, 1.645), (.245, 1.637), (.25, 1.625), (.156, 1.625)], fe, 26, (-.02, 0, 0)); k.lathe([(.160, 1.65), (.157, 1.695), (.150, 1.70)], velvet(), 22, (-.02, 0, 0)); k.lathe([(0, 1.905), (.075, 1.90), (.120, 1.872), (.128, 1.85)], sn, 18, (-.02, 0, 0)); inst(col, k.mesh('snowman'), M); l = light(col, M @ Vector((1.9, -1.0, .9)), 5, .3, WARM2, 'POINT'); l.visible_camera = l.visible_glossy = False
def shrubs(col):
    """Low evergreens at the foot of the porch, rounded over with snow, net lights shining through."""
    r = random.Random(5); T = [lib('fir_tree_01')[f'fir_tree_01_twig_tip_{k}_LOD1'] for k in 'abd']
    for x, y, q in ((.62, .55, .44), (.70, 1.50, .50), (.62, 2.45, .42), (.66, 6.15, .43), (.62, 7.05, .47)):
        z = zat(x, y) + .02; k = Mk(); blob(k, (0, 0, .06), q * .80, plain((.012, .022, .012), .9), .80, y * 3, 30, .2); [blob(k, (q * dx, q * dy, q * dz), q * w, SNOW(), .46, y * 3 + dx * 9, 34, .30) for dx, dy, dz, w in ((0, 0, .60, .70), (.36, .28, .38, .40), (.30, -.38, .36, .42), (-.1, -.55, .34, .38), (-.05, .58, .34, .36))]; inst(col, k.mesh('shrub'), Matrix.Translation(at(x, y, z))); P = []
        for i in range(230): a = r.random() * 6.28; e = r.uniform(-.15, .95); street.MERGE.add(r.choice(T), Matrix.Translation(at(x + q * .72 * math.cos(a) * math.cos(e), y + q * .72 * math.sin(a) * math.cos(e), z + .04 + q * .55 * math.sin(e))) @ Matrix.Rotation(a - PI / 2, 4, 'Z') @ Matrix.Rotation(e + r.uniform(-.3, .3), 4, 'X') @ Matrix.Scale(r.uniform(.13, .21), 4))
        for i in range(46): a = i * 2.4; e = math.asin(min(1, (i + .5) / 46 * 1.0)); P.append(at(x + q * 1.08 * math.cos(a) * math.cos(e), y + q * 1.08 * math.sin(a) * math.cos(e), z + .08 + q * .90 * math.sin(e)))
        bulb(col, P, (1, .56, .21), .013); l = light(col, at(x + .75, y - .1, z + .45), 3.2, .3, WARM2, 'POINT'); l.visible_camera = l.visible_glossy = False
    street.MERGE.flush(col)
def spruce(col, t):
    """The lit tree: b500's spruce with softer light and more boughs inside."""
    from blocks import b500 as B; x, y, z, k = D0 + t['x'], S0 + t['y'], Z0 + zat(t['x'] + .9, t['y']) - .15, t['scale']; old = B.bulbs, B.light; B.bulbs = lambda c, P, C, r=.02: [bulb(c, P[i::len(C)], (1, .56, .21) if q == (1, .62, .25) else q, r * .85, 13) for i, q in enumerate(C)]; B.light = lambda c, p, e, *a, **kw: light(c, p, e * .42, *a, **kw)
    try: B.littree(col, x, y, z, t['kind'], k, t['style'], gap=.72, step=.27)
    finally: B.bulbs, B.light = old
    F_ = lib('fir_sapling_medium'); [put(col, F_[n], TRS(x, y, z + dz * k, a, (w * k, w * k, h * k))) for n, dz, a, w, h in (('fir_sapling_medium_b_LOD1', -.1, 2.1, 1.22, .95), ('fir_sapling_medium_c_LOD1', .7, 4.4, 1.18, 1.12), ('fir_sapling_medium_a_LOD1', 1.2, 5.6, 1.0, .72))]
def fence(col):
    """Weathered split rails along the front, half buried, with a gap at the walk."""
    k = Mk(); m = scanmat('weathered_plank_siding', (.36, .28, .20), keep=.5); r = random.Random(9); x = 10.45; run = [[AREA[0] - S0 + .8 + i * 2.62 for i in range(5)], [WALK + 1.35, W + .75]]; run[0] = [run[0][0] + (WALK - 1.35 - run[0][0]) * i / 4 for i in range(5)]
    for ys in run:
        for y in ys: z = zat(x, y); k.tube([(x, y, z - .4), (x + r.uniform(-.02, .02), y, z + .78)], [.075, .066], m, 7, cap=True); snow_slab(col, Matrix.Translation(at(x, y, z + .775)), .13, .13, .11, .02, y)
        for a, c in zip(ys, ys[1:]):
            for h, dx in ((.27, .05), (.62, -.04)):
                za, zc = zat(x, a) + h + r.uniform(-.03, .03), zat(x, c) + h + r.uniform(-.03, .03); P = [(x + dx + r.uniform(-.015, .015), a - .1 + (c - a + .2) * t, za + (zc - za) * t - .02 * math.sin(PI * t)) for t in np.linspace(0, 1, 6)]; k.tube(P, [.036, .048, .052, .05, .047, .035], m, 6, cap=True); Mx = Matrix.Translation(at(x + dx, (a + c) / 2, (za + zc) / 2 + .038)) @ Matrix.Rotation(math.atan2(zc - za, c - a), 4, 'X'); snow_slab(col, Mx, .075, c - a - .1, .085, .028, a + h)
    inst(col, k.mesh('fence'), Matrix.Translation(O))
