"""800 block of Lincoln Avenue, even (north-east) side: 842 Squire Building, 830 F.M. Light & Sons, 828 Allen's,
824 Moose Mountain Trading, 822 Lucchese, 818 Besame, 810 Furlong Building, 802 bank building."""
import facade
from facade import *
from mathutils import noise as NZ
BRN, BRONZE, DARK, CREAM = (.13, .055, .03), (.10, .095, .085), (.03, .028, .028), (.74, .70, .60)
WW = [(1, .74, .42)]                                     # warm white roofline bulbs
RD = random.Random(8)
MATS.update(l8rock=lambda: mat('l8rockface', rockface), l8gblock=lambda: mat('l8gblock', lambda N: N.out(principled(N, Base_Color=(.5, .55, .55, 1), Roughness=.2, Emission_Color=(1, .7, .42, 1), Emission_Strength=.35))),
            l8orange=lambda: bond('orange', (.47, .145, .055), (.65, .25, .105), (.36, .15, .085)), l8red=lambda: bond('red', (.40, .115, .052), (.55, .19, .09), (.25, .115, .08)), l8paintred=lambda: bond('paint', (.42, .095, .055), (.50, .13, .08), (.52, .23, .17), .35), l8buff=lambda: bond('buff', (.60, .47, .30), (.78, .64, .44), (.30, .235, .165)), l8mixed=lambda: bond('mixed', (.15, .055, .035), (.55, .21, .12), (.46, .37, .29)), l8amber=lambda: bond('amber', (.27, .125, .05), (.66, .42, .18), (.36, .27, .17)),
            l8rubble=lambda: scanmat('stone_wall', (.50, .44, .36), scale=1.3, bump=1., dist=.05, keep=.45), l8stripe=lambda: mat('l8stripe', stripe_), l8flemish=lambda: mat('l8flemish', flemish_), l8fir=lambda: timber('v'), l8firh=lambda: timber('h'), l8shingle=lambda: scanmat('roof_slates_02', (.30, .25, .20), scale=.7, bump=1., dist=.015, keep=.3))
def timber(way):
    """Oiled honey-coloured fir with drawn-out grain, each stick its own tone. way: v upright, h lying along the street."""
    def f(N):
        g = N.n('NewGeometry'); p = N.n('SeparateXYZ', Vector=g.outputs['Position']); rnd = g.outputs['Random Per Island']; k = (.9, 24.) if way == 'v' else (24., .9); along = N.m('ADD', N.m('MULTIPLY', rnd, 37.), N.m('MULTIPLY', p.outputs[2], k[0])); q = N.n('CombineXYZ', X=N.m('MULTIPLY', p.outputs[0], 9.), Y=N.m('MULTIPLY', p.outputs[1], k[1]), Z=along).outputs[0]
        a, b = N.noise(2.4, 5, .62, q), N.noise(11, 3, .6, q); t = N.m('ADD', N.m('MULTIPLY', a, .75), N.m('MULTIPLY', b, .25)); c = N.mix(N.step(t, .28, .70), (.25, .105, .036, 1), (.56, .27, .085, 1)); v = N.m('MULTIPLY', N.n('MapRange', i0=rnd, i1=0, i2=1, i3=.72, i4=1.12).outputs[0], N.n('MapRange', i0=N.noise(1.1, 4, .6, g.outputs['Position']), i1=.3, i2=.7, i3=.8, i4=1.1).outputs[0])
        N.out(principled(N, Base_Color=N.mix(1., c, N.n('CombineColor', i0=v, i1=v, i2=v).outputs[0], 'MULTIPLY'), Roughness=.5, Coat_Weight=.12, Normal=N.n('Bump', Strength=.5, Distance=.004, Height=t).outputs[0]))
    return mat('l8timber' + way, f)
def rockface(N):
    """Pitched sandstone: every block its own tone, dark in the hollows, pitted."""
    g = N.n('NewGeometry'); P = g.outputs['Position']; c, r, n = scan(N, 'white_stucco', .7, .6, .012); big = N.n('Bump', Strength=.9, Distance=.035, Height=N.noise(9, 6, .66, P), Normal=n); v = N.m('MULTIPLY', N.n('MapRange', i0=g.outputs['Random Per Island'], i1=0, i2=1, i3=.70, i4=1.12).outputs[0], N.n('MapRange', i0=N.noise(6, 6, .68, P), i1=.32, i2=.68, i3=.62, i4=1.16).outputs[0])
    N.out(principled(N, Base_Color=N.mix(1., N.mix(N.noise(1.9, 3, .6, P), (.60, .47, .31, 1), (.52, .45, .36, 1)), N.n('CombineColor', i0=v, i1=v, i2=v).outputs[0], 'MULTIPLY'), Roughness=.88, Normal=big.outputs[0]))
def bond(key, c0, c1, mortar, var=1.):
    """Running-bond brick at true size, every brick with its own firing colour, soot and chipped edges."""
    def f(N):
        g = N.n('NewGeometry').outputs['Position']; p = N.n('SeparateXYZ', Vector=g); wob = N.m('MULTIPLY', N.m('SUBTRACT', N.noise(24, 2, .5, g), .5), .009); r = N.m('DIVIDE', N.m('ADD', p.outputs[2], wob), .0745); row = N.m('FLOOR', r); q = N.m('ADD', N.m('DIVIDE', N.m('ADD', N.m('ADD', p.outputs[0], p.outputs[1]), wob), .215), N.m('MULTIPLY', N.m('FLOORED_MODULO', row, 2), .5)); fx, fz = N.m('FRACT', q), N.m('FRACT', r)
        e = N.m('MINIMUM', N.m('MULTIPLY', N.m('MINIMUM', fx, N.m('SUBTRACT', 1, fx)), 2.88), N.m('MINIMUM', fz, N.m('SUBTRACT', 1, fz))); br = N.step(e, .05, .12); idv = N.n('CombineXYZ', i0=N.m('FLOOR', q), i1=row); wn = N.n('TexWhiteNoise', {'noise_dimensions': '2D'}, Vector=idv).outputs[0]
        t = N.m('ADD', N.m('MULTIPLY', wn, .75 * var), N.m('MULTIPLY', N.noise(1.7, 4, .6, g), .45)); c = N.mix(t, (*c0, 1), (*c1, 1)); c = N.mix(N.m('MULTIPLY', N.step(N.noise(38, 5, .7, g), .56, .75), .35), c, tuple(v * .45 for v in c0) + (1,)); dirt = N.n('MapRange', i0=N.noise(.75, 6, .65, g), i1=.32, i2=.68, i3=.72, i4=1.08).outputs[0]
        c = N.mix(1., N.mix(br, (*mortar, 1), c), N.n('CombineColor', i0=dirt, i1=dirt, i2=dirt).outputs[0], 'MULTIPLY'); h = N.m('ADD', N.m('ADD', N.m('MULTIPLY', br, .8), N.m('MULTIPLY', wn, .25)), N.m('MULTIPLY', N.noise(70, 4, .65, g), .35)); N.out(principled(N, Base_Color=c, Roughness=.85, Normal=N.n('Bump', Strength=.9, Distance=.009, Height=h).outputs[0]))
    return mat('l8bond' + key, f)
def stripe_(N):
    """Cream and brown striped curtain behind the transoms of the corner drug store, lit from the shop."""
    p = N.n('SeparateXYZ', Vector=N.n('NewGeometry').outputs['Position']); q = N.m('ADD', p.outputs[0], p.outputs[1]); c = N.mix(N.step(N.m('FRACT', N.m('DIVIDE', q, .105)), .5, .56), (.82, .70, .55, 1), (.22, .07, .05, 1)); N.out(principled(N, Base_Color=c, Roughness=.9, Emission_Color=c, Emission_Strength=.35, Normal=N.n('Bump', Strength=.7, Distance=.03, Height=N.m('SINE', N.m('MULTIPLY', q, 59.8))).outputs[0]))
def flemish_(N):
    """Blond brick with dark headers staggered row by row."""
    g = N.n('NewGeometry').outputs['Position']; p = N.n('SeparateXYZ', Vector=g); q = N.m('DIVIDE', N.m('ADD', p.outputs[0], p.outputs[1]), .42); r = N.m('DIVIDE', p.outputs[2], .098); row = N.m('FLOOR', r); fz = N.m('FRACT', r); fx = N.m('FRACT', N.m('ADD', q, N.m('MULTIPLY', row, .5)))
    hd = N.m('LESS_THAN', fx, .31); jt = N.m('MAXIMUM', N.m('LESS_THAN', fz, .1), N.m('MAXIMUM', N.m('LESS_THAN', fx, .025), N.m('LESS_THAN', N.m('ABSOLUTE', N.m('SUBTRACT', fx, .31)), .013))); cell = N.n('TexWhiteNoise', {'noise_dimensions': '2D'}, Vector=N.n('CombineXYZ', i0=N.m('ADD', N.m('FLOOR', N.m('ADD', q, N.m('MULTIPLY', row, .5))), N.m('MULTIPLY', hd, .37)), i1=row)).outputs[0]
    c = N.mix(hd, N.mix(cell, (.56, .39, .18, 1), (.76, .58, .32, 1)), N.mix(cell, (.22, .125, .07, 1), (.46, .30, .17, 1))); c = N.mix(jt, c, (.36, .28, .19, 1)); c = N.mix(.35, c, N.mix(N.noise(9, 5, .6, g), (.35, .3, .24, 1), (1, .95, .85, 1)), 'MULTIPLY'); h = N.m('ADD', N.m('MULTIPLY', jt, -1), N.m('MULTIPLY', N.noise(60, 3, .6, g), .3)); N.out(principled(N, Base_Color=c, Roughness=.85, Normal=N.n('Bump', Strength=.8, Distance=.01, Height=h).outputs[0]))
def warm(k=1., c=(1, .56, .26), key='lamp'):
    """Lamplit blind or back wall: soft uneven warm glow, darker towards the floor."""
    def f(N): g = N.n('NewGeometry').outputs['Position']; z = N.m('FRACT', N.m('DIVIDE', N.n('SeparateXYZ', Vector=g).outputs[2], .055)); e = N.m('MULTIPLY', N.n('MapRange', i0=N.noise(.9, 3, .6, g), i1=.3, i2=.7, i3=.35, i4=1.15).outputs[0], N.n('MapRange', i0=z, i1=0, i2=.4, i3=.55, i4=1).outputs[0] if key == 'blind' else 1.); N.out(N.n('Emission', Color=(*c, 1), Strength=N.m('MULTIPLY', e, k)))
    m = mat(f'l8warm{key}{k}{c}', f); m.cycles.emission_sampling = 'NONE'; return m

class F(F):
    """F whose clothing, western and candy shops are stocked with real-looking goods instead of the kit's plain blocks."""
    def store(s, *a, **k):
        keep = facade.interior
        if keep is not interior: return super().store(*a, **k)      # the caller has already swapped the room
        facade.interior = stock
        try: return super().store(*a, **k)
        finally: facade.interior = keep
KNIT = [(.05, .065, .11), (.075, .08, .085), (.24, .035, .035), (.05, .10, .07), (.52, .45, .34), (.32, .20, .10), (.12, .17, .24), (.38, .33, .27), (.30, .13, .05)]
def loft(b, P, m, n=14, caps=(1, 1)):
    """Skin over elliptical rings (x, y, z, half width, half depth), top to bottom."""
    V = [(x + math.cos(a * 2 * PI / n) * p, y + math.sin(a * 2 * PI / n) * q, z) for x, y, z, p, q in P for a in range(n)]; k = len(P); b.mesh(V, [(i * n + (a + 1) % n, i * n + a, i * n + n + a, i * n + n + (a + 1) % n) for i in range(k - 1) for a in range(n)] + ([tuple(range(n))] if caps[0] else []) + ([tuple(range(k * n - 1, k * n - n - 1, -1))] if caps[1] else []), m, .0012)
def limb(b, P, m, n=10):
    """Tube through (x, y, z, r) points with rounded ends."""
    Q = [Vector(p[:3]) for p in P]; V = []
    for i, p in enumerate(P):
        d = (Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]).normalized(); e = d.cross(Vector((0, 1, 0)) if abs(d.y) < .8 else Vector((1, 0, 0))).normalized(); g = d.cross(e); V += [Q[i] + (e * math.cos(a * 2 * PI / n) + g * math.sin(a * 2 * PI / n)) * p[3] for a in range(n)]
    k = len(P); b.mesh(V, [(i * n + a, i * n + (a + 1) % n, i * n + n + (a + 1) % n, i * n + n + a) for i in range(k - 1) for a in range(n)] + [tuple(range(n))[::-1], tuple(range(k * n - n, k * n))], m, .0012)
def cloth(c): return scanmat('knitted_fleece', c, keep=.08, bump=.7)
def hat(b, x, y, z, c):
    m = scanmat('poly_wool_herringbone', c, keep=.05, bump=.1); n = 20; V = []
    for r, h, k in ((.0, .105, 0), (.045, .108, 0), (.078, .125, .4), (.088, .10, .2), (.096, .02, 0), (.10, .004, 0), (.155, .0, .5), (.195, .014, 1), (.198, .006, 1), (.10, -.004, 0)): V += [(x + r * (.92 if r < .15 else 1.) * math.cos(a * 2 * PI / n), y + r * 1.2 * math.sin(a * 2 * PI / n), z + h + .045 * k * math.cos(a * 2 * PI / n) ** 2 * (1 if r > .15 else .3)) for a in range(n)]
    b.mesh(V, [(i * n + a, i * n + n + a, i * n + n + (a + 1) % n, i * n + (a + 1) % n) for i in range(9) for a in range(n)], m, .0012); limb(b, [(x + .1 * math.cos(t * PI / 8), y + .117 * math.sin(t * PI / 8), z + .016, .006) for t in range(17)], plain((.05, .025, .015), .5), 6)
def boot(b, x, y, z, c):
    m = plain(c, .32, coat=.35); loft(b, [(x, y - .01, z + .36, .062, .075), (x, y, z + .27, .058, .068), (x, y, z + .16, .045, .055), (x, y + .01, z + .10, .043, .062), (x, y + .02, z + .05, .042, .07)], m, 12); limb(b, [(x, y - .055, z + .045, .03), (x, y + .03, z + .055, .043), (x, y + .11, z + .045, .04), (x, y + .18, z + .032, .028), (x, y + .215, z + .026, .012)], m); b.box(x - .03, x + .03, y - .075, y - .02, z, z + .04, plain((.03, .02, .015), .6), .004); b.box(x - .036, x + .036, y + .02, y + .19, z, z + .012, plain((.03, .02, .015), .6), .004)
