"""Lincoln Avenue between the facades: snowed-in road, berms, lit street trees, lamps, signals, parked cars and street furniture.
Z (a number or a function of s) is always the ROAD height; the sidewalk lies KERB above it. For single props, z is the height of
the surface they stand on (sidewalk, or road for cars). Everything repeated shares mesh data; build(col, s0, s1, Z) makes it all."""
import re
from facade import *
KERB = .15; CX = 1.25; EDGE = {-1: -9.8, 1: 12.3}; XS = (252, 366, 483, 597, 714, 829, 945, 1061); SIGNALS = (483, 597, 714, 945); HALF = 7.5; LANE = 3.46; TREE_GLOW = 55; BULB_STEPS, BULB_GROW = 9, 1.25; WHITE = (1, .66, .33)
NAMES_ = {366: '10th Street', 483: '9th Street', 597: '8th Street', 714: '7th Street', 829: '6th Street', 945: '5th Street'}
zf = lambda Z: Z if callable(Z) else (lambda s: Z)
sm = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
_G = np.random.default_rng(3).normal(size=(4096, 2)); _G /= np.linalg.norm(_G, axis=1, keepdims=True)
def pn(x, y, f, k=0):
    """Vectorised 2D gradient noise, about -0.7..0.7."""
    x, y = np.asarray(x, float) * f + 311.7 + k * 17.3, np.asarray(y, float) * f + 97.1 + k * 5.9; i, j = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); u, v = x - i, y - j; q = lambda a, b: (lambda g: g[..., 0] * (u - a) + g[..., 1] * (v - b))(_G[((i + a) * 73856093 ^ (j + b) * 19349663 ^ k * 83492791) & 4095]); s = lambda t: t * t * t * (t * (6 * t - 15) + 10); a, b = s(u), s(v); return (q(0, 0) * (1 - a) + q(1, 0) * a) * (1 - b) + (q(0, 1) * (1 - a) + q(1, 1) * a) * b

# ---- shared mesh data ----
_c = {}
class Mk:
    """Collects grids and tubes with several materials into one mesh."""
    def __init__(s): s.V, s.F, s.I, s.n, s.m, s.at = [], [], [], 0, [], []
    def add(s, V, F, m, lit=0., flat=False):
        if m not in s.m: s.m.append(m)
        V = np.asarray(V, float).reshape(-1, 3); F = np.asarray(F, int); s.F.append((F + s.n, s.m.index(m), flat)); s.V.append(V); s.at.append(np.full(len(V), lit) if np.isscalar(lit) else lit); s.n += len(V)
    def grid(s, P, m, loop=False, lit=0., flip=False, flat=False):
        P = np.asarray(P, float); a, b = P.shape[:2]; i, j = np.meshgrid(np.arange(a - 1), np.arange(b if loop else b - 1), indexing='ij'); j2 = (j + 1) % b; F = np.stack([i * b + j, i * b + j2, (i + 1) * b + j2, (i + 1) * b + j], -1).reshape(-1, 4); s.add(P, F[:, ::-1] if flip else F, m, lit, flat)
    def box(s, x0, x1, y0, y1, z0, z1, m): V = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]; F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; s.add([V[i] for f in F for i in f], np.arange(24).reshape(6, 4), m, flat=True)
    def tube(s, P, r, m, n=6, lit=0., cap=False):
        """Tube along points P (k, 3) with radii r."""
        P = np.asarray(P, float); r = np.broadcast_to(r, len(P)); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; u = np.cross(T, (0, 0, 1.) if abs(T[0, 2]) < .9 else (1., 0, 0)); u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-9; w = np.cross(T, u); a = np.arange(n) * 2 * PI / n; R_ = P[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * w[:, None])
        if cap: R_ = np.concatenate([P[:1, None].repeat(n, 1), R_, P[-1:, None].repeat(n, 1)])
        s.grid(R_, m, True, lit)
    def lathe(s, prof, m, n=16, c=(0, 0, 0), flute=0, lit=0.):
        a = np.arange(n) * 2 * PI / n; s.grid([[(c[0] + r * (1 - flute * (i % 2)) * math.cos(t), c[1] + r * (1 - flute * (i % 2)) * math.sin(t), c[2] + z) for i, t in enumerate(a)] for r, z in prof], m, True, lit)
    def mesh(s, name):
        me = bpy.data.meshes.new(name); V = np.concatenate(s.V); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f').ravel()); L = np.concatenate([f.ravel() for f, _, _ in s.F]); k = np.concatenate([np.full(len(f), f.shape[1]) for f, _, _ in s.F]); me.loops.add(len(L)); me.loops.foreach_set('vertex_index', L.astype('i')); me.polygons.add(len(k)); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(k)[:-1]].astype('i')); [me.materials.append(m) for m in s.m]
        me.polygons.foreach_set('material_index', np.concatenate([np.full(len(f), i) for f, i, _ in s.F]).astype('i')); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.concatenate([np.full(len(f), not fl) for f, _, fl in s.F])); me.attributes.new('lit', 'FLOAT', 'POINT').data.foreach_set('value', np.concatenate(s.at).astype('f')); return me
def shared(key, fn):
    if key not in _c: _c[key] = fn()
    return _c[key]
def bake(key, fn):
    """Runs a builder once in a scratch collection and keeps plain evaluated meshes, ready to instance."""
    if key not in _c:
        t = bpy.data.collections.new('tmp'); bpy.context.scene.collection.children.link(t); fn(t); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); out = []
        for o in list(t.objects):
            if o.type in ('MESH', 'FONT'): me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); me.transform(o.matrix_world); out.append((me, o.visible_shadow))
        [bpy.data.objects.remove(o) for o in list(t.objects)]; bpy.data.collections.remove(t); _c[key] = out
    return _c[key]
def inst(col, me, M, color=None, shadow=True):
    o = bpy.data.objects.new(me.name, me); o.matrix_world = M; col.objects.link(o)
    if color: o.color = (*color, 1)
    if not shadow: o.visible_shadow = False
    return o
