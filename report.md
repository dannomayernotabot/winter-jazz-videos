# Test drive: film 222 to 262 s (climb, landing, stop, resting view)

Code: 9b500a7, unchanged. The mp4, the sheets and rest_06660.png all show that unchanged code; the fixes below came afterwards.
Fingerprints matched (frontages dfe1b16d68db, assets 378 b508ddad4c53, fonts 4a5340121b92). preview.py needed no fix.

## Timings and memory (4 cores, 15 GB)
| step | time | memory |
|---|---|---|
| machine setup | 77 s | |
| scene build | 144 s | 3.8 GB |
| preview, 240 pictures 640x360, 8 samples, persist=1 | 4032 s; render mean 15.4 s (12.9 to 24.5) | about 7.4 GB |
| rest_06660, 1920x1080, 24 samples | 322 s | |
| highest sampled in any step (every 4 s) | | 7.95 GB; at least 4.2 GB stayed free |

persist=0 was never needed.

## Problems, by how much a viewer would notice
1. **Reindeer and sleigh float in the resting view** (from 233 s, so the whole rest). Shadows are detached from the hooves. On the rendered hill mesh the standing hooves hang 3 to 10 cm above the snow and the runners 5 to 6 cm; around the touch-down (232 s) single hooves are up to 19 cm under it. Cause: film.py pose() places one rigid team on the smooth RIDGE line of journey.py, while the hill mesh undulates. Fix: `snow()` and `settle()`. Afterwards runners are within 2 cm and hooves 2 to 3 cm in the snow at rest.
2. **Jagged haze edge through the forest right of the big mast** (from about 247 s, whole rest). Near trees are paler than the ones behind, with a saw-tooth border. Cause: grade.py line 31, haze drops from .83 to .46 at 395 m in one step. Fix: a ramp from 200 to 395 m. This affects every shot that sees beyond 200 m; it was only checked on the crest. Alternative with haze that never decreases, also checked on 6660: `fg = np.minimum(fg, .4565)`; it darkens everything beyond about 145 m.
3. **Harness straps end in mid-air behind each reindeer** (clear from 242 s, whole rest): stiff rods pointing at nothing. Cause: hero.py line 106, traces stop 0.7 m short of the next collar. Fix: front three pairs run to the collar behind.
4. **Lamp heads on the masts blink on and off from picture to picture** (231 to 236 s). Cause: terrain.py line 291, a flat 0.55 x 0.16 m panel seen edge-on is thinner than a pixel, so 8 samples hit or miss it. More samples and pixels will reduce it, not surely end it. Fix: a lit block of lower strength. Steady in 5 consecutive test pictures (231.8 to 232.5 s).
5. **No tracks after the landing** (233 s on, whole rest): a sleigh stands on untouched snow. Fix: `tracks()`, two grooves and faint prints that appear as the sleigh passes. The largest addition here, so take it or leave it.
6. **Paper-like spruce at the right edge** (227 to 229 s). The camera passes 2.8 m from a trunk at 229.75 s; the simple boughs read as flat shards. Optional fix below, NOT recommended as it stands: it also removes the big spruce that frames the left edge of the resting view, and a mast lamp shows there instead. Moving the camera path a little left would be better.
7. **Hooves slide** (any walking shot; here most between 239 and 247 s). By calculation from hero.pose(), the lowest hoof slips about 54 % of the ground speed at a full trot and 66 to 98 % below 1.1 m/s, because journey.gait shrinks the step while the cadence follows the speed. Hard to see at this size. No tested fix; a leg swing at constant speed while the hoof is down would be the way.
8. **Reins pass through necks and heads** (seen in the 1080p still): hero.team, reins 4 cm from the middle of each neck. Small on screen; not fixed.

## The resting view for 55 minutes
Pleasant: pink-to-blue sky, lit town, clear diagonal of the ridge, nothing glaring. With the camera at rest, picture brightness changes by at most 0.03 of 255 and still parts by 0.0; only snow, heads and lamplight move. Apart from the snow it is nearly motionless, so problems 1 to 3 have a long time to be noticed. At 640x360 the snowfall looks denser than in the 1080p still, because flakes have a smallest size in pixels: judge it in the large still.

