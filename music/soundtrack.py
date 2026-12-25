"""The finished soundtrack of the long video: the quiet jazz, a wind one hardly notices while Santa rests, and the sleigh during each ride.

  python music/soundtrack.py takes [outdir]            renders the tunes and the sleigh the programme needs (resumable; stop and start as you like)
  python music/soundtrack.py build [outdir] [hours=4]  soundtrack.flac + soundtrack.txt (timestamps for the description) + soundtrack.json (what lies where)
  python music/soundtrack.py check [outdir]            measures the finished file: loudness, peaks, every join, hooves and bells against blender/journey.py (resumable)

outdir is build/music unless given. The clip lengths come from scripts/assemble_video.py plan() and the ride from blender/journey.py, so after a change
of the route or the assembly run build again (check says so when the file is out of date). Every hour the ride and its dissolve begin in the pause between
two tunes: which tunes fall in an hour, and the pauses between them, are chosen so that this works out without cutting one. The tunes come round in a new
order each time and in another performance (compose.py's next take). Sound is streamed ten seconds at a time."""
import inspect, json, math, os, random, re, subprocess, sys, zlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'scripts'), os.path.join(HERE, '..', 'blender')]
import ambience, assemble_video as V
from compose import SR, credit, decode, ebu, encoder, engine, key, library, loudness, part, programme, stamp
PER = 185                                # length asked of each tune, as in 'compose.py set'
OPEN, TAIL, END = 3.0, 1.0, 17.0         # seconds: music starts this long after a ride begins; the last note has gone this long before one; and this long before the end of the film
GAP = (1.8, 3.6)                         # shortest and longest pause between tunes
WIND_RIDE = .5                           # the wind bed during the ride, against 1 while resting
FIRST = ['O Christmas Tree']; RIDES = ['Lamplight on Lincoln Avenue', 'Jingle Bells', 'Deck the Halls', 'Good King Wenceslas']; LAST = ['Goodnight, Howelsen Hill', 'Silent Night']          # what may open the film, open a later hour, and close

# ---------------------------------------------------------------- where things lie
def film(hours):
    """sample positions of the clips: start of every ride, end of the film, length of the dissolve and of the ride"""
    R, L, X, n, H = V.plan(hours); u = SR // V.FPS; assert SR % V.FPS == 0; return dict(start=[h * (R + n * L) * u for h in range(H)], total=H * (R + n * L) * u, fade=X * u, ride=R * u, clips=[R, L, X, n, H])
def route():
    import journey as J
    return [round(float(v), 4) for v in (J.HOLD, J.TDOWN, J.TLIFT, J.ARR, *J.LOOP)]
def takes(out, turns, say=False):
    L = programme(library()); eng = engine(); folder = os.path.join(out, 'parts'); tmp = os.path.join(folder, 'tmp'); os.makedirs(tmp, exist_ok=True); Q = []
    for k in range(turns):
        for T in L: f, i = part(T, PER, k, folder, tmp, eng); Q.append(dict(T=T, name=T['name'], turn=k, file=os.path.relpath(f, out), n=i['samples'])); say and print(k, T['name'], stamp(i['samples'] / SR), flush=True)
    return Q
def turns_for(F): return math.ceil(F['total'] / SR / (len(library()) * PER))
def windows(F):
    """the stretch of each hour that music may fill"""
    s = F['start'] + [F['total']]; return [(a + int(OPEN * SR), b - int((END if b == F['total'] else TAIL) * SR)) for a, b in zip(s, s[1:])]