def dummy(b, x, y, z, k=1., west=False):
    """Headless shop mannequin in winter clothes, about 1.5 m to the neck."""
    P = lambda *p: tuple((x + q[0] * k, y + q[1] * k, z + q[2] * k) + tuple(v * k for v in q[3:]) for q in p); c = R.choice(KNIT); puff = not west and R.random() < .55; j = plain(c, .42, coat=.25) if puff else cloth(c); tr = cloth(R.choice([(.045, .06, .10), (.03, .032, .036), (.10, .13, .19), (.17, .13, .09)])); sk = plain((.62, .52, .42), .5); tw = R.uniform(-.05, .05)
    T = [(1.40, .062, .062), (1.375, .085, .078), (1.345, .15, .092), (1.31, .192, .10), (1.25, .20, .118), (1.14, .19, .128), (1.02, .172, .12), (.92, .168, .118), (.82, .182, .125), (.72, .19, .13), (.70, .182, .122)]
    if puff: T = T[:4] + [(1.29 - i * .59 / 28, .196 - .012 * math.sin(i / 28 * PI) - .011 * (i % 4 == 0), .124 - .011 * (i % 4 == 0)) for i in range(29)]
    loft(b, P(*[(0, 0, h, p, q) for h, p, q in T]), j); loft(b, P((0, 0, 1.47 if west else 1.52, .045, .048), (0, 0, 1.36, .052, .055)), sk)
    for g in (-1, 1): arm = [(g * .175, 0, 1.305, .05), (g * .205, 0, 1.27, .062), (g * .235, -.005, 1.16, .06), (g * .255, .0, 1.04, .054), (g * .262, .035 + tw, .93, .048), (g * .25, .075 + tw, .82, .043)]; limb(b, P(*arm), j); limb(b, P((g * .249, .08 + tw, .82, .03), (g * .244, .10 + tw, .75, .032), (g * .238, .115 + tw, .69, .018)), sk); loft(b, P((g * .085, 0, .76, .098, .11), (g * .09, 0, .6, .085, .096), (g * .095, .004, .44, .068, .078), (g * .1, -.004, .24, .062, .07), (g * .1, 0, .07, .064, .072)), tr, 12); boot(b, x + g * .1 * k, y + .01, z, R.choice([(.14, .06, .025), (.04, .03, .025)]))
    if R.random() < .6 or west: s = cloth(R.choice([(.36, .04, .04), (.6, .53, .42), (.10, .16, .28), (.40, .27, .09)])); limb(b, P(*[(math.cos(t * PI / 7) * .083, math.sin(t * PI / 7) * .08 + .004, 1.40 + .012 * math.sin(t), .03) for t in range(15)]), s); loft(b, P((.03, .092, 1.39, .035, .014), (.035, .128, 1.24, .04, .013), (.04, .142, 1.08, .045, .012)), s, 10)
    else: b.box(*sorted((x - .006 * k, x + .006 * k)), y + .06, y + .136 * k, z + .74 * k, z + 1.3 * k, plain((.3, .3, .3), .3, .8), .002)
    if west: loft(b, P((0, .012, 1.70, .02, .025), (0, .012, 1.688, .055, .07), (0, .012, 1.635, .078, .10), (0, .014, 1.575, .077, .102), (0, .02, 1.505, .064, .087), (0, .026, 1.45, .038, .055), (0, .022, 1.435, .015, .02)), sk, 14); hat(b, x, y + .012 * k, z + 1.60 * k, R.choice([(.30, .19, .10), (.06, .045, .035), (.55, .45, .32), (.17, .09, .045)]))
def candy(i):
    B = [((.62, .03, .04), (.80, .72, .62)), ((.75, .30, .03), (.72, .55, .08)), ((.10, .22, .42), (.55, .10, .20)), ((.10, .30, .10), (.70, .60, .20)), ((.20, .07, .03), (.45, .22, .08)), ((.62, .16, .28), (.74, .62, .55))][i % 6]
    return mat(f'l8candy{i % 6}', lambda N: N.out(principled(N, Base_Color=N.mix(N.step(N.n('SeparateColor', Color=N.n('TexVoronoi', Vector=N.n('NewGeometry').outputs['Position'], Scale=42.).outputs['Color']).outputs[0], .45, .55), (*B[0], 1), (*B[1], 1)), Roughness=.22, Coat_Weight=.6, Normal=N.n('Bump', Strength=.9, Distance=.01, Height=N.m('SUBTRACT', 1, N.n('TexVoronoi', Vector=N.n('NewGeometry').outputs['Position'], Scale=42.).outputs[0])).outputs[0])))
def scene_(i):
    """Oil landscape for gallery walls: sky, ranges, timber and snowfield, a different valley for each index."""
    P = [((.62, .33, .20), (.16, .20, .34), (.10, .11, .20), (.03, .05, .05), (.62, .60, .62)), ((.30, .42, .55), (.62, .56, .45), (.18, .24, .32), (.05, .08, .04), (.36, .30, .12)), ((.60, .46, .22), (.36, .22, .22), (.16, .09, .12), (.06, .03, .02), (.40, .17, .05)), ((.12, .17, .30), (.40, .42, .50), (.06, .09, .17), (.015, .03, .04), (.40, .46, .58)), ((.52, .50, .44), (.30, .36, .36), (.20, .25, .20), (.07, .10, .05), (.50, .43, .24))][i % 5]
    def f(N):
        q = N.n('SeparateXYZ', Vector=N.n('UVMap').outputs[0]); u, v = q.outputs[0], q.outputs[1]; ln = lambda k, sc, a, h, r=.55, d=5: N.m('ADD', h, N.m('MULTIPLY', N.m('SUBTRACT', N.noise(sc, d, r, N.n('CombineXYZ', X=N.m('ADD', u, i * 7.3 + k * 3.1)).outputs[0]), .5), a)); below = lambda e, w=.012: N.step(N.m('SUBTRACT', e, v), 0, w)
        dab = N.noise(28, 4, .7, N.n('CombineXYZ', X=u, Y=N.m('MULTIPLY', v, 2.2), Z=i * 1.7).outputs[0]); c = N.mix(N.step(v, .45, 1.), (*P[0], 1), (*P[1], 1)); c = N.mix(below(ln(1, 2.2, .75, .66)), c, (*P[2], 1)); c = N.mix(below(ln(2, 3.1, .42, .45), .03), c, tuple(a * .55 + b * .45 for a, b in zip(P[2], P[4])) + (1,)); c = N.mix(below(ln(3, 19., .30, .36, .8), .01), c, (*P[3], 1)); c = N.mix(below(ln(4, 1.6, .22, .24), .02), c, (*P[4], 1))
        N.out(principled(N, Base_Color=N.mix(.4, c, N.mix(dab, (.25, .22, .2, 1), (1, .97, .9, 1)), 'OVERLAY'), Roughness=.45, Normal=N.n('Bump', Strength=.4, Distance=.004, Height=dab).outputs[0]))
    return mat(f'l8scene{i % 5}_{i}', f)
def painting(b, x, y, z, a, h, i):
    """Framed canvas hung facing the street, lower edge at z."""
    fr = plain(((.20, .11, .04), (.42, .29, .10), (.04, .03, .025))[i % 3], .35, .5 if i % 3 == 1 else 0); t = .045; [b.box(x - a / 2 - t, x + a / 2 + t, y - .02, y + .03, p, q, fr, .006) for p, q in ((z - t, z), (z + h, z + h + t))]; [b.box(p, q, y - .02, y + .03, z, z + h, fr, .006) for p, q in ((x - a / 2 - t, x - a / 2), (x + a / 2, x + a / 2 + t))]; b.quad([(x + a / 2, y + .008, z), (x - a / 2, y + .008, z), (x - a / 2, y + .008, z + h), (x + a / 2, y + .008, z + h)], scene_(i))
def bottle(b, x, y, z, k=1.):
    c = R.choice([(.42, .15, .02), (.10, .20, .06), (.50, .36, .16), (.30, .05, .02), (.40, .44, .42), (.07, .10, .05)]); m = mat(f'l8bottle{c}', lambda N: N.out(N.n('MixShader', i0=.55, i1=N.n('BsdfTranslucent', Color=(*c, 1)), i2=principled(N, Base_Color=(*c, 1), Roughness=.08, Coat_Weight=.5)))); h = R.uniform(.26, .33) * k; r = R.uniform(.034, .045); loft(b, [(x, y, z + h, .013, .013), (x, y, z + h * .72, .014, .014), (x, y, z + h * .6, r, r), (x, y, z, r, r)], m, 9); b.box(x - r * .8, x + r * .8, y + r * .55, y + r + .001, z + h * .16, z + h * .42, plain(R.choice([(.6, .52, .36), (.05, .05, .05), (.45, .08, .05)]), .6), 0)
def rail(b, x0, x1, y, h):
    """Clothes rail at height h, full of shirts and jackets seen edge-on."""
    limb(b, [(x0, y, h, .014), (x1, y, h, .014)], plain((.05, .05, .05), .4, .8), 8); x = x0 + .12; c = R.choice(KNIT)
    while x < x1 - .1:
        if R.random() < .3: c = R.choice(KNIT)
        t, L, dd = R.uniform(.016, .032), R.uniform(.62, .84), R.uniform(-.02, .02); q = [(.0, h - .04), (.06, h - .05), (.21, h - .13), (.225, h - .04 - L * .6), (.20, h - .04 - L), (-.20, h - .04 - L), (-.225, h - .04 - L * .6), (-.21, h - .13), (-.06, h - .05)]; n = len(q); b.mesh([(x + s * t + (.012 * math.sin(yy * 30 + x * 9) if zz < h - .3 else 0), y + yy + dd, zz) for s in (-1, 1) for yy, zz in q], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], cloth(c), .008); x += t * 2 + R.uniform(.015, .05)
def stock(f, x0, x1, z0, z1, kind):
    """Shop room with folded knitwear, rails, dressed mannequins, hats and boots, or candy jars and barrels."""
    if F.lod or kind not in ('clothes', 'west', 'candy', 'bar', 'gallery', 'ski'): return interior(f, x0, x1, z0, z1, kind)
    b, col, M = f.b, f.col, f.M; D = -3.4; w = x1 - x0; wall = scanmat('weathered_plank_siding', R.choice([(.50, .37, .24), (.44, .32, .21), (.52, .46, .37)])) if kind != 'candy' else plain((.42, .33, .22), .8); wd = scanmat('wood_table_001'); dk = scanmat('dark_wooden_planks', (.24, .14, .08)); ir = plain((.05, .05, .05), .4, .8)
    if kind == 'gallery': wall = plain((.36, .29, .21), .85)
    if kind == 'bar': wall = scanmat('dark_wooden_planks', (.36, .20, .10))
    b.box(x0 - .04, x1 + .04, D, D + .04, 0, z1, wall, 0); b.box(x0 - .04, x0, D, -.2, 0, z1, wall, 0); b.box(x1, x1 + .04, D, -.2, 0, z1, wall, 0); b.box(x0, x1, D, -.2, 0, .04, scanmat('dark_wooden_planks'), 0); b.box(x0, x1, D, -.2, z1, z1 + .04, plain((.5, .43, .34), .85), 0); kind == 'bar' or (b.box(x0, x1, -.95, -.12, z0 - .12, z0 - .05, wd), b.box(x0, x1, -.95, -.92, .04, z0 - .12, wd, 0))
    if kind == 'gallery':
        x, i = x0 + .25, R.randrange(40)
        while x < x1 - .5: a = min(R.uniform(.75, 1.35), x1 - x - .15); h = a * R.uniform(.62, .85); painting(b, x + a / 2, D + .08, 1.55 - h / 2, a, h, i); bulbs(col, [M @ Vector((x + a / 2, D + .5, min(z1 - .1, 2.6)))], [(1, .8, .55)], .03); x += a + .3; i += 1
        n = max(1, round(w / 1.3)); ez = plain((.22, .13, .06), .5)
        for j in range(n):
            x = x0 + w * (j + .5) / n; a = min(.85, w / n * .72); h = min(a * R.uniform(.68, .85), z1 - z0 - .55); z = z0 + .12; painting(b, x, -.52, z, a, h, i + j); b.box(x - a / 2 - .05, x + a / 2 + .05, -.56, -.46, z - .09, z - .05, ez); [limb(b, [(x + g * a * .3, -.5, z0 - .05, .014), (x + g * .06, -.62, z + h + .25, .012)], ez, 6) for g in (-1, 1)]; limb(b, [(x, -.88, z0 - .05, .012), (x, -.62, z + h + .25, .012)], ez, 6)
    elif kind == 'bar':
        glowp = mat('l8backbar', lambda N: N.out(N.n('Emission', Color=(1, .42, .12, 1), Strength=N.m('MULTIPLY', N.n('MapRange', i0=N.noise(1.4, 2), i1=.3, i2=.7, i3=.5, i4=1.1).outputs[0], .34)))); glowp.cycles.emission_sampling = 'NONE'; bw = min(w, 3.4); bx0, bx1 = (x0 + x1 - bw) / 2 + .12, (x0 + x1 + bw) / 2 - .12; b.quad([(bx1, D + .06, 1.2), (bx0, D + .06, 1.2), (bx0, D + .06, min(2.5, z1 - .1)), (bx1, D + .06, min(2.5, z1 - .1))], glowp)
        for k in range(3):
            z = 1.26 + k * .42; b.box(bx0, bx1, D + .06, D + .3, z - .03, z, dk); x = bx0 + .08
            while x < bx1 - .06 and z + .35 < z1: bottle(b, x, D + .2, z); x += R.uniform(.085, .12) if R.random() < .9 else .3
        [b.box(q - .05, q + .05, D + .04, D + .34, 0, min(2.6, z1), dk) for q in (bx0 - .05, bx1 + .05)]; b.box(x0 + .1, x1 - .1, D + 1.0, D + 1.5, .04, 1.06, dk); b.box(x0 + .05, x1 - .05, D + .95, D + 1.58, 1.06, 1.12, scanmat('wood_table_001', (.42, .20, .08), coat=.5), .015); n = max(1, int(w / 1.5))
        for i in range(max(1, int(w / .7))): x = x0 + w * (i + .5) / max(1, int(w / .7)); loft(b, [(x, D + 1.95, .78, .16, .16), (x, D + 1.95, .72, .17, .17)], plain((.16, .05, .03), .4), 14); [limb(b, [(x, D + 1.95, .74, .015), (x + gx * .16, D + 1.95 + gy * .16, .04, .013)], ir, 5) for gx in (-1, 1) for gy in (-1, 1)]
        for i in range(n):
            x = x0 + w * (i + .5) / n; b.box(x - .36, x + .36, -1.2, -.55, .73, .77, wd, .012); limb(b, [(x, -.88, .73, .035), (x, -.88, .06, .035)], ir, 8); loft(b, [(x, -.88, .08, .06, .06), (x, -.88, .04, .22, .22)], ir, 14); loft(b, [(x + .1, -.85, .86, .035, .035), (x + .1, -.85, .77, .03, .03)], plain((.6, .2, .05), .2), 10); bulbs(col, [M @ Vector((x + .1, -.85, .875))], [(1, .6, .25)], .018)
            for g in (-1, 1):                                          # ladder-back chairs
                q = x + g * .52; b.box(q - .2, q + .2, -1.07, -.67, .43, .465, dk, .01); [b.box(q + e * .18 - .017, q + e * .18 + .017, -.87 + v * .18 - .017, -.87 + v * .18 + .017, .04, .95 if e == g else .43, dk, .004) for e in (-1, 1) for v in (-1, 1)]; [b.box(q + g * .17, q + g * .19, -1.05, -.69, zz, zz + .06, dk, .004) for zz in (.58, .72, .87)]
            loft(b, [(x, -.88, z1 - .62, .02, .02), (x, -.88, z1 - .68, .07, .07), (x, -.88, z1 - .8, .16, .16)], ir, 16, (1, 0)); limb(b, [(x, -.88, z1, .006), (x, -.88, z1 - .62, .006)], ir, 5); bulbs(col, [M @ Vector((x, -.88, z1 - .78))], [(1, .66, .32)], .045)
    elif kind == 'candy':
        for k in range(5):
            z = .45 + k * .42; b.box(x0 + .05, x1 - .05, D + .04, D + .36, z - .03, z, dk)
            for i in range(int((w - .2) / .19)):
                if R.random() < .08: continue
                x = x0 + .18 + i * .19; h = R.choice((.2, .24, .27)); loft(b, [(x, D + .2, z + h, .066, .066), (x, D + .2, z + h - .03, .076, .076), (x, D + .2, z, .076, .076)], candy(R.randrange(6)), 12); loft(b, [(x, D + .2, z + h + .035, .05, .05), (x, D + .2, z + h, .058, .058)], plain((.45, .42, .38), .3, .8), 12)
        n = max(1, int(w / .62))
        for i in range(n):
            x = x0 + w * (i + .5) / n + R.uniform(-.04, .04); z = z0 - .05; h = R.uniform(.34, .46); loft(b, [(x, -.5, z + h, .185, .185), (x, -.5, z + h * .66, .21, .21), (x, -.5, z + h * .33, .21, .21), (x, -.5, z, .18, .18)], dk, 18); [limb(b, [(x + math.cos(t * PI / 9) * r, -.5 + math.sin(t * PI / 9) * r, z + h * q, .009) for t in range(19)], ir, 6) for r, q in ((.196, .84), (.195, .16))]; c = candy(R.randrange(6)); loft(b, [(x, -.5, z + h + .085, .03, .03), (x, -.5, z + h + .07, .10, .10), (x, -.5, z + h + .035, .155, .155), (x, -.5, z + h - .01, .178, .178)], c, 18)
    else:
        def pile(x, y, z, n=None):
            c = R.choice(KNIT)
            for i in range(n or R.randint(3, 6)): d = R.uniform(-.012, .012); q = tuple(min(1, v * R.uniform(.8, 1.25)) for v in c) if i % 3 == 0 else c; c = q; b.box(x - .15 + d, x + .15 + d, y - .13, y + .13, z + i * .042, z + i * .042 + .038, cloth(q), .014)
        tall = z1 > 2.75
        for z in (1.86, 2.24) if tall else (1.86,):
            if z + .3 > z1: continue
            b.box(x0 + .08, x1 - .08, D + .04, D + .42, z - .035, z, wd); x = x0 + .28
            while x < x1 - .25: hat(b, x, D + .23, z + .01, R.choice([(.30, .19, .10), (.06, .045, .035), (.55, .45, .32)])) if kind == 'west' else pile(x, D + .23, z, R.randint(3, 5)); x += .46 if kind == 'west' else .38
        rail(b, x0 + .1, x1 - .1, D + .4, 1.62)
        x = x0 + .3
        while x < x1 - .28 and w > .9: pile(x, D + .25, .5, R.randint(3, 6)); x += .37
        b.box(x0 + .08, x1 - .08, D + .04, D + .42, .465, .5, wd); hd = z1 - z0 - .1; k = min(1., hd / (1.76 if kind == 'west' else 1.56)); n = max(1, round(w / 1.05)); z = z0 - .05
        for i in range(n):
            x = x0 + w * (i + .5) / n + R.uniform(-.06, .06); dummy(b, x, -.55, z, k * R.uniform(.96, 1.), kind == 'west')
            if kind == 'ski' and i % 2 == 0:
                c = R.choice([(.42, .05, .05), (.05, .12, .26), (.55, .5, .42)]); q = x + w / n * .4; [(b.box(q + e - .045, q + e + .045, -.80, -.785, z, z + 1.5, plain(c, .2, coat=.6), .004), limb(b, [(q + e, -.792, z + 1.5, .042), (q + e, -.76, z + 1.6, .034), (q + e, -.70, z + 1.66, .012)], plain(c, .2, coat=.6), 8), b.box(q + e - .03, q + e + .03, -.785, -.74, z + .62, z + .84, plain((.04, .04, .04), .4), .01)) for e in (-.06, .06)]
            for g in (-1, 1):
                q = x + g * w / n * .46
                if x0 + .2 < q < x1 - .2 and (g > 0 or i == 0): pile(q, -.42, z) if R.random() < (.35 if kind == 'west' else .8) else [boot(b, q + e, -.45, z, cc) for cc in [R.choice([(.25, .1, .04), (.06, .035, .025), (.34, .18, .08)])] for e in (-.065, .065)]
    if kind in ('clothes', 'west', 'ski'): L = light(col, M @ Vector(((x0 + x1) / 2, -.24, z1 - .12)), 25 * w, w * .8, (1, .7, .42), rot=M.to_3x3().to_4x4() @ Matrix.Rotation(-.8, 4, 'X'), sy=.1); L.visible_camera = False      # from the glass inwards: lit only from behind, dark-dressed mannequins looked like black headless figures
    light(col, M @ Vector(((x0 + x1) / 2, -1.6, z1 - .1)), (60 if kind == 'bar' else 95) * w, w * .7, (1, .64, .34), sy=1.6); kind == 'bar' or bulbs(col, [M @ Vector((x0 + .1 + i * .16, -.16, z1 - .12 - .05 * math.sin(i * .9))) for i in range(int((w - .1) / .16))], GOLD, .011)
