# Opening street, Old Town and valley floor joined into film.py

Compared against 09f47ba. Files: `film.diff`, `oldtown.diff` (one character, see 2), stills `still_*s.jpg`, clips `preview_*.mp4`.

## 1. What film.py does now
- `terrain.town()` leaves out the three EXCLUDE lists, then `carve()` runs for aspen, oldtown, valley in that order, then each part is built in its own collection (`aspen`, `home`, `oldtown`, `valley`). `aspen_house.tick(t)` runs in `pose()`.
- `VIEW` says when each part is in the picture. Measured, not guessed: an object index pass of the complete scene every 4 s from 0 to 252 s, widened by a few seconds.

| part | loaded at (s) | seen at (s, 4 s steps) |
|---|---|---|
| aspen | 0-41, 240-end | 0-36, 248-end |
| home (the opening cottage) | 0-28, 240-end | 0-16, 252-end |
| oldtown | 17-78, 240-end | 20-72, 248-end |
| lincoln (shops and avenue) | 32-172, 240-end | 36-164, 244-end |
| valley | 35-79, 146-201, 240-end | 40-72, 152-196, 244-end |

  Where a part is not loaded, terrain.py's plain houses stand in. The times belong to today's route: **measure again if journey.py changes.** `PARTS='aspen oldtown'` in the environment overrules the table.
- `CLOSE`: when a quarter is only seen from 100 m or more its ground is coarser, and from the crest its scanned spruces are replaced by terrain.py's snowy ones.
- The sleigh is built first. It updates the scene hundreds of times, which took 127 s with the whole town there and 6 s now.

## 2. Faults found and fixed
- **oldtown.py, plainly broken, one character** (`x < AV[1]` to `x <= AV[1]` in `soil()`): the last column of ground at x = -72 fell to the height at y = 330. That made a trench up to 1 m wide and 2.8 m deep along the avenue from y = 366 to 614, with a parked car over it.
- Old Town also set a lamp beyond Lincoln, next to terrain.py's, and terrain.py's `sidelamp` lights stayed on over posts that `carve()` had removed. Both removed in film.py.
- Lincoln changed from bare wet road to packed snow in a straight line at y = 330 (seen at 56-63 s). `onward()` carries the avenue's surface north and lets it dissolve over about 60 m.
- From the crest, Old Town and Aspen were a dark patch, because the scanned spruces carry less snow than terrain.py's. Fixed as described under CLOSE.

## 3. Checks
Fresh builds with the final film.py, alone or two at a time on 4 cores:

| window (s) | parts | build | build peak | render peak, 960x540 |
|---|---|---|---|---|
| 0-30 | aspen, home, oldtown | 134 s | 3.6 GB | 7.1 GB (earlier build) |
| 14-85 | all | 362 s | 6.6 GB | 12.7 GB |
| 85-145 | lincoln | 168 s | 4.7 GB | not measured |
| 145-206 | lincoln, valley | 201 s | 5.1 GB | 9.8 GB |
| 206-239 | none | 54 s | 1.6 GB | 3.8 GB |
| 236-316 | all, far | 332 s | 5.5 GB | 10.0 GB (build before the last edit) |

- **Rendering, not building, is the memory limit.** 14-85 s fits a 14 GB machine only with nothing beside it. Windows that start or end at 16, 31, 42, 79, 146, 173, 202 and 240 s load fewer parts.
- Test drive, every 0.25 s: 0-30 (124 positions), 14-85 (295), 145-206 (254), 206-239 (137), and every 0.5 s 85-145 (129): no contact, no blocked view, nothing off the road.
- Every building outline in terrain.py's list has exactly one builder, apart from six tiny ones of 9 m2 or less that nobody builds, as before. The Howelsen Lodge comes from terrain.py.
- Ground along all 15 borders, one probe per metre, checked in the 14-85 s build: no holes; steps are 1 to 3 cm in the median. Largest left: 0.5 m at x = 74 (avenue sheet above the hill sheet, there before), 0.45 m at one spot on x = -72, 0.14 m at x = 444.
- No lamp, car or tree of one quarter stands on another quarter's.
- life.py: `names()` finds aspen, oldtown and valley, and a bake gave 513 chimneys and 7416 dark windows. It takes chimneys from Old Town's houses but not from the valley's, so those few do not smoke.

## 4. Light
Measured before grading. Open snow away from lamps: blue 0.126 to 0.167 from 4 to 180 s, about 15 % either way. Lit windows: the same orange throughout, brightness 0.61 to 0.91 from 4 to 206 s. Pixels brighter than 4: under 0.08 % in every still, so no hot spots. Lincoln (70, 80, 150 s) is brighter and warmer because of its street lamps; the floodlit slope is brighter still. I changed no light level.

## 5. Left open
- Around 190 s a groomed lane fades out at x = 440 and the smooth slope turns to rough meadow at x = 444. Soft, but visible. Look again with the new terrain.py.
- **None of this has been tested with the new terrain.py.** film.py still calls `hill forest lights jumps river town mountains`; a running chairlift may need its own call and a per-frame step in `pose()`. valley.carve() finds terrain.py's objects by name, so renamed objects would stay.
- Three plants (one in Old Town at (-173, 460), two on the river bank at (153, 746) and (228, 739)) stand 0.4 to 0.6 m above the ground mesh, but never closer than 112 m to the camera. Left to their teams.
- The visibility table comes from samples 4 s apart at 192x108. Something seen for less than that could be missed; each part is loaded at least 3 s before and after it was seen.
