"""The moving sleigh as its own cheap layer, to be laid over a separately made picture of the still town.

The town is needed only once per stretch of road: `capture` looks round from where the sleigh will be and stores
what lights it (a panorama with distances, the lamps that reach it, the shape of the snow under it). `strip` keeps
only the sleigh. After that each frame needs only the small file: the panorama is unfolded into a glowing relief
of the street, so the light comes from the right distance and direction, and the real lamps are put back as lamps.

herolayer.py capture town.blend outdir frame[,frame...]          one capture per listed frame (24 fps film time)
herolayer.py strip town.blend hero.blend                         the sleigh, its materials and nothing else
herolayer.py bake hero.blend capturedir                           finishes the captures (snow light without the sleigh); once
herolayer.py render hero.blend capturedir outdir frame[,...] [W H spp]
In other programs: capture(S, root, path), bake(path), attach(S, pathA, pathB, mix), layers(S, root, out, W, H), then
lay(plate, distances, out) on the finished files, without Blender."""
import sys, os, math, json, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
GX, WY, GS = (-6.4, 6.4), (-8., 19.), .08     # snow that receives shadow and lantern light: across, along (sleigh at 0, heading +y), grid step
GY = (WY[0] - 11, WY[1] + 11)     # what a capture holds of it: captures are 20 m apart, so the sleigh is up to 10 m from the nearest one, and WY goes with the sleigh
BOX = ((-1.15, 1.15), (-1.6, 12.9), (-.05, 2.75))   # everything that moves, in the sleigh's own space
def hero_objects():
    import bpy; return list(bpy.data.collections['hero'].all_objects)

# ---------- once per stretch of street, with the whole town loaded ----------
def _exr(S, on=True):
    im = S.render.image_settings; im.media_type = 'MULTI_LAYER_IMAGE'; im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '16' if on else '32'; im.exr_codec = 'ZIP'
def capture(S, root, path, W=1024, spp=32, reach=60., far=600., lamps_max=60, reuse=False):
    """Panorama + distances + lamps + snow heights around the sleigh `root` (its matrix gives place and heading). Writes path.exr and path.npz."""
    import bpy, fast; from mathutils import Vector, Matrix; fast.quiet_emitters()
    H = hero_objects(); keep = [(o, o.hide_render, o.hide_viewport) for o in H]
    vl = bpy.context.view_layer; vl.update(); M = root.matrix_world.copy()
    for o in H: o.hide_render = o.hide_viewport = True
    vl.update(); R0 = M.to_translation(); yaw = math.atan2(M[1][0], M[0][0]); T = Matrix.Translation(R0) @ Matrix.Rotation(yaw, 4, 'Z'); c = T @ Vector((0, 4.5, 2.3)); dg = bpy.context.evaluated_depsgraph_get()
    L = []
    for it in dg.object_instances:
        o = it.object
        if o.type != 'LIGHT': continue
        mw = it.matrix_world.copy(); d = o.data; q = (mw.to_translation() - c).length
        if q > far or d.energy <= 0: continue
        L.append(dict(type=d.type, energy=d.energy, color=list(d.color), soft=getattr(d, 'shadow_soft_size', 0), shape=getattr(d, 'shape', ''), sx=getattr(d, 'size', 0), sy=getattr(d, 'size_y', 0), spread=getattr(d, 'spread', math.pi), spot=getattr(d, 'spot_size', 0), blend=getattr(d, 'spot_blend', 0), m=[list(r) for r in mw], ob=o.original.name, near=d.energy / q ** 2, q=q))
    L.sort(key=lambda l: -l['near']); L = [l for l in L if l.pop('q') <= reach or l['near'] > .02 * L[0]['near']]      # the floodlights of the ski slope are strong: on the crest two thirds of their light come from more than 60 m away
    # the panorama leaves the lamps themselves out: they come back as real lamps
    lamps = [o for o in bpy.data.objects if o.type == 'LIGHT']; lv = [o.visible_camera for o in lamps]
    for o in lamps: o.visible_camera = False
    cam = bpy.data.cameras.new('pano'); cam.type = 'PANO'; cam.panorama_type = 'EQUIRECTANGULAR'; cam.clip_end = 30000; co = bpy.data.objects.new('pano', cam); S.collection.objects.link(co); co.location = c; co.rotation_euler = (math.pi / 2, 0, 0); r = S.render; Y = S.cycles; old = (S.camera, r.resolution_x, r.resolution_y, Y.samples, r.use_border, r.filepath, Y.use_denoising); S.camera = co
    dp = vl.use_pass_z; vl.use_pass_z = True; r.resolution_x, r.resolution_y = W, W // 2; Y.samples = spp; r.use_border = False; r.filepath = path + '.exr'; _exr(S, False)
    if reuse and os.path.exists(path + '.npz'): z = np.load(path + '.npz'); im = {'Combined': z['rgb'].astype('f4')}; D = z['depth']
    else: bpy.ops.render.render(write_still=True); im = read(path + '.exr'); D = im['Depth']; os.remove(path + '.exr')
    # the snow's shape and colour, seen straight down from just above head height with a parallel camera
    xs, ys = np.arange(GX[0] + GS / 2, GX[1], GS), np.arange(GY[0] + GS / 2, GY[1], GS); cam.type = 'ORTHO'; cam.ortho_scale = GY[1] - GY[0]; cam.clip_start = .01; cam.clip_end = 12; co.location = T @ Vector(((GX[0] + GX[1]) / 2, (GY[0] + GY[1]) / 2, 1.7)); co.rotation_euler = (0, 0, yaw); r.resolution_x, r.resolution_y = len(xs), len(ys); Y.samples = 4; Y.use_denoising = False; dc = vl.use_pass_diffuse_color; vl.use_pass_diffuse_color = True; r.filepath = path + '_g.exr'; bpy.ops.render.render(write_still=True); vl.use_pass_diffuse_color = dc
    g = read(path + '_g.exr'); Z = g['Depth'][::-1]; Z = np.where((Z > 0) & (Z < 12), co.location.z - Z, np.nan).astype('f4'); alb = next(v for k, v in g.items() if k.lower().replace(' ', '') in ('diffcol', 'diffusecolor'))[::-1, :, :3]; os.remove(path + '_g.exr')
    # how much of each lamp really arrives: white balls where the sleigh will be, lit by one lamp at a time, first in the town and then without it
    top = list(dict.fromkeys(l['ob'] for l in L))[:lamps_max]; po = _balls(T); S.collection.objects.link(po)
    _over(cam, co, T, r); mb = Y.max_bounces; Y.max_bounces = 4; Y.samples = 128; ada = Y.use_adaptive_sampling; Y.use_adaptive_sampling = False; r.filepath = path + '_p.exr'; bpy.ops.render.render(write_still=True); whole = _each(read(path + '_p.exr')['Combined']); Y.max_bounces = 0; Y.samples = 192
    S2 = bpy.data.scenes.new('free'); S2.collection.objects.link(po); S2.collection.objects.link(co); S2.camera = co; S2.render.engine = 'CYCLES'; S2.render.use_persistent_data = False; Y2 = S2.cycles; Y2.max_bounces = 0; Y2.samples = 192; Y2.use_denoising = False; Y2.use_adaptive_sampling = False; S2.render.resolution_x, S2.render.resolution_y = 16, 280; S2.render.film_transparent = r.film_transparent; _exr(S2, False); res = []; og = {n: bpy.data.objects[n].lightgroup for n in top}
    for i, n in enumerate(top): bpy.data.objects[n].lightgroup = f'L{i:03d}'
    bare = []
    for l in L:
        if l['ob'] in top: o = bpy.data.objects.new('bare', bpy.data.objects[l['ob']].data); o.matrix_world = Matrix(l['m']); o.visible_camera = False; o.lightgroup = f"L{top.index(l['ob']):03d}"; S2.collection.objects.link(o); bare.append(o)
    for q, v in ((S, vl), (S2, S2.view_layers[0])):
        for i in range(len(top)): v.lightgroups.add(name=f'L{i:03d}')
        q.render.filepath = path + '_p.exr'; bpy.ops.render.render(write_still=True, scene=q.name); im2 = read(path + '_p.exr'); res.append(np.array([_each(im2[f'Combined_L{i:03d}']) for i in range(len(top))])); os.remove(path + '_p.exr')
        for g in [g for g in v.lightgroups if g.name[0] == 'L' and g.name[1:].isdigit()]: v.lightgroups.remove(g)
    for n, g in og.items(): bpy.data.objects[n].lightgroup = g
    bpy.data.batch_remove(bare)
    town, free = res; fill = free.max(1, keepdims=True) * .02 + 1e-9; through = {n: ((town[i] + fill[i] * (town[i].sum(0) + 1e-9) / (free[i].sum(0) + 1e-9)) / (free[i] + fill[i])).clip(0, 1.02) for i, n in enumerate(top)}; bpy.data.scenes.remove(S2); me = po.data; bpy.data.objects.remove(po); bpy.data.meshes.remove(me)   # [ball, colour]
    S.camera, r.resolution_x, r.resolution_y, Y.samples, r.use_border, r.filepath, Y.use_denoising = old; Y.max_bounces = mb; Y.use_adaptive_sampling = ada; vl.use_pass_z = dp; bpy.data.objects.remove(co)
    for o, v in zip(lamps, lv): o.visible_camera = v
    for o, a, b in keep: o.hide_render, o.hide_viewport = a, b
    K = []; big = max([l['near'] * through[l['ob']].max() for l in L if l['ob'] in through] or [0])
    for l in L:
        t = through.get(l['ob'])
        if t is not None and l['near'] * t.max() > .004 * big: l['through'] = t.round(4).tolist(); K.append(l)
    np.savez_compressed(path + '.npz', rgb=im['Combined'][..., :3].astype('f2'), depth=D.astype('f4'), c=np.array(c), T=np.array(T), Z=Z, alb=alb.astype('f2'), xs=xs, ys=ys, whole=whole, lamps=json.dumps(K)); return dict(lamps=(len(K), len(L)), through=[(l['ob'], round(l['near'], 2), [round(q[0], 2) for q in l['through']]) for l in K[:12]], ground=float(np.isfinite(Z).mean()), z=float(np.nanmedian(Z)) if np.isfinite(Z).any() else None, albedo=alb.mean((0, 1)).round(2).tolist())
