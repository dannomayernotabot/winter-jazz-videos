Data to test warp.c on a lit shop window behind a bare tree. Temporary.
The four key pictures as rendered that the film uses for frames 1320 to 1337, and cams.json from make_film.py's own planning (c503c8c): per key file and cam, per frame cam, late, fstop, focus, scenes (keys, u, w) and id (they agree with the finished frames), boxes for window, tree and street.
Frame 1329 lies exactly on key 1329. Order in make_film.picture(): warp.Key, V.view(cam, keys, weights=u), warp.shutter, warp.dof, then sleigh and grade.
