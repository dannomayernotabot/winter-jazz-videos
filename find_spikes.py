"""Which sleigh pictures made by herolayer.even have a spike in their snow. Poses the real sleigh scene and builds the real ground, renders nothing (about 0.3 s a frame, 2 GB):
python3 find_spikes.py <repository> <work folder> first last
At the border of what a capture saw, _wide() mixes a height with the filler -1e6; a grid point with a share of it below about 0.001 passes the test z > -1e3 although it lies metres too low."""
import sys, os, glob; repo, work, f0, f1 = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); sys.path[:0] = [repo + '/blender', repo + '/scripts']
import bpy, numpy as np, film, herolayer as h, make_film as M, journey as J
bpy.ops.wm.open_mainfile(filepath=max(glob.glob(work + '/hero/*.blend'), key=os.path.getmtime)); C = bpy.context.scene; root = bpy.data.objects['ROOT']; root.rotation_mode = 'QUATERNION'; crest = glob.glob(work + '/crest/*.npz')
cf = {int(os.path.basename(p)[1:6]): p[:-4] for p in sorted(glob.glob(work + '/light/c*.npz'), key=os.path.getmtime)}; way = lambda f: J.at(f / 24)[1]; out = []
for f in range(f0, f1 + 1):
    a, b = max((k for k in cf if k <= f), default=None), min((k for k in cf if k > f), default=None)
    if a is None or b is None: print(f, 'no capture here'); continue
    crest and M.lay_snow(crest[0]); mix = (way(f) - way(a)) / max(way(b) - way(a), 1e-6); film.pose(C, f / 24); bpy.context.view_layer.update(); cap = h.load(cf[b if mix >= .5 else a]); up = float(root.matrix_world.translation.z - J.near(root.matrix_world.translation.y, root.matrix_world.translation.x)[0])
    o = h._wide(cap, root, 9 + 2 * min(max(up, 0), 9), J.near); n = len(o.data.vertices); v = np.empty(3 * n, 'f4'); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); d = v[:, 2] - J.near(v[:, 1], v[:, 0]); me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me); bad = d < -2
    if bad.any(): out.append(f); print('SPIKE', f, 'points', int(bad.sum()), 'deepest %.0f m' % -d.min(), 'flying height %.1f m' % up, flush=True)
print('SPIKES', out)
