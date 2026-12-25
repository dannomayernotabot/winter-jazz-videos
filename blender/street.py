"""One 96 m block of a snowed-in mountain main street. It repeats end to end, so a camera that travels
exactly one block arrives at an identical view: a seamless loop."""
import bpy, math, random
from mathutils import Vector, Matrix, noise
from kit import *
P = 96.0; FX = 8.4; R = random.Random(11); WARM = (1, .56, .22); PI = math.pi

def ground_h(x, y):
    a = abs(x); w = 2 * PI / P; per = lambda k, ph: math.sin(k * w * y + ph)  # periodic along the street
    n = lambda f, o=0: noise.noise(Vector((x * f, math.cos(w * y) * P / 6.283 * f, math.sin(w * y) * P / 6.283 * f + o)))
    h = .035 * n(.9) + .012 * n(4, 7)
    for c in (-1.0, 1.0):                                   # runner and tyre ruts
        d = abs(x - c - .12 * per(2, c) - .05 * per(7, 1)); h -= .05 * math.exp(-(d / .12) ** 2); h += .022 * math.exp(-((d - .24) / .09) ** 2)
    if a < 2.2: h += .02 * n(7, 3) - .012
    bank = (.52 + .3 * n(.45, 3) + .16 * n(1.6, 9)); bank *= 1 - .85 * max(0, per(3, 1.3 if x > 0 else 4)) ** 14; h += bank * math.exp(-(((a - 4.75) / .55) ** 2)) + .06 * n(3.3, 1) * math.exp(-((a - 4.7) / .9) ** 2)
    if a > 5.2: h = h * (1 - min(1, (a - 5.2) / .4)) + (.14 + .02 * n(1.5, 5) + .018 * n(6, 2)) * min(1, (a - 5.2) / .4)
    return h

def ground(col):
    V, F, xs = [], [], []; x = -12.0
    while x <= 12: xs.append(x); x += .055 if abs(x) < 6 else .12
    ny = int(P / .075)
    for j in range(ny + 1):
        for x in xs: V.append((x, P * j / ny, ground_h(x, P * j / ny)))
    n = len(xs); F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(ny) for i in range(n - 1)]
    def f(N):
        g = N.n('NewGeometry').outputs['Position']; s = N.n('SeparateXYZ', Vector=g); ax = N.m('ABSOLUTE', s.outputs[0]); c, r, b = scan(N, 'snow_02', 1, .9, .035); c2, r2, b2 = scan(N, 'asphalt_snow', 1, .8, .02)
        ns = N.noise(1.4, 6, .62, g); road = N.m('MULTIPLY', N.step(ax, 3.9, 3.0), N.step(ns, .44, .62)); side = N.m('MULTIPLY', N.step(ax, 5.5, 5.9), N.step(N.noise(1.1, 5, .6, g), .46, .6)); worn = N.m('MULTIPLY', N.m('MAXIMUM', road, N.m('MULTIPLY', side, .8)), .75)
        fine = N.n('Bump', Strength=.5, Distance=.012, Height=N.noise(60, 4, .65, g), Normal=b); white = principled(N, Base_Color=N.mix(.75, c, (.86, .9, .97, 1)), Roughness=.55, Normal=fine.outputs[0], Sheen_Weight=.1, Specular_IOR_Level=.45)
        wet = principled(N, Base_Color=N.mix(.35, c2, (.5, .55, .65, 1)), Roughness=N.m('MULTIPLY', r2, .55), Normal=b2, Specular_IOR_Level=.7); N.out(N.n('MixShader', i0=worn, i1=white, i2=wet))
    me = bpy.data.meshes.new('ground'); me.from_pydata(V, [], F); me.materials.append(mat('ground', f)); me.shade_smooth(); o = bpy.data.objects.new('ground', me); col.objects.link(o); return o

