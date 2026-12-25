"""500 and 600 blocks: Space Station to the courthouse lawn, and Old Town Square to 5th Street."""
from facade import *
import facade
from mathutils import noise
from street import XM
import numpy as np
NAVY, WHITE, CREAM = (.018, .03, .085), (.74, .74, .71), (.70, .64, .50); PCLAP, LCLAP = (.42, .52, .62), (.34, .45, .48); TEAL, MAROON = (.03, .12, .18), (.20, .02, .045); OLIVE, YEL = (.09, .11, .03), (.92, .80, .40); SBLUE, SRED = (.012, .125, .56), (.52, .012, .02)
TERRA = lambda: scanmat('white_stucco', (.80, .76, .67), scale=.8, bump=.35, dist=.004, keep=.12)
BLOND = lambda: scanmat('yellow_brick', (.98, .82, .54), bump=.8, dist=.01, keep=.10)
PALE = lambda: scanmat('yellow_brick', (1.05, .92, .66), scale=.9, bump=.8, dist=.01, keep=.08)
RUST = lambda: scanmat('roof_slates_02', (.50, .13, .05), scale=.55, bump=1., dist=.02, keep=.25)

# ---- helpers the kit does not have ----
class F(facade.F):
    """Trim that ends flush with a building corner is pushed 12 mm past it: coincident faces render black."""
    def box(s, u0, u1, y0, y1, z0, z1, m, bv=.008): p = .012 if y1 > 1e-4 else 0; super().box(u0 - p * (abs(u0) < 1e-6), u1 + p * (abs(u1 - s.w) < 1e-6), y0, y1, z0, z1, m, bv)
class Fr(F):
    """A facade frame on any wall plane: M sits at the wall's foot, centre, with y pointing out of the wall."""
    def __init__(s, col, M, w, name='fr', seed=1): s.w, s.col, s.side, s.seed, s.M = w, col, 0, seed, M; s.b = Build(col, name); s.b.M = M
def flank(f, right, dep, y0=0.):
    """Side wall frame. Right flank: u = 0 at the street. Left flank: u = dep at the street."""
    q = 1 if right else -1; return Fr(f.col, f.M @ Matrix.Translation((-q * f.w / 2, y0 - dep / 2, 0)) @ Matrix.Rotation(q * PI / 2, 4, 'Z'), dep, f.b.name + 'side', f.seed + 3 + right)
def body(f, h, dep, m, left=True, right=True, roof=True, u0=0, u1=None, y0=0.):
    """Like shell, but leaves out sides that are modelled as flanks."""
    u1 = f.w if u1 is None else u1; m = Mt(m)
    if left: f.box(u0, u0 + .25, y0 - dep, y0 - .30, 0, h, m, 0)
    if right: f.box(u1 - .25, u1, y0 - dep, y0 - .30, 0, h, m, 0)
    f.box(u0, u1, y0 - dep - .2, y0 - dep, 0, h, m, 0); f.box(u0 + .05, u1 - .05, y0 - dep, y0 - .28, h - .62, h - .5, plain((.1, .1, .1), .9), 0)
    if roof: snow_slab(f.col, f.T((u0 + u1) / 2, y0 - dep / 2 - .15, h - .5), u1 - u0 - .5, dep - .3, .42, .3, f.seed, 0)
ROOMS = [((1, .50, .17), 1.5), ((1, .57, .24), 1.0), ((1, .46, .15), .6), ((1, .62, .32), 1.9)]
def room(k):
    if k < 0: return plain((.03, .03, .035), .8)
    c, e = ROOMS[k]
    def f(N): v = N.n('SeparateXYZ', Vector=N.n('UVMap').outputs[0]).outputs[1]; n = N.noise(1.7, 3, .5, N.n('NewGeometry').outputs['Position']); N.out(N.n('Emission', Color=(*c, 1), Strength=N.m('MULTIPLY', N.m('ADD', .22, N.m('MULTIPLY', N.m('POWER', v, 1.6), 1.1)), N.m('MULTIPLY', N.m('ADD', .35, n), e))))
    m = mat(f'room{k}', f); m.cycles.emission_sampling = 'NONE'; return m
def sash(g, u, z, w, h, fr=WHITE, y=0., rec=.13, transom=0., lit=None, cols=1, t=.07, blind=.5, meet=True):
    """Window in a masonry opening: frame set back in the reveal, glass, curtains and a lamplit room. No light object."""
    fr = Mt(fr); a, c, e = u - w / 2, u + w / 2, y - rec; k = (-1 if R.random() < .25 else R.randrange(4)) if lit is None else lit
    for p, q in ((a, a + t), (c - t, c)): g.box(p, q, e - .07, e + .02, z, z + h, fr, .005)
    rail = [z, z + h - t] + ([z + h - transom - t / 2] if transom else []) + ([z + (h - transom) / 2 - t / 3] if meet else [])
    for p in rail: g.box(a, c, e - .07, e + .02, p, p + t, fr, .005)
    for i in range(1, cols): q = a + w * i / cols; g.box(q - .02, q + .02, e - .05, e + .01, z, z + h, fr, 0)
    Q = lambda p, m: g.b.quad([(g.X(uu), yy, zz) for uu, yy, zz in p], m, ((0, 0), (1, 0), (1, 1), (0, 1))); Q(((c, e - .03, z), (a, e - .03, z), (a, e - .03, z + h), (c, e - .03, z + h)), glass()); rm = room(k); d = e - 1.1; A0, C0 = a - .35, c + .35
    Q(((A0, d, z - .2), (C0, d, z - .2), (C0, d, z + h + .2), (A0, d, z + h + .2)), rm); Q(((A0, y - .31, z - .2), (A0, d, z - .2), (A0, d, z + h + .2), (A0, y - .31, z + h + .2)), rm); Q(((C0, d, z - .2), (C0, y - .31, z - .2), (C0, y - .31, z + h + .2), (C0, d, z + h + .2)), rm); g.box(A0, C0, d, y - .31, z + h + .2, z + h + .23, plain((.5, .4, .28), .9), 0); g.box(A0, C0, d, y - .31, z - .23, z - .2, plain((.2, .13, .08), .9), 0)
    cl = R.choice([(.75, .66, .5), (.7, .7, .66), (.6, .5, .36)]); cm = mat(f'curtain{cl}', lambda N: N.out(N.n('MixShader', i0=.5, i1=N.n('BsdfDiffuse', Color=(*cl, 1)), i2=N.n('BsdfTranslucent', Color=(*cl, 1)))))
    if R.random() < blind: g.box(a, c, e - .16, e - .15, z + h * R.uniform(.45, .8), z + h, cm, 0)
    elif R.random() < .8:
        for q in (-1, 1): op = R.uniform(.2, .36); V = [(g.X(u + q * (w / 2 + .03 - i / 10 * w * op)), e - .2 + .03 * math.sin(i * 2.4), zz) for i in range(11) for zz in (z - .1, z + h + .1)]; g.b.mesh(V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(10)], cm)
def casing(g, u, z, w, h, trim, cap=None, y=0., wd=.14, sill=True):
    """Flat casing with a projecting cap, for windows in clapboard."""
    for a, b in ((u - w / 2 - wd, u - w / 2 + .008), (u + w / 2 - .008, u + w / 2 + wd)): g.box(a, b, y - .13, y + .035, z, z + h, trim)
    g.box(u - w / 2 - wd, u + w / 2 + wd, y - .13, y + .04, z + h, z + h + .2, trim); g.box(u - w / 2 - wd - .06, u + w / 2 + wd + .06, y - .05, y + .12, z + h + .2, z + h + .27, cap or trim)
    if sill: g.box(u - w / 2 - wd - .05, u + w / 2 + wd + .05, y - .13, y + .11, z - .09, z, cap or trim); snow_slab(g.col, g.T(u, y + .02, z), w + .2, .17, .07, .05, u * 7 + z)
def crown(g, m, u0, u1, z, h=.62, out=.36, lights=GOLD, y=0., snow=True, ends=True):
    """Plain painted cornice: frieze, bed mould and wide cap, with a string of bulbs under the lip."""
    e = .04 if ends else 0; g.box(u0, u1, y - .28, y + .05, z, z + h * .62, m); g.box(u0 - e * 2, u1 + e * 2, y - .28, y + out * .5, z + h * .6, z + h * .74, m); g.box(u0 - e * 4, u1 + e * 4, y - .28, y + out * .86, z + h * .74, z + h * .9, m); g.box(u0 - e * 5, u1 + e * 5, y - .28, y + out, z + h * .9, z + h, m)
    if snow: snow_slab(g.col, g.T((u0 + u1) / 2, y + out / 2 - .14, z + h), u1 - u0 + e * 6, out + .26, .2, .06, g.seed + u0); icicles(g.col, g.P(u0, y + out * .9, z + h * .74), g.P(u1, y + out * .9, z + h * .74), 3, .28)
    if lights: bulbs(g.col, [g.P(u0 + (u1 - u0) * (i + .5) / max(1, int((u1 - u0) / .3)), y + out + .02, z + h * .88) for i in range(max(1, int((u1 - u0) / .3)))], lights, .02)
def blade(f, u, z, w, h, color, lines, font, size, tc=(1, .85, .6), shape='rect', em=.25, gap=.25):
    """Hanging sign at right angles to the wall, lettered on both sides."""
    f.box(u - .02, u + .02, 0, gap + w, z + h / 2 + .1, z + h / 2 + .14, (.02, .02, .02))
    for q in (-1, 1):
        g = Fr(f.col, f.M @ Matrix.Translation((f.X(u), gap + w / 2, 0)) @ Matrix.Rotation(q * PI / 2, 4, 'Z'), w, 'blade'); g.board(w / 2, z, w, h, color, shape, y=.035, edge=tc, t=.035)
        for i, t in enumerate(lines): g.text(w / 2, z + (len(lines) / 2 - .5 - i) * size * 1.15, t, size, font, tc, y=.045, em=em, ext=.004)
        g.done()
    for q in (.12, w - .12): f.box(u - .01, u + .01, gap + q - .01, gap + q + .01, z + h / 2, z + h / 2 + .12, (.02, .02, .02))
def poly(g, pts, y0, y1, m, bv=.01):
    """Extruded outline given as (u, z), counter-clockwise as the viewer sees it."""
    n = len(pts); g.b.mesh([(g.X(u), y, z) for y in (y1, y0) for u, z in pts], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], Mt(m), bv)
def rod(g, a, b, r, m, n=8, r1=None):
    """Round bar between two (u, y, z) points."""
    a, b = [Vector((g.X(p[0]), p[1], p[2])) for p in (a, b)]; d = (b - a).normalized(); x = d.orthogonal().normalized(); e = d.cross(x); r1 = r if r1 is None else r1
    V = [o + (x * math.cos(i * 2 * PI / n) + e * math.sin(i * 2 * PI / n)) * q for o, q in ((a, r), (b, r1)) for i in range(n)]; g.b.mesh(V, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))], Mt(m))
def stroke(g, pts, y, r, m):
    for a, b in zip(pts, pts[1:]): rod(g, (a[0], y, a[1]), (b[0], y, b[1]), r, m, 6)
BRUSH = {'S': [[(.62, .88), (.40, 1.0), (.14, .88), (.12, .68), (.42, .52), (.60, .32), (.50, .08), (.24, 0), (.02, .14)]], 'p': [[(.10, .62), (.13, .2), (.10, -.28)], [(.12, .48), (.32, .64), (.52, .48), (.46, .18), (.28, .06), (.12, .16)]], 'a': [[(.48, .52), (.28, .62), (.08, .42), (.08, .14), (.26, .02), (.44, .18), (.48, .56), (.50, .14), (.58, .02)]], 'c': [[(.48, .54), (.28, .64), (.08, .42), (.10, .14), (.28, .0), (.50, .12)]], 'e': [[(.10, .32), (.46, .38), (.40, .58), (.24, .62), (.08, .40), (.12, .12), (.30, .0), (.50, .12)]],
         't': [[(.26, .95), (.24, .3), (.28, .06), (.44, .04)], [(.02, .64), (.50, .70)]], 'i': [[(.12, .58), (.14, .02)], [(.12, .82), (.13, .87)]], 'o': [[(.28, .62), (.08, .42), (.10, .12), (.28, .0), (.48, .16), (.48, .46), (.28, .62)]], 'n': [[(.10, .60), (.12, .02)], [(.12, .40), (.30, .60), (.46, .48), (.48, .02)]]}
def brush(g, u, z, txt, h, y, m, r=.082):
    """Jumpy hand-painted sign lettering, drawn as thick strokes."""
    W = dict(S=.76, i=.34, t=.58); ws = [W.get(c, .70 if c != ' ' else .42) for c in txt]; x = u - sum(ws) * h / 2
    for i, (c, w) in enumerate(zip(txt, ws)):
        if c != ' ': dz = .07 * h * math.sin(i * 2.1); a = .09 * math.sin(i * 1.7 + 1); [stroke(g, [(x + (px - a * pz) * h * .98, z - h * .42 + dz + (pz + a * px) * h * .95) for px, pz in s], y, r * h * (1.15 if c == 'S' else 1), m) for s in BRUSH[c]]
        x += w * h
def lozenge(w, h, n=8): r = h / 2; return [(-w / 2 + r + r * math.cos(PI / 2 + PI * i / n), r * math.sin(PI / 2 + PI * i / n)) for i in range(n + 1)] + [(w / 2 - r + r * math.cos(-PI / 2 + PI * i / n), r * math.sin(-PI / 2 + PI * i / n)) for i in range(n + 1)]
def lit(c, e, rough=.35): return mat(f'lit{c}{e}', lambda N: N.out(principled(N, Base_Color=(*c, 1), Roughness=rough, Emission_Color=(*c, 1), Emission_Strength=e)))
def batten(g, m, u0, u1, z0, z1, step=.32, y=0.): n = max(1, round((u1 - u0) / step)); [g.box(u0 + (u1 - u0) * i / n - .025, u0 + (u1 - u0) * i / n + .025, y - .02, y + .022, z0, z1, m, 0) for i in range(n + 1)]
def swag(col, a, b, sag=.35, step=.3, r=.028, c=GOLD): n = max(2, int((b - a).length / step)); bulbs(col, [a.lerp(b, i / n) - Vector((0, 0, sag * 4 * i / n * (1 - i / n))) for i in range(n + 1)], c, r)

# ---- 644 Space Station ----
def gas_letter(h, u, z, t, y):
    """Tall slab letter that nearly fills its box."""
    o = h.text(u, z, t, 1.80, 'fat', (.42, .004, .012), y=y, em=.25, ext=.006); o.scale.x = .53; return o
