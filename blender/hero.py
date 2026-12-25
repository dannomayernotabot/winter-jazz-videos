"""Santa, the sleigh and the reindeer. Bodies are sculpted as signed distance fields, then furred."""
import bpy, math, random, numpy as np
from mathutils import Vector, Matrix
from skimage.measure import marching_cubes
from kit import *
from street import bulbs, light, garland, wreath, GOLD
PI = math.pi
def cone(p, a, b, ra, rb, sq=(1, 1, 1)):  # rounded cone, optionally squashed
    s = np.array(sq); p = p / s; a = np.array(a) / s; b = np.array(b) / s; d = b - a; t = np.clip(((p - a) @ d) / max(1e-9, d @ d), 0, 1); return np.linalg.norm(p - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def sculpt(name, f, lo, hi, res, m, col=None, smooth=2, axes=None):
    """Skin of a signed distance field on a grid; axes: own grid lines per direction, finer where the detail is."""
    ax = axes or [np.arange(l, h + res, res) for l, h in zip(lo, hi)]; g = np.stack(np.meshgrid(*ax, indexing='ij'), -1).astype('f4'); d = np.concatenate([f(g[i:i + 24]) for i in range(0, len(g), 24)]); v, t, _, _ = marching_cubes(d, 0); v = np.stack([np.interp(v[:, i], np.arange(len(a)), a) for i, a in enumerate(ax)], 1)
    me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], t[:, ::-1].tolist() if signed(v, t) < 0 else t.tolist()); me.materials.append(m); me.shade_smooth(); o = bpy.data.objects.new(name, me)
    if smooth: q = o.modifiers.new('s', 'SMOOTH'); q.iterations = smooth; q.factor = .5
    if col: col.objects.link(o)
    return o
def signed(v, t): return np.einsum('ij,ij->i', v[t[:, 0]], np.cross(v[t[:, 1]], v[t[:, 2]])).sum()
def hair(o, n, length, m_idx, kids=12, group=None, rough=.02, clump=.2, root=.35, comb=(0, -.6, -.35), rnd=.25, seed=1, name='fur', curl=None, dens=None, lift=1.):
    ps = o.modifiers.new(name, 'PARTICLE_SYSTEM').particle_system; s = ps.settings; ps.seed = seed; s.type = 'HAIR'; s.count = n; s.hair_length = length; s.hair_step = 4; s.render_step = 4; s.display_step = 3; s.use_advanced_hair = True; s.normal_factor = .012 * lift; s.object_align_factor = tuple(c * length * .55 for c in comb); s.factor_random = rnd * length * .3
    s.child_type = 'INTERPOLATED'; s.rendered_child_count = kids; s.child_percent = 1; s.clump_factor = clump; s.roughness_1 = rough * .5; s.roughness_2 = rough; s.roughness_endpoint = rough; s.root_radius = root; s.tip_radius = .05; s.radius_scale = .0022; s.material = m_idx; s.length_random = .35; s.use_modifier_stack = True
    if curl: s.kink = 'CURL'; s.kink_amplitude = curl; s.kink_frequency = 3
    if group: ps.vertex_group_density = dens or group + 'd'; ps.vertex_group_length = group
    return ps
def hairmat(key, color=None, attr=None, rough=.35):
    """Strands coloured by the skin they grow on (attr) or in one colour: darker at the root, paler at the tip, each a little different, some carrying snow."""
    def f(N):
        hi = N.n('HairInfo'); t = hi.outputs['Intercept']; rn = hi.outputs['Random']; src = (*(color or (1, 1, 1)), 1); snow = None
        if attr: u1, u2 = (N.n('SeparateXYZ', Vector=N.n('Attribute', {'attribute_name': q}).outputs['Vector']) for q in ('cuv1', 'cuv2')); src = N.n('CombineColor', i0=u1.outputs[0], i1=u1.outputs[1], i2=u2.outputs[0]).outputs[0]; snow = u2.outputs[1]
        k = N.m('MULTIPLY', N.n('MapRange', i0=rn, i1=0, i2=1, i3=.60 if attr else .93, i4=1.30 if attr else 1.05).outputs[0], N.n('MapRange', i0=t, i1=0, i2=1, i3=.66 if attr else .92, i4=1.25 if attr else 1.04).outputs[0]); cc = N.mix(1., src, N.n('CombineColor', i0=k, i1=k, i2=k).outputs[0], 'MULTIPLY')
        if attr: cc = N.mix(N.m('MULTIPLY', N.m('MULTIPLY', snow, N.step(t, .25, .75)), N.step(N.m('FRACT', N.m('MULTIPLY', rn, 17.3)), .95, .45)), cc, (.88, .91, .96, 1))
        d = N.n('MixShader', i0=.35, i1=N.n('BsdfDiffuse', Color=cc), i2=N.n('BsdfTranslucent', Color=cc)); N.out(N.n('MixShader', i0=.03, i1=d, i2=N.n('BsdfAnisotropic', Color=(1, .95, .9, 1), Roughness=rough)))       # plain shading: true hair scattering needs dozens of bounces to look white
    return mat(key, f)