BULB = None
def bulbs(col, pts, colors, r=.022):
    """Fairy lights: one small sphere mesh per colour, joined."""
    groups = {}
    for i, p in enumerate(pts): groups.setdefault(colors[i % len(colors)], []).append(p)
    ico = [Vector(v).normalized() for v in ((0, 0, 1), (.89, 0, .45), (.28, .85, .45), (-.72, .53, .45), (-.72, -.53, .45), (.28, -.85, .45), (.72, .53, -.45), (-.28, .85, -.45), (-.89, 0, -.45), (-.28, -.85, -.45), (.72, -.53, -.45), (0, 0, -1))]; IF = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5), (0, 5, 1), (1, 6, 2), (2, 7, 3), (3, 8, 4), (4, 9, 5), (5, 10, 1), (2, 6, 7), (3, 7, 8), (4, 8, 9), (5, 9, 10), (1, 10, 6), (11, 7, 6), (11, 8, 7), (11, 9, 8), (11, 10, 9), (11, 6, 10)]
    for c, ps in groups.items():
        V = [p + q * r for p in ps for q in ico]; F = [tuple(12 * k + i for i in f) for k in range(len(ps)) for f in IF]; me = bpy.data.meshes.new('bulbs'); me.from_pydata(V, [], F); me.materials.append(glow(c, 26)); o = bpy.data.objects.new('bulbs', me); o['bulbs'] = 1; col.objects.link(o)
        if hasattr(me, 'cycles'): pass
        me.materials[0].cycles.emission_sampling = 'NONE'
def light(col, p, e, size=.3, color=WARM, kind='AREA', rot=None, sy=None):
    d = bpy.data.lights.new('l', kind); d.energy = e; d.color = color
    if kind == 'AREA': d.shape = 'RECTANGLE'; d.size = size; d.size_y = sy or size
    else: d.shadow_soft_size = size
    o = bpy.data.objects.new('l', d); o.matrix_world = Matrix.Translation(p) @ (rot or Matrix()); col.objects.link(o); return o
GOLD, XM = [(1, .62, .25)], [(1, .62, .25), (1, .08, .04), (.1, .8, .2), (.1, .35, 1), (1, .4, .05)]

def garland(col, a, b, sag=.12, dens=26, r=.13, lights=GOLD):
    """Real fir twigs wired along a line, with bulbs nestled in."""
    T = [o for n, o in lib('fir_tree_01', ['_LOD1', '_trunk', 'twig']).items() if n in ('fir_tree_01_twig_tip_b_LOD1', 'fir_tree_01_twig_tip_d_LOD1', 'fir_tree_01_twig_tip_a_LOD1')]; L = (b - a).length; n = max(3, int(L * dens * 1.8)); at = lambda t: a.lerp(b, t) + Vector((0, 0, -sag * 4 * t * (1 - t)))
    d = (b - a).normalized()
    for i in range(n):
        t = i / n; o = R.choice(T); q = d.to_track_quat('Y', 'Z').to_matrix().to_4x4(); MERGE.add(o, Matrix.Translation(at(t)) @ q @ Matrix.Rotation(R.random() * 6.28, 4, 'Y') @ Matrix.Rotation(R.uniform(-.5, .5) + (PI if R.random() < .5 else 0), 4, 'Z') @ Matrix.Scale(R.uniform(.24, .42) * r / .13, 4))
    bulbs(col, [at(t / (L * 7)) + Vector((R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(-.6, 1))) * r * .75 for t in range(int(L * 7))], lights, .014)
def wreath(col, M, r=.28):
    T = lib('fir_tree_01')['fir_tree_01_twig_tip_b_LOD1'], lib('fir_tree_01')['fir_tree_01_twig_tip_a_LOD1']
    for i in range(44): a = i / 44 * 2 * PI; MERGE.add(R.choice(T), M @ Matrix.Rotation(a, 4, 'Y') @ Matrix.Translation((r, 0, 0)) @ Matrix.Rotation(PI / 2 * 0 + R.uniform(-.5, .5), 4, 'Y') @ Matrix.Rotation(PI / 2 + R.uniform(-.4, .4), 4, 'X') @ Matrix.Scale(R.uniform(.22, .34), 4))
    red = plain((.45, .01, .015), .45); b = Build(col, 'bow'); b.M = M @ Matrix.Translation((0, -.08, -r)); 
    for s in (-1, 1): b.mesh([(0, 0, .02), (s * .13, -.03, .09), (s * .15, -.03, -.03), (0, 0, -.02), (0, -.03, .03), (s * .11, -.07, .08), (s * .12, -.07, -.03), (0, -.03, -.03)], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)], red); b.mesh([(0, -.02, 0), (s * .04, -.02, 0), (s * .1, -.03, -.24), (s * .04, -.03, -.26)], [(0, 1, 2, 3)], red)
    b.finish(); bulbs(col, [M @ Vector((math.cos(i * .7) * r, -.07, math.sin(i * .7) * r)) for i in range(9)], GOLD, .013)
