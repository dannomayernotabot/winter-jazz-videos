# Preview 82 to 105 s (Lincoln Avenue, 10th to 8th Street)
Commit 9b500a7. 640x360, 8 fps, 8 samples, 184 pictures, none missing. Data fingerprints matched. preview.py needed no fix.

## Timings and memory (4 cores, 15 GB)
- Build 172 s, 4.5 GB. Whole run 4094 s.
- persist=1: median 18.4 s render, 19.9 s with grading; first picture 29 s; range 16 to 36 s (the slow ones ran beside my small tests). Own memory 8.6 to 8.84 GB, no steady growth.
- persist=0, two pictures: 24.4 and 23.7 s render; 5.8 and 6.7 GB.

## Problems, most noticeable first
1. **Black headless figures in lit shop windows** (82-84, 90-91, 94-99, 101-105 s; both sides, also the theatre). They are dressed mannequins lit only from behind. `blocks/b800l.py`, `stock()`. Fix: soft light just inside the glass. Tested on 902 and 813.
2. **Lit tree crowns re-form from picture to picture** (all along; clear at 90.5-91.1 s). Too few samples on bulbs smaller than a pixel, then the denoiser. Mostly a preview effect. Same picture, two noise seeds, mean difference in the left / right crowns (0-255): 640x360 at 8 samples 21 / 16; 640x360 at 24 samples 16 / 13; 1280x720 at 12 samples 13 / 11. Clearly calmer, not zero: check two seconds at final settings before the long render. 1280x720 at 12 samples took 74 s a picture, 9.2 GB. No code fix.
3. **Pale dotted one-pixel outline** on roofs and twigs against the sky (all along; clear at 91-96 s). `grade.py` line 31: a pixel half roof, half sky has a mean distance that gets far too much haze. Fix: mix the two hazes. Tested on one raw picture: outline gone, 1188 pixels changed by more than 8.
4. **Theatre marquee blown out**, lettering unreadable (92-101 s). `blocks/b800r.py`, `panel = glow(..., 1.5)`. At .45 the lettering reads and it still glows. Tested.
5. **Dark gap under buildings** (82.6-83 s left, 101.5 s left). Buildings are level at the street height of their middle, but the street climbs 2 to 3 %, so the low end hangs about 20 cm in the air. `facade.py`, `F.done`. Fix: foundation strip under the front. Tested on 902 only. Not covered: side walls, the `W` walls of the 900 block, and the `G` buildings of the 700 block, which have their own `done`.
6. **Hooves slip a little** (calculated, not seen from this camera). `hero.py pose()`: near the ground the front hooves move up to about 2.6 m/s backwards over the snow, and the lowest point is about 4 cm above the road datum. Matters only for a side view. No fix made.

## Looked good
Smooth camera swing with the sleigh never hidden; runner tracks; snow-loaded cars; red brick corner at 9th Street; signals consistent (green ahead, red across); ski hill behind the street; steady exposure (sky brightness jitter at most 2.5 of 255). No pops, collisions or black faces seen; the largest single-picture jumps were lamps and signals leaving the frame.

Not checked: testdrive.py, and motion finer than 8 pictures per second.

