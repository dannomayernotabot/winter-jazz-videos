"""Santa's route and the camera, in street coordinates (x = d, y = s, z = metres above the 8th Street sidewalk datum).
Down Lincoln Avenue on the ground, lift-off at the courthouse, right-hand sweep over the Yampa, up the open face of Howelsen Hill,
touch-down on the ridge above it. There Santa rests over the lights of town: from LOOP[0] on the camera stands still, and LOOP repeats without a seam."""
import math, os, sys, numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
FPS = 24; DATUM = 2048.2; LIFT = 812.0; START = 384.0
_n = None
def near(s, d):
    global _n
    if _n is None: from plan_map import grids; _n = grids()[1]
    return _n(np.atleast_1d(np.asarray(s, float)), np.atleast_1d(np.asarray(d, float))) - DATUM
_g = np.arange(320, 1010, 5.); _z = None
def Z(s):
    """Street height along Lincoln: the real grade, smoothed."""
    global _z
    if _z is None: from scipy.ndimage import gaussian_filter1d; _z = gaussian_filter1d(near(_g, 0 * _g), 9)
    return np.interp(s, _g, _z)
# x (d), y (s), clearance over the ground
REST_AT, REST_LOOK = 184., 171.          # where the sleigh lies from the resting camera, and where that looks: degrees from +x (away from town) towards +y
W = np.array([(.0, 384, 0), (.5, 430, 0), (-.7, 490, 0), (.4, 560, 0), (.9, 630, 0), (-.4, 700, 0), (.2, 760, 0), (0, 800, 0), (1, 835, 1.6), (7, 872, 7), (24, 908, 14), (58, 934, 22), (102, 944, 29), (150, 935, 34), (205, 905, 38), (262, 862, 38), (318, 811, 35), (372, 756, 30), (426, 705, 24), (484, 664, 17), (545, 640, 13), (610, 627, 12), (672, 607, 13), (728, 590, 12), (770, 582.5, 7.5), (796, 586.5, 2.6), (811, 596.5, .5), (820, 604.6, 0), (838, 621, 0)], float)
# finished height of the ridge under the landing: metres before the stopping point, height
RIDGE = np.array([(0.0, 136.71), (4.0, 136.8), (8.1, 136.89), (12.1, 136.99), (16.1, 137.11), (20.1, 137.23), (24.1, 137.35), (28.0, 137.44), (32.0, 137.51), (36.1, 137.58), (40.1, 137.62), (44.2, 137.64), (47.8, 137.62), (51.8, 137.54), (55.9, 137.37), (66.0, 136.04), (74.2, 133.34), (82.0, 129.47), (95.3, 122.85)]).T
def build():
    xy = W[:, :2]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]; cx, cy = CubicSpline(l, W[:, 0]), CubicSpline(l, W[:, 1]); cl = PchipInterpolator(l, W[:, 2]); q = np.arange(0, l[-1], .5); x, y = cx(q), cy(q); from scipy.ndimage import gaussian_filter1d as G
    gz = np.where((np.abs(x) < 14) & (y < 960), Z(y), near(y, x)); fl = np.clip((y - LIFT) / 40 + (np.abs(x) > 14) * 9, 0, 1); gz = gz * (1 - fl) + G(gz, 24) * fl; z = gz + cl(q); z = np.where(fl > 0, G(z, 10) * fl + z * (1 - fl), z); e = l[-1] - q; w = np.clip((75 - e) / 40, 0, 1); w = w * w * (3 - 2 * w); z = z * (1 - w) + (np.interp(e, RIDGE[0], RIDGE[1]) + cl(q)) * w; P = np.c_[x, y, z]
    a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; sp = np.interp(a, [0, 20, 380, 440, 500, 620, 760, 1000, a[-1] - 170, a[-1] - 80, a[-1] - 30, a[-1] - 8, a[-1]], [4.2, 5.2, 5.4, 7.5, 11, 15, 16, 14, 13, 9, 5, 2.4, .2]); t = np.r_[0, np.cumsum(np.diff(a) * 2 / (sp[1:] + sp[:-1]))]; return P, a, t, sp
