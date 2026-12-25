# Preview of film seconds 118 to 150: Lincoln Avenue up to lift-off
640x360, 8 samples, 8 pictures per second, 256 pictures, 5734 s in all (about 21 s a picture), own memory up to 10.8 GB. Code of 977ef43, so before the final commit ef74b9e.

## Result: no fault found
- testdrive.py on this scene, every 0.25 s: 133 positions, no contact, view free, runners and hooves on the road, no problems.
- No jump of camera or light: mean brightness stays between 104 and 116.
- Shop windows, signs, parked cars, lamps, traffic lights: nothing floating or sunk seen. Our lights are green, the cross street has red.
- Lift-off (from about 148.7 s) is very gentle: at 149.9 s the sleigh is hardly off the snow.

## Not tested
- Flicker in the garlands: with 8 samples the denoiser smears them from picture to picture, so this preview cannot show it.
- Breath, chimney smoke and moving cars: they are laid over the finished pictures and are not in this preview. There are no people in the street scene.
- Everything changed after 977ef43 (reindeer legs, green light glow).
Pictures were looked at two per second, from 146.5 s nearly three per second; between them only the measurements count.
