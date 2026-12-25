"""Render settings that cost less time for the same picture.
In other programs: import fast; fast.apply(scene, 'static') for the still town, fast.apply(scene, 'hero') for frames with the
sleigh in them. Call it after the scene is complete. Safe to call again with the other mode.

Measured on the old test street, 480x270 cut from the middle of a 1280x720 frame, 4 cores. Error is the RMS difference in 0-255
display values against 2 x 128 samples (the two halves differ by 5.7, so the reference itself is good to about 3).
Two different seeds at 12 samples differ by 8.4 from each other: that is the flicker a still wall would show from frame to frame.
  samples   path tracing s   error          also tried at 8 samples, against the same seed
  4         6                11.5           fast GI                  -35% time, picture 14% darker in red: no
  8         10-12            9.1            light tree off           -10% time, error 9.4 -> 11.4: no
  12        14-17            8.3            fewer bounces, 8 transparent layers, spatial splits: no gain in time
  24        27-33            6.9            faster denoise settings  no gain in time, error 0.3-0.5 worse
  960x540 enlarged: 16 samples 13 s, error 10.3, so worse than 12 full-size samples in the same time
  adaptive sampling at .03 stopped nothing at 24 samples; at .08-.1 with more samples it cost more than it gained"""
import bpy, numpy as np
EMITTER_LIMIT = 2000     # an emitting material on more triangles than this (counting copies) is no longer aimed at as a lamp
def emitters():
    """name -> number of emitting triangles in the scene, copies of a mesh and copies of a collection counted, modifiers not."""
    glow = set()
    for m in bpy.data.materials:
        for n in (m.node_tree.nodes if m.node_tree else ()):
            if n.type == 'EMISSION': glow.add(m.name)
            elif n.type == 'BSDF_PRINCIPLED':
                s, c = n.inputs['Emission Strength'], n.inputs['Emission Color']
                if (s.is_linked or s.default_value > 0) and (c.is_linked or max(c.default_value[:3]) > 0): glow.add(m.name)
    copies, tot = {}, {}    # counted on the plain data: asking for an evaluated scene would keep a second copy of the town in memory
    def walk(objs, k):
        for o in objs:
            if o.type == 'MESH': copies[o.data] = copies.get(o.data, 0) + k
            elif o.type in ('FONT', 'CURVE'):   # lettering and tubes have no triangles until rendered, then thousands each
                for m in o.data.materials:
                    if m and m.name in glow: tot[m.name] = tot.get(m.name, 0) + 3000 * k
            elif o.type == 'EMPTY' and o.instance_type == 'COLLECTION' and o.instance_collection: walk(o.instance_collection.all_objects, k)
    walk(bpy.context.scene.objects, 1)
    for d, k in copies.items():
        mats = [m.name if m else '' for m in d.materials]
        if not any(n in glow for n in mats): continue
        idx = np.zeros(len(d.polygons), 'i4'); num = np.zeros(len(d.polygons), 'i4'); d.polygons.foreach_get('material_index', idx); d.polygons.foreach_get('loop_total', num)
        for i, n in enumerate(mats):
            if n in glow: tot[n] = tot.get(n, 0) + int((num[np.minimum(idx, len(mats) - 1) == i] - 2).sum()) * k
    return tot
def quiet_emitters(limit=EMITTER_LIMIT, verbose=True):
    """Finely modelled glowing props (one lamp model here has 62,000 triangles and hangs in 55 places) each put every triangle in the
    light tree: seconds of rebuilding per frame, gigabytes, and samples wasted. They still glow and still light what bounced
    rays find; the real lamps beside them do the lighting."""
    hit = tri = 0
    for n, v in emitters().items():
        m = bpy.data.materials[n]
        if v > limit and m.cycles.emission_sampling != 'NONE':
            m.cycles.emission_sampling = 'NONE'; m.update_tag(); m.node_tree.update_tag()   # the tags make it count even after a first render
            hit += 1; tri += v
    if verbose and hit: print('fast: no longer aiming at', hit, 'glowing materials,', tri, 'triangles', flush=True)
def thin_fur(step=2, keep=1.):
    """Fewer segments per strand, and optionally fewer but proportionally wider strands (same covered area). Remembers the original."""
    for p in bpy.data.particles:
        if p.type != 'HAIR': continue
        if 'full' not in p: p['full'] = [float(p.rendered_child_count), p.root_radius, p.tip_radius]
        k, r, t = p['full']; p.render_step = step; p.rendered_child_count = max(1, round(k * keep)); w = k / p.rendered_child_count; p.root_radius, p.tip_radius = r * w, t * w
def far_bulbs(eye, near=40., power=1.):
    """Before each picture: tree bulbs beyond `near` metres from the camera grow with distance, equal light, so they stay about a pixel wide and do not boil."""
    from blocks.streetscape import BULB_STEPS, BULB_GROW; from math import log, dist
    for o in bpy.context.scene.objects:
        if 'bulbs_of' in o:
            i = min(max(round(power * log(max(dist(eye, o.matrix_world.translation) / near, 1)) / log(BULB_GROW)), 0), BULB_STEPS - 1); m = bpy.data.meshes[f"bulbs{o['bulbs_of']}_{i}"]
            if o.data != m: o.data = m
SAMPLES = dict(static=24, hero=12)
def apply(scene, mode='static', samples=None, textures='1024'):
    assert mode in SAMPLES, mode
    C, R = scene.cycles, scene.render; quiet_emitters(); thin_fur(2, 1. if mode == 'static' else .5)
    if textures: R.use_simplify = True; R.simplify_subdivision_render = 6; R.simplify_child_particles_render = 1.; C.texture_limit_render = textures   # memory: 2048 scans are finer than a pixel here
    C.samples = samples or SAMPLES[mode]; C.use_adaptive_sampling = False; C.use_light_tree = True; C.use_fast_gi = False
    C.max_bounces, C.diffuse_bounces, C.glossy_bounces, C.transmission_bounces, C.transparent_max_bounces = 6, 2, 2, 2, 20
    C.sample_clamp_indirect = 3; C.sample_clamp_direct = 0; C.caustics_reflective = C.caustics_refractive = False
    C.use_denoising = True; C.denoiser = 'OPENIMAGEDENOISE'; C.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; C.denoising_prefilter = 'ACCURATE'; C.denoising_quality = 'HIGH'
    C.debug_use_spatial_splits = False; R.use_persistent_data = True; R.use_motion_blur = False; scene.cycles_curves.shape = 'RIBBONS'
    if scene.camera and mode == 'static': scene.camera.data.dof.use_dof = False   # about 1 pixel of blur at this lens: add it from depth afterwards
    return C.samples
