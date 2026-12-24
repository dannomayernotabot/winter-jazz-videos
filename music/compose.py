"""Quiet late-night small-combo jazz: public-domain carols and original tunes, all arranged here by rule and performed by a seeded random stream.

  python music/compose.py check                         validate every tune (bar lengths, chord names, melody against chords)
  python music/compose.py tune <name> <out.wav> [sec]   one tune, about [sec] seconds long
  python music/compose.py set <outdir> [minutes]        the whole programme, at least [minutes] long (default 75): set.flac + tracklist.txt
  python music/compose.py report <outdir>               loudness, peaks, silences and loop join of a finished set

The set is rendered tune by tune into <outdir>/parts and then joined, so memory does not grow with its length, a stopped run carries on where it
was, and after an edit only the tunes it touches are rendered again (delete parts/ when done, or when changing NumPy or FluidSynth versions). If the tunes do not fill the requested time they
come round again in new arrangements (other leads, other solos), so 'set <outdir> 240' gives four hours without a repeated performance. The
file ends in the same silence that separates two tunes, so it loops end to start.

Tunes are dicts: name, by (composer and year), bpm, beats (per bar), form ('AABA'), lead, solo (instrument lists) and one entry per section letter:
(melody 'pitch:beats' with bars split by '|', chords with the same bars). pickup=True: every section starts with a bar that overlaps the bar before.
Optional: feel='bossa' (straight quavers), swing (.5 straight to .67), structure (plain form name), intro and end ('quote', 'turn', 'pedal', 'bass' / 'tag', 'vamp', 'hold').
More tunes come from tunes_carols.py (TUNES_CAROLS) and tunes_originals.py (TUNES_ORIGINALS), more chord qualities from EXTRA_Q in either.

Sounds: FluidR3 GM (MIT licence) through FluidSynth; the brush stir and the room are synthesised here. Nothing is sampled or downloaded."""
import importlib, json, math, os, random, re, struct, subprocess, sys, tempfile, warnings, zlib
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.signal import oaconvolve, butter, sosfilt, resample_poly
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.io import wavfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
SF = '/usr/share/sounds/sf2/FluidR3_GM.sf2'; SR = 48000; LUFS = -18.0; CEIL = -3.0          # CEIL: sample ceiling of the limiter in dBTP
PC = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def nn(s): m = re.fullmatch(r'([A-G])([#b]?)(\d)', s); return PC[m[1]] + (m[2] == '#') - (m[2] == 'b') + 12 * (int(m[3]) + 1)
# quality -> (rootless voicing, chord tones for lines, scale)
Q = {'maj7': ([4, 7, 11, 14], [0, 4, 7, 11], [0, 2, 4, 6, 7, 9, 11]), '6': ([4, 7, 9, 14], [0, 4, 7, 9], [0, 2, 4, 5, 7, 9, 11]), 'm7': ([3, 7, 10, 14], [0, 3, 7, 10], [0, 2, 3, 5, 7, 9, 10]), 'm6': ([3, 7, 9, 14], [0, 3, 7, 9], [0, 2, 3, 5, 7, 9, 11]),
     '7': ([4, 9, 10, 14], [0, 4, 7, 10], [0, 2, 4, 5, 7, 9, 10]), '7b9': ([4, 7, 10, 13], [0, 4, 7, 10], [0, 1, 4, 5, 7, 8, 10]), 'm7b5': ([3, 6, 10, 12], [0, 3, 6, 10], [0, 1, 3, 5, 6, 8, 10]), 'dim7': ([3, 6, 9, 12], [0, 3, 6, 9], [0, 2, 3, 5, 6, 8, 9, 11])}
def chord(s): m = re.match(r'([A-G])([#b]?)(.*)', s); return (PC[m[1]] + (m[2] == '#') - (m[2] == 'b')) % 12, m[3]
TUNES = [
 dict(name='O Christmas Tree', bpm=88, beats=3, form='AABA', by='traditional German melody, 16th-18th c.; carol text E. Anschuetz 1824', lead=['piano', 'vibes', 'piano'], solo=['guitar'], A=("r:2.5 C4:.5 | F4:.75 F4:.25 F4:1.5 G4:.5 | A4:.75 A4:.25 A4:1.5 A4:.5 | G4:.5 A4:.5 Bb4:1 E4:1 | G4:1 F4:1 r:1", "C7 | Fmaj7 D7b9 | Gm7 | Gm7 C7 | F6 C7"), B=("r:2.5 C5:.5 | C5:.5 A4:.5 D5:1.5 C5:.5 | C5:.5 Bb4:.5 Bb4:1.5 Bb4:.5 | Bb4:.5 G4:.5 C5:1.5 Bb4:.5 | Bb4:.5 A4:.5 A4:1 r:1", "F6 | Fmaj7 D7 | Gm7 | C7 | Fmaj7 C7"), pickup=True),
 dict(name='Jingle Bells', by='James Lord Pierpont, 1857; chorus in its later traditional form', bpm=104, beats=4, form='A', lead=['piano', 'vibes'], solo=['piano', 'guitar'], A=("B4:1 B4:1 B4:2 | B4:1 B4:1 B4:2 | B4:1 D5:1 G4:1.5 A4:.5 | B4:4 | C5:1 C5:1 C5:1.5 C5:.5 | C5:1 B4:1 B4:1 B4:.5 B4:.5 | B4:1 A4:1 A4:1 B4:1 | A4:2 D5:2 | B4:1 B4:1 B4:2 | B4:1 B4:1 B4:2 | B4:1 D5:1 G4:1.5 A4:.5 | B4:4 | C5:1 C5:1 C5:1.5 C5:.5 | C5:1 B4:1 B4:1 B4:.5 B4:.5 | D5:1 D5:1 C5:1 A4:1 | G4:4", "Gmaj7 | Em7 | Am7 D7 | Bm7 E7 | Am7 | Am7 G6 | A7 | Am7 D7 | Gmaj7 | Em7 | Am7 D7 | Gmaj7 G7 | Cmaj7 | Am7 G6 | Am7 D7 | G6")),
 dict(name='Silent Night', by='Franz Xaver Gruber, 1818', bpm=72, beats=3, form='A', lead=['guitar', 'piano'], solo=['vibes'], A=("G4:1.5 A4:.5 G4:1 | E4:3 | G4:1.5 A4:.5 G4:1 | E4:3 | D5:2 D5:1 | B4:3 | C5:2 C5:1 | G4:3 | A4:2 A4:1 | C5:1.5 B4:.5 A4:1 | G4:1.5 A4:.5 G4:1 | E4:3 | A4:2 A4:1 | C5:1.5 B4:.5 A4:1 | G4:1.5 A4:.5 G4:1 | E4:3 | D5:2 D5:1 | F5:1.5 D5:.5 B4:1 | C5:3 | E5:3 | C5:1 G4:1 E4:1 | G4:1.5 F4:.5 D4:1 | C4:3 | C4:3", "Cmaj7 | Am7 | Cmaj7 | Am7 | Dm7 | G7 | C6 | C7 | Fmaj7 | Dm7 | Cmaj7 | Am7 | Fmaj7 | Dm7 | Cmaj7 | A7 | Dm7 | G7 | Am7 | Am7 | C6 | Dm7 G7 | C6 | C6")),
 dict(name='God Rest Ye Merry, Gentlemen', by='traditional English, 18th c. or earlier', bpm=108, beats=4, form='A', lead=['piano', 'guitar'], solo=['vibes', 'piano'], A=("r:3 D4:1 | D4:1 A4:1 A4:1 G4:1 | F4:1 E4:1 D4:1 C4:1 | D4:1 E4:1 F4:1 G4:1 | A4:3 D4:1 | D4:1 A4:1 A4:1 G4:1 | F4:1 E4:1 D4:1 C4:1 | D4:1 E4:1 F4:1 G4:1 | A4:3 A4:1 | Bb4:1 G4:1 A4:1 Bb4:1 | C5:1 D5:1 A4:1 G4:1 | F4:1 D4:1 E4:1 F4:1 | G4:2 F4:1 G4:1 | A4:2 Bb4:1 A4:1 | A4:1 G4:1 F4:1 E4:1 | D4:2 F4:.5 E4:.5 D4:1 | G4:2 F4:1 G4:1 | A4:1 Bb4:1 C5:1 D5:1 | A4:1 G4:1 F4:1 E4:1 | D4:4", "Dm7 | Dm7 | Dm7 G7 | Bbmaj7 A7 | Dm7 | Dm7 | Dm7 G7 | Bbmaj7 A7 | Dm7 | Gm7 | C7 Fmaj7 | Dm7 | Gm7 C7 | Fmaj7 | Em7b5 A7 | Dm7 | Gm7 C7 | Fmaj7 Bbmaj7 | Em7b5 A7 | Dm6"), pickup=True),
 dict(name='What Child Is This (Greensleeves)', by='traditional English, 16th c.', bpm=96, beats=3, form='A', lead=['vibes', 'piano'], solo=['piano'], A=("r:2 A4:1 | C5:2 D5:1 | E5:1.5 F5:.5 E5:1 | D5:2 B4:1 | G4:1.5 A4:.5 B4:1 | C5:2 A4:1 | A4:1.5 G#4:.5 A4:1 | B4:2 G#4:1 | E4:2 A4:1 | C5:2 D5:1 | E5:1.5 F5:.5 E5:1 | D5:2 B4:1 | G4:1.5 A4:.5 B4:1 | C5:1.5 B4:.5 A4:1 | G#4:1.5 F#4:.5 G#4:1 | A4:3 | A4:3 | G5:3 | G5:1.5 F#5:.5 E5:1 | D5:2 B4:1 | G4:1.5 A4:.5 B4:1 | C5:2 A4:1 | A4:1.5 G#4:.5 A4:1 | B4:2 G#4:1 | E4:3 | G5:3 | G5:1.5 F#5:.5 E5:1 | D5:2 B4:1 | G4:1.5 A4:.5 B4:1 | C5:1.5 B4:.5 A4:1 | G#4:1.5 F#4:.5 G#4:1 | A4:3 | A4:3", "Am7 | Am7 | Am7 | G6 | G6 | Fmaj7 | Dm6 | E7 | E7 | Am7 | Am7 | G6 | Em7 | Fmaj7 | E7 | Am6 | Am6 | Cmaj7 | Cmaj7 | G6 | Em7 | Fmaj7 | Dm6 | E7 | E7 | Cmaj7 | Cmaj7 | G6 | Em7 | Fmaj7 | E7 | Am6 | Am6"), pickup=True),
 dict(name='Deck the Halls', by='traditional Welsh (Nos Galan), 18th c.', bpm=100, beats=4, form='A', lead=['vibes', 'piano'], solo=['guitar', 'vibes'], A=("C5:1.5 Bb4:.5 A4:1 G4:1 | F4:1 G4:1 A4:1 F4:1 | G4:.5 A4:.5 Bb4:.5 G4:.5 A4:1.5 G4:.5 | F4:1 E4:1 F4:2 | C5:1.5 Bb4:.5 A4:1 G4:1 | F4:1 G4:1 A4:1 F4:1 | G4:.5 A4:.5 Bb4:.5 G4:.5 A4:1.5 G4:.5 | F4:1 E4:1 F4:2 | G4:1.5 A4:.5 Bb4:1 G4:1 | A4:1.5 Bb4:.5 C5:1 G4:1 | A4:.5 B4:.5 C5:1 D5:.5 E5:.5 F5:1 | E5:1 D5:1 C5:2 | C5:1.5 Bb4:.5 A4:1 G4:1 | F4:1 G4:1 A4:1 F4:1 | D5:.5 D5:.5 D5:.5 D5:.5 C5:1.5 Bb4:.5 | A4:1 G4:1 F4:2", "Fmaj7 | Dm7 | Gm7 C7 | C7 F6 | Fmaj7 | Dm7 | Gm7 C7 | C7 F6 | Gm7 C7 | Fmaj7 | Am7 Dm7 | G7 C7 | Fmaj7 | Dm7 | Bbmaj7 F6 | C7 F6")),
]
def library():
    """every tune, later files replacing earlier tunes of the same name"""
    T = {t['name']: t for t in TUNES}
    for mod, var in (('tunes_carols', 'TUNES_CAROLS'), ('tunes_originals', 'TUNES_ORIGINALS')):
        if os.path.exists(os.path.join(HERE, mod + '.py')): m = importlib.import_module(mod); Q.update(getattr(m, 'EXTRA_Q', {})); T.update({t['name']: t for t in getattr(m, var)})
    return list(T.values())