def stateflag(col, s, d, z, H=8.8):
    """Tall black pole with the Colorado flag hanging in light snow, at the edge of the forecourt."""
    g = Fr(col, Matrix.Translation((d, s, z)) @ Matrix.Rotation(PI / 2, 4, 'Z'), 1., 'flagpole'); m = plain((.012, .013, .014), .4, .3); u = .5; rod(g, (u, 0, -.2), (u, 0, .5), .11, m, 12, .075); rod(g, (u, 0, .5), (u, 0, H), .075, m, 12, .045); rod(g, (u, 0, H), (u, 0, H + .1), .05, m, 10, .07); rod(g, (u, 0, H + .1), (u, 0, H + .3), .07, m, 10, .005)
    W, L, nx, nz = 1.0, 1.75, 10, 14; C = dict(b=canvas((.012, .04, .20)), w=canvas((.72, .72, .70)), r=canvas((.45, .012, .02)), y=canvas((.75, .48, .05)))   # hoist along the pole, the fly sagging down in folds
    def P(i, j): a, b = i / nx, j / nz; f = b * L; x = f * (.34 - .10 * a) + .05 * math.sin(b * 9 + a * 2) * b; return (g.X(u + .06 + x), .09 * math.sin(b * 11 + a * 1.3) * min(1, b * 3), H - .12 - a * W - f * .80)
    V = [P(i, j) for i in range(nx + 1) for j in range(nz + 1)]; Q = {k: [] for k in C}
    for i in range(nx):
        for j in range(nz):
            a, f = (i + .5) / nx * W, (j + .5) / nz * L; q = math.hypot(a - W / 2, f - .62); k = 'y' if q < .19 else 'r' if q < .36 and not (f > .62 and abs(a - W / 2) < .16) else 'w' if W / 3 < a < W * 2 / 3 else 'b'; n = nz + 1; Q[k].append((i * n + j, i * n + j + 1, i * n + n + j + 1, i * n + n + j))
    for k, F_ in Q.items():
        if F_: g.b.mesh(V, F_, C[k])
    g.done()
def spacesign(col, s, d, z):
    """The 1960s roadside sign: LIQUOR square, staggered GAS boxes, notched red name box and the starburst ball."""
    w = 1.94; M = Matrix.Translation((d, s, z)) @ Matrix.Rotation(PI, 4, 'Z'); fr = [Fr(col, M @ Matrix.Rotation(PI * q, 4, 'Z'), w, 'spacesign') for q in (0, 1)]; g = fr[0]; c = w / 2; blue, red, wh = plain(SBLUE, .35, coat=.4), lit(SRED, .25), lit((.92, .9, .84), .75); D = .31
    rod(g, (c, 0, .2), (c, 0, 5.8), .15, blue, 16); g.box(c - .4, c + .4, -.4, .4, .5, .56, plain((.2, .2, .2), .5, 1))
    for a, b, z0, z1 in ((0, .64, 4.05, 5.32), (.65, 1.29, 4.42, 5.72), (1.3, 1.94, 4.05, 5.32), (.67, 1.27, 3.74, 4.39)): g.box(a, b, -D, D, z0, z1, blue, .015)
    n = [(-.24, 0), (2.18, 0), (2.06, .40), (2.20, .82), (-.26, .82), (-.12, .40)]; poly(g, [(u, 5.78 + v) for u, v in n], -D - .03, D + .03, red, .012)
    rod(g, (c, 0, 6.6), (c, 0, 7.0), .055, WHITE, 10); C = Vector((0, 0, 7.36)); rb = .34; ball = lit((.86, .84, .78), .55)
    V = [C + rb * Vector((math.sin(PI * i / 12) * math.cos(PI * j / 12), math.sin(PI * i / 12) * math.sin(PI * j / 12), math.cos(PI * i / 12))) for i in range(13) for j in range(24)]; g.b.mesh(V, [(i * 24 + j, i * 24 + 24 + j, i * 24 + 24 + (j + 1) % 24, i * 24 + (j + 1) % 24) for i in range(12) for j in range(24)], ball)
    dirs = [Vector(q).normalized() for q in ((0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0), (1, .0, .5), (1, 0, -.5), (-1, 0, .5), (-1, 0, -.5), (.62, .8, 0), (-.62, .8, 0), (.62, -.8, 0), (-.62, -.8, 0), (.3, .75, .8), (-.3, -.75, .8), (.3, -.75, -.8), (-.3, .75, -.8))]
    for q in dirs[:12]:
        a, b = C + q * (rb - .03), C + q * .70; tu = lambda p: (c - p.x, p.y, p.z); rod(g, tu(a), tu(b), .085, red, 8, .036)
        if q.z > -.9: bulbs(col, [M @ (C + q * .73)], [(1, .74, .42)], .032)
    bulbs(col, [M @ (C + Vector((math.cos(i * 2.4) * math.sqrt(1 - t * t), math.sin(i * 2.4) * math.sqrt(1 - t * t), t)) * (rb + .015)) for i in range(18) for t in (1 - 2 * (i + .5) / 18,)], [(1, .74, .42)], .017)
    snow_slab(col, M @ TRS(0, 0, 6.6), 2.3, .6, .12, .05, 3); [snow_slab(col, M @ TRS(q, 0, 5.32), .6, .6, .1, .05, 3) for q in (-.65, .65)]; snow_slab(col, M @ TRS(0, 0, 7.36 + rb * .9), .3, .3, .07, .04, 5)
    for h in fr:
        for a, b, z0, z1, t in ((0, .64, 4.05, 5.32, 'G'), (.65, 1.29, 4.42, 5.72, 'A'), (1.3, 1.94, 4.05, 5.32, 'S')): h.box(a + .035, b - .035, D - .01, D + .02, z0 + .04, z1 - .04, wh, .004); gas_letter(h, (a + b) / 2, (z0 + z1) / 2, t, D + .024)
        h.box(.70, 1.24, D - .01, D + .02, 3.78, 4.35, wh, .004); h.text(c, 4.19, '7TH STREET', .115, 'sans', (.05, .035, .02), y=D + .024, ext=.002); h.text(c, 4.0, 'LIQUOR', .19, 'sans', (.30, .17, .03), y=D + .024, em=.1, ext=.003)
        brush(h, c + .035, 6.2, 'Space Station', .238, D + .05, lit((.95, .93, .88), .7))
        h.box(c - .5, c + .5, .17, .24, 1.35, 2.75, wh, .01); h.text(c, 2.60, 'UNLEADED', .20, 'sans', (.03, .03, .03), y=.25, ext=.004); h.text(c - .04, 2.27, '2.89', .46, 'sans', (.42, .004, .012), y=.25, em=.2, ext=.004); h.text(c + .36, 2.38, '9', .2, 'sans', (.42, .004, .012), y=.25, ext=.004); h.text(c, 1.98, 'DIESEL', .19, 'sans', (.01, .2, .04), y=.25, ext=.004); h.text(c - .04, 1.65, '3.29', .46, 'sans', (.42, .004, .012), y=.25, em=.2, ext=.004); h.text(c + .36, 1.76, '9', .2, 'sans', (.42, .004, .012), y=.25, ext=.004)
        h.done()
    light(col, M @ Vector((0, .9, 4.8)), 14, .5, (1, .85, .7), 'POINT'); light(col, M @ Vector((0, -.9, 4.8)), 14, .5, (1, .85, .7), 'POINT')
def b644(col, z):
    """644 Lincoln, Space Station: canopy, landmark sign, brick store with rust-red roof, and the little brown stand next door."""
    p = F(col, -1, 717, 755.6, 13.6, z, '644lot'); lot = lambda: mat('lot644', lambda N: [N.out(principled(N, Base_Color=N.mix(N.step(N.noise(.55, 6, .62, N.n('NewGeometry').outputs['Position']), .44, .60), (.84, .89, .97, 1), N.mix(.25, scan(N, 'asphalt_snow', 1, .8, .02)[0], (.35, .4, .5, 1))), Roughness=.55, Normal=scan(N, 'snow_02', 1, .9, .03)[2]))]); p.box(3.6, p.w, -31, 0, -.35, .03, lot(), 0); p.done(); blue, red, wh = plain(SBLUE, .35, coat=.4), lit(SRED, .2), plain((.8, .8, .78), .5)
    spacesign(col, 723.4, -16.9, z); stateflag(col, 730.4, -13.2, z); q = F(col, -1, 720.9, 726.4, 15.4, z, '644bed')
    for a, b, c, d in ((0, 5.5, -.25, 0), (0, 5.5, -3.0, -2.75), (0, .25, -2.75, -.25), (5.25, 5.5, -2.75, -.25)): q.box(a, b, c, d, 0, .55, 'orange', 0); q.box(a - .03, b + .03, c - .03, d + .03, .55, .62, 'stonetrim')
    q.box(.2, 5.3, -2.8, -.2, .2, .42, plain((.1, .07, .05), .9), 0); snow_slab(col, q.T(2.75, -1.5, .42), 5.2, 2.6, .38, .1, 9); q.done()
    # canopy
    w, dp = 15.7, 7.3; f = F(col, -1, 728.7, 728.7 + w, 18.2, z, '644can'); z0, z1 = 4.45, 5.72; f.box(.1, w - .1, -dp + .1, -.1, z0 + .1, z0 + .16, wh, 0); f.box(.1, w - .1, -dp + .1, -.1, z1 - .3, z1 - .2, wh, 0); snow_slab(col, f.T(w / 2, -dp / 2, z1 - .2), w - .2, dp - .2, .46, .16, 644, 0)
    sides = [f, flank(f, False, dp), flank(f, True, dp), Fr(col, f.M @ Matrix.Translation((0, -dp, 0)) @ Matrix.Rotation(PI, 4, 'Z'), w, '644back')]
    for g in sides:
        n = 4; c0 = .162 if g in sides[1:3] else 0; [g.box(c0, g.w - c0, -.16, 0, z0 + .24 + (z1 - z0 - .24) * i / n + .008, z0 + .24 + (z1 - z0 - .24) * (i + 1) / n - .008, blue, .012) for i in range(n)]; g.box(max(c0, .02) + .01, g.w - max(c0, .02) - .01, -.12, -.03, z0 + .2, z1 - .02, (.01, .04, .2), 0); g.box(-.03, g.w + .03, -.2, .035, z0, z0 + .22, red, .015); bulbs(col, [g.P(g.w * (i + .5) / int(g.w / .45), .05, z1 - .03) for i in range(int(g.w / .45))], GOLD, .022)
    for g, u in ((f, 3.1), (sides[1], dp / 2)): poly(g, [(u + a, 5.18 + b) for a, b in lozenge(2.75, .92)], -.02, .10, red, .02); poly(g, [(u + a, 5.18 + b) for a, b in lozenge(2.6, .78)], .06, .112, lit((.9, .88, .84), .9)); poly(g, [(u + a, 5.18 + b) for a, b in lozenge(2.53, .71)], .06, .122, lit(SRED, .3)); brush(g, u, 5.2, 'Space Station', .275, .135, lit((.95, .93, .88), .7))
    for u in (3.0, 12.6):
        f.box(u - .22, u + .22, -dp / 2 - .22, -dp / 2 + .22, 0, z0 + .1, blue, .03); f.box(u - .24, u + .24, -dp / 2 - .24, -dp / 2 + .24, 0, .75, red, .02)
    for u in (5.5, 10.1):
        y = -dp / 2; f.box(u - 1.5, u + 1.5, y - .5, y + .5, -.02, .16, 'concrete', .02); f.box(u - .5, u + .5, y - .28, y + .28, .16, 1.05, plain(SRED, .3, coat=.5), .02); f.box(u - .5, u + .5, y - .27, y + .27, 1.05, 1.75, plain((.05, .05, .055), .35, coat=.4), .02); f.box(u - .54, u + .54, y - .32, y + .32, 1.75, 1.98, blue, .02)
        for q0 in (-1, 1): f.box(u - .24, u + .24, y + q0 * .27 - .012, y + q0 * .27 + .012, 1.2, 1.58, lit((.55, .8, .95), .8), .004); f.box(u + .32, u + .42, y + q0 * .3 - .04, y + q0 * .3 + .04, .9, 1.4, plain((.03, .03, .03), .5), .01); rod(f, (u + .56, y + q0 * .2, 1.3), (u + .62, y + q0 * .24, .5), .018, (.02, .02, .02)); rod(f, (u + .62, y + q0 * .24, .5), (u + .53, y + q0 * .2, 1.7), .018, (.02, .02, .02)); f.box(u - 1.2, u - .85, y + q0 * .1 - .15, y + q0 * .1 + .15, .16, .85, plain((.12, .12, .13), .4, .6), .03) if q0 > 0 else 0
    for u in (3.0, 7.85, 12.7):
        for y in (-1.8, -5.5): f.box(u - .3, u + .3, y - .3, y + .3, z0 + .07, z0 + .1, glow((1, .9, .74), 9), 0); light(col, f.P(u, y, z0 + .02), 60, .6, (1, .86, .66))
    [g.done() for g in sides]
    # store
    f = F(col, -1, 731, 755.6, 44.5, z, '644'); w, h = f.w, 3.75; BR = scanmat('brick_wall_006', (.36, .17, .10), bump=.9, dist=.012, keep=.6); body(f, h, 14, BR); G = 8.2; H = [(1.2, 3.4, .75, 2.4), (4.0, 5.4, .75, 2.4), (6.4, 10.0, 0, 2.5), (11.2, 13.4, .75, 2.4), (14.0, 16.2, .75, 2.4), (17.0, 19.2, .75, 2.4), (20.0, 21.1, 0, 2.3), (21.6, 23.6, .75, 2.4)]; f.wall(BR, 0, w, 0, h, H)
    for a, b, c, d in H:
        if c: f.store(a, b, 2.4, [1], (.05, .04, .035), BR, 'candy', bz=.75, tz=0, mull=1.2)
    f.store(6.4, 10.0, 2.5, [.9, -1.8, .9], (.05, .04, .035), (.05, .04, .035), 'candy', bz=.3, tz=0, rec=.35, door=(.06, .05, .05)); f.store(20.0, 21.1, 2.3, [-1.1], (.05, .04, .035), (.05, .04, .035), rec=.3, tz=0, door=(.06, .05, .05))
    f.box(-.02, 5.05, 0, 1.45, 2.62, 2.7, (.3, .22, .15), 0); f.box(11.35, w, 0, 1.45, 2.62, 2.7, (.3, .22, .15), 0)
    for a, b in ((-.1, 5.6), (10.8, w)): (f.awn(a, b, 4.1, 1.15, 1.6, RUST(), .2, True, 0, y=-.05), snow_slab(col, f.T((a + b) / 2, .38, 3.79) @ Matrix.Rotation(math.atan2(1.15, 1.6), 4, 'X'), b - a - .1, 1.05, .15, .09, a, .02), icicles(col, f.P(a, 1.55, 2.76), f.P(b, 1.55, 2.76), 3, .3))
    A, B, zg = G - 3.0, G + 3.0, 2.9; ap = 5.35  # entrance gable, 2.6 m deep
    f.prof('cream', [(A + .25, zg), (G, ap - .15), (B - .25, zg)], zg - .02, y=2.3, t=.12); br = plain((.16, .07, .03), .6)
    for a, b in (((A - .1, zg - .06), (G, ap)), ((G, ap), (B + .1, zg - .06))):
        dx, dz = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dz); nx, nz = -dz / L * .14, dx / L * .14; V = [(f.X(u), y, zz) for y in (2.62, -.6) for u, zz in (a, b, (b[0] + nx, b[1] + nz), (a[0] + nx, a[1] + nz))]; f.b.mesh(V, [(0, 1, 2, 3), (7, 6, 5, 4), (3, 2, 6, 7), (1, 0, 4, 5), (0, 3, 7, 4), (2, 1, 5, 6)], RUST()); k = .76 if a[0] < G - .1 else .24; snow_slab(col, f.T(a[0] + dx * k + nx, 1.0, a[1] + dz * k + nz) @ Matrix.Rotation(-math.atan2(dz, dx), 4, 'Y'), L * .47, 3.1, .15, .08, 6)
        V = [(f.X(u), y, zz) for y in (2.40, 2.28) for u, zz in (a, b, (b[0], b[1] - .26), (a[0] + (.3 if a[0] < G else -0), a[1] - .0))]
    f.box(A + .1, B - .1, 2.28, 2.42, zg - .2, zg, br); f.box(G - .09, G + .09, 2.28, 2.38, zg, ap - .1, br); [stroke(f, [(G + q * .9, zg + .75), (G, zg + 1.75)], 2.36, .07, br) for q in (-1, 1)]; [stroke(f, [(G + q * 1.15, zg + 1.25), (G, zg + 1.25)], 2.36, .07, br) for q in (-1, 1)]; f.box(A + .1, B - .1, -.05, 2.3, zg - .1, zg - .05, (.4, .3, .2), 0)
    f.box(G - 1.35, G + 1.35, 2.38, 2.5, zg + .05, zg + .68, plain((.8, .78, .74), .5)); f.box(G - 1.3, G + 1.3, 2.4, 2.52, zg + .09, zg + .64, lit(SRED, .35)); brush(f, G, zg + .38, 'Space Station', .28, 2.54, lit((.95, .93, .88), .7)); [rod(f, (u, 2.15, 0), (u, 2.15, zg - .15), .15, scanmat('dark_wooden_planks', (.35, .2, .1)), 12) for u in (A + .5, B - .5)]; f.outline([(A - .1, zg - .02), (G, ap + .08), (B + .1, zg - .02)], y=2.66); light(col, f.P(G, 1.4, zg - .25), 60, .5, (1, .8, .55))
    f.text(3.3, 2.95 - .42, 'OPEN', .22, 'sans', (1, .12, .05), y=-.3, em=5); [light(col, f.P(u, .9, 2.55), 26, .5, (1, .78, .5)) for u in (2.5, 14, 21)]
    fe = scanmat('weathered_plank_siding', (.40, .10, .06)); [f.box(15.2 + i * .19, 15.36 + i * .19, 8.0, 8.05, 0, 1.75 + .04 * math.sin(i * 7), fe, 0) for i in range(23)]; f.box(15.2, 19.6, 7.95, 8.0, 1.2, 1.3, fe, 0); snow_slab(col, f.T(17.4, 8.02, 1.78), 4.4, .08, .08, .06, 3); f.done()
    # stand beside 628
    k = F(col, -1, 750.2, 755.5, 23.2, z, '644b'); w = k.w; body(k, 3.1, 6.2, BR); k.wall(BR, 0, w, 0, 3.1, [(.7, 1.5, .0, 2.1), (2.0, 3.4, .95, 2.1), (3.8, 4.7, .95, 2.1)]); k.box(.7, 1.5, -.2, -.14, 0, 2.1, (.5, .45, .36)); sash(k, 2.7, .95, 1.4, 1.15, lit=1, cols=2); sash(k, 4.25, .95, .9, 1.15, lit=0)
    pk = scanmat('weathered_plank_siding', (.36, .15, .06), keep=.3); k.box(-.1, w + .1, -.3, .55, 2.25, 3.3, pk); batten(k, pk, -.1, w + .1, 2.25, 3.3, .3, .55); snow_slab(col, k.T(w / 2, .12, 3.3), w + .2, .85, .24, .07, 8); k.board(1.9, 2.8, 1.7, .6, (.42, .2, .07), y=.62); k.text(1.9, 2.8, 'BURGERS', .3, 'west', (.9, .75, .45), y=.63); k.outline([(-.1, 3.28), (w + .1, 3.28)], y=.6); k.done()

