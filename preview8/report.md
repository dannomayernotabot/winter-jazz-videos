# Preview of film seconds 176 to 214: over the valley and up the ski slope
640x360, 8 samples, 8 pictures per second, 304 pictures, 3128 s in all (about 10 s a picture), own memory up to about 4.9 GB. Commit 1896670.
Picture places below are for 640x360, from the top left.

## Result: no fault that should hold up the final render
- testdrive.py on this very scene, every 0.25 s: 158 positions, no contact, nothing blocks the view, no problems. This includes the trees.
- Closest to a mast top: sleigh 20.3 m (196.8 s), camera 23.3 m. Closest to the lift rope: sleigh 15.1 m (197.5 s), camera 18.7 m. The lift chairs were not part of this.
- Foot of the hill, x = 444, about 190 s: no seam seen; the ground heights have no step there.
- Mean brightness of the pictures runs smoothly, with no jump: 112 at 176 s, 173 at 198 s, 176 at 205 s, 161 at 214 s. Almost nothing is burnt out (0.05 % of the picture at most).
- Ski jumps, lift line and the new ski lights look right; the light fades softly behind the masts.

## Small things, none urgent
1. From about 190 s: masts, lift towers and huts have almost no contact shadow on the lit slope. Cause: many wide lamps 60 m up (terrain.lights). Already accepted.
2. 199 to 202 s, right side, about (550, 120) at 200.5 s: the roof snow of the hut on the slope is as bright as the slope behind it, so its chimney seems to float; a Poma mast in front looks like a stilt under the hut. The walls do reach into the ground. Cause: the same even light; the mast is a chance overlap.
3. 189 to 194 s, about (320, 260): for the same reason the roof of the lift's bottom station shows only as a dark V.
4. 189 to 196 s, about (360, 200): the tall unlit mast beside the lift station is a ball field pole, blocks/valley.py line 400, place (441, 690). It looks odd so close to lit masts. If wanted, take that one entry out of the list.

## Not tested
Fine flicker (thin ropes, small lamps, snow grain) cannot be judged at 8 pictures per second and 8 samples. Pictures were looked at two per second up to 205 s, then every 0.75 s; between them only the measurements count. Lift chairs are missing in this preview, as expected.