BALLS = np.linspace(-1, 11.5, 6)
def _balls(T):
    """White balls along the place of the sleigh: test bodies for the light."""
    import bpy, bmesh; from mathutils import Matrix; me = bpy.data.meshes.new('probe'); bm = bmesh.new()
    for y in BALLS: bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=.3, matrix=T @ Matrix.Translation((0, y, 1.35)))
    bm.to_mesh(me); bm.free(); me.shade_smooth(); m = bpy.data.materials.get('probe')
    if m is None: m = bpy.data.materials.new('probe'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); nt.links.new(nt.nodes.new('ShaderNodeBsdfDiffuse').outputs[0], nt.nodes.new('ShaderNodeOutputMaterial').inputs[0])
    me.materials.append(m); return bpy.data.objects.new('probe', me)
def _over(cam, co, T, r):
    from mathutils import Vector, Matrix; cam.type = 'ORTHO'; cam.ortho_scale = 14.; cam.clip_start = .01; cam.clip_end = .8; co.matrix_world = T @ Matrix.Translation((0, float(BALLS.mean()), 1.75)); r.resolution_x, r.resolution_y = 16, 280
def _each(im):
    """mean colour on each ball, in the order of BALLS"""
    n, w = im.shape[:2]; y = ((n / 2 - np.arange(n) - .5) * 14. / n + BALLS.mean())[:, None]; x = ((np.arange(w) + .5 - w / 2) * 14. / n)[None]; return np.array([im[(y - b) ** 2 + x ** 2 < .25 ** 2][:, :3].mean(0) for b in BALLS])
def strip(S, path):
    """Removes the town and saves the sleigh by itself."""
    import bpy; H = set(hero_objects()) | {S.camera}
    bpy.data.batch_remove([o for o in bpy.data.objects if o not in H]); hc = bpy.data.collections['hero']
    bpy.data.batch_remove([c for c in bpy.data.collections if c is not hc])
    if hc.name not in S.collection.children: S.collection.children.link(hc)
    bpy.data.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path), compress=False, copy=True)

# ---------- the small scene ----------
def read(path):
    """OpenEXR layers of a render as {pass: array}, whatever way the channels were split."""
    import OpenEXR; out = {}
    for p in OpenEXR.File(path).parts:
        for k, v in p.channels.items():
            n = (p.header.get('name', '') + '.' + k).split('.'); n = [q for q in n if q]; a = v.pixels.astype('f4')
            if a.ndim == 3: out[n[-2] if n[-1] in ('RGBA', 'RGB', 'XYZW', 'XYZ') and len(n) > 1 else n[-1]] = a
            else: out.setdefault('_' + n[-2], {})[n[-1]] = a
    for k in [k for k in out if k[0] == '_']:
        d = out.pop(k); a = [d[c] for c in 'RGBAXYZW' if c in d and not ('R' in d and c in 'XYZW')] or list(d.values()); out[k[1:]] = np.stack(a, -1) if len(a) > 1 else a[0]
    return {k: (v[..., 0] if k in ('Depth', 'Mist') and v.ndim == 3 else v) for k, v in out.items()}
_cap = {}
def load(path):
    if path not in _cap: _cap.clear() if len(_cap) > 6 else 0; z = np.load(path + '.npz'); _cap[path] = {k: z[k] for k in z.files}; _cap[path]['lamps'] = json.loads(str(z['lamps']))
    return _cap[path]
def _image(path, rgb):
    """One image per capture, never overwritten: a running Cycles session would keep showing the old contents."""
    import bpy; n = 'hl ' + path[-55:]; im = bpy.data.images.get(n)
    if im is None: h, w = rgb.shape[:2]; im = bpy.data.images.new(n, w, h, alpha=False, float_buffer=True, is_data=True); im.pixels.foreach_set(np.concatenate([rgb.astype('f4'), np.ones((h, w, 1), 'f4')], -1)[::-1].ravel()); im.update(); im.pack()
    return im