class W(F):
    """A facade facing any way: L and R are its lower corners (world x, s) as the viewer sees them."""
    def __init__(s, col, L, R_, z, name): L, R_ = Vector(L), Vector(R_); d = R_ - L; s.w = d.length; s.col = col; s.side = 0; s.seed = int(abs(L.x * 13 + L.y * 7)); m = (L + R_) / 2; s.M = Matrix.Translation((m.x, m.y, z)) @ Matrix.Rotation(math.atan2(-d.y, -d.x), 4, 'Z'); s.b = Build(col, name); s.b.M = s.M
def rock(f, u0, u1, z0, z1, out=.07, m='l8rock', y=0, back=.06):
    """One rock-faced block: chiselled margin, bulging broken face."""
    nx, nz = max(3, min(12, int((u1 - u0) / .075))), max(3, int((z1 - z0) / .07)); V = []; sd = RD.random() * 50
    for j in range(nz + 1):
        for i in range(nx + 1):
            u, z = u0 + (u1 - u0) * i / nx, z0 + (z1 - z0) * j / nz; e = i in (0, nx) or j in (0, nz); V.append((f.X(u), y + (.012 if e else out * (.55 + .75 * NZ.noise(Vector((u * 5 + sd, z * 8, sd))) + .3 * NZ.noise(Vector((u * 17, z * 17, sd))))), z))
    n = nx + 1; k = len(V); V += [(f.X(u), y - back, z) for u, z in ((u0, z0), (u1, z0), (u1, z1), (u0, z1))]
    f.b.mesh(V, [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for j in range(nz) for i in range(nx)] + [(0, *range(1, n), k + 1, k), tuple([nz * n + i for i in range(n)][::-1]) + (k + 3, k + 2), tuple(j * n for j in range(nz, -1, -1)) + (k, k + 3), tuple(j * n + nx for j in range(nz + 1)) + (k + 2, k + 1)], Mt(m))
def course(f, u0, u1, z0, z1, out=.07, L=.62, m='l8rock', y=0, snow=0):
    u = u0
    while u < u1 - 1e-4: v = u + L * RD.uniform(.75, 1.3); v = u1 if u1 - v < L * .5 else v; rock(f, u + .004, v - .004, z0, z1, out, m, y); u = v
    if snow: snow_slab(f.col, f.T((u0 + u1) / 2, y + out * .3, z1), u1 - u0, out * 1.5, snow, .07, f.seed + u0, .01)
def voussoirs(f, a, b, zs, rise, wd=.34, out=.07, n=9, m='l8rock', y=0):
    q_ = 6; p = f.arc(a, b, zs, rise, n * q_); sd = RD.random() * 40; f.ring((.20, .165, .12), a, b, zs, rise, wd - .02, -.004, n * 2, y, 0)
    for k in range(n):
        q = p[k * q_:k * q_ + q_ + 1]; V = []; mid = q[q_ // 2]; o_ = out * RD.uniform(.75, 1.2); wo = wd * RD.uniform(.95, 1.04); N_ = q_ + 1
        for j in range(N_):
            r = wo * j / q_
            for i, (u, z, t) in enumerate(q):
                e = i in (0, q_) or j in (0, q_); uu, zz = u + r * math.sin(t), z + r * math.cos(t)
                if i in (0, q_): sg = .006 if i == 0 else -.006; uu, zz = uu + sg * math.cos(t), zz - sg * math.sin(t)      # open joint
                V.append((f.X(uu), y + (.014 if e else o_ * (.65 + .8 * NZ.noise(Vector((u * 5, z * 5 + r * 5, sd))) + .4 * NZ.noise(Vector((uu * 16, zz * 16, sd))))), zz))
        m0 = len(V); V += [(x, y - .1, z) for x, _, z in V[:]]; f.b.mesh(V, [(j * N_ + i, (j + 1) * N_ + i, (j + 1) * N_ + i + 1, j * N_ + i + 1) for j in range(q_) for i in range(q_)] + [(m0 + i, i, i + 1, m0 + i + 1) for i in range(q_)] + [(m0 + q_ * N_ + i + 1, q_ * N_ + i + 1, q_ * N_ + i, m0 + q_ * N_ + i) for i in range(q_)] + [(m0 + (j + 1) * N_, (j + 1) * N_, j * N_, m0 + j * N_) for j in range(q_)] + [(m0 + j * N_ + q_, j * N_ + q_, (j + 1) * N_ + q_, m0 + (j + 1) * N_ + q_) for j in range(q_)], Mt(m))
def cop(f, pts, h=.13, out=.09, y=0, t=.34, L=.55):
    """Rock-faced coping stones along a parapet outline, with snow."""
    for (a, za), (c, zc) in zip(pts, pts[1:]):
        d = math.hypot(c - a, zc - za); n = max(1, round(d / L))
        for i in range(n):
            p, q = i / n, (i + 1) / n; u0, u1, z0, z1 = a + (c - a) * p, a + (c - a) * q, za + (zc - za) * p, za + (zc - za) * q; o = out * RD.uniform(.7, 1.2); g = .004
            if abs(c - a) < 1e-3: f.box(a - .1, a + .1, y - t, y + o, min(z0, z1) + g, max(z0, z1) - g, 'l8rock', .02); continue
            f.b.mesh([(f.X(u), yy, z) for yy in (y + o, y - t) for u, z in ((u0 + g, z0 - .02), (u1 - g, z1 - .02), (u1 - g, z1 + h), (u0 + g, z0 + h))], [(1, 0, 3, 2), (4, 5, 6, 7), (2, 3, 7, 6), (0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7)], Mt('l8rock'), .02)
        if c - a > .3: snow_slab(f.col, f.T((a + c) / 2, y - t / 2 + out / 2, (za + zc) / 2 + h) @ Matrix.Rotation(-math.atan2(zc - za, c - a), 4, 'Y'), d - .02, t + out * .8, .15 if abs(zc - za) < d * .5 else .08, .08, f.seed + a, .02)
def sash(f, u, z, w, h, frame=CREAM, cols=1, mid=.5, y=-.12, kind=None, dep=1.3, fw=.06, snow=True, bars=()):
    """Window set back in the masonry: frame, meeting rail, glass and a blind, curtains, dark or lit room."""
    m = Mt(frame); a, b = u - w / 2, u + w / 2; kind = kind or RD.choice(['room', 'room', 'blind', 'blind', 'dark']); f.box(a, a + fw, y - .06, y + .05, z, z + h, m, .004); f.box(b - fw, b, y - .06, y + .05, z, z + h, m, .004); f.box(a, b, y - .06, y + .05, z + h - fw, z + h, m, .004); f.box(a, b, y - .06, y + .07, z, z + fw, m, .004)
    for q in ((mid,) if mid else ()) + bars: f.box(a, b, y - .05, y + .035, z + h * q - .025, z + h * q + .025, m, .003)
    for i in range(1, cols): q = a + w * i / cols; f.box(q - fw * .55, q + fw * .55, y - .05, y + .04, z, z + h, m, .003)
    X = f.X; Q = lambda yy, p, q, za, zb, mm: f.b.quad([(X(p), yy, za), (X(q), yy, za), (X(q), yy, zb), (X(p), yy, zb)], mm); Q(y, a, b, z, z + h, glass())
    if kind == 'blind': k = RD.choice((0, 0, .3, .5)); Q(y - .1, a - .02, b + .02, z + h * k, z + h, warm(RD.choice((.55, .8)), key='blind'))
    if kind in ('blind', 'dark'): Q(y - .5, a - .4, b + .4, z - .3, z + h + .3, warm(.22) if kind == 'blind' else warm(.03, (.6, .5, .45)))
    if kind == 'room':
        r = plain(RD.choice([(.55, .4, .26), (.5, .42, .33), (.42, .3, .22)]), .9); yb = y - .1 - dep; f.box(a - .3, b + .3, yb, yb + .04, z - .3, z + h + .3, r, 0); [f.box(q - .02, q + .02, yb, y - .1, z - .3, z + h + .3, r, 0) for q in (a - .3, b + .3)]; f.box(a - .3, b + .3, yb, y - .1, z + h + .28, z + h + .32, r, 0); f.box(a - .3, b + .3, yb, y - .1, z - .34, z - .3, r, 0)
        pu = u + RD.choice((-.28, .24)) * w; f.box(pu - .13, pu + .13, yb + .04, yb + .07, z + h * .5, z + h * .5 + .34, plain(RD.choice([(.12, .16, .2), (.3, .1, .06), (.1, .14, .08)]), .5)); light(f.col, f.P(u, y - .1 - dep * .5, z + h + .2), 30 * w * h, min(w, 1.) * .7, (1, .6, .3), sy=.5)
    if kind != 'blind':
        cm = mat('l8drape', lambda N: N.out(N.n('MixShader', i0=.5, i1=N.n('BsdfDiffuse', Color=(.7, .62, .5, 1)), i2=N.n('BsdfTranslucent', Color=(.7, .62, .5, 1)))))
        for sg in (-1, 1): V = [(X(u + sg * (w / 2 - w * .24 * k / 12)), y - .16 + .025 * math.sin(k * 1.9), zz) for k in range(13) for zz in (z, z + h)]; f.b.mesh(V, [(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1) for k in range(12)], cm)
    if snow: snow_slab(f.col, f.T(u, y + .1, z + fw * .6), w - .02, .13, .05, .06, f.seed + u, .0)
def display(f, u0, u1, z0, z1, dep=.75, kind='drug', y=-.14):
    """Shallow stocked window for places where a full room would run into the one round the corner."""
    wd = scanmat('wood_table_001'); f.box(u0, u1, y - dep - .04, y - dep, z0 - .1, z1 + .02, scanmat('weathered_plank_siding', (.62, .5, .36)), 0); f.box(u0 - .03, u0, y - dep, y, z0, z1, wd, 0); f.box(u1, u1 + .03, y - dep, y, z0, z1, wd, 0); f.box(u0, u1, y - dep, y, z1, z1 + .03, wd, 0); f.box(u0, u1, y - dep, y - .02, z0 - .06, z0, wd, 0); goods(f, u0, u1, z0, z1, y - dep, kind); light(f.col, f.P((u0 + u1) / 2, y - dep * .45, z1 - .08), 26 * (u1 - u0), (u1 - u0) * .7, (1, .66, .36), sy=.3)
def goods(f, u0, u1, z0, z1, yb, kind):
    C = [(.62, .58, .50), (.70, .68, .62), (.30, .38, .42), (.24, .05, .05), (.12, .19, .15), (.45, .33, .16), (.08, .11, .19), (.52, .42, .34), (.66, .62, .52)]; wd = scanmat('wood_table_001'); lab = [plain(c, .6) for c in ((.74, .70, .60), (.20, .04, .04), (.10, .14, .22))]; X = f.X
    for k in range(int((z1 - z0 - .3) / .38) + 1):
        z = z0 + .02 + k * .38; f.box(u0 + .03, u1 - .03, yb, yb + .22, z - .025, z, wd, .003); u = u0 + .1
        while u < u1 - .15:                              # runs of the same packet, tin or bottle, as on a real shelf
            c = plain(RD.choice(C), .4, coat=.2); lb = RD.choice(lab); t = RD.random(); s_, h = RD.uniform(.05, .085), RD.uniform(.13, .27)
            for _ in range(RD.randint(2, 5)):
                if u + s_ > u1 - .06: break
                x = X(u + s_ / 2); y = yb + .12
                if t < .5: f.box(u, u + s_, y - .05, y + .05, z, z + h, c, .003); f.box(u + .004, u + s_ - .004, y + .05, y + .0515, z + h * .3, z + h * .72, lb, 0)
                else: rr = s_ * .46; loft(f.b, [(x, y, z + h, rr * .45, rr * .45), (x, y, z + h * .86, rr * .47, rr * .47), (x, y, z + h * .78, rr, rr), (x, y, z, rr, rr)] if t < .85 else [(x, y, z + h * .7, rr, rr), (x, y, z, rr, rr)], c, 10); f.box(u + s_ * .14, u + s_ * .86, y + rr * .8, y + rr * 1.02, z + h * .18, z + h * .55, lb, 0)
                u += s_ + .006
            u += RD.choice((.012, .02, .06))
    for i in range(int((u1 - u0) / .45)):                 # plush toys heaped in front
        u = u0 + .28 + i * .45 + RD.uniform(-.05, .05); m = scanmat('curly_teddy_natural', RD.choice([(.30, .17, .08), (.55, .45, .32), (.20, .12, .07), (.60, .55, .47)]), keep=.1); r = RD.uniform(.085, .12); yy = yb + .42
        for du, dz, k in ((0, r * .9, 1), (0, r * 2.2, .72), (-r * .55, r * 2.8, .3), (r * .55, r * 2.8, .3), (-r * .8, r * .4, .45), (r * .8, r * .4, .45), (-r * .85, r * 1.3, .38), (r * .85, r * 1.3, .38)): ball(f, u + du, yy, z0 + dz, r * k, m)
def ball(f, u, y, z, r, m, n=8, q=5): V = [(f.X(u) + r * math.sin(PI * j / q) * math.cos(2 * PI * i / n), y + r * math.sin(PI * j / q) * math.sin(2 * PI * i / n), z + r * math.cos(PI * j / q)) for j in range(q + 1) for i in range(n)]; f.b.mesh(V, [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(q) for i in range(n)], m, .0001)
def door(f, u, w, h, y=-.2, color=BRN, leaves=1, transom=.0, glow_=.9, kick=.35, wreath=True):
    """Glazed street door with transom and a lit hall behind it."""
    m = Mt(color); X = f.X; a, b = u - w / 2, u + w / 2; Q = lambda yy, p, q, za, zb, mm: f.b.quad([(X(p), yy, za), (X(q), yy, za), (X(q), yy, zb), (X(p), yy, zb)], mm); [f.box(p, p + .07, y - .08, y + .06, 0, h + transom, m) for p in (a - .07, b)]; f.box(a - .07, b + .07, y - .08, y + .06, h, h + .07, m); f.box(a - .07, b + .07, y - .08, y + .06, h + transom - .03, h + transom + .05, m); n = leaves
    for i in range(n):
        p, q = a + w * i / n, a + w * (i + 1) / n; f.box(p, p + .1, y - .05, y, .02, h, m); f.box(q - .1, q, y - .05, y, .02, h, m); f.box(p + .1, q - .1, y - .05, y, .02, kick, m); f.box(p + .1, q - .1, y - .05, y, h - .12, h, m); Q(y - .02, p + .1, q - .1, kick, h - .12, glass()); f.box(p + .12 if i or n == 1 else q - .16, p + .16 if i or n == 1 else q - .12, y, y + .06, 1.0, 1.05, plain((.7, .5, .2), .25, 1))
    if transom > .15: Q(y - .02, a, b, h + .06, h + transom, glass())
    Q(y - .75, a - .25, b + .25, 0, h + transom + .1, warm(glow_)); [f.box(p, p + .03, y - .75, y - .08, 0, h + transom + .1, plain((.4, .27, .17), .8), 0) for p in (a - .12, b + .09)]
    if wreath and not F.lod: street.wreath(f.col, f.M @ TRS(X(u if n == 1 else a + w * .25), y + .06, 1.62, PI), .19)
def fan(f, a, b, zs, rise, kind, frame, y=-.1):
    """Arched head light: sunburst bars or etched scrollwork on frosted glass."""
    p = f.arc(a, b, zs, rise, 24); c = (a + b) / 2; hw = (b - a) / 2; fm = Mt(frame); X = f.X
    pane = mat('l8frost', lambda N: N.out(principled(N, Base_Color=(.32, .43, .42, 1), Roughness=.35, Coat_Weight=.4, Emission_Color=(.95, .78, .52, 1), Emission_Strength=N.n('MapRange', i0=N.noise(1.1, 2), i1=.3, i2=.7, i3=.06, i4=.22).outputs[0]))) if kind == 'scroll' else mat('l8fan', lambda N: N.out(principled(N, Base_Color=(.03, .03, .035, 1), Roughness=.16, Coat_Weight=.4, Emission_Color=(1, .52, .22, 1), Emission_Strength=N.n('MapRange', i0=N.noise(.8, 2), i1=.3, i2=.75, i3=.05, i4=.5).outputs[0])))
    f.b.mesh([(X(c), y, zs)] + [(X(u), y, z) for u, z, _ in p], [(0, i + 2, i + 1) for i in range(24)], pane); w = .07
    f.b.mesh([(X(u - k * math.sin(t)), yy, z - k * math.cos(t)) for yy in (y + .05, y - .02) for k in (0, w) for u, z, t in p], [q for i in range(24) for q in ((i, 25 + i, 26 + i, i + 1), (25 + i, 75 + i, 76 + i, 26 + i))], fm); f.box(a, b, y - .03, y + .06, zs - .05, zs + .06, fm)
    def rib(P, wd, m, yy):                               # flat ribbon along a polyline, tapering
        V = []; n = len(P)
        for i, (u, z) in enumerate(P): q, r = P[max(0, i - 1)], P[min(n - 1, i + 1)]; du, dz = r[0] - q[0], r[1] - q[1]; L = math.hypot(du, dz) or 1; k = wd * (.35 + .65 * math.sin(PI * min(1, (i + .6) / n))) / 2; V += [(X(u - dz / L * k), yy, z + du / L * k), (X(u + dz / L * k), yy, z - du / L * k)]
        f.b.mesh(V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)] + [(2 * i + 2, 2 * i + 3, 2 * i + 1, 2 * i) for i in range(0)], m)
    if kind == 'sun':
        wh = plain((.55, .53, .48), .5)
        for i in range(1, 10): t = PI * i / 10; rib([(c - math.cos(t) * hw * r, zs + .07 + math.sin(t) * (rise - .07) * r) for r in (.22, .5, .8, .96)], .028, wh, y + .008)
        for r in (.22, .6): rib([(c - math.cos(PI * i / 16) * hw * r, zs + .07 + math.sin(PI * i / 16) * (rise - .07) * r) for i in range(17)], .026, wh, y + .009)
    else:
        ink = plain((.015, .035, .03), .5); g = lambda x, zz: (c + x * hw * .93, zs + .09 + zz * (rise - .12))
        for sg in (-1, 1):
            for cx, cz, r0, t0, tn, wd in ((.30, .60, .17, -1.2, 1.5, .05), (.16, .30, .13, 2.5, -1.4, .045), (.44, .27, .15, .3, 1.5, .05), (.66, .44, .15, 2.8, -1.5, .05), (.80, .17, .13, .9, 1.5, .05), (.13, .80, .08, -1.5, 1.2, .035)):
                rib([g(sg * (cx + r0 * (1 - .8 * i / 22) * math.cos(t0 + tn * 2 * PI * i / 22)), cz + r0 * 1.1 * (1 - .8 * i / 22) * math.sin(t0 + tn * 2 * PI * i / 22)) for i in range(23)], wd, ink, y + .006)
            for A_, B_, bow in (((.0, .06), (.7, .1), .06), ((.05, .5), (.5, .66), .10), ((.45, .72), (.85, .36), .07), ((.02, .1), (.3, .45), -.08), ((.55, .05), (.9, .05), .03)): rib([g(sg * (A_[0] + (B_[0] - A_[0]) * i / 9), A_[1] + (B_[1] - A_[1]) * i / 9 + bow * math.sin(PI * i / 9)) for i in range(10)], .028, ink, y + .005)
        for z0, z1, wd in ((.05, .42, .16), (.5, .92, .15)): rib([g(0, z0 + (z1 - z0) * i / 8) for i in range(9)], wd, ink, y + .007)
