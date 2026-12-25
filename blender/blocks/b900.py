"""900 block of Lincoln Avenue (9th to 10th Street), both sides."""
import facade
from facade import *
from blocks.b800l import F, stock, loft
class W(F):
    """A wall between any two street-level points p0 (viewer's left) and p1 (viewer's right), for side streets and angled corners."""
    def __init__(s, col, p0, p1, z=0., name='wall'):
        a, c = Vector((*p0, 0)), Vector((*p1, 0)); r = (c - a).normalized(); o = r.cross(Vector((0, 0, 1))); s.w = (c - a).length; s.col = col; s.seed = int(abs(p0[1] * 7 + p0[0])); R.seed(s.seed); street.R.seed(s.seed)
        s.M = Matrix((-r, o, (0, 0, 1))).transposed().to_4x4(); s.M.translation = (a + c) / 2 + Vector((0, 0, z)); s.b = Build(col, name)
    def done(s):
        for o in s.b.finish(): o.matrix_world = s.M
SHAKE = lambda: scanmat('roof_slates_02', (.30, .22, .15), scale=3.4, bump=1.4, dist=.05, keep=.45)
BRICK = lambda: scanmat('brick_wall_006', (.44, .185, .11), scale=2.75, bump=.9, dist=.012, keep=.6)   # 37 courses per tile, so a tile is about 2.75 m
GREY, DARK = (.27, .25, .23), (.045, .045, .045)

# ---- helpers ----
def pattern(kind, color, a=.3, b=.24):
    """Fish-scale shingles ('scale', any wall direction) or vertical boards ('vert')."""
    def f(N):
        g = N.n('NewGeometry'); s = N.n('SeparateXYZ', Vector=g.outputs['Position']); q = N.n('SeparateXYZ', Vector=N.n('NewGeometry').outputs['Normal']); u = N.m('ADD', N.m('MULTIPLY', s.outputs[1], N.m('GREATER_THAN', N.m('ABSOLUTE', q.outputs[0]), .5)), N.m('MULTIPLY', s.outputs[0], N.m('LESS_THAN', N.m('ABSOLUTE', q.outputs[0]), .5))); z = s.outputs[2]
        if kind == 'vert': fr = N.m('FRACT', N.m('DIVIDE', u, a)); sh = N.m('SUBTRACT', 1, N.step(N.m('ABSOLUTE', N.m('SUBTRACT', fr, .5)), .04, .09)); rid = u
        else:
            row = N.m('DIVIDE', z, b); half = N.m('MULTIPLY', N.m('FLOORED_MODULO', N.m('FLOOR', row), 2), .5); fx = N.m('SUBTRACT', N.m('FRACT', N.m('ADD', N.m('DIVIDE', u, a), half)), .5); arc = N.m('SUBTRACT', .52, N.m('SQRT', N.m('MAXIMUM', 0, N.m('SUBTRACT', .27, N.m('MULTIPLY', fx, fx))))); d = N.m('SUBTRACT', N.m('FRACT', row), N.m('MULTIPLY', arc, 1.25)); sh = N.m('SUBTRACT', 1, N.step(N.m('ABSOLUTE', d), .04, .16))
        c, r, n = scan(N, 'wood_peeling_paint_weathered', 1.3, .2, .003); t = N.n('MapRange', i0=N.noise(2.2, 4, .6, g.outputs['Position']), i1=.3, i2=.7, i3=.8, i4=1.1).outputs[0]; k = N.n('CombineColor', i0=t, i1=t, i2=t); N.out(principled(N, Base_Color=N.mix(1., N.mix(sh, (*color, 1), tuple(v * .3 for v in color) + (1,)), k.outputs[0], 'MULTIPLY'), Roughness=.7, Normal=N.n('Bump', Strength=.9, Distance=.012, Height=N.m('SUBTRACT', 1, sh), Normal=n).outputs[0]))
    return mat(f'{kind}{color}{a}{b}', f)
def shell2(f, h, dep, m='red', left=True, right=True, snow=True, hl=None, hr=None):
    """Like F.shell, but a side can be left out (built as its own wall) or given its own height."""
    m, w = Mt(m), f.w / 2
    if right: f.b.box(-w, -w + .25, -dep, -.29, 0, hr or h, m, 0)
    if left: f.b.box(w - .25, w, -dep, -.29, 0, hl or h, m, 0)
    f.b.box(-w + .01, w - .01, -dep - .2, -dep, 0, h, m, 0); f.b.box(-w + .01, w - .01, -dep, -.28, h - .62, h - .5, plain((.1, .1, .1), .9), 0)
    if snow: snow_slab(f.col, f.T(f.w / 2, -dep / 2 - .15, h - .5), f.w - .5, dep - .3, .42, .3, f.seed, 0)
