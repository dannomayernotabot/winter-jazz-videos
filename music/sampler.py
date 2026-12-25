"""The instruments: plays notes (start, length, key, velocity) on the sample bank made by get_sounds.py. NumPy and SciPy only; compose.py mixes the result.

  piano     Salamander Grand, five soft to middling recordings of every third key: a soft note is a softly struck string, not a loud one turned down
  felt      an upright piano played softly, its top taken off as a strip of felt would
  guitar    an electric guitar without amplifier noise, with the pick and the string of an acoustic one under it, as a hollow body sounds with a microphone in front
  acoustic  a steel-string guitar, every key recorded
  vibes     computed, not sampled: the free sample sets hold 0.1 to 0.4 s of each bar and then a loop. A bar rings with three clean tones (1 : 4 : 10), which is what is added up here
  bass      an upright bass; clarinet, horn, strings: orchestral recordings, long enough to need no loop; celesta; kit: brushes, foot hi-hat, soft bass drum, ride

Every note is brought to the same loudness for the same velocity (measured when the bank is made), so no key sticks out."""
import json, math, os
from collections import OrderedDict
from fractions import Fraction
import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, lfilter, resample_poly, sosfilt
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.environ.get('JAZZ_SOUNDS') or os.path.join(HERE, '..', 'build', 'assets', 'sounds'); SR = 48000
REF = -26.                        # loudness (momentary, LUFS) of a single note at velocity 55
SLOPE = dict(piano=.30, felt=.28, guitar=.30, acoustic=.30, vibes=.28, bass=.26, celesta=.28, clarinet=.22, horn=.22, strings=.2, kit=.34)          # dB per step of velocity
DAMP = dict(piano=.075, felt=.09, guitar=.05, acoustic=.06, vibes=.16, bass=.05, celesta=.3)          # seconds for a stopped note to fall by 8.7 dB
TOP = dict(felt=5000, guitar=5200, acoustic=6500, clarinet=5000, strings=4200, celesta=9000)          # where the top begins to go at velocity 55 (Hz), an octave higher every 28 steps
EASE = dict(piano=3.5, felt=3., guitar=2., acoustic=3., bass=4.5)          # how far (dB) the first moment of a note may stand above its body; only below 2 kHz, so the hammer, the pick and the fingertip stay crisp while the bump under them goes
LAYER = ((28, 3), (37, 5), (46, 6), (58, 8), (999, 10))
ROT = (math.tan(math.pi * 300 / SR) - 1) / (math.tan(math.pi * 300 / SR) + 1)
_bank = _lru = None
def bank():
    global _bank, _lru
    if _bank is None:
        f = os.path.join(ROOT, 'bank', 'index.json'); assert os.path.exists(f), f'no sounds in {ROOT}: run python music/get_sounds.py first'
        I = json.load(open(f)); _bank = {n: (np.memmap(os.path.join(ROOT, 'bank', n + '.pcm'), '<i2', 'r').reshape(-1, 2), S['zones']) for n, S in I['sets'].items()}; _lru = OrderedDict()
    return _bank
def fingerprint():
    """what the sound depends on besides compose.py"""
    I = json.load(open(os.path.join(ROOT, 'bank', 'index.json'))); return open(os.path.abspath(__file__)).read() + repr([(n, S['sha256']) for n, S in sorted(I['sets'].items())])
def keep(k, f, size=60):
    if k in _lru: _lru.move_to_end(k); return _lru[k]
    x = _lru[k] = f()
    while len(_lru) > size or sum(v.nbytes for v in _lru.values()) > 150e6 and len(_lru) > 1: _lru.popitem(False)
    return x
