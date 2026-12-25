# INTERIM, second round, against eda8b75 (the full report replaces this)

The mp4, sheets and still on this branch are still from the first round (9b500a7).

- film.py at eda8b75 cannot build a scene: my earlier context-free patch landed inside build(). Repaired below; 222-262 then built fresh in 135 s, 3.8 GB.
- journey.py: the camera now passes the nearest trunk at 5.8 m (was 2.8) and the nearest bough at 4.3 m (was 1.35); no tree was removed. testdrive.py, 214-257 s: 179 positions, no problems.
- Street stills, moving preview and new resting still: not done yet.

Apply with plain `git apply`:
```diff
diff --git a/blender/film.py b/blender/film.py
index 8378e6a..eb8cfc1 100644
--- a/blender/film.py
+++ b/blender/film.py
@@ -37,6 +37,16 @@ def build(t0, t1, W, H, spp):
     st = C('streetscape'); streetscape.ground(st, 330, 1000, .14 if ground else .4, J.Z, J.trail)
     streetscape.dress(st, max(372, y0) if ground else 372, 940, J.Z); street.MERGE.flush(tw); say('streetscape')
     import terrain; te = C('terrain'); [getattr(terrain, f)(te) or say(f) for f in ('hill', 'forest', 'lights', 'jumps', 'river', 'town', 'mountains') if hasattr(terrain, f)]; tracks(te)
+    h = C('hero'); hero.team(h); root = bpy.data.objects.new('ROOT', None); h.objects.link(root); root.rotation_mode = 'QUATERNION'
+    for o in list(h.objects):
+        if o is not root and not o.parent: o.parent = root
+    say('sleigh'); sky(S); c = bpy.data.cameras.new('c'); c.clip_end = 30000; c.dof.use_dof = True; c.dof.aperture_fstop = 3.2; co = bpy.data.objects.new('c', c); S.collection.objects.link(co); S.camera = co
+    S.render.engine = 'CYCLES'; Y = S.cycles; Y.samples = spp; Y.use_adaptive_sampling = True; Y.adaptive_threshold = .03; Y.use_denoising = True; Y.denoiser = 'OPENIMAGEDENOISE'; Y.max_bounces = 6; Y.diffuse_bounces = 2; Y.glossy_bounces = 2; Y.transmission_bounces = 2; Y.transparent_max_bounces = 20; Y.sample_clamp_indirect = 3; Y.use_light_tree = True; Y.caustics_reflective = Y.caustics_refractive = False; S.render.use_persistent_data = True; S.cycles_curves.shape = 'RIBBONS'
+    S.render.resolution_x, S.render.resolution_y = W, H; S.view_layers[0].use_pass_mist = True; im = S.render.image_settings; im.media_type = 'MULTI_LAYER_IMAGE'; im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '16'; im.exr_codec = 'DWAA'
+def idle(t, k, on):
+    """Slow head movements of a standing reindeer (neck, head angle); whole cycles in J.LOOP, so the resting shot repeats without a jump."""
+    w = 2 * math.pi * (t - J.LOOP[0]) / (J.LOOP[1] - J.LOOP[0]); f = 1 + int(k * 97) % 3; dip = max(0, math.cos(w + k * 40)) ** 14; look = max(0, math.cos(w + k * 40 + 2.4)) ** 10
+    return on * (.05 * math.sin(f * w + k * 25) - .42 * dip + .10 * look), on * (.06 * math.sin((f + 1) * w + k * 31) - .25 * dip + .12 * look)
 _snow = []
 def snow(x, y):
     """Height of the hill's snow as it is rendered (None off the crest); terrain.H is finer than the mesh and differs by some centimetres."""
@@ -62,23 +72,13 @@ def tracks(col):
         run = N.m('MULTIPLY', N.step(N.m('ABSOLUTE', N.m('SUBTRACT', a, .52)), .075, .035), since(1., .3)); hoof = N.m('MULTIPLY', N.step(N.n('TexVoronoi', {'feature': 'F1'}, Vector=G, Scale=2.6).outputs['Distance'], .30, .18), N.m('MULTIPLY', N.step(a, .95, .7), since(10., 7.)))
         sh = principled(N, Base_Color=N.mix(run, (.62, .69, .84, 1), (.42, .50, .70, 1)), Roughness=.6); N.out(N.n('MixShader', i0=N.m('MULTIPLY', touch, N.m('MAXIMUM', N.m('MULTIPLY', run, .85), N.m('MULTIPLY', hoof, .6))), i1=N.n('BsdfTransparent'), i2=sh))
     o = mesh(col, 'crest_tracks', V, [F], [mat('crest_tracks', f)], attrs=dict(x=np.tile(X, n), l=np.repeat(L, k)), smooth=True); o.visible_shadow = o.visible_diffuse = False
-    h = C('hero'); hero.team(h); root = bpy.data.objects.new('ROOT', None); h.objects.link(root); root.rotation_mode = 'QUATERNION'
-    for o in list(h.objects):
-        if o is not root and not o.parent: o.parent = root
-    say('sleigh'); sky(S); c = bpy.data.cameras.new('c'); c.clip_end = 30000; c.dof.use_dof = True; c.dof.aperture_fstop = 3.2; co = bpy.data.objects.new('c', c); S.collection.objects.link(co); S.camera = co
-    m = bpy.data.materials.get('crest_tracks')
-    if m: m.node_tree.nodes['NOW'].outputs[0].default_value = float(J.at(t)[1])
-    settle(r, [a for a in bpy.data.objects if 'ph' in a], t, air)
-    S.render.engine = 'CYCLES'; Y = S.cycles; Y.samples = spp; Y.use_adaptive_sampling = True; Y.adaptive_threshold = .03; Y.use_denoising = True; Y.denoiser = 'OPENIMAGEDENOISE'; Y.max_bounces = 6; Y.diffuse_bounces = 2; Y.glossy_bounces = 2; Y.transmission_bounces = 2; Y.transparent_max_bounces = 20; Y.sample_clamp_indirect = 3; Y.use_light_tree = True; Y.caustics_reflective = Y.caustics_refractive = False; S.render.use_persistent_data = True; S.cycles_curves.shape = 'RIBBONS'
-    S.render.resolution_x, S.render.resolution_y = W, H; S.view_layers[0].use_pass_mist = True; im = S.render.image_settings; im.media_type = 'MULTI_LAYER_IMAGE'; im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '16'; im.exr_codec = 'DWAA'
-def idle(t, k, on):
-    """Slow head movements of a standing reindeer (neck, head angle); whole cycles in J.LOOP, so the resting shot repeats without a jump."""
-    w = 2 * math.pi * (t - J.LOOP[0]) / (J.LOOP[1] - J.LOOP[0]); f = 1 + int(k * 97) % 3; dip = max(0, math.cos(w + k * 40)) ** 14; look = max(0, math.cos(w + k * 40 + 2.4)) ** 10
-    return on * (.05 * math.sin(f * w + k * 25) - .42 * dip + .10 * look), on * (.06 * math.sin((f + 1) * w + k * 31) - .25 * dip + .12 * look)
 def pose(S, t):
     import hero; p, yaw, pitch, roll, ph, air = J.sleigh(t); r = bpy.data.objects['ROOT']; r.location = p + np.array([0, 0, .015]); r.rotation_quaternion = (Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(pitch, 3, 'X') @ Matrix.Rotation(roll, 3, 'Y')).to_quaternion()
     for a in bpy.data.objects:
         if 'ph' in a: q = ph + a['ph']; go = J.gait(t); hero.set_pose(a, q, (1 + .25 * air) * go, idle(t, a['ph'], 1 - go)); a.location.z = .02 * go + .035 * go * math.sin(4 * math.pi * q + .6) + air * .10 * math.sin(t * 1.7 + a['ph'] * 9)
+    m = bpy.data.materials.get('crest_tracks')
+    if m: m.node_tree.nodes['NOW'].outputs[0].default_value = float(J.at(t)[1])
+    settle(r, [a for a in bpy.data.objects if 'ph' in a], t, air)
     c, l, f = J.camera(t); o = S.camera; o.location = c; o.rotation_euler = Vector(l - c).to_track_quat('-Z', 'Y').to_euler(); o.data.lens = f; o.data.dof.focus_distance = float(np.linalg.norm(p - c))
 def frames(out, F):
     F = list(F); import fast; S = bpy.context.scene; fast.apply(S, 'hero'); S.cycles.debug_bvh_type = 'STATIC_BVH'; S.cycles.debug_use_compact_bvh = True; S.cycles.samples = int(os.environ.get('SPP', S.cycles.samples)); S.render.use_persistent_data = len(F) > 4; print('READY', mem(), 'GB', flush=True)
diff --git a/blender/journey.py b/blender/journey.py
index 34e4a1a..b7ba541 100644
--- a/blender/journey.py
+++ b/blender/journey.py
@@ -56,10 +56,11 @@ def sleigh(t):
 _ph = np.r_[0, np.cumsum(np.diff(T_) * np.minimum(SP[1:], 5.6) / 2.53)]
 phase = lambda t: np.interp(t, T_, _ph)
 # On Lincoln the camera keeps to one side so the team shows, and crosses behind the sleigh only once, from above.
+# At the top of the hill (e - 20) it stays close behind the sleigh, clear of the spruces on the right, and swings out only after the landing.
 # camera, relative to the sleigh's smoothed heading: back, side (+ right), height above the sleigh, look-ahead, look height, lens; one row per moment
 def K():
     tl = TLIFT + 2.2; e = ARR; d = TDOWN; Y = lambda y: float(T_[np.argmin(np.abs(P[:, 1] - y) + 9 * np.abs(P[:, 0]) + 99 * (P[:, 1] < 420))])
-    return np.array([(0, 9.5, 2, 3, 6, 1.4, 27), (HOLD + 7, 10, 2.2, 2.6, 6, 1.4, 27), (HOLD + 14, 12, 4, 3, 7, .8, 26), (HOLD + 24, 13, 5.5, 4.4, 8, -.4, 25), (d - 16, 12, 4.0, 4.2, 9, -.2, 25), (d - 5, 10, 2.2, 3.0, 8, .8, 27), (d + 3, 8.6, 2.6, 3.0, 6, 1.3, 28), (Y(497), 8.0, 3.0, 2.7, 6, 1.4, 28), (Y(571), 9.0, 2.2, 3.7, 7, 1.4, 28), (Y(655), 8.4, -2.4, 3.5, 6, 1.4, 28), (tl - 9, 8.6, -3.0, 2.9, 7, 1.6, 28), (tl + 1.5, 9.5, -3.6, 1.9, 8, 2.2, 26), (tl + 7, 11, -4.0, 2.2, 7, 1.6, 26), (tl + 15, 12, -4.5, 3.6, 6, .4, 27), (tl + 24, 12, -3.0, 4.2, 8, .4, 28), (tl + 34, 11, 2.5, 3.0, 8, 1.4, 28), (e - 20, 10.5, 3.5, 2.6, 7, 1.4, 28), (e - 11, 11, 6, 3.4, 4, 1.2, 27), (e - 3, 9, 13, 5, 3, 1., 26), (e + 5, 8, 15, 6, 3, 1., 26)], float)
+    return np.array([(0, 9.5, 2, 3, 6, 1.4, 27), (HOLD + 7, 10, 2.2, 2.6, 6, 1.4, 27), (HOLD + 14, 12, 4, 3, 7, .8, 26), (HOLD + 24, 13, 5.5, 4.4, 8, -.4, 25), (d - 16, 12, 4.0, 4.2, 9, -.2, 25), (d - 5, 10, 2.2, 3.0, 8, .8, 27), (d + 3, 8.6, 2.6, 3.0, 6, 1.3, 28), (Y(497), 8.0, 3.0, 2.7, 6, 1.4, 28), (Y(571), 9.0, 2.2, 3.7, 7, 1.4, 28), (Y(655), 8.4, -2.4, 3.5, 6, 1.4, 28), (tl - 9, 8.6, -3.0, 2.9, 7, 1.6, 28), (tl + 1.5, 9.5, -3.6, 1.9, 8, 2.2, 26), (tl + 7, 11, -4.0, 2.2, 7, 1.6, 26), (tl + 15, 12, -4.5, 3.6, 6, .4, 27), (tl + 24, 12, -3.0, 4.2, 8, .4, 28), (tl + 34, 11, 2.5, 3.0, 8, 1.4, 28), (e - 20, 9.5, .6, 4.0, 10, .6, 28), (e - 11, 9, 4, 3.4, 2.2, .7, 27), (e - 3, 9, 13, 5, 3, 1., 26), (e + 5, 8, 15, 6, 3, 1., 26)], float)
 KEY = K(); _k = PchipInterpolator(KEY[:, 0], KEY[:, 1:])
 _m = P[-1] + 4.5 * way(ARR); _r = math.radians(REST_AT)
 REST = (_m - 19 * np.array([math.cos(_r), math.sin(_r), 0]) + np.array([0, 0, 7.]), (math.radians(REST_LOOK), math.radians(-7.5)), 26.)      # the resting camera: place, direction, lens
```