def _relief(cap, name, far=1500.):
    """The panorama pushed out to its measured distances: a shell of the street as seen from the sleigh."""
    import bpy; D = np.minimum(np.where(np.isfinite(cap['depth']) & (cap['depth'] > 0), cap['depth'], far), far); h, w = D.shape; k = max(1, w // 256); m, n = h // k, w // k; d = np.median(D[:m * k, :n * k].reshape(m, k, n, k).transpose(0, 2, 1, 3).reshape(m, n, -1), -1)
    # each cell is a facet of its own; it shares corners only with neighbours at a similar distance, so nothing stretches from a garland to the sky
    e = np.zeros((m, n, 4)); q = np.pad(np.pad(d, ((0, 0), (1, 1)), mode='wrap'), ((1, 1), (0, 0)), mode='edge')
    for c, (cj, ci) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        sm = np.zeros((m, n)); ct = np.zeros((m, n))
        for dj in (cj - 1, cj):
            for di in (ci - 1, ci): v = q[1 + dj:1 + dj + m, 1 + di:1 + di + n]; ok = np.abs(v - d) < .3 * np.minimum(v, d); sm += np.where(ok, v, 0); ct += ok
        e[..., c] = sm / ct
    J, I = np.meshgrid(np.arange(m), np.arange(n), indexing='ij'); th = np.pi / 2 - np.stack([J, J + 1, J + 1, J], -1) / m * np.pi; ph = np.pi - np.stack([I, I, I + 1, I + 1], -1) / n * 2 * np.pi    # equirectangular, middle column looks along +y
    P = np.stack([-np.cos(th) * np.sin(ph), np.cos(th) * np.cos(ph), np.sin(th)], -1) * e[..., None] + cap['c']; F = np.arange(m * n * 4).reshape(-1, 4)
    # leave out the piece that the real snow patch replaces
    Ti = np.linalg.inv(cap['T']); C = P.reshape(-1, 3)[F].mean(1); q = C @ Ti[:3, :3].T + Ti[:3, 3]; g = _height(cap, q[:, 0], q[:, 1]); cut = (q[:, 0] > GX[0]) & (q[:, 0] < GX[1]) & (q[:, 1] > GY[0]) & (q[:, 1] < GY[1]) & (np.abs(C[:, 2] - g) < 1.0); F = F[~cut]
    me = bpy.data.meshes.new(name); me.from_pydata(P.reshape(-1, 3).tolist(), [], F.tolist()); return me
def _filled(cap):
    """Heights of the snow patch without holes, or None where there is hardly any ground"""
    Z = cap['Z']; ok = np.isfinite(Z)
    if ok.mean() < .2: return None
    if not ok.all():
        from scipy.ndimage import distance_transform_edt as edt; i = edt(~ok, return_distances=False, return_indices=True); Z = Z[tuple(i)]
    return Z
def _height(cap, x, y):
    """The patch's height under points given in the sleigh's own directions. On a slope its two ends lie metres apart: one height for all left strips of the panorama standing over the snow"""
    Z = _filled(cap)
    if Z is None: return np.full(len(x), -1e9)
    X, Y = cap['xs'], cap['ys']; i, j = (np.clip(np.rint((v - a[0]) / (a[1] - a[0])), 0, len(a) - 1).astype(int) for v, a in ((x, X), (y, Y))); return Z[j, i]
def _ground(cap, name):
    import bpy; Z = _filled(cap)
    if Z is None: return None
    X, Y = np.meshgrid(cap['xs'], cap['ys']); T = cap['T']; V = np.stack([X * T[0, 0] + Y * T[0, 1] + T[0, 3], X * T[1, 0] + Y * T[1, 1] + T[1, 3], Z], -1).reshape(-1, 3); h, w = Z.shape; I = np.arange(h * w).reshape(h, w); F = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4); me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F.tolist()); me.shade_smooth(); at = me.color_attributes.new('alb', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.concatenate([cap['alb'].astype('f4').reshape(-1, 3), np.ones((h * w, 1), 'f4')], 1).ravel()); me.color_attributes.new('inv', 'FLOAT_COLOR', 'POINT'); return me
def attach(S, a, b=None, mix=0.):
    """Lights the small scene from capture a, or from a blend of a and b while the sleigh travels between them."""
    import bpy; from mathutils import Matrix; A = load(a); B = load(b) if b else A; near = A if mix < .5 else B; key = f'{a}|{b}'; side = f'{a if mix < .5 else b}'
    c = bpy.data.collections.get('proxy') or bpy.data.collections.new('proxy')
    if c.name not in S.collection.children: S.collection.children.link(c)
    m = bpy.data.materials.get('panorama')
    if m is None:
        m = bpy.data.materials.new('panorama'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; geo = N('ShaderNodeNewGeometry'); mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.name = 'mix'; mx.inputs[0].default_value = 0
        for i in (0, 1):
            v = N('ShaderNodeVectorMath'); v.operation = 'SUBTRACT'; v.name = f'c{i}'; tx = N('ShaderNodeTexEnvironment'); tx.name = f't{i}'; nt.links.new(geo.outputs['Position'], v.inputs[0]); rot = N('ShaderNodeVectorRotate'); rot.rotation_type = 'Z_AXIS'; rot.inputs['Angle'].default_value = -math.pi / 2; nt.links.new(v.outputs[0], rot.inputs['Vector']); nt.links.new(rot.outputs[0], tx.inputs[0]); nt.links.new(tx.outputs[0], mx.inputs[6 + i])
        em = N('ShaderNodeEmission'); out = N('ShaderNodeOutputMaterial'); nt.links.new(mx.outputs[2], em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0]); m.cycles.emission_sampling = 'NONE'
    nd = m.node_tree.nodes
    if c.get('hl_key') != key:
        for i, (q, n) in enumerate(((A, a), (B, b or a))): nd[f't{i}'].image = _image(n, q['rgb']); nd[f'c{i}'].inputs[1].default_value = q['c'].tolist()
        c['hl_key'] = key
    nd['mix'].inputs[0].default_value = mix
    if c.get('hl_side') != side:
        for o in [o for o in c.objects if o.type == 'MESH']: me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
        me = _relief(near, 'relief'); me.materials.append(m); o = bpy.data.objects.new('relief', me); c.objects.link(o); o.visible_camera = False; o.visible_shadow = False
        g = _ground(near, 'patch')
        if g: g.materials.append(_snow()); o = bpy.data.objects.new('patch', g); c.objects.link(o); o.visible_camera = False
        c['hl_side'] = side
    lamps = {}; ny = np.linspace(*GY, 24); Tn = near['T']; W = Tn[:3, 3] + ny[:, None] * Tn[:3, 1]      # points along the way at which each lamp's reach is set
    for q, w in ((A, 1 - mix if b else 1), (B, mix if b else 0)):
        s = (W - q['T'][:3, 3]) @ q['T'][:3, 1]
        for l in q['lamps']: k = tuple(np.round([r[3] for r in l['m'][:3]], 2)); t = np.array(l['through']); t = t if t.ndim == 2 else np.ones((len(BALLS), 3)); e = lamps.setdefault(k, [l, np.zeros((len(ny), 3))]); e[1] += w * np.stack([np.interp(s, BALLS, t[:, i]) for i in range(3)], 1)
    names = set()
    for k, (l, e) in lamps.items():
        n = f'lamp{k}'; names.add(n); o = bpy.data.objects.get(n)
        if o is None:
            d = bpy.data.lights.new(n, l['type']); d.color = l['color']; d.use_shadow = True; d.cycles.use_multiple_importance_sampling = False
            if l['type'] == 'AREA': d.shape = l['shape'] or 'SQUARE'; d.size = l['sx']; d.size_y = l['sy']; d.spread = l['spread']
            else:
                d.shadow_soft_size = l['soft']
                if l['type'] == 'SPOT': d.spot_size, d.spot_blend = l['spot'], l['blend']
            o = bpy.data.objects.new(n, d); o.matrix_world = Matrix(l['m']); c.objects.link(o); o.visible_camera = False; _screen(d, len(ny))
        m = max(float(e.max()), 1e-6); o.data.energy = l['energy'] * m; ln = o.data.node_tree.nodes
        for el, v in zip(ln['reach'].color_ramp.elements, e / m): el.color = (*v, 1)
        ln['from'].inputs[1].default_value = Tn[:3, 3] + np.array([0, 0, 1.35]); ln['along'].inputs[1].default_value = Tn[:3, 1]
    for o in [o for o in c.objects if o.type == 'LIGHT' and o.name not in names]: d = o.data; bpy.data.objects.remove(o); bpy.data.lights.remove(d)
    _level(S, near, A, B, mix); w = S.world
    if w is None or w.name != 'behind':   # seen through the gaps between facets: the same picture at infinity
        w = bpy.data.worlds.get('behind') or bpy.data.worlds.new('behind'); S.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); N, K_ = nt.nodes.new, nt.links.new; tc = N('ShaderNodeTexCoord'); rot = N('ShaderNodeVectorRotate'); rot.rotation_type = 'Z_AXIS'; rot.inputs['Angle'].default_value = -math.pi / 2; K_(tc.outputs['Generated'], rot.inputs['Vector']); mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.name = 'mix'
        for i in (0, 1): tx = N('ShaderNodeTexEnvironment'); tx.name = f't{i}'; K_(rot.outputs[0], tx.inputs[0]); K_(tx.outputs[0], mx.inputs[6 + i])
        bg = N('ShaderNodeBackground'); K_(mx.outputs[2], bg.inputs[0]); K_(bg.outputs[0], N('ShaderNodeOutputWorld').inputs[0]); w.cycles.sampling_method = 'NONE'
    for i in (0, 1): w.node_tree.nodes[f't{i}'].image = nd[f't{i}'].image
    w.node_tree.nodes['mix'].inputs[0].default_value = mix
    for im in [im for im in bpy.data.images if im.name.startswith('hl ') and not im.users]: bpy.data.images.remove(im)
    return any(o.name.startswith('patch') for o in c.objects)
