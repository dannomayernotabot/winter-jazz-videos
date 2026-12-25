# The turn into the rest, 249 to 258 s, on 6938ea9

preview_249_258.mp4: 640x360, 8 pictures a second, 72 pictures, with the plain preview maker (no chairs on the lift). sheet_249.jpg: one picture a second. Judged from the pictures and from measured movement on the screen; nobody has watched it at 24 pictures a second.

| Question | Answer |
|---|---|
| Hooves in the picture | Yes. By projection of a slightly oversized box, the front pair stays inside in every frame from 240 to 258 s. |
| Soft end | Yes. The shift between pictures falls evenly to zero at about 256 s; no jump. |
| Wobble from the dip | None in this clip. The background moves one way only. Before it, at 244 to 247 s, the horizon goes back by about 6 pixels of 1080, slowly (4 pixels a second at most). |
| Prints | None seen ahead of the leaders, but the team already stands here and the clip is small. The walking part was checked at 243 s earlier (prints_3x.jpg). |

## Found on the way: the sleigh changes its speed in steps

journey.py, at(): the timetable is joined by straight lines every half metre. So the speed jumps, most of all when slow: it starts from standing to 0.37 m/s and stops from 0.22 m/s within one frame, and brakes in steps of about 0.13 m/s.

Fix: diffs/journey.py.diff, a smooth curve through the same points, also for the legs.

| Largest change of speed, m/s per second | before | after |
|---|---|---|
| start | 8.9 | 1.0 |
| flight | 2.2 | 0.9 |
| arrival | 5.4 | 0.7 |

Arrival time and resting place are identical, the sleigh is never more than 8 cm from where it was, the camera never more than 3 cm. Checked by numbers over all frames, not rendered.

rest_06660.png, prints_3x.jpg and breath_45_65_90.jpg are from the earlier look at ce6968c.
