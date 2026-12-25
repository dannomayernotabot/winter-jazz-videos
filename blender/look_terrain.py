"""Test stills of the land. usage: look_terrain.py outprefix parts=hill,forest,... views=face,street,... [spp=14] [W=768] [H=512] [blocks=0] [haze=9000]
Views are named below, tNN = the film camera at second NN, or given as cam:s;x;z/tgt:s;x;z/lens (several get x0, x1 ...). One render at a time across processes, through the shared lock."""
import sys, os, time, fcntl, warnings; warnings.filterwarnings('ignore'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
out = sys.argv[1]; o = dict(a.split('=', 1) for a in sys.argv[2:]); T0 = time.time(); say = lambda *a: print(f'[{time.time() - T0:4.0f}s {int(open("/proc/self/statm").read().split()[1]) * 4096 / 2 ** 30:.2f}GB]', *a, flush=True)
dry = o.get('views') == 'none'   # build only, no render, no lock
if not dry: lk = open('/tmp/blender-render.lock', 'w'); fcntl.flock(lk, fcntl.LOCK_EX)
T0 = time.time()
import bpy, numpy as np, importlib; from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True); import terrain as te; S = bpy.context.scene
VIEWS = dict(street=((420, 1, 'Z+5'), (900, -90, 60), 29), river=((935, 95, 30), (640, 520, 45), 27), rodeo=((800, 320, 34), (620, 610, 50), 28), face=((655, 440, 30), (610, 700, 100), 27), top=((585, 890, 175), (720, 0, 10), 26), bridge=((965, 60, 26), (935, 200, -4), 28), jump=((560, 520, 48), (470, 580, 40), 32), town=((420, 330, 60), (760, -200, 0), 28), back=((640, 640, 85), (640, 100, 0), 26), low=((700, 420, 8), (600, 620, 60), 26), lodge=((640, 395, 9), (580, 430, 4), 30), kline=((475, 400, 14), (462, 600, 36), 32), oak=((560, -150, 22), (760, -260, 5), 28), side8=((597, -6, 3), (597, 60, 3.5), 28), side7=((714, 6, 4.5), (714, -60, 4), 28), werner=((420, 1, 'Z+12'), (8900, -2270, 1100), 60))
def col(n): c = bpy.data.collections.new(n); S.collection.children.link(c); return c
for p in o.get('parts', 'hill,forest,lights,jumps,river,town,mountains').split(','): say(p, getattr(te, p)(col(p)))
if o.get('blocks', '0') != '0':
    import film, facade, street, kit; tw = col('blocks'); facade.F.lod = 1
    for b in o['blocks'].split(','):
        m = importlib.import_module('blocks.' + b)
        for k, f in m.BUILDINGS.items(): f(tw, float(te.Z(film.FRONT.get(k, 888))) + .15)
    street.MERGE.flush(tw); say('blocks')
if o.get('street', '1') != '0':   # stand-in for the detailed avenue ground; street=2 builds the real one, coarse
    if o.get('street') == '2': from blocks import streetscape; streetscape.ground(col('st'), 330, 1000, .4, te.Z)
    else: s = np.unique(np.r_[np.arange(330, 1001, 5.), *[(c - 7.4, c - 7, c + 7, c + 7.4) for c in te.CROSS]]); te.sheet(col('st'), 'st', s, np.array([-72., -40, -14, -9, -8.6, 8.6, 9, 14, 40, 74]), te.snowfield(), h=lambda a, b: te.Z(a) + np.where((abs(b) > 8.8) & (np.abs(a[..., None] - np.array(te.CROSS)).min(-1) > 7.2), .2, 0), attrs=lambda a, b: dict(gr=0 * a, ac=a, al=b), skirt=.1)
if dry: sys.exit()
import film; film.sky(S); S.world.mist_settings.depth = 20000; bpy.data.worlds['w'].node_tree.nodes['Background'].inputs[1].default_value = float(o.get('sky', .10))
c = bpy.data.cameras.new('c'); c.clip_end = 30000; co = bpy.data.objects.new('c', c); S.collection.objects.link(co); S.camera = co; S.render.engine = 'CYCLES'; C = S.cycles; C.samples = int(o.get('spp', 14)); C.use_adaptive_sampling = True; C.adaptive_threshold = .04; C.use_denoising = True; C.denoiser = 'OPENIMAGEDENOISE'; C.max_bounces = 5; C.diffuse_bounces = 2; C.glossy_bounces = 2; C.sample_clamp_indirect = 3; C.use_light_tree = True; C.caustics_reflective = C.caustics_refractive = False; S.render.use_persistent_data = True
S.render.resolution_x, S.render.resolution_y = int(o.get('W', 768)), int(o.get('H', 512)); S.view_layers[0].use_pass_mist = True; im = S.render.image_settings; im.media_type = 'MULTI_LAYER_IMAGE'; im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '16'
def finish(src, dst):
    import OpenEXR; from grade import agx; from scipy.ndimage import gaussian_filter as G; from PIL import Image
    ch = {f"{p.header.get('name', '')}|{k}": v.pixels.astype('f4') for p in OpenEXR.File(src).parts for k, v in p.channels.items()}; q = {k: v for k, v in ch.items() if 'Combined' in k}; a = next(iter(q.values())); img = a[..., :3] if a.ndim == 3 else np.stack([next(v for k, v in q.items() if k.endswith(e)) for e in 'RGB'], -1); h = img.shape[0]; hot = np.minimum(img, 30); hot = hot * np.clip((hot.max(-1, keepdims=True) - .8) / 1.2, 0, 1); img = img + sum(w * G(hot, (h * r, h * r, 0)) for r, w in ((.0025, .16), (.008, .10), (.025, .065), (.07, .04))); x = agx(img * 2 ** .75); x = x + .55 * (x - .5) * (1 - np.abs(2 * x - 1)); l = x.mean(-1, keepdims=True); Image.fromarray((np.clip(l + (x - l) * 1.22, 0, 1) * 255).astype('u1')).save(dst)
for v in o.get('views', 'street,river,face,top').split(','):
    if v[0] == 't' and v[1:].isdigit(): import journey as J; a, b, lens = J.camera(float(v[1:])); cam, tgt = (a[1], a[0], a[2]), (b[1], b[0], b[2])
    elif ':' in v: a = v.split('/'); cam, tgt = (tuple(map(float, e.split(':')[1].split(';'))) for e in a[:2]); lens = float(a[2])
    else: cam, tgt, lens = VIEWS[v]
    f = lambda q: Vector((q[1], q[0], float(te.Z(q[0])) + float(q[2][2:]) if isinstance(q[2], str) else q[2])); co.location = f(cam); co.rotation_euler = (f(tgt) - f(cam)).to_track_quat('-Z', 'Y').to_euler(); c.lens = lens; n = v if ':' not in v else f'x{int(cam[0])}_{int(cam[1])}'; S.render.filepath = f'{out}_{n}.exr'; bpy.ops.render.render(write_still=True); finish(f'{out}_{n}.exr', f'{out}_{n}.png'); os.remove(f'{out}_{n}.exr'); say('OK', f'{out}_{n}.png')
