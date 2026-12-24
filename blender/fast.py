"""Render settings that cost less time for the same picture.
In other programs: import fast; fast.apply(scene, 'static') for the still town, fast.apply(scene, 'hero') for frames with the
sleigh in them. Call it after the scene is complete. Safe to call again with the other mode."""
import bpy
EMITTER_LIMIT = 2000     # an emitting material on more triangles than this (counting copies) is no longer aimed at as a lamp
def emitters():
    """name -> number of emitting triangles in the scene, copies of a mesh and copies of a collection counted."""
    glow = set()
    for m in bpy.data.materials:
        for n in (m.node_tree.nodes if m.node_tree else ()):
            if n.type == 'EMISSION': glow.add(m.name)
            elif n.type == 'BSDF_PRINCIPLED':
                s, c = n.inputs['Emission Strength'], n.inputs['Emission Color']
                if (s.is_linked or s.default_value > 0) and (c.is_linked or max(c.default_value[:3]) > 0): glow.add(m.name)
    per, tot = {}, {}
    for i in bpy.context.evaluated_depsgraph_get().object_instances:
        o = i.object
        if o.type != 'MESH': continue
        d = o.data; k = d.as_pointer()
        if k not in per:
            c = {}; mats = [m.name if m else '' for m in d.materials]
            if any(n in glow for n in mats):
                if len(mats) == 1: c[mats[0]] = len(d.polygons)
                else:
                    for p in d.polygons: n = mats[min(p.material_index, len(mats) - 1)]; c[n] = c.get(n, 0) + 1
            per[k] = {n: v for n, v in c.items() if n in glow}
        for n, v in per[k].items(): tot[n] = tot.get(n, 0) + v
    return tot
def quiet_emitters(limit=EMITTER_LIMIT, verbose=True):
    """Finely modelled glowing props (one lamp model here has 62,000 triangles and hangs in 55 places) each put every triangle in the
    light tree: seconds of rebuilding per frame, gigabytes, and samples wasted. They still glow and still light what bounced
    rays find; the real lamps beside them do the lighting."""
    for n, v in emitters().items():
        m = bpy.data.materials[n]
        if v > limit and m.cycles.emission_sampling != 'NONE':
            m.cycles.emission_sampling = 'NONE'; m.update_tag(); m.node_tree.update_tag()   # the tags make it count even after a first render
            if verbose: print('fast: not aiming at', n, v, 'triangles', flush=True)
def thin_fur(step=2, keep=1.):
    """Fewer segments per strand, and optionally fewer but proportionally wider strands (same covered area). Remembers the original."""
    for p in bpy.data.particles:
        if p.type != 'HAIR': continue
        if 'full' not in p: p['full'] = [float(p.rendered_child_count), p.root_radius, p.tip_radius]
        k, r, t = p['full']; p.render_step = step; p.rendered_child_count = max(1, round(k * keep)); w = k / p.rendered_child_count; p.root_radius, p.tip_radius = r * w, t * w
SAMPLES = dict(static=24, hero=12)
def apply(scene, mode='static', samples=None):
    assert mode in SAMPLES, mode
    C, R = scene.cycles, scene.render; quiet_emitters(); thin_fur(2, 1. if mode == 'static' else .5)
    C.samples = samples or SAMPLES[mode]; C.use_adaptive_sampling = False; C.use_light_tree = True; C.use_fast_gi = False
    C.max_bounces, C.diffuse_bounces, C.glossy_bounces, C.transmission_bounces, C.transparent_max_bounces = 6, 2, 2, 2, 20
    C.sample_clamp_indirect = 3; C.sample_clamp_direct = 0; C.caustics_reflective = C.caustics_refractive = False
    C.use_denoising = True; C.denoiser = 'OPENIMAGEDENOISE'; C.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; C.denoising_prefilter = 'ACCURATE'; C.denoising_quality = 'HIGH'
    C.debug_use_spatial_splits = False; R.use_persistent_data = True; R.use_motion_blur = False; scene.cycles_curves.shape = 'RIBBONS'
    if scene.camera and mode == 'static': scene.camera.data.dof.use_dof = False   # about 1 pixel of blur at this lens: add it from depth afterwards
    return C.samples
def realize(scene, polys=3000, budget=6e6, verbose=True):
    """Gives every small shared mesh its own copy. Cycles puts unshared still meshes into one tight search tree, while thousands of
    overlapping shared copies must each be entered by every ray. Costs memory: about `budget` extra polygons at most.
    Collection copies (empties that repeat a block) are turned into real objects first."""
    n0 = len(scene.objects)
    for e in [o for o in scene.objects if o.type == 'EMPTY' and o.instance_type == 'COLLECTION' and o.instance_collection]:
        bpy.context.view_layer.update(); src = list(e.instance_collection.all_objects); c = bpy.data.collections.new(e.name + '_real'); scene.collection.children.link(c); M = {o: e.matrix_world @ o.matrix_world for o in src}
        for o in src:
            q = o.copy(); q.parent = None; q.matrix_world = M[o]; c.objects.link(q)
        bpy.data.objects.remove(e)
    by = {}
    for o in scene.objects:
        if o.type == 'MESH' and not o.modifiers and o.data.users > 1 and 0 < len(o.data.polygons) <= polys and not o.hide_render: by.setdefault(o.data.name, []).append(o)
    used = made = 0
    for os_ in sorted(by.values(), key=lambda q: len(q[0].data.polygons)):  # smallest meshes first: most copies per polygon spent
        k = len(os_[0].data.polygons) * len(os_)
        if used + k > budget: break
        used += k; made += len(os_)
        for o in os_[1:]: o.data = o.data.copy()
    if verbose: print('fast: own copies for', made, 'objects,', used, 'polygons; objects', n0, '->', len(scene.objects), flush=True)
