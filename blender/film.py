"""Assembles the real town, the hill and the sleigh for one stretch of the journey and renders frames.
film.py build out.blend t0 t1 [W H spp]     builds only what the camera can see between t0 and t1 seconds (see VIEW; PARTS='aspen oldtown' in the environment overrules it)
film.py render file.blend outdir frame[,frame...]     frames at 24 fps from the start of the film
film.py shoot outdir t0 t1 frame[,...] [W H spp]     both in one go, in one turn of the render lock
Building, driving and rendering all wait for the lock: two town scenes at once do not fit in memory."""
import sys, os, time, math, fcntl, warnings, importlib; warnings.filterwarnings('ignore'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy, journey as J; from mathutils import Vector, Matrix
def lock():
    if os.environ.get('HAVE_LOCK'): return           # the calling script holds it
    f = open('/tmp/blender-render.lock', 'w'); fcntl.flock(f, fcntl.LOCK_EX); return f
def mem(): return round(int(open('/proc/self/statm').read().split()[1]) * 4096 / 2 ** 30, 2)
BLOCKS = 'b900 b800l b800r b700 b500'.split()
# when each quarter is in the picture, in seconds of the film. The route and camera in journey.py decide these times: when they change, run scripts/measure_view.py
# (whole town, one picture without light per second, whose pixel is whose) and copy its last two lines here; then scripts/measure_memory.py for the stretches.
# From 240 s on the camera turns round on the crest and everything is seen again, from 400 to 1400 m.
VIEW = dict(lincoln=[(31, 167), (241, 999)], aspen=[(0, 39), (244, 999)], home=[(0, 22), (245, 999)], oldtown=[(16, 75), (244, 999)], valley=[(36, 78), (146, 199), (240, 999)])
CLOSE = dict(aspen=(0, 39), oldtown=(16, 75), valley=(150, 199))          # when they are near enough to need their finest ground and scanned trees; otherwise they are seen from 100 m to 1 km
def parts(t0, t1):
    """The detailed quarters in the picture at some time between t0 and t1; where one is left out, terrain.py's plain houses and coarse ground stand in for it."""
    if os.environ.get('PARTS'): return set(os.environ['PARTS'].split())
    return {k for k, v in VIEW.items() if any(a <= t1 and t0 <= b for a, b in v)}
def sky(S):
    import kit; from village import Net
    w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; nt = w.node_tree; N = Net(nt); bg = nt.nodes['Background']; im = bpy.data.images.load(kit.A + '/hdri/qwantani_dusk_2_puresky.hdr'); mp = N.n('Mapping', Vector=N.n('TexCoord').outputs['Generated']); mp.inputs['Rotation'].default_value[2] = 1.9; tx = N.n('TexEnvironment', {'image': im}, Vector=mp.outputs[0]); base = N.mix(1., tx.outputs[0], (.45, .62, 1.15, 1), 'MULTIPLY')
    g = N.n('TexCoord').outputs['Generated']; v = N.n('TexVoronoi', {'feature': 'F1'}, Vector=g, Scale=210.); st = N.m('MULTIPLY', N.step(v.outputs['Distance'], .075, .0), N.step(N.n('SeparateXYZ', Vector=g).outputs[2], .16, .5)); st = N.m('MULTIPLY', st, N.step(N.n('SeparateColor', i0=v.outputs['Color']).outputs[0], .5, 1.)); nt.links.new(N.mix(1., base, N.n('CombineColor', i0=st, i1=st, i2=st).outputs[0], 'ADD'), bg.inputs[0]); bg.inputs[1].default_value = .10; w.mist_settings.start = 0; w.mist_settings.depth = 400; w.mist_settings.falloff = 'LINEAR'
def rooted(base, deep=.6):
    """The buildings are level but the street climbs 2 to 3 %, so their low end would hang in the air: every upright standing on the ground is carried on below it (door frames begin 2 cm up, furniture 4 cm)."""
    bpy.context.view_layer.update(); n = 0
    for o, z in base:
        if o.type != 'MESH' or o.data.users > 1 or not o.data.vertices: continue
        me = o.data; M = np.array(o.matrix_world); v = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); w = v @ M[2, :3] + M[2, 3]; low = (w > z - .004) & (w < z + .025)
        if not low.any(): continue
        e = np.empty(len(me.edges) * 2, 'i'); me.edges.foreach_get('vertices', e); e = e.reshape(-1, 2); up = np.zeros(len(v), bool); d = w[e[:, 1]] - w[e[:, 0]]; up[e[d > .02, 0]] = True; up[e[d < -.02, 1]] = True; q = low & up
        if q.any(): v[q] -= np.linalg.inv(M[:3, :3])[:, 2] * deep; me.vertices.foreach_set('co', v.ravel()); me.update(); n += int(q.sum())
    return n
