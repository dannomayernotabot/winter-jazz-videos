# warp.c old (c503c8c) against new (warp.c.diff), film seconds 99.7 to 101.2

Keys 2392 2401 2410 2420 2429, 1920x1080, 2 threads each, both at once on a machine doing nothing else.

**Verdict: do not use the new version as it is.** It removes the copies in the near tree, but trees 30 to 45 m away
break up into loose sparks, lose a fifth to a third of their bright pixels and sparkle more. See `six_frames_right_2x.png`.

## Middle key rebuilt (error 0..255)
| | whole old | whole new | near-tree box old | box new | >40 whole old | >40 whole new |
|---|---|---|---|---|---|---|
| 2410, two neighbours only | 3.179 | 3.295 | 10.00 | 10.09 | 17460 | 20392 |
| 2410, as in the film | 0.950 | 1.031 | 3.35 | 3.52 | 4141 | 4331 |
| 2420, two neighbours only | 3.470 | 3.592 | 10.53 | 10.62 | 22683 | 25786 |
| 2420, as in the film | 1.020 | 1.101 | 3.38 | 3.66 | 4923 | 4984 |

Tree crops at 2410 (error; pixels brighter than 200; copies = bright points with nothing bright within 2 pixels in the true picture)
| tree | true >200 | two neighbours old / new | as in the film old / new | film error old / new | film copies old / new |
|---|---|---|---|---|---|
| near left, 22 m | 12175 | 12082 / 10248 | 12184 / 10733 | 4.39 / 4.90 | 37 / 5 |
| middle left, 31 m | 4554 | 4110 / 3100 | 4315 / 3582 | 5.51 / 8.10 | 0 / 0 |
| right, 45 m | 2742 | 2665 / 1611 | 2745 / 1924 | 4.13 / 6.26 | 1 / 0 |

2420 shows the same (film copies near left 50 / 4).

## Strip 2401 to 2429 (29 pictures)
- Whole picture, change from picture to picture: old 6.67 to 7.61, new 6.55 to 7.48; both smooth, no step at a key. This is mostly the drive itself.
- Trees followed at their trunk. Points that light up by more than 40 for one picture only, per picture: near left 445 / 625, middle left 5 / 42, right 3 / 26 (old / new).
  Points that go out for one picture: 465 / 489, 26 / 37, 3 / 10. For the near tree part of this is real: lamps behind it move past the branches.
- Tree brightness, deviation from a smooth course: near 0.22 / 0.27 %, middle 0.05 / 0.16 %, right 0.04 / 0.14 %. No visible pulse per key in either, new is a little less steady.
- Time per picture for the view alone: old 1.58 s, new 1.99 s (+26 %). Peak memory 2.9 GB each.

Not tested: other parts of the film, a moving clip seen by eye, and which part of the change does the harm.
