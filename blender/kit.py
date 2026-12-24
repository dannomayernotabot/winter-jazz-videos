"""Shared toolkit: photo-scanned materials, box/mesh builders, asset import."""
import bpy, bmesh, math, os, random, numpy as np
from mathutils import Vector, Matrix, noise
from village import nodes, Net
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build', 'assets')
SIZE = dict(red_brick_03=1.0, brick_wall_10=1.9, factory_brick=1.5, mixed_brick_wall=1.7, weathered_plank_siding=1.57, wood_peeling_paint_weathered=.76, dark_wooden_planks=2, painted_brick=1.8, snow_02=2, snow_03=2, asphalt_snow=2, velour_velvet=.28, leather_red_02=.6, brown_leather=.6, wood_table_001=1.2, curly_teddy_natural=.3, knitted_fleece=.3, poly_wool_herringbone=.3, stone_brick_wall_001=2)
_img = {}
def img(tex, kind):
    d = f'{A}/tex/{tex}'; f = [x for x in os.listdir(d) if x.startswith(kind + '.')][0]; k = d + '/' + f
    if k not in _img: _img[k] = bpy.data.images.load(k); _img[k].colorspace_settings.name = 'sRGB' if kind == 'diff' else 'Non-Color'
    return _img[k]

def scan(N, tex, scale=1.0, bump=.4, dist=.01, coord='Object'):
    """Box-projected scan: returns (colour, roughness, normal) sockets in real-world scale."""
    tc = N.n('TexCoord'); mp = N.n('Mapping', Vector=tc.outputs[coord]); s = 1 / (SIZE.get(tex, 1) * scale); mp.inputs['Scale'].default_value = (s, s, s)
    def im(kind): n = N.n('TexImage', {'image': img(tex, kind), 'projection': 'BOX', 'projection_blend': .15}, Vector=mp.outputs[0]); return n.outputs[0]
    b = N.n('Bump', Strength=bump, Distance=dist, Height=im('disp')); return im('diff'), im('rough'), b.outputs[0]

def principled(N, **kw):
    b = N.n('BsdfPrincipled')
    for k, v in kw.items(): N.set(b, k.replace('_', ' '), v)
    return b
def snow_layer(N, b, amount=.55, soft=.25):
    """Mixes snow over a shader wherever the surface faces up."""
    g = N.n('NewGeometry'); z = N.n('SeparateXYZ', Vector=g.outputs['Normal']).outputs[2]; n = N.noise(7, 5, .6, g.outputs['Position'])
    f = N.step(N.m('ADD', z, N.m('MULTIPLY', N.m('SUBTRACT', n, .5), .7)), amount, amount + soft); s = snow_shader(N, False); return N.n('MixShader', i0=f, i1=b, i2=s)
def snow_shader(N, tex=True, tint=(.86, .9, .97, 1)):
    g = N.n('NewGeometry').outputs['Position']; fine = N.n('Bump', Strength=.35, Distance=.006, Height=N.noise(190, 3, .7, g))
    big = N.n('Bump', Strength=.5, Distance=.05, Height=N.noise(6, 5, .55, g), Normal=fine.outputs[0]); sp = N.step(N.noise(900, 0, .5, g), .70, .78)
    return principled(N, Base_Color=tint, Roughness=N.m('SUBTRACT', .62, N.m('MULTIPLY', sp, .5)), Specular_IOR_Level=N.m('ADD', .3, N.m('MULTIPLY', sp, 1.0)), Normal=big.outputs[0], Sheen_Weight=.15)

_m = {}
def mat(key, f):
    if key not in _m: m, nt, N = nodes(key); f(N); _m[key] = m
    return _m[key]
def scanmat(tex, tint=None, scale=1, bump=.5, dist=.012, rough=1.0, snowy=False, metal=0, keep=.25, coat=0):
    def f(N):
        c, r, n = scan(N, tex, scale, bump, dist)
        if tint:  # recolour painted timber while keeping the scanned wear
            bw = N.n('RGBToBW', Color=c).outputs[0]; k = N.n('MapRange', i0=bw, i1=.05, i2=.6, i3=.45, i4=1.25).outputs[0]; cc = N.n('CombineColor', i0=k, i1=k, i2=k); c = N.mix(keep, N.mix(1.0, (*tint, 1), cc.outputs[0], 'MULTIPLY'), c)
        b = principled(N, Base_Color=c, Roughness=N.m('MULTIPLY', r, rough), Normal=n, Metallic=metal, Coat_Weight=coat); N.out(snow_layer(N, b, .6) if snowy else b)
    return mat(f'{tex}{tint}{scale}{snowy}{metal}{coat}{bump}{dist}{rough}{keep}', f)
