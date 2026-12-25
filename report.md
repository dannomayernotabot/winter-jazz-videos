# Test drive, film time 128 to 154 s

Commit 9b500a7. Data fingerprints match (frontages dfe1b16d68db, assets 378 b508ddad4c53, fonts 4a5340121b92).
Command: `preview.py ... 128 154 fps=8 size=640x360 spp=8 persist=1`. The script itself had no fault.

## Time and memory (4 cores, 15 GB, no restart needed)
- Setup 60 s, scene build 123 s, 208 pictures, 2784 s in all
- 12.8 s per picture (11.7 s render, 1.1 s grade); the first took 17 s
- Render process 7.85 to 8.05 GB, steady; all processes together at most 8.24 GB

## Problems, most noticeable first
1. **147 to 154 s: the team cannot be seen at the take-off.** The camera is low and straight behind, so the sleigh's back hides
   the reindeer, and what is seen is a red box hovering. Cause: `journey.py` K(), row `tl + 1.5` (1.4 m to the side, 1.4 m up).
   With 3.4 m and 1.9 m all four pairs, their legs and the climbing line are in view. Six test pictures between 148 and 153.5 s:
   nothing in the way. Camera turning speed for 140 to 155 s rises from 1.4 to at most 2.9 degrees/s, still calm.
   This is a framing choice, so it is the film makers' call.
2. **150.5 to 153 s: the climb sags right after lift-off.** Rise in m/s every half second from 150: .31 .28 .21 .16 .18 .32 .66.
   Cause: `journey.py` sleigh(), the hover movement `bob` reaches full strength within 30 m and happens to swing down there (46 cm
   from 150.5 to 153 s). Fix: let it grow gently over 120 m. Then: .25 .31 .36 .39 .43 .48 .56 .71, always rising. It also evens out
   the descent before the touch-down (about 74 to 80 s). Lowest flight clearance 2.9 m instead of 3.1 m. Checked by numbers; the six test
   pictures of point 1 include it, but it was not watched as a moving clip.
3. **Whole street, clearest 134 to 144 s and from 152 s: crawling grey specks around the lit tree crowns and roof railings.**
   Cause: `grade.py` takes the haze from the Mist pass, which is not denoised, and switches haze strength hard at 395 m, so single
   samples on twigs turn into dots. Fix: smooth that pass slightly and fade the switch between 330 and 395 m. Compared on two
   pictures: specks gone, antlers and sleigh unchanged. Needs a look at final size.

## Minor or no action
- Hind hooves sweep about 1.5 m per stride where the ground passes 2.5 m, so they slide (estimated from hero.pose()). Mostly
  hidden here; more visible with the camera of point 1.
- Far lit trees are smeared and signs look like blank white bars in this preview. Test cuts at 1920 and 1600 wide are crisp and the big
  signs can be read, so this is only the small preview size.

## What looked good
Traffic lights, gas station, wrapped trees, shop fronts, parked cars under snow, the courthouse lawn, runner tracks that end at the
lift-off, front of the team lifting first, steady exposure. No pops, jumps, black faces or collisions seen in about 45 pictures
viewed; brightness changes smoothly over all 208.