## What looked good
Even light on the climb with ski tracks and corduroy; no jumps in brightness; soft touch-down and long, gentle slowing; the turn from Santa's back to the town with no camera jerk; warm lantern light on the snow; Mt. Werner and its lit runs sliding past.

## What was tested
The main patch was built and rendered: 1080p at 234.0 and 277.5 s, small pictures at 231.7, 232.0, 232.3, 238.0 and 243.0 s. Test pictures also contained the optional tree change. The final patch differs from the tested scene in one way: the tracks were rebuilt inside a saved scene, not by a fresh build. Not tested: a moving preview with the fixes, the hero-layer route (herolayer.py), and other stretches of the film (haze, straps and masts show there too).

## Main patch (problems 1 to 5), apply with `git apply --unidiff-zero`
```diff
--- a/blender/film.py
+++ b/blender/film.py
@@ -29 +29 @@
-    import terrain; te = C('terrain'); [getattr(terrain, f)(te) or say(f) for f in ('hill', 'forest', 'lights', 'jumps', 'river', 'town', 'mountains') if hasattr(terrain, f)]
+    import terrain; te = C('terrain'); [getattr(terrain, f)(te) or say(f) for f in ('hill', 'forest', 'lights', 'jumps', 'river', 'town', 'mountains') if hasattr(terrain, f)]; tracks(te)
@@ -39,0 +40,25 @@
+_snow = []
+def snow(x, y):
+    """Height of the hill's snow as it is rendered (None off the crest); terrain.H is finer than the mesh and differs by some centimetres."""
+    if not _snow:
+        from mathutils.bvhtree import BVHTree
+        m = bpy.data.objects['hill'].data; V = np.empty(len(m.vertices) * 3, 'f4'); m.vertices.foreach_get('co', V); V = V.reshape(-1, 3); e = J.P[-1]; m.calc_loop_triangles(); F = np.empty(len(m.loop_triangles) * 3, 'i4'); m.loop_triangles.foreach_get('vertices', F); F = F.reshape(-1, 3); k = (np.abs(V[:, :2] - e[:2]) < 90).all(1)[F].all(1); _snow.append(BVHTree.FromPolygons(V.tolist(), F[k].tolist()))      # the very triangles that are rendered
+    h = _snow[0].ray_cast(Vector((x, y, 999)), Vector((0, 0, -1)))[0]; return h and h.z
+def settle(r, deer, t, air):
+    """On the crest: lays the runners on the snow and stands every reindeer in it (3 cm), whatever the ground does between them. Fades in over the touch-down; before that nothing dips under."""
+    left = J.A_[-1] - J.at(t)[1]; w = float(np.clip(1 - air / .25, 0, 1)); w = w * w * (3 - 2 * w); go = lambda c: c - (w * -.03 + (1 - w) * max(c, -.03))
+    for a in deer: a.rotation_euler.x = 0
+    if left > 60: return
+    M = lambda x, y: r.location + r.rotation_quaternion @ Vector((x, y, 0)); gap = lambda x, y: (lambda q: q.z - (snow(q.x, q.y) or -99))(M(x, y)); q = [(x, y) for x in (-.52, .52) for y in (-1, 0, 1)]; z, rx, ry = np.linalg.lstsq(np.array([(1, x, y) for x, y in q]), np.array([gap(x, y) for x, y in q]), rcond=None)[0]
+    r.rotation_quaternion = r.rotation_quaternion @ (Matrix.Rotation(math.atan(rx) * w, 3, 'Y') @ Matrix.Rotation(-math.atan(ry) * w, 3, 'X')).to_quaternion(); r.location.z -= w * (z + .012) + (1 - w) * min(0, z + .012)      # the runners lie flat on the snow
+    for a in deer: x, y = a.location[:2]; f, h = go(gap(x, y + .4)), go(gap(x, y - .65)); a.location.z -= h + (f - h) * .65 / 1.05; a.rotation_euler.x = -math.atan((f - h) / 1.05)
+def tracks(col):
+    """What the landing leaves in the snow of the crest: two runner grooves and trodden prints, uncovered as the sleigh passes (pose sets NOW)."""
+    from terrain import mesh; from kit import mat, principled
+    e = J.A_[-1]; v = J.way(J.ARR); v = v / np.hypot(*v[:2]); L = np.arange(e - 34, e + 11, .2); X = np.linspace(-1.05, 1.05, 11); c = np.array([[np.interp(l, J.A_, J.P[:, i]) for i in (0, 1)] + v[:2] * max(l - e, 0) for l in L]); g = np.gradient(c, axis=0); g /= np.hypot(*g.T)[:, None]
+    q = c[:, None] + X[None, :, None] * np.c_[g[:, 1], -g[:, 0]][:, None]; V = np.array([(x, y, (snow(x, y) or 0) + .02) for x, y in q.reshape(-1, 2)]); n, k = len(L), len(X); i = np.arange(n * k).reshape(n, k); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)[:, ::-1]
+    def f(N):
+        x, l = N.n('Attribute', {'attribute_name': 'x'}).outputs['Fac'], N.n('Attribute', {'attribute_name': 'l'}).outputs['Fac']; now = N.n('Value'); now.name = 'NOW'; now.outputs[0].default_value = 1e6; a = N.m('ABSOLUTE', x); G = N.n('NewGeometry').outputs['Position']; since = lambda d, w: N.step(N.m('SUBTRACT', N.m('ADD', now.outputs[0], d), l), 0., w); touch = N.step(l, e - 31, e - 28)
+        run = N.m('MULTIPLY', N.step(N.m('ABSOLUTE', N.m('SUBTRACT', a, .52)), .075, .035), since(1., .3)); hoof = N.m('MULTIPLY', N.step(N.n('TexVoronoi', {'feature': 'F1'}, Vector=G, Scale=2.6).outputs['Distance'], .30, .18), N.m('MULTIPLY', N.step(a, .95, .7), since(10., 7.)))
+        sh = principled(N, Base_Color=N.mix(run, (.62, .69, .84, 1), (.42, .50, .70, 1)), Roughness=.6); N.out(N.n('MixShader', i0=N.m('MULTIPLY', touch, N.m('MAXIMUM', N.m('MULTIPLY', run, .85), N.m('MULTIPLY', hoof, .6))), i1=N.n('BsdfTransparent'), i2=sh))
+    o = mesh(col, 'crest_tracks', V, [F], [mat('crest_tracks', f)], attrs=dict(x=np.tile(X, n), l=np.repeat(L, k)), smooth=True); o.visible_shadow = o.visible_diffuse = False
@@ -43,0 +69,3 @@
+    m = bpy.data.materials.get('crest_tracks')
+    if m: m.node_tree.nodes['NOW'].outputs[0].default_value = float(J.at(t)[1])
+    settle(r, [a for a in bpy.data.objects if 'ph' in a], t, air)
--- a/blender/grade.py
+++ b/blender/grade.py
@@ -31 +31 @@
-    fg = 1 - np.exp(-(np.minimum(dist, 330) / 210) ** 1.3); fg *= np.where(dist > 395, .55, 1); hz = np.linspace(0, 1, H)[:, None]; sky = np.array([.030, .046, .090]); wide = gaussian_filter(img, (H / 9, H / 9, 0)); img = img * (1 - fg[..., None] * .82) + (sky + wide * .55) * (fg[..., None] * .82)
+    fg = 1 - np.exp(-(np.minimum(dist, 330) / 210) ** 1.3); fg *= 1 - .45 * np.clip((dist - 200) / 195, 0, 1); hz = np.linspace(0, 1, H)[:, None]; sky = np.array([.030, .046, .090]); wide = gaussian_filter(img, (H / 9, H / 9, 0)); img = img * (1 - fg[..., None] * .82) + (sky + wide * .55) * (fg[..., None] * .82)
--- a/blender/hero.py
+++ b/blender/hero.py
@@ -106 +106 @@
-    for s in (-1, 1): tube(col, [Vector((s * .27, .5, 1.0)), Vector((s * .285, 0, .98)), Vector((s * .26, -.6, .97)), Vector((s * .27, -1.25, .82))], .013, lea, 2, parent=arm)
+    for s in (-1, 1): tube(col, [Vector((s * .27, .5, 1.0)), Vector((s * .285, 0, .98)), Vector((s * .26, -.6, .97)), Vector((s * .27, -1.25, .82)) if seed < 2 else Vector((s * .27, -1.95, 1.0))], .013, lea, 2, parent=arm)
--- a/blender/terrain.py
+++ b/blender/terrain.py
@@ -291 +291 @@
-        for k in (-1.2, 0, 1.2): o = np.array([d + w[0] * k + v[0] * .15, s + w[1] * k + v[1] * .15, t - .25]); X = np.r_[w, 0] * .55; Y = np.r_[v * .77, -.64] * .16; U = np.cross(X, Y); U = U / np.linalg.norm(U) * .45; B.box(o - X / 2 - U / 2, X, Y, U, g); q = o + Y * 1.06; B.add([[q - X / 2 - U / 2, q + X / 2 - U / 2, q + X / 2 + U / 2, q - X / 2 + U / 2]], FLOOD, 60.); B.add([[q - X / 2 + U / 2, q + X / 2 + U / 2, q + X / 2 - U / 2, q - X / 2 - U / 2]], FLOOD, 60.)
+        for k in (-1.2, 0, 1.2): o = np.array([d + w[0] * k + v[0] * .15, s + w[1] * k + v[1] * .15, t - .25]); X = np.r_[w, 0] * .55; Y = np.r_[v * .77, -.64] * .16; U = np.cross(X, Y); U = U / np.linalg.norm(U) * .45; B.box(o - X / 2 - U / 2, X, Y, U, g); q = o + Y * 1.06; B.box(q - X / 2 - U / 2, X, Y * 1.2, U, FLOOD, 22.)      # a lit block, not a flat panel: seen edge-on a panel is thinner than a pixel and blinks
```

