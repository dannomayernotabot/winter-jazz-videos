# Machine 9: preview of film seconds 214 to 240 (first findings, preview still rendering)

Commit 1896670, `film_part.py check`: all c808cc718c92. All four data fingerprints as expected.

## Faults
1. **230.5 to 233.5 s, right of the team: a pair of lines in the snow runs ahead of the sleigh.** It is a ski track of the hill's own snow (`snowfield` in terrain.py, 0.34 m apart; the runners are 1.04 m apart). It leaves the sleigh's path about 36 m before the stopping point and is 5 m beside it at 26 m, so it looks like the sleigh's own trail, there before the sleigh has touched down.
   Cure: `no_ski_tracks_at_landing.diff`: no ski tracks within 7 m of the landing path, fading back in to 13 m; the groomer's ribs stay. Tested with real pictures at 231, 237.5 and 239.5 s (`ski_track_231s_before_above_after_below.jpg`; above the preview enlarged from 640x360, below 1280x720 without the detailed town quarters).
2. **237 to 245 s, trodden snow ahead of the lead reindeer: in the numbers only.** The trampled patch comes out 1.5 m ahead of the lead hooves (`since(13.65, 1.5)` in film.py `tracks`), and in the final film up to 1.5 m more, because key pictures from further on are blended in. At 1280x720, 239.5 s, it cannot be seen. `optional_trodden_snow_not_ahead.diff` is there if wanted; I would leave it.
3. **226.5 to 228.5 s, right edge: a coarse spruce passes 7 m from the camera** (d 788.6, s 593.8, 12.5 m high). Its snow sheets look like folded paper with black triangles. These simple spruces are made to be seen from far away.
   Cure: `spruce_beside_camera_228s.diff` shrinks this one tree to a buried twig, so that every other tree stays as it is. Tested at 227.5, 228 and 228.5 s, and in the resting picture, which is still framed by its spruces.

## Good
- 214 to 230 s, looked at once a second: sleigh well clear of the snow, trees, lift and drag lift; light even.
- Touch-down, measured on the very triangles of the hill: lead reindeer reach the snow at 231.4 s, runners at 232.4 s; from 232.6 s on runners -2.5 to +0.1 cm, lowest hooves -7.7 to -1.0 cm. No floating, no jump.
- Runner grooves and hoof prints come out behind the sleigh.
