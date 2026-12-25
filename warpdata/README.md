Data to test warp.c away from the render machine. Temporary.

- `k*.exr`: the six key pictures (as rendered) that the film uses for frames 2401 to 2429.
- `cams.json`: written by make_film.py's own planning (code c503c8c). Per key: frame, file, cam. Per frame: cam, late, fstop, focus, scenes (keys, u, w), id. The ids agree with the finished frames 2401 to 2415.
- `measure.py`: trees at 22, 31 and 45 m (TREES, BOXES) and the measurements. `strip` has been run on real data; `make` and `key` are written from the programs used for ../warptest but have NOT been run in this form.

Order in make_film.picture(): warp.Key(Combined, Depth, cam) per key, V.view(cam, keys, weights=u), then warp.shutter(rgb, z, cam, late), then warp.dof(rgb, z, cam, fstop, focus).

Differences from ../warptest/report.md: there key 2438 was left out, so frames 2425 to 2429 had slightly other weights than the film (at most 0.125 of one key).
In `strip` the near tree reaches past the edge of the picture; its "wobble: mean" says nothing, the other two trees are whole.
