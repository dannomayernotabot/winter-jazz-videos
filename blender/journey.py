"""Santa's route and the camera, in street coordinates (x = d, y = s, z = metres above the 8th Street sidewalk datum).
A quiet start in the old residential streets, a left-hand sweep over the roofs of Old Town, down Lincoln Avenue on the ground, lift-off at the courthouse, right-hand sweep over the Yampa, up the open face of Howelsen Hill,
touch-down on the ridge above it. There Santa rests over the lights of town: from LOOP[0] on the camera stands still, and LOOP repeats without a seam."""
import math, os, sys, numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
FPS = 24; DATUM = 2048.2; LIFT = 812.0; ASPEN = -362.; HOLD = 5.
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
def ZA(s):
    """Height of Aspen Street, one block of it (9th to 8th)."""
    global _za
    if _za is None: from scipy.ndimage import gaussian_filter1d; g = np.arange(420, 660, 5.); _za = g, gaussian_filter1d(near(g, 0 * g + ASPEN), 4)
    return np.interp(s, *_za)
_za = None
# x (d), y (s), clearance over the ground
REST_AT, REST_LOOK = 191., 181.          # where the sleigh lies from the resting camera, and where that looks: degrees from +x (away from town) towards +y
W = np.array([(ASPEN, 528, 0), (ASPEN, 509, 0), (ASPEN, 498, .5), (-361.6, 478, 3.6), (-358, 446, 10.5), (-346, 402, 18), (-318, 353, 25), (-270, 307, 30), (-205, 278, 32), (-136, 273, 30), (-77, 291, 24), (-35, 325, 15.5), (-10, 366, 7), (-1.2, 400, 1.7), (0, 420, .2), (.2, 436, 0), (-.7, 490, 0), (.4, 560, 0), (.9, 630, 0), (-.4, 700, 0), (.2, 760, 0), (0, 800, 0), (1, 835, 1.6), (7, 872, 7), (24, 908, 14), (58, 934, 22), (102, 944, 29), (150, 935, 34), (205, 905, 38), (262, 862, 38), (318, 811, 35), (372, 756, 30), (426, 705, 24), (484, 664, 17), (545, 640, 13), (610, 633, 13), (672, 628, 14), (728, 617, 13), (768, 605.5, 8), (792, 601, 1.8), (808, 602, .25), (820, 607, 0), (838, 621, 0)], float)
# height of the last stretch: metres before the stopping point, height; the finished snow of the crest up to 26 m, beyond that the air over the slope below it
RIDGE = np.array([(0.0, 136.72), (4.0, 136.81), (8.0, 136.89), (12.0, 136.98), (16.0, 137.08), (20.0, 137.14), (24.0, 137.14), (28.0, 137.1), (36.0, 136.95), (50.0, 135.9), (70.0, 133.5), (95.0, 131.0)]).T
def build():
    xy = W[:, :2]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]; cx, cy = CubicSpline(l, W[:, 0]), CubicSpline(l, W[:, 1]); cl = PchipInterpolator(l, W[:, 2]); q = np.arange(0, l[-1], .5); x, y = cx(q), cy(q); from scipy.ndimage import gaussian_filter1d as G
    k = lambda i: float(q[np.argmin((x - W[i, 0]) ** 2 + (y - W[i, 1]) ** 2)]); ON = ROADS(k); gz = np.where((np.abs(x) < 14) & (y < 960), Z(y), np.where((np.abs(x - ASPEN) < 5) & (y > 440), ZA(y), near(y, x)))
    fl = np.clip(np.min([np.maximum(np.maximum(a - q, q - b), 0) for a, b in ON], 0) / 40, 0, 1); gz = gz * (1 - fl) + G(gz, 24) * fl; z = gz + cl(q); z = np.where(fl > 0, G(z, 10) * fl + z * (1 - fl), z); e = l[-1] - q; w = np.clip((75 - e) / 40, 0, 1); w = w * w * (3 - 2 * w); z = z * (1 - w) + (np.interp(e, RIDGE[0], RIDGE[1]) + cl(q)) * w; P = np.c_[x, y, z]
    a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; o = a[np.argmin(np.abs(q - k(I0)))] - 52; sp = np.interp(a, [0, 5, 14, 34, 70, 140, 260, o - 190, o - 80, o - 18, o + 12, o + 380, o + 440, o + 500, o + 620, o + 760, o + 1000, a[-1] - 170, a[-1] - 80, a[-1] - 30, a[-1] - 8, a[-1]], [.3, 1.7, 3.4, 6, 8.5, 11, 12.5, 12.5, 11, 6.5, 5.3, 5.4, 7.5, 11, 15, 16, 14, 13, 9, 5, 2.4, .2]); t = HOLD + np.r_[0, np.cumsum(np.diff(a) * 2 / (sp[1:] + sp[:-1]))]; return P, a, t, sp, [tuple(float(np.interp(v, q, a)) for v in e) for e in ON]
