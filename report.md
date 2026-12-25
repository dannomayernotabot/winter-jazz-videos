# First real run of the final process: result

Everything changed here is already in the main line (`claude/affectionate-cori-8aqrg8`, checked against 7d0e3a4); no diff is left over.

## For the big run
- Settings: `--set size=1920x1080 crf=21 clip=120`, 12 machines, key spacing 2 m and 4 samples (the defaults). Longest part about 9.2 h; the lift's chairs are in that as a guess, not measured.
- About 93 machine hours: keys 49.5, sleigh pictures 26.4, frames 10.8, light 1.1, video pieces 0.7, towns 0.6, plus 2 to 4 for what is made twice at the cuts. Key, sleigh picture and frame times were measured on Lincoln at 1080p, not on the whole route. The lift stage came later and is not counted.
- A machine that is stopped: give the same command again. Tested with kill -9 after 20 minutes: nothing finished was lost.

    python3 scripts/film_part.py check                                  # line "all" the same everywhere
    python3 scripts/film_part.py run  i/12 --alone --set size=1920x1080 crf=21 clip=120
    python3 scripts/film_part.py pack i/12 --out DIR_i
    python3 scripts/film_part.py join DIR_1 ... DIR_12 --alone          # last machine, needs build/music/soundtrack.flac

What travels: about 1.3 GB in all (estimate): 0.75 GB of video pieces, and 122 finished pictures of about 2.3 MB each from part 1 and from part 11, which the dissolve from the end to the beginning needs. Those two parts are about 0.3 and 0.4 GB; no single file is near 50 MB.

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
- 12 parts with clip=120 at 7d0e3a4, counted in the real film's plan: all 112 pieces of video in exactly one part, all 13357 finished frames covered once, all 347188 frames of the video in their place; join makes only the dissolve, sound and video.
- The toy film in 12 real parts with the lift, 4 of them killed three times each: joined completely, sound identical, frames differ from the undivided film by at most 5 of 255 in at most 45 of 129600 pixels. That comes from the noise in 9 of 77 chair pictures; why it varies is not known.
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
