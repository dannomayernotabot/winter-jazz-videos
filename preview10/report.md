# Machine 10: preview of film seconds 240 to 268 (640x360, 8 samples, 8 pictures a second), commit 1896670

State: running. Setup matches all fingerprints; `film_part.py check` gives all = c808cc718c92.

- Speed: about 33 s a picture. Highest memory in use on the machine so far: 11.9 GB (limit for an alarm: 13 GB).
- Camera path by calculation: at most 9.7 degrees a second (240.3 s), slows evenly from 245 s, stands still from 256.5 s.

## Seen so far (240 to 245 s)
- No jumps of light, nothing close to the lens, hooves on the snow.
- Cosmetic, 240.0 to 241.2 s, right edge behind the lift tower: a small real wood (about s 860 to 990, d 975 to 1035) has straight edges like a cut-out block.
  Cause: terrain.py `forest()` plants woods() from the satellite picture at full density and full height up to the edge.
