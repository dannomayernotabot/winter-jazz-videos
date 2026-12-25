# The resting view with everything in it

Checked on 980a2d3 (still and geometry). The diffs are made against 49c6eb0. rest_06660_before.png is 980a2d3 as it was; rest_06660.png has the fixes below. The chairs come from liftlayer.py.

## Found at 3x, and fixed

| What was wrong | Cause | Fix |
|---|---|---|
| Front hooves on clean snow, prints half a metre too far back | film.trodden used the old places of the team | your 7d06e58 already moves them; my diff only adds that the snow closes round each hoof |
| Near leader's front hoof touched the lower edge of the picture | resting camera tilted down 7.5 degrees | 8.6 degrees (journey.py), about 27 pixels more room |
| Bright lamp on the crest right behind Santa | top of the ski mast at (572, 700), 163 m away | this one mast is 11 m high instead of 14.5 m (terrain.py); its light on the slope is unchanged |
| Four windows lighting up on a house that is not there, at (-295, 617 to 640) | aspen.carve() removes the house, life.py did not know | left out when life.py bakes its places |

rest_06660.png was made with my own correction of the print positions, before I saw 7d06e58. The final diffs are compiled and the snow layer builds with them, but this exact combination has not been rendered as a still.

## Checked and right

- **Smoke:** 513 chimneys, every one in view has real geometry under it.
- **Dark windows:** 7532, all in view sit on a real wall.
- **Cars:** 158 m or more from the lift towers, 40 m from the nearest ski mast.
- **Groomers:** 34 m or more from the lift towers, 30 m from the rope, 8 m from trees, 6.5 m from masts. They never pass under the rope.
- **Runners:** they lie in the snow, the shadow under the sleigh is closed.
- **Tree tops at the left edge:** clean against the sky, nothing cut off.

## The turn into the rest, 236 to 258 s

By the numbers of the path: the fastest turn is 9.7 degrees a second at 240 s. It slows down evenly from there, to 4 at 251 s and to a standstill at 257 s. The tilt never moves faster than 0.34 degrees a second.

The moving preview is being rendered and is not judged yet. It comes from the real film maker (640x360, 24 pictures a second), without the lift chairs, because make_film.py does not lay them over yet.

## Not done

The 30 s clip of the old camera was stopped, as asked.
