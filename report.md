# First real run of the final process: result

Everything changed here is already in the main line (`claude/affectionate-cori-8aqrg8`, checked against 7d0e3a4); no diff is left over.

## For the big run
- Settings: `--set size=1920x1080 crf=21`, key spacing 2 m, 4 samples (the defaults), sleigh pictures 16 samples.
- 10 machines, longest part about 10.6 h. 9 machines: 11.6 h. 8 machines with `clip=120`: 12.3 h.
- About 93 machine hours: keys 49.5, sleigh pictures 26.4, frames 10.8, light 1.1, video pieces 0.7, towns 0.6, plus 2 to 4 for what is made twice at the cuts. Key, sleigh picture and frame times were measured on Lincoln at 1080p, not on the whole route. The lift stage came later and is not counted.
- A machine that is stopped: give the same command again. Tested with kill -9 after 20 minutes: nothing finished was lost.

    python3 scripts/film_part.py check                                  # line "all" the same everywhere
    python3 scripts/film_part.py run  i/10 --alone --set size=1920x1080 crf=21
    python3 scripts/film_part.py pack i/10 --out DIR_i
    python3 scripts/film_part.py join DIR_1 ... DIR_10 --alone          # last machine, needs build/music/soundtrack.flac

Roughly 13 MB per 10 s of video at crf 21 travel, about 0.75 GB in all; no file near 50 MB.

## Faults found and cured
| Fault | Before | After |
|---|---|---|
| Line across the road, brightness step of the snow (of 255, frame to frame) | 4.33 | 0.30 (an ordinary step is 0.19) |
| Sleigh without shadow in about a fifth of the street frames | missing | there |
| Runners above the snow | 1.6 cm above | 2 cm in, in their grooves |
| Fur like smooth plastic | | direction and tufts visible near the camera; far animals still rather smooth |
| Sleigh too dark on the crest: floodlights beyond 60 m were left out (light here / light in the town at 234.7 s) | 0.59 | 0.99 |
| A 4K key needed 12 GB | 12 GB | about 10 GB, in strips |

## Checked
- Light over the whole route, 12 of 58 captures: 0.93 to 1.01 (`light_check_route.txt`).
- Touch-down 232 to 262 s: no step in height. At rest the runners lie 1.2 cm in the snow, hooves 3 cm in the crest.
- Division over machines: on the toy film the video is bit for bit the same as undivided. On 24 frames of the real town (640x360) keys are identical and frames differ by at most 4 of 255 in a few pixels.
- Lit trees near the camera: 2 m and 4 samples is enough. The dense trees are slightly muddier than the truth at 3x, but steady. 1 m and 8 samples would cost 63 hours and cure less than a third of it.
- Compression: sky, snow and trees look the same at crf 18 and 21; at 24 blocks appear in the sky.

## Not checked
- The frame at 77.5 s (landing on Lincoln): left to another machine.
- Division over two physical machines, and the last step with sound on the real town.
- Lit trees on the right side of the street, and trees judged by watching a video.
- Light with terrain, film and journey newer than 1896670.

## Files
- `fixed_1080p_112.4s.mp4`: finished clip with all cures. `final_1080p_112-116s.mp4`: first run, before the cures.
- `fixed_frame.png`, `rest_frame.png`: finished 1080p frames. `rest_3x.png`: hooves and runners at rest.
- `after_fur_3x.png`, `after_runners_3x.png`, `fur_before_after_3x.png`, `shadow_before_after.png`: before and after.
- `lit_trees_spacing_3x.png`, `lit_trees_six_frames.png`: comparison of key spacings.
- `fur_runners_shadow.diff`, `light_on_the_crest.diff`, `film_part.py`: for the record, all joined already.
