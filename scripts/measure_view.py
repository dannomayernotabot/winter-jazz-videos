"""Measures when each detailed quarter is in the picture, for VIEW and CLOSE in blender/film.py. Run it again whenever journey.py's route or camera changes.
measure_view.py [step=1] [size=320x180] [all=FILE.blend] [t0=0] [t1=end]     about 8 minutes to build the whole town, then 1 to 2 s a picture; 12.5 GB; takes the render lock
Builds the scene with every quarter in it (kept as build/view_all.blend; delete that after a change to the town), looks along the camera's way without light or sleigh and
counts whose pixels they are. Prints one line per picture, then the two lines to compare with film.py. A quarter counts from ONE pixel on; MARGIN seconds are added at
both ends, because lamps shine a little beyond the picture's edge and pictures between two steps may show a corner. A quarter is 'close' where some of it is nearer than NEAR metres."""
import sys, os, time, subprocess; R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B = R + '/blender'; sys.path.insert(0, B)
OF = dict(town='lincoln', streetscape='lincoln', aspen='aspen', home='home', oldtown='oldtown', valley='valley'); MARGIN = 2.; NEAR = dict(aspen=140, oldtown=170, valley=90); GAP = 8.
def spans(ts, step, end):
    """Seconds seen -> [(from, to)], with the margin; short gaps are closed, since loading a quarter twice is worse than keeping it"""
    out = []
    for t in ts:
        a, b = max(0, t - step - MARGIN), t + step + MARGIN
        if out and a - out[-1][1] < GAP: out[-1][1] = b
        else: out.append([a, b])
    return [(round(a), 999 if b >= end > 240 else round(b)) for a, b in out]
def look(path, step, size, t0, t1):
    import bpy, numpy as np, OpenEXR, film, fast, journey as J; from mathutils import Vector
    L = film.lock(); bpy.ops.wm.open_mainfile(filepath=path); S = bpy.context.scene; names = ['']; W, H = map(int, size.split('x')); tmp = f'{R}/build/view_{os.getpid()}.exr'
    for c in OF:
        for o in list(bpy.data.collections[c].all_objects):
            if OF[c] not in names: names.append(OF[c])
            o.pass_index = names.index(OF[c])
    fast.apply(S, 'hero'); C = S.cycles; C.debug_bvh_type = 'STATIC_BVH'; C.debug_use_compact_bvh = True; C.samples = 1; C.use_adaptive_sampling = False; C.use_denoising = False; C.max_bounces = 0; C.pixel_filter_type = 'BOX'; S.render.resolution_x, S.render.resolution_y = W, H; S.camera.data.dof.use_dof = False; V = S.view_layers[0]; V.use_pass_object_index = V.use_pass_z = True
    for o in list(bpy.data.collections['hero'].all_objects): o.hide_render = True          # the sleigh stands in front of things that the still pictures show. A copy of the list: Blender rebuilds all_objects when an object is hidden, and going on in the old one crashed
    end = J.FRAMES / J.FPS; t1 = end = min(t1, end); seen, near = {}, {}
    for t in np.arange(t0, t1 + 1e-6, step):
        c, l, f = J.camera(t); o = S.camera; o.location = c; o.rotation_euler = Vector(l - c).to_track_quat('-Z', 'Y').to_euler(); o.data.lens = f; S.render.filepath = tmp; bpy.ops.render.render(write_still=True)
        ch = {q: v for p in OpenEXR.File(tmp, separate_channels=True).parts for q, v in p.channels.items()}; k = np.round(next(v for q, v in ch.items() if 'index' in q.lower()).pixels).astype(int); z = next(v for q, v in ch.items() if 'depth' in q.lower() or q.endswith('.Z')).pixels; say = []
        for i in range(1, len(names)):
            q = (k == i) & (z < 1e6)
            if q.any(): n = names[i]; m = float(z[q].min()); seen.setdefault(n, []).append(float(t)); say.append(f'{n} {q.sum()} px from {m:.0f} m'); m < NEAR.get(n, 0) and near.setdefault(n, []).append(float(t))
        print(f'{t:6.1f}', ', '.join(say) or 'none of them', flush=True)
    os.remove(tmp); print('VIEW = dict(' + ', '.join(f'{n}={spans(seen.get(n, []), step, end)}' for n in dict.fromkeys(OF.values())) + ')'); print('CLOSE = dict(' + ', '.join(f'{n}={spans(near.get(n, []), step, end)}' for n in NEAR) + ')')
if __name__ == '__main__':
    o = dict(q.split('=') for q in sys.argv[1:]); p = os.path.abspath(o.get('all', R + '/build/view_all.blend')); T = time.time()
    if not os.path.exists(p): subprocess.run([sys.executable, 'film.py', 'build', p + '.part.blend', '0', '999', '1280', '720', '24'], cwd=B, check=True, env=dict(os.environ, PARTS='lincoln aspen home oldtown valley')); os.replace(p + '.part.blend', p)
    look(p, float(o.get('step', 1)), o.get('size', '320x180'), float(o.get('t0', 0)), float(o.get('t1', 1e9))); print('took', round(time.time() - T), 's')