def place(col, key, fn, M): return [inst(col, me, M, None, sh) for me, sh in bake(key, fn)]
def dim(g): g.cycles.emission_sampling = 'NONE'; return g
black = lambda: plain((.012, .013, .014), .38, .3, coat=.25, bump=.004)
def octs(P, r=.012):
    """Tiny eight-sided bulbs."""
    P = np.asarray(P); o = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1.3), (0, 0, -1.3)]) * r; F = np.array([(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]); return (P[:, None] + o[None]).reshape(-1, 3), (F[None] + 6 * np.arange(len(P))[:, None, None]).reshape(-1, 3)

# ---- where things stand (fixed for the whole avenue, so any stretch can be built alone) ----
SHELTER = [(-1, 436.6), (-1, 669.6), (1, 523.5)]; NOTREE = [(1, 557, 569)]; POLES = [(-1, 435 - 6.2)]; OPEN = [(-1, 879.5, 892.5)]; seen = lambda s, sd: not any(sd == q and a < s < b for q, a, b in OPEN)      # OPEN: nothing tall in front of the courthouse door
COLORS = [(.55, .56, .57), (.30, .31, .33), (.045, .047, .05), (.012, .012, .014), (.62, .62, .6), (.02, .05, .13), (.025, .07, .055), (.16, .015, .015), (.33, .27, .19), (.05, .13, .2)]
def layout():
    """Fixed positions: trees (s, side, variant, flip, scale), lamps, cars (s, side, kind, colour, dx, yaw, deep), benches, gaps in the banks, ..."""
    if 'lay' in _c: return _c['lay']
    r = random.Random(41); T, L, C, B, G, H, K = [], [], [], [], [], [], []
    for c0, c1 in zip(XS, XS[1:]):
        for sd in (-1, 1):
            a, b = c0 + 15, c1 - 13; n = max(2, round((b - a) / 28)); ls = [a + (b - a) * i / n + (r.uniform(-1.5, 1.5) if 0 < i < n else 0) for i in range(n + 1)]; L += [(s, sd) for s in ls if not any(q == sd and abs(s - p) < 3.6 for q, p in SHELTER) and not (s == (ls[0] if sd > 0 else ls[-1]) and (c0 if sd > 0 else c1) in NAMES_)]
            bad = lambda s, g: any(q == sd and abs(s - p) < 3.2 + g for q, p in SHELTER) or any(q == sd and p < s < e for q, p, e in NOTREE) or any(q == sd and abs(s - p) < 1.5 + g for q, p in POLES); s = c0 + 18.5 + r.random() * 2
            while s < c1 - 15:
                l = min(ls, key=lambda q: abs(q - s)); s += 0 if abs(l - s) > 2.3 else 2.4 - (s - l)
                if not bad(s, 1.2): v = r.randrange(4); T.append((s, sd, (v + 1 + len(T) % 3) % 4 if T and T[-1][1:3] == (sd, v) else v, r.random() < .5, r.uniform(.88, 1.08)))
                u = s + r.uniform(3.2, 4.4)
                if r.random() < .5 and not bad(u, 1) and min(abs(q - u) for q in ls) > 3.4: B.append((u, sd))
                s += r.uniform(8.2, 10.2)
            s = c0 + 17
            while s < c1 - 16:
                if r.random() < .43 and not any(q == sd and abs(s - p) < 7.5 for q, p in SHELTER): k = r.choices(['suv', 'suvbox', 'wagon', 'sedan', 'pickup'], [4, 1.6, 3, 2.2, 2.6])[0]; k = {'pickup': 'wagon'}.get(k, 'pickup') if C and C[-1][1] == sd and C[-1][2][:3] == k[:3] else k; C.append((s + r.uniform(-.5, .5), sd, k, r.randrange(len(COLORS)), r.uniform(-.1, .12), r.uniform(-.02, .02), r.randrange(2)))
                s += 6.7
            s = c0 + 24 + r.random() * 8
            while s < c1 - 18: G.append((s, sd)); s += r.uniform(17, 27)
            K += [(ls[0] + 1.6, sd), (ls[-1] - 1.7, sd)]; H.append((c0 + 13.4 if sd < 0 else c1 - 11.6, sd))
    _c['lay'] = dict(trees=[t for t in T if seen(t[0], t[1])], lamps=L, cars=C, benches=B, gaps=G, hydrants=H, bins=K); return _c['lay']
def plots():
    """Real building footprints, so the snow never rises through a shop floor."""
    if 'plots' not in _c:
        out, sd = [], -1; p = os.path.join(A, '..', 'steamboat', 'frontages.txt')
        for l in open(p) if os.path.exists(p) else []:
            if l.startswith('==='): sd = -1 if 'LEFT' in l else 1
            m = re.match(r'\s*(-?[\d.]+)-\s*(-?[\d.]+) w\s+([\d.]+) set\s+([\d.]+) dep\s+([\d.]+)', l)
            if m and float(m[3]) > 3: out.append((sd, *(float(m[i]) for i in (1, 2, 4, 5))))
        _c['plots'] = out
    return _c['plots']

# ---- ground ----
def surface(x, s):
    """Snow height above the road datum, bare-ness and dirt, for arrays of points."""
    L = layout(); rt = x > CX; a = np.where(rt, x - EDGE[1], EDGE[-1] - x); c = np.asarray(XS, float)[np.abs(s[..., None] - np.asarray(XS)).argmin(-1)]; b = np.abs(s - c) - HALF; r = 3.; k = np.where((a < r) & (b < r), r - np.hypot(np.maximum(r - a, 0), np.maximum(r - b, 0)), np.minimum(a, b)); on = sm(k, -.06, .04); n1, n4, n9 = pn(x, s, .9), pn(x, s, 3.7, 1), pn(x, s, 9, 2); big = pn(x, s, .28, 3)
    # wheel ruts: four driving lanes (the turning lane in the middle belongs to the sleigh), and the cross streets
    rut = np.zeros_like(x); wander = .22 * pn(s * 0, s, .035, 4) + .05 * pn(s * 0, s, .2, 5)
    for q in (-2, -1, 1, 2):
        for w in (-.78, .78): rut = np.maximum(rut, np.exp(-((x - CX - q * LANE - w - wander * (1 + .3 * q)) / .2) ** 2) * (1 - on) * (1. if abs(q) == 1 else .8))
    for q in (-1.9, 1.9):
        for w in (-.78, .78): rut = np.maximum(rut, .8 * np.exp(-((s - c - q - w - .1 * pn(x, s * 0, .1, 6)) / .2) ** 2) * sm(np.abs(x - CX), 7, 12) * (1 - on))
    turn = np.exp(-((np.hypot(a - 5.5, b - 5.5) - 9.5) / .25) ** 2) * (b < 3) * (a < 4) * (1 - on) * .5; rut = np.maximum(rut, turn) * (.62 + .5 * sm(big + .3 * n1, -.35, .3)); fade = sm(np.abs(x), 1.6, 2.3) * .45 + .55; h = .02 * n1 + .010 * n4 + .004 * n9 - .038 * rut + .012 * sm(rut, .03, .3) * (1 - sm(rut, .3, .8))
    # sidewalk: trodden, slightly dished along the walking line
    h = h * (1 - on) + on * (KERB + .012 * pn(x, s, 1.6, 7) + .010 * pn(x, s, 6, 8) - .014 * np.exp(-((k - 2.3) / .8) ** 2))
    # ploughed banks on both kerbs
    par = np.zeros_like(x); gap = np.ones_like(x); s1 = s[:, 0]
    for q, sel in ((-1, ~rt), (1, rt)):
        p = np.max([1 - sm(np.abs(s1 - e[0]), 2.7, 3.5) for e in L['cars'] if e[1] == q] or [s1 * 0], 0)[:, None]; g = np.min([sm(np.abs(s1 - e[0]), .5, 1.3) for e in L['gaps'] if e[1] == q] + [sm(np.abs(s1 - e[1]), 2.6, 3.8) for e in SHELTER if e[0] == q] or [s1 * 0 + 1], 0)[:, None]; par = np.where(sel, p, par); gap = np.where(sel, .12 + .88 * g, gap)
    linc = sm(b, 2.2, 4.5); gap = np.where(b > a, gap * linc + .1 * (1 - linc), .1 + .7 * sm(a, 2.6, 4.8)); m = np.where(k < 0, k + .15 * (1 - par), k); w = np.where(m < 0, .85 * (1 - par) + .30 * par, .58); H = (.62 + .34 * pn(x, s, .33, 9) + .22 * pn(x, s, 1.3, 10)) * (1 - .22 * par) * gap; mask = np.exp(-np.abs(m / w) ** 2.4); chunk = np.abs(pn(x, s, 2.6, 11)) * .30 + np.abs(pn(x, s, 6.5, 12)) * .17 + np.abs(pn(x, s, 13, 15)) * .07 - .10; h = h + mask * np.maximum(H, 0) + mask * chunk * gap
    # yards behind the facades; footprints of real buildings sink out of sight
    dep = np.abs(x); h += .06 * sm(k, 4.5, 7) * (1 + 1.5 * pn(x, s, .25, 13))
    for q, p0, p1, st, dp in plots():
        if p1 < s1.min() or p0 > s1.max(): continue
        ins = (rt == (q > 0)) & (s > p0 - .1) & (s < p1 + .1); h = np.where(ins & (dep > st - .15), np.minimum(h, KERB - .02), h); h = np.where(ins & (s > p0 + .35) & (s < p1 - .35) & (dep > st + .5) & (dep < st + dp - 1.), KERB - .4, h)
    walk = on * sm(pn(x, s, .7, 14) + .4 * n4 + .5 * np.exp(-((k - 2.2) / 1.) ** 2), .15, .6) * (1 - mask) * .55 * (1 - sm(k, 3.6, 4.6) * linc); bare = np.clip(np.maximum(rut * fade * (.35 + .65 * sm(big + .5 * n1 + .25 * n4, -.45, .25)), walk), 0, 1) * (1 - sm(mask * gap, .05, .3)); dirt = np.clip(mask * gap * sm(-k + .25 * n4, -.25, .7) * .8 + .62 * sm(rut, .05, .8) + .34 * (1 - on) * sm(np.abs(x), 1.5, 4), 0, 1); return h, bare, dirt
def trackimg():
    """4 x 16 m height map of runner grooves and hoof prints on trodden snow; repeats along the street."""
    if 'trk' in _c: return _c['trk']
    nx, ny = 800, 3200; q = 200.; g = np.random.default_rng(8); X = (np.arange(nx) + .5) / q - 2; Y = (np.arange(ny) + .5) / q
    def fn(f0, p): fx = np.fft.rfftfreq(nx, 1 / q)[None]; fy = np.fft.fftfreq(ny, 1 / q)[:, None]; f = np.hypot(fx, fy); n = np.fft.irfft2(np.fft.rfft2(g.normal(size=(ny, nx))) * np.where(f > 0, 1 / (1 + (f / f0) ** p), 0), (ny, nx)); return n / n.std()
    h = .004 * fn(1.5, 2.2) + .0022 * fn(9, 2.5); w = 2 * PI / 16
    for x0, ph, d, wa in ((0, .3, .026, .08), (.13, 2.1, .008, 1), (-.2, 4.2, .006, 1)):      # the deepest pair lies exactly under the runners (hero.sleigh: .52 m either side)
        for sd in (-.52, .52): e = np.abs(X[None] - x0 - sd - wa * (.05 * np.sin(w * Y + ph) + .02 * np.sin(3 * w * Y + ph * 2))[:, None]); h += -d * (1 - sm(e, .018, .034)) + .5 * d * np.exp(-((e - .05) / .016) ** 2)
    def hoof(cx, cy, a, d, k):
        i0, i1 = int((cx - .12 + 2) * q), int((cx + .12 + 2) * q); jj = np.arange(int((cy - .14) * q), int((cy + .14) * q))
        if i0 < 0 or i1 >= nx: return
        u, v = np.meshgrid(X[i0:i1] - cx, jj / q - cy); u, v = u * math.cos(a) + v * math.sin(a), -u * math.sin(a) + v * math.cos(a); e = np.minimum(*[np.hypot((u - t * (.021 * k + .006 * v / .05)) / (.019 * k), v / (.05 * k)) for t in (-1, 1)]); h[np.ix_(jj % ny, np.arange(i0, i1))] += -d * (1 - sm(e, .75, 1.1)) + .35 * d * np.exp(-((e - 1.35) / .22) ** 2)
    for lane in (-.43, .43):
        for t in range(5):
            y = g.random() * 1.4
            while y < 16: [hoof(lane + g.normal(0, .07) + o, y + dy + g.normal(0, .06), g.normal(0, .16), g.uniform(.010, .026), g.uniform(.9, 1.12)) for o, dy in ((-.09, 0), (.09, .68))]; y += 1.45
    h = np.clip((h + .045) / .07, 0, 1); im = bpy.data.images.new('tracks', nx, ny, float_buffer=True, is_data=True); px = np.ones((ny, nx, 4), 'f'); px[..., :3] = h[..., None]; im.pixels.foreach_set(px.ravel()); im.pack(); _c['trk'] = im; return im
def groundmat():
    def f(N):
        g = N.n('NewGeometry').outputs['Position']; s = N.n('SeparateXYZ', Vector=g); bare, dirt = N.attr('bare').outputs[2], N.attr('dirt').outputs[2]; c, r, b = scan(N, 'snow_02', 1, .8, .03); c2, r2, b2 = scan(N, 'asphalt_snow', 1, .8, .02); ns = N.noise(1.7, 6, .66, g); nf = N.noise(11, 5, .65, g)
        uv = N.n('CombineXYZ', X=N.m('DIVIDE', N.m('ADD', N.attr('lane').outputs[2], 2), 4), Y=N.m('DIVIDE', s.outputs[1], 16)); t = N.n('TexImage', {'image': trackimg(), 'interpolation': 'Cubic'}, Vector=uv).outputs[0]; fd = N.m('MULTIPLY', N.attr('trail').outputs[2], N.step(N.m('ABSOLUTE', N.attr('lane').outputs[2]), 1.9, 1.2)); tr = N.n('Bump', Strength=fd, Distance=.075, Height=t, Normal=b); hol = N.m('MULTIPLY', fd, N.step(t, .62, .28))
        fine = N.n('Bump', Strength=.45, Distance=.010, Height=N.noise(70, 4, .65, g), Normal=tr); lum = N.n('Bump', Strength=.5, Distance=.05, Height=N.noise(5, 5, .6, g), Normal=fine); base = N.mix(.75, c, (.86, .90, .97, 1)); grime = N.m('MULTIPLY', dirt, N.step(N.m('ADD', N.m('MULTIPLY', ns, .6), N.m('MULTIPLY', nf, .4)), .36, .62)); base = N.mix(N.m('MULTIPLY', grime, .75), base, (.36, .335, .31, 1)); base = N.mix(N.m('MULTIPLY', hol, .4), base, (.50, .56, .68, 1)); base = N.mix(N.m('MULTIPLY', fd, .12), base, (.7, .72, .76, 1))
        white = principled(N, Base_Color=base, Roughness=N.m('SUBTRACT', .58, N.m('MULTIPLY', dirt, .16)), Normal=lum, Sheen_Weight=.1, Specular_IOR_Level=.45); k = N.m('MULTIPLY', N.step(N.m('ADD', bare, N.m('ADD', N.m('MULTIPLY', N.m('SUBTRACT', ns, .5), 1.3), N.m('MULTIPLY', N.m('SUBTRACT', nf, .5), 1.7))), .30, 1.02), .80); wet = principled(N, Base_Color=N.mix(.35, c2, (.42, .46, .54, 1)), Roughness=N.m('MULTIPLY', r2, .5), Normal=b2, Specular_IOR_Level=.7); N.out(N.n('MixShader', i0=k, i1=white, i2=wet))
    return mat('avenue', f)
def clods(col, s0, s1, Z):
    """Lumps thrown off the plough along the foot and flanks of the banks."""
    g = np.random.default_rng(int(s0 * 10)); n = int((s1 - s0) * 34); s = g.uniform(s0, s1, n); sd = g.choice((-1, 1), n); k = -.55 + g.gamma(1.6, .28, n) * g.choice((-1, 1), n, p=(.75, .25)); x = np.where(sd < 0, EDGE[-1] - k, EDGE[1] + k); gp = [(e[0], e[1]) for e in layout()['gaps']]; ok = np.abs(s[:, None] - np.asarray(XS, float)).min(1) > HALF + 3.6; ok &= ~np.any([(np.abs(s - q) < 1.) & (sd == d) for q, d in gp], 0); x, s, k = x[ok], s[ok], k[ok]
    if not len(s): return
    h = surface(x[:, None], s[:, None])[0][:, 0] + np.array([Z(q) for q in s]); r = np.minimum(.018 + g.gamma(1.5, .016, len(s)), .13); v = 2 * PI * np.arange(6) / 6; b = np.concatenate([[(0, 0, .8)], np.stack([np.cos(v) * .75, np.sin(v) * .75, v * 0 + .5], 1), np.stack([np.cos(v + .5), np.sin(v + .5), v * 0 - .2], 1)]); P = b[None] * g.uniform(.65, 1.3, (len(s), 13, 3)) * r[:, None, None]; P += np.stack([x, s, h], 1)[:, None]; F_ = [(0, 1 + i, 1 + (i + 1) % 6) for i in range(6)]; Q = [(1 + i, 7 + i, 7 + (i + 1) % 6, 1 + (i + 1) % 6) for i in range(6)]; o = 13 * np.arange(len(s))[:, None, None]; m = Mk(); m.add(P, (np.array(F_) + o).reshape(-1, 3), SNOW()); m.F.append(((np.array(Q) + o).reshape(-1, 4), 0, False)); me = m.mesh('clods'); me.attributes.remove(me.attributes['lit']); col.objects.link(bpy.data.objects.new('clods', me))
def ground(col, s0, s1, fine=.1, Z=0., trail=None):
    """Road, banks, sidewalks and yards from s0 to s1; the cross streets run on 60 m to both sides.
    trail(s) -> (x of the sleigh track, strength 0..1); without it the track runs along x = 0."""
    Z = zf(Z); st = lambda a, b, d: list(np.linspace(a, b, max(1, round((b - a) / d)), endpoint=False)); f = fine; xs = np.array([*st(-72, -40, 3), *st(-40, -18, 1.2), *st(-18, -11.2, f * 1.5), *st(-11.2, -8.8, f * .7), *st(-8.8, -1.5, f * 1.2), *st(-1.5, 1.5, f), *st(1.5, 11.3, f * 1.2), *st(11.3, 13.7, f * .7), *st(13.7, 20, f * 1.5), *st(20, 42, 1.2), *st(42, 74, 3), 74]); out = []; m = groundmat()
    for k in range(max(1, math.ceil((s1 - s0) / 60))):
        a, b = s0 + 60 * k, min(s1, s0 + 60 * k + 60); ss = np.linspace(a, b, max(2, int((b - a) / (f * 1.1))) + 1); x, s = np.meshgrid(xs, ss); h, bare, dirt = surface(x, s); tx, ts = np.array([(trail or (lambda s: (0., 1.)))(q) for q in ss]).T; h = h * (1 - .8 * ts[:, None] * sm(np.abs(x - tx[:, None]), 1.3, .8)); z = h + np.array([Z(q) for q in ss])[:, None]; k_ = Mk(); k_.grid(np.stack([x, s, z], -1), m, flip=True); me = k_.mesh('avenue')      # h * (...): trodden level where the sleigh runs
        for n, v in (('bare', bare), ('dirt', dirt), ('lane', x - np.array([(trail or (lambda s: (0., 1.)))(q)[0] for q in ss])[:, None]), ('trail', x * 0 + np.array([(trail or (lambda s: (0., 1.)))(q)[1] for q in ss])[:, None])): me.attributes.new(n, 'FLOAT', 'POINT').data.foreach_set('value', v.astype('f').ravel())
        me.attributes.remove(me.attributes['lit']); o = bpy.data.objects.new('avenue', me); col.objects.link(o); out.append(o); clods(col, a, b, Z)
    return out

# ---- street trees ----
def barkmat():
    def f(N):
        c, r, b = scan(N, 'bark_willow', .55, .9, .012); g = N.n('NewGeometry').outputs['Position']; l = N.m('MULTIPLY', N.attr('lit').outputs[2], N.n('MapRange', i0=N.noise(16, 3, .6, g), i1=.35, i2=.68, i3=.25, i4=1.5).outputs[0]); c = N.mix(1., c, (.62, .55, .5, 1), 'MULTIPLY'); b_ = principled(N, Base_Color=c, Roughness=.85, Normal=b, Emission_Color=N.mix(1., c, (1, .55, .22, 1), 'MULTIPLY'), Emission_Strength=N.m('MULTIPLY', l, .42)); N.out(snow_layer(N, b_, .72, .2))
    return dim(mat('bark', f))
def treemesh(v):
    """Bare deciduous tree, local -y towards the road, +y towards the shops; wrapped tightly in warm white lights."""
    r = np.random.default_rng(100 + v); k = Mk(); bark, sn, P_ = barkmat(), SNOW(), []; H = (6.6, 7.4, 6.1, 7.0)[v]; UP = np.array((0, 0, 1.))
    def limb(p, d, L, r0, r1, n, wob, up, wrap, sides):
        pts = [np.array(p, float)]; d = np.array(d, float); d /= np.linalg.norm(d)
        for i in range(n): d = d + r.normal(0, wob, 3) + UP * up; q = pts[-1]; d[1] -= .22 * max(0, q[1] - 1.0) + .1 * min(0, q[1] + 2.2); d /= np.linalg.norm(d); pts.append(q + d * L / n)
        p = np.array(pts); o = p[1:, 1]; p[1:, 1] = np.where(o > 1.1, 1.1 + .8 * np.tanh((o - 1.1) / .8), o); t = np.linspace(0, 1, n + 1); rr = r0 + (r1 - r0) * t ** .8; k.tube(p, rr, bark, sides, float(wrap > 0) * (1. if wrap > 5 else .5))
        if r0 > .009:
            T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); fl = np.clip(1.15 - np.abs(T[:, 2]) * 1.25, 0, 1) * (.75 + .5 * r.random(n + 1)); w = rr * .8 + .006
            if fl.max() > .15 and r0 < .2: k.tube(p + UP * (rr * .75 + .004)[:, None], np.maximum(.0015, w * fl), sn, 5)
        if wrap:
            seg = np.linalg.norm(np.diff(p, axis=0), axis=1); cum = np.r_[0, np.cumsum(seg)]; L_ = cum[-1]; m = int(L_ * wrap); u = np.sort(r.random(m)) * .5 * L_ + .5 * np.linspace(0, L_, m) if wrap < 10 else np.linspace(0, L_, m); c = np.stack([np.interp(u, cum, p[:, i]) for i in range(3)], 1); rad = np.interp(u, cum, rr) + .010; T = np.stack([np.interp(u, cum, np.gradient(p[:, i], cum)) for i in range(3)], 1); T /= np.linalg.norm(T, axis=1, keepdims=True); a = np.cumsum(.085 / rad) if wrap > 5 else r.random(m) * 6.28; e = np.cross(T, (.3, 1, .2)); e /= np.linalg.norm(e, axis=1, keepdims=True); q = np.cross(T, e); P_.append(c + rad[:, None] * (np.cos(a)[:, None] * e + np.sin(a)[:, None] * q))
        return p, rr
    at = lambda p, rr, t: (lambda i, f: (p[i] * (1 - f) + p[min(i + 1, len(p) - 1)] * f, rr[i] * (1 - f) + rr[min(i + 1, len(p) - 1)] * f, p[min(i + 1, len(p) - 1)] - p[max(0, min(i, len(p) - 2))]))(*(lambda g: (int(g), g - int(g)))(t * (len(p) - 1) * .9999))
    def off(d, ang, az): d = d / np.linalg.norm(d); e = np.cross(d, UP if abs(d[2]) < .95 else (1., 0, 0)); e /= np.linalg.norm(e); q = np.cross(d, e); return d * math.cos(ang) + math.sin(ang) * (math.cos(az) * e + math.sin(az) * q)
    r0 = .115 + .012 * v % .03; ht = (1.95, 2.15, 1.75, 2.05)[v]; k.tube([(0, 0, -.25), (0, 0, .0), (0, 0, .12), (0, 0, .3)], [r0 * 1.75, r0 * 1.6, r0 * 1.22, r0 * 1.06], bark, 12, np.repeat((0, 0, .3, 1.), 12)); tp, tr = limb((0, 0, .28), (r.normal(0, .05), r.normal(0, .04), 1), ht - .28, r0 * 1.06, r0 * .86, 7, .035, .06, 125, 12); n = (5, 4, 6, 5)[v]; az0 = r.random() * 6
    for i in range(n + 1):
        t = 1. if i < n - 1 else .84; p, w, d = at(tp, tr, t); lead = i == n; az = az0 + i * 2 * PI / n + r.normal(0, .25); th = r.uniform(.10, .2) if lead else r.uniform(.5, .82); d = np.array((math.cos(az) * math.sin(th), math.sin(az) * math.sin(th) * (.8 if math.sin(az) > 0 else 1.), math.cos(th))); L1 = (H - ht) * (.86 if lead else r.uniform(.68, .84)); q1, w1 = limb(p - d * .05, d, L1, w * (.62 if n < 5 else .54), .014, 9, .085, .05, 58, 8); m = r.integers(8, 11)
        for j in range(m):
            t = .2 + .78 * (j + r.random() * .6) / m; p, w, dd = at(q1, w1, t); L2 = L1 * (.62 - .34 * t) * r.uniform(.8, 1.15); q2, w2 = limb(p, off(dd, r.uniform(.55, .95), j * 2.4 + r.normal(0, .3)), L2, max(.007, w * .58), .0055, 6, .12, .045, 22, 5); m2 = r.integers(6, 9)
            for a in range(m2):
                t = .18 + .8 * (a + r.random() * .6) / m2; p, w, dd = at(q2, w2, t); L3 = L2 * (.55 - .22 * t) * r.uniform(.75, 1.25); q3, w3 = limb(p, off(dd, r.uniform(.45, .9), a * 2.4 + r.random()), L3, max(.0045, w * .6), .003, 4, .13, .05, 4 if a % 2 else 0, 4)
                for b in range(4): t = .25 + .75 * (b + r.random() * .5) / 4; p, w, dd = at(q3, w3, t); limb(p, off(dd, r.uniform(.4, .8), b * 2.6 + r.random()), L3 * r.uniform(.35, .65), .0032, .0016, 2, .12, .05, 0, 3)
    for i in range(BULB_STEPS):         # the same bulbs in growing sizes, equal light (a little more for the largest, which cover each other): far away they would be smaller than a pixel and boil. far_bulbs in fast.py picks the size
        g = BULB_GROW ** i; b = Mk(); b.add(*octs(np.concatenate(P_), .0078 * g), dim(glow((1, .56, .22), 9 / g ** 2 * (1 + .1 * (g - 1) ** 2)))); b.mesh(f'bulbs{v}_{i}').use_fake_user = True
    return k.mesh(f'tree{v}')
