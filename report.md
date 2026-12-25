# Howelsen Hill: comparison and correction

Base: `a1cee4c`. Only `blender/terrain.py` changes (`terrain.diff`). Coordinates: s along Lincoln, d across it towards the hill, z above the 8th Street sidewalk datum, all in metres.

**No photograph was compared.** None could be opened from this environment (list at the end). The check uses measured and mapped data instead: USGS lidar with a 1 m grid, OpenStreetMap objects, the January satellite image already in the project, and short text facts from web search results. Positions are therefore well founded. Appearance (colours, building shapes, lamps) is not.

## What was wrong, and what it is now

| Item | Before | What the data shows | Now |
|---|---|---|---|
| Chairlift | from (600, 463) to (581, 780) | Barrows triple chair from (698, 443) to (643, 859), five mapped towers | moved to the mapped line and towers, three-seat chairs |
| Poma | missing; our chairlift stood near its line | Schnackenberg Poma from (534, 447) to (600, 826) | added, cut short at (590, 766) because the sleigh lands near the real top |
| Largest jump | called HS127, stood in the lane at s 470 | the lidar shows a larger landing hill beside it, take-off at (496, 652), falling 55 m to the K point | HS127 added there |
| HS100 | missing | the lane at s 470: OpenStreetMap line and landing outline, take-off step in the lidar at d 593 | the former "HS127" is now the HS100 |
| HS75 | roughly right | take-off step in the lidar at d 555 | take-off moved 10 m, width adjusted |
| Small jumps | missing | small shaped slope at s 430-450, d 440-550; sources name HS45 and HS30 | both added, exact lanes guessed |
| Ground at the jumps | up to about 4 m off, landings blurred | lidar | lidar heights every 4 m, stored in the file (2.7 kB), faded out at the rim |
| Carpets | missing | two mapped carpets | added |
| Lodge | no rear wing | mapped outline has one | wing added |
| Judges' tower | wooden look | text source: steel tower, 1975 | grey steel colours, same mapped position |
| Light masts | some would stand in the corrected landings | no data | moved between the lanes, three added for the HS127 |

## How sure each point is

Measured or mapped:
- position and shape of the three large landing hills and their take-offs
- chairlift line and towers, Poma line, carpets
- outlines of the lodge, the judges' tower and the building on the face
- forest: the model follows the January satellite image, and OpenStreetMap maps needle-leaved wood on the same area to the right of the face

From text only (search result excerpts, pages not opened):
- jump sizes HS127, HS100, HS75, HS45, HS30 with K points 114, 90, 68, 41, 27; sources differ on the small ones (one names 42 and 28)
- steel judges' tower of 1975; night skiing under lights; triple chair, bottom station closer to the lodge than the old one

Derived by me:
- which lane is HS127 and which is HS100. No source names them by position. The right-hand hill falls 55 m to its K point, the other 39 m, which fits K114 and K90.

Still a guess:
- lanes of HS45 and HS30
- all light masts: number, place, height, colour
- inrun construction, side boards, light strings, start houses (sources call it a natural hillside complex, so the raised wooden inruns may be too much)
- floors and windows of the judges' tower, look of the lodge
- number and spacing of chairs, height of towers and ropes
- species of the leafless trees

## Crest and resting place

- The mapped summit is (583, 802) at 2186 m, z 137.8. The model ground at the resting sleigh is z 136.7; the lidar there says 139.0, so the real crest is about 2.3 m higher. Not changed, because the route is fitted to the present ground.
- The real top station of the chairlift stands about 18 m beside the resting camera, just outside the picture. Its towers, ropes and chairs now run down the right side of the resting view. **This changes the composition of the longest shot.** To keep the old view, shorten `LIFT` at its upper end.

## Valley floor, reported only

- The lidar puts the jump outrun about 3 m below the datum. The model had it at about 0; it is corrected inside the jump area only (s 396-552, d 428-760).
- Mapped near the rodeo ground: a horse rental yard at s 758-828, d 405-453, parking at s 758-880, d 376-411, a round building at (732, 410).
- The river and the rodeo ring were not checked.

## Checks

- `testdrive.py` on a full film scene, steps of 0.25 s. 215 to 262 s: 178 positions, no problems. 182 to 215 s, on the same scene: `SUMMARY 137 positions, up to 1646476 triangles at a time; no problems`
- That scene was built before one last fix, the roof winding of the new lodge wing. Nothing else changed after it.
- Closest approach from 140 to 280 s, calculated: chairlift 11.7 m to the sleigh and 14.9 m to the camera, Poma 15.5 m and 11.7 m, light masts 19.0 m and 17.1 m.
- Memory while rendering frame 6660: 4.85 GB, before 4.81 GB. Scene after building: 3.80 GB, before 3.84 GB. Render time 74 s, before 78 s (16 samples).

## Pictures

All 1280x720.
- `resting_before.png`, `resting_after.png`: frame 6660, full film scene, graded, 16 samples.
- `face_before.png`, `face_after.png`: the face from the air, terrain only, `look_terrain.py`, 14 samples.
- `climb_190s_before.png`, `climb_190s_after.png`: film camera at 190 s, terrain only. This is where the jumps, lodge and lift show best in the film.

## Sources

| Source | Author | Licence | Used |
|---|---|---|---|
| [3DEP 1 m elevation, CO_CONMGaps_D24, tile x34y449](https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1m/Projects/CO_CONMGaps_D24/TIFF/USGS_1M_13_x34y449_CO_CONMGaps_D24.tif) | U.S. Geological Survey | public domain | opened; heights stored in `terrain.py` |
| [Overture Maps 2026-12-16.0](https://docs.overturemaps.org/attribution/), land use, buildings, infrastructure, land | OpenStreetMap contributors, Overture Maps Foundation | ODbL 1.0 | opened; lift, carpet and jump lines |
| Sentinel-2, 15 January 2026 | Copernicus | free and open, see `CREDITS.md` | opened; forest and open snow |
| [Ski jumping hill archive](https://www.skisprungschanzen.com/EN/Ski+Jumps/USA-United+States/CO-Colorado/Steamboat+Springs/) | skisprungschanzen.com | not stated | search excerpt only |
| [Howelsen Hill Ski Area](https://en.wikipedia.org/wiki/Howelsen_Hill_Ski_Area) | Wikipedia contributors | CC BY-SA 4.0 | search excerpt only |
| [Howelsen Hill](https://www.waymarking.com/waymarks/WMMH7M_Howelsen_Hill_Steamboat_Springs_CO) | waymarking.com | not stated | search excerpt only; possibly the source of the 1975 tower |
| [Chairlift update](https://sswsc.org/news-blog/clubnews/newchairliftupdate1) | Steamboat Springs Winter Sports Club | not stated | search excerpt only |
| [History of Howelsen Hill](https://www.steamboatchamber.com/blog/post/the-history-of-howelsen-hill/) | Steamboat Springs Chamber | all rights reserved | page read; no layout facts |

`CREDITS.md` should gain a line for the USGS lidar. I did not edit it.

Not usable from here:
- answered "too many requests" three times, then left alone: commons.wikimedia.org
- refused by this environment's network settings: en.wikipedia.org, api.openverse.org, www.loc.gov
- name not resolved, so probably also not allowed: sswsc.org, www.waymarking.com, unofficialnetworks.com, sah-archipedia.org, skisprungschanzen.com, piste-maps.co.uk, cpr.org, www.denvergazette.com
- npgallery.nps.gov answers, but the one record opened was another building; Flickr was not tried