def plain(color, rough=.5, metal=0, coat=0, snowy=False, bump=0):
    def f(N):
        b = principled(N, Base_Color=(*color, 1), Roughness=rough, Metallic=metal, Coat_Weight=coat)
        if bump: N.set(b, 'Normal', N.n('Bump', Strength=.4, Distance=bump, Height=N.noise(14, 5)).outputs[0])
        N.out(snow_layer(N, b, .6) if snowy else b)
    return mat(f'p{color}{rough}{metal}{coat}{snowy}{bump}', f)
def glow(color, s): return mat(f'g{color}{s}', lambda N: N.out(N.n('Emission', Color=(*color, 1), Strength=s)))
def glass():
    def f(N): # lets light through without noise, reflects like real panes
        lp = N.n('LightPath'); fr = N.n('Fresnel', IOR=1.45); w = N.n('Bump', Strength=.05, Distance=.02, Height=N.noise(1.6, 1)); g = N.n('BsdfAnisotropic', Color=(1, 1, 1, 1), Roughness=.03, Normal=w.outputs[0]); t = N.n('BsdfTransparent', Color=(.93, .95, .94, 1))
        cam = N.m('MULTIPLY', N.m('MULTIPLY', fr.outputs[0], .65), lp.outputs['Is Camera Ray'], clamp=True)
        tc = N.n('UVMap'); s = N.n('SeparateXYZ', Vector=tc.outputs[0]); e = N.m('MINIMUM', N.m('MINIMUM', s.outputs[0], N.m('SUBTRACT', 1, s.outputs[0])), s.outputs[1]); fros = N.m('MULTIPLY', N.step(N.m('ADD', e, N.m('MULTIPLY', N.noise(9, 6, .7), .22)), .24, .1), .8)
        fb = N.n('MixShader', i0=.45, i1=N.n('BsdfTranslucent', Color=(.85, .92, 1, 1)), i2=N.n('BsdfDiffuse', Color=(.8, .87, .95, 1))); N.out(N.n('MixShader', i0=fros, i1=N.n('MixShader', i0=cam, i1=t, i2=g), i2=fb))
    return mat('glass', f)
def ice(): return mat('ice', lambda N: N.out(N.n('MixShader', i0=.45, i1=principled(N, Base_Color=(.75, .87, 1, 1), Roughness=.08, Specular_IOR_Level=.8), i2=N.n('BsdfTransparent', Color=(.85, .93, 1, 1)))))
SNOW = lambda: mat('snow', lambda N: N.out(snow_shader(N)))

