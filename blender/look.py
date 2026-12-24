"""Look test: renders one still. usage: look.py out.png W H samples camx camy camz tx ty tz [y0 y1]"""
import sys, os, time, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy; from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True); import street, kit; from village import Net
a = sys.argv[1:]; t0 = time.time(); S = bpy.context.scene; only = tuple(map(float, a[10:12])) if len(a) > 11 else None
c = street.block(only=only); S.collection.children.link(c)
if not only:
    for k in (1, 2): e = bpy.data.objects.new('rep', None); e.instance_type = 'COLLECTION'; e.instance_collection = c; e.location = (0, street.P * k, 0); S.collection.objects.link(e)
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; nt = w.node_tree; N = Net(nt); bg = nt.nodes['Background']; im = bpy.data.images.load(kit.A + '/hdri/qwantani_dusk_2_puresky.hdr'); tx = N.n('TexEnvironment', {'image': im}); g = N.mix(1.0, tx.outputs[0], (.42, .62, 1.25, 1), 'MULTIPLY'); nt.links.new(g, bg.inputs[0]); bg.inputs[1].default_value = .16
cam = bpy.data.cameras.new('c'); cam.lens = 30; co = bpy.data.objects.new('c', cam); S.collection.objects.link(co); S.camera = co; co.location = tuple(map(float, a[4:7])); co.rotation_euler = (Vector(tuple(map(float, a[7:10]))) - co.location).to_track_quat('-Z', 'Y').to_euler()
S.render.engine = 'CYCLES'; C = S.cycles; C.samples = int(a[3]); C.use_denoising = True; C.denoiser = 'OPENIMAGEDENOISE'; C.max_bounces = 6; C.diffuse_bounces = 2; C.glossy_bounces = 2; C.transparent_max_bounces = 24; C.sample_clamp_indirect = 4; C.use_light_tree = True; C.caustics_reflective = C.caustics_refractive = False
S.render.resolution_x, S.render.resolution_y = int(a[1]), int(a[2]); S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = .6; S.render.filepath = a[0]; print('BUILD', round(time.time() - t0, 1), len(bpy.data.objects), flush=True); t0 = time.time(); bpy.ops.render.render(write_still=True); print('RENDER', round(time.time() - t0, 1), flush=True)