def build(t0, t1, W, H, spp):
    bpy.ops.wm.read_factory_settings(use_empty=True); import street, hero, kit, facade; from blocks import streetscape; S = bpy.context.scene; T = time.time(); say = lambda *a: print(f'[{time.time() - T:5.0f}s {mem()}GB]', *a, flush=True)
    def C(n): c = bpy.data.collections.new(n); S.collection.children.link(c); return c
    ts = np.linspace(t0, t1, 24); cam = np.array([J.camera(t)[0] for t in ts]); pos = np.array([J.at(t)[0] for t in ts]); road = np.abs(cam[:, 0]) < 14; ground = road.any(); y0, y1 = (cam[road, 1].min() - 14, cam[road, 1].max() + 135) if ground else (0, 0)
    h = C('hero'); hero.team(h); root = bpy.data.objects.new('ROOT', None); h.objects.link(root); root.rotation_mode = 'QUATERNION'      # first, because it updates the scene hundreds of times: two minutes with the town already there
    for o in list(h.objects):
        if o is not root and not o.parent: o.parent = root
    say('sleigh'); use = parts(t0, t1); say('parts:', *sorted(use)); tw = C('town'); n = 0; base = []
    for b in BLOCKS if 'lincoln' in use else ():
        m = importlib.import_module('blocks.' + b)
        for k, f in m.BUILDINGS.items():
            s = FRONT[k]; facade.F.lod = 0 if y0 < s < y1 else 1; z = float(J.Z(s)) + .15; old = set(tw.objects); f(tw, z); base += [(o, z) for o in set(tw.objects) - old]; n += 1
    facade.F.lod = 0; say(n, 'buildings,', rooted(base), 'corners set into the ground')
    if 'lincoln' in use: from blocks import rooftops; say('rooftops', rooftops.build(C('rooftops'), t0, t1))
    st = C('streetscape')
    if 'lincoln' in use: streetscape.ground(st, 330, 1000, .14 if ground else .4, J.Z, J.trail); streetscape.dress(st, max(372, y0) if ground else 372, 940, J.Z)
    street.MERGE.flush(tw); say('streetscape')
    import terrain; te = C('terrain'); from blocks import aspen, aspen_house, oldtown, valley; Q = [m for k, m in (('aspen', aspen), ('oldtown', oldtown), ('valley', valley)) if k in use]
    for f in ('hill', 'forest', 'lights', 'jumps', 'river', 'town', 'mountains'):
        if hasattr(terrain, f): getattr(terrain, f)(te, **(dict(exclude=sum((list(m.EXCLUDE) for m in Q), [])) if f == 'town' else {})); say(f)
    for m in Q: m.carve(te)           # in this order: oldtown leaves alone what aspen has lowered
    tracks(te); quarters(C, use, say, {k: a <= t1 and t0 <= b for k, (a, b) in CLOSE.items()})
    sky(S); c = bpy.data.cameras.new('c'); c.clip_end = 30000; c.dof.use_dof = True; c.dof.aperture_fstop = 3.2; co = bpy.data.objects.new('c', c); S.collection.objects.link(co); S.camera = co
    S.render.engine = 'CYCLES'; Y = S.cycles; Y.samples = spp; Y.use_adaptive_sampling = True; Y.adaptive_threshold = .03; Y.use_denoising = True; Y.denoiser = 'OPENIMAGEDENOISE'; Y.max_bounces = 6; Y.diffuse_bounces = 2; Y.glossy_bounces = 2; Y.transmission_bounces = 2; Y.transparent_max_bounces = 20; Y.sample_clamp_indirect = 3; Y.use_light_tree = True; Y.caustics_reflective = Y.caustics_refractive = False; S.render.use_persistent_data = True; S.cycles_curves.shape = 'RIBBONS'
    S.render.resolution_x, S.render.resolution_y = W, H; S.view_layers[0].use_pass_mist = True; im = S.render.image_settings; im.media_type = 'MULTI_LAYER_IMAGE'; im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '16'; im.exr_codec = 'DWAA'