class Build:
    """Boxes and quads grouped per material, in a local frame, turned into bevelled meshes."""
    def __init__(s, col, name): s.g = {}; s.M = Matrix(); s.col = col; s.name = name
    def _a(s, m, bevel): return s.g.setdefault((m.name, bevel), ([], [], [], m))
    def box(s, x0, x1, y0, y1, z0, z1, m, bevel=.008):
        V, F, U, _ = s._a(m, bevel); i = len(V); V += [s.M @ Vector((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]; f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        F += [tuple(i + k for k in (q if s.M.determinant() > 0 else q[::-1])) for q in f]; U += [(0, 0)] * 24
    def quad(s, p, m, uv=((0, 0), (1, 0), (1, 1), (0, 1))): V, F, U, _ = s._a(m, 0); i = len(V); V += [s.M @ Vector(q) for q in p]; F.append((i, i + 1, i + 2, i + 3)); U += list(uv)
    def mesh(s, verts, faces, m, bevel=0): V, F, U, _ = s._a(m, bevel); i = len(V); V += [s.M @ Vector(q) for q in verts]; F += [tuple(i + k for k in f) for f in faces]; U += [(0, 0)] * sum(map(len, faces))
    def finish(s):
        out = []
        for (n, bevel), (V, F, U, m) in s.g.items():
            me = bpy.data.meshes.new(f'{s.name}_{n}'); me.from_pydata(V, [], F); me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(U, 'f').ravel()); me.materials.append(m); o = bpy.data.objects.new(me.name, me); s.col.objects.link(o); out.append(o)
            if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'ANGLE'; b.harden_normals = True; me.shade_smooth()
        return out

_lib = {}
def lib(name, sub=None):
    """Loads a Poly Haven model once; returns {object name: object}."""
    if name not in _lib:
        with bpy.data.libraries.load(f'{A}/models/{name}/{name}.blend', link=False) as (a, b): b.objects = [n for n in a.objects if sub is None or any(q in n for q in sub)]
        _lib[name] = {o.name: o for o in b.objects if o and o.type == 'MESH'}
    return _lib[name]
def put(col, o, M):
    n = bpy.data.objects.new(o.name, o.data); n.matrix_world = M; col.objects.link(n)
    for m in o.modifiers:
        if m.type in ('SOLIDIFY', 'BEVEL', 'SUBSURF', 'WEIGHTED_NORMAL'): q = n.modifiers.new(m.name, m.type); [setattr(q, p.identifier, getattr(m, p.identifier)) for p in m.bl_rna.properties if not p.is_readonly and p.identifier not in ('name', 'type')]
    return n
def TRS(x, y, z, rz=0, s=1, rx=0, ry=0): S = Matrix.Diagonal((s, s, s, 1)) if not hasattr(s, '__len__') else Matrix.Diagonal((*s, 1)); return Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X') @ S

def snow_slab(col, M, w, d, h, res=.07, seed=0, over=.05, sag=.5):
    """A drifted layer of snow over a w x d ledge: thick in the middle, rolled lip, lumpy."""
    nx, ny = max(4, min(90, int((w + 2 * over) / res))), max(4, min(60, int((d + 2 * over) / res))); V, F = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / ny; x, y = (u - .5) * (w + 2 * over), (v - .5) * (d + 2 * over); p = M @ Vector((x, y, 0)); e = min(min(u, 1 - u) * (w + 2 * over), min(v, 1 - v) * (d + 2 * over)); r = min(1, e / max(.02, min(h * 1.2, .3))); prof = math.sqrt(max(0, 1 - (1 - r) ** 2))
            k = .72 + .55 * noise.noise(p * 1.3 + Vector((seed, 0, 0))) + .22 * noise.noise(p * 4.1); V.append((x, y, h * prof * max(.25, k) - (.03 + .05 * sag * max(0, noise.noise(p * 3))) * (1 - r)))
    for j in range(ny):
        for i in range(nx): a = j * (nx + 1) + i; F.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new('snowslab'); me.from_pydata(V, [], F); me.materials.append(SNOW()); me.shade_smooth(); o = bpy.data.objects.new('snowslab', me); o.matrix_world = M; col.objects.link(o); return o

class Merge:
    """Collects many small copies of low-poly parts and bakes them into one mesh per material set."""
    def __init__(s): s.g = {}
    def add(s, o, M): s.g.setdefault(o.data.name, (o.data, []))[1].append(np.array(M))
    def flush(s, col):
        for me, Ms in s.g.values():
            n, L, Fc = len(me.vertices), len(me.loops), len(me.polygons); v = np.empty(n * 3, 'f'); me.vertices.foreach_get('co', v); v = np.c_[v.reshape(-1, 3), np.ones(n)]; li = np.empty(L, 'i'); me.loops.foreach_get('vertex_index', li); ls = np.empty(Fc, 'i'); me.polygons.foreach_get('loop_start', ls); mi = np.empty(Fc, 'i'); me.polygons.foreach_get('material_index', mi); uv = np.empty(L * 2, 'f'); me.uv_layers[0].data.foreach_get('uv', uv)
            M = np.stack(Ms); K = len(M); out = bpy.data.meshes.new('merged_' + me.name); out.vertices.add(n * K); out.vertices.foreach_set('co', np.einsum('kij,vj->kvi', M, v)[..., :3].astype('f').ravel()); out.loops.add(L * K); out.loops.foreach_set('vertex_index', (li[None] + np.arange(K, dtype='i')[:, None] * n).ravel().astype('i')); out.polygons.add(Fc * K); out.polygons.foreach_set('loop_start', (ls[None] + np.arange(K, dtype='i')[:, None] * L).ravel().astype('i'))
            out.uv_layers.new(name=me.uv_layers[0].name).data.foreach_set('uv', np.tile(uv, K)); [out.materials.append(m) for m in me.materials]; out.polygons.foreach_set('material_index', np.tile(mi, K)); out.update(calc_edges=True); out.shade_smooth(); col.objects.link(bpy.data.objects.new(out.name, out))
        s.g = {}
MERGE = Merge()