# ---- 628 to 600 ----
def b628(col, z):
    """628 Lincoln (1938): yellow board and batten over a red-brick shopfront, olive cornice, roof deck. Now Salt & Lime."""
    f = F(col, -1, 755.9, 764, 14.6, z, '628'); w, h, dp, zb = f.w, 4.72, 44, 2.72; yel = scanmat('wood_peeling_paint_weathered', YEL, keep=.05, bump=.2, dist=.003); g = flank(f, False, 18); ol = paint(OLIVE)
    body(f, h, dp, 'cream', left=False, roof=False); f.box(0, .25, -dp, -18, 0, h, 'cream', 0); snow_slab(col, f.T(w / 2, -30, h - .5), w - .5, 27, .42, .3, 6, 0)
    f.wall(yel, 0, w, 0, h, [(.55, w - .5, 0, 2.55)]); g.wall(yel, 0, 17.7, zb, h); g.wall('whitebrick' if False else scanmat('painted_brick', (.74, .62, .33), scale=1.6, bump=.8, keep=.1), 0, 17.7, 0, zb)
    for q, a in ((f, w), (g, 18)): batten(q, yel, 0, a, zb + .2, h, .31); q.box(-.03 * (q is f), a + .06 * (q is g), -.05, .07, zb, zb + .2, ol); q.box(0, a, -.05, .1, h - .1, h + .22, ol); q.box(-.42 * (q is f), a - .3 * (q is g), -.3, .42, h + .22, h + .46, ol, .02); [q.box(.25 + i * .5 - .05, .25 + i * .5 + .05, .08, .36, h + .04, h + .22, ol, .01) for i in range(int(a / .5))]; icicles(col, q.P(0, .4, h + .22), q.P(a, .4, h + .22), 4, .32)
    f.box(-.06, .12, -.3, .05, 0, zb, ol); f.box(-.05, .1, -.3, .045, zb, h, yel); f.store(.55, w - .5, 2.55, [2.4, 1.6, -1.55, 1.5], ol, 'red', 'bar', bz=.62, tz=.5, mull=1.3, door=(.36, .02, .02))
    f.board(2.5, 3.9, 2.9, .78, (.03, .14, .10), edge=(.55, .62, .2)); f.text(2.5, 3.92, 'Salt & Lime', .52, 'lob', (.92, .95, .72), em=.35); [f.goose(u, 4.55, 24) for u in (1.6, 3.5, 6.3)]
    wd = scanmat('dark_wooden_planks', (.42, .22, .10)); zd = h + .46; f.box(-.05, w + .05, -14, -.02, zd - .12, zd, wd); snow_slab(col, f.T(w / 2, -7, zd), w - .4, 13.4, .14, .25, 4, 0); wire = plain((.12, .12, .12), .4, .8)
    for q, a in ((f, w), (g, 14.0)):  # deck rail, wire infill, light poles
        o = 0 if q is f else 4.0; n = round(a / 1.35); X = [o + a * i / n for i in range(n + 1)]; [q.box(x - .05, x + .05, -.12, -.02, zd - .3, zd + 1.12, wd) for x in X]; q.box(o, o + a, -.14, .02, zd + 1.12, zd + 1.18, wd); q.box(o, o + a, -.1, -.04, zd + .12, zd + .2, wd); snow_slab(col, q.T(o + a / 2, -.06, zd + 1.18), a, .16, .1, .06, 5)
        for i in range(1, 6): q.box(o, o + a, -.075, -.069, zd + .2 + i * .15, zd + .206 + i * .15, wire, 0)
        street.garland(col, q.P(o, .03, zd + 1.1), q.P(o + a, .03, zd + 1.1), 0, 9, .12); P = [o + a * i / max(2, round(a / 2.8)) for i in range(max(2, round(a / 2.8)) + 1)]; [rod(q, (x, -.2, zd), (x, -.2, zd + 2.75), .03, plain((.6, .6, .6), .3, 1)) for x in P]; [swag(col, q.P(a0, -.2, zd + 2.7), q.P(b0, -.2, zd + 2.7), .28, .28, .03) for a0, b0 in zip(P, P[1:])]
    [swag(col, f.P(u, -.2, zd + 2.7), f.P(w - u, -12, zd + 2.7), .5, .4, .03) for u in (0, w / 2 + .1, w)]; light(col, f.P(w / 2, -5, zd + 2.4), 90, 1.5, (1, .6, .28), 'POINT')
    [sash(g, u, 1.0, 1.1, 1.1, OLIVE, lit=1) for u in ()]; f.done(); g.done()
def b624(col, z):
    """624 Lincoln Center (1938/2004): three grey-blue clapboard false fronts with navy cornices, and the bridge over the alley walk."""
    f = F(col, -1, 764.02, 783.9, 14.6, z, '624'); w = f.w; C, N = clap(LCLAP), paint(NAVY); A = [(0, 5.55, 5.0), (5.55, 12.15, 5.75), (12.15, w, 5.0)]; body(f, 4.6, 40, C, right=False); g = flank(f, True, 24); g.wall(C, .3, 24, 0, 4.6, [(1.4, 3.6, .5, 2.7), (5, 7.5, .5, 2.7), (10, 12.5, .5, 2.7)]); [sash(g, u, .5, ww, 2.2, NAVY, lit=0, cols=2, meet=False, blind=0) for u, ww in ((2.5, 2.2), (6.25, 2.5), (11.25, 2.5))]; f.box(.3, w - .3, -24.3, -24.05, 0, 4.6, C, 0); f.box(w - .25, w, -39.9, -24, 0, 4.6, C, 0)
    H = [(.55, 5.0, 0, 2.78), (6.1, 11.6, 0, 2.78), (12.7, 15.75, 0, 2.78), (16.75, 19.35, 0, 2.7)]; f.wall('cream', 0, 16.2, 0, 3.0, H[:3]); f.wall(scanmat('white_stucco', (.03, .045, .13), bump=.6, dist=.006, keep=.02), 16.2, w, 0, 3.0, H[3:])
    for i, (a, b, h) in enumerate(A):
        f.wall(C, a, b, 3.0, h - .1); f.box(a, b, -.05, .07, 2.98, 3.2, N); f.box(a + (0 if i else 0), a + .14, -.05, .05, 3.2, h, N); f.box(b - .14, b, -.05, .05, 3.2, h, N); crown(f, N, a, b, h - .1, .62, .40)
        if i == 1: [f.box(q, q + .02, -2.6, 0, 4.4, h + .1, C, 0) for q in (a, b - .02)]
    [f.box(u - .2, u + .2, -.05, .09, 0, 2.98, 'cream') for u in (5.55, 12.15)]
    blk = (.03, .03, .035); f.store(.55, 5.0, 2.78, [1], blk, 'cream', 'clothes', bz=.7, tz=0, mull=1.1); f.store(6.1, 11.6, 2.78, [1.5, -2.2, 1.8], blk, 'cream', 'gallery', bz=.6, tz=0, mull=1.8, door=(.42, .015, .015), rec=1.3); f.store(12.7, 15.75, 2.78, [-1.15, 1.9], blk, 'cream', 'candy', bz=.7, tz=0, mull=2); f.store(16.75, 19.35, 2.7, [1], blk, (.03, .045, .13), 'gifts', bz=.75, tz=0, mull=.9)
    f.board(2.5, 4.0, 2.7, .62, (.10, .02, .035)); f.text(2.5, 4.0, 'Deja Vu Consignment', .27, 'serif', (.95, .88, .7), em=.2); f.board(14.2, 4.0, 3.3, .66, (.10, .035, .015), edge=(.62, .45, .18)); f.text(14.2, 4.12, 'Rocky Mountain', .27, 'west', (.95, .82, .5), em=.25); f.text(14.2, 3.84, 'CHOCOLATE FACTORY', .2, 'west', (.95, .82, .5), em=.25)
    f.board(18.1, 4.0, 1.6, .85, NAVY, edge=(.75, .52, .08)); f.text(18.1, 4.1, 'Believe', .42, 'lob', (.9, .66, .14), em=.25); f.text(18.1, 3.76, 'STEAMBOAT', .15, 'sans', (.9, .66, .14), em=.2); blade(f, 12.25, 3.15, .9, 1.1, (.12, .04, .015), ['Fudge &', 'Truffles'], 'script', .19, shape='arch')
    [f.goose(u, z0, 24, c=blk) for u, z0 in ((2.5, 4.65), (8.85, 5.3), (14.2, 4.65), (18.1, 4.65))]; f.text(2.5, 3.1, '624', .13, 'serif', (.8, .6, .2), y=.08); f.done(); g.done()
    b = F(col, -1, 783.9, 788.35, 15.7, z, '624b'); w = b.w; b.wall(C, 0, w, 3.3, 5.35); b.wall(C, .85, w - .85, 5.35, 6.0); b.box(0, w, -.3, .06, 3.1, 3.36, N); crown(b, N, 0, .85, 5.3, .5, .3); crown(b, N, w - .85, w, 5.3, .5, .3); crown(b, N, .78, w - .78, 5.85, .62, .4); [b.box(q, q + .1, -.05, .05, 3.3, 5.9, N) for q in (.8, w - .9)]
    b.text(w / 2, 4.95, 'LINCOLN', .46, 'serif', NAVY, y=.05, ext=.03); b.text(w / 2, 4.38, 'CENTER', .46, 'serif', NAVY, y=.05, ext=.03); b.box(0, w, -5, -.3, 3.2, 3.3, CREAM, 0); b.box(0, w, -5.2, -5, 3.2, 5.3, C, 0); [b.box(q, q + .05, -5, -.3, 3.2, 5.3, C, 0) for q in (0, w - .05)]; b.box(0, w, -5, -.3, 4.9, 5.0, (.1, .1, .1), 0); snow_slab(col, b.T(w / 2, -2.6, 5.0), w - .2, 4.6, .35, .2, 3, 0)
    [b.box(q, q + .22, -.3, .05, 0, 3.1, N) for q in (0, w - .22)]; b.box(0, w, -27, 0, -.1, .02, scanmat('stone_brick_wall_001', (.3, .28, .26)), 0); [swag(col, b.P(.1, -y, 3.0), b.P(w - .1, -y - 1.5, 3.0), .3, .22, .026) for y in range(1, 24, 3)]; light(col, b.P(w / 2, -2.5, 3.0), 45, .8, (1, .64, .32)); light(col, b.P(w / 2, -12, 3.2), 60, .8, (1, .64, .32), 'POINT'); street.wreath(col, b.M @ TRS(0, .1, 3.45, PI), .28); b.done()
