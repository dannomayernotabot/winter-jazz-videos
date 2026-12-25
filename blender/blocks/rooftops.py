"""What lies on the flat roofs of Lincoln Avenue between 10th and 4th Street, and on the side walls that show above the neighbours. Seen from the air.
    rooftops.build(col, t0, t1)     after the buildings are finished; world: x = d, y = s, z = height, as everywhere
Needs no list of buildings: every flat roof of the town carries a plain snow slab; each is found, measured with rays (wall tops, taller neighbours, free wall) and
replaced by wind-shaped snow with the things that stand on such roofs. A building that changes takes its roof along.
Real: footprints, heights, walls. Invented: everything here. t0, t1 (film seconds) only choose how fine the snow is; without them all roofs are fine.
Nothing comes within CLEAR metres of the sleigh or the camera."""
import bpy, math, random, functools, numpy as np
from mathutils import Vector, Matrix
import journey as J
from kit import *
from facade import Mt
from street import icicles
from blocks.streetscape import Mk, shared, inst, bake, pn, dim
from blocks.b500 import Fr, room
PI = math.pi; once = functools.lru_cache(None); R = random.Random(11); WIND = np.array([.42, .9]) / math.hypot(.42, .9)      # as in valley.py: where the wind blows to
CLEAR = 1.7; CELL, LIFT = .5, .4                    # metres kept free around the ride; wall survey: step along and up
GALV, DARK, WHITE = (.42, .44, .46), (.05, .052, .058), (.62, .63, .62)

# ---- the ride: nothing may reach into it ----------------------------------------------------------------------------
@once
def ride():
    t = np.arange(J.TDOWN - 30, J.TLIFT + 40, .1); a = [J.sleigh(q) for q in t]; P = []
    for p, yaw, *_ in a: P += [(p[0] - math.sin(yaw) * k, p[1] + math.cos(yaw) * k, p[2] + .2) for k in (-1.5, 1.5, 4.5, 7.5, 11)]
    return np.array(P + [J.camera(q)[0] - (0, 0, .4) for q in t])
def free(x, y, top, r=.6): P = ride(); return not ((np.hypot(P[:, 0] - x, P[:, 1] - y) < r + 1.05 + CLEAR) & (P[:, 2] < top + CLEAR)).any()

# ---- materials ------------------------------------------------------------------------------------------------------
metal = lambda c=GALV: plain(c, .42, .75, bump=.003)
coat = lambda c: plain(c, .55, .1, bump=.003)
def membrane():
    """Roofing felt with wet patches; shows only where warm air has melted the snow."""
    def f(N): g = N.n('NewGeometry').outputs['Position']; w = N.step(N.noise(1.7, 3, .5, g), .42, .6); N.out(principled(N, Base_Color=N.mix(w, (.06, .06, .065, 1), (.022, .024, .03, 1)), Roughness=N.n('MapRange', i0=w, i1=0, i2=1, i3=.8, i4=.22).outputs[0], Normal=N.n('Bump', Strength=.4, Distance=.006, Height=N.noise(60, 3, .6, g)).outputs[0]))
    return mat('rt_membrane', f)
def worn(color, tex='painted_brick', keep=.62, seed=0):
    """Old wall paint, weathered down to the brick in patches: transparent where it is gone."""
    def f(N):
        g = N.n('NewGeometry').outputs['Position']; c, r, b = scan(N, tex, 1., .7, .006); k = N.n('MapRange', i0=N.n('RGBToBW', Color=c).outputs[0], i1=.1, i2=.7, i3=.5, i4=1.15).outputs[0]; q = N.n('VectorMath', {'operation': 'ADD'}, i0=g, i1=(seed * 7.3, seed * 3.1, 0)).outputs[0]
        a = N.m('ADD', N.m('MULTIPLY', N.noise(.55, 5, .62, q), .75), N.m('MULTIPLY', N.noise(9, 4, .6, q), .25)); a = N.m('MULTIPLY', N.step(a, .62 - keep * .38, .74 - keep * .38), .7)
        N.out(N.n('MixShader', i0=a, i1=N.n('BsdfTransparent'), i2=principled(N, Base_Color=N.mix(1., (*color, 1), N.n('CombineColor', i0=k, i1=k, i2=k).outputs[0], 'MULTIPLY'), Roughness=.8, Normal=b)))
    return mat(f'rt_worn{color}{tex}{keep}{seed}', f)
def steam():
    """Faint warm air over a flue: soft at every edge, no volume and no light of its own worth mentioning."""
    def f(N):
        s = N.n('SeparateXYZ', Vector=N.n('UVMap').outputs[0]); u, v = s.outputs[0], s.outputs[1]; g = N.n('NewGeometry').outputs['Position']; c = N.m('ABSOLUTE', N.m('SUBTRACT', N.m('MULTIPLY', u, 2), 1)); n = N.noise(1.5, 5, .6, g)
        a = N.m('MULTIPLY', N.m('MULTIPLY', N.step(N.m('ADD', c, N.m('MULTIPLY', N.m('SUBTRACT', n, .5), 1.3)), .9, .05), N.step(c, 1., .5)), N.m('MULTIPLY', N.step(v, 0, .05), N.step(v, 1., .15))); a = N.m('MULTIPLY', a, .30)
        N.out(N.n('MixShader', i0=a, i1=N.n('BsdfTransparent'), i2=N.n('AddShader', i0=N.n('Emission', Color=(.50, .56, .74, 1), Strength=.10), i1=N.n('BsdfTranslucent', Color=(.62, .65, .7, 1)))))
    return dim(mat('rt_steam', f))
warm = lambda s=1.1: dim(glow((1., .60, .28), s))

# ---- parts, each built once and then only repeated; foot at z = 0 on the roof, front to -y --------------------------------
def hood(b, x0, x1, y0, y1, z, h=.2):
    """Snow resting on a flat lid: rounded, a little higher on the lee side."""
    V, F = [], []; cut = lambda L: sorted({k / L for q in (0, .015, .05, .1, .16) if q < L / 2 for k in (q, L - q)} | {.3, .5, .7}); U, W = cut(x1 - x0), cut(y1 - y0); n, m = len(U) - 1, len(W) - 1      # fine steps on the rounded rim
    for j in range(m + 1):
        for i in range(n + 1):
            u, v = U[i], W[j]; e = min(u, 1 - u) * (x1 - x0), min(v, 1 - v) * (y1 - y0); r = min(1, min(e) / .16); V.append((x0 - .02 + u * (x1 - x0 + .04), y0 - .02 + v * (y1 - y0 + .04), z - .01 + h * math.sqrt(1 - (1 - r) ** 2) * (.8 + .3 * v + .12 * math.sin(7 * u + 3 * v))))
    b.mesh(V, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)], SNOW())
