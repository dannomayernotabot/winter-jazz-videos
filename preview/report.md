# Film machine 6: preview of film seconds 56 to 86

Status: ended at 227 of 240 pictures (last one 84.25 s) because the final render has priority; 84.4 to 86 s not seen (planned 240 pictures, 640x360, 8 samples, 23 to 29 s each). Based on commit 1896670.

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
- 56.0 to 84.25 s: clean. Sleigh clear of roofs and trees, camera steady, no flicker (largest brightness step between pictures 1.1 of 255).
- The pale gap with straight sides in the forest left of the ski slope is no fault: it is where the mapped ski runs cut through the woods; the satellite picture shows it too. It does look like a pale square block in the haze, most of all from 62 to 65 s (upper right of the middle); taste, not error.
- The back of Santa's hair changes between warm light and dull blue from picture to picture (73 to 80 s, brightness 65 to 95 of 255). Probably noise of 8 samples among thousands of lamps, smoothed by the denoiser; the final film lights the sleigh another way. Not yet tested.

## Hooves after the change, commit e20b225
Lowest hoof of each reindeer against the rendered road, cm, measured in the built scene (rear pair first, front pair last):

    76.00   81.4   73.4   54.8   47.3   51.8   42.9   18.1   11.1
    76.50   52.0   50.0   42.6   33.6   28.8   28.7    1.9    1.4
    77.00   32.0   35.4   30.8   24.7    7.3   13.0   -0.0   -0.0
    77.50   22.5   27.3   19.5   17.0    2.1    4.6   -0.1   -0.6
    78.00   18.6   22.0   10.4   10.9    0.1    2.3   -1.2   -0.4
    78.50   16.7   15.3    6.1    5.8   -1.2   -0.6   -1.8   -1.5
    79.00   10.9    8.7    2.1    2.4   -1.5   -2.1   -2.4   -1.1
    79.50    3.6    3.1   -1.7    1.0   -1.5   -2.8   -2.2   -0.6
    80.00   -1.1    0.7   -2.0   -1.6   -2.8   -3.2   -2.5    0.8
    80.50   -1.9    1.7   -2.6   -3.3   -3.5   -3.7   -1.2   -2.1
    81.00   -0.5   -0.1   -3.1   -3.2   -3.6   -4.1   -2.3   -4.5
    81.50    0.6   -2.3   -2.6   -2.6   -1.2   -3.0   -3.3   -3.1
    82.00   -1.2   -2.2   -2.2   -2.3    1.0   -1.5   -2.5   -2.3
    82.50   -2.1   -2.1   -2.2   -2.1   -1.2    0.5   -2.4   -2.3

Deepest point -4.5 cm at 81.0 s; a normal run goes to about -2.5 cm. The rendered road is within 1.3 cm of the height the code reckons with.
Pictures: hooves_*.jpg.

Clip: preview_56_84.mp4 (true speed, 8 pictures a second, old commit 1896670, so without the changed hooves). Sheets: one picture a second.

Pictures judged (e20b225): 77.0 s front pair just touching; 78.0 s front pair on the road, second pair touching; 80.5 s both stand slightly in the snow. Nothing hovers that should stand, nothing is buried.