def icicles(col, a, b, dens=5, L=.32):
    V, F = [], []; n = int((b - a).length * dens)
    for i in range(n):
        p = a.lerp(b, (i + R.random()) / n); l = L * R.random() ** 2 + .04; r = .008 + .035 * l; k = len(V); V += [p + Vector((math.cos(q * 1.047) * r, math.sin(q * 1.047) * r, .01)) for q in range(6)] + [p + Vector((math.cos(q * 1.047) * r * .55, math.sin(q * 1.047) * r * .55, -l * .55)) for q in range(6)] + [p - Vector((0, 0, l))]
        F += [(k + q, k + (q + 1) % 6, k + 6 + (q + 1) % 6, k + 6 + q) for q in range(6)] + [(k + 6 + q, k + 6 + (q + 1) % 6, k + 12) for q in range(6)]
    if V: me = bpy.data.meshes.new('ice'); me.from_pydata(V, [], F); me.materials.append(ice()); me.shade_smooth(); col.objects.link(bpy.data.objects.new('ice', me))

SIGNF = None
def sign_text(col, M, txt, size, color=(1, .74, .36), glow_s=1.2, font=0):
    c = bpy.data.curves.new('t', 'FONT'); c.body = txt; c.size = size; c.extrude = .012; c.bevel_depth = .002; c.align_x = 'CENTER'; c.align_y = 'CENTER'; fs = ['Rye', 'Pacifico', 'Playfair']; p = os.path.join(A, 'fonts', fs[font] + '.ttf')
    if os.path.exists(p): c.font = bpy.data.fonts.load(p, check_existing=True)
    c.materials.append(mat(f'gilt{color}{glow_s}', lambda N: N.out(principled(N, Base_Color=(*color, 1), Metallic=.6, Roughness=.35, Emission_Color=(*color, 1), Emission_Strength=glow_s)))); o = bpy.data.objects.new('t', c); o.matrix_world = M; col.objects.link(o)

