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
def sculpt(name, f, lo, hi, res, m, col=None, smooth=2):
    ax = [np.arange(l, h + res, res) for l, h in zip(lo, hi)]; g = np.stack(np.meshgrid(*ax, indexing='ij'), -1).astype('f4'); d = np.concatenate([f(g[i:i + 24]) for i in range(0, len(g), 24)]); v, t, _, _ = marching_cubes(d, 0); v = v * res + np.array(lo)
    me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], t[:, ::-1].tolist() if signed(v, t) < 0 else t.tolist()); me.materials.append(m); me.shade_smooth(); o = bpy.data.objects.new(name, me)
    if smooth: q = o.modifiers.new('s', 'SMOOTH'); q.iterations = smooth; q.factor = .5
    if col: col.objects.link(o)
    return o
def signed(v, t): return np.einsum('ij,ij->i', v[t[:, 0]], np.cross(v[t[:, 1]], v[t[:, 2]])).sum()
def hair(o, n, length, m_idx, kids=12, group=None, rough=.02, clump=.2, root=.35, comb=(0, -.6, -.35), rnd=.25, seed=1, name='fur', curl=None):
    ps = o.modifiers.new(name, 'PARTICLE_SYSTEM').particle_system; s = ps.settings; ps.seed = seed; s.type = 'HAIR'; s.count = n; s.hair_length = length; s.hair_step = 4; s.render_step = 4; s.display_step = 3; s.use_advanced_hair = True; s.normal_factor = .012; s.object_align_factor = tuple(c * length * .55 for c in comb); s.factor_random = rnd * length * .3
    s.child_type = 'INTERPOLATED'; s.rendered_child_count = kids; s.child_percent = 1; s.clump_factor = clump; s.roughness_1 = rough * .5; s.roughness_2 = rough; s.roughness_endpoint = rough; s.root_radius = root; s.tip_radius = .05; s.radius_scale = .0022; s.material = m_idx; s.length_random = .35; s.use_modifier_stack = True
    if curl: s.kink = 'CURL'; s.kink_amplitude = curl; s.kink_frequency = 3
    if group: ps.vertex_group_density = group + 'd'; ps.vertex_group_length = group
    return ps
def hairmat(key, color=None, attr=None, rough=.35):
    def f(N):
        b = N.n('BsdfHairPrincipled', {'parametrization': 'COLOR', 'model': 'CHIANG'}); hi = N.n('HairInfo'); c = N.attr(attr).outputs[0] if attr else None; src = c or (*color, 1)
        if attr: u1, u2 = (N.n('SeparateXYZ', Vector=N.n('Attribute', {'attribute_name': q}).outputs['Vector']) for q in ('cuv1', 'cuv2')); src = N.n('CombineColor', i0=u1.outputs[0], i1=u1.outputs[1], i2=u2.outputs[0]).outputs[0]
        k = N.n('MapRange', i0=hi.outputs['Random'], i1=0, i2=1, i3=.7, i4=1.2).outputs[0]; kk = N.n('CombineColor', i0=k, i1=k, i2=k); cc = N.mix(1., src, kk.outputs[0], 'MULTIPLY'); nt = N.nt; nt.nodes.remove(b)  # plain shading: true hair scattering needs dozens of bounces to look white
        d = N.n('MixShader', i0=.35, i1=N.n('BsdfDiffuse', Color=cc), i2=N.n('BsdfTranslucent', Color=cc)); N.out(N.n('MixShader', i0=.07, i1=d, i2=N.n('BsdfAnisotropic', Color=(1, .95, .9, 1), Roughness=rough)))
    return mat(key, f)
