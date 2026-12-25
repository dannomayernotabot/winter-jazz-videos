"""The running chairlift as a layer of its own, laid over the still town like the sleigh (herolayer.py).
The town's pictures hold ropes, towers and stations; its collection 'lift_chairs' is hidden from renders. This file draws only the chairs.
liftlayer.py build lift.blend                                  the small scene: the hill, its trees, floods and lift; once for the whole film
liftlayer.py strip town.blend lift.blend                       the same out of a finished town scene
liftlayer.py seen out.npz frames loop                          in which frames there are chairs (make_film.py asks this in a process of its own, so that it stays small)
liftlayer.py render lift.blend outdir f0[-f1[:step]][,...] [W H spp]     outdir/f<frame>_lift.exr for film frames
In a program: prepare(S); layer(S, t, path) for each picture; then rgb, depth = lay(rgb, depth, path) BEFORE the sleigh is laid over, so that the reindeer hide chairs behind them.
Everything on the hill that can stand in front of a chair (snow, trees, towers, ropes, masts, buildings) is in the small scene as a cut-out: it removes its exact share of
every pixel, so thin masts have soft edges. What only the town's picture knows is compared by distance. A layer at film second t also serves t + 60 when the camera rests."""
import sys, os, time, math, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
REACH = 90.      # floods farther than this from the rope do nothing for the chairs
def build():
    """The same small scene without a town scene: the hill, its trees, floods and lift as film.build makes them, cleared for the valley like there. It depends on nothing in the town."""
    import bpy, terrain, film; from blocks import valley; bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; te = bpy.data.collections.new('terrain'); S.collection.children.link(te)
    for f in ('hill', 'forest', 'lights', 'jumps'):
        if hasattr(terrain, f): getattr(terrain, f)(te)
    valley.carve(te); film.sky(S); c = bpy.data.cameras.new('c'); c.clip_end = 30000; S.camera = bpy.data.objects.new('c', c); S.collection.objects.link(S.camera); trim(S); return S
def strip(S, path):
    """Removes everything the chairs do not need and saves the rest."""
    import bpy; n = trim(S); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path), compress=False, copy=True); return n
def trim(S):
    import bpy, terrain; bpy.context.view_layer.update(); from scipy.spatial import cKDTree; tree = cKDTree(terrain.lift_rope()['P'][:, :2])
    ch = set(bpy.data.collections['lift_chairs'].objects); te = set(bpy.data.collections['terrain'].all_objects); keep = ch | {S.camera}
    for o in te:
        if o.type == 'LIGHT':
            if tree.query(np.array(o.matrix_world.translation)[:2])[0] < REACH: keep.add(o)
        elif o.name.startswith(('hill', 'jumps', 'masts')) or forest(o): keep.add(o)
    need = set(keep); todo = list(keep)      # what the forest plants, wherever it is stored
    while todo:
        o = todo.pop(); more = [o.parent] if o.parent else []
        for m in getattr(o, 'modifiers', []):
            if m.type == 'NODES' and m.node_group:
                for n in m.node_group.nodes:
                    for i in n.inputs:
                        v = getattr(i, 'default_value', None)
                        if isinstance(v, bpy.types.Object): more.append(v)
                        elif isinstance(v, bpy.types.Collection): more += list(v.all_objects)
        if o.type == 'EMPTY' and o.instance_collection: more += list(o.instance_collection.all_objects)
        for p in getattr(o, 'particle_systems', []): s = p.settings; more += ([s.instance_object] if s.instance_object else []) + (list(s.instance_collection.all_objects) if s.instance_collection else [])
        more = [q for q in more if q not in need]; need |= set(more); todo += more
    bpy.data.batch_remove([o for o in bpy.data.objects if o not in need]); bpy.data.orphans_purge(do_recursive=True); return len(need)