def interior(b, col, x0, x1, z0, z1, depth, kind, M):
    """A furnished room behind the shop window, x0..x1 wide; y runs into the building (negative)."""
    wall = scanmat(R.choice(['weathered_plank_siding', 'painted_brick']), R.choice([(.62, .42, .24), (.5, .3, .18), (.42, .46, .36), (.6, .5, .36)])); fl = scanmat('dark_wooden_planks'); B = -.32
    b.box(x0, x1, B - depth - .05, B - depth, z0 - .6, z1, wall, 0); b.box(x0 - .04, x0, B - depth, B, z0 - .6, z1, wall, 0); b.box(x1, x1 + .04, B - depth, B, z0 - .6, z1, wall, 0); b.box(x0, x1, B - depth, B, z0 - .65, z0 - .6, fl, 0); b.box(x0, x1, B - depth, B, z1, z1 + .05, plain((.5, .42, .32), .8), 0)
    w = x1 - x0; F0 = z0 - .6; wood = scanmat('wood_table_001'); b.box(x0, x1, B - .55, B, z0 - .12, z0 - .06, wood)  # display ledge
    pl = lambda o, x, y, z, rz=0, s=1: put(col, o, M @ TRS(x, y, z, rz, s))
    bt = list(lib('wine_bottles_01').values()); bk = [o for n, o in lib('book_encyclopedia_set_01').items() if 'book' in n]; cr = lib('croissant')['croissant']; tea = [o for n, o in lib('tea_set_01').items() if 'lid' not in n]; cake = lib('strawberry_chocolate_cake')['strawberry_chocolate_cake']; bask = lib('wicker_basket_01')['wicker_basket_01']
    def cen(o): bb = [Vector(c) for c in o.bound_box]; return sum((c.x for c in bb)) / 8, sum((c.y for c in bb)) / 8, min(c.z for c in bb)
    def stand(o, x, y, z, rz=0, s=1): c = cen(o); put(col, o, M @ TRS(x, y, z, rz, s) @ Matrix.Translation((-c[0], -c[1], -c[2])))
    for k in range(5):  # back wall shelving, stocked
        z = F0 + .5 + k * .42; b.box(x0 + .1, x1 - .1, B - depth, B - depth + .3, z - .035, z, wood); x = x0 + .2
        while x < x1 - .2:
            if kind == 'books' or (kind == 'gifts' and R.random() < .4): stand(R.choice(bk), x, B - depth + .16, z, 0, 1.2); x += .042 if R.random() < .93 else .2
            elif kind == 'bakery': stand(cr, x, B - depth + .17, z, R.random() * 6, 1.15); x += .2
            elif kind == 'cafe' and R.random() < .5: stand(R.choice(tea), x, B - depth + .16, z, R.random() * 6, 1.3); x += .22
            else: stand(R.choice(bt), x, B - depth + .15, z, R.random() * 6, 1); x += .13 if R.random() < .9 else .3
    x = x0 + .28
    while x < x1 - .25:  # window display
        q = R.random()
        if kind in ('bakery', 'cafe') and q < .45: stand(cake, x, B - .28, z0 - .06, 0, 1.25); x += .42
        elif q < .6: stand(bask, x, B - .28, z0 - .06, R.random(), 1); [stand(cr, x + R.uniform(-.09, .09), B - .28 + R.uniform(-.07, .07), z0 - .03 + .035 * i, R.random() * 6) for i in range(5)]; x += .55
        elif q < .8: 
            s = R.uniform(.16, .3); c = R.choice([(.5, .02, .02), (.02, .2, .07), (.55, .4, .12), (.7, .66, .58)]); b.box(x - s / 2, x + s / 2, B - .28 - s / 2, B - .28 + s / 2, z0 - .06, z0 - .06 + s, plain(c, .35)); rb = plain((.8, .62, .25), .3, .7); b.box(x - .015, x + .015, B - .283 - s / 2, B - .277 + s / 2, z0 - .06, z0 - .055 + s, rb, 0); b.box(x - s / 2 - .003, x + s / 2 + .003, B - .295, B - .265, z0 - .06, z0 - .055 + s, rb, 0); x += s + .12
        else: t = lib('fir_sapling')['fir_sapling_c']; stand(t, x, B - .28, z0 - .06, R.random() * 6, .8); bulbs(col, [M @ Vector((x + R.gauss(0, .09), B - .28 + R.gauss(0, .09), z0 + R.uniform(.05, .45))) for _ in range(22)], GOLD, .008); x += .5
    lamp = lib('hanging_industrial_lamp')['hanging_industrial_lamp']; n = max(1, round(w / 1.6))
    for i in range(n): x = x0 + w * (i + .5) / n; put(col, lamp, M @ TRS(x, B - depth * .45, z1 - 1.0 * .8 if False else z1, 0, .6)); bulbs(col, [M @ Vector((x, B - depth * .45, z1 - .72))], [(1, .66, .32)], .05)
    light(col, M @ Vector(((x0 + x1) / 2, B - depth * .5, z1 - .12)), 120 * w, w * .7, (1, .6, .28), sy=depth * .5)

