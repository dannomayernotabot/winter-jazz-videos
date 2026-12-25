# Machine 12: preview of film seconds 0 to 8 (finished)

Commit 7d0e3a4, `film_part.py check`: all 2da3cab80501 (programs 386d14e7de69, town f23cec6697f6, assets abdbc9f97142).

## Faults found (both in the reindeer legs)

1. **Seconds 10.9 to 11.8 and 239.9 to 240.4: a right foreleg flips in one frame** when an animal changes between walk and trot. `hero.ground()` folds a leg
   whose hoof is under the snow, but forward in one frame and backward in the next. Worst hoof steps relative to the body: 44 cm (11.42 s) and 58 cm (240.08 s); a normal full trot has 22 cm.
2. **Seconds 5.0 to about 6.7: the team glides on standing hooves.** The sleigh starts at 0.3 m/s, but the legs reach their full walk only at 0.7 m/s (second 8). About 100 cm of slide in seconds 5 to 8.

`hooves.diff` (hero.py only, not applied to the shared code) lifts the hoof straight up instead, and lets the walk begin sooner (.32 becomes .20):

| measured | now | with the diff |
|---|---|---|
| hoof steps over 18 cm, 4 to 14 s | 12 | 0 |
| hoof steps over 18 cm, 236 to 249 s | 13 | 0 |
| slide of standing hooves, second 5 / 6 / 7 | 37 / 46 / 19 cm | 34 / 9 / 7 cm |
| slide in second 11 (walk to trot) | 93 cm | 81 cm |

Still open with the diff: the slide in second 5 itself, and between walk and trot (seconds 10 and 11, 239 and 240). Seconds 78 to 92 (landing on Lincoln) are the same before and after.
The diff changes the programs, so the "all" code changes on every machine.

How it was measured: leg geometry computed frame by frame for the eight real phases, and the leg bones in the built Blender scene for frames 118 to 169 and 255 to 289.
In the scene, seconds 10.6 to 12: worst hoof step 37 cm now, 22 cm with the diff, both including the way of the sleigh itself (up to about 9 cm).

## What the pictures show

64 pictures at 640x360, 8 samples, 1378 s in all with the building of the scene, usually 15 to 24 s a picture.

- **Opening: good.** Warm houses, two lit trees, chimney smoke, falling snow, and the sleigh waiting at the right. The camera stands still until second 13. The sleigh is small and dark in the
  first picture (about a fifth of the width), so it is found at second glance; that suits a quiet start.
- **Fault 2 is visible:** from 5.0 to about 6.3 s the team drifts to the left with unchanged legs. The flip (fault 1) lies after this preview and was not watched as a moving picture.
- Contact: hooves and runners meet the snow in the close-ups at 6.0, 11.0 and 11.4 s. No floating things or holes found.
- Flicker: mean brightness stays between 92.30 and 92.60 of 255. Before second 5 only the smoke and the animals move.
- Doubt: from second 5.0 the whole still scene shimmers faintly, 1 to 4 grey levels a tile from picture to picture, beginning when the sleigh moves. Probably the noise of 8 samples changing with
  the moving lanterns; not tested. The final render makes the town separately, so it should not appear there, but it is worth a look in the first finished piece.

`closeups_now_and_with_diff.jpg`: 1920x1080 crops, 16 samples, at 6.0, 11.0 and 11.42 s; of each pair the upper is the present code, the lower has the diff. They use a plain film curve, without haze and snowfall.
