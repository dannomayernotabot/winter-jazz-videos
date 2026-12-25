"""Facade kit for real buildings. Coordinates as someone standing in the street sees them: u = metres from the building's
left edge, z = up, y = out towards the street."""
import bpy, math, os, random
from mathutils import Vector, Matrix
import street, kit
from kit import *
from street import bulbs, light, icicles, window, GOLD, WARM
PI = math.pi; R = random.Random(5); FONT = dict(west='Rye', script='Pacifico', serif='Playfair', deco='Limelight-Regular', lob='Lobster-Regular', sans='BebasNeue-Regular', old='OldStandard-Bold', fat='AlfaSlabOne-Regular', fine='GreatVibes-Regular')

# ---- materials ----
def clap(color, step=.115):
    """Painted lap siding: each board's lower edge stands proud and throws a thin shadow."""
    def f(N):
        g = N.n('NewGeometry').outputs['Position']; z = N.n('SeparateXYZ', Vector=g).outputs[2]; fr = N.m('FRACT', N.m('DIVIDE', z, step)); c, r, b = scan(N, 'wood_peeling_paint_weathered', 1.6, .2, .003)
        lap = N.n('Bump', Strength=1., Distance=.014, Height=N.m('SUBTRACT', 1, fr), Normal=b); sh = N.step(fr, .0, .10); tone = N.n('MapRange', i0=N.noise(1.3, 4, .6, g), i1=.3, i2=.7, i3=.82, i4=1.08).outputs[0]
        col = N.mix(sh, tuple(v * .35 for v in color) + (1,), (*color, 1)); cc = N.n('CombineColor', i0=tone, i1=tone, i2=tone); N.out(principled(N, Base_Color=N.mix(1., col, cc.outputs[0], 'MULTIPLY'), Roughness=.6, Normal=lap.outputs[0]))
    return mat(f'clap{color}{step}', f)
paint = lambda c: scanmat('wood_peeling_paint_weathered', c, keep=.06, bump=.2, dist=.003)
MATS = dict(red=lambda: scanmat('brick_wall_006', (.42, .155, .095), scale=2.8, bump=.9, dist=.012, keep=.5), red2=lambda: scanmat('red_brick_03', (.42, .15, .10), bump=.9, dist=.012, keep=.55), orange=lambda: scanmat('brick_wall_006', (.52, .235, .13), scale=2.81, bump=.9, dist=.012, keep=.5), brown=lambda: scanmat('factory_brick', (.30, .20, .14), bump=.8, dist=.01, keep=.35),
            tan=lambda: scanmat('brick_wall_12', (.62, .45, .27), bump=.7, dist=.008, keep=.45), blond=lambda: scanmat('yellow_brick', (.72, .62, .46), scale=1.95, bump=.8, dist=.01, keep=.35), sand=lambda: scanmat('sandstone_blocks_05', (.74, .60, .42), scale=1.45, bump=1., dist=.06, keep=.45), sandsm=lambda: scanmat('sandstone_blocks_05', (.76, .63, .45), scale=.55, bump=1., dist=.035, keep=.45),
            ledge=lambda: scanmat('stone_wall', (.52, .42, .31), bump=1., dist=.05, keep=.5), shake=lambda: scanmat('roof_slates_02', (.36, .25, .17), scale=3.4, bump=1.2, dist=.05, keep=.3), shake2=lambda: scanmat('roof_slates_02', (.34, .16, .11), scale=3.2, bump=1.2, dist=.05, keep=.3), tile=lambda: scanmat('clay_roof_tiles_02', (.55, .2, .1), bump=1., dist=.04, keep=.6),
            cream=lambda: scanmat('white_stucco', (.72, .66, .54), bump=.6, dist=.006, keep=.2), log=lambda: scanmat('dark_wooden_planks', (.55, .33, .15), bump=.5, keep=.4), whitebrick=lambda: scanmat('painted_brick', (.72, .72, .70), bump=.7, dist=.008, keep=.2), peach=lambda: scanmat('painted_brick', (.80, .54, .27), scale=1.01, bump=.7, dist=.008, keep=.15), stonetrim=lambda: scanmat('white_stucco', (.70, .60, .46), scale=.6, bump=.8, dist=.008, keep=.15), concrete=lambda: scanmat('white_stucco', (.42, .41, .39), scale=1.3, bump=.6, keep=.2))
