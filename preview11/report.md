# Machine 11: preview of film seconds 102 to 118 (Lincoln Avenue), 640x360, 8 samples, 8 pictures a second
Commit 7d0e3a4; setup and `film_part.py check` as expected (all 2da3cab80501). About 20 to 23 s a picture, 9.6 GB memory.

Seen so far, 102 to 107.25 s: hooves and runners touch the snow, tracks begin at the runners, signals agree (green along Lincoln, red for the side street), no floating things, holes or jumps found.

To 111.6 s: still no contact fault, hole or jump.

Doubt, 110.4 to 111.0 s, light-wrapped trees at the left behind the green awning (picture place about x 130-290, y 40-130 of 640x360): thin branches smear into soft golden patches on the wall, different in every picture, so they shimmer. Most likely the denoiser at 8 samples and small size, not the scene; worth a look in the first final pictures of this stretch.

FAULT, 112.375 to 112.625 s, sky at the top, right of the middle (about x 340-460, y 0-40): the green glow round the two signals goes out within a quarter of a second when they leave the top of the picture. Mean green value there: 114 at 112.375 s, 98 at 112.5 s, 76 at 112.625 s (of 255), then steady at 76.
Cause: grade.c takes the glow (haze, snow, lens) only from what is inside the picture, and mirrors it at the edge. It will be the same in the final film wherever a bright lamp leaves or enters near the edge.
Suggested cure: grade_glow.diff here; light above .8 counts less and less within .12 of the height from the edge. Artificial test (lamp climbing out of the top): largest step between pictures 5.1 instead of 14.6. Time for a 1080p picture 0.23 s instead of 0.21 s.
Price: lamps and windows near the edges glow a little less all the time, and all finished frames must be graded anew. Real pictures: see below.