I0 = int(np.argmax((W[:, 2] == 0) & (np.abs(W[:, 0]) < 14))); I1 = int(max(i for i in range(len(W)) if W[i, 2] == 0 and abs(W[i, 0]) < 14))      # first and last waypoint with the runners on Lincoln
ROADS = lambda k: [(-1., k(1)), (k(I0), k(I1))]          # stretches on a road, along the path: Aspen, Lincoln
P, A_, T_, SP, ROAD = build(); TDOWN, TLIFT = (float(np.interp(v, A_, T_)) for v in ROAD[1]); ARR = float(T_[-1]); LOOP = (ARR + 9, ARR + 69); DUR = LOOP[1]; FRAMES = int(DUR * FPS)
_along = PchipInterpolator(np.r_[T_[0] - 1, T_, T_[-1] + 1], np.r_[A_[0], A_, A_[-1]])      # smooth, or the speed changes in steps every half metre and the sleigh stops with a jerk
def along(t): return _along(np.clip(t, T_[0], T_[-1]))
def at(t): l = along(t); return np.array([np.interp(l, A_, P[:, i]) for i in range(3)]), l
def sm(f, t, w=.5): return sum(f(np.clip(t + k * w / 4, 0, T_[-1])) * c for k, c in zip(range(-4, 5), (1, 3, 6, 9, 10, 9, 6, 3, 1))) / 48
def way(q):
    """direction of travel; still defined when the sleigh stands"""
    l = at(q)[1]; a, b = max(l - .8, 0), min(l + .8, A_[-1]); return np.array([np.interp(b, A_, P[:, i]) - np.interp(a, A_, P[:, i]) for i in range(3)]) / (b - a)
speed = lambda t: float(np.interp(t, T_, SP)) if HOLD < t < ARR else 0.
gait = lambda t: float(np.clip(speed(t) / 2.2, 0, 1))          # legs stand and start with the sleigh
def height(x, y): return float(Z(y)) if abs(x) < 14 else float(ZA(y))       # road surface on Lincoln or Aspen
def trail(s):
    """Runner track along Lincoln: its x at s, and 1 where the runners touch the road, 0 where the sleigh is in the air."""
    m = (A_ > ROAD[1][0] - 3) & (A_ < ROAD[1][1] + 3); y = P[m, 1]; return float(np.interp(s, y, P[m, 0])), float(np.clip(min(s - y[0], y[-1] - s) / 2, 0, 1))
def off(t):
    """metres travelled since, or still to go to, the nearest road"""
    l = at(t)[1]; return min(max(a - l, l - b, 0) for a, b in ROAD)
