"""Key images for warp.py: the still scene without the sleigh, seen from places along the camera's path, with their Depth pass.
keys.py plan [spacing]                        lists the key frames of the whole film
keys.py render file.blend outdir f0 f1 [spacing=2 W=1280 H=720 spp=4 scale=2 limit=0]     renders the keys needed for film frames f0..f1; finished ones
                                              are kept, so it can be restarted; limit: seconds after which no new key is begun
keys.py frames keydir outdir f0 f1 [W=1280 H=720]                  warps film frames f0..f1 out of the keys (no Blender needed) into files that grade.py reads"""
import sys, os, time, json, fcntl, math, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
def look(c, l, lens, W, H):
    """camera dictionary: matrix as Blender builds it for a camera at c looking at l"""
    b = np.asarray(c, float) - np.asarray(l, float); b /= np.linalg.norm(b); r = np.cross((0, 0, 1), b); r /= np.linalg.norm(r); M = np.eye(4); M[:3, 0] = r; M[:3, 1] = np.cross(b, r); M[:3, 2] = b; M[:3, 3] = c; return dict(M=M.tolist(), lens=float(lens), W=W, H=H)
def film_cam(f, W=1280, H=720): import journey as J; return look(*J.camera(f / J.FPS), W, H)
def plan(spacing=2., f0=0, f1=None):
    """Film frame numbers of the keys. The spacing is in metres on the street; in the air it grows with the clearance, since what matters is the shift against the nearest surface."""
    import journey as J; f1 = J.FRAMES if f1 is None else f1; F = np.arange(0, J.FRAMES + 1); p = np.array([J.camera(f / J.FPS)[0] for f in F]); street = (np.abs(p[:, 0]) < 14) & (p[:, 1] < 960)
    clr = p[:, 2] - np.where(street, J.Z(p[:, 1]), J.near(p[:, 1], p[:, 0])); s = spacing * np.where(street, 1, np.clip((clr - 6) / 6, 1, 5)); a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1) / s[1:])]
    n = np.interp(np.arange(0, math.ceil(a[-1]) + 1), a, F); k = sorted({0, int(F[-1])} | {int(q) for q in np.minimum(np.round(n), F[-1])}); lo = max([q for q in k if q <= f0], default=0); hi = min([q for q in k if q >= f1], default=k[-1]); return [q for q in k if lo <= q <= hi]
def shoot(S, cam, path, spp=4, scale=2., noise=.03):
    """Renders the open scene from cam, with the Depth pass that warp.py needs"""
    from mathutils import Matrix
    import fast; fast.far_bulbs([r[3] for r in cam['M'][:3]])
    C = S.cycles; o = S.camera; o.matrix_world = Matrix(cam['M']); o.data.lens = cam['lens']; o.data.dof.use_dof = False; S.view_layers[0].use_pass_z = True; S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = round(cam['W'] * scale), round(cam['H'] * scale), 100; im = S.render.image_settings; im.media_type = 'MULTI_LAYER_IMAGE'; im.file_format = 'OPEN_EXR_MULTILAYER'
    C.samples, C.use_denoising, C.use_adaptive_sampling, C.adaptive_threshold, im.color_depth, im.exr_codec = spp, True, True, noise, '16', 'DWAA'
    import bpy; r = S.render; w, hh = r.resolution_x, r.resolution_y; n = math.ceil(w * hh / 2.2e6)
    if n < 2: r.filepath = os.path.abspath(path); bpy.ops.render.render(write_still=True); return
    # a large key in strips that overlap by 64 rows: cleaning a whole 3840x2160 picture at once took 12 GB, four strips take 9.5 GB in the same time
    import warp, OpenEXR; lap = 32; cut = [round(hh * i / n) for i in range(n + 1)]; C_, D_, u = np.zeros((hh, w, 3), 'f4'), np.empty((hh, w), 'f4'), np.zeros((hh, 1, 1), 'f4'); r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x = 0, 1
    try:
        for i in range(n):
            a, b = max(cut[i] - lap, 0), min(cut[i + 1] + lap, hh); r.border_min_y, r.border_max_y = 1 - b / hh, 1 - a / hh; q = f'{os.path.abspath(path)}.{i}.exr'; r.filepath = q; bpy.ops.render.render(write_still=True); e = warp.exr(q); os.remove(q); y = np.arange(a, b); assert e['Depth'].shape == (b - a, w), (e['Depth'].shape, a, b)
            k = np.minimum(1 if a == 0 else np.clip((y - a + .5) / (2 * lap), 0, 1), 1 if b == hh else np.clip((b - y - .5) / (2 * lap), 0, 1)) * np.ones(b - a, 'f4'); C_[a:b] += e['Combined'][..., :3] * k[:, None, None]; u[a:b] += k[:, None, None]; D_[cut[i]:cut[i + 1]] = e['Depth'][cut[i] - a:cut[i + 1] - a]; del e
    finally: r.use_border = r.use_crop_to_border = False
    OpenEXR.File({'compression': OpenEXR.DWAA_COMPRESSION, 'type': OpenEXR.scanlineimage}, {**{'Combined.' + c: (C_ / u)[..., i].astype('f2') for i, c in enumerate('RGB')}, 'Depth.V': D_}).write(os.path.abspath(path))