def quarters(C, use, say, close):
    """The detailed quarters, each in its own collection, on the places carve() has cleared for them."""
    import street, terrain; from blocks import aspen, aspen_house, oldtown, valley; oldtown.FIRS = close['oldtown']; F = aspen.fir
    def fir(col, x, y, k='a', s=1., rot=0.): me = [o for n, o in terrain.species().items() if n.startswith('spruce')]; return aspen.inst(col, me[int(abs(x * 7 + y * 3)) % len(me)].data, Matrix.Translation((x, y, aspen.soil(x, y) - .12)) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Scale(.71 * s, 4))
    aspen.fir = F if close['aspen'] else fir          # from the crest the scanned spruces are a dark patch among terrain.py's snowy ones, so there they are the same kind
    if 'aspen' in use: c = C('aspen'); aspen.ground(c, 1. if close['aspen'] else 5.); aspen.street(c); say('aspen street'); aspen.homes(c); say('aspen homes')
    if 'home' in use: c = C('home'); aspen_house.house(c); aspen_house.yard(c); smoke(False); say('home')
    if 'oldtown' in use:
        c = C('oldtown'); oldtown.ground(c); say('oldtown ground'); oldtown.build(c, say=say); s0, s1, d0, d1 = oldtown.ZONE
        for o in [o for o in c.objects if o.location.y > 366 and o.location.x > -14] + [o for o in bpy.data.collections['terrain'].objects if o.name.startswith('sidelamp') and s0 < o.location.y < s1 and d0 < o.location.x < -14]: bpy.data.objects.remove(o)      # a lamp of its own beyond Lincoln, where terrain.py's stands, and terrain.py's lights over the posts carve() took away
        if 'lincoln' in use: onward(c); say('avenue carried on')
    if 'valley' in use: c = C('valley'); valley.build(c, fine=1.3 if close['valley'] else 4.); say('valley')
def onward(col, y0=262., y1=330.):
    """Lincoln north of streetscape's sheet: oldtown paints it as bare wet road, streetscape as packed snow, and the change was a straight line across the street.
    A thin sheet on oldtown's ground carries streetscape's surface on from y1 and lets it dissolve towards y0."""
    from mathutils.bvhtree import BVHTree; from blocks import streetscape as sc
    m = bpy.data.objects['oldtown_ground'].data; V = np.empty(len(m.vertices) * 3, 'f4'); m.vertices.foreach_get('co', V); V = V.reshape(-1, 3); F = np.empty(len(m.loops), 'i4'); m.loops.foreach_get('vertex_index', F); F = F.reshape(-1, 4); c = V[F].mean(1); F = F[(np.abs(c[:, 0]) < 16) & (c[:, 1] > y0 - 2) & (c[:, 1] < y1 + 1)]; B = BVHTree.FromPolygons(V.tolist(), F.tolist())
    x, y = np.meshgrid(np.arange(-9.7, 12.21, .14), np.linspace(y0, y1, round((y1 - y0) / .25) + 1)); z = np.array([(h[0].z if h[0] else -99) for h in (B.ray_cast(Vector((a, min(b, y1 - .02), 99)), Vector((0, 0, -1))) for a, b in zip(x.ravel(), y.ravel()))]).reshape(x.shape)
    _, bare, dirt = sc.surface(x, y); ss = sc.sm; k = ss((y - y0) / (y1 - y0) + .16 * sc.pn(x, y, .22, 41) + .10 * sc.pn(x, y, 1.1, 42), .32, .72); k = np.maximum(k, ss(y, y1 - 12, y1 - 4)) * ss(y, y0, y0 + 8) * ss(np.minimum(x + 9.7, 12.2 - x), 0, .6) * (z > -90)
    M = sc.groundmat().copy(); M.name = 'avenue_onward'; nt = M.node_tree; o = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'on'; mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(a.outputs['Fac'], mx.inputs[0]); nt.links.new(nt.nodes.new('ShaderNodeBsdfTransparent').outputs[0], mx.inputs[1]); nt.links.new(o.inputs[0].links[0].from_socket, mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0])
    from terrain import mesh; n, w = x.shape; i = np.arange(n * w).reshape(n, w); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); q = q[(k.ravel()[q].max(1) > 0)]
    o = mesh(col, 'avenue_onward', np.stack([x, y, z + .012], -1).reshape(-1, 3), [q], [M], attrs=dict(on=k.ravel(), bare=bare.ravel(), dirt=dirt.ravel(), lane=(x - J.trail(y1)[0]).ravel(), trail=0 * x.ravel()), smooth=True); o.visible_shadow = False