def sleigh(t):
    """position, yaw, pitch, roll, trot phase, airborne 0..1"""
    p = at(t)[0]; v = sm(way, t, .5); v2 = sm(way, t + .4, .5); yaw = math.atan2(-v[0], v[1]); dy = (math.atan2(-v2[0], v2[1]) - yaw + math.pi) % (2 * math.pi) - math.pi
    air = float(min(np.clip(off(t) / 30, 0, 1), np.clip((A_[-1] - 28 - at(t)[1]) / 30, 0, 1))); sp = speed(t); pitch = math.atan2(v[2], math.hypot(v[0], v[1])); roll = float(np.clip(math.atan(sp * dy / .4 / 9.8), -.5, .5)) * -air * .8; h = float(np.clip(min(off(t), A_[-1] - 28 - at(t)[1]) / 120, 0, 1)); bob = h * h * (3 - 2 * h) * .35 * math.sin(t * 1.1); return p + np.array([0, 0, bob]), yaw, pitch, roll, float(phase(t)), air
_ph = np.r_[0, np.cumsum(np.diff(T_) * np.minimum(SP[1:], 5.6) / 2.53)]
phase = lambda t: np.interp(along(t), A_, _ph)
# On Lincoln the camera keeps to one side so the team shows, and crosses behind the sleigh only once, from above.
# At the top of the hill (e - 20) it stays close behind the sleigh, clear of the spruces on the right, and swings out only after the landing.
# camera, relative to the sleigh's smoothed heading: back, side (+ right), height above the sleigh, look-ahead, look height, lens; one row per moment
def K():
    tl = TLIFT + 2.2; e = ARR; d = TDOWN; Y = lambda y: float(T_[np.argmin(np.abs(P[:, 1] - y) + 9 * np.abs(P[:, 0]) + 99 * (P[:, 1] < 420))])
    return np.array([(0, 9.5, 2, 3, 6, 1.4, 27), (HOLD + 7, 10, 2.2, 2.6, 6, 1.4, 27), (HOLD + 14, 12, 4, 3, 7, .8, 26), (HOLD + 24, 13, 5.5, 4.4, 8, -.4, 25), (d - 16, 12, 4.0, 4.2, 9, -.2, 25), (d - 5, 10, 2.2, 3.0, 8, .8, 27), (d + 3, 8.6, 2.6, 3.0, 6, 1.3, 28), (Y(497), 8.0, 3.0, 2.7, 6, 1.4, 28), (Y(571), 9.0, 2.2, 3.7, 7, 1.4, 28), (Y(655), 8.4, -2.4, 3.5, 6, 1.4, 28), (tl - 9, 8.6, -3.0, 2.9, 7, 1.6, 28), (tl + 1.5, 9.5, -3.6, 1.9, 8, 2.2, 26), (tl + 7, 11, -4.0, 2.2, 7, 1.6, 26), (tl + 15, 12, -4.5, 3.6, 6, .4, 27), (tl + 24, 12, -3.0, 4.2, 8, .4, 28), (tl + 34, 11, 2.5, 3.0, 8, 1.4, 28), (e - 20, 9.5, .6, 4.0, 10, .6, 28), (e - 11, 9, 4, 3.4, 2.2, .7, 27), (e - 3, 9, 13, 5, 3, 1., 26), (e + 5, 8, 15, 6, 3, 1., 26)], float)
KEY = K(); _k = PchipInterpolator(KEY[:, 0], KEY[:, 1:])
_m = P[-1] + 4.5 * way(ARR); _r = math.radians(REST_AT)
REST = (_m - 19 * np.array([math.cos(_r), math.sin(_r), 0]) + np.array([0, 0, 7.]), (math.radians(REST_LOOK), math.radians(-8.6)), 26.)      # the resting camera: place, direction, lens; low enough for the hooves of the near leader to stay in the picture
OPEN = (np.array([-346.5, 498.5, float(ZA(499)) + 2.3]), (math.radians(145.), math.radians(3.)), 26.)      # the standing camera of the opening
def camera(t):
    b, sd, h, la, lh, lens = _k(min(t, KEY[-1, 0])); f = lambda q: at(np.clip(q, 0, T_[-1]))[0]; c = sm(f, t, .5); v = sm(way, t, 2.2); v[2] *= .45; v /= np.linalg.norm(v); r = np.array([v[1], -v[0], 0]); r /= np.linalg.norm(r)
    p = c - v * b + r * sd + np.array([0, 0, h]); g = float(Z(p[1])) if abs(p[0]) < 14 and p[1] < 960 else float(near(p[1], p[0])[0]); p[2] = max(p[2], g + 1.3); hand = np.array([math.sin(t * .9) + .5 * math.sin(t * 2.3 + 1), 0, math.sin(t * 1.3 + 2)]) * .03; return rest(p, c + v * la + np.array([0, 0, lh]), lens, hand, t)