# ---------------------------------------------------------------- reading a tune
SPLIT = {(4, 2): (0, 2), (3, 2): (0, 2), (6, 2): (0, 3), (2, 2): (0, 1), (4, 3): (0, 2, 3), (3, 3): (0, 1, 2), (4, 4): (0, 1, 2, 3), (6, 3): (0, 3, 5), (5, 2): (0, 3)}
minor = lambda q: q.startswith('m') and not q.startswith('maj') or q.startswith('dim')
def parse(sec, beats):
    mel, ch = [], []; bars = [b.split() for b in sec[0].split('|')]; cb = [b.split() for b in sec[1].split('|')]; assert len(bars) == len(cb), f'{len(bars)} melody bars, {len(cb)} chord bars'
    for i, b in enumerate(bars):
        t = 0
        for x in b:
            p, d = x.split(':'); d = float(d)
            if p != 'r': mel.append((i * beats + t, d, nn(p)))
            t += d
        assert abs(t - beats) < 1e-3, f'bar {i + 1} has {t} beats: {b}'; c = [chord(q) for q in cb[i]]; assert all(q in Q for _, q in c), f'bar {i + 1}: unknown chord in {cb[i]}'
        ch.append(list(zip((0,) if len(c) == 1 else SPLIT[beats, len(c)], c)))
    return mel, ch
def chorus(T):
    """one chorus: melody [(beat, length, pitch)] (a pickup has negative beats), bars [[(beat, (root, quality))]], and the pickup bar's chord"""
    bt = T['beats']; mel, chs, off, up = [], [], 0, None
    for s in T['form']:
        m, c = parse(T[s], bt)
        if T.get('pickup'): m = [(a - bt, d, p) for a, d, p in m]; up = up or c[0][-1][1]; c = c[1:]
        mel += [(a + off * bt, d, p) for a, d, p in m]; chs += c; off += len(c)
    mel.sort(); mel = [(a, min(d, mel[i + 1][0] - a) if i + 1 < len(mel) else d, p) for i, (a, d, p) in enumerate(mel)]; flat = [(b, k) for b, c in enumerate(chs) for k in range(len(c))]
    for i, (b, k) in enumerate(flat):        # a dominant that falls a fifth to a minor chord takes the flat ninth, not a bright 9 and 13
        x, (r, q) = chs[b][k]; b2, k2 = flat[(i + 1) % len(flat)]; r2, q2 = chs[b2][k2][1]
        if q == '7' and (r2 - r) % 12 == 5 and minor(q2): chs[b][k] = (x, (r, '7b9'))
    return [n for n in mel if n[1] > 1e-6], chs, up