def tube(col, pts, rad, m, res=3, cyclic=False, parent=None):
    c = bpy.data.curves.new('tube', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = 1; c.bevel_resolution = res; c.use_fill_caps = True; s = c.splines.new('BEZIER'); s.bezier_points.add(len(pts) - 1); s.use_cyclic_u = cyclic
    for i, (b, p) in enumerate(zip(s.bezier_points, pts)): b.co = p; b.handle_left_type = b.handle_right_type = 'AUTO'; b.radius = rad[i] if hasattr(rad, '__len__') else rad
    c.materials.append(m); o = bpy.data.objects.new('tube', c); col.objects.link(o)
    if parent: o.parent = parent
    return o

# ---------------- mesh parts ----------------
def ss(a, b, t): t = np.clip((t - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def spline(P, n=6, cyc=False):
    """Catmull-Rom through the points (any number of columns), n samples a span."""
    P = np.array(P, float); Q = np.vstack([P[-1:], P, P[:2]]) if cyc else np.vstack([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]]); t = np.arange(n)[:, None] / n; out = []
    for i in range(1, len(Q) - 2): a, b, c, d = Q[i - 1:i + 3]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out + ([] if cyc else [P[-1:]]))
class Parts:
    """Gathers tubes, straps and copies of small parts into one mesh, with a number per vertex ('tone') for the shaders."""
    def __init__(s): s.V, s.F, s.M, s.K, s.mats, s.n = [], [], [], [], [], 0
    def add(s, V, F, m, tone=0.):
        if m not in s.mats: s.mats.append(m)
        s.V.append(np.asarray(V, float)); s.F += [tuple(int(i) + s.n for i in f) for f in F]; s.M += [s.mats.index(m)] * len(F); s.K.append(np.broadcast_to(np.asarray(tone, float), (len(V),))); s.n += len(V)
    def sweep(s, C, A, B, shape, m, cyc=False, tone=0.):
        """shape: cross-section points (a, b) along the two directions A and B at each point of C"""
        n, k = len(C), len(shape); sh = np.array(shape, float); V = C[:, None] + A[:, None] * sh[None, :, :1] + B[:, None] * sh[None, :, 1:]; N = n if cyc else n - 1; F = [(i * k + j, i * k + (j + 1) % k, (i + 1) % n * k + (j + 1) % k, (i + 1) % n * k + j) for i in range(N) for j in range(k)]
        if not cyc: F += [tuple(range(k))[::-1], tuple((n - 1) * k + j for j in range(k))]
        s.add(V.reshape(-1, 3), F, m, np.repeat(np.broadcast_to(tone, (n,)), k))
    def tube(s, P, r, m, n=5, k=7, flat=None, cyc=False, tone=0.):
        """P: points; r: radius, or one per point; flat: (direction, factor) squashes the section that way, factor per point"""
        P = np.array(P, float); r = np.broadcast_to(np.asarray(r, float), (len(P),)); fl = np.broadcast_to(np.asarray(flat[1] if flat else 1., float), (len(P),)); tn = np.broadcast_to(np.asarray(tone, float), (len(P),)); Q = spline(np.c_[P, r, fl, tn], n, cyc); C = Q[:, :3]; T = np.roll(C, -1, 0) - np.roll(C, 1, 0) if cyc else np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
        u = np.array(flat[0], float) if flat else np.array([.31, .17, .93]); B = np.empty_like(C)
        for i, t in enumerate(T): b = u - t * (u @ t); B[i] = b / (np.linalg.norm(b) + 1e-9); u = u if flat else B[i]
        A = np.cross(B, T); a = np.arange(k) * 2 * PI / k; rr = np.maximum(Q[:, 3], .0004); s.sweep(C, A * rr[:, None], B * (rr * Q[:, 4])[:, None], np.c_[np.cos(a), np.sin(a)], m, cyc, Q[:, 5])
    def strap(s, C, N, w, t, m, cyc=False, tone=0.):
        """Flat leather strap along C with outward normals N: width w, thickness t, padded edges."""
        T = np.roll(C, -1, 0) - np.roll(C, 1, 0) if cyc else np.gradient(C, axis=0); A = np.cross(T, N); A /= np.linalg.norm(A, axis=1)[:, None]; N = np.cross(A, T); N /= np.linalg.norm(N, axis=1)[:, None]; h = w / 2; s.sweep(C, A, N, [(-h, 0), (-h, t * .7), (-h * .86, t), (h * .86, t), (h, t * .7), (h, 0)], m, cyc, tone)
    def copy(s, part, M, m=None):
        V, F, mt = part; s.add(np.array([M @ Vector(v) for v in V]), F, m or mt)
    def finish(s, name, col, smooth=True):
        me = bpy.data.meshes.new(name); me.from_pydata(np.vstack(s.V).tolist(), [], s.F); [me.materials.append(m) for m in s.mats]; me.polygons.foreach_set('material_index', np.array(s.M, 'i')); me.attributes.new('tone', 'FLOAT', 'POINT').data.foreach_set('value', np.concatenate(s.K).astype('f')); me.shade_smooth() if smooth else None; me.update(); o = bpy.data.objects.new(name, me); col.objects.link(o); return o
BALL = ([(math.cos(a) * math.sin(b), math.sin(a) * math.sin(b), math.cos(b)) for b in np.linspace(.001, PI - .001, 9) for a in np.arange(14) * PI / 7], [(i * 14 + j, (i + 1) * 14 + j, (i + 1) * 14 + (j + 1) % 14, i * 14 + (j + 1) % 14) for i in range(8) for j in range(14)])
def bell_part():
    """A brass sleigh bell: ball with a rim round the middle and a slot below, radius 1, hanging along -z."""
    V, F, k = [], [], 12; prof = [(.001, 1.), (.42, .92), (.8, .62), (.98, .14), (1.09, .05), (1.09, -.05), (.98, -.14), (.8, -.62), (.42, -.92), (.001, -1.)]
    for r, z in prof: V += [(math.cos(a * 2 * PI / k) * r, math.sin(a * 2 * PI / k) * r, z) for a in range(k)]
    F = [(i * k + j, (i + 1) * k + j, (i + 1) * k + (j + 1) % k, i * k + (j + 1) % k) for i in range(len(prof) - 1) for j in range(k) if not (i > 6 and j in (0, 6))]; return V, F, plain((.80, .53, .19), .24, 1)
def leather(key, c, edge=.25):
    """Oiled harness leather, worn paler here and there, with a little frost on top."""
    def f(N):
        g = N.n('TexCoord').outputs['Object']; w = N.noise(14, 5, .65, g); base = N.mix(N.step(w, .45, .75), (*c, 1), (*(min(1, q * 1.9 + .015) for q in c), 1)); up = N.n('SeparateXYZ', Vector=N.n('NewGeometry').outputs['Normal']).outputs[2]; fr = N.m('MULTIPLY', N.m('MULTIPLY', N.step(up, .45, .95), N.step(N.noise(70, 4, .7, g), .52, .64)), .7)
        N.out(principled(N, Base_Color=N.mix(fr, base, (.82, .86, .92, 1)), Roughness=N.m('ADD', .34, N.m('MULTIPLY', w, .3)), Coat_Weight=.15, Coat_Roughness=.3, Normal=N.n('Bump', Strength=.35, Distance=.003, Height=N.noise(220, 3, .6, g)).outputs[0]))
    return mat('leather' + key, f)
def hook(o, idx, arm, bone='spine'):
    """Ties points of a line to a reindeer, so that it follows the animal's bobbing and shifting."""
    m = o.modifiers.new('hook', 'HOOK'); m.object = arm; m.subtarget = bone; m.matrix_inverse = (arm.matrix_basis @ arm.data.bones[bone].matrix_local).inverted() @ o.matrix_basis; m.vertex_indices_set(idx)

# ---------------- reindeer ----------------
# A reindeer in winter coat: deep barrel, head carried low, long mane under the neck, short sturdy legs, broad split hooves. Metres, facing +y.
BONES = {'spine': ((0, -.62, 1.04), (0, .42, 1.0), None), 'neck': ((0, .44, 1.05), (0, .90, 1.28), 'spine'), 'head': ((0, .95, 1.33), (0, 1.36, 1.17), 'neck'), 'tail': ((0, -.82, 1.08), (0, -.92, .95), 'spine')}
for s, q in ((-1, 'L'), (1, 'R')):
    BONES |= {f'h1{q}': ((s * .13, -.58, 1.0), (s * .14, -.42, .71), 'spine'), f'h2{q}': ((s * .14, -.42, .71), (s * .125, -.76, .48), f'h1{q}'), f'h3{q}': ((s * .125, -.76, .48), (s * .125, -.69, .13), f'h2{q}'), f'h4{q}': ((s * .125, -.69, .13), (s * .125, -.63, .02), f'h3{q}'),
              f'f1{q}': ((s * .13, .38, .98), (s * .13, .3, .71), 'spine'), f'f2{q}': ((s * .13, .3, .71), (s * .12, .36, .41), f'f1{q}'), f'f3{q}': ((s * .12, .36, .41), (s * .12, .34, .12), f'f2{q}'), f'f4{q}': ((s * .12, .34, .12), (s * .12, .4, .02), f'f3{q}'), f'ear{q}': ((s * .085, .925, 1.375), (s * .235, .865, 1.43), 'head')}
LEGS = [f'{a}{i}{q}' for q in 'LR' for a in 'hf' for i in (1, 2, 3, 4)]
def smax(a, b, k): return -smin(-a, -b, k)
EYE = (.062, 1.090, 1.302)
def deer_sdf(p):
    ap = p.copy(); ap[..., 0] = np.abs(ap[..., 0]); q = ap; c = lambda a, b, ra, rb, sq=(1, 1, 1): cone(q, a, b, ra, rb, sq)      # both sides are alike
    d = smin(c((0, -.12, .945), (0, .30, .965), .292, .268, (.84, 1, 1)), c((0, -.60, 1.02), (0, -.12, .955), .212, .28, (.90, 1, 1)), .1); d = smin(d, c((0, -.22, .86), (0, .16, .86), .205, .205, (.95, 1, 1)), .1); d = smin(d, c((0, .20, 1.13), (0, .38, 1.14), .10, .10), .12)
    d = smin(d, c((0, .40, 1.03), (0, .90, 1.265), .195, .115, (.80, 1, 1)), .11); d = smin(d, c((0, .52, .89), (0, .86, 1.10), .115, .075, (.72, 1, 1)), .09); d = smin(d, c((.085, .36, .92), (.05, .50, .90), .13, .10), .08)
    h = smin(c((0, .955, 1.325), (0, 1.08, 1.285), .088, .080, (.92, 1, 1)), c((0, 1.08, 1.275), (0, 1.33, 1.175), .072, .054, (.88, 1, 1)), .05); h = smin(h, c((0, 1.335, 1.172), (0, 1.375, 1.150), .058, .050, (1.08, 1, 1)), .035); h = smin(h, c((0, 1.02, 1.22), (0, 1.29, 1.125), .058, .034, (.85, 1, 1)), .04); h = smin(h, c((.052, 1.055, 1.335), (.056, 1.10, 1.315), .030, .026), .03)
    h = smin(h, c((.045, .965, 1.385), (.052, .955, 1.42), .026, .022), .03); lid = np.linalg.norm(q - np.array(EYE), axis=-1) - .0232; zz = q[..., 2] - EYE[2] + .25 * (q[..., 1] - EYE[1]); h = smax(h, -c((.080, 1.092, 1.300), (.09, 1.094, 1.300), .017, .018), .014); h = smin(h, np.minimum(np.maximum(lid, .0055 - zz), np.maximum(lid, zz + .0125)), .007); h = smax(h, -c((.026, 1.415, 1.176), (.048, 1.385, 1.158), .009, .0065), .007); h = smax(h, -c((0, 1.40, 1.115), (.05, 1.30, 1.108), .0035, .0035), .006); d = smin(d, h, .06)
    e = smin(c((.080, .930, 1.375), (.155, .896, 1.402), .024, .036, (1, .55, 1)), c((.155, .896, 1.402), (.222, .870, 1.428), .036, .010, (1, .55, 1)), .02); e = smax(e, -c((.12, .945, 1.398), (.215, .905, 1.432), .012, .016), .012); d = smin(d, e, .018); d = smin(d, c((0, -.81, 1.075), (0, -.905, .955), .052, .030), .05)
    d = smin(d, c((.11, -.57, .98), (.14, -.44, .74), .185, .112, (.75, 1, 1)), .1); d = smin(d, c((.11, .36, .97), (.13, .30, .73), .15, .088, (.75, 1, 1)), .09); L = None
    for a, b, r0, r1 in (((.14, -.44, .74), (.125, -.74, .49), .106, .053), ((.125, -.745, .50), (.125, -.70, .16), .050, .038), ((.125, -.70, .16), (.125, -.655, .075), .042, .046), ((.13, .30, .73), (.12, .36, .43), .086, .054), ((.12, .362, .43), (.12, .342, .15), .050, .037), ((.12, .342, .15), (.12, .375, .075), .041, .046)): e = c(a, b, r0, r1); L = e if L is None else smin(L, e, .025)
    for x, y in ((.125, -.645), (.12, .385)):       # broad crescent hooves with a cleft, and dew claws
        for t in (-1, 1): L = smin(L, c((x + t * .021, y + .004, .058), (x + t * .032, y + .058, .026), .041, .030), .007); L = smin(L, c((x + t * .022, y - .046, .080), (x + t * .025, y - .056, .056), .012, .009), .010)
    d = smin(d, L, .03); return np.maximum(d, .004 - p[..., 2])
# Walk and trot: the hoof's path is given (on the ground it goes back exactly as fast as the road, 2.53 m a turn of the phase as in journey.phase) and the leg follows it.
# share of a stride on the ground; half the way made there; how high fore and hind hoof lift; touch-down of each leg; height of the body against standing at phase q. The walk takes two strides to one of the trot.
MID = .327; STEPS = 48        # phase in which film.pose's bobbing is lowest: the trot plants its legs there; entries in the tables
GAITS = dict(trot=(.32, .40, (.14, .12), dict(fL=MID - .16, hR=MID - .14, fR=MID + .34, hL=MID + .36), lambda q: -.062 - .020 * math.cos(4 * PI * (q - MID))), walk=(.62, .39, (.085, .075), dict(hL=0., fL=.25, hR=.5, fR=.75), lambda q: -.048 - .006 * math.cos(4 * PI * (q - .43))))
_gait = {}
def table(gait):
    """Leg angles over one stride, per leg: solved once so that every hoof is where its path puts it."""
    if gait in _gait: return _gait[gait]
    from scipy.optimize import least_squares
    duty, a, lift, down, trunk = GAITS[gait]; out = {}
    def way(k, s):       # hoof against its standing place, s = 0..1 from one touch-down to the next: forward, up, tip
        if s < duty: t = s / duty; return a * (1 - 2 * t), 0., .12 - .67 * ss(.72, 1, t)
        u = (s - duty) / (1 - duty); m = -1.1 * a / duty * (1 - duty); return (4 * u ** 3 - 6 * u * u + 1) * -a + (2 * u ** 3 - 3 * u * u + u) * m, lift[k] * math.sin(PI * u) ** 1.3, -.55 - .75 * math.sin(PI * u * 1.25) ** 2 * (u < .8) + .65 * ss(.45, 1, u)
    for leg, at in down.items():
        g = [f'{leg[0]}{i}{leg[1]}' for i in (1, 2, 3, 4)]; hind = leg[0] == 'h'; P = np.array([BONES[g[0]][0][1:]] + [BONES[b][1][1:] for b in g]); D = np.diff(P, axis=0); T = np.zeros((STEPS, 4)); x = np.zeros(4)
        for i in list(range(STEPS)) * 2:
            q = i / STEPS; s = (q - at) % 1; y, z, tip = way(hind, s); up = math.sin(PI * (s - duty) / (1 - duty)) ** 1.2 * lift[0] / .14 if s > duty else 0; like = np.array((.12, -.55, .75, -.7) if hind else (-.10, .42, -1.05, -.6)) * up; was = T[i - 1].copy()
            def f(a): c = np.cumsum(a); e = P[0] + sum(np.array([v[0] * math.cos(t) - v[1] * math.sin(t), v[0] * math.sin(t) + v[1] * math.cos(t)]) for v, t in zip(D, c)); return np.r_[(e - P[-1] - (y, z - trunk(q))) * (20, 60), (c[3] - tip) * .8, (a - like) * (.10, .35, .35, .15), (a - was) * .12]
            x = least_squares(f, x).x; T[i] = x
        out |= {b: T[:, j].tolist() for j, b in enumerate(g)}
    _gait[gait] = out; return out
def pose(ph, trot=1., go=1.):
    """Bone angles about the x axis, radians, and the height of the body; go: 0 standing .. 1 in stride, trot: 0 walking .. 1 trotting."""
    A = dict.fromkeys(LEGS, 0.); z = 0.; S = lambda x: math.sin(2 * PI * x)
    for gait, q, w in (('trot', ph % 1, trot * go), ('walk', 2 * ph % 1, (1 - trot) * go)):
        if w > 0:
            x = q * STEPS; i = int(x); z += w * GAITS[gait][4](q)
            for b, t in table(gait).items(): A[b] += w * (t[i % STEPS] * (1 - x + i) + t[(i + 1) % STEPS] * (x - i))
    A['neck'] = .05 * S(2 * ph); A['head'] = -.06 * S(2 * ph + .1); return A, z
def stance(foot):
    """Leg angles of a standing animal, hooves on the ground (film.settle puts them into the snow). foot: per leg (h L, f L, h R, f R) how far the hoof stands from its place, how high, and how it tips."""
    from scipy.optimize import least_squares; out = []
    for g, (dy, dz, tip) in zip((LEGS[:4], LEGS[4:8], LEGS[8:12], LEGS[12:]), foot):
        P = np.array([BONES[g[0]][0][1:]] + [BONES[b][1][1:] for b in g]); D = np.diff(P, axis=0)
        def f(a): c = np.cumsum(a); e = P[0] + sum(np.array([v[0] * math.cos(t) - v[1] * math.sin(t), v[0] * math.sin(t) + v[1] * math.cos(t)]) for v, t in zip(D, c)); return np.r_[(e - P[-1] - (dy, dz)) * 60, (c[3] - tip) * 6, a * .25]
        out += least_squares(f, np.zeros(4)).x.tolist()
    return out
def ground(A, z):
    """Lifts every hoof that would be under the snow with the body at height z (happens between two gaits) straight up until it stands on it; its place along the road stays, so it cannot jump. Returns the height of the lowest hoof."""
    low = 9.
    def foot(q, g):
        c = 0.; y = 0.; h = BONES[g[0]][0][2] - .02 + z
        for b, a in zip(g, q): (_, y0, z0), (_, y1, z1), _p = BONES[b]; c += a; y += (y1 - y0) * math.cos(c) - (z1 - z0) * math.sin(c); h += (y1 - y0) * math.sin(c) + (z1 - z0) * math.cos(c)
        return np.array([y, h])
    for g in (LEGS[:4], LEGS[4:8], LEGS[8:12], LEGS[12:]):
        q = np.array([A[b] for b in g]); p = foot(q, g)
        if p[1] < 0:
            goal = np.array([p[0], 0.]); W = np.diag([1, 1, 1, .3])
            for _ in range(12):
                e = goal - p
                if abs(e).max() < 5e-4: break
                K = np.array([(foot(q + d, g) - p) * 1e4 for d in np.eye(4) * 1e-4]).T; q = q + np.clip(W @ K.T @ np.linalg.solve(K @ W @ K.T + 2e-4 * np.eye(2), e), -.25, .25)
                if g[0][0] == 'f': q[2] = min(q[2], .22)      # a front knee does not bend past straight (.265)
                p = foot(q, g)
            A.update(zip(g, q.tolist()))
        low = min(low, float(p[1]))
    return low
def set_pose(arm, ph, amp=1.0, nod=(0, 0)):
    """ph: trot phase, amp: 0 standing .. 1 trotting, nod: extra neck and head angle. A standing animal keeps its own stance, shifts its weight, turns its head and
    flicks an ear, all as a function of nod: when nod repeats, everything repeats.
    film.gait jumps by up to .14 when the sleigh starts and stops, so nothing moves below that; then the animal falls into a walk, and into a trot at about 1.7 m/s."""
    on = min(1., max(0., amp)); w = 1 - float(ss(.14, .90, on)); fly = min(1., max(0., (amp - 1) * 4)); go, trot = float(ss(.14, .20, on)), float(ss(.62, .82, on)); A, z = pose(ph, trot, go); g = arm.get('rest'); s = max(-1., min(1., nod[0] / .05)); u = max(-1., min(1., nod[1] / .06)); A['neck'] += nod[0] + .10 * (1 - w); A['head'] += nod[1] - .15 * (1 - w); side, yaw = 0., 0.; ear = {'earL': .10 * math.sin(2 * PI * (ph + .1)), 'earR': .10 * math.sin(2 * PI * ph)}; ear = {k: v * (1 - w) for k, v in ear.items()}
    if g is not None and w > 0:
        for b, a in zip(LEGS, g): A[b] += a * (1 - go)
        n, h, look, turn = arm['hold']; A['neck'] += n * w; A['head'] += h * w; side = .017 * s * w; yaw = (look + turn * s) * w; fl = lambda c: math.exp(-((nod[1] - c) / .0035) ** 2); ear['earL'] += w * (.10 * s + .55 * fl(.022)); ear['earR'] -= w * (.10 * u + .55 * fl(-.017))
    X, Yv, Zv = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    def turn_(b, *R):
        pb = arm.pose.bones[b]; i = arm.data.bones[b].matrix_local.to_3x3().inverted(); q = Matrix.Identity(3)
        for a, v in R: q = q @ Matrix.Rotation(a, 3, i @ v)
        pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = q.to_quaternion(); return pb, i
    # on the ground the hooves meet the snow: undo film.pose's own bobbing (its a.location.z), carry the body as the gait wants it, and between standing, walk and trot set the lowest hoof down; in the air none of this
    bob = on * (.02 + .035 * math.sin(4 * PI * ph + .6)) / arm.scale.z; low = ground(A, z); z = (z - bob - (low if low < 0 else low * (1 - trot))) * (1 - fly)
    for b, a in A.items():
        if b in ('neck', 'head'): turn_(b, (yaw * .5, Zv), (a, X), (.25 * yaw * (b == 'head'), Yv))
        elif b[1] == '1': turn_(b, (side, Yv), (a, X))        # the hooves stay where they are while the body moves over them
        else: turn_(b, (a, X))
    pb, i = turn_('spine', (0, X)); pb.location = i @ Vector((side, 0, -.12 * abs(side) + z))
    if arm.get('santa'): arm['santa'].rotation_euler = (.03 * u * w, 0, (.26 * s - .14) * w - .02 * math.sin(2 * PI * ph) * (1 - w))      # the driver looks round slowly while they rest
    for b, a in ear.items(): b in arm.pose.bones and turn_(b, (a, Zv), (-.6 * abs(a), X))
_deer = {}
# coats: back, flank, mane, face, legs (linear colours), as they vary within one herd
COATS = [((.215, .160, .118), (.330, .262, .205), (.68, .62, .54), (.120, .085, .062), (.115, .080, .058)), ((.135, .094, .066), (.225, .168, .126), (.56, .49, .41), (.070, .048, .036), (.070, .048, .036)),
         ((.330, .270, .215), (.440, .375, .310), (.74, .69, .62), (.205, .155, .118), (.180, .135, .102)), ((.170, .122, .088), (.275, .212, .163), (.64, .57, .49), (.090, .062, .046), (.088, .060, .044)),
         ((.255, .185, .130), (.375, .290, .218), (.70, .63, .54), (.150, .104, .074), (.140, .098, .070)), ((.150, .112, .086), (.262, .210, .170), (.62, .57, .50), (.080, .058, .046), (.078, .056, .043)),
         ((.560, .515, .455), (.640, .600, .540), (.80, .77, .71), (.440, .385, .325), (.380, .325, .270)), ((.195, .152, .120), (.310, .255, .210), (.66, .61, .54), (.105, .078, .060), (.100, .073, .056))]
WARM = 1.50, 1.32, 1.12        # the blue of the evening sky takes the brown out of a coat; this puts it back
FEET = [[(.05, 0, 0), (-.03, 0, 0), (-.09, 0, 0), (.06, 0, 0)], [(-.06, 0, 0), (.05, 0, 0), (.10, .012, -.42), (-.03, 0, 0)], [(.07, 0, 0), (.02, 0, 0), (-.04, 0, 0), (-.07, 0, 0)], [(.12, .014, -.45), (-.05, 0, 0), (-.05, 0, 0), (.04, 0, 0)],
        [(-.10, 0, 0), (.08, 0, 0), (.03, 0, 0), (-.02, 0, 0)], [(.03, 0, 0), (-.06, 0, 0), (-.08, 0, 0), (.09, 0, 0)], [(-.02, 0, 0), (.06, 0, 0), (.13, .014, -.45), (-.05, 0, 0)], [(-.07, 0, 0), (-.02, 0, 0), (.08, 0, 0), (.07, 0, 0)]]
# size (across, along, up), antler size and spread, neck, head, look (+ = left), how far the head turns
KIND = [((1.00, 1.00, .985), 1.02, 1.0, -.10, .02, .10, .16), ((1.03, 1.01, 1.0), 1.12, 1.08, -.20, .06, -.16, .12), ((.95, .97, .945), .80, .92, -.04, -.04, .30, .20), ((1.02, 1.00, .98), 1.06, .94, -.28, .10, -.05, .10),
        ((.98, .98, .965), .93, 1.10, -.14, .00, -.34, .20), ((1.05, 1.02, 1.01), 1.18, 1.02, -.08, .03, .12, .14), ((.96, .96, .955), .86, 1.0, -.22, .10, .22, .22), ((1.01, 1.0, .99), 1.10, 1.12, -.06, .00, -.24, .18)]
def template(col):
    """The body, its bone weights, where fur grows and the harness: made once, copied for each animal."""
    if 'body' in _deer: return _deer
    ax = lambda lo, hi, H, a, b, h: np.unique(np.round(np.r_[np.arange(lo, a, H), np.arange(a, b, h), np.arange(b, hi + H, H)], 5))
    
    def hide(N):       # short hair, painted: fine streaks along the lie of the coat, fixed to the body as it moves
        c = N.attr('coat').outputs[0]; r = N.n('Mapping', Vector=N.attr('at').outputs['Vector']); r.inputs['Scale'].default_value = (1, .13, .55); a, b = N.noise(230, 3, .6, r.outputs[0]), N.noise(60, 3, .6, r.outputs[0]); k = N.m('ADD', .35, N.m('ADD', N.m('MULTIPLY', a, .9), N.m('MULTIPLY', b, .45)))
        N.out(principled(N, Base_Color=N.mix(1., c, N.n('CombineColor', i0=k, i1=k, i2=k).outputs[0], 'MULTIPLY'), Roughness=.8, Specular_IOR_Level=.2, Sheen_Weight=.25, Sheen_Roughness=.5, Normal=N.n('Bump', Strength=.8, Distance=.004, Height=a).outputs[0]))
    skin = mat('deerskin', hide); o = sculpt('deer', deer_sdf, None, None, None, skin, axes=(ax(-.36, .36, .0155, -.098, .0981, .0085), ax(-1.02, 1.46, .0160, 1.0, 1.46, .0075), ax(-.01, 1.50, .0155, 1.10, 1.50, .0085)), smooth=0); me = o.data; V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); x, y, z = V.T; Nn = np.empty(len(V) * 3); me.vertices.foreach_get('normal', Nn); Nn = Nn.reshape(-1, 3)
    from mathutils import noise; from mathutils.bvhtree import BVHTree; nz = lambda f, k: np.array([noise.noise(Vector((a * f + k, b * f, c * f))) for a, b, c in V.tolist()]); bvh = BVHTree.FromPolygons(V.tolist(), [tuple(p.vertices) for p in me.polygons]); _deer.update(V=V, N=Nn, n1=nz(4.5, 3), n2=nz(15, 9), n3=nz(3.2, 40), n4=nz(38, 20))
    # bone weights from the distance to each bone
    D = []; names = list(BONES); 
    for n in names:
        a, b, _ = BONES[n]; r = .2 if n == 'spine' else .1 if n == 'neck' else .06 if n[1] == '1' else 0; d = np.maximum(cone(V, a, b, 0, 0) - r, .004)
        if n[:3] == 'ear': d = np.where((np.abs(x) > .088) & (z > 1.35) & (y < .96) & (x * (1 if n[-1] == 'R' else -1) > 0), np.maximum(.03 - (np.abs(x) - .088), .002), 9)
        elif n[0] in 'fh' and n[1].isdigit(): d = np.where((x * (-1 if n[-1] == 'L' else 1) > 0) & (z < 1.0), d, 9)
        D.append(d)
    W = np.array(D) ** -4.; W /= W.sum(0); set_ = lambda name, w, lim=.02: (lambda g: [g.add([int(i)], float(w[i]), 'REPLACE') for i in np.where(w > lim)[0]])(o.vertex_groups.new(name=name))
    for n, w in zip(names, W): set_(n, w)
    # the harness: a breast band with neck strap and girth, laid on the body by rays from inside it
    red, dk = leather('red', (.150, .016, .012)), leather('dark', (.040, .022, .014)); br = plain((.80, .53, .19), .24, 1); bell = bell_part()
    def hug(c, dirs, off): P, Q = [], []; [(lambda h: (P.append(h[0] + (h[0] - Vector(c)).normalized() * off), Q.append((h[0] - Vector(c)).normalized())))(bvh.ray_cast(Vector(c), Vector(d).normalized())) for d in dirs]; return np.array(P), np.array(Q)
    def round_(c, u, v, off, n=40, a0=0, a1=2 * PI, cyc=True): a = a0 + (a1 - a0) * np.arange(n) / (n if cyc else n - 1); C, N = hug(c, [np.array(u) * math.sin(t) + np.array(v) * math.cos(t) for t in a], off); k = np.array([1, 2, 3, 2, 1]) / 9.; C = sum(np.roll(C, i, 0) * w for i, w in zip(range(-2, 3), k)) if cyc else C; return C, N
    P = Parts(); lines = []; X = (1, 0, 0)
    G, GN = round_((0, .10, .95), X, (0, .10, 1), .030); lines.append((G, .032)); P.strap(G, GN, .052, .010, red, True); [P.tube(G + GN * .0095 + np.array([0, e, 0]), .0028, br, 1, 5, cyc=True) for e in (-.021, .021)]
    top = [i for i in range(40) if min(i, 40 - i) < 6]; P.strap(np.vstack([G[-6:], G[:7]]) + np.vstack([GN[-6:], GN[:7]]) * .008, np.vstack([GN[-6:], GN[:7]]), .095, .016, dk)      # back pad
    B, BN = round_((0, .22, .93), X, (0, 1, -.02), .034, 33, -1.98, 1.98, False); lines.append((B, .04)); P.strap(B, BN, .070, .012, red); [P.tube(B + BN * .0115 + np.array([0, 0, e]), .003, br, 1, 5) for e in (-.029, .029)]
    K, KN = round_((0, .40, 1.02), X, (0, -.36, 1), .032, 21, -1.75, 1.75, False); lines.append((K, .025)); P.strap(K, KN, .040, .009, red)
    for C, N, idx in ((B, BN, range(3, 30, 3)), (G, GN, [i % 40 for i in range(-13, 14, 2) if abs(i) > 4])):        # bells hang a little off the leather
        for i in idx: R = Matrix.Translation(Vector(C[i] + N[i] * .034)) @ Matrix.Rotation(i * 1.7, 4, 'Z') @ Matrix.Diagonal((.021, .021, .021, 1)); P.copy(bell, R); P.tube([C[i] + N[i] * .008, C[i] + N[i] * .020], .004, br, 1, 5)
    ring = lambda c, n, r, w: (lambda e, f: [np.array(c) + r * (e * math.cos(t) + f * math.sin(t)) for t in np.arange(10) * 2 * PI / 10])(*(lambda n: (lambda e: (e, np.cross(n, e)))(np.cross(n, (.2, .3, 1.)) / np.linalg.norm(np.cross(n, (.2, .3, 1.)))))(np.array(n, float) / np.linalg.norm(n)))
    _deer['terret'] = {s: G[(3 * s) % 40] + GN[(3 * s) % 40] * .045 for s in (-1, 1)}; _deer['side'] = {s: B[0 if s < 0 else -1] + BN[0 if s < 0 else -1] * .02 for s in (-1, 1)}
    for s in (-1, 1): P.tube(ring(_deer['terret'][s], (0, 1, 0), .022, 0), .0045, br, 2, 6, cyc=True); P.tube(ring(_deer['side'][s], (s, 0, .1), .026, 0), .005, br, 2, 6, cyc=True)
    _deer['harness'] = P
    # bridle, on the head
    P = Parts(); c0 = (0, 1.235, 1.205); u = np.array((0, .36, .93)); L, LN = round_(c0, X, u, .008, 24); P.strap(L, LN, .022, .005, red, True); C, CN = round_((0, 1.00, 1.29), X, (0, -.30, .95), .012, 28); P.strap(C, CN, .022, .005, red, True)
    for s in (-1, 1):
        a, b = L[6 if s > 0 else 18], C[7 if s > 0 else 21]; T, TN = hug((0, 1.12, 1.25), [(a + (b - a) * t) - np.array((0, 1.12, 1.25)) for t in np.linspace(0, 1, 7)], .010); P.strap(T, TN, .018, .005, red); r = L[6 if s > 0 else 18] + np.array((s * .010, 0, 0)); P.tube(ring(r, (1, 0, 0), .017, 0), .0035, br, 2, 6, cyc=True); _deer[f'bit{s}'] = r
        P.copy(BALL + (plain((.012, .007, .005), .06, coat=1),), Matrix.Translation((s * EYE[0], *EYE[1:])) @ Matrix.Diagonal((.0226, .0226, .0226, 1)))      # eyes
    _deer['bridle'] = P
    # fur: dense everywhere but on hooves, nose and lips, and under the straps
    leg = ss(.70, .50, z); mane = ss(.40, .60, y + .25 * (1 - z) - .1 * _deer['n1']) * ss(1.06, .90, y) * ss(1.34, 1.16, z + .25 * (y - .7)) * ss(.66, .76, z) * (1 - .9 * ss(.80, .74, z) * ss(.50, .44, y)); k = .30 + .10 * ss(.75, .62, z) * (np.abs(y) < .45) + .16 * ss(-.70, -.84, y) * ss(.6, .8, z) + .25 * ss(.42, .6, y) * ss(1.05, .9, y); k = k * (1 - .62 * leg) * (1 - .80 * ss(.98, 1.08, y)); k = np.where(np.abs(x) > .10, np.where((y < .97) & (z > 1.34), .16, k), k)
    d2 = np.min([cone(V[:, None] * 0 + V[:, None], C[i], C[i + 1], 0, 0)[:, 0] - w for C, w in lines for i in range(len(C) - 1)], 0); nos = np.min([cone(V * (s, 1, 1), (.026, 1.405, 1.172), (.046, 1.384, 1.160), .013, .011) for s in (-1, 1)], 0); bare = (z < .085) | (nos < 0) | ((np.abs(x) > .045) & (np.abs(y - 1.090) < .025) & (np.abs(z - 1.302) < .021)); k[bare] = 0; dens = np.where(bare | (d2 < .004), 0, 1.) * (1 - .25 * leg); set_('furd', dens, 1e-3); set_('fur', np.where(dens > 0, k, 0), 1e-3)
    set_('maned', np.where(d2 > .02, mane, 0), .05); set_('mane', np.where(mane > .05, .45 + .55 * mane * ss(1.2, .95, z), 0), .05); print('reindeer', len(V), 'points'); _deer.update(body=o, mane=mane, leg=leg); return _deer
