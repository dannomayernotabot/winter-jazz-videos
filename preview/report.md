# Film machine 6: preview of film seconds 56 to 86

Status: rendering (240 pictures, 640x360, 8 samples, 23 to 29 s each). Based on commit 1896670.

## Machine check
Setup finished with exit code 0; the four expected fingerprints match (s2, frontages, assets, fonts). One S3 request answered 404 during the download; not traced.

    programs    38 files  eb1a93fea89d
    town        10 files  f23cec6697f6
    assets     378 files  abdbc9f97142
    all       c808cc718c92

## Faults
1. **76.5 to 78.3 s, the two front pairs: hooves sink too deep into the road.** Calculated from the pose code, not yet judged in a picture.
   Lowest hoof against the road: normal run on Lincoln -2.3 to +1.4 cm; front pair down to -7.6 cm (77.0 s), second pair from the front down to -6.7 cm (78.0 s).
   Cause: `film.pose` lets each reindeer float up to 10 cm up and down while in the air (`air * .10 * sin(...)`), and `film.touchdown` does not count that when it lifts them on to the road.
   Proposed cure: `touchdown.diff` (not applied). Calculated result: at most -4.5 cm (3 cm of that is the depth `touchdown` allows on purpose). The diff applies cleanly but has not been rendered.

## Calculated and in order
- Reindeer's way while landing: at most 0.95 cm of lift and 0.64 degrees of bend change per frame. With the diff: 1.5 cm and 1.0 degrees.
- Runners meet the road softly (from 20 cm at 78.5 s to contact at about 80.5 s).
- Camera path 56 to 86 s: at most 4.2 degrees/s of turn and 12.3 m/s, no jumps in either.

## Seen in the pictures so far
- 56.0 to 70.9 s: clean. Sleigh clear of roofs and trees, camera steady, no flicker (largest brightness step between pictures 0.75 of 255).
- The pale gap with straight sides in the forest left of the ski slope is no fault: it is where the mapped ski runs cut through the woods; the satellite picture shows it too. It does look like a pale square block in the haze, most of all from 62 to 65 s (upper right of the middle); taste, not error.