def street_tree(col, s, side, z, variant=0, flip=False, scale=1., x=None, glow_=None):
    """One of four lit bare trees; glow_ is the wattage of its soft light (0 for none)."""
    me = shared(('tree', variant % 4), lambda: treemesh(variant % 4)); x = EDGE[side] + side * 1.15 if x is None else x; M = Matrix.Translation((x, s, z)) @ Matrix.Rotation(-PI / 2 if side > 0 else PI / 2, 4, 'Z') @ Matrix.Diagonal((-scale if flip else scale, scale, scale, 1)); o = inst(col, me, M); inst(col, bpy.data.meshes[f'bulbs{variant % 4}_0'], M)['bulbs_of'] = variant % 4; g = TREE_GLOW if glow_ is None else glow_
    if g: L = light(col, Vector((x - side * .25, s, z + 2.75 * scale)), g, .45, (1, .6, .28), 'POINT'); L.visible_camera = L.visible_glossy = False
    return o

# ---- lampposts, corner poles, flags ----
def globemat(): return dim(mat('acorn', lambda N: N.out(N.n('MixShader', i0=.12, i1=N.n('Emission', Color=(1, .66, .34, 1), Strength=N.n('MapRange', i0=N.n('SeparateXYZ', Vector=N.n('TexCoord').outputs['Object']).outputs[2], i1=2.88, i2=3.2, i3=5., i4=11.).outputs[0]), i2=principled(N, Base_Color=(.8, .75, .65, 1), Roughness=.25)))))
def lampgeo(t, H=0.):
    k = Mk(); m = black(); k.lathe([(0, 0), (.19, 0), (.19, .05), (.165, .07), (.155, .1), (.15, .42), (.165, .45), (.165, .5), (.12, .55), (.095, .82), (.1, .85), (.1, .9), (.07, .94)], m, 8); k.lathe([(.062, .9), (.058, 1.3), (.052, 2.0), (.047, 2.62)], m, 24, flute=.16); [k.lathe([(.05, z - .05), (.075, z - .03), (.082, z), (.075, z + .03), (.05, z + .05)], m, 16) for z in (1.25, 2.6)]; k.lathe([(.047, 2.6), (.05, 2.7), (.1, 2.76), (.135, 2.82), (.15, 2.87), (.15, 2.9), (0, 2.9)], m, 20)
    k.lathe([(.0, 3.24), (.19, 3.2), (.2, 3.23), (.185, 3.27), (.15, 3.33), (.13, 3.4), (.085, 3.45), (.075, 3.5), (.03, 3.54), (.028, 3.57), (.045, 3.6), (.03, 3.64), (.012, 3.7), (0, 3.74)], m, 24); t.objects.link(bpy.data.objects.new('lamp', k.mesh('lamp')))
    g = Mk(); g.lathe([(.135, 2.9), (.16, 2.96), (.185, 3.06), (.19, 3.14), (.18, 3.22)], globemat(), 32, flute=.05); o = bpy.data.objects.new('acorn', g.mesh('acorn')); o.visible_shadow = False; t.objects.link(o); s = Mk(); s.lathe([(.205, 3.225), (.215, 3.25), (.2, 3.31), (.15, 3.41), (.1, 3.5), (.05, 3.535), (0, 3.56)], SNOW(), 20); s.lathe([(.17, .03), (.2, .06), (.24, .03), (.36, -.03)], SNOW(), 14); t.objects.link(bpy.data.objects.new('lampsnow', s.mesh('lampsnow')))