def coat(k):
    """Colour of every vertex for animal k, and where snow has settled on it."""
    D = _deer; V, Nn = D['V'], D['N']; x, y, z = V.T; ax = np.abs(x); back, flank, mane, face, legs = (np.array(c) for c in COATS[k % 8]); back, flank, face, legs = (np.minimum(c * np.array(WARM) * f, .80) for c, f in ((back, np.array((.98, 1.02, 1.05))), (flank, 1.), (face, 1.15), (legs, np.array((1.40, 1.58, 1.66))))); mane = np.minimum(mane * 1.3, .86); n1, n2 = np.roll(D['n1'], 0) * (1 if k % 2 else -1), D['n2']; w = lambda C, m, c: C * (1 - m[:, None]) + c * m[:, None]; zz = z + .07 * n1
    C = w(np.tile(back, (len(V), 1)), ss(1.16, .95, zz), flank); C = w(C, ss(.88, .80, zz) * ss(.70, .78, zz) * (np.abs(y) < .55) * .55, back)      # darker line low on the flank
    C = w(C, ss(.74, .66, zz) * (np.abs(y + .05) < .42) * .85, mane); C = w(C, ss(.36, .60, y + .10 * n1) * ss(1.12, .98, y) * (.60 + .40 * ss(1.28, 1.08, z)), mane); C = w(C, ss(-.70, -.80, y + .06 * n1) * ss(.68, .80, z) * ss(.21, .14, ax), mane * 1.08); C = w(C, ss(.70, .52, zz) * (1 - ss(.10, .06, ax) * 0), legs)
    C = w(C, ss(.70, .60, zz) * ss(.50, .60, z) * ss(.125, .07, ax) * .8, mane); C = w(C, ss(.215, .105, z + .05 * n2 + .03 * n1) * .62, mane * .85); C = w(C, ss(.088, .072, z), np.array((.045, .036, .030))); C = w(C, ss(1.02, 1.12, y) * .9, face); e = np.sqrt((y - 1.092) ** 2 + (z - 1.302) ** 2); C = w(C, ss(.055, .030, e) * (ax > .03) * .22, mane * .7); C = w(C, ss(1.315, 1.345, y + .01 * n2) * .75, mane * .72); nos = cone(np.c_[ax, y, z], (.026, 1.405, 1.172), (.046, 1.384, 1.160), .010, .008); C = w(C, ss(.010, -.004, nos) * .85, np.array((.04, .030, .028))); C = w(C, ss(.0, -.012, z - 1.125) * ss(1.33, 1.37, y) * .5, np.array((.06, .045, .040))); C = w(C, ss(.030, .0232, np.linalg.norm(np.c_[ax, y, z] - np.array(EYE), axis=1)) * .85, np.array((.03, .022, .018)))
    C = w(C, (ax > .10) * (z > 1.35) * (y < .97) * .5, mane * .7); C *= (1 + .13 * n2 + .20 * n1 + .16 * D['n4'])[:, None]; snow = ss(.62, .97, Nn[:, 2] + .15 * D['n3']) * np.clip(.42 + .05 * (k % 3) + 1.1 * D['n4'] + .5 * D['n3'], 0, .95) * (z > .95) * ss(1.15, 1.0, y); return np.clip(C, .01, .92), snow
