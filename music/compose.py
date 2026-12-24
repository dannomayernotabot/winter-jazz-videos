"""Public-domain carols, original jazz arrangements. Writes one MIDI per instrument stem, renders each
through FluidR3 (MIT licence) in parallel, then mixes with a synthesised room."""
import random, re, struct, subprocess, sys, os, json
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.signal import fftconvolve, butter, sosfilt
from scipy.io import wavfile
SF = '/usr/share/sounds/sf2/FluidR3_GM.sf2'; SR = 48000; R = random.Random(1224)
PC = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def nn(s): m = re.match(r'([A-G])([#b]?)(\d)', s); return PC[m[1]] + (m[2] == '#') - (m[2] == 'b') + 12 * (int(m[3]) + 1)
# quality -> (rootless voicing A, chord tones for lines, scale)
Q = {'maj7': ([4, 7, 11, 14], [0, 4, 7, 11], [0, 2, 4, 6, 7, 9, 11]), '6': ([4, 7, 9, 14], [0, 4, 7, 9], [0, 2, 4, 5, 7, 9, 11]), 'm7': ([3, 7, 10, 14], [0, 3, 7, 10], [0, 2, 3, 5, 7, 9, 10]), 'm6': ([3, 7, 9, 14], [0, 3, 7, 9], [0, 2, 3, 5, 7, 9, 11]),
     '7': ([4, 9, 10, 14], [0, 4, 7, 10], [0, 2, 4, 5, 7, 9, 10]), '7b9': ([4, 7, 10, 13], [0, 4, 7, 10], [0, 1, 4, 5, 7, 8, 10]), 'm7b5': ([3, 6, 10, 12], [0, 3, 6, 10], [0, 1, 3, 5, 6, 8, 10]), 'dim7': ([3, 6, 9, 12], [0, 3, 6, 9], [0, 2, 3, 5, 6, 8, 9, 11])}