## Diff (points 1 to 3; applies to 9b500a7 with `git apply --unidiff-zero`)
```diff
--- a/blender/journey.py
+++ b/blender/journey.py
@@ -55 +55 @@
-    air = float(min(np.clip(off(t) / 30, 0, 1), np.clip((A_[-1] - 28 - at(t)[1]) / 30, 0, 1))); sp = speed(t); pitch = math.atan2(v[2], math.hypot(v[0], v[1])); roll = float(np.clip(math.atan(sp * dy / .4 / 9.8), -.5, .5)) * -air * .8; bob = air * .35 * math.sin(t * 1.1); return p + np.array([0, 0, bob]), yaw, pitch, roll, float(phase(t)), air
+    air = float(min(np.clip(off(t) / 30, 0, 1), np.clip((A_[-1] - 28 - at(t)[1]) / 30, 0, 1))); sp = speed(t); pitch = math.atan2(v[2], math.hypot(v[0], v[1])); roll = float(np.clip(math.atan(sp * dy / .4 / 9.8), -.5, .5)) * -air * .8; h = float(np.clip(min(off(t), A_[-1] - 28 - at(t)[1]) / 120, 0, 1)); bob = h * h * (3 - 2 * h) * .35 * math.sin(t * 1.1); return p + np.array([0, 0, bob]), yaw, pitch, roll, float(phase(t)), air
@@ -61 +61 @@
-    return np.array([(0, 9.5, 2, 3, 6, 1.4, 27), (HOLD + 7, 10, 2.2, 2.6, 6, 1.4, 27), (HOLD + 14, 12, 4, 3, 7, .8, 26), (HOLD + 24, 13, 5.5, 4.4, 8, -.4, 25), (d - 16, 12, 4.0, 4.2, 9, -.2, 25), (d - 5, 10, 2.2, 3.0, 8, .8, 27), (d + 3, 8.4, 1.6, 2.8, 6, 1.3, 28), (Y(497), 7.2, -1.8, 2.5, 6, 1.4, 29), (Y(571), 8.6, 1.9, 3.5, 7, 1.5, 28), (Y(655), 7.0, -1.2, 2.4, 6, 1.5, 30), (tl - 9, 8.5, 1.0, 2.9, 8, 1.8, 28), (tl + 1.5, 9.5, 1.4, 1.4, 8, 2.2, 26), (tl + 7, 11, 2.5, 1.8, 7, 1.6, 26), (tl + 15, 12, -4.5, 3.6, 6, .4, 27), (tl + 24, 12, -3.0, 4.2, 8, .4, 28), (tl + 34, 11, 2.5, 3.0, 8, 1.4, 28), (e - 20, 10.5, 3.5, 2.6, 7, 1.4, 28), (e - 11, 11, 6, 3.4, 4, 1.2, 27), (e - 3, 9, 13, 5, 3, 1., 26), (e + 5, 8, 15, 6, 3, 1., 26)], float)
+    return np.array([(0, 9.5, 2, 3, 6, 1.4, 27), (HOLD + 7, 10, 2.2, 2.6, 6, 1.4, 27), (HOLD + 14, 12, 4, 3, 7, .8, 26), (HOLD + 24, 13, 5.5, 4.4, 8, -.4, 25), (d - 16, 12, 4.0, 4.2, 9, -.2, 25), (d - 5, 10, 2.2, 3.0, 8, .8, 27), (d + 3, 8.4, 1.6, 2.8, 6, 1.3, 28), (Y(497), 7.2, -1.8, 2.5, 6, 1.4, 29), (Y(571), 8.6, 1.9, 3.5, 7, 1.5, 28), (Y(655), 7.0, -1.2, 2.4, 6, 1.5, 30), (tl - 9, 8.5, 1.0, 2.9, 8, 1.8, 28), (tl + 1.5, 9.5, 3.4, 1.9, 8, 2.2, 26), (tl + 7, 11, 2.5, 1.8, 7, 1.6, 26), (tl + 15, 12, -4.5, 3.6, 6, .4, 27), (tl + 24, 12, -3.0, 4.2, 8, .4, 28), (tl + 34, 11, 2.5, 3.0, 8, 1.4, 28), (e - 20, 10.5, 3.5, 2.6, 7, 1.4, 28), (e - 11, 11, 6, 3.4, 4, 1.2, 27), (e - 3, 9, 13, 5, 3, 1., 26), (e + 5, 8, 15, 6, 3, 1., 26)], float)
--- a/blender/grade.py
+++ b/blender/grade.py
@@ -3 +3 @@
-from scipy.ndimage import gaussian_filter, zoom
+from scipy.ndimage import gaussian_filter, median_filter, zoom
@@ -29 +29 @@
-    img = g('Combined')[..., :3]; m = g('Mist'); m = m[..., 0] if m.ndim == 3 else m; dist = m * 400; H, W = m.shape
+    img = g('Combined')[..., :3]; m = g('Mist'); m = m[..., 0] if m.ndim == 3 else m; m = gaussian_filter(median_filter(m, 3), .7); dist = m * 400; H, W = m.shape      # this pass is not denoised: single samples on twigs and railings made specks
@@ -31 +31 @@
-    fg = 1 - np.exp(-(np.minimum(dist, 330) / 210) ** 1.3); fg *= np.where(dist > 395, .55, 1); hz = np.linspace(0, 1, H)[:, None]; sky = np.array([.030, .046, .090]); wide = gaussian_filter(img, (H / 9, H / 9, 0)); img = img * (1 - fg[..., None] * .82) + (sky + wide * .55) * (fg[..., None] * .82)
+    fg = 1 - np.exp(-(np.minimum(dist, 330) / 210) ** 1.3); fg *= 1 - .45 * np.clip((dist - 330) / 65, 0, 1); hz = np.linspace(0, 1, H)[:, None]; sky = np.array([.030, .046, .090]); wide = gaussian_filter(img, (H / 9, H / 9, 0)); img = img * (1 - fg[..., None] * .82) + (sky + wide * .55) * (fg[..., None] * .82)
```

