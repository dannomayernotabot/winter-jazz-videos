# Lincoln Avenue from the air: roofs and side walls

Work in progress, built on 55cef50. `blender/blocks/rooftops.py` is the module; stills, test drive and preview follow.

Line for `film.py` (its owner adds it), in build(), right after the line that ends with `'corners set into the ground')` and before the streetscape:

    from blocks import rooftops; say('rooftops', rooftops.build(C('rooftops'), t0, t1))

`facade.diff`: letters of small signs no longer run together (`git apply facade.diff`).
