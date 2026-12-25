"""Assembles the real town, the hill and the sleigh for one stretch of the journey and renders frames.
film.py build out.blend t0 t1 [W H spp]     builds only what the camera can see between t0 and t1 seconds
film.py render file.blend outdir frame[,frame...]     frames at 24 fps from the start of the film
film.py shoot outdir t0 t1 frame[,...] [W H spp]     both in one go, in one turn of the render lock
Building, driving and rendering all wait for the lock: two town scenes at once do not fit in memory."""
import sys, os, time, math, fcntl, warnings, importlib; warnings.filterwarnings('ignore'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy, journey as J; from mathutils import Vector, Matrix
def lock():
    if os.environ.get('HAVE_LOCK'): return           # the calling script holds it
    f = open('/tmp/blender-render.lock', 'w'); fcntl.flock(f, fcntl.LOCK_EX); return f
def mem(): return round(int(open('/proc/self/statm').read().split()[1]) * 4096 / 2 ** 30, 2)
BLOCKS = 'b900 b800l b800r b700 b500'.split()
def sky(S):
    import kit; from village import Net
    w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; nt = w.node_tree; N = Net(nt); bg = nt.nodes['Background']; im = bpy.data.images.load(kit.A + '/hdri/qwantani_dusk_2_puresky.hdr'); mp = N.n('Mapping', Vector=N.n('TexCoord').outputs['Generated']); mp.inputs['Rotation'].default_value[2] = 1.9; tx = N.n('TexEnvironment', {'image': im}, Vector=mp.outputs[0]); base = N.mix(1., tx.outputs[0], (.45, .62, 1.15, 1), 'MULTIPLY')
    g = N.n('TexCoord').outputs['Generated']; v = N.n('TexVoronoi', {'feature': 'F1'}, Vector=g, Scale=210.); st = N.m('MULTIPLY', N.step(v.outputs['Distance'], .075, .0), N.step(N.n('SeparateXYZ', Vector=g).outputs[2], .16, .5)); st = N.m('MULTIPLY', st, N.step(N.n('SeparateColor', i0=v.outputs['Color']).outputs[0], .5, 1.)); nt.links.new(N.mix(1., base, N.n('CombineColor', i0=st, i1=st, i2=st).outputs[0], 'ADD'), bg.inputs[0]); bg.inputs[1].default_value = .10; w.mist_settings.start = 0; w.mist_settings.depth = 400; w.mist_settings.falloff = 'LINEAR'
def build(t0, t1, W, H, spp):
    bpy.ops.wm.read_factory_settings(use_empty=True); import street, hero, kit, facade; from blocks import streetscape; S = bpy.context.scene; T = time.time(); say = lambda *a: print(f'[{time.time() - T:5.0f}s {mem()}GB]', *a, flush=True)
    def C(n): c = bpy.data.collections.new(n); S.collection.children.link(c); return c
    ts = np.linspace(t0, t1, 24); cam = np.array([J.camera(t)[0] for t in ts]); pos = np.array([J.at(t)[0] for t in ts]); road = np.abs(cam[:, 0]) < 14; ground = road.any(); y0, y1 = (cam[road, 1].min() - 14, cam[road, 1].max() + 135) if ground else (0, 0)
    tw = C('town'); n = 0
    for b in BLOCKS:
        m = importlib.import_module('blocks.' + b)
        for k, f in m.BUILDINGS.items():
            s = FRONT[k]; facade.F.lod = 0 if y0 < s < y1 else 1; f(tw, float(J.Z(s)) + .15); n += 1
    facade.F.lod = 0; say(n, 'buildings')
    st = C('streetscape'); streetscape.ground(st, 330, 1000, .14 if ground else .4, J.Z, J.trail)
    streetscape.dress(st, max(372, y0) if ground else 372, 940, J.Z); street.MERGE.flush(tw); say('streetscape')
    import terrain; te = C('terrain'); [getattr(terrain, f)(te) or say(f) for f in ('hill', 'forest', 'lights', 'jumps', 'river', 'town', 'mountains') if hasattr(terrain, f)]
    h = C('hero'); hero.team(h); root = bpy.data.objects.new('ROOT', None); h.objects.link(root); root.rotation_mode = 'QUATERNION'
    for o in list(h.objects):
        if o is not root and not o.parent: o.parent = root
    say('sleigh'); sky(S); c = bpy.data.cameras.new('c'); c.clip_end = 30000; c.dof.use_dof = True; c.dof.aperture_fstop = 3.2; co = bpy.data.objects.new('c', c); S.collection.objects.link(co); S.camera = co
    S.render.engine = 'CYCLES'; Y = S.cycles; Y.samples = spp; Y.use_adaptive_sampling = True; Y.adaptive_threshold = .03; Y.use_denoising = True; Y.denoiser = 'OPENIMAGEDENOISE'; Y.max_bounces = 6; Y.diffuse_bounces = 2; Y.glossy_bounces = 2; Y.transmission_bounces = 2; Y.transparent_max_bounces = 20; Y.sample_clamp_indirect = 3; Y.use_light_tree = True; Y.caustics_reflective = Y.caustics_refractive = False; S.render.use_persistent_data = True; S.cycles_curves.shape = 'RIBBONS'
    S.render.resolution_x, S.render.resolution_y = W, H; S.view_layers[0].use_pass_mist = True; im = S.render.image_settings; im.media_type = 'MULTI_LAYER_IMAGE'; im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '16'; im.exr_codec = 'DWAA'
def idle(t, k, on):
    """Slow head movements of a standing reindeer (neck, head angle); whole cycles in J.LOOP, so the resting shot repeats without a jump."""
    w = 2 * math.pi * (t - J.LOOP[0]) / (J.LOOP[1] - J.LOOP[0]); f = 1 + int(k * 97) % 3; dip = max(0, math.cos(w + k * 40)) ** 14; look = max(0, math.cos(w + k * 40 + 2.4)) ** 10
    return on * (.05 * math.sin(f * w + k * 25) - .42 * dip + .10 * look), on * (.06 * math.sin((f + 1) * w + k * 31) - .25 * dip + .12 * look)
def pose(S, t):
    import hero; p, yaw, pitch, roll, ph, air = J.sleigh(t); r = bpy.data.objects['ROOT']; r.location = p + np.array([0, 0, .015]); r.rotation_quaternion = (Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(pitch, 3, 'X') @ Matrix.Rotation(roll, 3, 'Y')).to_quaternion()
    for a in bpy.data.objects:
        if 'ph' in a: q = ph + a['ph']; go = J.gait(t); hero.set_pose(a, q, (1 + .25 * air) * go, idle(t, a['ph'], 1 - go)); a.location.z = .02 * go + .035 * go * math.sin(4 * math.pi * q + .6) + air * .10 * math.sin(t * 1.7 + a['ph'] * 9)
    c, l, f = J.camera(t); o = S.camera; o.location = c; o.rotation_euler = Vector(l - c).to_track_quat('-Z', 'Y').to_euler(); o.data.lens = f; o.data.dof.focus_distance = float(np.linalg.norm(p - c))
def frames(out, F):
    F = list(F); import fast; S = bpy.context.scene; fast.apply(S, 'hero'); S.cycles.debug_bvh_type = 'STATIC_BVH'; S.cycles.debug_use_compact_bvh = True; S.cycles.samples = int(os.environ.get('SPP', S.cycles.samples)); S.render.use_persistent_data = len(F) > 4; print('READY', mem(), 'GB', flush=True)
    for f in F: t = time.time(); pose(S, f / J.FPS); S.render.filepath = os.path.abspath(f'{out}/f{f:05d}.exr'); bpy.ops.render.render(write_still=True); print('FRAME', f, round(time.time() - t), 's', mem(), 'GB', flush=True)
# middle of each frontage along Lincoln, for sidewalk height and level of detail
FRONT = {'942': 396, '928': 420, '924': 431, '912': 443, '908': 452, '902': 462, '941': 391, '929': 411, '917': 431, '911': 450, '903': 462, '842': 501, '830': 516, '828': 528, '824': 536, '822': 544, '818': 551, '810': 563, '802': 578, '807': 578, '813': 563, '817': 551, '821': 544, '827': 536, '831': 524, '837': 513, '843': 505, '845': 497,
         '744': 614, '740': 621, '738': 629, '734': 637, '730': 652, '720': 670, '708': 689, '704': 697, 'tower': 687, '745': 616, '737': 632, '729': 647, '703': 677, '644': 730, '628': 760, '624': 776, '612': 796, '600': 811, '522': 886, 'lawn': 888, '635': 753, '617': 780, '601': 803, '555': 852, '521': 887, '501': 922}
if __name__ == '__main__':
    a = sys.argv[1:]; T0 = time.time()
    L = lock(); T0 = time.time()
    if a[0] == 'shoot': build(float(a[2]), float(a[3]), *([int(x) for x in a[5:8]] or [1280, 720, 24])); import lean; lean.lean(bpy.context.scene); bpy.data.orphans_purge(do_recursive=True); frames(a[1], map(int, a[4].split(',')))
    elif a[0] == 'build':
        q = [int(x) for x in a[4:7]] or [1280, 720, 24]; build(float(a[2]), float(a[3]), *q); import lean; lean.lean(bpy.context.scene); bpy.data.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[1]), compress=False); print('BUILT', round(time.time() - T0), 's', len(bpy.data.objects), 'objects', mem(), 'GB', flush=True)
    else:
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[1])); print('LOAD', round(time.time() - T0), 's', mem(), 'GB', flush=True); frames(a[2], map(int, a[3].split(',')))
