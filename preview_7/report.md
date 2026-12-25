# Machine 7: preview of film seconds 148 to 176

Setup: fingerprints as expected; `film_part.py check` at 1896670: all c808cc718c92.
Preview: 640x360, 8 samples, 8 pictures per second; about 22 s a picture; whole machine at most about 11 GB.

Looked at so far (every third picture as an image, all pictures by numbers):
- 148.0 to 154.2 s: run and lift-off. No contact seen, no jump of camera or light (mean brightness 103 to 109 of 255).
- Far lit trees look smeared in some pictures. See 'Smear' below: preview only.
- 154.2 to 160.0 s: climb over the parked cars, street trees and first roofs. Shaped roofs look right, their units, vents and snow stand on something. Brightness falls evenly from 102 to 82 as the lit street is left behind; no jump. Clearance to trees (156 to 158 s) and to the brick block (159 to 162 s) looks sufficient, to be measured with testdrive.py after the render.
- 160.2 to 163.3 s: low over the brick block and its roof; brightness 81 to 93, even; no contact seen.

Faults:
1. 159 to 163 s, middle and lower half: snow on the rooftop units looks like a hard-edged tent. Cause: `hood` in blender/blocks/rooftops.py rounds over 16 cm, but its grid cells are up to 29 cm wide, so the rounding becomes one straight chamfer. Cure: hood.diff (fine steps at the rim); tested on one unit, see hood_before_after.png (194 to 386 faces per unit, which is built once and repeated). Not tested in the whole scene. Applying it changes the code of film_part.py check on all machines.
2. 159 to 162 s, far left on the horizon: the farthest ridge is slightly teal against violet-blue surroundings. Probably the green base colour of the far firs (`farfir` in terrain.py). Cosmetic; I would leave it.
- 163.3 to 166.2 s: Yampa Street, the bridge and the river come into view; brightness 93 to 100, even. Spruce below the runners at 164.5 s stays clear by eye. No seam at river or bridge; the ski light on the hill fades softly.
- 166.2 to 172.6 s: over the river, the railway and the parkway; brightness 99 to 108, even; no jump, no seam, nothing floating. (The dark box on the lit slope is a real footprint from the map data, 11 x 9 m, standing in the ground.)
3. 170.7 to 172.3 s, lower middle: a cottonwood stands 1 to 2 m from a street lamp (about d 222, s 897), the lamp head glows inside its branches. Cause: `trees` in blender/blocks/valley.py keeps clear of roads, houses and paths, but does not know the lamps. Eight trees stand like this in the valley. Cure: lamps_trees.diff (trees keep crown radius + 1 m from every lamp post): 8 before, 0 after, 503 trees instead of 509; a few others move or change shape as a result. Counted, not rendered.
- 172.6 to 176.0 s: over the parkway and car park towards the hill; brightness 108 to 112, even; nothing wrong seen.

Measured over the whole stretch:
- testdrive.py on the preview scene, step 0.125 s, 228 positions: no contact of rig or camera, no blocked view, runners on the road: "no problems".
- Light: the largest pop of a whole picture against its neighbours is 1.4 of 255. The strongest local changes looked at are bright windows moving past.
- Smear: at 154.625 s the lit trees on the left turn soft for one picture. The same corner rendered with 4 samples at 3840x2160 (the final render's values for 1080p, set by hand, not through make_film.py) is sharp at 154.5, 154.625 and 154.75 s, see trees_at_final_quality.png (other tone curve, no snowfall). So it belongs to the preview.

Limits: every third picture was looked at as an image, the rest by numbers. I cannot play the clip; motion is judged from neighbouring pictures. Eight pictures a second do not show flicker between single film frames. Lift chairs are missing, as expected. The two diffs apply to 1896670 and have not been rendered in the whole scene.

Files: preview_148_176.mp4 (224 pictures, 5511 s with the build), sheet_148.jpg, sheet_164.jpg, hood.diff, lamps_trees.diff.
