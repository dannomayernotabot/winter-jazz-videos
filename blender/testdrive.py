"""Test driver: rides Santa's whole route through the 3D scene without rendering and reports problems.
testdrive.py street [step=.25]            the streetscape only (cars, lamps, trees, signals), built here in a few seconds
testdrive.py scene.blend [step] [t0 t1]   a scene made by film.py build
Checks: rig or camera touching something, the line of sight from camera to sleigh blocked, runners and hooves off the road.
Prints one line per problem (merged over time) and a SUMMARY line; exit code 1 when there are problems."""
import sys, os, math, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy, journey as J; from mathutils import Matrix, Vector; from mathutils.bvhtree import BVHTree
HW, BACK, FRONT, LOW, HIGH = 1.05, -1.5, 11.4, .28, 2.55      # the rig: half width, rear, lead reindeer's nose, above wheel-rut clods, antlers and Santa's hat
ROLL = max(w[1] for w in J.W if w[2] == 0)                    # the last point where the route itself is still on the road
NEAR, SKIP = .45, ('hero',)                                   # smallest camera distance; collections that belong to the rig itself
def matrix(t):
    p, yaw, pitch, roll, _, air = J.sleigh(t); return Matrix.Translation(Vector(p) + Vector((0, 0, .015))) @ (Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(pitch, 4, 'X') @ Matrix.Rotation(roll, 4, 'Y')), air
def rigmesh():
    """The rig's volume as closed box plus inner walls, so that a thin post standing inside is found too."""
    V, F = [], []
    def quad(*q): F.append(tuple(range(len(V), len(V) + 4))); V.extend(map(Vector, q))
    for y in np.arange(BACK, FRONT + .01, .43): quad((-HW, y, LOW), (HW, y, LOW), (HW, y, HIGH), (-HW, y, HIGH))
    for x in np.linspace(-HW, HW, 6): quad((x, BACK, LOW), (x, FRONT, LOW), (x, FRONT, HIGH), (x, BACK, HIGH))
    for z in np.linspace(LOW, HIGH, 5): quad((-HW, BACK, z), (HW, BACK, z), (HW, FRONT, z), (-HW, FRONT, z))
    return V, F
def world(path, reach=8.):
    """Triangles of every visible object and instance within reach of the path."""
    from scipy.spatial import cKDTree
    tree = cKDTree(path); dg = bpy.context.evaluated_depsgraph_get(); skip = {o.name for c in SKIP if c in bpy.data.collections for o in bpy.data.collections[c].all_objects}; V, T, own, names, cache, base = [], [], [], [], {}, 0
    for i in dg.object_instances:
        o = i.object
        if o.type not in ('MESH', 'CURVE', 'FONT', 'SURFACE') or o.name in skip or (i.parent and i.parent.name in skip): continue
        M = np.array(i.matrix_world); bb = np.array([c[:] for c in o.bound_box]) @ M[:3, :3].T + M[:3, 3]; lo, hi = bb.min(0), bb.max(0); q = np.clip(path, lo, hi)
        if (np.linalg.norm(q - path, axis=1).min() if np.prod(hi - lo) > 1e3 or np.ptp(bb, 0).max() > 12 else tree.query((lo + hi) / 2)[0] - np.linalg.norm(hi - lo) / 2) > reach: continue
        k = o.data.name_full + o.name_full
        if k not in cache:
            try: me = o.to_mesh()
            except RuntimeError: continue
            if me is None: continue
            me.calc_loop_triangles(); a = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', a); b = np.empty(len(me.loop_triangles) * 3, 'i'); me.loop_triangles.foreach_get('vertices', b); cache[k] = a.reshape(-1, 3).copy(), b.reshape(-1, 3).copy(); o.to_mesh_clear()
        a, b = cache[k]
        if not len(b): continue
        a = a @ M[:3, :3].T + M[:3, 3]; c = a[b]; keep = tree.query(c.mean(1), distance_upper_bound=reach)[0] < reach; big = np.ptp(c, 1).max(1) > reach / 2; b = b[keep | big]
        if not len(b): continue
        u, inv = np.unique(b, return_inverse=True); V.append(a[u]); T.append(inv.reshape(-1, 3) + base); base += len(u); own.append(np.full(len(b), len(names))); names.append((o.name, tuple(np.round((lo + hi) / 2, 1))))
    if not V: V, T, own, names = [np.zeros((3, 3))-1e4], [np.array([[0, 1, 2]])], [np.zeros(1, int)], [('nothing', (0, 0, 0))]
    return np.concatenate(V), np.concatenate(T), np.concatenate(own), names