def smoke(on):
    """The sheets of chimney smoke over the opening house: only in pictures that also show the sleigh (previews, stills). In the key pictures of the still town they would stand still."""
    for o in bpy.data.objects:
        if o.type == 'MESH' and any(m and m.name == 'smoke' for m in o.data.materials): o.hide_render = not on
def idle(t, k, on):
    """Slow head movements of a standing reindeer (neck, head angle); whole cycles in J.LOOP, so the resting shot repeats without a jump."""
    w = 2 * math.pi * (t - J.LOOP[0]) / (J.LOOP[1] - J.LOOP[0]); f = 1 + int(k * 97) % 3; dip = max(0, math.cos(w + k * 40)) ** 14; look = max(0, math.cos(w + k * 40 + 2.4)) ** 10
    return on * (.05 * math.sin(f * w + k * 25) - .42 * dip + .10 * look), on * (.06 * math.sin((f + 1) * w + k * 31) - .25 * dip + .12 * look)
_snow = []
def snow(x, y):
    """Height of the hill's snow as it is rendered (None off the crest); terrain.H is finer than the mesh and differs by some centimetres."""
    if not _snow:
        from mathutils.bvhtree import BVHTree
        m = bpy.data.objects['hill'].data; V = np.empty(len(m.vertices) * 3, 'f4'); m.vertices.foreach_get('co', V); V = V.reshape(-1, 3); e = J.P[-1]; m.calc_loop_triangles(); F = np.empty(len(m.loop_triangles) * 3, 'i4'); m.loop_triangles.foreach_get('vertices', F); F = F.reshape(-1, 3); k = (np.abs(V[:, :2] - e[:2]) < 90).all(1)[F].all(1); _snow.append(BVHTree.FromPolygons(V.tolist(), F[k].tolist()))      # the very triangles that are rendered
    h = _snow[0].ray_cast(Vector((x, y, 999)), Vector((0, 0, -1)))[0]; return h and h.z
def settle(r, deer, t, air):
    """On the crest: lays the runners on the snow and stands every reindeer in it (3 cm), whatever the ground does between them. Fades in over the touch-down; before that nothing dips under."""
    left = J.A_[-1] - J.at(t)[1]; w = float(np.clip(1 - air / .25, 0, 1)); w = w * w * (3 - 2 * w); go = lambda c: c - (w * -.03 + (1 - w) * max(c, -.03))
    for a in deer: a.rotation_euler.x = 0
    if left > 60: return touchdown(r, deer, t, air)
    M = lambda x, y: r.location + r.rotation_quaternion @ Vector((x, y, 0)); gap = lambda x, y: (lambda q: q.z - (snow(q.x, q.y) or -99))(M(x, y)); q = [(x, y) for x in (-.52, .52) for y in (-1, 0, 1)]; z, rx, ry = np.linalg.lstsq(np.array([(1, x, y) for x, y in q]), np.array([gap(x, y) for x, y in q]), rcond=None)[0]
    r.rotation_quaternion = r.rotation_quaternion @ (Matrix.Rotation(math.atan(rx) * w, 3, 'Y') @ Matrix.Rotation(-math.atan(ry) * w, 3, 'X')).to_quaternion(); r.location.z -= w * (z + .012) + (1 - w) * min(0, z + .012)      # the runners lie flat on the snow
    for a in deer: x, y = a.location[:2]; f, h = go(gap(x, y + .4)), go(gap(x, y - .65)); a.location.z -= h + (f - h) * .65 / 1.05; a.rotation_euler.x = -math.atan((f - h) / 1.05)