def pipe(b, x, y, z0, z1, r, m, n=10, r1=None):
    r1 = r if r1 is None else r1; V = [(x + math.cos(a * 2 * PI / n) * q, y + math.sin(a * 2 * PI / n) * q, z) for q, z in ((r, z0), (r1, z1)) for a in range(n)]; b.mesh(V, [(a, (a + 1) % n, n + (a + 1) % n, n + a) for a in range(n)] + [tuple(range(n, 2 * n))], m)
def part(f):
    def g(c): b = Build(c, f.__name__); f(b); b.finish()
    return f.__name__, g
def unit(b):
    """Packaged heating and cooling unit on a curb."""
    c, d = coat((.50, .51, .49)), plain(DARK, .7); b.box(-1.05, 1.05, -.62, .62, 0, .28, metal(), 0); b.box(-1.15, 1.15, -.7, .7, .28, 1.35, c, .012)
    for i in range(9): b.box(-1.0, -.15, -.725, -.70, .42 + i * .09, .47 + i * .09, d, 0)
    for x in (.1, .6): b.box(x, x + .44, -.715, -.70, .40, 1.25, coat((.44, .45, .44)), 0); b.box(x + .36, x + .39, -.74, -.71, .75, .9, metal(), 0)
    b.box(1.15, 1.55, -.45, .45, .62, 1.2, c, .01); b.mesh([(1.55, -.45, 1.2), (1.55, .45, 1.2), (1.95, .45, .78), (1.95, -.45, .78)], [(0, 1, 2, 3), (3, 2, 1, 0)], c); hood(b, -1.15, 1.15, -.7, .7, 1.35, .24); hood(b, 1.17, 1.52, -.44, .44, 1.2, .12)
def condenser(b):
    d = plain(DARK, .7); b.box(-.45, .45, -.45, .45, .0, .1, plain((.3, .3, .29), .9), 0); b.box(-.4, .4, -.4, .4, .1, .85, coat((.46, .46, .43)), .01)
    for s in (-1, 1): [b.box(-.36, .36, *sorted((s * .402, s * .41)), .18 + i * .075, .22 + i * .075, d, 0) for i in range(8)]
    pipe(b, 0, 0, .85, .9, .33, d, 16); hood(b, -.4, .4, -.4, .4, .87, .12)
def mushroom(b):
    """Kitchen exhaust: upblast fan on a tall curb, warm, so without snow."""
    m = metal((.5, .5, .5)); b.box(-.42, .42, -.42, .42, 0, .4, m, 0); pipe(b, 0, 0, .4, .54, .4, m, 18, .56); pipe(b, 0, 0, .52, .78, .55, m, 18, .5); pipe(b, 0, 0, .78, .95, .3, m, 14, .24); b.box(-.09, .09, -.62, -.4, .2, .28, plain((.10, .07, .04), .5), 0)
def flue(b):
    m = metal((.55, .55, .55)); pipe(b, 0, 0, 0, .1, .26, metal(), 14, .16); pipe(b, 0, 0, .1, 1.25, .12, m, 14); pipe(b, 0, 0, 1.33, 1.36, .2, m, 14); pipe(b, 0, 0, 1.36, 1.46, .2, m, 14, .02); [b.box(math.cos(a) * .11 - .01, math.cos(a) * .11 + .01, math.sin(a) * .11 - .01, math.sin(a) * .11 + .01, 1.22, 1.35, m, 0) for a in (0, 2.1, 4.2)]
def vent(b): pipe(b, 0, 0, 0, .55, .055, plain((.09, .09, .1), .6), 8); pipe(b, 0, 0, 0, .06, .14, plain((.2, .2, .21), .6), 10, .07)
def goose(b):
    """Low sheet-metal air intake with a turned-down mouth."""
    m = metal(); b.box(-.3, .3, -.25, .25, 0, .55, m, .01); b.mesh([(-.3, -.25, .55), (.3, -.25, .55), (.3, -.62, .42), (-.3, -.62, .42), (-.3, .25, .75), (.3, .25, .75), (.3, -.62, .72), (-.3, -.62, .72)], [(4, 7, 6, 5), (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2), (0, 4, 5, 1)], m); hood(b, -.3, .3, -.6, .25, .74, .13)
def hatch(b): b.box(-.55, .55, -.42, .42, 0, .32, metal(), 0); b.box(-.6, .6, -.47, .47, .32, .39, coat((.38, .39, .40)), .01); b.box(-.08, .08, -.5, -.46, .26, .33, plain(DARK, .5), 0); hood(b, -.6, .6, -.47, .47, .39, .2)
def skylight(b):
    """Glazed curb with lamplight below; the warmth keeps most of the panes clear."""
    m = metal((.3, .31, .32)); b.box(-.75, .75, -.55, .55, 0, .3, m, 0); b.quad([(-.68, -.48, .315), (.68, -.48, .315), (.68, .48, .315), (-.68, .48, .315)], warm()); g = glass(); A, B = [(-.7, -.5, .33), (.7, -.5, .33), (.7, .5, .33), (-.7, .5, .33)], [(-.35, 0, .62), (.35, 0, .62)]
    b.quad([A[0], A[1], B[1], B[0]], g); b.quad([A[2], A[3], B[0], B[1]], g); b.mesh([A[1], A[2], B[1]], [(0, 1, 2)], g); b.mesh([A[3], A[0], B[0]], [(0, 1, 2)], g); b.box(-.37, .37, -.02, .02, .60, .64, m, 0)
    for x in (-.35, 0, .35):
        for s in (-1, 1): b.mesh([(x - .015, s * .5, .335), (x + .015, s * .5, .335), (x + .015, 0, .635), (x - .015, 0, .635)], [(0, 1, 2, 3), (3, 2, 1, 0)], m)
    b.box(-.78, .78, -.58, -.5, .28, .34, m, 0); b.box(-.78, .78, .5, .58, .28, .34, m, 0); b.box(-.78, -.7, -.5, .5, .28, .34, m, 0); b.box(.7, .78, -.5, .5, .28, .34, m, 0); hood(b, -.70, .70, .36, .56, .34, .12)
