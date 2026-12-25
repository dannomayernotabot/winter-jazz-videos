"""Finds sleigh pictures whose shadow picture has black or glaring areas away from the sleigh (in flight the measured snow can hang over trees and cars). scan_shadow.py WORKFOLDER"""
import glob, sys, re; sys.path.insert(0, 'blender'); import numpy as np, herolayer as h; from scipy.ndimage import binary_dilation as grow
for p in sorted(glob.glob(sys.argv[1] + '/layers/*_shadow.exr')):
    try: g = h.read(p); q = h.read(p.replace('_shadow', '_hero'))['Combined'][1::3, 1::3, 3]
    except Exception as e: print(p, e); continue
    c = g['Combined']; a = c[..., 3].clip(0, 1); f = c[..., :3].mean(-1) + 1 - a; m, n = min(len(q), len(f)), min(q.shape[1], f.shape[1]); far = ~grow(q[:m, :n] > .05, iterations=10); f = f[:m, :n]; dark, bright = int(((f < .1) & far).sum()), int(((f > 1.6) & far).sum())
    if dark > 60 or bright > 400: print(re.search(r'f(\d+)\.', p)[1], 'dark', dark, 'bright', bright)
print(len(glob.glob(sys.argv[1] + '/layers/*_shadow.exr')), 'shadow pictures looked at, of', len(glob.glob(sys.argv[1] + '/layers/*_hero.exr')), 'sleigh pictures')
