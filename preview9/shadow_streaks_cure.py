"""Proposal: cleans the thin outlines (one frame each, up to 30 %) out of the shadow pictures of herolayer.even(). Not part of the programs.
Use on g['Combined'] in herolayer.lay(), ONLY for the frames of even() high above the snow (there every true shadow is soft); near the touch-down the
shadows of hooves and runners are sharp and must not be filtered. Only frames are made again, no sleigh pictures."""
import numpy as np
from scipy.ndimage import median_filter, binary_dilation
def unlined(c, t=.012):
    r = c.copy()
    for k in range(3):
        d = c[..., 3] - c[..., k]; q = median_filter(d, 11, mode='nearest'); m = binary_dilation(abs(d - q) > t, iterations=3); r[..., k] = np.where(m, c[..., 3] - q, c[..., k])
    return r