def chimney(b):
    m = Mt('red2'); b.box(-.45, .45, -.32, .32, 0, 1.35, m, 0); b.box(-.49, .49, -.36, .36, 1.2, 1.3, m, 0); b.box(-.54, .54, -.41, .41, 1.35, 1.44, Mt('concrete'), .01); [pipe(b, x, 0, 1.44, 1.72, .12, plain((.38, .17, .1), .8), 12, .105) for x in (-.22, .22)]; hood(b, -.54, -.36, -.4, .4, 1.44, .07); hood(b, .36, .54, -.4, .4, 1.44, .07)
def duct(b):
    """Four metres of insulated duct on sleepers."""
    m = metal((.48, .49, .5)); b.box(-2, 2, -.25, .25, .22, .66, m, .012); [b.box(x - .03, x + .03, -.29, .29, .19, .69, metal(), 0) for x in (-1.95, -.65, .65, 1.95)]; [b.box(x - .06, x + .06, -.4, .4, 0, .2, plain((.16, .11, .07), .9), 0) for x in (-1.5, 0, 1.5)]; b.box(-2.02, -1.55, -.27, .27, 0, .22, m, 0); hood(b, -1.98, 1.98, -.24, .24, .66, .13)
def dish(b): m = plain((.55, .56, .57), .5); pipe(b, 0, .035, 0, .8, .025, metal(), 8); V = [(0, .02, .75)] + [(math.cos(a * PI / 9) * .33, -.10, .78 + math.sin(a * PI / 9) * .33) for a in range(18)]; b.mesh(V, [(0, 1 + a, 1 + (a + 1) % 18) for a in range(18)], m); b.mesh(V, [(0, 1 + (a + 1) % 18, 1 + a) for a in range(18)], m); b.box(-.25, .25, -.2, .4, 0, .09, plain((.3, .3, .29), .9), 0)
# windows lie on the wall: 90 cm wide, foot at the sill, y out of the wall
def window(kind):
    def f(b):
        st, fr = Mt('concrete'), coat((.30, .27, .23)); b.box(-.56, .56, 0, .09, -.10, 0, st, 0); b.box(-.56, .56, 0, .05, 1.5, 1.68, st, 0)
        if kind == 'shut':                                                  # bricked up long ago
            b.box(-.45, .45, 0, .012, 0, 1.5, Mt('red2'), 0)
        else:
            [b.box(x0, x1, .0, .05, 0, 1.5, fr, 0) for x0, x1 in ((-.45, -.38), (.38, .45))]; [b.box(-.38, .38, 0, .045, z, z + .07, fr, 0) for z in (0, .72, 1.43)]; q = lambda z0, z1, y, m, n=1: b.quad([(.38, y, z0), (-.38, y, z0), (-.38, y, z1), (.38, y, z1)], m)
            q(.05, 1.45, .012, dim(room(1)) if kind == 'lit' else plain((.03, .035, .05), .12, coat=.6))
            if kind == 'lit': b.box(-.38, .38, .014, .018, .98, 1.45, plain((.55, .45, .3), .9), 0); b.box(-.012, .012, .015, .04, .05, 1.45, fr, 0)
        hood(b, -.55, .55, .0, .1, 0, .07)
    f.__name__ = 'win_' + kind; return f
def meters(b):
    g = plain((.34, .36, .36), .5, .3); [b.box(x, x + .22, 0, .14, 1.25, 1.7, g, .008) for x in (-.6, -.3, 0)]; b.box(-.62, .24, .0, .06, 1.02, 1.1, g, 0); [b.box(x + .09, x + .13, .02, .06, 1.7, 3.0, g, 0) for x in (-.6, 0)]; b.box(.45, .8, .05, .3, .35, .75, plain((.45, .43, .36), .5), .02); b.box(.6, .64, .1, .14, -.6, .35, g, 0)
def louver(b): b.box(-.4, .4, 0, .05, 0, .6, metal(), 0); [b.box(-.35, .35, .05, .065, .06 + i * .085, .10 + i * .085, plain(DARK, .6), 0) for i in range(6)]
def door(b):
    b.box(-.55, .55, 0, .05, -.2, 2.2, coat((.12, .13, .14)), 0); b.box(-.46, .46, .05, .075, -.2, 2.1, coat((.20, .24, .25)), 0); b.box(.32, .38, .075, .13, .95, 1.05, metal(), 0); b.box(-.75, .75, 0, .7, 2.4, 2.47, coat((.12, .13, .14)), 0); hood(b, -.75, .75, 0, .7, 2.47, .2)
FN = {f.__name__: f for f in (unit, condenser, mushroom, flue, vent, goose, hatch, skylight, chimney, duct, dish, meters, louver, door, window('lit'), window('dark'), window('shut'))}
SIZE_ = dict(unit=(1.6, 1.6), condenser=(.6, 1.), mushroom=(.7, 1.), flue=(.3, 1.5), vent=(.15, .6), goose=(.6, .9), hatch=(.75, .6), skylight=(.95, .7), chimney=(.7, 1.75), duct=(2.1, .8), dish=(.4, 1.2))      # radius kept clear, height
def stand(col, name, M):
    for me, _ in bake('rt_' + name, part(FN[name])[1]): inst(col, me, M)

# ---- measuring ------------------------------------------------------------------------------------------------------
class Roof:
    def __init__(s, o=None, poly=None):
        if o: v = np.empty(len(o.data.vertices) * 3, 'f'); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); W = o.matrix_world
        else: v = poly; W = Matrix.Translation((0, 0, v[0, 2] - .12))
        s.ext = [0.] * 4; s.o = o; lo, hi = v[:, :2].min(0), v[:, :2].max(0); s.w, s.d = hi - lo; s.M = W @ Matrix.Translation((*(lo + hi) / 2, 0)); s.poly = None if o else v[:, :2] - (lo + hi) / 2; s.z = s.M.translation.z; s.c = np.array(s.M.translation[:2]); s.A = np.array(s.M.to_3x3())[:2, :2]; s.ground = float(J.Z(s.c[1])) + .15; s.seed = int(abs(s.c[0]) * 7 + s.c[1] * 13)
        # four rims in the slab's frame: middle, direction along it (viewer outside, left to right), outward normal, length
        s.rims = [((0, -s.d / 2), (1, 0), (0, -1), s.w), ((s.w / 2, 0), (0, 1), (1, 0), s.d), ((0, s.d / 2), (-1, 0), (0, 1), s.w), ((-s.w / 2, 0), (0, -1), (-1, 0), s.d)]
    def at(s, x, y): return s.c + s.A @ np.array((x, y))