def rosettes(f, us, z):
    """Pairs of white porcelain rosettes on the beam; f._ry is the depth they sit at."""
    m = plain((.85, .82, .76), .2, coat=.6)
    for u in us:
        for dz in (-.1, .1): V = [(f.X(u) + math.cos(a * PI / 5) * r, y, z + dz + math.sin(a * PI / 5) * r) for r, y in ((.062, .0), (.055, .03), (.02, .045)) for a in range(10)]; f.b.mesh([(x, y + f._ry, zz) for x, y, zz in V], [(k * 10 + a, k * 10 + 10 + a, k * 10 + 10 + (a + 1) % 10, k * 10 + (a + 1) % 10) for k in range(2) for a in range(10)] + [tuple(range(20, 30))[::-1]], m)
def corbel(f, u0, u1, z, m='l8orange', y=0, n=3, step=.09, out=.03): [f.box(u0, u1, y - .05, y + out * (i + 1) / n + .012, z + i * step, z + i * step + step * .62, m, .004) for i in range(n)]
def diamonds(f, u0, u1, z, m, y=0):
    n = max(1, round((u1 - u0) / .62)); st = (u1 - u0) / n
    for i in range(n): c = u0 + st * (i + .5); [f.box(c - w / 2, c + w / 2, y - .02, y + .022, z + k * .075, z + k * .075 + .066, m, .003) for k, w in ((-1, .2), (0, .42), (1, .2))]
def pawn(f, u, z, w, h, t1, t2, c, tc, ec, y=(1.2, 1.9), font='serif', size=.16):
    """Sign hanging at right angles to the facade from an iron bracket, lettered on both sides."""
    y0, y1 = y; iron = plain((.03, .03, .03), .4, .8); f.box(u - .012, u + .012, 0, y1, z + h / 2 + .1, z + h / 2 + .125, iron, 0); [f.box(u - .008, u + .008, q - .008, q + .008, z + h / 2, z + h / 2 + .1, iron, 0) for q in (y0 + .08, y1 - .08)]; f.box(u - .03, u + .03, y0, y1, z - h / 2, z + h / 2, plain(c, .45, coat=.2), .008); [f.box(u - .035, u + .035, y0 - .02, y1 + .02, q - .015, q + .015, plain(ec, .4, .2), .004) for q in (z - h / 2, z + h / 2)]
    for sg in (-1, 1): g = W(f.col, *[(f.P(u + sg * .03, q, 0).x, f.P(u + sg * .03, q, 0).y) for q in ((y0, y1) if sg < 0 else (y1, y0))], f.M.translation.z, 'pw'); g.text(g.w / 2, z + (h * .16 if t2 else 0), t1, size, font, tc, y=.006, ext=.004, em=.12); t2 and g.text(g.w / 2, z - h * .25, t2, size * .6, font, tc, y=.006, ext=.004, em=.12); g.done()