def window(b, col, M, x, z, w, h, trim, cols=2, rows=3, lit=1.0):
    """Upstairs sash window: casing, sill, muntins, glass, curtains, lamplit room."""
    y = -.12; t = .07; b.box(x - w / 2 - .11, x - w / 2, -.02, .05, z - .02, z + h + .02, trim); b.box(x + w / 2, x + w / 2 + .11, -.02, .05, z - .02, z + h + .02, trim); b.box(x - w / 2 - .17, x + w / 2 + .17, -.02, .1, z + h, z + h + .17, trim); b.box(x - w / 2 - .2, x + w / 2 + .2, -.02, .14, z + h + .17, z + h + .215, trim); b.box(x - w / 2 - .17, x + w / 2 + .17, -.12, .16, z - .1, z, trim)
    for q in (x - w / 2, x + w / 2 - .05): b.box(q, q + .05, y - .04, y + .03, z, z + h, trim, .004)
    for q in (z, z + h - .05, z + h / 2 - .025): b.box(x - w / 2, x + w / 2, y - .04, y + .03, q, q + .05, trim, .004)
    for i in range(1, cols): b.box(x - w / 2 + w * i / cols - .011, x - w / 2 + w * i / cols + .011, y - .02, y + .015, z, z + h, trim, 0)
    b.quad([(x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z + h), (x - w / 2, y, z + h)], glass())
    room = plain((.55, .4, .26), .9); b.box(x - w / 2 - .5, x + w / 2 + .5, -1.7, -1.65, z - .3, z + h + .3, room, 0); [b.box(q - .02, q + .02, -1.7, -.3, z - .3, z + h + .3, room, 0) for q in (x - w / 2 - .5, x + w / 2 + .5)]; b.box(x - w / 2 - .5, x + w / 2 + .5, -1.7, -.3, z + h + .3, z + h + .34, room, 0); b.box(x - w / 2 - .5, x + w / 2 + .5, -1.7, -.3, z - .34, z - .3, room, 0)
    cl = R.choice([(.75, .66, .5), (.55, .12, .08), (.7, .7, .66), (.35, .42, .33)]); cm = mat(f'curtain{cl}', lambda N: N.out(N.n('MixShader', i0=.5, i1=N.n('BsdfDiffuse', Color=(*cl, 1)), i2=N.n('BsdfTranslucent', Color=(*cl, 1)))))
    for s in (-1, 1):
        op = R.uniform(.22, .46); V = []; n = 28
        for k in range(n + 1): u = k / n; xx = s * (w / 2 + .06 - u * w * op); yy = -.34 + .03 * math.sin(u * 26); V += [(x + xx * 1.0, yy, z - .2), (x + xx * (1 + .1 * u), yy, z + h + .1)]
        b.mesh(V, [(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1) for k in range(n)], cm)
    if lit: light(col, M @ Vector((x, -.95, z + h + .2)), 42 * lit * w * h, w * .8, (1, R.uniform(.5, .62), R.uniform(.2, .32)), sy=.6)
    snow_slab(col, M @ TRS(x, .03, z), w + .3, .24, .09, .035, x * 7)