def antlers(P, m, R, k, spread):
    """Bone-brown winter antlers: long beams sweeping back, up and forward again, a shovel low over the face, flattened many-pointed tops."""
    g = lambda s, x, y, z: np.array((s * (.045 + (x - .045) * k * spread), .97 + (y - .97) * k, 1.41 + (z - 1.41) * k)) + np.array([R.uniform(-.018, .018) for _ in range(3)]) * k; shovel = R.choice((-1, 1))
    for s in (-1, 1):
        q = R.uniform(.94, 1.06); B = [np.array((s * .048, .968, 1.40)), g(s, .10, .885, 1.50), g(s, .205, .765, 1.62), g(s, .315, .690, 1.79 * q), g(s, .365, .725, 1.97 * q), g(s, .350, .835, 2.11 * q), g(s, .290, .960, 2.19 * q)]; r = np.array([.0225, .0205, .0190, .0190, .0225, .0215, .0030]) * (.75 + .25 * k); P.tube(B, r, m, 7, 9, ((1, .15 * s, .1), [1, 1, .95, .85, .55, .45, .8]), tone=[0, .1, .2, .35, .5, .7, 1]); P.tube([B[0] + (0, 0, -.012), B[0] + (0, 0, .012)], [.027, .025], m, 2, 9)      # burr
        def tine(a, pts, r0, f=1., t0=.3): P.tube([a] + pts, np.r_[np.linspace(r0, r0 * .62, len(pts)), .0022], m, 5, 7, ((1, .1, .1), [1] + [f] * len(pts)), tone=np.linspace(t0, 1, len(pts) + 1))
        L = lambda t: spline(B, 20)[int(t * 120)]; up = lambda a, dx, dy, dz: a + np.array((s * dx, dy, dz)) * k * R.uniform(.8, 1.2)
        if s == shovel: e = g(s, .040, 1.18, 1.525); tine(B[0] + (0, .012, .03), [g(s, .055, 1.07, 1.50), e, up(e, -.005, .075, .035)], .0140, .45, .1); [tine(e + np.array((0, dy * .4, 0)), [up(e, .0, dy, dz * .6), up(e, .0, dy * 1.25, dz)], .0085, .5, .5) for dy, dz in ((.045, .085), (-.015, .080))]
        else: tine(B[0] + (0, .012, .03), [g(s, .060, 1.045, 1.50), g(s, .058, 1.105, 1.55)], .0115, 1, .2)
        a = L(.20); b = up(a, .035, .150, .055); tine(a, [up(a, .020, .075, .015), b, up(b, .010, .075, .060)], .0130, .6); tine(b, [up(b, .015, .020, .050), up(b, .020, .025, .095)], .0085, .7, .6); a = L(.52); tine(a, [up(a, .015, -.055, .025), up(a, .020, -.095, .085)], .0100)
        for i, t in enumerate((.57, .68, .77, .85, .925)):       # the hand: points of uneven length fanning from the back edge round to the tip, bent, now and then forked
            if R.random() > .92: continue
            t += R.uniform(-.025, .025); a = L(t); l = k * R.uniform(.65, 1.25) * (.11, .16, .21, .20, .15)[i]; e = np.array((s * R.uniform(-.30, .30), -.75 + 1.55 * (t - .57) / .36 + R.uniform(-.22, .22), 1.)); e /= np.linalg.norm(e); c = np.array((s * R.uniform(-.10, .22), -.16, .04)) * l; f = np.array((-s * .14, R.uniform(.05, .30), 0)) * l; tine(a, [a + e * l * .33 + c * .7, a + e * l * .68 + c, a + e * l + f], .0135, .6, .6)
            if R.random() < .4: b = a + e * l * .5 + c * .85; g_ = np.array((s * R.uniform(-.5, .5), R.choice((-.9, .9)), .8)); tine(b, [b + g_ * l * .16, b + g_ * l * .26 + (0, 0, l * .12)], .0085, .7, .75)