P, A_, T_, SP = build(); ARR = float(T_[-1]); LOOP = (ARR + 9, ARR + 69); DUR = LOOP[1]; FRAMES = int(DUR * FPS)
def at(t): l = np.interp(t, T_, A_); return np.array([np.interp(l, A_, P[:, i]) for i in range(3)]), l
def sm(f, t, w=.5): return sum(f(np.clip(t + k * w / 4, 0, T_[-1])) * c for k, c in zip(range(-4, 5), (1, 3, 6, 9, 10, 9, 6, 3, 1))) / 48
def way(q):
    """direction of travel; still defined when the sleigh stands"""
    l = at(q)[1]; a, b = max(l - .8, 0), min(l + .8, A_[-1]); return np.array([np.interp(b, A_, P[:, i]) - np.interp(a, A_, P[:, i]) for i in range(3)]) / (b - a)
speed = lambda t: float(np.interp(t, T_, SP)) if t < ARR else 0.
gait = lambda t: float(np.clip(speed(t) / 2.2, 0, 1)) if t > 20 else 1.          # legs come to a stand with the sleigh
def sleigh(t):
    """position, yaw, pitch, roll, trot phase, airborne 0..1"""
    p = at(t)[0]; v = sm(way, t, .5); v2 = sm(way, t + .4, .5); yaw = math.atan2(-v[0], v[1]); dy = (math.atan2(-v2[0], v2[1]) - yaw + math.pi) % (2 * math.pi) - math.pi
    air = float(np.clip((p[1] - LIFT) / 30, 0, 1)) if abs(p[0]) < 14 else float(np.clip((A_[-1] - 28 - at(t)[1]) / 30, 0, 1)); sp = speed(t); pitch = math.atan2(v[2], math.hypot(v[0], v[1])); roll = float(np.clip(math.atan(sp * dy / .4 / 9.8), -.5, .5)) * -air * .8; bob = air * .35 * math.sin(t * 1.1); return p + np.array([0, 0, bob]), yaw, pitch, roll, float(phase(t)), air
_ph = np.r_[0, np.cumsum(np.diff(T_) * np.minimum(SP[1:], 5.6) / 2.53)]
phase = lambda t: np.interp(t, T_, _ph)
# camera, relative to the sleigh's smoothed heading: back, side (+ right), height above the sleigh, look-ahead, look height, lens; one row per moment
def K():
    tl = float(np.interp(LIFT, P[:900, 1], T_[:900])); e = ARR
    return np.array([(0, 11, 3.2, 1.6, 6, 1.6, 27), (7, 8.4, 1.6, 3.0, 6, 1.3, 28), (22, 7.2, -1.8, 2.5, 6, 1.4, 29), (36, 8.6, 1.9, 3.5, 7, 1.5, 28), (52, 7.0, -1.2, 2.4, 6, 1.5, 30), (tl - 9, 8.5, 1.0, 2.9, 8, 1.8, 28), (tl + 1.5, 9.5, 1.4, 1.4, 8, 2.2, 26), (tl + 7, 11, 2.5, 1.8, 7, 1.6, 26), (tl + 15, 12, -4.5, 3.6, 6, .4, 27), (tl + 24, 12, -3.0, 4.2, 8, .4, 28), (tl + 34, 11, 2.5, 3.0, 8, 1.4, 28), (e - 20, 10.5, 3.5, 2.6, 7, 1.4, 28), (e - 11, 11, 6, 3.4, 4, 1.2, 27), (e - 3, 9, 13, 5, 3, 1., 26), (e + 5, 8, 15, 6, 3, 1., 26)], float)
