# Running chairlift

New in this commit: `blender/liftlayer.py`, changes in `blender/terrain.py` and one line in `blender/journey.py`. All three are complete files; `lift.diff` holds everything against `1e80ff1`, the present head of `claude/affectionate-cori-8aqrg8`, including the hill below; `terrain.diff` was removed.

## How it works

- **Still town:** rope, towers and stations. The rope is now one closed line with a point every metre, rounded over the towers.
- **Chairs:** collection `lift_chairs`, 60 chairs, linked copies of three meshes (bare seat, thin snow, deep snow). The collection is hidden from renders, so every key picture of the town is free of chairs without a change in `keys.py`.
- **Motion:** `lift_pose(t)` places all chairs for film second t. Rope 900.5 m, spacing 15.0 m, speed 2.50 m/s, one chair every 6 s. In 60 s they move on by exactly 10 spacings.
- **Sway:** at most 0.5 degrees sideways and 1.1 degrees of nod, which starts at each tower and dies away. Phase and snow differ between neighbours and repeat every 10 chairs, so the picture at t + 60 equals the picture at t.
- **Bullwheels** do not turn. Neither station is in the resting view, and from the flight they are too small to tell.

## Use

```
liftlayer.py strip town.blend lift.blend            once per town scene
liftlayer.py render lift.blend outdir 6157-7596     outdir/f06157_lift.exr ...
```

In a program: `prepare(S)`, `layer(S, t, path)`, then

```
rgb, z2 = liftlayer.lay(rgb, z, lift_path)      # first the chairs
o, d = herolayer.lay(rgb, z2, sleigh_path)      # then the sleigh, so that the reindeer hide chairs behind them
```

In `make_film.py`, `picture()`, compare `d < z` with the original `z` as now; the haze is then right for the chairs too. `lay` returns the picture unchanged where no layer file exists. **I did not wire it into `make_film.py`.** While the camera rests, 1440 layers serve every repeat of the loop.

Hill, trees, towers, rope, masts and buildings on the hill are cut-outs in the small scene and remove their exact share of each pixel, so thin masts keep soft edges. Things only the town picture knows are compared by distance.

Motion blur follows the sleigh layer: motion vectors, half a picture long (`herolayer.blur`). `film.py` itself renders without motion blur.

The motion has its own 60 s, whatever length the resting cycle has; it repeats in any multiple of 60 s.

## Resting view

`REST_AT, REST_LOOK = 191., 181.` (before 184, 171). `K()` is untouched; `journey.py` here is the file of `1e80ff1` with this one line changed. The near tower stands at 88 % of the width (before 76 %), the spruces at the left are whole, and the team is further from the lift. With the new `K()` the turn into the resting view has no reversal; its fastest moment is 9.7 degrees/s, the camera stays 2.6 m above the ground and 10.0 m from the sleigh.

A flood lamp now peeks over the crest just right of the spruces, small among the town lights.

## Checks so far

Made on `d65ab6a` plus this lift. On `1e80ff1` only the camera turn above was calculated; nothing was rendered there yet.

- Calculated: every chair at t + 60 s stands where the one 10 places ahead stood, with the same sway and snow. In the finished pictures at 0 s and 60 s the largest difference is 16 of 255, in 2 pixels above 8; the mean is 0.0006. Two neighbouring pictures differ by 0.61 on average, and so do the last and the first picture of the loop: no seam.
- Against a full render with the chairs in the town scene: resting view (camera at 185, 180) 1.5 of 255 brighter on the chairs on average, 5.6 mean difference per pixel. Camera in flight at 190 s: within 0.6 on average, 6.8 per pixel.
- Moving camera, pictures 4543 to 4558, town warped from two key pictures: four looked at, the chairs stay on the rope.
- Clearance from 140 s on: chairs to camera 13.7 m, to sleigh and team 10.8 m. Seats at least 2.6 m above the snow away from the stations.
- `testdrive.py`, 180 to 262 s: 323 positions, no problems.
- That scene was the full film build of the hill below with its lift replaced, not a second build from zero.

## When layers are needed, and what they cost

Measured with the camera path of `1e80ff1`:

- 164 s to the end without a gap. First chairs at 164.5 s, 600 m away; fewest around 226 s. At rest, 1440 layers serve every repeat.
- About 43 to 64 s the lift is 520 to 820 m away, all chairs together 50 to 120 pixels at 1280x720. Buildings may hide them; not checked.

Seconds per layer, 1920x1080, 16 samples, 4 cores otherwise idle:

| 166-175 s | 184 s | 190 s | 196 s | 205 s | 214 s | 225 s | 235 s | 245 s | 255 s | at rest |
|---|---|---|---|---|---|---|---|---|---|---|
| 7 | 15 | 26 | 15 | 1.3 | 5.5 | 0.7 | 17.5 | 22 | 8.5 | 9.5 |

Estimate: 6.8 h for 164 to 256.5 s and 3.8 h for the resting minute. At rest a 1280x720 layer takes about 4 s. Peak memory at 1280x720 was 1.3 GB. Several processes at once gained nothing here.