def arrange(Q, F, seed=2026, steps=200000):
    """orders the takes pass by pass (simulated annealing) and returns one list of takes for every hour"""
    R = random.Random(seed); m = len(library()); W = [(b - a) / SR for a, b in windows(F)]; K = [key(q['T']) for q in Q]; own = ['original' in credit(q['T']).lower() for q in Q]; lead = [q['T']['lead'][q['turn'] % len(q['T']['lead'])] for q in Q]; bpm = [q['T']['bpm'] for q in Q]; beats = [q['T']['beats'] for q in Q]; dur = [q['n'] / SR for q in Q]; name = [q['name'] for q in Q]; N = len(Q)
    C = [[4 * (K[a][0] == K[b][0]) + .8 * (K[a][1] == K[b][1]) + 1.2 * max(0, 1 - abs(math.log2(bpm[a] / bpm[b])) / .3) + (beats[a] == beats[b]) + 1.6 * (lead[a] == lead[b]) + 1.2 * (own[a] == own[b]) + 1.5 * (bpm[a] < 80 and bpm[b] < 80) for b in range(N)] for a in range(N)]          # neighbours should differ, as in compose.programme
    def cut(o):
        hours, i, miss = [], 0, 0
        for w in W:
            h, t = [], 0.
            while i < N and t + dur[o[i]] + GAP[0] * len(h) <= w: t += dur[o[i]]; h.append(o[i]); i += 1
            miss += max(0, w - t - GAP[1] * (len(h) - 1)); hours.append(h)
        return hours, miss
    def cost(o):
        H, miss = cut(o); s = [i for h in H for i in h]; c = 3 * miss + 10 * (miss > 0) + sum(C[a][b] for a, b in zip(s, s[1:])) + 12 * (name[H[0][0]] not in FIRST) + 12 * (name[s[-1]] not in LAST); firsts = [name[h[0]] for h in H[1:]]; c += 12 * sum(f not in RIDES for f in firsts) + 12 * (len(firsts) - len(set(firsts))); seen, pairs = {}, set()
        for j, i in enumerate(s):
            if name[i] in seen: c += 1.5 * max(0, 18 - (j - seen[name[i]]))
            seen[name[i]] = j
            if j: p = frozenset((name[s[j - 1]], name[i])); c += 8 * (p in pairs); pairs.add(p)
        return c, miss
    o = list(range(N)); [o.__setitem__(slice(a, a + m), R.sample(o[a:a + m], m)) for a in range(0, N, m)]; c, _ = cost(o); best = (c, o[:])
    for step in range(steps):
        a = m * R.randrange(N // m); i, j = sorted(a + k for k in R.sample(range(m), 2)); p = o[:]
        if step % 2: p[i:j + 1] = p[i:j + 1][::-1]
        else: p[i], p[j] = p[j], p[i]
        d, _ = cost(p)
        if d < c or R.random() < math.exp((c - d) / (6 * (1 - step / steps) ** 2 + .02)): o, c = p, d
        if c < best[0]: best = (c, o[:])
    H, miss = cut(best[1]); assert miss == 0, f'{miss:.1f} s of an hour could not be filled: try another seed'; print('programme cost', round(best[0], 1)); return [[Q[i] for i in h] for h in H]
def lay(H, F, seed=7):
    """sample position of every tune: the pauses of an hour add up exactly"""
    R = random.Random(seed); T = []
    for h, (a, b) in zip(H, windows(F)):
        room = (b - a) - sum(q['n'] for q in h); g = np.array([R.uniform(1.9, 2.8) for _ in h[1:]]) * SR; lo, hi = GAP[0] * SR, GAP[1] * SR
        for _ in range(200): g = np.clip(g + (room - g.sum()) / len(g), lo, hi)
        g = np.floor(g).astype(int); g[-1] += room - g.sum(); assert (g > lo - 99).all() and (g < hi + 99).all(), g / SR; t = a
        for q, gap in zip(h, [*g, 0]): T.append(dict(at=int(t), n=q['n'], name=q['name'], turn=q['turn'], file=q['file'])); t += q['n'] + int(gap)
        assert t == b
    return T

# ---------------------------------------------------------------- sound
def music(T, total, out):
    """the tunes and the silences between them as pieces of any length"""
    z = np.zeros((SR * 10, 2), 'f4'); t = 0
    for q in [*T, dict(at=total, n=0, file=None)]:
        gap = q['at'] - t
        while gap: k = min(gap, len(z)); yield z[:k]; gap -= k
        got = 0
        for x in decode(os.path.join(out, q['file'])) if q['file'] else (): yield x; got += len(x)
        assert got == q['n'], (q, got); t = q['at'] + got
def even(pieces, size):
    """the same sound in pieces of exactly [size] samples"""
    hold, have = [], 0
    for x in pieces:
        while len(x):
            k = min(size - have, len(x)); hold.append(x[:k]); have += k; x = x[k:]
            if have == size: yield np.concatenate(hold); hold, have = [], 0
    if have: yield np.concatenate(hold)
def breeze(F, arr):
    """gain of the wind bed against time in seconds: follows the dissolve at each ride, comes back as the sleigh stops, dies away at the end"""
    s = lambda k: .5 - .5 * np.cos(np.pi * np.clip(k, 0, 1)); st = np.array(F['start']) / SR; X, end = F['fade'] / SR, F['total'] / SR
    def f(t): h = np.searchsorted(st, t, 'right') - 1; u = t - st[h]; return ((h > 0) * (1 - s(u / X)) + WIND_RIDE * s(u / X) + (1 - WIND_RIDE) * s((u - arr + 6) / 14)) * (1 - s((t - end + 13) / 12.5))
    return f
def air(out):
    """the sleigh of one ride, its moments, and the wind loop: made once for a route and kept in parts/"""
    c = f"{zlib.crc32((open(ambience.__file__).read() + repr(route())).encode()):08x}"; f = os.path.join(out, 'parts', f'air-{c}.npz')
    if not os.path.exists(f):
        ride, log, _ = ambience.ride(); w = ambience.wind(420); np.savez(f + '.tmp.npz', ride=ride, wind=w, log=json.dumps(log)); os.replace(f + '.tmp.npz', f)
    with np.load(f) as z: return z['ride'], json.loads(str(z['log'])), z['wind']
def build(out, hours=4.):
    import journey as J
    ride, log, w = air(out); F = film(hours); H = arrange(takes(out, turns_for(F)), F); T = lay(H, F); g = breeze(F, J.ARR); path = os.path.join(out, 'soundtrack.flac'); e = encoder(path + '.tmp'); i, top = 0, 0
    for x in even(music(T, F['total'], out), SR * 10):
        n = len(x); x = x.copy(); t = np.arange(0, n + 480, 480); gain = np.interp(np.arange(n), t, g((i + t) / SR)).astype('f4')[:, None]; k = i % len(w); x += np.concatenate([w[k:k + n], w[:max(0, k + n - len(w))]]) * gain
        for s in F['start']:
            a, b = max(i, s), min(i + n, s + len(ride))
            if a < b: x[a - i:b - i] += ride[a - s:b - s]
        top = max(top, float(np.abs(x).max())); e.stdin.write(x.tobytes()); i += n
    e.stdin.close(); assert e.wait() == 0 and i == F['total'] and top < .84, (i, top); os.replace(path + '.tmp', path)
    json.dump(dict(film=F, route=route(), hours=hours, wind=len(w), ride=len(ride), log=log, tunes=T), open(os.path.join(out, 'soundtrack.json'), 'w'), indent=1); describe(out, T, F); print('wrote', path, stamp(F['total'] / SR), 'sample peak', round(20 * math.log10(top), 2), 'dBFS')
def describe(out, T, F):
    """timestamps for the description: the first at zero, one for every tune, the rides named where they begin; and where the tunes come from"""
    lib = {t['name']: credit(t) for t in library()}; names = list(dict.fromkeys(q['name'] for q in T)); own = [n for n in names if 'original' in lib[n].lower()]; at = [0] + [q['at'] / SR for q in T[1:]]; rides = {min(range(len(T)), key=lambda i: abs(T[i]['at'] - s)) for s in F['start'][1:]}
    short = lambda n: re.sub(r' \(.*\)', '', n); brief = lambda s: re.split(r'; |, The | \(tune| Lyra', s)[0].strip()
    s = '\n'.join(f"{stamp(t)} {short(q['name'])}{' (the sleigh sets out again)' if i in rides else ''}" for i, (t, q) in enumerate(zip(at, T))) + '\n\nNew quiet jazz arrangements made for this film.\nOriginal tunes: ' + '; '.join(own) + '.\nPublic-domain melodies: ' + '; '.join(f'{short(n)} ({brief(lib[n])})' for n in names if n not in own) + '.\n'
    assert len(s) < 4900, len(s); open(os.path.join(out, 'soundtrack.txt'), 'w').write(s); print('description', len(s), 'characters')          # YouTube allows 5000

# ---------------------------------------------------------------- measuring the finished file
QUIET = 'start', 'tune starts', 'tune ends', 'ride begins', 'end'       # these joins lie in a pause and are judged in the finished mix; the others lie under a tune, which would hide a click, and are judged with the tune taken away
def cutout(path, a, n):
    """samples a to a + n of a finished file, ten seconds at a time"""
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{a / SR:.9f}', '-i', path, '-t', f'{n / SR + 1:.3f}', '-f', 'f32le', '-'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL); left = n
    while left > 0 and (d := p.stdout.read(SR * 8 * 10)): x = np.frombuffer(d, 'f4').reshape(-1, 2)[:left]; left -= len(x); yield x
    p.stdout.close(); p.kill(); p.wait(); assert left == 0, f'{left} samples are missing'
def joins(D):
    F, st = D['film'], D['film']['start']; return [(0, 'start')] + [(q['at'], 'tune starts') for q in D['tunes']] + [(q['at'] + q['n'], 'tune ends') for q in D['tunes']] + [(s + d, k) for s in st for d, k in ((0, 'ride begins'), (F['fade'], 'dissolve ends'), (D['ride'], 'ride sound ends'), (F['ride'], 'resting begins')) if s + d] + [(i, 'wind loop') for i in range(D['wind'], F['total'], D['wind'])] + [(F['total'], 'end')]
def measure(out, D, h):
    """everything about one hour of the finished file, sample by sample"""
    from scipy.signal import sosfilt
    path = os.path.join(out, 'soundtrack.flac'); F = D['film']; near = SR // 4; A = F['start'][h]; B = (F['start'] + [F['total']])[h + 1]; a0, b0 = max(0, A - near), min(F['total'], B + near); T = [dict(q, at=q['at'] - a0) for q in D['tunes'] if A <= q['at'] < B]; J = [(j, k) for j, k in joins(D) if A <= j < B or j == B == F['total']]; keep = [[] for _ in J]
    K = np.array([[1.53512485958697, -2.69169618940638, 1.19839281085285, 1, -1.69065929318241, .73248077421585], [1, -2, 1, 1, -1.99004745483398, .99007225036621]]); z = np.zeros((2, 2, 2)); tail = np.zeros((2, 2), 'f4'); ride = np.zeros((D['ride'], 2), 'f4'); rest, rough, P, i = 0., [], [], a0
    for y, m in zip(cutout(path, a0, b0 - a0), even(music(T, b0 - a0, out), SR * 10)):
        n = len(y); assert len(m) == n; r = y - m                          # what is left without the tunes: wind and sleigh
        for (j, kind), k in zip(J, keep):
            a, b = max(i, j - near), min(i + n, j + near)
            if a < b: k.append((y if kind in QUIET else r)[a - i:b - i].copy())
        a, b = max(i, A), min(i + n, A + len(ride))
        if a < b: ride[a - A:b - A] = r[a - i:b - i]
        q = np.concatenate([tail, r]); tail = r[-2:]; d2 = np.abs(q[2:] - 2 * q[1:-1] + q[:-2]).max(1)
        if a >= b: rest = max(rest, float(np.abs(r).max())); c = d2[:n // 480 * 480].reshape(-1, 480).max(1); len(c) and rough.append(float(c.max() / (np.median(c) + 1e-7)))
        v, z = sosfilt(K, y.astype('f8'), axis=0, zi=z); g = SR // 10; P.append((v[:n // g * g] ** 2).reshape(-1, g, 2).mean(1).sum(1)); i += n
    steps = []
    for (j, kind), y in zip(J, keep):
        y = np.concatenate(y); c = min(j, near); pad = np.zeros((1, 2), 'f4'); d = np.abs(np.diff(np.concatenate([pad] * (j == 0) + [y] + [pad] * (j == F['total'])), axis=0)).max(1); at = float(d[max(0, c - 4):c + 4].max()); steps.append((kind, j, at, at / (float(np.percentile(d, 99)) + 1e-9)))
    P = np.concatenate(P); g = np.convolve(P, np.ones(4) / 4, 'valid')
    def lufs(a, b): p = g[max(0, int((a - a0) / SR * 10)):int((b - a0) / SR * 10)]; p = p[p > 10 ** -6.93]; p = p[p > p.mean() / 10] if len(p) else np.array([1e-9]); return -.691 + 10 * math.log10(p.mean())
    pause = [-.691 + 10 * math.log10(P[int((a - a0 + SR * .2) / SR * 10):int((b - a0) / SR * 10)].mean() + 1e-12) for a, b in [(q['at'] + q['n'], q2['at']) for q, q2 in zip(D['tunes'], D['tunes'][1:]) if A <= q['at'] and q2['at'] < B]]
    return dict(rest=rest, rough=max(rough), steps=steps, tunes=[lufs(q['at'] + a0, q['at'] + a0 + q['n']) for q in T], pause=pause, **beat(ride))
def check(out):
    """hour by hour; a stopped check goes on where it was"""
    import journey as J
    D = json.load(open(os.path.join(out, 'soundtrack.json'))); F, T = D['film'], D['tunes']; path = os.path.join(out, 'soundtrack.flac'); bad = []; st = F['start']; db = lambda v: 20 * math.log10(v + 1e-9)
    if film(D['hours']) != F or route() != D['route']: bad.append('OUT OF DATE: the route or the assembly changed since this was built')
    q = os.stat(path); tag = repr((q.st_size, q.st_mtime_ns)); note = os.path.join(out, 'parts', 'check.json'); C = json.load(open(note)) if os.path.exists(note) else {}; C = C if C.get('tag') == tag else dict(tag=tag)
    def once(k, f, *by):
        k += f" {zlib.crc32(''.join(inspect.getsource(b) for b in by).encode()):08x}" if by else ''          # measured again when the way of measuring changes
        if k not in C: C[k] = f(); json.dump(C, open(note, 'w'), default=float)
        return C[k]
    M = [once(f'hour {h + 1}', lambda: measure(out, D, h), measure, beat) for h in range(len(st))]
    E = [once(f'meter {h + 1}', lambda: ebu(['-ss', str(a / SR), '-t', str((b - a) / SR), '-i', path])) for h, (a, b) in enumerate(zip(st, st[1:] + [F['total']]))]
    I = once('whole', lambda: float(re.findall(r'I:\s+(-?[\d.]+) LUFS', subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True, check=True).stderr)[-1])); n = int(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'stream=duration_ts', '-of', 'csv=p=0', path]))
    print(f'length {n} samples, {n / SR:.3f} s; the film has {F["total"]}'); n != F['total'] and bad.append('length')
    print(f'ffmpeg ebur128: {I} LUFS over the whole; hours: ' + '; '.join('{} LUFS, range {} LU, true peak {} dBTP'.format(*m) for m in E)); abs(I + 18) > .5 and bad.append('loudness'); max(m[2] for m in E) > -1.5 and bad.append('true peak')
    rest, rough = max(m['rest'] for m in M), max(m['rough'] for m in M); print(f'every tune is there from its first sample to its last: subtracting them leaves at most {db(rest):.1f} dBFS outside the rides (the wind); its roughest 10 ms are {rough:.1f} times the usual (a click would stand out far more)'); rest > .03 and bad.append('a tune is not where the list says'); rough > 8 and bad.append('possible click in the wind')
    print('largest step from one sample to the next at each join, and against the ordinary steps (99th percentile) of the half second around it (joins under a tune: with the tune taken away):'); S = [s for m in M for s in m['steps']]
    for k in dict.fromkeys(s[0] for s in S): v = [s for s in S if s[0] == k]; a, b = max(v, key=lambda s: s[2]), max(v, key=lambda s: s[3]); print(f'  {k:16s} {len(v):3d}, largest {db(a[2]):6.1f} dBFS at {stamp(a[1] / SR)}, ratio at most {b[3]:.2f}'); (b[3] > 4 or any(q[2] > .003 and q[3] > 1.5 for q in v)) and bad.append(f'step at a join: {k}')
    L = [v for m in M for v in m['tunes']]; jump = np.abs(np.diff(L)).max(); print(f'tunes in the finished mix {min(L):.2f} to {max(L):.2f} LUFS, largest change from one to the next {jump:.2f} LU'); jump > 1 and bad.append('level jump between tunes')
    gaps = [(b['at'] - a['at'] - a['n']) / SR for a, b in zip(T, T[1:])]; before = [(s - max(q['at'] + q['n'] for q in T if q['at'] < s)) / SR for s in st[1:]]; P = [v for m in M for v in m['pause']]; print(f'pauses {min(gaps):.2f} to {max(gaps):.2f} s, wind in them {min(P):.1f} to {max(P):.1f} LUFS; when a ride begins the music has been silent for', ' '.join(f'{v:.2f}' for v in before), 's'); min(before) < .9 and bad.append('music runs into a ride')
    names = [q['name'] for q in T]; pairs = [frozenset(p) for p in zip(names, names[1:])]; back = [j - max(k for k in range(j) if names[k] == n) - 1 for j, n in enumerate(names) if n in names[:j]]; print(f'{len(T)} tunes, {len(set((q["name"], q["turn"]) for q in T))} different performances; neighbours that meet twice: {len(pairs) - len(set(pairs))}; at least {min(back) if back else "-"} others before a tune returns; rides open with', ', '.join(q['name'] for q in T if any(0 < q['at'] - s < 9 * SR for s in st)) + '; the last is', names[-1])
    for h, m in enumerate(M):
        k = m['db']; print(f'ride {h + 1}: hooves (0.4-1 kHz) {k[0]:.1f} dBFS in town, {k[1]:.1f} in the air, {k[2]:.1f} before setting out, {k[3]:.1f} after the stop; bells (2-3.3 kHz) {k[4]:.1f}, {k[5]:.1f}, {k[6]:.1f}, {k[7]:.1f}; footfalls against the drawn legs: ' + ', '.join(f'{a} ms (r {c:.2f}, runner-up {d:.2f})' for a, c, d in m['lag']) + ' at the start, in town, on the ridge'); (k[0] - k[1] < 9 or any(abs(a) > 40 for a, *_ in m['lag']) or not all(abs(a - b) < 1 for a, b in zip(m['edge'], (J.TDOWN, J.TLIFT, ambience.ground()[2][1])))) and bad.append(f'hooves of ride {h + 1}')
        print('        bells while the gait is below .35, up to .9, full:', ' '.join(f'{v:.1f}' for v in m['gait']), f'dBFS; hooves set in at {m["edge"][0]:.2f} and {m["edge"][2]:.2f} s, stop at {m["edge"][1]:.2f} s (J.TDOWN {J.TDOWN:.2f}, J.TLIFT {J.TLIFT:.2f}, runners on the ridge {ambience.ground()[2][1]:.2f})')
    print('PROBLEMS: ' + '; '.join(bad) if bad else 'all checks passed'); print('These are measurements only: nobody has listened to this file.'); return len(bad)