def flat(o):
    if o.type != 'MESH' or not o.name.startswith('snowslab') or o.matrix_world.to_3x3().col[2].z < .999: return False
    d = o.dimensions; return min(d.x, d.y) > 3 and o.matrix_world.translation.z > float(J.Z(o.matrix_world.translation.y)) + 2.2
def plates():
    """Flat roofs whose snow is one bare polygon (corner buildings with a cut corner)."""
    out = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.split('.')[0].endswith('r_snow') and o.name[:3].isdigit(): N = o.matrix_world.to_3x3(); out += [np.array([o.matrix_world @ o.data.vertices[i].co for i in f.vertices]) for f in o.data.polygons if (N @ f.normal).z > .99 and f.area > 100]
    return out
class Rays:
    """One search tree over walls, roofs and snow of the town. (scene.ray_cast tries thousands of objects for every ray.)"""
    def __init__(s):
        from mathutils.bvhtree import BVHTree
        bpy.context.view_layer.update(); V, T, s.m, s.names, n = [], [], [], [], 0
        for o in bpy.data.objects:
            if o.type != 'MESH' or not o.data.polygons or not o.users_collection or o.name.startswith(('bulbs', 'ice', 'merged_', 'fir_', 'l_')) or o.dimensions.length < .8 or len(o.data.polygons) > 400000: continue
            M = np.array(o.matrix_world); c = np.array([q[:] for q in o.bound_box]) @ M[:3, :3].T + M[:3, 3]; lo, hi = c.min(0), c.max(0)
            if hi[0] < -75 or lo[0] > 75 or hi[1] < 365 or lo[1] > 950 or np.ptp(c, 0)[:2].max() > 160: continue
            me = o.data; me.calc_loop_triangles(); v = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', v); f = np.empty(len(me.loop_triangles) * 3, 'i'); me.loop_triangles.foreach_get('vertices', f); i = np.empty(len(me.loop_triangles), 'i'); me.loop_triangles.foreach_get('material_index', i)
            V.append(v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]); T.append(f.reshape(-1, 3) + n); n += len(V[-1]); s.m.append(i + len(s.names)); s.names += [m.name if m else '?' for m in me.materials] or ['?']; s.names += ['?'] * max(0, i.max() + 1 - len(me.materials))
        s.m = np.concatenate(s.m); s.t = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(T).tolist())
    def cast(s, p, d, far=60.): h = s.t.ray_cast(Vector(p), Vector(d), far); return h[:3] if h[0] is not None else None
    def matname(s, h): return s.names[s.m[h[2]]]
def rim(ray, r, k):
    """Wall top above the roof along one rim: [(position, height, is snow)]; what lies beyond it."""
    (mx, my), (ax, ay), (nx, ny), L = r.rims[k]; n = max(3, int(L / .5)); U = (np.arange(n) + .5) / n * L - L / 2; H = []; N = r.A @ np.array((nx, ny)); g = []
    for u in U[::3]:                       # how far the wall really stands from the edge of the snow
        h = ray.cast((*(r.at(mx + ax * u, my + ay * u) - N * .3), r.z + .1), (*N, 0), 1.0); g += [(h[0].to_2d() - Vector(r.at(mx + ax * u, my + ay * u))).dot(Vector(N))] if h else []
    r.ext[k] = float(np.clip(np.median(g), 0, .6)) + .02 if len(g) > len(U) / 6 else 0.
    for u in U:
        p = r.at(mx + ax * u + nx * (.105 + r.ext[k]), my + ay * u + ny * (.105 + r.ext[k])); h = ray.cast((*p, r.z + 14), (0, 0, -1)); H.append((h[0].z - r.z, 'snow' in ray.matname(h)) if h else (-9, False))
    return U, np.array([h[0] for h in H]), np.array([h[1] for h in H])
def joined(ray, r, k, H):
    """No parapet here and a roof of about the same height right behind: the snow runs on across the joint."""
    (mx, my), (ax, ay), (nx, ny), L = r.rims[k]; B = [ray.cast((*r.at(mx + ax * u * L + nx * .75, my + ay * u * L + ny * .75), r.z + 14), (0, 0, -1)) for u in np.linspace(-.42, .42, 9)]; return float(np.median(H)) < .1 and float(np.median([b[0].z - r.z if b else -9 for b in B])) > -.7
def side(ray, r, k, top):
    """Free outer wall under one rim: frame, grid of free cells [along, up], outward shift of the wall, its material."""
    (mx, my), (ax, ay), (nx, ny), L = r.rims[k]; N = r.A @ np.array((nx, ny)); T = r.A @ np.array((ax, ay)); C = r.at(mx, my); nu, nz = int((L + .4) / CELL), int((r.z + top - r.ground) / LIFT); D = np.full((nu, nz), 9.); names = {}
    for i in range(nu):
        u = (i + .5) * CELL - nu * CELL / 2; a = C + T * u + N * 1.6
        for j in range(nz):
            z = r.ground + (j + .5) * LIFT
            up = ray.cast((*a, z), (0, 0, 1), 40)
            if up and up[0].z - z > .05: continue
            h = ray.cast((*a, z), (*-N, 0), 2.4)
            if h and abs(h[1].x * N[0] + h[1].y * N[1]) > .95: D[i, j] = 1.6 - (np.array(h[0][:2]) - a) @ -N; q = ray.matname(h); names[q] = names.get(q, 0) + 1
    out = []; M = Matrix(((T[0] * -1, N[0], 0, C[0]), (T[1] * -1, N[1], 0, C[1]), (0, 0, 1, r.ground), (0, 0, 0, 1)))
    while len(out) < 3 and (D < 8).sum() > 14:          # a wall may stand in several planes
        y = float(np.median(D[np.abs(D - (np.bincount((D[D < 8] * 25 + 50).astype(int)).argmax() + .5 - 50) / 25) < .03])) if (D < 8).any() else 9
        ok = np.abs(D - y) < .03
        if not ok.any(): break
        D[ok] = 9
        if ok.sum() > 14: out.append((Fr(None, M.copy(), nu * CELL), ok, y, max(names, key=names.get)))
    return out

