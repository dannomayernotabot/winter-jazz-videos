# Last look at the resting view, on ce6968c

rest_06660.png: 1920x1080 with chairs, groomers, cars, smoke, breath and snowfall. Its only difference from the state with the diff below is that the prints reach a little further ahead of the leaders.

| Question | Answer |
|---|---|
| Do all hooves stand in trodden snow? | Yes, all that can be seen. |
| Do the prints appear ahead of the walking team? | They did, about one metre ahead of the leaders at 243 s. Fixed: `since(13.65, 1.5)` becomes `since(12.1, .9)` in film.py. Checked walking (243 s) and at rest: prints_3x.jpg. |
| Breath | Keep .45. In its strongest second in the minute checked (267 s) it can be seen in front of the first animal and the head stays readable. At .65 and .9 it covers the muzzle: breath_45_65_90.jpg, top to bottom. |
| Does the breath leave the noses? | Yes at the animal looked at closely. |
| Does the turn end softly with the new tilt? | Yes, by the numbers of the path: 4.2 degrees a second at 251 s, 2.1 at 253, 0.5 at 255, 0.06 at 256, still at 257. The tilt goes with it, never faster than 0.34. The strongest braking after 248 s is 1.4 degrees per second squared. |

Not seen: the turn as a moving picture. My preview was stopped with 2 of 26 key pictures done, because machine 10 renders 240 to 268 s. Whoever has that piece should look at it once in motion.

make_film.py selftest was not run here.
