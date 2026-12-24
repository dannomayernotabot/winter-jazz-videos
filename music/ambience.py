"""Winter air for under the music, wholly synthesised from noise and decaying sines.

  python music/ambience.py <outdir> [wind minutes]

wind.flac   a barely audible hush of soft wind that loops end to start (default 10 minutes), about 27 LU under the music
ride.flac   distant sleigh bells and hooves on snow for the ride only, frame-locked to blender/journey.py: hooves fall where the drawn legs land
            (phase), quieten with gait, fall silent in the air and stop with the sleigh. It starts at film time 0 and ends in silence.

Both are at their finished level: add them to the music without gain, for example
  ffmpeg -i set.flac -stream_loop -1 -i wind.flac -i ride.flac -filter_complex "amix=inputs=3:duration=first:normalize=0" out.flac"""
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

def ride(seed=5):
    """hooves and bells of eight reindeer at film time, from journey.phase / gait / sleigh"""
    import journey as J
    g = np.random.default_rng(seed); end = J.ARR + 6; N = int(end * SR); ts = np.arange(0, end, 1 / 48); ph = J.phase(ts); T = np.minimum(ts, J.ARR); go = np.array([J.gait(t) for t in ts]); air = np.array([J.sleigh(t)[5] for t in T]); speed = np.array([J.speed(t) for t in ts]); at = lambda y, t: float(np.interp(t, ts, y))
    moving = np.r_[True, np.diff(ph) > 1e-9]; tp, pp = ts[moving], ph[moving]; team = [(i, s, (i * .19 + (.07 if s > 0 else 0)) % 1) for i in range(4) for s in (-1, 1)]; x = np.zeros((N, 2), 'f4'); log = []
    def put(t, y, gain, pan):
        i = int(t * SR); m = min(len(y), N - i)
        if m > 0: x[i:i + m, 0] += gain * math.cos((pan + 1) * math.pi / 4) * y[:m]; x[i:i + m, 1] += gain * math.sin((pan + 1) * math.pi / 4) * y[:m]
    k = int(.16 * SR); u = np.arange(k) / SR; hoof = []                    # packed snow: a dull thud and a short soft crunch
    for _ in range(24): c = flt(flt(g.standard_normal((k, 1)).astype('f4'), 350, 'high', 1), 1700 * g.uniform(.8, 1.2), 'low')[:, 0]; grain = np.repeat(g.random(k // 240 + 1), 240)[:k] ** 2; f = g.uniform(70, 95); hoof.append((.5 * np.sin(2 * np.pi * f * u) * np.exp(-u / .022) + c * (.3 + grain) * np.exp(-u / .035) * np.minimum(1, u / .004) * .9).astype('f4'))
    k = int(.55 * SR); u = np.arange(k) / SR; bell = []                    # small brass bells: inharmonic partials, quick decay, no sharp strike
    for _ in range(28):
        f = g.uniform(1900, 3300); y = sum(a * np.sin(2 * np.pi * f * r * u + g.uniform(0, 6)) * np.exp(-u / d) for r, a, d in ((1, 1, .13), (1.51, .5, .09), (2.27, .22, .05))); bell.append((y * np.minimum(1, u / .003)).astype('f4'))
    for i, s, off in team:
        q = np.arange(math.ceil((pp[0] + off - .25) * 2), math.floor((pp[-1] + off - .25) * 2) + 1) / 2 + .25 - off          # a diagonal pair lands when phase + offset is .25 or .75
        for t in np.interp(q, pp, tp):
            gt, up = at(go, t), at(air, t); far = 1 / (1 + .8 * i)          # the pair next to the sleigh is nearest and carries the trot
            if up < .98 and gt > .05: put(t + g.normal(0, .006), hoof[g.integers(24)], .5 * far * (1 - up) * gt * g.uniform(.6, 1.1), s * .22); log.append(t)
            if gt > .05:
                for _ in range(g.integers(1, 4)): put(t + .03 + abs(g.normal(0, .045)), bell[g.integers(28)], .055 * far * (.35 + .65 * gt) * (1 - .35 * up) * g.uniform(.25, 1.), s * .3 + g.uniform(-.15, .15))
    r = flt(g.standard_normal((N, 2)).astype('f4'), 900, 'high', 1); r = flt(r, 2600, 'low'); r *= (np.interp(np.arange(N) / SR, ts, np.clip(speed / 6, 0, 1) * (1 - air) * go) * .010).astype('f4')[:, None]; x += r          # runners hiss on the snow
    ir = room(); far = np.stack([oaconvolve(x[:, c], ir[:, c])[:N] for c in (0, 1)], 1).astype('f4'); x = flt(.55 * x + .8 * far, 3600, 'low', 1); x = flt(x, 60, 'high'); fade = np.interp(np.arange(N) / SR, (0, 3, end - 2, end), (.0, 1, 1, 0)).astype('f4'); x *= fade[:, None]
    p = loudness(x); return x * 10 ** ((RIDE - p) / 20), sorted(log), J
def write(path, x): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'flac', '-sample_fmt', 's32', '-bits_per_raw_sample', '24', path], input=x.astype('f4').tobytes(), check=True)
if __name__ == '__main__':
    if len(sys.argv) < 2: print(__doc__); sys.exit(2)
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); w = wind(float(sys.argv[2]) * 60 if len(sys.argv) > 2 else 600); write(os.path.join(out, 'wind.flac'), w); print('wind', len(w) / SR, 's, seam step', float(np.abs(w[0] - w[-1]).max()), 'typical step', float(np.abs(np.diff(w[:SR * 5], axis=0)).mean())); del w
    x, log, J = ride(); write(os.path.join(out, 'ride.flac'), x); print('ride', round(len(x) / SR, 2), 's; arrival', round(J.ARR, 2), 'last hoof', round(log[-1], 2), 'hoof pairs', len(log), 'peak dBFS', round(20 * math.log10(float(np.abs(x).max())), 1))