# ---- 842 ----
def b842(col, z):
    """842 Lincoln, Maxwell-Squire Building (1908): orange brick, chamfered corner, stone string courses, peaked gable. Lyon's Corner Drug & Soda Fountain."""
    RD.seed(842); d, s0, s1 = 13.7, 492.8, 509.0; B = 'l8orange'; f = F(col, -1, s0, s1, d, z, '842'); w = f.w; cu = 1.35; dep, two = 43.6, 30.5; H1, H2, HP, HC = 4.55, 7.3, 8.15, 8.75; f._ry = .02
    # shell: roof stepped round the chamfer, brown brick flank above the neighbour, single-storey rear
    b = f.b; m2 = Mt('red2'); X = f.X; f.box(w - .25, w, -two, -.29, 0, HP, m2, 0); f.box(.3, w, -two - .2, -two, 0, HP, m2, 0); f.box(w - .25, w, -dep, -two - .2, 0, 5.2, m2, 0); f.box(.3, w, -dep - .2, -dep, 0, 5.2, m2, 0); f.box(.3, w - .25, -two, -1.7, HP - .6, HP - .5, (.1, .1, .1), 0); f.box(1.7, w - .25, -1.7, -.28, HP - .6, HP - .5, (.1, .1, .1), 0); f.box(.3, w - .25, -dep, -two - .2, 4.6, 4.7, (.1, .1, .1), 0)
    snow_slab(col, f.T(w / 2, -two / 2 - .8, HP - .5), w - .6, two - 1.9, .4, .3, 4, 0); snow_slab(col, f.T((1.8 + w) / 2, -1., HP - .5), w - 2.2, 1.4, .3, .3, 5, 0); snow_slab(col, f.T(w / 2, -(two + dep) / 2, 4.7), w - .6, dep - two - .4, .35, .3, 6, 0); f.box(11, 12.1, -9, -8.2, HP - .5, HP + 1.1, m2, .01)
    def upper(g, us, pil, ue, first):
        """Second storey shared by both street fronts: sashes between flat piers, corbelled panel heads."""
        ps = sorted(pil)
        for a, c in zip(ps, ps[1:]): a, c = a[1], c[0]; corbel(g, a, c, 6.86, out=.06); corbel(g, a, c, 4.14, out=.06) if first else 0
    # Lincoln Avenue
    W2 = [2.72, 5.38, 7.72, 9.96, 12.2, 14.5]; PL = [(cu, 1.72), (3.9, 4.3), (6.42, 6.86), (8.6, 9.02), (10.9, 11.3), (13.15, 13.55), (15.7, w)]; ww = .92; gr = [(1.72, 3.9), (4.3, 6.42), (6.86, 8.6), (9.02, 15.7)]
    f.wall(B, cu, w, 0, 7.5, [f.hole(u, 4.72, ww, 1.98) for u in W2] + [(a, c, 0, 4.05) for a, c in gr]); out = [(cu, HC), (1.75, HC), (2.0, HC - .12), (2.25, HC - .42), (2.6, HP), (6.3, HP), (7.72, 9.72), (9.15, HP), (15.2, HP), (15.65, HC), (w, HC)]; f.prof(B, out, 7.5); cop(f, out); f.box(7.6, 7.84, -.3, .06, 9.8, 10.08, 'l8rock', .02)
    for i, (a, c) in enumerate(PL): f.box(a, c, -.1, .1, 0 if i in (0, 1, 2, 3, 6) else H1, 7.3, B, 0)
    for a, c in ((cu, 1.72), (15.7, w)): f.box(a, c, -.1, .1, 7.3, HC - .02, B, 0)
    for a, c in ((6.42, 6.86), (8.6, 9.02)): f.box(a, c, -.1, .1, 7.3, 8.3, B, 0)
    [f.box(1.72, 6.42, -.1, q, z0, z1, B, .004) or f.box(9.02, 15.7, -.1, q, z0, z1, B, .004) for q, z0, z1 in ((.045, 7.98, 8.04), (.075, 8.07, 8.13))]; [diamonds(f, a, c, 7.68, 'l8mixed') for a, c in ((2.3, 6.3), (9.2, 15.4))]; corbel(f, 6.86, 8.6, 7.78, out=.05); upper(f, W2, PL, w, True)
    course(f, cu, w, H1, H1 + .17, .1, y=.1, snow=.05); course(f, cu, w, H2, H2 + .17, .1, y=.1, snow=.05); [sash(f, u, 4.72, ww, 1.98) for u in W2]
    beam = (.16, .06, .035); st = dict(frame=BRN, bulk=B, tz=1.02, bz=.42)
    for a, c in gr[:2]: f.store(a, c, 3.65, [1], kind='lit', mull=9, **st); f.box((a + c) / 2 - .05, (a + c) / 2 + .05, -.12, -.03, 2.63, 3.6, BRN)
    for a, c in gr: f.box(a, c, -.25, .0, 3.62, 4.08, beam); f._ry = .0
    for us in ([1.95, 3.67], [4.53, 6.19], [7.08, 8.38], [9.3, 11.35, 13.35, 15.42]): rosettes(f, us, 3.85)
    f.store(9.02, 15.7, 3.65, [2.15, -1.95, 2.15], kind='lit', mull=9, **st); course(f, 1.72, 3.9, .36, .48, .06, y=.02); course(f, 4.3, 6.42, .36, .48, .06, y=.02); course(f, 9.02, 11.3, .36, .48, .06, y=.02); course(f, 13.42, 15.7, .36, .48, .06, y=.02)
    q = lambda g, a, c: g.b.quad([(g.X(a), -.17, 2.68), (g.X(c), -.17, 2.68), (g.X(c), -.17, 3.6), (g.X(a), -.17, 3.6)], Mt('l8stripe')); [q(f, a + .05, c - .05) for a, c in (gr[0], gr[1], (9.02, 11.3), (13.42, 15.7))]
    for a, c in ((1.8, 3.85), (4.35, 6.38), (9.1, 11.2), (13.5, 15.6)): goods(f, a, c, .46, 2.62, -1.15, 'drug'); plk = scanmat('weathered_plank_siding', (.62, .5, .36)); f.box(a - .06, c + .02, -1.19, -1.15, .3, 3.0, plk, 0); [f.box(q - .015, q + .015, -1.15, -.24, .3, 3.0, plk, 0) for q in ([a - .045] if a != 13.5 else []) + ([c + .03] if a != 9.1 else [])]; f.box(a, c, -1.15, -.3, .38, .44, scanmat('wood_table_001'), 0); light(col, f.P((a + c) / 2, -.6, 2.55), 34, 1.4, (1, .66, .36), sy=.3)
    door(f, 7.73, 1.5, 2.45, y=-.16, leaves=2, transom=1.15); f.box(6.86, 6.93, -.25, -.05, 0, 3.65, BRN); f.box(8.53, 8.6, -.25, -.05, 0, 3.65, BRN)
    mar = (.20, .012, .025); wt = (.92, .88, .8)
    def banner(g, u, wd, y=-.045): g.board(u, 2.32, wd, .56, mar, y=y, t=.02, edge=(.26, .03, .04)); g.text(u, 2.43, "Lyon's Corner Drug", wd * .115, 'fat', wt, y=y + .002, ext=.004, em=.25); g.text(u, 2.2, '& Soda Fountain', wd * .08, 'serif', wt, y=y + .002, ext=.004, em=.25)
    banner(f, 2.81, 1.95); banner(f, 5.36, 1.95); banner(f, 14.57, 2.0); pawn(f, 7.0, 3.1, .7, .62, "Lyon's", 'Soda Fountain', mar, wt, (.6, .42, .18), y=(.25, 1.05), size=.2)
    # corner door
    k = d - .1; g = W(col, (-(k + cu), s0 - .1), (-k, s0 - .1 + cu), z, '842c'); c = g.w / 2; g._ry = .0; g.wall(B, 0, g.w, 0, 7.5, [(c - .52, c + .52, 0, 4.05), g.hole(c, 4.72, ww, 1.98)]); g.wall(B, 0, g.w, 7.5, HC, [(c - .48, c + .48, 7.5, 8.05, .5)]); cop(g, [(0, HC), (g.w, HC)]); g.ring('l8mixed', c - .48, c + .48, 7.55, .5, .24, .02, 13); g.box(c - .5, c + .5, -.24, -.2, 7.4, 8.1, 'red2', 0); [g.box(c - .45 + .13 * i, c - .39 + .13 * i, -.2, -.13, 7.5 + .1 * j, 7.56 + .1 * j, 'l8mixed', 0) for j in range(5) for i in range(7) if abs(-.42 + .13 * i) < .45 * math.sqrt(max(0, 1 - (j / 5.3) ** 2))]
    course(g, 0, g.w, H1, H1 + .17, .1, snow=.05); course(g, 0, g.w, H2, H2 + .17, .1, snow=.05); g.box(c - .52, c + .52, -.25, -.06, 3.62, 4.08, beam); g._ry = -.06; rosettes(g, [c - .38, c + .38], 3.85); door(g, c, .88, 2.45, y=-.16, transom=1.15); sash(g, c, 4.72, ww, 1.98, dep=.5); corbel(g, c - .55, c + .55, 6.86, y=-.005); g.text(c, 1.95, 'SQUIRE', .15, 'serif', (.9, .85, .7), y=-.175, ext=.003, em=.3); g.text(c, 1.78, 'BUILDING', .1, 'serif', (.9, .85, .7), y=-.175, ext=.003, em=.3); g.done()
    # 9th Street side, corner at the viewer's right
    g = W(col, (-(d + dep), s0), (-d, s0), z, '842s'); g._ry = .0; e = g.w; pit = (two - 1.75) / 13; U = [e - 1.75 - pit * (i + .5) for i in range(13)]; P2 = [e - 1.75 - pit * i for i in range(14)]; ue = e - two
    shops = [(U[0] - .98, U[0] + .98), (P2[10] + .2, P2[7] - .2), (P2[13] + .3, P2[10] - .2), (ue - 6.0, ue - .4), (.4, ue - 6.5)]; small = [U[1], U[2], U[4], U[5]]; arch = [U[3], U[6]]
    holes = [g.hole(u, 4.72, ww, 1.98) for u in U]; gh = [(a, c_, 0, 4.05) for a, c_ in shops] + [g.hole(u, 1.15, .9, 1.75) for u in small] + [(u - .55, u + .55, 0, 2.62) for u in arch]
    g.wall(B, ue, e - cu, 0, 7.5, [h for h in gh if h[0] > ue] + holes); g.wall(B, 0, ue, 0, 5.2, [h for h in gh if h[0] < ue]); out = [(ue, HP), (e - 2.6, HP), (e - 2.25, HC - .42), (e - 2., HC - .12), (e - 1.75, HC), (e - cu, HC)]; g.prof(B, out, 7.5); cop(g, out); cop(g, [(0, 5.2), (ue, 5.2)])
    for i, u in enumerate(P2): v = i in (0, 1, 2, 3, 4, 5, 6, 7, 10, 13); g.box(u - (.2 if i else 0), u + (.2 if i else .4), -.1, .1, 0 if v else H1, 7.3 if i % 3 != 1 and i else HP + .05, B, 0)
    for i in (4, 7, 10, 13): g.box(P2[i] - .26, P2[i] + .26, -.32, .13, HP - .1, HP + .42, B, .01); g.box(P2[i] - .3, P2[i] + .3, -.36, .17, HP + .42, HP + .53, 'l8rock', .02); snow_slab(col, g.T(P2[i], -.1, HP + .53), .6, .5, .12, .08, i)
    for u in (0, ue - 6.25, ue - .2): g.box(max(0, u - .25), u + .25, -.1, .1, 0, 5.0, B, 0)
    PS = [(u - .2, u + .2) for u in P2][::-1]; [corbel(g, a[1], c_[0], 6.86, out=.06) or corbel(g, a[1], c_[0], 4.14, out=.06) for a, c_ in zip(PS, PS[1:])]; [g.box(ue, e - 2.4, -.1, q, z0, z1, B, .004) for q, z0, z1 in ((.045, 7.98, 8.04), (.075, 8.07, 8.13))]; diamonds(g, ue + .6, e - 2.6, 7.68, 'l8mixed')
    course(g, 0, e - cu, H1, H1 + .17, .1, y=.1, snow=.05, L=.8); course(g, ue, e - cu, H2, H2 + .17, .1, y=.1, snow=.05, L=.8)
    for i, u in enumerate(U): sash(g, u, 4.72, ww, 1.98, kind='blind' if i == 0 else 'room' if i in (3, 8) else None)
    for u in small: sash(g, u, 1.15, .9, 1.75, BRN, kind='blind'); course(g, u - .55, u + .55, 1.0, 1.14, .06, L=2)
    for u in arch: door(g, u, .92, 2.2, transom=.36); course(g, u - .8, u + .8, 2.62, 2.84, .07, L=2); g.ring('l8mixed', u - .55, u + .55, 2.86, .5, .2, .03, 11); g.box(u - .5, u + .5, -.01, .012, 2.86, 3.1, 'l8mixed', 0)
    for i, (a, c_) in enumerate(shops):
        n = 2 if i == 0 else 3; g.box(a, c_, -.25, .0, 3.62, 4.08, beam); g._ry = 0.; rosettes(g, [a + .22 + (c_ - a - .44) * j / n for j in range(n + 1)], 3.85); course(g, a, c_, .36, .48, .06, y=.02); g.box(a, c_, -.3, 0, 0, .4, B, 0); X_ = g.X
        for j in range(n + 1): u = a + (c_ - a) * j / n; g.box(max(a, u - .06), min(c_, u + .06), -.16, -.04, .48, 3.62, BRN) if i or j in (0, n) else g.box(u - .05, u + .05, -.14, -.04, 2.65, 3.62, BRN)
        g.box(a, c_, -.16, -.04, 2.58, 2.68, BRN); g.box(a, c_, -.16, -.03, .46, .54, BRN); g.b.quad([(X_(a), -.1, .5), (X_(c_), -.1, .5), (X_(c_), -.1, 3.62), (X_(a), -.1, 3.62)], glass()); display(g, a + .04, c_ - .04, .5, 2.6, .75 if i == 0 else .9, y=-.17)
        if i < 2: q(g, a + .05, c_ - .05)
        else: g.box(a, c_, -.3, -.27, 2.6, 3.62, warm(.5), 0)
    banner(g, U[0], 1.8, y=-.03); f.outline([(a, b_ + .2) for a, b_ in [(cu, HC), (1.75, HC), (2.6, HP), (6.3, HP), (7.72, 9.72), (9.15, HP), (15.2, HP), (15.65, HC), (w, HC)]], WW, .24, y=.13); g.outline([(ue, HP + .17), (e - 2.6, HP + .17), (e - 1.75, HC + .17), (e - cu, HC + .17)], WW, .24, y=.13); g.done(); f.done()

# ---- 830 ----
HORSE = [(1.0, .78), (.93, .70), (.84, .74), (.74, .60), (.70, .46), (.86, .30), (.95, .14), (.90, .12), (.78, .28), (.62, .40), (.38, .42), (.30, .34), (.14, .26), (.02, .10), (-.03, .13), (.06, .30), (.16, .42), (.15, .56), (.05, .62), (-.08, .50), (-.06, .60), (.06, .70), (.2, .68), (.42, .66), (.60, .72), (.72, .88), (.80, .97), (.83, .90), (.92, .86)]
def b830(col, z):
    """830 Lincoln, F.M. Light & Sons (1905): leaning shingled front over the sidewalk, yellow sign, rail and bulbs on the roof, horse out front."""
    RD.seed(830); f = F(col, -1, 509, 524, 13.5, z, '830'); w = f.w; zb, zt, yb, yt = 3.1, 5.62, 1.12, .52; blk = (.022, .02, .022); f.shell(5.9, 43, 'cream'); yel = (.86, .50, .02)
    f.wall('red2', 0, w, 2.85, 5.6); L = math.hypot(zt - zb, yb - yt); ny, nz = (zt - zb) / L, (yb - yt) / L; pt = lambda u, t, o=0: (f.X(u), yb + (yt - yb) * t + ny * o, zb + (zt - zb) * t + nz * o)
    f.b.mesh([pt(0, 0), pt(w, 0), pt(w, 1), pt(0, 1)], [(1, 0, 3, 2)], plain((.05, .03, .025), .9)); cl = [(.56, .28, .18), (.42, .22, .15), (.66, .42, .31), (.33, .23, .20), (.54, .36, .28), (.47, .17, .10), (.60, .47, .39)]; sh = [scanmat('dark_wooden_planks', c, scale=.5, bump=.6, keep=.12) for c in cl]; sw, ex = .158, .158; nr = int(L / ex)
    for r in range(nr + 1):                              # hand-cut shingles: bands of diamonds between bands of octagonal butts
        di = r % 8 >= 4
        for i in range(int(w / sw) + 1):
            u = i * sw + (sw / 2 if r % 2 else 0); t = r * ex / L; h = 1.75 * ex / L; hw = sw * .485; j = RD.uniform(0, .006)
            if u - hw < 0 or u + hw > w: continue
            q = [(0, 0), (hw, .42), (hw, 1), (-hw, 1), (-hw, .42)] if di else [(-hw * .5, 0), (hw * .5, 0), (hw, .22), (hw, 1), (-hw, 1), (-hw, .22)]; q = [(a, b) for a, b in q if 1]; tt = [min(1., t + b * h) for a, b in q]
            if min(tt) >= 1: continue
            f.b.mesh([pt(u + a, tb, .026 * (1 - b) + .006 + j) for (a, b), tb in zip(q, tt)], [tuple(range(len(q)))[::-1]], RD.choice(sh))
    P = lambda u0, u1, t0, t1, o0, o1, m: f.b.mesh([pt(u, t, o) for o in (o1, o0) for u, t in ((u0, t0), (u1, t0), (u1, t1), (u0, t1))], [(1, 0, 3, 2), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7)], Mt(m), .006)
    for u in (.05, 3.78, 7.5, 11.25, w - .05): P(u - .035, u + .035, 0, 1, 0, .06, blk)
    P(0, w, -.03, .035, -.02, .07, blk); f.box(-.0, w, -.05, yb + .02, zb - .12, zb - .02, scanmat('dark_wooden_planks', (.06, .05, .045)), 0); f.box(0, w, .0, yt + .1, zt - .02, zt + .14, blk); f.box(-.03, w + .03, -.1, yt + .22, zt + .14, zt + .26, blk); f.dent(blk, .05, w - .05, zt + .0, zt + .13, y=yt + .1, out=.07, step=.2)
    for u in (0, w):                                     # yellow end cheeks with a running horse
        o = .004 if u else -.004; V = [(f.X(u + o), y, zz) for y, zz in ((.0, zb), (yb, zb), (yt, zt), (.0, zt))]; f.b.mesh(V, [(0, 1, 2, 3) if u else (3, 2, 1, 0)], plain(yel, .5)); k = .5; f.b.mesh([(f.X(u + 4 * o), .16 + a * k, 4.05 + b * k) for a, b in HORSE], [tuple(range(len(HORSE)))[::1 if u else -1]], plain((.01, .01, .01), .6))
    # balustrade
    yr = yt + .1; z0 = zt + .26; f.box(0, w, yr - .03, yr + .03, z0 + .52, z0 + .57, blk); f.box(0, w, yr - .02, yr + .02, z0 + .05, z0 + .08, blk)
    for i in range(41): u = .02 + (w - .04) * i / 40; t = .03 if i % 10 == 0 else .013; f.box(u - t, u + t, yr - t, yr + t, z0, z0 + (.62 if i % 10 == 0 else .52), blk, 0); (f.box(u - .024, u + .024, yr - .024, yr + .024, z0 + .2, z0 + .36, blk, .01)) if i % 10 else 0
    for u in (.02, w - .02): f.box(u - .02, u + .02, -.4, yr, z0 + .52, z0 + .57, blk); f.box(u - .02, u + .02, -.4, -.36, z0 - .3, z0 + .52, blk)
    snow_slab(col, f.T(w / 2, yr - .02, z0 + .57), w, .09, .07, .06, 3, .01); snow_slab(col, f.T(w / 2, .28, z0), w - .1, .7, .16, .08, 8, .02); f.outline([(0, zb - .05), (w, zb - .05)], WW, .2, .021, y=yb + .09); f.outline([(0, zt + .1), (w, zt + .1)], WW, .2, .021, y=yt + .27); icicles(col, f.P(0, yb + .03, zb - .1), f.P(w, yb + .03, zb - .1), 2.5, .22)
    # big yellow sign
    su, sz, sw_, sh_ = 5.6, 4.32, 2.85, 1.72; ys = 1.04; f.board(su, sz, sw_, sh_, yel, y=ys, t=.09, edge=(.75, .42, .02)); ink = (.012, .01, .01); f.text(su + .12, sz + .5, 'F.M. Light', .47, 'old', ink, y=ys + .004, ext=.006); f.text(su + .22, sz + .04, '& Sons', .47, 'old', ink, y=ys + .004, ext=.006); f.text(su, sz - .42, "Outfittin' the West", .2, 'old', ink, y=ys + .004, ext=.004); f.text(su, sz - .66, 'since 1905', .17, 'old', ink, y=ys + .004, ext=.004); k = .5; f.b.mesh([(f.X(su - 1.32 + a * k), ys + .006, sz - .22 + b * k) for a, b in HORSE], [tuple(range(len(HORSE)))], plain((.012, .01, .01), .6)); [f.box(su + a - .04, su + a + .04, .5, ys - .08, sz - .1, sz, blk, 0) for a in (-1.1, 1.1)]
    for a in (-.8, .8): f.box(su + a - .012, su + a + .012, .5, ys + .5, sz + 1.2, sz + 1.225, blk, 0); f.box(su + a - .09, su + a + .09, ys + .4, ys + .55, sz + 1.12, sz + 1.2, blk); L_ = light(col, f.P(su + a, ys + .48, sz + 1.1), 30, .1, (1, .8, .55), 'SPOT', f.M.to_3x3().to_4x4() @ Matrix.Rotation(math.radians(-24), 4, 'X')); L_.data.spot_size = 1.7; L_.data.spot_blend = .7
    # shop front in the shade of the overhang
    dk = (.05, .035, .03); f.box(.0, w, -.3, .03, 2.72, zb - .1, dk); f.store(.5, w - .5, 2.75, [2.9, -3.0, 2.7, 2.7, 2.7], dk, 'ledge', 'west', bz=.5, tz=.45, rec=1.7, mull=2.8, door=(.30, .13, .05))
    for a, c in ((0, .5), (w - .5, w)):
        f.box(a, c, -.3, .02, 0, 2.75, dk)
        for r in range(16):
            for i in range(3): u = a + .1 + i * .15 + (.05 if r % 2 else 0); f.b.mesh([(f.X(u + x), .045 - .012 * q / .2, .15 + r * .16 + q) for x, q in ((-.035, 0), (.035, 0), (.073, .05), (.073, .2), (-.073, .2), (-.073, .05))], [(5, 4, 3, 2, 1, 0)], RD.choice(sh))
    for u in (3.4, 6.4, 9.1, 11.8): f.box(u - .06, u + .06, -.12, .02, 0, 2.75, dk); f.box(u - .085, u + .085, -.14, .05, 0, .3, dk)
    for u in (1.8, 4.9, 7.8, 10.5, 13.1): bulbs(col, [f.P(u, .55, zb - .15)], [(1, .72, .42)], .05); light(col, f.P(u, .55, zb - .2), 30, .12, (1, .7, .42))
    for u in (3.9, 12.6): pawn(f, u, 2.58, .8, .52, 'F.M. Light', '& Sons  1905', (.70, .38, .04), (.03, .015, .01), (.35, .18, .03), y=(.18, .98), font='old', size=.17)
    # Lightning, the life-size horse on his wheeled deck
    horse(f, 9.6, 3.0); f.done()