def shop(col, y0, w, side, o):
    """A complete storefront. Local frame: x along the street, y out toward the road, z up."""
    M = Matrix.Translation((side * FX, y0 + w / 2, .13)) @ Matrix.Rotation(PI / 2 if side < 0 else -PI / 2, 4, 'Z') @ Matrix.Rotation(PI, 4, 'Z'); b = Build(col, 'shop'); b.M = M; W, T = o['wall'], o['trim']; h = o['h']; hw = w / 2; fh = 3.1; dp = 9
    # shopfront
    door = .55; pier = .34; b.box(-hw, -hw + pier, -.35, .1, 0, fh, T); b.box(hw - pier, hw, -.35, .1, 0, fh, T); b.box(-hw, hw, -.35, .06, fh, fh + .62, T); b.box(-hw, hw, -.3, .22, fh + .62, fh + .72, T); b.box(-hw, hw, -.3, .14, fh - .06, fh + .02, T)
    for x in (-hw, hw - pier): b.box(x - .02, x + pier + .02, .06, .14, 0, .28, T); b.box(x + .07, x + pier - .07, .1, .118, .42, fh - .25, T)
    for s in (-1, 1):
        a, c = sorted((s * (door + .12), s * (hw - pier))); b.box(a, c, -.32, 0, 0, .55, T); n = max(1, round((c - a) / 1.1)); [b.box(a + (c - a) * i / n + .07, a + (c - a) * (i + 1) / n - .07, 0, .018, .1, .45, T) for i in range(n)]; b.box(a, c, -.32, .07, .55, .62, T)
        b.quad([(a, -.12, .62), (c, -.12, .62), (c, -.12, fh - .06), (a, -.12, fh - .06)], glass())
        for i in range(n + 1): x = a + (c - a) * i / n; b.box(x - .03, x + .03, -.17, -.06, .62, fh, T, .006)
        b.box(a, c, -.17, -.06, fh - .68, fh - .62, T, .006); interior(b, col, a, c, .62, fh - .02, 2.6, o['kind'], M); snow_slab(col, M @ TRS((a + c) / 2, -.0, .62), c - a, .16, .07, .035, y0)
        icicles(col, M @ Vector((a, .2, fh + .62)), M @ Vector((c, .2, fh + .62)), 6, .3); light(col, M @ Vector(((a + c) / 2, .75, fh + .35)), 7, .1, WARM, 'POINT')
    D = scanmat('wood_peeling_paint_weathered', o['door'], keep=.12); b.box(-door, door, -.62, -.56, 0, 2.35, D); b.box(-door, door, -.66, -.52, 2.35, 2.42, T); b.box(-door - .12, -door, -.62, 0, 0, fh, T); b.box(door, door + .12, -.62, 0, 0, fh, T); b.box(-door + .14, door - .14, -.565, -.545, .15, .8, D); b.quad([(-door + .16, -.545, 1.0), (door - .16, -.545, 1.0), (door - .16, -.545, 2.2), (-door + .16, -.545, 2.2)], mat('doorglow', lambda N: N.out(principled(N, Base_Color=(.3, .18, .08, 1), Roughness=.1, Emission_Color=(1, .5, .18, 1), Emission_Strength=.9)))); b.box(door - .11, door - .07, -.55, -.48, .95, 1.2, plain((.75, .5, .18), .25, 1)); wreath(col, M @ TRS(0, -.5, 1.62, PI), .24)
    b.quad([(-door, -.55, 2.42), (door, -.55, 2.42), (door, -.55, fh), (-door, -.55, fh)], glow((1, .52, .2), .8)); b.box(-door - .12, door + .12, -.7, -.62, 0, fh + .3, T, 0)
    # sign board
    sb = plain(o['signc'], .35, coat=.4); b.box(-hw + .5, hw - .5, .06, .11, fh + .08, fh + .55, sb); sign_text(col, M @ TRS(0, .125, fh + .315, PI, 1, PI / 2) if False else M @ Matrix.Translation((0, .115, fh + .315)) @ Matrix.Rotation(PI, 4, 'Z') @ Matrix.Rotation(PI / 2, 4, 'X'), o['name'], .33, font=o['font'])
    snow_slab(col, M @ TRS(0, -.02, fh + .72), w - .04, .46, .16, .05, y0 * 3)
    # upper wall with punched windows
    n = max(2, round(w / 2.3)); ww, wh = 1.0, 1.75; zs = [fh + 1.45 + 3.05 * k for k in range(o['fl'])]; xs = [(i + .5 - n / 2) * (w - .5) / n for i in range(n)]; ed = [-hw] + [e for x in xs for e in (x - ww / 2, x + ww / 2)] + [hw]
    for i in range(0, len(ed) - 1, 2): b.box(ed[i], ed[i + 1], -.35, 0, fh + .6, h, W, 0)
    for x in xs:
        zz = [fh + .6] + [e for z in zs for e in (z, z + wh)] + [h]
        for i in range(0, len(zz) - 1, 2): b.box(x - ww / 2, x + ww / 2, -.35, 0, zz[i], zz[i + 1], W, 0)
        for z in zs: window(b, col, M, x, z, ww, wh, T, lit=0 if R.random() < .16 else R.uniform(.5, 1.1))
    b.box(-hw, -hw + .3, -dp, -.35, 0, h, W, 0); b.box(hw - .3, hw, -dp, -.35, 0, h, W, 0); b.box(-hw, hw, -dp, -.3, h - .5, h - .4, plain((.1, .1, .1), .9), 0)
    # cornice
    b.box(-hw, hw, -.35, .1, h - .1, h + .1, T); b.box(-hw - .03, hw + .03, -.35, .34, h + .38, h + .5, T); b.box(-hw - .05, hw + .05, -.35, .42, h + .5, h + .58, T); b.box(-hw, hw, -.35, .06, h + .1, h + .38, T); k = int(w / .32); [b.box(-hw + w * (i + .5) / k - .06, -hw + w * (i + .5) / k + .06, .06, .26, h + .2, h + .38, T, .005) for i in range(k)]
    snow_slab(col, M @ TRS(0, .02, h + .58), w, .86, .3, .06, y0 * 5); icicles(col, M @ Vector((-hw, .38, h + .5)), M @ Vector((hw, .38, h + .5)), 7, .5)
    garland(col, M @ Vector((-hw + .1, .26, fh + .82)), M @ Vector((hw - .1, .26, fh + .82)), .0, 20, .12); bulbs(col, [M @ Vector((-hw + w * i / (w * 6), .44, h + .5 - .03 * (i % 2))) for i in range(int(w * 6))], o['xm'], .02)
    if o['aw']:
        ca, cb = [mat(f'canvas{c}', lambda N, c=c: N.out(N.n('MixShader', i0=.25, i1=principled(N, Base_Color=(*c, 1), Roughness=.85), i2=N.n('BsdfTranslucent', Color=(*c, 1))))) for c in (o['aw'], (.72, .68, .6))]; k = int((w - .8) / .22)
        for i in range(k): u0, u1 = -hw + .4 + (w - .8) * i / k, -hw + .4 + (w - .8) * (i + 1) / k; q = ca if i % 2 else cb; b.quad([(u0, .1, fh + .02), (u1, .1, fh + .02), (u1, 1.15, fh - .55), (u0, 1.15, fh - .55)], q); b.quad([(u0, 1.15, fh - .55), (u1, 1.15, fh - .55), (u1, 1.16, fh - .76), (u0, 1.16, fh - .76)], q)
        snow_slab(col, M @ Matrix.Translation((0, .62, fh - .25)) @ Matrix.Rotation(-math.atan2(.57, 1.05), 4, 'X'), w - .9, 1.0, .13, .06, y0)
    b.finish()