def tube(col, pts, rad, m, res=3, cyclic=False, parent=None):
    c = bpy.data.curves.new('tube', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = 1; c.bevel_resolution = res; c.use_fill_caps = True; s = c.splines.new('BEZIER'); s.bezier_points.add(len(pts) - 1); s.use_cyclic_u = cyclic
    for i, (b, p) in enumerate(zip(s.bezier_points, pts)): b.co = p; b.handle_left_type = b.handle_right_type = 'AUTO'; b.radius = rad[i] if hasattr(rad, '__len__') else rad
    c.materials.append(m); o = bpy.data.objects.new('tube', c); col.objects.link(o)
    if parent: o.parent = parent
    return o

# ---------------- reindeer ----------------
BONES = {'spine': ((0, -.62, 1.08), (0, .42, 1.02), None), 'neck': ((0, .48, 1.1), (0, .9, 1.43), 'spine'), 'head': ((0, .93, 1.46), (0, 1.33, 1.33), 'neck'), 'tail': ((0, -.84, 1.12), (0, -.95, .98), 'spine')}
for s, q in ((-1, 'L'), (1, 'R')):
    BONES |= {f'h1{q}': ((s * .13, -.58, 1.02), (s * .14, -.42, .71), 'spine'), f'h2{q}': ((s * .14, -.42, .71), (s * .125, -.76, .48), f'h1{q}'), f'h3{q}': ((s * .125, -.76, .48), (s * .125, -.69, .13), f'h2{q}'), f'h4{q}': ((s * .125, -.69, .13), (s * .125, -.63, .02), f'h3{q}'),
              f'f1{q}': ((s * .13, .38, 1.0), (s * .13, .3, .71), 'spine'), f'f2{q}': ((s * .13, .3, .71), (s * .12, .36, .41), f'f1{q}'), f'f3{q}': ((s * .12, .36, .41), (s * .12, .34, .12), f'f2{q}'), f'f4{q}': ((s * .12, .34, .12), (s * .12, .4, .02), f'f3{q}')}
def deer_sdf(p):
    d = cone(p, (0, -.6, 1.06), (0, -.1, .99), .215, .262, (.92, 1, 1)); d = smin(d, cone(p, (0, -.1, .99), (0, .4, 1.0), .262, .235, (.88, 1, 1.03)), .1); d = smin(d, cone(p, (0, .28, 1.17), (0, .42, 1.16), .1, .1), .1); d = smin(d, cone(p, (0, .44, 1.06), (0, .92, 1.43), .185, .1, (.82, 1, 1)), .1); d = smin(d, cone(p, (0, .56, .92), (0, .86, 1.22), .1, .07, (.75, 1, 1)), .09)
    d = smin(d, cone(p, (0, .97, 1.475), (0, 1.12, 1.43), .092, .078, (.92, 1, 1)), .05); d = smin(d, cone(p, (0, 1.1, 1.43), (0, 1.33, 1.345), .07, .056, (.9, 1, 1)), .05); d = smin(d, cone(p, (0, 1.32, 1.35), (0, 1.36, 1.335), .058, .05), .03); d = smin(d, cone(p, (0, -.83, 1.12), (0, -.93, 1.0), .05, .035), .05)
    for s in (-1, 1):
        d = smin(d, cone(p, (s * .075, .93, 1.545), (s * .19, .88, 1.575), .032, .03, (1, .55, 1)), .025); d = smin(d, cone(p, (s * .19, .88, 1.575), (s * .235, .87, 1.58), .028, .008, (1, .55, 1)), .02); d = smin(d, cone(p, (s * .055, 1.05, 1.5), (s * .06, 1.08, 1.49), .035, .03), .03)
        d = smin(d, cone(p, (s * .11, -.6, 1.0), (s * .14, -.45, .76), .175, .1, (.75, 1, 1)), .09); L = 1e9; J = [((s * .14, -.45, .76), (s * .125, -.74, .49), .1, .047), ((s * .125, -.74, .49), (s * .125, -.69, .15), .047, .032), ((s * .125, -.69, .15), (s * .125, -.64, .05), .036, .042), ((s * .125, -.64, .045), (s * .125, -.6, .03), .046, .04)]
        d = smin(d, cone(p, (s * .1, .37, 1.0), (s * .13, .3, .74), .14, .08, (.75, 1, 1)), .08); J += [((s * .13, .3, .74), (s * .12, .36, .43), .078, .047), ((s * .12, .36, .43), (s * .12, .34, .14), .044, .031), ((s * .12, .34, .14), (s * .12, .385, .05), .036, .042), ((s * .12, .39, .045), (s * .12, .43, .03), .046, .04)]
        for a, b, r0, r1 in J: L = smin(L, cone(p, a, b, r0, r1), .025) if not np.isscalar(L) else cone(p, a, b, r0, r1)
        d = smin(d, L, .03)
    return np.maximum(d, .004 - p[..., 2])
def pose(ph, amp=1.0):  # trot: diagonal legs swing together; angles about the x axis, radians
    A = {}; S = lambda x: math.sin(2 * PI * x)
    for q, o in (('L', 0), ('R', .5)):
        f, h = ph + o, ph + o + .5; lift = lambda x: max(0, S(x + .25)) ** 1.5
        A[f'f1{q}'] = .42 * S(f) * amp; A[f'f2{q}'] = (.25 * S(f) - .1) * amp + .55 * lift(f) * amp; A[f'f3{q}'] = -1.35 * lift(f) * amp; A[f'f4{q}'] = -.6 * lift(f) * amp; A[f'h1{q}'] = .38 * S(h) * amp; A[f'h2{q}'] = -.5 * lift(h) * amp; A[f'h3{q}'] = .75 * lift(h) * amp; A[f'h4{q}'] = -.7 * lift(h) * amp
    A['neck'] = .05 * S(2 * ph); A['head'] = -.06 * S(2 * ph + .1); return A
def set_pose(arm, ph, amp=1.0, nod=(0, 0)):
    A = pose(ph, amp); A['neck'] += nod[0]; A['head'] += nod[1]
    for b, a in A.items(): pb = arm.pose.bones[b]; pb.rotation_mode = 'XYZ'; ax = arm.data.bones[b].matrix_local.to_3x3().inverted() @ Vector((1, 0, 0)); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Matrix.Rotation(a, 3, ax).to_quaternion()
_deer = {}
def reindeer(col, seed=0, density=1.0, red=False):
    """Returns the armature; body, fur, antlers and harness hang off it."""
    R = random.Random(seed); fur = hairmat('deerfur', attr='coat'); skin = mat('deerskin', lambda N: N.out(principled(N, Base_Color=N.attr('coat').outputs[0], Roughness=.8)))
    if 'body' not in _deer: _deer['body'] = sculpt('deer', deer_sdf, (-.34, -1.05, -.02), (.34, 1.45, 1.75), .014, skin)
    src = _deer['body']; me = src.data.copy(); o = bpy.data.objects.new('deer', me); col.objects.link(o); me.materials.append(fur); V = np.array([v.co for v in me.vertices]); x, y, z = V.T
    # coat: chocolate back, paler flanks, cream neck, rump and belly
    base = np.array([.105, .06, .035]) * R.uniform(.8, 1.35); cream = np.array([.62, .52, .40]); dark = np.array([.045, .028, .02]); ss = lambda a, b, t: np.clip((t - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((t - a) / (b - a), 0, 1)); nz = .06 * np.sin(x * 23 + y * 9) * np.sin(z * 19 + y * 7)
    neck = ss(.38, .62, y + nz) * ss(1.05, .86, y) ; rump = ss(-.72, -.84, y + nz) * ss(.6, .8, z); belly = ss(.84, .74, z + nz) * (np.abs(y + .1) < .5) * ss(.6, .68, z); leg = ss(.72, .5, z); C = base[None] * (1 + .5 * ss(1.0, .8, z))[:, None]
    for w, c in ((neck * .85, cream), (np.maximum(rump, belly), cream), (leg, dark), (ss(1.2, 1.34, y) * .7, dark), (ss(1.345, 1.36, y) * (1 if red else 0), np.array([.7, .02, .01]))): C = C * (1 - w[:, None]) + c * w[:, None]
    at = me.color_attributes.new('coat', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.c_[C, np.ones(len(C))].astype('f').ravel())
    li = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', li)  # hair can only read UV layers, so the coat colour rides in two of them
    HC = np.clip(C * 1.5, 0, .9); me.uv_layers.new(name='cuv1').data.foreach_set('uv', HC[li][:, :2].astype('f').ravel()); me.uv_layers.new(name='cuv2').data.foreach_set('uv', np.c_[HC[li][:, 2], np.zeros(len(li))].astype('f').ravel())
    # rig with weights from distance to each bone
    ad = bpy.data.armatures.new('rig'); arm = bpy.data.objects.new('rig', ad); col.objects.link(arm); vl = bpy.context.view_layer; lk = arm.name not in bpy.context.scene.collection.all_objects
    if lk: bpy.context.scene.collection.objects.link(arm)
    vl.update(); vl.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT')
    for n, (a, b, p) in BONES.items(): e = ad.edit_bones.new(n); e.head, e.tail = a, b; e.parent = ad.edit_bones[p] if p else None
    bpy.ops.object.mode_set(mode='OBJECT')
    if lk: bpy.context.scene.collection.objects.unlink(arm)
    D = []; names = list(BONES)
    for n in names:
        a, b, _ = BONES[n]; r = .2 if n == 'spine' else .1 if n in ('neck',) else .06 if n[1] == '1' else 0; d = np.maximum(cone(V, a, b, 0, 0) - r, .004)
        if n[0] in 'fh' and n[1].isdigit(): d = np.where((x * (-1 if n[-1] == 'L' else 1) > -.0) & (z < 1.0), d, 9)
        D.append(d)
    W = np.array(D) ** -4.; W /= W.sum(0); 
    for n, w in zip(names, W):
        g = o.vertex_groups.new(name=n)
        for i in np.where(w > .02)[0]: g.add([int(i)], float(w[i]), 'REPLACE')
    k = .32 + .3 * ss(.95, .72, z) * 0 + .68 * np.maximum(neck, rump * .8) + .15 * ss(.75, .95, z); k = k * (1 - .62 * leg) * (1 - .7 * ss(1.0, 1.12, y)); k[z < .07] = 0; k[y > 1.33] = 0; k2 = np.where(k > 0, 1 - .3 * leg, 0); g = o.vertex_groups.new(name='furd'); [g.add([i], float(k2[i]), 'REPLACE') for i in range(len(k2)) if k2[i] > 0]; g = o.vertex_groups.new(name='fur'); [g.add([i], float(k[i]), 'REPLACE') for i in range(len(k)) if k[i] > 0]
    m = o.modifiers.new('arm', 'ARMATURE'); m.object = arm; o.parent = arm; hair(o, int(8000 * density), .075, 2, 15, 'fur', .012, .25, .55, seed=seed + 1)
    # antlers: long swept beams with forward tines
    am = mat('antler', lambda N: N.out(principled(N, Base_Color=N.mix(N.noise(9, 5), (.16, .1, .06, 1), (.42, .31, .2, 1)), Roughness=.6, Normal=N.n('Bump', Strength=.5, Distance=.006, Height=N.noise(60, 4)).outputs[0])))
    hb = lambda q: (setattr(q, 'parent', arm), setattr(q, 'parent_type', 'BONE'), setattr(q, 'parent_bone', 'head'), setattr(q, 'matrix_parent_inverse', (arm.matrix_world @ arm.data.bones['head'].matrix_local @ Matrix.Translation((0, arm.data.bones['head'].length, 0))).inverted()))
    for s in (-1, 1):
        j = lambda *p: Vector((s * p[0], p[1], p[2])) + Vector([R.uniform(-.025, .025) for _ in range(3)]); B = [Vector((s * .045, .99, 1.55)), j(.13, .86, 1.7), j(.27, .74, 1.88), j(.36, .76, 2.1), j(.34, .9, 2.3), j(.26, 1.04, 2.42)]; hb(tube(col, B, [.021, .02, .018, .016, .012, .004], am))
        for a, b, c, r in ((B[0], j(.06, 1.12, 1.68), j(.07, 1.27, 1.7), .013), (B[1], j(.18, 1.0, 1.8), j(.17, 1.12, 1.92), .012), (B[2], j(.36, .62, 1.96), j(.4, .56, 2.05), .01), (B[3], j(.4, .64, 2.2), j(.39, .62, 2.32), .01), (B[4], j(.38, .82, 2.42), j(.37, .8, 2.52), .008), (B[4], j(.26, .86, 2.42), j(.22, .88, 2.52), .008)): hb(tube(col, [a, b, c], [r, r * .8, .003], am))
        e = sculpt('eye', lambda p: np.linalg.norm(p, axis=-1) - .021, (-.03,) * 3, (.03,) * 3, .006, plain((.01, .006, .004), .05, coat=1), col); e.location = (s * .078, 1.09, 1.485); hb(e)
    # harness
    lea = scanmat('leather_red_02', (.22, .02, .015), keep=.2, rough=.8); br = plain((.83, .58, .22), .22, 1); ring = lambda yy, zc, rx, rz, tilt=0: [Vector((math.sin(t * PI / 8) * rx, yy + math.cos(t * PI / 8) * tilt, zc + math.cos(t * PI / 8) * rz)) for t in range(16)]
    for r, sc in ((ring(.16, .985, .272, .3), .016), (ring(.5, 1.09, .20, .25, -.1), .024)): 
        q = tube(col, r, sc, lea, 3, True, arm); q.data.bevel_mode = 'ROUND'
        bl = [r[i] for i in range(16) if i not in (6, 7, 8, 9, 10)]
        for p in bl: c = Vector((0, p.y, 1.0)); u = (p - c).normalized(); t = sculpt('bell', lambda P: np.linalg.norm(P, axis=-1) - .024, (-.03,) * 3, (.03,) * 3, .006, br, col, 0) if 'bell' not in _deer else bpy.data.objects.new('bell', _deer['bell']); _deer.setdefault('bell', t.data); (t.name in col.objects) or col.objects.link(t); t.location = p + u * .03; t.parent = arm
    for s in (-1, 1): tube(col, [Vector((s * .27, .5, 1.0)), Vector((s * .285, 0, .98)), Vector((s * .26, -.6, .97)), Vector((s * .27, -1.25, .82))], .013, lea, 2, parent=arm)
    for r in ([Vector((math.sin(t * PI / 6) * .072, 1.2, 1.39 + math.cos(t * PI / 6) * .075)) for t in range(12)],): hb(tube(col, r, .008, lea, 2, True))
    return arm

# ---------------- sleigh ----------------
def sleigh(col):
    paint = mat('sleighred', lambda N: N.out(principled(N, Base_Color=N.mix(N.noise(9, 6, .7), (.26, .007, .009, 1), (.19, .004, .007, 1)), Roughness=.36, Coat_Weight=.8, Coat_Roughness=.09, Normal=N.n('Bump', Strength=.10, Distance=.0008, Height=N.noise(160, 3)).outputs[0]))); gold = plain((.86, .56, .19), .24, 1, bump=.002); iron = plain((.09, .09, .1), .35, 1); wood = scanmat('dark_wooden_planks', (.25, .1, .05))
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
        L = lib('Lantern_01'); M = TRS(s * .8, .82, .93, 0, 1.25); [put(col, l, M @ (l.matrix_basis if 'glass' in l.name else Matrix())) for n, l in L.items()]; bulbs(col, [Vector((s * .8, .82, 1.06))], [(1, .55, .22)], .028); light(col, Vector((s * .8, .82, 1.07)), 26, .05, (1, .52, .2), 'POINT'); tube(col, [Vector((s * .66, .82, 1.24)), Vector((s * .74, .82, 1.33)), Vector((s * .8, .82, 1.27))], .01, iron)
    # tub, crowned across its width so the lacquer catches long clean reflections
    K = 14; crown = lambda y, z: .075 * max(0., min(1., (-y - .55) / .3)) * (1 - .5 * max(0., (z - 1.15) / .35)); xs = [-1 + 2 * k / K for k in range(K + 1)]
    V = [(u * W(z) * .985, y - crown(y, z) * (1 - u * u), z) for y, z in lo for u in xs]; me = bpy.data.meshes.new('tub'); me.from_pydata(V, [], [(i * (K + 1) + k, i * (K + 1) + k + 1, (i + 1) * (K + 1) + k + 1, (i + 1) * (K + 1) + k) for i in range(len(lo) - 1) for k in range(K)]); me.materials.append(paint); me.shade_smooth(); o = bpy.data.objects.new('tub', me); q = o.modifiers.new('t', 'SOLIDIFY'); q.thickness = .035; col.objects.link(o)
    tube(col, [Vector((x, -.96 - .06 * (1 - (x / .69) ** 2), 1.5 + .1 * (1 - (x / .69) ** 2))) for x in (-.68, -.55, -.4, -.2, 0, .2, .4, .55, .68)], .026, gold, 4)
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
def santa(col, O=Vector((-.2, -.2, .93))):
    """Seated, facing +y. O is the seat point."""
    ox = np.array(O); red = mat('velvet', lambda N: (lambda c, r, n: N.out(principled(N, Base_Color=N.mix(.18, (.34, .006, .012, 1), c), Roughness=.75, Sheen_Weight=.8, Sheen_Roughness=.35, Sheen_Tint=(1, .35, .3, 1), Normal=N.n('Bump', Strength=.3, Distance=.01, Height=N.noise(16, 5), Normal=n).outputs[0])))(*scan(N, 'velour_velvet', 1.6, .3, .002))); white = plain((.8, .78, .74), .9); wf = hairmat('whitefur', (.86, .84, .8), rough=.45); blk = scanmat('brown_leather', (.012, .011, .012), keep=.05)
    def folds(p): return .010 * np.sin(p[..., 2] * 38 + 3 * np.sin(p[..., 0] * 9 + 1) + 4 * p[..., 1]) * np.clip(1.2 - np.abs(p[..., 2] - .33) * 2.4, .15, 1) + .006 * np.sin(p[..., 0] * 30 + p[..., 2] * 12 + 2 * np.sin(p[..., 2] * 11))
    H = {s: np.array((s * .25, .56, .33)) for s in (-1, 1)}; EL = {s: np.array((s * .4, .2, .26)) for s in (-1, 1)}
    def coat(P):
        p = P - ox; d = cone(p, (0, .03, .1), (0, .04, .36), .275, .265, (1.12, .92, 1)); d = smin(d, cone(p, (0, .0, .38), (0, -.01, .56), .245, .2, (1.12, .85, 1)), .1); d = smin(d, cone(p, (-.2, -.01, .6), (.2, -.01, .6), .115, .115), .08); d = smin(d, cone(p, (0, -.01, .62), (0, .0, .72), .13, .1), .06)
        for s in (-1, 1): d = smin(d, cone(p, (s * .24, 0, .58), EL[s], .115, .088), .05); d = smin(d, cone(p, EL[s], H[s] - np.array((s * .02, .1, .0)), .088, .072), .04); d = smin(d, cone(p, (s * .14, .05, .06), (s * .17, .5, .08), .13, .1), .08); d = smin(d, cone(p, (s * .17, .5, .08), (s * .17, .6, -.28), .1, .085), .05)
        return d + folds(p)
    sculpt('coat', coat, tuple(ox + (-.62, -.4, -.35)), tuple(ox + (.62, .75, .9)), .0125, red, col, 3)
    def trim(name, f, lo, hi, n, L=.03): o = sculpt(name, f, tuple(ox + lo), tuple(ox + hi), .014, white, col); o.data.materials.append(wf); hair(o, n, L, 2, 30, None, .02, .35, .45, (0, 0, -.1), .9, name='trim', curl=.004); return o
    ringd = lambda p, c, rx, ry, r, n=(0, 0): np.sqrt((np.sqrt((p[..., 0] / rx) ** 2 + (p[..., 1] / ry) ** 2) * min(rx, ry) - min(rx, ry)) ** 2 + (p[..., 2]) ** 2) - r
    trim('collar', lambda P: ringd(P - ox - np.array((0, .0, .685)), 0, .15, .14, .052), (-.25, -.25, .58), (.25, .25, .8), 1500); trim('hem', lambda P: ringd(P - ox - np.array((0, .03, .05)), 0, .335, .275, .05), (-.45, -.4, -.04), (.45, .42, .14), 2600)
    for s in (-1, 1):
        a, b = H[s] - np.array((s * .035, .15, .005)), H[s] - np.array((s * .02, .09, 0)); trim('cuff', lambda P: np.maximum(cone(P - ox, a, b, .098, .098), -1), tuple(np.minimum(a, b) - .13), tuple(np.maximum(a, b) + .13), 700); sculpt('mitt', lambda P: smin(cone(P - ox, H[s] - np.array((0, .06, 0)), H[s] + np.array((0, .04, 0)), .06, .055, (1, 1, .85)), cone(P - ox, H[s] + np.array((-s * .05, -.03, .02)), H[s] + np.array((-s * .055, .03, .035)), .026, .022), .02), tuple(ox + H[s] - .15), tuple(ox + H[s] + .15), .009, blk, col)
    sculpt('belt', lambda P: np.maximum(np.abs(coat(P)) - .014, np.abs(P[..., 2] - ox[2] - .23) - .036), tuple(ox + (-.45, -.4, .15)), tuple(ox + (.45, .45, .31)), .009, blk, col, 1)
    # head, beard and curls, hat with a flopped tip
    h = ox + np.array((0, .03, .86)); sk = mat('skin', lambda N: N.out(principled(N, Base_Color=(.62, .32, .23, 1), Roughness=.5, Subsurface_Weight=.25, Subsurface_Scale=.02))); hd = sculpt('head', lambda P: smin(cone(P - h, (0, 0, .03), (0, .015, -.05), .105, .088, (.92, 1, 1)), cone(P - h, (0, .1, -.0), (0, .125, -.02), .02, .024), .02), tuple(h - .17), tuple(h + .17), .01, sk, col)
    be = sculpt('beard', lambda P: smin(cone(P - h, (0, .06, -.07), (0, .1, -.24), .085, .045, (1.15, .8, 1)), cone(P - h, (-.085, .01, -.02), (.085, .01, -.02), .035, .035), .05), tuple(h + (-.2, -.1, -.36)), tuple(h + (.2, .25, .1)), .012, white, col); be.data.materials.append(wf); hair(be, 2600, .075, 2, 26, None, .03, .5, .4, (0, .1, -.9), .7, curl=.01, name='beard')
    nk = sculpt('curls', lambda P: cone(P - h, (-.05, -.065, -.05), (.05, -.065, -.05), .062, .062, (1, .8, 1.1)), tuple(h + (-.15, -.17, -.16)), tuple(h + (.15, .04, .06)), .011, white, col); nk.data.materials.append(wf); hair(nk, 1300, .07, 2, 26, None, .03, .55, .4, (0, -.35, -.9), .7, curl=.012, name='curls')
    J = [(0, -.005, .07), (0, -.02, .16), (.02, -.055, .235), (.075, -.105, .27), (.135, -.15, .235), (.165, -.175, .16)]; rr = [.122, .112, .088, .062, .042, .028]
    def hat(P):
        p = P - h; d = None
        for i in range(5): c = cone(p, J[i], J[i + 1], rr[i], rr[i + 1]); d = c if d is None else smin(d, c, .03)
        return d + .006 * np.sin(p[..., 2] * 60 + p[..., 0] * 25) * np.clip((p[..., 2] - .1) * 10, 0, 1)
    sculpt('hat', hat, tuple(h + (-.17, -.26, -.06)), tuple(h + (.25, .17, .38)), .009, red, col); hx = h - ox; trim('brim', lambda P: ringd(P - h - np.array((0, -.004, .062)), 0, .122, .13, .036), tuple(hx + (-.2, -.2, 0)), tuple(hx + (.2, .2, .13)), 1300, .026); trim('pom', lambda P: np.linalg.norm(P - h - np.array((.17, -.18, .125)), axis=-1) - .04, tuple(hx + (.1, -.26, .06)), tuple(hx + (.24, -.1, .2)), 700, .03)
    return {s: Vector(ox + H[s]) for s in (-1, 1)}

def sack(col):
    """Burlap sack of presents behind the seat, riding on the sleigh's tail."""
    bur = scanmat('poly_wool_herringbone', (.36, .24, .13), 1.4, .8, .004, keep=.2); c = np.array((.3, -.55, 1.02)); sculpt('sack', lambda P: smin(cone(P - c, (0, 0, -.12), (.02, 0, .2), .27, .23, (1.05, .85, 1)), cone(P - c, (.02, 0, .3), (.03, 0, .44), .15, .19), .1) + .012 * np.sin(P[..., 0] * 30 + 4 * np.sin(P[..., 2] * 8)) * np.clip((P[..., 2] - c[2]) * 3, .2, 1), tuple(c + (-.42, -.4, -.45)), tuple(c + (.42, .4, .7)), .014, bur, col, 3); tube(col, [Vector(c + (.02 + math.cos(t * .785) * .165, math.sin(t * .785) * .14, .3)) for t in range(8)], .012, plain((.5, .33, .14), .8), 3, True)
    b = Build(col, 'gifts'); rb = plain((.85, .62, .25), .25, .8)
    for (x, y, z, s, a, cc) in ((.2, -.5, 1.5, .2, .4, (.02, .16, .07)), (.42, -.6, 1.52, .17, -.3, (.5, .45, .36)), (.33, -.4, 1.6, .16, .9, (.32, .015, .02)), (-.42, -.72, 1.42, .0, 0, (0, 0, 0))):
        if not s: continue
        b.M = TRS(x, y, z, a, 1, .25, .15); h = s / 2; b.box(-h, h, -h, h, 0, s * 1.1, plain(cc, .3)); b.box(-.013, .013, -h - .002, h + .002, 0, s * 1.1 + .002, rb, 0); b.box(-h - .002, h + .002, -.013, .013, 0, s * 1.1 + .002, rb, 0); [tube(col, [b.M @ Vector((0, 0, s * 1.1)), b.M @ Vector((q * .06, .02, s * 1.1 + .06)), b.M @ Vector((q * .09, 0, s * 1.1 + .015)), b.M @ Vector((0, 0, s * 1.1))], .007, rb) for q in (-1, 1)]
    b.finish()

def team(col, y0=2.75, gap=2.45, pairs=4, density=1.0, phase=0.0):
    """The whole rig, sleigh at the origin, heading +y. Returns the reindeer armatures."""
    sleigh(col); H = santa(col); sack(col); A = []; lea = plain((.06, .03, .02), .6)
    for i in range(pairs):
        for s in (-1, 1): a = reindeer(col, i * 2 + (s > 0), density * (1 if i < 1 else .7 if i < 2 else .4), red=False); a.location = (s * .52, y0 + i * gap, 0); a['ph'] = (i * .19 + (.07 if s > 0 else 0)) % 1; set_pose(a, phase + a['ph']); A.append(a)
    for s in (-1, 1):
        P = [H[s], Vector((s * .4, 1.6, 1.32))] + [Vector((s * .56, y0 + i * gap + q, z)) for i in range(pairs) for q, z in ((.2, 1.33), (1.2, 1.38))]; tube(col, P, .008, lea, 2); tube(col, [Vector((s * .5, 1.6, .3)), Vector((s * .3, y0 - 1.3, .8))], .02, plain((.25, .12, .05), .5))
    tube(col, [Vector((0, 1.3, .5)), Vector((0, y0, .82)), Vector((0, y0 + gap * (pairs - 1), .85))], .024, plain((.25, .12, .05), .5)); return A