def horse(f, u, y):
    """Lightning, the shop's life-size painted horse: bay with white stockings and a blaze, on a wheeled steel deck, facing down the street."""
    from hero import sculpt, cone, smin; import numpy as np
    def body(p):
        d = cone(p, (0, -.52, 1.24), (0, .0, 1.17), .30, .31, (.86, 1, 1)); d = smin(d, cone(p, (0, 0, 1.17), (0, .46, 1.2), .31, .29, (.82, 1, 1.05)), .1); d = smin(d, cone(p, (0, -.68, 1.3), (0, -.45, 1.32), .25, .22), .12); d = smin(d, cone(p, (0, .2, 1.42), (0, .46, 1.44), .08, .12), .14)
        d = smin(d, cone(p, (0, .52, 1.30), (0, .98, 1.84), .25, .125, (.60, 1, 1)), .12); d = smin(d, cone(p, (0, .98, 1.93), (0, 1.17, 1.80), .115, .115, (.78, 1, 1)), .07); d = smin(d, cone(p, (0, 1.12, 1.85), (0, 1.36, 1.60), .108, .082, (.78, 1, 1)), .05); d = smin(d, cone(p, (0, 1.06, 1.80), (0, 1.16, 1.70), .10, .085, (.7, 1, 1)), .05); d = smin(d, cone(p, (0, 1.37, 1.58), (0, 1.42, 1.53), .082, .078, (.85, 1, 1)), .05)
        for s in (-1, 1):
            d = smin(d, cone(p, (s * .05, .95, 2.0), (s * .075, .97, 2.10), .034, .024, (1, .6, 1)), .02); d = smin(d, cone(p, (s * .075, .97, 2.10), (s * .07, .985, 2.17), .024, .006, (1, .6, 1)), .02); d = smin(d, cone(p, (s * .075, 1.12, 1.90), (s * .072, 1.16, 1.87), .03, .026), .03)
            g = -.05 if s < 0 else .06; d = smin(d, cone(p, (s * .13, -.64, 1.18), (s * .17, -.56, .84), .23, .125, (.75, 1, 1)), .1); L = cone(p, (s * .17, -.56, .84), (s * .16, -.86 + g, .56), .12, .058)
            for a, b, r0, r1 in (((s * .16, -.86 + g, .56), (s * .16, -.80 + g, .19), .056, .038), ((s * .16, -.80 + g, .19), (s * .16, -.74 + g, .08), .045, .05), ((s * .16, -.75 + g, .07), (s * .16, -.71 + g, .02), .052, .062)): L = smin(L, cone(p, a, b, r0, r1), .025)
            d = smin(d, L, .06); g = .07 if s < 0 else -.02; d = smin(d, cone(p, (s * .13, .46, 1.18), (s * .165, .38, .84), .19, .10, (.72, 1, 1)), .09); L = cone(p, (s * .165, .38, .86), (s * .155, .41 + g, .52), .095, .056)
            for a, b, r0, r1 in (((s * .155, .41 + g, .52), (s * .155, .40 + g, .19), .052, .036), ((s * .155, .40 + g, .19), (s * .155, .46 + g, .08), .042, .05), ((s * .155, .45 + g, .07), (s * .155, .48 + g, .02), .052, .062)): L = smin(L, cone(p, a, b, r0, r1), .025)
            d = smin(d, L, .05)
        return np.maximum(d, .0 - p[..., 2])
    def coat(N):
        g = N.n('TexCoord').outputs['Object']; s = N.n('SeparateXYZ', Vector=g); z = N.m('ADD', s.outputs[2], N.m('MULTIPLY', N.m('SUBTRACT', N.noise(11, 3, .6, g), .5), .10)); c = N.mix(N.noise(2.2, 4, .6, g), (.085, .024, .011, 1), (.19, .055, .022, 1)); c = N.mix(N.step(z, .50, .47), c, (.62, .56, .48, 1)); c = N.mix(N.step(s.outputs[2], .10, .085), c, (.05, .035, .025, 1))
        bl = N.m('MULTIPLY', N.m('MULTIPLY', N.step(N.m('ABSOLUTE', s.outputs[0]), .035, .022), N.step(s.outputs[1], 1.12, 1.16)), N.step(N.m('ADD', s.outputs[2], s.outputs[1]), 3.02, 3.05)); c = N.mix(bl, c, (.68, .62, .54, 1)); N.out(snow_layer(N, principled(N, Base_Color=c, Roughness=.32, Coat_Weight=.35, Normal=N.n('Bump', Strength=.25, Distance=.004, Height=N.noise(45, 4, .6, g)).outputs[0]), .93, .10))
    M = f.T(u, y, .27) @ Matrix.Rotation(-PI / 2, 4, 'Z'); P = []; jet = plain((.022, .014, .010), .5); cream, strap = plain((.62, .46, .22), .55), plain((.05, .02, .012), .45); lo, hi = (-.45, -1.15, -.01), (.45, 1.6, 2.2); P.append(sculpt('horse', body, lo, hi, .021, mat('l8horse', coat), f.col, 3))
    slab = lambda pt, n, w, o: (lambda p: np.maximum(body(p) - o, np.abs((p - np.array(pt)) @ np.array(n)) - w)); P += [sculpt('collar', slab((0, .60, 1.35), (0, .80, .60), .055, .035), (-.4, .1, .8), (.4, 1.1, 1.9), .021, cream, f.col, 1), sculpt('girth', lambda p: np.maximum(np.minimum(slab((0, .16, 1.2), (0, 1, 0), .035, .016)(p), np.maximum(body(p) - .014, np.maximum(np.abs(p[..., 2] - 1.22) - .025, np.abs(p[..., 1] + .2) - .72))), .82 - p[..., 2]), (-.4, -1.05, .8), (.4, .6, 1.7), .021, strap, f.col, 1)]
    P.append(sculpt('mane', lambda p: smin(smin(np.minimum.reduce([cone(p, (.03, .30 + .1 * i, 1.55 + .073 * i), (.13 - .004 * i, .24 + .085 * i, 1.36 + .073 * i), .035, .018, (.8, 1.2, 1)) for i in range(8)]), cone(p, (0, .30, 1.53), (0, .98, 2.03), .03, .035), .04), cone(p, (0, 1.0, 2.03), (0, 1.2, 1.88), .04, .02), .04), (-.2, .05, 1.2), (.25, 1.3, 2.15), .018, jet, f.col, 1)); P.append(sculpt('tail', lambda p: smin(cone(p, (0, -.88, 1.40), (0, -1.0, 1.12), .05, .075), smin(cone(p, (0, -1.0, 1.12), (.01, -1.02, .72), .078, .07), cone(p, (.01, -1.02, .72), (.02, -.98, .42), .068, .022), .05), .05), (-.15, -1.14, .35), (.15, -.78, 1.5), .018, jet, f.col, 1))
    for o in P: o.matrix_world = M
    for s in (-1, 1): bulb = M @ Vector((s * .092, 1.145, 1.875)); q = f.M.inverted() @ bulb; V = [q + .017 * Vector((math.sin(PI * j / 5) * math.cos(PI * i / 4), math.sin(PI * j / 5) * math.sin(PI * i / 4), math.cos(PI * j / 5))) for j in range(6) for i in range(8)]; f.b.mesh(V, [(j * 8 + i, j * 8 + 8 + i, j * 8 + 8 + (i + 1) % 8, j * 8 + (i + 1) % 8) for j in range(5) for i in range(8)], plain((.01, .008, .006), .05, coat=1.))
    st = plain((.05, .05, .055), .45, .6); f.box(u - 1.2, u + 1.2, y - .5, y + .5, .19, .25, st); f.box(u - 1.24, u + 1.24, y - .54, y + .54, .16, .215, st); snow_slab(f.col, f.T(u, y, .245), 2.36, .96, .05, .05, 3, .0)
    for a in (-1.05, 1.05):
        for b in (-.42, .42): V = [(f.X(u + a) + .075 * math.cos(k * PI / 6), y + b + e, .08 + .075 * math.sin(k * PI / 6)) for e in (-.02, .02) for k in range(12)]; f.b.mesh(V, [tuple(range(12)), tuple(range(23, 11, -1))] + [(k, 12 + k, 12 + (k + 1) % 12, (k + 1) % 12) for k in range(12)], plain((.03, .03, .03), .6))

# ---- 828 ----
def b828(col, z):
    """828 Lincoln, Allen's Clothing (1915): blond Flemish brick with dark headers, shingled pent roof, dark sign with white letters."""
    RD.seed(828); f = F(col, -1, 524, 532.1, 13.4, z, '828'); w, h = f.w, 6.5; f.shell(h, 38, 'cream'); gy = (.23, .22, .19); win_ = [(1.72, 3.62, 1.42, 1.92), (4.0, 4.42, 1.36, 1.05), (6.32, 3.62, 1.3, 1.92)]; f.wall('l8flemish', 0, w, 2.6, h, [f.hole(u, a, b, c) for u, a, b, c in win_]); dk = 'red2'
    for u, a, b, c in win_: f.box(u - b / 2 - .11, u - b / 2, -.05, .012, a, a + c, dk, 0); f.box(u + b / 2, u + b / 2 + .11, -.05, .012, a, a + c, dk, 0); f.box(u - b / 2 - .11, u + b / 2 + .11, -.05, .015, a + c, a + c + .13, dk, 0); f.box(u - b / 2 - .08, u + b / 2 + .08, -.12, .07, a - .09, a, (.34, .38, .40))
    sash(f, 1.72, 3.62, 1.42, 1.92, gy, kind='room'); sash(f, 4.0, 4.42, 1.36, 1.05, gy, 2, None, kind='blind'); sash(f, 6.32, 3.62, 1.3, 1.92, gy, kind='room')
    f.box(0, w, -.1, .035, h - .2, h - .12, dk, .004); f.box(0, w, -.1, .05, h - .1, h, dk, .004); cope_ = [(0, h), (w, h)]; f.cope('red2', cope_, .1, .05)
    for u in (.28, 2.9, 5.3, w - .28): f.box(u - .17, u + .17, -.36, .07, h + .04, h + .26, 'red2', .02); f.box(u - .11, u + .11, -.33, .05, h + .26, h + .36, 'red2', .03); ball(f, u, -.13, h + .4, .12, Mt('red2')); snow_slab(col, f.T(u, -.13, h + .33), .3, .3, .16, .06, u)
    f.box(2.42, 5.62, -.02, .1, 3.62, 4.38, scanmat('dark_wooden_planks', (.10, .05, .03), keep=.2), .01); f.box(2.8, 5.24, .1, .13, 3.68, 4.32, (.035, .022, .018)); f.text(4.02, 4.1, "ALLEN'S", .52, 'deco', (.92, .9, .84), y=.135, em=.12); f.text(4.02, 3.79, 'CLOTHING', .22, 'sans', (.92, .9, .84), y=.135, em=.12); [f.goose(u, 4.42, 20) for u in (3.1, 4.95)]
    f.awn(0, w, 3.56, .72, 1.2, 'l8shingle', .27, snow=0); snow_slab(col, f.T(w / 2, .36, 3.36) @ Matrix.Rotation(math.atan2(.72, 1.2), 4, 'X'), w - .04, .78, .10, .07, 5, .02); icicles(col, f.P(0, 1.22, 2.57), f.P(w, 1.22, 2.57), 3, .3); f.box(0, w, 0, 1.18, 2.53, 2.56, (.62, .58, .5), 0); f.box(0, w, 1.17, 1.22, 2.55, 2.86, (.20, .15, .12)); f.outline([(0.05, 2.6), (w - .05, 2.6)], WW, .2, .02, y=1.26)
    # shop level
    st = 'ledge'; bur = (.24, .04, .045); sage = (.42, .47, .40); wall = scanmat('dark_wooden_planks', (.3, .2, .13)); f.box(0, w, -.3, 0, 2.5, 2.75, (.14, .1, .08), 0); f.box(0, .22, -.3, 0, 0, 2.5, bur); f.box(0, 2.0, -.35, .04, 0, .92, st, .02); f.box(.22, 2.0, -.06, .02, .92, 1.0, (.05, .05, .05)); [f.box(u, u + .07, -.06, .02, .92, 2.5, (.05, .05, .05)) for u in (.2, 1.93)]; f.b.quad([(f.X(.22), -.02, .95), (f.X(1.98), -.02, .95), (f.X(1.98), -.02, 2.5), (f.X(.22), -.02, 2.5)], glass())
    f.b.quad([(f.X(2.0), -.02, .9), (f.X(2.0), -2.0, .9), (f.X(2.0), -2.0, 2.5), (f.X(2.0), -.02, 2.5)], glass()); f.box(1.94, 2.0, -2.0, -.3, 0, .9, st, 0); stock(f, f.X(1.9), f.X(.24), .95, 2.5, 'west')
    fl = scanmat('stone_brick_wall_001', (.3, .28, .26)); f.box(2.0, 7.9, -2.0, 0, -.1, .015, fl, 0); X = f.X; f.b.quad([(X(2.0), -2.0, .1), (X(5.85), -2.0, .1), (X(5.85), -2.0, 2.5), (X(2.0), -2.0, 2.5)], glass()); [f.box(u - .035, u + .035, -2.04, -1.96, 0, 2.5, (.42, .43, .44)) for u in (2.03, 3.3, 4.35, 5.82)]; f.box(3.3, 4.35, -2.04, -1.96, 2.12, 2.2, (.42, .43, .44)); f.box(2.0, 5.85, -2.04, -1.96, 0, .1, (.42, .43, .44)); street.wreath(col, f.M @ TRS(X(3.82), -1.9, 1.6, PI), .24)
    f.box(2.0, 5.85, -5.2, -5.1, 0, 2.6, wall, 0); f.box(2.0, 2.04, -5.1, -3.5, 0, 2.6, wall, 0); f.box(5.81, 5.85, -5.1, -2.0, 0, 2.6, wall, 0); f.box(2.0, 5.85, -5.1, -2.0, -.02, .0, wall, 0); f.box(0, w, -5.1, 0, 2.55, 2.6, (.5, .45, .38), 0)
    for yy, uu, hh in ((-4.8, (2.2, 5.6), 2.2), (-4.75, (2.2, 5.6), 1.25), (-3.15, (2.3, 3.2), 1.45), (-3.0, (4.5, 5.6), 1.45)): rail(f.b, f.X(uu[1]), f.X(uu[0]), yy, hh); [limb(f.b, [(f.X(q), yy, hh, .016), (f.X(q), yy, .0, .016)], plain((.05, .05, .05), .4, .8), 8) for q in uu]
    for i in range(2): dummy(f.b, f.X(3.0 + 2.05 * i), -2.5, 0., 1.08)
    light(col, f.P(3.9, -3.6, 2.45), 190, 2.2, (1, .66, .36), sy=1.6); light(col, f.P(3.9, -1.0, 2.42), 30, .8, (1, .68, .4))
    f.box(5.85, 6.68, -.6, .02, 0, 2.5, sage); f.box(5.82, 6.7, -.62, .06, 0, .92, st, .02); f.box(5.8, 5.86, -2.0, -.6, 0, 2.5, bur, 0); f.board(6.26, 1.75, .5, .95, (.12, .05, .035), 'arch', y=.06, edge=(.4, .3, .18)); f.text(6.26, 1.6, 'STUDIO', .11, 'serif', (.85, .78, .6), y=.064, ext=.003, em=.2); f.text(6.26, 1.45, 'UPSTAIRS', .08, 'serif', (.85, .78, .6), y=.064, ext=.003, em=.2)
    f.box(6.62, 6.68, -1.7, -.6, 0, 2.5, sage, 0); f.box(7.86, w, -1.7, .02, 0, 2.5, 'l8amber', 0); f.box(6.6, 7.9, -1.95, -1.9, 0, 2.5, sage, 0); g = f; door(f, 7.25, .85, 2.1, y=-1.72, color=(.32, .15, .06), kick=.9, wreath=False); light(col, f.P(7.25, -.8, 2.42), 14, .2, (1, .68, .4)); f.done()