def touchdown(r, deer, t, air, b=.03):
    """Coming down on Lincoln the sleigh still points downwards when the front of the team is at the road already: from there on those reindeer run on the snow. A hoof goes at most b deeper than usual, and its way bends softly; pose's slow floating in the air (bob) counts too."""
    if J.off(t) > 60: return
    def up(x, y, bob): q = r.location + r.rotation_quaternion @ Vector((x, y, 0)); u = J.height(q.x, q.y) - .02 - q.z - bob if abs(q.x) < 14 and 330 < q.y < 940 else 0; return 0 if u <= 0 else u * u / (4 * b) if u < 2 * b else u - b
    for a in deer: x, y = a.location[:2]; bob = air * .10 * math.sin(t * 1.7 + a['ph'] * 9); f, h = up(x, y + .4, bob), up(x, y - .65, bob); a.location.z += h + (f - h) * .65 / 1.05; a.rotation_euler.x = math.atan((f - h) / 1.05)
def trodden(c, g, L):
    """Snow trampled by eight reindeer that stand there for an hour: a loose layer a few cm above the crest, round every animal, full of hoof prints with raised rims. Their hooves, 3 cm in the crest itself, stand up to the fetlock in it."""
    from scipy.ndimage import gaussian_filter as G; e = J.A_[-1]; R = np.random.default_rng(8); h = .025; l, x = np.arange(1.7, 13.2, h), np.arange(-1.45, 1.451, h); X, Y = np.meshgrid(x, l); nz = lambda s: (lambda q: q / q.std())(G(R.standard_normal(X.shape), s / h, mode='wrap'))
    near = np.zeros(X.shape); P = []; feet = []         # the places of hero.team
    for i in range(4):
        for k in (-1, 1): a, b = k * (.52 + (.02, -.015, .01, -.02)[i]), 3.05 + 2.6 * i + (.05, -.04, -.03, .06)[i] * k; feet += [(a + j * .12, b + q) for j in (-1, 1) for q in (-.58, .43)]; near = np.maximum(near, np.exp(-np.maximum(np.hypot((X - a) / .62, (Y - b + .1) / 1.12) - .75, 0) ** 2 / .07)); n = 64; P += list(zip(a + R.normal(0, .23, n), b - .1 + R.normal(0, .55, n))); P += [(a + j * .13 + R.normal(0, .03), b - .9 - m * .42 + R.normal(0, .05)) for m in range(3) for j in (-1, 1)]
    near = np.clip(near + .16 * nz(.16) * (near > .02) * (near < .98), 0, 1); T = near * (.050 + .011 * nz(.22) + .010 * nz(.075) + .005 * nz(.035)); bx, by = .016 * nz(.06), .016 * nz(.06); D = np.zeros(X.shape); rim = np.zeros(X.shape)
    for a, b in P:
        w = R.normal(0, .35); c1, c2 = math.cos(w), math.sin(w); u, v = (X + bx - a) * c1 + (Y + by - b) * c2, (Y + by - b) * c1 - (X + bx - a) * c2; r = R.uniform(.8, 1.15); q = np.hypot(u / (.050 * r), v / (.070 * r)); D = np.maximum(D * (1 - .5 * np.exp(-((q - 1.5) / .4) ** 2)), R.uniform(.3, 1) * np.clip((1.45 - q) / .9, 0, 1)); rim = np.maximum(rim * .97, R.uniform(.1, 1) * np.exp(-((q - 1.6) / .45) ** 2))      # a later print crumbles into the earlier ones
    q = np.max([np.exp(-(((X - a) / .13) ** 2 + ((Y - b) / .17) ** 2) ** 2) for a, b in feet], 0); D *= 1 - q; T += .014 * q * near       # where they stand now the snow has closed round the hooves
    z = np.maximum(T * (1 - .88 * D) + .007 * rim * (1 - D) * near, .003) - .012 * (near < .03); f = lambda V, i: np.interp(e + Y, L, V[:, i]); px, py, gx, gy = f(c, 0), f(c, 1), f(g, 0), f(g, 1); px, py = px + gy * X, py - gx * X; step = 5; sz = np.array([[snow(a, b) or 0 for a, b in zip(*r)] for r in zip(px[::step, ::step], py[::step, ::step])]); from scipy.ndimage import map_coordinates
    sz = map_coordinates(sz, np.meshgrid(np.arange(X.shape[0]) / step, np.arange(X.shape[1]) / step, indexing='ij'), order=1, mode='nearest'); n, m = X.shape; i = np.arange(n * m).reshape(n, m); a = np.clip((near - .06) / .5, 0, 1) * np.clip((Y - 1.7) / .35, 0, 1); keep = np.maximum(np.maximum(a[:-1, :-1], a[1:, 1:]), np.maximum(a[:-1, 1:], a[1:, :-1])) > 0
    return np.stack([px, py, sz + z], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1)[keep], X.ravel(), (e + Y).ravel(), a.ravel(), (D * near).ravel()
