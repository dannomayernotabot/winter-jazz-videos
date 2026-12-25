# Machine 10: preview of film seconds 240 to 268 (640x360, 8 samples, 8 pictures a second), commit 1896670

State: running. Setup matches all fingerprints; `film_part.py check` gives all = c808cc718c92.

- Speed: about 33 s a picture. Highest memory in use on the machine so far: 11.9 GB (limit for an alarm: 13 GB).
- Camera path by calculation: at most 9.7 degrees a second (240.3 s), slows evenly from 245 s, stands still from 256.5 s.

## Seen so far (240 to 245 s)
- No jumps of light, nothing close to the lens, hooves on the snow.
- Cosmetic, 240.0 to 241.2 s, right edge behind the lift tower: a small real wood (about s 860 to 990, d 975 to 1035) has straight edges like a cut-out block.
  Cause: terrain.py `forest()` plants woods() from the satellite picture at full density and full height up to the edge.

## Fault: the front pair of reindeer leaves the picture at the bottom (246.0 to 253.5 s)
- Seen from 246.75 s, lower edge, right of the middle: legs, then the belly, of the foremost near reindeer are cut off. Worst at 248.5 s: hooves 31 of 360 lines (9 %) below the edge.
- Cause: journey.py `rest()` lets the camera pass over the team while it looks up from -12 to -7.5 degrees; nothing keeps the front hooves in the picture.
- Cure: `framing.diff` (one place in journey.py): between 242 and 256.5 s the camera looks up to 2.6 degrees lower, with a lens up to 2.5 mm wider. Calculated: hooves always inside, tilt at most 0.9 degrees a second,
  all other seconds and the resting loop unchanged (compared every 1/24 s from 0 to 320 s). Not yet tried as a rendered picture.
- To consider: at rest the front hooves stand only about 3 of 360 lines above the lower edge.
