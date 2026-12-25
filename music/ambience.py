"""Winter air for under the music, wholly synthesised from noise and decaying sines.

  python music/ambience.py <outdir> [wind minutes]

wind.flac   a barely audible hush of soft wind that loops end to start (default 10 minutes), about 27 LU under the music
ride.flac   distant sleigh bells, hooves and runners on snow for the ride only, frame-locked to blender/journey.py: nothing sounds while the sleigh
            stands at the start; hooves fall where the drawn legs land (phase), quieten with gait, are heard only while the runners touch the snow,
            and stop with the sleigh. In the air the bells go on, softer, with a little rushing air. Each landing is a soft cushion of snow. Loudness
            and side follow the camera. It starts at film time 0 and ends in silence.

Both are at their finished level: music/soundtrack.py adds them to the music, one ride an hour."""
import math, os, subprocess, sys
import numpy as np
from scipy.signal import oaconvolve
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'blender')]
from compose import SR, flt, loudness, room
WIND, RIDE = -45.0, -38.0        # integrated loudness, LUFS

def loopnoise(n, g, lo, hi, order):
    """noise between lo and hi Hz, periodic over n samples: the filters are already running on the end of the loop when it begins"""
    x = g.standard_normal(n + 5 * SR, 'f4'); x[:5 * SR] = x[-5 * SR:]; x = flt(flt(x, lo, 'high'), hi, 'low', order)[5 * SR:]; x /= np.sqrt(np.mean(x[::7] ** 2)); return x