def tonic(mel, chs, bt):
    """the chord under the last melody note"""
    b = int(mel[-1][0] // bt); return [c for x, c in chs[min(b, len(chs) - 1)] if x <= mel[-1][0] % bt + 1e-6][-1]
def tones(c, line=False):
    r, q = c; s = Q[q][2 if line else 1]; s = [k for k in s if k not in (5, 6)] if line and not minor(q) and 10 not in Q[q][1] else s; return {(r + k) % 12 for k in s}   # no fourths over a resting major chord

# ---------------------------------------------------------------- the players
RANGE = dict(piano=(64, 86, 74), vibes=(62, 86, 73), guitar=(54, 77, 65))       # lowest, highest, comfortable
CELL = {4: [[(.5, .5), (1, .5), (1.5, 1.5)], [(0, 1), (1.5, .5), (2, 1.5)], [(0, .5), (.5, .5), (1, 1), (2.5, 1.5)], [(1, .5), (1.5, .5), (2, .5), (2.5, .5), (3, 2)], [(0, 1.5), (1.5, 1.5), (3.5, 2)], [(.5, 1), (1.5, .5), (2, .5), (2.5, .5), (3.5, 2)],
            [(0, 2), (2.5, .5), (3, .5), (3.5, .5), (4, 2.5)], [(1.5, .5), (2, 1), (3, .5), (3.5, .5), (4.5, 2)], [(0, .5), (.5, 1), (1.5, 2.5)], [(2, .5), (2.5, .5), (3, 1), (4, .5), (4.5, .5), (5, 2.5)], [(1, 3)], [(0, 1), (1, 1), (2, 1), (3.5, 2.5)], [(1, 1), (2, 3)]],
        3: [[(0, 1), (1, .5), (1.5, .5), (2, 2)], [(1, .5), (1.5, .5), (2, 1), (3, 2)], [(0, 1.5), (1.5, 1.5), (3, 2.5)], [(.5, .5), (1, 1), (2, 1), (3, 1.5)], [(0, 2), (2, .5), (2.5, .5), (3, 2)], [(1, 1), (2, 3)], [(0, .5), (.5, .5), (1, .5), (1.5, .5), (2, 1), (3, 2.5)], [(0, 1), (1.5, .5), (2, 2.5)], [(1, 4)], [(2, .5), (2.5, .5), (3, 1), (4.5, 1.5)]]}
class Band:
    """arranges one tune: events per instrument in seconds, and what it chose to do"""
    def __init__(s, T, seconds=230, turn=0):
        s.T, s.bt = T, T['beats']; s.R = R = random.Random(zlib.crc32(f"{T['name']}/{turn}".encode())); s.ev = dict(piano=[], vibes=[], guitar=[], bass=[], drums=[]); s.stir = []; s.bossa = T.get('feel') == 'bossa'; s.sw = T.get('swing', .5 if s.bossa else .63 if s.bt in (2, 4) else .60)
        s.mel, s.chs, s.up = chorus(T); s.NB = len(s.chs); s.home = tonic(s.mel, s.chs, s.bt); s.slow = T['bpm'] < 84; one = s.NB * s.bt * 60 / T['bpm']; n = max(2, min(8, round((seconds - 9 * s.bt * 60 / T['bpm']) / one)))
        s.plan(n, turn); s.clock(); s.perform()
    # ---- form
    def plan(s, n, turn):
        T, R, bt = s.T, s.R, s.bt; band = ['piano', 'vibes', 'guitar']; L = list(T['lead']); S = list(T['solo']); L = L[turn % len(L):] + L[:turn % len(L)]; S = S[turn % len(S):] + S[:turn % len(S)]
        S += [i for i in band if i not in S]; intro = T.get('intro') if not turn else None; intro = intro or R.choice(['quote', 'turn', 'pedal', 'bass']); end = (T.get('end') if not turn else None) or R.choice(['tag', 'tag', 'vamp', 'hold']); two = s.chs[-4:] if s.NB >= 8 else (s.chs[-2:] * 2); tb = [(0, s.home)]
        s.seq = []; C = [list(c) for c in (two if intro != 'pedal' else [tb] * (2 if s.slow and bt > 3 else 4))]; other = [i for i in band if i != L[0]]; s.seq.append(dict(kind='intro', how=intro, chart=C, who=R.choice(other) if intro != 'turn' else 'piano' if L[0] != 'piano' else 'vibes', heat=.15))
        mid = n - 2; order = []
        for k in range(mid):          # a middle chorus of a long tune goes back to the melody, played loosely
            order.append(('head', L[(1 + k) % len(L)]) if mid >= 3 and k == mid // 2 else ('solo', S[len([o for o in order if o[0] == 'solo']) % len(S)]))
        order = [('head', L[0])] + order + [('head', L[-1])]; share = next(i for i in S if i != L[-1])
        for k, (kind, who) in enumerate(order):
            pool = [i for i in band if i != who]; w2 = who
            if kind == 'head' and k and R.random() < .5: w2 = R.choice(pool)              # hands the tune over half way
            if kind == 'solo' and s.NB >= 24 and R.random() < .6: w2 = R.choice(pool)     # long forms are shared
            comper = 'guitar' if who == 'piano' and R.random() < .6 else 'piano' if who != 'piano' else R.choice(['guitar', 'piano']); arc = math.sin(math.pi * (k + .6) / (len(order) + .2))
            s.seq.append(dict(kind=kind, who=who, w2=w2, share=share if n == 2 and k else None, comp=comper, chart=[list(c) for c in s.chs], heat=.2 + .6 * arc, feel='two' if s.slow or kind == 'head' and k == 0 or R.random() < .25 else R.choice(['walk', 'walk', 'half']), brush=0 if k == 0 and (s.slow or R.random() < .3) else 1, loose=.12 if k == 0 else .3 + .4 * R.random(), answer=R.random() < .6, k=k))
        f = s.seq[-1]['chart']; e = int(s.mel[-1][0] // bt)          # the last chorus comes to rest under its last note
        for b in range(e, s.NB): x = s.mel[-1][0] % bt if b == e else 0; f[b] = [c for c in f[b] if c[0] < x - 1e-6] + [(x, s.home)]
        if end == 'tag' and s.NB >= 8 and e >= s.NB - 2: s.seq.append(dict(kind='tag', chart=[list(c) for c in f[-4:]], who=order[-1][1], heat=.2))
        elif end == 'vamp': s.seq.append(dict(kind='vamp', chart=[tb] * (4 if bt < 4 else 2), who=R.choice(['vibes', 'piano', 'guitar']), heat=.15))
        s.seq.append(dict(kind='last', chart=[tb] * 2, who=R.choice(['vibes', 'piano', 'guitar']), heat=.1)); s.how = f"{intro} | " + ' '.join(q['kind'] + ':' + q['who'] + ('>' + q['w2'] if q['w2'] != q['who'] else '') + ('<' + q['share'] if q['share'] else '') for q in s.seq if 'k' in q) + f" | {s.seq[-2]['kind'] if 'k' not in s.seq[-2] else 'hold'}"
        for i, q in enumerate(s.seq[:-1]):           # the pickup chord leads into the next chorus
            if s.up and s.seq[i + 1]['kind'] in ('head', 'solo') and len(q['chart'][-1]) == 1 and s.up != q['chart'][-1][0][1]: q['chart'][-1] = q['chart'][-1] + [(SPLIT.get((bt, 2), (0, bt // 2))[1], s.up)]
        s.chart = []
        for q in s.seq: q['bar'] = len(s.chart); s.chart += q['chart']
    # ---- time
    def clock(s):
        R, n = s.R, len(s.chart); base = s.bt * 60 / s.T['bpm']; w = 0; L = []
        for b in range(n + 4): w = .8 * w + R.gauss(0, .0035); L.append(base * (1 + w))
        for b, k in ((n - 4, 1.03), (n - 3, 1.09), (n - 2, 1.12), (n - 1, 1.12)): L[b] *= k             # slows into the last chord
        s.t0 = np.r_[0, np.cumsum(L)] + .35; s.spb = np.array(L) / s.bt
    def sec(s, b):
        b = max(0., b); bar = min(int(b // s.bt + 1e-9), len(s.spb) - 1); x = b - bar * s.bt; w = int(x + 1e-6); f = x - w; f = f * 2 * s.sw if f <= .5 else s.sw + (f - .5) * 2 * (1 - s.sw); return s.t0[bar] + (w + f) * s.spb[bar]
    def at(s, b): b = max(0, b + 1e-6); return [c for x, c in s.chart[min(int(b // s.bt), len(s.chart) - 1)] if x <= b % s.bt][-1]
    def add(s, st, t, d, n, v): s.ev[st].append((max(0, t), max(.05, d), int(n), int(max(8, min(92, v)))))
    # ---- melody
    def fit(s, who, notes):
        lo, hi, c = RANGE[who]; P = [n[2] for n in notes]; return min((-24, -12, 0, 12, 24), key=lambda o: sum(max(0, lo - p - o) + max(0, p + o - hi) for p in P) * 3 + abs(sum(P) / len(P) + o - c) * len(P) * .4)
    def loosen(s, mel, amt):
        """a player's way with a known tune: held repeats, early and late notes, a passing tone here and there"""
        R = s.R; M = [list(n) for n in mel]; out = []; i = 0
        while i < len(M):
            a, d, p = M[i]
            if i + 1 < len(M) and M[i + 1][2] == p and abs(M[i + 1][0] - a - d) < 1e-6 and d + M[i + 1][1] <= 2.01 and R.random() < amt * .7: d += M[i + 1][1]; i += 1
            pre = a - (out[-1][0] if out else -9); x = R.random()
            if d >= 1 and abs(a % 1) < 1e-6 and a > 0:
                if x < amt * .30 and pre >= 1: a -= .5; d += .5; out and out.__setitem__(-1, [out[-1][0], min(out[-1][1], a - out[-1][0]), out[-1][2]])
                elif x < amt * .62 and d >= 1.5: a += .5; d -= .5
            nxt = M[i + 1] if i + 1 < len(M) else None
            if nxt and d >= 1 and abs(nxt[0] - a - d) < 1e-6 and 3 <= abs(nxt[2] - p) <= 5 and R.random() < amt * .5:
                c = [k for k in range(min(p, nxt[2]) + 1, max(p, nxt[2])) if k % 12 in tones(s.at(s.off + a + d - .5), True)]
                if c: out.append([a, d - .5, p]); a, d, p = a + d - .5, .5, R.choice(c)
            out.append([a, d, p]); i += 1
        return out
    def sing(s, who, notes, heat, base=55, late=.022):
        """plays a line: phrase arcs, slightly behind the beat, tied together"""
        if not notes: return
        R, bt = s.R, s.bt; mean = sum(n[2] for n in notes) / len(notes); phr, cur = [], [notes[0]]
        for n in notes[1:]:
            if n[0] - cur[-1][0] - cur[-1][1] > .4 or cur[-1][1] >= 2: phr.append(cur); cur = []
            cur.append(n)
        for ph in phr + [cur]:
            lag = late + R.gauss(0, .006)
            for i, (a, d, p) in enumerate(ph):
                b = s.off + a; arc = math.sin(math.pi * (i + .8) / (len(ph) + .6)); v = base + 8 * heat + 7 * arc + .35 * (p - mean) + (3 if a % bt < .01 else 0) - (4 if a % 1 else 0) + R.gauss(0, 2.6); t = s.sec(b) + lag + R.gauss(0, .006) + (.012 if d >= 2 and i == 0 else 0); end = s.sec(b + d); end += .03 if i + 1 < len(ph) else -.02
                if b < -.01: continue
                s.add(who, t, end - t, p, v); s.lines.append((b, d, p)); s.held.append((b, d, p))
                if d >= 1.5 and R.random() < .10: s.add(who, t - .07, .085, p - (1 if (p - 1) % 12 in tones(s.at(b), True) or R.random() < .5 else 2), v - 16)
                if who == 'piano' and d >= 2 and R.random() < .55:
                    c = [k for k in range(p - 9, p - 2) if k % 12 in tones(s.at(b))]; k = R.choice(c[-2:]) if c else 0; k and (s.add(who, t + .012, end - t, k, v - 15), s.held.append((b, d, k)))
    # ---- solos: a couple of ideas, stated, answered and changed, with air between them
    def shape(s, n):
        R = s.R; k = R.randrange(4); up = R.choice([1, -1])
        if k == 0: st = [R.choice([1, 1, 2]) * up for _ in range(n)]
        elif k == 1: st = [(1 if i < n / 2 else -1) * up * R.choice([1, 1, 2]) for i in range(n)]
        elif k == 2: st = [(-1) ** i * up * R.choice([1, 2]) for i in range(n)]
        else: st = [0 if R.random() < .3 else R.choice([1, -1, -2, 2]) for _ in range(n)]
        return [0] + st[1:]
    def solo(s, who, n, heat, first=0):
        """phrases for bars first..n of the current section"""
        R, bt = s.R, s.bt; lo, hi, mid = RANGE[who]; lo += 1; two = 8 if bt in (2, 4) else 6 if bt in (3, 6) else 2 * bt; cells = CELL[4 if two == 8 else 3]; idea = lambda: (lambda c: (c, s.shape(len(c))))(R.choice(cells)); A, B = idea(), idea(); cur = mid + R.randint(-3, 3); out = []; x = first * bt; k = 0; busy = 0
        while x < n * bt - two / 2:
            cell, st = A if k % 4 != 2 else B; k += 1; q = R.random(); skip = busy >= 1 and (busy >= 3 and R.random() < .6 or R.random() < (.04 if s.slow else .12))
            if skip: busy = 0; x += two; continue
            busy += not s.slow; sh = R.choice([0, 0, 0, .5, 1])
            if q < .18:                                   # a thought of the tune itself
                o = s.fit(who, s.mel); ph = [(a - x, d, p + o) for a, d, p in s.mel if x - .01 <= a < x + two - 1.5]; ph = [h for h in ph if h[1] >= 1 or R.random() < .75]
                if len(ph) >= 2: ph = [(a + (.5 if R.random() < .3 and d >= 1 else 0), d - (.5 if d >= 1.5 else 0), p) for a, d, p in ph]; out += [(x + a, d, p) for a, d, p in ph]; cur = ph[-1][2]; x += two; continue
            cell = [c for c in cell]; st = list(st)
            if q > .85: st = [-j for j in st]
            if q > .55 and len(cell) > 3: i = R.randrange(1, len(cell) - 1); cell.pop(i); st.pop(i)
            if k % 4 == 0: st[-1] = R.choice([-1, -2, 1])
            line = []; prev = None
            for i, ((a, d), j) in enumerate(zip(cell, st)):
                b = x + a + sh
                if b >= n * bt - .5: break
                d = min(d, n * bt - b); c = s.at(s.off + b); hold = d >= 1 or i == len(cell) - 1; pool = tones(c) if hold or b % 1 == 0 and R.random() < .5 else tones(c, True)
                if hold and R.random() < .3 and 14 in Q[c[1]][0]: pool = pool | {(c[0] + 2) % 12}      # rest on a ninth now and then
                if i == 0: tgt = cur + R.choice([-3, -2, 2, 3, 0]) + (2 if cur < mid - 5 else -2 if cur > mid + 6 else 0)
                else: tgt = prev + 2.0 * j
                c = [m for m in range(lo, hi + 1) if m % 12 in pool and (m != prev or j == 0)]; prev = min(c, key=lambda m: abs(m - tgt) + (.6 if prev and abs(m - prev) > 7 else 0)); line.append((b, d, prev))
            if line: cur = line[-1][2]; out += line
            x += bt if s.slow and line and bt in (3, 4) and line[-1][0] + line[-1][1] <= x + bt + .51 else two          # slow tunes leave shorter gaps
        out.sort(); return [(a, min(d, out[i + 1][0] - a) if i + 1 < len(out) else d, p) for i, (a, d, p) in enumerate(out) if i + 1 == len(out) or out[i + 1][0] - a > .2]
    # ---- accompaniment
    def voicing(s, c, top, under, thin):
        """rootless, close to the last one, below the tune and free of semitones against it"""
        r, q = c; V0 = Q[q][0]; cand = []
        for inv in range(len(V0)):
            for o in (36, 48, 60):
                V = sorted([r + o + k for k in V0[inv:]] + [r + o + k + 12 for k in V0[:inv]])
                if V[0] >= 49 and V[-1] <= max(top, 61): mv = np.mean([min(abs(a - b) for b in s.v) for a in V]) if s.v else abs(np.mean(V) - 57); cand.append((mv + s.R.random() * (3 if s.slow else 1.6) + sum(3.5 + 4 * (a < 57) for a, b in zip(V, V[1:]) if b - a == 1), V))
        V = min(cand)[1] if cand else sorted({50 + (r + k - 50) % 12 for k in V0}); guide = {(r + k) % 12 for k in Q[q][1][1::2]}
        W = [k for k in V if not any((k - m) % 12 in (1, 11) for m in under)]; V = W if len(W) >= 2 else [k for k in V if k % 12 in guide] or V
        if thin and len(V) > 3: V = [k for k in V if k % 12 in guide] + s.R.sample([k for k in V if k % 12 not in guide], 1)
        V = sorted(V)
        for a, b in list(zip(V, V[1:])):          # low semitones are mud, not colour: keep the third or seventh, drop its neighbour
            if b - a == 1 and a < 57 and len(V) > 2: V.remove(a if b % 12 in guide and a % 12 not in guide else b)
        s.v = V; return s.v
    def comp(s, who, b0, bars, heat, still=False):
        R, bt = s.R, s.bt; quiet = 0
        for b in range(b0, b0 + bars):
            cs = s.chart[b]
            for i, (x, c) in enumerate(cs):
                L = (cs[i + 1][0] if i + 1 < len(cs) else bt) - x; B = b * bt + x; again = i == 0 and b > b0 and s.chart[b - 1][-1][1] == c
                if still or s.slow: hits = [[(0, L * .97)]] * 2 + [[(1, L - 1)], [(.5, L - .5)], [(0, L - 1.1), (L - 1, .95)]] * (L > 2) + [[(1, L - 1)]] * (L == 2 and i > 0) + [[]] * again
                elif L >= 3: hits = [[(0, L * .9)], [(0, 1.3)], [(.5, 1.5)], [(1, L - 1.1)], [(1.5, L - 1.6)], [(0, .8), (1.5, 1.2)], [(L - 1.5, 1.4)]] + ([[], [], []] if again or R.random() < .5 else [])
                else: hits = [[(0, L * .95)], [(0, 1.1)], [(.5, 1.2)], [(-.5, 1.6)] if B > b0 * bt else [(0, L)]] + [[]] * again
                hits = R.choice(hits); quiet = quiet + 1 if not hits else 0
                if quiet > (1 if s.slow else 2): hits = [(0, L * .9)]; quiet = 0
                for a, d in hits:
                    m = [p for (u, e, p) in s.lines if u < B + a + d and u + e > B + a + .1]; low = min(m) if m else 72; V = s.voicing(c, min(low - 2, 66), [p for (u, e, p) in s.held if u < B + a + d and u + e > B + a + .1], R.random() < .4 or who == 'guitar'); t = s.sec(B + a) + .012 + R.gauss(0, .007); e = s.sec(B + a + d); v = (29 if who == 'guitar' else 31) + 9 * heat + R.gauss(0, 3) - (2 if m else 0)
                    if who == 'vibes': V = V[-2:]; v -= 2
                    step = {'guitar': .014, 'vibes': .02}.get(who, .022 if s.slow or still else R.choice([.004, .008, .016]))
                    for k, p in enumerate(V): s.add(who, t + k * step, e - t - k * step * .5, p, v + (2.5 if k == len(V) - 1 else 0) + R.gauss(0, 1.5))
    def bassline(s, b0, bars, feel, heat):
        R, bt = s.R, s.bt; near = lambda pc, ref, lo=28, hi=45: min((k for k in range(lo, hi + 1) if k % 12 == pc % 12), key=lambda k: abs(k - ref) + (.8 if k == s.low else 0)); say = lambda b, d, p, v: s.add('bass', s.sec(b) + .004 + R.gauss(0, .005), (s.sec(b + d) - s.sec(b)) * .96, p, v + R.gauss(0, 3))
        for b in range(b0, b0 + bars):
            B = b * bt; f = feel if feel != 'half' else 'walk' if (b - b0) % 16 >= 8 else 'two'; nxt = s.at((b + 1) * bt)[0]
            if s.bossa:
                c, e = s.at(B), s.at(B + 2); p = near(c[0], s.low); say(B, 1.4, p, 58 + 8 * heat); u = near(e[0] if e != c else e[0] + Q[e[1]][1][2], p); say(B + 1.5, .5, u, 48 + 7 * heat) if R.random() < .6 else None; say(B + 2, 1.4, u, 56 + 8 * heat); s.low = u
                if R.random() < .5: say(B + 3.5, .45, near(nxt, u), 47 + 7 * heat); s.low = near(nxt, u)
                continue
            if f == 'two':
                p = near(s.at(B)[0], s.low if R.random() < .7 else 36); rest = bt >= 3; say(B, 2 if bt == 4 else 1.9 if R.random() < .7 or bt == 2 else bt * .97, p, 60 + 8 * heat); s.low = p
                if bt >= 3 and (s.slow is False or R.random() < .7 or len(s.chart[b]) > 1):
                    c = s.at(B + 2); p = near(c[0] if c != s.at(B) else c[0] + (Q[c[1]][1][2] if R.random() < .8 else Q[c[1]][1][1]), p); p = p if p != s.low else near(c[0] + Q[c[1]][1][1], p); s.low = p; tail = bt == 4 and R.random() < .22
                    say(B + 2, 1.4 if tail else bt - 2, p, 55 + 8 * heat)
                    if tail: q = near(nxt, p); q += 1 if q < p else -1; say(B + 3.5, .45, max(28, q), 48 + 6 * heat); s.low = max(28, q)
                continue
            goal = near(nxt, s.low)
            for x in range(bt):
                c = s.at(B + x); new = x == 0 or c != s.at(B + x - 1)
                if new: p = near(c[0], s.low) if x or R.random() < .88 else near(c[0] + Q[c[1]][1][1], s.low)
                elif x == bt - 1: goal = near(nxt, s.low); o = [goal - 1, goal + 1] + [k for k in (goal - 2, goal + 2) if k % 12 in tones(c, True)] + ([goal + 7] if goal + 7 <= 45 else []); o = [k for k in o if k != s.low and k >= 28] or [goal + 1]; p = min(o, key=lambda k: abs(k - s.low) * .5 + R.random() * 3)
                else: o = [k for k in range(28, 47) if k % 12 in (tones(c) if x != 1 or R.random() < .6 else tones(c, True)) and 0 < abs(k - s.low) <= 5] or [near(c[0] + 7, s.low)]; way = 1 if goal > s.low or s.low < 31 else -1; p = min(o, key=lambda k: abs(k - s.low - way * 3) + R.random() * 3)
                s.low = max(28, p); say(B + x, 1, s.low, 57 + 8 * heat + 3 * (x == 0))
    def brushes(s, b0, bars, heat, level):
        """the stir is synthesised (see stir()); the kit adds taps, a closed hi-hat foot and a faint bass drum"""
        R, bt = s.R, s.bt; hit = lambda b, n, v, d=.3: s.add('drums', s.sec(b) + .006 + R.gauss(0, .006), d, n, v + R.gauss(0, 3))
        for b in range(b0, b0 + bars):
            B = b * bt; back = (1, 3) if bt == 4 else (1,) if bt == 2 else (1, 2) if bt == 3 and R.random() < .35 else (1,) if bt == 3 else (3,)
            for x in range(bt): s.stir.append((s.sec(B + x), s.sec(B + x + 1), level * (.75 + .4 * heat) * (1.18 if x in back else .9) * R.uniform(.88, 1.1)))
            if level < .5: continue
            for x in back:
                if R.random() < .85: hit(B + x, 44, 27 + 7 * heat)
                if heat > .3 and R.random() < .6: hit(B + x, 38, 26 + 10 * heat)
            if heat > .35 and R.random() < .32: hit(B + R.choice(range(bt)) + .5, 38, 20 + 9 * heat)
            if R.random() < .5: hit(B, 36, 20 + 8 * heat)
            if (b - b0) % 8 == 7 and R.random() < .45: [hit(B + bt - 1 + i * .5, 39 if i else 38, 26 + 9 * heat + 3 * i) for i in (0, 1)]
    def answer(s, who, n, heat):
        """two or three soft notes in the holes of the tune"""
        R, bt = s.R, s.bt; L = sorted(s.lines); L = [(a - s.off, d) for a, d, _ in L if s.off <= a < s.off + n * bt]; gaps = [(a + 1, (L[i + 1][0] if i + 1 < len(L) else n * bt) - a - 1) for i, (a, d) in enumerate(L)]; last = -99; lo, hi, mid = RANGE[who]
        for x, g in gaps:
            if g < 1.5 or x - last < 2 * bt or R.random() < .5 or x + 1.5 > n * bt: continue
            last = x; x = math.ceil(x * 2) / 2; k = R.choice([2, 3]) if g >= 2 else 2; p = mid + R.randint(2, 8); out = []; way = R.choice([1, -1])
            for i in range(k): b = x + .5 * i; e = b + (.5 if i < k - 1 else min(2, g - .5 * i)); pool = tones(s.at(s.off + b)); rub = {(m + j) % 12 for u, d, m in s.lines if u - s.off < e and u - s.off + d > b + .1 for j in (1, 11)}; pool = pool - rub or pool; p = min((m for m in range(lo, hi + 1) if m % 12 in pool), key=lambda m: abs(m - p - (way * 3 if i else 0)) + (9 if out and m == out[-1][2] else 0)); out.append((b, .5 if i < k - 1 else min(2, g - .5 * i), p))
            keep = s.lines; s.lines = []; s.sing(who, out, heat, base=38); s.lines = keep
    # ---- everybody
    def perform(s):
        R, bt = s.R, s.bt; s.v = None; s.low = 36; s.lines = []; s.held = []          # lines: the tune and solos; held: every note a lead player sounds
        clip = lambda M, a, b: [n for n in M if a <= n[0] < b]
        for q in s.seq:
            n, B, kind, who, h = len(q['chart']), q['bar'], q['kind'], q['who'], q['heat']; s.off = B * bt; put = lambda w, M, **k: s.sing(w, M, h, **k)
            if kind in ('intro', 'tag') and (kind == 'tag' or q['how'] == 'quote'):       # the end of the tune, by itself or said once more
                M = [(a - (s.NB - 4) * bt, d, p) for a, d, p in s.mel if a >= (s.NB - 4) * bt - .01]; o = s.fit(who, s.mel); put(who, [(a, d, p + o) for a, d, p in M], base=50, late=.03)
                s.comp('piano' if who != 'piano' else 'guitar', B, n, h, still=True)
                if kind == 'tag': s.bassline(B, n, 'two', h); s.brushes(B, n, h, .45)
            elif kind == 'intro':
                if q['how'] == 'turn': put(who, s.solo(who, n, h)[:7], base=48)
                if q['how'] == 'bass': s.bassline(B, n, 'two' if s.slow else 'walk', h); s.brushes(B, n, h, .6)
                elif q['how'] == 'pedal':
                    p = min((k for k in range(28, 41) if (k - s.home[0]) % 12 == 7), key=lambda k: abs(k - 33)); [s.add('bass', s.sec((B + b) * bt), s.sec((B + b + 1) * bt) - s.sec((B + b) * bt) - .1, p, 56 + R.gauss(0, 2)) for b in range(n)]; s.brushes(B, n, h, .5); put(who, s.solo(who, n, h)[:5], base=45)
                skip = (1 if bt * 60 / s.T['bpm'] > 2.3 else 2) if q['how'] == 'bass' else 0; s.comp(('piano' if who != 'piano' else 'guitar') if q['how'] == 'pedal' else R.choice(['piano', 'guitar']) if q['how'] != 'turn' else 'guitar' if who == 'piano' else 'piano', B + skip, n - skip, h, still=q['how'] == 'pedal')
            elif kind in ('head', 'solo'):
                cut = n // 2 if n % 8 or n < 16 else (n // 16) * 8; aaba = s.T.get('structure', s.T['form']).upper() == 'AABA'
                if q['w2'] != who and aaba and kind == 'head': spans = [(who, 0, n // 2), (q['w2'], n // 2, n * 3 // 4), (who, n * 3 // 4, n)]
                else: spans = [(who, 0, cut), (q['w2'], cut, n)] if q['w2'] != who else [(who, 0, n)]
                if q['share']: spans = [(q['share'], 0, cut), (who, cut, n)]; q['w2'] = q['share']     # two choruses only: a solo, then the tune comes home
                for i, (w, a, b) in enumerate(spans):
                    if kind == 'head' and not (q['share'] and i == 0): M = clip(s.mel, a * bt - 1.01 if a else -bt, b * bt - (1.01 if b < n else 0)); o = s.fit(w, s.mel); put(w, s.loosen([(x, d, p + o) for x, d, p in M], q['loose']))
                    else: put(w, s.solo(w, b, h, a), base=52)
                if q['answer'] and kind == 'head': s.answer(R.choice([i for i in ('vibes', 'piano', 'guitar') if i not in (who, q['w2'])]), n, h)
                for w, a, b in spans: s.comp(q['comp'] if q['comp'] != w else 'piano' if w != 'piano' else 'guitar', B + a, b - a, h)
                s.bassline(B, n, q['feel'], h); s.brushes(B, n, h, q['brush'] or .3)
            elif kind == 'vamp': put(who, s.solo(who, n, h)[:5], base=44); s.comp('piano' if who != 'piano' else 'guitar', B, n, h, still=True); s.bassline(B, n, 'two', h); s.brushes(B, n, h, .4)
            else:                                    # the last chord, rolled, and left to ring
                t = s.sec(B * bt); d = s.sec((B + 2) * bt) - t; r = s.home[0]; m = s.mel[-1][2] % 12; s.v = None; V = s.voicing(s.home, 66, [m], False); s.add('bass', t + .01, d * .9, min((k for k in range(28, 41) if k % 12 == r), key=lambda k: abs(k - 34)), 58)
                for i, k in enumerate(V): s.add('piano', t + .035 * i, d, k, 38 + i)
                up = sorted(72 + (k - 72) % 12 for k in {(r + j) % 12 for j in Q[s.home[1]][0]} if all((k - x) % 12 not in (1, 11) for x in [m] + V))
                for i, k in enumerate(up[:3] + ([up[0] + 12] if R.random() < .5 else [])): s.add(who, s.sec(B * bt + (1 if s.slow else 1.5)) + i * R.uniform(.17, .24), d * .8, k if who != 'guitar' else k - 12, 40 - i)
                s.stir.append((t, t + 1.6, .35))
        s.end = s.sec(len(s.chart) * bt)
        if s.slow: s.breathe()
    def breathe(s):
        """a slow bar lasts four seconds and a soft chord dies in two: bass notes ring until the harmony moves, holes get a quiet touch of the chord, and the brushes come up a little"""
        bt = s.bt; turns = [s.sec(b * bt + x) for b, c in enumerate(s.chart) for x, _ in c] + [s.end]; bass = sorted(s.ev['bass'])
        s.ev['bass'] = [(t, max(d, min([u for u in turns if u > t + .1][:1] + [n[0] for n in bass[i + 1:i + 2]]) - t - .03), p, v) for i, (t, d, p, v) in enumerate(bass)]
        for q in s.seq:
            if 'k' not in q: continue
            lo, hi = q['bar'] * bt, (q['bar'] + len(q['chart'])) * bt; who = 'guitar' if 'piano' in (q['who'], q['w2'], q['share']) else 'piano'; a, z = s.sec(lo), s.sec(hi)
            if not q['brush']: s.stir = [(t, e, v * (1.7 if a - .01 <= t < z - .01 else 1)) for t, e, v in s.stir]
            for b in range(lo + 1, hi):
                t = s.sec(b); on = [n[0] for w in ('piano', 'vibes', 'guitar', 'bass') for n in s.ev[w]]; last = max([o for o in on if o < t + .15], default=0); nxt = min([o for o in on if o >= t + .15], default=z)
                if t - last < .8 or nxt - last < 1.5 or nxt - t < .4: continue
                c = s.at(b); e = min([u for u in turns if u > t + .1][:1] + [t + 3 * s.spb[b // bt]]); beats = (e - t) / s.spb[b // bt]; under = [p for u, d, p in s.held if u < b + beats and u + d > b + .1]; m = [p for u, d, p in s.lines if u < b + beats and u + d > b + .1]
                for k, p in enumerate(s.voicing(c, min(min(m, default=72) - 2, 66), under, True)): s.add(who, t + .012 + .02 * k, e - t - .02 * k, p, (30 if who == 'guitar' else 32) + 9 * q['heat'] + s.R.gauss(0, 1.5))

# ---------------------------------------------------------------- sound
PROG = dict(piano=(0, 0), vibes=(0, 11), guitar=(0, 26), bass=(0, 32), drums=(128, 40))
SOFT = dict(piano=(9, -600), vibes=(7, 500), guitar=(8, 100), bass=(5, -500), drums=(3, -900))      # attack in ms, filter shift in cents
def varlen(n):
    o = [n & 127]; n >>= 7
    while n: o.append((n & 127) | 128); n >>= 7
    return bytes(reversed(o))
def fluid(mid, wav):
    subprocess.run(['fluidsynth', '-ni', '-q', '-R', '0', '-C', '0', '-g', '0.6', '-r', str(SR), '-O', 'float', '-F', wav, SF, mid], check=True, capture_output=True)
    with warnings.catch_warnings(): warnings.simplefilter('ignore'); return wavfile.read(wav, mmap=True)[1]
TRIM, MAKEUP = {}, {}
def calibrate(tmp):
    """The sample set is uneven from key to key (the vibraphone by 20 dB). Measures every key once; midi() then puts loud keys on quieter channels, and MAKEUP restores the level."""
    for st, lo, hi in (('piano', 44, 93), ('vibes', 50, 93), ('guitar', 44, 81), ('bass', 26, 49)):
        f = os.path.join(tmp, 'cal'); midi(st, [(i * 1.8, 1.1, k, 55 / SCALE) for i, k in enumerate(range(lo, hi + 1))], f + '.mid'); x = fluid(f + '.mid', f + '.wav')
        L = {k: 10 * math.log10(loudness(np.array(x[int(i * 1.8 * SR):int((i * 1.8 + 1.6) * SR)]), True).max() + 1e-12) - .691 for i, k in enumerate(range(lo, hi + 1))}; del x; os.remove(f + '.wav'); low = max(min(L.values()), max(L.values()) - 22); TRIM[st] = {k: v - low for k, v in L.items()}; MAKEUP[st] = 10 ** ((-42 - low) / 20)
SCALE = .84           # keeps every struck note at velocity 64 or less: above that, vibes and guitar jump to a sample layer 4 to 13 dB brighter and louder
def midi(st, notes, path):
    TPS = 960; bank, pr = PROG[st]; drums = bank == 128; E = []; ms, cut = SOFT[st]; k = 0; by, used = {}, set()
    chan = lambda p: 9 if drums else (lambda c: c + (c > 8))(int(min(14, max(0, round(TRIM.get(st, {}).get(p, 0) / 1.6)))))
    for n in sorted(notes): by.setdefault(n[2], []).append(n)
    for p, L in by.items():
        ch = chan(p); used.add(ch)
        for i, (t, d, _, v) in enumerate(L):
            e = min(t + d, L[i + 1][0] - .012) if i + 1 < len(L) else t + d
            if e > t + .02: E += [(int((t + .05) * TPS), 60, bytes([0x90 | ch, p, max(5, min(64, round(v * SCALE)))])), (int((e + .05) * TPS), 50, bytes([0x80 | ch, p, 0]))]
    for ch in sorted(used):
        E.append((0, k, bytes([0xC0 | ch, pr]))); k += 1; vol = 127 if drums else round(127 * 10 ** (-(ch - (ch > 9)) * 1.6 / 40)); E.append((0, k, bytes([0xB0 | ch, 7, vol]))); k += 1
        for gen, off, scale in ((34, 1200 * math.log2(ms), 2), (8, cut, 2)):          # SoundFont 2.04 NRPN: offsets to the volume attack and to the filter
            v = 8192 + int(off / scale)
            for cc, x in ((99, 120), (98, gen), (38, v & 127), (6, v >> 7)): E.append((0, k, bytes([0xB0 | ch, cc, x]))); k += 1
    E.sort(key=lambda e: (e[0], 0 if e[2][0] >> 4 in (0xB, 0xC) else 1, e[1])); out, p = b'\x00\xff\x51\x03' + (1000000).to_bytes(3, 'big'), 0
    for t, _, m in E: out += varlen(t - p) + m; p = t
    out += b'\x00\xff\x2f\x00'; open(path, 'wb').write(b'MThd' + struct.pack('>IHHH', 6, 0, 1, TPS) + b'MTrk' + struct.pack('>I', len(out)) + out)
flt = lambda x, f, k, o=2: sosfilt(butter(o, f, k, fs=SR, output='sos').astype('f4'), x, axis=0).astype('f4')
def shelf(f, db):
    A = 10 ** (db / 40); w = 2 * math.pi * f / SR; c, a = math.cos(w), math.sin(w) / 2 * math.sqrt(2) * math.sqrt(1.); r = 2 * math.sqrt(A) * a; b = [A * ((A + 1) + (A - 1) * c + r), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - r)]; d = [(A + 1) - (A - 1) * c + r, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - r]; return np.array([[*(np.array(b) / d[0]), 1, d[1] / d[0], d[2] / d[0]]], 'f4')
def loudness(x, blocks=False):
    """integrated loudness, ITU-R BS.1770 (48 kHz)"""
    K = np.array([[1.53512485958697, -2.69169618940638, 1.19839281085285, 1, -1.69065929318241, .73248077421585], [1, -2, 1, 1, -1.99004745483398, .99007225036621]]); h = SR // 10; m = len(x) // h; z = np.zeros((2, 2, 2)); p = []
    for i in range(0, m, 300): y, z = sosfilt(K, x[i * h:min(m, i + 300) * h].astype('f8'), axis=0, zi=z); p.append((y * y).reshape(-1, h, 2).mean(1).sum(1))          # half a minute at a time
    p = np.concatenate(p); p = np.convolve(p, np.ones(4) / 4, 'valid')
    if blocks: return p
    g = p[p > 10 ** ((-70 + .691) / 10)]; g = g[g > g.mean() / 10] if len(g) else np.array([1e-10]); return -.691 + 10 * math.log10(g.mean())
_ir = None
def soften(x, k, floor=-6.):
    """takes the click off a struck note: turns the first few hundredths of a second down by at most [floor] dB"""
    e = np.maximum(0, uniform_filter1d((x ** 2).mean(1), 144)); s = np.roll(np.maximum(0, uniform_filter1d(e, 2880)), 1440); s[:1440] = 0; g = np.clip(((s + 1e-9) / (e + 1e-9)) ** (k / 2), 10 ** (floor / 20), 1); return x * uniform_filter1d(g, 144)[:, None]
def room():
    """a small carpeted club: a few early reflections, then a tail that loses its top quickly"""
    global _ir
    if _ir is None:
        g = np.random.default_rng(3); n = int(1.6 * SR); t = np.arange(n) / SR; ir = np.zeros((n, 2), 'f4')
        for lo, hi, rt, a in ((120, 500, 1.15, 1.), (500, 1800, .95, .8), (1800, 4500, .55, .5)): ir += a * flt(flt(g.standard_normal((n, 2)).astype('f4'), lo, 'high'), hi, 'low') * np.exp(-6.9 * t / rt)[:, None]
        ir *= np.clip((t - .012) / .03, 0, 1)[:, None]
        for ms, a, s in ((9, .5, 0), (13, .42, 1), (19, .36, 0), (24, .3, 1), (31, .24, 0), (37, .2, 1)): ir[int(ms * SR / 1000), s] += a * np.abs(ir).max() * 2.2; ir[int((ms + 1.7) * SR / 1000), 1 - s] += a * np.abs(ir).max() * 1.1
        ir = flt(ir, 4200, 'low'); _ir = (ir / np.sqrt((ir ** 2).sum(0))).astype('f4')
    return _ir
def stir(seg, N, seed):
    """brushes circling on a snare head: shaped noise that swells on every beat, never the same twice"""
    g = np.random.default_rng(seed); e = np.zeros(N // 48 + 2, 'f4')
    for a, b, v in seg: i, j = int(a * 1000), min(int(b * 1000), len(e)); x = np.arange(max(0, j - i)) / max(1, j - i); e[i:j] = v * (.30 + .70 * np.sin(np.pi * np.clip(x * .92 + .08, 0, 1)) ** 1.5 * (1 - .35 * x))
    e = uniform_filter1d(uniform_filter1d(e, 45), 45); x = g.standard_normal(N, 'f4'); x = flt(flt(x, 700, 'high', 1), 3400, 'low', 1); x = flt(x, 6500, 'low', 2); x *= np.interp(np.arange(N) / 48, np.arange(len(e)), e).astype('f4'); p = .12 * np.sin(np.arange(N, dtype='f4') / SR * 2 * np.pi * .83); return np.stack([x * (1 + p), x * (.92 - p)], 1).astype('f4')
#               gain  pan   room  low-pass  high-pass
MIX = dict(piano=(1.0, -.14, .30, 5600, 85), vibes=(1.0, .24, .34, 4600, 130), guitar=(1.1, .30, .30, 4000, 95), bass=(.82, 0, .07, 2600, 48), drums=(1.0, .1, .22, 6000, 60), stir=(.0036, .06, .20, 7000, 300))
SNAP = dict(piano=.35, vibes=.45, guitar=.5, bass=.2)
def render(B, tmp, seed=0, stats=None):
    """one tune as float32 stereo at the programme level; the silence after the last ring is cut off"""
    MAKEUP or calibrate(tmp); N = int((B.end + 4.5) * SR); dry, wet = np.zeros((N, 2), 'f4'), np.zeros((N, 2), 'f4'); names = [k for k in B.ev if B.ev[k]]
    def play(k): f = os.path.join(tmp, k); midi(k, B.ev[k], f + '.mid'); return k, fluid(f + '.mid', f + '.wav')
    def mix(k, x):
        g, pan, send, lo, hi = MIX[k]; x = flt(flt(x, lo, 'low', 1 if k != 'drums' else 2), hi, 'high'); x *= g * MAKEUP.get(k, 1) * np.array([1 - max(0, pan), 1 + min(0, pan)], 'f4')
        if k in SNAP: x = soften(x, SNAP[k])
        if stats is not None: stats[k] = round(loudness(x), 1)
        dry[:len(x)] += x; wet[:len(x)] += send * x
    with ThreadPoolExecutor(2) as ex:             # never more than two synthesisers at once
        for k, w in ex.map(play, names): mix(k, np.array(w[:N], 'f4')); del w; os.remove(os.path.join(tmp, k + '.wav'))
    if B.stir: mix('stir', stir(B.stir, N, zlib.crc32(B.T['name'].encode()) + seed))
    ir = room()
    for c in (0, 1): dry[:, c] += .9 * oaconvolve(wet[:, c], ir[:, c])[:N].astype('f4')
    del wet; return master(dry)
def master(x):
    m, d = (x[:, 0] + x[:, 1]) / 2, (x[:, 0] - x[:, 1]) / 2; d = flt(d, 170, 'high') * .85; x[:, 0], x[:, 1] = m + d, m - d; del m, d            # low end in the middle
    x = sosfilt(shelf(3800, -3.5), x, axis=0).astype('f4'); x = flt(x, 11000, 'low'); x *= 10 ** ((LUFS - loudness(x)) / 20)
    p = 10 * np.log10(uniform_filter1d(loudness(x, True), 24, mode='nearest') + 1e-9) - .691; g = np.clip(-.6 * (p - LUFS), -4, 3.); g = uniform_filter1d(g, 12, mode='nearest')        # a slow hand on the fader
    x *= (10 ** (np.interp(np.arange(len(x)) / SR, np.arange(len(g)) * .1 + .2, g) / 20)).astype('f4')[:, None]
    k = 1.6; x += .02 * k * x * np.abs(x); x = np.tanh(k * x) / k; x = flt(x, 22, 'high'); x *= 10 ** ((LUFS - loudness(x)) / 20)                       # tape: rounds the tops, a trace of even harmonics
    pk = np.empty(len(x), 'f4'); step = SR * 20
    for i in range(0, len(x), step): a = max(0, i - 256); y = np.abs(resample_poly(x[a:i + step + 256], 4, 1, axis=0)).max(1); y = y[:len(y) // 4 * 4].reshape(-1, 4).max(1)[i - a:]; n = min(step, len(x) - i); pk[i:i + n] = y[:n]
    lim = 10 ** (CEIL / 20); g = np.minimum(1, lim / np.maximum(pk, 1e-6)); w = 960; g = uniform_filter1d(minimum_filter1d(g, 2 * w + 1), w + 1); x *= g[:, None].astype('f4'); master.squeeze = round(float(20 * np.log10(g.min())), 2)
    assert np.isfinite(x).all(); e = np.sqrt(np.maximum(0, uniform_filter1d((x ** 2).mean(1), 2400))); last = min(len(x), int(np.nonzero(e > 10 ** (-62 / 20))[0][-1]) + 1); out = x[:min(len(x), last + SR // 2)]; f = min(SR // 2 + SR, len(out)); out[-f:] *= np.cos(np.linspace(0, np.pi / 2, f))[:, None].astype('f4'); return out

# ---------------------------------------------------------------- the programme
def credit(T): return T.get('by') or ', '.join(str(T[k]) for k in ('composer', 'year') if T.get(k))
def key(T): m, c, _ = chorus(T); r, q = tonic(m, c, T['beats']); return r, minor(q)
def programme(L):
    """a round trip in which neighbours differ in key, tempo, metre, lead and origin; the last tune is also a neighbour of the first"""
    K = [key(T) for T in L]; n = len(L); R = random.Random(24); own = ['original' in credit(T).lower() for T in L]
    def cost(a, b):
        A, B = L[a], L[b]; same = lambda k: A.get(k) == B.get(k); return 4 * (K[a][0] == K[b][0]) + .8 * (K[a][1] == K[b][1]) + 1.2 * max(0, 1 - abs(math.log2(A['bpm'] / B['bpm'])) / .3) + 1.0 * same('beats') + 1.6 * (A['lead'][0] == B['lead'][0]) + 1.2 * (own[a] == own[b]) + 1.5 * (A['bpm'] < 80 and B['bpm'] < 80)
    if n < 3: return L
    C = np.array([[cost(a, b) for b in range(n)] for a in range(n)]); full = lambda o: sum(C[o[i - 1], o[i]] for i in range(n)); best = None
    for _ in range(12):
        o = list(range(n)); R.shuffle(o); c = full(o)
        for step in range(6000):
            i, j = sorted(R.sample(range(n), 2)); p = o[:i] + o[i:j + 1][::-1] + o[j + 1:] if step % 2 else o[:]; p[i], p[j] = (p[i], p[j]) if step % 2 else (p[j], p[i]); d = full(p)
            if d < c + .6 * (1 - step / 6000) * R.random() - 1e-9 * (d == c): o, c = p, d
        if not best or c < best[0]: best = (c, o)
    o = best[1]; good = [i for i in range(n) if not K[o[i]][1] and not own[o[i]] and 76 <= L[o[i]]['bpm'] <= 104] or [0]; i = min(good, key=lambda i: abs(L[o[i]]['bpm'] - 88)); return [L[k] for k in o[i:] + o[:i]]
def stamp(t): t = int(t); return f'{t // 3600}:{t // 60 % 60:02d}:{t % 60:02d}'
def encoder(path): return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'flac', '-sample_fmt', 's32', '-bits_per_raw_sample', '24', '-f', 'flac', path], stdin=subprocess.PIPE)
def decode(path):
    """a finished file as float32 stereo, twenty seconds at a time"""
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-'], stdout=subprocess.PIPE)
    while b := p.stdout.read(SR * 8 * 20): yield np.frombuffer(b, 'f4').reshape(-1, 2)
    assert p.wait() == 0, path
def engine():
    """fingerprint of everything between a tune and its sound, so that a part is rendered again when the players or the mix change"""
    s = open(os.path.abspath(__file__)).read(); a, b = (s.index('# ' + '-' * 64 + ' ' + k) for k in ('reading a tune', 'the programme')); return s[a:b] + repr((sorted(Q.items()), LUFS, CEIL, SR, SF))
def part(T, per, turn, folder, tmp, eng):
    """renders one tune into parts/, or finds it there from an earlier run"""
    name = re.sub(r'\W+', '-', T['name']).strip('-') + f'-{turn}-{zlib.crc32((eng + repr((sorted(T.items()), per, turn))).encode()):08x}'; path = os.path.join(folder, name + '.flac'); note = os.path.join(folder, name + '.json')
    if not (os.path.exists(path) and os.path.exists(note)):
        B = Band(T, per, turn); x = render(B, tmp, turn); e = encoder(path + '.tmp'); e.stdin.write(np.clip(x, -1, 1).tobytes()); e.stdin.close(); assert e.wait() == 0; os.replace(path + '.tmp', path)
        json.dump(dict(samples=len(x), how=B.how, limiter=master.squeeze), open(note + '.tmp', 'w')); os.replace(note + '.tmp', note)
    return path, json.load(open(note))
def make_set(out, minutes=75, only=None, seconds=None):
    folder = os.path.join(out, 'parts'); tmp = os.path.join(folder, 'tmp'); os.makedirs(tmp, exist_ok=True); L = programme([T for T in library() if not only or any(o.lower() in T['name'].lower() for o in only)]); per = seconds or min(255, max(185, minutes * 60 / len(L) - 3)); R = random.Random(75); path = os.path.join(out, 'set.flac'); marks, t, turn = [], 0, 0; eng = engine()
    while not marks or t < minutes * 60 * SR:
        for T in L:
            f, i = part(T, per, turn, folder, tmp, eng); air = int(R.uniform(1.9, 2.8) * SR); marks.append((t / SR, T, turn, f, i['samples'], air)); print(stamp(t / SR), T['name'], f"{i['samples'] / SR:.0f} s", i['how'], 'limiter', i['limiter'], flush=True); t += i['samples'] + air
            if minutes * 60 * SR <= t and turn: break
        turn += 1
    enc = encoder(path + '.tmp')
    for *_, f, n, air in marks:
        got = 0
        for x in decode(f): enc.stdin.write(x.tobytes()); got += len(x)
        assert got == n, f'{f}: {got} samples, expected {n}'; enc.stdin.write(bytes(air * 8))
    enc.stdin.close(); assert enc.wait() == 0; os.replace(path + '.tmp', path); by = {}
    with open(os.path.join(out, 'tracklist.txt'), 'w') as f:
        for a, T, k, *_ in marks: f.write(f"{stamp(a)} {T['name']}{' (another take)' if k else ''}\n"); by[T['name']] = credit(T)
        f.write('\nAll arrangements original to this film.\n' + ''.join(f'{n}: {b}\n' for n, b in by.items() if b))
    json.dump(dict(duration=t / SR, samples=t, tracks=[(round(a, 3), T['name'], k) for a, T, k, *_ in marks], parts=[(os.path.relpath(f, out), n, air) for *_, f, n, air in marks]), open(os.path.join(out, 'tracks.json'), 'w'), indent=1); print('total', stamp(t / SR), path)
def ebu(args):
    e = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', *args, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True, check=True).stderr; e = e[e.rindex('Summary:'):]; return [float(re.search(k + r':\s+(-?[\d.]+|-?inf)', e)[1]) for k in ('I', 'LRA', 'Peak')]
def report(out):
    """measures a finished set with ffmpeg's EBU R128 meter: every tune, the whole, the silences, and the join from the end back to the start"""
    J = json.load(open(os.path.join(out, 'tracks.json'))); path = os.path.join(out, 'set.flac'); E = []; peak = 0; rest = np.zeros((0, 2), 'f4'); h = SR // 20; head = tail = None; n = 0
    for x in decode(path): head = x[:SR].copy() if head is None else head; tail = x[-SR:].copy(); n += len(x); x = np.concatenate([rest, x]); m = len(x) // h; E.append((x[:m * h] ** 2).reshape(m, -1).mean(1)); rest = x[m * h:].copy(); assert np.isfinite(x).all()
    E = 10 * np.log10(np.concatenate(E) + 1e-12); assert n == J['samples'], (n, J['samples']); print(f'{n / SR:.1f} s, matches tracks.json')
    quiet = np.r_[0, E < -55, 0]; d = np.diff(quiet); runs = [(a / 20, (b - a) / 20) for a, b in zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0])]; starts = [a for a, *_ in J['tracks']][1:] + [J['duration']]; G = [(a, w) for a, w in runs if w >= .5 and a > 1]; inner = [(stamp(a), w) for a, w in G if not any(a - .1 <= s <= a + w + .6 for s in starts)]
    lead = runs[0][1] if runs and runs[0][0] == 0 else 0; ends = [w for a, w in G if any(a - .1 <= s <= a + w + .6 for s in starts)]; print('between tunes (below -55 dBFS):', ' '.join(f'{w:.1f}' for w in ends[:-1]), 's; end to start', f'{ends[-1] + lead:.1f} s; inside a tune (0.5 s or more):', inner or 'none')
    print(f'join: last second peaks at {np.abs(tail).max():.1e}, first 10 ms at {np.abs(head[:480]).max():.1e}, step across it {np.abs(head[0] - tail[-1]).max():.1e}')
    for (a, name, _), (f, m, _) in zip(J['tracks'], J['parts']): i, r, p = ebu(['-i', os.path.join(out, f)]); print(f'{stamp(a)} {name:36s} {m / SR:5.0f} s {i:6.1f} LUFS  range {r:4.1f} LU  true peak {p:5.1f} dBTP', flush=True)
    print('whole: {} LUFS, range {} LU, true peak {} dBTP'.format(*ebu(['-i', path])))
def check():
    bad = 0
    for T in library():
        try: B = Band(T); mel, chs, _ = chorus(T)
        except Exception as e: bad += 1; print('BAD', T.get('name'), type(e).__name__, e); continue
        rub = [f'bar {int(a // T["beats"]) + 1}' for a, d, p in mel if d >= 1 and a >= 0 and any((p - r - k) % 12 == 1 for r, q in [[c for x, c in chs[int(a // T["beats"])] if x <= a % T["beats"] + 1e-6][-1]] for k in Q[q][1])]
        r, m = key(T); print(f"ok  {T['name']:38s} {T['bpm']:3d} bpm {T['beats']}/4 {'C Db D Eb E F Gb G Ab A Bb B'.split()[r]}{'m' if m else ''} {len(chs)} bars, {B.end:.0f} s, {B.how}" + (f"; held melody a semitone over a chord tone: {', '.join(rub)}" if rub else '') + ('' if credit(T) else '; no composer/year given'))
    return bad
if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['check']: sys.exit(check())
    elif a[:1] == ['set'] and len(a) > 1: make_set(a[1], float(a[2]) if len(a) > 2 else 75)
    elif a[:1] == ['report'] and len(a) > 1: report(a[1])
    elif a[:1] == ['tune'] and len(a) > 2:
        T = [T for T in library() if a[1].lower() in T['name'].lower()][0]; B = Band(T, float(a[3]) if len(a) > 3 else 230); st = {}
        with tempfile.TemporaryDirectory() as tmp: x = render(B, tmp, 0, st)
        wavfile.write(a[2], SR, x); print(T['name'], B.how, f'{len(x) / SR:.1f} s', 'stem loudness', st, 'mix', round(loudness(x), 2), 'limiter', master.squeeze)
    else: print(__doc__); sys.exit(2)