def wreathgeo(t):
    keep = street.MERGE; street.MERGE = Merge(); street.wreath(t, Matrix(), .27); street.MERGE.flush(t); street.MERGE = keep; [dim(m) for o in t.objects for m in o.data.materials if m.name.startswith('g(')]
def bannergeo(t, v):
    """Pole banner 0.5 x 1.3 m hanging from local x = 0.08 outwards, facing both ways along the street."""
    c = ((.012, .035, .12), (.26, .012, .015))[v]; b = Build(t, 'banner'); w, h = .5, 1.3; q = lambda x, z: math.sin(z * 4 + x * 3) * .012 * (1 - abs(z / h - .5) * 2); n = 8; cl = canvas(c); b.mesh([(.08 + w * i / 3, q(w * i / 3, h * j / n), h * j / n) for j in range(n + 1) for i in range(4)], [(j * 4 + i, j * 4 + i + 1, j * 4 + i + 5, j * 4 + i + 4) for j in range(n) for i in range(3)], cl); [b.box(.03, .1 + w, -.012, .012, zz - .012, zz + .012, black(), .004) for zz in (-.01, h + .01)]; wh = plain((.85, .87, .9), .7); X = lambda u: .08 + w * u
    for sd in (-1, 1):
        y = -sd * .017; [b.mesh([(X(a), y, .12), (X(c_), y, .12), (X(p), y, .12 + hh)], [(0, 1, 2)], wh if hh > .3 else plain((.45, .55, .7), .7)) for a, c_, p, hh in ((.06, .62, .32, .36), (.4, .94, .7, .27))]
        for i in range(6): a = i * PI / 3; d = Vector((math.cos(a), 0, math.sin(a))); e = Vector((-d.z, 0, d.x)); o = Vector((X(.5), y, .78)); b.mesh([o + e * .008, o - e * .008, o + d * .15 - e * .008, o + d * .15 + e * .008], [(0, 1, 2, 3)], wh); [b.mesh([o + d * .09 + e * .006, o + d * .09 - e * .006, o + d * .13 + e * g_ * .04, o + d * .142 + e * g_ * .035], [(0, 1, 2, 3)], wh) for g_ in (-1, 1)]
        cu = bpy.data.curves.new('t', 'FONT'); cu.body = 'Steamboat'; cu.size = .125; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.font = bpy.data.fonts.load(os.path.join(A, 'fonts', FONT['lob'] + '.ttf'), check_existing=True); cu.materials.append(wh); o = bpy.data.objects.new('t', cu); o.matrix_world = Matrix.Translation((X(.5), y, 1.1)) @ Matrix.Rotation(0 if sd > 0 else PI, 4, 'Z') @ Matrix.Rotation(PI / 2, 4, 'X'); t.objects.link(o)
    b.finish()
def lamppost(col, s, side, z, lit=True, banner=None, wreath=True, e=450):
    """Black fluted post with one acorn globe, 3.7 m. banner: None, 0 (blue) or 1 (red)."""
    x = EDGE[side] + side * .62; M = Matrix.Translation((x, s, z)); place(col, 'lamp', lampgeo, M)
    if wreath: [place(col, 'wreath', wreathgeo, M @ TRS(0, q * .085, 2.2, 0 if q < 0 else PI)) for q in (-1, 1)]
    if banner is not None: place(col, f'banner{banner}', lambda t: bannergeo(t, banner), M @ Matrix.Rotation(0 if side > 0 else PI, 4, 'Z') @ Matrix.Translation((.0, 0, 1.12)))
    if lit: L = light(col, Vector((x, s, z + 3.06)), e, .12, (1, .58, .25), 'POINT'); L.visible_camera = False
def flagmat():
    def f(N):
        W, H = 380, 200; a = np.ones((H, W, 4), 'f'); u, v = np.meshgrid((np.arange(W) + .5) / W, (np.arange(H) + .5) / H); a[..., :3] = np.where((np.floor((1 - v) * 13) % 2 == 0)[..., None], (.45, .012, .022), (.78, .78, .78)); cn = (u < .4) & (v > 6 / 13); a[cn, :3] = (.012, .022, .12)
        for j in range(9):
            for i in range(6 if j % 2 == 0 else 5): cx, cy = .4 * (i * 2 + 1 + j % 2) / 12, 6 / 13 + 7 / 13 * (j + 1) / 10; dx, dy = (u - cx) * 1.9, v - cy; t = np.arctan2(dx, dy); a[np.hypot(dx, dy) < .0155 * (1 + .45 * np.cos(5 * t)), :3] = .8
        im = bpy.data.images.new('flag', W, H, float_buffer=True, is_data=True); im.pixels.foreach_set(a.ravel()); im.pack(); c = N.n('TexImage', {'image': im}, Vector=N.n('UVMap').outputs[0]).outputs[0]; N.out(N.n('MixShader', i0=.35, i1=principled(N, Base_Color=c, Roughness=.8), i2=N.n('BsdfTranslucent', Color=c)))
    return mat('flag', f)
def flaggeo(t, w, h, droop):
    """Flag hoisted at the origin, flying along +x and sagging."""
    n, m = 26, 14; V = []; U = []
    for j in range(m + 1):
        for i in range(n + 1): u, v = i / n, j / m; a = droop * u ** .7; V.append((w * u * math.cos(a) * .95, .10 * w * math.sin(u * 9 + v * 1.8) * u ** .6 + .03 * math.sin(v * 7 + u * 4) * u, h * (v - 1) - w * u * math.sin(a) * .8 + .04 * w * math.sin(u * 7))); U.append((u, v))
    me = bpy.data.meshes.new('flag'); F_ = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)]; me.from_pydata(V, [], F_); me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array([U[i] for q in F_ for i in q], 'f').ravel()); me.materials.append(flagmat()); me.shade_smooth(); t.objects.link(bpy.data.objects.new('flag', me))
def flagpole(col, s, side, z, H=9.2, x=None):
    """Silver pole with the Stars and Stripes, as in front of the veterans' hall."""
    x = EDGE[side] + side * .95 if x is None else x
    def geo(t): k = Mk(); m = plain((.62, .63, .65), .32, .9); k.lathe([(.16, 0), (.16, .05), (.075, .09), (.07, 2), (.045, H - .1), (.02, H - .06)], m, 16); k.lathe([(0, H - .08), (.07, H - .03), (.09, H + .03), (.07, H + .09), (0, H + .13)], plain((.75, .55, .2), .25, 1), 14); t.objects.link(bpy.data.objects.new('fp', k.mesh('flagpole')))
    M = Matrix.Translation((x, s, z)); place(col, f'pole{H}', geo, M); place(col, 'flagL', lambda t: flaggeo(t, 1.9, 1.15, .95), M @ TRS(.06, 0, H - .25, .6 if side > 0 else 2.4))
def signgeo(t, txt, w=.95, h=.2, c=(.012, .06, .32), fc=(.85, .87, .9), size=.125):
    b = Build(t, 'sign'); b.box(.05, .05 + w, -.008, .008, 0, h, plain(c, .4)); b.finish()
    for sd in (0, PI): cu = bpy.data.curves.new('t', 'FONT'); cu.body = txt; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.materials.append(plain(fc, .5)); o = bpy.data.objects.new('t', cu); o.matrix_world = Matrix.Translation((.05 + w / 2, 0, h / 2)) @ Matrix.Rotation(sd, 4, 'Z') @ Matrix.Translation((0, -.0095, 0)) @ Matrix.Rotation(PI / 2, 4, 'X'); t.objects.link(o)
