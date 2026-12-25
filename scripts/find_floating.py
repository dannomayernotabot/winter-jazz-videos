"""Looks for things that hang in the air, or stand sunk in the street, near the ride along Lincoln. No rendering.
    find_floating.py [s0 s1 [reach]]       metres along the street (default 420 880), distance from its middle (default 42)
Every loose part of every mesh is moved by GAP in the six directions; parts that then touch belong together. What is not connected, over any number
of steps, with a house or the ground is reported: size, place, material. Fairy lights, icicles and foliage are left out, they hang by design."""
import sys, os, time; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../blender')
import bpy, importlib, numpy as np, film, facade, street, journey as J; from mathutils import Vector; from mathutils.bvhtree import BVHTree
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
GAP, STEP = .022, 10.; SKIP = ('bulbs', 'ice', 'merged_', 'fir_', 'smoke', 'rt_steam', 'l.', 'snowslab')
def town():
    from blocks import streetscape, rooftops
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; C = {}
    for n in ('town', 'rooftops', 'streetscape'): C[n] = bpy.data.collections.new(n); S.collection.children.link(C[n])
    base = []; facade.F.lod = 0
    for b in film.BLOCKS:
        for k, f in importlib.import_module('blocks.' + b).BUILDINGS.items():
            z = float(J.Z(film.FRONT[k])) + .15; old = set(C['town'].objects); f(C['town'], z); base += [(o, z) for o in set(C['town'].objects) - old]
            for o in set(C['town'].objects) - old: o['house'] = k
    film.rooted(base); rooftops.build(C['rooftops']); streetscape.ground(C['streetscape'], 330, 1000, .3, J.Z, J.trail); streetscape.dress(C['streetscape'], 372, 940, J.Z); bpy.context.view_layer.update()
def load(s0, s1, reach):
    """All triangles in reach: vertices, triangles, loose part of each, name of each part."""
    V, T, P, names, n, m = [], [], [], [], 0, 0; dg = bpy.context.evaluated_depsgraph_get(); cache = {}
    for i in dg.object_instances:
        o = i.object.original if not i.is_instance else i.object
        if o.type not in ('MESH', 'FONT') or o.name.startswith(SKIP) or o.data is None: continue
        M = np.array(i.matrix_world); b = np.array([c[:] for c in o.bound_box]) @ M[:3, :3].T + M[:3, 3]; lo, hi = b.min(0), b.max(0)
        if hi[1] < s0 or lo[1] > s1 or lo[0] > reach or hi[0] < -reach: continue
        k = o.data.name_full
        if k not in cache:
            me = o.data if o.type == 'MESH' else i.object.to_mesh()
            if not len(me.polygons): continue
            me.calc_loop_triangles(); v = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); t = np.empty(len(me.loop_triangles) * 3, 'i'); me.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3); mi = np.empty(len(t), 'i'); me.loop_triangles.foreach_get('material_index', mi)
            _, w = np.unique(np.round(v, 4), axis=0, return_inverse=True); w = w.ravel(); t = t[(w[t[:, 0]] != w[t[:, 1]]) & (w[t[:, 1]] != w[t[:, 2]])] if False else t; q = w[t]; c = connected_components(coo_matrix((np.ones(len(q) * 2), (np.r_[q[:, 0], q[:, 1]], np.r_[q[:, 1], q[:, 2]])), shape=(w.max() + 1,) * 2), False)[1][q[:, 0]]; _, c = np.unique(c, return_inverse=True); cache[k] = v.copy(), t.copy(), c.ravel(), mi, [x.name if x else '?' for x in me.materials] or ['?']
        v, t, c, mi, mats = cache[k]; v = v @ M[:3, :3].T + M[:3, 3]; x = v[t]; nc = c.max() + 1; lo = np.full((nc, 3), 1e9); hi = -lo; np.minimum.at(lo, c, x.min(1)); np.maximum.at(hi, c, x.max(1)); ok = (hi[:, 1] > s0) & (lo[:, 1] < s1) & (lo[:, 0] < reach) & (hi[:, 0] > -reach); keep = ok[c]
        if not keep.any(): continue
        u, inv = np.unique(t[keep], return_inverse=True); V.append(v[u]); T.append(inv.reshape(-1, 3) + n); n += len(u); P.append(c[keep] + m); first = np.zeros(nc, int); first[c[::-1]] = mi[::-1]; names += [(o.get('house', ''), o.name, mats[min(first[j], len(mats) - 1)]) for j in range(nc)]; m += nc
    return np.concatenate(V), np.concatenate(T), np.concatenate(P), names
