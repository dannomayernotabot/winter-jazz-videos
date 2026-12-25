# Preview 105 to 128 s: Lincoln Avenue, 8th towards 6th Street

Scene code: commit 9b500a7, unchanged. Data fingerprints matched (frontages dfe1b16d68db, assets 378 b508ddad4c53, fonts 4a5340121b92).
Command: `preview.py ... 105 128 fps=8 size=640x360 spp=8 persist=1`. preview.py needed no fix.

## Timing and memory (4 cores, 15 GB)
- Build 129 s, 4.1 GB. 184 pictures, 18.2 s each on average (16.9 s render), slowest 28.8 s. All together 3489 s.
- Peak of all processes 8.6 GB, sampled every 4 s. No restart; persist=1 was fine.
- Single 1920x1080 pictures at 12 samples: about 165 s and 10 GB each (each also re-synced the scene for a new size or crop, so a long run may be faster).

## Problems, most noticeable first
1. **113 to 119 s, reindeer hidden.** The camera crosses from right to left low and straight behind the sleigh, so the team shrinks to antlers behind Santa; until 128 s only little of it shows. Cause: `blender/journey.py`, K(), row `Y(655)`: side -1.2, height 2.4. Tested fix below (side -2.4, height 3.2), looked at in four single pictures (116, 118, 120, 123 s), not as a moving clip. Time within 0.9 m of the axis falls from 7.4 to 4.4 s in this stretch; largest camera turn (1.52 deg/s) and acceleration unchanged. It is a framing choice, so your call.
2. **Whole stretch, far lit trees boil.** Beyond roughly 60 m the crowns turn into brush strokes that differ in every picture. Cause: bulbs of 8 mm radius (`streetscape.py`, treemesh, `octs(..., .0078)`) are far smaller than a pixel, so few samples hit them and the denoiser invents the rest. At 1920x1080 and 12 samples the near trees are clean and steady; the farthest still smear. Idea, NOT tested: with camera distance, fade bulb glow down and bark glow up (Camera Data node in the two materials), since the bark covers many more pixels.
3. **Whole stretch, hooves slide and hover.** Calculated from hero.pose() at 5.3 m/s, not measured in pictures: in the planted phase hooves slip about 1.3 to 1.6 m/s (rms) against the snow and stay 5 to 6 cm above the road datum at their lowest. Cause: `blender/hero.py`, pose(): plain sine swings, plus the .02 and .015 lift in film.pose(). New constants alone do not cure it (tried); it needs a planted-foot path solved for the leg joints. Little seen from behind, more in side views.
4. **Whole stretch, Santa is rigid.** `film.pose()` moves only the reindeer; head, hat and shoulders never stir in 23 s. Idea, not tested: a slow turn of 2 to 4 degrees for head, beard, hat and pompom together, and a slight sway of the body.
5. **120 to 123 s, two like pickups in a row** on the left kerb (s = 661 and 681). Cause: `streetscape.py`, layout(): kinds are drawn with no look at the neighbour. Fix below: same 73 cars, same places, no like neighbours along a kerb. Layout checked, not rendered.

## Looked good
- No popping, passing through, black faces or floating objects found in the pictures looked at (one per second, closer where in doubt).
- Sky and snow brightness steady; no exposure jumps, no camera jerks.
- Buildings, shop windows, snow on cars and banks, signals (green along Lincoln, red across), runner tracks and the ski hill are convincing, above all at full size.

## Limits
8 pictures a second cannot show faster flicker. The motion-compensated comparison of neighbours is dominated by falling flakes and picture edges, so it only rules out big jumps.

