"""Fetches every sample set the band plays (fixed versions, checksums) and prepares them for sampler.py.

  python music/get_sounds.py           downloads what is missing into build/assets/sounds, checks it, builds the bank (about 5 minutes, 0.6 GB)
  python music/get_sounds.py check     compares the bank with its checksums and lists what is in it
  python music/get_sounds.py bank      builds the bank again from the files already there

Authors and licences: music/SOURCES.md. The archives come from the npm registry and from Ubuntu's package server; nothing in them is executed:
they are unpacked as data, checked against the SHA-256 written here, and only the sound files named below are kept.
The bank is one 16-bit file per instrument (48 kHz stereo, silence before the note cut off, every note scaled to full range) and index.json with
what was measured on each note: key, tuning, loudness, balance between left and right."""
import fcntl, glob, hashlib, io, json, math, os, re, shutil, subprocess, sys, tarfile, tempfile, urllib.request
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.environ.get('JAZZ_SOUNDS') or os.path.join(HERE, '..', 'build', 'assets', 'sounds'); SR = 48000
sys.path.insert(0, HERE)
NPM = {          # package: (version, sha256 of the archive, files to keep)
 **{f'@audio-samples/piano-velocity{v}': ('1.0.5', h, r'audio/.*\.ogg$') for v, h in {
  3: 'e60d06739047ffcb0461e8b5467ed2a958c6c44847751f5b0e1358eb646a92bf', 5: '8ed8bed6ec85ff1d4aeff453a8e82e2fbb05c984467da59f16104ceed8ed27d9', 6: 'e6231e57d00db22457d2f4c9270165bd648a121d9abb063df5f97bfb56e82f03',
  8: '53e86caef9fc0696ea293a62fa0b0b1cfce21c9a035d65fa0190ad24da2252d3', 10: 'b8453347f8fab61f8c087b3868cce7f1ef26655fab373b4b2dfbae1aa7e86f32'}.items()},
 '@audio-samples/piano-release': ('1.0.5', '75303df9cfb82e63d90edf30a5ab32bef0c07dec999a4d7b1c36cc14f2c44485', r'audio/.*\.ogg$'),
 'tonejs-instrument-guitar-electric-wav': ('1.1.0', '0a5ab1e2bf345b755070c5974cfc343a0bc77e20bde87fbf41ba0941944da6a4', r'\.wav$'),
 'tonejs-instrument-guitar-acoustic-wav': ('1.1.0', 'b091f368ec6108f14ce50fd5af8fe846660034f81c3d9dfd4cd7ec23623cb570', r'\.wav$'),
 'tonejs-instrument-clarinet-wav': ('1.1.0', 'e514dc0d3c4d0ae43ed8a6404abff53885f270ba4210c0c2b237375904175f53', r'\.wav$'),
 'tonejs-instrument-french-horn-wav': ('1.1.0', '923d415f80e9ea4615632bd8367bc6fe73db7e893d3a2c558f08d2b63f1fc259', r'\.wav$'),
 '@minicut/music-samples-1': ('1.0.0', '1cbd12e01267bde0057499d23e5824f755049ac85402bcfa25502d93bd1d9ea6', r'Upright Piano/.*\.wav$'),
 '@minicut/music-samples-2': ('1.0.0', 'b9d780fa8885726fb5b1d642d89bc48c94c2763b092a438bb368ec3bf13c0486', r'(Upright Piano/.*|Violin Section/susVib/.*_v1|Cello Section/susvib/.*_v1_1)\.wav$'),
}
FLUID = ('/usr/share/sounds/sf2/FluidR3_GM.sf2', '74594e8f4250680adf590507a306655a299935343583256f3b722c48a1bc1cb0', 'http://archive.ubuntu.com/ubuntu/pool/universe/f/fluid-soundfont/fluid-soundfont-gm_3.1-5.3_all.deb', 'eadee8a07697a15789c16c542b355cdf5bc01f97f7c19d1ac8ae237c7d73fce4')
FORMAT = 4       # raise when the way the bank is made changes
def get(url): return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'sample-fetch/1.0'}), timeout=600).read()
def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while b := f.read(1 << 22): h.update(b)
    return h.hexdigest()