def b612(col, z):
    """612 Lincoln: one-storey grey-blue clapboard with navy pilasters and cornice. Overland."""
    f = F(col, -1, 788.35, 802.2, 14.3, z, '612'); w, h = f.w, 5.0; C, N = clap(LCLAP), paint(NAVY); body(f, 4.6, 33, C); u = [0, 3.4, 6.9, 10.4, w - .55]; bl = (.02, .03, .05); f.wall(C, 0, w, 3.0, h - .1, []); f.box(0, w, -.3, .08, 2.86, 3.14, N); crown(f, N, 0, w, h - .1, .62, .42)
    for q in u: f.box(q, q + .42, -.3, .1, 0, 2.9, N); f.box(q - .04, q + .46, -.3, .14, 0, .3, N)
    f.box(3.42, 3.62, -.05, .06, 3.1, h, N); f.box(w - .13, w, -.3, .06, 0, h, N); f.box(0, .13, -.05, .06, 3.1, h, N)
    f.store(.42, 3.4, 2.86, [.9, -1.6, .6], N, N, 'west', bz=.35, tz=.5, door=NAVY); f.store(3.82, 6.9, 2.86, [1], N, N, 'clothes', bz=.35, tz=.5, mull=1.55); f.store(7.32, 10.4, 2.86, [1], N, N, 'west', bz=.35, tz=.5, mull=1.55); f.store(10.82, w - .55, 2.86, [1], N, N, 'clothes', bz=.35, tz=.5, mull=1.3)
    blk = (.02, .03, .025); gd = (.85, .72, .42); f.board(8.6, 4.0, 2.9, 1.25, blk, 'oval', edge=gd); f.text(8.6, 4.05, 'OVERLAND', .42, 'old', gd, y=.065, em=.25); f.text(8.6, 3.72, 'SHEEPSKIN & LEATHER', .13, 'serif', gd, y=.065, em=.2); stroke(f, [(7.9, 4.3), (8.3, 4.5), (8.5, 4.4), (8.8, 4.55), (9.3, 4.3)], .06, .015, gd)
    f.board(1.8, 4.0, 1.9, .62, blk, 'oval', edge=gd); f.text(1.8, 4.0, 'OVERLAND', .27, 'old', gd, y=.065, em=.25); [f.goose(q, 4.72, 24, c=blk) for q in (1.8, 7.9, 9.3, 12.4)]; [bulbs(col, [f.P(q + .21, .2, 2.4)], [(1, .66, .32)], .05) for q in u[1:4]]; f.done()
def pubcorn(g, u0, u1, z, big=2.55, k=1., lo=0, hi=0):
    """Old Town Pub's bracketed cornice: maroon scroll brackets and modillions under a deep cream soffit."""
    T, Mr, W = paint(TEAL), paint(MAROON), paint((.72, .66, .54)); a, b = u0 - lo, u1 + hi; g.box(u0, u1, -.3, .05, z - .1, z + .42 * k, T); g.box(u0, u1, -.3, .09, z - .16, z - .08, Mr); g.box(a, b, -.3, .62 * k, z + .42 * k, z + .50 * k, W); g.box(a - .04 * bool(lo), b + .04 * bool(hi), -.3, .69 * k, z + .50 * k, z + .60 * k, Mr); g.box(a - .06 * bool(lo), b + .06 * bool(hi), -.3, .73 * k, z + .60 * k, z + .68 * k, T)
    n = max(1, round((u1 - u0) / .43)); [g.box(u0 + (u1 - u0) * (i + .5) / n - .06, u0 + (u1 - u0) * (i + .5) / n + .06, .04, .5 * k, z + .27 * k, z + .42 * k, Mr) for i in range(n)]; n = max(1, round((u1 - u0 - .3) / big))
    for i in range(n + 1): u = u0 + .16 + (u1 - u0 - .32) * i / n; [g.box(u - .08, u + .08, .04, y, z + p * k, z + q * k, Mr, .02) for y, p, q in ((.56 * k, .2, .42), (.36 * k, .0, .22), (.2 * k, -.22, .02))]; g.box(u - .05, u + .05, .04, .13, z - .36 * k, z - .2 * k, W, .02)
    snow_slab(g.col, g.T((a + b) / 2, .2 * k, z + .68 * k), b - a, 1.0 * k, .26, .07, g.seed); icicles(g.col, g.P(a, .7 * k, z + .6 * k), g.P(b, .7 * k, z + .6 * k), 4, .4); n = int((b - a) / .32); bulbs(g.col, [g.P(a + (b - a) * (i + .5) / n, .75 * k, z + .57 * k) for i in range(n)], GOLD, .021)
def pwin(g, u, z, w, h, pair=False, lit=None):
    """Maroon sash in white casing with a teal cap."""
    q = w / 2 + .1 if pair else 0
    for x in ((u - q, u + q) if pair else (u,)): sash(g, x, z, w, h, MAROON, rec=.1, lit=lit, t=.055)
    if pair: g.box(u - .1, u + .1, -.3, .03, z, z + h, WHITE)
    casing(g, u, z, w * (1 + pair) + .2 * pair, h, paint(WHITE), paint(TEAL)); W = w * (1 + pair) + .2 * pair; g.box(u - W / 2 - .22, u + W / 2 + .22, -.05, .15, z + h + .27, z + h + .31, MAROON)
def pshop(g, a, b, z0=1.3, z1=3.25, n=1, on=0):
    """Ground-floor pub window: big pane, awning sash above, white-framed panel below."""
    T, W, Mr = paint(TEAL), paint(WHITE), paint(MAROON); c = (a + b) / 2; sash(g, c, z0, b - a, z1 - z0, Mr, rec=.1, transom=.5, cols=1, lit=on, meet=False, blind=.15, t=.06)
    for p, q in ((a - .13, a + .008), (b - .008, b + .13)): g.box(p, q, -.13, .035, z0 - .75, z1, W)
    g.box(a - .13, b + .13, -.13, .035, z1, z1 + .14, W); g.box(a - .2, b + .2, -.05, .11, z1 + .14, z1 + .2, Mr); g.box(a - .16, b + .16, -.13, .09, z0 - .1, z0, Mr); g.box(a, b, -.13, .02, z0 - .75, z0 - .1, T); g.box(a + .1, b - .1, -.1, .035, z0 - .65, z0 - .2, W); g.box(a + .18, b - .18, -.1, .045, z0 - .57, z0 - .28, PCLAP); snow_slab(g.col, g.T(c, .02, z0), b - a, .14, .06, .05, a)
def b600(col, z):
    """600 Lincoln, Albany Hotel (1904): two-storey pale grey-blue clapboard with a bracketed cornice on both streets. Old Town Pub."""
    f = F(col, -1, 802.2, 818, 13.3, z, '600'); w, h, D = f.w, 8.05, 18.; C, T, Mr, W = clap(PCLAP, .13), paint(TEAL), paint(MAROON), paint(WHITE); g = flank(f, True, D); st = 'ledge'; zb = 3.72
    body(f, h, D, C, right=False); f.wall(C, 0, w, .35, h, [(2.17 - .85, 2.17 + .85, 5.0, 6.65), (6.65, 7.35, 5.0, 6.65), (8.5, 9.2, 5.0, 6.65), (13.6 - .85, 13.6 + .85, 5.0, 6.65), (.9, 2.55, 1.3, 3.25), (3.45, 4.35, 1.3, 3.25), (10.55, 12.05, 1.3, 3.25), (13.2, 14.75, 1.3, 3.25)]); f.box(0, w, -.3, .06, -.1, .38, st, 0)
    pwin(f, 2.17, 5.0, .75, 1.65, True); pwin(f, 7.0, 5.0, .7, 1.65); pwin(f, 8.85, 5.0, .7, 1.65); pwin(f, 13.6, 5.0, .75, 1.65, True); [pshop(f, a, b, on=k) for a, b, k in ((.9, 2.55, 0), (3.45, 4.35, 1), (10.55, 12.05, 0), (13.2, 14.75, 1))]
    S1, S2 = [(2.1, 0), (5.2, 0), (7.75, 1), (11.7, 1), (15.7, 0)], [(.5, 1.75), (6.65, 7.85), (8.55, 9.8), (12.65, 14.05), (14.6, 15.95)]; g.wall(C, .3, D, .35, h, [(u - (.35 + .5 * p), u + (.35 + .5 * p), 5.0, 6.65) for u, p in S1] + [(a, b, 1.3, 3.25) for a, b in S2] + [(16.75, 17.65, .35, 2.7)] + [(2.65 + i * .8, 3.2 + i * .8, 1.65, 2.95) for i in range(3)]); g.box(0, D, -.3, .06, -.1, .38, st, 0)
    [pwin(g, u, 5.0, .75 if p else .7, 1.65, p) for u, p in S1]; [pshop(g, a, b, on=i % 2) for i, (a, b) in enumerate(S2)]
    for i in range(3):  # oval windows with moulded hoods
        u = 2.925 + i * .8; e = [(math.cos(a * PI / 14), math.sin(a * PI / 14)) for a in range(28)]; sash(g, u, 1.65, .55, 1.3, PCLAP, rec=.12, meet=False, lit=0, blind=0, t=.01); P = [(u + .275 * x, 2.3 + .65 * y) for x, y in e]
        for j in range(28): p, q = P[j], P[(j + 1) % 28]; cu, cz = u + (.29 if e[j][0] + e[(j + 1) % 28][0] > 0 else -.29), 2.3 + (.66 if e[j][1] + e[(j + 1) % 28][1] > 0 else -.66); g.b.mesh([(g.X(p[0]), -.005, p[1]), (g.X(q[0]), -.005, q[1]), (g.X(cu), -.005, cz)], [(0, 2, 1) if 0 else (0, 1, 2)], paint(PCLAP))
        for (a, b), rr, mm in ((((j, j + 1)), .035, W) for j in range(28)): stroke(g, [(u + .29 * e[a % 28][0], 2.3 + .67 * e[a % 28][1]), (u + .29 * e[b % 28][0], 2.3 + .67 * e[b % 28][1])], .01, rr, mm)
        stroke(g, [(u + .37 * e[j][0], 2.32 + .75 * e[j][1]) for j in range(15)], .04, .035, T)
    g.box(16.75, 17.65, -.16, -.1, .35, 2.7, plain(TEAL, .4)); g.box(16.9, 17.5, -.11, -.08, 1.4, 2.4, W); casing(g, 17.2, .35, .9, 2.35, W, T, sill=False); g.board(3.9, 3.42, 2.5, .5, (.10, .16, .13), edge=(.5, .42, .2)); g.text(3.9, 3.42, 'Old Town Pub', .36, 'west', (.85, .7, .35), em=.2)
    for q, a in ((f, w), (g, D)):
        q.box(-.1 * (q is g), a + .1 * (q is f), -.05, .10, zb, zb + .14, Mr); q.box(-.16 * (q is g), a + .16 * (q is f), -.05, .17, zb + .14, zb + .26, T); q.dent(Mr, 0, a, zb - .1, zb, out=.09, step=.3); snow_slab(col, q.T(a / 2, .04, zb + .26), a, .22, .09, .06, 3); pubcorn(q, 0, a, h, hi=.62 * (q is f), lo=.0)
        for u in ((0, a - .2) if q is f else (0, a - .2)): q.box(u, u + .2, -.05, .05, .38, h - .1, T); q.box(u - .02, u + .22, -.05, .08, .38, .62, Mr); q.box(u + .05, u + .15, 0, .06, .7, zb - .12, PCLAP)
    # entry vestibule with stoop
    a, b, d, v = 5.0, 8.75, 1.55, 3.55; f.box(a, b, 0, d - .06, -.1, .42, st, 0); f.box(a, b, d - .2, d, .42, 1.15, C); [f.box(p, q, d - .3, d, 1.15, v, C) for p, q in ((a, a + .8), (b - .8, b))]; f.box(a, a + .12, 0, d - .3, .4, v, C, 0); f.wall(W, a + .8, b - .8, 3.05, v, y=d); A = f.arc(a + .8, b - .8, 2.55, .42); f.wall(W, a + .8, b - .8, 2.55, 3.05, [(a + .8, b - .8, 2.55, 2.97, .42)], y=d); f.ring(Mr, a + .8, b - .8, 2.55, .42, .09, .05, y=d); f.box(a + .8, b - .8, d - .2, d + .02, 2.48, 2.56, W); sash(f, (a + b) / 2, 1.2, b - a - 1.6, 1.8, W, y=d, rec=.12, lit=1, blind=0, meet=False)
    [f.box(u, u + .16, d - .05, d + .05, .42, v, T) for u in (a - .02, b - .14)]; s = flank(f, True, d, y0=d); s.M = s.b.M = f.M @ Matrix.Translation((f.X(b), d / 2, 0)) @ Matrix.Rotation(PI / 2, 4, 'Z'); s.wall(C, 0, d, .4, v, [(.35, 1.25, .8, 2.85)]); s.box(.35, 1.25, -.12, -.06, .8, 2.85, scanmat('wood_peeling_paint_weathered', (.26, .11, .04), keep=.2)); poly(s, [(.8 + .22 * math.cos(i * PI / 10), 2.05 + .5 * math.sin(i * PI / 10)) for i in range(20)], -.08, -.045, lit((.9, .5, .2), .7)); casing(s, .8, .8, .9, 2.05, W, Mr, sill=False, wd=.1); s.box(0, .14, -.02, .05, .42, v, T); s.done()
    f.box(a - .12, b + .15, -.05, d + .12, v, v + .16, T); f.box(a - .28, b + .32, -.05, d + .3, v + .16, v + .24, W); f.box(a - .34, b + .38, -.05, d + .36, v + .24, v + .38, Mr); snow_slab(col, f.T((a + b) / 2, d / 2 + .1, v + .38), b - a + .6, d + .4, .26, .08, 9); f.dent(Mr, a, b, v + .02, v + .16, y=d, out=.2, step=.4, fill=.3); street.garland(col, f.P(a - .2, d + .36, v + .3), f.P(b + .3, d + .36, v + .3), .0, 13, .1)
    f.text((a + b) / 2, 3.22, 'OLD TOWN PUB', .2, 'west', (.02, .1, .16), y=d + .012); wd = paint((.62, .66, .70)); rl = plain((.10, .045, .03), .5); f.box(b, b + 1.35, .1, d - .1, -.1, .78, wd); [f.box(b + 1.35, b + 1.35 + .27 * (4 - i), .1, d - .1, -.1, .16 * (i + 1), wd) for i in range(4)]; snow_slab(col, f.T(b + 1.6, d / 2 + .5, .6), .01, .01, .01, .05, 1)
    for y in (.12, d - .12): [f.box(x - .03, x + .03, y - .03, y + .03, zz, zz + .95, rl) for x, zz in ((b + .1, .78), (b + 1.35, .78), (b + 2.4, .16))]; f.box(b + .1, b + 1.35, y - .035, y + .035, 1.7, 1.77, rl); f.b.mesh([(f.X(u), yy, zz) for yy in (y + .035, y - .035) for u, zz in ((b + 1.35, 1.68), (b + 2.4, 1.06), (b + 2.4, 1.13), (b + 1.35, 1.77))], [(0, 1, 2, 3), (7, 6, 5, 4), (3, 2, 6, 7), (1, 0, 4, 5)], rl); [rod(f, (b + .2 + i * .17, y, .78), (b + .2 + i * .17, y, 1.72), .012, rl, 5) for i in range(7)]
    light(col, f.P(b + .8, d * .6, 3.3), 26, .2, (1, .62, .3), 'POINT'); [bulbs(col, [q.P(u, .14, 2.55)], [(1, .66, .32)], .06) for q, U in ((f, (3.0, 9.9, 12.65)), (g, (2.2, 6.1, 8.2, 11.3, 14.3))) for u in U]; [light(col, q.P(u, .4, 2.6), 9, .1, (1, .62, .3), 'POINT') for q, u in ((f, 12.65), (g, 5.6), (g, 11.3))]
    f.board(12.62, 2.0, .5, 1.25, (.03, .03, .03), edge=(.45, .3, .12)); f.text(12.62, 2.48, 'PUB', .2, 'west', (.9, .75, .4), em=.2); [f.text(12.62, 2.22 - i * .14, t, .085, 'serif', (.85, .8, .7)) for i, t in enumerate(('burgers', 'chili', 'live music', 'cocktails', 'since 1904'))]
    # lower rear wings on 6th Street
    for a, b, hh, nm in ((D, D + 10, 6.0, 1), (D + 10, D + 16.8, 4.3, 0)):
        q = Fr(col, f.M @ Matrix.Translation((-w / 2, -(a + b) / 2, 0)) @ Matrix.Rotation(PI / 2, 4, 'Z'), b - a, '600r', nm); L = b - a; q.wall(C, 0, L, 0, hh, [(L * .55, L * .55 + 1, .2, 2.4)]); q.box(L * .55, L * .55 + 1, -.16, -.1, .2, 2.4, plain(TEAL, .4)); casing(q, L * .55 + .5, .2, 1, 2.2, W, T, sill=False); pubcorn(q, 0, L, hh, 2.2, .75, hi=.45); q.box(L - .2, L, -.05, .05, 0, hh, T); q.done(); f.box(.02, w - .32, -b, -b + .2, 0, hh, C, 0); f.box(0, .2, -b + .01, -a - .22, 0, hh, C, 0); f.box(.02, w - .32, -b, -a, hh - .4, hh - .3, (.1, .1, .1), 0); snow_slab(col, f.T(w / 2, -(a + b) / 2, hh - .3), w - .3, L - .1, .4, .3, 5, 0)
    f.done(); g.done()