def reindeer(col, seed=0, density=1.0, red=False):
    """Returns the armature; body, fur, antlers and harness hang off it."""
    D = template(col); R = random.Random(seed * 7 + 3); size, ak, sp, nk, hd, look, turn = KIND[seed % 8]; o = D['body'].copy(); o.data = D['body'].data.copy(); me = o.data; me.attributes.new('at', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', D['V'].astype('f').ravel()); col.objects.link(o); me.materials.append(hairmat('deerfur', attr='coat', rough=.4)); C, snow = coat(seed)
    if red: C = np.where((D['V'][:, 1] > 1.375)[:, None], np.array([.7, .02, .01]), C)
    at = me.color_attributes.new('coat', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.c_[C * .9 + snow[:, None] * .25, np.ones(len(C))].astype('f').ravel()); li = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', li)  # hair can only read UV layers, so the coat colour rides in two of them
    HC = np.clip(C * 1.1, 0, .94); me.uv_layers.new(name='cuv1').data.foreach_set('uv', HC[li][:, :2].astype('f').ravel()); me.uv_layers.new(name='cuv2').data.foreach_set('uv', np.c_[HC[li][:, 2], snow[li]].astype('f').ravel())
    ad = bpy.data.armatures.new('rig'); arm = bpy.data.objects.new('rig', ad); col.objects.link(arm); vl = bpy.context.view_layer; lk = arm.name not in bpy.context.scene.collection.all_objects
    if lk: bpy.context.scene.collection.objects.link(arm)
    vl.update(); vl.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT')
    for n, (a, b, p) in BONES.items(): e = ad.edit_bones.new(n); e.head, e.tail = a, b; e.parent = ad.edit_bones[p] if p else None
    bpy.ops.object.mode_set(mode='OBJECT')
    if lk: bpy.context.scene.collection.objects.unlink(arm)
    arm.scale = size; arm['rest'] = stance(FEET[seed % 8]); arm['hold'] = [nk, hd, look, turn]; m = o.modifiers.new('arm', 'ARMATURE'); m.object = arm; o.parent = arm
    # strands are the bulk of the sleigh's memory (1.2 KB each while rendering): the film's layer jobs may use 2.5 GB, so no more of them than this
    hair(o, int(7600 * density), .125, 2, 9, 'fur', .016, .50, .73, (0, -.50, -.24), seed=seed + 1, lift=2.4); hair(o, int(1500 * density), .150, 2, 10, 'mane', .022, .45, .71, (0, -.10, -.95), seed=seed + 31, name='mane', dens='maned')
    def on(q, b): q.parent = arm; q.parent_type = 'BONE'; q.parent_bone = b; q.matrix_parent_inverse = (arm.data.bones[b].matrix_local @ Matrix.Translation((0, arm.data.bones[b].length, 0))).inverted(); return q
    def horn(N):
        t = N.n('Attribute', {'attribute_name': 'tone'}).outputs['Fac']; g = N.n('TexCoord').outputs['Object']; n = N.noise(26, 5, .6, g); c = N.mix(N.m('ADD', N.m('MULTIPLY', t, .8), N.m('MULTIPLY', n, .25)), (.230, .150, .092, 1), (.66, .56, .43, 1)); up = N.n('SeparateXYZ', Vector=N.n('NewGeometry').outputs['Normal']).outputs[2]; c = N.mix(N.m('MULTIPLY', N.step(up, .55, .95), N.step(N.noise(22, 3, .6, g), .50, .62)), c, (.85, .88, .94, 1))
        N.out(principled(N, Base_Color=c, Roughness=.62, Sheen_Weight=.35, Sheen_Roughness=.4, Normal=N.n('Bump', Strength=.45, Distance=.004, Height=N.noise(75, 4, .6, g)).outputs[0]))
    P = Parts(); b = D['bridle']; P.V, P.F, P.M, P.K, P.mats, P.n = b.V[:], b.F[:], b.M[:], b.K[:], b.mats[:], b.n; antlers(P, mat('antler', horn), R, ak, sp); on(P.finish('antler', col), 'head')
    if 'harness_mesh' not in D: q = D['harness'].finish('harness', col); D['harness_mesh'] = q.data
    else: q = bpy.data.objects.new('harness', D['harness_mesh']); col.objects.link(q)
    on(q, 'spine'); P = Parts(); dk = leather('dark', (.040, .022, .014))
    for s in (-1, 1): a, b = D[f'bit{s}'], D['terret'][s]; P.tube([a, a + (s * .035, -.13, -.015), (s * .150, .86, 1.17), (s * .192, .62, 1.155), (s * .165, .36, 1.22), b], .0052, dk, 6, 6)      # rein from the bit back to the pad, slack along the neck
    q = P.finish('rein', col); v = np.vstack(P.V)[:, 1]; wh = ss(.88, 1.0, v); wn = ss(.40, .66, v) * (1 - wh)
    for n, w in (('head', wh), ('neck', wn), ('spine', 1 - wh - wn)): g = q.vertex_groups.new(name=n); [g.add([i], float(w[i]), 'REPLACE') for i in range(len(w)) if w[i] > .001]
    m = q.modifiers.new('arm', 'ARMATURE'); m.object = arm; q.parent = arm; return arm

# ---------------- sleigh ----------------
def sleigh(col):
    
    def lacquer(N):       # deep red lacquer; where it faces up, a dusting of snow
        g = N.n('TexCoord').outputs['Object']; up = N.n('SeparateXYZ', Vector=N.n('NewGeometry').outputs['Normal']).outputs[2]; fr = N.m('MULTIPLY', N.step(N.m('ADD', up, N.m('MULTIPLY', N.m('SUBTRACT', N.noise(11, 8, .78, g), .5), 1.1)), .66, .92), .9)
        N.out(principled(N, Base_Color=N.mix(fr, N.mix(N.noise(9, 6, .7), (.26, .007, .009, 1), (.19, .004, .007, 1)), (.84, .88, .95, 1)), Roughness=N.m('ADD', .34, N.m('MULTIPLY', fr, .4)), Coat_Weight=N.m('SUBTRACT', .8, N.m('MULTIPLY', fr, .8), clamp=True), Coat_Roughness=.09, Normal=N.n('Bump', Strength=.6, Distance=.012, Height=N.m('ADD', fr, N.m('MULTIPLY', N.m('MULTIPLY', fr, N.noise(60, 5, .7, g)), .5)), Normal=N.n('Bump', Strength=.10, Distance=.0008, Height=N.noise(160, 3)).outputs[0]).outputs[0]))
    paint = mat('sleighred', lacquer); gold = plain((.86, .56, .19), .24, 1, bump=.002); iron = plain((.09, .09, .1), .35, 1); wood = scanmat('dark_wooden_planks', (.25, .1, .05))
    prof = [(-.95, 1.5), (-1.12, 1.46), (-1.13, 1.32), (-.99, 1.2), (-.93, .98), (-.9, .72), (-.78, .5), (-.5, .42), (.25, .42), (.62, .48), (.85, .66), (.98, .92), (1.16, 1.12), (1.36, 1.17), (1.42, 1.07)]; top = [(1.3, 1.24), (1.02, 1.17), (.78, .98), (.55, .86), (.2, .84), (-.12, .95), (-.42, 1.2), (-.7, 1.44)]
    def spl(P, n=9):
        out = []; Q = [P[0]] + P + [P[-1]]
        for i in range(1, len(Q) - 2):
            for k in range(n): t = k / n; a, b, c, d = map(np.array, (Q[i - 1], Q[i], Q[i + 1], Q[i + 2])); out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
        return out + [P[-1]]
    lo, hi = spl(prof), spl(top); W = lambda z: .56 + .13 * min(1, max(0, (z - .42) / .8)); b = Build(col, 'sleigh')
    for s in (-1, 1):  # bulged side panels: bridge the lower curve to the upper edge
        up = [hi[int(round((1 - i / (len(lo) - 1)) * (len(hi) - 1)))] for i in range(len(lo))]; K = 8; V = []; F = []
        for (y0, z0), (y1, z1) in zip(lo, up):
            for k in range(K + 1): t = k / K; y, z = y0 + (y1 - y0) * t, z0 + (z1 - z0) * t; V.append((s * (W(z) + .035 * math.sin(PI * t)), y, z))
        n = K + 1; F = [(i * n + k, i * n + k + 1, (i + 1) * n + k + 1, (i + 1) * n + k) for i in range(len(lo) - 1) for k in range(K)]; me = bpy.data.meshes.new('side'); me.from_pydata(V, [], F); me.materials.append(paint); me.shade_smooth(); o = bpy.data.objects.new('side', me); q = o.modifiers.new('t', 'SOLIDIFY'); q.thickness = .035; q.offset = 0; col.objects.link(o)
        edge = lo + hi; tube(col, [Vector((s * (W(z) + .01), y, z)) for y, z in edge[::4]], .019, gold, 4, True); inn = [((y - .1) * .8 + .1, (z - .72) * .62 + .72) for y, z in lo[8:-22]]; tube(col, [Vector((s * (W(z) + .052), y, z)) for y, z in inn[::4]], .006, gold)
        for i in range(3): R0 = .1 * (1 - i * .26); tube(col, [Vector((s * (W(.7) + .055), .05 + math.cos(t * .6) * R0 * (1 - t * .055) * (1 if i % 2 else -1) + (i - 1) * .27, .68 + math.sin(t * .6) * R0 * (1 - t * .055))) for t in range(16)], .006, gold)
        run = [Vector((s * .52, y, z)) for y, z in ((-1.35, .1), (-1.1, .045), (0, .035), (1.1, .04), (1.6, .13), (1.92, .42), (1.9, .74), (1.68, .84), (1.56, .7), (1.66, .6))]; tube(col, run, [.02] * 7 + [.018, .015, .01], iron, 4)
        for y in (-.75, .0, .7): tube(col, [Vector((s * .52, y - .1, .04)), Vector((s * .5, y, .24)), Vector((s * .46, y + .04, .45))], .017, iron); tube(col, [Vector((s * .52, y + .16, .04)), Vector((s * .5, y + .04, .26))], .012, iron)
        # lantern on a wrought bracket, high enough to be seen over the back and to light the driver's face
        L = lib('Lantern_01'); M = TRS(s * .855, .80, 1.155, 0, 1.25); [put(col, l, M @ (l.matrix_basis if 'glass' in l.name else Matrix())) for n, l in L.items()]; tube(col, [Vector((s * .855, .80, z)) for z in (1.262, 1.278, 1.300, 1.322)], [.006, .013, .010, .002], glow((1, .50, .17), 60), 2); light(col, Vector((s * .855, .80, 1.295)), 34, .035, (1, .52, .2), 'POINT')
        tube(col, [Vector((s * .69, .80, .95)), Vector((s * .75, .80, 1.02)), Vector((s * .80, .80, 1.10)), Vector((s * .855, .80, 1.142)), Vector((s * .905, .80, 1.120)), Vector((s * .895, .80, 1.075)), Vector((s * .865, .80, 1.085))], [.012, .012, .011, .010, .008, .006, .004], iron); tube(col, [Vector((s * .855 + math.cos(t) * .062, .80 + math.sin(t) * .062, 1.150)) for t in np.arange(10) * PI / 5], .006, iron, 2, True)
    # tub, crowned across its width so the lacquer catches long clean reflections
    K = 14; crown = lambda y, z: .075 * max(0., min(1., (-y - .55) / .3)) * (1 - .5 * max(0., (z - 1.15) / .35)); xs = [-1 + 2 * k / K for k in range(K + 1)]
    V = [(u * W(z) * .985, y - crown(y, z) * (1 - u * u), z) for y, z in lo for u in xs]; me = bpy.data.meshes.new('tub'); me.from_pydata(V, [], [(i * (K + 1) + k, i * (K + 1) + k + 1, (i + 1) * (K + 1) + k + 1, (i + 1) * (K + 1) + k) for i in range(len(lo) - 1) for k in range(K)]); me.materials.append(paint); me.shade_smooth(); o = bpy.data.objects.new('tub', me); q = o.modifiers.new('t', 'SOLIDIFY'); q.thickness = .035; col.objects.link(o)
    tube(col, [Vector((x, -.96 - .06 * (1 - (x / .69) ** 2), 1.518 + .035 * (1 - (x / .69) ** 2))) for x in (-.68, -.55, -.4, -.2, 0, .2, .4, .55, .68)], .026, gold, 4)
    back = sorted([(z, y) for y, z in lo if y < -.6 and z < 1.24]); bz, by = [q[0] for q in back], [q[1] for q in back]
    def B(u, z, d=.012): y = float(np.interp(z, bz, by)); return Vector((u * W(z) * .985, y - crown(y, z) * (1 - u * u) - d - .037, z))   # point on the outside of the back panel
    def line(pts, r, cyc=False, d=.006): tube(col, [B(u, z, d) for u, z in pts], r, gold, 3, cyc)
    def frame(k, z0, z1, c, r):  # panel outline with scooped corners
        P = []
        for su, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            cu, cz = su * k, z0 if sz < 0 else z1; arc = [(cu - su * c / .6 * math.sin(a), cz - sz * c * math.cos(a)) for a in (0, .4, .8, 1.2, 1.571)]; P += arc if su * sz > 0 else arc[::-1]
        Q = []
        for (u0, za), (u1, zb) in zip(P, P[1:] + P[:1]): n = max(1, int(math.hypot((u1 - u0) * .65, zb - za) / .05)); Q += [(u0 + (u1 - u0) * i / n, za + (zb - za) * i / n) for i in range(n)]
        line(Q, r, True)
    frame(.86, .56, 1.17, .07, .010); frame(.79, .60, 1.13, .06, .0045)
    zc = .865
    for i in range(6):  # snowflake
        a = i * PI / 3 + PI / 6; e = lambda q, o=0: ((math.cos(a) * q - math.sin(a) * o) / .64, zc + math.sin(a) * q + math.cos(a) * o); line([e(.0), e(.06), e(.13), e(.165)], .0065); [line([e(q), e(q + .035, s * .038)], .0045) for q in (.065, .11) for s in (-1, 1)]
    def spiral(u, z, R0, turns, a0, s, r=.006): line([(u + s * math.cos(a0 + q * .5) * R0 * (1 - q * .5 / (turns * 6.6)) / .64, z + math.sin(a0 + q * .5) * R0 * (1 - q * .5 / (turns * 6.6))) for q in range(int(turns * 12.6))], r)
    for s in (-1, 1):  # mirrored scrolls and leaves
        spiral(s * .50, zc + .11, .088, 1.5, PI * 1.2, s); spiral(s * .50, zc - .11, .088, 1.5, -PI * .2 + PI, -s if False else s); spiral(s * .30, zc + .175, .036, 1.2, 0, -s, .0045); spiral(s * .30, zc - .175, .036, 1.2, PI, -s, .0045); line([(s * (.34 + .34 * q), zc + .035 * math.sin(q * PI * 2)) for q in (0, .17, .33, .5, .67, .83, 1)], .0055)
    brass = plain((.78, .52, .2), .22, 1)
    for i in range(11): c = B(-.84 + 1.68 * i / 10, .50, .016); sculpt('bell', lambda p, c=np.array(c): np.maximum(np.linalg.norm(p - c, axis=-1) - .024, -np.maximum(np.abs(p[..., 0] - c[0]) - .003, p[..., 2] - c[2] + .004)), tuple(np.array(c) - .03), tuple(np.array(c) + .03), .004, brass, col, 1)
    line([(-.94 + 1.88 * i / 20, .525) for i in range(21)], .007); line([(-.95 + 1.9 * i / 20, 1.215) for i in range(21)], .009)
    for x in (-.52, .52): tube(col, [Vector((x, -.9, .1)), Vector((x, 0, .1)), Vector((x, .9, .1))], .008, iron)
    for y in (-.75, 0, .7): b.box(-.52, .52, y - .03, y + .03, .3, .36, wood)
    lea = scanmat('brown_leather', None, 1, .6); se = sculpt('seat', lambda p: smin(np.linalg.norm(np.maximum(np.abs(p - np.array((0, -.3, .72))) - np.array((.52, .24, .05)), 0), axis=-1) - .07, np.linalg.norm(np.maximum(np.abs(p - np.array((0, -.62, 1.02))) - np.array((.52, .03, .26)), 0), axis=-1) - .06, .04) + .012 * np.cos(p[..., 0] * 21) * np.cos((p[..., 1] + p[..., 2]) * 21), (-.7, -.8, .5), (.7, .1, 1.45), .018, lea, col); b.finish()

# ---------------- santa ----------------
def fur(col, name, f, lo, hi, n, L=.02, res=.012, comb=(0, 0, -.25), curl=.003, rough=.02, clump=.4, kids=30, seed=1, rnd=.45):
    """White fur or hair: a sculpted form with hair on it."""
    o = sculpt(name, f, tuple(lo), tuple(hi), res, plain((.80, .78, .74), .95), col); o.data.materials.append(hairmat('whitefur', (.97, .95, .91), rough=.45)); hair(o, n, L, 2, round(kids * .6), None, rough, clump, .44, comb, rnd, seed=seed, name='trim', curl=curl); return o
def santa(col, O=Vector((-.2, -.2, .93))):
    """Seated and leaning back, facing +y, forearms resting, the reins in his gloves. O is the seat point. Returns where each fist holds its rein, and the empty that turns his head."""
    ox = np.array(O); v_ = np.array
    def vel(N):
        c, r, n = scan(N, 'velour_velvet', 1.6, .3, .002); g = N.n('TexCoord').outputs['Object']; up = N.n('SeparateXYZ', Vector=N.n('NewGeometry').outputs['Normal']).outputs[2]; dust = N.m('MULTIPLY', N.m('MULTIPLY', N.step(up, .35, .95), N.step(N.m('ADD', N.noise(85, 4, .75, g), N.m('MULTIPLY', N.noise(7, 3, .6, g), .35)), .74, .84)), .75); base = N.mix(.15, N.mix(N.noise(5, 4, .6, g), (.300, .007, .010, 1), (.400, .012, .014, 1)), c)
        N.out(principled(N, Base_Color=N.mix(dust, base, (.85, .88, .94, 1)), Roughness=.82, Sheen_Weight=.7, Sheen_Roughness=.4, Sheen_Tint=(1, .42, .36, 1), Normal=N.n('Bump', Strength=.25, Distance=.008, Height=N.noise(20, 5, .6, g), Normal=n).outputs[0]))
    red = mat('velvet', vel); blk = leather('black', (.016, .014, .013)); glo = leather('glove', (.052, .026, .013)); br = plain((.80, .53, .19), .24, 1)
    SH = {s: v_((s * .225, -.055, .575)) for s in (-1, 1)}; EL = {s: v_((s * .355, .115, .285)) for s in (-1, 1)}; H = {s: v_((s * .165, .435, .275)) for s in (-1, 1)}; crease = lambda u: (1 - np.abs(np.sin(u))) ** 2
    def along(p, a, b): d = b - a; return ((p - a) @ d) / (d @ d)
    def coat(P, wrinkle=True, arms=True):
        p = P - ox; q = p + .022 * np.sin(p[..., (1, 2, 0)] * 15 + 1.3); d = cone(p, (0, .055, .115), (0, .035, .33), .275, .262, (1.10, .95, 1)); d = smin(d, cone(p, (0, -.01, .36), (0, -.045, .54), .245, .190, (1.12, .85, 1)), .1); d = smin(d, cone(p, (-.165, -.05, .585), (.165, -.05, .585), .108, .108), .09); d = smin(d, cone(p, (0, -.045, .62), (0, -.02, .71), .12, .09), .06)
        if wrinkle: z = p[..., 2]; d = d - .026 * crease(q[..., 2] * 19 + q[..., 0] * 4 + 2.0 * np.sin(q[..., 0] * 6 + .8)) * np.exp(-((z - .32) / .07) ** 2) - .022 * crease(q[..., 0] * 13 + 1.1 + q[..., 2] * 7) * np.exp(-((z - .46) / .10) ** 2) - .018 * crease(q[..., 0] * 11 + q[..., 1] * 9) * np.exp(-((z - .10) / .09) ** 2)
        for s in (-1, 1) if arms else ():
            a, b, c = SH[s], EL[s], H[s] - (H[s] - EL[s]) * .22; arm = smin(cone(p, a, b - (0, 0, .012), .112, .098), cone(p, b - (0, 0, .012), c, .100, .078), .03)
            if wrinkle: t1, t2 = along(q, a, b), along(q, b, c); arm = arm - .020 * crease(t1 * 7.5 + q[..., 0] * 11 - q[..., 1] * 6) * ss(.15, .9, t1) * ss(1.25, .95, t1) - .024 * crease(t2 * 7.5 + q[..., 2] * 12 + .6) * ss(1.1, .1, t2) * ss(-.25, .05, t2)
            d = smin(d, arm, .045); th = cone(p, (s * .125, .06, .055), (s * .165, .50, .080), .140, .108)
            if wrinkle: th = th - .026 * crease(q[..., 1] * 14 + q[..., 0] * 11 + q[..., 2] * 7) * ss(.20, .38, p[..., 1])
            d = smin(d, th, .06); d = smin(d, cone(p, (s * .165, .50, .080), (s * .17, .575, -.16), .106, .092) - .018 * crease(q[..., 2] * 24 + q[..., 0] * 12), .04)
        return d
    sculpt('coat', coat, tuple(ox + (-.55, -.42, -.30)), tuple(ox + (.55, .74, .85)), .0115, red, col, 2)
    def surf(x, z, lo=.05, hi=.6):      # front of the coat at that place
        for _ in range(18): m = (lo + hi) / 2; lo, hi = (m, hi) if coat(ox + v_((x, m, z)), False) < 0 else (lo, m)
        return v_((x, lo, z))
    def rope(name, pts, r, n, L=.017, res=.0105, sq=None, **k):       # fur trim along a line
        pts = spline(pts, 3); r = np.broadcast_to(r, (len(pts),)); f = lambda P: np.min([cone(P - ox, a, b, ra, rb) for a, b, ra, rb in zip(pts[:-1], pts[1:], r[:-1], r[1:])], 0); return fur(col, name, f, ox + pts.min(0) - r.max() - .02, ox + pts.max(0) + r.max() + .02, n, L, res, **k)
    rope('placket', [surf(0, z) + (0, .006, 0) for z in (.60, .52, .44, .37, .31)], .021, 520, .009); rope('placket2', [surf(0, z) + (0, .006, 0) for z in (.175, .13)], .021, 130, .009); rope('hem', [v_((-.315, -.10, .015)), v_((-.315, .05, .035)), v_((-.285, .20, .125)), v_((-.215, .285, .200)), v_((-.12, .32, .205)), v_((0, .33, .150)), v_((.12, .32, .205)), v_((.215, .285, .200)), v_((.285, .20, .125)), v_((.315, .05, .035)), v_((.315, -.10, .015))], .034, 1500, .014)
    a = np.linspace(-2.75, 2.75, 15); rope('collar', [v_((math.sin(t) * (.150 + .012 * math.cos(t)), -.035 + math.cos(t) * .128 + .02 * (math.cos(t) > .5), .672 - .055 * (math.cos(t) + 1) / 2 - .012 * abs(math.sin(t)))) for t in a], .044, 1500, .0135)
    for s in (-1, 1):
        d = H[s] - EL[s]; d /= np.linalg.norm(d); a, b = H[s] - d * .100, H[s] - d * .062; fur(col, 'cuff', lambda P: cone(P - ox, a, b, .068, .070), ox + np.minimum(a, b) - .10, ox + np.maximum(a, b) + .10, 520, .012)
        def fist(P):
            p = P - ox - H[s]; p = p * (s, 1, 1); g = cone(p, (.014, -.055, -.008), (.014, -.005, .0), .034, .040, (.85, 1, 1.05)); L = None
            for i in range(4):
                z = .032 - .0205 * i; e = .004 * (i in (1, 2)); F = [(.034, .018, z), (.018, .052 + e, z), (-.018, .050 + e, z), (-.030, .018, z - .002)]
                for u, w in zip(F[:-1], F[1:]): c = cone(p, u, w, .0128, .0125); L = c if L is None else np.minimum(L, c)
            return smin(smin(g, L, .008), smin(cone(p, (-.004, -.030, .030), (-.022, .004, .047), .0165, .0145), cone(p, (-.022, .004, .047), (-.010, .034, .050), .0145, .0120), .006), .010)
        sculpt('mitt', fist, tuple(ox + H[s] - .11), tuple(ox + H[s] + .09), .0058, glo, col, 1); sculpt('boot', lambda P: smin(cone(P - ox, (s * .17, .565, -.13), (s * .17, .585, -.36), .078, .062), cone(P - ox, (s * .17, .59, -.385), (s * .185, .72, -.40), .055, .050, (1, 1, .9)), .04), tuple(ox + (s * .17 - .12, .45, -.47)), tuple(ox + (s * .17 + .12, .82, -.03)), .013, blk, col)
    sculpt('belt', lambda P: np.maximum(np.abs(coat(P, False, False) - .014) - .012, np.abs(P[..., 2] - ox[2] - .235 - .05 * (P[..., 1] - ox[1])) - .036), tuple(ox + (-.36, -.32, .15)), tuple(ox + (.36, .40, .34)), .008, blk, col, 1)
    k = surf(0, .25) + (0, .038, 0); P = Parts(); P.tube([ox + k + v_((x, 0, z)) for x, z in ((-.045, -.036), (0, -.038), (.045, -.036), (.047, 0), (.045, .036), (0, .038), (-.045, .036), (-.047, 0))], .0062, br, 3, 6, cyc=True); P.tube([ox + k + (0, .004, -.034), ox + k + (0, .006, 0), ox + k + (0, .004, .034)], .004, br, 2, 6); P.finish('buckle', col)
    # head: made straight ahead at h, hung on an empty at the neck so it can turn
    h = ox + v_((0, -.015, .845)); hub = bpy.data.objects.new('santahead', None); hub.location = Vector(h + (0, -.02, -.10)); col.objects.link(hub); before = set(col.objects); cc = lambda P, a, b, ra, rb, sq=(1, 1, 1): cone(P, a, b, ra, rb, sq)
    def face(P):
        p = P - h; m = p.copy(); m[..., 0] = np.abs(m[..., 0]); d = smin(cc(p, (0, -.008, .040), (0, .002, -.030), .098, .088, (.84, 1.03, 1)), cc(p, (0, .035, -.075), (0, .050, -.085), .045, .040), .04); d = smin(d, cc(m, (.040, .068, -.012), (.046, .064, -.018), .029, .028), .022); d = smin(d, cc(m, (.010, .090, .046), (.050, .076, .042), .013, .012), .015)
        d = smax(d, -cc(m, (.031, .110, .022), (.036, .108, .021), .013, .013), .014); d = smin(d, cc(p, (0, .092, .024), (0, .114, -.006), .010, .0155), .012); d = smin(d, cc(p, (0, .119, -.012), (0, .121, -.013), .0175, .017), .008); d = smin(d, cc(m, (.0145, .107, -.0155), (.0150, .106, -.016), .0100, .0095), .006)
        lid = np.linalg.norm(m - v_((.0335, .0850, .0205)), axis=-1) - .0176; up = np.maximum(lid, 0.0240 - .14 * (m[..., 0] - .0335) - m[..., 2]); lo = np.maximum(lid, m[..., 2] - .0162 + .12 * (m[..., 0] - .0335)); return smin(d, np.minimum(up, lo), .005)
    def skin(N):
        t = N.n('Attribute', {'attribute_name': 'rosy'}).outputs['Fac']; g = N.n('TexCoord').outputs['Object']; N.out(principled(N, Base_Color=N.mix(N.m('MULTIPLY', t, N.m('ADD', .7, N.m('MULTIPLY', N.noise(60, 4, .6, g), .6)), clamp=True), (.60, .345, .250, 1), (.60, .145, .110, 1)), Roughness=.52, Subsurface_Weight=.2, Subsurface_Scale=.012, Normal=N.n('Bump', Strength=.2, Distance=.002, Height=N.noise(240, 4, .6, g)).outputs[0]))
    hd = sculpt('head', face, tuple(h - .135), tuple(h + .15), .0042, mat('skin', skin), col, 1); V = v_([v.co for v in hd.data.vertices]) - h; X = np.abs(V[:, 0]); r = np.maximum(np.exp(-((X - .046) ** 2 + (V[:, 1] - .09) ** 2 + (V[:, 2] + .014) ** 2) / .022 ** 2), np.exp(-((V ** 2) @ v_((1, 0, 0)) + (V[:, 1] - .132) ** 2 + (V[:, 2] + .014) ** 2) / .019 ** 2)); hd.data.attributes.new('rosy', 'FLOAT', 'POINT').data.foreach_set('value', r.astype('f'))
    P = Parts(); ball = bell_part()[1]; uv = [(math.cos(a) * math.sin(b), math.cos(b), math.sin(a) * math.sin(b)) for b in np.linspace(.001, PI - .001, 12) for a in np.arange(16) * PI / 8]; F = [(i * 16 + j, (i + 1) * 16 + j, (i + 1) * 16 + (j + 1) % 16, i * 16 + (j + 1) % 16) for i in range(11) for j in range(16)]; tone = np.repeat([1, 1, .7, .6, .1, 0, 0, 0, 0, 0, 0, 0], 16)
    def eye(N): t = N.n('Attribute', {'attribute_name': 'tone'}).outputs['Fac']; c = N.mix(N.step(t, .2, .4), (.62, .60, .57, 1), (.06, .10, .15, 1)); N.out(principled(N, Base_Color=N.mix(N.step(t, .92, .97), c, (.004, .004, .005, 1)), Roughness=.05, Coat_Weight=1.))
    for s in (-1, 1): P.add(v_(uv) * .0163 + h + (s * .0335, .0862, .0205), F, mat('santaeye', eye), tone)
    P.finish('eyes', col)
    box = lambda *q: (h + np.min(q, 0), h + np.max(q, 0)); L = lambda f: (lambda P: f(P - h)); wide = lambda p: np.concatenate([np.abs(p[..., :1]), p[..., 1:]], -1)
    fur(col, 'beard', L(lambda p: (lambda m: smin(smin(cc(m, (.082, .012, .012), (.062, .050, -.058), .016, .030), cc(p, (0, .066, -.082), (0, .085, -.150), .066, .072, (1.18, .72, 1)), .04), cc(p, (0, .085, -.150), (0, .100, -.290), .072, .022, (1.10, .72, 1)), .04))(wide(p)) + .006 * np.sin(p[..., 0] * 90 + 5 * np.sin(p[..., 2] * 22))), h + (-.15, -.04, -.36), h + (.15, .20, .06), 2400, .046, .0095, (0, .06, -1.), .006, .007, .6, 30, 3, .2)
    for s in (-1, 1): fur(col, 'moustache', L(lambda p: smin(cc(p * (s, 1, 1), (.008, .112, -.049), (.036, .106, -.061), .0095, .0115), cc(p * (s, 1, 1), (.036, .106, -.061), (.078, .080, -.060), .0115, .004), .01)), h + (min(0, s * .10) - .015, .05, -.08), h + (max(0, s * .10) + .015, .14, -.01), 420, .017, .0055, (s * .95, .06, -.6), .002, .006, .6, 26, 5, .2); sculpt('eyebrow', L(lambda p: cc(p * (s, 1, 1), (.015, .101, .0560), (.056, .083, .0455), .0072, .0045) + .0012 * np.sin(p[..., 0] * 900 + p[..., 2] * 500)), tuple(h + (min(0, s * .07) - .005, .07, .03)), tuple(h + (max(0, s * .07) + .005, .12, .07)), .0035, plain((.80, .78, .74), .95), col, 1)
    fur(col, 'curls', L(lambda p: (lambda m: smin(cc(m, (.072, -.026, .068), (.058, -.046, -.058), .024, .034), cc(p, (0, -.056, .055), (0, -.064, -.068), .052, .048, (1.25, .75, 1)), .04))(wide(p)) + .005 * np.sin(p[..., 0] * 80 + 3 * np.sin(p[..., 2] * 30))), h + (-.14, -.15, -.16), h + (.14, .06, .13), 1500, .040, .0095, (0, -.10, -1.), .006, .010, .55, 28, 4, .3)
    J = [(0, -.012, .110), (0, -.034, .182), (.018, -.066, .243), (.072, -.098, .268), (.130, -.120, .226), (.160, -.130, .140), (.166, -.132, .075)]; rr = [.108, .102, .084, .063, .045, .031, .020]
    def hat(P):
        p = P - h; q = p + .012 * np.sin(p[..., (1, 2, 0)] * 26 + .7); d = None
        for i in range(6): c = cone(p, J[i], J[i + 1], rr[i], rr[i + 1]); d = c if d is None else smin(d, c, .022)
        return np.maximum(d - (.015 * crease(q[..., 2] * 24 + q[..., 0] * 14) + .009 * crease(q[..., 0] * 28 - q[..., 2] * 18 + 1)) * ss(.12, .18, p[..., 2] + .8 * p[..., 0]), .100 + .16 * p[..., 1] - p[..., 2] - 9 * np.maximum(p[..., 0] - .128, 0))
    sculpt('hat', hat, tuple(h + (-.17, -.21, -.01)), tuple(h + (.25, .16, .37)), .0075, red, col, 1); ring = lambda P: (lambda p: np.sqrt((np.sqrt((p[..., 0] / .108) ** 2 + ((p[..., 1] + .010) / .117) ** 2) - 1) ** 2 * .0126 + ((p[..., 2] - .110 - .16 * p[..., 1]) * .82) ** 2) - .0255)(P - h); fur(col, 'brim', ring, h + (-.17, -.18, .03), h + (.17, .17, .20), 1500, .0128, comb=(0, 0, -.10)); fur(col, 'pom', lambda P: np.linalg.norm(P - h - v_((.166, -.134, .045)), axis=-1) - .034, h + (.11, -.19, -.01), h + (.22, -.08, .10), 520, .017)
    for o in set(col.objects) - before: o.parent = hub; o.matrix_parent_inverse = hub.matrix_basis.inverted()
    hub.scale = (1.07,) * 3; return {s: Vector(ox + H[s]) for s in (-1, 1)}, hub

def bow(P, M, w, m, r=.055):
    """A tied ribbon bow: two flattened loops, a knot and two tails, lying on the top of a parcel."""
    X, Y, Z = (np.array((M.to_3x3() @ Vector(e)).normalized()) for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))); c = np.array(M.translation); at = lambda x, y, z: c + X * x + Y * y + Z * z
    def band(pts, w): C = spline([at(*p) for p in pts], 5); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; A = np.tile(Y, (len(C), 1)); A = A - T * (A * T).sum(1)[:, None]; A /= np.linalg.norm(A, axis=1)[:, None]; B = np.cross(T, A); h = w / 2; P.sweep(C, A, B, [(-h, -.0008), (-h, .0008), (h, .0008), (h, -.0008)], m)
    for s in (-1, 1): band([(0, 0, .006), (s * r * .45, .002, r * .55), (s * r * 1.0, .006, r * .62), (s * r * 1.12, .006, r * .25), (s * r * .6, .002, .006), (0, 0, .004)], w); band([(0, 0, .006), (s * r * .55, -s * r * .35, .012), (s * r * 1.0, -s * r * .95, .004), (s * r * 1.15, -s * r * 1.25, .003)], w * .9)
    band([(-w * .5, 0, .002), (-w * .35, 0, .016), (w * .35, 0, .016), (w * .5, 0, .002)], w * .9)
