# Machine 11: preview of film seconds 102 to 118 (Lincoln Avenue), 640x360, 8 samples, 8 pictures a second
Commit 7d0e3a4; setup and `film_part.py check` as expected (all 2da3cab80501). About 20 to 23 s a picture, 9.6 GB memory.

Seen so far, 102 to 107.25 s: hooves and runners touch the snow, tracks begin at the runners, signals agree (green along Lincoln, red for the side street), no floating things, holes or jumps found.

To 111.6 s: still no contact fault, hole or jump.

Doubt, 110.4 to 111.0 s, light-wrapped trees at the left behind the green awning (picture place about x 130-290, y 40-130 of 640x360): thin branches smear into soft golden patches on the wall, different in every picture, so they shimmer. Most likely the denoiser at 8 samples and small size, not the scene; worth a look in the first final pictures of this stretch.

FAULT, 112.375 to 112.625 s, sky at the top, right of the middle (about x 340-460, y 0-40): the green glow round the two signals goes out within a quarter of a second when they leave the top of the picture. Mean green value there: 114 at 112.375 s, 98 at 112.5 s, 76 at 112.625 s (of 255), then steady at 76.
Cause: grade.c takes the glow (haze, snow, lens) only from what is inside the picture, and mirrors it at the edge. It will be the same in the final film wherever a bright lamp leaves or enters near the edge.
Suggested cure: grade_glow.diff here; light above .8 counts less and less within .12 of the height from the edge. Artificial test (lamp climbing out of the top): largest step between pictures 5.1 instead of 14.6. Time for a 1080p picture 0.23 s instead of 0.21 s.
Price: lamps and windows near the edges glow a little less all the time, and all finished frames must be graded anew. Real pictures: see below.

Real pictures with the cure (glow_old_new.png; same render, graded twice at 111.75, 112.125, 112.375, 112.5, 112.625, 112.75 s): mean green at the same place old 107.9, 113.9, 114.1, 98.1, 76.0, 75.7; new 98.4, 90.0, 82.2, 76.6, 75.5, 75.6. The largest step between pictures 1/8 s apart is 5.6 instead of 22.1 (112.375 to 112.75 s). The middle of the picture changes by at most 0.1 of 255, the whole mean by at most 1.3. Not tried: the flight and the hill, and full size.

FINISHED: all 128 pictures (pictures_1 to _3.tar), preview_102_118.mp4, sheet. I judged still pictures (every second one, plus enlargements) and brightness numbers; I cannot watch the clip as a moving picture.
Brightness of the whole picture: 107.7 to 116.2 of 255, largest deviation of one picture from its neighbours 0.63, so no flicker apart from the green glow above.
Camera passes behind the sleigh from the right to the left side at about 113 to 116 s without a jump. Runners stay in their tracks, hooves on the snow, cars on the ground.
Shared code is unchanged. The six test pictures of the cure were rendered with the preview paused for about 2.5 minutes.

PART 5 (55 to 65 s), cure of driver 4 (fault30/warp.c.diff on c503c8c) tried on frames 1320 to 1337, shop window behind the bare tree (part5/window_*.png):
better, not cured. The displaced copy at the left end of the window is mostly gone, but the edge of the roof, the left end and the lower edge stay torn into specks. Mean error at frame 1329 against the key 1329 itself, graded: window 9.62 before, 8.61 with the cure; tree 4.04 / 4.20; street 3.97 / 4.00; houses 2.14 / 2.14. (Without depth and motion blur in the key.) Change from frame to frame in the window, after alignment: 5.6 before, about 6.4 with the cure (first 14 pairs), so it may shimmer a little more.
Frame 1329 lies on a key that is clean there, and is torn all the same.

Common version 23ec903, frames 1320 to 1337 (part5/window_23ec903.png): the window is a little better, not cured; change from frame to frame 6.3 (c503c8c: 5.6).
Tried in a scratch copy: letting the main key count fully at edges when it is close to its own place brings the error at 1329 from 7.21 to 1.52, but changes nothing halfway between keys, so it would probably pulse; not recommended. Even the nearest key alone leaves crumbs there.