KEY = K(); _k = PchipInterpolator(KEY[:, 0], KEY[:, 1:])
_m = P[-1] + 4.5 * way(ARR); _r = math.radians(REST_AT)
REST = (_m - 19 * np.array([math.cos(_r), math.sin(_r), 0]) + np.array([0, 0, 7.]), (math.radians(REST_LOOK), math.radians(-7.5)), 26.)      # the resting camera: place, direction, lens
def camera(t):
    b, sd, h, la, lh, lens = _k(min(t, KEY[-1, 0])); f = lambda q: at(np.clip(q, 0, T_[-1]))[0]; c = sm(f, t, .5); v = sm(way, t, 2.2); v[2] *= .45; v /= np.linalg.norm(v); r = np.array([v[1], -v[0], 0]); r /= np.linalg.norm(r)
    p = c - v * b + r * sd + np.array([0, 0, h]); g = Z(p[1]) if abs(p[0]) < 14 and p[1] < 960 else float(near(p[1], p[0])[0]); p[2] = max(p[2], g + 1.3); hand = np.array([math.sin(t * .9) + .5 * math.sin(t * 2.3 + 1), 0, math.sin(t * 1.3 + 2)]) * .03; k = float(np.clip((t - ARR + 13) / 22, 0, 1)); k = k ** 3 * (10 - 15 * k + 6 * k * k); g = c + v * la + np.array([0, 0, lh]); d = g - p; d /= np.linalg.norm(d); a = math.atan2(d[1], d[0]); b = REST[1]; a += ((b[0] - a + math.pi) % (2 * math.pi) - math.pi) * k; el = math.asin(d[2]) * (1 - k) + b[1] * k; q = (p + hand * (1 - k)) * (1 - k) + REST[0] * k
    return q, q + 12 * np.array([math.cos(el) * math.cos(a), math.cos(el) * math.sin(a), math.sin(el)]), float(lens * (1 - k) + REST[2] * k)
if __name__ == '__main__':
    print('duration', round(DUR, 1), 's', FRAMES, 'frames; lift-off at', round(float(np.interp(LIFT, P[:900, 1], T_[:900])), 1)); ts = np.arange(0, DUR, .25); S = [sleigh(t) for t in ts]; pos = np.array([s[0] for s in S]); cam = [camera(t) for t in ts]; cp = np.array([c[0] for c in cam]); ct = np.array([c[1] for c in cam])
    gr = near(pos[:, 1], pos[:, 0]); cg = near(cp[:, 1], cp[:, 0]); off = np.abs(pos[:, 0]) > 14; print('min sleigh clearance in flight', round(float((pos[:, 2] - gr)[off].min()), 1), 'camera', round(float((cp[:, 2] - cg)[off].min()), 1)); print('max pitch', round(max(abs(math.degrees(s[2])) for s in S), 1), 'max roll', round(max(abs(math.degrees(s[3])) for s in S), 1), 'max yaw rate deg/s', round(float(np.abs(np.degrees(np.diff(np.unwrap([s[1] for s in S])))).max() / .25), 1))
    d = ct - cp; d /= np.linalg.norm(d, axis=1)[:, None]; print('camera turn deg/s max', round(float(np.degrees(np.arccos(np.clip((d[1:] * d[:-1]).sum(1), -1, 1))).max() / .25), 1), 'camera speed max', round(float(np.linalg.norm(np.diff(cp, axis=0), axis=1).max() / .25), 1))
    for t in range(0, int(DUR), 8): p, y, pi, ro, ph, air = sleigh(t); c = camera(t); print(f't{t:4d} s{p[1]:6.0f} d{p[0]:6.1f} z{p[2]:6.1f} clr{p[2]-near(p[1],p[0])[0]:6.1f} yaw{math.degrees(y):6.0f} pitch{math.degrees(pi):5.1f} roll{math.degrees(ro):6.1f} | cam {np.round(c[0],1)} air {air:.1f}')