def hide_sleigh():
    import bpy
    for n in ('hero', 'Hero'):
        c = bpy.data.collections.get(n)
        if c: c.hide_render = True; [setattr(o, 'hide_render', True) for o in list(c.all_objects)]
def opts(a): return {k: float(v) if '.' in v else int(v) for k, v in (q.split('=') for q in a if '=' in q)}
if __name__ == '__main__':
    a = [q for q in sys.argv[1:] if '=' not in q]; o = opts(sys.argv[1:]); W, H = o.get('W', 1280), o.get('H', 720)
    if a[0] == 'plan':
        import journey as J; k = plan(float(a[1]) if len(a) > 1 else 2.); print(len(k), 'keys for', J.FRAMES, 'frames'); print(*k)
    elif a[0] == 'render':
        L = open('/tmp/blender-render.lock', 'w'); fcntl.flock(L, fcntl.LOCK_EX); import bpy; T0 = time.time(); out = a[2]; os.makedirs(out, exist_ok=True); bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[1])); hide_sleigh(); S = bpy.context.scene; print('LOAD', round(time.time() - T0), 's', flush=True); sc = o.get('scale', 2)
        for f in plan(float(o.get('spacing', 2)), int(a[3]), int(a[4])):
            j = f'{out}/k{f:05d}.json'; t = time.time()
            if os.path.exists(j): continue
            if o.get('limit') and t - T0 > o['limit']: break
            c = film_cam(f, W, H); shoot(S, c, f'{out}/k{f:05d}.exr', o.get('spp', 4), sc); json.dump(c, open(j + '.tmp', 'w')); os.replace(j + '.tmp', j); print('KEY', f, round(time.time() - t, 1), 's', flush=True)
    else:
        import warp; d, out = a[1:3]; os.makedirs(out, exist_ok=True); have = sorted(int(q[1:6]) for q in os.listdir(d) if q.endswith('.json')); K = {}; V = warp.Warp(W, H)
        def key(f):
            if f not in K:
                c = json.load(open(f'{d}/k{f:05d}.json')); assert np.abs(np.array(c['M']) - np.array(film_cam(f)['M'])).max() < .01, f'key {f} was rendered for another camera path'; K[f] = warp.Key.load(f'{d}/k{f:05d}.exr', c)
            return K[f]
        pos = lambda c: np.array(c['M'])[:3, 3]
        for f in range(int(a[3]), int(a[4])):
            t = time.time(); i = max(q for q in have if q <= f); n = min((q for q in have if q > f), default=i); [K.pop(q) for q in list(K) if q < i]; c = film_cam(f, W, H); u = np.linalg.norm(pos(c) - pos(key(i).cam)); v = np.linalg.norm(pos(c) - pos(key(n).cam)); rgb, z, m = V.view(c, [key(i), key(n)] if n != i else [key(i)], u / max(u + v, 1e-6)); warp.save(f'{out}/f{f:05d}.exr', rgb, z, m); print('FRAME', f, 'keys', i, n, 'holes', V.holes, round(time.time() - t, 2), 's', flush=True)
