"""Highest memory of one stretch of the film, made exactly as make_film.py makes it: its town scene (same shopfronts in full detail), then key pictures of the still town.
measure_memory.py t0 t1 second[,second...] [size=1920x1080] [scale=2] [keep=FILE.blend] [compact=1]     default: keys of 3840x2160 in strips, 4 samples. compact=1 tries a ray tree that is smaller and slower. Takes the render lock."""
import sys, os, time, subprocess; R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [R + '/scripts', R + '/blender']
def peak(): return round(next(int(l.split()[1]) for l in open('/proc/self/status') if l.startswith('VmHWM')) / 2 ** 20, 2)
def fronts(t0, t1, size, work='/tmp/measure_plan'):
    """Shopfronts that make_film.py's rule wants in full between t0 and t1, and where it would let the scene begin"""
    import numpy as np, make_film as M, journey as J; os.makedirs(work + '/state', exist_ok=True); F = M.Film(R, M.Store(R, work, read_only=True), dict(M.DEFAULTS, size=size)); full = set()
    for q in F.stretch: [full.update(F.names[j] for j in np.flatnonzero(a > F.cfg['full_px'])) for k, a in zip(q['keys'], q['areas']) if t0 * 24 <= k <= t1 * 24]
    b = t0
    for _ in range(8):
        if abs(J.camera(b)[0][0]) < 14 and b >= .5 and abs(J.camera(b - .5)[0][0]) < 14: b -= .5
    return b, sorted(full)
def build(t0, t1, W, H, path, full):
    import bpy, importlib, film, facade, lean; L = film.lock(); T = time.time()
    for b in film.BLOCKS:
        m = importlib.import_module('blocks.' + b)
        for k, f in list(m.BUILDINGS.items()):
            if k in film.FRONT:
                def one(*a, f=f, lod=0 if k in full else 1, **kw): facade.F.lod = lod; return f(*a, **kw)
                m.BUILDINGS[k] = one
    film.build(t0, t1, W, H, 24); lean.lean(bpy.context.scene); bpy.data.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=path, compress=False); print(f'BUILD {t0:g}-{t1:g} s:', round(time.time() - T), 's,', peak(), 'GB', flush=True)
def shoot(path, secs, W, H, scale, bvh=''):
    import bpy, film, fast, keys, herolayer; L = film.lock(); bpy.ops.wm.open_mainfile(filepath=path); S = bpy.context.scene; [setattr(o, 'hide_render', True) for o in herolayer.hero_objects()]; fast.apply(S, 'static')
    if bvh: S.cycles.debug_bvh_type = 'STATIC_BVH'; S.cycles.debug_use_compact_bvh = True
    print('LOADED', peak(), 'GB', flush=True)
    for s in secs: t = time.time(); p = f'{path}.{s:g}.exr'; keys.shoot(S, keys.film_cam(round(s * 24), W, H), p, 4, scale); print(f'KEY at {s:g} s, {W * scale:g}x{H * scale:g}:', round(time.time() - t), 's, highest so far', peak(), 'GB', flush=True)
if __name__ == '__main__':
    a = [q for q in sys.argv[1:] if '=' not in q]; o = dict(q.split('=') for q in sys.argv[1:] if '=' in q)
    if a[0] == '--build': build(float(a[1]), float(a[2]), int(a[3]), int(a[4]), a[5], a[6].split(',') if len(a) > 6 else [])
    elif a[0] == '--shoot': shoot(a[1], [float(x) for x in a[2].split(',')], int(a[3]), int(a[4]), float(a[5]), *a[6:])
    else:
        t0, t1 = float(a[0]), float(a[1]); size = o.get('size', '1920x1080'); W, H = size.split('x'); p = os.path.abspath(o.get('keep', f'{R}/build/mem_{t0:g}_{t1:g}.blend')); me = [sys.executable, os.path.abspath(__file__)]; b, full = fronts(t0, t1, size); print(f'scene from {b:g} s,', len(full), 'fronts in full', flush=True)
        if not os.path.exists(p): subprocess.run(me + ['--build', str(b), str(t1), W, H, p, ','.join(full)], check=True)
        subprocess.run(me + ['--shoot', p, a[2], W, H, o.get('scale', '2')] + ['compact'] * ('compact' in o), check=True)