## Fixes as one diff (applies to 9b500a7)
```diff
diff -ru -x __pycache__ a/blender/blocks/b800l.py fixed/blender/blocks/b800l.py
--- a/blender/blocks/b800l.py	2026-12-25 02:24:53.241721533 +0000
+++ b/blender/blocks/b800l.py	2026-12-25 03:19:07.770604774 +0000
@@ -152,6 +152,7 @@
             for g in (-1, 1):
                 q = x + g * w / n * .46
                 if x0 + .2 < q < x1 - .2 and (g > 0 or i == 0): pile(q, -.42, z) if R.random() < (.35 if kind == 'west' else .8) else [boot(b, q + e, -.45, z, cc) for cc in [R.choice([(.25, .1, .04), (.06, .035, .025), (.34, .18, .08)])] for e in (-.065, .065)]
+    if kind in ('clothes', 'west', 'ski'): L = light(col, M @ Vector(((x0 + x1) / 2, -.24, z1 - .12)), 25 * w, w * .8, (1, .7, .42), rot=M.to_3x3().to_4x4() @ Matrix.Rotation(-.8, 4, 'X'), sy=.1); L.visible_camera = False      # from the glass inwards: lit only from behind, dark-dressed mannequins looked like black headless figures
     light(col, M @ Vector(((x0 + x1) / 2, -1.6, z1 - .1)), (60 if kind == 'bar' else 95) * w, w * .7, (1, .64, .34), sy=1.6); kind == 'bar' or bulbs(col, [M @ Vector((x0 + .1 + i * .16, -.16, z1 - .12 - .05 * math.sin(i * .9))) for i in range(int((w - .1) / .16))], GOLD, .011)
 class W(F):
     """A facade facing any way: L and R are its lower corners (world x, s) as the viewer sees them."""
diff -ru -x __pycache__ a/blender/blocks/b800r.py fixed/blender/blocks/b800r.py
--- a/blender/blocks/b800r.py	2026-12-25 02:24:53.241721533 +0000
+++ b/blender/blocks/b800r.py	2026-12-25 03:19:07.770823056 +0000
@@ -176,7 +176,7 @@
     f.box(c - 1.6, c + 1.6, y - .06, y + .01, 2.2, 2.32, oak); [f.box(c - k, c + k, y - .05, y - .03 + .004 * i, 2.45 + i * .11, 2.56 + i * .11, nite, 0) for i, k in enumerate((1.0, .75, .48, .2))]; light(col, f.P(c, -.8, 3.0), 40, .6, (1, .66, .36))
     # marquee: rounded lit cabinets either side of a shaped centre (sizes read off a photo at the wall plane, so scaled for standing nearer the lens)
     M0 = f.M; f.M = f.b.M = M0 @ Matrix.Translation((0, 0, 1.6)) @ Matrix.Diagonal((.93, 1, .93, 1)) @ Matrix.Translation((0, 0, -1.6))
-    yf, z0, z1 = 1.62, 3.1, 5.02; A, Bz = 1.62, yf; el = [(c - 2.34 - A * math.cos(t * PI / 28) ** .7, Bz * math.sin(t * PI / 28) ** .62) for t in range(15)]; lens = [0]; panel = glow((1, .90, .74), 1.5)
+    yf, z0, z1 = 1.62, 3.1, 5.02; A, Bz = 1.62, yf; el = [(c - 2.34 - A * math.cos(t * PI / 28) ** .7, Bz * math.sin(t * PI / 28) ** .62) for t in range(15)]; lens = [0]; panel = glow((1, .90, .74), .45)
     for p, q in zip(el, el[1:]): lens.append(lens[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
     def on(x):   # arc length from the wall -> plan point and outward normal on the left cabinet
         i = max(0, min(13, next((k for k in range(14) if lens[k + 1] >= x), 13))); t = (x - lens[i]) / (lens[i + 1] - lens[i]); p, q = el[i], el[i + 1]; d = Vector((q[0] - p[0], q[1] - p[1])).normalized(); return p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, -d.y, d.x
diff -ru -x __pycache__ a/blender/facade.py fixed/blender/facade.py
--- a/blender/facade.py	2026-12-25 02:24:53.241721533 +0000
+++ b/blender/facade.py	2026-12-25 03:19:07.770330970 +0000
@@ -125,7 +125,9 @@
         m = Mt(m); e = .003; hw = s.w / 2 - e      # surfaces that share a plane render black, so nothing here is flush with the front wall, the deck or the neighbour
         s.b.box(-hw, -hw + .25, -dep, -.3 - e, 0, h - e, m, 0); s.b.box(hw - .25, hw, -dep, -.3 - e, 0, h - e, m, 0); s.b.box(-hw + e, hw - e, -dep - .2, -dep - e, 0, h - 2 * e, m, 0); s.b.box(-hw + .25 + e, hw - .25 - e, -dep, -.3 - e, h - .62, h - .5, plain((.1, .1, .1), .9), 0)
         if roof: snow_slab(s.col, s.T(s.w / 2, -dep / 2 - .15, h - .5), s.w - .5, dep - .3, .42, .3, s.seed, 0)
-    def done(s): s.b.finish()
+    def done(s):
+        if getattr(s, 'side', 0): s.box(0, s.w, -.3, -.035, -.45, 0, 'concrete', 0)      # foundation: the street climbs 2 to 3 %, so the low end of a level building hung in the air
+        s.b.finish()
 
 def interior(f, x0, x1, z0, z1, kind):
     b, col, M = f.b, f.col, f.M
diff -ru -x __pycache__ a/blender/grade.py fixed/blender/grade.py
--- a/blender/grade.py	2026-12-25 02:24:53.241721533 +0000
+++ b/blender/grade.py	2026-12-25 03:19:07.784777191 +0000
@@ -1,6 +1,6 @@
 """Camera finish on the linear render: haze, falling snow, lens glow, AgX film curve. usage: grade.py in.exr out.png frame"""
 import sys, math, os, numpy as np, OpenEXR
-from scipy.ndimage import gaussian_filter, zoom
+from scipy.ndimage import gaussian_filter, zoom, minimum_filter, maximum_filter
 rg = np.random.default_rng(5); NF = 5200; FL = rg.random((NF, 3)); FS = rg.random((NF, 4)); BOX = np.array([26, 32, 11.0])
 def agx(x):
     """AgX base curve (public polynomial fit of Troy Sobotka's transform), linear Rec.709 in, display sRGB out."""
@@ -28,7 +28,8 @@
         c = {n: v for n, v in ch.items() if k in n}; one = next(iter(c.values())); return one if one.ndim == 3 or len(c) == 1 else np.stack([next(v for n, v in c.items() if n.endswith('.' + q) or n.endswith('|' + q)) for q in 'RGB'], -1)
     img = g('Combined')[..., :3]; m = g('Mist'); m = m[..., 0] if m.ndim == 3 else m; dist = m * 400; H, W = m.shape
     # haze: cool distance fog, carrying the scattered glow of the street
-    fg = 1 - np.exp(-(np.minimum(dist, 330) / 210) ** 1.3); fg *= np.where(dist > 395, .55, 1); hz = np.linspace(0, 1, H)[:, None]; sky = np.array([.030, .046, .090]); wide = gaussian_filter(img, (H / 9, H / 9, 0)); img = img * (1 - fg[..., None] * .82) + (sky + wide * .55) * (fg[..., None] * .82)
+    fog = lambda d: (1 - np.exp(-(np.minimum(d, 330) / 210) ** 1.3)) * np.where(d > 395, .55, 1); lo, hi = minimum_filter(dist, 3), maximum_filter(dist, 3); k = (dist - lo) / np.maximum(hi - lo, 1e-3); fg = fog(lo) * (1 - k) + fog(hi) * k;   # a pixel half roof, half sky has a mean distance that belongs to neither: mix the two hazes, not the distances
+    hz = np.linspace(0, 1, H)[:, None]; sky = np.array([.030, .046, .090]); wide = gaussian_filter(img, (H / 9, H / 9, 0)); img = img * (1 - fg[..., None] * .82) + (sky + wide * .55) * (fg[..., None] * .82)
     img = flakes(img, dist, cam, t, cam(t)[2])
     # lens glow
     hot = np.minimum(img, 30); lum = hot.max(-1, keepdims=True); hot = hot * np.clip((lum - .8) / 1.2, 0, 1); bl = sum(wt * gaussian_filter(hot, (H * r, H * r, 0)) for r, wt in ((.0025, .16), (.008, .10), (.025, .065), (.07, .04))); img = img + bl; img = img * 2 ** .75
```