def forest(o): return o.name.startswith(('fir', 'asp', 'cot', 'rfir')) and any(m.type == 'NODES' for m in o.modifiers)
def prepare(S, spp=16):
    """Render settings and cut-outs. Once after loading."""
    import bpy, herolayer; herolayer.setup(S, None); C = bpy.data.collections['lift_chairs']; C.hide_render = False
    for o in bpy.data.objects:
        if o.type == 'MESH' and 'chair' not in o: o.is_holdout = True
    v = S.view_layers[0]; v.use_pass_z = v.use_pass_vector = True; S.cycles.samples = spp; S.cycles.use_adaptive_sampling = False; S.cycles.max_bounces = 3; S.camera.data.dof.use_dof = False
def boxes(t, W, H, pad=3):
    """Pixels each chair can touch: rows of x0, x1, y0, y1, distance."""
    import journey as J, terrain; c, l, lens = J.camera(t); f = l - c; f = f / np.linalg.norm(f); r = np.cross(f, (0, 0, 1.)); r /= np.linalg.norm(r); u = np.cross(r, f); p = terrain.lift_places(t)[0]; F = lens / 36 * W; out = []
    for q in p:
        k = q + np.array([(a, b, e) for a in (-1.1, 1.1) for b in (-1.1, 1.1) for e in (-2.95, .2)]) - c; z = k @ f
        if z.min() < .5: continue
        x, y = W / 2 + F * (k @ r) / z, H / 2 - F * (k @ u) / z
        if x.max() > -pad and x.min() < W + pad and y.max() > -pad and y.min() < H + pad: out.append((x.min() - pad, x.max() + pad, y.min() - pad, y.max() + pad, float((q - c) @ f)))
    return np.array(out).reshape(-1, 5)
def seen(n, loop, fps=24, far=450.):
    """Chairs in the picture for each of the frames 0 to n - 1, and whether the lift stands as before after one resting loop of so many frames.
    A spell during which no chair comes nearer than far does not count: on the way through Old Town, 42 to 66 s, they are one or two pixels wide."""
    import terrain; B = [boxes(f / fps, 1280, 720) for f in range(n)]; k = np.array([len(b) for b in B]); e = np.flatnonzero(np.diff(np.r_[0, k > 0, 0]))
    for a, b in zip(e[::2], e[1::2]):
        if min(q[:, 4].min() for q in B[a:b]) > far: k[a:b] = 0
    p, q = (np.sort(np.round(terrain.lift_places(t / fps)[0], 2), 0) for t in (n - loop, n)); return k, bool(np.abs(p - q).max() < .05)
def pose(S, t, step=1 / 24):
    """Chairs and camera at t, with keys one picture before and after so that the Vector pass knows how everything moves."""
    import bpy, terrain, journey as J; from mathutils import Vector; o = S.camera; o.rotation_mode = 'QUATERNION'; obs = [o, *bpy.data.collections['lift_chairs'].objects]
    for a in obs:
        if a.animation_data: a.animation_data.action = None
    for k in (-1, 1, 0):
        c, l, f = J.camera(t + k * step); o.location = c; q = Vector(l - c).to_track_quat('-Z', 'Y'); q.make_compatible(o.rotation_quaternion); o.rotation_quaternion = q; o.data.lens = f; terrain.lift_pose(t + k * step)
        for a in obs: a.keyframe_insert('location', frame=2 + k); a.keyframe_insert('rotation_quaternion', frame=2 + k)
    S.frame_set(2); [bpy.data.actions.remove(a) for a in list(bpy.data.actions) if not a.users]
