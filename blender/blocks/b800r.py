"""800 block of Lincoln Avenue, odd (southwest) side, from the 8th Street corner to the 9th Street corner."""
from facade import *
from blocks.b800l import F, stock, bond
def STONE():
    """Rock-faced dressed sandstone: pitched, pitted faces, each block its own tone."""
    def f(N):
        g = N.n('NewGeometry'); P = g.outputs['Position']; c, r, n = scan(N, 'white_stucco', .7, .5, .01); big = N.n('Bump', Strength=.9, Distance=.05, Height=N.noise(7, 5, .62, P), Normal=n); t = N.n('MapRange', i0=g.outputs['Random Per Island'], i1=0, i2=1, i3=.72, i4=1.12).outputs[0]
        v = N.m('MULTIPLY', t, N.n('MapRange', i0=N.noise(5, 5, .65, P), i1=.3, i2=.7, i3=.72, i4=1.15).outputs[0]); k = N.n('CombineColor', i0=v, i1=v, i2=v); N.out(principled(N, Base_Color=N.mix(1., (.57, .455, .275, 1), k.outputs[0], 'MULTIPLY'), Roughness=.85, Normal=big.outputs[0]))
    return mat('dressed_sandstone', f)
ROCK = lambda: scanmat('sandstone_blocks_05', (.68, .55, .33), scale=2.1, bump=1., dist=.08, keep=.35)     # 12 x 20 inch quarry-faced courses
RUBBLE = lambda: scanmat('sandstone_blocks_05', (.68, .53, .34), scale=1.0, bump=1., dist=.05, keep=.4)
CHIEF = lambda: scanmat('factory_brick', (.34, .24, .13), bump=.9, dist=.01, keep=.3)
def ROMAN():
    """Long thin mottled roman brick, tan through chocolate, laid on street-facing walls only."""
    def f(N):
        P = N.n('SeparateXYZ', Vector=N.n('NewGeometry').outputs['Position']); v = N.n('CombineXYZ', X=P.outputs[1], Y=P.outputs[2]).outputs[0]; b = N.n('TexBrick', {'offset': .5}, Vector=v, Color1=(.45, .25, .125, 1), Color2=(.20, .075, .04, 1), Mortar=(.36, .28, .20, 1), Scale=1.)
        for k, q in (('Brick Width', .30), ('Row Height', .068), ('Mortar Size', .005), ('Mortar Smooth', .3), ('Bias', -.15)): b.inputs[k].default_value = q
        N.out(principled(N, Base_Color=N.mix(N.m('MULTIPLY', N.noise(9, 5, .65), .35), b.outputs[0], (.30, .17, .10, 1)), Roughness=.85, Normal=N.n('Bump', Strength=.8, Distance=.006, Height=N.m('SUBTRACT', N.m('MULTIPLY', N.noise(60, 3), .3), b.outputs[1])).outputs[0]))
    return mat('roman_brick', f)
ORBLOND = lambda: scanmat('yellow_brick', (.76, .50, .25), scale=1.95, bump=.8, dist=.01, keep=.3)
stucco = lambda c, b=.6: scanmat('white_stucco', c, bump=b, dist=.006, keep=.08)
DARK = (.035, .04, .035)

def WORN():
    """Century-old soft red brick with ghosts of old whitewash."""
    def f(N):
        c, rg, n = scan(N, 'brick_wall_006', 2.75, .9, .012); P = N.n('NewGeometry').outputs['Position']; v = N.n('MapRange', i0=N.n('RGBToBW', Color=c).outputs[0], i1=.05, i2=.6, i3=.5, i4=1.3).outputs[0]; k = N.n('CombineColor', i0=v, i1=v, i2=v)
        base = N.mix(N.step(N.noise(2.3, 6, .7, P), .46, .72), (.40, .145, .075, 1), (.50, .33, .24, 1)); N.out(principled(N, Base_Color=N.mix(.3, N.mix(1., base, k.outputs[0], 'MULTIPLY'), c), Roughness=.9, Normal=n))
    return mat('worn_brick', f)