# ---- 522 Routt County Courthouse and its lawn ----
def scroll(g, u, z, y, r, q, m, n=11):
    """Spiral leaf scroll in relief."""
    P = [(u + q * r * (1 - .078 * i) * math.cos(i * .72 + 1.9), z + r * (1 - .078 * i) * math.sin(i * .72 + 1.9)) for i in range(n)]
    for i, (a, b) in enumerate(zip(P, P[1:])): rod(g, (a[0], y, a[1]), (b[0], y, b[1]), .035, m, 5)
def relief(g, u, z, w, h, y=0.):
    """Terra cotta parapet panel: shield between leaf scrolls."""
    t = TERRA(); g.box(u - w / 2, u + w / 2, y - .05, y + .02, z - h / 2, z + h / 2, PALE(), 0); [g.box(a, b, y - .05, y + .05, c, d, t, .01) for a, b, c, d in ((u - w / 2, u + w / 2, z - h / 2, z - h / 2 + .06), (u - w / 2, u + w / 2, z + h / 2 - .06, z + h / 2), (u - w / 2, u - w / 2 + .06, z - h / 2, z + h / 2), (u + w / 2 - .06, u + w / 2, z - h / 2, z + h / 2))]
    poly(g, [(u - .13, z + .2), (u - .15, z), (u, z - .22), (u + .15, z), (u + .13, z + .2)], y - .02, y + .07, t)
    if w > 1.2: [(scroll(g, u + q * w * .2, z - .02, y + .03, h * .27, q, t), scroll(g, u + q * w * .36, z + .02, y + .03, h * .22, -q, t)) for q in (-1, 1)]
def bays(g, u0, u1, y=0., up=0., n=3, trans=0., skip=None, pier=1.15):
    """A stretch of courthouse wall: n bays of paired windows on three floors, sunk between brick pilasters."""
    B, t, wi = BLOND(), TERRA(), plain((.80, .80, .77), .45); p1 = (u1 - u0 - 2 * pier + .55) / n; cs = [u0 + pier - .275 + p1 * (i + .5) for i in range(n)]; H = []; W, Q, e = min(.95, (p1 - .55 - .3) / 2), .3, y - .10; zc = 9.35 + up; tw = 2.15 + (.62 if trans else 0)
    for i, c in enumerate(cs):
        if i == skip: continue
        for q in (-1, 1): x = c + q * (W + Q) / 2; H += [(x - W / 2, x + W / 2, a, b) for a, b in ((.95, 2.25), (3.5, 5.55), (6.95, 6.95 + tw))]
    if skip is not None: c = cs[skip]; H.append((c - 1.3, c + 1.3, .3, 5.0, 1.3))
    g.wall(B, u0, u1, .6, 10.9 + up, H, y=e, t=.3); g.box(u0, u1, e - .3, y + .06, -.3, .72, 'sandsm', .02)
    for i, h in enumerate(H if skip is None else H[:-1]): sash(g, (h[0] + h[1]) / 2, h[2], h[1] - h[0], h[3] - h[2], wi, y=e, rec=.10, transom=trans if h[2] > 6 else 0, lit=[2, 0, 1, 1, 3, -1, 0, 2, -1, 1, 0][(i * 7 + int(u0 * 3)) % 11], t=.075); g.box(h[0] - .04, h[1] + .04, e - .05, e + .06, h[2] - .1, h[2], PALE())
    for a, b in [(u0, u0 + pier)] + [((p + q) / 2 - .275, (p + q) / 2 + .275) for p, q in zip(cs, cs[1:])] + [(u1 - pier, u1)]:
        g.box(a, b, y - .15, y, .7, zc, B, 0); g.box(a - .03, b + .03, y - .15, y + .05, 2.78, 3.38, t); g.box(a - .03, b + .03, y - .15, y + .045, zc, zc + .38, t)
    for i, c in enumerate(cs):
        if i != skip:
            for q in (-1, 1): x = c + q * (W + Q) / 2; g.box(x - .27, x + .27, e - .02, e + .035, 5.8, 6.62, PALE(), .006); g.box(x - .19, x + .19, e, e + .042, 5.88, 6.54, B, 0)
        relief(g, c, 10.85 + up, min(2.0, p1 * .72), .62, y)
    if n == 3: [relief(g, (p + q) / 2, 10.85 + up, .5, .5, y) for p, q in zip(cs, cs[1:])] if skip is not None else 0
    g.box(u0, u1, y - .4, y + .07, 2.36, 2.78, t); g.box(u0, u1, y - .4, y + .04, zc + .38, zc + .62, t); g.box(u0, u1, y - .4, y + .16, zc + .62, zc + .78, t, .03); g.box(u0, u1, y - .4, y + .08, zc + .78, zc + .86, t); g.box(u0, u1, y - .4, y, zc + .86, 11.35 + up, B, 0); g.box(u0 - .03, u1 + .03, y - .45, y + .09, 11.35 + up, 11.72 + up, t, .05)
    snow_slab(g.col, g.T((u0 + u1) / 2, y - .17, 11.72 + up), u1 - u0, .5, .24, .09, 5 + u0); snow_slab(g.col, g.T((u0 + u1) / 2, y + .05, zc + .78), u1 - u0, .2, .08, .08, 6 + u0); snow_slab(g.col, g.T((u0 + u1) / 2, y + .0, 2.78), u1 - u0, .13, .05, .08, 7 + u0); n = int((u1 - u0) / .33); bulbs(g.col, [g.P(u0 + (u1 - u0) * (i + .5) / n, y + .12, 11.68 + up) for i in range(n)], GOLD, .027); return cs
def b522(col, z):
    """522 Lincoln, Routt County Courthouse (1923, R. K. Fuller): blond brick, white terra cotta, columned entry with eagles."""
    f = F(col, -1, 868, 904.8, 38.4, z + .45, '522'); w, D = f.w, 19.; B, t = BLOND(), TERRA(); a, b = 11.3, 24.8; bays(f, 0, a); bays(f, b, w); cs = bays(f, a, b, y=.7, up=.78, trans=.62, skip=1, pier=1.0); c = cs[1]
    for u in (a, b): f.box(u - (.0 if u == a else .3), u + (.3 if u == a else 0), -.3, .30, .6, 12.1, B, 0); [f.box(u - (.05 if u == a else .3), u + (.3 if u == a else .05), -.35, .32, p, q, t) for p, q in ((2.36, 2.78), (10.5, 10.9), (12.13, 12.5))]
    L, Rr = flank(f, False, D), flank(f, True, D); bays(L, 0, D - .4, n=4); bays(Rr, .4, D, n=4); f.box(0, w, -D - .3, -D, 0, 11.4, B, 0); f.box(.2, w - .2, -D, -.3, 10.8, 10.9, (.1, .1, .1), 0); f.box(a + .02, b - .02, -D, -.2, 11.6, 11.7, (.1, .1, .1), 0); [f.box(u, u + .25, -D, .2, 10.9, 12.3, B, 0) for u in (a, b - .25)]
    [snow_slab(col, f.T((p + q) / 2, -D / 2, h), q - p - .3, D - .4, .42, .4, 5, 0) for p, q, h in ((0, a, 10.9), (b, w, 10.9), (a, b, 11.7))]; f.box(15, 16.3, -9, -7.7, 11, 13.4, B); snow_slab(col, f.T(15.65, -8.35, 13.4), 1.3, 1.3, .3, .1, 5)
    # entrance: arched doorway between fluted columns, inscription, eagles
    y = .7; e = y - .1; wd = scanmat('dark_wooden_planks', (.42, .14, .05), keep=.35); f.ring(t, c - 1.3, c + 1.3, 3.7, 1.3, .34, .10, 15, y=e); [f.box(p, q, e - .3, e + .10, .3, 3.7, t) for p, q in ((c - 1.64, c - 1.3), (c + 1.3, c + 1.64))]; f.box(c - .16, c + .16, e, e + .2, 4.95, 5.45, t)
    for q in (0, 1):
        p0 = c - 1.3 + q * 1.3; f.box(p0 + .02, p0 + 1.28, e - .42, e - .34, .3, 3.0, wd); [f.box(p0 + u0, p0 + u0 + .46, e - .36, e - .315, zz, zz + .55, wd, .02) for u0 in (.14, .70) for zz in (.45, 1.1, 1.75, 2.35)]; f.box(c + (.08 if q else -.12), c + (.12 if q else -.08), e - .33, e - .27, 1.35, 1.75, plain((.75, .52, .2), .25, 1)); street.wreath(col, f.T(p0 + .65, e - .27, 2.15), .3)
    f.box(c - 1.3, c + 1.3, e - .42, e - .28, 3.0, 3.16, wd); [f.box(c - 1.3 + 2.6 * i / 6 - .02, c - 1.3 + 2.6 * i / 6 + .02, e - .38, e - .33, 3.16, 5.0, wd, 0) for i in range(7)]; [f.box(c - 1.3, c + 1.3, e - .38, e - .33, zz, zz + .04, wd, 0) for zz in (3.7, 4.3)]; f.b.quad([(f.X(c + 1.3), e - .45, 3.0), (f.X(c - 1.3), e - .45, 3.0), (f.X(c - 1.3), e - .45, 5.0), (f.X(c + 1.3), e - .45, 5.0)], room(3)); f.box(c - 1.45, c + 1.45, e - .5, e - .46, .3, 5.05, (.2, .12, .07), 0)
    for q in (-1, 1):
        u, yc = c + q * 2.12, y + .42; n = 80; zr = [(1.05, .39), (3.0, .385), (5.45, .335)]; V = []
        for zz, r in zr: V += [(f.X(u) + math.cos(i * 2 * PI / n) * r * (1 - .055 * abs(math.sin(i * PI / 4))), yc + math.sin(i * 2 * PI / n) * r * (1 - .055 * abs(math.sin(i * PI / 4))), zz) for i in range(n)]
        f.b.mesh(V, [(k * n + i, k * n + (i + 1) % n, k * n + n + (i + 1) % n, k * n + n + i) for k in range(2) for i in range(n)], t)
        for r, p0, p1 in ((.52, .72, .86), (.46, .86, 1.05), (.40, 5.45, 5.55), (.47, 5.55, 5.68)): rod(f, (u, yc, p0), (u, yc, p1), r, t, 24)
        f.box(u - .56, u + .56, yc - .56, yc + .56, .1, .74, t); f.box(u - .54, u + .54, y, yc + .54, 5.68, 5.82, t)
    f.box(c - 2.75, c + 2.75, y - .1, y + .92, 5.82, 6.16, t, .02); f.box(c - 2.68, c + 2.68, y - .1, y + .86, 6.16, 6.92, t, .01); f.box(c - 2.85, c + 2.85, y - .1, y + 1.02, 6.92, 7.06, t, .02); f.box(c - 3.05, c + 3.05, y - .1, y + 1.22, 7.06, 7.26, t, .03); f.text(c, 6.53, 'ROUTT  COUNTY', .46, 'old', (.06, .045, .03), y=y + .862, ext=.003); f.text(c, 5.55, 'COURTHOUSE', .27, 'old', (.06, .045, .03), y=e + .062, ext=.003); snow_slab(col, f.T(c, y + .6, 7.26), 6.1, 1.2, .2, .08, 9)
    f.box(c - 2.0, c + 2.0, y - .1, y + .62, 7.26, 8.3, t, .02); f.box(c - 2.05, c + 2.05, y - .1, y + .68, 8.3, 8.42, t, .02); snow_slab(col, f.T(c, y + .3, 8.42), 3.9, .7, .16, .08, 9)
    for q in (-1, 1):  # eagles with folded wings on tall blocks
        u = c + q * 2.12; f.box(u - .36, u + .36, y - .1, y + .72, 7.26, 8.1, t, .02); Y = y + .45; rod(f, (u, Y, 8.1), (u, Y, 8.75), .24, t, 12, .15); rod(f, (u, Y, 8.75), (u, Y + .02, 9.0), .13, t, 10, .1); rod(f, (u, Y + .06, 8.93), (u, Y + .22, 8.86), .055, t, 6, .015)
        for v in (-1, 1): poly(f, [(u + v * a0, b0) for a0, b0 in ((.06, 8.86), (.26, 9.08), (.36, 8.9), (.33, 8.3), (.24, 8.05), (.10, 8.2))][::v], Y - .2, Y + .1, t, .03)
        snow_slab(col, f.T(u, Y, 8.99), .2, .2, .05, .04, 9)
    f.box(c - .95, c + .95, y - .12, y - .04, 9.05, 9.75, t); f.box(c - .85, c + .85, y - .1, y - .035, 9.13, 9.67, PALE(), 0); stroke(f, [(c - .6 + i * .12, 9.55 - .28 * math.sin(i * PI / 10)) for i in range(11)], y - .02, .055, t); [stroke(f, [(c + q * .6, 9.55), (c + q * .64, 9.22)], y - .02, .045, t) for q in (-1, 1)]
    for i in range(4): f.box(c - 2.9 - i * .0, c + 2.9, y, y + 1.15 + .36 * (3 - i), -.45 + .19 * i, -.45 + .19 * (i + 1), 'concrete', .01)
    snow_slab(col, f.T(c, y + 1.9, -.07), 5.6, .3, .03, .08, 4); rl = plain((.02, .02, .02), .4, .5)
    for q in (-1.75, 1.75): rod(f, (c + q, y + 1.0, 1.2), (c + q, y + 2.35, .62), .025, rl); [rod(f, (c + q, yy, a0), (c + q, yy, b0), .022, rl) for yy, a0, b0 in ((y + 1.0, .3, 1.2), (y + 2.35, -.4, .62))]
    f.wall(t, c - 1.72, c + 1.72, 3.7, 5.82, [(c - 1.3, c + 1.3, 3.7, 5.0, 1.3)], y=e + .06); street.garland(col, f.P(c - 1.95, y + .66, 8.5), f.P(c + 1.95, y + .66, 8.5), .0, 12, .12); light(col, f.P(c, y + .75, 5.3), 70, .4, (1, .62, .3)); lp = f.M.to_3x3().to_4x4()
    for u, k in ((1.2, 1), (6.2, 1), (10.4, 1), (14.4, 1.1), (21.6, 1.1), (26, 1), (30.8, 1), (35.6, 1)):  # wash lights hidden in the snow
        l = light(col, f.P(u, 5.2, -.1), 290 * k, .15, (1, .76, .47), 'SPOT', lp @ Matrix.Rotation(math.radians(180 - 48), 4, 'X')); l.data.spot_size = 1.75; l.data.spot_blend = 1
    for g in (f, L, Rr): g.done()