def tracks(col):
    """What the landing leaves in the snow of the crest: two runner grooves and trodden prints, uncovered as the sleigh passes (pose sets NOW)."""
    from terrain import mesh; from kit import mat, principled
    e = J.A_[-1]; v = J.way(J.ARR); v = v / np.hypot(*v[:2]); L = np.arange(e - 34, e + 14, .2); X = np.linspace(-1.05, 1.05, 11); c = np.array([[np.interp(l, J.A_, J.P[:, i]) for i in (0, 1)] + v[:2] * max(l - e, 0) for l in L]); g = np.gradient(c, axis=0); g /= np.hypot(*g.T)[:, None]
    q = c[:, None] + X[None, :, None] * np.c_[g[:, 1], -g[:, 0]][:, None]; V = np.array([(x, y, (snow(x, y) or 0) + .02) for x, y in q.reshape(-1, 2)]); n, k = len(L), len(X); i = np.arange(n * k).reshape(n, k); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)[:, ::-1]
    def f(N):
        x, l = N.n('Attribute', {'attribute_name': 'x'}).outputs['Fac'], N.n('Attribute', {'attribute_name': 'l'}).outputs['Fac']; now = N.n('Value'); now.name = 'NOW'; now.outputs[0].default_value = 1e6; a = N.m('ABSOLUTE', x); G = N.n('NewGeometry').outputs['Position']; since = lambda d, w: N.step(N.m('SUBTRACT', N.m('ADD', now.outputs[0], d), l), 0., w); touch = N.step(l, e - 31, e - 28); pk, pr, of = (N.n('Attribute', {'attribute_name': q}).outputs['Fac'] for q in ('trod', 'print', 'patch')); one = lambda v: N.m('SUBTRACT', 1, v)
        run = N.m('MULTIPLY', N.step(N.m('ABSOLUTE', N.m('SUBTRACT', a, .52)), .075, .035), since(1., .3)); hoof = N.m('MULTIPLY', N.step(N.n('TexVoronoi', {'feature': 'F1'}, Vector=G, Scale=2.6).outputs['Distance'], .30, .18), N.m('MULTIPLY', N.m('MULTIPLY', N.step(a, .95, .7), N.step(l, e + 2.6, e + 1.8)), since(10., 7.)))
        line = N.m('MULTIPLY', touch, N.m('MAXIMUM', N.m('MULTIPLY', run, .85), N.m('MULTIPLY', hoof, .6))); sh = principled(N, Base_Color=N.mix(of, N.mix(run, (.62, .69, .84, 1), (.42, .50, .70, 1)), N.mix(pr, (.80, .85, .93, 1), (.71, .77, .88, 1))), Roughness=.6, Normal=N.n('Bump', Strength=.35, Distance=.006, Height=N.noise(55., 3, .6, G)).outputs[0])
        N.out(N.n('MixShader', i0=N.m('ADD', N.m('MULTIPLY', one(of), line), N.m('MULTIPLY', pk, since(13.65, 1.5))), i1=N.n('BsdfTransparent'), i2=sh))
    V2, F2, x2, l2, tr, pr = trodden(c, g, L); m = len(V2); z = np.zeros(n * k)
    o = mesh(col, 'crest_tracks', np.r_[V, V2], [F, F2 + n * k], [mat('crest_tracks', f)], attrs={'x': np.r_[np.tile(X, n), x2], 'l': np.r_[np.repeat(L, k), l2], 'trod': np.r_[z, tr], 'print': np.r_[z, pr], 'patch': np.r_[z, np.ones(m)]}, smooth=True); o.visible_shadow = o.visible_diffuse = False
