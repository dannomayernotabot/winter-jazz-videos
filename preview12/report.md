# Machine 12: preview of film seconds 0 to 8 (in progress)

Commit 7d0e3a4, `film_part.py check`: all 2da3cab80501 (programs 386d14e7de69, town f23cec6697f6, assets abdbc9f97142).

## Faults found (measured from the leg geometry, not yet judged in a picture)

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