def corner_pole(col, s, side, z, name='8th Street', to=1, banner=0, e=420):
    """The tall corner lamp: pendant globe on a short arm, small flag, banner, blue street signs. to = +1/-1: way to the corner along s."""
    x = EDGE[side] + side * .8
    def geo(t):
        k = Mk(); m = black(); k.lathe([(0, 0), (.27, 0), (.27, .05), (.24, .08), (.2, .2), (.15, .45), (.12, .7), (.13, .74), (.13, .8), (.095, .84)], m, 20, flute=.1); k.lathe([(.09, .8), (.082, 3), (.07, 7.5), (.075, 7.52), (.075, 7.6), (0, 7.66)], m, 16); k.tube([(0, .0, 7.35), (0, .2, 7.42), (0, .42, 7.40), (0, .46, 7.3)], .028, m); k.tube([(0, .02, 6.95), (0, .2, 7.12), (0, .4, 7.38)], .016, m); c = (0, .46, 6.62); k.lathe([(.2, .22), (.19, .27), (.13, .38), (.1, .52), (.06, .58), (.05, .68), (.02, .72), (.03, .78), (0, .86)], m, 20, c); [k.lathe([(.075, q - .03), (.095, q), (.075, q + .03)], m, 12) for q in (5.2, 3.55)]; k.tube([(.07, 0, 4.75), (.62, 0, 5.35)], .012, plain((.6, .45, .2), .4)); t.objects.link(bpy.data.objects.new('cp', k.mesh('cornerpole')))
        g = Mk(); g.lathe([(.19, .23), (.175, .1), (.13, .02), (.06, -.03), (0, -.04)], dim(glow((1, .66, .34), 9)), 20, c); o = bpy.data.objects.new('cg', g.mesh('pendant')); o.visible_shadow = False; t.objects.link(o); w = Mk(); w.lathe([(.205, .25), (.2, .3), (.14, .4), (.11, .53), (0, .6)], SNOW(), 14, c); w.lathe([(.22, .06), (.26, .1), (.34, .04), (.5, -.04)], SNOW(), 14); t.objects.link(bpy.data.objects.new('cs', w.mesh('polesnow')))
    M = Matrix.Translation((x, s, z)); place(col, 'corner', geo, M @ Matrix.Diagonal((1, to, 1, 1)) if to > 0 else M @ Matrix.Rotation(PI, 4, 'Z')); a = 0 if side > 0 else PI; road = Matrix.Rotation(a, 4, 'Z'); place(col, f'banner{banner}', lambda t: bannergeo(t, banner), M @ road @ Matrix.Translation((.03, 0, 3.75))); f = -1 if to < 0 else 1; place(col, 'flagS', lambda t: flaggeo(t, .95, .55, 1.1), M @ (Matrix() if f > 0 else Matrix.Rotation(PI, 4, 'Z')) @ TRS(.60, 0, 5.33, .15)); place(col, 'signLincoln', lambda t: signgeo(t, 'Lincoln Ave.'), M @ TRS(0, 0, 3.12, PI / 2 * to)); place(col, 'sign' + name, lambda t: signgeo(t, name, .85), M @ road @ Matrix.Translation((0, 0, 3.36)))
    if e: L = light(col, Vector((x, s + to * .46, z + 6.66)), e, .14, (1, .6, .28), 'POINT'); L.visible_camera = False

# ---- traffic signals ----
def headgeo(b, x, z, state, y=-.16, n=3, k=.35):
    """Signal head centred at (x, z), facing -y, with visors and a snow cap."""
    m, d = plain((.010, .010, .011), .5), plain((.004, .004, .004), .8); h = k * n; w = k * 1.02; b.box(x - w / 2, x + w / 2, y - .1, y + .12, z - h / 2, z + h / 2, m, .015); b.box(x - w / 2 - .1, x + w / 2 + .1, y - .02, y, z - h / 2 - .1, z + h / 2 + .1, d, .01); C = [((.55, .008, .004), (1, .03, .008)), ((.35, .16, .01), (1, .5, .02)), ((.006, .16, .09), (.05, 1, .52))]
    for i in range(n):
        zc = z + h / 2 - k * (i + .5); on = i == dict(red=0, yellow=1, green=2)[state]; r = k * .4; col_ = dim(glow(C[i][1], 22)) if on else plain(tuple(v * .10 for v in C[i][0]), .15, coat=.6); N_ = 20; b.mesh([(x + math.cos(a * 2 * PI / N_) * r, y - .105, zc + math.sin(a * 2 * PI / N_) * r) for a in range(N_)], [tuple(range(N_))], col_)
        A_ = [(-.35 + a * (PI + .7) / 14) for a in range(15)]; r2 = r * 1.1; b.mesh([(x + math.cos(a) * r2, y - .1 - q * .24 * (.55 + .45 * max(0, math.sin(a))), zc + math.sin(a) * r2) for q in (0, 1) for a in A_], [(i_, i_ + 1, 15 + i_ + 1, 15 + i_) for i_ in range(14)], m)
def signalgeo(t, L, heads, state, signs, ped):
    """Pole at the origin, arm along -x, heads facing -y."""
    k = Mk(); m = black(); Zr = 6.35; ar = lambda q: Zr + .16 * q / L; k.lathe([(0, 0), (.27, 0), (.27, .05), (.18, .07), (.17, .3), (.145, .34), (.12, Zr + .22), (.13, Zr + .24), (.13, Zr + .28), (0, Zr + .33)], m, 20); k.tube([(0, 0, Zr), (-L * .5, 0, ar(L * .5)), (-L, 0, ar(L))], [.095, .075, .052], m, 14, cap=True); k.lathe([(.15, Zr - .15), (.155, Zr - .14), (.155, Zr + .14), (.15, Zr + .15)], m, 16); t.objects.link(bpy.data.objects.new('mast', k.mesh('mast'))); b = Build(t, 'sig')
    for q in heads: headgeo(b, -q, ar(q), state, -.17); snow_slab(t, TRS(-q, -.17, ar(q) + .525), .36, .24, .13, .03, q, .03)
    wh = plain((.72, .73, .74), .45)
    for q, txt, w, h in signs:
        z = ar(q) - .02; b.box(-q - w / 2, -q + w / 2, -.12, -.105, z - h / 2, z + h / 2, wh, .004); lines = txt.split('|'); snow_slab(t, TRS(-q, -.1, z + h / 2), w, .06, .06, .03, q, .02); bk = plain((.02, .02, .02), .5)
        if txt == 'ONLY':
            P0 = [(.13, -.08), (.07, -.08), (.07, .1), (.03, .16), (-.03, .18), (-.05, .18), (-.05, .115), (-.19, .215), (-.05, .315), (-.05, .245), (0, .245), (.08, .22), (.13, .14)]; b.mesh([(-q + a * 1.05, -.124, z + c * 1.05) for a, c in P0], [tuple(range(len(P0)))], bk); lines = ['', '', 'ONLY']
        for i, l in enumerate(lines): cu = bpy.data.curves.new('t', 'FONT'); cu.body = l; cu.size = .2 if l == 'ONLY' else .135; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.font = bpy.data.fonts.load(os.path.join(A, 'fonts', FONT['sans'] + '.ttf'), check_existing=True); cu.materials.append(bk); o = bpy.data.objects.new('t', cu); o.matrix_world = Matrix.Translation((-q, -.123, z + (.5 - (i + .5) / len(lines)) * h * .92)) @ Matrix.Rotation(PI / 2, 4, 'X'); t.objects.link(o)
    snow = Mk(); u = np.linspace(.2, L, int(L * 9)); w = .055 + .022 * np.array([noise.noise(Vector((q * 2.1, 3, L))) for q in u]); r = np.interp(u, [0, L * .5, L], [.095, .075, .052]); snow.tube(np.stack([-u, u * 0, ar(u) + r * .75 + .012], 1), np.minimum(r * .85, w), SNOW(), 8, cap=True); snow.lathe([(.14, Zr + .28), (.15, Zr + .33), (.1, Zr + .42), (0, Zr + .45)], SNOW(), 14); snow.lathe([(.18, .12), (.24, .12), (.34, .05), (.55, -.05)], SNOW(), 14); t.objects.link(bpy.data.objects.new('mastsnow', snow.mesh('mastsnow')))
    for a, walk in ped:  # pedestrian heads on the pole
        c, s_ = math.cos(a), math.sin(a); b.M = Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((0, -.3, 2.75)); d = plain((.010, .010, .011), .5); b.box(-.2, .2, -.09, .09, -.2, .2, d, .015); b.box(-.2, .2, -.09, .09, -.62, -.22, d, .015); b.box(-.03, .03, .05, .2, -.35, -.05, d); g_ = glow((1, .25, .03), 9) if not walk else glow((.85, .95, 1), 7); dim(g_); y = -.094
        if walk: [b.mesh([(x0, y, z0), (x1, y, z1), (x1 + .03, y, z1), (x0 + .03, y, z0)], [(0, 1, 2, 3)], g_) for x0, z0, x1, z1 in ((-.02, 0, -.02, .09), (-.02, 0, -.09, -.13), (-.02, 0, .05, -.13), (-.02, .08, .07, .02), (-.02, .08, -.09, .0), (-.02, .11, -.02, .15))]
        else: b.box(-.06, .07, y - .002, y, -.12, .03, g_, 0); [b.box(-.06 + i * .035, -.036 + i * .035, y - .002, y, .035, .1 + .03 * (i in (1, 2)), g_, 0) for i in range(4)]; b.mesh([(.07, y, -.08), (.07, y, -.03), (.115, y, .04), (.125, y, .01)], [(0, 1, 2, 3)], g_)
        for i in (0, 1): [b.box(-.12 + i * .14 + x0, -.12 + i * .14 + x0 + w_, y - .002, y, -.42 + z0, -.42 + z0 + h_, g_, 0) for x0, z0, w_, h_ in ((0, .1, .1, .02), (0, 0, .1, .02), (0, -.1, .1, .02), (.08, 0, .02, .1), (.08 if i else 0, -.1, .02, .1))] if not walk else None
        snow_slab(t, b.M @ Matrix.Translation((0, 0, .2)), .42, .2, .1, .04, a, .02); b.M = Matrix()
    b.finish()
def signal(col, s, side, z, state='green', cross=False):
    """Black mast arm at a corner. Main arms hang over Lincoln: side +1 faces traffic heading to larger s, side -1 the other way.
    cross=True: the arm lies along s over the side street, so stand it on the opposite corner of the same crossing."""
    x = EDGE[side] + side * .85; a = (0 if side > 0 else PI) if not cross else (-PI / 2 if side > 0 else PI / 2); L, hd, sg = (12.4, (4.95, 8.4), [(2.6, 'TURNING|VEHICLES|YIELD TO|PEDESTRIANS', .62, .78), (11.75, 'ONLY', .62, .78)]) if not cross else (9.2, (5.4, 8.4), [(3.0, 'TURNING|VEHICLES|YIELD TO|PEDESTRIANS', .62, .78)]); place(col, f'signal{cross}{state}', lambda t: signalgeo(t, L, hd, state, sg, [(0, state == 'green'), (PI / 2, state != 'green')]), Matrix.Translation((x, s, z)) @ Matrix.Rotation(a, 4, 'Z'))
def crossing(col, c, z, state='green'):
    """All four masts of the crossing centred at s = c."""
    o = 'red' if state == 'green' else 'green'; signal(col, c + 9.3, 1, z, state); signal(col, c - 9.3, -1, z, state); signal(col, c - 9.3, 1, z, o, True); signal(col, c + 9.3, -1, z, o, True)

# ---- parked vehicles ----
def carpaint():
    def f(N):
        g = N.n('NewGeometry').outputs['Position']; o = N.n('SeparateXYZ', Vector=N.n('TexCoord').outputs['Object']).outputs[2]; c = N.n('ObjectInfo').outputs['Color']; salt = N.m('MULTIPLY', N.step(N.m('ADD', o, N.m('MULTIPLY', N.m('SUBTRACT', N.noise(3.5, 5, .65, g), .5), .7)), .85, .2), .72); fr = N.m('MULTIPLY', N.step(N.noise(26, 5, .75, g), .52, .75), .35); b = principled(N, Base_Color=N.mix(salt, N.mix(fr, c, (.5, .55, .62, 1)), (.27, .26, .25, 1)), Roughness=N.m('ADD', .28, N.m('MULTIPLY', salt, .5)), Metallic=.25, Coat_Weight=N.m('SUBTRACT', .9, salt), Coat_Roughness=.08); N.out(b)
    return mat('carpaint', f)