def _screen(d, n):
    """What stands round a lamp (its housing, a window, a wreath) dims it differently towards each part of the team. The lamp looks where
    its ray crosses the height of the deer's backs, and takes its strength from a scale along the way."""
    d.use_nodes = True; nt = d.node_tree; nt.nodes.clear(); N, K = nt.nodes.new, nt.links.new; g = N('ShaderNodeNewGeometry')
    def v(op, a, b=None, name=''):
        q = N('ShaderNodeVectorMath'); q.operation = op; q.name = name or op; K(a, q.inputs[0]); b is not None and K(b, q.inputs[1]); return q
    def m(op, a, b=None, c=None):
        q = N('ShaderNodeMath'); q.operation = op
        for i, x in enumerate((a, b, c)):
            if x is None: continue
            if isinstance(x, (int, float)): q.inputs[i].default_value = x
            else: K(x, q.inputs[i])
        return q.outputs[0]
    p = v('SUBTRACT', g.outputs['Position'], name='from').outputs[0]; dz = N('ShaderNodeSeparateXYZ'); K(g.outputs['Incoming'], dz.inputs[0]); pz = N('ShaderNodeSeparateXYZ'); K(p, pz.inputs[0]); t = m('DIVIDE', pz.outputs[2], m('MAXIMUM', m('ABSOLUTE', dz.outputs[2]), .02)); sc = N('ShaderNodeVectorMath'); sc.operation = 'SCALE'; K(g.outputs['Incoming'], sc.inputs[0]); K(m('ABSOLUTE', t), sc.inputs['Scale'])
    hit = v('ADD', p, sc.outputs[0]).outputs[0]; al = v('DOT_PRODUCT', hit, name='along'); f = m('DIVIDE', m('SUBTRACT', al.outputs['Value'], GY[0]), GY[1] - GY[0]); r = N('ShaderNodeValToRGB'); r.name = 'reach'; K(f, r.inputs[0]); e = r.color_ramp.elements
    while len(e) < n: e.new(.5)
    for i in range(n): e[i].position = i / (n - 1)
    em = N('ShaderNodeEmission'); K(r.outputs[0], em.inputs[0]); K(em.outputs[0], N('ShaderNodeOutputLight').inputs[0])
