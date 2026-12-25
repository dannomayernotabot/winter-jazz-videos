"""End-to-end test of the fast way to make the film, against frames rendered directly, on the old test street (build/scene.blend).
Keys of the still town (keys.py) -> frames between them (warp.py) -> sleigh laid over (herolayer.py), 25 consecutive frames at 5.4 m/s.
fastfilm_test.py town  DIR [W H]    keys, two light captures, poses (repeat until it says TOWN COMPLETE)
fastfilm_test.py strip DIR          the sleigh alone, and the captures finished
fastfilm_test.py hero  DIR [W H] [i,...]     sleigh layers for test frames i (default: all 25)
fastfilm_test.py truth DIR [W H] i[,...] [spp=64]      the same frames rendered directly, town and sleigh together
fastfilm_test.py comp  DIR [W H]    puts the frames together (no Blender), prints errors against the direct frames, writes pictures
Every Blender stage takes the render lock, keeps what is finished and begins nothing new after LIMIT seconds (default 200), so repeat it until done."""
import sys, os, time, json, math, fcntl, glob; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
SRC = os.path.join(HERE, '..', 'build', 'scene.blend'); BLOCK = 96.; Y0 = float(os.environ.get('START', 58)); STEP = 5.4 / 24; N = 25; KEYS = (0., 2., 4., 6.); CAPS = (-1., 7.); TROT = 38; LIMIT = float(os.environ.get('LIMIT', 200))
def cam(m, W, H):
    """camera of the old scene when the sleigh is m metres into the test"""
    from keys import look
    u = (Y0 + m) / BLOCK; s = lambda k, p=0: math.sin(2 * math.pi * (k * u + p)); sx = .22 * s(1, .1); y = Y0 + m
    return look((sx * .5 + 1.05 + .75 * s(1, .3), y - 7. - .5 * s(1, .55), 3.15 + .2 * s(2, .2)), (sx * .6 - .1 + .35 * s(1, .6), y + 5., 1.35 + .08 * s(2)), 29, W, H)
def lock():
    if os.environ.get('HAVE_LOCK'): return           # the calling script holds it
    f = open('/tmp/blender-render.lock', 'w'); fcntl.flock(f, fcntl.LOCK_EX); return f
def mem(k): return round(int([l for l in open('/proc/self/status') if k in l][0].split()[1]) / 2 ** 20, 1)
def place(m):
    """Puts sleigh and team where they are after m metres. Bone angles come from hero.py once and are then kept in poses.json: that file is still being worked on."""
    import bpy; from mathutils import Quaternion
    u = (Y0 + m) / BLOCK; w = 2 * math.pi; r = bpy.data.objects['ROOT']; r.location = (.22 * math.sin(w * (u + .1)), Y0 + m, .015 + .012 * math.sin(w * 31 * u)); r.rotation_euler = (.006 * math.sin(w * 23 * u), .008 * math.sin(w * 17 * u + 1), -.22 * math.cos(w * (u + .1)) * .066); k = f'{m:.4f}'
    f = DIR + '/poses.json'; A = json.load(open(f)) if os.path.exists(f) else {}
    if k not in A:
        import hero; A[k] = {}
        for a in [o for o in bpy.data.objects if 'ph' in o]: ph = TROT * u + a['ph']; hero.set_pose(a, ph); A[k][a.name] = [.02 + .035 * math.sin(4 * math.pi * ph + .6), {b.name: list(b.rotation_quaternion) for b in a.pose.bones if b.rotation_mode == 'QUATERNION'}]
        json.dump(A, open(f + '.tmp', 'w')); os.replace(f + '.tmp', f)
    for n, (z, B) in A[k].items():
        a = bpy.data.objects[n]; a.location.z = z
        for b, q in B.items(): a.pose.bones[b].rotation_mode = 'QUATERNION'; a.pose.bones[b].rotation_quaternion = Quaternion(q)
    bpy.context.view_layer.update()
def open_town(spp, sleigh):
    import bpy, fast; t = time.time(); bpy.ops.wm.open_mainfile(filepath=os.path.abspath(SRC)); S = bpy.context.scene; bpy.data.objects['MTN'].location.y = Y0; fast.apply(S, 'static', samples=spp); [setattr(q, 'hide_render', True) for q in ([] if sleigh else list(bpy.data.collections['hero'].all_objects))]; print('LOAD', round(time.time() - t, 1), 's', flush=True); return S