def carglass():
    def f(N): g = N.n('NewGeometry').outputs['Position']; k = N.m('ADD', .05, N.m('MULTIPLY', N.step(N.m('ADD', N.noise(1.6, 3, .55, g), N.m('MULTIPLY', N.noise(60, 4, .8, g), .35)), .66, .92), .38)); N.out(principled(N, Base_Color=N.mix(k, (.010, .012, .014, 1), (.62, .68, .76, 1)), Roughness=N.m('ADD', .05, N.m('MULTIPLY', k, .8)), Specular_IOR_Level=.6))
    return mat('carglass', f)
CAR = dict(sedan=dict(L=4.75, hw=.91, ax=(1.42, -1.38), wr=.335, z0=.20, top=[(-2.38, .90), (-1.75, 1.02), (-1.0, .99), (.95, .94), (1.6, .86), (2.2, .72), (2.38, .64)], wb=1.05, wt=.26, rt=-1.12, rb=-1.80, roof=1.47, hr=.60, pil=(-.28, -1.12), nf=4.2, clad=0),
           wagon=dict(L=4.8, hw=.92, ax=(1.42, -1.35), wr=.36, z0=.24, top=[(-2.4, 1.04), (-1.0, 1.05), (1.0, .99), (1.7, .92), (2.25, .79), (2.4, .68)], wb=1.05, wt=.3, rt=-1.85, rb=-2.24, roof=1.63, hr=.64, pil=(-.2, -1.15), nf=4.8, clad=1),
           suv=dict(L=4.9, hw=.97, ax=(1.48, -1.46), wr=.39, z0=.29, top=[(-2.45, 1.16), (-1.0, 1.17), (1.05, 1.12), (1.8, 1.07), (2.3, .96), (2.45, .84)], wb=1.1, wt=.52, rt=-2.05, rb=-2.34, roof=1.82, hr=.72, pil=(-.08, -1.12), nf=5.6, clad=1),
           pickup=dict(L=5.9, hw=1.0, ax=(1.95, -1.74), wr=.41, z0=.34, top=[(-2.95, 1.22), (-1.25, 1.22), (-1.15, 1.20), (1.4, 1.17), (2.2, 1.12), (2.78, 1.02), (2.95, .90)], wb=1.42, wt=.84, rt=-1.0, rb=-1.14, roof=1.90, hr=.75, pil=(.06,), nf=6.5, clad=1))