def _snow():
    """Snow as it is for every ray but the camera's. The camera sees light divided by the light that falls there without the sleigh,
    so an undisturbed patch renders as plain 1 and the picture is directly the factor for the background. Fades out at the rim."""
    import bpy; m = bpy.data.materials.get('patchsnow')
    if m is None:
        m = bpy.data.materials.new('patchsnow'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, K = nt.nodes.new, nt.links.new; a, i, lp, mx, d, tr, ms, o = N('ShaderNodeVertexColor'), N('ShaderNodeVertexColor'), N('ShaderNodeLightPath'), N('ShaderNodeMix'), N('ShaderNodeBsdfDiffuse'), N('ShaderNodeBsdfTransparent'), N('ShaderNodeMixShader'), N('ShaderNodeOutputMaterial'); a.layer_name = 'alb'; i.layer_name = 'inv'; mx.data_type = 'RGBA'
        cam = lp.outputs['Is Camera Ray']; K(cam, mx.inputs[0]); K(a.outputs[0], mx.inputs[6]); K(i.outputs[0], mx.inputs[7]); K(mx.outputs[2], d.inputs[0]); g = N('ShaderNodeMath'); g.operation = 'SUBTRACT'; g.inputs[0].default_value = 1; K(i.outputs['Alpha'], g.inputs[1]); q = N('ShaderNodeMath'); q.operation = 'MULTIPLY'; K(g.outputs[0], q.inputs[0]); K(cam, q.inputs[1]); K(q.outputs[0], ms.inputs[0]); K(d.outputs[0], ms.inputs[1]); K(tr.outputs[0], ms.inputs[2]); K(ms.outputs[0], o.inputs[0])
    return m
def _level(S, near, A, B, mix):
    """Tells the patch how much light it gets without the sleigh. Kept as S['hl_gain'] times the inverse, so colours stay below 1."""
    import bpy; o = bpy.data.objects.get('patch')
    if o is None: return
    from scipy.ndimage import map_coordinates; h, w = near['Z'].shape; X, Y = np.meshgrid(near['xs'], near['ys'])
    def at(q):
        if 'E0' not in q: return None
        if q is near: return q['E0'].astype('f4')
        P = np.stack([X, Y, 0 * X, 0 * X + 1], -1) @ near['T'].T @ np.linalg.inv(q['T']).T; c = [(P[..., 1] - q['ys'][0]) / GS, (P[..., 0] - q['xs'][0]) / GS]; v = np.stack([map_coordinates(q['E0'][..., i].astype('f4'), c, order=1, cval=-1.) for i in range(3)], -1); return np.where(v < 0, near['E0'], v)
    a, b = at(A), at(B); a = b if a is None else a; b = a if b is None else b; E = np.ones((h, w, 3), 'f4') if a is None else a * (1 - mix) + b * mix; E = np.maximum(E, 1e-3); c = max(float(np.percentile(E, 3)), .12); rim = np.minimum(np.minimum(np.arange(w), np.arange(w)[::-1])[None], np.minimum(np.arange(h), np.arange(h)[::-1])[:, None]) * GS; root = bpy.data.objects.get('ROOT')
    if root: M = np.array(root.matrix_world); y = np.array([M[0, 1], M[1, 1]]) / math.hypot(M[0, 1], M[1, 1]); d = (np.stack([X, Y, 0 * X, 0 * X + 1], -1) @ near['T'].T)[..., :2] - M[:2, 3]; al, ac = d @ y, d @ np.array([y[1], -y[0]]); rim = np.min([rim, al - WY[0], WY[1] - al, ac - GX[0], GX[1] - ac], 0)      # the patch goes with the sleigh, not with the capture
    r = np.clip(rim / 1.2, 0, 1); r = r * r * (3 - 2 * r)
    if a is None: r = np.ones_like(r); c = 1.
    o.data.color_attributes['inv'].data.foreach_set('color', np.concatenate([np.minimum(c / E, 40), r[..., None]], -1).astype('f4').ravel()); o.data.update(); S['hl_gain'] = c
def bake(path):
    """Adds to a capture the light that reaches the snow patch in the small scene without the sleigh. Once per capture, a few seconds.
    Returns, for six white balls from the back of the sleigh to the first deer, light here / light in the town, by colour: should be near 1."""
    import bpy; from mathutils import Matrix, Vector; S = bpy.data.scenes.new('bake'); cap = load(path); cap.pop('E0', None); ok = attach(S, path)
    if ok:
        r, Y = S.render, S.cycles; setup(S, None); r.use_persistent_data = False; Y.max_bounces = 1; Y.samples = 64; Y.use_adaptive_sampling = False; r.film_transparent = False; cam = bpy.data.cameras.new('bake'); cam.type = 'ORTHO'; cam.ortho_scale = GS * len(cap['ys']); cam.clip_start = .01; cam.clip_end = 40; co = bpy.data.objects.new('bake', cam); S.collection.objects.link(co); T = Matrix(cap['T'].tolist()); co.matrix_world = T @ Matrix.Translation((float(cap['xs'].mean()), float(cap['ys'].mean()), 6.)); S.camera = co; p = bpy.data.objects['patch']; v = p.visible_camera; p.visible_camera = True
        r.resolution_x, r.resolution_y = len(cap['xs']), len(cap['ys']); r.filepath = path + '_e.exr'; bpy.ops.render.render(write_still=True, scene=S.name); p.visible_camera = v; cap['E0'] = read(path + '_e.exr')['Combined'][::-1, :, :3].astype('f2'); po = _balls(T); S.collection.objects.link(po); _over(cam, co, T, r); Y.max_bounces = 4; Y.use_denoising = False; bpy.ops.render.render(write_still=True, scene=S.name); cap['here'] = _each(read(path + '_e.exr')['Combined']); bpy.data.objects.remove(po); os.remove(path + '_e.exr'); np.savez_compressed(path + '.npz', **{k: (json.dumps(q) if k == 'lamps' else q) for k, q in cap.items()}); bpy.data.objects.remove(co)
    bpy.data.scenes.remove(S); return (cap['here'] / cap['whole']).round(2).tolist() if 'here' in cap and 'whole' in cap else ok
def setup(S, fur=.5):
    """Render settings for the layer passes. Call once, before the first render."""
    import fast; fast.quiet_emitters()
    if fur: fast.thin_fur(2, fur)
    C = S.cycles; S.render.engine = 'CYCLES'; S.render.film_transparent = True; C.max_bounces = 4; C.diffuse_bounces = 2; C.glossy_bounces = 2; C.transmission_bounces = 2; C.transparent_max_bounces = 16; C.sample_clamp_indirect = 3; C.use_light_tree = True; C.use_denoising = True; C.denoiser = 'OPENIMAGEDENOISE'; C.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; C.denoising_prefilter = 'ACCURATE'; S.render.use_persistent_data = True; S.cycles_curves.shape = 'RIBBONS'; S.render.use_compositing = S.render.use_sequencer = False
    v = S.view_layers[0]; v.use_pass_z = True; v.use_pass_mist = False; _exr(S)
def border(S, root, pad=.015, box=BOX):
    import bpy; from bpy_extras.object_utils import world_to_camera_view as w2c; from mathutils import Vector
    bpy.context.view_layer.update(); P = np.array([w2c(S, S.camera, root.matrix_world @ Vector((x, y, z)))[:] for x in np.linspace(*box[0], 3) for y in np.linspace(*box[1], 11) for z in np.linspace(*box[2], 3)]); P = P[P[:, 2] > .3]
    if not len(P): return None
    lo, hi = np.clip(P[:, :2].min(0) - pad, 0, 1), np.clip(P[:, :2].max(0) + pad, 0, 1); return (float(lo[0]), float(hi[0]), float(lo[1]), float(hi[1])) if (hi > lo + .002).all() else None
def _go(S, path, W, H, spp, thr, bd):
    import bpy; r = S.render; r.resolution_x, r.resolution_y = W, H; S.cycles.samples = spp; S.cycles.use_adaptive_sampling = thr > 0; S.cycles.adaptive_threshold = max(thr, .001); r.use_border = True; r.use_crop_to_border = False; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = bd; r.filepath = path; bpy.ops.render.render(write_still=True)
def layers(S, root, out, W=1280, H=720, spp=16, shadow_spp=16, shadow_div=3, thr=0., ground=True, vectors=False):
    """Two renders: out_hero.exr (colour, alpha, depth) and out_shadow.exr (what the sleigh does to the light on the snow: 1 = nothing).
    vectors adds the Vector pass for blur(); the scene must then be posed with keyed()."""
    import bpy; hero = hero_objects(); patch = [o for o in bpy.data.objects if o.name.startswith('patch')]; bd = border(S, root)
    for o in hero:
        if 'hl_cam' not in o: o['hl_cam'] = o.visible_camera
    def view(h, p):
        S.cycles.max_bounces = 4 if h else 1; S.cycles.film_exposure = 1. if h else 1 / S.get('hl_gain', 1.)
        for o in hero:
            q = h and bool(o['hl_cam'])
            if o.visible_camera != q: o.visible_camera = q
        for o in patch:
            if o.visible_camera != p: o.visible_camera = p
    view(True, False); S.view_layers[0].use_pass_vector = vectors; _go(S, out + '_hero.exr', W, H, spp, thr, bd or (0, .02, 0, .02)); S.view_layers[0].use_pass_vector = False
    if ground and patch:
        gb = border(S, root, .01, (GX, WY, (-.1, .2)));   # the whole patch: cut inside its faded rim it left a thin bright line across the road
        view(False, True); _go(S, out + '_shadow.exr', W // shadow_div, H // shadow_div, shadow_spp, thr, gb or (0, 1, 0, 1)); view(True, False)

def _wide(cap, root, side, near):
    """Ground for even(): true heights (the capture's where it saw them, else the terrain's, eased together) round the sleigh, `side` metres to the left and right.
    Colour as the measured snow. Fades out at the rim."""
    import bpy; from scipy.ndimage import map_coordinates, distance_transform_edt as edt; T = cap['T']; M = np.array(root.matrix_world); y = np.array([M[0, 1], M[1, 1]]) / math.hypot(M[0, 1], M[1, 1]); g = .16; xs, ys = np.arange(-side, side + g / 2, g), np.arange(WY[0] - 3, WY[1] + 6 + g / 2, g); X, Y = np.meshgrid(xs, ys)
    P = np.stack([M[0, 3] + X * y[1] + Y * y[0], M[1, 3] - X * y[0] + Y * y[1]], -1); Z = near(P[..., 1].ravel(), P[..., 0].ravel()).reshape(X.shape).astype('f4'); q = (np.stack([P[..., 0], P[..., 1], 0 * X, 0 * X + 1], -1) @ np.linalg.inv(T).T); c = [(q[..., 1] - cap['ys'][0]) / GS, (q[..., 0] - cap['xs'][0]) / GS]
    z = map_coordinates(np.where(np.isfinite(cap['Z']), cap['Z'], -1e6).astype('f8'), c, order=1, cval=-1e6); ok = z > -1e3; e = np.where(ok, z - Z, 0)
    if ok.any(): d, i = edt(~ok, sampling=g, return_indices=True); Z = Z + e[tuple(i)] * np.exp(-d / 2)      # the snow the plough and the piste machine have left lies a little beside the bare terrain
    h, w = Z.shape; I = np.arange(h * w).reshape(h, w); me = bpy.data.meshes.new('wide'); me.from_pydata(np.concatenate([P, Z[..., None]], -1).reshape(-1, 3).tolist(), [], np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4).tolist()); me.shade_smooth(); r = np.minimum(np.minimum(X + side, side - X) / 3, np.minimum(Y - ys[0], ys[-1] - Y) / 3).clip(0, 1); r = r * r * (3 - 2 * r)
    a = cap['alb'].astype('f4').reshape(-1, 3); a = np.median(a, 0); one = np.ones((h * w, 1), 'f4'); me.color_attributes.new('alb', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.concatenate([one * a, one], 1).ravel()); me.color_attributes.new('inv', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.concatenate([one * .8, one * .8, one * .8, r.reshape(-1, 1)], 1).astype('f4').ravel()); me.materials.append(_snow()); return bpy.data.objects.new('wide', me)
def _bared(o, root, side, near):
    """The surroundings without their pieces of snow surface where the ground of even() lies: cutting through it they left fine lines"""
    import bpy; me = o.data; n = len(me.polygons); c = np.empty(3 * n, 'f4'); me.polygons.foreach_get('center', c); c = c.reshape(-1, 3); M = np.array(root.matrix_world); y = np.array([M[0, 1], M[1, 1]]) / math.hypot(M[0, 1], M[1, 1]); d = c[:, :2] - M[:2, 3]; v = np.empty(3 * len(me.vertices), 'f4'); me.vertices.foreach_get('co', v); f = np.array([p.vertices[:] for p in me.polygons])
    out = (abs(d @ np.array([y[1], -y[0]])) < side + 4) & (d @ y > WY[0] - 7) & (d @ y < WY[1] + 10); out[out] = c[out, 2] < near(c[out, 1], c[out, 0]) + 1.2; q = bpy.data.meshes.new('bared'); q.from_pydata(v.reshape(-1, 3).tolist(), [], f[~out].tolist()); [q.materials.append(m) for m in me.materials]; return q
def even(S, root, out, cap, near, W=1280, H=720, spp=16, div=3, strength=1., plain=0.):
    """In place of the shadow picture of layers(), for the flight low over the steep slope: snow under and beside the sleigh with and without the sleigh, and out_shadow.exr = one divided by the other, so that snow without shadow is 1 by itself.
    A capture sees the ground only from 1.7 m above the sleigh to 10.3 m below and 6.4 m to the side. Beyond that two captures disagreed about the undisturbed light (a straight edge in the snow that jumped when
    the nearer capture changed), and the shadow of the flying team, which the floodlights throw up to 2 m aside for each metre of height, was cut off. near(s, d): height of the terrain.
    strength: how much of the shadow is shown (it comes in slowly, high above the snow); plain: share of the picture of layers(), for the passage to the frames that only have that one."""
    import bpy, OpenEXR; hero = hero_objects(); patch = [o for o in bpy.data.objects if o.name.startswith('patch')]; cap = load(cap); up = float(root.matrix_world.translation.z - near(root.matrix_world.translation.y, root.matrix_world.translation.x)[0]); side = 9 + 2 * min(max(up, 0), 9)
    keep = [(o, o.hide_render) for o in hero + patch]; cams = [(o, o.visible_camera) for o in hero]; mb, ex = S.cycles.max_bounces, S.cycles.film_exposure; o = _wide(cap, root, side, near); S.collection.objects.link(o); pic = []; shell = [(q, q.data) for q in bpy.data.objects if q.name.startswith('relief')]; old = rim(read(out + '_shadow.exr')['Combined']) if plain > 0 and os.path.exists(out + '_shadow.exr') else None
    try:
        for q in patch: q.hide_render = True
        for q, m in shell: q.data = _bared(q, root, side, near)
        for q in hero: q.visible_camera = False
        S.cycles.max_bounces = 1; bd = border(S, root, .01, ((-side, side), (WY[0] - 3, WY[1] + 6), (-up - 14, -up + 12))) or (0, 1, 0, 1)
        for bare in (False, True):
            if bare:
                for q in hero: q.hide_render = True
            _go(S, out + '_even.exr', W // div, H // div, spp, 0., bd); pic.append(read(out + '_even.exr'))
    finally:
        me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
        for q, m in shell:
            if q.data != m: x = q.data; q.data = m; bpy.data.meshes.remove(x)
        for q, v in keep: q.hide_render = v
        for q, v in cams: q.visible_camera = v
        S.cycles.max_bounces, S.cycles.film_exposure = mb, ex
    if os.path.exists(out + '_even.exr'): os.remove(out + '_even.exr')
    s, b = (np.nan_to_num(v['Combined']).astype('f4') for v in pic); a = b[..., 3:4].clip(0, 1); f = s[..., :3] / np.maximum(b[..., :3], 1e-3); f = 1 + (f - 1) * strength
    if old is not None: f = f * (1 - plain) + (old[..., :3] + 1 - old[..., 3:4]) * plain
    f = np.where(a > .02, f, 1.) * a
    OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION, 'type': OpenEXR.scanlineimage}, {'Combined.' + c: np.ascontiguousarray(v).astype('f2') for c, v in zip('RGBA', [*np.moveaxis(f, -1, 0), a[..., 0]])} | {'Depth.V': np.ascontiguousarray(pic[0]['Depth']).astype('f4')}).write(out + '_shadow.exr'); return round(side, 1)
