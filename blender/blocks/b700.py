"""700 block of Lincoln Avenue. Dimensions were measured off the survey photographs against the known frontages."""
import zlib
from facade import *
from facade import interior as furnish

# ---- colours and materials (linear) ----
TEAL, GREEN, PURPLE, BROWN, BARN, CREAM, SILVER, BLACK = (.022, .115, .115), (.005, .085, .052), (.20, .058, .115), (.075, .03, .024), (.23, .055, .04), (.70, .64, .52), (.42, .43, .44), (.012, .012, .013)
rb = lambda: scanmat('red_brick_03', (.46, .185, .085), scale=1.02, bump=1., dist=.012, keep=.35)            # neat red-orange brick
orb = lambda: scanmat('brick_wall_006', (.56, .11, .04), scale=1.9, bump=1., dist=.018, keep=.35)         # brick washed in orange-red paint
old = lambda: scanmat('brick_wall_006', (.60, .36, .25), scale=1.88, bump=1., dist=.02, keep=.45)         # Pioneer's rough common brick
blond = lambda: scanmat('brick_wall_12', (.74, .64, .47), scale=1.25, bump=1., dist=.02, keep=.15)
wire = lambda: scanmat('brick_wall_12', (.47, .335, .205), scale=1.2, bump=1., dist=.02, keep=.2)
buff = lambda: scanmat('yellow_brick', (.68, .50, .29), scale=1.75, bump=1., dist=.018, keep=.35)
rock = lambda: scanmat('stone_wall', (.36, .32, .27), scale=.9, bump=1., dist=.1, keep=.75)
honey = lambda: scanmat('wood_table_001', (.68, .36, .13), scale=1.02, bump=.5, keep=.3)
siding = lambda c, st: clap(c, st)
metal = lambda c, r=.35: plain(c, r, .75)
def pb(c): return scanmat('painted_brick', c, scale=1.04, bump=.8, dist=.009, keep=.08)
def warm():
    """Curtained lamplit room seen from the street; a cheap panel for windows far from the camera."""
    def f(N):
        g = N.n('NewGeometry').outputs['Position']; big = N.n('MapRange', i0=N.noise(.21, 1, .4, g), i1=.38, i2=.62, i3=.12, i4=1.).outputs[0]; fine = N.n('MapRange', i0=N.noise(.9, 2, .4, g), i1=.3, i2=.7, i3=.75, i4=1.).outputs[0]; N.out(N.n('Emission', Color=(1, .52, .22, 1), Strength=N.m('MULTIPLY', N.m('MULTIPLY', big, fine), 1.15)))
    m = mat('warmroom7', f); m.cycles.emission_sampling = 'NONE'; return m

def plainfont(o): o.data.font = bpy.data.curves.new('f', 'FONT').font; return o     # clean lower-case sans

def bold(o, k=.007): o.data.offset = k; return o     # thin display faces vanish at street distance
class Flush(Build):
    """Boxes grow by up to 2.4 mm depending on their material, so flush faces of different materials never fight for the same plane."""
    def box(s, x0, x1, y0, y1, z0, z1, m, bevel=.008): e = zlib.crc32(m.name.encode()) % 25 * 1e-4; super().box(x0 - e, x1 + e, y0 - e, y1 + e, z0 - e, z1 + e, m, bevel)

