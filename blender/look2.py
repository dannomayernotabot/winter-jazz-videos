"""Test still of real buildings on a bare snowy street.
usage: look2.py out.png module:key[,key...] [spp=14] [W=768] [H=512] [cam=s,x,z] [tgt=s,x,z] [lens=35]   (default: frontal view fitted to the buildings)
Runs one at a time across processes through a lock, because memory is limited."""
import sys, os, time, math, fcntl, warnings; warnings.filterwarnings('ignore'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
lk = open('/tmp/blender-render.lock', 'w'); fcntl.flock(lk, fcntl.LOCK_EX); T0 = time.time()
import bpy, importlib, subprocess; from mathutils import Vector, Matrix
bpy.ops.wm.read_factory_settings(use_empty=True); import facade, street, kit; from village import Net
out, spec = sys.argv[1:3]; o = dict(a.split('=') for a in sys.argv[3:]); mod, keys = spec.split(':'); m = importlib.import_module('blocks.' + mod); S = bpy.context.scene; col = bpy.data.collections.new('b'); S.collection.children.link(col); names = list(m.BUILDINGS) if keys == 'all' else keys.split(',')
for k in names: m.BUILDINGS[k](col, .15)
street.MERGE.flush(col); P = [q.matrix_world @ Vector(c) for q in col.objects if q.type == 'MESH' for c in q.bound_box]; side = 1 if sum(p.x for p in P) > 0 else -1; y0, y1 = min(p.y for p in P if abs(p.x) < 20), max(p.y for p in P if abs(p.x) < 20); h = max(p.z for p in P); fx = min(abs(p.x) for p in P)
g = kit.Build(col, 'g'); g.box(-70, 70, y0 - 60, y1 + 60, -.3, .15, kit.SNOW(), 0); g.finish()
for i in range(int((y1 - y0) / 9) + 2): y = y0 + i * 9 - 1; street.light(col, Vector((side * (fx - 3.6), y, 4.2)), 420, .12, (1, .6, .28), 'POINT')
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; nt = w.node_tree; N = Net(nt); bg = nt.nodes['Background']; im = bpy.data.images.load(kit.A + '/hdri/qwantani_dusk_2_puresky.hdr'); mp = N.n('Mapping', Vector=N.n('TexCoord').outputs['Generated']); mp.inputs['Rotation'].default_value[2] = 1.9; tx = N.n('TexEnvironment', {'image': im}, Vector=mp.outputs[0]); nt.links.new(N.mix(1., tx.outputs[0], (.45, .62, 1.15, 1), 'MULTIPLY'), bg.inputs[0]); bg.inputs[1].default_value = float(o.get('sky', .16))
W, H = int(o.get('W', 768)), int(o.get('H', 512)); lens = float(o.get('lens', 35)); cam = bpy.data.cameras.new('c'); cam.lens = lens; cam.clip_end = 3000; co = bpy.data.objects.new('c', cam); S.collection.objects.link(co); S.camera = co; v = lambda k: (lambda s, x, z: Vector((x, s, z)))(*map(float, o[k].split(',')))
if 'cam' in o: c, t = v('cam'), v('tgt')
else: d = max((y1 - y0) * 1.12 * lens / 36, h * 1.15 * lens / 36 * W / H); c, t = Vector((side * (fx - d), (y0 + y1) / 2, 2.6)), Vector((side * fx, (y0 + y1) / 2, h * .47))
co.location = c; co.rotation_euler = (t - c).to_track_quat('-Z', 'Y').to_euler()
S.render.engine = 'CYCLES'; C = S.cycles; C.samples = int(o.get('spp', 14)); C.use_adaptive_sampling = True; C.adaptive_threshold = .04; C.use_denoising = True; C.denoiser = 'OPENIMAGEDENOISE'; C.max_bounces = 5; C.diffuse_bounces = 2; C.glossy_bounces = 2; C.transmission_bounces = 2; C.transparent_max_bounces = 16; C.sample_clamp_indirect = 3; C.use_light_tree = True; C.caustics_reflective = C.caustics_refractive = False
S.render.resolution_x, S.render.resolution_y = W, H; S.view_layers[0].use_pass_mist = True; S.world.mist_settings.depth = 400; im = S.render.image_settings; im.media_type = 'MULTI_LAYER_IMAGE'; im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '16'; ex = os.path.abspath(out) + '.exr'; S.render.filepath = ex; bpy.ops.render.render(write_still=True)
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'grade.py'), ex, out, '0', '1'], check=True); os.remove(ex); print('OK', out, round(time.time() - T0), 's', len(bpy.data.objects), 'objects', round(int(open('/proc/self/statm').read().split()[1]) * 4096 / 2 ** 30, 1), 'GB', 'extent s', round(y0, 1), round(y1, 1), 'h', round(h, 1))