# ---- 824, 822 ----
def rowlock(f, u0, u1, z, m, h=.2, y=0, out=.03, ends=True):
    """Soldier course between two thin header rows."""
    n = max(1, round((u1 - u0) / .072)); st = (u1 - u0) / n; [f.box(u0 + st * i + .004, u0 + st * (i + 1) - .004, y - .04, y + out, z, z + h, m, .003) for i in range(n)]
    for q in (z - .055, z + h + .008) if ends else (): f.box(u0, u1, y - .04, y + out * .6, q, q + .047, m, .003)
def b824(col, z):
    """824 Lincoln, the old creamery (1913): plain amber brick with soldier-course bands. Moose Mountain Trading."""
    RD.seed(824); f = F(col, -1, 532.1, 539.8, 13.2, z, '824'); w, h, b = f.w, 5.4, 'l8amber'; f.shell(h, 33.5, 'red2'); a, c, zt = .62, w - .62, 2.72; f.wall(b, 0, w, 0, h, [(a, c, 0, zt)]); rowlock(f, .05, w - .05, 2.8, b); rowlock(f, .05, w - .05, 4.86, b); f.box(0, w, -.3, .06, h - .02, h + .06, (.14, .10, .08)); f.cope((.14, .10, .08), [(0, h + .04), (w, h + .04)], .05, .06)
    f.store(a, c, zt, [2.35, -1.75, 2.35], (.085, .055, .04), b, 'clothes', bz=.62, tz=.4, mull=2.6, door=(.30, .13, .05)); [rowlock(f, p, q, .58, b, .1, y=-.0, out=.05, ends=False) for p, q in ((a, a + 2.35 * .998), (c - 2.35 * .998, c))]
    green, gold = (.03, .075, .05), (.86, .62, .28); f.board(w / 2, 4.02, 2.5, 1.12, green, 'oval', y=.09, edge=(.55, .38, .16)); f.text(w / 2, 4.2, 'Moose Mountain', .29, 'west', gold, y=.095, em=.15); f.text(w / 2, 3.83, 'Trading Co.', .25, 'west', gold, y=.095, em=.15); [f.goose(u, 4.72) for u in (w / 2 - .75, w / 2 + .75)]
    f.text(2.0, .92, 'MOOSE MOUNTAIN TRADING', .115, 'sans', (.92, .88, .78), y=-.07, ext=.002, em=.3); f.outline([(.05, h + .08), (w - .05, h + .08)], WW, .22, y=.1); f.done()
def b822(col, z):
    """822 Lincoln (mid-century brick front): round-arched gable with stone coping. Lucchese boots."""
    RD.seed(822); f = F(col, -1, 539.8, 547.5, 13.2, z, '822'); w, h, b = f.w, 5.5, 'l8mixed'; f.shell(h, 33.5, 'red2'); a, c, zt = .6, w - .6, 2.75; f.wall(b, 0, w, 0, h - .02, [(a, c, 0, zt)]); g0, g1, rs = 1.42, w - 1.42, 1.28; p = [(u, q) for u, q, _ in f.arc(g0, g1, h, rs, 18)]; f.prof(b, p, h - .06)
    sd = .55; f.box(g0 - sd, g0 + .02, -.3, .03, h - .1, h + .26, b, 0); f.box(g1 - .02, g1 + sd, -.3, .03, h - .1, h + .26, b, 0); [cop(f, [(q, h + .26), (q + sd, h + .26)], .1, .06) for q in (g0 - sd, g1)]
    voussoirs(f, g0, g1, h, rs, .2, .06, 15, y=.02); n = 18; f.b.mesh([(f.X(u + .2 * math.sin(t)), yy, q + .2 * math.cos(t)) for yy in (.02, -.32) for u, q, t in f.arc(g0, g1, h, rs, n)], [(i, n + 1 + i, n + 2 + i, i + 1) for i in range(n)], Mt('l8rock'))
    for (u0, za, t0), (u1, zb, t1) in zip(*(lambda q: (q, q[1:]))(f.arc(g0, g1, h, rs, 10))): L = math.hypot(u1 - u0, zb - za) * 1.09; t = (t0 + t1) / 2; abs(t) < 1.15 and snow_slab(col, f.T((u0 + u1) / 2 + .2 * math.sin(t), -.15, (za + zb) / 2 + .2 * math.cos(t)) @ Matrix.Rotation(t, 4, 'Y'), L, .36, .13 * math.cos(t) + .03, .07, 6, .02)
    [f.cope((.12, .1, .09), [q, r], .06, .06) for q, r in (((0, h - .02), (g0 - sd, h - .02)), ((g1 + sd, h - .02), (w, h - .02)))]; [rowlock(f, q, r, h - .32, b, .22) for q, r in ((.05, g0 - sd), (g1 + sd, w - .05))]
    f.store(a, c, zt, [2.4, -1.7, 2.4], (.06, .04, .032), b, 'west', bz=.66, tz=0, mull=2.6, door=(.22, .09, .04)); [rowlock(f, q, r, .62, b, .1, out=.05, ends=False) for q, r in ((a, a + 2.39), (c - 2.39, c))]; rowlock(f, a, c, zt + .02, b, .2, out=.02, ends=False)
    f.board(w / 2, 4.28, 3.1, .82, (.035, .022, .018), y=.1, edge=(.55, .38, .17)); f.text(w / 2, 4.36, 'LUCCHESE', .5, 'serif', (.88, .68, .36), y=.105, em=.2); f.text(w / 2, 4.02, 'B O O T M A K E R', .15, 'serif', (.88, .68, .36), y=.105, em=.2); [f.goose(u, 4.86) for u in (w / 2 - 1.05, w / 2, w / 2 + 1.05)]; f.outline([(q, r + .22) for q, r in p], WW, .22, y=.1); street.wreath(col, f.M @ TRS(f.X(w / 2), .1, 5.98, PI), .34); f.done()

# ---- 818 ----
def b818(col, z):
    """818 Lincoln, Schaffnit Building (1909): rock-faced sandstone over a golden timber folding front. Now Besame."""
    RD.seed(818); f = F(col, -1, 547.5, 555.2, 13.1, z, '818'); w, h = f.w, 6.5; f.shell(h, 33, 'red'); p = .5; st = scanmat('white_stucco', (.38, .325, .235), scale=.7, bump=1., dist=.014, keep=.1); f.wall(st, 0, w, 0, h, [(p, w - p, 0, 4.62)], y=-.05); q = 0
    while q < h - .1:                                    # coursed quarry blocks
        k = min(.305, h - q); [rock(f, a + .004, c - .004, q + .003, q + k - .003, .12, st, back=.05) for a, c in ((0, p), (w - p, w))]
        if q > 4.55: course(f, p, w - p, q + .003, q + k - .003, .13, .95, st)
        q += .305
    f.cope('l8rock', [(0, h), (w, h)], .09, .05); red = (.40, .07, .035); f.box(p, w - p, -.3, .03, 4.28, 4.6, red); wd = 'l8fir'; L = [(.8, 1.84), (2.06, 3.08), (3.5, 4.45), (4.7, 5.66), (6.3, 6.96)]; X = f.X
    f.box(p, w - p, -.12, .05, 4.12, 4.28, 'l8firh'); f.box(p, w - p, -.12, .06, 2.84, 3.04, 'l8firh'); f.box(p, w - p, -.12, .036, 2.56, 2.84, 'l8firh'); e = p
    for a, c in L + [(w - p, w)]: [f.box(q0 + .002, q1 - .002, -.115, .03, z0, z1, wd) for q0, q1 in ([(e, (e + a) / 2), ((e + a) / 2, a)] if a - e > .3 else [(e, a)]) for z0, z1 in ((0, 2.56), (3.04, 4.12))]; e = c
    for a, c in L: f.b.quad([(X(a), -.05, 3.04), (X(c), -.05, 3.04), (X(c), -.05, 4.12), (X(a), -.05, 4.12)], glass()); [f.box(q - .025, q + .025, -.08, -.01, 3.04, 4.12, wd) for q in (a + .025, c - .025)]
    for a, c in L[:4]: f.b.quad([(X(a), -.05, .4), (X(c), -.05, .4), (X(c), -.05, 2.56), (X(a), -.05, 2.56)], glass()); f.box(a, c, -.09, .0, 0, .42, wd); [f.box(q - .05, q + .05, -.09, .0, .42, 2.46, wd) for q in (a + .05, c - .05)]; f.box(a, c, -.09, .0, 2.46, 2.56, wd); f.box(a + .1, c - .1, .02, .035, 1.0, 1.02, plain((.04, .04, .04), .4, .8), 0)
    f.b.quad([(X(6.22), -.85, 2.8), (X(7.05), -.85, 2.8), (X(7.05), -.85, 4.2), (X(6.22), -.85, 4.2)], warm(.6)); f.box(6.2, 7.1, -.85, -.12, 2.75, 2.8, wd, 0)
    door(f, (L[4][0] + L[4][1]) / 2, .66 * .92, 2.4, y=-.35, color=(.34, .15, .05), glow_=1.1); [f.box(q, q + .04, -.4, -.05, 0, 2.56, wd) for q in (6.26, 6.96)]
    stock(f, X(6.2), X(p + .05), .5, 4.2, 'bar'); f.box(p, w - p, -.3, -.1, 0, .05, (.2, .12, .07), 0); snow_slab(col, f.T(w / 2, .05, 4.6), w - 2 * p, .06, .04, .06, 3, .0); f.outline([(p, 4.2), (w - p, 4.2)], WW, .16, y=.09)
    f.board(w / 2 + .08, 5.0, 3.15, .72, (.045, .05, .05), y=.17, edge=(.62, .43, .18), t=.12); f.text(w / 2 + .08, 5.02, 'Besame', .66, 'lob', (1, .74, .36), y=.175, em=.35); [f.goose(u, 6.12, 30) for u in (2.3, 4.0, 5.65)]; f.done()

# ---- 810, 802 ----
def frieze(f, u0, u1, z, big=False, m='l8buff'):
    """Corbel table in blond brick: dentils, stepped courses, dentils, rock-faced shelf."""
    o = .02; R_ = lambda a, c, k: f.box(u0 - k * .5, u1 + k * .5, -.05, k, a, c, m, .004)
    if big: f.dent('l8red', u0, u1, z - .3, z - .06, out=.07, step=.33, fill=.42); f.dent('l8red', u0, u1, z - .16, z - .0, out=.12, step=.33, fill=.42)
    R_(z, z + .065, .04); f.dent(m, u0, u1, z + .065, z + .13, out=.05, step=.15); R_(z + .13, z + .16, .05); f.dent(m, u0, u1, z + .16, z + .25, out=.08, step=.15); [R_(z + .25 + .065 * i, z + .25 + .065 * i + .056, .09 + .025 * i) for i in range(4)]; f.dent(m, u0 - .08, u1 + .08, z + .51, z + .6, out=.18, step=.15); course(f, u0 - .12, u1 + .12, z + .6, z + .76, .1, 1.1, y=.17, snow=.09)
def arcade(f, cs, r, zs, wall, z1, sh, holes=()):
    """Row of stone arches on squared piers; returns nothing, fills nothing."""
    f.wall(wall, 0, f.w, 0, z1, [(c - r, c + r, 0, zs + r * .99, r * .99) for c in cs] + list(holes)); ed = sorted([(c - r, c + r) for c in cs]); [voussoirs(f, a, c, zs, r * .99, sh, .07, 9) for a, c in ed]
def pier(f, a, c, zs, out=.05):
    z = 0
    while z < zs - .2: k = min(RD.uniform(.42, .7), zs - .17 - z); k = zs - .17 - z if zs - .17 - z - k < .2 else k; rock(f, a, c, z + .003, z + k - .003, out, back=.25); z += k
    f.box(a - .05, c + .05, -.25, .1, zs - .17, zs + .02, 'stonetrim', .012); f.box(a - .03, c + .03, -.25, .07, zs - .21, zs - .17, 'stonetrim', .01)