def sack(col):
    """Burlap sack beside Santa, open at the top, wrapped presents standing in it."""
    bur = scanmat('poly_wool_herringbone', (.40, .27, .15), 1.4, .8, .004, keep=.2); c = np.array((.30, -.50, 1.02))
    def f(P):
        p = P - c; q = p + .02 * np.sin(p[..., (1, 2, 0)] * 13); d = smin(cone(p, (0, 0, -.13), (.01, 0, .20), .265, .235, (1.02, .85, 1)), cone(p, (.01, 0, .26), (.01, 0, .36), .215, .215, (1.05, .85, 1)), .06); a = np.arctan2(p[..., 1], p[..., 0]); d = d - .012 * (1 - np.abs(np.sin(a * 5.5 + 3 * p[..., 2] + 2 * np.sin(q[..., 2] * 7)))) ** 2 * ss(-.25, .2, p[..., 2]) - .016 * np.exp(-((p[..., 2] - .40 - .02 * np.sin(a * 3)) / .035) ** 2)
        d = np.maximum(d, p[..., 2] - .42 - .025 * np.sin(a * 2 + 1)); return smax(d, -np.maximum(cone(p, (.01, 0, .34), (.01, 0, .60), .185, .20, (1.05, .85, 1)), .30 - p[..., 2]), .012)
    sculpt('sack', f, tuple(c + (-.36, -.30, -.45)), tuple(c + (.36, .30, .50)), .0125, bur, col, 2)
    b = Build(col, 'gifts'); P = Parts(); satin = lambda k: plain(k, .32, coat=.2); gold, cream, redr = satin((.78, .52, .17)), satin((.80, .74, .62)), satin((.55, .02, .025))
    for x, y, z, sx, sy, sz, a, tx, ty, paper, rb in ((.175, -.52, 1.33, .19, .17, .27, .35, .06, -.10, (.016, .120, .060), gold), (.405, -.57, 1.34, .20, .18, .22, -.30, -.05, .09, (.62, .56, .45), redr), (.300, -.41, 1.33, .17, .15, .21, .85, -.12, .02, (.360, .014, .020), cream)):
        M = TRS(x, y, z, a, 1, tx, ty); b.M = M; hx, hy = sx / 2, sy / 2; b.box(-hx, hx, -hy, hy, 0, sz, plain(paper, .42, coat=.1), .005); w, e = .024, .0022
        for box in ((-w / 2, w / 2, -hy - e, hy + e, -e, sz + e), (-hx - e, hx + e, -w / 2, w / 2, -e, sz + e)): b.box(*box, rb, .001)
        bow(P, M @ Matrix.Translation((0, 0, sz + e)) @ Matrix.Rotation(.6, 4, 'Z'), .024, rb, .062)
    b.finish(); P.finish('bows', col)