def fetch():
    raw = os.path.join(ROOT, 'raw'); os.makedirs(raw, exist_ok=True)
    for name, (ver, want, keep) in NPM.items():
        out = os.path.join(raw, name.replace('@', '').replace('/', '__'))
        if os.path.exists(os.path.join(out, 'done')): continue
        b = get(f"https://registry.npmjs.org/{name}/-/{name.split('/')[-1]}-{ver}.tgz"); got = hashlib.sha256(b).hexdigest(); assert got == want, f'{name} {ver}: checksum {got}, expected {want}'
        shutil.rmtree(out, ignore_errors=True); os.makedirs(out); n = 0
        with tarfile.open(fileobj=io.BytesIO(b)) as t:
            for m in t:
                if m.isfile() and (re.search(keep, m.name) or re.search(r'(LICEN[CS]E|README)[^/]*$', m.name, re.I)): f = os.path.join(out, re.sub(r'[^\w.#-]', '_', os.path.basename(m.name) if '/VCSL/' not in m.name else 'VCSL-' + os.path.basename(m.name))); open(f, 'wb').write(t.extractfile(m).read()); n += 1
        open(os.path.join(out, 'done'), 'w').write(f'{name} {ver} {got}\n'); print(name, ver, f'{len(b) / 1e6:.1f} MB, kept {n} files', flush=True)
    fluid()
def fluid():
    """the sound font: from the installed Ubuntu package, or unpacked from it"""
    own = os.path.join(ROOT, 'raw', 'FluidR3_GM.sf2')
    for f in (FLUID[0], own):
        if os.path.exists(f) and sha(f) == FLUID[1]: return f
    b = get(FLUID[2]); assert hashlib.sha256(b).hexdigest() == FLUID[3], 'fluid-soundfont-gm: checksum'
    with tempfile.TemporaryDirectory() as t: open(t + '/a.deb', 'wb').write(b); subprocess.run(['dpkg-deb', '-x', t + '/a.deb', t + '/x'], check=True); shutil.move(t + '/x' + FLUID[0], own)
    assert sha(own) == FLUID[1]; return own

