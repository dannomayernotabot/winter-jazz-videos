"""Resamples satellite + relief into street coordinates and draws the route-planning map."""
import sys, os, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from street_frame import *; from pyproj import Transformer; from scipy.ndimage import map_coordinates, gaussian_filter
def grids():
    s2 = np.load(f'{B}/s2.npz'); T_ = Transformer.from_crs(4326, int(s2['epsg']), always_xy=True); a, b, c, d, e, f = s2['t']; rgb = s2['rgb'].astype('f4')
    dn, df = (dict(np.load(f'{B}/dem_{k}.npz')) for k in ('near', 'far'))      # read once: an open npz unpacks its arrays again at every access
    def ll(s, d_): x, y = s * T[0] + d_ * N[0], s * T[1] + d_ * N[1]; return P0[0] + x / KX, P0[1] + y / KY
    def sat(s, d_): lo, la = ll(s, d_); x, y = T_.transform(lo, la); i, j = (y - f) / e - .5, (x - c) / a - .5; return np.stack([map_coordinates(rgb[..., k], [i, j], order=1, mode='nearest') for k in range(3)], -1)
    def dem(D, s, d_):
        lo, la = ll(s, d_); n = 2 ** int(D['z']) * 256; x = (lo + 180) / 360 * n - int(D['x0']) * 256 - .5; y = (1 - np.arcsinh(np.tan(np.radians(la))) / math.pi) / 2 * n - int(D['y0']) * 256 - .5; return map_coordinates(D['h'], [y, x], order=1, mode='nearest')
    return sat, lambda s, d: dem(dn, s, d), lambda s, d: dem(df, s, d)
if __name__ == '__main__':
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    sat, near, far = grids(); s, d = np.meshgrid(np.arange(-100, 1300, 2.), np.arange(-300, 1100, 2.)); im = np.clip(sat(s, d) / 255, 0, 1); h = near(s, d)
    F, ax = plt.subplots(1, 2, figsize=(22, 11))
    ax[0].imshow(im, extent=(-100, 1300, 1100, -300)); ax[0].contour(s, d, h, np.arange(2030, 2500, 10), colors='c', linewidths=.4)
    for r in load('buildings'):
        for q in rings(r['geometry']): z = np.array([sd(p) for p in q]); ax[0].plot(z[:, 0], z[:, 1], 'r', lw=.5)
    for r in load('land'):
        if r['class'] in ('downhill', 'ski_jump') and r['geometry']['type'] == 'LineString': z = np.array([sd(p) for p in r['geometry']['coordinates']]); ax[0].plot(z[:, 0], z[:, 1], 'y' if r['class'] == 'downhill' else 'm', lw=1.2); ax[0].text(*z[len(z) // 2], r['name'], color='y', fontsize=7)
    ax[0].set_xlim(-100, 1300); ax[0].set_ylim(1100, -300)
    s, d = np.meshgrid(np.arange(-1000, 14000, 20.), np.arange(-7000, 4000, 20.)); H = far(s, d); im = np.clip(sat(s, d) / 255, 0, 1); ax[1].imshow(im, extent=(-1000, 14000, 4000, -7000)); ax[1].contour(s, d, H, np.arange(2000, 3400, 100), colors='c', linewidths=.4); ax[1].plot([366, 945], [0, 0], 'r', lw=3)
    plt.tight_layout(); plt.savefig(sys.argv[1], dpi=75)
    for dd in range(0, 1000, 50): print(dd, *(round(float(near(np.array([ss]), np.array([dd]))[0]) - 2045, 1) for ss in (400, 470, 520, 600, 700, 800, 930)))
    print('street grade', [round(float(near(np.array([float(ss)]), np.array([0.]))[0]), 1) for ss in range(350, 1000, 50)])
