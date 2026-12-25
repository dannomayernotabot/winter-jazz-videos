# Lincoln Avenue from the air: roofs and side walls

Built on 55cef50. Finished; nothing here needs another file except the one line below.

## To take over
1. `blender/blocks/rooftops.py` (new).
2. One line for `film.py`, in build(), right after the line that ends with `'corners set into the ground')` and before the streetscape:

       from blocks import rooftops; say('rooftops', rooftops.build(C('rooftops'), t0, t1))

3. `facade.diff` (`git apply facade.diff`): a little more letter spacing for the narrow font below size .25. BRAKES, SHOCKS, ICE and AUTO SERVICE
   are clear now, see `stills/small_signs_after.jpg`. It applies to all small signs in that font, not only at the gas station.

## How it works
The module has no list of buildings. It finds every flat roof by its plain snow slab, measures wall tops, neighbours and free wall with rays, and
replaces the slab. If a building changes, its roof follows. 73 roofs, 962 things on them, 156 wall caps.
- **Roofs:** wind-shaped snow with wedges behind parapets and tails behind units, uneven snow on the wall caps, heating units with snow hoods, kitchen
  exhausts, flues with faint steam, vents, hatches, lit skylights, chimneys, ducts, dishes, conduit, bare wet patches round warm pipes.
- **Side and rear walls:** brick courses, worn paint, windows (some lit, some bricked up), downspouts with icicles, meters, louvers, doors, ladders.
  Bare rendered walls become painted brick. Four faded painted signs with invented, generic words (MERCANTILE, LIVERY, DRY GOODS, HARDWARE).

## Checks
| check | result |
|---|---|
| test drive 60 to 84 s, 99 positions | no problems |
| test drive 150 to 166 s, 66 positions | no problems |
| cost | about 25 s more building time; render time per picture not higher (39 to 72 s after, 48 to 88 s before, at 1280x720 and 24 samples; other work ran alongside the "before" pictures) |
| geometry | 1.6 million distinct triangles (copies share theirs), all roofs at the finest setting |
| light | no lamps added; skylights and windows only glow |

After the test drives I added the MERCANTILE sign (flat paint on the wall behind the gas station) and changed the brick colour of the walled-up
windows. The drives were not repeated for that. The 66 s still shows the final state; the others and the preview are from just before it.

## Pictures
- `stills/NNs_before.jpg` and `NNs_after.jpg`: 66, 74, 80, 154, 156, 158, 160, 163, 270 s. `roofs_free_camera.jpg`: town only, free camera.
- `preview_150_166.mp4`: 640x360, 8 samples, 8 pictures per second. Judged from 12 enlarged pictures and the change from picture to picture over the
  whole clip (no jumps), not watched playing.
- Most visible gain at 156 to 163 s. From the ground (74, 80, 154 s) little changes. At 270 s no difference can be seen at this size.

## Decisions
- Everything keeps 1.7 m from the sleigh and the camera, and tall things stay away from the street front, so the street view is unchanged there.
- The gas station canopy gets snow only: it stands on posts.
- Steam does not move. It is faint and in view for a few seconds only.

## Not done, or seen on the way
- Pitched roofs are untouched (the bank at 5th and Lincoln, for example). So are buildings of `terrain.py`, such as the dark blue one.
- A thin dark joint remains between the two low roofs at 160 s. It reads as a gap between walls.
- At about 165 s a bright, hard-edged white area shows at the top right of the picture (the floodlit slope). Not from this module; worth a look.
- In the gas station's garage, tyres and tool chests seem to hover slightly above the floor. Only visible from close by.
