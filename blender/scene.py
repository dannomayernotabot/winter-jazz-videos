"""Assembles street + sleigh and renders frames of the loop.
usage: scene.py outdir W H samples frame[,frame...] total [y0 y1]   (y0 y1: only build that stretch, for tests)"""
import sys, os, time, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np; from mathutils import Vector, Matrix, noise
bpy.ops.wm.read_factory_settings(use_empty=True); import street, hero, kit; from village import Net
P = street.P
def mountains(col):
    V, F = [], []; n, m = 220, 60
    for j in range(m + 1):
        for i in range(n + 1):
            a = -1.25 + 2.5 * i / n; r = 700 + 1100 * (j / m); x, y = math.sin(a) * r, math.cos(a) * r; t = j / m; pk = math.exp(-((a + .12) / .24) ** 2) * 1.0 + .55 * math.exp(-((a - .5) / .3) ** 2) + .5 * math.exp(-((a + .8) / .35) ** 2) + .18
            h = 330 * pk * t ** 1.15 * (1 + .30 * noise.fractal(Vector((x, y, 0)) * .0035, 1, 2, 5)) + 26 * noise.fractal(Vector((x, y, 9)) * .012, 1, 2, 5) * t; V.append((x, y, h - 14))
    F = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)]
    def f(N):
        g = N.n('TexCoord').outputs['Object']; s = N.n('SeparateXYZ', Vector=g); f1 = N.noise(.05, 6, .7, g); fst = N.m('MULTIPLY', N.step(N.noise(.011, 5, .6, g), .40, .52), N.step(s.outputs[2], 330, 210)); tr = N.m('MULTIPLY', fst, N.step(f1, .34, .5))
        # floodlit ski runs winding down the main face
        an = N.m('ARCTAN2', s.outputs[0], s.outputs[1]); wob = N.m('ADD', an, N.m('MULTIPLY', N.m('SINE', N.m('MULTIPLY', s.outputs[2], .03)), .012)); run = None
        for c, w in ((-.17, .011), (-.115, .008), (-.05, .010), (-.215, .006)): q = N.step(N.m('ABSOLUTE', N.m('SUBTRACT', wob, c)), w, w * .55); run = q if run is None else N.m('MAXIMUM', run, q)
        run = N.m('MULTIPLY', run, N.m('MULTIPLY', N.step(s.outputs[2], 235, 200), N.step(s.outputs[2], 6, 20))); c = N.mix(tr, (.42, .48, .6, 1), (.012, .03, .035, 1)); c = N.mix(run, c, (.9, .9, .92, 1)); pools = N.m('ADD', .35, N.m('MULTIPLY', N.step(N.noise(.09, 2, .5, g), .42, .68), 1.1))
        b = kit.principled(N, Base_Color=c, Roughness=.9, Emission_Color=(1, .82, .56, 1), Emission_Strength=N.m('MULTIPLY', run, N.m('MULTIPLY', pools, .16))); N.out(b)
    me = bpy.data.meshes.new('mtn'); me.from_pydata(V, [], F); me.materials.append(kit.mat('mtn', f)); me.materials[0].cycles.emission_sampling = 'NONE'; me.shade_smooth(); o = bpy.data.objects.new('mtn', me); col.objects.link(o); return o

