# Machine 7: preview of film seconds 148 to 176

Setup: fingerprints as expected; `film_part.py check` at 1896670: all c808cc718c92.
Preview: 640x360, 8 samples, 8 pictures per second; about 22 s a picture; whole machine at most 10.9 GB so far.

Looked at so far (every third picture as an image, all pictures by numbers):
- 148.0 to 154.2 s: run and lift-off. No contact seen, no jump of camera or light (mean brightness 103 to 109 of 255).
- Far lit trees look smeared in some pictures. Probably the denoiser at 8 samples, not verified with more samples.
- 154.2 to 160.0 s: climb over the parked cars, street trees and first roofs. Shaped roofs look right, their units, vents and snow stand on something. Brightness falls evenly from 102 to 82 as the lit street is left behind; no jump. Clearance to trees (156 to 158 s) and to the brick block (159 to 162 s) looks sufficient, to be measured with testdrive.py after the render.