def drive(step=.25, t0=0., t1=None, chunk=6.):
    """In short stretches, because a whole block of real shops is tens of millions of triangles."""
    P = {}; t1 = min(t1 or J.LOOP[0] + 1, J.LOOP[0] + 1); n = 0; tri = 0
    for a in np.arange(t0, t1, chunk): k = stretch(P, np.arange(a, min(a + chunk + step, t1), step)); n += k[0]; tri = max(tri, k[1])
    for (k, w), L in sorted(P.items(), key=lambda q: (q[0][0], q[1][0][0])): v = [x[1] for x in L]; print(f'{k:22s} {w:60s} t={L[0][0]:.2f}..{L[-1][0]:.2f} ({len(L)} checks)' + (f' value {min(v)}..{max(v)}' if any(v) else ''))
    print('SUMMARY', n, 'positions, up to', tri, 'triangles at a time;', {k: len({w for q, w in P if q == k}) for k in sorted({q[0] for q in P})} or 'no problems', flush=True); return P
def stretch(P, ts):
    if not len(ts): return 0, 0
    C = [J.camera(t) for t in ts]; R = [matrix(t) for t in ts]; path = np.array([c[0] for c in C] + [M @ Vector((0, y, 1)) for M, _ in R for y in (-1, 4, 10)]); V, T, own, names = world(path)
    say = lambda k: f'{names[own[k]][0]} at s={names[own[k]][1][1]} d={names[own[k]][1][0]}'; bvh = BVHTree.FromPolygons(V.tolist(), T.tolist())
    def bad(kind, what, t, v): P.setdefault((kind, what), []).append((t, v))
    rv, rf = rigmesh(); last = None
    for t, c, (M, air) in zip(ts, C, R):
        hit = {k for _, k in BVHTree.FromPolygons([M @ v for v in rv], rf).overlap(bvh)}
        for w in {say(k) for k in hit}: bad('RIG HITS', w, t, 0)
        cam = Vector(c[0]); n = bvh.find_nearest(cam, NEAR)
        if n[0]: bad('CAMERA TOUCHES', say(n[2]), t, round(n[3], 2))
        if last:
            d = cam - last; h = bvh.ray_cast(last, d.normalized(), d.length)
            if h[0]: bad('CAMERA PASSES THROUGH', say(h[2]), t, 0)
        last = cam; block = []
        for q in ((0, -.3, 1.9), (0, -1., 1.1), (-.7, 0, .9), (.7, 0, .9), (0, 5, 1.3), (0, 10, 1.4)):
            d = M @ Vector(q) - cam; h = bvh.ray_cast(cam, d.normalized(), d.length - .05)
            if h[0]: block.append(say(h[2]))
        for w in set(block):
            if len(block) >= 2: bad('VIEW BLOCKED BY', w, t, len(block))
        if M.translation.y < ROLL and abs(M.translation.x) < 14:                                          # on the road: every part of the rigid rig should follow the street
            for y, who in ((-.8, 'runners'), (1., 'runners'), (2.75, 'rear reindeer'), (10.1, 'lead reindeer')):
                p = M @ Vector((0, y, 0)); e = p.z - float(J.Z(p.y))
                if abs(e) > .07: bad('OFF THE ROAD', who, t, round(e, 2))
        if J.A_[-1] - J.at(t)[1] < 14:                       # landed on the ridge: compare with the real snow under each part
            for y, who in ((-.8, 'runners'), (1., 'runners'), (2.75, 'rear reindeer'), (10.1, 'lead reindeer')):
                for x in (-.5, .5):
                    p = M @ Vector((x, y, 0)); h = bvh.ray_cast(p + Vector((0, 0, .27)), Vector((0, 0, -1)), 6)
                    if h[0] is None or abs(p.z - h[0].z) > .12: bad('LANDING NOT ON SNOW', who, t, -9 if h[0] is None else round(p.z - h[0].z, 2))
    return len(ts), len(T)
if __name__ == '__main__':
    import fcntl; L = open('/tmp/blender-render.lock', 'w'); fcntl.flock(L, fcntl.LOCK_EX)      # one big scene in memory at a time
    a = sys.argv[1:]; T0 = time.time(); n = [float(x.split('=')[-1]) for x in a[1:]]
    if a[0] == 'street':
        bpy.ops.wm.read_factory_settings(use_empty=True); from blocks import streetscape; c = bpy.data.collections.new('streetscape'); bpy.context.scene.collection.children.link(c); streetscape.dress(c, 372, 940, J.Z); bpy.context.view_layer.update()
    else: bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0]))
    P = drive(n[0] if n else .25, *n[1:3]); print('took', round(time.time() - T0), 's'); sys.exit(bool(P))