# ---------------------------------------------------------------- measuring and cutting
NOTE = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def num(s, up=1): m = re.match(r'([A-G])(#|s)?(-?\d)', s); return NOTE[m[1]] + bool(m[2]) + 12 * (int(m[3]) + up)
def load(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-'], capture_output=True, check=True).stdout, 'f4').reshape(-1, 2).astype('f4')
def cents(m, key):
    """distance from equal temperament, from the strongest of the first three partials"""
    N = 1 << 18; X = np.abs(np.fft.rfft(m * np.hanning(len(m)), N)); g = 440 * 2 ** ((key - 69) / 12); best = (0, 0.)
    for h in (1, 2, 3):
        a, b = (int(g * h * 2 ** (s / 12) * N / SR) for s in (-.7, .7)); j = a + int(X[a:b].argmax()); u, v, w = np.log(X[j - 1:j + 2] + 1e-20); d = .5 * (u - w) / (u - 2 * v + w - 1e-20); best = max(best, (float(X[j]), 1200 * math.log2((j + d) * SR / N / (g * h))))
    return best[1]
def rms(m, w): from scipy.ndimage import uniform_filter1d; return np.sqrt(np.maximum(0, uniform_filter1d(m.astype('f8') ** 2, w, mode='constant')))
def struck(x, seconds, back=.003, thr=-38, fade=.35):
    """a note that decays: starts just before the hammer, ends when it has died away"""
    m = x.mean(1); e = rms(m, 96); pk = e[:SR].max(); on = max(0, int(np.nonzero(e > pk * 10 ** (thr / 20))[0][0]) - int(back * SR)); x = x[on:on + int(seconds * SR)].copy(); e = rms(x.mean(1), 4800); L = np.nonzero(e > e.max() * 10 ** (-56 / 20))[0][-1] + 1; x = x[:min(len(x), L)]
    a = min(48, len(x)); x[:a] *= np.linspace(0, 1, a, dtype='f4')[:, None]; b = min(len(x) // 2, int(fade * SR)); x[-b:] *= np.cos(np.linspace(0, np.pi / 2, b, dtype='f4'))[:, None]; return x
def blown(x):
    """a held note: from its first sound to where the player lets go"""
    from scipy.ndimage import maximum_filter1d
    m = x.mean(1); e = rms(m, 2400); med = np.median(e[e > e.max() * .2]); ok = np.r_[0, maximum_filter1d((e > med * .35).astype('i1'), 9600), 0]; d = np.diff(ok); a, b = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]; k = int(np.argmax(b - a)); on = int(a[k]) + 4800          # the longest stretch without a gap
    while on > 480 and e[on] > med * .06: on -= 48
    return x[max(0, on - 240):int(b[k]) - 4800].copy()
def loud(x, a, b):
    from compose import loudness
    y = x[int(a * SR):int(b * SR)]; y = np.pad(y, ((0, max(0, int(.45 * SR) - len(y))), (0, 0))); return float(10 * math.log10(loudness(y, True).max() + 1e-12) - .691)
def zone(x, key, layer=0, tune=None, held=False):
    m = x.mean(1); a = int(.1 * SR); c = 0. if tune is None else tune if tune is not True else cents(m[a:a + min(len(m) - a, int(1.2 * SR))], key); l, r = (float((x[:, k] ** 2).sum()) + 1e-12 for k in (0, 1)); pk = float(np.abs(x).max())
    return dict(key=key, layer=layer, cents=round(c, 2), lufs=round(loud(x, .5, 2.5) if held else loud(x, 0, 1.), 2), lr=round(10 * math.log10(l / r), 2), n=len(x), scale=pk / 32000), np.round(x / pk * 32000).astype('<i2')
def looped(s, z, seconds, drop):
    """sound font notes are a recording and a very short loop: the tail is the loop, dying away at [drop] dB per second while its top fades first"""
    from scipy.signal import resample_poly, butter, sosfilt
    y = s.pcm(z).astype('f8'); a, b = z['ls'] - z['start'], z['le'] - z['start']; n = int(seconds * z['sr']); c = min(130, a, b - a); u = np.linspace(0, 1, c); y[b - c:b] = y[b - c:b] * (1 - u) + y[a - c:a] * u; t = y[a:b];          # the join blended over 3 ms
    k = max(1, math.ceil((n - b) / len(t))); y = np.concatenate([y[:b], np.tile(t, k)])[:max(n, b)]; T = np.maximum(0, np.arange(len(y)) - b) / z['sr']
    dull = sosfilt(butter(1, 900, fs=z['sr'], output='sos'), y); w = np.exp(-T / .5); y = (y * w + dull * (1 - w)) * 10 ** (-drop * T / 20); g = math.gcd(SR, z['sr']); return resample_poly(y, SR // g, z['sr'] // g).astype('f4')
class SF2:
    """as much of a SoundFont 2 file as is needed: the zones of a preset and their samples"""
    def __init__(s, path):
        import mmap, struct
        f = open(path, 'rb'); s.m = m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ); s.ck = {}; p = 12
        while p < len(m) - 8:
            i, n = m[p:p + 4], struct.unpack('<I', m[p + 4:p + 8])[0]; q = p + 12
            while i == b'LIST' and q < p + 8 + n: k = struct.unpack('<I', m[q + 4:q + 8])[0]; s.ck[m[q:q + 4].decode()] = (q + 8, k); q += 8 + k + (k & 1)
            p += 8 + n + (n & 1)
        s.sh = {}
        for a, *r in struct.iter_unpack('<20sIIIIIBbHH', m[s.ck['shdr'][0]:sum(s.ck['shdr'])]): s.sh.setdefault(a.split(b'\0')[0].decode('latin1'), dict(zip(('start', 'end', 'ls', 'le', 'sr', 'root', 'corr'), r)))
    def pcm(s, z): o = s.ck['smpl'][0]; return np.frombuffer(s.m[o + 2 * z['start']:o + 2 * z['end']], '<i2') / 32768.
def make():
    raw = os.path.join(ROOT, 'raw'); G = lambda p: sorted(glob.glob(os.path.join(raw, p))); B = {}; base = lambda f: os.path.basename(f); s = SF2(fluid())
    P = B['piano'] = []
    for v in (3, 5, 6, 8, 10):
        for f in G(f'audio-samples__piano-velocity{v}/*.ogg'):
            k = num(base(f))
            if 21 <= k <= 96: P.append(zone(struck(load(f), 9 if k < 72 else 6), k, v))            # the tuning of the instrument, stretched octaves and all, stays
    two = lambda n, f: (lambda L: np.stack([L[0][:min(map(len, L))], L[-1][:min(map(len, L))]], 1))([f(s.sh[k]) for k in ((n + '(L)', n + '(R)') if n + '(L)' in s.sh else (n, n))])          # left and right lie apart in the file
    B['release'] = [zone(struck(load(f), .5, thr=-20, fade=.2), 20 + int(re.search(r'(\d+)\.ogg', f)[1])) for f in G('audio-samples__piano-release/*.ogg')]
    B['felt'] = [zone(struck(load(f), 8), 21 + 2 * int(f[-7:-4])) for d in (1, 2) for f in G(f'minicut__music-samples-{d}/Player_dyn2_rr1_*.wav') if 21 + 2 * int(f[-7:-4]) < 100]
    B['guitar'] = [zone(struck(load(f), 4.2, back=.001), num(base(f)), tune=True) for f in G('tonejs-instrument-guitar-electric-wav/*.wav')]
    B['acoustic'] = [zone(struck(load(f), 6), num(base(f)), tune=True) for f in G('tonejs-instrument-guitar-acoustic-wav/*.wav')]
    B['clarinet'] = [zone(blown(load(f)), num(base(f)), tune=True, held=True) for f in G('tonejs-instrument-clarinet-wav/*.wav') if num(base(f)) < 88]
    B['horn'] = [zone(blown(load(f)), num(base(f)), tune=True, held=True) for f in G('tonejs-instrument-french-horn-wav/*.wav')]
    B['strings'] = [zone(blown(load(f)), num(base(f).split('_')[2], 2), 1, tune=True, held=True) for f in G('minicut__music-samples-2/VlnEns*.wav')] + [zone(blown(load(f)), num(base(f).split('_')[1], 2), 0, tune=True, held=True) for f in G('minicut__music-samples-2/susvib*.wav')]
    B['bass'] = [zone(struck(two(f'Acoustic Bass {n}', lambda z: looped(s, z, 5, 9)), 5, thr=-30, back=.002), k, tune=True) for n, k in (('E2', 28), ('F2', 29), ('C3', 36), ('F3', 41), ('A#3', 46), ('F#4', 54))]
    B['celesta'] = [zone(struck(two(f'Celesta {n}', lambda z: looped(s, z, 4, d)), 4, thr=-30, back=.001), k, tune=True) for n, k, d in (('F# 3', 54, 12), ('C 4', 60, 13), ('F# 4', 66, 14), ('C 5', 72, 16), ('F# 5', 78, 18), ('C 6', 84, 21), ('F# 6', 90, 25), ('C 7', 96, 30))]
    from scipy.signal import resample_poly
    B['kit'] = [zone(struck(two(n, lambda z: resample_poly(s.pcm(z), 160, 147).astype('f4')), 3, thr=-34, back=.002, fade=.1), k) for n, k in (('Std Kick 7', 36), ('Brush Snr 1', 38), ('Brush Snr 2', 39), ('Brush Swirl', 40), ('Hi-Hat Foot', 44), ('Ride1', 51), ('Ride2', 59))]
    out = os.path.join(ROOT, 'bank.tmp'); shutil.rmtree(out, ignore_errors=True); os.makedirs(out); I = dict(format=FORMAT, sets={})
    for name, L in B.items():
        assert L, name; L.sort(key=lambda q: (q[0]['layer'], q[0]['key'])); at = 0; h = hashlib.sha256()
        with open(os.path.join(out, name + '.pcm'), 'wb') as f:
            for z, x in L: z['at'] = at; at += len(x); d = x.tobytes(); h.update(d); f.write(d)
        I['sets'][name] = dict(sha256=h.hexdigest(), zones=[z for z, _ in L]); print(name, len(L), 'notes', f'{at * 4 / 1e6:.0f} MB', flush=True)
    json.dump(I, open(os.path.join(out, 'index.json'), 'w'), indent=0); shutil.rmtree(os.path.join(ROOT, 'bank'), ignore_errors=True); os.replace(out, os.path.join(ROOT, 'bank'))
def check():
    I = json.load(open(os.path.join(ROOT, 'bank', 'index.json'))); assert I['format'] == FORMAT, 'the bank was made by another version: run get_sounds.py bank'
    for n, S in I['sets'].items(): ok = sha(os.path.join(ROOT, 'bank', n + '.pcm')) == S['sha256']; Z = S['zones']; print('ok ' if ok else 'BAD', f"{n:9s} {len(Z):3d} notes, keys {min(z['key'] for z in Z)}-{max(z['key'] for z in Z)}, {len({z['layer'] for z in Z})} layers, tuning {min(z['cents'] for z in Z):+.1f} to {max(z['cents'] for z in Z):+.1f} cents (corrected), {sum(z['n'] for z in Z) * 4 / 1e6:.0f} MB"); assert ok
if __name__ == '__main__':
    os.makedirs(ROOT, exist_ok=True); lock = open(os.path.join(ROOT, '.lock'), 'w'); fcntl.flock(lock, fcntl.LOCK_EX); a = sys.argv[1:]
    if a[:1] == ['check']: check()
    elif a[:1] == ['bank']: make()
    elif not a:
        fetch(); f = os.path.join(ROOT, 'bank', 'index.json')
        if not os.path.exists(f) or json.load(open(f))['format'] != FORMAT: make()
        check()
    else: print(__doc__); sys.exit(2)