## Optional patch (problem 6), after the main one
```diff
--- a/blender/terrain.py
+++ b/blender/terrain.py
@@ -267,0 +268,3 @@
+def passing(s, d, h, r=6.5):
+    """Tree heights, with those the camera would brush against (nearer than r metres to its path) shrunk away under the snow; all others keep their place and shape."""
+    import journey as J; c = np.array([J.camera(t)[0] for t in np.arange(0, J.LOOP[0], .25)]); q, i = cKDTree(c[:, :2]).query(np.c_[d, s]); return np.where((q < r) & (c[i, 2] < H(s, d) + h + 2), 1e-3, h)
@@ -270,2 +273,2 @@
-    s, d, R = jitter(S0 + 20, S1 - 20, 215, D1 - 5, 3.6, 1); w = map_coordinates(woods(), [(s - S0) / HS, (d - D0) / HS], order=1); k = (R.random(len(s)) < w * .95) & clear(s, d); s, d, w = s[k], d[k], w[k]; h = (8 + 9 * R.random(len(s)) ** 1.2) * (.72 + .4 * w); scatter(col, 'fir', 'spruce', np.c_[d, s, H(s, d) - .1], h, 14.); n = len(s)
-    s, d, R = jitter(S0 + 20, S1 - 20, 215, D1 - 5, 7., 2); w = map_coordinates(gaussian_filter(woods(), 6), [(s - S0) / HS, (d - D0) / HS], order=1); k = (R.random(len(s)) < .5 * ss(w, .03, .2) * ss(w, .7, .3)) & clear(s, d); s, d = s[k], d[k]; scatter(col, 'asp', 'aspen', np.c_[d, s, H(s, d) - .1], R.uniform(6, 12, len(s)), 12., 3); n += len(s)
+    s, d, R = jitter(S0 + 20, S1 - 20, 215, D1 - 5, 3.6, 1); w = map_coordinates(woods(), [(s - S0) / HS, (d - D0) / HS], order=1); k = (R.random(len(s)) < w * .95) & clear(s, d); s, d, w = s[k], d[k], w[k]; h = passing(s, d, (8 + 9 * R.random(len(s)) ** 1.2) * (.72 + .4 * w)); scatter(col, 'fir', 'spruce', np.c_[d, s, H(s, d) - .1], h, 14.); n = len(s)
+    s, d, R = jitter(S0 + 20, S1 - 20, 215, D1 - 5, 7., 2); w = map_coordinates(gaussian_filter(woods(), 6), [(s - S0) / HS, (d - D0) / HS], order=1); k = (R.random(len(s)) < .5 * ss(w, .03, .2) * ss(w, .7, .3)) & clear(s, d); s, d = s[k], d[k]; scatter(col, 'asp', 'aspen', np.c_[d, s, H(s, d) - .1], passing(s, d, R.uniform(6, 12, len(s))), 12., 3); n += len(s)
```