CAR['suvbox'] = CAR['suv']
def carmesh(kind, deep):
    """Vehicle nose towards +x. The body is one band swept around the plan outline; details are patches lying on it."""
    c = CAR[kind]; k = Mk(); L2, hw, z0 = c['L'] / 2, c['hw'], c['z0']; paint_, gl = carpaint(), carglass(); dk = plain((.013, .013, .014), .6); chrome = plain((.62, .63, .65), .18, 1); top = lambda l: np.interp(l, *zip(*c['top'])); truck = kind == 'pickup'
    th = np.linspace(0, PI, 3000); pw = lambda v, n: np.sign(v) * np.abs(v) ** (2 / n); nn = np.where(th < PI / 2, c['nf'], c['nf'] + 1.5); ol, oy = L2 * pw(np.cos(th), nn), hw * pw(np.sin(th), nn); arc = np.r_[0, np.cumsum(np.hypot(np.diff(ol), np.diff(oy)))]; tot = arc[-1]; nl, ny = np.gradient(oy, arc), -np.gradient(ol, arc); q = np.hypot(nl, ny) + 1e-9; nl, ny = nl / q, ny / q; AT = lambda l: np.interp(-l, -ol, arc)
    def S(a, z, off=0.):
        """Point on the body side: a = distance round the outline from the nose, z = height."""
        l, y, u, v = (np.interp(a, arc, w) for w in (ol, oy, nl, ny)); zt = top(l); t = np.clip((z - z0) / np.maximum(zt - z0, .1), 0, 1); ins = .075 * np.clip((.32 - t) / .32, 0, 1) ** 1.6 + .055 * np.clip((t - .84) / .16, 0, 1) ** 2 - .012 * np.exp(-((t - .74) / .06) ** 2) + .012 * np.exp(-((t - .45) / .16) ** 2); e = sm(np.abs(l), L2 - .5, L2 - .1); ins = ins + e * (.05 * sm(z, z0 + .28, z0 + .42) + .06 * sm(t, .8, 1.) - .02 * np.exp(-((z - z0 - .2) / .12) ** 2)); d = off - ins; return np.stack([l + u * d, y + v * d, np.broadcast_to(z, np.shape(l + u * d))], -1)
    Ra = c['wr'] + .065; zw = c['wr']; cols = list(np.arange(0, tot, .065)) + [tot]
    for w in c['ax']: lo, hi = AT(w + Ra + .01), AT(w - Ra - .01); cols = [a for a in cols if not lo - .02 < a < hi + .02] + [lo, hi] + [AT(w + Ra * math.cos(f)) for f in np.linspace(.03, PI - .03, 21)]
    cols = np.array(sorted(cols)); lc = np.interp(cols, arc, ol); bot = np.full(len(cols), z0)
    for w in c['ax']: i = np.abs(lc - w) < Ra; bot[i] = np.maximum(bot[i], zw + np.sqrt(Ra ** 2 - (lc[i] - w) ** 2))
    tt = np.array([0, .06, .16, .3, .45, .6, .72, .78, .84, .89, .94, .975, 1.]); zz = bot[:, None] + (top(lc) - bot)[:, None] * tt; body = S(cols[:, None], zz); mir = lambda P: P * np.array((1, -1, 1.)); Y1 = np.array((1, 1, 1.))
    for sg in (1, -1): m_ = Y1 if sg > 0 else np.array((1, -1, 1.)); k.grid(body * m_, paint_, flip=sg < 0); inn = body[:, 0]; k.grid(np.stack([inn, inn * (1, .9, 1) - (0, .22, 0)], 1) * m_, dk)
    v = np.linspace(1, -1, 13); e = body[:, -1]; k.grid(np.stack([e[:, None, 0].repeat(13, 1), e[:, None, 1] * v, e[:, None, 2] + .035 * (1 - v ** 2)], -1), paint_); k.box(-L2 * .93, L2 * .93, -hw * .72, hw * .72, z0 + .02, z0 + .12, dk); [k.box(w - Ra, w + Ra, -hw * .7, hw * .7, z0, zw + Ra, dk) for w in c['ax']]
    def patch(a0, a1, za, zb, off, m, both=True, na=8, nz=4):
        a, z = np.meshgrid(np.linspace(a0, a1, na), np.linspace(za, zb, nz), indexing='ij'); P = S(a, z, off); [k.grid(P if sg > 0 else mir(P), m, flip=sg < 0) for sg in ((1, -1) if both else (1,))]
    nose = AT(L2 - .22); tn, tr_ = top(L2 - .05), top(-L2 + .05); lamp = mat('headlamp', lambda N: N.out(principled(N, Base_Color=(.55, .58, .62, 1), Metallic=.7, Roughness=.12, Coat_Weight=1., Normal=N.n('Bump', Strength=.5, Distance=.01, Height=N.n('TexWave', Scale=22.).outputs[0]).outputs[0]))); red = plain((.30, .006, .006), .12, coat=1.); amber = plain((.55, .16, .01), .15, coat=.8); wide = hw * .62
    zg = tn - (.27 if c['clad'] else .2); patch(0, wide * .92, zg - .012, tn - .035, .006, chrome); patch(0, wide * .88, zg + .005, tn - .055, .010, dk); [patch(0, wide * .87, z, z + .012, .018, chrome, na=6, nz=2) for z in np.arange(zg + .035, tn - .07, .05)]; patch(0, .07, zg + .05, zg + .12, .024, chrome, na=3, nz=3)
    patch(wide * .98, nose + .16, zg + .03, tn - .035, .008, dk); patch(wide * 1.0, nose + .14, zg + .045, tn - .05, .013, lamp); patch(nose + .02, nose + .13, zg + .05, zg + .085, .017, amber); patch(0, wide * .95, z0 + .10, z0 + .23, .008, dk); patch(wide * 1.05, wide * 1.25, z0 + .13, z0 + .22, .012, lamp, na=4)
    tl = tot - AT(-L2 + .2); back = lambda a: tot - a
    if c['clad'] and not truck: patch(back(wide * 1.02), back(tl + .10), tr_ - .30, tr_ - .02, .010, red)
    elif truck: patch(back(wide * 1.22), back(tl + .05), tr_ - .42, tr_ - .06, .010, red)
    else: patch(back(wide * .72), back(tl + .16), tr_ - .22, tr_ - .06, .010, red)
    patch(back(wide * 1.05), back(wide * 1.22), tr_ - .17, tr_ - .12, .015, lamp, na=4); patch(back(0), back(.16), zg, zg + .15, .012, plain((.75, .77, .78), .4), na=3); patch(back(0), back(.15), zg + .03, zg + .11, .015, plain((.02, .16, .07), .4), na=3); patch(back(0), back(wide * 1.3), z0 + .02, z0 + .16, .010, dk)
    if truck: patch(back(0), back(wide * 1.32), z0 + .16, z0 + .36, .05, chrome); patch(back(wide * 1.22), back(wide * 1.235), z0 + .4, tr_ - .02, .006, dk, na=2)
    # doors, handles, sills, arch trim
    d0 = c['wb'] - .22; doors = [d0, c['pil'][0], (c['pil'][1] - .08 if len(c['pil']) > 1 else c['rb'] - .02)] if not truck else [d0, c['pil'][0], -1.02]; [patch(AT(l + .005), AT(l - .005), z0 + .14, top(l) - .01, .0025, dk, na=2, nz=12) for l in doors + ([-1.20] if truck else [])]
    for l in doors[1:]: P = S(AT(l + .16), top(l) - .13); [k.box(l + .08, l + .26, sg * P[1] - .004 if sg > 0 else sg * P[1] - .03, sg * P[1] + .03 if sg > 0 else sg * P[1] + .004, top(l) - .145, top(l) - .115, paint_) for sg in (1, -1)]
    patch(AT(c['ax'][0] - Ra - .02), AT(c['ax'][1] + Ra + .02), z0, z0 + (.13 if c['clad'] else .05), .012, dk, na=30)
    if c['clad']:
        for w in c['ax']: f = np.linspace(-.15, PI + .15, 25); rr = np.linspace(Ra - .004, Ra + .07, 4); P = S(AT(w + rr[None] * np.cos(f)[:, None]), zw + rr[None] * np.sin(f)[:, None], .014); [k.grid(P * (1, sg, 1), dk, flip=sg > 0) for sg in (1, -1)]
    # greenhouse
    a = np.linspace(0, 2 * PI, 2400, endpoint=False); s_ = lambda x: pw(x, 7.); bx, by = s_(np.cos(a)), s_(np.sin(a)); hb = hw - .085; cb, hlb = (c['wb'] + c['rb']) / 2, (c['wb'] - c['rb']) / 2; cr, hlr = (c['wt'] + c['rt']) / 2, (c['wt'] - c['rt']) / 2; ac = np.r_[0, np.cumsum(np.hypot(np.diff(bx * hlb), np.diff(by * hb)))]; ix = np.searchsorted(ac, np.linspace(0, ac[-1], 170, endpoint=False)); bx, by = bx[ix], by[ix]; T = np.array([0, .05, .055, .2, .35, .5, .65, .8, .895, .9, .95, 1.]); lb = cb + hlb * bx; zb = top(lb) - .012; roofz = c['roof'] - .035 * (bx * 1.) ** 2 - .03 * np.abs(by) ** 6
    G_ = np.stack([(lb[:, None] * (1 - T) + (cr + hlr * bx)[:, None] * T), (by * hb)[:, None] * (1 - T) + (by * c['hr'])[:, None] * T + by[:, None] * .11 * T * (1 - T), zb[:, None] * (1 - T) + roofz[:, None] * T], -1); face = np.where(np.abs(by) < .87, 2, 1)
    for i in range(170):
        j = (i + 1) % 170; lm = (lb[i] + lb[j]) / 2; ym = abs(by[i] + by[j]) / 2; xm = abs(bx[i] + bx[j]) / 2; win = (ym < .885) or (ym > .95 and xm < .90 and all(abs(lm - p) > .045 for p in c['pil'])); pb = ym > .95 and any(abs(lm - p) <= .045 for p in c['pil'])
        for t0, t1, m in ((0, 3, dk if win or pb else paint_), (2, 9, gl if win else dk if pb else paint_), (8, 12, paint_)): k.grid(G_[[i, j], t0:t1], m, flip=True)
    order = np.argsort(np.arctan2(by, bx)); R_ = np.linspace(1, 0, 6); cen = np.array((cr, 0, c['roof'])); ring = G_[:, -1]; k.grid(np.stack([cen + (ring - cen) * (q, q, 1) * 1. + (0, 0, .03 * (1 - q * q)) for q in R_], 1).transpose(1, 0, 2), paint_, True)
    # mirrors, rails, wheels
    for sg in (1, -1):
        mx = c['wb'] - .30; mz = top(mx) + .07; u, w = np.meshgrid(np.linspace(0, PI, 9), np.arange(12) * PI / 6, indexing='ij'); el = lambda r: np.stack([mx + r[0] * pw(np.sin(u), 2.6) * pw(np.cos(w), 3), sg * (hw + .10) + r[1] * pw(np.cos(u), 2.6), mz + r[2] * pw(np.sin(u), 2.6) * pw(np.sin(w), 3)], -1); k.grid(el((.075, .115, .085)), paint_ if not truck else dk, True); k.box(mx - .02, mx + .03, sg * (hw - .06) - .05, sg * (hw - .06) + .06, mz - .07, mz - .03, dk); k.grid(np.concatenate([[np.full((12, 3), (mx, sg * (hw + .1), mz + .125))], np.stack([[(mx + r * 1.0 * math.cos(q), sg * (hw + .10) + r * 1.5 * math.sin(q), z) for q in np.arange(12) * PI / 6] for r, z in ((.04, mz + .122), (.062, mz + .105), (.074, mz + .07))])]), SNOW(), True)
    tyre = mat('tyre', lambda N: N.out(principled(N, Base_Color=N.mix(N.step(N.noise(9, 5, .7, N.n('NewGeometry').outputs['Position']), .5, .68), (.012, .012, .012, 1), (.42, .45, .5, 1)), Roughness=.9))); al = mat('alloy', lambda N: N.out(principled(N, Base_Color=N.mix(N.step(N.noise(14, 5, .7, N.n('NewGeometry').outputs['Position']), .54, .68), (.13, .135, .145, 1), (.42, .45, .5, 1)), Metallic=.45, Roughness=.5))); wr = c['wr']; rim = wr * .66
    for w in c['ax']:
        for sg in (1, -1):
            Yo = hw - .035; P = lambda y, r: [(w + r * math.cos(q), sg * (Yo - y), wr + r * math.sin(q)) for q in np.arange(32) * PI / 16]; k.grid([P(*p) for p in ((.035, rim - .01), (.012, rim + .012), (.0, wr * .86), (.012, wr * .95), (.035, wr), (.21, wr), (.235, wr * .9), (.235, .1))], tyre, True); k.grid([P(*p) for p in ((.012, rim + .012), (.02, rim), (.05, rim * .95), (.12, rim * .9))], al, True); k.grid([P(.125, rim * .92), P(.125, .0)], dk, True); k.grid([P(*p) for p in ((.10, .085), (.045, .075), (.035, .055), (.035, 0))], al, True)
            for q in range(7):
                for dq in (0,): a_ = q * 2 * PI / 7 + .3 + dq; d = np.array((math.cos(a_), 0, math.sin(a_))); e = np.array((-d[2], 0, d[0])); o = np.array((w, 0, wr)); V = [o + d * r + e * s2 * wd + np.array((0, sg * (Yo - y), 0)) for r, wd, y in ((.05, .034, .05), (rim * .97, .024, .03)) for s2 in (-1, 1)] + [o + d * r + e * s2 * wd + np.array((0, sg * (Yo - .11), 0)) for r, wd in ((.05, .034), (rim * .97, .024)) for s2 in (-1, 1)]; k.add(V, [(0, 1, 3, 2), (0, 2, 6, 4), (1, 5, 7, 3)], al, flat=True)
    # snow: a drifted blanket lofted over bonnet, windscreen, roof and boot
    rn = random.Random(len(kind) * 7 + deep); f = 1. if deep else .62
    def blanket(l1, l0, w, zf_, T_, seed, wadd=0., y0=None):
        n = max(6, int((l1 - l0) / .055)); m = 30; ls = np.linspace(l1, l0, n + 1); P = np.zeros((n + 1, m + 1, 3))
        for i, l in enumerate(ls):
            W = w(l); T__ = T_(l)
            for j in range(m + 1):
                v = -math.cos(PI * j / m) if y0 is None else j / m * 2 - 1; v = v * .75 + (j / m * 2 - 1) * .25 if y0 is None else v; yc, hh = (0, W) if y0 is None else ((y0(l) + W) / 2 * (1 if wadd >= 0 else -1), (W - y0(l)) / 2); y = yc + v * hh; e = min(hh * (1 - abs(v)), l1 - l, l - l0); rr_ = min(T__ * 1.25, .24, hh * .9); r = min(1, max(0, e) / rr_); pf = math.sqrt(max(0, 1 - (1 - r) ** 2)); nz = .84 + .34 * noise.noise(Vector((l * 1.1 + seed, y * 1.4, seed))) + .12 * noise.noise(Vector((l * 4, y * 4, seed))); P[i, j] = (l, y, zf_(l, y) + T__ * pf * nz - .07 * (1 - r) * (1 + .8 * noise.noise(Vector((l * 5, y * 3, seed + 4)))))
        k.grid(P, SNOW(), flip=False)
    def wbody(l): return float(np.interp(-l, -ol, oy)) - .075
    def width(l): 
        if l >= c['wb']: return wbody(l)
        if l >= c['wt']: t = (c['wb'] - l) / (c['wb'] - c['wt']); return wbody(c['wb']) * (1 - t) + (c['hr'] + .022) * t - .05 * math.sin(PI * t)
        if l >= c['rt']: return c['hr'] + .022
        if l >= c['rb'] and not truck: t = (c['rt'] - l) / (c['rt'] - c['rb']); return (c['hr'] + .022) * (1 - t) + wbody(l) * t
        return wbody(l)
    def under(l, y):
        if l >= c['wb'] or l <= c['rb']: return float(top(l)) + .035 * (1 - (y / hw) ** 2)
        a_, b_, za, zb_ = (c['wb'], c['wt'], float(top(c['wb'])), c['roof']) if l > c['wt'] else (c['rb'], c['rt'], float(top(c['rb'])), c['roof'])
        t = min(1, (l - a_) / (b_ - a_)); return za * (1 - t) + (zb_ - .02 * (y / hw) ** 2) * t if t < 1 else c['roof'] + .02 - .05 * (y / hw) ** 4
    def thick(l): return f * float(np.interp(l, [-L2, c['rb'], (c['rb'] + c['rt']) / 2, c['rt'], c['wt'], (c['wt'] + c['wb']) / 2, c['wb'], L2 - .35, L2], [.2, .24, .13, .26, .26, .12, .20, .20, .12]))
    end = -L2 + .10 if kind == 'sedan' else c['rt'] - .03; blanket(L2 - .10, end, width, under, thick, 3.3 * deep + len(kind))
    if truck: blanket(c['rb'] - .10, -L2 + .06, lambda l: wbody(l) + .015, lambda l, y: float(top(l)) - .02, lambda l: .22 * f + .05, 8.1 + deep)
    for sg in (1, -1): blanket(c['wt'] + .2, c['rb'] + .15, lambda l: hw - .055, lambda l, y: float(top(l)) - .01, lambda l: .05, 5. + sg, sg, lambda l: hw - .16)
    k.grid([[(L2 - .02 - .02 * abs(y) + dx, y, z0 + dz + .02 * math.sin(y * 9)) for y in np.linspace(-hw * .55, hw * .55, 14)] for dx, dz in ((.03, .245), (.02, .285), (-.03, .30), (-.10, .285))], SNOW())
    if kind == 'suvbox': zr = c['roof'] + .10; k.box(cr - .95, cr + .95, .08, .62, zr, zr + .30, dk); [k.box(cr + x - .02, cr + x + .02, -.66, .66, zr - .08, zr - .04, dk) for x in (-.6, .6)]; blanket(cr + .99, cr - .99, lambda l: .66, lambda l, y: zr + .30, lambda l: .24 * f, 2.2, 1, lambda l: .04)
    me = k.mesh(f'car_{kind}{deep}'); return me
def parked_car(col, s, side, z, kind='suv', color=0, yaw=0., dx=0., deep=1):
    """Vehicle at the kerb, nose the way that side drives; z = road height. kind: sedan wagon suv suvbox pickup."""
    me = shared(('car', kind, deep), lambda: carmesh(kind, deep)); hw = CAR[kind]['hw']; return inst(col, me, Matrix.Translation((EDGE[side] - side * (hw + .42 + dx), s, z + .005)) @ Matrix.Rotation(PI / 2 * side + yaw, 4, 'Z'), COLORS[color % len(COLORS)] if isinstance(color, int) else color)

# ---- furniture ----
def benchgeo(t):
    b = Build(t, 'bench'); m = black(); wd = scanmat('wood_table_001', (.20, .10, .055), keep=.2); [b.box(-.85, .85, -.30 + i * .085, -.23 + i * .085, .43 + .008 * abs(i - 2), .455 + .008 * abs(i - 2), wd, .008) for i in range(6)]
    for i in range(5): y, z = .235 + i * .032, .53 + i * .083; b.box(-.85, .85, y, y + .025, z, z + .066, wd, .008)
    b.finish(); k = Mk()
    for x in (-.8, 0, .8): k.tube([(x, -.36, 0), (x, -.31, .2), (x, -.29, .42), (x, .21, .42), (x, .29, .6), (x, .42, .95)], .017, m, 8); k.tube([(x, .4, 0), (x, .28, .2), (x, .2, .42)], .017, m, 8)
    for x in (-.8, .8): k.tube([(x, -.29, .42), (x, -.33, .6), (x, -.27, .66), (x, .1, .66), (x, .3, .67)], .015, m, 8)
    t.objects.link(bpy.data.objects.new('bf', k.mesh('benchframe'))); snow_slab(t, TRS(0, -.07, .465), 1.62, .46, .17, .035, 4, .02); snow_slab(t, TRS(0, .385, .935), 1.68, .05, .06, .03, 9, .015)