def pose(S, t):
    import hero; p, yaw, pitch, roll, ph, air = J.sleigh(t); r = bpy.data.objects['ROOT']; r.location = p - np.array([0, 0, .02]); r.rotation_quaternion = (Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(pitch, 3, 'X') @ Matrix.Rotation(roll, 3, 'Y')).to_quaternion()
    for a in bpy.data.objects:
        if 'ph' in a: q = ph + a['ph']; go = J.gait(t); hero.set_pose(a, q, (1 + .25 * air) * go, idle(t, a['ph'], 1 - go)); a.location.z = .02 * go + .035 * go * math.sin(4 * math.pi * q + .6) + air * .10 * math.sin(t * 1.7 + a['ph'] * 9)
    m = bpy.data.materials.get('crest_tracks')
    if m: m.node_tree.nodes['NOW'].outputs[0].default_value = float(J.at(t)[1])
    if bpy.data.materials.get('smoke'): from blocks import aspen_house; aspen_house.tick(t); smoke(not all(a.hide_render for a in bpy.data.collections['hero'].all_objects))
    settle(r, [a for a in bpy.data.objects if 'ph' in a], t, air)
    c, l, f = J.camera(t); o = S.camera; o.location = c; import fast; fast.far_bulbs(c); o.rotation_euler = Vector(l - c).to_track_quat('-Z', 'Y').to_euler(); o.data.lens = f; o.data.dof.focus_distance = float(np.linalg.norm(p - c))
def frames(out, F):
    F = list(F); import fast; S = bpy.context.scene; fast.apply(S, 'hero'); S.cycles.debug_bvh_type = 'STATIC_BVH'; S.cycles.debug_use_compact_bvh = True; S.cycles.samples = int(os.environ.get('SPP', S.cycles.samples)); S.render.use_persistent_data = len(F) > 4; print('READY', mem(), 'GB', flush=True)
    for f in F: t = time.time(); pose(S, f / J.FPS); S.render.filepath = os.path.abspath(f'{out}/f{f:05d}.exr'); bpy.ops.render.render(write_still=True); print('FRAME', f, round(time.time() - t), 's', mem(), 'GB', flush=True)
# middle of each frontage along Lincoln, for sidewalk height and level of detail
FRONT = {'942': 396, '928': 420, '924': 431, '912': 443, '908': 452, '902': 462, '941': 391, '929': 411, '917': 431, '911': 450, '903': 462, '842': 501, '830': 516, '828': 528, '824': 536, '822': 544, '818': 551, '810': 563, '802': 578, '807': 578, '813': 563, '817': 551, '821': 544, '827': 536, '831': 524, '837': 513, '843': 505, '845': 497,
         '744': 614, '740': 621, '738': 629, '734': 637, '730': 652, '720': 670, '708': 689, '704': 697, 'tower': 687, '745': 616, '737': 632, '729': 647, '703': 677, '644': 730, '628': 760, '624': 776, '612': 796, '600': 811, '522': 886, 'lawn': 888, '635': 753, '617': 780, '601': 803, '555': 852, '521': 887, '501': 922}
if __name__ == '__main__':
    a = sys.argv[1:]; T0 = time.time()
    L = lock(); T0 = time.time()
    if a[0] == 'shoot': build(float(a[2]), float(a[3]), *([int(x) for x in a[5:8]] or [1280, 720, 24])); import lean; lean.lean(bpy.context.scene); bpy.data.orphans_purge(do_recursive=True); frames(a[1], map(int, a[4].split(',')))
    elif a[0] == 'build':
        q = [int(x) for x in a[4:7]] or [1280, 720, 24]; build(float(a[2]), float(a[3]), *q); import lean; lean.lean(bpy.context.scene); bpy.data.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[1]), compress=False); print('BUILT', round(time.time() - T0), 's', len(bpy.data.objects), 'objects', mem(), 'GB', flush=True)
    else:
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[1])); print('LOAD', round(time.time() - T0), 's', mem(), 'GB', flush=True); frames(a[2], map(int, a[3].split(',')))