def setup(W, H, spp, only=None, density=1.0):
    S = bpy.context.scene; c = street.block(only=only); S.collection.children.link(c)
    if not only:
        for k in (-1, 1, 2): e = bpy.data.objects.new('rep', None); e.instance_type = 'COLLECTION'; e.instance_collection = c; e.location = (0, P * k, 0); S.collection.objects.link(e)
    h = bpy.data.collections.new('hero'); S.collection.children.link(h); deer = hero.team(h, density=density); root = bpy.data.objects.new('root', None); h.objects.link(root)
    for o in list(h.objects):
        if o is not root and not o.parent: o.parent = root
    far = bpy.data.collections.new('far'); S.collection.children.link(far); mt = mountains(far)
    w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; nt = w.node_tree; N = Net(nt); bg = nt.nodes['Background']; im = bpy.data.images.load(kit.A + '/hdri/qwantani_dusk_2_puresky.hdr'); mp = N.n('Mapping', Vector=N.n('TexCoord').outputs['Generated']); mp.inputs['Rotation'].default_value[2] = 1.9; tx = N.n('TexEnvironment', {'image': im}, Vector=mp.outputs[0]); nt.links.new(N.mix(1., tx.outputs[0], (.45, .62, 1.15, 1), 'MULTIPLY'), bg.inputs[0]); bg.inputs[1].default_value = .10; w.mist_settings.start = 0; w.mist_settings.depth = 400; w.mist_settings.falloff = 'LINEAR'
    cam = bpy.data.cameras.new('c'); cam.lens = 29; cam.clip_end = 5000; cam.dof.use_dof = True; cam.dof.aperture_fstop = 3.2; co = bpy.data.objects.new('c', cam); S.collection.objects.link(co); S.camera = co
    S.render.engine = 'CYCLES'; C = S.cycles; C.samples = spp; C.use_adaptive_sampling = True; C.adaptive_threshold = .03; C.use_denoising = True; C.denoiser = 'OPENIMAGEDENOISE'; C.max_bounces = 6; C.diffuse_bounces = 2; C.glossy_bounces = 2; C.transmission_bounces = 2; C.transparent_max_bounces = 20; C.sample_clamp_indirect = 3; C.sample_clamp_direct = 0; C.use_light_tree = True; C.caustics_reflective = C.caustics_refractive = False; S.render.use_persistent_data = True; S.cycles_curves.shape = 'RIBBONS'
    S.render.resolution_x, S.render.resolution_y = W, H; S.view_layers[0].use_pass_mist = True; im = S.render.image_settings; im.media_type = 'MULTI_LAYER_IMAGE'; im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '16'; im.exr_codec = 'DWAA'
    return dict(S=S, root=root, deer=deer, cam=co, mt=mt)
STEPS = 38  # trot cycles per loop
def campos(u):
    """u in [0,1): one trip along the block. Everything here is periodic so the loop closes."""
    y = P * u; s = lambda k, p=0: math.sin(2 * math.pi * (k * u + p)); sx = .22 * s(1, .1); return y, sx, Vector((sx * .5 + 1.05 + .75 * s(1, .3), y - 7.0 - .5 * s(1, .55), 3.15 + .2 * s(2, .2))), Vector((sx * .6 - .1 + .35 * s(1, .6), y + 5.0, 1.35 + .08 * s(2)))
def frame(X, u):
    y, sx, c, t = campos(u); r = X['root']; r.location = (sx, y, .015 + .012 * math.sin(2 * math.pi * 31 * u)); r.rotation_euler = (.006 * math.sin(2 * math.pi * 23 * u), .008 * math.sin(2 * math.pi * 17 * u + 1), -.22 * math.cos(2 * math.pi * (u + .1)) * .066)
    for a in X['deer']: ph = STEPS * u + a['ph']; hero.set_pose(a, ph); a.location.z = .02 + .035 * math.sin(4 * math.pi * ph + .6)
    X['cam'].location = c; X['cam'].rotation_euler = (t - c).to_track_quat('-Z', 'Y').to_euler(); X['cam'].data.dof.focus_distance = 7.6; X['mt'].location.y = y
def mem(): return round(int(open('/proc/self/statm').read().split()[1]) * 4096 / 2 ** 30, 2)
if __name__ == '__main__':  # scene.py build file.blend W H samples [y0 y1]  |  scene.py render file.blend outdir frames total
    a = sys.argv[1:]; t0 = time.time()
    if a[0] == 'build':
        X = setup(int(a[2]), int(a[3]), int(a[4]), tuple(map(float, a[5:7])) if len(a) > 6 else None)
        for o in list(bpy.data.objects):
            if not o.users: bpy.data.objects.remove(o)
        X['root'].name = 'ROOT'; X['mt'].name = 'MTN'; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[1]), compress=False); print('BUILD', round(time.time() - t0, 1), 's', len(bpy.data.objects), 'objects', mem(), 'GB', flush=True)
    else:
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[1])); S = bpy.context.scene; X = dict(S=S, root=bpy.data.objects['ROOT'], mt=bpy.data.objects['MTN'], cam=S.camera, deer=[o for o in bpy.data.objects if 'ph' in o]); print('LOAD', round(time.time() - t0, 1), mem(), 'GB', flush=True)
        for f in map(int, a[3].split(',')): t0 = time.time(); frame(X, f / int(a[4])); S.render.filepath = f'{a[2]}/f{f:05d}.exr'; bpy.ops.render.render(write_still=True); print('FRAME', f, round(time.time() - t0, 1), 's', mem(), 'GB', flush=True)