class G(F):
    """F plus what this block needs: corner walls, shallow display windows, signs on curves and blades."""
    @classmethod
    def corner(c, f, end, x0, x1, name):
        """Side facade on a cross street. end=+1: wall at the larger-s end, -1: smaller-s end. x0..x1 are metres behind the front."""
        g = c.__new__(c); g.w = x1 - x0; g.col, g.side, g.seed = f.col, 1, f.seed + 3; o = f.M.to_translation(); mid = Vector((o.x + (x0 + x1) / 2, o.y + end * f.w / 2, o.z)); g.M = Matrix.Translation(mid) @ Matrix.Rotation(0 if end > 0 else PI, 4, 'Z'); g.b = Build(f.col, name); g.b.M = g.M; return g
    def loc(s, u, y, z, th=0): return s.T(u, y, z) @ Matrix.Rotation(th, 4, 'Z')
    def pane(s, u0, u1, z0, z1, fr, y=-.17, split=(), cols=1, depth=1.2, lit=1., kind=None, fw=.07, kick=0, room=(.58, .42, .27), sill=None, transom=0):
        """Window or glazed door in a punched opening with a shallow lit space behind it."""
        fm = Mt(fr); [s.box(a, b, y - .06, y + .05, z0, z1, fm, .006) for a, b in ((u0, u0 + fw), (u1 - fw, u1))]; [s.box(u0, u1, y - .06, y + .05, a, b, fm, .006) for a, b in ((z0, z0 + fw), (z1 - fw, z1))]
        for q in split: s.box(u0, u1, y - .05, y + .055, q - fw * .4, q + fw * .4, fm, .005)
        for i in range(1, cols): x = u0 + (u1 - u0) * i / cols; s.box(x - .025, x + .025, y - .04, y + .03, z0, z1, fm, .004)
        if transom: s.box(u0, u1, y - .06, y + .055, transom - .05, transom + .05, fm); s.box((u0 + u1) / 2 - .02, (u0 + u1) / 2 + .02, y - .04, y + .03, transom, z1, fm, .004); zz = (transom + z1) / 2; s.box(u0, u1, y - .04, y + .03, zz - .02, zz + .02, fm, .004)
        if kick: s.box(u0, u1, y - .04, y + .02, z0, z0 + kick, fm); s.box(u1 - .2, u1 - .16, y, y + .09, z0 + .95, z0 + 1.25, plain((.7, .5, .2), .25, 1))
        s.b.quad([(s.X(u0), y, z0 + kick), (s.X(u1), y, z0 + kick), (s.X(u1), y, z1), (s.X(u0), y, z1)], glass())
        if not depth: return
        m = plain(room, .85); d = y - depth; e = .1
        s.box(u0 - e, u1 + e, d - .04, d, z0 - .05, z1 + e, m, 0); s.box(u0 - e, u0 - e + .03, d, y - .1, z0 - .05, z1 + e, m, 0); s.box(u1 + e - .03, u1 + e, d, y - .1, z0 - .05, z1 + e, m, 0); s.box(u0 - e, u1 + e, d, y - .1, z1 + e, z1 + e + .03, m, 0); s.box(u0 - e, u1 + e, d, y - .1, z0 - .08, z0 - .05, 'log', 0); w, c, h = u1 - u0, (u0 + u1) / 2, z1 - z0
        if kind == 'blind': s.box(u0, u1, y - .14, y - .12, z1 - h * R.choice([.18, .3, .5]), z1, canvas((.72, .62, .46)), 0)
        if kind == 'pic': a = w * .6; s.box(c - a / 2 - .06, c + a / 2 + .06, d + .02, d + .06, z0 + h * .3 - .06, z0 + h * .3 + a * .8 + .06, plain((.3, .19, .07), .35, .4)); s.box(c - a / 2, c + a / 2, d + .05, d + .07, z0 + h * .3, z0 + h * .3 + a * .8, s.art()); 
        if kind == 'tree':
            t = lib('fir_sapling')['fir_sapling_c']; bb = [Vector(q) for q in t.bound_box]; k = min(1.3, h * .55 / max(.1, max(q.z for q in bb))); put(s.col, t, s.M @ TRS(s.X(c), y - .55, z0 - .05, 1, k)); bulbs(s.col, [s.P(c + R.gauss(0, .11), y - .55 + R.gauss(0, .11), z0 + R.uniform(.08, h * .5)) for _ in range(26)], GOLD, .009)
            for i in (-1, 1): a = R.uniform(.1, .17); s.box(c + i * w * .33 - a, c + i * w * .33 + a, y - .5 - a, y - .5 + a, z0 - .05, z0 + a * 1.6, plain(R.choice([(.45, .02, .02), (.03, .16, .07), (.6, .45, .15)]), .35))
        if kind == 'shelf':
            for k in range(3):
                zz = z0 + .3 + k * .55; s.box(u0, u1, d, d + .3, zz - .03, zz, 'log')
                for i in range(int(w / .2)): s.box(u0 + .05 + i * .2, u0 + .19 + i * .2, d + .06, d + .24, zz, zz + R.uniform(.12, .34), plain(R.choice([(.75, .05, .08), (.9, .55, .08), (.12, .4, .6), (.85, .8, .7), (.15, .42, .2)]), .25, coat=.5), .015)
        if lit: light(s.col, s.P(c, y - depth * .45, z1 + .04), 17 * lit * w * max(1, h * .6), w * .7, (1, .63, .33), sy=depth * .5)
        if sill: s.box(u0 - .1, u1 + .1, -.2, .1, z0 - .17, z0, sill, .015); snow_slab(s.col, s.T(c, -.02, z0), w + .1, .2, .08, .05, s.seed + u0)
    def art(s):
        k = R.randrange(4); a, b, c = [((.10, .16, .24), (.75, .52, .33), 2.1), ((.16, .12, .08), (.66, .33, .12), 3.), ((.05, .12, .10), (.62, .66, .60), 1.6), ((.20, .06, .05), (.80, .66, .42), 2.6)][k]
        return mat(f'art{k}', lambda N: N.out(principled(N, Base_Color=N.mix(N.step(N.noise(c, 6, .62), .42, .6), (*a, 1), (*b, 1)), Roughness=.55)))
    def warp(s, t, size, font, color, g, em=0., ext=.01):
        """Lettering bent onto a surface: g(right, up, out) gives (u, y, z)."""
        o = s.text(0, 0, t, size, font, color, em=em, ext=ext); me = bpy.data.meshes.new_from_object(o); m = o.data.materials[0]; bpy.data.objects.remove(o)
        for v in me.vertices: v.co = s.P(*g(*v.co))
        me.materials.clear(); me.materials.append(m); s.col.objects.link(bpy.data.objects.new('t', me))
    def strip(s, m, top, bot, y0, y1, bv=.008):
        """Flat moulding between two outlines with the same number of points."""
        m = Mt(m)
        for a, b, c, d in zip(bot, bot[1:], top[1:], top): s.b.mesh([(s.X(u), yy, z) for yy in (y1, y0) for u, z in (a, b, c, d)], [(1, 0, 3, 2), (4, 5, 6, 7), (2, 3, 7, 6), (0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7)], m, 0)
    def ribbon(s, m, path, z0, z1, off=0, cap=False):
        """Vertical skin along a plan path [(u, y), ...]."""
        m = Mt(m); s.b.mesh([(s.X(u), y + off, z) for u, y in path for z in (z0, z1)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(path) - 1)], m)
        if cap: s.b.mesh([(s.X(u), y + off, z0) for u, y in path], [tuple(range(len(path)))], m)
    def blade(s, u, z, wd, h, color, lines, edge=(.7, .55, .3), shape='rect', y0=.22, tc=(.95, .88, .7), em=.0, arm=True):
        """Sign hung square to the wall. lines: (text, size, dz, font)."""
        iron = plain((.03, .03, .03), .4, .7); b = Build(s.col, 'blade'); b.M = s.loc(u, y0 + wd / 2, z, PI / 2)
        o = [(math.cos(a * PI / 16) * wd / 2, math.sin(a * PI / 16) * h / 2) for a in range(32)] if shape == 'oval' else [(-wd / 2, -h / 2), (wd / 2, -h / 2), (wd / 2, h / 2), (-wd / 2, h / 2)] if shape == 'rect' else [(-wd / 2, -h / 2), (wd / 2, -h / 2), *[(math.cos(a * PI / 12) * wd / 2, h / 2 - wd / 2 + math.sin(a * PI / 12) * wd / 2) for a in range(13)]]
        for k, t, m in ((1, .035, plain(edge, .4)), (.9, .045, plain(color, .4, coat=.3))): n = len(o); b.mesh([(p * k, q, r * (1 - (1 - k) * wd / h)) for q in (-t, t) for p, r in o], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], m)
        b.finish()
        if arm: s.box(u - .015, u + .015, 0, y0 + wd, z + h / 2 + .06, z + h / 2 + .09, iron); [s.box(u - .008, u + .008, yy - .008, yy + .008, z + h / 2 - .03, z + h / 2 + .06, iron) for yy in (y0 + .1, y0 + wd - .1)]; s.box(u - .05, u + .05, 0, .02, z + h / 2 - .02, z + h / 2 + .17, iron)
        for th in (PI / 2, -PI / 2):
            for t, size, dz, font in lines: o = s.text(0, 0, t, size, font, tc, em=em, ext=.004); o.matrix_world = s.loc(u + (.048 if th > 0 else -.048), y0 + wd / 2, z + dz, th) @ Matrix.Rotation(PI / 2, 4, 'X')
    def bow(s, u, z, w, h, lines, base, edge, sag=.22, y=.06, shade=None):
        """Curved ribbon signboard with bent lettering; lines: (text, size, dz, font, colour)."""
        r = (w * w / 4 + sag * sag) / (2 * sag); at = lambda x, v: (u + (r + v) * math.sin(x / r), z - r + (r + v) * math.cos(x / r)); n = 18
        for k, yy, m in ((.12, y - .025, shade), (.055, y - .012, edge), (0, y, base)):
            if m: X = [(-w / 2 - k) + (w + 2 * k) * i / n for i in range(n + 1)]; s.strip(plain(m, .4, coat=.3), [at(x, h / 2 + k) for x in X], [at(x, -h / 2 - k) for x in X], y - .1, yy)
        for t, size, dz, font, c in lines: s.warp(t, size, font, c, lambda a, b, e, dz=dz: (at(a, dz + b)[0], y + .006 + e, at(a, dz + b)[1]), em=.25)
    def roof(s, u0, u1, d0, d1, h): s.box(u0, u1, -d1, -d0, h - .62, h - .5, plain((.1, .1, .1), .9), 0); snow_slab(s.col, s.T((u0 + u1) / 2, -(d0 + d1) / 2, h - .5), u1 - u0 - .1, d1 - d0 - .1, .42, .3, s.seed, 0)
    def shell(s, h, dep, m='concrete'):
        """Side and back walls with the roof deck held inside them, so no two faces share a plane."""
        s.box(0, .25, -dep, -.29, 0, h, m, 0); s.box(s.w - .25, s.w, -dep, -.29, 0, h, m, 0); s.box(0, s.w, -dep - .2, -dep, 0, h, m, 0); s.roof(.25, s.w - .25, .3, dep, h)
    def rosettes(s, us, z, c=(.05, .03, .03), y=.06):
        m = plain(c, .45, .5)
        for u in us:
            for dz in (-.085, .085): V = [(s.X(u) + math.cos(a * PI / 6) * r, yy, z + dz + math.sin(a * PI / 6) * r) for r, yy in ((.065, y), (.06, y + .03), (.02, y + .045)) for a in range(12)]; s.b.mesh(V, [(k * 12 + a, k * 12 + (a + 1) % 12, k * 12 + 12 + (a + 1) % 12, k * 12 + 12 + a) for k in range(2) for a in range(12)] + [tuple(range(24, 36))], m)
    def stones(s, a, b, zs, rise, wd=.4, proud=.05, n=11, y=0, gap=.05):
        p = s.arc(a, b, zs, rise, n); m = STONE(); L = lambda q, w, e, k: (q[0] + w * math.sin(q[2]) + e * (k[0] - q[0]), q[1] + w * math.cos(q[2]) + e * (k[1] - q[1]))
        for i, (q, k) in enumerate(zip(p, p[1:])):
            wo = wd * R.uniform(.94, 1.05); o = proud * R.uniform(.7, 1.35); c = [L(q, 0, gap, k), L(k, 0, gap, q), L(k, wo, gap * .8, q), L(q, wo, gap * .8, k)]; s.b.mesh([(s.X(u), yy, z) for yy in (y + o, y - .1) for u, z in c], [(1, 0, 3, 2), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, .02)
    def course(s, u0, u1, z0, z1, y0, y1, L=.7):
        """Run of separate blocks: belts, copings, sills."""
        n = max(1, round((u1 - u0) / L)); c = sorted([u0, u1] + [u0 + (u1 - u0) * (i + R.uniform(-.16, .16)) / n for i in range(1, n)]); [s.dressed(p + .004, q - .004, z0, z1, y0, y1 + R.uniform(-.012, .012)) for p, q in zip(c, c[1:])]
    def dressed(s, u0, u1, z0, z1, y0, y1, bv=.02): s.box(u0, u1, y0, y1, z0, z1, STONE(), bv)

def b807(col, z):
    """807 Lincoln, First National Bank / Rehder Building (1905), Steamboat Art Museum: rock-faced sandstone below, red brick and quoins above."""
    f = G(col, 1, 571.0, 585.6, 15.8, z, '807'); BK = bond('press', (.36, .135, .068), (.50, .205, .105), (.31, .17, .105), .6); w, g1, h, D, B = f.w, 4.62, 8.65, 43.3, 12.4; gw = [(c - .87, c + .87) for c in (1.85, 4.55, 10.05, 12.75)]; up = (1.6, 3.4, 6.25, 8.35, 11.2, 13.0); fr = (.045, .05, .04)
    f.wall(ROCK(), 0, w, 0, g1, [(a, b, .74, 3.68, .36) for a, b in gw] + [(6.12, 8.48, 0, 3.48, 1.18)], t=.4)
    for a, b in gw: f.stones(a, b, 3.32, .36, .4, .05, 9); f.dressed(a - .12, b + .12, .56, .74, -.3, .09); snow_slab(col, f.T((a + b) / 2, -.02, .74), b - a, .2, .07, .05, a); f.store(a, b, 3.68, [1], fr, fr, 'gallery', bz=.74, tz=1.05, mull=3, y=-.2)
    f.stones(6.12, 8.48, 2.3, 1.18, .5, .06, 17); [f.dressed(a, b, 1.98, 2.3, -.4, .1) for a, b in ((5.62, 6.14), (8.46, 8.98))]; f.dressed(5.95, 8.65, 4.12, 4.52, -.1, .05); f.text(7.3, 4.32, "FIRST NAT'L BANK", .27, 'old', (.13, .09, .055), y=.066, ext=.014)
    # vaulted porch with three doors
    f.box(6.0, 8.6, -2.1, -.4, -.1, .02, 'concrete', 0); f.box(6.0, 8.6, -2.1, -.4, 3.5, 3.56, plain((.62, .52, .38), .5), 0); [f.box(a, b, -2.1, -.4, 0, 3.5, RUBBLE(), 0) for a, b in ((5.9, 6.05), (8.55, 8.7))]; f.wall((.13, .06, .03), 6.0, 8.6, 0, 3.5, [(6.15, 7.2, 0, 2.95), (7.4, 8.45, 0, 2.95)], y=-2.0, t=.1); [f.pane(a, a + 1.05, .02, 2.95, (.24, .11, .045), y=-2.05, split=(2.25,), kick=.75, depth=1.0) for a in (6.15, 7.4)]; light(col, f.P(7.3, -1.1, 3.4), 24, .5, (1, .66, .36))
    for q in (6.68, 7.92): street.wreath(col, f.M @ TRS(f.X(q), -1.95, 1.62, PI), .2)
    f.course(-.06, w, g1, g1 + .18, -.4, .08, 1.1); snow_slab(col, f.T(w / 2, .0, g1 + .18), w, .13, .07, .05, 3)
    f.wall(BK, 0, w, g1 + .18, h, [(u - .44, u + .44, 4.9, 6.95) for u in up], t=.4)
    for u in up: f.pane(u - .44, u + .44, 4.9, 6.95, fr, split=(5.95,), kind='blind', lit=R.choice([0, .5, .8, 1])); f.dressed(u - .58, u + .58, 6.95, 7.36, -.2, .06); snow_slab(col, f.T(u, .02, 4.9), .86, .2, .07, .05, u)
    g = G.corner(f, 1, .4, D, '807s'); W = g.w; U = lambda x: W + .4 - x    # x = metres back from Lincoln
    sh = [(1.0, 2.3), (3.45, 4.75), (5.85, 7.1), (8.25, 9.5)]; lo = [(12.9, 13.85), (15.0, 15.95)]; tail = [(26.1 + 2.6 * i, 26.95 + 2.6 * i) for i in range(6)]; H = lambda q, a, b: (U(q[1]), U(q[0]), a, b); su = (1.85, 4.5, 7.4, 10.3)
    g.wall(ROCK(), U(B), W, 0, g1, [H(q, .74, 3.6) for q in sh] + [H((10.2, 11.2), 0, 3.0)], t=.4); g.wall(RUBBLE(), 0, U(B), 0, 4.55, [H(q, .9, 3.05) for q in lo + tail] + [H((17.0, 19.5), .85, 3.1), H((22.3, 24.3), 0, 3.1)], t=.4)
    for q in sh: g.pane(U(q[1]), U(q[0]), .74, 3.6, fr, split=(2.65,), kind=R.choice(['pic', 'tree']), depth=.9, sill=STONE(), room=(.62, .55, .44)); g.dressed(U(q[1]) - .15, U(q[0]) + .15, 3.6, 3.95, -.2, .05)
    g.pane(U(11.2), U(10.2), .02, 3.0, (.2, .09, .035), split=(2.3,), kick=1.2); g.dressed(U(11.4), U(10.0), 3.0, 3.32, -.2, .05)
    for q in lo + tail: g.pane(U(q[1]), U(q[0]), .9, 3.05, fr, split=(2.4,), kind='blind' if q in tail else 'pic', depth=.9, sill=STONE()); g.dressed(U(q[1]) - .12, U(q[0]) + .12, 3.05, 3.33, -.2, .04)
    g.pane(U(19.5), U(17.0), .85, 3.1, (.05, .10, .07), cols=2, split=(2.55,), kind='tree', sill=STONE()); g.box(U(19.65), U(16.85), -.2, .1, 3.1, 3.36, (.035, .035, .035)); g.box(U(24.45), U(22.15), -.2, .1, 3.1, 3.36, (.035, .035, .035)); g.box(U(24.3), U(23.75), -.2, -.1, 0, 3.1, (.05, .11, .08)); g.box(U(22.85), U(22.3), -.2, -.1, 0, 3.1, (.05, .11, .08)); g.pane(U(23.75), U(22.85), .02, 3.1, (.28, .13, .05), split=(2.3,), kick=.8)
    g.cope(STONE(), [(0, 4.55), (U(B), 4.55)], .12); g.course(U(B), W - .1, g1, g1 + .18, -.4, .08, 1.1); g.wall(BK, U(B), W, g1 + .18, h, [(U(u) - .44, U(u) + .44, 4.9, 6.95) for u in su])
    for u in su: g.pane(U(u) - .44, U(u) + .44, 4.9, 6.95, fr, split=(5.95,), kind='blind', lit=R.choice([0, .5, 1]), depth=.8); g.dressed(U(u) - .58, U(u) + .58, 6.95, 7.36, -.2, .06)
    # quoins wrap the corner; corbelled string courses; stone cap
    zq, i = g1 + .18, 0
    while zq < h - .05: L, S = (.52, .34)[::1 if i % 2 else -1]; f.dressed(-.05, L, zq, zq + .285, -S, .05); f.dressed(w - (.52 if i % 2 else .34), w + .014, zq, zq + .285, -.27, .05); zq += .3; i += 1
    for t, a, b in ((f, .5, w - .5), (g, U(B), W - .2)):
        for zz in (7.68, 8.22): [t.box(a, b, -.1, .025 + .022 * k, zz + k * .1, zz + .055 + k * .1, BK, .004) for k in range(3)]
    f.course(-.1, w + .02, h, h + .2, -.42, .12, .8); g.course(U(B), W - .1, h, h + .2, -.42, .12, .8); snow_slab(col, f.T(w / 2, -.15, h + .2), w, .52, .2, .06, 5); snow_slab(col, g.T((U(B) + W) / 2, -.15, h + .2), W - U(B) - .2, .52, .2, .06, 6)
    f.box(w - .25, w, -B, -.3, 0, h, BK, 0); f.box(w - .25, w, -D, -B, 0, 4.55, RUBBLE(), 0); f.box(0.02, w, -B - .02, -B + .25, 4.0, h, BK, 0); f.box(0.02, w - .02, -D, -D + .3, 0, 4.55, RUBBLE(), 0); f.roof(.3, w - .25, .3, B - .25, h); f.roof(.3, w - .25, B, D - .3, 4.55)
    f.blade(3.2, 3.45, .62, 1.45, (.30, .02, .02), [('S', .32, .36, 'old'), ('A', .32, .02, 'old'), ('M', .32, -.32, 'old'), ('STEAMBOAT', .085, .6, 'old'), ('ART MUSEUM', .085, -.6, 'old')], edge=(.62, .48, .26)); g.blade(U(21.3), 3.2, .6, 1.25, (.30, .02, .02), [('S', .28, .3, 'old'), ('A', .28, 0, 'old'), ('M', .28, -.3, 'old')], edge=(.62, .48, .26))
    # corner drum clock on an iron bracket
    c = Build(col, 'clock'); c.M = f.loc(.0, .0, 3.95, -PI / 4); ik = plain((.03, .03, .03), .35, .6); cir = lambda r, y, n=32: [(math.cos(a * 2 * PI / n) * r, y, math.sin(a * 2 * PI / n) * r) for a in range(n)]
    for y0, y1, r in ((-.72, -.42, .44), (-.75, -.39, .41)): n = 32; c.mesh(cir(r, y0) + cir(r, y1), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], ik)
    c.mesh(cir(.44, -.72) + cir(.38, -.75), [(i, (i + 1) % 32, 32 + (i + 1) % 32, 32 + i) for i in range(32)], ik); c.mesh(cir(.40, -.725), [tuple(range(32))], glow((1, .9, .7), 1.1)); c.mesh(cir(.42, -.41), [tuple(range(32))[::-1]], ik); c.box(-.035, .035, -.45, .15, -.62, -.55, ik); c.box(-.03, .03, -.6, -.54, -.6, -.4, ik); c.box(-.09, .09, -.05, .1, -.85, -.35, ik)
    for i in range(12): a = i * PI / 6; c.box(math.sin(a) * .33 - .012, math.sin(a) * .33 + .012, -.735, -.727, math.cos(a) * .33 - .03, math.cos(a) * .33 + .03, ik, 0)
    for a, L, t in ((2 * PI * 5.25 / 12, .2, .02), (2 * PI * 3 / 12, .29, .014)): d, n = Vector((math.sin(a), 0, math.cos(a))), Vector((math.cos(a), 0, -math.sin(a))); c.mesh([tuple(Vector((0, -.742, 0)) + q) for q in (n * t - d * .05, d * L + n * t * .4, d * L - n * t * .4, -n * t - d * .05)], [(0, 1, 2, 3)], ik)
    c.finish(); f.outline([(0, h + .02), (w, h + .02)], step=.24, y=.15); g.outline([(U(B), h + .02), (W + .4, h + .02)], step=.24, y=.15); f.done(); g.done()