def canopy(ray, r):
    """A roof on posts: one can look through underneath."""
    n = 0
    for (mx, my), (ax, ay), (nx, ny), L in r.rims: N = r.A @ np.array((nx, ny)); n += all(ray.cast((*(r.at(mx + ax * u * L, my + ay * u * L) + N * .8), r.ground + 1.3), (*-N, 0), 3.) is None for u in (-.3, .02, .27))
    return n >= 3
def deck(ray, r):
    """The building's own roof may lie a little above the foot of its snow."""
    H = []
    for u in np.linspace(-.4, .4, 7):
        for v in np.linspace(-.4, .4, 7):
            p = (*r.at(u * r.w, v * r.d), r.z + 1.5); h = ray.cast(p, (0, 0, -1), 3)
            while h and 'snow' in ray.matname(h) and h[0].z > r.z - .3: h = ray.cast((*p[:2], h[0].z - .002), (0, 0, -1), 3)
            if h: H.append(h[0].z - r.z)
    return max(0, float(np.percentile(H, 85))) if H else 0

# ---- snow -----------------------------------------------------------------------------------------------------------
def field(r, X, Y, rims, things, melt):
    """Snow depth over the roof: ripples across the wind, wedges behind the parapets, tails behind everything that stands there, holes round warm pipes."""
    W = np.stack([X, Y], -1) @ r.A.T + r.c; a, b = W @ WIND, W @ np.array((-WIND[1], WIND[0])); k = r.seed % 7; h = .19 + .17 * pn(a, b, .16, k) + .17 * pn(a * .45, b, .42, k + 1) + .07 * pn(a * 1.5, b * .5, .95, k + 2) + .025 * pn(a * 2.2, b * .8, 2.1, k + 6)
    ed = np.full(X.shape, 99.)
    for (m, t, n, L), (U, H, white), by in zip(r.rims, rims, r.beside):
        dist = np.maximum(-((X - m[0]) * n[0] + (Y - m[1]) * n[1]), 0); u = (X - m[0]) * t[0] + (Y - m[1]) * t[1]; p = np.interp(u, U, np.clip(H, -.5, 2.2)); lee = float((r.A @ np.array(n)) @ -WIND); reach = 1.1 + .9 * max(lee, 0) + .3 * np.maximum(p, 0); full = np.clip(p, 0, 1.3) * (.62 + .22 * lee) * (1 + .5 * pn(u, u * 0, .35, k + 3)); h = h * (1 - .5 * np.exp(-(dist / reach))) + full * np.exp(-(dist / reach) ** 1.25); h = np.where(by & (p > .3) & (p < 1.3), np.maximum(h, (p - (.36 if white.mean() > .5 else .12) + .05 * pn(u, u * 0, .5, k + 4)) * np.exp(-(dist / .8) ** 1.4)), h)      # against a low wall between two roofs the drift reaches its coping, else a dark strip of brick shows
        ed = np.where(p < .1, np.minimum(ed, dist), ed) if not r.join[r.rims.index((m, t, n, L))] else ed
    for x, y, rad, top in things:
        q = W - r.at(x, y); l, c = q @ WIND, q @ np.array((-WIND[1], WIND[0])); g = np.exp(-(c / (rad * (.75 + .10 * np.maximum(l, 0)))) ** 2); H = min(.55, .5 * top)
        h += H * g * np.where(l > 0, np.exp(-np.maximum(l - rad * .6, 0) / (1.0 + 1.6 * rad)), 0) * np.clip(l / rad, 0, 1) - .10 * g * np.exp(-((l + rad * 1.25) / .45) ** 2)
    lid = np.full(X.shape, 9.)
    for (m, t, n, L), (U, H, _), x in zip(r.rims, rims, r.ext): dist = np.maximum(x - ((X - m[0]) * n[0] + (Y - m[1]) * n[1]), 0); p = np.interp((X - m[0]) * t[0] + (Y - m[1]) * t[1], U, np.where(H > .1, H, 9)); lid = np.minimum(lid, np.maximum(p + .02 + dist * .5, .06))
    h = np.maximum(np.minimum(h, lid), .035); e = np.clip(ed / .3, 0, 1); h = h * np.sqrt(np.maximum(1 - (1 - e) ** 2, 0))
    for x, y, rad in melt: q = np.hypot(X - x, Y - y) * (1 + .5 * pn(X, Y, 1.4, k + 5)); s = np.clip((q - rad * .7) / (rad * .5), 0, 1); h = h * s * s * (3 - 2 * s) - .05 * (1 - s)
    return h
def cover(col, r, rims, things, melt, res):
    nx, ny = max(6, int(r.w / res)), max(6, int(r.d / res)); e = [max(.33 * j, x) for j, x in zip(r.join, r.ext)]; X, Y = np.meshgrid(np.linspace(-r.w / 2 - e[3], r.w / 2 + e[1], nx + 1), np.linspace(-r.d / 2 - e[0], r.d / 2 + e[2], ny + 1), indexing='ij'); h = field(r, X, Y, rims, things, melt); g = Mk(); i, j = np.meshgrid(np.arange(nx), np.arange(ny), indexing='ij'); F = np.stack([i * (ny + 1) + j, (i + 1) * (ny + 1) + j, (i + 1) * (ny + 1) + j + 1, i * (ny + 1) + j + 1], -1).reshape(-1, 4)
    if r.poly is not None: from matplotlib.path import Path; c = np.c_[X.ravel(), Y.ravel()][F].mean(1); F = F[Path(r.poly * (1 - .3 / np.array((r.w, r.d)))).contains_points(c)]
    g.add(np.stack([X, Y, h], -1), F, SNOW())
    if r.poly is None:                      # closed all round, so nobody looks under it
        q = np.concatenate([np.stack([np.arange(nx), 0 * np.arange(nx)], -1), np.stack([0 * np.arange(ny) + nx, np.arange(ny)], -1), np.stack([nx - np.arange(nx), 0 * np.arange(nx) + ny], -1), np.stack([0 * np.arange(ny), ny - np.arange(ny)], -1)]); a = np.c_[X[q[:, 0], q[:, 1]], Y[q[:, 0], q[:, 1]], h[q[:, 0], q[:, 1]]]; b = a.copy(); b[:, 2] = -.08; g.grid(np.stack([b, a], 0), SNOW(), loop=True)
    if melt and r.o: g.add([(-r.w / 2, -r.d / 2, .004), (r.w / 2, -r.d / 2, .004), (r.w / 2, r.d / 2, .004), (-r.w / 2, r.d / 2, .004)], [(0, 1, 2, 3)], membrane(), flat=True)
    inst(col, g.mesh('roofsnow'), r.M); return X, Y, h