def chord(s): m = re.match(r'([A-G])([#b]?)(.*)', s); return (PC[m[1]] + (m[2] == '#') - (m[2] == 'b')) % 12, m[3]
TUNES = [
 dict(name='O Christmas Tree', bpm=92, beats=3, form='AABA', lead=['piano', 'vibes', 'piano'], solo=['guitar'], A=("r:2.5 C4:.5 | F4:.75 F4:.25 F4:1.5 G4:.5 | A4:.75 A4:.25 A4:1.5 A4:.5 | G4:.5 A4:.5 Bb4:1 E4:1 | G4:1 F4:1 r:1", "C7 | Fmaj7 D7b9 | Gm7 | Gm7 C7 | F6 C7"), B=("r:2.5 C5:.5 | C5:.5 A4:.5 D5:1.5 C5:.5 | C5:.5 Bb4:.5 Bb4:1.5 Bb4:.5 | Bb4:.5 G4:.5 C5:1.5 Bb4:.5 | Bb4:.5 A4:.5 A4:1 r:1", "F6 | Fmaj7 D7 | Gm7 | C7 | Fmaj7 C7"), pickup=True),
 dict(name='Jingle Bells', bpm=126, beats=4, form='A', lead=['piano', 'vibes'], solo=['piano', 'guitar'], A=("B4:1 B4:1 B4:2 | B4:1 B4:1 B4:2 | B4:1 D5:1 G4:1.5 A4:.5 | B4:4 | C5:1 C5:1 C5:1.5 C5:.5 | C5:1 B4:1 B4:1 B4:.5 B4:.5 | B4:1 A4:1 A4:1 B4:1 | A4:2 D5:2 | B4:1 B4:1 B4:2 | B4:1 B4:1 B4:2 | B4:1 D5:1 G4:1.5 A4:.5 | B4:4 | C5:1 C5:1 C5:1.5 C5:.5 | C5:1 B4:1 B4:1 B4:.5 B4:.5 | D5:1 D5:1 C5:1 A4:1 | G4:4", "Gmaj7 | Em7 | Am7 D7 | Bm7 E7 | Am7 | Am7 G6 | A7 | Am7 D7 | Gmaj7 | Em7 | Am7 D7 | Gmaj7 G7 | Cmaj7 | Am7 G6 | Am7 D7 | G6")),
 dict(name='Silent Night', bpm=80, beats=3, form='A', lead=['guitar', 'piano'], solo=['vibes'], A=("G4:1.5 A4:.5 G4:1 | E4:3 | G4:1.5 A4:.5 G4:1 | E4:3 | D5:2 D5:1 | B4:3 | C5:2 C5:1 | G4:3 | A4:2 A4:1 | C5:1.5 B4:.5 A4:1 | G4:1.5 A4:.5 G4:1 | E4:3 | A4:2 A4:1 | C5:1.5 B4:.5 A4:1 | G4:1.5 A4:.5 G4:1 | E4:3 | D5:2 D5:1 | F5:1.5 D5:.5 B4:1 | C5:3 | E5:3 | C5:1 G4:1 E4:1 | G4:1.5 F4:.5 D4:1 | C4:3 | C4:3", "Cmaj7 | Am7 | Cmaj7 | Am7 | Dm7 | G7 | C6 | C7 | Fmaj7 | Dm7 | Cmaj7 | Am7 | Fmaj7 | Dm7 | Cmaj7 | A7 | Dm7 | G7 | Am7 | Am7 | C6 | Dm7 G7 | C6 | C6")),
 dict(name='God Rest Ye Merry', bpm=132, beats=4, form='A', lead=['piano', 'guitar'], solo=['vibes', 'piano'], A=("r:3 D4:1 | D4:1 A4:1 A4:1 G4:1 | F4:1 E4:1 D4:1 C4:1 | D4:1 E4:1 F4:1 G4:1 | A4:3 D4:1 | D4:1 A4:1 A4:1 G4:1 | F4:1 E4:1 D4:1 C4:1 | D4:1 E4:1 F4:1 G4:1 | A4:3 A4:1 | Bb4:1 G4:1 A4:1 Bb4:1 | C5:1 D5:1 A4:1 G4:1 | F4:1 D4:1 E4:1 F4:1 | G4:2 F4:1 G4:1 | A4:2 Bb4:1 A4:1 | A4:1 G4:1 F4:1 E4:1 | D4:2 F4:.5 E4:.5 D4:1 | G4:2 F4:1 G4:1 | A4:1 Bb4:1 C5:1 D5:1 | A4:1 G4:1 F4:1 E4:1 | D4:4", "Dm7 | Dm7 | Dm7 G7 | Bbmaj7 A7 | Dm7 | Dm7 | Dm7 G7 | Bbmaj7 A7 | Dm7 | Gm7 | C7 Fmaj7 | Dm7 | Gm7 C7 | Fmaj7 | Em7b5 A7 | Dm7 | Gm7 C7 | Fmaj7 Bbmaj7 | Em7b5 A7 | Dm6"), pickup=True),
 dict(name='What Child Is This', bpm=108, beats=3, form='A', lead=['vibes', 'piano'], solo=['piano'], A=("r:2 A4:1 | C5:2 D5:1 | E5:1.5 F5:.5 E5:1 | D5:2 B4:1 | G4:1.5 A4:.5 B4:1 | C5:2 A4:1 | A4:1.5 G#4:.5 A4:1 | B4:2 G#4:1 | E4:2 A4:1 | C5:2 D5:1 | E5:1.5 F5:.5 E5:1 | D5:2 B4:1 | G4:1.5 A4:.5 B4:1 | C5:1.5 B4:.5 A4:1 | G#4:1.5 F#4:.5 G#4:1 | A4:3 | A4:3 | G5:3 | G5:1.5 F#5:.5 E5:1 | D5:2 B4:1 | G4:1.5 A4:.5 B4:1 | C5:2 A4:1 | A4:1.5 G#4:.5 A4:1 | B4:2 G#4:1 | E4:3 | G5:3 | G5:1.5 F#5:.5 E5:1 | D5:2 B4:1 | G4:1.5 A4:.5 B4:1 | C5:1.5 B4:.5 A4:1 | G#4:1.5 F#4:.5 G#4:1 | A4:3 | A4:3", "Am7 | Am7 | Am7 | G6 | G6 | Fmaj7 | Dm6 | E7 | E7 | Am7 | Am7 | G6 | Em7 | Fmaj7 | E7 | Am6 | Am6 | Cmaj7 | Cmaj7 | G6 | Em7 | Fmaj7 | Dm6 | E7 | E7 | Cmaj7 | Cmaj7 | G6 | Em7 | Fmaj7 | E7 | Am6 | Am6"), pickup=True),
 dict(name='Deck the Halls', bpm=116, beats=4, form='A', lead=['vibes', 'piano'], solo=['guitar', 'vibes'], A=("C5:1.5 Bb4:.5 A4:1 G4:1 | F4:1 G4:1 A4:1 F4:1 | G4:.5 A4:.5 Bb4:.5 G4:.5 A4:1.5 G4:.5 | F4:1 E4:1 F4:2 | C5:1.5 Bb4:.5 A4:1 G4:1 | F4:1 G4:1 A4:1 F4:1 | G4:.5 A4:.5 Bb4:.5 G4:.5 A4:1.5 G4:.5 | F4:1 E4:1 F4:2 | G4:1.5 A4:.5 Bb4:1 G4:1 | A4:1.5 Bb4:.5 C5:1 G4:1 | A4:.5 B4:.5 C5:1 D5:.5 E5:.5 F5:1 | E5:1 D5:1 C5:2 | C5:1.5 Bb4:.5 A4:1 G4:1 | F4:1 G4:1 A4:1 F4:1 | D5:.5 D5:.5 D5:.5 D5:.5 C5:1.5 Bb4:.5 | A4:1 G4:1 F4:2", "Fmaj7 | Dm7 | Gm7 C7 | C7 F6 | Fmaj7 | Dm7 | Gm7 C7 | C7 F6 | Gm7 C7 | Fmaj7 | Am7 Dm7 | G7 C7 | Fmaj7 | Dm7 | Bbmaj7 F6 | C7 F6")),
]
PROG = dict(piano=(0, 0), comp=(0, 0), vibes=(0, 11), guitar=(0, 26), bass=(0, 32), drums=(128, 40)); ev = {k: [] for k in PROG}
def add(st, t, d, n, vel): ev[st].append((max(0, t), max(.05, d), int(n), int(max(1, min(127, vel)))))

