# Test drive, round 2: film 222 to 262 s, and the street at 82 to 92 s

**Result: everything passes after three small code changes. One of them is new to you: door frames in `rooted()`.**
Code: eda8b75 + your repair d65ab6a + my camera rows + the door fix. film.py on your branch and my repair were identical, so I used yours.

| Job | Result |
|---|---|
| Fresh build 222 to 262 s | eda8b75 stopped with `NameError: name 'C' is not defined`; with the repair: passed, 135 s, 3.8 GB, 8038 objects |
| Camera clear of the spruces | passed: nearest bough 4.31 m (was 1.35), nearest trunk 5.83 m (was 2.76); no tree removed |
| `rooted()` | runs to the end; light showed under three doors, **fixed and compared before and after** |
| Moving preview 226 to 250 s | passed: no jolts, tracks appear naturally, lamp heads steady |
| Resting view 6660 | delivered; the tall spruce stands at the left |

## Camera (journey.py, `K()`)
- Rows (e - 20) and (e - 11) changed: the camera stays close behind the sleigh at the top of the hill and swings out only after the landing.
- `testdrive.py` on this scene, 214 to 257 s: 179 positions, no problems.
- Camera turn 190 to 258 s: 8.994 degrees/s (was 8.998). Peak acceleration 1.8837 m/s2 (was 1.8812, at 199.2 s): 0.1 % higher, not lower. Maxima over the whole route are unchanged.
- In the preview the spruces pass at the right edge and never cover the team.

## Buildings set into the ground (film.py, `rooted()`)
- Log line of the street scene: 54 buildings, 12156 corners set into the ground; with the fix 12871.
- **Fault:** light shone through under the corner door of 842 and both its doors on 9th Street (up to 22 cm). Cause: these frames begin 2 cm above the base of the building, and `rooted()` only took corners within 4 mm of it.
- **Fix:** it now takes everything up to 2.5 cm. 842's three doors are closed, 845's side door sits on the snow, nothing else changed in the pictures (sheet_doors_before_after.jpg, left before, right after).
- Not wider on purpose: at 4.5 cm it also stretches the feet of the clothes racks and benches behind the shop windows.
- Measured on the 82 to 92 s buildings: nothing moves sideways. With the fix, 3 objects have slanting or flat edges that stretch, each 11 cm wide at most: two dark parts of 828 and one stucco part of 818. I did not take a close picture of these two houses.
- Left as they are: two small planks at 830 (start 15 cm up, probably meant to) and thin trim at 845. Neither shows as a gap in the stills.
- Stills looked at, both sides: 842 (corner and 9th Street), 845, 902 and 903 on 9th Street, 830, 912, 821. Doors, windows, signs, columns, benches and trees are straight. The 912 still looks through the shelter there, so it shows little of the wall's foot. One more view (813) came out black because my camera stood inside an object; 821 replaces it.
- The scene of the preview and the still was built before the door fix. The town is far away there, so I did not rebuild it.

## Moving preview 226 to 250 s (640x360, 8 samples, 8 per second)
- **Landing:** measured at all 24 frames per second. The sleigh sinks 28 cm in about 0.9 s from first contact (231.3 s), at most 4.0 m/s2, less than half of gravity. After 235 s it stays under 0.25 m/s2. Reindeer: 5.0 cm change of step per frame at touch-down against 4.2 cm in their normal trot, so nothing stands out.
- **Tracks:** they start at touch-down and come out from behind the runners; hoof prints lie between them.
- **Lamp heads:** same shape and brightness from picture to picture while the camera moves.
- **Brightness:** changes by at most 1.8 of 255 between pictures, no flicker.
- Snowfall looks coarser at this small size than in the 1080p still.

## Resting view: what would still give it away over an hour, in order
1. **Nothing else lives.** Only the team and the snowfall move. The town is frozen: no car drives, no window goes on or off, no smoke rises. The team's movement repeats every 60 seconds, which is about 55 times in an hour. 2. **The reindeer.** All eight stand in the same pose with the same legs and almost the same antlers; the coats are nearly black and flat, and the legs look like smooth dark sticks. 3. **The harness.** The straps are straight rods, and some end in the air behind the animals (hero.py, already being rebuilt). 4. **The snow under the team.** It is clean: no trodden patch, no snow on the hooves, little sparkle, although eight animals have stood there for an hour. No snow gathers on their backs or on the sleigh either. 5. **Santa up close.** The face is hardly readable and the mittens are grey balls with dark spots. 6. **The town's windows.** Nearly every house is lit, in the same colour and strength, on plain dark boxes. 7. **The far slopes.** Tree patches have hard, even edges. The sky, the light, the lamps and the hill itself hold up well.

If you change only one thing, let something small happen in the town: a few cars with headlights on the road by the river, some windows switching, smoke from a few chimneys, all with cycles much longer than 60 s.

## Notes for others (nothing changed there)
- hero.py: points 2, 3 and 5.  terrain.py: points 6 and 7, and trodden snow around the resting place.

## Time and memory
| Step | Time | Memory |
|---|---|---|
| Build 222 to 262 s | 135 s | 3.8 GB |
| Build 82 to 92 s | 169 s, with the fix 166 s | 4.5 GB |
| Preview, 192 pictures | 17.0 s each on average (render 15.6 s) | 7.4 GB |
| Still 1920x1080, 24 samples | 273 s | 4.8 GB |
| Sidewalk stills 960x540, 16 samples | 59 to 103 s each | 8.8 to 9.5 GB |