def drift(n, g, period, lo, hi):
    """a slow random curve between lo and hi, periodic over n samples"""
    k = max(4, int(round(n / SR / period))); a = g.random(k); from scipy.interpolate import CubicSpline; t = np.arange(n // 480 + 1) * 480 / n * k; y = CubicSpline(np.arange(k + 1), np.r_[a, a[:1]], bc_type='periodic')(t % k); y = (lo + (hi - lo) * np.clip(y, 0, 1)).astype('f4'); r = np.linspace(0, 1, 480, endpoint=False, dtype='f4'); return (y[:-1, None] + (y[1:] - y[:-1])[:, None] * r).ravel()[:n]
def wind(seconds, seed=8):
    """three layers that swell separately: air far off, snow-soft mid, a faint breath in the trees; each side has its own noise"""
    g = np.random.default_rng(seed); n = int(seconds * 100) * 480; out = np.zeros((n, 2), 'f4')
    for lo, hi, s, period, a, b, lev in ((70, 220, 2, 19, .55, 1., 1.), (160, 520, 2, 13, .25, 1., .5), (500, 1500, 2, 29, .05, 1., .16)):
        env = drift(n, g, period, a, b); c = loopnoise(n, g, lo, hi, s)
        for ch in (0, 1): out[:, ch] += lev * env * (.6 * c + .8 * loopnoise(n, g, lo, hi, s))
        del c, env
    out *= 10 ** ((WIND - loudness(out)) / 20); return out

def clearance(t):
    """metres between the runners and the snow, near the three stretches on the ground (9 when far from them)"""
    import journey as J
    p, l = J.at(t); e = J.A_[-1] - l
    if e < 45: return max(0., float(p[2] - np.interp(e, *J.RIDGE)))
    return max(0., float(p[2]) - J.height(p[0], p[1])) if J.off(t) < 25 else 9.
def ground():
    """on the snow 0..1 at 96 moments a second, and the times of the landings and lift-offs, from the drawn height of the sleigh"""
    import journey as J
    ts = np.arange(0, J.ARR + 6, 1 / 96); h = np.array([clearance(min(t, J.ARR)) for t in ts]); on = np.clip(1 - h / .03, 0, 1); fly = False; down, up = [], []
    for t, y in zip(ts, h):
        if y > .05 and not fly: fly = True; up.append(float(t))
        if y < .005 and fly: fly = False; down.append(float(t))
    return ts, on, down, up
def ride(seed=5):
    """hooves, bells and runners at film time, from journey.phase / gait / speed, the height over the snow and the place of the camera"""
    import journey as J
    g = np.random.default_rng(seed); ts, on, down, up = ground(); end = J.ARR + 6; N = int(end * SR); ph = J.phase(ts); go = np.array([J.gait(t) for t in ts]); speed = np.array([J.speed(t) for t in ts]); at = lambda y, t: float(np.interp(t, ts, y)); x, send = np.zeros((N, 2), 'f4'), np.zeros((N, 2), 'f4'); hoofs, bells = [], []
    tc = np.arange(0, end + .25, .25); near, side = [], []             # nearer is louder, and the team is heard where it is seen
    for t in tc:
        p, yaw = J.sleigh(min(t, J.ARR))[:2]; c, l, _ = J.camera(t); d = p + 5 * np.array([-math.sin(yaw), math.cos(yaw), 0]) - c; v = l - c; r = np.array([v[1], -v[0]]) / math.hypot(v[0], v[1]); near.append((12 / max(8., float(np.linalg.norm(d)))) ** .6); side.append(float(np.clip(.9 * (d[:2] @ r) / np.linalg.norm(d), -.55, .55)))
    lev = lambda t: float(np.interp(t, tc, near)); mid = lambda t: float(np.interp(t, tc, side))
    moving = np.r_[True, np.diff(ph) > 1e-9]; tp, pp = ts[moving], ph[moving]; team = [(i, s, (i * .19 + (.07 if s > 0 else 0)) % 1) for i in range(4) for s in (-1, 1)]
    def put(t, y, gain, pan, wet=.8):          # wet: how much of it hangs in the air; snow swallows the hooves
        i = int(t * SR); m = min(len(y), N - i); pan = min(.95, max(-.95, pan + mid(t))); gain *= lev(t)
        for c, f in ((0, math.cos), (1, math.sin)):
            if m > 0: v = gain * f((pan + 1) * math.pi / 4) * y[:m]; x[i:i + m, c] += v; send[i:i + m, c] += wet * v
    k = int(.16 * SR); u = np.arange(k) / SR; hoof = []                    # packed snow: a dull thud and a short soft crunch
    for _ in range(24): c = flt(flt(g.standard_normal((k, 1)).astype('f4'), 350, 'high', 1), 1700 * g.uniform(.8, 1.2), 'low')[:, 0]; grain = np.repeat(g.random(k // 240 + 1), 240)[:k] ** 2; f = g.uniform(70, 95); hoof.append((.5 * np.sin(2 * np.pi * f * u) * np.exp(-u / .022) + c * (.3 + grain) * np.exp(-u / .035) * np.minimum(1, u / .004) * .9).astype('f4') * np.minimum(1, (k - np.arange(k)) / 480).astype('f4'))
    k = int(.8 * SR); u = np.arange(k) / SR; bell = []                    # small brass bells: inharmonic partials, quick decay, no sharp strike
    for _ in range(28):
        f = g.uniform(1900, 3300); y = sum(a * np.sin(2 * np.pi * f * r * u + g.uniform(0, 6)) * np.exp(-u / d) for r, a, d in ((1, 1, .13), (1.51, .5, .09), (2.27, .22, .05))); bell.append((y * np.minimum(1, u / .003)).astype('f4'))
    for i, s, off in team:
        q = np.arange(math.ceil((pp[0] + off - .25) * 2), math.floor((pp[-1] + off - .25) * 2) + 1) / 2 + .25 - off          # a diagonal pair lands when phase + offset is .25 or .75
        for t in np.interp(q, pp, tp):
            gt, c = at(go, t), at(on, t); far = (1, .42, .24, .15)[i]          # the pair next to the sleigh is nearest and carries the trot; all eight alike would blur into a rustle
            if gt <= .05: continue
            if c > .05: h = t + g.normal(0, .006); put(h, hoof[g.integers(24)], .44 * far * c * gt * g.uniform(.6, 1.1), s * .22, .22); hoofs.append(h)
            for _ in range(g.integers(1, 4)): h = t + .03 + abs(g.normal(0, .045)); put(h, bell[g.integers(28)], .048 * far * (.35 + .65 * gt) * (.65 + .35 * c) * g.uniform(.25, 1.), s * .3 + g.uniform(-.15, .15)); bells.append(h)
    def shake(t, n, gain, spread):                       # the harness jumps: bells in a loose handful that dies away
        for w in np.sort(g.exponential(spread, n)): put(t + .02 + min(w, 4 * spread), bell[g.integers(28)], gain * math.exp(-w / spread / 2) * g.uniform(.4, 1.), g.uniform(-.35, .35)); bells.append(t + .02 + min(w, 4 * spread))
    k = int(1.6 * SR); u = np.arange(k) / SR
    for t in down:                                                         # the runners sink into fresh snow: a low cushion of air, then powder settling. Nothing is struck
        a = flt(flt(g.standard_normal((k, 1)).astype('f4'), 55, 'high'), 240, 'low')[:, 0] * 2.2; b = flt(flt(g.standard_normal((k, 1)).astype('f4'), 400, 'high', 1), 1300, 'low')[:, 0]; y = a * np.minimum(1, u / .07) ** 2 * np.exp(-u / .16) + .5 * b * np.minimum(1, u / .16) ** 2 * np.exp(-u / .30); put(t - .07, (y * np.minimum(1, (1.6 - u) / .3)).astype('f4'), .27, 0, .3); shake(t, 16, .05, .16)
    for t in up: shake(t, 9, .035, .3)
    shake(J.HOLD, 7, .035, .25)                                            # the team leans into the harness
    X = lambda y: np.interp(np.arange(N) / SR, ts, y).astype('f4')[:, None]; n1 = flt(flt(g.standard_normal((N, 2)).astype('f4'), 900, 'high', 1), 2600, 'low'); x += n1 * X(np.clip(speed / 6, 0, 1) * on * go * .006 * np.interp(ts, tc, near)); del n1          # runners hiss on the snow
    n1 = flt(flt(g.standard_normal((N, 2)).astype('f4'), 140, 'high'), 620, 'low'); from scipy.ndimage import gaussian_filter1d; x += n1 * X(gaussian_filter1d((np.clip(speed / 16, 0, 1) ** 1.5) * (1 - on), 96) * .010); del n1          # and the air goes by in flight
    ir = room(); far = np.stack([oaconvolve(send[:, c], ir[:, c])[:N] for c in (0, 1)], 1).astype('f4'); x = flt(.6 * x + far, 3600, 'low', 1); x = flt(x, 60, 'high'); fade = np.interp(np.arange(N) / SR, (0, 1, end - 2, end), (.0, 1, 1, 0)).astype('f4'); x *= fade[:, None]
    p = loudness(x); return x * 10 ** ((RIDE - p) / 20), dict(hoofs=sorted(hoofs), bells=sorted(bells), down=down, up=up), J
def write(path, x): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'flac', '-sample_fmt', 's32', '-bits_per_raw_sample', '24', path], input=x.astype('f4').tobytes(), check=True)
if __name__ == '__main__':
    if len(sys.argv) < 2: print(__doc__); sys.exit(2)
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); w = wind(float(sys.argv[2]) * 60 if len(sys.argv) > 2 else 600); write(os.path.join(out, 'wind.flac'), w); print('wind', len(w) / SR, 's, seam step', float(np.abs(w[0] - w[-1]).max()), 'typical step', float(np.abs(np.diff(w[:SR * 5], axis=0)).mean())); del w
    x, log, J = ride(); write(os.path.join(out, 'ride.flac'), x); print('ride', round(len(x) / SR, 2), 's; down', np.round(log['down'], 2), 'up', np.round(log['up'], 2), 'arrival', round(J.ARR, 2), 'last hoof', round(log['hoofs'][-1], 2), 'hoof pairs', len(log['hoofs']), 'bells', len(log['bells']), 'peak dBFS', round(20 * math.log10(float(np.abs(x).max())), 1))