def lamppost(col, x, y, side):
    z = ground_h(x, y); L = lib('street_lamp_01')['street_lamp_01']; put(col, L, TRS(x, y, z - .05, PI / 2)); 
    bulbs(col, [Vector((x, y, z + 3.5))], [(1, .6, .27)], .11); light(col, Vector((x, y, z + 3.45)), 620, .09, (1, .54, .2), 'POINT'); wreath(col, TRS(x, y - .12, z + 2.3), .27); snow_slab(col, TRS(x, y, z + 3.86), .3, .3, .12, .03, y, .0)
    for i in range(1): garland(col, Vector((x, y, z + .5)), Vector((x + .02, y, z + 2.9)), 0, 13, .1)
def overhead(col, y):
    a, m, c = Vector((-FX + .4, y, 6.3)), Vector((0, y, 5.35)), Vector((FX - .4, y, 6.3)); garland(col, a, m, .25, 17, .16); garland(col, m, c, .25, 17, .16)
    st = [Vector((0, y - .05, 4.75)) + Vector((math.cos(t * PI * .4 + PI / 2), 0, math.sin(t * PI * .4 + PI / 2))) * .5 for t in range(5)]; pts = [st[i * 2 % 5].lerp(st[(i * 2 + 2) % 5], k / 12) for i in range(5) for k in range(12)]; bulbs(col, pts, [(1, .7, .35)], .022); light(col, Vector((0, y, 4.7)), 12, .3, (1, .6, .28), 'POINT')