def rest(p, g, lens, hand, t):
    """Eases between the moving camera and the two standing ones: at the start and on the ridge at the end."""
    s5 = lambda k: (lambda k: k ** 3 * (10 - 15 * k + 6 * k * k))(float(np.clip(k, 0, 1))); k, b = max(((1 - s5((t - HOLD - 8) / 12), OPEN), (s5((t - ARR + 13) / 22), REST)), key=lambda e: e[0])
    d = g - p; d /= np.linalg.norm(d); a = math.atan2(d[1], d[0]); a += ((b[1][0] - a + math.pi) % (2 * math.pi) - math.pi) * k; dip = s5((t - ARR + 5.5) / 6.5) * (1 - s5((t - ARR - 1.5) / 7.5)); el = math.asin(d[2]) * (1 - k) + b[1][1] * k - math.radians(2.6) * dip; q = (p + hand * (1 - k)) * (1 - k) + b[0] * k
    return q, q + 12 * np.array([math.cos(el) * math.cos(a), math.cos(el) * math.sin(a), math.sin(el)]), float(lens * (1 - k) + b[2] * k - 2.5 * dip)      # dip: lower and wider while the team passes below the camera, or the hooves of the front pair leave the picture
if __name__ == '__main__':
    print('duration', round(DUR, 1), 's', FRAMES, 'frames; lift-off at', round(TLIFT, 1), 'down on Lincoln', round(TDOWN, 1)); ts = np.arange(0, DUR, .25); S = [sleigh(t) for t in ts]; pos = np.array([s[0] for s in S]); cam = [camera(t) for t in ts]; cp = np.array([c[0] for c in cam]); ct = np.array([c[1] for c in cam])
    gr = near(pos[:, 1], pos[:, 0]); cg = near(cp[:, 1], cp[:, 0]); off_ = np.array([off(t) > 45 and A_[-1] - at(t)[1] > 60 for t in ts]); print('min sleigh clearance in flight', round(float((pos[:, 2] - gr)[off_].min()), 1), 'camera', round(float((cp[:, 2] - cg)[off_].min()), 1)); print('max pitch', round(max(abs(math.degrees(s[2])) for s in S), 1), 'max roll', round(max(abs(math.degrees(s[3])) for s in S), 1), 'max yaw rate deg/s', round(float(np.abs(np.degrees(np.diff(np.unwrap([s[1] for s in S])))).max() / .25), 1))
    d = ct - cp; d /= np.linalg.norm(d, axis=1)[:, None]; print('camera turn deg/s max', round(float(np.degrees(np.arccos(np.clip((d[1:] * d[:-1]).sum(1), -1, 1))).max() / .25), 1), 'camera speed max', round(float(np.linalg.norm(np.diff(cp, axis=0), axis=1).max() / .25), 1))
    for t in range(0, int(DUR), 8): p, y, pi, ro, ph, air = sleigh(t); c = camera(t); print(f't{t:4d} s{p[1]:6.0f} d{p[0]:6.1f} z{p[2]:6.1f} clr{p[2]-near(p[1],p[0])[0]:6.1f} yaw{math.degrees(y):6.0f} pitch{math.degrees(pi):5.1f} roll{math.degrees(ro):6.1f} | cam {np.round(c[0],1)} air {air:.1f}')
