# Machine 7: preview of film seconds 148 to 176

Setup: fingerprints as expected; `film_part.py check` at 1896670: all c808cc718c92.
Preview: 640x360, 8 samples, 8 pictures per second; about 22 s a picture; whole machine at most 10.9 GB so far.

Looked at so far (every third picture as an image, all pictures by numbers):
- 148.0 to 154.2 s: run and lift-off. No contact seen, no jump of camera or light (mean brightness 103 to 109 of 255).
- Far lit trees look smeared in some pictures. Probably the denoiser at 8 samples, not verified with more samples.
- 154.2 to 160.0 s: climb over the parked cars, street trees and first roofs. Shaped roofs look right, their units, vents and snow stand on something. Brightness falls evenly from 102 to 82 as the lit street is left behind; no jump. Clearance to trees (156 to 158 s) and to the brick block (159 to 162 s) looks sufficient, to be measured with testdrive.py after the render.
- 160.2 to 163.3 s: low over the brick block and its roof; brightness 81 to 93, even; no contact seen.

Faults:
1. 159 to 163 s, middle and lower half: snow on the rooftop units looks like a hard-edged tent. Cause: `hood` in blender/blocks/rooftops.py rounds over 16 cm, but its grid cells are up to 29 cm wide, so the rounding becomes one straight chamfer. Cure: hood.diff (fine steps at the rim); tested on one unit, see hood_before_after.png (194 to 386 faces per unit, which is built once and repeated). Not tested in the whole scene. Applying it changes the code of film_part.py check on all machines.
2. 159 to 162 s, far left on the horizon: the farthest ridge is slightly teal against violet-blue surroundings. Probably the green base colour of the far firs (`farfir` in terrain.py). Cosmetic; I would leave it.
- 163.3 to 166.2 s: Yampa Street, the bridge and the river come into view; brightness 93 to 100, even. Spruce below the runners at 164.5 s stays clear by eye. No seam at river or bridge; the ski light on the hill fades softly.
- 166.2 to 172.6 s: over the river, the railway and the parkway; brightness 99 to 108, even; no jump, no seam, nothing floating. (The dark box on the lit slope is a real footprint from the map data, 11 x 9 m, standing in the ground.)
3. 170.7 to 172.3 s, lower middle: a cottonwood stands 1 to 2 m from a street lamp (about d 222, s 897), the lamp head glows inside its branches. Cause: `trees` in blender/blocks/valley.py keeps clear of roads, houses and paths, but does not know the lamps. Cure in preparation.
