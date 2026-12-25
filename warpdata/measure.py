"""measure.py make NAME BLENDER_DIR     rebuilds the still town of frames 2401-2429 with that warp.py/warp.c into NAME.npy (no shutter, no depth blur: they hide faults)
measure.py strip NAME [NAME ...]       follows three lit trees by their trunk and compares the versions
measure.py key NAME BLENDER_DIR       key 2410 and 2420 rebuilt, with itself among the keys (as in the film) and without, against the true one
Run make and key with ../blender's grade.py beside that warp.py. Each uses about 3 GB."""
import sys, os, json, time, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); D = json.load(open(H + '/cams.json')); FR = [int(f) for f in D['frames']]
# trunk x, y in frame 2410 (pixels), half width, up, down of the box that follows it; distance
TREES = {'near left 22 m': (285, 440, 250, 330, 150), 'middle left 31 m': (553, 395, 120, 170, 70), 'right 45 m': (1562, 395, 110, 170, 70)}
# fixed boxes x, y, w, h for the key test
BOXES = {'near left 22 m': (90, 80, 310, 400), 'middle left 31 m': (490, 250, 150, 170), 'right 45 m': (1490, 250, 150, 180), 'first box': (100, 80, 460, 460)}
def key(warp, n): k = D['keys'][str(n)]; e = warp.exr(f"{H}/{k['files'][0]}"); return warp.Key(e['Combined'][..., :3], e['Depth'], k['cam'])
def tone(r): import grade; return (grade.agx(np.maximum(r, 0) * 2 ** .75) * 255).clip(0, 255).astype('u1')
def load(d): sys.path.insert(0, os.path.abspath(d)); import warp; print(warp.__file__); return warp, warp.Warp(1920, 1080)
def make(name, d):
    warp, V = load(d); K, o, t = {}, [], []
    for f in FR:
        q = D['frames'][str(f)]; s = q['scenes'][0]; [K.setdefault(n, key(warp, n)) for n in s['keys']]; [K.pop(n) for n in list(K) if n not in s['keys']]
        a = time.time(); r = V.view(q['cam'], [K[n] for n in s['keys']], weights=s['u'])[0]; t.append(time.time() - a); o.append(tone(r))
    np.save(name + '.npy', np.array(o)); print(name, len(o), 'frames, seconds per view', round(np.mean(t), 2))
def keytest(name, d):
    from scipy.ndimage import maximum_filter as mx
    warp, V = load(d)
    for a, b, c in ((2401, 2410, 2420), (2410, 2420, 2429)):
        K = [key(warp, n) for n in (a, b, c)]; C = D['keys'][str(b)]['cam']; T = tone(V.view(C, [K[1]], weights=[1.])[0]).astype('f4')
        for n, w, q in (('as in film', [.75, .125, .125], (1, 0, 2)), ('without itself', [.5, .5], (0, 2))):
            r = tone(V.view(C, [K[i] for i in q], weights=w)[0]).astype('f4'); e = np.abs(r - T).mean(-1); print(name, b, n, 'whole %.3f, >40: %d' % (e.mean(), (e > 40).sum()))
            for m, (x, y, W, h) in BOXES.items():
                s = np.s_[y:y + h, x:x + W]; t, g = T[s].max(-1), r[s].max(-1); pk = lambda v: (v == mx(v, 5)) & (v > 200); print(f'   {m:17s} error {e[s].mean():.2f}  >200: {(g > 200).sum()} (true {(t > 200).sum()})  copies {(pk(g) & (mx(t, 5) < 160)).sum()}  lost {(pk(t) & (mx(g, 5) < 160)).sum()}')
def strip(names):
    from scipy.ndimage import map_coordinates as mc
    sys.path.insert(0, H + '/../blender'); import warp
    k = D['keys']['2410']; M = np.array(k['cam']['M']); F = k['cam']['lens'] / 36 * 1920; Z = warp.exr(f"{H}/{k['files'][0]}")['Depth']; Z = Z.reshape(Z.shape[:2]); s = Z.shape[1] / 1920
    for n, (x, y, hw, up, dn) in TREES.items():
        d = float(Z[int((y - 6) * s):int((y + 6) * s), int((x - 6) * s):int((x + 6) * s)].min()); P = M[:3, 3] + d * ((x - 959.5) / F * M[:3, 0] - (y - 539.5) / F * M[:3, 1] - M[:3, 2])
        for a in names:
            A, o = np.load(a + '.npy', mmap_mode='r'), []
            for i, f in enumerate(FR):
                c = np.array(D['frames'][str(f)]['cam']['M']); v = P - c[:3, 3]; z = -v @ c[:3, 2]; q = d / z; X, Y = np.meshgrid(np.arange(-hw, hw + 1.) + .5, np.arange(-up, dn + 1.) + .5)      # + .5: no frame lands on whole pixels and looks sharper for that alone
                o.append(mc(A[i].max(-1).astype('f4'), [539.5 - F * (v @ c[:3, 1]) / z + Y * q, 959.5 + F * (v @ c[:3, 0]) / z + X * q], order=1))
            p = np.array(o); m = p.mean((1, 2)); b = (p > 200).mean((1, 2)) * 1e4; t = np.arange(len(p)); wob = lambda v: 100 * (v - np.polyval(np.polyfit(t, v, 3), t)).std() / v.mean(); L, R_, Q = p[:-2], p[2:], p[1:-1]
            print(f'{n:17s}{a:10s} bright pixels {b.mean():.0f}  wobble: mean {wob(m):.2f} %, bright {wob(b):.1f} %  change {np.abs(np.diff(p, axis=0)).mean():.2f}  one-picture flashes {((Q - np.maximum(L, R_)) > 40).sum() / len(Q):.0f}, dropouts {((np.minimum(L, R_) - Q) > 40).sum() / len(Q):.0f} per picture')
if __name__ == '__main__':
    c, *a = sys.argv[1:]; make(*a) if c == 'make' else keytest(*a) if c == 'key' else strip(a)