## Diff 1: camera
```diff
diff --git a/blender/journey.py b/blender/journey.py
index 84c1066..41ff09e 100644
--- a/blender/journey.py
+++ b/blender/journey.py
@@ -58,7 +58,7 @@ phase = lambda t: np.interp(t, T_, _ph)
 # camera, relative to the sleigh's smoothed heading: back, side (+ right), height above the sleigh, look-ahead, look height, lens; one row per moment
 def K():
     tl = TLIFT + 2.2; e = ARR; d = TDOWN; Y = lambda y: float(T_[np.argmin(np.abs(P[:, 1] - y) + 9 * np.abs(P[:, 0]) + 99 * (P[:, 1] < 420))])
-    return np.array([(0, 9.5, 2, 3, 6, 1.4, 27), (HOLD + 7, 10, 2.2, 2.6, 6, 1.4, 27), (HOLD + 14, 12, 4, 3, 7, .8, 26), (HOLD + 24, 13, 5.5, 4.4, 8, -.4, 25), (d - 16, 12, 4.0, 4.2, 9, -.2, 25), (d - 5, 10, 2.2, 3.0, 8, .8, 27), (d + 3, 8.4, 1.6, 2.8, 6, 1.3, 28), (Y(497), 7.2, -1.8, 2.5, 6, 1.4, 29), (Y(571), 8.6, 1.9, 3.5, 7, 1.5, 28), (Y(655), 7.0, -1.2, 2.4, 6, 1.5, 30), (tl - 9, 8.5, 1.0, 2.9, 8, 1.8, 28), (tl + 1.5, 9.5, 1.4, 1.4, 8, 2.2, 26), (tl + 7, 11, 2.5, 1.8, 7, 1.6, 26), (tl + 15, 12, -4.5, 3.6, 6, .4, 27), (tl + 24, 12, -3.0, 4.2, 8, .4, 28), (tl + 34, 11, 2.5, 3.0, 8, 1.4, 28), (e - 20, 10.5, 3.5, 2.6, 7, 1.4, 28), (e - 11, 11, 6, 3.4, 4, 1.2, 27), (e - 3, 9, 13, 5, 3, 1., 26), (e + 5, 8, 15, 6, 3, 1., 26)], float)
+    return np.array([(0, 9.5, 2, 3, 6, 1.4, 27), (HOLD + 7, 10, 2.2, 2.6, 6, 1.4, 27), (HOLD + 14, 12, 4, 3, 7, .8, 26), (HOLD + 24, 13, 5.5, 4.4, 8, -.4, 25), (d - 16, 12, 4.0, 4.2, 9, -.2, 25), (d - 5, 10, 2.2, 3.0, 8, .8, 27), (d + 3, 8.4, 1.6, 2.8, 6, 1.3, 28), (Y(497), 7.2, -1.8, 2.5, 6, 1.4, 29), (Y(571), 8.6, 1.9, 3.5, 7, 1.5, 28), (Y(655), 7.0, -2.4, 3.2, 6, 1.5, 30), (tl - 9, 8.5, 1.0, 2.9, 8, 1.8, 28), (tl + 1.5, 9.5, 1.4, 1.4, 8, 2.2, 26), (tl + 7, 11, 2.5, 1.8, 7, 1.6, 26), (tl + 15, 12, -4.5, 3.6, 6, .4, 27), (tl + 24, 12, -3.0, 4.2, 8, .4, 28), (tl + 34, 11, 2.5, 3.0, 8, 1.4, 28), (e - 20, 10.5, 3.5, 2.6, 7, 1.4, 28), (e - 11, 11, 6, 3.4, 4, 1.2, 27), (e - 3, 9, 13, 5, 3, 1., 26), (e + 5, 8, 15, 6, 3, 1., 26)], float)
 KEY = K(); _k = PchipInterpolator(KEY[:, 0], KEY[:, 1:])
 _m = P[-1] + 4.5 * way(ARR); _r = math.radians(REST_AT)
 REST = (_m - 19 * np.array([math.cos(_r), math.sin(_r), 0]) + np.array([0, 0, 7.]), (math.radians(REST_LOOK), math.radians(-7.5)), 26.)      # the resting camera: place, direction, lens
```
## Diff 2: parked cars
```diff
diff --git a/blender/blocks/streetscape.py b/blender/blocks/streetscape.py
index 78ebf0a..63646e4 100644
--- a/blender/blocks/streetscape.py
+++ b/blender/blocks/streetscape.py
@@ -75,7 +75,7 @@ def layout():
                 s += r.uniform(8.2, 10.2)
             s = c0 + 17
             while s < c1 - 16:
-                if r.random() < .43 and not any(q == sd and abs(s - p) < 7.5 for q, p in SHELTER): k = r.choices(['suv', 'suvbox', 'wagon', 'sedan', 'pickup'], [4, 1.6, 3, 2.2, 2.6])[0]; C.append((s + r.uniform(-.5, .5), sd, k, r.randrange(len(COLORS)), r.uniform(-.1, .12), r.uniform(-.02, .02), r.randrange(2)))
+                if r.random() < .43 and not any(q == sd and abs(s - p) < 7.5 for q, p in SHELTER): k = r.choices(['suv', 'suvbox', 'wagon', 'sedan', 'pickup'], [4, 1.6, 3, 2.2, 2.6])[0]; k = {'pickup': 'wagon'}.get(k, 'pickup') if C and C[-1][1] == sd and C[-1][2][:3] == k[:3] else k; C.append((s + r.uniform(-.5, .5), sd, k, r.randrange(len(COLORS)), r.uniform(-.1, .12), r.uniform(-.02, .02), r.randrange(2)))
                 s += 6.7
             s = c0 + 24 + r.random() * 8
             while s < c1 - 18: G.append((s, sd)); s += r.uniform(17, 27)
```