def bench(col, s, side, z, back=True, x=None): x = EDGE[side] + side * 1.5 if x is None else x; place(col, 'bench', benchgeo, Matrix.Translation((x, s, z)) @ Matrix.Rotation((-PI / 2 if side > 0 else PI / 2) + (0 if back else PI), 4, 'Z'))
def sheltergeo(t):
    """Bus shelter of old town: black steel posts, long ridged roof rising to one end, glass back, two bench bays, name plaque."""
    b = Build(t, 'shelter'); m = black(); X = [-2.15, -.75, .75, 2.15]; zr = lambda x: 2.72 + (x + 2.75) * .092; W = [.62, -.62]
    for x in X: [b.box(x - .05, x + .05, y - .05, y + .05, 0, zr(x), m) for y in W]; b.box(x - .04, x + .04, -.62, .62, zr(x) - .12, zr(x), m)
    r = lambda x0, x1, y0, y1, a, c, mm, bv=.006: b.mesh([(x, y, zr(x) + q) for x in (x0, x1) for y in (y0, y1) for q in (a, c)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mm, bv); [r(-2.75, 2.75, y - .05, y + .05, -.02, .13, m) for y in W]; r(-2.8, 2.8, -.95, .95, .13, .165, plain((.05, .045, .04), .5, .5)); [r(x - .03, x + .03, -.95, .95, .06, .13, m) for x in (-2.6, -1.5, 0, 1.5, 2.6)]; gl = mat('shglass', lambda N: N.out(N.n('MixShader', i0=.16, i1=N.n('BsdfTransparent', Color=(.86, .92, .92, 1)), i2=N.n('BsdfAnisotropic', Color=(.8, .85, .9, 1), Roughness=.06))))
    for x0, x1 in ((X[0], X[1]), (X[2], X[3])): b.quad([(x0 + .05, .60, .75), (x1 - .05, .60, .75), (x1 - .05, .60, 2.35), (x0 + .05, .60, 2.35)], gl); b.box(x0, x1, .58, .62, .32, .74, m); b.box(x0 + .04, x1 - .04, .16, .58, .43, .48, scanmat('wood_table_001', (.30, .15, .07), keep=.3)); b.box(x0, x1, .585, .615, 2.35, 2.4, m); [b.box(x - .02, x + .02, .2, .56, .12, .43, m) for x in (x0 + .1, x1 - .1)]
    for x, sg in ((X[0], 1), (X[3], -1)): b.quad([(x, -.5, .4), (x, .5, .4), (x, .5, 2.2), (x, -.5, 2.2)], gl)
    b.box(X[2] - .02, X[3] + .3, -.70, -.67, 2.36, 2.88, scanmat('weathered_plank_siding', (.07, .065, .06), keep=.2)); b.finish(); cu = bpy.data.curves.new('t', 'FONT'); cu.body = 'OLD TOWN'; cu.size = .27; cu.extrude = .012; cu.align_x = cu.align_y = 'CENTER'; cu.font = bpy.data.fonts.load(os.path.join(A, 'fonts', FONT['west'] + '.ttf'), check_existing=True); cu.materials.append(plain((.5, .5, .52), .4, .8)); o = bpy.data.objects.new('t', cu); o.matrix_world = Matrix.Translation(((X[2] + X[3]) / 2 + .14, -.715, 2.62)) @ Matrix.Rotation(PI / 2, 4, 'X'); t.objects.link(o)
    snow_slab(t, Matrix.Translation((0, 0, zr(0) + .165)) @ Matrix.Rotation(-math.atan(.092), 4, 'Y'), 5.6, 1.9, .30, .07, 12, .03); icicles(t, Vector((-2.75, -.95, zr(-2.75) + .13)), Vector((2.75, -.95, zr(2.75) + .13)), 5, .28); snow_slab(t, TRS(0, -.8, 0), 5.2, .3, .06, .06, 3)
def shelter(col, s, side, z, e=60):
    M = Matrix.Translation((EDGE[side] + side * 1.62, s, z)) @ Matrix.Rotation(-PI / 2 if side > 0 else PI / 2, 4, 'Z'); place(col, 'shelter', sheltergeo, M)
    if e: light(col, M @ Vector((0, 0, 2.6)), e, 2.6, (1, .74, .46), sy=.06); place(col, 'shtube', lambda t: (lambda q: (q.box(-1.3, 1.3, -.04, .04, 2.69, 2.72, dim(glow((1, .78, .5), 6)), 0), q.finish()))(Build(t, 'tube')), M)
def hydrant(col, s, side, z):
    def geo(t): [t.objects.link(bpy.data.objects.new(n, o.data)) for n, o in lib('fire_hydrant').items() if not n.endswith('aged') and 'chain' not in n]; k = Mk(); k.lathe([(.05, .70), (.115, .735), (.125, .77), (.10, .835), (.05, .87), (0, .88)], SNOW(), 14); k.lathe([(.12, .10), (.2, .12), (.32, .06), (.5, -.05)], SNOW(), 16); t.objects.link(bpy.data.objects.new('hs', k.mesh('hydsnow')))
    place(col, 'hydrant', geo, Matrix.Translation((EDGE[side] + side * .85, s, z)) @ Matrix.Rotation(PI / 2 * side, 4, 'Z'))
def bingeo(t):
    k = Mk(); m = black(); k.lathe([(0, 0), (.27, 0), (.27, .06), (.25, .08), (.29, .86), (.31, .87), (.31, .93), (.30, .95), (.29, 1.06), (.2, 1.13), (0, 1.15)], m, 28); k.lathe([(.302, .955), (.297, 1.02)], plain((.05, .22, .42), .4), 28)
    for i in range(22): a = i * 2 * PI / 22; c, s = math.cos(a), math.sin(a); k.tube([(c * .272, s * .272, .1), (c * .307, s * .307, .85)], .012, m, 4)
    k.lathe([(.30, 1.06), (.31, 1.09), (.27, 1.19), (.15, 1.26), (0, 1.27)], SNOW(), 18); t.objects.link(bpy.data.objects.new('bin', k.mesh('bin')))
def stonebin(t): b = Build(t, 'sb'); m = scanmat('white_stucco', (.40, .33, .25), scale=.4, bump=1., keep=.1); b.box(-.27, .27, -.27, .27, 0, .92, m, .03); b.box(-.29, .29, -.29, .29, .92, 1.0, m, .03); b.box(-.2, .2, -.285, -.265, .62, .84, plain((.02, .02, .02), .7)); b.finish(); snow_slab(t, TRS(0, 0, 1.0), .56, .56, .17, .04, 2, .015)
def trash(col, s, side, z, stone=True):
    M = Matrix.Translation((EDGE[side] + side * 1.05, s, z)); place(col, 'bin', bingeo, M)
    if stone: place(col, 'stonebin', stonebin, M @ TRS(0, .85 * side, 0, -PI / 2 * side))
def parksign(col, s, side, z):
    def geo(t): b = Build(t, 'ps'); b.box(-.025, .025, -.025, .025, 0, 2.6, plain((.35, .36, .37), .4, .8), .004); [b.box(-.32, .32, -.030, -.022, q, q + .035, plain((.35, .36, .37), .4, .8), 0) for q in (2.02, 2.34)]; [b.box(x0, x1, y - .004, y + .004, 1.95, 2.45, plain((.75, .76, .76), .5), .002) for x0, x1, y in ((-.36, -.04, -.03), (.04, .36, -.03))]; [b.box(-.33, -.07, -.036, -.0345, z_, z_ + h, plain((.01, .16, .07), .5), 0) for z_, h in ((2.28, .13), (2.18, .05), (2.10, .04), (2.0, .06))]; [b.box(.07, .33, -.036, -.0345, z_, z_ + h, plain((.4, .015, .015), .5), 0) for z_, h in ((2.3, .1), (2.2, .05), (2.10, .05), (2.0, .06))]; b.finish(); snow_slab(t, TRS(0, -.02, 2.45), .74, .05, .05, .03, 1, .01)
    place(col, 'psign', geo, Matrix.Translation((EDGE[side] + side * .55, s, z)) @ Matrix.Rotation(PI / 2 if side < 0 else -PI / 2, 4, 'Z'))

# ---- all together ----
def dress(col, s0, s1, Z=0., cars=True, trees=True, lampwatt=450):
    """Everything that stands on the ground between s0 and s1."""
    Z = zf(Z); L = layout(); k = lambda s: s0 <= s < s1; w = lambda s: Z(s) + KERB
    if trees: [street_tree(col, s, d, w(s) - .02, v, f, q) for s, d, v, f, q in L['trees'] if k(s)]
    for i, (s, d) in enumerate(L['lamps']):
        if k(s): lamppost(col, s, d, w(s), banner=(None, 0, None, 1)[i % 4], e=lampwatt)
    if cars: [parked_car(col, s, d, Z(s), kd, c, y, dx, dp) for s, d, kd, c, dx, y, dp in L['cars'] if k(s)]
    [bench(col, s, d, w(s)) for s, d in L['benches'] if k(s)]; [hydrant(col, s, d, w(s)) for s, d in L['hydrants'] if k(s)]; [trash(col, s, d, w(s), i % 3 != 1) for i, (s, d) in enumerate(L['bins']) if k(s)]; [shelter(col, s, d, w(s)) for d, s in SHELTER if k(s)]; [flagpole(col, s, d, w(s)) for d, s in POLES if k(s)]; [parksign(col, s + 1.5, d, w(s)) for s, d in L['gaps'][::3] if k(s) and seen(s, d)]
    for i, c in enumerate(SIGNALS):
        st, o = 'green', 'red'  # Lincoln has the green
        for s, d, a, cr in ((c + 9.3, 1, st, False), (c - 9.3, -1, st, False), (c - 9.3, 1, o, True), (c + 9.3, -1, o, True)):
            if k(s): signal(col, s, d, w(s), a, cr)
    for c, n in NAMES_.items(): [corner_pole(col, c + d * 12.2, d, w(c), n, -d, (d > 0) * 1) for d in (-1, 1) if k(c + d * 12.2)]
def build(col, s0, s1, Z=0., fine=.1): ground(col, s0, s1, fine, Z); dress(col, s0, s1, Z)

def _row(f): return lambda col, z: f(col, z + .45)
BUILDINGS = dict(street=lambda col, z: build(col, 500, 560, z + .3), tree=_row(lambda c, z: [street_tree(c, 5 * i, -1, z, i) for i in range(4)]), lamp=_row(lambda c, z: (lamppost(c, 0, -1, z, banner=0), corner_pole(c, 4, -1, z), hydrant(c, 1.5, -1, z), trash(c, 2.4, -1, z))), signal=_row(lambda c, z: signal(c, 10, 1, z)), cars=_row(lambda c, z: [parked_car(c, 6 * i, -1, z, k, i) for i, k in enumerate(('sedan', 'wagon', 'suv', 'pickup'))]), shelter=_row(lambda c, z: (shelter(c, 0, -1, z), bench(c, 4.4, -1, z))))
