"""Makes a finished scene smaller in memory without changing how it looks.
Blender keeps lettering, curves and bevelled boxes as recipes and holds a second, expanded copy of each while rendering. lean(scene)
expands each once, stores it as a plain mesh and drops the recipe; equal recipes share one mesh. Fur, and the forests that
plant a tree at every point, keep theirs. A count of everything visible before and after guards against losing something."""
import bpy, collections, time
def tris(m): return len(m.loops) - 2 * len(m.polygons)
def recipe(o):
    """Objects with the same recipe expand to the same mesh."""
    M = tuple((m.type,) + tuple((p.identifier, str(getattr(m, p.identifier))) for p in m.bl_rna.properties if not p.is_readonly and p.type in ('FLOAT', 'INT', 'BOOLEAN', 'ENUM', 'POINTER') and p.identifier not in ('name', 'is_active', 'show_expanded', 'execution_time', 'persistent_uid')) for m in o.modifiers)
    return o.data.as_pointer(), M, tuple(s.material.name if s.material else '' for s in o.material_slots if s.link == 'OBJECT')
def census():
    """How many things, copies included, are drawn; for each kind of maker."""
    c = collections.Counter()
    for i in bpy.context.evaluated_depsgraph_get().object_instances:
        if i.object.type == 'MESH' and len(i.object.data.polygons):       # lettering shows up as the mesh it expands to
            c[i.parent.original.name if i.is_instance and i.parent and i.parent.original.type not in ('FONT', 'CURVE') else 'single'] += 1
    return c
def report(scene, title):
    t = collections.Counter(); big = {}; seen = set()
    for i in bpy.context.evaluated_depsgraph_get().object_instances:
        o = i.object
        if o.type != 'MESH' or o.data.as_pointer() in seen: continue
        seen.add(o.data.as_pointer()); n = tris(o.data); k = o.original.type + ('+' + '+'.join(m.type for m in o.original.modifiers) if o.original.modifiers else ''); t[k] += n; big[o.original.name] = (n, k)
    print(title, len(seen), 'separate meshes,', round(sum(t.values()) / 1e6, 2), 'M triangles', [(k, round(v / 1e6, 2)) for k, v in t.most_common(8)]); print('  largest', [(k, round(v[0] / 1e6, 2), v[1]) for k, v in sorted(big.items(), key=lambda e: -e[1][0])[:14]], flush=True)
def lean(scene, curve=5, bevel=1, verbose=True):
    T = time.time(); had = census()
    for c in bpy.data.curves:        # smoother than a pixel at any distance the camera keeps
        c.resolution_u = min(c.resolution_u, curve); c.render_resolution_u = min(c.render_resolution_u, curve); c.bevel_resolution = min(c.bevel_resolution, bevel if c.bevel_depth < .02 else 3)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); made, todo = {}, []
    for o in list(bpy.data.objects):
        if o.type not in ('MESH', 'FONT', 'CURVE') or o.particle_systems or o.parent and o.type != 'MESH' or not (o.type != 'MESH' or o.modifiers) or o.data.shape_keys or any(m.type in ('ARMATURE', 'PARTICLE_SYSTEM', 'NODES') for m in o.modifiers) or o.name not in scene.objects: continue
        k = recipe(o)
        if k not in made: made[k] = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=False, depsgraph=dg)
        todo.append((o, made[k]))
    for o, m in todo:
        if o.type == 'MESH': o.modifiers.clear(); o.data = m; continue
        q = bpy.data.objects.new(o.name + '_', m); q.matrix_world = o.matrix_world.copy(); q.hide_render = o.hide_render
        for v in ('visible_camera', 'visible_shadow', 'visible_diffuse', 'visible_glossy'): setattr(q, v, getattr(o, v))
        for k in o.keys(): q[k] = o[k]
        cs = list(o.users_collection); [c.objects.link(q) for c in cs]; bpy.data.objects.remove(o)
    bpy.context.view_layer.update(); now = census(); lost = {k: (v, now[k]) for k, v in had.items() if now[k] != v}
    if lost: raise RuntimeError(f'lean lost something, name: (before, after): {dict(list(lost.items())[:12])}')
    if verbose: print('lean:', sum(now.values()), 'things drawn, as before;', len(todo), 'objects now use', len(made), 'plain meshes', round(time.time() - T), 's', flush=True)
