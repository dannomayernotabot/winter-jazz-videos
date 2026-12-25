# Merged scene: checks and repairs

Built from `15c4b73`. To take over: `terrain.diff` (one line) and `fixes.diff` (small changes in facade, street, b500, b700, b900, streetscape, rooftops). `scripts/find_floating.py` is new.

## 1. Merged scene
| Stretch | Build | Memory after building | Test drive |
|---|---|---|---|
| 145-170 s | 213-244 s | 5.1 GB | 104 positions, no problems |
| 80-150 s | 394 s | 5.7 GB | 291 positions, no problems |
| 60-85 s | 317 s | 5.8 GB | 104 positions, no problems |

Rendering at 1920 x 1080 with 24 samples: 114-149 s a picture, up to 7.5 GB. 145-170 s was built and driven again on the final code. The other two stretches were driven before a drift rule in rooftops.py was taken out again (see 4).

Pictures: `merged_160s.jpg` (merged version before the repairs), `roofs_160s_final.jpg` (after).

## 2. White area at about 165 s
It is the floodlit ski face. The lamps hung 34 m up and pointed away from the town, so along the mast line the light fell from full to nothing within 20 m. They now hang at 60 m, aim closer in and shine a little wider: calculated, the light fades over about 60 m and the face is about as bright as before. Compare `light_165s_before.jpg` and `light_165s_after.jpg`. The face also shows in the hill and crest shots; those were not rendered again.

## 3. Floating things
Searched s 420-880, 42 m to each side, for parts more than 2.2 cm from everything else; also compared the feet of all loose objects with the ground.

Repaired:
- Gas station garage: it had no floor at street level. It has one now, and the tool chests have feet (`garage_after.jpg`).
- Goods in the windows of 911, 902 and 903 hung 12 cm above the window floor; blocks in simply furnished shops (such as 842) 33 cm.
- Hats in clothes shops hung 12 cm above the coats; they sit on stands now (`shop_hats_after.jpg`).
- Pictures in gallery windows stood 10 cm too high.
- Parking signs were not fastened to their posts (`parking_sign_after.jpg`).
- BMO sign panel, restaurant chairs without legs in 704, wall boards in 704, croissants in baskets.
- From my rooftops.py: fan hoods, dishes, gas meters.

What the search still lists, as far as I looked through it: clothes on rails, sign letters, painted decoration, curtains, hats on mannequin heads, small clods of snow. It also lists very thin parts that are in fact fastened. Cars, benches, lamps, bins and trees stand on the ground; nothing is sunk deep.

## 4. Dark joint at 160 s: not solved
It lies under the coping of the low wall between the two roofs. Two attempts to bank snow against it changed nothing visible, so both were removed. It is small and in view for a moment only.

## Seen on the way
- The large flat roof on the right at 165 s (not from rooftops.py) has regular streaks that look like combed snow.
- The goods in the windows of 911, 902 and 903 are plain coloured blocks; noticeable only from close by.
