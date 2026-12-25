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

## Stills with the new camera (244, 246, 248, 250, 252, 254 s; 960x540, 16 samples; head cb02f66): right
- `stills_new_camera.jpg`. All hooves are in the picture in all six; by calculation the lowest hoof is 28 of 540 lines or more above the edge in all six, and 19 at rest (257 s). Hooves stand in trodden snow with shadows. Town complete, streets and windows lit, no holes or dark patches.
- About 82 s a picture. Highest memory in use on the machine so far, all runs: 11.93 GB.
- The first preview (old camera) was stopped at 249.6 s on request; its first seconds are in `sheet_first_seconds.jpg`. A new one, 240 to 249 s from head 6938ea9, is running.

## Moving preview 240 to 249 s, new camera (head 6938ea9; 640x360, 8 samples, 8 pictures a second): clean
- `preview_240_249.mp4`, `sheet_240.jpg`. 72 pictures in 43 minutes with the building of the scene; about 30 s a picture.
- Camera turns evenly; the extra tilt cannot be seen as a movement of its own. All hooves stay in the picture.
- Hoof prints: the snow ahead of the leaders is untouched, the prints begin under them.
- Light: the mean brightness of upper, middle and lower third steps at most 0.6 of 255 grey levels between pictures; no jumps.
- Town complete, no dark patches or floating things seen. Fine flicker cannot be judged at 8 samples, 640x360 and 8 pictures a second.
- Not looked at in motion here: 249 to 258 s (other machine). Not measured: memory of the final render's own key pictures. The previews peaked at 11.93 GB in use on the machine.

## Final render, part 23 of 24 (276.5 to 296.5 s, resting view): finished and uploaded
- Common version 5dca3a7, check line: all ea0e22bc9915. 20 of 20 pieces of video in `final/part23` (68 MB), each with 120 pictures.
- Measured on 4 cores: key pass 5 to 8 minutes, frame about 1.9 s in batches of 48, piece of video 15 to 20 s. Highest memory in use 13.17 GB (chairs beside the first key), otherwise about 12.4 GB with a key and 4 GB without.
- Every piece decoded and compared picture by picture: brightness steps at most 0.06 of 255 grey levels, no jumps. The original pictures run through the joins without a step (3 joins compared).
- Every 2 s the change from picture to picture is 0.6 instead of 0.35 grey levels: these are the key pictures of the video encoding (crf 21), not the film. Judged too small to be seen; not checked on a large screen.
- Looked at closely: single frames of the first 13 s, not every frame.

## Final render, 160 to 165 s (frames 3840 to 3959): finished and uploaded, the jump is cured
- Version f692411b, check line: all 709b882aab59. One piece of video in `final/part13` (4.1 MB), decoded: 120 pictures, 1920x1080. It replaces the safe copy made with a8c064a.
- Fault found and cured: from frame 3889 to 3890 the reflections in the red back of the sleigh jumped. In the finished frames 32 % of the red area changed by more than 10 grey levels, now 12 % (usual there: 10 to 20 %); the mean step was 6.1 levels, now the largest between 3885 and 3959 is 1.4.
- The cure made 70 sleigh pictures and frames again (3890 to 3959), no key pictures. Shadow pictures equal to the old ones in the five frames compared (one differs by 0.001). Coverage is equal there too, but in 3890 to 3896 some 2000 edge pixels in the fur of the reindeer have other grain; movement at the seam is unchanged.
- To check at the join: the red back is now lighter near the end (mean red 70 instead of 65 at 3955), so the frames from 3960 on must come from the same version.
- Shadow on open ground: good. No black trunks, glare or straight edges seen; `scan_shadow.py` lists nothing. From 3930 the rim of the snow patch is grainy in the shadow picture (up to 12 %), but this does not show in the finished frames (correlation at most 0.11).
- No other one-frame jumps found by comparing the frames of the first version in blocks of 24 pixels; the largest steps looked at are bright things passing. Looked at by eye: single frames, not all.
- Measured: 21 key pictures in about 80 minutes, a sleigh picture about 7.7 s, with the cure about 18 s. Highest memory in use 11.93 GB.