def beat(x):
    """hooves and bells of one ride, taken from the finished file, against the drawn legs"""
    import journey as J
    from compose import flt
    from scipy.ndimage import gaussian_filter1d as G
    e = lambda lo, hi: np.sqrt((flt(flt(x, lo, 'high'), hi, 'low')[:len(x) // 480 * 480] ** 2).reshape(-1, 960).mean(1)); hoof, bell = e(60, 110), e(2000, 3300); t = np.arange(len(hoof)) / 100; ts, on, down, up = ambience.ground(); on = np.interp(t, ts, on); go = np.array([J.gait(v) for v in t]); db = lambda v: 20 * math.log10(float(np.sqrt((v ** 2).mean())) + 1e-9)
    want = np.zeros(len(t)); ph = J.phase(t)                             # expected footfalls from the phase alone, all eight animals
    for i in range(4):
        for s in (-1, 1): k = np.floor((ph + i * .19 + (.07 if s > 0 else 0) - .25) * 2); f = np.nonzero(np.diff(k) > 0)[0] + 1; want[f] += (1, .42, .24, .15)[i] * go[f] * on[f]
    want = np.convolve(want, np.exp(-np.arange(30) / 2.), 'full')[:len(t)]; hp = lambda v: G(v, 1.) - G(v, 14); p, q = hp(hoof), hp(want); lag = []
    for a, b in ((J.HOLD + 2, up[0] - .5), (down[0] + 1.5, up[1] - .5), (down[1] + 1.5, J.ARR - 2)):
        m = (t > a) & (t < b); c = np.array([np.corrcoef(p[m], np.roll(q, k)[m])[0, 1] for k in range(-200, 201)]); k = int(np.argmax(c)); d = c.copy(); d[max(0, k - 8):k + 9] = -1; lag.append(((k - 200) * 10, float(c[k]), float(d.max())))
    M = [(t > down[0] + 1) & (t < up[1] - 1), ((t > up[0] + 2) & (t < down[0] - 2)) | ((t > up[1] + 2) & (t < down[1] - 2)), t < J.HOLD - .1, (t > J.ARR + 1.5) & (t < J.ARR + 5)]; crunch = np.sqrt((flt(flt(x, 400, 'high', 4), 1000, 'low', 6)[:len(x) // 480 * 480] ** 2).reshape(-1, 960).mean(1)); h = G(crunch, 12); lo = np.median(h[M[1]]); lim = lo + .4 * (np.median(h[M[0]]) - lo); first = lambda a, b, s: next((float(v) for v, y in zip(t, h) if a < v < b and (y > lim) == bool(s)), float('nan')); mov = (t > J.HOLD) & (t < J.ARR)
    return dict(lag=lag, db=[db(v[m]) for v in (crunch, bell) for m in M], edge=[first(down[0] - 4, down[0] + 4, 1), first(up[1] - 2, up[1] + 6, 0), first(down[1] - 4, down[1] + 4, 1)], gait=[db(bell[mov & (go > a) & (go <= b)]) for a, b in ((0, .35), (.35, .9), (.9, 1))])
if __name__ == '__main__':
    a = [v for v in sys.argv[1:] if '=' not in v]; k = dict(v.split('=') for v in sys.argv[1:] if '=' in v); out = a[1] if len(a) > 1 else os.path.join(HERE, '..', 'build', 'music')
    if a[:1] == ['takes']: air(out); takes(out, turns_for(film(float(k.get('hours', 4)))), True)
    elif a[:1] == ['build']: build(out, float(k.get('hours', 4)))
    elif a[:1] == ['check']: sys.exit(check(out))
    else: print(__doc__); sys.exit(2)
