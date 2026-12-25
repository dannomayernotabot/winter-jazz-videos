# Test drive, round 2: film time 80 to 165 s

Commit a1cee4c, with `grade.py` as in ef05ad9 (current haze). **No change to the camera rows, so there is no diff this time.**

## Contacts and blocked views (`testdrive.py`, on built scenes)
| film time | positions | result |
|---|---|---|
| 80 to 104 s | 99 | no problems |
| 104 to 124 s | 83 | no problems |
| 124 to 144 s | 83 | no problems |
| 144 to 165 s | 87 | no problems |

## Watched as an editor
How it was judged: 18 pictures of each clip looked at enlarged, brightness and picture-to-picture change measured over all pictures,
camera movement computed from `journey.py`. The clips were not watched playing.

**104 to 124 s, the crossing (`preview_104_124.mp4`)**: works.
- Calm: the camera turns at most 1.3 degrees/s and accelerates at most 0.19 m/s2. It goes from 2.45 m right of the sleigh to 2.5 m left.
- Santa and the team are in view all the time. From about 112 to 116 s the camera is straight behind and the front pairs are mostly
  hidden by the rear ones; the antlers and Santa stay readable. This is unavoidable when changing sides, and short.
- Nothing passes between camera and sleigh. The signal arms at about 107 and 111 s pass above, at the top of the picture.

**144 to 162 s, take-off and first bend (`preview_144_162.mp4`)**: works, much better than in round 1.
- All four pairs, their legs and Santa are visible throughout. The front lifts first, the sleigh follows, then it clears the parked
  cars and the roofs. The climb is steady, without the earlier sag.
- Horizon level. Nothing between camera and sleigh. Antlers stay dark against the sky with the new haze.
- No jumps or flashes in the measured change from picture to picture, in either clip.

## Remarks, most noticeable first
1. **158 to 164 s: the camera turns at 7.2 to 8.7 degrees/s**, above the limit of 6 you gave me for changes (3.0 at 154 to 156 s, 4.6 at
   156 to 158 s). It comes from the bend in the route (the sleigh itself turns up to 9 degrees/s), and it was there before the new camera
   rows. In the pictures it reads as a banked turn, so I left it. A real cure is a wider bend in the route, not a camera row.
2. **154 to 162 s: the dark blue building on the right looks plain** next to its neighbours: flat wall, identical windows. It is in view
   for about 8 s and large at the end. The bare pale side wall at 155 to 158 s is similar. More detail there would pay off most.
3. **158 to 162 s: the runners look close to the roof edge** of the brick building. That is perspective; the test drive finds no
   contact, and the lowest flight clearance is 2.8 m.

## Gas station sign (10th Street, left side)
- `still_gas_sign.png` (free camera): GAS & SERVICE sits flat on the canopy and is centred. Middle of the text at x = 809.5 px, middle of the
  board, corrected for perspective, at 808.7 px.
- `still_gas_film_70.png` (film camera, 70.5 s): the station is only partly in the picture at the left edge, and this sign cannot be read.
  I did not search every film time for a better view.
- Small signs on the shop (SODA, COFFEE, SNACKS, ICE, AUTO SERVICE): the letters run together in this close still, because the narrow font
  leaves gaps of about one pixel. Only matters if the film ever gets this close. Possible fix, not tested: `c.space_character = 1.12`
  for sizes below .25 in `facade.py` text().

## Stills and time
- `still_takeoff_156.png`: film camera, 156.0 s, 1920x1080, 24 samples. The two gas stills have the same size and samples.
- Crossing: 160 pictures in 2337 s. Take-off: 144 pictures in 1586 s. Render process at most about 8.4 GB. No restarts.
- Trap: a built .blend holds relative texture paths. Moved to another folder, it renders magenta. Build it where it will be used.