def scan(s0, s1, reach):
    V, T, P, names = load(s0 - 4, s1 + 4, reach); T_ = T.tolist(); A = BVHTree.FromPolygons(V.tolist(), T_); n = len(names); E = []
    for d in [(0, 0, 0)] + [tuple(GAP * s * (i == a) for i in range(3)) for a in range(3) for s in (1, -1)]:
        q = np.array(BVHTree.FromPolygons((V + d).tolist(), T_).overlap(A), int).reshape(-1, 2); q = P[q]; q = q[q[:, 0] != q[:, 1]]; E.append(np.unique(q[:, 0] * n + q[:, 1]))
    e = np.unique(np.concatenate(E)); g = connected_components(coo_matrix((np.ones(len(e)), (e // n, e % n)), shape=(n, n)), False)[1]
    x = V[T]; lo = np.full((n, 3), 1e9); hi = -lo; np.minimum.at(lo, P, x.min(1)); np.maximum.at(hi, P, x.max(1)); used = np.zeros(n, bool); used[P] = True; out = []; glo = np.full((g.max() + 1, 3), 1e9); ghi = -glo; np.minimum.at(glo, g[used], lo[used]); np.maximum.at(ghi, g[used], hi[used])
    for k in np.unique(g[used]):
        a, b = glo[k], ghi[k]; c = (a + b) / 2
        if (b - a).max() > 7.5 or not s0 <= c[1] < s1 or abs(c[0]) > reach: continue                  # houses and ground are longer than that
        m = [j for j in np.flatnonzero((g == k) & used)]; mine = set(m); best = 99.
        for px in (a[0] * .8 + b[0] * .2, c[0], a[0] * .2 + b[0] * .8):
            for py in (a[1] * .8 + b[1] * .2, c[1], a[1] * .2 + b[1] * .8):
                h = A.ray_cast(Vector((px, py, a[2] - .001)), Vector((0, 0, -1)), 30)
                if h[0] is not None and P[h[2]] not in mine: best = min(best, h[3])
        out.append((best, c, b - a, len(m), names[max(m, key=lambda j: np.prod(hi[j] - lo[j] + .01))]))
    return out, len(T), n
if __name__ == '__main__':
    L = film.lock(); a = [float(x) for x in sys.argv[1:4]]; s0, s1 = a[:2] or (420., 880.); reach = a[2] if len(a) > 2 else 42.; T0 = time.time(); town(); print('built', round(time.time() - T0), 's', film.mem(), 'GB', flush=True); N = 0
    for s in np.arange(s0, s1, STEP):
        out, nt, n = scan(s, min(s + STEP, s1), reach); N += len(out); print(f'-- s {s:.0f}: {nt} triangles, {n} parts, {len(out)} hang free', round(time.time() - T0), 's', flush=True)
        for best, c, d, k, nm in sorted(out, key=lambda q: -np.prod(q[2] + .01)): print(f'FREE gap {best:6.2f} at d {c[0]:6.1f} s {c[1]:6.1f} z {c[2] - J.Z(c[1]):5.2f} size {d[0]:.2f} {d[1]:.2f} {d[2]:.2f} parts {k}', *nm)
    print('SUMMARY', N, 'free')