def team(col, y0=3.05, gap=2.6, pairs=4, density=1.0, phase=0.0):
    """The whole rig, sleigh at the origin, heading +y. Returns the reindeer armatures."""
    sleigh(col); H, hub = santa(col); sack(col); A = []; dk = leather('dark', (.040, .022, .014))
    for i in range(pairs):
        for s in (-1, 1): a = reindeer(col, i * 2 + (s > 0), density * (.7 if i == 0 else .62), red=False); a.location = (s * .52 + (.02, -.015, .01, -.02)[i] * s, y0 + i * gap + (.05, -.04, -.03, .06)[i] * s, 0); a.rotation_euler[2] = (.022, -.018, .012, -.026)[i] - .012 * s; a['ph'] = (i * .19 + (.07 if s > 0 else 0)) % 1; A.append(a)
    A[0]['santa'] = hub; [set_pose(a, phase + a['ph']) for a in A]; D = _deer
    def line(pts, ties, r, m=dk):       # pts: points of the line; ties: (index, animal) for the points that belong to one
        o = tube(col, [Vector(p) for p in pts], r, m, 2)
        for k in {id(a): a for _, a in ties}.values(): hook(o, [3 * i + j for i, a in ties if a is k for j in range(3)], k)
        return o
    at = lambda a, p: np.array(a.matrix_basis @ Vector(p))
    for s in (-1, 1):
        col_ = [A[2 * i + (s > 0)] for i in range(pairs)]; h = np.array(H[s])
        # the driving rein: from the fist, over the rim of the dash, through the rings on each back
        P = [h + (0, -.03, -.045), h + (0, .01, .0), h + (0, .06, .012), np.array((s * .24, .85, 1.235)), np.array((s * .30, 1.31, 1.270))]; T = []; t0 = at(col_[0], D['terret'][s]); P.append((P[-1] + t0) / 2 - (0, 0, .055))
        for i, a in enumerate(col_):
            t = at(a, D['terret'][s]); T += [(len(P) + j, a) for j in range(2)]; P += [t - (0, .02, 0), t + (0, .03, 0)]
            if i + 1 < pairs: u = at(col_[i + 1], D['terret'][s]); P += [t + (u - t) * f - (0, 0, d) for f, d in ((.25, .040), (.5, .058), (.75, .042))]
        line(P, T, .0065); tube(col, [Vector(h + p) for p in ((0, .0, -.02), (0, -.01, -.07), (-s * .02, .02, -.135), (-s * .05, .07, -.115), (-s * .06, .10, -.09), (-s * .045, .06, -.105), (-s * .03, .02, -.075))], .006, dk, 2)
        # traces: one strap down each side of the file, from every breast band back to the bar on the runners
        for q in (-1, 1):
            P, T = [np.array((s * .52 + q * .20, 1.78, .80))], []
            for i, a in enumerate(col_):
                e = [at(a, p) for p in ((q * .285, -.98, .80), (q * .318, -.55, .855), D['side'][q] + (q * .008, 0, 0))]; T += [(len(P) + (i > 0) + j, a) for j in range(3)]
                if i: P.append((P[-1] + e[0]) / 2 - (0, 0, .045))
                P += e
            line(P, T, .0095)
        tube(col, [Vector((s * .52 + q, 1.78, .80)) for q in (-.23, -.1, 0, .1, .23)], [.016, .020, .022, .020, .016], plain((.20, .105, .05), .45), 3)
    for i in range(pairs): a, b = A[2 * i], A[2 * i + 1]; u, v = at(a, D['side'][1]), at(b, D['side'][-1]); line([u, u + (v - u) * .25 - (0, 0, .035), (u + v) / 2 - (0, 0, .05), u + (v - u) * .75 - (0, 0, .035), v], [(0, a), (4, b)], .008)
    return A