def _open(cap, near, top=.8, margin=3):
    """A capture whose heights are kept only where it saw the ground: in a street it also sees crowns, cars, awnings and roofs, and a patch laid over them has walls without any light.
    Snowbanks count as ground; what stands higher than `top` above the terrain goes, with a margin of some cells"""
    from scipy.ndimage import binary_dilation; X, Y = np.meshgrid(cap['xs'], cap['ys']); T, Z = cap['T'], cap['Z']; z = near((X * T[1, 0] + Y * T[1, 1] + T[1, 3]).ravel(), (X * T[0, 0] + Y * T[0, 1] + T[0, 3]).ravel()).reshape(Z.shape)
    ok = np.isfinite(Z) & (np.abs(np.nan_to_num(Z, nan=1e6) - z) < top); ok &= ~binary_dilation(~ok, iterations=margin); return dict(cap, Z=np.where(ok, Z, np.nan), alb=cap['alb'][ok] if ok.sum() > 50 else np.full((1, 3), .8, 'f4'))
def street(S, root, out, cap, near, W=1280, H=720, spp=16, div=3, strength=1., plain=0.):
    """even() for a flight over a street: its ground is the open ground only (see _open), and where hardly any light falls without the sleigh there is no shadow either (a factor of 0 there turned tree trunks black).
    strength 0: no shadow (high above the lamps none is seen). plain: share of the picture of layers(), for the passage from and to the frames that only have that one."""
    import bpy, OpenEXR; old = rim(read(out + '_shadow.exr')['Combined']) if plain > 0 and os.path.exists(out + '_shadow.exr') else None; side = 0.; f = a = None
    if strength > 0:
        hero = hero_objects(); patch = [o for o in bpy.data.objects if o.name.startswith('patch')]; cap = _open(load(cap), near); up = float(root.matrix_world.translation.z - near(root.matrix_world.translation.y, root.matrix_world.translation.x)[0]); side = 9 + 2 * min(max(up, 0), 9)
        keep = [(o, o.hide_render) for o in hero + patch]; cams = [(o, o.visible_camera) for o in hero]; mb, ex = S.cycles.max_bounces, S.cycles.film_exposure; o = _wide(cap, root, side, near); S.collection.objects.link(o); pic = []; shell = [(q, q.data) for q in bpy.data.objects if q.name.startswith('relief')]
        try:
            for q in patch: q.hide_render = True
            for q, m in shell: q.data = _bared(q, root, side, near)
            for q in hero: q.visible_camera = False
            S.cycles.max_bounces = 1; S.cycles.film_exposure = 1.; bd = border(S, root, .01, ((-side, side), (WY[0] - 3, WY[1] + 6), (-up - 3, -up + 3))) or (0, 1, 0, 1)
            for bare in (False, True):
                if bare:
                    for q in hero: q.hide_render = True
                _go(S, out + '_even.exr', W // div, H // div, spp, 0., bd); pic.append(read(out + '_even.exr'))
        finally:
            me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
            for q, m in shell:
                if q.data != m: x = q.data; q.data = m; bpy.data.meshes.remove(x)
            for q, v in keep: q.hide_render = v
            for q, v in cams: q.visible_camera = v
            S.cycles.max_bounces, S.cycles.film_exposure = mb, ex
        if os.path.exists(out + '_even.exr'): os.remove(out + '_even.exr')
        s, b = (np.nan_to_num(v['Combined']).astype('f4') for v in pic); a = b[..., 3:4].clip(0, 1); l = b[..., :3].mean(-1, keepdims=True) / np.maximum(a, 1e-3); m = float(np.median(l[a > .9])) if (a > .9).any() else 1.; k = ((l / max(m, 1e-6) - .03) / .09).clip(0, 1); k = k * k * (3 - 2 * k)
        f = 1 + ((s[..., :3] / np.maximum(b[..., :3], 1e-4)).clip(0, 2) - 1) * strength * k; f = np.where(a > .02, f, 1.); depth = pic[0]['Depth']
    if old is not None:      # the usual picture without glare; what of it does not lie on the ground (crowns, cars) is out before it has half its weight
        o = (old[..., :3] + 1 - old[..., 3:4]).clip(0, 1.5); d = read(out + '_shadow.exr')['Depth']; e = min(max(2 * plain - 1, 0), 1); e = e * e * (3 - 2 * e)
        if f is None: f, a, depth, on = np.ones_like(o), 0 * old[..., 3:4], np.full_like(d, 1e10), np.zeros(d.shape, bool)
        else: on = (abs(d - depth) < .15 + .03 * depth) & (a[..., 0] > .5)
        f = 1 + (f - 1) * a * (1 - plain) + (o - 1) * plain * np.where(on, 1., e)[..., None]; depth = np.where(on | (old[..., 3] < .02) | (e <= 0), depth, d); a = np.maximum(a, old[..., 3:4]); f = f - 1 + a      # as composite() reads it: colour + 1 - coverage
    elif f is not None: f = f * a
    if f is None: os.path.exists(out + '_shadow.exr') and os.remove(out + '_shadow.exr'); return side
    OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION, 'type': OpenEXR.scanlineimage}, {'Combined.' + c: np.ascontiguousarray(v).astype('f2') for c, v in zip('RGBA', [*np.moveaxis(f, -1, 0), a[..., 0]])} | {'Depth.V': np.ascontiguousarray(depth).astype('f4')}).write(out + '_shadow.exr'); return round(side, 1)