class G(F):
    """Facade frame with corner walls, set-back planes and the joinery this block needs."""
    def __init__(s, *a, **k): super().__init__(*a, **k); s.kids = []; s.b = Flush(s.col, s.b.name); s.b.M = s.M
    def kid(s, M, w): k = G.__new__(G); k.w, k.col, k.side, k.seed, k.M, k.kids = w, s.col, s.side, s.seed + 13 * (len(s.kids) + 1), s.M @ M, []; k.b = Flush(s.col, s.b.name + 'k'); k.b.M = k.M; s.kids.append(k); return k
    def back(s, y): return s.kid(Matrix.Translation((0, y, 0)), s.w)                       # parallel plane; y < 0 is further from the street
    def flank(s, right, dep): q = 1 if right else -1; return s.kid(Matrix.Translation((-q * s.w / 2, -dep / 2, 0)) @ Matrix.Rotation(q * PI / 2, 4, 'Z'), dep)   # side wall; right: u grows away from the street, left: towards it
    def done(s): [k.done() for k in s.kids]; s.b.finish()
    def ext(s, p, y0, y1, m, bv=0): n = len(p); s.b.mesh([(s.X(u), y, z) for y in (y0, y1) for u, z in p], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], Mt(m), bv)   # (u, z) outline, anticlockwise as seen
    def prism(s, p, z0, z1, m, bv=0): n = len(p); s.b.mesh([(s.X(u), y, z) for z in (z1, z0) for u, y in p], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], Mt(m), bv)  # plan outline: front left, front right, back right, back left
    def tile4(s, a, b, c, d, m, uv=((0, 0), (1, 0), (1, 1), (0, 1))): s.b.quad([(s.X(u), y, z) for u, y, z in (a, b, c, d)], m, uv)
    def pan(s, u0, y0, u1, y1, z0, z1, m=None): s.tile4((u0, y0, z0), (u1, y1, z0), (u1, y1, z1), (u0, y0, z1), m or glass())
    def rod(s, p, q, r, m, n=10, r1=None):
        p, q = (Vector((s.X(a[0]), a[1], a[2])) for a in (p, q)); d = (q - p).normalized(); e = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized(); f = d.cross(e); r1 = r if r1 is None else r1
        V = [c + (e * math.cos(2 * PI * i / n) + f * math.sin(2 * PI * i / n)) * k for c, k in ((p, r), (q, r1)) for i in range(n)]; s.b.mesh(V, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))], Mt(m), .012 if r > .08 else 0)
    def drift(s, u0, u1, y0, z0, y1, z1, h=.12, res=.07): snow_slab(s.col, s.T((u0 + u1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) @ Matrix.Rotation(math.atan2(z1 - z0, y0 - y1), 4, 'X'), u1 - u0, math.hypot(y0 - y1, z1 - z0), h, res, s.seed + u0, .02)
    def slant(s, u, y, z, a, t, size, font, color, em=.15): o = s.text(u, z, t, size, font, color, em=em, ext=.004); o.matrix_world = s.T(u, y, z) @ Matrix.Rotation(a, 4, 'X') @ Matrix.Translation((0, 0, .02)); return o
    def cap(s, u0, u1, z, m=SILVER, snow=True): s.cope(plain(m, .4, .5) if isinstance(m, tuple) else m, [(u0, z), (u1, z)], .07, .05, .38, snow)
    def walls(s, h, dep, m, skip='', roof=True):
        """Kit shell, leaving out a flank that is modelled separately."""
        m = Mt(m); hw = s.w / 2
        if 'L' not in skip: s.b.box(hw - .25, hw, -dep, -.29, 0, h, m, 0)
        if 'R' not in skip: s.b.box(-hw, -hw + .25, -dep, -.29, 0, h, m, 0)
        s.b.box(-hw, hw, -dep - .2, -dep, 0, h, m, 0); s.b.box(-hw + .25, hw - .25, -dep, -.28, h - .62, h - .5, plain((.1, .1, .1), .9), 0)
        if roof: snow_slab(s.col, s.T(s.w / 2, -dep / 2 - .15, h - .5), s.w - .5, dep - .3, .42, .3, s.seed, 0)
    def pane(s, u0, u1, z0, z1, m, cols=1, rows=(), y=-.13, fr=.06, bar=.035, room=1.3, lit=.7, curt=0, top=0, tc=0, sill=None, wall=(.55, .4, .26)):
        """Window set in an opening. rows: rail heights as fractions; top, tc: small lights above that fraction. lit None: painted glow instead of a lamp."""
        fm = Mt(m); w, h = u1 - u0, z1 - z0; [s.box(a, b, y - .05, y + .05, z0, z1, fm, .005) for a, b in ((u0, u0 + fr), (u1 - fr, u1))]; [s.box(u0 + fr, u1 - fr, y - .05, y + .05, a, b, fm, .005) for a, b in ((z0, z0 + fr), (z1 - fr, z1))]
        for i in range(1, cols): a = u0 + w * i / cols; s.box(a - bar, a + bar, y - .04, y + .04, z0, z1, fm, .004)
        for r in rows: s.box(u0, u1, y - .035, y + .035, z0 + h * r - bar * .8, z0 + h * r + bar * .8, fm, .004)
        for i in range(1, tc): a = u0 + w * i / tc; s.box(a - .012, a + .012, y - .02, y + .02, z0 + h * top, z1, fm, 0)
        s.pan(u0, y, u1, y, z0, z1)
        if sill: s.box(u0 - .1, u1 + .1, -.1, .08, z0 - .11, z0, sill, .01); s.drift(u0 - .06, u1 + .06, .06, z0, -.08, z0, .07, .04)
        if not room: return
        if lit is None: s.pan(u0 - .05, y - .3, u1 + .05, y - .3, z0 - .05, z1 + .05, warm())
        else:
            c = plain(wall, .9); a, b, d = u0 - .3, u1 + .3, y - room; s.box(a, b, d - .04, d, z0 - .4, z1 + .3, c, 0); s.box(a, a + .03, d, y - .17, z0 - .4, z1 + .3, c, 0); s.box(b - .03, b, d, y - .17, z0 - .4, z1 + .3, c, 0); s.box(a, b, d, y - .17, z1 + .3, z1 + .33, c, 0); s.box(a, b, d, y - .17, z0 - .43, z0 - .4, c, 0)
            if lit: light(s.col, s.P((u0 + u1) / 2, y - room * .6, z1 + .2), 42 * lit * w * h, w * .8, (1, R.uniform(.52, .62), R.uniform(.24, .32)), sy=.5)
        if curt:
            cl = R.choice([(.75, .66, .5), (.6, .5, .38), (.7, .7, .66)]); cm = mat(f'curtain{cl}', lambda N: N.out(N.n('MixShader', i0=.5, i1=N.n('BsdfDiffuse', Color=(*cl, 1)), i2=N.n('BsdfTranslucent', Color=(*cl, 1)))))
            for q in (0, 1):
                n = 20; V = [p for k in range(n + 1) for x in [(u0 + w * curt * k / n) if q == 0 else (u1 - w * curt * k / n)] for p in ((s.X(x), y - .16 + .025 * math.sin(k * 1.5), z0 - .1), (s.X(x), y - .16 + .025 * math.sin(k * 1.5), z1 + .05))]; s.b.mesh(V, [(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1) for k in range(n)], cm)
    def leaf(s, a, b, y, z1, m, bot=.32, rail=.1, oval=False):
        """One door leaf with its glass."""
        m = Mt(m); s.box(a, a + rail, y - .04, y + .01, bot + .004, z1 - rail - .004, m); s.box(b - rail, b, y - .04, y + .01, bot + .004, z1 - rail - .004, m); s.box(a, b, y - .04, y + .01, 0, bot, m); s.box(a, b, y - .04, y + .01, z1 - rail, z1, m); s.pan(a, y - .015, b, y - .015, bot, z1 - rail); s.box(b - rail * .7, b - rail * .4, y, y + .07, .92, 1.2, plain((.7, .5, .2), .25, 1), .004)
    def entry(s, a, b, z1, rec, c0, c1, n, frame, door, bulk, bz=.5, dz=2.15, y=-.08, solid=False, glow_=1.):
        """Deep recessed entrance: canted sides from the wall line (a, b) back to a row of n door leaves (c0, c1)."""
        fm, bm = Mt(frame), Mt(bulk); yb = y - rec; e = yb - 2.3; fl = scanmat('stone_brick_wall_001', (.3, .28, .26)); w0 = plain((.5, .34, .2), .8)
        s.prism([(a, y + .02), (b, y + .02), (c1, yb - .1), (c0, yb - .1)], -.1, .015, fl); s.prism([(a, y + .02), (b, y + .02), (c1, yb - .1), (c0, yb - .1)], z1 - .02, z1 + .04, fm)
        for p, q, fl_ in ((a, c0, 0), (b, c1, 1)):
            P, Q = ((p, y), (q, yb)) if not fl_ else ((q, yb), (p, y))
            if solid: s.tile4((*P, 0), (*Q, 0), (*Q, z1), (*P, z1), bm)
            else:
                s.tile4((*P, 0), (*Q, 0), (*Q, bz), (*P, bz), bm); s.pan(*P, *Q, bz, z1 - .02); k = 2 if rec > 1.5 else 1
                for i in range(k + 1): t = i / k; uu, yy = p + (q - p) * t, y + (yb - y) * t; s.box(uu - .035, uu + .035, yy - .035, yy + .035, 0, z1, fm, .006)
                s.rod((p, y, bz), (q, yb, bz), .035, fm, 6); s.rod((p, y, z1 - .08), (q, yb, z1 - .08), .05, fm, 6)
        w = (c1 - c0) / n; s.box(c0, c1, yb - .044, yb + .044, dz, dz + .1, fm, .006); s.box(c0, c1, yb - .044, yb + .044, z1 - .1, z1, fm, .006); s.pan(c0, yb, c1, yb, dz + .1, z1 - .1)
        for i in range(n + 1): u = c0 + w * i; s.box(u - .045, u + .045, yb - .05, yb + .05, 0, z1, fm, .006)
        for i in range(n): s.leaf(c0 + w * i + .045, c0 + w * (i + 1) - .045, yb, dz, door)
        s.box(a - .1, b + .1, e - .05, e, 0, z1, w0, 0); s.box(a - .1, b + .1, e, yb - .1, -.02, 0, plain((.3, .2, .12), .7), 0); s.box(a - .1, b + .1, e, yb - .06, z1 + .001, z1 + .04, plain((.5, .4, .3), .8), 0)
        s.stock(a + .1, b - .1, e, z1); [s.box(q, q + .03, e, y - .04, 0, z1, w0, 0) for q in ((a - .03, b) if not solid else ())]
        light(s.col, s.P((a + b) / 2, y - rec * .5, z1 - .1), 14 * (b - a) ** .5 * glow_, .5, (1, .62, .3)); light(s.col, s.P((c0 + c1) / 2, yb - 1.1, z1 - .15), 42 * (c1 - c0) * glow_, (c1 - c0) * .6, (1, .62, .3), sy=.8)
    def store(s, u0, u1, z1, segs, frame, bulk, kind='gifts', y=-.08, **k):
        """Kit storefront, with the sides of each doorway's back room closed so no night sky shows through the splayed glass."""
        super().store(u0, u1, z1, segs, frame, bulk, kind, y=y, **k); a, q = u0, (u1 - u0) / sum(map(abs, segs))
        for g in segs:
            c = a + abs(g) * q
            if g < 0: [s.box(x, x + .03, y - 3.4, y - .06, 0, z1, plain((.5, .34, .2), .8), 0) for x in (a - .03, c)]
            a = c
    def stock(s, a, b, y, z1):
        """Shelves of small goods along a back wall."""
        wd = scanmat('wood_table_001')
        for k in range(int((z1 - .7) / .45)):
            z = .55 + k * .45; s.box(a, b, y, y + .3, z - .03, z, wd, 0); u = a + .1
            while u < b - .15: q = R.uniform(.07, .2); s.box(u, u + q, y + .06, y + .26, z, z + R.uniform(.1, .32), plain(R.choice([(.26, .05, .04), (.05, .09, .15), (.45, .36, .22), (.07, .13, .07), (.55, .50, .42), (.2, .1, .05)]), .6), .006); u += q + R.uniform(.02, .16)
    def shopwin(s, u0, u1, z0, z1, m, kind, cols=1, rows=(), y=-.1, ceil=None): s.pane(u0, u1, z0, z1, m, cols, rows, y, room=0); furnish(s, s.X(u1) + .03, s.X(u0) - .03, z0, ceil or z1 + .1, kind)
    def oriel(s, u, w, z0, z1, out, m, roof, rise=.45, cant=.4, k=1., bars=2, goods=True):
        """Canted display bay hung on the wall under a little hipped roof."""
        a, b = u - w / 2, u + w / 2; fm = Mt(m); p = [(a + cant, out), (b - cant, out), (b, 0), (a, 0)]; big = lambda e: [(a + cant - e * .6, out + e), (b - cant + e * .6, out + e), (b + e, 0), (a - e, 0)]
        s.prism(big(.03), z0 - .16, z0, fm, .008); s.prism(big(.03), z1, z1 + .14, fm, .008); s.tile4((a, .005, z0), (b, .005, z0), (b, .005, z1), (a, .005, z1), plain((.5, .33, .18), .8))
        for q in p: s.box(q[0] - .04, q[0] + .04, q[1] - .05, q[1] + .03, z0, z1, fm, .006)
        s.pan(a + cant, out - .01, b - cant, out - .01, z0, z1); s.pan(a, 0, a + cant, out, z0, z1); s.pan(b - cant, out, b, 0, z0, z1); [s.box(x - .015, x + .015, out - .03, out + .01, z0, z1, fm, 0) for x in [a + cant + (w - 2 * cant) * i / bars for i in range(1, bars)]]
        q = big(.16); zt = z1 + .14; t = [(a + cant, 0), (b - cant, 0)]; V = [(*c, zt) for c in q] + [(*c, zt + rise) for c in t]; R3 = Mt(roof)
        for f in ((0, 1, 5, 4), (1, 2, 5), (3, 0, 4)): s.b.mesh([(s.X(V[i][0]), V[i][1], V[i][2]) for i in f], [tuple(range(len(f)))], R3)
        s.prism(q, zt - .03, zt, fm); s.drift(a + cant * .6, b - cant * .6, out + .1, zt + .03, .04, zt + rise, .1, .05); s.box(a + .1, b - .1, .02, .08, z0 - .7, z0 - .16, fm)
        if goods:
            for i in range(int((w - .5) / .3)): x = a + .4 + i * .3; h = R.uniform(.25, .75) * (z1 - z0) * .8; s.box(x - .11, x + .11, .1, min(.32, out - .1), z0, z0 + h, plain(R.choice([(.35, .03, .03), (.03, .08, .2), (.05, .18, .1), (.6, .42, .16), (.65, .6, .52)]), .7), .03)
        light(s.col, s.P(u, out * .5, z1 - .05), 20 * k, w * .5, (1, .62, .3), sy=.15)
    def rail(s, u0, u1, z0, z1, y, m=(.03, .03, .035), step=.12):
        m = plain(m, .45, .6); s.box(u0, u1, y - .02, y + .02, z1 - .04, z1, m); s.box(u0, u1, y - .015, y + .015, z0, z0 + .03, m); n = int((u1 - u0) / step); [s.box(u0 + (u1 - u0) * i / n - .007, u0 + (u1 - u0) * i / n + .007, y - .007, y + .007, z0, z1, m, 0) for i in range(n + 1)]; s.drift(u0, u1, y + .02, z1, y - .02, z1, .04, .04)
    def frame4(s, m, u0, u1, z0, z1, wd=.16, out=.045, y=0): [s.box(a, b, y - .02, y + out, c, d, m, .006) for a, b, c, d in ((u0, u1, z0, z0 + wd), (u0, u1, z1 - wd, z1), (u0, u0 + wd, z0 + wd, z1 - wd), (u1 - wd, u1, z0 + wd, z1 - wd))]

# ---- even side ----
def b744(col, z):
    """744, Straightline: blond brick with red accents, river-rock kick walls, deep green awning; long red brick flank on 8th."""
    f = G(col, -1, 609.9, 617.68, 13.9, z, '744'); w, h, D = f.w, 6.2, 43.3; f.walls(h, D, 'brown', 'L'); f.wall(blond(), 0, w, 0, h, [(.5, w - .5, 0, 2.98)])
    for a in (0, w - .5): f.box(a + .13, a + .37, -.05, .05, 0, 6.0, rb(), 0); f.box(a - .0, a + .5, -.05, .09, 0, .5, rock(), 0)
    for k in (0, .085): f.box(.4, w - .4, -.05, .035, 5.52 + k, 5.59 + k, 'red2')
    f.dent(rb(), 0, w, 6.02, 6.18, out=.03, step=.2, fill=.5); f.cap(-.02, w + .02, h, (.35, .37, .4))
    f.store(.5, w - .5, 2.98, [2.4, -1.95, 2.4], metal(SILVER), rock(), 'ski', bz=.55, tz=0, door=(.22, .09, .035), mull=3)
    f.board(w / 2, 2.62, 1.3, .5, (.012, .02, .016), y=-1.06, edge=(.6, .45, .1)); f.text(w / 2, 2.65, 'Straightline', .3, 'lob', (.95, .62, .08), y=-1.04, em=.3)
    out, dr, zt = 1.15, 1.42, 4.55; a = math.atan2(dr, out); f.awn(.35, w - .35, zt, dr, out, GREEN, .2, True, 0); f.drift(.42, w - .42, .4, zt - .4 * dr / out + .02, .04, zt, .11)
    Y = (1, .58, .03); at = lambda t: (.02 + out * t, zt - dr * t); f.slant(w / 2 - .1, *at(.60), a, 'Straightline', 1.0, 'lob', Y); f.slant(w / 2 + 1.05, *at(.86), a, 'OUTDOOR SPORTS', .27, 'sans', Y)
    for u in (1.65, w - 1.65): f.text(u, 2.05, 'Straightline', .24, 'lob', (1, .6, .05), y=-.06, em=.3)
    icicles(col, f.P(.4, 1.18, zt - dr - .2), f.P(w - .4, 1.18, zt - dr - .2), 3, .25)
    s = f.flank(False, D); s.wall(rb(), 0, D - .3, 0, h, [], t=.25); s.box(0, D - .3, -.1, .06, 0, .45, 'concrete'); s.dent('blond', 0, D - .3, 6.02, 6.18, out=.03, step=.2, fill=.5); s.cap(0, D - .3, h, (.35, .37, .4)); P = (D - .6) / 7
    for i in range(8): s.box(.05 + i * P, .55 + i * P, -.05, .11, 0, 5.85, rb(), 0)
    for i in (1, 3, 4, 6): u = .3 + P * (i + .5); s.oriel(u, 2.7, 1.0, 2.6, .55, (.13, .07, .035), 'shake', k=1.2)
    for i, aw in ((5, 1), (2, 0)):
        u = .3 + P * (i + .5); s.ring(rock(), u - .62, u + .62, 2.05, .6, .38, .09); [s.box(q - .19, q + .19, -.05, .09, 0, 2.05, rock()) for q in (u - .81, u + .81)]; s.box(u - .62, u + .62, -.05, .015, 0, 2.65, (.20, .085, .03)); [s.box(u + q - .2, u + q + .2, .01, .035, z0, z1, (.24, .11, .04)) for q in (-.29, .29) for z0, z1 in ((.25, 1.0), (1.15, 2.0))]
        if aw: s.awn(u - 1.1, u + 1.1, 3.75, .7, .95, GREEN, .18)
        light(col, s.P(u, .55, 2.7), 14, .2, (1, .62, .3))
    f.done()

def b740(col, z):
    """740, The Shack Cafe: log-framed gable porch, waney-edge siding, river rock and teal trim behind."""
    f = G(col, -1, 617.7, 625.3, 13.9, z, '740'); w, h = f.w, 4.55; f.walls(h, 29.8, 'brown'); H = honey(); dk = siding((.115, .045, .02), .2); lap = siding((.50, .27, .11), .27)
    f.wall(lap, 0, w, 3.12, h, [], y=-.42, t=.16); f.box(0, w, -.62, -.38, h - .02, h + .07, (.05, .035, .03)); f.drift(0, w, -.36, h + .07, -.62, h + .07, .15); f.box(0, w, -3.1, -.42, 3.08, 3.13, scanmat('dark_wooden_planks', (.34, .19, .09)), 0); f.box(0, w, -3.0, .0, -.05, .02, 'concrete', 0)
    for a, b in ((0, .14), (w - .14, w)): f.box(a, b, -3.0, -.42, 0, 3.1, dk, 0); f.box(a, b, -.44, -.3, 0, 3.12, TEAL)
    g = f.back(-3.0); T = paint(TEAL); hs = [(.75, 1.4, .95, 2.2), (4.05, 4.72, .95, 2.2), (5.2, 6.1, 0, 2.25), (6.45, 7.1, .95, 2.2)]; g.wall(dk, 0, w, 0, 3.1, hs, t=.2); [g.box(a, b, -.05, .1, 0, .82, rock(), 0) for a, b in ((.1, 5.1), (6.2, w - .1))]
    for a, b, c, d in hs:
        if c: g.pane(a, b, c, d, T, 1, y=-.04, fr=.09, room=1.4, lit=1.1)
    g.leaf(5.2, 6.1, -.05, 2.25, T, .8); g.pan(5.1, -.6, 6.2, -.6, 0, 2.4, warm()); [g.box(q, q + .02, -.6, -.2, 0, 2.4, (.5, .36, .22), 0) for q in (5.1, 6.18)]; g.box(5.1, 6.2, -1.6, -1.55, 0, 2.4, (.5, .36, .22), 0); g.box(5.1, 5.2, -.1, .06, 0, 3.1, T); g.box(4.93, 5.12, -.02, .1, 0, 3.1, T); g.text(5.02, 2.0, '7', .13, 'sans', (.9, .9, .85), y=.11); g.text(5.02, 1.86, '4', .13, 'sans', (.9, .9, .85), y=.11); g.text(5.02, 1.72, '0', .13, 'sans', (.9, .9, .85), y=.11); g.box(.14, w - .14, -.02, .05, 2.3, 2.4, T)
    g.oriel(2.7, 2.1, .92, 2.12, .55, T, 'shake2', .42, bars=3, k=1.6); g.text(2.7, 1.7, 'OPEN', .18, 'sans', (1, .1, .04), y=.58, em=9)
    for u in (1.7, 3.8, 5.9): light(col, f.P(u, -1.7, 3.0), 24, .25, (1, .6, .28)); bulbs(col, [f.P(u, -1.7, 2.98)], [(1, .66, .32)], .05)
    # log porch gable
    c, hw, pk, k = 3.75, 2.42, 4.62, .455; ev = pk - hw * k; f.ext([(c - hw, 3.12), (c + hw, 3.12), (c + hw, ev), (c, pk), (c - hw, ev)], -.36, -.41, siding((.10, .04, .018), .2)); a = math.atan(k)
    for q in (-1, 1):
        e = lambda u0, u1, d0, d1: [(c + q * u, pk - u * k - d) for u, d in ((u0, d1), (u1, d1), (u1, d0), (u0, d0))][::q]
        f.ext(e(0, hw + .1, 0, .07), .42, -.42, (.07, .05, .04)); f.ext(e(0, hw + .04, .07, .32), .38, .31, H, .008); f.ext(e(0, hw, .07, .11), .32, -.38, scanmat('dark_wooden_planks', (.36, .2, .1)))
        L = math.hypot(hw + .1, (hw + .1) * k); snow_slab(col, f.T(c + q * (hw + .1) / 2, 0, pk - (hw + .1) / 2 * k) @ Matrix.Rotation(q * a, 4, 'Y'), L - .02, .82, .2, .06, f.seed + q); f.rod((c + q * 2.05, .44, pk - 2.05 * k - .30), (c + q * 2.05, -.4, pk - 2.05 * k - .30), .14, H, 14); f.rod((c + q * 1.7, .04, -.02), (c + q * 1.7, .04, 2.9), .2, H, 16, .175); f.rod((c + q * 1.7, .1, 2.45), (c + q * 1.05, .1, 2.92), .06, H, 8)
        icicles(col, f.P(c + q * (hw + .05) - .05, .4, ev - .1), f.P(c + q * (hw - .6) - .05, .4, ev + .16), 6, .3)
    f.rod((c, .5, pk - .33), (c, -.4, pk - .33), .16, H, 14); f.rod((c - 2.35, .04, 3.02), (c + 2.35, .04, 3.02), .16, H, 16)
    f.outline([(c - hw, ev - .06), (c, pk - .06), (c + hw, ev - .06)], y=.45, step=.22)
    # sign: black arched board with a painted valley, and the strip below
    W = (.86, .82, .7); f.board(c, 3.55, 1.7, .82, BLACK, 'arch', y=.32, edge=W); f.board(c, 3.42, 1.25, .46, (.10, .30, .62), 'arch', y=.335, edge=W); f.ext([(c - .5, 3.32), (c + .5, 3.32), (c + .3, 3.42), (c + .02, 3.56), (c - .25, 3.4)], .342, .33, plain((.55, .6, .7), .5)); f.box(c - .61, c + .61, .33, .345, 3.2, 3.33, (.10, .24, .06), 0)
    for i, ch in enumerate('The Shack Café'): t = (i - 6.5) * .118; o = f.text(c + .74 * math.sin(t * 1.35), 3.42 + .40 * math.cos(t * 1.2) - .02, ch, .15, 'serif', W, y=.335, em=.2); o.matrix_world = o.matrix_world @ Matrix.Rotation(-t * .8, 4, 'Z')
    f.board(c, 2.98, 2.35, .24, BLACK, y=.27, edge=W); f.text(c, 2.98, 'Specializing in Breakfast & Lunch', .155, 'serif', W, y=.28, em=.2)
    f.goose(c, 3.98, out=.8, c=TEAL, on=22); f.rod((c, -.1, pk), (c, -.1, pk + 1.15), .014, (.05, .14, .12), 6); f.rod((c - .5, -.1, pk + .72), (c + .5, -.1, pk + .72), .009, (.05, .14, .12), 6); [f.text(c + q, pk + .8, t, .15, 'old', (.05, .14, .12), y=-.1) for q, t in ((-.52, 'N'), (-.3, 'W'), (.3, 'E'), (.52, 'S'))]; f.done()

def b738(col, z):
    """738, Johnny B. Good's Diner: pale painted brick, rosette beam, red-striped posts, big white diamond sign."""
    f = G(col, -1, 625.3, 632.9, 13.9, z, '738'); w, h = f.w, 5.6; GY = pb((.60, .60, .56)); GP = paint((.55, .55, .52)); RD = paint((.36, .05, .03)); f.walls(h, 20.1, 'whitebrick')
    f.wall(GY, 0, w, 0, h, [(.53, 7.1, 0, 3.4)]); f.box(0, .5, -.05, .045, 0, h - .1, GY, 0); f.box(w - .34, w, -.05, .045, 0, 3.4, GY, 0)
    for k in (0, .09, .18): f.box(.5, w - .3, -.05, .03 + k * .15, 4.36 + k, 4.40 + k, GY)
    f.box(.5, w - .3, -.1, .06, 3.4, 3.68, GP); f.box(.5, w - .3, -.1, .09, 3.66, 3.71, GP); f.box(.5, w - .3, -.1, .09, 3.38, 3.42, GP)
    for u in (1.0, 2.95, 4.88, 6.7): f.rod((u, .05, 3.54), (u, .10, 3.54), .075, (.42, .05, .03), 12); f.rod((u, .1, 3.54), (u, .12, 3.54), .035, (.6, .1, .05), 8)
    f.box(-.02, w + .02, -.34, .07, h, h + .11, (.02, .022, .026)); snow_slab(col, f.T(w / 2, -.13, h + .11), w, .4, .2, .06, f.seed)
    for u in (.70, 2.10, 4.63, 5.86): f.box(u - .15, u + .15, -.2, .0, 0, 3.4, GP); f.box(u - .055, u + .055, -.05, .03, .1, 3.32, RD)
    f.pane(.85, 1.95, 1.05, 3.38, RD, 1, (.42, .63), y=-.1, room=0); f.pane(2.25, 4.48, .9, 3.38, RD, 1, (.67,), y=-.1, room=0); f.pane(4.78, 5.71, .9, 3.38, RD, 1, (.67,), y=-.1, room=0); furnish(f, f.X(5.75), f.X(.8), .95, 3.45, 'bar'); f.box(.85, 1.95, -.2, .02, .92, 1.05, RD)
    tl = plain((.015, .015, .018), .2, coat=.6); gr = plain((.35, .35, .34), .6)
    for a, b, t in ((.85, 1.95, .92), (2.25, 4.48, .9), (4.78, 5.71, .9)):
        f.box(a, b, -.2, -.02, .14, t, tl, 0); f.box(a, b, -.2, .02, 0, .14, 'red2', 0); f.box(a, b, -.2, .04, t - .04, t, GP); n = round((b - a) / .13); [f.box(a + (b - a) * i / n - .004, a + (b - a) * i / n + .004, -.03, -.017, .14, t, gr, 0) for i in range(1, n)]; [f.box(a, b, -.03, -.017, q - .004, q + .004, gr, 0) for q in (.27, .40, .53, .66, .79)]; m = (a + b) / 2; f.ext([(m, .36), (m + .12, .48), (m, .60), (m - .12, .48)], -.005, -.03, plain((.8, .8, .78), .3))
    f.box(6.01, 7.1, -.3, -.12, 0, 3.4, GP); f.box(6.08, 7.03, -.14, -.09, 0, 2.12, RD); f.box(6.13, 6.98, -.12, -.07, 0, 2.07, GP); n = 24; ov = lambda k: [(6.555 + .23 * k * math.copysign(abs(math.cos(a * 2 * PI / n)) ** .6, math.cos(a * 2 * PI / n)), 1.22 + .68 * (k if k == 1 else 1.06) * math.copysign(abs(math.sin(a * 2 * PI / n)) ** .75, math.sin(a * 2 * PI / n))) for a in range(n)]
    f.ext(ov(1.2), -.055, -.1, RD); f.ext(ov(1.0), -.045, -.1, warm()); f.box(6.88, 6.92, -.07, .0, .95, 1.15, metal((.6, .45, .2)))
    f.awn(5.98, 7.14, 3.15, .62, .6, BLACK, .2, snow=0); f.drift(6.02, 7.1, .2, 2.97, .04, 3.15, .08, .05); f.text(6.56, 2.43, '738 LINCOLN', .15, 'sans', (.85, .85, .82), y=.635, em=.15)
    f.board(4.0, 4.72, 1.95, 1.95, (.02, .02, .022), 'diamond', y=.2, edge=(.02, .02, .022), t=.24); f.board(4.0, 4.72, 1.72, 1.72, (.82, .82, .80), 'diamond', y=.225, edge=(.82, .82, .80)); bold(f.text(4.0, 4.90, "JOHNNY B. GOOD'S", .175, 'deco', BLACK, y=.23), .0025); bold(f.text(4.0, 4.70, 'DINER', .15, 'deco', BLACK, y=.23), .0025)
    for p, q in (((-.34, 0), (0, .34)), ((0, .34), (.34, 0)), ((.34, 0), (0, -.34)), ((0, -.34), (-.34, 0))): f.rod((4 + p[0], .226, 4.60 + p[1] * .9), (4 + q[0], .226, 4.60 + q[1] * .9), .005, BLACK, 4) if p[1] + q[1] < 0 else 0
    f.goose(4.0, 5.75, out=.95, c=BLACK, on=30)
    Wt = (.30, .012, .012); bold(f.text(3.37, 2.32, "JOHNNY B. GOOD'S", .2, 'deco', Wt, y=-.05), .005); bold(f.text(3.37, 1.32, 'BREAKFAST  LUNCH  DINNER', .15, 'deco', Wt, y=-.05), .005); f.text(3.37, 1.95, 'OPEN', .2, 'sans', (1, .06, .03), y=-.05, em=10); [f.rod((3.37 + a, -.05, 1.95 + b), (3.37 + c, -.05, 1.95 + d), .01, glow((.15, .3, 1), 6), 6) for a, b, c, d in ((-.26, -.14, .26, -.14), (-.26, .14, .26, .14), (-.26, -.14, -.26, .14), (.26, -.14, .26, .14))]
    C = [(3.37 + .3 * math.cos(a * PI / 12), 2.95 + .3 * math.sin(a * PI / 12)) for a in range(25)]; [f.rod((p[0], -.055, p[1]), (q[0], -.055, q[1]), .012, glow((1, .05, .03), 6), 6) for p, q in zip(C, C[1:])]
    f.outline([(.5, 3.76), (w - .3, 3.76)], y=.1, colors=[(1, .62, .25), (1, .08, .04)], step=.22); f.done()

def b734(col, z):
    """734, Barnum Building, now Ruby Jane: two storeys, deep cornice, plum paint and a recessed upper balcony."""
    f = G(col, -1, 632.9, 641.0, 13.9, z, '734'); w, h = f.w, 8.9; f.walls(h - .1, 25.8, 'orange'); PL, BR, CR = pb(PURPLE), pb(BROWN), paint(CREAM); PS = siding(PURPLE, .14)
    f.wall(PL, 0, w, 7.1, h - .15); f.wall(PS, .22, w - .52, 2.95, 4.0); f.box(0, w, -.3, .10, 6.78, 7.1, BROWN); f.box(0, w, -.3, .14, 7.06, 7.14, (.16, .18, .16)); f.box(0, w, -1.4, .10, 3.98, 4.3, BROWN); f.box(-.01, w + .01, -1.4, .15, 4.24, 4.32, (.13, .055, .045))
    for a, b in ((0, .22), (w - .52, w)): f.wall(BR, a, b, 0, 6.8); [f.box(a - .0, b, -.05, .07, q, q + .16, scanmat('sandstone_blocks_05', (.12, .07, .055), scale=.62, bump=1., dist=.03, keep=.1)) for q in (1.85, 3.5)]
    # upper balcony, 1.1 m deep
    g = f.back(-1.1); hs = [(1.0, 2.35, 4.75, 6.5), (3.3, 4.3, 4.3, 6.6), (5.05, 6.4, 4.75, 6.5)]; cs = siding((.60, .59, .50), .16); g.wall(cs, .1, w - .3, 4.2, 6.85, hs, t=.2)
    for q in (0, 2): a, b, c, d = hs[q]; g.pane(a, b, c, d, paint((.10, .028, .03)), 1, y=-.03, fr=.13, lit=.5, curt=.22)
    g.box(3.24, 4.36, -.06, .05, 4.3, 6.68, paint((.10, .028, .03))); k = g.back(.05); k.box(3.36, 4.24, 0, .03, 4.32, 6.5, (.17, .03, .03)); k.pan(3.5, .035, 4.1, .035, 5.0, 6.3, warm()); k.pan(3.5, .045, 4.1, .045, 5.0, 6.3)
    for u in (.24, w - .52): f.box(u - .03, u + .03, -1.1, -.03, 4.2, 6.85, cs, 0)
    f.box(0, w, -1.2, -.02, 6.76, 6.8, (.5, .48, .4), 0); f.drift(.25, w - .55, .08, 4.32, -1.05, 4.32, .1); f.rail(.24, w - .54, 4.42, 5.3, .02); light(col, f.P(w / 2, -.6, 6.7), 30, .3, (1, .6, .28))
    # shop
    f.store(.22, 6.45, 2.9, [2.3, -1.65, 2.3], CR, 'red2', 'clothes', bz=.78, tz=0, mull=.8, door=(.17, .03, .025)); f.box(6.4, 6.62, -.3, .06, 0, 2.95, BR); f.box(7.4, 7.5, -.3, .03, 0, 2.95, BR); d = f.back(-.35); d.leaf(6.62, 7.42, 0, 2.08, (.17, .03, .025)); d.box(6.6, 7.44, -.05, .02, 2.08, 2.2, BROWN); d.box(6.6, 7.44, -.05, .0, 2.2, 2.95, PURPLE); d.pan(6.6, -.5, 7.44, -.5, 0, 2.1, warm()); f.box(6.55, 7.5, -.38, 0, -.02, .02, 'concrete', 0)
    f.box(.0, w, -.05, .07, 2.88, 2.98, CREAM); f.board(3.3, 3.48, 3.0, .66, (.09, .02, .035), y=.09, edge=(.62, .5, .3)); f.text(3.3, 3.47, 'Ruby Jane', .5, 'script', (.95, .86, .66), y=.10, em=.3); [f.goose(u, 3.78, on=20, out=.55, drop=.2) for u in (2.3, 4.3)]
    # cornice between big end consoles
    f.box(0, w, -.3, .06, 7.86, 7.95, CREAM); a, b = .36, w - .36
    for z0, z1, o, c in ((8.32, 8.40, .10, (.40, .42, .36)), (8.40, 8.52, .2, BROWN), (8.52, 8.58, .24, (.40, .42, .36)), (8.58, 8.78, .34, (.035, .018, .014)), (8.78, 8.88, .42, BROWN)): f.box(a, b, -.3, o, z0, z1, c)
    f.dent((.45, .47, .40), a, b, 8.41, 8.50, .2, .035, .13, .55); f.box(-.03, w + .03, -.34, .48, 8.88, 8.96, PURPLE); snow_slab(col, f.T(w / 2, .06, 8.96), w + .04, .82, .24, .06, f.seed); icicles(col, f.P(0, .46, 8.88), f.P(w, .46, 8.88), 4, .35)
    for a in (0, w - .36):
        f.box(a, a + .36, -.3, .44, 8.62, 8.88, PURPLE); f.box(a, a + .36, -.3, .34, 8.36, 8.62, BROWN); f.box(a, a + .36, -.3, .24, 7.95, 8.36, BROWN); f.box(a - .02, a + .38, -.3, .3, 7.78, 7.88, BROWN); f.box(a + .05, a + .31, .22, .27, 8.05, 8.26, (.36, .40, .35)); [f.box(a + .06 + i * .1, a + .12 + i * .1, .32, .37, 8.42, 8.56, (.42, .44, .38)) for i in range(3)]
    f.outline([(.02, 8.86), (w - .02, 8.86)], y=.5, step=.2); f.done()

def b730(col, z):
    """730, Boggs Building: one long storey of red brick with a raised centre, stone name panel and three recessed shops."""
    f = G(col, -1, 641.0, 663.7, 13.9, z, '730'); w, h, hc, zt = f.w, 6.9, 7.5, 3.72; B = rb(); f.walls(h, 36, B); op = [(.67, 2.3), (3.06, 9.3), (10.0, 13.55), (14.35, 15.8), (16.4, 18.1), (18.72, 20.05), (20.75, 22.1)]
    f.wall(B, 0, w, 0, h, [(a, b, 0, zt) for a, b in op]); f.wall(B, 9.3, 14.4, h, hc)
    for a, b, q in ((0, 9.3, h), (9.3, 14.4, hc), (14.4, w, h)): f.box(a, b, -.1, .04, q - .24, q, 'red2', .006); f.dent('red2', a, b, q - .21, q - .02, .03, .02, .075, .8); f.cap(a, b, q, (.20, .07, .045))
    for a in (0, 9.3, 14.05, w - .75): f.box(a, a + (.35 if a in (9.3, 14.05) else .75), -.05, .05, zt + .3, (hc if a in (9.3, 14.05) else h) - .24, B, 0)
    f.box(0, w, -.1, .05, 3.80, 3.88, 'red2'); f.box(0, w, -.1, .08, 3.92, 4.01, 'red2')
    f.frame4(B, 1.7, 6.6, 4.65, 5.85); f.frame4(B, 17.0, 21.4, 4.65, 5.85); f.frame4('red2', 11.0, 13.0, 4.72, 5.92, .09, .06)
    for a, b in op: f.box(a, b, -.28, .02, zt - .26, zt, (.16, .055, .04))
    K, zz = (.05, .04, .035), zt - .26; bk = 'red2'
    f.store(*op[0], zz, [1], K, bk, 'west', bz=.75, tz=0, mull=3); f.store(*op[1], zz, [-1.75, 2.2, 2.2], K, bk, 'west', bz=.75, tz=.55, mull=2.4, door=(.05, .04, .035)); f.store(*op[2], zz, [1.0, -1.65, .9], K, bk, 'clothes', bz=.45, tz=.55, mull=3, door=(.06, .05, .05)); f.store(*op[3], zz, [1], K, bk, 'clothes', bz=.75, tz=0, mull=3)
    f.store(*op[4], zz, [-1], K, bk, 'bar', tz=.55, door=(.30, .10, .03)); f.store(*op[5], zz, [1], K, bk, 'wine', bz=.75, tz=0, mull=3); f.store(*op[6], zz, [1], K, bk, 'wine', bz=.75, tz=0, mull=3)
    ST = plain((.60, .47, .30), .8, bump=.004); f.box(11.09, 12.91, -.05, .03, 4.81, 5.83, ST); f.text(12.0, 5.47, 'BOGGS', .42, 'old', (.13, .08, .04), y=.03); f.text(12.0, 5.05, 'Est. 1939', .24, 'old', (.13, .08, .04), y=.03)
    f.board(4.15, 5.25, 4.3, .72, (.085, .035, .02), y=.07, edge=(.45, .28, .12)); f.text(4.15, 5.34, 'BUCKING RAINBOW', .40, 'west', (.95, .72, .32), y=.08, em=.25); f.text(4.15, 5.02, 'OUTFITTERS', .17, 'west', (.95, .72, .32), y=.08, em=.25); f.text(1.48, 3.2, 'BUCKING RAINBOW', .15, 'sans', (.9, .9, .88), y=-.05, em=.4)
    plainfont(f.text(11.78, 4.34, 'lululemon', .50, 'serif', (.93, .93, .92), y=.1, em=1.1)); f.board(19.2, 5.25, 3.7, .78, (.10, .018, .015), y=.07, edge=(.7, .45, .12)); f.text(19.2, 5.34, 'VAQUEROS', .46, 'west', (.98, .74, .22), y=.08, em=.3); f.text(19.2, 5.0, 'MEXICAN RESTAURANT', .16, 'sans', (.9, .86, .75), y=.08, em=.25)
    for u in (2.8, 5.5, 18.1, 20.3): f.goose(u, 6.25, c=TEAL)
    for u in (11.0, 13.0): f.goose(u, 6.2, c=TEAL, out=.7)
    f.outline([(0, h + .02), (9.3, h + .02)], y=.1, step=.26); f.outline([(9.3, hc + .02), (14.4, hc + .02)], y=.1, step=.26); f.outline([(14.4, h + .02), (w, h + .02)], y=.1, step=.26); f.done()

def b720(col, z):
    """720, Fusion Fresh: buff brick with a clay-tiled lean-to front and two big round-arched doorways."""
    f = G(col, -1, 663.7, 676.0, 16.6, z, '720'); w = f.w; B = buff(); g = f.back(-2.05); H = 6.55; g.walls(H, 13.4, B); wn = [3.2, 6.2, 9.2]; g.wall(B, 0, w, 0, H, [(u - .42, u + .42, 4.72, 5.62) for u in wn], t=.3); g.cap(0, w, H, (.40, .43, .47))
    for u in wn: g.pane(u - .42, u + .42, 4.72, 5.62, (.75, .74, .70), 1, y=-.06, fr=.08, lit=.55, curt=.25); g.box(u - .5, u + .5, -.05, .07, 4.62, 4.72, 'red2')
    A = [(1.6, 5.4), (6.95, 10.75)]; dr = [(2.95, 4.12), (8.2, 9.45)]; zs, ri = .62, 1.76; f.wall(B, 0, w, 0, 2.8, [q for (a, b), (c, d) in zip(A, dr) for q in ((a, b, zs, zs + ri, ri), (c, d, 0, zs))]); f.box(0, w, -.1, .03, 0, .12, 'concrete')
    for (a, b), (c, d), dc in zip(A, dr, ((.075, .025, .035), (.36, .15, .045))):
        f.ring(rb(), a, b, zs, ri, .2, .05, 30); W = paint((.62, .60, .56)); f.box(a, c, -.32, .06, zs - .1, zs, rb()); f.box(d, b, -.32, .06, zs - .1, zs, rb()); f.pan(a, -.2, b, -.2, zs, zs + ri); f.pan(c, -.2, d, -.2, 0, zs)
        for u in (c, d): f.box(u - .06, u + .06, -.26, -.115, 0, 2.196, W)
        f.box(c, d, -.26, -.12, 2.2, 2.32, W); f.leaf(c + .08, d - .08, -.17, 2.18, dc, .55, .13); f.box(c, d, -.6, 0, -.03, .02, 'concrete', 0); furnish(f, f.X(b) + .05, f.X(a) - .05, zs, 2.62, 'bar'); street.wreath(col, f.M @ TRS(f.X((c + d) / 2), -.05, 1.62, PI), .2)
    # clay pantiles: ribs down the slope, courses across it
    y0, y1, z0, z1 = .5, -2.02, 2.78, 4.28; C = scanmat('clay_roof_tiles_02', (.50, .095, .03), scale=1.02, bump=.5, dist=.01, keep=.25); nc, nr, pt = 50, 8, 7; V, Fc = [], []; L = math.hypot(y0 - y1, z1 - z0); ny, nz = (z1 - z0) / L, (y0 - y1) / L
    for r in range(nr):
        for e in (0, 1):
            for i in range(nc * pt + 1): t = (r + e * 1.06) / nr; u = -.08 + (w + .16) * i / (nc * pt); p = i / pt * 2 * PI; n = .045 * abs(math.sin(p / 2)) ** .7 + (.03 if not e else .0) + .012 * math.sin(int(i / pt) * 7.7 + r * 3.1); V.append((f.X(u), y0 + (y1 - y0) * t + ny * n, z0 + (z1 - z0) * t + nz * n))
        k = 2 * r * (nc * pt + 1); Fc += [(k + i, k + i + 1, k + nc * pt + 2 + i, k + nc * pt + 1 + i) for i in range(nc * pt)]
    f.b.mesh(V, Fc, C); f.ext([(-.08, 2.5), (w + .08, 2.5), (w + .08, 2.77), (-.08, 2.77)], .47, .42, PURPLE); f.box(-.08, w + .08, 0, .44, 2.62, 2.66, (.3, .2, .16), 0); f.tile4((0, .5, 2.74), (w, .5, 2.74), (w, -2.02, 4.22), (0, -2.02, 4.22), plain((.2, .06, .03), .8)); g.box(0, w, -.02, .06, 4.24, 4.4, (.30, .07, .05))
    f.drift(.1, w - .1, -.85, 3.66, -2.0, 4.34, .2); icicles(col, f.P(0, .5, 2.78), f.P(w, .5, 2.78), 3, .3)
    for r in (0, 1):
        s = f.flank(r, 2.05); q = (lambda u: u) if r else (lambda u: 2.05 - u)
        p = [(q(.29), 0), (q(2.05), 0), (q(2.05), 4.2), (q(.29), 2.88)]; s.ext(p if r else p[::-1], 0, -.25, B); p = [(q(-.5), 2.5), (q(0), 2.62), (q(2.05), 4.0), (q(2.05), 4.24), (q(-.5), 2.76)]; s.ext(p if r else p[::-1], .07, .01, PURPLE)
    k = g.flank(1, 13.4); [k.box(a - .06, b + .06, -.03, .05, c - .06, d + .06, (.7, .68, .62)) or k.pan(a, .055, b, .055, c, d, warm()) or k.pan(a, .065, b, .065, c, d) for a, b, c, d in ((2.0, 4.2, 1.0, 2.5), (6.5, 7.9, 1.0, 2.3), (3.0, 4.3, 4.7, 5.5), (8.0, 9.3, 4.7, 5.5))]
    f.board(6.17, 1.65, 1.2, .8, (.03, .03, .032), y=.05, edge=(.6, .12, .05)); f.text(6.17, 1.79, '720', .34, 'sans', (.95, .3, .1), y=.06, em=.5); f.text(6.17, 1.45, 'Fusion Fresh', .165, 'serif', (.9, .86, .78), y=.06, em=.4)
    for u in (.85, 6.17, 11.5): f.rod((u, 0, 2.32), (u, .16, 2.32), .02, (.2, .1, .05)); f.rod((u, .16, 2.38), (u, .16, 2.24), .03, (.35, .16, .07), 10, .07); bulbs(col, [f.P(u, .16, 2.23)], [(1, .66, .34)], .035); light(col, f.P(u, .18, 2.18), 9, .08, (1, .62, .3), 'POINT')
    f.outline([(0, 2.8), (w, 2.8)], y=.56, step=.24); f.done()

def b708(col, z):
    """708: rebuilt red brick front with red timber beam, brown posts and a white dentil cornice. Now Elevated Olive."""
    f = G(col, -1, 685.8, 693.0, 13.9, z, '708'); w, h = f.w, 4.42; B = 'red2'; f.walls(h, 25.6, 'cream', 'L'); f.wall(B, 0, w, 0, h, [(.52, w - .52, 0, 2.85)]); f.box(0, 1.9, -.05, .05, 0, .2, 'concrete'); f.box(w - 1.9, w, -.05, .05, 0, .2, 'concrete')
    f.box(.4, w - .4, -.1, .05, 2.85, 3.12, paint((.42, .025, .03))); f.box(.4, w - .4, -.1, .065, 2.82, 2.86, (.05, .04, .04)); f.box(.0, w, -.1, .05, 3.12, 3.24, rb()); f.dent(B, 0, w, 3.13, 3.23, .04, .02, .08, .8)
    f.store(.52, w - .52, 2.85, [1.42, -3.3, 1.42], (.10, .05, .035), B, 'gallery', bz=.95, tz=.62, door=(.42, .02, .03), mull=2); [f.box(a, b, -.1, .07, .88, .97, rb()) for a, b in ((.45, 1.85), (w - 1.85, w - .45))]
    [f.box(a, b, -.12, -.03, 2.23, 2.27, (.42, .025, .03)) for a, b in ((.56, 1.76), (w - 1.76, w - .56))]; [f.box(u - .02, u + .02, -.12, -.04, 2.25, 2.76, (.42, .025, .03)) for u in (1.17, w - 1.17)]
    f.cornice(paint((.72, .68, .58)), -.02, w + .02, h, 1.0); f.board(w / 2, 3.8, 3.3, .66, (.05, .075, .03), y=.07, edge=(.68, .58, .36)); f.text(w / 2, 3.8, 'Elevated Olive', .40, 'serif', (.95, .88, .68), y=.08, em=.3); [f.goose(u, 4.12, on=22, out=.7, c=(.16, .05, .03)) for u in (1.72, w - 1.72)]
    for u in (1.15, w - 1.15): f.text(u, 1.8, 'OILS & VINEGARS', .13, 'serif', (.9, .86, .75), y=-.05, em=.25)
    f.box(w - 1.6, w - .9, -4.6, -3.9, h - .7, h + 1.5, B, 0); f.box(w - 1.66, w - .84, -4.66, -3.84, h + 1.5, h + 1.62, 'concrete'); snow_slab(col, f.T(w - 1.25, -4.25, h + 1.62), .8, .8, .2, .07, 3)
    s = f.flank(False, 25.6); s.wall('cream', 0, 25.3, 0, h + .3, [], t=.25); s.cap(0, 25.3, h + .3, (.4, .4, .4)); f.outline([(.0, h + .4), (w, h + .4)], y=.4, step=.2); f.done()

def b704(col, z):
    """704, Beau Jo's: tan wire-cut brick with thin red courses, ribbon windows, copper lamps and four green awnings down 7th."""
    D, h = 25.6, 4.8; f = G(col, -1, 693.0, 700.7, 13.9, z, '704'); w = f.w; B = wire(); W = (.66, .64, .58); f.walls(h, D, B, 'R'); CU = (.42, .10, .035)
    def trim(s, a, b):
        s.box(a, b, -.1, .012, h - .34, h, 'red2', 0); s.dent('red2', a, b, h - .32, h - .1, .0, .02, .09, .75); [s.dent('red2', a, b, q, q + .065, -.01, .014, .30, .82) for q in (4.22, 3.98, 3.42, 3.2)]; s.cap(a, b, h, (.23, .10, .07))
    f.wall(B, 0, w, 0, h, [(1.15, w - 1.15, 0, 2.95)]); trim(f, 0, w); f.box(0, w, -.05, .04, 0, .12, 'concrete'); [f.box(1.0, w - 1.0, -.1, .045 - .01 * i, 2.95 + .07 * i, 3.01 + .07 * i, 'red2' if i % 2 else B) for i in range(3)]
    def rib(s, a, b, n): s.pane(a, b, .95, 2.93, W, n, (.72,), y=-.12, fr=.07, room=0, top=.72, tc=4 * n); s.box(a - .06, b + .06, -.1, .06, .85, .95, 'red2'); s.drift(a - .04, b + .04, .05, .95, -.06, .95, .06, .04)
    for a, b in ((1.15, 2.95), (w - 2.95, w - 1.15)): f.box(a, b, -.3, 0, 0, .95, B, 0); rib(f, a, b, 2)
    f.entry(2.95, w - 2.95, 2.93, .75, 3.3, w - 3.3, 1, W, W, B, bz=.95, dz=2.2); street.wreath(col, f.M @ TRS(0, -.75, 1.6, PI), .2)
    # side wall on 7th, and one dining room behind both sets of windows
    s = f.flank(True, D); ws = [(1.65, 5.6, 3), (7.6, 11.5, 3), (15.5, 16.75, 1), (18.6, 19.9, 1), (21.8, 23.0, 1)]; s.wall(B, .29, D, 0, h, [(a, b, .95, 2.93) for a, b, n in ws] + [(13.15, 14.15, 0, 2.93)], t=.25); trim(s, .29, D); s.box(.29, D, -.05, .04, 0, .12, 'concrete')
    for a, b, n in ws: rib(s, a, b, n)
    e = s.back(-.12); e.leaf(13.15, 14.15, 0, 2.2, W, .5); e.box(13.15, 14.15, -.05, .03, 2.2, 2.28, W); e.pan(13.15, 0, 14.15, 0, 2.28, 2.93)
    for a, b in ((1.35, 5.95), (7.3, 11.85), (12.9, 17.1), (18.2, 23.4)):
        s.awn(a, b, 4.0, .85, 1.05, (.17, .25, .10), .16, snow=0); s.drift(a + .04, b - .04, .52, 3.6, .04, 4.0, .1); icicles(col, s.P(a, 1.07, 2.99), s.P(b, 1.07, 2.99), 3, .25); s.box(a, b, 1.075, 1.09, 2.985, 3.15, (.02, .05, .022), 0)
        for u in (a + .05, b - .05): s.rod((u, 0, 2.35), (u, 1.03, 3.1), .018, (.03, .05, .03), 6)
    for u in (.95, 6.62, 12.4, 17.65): s.goose(u, 3.35, c=CU, on=22, out=.55)
    for u in (1.2, w / 2, w - .55): f.goose(u, 3.7, c=CU, on=22, out=.55)
    def disc(s, u, zc): s.board(u, zc, 1.05, .8, (.72, .36, .045), 'oval', y=.10, edge=(.30, .10, .02)); s.board(u, zc + .06, .92, .36, (.02, .10, .28), y=.115, edge=(.8, .7, .4)); s.text(u, zc + .07, "Beau Jo's", .235, 'lob', (.98, .93, .8), y=.12, em=.4); s.text(u, zc - .24, 'PIZZA', .13, 'sans', (.25, .07, .02), y=.105)
    disc(f, w - .58, 2.35); disc(s, 6.6, 2.35)
    c0 = plain((.52, .36, .22), .8); fl = scanmat('dark_wooden_planks', (.3, .18, .1)); y1 = -24.6; f.box(.3, w - .28, -13.6, -13.5, 0, 3.4, scanmat('mixed_brick_wall', (.42, .2, .12), keep=.6), 0); f.box(.3, .34, y1, -.3, 0, 3.4, c0, 0); f.box(.3, w - .26, y1, -.3, -.02, .03, fl, 0); f.box(.3, w - .26, y1, -.3, 3.4, 3.44, c0, 0); f.box(3.6, 3.7, y1, -13.6, 0, 3.4, c0, 0); wd = scanmat('wood_table_001')
    for i in range(12):
        for u in (1.6, 3.9, 6.2):
            y = -2.1 - i * 1.9
            if u == 3.9 and i < 1 or (i > 5 and u < 3.8) or abs(y + 13.5) < .7: continue
            f.box(u - .45, u + .45, y - .4, y + .4, .72, .77, wd); f.box(u - .04, u + .04, y - .04, y + .04, 0, .72, BLACK, 0); [f.box(u + q - .2, u + q + .2, y - .2, y + .2, .42, .48, (.16, .05, .03)) or f.box(u + q - .03, u + q + .03, y - .03, y + .03, 0, .42, BLACK, 0) or f.box(u + q * 1.24 - .025, u + q * 1.24 + .025, y - .19, y + .19, .47, .95, (.16, .05, .03)) for q in (-.68, .68)]; bulbs(col, [f.P(u, y, .86)], [(1, .55, .2)], .03); f.rod((u, y, 3.4), (u, y, 2.5), .008, BLACK, 4); f.rod((u, y, 2.52), (u, y, 2.36), .04, CU, 10, .17); bulbs(col, [f.P(u, y, 2.36)], [(1, .66, .34)], .05)
    [f.box(.33, .7, -2 - i * 1.6, -1 - i * 1.6, 1.5, 2.3, (.1 + .05 * i, .12, .1), 0) for i in range(5)]; [light(col, f.P(3.9, y, 3.3), 230, 4, (1, .62, .32), sy=3) for y in (-3.2, -9.5)]; [light(col, f.P(5.6, y, 3.3), 130, 2.5, (1, .62, .32), sy=3) for y in (-16, -21.5)]
    f.outline([(0, h - .05), (w, h - .05)], y=.1, step=.25); s.outline([(0, h - .05), (D, h - .05)], y=.1, step=.25); f.done()

def tower(col, z):
    """White concrete telephone-exchange tower behind 708 and 720; place and height triangulated from photographs 8, 10 and 11."""
    f = G(col, -1, 672.3, 701.2, 65.5, z, 'tower'); w = f.w; C = scanmat('white_stucco', (.60, .56, .46), scale=1.7, bump=.4, dist=.005, keep=.12); ln = plain((.36, .33, .27), .8); f.walls(6.0, 40.9, C); f.wall(C, 0, w, 0, 6.0); f.cap(0, w, 6.0)
    for i in range(4): a = .8 + i * 7.1; f.box(a, a + 5.6, -.05, .03, 4.5, 5.3, plain((.22, .24, .26), .5), 0); f.box(a - .5, a - .4, -.05, .05, 0, 6.0, ln, 0); [f.box(a, a + 5.6, 0, .06, 4.6 + .2 * k, 4.65 + .2 * k, C, 0) for k in range(4)]
    for a, b, y, h in ((2.2, 7.8, -13.4, 25.6), (7.8, 13.3, -12.5, 26.8)):
        f.box(a, b, y - 6, y, 5.4, h, C, 0); [f.box(a - .03, b + .03, y - 6.03, y + .03, q, q + .1, ln, 0) for q in [7.6 + 3.4 * i for i in range(int((h - 7.6) / 3.4) + 1)]]; [f.box(u - .03, u + .05, y - .1, y + .03, 5.4, h, ln, 0) for u in (a + .02, b - .04)]; f.drift(a, b, y, h, y - 6, h, .3, .3)
    for q in (11.2, 14.6, 18, 21.4): f.box(13.3, 14.4, -17, -14.5, q, q + .12, 'concrete', 0); [f.box(14.35, 14.4, y, y + .05, q, q + 1.1, ln, 0) for y in (-17, -15.8, -14.55)]; f.box(14.35, 14.4, -17, -14.5, q + 1.05, q + 1.1, ln, 0)
    f.done()

# ---- odd side (viewer's left = larger s) ----
def b745(col, z):
    """745, the old J. C. Penney: cream brick under teal plank panels and barn-red rails, deep central entrance; corner of 8th."""
    f = G(col, 1, 608.6, 624.3, 16.7, z, '745'); w, h, D = f.w, 6.55, 40.7; B, T, RL = blond(), TEAL, paint(BARN); FM = (.05, .042, .035); f.walls(h, D, B, 'R'); f.wall(B, 0, w, 0, h, [(.42, w - .62, 0, 3.05)]); f.dent('stonetrim', 0, w, h - .08, h, .0, .03, .24, .85); f.cap(0, w, h, (.40, .33, .24))
    def planks(s, a, b, z0, z1, y=.02):
        n = round((b - a) / .26); [s.box(a + (b - a) * i / n + .005, a + (b - a) * (i + 1) / n - .005, y - .03, y + .035 + R.uniform(0, .012), z0 + R.uniform(-.01, .02), z1, paint(tuple(c * [.82, 1.0, 1.15][(i * 7 + int(a * 3)) % 3] for c in T)), .006) for i in range(n)]
    def bands(s, xs, a, b, pw):
        for x in xs: planks(s, x, x + pw, 3.72, 6.0); planks(s, x, x + pw, 6.08, h - .03)
        s.box(a, b, .0, .13, 5.92, 6.07, RL); [s.box(q - .16, q + .16, .0, .17, 5.72, 5.94, RL) for x in xs for q in (x, x + pw)]; s.drift(a, b, .13, 6.07, -.0, 6.07, .07, .05)
        s.box(a, b, .0, .16, 3.52, 3.74, RL); s.box(a, b, .0, .16, 3.0, 3.22, RL); planks(s, a + .05, b - .05, 3.2, 3.54, .03); [s.box(q - .09, q + .09, .02, .27, 3.12, 3.66, paint(tuple(c * 1.35 for c in T))) for x in xs for q in (x + .1, x + pw - .1)]; s.drift(a, b, .18, 3.74, .02, 3.74, .08, .05)
    xs = [.45 + 2.215 * i for i in range(7)]; bands(f, xs, .1, w - .12, 1.68)
    bl = (.035, .032, .03)
    f.box(.42, w - .62, -.1, .02, 2.95, 3.02, FM)
    for a, b, k, n in ((.42, 4.7, 'clothes', 3), (10.55, w - .62, 'lit', 3)):
        f.box(a, b, -.2, .02, 0, .68, bl); f.shopwin(a, b, .68, 2.98, metal((.10, .085, .07)), 'gallery' if k == 'lit' else k, n); [f.box(a + (b - a) * i / 6 - .02, a + (b - a) * i / 6 + .02, 0, .035, .05, .66, FM, 0) for i in range(7)]; f.box(a, b, -.2, .05, .66, .74, FM); f.drift(a, b, .05, .74, -.07, .74, .05, .05)
    f.entry(4.7, 10.55, 2.98, 2.3, 6.2, 9.45, 4, FM, (.02, .075, .07), bl, bz=.68, dz=2.2); [f.box(6.25 + i * .165, 6.33 + i * .165, -2.42, -2.36, 2.5, 2.6, (.02, .075, .07), 0) for i in range(20)]
    # jewellery shelves: white display busts and cards on glass shelves
    wt = plain((.78, .76, .72), .45); gd = plain((.85, .58, .2), .2, 1); a, b = 10.62, w - .7
    for k, zz in enumerate((.86, 1.42, 1.98)):
        f.box(a, b, -.62, -.2, zz - .03, zz, plain((.62, .55, .42), .4), 0); x = a + .2
        while x < b - .15:
            q = R.uniform(.16, .27)
            if R.random() < .7: f.rod((x, -.4, zz), (x, -.4, zz + q * .75), .085, wt, 8, .06); f.rod((x, -.4, zz + q * .75), (x, -.4, zz + q * 1.25), .035, wt, 8); [f.rod((x + .055 * math.cos(t), -.33, zz + q * .75 + .05 * math.sin(t)), (x + .055 * math.cos(t + .8), -.33, zz + q * .75 + .05 * math.sin(t + .8)), .008, gd, 5) for t in (3.3, 4.1, 4.9, 5.7)]
            else: f.box(x - .08, x + .08, -.45, -.32, zz, zz + q * .8, plain(R.choice([(.04, .05, .14), (.18, .02, .04), (.03, .10, .09)]), .5), .01); f.box(x - .02, x + .02, -.318, -.31, zz + q * .3, zz + q * .5, gd, 0)
            x += R.uniform(.24, .34)
    f.box(12.2, 13.3, -.66, -.6, 2.1, 2.75, (.42, .28, .14)); light(col, f.P(12.8, -.5, 2.9), 60, 3.6, (1, .74, .48), sy=.2); G_ = (.95, .66, .22)
    for u, t in ((11.25, 'CRYSTALS'), (12.78, 'JEWELRY'), (14.32, 'FOSSILS')): f.text(u, 2.72, t, .25, 'serif', G_, y=-.05, em=.4)
    for u, t in ((1.13, 'T-SHIRTS'), (2.56, 'SOUVENIRS')): f.text(u, 2.72, t, .23, 'sans', (.9, .9, .88), y=-.05, em=.4)
    f.board(13.1, 4.28, 2.75, .98, (.012, .013, .014), y=.24, t=.2, edge=(.16, .12, .06)); f.text(13.1, 4.56, 'JEWELRY &', .34, 'serif', G_, y=.25, em=.3); f.text(13.1, 4.24, 'FOSSIL SHOP', .34, 'serif', G_, y=.25, em=.3); f.text(13.55, 3.93, 'of Steamboat', .17, 'old', G_, y=.25, em=.3)
    f.board(2.5, 4.28, 2.9, .7, (.012, .013, .014), y=.14, edge=(.16, .12, .06)); f.text(2.5, 4.28, 'STEAMBOAT TREASURES', .28, 'serif', G_, y=.15, em=.3)
    for u in (1.7, 3.3, 12.2, 14.0): f.goose(u, 5.1, on=20, out=.7, c=(.03, .06, .055))
    f.outline([(.1, 6.12), (w - .1, 6.12)], y=.16, step=.22)
    # 8th Street flank
    s = f.flank(True, D); ws = [(.75, 1.45), (1.75, 2.45), (2.75, 3.45)]; s.wall(B, .29, D, 0, h, [(a, b, .7, 2.95) for a, b in ws], t=.25); s.cap(.29, D, h, (.40, .33, .24)); s.box(.29, D, -.05, .04, 0, .16, 'concrete')
    for a, b in ws: s.pane(a, b, .7, 2.95, FM, 1, y=-.06, fr=.05, room=.4, lit=.9)
    bands(s, [.45, 2.1, 3.75], .3, 5.6, 1.5); s.box(16.0, 17.0, -.05, .04, 0, 2.2, (.62, .60, .55)); s.box(15.9, 17.1, -.05, .03, 2.2, 2.3, FM)
    planks(s, 31.6, 37.4, 3.6, 5.4); H = honey(); s.box(32.9, 35.9, .0, .05, 0, 2.9, (.14, .07, .035)); [s.box(u, u + .72, .04, .08, .75, 2.75, (.24, .10, .04)) for u in (33.65, 34.45)]
    for q in (33.1, 35.7): s.rod((q, 1.3, 0), (q, 1.3, 3.0), .11, H)
    for i in range(4): s.box(33.1, 35.7, 0, 1.5 - .28 * i, .18 * i, .18 * (i + 1), 'concrete')
    s.ext([(32.7, 3.0), (36.1, 3.0), (34.4, 4.0)], 1.45, 1.38, siding((.22, .10, .045), .2)); [s.tile4((32.5, 1.6, 2.92), (34.4, 1.6, 4.05), (34.4, 0, 4.05), (32.5, 0, 2.92), Mt('shake')), s.tile4((34.4, 1.6, 4.05), (36.3, 1.6, 2.92), (36.3, 0, 2.92), (34.4, 0, 4.05), Mt('shake'))]
    for q in (-1, 1): snow_slab(col, s.T(34.4 + q * .95, -.8, 3.49) @ Matrix.Rotation(q * math.atan(.595), 4, 'Y'), 2.2, 1.6, .16, .08, q)
    light(col, s.P(34.4, .8, 2.9), 30, .3, (1, .6, .28)); s.pane(29.6, 30.8, 1.1, 2.6, (.12, .06, .03), 2, y=.06, room=.1, lit=None); f.done()

def b737(col, z):
    """737, Pioneer Building: three storeys of rough red brick, painted zigzag corbels, arched windows and red canopies."""
    f = G(col, 1, 624.3, 639.4, 16.7, z, '737'); w, h = f.w, 10.3; B = old(); RP = pb((.36, .035, .035)); ST = scanmat('white_stucco', (.30, .028, .032), scale=1.03, bump=1., dist=.012, keep=.06); WH = paint((.74, .72, .66)); f.walls(h, 19.3, B); u5 = [1.75, 4.65, 7.55, 10.45, 13.35]; aw = [(.6, 3.6), (11.5, 14.5)]; dr = [(4.35, 5.6, 0, 2.75), (6.3, 8.8, 0, 2.9), (9.5, 10.75, 0, 2.75)]
    up = [(u - .47, u + .47, z0, z0 + 1.8, .16) for z0 in (4.75, 7.72) for u in u5]; f.wall(B, 0, w, 3.05, h, [(a, b, .9, 3.55, .42) for a, b in aw] + up, t=.3); f.wall(ST, 0, w, 0, 3.05, [(a, b, .9, 3.2) for a, b in aw] + dr, y=.03, t=.33)
    for a, b, z0, z1, r in up:
        f.ring(RP, a, b, z1 - r, r, .2, .05, 9); f.pane(a, b, z0, z1, WH, 1, (.5,), y=-.13, fr=.075, lit=R.choice([.35, .6, .85, .5, 0]), curt=R.uniform(.18, .34)); f.box(a - .12, b + .12, -.12, .1, z0 - .15, z0, RP, .012); f.drift(a - .08, b + .08, .09, z0, -.1, z0, .08, .04); f.box(a, b, -.2, -.072, z1 - .1, z1, WH)
    # painted corbel band with hanging points
    n = 15; f.box(-.0, w, -.05, .06, 9.92, h, RP, 0); p = w / n
    for i in range(n): f.ext([(i * p, 9.93), (i * p + p / 2, 9.38), (i * p + p, 9.93)], .06, -.02, RP)
    f.box(0, .16, -.05, .065, 9.3, 9.91, RP, 0); f.box(w - .16, w, -.05, .065, 9.3, 9.91, RP, 0); f.cap(-.02, w + .02, h, (.10, .07, .065))
    for a, b in aw:
        f.ring(RP, a, b, 3.13, .42, .26, .06, 17); f.pan(a, -.15, b, -.15, .9, 3.55); f.box(a, b, -.21, -.086, .9, 1.0, WH); f.box(a, b, -.21, -.086, 2.35, 2.45, WH); [f.box(q, q + .09, -.21, -.08, .9, 3.4, WH) for q in (a, b - .09)]; [f.box(a + (b - a) * i / 10 - .014, a + (b - a) * i / 10 + .014, -.18, -.12, 2.45, 3.55, WH, 0) for i in range(1, 10)]; f.box(a, b, -.18, -.12, 2.86, 2.89, WH, 0)
        q = f.arc(a, b, 3.13, .42, 16); [f.b.mesh([(f.X(u), y, zz) for y in (-.08, -.2) for u, zz in ((u0, z0 - .09), (u1, z1 - .09), (u1, z1), (u0, z0))], [(0, 1, 2, 3), (0, 4, 5, 1), (7, 6, 5, 4)], WH) for (u0, z0, _), (u1, z1, _) in zip(q, q[1:])]
        f.box(a - .1, b + .1, -.05, .1, .78, .9, RP); f.drift(a, b, .1, .9, -.06, .9, .06, .05); furnish(f, f.X(b) + .02, f.X(a) - .02, .92, 3.62, 'clothes')
    for (a, b, _, t), nm in zip(dr, (0, 1, 2)):
        if nm == 1: g = f.back(-.95); f.box(a + .05, b - .05, -1.3, .03, -.02, .06, 'concrete', 0); f.box(a, b, -1.0, -.25, t, t + .05, WH, 0); [f.box(q, q + .04, -1.0, .0, 0, t, WH, 0) for q in (a, b - .04)]
        else: g = f.back(-.2)
        m = (a + b) / 2; g.box(a, b, -.06, .02, 2.18, 2.28, WH); g.box(a, b, -.06, .02, t - .08, t, WH); g.pan(a, -.02, b, -.02, 2.28, t); g.pan(a, -.5, b, -.5, 0, t, warm())
        L = [(m - .92, m), (m, m + .92)] if nm == 1 else [(m - .45, m + .45)]
        for c, d in L: g.leaf(c, d, -.01, 2.18, WH, .28, .11); [g.box(c + (d - c) * k / 3 - .012, c + (d - c) * k / 3 + .012, -.04, .005, .28, 2.08, WH, 0) for k in (1, 2)]; [g.box(c, d, -.04, .005, .28 + .36 * k - .012, .28 + .36 * k + .012, WH, 0) for k in range(1, 5)]
        for c, d in ((a, L[0][0]), (L[-1][1], b)): g.box(c, d, -.06, .02, 0, .3, WH); g.pan(c, -.02, d, -.02, .3, 2.18); [g.box(q - .03, q + .03, -.06, .025, 0, t, WH) for q in (c, d)]
    [street.wreath(col, f.M @ TRS(f.X(u), -.85, 1.55, PI), .2) for u in (7.09, 8.01)]
    # red canvas canopies
    CV = canvas((.40, .016, .024))
    for a, b in ((4.05, 5.95), (9.15, 11.05)):
        k = [(1.0 * math.sin(t), 2.72 + .78 * math.cos(t)) for t in [PI / 2 * i / 8 for i in range(9)]]; [f.tile4((a, y1, z1), (b, y1, z1), (b, y0, z0), (a, y0, z0), CV) for (y0, z0), (y1, z1) in zip(k, k[1:])]; f.tile4((a, 1.0, 2.5), (b, 1.0, 2.5), (b, 1.0, 2.72), (a, 1.0, 2.72), CV)
        for u in (a, b): f.b.mesh([(f.X(u), .03, 2.5)] + [(f.X(u), y, zz) for y, zz in k] + [(f.X(u), 1.0, 2.5)], [tuple(range(11))], CV)
        f.drift(a + .03, b - .03, .62, 3.33, .04, 3.5, .1, .05); icicles(col, f.P(a, 1.0, 2.5), f.P(b, 1.0, 2.5), 3, .22); light(col, f.P((a + b) / 2, .5, 2.66), 12, .4, (1, .6, .28))
    f.text(5.0, 2.61, 'RIVER BLUE', .2, 'sans', (.95, .93, .9), y=1.01, em=.25)
    a, b, o = 6.1, 9.0, 2.0; q = f.arc(a, b, 3.02, .55, 14); [f.tile4((u0, o, z0), (u1, o, z1), (u1, .03, z1), (u0, .03, z0), CV) for (u0, z0, _), (u1, z1, _) in zip(q, q[1:])]
    f.b.mesh([(f.X(u), o, zz) for u, zz in [(a, 2.72), (b, 2.72)] + [(u, zz) for u, zz, _ in q[::-1]]], [tuple(range(len(q) + 2))], CV); [f.tile4((u, *p0), (u, *p1), (u, *p2), (u, *p3), CV) for u in (a, b) for p0, p1, p2, p3 in [((o, 2.72), (.03, 2.72), (.03, 3.02), (o, 3.02))]]
    f.text((a + b) / 2, 3.16, 'The Pioneer Building', .40, 'script', (.95, .93, .9), y=o + .01, em=.25); f.text((a + b) / 2, 2.83, '737 LINCOLN AVENUE', .13, 'sans', (.95, .93, .9), y=o + .01, em=.25); light(col, f.P(7.55, 1.0, 2.95), 26, .5, (1, .6, .28))
    for i in range(3): i0, i1 = (1, 5, 9)[i], (5, 9, 13)[i]; (u0, z0, _), (u1, z1, _) = q[i0], q[i1]; snow_slab(col, f.T((u0 + u1) / 2, -o / 2, (z0 + z1) / 2 + .02) @ Matrix.Rotation(-math.atan2(z1 - z0, u1 - u0), 4, 'Y'), math.hypot(u1 - u0, z1 - z0) + .05, o - .05, .13, .06, i, .02)
    for u in (a + .1, b - .1):   # turned porch columns
        for z0, z1, r0, r1 in ((0, .5, .075, .075), (.5, .62, .05, .085), (.62, 1.3, .06, .075), (1.3, 2.0, .075, .05), (2.0, 2.12, .08, .05), (2.12, 2.75, .07, .07)): f.rod((u, o - .12, z0), (u, o - .12, z1), r0, WH, 12, r1)
        bulbs(col, [f.P(u + .09 * math.cos(i * .9), o - .12 + .09 * math.sin(i * .9), .15 + i * .055) for i in range(46)], GOLD, .013)
    f.box(5.9, 9.2, .0, .05, 4.0, 4.24, scanmat('dark_wooden_planks', (.42, .30, .18), keep=.3)); f.outline([(0, h + .02), (w, h + .02)], y=.11, step=.22); f.done()

def b729(col, z):
    """729, Campbell Motor Company: orange-red piers with sandstone blocks, long recessed panels. Now Tap House and Del Mezcal."""
    f = G(col, 1, 639.4, 655.6, 16.6, z, '729'); w, h = f.w, 6.9; B = orb(); PT = paint((.42, .055, .025)); SB = scanmat('sandstone_blocks_05', (.62, .52, .38), scale=.6, bump=1., dist=.03, keep=.3); GR = (.055, .06, .055); f.walls(h, 30.7, 'whitebrick'); bays = [(.62, 4.0), (4.65, 11.55), (12.2, 15.58)]; pr = [(0, .62), (4.0, 4.65), (11.55, 12.2), (15.58, w)]
    f.wall(B, 0, w, 0, h, [(a, b, 0, 4.0) for a, b in bays] + [(a, b, 4.75, 6.15) for a, b in bays]); f.cap(-.02, w + .02, h, (.55, .56, .57))
    for a, b in bays:
        f.box(a, b, -.3, -.1, 4.7, 6.2, PT, 0); [f.box(a, b, -.2, -.02 - .03 * k, 6.15 - .07 * (k + 1), 6.15 - .07 * k, B) for k in range(3)]; f.box(a, b, -.05, .03, 4.42, 4.5, B); f.box(a, b, -.05, .055, 4.5, 4.57, B); f.box(a, b, -.05, .012, 4.02, 4.40, PT, 0); f.box(a, b, -.25, .05, 3.74, 4.0, GR); f.drift(a, b, .05, 4.57, 0, 4.57, .05, .04)
        for i in range(3 if b - a < 5 else 5): n = 3 if b - a < 5 else 5; u = a + .15 + (b - a - .3) * i / (n - 1); f.rod((u, .04, 3.92), (u, .09, 3.92), .06, (.38, .06, .03), 10)
    for a, b in pr: f.box(a, b, -.05, .05, 0, 4.0, B, 0); [f.box(a - .015, b + .015, -.05, .10, q, q + d, SB, .02) for q, d in ((3.72, .2), (1.92, .18), (0, .3))]
    for a, b, k, n in ((*bays[0], 'clothes', 1), (*bays[2], 'bar', 1)):
        f.box(a, b, -.2, .0, 0, .55, scanmat('stone_wall', (.2, .2, .18), scale=.7, keep=.3)); f.shopwin(a, b, .55, 2.25, GR, k, n, ceil=3.6); f.box(a, b, -.2, .02, 2.2, 2.42, GR); f.pane(a, b, 2.42, 3.74, GR, 3, y=-.1, fr=.13, bar=.09, room=0)
    a, b = bays[1]; f.box(a, b, -.25, .0, 3.45, 3.74, (.12, .13, .12)); f.entry(a + 1.45, b - 1.45, 3.45, 2.0, 6.55, 9.65, 4, GR, (.045, .05, .045), GR, bz=.45, dz=2.3)
    for c, d, k in ((a, a + 1.45, 'clothes'), (b - 1.45, b, 'west')): f.box(c, d, -.2, 0, 0, .55, GR); f.shopwin(c, d, .55, 3.45, GR, k)
    f.board(8.1, 5.12, 1.75, 1.6, (.10, .045, .03), 'oval', y=.12, edge=(.75, .72, .65), t=.24); W = (.93, .90, .82); f.text(7.72, 5.62, 'THE', .24, 'sans', W, y=.13, em=.4); f.text(8.1, 5.28, 'TAP', .52, 'fat', W, y=.13, em=.4); f.text(8.1, 4.86, 'HOUSE', .38, 'fat', W, y=.13, em=.4); f.text(8.1, 4.55, 'SPORTS GRILL', .16, 'sans', W, y=.13, em=.4)
    f.board(2.31, 5.25, 2.9, .82, (.02, .10, .105), y=.02, edge=(.85, .5, .08), t=.12); f.text(2.31, 5.33, 'Del Mezcal', .46, 'lob', (1, .72, .2), y=.03, em=.35)
    for u in (1.5, 3.1, 7.4, 8.8): f.goose(u, 6.3, on=24, out=.75, c=(.04, .045, .04))
    f.text(2.3, 1.95, 'OPEN', .22, 'sans', (1, .07, .03), y=-.05, em=9); f.text(8.1, 1.4, 'THE TAP HOUSE', .16, 'sans', W, y=-2.05, em=.3); f.outline([(0, h + .03), (w, h + .03)], y=.1, step=.24); f.done()

def b703(col, z):
    """703, Howelsen Place: three-storey brick and stone block broken into four bays. APPROXIMATE: modelled on 941 Lincoln, plus the
    strip of its north-west end that shows in photograph 16 (tan brick, cream belt, lap-sided top storey, bracketed cornice)."""
    f = G(col, 1, 655.6, 699.5, 17.0, z, '703'); w, D, h2 = f.w, 42.7, 8.5; B, TB, S, GM, WR, BR = rb(), scanmat('factory_brick', (.40, .235, .125), scale=1.03, bump=.8, dist=.01, keep=.3), Mt('sandsm'), plain((.02, .095, .06), .35, .45), paint((.20, .04, .03)), Mt('red2'); ST = Mt('stonetrim'); f.walls(h2, D, B, 'L'); u0 = 11.6; u1 = 22.8; u2 = 34.4
    def stones(s, p, q=.24): [s.box(u - q / 2, u + q / 2, -.02, .035, zz - q / 2, zz + q / 2, ST) for u, zz in p]
    def corb(s, a, b, zt, m=B): [s.box(a - .03 * k, b + .03 * k, -.3, .045 * k + .02, zt - .32 + .08 * k, zt - .24 + .08 * k, m, .004) for k in range(4)]; s.cap(a - .1, b + .1, zt, (.16, .06, .045))
    def awnm(a, b, zz): f.awn(a, b, zz, .55, 1.25, GM, .12, False, .1); [f.box(a + (b - a) * i / n - .012, a + (b - a) * i / n + .012, .03, .06, zz - .1, zz, GM, 0) for n in [max(2, int((b - a) / .45))] for i in range(n + 1)]; [f.rod((u, .02, zz - 1.3), (u, 1.15, zz - .58), .035, (.05, .035, .03), 6) for u in (a + .2, b - .2)]
    def flat(a, b, zz):
        f.box(a, b, 0, 1.35, zz, zz + .22, GM); f.drift(a + .02, b - .02, 1.3, zz + .22, .02, zz + .22, .14)
        for u in (a + .9, b - .9): f.rod((u, 1.2, zz + .22), (u, .02, zz + 1.75), .016, BLACK, 6); f.rod((u, 0, zz + 1.75), (u, .1, zz + 1.75), .08, BLACK, 10)
        icicles(col, f.P(a, 1.34, zz), f.P(b, 1.34, zz), 3, .3); [light(col, f.P(a + (b - a) * q, .7, zz - .03), 14, .25, (1, .62, .3)) for q in (.25, .75)]
    # bay A, 7th Street corner: stone base, brick piers, balcony terrace above
    pA = [(0, 1.5), (5.05, 6.5), (10.1, u0)]; oA = [(1.5, 5.05), (6.5, 10.1)]; f.wall(B, 0, u0, 0, h2, [(a, b, 0, 3.6) for a, b in oA] + [(a + .15, b - .15, 4.95, 7.35) for a, b in oA])
    for a, b in pA: f.box(a, b, -.05, .22, 0, 2.7, S, 0); f.box(a - .03, b + .03, -.05, .28, 2.7, 2.86, ST); f.box(a + .06, b - .06, -.05, .16, 2.86, 8.9, B, 0); f.box(a + .06, b - .06, -.3, 0, 8.4, 8.9, B, 0); corb(f, a + .02, b - .02, 9.15); m = (a + b) / 2; stones(f, [(m, 7.7), (m, 7.25), (m, 4.4)]); f.box(m - .13, m + .13, .1, .19, 5.3, 6.4, ST)
    for a, b in oA: f.box(a, b, -.05, .06, 7.4, 7.72, GM); f.box(a + .1, b - .1, -.05, .06, 4.83, 4.95, ST); f.pane(a + .15, b - .15, 4.95, 7.35, WR, 3, (.78,), lit=R.uniform(.2, .4), room=1.7, curt=R.choice([0, .1, .16])); f.rail(a, b, h2 + .1, h2 + 1.05, -.05); f.drift(a, b, .05, h2, -1.9, h2, .16, .1); awnm(a - .1, b + .1, 4.35)
    # bay B: stone and brick pavilion with arched parapet, after 941
    c = (u0 + u1) / 2; oB = [(c - 4.15, c - 2.55), (c - 1.55, c + 1.55), (c + 2.55, c + 4.15)]; H3 = 9.3; f.wall(B, u0, u1, 0, H3, [(oB[0][0], oB[0][1], .85, 3.5), (oB[1][0], oB[1][1], 0, 3.6), (oB[2][0], oB[2][1], .85, 3.5), (oB[0][0], oB[0][1], 4.95, 7.35), (oB[1][0], oB[1][1], 4.95, 8.6, .75), (oB[2][0], oB[2][1], 4.95, 7.35)])
    q = f.arc(c - 2.6, c + 2.6, H3 + .1, 1.35, 18); f.ext([(c + 2.6, H3), *[(u, zz) for u, zz, _ in q[::-1]], (c - 2.6, H3)], .06, -.3, B); f.box(c - 2.6, c + 2.6, -.05, .06, 7.9 + .75, H3, B, 0); f.ring(BR, c - 2.6, c + 2.6, H3 + .1, 1.35, .2, .16, 26); [snow_slab(col, f.T((q[i][0] + q[i + 4][0]) / 2, .1, (q[i][1] + q[i + 4][1]) / 2 + .2) @ Matrix.Rotation(-math.atan2(q[i + 4][1] - q[i][1], q[i + 4][0] - q[i][0]), 4, 'Y'), 1.35, .4, .16, .06, i, .02) for i in (1, 5, 9, 13)]
    f.box(c - .85, c + .85, .02, .10, 9.45, 9.95, ST); f.text(c, 9.7, 'HOWELSEN', .3, 'serif', (.16, .10, .06), y=.10); f.ring(ST, c - 1.55, c + 1.55, 7.85, .75, .26, .07, 13); f.ext([(c - .22, 8.55), (c + .22, 8.55), (c + .3, 9.15), (c - .3, 9.15)], .1, -.02, ST, .01)
    for a, b in ((u0, c - 2.6), (c + 2.6, u1)): corb(f, a + .05, b - .02, H3 + .25)
    for a, b in ((u0, c - 4.15), (c + 4.15, u1)): f.box(a, b, -.05, .07, 0, 7.0, S, 0); f.box(a, b, -.05, .1, 7.0, 7.14, ST); stones(f, [((a + b) / 2, 8.1)])
    for a, b in ((c - 2.55, c - 1.55), (c + 1.55, c + 2.55)): f.box(a, b, -.05, .06, 0, 3.1, S, 0); f.box(a, b, -.05, .1, 3.1, 3.24, ST)
    for a, b in (oB[0], oB[2]): f.box(a, b, -.05, .05, 0, .85, S, 0); f.shopwin(a, b, .85, 3.5, WR, 'clothes', 1, (.75,)); [f.box(a - .12, b + .12, -.05, .09, q0, q1, ST) for q0, q1 in ((3.5, 3.72), (7.35, 7.6), (.77, .85), (4.85, 4.95))]; f.pane(a, b, 4.95, 7.35, WR, 1, (.8,), lit=.35, curt=.2)
    f.pane(c - 1.55, c + 1.55, 4.95, 7.7, WR, 2, (.92,), lit=.32, room=1.7, curt=.12); f.pan(c - 1.55, -.13, c + 1.55, -.13, 7.7, 8.6); f.box(c - 1.65, c + 1.65, -.1, .06, 7.66, 7.86, ST); f.box(c - 1.55, c + 1.55, -.6, -.55, 7.6, 8.7, warm(), 0); f.box(c - 1.75, c + 1.75, -.05, .09, 3.6, 3.82, ST); f.entry(c - 1.55, c + 1.55, 3.6, 1.0, c - 1.0, c + 1.0, 2, WR, WR, BR, bz=.5, dz=2.4); flat(c - 4.4, c + 4.4, 4.05)
    # bay C: brick piers, green glazing band and canopies, terrace above
    pC = [(u1, u1 + 1.1), (28.05, 29.15), (u2 - 1.1, u2)]; oC = [(u1 + 1.1, 28.05), (29.15, u2 - 1.1)]; f.wall(B, u1, u2, 0, h2, [(a, b, 0, 3.6) for a, b in oC] + [(a + .15, b - .15, 4.95, 7.35) for a, b in oC])
    for a, b in pC: f.box(a, b, -.05, .16, 0, 8.9, B, 0); f.box(a - .02, b + .02, -.05, .24, 0, .9, S, 0); f.box(a - .03, b + .03, -.05, .28, .9, 1.02, ST); f.box(a, b, -.3, 0, 8.4, 8.9, B, 0); corb(f, a, b, 9.15); m = (a + b) / 2; stones(f, [(m, 7.7), (m, 4.6), (m, 6.2)])
    for a, b in oC: f.box(a, b, -.05, .06, 7.4, 7.72, GM); f.box(a + .1, b - .1, -.05, .06, 4.83, 4.95, ST); f.pane(a + .15, b - .15, 4.95, 7.35, WR, 3, (.78,), lit=R.uniform(.2, .4), room=1.7, curt=R.choice([0, .1, .16])); f.rail(a, b, h2 + .1, h2 + 1.05, -.05); f.drift(a, b, .05, h2, -1.9, h2, .16, .1)
    # bay D: tan brick, cream belt, lap-sided top floor under a bracketed cornice (photograph 16)
    HT = 12.5; oD = [(u2 + .8, 38.55), (39.75, w - .8)]; wD = [(u - .55, u + .55, zz, zz + k) for zz, k in ((5.1, 2.1), (9.75, 1.65)) for u in (35.9, 37.6, 40.7, 42.4)]; f.wall(TB, u2, w, 0, 8.9, [(a, b, 0, 3.6) for a, b in oD] + wD[:4]); LS = siding((.62, .60, .52), .17); f.wall(LS, u2, w, 8.9, HT, wD[4:]); CR = paint(CREAM)
    f.box(u2, w, -.3, .14, 8.75, 9.05, CR); f.box(u2, w, -.3, .24, 9.05, 9.17, CR); f.drift(u2, w, .22, 9.17, 0, 9.17, .1, .05); f.box(u2, w, -.05, .08, 4.15, 4.45, CR); f.box(u2, w, -.05, .06, 0, .3, ST)
    for a, b, z0, z1 in wD: f.pane(a, b, z0, z1, CR, 1, (.5,), lit=R.choice([.5, .3, .7, 0]), curt=R.uniform(.2, .36), sill=CR); f.box(a - .1, b + .1, -.05, .06, z1, z1 + .16, CR); [f.box(q - .09 * (q == a), q + .09 * (q == b), -.05, .045, z0, z1, CR) for q in (a, b)]
    DK = (.05, .045, .04); f.box(u2 - .05, w, -.3, .12, HT - .55, HT - .1, CR); f.box(u2 - .1, w, -.35, .62, HT - .1, HT + .12, DK); f.box(u2 - .12, w, -.35, .7, HT + .12, HT + .2, DK); n = 17; [f.box(u2 + .15 + (w - u2 - .3) * i / n - .05, u2 + .15 + (w - u2 - .3) * i / n + .05, .1, .52, HT - .38, HT - .1, DK) for i in range(n + 1)]; f.drift(u2, w, .66, HT + .2, -.35, HT + .2, .24); icicles(col, f.P(u2, .68, HT + .12), f.P(w, .68, HT + .12), 4, .35)
    # the four shops
    LM = (.93, .93, .91); K = (.045, .04, .04)
    for (a, b), k, sg, door in zip(oA + oC + oD, ('clothes', 'clothes', 'ski', 'ski', 'ski', 'ski'), ([1.8, -1.75], [1.2, 1.2], [1.4, 1.4, -1.65], [1, 1, 1], [1.0, 1.0, -1.65], [1.2, 1.2]), (WR, WR, WR, WR, K, K)): f.store(a, b, 3.6, sg, K if door == K else (.20, .04, .03), BR, k, bz=.5, tz=.8, mull=1.4, door=(.12, .03, .025))
    f.text(8.3, 4.655, 'URBANE', .40, 'sans', LM, y=.03, em=.7)
    for a, b in oC: flat(a - .05, b + .05, 3.62)
    f.box(24.6, 27.4, .0, .07, 4.0, 4.7, K); f.text(26.0, 4.35, 'THE NORTH FACE', .40, 'sans', LM, y=.08, em=.7); f.box(31.0, 32.5, .0, .07, 4.0, 4.7, K); f.text(31.75, 4.35, 'STIO', .46, 'sans', LM, y=.08, em=.7)
    for a, b in oD: f.awn(a - .1, b + .1, 4.05, .6, 1.1, BROWN, .2, True, .1)
    # third storey set back behind bays A to C
    g = f.back(-2.3); T0, T1 = h2 - .5, 11.9; ow = [(a, b, 8.75, 10.95) for a, b in ((1.9, 4.6), (6.9, 9.7), (24.2, 27.6), (29.6, 32.9))]; g.wall(B, .02, u2, T0, T1, ow); [g.pane(a, b, z0, z1, WR, 3, (.75,), y=-.1, lit=R.uniform(.2, .4), room=1.7, curt=.14) for a, b, z0, z1 in ow]; g.box(0, u2, -D + 2.6, -.28, T1 - .6, T1 - .5, plain((.1, .1, .1), .9), 0); snow_slab(col, g.T(w / 2, -20.2, T1 - .5), w - .5, 38.5, .4, .4, 3, 0); f.box(u2 + .0, w - .25, -D + .3, -.3, 11.3, 11.4, plain((.1, .1, .1), .9), 0)
    for a, b, zz in ((.0, 6.2, 12.2), (6.2, u0, 11.9), (u0, 17.2, 12.3), (17.2, u1, 11.9), (u1, 28.6, 12.2), (28.6, u2, 11.9)): g.box(a, b, -.3, 0, T1 - .01, zz - .1, B, 0) if zz > T1 else 0; corb(g, a + .1, b - .1, zz)
    for a, b in ((1.2, 5.3), (6.3, 10.4), (23.6, 28.2), (29.0, 33.5)): g.awn(a, b, 11.55, .4, 1.5, GM, .1, False, .1); [g.rod((u, .02, 10.4), (u, 1.35, 11.12), .05, (.05, .035, .03), 6) for u in (a + .3, b - .3)]
    [light(col, g.P(u, .6, 10.95), 20, .3, (1, .6, .28)) for u in (3.2, 8.3, 25.9, 31.2)]; f.box(u2, u2 + .25, -D, -.3, 8.0, HT, LS, 0); f.box(w - .25, w, -D, -.29, h2, HT, TB, 0); f.box(0, w, -D - .2, -D, h2, 11.9, B, 0)
    # 7th Street flank (viewer's left): Lincoln is at the right-hand end
    s = f.flank(False, D); P = (D - .3) / 7; op = [(P * i + 1.5, P * (i + 1) - 1.0) for i in range(7)]; s.wall(B, 0, D - .3, 0, h2, [(a, b, z0, z1) for a, b in op for z0, z1 in ((.9, 3.5), (4.95, 7.35))], t=.25); s.wall(B, 0, D - 2.6, h2, 12.0, [(a, b, 9.0, 10.95) for a, b in op[:6]], t=.25); s.cap(0, D - 2.6, 12.0, (.16, .06, .045)); s.cap(D - 2.6, D - .3, h2, (.16, .06, .045)); s.rail(D - 2.5, D - .3, h2 + .12, h2 + 1.05, -.1)
    for i, (a, b) in enumerate(op):
        s.box(P * i, P * i + .95, -.05, .16, 0, 8.6, B, 0); s.box(P * i - .02, P * i + .97, -.05, .22, 0, 2.7, S, 0); s.box(P * i - .04, P * i + .99, -.05, .27, 2.7, 2.86, ST)
        for z0, z1 in ((.9, 3.5), (4.95, 7.35), (9.0, 10.95)):
            if z0 > 8 and i > 5: continue
            s.pane(a, b, z0, z1, WR, 3, (.75,), y=-.1, room=1, lit=None); s.box(a - .12, b + .12, -.05, .08, z1, z1 + .2, ST); s.box(a - .1, b + .1, -.05, .09, z0 - .1, z0, ST)
    f.outline([(u2, HT + .15), (w, HT + .15)], y=.74, step=.24); f.outline([(u, zz + .28) for u, zz, _ in q], y=.2, step=.22); [f.outline([(a, 7.75), (b, 7.75)], y=.12, step=.24) for a, b in oA + oC]; f.done()

BUILDINGS = {'744': b744, '740': b740, '738': b738, '734': b734, '730': b730, '720': b720, '708': b708, '704': b704, 'tower': tower, '745': b745, '737': b737, '729': b729, '703': b703}