def ease(x, db):
    m = sosfilt(butter(1, 2000, fs=SR, output='sos').astype('f4'), x, axis=0).astype('f4'); e = np.sqrt(np.maximum(1e-14, uniform_filter1d((m[:SR // 2].astype('f8') ** 2).mean(1), 480))); body = np.sqrt((e[int(.12 * SR):int(.35 * SR)] ** 2).mean()); g = np.minimum(1, (body * 10 ** (db / 20) / e) ** .9); g[-2400:] = 1 + (g[-2400:] - 1) * np.linspace(1, 0, 2400)
    y = x.copy(); n = len(g); y[:n] += m[:n] * (uniform_filter1d(g, 240, mode='nearest') - 1).astype('f4')[:, None]
    h = x[:n] - m[:n]; e = np.sqrt(np.maximum(1e-14, uniform_filter1d((h.astype('f8') ** 2).mean(1), 96))); g = np.minimum(1, (body * .8 / e) ** .7); y[:n] += h * (uniform_filter1d(g, 144, mode='nearest') - 1).astype('f4')[:, None]; return y          # and no pick louder than the string
def note(name, zi, key, v=None):
    """one recorded note moved to [key], its top opened or closed by the touch"""
    D, Z = bank()[name]; z = Z[zi]; step = None if v is None or name not in TOP else int(round((v - 55) / 7)); shift = key - z['key'] - z['cents'] / 100
    def f():
        x = np.asarray(D[z['at']:z['at'] + z['n']], 'f4') * np.float32(z['scale'])
        if abs(shift) > .004: q = Fraction(2 ** (-shift / 12)).limit_denominator(180); x = resample_poly(x, q.numerator, q.denominator, axis=0).astype('f4')
        if name == 'guitar':                  # a pickup gives a train of spikes; a loudspeaker turns their phases apart. Same tone, peaks 3 dB lower
            for _ in range(4): x = lfilter([ROT, 1], [1, ROT], x, axis=0).astype('f4')
        if name in EASE and len(x) > SR // 2: x = ease(x, EASE[name])
        if step is not None: x = sosfilt(butter(1, min(20000, TOP[name] * 2 ** (step * 7 / 28)), fs=SR, output='sos').astype('f4'), x, axis=0).astype('f4')
        return x
    return keep((name, zi, round(key, 3), step), f)
def nearest(name, key, layer=None):
    Z = bank()[name][1]; return min((i for i, z in enumerate(Z) if layer is None or z['layer'] == layer), key=lambda i: abs(Z[i]['key'] - key + .1))
def gain(name, z, key, v): return 10 ** ((REF + SLOPE[name] * (v - 55) - .10 * max(0, key - 74) - z['lufs']) / 20)
def bar(key, v):
    """a vibraphone bar under a soft yarn mallet: fundamental, double octave, and a little of the third tone, each dying at its own pace"""
    step = int(round((v - 55) / 7))
    def f():
        g = np.random.default_rng(key * 100 + step); T = 9 * 2 ** (-(key - 53) / 17); n = int(min(8, T * .9) * SR); t = np.arange(n, dtype='f4') / SR; f0 = 440 * 2 ** ((key - 69) / 12); hard = 2 ** (step * 7 / 26); x = np.zeros(n, 'f4')
        for r, a, d in ((1, 1, 1.), (1.0007, .06, .8), (3.99, .34, .20), (9.85, .16, .055)):
            q = f0 * r
            if q < 15000: x += np.float32(a / (1 + (q / (2300 * hard)) ** 2 if r > 2 else a)) * np.sin(np.float32(2 * np.pi * q) * t + np.float32(g.uniform(0, 6.28) if r > 1 else 0)) * np.exp(-6.91 / (T * d) * t)
        m = int(.06 * SR); k = sosfilt(butter(2, (260, 1900 * hard), 'band', fs=SR, output='sos'), g.standard_normal(m)) * np.exp(-np.arange(m) / (.007 * SR)); x[:m] += (.09 * k / np.abs(k).max()).astype('f4'); a = int(.0022 * SR); x[:a] *= .5 - .5 * np.cos(np.linspace(0, np.pi, a, dtype='f4')); x[-4800:] *= np.linspace(1, 0, 4800, dtype='f4')
        from compose import loudness
        y = np.stack([x, x], 1); L = 10 * math.log10(loudness(y[:SR], True).max()) - .691; p = .22 * (key - 72) / 14; return (y * 10 ** ((REF - L) / 20) * np.array([1 - p, 1 + p], 'f4')).astype('f4')
    bank(); return keep(('bar', key, step), f)
def put(out, x, t):
    i = int(t * SR)
    if i < len(out): n = min(len(x), len(out) - i); out[i:i + n] += x[:n]
def struck(name, ev, N, seed):
    """instruments that are struck or plucked: a note rings until it is stopped, or until its string is needed again"""
    g = np.random.default_rng(seed); out = np.zeros((N, 2), 'f4'); by = {}
    for e in sorted(ev): by.setdefault(e[2], []).append(e)
    Z = bank()[name][1] if name != 'vibes' else None; rel = bank()['release'][1] if name == 'piano' else ()
    for key, L in by.items():                  # one key after another, so that few notes are held in memory
        for i, (t, d, _, v) in enumerate(L):
            again = i + 1 < len(L) and L[i + 1][0] < t + d + .05; stop = L[i + 1][0] - .004 if again else t + d; tau = .012 if again else DAMP[name] * (1 + .5 * max(0, 52 - key) / 24)
            if name == 'vibes': x = bar(key, v); a = 10 ** (SLOPE[name] * (v - 55) / 20); w = np.array([a, a], 'f4')
            else:
                lay = next(l for c, l in LAYER if v + g.uniform(-2, 2) < c) if name == 'piano' else None; zi = nearest(name, key, lay); z = Z[zi]; x = note(name, zi, key, v); a = gain(name, z, key, v); w = np.array([a, a], 'f4')
                if name in ('piano', 'felt'): want = -2.6 * (key - 62) / 24; off = np.clip(z['lr'] - want, -9, 9) * .75; q = 10 ** (z['lr'] / 10); b = np.array([10 ** (-off / 40), 10 ** (off / 40)], 'f4'); w = w * b / np.sqrt((q * b[0] ** 2 + b[1] ** 2) / (q + 1))          # each key was recorded with its own balance: a gentle spread from left to right instead
            n = min(len(x), int((stop - t) * SR + tau * 7 * SR)); y = x[:n] * w; b = int(max(.03, stop - t) * SR)
            if b < n and not (name == 'piano' and key > 89): y[b:] *= np.exp(-np.arange(n - b, dtype='f4') / (tau * SR))[:, None]; m = min(240, n - b); y[n - m:] *= np.linspace(1, 0, m, dtype='f4')[:, None]
            put(out, y, t)
            if rel and not again and key < 90 and d > .15: j = min(range(len(rel)), key=lambda j: abs(rel[j]['key'] - key)); put(out, note('release', j, rel[j]['key']) * np.float32(gain('piano', rel[j], 60, .5 * v + 15) * .055), stop)          # the damper coming down, 25 dB under the note
    return out
def stretch(x, need):
    """a longer held note: the middle again, joined over a third of a second"""
    c = int(.33 * SR); a = min(int(.6 * SR), len(x) // 4); s = np.sin(np.linspace(0, np.pi / 2, c, dtype='f4'))[:, None]; x = x[:max(len(x) - 2400, a + 2 * c)]
    while len(x) < need and len(x) > a + 2 * c: x = np.concatenate([x[:-c], x[-c:] * s[::-1] + x[a:a + c] * s, x[a + c:]])
    return x
def held(name, ev, N, seed, attack, release, start):
    """wind and strings: a phrase in one breath, each note growing a little and coming back"""
    out = np.zeros((N, 2), 'f4'); ev = sorted(ev); poly = name == 'strings'
    for i, (t, d, key, v) in enumerate(ev):
        tied = not poly and i and ev[i - 1][0] + ev[i - 1][1] > t - .05; on = not poly and i + 1 < len(ev) and t + d > ev[i + 1][0] - .05; end = ev[i + 1][0] + .02 if on else t + d; at, rl = (.05 if tied else attack), (.05 if on else release)
        zi = nearest(name, key, int(key >= 60) if poly else None); z = bank()[name][1][zi]; off = int((.38 if tied else start) * SR); n = max(int(.12 * SR), int((end - t + rl) * SR)); x = stretch(note(name, zi, key, v), off + n)[off:off + n].copy(); n = len(x)
        T = np.arange(n, dtype='f4') / SR; w = np.minimum(1, T / at); w = np.sin(w * np.pi / 2) ** 2; e = np.clip((n / SR - T) / rl, 0, 1); w *= np.sin(e * np.pi / 2) ** 2; u = np.clip(T / max(.1, end - t), 0, 1)
        if d > .7: w *= 10 ** ((-3.0 * (1 - np.sin(np.pi * np.clip(u * .85 + .12, 0, 1)))) / 20)
        put(out, x * (w * np.float32(gain(name, z, key, v)))[:, None], t)
    return out
def kit(ev, N, seed):
    g = np.random.default_rng(seed); out = np.zeros((N, 2), 'f4'); pan = {36: 0, 38: -.12, 39: -.12, 44: .35, 51: -.4, 59: -.4}
    for t, d, key, v in sorted(ev): zi = nearest('kit', key); z = bank()['kit'][1][zi]; x = note('kit', zi, key + g.choice([-.5, -.25, 0, .2, .45])); p = pan.get(key, 0); put(out, x * np.float32(gain('kit', z, 60, v) * 10 ** ((g.normal(0, .5) - 6 * (key == 44)) / 20)) * np.array([1 - max(0, p), 1 + min(0, p)], 'f4'), t)
    return out
def play(name, ev, N, seed=0):
    if name == 'drums': return kit(ev, N, seed)
    if name in ('clarinet', 'horn'): return held(name, ev, N, seed, .055, .13, .1)
    if name == 'strings': return held(name, ev, N, seed, .55, .8, .25)
    x = struck(name, ev, N, seed)
    if name == 'guitar': y = struck('acoustic', ev, N, seed + 1); x += .42 * sosfilt(butter(2, 1100, 'high', fs=SR, output='sos').astype('f4'), y, axis=0).astype('f4')
    if name == 'vibes':                      # the motor: off in some tunes, slow in others
        g = np.random.default_rng(seed); depth = g.choice([0, .10, .16]); w = 2 * np.pi * g.uniform(2.4, 3.6); t = np.arange(N, dtype='f4') / SR; m = np.sin(np.float32(w) * t) * np.float32(depth / 2); x *= np.stack([1 - depth / 2 + m, 1 - depth / 2 + m * .8], 1)
    return x
def swish(seg, N, seed):
    """brushes circling on a snare head: single wires (sparse clicks), coloured like the recorded stroke, swelling on every beat, never the same twice"""
    from scipy.signal import oaconvolve
    from scipy.ndimage import gaussian_filter1d
    D, Z = bank()['kit']; z = Z[nearest('kit', 40)]; r = np.asarray(D[z['at']:z['at'] + z['n']], 'f4').mean(1); n = 2048; P = np.mean([np.abs(np.fft.rfft(r[i:i + n] * np.hanning(n))) ** 2 for i in range(0, len(r) - n, n // 2)], 0); H = np.sqrt(np.exp(gaussian_filter1d(np.log(P + 1e-12), 9))); f = np.fft.rfftfreq(n, 1 / SR); H *= (f / 500) ** 2 / (1 + (f / 500) ** 2); H /= np.sqrt((H ** 2).mean()); h = np.roll(np.fft.irfft(H), n // 2) * np.hanning(n)
    g = np.random.default_rng(seed); e = np.zeros(N // 48 + 2, 'f4'); out = np.empty((N, 2), 'f4')
    for a, b, v in seg: i, j = int(a * 1000), min(int(b * 1000), len(e)); u = np.arange(max(0, j - i)) / max(1, j - i); e[i:j] = v * (.24 + .76 * np.sin(np.pi * np.clip(u * .92 + .08, 0, 1)) ** 1.5 * (1 - .35 * u))
    e = np.interp(np.arange(N) / 48, np.arange(len(e)), uniform_filter1d(uniform_filter1d(e, 60), 60)).astype('f4'); a, b = (oaconvolve(g.standard_normal(N, 'f4') * (g.random(N, 'f4') < .06), h, 'same').astype('f4') for _ in (0, 1)); p = .3 * np.sin(np.arange(N, dtype='f4') / SR * 2 * np.pi * .71)
    a *= e * 4; b *= e * 4; out[:, 0] = a * (1 + p) * .8 + b * .35; out[:, 1] = a * (1 - p) * .8 - b * .35; return out