def ziggurat(f, u, z0, z1, w, m, y0, y1):
    """Stepped deco panel, tall middle and shorter shoulders."""
    H = z1 - z0; [f.box(u - w * k / 2, u + w * k / 2, y0, y1 + j * .002, z0 + H * a, z1 - H * a, m, .003) for j, (k, a) in enumerate(((1, .14), (.72, .07), (.44, 0)))]
def b813(col, z):
    """813 Lincoln, Chief Theater (1926): brown brick, stepped gable, rounded marquee over a big double-ringed arch."""
    f = G(col, 1, 554.7, 571.0, 15.9, z, '813'); w, c, h = f.w, f.w / 2, 5.5; bk = CHIEF(); st = STONE(); grn, blk, wht = (.03, .13, .09), (.045, .045, .045), (.74, .72, .66); dk = (.05, .04, .035)
    f.box(w - .25, w, -43.3, -.3, 0, h, bk, 0); f.box(0, .25, -43.3, -.3, 0, h, bk, 0); f.box(0, w, -43.3, -43., 0, h, bk, 0); f.roof(.25, w - .25, .3, 43, h)
    lw, rw = (c - 5.39, c - 3.5), (c + 3.4, c + 5.5); dl, dr = (.55, 1.55), (w - 1.75, w - .75)
    f.wall(bk, 0, c - 2.17, 0, h, [(*lw, .72, 2.42), (*dl, 0, 2.55)]); f.wall(bk, c + 2.17, w, 0, h, [(*rw, .72, 2.42), (*dr, 0, 2.55)]); f.wall(bk, c - 2.17, c + 2.17, 3.45, h)
    f.wall(bk, c - 3.48, c + 3.48, h, 6.55); f.prof(bk, [(c - 1.66, 6.6), (c, 7.55), (c + 1.66, 6.6)], 6.55)
    for a, b in ((c - 3.48, c - 2.95), (c + 2.95, c + 3.48)): f.box(a, b, -.1, .05, 5.0, 6.55, bk, .004)
    for a, b in ((c - 2.2, c - 1.64), (c + 1.64, c + 2.2)): f.box(a, b, -.32, .06, 5.0, 6.9, bk, .004); f.dressed(a - .04, b + .04, 6.9, 7.0, -.36, .1); snow_slab(col, f.T((a + b) / 2, -.13, 7.0), .6, .44, .14, .05, a)
    for a, b in ((0, .42), (w - .42, w)): f.box(a, b, -.32, .06, 0, h + .25, bk, .004); f.dressed(a, b, h + .25, h + .36, -.36, .1); snow_slab(col, f.T((a + b) / 2, -.13, h + .36), .42, .42, .13, .05, a)
    f.cope(st, [(.42, h), (c - 3.48, h)], .12); f.cope(st, [(c + 3.48, h), (w - .42, h)], .12); f.cope(st, [(c - 3.52, 6.55), (c - 2.2, 6.55)], .12); f.cope(st, [(c + 2.2, 6.55), (c + 3.52, 6.55)], .12); f.cope(st, [(c - 1.64, 6.6), (c - .2, 7.44)], .12); f.cope(st, [(c + .2, 7.44), (c + 1.64, 6.6)], .12)
    f.strip(st, [(c - .24, 7.76), (c + .24, 7.76)], [(c - .17, 7.32), (c + .17, 7.32)], -.36, .1); snow_slab(col, f.T(c, -.13, 7.76), .46, .42, .12, .05, 1)
    f.dressed(c - 1.6, c + 1.6, 5.86, 6.5, -.1, .06, .012); f.text(c, 6.18, 'CHIEF THEATER', .50, 'sans', (.17, .11, .06), y=.066, ext=.035)
    for a, b in ((.42, c - 3.0), (c + 3.0, w - .42)): f.dent(bk, a, b, 4.55, 4.76, out=.022, step=.078, fill=.82); f.box(a, b, -.05, .03, 4.5, 4.54, bk, 0)
    for a, b in ((0, dl[0]), (dl[1], c - 2.17), (c + 2.17, dr[0]), (dr[1], w)): f.dent(bk, a, b, .0, .24, out=.03, step=.078, fill=.82); f.box(a, b, -.05, .04, .24, .3, bk, .004)
    for (a, b), kd in ((lw, 'gifts'), (rw, 'clothes')): f.dressed(a - .06, b + .06, .55, .72, -.25, .1); snow_slab(col, f.T((a + b) / 2, -.02, .72), b - a, .2, .07, .05, a); f.store(a, b, 2.42, [1], dk, dk, kd, bz=.72, tz=0, mull=3, y=-.2)
    for a, b in (dl, dr): f.pane(a, b, .02, 2.55, (.2, .1, .04), split=(2.15,), kick=.5, kind='shelf', depth=1.6); f.dressed(a - .08, b + .08, 2.55, 2.75, -.2, .05)
    # recessed stucco panel with the double-ringed arch, brick piers and imposts
    brown = stucco((.12, .075, .045)); f.wall(brown, c - 2.17, c + 2.17, 0, 3.6, [(c - 1.74, c + 1.74, 0, 3.0, 1.74)], y=-.1, t=.25)
    for r, wd, pr in ((1.76, .12, .08), (1.96, .12, .1)): f.ring(st, c - r, c + r, 1.26, r, wd, pr, 13, y=-.1, bv=.006)
    for q in (-1, 1): a, b = sorted((c + q * 1.66, c + q * 2.2)); f.box(a, b, -.5, .07, 0, .98, bk, .006); a, b = sorted((c + q * 1.7, c + q * 2.12)); f.dressed(a, b, .98, 1.27, -.36, .04)
    y = -1.45; oak = scanmat('wood_table_001', (.50, .27, .10), keep=.4); f.box(c - 1.9, c + 1.9, -1.5, -.3, -.1, .02, 'concrete', 0); f.box(c - 1.9, c + 1.9, -1.5, -.3, 3.05, 3.1, brown, 0); [f.box(a, b, -1.5, -.34, 0, 3.05, bk, 0) for a, b in ((c - 2.0, c - 1.76), (c + 1.76, c + 2.0))]
    f.box(c - 1.8, c + 1.8, y - .2, y - .06, 0, 3.05, oak, 0); nite = plain((.012, .011, .01), .12, coat=.8); amber = mat('lobbyglass', lambda N: N.out(principled(N, Base_Color=(.02, .012, .006, 1), Roughness=.12, Coat_Weight=.6, Emission_Color=(1, .50, .17, 1), Emission_Strength=N.n('MapRange', i0=N.noise(2.2, 3, .6), i1=.35, i2=.65, i3=.08, i4=.6).outputs[0]))); steel = plain((.45, .43, .40), .35, .8)
    for q in (-1, 1):
        f.box(*sorted((c + q * .02, c + q * .88)), y - .06, y, .03, 2.18, oak); f.box(*sorted((c + q * .95, c + q * 1.6)), y - .06, y - .01, .03, 2.18, oak); ziggurat(f, c + q * .45, .3, 2.0, .56, amber, y - .01, y + .006); ziggurat(f, c + q * 1.27, .3, 2.0, .3, amber, y - .02, y - .004); f.box(*sorted((c + q * .02, c + q * .88)), y, y + .012, .03, .24, steel)
        [f.box(c + q * .45 - .2 * k, c + q * .45 + .2 * k, y + .006, y + .016, 1.0 + d, 1.02 + d, nite, 0) for k, d in ((1, 0), (1.3, .12), (1.3, .24), (1, .36))]; [f.box(c + q * 1.27 - .012 + d, c + q * 1.27 + .012 + d, y, y + .008, .5, 1.8, nite, 0) for d in (-.06, .06)]; f.box(c + q * .1 - .02, c + q * .1 + .02, y, y + .09, .85, 1.3, plain((.7, .5, .2), .25, 1))
        d = c + q * 2.66; f.box(d - .23, d + .23, -.02, .07, 1.0, 2.55, grn); f.box(d - .14, d + .14, -.02, .09, 2.55, 2.64, grn); f.box(d - .17, d + .17, .06, .085, 1.12, 2.42, plain((.32, .31, .28), .6)); [f.box(d + e - .012, d + e + .012, .08, .1, 1.25 + abs(e) * 2, 2.3 - abs(e) * 2, blk, 0) for e in (-.1, -.05, 0, .05, .1)]; f.box(d - .13, d + .13, .08, .11, 1.72, 1.82, blk, 0)
        street.wreath(col, f.M @ TRS(f.X(c + q * .45), y + .1, 1.62, PI), .19)
    f.box(c - 1.6, c + 1.6, y - .06, y + .01, 2.2, 2.32, oak); [f.box(c - k, c + k, y - .05, y - .03 + .004 * i, 2.45 + i * .11, 2.56 + i * .11, nite, 0) for i, k in enumerate((1.0, .75, .48, .2))]; light(col, f.P(c, -.8, 3.0), 40, .6, (1, .66, .36))
    # marquee: rounded lit cabinets either side of a shaped centre (sizes read off a photo at the wall plane, so scaled for standing nearer the lens)
    M0 = f.M; f.M = f.b.M = M0 @ Matrix.Translation((0, 0, 1.6)) @ Matrix.Diagonal((.93, 1, .93, 1)) @ Matrix.Translation((0, 0, -1.6))
    yf, z0, z1 = 1.62, 3.1, 5.02; A, Bz = 1.62, yf; el = [(c - 2.34 - A * math.cos(t * PI / 28) ** .7, Bz * math.sin(t * PI / 28) ** .62) for t in range(15)]; lens = [0]; panel = glow((1, .90, .74), 1.5)
    for p, q in zip(el, el[1:]): lens.append(lens[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    def on(x):   # arc length from the wall -> plan point and outward normal on the left cabinet
        i = max(0, min(13, next((k for k in range(14) if lens[k + 1] >= x), 13))); t = (x - lens[i]) / (lens[i + 1] - lens[i]); p, q = el[i], el[i + 1]; d = Vector((q[0] - p[0], q[1] - p[1])).normalized(); return p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, -d.y, d.x
    L = lens[-1]
    for q in (0, 1):
        fl = (lambda P: [(2 * c - u, y) for u, y in P][::-1]) if q else (lambda P: P); path = fl(el); big = fl([(c - 2.34 + (u - c + 2.34) * 1.035, y * 1.035) for u, y in el]); f.ribbon(panel, path, z0 + .15, z1 - .2); f.ribbon(grn, big, z0, z0 + .16); f.ribbon(grn, big, z1 - .22, z1 - .1); f.ribbon(blk, fl([(c - 2.34 + (u - c + 2.34) * 1.06, y * 1.06) for u, y in el]), z1 - .11, z1 + .05); f.ribbon(blk, fl([(c - 2.34 + (u - c + 2.34) * 1.06, y * 1.06) for u, y in el]) + [(c + (2.3 if q else -2.3), 0)], z1 + .04, z1 + .045, cap=True)
        [f.ribbon((.35, .33, .3), [(u + (.004 if q else -.004), y + .004) for u, y in path], zz - .006, zz + .006) for zz in (3.68, 4.06, 4.44)]
        for i, t in enumerate(('WHITE CHRISTMAS', 'LIVE MUSIC', 'TONIGHT 7 PM', 'HAPPY HOLIDAYS')):
            def g(x, v, e, zz=4.60 - i * .375):
                u, yy, nx, ny = on(L - .80 + (-x if q else x)); return (2 * c - u - nx * (.012 + e) if q else u + nx * (.012 + e)), yy + ny * (.012 + e), zz + v
            f.warp(t, .235, 'sans', (.03, .03, .035), g, ext=.002)
        bulbs(col, [f.P(u, y + .01, z0 - .02) for u, y in big] + [f.P((path[i][0] + path[i + 1][0]) / 2 * 1, (path[i][1] + path[i + 1][1]) / 2 + .03, z0 - .02) for i in range(14)], GOLD, .028)
        a = c + (3.05 if q else -3.05); snow_slab(col, f.T(a, .62, z1 + .05), 1.35, 1.2, .2, .07, q)
    sf = plain((.62, .55, .42), .5); f.b.mesh([(f.X(q(u)), y, z0 + .06) for q in (lambda u: u, lambda u: 2 * c - u) for u, y in el + [(c - 2.0, yf), (c - 2.0, 0)]], [tuple(range(17)), tuple(range(17, 34))], sf); f.box(c - 2.05, c + 2.05, .0, yf - .2, 3.68, 3.72, sf, 0); [f.box(a, b, 0, yf, z0 + .05, 3.72, sf, 0) for a, b in ((c - 2.05, c - 2.0), (c + 2.0, c + 2.05))]; f.box(c - 2.34, c + 2.34, .0, yf, z1 - .1, z1 + .04, blk, 0); snow_slab(col, f.T(c, .8, z1 + .04), 4.5, 1.5, .24, .07, 9)
    m = lambda P: P + [(2 * c - u, z) for u, z in P[::-1]][1:] if abs(P[-1][0] - c) < 1e-6 else P + [(2 * c - u, z) for u, z in P[::-1]]
    arcp = f.arc(c - 1.6, c + 1.6, 3.2, .36, 12); lob = [(c - 2.0, 3.2)] + [(u, zz) for u, zz, _ in arcp] + [(c + 2.0, 3.2)]; lot = [(u, zz + .28) for u, zz in lob]; hb = m([(c - 2.0, 4.86), (c - 1.2, 4.86), (c - .3, 5.32), (c, 5.36)]); ht = [(u, zz + .32) for u, zz in hb]; n = len(lob)
    f.strip(wht, lot, lob, yf - .35, yf + .1); f.strip(wht, ht, hb, yf - .3, yf + .1); at = lambda u: next(za + (zb - za) * (u - ua) / (ub - ua) for (ua, za), (ub, zb) in zip(hb, hb[1:]) if ub >= u - 1e-6); mid = [(u, at(u)) for u, _ in lot]; hx = sorted({u for u, _ in lot} | {u for u, _ in hb}); lo2 = lambda u: next(za + (zb - za) * (u - ua) / (ub - ua) for (ua, za), (ub, zb) in zip(lot, lot[1:]) if ub >= u - 1e-6)
    f.strip(brown, [(u, at(u) + .02) for u in hx], [(u, lo2(u) - .02) for u in hx], yf - .1, yf + .06); f.strip(grn, [(u, at(u) - .05) for u in hx if abs(u - c) < 1.85], [(u, at(u) - .13) for u in hx if abs(u - c) < 1.85], yf, yf + .1); f.strip(grn, [(u, lo2(u) + .13) for u in hx if abs(u - c) < 1.85], [(u, lo2(u) + .05) for u in hx if abs(u - c) < 1.85], yf, yf + .1)
    for q in (-1, 1):
        a = c + q * 2.17; f.box(a - .17, a + .17, yf - .3, yf + .11, 3.4, 5.0, wht); [f.box(a - .24, a + .24, yf - .32, yf + .16, p, r, blk) for p, r in ((3.04, 3.56), (4.84, 5.34))]; snow_slab(col, f.T(a, yf - .04, 5.34), .44, .5, .14, .05, a); a = c + q * 1.6; f.box(a - .05, a + .05, yf, yf + .1, 3.7, 4.65, grn); f.box(*sorted((a, a - q * .16)), yf, yf + .1, 3.98, 4.06, grn); f.box(*sorted((a, a - q * .16)), yf, yf + .1, 4.35, 4.43, grn)
        e, ez = c + q * .43, 4.36; m1, m2, m3 = plain((.80, .72, .52), .5), plain((.38, .16, .08), .5), plain((.04, .20, .14), .5)   # feather fan
        for k in range(8): t = math.radians(-84 + k * 25); d, nn = Vector((q * math.cos(t), math.sin(t))), Vector((-math.sin(t), q * math.cos(t))); r0, r1 = .09, .36 - .012 * k; f.b.mesh([(f.X(e + v.x), yf + .075 + .002 * k, ez + v.y) for v in (d * r0 - nn * .02, d * r1 * .85 - nn * .055, d * r1, d * r1 * .85 + nn * .055, d * r0 + nn * .02)], [(0, 1, 2, 3, 4)], m1); f.b.mesh([(f.X(e + v.x), yf + .094, ez + v.y) for v in (d * r1 * .84 - nn * .045, d * r1 * .97, d * r1 * .84 + nn * .045)], [(0, 1, 2)], m2)
        f.b.mesh([(f.X(e + math.cos(k * PI / 8) * .075), yf + .1, ez + math.sin(k * PI / 8) * .095) for k in range(16)], [tuple(range(16))], m2); f.b.mesh([(f.X(e - q * math.cos(a) * v), yf + .068, ez + math.sin(a) * v) for a, d in ((math.radians(-75 + 12.5 * k), .075 * math.sin(PI * (k + .4) / 12.8)) for k in range(13)) for v in (.36, .355 - d)], [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(12)], m3)
    f.strip(blk, [(c - .24, 5.82), (c + .24, 5.82)], [(c - .16, 5.22), (c + .16, 5.22)], yf - .3, yf + .18); snow_slab(col, f.T(c, yf, 5.82), .44, .46, .13, .05, 2); f.strip(plain((.05, .16, .10), .5), [(c - .7, 4.0), (c + .7, 4.0)], [(c - .7, 3.74), (c + .7, 3.74)], yf, yf + .13); f.text(c, 3.87, 'LIVE MUSIC', .2, 'deco', (1, .82, .5), y=yf + .136, em=.6)
    bulbs(col, [f.P(u, yf + .17, zz - .02) for (p, za), (r, zb) in zip(lob, lob[1:]) for k in range(max(1, round((r - p) / .16))) for u, zz in [(p + (r - p) * k / max(1, round((r - p) / .16)), za + (zb - za) * k / max(1, round((r - p) / .16)))]], GOLD, .024); bulbs(col, [f.P(c + (-1 if i % 2 else 1) * (2.3 + .42 * (i // 2)), .3 + j * .4, z0 + .03) for i in range(6) for j in range(3 - (i // 2 > 1))] + [f.P(c - 1.75 + i * .5, .3 + j * .42, 3.66) for i in range(8) for j in range(3)], GOLD, .03); light(col, f.P(c, .8, z0 - .02), 130, 1.6, (1, .7, .4), sy=1.)
    f.M = f.b.M = M0
    for u, dd in ((c - 3.7, .9), (c + 3.7, .9)): light(col, f.P(u, 1.0, 5.4), 18, .5, (1, .72, .42), rot=(f.M.to_3x3().to_4x4() @ Matrix.Rotation(math.radians(140), 4, 'X')))
    f.blade(w - 2.1, 3.2, .7, .5, (.55, .03, .03), [('SUMMIT', .12, .07, 'sans'), ('SHADES', .12, -.08, 'sans')], edge=(.05, .15, .45), shape='oval'); f.blade(1.95, 3.2, .55, .65, (.55, .05, .12), [('ALL', .16, .1, 'lob'), ('THAT', .16, -.1, 'lob')], edge=(.85, .8, .72)); f.done()

def b817(col, z):
    """817 Lincoln, Mock Building (1941), The Homesteader: one enormous segmental sandstone arch filled with red brick."""
    f = G(col, 1, 547.7, 554.7, 15.9, z, '817'); w, h = f.w, 5.2; f.shell(h, 43, 'concrete'); cr, ss = (.84, .70, .43), scanmat('sandstone_blocks_05', (.70, .55, .31), scale=1.35, bump=1., dist=.06, keep=.4)
    f.wall(ss, 0, w, 0, h, [(.42, w - .42, 0, 4.72, 1.12)]); f.stones(.42, w - .42, 3.6, 1.12, .42, .07, 27); [f.box(a, b, -.3, .05, 0, 3.62, ss, .012) for a, b in ((0, .42), (w - .42, w))]
    f.wall(scanmat('red_brick_03', (.44, .20, .13), bump=.9, dist=.01, keep=.45), .42, w - .42, 2.72, 4.72, [(.62, 2.45, 2.74, 3.3), (w - 2.45, w - .62, 2.74, 3.3)], y=-.06, t=.2); fr = (.70, .58, .38)
    for a in (.62, w - 2.45): f.pane(a, a + 1.83, 2.74, 3.3, fr, y=-.14, cols=1, depth=.8, lit=.8)
    f.box(.42, w - .42, -.3, .0, 2.36, 2.72, cr); f.box(.42, w - .42, -.3, .05, 2.70, 2.75, cr); f.rosettes((.62, 2.3, w - 2.3, w - .62), 2.54, y=.0); snow_slab(col, f.T(w / 2, -.02, 2.75), w - .9, .12, .05, .05, 4)
    f.store(.42, w - .42, 2.38, [2.1, -1.55, 2.3], (.72, .66, .54), ss, 'cafe', bz=.52, tz=0, door=(.30, .025, .03), rec=.9, mull=2.6); f.cope(STONE(), [(0, h), (w, h)], .1)
    f.board(w / 2, 4.02, 2.2, .72, (.05, .09, .10), 'oval', y=.03, edge=(.55, .45, .3)); f.text(w / 2, 4.08, 'the homesteader', .27, 'serif', (.95, .90, .78), y=.036, em=.15); f.text(w / 2, 3.86, 'A GOURMET KITCHEN SHOP', .115, 'old', (.95, .90, .78), y=.036, em=.15); [f.box(w / 2 - .3 + i * .1, w / 2 - .24 + i * .1, .02, .036, 4.22, 4.31 - .012 * abs(i - 3), (.85, .82, .74), .002) for i in range(7)]
    [f.goose(u, 4.95, on=18) for u in (w / 2 - .85, w / 2 + .85)]; f.text(w - 1.55, .72, 'Homesteader Kitchen Store', .13, 'sans', (.95, .93, .88), y=-.07, ext=.002); f.outline([(u, zz - .06) for u, zz, _ in f.arc(.5, w - .5, 3.6, 1.12, 20)], y=.03, step=.2); f.done()

def b821(col, z):
    """821 Lincoln, Allen Building (1941), Schmiggity's: golden brick above, brown stucco piers and dark green shopfront below."""
    f = G(col, 1, 539.7, 547.7, 16.0, z, '821'); w, h = f.w, 5.7; f.shell(h, 29, 'concrete'); gr, br, ob = (.025, .085, .06), stucco((.165, .052, .02)), ORBLOND(); tn = CHIEF()
    f.wall(ob, 0, w, 4.16, h); f.dent(ob, 0, w, h - .16, h - .02, out=.02, step=.085, fill=.84); f.dent(ob, 0, w, 4.16, 4.32, out=.02, step=.085, fill=.84); f.box(0, w, -.3, .035, 4.32, 4.37, ob, .004); f.box(0, w, -.3, .035, h - .23, h - .18, ob, .004); f.cope((.03, .20, .15), [(0, h), (w, h)], .09)
    f.wall(tn, 0, w, 3.68, 4.16); f.wall(br, 0, w, 0, 3.68, [(.65, w - .65, 0, 2.66), (.65, w - .65, 2.96, 3.68)]); f.box(.65, w - .65, -.3, .03, 2.66, 2.96, br, .01); f.box(.6, w - .6, -.3, .05, 3.62, 3.70, gr); f.box(.6, w - .6, -.3, .06, 2.95, 3.0, gr)
    for a, b in ((.65, 2.75), (3.05, w - 3.05), (w - 2.75, w - .65)): f.pane(a, b, 2.98, 3.64, gr, y=-.12, depth=1.0, lit=.35, room=(.45, .22, .1))
    for u in (2.9, w - 2.9): f.box(u - .15, u + .15, -.3, .02, 2.98, 3.64, gr); [f.box(u - .025, u + .025, .01, .04, q - .025, q + .025, plain((.6, .6, .55), .3, .8), .01) for q in (3.14, 3.31, 3.48)]
    f.store(.65, w - .65, 2.68, [2.05, -2.2, 2.05], gr, tn, 'bar', bz=.55, tz=.0, door=(.02, .075, .05), rec=1.3, mull=2.6)
    for u in (1.35, w - 1.35):   # riveted iron ornaments
        m = plain((.10, .06, .055), .5, .5); f.box(u - .045, u + .045, -.02, .04, 4.55, 5.33, m); [f.box(u - q, u + q, -.02, .055, p, p + .07, m) for p, q in ((4.5, .12), (4.82, .11), (4.93, .11), (5.04, .11), (5.32, .12))]
    f.board(w / 2, 4.88, 3.7, .74, (.02, .02, .025), y=.09, edge=(.55, .10, .04)); f.text(w / 2, 4.98, "SCHMIGGITY'S", .43, 'west', (1, .55, .16), y=.094, em=.9); f.text(w / 2, 4.64, 'LIVE MUSIC  +  DANCE BAR', .18, 'sans', (.95, .86, .7), y=.094, em=.35); [f.goose(u, 5.42, on=16, c=(.35, .34, .32)) for u in (w / 2 - 1.2, w / 2, w / 2 + 1.2)]
    f.outline([(.65, 3.72), (w - .65, 3.72)], [(1, .62, .25), (1, .08, .04), (.1, .8, .2), (1, .62, .25)], .16, .02, y=.05); f.text(1.7, 2.35, 'OPEN', .2, 'sans', (1, .12, .05), y=-.1, em=4, ext=.004); f.done()

def b827(col, z):
    """827 Lincoln, Skee Inn Cafe (1911): red brick with heavy corbelling and projecting end piers. Now Karen Kane at 8th Street West."""
    f = G(col, 1, 531.7, 539.7, 16.0, z, '827'); w, h = f.w, 6.2; f.shell(h, 29, 'red'); o = WORN(); p = .46; e = w - p; cr = (.62, .56, .43)
    f.wall(o, 0, w, 3.3, h); f.box(p, p + .22, -.3, .0, 0, 3.3, 'red2', 0); f.box(e - .22, e, -.3, .0, 0, 3.3, 'red2', 0)
    for a, b in ((0, p), (e, w)): f.box(a, b, -.36, .11, 0, 6.52, o, .006); f.box(a - .02 * (a > 0), b + .02 * (b < w), -.42, .15, 6.42, 6.52, o, .006); f.box(a - .07 * (a > 0), b + .07 * (b < w), -.46, .2, 6.52, 6.68, 'stonetrim', .015); snow_slab(col, f.T((a + b) / 2, -.13, 6.68), .5, .6, .2, .05, a)
    f.box(p, e, -.1, .10, 5.80, 5.96, o, .004); f.box(p, e, -.1, .13, 5.96, 6.03, o, .004); f.box(p, e, -.1, .035, 5.70, 5.80, o, .004); n = 33; s = (e - p) / n
    for i in range(n): u = p + s * (i + .5); f.box(u - .06, u + .06, -.05, .10, 5.40, 5.80, o, .004); f.box(u - .06, u + .06, -.05, .07, 5.32, 5.40, o, .004); f.box(u - .06, u + .06, -.05, .04, 5.25, 5.32, o, .004)
    for q in (5.06, 4.50): f.box(p, e, -.1, .05, q, q + .07, o, .004); f.box(p, e, -.1, .03, q - .07, q, o, .004)
    for i in range(13): u = p + (e - p) * (i + .5) / 13; f.box(u - .15, u + .15, -.05, .045, 4.76, 4.84, o, .004); f.box(u - .09, u + .09, -.05, .048, 4.68, 4.92, o, .004); f.box(u - .035, u + .035, -.05, .051, 4.62, 4.98, o, .004)
    f.cope(plain((.33, .35, .36), .45, .6), [(p, h), (e, h)], .08, out=.1); f.box(p, e, -.1, .07, 3.86, 4.18, (.36, .23, .13)); f.rosettes((.86, 2.77, w - 2.77, w - .86), 4.02, (.22, .03, .02), y=.07); snow_slab(col, f.T(w / 2, .02, 4.18), e - p, .12, .06, .05, 2); f.box(p, e, -.1, .02, 3.34, 3.86, scanmat('white_stucco', (.50, .47, .40), scale=.35, bump=1., dist=.012, keep=.2), .004)
    f.box(p + .2, e - .2, -.25, .03, 3.26, 3.35, cr); f.store(p + .22, e - .22, 3.3, [2.05, -2.45, 2.05], cr, 'red2', 'clothes', bz=.68, tz=.52, door=(.46, .17, .045), mull=1.05)
    for u in (1.85, w / 2, w - 1.85): f.goose(u, 6.3, on=20, c=(.27, .15, .11))
    for u in (2.95, w - 2.95): f.goose(u, 4.42, on=16, c=(.27, .15, .11))
    f.text(w / 2, 3.59, 'KAREN KANE  at  8th STREET WEST', .29, 'old', (.10, .045, .025), y=.024, ext=.012); f.outline([(p, h - .14), (e, h - .14)], step=.22, y=.06); f.done()

def b831(col, z):
    """831-833 Lincoln, Franklin Mall (1975, remodelled 1989): sage stucco pediment over a stepped hood with an arched notch, red brick ends."""
    f = G(col, 1, 516.6, 531.7, 16.0, z, '831'); w, c, h = f.w, f.w / 2, 5.6; a, b = c - 5.55, c + 5.55; sg, sg2, cr, al = stucco((.165, .195, .145), .9), stucco((.25, .255, .185), .9), (.66, .58, .43), (.55, .55, .53); rb = 'red2'
    f.box(w - .25, w, -43, -.3, 0, h, 'concrete', 0); f.box(0, .25, -43, -.3, 0, h, 'concrete', 0); f.box(0, w, -43.2, -43, 0, h, 'concrete', 0); f.roof(.25, w - .25, .3, 43, h)
    for p, q in ((0, a), (b, w)): f.wall(rb, p, q, 0, h); f.box(p, q, -.35, .1, h, h + .1, (.45, .46, .45)); f.box(p, q, -.35, .2, h + .1, h + .26, (.52, .53, .51)); snow_slab(col, f.T((p + q) / 2, -.1, h + .26), q - p, .55, .22, .06, p)
    f.wall(sg2, a, b, 2.78, 4.6, [(a + .35, c - 1.35, 3.62, 4.02), (c + 1.35, b - .35, 3.62, 4.02), (c - .95, c + .95, 3.2, 4.6)]); f.wall(sg2, a, b, 4.6, 5.9)
    f.wall(sg, a, b, 4.5, 5.36, [(c - .82, c + .82, 4.5, 5.32, .82)], y=.5, t=.8); f.wall(sg, a, b, 4.5, 4.94, [(c - .82, c + .82, 4.5, 4.94)], y=.68, t=.2); f.box(a, b, -.3, .34, 5.36, 5.78, sg, .02)
    [snow_slab(col, f.T(p, .56, q), r, .2, .09, .06, p) for p, q, r in (((a + c - .82) / 2, 4.94, c - .82 - a), ((b + c + .82) / 2, 4.94, b - c - .82))]; snow_slab(col, f.T(c, .42, 5.36), b - a, .18, .08, .06, 5)
    f.box(a - .05, b + .05, -.3, .42, 5.78, 5.98, cr); f.box(a - .08, b + .08, -.3, .5, 5.98, 6.04, (.36, .24, .2)); f.prof(sg2, [(a, 5.99), (c, 7.05), (b, 5.99)], 5.9, y=.22, t=.5); snow_slab(col, f.T(c, .32, 6.04), b - a, .24, .1, .06, 8)
    f.strip(cr, [(a - .1, 6.05), (c, 7.16), (b + .1, 6.05)], [(a - .1, 5.95), (c, 6.86), (b + .1, 5.95)], -.3, .42); f.cope((.36, .24, .2), [(a - .14, 6.05), (c, 7.16), (b + .14, 6.05)], .06, out=.5, t=.36)
    gb = mat('gblock', lambda N: N.out(N.n('MixShader', i0=.5, i1=principled(N, Base_Color=(.62, .76, .74, 1), Roughness=.12), i2=N.n('Emission', Color=(1, .72, .42, 1), Strength=.35))))   # glass block bands
    for p, q in ((a + .35, c - 1.35), (c + 1.35, b - .35)): n = round((q - p) / .2); k = (q - p) / n; f.box(p, q, -.24, -.2, 3.6, 4.04, (.6, .58, .52), 0); [f.box(p + k * i + .008, p + k * (i + 1) - .008, -.2, -.06, 3.63 + .2 * j, 3.815 + .2 * j, gb, .012) for i in range(n) for j in range(2)]
    f.pane(c - .95, c + .95, 3.2, 4.6, DARK, y=-.2, cols=2, depth=.9, lit=.7); [f.box(p, p + .24, -.3, .1, 0, 4.5, sg2, .01) for p in (c - 1.3, c + 1.06, a, b - .24)]
    f.store(a + .24, c - 1.3, 2.8, [2.0, 1.75], al, rb, 'west', bz=.5, tz=0, mull=2.4); f.store(c + 1.3, b - .24, 2.8, [1.75, 2.0], al, rb, 'gallery', bz=.5, tz=0, mull=2.4); f.store(c - 1.06, c + 1.06, 2.3, [-2.12], DARK, rb, 'lit', tz=0, rec=1.5, door=(.05, .05, .05))
    f.box(c - 1.06, c + 1.06, -.3, .0, 2.3, 3.2, sg2, 0); f.board(c, 2.75, 1.95, .7, (.80, .77, .68), y=.05, edge=(.3, .3, .3)); f.text(c, 2.87, 'FRANKLIN', .29, 'old', (.06, .07, .10), y=.054); f.text(c, 2.58, 'MALL', .25, 'old', (.06, .07, .10), y=.054)
    f.blade(c, 3.95, .72, 1.25, (.42, .42, .34), [('833', .2, .12, 'old'), ('SHOPS', .13, -.15, 'sans')], edge=(.5, .5, .42), shape='tomb', y0=.55, tc=(.06, .06, .06), arm=False); [f.box(c - .01, c + .01, q, q + .02, 4.4, 5.3, DARK) for q in (.75, 1.1)]; f.box(c - .012, c + .012, .2, 1.2, 5.28, 5.31, DARK)
    for p, q, t in ((a + .22, c - 1.32, 'IN CELEBRATION OF GOLF'), (c + 1.32, b - .22, 'JACE ROMICK GALLERY')): f.awn(p, q, 3.42, .42, .75, (.02, .08, .33), .3); f.text((p + q) / 2, 2.85, t, .23, 'old', (.92, .9, .84), y=.776, em=.2, ext=.003)
    light(col, f.P(c, .3, 4.4), 14, .3); f.outline([(a - .1, 6.02), (c, 7.13), (b + .1, 6.02)], step=.24, y=.54); f.done()

def b837(col, z):
    """837 Lincoln, Delhaute Building (c.1970 front): tall blank wall of mottled tan roman brick with three slit windows."""
    f = G(col, 1, 509.0, 516.6, 16.1, z, '837'); w, h = f.w, 7.0; f.shell(h, 38, 'concrete'); bk = ROMAN(); al = (.60, .60, .57); slit = [(.62, .92, 3.72, 5.42), (1.22, 1.5, 3.45, 5.15), (w - 1.2, w - .9, 3.45, 5.15)]
    f.wall(bk, 0, w, 0, h, [(1.72, w - .72, 0, 2.3), (.3, .95, .95, 2.08)] + slit); f.cope(plain((.22, .2, .18), .5, .3), [(0, h), (w, h)], .06, out=.04)
    for a, b, p, q in slit: f.pane(a, b, p, q, DARK, y=-.1, fw=.045, depth=.8, lit=1.5)
    f.pane(.3, .95, .95, 2.08, al, y=-.08, kind='pic', depth=.8); f.store(1.72, w - 1.75, 2.3, [-1.75, 1.2, 1.2], al, bk, 'gallery', bz=.55, tz=0, door=(.10, .08, .07), rec=1.6, mull=2); f.pane(w - 1.72, w - .74, .02, 2.3, al, y=-.1, split=(2.02,), kick=.3, depth=1.5)
    f.awn(1.55, w - .05, 2.92, .28, .62, stucco((.30, .30, .29)), .42, snow=.14); f.board(2.5, 2.43, 1.8, .33, (.82, .80, .72), y=.68, edge=(.4, .4, .38)); f.text(2.5, 2.43, 'DELUXE TATTOO', .25, 'sans', (.42, .26, .05), y=.684); f.board(5.5, 2.43, 3.9, .33, (.05, .02, .08), y=.68, edge=(.3, .25, .35)); f.text(5.5, 2.43, 'NATURAL LIGHT IMAGES', .235, 'old', (.92, .9, .86), y=.684, em=.2)
    f.blade(w - 1.75, 3.45, .62, .82, (.82, .79, .72), [('ART', .2, .1, 'serif'), ('GALLERY', .11, -.15, 'serif')], edge=(.62, .10, .06), tc=(.5, .06, .04)); light(col, f.P(4.2, .35, 2.45), 22, 2., sy=.2); light(col, f.P(1.1, .4, 3.2), 10, .15, (1, .7, .4), rot=f.M.to_3x3().to_4x4() @ Matrix.Rotation(math.radians(150), 4, 'X')); f.done()

def b843(col, z):
    """843 Lincoln, Leukens' Garage (1924), Ohana: cream stucco, whitewashed brick columns, burgundy cornice and window frames."""
    f = G(col, 1, 501.0, 509.0, 16.1, z, '843'); w, h = f.w, 5.45; f.shell(h, 43, 'concrete'); bu, og, wb = (.15, .017, .024), (.62, .28, .07), scanmat('painted_brick', (.70, .64, .54), scale=.8, bump=.8, dist=.01, keep=.2); cm = stucco((.50, .46, .37), .9)
    f.wall(cm, 0, w, 3.3, h); f.box(0, w, -.3, .10, h - .46, h - .2, bu); f.box(0, w, -.3, .2, h - .2, h - .06, bu); f.box(0, w, -.3, .30, h - .06, h + .04, (.42, .42, .41)); snow_slab(col, f.T(w / 2, 0, h + .04), w, .6, .24, .06, 4); f.box(0, w, -.1, .05, 4.72, 4.81, bu)
    for a, b in ((0, .46), (3.1, 3.56), (w - .34, w)): f.box(a, b, -.3, .06, 0, 3.34, wb if a < 5 else bu, .006)
    f.box(.46, w - .34, -.3, .05, 3.2, 3.34, bu)
    f.store(.46, 3.1, 3.24, [1], bu, bu, 'gifts', bz=.46, tz=.95, mull=3); f.store(3.56, w - 1.55, 3.24, [1], bu, bu, 'clothes', bz=.46, tz=.95, mull=3); f.box(w - 1.6, w - 1.42, -.3, .04, 0, 3.24, bu); f.pane(w - 1.42, w - .34, .02, 3.24, og, y=-.16, split=(2.3,), kick=.45, kind='shelf', depth=1.8)
    for a, b in ((.46, 3.1), (3.56, w - 1.55)): [f.box(p, q, -.05, -.015, r, t, og, .004) for p, q, r, t in ((a + .03, b - .03, .52, .57), (a + .03, a + .075, .52, 2.24), (b - .075, b - .03, .52, 2.24))]
    f.board(3.35, 4.08, 2.9, .82, (.10, .05, .03), y=.07, edge=(.55, .32, .12)); f.text(3.35, 4.07, 'Ohana', .66, 'lob', (1, .80, .48), y=.074, em=.25); [f.goose(u, 4.66, on=20) for u in (2.35, 4.35)]; street.wreath(col, f.M @ TRS(f.X(w - .88), -.08, 1.55, PI), .2); street.wreath(col, f.M @ TRS(f.X(w - 1.1), .1, 4.05, PI), .3)
    f.outline([(0, h - .12), (w, h - .12)], step=.22, y=.30); f.done()

def b845(col, z):
    """845 Lincoln, Fuzziwig's Candy Factory on the 9th Street corner: green gabled false front with mauve trim and dark green stucco side."""
    f = G(col, 1, 493.5, 501.0, 16.1, z, '845'); w, D, x1, x2 = f.w, 43.0, 8.6, 13.2; gu = 3.45; ol, sage, mv, dg = clap((.27, .27, .10), .16), (.30, .40, .22), (.40, .25, .24), (.035, .085, .05); sd = stucco((.035, .085, .035), .9); h2 = 5.75; cu = (gu + w) / 2; e0, e1 = gu + .5, w - .5
    f.box(0, w, -.3, 0, 3.42, 3.6, dg, 0); f.wall(ol, 0, gu, 3.6, h2); f.prof(ol, [(gu, 6.6), (e0, 6.6), (cu, 7.7), (e1, 6.6), (w, 6.6)], 3.6)
    f.box(0, gu - .02, -.3, .1, h2 - .34, h2 - .08, mv); f.box(-.0, gu - .02, -.34, .17, h2 - .08, h2 + .05, (.10, .30, .20)); snow_slab(col, f.T(gu / 2, -.08, h2 + .05), gu - .05, .46, .2, .06, 2); f.box(0, w + .06, -.1, .09, 3.55, 3.72, mv); f.box(0, w + .08, -.1, .13, 3.72, 3.78, dg); snow_slab(col, f.T(w / 2, .05, 3.78), w, .14, .06, .05, 7); f.box(0, .16, -.05, .05, 3.78, h2 - .34, sage)
    for a, b in ((gu, e0), (e1, w + .04)):   # corner pilasters with stacked caps
        f.box(a, b, -.45, .06, 3.78, 6.4, sage); f.box(a - .02, b + .03, -.47, .09, 6.18, 6.24, mv); f.box(a - .03, b + .05, -.5, .14, 6.4, 6.62, mv); f.box(a - .06, b + .09, -.54, .2, 6.62, 6.8, (.10, .30, .20)); snow_slab(col, f.T((a + b) / 2, -.17, 6.8), .62, .72, .2, .05, a)
    k = (7.7 - 6.6) / (cu - e0); f.strip(mv, [(e0, 6.62), (cu, 7.72), (e1, 6.62)], [(e0, 6.36), (cu, 7.44), (e1, 6.36)], -.3, .1); f.cope((.10, .30, .20), [(e0 - .02, 6.62), (cu, 7.72), (e1 + .02, 6.62)], .13, out=.2, t=.4)
    # shopfront: three tall lights on the left, door with sidelights under the gable, four-light transoms over all
    posts = [(0, .24), (gu - .1, gu + .22), (w - .3, w + .02)]; [(f.box(a, b, -.3, .07, 0, 3.42, dg), f.box(a - .02, b + .02, -.3, .1, 0, .3, dg), f.box(a - .02, b + .02, -.3, .1, 3.2, 3.3, mv), f.box((a + b) / 2 - .05, (a + b) / 2 + .05, .06, .082, .5, 3.0, mv)) for a, b in posts]
    n = 3; s = (gu - .1 - .24) / n; f.box(.24, gu - .1, -.3, -.02, 0, .55, dg)
    for i in range(n): a = .24 + s * i; f.pane(a, a + s, .55, 3.42, dg, y=-.1, transom=2.45, depth=0); f.box(a + .12, a + s - .12, -.03, .0, .12, .44, (.05, .12, .07)); f.box(a + .06, a + s - .06, -.03, -.012, .08, .48, mv)
    for a, b in ((gu + .22, gu + 1.18), (w - 1.26, w - .3)): f.box(a, b, -.3, -.02, 0, .55, dg); f.box(a + .1, b - .1, -.03, -.005, .1, .46, mv); f.box(a + .15, b - .15, -.03, .005, .15, .41, (.05, .12, .07)); f.pane(a, b, .55, 3.42, dg, y=-.1, transom=2.45, kind='shelf', depth=1.7 if a > w - 2 else 0)
    f.pane(gu + 1.18, w - 1.26, .02, 3.42, dg, y=-.12, transom=2.45, kick=.85, depth=0, fw=.09); stock(f, 1.42 - w / 2, w / 2 - .06, .6, 3.4, 'candy'); f.box(gu + 1.36, w - 1.44, -.12, -.09, .2, .7, mv); f.box(gu + 1.42, w - 1.5, -.12, -.08, .26, .64, dg); street.wreath(col, f.M @ TRS(f.X((gu + w) / 2 - .04), -.02, 1.72, PI), .22)
    red, teal, gold = (.55, .02, .02), (.03, .33, .36), (.95, .50, .06); f.bow(cu, 5.35, 2.5, .82, [("FUZZIWIG'S", .34, .17, 'lob', (.05, .30, .45)), ('CANDY FACTORY', .34, -.19, 'sans', red)], gold, teal, .26); [f.goose(u, 6.2, on=24, c=(.05, .22, .14)) for u in (cu - .7, cu + .1)]
    for u, t in ((w - .16, 'ICE CREAM'),): f.box(u - .12, u + .12, .08, .1, .95, 2.75, (.03, .03, .03)); [f.text(u, 2.56 - i * .19, ch, .17, 'sans', (.92, .9, .85), y=.102, ext=.002) for i, ch in enumerate(t) if ch != ' ']
    f.blade(.75, 4.6, .6, 1.3, (.05, .25, .5), [('CANDY', .18, .2, 'sans'), ('FUDGE', .18, -.05, 'sans'), ('TOFFEE', .16, -.3, 'sans')], edge=gold)
    # 9th Street side: tall dark green part, lower green part, then the beige bookshop at the back
    g = G.corner(f, -1, .3, D, '845s'); W = g.w; U = lambda x: x - .3; hs = 6.15; be, tm = stucco((.50, .41, .30), .8), (.10, .06, .04); q1, q2 = (3.0, 4.35, 1.25, 3.55), (7.0, 8.0, 1.6, 3.55)
    H = lambda q: (U(q[0]), U(q[1]), *q[2:]); d1, d2 = (10.0, 10.95, 0, 2.3), (11.5, 12.35, 1.0, 2.3); lp = (10.75, 11.3, 3.1, 4.35); g.wall(sd, 0, U(x1), 0, hs, [H(q1), H(q2)]); g.wall(sd, U(x1), U(x2), 0, 5.05, [H(d1), H(d2), H(lp)])
    for q in (q1, q2): g.pane(U(q[0]), U(q[1]), q[2], q[3], tm, kind='tree' if q is q1 else 'shelf', depth=1.3, y=-.12, room=(.7, .6, .5)); g.box(U(q[0]) - .1, U(q[1]) + .1, -.1, .1, q[2] - .14, q[2], 'stonetrim'); snow_slab(col, g.T(U((q[0] + q[1]) / 2), .0, q[2]), q[1] - q[0], .2, .08, .05, q[0])
    g.pane(U(d1[0]), U(d1[1]), .02, 2.3, (.16, .07, .03), kick=1., depth=1.); g.pane(U(d2[0]), U(d2[1]), 1.0, 2.3, tm, depth=1., kind='shelf'); g.pane(U(lp[0]), U(lp[1]), lp[2], lp[3], tm, depth=.8, lit=.6); g.bow(U(11.92), 2.62, .9, .26, [('ICE CREAM', .17, 0, 'lob', red)], (.8, .74, .55), teal, .07)
    g.box(.0, U(x1) + .1, -.3, .12, hs - .3, hs - .06, tm); g.box(-.0, U(x1) + .14, -.36, .22, hs - .06, hs + .07, tm); snow_slab(col, g.T(U(x1) / 2, -.06, hs + .07), U(x1), .56, .22, .06, 3); g.cope(tm, [(U(x1), 5.05), (U(x2), 5.05)], .1); g.box(0, U(x1), -.05, .05, 3.72, 3.84, tm); g.box(.25, .32, -.05, .035, 0, hs - .3, tm); g.box(U(x1) - .07, U(x1), -.05, .035, 3.84, hs - .3, tm)
    g.bow(U(4.4), 4.85, 2.3, .74, [("FUZZIWIG'S", .3, .15, 'lob', (.05, .30, .45)), ('CANDY FACTORY', .31, -.17, 'sans', red)], gold, teal, .24, shade=(.12, .06, .06)); g.goose(U(4.0), 5.65, on=22, c=(.05, .22, .14)); g.goose(U(4.8), 5.65, on=22, c=(.05, .22, .14))
    wb = [(14.2, 16.4, 3.35, 4.1), (23.0, 26.5, .7, 2.75), (29.0, 32.5, .7, 2.75), (35.0, 38.5, .7, 2.75)]; db = [(18.2, 19.9, 0, 2.6), (21.0, 22.1, 0, 2.6)]; g.wall(be, U(x2), W, 0, 5.0, [H(q) for q in wb + db]); g.cope(tm, [(U(x2), 5.0), (W, 5.0)], .12)
    for q in wb: g.pane(U(q[0]), U(q[1]), q[2], q[3], tm, cols=2, kind='shelf' if q[2] < 1 else None, depth=1.3, fw=.1)
    for q in db: g.pane(U(q[0]), U(q[1]), .02, q[3], tm, kick=.4, depth=1.4, cols=2 if q is db[0] else 1, fw=.1)
    for a, b, zz in ((x2, 17.2, 3.05), (17.2, 23., 2.75), (17.2, D, 4.3)): g.box(U(a), U(b), -.05, .04, zz - .09, zz + .09, tm)
    for x in (x2 + .1, 17.2, 28.0, 33.8, 39.8): g.box(U(x) - .09, U(x) + .09, -.05, .045, 0, 4.9, tm)
    g.board(U(19.6), 3.62, 2.5, .8, (.36, .22, .12), y=.1, edge=(.16, .09, .05)); g.text(U(19.6), 3.74, 'OFF THE BEATEN PATH', .23, 'old', (.95, .85, .62), y=.104, em=.15); g.text(U(19.6), 3.44, 'BOOKS  &  COFFEE', .19, 'old', (.95, .85, .62), y=.104, em=.15); [g.goose(U(x), 4.45, on=20) for x in (19.0, 20.2, 24.7, 30.7, 36.7)]
    f.box(w - .02, w - .3, -.3, -.29, 0, 1, sd, 0) if False else None; f.box(0, .25, -D, -.3, 0, 5.4, 'concrete', 0); f.box(0, w - .02, -x1, -x1 + .25, 4.4, hs, sd, 0); f.box(0, w - .02, -D, -D + .3, 0, 5.0, be, 0); f.box(0, w - .3, -.55, -.3, 5.0, h2 - .1, sd, 0); f.roof(.25, w - .3, .5, x1 - .25, h2 + .1); f.roof(.25, w - .3, x1, D - .3, 4.95)
    f.outline([(gu, 6.84), (e0, 6.84), (cu, 7.9), (e1, 6.84), (w, 6.84)], step=.2, y=.24); f.outline([(0, h2 + .02), (gu - .05, h2 + .02)], step=.2, y=.2); g.outline([(0, hs + .02), (U(x1), hs + .02)], step=.24, y=.26); f.done(); g.done()

BUILDINGS = {'807': b807, '813': b813, '817': b817, '821': b821, '827': b827, '831': b831, '837': b837, '843': b843, '845': b845}