if __name__ == '__main__':
    a = [q for q in sys.argv[1:] if '=' not in q]; o = dict(q.split('=') for q in sys.argv[1:] if '=' in q); what, DIR = a[:2]; DIR = os.path.abspath(DIR); os.makedirs(DIR, exist_ok=True); W, H = (int(a[2]), int(a[3])) if len(a) > 3 else (640, 360); D = f'{DIR}/{W}'; os.makedirs(D, exist_ok=True); some = [int(x) for x in a[4].split(',')] if len(a) > 4 else list(range(N))
    if what != 'comp': LK = lock(); T0 = time.time(); import bpy; late = lambda: time.time() - T0 > LIMIT
    if what == 'town':
        import keys, herolayer as HL; spp = int(o.get('spp', 4)); S = open_town(spp, False); left = 0
        for i in some if len(a) > 4 else range(len(KEYS)):
            p = f'{D}/k{i}.exr'
            if os.path.exists(p): continue
            if late(): left = 1; break
            t = time.time(); keys.shoot(S, cam(KEYS[i], W, H), p, spp); print('KEY', i, 2 * W, 2 * H, spp, 'spp', round(time.time() - t, 1), 's, peak', mem('VmHWM'), 'GB', flush=True)
        for i, m in enumerate(CAPS):
            if os.path.exists(f'{DIR}/cap{i}.npz'): continue
            if late() or left: left = 1; break
            t = time.time(); place(m); r = HL.capture(S, bpy.data.objects['ROOT'], f'{DIR}/cap{i}', 768, 24); print('CAPTURE', i, r['lamps'], round(time.time() - t, 1), 's, peak', mem('VmHWM'), 'GB', flush=True)
        if not left: print('TOWN COMPLETE')
    elif what == 'strip':
        import herolayer as HL
        if not os.path.exists(DIR + '/hero.blend'): bpy.ops.wm.open_mainfile(filepath=os.path.abspath(SRC)); HL.strip(bpy.context.scene, DIR + '/hero.blend')
        bpy.ops.wm.open_mainfile(filepath=DIR + '/hero.blend')
        for i in range(2): t = time.time(); print('BAKE', i, 'white balls, layer light / town light:', HL.bake(f'{DIR}/cap{i}'), round(time.time() - t, 1), 's', flush=True)
    elif what == 'hero':
        import herolayer as HL; from mathutils import Matrix; bpy.ops.wm.open_mainfile(filepath=DIR + '/hero.blend'); S = bpy.context.scene; HL.setup(S); S.camera.data.dof.use_dof = False
        for i in some:
            if os.path.exists(f'{D}/f{i:02d}_shadow.exr') or late(): continue
            t = time.time(); m = i * STEP; place(m); c = cam(m, W, H); S.camera.matrix_world = Matrix(c['M']); S.camera.data.lens = c['lens']; bpy.context.view_layer.update(); g = HL.attach(S, f'{DIR}/cap0', f'{DIR}/cap1', (m - CAPS[0]) / (CAPS[1] - CAPS[0])); HL.layers(S, bpy.data.objects['ROOT'], f'{D}/f{i:02d}', W, H, int(o.get('spp', 16)), ground=g); print('LAYERS', i, round(time.time() - t, 1), 's, peak', mem('VmHWM'), 'GB', flush=True)
    elif what == 'truth':
        import keys; spp = int(o.get('spp', 64)); S = open_town(spp, o.get('sleigh', '1') == '1'); tag = o.get('tag', 't')
        for i in some:
            p = f'{D}/{tag}{i:02d}.exr'
            if os.path.exists(p) or late(): continue
            t = time.time(); place(i * STEP); S.cycles.seed = i; keys.shoot(S, cam(i * STEP, W, H), p, spp, 1., .001); print('TRUTH', i, W, H, spp, 'spp', round(time.time() - t, 1), 's, peak', mem('VmHWM'), 'GB', flush=True)
    else:
        import warp, herolayer as HL, grade; from PIL import Image; from scipy.ndimage import maximum_filter, minimum_filter
        def tone(x): v = grade.agx(np.maximum(x, 0) * 2 ** .75); return np.clip(v + .55 * (v - .5) * (1 - np.abs(2 * v - 1)), 0, 1)      # the film curve of grade.py, without haze and snow that would hide faults
        def png(name, im, k=1): i = Image.fromarray((im.clip(0, 1) * 255 + .5).astype('u1')); i.resize((round(i.width * k), round(i.height * k)), Image.LANCZOS if k < 2 else Image.BICUBIC).save(f'{D}/{name}.png')
        V = warp.Warp(W, H); K = [warp.Key.load(f'{D}/k{i}.exr', cam(m, W, H)) if os.path.exists(f'{D}/k{i}.exr') else None for i, m in enumerate(KEYS)]; F = {}; tw = tl = 0
        for i in some:
            m = i * STEP; j = max(q for q in range(len(KEYS) - 1) if KEYS[q] <= m)
            if K[j] is None or K[j + 1] is None: continue
            t = time.time(); near = [q for q in warp.spread(float(np.interp(m, KEYS, range(len(KEYS)))), len(KEYS)) if K[q[0]]]; rgb, z, mist = V.view(cam(m, W, H), [K[q] for q, _ in near], weights=[q for _, q in near]); tw += time.time() - t; b = f'{D}/f{i:02d}'; F[i] = dict(plate=rgb.copy(), z=z.copy(), mist=mist.copy(), holes=V.holes / (V.W * V.H * V.ss ** 2))
            if os.path.exists(b + '_shadow.exr'): t = time.time(); F[i]['full'], F[i]['dist'] = HL.lay(rgb, z, b); tl += time.time() - t; F[i]['a'] = HL.read(b + '_hero.exr')['Combined'][..., 3]; warp.save(b + '.exr', F[i]['full'], F[i]['dist'], np.minimum(mist, np.minimum(F[i]['dist'] / 400, 1)).astype('f4')); png(f'c{i:02d}', tone(F[i]['full']))
        n = len(F); print(n, 'frames; warp', round(tw / n, 2), 's each, laying the sleigh over', round(tl / max(1, sum('full' in f for f in F.values())), 2), 's each; seen by no key %', [round(100 * f['holes'], 2) for f in F.values()])
        lum = [float(tone(f['plate']).mean() * 255) for f in F.values()]; print('mean brightness of the still town, frame by frame', np.round(lum, 1).tolist())
        for i in F:
            p = f'{D}/t{i:02d}.exr'
            if 'full' not in F[i] or not os.path.exists(p): continue
            T = warp.exr(p); A, B = tone(F[i]['full']) * 255, tone(T['Combined'][..., :3]) * 255; e = np.abs(A - B).mean(-1); al = F[i]['a']; r = max(2, W // 320); hero = minimum_filter(al, 2 * r + 1) > .9; rim = (maximum_filter(al, 2 * r + 1) > .02) & ~hero; far = maximum_filter(al, 6 * r + 1) < .02; edge = np.ones_like(far); edge[r * 4:-r * 4, r * 4:-r * 4] = False
            say = lambda q: f'{e[q].mean():.1f} (signed {(A - B)[q].mean():+.1f})'; print(f'frame {i}: difference from direct, of 255: all {e.mean():.1f}, sleigh {say(hero)}, its rim {say(rim)}, town {say(far)}, picture edge {say(far & edge)}', 'light on sleigh / direct', (F[i]['full'][hero].mean(0) / T['Combined'][..., :3][hero].mean(0)).round(2).tolist()); png(f'cmp{i:02d}', np.concatenate([np.concatenate([A, B], 1) / 255, np.concatenate([np.repeat((e / 64)[..., None], 3, -1), tone(F[i]['plate'])], 1)]))
        r = []     # what is left between neighbouring frames after following the camera: shimmer, and jumps where the pair of keys changes
        for i in F:
            if i + 1 not in F: continue
            V1 = warp.Warp(W, H); c = cam((i + 1) * STEP, W, H); a, _, _ = V1.view(c, [warp.Key(F[i]['plate'], F[i]['z'], cam(i * STEP, W, H))], 0); ok = V1.map[0][::2, ::2, 0] >= 0; b, _, _ = V1.view(c, [warp.Key(F[i + 1]['plate'], F[i + 1]['z'], c)], 0); e = np.abs(tone(a) - tone(b)).mean(-1) * 255 * ok; e[:, :12] = e[:, -12:] = 0; e[:12] = 0; r.append((i + 1, round(float(e.mean()), 2)))
        print('change between neighbours after following the motion', r)