PATH = 886.05
def lawn_h(s, d):
    """Snow surface over the courthouse lawn; d is the distance from the street centre."""
    sm = lambda x: max(0., min(1., x)) ** 2 * (3 - 2 * max(0., min(1., x))); n = lambda f, o=0: noise.noise(Vector((s * f, d * f, o))); e = min(s - 837.5, 937.5 - s, d - 13.5); h = .34 + .44 * sm((d - 15) / 19) + .16 * n(.16) + .07 * n(.5, 3) + .025 * n(1.8, 6); h = h * sm(e / .9) - .16 * (1 - sm(e / .4))
    p = abs(s - PATH - .25 * n(.12, 9)); k = sm((p - 1.15) / .55) if d < 37.2 else 1.; w = .02 + .40 * sm((d - 15) / 19) + .012 * n(2.5, 4); h = h * k + w * (1 - k) + .12 * math.exp(-((p - 1.75) / .3) ** 2) * (1 if 13.9 < d < 36 else 0)
    if 867.2 < s < 905.6 and 37.4 < d < 58.6: h = min(h, .35)
    return h
TREES = [(845.8, 21.5, 'c', 1.32, 'multi'), (857.5, 29.5, 'a', 1.20, 'warm'), (875.0, 23.5, 'b', 1.02, 'cool'), (898.4, 24.5, 'c', 1.22, 'warm'), (912.5, 20.0, 'b', 1.20, 'ruby'), (926.0, 28.0, 'a', 1.12, 'multi')]
STR = dict(warm=[(1, .62, .25)], multi=XM, cool=[(.30, .52, 1), (.30, .52, 1), (.85, .9, 1)], ruby=[(1, .05, .03), (1, .62, .25), (1, .62, .25)])
GL = dict(warm=(1, .58, .24), multi=(1, .50, .30), cool=(.30, .5, 1), ruby=(1, .30, .14))
def verts(o): n = len(o.data.vertices); v = np.empty(n * 3, 'f'); o.data.vertices.foreach_get('co', v); return v.reshape(-1, 3)
def littree(col, x, y, z, k, s, style, star=False, gap=.80, step=.27):
    """Spruce branched to the ground (tall fir sunk past its bare trunk, young fir as the skirt), with strings of bulbs following its real outline."""
    sink = dict(a=6.4, b=6.2, c=6.2)[k] * s; a = y * 1.7; t0 = lib('fir_tree_01')[f'fir_tree_01_{k}_LOD1']; t1 = lib('fir_sapling_medium')['fir_sapling_medium_a_LOD1']; k1 = (1.36 * s, 1.36 * s, .80 * s); wide = dict(a=1.22, b=1.1, c=1.0)[k]; put(col, t0, TRS(x, y, z - sink, a, (s * wide, s * wide, s))); put(col, t1, TRS(x, y, z + 2.3 * s, a + 2.7, (1.05 * s, 1.05 * s, .72 * s))); put(col, t1, TRS(x, y, z - .15, a + 1, k1)); v1 = verts(t1) * k1; c1, s1 = math.cos(1), math.sin(1); v1 = np.c_[v1[:, 0] * c1 - v1[:, 1] * s1, v1[:, 0] * s1 + v1[:, 1] * c1, v1[:, 2]]; v2 = verts(t1) * (1.05 * s, 1.05 * s, .72 * s); c1, s1 = math.cos(2.7), math.sin(2.7); v2 = np.c_[v2[:, 0] * c1 - v2[:, 1] * s1, v2[:, 0] * s1 + v2[:, 1] * c1, v2[:, 2] + 2.3 * s]
    v = np.r_[verts(t0) * (s * wide, s * wide, s) - (0, 0, sink), v1, v2]; v = v[v[:, 2] > .1]; s = 1.; top = v[:, 2].max(); nz = 40; zi = np.clip((v[:, 2] / top * nz).astype(int), 0, nz - 1); C = np.array([[(np.percentile(v[zi == i][:, q], 4) + np.percentile(v[zi == i][:, q], 96)) / 2 if (zi == i).any() else 0. for q in (0, 1)] for i in range(nz)]); C[1:-1] = (C[:-2] + 2 * C[1:-1] + C[2:]) / 4; w0 = v[:, :2] - C[zi]; r = np.hypot(w0[:, 0], w0[:, 1]); th = (np.arctan2(w0[:, 1], w0[:, 0]) / (2 * PI) * 20).astype(int) % 20; G = np.zeros((nz, 20)); ca, sa = math.cos(a), math.sin(a)
    for i in range(nz):
        for j in range(20): q = r[(zi == i) & (th == j)]; G[i, j] = np.percentile(q, 93) if len(q) > 4 else (r[zi == i].max() * .6 if (zi == i).any() else .1)
    G = np.minimum(G, (np.sort(G.max(1))[-4] * 1.15 * (1 - np.arange(nz) / nz) ** .55 + .12)[:, None]); G = (G + np.roll(G, 1, 1) + np.roll(G, -1, 1)) / 3; G[1:-1] = (G[:-2] + 2 * G[1:-1] + G[2:]) / 4; rr = random.Random(int(x * 7 + y)); P, t, zz = [], 0., .05 * top
    while zz < top * .985:
        i, j = min(nz - 1, int(zz / top * nz)), int(t / (2 * PI) * 20) % 20; q = max(.05, G[i, j] * (.90 + .1 * rr.random())); dt = step / s / max(q, .22); t += dt; zz += gap / s * dt / (2 * PI) * (1 - .45 * zz / top); ang = t + a; w = zz - .05 - .22 * abs(math.sin(t * 3.5)) * min(1, q) + rr.uniform(-.09, .09); P.append(Vector((x + C[i, 0] * ca - C[i, 1] * sa + math.cos(ang) * q, y + C[i, 0] * sa + C[i, 1] * ca + math.sin(ang) * q, z + w)))
    bulbs(col, P, STR[style], .030); c = GL[style]; rb = float(G[4:12].mean()) * s
    for i, (h, e) in enumerate(((.10, 85), (.24, 65), (.45, 45), (.68, 25))): ang = i * 2.2 + (PI if x > 0 else 0) - .6; q = rb * (1.12 - h) + .55; light(col, Vector((x + math.cos(ang) * q, y + math.sin(ang) * q, z + h * top * s)), e, .5, c, 'POINT')
    if star:
        x, y = x + C[-1, 0] * ca - C[-1, 1] * sa, y + C[-1, 0] * sa + C[-1, 1] * ca; g = Fr(col, Matrix.Translation((x, y, z + top * s + .12)) @ Matrix.Rotation(-PI / 2 if x < 0 else PI / 2, 4, 'Z'), 1.); poly(g, [(.5 + (.34 if i % 2 == 0 else .14) * math.cos(PI / 2 + i * PI / 5), (.34 if i % 2 == 0 else .14) * math.sin(PI / 2 + i * PI / 5)) for i in range(10)], -.05, .05, glow((1, .66, .28), 9), .01); g.done(); light(col, Vector((x + .5, y, z + top * s + .1)), 12, .2, (1, .66, .3), 'POINT')
def lawn(col, z):
    """Snowed-in courthouse lawn, s 838 to 938, with the town's big spruces wrapped in Christmas lights and a shovelled walk."""
    st = .3; S = np.arange(837.4, 937.65, st); D = np.arange(13.3, 60, st); V = [(-d, s, z + lawn_h(s, d)) for d in D for s in S]; n = len(S); Fc = [(j * n + i, j * n + i + 1, j * n + n + i + 1, j * n + n + i) for j in range(len(D) - 1) for i in range(n - 1)]; me = bpy.data.meshes.new('lawn'); me.from_pydata(V, [], [q for q in Fc])
    def f(N):
        c, r, b = scan(N, 'snow_02', 1.2, .8, .03); g = N.n('NewGeometry').outputs['Position']; s = N.n('SeparateXYZ', Vector=g); pk = N.m('MULTIPLY', N.step(N.m('ABSOLUTE', N.m('SUBTRACT', s.outputs[1], PATH)), 1.3, .8), N.step(s.outputs[0], -37.5, -37)); fine = N.n('Bump', Strength=.5, Distance=.012, Height=N.noise(45, 4, .65, g), Normal=b); c2 = scan(N, 'asphalt_snow', 1, .8, .02)[0]
        N.out(principled(N, Base_Color=N.mix(N.m('MULTIPLY', pk, N.step(N.noise(1.6, 5, .6, g), .40, .62)), N.mix(.8, c, (.86, .9, .97, 1)), N.mix(.4, c2, (.55, .6, .7, 1))), Roughness=.58, Normal=fine.outputs[0], Sheen_Weight=.1, Specular_IOR_Level=.4))
    me.materials.append(mat('lawnsnow', f)); me.shade_smooth(); o = bpy.data.objects.new('lawn', me); col.objects.link(o)
    if me.polygons[0].normal.z < 0: me.flip_normals()
    for i, (s, d, k, sc, style) in enumerate(TREES): littree(col, -d, s, z + lawn_h(s, d) - .1, k, sc, style, star=i in (1, 3))
    for q in (-1, 1):  # low lights along the walk, and lit saplings at the door
        for d in range(16, 36, 4): x = PATH + q * 1.75; h = z + lawn_h(x, d); b = Build(col, 'stake'); b.box(-d - .025, -d + .025, x - .025, x + .025, h - .2, h + .42, plain((.03, .03, .03), .5), 0); b.box(-d - .07, -d + .07, x - .07, x + .07, h + .42, h + .60, lit((1, .60, .26), 5), .02); b.finish(); light(col, Vector((-d, x, h + .75)), 5, .08, (1, .6, .28), 'POINT')
        s, d = PATH + q * 4.3, 36.4; t = lib('fir_sapling_medium')['fir_sapling_medium_c_LOD1']; h = z + lawn_h(s, d) - .05; put(col, t, TRS(-d, s, h, q, .52)); rr = random.Random(q); P = []
        for i in range(330): u = rr.random() ** 1.4; a = i * 2.4; r = 1.0 * (1 - u) ** .85 * rr.uniform(.8, 1.0); P.append(Vector((-d + r * math.cos(a), s + r * math.sin(a), h + .3 + 2.65 * u)))
        bulbs(col, P, GOLD, .018); light(col, Vector((-d + 1.1, s, h + 1.2)), 14, .3, (1, .6, .28), 'POINT')
    street.snowify(['fir_tree_01_twig', 'fir_tree_01_bark', 'fir_tree_01_dead_branches', 'fir_sapling_medium_twigs', 'fir_sapling_medium_branches'])
# ---- odd side: no survey exists, so these are restrained versions built on the real footprints ----
def bwin(g, u, z, w, h, fr, cols=1, lintel='stonetrim', lit=None, y=0., blind=.5):
    """Window in brick or stucco with a stone lintel and sill."""
    sash(g, u, z, w, h, fr, y=y, lit=lit, cols=cols, meet=cols < 2, blind=blind)
    if lintel: g.box(u - w / 2 - .14, u + w / 2 + .14, y - .05, y + .035, z + h, z + h + .24, lintel); g.box(u - w / 2 - .1, u + w / 2 + .1, y - .12, y + .09, z - .12, z, lintel); snow_slab(g.col, g.T(u, y + .02, z), w + .1, .15, .07, .06, u + z)
def rows(g, m, u0, u1, z0, z1, us, zs, w, h, fr, cols=1, lintel='stonetrim', extra=(), y=0.):
    g.wall(m, u0, u1, z0, z1, [(u - w / 2, u + w / 2, q, q + h) for q in zs for u in us] + list(extra), y=y); [bwin(g, u, q, w, h, fr, cols, lintel, y=y) for q in zs for u in us]