class _Side(float):
    """A share for attach() that says itself which capture the shell of the surroundings comes from (there the question is `mix < .5`)"""
    def __new__(c, v, first): o = float.__new__(c, v); o.first = first; return o
    def __lt__(s, x): return s.first if x == .5 else float.__lt__(s, x)
def crossfade(S, root, out, a, b, mix, w, W, H, spp, vectors=False, bare=False):
    """After layers(): the same picture of the sleigh once more with the shell of the other capture, and w of it mixed in. Colours and lamps of two captures go over into each other by themselves, but the shell
    of facets is that of the nearer one: where it changes, reflections in the lacquer jumped in one frame. Coverage, distances, movement and the shadow stay those of the first picture.
    Cycles carries something over from the picture before: a sleigh right after a sleigh gets other edges than one after a shadow picture (a sixth of all edge pixels, seen in the frame that follows). So a tiny shadow
    picture of the usual kind ends this, where the frame has a shadow picture. bare: that of even() and street(), which is without the sleigh."""
    import OpenEXR; attach(S, a, b, _Side(mix, mix >= .5)); layers(S, root, out + '_other', W, H, spp, ground=False, vectors=vectors); F, G = (OpenEXR.File(out + e) for e in ('_hero.exr', '_other_hero.exr')); n = 0
    for p, q in zip(F.parts, G.parts):
        for k, v in p.channels.items():
            if 'Combined' in p.header.get('name', '') + '.' + k and k.split('.')[-1] in ('R', 'G', 'B', 'RGB', 'RGBA', 'Combined'):
                u = q.channels[k].pixels; x = v.pixels.astype('f4'); y = x + (u.astype('f4') - x) * w
                if y.ndim == 3 and y.shape[2] == 4: y[..., 3] = x[..., 3]
                v.pixels = y.astype(v.pixels.dtype); n += 1
    assert n, 'no colour in the picture of the sleigh'; F.write(out + '_mixed.exr'); os.replace(out + '_mixed.exr', out + '_hero.exr'); os.remove(out + '_other_hero.exr')
    if not os.path.exists(out + '_shadow.exr'): return      # a frame without a shadow picture: there the next sleigh follows a sleigh anyway, and the tiny picture would change its edges
    hero = hero_objects(); keep = [(q, q.hide_render, q.visible_camera) for q in hero]; mb = S.cycles.max_bounces; S.cycles.max_bounces = 1
    for q in hero: q.hide_render = bare or q.hide_render; q.visible_camera = False
    _go(S, out + '_rest.exr', 64, 36, spp, 0., (0, 1, 0, 1)); os.remove(out + '_rest.exr'); S.cycles.max_bounces = mb
    for q, v, c in keep: q.hide_render, q.visible_camera = v, c
def sound(S, root, out, path, near, *a, how=None, **k):
    """even() (or how=street) on a capture whose gaps are filled beforehand. _wide() mixes heights with a filler of -1e6 at the border of what the capture saw; in about every twelfth frame a grid point got
    so small a share of it that it passed for a height, hundreds of metres too low, and its flanks drew thin outlines in the snow. Only for the frames where that happened: the others stay as they are"""
    from scipy.ndimage import distance_transform_edt as edt; c = load(path); old = c['Z']; T = c['T']; X, Y = np.meshgrid(c['xs'], c['ys']); t = near((X * T[1, 0] + Y * T[1, 1] + T[1, 3]).ravel(), (X * T[0, 0] + Y * T[0, 1] + T[0, 3]).ravel()).reshape(old.shape).astype('f4'); ok = np.isfinite(old)
    if not ok.any(): return (how or even)(S, root, out, path, near, *a, **k)
    d, i = edt(~ok, sampling=GS, return_indices=True); e = np.where(ok, old - t, 0)
    try: c['Z'] = np.where(ok, old, t + e[tuple(i)] * np.exp(-d / 2)).astype('f4'); return (how or even)(S, root, out, path, near, *a, **k)
    finally: c['Z'] = old