def b810(col, z):
    """810 Lincoln, E.O. Furlong Building (1920): five sandstone arches with etched fanlights, copper-hooded oriels, corbelled red brick top. Steamboat Trading Company."""
    RD.seed(810); f = F(col, -1, 555.2, 570.3, 12.9, z, '810'); w, h = f.w, 10.25; f.shell(h, 43.5, 'l8rubble'); pr, zs, r = .5, 3.0, 1.12; pit = (w - 2 * pr - .36) / 5; cs = [pr + .18 + pit * (i + .5) for i in range(5)]; OR = [3.05, w / 2, w - 3.05]; ow = 2.75
    arcade(f, cs, r, zs, 'l8buff', 8.12, .33, [(u - ow / 2 + .1, u + ow / 2 - .1, 5.95, 7.9) for u in OR]); f.wall('l8red', 0, w, 8.12, h); [f.box(a, c, -.32, .035, 0, h - .004, 'l8red', 0) for a, c in ((-.006, pr), (w - pr, w + .006))]
    ed = [pr] + [q for c in cs for q in (c - r, c + r)] + [w - pr]; [pier(f, a + .005, c - .005, zs) for a, c in zip(ed[::2], ed[1::2])]; seg = [(pr, OR[0] - ow / 2)] + [(OR[i] + ow / 2, OR[i + 1] - ow / 2) for i in (0, 1)] + [(OR[2] + ow / 2, w - pr)]
    course(f, pr, w - pr, 5.68, 5.83, .06, 1.0); [course(f, a, c, 7.84, 8.1, .07, 1.0) for a, c in seg]; f.box(w / 2 - .85, w / 2 + .85, -.05, .025, 4.98, 5.38, 'concrete'); f.text(w / 2, 5.18, 'E. O. FURLONG', .22, 'serif', (.16, .14, .12), y=.026, ext=.003)
    frieze(f, pr + .06, w - pr - .06, 8.86, True); f.dent('l8red', .05, w - .05, 9.92, 10.05, out=.07, step=.2); f.box(0, w, -.1, .09, 10.06, 10.14, 'l8red', .004); f.cope('concrete', [(0, h - .08), (w, h - .08)], .14, .13)
    # oriels: white casements in a timber box, seamed copper hood
    cu = plain((.42, .15, .08), .42, .55, bump=.02); wh = (.80, .79, .75); tim = scanmat('dark_wooden_planks', (.20, .09, .05)); X = f.X; oy = .42
    for n, u in enumerate(OR):
        a, c = u - ow / 2, u + ow / 2; z0, z1 = 5.72, 7.72; f.box(a, c, -.1, oy + .04, z0, z0 + .12, tim); f.box(a, c, -.1, oy, z1, z1 + .1, tim); f.box(a, a + .07, -.1, oy, z0, z1, tim); f.box(c - .07, c, -.1, oy, z0, z1, tim); m = Mt(wh); W5 = (c - a - .16) / 5
        for i in range(6): q = a + .08 + W5 * i; f.box(q - .05, q + .05, oy - .1, oy + (.03 if i in (0, 5) else .015), z0 + .12, z1, m)
        for i in range(5): q = a + .08 + W5 * i; f.box(q + .05, q + W5 - .05, oy - .08, oy - .02, z0 + .12, z0 + .2, m, .004); f.box(q + .05, q + W5 - .05, oy - .08, oy - .02, z1 - .08, z1, m, .004)
        f.b.quad([(X(a), oy - .05, z0 + .12), (X(c), oy - .05, z0 + .12), (X(c), oy - .05, z1), (X(a), oy - .05, z1)], glass()); kd = ('room', 'blind', 'room')[n]
        for i in range(5):                               # curtain panels gathered at each mullion
            q = a + .08 + W5 * i
            for g0, g1 in ((q + .04, q + W5 * (.3 if kd == 'room' else 1)), (q + W5 * .75, q + W5 - .04)) if kd == 'room' else ((q, q + W5),): V = [(X(g0 + (g1 - g0) * k / 8), oy - .15 + .02 * math.sin(k * 2.1), zz) for k in range(9) for zz in (z0 + .12, z1)]; f.b.mesh(V, [(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1) for k in range(8)], mat('l8drape2', lambda N: N.out(N.n('MixShader', i0=.6, i1=N.n('BsdfDiffuse', Color=(.8, .76, .68, 1)), i2=N.n('BsdfTranslucent', Color=(.8, .74, .62, 1))))))
        rm = plain((.55, .44, .32), .9); f.box(a - .2, c + .2, -2.3, -2.25, z0 - .2, z1 + .4, rm, 0); f.box(a - .2, c + .2, -2.25, -.3, z1 + .3, z1 + .34, rm, 0); f.box(a - .2, a - .16, -2.25, -.3, z0 - .2, z1 + .3, rm, 0); f.box(c + .16, c + .2, -2.25, -.3, z0 - .2, z1 + .3, rm, 0); f.box(a - .2, c + .2, -2.25, -.1, z0 - .2, z0 + .02, rm, 0); light(col, f.P(u, -1.0, z1 + .2), 110, 1.6, (1, .62, .32), sy=1.)
        q0, q1, zt = a - .06, c + .06, 8.2; pr_ = [(oy + .2, z1 + .0), (oy + .19, z1 + .1), (oy + .1, z1 + .3), (.12, zt - .08), (.0, zt)]
        for (ya, za), (yb, zb) in zip(pr_, pr_[1:]): f.b.mesh([(X(q0), ya, za), (X(q1), ya, za), (X(q1), yb, zb), (X(q0), yb, zb)], [(3, 2, 1, 0)], cu); [f.tube(q0 + (q1 - q0) * i / 7, ya, za + .01, yb, zb + .01, .013, cu) for i in range(8)]
        for q in (q0, q1): f.b.mesh([(X(q), 0, z1)] + [(X(q), yy, zz) for yy, zz in pr_], [tuple(range(6)) if q == q0 else tuple(range(6))[::-1]], cu)
        snow_slab(col, f.T(u, .13, 8.13) @ Matrix.Rotation(.62, 4, 'X'), ow, .24, .07, .06, n, .0); icicles(col, f.P(q0, oy + .2, z1), f.P(q1, oy + .2, z1), 3, .25); snow_slab(col, f.T(u, oy + .02, z0 + .12), ow - .1, .06, .05, .06, n)
    # arches: plum frames to the left, blue for the trading company
    red, blue = (.30, .03, .045), (.03, .07, .24)
    for i, c in enumerate(cs):
        a, b, fr = c - r + .02, c + r - .02, red if i < 3 else blue; fan(f, a, b, zs, r * .97, 'scroll' if i != 2 else 'sun', fr)
        if i == 2: f.store(a, b, zs - .04, [-1], (.16, .06, .035), 'l8rock', 'gifts', tz=.5, rec=1.5, door=(.36, .17, .07)); continue
        f.store(a, b, zs - .04, [1], fr, 'l8rock', ['clothes', 'clothes', 0, 'ski', 'clothes'][i], bz=.5, tz=0, mull=9); course(f, a, b, .42, .55, .06, 1.2, y=.0); course(f, a, b, 0, .42, .03, 1.1, y=-.03)
        if i > 2: f.box(a + .06, b - .06, -.07, -.045, 2.62, 2.9, blue); o = f.text(c, 2.76, 'STEAMBOAT TRADING COMPANY', .155, 'fat', (.95, .92, .84), y=-.042, ext=.003, em=.35); o.matrix_world = o.matrix_world @ Matrix.Diagonal((1, 1.4, 1, 1))
        else: f.text(c, 2.7, ('Mountain Attire', 'Gifts & Home')[i], .2, 'script', (.95, .86, .66), y=-.06, ext=.003, em=.35)
    pawn(f, (cs[3] + cs[4]) / 2, 3.72, .6, .42, 'Trading Co.', '', blue, (.95, .92, .84), (.6, .6, .55), y=(.35, 1.0), size=.12); pawn(f, (cs[0] + cs[1]) / 2, 3.45, .7, .3, 'Upstairs Shops', '', (.22, .05, .04), (.9, .8, .6), (.5, .35, .2), y=(.3, 1.0), size=.09)
    f.outline([(.02, h + .02), (w - .02, h + .02)], WW, .24, y=.17); [street.wreath(col, f.M @ TRS(X((cs[i] + cs[i + 1]) / 2), .12, 2.35, PI), .2) for i in (1, 2)]; f.done()
def b802(col, z):
    """802 Lincoln, bank and mercantile block (1919): six stone arches with sunburst fanlights, blond brick panels framed in painted red. Wild Horse Gallery."""
    RD.seed(802); f = F(col, -1, 570.3, 586.0, 12.6, z, '802'); w, h, dep, two = f.w, 10.4, 43.6, 27.0; m = 'l8paintred'; pl, pr = .32, .55; r, zs = 1.02, 3.2; pit = (w - pl - pr - .3) / 6; cs = [pl + .15 + pit * (i + .5) for i in range(6)]
    f.box(0, .25, -two, -.29, 0, h, 'l8rubble', 0); f.box(0, w - .3, -two - .3, -two, 0, h, 'l8rubble', 0); f.box(.25, w - .3, -two, -.28, h - .6, h - .5, (.1, .1, .1), 0); snow_slab(col, f.T(w / 2, -two / 2 - .15, h - .5), w - .5, two - .4, .42, .3, 8, 0); f.box(0, .25, -dep, -two - .3, 0, 4.1, m, 0); f.box(0, w, -dep - .25, -dep, 0, 4.1, m, 0); f.box(.25, w - .3, -dep, -two - .3, 3.7, 3.8, (.1, .1, .1), 0); snow_slab(col, f.T(w / 2, -(two + dep) / 2 - .15, 3.8), w - .5, dep - two - .5, .3, .3, 9, 0)
    WN = [2.82, 7.75, 12.7]; ww = 3.1; arcade(f, cs, r, zs, 'l8buff', 8.1, .33, [(u - ww / 2, u + ww / 2, 6.02, 7.86) for u in WN]); f.wall(m, 0, w - .05, 8.1, h); [f.box(a, c, y_, .035, 0, h - .004, m, 0) for a, c, y_ in ((-.006, pl, -.32), (w - pr, w + .035, -.1))]
    ed = [pl] + [q for c in cs for q in (c - r, c + r)] + [w - pr]; [pier(f, a + .005, c - .005, zs) for a, c in zip(ed[::2], ed[1::2])]; course(f, pl, w - pr, 5.86, 6.0, .06, 1.1, snow=.04); course(f, pl, w - pr, 7.87, 8.12, .06, 1.1); [sash(f, u, 6.02, ww, 1.84, BRONZE, 3, .58, kind=k, fw=.1, snow=False) for u, k in zip(WN, ('blind', 'room', 'blind'))]
    def top(g, u0, u1, w_): frieze(g, u0, u1, 8.6); g.dent('l8buff', .02, w_ - .02, 10.08, 10.22, out=.05, step=.2); g.box(0, w_, -.1, .07, 10.22, 10.27, m, .004); g.cope((.05, .05, .055), [(0, h - .12), (w_, h - .12)], .16, .11, y=.0)
    top(f, .3, w - .42, w); gold = (.80, .58, .26)
    for i, c in enumerate(cs):
        a, b = c - r + .02, c + r - .02; fan(f, a, b, zs, r * .97, 'sun', BRONZE)
        if i in (1, 3): f.store(a, b, zs - .04, [-1], BRONZE, 'l8buff', 'gallery', tz=.75, rec=1.3, door=(.55, .02, .015) if i == 3 else (.08, .07, .06)); continue
        f.store(a, b, zs - .04, [1], BRONZE, 'l8buff', 'clothes' if i in (0, 2) else 'gallery', bz=.72, tz=0, mull=9); f.box(a, b, -.2, .02, .64, .76, 'stonetrim', .012); course(f, a, b, 0, .3, .05, 1.2, y=-.02)
        if i > 3: f.text(c, 1.95, 'WILD HORSE GALLERY', .17, 'deco', gold, y=-.065, ext=.003, em=.35)
        else: f.text(c, 2.75, ('Steamboat Apparel', '', 'Shirts & Stuff')[i], .19, 'lob', (.92, .88, .78), y=-.065, ext=.003, em=.3)
        f.outline([(a + .1, zs - .22), (b - .1, zs - .22)], GOLD, .11, .012, y=-.15)
    f.text(11.35, 5.12, 'WILD  HORSE  GALLERY', .50, 'serif', (.27, .008, .024), y=.05, ext=.03, em=.02); [f.goose(u, 5.45, 18, c=(.05, .05, .05)) for u in (9.6, 11.35, 13.1)]; f.box(w - .42, w - .12, .03, .05, 1.35, 1.8, plain((.25, .16, .07), .4, .9)); f.outline([(.02, h + .07), (w - .02, h + .07)], WW, .24, y=.15); [street.wreath(col, f.M @ TRS(f.X((cs[i] + cs[i + 1]) / 2), .12, 2.35, PI), .2) for i in (1, 2, 3, 4)]
    # 8th Street side: corner at the viewer's left
    g = W(col, (-12.6, 586.0), (-12.6 - dep, 586.0), z, '802s'); U = [3.7, 8.15, 12.7, 17.3, 22.1]; e, rp = two, 3.6; dk = [(u - .92, u + .92, .85, 3.65) for u in U]; up = [g.hole(u, 6.02, 1.0, 1.84) for u in U]; du = 19.75
    g.wall('l8buff', .55, e - rp, 0, 8.1, dk + up + [(du - .5, du + .5, 0, 2.45)]); g.wall(m, .0, e, 8.1, h); g.box(.0, .55, -.3, .034, 0, h, m, 0); g.wall(m, e - rp, e, 0, 8.1, [(e - 2.35, e - 1.25, 0, 2.75)], y=.03); course(g, .55, e - rp, 5.86, 6.0, .06, 1.2, snow=.04); course(g, .55, e - rp, 7.87, 8.12, .06, 1.2); top(g, .7, e - rp + .1, e); [course(g, a, c, 0, .28, .05, 1.3) for a, c in ((.55, du - .5), (du + .5, e - rp))]
    for i, u in enumerate(U):
        sash(g, u, 6.02, 1.0, 1.84, BRONZE, kind=('dark', 'blind', 'room', 'blind', 'dark')[i], fw=.07); course(g, u - 1.0, u + 1.0, .7, .84, .06, 2.2, snow=.04); X = g.X; g.box(u - .92, u + .92, -.2, -.04, 2.82, 2.94, BRONZE); [g.box(q - .05, q + .05, -.16, -.04, .85, 2.85, BRONZE) for q in (u - .87, u + .87)]; g.box(u - .92, u + .92, -.16, -.04, .85, .95, BRONZE); g.b.quad([(X(u - .9), -.1, .9), (X(u + .9), -.1, .9), (X(u + .9), -.1, 2.85), (X(u - .9), -.1, 2.85)], glass())
        g.box(u - .92, u + .92, -.2, -.1, 2.94, 3.65, 'l8gblock', 0); [g.box(u - .92, u + .92, -.12, -.09, 2.94 + .178 * k - .008, 2.94 + .178 * k + .008, 'concrete', 0) for k in range(1, 4)]; [g.box(u - .92 + .184 * k - .008, u - .92 + .184 * k + .008, -.12, -.09, 2.94, 3.65, 'concrete', 0) for k in range(1, 10)]
        q = (u - .9, u + .9); g.box(*q, -1.0, -.95, .7, 2.85, scanmat('painted_brick', (.62, .55, .44)), 0); [g.box(p, p + .03, -.95, -.17, .7, 2.85, (.4, .32, .24), 0) for p in (q[0], q[1] - .03)]; g.box(*q, -.95, -.17, 2.82, 2.85, (.5, .42, .32), 0); g.box(*q, -.95, -.17, .7, .74, (.3, .18, .1), 0); light(col, g.P(u, -.5, 2.78), 45, 1., (1, .66, .38), sy=.3)
        for p, wd in ((u - .42, .62), (u + .42, .5)): c = RD.choice([(.35, .13, .05), (.1, .2, .26), (.45, .3, .12), (.22, .08, .06)]); g.box(p - wd / 2 - .04, p + wd / 2 + .04, -.94, -.9, 1.3, 2.3, (.08, .05, .03)); g.box(p - wd / 2, p + wd / 2, -.9, -.89, 1.34, 1.75, tuple(v * .5 for v in c), 0); g.box(p - wd / 2, p + wd / 2, -.9, -.89, 1.75, 2.26, tuple(min(1, v * 1.9 + .15) for v in c), 0); k = wd * .62; g.b.mesh([(X(p - k / 2 + a * k), -.885, 1.5 + b * k) for a, b in HORSE], [tuple(range(len(HORSE)))], plain((.03, .02, .015), .6))
    door(g, du, .88, 2.2, color=(.45, .22, .07)); g.box(du - .62, du + .62, -.05, .06, 2.45, 2.62, 'stonetrim'); door(g, e - 1.8, .95, 2.2, y=-.17, color=(.10, .08, .07), transom=.45, wreath=False); g.text(8.6, 5.05, 'WILD  HORSE  GALLERY', .70, 'serif', (.27, .008, .024), y=.03, ext=.03, em=.02); [g.goose(u, 5.45, 18, c=(.05, .05, .05)) for u in (6., 8.6, 11.2)]
    ho = [(28.6, 30.0), (31.6, 33.0), (37.8, 39.6), (41.0, 42.8)]; g.wall(m, e, g.w, 0, 4.1, [(a, c, .55, 2.95) for a, c in ho] + [(34.2, 36.6, 0, 2.6)], y=-.02); g.cope((.05, .05, .055), [(e, 4.1), (g.w, 4.1)], .14, .09)
    for a, c in ho: sash(g, (a + c) / 2, .55, c - a, 2.4, (.03, .03, .03), 1, None, kind='blind', y=-.16)
    door(g, 35.4, .95, 2.3, y=-.2, color=(.10, .16, .08)); [g.box(q, q + .7, -.24, -.18, .1, 2.6, (.03, .03, .03)) for q in (34.2, 35.9)]; g.box(e - 1.0, e, -.9, .0, h - .2, h + 1.4, 'l8buff', .01); g.box(e - 1.05, e + .05, -.95, .05, h + 1.4, h + 1.55, 'concrete', .01); g.outline([(.02, h + .07), (e, h + .07)], WW, .24, y=.15); g.done(); f.done()
BUILDINGS = {'842': b842, '830': b830, '828': b828, '824': b824, '822': b822, '818': b818, '810': b810, '802': b802}