## Video and pictures

- `lift_loop_60s.mp4`: the whole resting minute, 1280x720, 24 pictures per second, 1440 pictures, 22.5 MB. One still town picture with a still sleigh under moving chairs and snow.
- `resting_1080p.png`: frame 6301, 1920x1080, 24 samples.
- `lift_190s_moving.png`: frame 4550 of the moving-camera test, without the sleigh.

## Not done


- **Moving shadows.** Measured with the hill visible, with and without chairs: about 4 % darker in the resting view, about 10 % in soft spots of some 10 pixels at 190 s. They need a second, much cleaner render per picture, so I left them out.
- Chair shape, colours, hanger length, tower height and the number of chairs are my choice, not measured.

## Please check on your side

- At `d65ab6a`, `herolayer.py render` stops on the crest with `key "hill" not found`, because `film.settle` needs the hill's mesh and `herolayer.strip` removes it. I have not tested this at `1e80ff1`.
- There, `herolayer.bake` gave light ratios of 0.66 to 0.90 at the resting place, where its notes ask for about 1.

---

# Howelsen Hill: comparison and correction

Base: `d65ab6a`. This part changes only `blender/terrain.py`. Coordinates: s along Lincoln, d across it towards the hill, z above the 8th Street sidewalk datum, all in metres.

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
| Inruns | raised wooden ramps | lidar: all five are graded ground, level across; the big three fall steadily at 32 to 35 degrees | shaped ground with a snow track, low boards and light strings |
| Light on the jumps | dark beside the ski face | - | even soft light, strongest on the landings, fading into outrun and forest |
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
- side boards, light strings and start huts of the inruns. The lidar shows bare ground, so a structure standing on it would not appear there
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

## Light on the jumps

Rows of soft lamps 34 m above the ground, 18 m apart, so that the pools run together. The masts at the jumps are only visible, they do not light. The lit blocks of `d65ab6a` in the lamp heads are kept.

Brightness (0 to 255) in a view from the air: ski face 187 to 190; landings HS127 185 to 195, HS100 186, HS75 185, small ones 177; outrun 175; between the landings 138; forest edge 123. The HS127 row was then lowered by 9 % to keep it under the ski face. Measured again at 190 s (ce6968c, finished colours): HS127 169, ski face 175 to 178, HS100 161, HS75 172, small ones 157.

## Checks, on a new full film scene for 180 to 262 s

- `testdrive.py`, steps of 0.25 s: `SUMMARY 323 positions, up to 1674398 triangles at a time; no problems`
- Sleigh tracks on the crest: 16.0 m from the centre line of the chairlift at the nearest point on the map, 45.3 m from the Poma. They do not touch.
- Blinking, pictures 4608 to 4612 (192 s): 38 lamp heads tracked. All that are in plain view keep their peak brightness within 12 of 255 from picture to picture. The larger changes belong to lamps hidden behind the sleigh or forest. The glow of small lamps varies, mostly by less than 25 %. The thin light strings along the inruns shimmer a little at 12 samples.
- Render time about 95 s per picture (12 samples), up to 7.8 GB with the scene kept in memory between pictures. Single pictures needed 4.85 GB in the first round; not measured again.

## Pictures

The pictures of this part show the old standing chairs and the old resting camera.

- `climb_190s.png`, `climb_205s.png`, `resting_277s.png` (frame 6660): film scene, graded, 1280x720.
- `blink_192s/`: the five neighbouring pictures.
- `face.png`: the face from the air, terrain only.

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

Line for `CREDITS.md` (not edited):

> Ground heights at the Howelsen Hill ski jumps: USGS 3D Elevation Program, 1 m elevation model, project CO_CONMGaps_D24, tile x34y449, public domain, https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1m/Projects/CO_CONMGaps_D24/TIFF/USGS_1M_13_x34y449_CO_CONMGaps_D24.tif

Not usable from here:
- answered "too many requests" three times, then left alone: commons.wikimedia.org
- refused by this environment's network settings: en.wikipedia.org, api.openverse.org, www.loc.gov
- name not resolved, so probably also not allowed: sswsc.org, www.waymarking.com, unofficialnetworks.com, sah-archipedia.org, skisprungschanzen.com, piste-maps.co.uk, cpr.org, www.denvergazette.com
- npgallery.nps.gov answers, but the one record opened was another building; Flickr was not tried

## The lift in make_film.py

Joined into the integration branch: stages slope (the hill with its lift, 32 s, once) and chairs (one layer per picture that shows some, 42 to 66 s and 164 s to the end; the resting minute serves every round).
- a black card with openings only where chairs are saves the camera rays into the forest: 5.3 h instead of 10.6 h for all layers at 1920x1080 (interpolated from 91 timed pictures, lift_times_1080p.txt), coverage unchanged pixel for pixel
- self-test: kills, again, module, damage, thin, copied and parts passed at 7d06e58 with the lift
- made by make_film.py itself at ce6968c: make_film_190s.png, make_film_rest_5s.mp4 (1920x1080, 5 s)
- chairs cast no shadow on the snow in these pictures