def caps(g, r, k, U, H, S, out):
    """Sheet-metal or stone cap on the wall top, with snow that the wind has bared in places."""
    m, t, n, L = r.rims[k]; st = L / len(U); ok = (H > .12) & (H < 1.4) & ~S; i = 0; cm = [coat((.20, .21, .22)), Mt('concrete'), coat((.30, .20, .15))][r.seed % 3]; n_ = 0
    P = lambda u, o, z: (m[0] + t[0] * u + n[0] * o, m[1] + t[1] * u + n[1] * o, z)
    while i < len(U):
        j = i
        while j < len(U) and ok[j] and abs(H[j] - H[i]) < .03: j += 1
        if j - i < 3: i = max(j, i + 1); continue
        a, b, z = U[i] - st / 2, U[j - 1] + st / 2, float(np.median(H[i:j])); x_ = r.ext[k]; q0, q1 = x_ - .04, x_ + .23 + (.045 if out else -.01); V = [P(u, o, zz) for u in (a, b) for o in (q0, q1) for zz in (z + .004, z + .065)]; F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; g.add([V[c] for f in F for c in f], np.arange(24).reshape(6, 4), cm, flat=True)
        u = np.arange(a + .03, b, .22); w = r.at(*m); s = (w[0] + w[1] + u); hh = np.clip(.10 + .15 * pn(s, s * .3, .30, k) + .07 * pn(s, s * .3, 1.3, k + 4), -.015, .24); hh *= np.clip(np.minimum(u - a, b - u) / .25, .05, 1); mid = (q0 + q1) / 2; hw = (q1 - q0) / 2 - .015
        g.grid([[P(x, mid + hw * c, z + .06 + max(0, e) * v - .012 * (v == 0)) for c, v in ((-1, 0), (-.92, .6), (-.55, .95), (.1, 1), (.6, .85), (.95, .5), (1, 0))] for x, e in zip(u, hh)], SNOW()); n_ += 1; i = j
    return n_

# ---- walls ------------------------------------------------------------------------------------------------------------
SIGNS = [('DRY GOODS', 'OUTFITTERS & SUPPLY'), ('LIVERY', 'FEED  HAY  GRAIN'), ('HARDWARE', 'STOVES & TINWARE')]; TINTS = [(.40, .17, .11), (.52, .42, .30), (.36, .30, .26), (.46, .24, .16), (.50, .47, .41)]
def dress(col, r, k, f, ok, y, name, left, street_, again=0, taken=None):
    """Side or rear wall: courses, worn paint, windows, pipes. ok[along, up] are cells still free."""
    f.col = col; f.b = Build(col, 'rtwall'); f.b.M = f.M; nu, nz = ok.shape; R.seed(r.seed + k + 10 * again); ok = ok.copy(); plainish = 'stucco' in name or name[0] == 'p' and name[1] == '('; done = 0; taken, pipes = ([], []) if taken is None else taken
    room_ = lambda a, b, c, d: a >= 0 and c >= 0 and b <= nu and d <= nz and ok[a:b, c:d].all()
    def biggest():
        best = (0, 0, 0, 0, 0); H = np.zeros(nu, int)          # widest block that reaches down from the wall top
        for lo in range(nz):
            g = ok[:, lo:nz - 1].all(1) if nz - 1 > lo else np.zeros(nu, bool); a = 0
            while a < nu:
                b = a
                while b < nu and g[b]: b += 1
                q = (b - a) * CELL * (nz - 1 - lo) * LIFT
                if q > best[0]: best = (q, a, b, lo, nz - 1)
                a = b + 1
        return best
    area, a, b, c, d = biggest()
    if area < 4: return 0
    if again < 2: rest = ok.copy(); rest[a:b, c:d] = False; keep = ok.copy(); keep[:] = False; keep[a:b, c:d] = True; ok = keep; done += dress(col, r, k, Fr(None, f.M.copy(), f.w), rest, y, name, left, street_, again + 1, (taken, pipes))
    u0, u1, z0, z1 = a * CELL + .05, b * CELL - .05, c * LIFT + (.02 if c else -.3), d * LIFT; yy = y; q = lambda ua, ub, za, zb, yq, m: f.b.quad([(f.X(ub), yq, za), (f.X(ua), yq, za), (f.X(ua), yq, zb), (f.X(ub), yq, zb)][::-1], m)
    if plainish and area > 10:       # a bare rendered slab becomes brick with a painted coat
        f.b.box(f.X(u1), f.X(u0), y - .02, y + .02, z0, z1, scanmat('painted_brick', TINTS[r.seed % 5], bump=.8, dist=.008, keep=.3), 0); yy = y + .02
    if z1 - z0 > 1.2:                  # stepped courses under the cap, piers at the ends
        base = Mt('concrete') if plainish else Mt('red2' if 'red_brick' in name else 'red' if 'brick_wall_006' in name else 'brown'); f.b.box(f.X(u1), f.X(u0), yy, yy + .035, z1 - .52, z1 - .44, base, 0); f.b.box(f.X(u1), f.X(u0), yy, yy + .055, z1 - .22, z1 - .1, base, 0)
    own = again == 0 and left['arrival'] is r and f.M.col[1].y < -.9 and not left['done']          # the big wall behind the gas station, seen as the sleigh comes in
    sign = own or area > 26 and z1 - z0 > 2.6 and u1 - u0 > 6.5 and left['signs'] and R.random() < .7
    if sign:
        t = ('MERCANTILE', 'GENERAL GOODS  EST. 1891') if own else left['signs'].pop(0); left['done'] |= own; w = min(8.5, u1 - u0 - 1); h = min(2.6, z1 - z0 - 1.); us = (u0 + u1) / 2 + R.uniform(-.5, .5) * max(0, u1 - u0 - w - 1); zs = z1 - .7 - h; bg, ink = R.choice([((.10, .13, .17), (.62, .58, .48)), ((.55, .50, .40), (.16, .09, .07)), ((.12, .17, .13), (.60, .55, .42))]); sd = r.seed % 9; q(us - w / 2, us + w / 2, zs, zs + h, yy + .006, worn(bg, seed=sd)); taken.append((us - w / 2 - .3, us + w / 2 + .3, zs - .2, zs + h + .2))
        for tx, fo, sc, zz in ((t[0], 'serif', .50, .62), (t[1], 'sans', .17, .20)):
            o = f.text(us, zs + h * zz, tx, h * sc, fo, y=yy + .009, ext=0); o.data.bevel_depth = 0; o.data.materials.clear(); o.data.materials.append(worn(ink, seed=sd)); bpy.context.view_layer.update(); wd = o.dimensions.x
            if wd > w * .88: o.data.size *= w * .88 / wd
    elif area > 14 and not plainish: w = R.uniform(.45, .8) * (u1 - u0); s = R.uniform(u0, u1 - w); h = R.uniform(.5, .9) * (z1 - z0 - .6); q(s, s + w, z1 - .6 - h, z1 - .6, yy + .006, worn(R.choice([(.30, .20, .14), (.38, .28, .20), (.26, .20, .17)]), keep=.42, seed=r.seed % 9))
    hit = lambda ua, ub, za, zb: any(ua < p[1] and ub > p[0] and za < p[3] and zb > p[2] for p in taken)
    def spot(ua, ub, za, zb): return room_(int(ua / CELL), math.ceil(ub / CELL), max(0, int(za / LIFT)), math.ceil(zb / LIFT)) and not hit(ua, ub, za, zb)
    F = lambda u, z: f.M @ Matrix.Translation((f.X(u), yy + .001, z)); n = int((nu * CELL - 1.5) / R.uniform(2.9, 3.8)); hz = nz * LIFT
    for i in range(n):                                    # upper windows in line; ground floor walls stay mostly shut
        u = nu * CELL * (i + .5) / n
        for z in np.arange(hz - 2.75, 3.4, -3.3):
            if R.random() < .8 and spot(u - .7, u + .7, z - .2, z + 1.8): stand(col, 'win_' + R.choice(['lit', 'dark', 'dark', 'dark', 'shut']), F(u, z)); taken.append((u - .75, u + .75, z - .25, z + 1.85)); done += 1
    for u in (u0 + .35, u1 - .35 if u1 - u0 > 8 else -1, (u0 + u1) / 2 if u1 - u0 > 17 else -1):                                       # downspouts from a scupper box, ice at the foot
        if u < 0 or any(abs(u - p) < 5 for p in pipes) or hit(u - .2, u + .2, z0, z1 - .3): continue
        m = metal((.24, .22, .20)) if R.random() < .6 else metal(); f.b.box(f.X(u) - .14, f.X(u) + .14, yy, yy + .2, z1 - .62, z1 - .36, m, 0); f.b.box(f.X(u) - .045, f.X(u) + .045, yy + .02, yy + .11, z0 + .15, z1 - .6, m, 0); [f.b.box(f.X(u) - .07, f.X(u) + .07, yy, yy + .125, z, z + .04, m, 0) for z in np.arange(z0 + 1, z1 - .9, 1.9)]; icicles(col, f.P(u - .13, yy + .17, z1 - .62), f.P(u + .13, yy + .17, z1 - .62), 22, .5); done += 1
        taken.append((u - .2, u + .2, z0, z1)); pipes.append(u)
    for nm, w, h, z in ([('door', .8, 2.6, .05), ('meters', .9, 3., .0)] if k == street_[1] else [('meters', .9, 3., .0)] if R.random() < .5 else []) + [('louver', .5, .7, max(z0 + .5, 2.6))]:
        for _ in range(8):
            u = R.uniform(u0 + w, max(u0 + w, u1 - w))
            if spot(u - w, u + w, z, z + h): stand(col, nm, F(u, z)); taken.append((u - w, u + w, z, z + h)); done += 1; break
    if hz > 5 and k == street_[1]:                                                                      # fixed ladder up the back
        u = u1 - 1.3
        if spot(u - .4, u + .4, max(z0, 2.6), z1 - .5): ladder(f, u, yy, max(z0, 2.6), r.z - r.ground + .95); done += 1
    f.b.finish(); return done