def b635(col, z):
    """635 Lincoln, Old Town Square: two-storey gabled front beside a courtyard with two octagonal kiosks; shops face the court."""
    f = F(col, 1, 755.1, 770.9, 16.3, z, '635'); w, h, D = f.w, 6.7, 27.; C, W = clap((.30, .36, .30)), paint(CREAM); g = flank(f, True, D); body(f, h, D, 'brown', right=False); Mr = (.17, .035, .03); gr = (.05, .09, .07)
    f.wall('brown', 0, w, 0, 3.55, [(.6, 7.4, 0, 2.95), (8.4, w - .6, 0, 2.95)]); f.wall(C, 0, w, 3.55, h, [(u - .8, u + .8, 4.35, 5.95) for u in (2.4, 6.0, 9.8, 13.4)]); [(sash(f, u, 4.35, 1.6, 1.6, CREAM, cols=2, meet=False), casing(f, u, 4.35, 1.6, 1.6, W, W)) for u in (2.4, 6.0, 9.8, 13.4)]
    pk = [(0, h), (4.6, h), (w / 2, 8.9), (w - 4.6, h), (w, h)]; f.prof(C, pk[1:4], h - .02); f.cope(W, pk, .22, .22, .4); f.outline([(u, zz + .1) for u, zz in pk], y=.27); poly(f, [(w / 2 + .5 * math.cos(i * PI / 12), 7.55 + .5 * math.sin(i * PI / 12)) for i in range(24)], -.02, .05, W); poly(f, [(w / 2 + .4 * math.cos(i * PI / 12), 7.55 + .4 * math.sin(i * PI / 12)) for i in range(24)], .0, .06, lit((.9, .55, .22), .8)); [f.box(u - .1, u + .1, -.05, .06, 3.55, h, W) for u in (.1, w - .1)]
    f.awn(-.05, w + .05, 3.95, .75, 1.55, 'shake', .16, True, .2); f.box(0, w, 1.42, 1.56, 2.84, 3.04, W); [(f.box(u - .09, u + .09, 1.4, 1.58, 0, 2.9, W), f.box(u - .13, u + .13, 1.36, 1.62, 0, .35, W)) for u in (.12, 4.0, w / 2, w - 4.0, w - .12)]
    f.store(.6, 7.4, 2.95, [2.4, -1.7, 2.4], W, 'brown', 'bar', bz=.6, tz=.5, mull=1.2, door=Mr); f.store(8.4, w - .6, 2.95, [2.4, -1.7, 2.4], W, 'brown', 'bakery', bz=.6, tz=.5, mull=1.2, door=gr)
    f.board(4.0, 3.24, 3.9, .42, gr, y=1.66, t=.08); f.text(4.0, 3.24, 'Yampa Sandwich Co.', .3, 'lob', (.95, .88, .7), y=1.68, em=.3); f.board(w - 4.0, 3.24, 3.9, .42, (.03, .03, .03), y=1.66, t=.08); f.text(w - 4.0, 3.24, 'BIG IRON COFFEE CO.', .28, 'west', (.92, .75, .45), y=1.68, em=.3); [f.goose(u, 6.15, 18) for u in (4.2, 11.6)]; f.text(w / 2, 6.62, 'OLD TOWN SQUARE', .42, 'serif', (.9, .8, .58), y=.04, em=.2, ext=.02)
    H = [(1.2, 3.6, .6, 2.7), (5.2, 7.6, .6, 2.7), (10.2, 11.4, 0, 2.4), (12.4, 14.4, .6, 2.7)]; g.wall('brown', .3, D, 0, 3.55, H); rows(g, C, .3, D, 3.55, h, (2.4, 6.4, 10.8, 14.6), (4.35,), 1.2, 1.6, CREAM, 2, None); [casing(g, u, 4.35, 1.2, 1.6, W, W) for u in (2.4, 6.4, 10.8, 14.6)]; [sash(g, (p + q) / 2, c, q - p, d - c, CREAM, cols=2 if c else 1, meet=False, lit=[0, 3, 1, 0][i], blind=0) for i, (p, q, c, d) in enumerate(H)]; g.cope(W, [(0, h), (D, h)], .2, .15); g.box(0, .2, -.05, .06, 3.55, h, W); g.awn(.4, 15, 3.6, .6, 1.2, 'shake', .14, True, .16)
    # shops across the back of the court
    k = F(col, 1, 733.2, 755.1, 30.5, z, '635b'); kw, kh = k.w, 6.2; body(k, kh, 20, 'brown'); X = [(.8, 3.6), (4.6, 7.4), (8.4, 11.6), (12.6, 15.4), (16.4, 21.0)]; k.wall('brown', 0, kw, 0, 3.4, [(p, q, 0, 2.8) for p, q in X]); [k.store(p, q, 2.8, sg, W, 'brown', kd, bz=.6, tz=0, mull=1.3, door=Mr) for (p, q), sg, kd in zip(X, ([1], [-1.6, 1.1], [1], [-1.6, 1.1], [1.4, -1.5, 1.4]), ('clothes', 'gallery', 'clothes', 'candy', 'bar'))]
    rows(k, C, 0, kw, 3.4, kh, (2.2, 6.0, 10, 14, 18.7), (4.0,), 1.3, 1.5, CREAM, 2, None); [casing(k, u, 4.0, 1.3, 1.5, W, W) for u in (2.2, 6.0, 10, 14, 18.7)]; crown(k, W, 0, kw, kh - .1, .5, .35); k.awn(.0, kw, 3.55, .55, 1.3, 'shake', .14, True, .18); k.text(18.7, 3.1 + .7, 'The Barley', .34, 'lob', (1, .72, .3), y=.06, em=1.2); k.done()
    q = F(col, 1, 724.7, 733.2, 27.2, z, '635c'); qw = q.w; qg = flank(q, True, 17); body(q, 6.7, 17, 'brown', right=False); rows(q, 'brown', 0, qw, 0, 6.7, (2.2, 6.3), (.8, 4.1), 1.6, 1.7, CREAM, 2); rows(qg, 'brown', .3, 17, 0, 6.7, (2.5, 6, 9.5, 13), (.8, 4.1), 1.4, 1.7, CREAM, 2); q.cope(W, [(0, 6.7), (qw, 6.7)], .25, .25); qg.cope(W, [(0, 6.7), (17, 6.7)], .25, .25); q.done(); qg.done()
    c0 = F(col, 1, 724.7, 755.1, 16.3, z, '635p'); c0.box(0, c0.w, -14.2, 0, -.3, .02, scanmat('asphalt_snow', (.5, .54, .6), keep=.6), 0); [swag(col, c0.P(a0, -y0, 3.6 if a0 else 5.4), c0.P(b0, -y1, 3.6 if b0 < 30 else 3.4), .5, .3, .03) for a0, y0, b0, y1 in ((0, 3, 6.6, 2.2), (6.6, 2.2, 18.4, 2.2), (18.4, 2.2, 28, 11), (0, 10, 6.6, 2.2), (6.6, 2.2, 14, 14))]
    snow_slab(col, c0.T(12.5, -6.5, .02), 7, 4.5, .5, .25, 6); fx = c0.P(12.5, -6.5, 0); t = lib('fir_sapling_medium')['fir_sapling_medium_a_LOD1']; put(col, t, TRS(fx.x, fx.y, z, 1, .8)); rr = random.Random(3); P = []
    for i in range(700): u = rr.random() ** 1.4; an = i * 2.4; r = 2.0 * (1 - u) ** .85 * rr.uniform(.8, 1); P.append(fx + Vector((r * math.cos(an), r * math.sin(an), .7 + 6.2 * u)))
    bulbs(col, P, XM, .026); light(col, fx + Vector((-2.3, 0, 1.6)), 45, .5, (1, .55, .3), 'POINT'); light(col, fx + Vector((-1.9, 1.5, 4)), 25, .5, (1, .55, .3), 'POINT'); c0.done()
    for s0, nm, tc in ((736.7, 'SNACKS', Mr), (748.5, 'COCOA', gr)):
        C0 = Matrix.Translation((18.1, s0, z)); K = Fr(col, C0, 1.63, 'kiosk'); r = 1.97; base = K.M.copy()
        for i in range(8):
            K.M = K.b.M = base @ Matrix.Rotation(i * PI / 4 + PI / 2, 4, 'Z') @ Matrix.Translation((0, r, 0)); front = i in (0, 1, 7); K.wall(C, 0, 1.63, 0, 2.7, [(.2, 1.43, 1.0, 2.2)], t=.12); K.box(-.06, .06, -.1, .05, 0, 2.7, W); K.box(0, 1.63, -.1, .06, 2.45, 2.7, W); K.b.quad([(K.X(1.43), -.1, 1.0), (K.X(.2), -.1, 1.0), (K.X(.2), -.1, 2.2), (K.X(1.43), -.1, 2.2)], room(0)) if i % 2 == 0 else (K.box(.2, 1.43, -.1, -.05, 1.0, 2.2, W)); K.box(.14, 1.49, -.05, .16, .93, 1.0, W); K.text(.815, 2.575, nm, .19, 'west', (.45, .1, .05), y=.065) if front else 0; bulbs(col, [K.P(.1 + j * .24, .5, 2.72) for j in range(7)], GOLD, .024)
        K.M = K.b.M = base; ring = lambda R0, zz: [(R0 * math.cos((i + .5) * PI / 4), R0 * math.sin((i + .5) * PI / 4), zz) for i in range(8)]; V = ring(2.65, 2.66) + ring(2.65, 2.78) + ring(.12, 4.5); K.b.mesh(V, [(i + k * 8, (i + 1) % 8 + k * 8, (i + 1) % 8 + k * 8 + 8, i + k * 8 + 8) for k in (0, 1) for i in range(8)] + [tuple(range(8))[::-1], tuple(range(16, 24))], Mt('shake')); V = ring(2.7, 2.79) + ring(2.6, 2.98) + ring(.3, 4.56) + ring(.05, 4.68); K.b.mesh(V, [(i + k * 8, (i + 1) % 8 + k * 8, (i + 1) % 8 + k * 8 + 8, i + k * 8 + 8) for k in range(3) for i in range(8)], SNOW(), .06); rod(K, (.815, 0, 4.5), (.815, 0, 5.1), .04, (.5, .36, .12), 6); light(col, base @ Vector((-2.4, 0, 2.5)), 16, .2, (1, .62, .3), 'POINT'); K.done()
    f.done(); g.done()
def b617(col, z):
    """617 Lincoln: two one-storey western false fronts. Winona's bakery-restaurant and Cowboys & Indians."""
    f = F(col, 1, 770.9, 790.1, 16.2, z, '617'); w = f.w; m = 9.6; body(f, 4.3, 21, 'cream'); C, T, W = clap((.62, .55, .40)), paint((.03, .13, .14)), paint(CREAM); lg, dk = scanmat('weathered_plank_siding', (.42, .24, .12), keep=.35), scanmat('dark_wooden_planks', (.26, .13, .06))
    f.wall(C, 0, m, 0, 4.7, [(.6, m - .6, 0, 2.9)]); crown(f, T, 0, m, 4.65, .6, .42); [f.box(u, u + .3, -.05, .09, 0, 4.7, T) for u in (0, m - .3)]; f.store(.6, m - .6, 2.9, [3.0, -1.7, 3.0], T, T, 'bakery', bz=.65, tz=.5, mull=1.5, door=(.36, .05, .03)); f.awn(.45, m - .45, 3.2, .7, 1.15, (.22, .025, .03), .2); f.board(m / 2, 4.0, 4.2, .85, (.03, .12, .13), edge=(.75, .56, .2)); f.text(m / 2, 4.05, "Winona's", .62, 'lob', (1, .86, .55), em=.3); f.text(m / 2, 3.7, 'RESTAURANT & BAKERY', .15, 'serif', (1, .86, .55), em=.2); [f.goose(u, 4.6, 22) for u in (m / 2 - 1.4, m / 2 + 1.4)]
    pk = [(m, 4.5), (m + 1.9, 4.5), (m + 1.9, 5.2), (w - 1.9, 5.2), (w - 1.9, 4.5), (w, 4.5)]; f.wall(lg, m, w, 0, 4.4, [(m + .6, w - .6, 0, 2.9)]); f.wall(lg, m, w, 4.4, 4.5); f.wall(lg, m + 1.9, w - 1.9, 4.5, 5.2); f.cope(dk, pk, .16, .2); batten(f, dk, m + .05, w - .05, 3.35, 4.45, .55); f.store(m + .6, w - .6, 2.9, [2.7, -1.7, 2.7], dk, lg, 'west', bz=.55, tz=.5, mull=1.4, door=(.03, .14, .13))
    f.awn(m + .1, w - .05, 3.55, .5, 1.6, 'shake', .16, True, .2); lp = scanmat('dark_wooden_planks', (.38, .22, .11)); [rod(f, (u, 1.42, 0), (u, 1.42, 2.95), .10, lp, 12) for u in (m + .35, m + 3.3, w - 3.3, w - .35)]; rod(f, (m + .1, 1.42, 2.88), (w - .1, 1.42, 2.88), .10, lp, 12); f.board((m + w) / 2, 4.3, 4.9, .7, (.09, .03, .015), edge=(.55, .36, .14)); f.text((m + w) / 2, 4.3, 'COWBOYS & INDIANS', .42, 'west', (.95, .78, .45), em=.3); street.garland(col, f.P(m + .3, 1.50, 2.72), f.P(w - .3, 1.50, 2.72), .0, 14, .085); f.outline([(u, zz + .2) for u, zz in pk], y=.24); f.done()
def b601(col, z):
    """601 Lincoln, Alpenglow building: modern three-storey brick on the 6th Street corner, stucco top floor, steel canopies. Rocket Fizz on the corner."""
    f = F(col, 1, 790.1, 816.6, 16.1, z, '601'); w, h, D = f.w, 10.4, 39.6; g = flank(f, False, D); body(f, h, D, 'red2', left=False); St = scanmat('white_stucco', (.50, .40, .28), bump=.6, dist=.006, keep=.12); blk, N = (.035, .035, .04), 5; p = (w - .7) / N; cs = [.35 + p * (i + .5) for i in range(N)]
    def side(q, a, c0, pp, shops):
        q.wall('red2', a[0], a[1], 0, 3.75, [(c - pp / 2 + .45, c + pp / 2 - .45, 0, 3.05) for c in shops]); us = [c + v * pp * .2 for c in c0 for v in (-1, 1)]; rows(q, 'red2', a[0], a[1], 3.75, 7.15, us, (4.6,), 1.15, 1.75, blk, 1); rows(q, St, a[0], a[1], 7.15, 9.9, us, (7.75,), 1.15, 1.6, blk, 1, None); [q.box(u - .68, u + .68, -.12, .07, 7.63, 7.75, 'stonetrim') for u in us]
        for i in range(len(c0) + 1): u = c0[0] - pp / 2 + i * pp; q.box(max(a[0] if q is g else 0, u - .45), min(a[1], u + .45), -.2, .14, 0, 7.15, 'red2', 0); q.box(max(0, u - .5), min(q.w, u + .5), -.2, .19, 7.15, 7.32, 'stonetrim'); q.box(max(0, u - .5), min(q.w, u + .5), -.2, .19, 0, .5, 'stonetrim'); q.box(max(0, u - .25), min(q.w, u + .25), -.2, .08, 7.32, 9.9, St, 0)
        q.box(0, q.w, -.05, .10, 3.72, 3.95, 'stonetrim'); q.box(0, q.w, -.05, .10, 7.05, 7.2, 'stonetrim'); snow_slab(col, q.T(q.w / 2, .0, 7.2), q.w - .3, .1, .06, .1, 4); crown(q, (.12, .10, .085), 0, q.w, 9.85, .7, .62)
    side(f, (0, w), cs, p, cs); dp = (D - .7) / 7; gs = [.35 + dp * (i + .5) for i in range(7)]; side(g, (0, D - .3), gs, dp, gs[5:]); K = ('candy', 'ski', 'clothes', 'candy', 'gallery')
    for i, c in enumerate(cs): a, b = c - p / 2 + .45, c + p / 2 - .45; f.store(a, b, 3.05, [[1.6, -1.6, 1.2], [1.5, 1.5, -1.6], [-1.6, 3], [1.4, -1.6, 1.4], [3, -1.6]][i], blk, 'stonetrim', K[i], bz=.45, tz=.55, mull=1.4, door=(.05, .05, .055)); f.box(a - .1, b + .1, 0, 1.25, 3.12, 3.24, blk); snow_slab(col, f.T(c, .62, 3.24), b - a + .1, 1.2, .16, .08, i); [rod(f, (u, .05, 3.72), (u, 1.15, 3.24), .015, blk, 5) for u in (a + .2, b - .2)]; bulbs(col, [f.P(a + (b - a) * j / 14, 1.27, 3.10) for j in range(15)], GOLD, .022)
    for i in (5, 6): c = gs[i]; g.store(c - dp / 2 + .45, c + dp / 2 - .45, 3.05, [1], blk, 'stonetrim', 'candy', bz=.45, tz=.55, mull=1.5)
    for c, t, fo, sz, bc, tc in ((cs[0], 'ROCKET FIZZ', 'fat', .42, (.55, .03, .03), (1, .9, .6)), (cs[1], 'Mountain & Company', 'serif', .34, (.03, .07, .10), (.9, .88, .8)), (cs[2], 'TWISTED TRAILS RUNNING CO.', 'sans', .36, (.05, .10, .05), (.95, .92, .8)), (cs[3], 'STEAMBOAT ROCKS & MORE', 'west', .24, (.13, .06, .03), (.95, .8, .5)), (cs[4], 'JOURNEY RIDES', 'sans', .42, (.03, .03, .035), (.95, .6, .2))): f.board(c, 3.52, p - 1.2, .5, bc, y=.16, t=.12); f.text(c, 3.52, t, sz, fo, tc, y=.17, em=.5)
    g.board(gs[6], 3.52, dp - 1.2, .5, (.55, .03, .03), y=.16, t=.12); g.text(gs[6], 3.52, 'SODA POP & CANDY', .3, 'fat', (1, .9, .6), y=.17, em=.5); [street.wreath(col, f.M @ TRS(f.X(.35 + p * i), .2, 5.6, PI), .42) for i in range(1, N)]; f.done(); g.done()