def shade(S, b, W, H, bd, cell=4, far=5.):
    """A black card right in front of the camera with openings where chairs are: rays into the forest anywhere else cost four fifths of the time and find nothing."""
    import bpy; F = S.camera.data.lens / 36 * W; x0, x1, y0, y1 = int(bd[0] // cell), int(-(-bd[1] // cell)), int(bd[2] // cell), int(-(-bd[3] // cell)); m = np.ones((y1 - y0, x1 - x0), bool); V = []
    for q in b: m[max(0, int(q[2] // cell) - y0):max(0, int(q[3] // cell) + 1 - y0), max(0, int(q[0] // cell) - x0):max(0, int(q[1] // cell) + 1 - x0)] = False
    for i, r in enumerate(m):
        e = np.flatnonzero(np.diff(np.r_[0, r.astype(int), 0]))
        for u, v in zip(e[::2], e[1::2]): V += [((c * cell - W / 2) / F * far, (H / 2 - k * cell) / F * far, -far) for c, k in ((x0 + u, y0 + i + 1), (x0 + v, y0 + i + 1), (x0 + v, y0 + i), (x0 + u, y0 + i))]
    o = bpy.data.objects.get('lift_card'); M = bpy.data.meshes.new('lift_card'); M.from_pydata(V, [], np.arange(len(V)).reshape(-1, 4).tolist())
    if o: old = o.data; o.data = M; bpy.data.meshes.remove(old)
    else: o = bpy.data.objects.new('lift_card', M); S.collection.objects.link(o); o.is_holdout = True; o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_volume_scatter = o.visible_shadow = False
    o.matrix_world = S.camera.matrix_world.copy()
def layer(S, t, path, W=1280, H=720, spp=16):
    """Renders the chairs at film second t into path + '_lift.exr' (colour, coverage, distance, motion). False, and no file, when none is in view."""
    import herolayer; b = boxes(t, W, H)
    if not len(b): return False
    pose(S, t); x0, x1, y0, y1 = max(0, b[:, 0].min()), min(W, b[:, 1].max()), max(0, b[:, 2].min()), min(H, b[:, 3].max()); os.environ.get('NOCARD') or shade(S, b, W, H, (x0, x1, y0, y1)); herolayer._go(S, path + '_lift.exr', W, H, spp, 0., (x0 / W, x1 / W, 1 - y1 / H, 1 - y0 / H)); return True
def lay(rgb, depth, path, shutter=.5):
    """The still town (linear RGB and distances) + path_lift.exr -> new linear RGB and distances. Without a layer file both come back unchanged."""
    import herolayer; from scipy.ndimage import minimum_filter, maximum_filter
    if not os.path.exists(path + '_lift.exr'): return rgb, depth
    h = herolayer.read(path + '_lift.exr'); q = np.nan_to_num(h['Combined'].astype('f4')); d = np.minimum(depth, 1e10); q = herolayer.blur(herolayer.edges(q), np.nan_to_num(h['Vector']), shutter); a = q[..., 3:4].clip(0, 1)
    z = minimum_filter(np.where((h['Combined'][..., 3] > .02) & (h['Depth'] > 0), h['Depth'], 1e10), 7); show = (maximum_filter(d, 3) > z * .97 - 1)[..., None]      # single wrong distances at edges do not count: the cut-outs have done those
    return rgb[..., :3] * (1 - a * show) + q[..., :3] * show, np.where((a * show)[..., 0] > .5, np.minimum(d, z), d)
def numbers(s):
    out = []
    for p in s.split(','): a, _, st = p.partition(':'); a, _, b = a.partition('-'); out += range(int(a), int(b or a) + 1, int(st or 1))
    return out
if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'seen': k, ok = seen(int(a[2]), int(a[3])); np.savez(a[1], k=k, ok=ok); sys.exit()
    import fcntl; lk = None if os.environ.get('HAVE_LOCK') else open('/tmp/blender-render.lock', 'w'); lk and fcntl.flock(lk, fcntl.LOCK_EX); import bpy, resource, journey as J
    if a[0] == 'build': S = build(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[1]), compress=False); print('BUILD', len(bpy.data.objects), 'objects, peak', round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20, 2), 'GB', flush=True); sys.exit()
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[1])); S = bpy.context.scene
    if a[0] == 'strip': print('STRIP', strip(S, a[2]), 'objects kept', flush=True)
    else:
        W, H, n = [int(x) for x in a[4:7]] or (1280, 720, 16); os.makedirs(a[2], exist_ok=True); prepare(S, n)
        for f in numbers(a[3]):
            p = f'{a[2]}/f{f:05d}'; t = time.time()
            if os.path.exists(p + '_lift.exr'): continue
            ok = layer(S, f / J.FPS, p + '.part', W, H, n); ok and os.replace(p + '.part_lift.exr', p + '_lift.exr'); print('LIFT', f, ok, round(time.time() - t, 1), 's peak', round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20, 2), 'GB', flush=True)