def ladder(f, u, y, z0, z1):
    m = plain((.13, .12, .11), .5, .6); [f.b.box(f.X(u) + s - .02, f.X(u) + s + .02, y + .15, y + .19, z0, z1, m, 0) for s in (-.22, .22)]; [f.b.box(f.X(u) - .22, f.X(u) + .22, y + .16, y + .18, z, z + .022, m, 0) for z in np.arange(z0 + .15, z1 - .05, .3)]; [f.b.box(f.X(u) + s - .015, f.X(u) + s + .015, y, y + .16, z, z + .03, m, 0) for z in np.arange(z0 + .3, z1 - .9, 1.6) for s in (-.22, .22)]

# ---- one roof -------------------------------------------------------------------------------------------------------
def equip(r, rims, front):
    """Where things stand: [(name, x, y, turn)]. Big ones first; nothing in the first metres behind the front, where the street would see it."""
    R.seed(r.seed); area = r.w * r.d; got = []; out = []
    def spot(rad, top, tries=30, near=None):
        for _ in range(tries):
            x, y = (R.uniform(-1, 1) * max(0, q / 2 - rad - .7) for q in (r.w, r.d)) if near is None else (near[0] + R.uniform(-3.5, 3.5), near[1] + R.uniform(-3.5, 3.5))
            if abs(x) > r.w / 2 - rad - .5 or abs(y) > r.d / 2 - rad - .5: continue
            m, _, n, _ = r.rims[front]
            if min(r.w, r.d) > 6 and -((x - m[0]) * n[0] + (y - m[1]) * n[1]) < (4.5 if top > .7 else 2.5) + rad: continue
            if any(math.hypot(x - a, y - b) < rad + c + .45 for a, b, c, _ in got) or not free(*r.at(x, y), r.z + top + .4, rad): continue
            return x, y
    def add(name, near=None):
        rad, top = SIZE_[name]; p = spot(rad, top, near=near)
        if p: got.append((*p, rad, top)); out.append((name, *p, R.choice((0, PI / 2, PI, -PI / 2)) + R.uniform(-.02, .02))); return p
    if area < 30: add('vent'); return out, got
    big = [add('unit') for _ in range(min(4, max(1, round(area / 170))))] if area > 70 else [add('condenser')]
    if area > 130 and R.random() < .6 and big[0]: add('duct', big[0])
    if R.random() < .5: p = add('mushroom'); p and [add('goose', p), add('vent', p)]
    if R.random() < .45: n = R.choice((1, 2, 3)); [add('skylight') for _ in range(n)]
    if R.random() < .35: add('chimney')
    add('hatch'); [add('flue') for _ in range(R.choice((1, 1, 2)))]; [add('condenser') for _ in range(R.choice((0, 1, 2)))]; [add('vent') for _ in range(2 + int(min(area, 400) / 70))]
    if R.random() < .4: add('dish')
    return out, got