def prism(b, pts, z0, z1, m, bv=0):
    """Vertical prism over a world-space polygon (b must be a Build without a frame)."""
    m = Mt(m); n = len(pts); a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1])); pts = pts if a > 0 else pts[::-1]; b.mesh([(x, y, z) for z in (z0, z1) for x, y in pts], [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m, bv)
def fix(f, u, z, w, h, fr, cols=1, rows=(), lit=.7, case=None, cw=.1, rise=0, y=-.12, blind=0, dep=1.6, room=(.5, .37, .24), snow=True, bar=.055, goods=None):
    """Fixed or casement window with its own small lamplit room. rows: transom bars as fractions of the height."""
    fm = Mt(fr); a, c = u - w / 2, u + w / 2; X = f.X; bx = lambda p, q, r, s, m=fm, y0=y - .04, y1=y + .04, bv=.005: f.box(p, q, y0, y1, r, s, m, bv)
    bx(a, a + bar, z, z + h); bx(c - bar, c, z, z + h); bx(a, c, z, z + bar + .01); (bx(a, c, z + h - bar, z + h) if not rise else f.ring(fm, a + bar, c - bar, z + h - rise, rise - bar, bar + .02, .04, 9, y)); [bx(a + w * i / cols - bar * .4, a + w * i / cols + bar * .4, z, z + h - rise * .15) for i in range(1, cols)]; [bx(a, c, z + h * r - bar * .45, z + h * r + bar * .45) for r in rows]
    f.b.quad([(X(c), y, z), (X(a), y, z), (X(a), y, z + h), (X(c), y, z + h)], glass()); rm = plain(room, .9); y0, e = min(y - .1, -.3), .22; f.box(a - e, c + e, y0 - dep, y0 - dep + .04, z - e, z + h + e, rm, 0); [f.box(q - .02, q + .02, y0 - dep, y0, z - e, z + h + e, rm, 0) for q in (a - e, c + e)]; f.box(a - e, c + e, y0 - dep, y0, z + h + e, z + h + e + .03, rm, 0); f.box(a - e, c + e, y0 - dep, y0, z - e - .03, z - e, rm, 0)
    zw = z - e + (h + 2 * e) * .36; f.box(a - e, c + e, y0 - dep, y0 - dep + .06, z - e, zw, plain(tuple(v * .45 for v in room), .8), 0)
    if w > .7 and h > .9: pw, pu = R.uniform(.2, .32) * min(w, 1.8), u + R.uniform(-.2, .2) * w; f.box(pu - pw, pu + pw, y0 - dep, y0 - dep + .07, zw + h * .16, zw + h * .48, plain((.12, .07, .04), .4)); f.box(pu - pw + .05, pu + pw - .05, y0 - dep, y0 - dep + .08, zw + h * .16 + .05, zw + h * .48 - .05, plain(R.choice([(.5, .3, .15), (.15, .25, .3), (.45, .42, .3), (.3, .08, .06)]), .6), 0)
    if blind:
        cm = mat('drape', lambda N: N.out(N.n('MixShader', i0=.5, i1=N.n('BsdfDiffuse', Color=(.62, .5, .36, 1)), i2=N.n('BsdfTranslucent', Color=(.66, .5, .32, 1)))))
        for sg in (-1, 1): op = R.uniform(.16, .3) * w; V = [(X(u + sg * (w / 2 + .04 - op * k / 16 * (1 - .25 * (1 - t)))), y - .16 + .025 * math.sin(k * 2.2), z - .05 + t * (h + .1)) for k in range(17) for t in (0, 1)]; f.b.mesh(V, [(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1) for k in range(16)], cm)
    if blind: bm = mat('blind', lambda N: N.out(N.n('MixShader', i0=.55, i1=N.n('BsdfDiffuse', Color=(.75, .66, .5, 1)), i2=N.n('BsdfTranslucent', Color=(.8, .68, .48, 1))))); f.b.quad([(X(c), y - .1, z + h * (1 - blind)), (X(a), y - .1, z + h * (1 - blind)), (X(a), y - .1, z + h), (X(c), y - .1, z + h)], bm)
    if goods: [f.box(p - .13, p + .13, y0 - .5, y0 - .25, z - e, z + R.uniform(.2, .7) * h, plain(R.choice(goods), .6), .03) for p in [a + .3 + i * .42 for i in range(max(1, int((w - .4) / .42)))]]
    if lit: light(f.col, f.P(u, y0 - dep * .5, z + h + e - .05), 36 * lit * w * min(h, 2), w * .8, (1, R.uniform(.52, .62), R.uniform(.24, .33)), sy=dep * .5)
    if case: cm = Mt(case); f.box(a - cw, a, -.02, .05, z - .02, z + h + .02, cm); f.box(c, c + cw, -.02, .05, z - .02, z + h + .02, cm); f.box(a - cw - .04, c + cw + .04, -.02, .09, z + h, z + h + cw * 1.3, cm); f.box(a - cw - .04, c + cw + .04, -.1, .12, z - .09, z, cm)
    if snow: snow_slab(f.col, f.T(u, .02, z), w + (.2 if case else 0), .2, .08, .04, f.seed + u)
def door(f, u, z, w, h, wood, y=-.12, glassy=.5, oval=False, frame=None, lit=.5, knob=1):
    """Panelled door leaf; glassy = share of the height that is glass, 0 for a solid door."""
    d = scanmat('dark_wooden_planks', wood, keep=.1) if isinstance(wood, tuple) else Mt(wood); a, c = u - w / 2, u + w / 2; hg = h * glassy; s = .12
    if frame: fm = Mt(frame); f.box(a - .09, a, y - .08, y + .07, z, z + h + .09, fm); f.box(c, c + .09, y - .08, y + .07, z, z + h + .09, fm); f.box(a, c, y - .08, y + .07, z + h, z + h + .09, fm)
    f.box(a, c, y - .03, y + .02, z, z + h - hg - (.12 if hg else 0), d)
    if hg: f.box(a, a + s, y - .03, y + .02, z + h - hg - .12, z + h, d); f.box(c - s, c, y - .03, y + .02, z + h - hg - .12, z + h, d); f.box(a + s, c - s, y - .03, y + .02, z + h - .12, z + h, d); fix(f, u, z + h - hg - .12, w - 2 * s, hg, wood if not isinstance(wood, tuple) else d, 1, (), lit, y=y, dep=.7, snow=False, bar=.02)
    n = 2; [f.box(a + s + (w - 2 * s) * i / n + .04, a + s + (w - 2 * s) * (i + 1) / n - .04, y, y + .035, z + .16, z + max(.4, h - hg - .28), d, .012) for i in range(n)]
    if knob: f.box(c - .1, c - .05, y, y + .08, z + .95, z + 1.15, plain((.7, .5, .2), .25, 1))
def recess(f, a, c, h, dep, m, z=0, floor=(.32, .3, .28), lamp=40):
    """Porch cut into the wall: side walls, ceiling, floor and a ceiling light."""
    m = Mt(m); f.box(a - .06, a, -dep, -.29, 0, h + .05, m, 0); f.box(c, c + .06, -dep, -.29, 0, h + .05, m, 0); f.box(a, c, -dep, -.01, h, h + .06, m, 0); f.box(a, c, -dep, -.005, 0, z + .02, scanmat('white_stucco', floor, scale=1.3, bump=.6, keep=.2), 0)
    if lamp: light(f.col, f.P((a + c) / 2, -dep * .5, h - .05), lamp, .25, (1, .64, .33))
def mansard(f, u0, u1, pts, m=None, cover=(0, 0, 1), snow=.12, bottom=True):
    """Shingled roof apron whose profile is [(y, z), ...] from the top down; cover = share of each strip under snow, from its lower edge."""
    m = Mt(m) if m else SHAKE(); X = f.X; zb = pts[-1][1]
    for (y0, z0), (y1, z1), cv in zip(pts, pts[1:], cover):
        f.b.mesh([(X(u0), y0, z0), (X(u1), y0, z0), (X(u1), y1, z1), (X(u0), y1, z1)], [(0, 1, 2, 3)], m); L = math.hypot(y1 - y0, z1 - z0)
        if snow and cv: snow_slab(f.col, f.T((u0 + u1) / 2, y1 + (y0 - y1) * cv / 2, z1 + (z0 - z1) * cv / 2) @ Matrix.Rotation(math.atan2(z0 - z1, y1 - y0), 4, 'X'), u1 - u0 - .04, L * cv, snow, .08, f.seed + z0, .0)
    for u in (u0, u1): v = [(X(u), y, z) for y, z in pts] + [(X(u), pts[0][0], zb)]; f.b.mesh(v, [tuple(range(len(v)))[::1 if u == u0 else -1]], m)
    if bottom: f.box(u0, u1, pts[0][0], pts[-1][0] - .01, zb - .04, zb, (.12, .09, .07), 0)
    icicles(f.col, f.P(u0, pts[-1][0], zb), f.P(u1, pts[-1][0], zb), 3, .32)
def caps(f, u0, u1, z, parts, snow=True, ret=.04):
    """Stacked cornice: parts = [(z0, z1, out, material), ...] relative to z."""
    for a, c, o, m in parts: f.box(u0 - o * ret * 8, u1 + o * ret * 8, -.3, o, z + a, z + c, m)
    t, o = parts[-1][1], parts[-1][2]
    if snow: snow_slab(f.col, f.T((u0 + u1) / 2, o / 2 - .15, z + t), u1 - u0 + .5 * o, .3 + o, .2, .06, f.seed + u0); icicles(f.col, f.P(u0, o, z + t - .02), f.P(u1, o, z + t - .02), 3, .3)
def awning(f, u0, u1, z, drop, out, m, val=.17, cover=.45, snow=.09):
    """Canvas awning with snow only where it holds, near the top, so the colour still shows."""
    f.awn(u0, u1, z, drop, out, m, val, snow=0); L = math.hypot(out, drop) * cover; k = .03 + cover / 2; snow_slab(f.col, f.T((u0 + u1) / 2, .02 + out * k, z - drop * k) @ Matrix.Rotation(math.atan2(drop, out), 4, 'X'), u1 - u0 - .1, L, snow, .06, f.seed + u0, .02); icicles(f.col, f.P(u0, out, z - drop - val), f.P(u1, out, z - drop - val), 2, .25)
def disc(f, u, z, r, y0, y1, m, n=40, bv=.01): o = [(math.cos(i * 2 * PI / n) * r, math.sin(i * 2 * PI / n) * r) for i in range(n)]; f.b.mesh([(f.X(u + a), y, z + b) for y in (y1, y0) for a, b in o], [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], Mt(m), bv)
def greens(f, u0, u1, y, z, r=.13): street.garland(f.col, f.P(u0, y, z), f.P(u1, y, z), 0, 22, r)
def wr(f, u, z, y=.06, r=.26): street.wreath(f.col, f.M @ TRS(f.X(u), y, z, PI), r)
def dia(f, u, z, w, h, m, y=.03): m = Mt(m); f.b.mesh([(f.X(u + a), yy, z + b) for yy in (y, -.05) for a, b in ((w / 2, 0), (0, h / 2), (-w / 2, 0), (0, -h / 2))], [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, .006)

def sanst(f, u, z, t, size, color, y=.06, em=.3, bold=.05, ext=.012):
    """Heavy lower-case sans lettering (the kit fonts have none)."""
    o = f.text(u, z, t, size, 'sans', color, y, em, ext=ext); o.data.font = bpy.data.fonts.load('<builtin>', check_existing=True); o.data.offset = size * bold; o.data.space_character = 1.12; return o
def bare(call):
    """Runs a F.store call without the kit's deep interior, for corners where two rooms would collide."""
    keep = facade.interior; facade.interior = lambda *a: None
    try: call()
    finally: facade.interior = keep
def wl(f, m, u0, u1, z0, z1, holes=(), y=0, t=.3): f.wall(m, u0, u1, z0, z1, [h for h in holes if h[3] > z0 + 1e-3 and h[2] < z1 - 1e-3 and h[1] > u0 and h[0] < u1], y, t)
def nook(f, u0, u1, z0, z1, dep, wall=(.5, .36, .22), pics=True, y=-.12):
    """Shallow lit display space hung with small framed pictures."""
    m = plain(wall, .8); b, X = f.box, f.X; b(u0, u1, y - dep - .04, y - dep, 0, z1, m, 0); [b(q - .02, q + .02, y - dep, min(y, -.3), 0, z1, m, 0) for q in (u0, u1)]; b(u0, u1, y - dep, min(y, -.3), z1, z1 + .04, m, 0); b(u0, u1, y - dep, min(y, -.3), z0 - .12, z0 - .02, scanmat('wood_table_001'), 0)
    C = [(.45, .2, .08), (.1, .2, .32), (.6, .5, .3), (.12, .25, .14), (.5, .07, .05), (.65, .62, .55)]; n = max(1, int((u1 - u0) / .75)); d = plain((.09, .055, .03), .4)
    if pics:
        for i in range(n):
            u = u0 + (u1 - u0) * (i + .5) / n; a, h, v = R.uniform(.22, .32), R.uniform(.35, .6), z0 + R.uniform(.55, .8); b(u - a, u + a, y - dep, y - dep + .04, v, v + h, d); b(u - a + .05, u + a - .05, y - dep, y - dep + .046, v + .05, v + h * .5, plain(R.choice(C), .5), 0); b(u - a + .05, u + a - .05, y - dep, y - dep + .046, v + h * .5, v + h - .05, plain(R.choice(C), .5), 0)
            t = R.uniform(.16, .3); b(u - t / 2, u + t / 2, y - .5, y - .5 + t, z0 - .02, z0 + t, plain(R.choice(C), .4), .02)
    bulbs(f.col, [f.P(u0 + .1 + i * .16, y - .08, z1 - .1 - .05 * math.sin(i * .9)) for i in range(int((u1 - u0 - .1) / .16))], GOLD, .011); light(f.col, f.P((u0 + u1) / 2, y - dep * .5, z1 - .05), 70 * (u1 - u0), (u1 - u0) * .7, (1, .64, .34), sy=dep * .4)

# ---- even (northeast) side ----
def b942(col, z):
    """Gas station: long shake mansard store with a red word band, and a cream canopy over the pumps."""
    sh, ST, RED = SHAKE(), scanmat('stone_wall', (.42, .33, .25), scale=.8, bump=1., dist=.04, keep=.4), (.55, .02, .03); s0, s1, d = 387.4, 409.3, 29.9; H, zm = 4.05, 2.75; brn = clap((.16, .09, .06), .2)
    f = F(col, -1, s0, s1, d, z, '942'); w = f.w; g = W(col, (-d - 13.2, s0), (-d, s0), z, '942s'); shell2(f, 3.5, 13.2, 'whitebrick', left=False); ws = (.62, .6, .55)
    f.wall(brn, 0, w, zm - .2, 3.6); g.wall(brn, 0, g.w - .3, 2.35, 3.6)
    mansard(f, -1.15, w + .6, [(.0, H), (.55, 3.85), (1.15, zm)], sh, (1, .22), .16); mansard(g, 0, g.w + 1.15, [(.0, H), (.55, 3.85), (1.15, zm)], sh, (1, .22), .16)
    def front(q, us, words):
        a, c = us[0], us[-1]; q.wall(ST, a, c, 0, .5); q.box(a - .02, c + .02, -.25, .1, .5, .6, ws); q.box(a, c, -.08, .02, 1.98, 2.35, RED); n = len(us) - 1
        for p, r, t in zip(us, us[1:], words): q.b.quad([(q.X(r), -.06, .6), (q.X(p), -.06, .6), (q.X(p), -.06, 1.98), (q.X(r), -.06, 1.98)], glass()); q.box(p - .03, p + .03, -.1, .04, .6, 2.36, (.6, .6, .6)); t and q.text((p + r) / 2, 2.165, t, .17, 'sans', (.95, .93, .9), .035, .25)
        q.box(c - .03, c + .03, -.1, .04, .6, 2.36, (.6, .6, .6)); q.box(a, c, -.1, .05, 2.34, 2.42, ws)
    front(f, [0, 1.25, 2.5, 3.75, 5.0], ['SODA', 'COFFEE', 'SNACKS', 'ICE']); front(g, [g.w - 4.6, g.w - 3.1, g.w - 1.55, g.w], ['', 'POPCORN', 'CANDY'])
    rm, sf = plain((.55, .5, .42), .8), plain((.62, .62, .6), .5); f.box(.05, 5, -4.7, -4.65, 0, 2.6, rm, 0); f.box(4.96, 5, -4.65, -.3, 0, 2.6, rm, 0); f.box(.05, 5, -4.65, -.12, 2.56, 2.6, rm, 0); f.box(.05, 5, -4.65, -.12, 0, .03, rm, 0); CO = [(.40, .05, .045), (.52, .34, .08), (.08, .17, .32), (.62, .58, .50), (.10, .22, .11), (.30, .18, .10), (.66, .64, .60)]
    for u0, u1, y0, y1, n in ((.4, 4.7, -4.6, -4.3, 5), (1.2, 4.2, -2.9, -2.5, 3), (1.2, 4.2, -1.5, -1.1, 3)):
        for j in range(n): zz = .25 + j * .42; f.box(u0, u1, y0, y1, zz, zz + .03, sf, 0); [f.box(u0 + .03 + i * .2, u0 + .19 + i * .2, y0 + .03, y1 - .02, zz + .03, zz + R.uniform(.18, .32), plain(R.choice(CO), .35), 0) for i in range(int((u1 - u0) / .2))]
    [(f.box(u - .6, u + .6, y - .1, y + .1, 2.5, 2.56, glow((1, .93, .82), 5), 0), light(col, f.P(u, y, 2.45), 130, 1., (1, .88, .7))) for u, y in ((1.4, -2.), (3.6, -2.), (2.5, -3.7))]
    f.wall(brn, 5, 8.3, 0, 2.56, [(5.35, 6.35, 0, 2.3)]); door(f, 5.85, 0, .95, 2.15, (.05, .05, .05), glassy=.8, frame=(.5, .5, .5)); f.board(7.3, 2.35, 1.35, .5, (.8, .8, .78), y=.06, edge=(.1, .1, .1)); f.text(7.3, 2.35, 'AUTO SERVICE', .2, 'sans', (.05, .05, .06), .07); g.wall(ST, 3.2, 4.2, 0, 2.1, y=.5, t=1.1); g.wall('whitebrick', 0, g.w - 4.6, 0, 2.36); [g.box(4.4 + i * .27, 4.6 + i * .27, .75, .82, .05, 1.95, (.42, .43, .33)) for i in range(16)]; g.box(4.3, 8.7, .7, .75, .4, .5, (.42, .43, .33)); g.box(4.3, 8.7, .7, .75, 1.5, 1.6, (.42, .43, .33))
    # garage: three glazed roll-up doors between stone piers
    f.box(8.3, w, -.3, .28, 2.3, 2.7, ST, 0); f.box(9.2, w - .9, .28, .33, 2.32, 2.62, RED); [f.text(u, 2.47, t, .18, 'sans', (.95, .93, .9), .345, .25) for u, t in ((11.2, 'BRAKES'), (13.2, 'SHOCKS'), (15.7, 'WHEEL BALANCING'), (18.9, 'ALIGNMENT'))]; [f.box(a, c, -.3, .3, 0, 2.3, ST, 0) for a, c in ((8.3, 9.2), (w - .9, w))]
    for i in range(3):
        a = 9.2 + i * (w - 10.1) / 3; c = a + (w - 10.1) / 3; [f.box(q - .1, q + .1, -.2, .2, 0, 2.3, (.8, .8, .78)) for q in (a + .1, c - .1)]; fix(f, (a + c) / 2, .02, c - a - .4, 2.26, (.78, .78, .75), 4, (.2, .4, .6, .8), .55, y=.02, dep=3.2, snow=False)
        rb, m = plain((.022, .022, .024), .75), (a + c) / 2; f.box(a + .1, c - .1, -3.45, -.32, -.02, .03, plain((.30, .29, .27), .7), 0); [f.box(m + p, m + p + .06, q, q + .06, .03, .1, rb, 0) for p in (.4, 1.04) for q in (-2.86, -2.55)]; tc = plain((.36, .03, .025) if i != 1 else (.05, .09, .18), .3, .2, coat=.4); f.box(m + .35, m + 1.15, -2.9, -2.45, .1, 1.05, tc, .015); [f.box(m + .4, m + 1.1, -2.45, -2.43, .16 + .22 * j, .34 + .22 * j, tc, .008) for j in range(4)]; [f.box(m + .5, m + 1., -2.43, -2.41, .28 + .22 * j, .3 + .22 * j, plain((.6, .6, .6), .3, 1), 0) for j in range(4)]
        for x, k in ((m - 1.05, 5), (m - .35, 3 + i % 2)): [loft(f.b, [(f.X(x), -2.3, zz + .19, .19, .19), (f.X(x), -2.3, zz + .2, .28, .28), (f.X(x), -2.3, zz + .16, .325, .325), (f.X(x), -2.3, zz + .04, .325, .325), (f.X(x), -2.3, zz, .28, .28)], rb, 18) for zz in [.03 + .205 * j for j in range(k)]]
    f.done(); g.done()
    # canopy over the pumps
    k = F(col, -1, 382.2, 398.0, 18.1, z, '942c'); cr = plain((.62, .55, .40), .45); wh = plain((.8, .8, .78), .4); kw = k.w; k.box(0, kw, -7.6, 0, 4.25, 5.2, cr, .02); k.box(.1, kw - .1, -7.5, -.1, 4.2, 4.26, wh, 0); gr = plain((.2, .17, .12), .6)
    for dz in (.3, .56, .82): k.box(-.012, kw + .012, -7.612, .012, 4.25 + dz, 4.275 + dz, gr, 0)
    snow_slab(col, k.T(kw / 2, -3.8, 5.2), kw - .05, 7.5, .36, .2, 3, 0); icicles(col, k.P(0, .01, 4.25), k.P(kw, .01, 4.25), 2, .3)
    for u in (2.6, 12.2):
        for y in (-1.6, -5.9): k.box(u - .16, u + .16, y - .16, y + .16, 0, 4.22, wh, .02); k.box(u - .17, u + .17, y - .17, y + .17, 0, .55, (.12, .2, .3)); k.box(u - .17, u + .17, y - .17, y + .17, .55, .8, RED)
        k.box(u - .45, u + .45, -6.4, -1.1, 0, .16, 'concrete', .02); snow_slab(col, k.T(u, -3.75, .16), .7, 3.6, .07, .06, u)
        for y in (-2.9, -4.6): k.box(u - .28, u + .28, y - .42, y + .42, .16, 1.95, wh, .03); k.box(u - .3, u + .3, y - .45, y + .45, 1.95, 2.2, RED, .03); [k.box(*q, y - .3, y + .3, 1.15, 1.6, glow((.6, .75, 1), 1.2), 0) for q in ((u + .28, u + .29), (u - .29, u - .28))]; k.box(u - .285, u + .285, y - .32, y + .32, .3, .95, (.08, .08, .09)); snow_slab(col, k.T(u, y, 2.2), .56, .86, .1, .06, y)
        for y in (-2.4, -5.0): k.box(u + 1.6, u + 2.2, y - .3, y + .3, 4.14, 4.2, glow((1, .93, .82), 6), 0); light(col, k.P(u + 1.9, y, 4.1), 150, .55, (1, .9, .76))
    k.board(2.0, 4.73, 3.0, .66, (.5, .02, .03), y=.09, edge=(.8, .8, .78)); k.text(2.0, 4.73, 'GAS & SERVICE', .4, 'sans', (1, .97, .93), .11, .9)
    a, c = 1.0, 3.2; k.box(a, c, 2.35, 2.75, .45, 1.95, (.75, .75, .74), .02); k.box(a + .08, c - .08, 2.75, 2.77, .53, 1.87, RED); k.box(2.15, c - .1, 2.77, 2.78, .55, .85, (.02, .22, .12)); [k.box(q - .06, q + .06, 2.5, 2.6, 0, .45, RED) for q in (a + .45, c - .45)]; k.text(1.6, 1.62, 'GAS', .3, 'sans', (1, .97, .93), 2.785, .8); [k.text(2.68, 1.68 - i * .325, t, .27, 'sans', (1, .97, .93), 2.79, .9) for i, t in enumerate(('2.89', '3.19', '3.49', '3.59'))]; snow_slab(col, k.T((a + c) / 2, 2.55, 1.95), c - a, .4, .12, .05, 2); k.done()

def b928(col, z):
    """Lorenz Building (1900): two storeys of orange brick, tall arched windows, shake apron with a gilt name band."""
    s0, s1, d = 414.6, 426.3, 13.8; f = F(col, -1, s0, s1, d, z, '928'); w = f.w; h = 9.75; m = BRICK(); fr = (.09, .11, .13); shell2(f, 9.0, 25.9, m, left=False)
    W2 = ((2.45, .95, .28), (w / 2, 1.9, .4), (w - 2.45, .95, .28)); f.wall(m, 0, w, 3.2, h, [f.hole(u, 5.2, a, 2.7 + (r - .28), r) for u, a, r in W2])
    for u, a, r in W2: hh = 2.7 + r - .28; fix(f, u, 5.2, a, hh, fr, 2 if a > 1 else 1, (.42, .78), R.uniform(.5, .9), rise=r, y=-.14, blind=.3, bar=.075); [f.ring(m, a0 := u - a / 2 - .02 - .13 * i, 2 * u - a0, 5.2 + hh - r, r + .1 * i, .13, .05 + .03 * i, 13) for i in range(2)]; f.box(u - a / 2 - .15, u + a / 2 + .15, -.1, .09, 5.06, 5.2, 'stonetrim')
    for u0, u1 in ((0, .55), (w - .55, w)): f.box(u0, u1, -.3, .14, 8.5, h + .45, m, 0); [f.box(u0 + .0, u1, -.1, .14 - .035 * i, 8.5 - .14 * i, 8.5 - .14 * (i - 1), m, 0) for i in (1, 2, 3)]; f.box(u0 - .05, u1 + .05, -.36, .2, h + .45, h + .6, 'stonetrim'); snow_slab(col, f.T((u0 + u1) / 2, -.08, h + .6), .6, .5, .2, .05, u0)
    c = w / 2; f.box(c - .2, c + .2, -.3, .14, 8.55, h + .3, m, 0); [f.box(c - .2 + .04 * i, c + .2 - .04 * i, -.1, .14 - .035 * i, 8.55 - .15 * i, 8.55 - .15 * (i - 1), m, 0) for i in (1, 2, 3)]; f.box(c - .27, c + .27, -.36, .2, h + .3, h + .44, 'stonetrim'); snow_slab(col, f.T(c, -.08, h + .44), .5, .5, .18, .05, 4)
    for u0, u1 in ((.55, c - .2), (c + .2, w - .55)):
        [f.box(u0, u1, -.1, .02 + .02 * i, 8.42 + .13 * i, 8.5 + .13 * i, m, 0) for i in range(5)]; f.dent(m, u0 + .05, u1 - .05, 9.18, 9.34, 0, .07, .42, .3); f.dent(m, u0 + .2, u1 - .2, 9.1, 9.18, 0, .04, .42, .3); f.cope('stonetrim', [(u0, h), (u1, h)], .13)
    # street level: raised shop floor behind brick planters, all under the apron
    q = F(col, -1, s0, s1, d, z + .42, '928g'); q.store(.5, w - .5, 2.45, [-1.7, 3.2, -2.2, 3.4], fr, 'red2', 'gallery', bz=.35, tz=.0, door=(.1, .11, .12), mull=1.6); q.done(); [f.box(a, b, -.3, .0, 0, 3.3, m, 0) for a, b in ((0, .5), (w - .5, w))]; f.box(.5, w - .5, -.35, -.02, 0, .3, 'concrete', 0); f.box(.5, w - .5, -.3, .02, 2.85, 3.3, (.33, .04, .035))
    k = (w - 1) / 10.5; ds = (.5, .5 + 1.7 * k), (.5 + 4.9 * k, .5 + 7.1 * k); [(f.box(a, b, -.05, .32, 0, .3, 'stonetrim', .02), f.box(a - .1, b + .1, -.05, .64, 0, .15, 'stonetrim', .02)) for a, b in ds]
    for a, b in ((.5 + 1.85 * k, .5 + 4.75 * k), (.5 + 7.25 * k, w - .5)): f.box(a, b, .1, .62, 0, .82, m, 0); f.box(a - .03, b + .03, .08, .65, .82, .88, 'stonetrim'); greens(f, a + .15, b - .15, .36, .98, .16)
    mansard(f, 0, w, [(.02, 5.0), (.32, 4.3), (.75, 3.62), (1.25, 3.22)], None, (0, 0, .7), .11); f.box(0, w, -.02, 1.2, 2.85, 3.2, GREY); L = [.12 + i * (w - .24) / 5 for i in range(6)]
    for i, (a, b) in enumerate(zip(L, L[1:])):
        f.box(a + .05, b - .05, 1.15, 1.215, 2.9, 3.15, (.5, .04, .04), .004)
        if i in (0, 4): u = (a + b) / 2; f.box(u - .13, u + .13, 1.2, 1.23, 2.99, 3.06, GREY, .004); f.box(u - .035, u + .035, 1.2, 1.23, 2.92, 3.13, GREY, .004)
    f.box(L[1] + .05, L[4] - .05, 1.2, 1.222, 2.9, 3.15, (.5, .04, .04), 0); f.text(w / 2, 3.025, 'THE LORENZ BUILDING', .25, 'serif', (1, .7, .28), 1.24, .7, .5); [light(col, f.P(u, .6, 2.8), 40, .3, (1, .62, .32)) for u in (2.5, 9.2)]; f.outline([(0, 2.83), (w, 2.83)], step=.24, y=1.24); f.done()
    # exposed northwest wall, seen across the filling station
    g = W(col, (-d - 25.9, s0 - .015), (-d - .001, s0 - .015), z, '928s'); gw = g.w; H = [(4.2, 1.1, .95, 1.5), (13.6, 1.1, .95, 1.75), (20.6, 1.0, 1.9, 1.75), (12.9, 5.0, 1.0, 1.95), (18.2, 5.0, 1.0, 1.95), (22.2, 5.0, 1.0, 1.95)]; g.wall(m, 0, gw, 0, 8.4, [g.hole(*q) for q in H]); T = [(0, 8.5), (7, 8.5), (7, 8.85), (14, 8.85), (14, 9.25), (20.5, 9.25), (20.5, 9.75), (gw, 9.75)]; g.prof(m, T, 8.4); g.cope('stonetrim', T[:-1] + [(gw - .3, 9.75)], .1)
    for u, zz, a, b in H: fix(g, u, zz, a, b, fr, 2 if a > 1.5 else 1, (.5,), R.choice((0, .5, .8)), y=-.14, blind=.35); g.box(u - a / 2 - .1, u + a / 2 + .1, -.05, .06, zz - .12, zz, 'stonetrim'); g.box(u - a / 2 - .12, u + a / 2 + .12, -.05, .05, zz + b, zz + b + (.55 if a > 1.5 else .14), (.13, .15, .18))
    g.box(0, gw, -.1, .04, 0, .45, 'ledge', 0); g.done()

def b924(col, z):
    """VFW Post 4264: plain red brick front with cream courses, a white window band and a porch door at the right."""
    f = F(col, -1, 426.3, 434.9, 13.7, z, '924'); w, h = f.w, 6.45; m = 'red2'; m = scanmat('factory_brick', (.52, .17, .11), scale=.86, bump=.9, dist=.01, keep=.25); shell2(f, h, 25.9, 'whitebrick'); cm = scanmat('yellow_brick', (.66, .55, .36), scale=1.95, bump=.7, keep=.3)
    f.wall(m, 0, w, 0, h, [(1.62, 2.5, 1.86, 2.14), (3.3, 5.6, 1.02, 2.26), (6.45, 8.3, 0, 2.62)]); [f.box(a, b, -.1, .012, p, q, cm, 0) for a, b, p, q in ((.02, w - .02, 6.24, 6.32), (.02, w - .02, 6.05, 6.18), (.02, w - .02, 2.98, 3.05))]; f.cope((.2, .19, .18), [(0, h), (w, h)], .09)
    fix(f, 2.06, 1.86, .88, .28, (.1, .1, .1), lit=.5, snow=False); f.box(1.58, 2.54, -.1, .05, 1.76, 1.86, cm); fix(f, 4.45, 1.02, 2.3, 1.24, (.85, .85, .83), 4, (), 1., (.85, .85, .83), .07, blind=.45, bar=.09); recess(f, 6.45, 8.3, 2.62, 1.5, (.5, .5, .5), .54, lamp=55); [f.box(6.45, 8.3, -1.4 + .02, -.42 + .3 * i, 0, .54 - .18 * i, (.6, .6, .58), .01) for i in range(3)]
    f.box(6.45, 8.3, -1.55, -1.5, .5, 2.62, (.5, .5, .5), 0); door(f, 7.1, .56, .95, 2.0, (.32, .16, .07), -1.44, .22, frame=(.6, .6, .58)); white = (.92, .91, .88); f.text(6.95, 4.02, 'V F W', .72, 'sans', white, .05, .12, ext=.03); f.text(7.3, 3.5, '4264', .42, 'sans', white, .05, .12, ext=.025); f.text(4.3, 3.27, 'SCHUBRING - CRUSE', .44, 'sans', white, .04, .12, ext=.02); f.goose(6.95, 4.62, 22); f.goose(4.3, 3.75, 14); wr(f, 4.45, 5.2, .06, .5); f.outline([(0, h + .02), (w, h + .02)], step=.24, y=.1); f.done()

def b912(col, z):
    """Steamboat Smokehouse: tan clapboard false front, raised centre with a big Roman clock, two green awnings."""
    f = F(col, -1, 434.9, 450.3, 13.5, z, '912'); w, c = f.w, f.w / 2; tan, TR, TL, CP = clap((.52, .45, .32), .135), (.25, .23, .21), (.15, .23, .25), (.055, .055, .06); shell2(f, 6.2, 34, 'ledge'); a0, a1 = c - 2.15, c + 2.15
    f.wall(tan, 0, w, 0, 6.2, [(2.0, 6.55, 0, 3.05), (6.85, 8.55, 0, 3.05), (w - 6.55, w - 2.0, 0, 3.05)]); f.wall(tan, a0, a1, 6.2, 7.1)
    for u0, u1 in ((0, a0 + .02), (a1 - .02, w)): caps(f, u0, u1, 6.2, [(-.12, .2, .07, TR), (.2, .27, .14, TL), (.27, .36, .22, TR), (.36, .44, .3, CP)])
    for u0, u1 in ((1.45, a0 + .02), (a1 - .02, w - 1.45)): caps(f, u0, u1, 5.55, [(-.1, .18, .09, TR), (.18, .25, .15, TL), (.25, .32, .22, CP)])
    caps(f, a0, a1, 7.1, [(-.1, .16, .07, TL), (.16, .3, .15, TR), (.3, .4, .24, TL), (.4, .48, .33, CP)]); [f.box(u - .1, u + .1, -.05, .12, 6.7, 7.0, TL) for u in (a0 + .1, a1 - .1)]
    for u0, u1 in ((0, .36), (1.5, 1.86), (w - 1.86, w - 1.5), (w - .36, w)): f.box(u0, u1, -.05, .06, 0, 6.12 if u0 < .1 or u1 > w - .1 else 5.45, TR)
    for u0, u1 in ((.36, 1.5), (w - 1.5, w - .36)): f.box(u0, u1, -.05, .025, 4.35, 5.98, 'whitebrick', 0); caps(f, u0 - .3, u1 + .3, 4.1, [(0, .17, .09, TR), (.17, .25, .16, CP)], ret=0); f.box(u0, u1, -.05, .05, 2.95, 3.08, TR)
    for u0 in (2.0, w - 6.55): f.store(u0, u0 + 4.55, 3.05, [1], TR, tan, 'bar', bz=.78, tz=0, mull=1.14); f.box(u0 - .1, u0 + 4.6, -.05, .07, .72, .86, TR); [f.box(u0 + 4.55 * i / 4 - .1, u0 + 4.55 * i / 4 + .1, -.06, .05, .84, 3.05, TR) for i in (1, 2, 3)]; awning(f, u0 - .12, u0 + 4.67, 4.2, 1.05, 1.0, (.008, .10, .072), .17); bulbs(col, [f.P(u0 - .1 + i * .2, 1.04, 2.94 - .04 * abs(math.sin(i))) for i in range(24)], GOLD, .017)
    f.store(6.85, 8.55, 3.05, [-1.7], TR, TR, 'lit', bz=.7, tz=0, door=(.16, .08, .04)); [f.box(u0, u1, -.05, .16, 0, 4.4, TR) for u0, u1 in ((6.5, 6.85), (8.55, 8.9))]; f.box(6.85, 8.55, -.2, .1, 3.02, 4.4, clap((.5, .47, .38), .135)); caps(f, 6.4, 9.0, 4.4, [(0, .2, .2, TR), (.2, .28, .27, TL), (.28, .36, .36, CP)])
    f.board(c, 3.72, 1.5, .8, (.015, .013, .013), y=.15, edge=(.45, .06, .02)); f.text(c, 3.9, 'Steamboat', .36, 'lob', (1, .97, .9), .165, .3); f.text(c, 3.55, 'Smokehouse', .36, 'lob', (1, .97, .9), .165, .3); f.goose(c, 4.95, 9, out=.8)
    u = 3.95; f.board(u, 5.06, 2.3, .3, (.22, .3, .31), y=.05); f.board(u, 4.62, 2.3, .3, (.22, .3, .31), y=.05); f.board(u, 4.84, 1.75, .66, (.015, .013, .013), y=.09, edge=(.03, .03, .03)); f.box(u - .83, u + .83, .08, .1, 4.74, 5.02, (.82, .78, .7), .004); f.text(u, 5.09, 'THE', .15, 'sans', (.75, .06, .03), .1, .3); f.text(u, 4.875, 'SMOKEHOUSE', .33, 'sans', (.50, .015, .012), .108, .05); f.text(u, 4.63, 'REAL HICKORY SMOKED PIT B-B-Q', .15, 'sans', (1, .97, .9), .1, .3); f.goose(u, 5.2, 34, out=.7)
    v = 6.25; disc(f, c, v, .62, -.05, .14, (.36, .33, .25)); disc(f, c, v, .53, -.05, .152, mat('dial', lambda N: N.out(principled(N, Base_Color=(.8, .8, .72, 1), Roughness=.4, Emission_Color=(1, .86, .62, 1), Emission_Strength=.55)))); blk = (.012, .012, .012)
    for i, t in enumerate('XII I II III IV V VI VII VIII IX X XI'.split()): a = i * PI / 6; o = f.text(c + math.sin(a) * .42, v + math.cos(a) * .42, t, .15, 'old', blk, .156, ext=.004); o.matrix_world = o.matrix_world @ Matrix.Rotation(-a, 4, 'Z')
    for a, L, r in ((2 * PI * 5.17 / 12, .24, .022), (2 * PI * .17, .37, .015)): s, k = math.sin(a), math.cos(a); f.b.mesh([(f.X(c + s * q + k * e), y, v + k * q - s * e) for y in (.175, .16) for q, e in ((-.07, -r), (-.07, r), (L, r * .5), (L, -r * .5))], [(0, 1, 2, 3), (3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], plain(blk, .4))
    f.outline([(0, 6.55), (a0, 6.55), (a0, 7.5), (a1, 7.5), (a1, 6.55), (w, 6.55)], step=.22, y=.33); f.done()

def b908(col, z):
    """Model Shoe Shop: tiny red brick front with corbelled bands and brick diamonds, off-white shopfront. Now Steamboat Shoe Market."""
    f = F(col, -1, 450.3, 454.2, 13.3, z, '908'); w, h = f.w, 6.1; m, cr = BRICK(), (.70, .66, .56); shell2(f, h, 31, m); e = w - .42; f.wall(m, 0, w, 3.95, h); f.box(e, w, -1.3, 0, 0, 3.95, m, 0); f.box(e, w, -.1, .06, 3.95, h - .02, m, 0); f.box(.012, w, -.1, .06, 5.62, h - .02, m, 0)
    f.dent(m, .02, w - .02, 5.7, 5.8, .05, .06, .16, .6); f.box(.012, w, -.1, .1, 5.8, 5.88, m, 0); [f.box(.012, e, -.1, .085 - .02 * i, 5.56 - .07 * i, 5.62 - .07 * i, m, 0) for i in range(3)]; f.cope('stonetrim', [(0, h), (w, h)], .08)
    [dia(f, u, 5.18, a, a, 'red2', .035) for u, a in ((.85, .2), (1.75, .36), (2.68, .2))]; f.dent(m, .02, e, 4.62, 4.7, 0, .05, .2, .55); f.box(.012, e, -.1, .05, 4.7, 4.76, m, 0); [f.box(.012, e, -.1, .03 + .02 * i, 4.24 + .08 * i, 4.29 + .08 * i, m, 0) for i in range(4)]
    f.box(0, e, -.3, .05, 3.5, 3.92, cr); f.box(-.0, e, -.3, .14, 3.92, 4.0, cr); f.box(0, .16, -.3, .02, 0, 3.5, cr); f.store(.16, e, 3.52, [1.5, -1.8], cr, cr, 'west', bz=.72, tz=.85, door=(.5, .28, .12), mull=.78); f.box(e - .02, e, -1.3, -.06, 0, 3.52, m, 0)
    f.board(1.75, 4.8, 1.8, 1.12, (.12, .05, .03), 'oval', .12, (.65, .45, .16)); f.text(1.75, 5.07, 'Steamboat', .27, 'old', (1, .74, .32), .135, .2); f.text(1.75, 4.79, 'SHOE', .36, 'old', (1, .74, .32), .135, .2); f.text(1.75, 4.52, 'MARKET', .23, 'old', (1, .74, .32), .135, .2); [f.goose(u, 3.68, 14, out=.5, c=(.7, .7, .68)) for u in (.85, 2.65)]; bulbs(col, [f.P(.1 + i * .17, .15, 3.96) for i in range(20)], GOLD, .017); f.done()

def b902(col, z):
    """902 Lincoln (1997): sage clapboard over red brick, stepped false fronts, angled corner entry under a boxed porch. Now Faherty."""
    d, S0, S1, k = 13.3, 454.2, 469.5, 4.5; sg, TR, CP, MR, br = clap((.45, .55, .36), .12), (.15, .235, .19), (.30, .035, .05), (.17, .03, .035), BRICK(); f = F(col, -1, S0, S1 - k, d, z, '902'); g = W(col, (-d, S1 - k), (-d - k, S1), z, '902c'); e = W(col, (-d - k, S1), (-44.3, S1), z, '902e'); q = Build(col, '902r')
    def top(f, T): f.prof(sg, T, 5.9); f.cope(TR, [(u, y - .22) for u, y in T], .22, .05, snow=False); f.cope(CP, T, .09, .12)
    def upper(f, us, zz=3.95, a=1.05, b=1.6):
        for u in us: fix(f, u, zz, a, b, MR, 1, (.5,), R.choice((0, .45, .75, .9)), TR, .16, blind=R.choice((0, .3, .4)))
    def trio(f, us, zz, a, b):
        """Three windows under one casing, so that no two trim boards share a face."""
        for u in us: fix(f, u, zz, a, b, MR, 1, (.5,), R.choice((.45, .6, .75, .9)), blind=R.choice((0, .3, .4)))
        ed = [us[0] - a / 2 - .16] + [q for u in us for q in (u - a / 2, u + a / 2)] + [us[-1] + a / 2 + .16]; [f.box(p + .001, q - .001, -.1, .05, zz - .004, zz + b + .004, TR) for p, q in zip(ed[::2], ed[1::2])]; f.box(ed[0] - .04, ed[-1] + .04, -.1, .09, zz + b, zz + b + .21, TR); f.box(ed[0] - .04, ed[-1] + .04, -.1, .12, zz - .09, zz, TR)
    # Lincoln Avenue front
    w = f.w; f.wall(sg, 0, w, 3.35, 5.9, [f.hole(2.0, 3.95, 1.0, 1.75, .28), *[f.hole(u, 3.95, 1.25, 1.55) for u in (5.4, 6.8, 8.2)]]); fix(f, 2.0, 3.95, 1.0, 1.75, MR, 1, (.5,), .6, rise=.28, blind=.3); f.ring(TR, 1.42, 2.58, 5.42, .33, .14, .05); [f.box(p, r, -.02, .05, 3.85, 5.42, TR) for p, r in ((1.34, 1.5), (2.5, 2.66))]; f.box(1.3, 2.7, -.1, .1, 3.8, 3.95, TR); trio(f, (5.4, 6.8, 8.2), 3.95, 1.25, 1.55)
    top(f, [(0, 7.95), (4.0, 7.95), (4.0, 7.35), (9.3, 7.35), (9.3, 7.95), (w, 7.95)]); [f.box(p, r, -.02, .045, 3.3, y, TR) for p, r, y in ((0, .22, 7.7), (3.9, 4.06, 7.7), (9.26, 9.42, 7.7), (w - .2, w + .04, 7.7))]; [f.goose(u, 6.35, 22) for u in (5.4, 6.8, 8.2)]
    f.box(0, w, -.3, .07, 2.95, 3.35, TR); f.box(0, w, -.3, .09, 2.85, 2.97, CP); f.wall(br, 0, w, 0, 2.87, [(.55, w - .75, 0, 2.87)]); [(f.box(p, r, -.05, .05, .35, 2.85, TR), f.box(p + .14, r - .14, .04, .06, .5, 2.75, sg)) for p, r in ((0, .52), (w - .72, w))]; f.box(5.35, 5.8, -.3, .05, 0, 2.87, br, 0); f.store(.55, w - .75, 2.87, [2.3, 2.5, -2.0, 2.65], TR, br, 'clothes', bz=.62, tz=.6, door=(.3, .15, .07), mull=2.6)
    # angled corner with its boxed porch
    gw = g.w; c = gw / 2; g.wall(sg, 0, gw, 3.35, 6.0, [g.hole(u, 4.95, .95, 1.0) for u in (c - 1.1, c, c + 1.1)]); trio(g, (c - 1.1, c, c + 1.1), 4.95, .95, 1.0); T = [(0, 7.35), (.9, 7.35), (.9, 7.8), (c - .95, 7.8), (c, 8.75), (c + .95, 7.8), (gw - .9, 7.8), (gw - .9, 7.35), (gw, 7.35)]; top(g, T); [g.box(p, r, -.02, .045, 3.3, 7.1, TR) for p, r in ((-.0, .18), (gw - .18, gw))]; g.board(c, 6.75, 2.9, .55, (.30, .36, .27), y=.06, edge=TR); g.text(c, 6.75, 'FAHERTY', .4, 'serif', (.95, .9, .78), .075, .5); g.wall(br, 0, gw, 0, 3.35, [(.35, gw - .35, 0, 3.0)])
    g.store(.35, gw - .35, 3.0, [1.55, -2.4, 1.55], TR, br, 'clothes', bz=.55, tz=.6, door=(.05, .05, .05), mull=1.6); o = 2.3; A, B_, C, D_ = (-d + .1, S1 - k), (-d + .1, S1 - k + o), (-d - k + o, S1 + .1), (-d - k, S1 + .1)
    ins = lambda t: [(A[0] - t, A[1]), (B_[0] - t, B_[1] - t * .41), (C[0] - t * .41, C[1] - t), (D_[0], D_[1] - t)]; prism(q, [*ins(0), (-d - k, S1 - .06), (-d - .06, S1 - k)], z + 3.0, z + 3.12, (.55, .5, .4)); prism(q, [*ins(.1), (-d - k, S1 - .06), (-d - .06, S1 - k)], z + 4.25, z + 4.55, SNOW())
    for i, (a, b) in enumerate(((A, B_), (B_, C), (C, D_))):
        p = W(col, a, b, z, '902p'); p.wall(sg, 0, p.w, 3.35, 4.45, t=.12); p.box(0, p.w, -.12, .05, 3.0, 3.35, TR); p.box(0, p.w, -.12, .07, 4.3, 4.5, TR); p.cope(CP, [(0, 4.5), (p.w, 4.5)], .08, .1, .16); bulbs(col, [p.P(j * .2, .1, 3.0) for j in range(int(p.w / .2) + 1)], GOLD, .018)
        if i == 1: p.board(p.w / 2, 3.86, 2.3, .62, (.055, .09, .12), y=.07, edge=(.6, .5, .3)); p.text(p.w / 2, 3.85, 'Faherty', .5, 'serif', (1, .92, .75), .085, .9); [p.goose(u, 4.32, 26, out=.6) for u in (p.w / 2 - .75, p.w / 2 + .75)]
        p.done()
    for (x, y) in (B_, C): prism(q, [(x - .26 + a, y - .26 + b) for a, b in ((-.24, -.24), (.24, -.24), (.24, .24), (-.24, .24))], z, z + 3.02, br); prism(q, [(x - .26 + a, y - .26 + b) for a, b in ((-.28, -.28), (.28, -.28), (.28, .28), (-.28, .28))], z, z + .3, 'stonetrim', .01)
    light(col, Vector((-d - 1.6, S1 - 1.6, z + 2.95)), 90, .5, (1, .64, .34))
    # 9th Street front
    w = e.w; U = (1.3, 4.1, 7.9, 11.9, 15.0, 17.6, 25.1); ar = [(1.25, 1.05), (2.6, 1.05), (3.95, 1.05), (11.7, 1.35), (15.0, 1.35)]; e.wall(sg, 0, w, 3.2, 5.9, [e.hole(u, 3.95, 1.05, 1.6) for u in U]); upper(e, U); T = [(0, 7.35), (5.4, 7.35), (5.4, 7.75), (6.6, 7.75), (7.9, 8.6), (9.2, 7.75), (10.4, 7.75), (10.4, 7.35), (16.3, 7.35), (16.3, 7.85), (19.3, 7.85), (19.3, 7.4), (23.6, 7.4), (23.6, 8.2), (w, 8.2)]; top(e, T)
    [e.box(u - .09, u + .09, -.02, .045, 3.2, 7.1, TR) for u in (.09, 5.4, 10.4, 16.3, 19.3, 23.6, w - .09)]; e.box(0, w, -.3, .07, 2.88, 3.2, TR); e.wall(br, 0, w, 0, 2.9, [*[e.hole(u, .75, a, 1.7, .42) for u, a in ar], (17.6, 23.2, 0, 2.7), (24.3, 26.0, .6, 2.6)])
    for u, a in ar: fix(e, u, .75, a, 1.7, MR, 1, (), .9, rise=.42, y=-.15, goods=[(.5, .4, .28), (.1, .15, .25), (.4, .08, .06), (.6, .56, .48)]); e.ring('red2', u - a / 2, u + a / 2, 2.03, .42, .2, .03, 11); e.box(u - .09, u + .09, -.05, .07, 2.42, 2.68, 'stonetrim'); e.box(u - a / 2 - .1, u + a / 2 + .1, -.1, .06, .65, .75, 'red2')
    [e.box(p, r, -.05, .035, .72, 2.89, sg, 0) for p, r in ((5.5, 10.3), (16.4, 17.5))]; e.box(0, w, -.05, .04, .0, .32, 'stonetrim'); fix(e, 25.15, .6, 1.7, 2.0, TR, 1, (.75,), .8, TR); recess(e, 17.6, 23.2, 2.7, 1.8, sg); e.box(17.6, 23.2, -1.95, -1.8, 0, 2.7, sg, 0); [door(e, u, .02, 1.0, 2.1, wd, -1.73, gl, frame=TR) for u, wd, gl in ((18.6, (.6, .6, .58), 0), (20.6, (.05, .05, .05), .8))]; e.box(19.45, 19.8, -.35, .05, 0, 2.9, br, 0)
    p = W(col, (-d - k - 17.3, S1 + 1.1), (-d - k - 23.6, S1 + 1.1), z, '902q'); pw = p.w; T = [(0, 4.45), (1.4, 4.45), (1.4, 4.8), (pw / 2, 5.6), (pw - 1.4, 4.8), (pw - 1.4, 4.45), (pw, 4.45)]; p.prof(sg, T, 2.9, t=.15); p.cope(CP, T, .08, .1, .2); p.box(0, pw, -.15, .05, 2.75, 3.1, TR); [p.box(u, u + .15, -1.1, 0, 2.8, 4.45, sg, 0) for u in (0, pw - .15)]; p.box(.1, pw - .1, -1.1, -.02, 2.75, 2.85, (.5, .5, .42), 0); p.box(.1, pw - .1, -1.1, -.1, 4.1, 4.2, DARK, 0); snow_slab(col, p.T(pw / 2, -.6, 4.2), pw - .4, .9, .25, .08, 3); [p.goose(u, 4.05, 18, out=.5) for u in (pw / 2 - .6, pw / 2 + .6)]; p.outline([(u, y + .02) for u, y in T], y=.12); p.done()
    P_ = [(-d - .28, S0 + .02), (-d - .28, S1 - k), (-d - k, S1 - .28), (-44.3, S1 - .28), (-44.3, S0 + .02)]; prism(q, P_, z + 6.6, z + 6.75, DARK); prism(q, P_, z + 6.75, z + 7.02, SNOW()); prism(q, [(-13.65, S0), (-13.65, S0 + .22), (-44.3, S0 + .22), (-44.3, S0)], z, z + 7.6, sg); prism(q, [(-44.1, S0), (-44.1, S1 - .01), (-44.38, S1 - .01), (-44.38, S0)], z, z + 7.7, clap((.62, .63, .58), .12)); q.finish()
    [x.outline([(u, y + .02) for u, y in T], step=.22, y=.13) for x, T in ((f, [(0, 7.95), (4.0, 7.95), (4.0, 7.35), (9.3, 7.35), (9.3, 7.95), (f.w, 7.95)]), (g, [(0, 7.35), (.9, 7.8), (c - .95, 7.8), (c, 8.75), (c + .95, 7.8), (gw - .9, 7.8), (gw, 7.35)]))]; e.outline([(0, 7.37), (5.4, 7.37), (5.4, 7.77), (6.6, 7.77), (7.9, 8.62), (9.2, 7.77), (10.4, 7.77), (10.4, 7.37), (16.3, 7.37)], step=.24, y=.13); [x.done() for x in (f, g, e)]
    # low blond brick shop behind, on 9th Street
    n = W(col, (-44.4, S1 + .3), (-56.8, S1 + .3), z, '902n'); w = n.w; bl = scanmat('yellow_brick', (.66, .55, .37), scale=1.95, bump=.8, dist=.01, keep=.3); n.wall(bl, 0, w, 0, 4.3, [n.hole(1.4, .3, .85, 2.0), n.hole(5.0, .75, 2.0, 1.7), n.hole(7.5, .02, 1.0, 2.2), n.hole(10.4, .75, 2.4, 1.9)]); n.box(0, w, -.1, .03, 4.05, 4.3, 'red2', 0); n.cope((.15, .15, .16), [(0, 4.3), (w, 4.3)], .09); [dia(n, u, 3.35, .75, .5, 'red2') for u in (1.7, 4.9, 11.0)]; [fix(n, *p, (.12, .24, .24), cl, (), .8, goods=[(.5, .4, .28), (.1, .15, .25), (.4, .08, .06)]) for *p, cl in ((1.4, .3, .85, 2.0, 3), (5.0, .75, 2.0, 1.7, 1), (10.4, .75, 2.4, 1.9, 1))]; door(n, 7.5, .02, .95, 2.1, (.7, .68, .6), frame=(.7, .68, .6)); n.b.box(-w / 2, w / 2, -15.1, -14.9, 0, 4.2, Mt(bl), 0); [n.b.box(*x, -15, -.29, 0, 4.2, Mt(m_), 0) for x, m_ in (((-w / 2, -w / 2 + .25), 'cream'), ((w / 2 - .25, w / 2), 'cream'))]; n.b.box(-w / 2, w / 2, -15, -.28, 3.6, 3.7, plain(DARK), 0); snow_slab(col, n.T(w / 2, -7.6, 3.7), w - .5, 14.4, .4, .3, 8, 0); n.done()

# ---- odd (southwest) side ----
def b941(col, z):
    """The Victoria (2008): red brick and buff sandstone, drum corner at 10th Street under steel canopies, set-back third floor."""
    x0, S0, S1, RR = 15.9, 376., 406., 5.9; br, st = scanmat('factory_brick', (.40, .13, .08), scale=1.0, bump=.9, dist=.01, keep=.3), scanmat('sandstone_blocks_05', (.62, .50, .35), scale=1.05, bump=1., dist=.05, keep=.55); cs, FR, GN, BZ = 'stonetrim', (.15, .02, .025), (.025, .10, .075), (.055, .042, .034)
    f = F(col, 1, S0 + RR, S1, x0, z, '941'); w = f.w; e = W(col, (x0 + RR, S0), (x0 + 42, S0), z, '941e'); q = Build(col, '941r')
    def corb(f, u0, u1, zt, y=0, k=1.): [f.box(u0 - .03 * i, u1 + .03 * i, y - .4, y + .035 * (i + 1), zt - .42 * k + .1 * i, zt - .32 * k + .1 * i, br, 0) for i in range(4)]; f.box(u0 - .15, u1 + .15, y - .45, y + .2, zt, zt + .09, cs); snow_slab(col, f.T((u0 + u1) / 2, y - .12, zt + .09), u1 - u0 + .2, .6, .17, .06, f.seed + u0)
    def sq(f, u, zz, a=.36, b=.36, y=0): f.box(u - a / 2, u + a / 2, y - .05, y + .03, zz - b / 2, zz + b / 2, cs, .01)
    def pier(f, u0, u1, base=.8): c = (u0 + u1) / 2; f.box(u0, u1, -.4, .25, 0, base, st, 0); f.box(u0 - .02, u1 + .02, -.4, .29, base, base + .14, cs); f.box(u0, u1, -.4, .24, base + .14, 8.1, br, 0); corb(f, u0, u1, 8.45, .24); [sq(f, c, a, y=.24) for a in (7.55, 6.95, 3.65)]; sq(f, c, 5.3, .3, .85, .24); sq(f, c, 3.1, .34, .34, .24); light(col, f.P(c, .5, 3.2), 14, .06, (1, .66, .36), 'POINT'); bulbs(col, [f.P(c, .34, 3.12)], [(1, .7, .4)], .06); f.box(c - .09, c + .09, .27, .42, 3.2, 3.26, BZ)
    def bay(f, u0, u1, segs=(1,), kind='gallery', squares=False, awn=True):
        y = -.22; f.wall(br, u0, u1, 3.1, 7.1, [(u0 + .12, u1 - .12, 4.4, 6.25)], y); f.store(u0, u1, 3.12, segs, FR, st, kind, bz=.3, tz=.55, door=(.17, .02, .025), mull=1.0, y=y - .08); fix(f, (u0 + u1) / 2, 4.4, u1 - u0 - .24, 1.85, FR, 3, (.8,), R.choice((.5, .8, 1.)), y=y - .12, blind=R.choice((0, .25))); f.box(u0, u1, y - .1, y + .05, 6.28, 6.6, GN); f.dent(br, u0, u1, 6.7, 7.0, y, .03, .1, .8)
        f.box(u0, u1, y - .1, y + .06, 7.06, 7.16, BZ); f.box(u0, u1, y - .05, y, 7.95, 8.0, BZ); n = int((u1 - u0) / .13); [f.box(a - .009, a + .009, y - .035, y - .015, 7.16, 7.96, BZ, 0) for a in [u0 + (u1 - u0) * i / n for i in range(n + 1)]]
        if awn: metal(f, u0 - .15, u1 + .15, 3.6, .5, 1.1)
        if squares: [sq(f, u0 + (u1 - u0) * k, 3.85, .32, .32, y) for k in (.25, .5, .75)]
    def metal(f, u0, u1, zt, drop, out, y=0.):
        g = plain(GN, .35, .3); X = f.X; f.b.mesh([(X(a), b, c) for a, b, c in ((u0, y, zt), (u1, y, zt), (u1, y + out, zt - drop), (u0, y + out, zt - drop))], [(0, 1, 2, 3)], g); f.b.mesh([(X(a), b, c) for a, b, c in ((u0, y, zt - .05), (u1, y, zt - .05), (u1, y + out, zt - drop - .08), (u0, y + out, zt - drop - .08))], [(3, 2, 1, 0)], plain((.3, .28, .25), .6)); f.box(u0, u1, y + out - .03, y + out + .02, zt - drop - .14, zt - drop + .02, g); n = max(2, round((u1 - u0) / .4)); a = math.atan2(drop, out)
        for i in range(n + 1): u = u0 + (u1 - u0) * i / n; f.tube(u, y, zt + .03, y + out, zt - drop + .03, .022, g)
        L = math.hypot(out, drop); snow_slab(col, f.T((u0 + u1) / 2, y + out * .42, zt - drop * .42) @ Matrix.Rotation(a, 4, 'X'), u1 - u0 - .05, L * .8, .11, .07, f.seed + u0, .02); icicles(col, f.P(u0, y + out, zt - drop - .1), f.P(u1, y + out, zt - drop - .1), 3, .3)
        for u in (u0 + .15, u1 - .15): f.tube(u, y + .02, zt - drop - .75, y + out * .75, zt - drop * .8 - .1, .045, plain(BZ, .5))
    # Lincoln Avenue
    pier(f, .02, 1.5); bay(f, 1.5, 4.35, (1,), 'gallery'); pier(f, 4.35, 5.95); bay(f, 5.95, 8.85, (1.15, -1.75), 'candy'); f.board(7.4, 3.96, 2.5, .52, (.03, .10, .17), y=-.12, edge=(.62, .5, .32)); f.text(7.4, 3.96, 'POWDER DAY DONUTS', .35, 'sans', (1, .86, .66), -.1, .7)
    H = [(10.85, 12.0, .95, 2.85), (16.5, 17.65, .95, 2.85), (10.85, 12.0, 4.5, 6.5), (16.5, 17.65, 4.5, 6.5), (13.0, 15.55, 0, 2.8), (13.0, 15.55, 4.45, 6.55), (13.0, 15.55, 6.8, 7.7, .42)]
    for a, b in ((8.85, 12.1), (16.45, 19.65)): wl(f, st, a, b, 0, 6.5, H); wl(f, br, a, b, 6.5, 8.3); f.box(a, b, -.1, .03, 6.5, 6.74, cs); corb(f, a, b, 8.6); sq(f, a + (.75 if a < 9 else 2.5), 7.35)
    c = 14.275; wl(f, br, 12.1, 16.45, 0, 8.6, H, .1, .4); [f.box(a, b, -.1, .14, 0, 2.35, st, 0) for a, b in ((12.1, 13.0), (15.55, 16.45))]; [f.box(a, b, -.1, .17, 2.35, 2.5, cs) for a, b in ((12.08, 13.0), (15.55, 16.47))]; f.box(12.7, 15.85, -.1, .15, 2.8, 3.05, cs); f.box(12.85, 15.7, -.1, .15, 6.57, 6.78, cs); f.ring(cs, 13.0, 15.55, 7.28, .42, .22, .07, 13, .1); f.b.mesh([(f.X(c + a), y, b) for y in (.19, .0) for a, b in ((-.18, 7.72), (.18, 7.72), (.36, 8.1), (.2, 8.34), (-.2, 8.34), (-.36, 8.1))], [(5, 4, 3, 2, 1, 0)] + [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)], Mt(cs), .01)
    P = [(12.1, 8.75), *[(u, v) for u, v, _ in f.arc(12.4, 16.15, 8.75, .85)], (16.45, 8.75)]; f.prof(br, P, 8.58, .1, .4); f.cope(br, P, .16, .2, .5, snow=False, y=.02); f.cope(cs, [(u, v + .16) for u, v in P], .07, .16, .5); f.box(c - .52, c + .52, -.0, .13, 8.55, 8.95, cs); f.text(c, 8.75, '941', .36, 'old', (.12, .06, .04), .135); f.outline([(u, v + .1) for u, v in P], y=.28, step=.2)
    for u in (11.425, 17.075): fix(f, u, .95, 1.15, 1.9, FR, 1, (.8,), .9, goods=[(.4, .08, .05), (.5, .38, .2)]); fix(f, u, 4.5, 1.15, 2.0, FR, 1, (.83,), .6, blind=.2)
    fix(f, c, 4.45, 2.55, 2.1, FR, 2, (.84,), .8, y=-.05); fix(f, c, 6.8, 2.55, .9, FR, 1, (), .8, rise=.42, y=-.05, snow=False); f.store(13.0, 15.55, 2.8, [.42, -1.75, .42], FR, FR, 'bar', bz=.3, tz=.5, door=(.17, .02, .025)); f.box(10.4, 18.1, 0, 1.35, 3.62, 3.86, GN); snow_slab(col, f.T(14.25, .7, 3.86), 7.6, 1.3, .16, .08, 5); icicles(col, f.P(10.4, 1.36, 3.62), f.P(18.1, 1.36, 3.62), 3, .3); bulbs(col, [f.P(10.45 + i * .2, 1.38, 3.6) for i in range(39)], GOLD, .017); [f.tube(u + s, .1, 5.55, 1.2, 3.86, .014, plain(BZ, .4)) for u in (12.45, 16.1) for s in (-.22, .22)]; [f.goose(u, 7.0, 14, out=.4) for u in (9.6, 18.9)]
    bay(f, 19.65, 22.2, (1,), 'bar', True, False); pier(f, 22.2, w, 2.5)
    # drum corner
    cc = Vector((x0 + RR, S0 + RR)); at = lambda a, r=RR: (cc[0] - r * math.cos(math.radians(a)), cc[1] - r * math.sin(math.radians(a)))
    for i in range(5):
        g = W(col, at(18 * i), at(18 * i + 18), z, '941d'); cw = g.w; c = cw / 2; a, b = .33, cw - .33; dr = i == 2; H = [(a, b, 0 if dr else .4, 2.95), (a, b, 4.35, 6.1), (a, b, 6.45, 7.8)]; wl(g, st, 0, cw, 0, 7.0, H, t=.35); wl(g, br, 0, cw, 7.0, 10.15, H, t=.35); g.box(a, b, -.2, .02, 6.1, 6.45, br, 0); g.box(0, cw, -.1, .05, 7.8, 8.0, cs); g.cope(cs, [(0, 10.15), (cw, 10.15)], .1); fix(g, c, 4.35, b - a, 1.75, FR, 1, (), .8, dep=1.1); fix(g, c, 6.45, b - a, 1.35, FR, 2, (.5,), .8, dep=1.1, snow=False)
        if dr: [door(g, c + k * .29, .02, .57, 2.25, FR, -.1, .84, lit=1.6) for k in (-1, 1)]; fix(g, c, 2.36, b - a, .58, FR, 1, (), .8, snow=False, dep=.8)
        else: fix(g, c, .4, b - a, 2.55, FR, 1, (.78,), 1., dep=1.3, room=(.42, .2, .1), blind=.22, goods=[(.3, .04, .03), (.45, .3, .12), (.06, .05, .05)]); bulbs(col, [g.P(a + .1 + j * .13, -.5, 2.0 + .16 * (j % 2)) for j in range(9)], [(1, .5, .2)], .03)
        for u in ((0, cw) if i == 4 else (0,)): [g.tube(u, y0, z0, y1, z1, .065, plain(BZ, .5)) for y0, z0, y1, z1 in ((.05, 7.75, .16, 8.4), (.16, 8.4, .5, 8.95), (.5, 8.95, 1.25, 9.28))]
        if dr: T = [(c - .95, 10.2), *[(u, v) for u, v, _ in g.arc(c - .95, c + .95, 10.35, .85, 14)], (c + .95, 10.2)]; T = [(u + 1e-3 * k, v) for k, (u, v) in enumerate(T)]; g.prof(br, T, 10.1, .05, .4); g.cope(br, T[1:-1], .13, .12, .45, y=.03); disc(g, c, 10.55, .62, 0, .09, cs); g.text(c, 10.6, 'VICTORIA', .24, 'old', (.12, .07, .05), .1)
        g.done()
    def arcs(r0, r1, za, zb, m): prism(q, [at(a, r1) for a in range(0, 91, 6)] + [at(a, r0) for a in range(90, -1, -6)], z + za, z + zb, m)
    for r, za, h in ((RR + 1.15, 3.72, .28), (RR + 1.5, 9.26, .2)):
        arcs(RR - .1, r, za, za + h, plain(BZ, .45, .4)); arcs(RR, r - .04, za + h, za + h + .12, SNOW()); bulbs(col, [Vector((*at(a / 2, r + .02), z + za - .01)) for a in range(0, 181, 3)], GOLD, .018); [icicles(col, Vector((*at(a, r - .01), z + za)), Vector((*at(a + 15, r - .01), z + za)), 3, .3) for a in range(0, 90, 15)]
    g = W(col, at(31, RR + 1.2), at(59, RR + 1.2), z, '941n'); g.board(g.w / 2, 4.42, 3.1, .62, (.02, .018, .018), y=-.02, edge=(.45, .04, .03)); g.text(g.w / 2, 4.42, 'SAMBI CANTON', .44, 'deco', (1, .72, .3), .0, 1.1); g.done()
    prism(q, [at(a, RR - .3) for a in range(0, 91, 6)] + [(x0 + RR, S0 + RR)], z + 9.5, z + 9.8, SNOW()); prism(q, [(x0 + .3, S0 + RR), (x0 + 3.2, S0 + RR), (x0 + 3.2, S0 + RR + .25), (x0 + .3, S0 + RR + .25)], z + 7, z + 10.1, br); prism(q, [(x0 + RR, S0 + .3), (x0 + RR, S0 + 3.2), (x0 + RR + .25, S0 + 3.2), (x0 + RR + .25, S0 + .3)], z + 7, z + 10.1, br)
    # 10th Street
    u, i = 0., 0
    while u < e.w - 2: pier(e, u + .02, u + 1.5, 2.5 if i in (0, 4) else .8); v = min(e.w - .02, u + 1.5 + 3.35); bay(e, u + 1.5, v, (1,), 'lit', i % 2 == 0, i % 2 == 1); u, i = v, i + 1
    # set-back third floor
    t3, t4 = W(col, (x0 + 3, S1), (x0 + 3, S0 + 3), z, '941t'), W(col, (x0 + 3, S0 + 3), (x0 + 42, S0 + 3), z, '941u'); gy = (.36, .36, .34)
    for t, B in ((t3, [(6.6, 12.6), (13.3, 18.6)]), (t4, [(4, 10), (14, 20), (25, 33)])):
        D = [(u, 7.25, 1.7, 2.1) for u in ([3.2, 8.4, 10.8, 15.9, 21] if t is t3 else [2, 7, 12, 17, 22.5, 29, 36])]; t.wall(gy, 0, t.w, 7., 9.7, [t.hole(*d) for d in D]); [fix(t, *d, FR, 2, (), R.choice((0, .5, .9)), snow=False, blind=R.choice((0, .3))) for d in D]
        for a, b in B: wl(t, br, a, b, 7., 10.6, [t.hole(*d) for d in D], .08, .1); corb(t, a, b, 10.9, .08); [sq(t, a + (b - a) * k, 9.9, y=.08) for k in (.2, .5, .8)]
        E = [0] + [v for p in B for v in p] + [t.w]; [metal(t, a + .05, b - .05, 9.85, .45, 1.5) for a, b in zip(E[::2], E[1::2]) if b - a > 1.5]
        t.done()
    fp = [(x0 + .3, S1 - .02), (x0 + .3, S0 + RR), *[at(a, RR - .3) for a in range(0, 91, 10)], (x0 + 42, S0 + .3), (x0 + 42, S1 - .02)]; prism(q, fp, z + 6.95, z + 7.2, SNOW()); prism(q, [(x0 + 3.2, S1 - .3), (x0 + 3.2, S0 + 3.2), (x0 + 42, S0 + 3.2), (x0 + 42, S1 - .3)], z + 9.75, z + 10., SNOW()); prism(q, [(x0 + 3, S1 - .28), (x0 + 42, S1 - .28), (x0 + 42, S1), (x0 + 3, S1)], z, z + 10.1, br); prism(q, [(x0 + .3, S1 - .28), (x0 + 3, S1 - .28), (x0 + 3, S1), (x0 + .3, S1)], z, z + 7.2, br); prism(q, [(x0 + 41.8, S0 + .1), (x0 + 42, S0 + .1), (x0 + 42, S1), (x0 + 41.8, S1)], z, z + 9.9, br); q.finish(); f.done(); e.done()

def b929(col, z):
    """929 Lincoln (1948): peach painted brick, scalloped shingle parapet, shake eyebrow roofs, red bow windows."""
    f = F(col, 1, 406.7, 416.4, 15.9, z, '929'); w = f.w; h = 8.1; m, RD = scanmat('painted_brick', (.80, .42, .165), scale=1.01, bump=.7, dist=.008, keep=.12), (.33, .025, .03); shell2(f, h, 42, 'cream'); U = (2.75, 6.95); sc = pattern('scale', (.27, .19, .125), .24, .19)
    f.wall(m, 0, w, 0, h, [(4.3, 5.55, 0, 2.75), *[f.hole(u, 5.05, 1.75, 1.35) for u in U], *[(a, b, .85, 2.8) for a, b in ((.95, 3.45), (6.35, 8.85))]])
    T = [(0, 8.9), (1.25, 8.9), (1.42, 8.5), (3.3, 8.5), (3.5, 8.9), (6.2, 8.9), (6.4, 8.5), (8.28, 8.5), (8.45, 8.9), (w, 8.9)]; f.prof(sc, T, h, .16, .46); f.box(-.0, w, -.3, .15, h - .04, h + .02, (.14, .10, .07)); f.cope((.36, .36, .34), T, .05, .2, .5)
    for u in U: fix(f, u, 5.05, 1.75, 1.35, RD, 2, (), R.choice((.5, .8)), RD, .07, blind=.35); mansard(f, u - 1.7, u + 1.7, [(.0, 7.6), (.62, 6.45)], None, (.45,), .09); f.box(u - 1.7, u + 1.7, .55, .63, 6.38, 6.47, (.16, .11, .08))
    mansard(f, .7, w - .7, [(.0, 4.2), (.95, 2.98)], None, (.5,), .1); f.box(.7, w - .7, .87, .96, 2.88, 2.99, (.16, .11, .08)); bulbs(col, [f.P(.75 + i * .2, .98, 2.87) for i in range(42)], GOLD, .018)
    # shallow bow windows
    for a, b in ((.95, 3.45), (6.35, 8.85)):
        pt = [(a, 0), (a + .62, .3), (b - .62, .3), (b, 0)]; nook(f, a, b, .85, 2.8, 2.4, y=-.02); C = [(p, r) for p, r in zip(pt, pt[1:])]; C = [C[0], ((pt[1]), ((a + b) / 2, .3)), (((a + b) / 2, .3), pt[2]), C[2]]
        for (u0, y0), (u1, y1) in C:
            g = W(col, f.P(u0, y0, 0)[:2], f.P(u1, y1, 0)[:2], z, '929w'); g.box(0, g.w, -.05, .02, .78, .9, RD); g.box(0, g.w, -.05, .02, 2.72, 2.84, RD); [g.box(u - .045, u + .045, -.05, .025, .8, 2.82, RD) for u in (.02, g.w - .02)]; g.b.quad([(g.X(g.w), -.03, .9), (g.X(0), -.03, .9), (g.X(0), -.03, 2.72), (g.X(g.w), -.03, 2.72)], glass()); g.box(.065, g.w - .065, -.045, .0, .9, .94, DARK, 0); g.done()
        for zz, t, mm in ((.72, .07, RD), (.88, .015, 'wood'), (2.83, .06, RD)): f.b.mesh([(f.X(u), y, v) for v in (zz, zz + t) for u, y in [(a, -.05), *pt, (b, -.05)]], [(0, 1, 2, 3, 4, 5), (11, 10, 9, 8, 7, 6)] + [(i, 6 + i, 6 + (i + 1) % 6, (i + 1) % 6) for i in range(6)], scanmat('wood_table_001') if mm == 'wood' else paint(mm)); snow_slab(col, f.T((a + b) / 2, .32, .84), 1.2, .08, .05, .04, a)
    recess(f, 4.3, 5.55, 2.75, .35, m, lamp=0); door(f, 4.925, .02, .98, 2.45, (.02, .03, .028), -.3, .82, frame=RD, lit=.9); light(col, f.P(4.925, .5, 2.8), 30, .2, (1, .64, .34)); f.box(4.2, 4.3, -.1, .03, 0, 2.78, RD); f.box(5.55, 5.65, -.1, .03, 0, 2.78, RD)
    for u in (3.88, 5.97): f.box(u - .07, u + .07, .02, .16, 1.95, 2.3, plain((.05, .04, .03), .4)); bulbs(col, [f.P(u, .17, 2.1)], [(1, .66, .34)], .05)
    f.board(4.85, 4.62, 3.6, .46, (.05, .035, .03), y=.05, edge=(.45, .32, .14)); f.text(4.85, 4.62, 'SCHOONOVER GALLERY', .27, 'old', (1, .8, .48), .065, .6); [f.goose(u, 4.95, 16, out=.55) for u in (3.9, 5.8)]; wr(f, 4.925, 1.55, -.22, .2); f.done()

def b917(col, z):
    """Hotel Bristol and Mazzola's: pale blue lap siding, slate trim, scalloped gables, two-storey oriel, red dome awning."""
    d = 15.5; f = F(col, 1, 423.0, 439.9, d, z, '917'); w = f.w; sd, SL, TP, RB, WH = clap((.47, .53, .56), .115), (.15, .22, .26), (.36, .33, .27), (.24, .035, .035), (.8, .8, .78); sc = pattern('scale', TP, .22, .17); tb = scanmat('painted_brick', TP, bump=.8, dist=.008, keep=.15); h = 7.4; shell2(f, 7.2, 43.9, sd)
    up = [(1.85, 1.5), (4.25, 1.6), (6.75, 1.6), (9.85, 1.75)]; H = [f.hole(u, 5.0, a, 1.3) for u, a in up] + [f.hole(15.15, 5.0, 1.75, 1.3), (.5, 1.4, .95, 2.2), (2.6, 3.55, .05, 2.3), (5.75, 7.4, 1.35, 2.95), (8.9, 10.75, .8, 2.95), (14.35, 16.1, .8, 2.95), (11.2, 14.0, 0, 3.05)]; f.wall(sd, 0, w, 0, h, H)
    f.box(0, 11.2, -.1, .05, 0, .5, 'brown', 0); f.box(14.0, w, -.1, .05, 0, .5, 'brown', 0)
    for v0, v1 in ((4.28, 4.4), (3.28, 3.4)): f.box(0, 10.95, -.05, .035, v0, v1, SL); f.box(14.25, w, -.05, .035, v0, v1, SL)
    for u in (.08, 3.36, 8.45, 10.9, 14.3, 16.45, w - .08): f.box(u - .075, u + .075, -.05, .04, .5 if u != 3.36 else 3.4, h, SL)
    def case(u, zz, a, b): [f.box(*t, SL) for t in ((u - a / 2 - .13, u - a / 2 - .05, -.03, .045, zz - .13, zz + b + .13), (u + a / 2 + .05, u + a / 2 + .13, -.03, .045, zz - .13, zz + b + .13), (u - a / 2 - .13, u + a / 2 + .13, -.03, .045, zz + b + .05, zz + b + .14), (u - a / 2 - .13, u + a / 2 + .13, -.03, .07, zz - .14, zz - .05))]
    for i, (u, a) in enumerate(up + [(15.15, 1.75)]): fix(f, u, 5.0, a, 1.3, WH, 1 if i == 1 else 2, (), (.6, 0, .8, .5, .7)[i], RB, .05, blind=(.5, 0, .3, 0, .3)[i]); case(u, 5.0, a, 1.3)
    fix(f, .95, .95, .9, 1.25, WH, 1, (), .9, RB, .04); case(.95, .95, .9, 1.25); f.box(.55, 1.35, -.02, .04, 2.42, 2.9, (.12, .13, .14)); [f.box(.55, 1.35, .03, .06, 2.46 + i * .1, 2.5 + i * .1, (.2, .22, .23), 0) for i in range(5)]; fix(f, 6.575, 1.35, 1.65, 1.6, WH, 2, (), 1, RB, .05, blind=.2); case(6.575, 1.35, 1.65, 1.6)
    for u, a in ((9.825, 1.85), (15.225, 1.75)): fix(f, u, .8, a, 2.15, WH, 2, (.37, .74), .9, RB, .05, blind=.1); case(u, .8, a, 2.15); greens(f, u - a / 2, u + a / 2, .14, .76, .13)
    greens(f, 5.75, 7.4, .14, 1.3, .13); door(f, 3.075, .05, .86, 2.15, (.30, .13, .05), glassy=.0, frame=SL); f.box(1.72, 2.4, 0, .06, 1.0, 1.95, (.06, .08, .09)); [f.box(a, a + .27, .05, .075, 1.1, 1.85, mat('menu', lambda N: N.out(principled(N, Base_Color=(.85, .8, .68, 1), Roughness=.5, Emission_Color=(1, .8, .5, 1), Emission_Strength=.35))), 0) for a in (1.78, 2.07)]
    # Mazzola's dome awning and mosaic oval
    A, B_, Hh, u0, z0 = 1.25, 1.25, 1.2, 3.02, 2.85; n, k = 20, 8; cv = canvas((.34, .02, .025)); pt = lambda t, p: (f.X(u0 + A * math.cos(t) * math.cos(p)), .02 + B_ * math.sin(t) * math.cos(p), z0 + Hh * math.sin(p)); V = [pt(PI * i / n, PI / 2 * j / k) for j in range(k + 1) for i in range(n + 1)]; f.b.mesh(V, [(j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1)[::-1] for j in range(k) for i in range(n)], cv); V = [(x, y, v) for v in (z0, z0 - .32) for x, y, _ in [pt(PI * i / n, 0) for i in range(n + 1)]]; f.b.mesh(V, [(i, i + 1, n + 2 + i, n + 1 + i)[::-1] for i in range(n)], cv)
    for i, ch in enumerate("MAZZOLA'S ITALIAN"): t = PI / 2 + (8 - i) * .097; x, y, _ = pt(t, 0); o = f.text(u0, 0, ch, .175, 'old', (1, .95, .9), 0, .3); nx, ny = math.cos(t) / A, math.sin(t) / B_; o.matrix_world = f.M @ Matrix.Translation((f.X(u0 + (A + .015) * math.cos(t)), .02 + (B_ + .015) * math.sin(t), z0 - .17)) @ Matrix.Rotation(PI + PI / 2 - t, 4, 'Z') @ Matrix.Rotation(PI / 2, 4, 'X')
    sn = [(f.X(u0 + A * .9 * math.cos(t) * math.cos(p)), .02 + B_ * .9 * math.sin(t) * math.cos(p), z0 + Hh * math.sin(p) + .06 + .02 * math.sin(t * 9)) for p in [.95 + .62 * j / 6 for j in range(7)] for t in [PI * i / n for i in range(n + 1)]]; f.b.mesh(sn, [(j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1)[::-1] for j in range(6) for i in range(n)], SNOW()); light(col, f.P(u0, .6, 2.75), 45, .3, (1, .62, .32))
    u, v = 4.65, 1.62; f.board(u, v, 1.35, 1.0, (.42, .03, .03), 'oval', .06, (.7, .68, .62)); [disc(f, u + math.cos(a) * .58, v + math.sin(a) * .41, .045, .04, .07, WH if j % 2 else (.35, .02, .02), 4, 0) for j, a in enumerate([i * PI / 14 for i in range(28)])]; f.board(u, v, 1.02, .7, (.42, .46, .5), 'oval', .075, (.55, .55, .52)); f.text(u, v, "Mazzola's", .29, 'script', (.02, .02, .025), .085)
    # hotel sign, cornice and gables
    f.box(2.5, 6.0, 0, .3, 6.42, 6.5, SL); f.board(4.25, 6.8, 3.7, .56, (.05, .035, .025), y=.3, edge=(.32, .45, .52), t=.3); f.text(4.25, 6.8, 'HOTEL BRISTOL', .44, 'old', (1, .93, .74), .315, .6); [f.goose(u, 7.3, 20, out=.85) for u in (3.2, 5.3)]
    for a, b in ((0, 10.95), (14.25, w)): f.box(a - .04, b, -.1, .16, h, h + .12, SL); f.dent(RB, a, b, h - .09, h - .02, 0, .05, .12); snow_slab(col, f.T((a + b) / 2, .06, h + .12), b - a, .2, .08, .06, a)
    T = [(0, 7.92), (3.4, 7.92), (3.4, 8.1), (4.2, 8.72), (5.0, 8.1), (5.0, 7.92), (8.45, 7.92)]; f.prof(sc, T, h + .1, .02, .25); f.cope(SL, T, .09, .1, .3); f.wall(tb, 0, 8.45, h, 9.1, y=-.26, t=.3); f.dent(tb, .2, 8.3, 8.72, 8.86, -.26, .03, .42, .55); f.cope((.12, .11, .1), [(0, 9.1), (8.45, 9.1)], .06, .05, .35, y=-.26)
    T = [(10.3, 7.7), (10.3, 7.95), (12.6, 9.25), (14.9, 7.95), (14.9, 7.7)]; f.prof(sc, T[1:-1], h, -.02, .25); f.cope(SL, T[1:-1], .1, .1, .35, y=-.02)
    Q = [f.P(u, y, 0)[:2] for u, y in ((10.95, 0), (11.75, .85), (13.45, .85), (14.25, 0))]
    for i, (a, b) in enumerate(zip(Q, Q[1:])):
        g = W(col, a, b, z, '917o'); gw = g.w; ww = 1.25 if i == 1 else .52; g.wall(sd, 0, gw, 3.2, h, [g.hole(gw / 2, 5.0, ww, 1.3)], t=.12); fix(g, gw / 2, 5.0, ww, 1.3, WH, 1, (), .7, RB, .045, y=-.06, dep=.5, blind=.12); [g.box(u, u + .12, -.05, .04, 3.2, h, SL) for u in (0, gw - .12)]; [g.box(0, gw, -.05, .045, v, v + .12, SL) for v in (4.28, 3.2)]; g.box(-.05, gw + .05, -.12, .14, h, h + .12, SL); g.dent(RB, 0, gw, h - .09, h - .02, 0, .05, .12)
        if i == 1: T = [(0, 8.12), (gw / 2, 8.85), (gw, 8.12)]; g.prof(sc, T, h + .12, 0, .12); g.cope(SL, T, .09, .1, .3); g.ring(SL, gw / 2 - .52, gw / 2 + .52, 7.62, .42, .07, .05, 12); [g.box(gw / 2 - .5 * math.sqrt(1 - (j / 7) ** 2), gw / 2 + .5 * math.sqrt(1 - (j / 7) ** 2), -.02, .03, 7.64 + j * .058, 7.67 + j * .058, (.5, .48, .4), 0) for j in range(7)]
        else: T = [(0, 7.7), (gw, 8.12)] if i == 0 else [(0, 8.12), (gw, 7.7)]; g.prof(sc, T, h + .12, 0, .12); g.cope(SL, T, .08, .08, .2)
        g.done()
    f.b.mesh([(f.X(u), y, 3.2) for u, y in ((10.95, 0), (11.75, .84), (13.45, .84), (14.25, 0))], [(0, 1, 2, 3), (3, 2, 1, 0)], plain((.55, .56, .55), .7)); f.b.mesh([(f.X(u), y, v) for u, y, v in ((11.75, .8, 8.12), (12.6, .8, 8.85), (13.45, .8, 8.12), (11.0, -.05, 7.7), (12.6, -.05, 8.85), (14.2, -.05, 7.7))], [(0, 1, 4, 3)[::-1], (1, 2, 5, 4)[::-1], (0, 1, 4, 3), (1, 2, 5, 4)], SNOW())
    # hotel entrance under the oriel
    recess(f, 11.2, 14.0, 3.05, .75, (.10, .13, .15), .04, lamp=60); f.box(11.2, 14.0, -.95, -.8, 0, 3.05, (.10, .13, .15), 0); door(f, 12.6, .05, 1.0, 2.2, (.42, .20, .07), -.72, .55, frame=(.10, .13, .15), lit=.8); fix(f, 12.6, 2.42, 1.0, .42, (.10, .13, .15), lit=.7, y=-.74, dep=.6, snow=False); [fix(f, u, .75, .42, 2.0, WH, lit=.8, y=-.74, dep=.6, snow=False) for u in (11.72, 13.48)]; wr(f, 12.6, 1.65, -.62, .24)
    for u in (11.15, 14.05): n = 14; r = .15; V = [(f.X(u) + math.cos(a * 2 * PI / n) * r * k, .52 + math.sin(a * 2 * PI / n) * r * k, v) for v, k in ((.25, 1), (2.75, .86)) for a in range(n)]; f.b.mesh(V, [(a, (a + 1) % n, n + (a + 1) % n, n + a) for a in range(n)], plain(WH, .5), 0); f.box(u - .2, u + .2, .32, .72, 0, .25, WH); f.box(u - .19, u + .19, .33, .71, 2.75, 2.9, WH)
    f.box(10.98, 14.22, .46, .58, 2.88, 3.2, SL); [f.box(a, a + .035, .58, .61, 2.9, 3.16, WH, 0) for a in [11.05 + i * .11 for i in range(29)]]; street.garland(col, f.P(11.2, .62, 2.86), f.P(14.0, .62, 2.86), .1, 20, .11); f.board(12.6, 4.0, .4, .9, (.10, .07, .05), y=1.6 - .6, t=.06); f.text(12.6, 4.1, 'HB', .22, 'old', (1, .85, .5), 1.02, .5); f.outline([(0, h + .16), (10.95, h + .16)], y=.2, step=.24); f.outline([(14.25, h + .16), (w, h + .16)], y=.2, step=.24); f.done()

def b911(col, z):
    """Harwig's (about 1886): plain tan false front with black windows upstairs, low vertical-board wing with leaded windows."""
    d = 16.1; tn, BK = (.36, .31, .225), (.022, .022, .022); cl, vt = clap(tn, .16), pattern('vert', tn, .26); f = F(col, 1, 448.1, 454.5, d, z, '911'); g = F(col, 1, 439.92, 448.1, d, z, '911w'); w, h = f.w, 6.85; shell2(f, h, 26, vt); shell2(g, 3.95, 43, 'cream')
    f.wall(cl, 0, w, 2.85, h, [f.hole(u, 3.75, 1.05, 1.75) for u in (1.65, 4.6)]); f.cope((.55, .54, .50), [(0, h), (w, h)], .08, .08); f.box(0, .1, -.05, .03, 2.85, h, tn); f.box(w - .1, w, -.05, .03, 2.85, h, tn)
    for u in (1.65, 4.6): fix(f, u, 3.75, 1.05, 1.75, BK, 2, (.5,), .7, BK, .12, blind=.3); [f.box(u + k * .62 - .07, u + k * .62 + .07, -.02, .07, zz, zz + .1, (.6, .56, .45)) for k in (-1, 1) for zz in (3.55, 5.62)]
    f.box(-.02, w, -.1, .12, 2.85, 3.12, BK); f.box(-.02, w, -.1, .2, 3.12, 3.18, BK); snow_slab(col, f.T(w / 2, .08, 3.18), w, .2, .07, .05, 3); PO = (.52, .49, .41); f.wall(cl, 0, .95, 0, 2.86); f.board(.5, 1.45, .55, .85, (.5, .47, .4), y=.06, edge=(.25, .22, .16)); f.box(.95, w, -.3, -.02, 2.62, 2.86, BK); f.store(1.05, w - .12, 2.65, [1.35, -2.3, 1.35], BK, (.3, .26, .19), 'bar', bz=.62, tz=.0, door=(.24, .06, .035), mull=1.4)
    for u in (1.02, 2.4, 4.85, w - .08): f.box(u - .1, u + .1, -.1, .07, 0, 2.62, PO); f.box(u - .1, u + .1, -.1, .09, 2.62, 2.86, (.3, .03, .03))
    f.board(3.62, 2.4, 1.45, .34, BK, y=.06, edge=(.5, .47, .4)); f.text(3.62, 2.4, "HARWIG'S", .25, 'old', (1, .93, .76), .075, .7); [f.goose(u, 3.28, 16, out=.55) for u in (.9, 3.6, 5.7)]
    w = g.w; W3 = [(2.0, .78, 2.3, 1.22, 6), (3.95, .78, 1.0, 1.22, 2), (6.05, .78, 2.6, 1.22, 7)]; g.wall(vt, 0, w, 0, 4.0, [g.hole(*q[:4]) for q in W3]); g.box(0, w, -.1, .05, 3.02, 3.36, BK); g.cope((.55, .54, .50), [(0, 4.0), (w, 4.0)], .07); g.box(.7, w - .5, -.05, .05, 0, .66, BK); [g.box(a, b, .04, .07, .12, .55, (.10, .09, .07)) for a, b in ((.85, 3.15), (3.45, 4.45), (4.75, 7.35))]
    for q in W3: fix(g, *q[:4], BK if q[4] > 2 else PO, q[4], (.33, .67) if q[4] > 2 else (), 1, BK, .1, bar=.04, blind=0, goods=[(.3, .12, .06), (.45, .3, .15)])
    for u in (.75, 3.3, 4.6, 7.5): g.box(u - .07, u + .07, -.05, .08, 0, 2.2, BK); g.box(u - .08, u + .08, -.05, .1, 2.1, 2.22, PO)
    bulbs(col, [g.P(.1 + i * .2, .09, 3.0 - .05 * abs(math.sin(i * .5))) for i in range(int(w / .2))], GOLD, .018); f.outline([(0, h + .04), (f.w, h + .04)], y=.11, step=.24); [wr(g, u, 2.6, .07, .2) for u in (3.3, 4.6)]; f.done(); g.done()

def b903(col, z):
    """Steamboat Art Company (Milner Building, 1910): red weatherboard, green and gold trim, arched corner entry; green shoe-shop front beside it."""
    d, S0, S1, k = 16.1, 454.5, 469.2, 1.7; RD, GR, YL = clap((.36, .07, .055), .15), (.055, .115, .095), (.68, .45, .13); G2 = clap((.075, .115, .105), .15); MR = (.26, .03, .035); wd = (.50, .24, .07); f = F(col, 1, S0, S1 - k, d, z, '903'); g = W(col, (d + k, S1), (d, S1 - k), z, '903c'); e = W(col, (d + 43.3, S1), (d + k, S1), z, '903e'); q = Build(col, '903r'); c1 = 7.2
    def kick(f, a, b): f.box(a, b, -.2, .06, .0, .14, 'ledge', 0); f.box(a, b, -.2, .045, .14, .62, GR); n = max(1, round((b - a) / 1.15)); [(f.box(a + (b - a) * (i + .12) / n, a + (b - a) * (i + .88) / n, .03, .07, .26, .5, YL, .005), f.box(a + (b - a) * (i + .12) / n + .045, a + (b - a) * (i + .88) / n - .045, .04, .08, .3, .46, MR, .005)) for i in range(n)]
    def frieze(f, a, b, zz=3.12): f.box(a, b, -.1, .07, zz, zz + .2, GR); f.box(a, b, -.1, .1, zz + .2, zz + .25, YL)
    def eye(f, u, a, zz=3.36): f.ring(GR, u - a / 2, u + a / 2, zz + .12, a * .42, .13, .07, 12); f.ring(YL, u - a / 2 + .05, u + a / 2 - .05, zz + .12, a * .42 - .05, .05, .05, 12); [f.box(p - .07, p + .07, -.02, .07, zz - .02, zz + .13, GR) for p in (u - a / 2 - .06, u + a / 2 + .06)]
    def crown(f, T): f.prof(RD, T, 4.6); f.cope(GR, [(u, y - .3) for u, y in T], .14, .06, snow=False); f.cope(YL, [(u, y - .16) for u, y in T], .06, .08, snow=False); f.cope(GR, [(u, y - .1) for u, y in T], .14, .14)
    def show(f, a, b, n, kind=None): f.store(a, b, 3.12, [1], GR, GR, 'gallery', bz=.62, tz=.62, mull=(b - a) / n); [f.box(a + (b - a) * i / n - .03, a + (b - a) * i / n + .03, -.05, .0, .66, 3.05, YL, .004) for i in range(n + 1)]; f.box(a, b, -.05, -.01, 2.5, 2.56, YL, .004)
    def sign(f, u, zz, s): f.text(u, zz + .05 * s, 'ART', 1.0 * s, 'old', (1, .70, .22), .1, .45, .2, ext=.03); f.text(u - .6 * s, zz + .06 * s, 'STEAMBOAT', .4 * s, 'serif', (.95, .93, .9), .06, .35, ext=.025, align='RIGHT'); f.text(u + .72 * s, zz + .06 * s, 'COMPANY', .4 * s, 'serif', (.95, .93, .9), .06, .35, ext=.025, align='LEFT'); f.text(u - 1.4 * s, zz - .32 * s, 'HOME - GIFTS', .17 * s, 'serif', (1, .74, .3), .05, .4); f.text(u + 1.5 * s, zz - .32 * s, 'JEWELRY - ART', .17 * s, 'serif', (1, .74, .3), .05, .4)
    # Lincoln Avenue: gallery half
    f.wall(RD, 0, c1, 3.1, 4.65); T = [(0, 6.1), (c1, 6.1)]; crown(f, T); kick(f, 0, c1); show(f, .25, c1 - .3, 6); f.wall(RD, c1 - .3, c1, .6, 3.12); f.wall(GR, 0, .25, .6, 3.12); frieze(f, 0, c1); [eye(f, u, 1.1) for u in (1.35, 3.45, 5.55)]; sign(f, 3.55, 4.95, .92); [f.goose(u, 5.45, 24, out=.7, c=(.05, .16, .12)) for u in (1.9, 3.5, 5.1)]; f.text(3.45, 2.8, 'STEAMBOAT  ART  COMPANY', .24, 'serif', (.9, .85, .7), -.04, .4); [f.box(u - .07, u + .07, -.05, .05, 3.35, 5.8, GR) for u in (.07, c1 - .07)]
    # Lincoln Avenue: green shop front
    w = f.w; T = [(c1, 5.4), (c1 + 1.85, 5.4), (c1 + 1.85, 5.95), (c1 + 3.6, 5.95), (c1 + 3.6, 5.4), (w, 5.4)]; f.prof(G2, T, 3.2, .02); f.box(c1, w, -.05, .1, 5.02, 5.36, MR); f.dent(YL, c1, w, 4.96, 5.02, .02, .06, .14); f.cope(GR, T, .09, .18); um = c1 + 2.725; f.box(um - .72, um + .72, -.05, .13, 4.94, 5.86, GR); f.box(um - .56, um + .56, .1, .16, 5.04, 5.76, MR)
    [(f.box(u - .4, u + .4, 0, .05, 4.42, 4.84, YL, .005), f.box(u - .355, u + .355, .02, .06, 4.46, 4.8, MR, .005)) for u in [c1 + .62 + i * 1.13 for i in range(5)]]; f.box(c1, w, -.1, .12, 4.24, 4.32, MR); f.box(c1, w, -.1, .07, 3.42, 4.24, GR); f.text(c1 + 2.9, 3.82, 'THE WESTERLY', .46, 'old', (1, .66, .16), .085, .7); [f.goose(u, 4.36, 20, out=.65, c=(.05, .1, .09)) for u in (c1 + 1.3, c1 + 2.9, c1 + 4.5)]; f.box(c1, w, -.1, .1, 3.3, 3.42, MR); disc(f, um, 5.45, .23, .12, .24, (.62, .28, .26), 20, .05); f.box(um - .05, um + .05, .15, .24, 5.1, 5.2, (.3, .16, .06))
    f.box(w - .22, w, -.3, .06, 0, 3.3, MR); f.box(c1, c1 + .2, -.3, .06, 0, 3.3, GR); f.store(c1 + .2, w - .22, 3.3, [-1.75, 3.6], MR, G2, 'west', bz=.62, tz=.72, door=(.30, .13, .05), mull=1.8); f.text(c1 + 3.8, 2.95, 'HATS - BOOTS - GIFTS', .2, 'old', (1, .66, .16), -.03, .5); [f.tube(u, .06, 2.5, .75, 3.2, .05, paint(MR)) for u in (c1 + .12, c1 + 1.95)]; f.box(c1 - .02, c1 + 2.1, .05, .85, 3.2, 3.32, GR); snow_slab(col, f.T(c1 + 1.04, .47, 3.32), 2.1, .75, .1, .05, 5)
    # angled corner entry with its arched hood on posts
    gw = g.w; c = gw / 2; g.wall(RD, 0, gw, 3.1, 5.95, y=0); A = [(u, v) for u, v, _ in g.arc(.02, gw - .02, 5.95, 1.02, 18)]; A[0], A[-1] = (0, 5.95), (gw, 5.95); A = [(u + 1e-4 * i, v) for i, (u, v) in enumerate(A)]; g.prof(RD, A, 5.94); g.cope(GR, A, .1, .16, .4); g.ring(GR, .24, gw - .24, 5.95, .8, .22, .05, 16); g.box(0, .16, -.05, .06, 3.1, 5.95, GR); g.box(gw - .16, gw, -.05, .06, 3.1, 5.95, GR); g.outline([(u, v + .05) for u, v in A], step=.16, y=.17)
    g.box(c - .92, c + .92, 0, .04, 4.0, 5.55, MR); [g.box(c - .8, c + .8, .03, .06, v, v + .035, YL) for v in (4.12, 5.44)]; g.text(c, 5.24, 'STEAMBOAT', .26, 'serif', (.95, .93, .9), .055, .4, ext=.02); g.text(c, 4.85, 'ART', .56, 'old', (1, .70, .22), .06, .5, .2, ext=.03); g.text(c, 4.45, 'COMPANY', .26, 'serif', (.95, .93, .9), .055, .4, ext=.02); g.text(c, 4.23, 'HOME - GIFTS - JEWELRY', .11, 'serif', (1, .74, .3), .055, .4); [g.goose(u, 5.75, 20, out=.7, c=(.4, .04, .04)) for u in (c - .45, c + .45)]
    g.wall(GR, 0, gw, 0, 3.12, [(.22, gw - .22, 0, 3.0)]); g.box(.22, gw - .22, -.2, 0, 2.18, 2.34, GR); fix(g, c, 2.34, gw - .44, .66, GR, 1, (), 1., dep=.9, snow=False); [door(g, u, .03, .92, 2.14, wd, -.1, .78, lit=1.) for u in (c - .47, c + .47)]; [wr(g, u, 1.45, .0, .17) for u in (c - .47, c + .47)]; o = 1.12; hw = 1.02
    for s in (-1, 1): u = c + s * hw; g.box(u - .16, u + .16, o - .16, o + .16, 0, .75, 'ledge', .01); g.box(u - .19, u + .19, o - .19, o + .19, .75, .83, 'stonetrim'); g.box(u - .07, u + .07, o - .07, o + .07, .83, 2.75, MR); g.box(u - .11, u + .11, o - .11, o + .11, 2.2, 2.5, GR); bulbs(col, [g.P(u, o + .13, 2.32)], [(1, .68, .36)], .05); g.box(u - .06, u + .06, 0, o, 2.72, 2.88, MR)
    g.box(c - hw - .14, c + hw + .14, 0, o + .1, 2.86, 2.98, GR); g.box(c - hw - .18, c + hw + .18, -.0, o + .14, 2.98, 3.05, YL); a0, a1 = c - hw - .14, c + hw + .14; A = g.arc(a0, a1, 3.05, .55, 16); g.b.mesh([(g.X(u), o + .02, v) for u, v, _ in A], [tuple(range(len(A)))[::-1]], paint(GR)); g.ring(YL, a0 + .1, a1 - .1, 3.06, .43, .05, .05, 16, o + .02); g.ring(YL, c - .4, c + .4, 3.06, .34, .05, .05, 12, o + .02); g.box(a0 + .3, c - .5, o, o + .05, 3.12, 3.2, YL); g.box(c + .5, a1 - .3, o, o + .05, 3.12, 3.2, YL); g.text(c, 3.19, '903', .2, 'old', (1, .78, .35), o + .035, .6)
    V = [(g.X(u + math.sin(t) * r), y, v + math.cos(t) * r) for r, y in ((.09, o + .16), (.09, 0), (0, o + .16)) for u, v, t in A]; n = len(A); g.b.mesh(V, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)] + [(i, 2 * n + i, 2 * n + i + 1, i + 1) for i in range(n - 1)], paint((.5, .46, .4))); V = [(g.X(u + math.sin(t) * r), y, v + math.cos(t) * r) for r, y in ((.10, o + .15), (.2, o + .08), (.21, 0)) for u, v, t in A]; g.b.mesh(V, [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(2) for i in range(n - 1)], SNOW()); light(col, g.P(c, .6, 2.8), 45, .3, (1, .62, .32))
    # 9th Street
    w = e.w; L = lambda x: w - x; e.wall(RD, w - 17, w, .6, 4.65, [(L(3.1), L(.25), .6, 3.12), (L(5.75), L(4.75), .6, 2.9), (L(10.2), L(7.9), 1.3, 2.75)]); e.wall(GR, L(5.75), L(4.75), 0, .62, [(L(5.7), L(4.8), 0, .62)]); T = [(w - 17, 5.1), (L(5.0), 5.1), (L(5.0), 5.85), (w, 5.85)]; crown(e, T); kick(e, w - 17, L(5.75)); kick(e, L(4.75), w)
    bare(lambda: e.store(L(3.1), L(.25), 3.12, [1], GR, GR, 'lit', bz=.62, tz=.62, mull=.72)); nook(e, L(3.05), L(.75), .68, 3.05, 1.5); [e.box(L(3.1) + 2.85 * i / 4 - .03, L(3.1) + 2.85 * i / 4 + .03, -.05, .0, .66, 3.05, YL, .004) for i in range(5)]; e.box(L(3.1), L(.25), -.05, -.01, 2.5, 2.56, YL, .004)
    frieze(e, w - 17, w); [eye(e, L(u), 1.05) for u in (2.5, 1.0, 5.25, 8.45, 9.65)]; [e.box(L(u) - .07, L(u) + .07, -.05, .05, .6, 3.12, GR) for u in (3.2, 5.8, 4.7, 7.85, 10.25)]; e.box(L(10.2), L(7.9), -.05, .05, 1.2, 1.3, GR); door(e, L(5.25), .05, .85, 2.1, GR, glassy=.7, frame=GR); fix(e, L(5.25), 2.3, 1.0, .6, GR, lit=.6, snow=False, dep=.7); fix(e, L(9.05), 1.3, 2.3, 1.45, YL, 4, (), .8, blind=.96); sign(e, L(2.35), 4.75, .78); [e.goose(L(u), 5.25, 20, out=.7, c=(.05, .16, .12)) for u in (1.2, 2.4, 3.6)]
    e.board(L(8.6), 4.05, 2.3, .5, (.62, .36, .08), y=.05, edge=(.4, .05, .05)); e.text(L(8.6), 4.05, 'EMBELLISHMENTS', .27, 'serif', (.35, .03, .03), .065, .3); cw = clap((.66, .62, .52), .15); fx = [(3.0, 1.0, 2.0, 1.5), (9.5, 1.0, 2.0, 1.5), (18.5, 1.0, 2.4, 1.5)]; e.wall(cw, 0, w - 17, 0, 4.6, [e.hole(*p) for p in fx] + [e.hole(14.0, .02, 1.0, 2.2)]); [fix(e, *p, (.7, .68, .6), 2, (), .8, GR, .1, goods=[(.4, .08, .05), (.5, .38, .2)]) for p in fx]; door(e, 14.0, .02, .95, 2.1, (.35, .05, .04), glassy=.6, frame=(.7, .68, .6)); e.cope(GR, [(0, 4.6), (w - 17, 4.6)], .1); awning(e, 12.6, 15.4, 3.4, .7, 1.0, (.55, .06, .02)); wr(e, L(7.0), 2.2, .06, .3)
    e.outline([(w - 17, 5.14), (L(5.0), 5.14), (L(5.0), 5.89), (w, 5.89)], y=.15, step=.24); f.outline([(0, 6.14), (c1, 6.14)], y=.15, step=.24); f.outline([(c1, 5.5), (c1 + 1.85, 5.5), (c1 + 1.85, 6.05), (c1 + 3.6, 6.05), (c1 + 3.6, 5.5), (f.w, 5.5)], y=.2, step=.22)
    P_ = [(d + .28, S0 + .02), (d + .28, S1 - k), (d + k, S1 - .28), (d + 17, S1 - .28), (d + 17, S0 + .02)]; Q_ = [(d + 17, S0 + .02), (d + 17, S1 - .28), (d + 43.3, S1 - .28), (d + 43.3, S0 + .02)]; prism(q, P_, z + 4.6, z + 4.75, DARK); prism(q, P_, z + 4.75, z + 4.98, SNOW()); prism(q, Q_, z + 4.05, z + 4.4, SNOW()); prism(q, [(d + .3, S0), (d + .3, S0 + .22), (d + 43.3, S0 + .22), (d + 43.3, S0)], z, z + 5.3, 'red2'); prism(q, [(d + 43.1, S0), (d + 43.1, S1 - .01), (d + 43.3, S1 - .01), (d + 43.3, S0)], z, z + 4.6, 'whitebrick'); prism(q, [(d + 16.9, S0 + .2), (d + 16.9, S1 - .02), (d + 17.05, S1 - .02), (d + 17.05, S0 + .2)], z + 4, z + 5.1, 'red2'); q.finish(); [x.done() for x in (f, g, e)]
BUILDINGS = {'942': b942, '928': b928, '924': b924, '912': b912, '908': b908, '902': b902, '941': b941, '929': b929, '917': b917, '911': b911, '903': b903}