# Interim note, second round (commit a1cee4c): haze correction
Point 3 above has a side effect: thin antlers against the sky turn pale. Use this instead (on top of a1cee4c, `git apply --unidiff-zero`):
```diff
diff --git a/blender/grade.py b/blender/grade.py
index 99ba93b..e18ee6a 100644
--- a/blender/grade.py
+++ b/blender/grade.py
@@ -3 +3 @@ import sys, math, os, numpy as np, OpenEXR
-from scipy.ndimage import gaussian_filter, median_filter, zoom
+from scipy.ndimage import gaussian_filter, maximum_filter, minimum_filter, zoom
@@ -29 +29 @@ def grade(src, dst, t=0., cam=STILL):
-    img = g('Combined')[..., :3]; m = g('Mist'); m = m[..., 0] if m.ndim == 3 else m; m = gaussian_filter(median_filter(m, 3), .7); dist = m * 400; H, W = m.shape      # this pass is not denoised: single samples on twigs and railings made specks
+    img = g('Combined')[..., :3]; m = g('Mist'); m = m[..., 0] if m.ndim == 3 else m; dist = m * 400; H, W = m.shape
@@ -31 +31,2 @@ def grade(src, dst, t=0., cam=STILL):
-    fg = 1 - np.exp(-(np.minimum(dist, 330) / 210) ** 1.3); fg *= 1 - .45 * np.clip((dist - 330) / 65, 0, 1); hz = np.linspace(0, 1, H)[:, None]; sky = np.array([.030, .046, .090]); wide = gaussian_filter(img, (H / 9, H / 9, 0)); img = img * (1 - fg[..., None] * .82) + (sky + wide * .55) * (fg[..., None] * .82)
+    # a pixel half twig (or antler), half sky has a distance in between, where nothing is: mix the haze of the nearest and the farthest thing around it instead of taking the haze of that empty place
+    FG = lambda d: (1 - np.exp(-(np.minimum(d, 330) / 210) ** 1.3)) * (1 - .45 * np.clip((d - 330) / 65, 0, 1)); lo, hi = minimum_filter(dist, 5), maximum_filter(dist, 5); fg = FG(lo) + (FG(hi) - FG(lo)) * (dist - lo) / np.maximum(hi - lo, 1e-3); hz = np.linspace(0, 1, H)[:, None]; sky = np.array([.030, .046, .090]); wide = gaussian_filter(img, (H / 9, H / 9, 0)); img = img * (1 - fg[..., None] * .82) + (sky + wide * .55) * (fg[..., None] * .82)
```