def puff(col, p, h=2.6):
    g = [Mk(), Mk()]; w = Vector((WIND[1], -WIND[0], 0))
    for j, k in enumerate(g):
        n = 14; V, U = [], []; ww = Matrix.Rotation(j * 1.3 + .3, 3, 'Z') @ w
        for i in range(n + 1): t = i / n; c = Vector((*(WIND * 2.4 * t ** 1.5), h * t ** .85)); q = .12 + .55 * t ** .9; V += [c - ww * q, c, c + ww * q]; U += [(0, t), (.5, t), (1, t)]
        k.add(V, [(3 * i + q, 3 * i + q + 1, 3 * i + q + 4, 3 * i + q + 3) for i in range(n) for q in (0, 1)], steam()); me = k.mesh('rt_steam'); li = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', li); me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(U, 'f')[li].ravel()); o = inst(col, me, Matrix.Translation(p), None, False); o.visible_diffuse = o.visible_glossy = False
def cables(g, r, eq, X, Y, h):
    """Conduit from the units to the rear and a loose antenna lead, half buried."""
    from scipy.interpolate import RegularGridInterpolator; f = RegularGridInterpolator((X[:, 0], Y[0]), h, bounds_error=False, fill_value=0); m = plain((.03, .03, .032), .6)
    for a, b in list(zip(eq, eq[1:]))[:3]:                # square to the building, on the snow or just in it
        c = (b[1], a[2]) if R.random() < .5 else (a[1], b[2]); q = [np.array(a[1:3]), np.array(c), np.array(b[1:3])]; p = np.concatenate([np.linspace(u, v, max(3, int(np.hypot(*(v - u)) / .6))) for u, v in zip(q, q[1:]) if np.hypot(*(v - u)) > .5] or [np.array(q)]); p[1:-1] += np.array([R.uniform(-.03, .03) for _ in range(2 * len(p) - 4)]).reshape(-1, 2); g.tube(np.c_[p, np.maximum(f(p), 0) * .85 + .02], .02, m, 5)
def build(col, t0=None, t1=None):
    roofs = [Roof(o) for o in list(bpy.data.objects) if flat(o) and 372 < o.matrix_world.translation.y < 940 and abs(o.matrix_world.translation.x) < 70]; ray = Rays(); left = dict(signs=list(SIGNS)); made = dict(roofs=0, things=0, caps=0, walls=0, wallparts=0)
    cam = None if t0 is None else np.array([J.camera(t)[0] for t in np.linspace(t0, t1 if t1 is not None else t0, 24)]); plan = []
    for v in plates():
        c = v.mean(0)
        if ray.cast((c[0], c[1], c[2] + .1), (0, 0, 1), 12) is None: roofs.append(Roof(poly=v))
    for r in roofs:
        if r.o: d = deck(ray, r); r.z += d; r.M.translation.z += d
    top = np.array([J.at(q)[0][:2] for q in np.arange(J.TLIFT, J.TLIFT + 14, .5)]); roofs.sort(key=lambda r: np.hypot(*(top - r.c).T).min())          # walls seen at the take-off come first, for the painted signs
    for r in roofs:           # measure everything first, while the town is as it was
        rims = [rim(ray, r, k) for k in range(4)]; r.join = [bool(r.o) and joined(ray, r, k, rims[k][1]) for k in range(4)]; nd = [float((r.A @ np.array(q[2]))[0]) * -np.sign(r.c[0]) for q in r.rims]; front, back = int(np.argmax(nd)), int(np.argmin(nd)); sides = {}
        for k in range(4):
            if k != front:
                H = rims[k][1]; ok = (H > .1) & (H < 1.4); sides[k] = side(ray, r, k, float(np.median(H[ok])) if ok.any() else 0.)
        r.open = canopy(ray, r)
        plan.append((r, rims, front, back, sides))
    for r in roofs:           # a roof of about the same height on the other side of the wall
        r.beside = [any(o is not r and abs(o.z - r.z) < 1 and (np.abs(o.A.T @ (r.at(m[0] + n[0] * 1.1 + t[0] * u * L, m[1] + n[1] * 1.1 + t[1] * u * L) - o.c)) < (o.w / 2, o.d / 2)).all() for o in roofs for u in (-.3, 0, .3)) for m, t, n, L in r.rims]
    left['arrival'] = min((p[0] for p in plan), key=lambda r: np.hypot(*(r.c - (-27, 420)))); left['done'] = False
    for r, rims, front, back, sides in plan:
        near = 0 if cam is None else float(np.linalg.norm(np.maximum(np.abs(cam[:, :2] - r.c) - np.abs(r.A) @ (r.w, r.d) / 2, 0), axis=1).min()); res = .2 if near < 45 else .32 if near < 120 else .7
        eq, got = equip(r, rims, front) if not r.open else ([], []); melt = [(x, y, dict(mushroom=1.25, flue=.6, chimney=.75, vent=.3, skylight=1.0)[n]) for n, x, y, _ in eq if n in ('mushroom', 'flue', 'chimney', 'vent', 'skylight')]; X, Y, h = cover(col, r, rims, [(x, y, a, b) for (n, x, y, _), (_, _, a, b) in zip(eq, got) if n not in ('vent', 'skylight')], melt, res); g = Mk()
        for n, x, y, a in eq:
            stand(col, n, r.M @ TRS(x, y, 0, a)); made['things'] += 1
            if n in ('mushroom', 'flue') and near < 150 and R.random() < .7 and free(*r.at(x, y), r.z + 3.6, 2.2): puff(col, r.M @ Vector((x, y, 1.0 if n == 'mushroom' else 1.45)))
        for k in range(4):
            if k != front: made['caps'] += caps(g, r, k, *rims[k], bool(sides[k]))
        if near < 120: cables(g, r, eq, X, Y, h)
        if g.n: inst(col, g.mesh('rooftrim'), r.M)
        for k, s in sides.items():
            for q in s if not r.open else []: made['walls'] += 1; made['wallparts'] += dress(col, r, k, *q, left, (front, back))
        r.o and bpy.data.objects.remove(r.o); made['roofs'] += 1
    return made
