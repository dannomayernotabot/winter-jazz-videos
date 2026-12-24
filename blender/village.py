"""Loads the exported village into Blender: meshes, materials, lights, sky, atmosphere."""
import bpy, json, math, numpy as np, os
from mathutils import Vector
KINDS = {0: 'plain', 1: 'ground', 2: 'brick', 3: 'clap', 4: 'board', 6: 'window', 7: 'sign', 8: 'snow'}
def conv(a): return np.stack([a[:, 0], -a[:, 2], a[:, 1]], 1)

def nodes(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    return m, nt, Net(nt)

class Net:
    """Tiny helper so shader graphs read like expressions."""
    def __init__(s, nt): s.nt = nt
    def n(s, t, props=None, **inp):
        n = s.nt.nodes.new('ShaderNode' + t)
        for k, v in (props or {}).items(): setattr(n, k, v)
        for k, v in inp.items(): s.set(n, k.replace('_', ' '), v)
        return n
    def set(s, n, key, v):
        sock = n.inputs[int(key[1:])] if key[0] == 'i' and key[1:].isdigit() else n.inputs[key]
        if isinstance(v, bpy.types.NodeSocket): s.nt.links.new(v, sock)
        elif isinstance(v, bpy.types.Node): s.nt.links.new(v.outputs[0], sock)
        else: sock.default_value = v
    def m(s, op, a, b=0.0, c=0.0, clamp=False): return s.n('Math', {'operation': op, 'use_clamp': clamp}, i0=a, i1=b, i2=c).outputs[0]
    def attr(s, name): return s.n('Attribute', {'attribute_name': name})
    def mix(s, f, a, b, blend='MIX'):
        n = s.nt.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = blend; n.clamp_factor = True
        for k, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket): s.nt.links.new(v, n.inputs[k])
            else: n.inputs[k].default_value = v if k == 0 or len(v) == 4 else (*v, 1)
        return n.outputs[2]
    def noise(s, scale, detail=4, rough=.55, vec=None, out=0):
        n = s.n('TexNoise', Scale=scale, Detail=detail, Roughness=rough)
        if vec is not None: s.set(n, 'Vector', vec)
        return n.outputs[out]
    def step(s, x, a, b): return s.n('MapRange', {'interpolation_type': 'SMOOTHSTEP'}, i0=x, i1=a, i2=b, i3=0.0, i4=1.0).outputs[0]
    def out(s, surf=None, vol=None, disp=None):
        o = s.nt.nodes.new('ShaderNodeOutputMaterial')
        for k, v in (('Surface', surf), ('Volume', vol), ('Displacement', disp)):
            if v is not None: s.nt.links.new(v.outputs[0] if isinstance(v, bpy.types.Node) else v, o.inputs[k])

def make_mesh(name, pos, nor, uv, col, em, aux, tri, mat):
    used, inv = np.unique(tri, return_inverse=True); tri = inv.reshape(-1, 3)
    me = bpy.data.meshes.new(name); n = len(used); t = len(tri)
    me.vertices.add(n); me.vertices.foreach_set('co', conv(pos[used]).astype('f').ravel())
    me.loops.add(t * 3); me.loops.foreach_set('vertex_index', tri.astype('i').ravel())
    me.polygons.add(t); me.polygons.foreach_set('loop_start', np.arange(0, t * 3, 3, dtype='i'))
    me.update(calc_edges=True)
    u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', uv[used][tri.ravel()].astype('f').ravel())
    a = me.attributes.new('albedo', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[col[used], np.ones(n)].astype('f').ravel())
    a = me.attributes.new('em', 'FLOAT', 'POINT'); a.data.foreach_set('value', em[used].astype('f'))
    a = me.attributes.new('aux', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', aux[used].astype('f').ravel())
    me.normals_split_custom_set_from_vertices(conv(nor[used]).astype('f'))
    o = bpy.data.objects.new(name, me); me.materials.append(mat); bpy.context.scene.collection.objects.link(o); return o

def load(d, mats):
    meta = json.load(open(d + '/meta.json')); objs = {}
    for b in meta['batches']:
        r = lambda k, w, t='f4': np.fromfile(f'{d}/{b}.{k}', t).reshape(-1, w) if w > 1 else np.fromfile(f'{d}/{b}.{k}', t)
        pos, nor, uv, col, kind, aux, idx = r('pos', 3), r('nor', 3), r('uv', 2), r('col', 3), r('kind', 2), r('aux', 4), r('idx', 3, 'u4')
        k = kind[idx[:, 0], 0].round().astype(int)
        for q in np.unique(k): objs[b + KINDS[q]] = make_mesh(f'{b}_{KINDS[q]}', pos, nor, uv, col, kind[:, 1], aux, idx[k == q], mats[KINDS[q]])
    return meta, objs