def b555(col, z):
    """555 Lincoln: one-storey brick bank set back behind its forecourt, low hipped shake roof, blue fascia sign."""
    f = F(col, 1, 841.2, 864, 24.2, z, '555'); w, h, D = f.w, 3.7, 31.; L, Rr = flank(f, False, D), flank(f, True, D); fr = (.07, .06, .05); f.box(.3, w - .3, -D, -D + .25, 0, h, 'tan', 0)
    def side(q, a, c, us, ww): rows(q, 'tan', a, c, 0, h, us, (.7,), ww, 2.3, fr, 3, None); [q.box(u - ww / 2 - .1, u + ww / 2 + .1, -.13, .1, .58, .7, 'stonetrim') for u in us]; [q.box(p - .3, p + .3, -.1, .16, 0, h, 'sandsm', .015) for p in [max(.3, us[0] - ww / 2 - .6)] + [(m + n) / 2 for m, n in zip(us, us[1:])] + [min(q.w - .3, us[-1] + ww / 2 + .6)]]
    f.wall('tan', 0, w, 0, h, [(u - 1.5, u + 1.5, .7, 3.0) for u in (2.7, 6.9, 15.9, 20.1)] + [(9.3, 13.5, 0, 3.0)]); [(sash(f, u, .7, 3.0, 2.3, fr, cols=3, meet=False, lit=[0, 1, 1, 0][i], blind=0), f.box(u - 1.6, u + 1.6, -.13, .1, .58, .7, 'stonetrim')) for i, u in enumerate((2.7, 6.9, 15.9, 20.1))]; f.store(9.3, 13.5, 3.0, [1.2, -1.8, 1.2], fr, 'stonetrim', 'gallery', bz=.4, tz=.5, door=fr, rec=.9); [f.box(u - .32, u + .32, -.1, .16, 0, h, 'sandsm', .015) for u in (.32, 4.8, 8.9, 13.9, 18.0, w - .32)]
    side(L, .0, D - .3, [4, 9, 14, 19, 24], 2.2); side(Rr, .3, D, [6, 11, 16, 21, 26], 2.2); o = 1.35; X0, X1, Y0, Y1 = -w / 2 - o, w / 2 + o, -D - o, o; rz, e = 6.9, 3.72; ry0, ry1 = Y0 + 9.5, Y1 - 9.5; sh = Mt('shake'); f.b.box(X0 + .06, X1 - .06, Y0 + .06, Y1 - .06, e - .06, e, plain((.45, .33, .22), .7), 0); f.b.box(X0, X1, Y1 - .05, Y1, e - .06, e + .42, paint((.09, .07, .055)), 0); f.b.box(X0, X1, Y0, Y0 + .05, e - .06, e + .42, paint((.09, .07, .055)), 0); [f.b.box(a, a + .05, Y0, Y1, e - .06, e + .42, paint((.09, .07, .055)), 0) for a in (X0, X1 - .05)]
    for dz, k, mm in ((0, 0, sh), (.26, .16, SNOW())):
        V = [(X0 + k, Y0 + k, e + .42 + dz * .4), (X1 - k, Y0 + k, e + .42 + dz * .4), (X1 - k, Y1 - k, e + .42 + dz * .4), (X0 + k, Y1 - k, e + .42 + dz * .4), (0, ry0, rz + dz), (0, ry1, rz + dz)]; f.b.mesh(V, [(2, 3, 5), (3, 0, 4, 5), (0, 1, 4), (1, 2, 5, 4)], mm)
    for q, L0 in ((f, w), (L, D), (Rr, D)): snow_slab(col, q.T(L0 / 2, o - .55, e + .42) @ Matrix.Rotation(math.atan2(3, 9.5), 4, 'X') if 0 else q.T(L0 / 2, o - .28, e + .46), L0 + 2 * o - .1, .5, .24, .09, 8); n = int((L0 + 2 * o) / .4); bulbs(col, [q.P(-o + (L0 + 2 * o) * i / n, o + .04, e + .3) for i in range(n + 1)], GOLD, .024); icicles(col, q.P(-o, o, e), q.P(L0 + o, o, e), 2, .4)
    G = 11.4; f.box(G - 2.6, G + 2.6, o - .3, o + .12, e - .25, e + .95, plain((.004, .10, .36), .35, coat=.4), .02); f.text(G, e + .35, 'BMO', .95, 'sans', (.95, .95, .95), y=o + .13, em=.9); snow_slab(col, f.T(G, o - .1, e + .95), 5.2, .42, .2, .07, 3); [light(col, f.P(u, .8, 3.5), 30, .5, (1, .76, .46)) for u in (5, G, 18)]
    b = F(col, 1, 841, 864.5, 15.6, z, '555s'); [(b.box(a, c, -.45, 0, 0, .6, 'sandsm', .02), snow_slab(col, b.T((a + c) / 2, -.22, .6), c - a, .5, .2, .08, a)) for a, c in ((0, 7.4), (16, 23.5))]; b.box(3.0, 4.9, -.4, -.05, .6, 2.1, 'sandsm', .02); b.box(3.12, 4.78, -.06, .02, .95, 1.9, plain((.004, .10, .36), .35, coat=.4)); b.text(3.95, 1.43, 'BMO', .62, 'sans', (.95, .95, .95), y=.025, em=.7); snow_slab(col, b.T(3.95, -.22, 2.1), 1.9, .4, .16, .06, 2); b.done()
    [q.done() for q in (f, L, Rr)]
def b521(col, z):
    """521-525 Lincoln: one-storey stucco pair. Mambo Italiano with arched openings, Kali's Boutique beside it."""
    f = F(col, 1, 879.5, 894.9, 15.3, z, '521'); w, m, h = f.w, 9.2, 4.55; body(f, h, 12.7, 'cream'); body(f, 4.0, 22, 'cream', u0=0, u1=7.6, y0=-12.7); ST = scanmat('white_stucco', (.60, .36, .20), bump=.8, dist=.008, keep=.15); gr, br = (.03, .10, .05), scanmat('dark_wooden_planks', (.24, .11, .05)); A = [(.7, 3.0), (3.6, 5.6), (6.2, 8.5)]
    f.wall(ST, 0, m, 0, h, [(a, b, 0 if i == 1 else .75, 2.95, .55) for i, (a, b) in enumerate(A)]); [f.ring('stonetrim', a, b, 2.4, .55, .26, .06, 9) for a, b in A]; f.store(3.6, 5.6, 2.95, [-2], br, br, rec=.7, tz=0, door=(.10, .20, .08)); [(f.store(a, b, 2.95, [1], br, br, 'bar', bz=.75, tz=.55, mull=1.2), f.box(a - .1, b + .1, -.1, .12, .62, .75, 'stonetrim')) for a, b in (A[0], A[2])]
    pk = [(0, h), (1.2, h), (2.4, h + .75), (m - 2.4, h + .75), (m - 1.2, h), (m, h)]; f.prof(ST, pk[1:5], h - .02); f.cope('stonetrim', pk, .15, .14); f.text(m / 2, 3.95, 'Mambo Italiano', .74, 'lob', (.98, .90, .70), y=.10, em=.7, ext=.03); [f.goose(u, 4.75, 22) for u in (2.7, 6.5)]; [bulbs(col, [f.P(u, .16, 2.2)], [(1, .62, .28)], .07) for u in (.35, 3.3, 5.9, 8.85)]; street.garland(col, f.P(.2, .12, 3.3), f.P(m - .2, .12, 3.3), .0, 12, .11)
    C = clap((.30, .40, .46)); W = paint(CREAM); f.wall(C, m, w, 0, 4.3, [(m + .5, w - .5, 0, 2.75)]); crown(f, W, m, w, 4.2, .5, .36); [f.box(u, u + .2, -.05, .06, 0, 4.2, W) for u in (m, w - .2)]; f.store(m + .5, w - .5, 2.75, [2.3, -1.6, 1.2], W, W, 'clothes', bz=.6, tz=.45, mull=1.2, door=(.25, .05, .08)); f.awn(m + .4, w - .4, 3.05, .55, 1.0, (.05, .06, .10), .18); f.board((m + w) / 2, 3.68, 3.4, .6, (.05, .06, .10), edge=(.7, .6, .4)); f.text((m + w) / 2, 3.68, "Kali's Boutique", .38, 'script', (.95, .88, .72), em=.35); f.done()
def b501(col, z):
    """501-509 Lincoln: three-storey brick office block on the 5th Street corner, stone base and bands, stepped lower wing."""
    RB = scanmat('factory_brick', (.40, .19, .12), bump=.8, dist=.01, keep=.45); f = F(col, 1, 912.0, 932.1, 15.9, z, '501'); w, h, D = f.w, 10.2, 36.5; g = flank(f, False, D); body(f, h, D, RB, left=False); blk = (.05, .06, .055); N = 4; p = (w - .8) / N; cs = [.4 + p * (i + .5) for i in range(N)]; dp = (D - .8) / 7; gs = [.4 + dp * (i + .5) for i in range(7)]
    for q, a, U, pp, sh in ((f, (0, w), cs, p, cs), (g, (0, D - .3), gs, dp, gs[4:])):
        q.wall('sandsm', a[0], a[1], 0, 3.6, [(c - pp / 2 + .5, c + pp / 2 - .5, 0, 2.95) for c in sh]); us = [c + v * pp * .2 for c in U for v in (-1, 1)]; rows(q, RB, a[0], a[1], 3.6, 6.9, us, (4.4,), 1.1, 1.8, blk, 1); rows(q, RB, a[0], a[1], 6.9, h, us, (7.45,), 1.1, 1.7, blk, 1); q.box(0, q.w, -.1, .13, 3.5, 3.78, 'stonetrim'); q.box(0, q.w, -.05, .07, 6.78, 6.98, 'stonetrim'); snow_slab(col, q.T(q.w / 2, .03, 3.78), q.w - .1, .13, .07, .1, 4); [q.box(max(0, U[0] - pp / 2 + i * pp - .28), min(a[1], U[0] - pp / 2 + i * pp + .28), -.1, .08, 3.78, h - .1, RB, 0) for i in range(len(U) + 1)]; q.dent(RB, 0, a[1], h - .35, h - .1, out=.12, step=.4); q.cornice(paint((.30, .27, .21)), 0, q.w, h - .1, .95); n = int(q.w / .35); bulbs(col, [q.P(q.w * (i + .5) / n, .34, h + .29) for i in range(n)], GOLD, .024)
    segs = ([1.5, 1.5, -1.6], [1], [1.4, -1.7, 1.4], [1])
    for i, c in enumerate(cs): f.store(c - p / 2 + .5, c + p / 2 - .5, 2.95, segs[i], blk, 'stonetrim', ('gallery', 'gallery', 'gallery', 'gallery')[i], bz=.55, tz=.5, mull=1.3, door=(.16, .05, .03))
    for c in gs[4:]: g.store(c - dp / 2 + .5, c + dp / 2 - .5, 2.95, [1], blk, 'stonetrim', 'gallery', bz=.55, tz=.5, mull=1.4)
    for c, t in zip(cs, ('TITLE COMPANY', 'STEAMBOAT HAUS', 'THE GROUP REAL ESTATE', 'COLORADO GROUP REALTY')): f.board(c, 3.22, 3.5, .36, (.05, .06, .055), y=.07, edge=(.5, .4, .2)); f.text(c, 3.22, t, .23, 'serif', (.95, .84, .6), y=.08, em=.4)
    g.text(gs[6], 3.24, '501 LINCOLN', .30, 'serif', (.07, .05, .035), y=.03, ext=.02); [street.wreath(col, f.M @ TRS(f.X(.4 + p * i), .14, 5.4, PI), .42) for i in range(1, N)]
    for s0, s1, d, D2, hh in ((906.1, 912.0, 21.3, 18, 6.9), (901.0, 906.1, 26.3, 13, 6.9)):
        k = F(col, 1, s0, s1, d, z, f'501{int(s0)}'); kg = flank(k, True, D2); body(k, hh, D2, RB, left=False, right=False); us = (k.w * .27, k.w * .73); rows(k, RB, 0, k.w, 0, hh, us, (.8, 4.2), 1.15, 1.8, blk); rows(kg, RB, .3, D2, 0, hh, (3, 6, 9), (.8, 4.2), 1.15, 1.8, blk); [(q.box(0, q.w, -.05, .08, 3.5, 3.72, 'stonetrim'), q.cope('stonetrim', [(0, hh), (q.w, hh)], .2, .14)) for q in (k, kg)]; k.done(); kg.done()
    f.done(); g.done()
BUILDINGS = {'644': b644, '628': b628, '624': b624, '612': b612, '600': b600, '522': b522, 'lawn': lawn, '635': b635, '617': b617, '601': b601, '555': b555, '521': b521, '501': b501}