BR = ['red_brick_03', 'brick_wall_10', 'factory_brick', 'mixed_brick_wall']; WD = [(.10, .17, .15), (.30, .055, .035), (.42, .33, .2), (.09, .13, .2), (.33, .19, .09)]; TR = [(.66, .6, .48), (.07, .13, .1), (.55, .5, .42), (.24, .05, .04), (.09, .11, .15)]
NAMES = [('Snowdrift Coffee', 'cafe', 1), ('POWDER & PAGE', 'books', 2), ('Flour & Frost', 'bakery', 1), ('OLD TOWN MERCANTILE', 'gifts', 0), ('The Copper Kettle', 'cafe', 1), ('TIMBERLINE GOODS', 'gifts', 0), ('Hearth & Vine', 'wine', 2), ('BOOKSELLER', 'books', 2), ('Hot Cocoa', 'bakery', 1), ('SADDLE & SPUR', 'gifts', 0), ('The Velvet Elk', 'wine', 1), ('CHOCOLATIER', 'bakery', 2), ('Candle & Pine', 'gifts', 1), ('YULE BROS. TOYS', 'gifts', 0)]
def block(full=True, only=None):
    """Builds the 96 m block into a collection; only=(y0, y1) limits it for quick look tests."""
    col = bpy.data.collections.new('block'); k = 0; ground(col)
    rows = {-1: [9, 7.6, 10, 8, 9.4, 28, 7.6, 8.4, 8], 1: [8, 9.6, 7.4, 10.4, 8.2, 9.4, 7.6, 10, 8.4, 9, 8]}
    for side, ws in rows.items():
        y = 0.; s = P / sum(ws)
        for i, w0 in enumerate(ws):
            w = w0 * s; n, kd, f = NAMES[k % len(NAMES)]; k += 1; R.seed(k * 31)
            if w0 != 28 and (not only or (y + w > only[0] and y < only[1])):
                br = R.random() < .62; fl = R.choice([1, 2, 1]); W = scanmat(BR[k % 4], bump=.9, dist=.02) if br else scanmat('weathered_plank_siding', WD[k % 5], keep=.15, bump=.7); T = scanmat('wood_peeling_paint_weathered', TR[(k * 2) % 5], keep=.08, bump=.25, dist=.004)
                shop(col, y, w - .02, side, dict(wall=W, trim=T, h=3.7 + 3.05 * fl + .35, fl=fl, kind=kd, name=n, font=f, door=R.choice([(.25, .02, .02), (.02, .12, .07), (.03, .07, .15)]), signc=R.choice([(.03, .05, .04), (.12, .015, .015), (.02, .03, .06)]), aw=R.choice([None, (.35, .02, .02), (.02, .16, .08), None]), xm=R.choice([GOLD, GOLD, XM])))
            y += w
    for i in range(6):
        y = 8 + i * 16; R.seed(900 + i)
        if only and not (only[0] < y < only[1]): continue
        for s in (-1, 1): lamppost(col, s * 5.35, y, s)
        overhead(col, y + 8)
    fir = lib('fir_tree_01'); sq = (sum(rows[-1][:5]) + 14) * P / sum(rows[-1])
    if not only or only[0] < sq < only[1]:
        T = put(col, fir['fir_tree_01_c_LOD1'], TRS(-17, sq, 0)); R.seed(5); pts = []
        for i in range(1500): t = R.random() ** 1.5; a = R.random() * 6.28; r = 3.0 * (1 - t) ** .8 + .1; pts.append(Vector((-17 + math.cos(a) * r, sq + math.sin(a) * r, .9 + 13.3 * t)))
        bulbs(col, pts, [(1, .62, .25)] * 4 + XM, .035); [light(col, Vector((-17 + math.cos(a) * 3.4, sq + math.sin(a) * 3.4, z)), 40, .5, (1, .58, .25), 'POINT') for a, z in ((0, 1.5), (1.6, 3), (-1.6, 3), (.4, 6), (-.5, 9))]
    MERGE.flush(col); snowify(['fir_tree_01_twig', 'fir_tree_01_bark', 'fir_tree_01_dead_branches']); return col
def snowify(names, amount=.35):
    """Settles snow on the up-facing side of imported foliage."""
    for m in bpy.data.materials:
        if any(m.name.startswith(n) for n in names) and not m.get('snowed'):
            nt = m.node_tree; N = Net(nt); o = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output][0]; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if not b: continue
            g = N.n('NewGeometry'); z = N.m('ABSOLUTE', N.n('SeparateXYZ', Vector=g.outputs['True Normal']).outputs[2]); f = N.m('MULTIPLY', N.step(N.m('ADD', z, N.m('MULTIPLY', N.m('SUBTRACT', N.noise(1.7, 4, .6, g.outputs['Position']), .5), 1.5)), amount + .25, amount + .55), .82); c = b.inputs['Base Color']; src = c.links[0].from_socket if c.links else tuple(c.default_value); nt.links.new(N.mix(f, src, (.84, .89, .97, 1)), c); m['snowed'] = 1
from village import Net
