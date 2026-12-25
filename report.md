# Far lit trees: boiling, measured in the key-and-warp pipeline

Base a1cee4c. Scene 112 to 118 s, film frames 2730 to 2777: 7 keys (2560x1440, 4 samples), 48 frames at 1280x720.

**Result: bulbs that grow with distance remove about 60 % of the avoidable boiling, at equal brightness, for about 2 s more per key (99 to 101 s).** The diff is far_bulbs.diff (against a1cee4c).

## The number
Two neighbouring keys, each alone warped by warp.py to the place halfway between, compared only in the tree crowns: rms difference in 0-255 display units, no falling snow.

| all 6 key pairs | 40-60 m | 60-100 m | 100-165 m |
|---|---|---|---|
| before | 24.8 | 23.1 | 19.0 |
| after | 22.9 | 18.4 | 11.5 |

It cannot reach 0: fine branches never warp perfectly. The same measure on 64-sample keys gives that floor. On the one pair where all cures were tried (keys 2743 and 2751):

| cure | 60-100 m | 100-165 m | brightness beyond 100 m against 64 samples | cost |
|---|---|---|---|---|
| none, 4 samples | 22.3 | 17.0 | 0.95 | - |
| none, 64 samples (floor) | 16.5 | 9.2 | 1.00 | crop 17 to 233 s |
| (a) bulbs grow, equal light | 17.5 | 10.6 | 0.63, too dark | about +2 s per key |
| **(a) with a little extra light (chosen)** | **17.5** | **10.6** | **0.95** | **about +2 s per key** |
| (b) glow moved to the bark | 21.6 | 16.8 | 0.46, too dark | none; one setting tried |
| (c) 16 samples | 18.2 | 13.5 | 0.95 | crop 17 to 59 s |
| (c) prefilter FAST instead of ACCURATE | 19.2 | 16.3 | 0.93 | crop 17 to 15.5 s |

Avoidable part = square root of (value squared minus floor squared): 15.0 to 5.9 at 60-100 m, 14.3 to 5.2 beyond. ACCURATE prefiltering was already on. The costs marked "crop" are for the crown area only, not whole keys.

(d) Four keys per frame instead of two, film frame against next film frame, 18 frames: on top of (a) 5.6 to 4.7 and 3.5 to 2.9, but it blurs the crowns between 40 and 100 m by about 8 %. 0.6 instead of 0.5 s per frame. Not in the diff.

Film frame against next film frame, all 48: 6.2 to 5.6 (60-100 m) and 4.4 to 3.5 (100-165 m). This falls less because neighbouring frames share the same keys.

## How it works
- streetscape.py: each tree keeps its bulbs as a separate mesh, in 9 sizes 1.25 times apart, glow lowered to match.
- fast.far_bulbs(eye) picks the size for every tree before each key. keys.shoot() calls it.
- Size 1 up to about 45 m, so near trees are unchanged: fine detail 20.3 before and after, level 122.4 both.
- No pop: the size is chosen per key and changes one step at a time, and warp.py blends it over the 2 m between keys. It does not depend on where a scene is cut.

## Also in the diff
keys.py hide_sleigh() crashed ('NoneType' object has no attribute 'hide_render'): hiding objects while looping over the live list breaks the list. It now loops over a copy.

## Limits
- One 2-second stretch tested. Scenes must be built again for the diff to work.
- film.py and preview.py do not call far_bulbs, so their pictures still boil. One call in film.pose() should do it; not tested.
- The farthest crowns are calmer and a little plainer than at 64 samples: single lights merge into the branches.
- Noticed on the way, not changed: from 625 to 663 m on the right, five trees in a row are the same model (variant 3).

## Clips
Left before, right after, 640x300 cut from the 1280x720 frames at full pixel size, 24 fps, the 2 seconds played four times (the jump every 2 seconds is the repeat). before_after_no_snow.mp4 shows the trees best; before_after_as_in_film.mp4 has the film's snow and grading.