def _true(S, side):
    """Swaps the shell that attach() has made from capture `side` for one without invented snow, and gives back what undoes it. A capture sees the ground only down to 10.3 m under the sleigh; _filled() gives the rest of the
    patch the nearest height it has. High above a steep slope that is a level sheet of snow in the air, over half of the patch, and the climbing sleigh passes through its height a few frames after the change to that
    capture: the red back mirrored the lit slope below, then within five frames the sheet. Here the patch ends where the ground was seen (holes up to a metre stay filled), and the panorama's own slope shows behind it."""
    import bpy; from scipy.ndimage import distance_transform_edt as edt; cap = load(side); ok = np.isfinite(cap['Z']); Z = _filled(cap)
    if Z is None or ok.all(): return None
    c = dict(cap, Z=np.where(edt(~ok) * GS < 1, Z, -1e6).astype('f4')); old = [(o, o.data) for o in bpy.data.objects if o.name.startswith(('relief', 'patch'))]
    for o, m in old:
        if o.name.startswith('relief'): q = _relief(c, 'relief')
        else:
            g = _ground(c, 'patch'); v = np.empty(3 * len(g.vertices), 'f4'); g.vertices.foreach_get('co', v); v = v.reshape(-1, 3); f = np.empty(4 * len(g.polygons), 'i4'); g.polygons.foreach_get('vertices', f); f = f.reshape(-1, 4); f = f[(v[f, 2] > -1e5).all(1)]; u, i = np.unique(f, return_inverse=True); q = bpy.data.meshes.new('patch'); q.from_pydata(v[u].tolist(), [], i.reshape(-1, 4).tolist()); q.shade_smooth()
            for n in ('alb', 'inv'): x = np.empty(4 * len(v), 'f4'); g.color_attributes[n].data.foreach_get('color', x); q.color_attributes.new(n, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', x.reshape(-1, 4)[u].ravel())
            bpy.data.meshes.remove(g)
        [q.materials.append(k) for k in m.materials]; o.data = q
    def undo():
        for o, m in old: q = o.data; o.data = m; bpy.data.meshes.remove(q)
    return undo
def true_ground(S, root, out, side, W, H, spp, vectors=False):
    """The sleigh among surroundings without invented snow (see _true), as out_true_hero.exr, or nothing where the capture saw all of the ground or too little for a patch. Call it after attach() and BEFORE layers(), and put
    the file in place of out_hero.exr at the end: so it follows a shadow picture as every sleigh does (Cycles carries something over from the picture before), and all that comes after is made with the usual shell,
    which is back in its place: shadow, coverage, distances and movement stay as they are. Returns whether there is such a picture."""
    undo = _true(S, side)
    if not undo: return False
    try: layers(S, root, out + '_true', W, H, spp, ground=False, vectors=vectors)
    finally: undo()
    return True
def keyed(S, pose, t, step=1 / 24):
    """Poses the scene at t with keys one frame before and after, so that Cycles knows how everything moves. pose(t) sets the scene.
    The keys sit on frames 1, 2 and 3 whatever t is; the scene is left on frame 2."""
    import bpy; obs = [o for o in [S.camera, bpy.data.objects['ROOT']] + [o for o in bpy.data.objects if 'ph' in o]]
    for o in obs:   # a pose set by hand must not be fought by last frame's keys
        if o.animation_data: o.animation_data.action = None
    for k in (-1, 1, 0):
        pose(t + k * step)
        for o in obs:
            q = 'rotation_quaternion' if o.rotation_mode == 'QUATERNION' else 'rotation_euler'; o.keyframe_insert('location', frame=2 + k); o.keyframe_insert(q, frame=2 + k)
            if o.type == 'ARMATURE': [b.keyframe_insert('rotation_quaternion', frame=2 + k) for b in o.pose.bones if b.rotation_mode == 'QUATERNION']
    S.frame_set(2); [bpy.data.actions.remove(a) for a in list(bpy.data.actions) if not a.users]
# ---------- putting the picture together ----------
_so = None
def _c():
    """herolayer.c, compiled once into build/."""
    global _so
    if _so is None:
        import ctypes, subprocess, hashlib; d = os.path.dirname(os.path.abspath(__file__)); src = d + '/herolayer.c'; b = os.path.join(d, '..', 'build'); so = f"{b}/herolayer_{hashlib.md5(open(src, 'rb').read()).hexdigest()[:8]}.so"
        if not os.path.exists(so): t = f'{so}.{os.getpid()}'; subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', '-o', t, src, '-lm'], check=True); os.replace(t, so)
        _so = ctypes.CDLL(os.path.abspath(so))
    return _so
def _p(x):
    import ctypes; return None if x is None else x.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
_f = lambda x: None if x is None else np.ascontiguousarray(x, dtype='f4')
def blur(rgba, vec, shutter=.5, taps=17):
    """Motion blur after the fact for the premultiplied sleigh layer. vec: the Vector pass, pixels to the previous and the next frame."""
    q = _f(rgba); v = _f(.5 * (vec[..., 2:4] + vec[..., :2]) * shutter * np.array([1, -1])); o = np.empty_like(q); _c().hl_blur(*q.shape[:2], _p(q), _p(v), _p(o), taps); return o
def edges(q, spp=16, s=.5):
    """Calms the dotted edge of antlers and fur: the denoiser smooths the colour but not the coverage, so coverage is moved towards what the smooth colour implies, by at most half its own sampling error."""
    from scipy.ndimage import gaussian_filter as G
    a = q[..., 3:4].clip(0, 1); g = lambda x: np.stack([G(x[..., i], s) for i in range(x.shape[-1])], -1); C = g(q[..., :3]) / np.maximum(g(a), 1e-3)
    w = .5 * np.sqrt(a * (1 - a) / spp); A = ((q[..., :3] * C).sum(-1, keepdims=True) / np.maximum((C * C).sum(-1, keepdims=True), 1e-6)).clip(0, 1); return np.concatenate([q[..., :3], np.clip(A, a - w, a + w)], -1).astype('f4')
def rim(q, s=1.2):
    """Where the snow patch fades out its colour has been denoised and its coverage has not, so the two disagree and specks and a thin line show. Both are softened alike there."""
    from scipy.ndimage import gaussian_filter as G
    q = np.concatenate([q[..., :3], q[..., 3:4].clip(0, 1)], -1).astype('f4'); b = np.stack([G(q[..., i], s) for i in range(4)], -1); w = ((.995 - b[..., 3:4]) / .02).clip(0, 1); return q + (b - q) * w
_rim = rim
def unlined(c, t=.012):
    """Cleans thin outlines (single pictures, up to 30 %) out of the shadow pictures of even(). Only for a team high above the snow: there every true shadow is soft, near the ground those of hooves and runners are sharp"""
    from scipy.ndimage import median_filter, binary_dilation; r = c.copy()
    for k in range(3): d = c[..., 3] - c[..., k]; q = median_filter(d, 11, mode='nearest'); r[..., k] = np.where(binary_dilation(abs(d - q) > t, iterations=3), c[..., 3] - q, c[..., k])
    return r
def calm(on):
    """From here on lay() cleans the shadow pictures with unlined(), or no longer does"""
    global rim; rim = (lambda q, s=1.2: _rim(unlined(q), s)) if on else _rim
def composite(plate, hero, shadow=None, plate_depth=None):
    """plate: linear RGB of the still town, plate_depth its distances. hero: passes of _hero.exr. shadow: passes of _shadow.exr (factor for the light on the snow), any size. Returns linear RGB."""
    H, W = plate.shape[:2]; p, q, d, e = _f(plate[..., :3]), _f(hero['Combined']), _f(plate_depth), _f(hero.get('Depth')); o = np.empty_like(p); r = None if shadow is None else _f(np.concatenate([shadow['Combined'][..., :3] + 1 - shadow['Combined'][..., 3:4].clip(0, 1), np.minimum(shadow['Depth'], 1e4)[..., None]], -1)); h, w = r.shape[:2] if r is not None else (0, 0)
    _c().hl_comp(H, W, _p(p), _p(d), _p(q), _p(e), h, w, _p(r), _p(o)); return o
def lay(plate, plate_depth, base, shutter=.5):
    """plate and its distances + base_hero.exr and base_shadow.exr -> finished linear RGB and distances (for haze and falling snow)."""
    h = read(base + '_hero.exr'); g = read(base + '_shadow.exr') if os.path.exists(base + '_shadow.exr') else None
    h['Combined'] = edges(h['Combined'])
    if g: g['Combined'] = rim(g['Combined'])
    if 'Vector' in h: h['Combined'] = blur(h['Combined'], h['Vector'], shutter)
    d = np.minimum(plate_depth, 1e10); return composite(plate, h, g, d), np.where(h['Combined'][..., 3] > .5, np.minimum(d, h['Depth']), d)
def sideways(S, root, deg=25):
    """True when the camera looks at the team enough from the side for the moving legs to need blur; from behind they hardly move in the picture."""
    from mathutils import Vector; f = S.camera.matrix_world.to_3x3() @ Vector((0, 0, -1)); h = root.matrix_world.to_3x3() @ Vector((0, 1, 0)); return abs(f.normalized().dot(h.normalized())) < math.cos(math.radians(deg))
if __name__ == '__main__':
    import fcntl; lk = open('/tmp/blender-render.lock', 'w'); fcntl.flock(lk, fcntl.LOCK_EX); import bpy; a = sys.argv[1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[1])); S = bpy.context.scene; T0 = time.time()
    if a[0] == 'strip': strip(S, a[2])
    else:
        import film, journey as J; root = bpy.data.objects['ROOT']; root.rotation_mode = 'QUATERNION'   # film.pose turns the sleigh by quaternion
        if a[0] == 'capture':
            for f in map(int, a[3].split(',')): film.pose(S, f / J.FPS); bpy.context.view_layer.update(); t = time.time(); print('CAPTURE', f, capture(S, root, f'{a[2]}/cap{f:05d}', 768, 24), round(time.time() - t, 1), 's', flush=True)
        elif a[0] == 'bake':
            import glob; [print('BAKE', p, bake(p[:-4]), flush=True) for p in sorted(glob.glob(a[2] + '/cap*.npz')) if 'E0' not in np.load(p).files]
        else:
            import glob; caps = sorted(int(os.path.basename(p)[3:8]) for p in glob.glob(a[2] + '/cap*.npz')); W, H, n = [int(x) for x in a[5:8]] or (1280, 720, 16); setup(S)
            for f in map(int, a[4].split(',')):
                t = time.time(); [o.animation_data_clear() for o in bpy.data.objects if o.animation_data and (o is S.camera or o is root or 'ph' in o)]; film.pose(S, f / J.FPS); bpy.context.view_layer.update(); v = sideways(S, root); i = max([k for k, c in enumerate(caps) if c <= f] or [0]); j = min(i + 1, len(caps) - 1); w = 0. if i == j else float(np.clip((f - caps[i]) / (caps[j] - caps[i]), 0, 1)); v and keyed(S, lambda q: film.pose(S, q), f / J.FPS); g = attach(S, f'{a[2]}/cap{caps[i]:05d}', f'{a[2]}/cap{caps[j]:05d}', w); layers(S, root, f'{a[3]}/f{f:05d}', W, H, n, ground=g, vectors=v); print('LAYERS', f, round(time.time() - t, 1), 's', flush=True)