def parse(sec, beats):
    mel, ch = [], []; bars = [b.split() for b in sec[0].split('|')]; cb = [b.split() for b in sec[1].split('|')]; assert len(bars) == len(cb), (len(bars), len(cb))
    for i, b in enumerate(bars):
        t = 0
        for x in b:
            p, d = x.split(':'); d = float(d)
            if p != 'r': mel.append((i * beats + t, d, nn(p)))
            t += d
        assert abs(t - beats) < 1e-6, (i, t, b); c = [chord(q) for q in cb[i]]; ch.append([c[0], c[0] if len(c) == 1 else c[1]])
    return mel, ch, len(bars)

def clamp_near(pc, ref, lo, hi):
    c = [n for n in range(lo, hi + 1) if n % 12 == pc % 12]; return min(c, key=lambda n: abs(n - ref))

def tune(T, t0):
    bt, sp = T['beats'], 60 / T['bpm']; swing = .64 if bt == 4 else .61; mel, chs = [], []; off = 0
    for i, s in enumerate(T['form']):
        m, c, n = parse(T[s], bt)
        if T.get('pickup') and i: # sections that open on a pickup overlap the bar before
            m = [(a - bt, d, p) for a, d, p in m]; c = c[1:]; n -= 1
        mel += [(a + off * bt, d, p) for a, d, p in m]; chs += c; off += n
    mel.sort(); clean = []
    for i, (a, d, p) in enumerate(mel): clean.append((a, min(d, mel[i + 1][0] - a) if i + 1 < len(mel) else d, p))
    mel = clean; NB = len(chs); half = bt / 2 if bt == 4 else 2
    def sec(b): w = int(b + 1e-6); f = b - w; f = f / .5 * swing if f <= .5 else swing + (f - .5) / .5 * (1 - swing); return t0 + (w + f) * sp
    plan = [('lead', T['lead'][0])] + [('solo', s) for s in T['solo']] + [('lead', T['lead'][-1])]; state = dict(v=None, b=36, l=72); g0 = 0
    intro = 4; seq = [('intro', None, chs[-1:] and [chs[-2], chs[-1]] * 2)] + [(k, w, chs) for k, w in plan] + [('outro', None, [chs[-1], chs[-1]])]; chart = [c for _, _, cs in seq for c in cs]; total = len(chart); bar = 0
    at = lambda b, x: chart[min(b, total - 1)][0 if x < half else 1]
    for kind, who, cs in seq:
        n = len(cs)
        if kind == 'lead':
            for a, d, p in mel:
                last = who == plan[-1][1] and bar > 8; up = 12 if who in ('vibes', 'piano') and max(m[2] for m in mel) < 75 else 0; push = -.5 if d >= 1.5 and a % bt == 0 and a > 0 and R.random() < .16 and last else 0
                s = sec(bar * bt + a + push) + R.gauss(.012, .008); e = sec(bar * bt + a + d * .93); add(who, s, e - s, p + up, 78 + 8 * (a % bt == 0) + R.gauss(0, 5))
                if d >= 1 and R.random() < .16: add(who, s - .055, .06, p + up - 1, 50)      # grace note
                if d >= 2 and who == 'piano': # two-note harmony under long notes
                    r, q = at(bar + int(a // bt), a % bt); below = [x for x in range(p + up - 10, p + up - 2) if (x - r) % 12 in Q[q][1]]
                    if below: add(who, s + .01, e - s, below[-1], 56)
        elif kind == 'solo':
            x = 0.; hi, lo = (88, 65) if who != 'guitar' else (79, 57); cur = R.choice(range(lo + 6, hi - 6)); dr = 1
            while x < n * bt - 1:
                ln = R.choice([bt * 2 - 1.5, bt * 2 - 1, bt - .5, bt * 2 - 2]); end = min(x + ln, n * bt - .5); dr = -1 if cur > (hi + lo) / 2 else 1
                while x < end:
                    r, q = at(bar + int(x // bt), x % bt); strong = x % 1 == 0; pool = Q[q][1] if strong else Q[q][2]; cand = [k for k in range(lo, hi + 1) if (k - r) % 12 in pool and k != cur and 0 < abs(k - cur) <= (5 if strong else 3)] or [k for k in range(lo, hi + 1) if (k - r) % 12 in pool]
                    if R.random() < .16: dr = -dr
                    if cur > hi - 3: dr = -1
                    if cur < lo + 3: dr = 1
                    cur = min(cand, key=lambda k: abs(k - (cur + dr * R.choice([1, 2, 2, 3, 4]))) + R.random() * .8)
                    d = R.choices([.5, 1, 1.5], [.72, .22, .06])[0] if bt == 4 or T['bpm'] < 95 else R.choices([.5, 1, 2], [.5, .42, .08])[0]; d = d if strong or d == .5 else .5; d = min(d, max(.5, end - x)); s = sec(bar * bt + x) + R.gauss(.014, .009); add(who, s, sec(bar * bt + x + d) - s - .02, cur, 66 + (7 if not strong else 0) + R.gauss(0, 7)); x += d
                x = np.ceil((x + R.choice([1, 1.5, 2])) * 2) / 2
        for b in range(n):
            B = bar + b; nxt = chart[min(B + 1, total - 1)][0]
            for h in (0, 1): # comping
                if h and cs[b][0] == cs[b][1] and (bt == 3 or R.random() < .55): continue
                r, q = cs[b][h]; best = None
                for inv in range(4):
                    for o in (36, 48, 60):
                        V = [r + o + k for k in Q[q][0]]; V = sorted(V[inv:] + [k + 12 for k in V[:inv]])
                        if 50 <= V[0] and V[-1] <= 70: c = sum(abs(a - c2) for a, c2 in zip(V, state['v'])) if state['v'] else abs(np.mean(V) - 60); best = min(best or (1e9, None), (c, V))
                V = best[1] if best else [50 + (r + k - 50) % 12 for k in Q[q][0]]; state['v'] = sorted(V)
                xs = [(0, bt * .9)] if T['bpm'] < 95 or kind == 'outro' else R.choice([[(0, 1.4)], [(0, .9), (1.5, .4)], [(.5, 1.2)], [(1, .8)]]) if bt == 3 or cs[b][0] == cs[b][1] else R.choice([[(0, 1.4)], [(.5, 1.0)], [(0, .7), (1.5, .4)]])
                for a, d in xs:
                    a2 = a + h * half
                    if a2 >= bt: continue
                    s = sec(B * bt + a2) + R.gauss(.008, .006); vel = (44 if kind == 'lead' else 48) + R.gauss(0, 4); roll = .018 if T['bpm'] < 95 else .004
                    for i, k in enumerate(state['v']): add('comp', s + i * roll, sec(B * bt + min(bt, a2 + d)) - s, k, vel + (3 if i == 3 else 0))
            for x in range(bt): # bass
                r, q = at(B, x); ct = Q[q][1]
                if kind == 'outro': 
                    if x == 0: add('bass', sec(B * bt), sp * bt * .95, clamp_near(r, 34, 28, 43), 84)
                    continue
                if T['bpm'] < 95 or (kind in ('intro',)) or (kind == 'lead' and who == plan[0][1] and bar < 8 and bt == 4): # two-feel
                    if x in (0, 2): k = clamp_near(r if x == 0 or at(B, 0) != at(B, x) else r + ct[2], state['b'], 28, 45); state['b'] = k; add('bass', sec(B * bt + x) + R.gauss(.004, .004), sp * (1.8 if x == 0 else .9), k, 88 + R.gauss(0, 4))
                    continue
                if x == 0 or (at(B, x) != at(B, x - 1)): k = clamp_near(r, state['b'], 28, 46)
                elif x == bt - 1: tgt = clamp_near(nxt[0], state['b'], 28, 46); k = tgt + R.choice([-1, 1, -1, 2 if (tgt + 2 - r) % 12 in Q[q][2] else 1]); k = k if k != state['b'] else tgt + 1
                else: c = [j for j in range(28, 48) if (j - r) % 12 in ct and j != state['b'] and abs(j - state['b']) <= 6] or [clamp_near(r + 7, state['b'], 28, 46)]; k = R.choice(c)
                state['b'] = max(28, k); add('bass', sec(B * bt + x) + R.gauss(.003, .004), sp * .92, state['b'], 88 + 5 * (x == 0) + R.gauss(0, 4))
            if kind != 'outro': # brushes
                for x in range(bt):
                    s = sec(B * bt + x); add('drums', s, sp * .9, 40 if x % 2 == 0 or bt == 3 else 38, 40 + 9 * (x % 2 if bt == 4 else x == 0) + R.gauss(0, 3)); 
                    if (bt == 4 and x % 2) or (bt == 3 and x == 1): add('drums', s, .1, 44, 46)
                    if kind == 'solo' or T['bpm'] > 100: add('drums', s, .3, 51, 38 + R.gauss(0, 4)); (x % 2 or (bt == 3 and x == 1)) and add('drums', sec(B * bt + x + .5), .2, 51, 30 + R.gauss(0, 4))
                    if x == 0: add('drums', s, .2, 36, 34)
                if b % 8 == 7 and kind != 'intro' and R.random() < .7: [add('drums', sec(B * bt + bt - 1 + i * .5), .2, 38, 44 + 6 * i) for i in (0, 1)]
            elif b == 0: add('drums', sec(B * bt), 3, 51, 48)
        if kind == 'outro': r, q = cs[0][0]; [add('vibes', sec(bar * bt) + .12 * i, sp * bt * 1.9, 72 + (r + k) % 12 + 12 * (i > 2), 50) for i, k in enumerate(Q[q][0])]
        bar += n
    return sec(total * bt)

def vlq(n): o = [n & 127]; n >>= 7
def varlen(n):
    o = [n & 127]; n >>= 7
    while n: o.append((n & 127) | 128); n >>= 7
    return bytes(reversed(o))
def midi(st, path):
    TPS = 960; bank, pr = PROG[st]; ch = 9 if bank == 128 else 0; E = [(0, 0, bytes([0xC0 | ch, pr]))]
    for t, d, n, vl in ev[st]: E += [(int(t * TPS), 2, bytes([0x90 | ch, n, vl])), (int((t + d) * TPS), 1, bytes([0x80 | ch, n, 0]))]
    E.sort(key=lambda e: e[:2]); out, p = b'\x00\xff\x51\x03' + (1000000).to_bytes(3, 'big'), 0
    for t, _, m in E: out += varlen(t - p) + m; p = t
    out += b'\x00\xff\x2f\x00'; open(path, 'wb').write(b'MThd' + struct.pack('>IHHH', 6, 0, 1, TPS) + b'MTrk' + struct.pack('>I', len(out)) + out)

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); t, marks = 1.0, []
    for T in TUNES: marks.append((round(t, 2), T['name'])); t = tune(T, t) + 2.4
    dur = t + 2; stems = list(ev)
    def ren(s): midi(s, f'{out}/{s}.mid'); subprocess.run(['fluidsynth', '-ni', '-q', '-R', '0', '-C', '0', '-g', '0.6', '-r', str(SR), '-O', 'float', '-F', f'{out}/{s}.wav', SF, f'{out}/{s}.mid'], check=True, capture_output=True); return wavfile.read(f'{out}/{s}.wav')[1].astype('f4')
    with ThreadPoolExecutor(4) as ex: W = dict(zip(stems, ex.map(ren, stems)))
    N = int(dur * SR); flt = lambda x, f, k: sosfilt(butter(2, f, k, fs=SR, output='sos'), x, axis=0); gain = dict(piano=1.0, comp=.8, vibes=.62, guitar=.95, bass=1.05, drums=.75); pan = dict(piano=-.12, comp=-.2, vibes=.28, guitar=.3, bass=0, drums=.1); send = dict(piano=.2, comp=.2, vibes=.26, guitar=.22, bass=.05, drums=.13)
    dry, wet, lv = np.zeros((N, 2), 'f4'), np.zeros((N, 2), 'f4'), {}
    for s, x in W.items():
        x = x[:N]; x = np.pad(x, ((0, N - len(x)), (0, 0))); x = flt(x, 7500 if s != 'drums' else 9500, 'low'); x = flt(x, 38 if s == 'bass' else 110, 'high'); x = x * gain[s] * np.array([1 - max(0, pan[s]), 1 + min(0, pan[s])], 'f4'); lv[s] = round(float(20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)), 1); dry += x; wet += x * send[s]
    g = np.random.default_rng(3); n = int(1.9 * SR); tt = np.arange(n) / SR; ir = g.standard_normal((n, 2)) * np.exp(-tt * 4.2)[:, None] * np.minimum(1, tt / .012)[:, None]; ir = flt(ir, 4200, 'low'); ir /= np.sqrt((ir ** 2).sum(0)); w = np.stack([fftconvolve(wet[:, c], ir[:, c])[:N] for c in (0, 1)], 1); mix = dry + w * 1.1
    mix = np.tanh(mix / np.abs(mix).max() * 1.3) * .8; wavfile.write(f'{out}/jazz.wav', SR, mix.astype('f4')); json.dump(dict(duration=dur, tracks=marks), open(f'{out}/tracks.json', 'w'), indent=1); print(round(dur), marks, lv)