## Changes since d65ab6a (your branch now)
```diff
diff --git a/blender/film.py b/blender/film.py
index eb8cfc1..e49fee5 100644
--- a/blender/film.py
+++ b/blender/film.py
@@ -15,11 +15,11 @@ def sky(S):
     w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; nt = w.node_tree; N = Net(nt); bg = nt.nodes['Background']; im = bpy.data.images.load(kit.A + '/hdri/qwantani_dusk_2_puresky.hdr'); mp = N.n('Mapping', Vector=N.n('TexCoord').outputs['Generated']); mp.inputs['Rotation'].default_value[2] = 1.9; tx = N.n('TexEnvironment', {'image': im}, Vector=mp.outputs[0]); base = N.mix(1., tx.outputs[0], (.45, .62, 1.15, 1), 'MULTIPLY')
     g = N.n('TexCoord').outputs['Generated']; v = N.n('TexVoronoi', {'feature': 'F1'}, Vector=g, Scale=210.); st = N.m('MULTIPLY', N.step(v.outputs['Distance'], .075, .0), N.step(N.n('SeparateXYZ', Vector=g).outputs[2], .16, .5)); st = N.m('MULTIPLY', st, N.step(N.n('SeparateColor', i0=v.outputs['Color']).outputs[0], .5, 1.)); nt.links.new(N.mix(1., base, N.n('CombineColor', i0=st, i1=st, i2=st).outputs[0], 'ADD'), bg.inputs[0]); bg.inputs[1].default_value = .10; w.mist_settings.start = 0; w.mist_settings.depth = 400; w.mist_settings.falloff = 'LINEAR'
 def rooted(base, deep=.6):
-    """The buildings are level but the street climbs 2 to 3 %, so their low end would hang in the air: every upright standing on the ground is carried on below it."""
+    """The buildings are level but the street climbs 2 to 3 %, so their low end would hang in the air: every upright standing on the ground is carried on below it (door frames begin 2 cm up, furniture 4 cm)."""
     bpy.context.view_layer.update(); n = 0
     for o, z in base:
         if o.type != 'MESH' or o.data.users > 1 or not o.data.vertices: continue
-        me = o.data; M = np.array(o.matrix_world); v = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); w = v @ M[2, :3] + M[2, 3]; low = np.abs(w - z) < .004
+        me = o.data; M = np.array(o.matrix_world); v = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); w = v @ M[2, :3] + M[2, 3]; low = (w > z - .004) & (w < z + .025)
         if not low.any(): continue
         e = np.empty(len(me.edges) * 2, 'i'); me.edges.foreach_get('vertices', e); e = e.reshape(-1, 2); up = np.zeros(len(v), bool); d = w[e[:, 1]] - w[e[:, 0]]; up[e[d > .02, 0]] = True; up[e[d < -.02, 1]] = True; q = low & up
         if q.any(): v[q] -= np.linalg.inv(M[:3, :3])[:, 2] * deep; me.vertices.foreach_set('co', v.ravel()); me.update(); n += int(q.sum())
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

## All changes since eda8b75
```diff
diff --git a/blender/film.py b/blender/film.py
index 8378e6a..e49fee5 100644
--- a/blender/film.py
+++ b/blender/film.py
@@ -15,11 +15,11 @@ def sky(S):
     w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; nt = w.node_tree; N = Net(nt); bg = nt.nodes['Background']; im = bpy.data.images.load(kit.A + '/hdri/qwantani_dusk_2_puresky.hdr'); mp = N.n('Mapping', Vector=N.n('TexCoord').outputs['Generated']); mp.inputs['Rotation'].default_value[2] = 1.9; tx = N.n('TexEnvironment', {'image': im}, Vector=mp.outputs[0]); base = N.mix(1., tx.outputs[0], (.45, .62, 1.15, 1), 'MULTIPLY')
     g = N.n('TexCoord').outputs['Generated']; v = N.n('TexVoronoi', {'feature': 'F1'}, Vector=g, Scale=210.); st = N.m('MULTIPLY', N.step(v.outputs['Distance'], .075, .0), N.step(N.n('SeparateXYZ', Vector=g).outputs[2], .16, .5)); st = N.m('MULTIPLY', st, N.step(N.n('SeparateColor', i0=v.outputs['Color']).outputs[0], .5, 1.)); nt.links.new(N.mix(1., base, N.n('CombineColor', i0=st, i1=st, i2=st).outputs[0], 'ADD'), bg.inputs[0]); bg.inputs[1].default_value = .10; w.mist_settings.start = 0; w.mist_settings.depth = 400; w.mist_settings.falloff = 'LINEAR'
 def rooted(base, deep=.6):
-    """The buildings are level but the street climbs 2 to 3 %, so their low end would hang in the air: every upright standing on the ground is carried on below it."""
+    """The buildings are level but the street climbs 2 to 3 %, so their low end would hang in the air: every upright standing on the ground is carried on below it (door frames begin 2 cm up, furniture 4 cm)."""
     bpy.context.view_layer.update(); n = 0
     for o, z in base:
         if o.type != 'MESH' or o.data.users > 1 or not o.data.vertices: continue
-        me = o.data; M = np.array(o.matrix_world); v = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); w = v @ M[2, :3] + M[2, 3]; low = np.abs(w - z) < .004
+        me = o.data; M = np.array(o.matrix_world); v = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); w = v @ M[2, :3] + M[2, 3]; low = (w > z - .004) & (w < z + .025)
         if not low.any(): continue
         e = np.empty(len(me.edges) * 2, 'i'); me.edges.foreach_get('vertices', e); e = e.reshape(-1, 2); up = np.zeros(len(v), bool); d = w[e[:, 1]] - w[e[:, 0]]; up[e[d > .02, 0]] = True; up[e[d < -.02, 1]] = True; q = low & up
         if q.any(): v[q] -= np.linalg.inv(M[:3, :3])[:, 2] * deep; me.vertices.foreach_set('co', v.ravel()); me.update(); n += int(q.sum())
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