def Mt(m): return m if not isinstance(m, (str, tuple)) else paint(m) if isinstance(m, tuple) else MATS[m]()
def canvas(c): return mat(f'canvas{c}', lambda N: N.out(N.n('MixShader', i0=.22, i1=principled(N, Base_Color=(*c, 1), Roughness=.85, Normal=N.n('Bump', Strength=.2, Distance=.01, Height=N.noise(5, 3)).outputs[0]), i2=N.n('BsdfTranslucent', Color=(*c, 1)))))

class F:
    lod = 0
    def __init__(s, col, side, s0, s1, d, z=0., name='bld'):
        s.w = s1 - s0; s.col = col; s.side = side; s.seed = int(s0 * 7); R.seed(s.seed); street.R.seed(s.seed); s.M = Matrix.Translation((side * d, (s0 + s1) / 2, z)) @ Matrix.Rotation(side * PI / 2, 4, 'Z'); s.b = Build(col, name); s.b.M = s.M
    X = lambda s, u: s.w / 2 - u
    def P(s, u, y, z): return s.M @ Vector((s.X(u), y, z))
    def T(s, u, y, z): return s.M @ Matrix.Translation((s.X(u), y, z)) @ Matrix.Rotation(PI, 4, 'Z')   # x to viewer's right, -y out of the wall
    def box(s, u0, u1, y0, y1, z0, z1, m, bv=.008): s.b.box(s.X(u1), s.X(u0), y0, y1, z0, z1, Mt(m), bv)
    def wall(s, m, u0, u1, z0, z1, holes=(), y=0, t=.3):
        """Wall panel with punched openings (u0, u1, z0, z1[, rise]): rise > 0 gives an arched head."""
        us = sorted({u0, u1, *[h[0] for h in holes], *[h[1] for h in holes]}); m = Mt(m)
        for a, c in zip(us, us[1:]):
            if a < u0 - 1e-6 or c > u1 + 1e-6: continue
            cut = sorted((h[2], h[3]) for h in holes if h[0] <= a + 1e-6 and h[1] >= c - 1e-6); z = z0
            for p, q in cut:
                if p > z + 1e-4: s.b.box(s.X(c), s.X(a), y - t, y, z, p, m, 0)
                z = max(z, q)
            if z1 > z + 1e-4: s.b.box(s.X(c), s.X(a), y - t, y, z, z1, m, 0)
        for h in holes:
            if len(h) > 4 and h[4]: s.spandrel(m, *h[:2], h[3] - h[4], h[4], y, t)
    def arc(s, a, b, zs, rise, n=16):
        """Points along a segmental or round arch springing at zs."""
        hw = (b - a) / 2; r = (hw * hw + rise * rise) / (2 * rise); cz = zs + rise - r; th = math.asin(min(1, hw / r)); th = PI - th if rise > hw + 1e-6 else th; return [((a + b) / 2 + r * math.sin(-th + 2 * th * i / n), cz + r * math.cos(-th + 2 * th * i / n), -th + 2 * th * i / n) for i in range(n + 1)]
    def spandrel(s, m, a, b, zs, rise, y, t):
        p = s.arc(a, b, zs, rise); z1 = zs + rise
        for (u0, za, _), (u1, zb, _) in zip(p, p[1:]): s.b.mesh([(s.X(u), yy, z) for yy in (y, y - t) for u, z in ((u0, za), (u1, zb), (u1, z1), (u0, z1))], [(1, 0, 3, 2), (0, 1, 5, 4)], m)
    def ring(s, m, a, b, zs, rise, wd=.3, proud=.05, n=11, y=0, bv=.012):
        """Arch stones (voussoirs)."""
        p = s.arc(a, b, zs, rise, n); m = Mt(m)
        for (u0, za, t0), (u1, zb, t1) in zip(p, p[1:]):
            q = [(u0, za), (u1, zb), (u1 + wd * math.sin(t1), zb + wd * math.cos(t1)), (u0 + wd * math.sin(t0), za + wd * math.cos(t0))]; s.b.mesh([(s.X(u), yy, z) for yy in (y + proud, y - .1) for u, z in q], [(1, 0, 3, 2), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, bv)
    def prof(s, m, pts, z0, y=0, t=.3):
        """Wall top following an outline [(u, z), ...]: gables, peaks, curved false fronts."""
        m = Mt(m)
        for (u0, za), (u1, zb) in zip(pts, pts[1:]):
            if u1 - u0 < 1e-4: continue
            s.b.mesh([(s.X(u), yy, z) for yy in (y, y - t) for u, z in ((u0, z0), (u1, z0), (u1, zb), (u0, za))], [(1, 0, 3, 2), (4, 5, 6, 7), (2, 3, 7, 6), (0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7)], m)
    def cope(s, m, pts, h=.1, out=.07, t=.38, snow=True, y=0):
        m = Mt(m)
        for (u0, za), (u1, zb) in zip(pts, pts[1:]):
            if u1 - u0 < 1e-4: s.box(u0 - .08, u0 + .08, y - t, y + out, min(za, zb), max(za, zb) + h, m); continue
            s.b.mesh([(s.X(u), yy, z) for yy in (y + out, y - t) for u, z in ((u0, za), (u1, zb), (u1, zb + h), (u0, za + h))], [(1, 0, 3, 2), (4, 5, 6, 7), (2, 3, 7, 6), (0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7)], m, .012)
            if snow and u1 - u0 > .35: a = math.atan2(zb - za, u1 - u0); snow_slab(s.col, s.T((u0 + u1) / 2, y - t / 2 + out / 2, (za + zb) / 2 + h) @ Matrix.Rotation(-a, 4, 'Y'), math.hypot(u1 - u0, zb - za) - .02, t + out, .2, .06, s.seed + u0)
    def dent(s, m, u0, u1, z0, z1, y=0, out=.07, step=.24, fill=.5):
        n = max(1, round((u1 - u0) / step)); st = (u1 - u0) / n; [s.box(u0 + st * (i + .5 - fill / 2), u0 + st * (i + .5 + fill / 2), y - .02, y + out, z0, z1, m, .004) for i in range(n)]
    def cornice(s, m, u0, u1, z, k=1., brackets=None, snow=True):
        s.box(u0, u1, -.3, .06 * k, z, z + .22 * k, m); s.box(u0 - .02, u1 + .02, -.3, .24 * k, z + .30 * k, z + .38 * k, m); s.box(u0 - .04, u1 + .04, -.3, .33 * k, z + .38 * k, z + .46 * k, m); s.box(u0, u1, -.3, .05, z + .2 * k, z + .32 * k, m); s.dent(brackets or m, u0 + .05, u1 - .05, z + .1 * k, z + .30 * k, .05 * k, .15 * k, .34 * k, .36)
        if snow: snow_slab(s.col, s.T((u0 + u1) / 2, 0, z + .46 * k), u1 - u0, .62 * k, .24, .06, s.seed); icicles(s.col, s.P(u0, .3 * k, z + .38 * k), s.P(u1, .3 * k, z + .38 * k), 4, .35)
    def win(s, u, z, w, h, trim, cols=1, lit=None): window(s.b, s.col, s.M, s.X(u), z, w, h, Mt(trim), cols=cols, lit=(0 if R.random() < .22 else R.uniform(.45, 1.)) if lit is None else lit)
    def hole(s, u, z, w, h, rise=0): return (u - w / 2, u + w / 2, z, z + h, rise)
    def store(s, u0, u1, z1, segs, frame, bulk, kind='gifts', bz=.55, tz=.6, door=(.25, .02, .02), rec=1.1, bottle=None, mull=1.5, y=-.08):
        """Shop windows between u0 and u1. segs: widths, negative = recessed doorway of that width."""
        fm, bm = Mt(frame), Mt(bulk); k = (u1 - u0) / sum(map(abs, segs)); a = u0; done = set(); zt = z1 - tz if tz else z1; s.box(u0, u1, y - .06, y + .04, z1 - .09, z1, fm)
        g = lambda p, q, za, zb, m=None: s.b.quad([(s.X(p[0]), p[1], za), (s.X(q[0]), q[1], za), (s.X(q[0]), q[1], zb), (s.X(p[0]), p[1], zb)], m or glass()); tg = mat(f'bottle{bottle}', lambda N: N.out(N.n('MixShader', i0=.5, i1=N.n('BsdfTranslucent', Color=(*bottle, 1)), i2=principled(N, Base_Color=(*bottle, 1), Roughness=.15)))) if bottle else None
        for w in segs:
            c = a + abs(w) * k
            if w > 0:
                s.box(a, c, y - .2, y + .06, 0, bz, bm); s.box(a, c, y - .2, y + .1, bz, bz + .06, fm); g((a, y), (c, y), bz + .06, zt); n = max(1, round((c - a) / mull))
                if tz: s.box(a, c, y - .05, y + .04, zt - .03, zt + .04, fm); g((a, y), (c, y), zt + .04, z1 - .08, tg)
                for i in range(n + 1):
                    x = a + (c - a) * i / n
                    if round(x, 2) not in done: done.add(round(x, 2)); s.box(x - .035, x + .035, y - .05, y + .05, .0 if i in (0, n) else bz + .06, z1 - .09, fm, .006)
                x0, x1 = s.X(c), s.X(a); interior(s, x0 + .05, x1 - .05, bz + .06, z1, kind); snow_slab(s.col, s.T((a + c) / 2, y + .03, bz + .06), c - a, .14, .05, .04, s.seed + a)
            else:
                m = (a + c) / 2; dw = .5; fl = scanmat('stone_brick_wall_001', (.3, .28, .26)); s.box(a, c, y - rec - .1, y, -.1, .02, fl, 0); s.box(a, c, y - rec - .1, y, z1 - .02, z1 + .03, fm, 0)
                for p, q in ((a, m - dw - .28), (c, m + dw + .28)): g((p, y), (q, y - rec), bz, z1 - .02); lo, hi = sorted((p, q)); s.b.mesh([(s.X(p), y, 0), (s.X(q), y - rec, 0), (s.X(q), y - rec, bz), (s.X(p), y, bz)], [(0, 1, 2, 3)], bm); (s.box(p - .035, p + .035, y - .05, y + .05, 0, z1 - .09, fm, .006), done.add(round(p, 2))) if round(p, 2) not in done else 0; s.box(q - .035, q + .035, y - rec - .04, y - rec + .04, 0, z1, fm, .006); g((min(q, m - dw) if q < m else m + dw, y - rec), (max(q, m + dw) if q > m else m - dw, y - rec), .3, 2.2)
                D = scanmat('wood_peeling_paint_weathered', door, keep=.1); s.box(m - dw, m + dw, y - rec - .03, y - rec + .02, 0, .5, D); s.box(m - dw, m - dw + .12, y - rec - .03, y - rec + .02, .5, 2.15, D); s.box(m + dw - .12, m + dw, y - rec - .03, y - rec + .02, .5, 2.15, D); s.box(m - dw, m + dw, y - rec - .03, y - rec + .02, 2.03, 2.15, D); g((m - dw, y - rec), (m + dw, y - rec), .5, 2.05); s.box(q - .05 if False else m - dw - .28, m + dw + .28, y - rec - .04, y - rec + .04, 2.15, 2.24, fm); g((m - dw - .28, y - rec), (m + dw + .28, y - rec), 2.24, z1 - .02, tg); s.box(m + dw - .1, m + dw - .05, y - rec, y - rec + .07, .95, 1.2, plain((.7, .5, .2), .25, 1))
                [s.box(*sorted((q0, q1)), y - rec - .02, y - rec + .015, 0, .32, fm) for q0, q1 in ((m - dw - .28, m - dw), (m + dw, m + dw + .28))]; s.box(a - .2, c + .2, y - 3.4, y - 3.35, 0, z1, plain((.5, .34, .2), .8), 0); s.box(a - .2, c + .2, y - 3.4, y - rec - .1, -.02, .0, plain((.3, .2, .12), .7), 0); s.box(a - .2, c + .2, y - 3.4, y - rec - .1, z1, z1 + .04, plain((.5, .4, .3), .8), 0); light(s.col, s.P(m, y - rec * .45, z1 - .12), 16, .25, (1, .62, .3)); light(s.col, s.P(m, y - rec - 1.2, z1 - .2), 60, .8, (1, .62, .3))
                if not F.lod: street.wreath(s.col, s.M @ TRS(s.X(m), y - rec + .08, 1.62, PI), .2)
            a = c
    def goose(s, u, z, on=26, drop=.35, out=.62, c=(.16, .1, .06)):
        """Gooseneck sign lamp, the fixture seen all over Lincoln Avenue."""
        m = plain(c, .4, .6); q = [(0, z), (.12, z + .28), (.34, z + .36), (out - .06, z + .24), (out, z + .02)]
        for (y0, z0), (y1, z1) in zip(q, q[1:]): s.tube(u, y0, z0, y1, z1, .014, m)
        V = [(s.X(u) + math.cos(a * PI / 6) * r, out + math.sin(a * PI / 6) * r, zz) for r, zz in ((.03, z + .05), (.15, z - .07)) for a in range(12)]; s.b.mesh(V, [(a, (a + 1) % 12, 12 + (a + 1) % 12, 12 + a) for a in range(12)], m); bulbs(s.col, [s.P(u, out, z - .05)], [(1, .68, .36)], .035); d = Matrix.Rotation(math.radians(28), 4, 'X'); L = light(s.col, s.P(u, out, z - .1), on, .1, (1, .66, .36), 'SPOT', (s.M.to_3x3().to_4x4() @ d)); L.data.spot_size = 1.9; L.data.spot_blend = .7
    def tube(s, u, y0, z0, y1, z1, r, m):
        d = Vector((0, y1 - y0, z1 - z0)); e = d.cross(Vector((1, 0, 0))).normalized() * r; x = Vector((r, 0, 0)); o = Vector((s.X(u), 0, 0)); V = [o + Vector((0, y, z)) + x * math.cos(a * PI / 3) + e * math.sin(a * PI / 3) for y, z in ((y0, z0), (y1, z1)) for a in range(6)]; s.b.mesh(V, [(a, (a + 1) % 6, 6 + (a + 1) % 6, 6 + a) for a in range(6)], m)
    def text(s, u, z, t, size, font='serif', color=(1, .8, .5), y=.06, em=0., metal=0., ext=.012, align='CENTER', bend=0):
        c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.size = size; c.extrude = ext; c.bevel_depth = .002; c.align_x = align; c.align_y = 'CENTER'; c.space_character = 1.12 if font == 'sans' and size < .25 else 1.; c.font = bpy.data.fonts.load(os.path.join(A, 'fonts', FONT[font] + '.ttf'), check_existing=True); c.materials.append(mat(f'sg{color}{em}{metal}', lambda N: N.out(principled(N, Base_Color=(*color, 1), Metallic=metal, Roughness=.4, Emission_Color=(*color, 1), Emission_Strength=em)))); o = bpy.data.objects.new('t', c); o.matrix_world = s.T(u, y, z) @ Matrix.Rotation(PI / 2, 4, 'X'); s.col.objects.link(o); return o
    def board(s, u, z, w, h, color, shape='rect', y=.05, edge=None, t=.06):
        """Sign board: rect, oval, diamond or arch."""
        m, e = plain(color, .4, coat=.3), plain(edge or tuple(min(1, v * 1.8 + .05) for v in color), .35, .3 if edge else 0)
        if shape == 'rect': s.box(u - w / 2 - .04, u + w / 2 + .04, y - t, y - .012, z - h / 2 - .04, z + h / 2 + .04, e); s.box(u - w / 2, u + w / 2, y - t, y, z - h / 2, z + h / 2, m); return
        o = [(math.cos(a * PI / 20) * w / 2, math.sin(a * PI / 20) * h / 2) for a in range(40)] if shape == 'oval' else [(w / 2, 0), (0, h / 2), (-w / 2, 0), (0, -h / 2)] if shape == 'diamond' else [(-w / 2, -h / 2), (w / 2, -h / 2), *[(math.cos(a * PI / 20) * w / 2, h * .1 + math.sin(a * PI / 20) * h * .4) for a in range(21)]]
        o = o[::-1] if shape == 'zz' else o
        for k, yy, mm in ((1 + .08 / w, y - .012, e), (1, y, m)): n = len(o); V = [(s.X(u + a * k), q, z + b * k) for q in (yy, y - t) for a, b in o]; s.b.mesh(V, [tuple(range(n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mm)
    def awn(s, u0, u1, z, drop=.75, out=1.0, m=(.03, .12, .07), val=.2, sides=True, snow=.12, y=.02):
        """Sloped awning, or shingled pent roof when m is a wall material."""
        mm = canvas(m) if isinstance(m, tuple) else Mt(m); X = s.X; q = lambda *p: s.b.mesh([(X(a), b, c) for a, b, c in p], [tuple(range(len(p)))[::-1]], mm)
        q((u0, y + out, z - drop), (u1, y + out, z - drop), (u1, y, z), (u0, y, z)); q((u0, y + out, z - drop - val), (u1, y + out, z - drop - val), (u1, y + out, z - drop), (u0, y + out, z - drop))
        if sides: q((u0, y, z - drop), (u0, y + out, z - drop), (u0, y, z)); q((u1, y + out, z - drop), (u1, y, z - drop), (u1, y, z))
        if not isinstance(m, tuple): s.box(u0, u1, y, y + out - .02, z - drop - val, z - drop - val + .04, (.12, .09, .07), 0)
        if snow: L = math.hypot(out, drop); snow_slab(s.col, s.T((u0 + u1) / 2, y + out / 2, z - drop / 2) @ Matrix.Rotation(math.atan2(drop, out), 4, 'X'), u1 - u0 - .06, L * .95, snow, .07, s.seed + u0, .02); icicles(s.col, s.P(u0, y + out, z - drop - val), s.P(u1, y + out, z - drop - val), 3, .3)
    def outline(s, pts, colors=GOLD, step=.2, r=.019, y=.12):
        P = []; 
        for (u0, z0), (u1, z1) in zip(pts, pts[1:]): n = max(1, int(math.hypot(u1 - u0, z1 - z0) / step)); P += [s.P(u0 + (u1 - u0) * i / n, y, z0 + (z1 - z0) * i / n) for i in range(n)]
        bulbs(s.col, P, colors, r)
    def shell(s, h, dep, m='red', roof=True, chim=None):
        """Side walls, back and a snow-loaded roof, all visible from the air."""
        m = Mt(m); e = .003; hw = s.w / 2 - e      # surfaces that share a plane render black, so nothing here is flush with the front wall, the deck or the neighbour
        s.b.box(-hw, -hw + .25, -dep, -.3 - e, 0, h - e, m, 0); s.b.box(hw - .25, hw, -dep, -.3 - e, 0, h - e, m, 0); s.b.box(-hw + e, hw - e, -dep - .2, -dep - e, 0, h - 2 * e, m, 0); s.b.box(-hw + .25 + e, hw - .25 - e, -dep, -.3 - e, h - .62, h - .5, plain((.1, .1, .1), .9), 0)
        if roof: snow_slab(s.col, s.T(s.w / 2, -dep / 2 - .15, h - .5), s.w - .5, dep - .3, .42, .3, s.seed, 0)
    def done(s): s.b.finish()

def interior(f, x0, x1, z0, z1, kind):
    b, col, M = f.b, f.col, f.M
    if f.lod or kind == 'lit':
        c = plain(R.choice([(.55, .36, .2), (.5, .42, .3), (.42, .3, .2)]), .8); b.box(x0, x1, -3.3, -3.25, 0, z1, c, 0); b.box(x0, x1, -3.3, -.3, 0, .05, c, 0); b.box(x0, x1, -3.3, -.3, z1, z1 + .05, c, 0)
        for i in range(int((x1 - x0) / .5)): h = R.uniform(.6, 1.5); x = x0 + .25 + i * .5; b.box(x - .17, x + .17, -2.2, -1.9, .05, z0 + h, plain(R.choice([(.3, .05, .04), (.06, .12, .2), (.5, .4, .25), (.08, .16, .08)]), .7), .02)
        light(col, M @ Vector(((x0 + x1) / 2, -1.5, z1 - .1)), 95 * (x1 - x0), (x1 - x0) * .7, (1, .62, .32), sy=1.4); return
    if kind in ('cafe', 'books', 'bakery', 'gifts', 'wine'): street.interior(b, col, x0, x1, z0, z1, 2.6, kind, M); return
    wall = scanmat(R.choice(['weathered_plank_siding', 'dark_wooden_planks']), R.choice([(.6, .42, .26), (.5, .36, .24), (.62, .56, .46)])); D = -3.4; b.box(x0 - .04, x1 + .04, D, D + .04, 0, z1, wall, 0); b.box(x0 - .04, x0, D, -.2, 0, z1, wall, 0); b.box(x1, x1 + .04, D, -.2, 0, z1, wall, 0); b.box(x0, x1, D, -.2, 0, .04, scanmat('dark_wooden_planks'), 0); b.box(x0, x1, D, -.2, z1, z1 + .04, plain((.55, .5, .42), .8), 0); w = x1 - x0
    wd = scanmat('wood_table_001'); b.box(x0, x1, -.85, -.12, z0 - .12, z0 - .05, wd); C = [(.35, .03, .03), (.03, .08, .2), (.05, .18, .1), (.6, .42, .16), (.1, .1, .11), (.65, .6, .52), (.32, .14, .06), (.12, .28, .4)]
    def coat(x, y, z, s=1.): 
        c = scanmat(R.choice(['knitted_fleece', 'poly_wool_herringbone']), R.choice(C), keep=.1)
        def pr(q): n = len(q); V = [(x + a * s, y + t, z + h * s) for t in (-.07, .07) for a, h in q]; b.mesh(V, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)][::-1], c, .025)
        pr([(-.2, 0), (.2, 0), (.23, .55), (.24, .68), (.08, .74), (-.08, .74), (-.24, .68), (-.23, .55)]); pr([(.36, .1), (.45, .14), (.27, .69), (.2, .6)]); pr([(-.45, .14), (-.36, .1), (-.2, .6), (-.27, .69)])
    def hat(x, y, z): c = plain(R.choice([(.32, .2, .1), (.08, .06, .05), (.6, .5, .36), (.2, .1, .05)]), .8); P = [(.0, .13), (.075, .13), (.09, .1), (.1, .02), (.19, .0), (.2, .008)]; V = [(x + r * math.cos(a * PI / 9), y + r * 1.15 * math.sin(a * PI / 9), z + h + (.05 * math.cos(a * PI / 9) ** 2 if r > .15 else 0)) for r, h in P for a in range(18)]; b.mesh(V, [(k * 18 + a, k * 18 + (a + 1) % 18, k * 18 + 18 + (a + 1) % 18, k * 18 + 18 + a) for k in range(5) for a in range(18)], c)
    def boot(x, y, z): 
        c = plain(R.choice([(.25, .1, .04), (.06, .04, .03), (.4, .2, .08)]), .35, coat=.3); q = [(0, 0), (.09, 0), (.1, .03), (.27, .0), (.3, .04), (.27, .1), (.13, .16), (.12, .36), (-.02, .36), (0, .14)]; n = len(q); V = [(x + t, y + a, z + h) for t in (-.045, .045) for a, h in q]; b.mesh(V, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], c, .02)
    def pic(x, y, z, a, h):
        se = R.random() * 90; m = mat(f'pic{int(se)}', lambda N: N.out(principled(N, Base_Color=N.n('ValToRGB', Fac=N.m('ADD', N.n('SeparateXYZ', Vector=N.n('UVMap').outputs[0]).outputs[1], N.m('MULTIPLY', N.m('SUBTRACT', N.noise(3.1 + se % 3, 6, .6), .5), .9))).outputs[0] if False else N.mix(N.step(N.m('ADD', N.n('SeparateXYZ', Vector=N.n('UVMap').outputs[0]).outputs[1], N.m('MULTIPLY', N.m('SUBTRACT', N.noise(2 + se % 3, 6, .6), .5), .8)), .35, .6), (.08 + se / 400, .13, .12, 1), (.75, .5 + se / 300, .35, 1)), Roughness=.5)))
        b.box(x - a / 2 - .05, x + a / 2 + .05, y - .03, y, z - .05, z + h + .05, plain((.1, .06, .03), .4)); b.quad([(x + a / 2, y + .004, z), (x - a / 2, y + .004, z), (x - a / 2, y + .004, z + h), (x + a / 2, y + .004, z + h)], m)
    if kind == 'gallery':
        x = x0 + .7
        while x < x1 - .5: a = R.uniform(.7, 1.3); pic(min(x, x1 - a / 2 - .1), D + .08, 1.1, a, R.uniform(.7, 1.1)); x += a + .5
        for i in range(max(1, int(w / 1.4))): pic(x0 + w * (i + .5) / max(1, int(w / 1.4)), -.5, z0, R.uniform(.6, .9), R.uniform(.5, .8))
    elif kind in ('clothes', 'west', 'ski'):
        for k in range(2): b.box(x0 + .15, x1 - .15, D + .38, D + .41, 1.15 + k * 1.05, 1.18 + k * 1.05, plain((.5, .5, .5), .3, 1)); [coat(x0 + .4 + i * .17, D + .4, .42 + k * 1.05, .92) if False else b.box(x0 + .3 + i * .1, x0 + .37 + i * .1, D + .12, D + .6, .5 + k * 1.05, 1.13 + k * 1.05, scanmat('knitted_fleece', C[(i // 3 + k * 2 + f.seed) % 8], keep=.1), .02) for i in range(int((w - .6) / .1))]
        n = max(1, int(w / .95))
        for i in range(n):
            x = x0 + w * (i + .5) / n; coat(x, -.5, z0 + .5, 1.0); b.box(x - .012, x + .012, -.51, -.49, z0 - .05, z0 + (1.47 if kind == 'west' else .55), plain((.1, .1, .1), .4, .8), 0)
            if kind == 'west': hat(x, -.5, z0 + 1.36); boot(x - .34, -.42, z0 - .05); boot(x - .22, -.42, z0 - .05); hat(x + .36, -.4, z0 - .055)
            if kind == 'ski':
                for q in (0, .11): c = R.choice(C); b.box(x + .38 + q, x + .46 + q, -.3, -.285, z0 - .05, min(z1 - .1, z0 + 1.75), plain(c, .15, coat=.6), .004)
    elif kind == 'bar':
        b.box(x0 + .3, x1 - .3, D + 1.0, D + 1.5, .04, 1.1, scanmat('dark_wooden_planks', (.3, .16, .08))); bt = list(lib('wine_bottles_01').values())
        for k in range(3): b.box(x0 + .2, x1 - .2, D + .04, D + .3, 1.3 + k * .42, 1.33 + k * .42, wd); [put(col, R.choice(bt), M @ TRS(x0 + .3 + i * .13, D + .17, 1.33 + k * .42) @ Matrix.Translation(-Vector(R.choice(bt).bound_box[0])) if False else M @ TRS(x0 + .3 + i * .13, D + .17, 1.33 + k * .42)) for i in range(0)]; bulbs(col, [M @ Vector((x0 + .3 + i * .16, D + .12, 1.42 + k * .42 + R.random() * .08)) for i in range(int((w - .6) / .16))], [(1, .5, .12), (.3, .9, .35), (1, .75, .4), (.9, .15, .05)], .03)
        for i in range(max(1, int(w / 1.5))): x = x0 + w * (i + .5) / max(1, int(w / 1.5)); b.box(x - .35, x + .35, -1.3, -.6, .72, .76, wd); b.box(x - .03, x + .03, -.98, -.92, 0, .72, plain((.05, .05, .05), .4)); bulbs(col, [M @ Vector((x, -.95, .84))], [(1, .55, .2)], .035)
    elif kind == 'candy':
        for k in range(5):
            b.box(x0 + .1, x1 - .1, D + .05, D + .4, .4 + k * .42, .43 + k * .42, wd)
            for i in range(int((w - .3) / .26)): b.box(x0 + .18 + i * .26, x0 + .38 + i * .26, D + .12, D + .36, .43 + k * .42, .66 + k * .42, plain(R.choice([(.8, .05, .1), (.95, .5, .05), (.1, .5, .8), (.9, .8, .1), (.2, .6, .2), (.8, .2, .6)]), .15, coat=.8), .03)
        for i in range(int(w / .4)): x = x0 + .25 + i * .4; b.box(x - .1, x + .1, -.5, -.3, z0 - .05, z0 + R.uniform(.12, .4), plain(R.choice([(.8, .05, .08), (.9, .86, .8), (.1, .4, .2)]), .2, coat=.8), .02)
    light(col, M @ Vector(((x0 + x1) / 2, -1.6, z1 - .1)), 95 * w, w * .7, (1, .64, .34), sy=1.6)
    if kind != 'bar': bulbs(col, [M @ Vector((x0 + .1 + i * .16, -.16, z1 - .12 - .05 * math.sin(i * .9))) for i in range(int((w - .1) / .16))], GOLD, .011)
