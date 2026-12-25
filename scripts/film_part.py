#!/usr/bin/env python3
"""The film on several machines, with little to carry between them. Works on top of make_film.py and leaves it as it is.

film_part.py check                                    a short code for programs and data; it must be the same on every machine, or the parts will not fit together
film_part.py plan  n   [make_film options]            how the film is divided, in hours of work
film_part.py run   i/n [make_film options]            everything for part i of n, up to its finished pieces of video; stop and start again as you like
film_part.py pack  i/n --out DIR [options]            what the last machine needs of it: pieces of video, a few pictures, and the notes about all the rest
                       --so-far                       the same for what is finished by now, into the same DIR again and again; a new machine can take it with 'take' and go on
film_part.py take  DIR ... [make_film options]        puts packed parts into the work folder, nothing more
film_part.py join  DIR ... [make_film options]        on the last machine: takes the packed parts, makes the pieces that need two of them, the sound and the video

make_film.py --part cuts in the middle of things, so sleigh pictures near every cut wait until all parts are together. Here the cuts lie between two pieces of video
(the 'clip' setting), and each machine makes all it needs itself, at the price of a few key pictures and one light that two machines make.
Every machine needs the same commit, the same data in build/ and the same --set options."""
import sys, os, json, shutil, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import make_film as M
FILM = next(c for c in vars(M).values() if isinstance(c, type) and hasattr(c, 'choose') and hasattr(c, 'want'))
def fold(s, f): return f if f < s.R.N else s.R.R + (f - s.R.R) % s.R.L      # later rounds of the resting loop belong to the first
def pieces(s):
    """[(first frame, end, clips)] along the film; the clip that dissolves from the end into the beginning is left for join"""
    d = collections.OrderedDict(); w = os.environ.get('FILM_WINDOW'); w = [round(float(v) * M.FPS) for v in w.split('-')] if w else (0, s.R.N)      # FILM_WINDOW=a-b: only these seconds, for tests
    for c in s.clips:
        if c is not s.back: a, b = fold(s, c.F[0]), fold(s, c.F[-1]) + 1; a >= w[0] and b <= w[1] and d.setdefault((a, b), []).append(c)
    return [(a, b, c) for (a, b), c in sorted(d.items())]
def above(items):
    T, todo = {}, list(items)
    while todo:
        i = todo.pop()
        if id(i) not in T: T[id(i)] = i; todo += i.up
    return T
REAL = dict(town=.7, light0=.6, light=1.5, keys=.855, layers=.54, frames=.56)      # measured at 1920x1080 on 4 cores with nothing beside it, against make_film's first guess, which counts what runs beside it: 285 s a key, 12.5 s a sleigh picture, 2.9 s a frame
def secs(s, i): return s.st.model(i.kind) * i.weight * REAL.get(i.kind, 1)
def divide(s, n):
    P = pieces(s); assert len(P) >= n, f'only {len(P)} pieces of video for {n} parts'; seen, cost = set(), []
    for a, b, c in P: t = [i for k, i in above(c).items() if k not in seen]; seen |= {id(i) for i in t}; cost.append(sum(secs(s, i) for i in t))
    out, i, left = [], 0, sum(cost)
    for j in range(n):      # equal shares; what one part gets too much or too little is spread over the ones that follow
        want = left / (n - j); k, v = i, 0.
        while k < len(P) - (n - j - 1) and (k == i or v + cost[k] / 2 < want or j == n - 1): v += cost[k]; k += 1
        out.append((P[i:k], v)); left -= v; i = k
    return out
def part(s, p):
    i, n = map(int, p.split('/')); assert 1 <= i <= n; return above([c for _, _, q in divide(s, n)[i - 1][0] for c in q])
def chooser(p):
    def choose(s, *_):
        if p: T = part(s, p); s.targets = set(T) | {id(j) for j in s.joins if all(id(u) in T for u in j.up)}
        elif not os.environ.get('FILM_WINDOW'):
            gone = [c for c in s.clips if c is not s.back and not c.side]
            if gone and not os.environ.get('MAKE_THE_REST'): [print(f'MISSING piece of video {c.name}: film seconds {fold(s, c.F[0]) / M.FPS:.1f} to {(fold(s, c.F[-1]) + 1) / M.FPS:.1f}') for c in gone]; sys.exit(f'{len(gone)} pieces are missing, so a part is missing or not complete. Take that part too, or set MAKE_THE_REST=1 to make them here (hours of work).')
        else: s.targets = set(above([c for _, _, q in pieces(s) for c in q]))
    return choose
def plan(s, n):
    for j, (P, v) in enumerate(divide(s, n)): T = above([c for _, _, q in P for c in q]); k = collections.Counter(i.kind for i in T.values()); print(f"part {j + 1}/{n}  {P[0][0] / M.FPS:6.1f} to {P[-1][1] / M.FPS:6.1f} s  about {sum(secs(s, i) for i in T.values()) / 3600:4.1f} h  " + ', '.join(f'{k[q]} {q}' for q in ('town', 'light', 'keys', 'layers', 'chairs', 'frames', 'clips')))
def pack(s, p, out, sofar=False):
    T = part(s, p); need = {id(s.frames[f]) for f in s.back.F}; need |= {id(s.frames[f]) for f in shown(s)}; gap = [i for i in T.values() if not i.side]; assert sofar or not gap, f'{len(gap)} things are still missing, for example {gap[0].kind} {gap[0].name}: run this part first'; mb = collections.Counter(); W = s.st.work
    assert sofar or not os.path.exists(out) or not os.listdir(out) or os.path.exists(out + '/check.json'), f'{out} is not empty'; os.makedirs(f'{out}/deps', exist_ok=True); code = check(False); old = M.read_json(out + '/check.json') or code
    if old != code: print(f'{out} held a pack of an earlier version: packed anew'); shutil.rmtree(out); os.makedirs(f'{out}/deps')
    M.write_json(out + '/check.json', code); open(out + '/.gitignore', 'w').write('!*\n')      # the repository ignores *.mp4: without this, git leaves the video out and says nothing
    [shutil.copy2(f'{W}/deps/{q}', f'{out}/deps/{q}') for q in os.listdir(W + '/deps')]; shutil.copy2(W + '/state/settings.json', out + '/settings.json')
    for i in [i for i in T.values() if i.side] + [j for j in s.joins if j.side]:
        whole = i.kind in ('clips', 'joins', 'life', 'crest') or id(i) in need; side = dict(i.side) if whole else dict(i.side, thrown=True); os.makedirs(f'{out}/{i.kind}', exist_ok=True); q = os.path.basename(i.base)
        for e in side['files'] if whole else (): t = f'{out}/{i.kind}/{q}{e}'; os.path.exists(t) and os.path.getsize(t) == os.path.getsize(i.base + e) or shutil.copy2(i.base + e, t); mb[i.kind] += os.path.getsize(i.base + e) / 1e6
        M.write_json(f'{out}/{i.kind}/{q}.json', side); mb['notes'] += os.path.getsize(f'{out}/{i.kind}/{q}.json') / 1e6
    big = max((os.path.getsize(f'{r}/{f}'), f) for r, _, F in os.walk(out) for f in F); print(f"packed part {p}: {sum(mb.values()):.1f} MB  " + ', '.join(f'{k} {v:.1f}' for k, v in mb.items()) + f'; largest file {big[1]} {big[0] / 1e6:.1f} MB')
    c = [i for i in T.values() if i.kind == 'clips']; print(f"pieces of video: {sum(bool(i.side) for i in c)} of {len(c)}" + ('' if not gap else f'; {len(gap)} things still to be made'))
def check(say=True):
    """Byte for byte, as make_film.py looks at them (data_fingerprint.py forgives another order of the same houses, make_film.py does not)"""
    r = os.path.dirname(HERE); q = {}
    for name, top in (('programs', 'blender'), ('town', 'build/steamboat'), ('assets', 'build/assets')):
        F = sorted(os.path.relpath(os.path.join(d, f), r) for d, _, fs in os.walk(f'{r}/{top}', followlinks=True) for f in fs if '/sounds' not in d and '__pycache__' not in d and not f.endswith(('.part', '.blend1', '.pyc', '.so'))); q[name] = M.h([(f, M.filehash(f'{r}/{f}')) for f in F]); say and print(f'{name:9s} {len(F):4d} files  {q[name]}')
    q['all'] = M.h(q, M.filehash(HERE + '/make_film.py'))
    if not say: return q
    print('all      ', q['all'])
    c = dict(l.split(':', 1) for l in open('/proc/cpuinfo').read().split('\n\n')[0].splitlines() if ':' in l); c = {k.strip(): v.strip() for k, v in c.items()}
    print(f"only to know: {c.get('model name', 'unknown processor')}, {os.cpu_count()} cores, {'with' if 'avx512f' in c.get('flags', '').split() else 'without'} AVX-512 (another processor may round the last digit differently)")
def shown(s):
    """Frames that the last look at the finished video compares with"""
    X = round(s.cfg['fade'] * M.FPS); r, L = s.R.R, s.R.L; P = [0, X + (r - X) // 2, r, r + L * (s.loops > 1), r + s.loops * L + X // 2, r + s.loops * L + X, s.total - 1]; return {f for n in P if X <= n or n == 0 for f in s.shown(n, X)}
def main():
    a = sys.argv[1:]; c = a.pop(0) if a else ''
    if c == 'check': check()
    elif c == 'plan': n = int(a.pop(0)); sys.argv = ['make_film.py', 'plan', *a]; M.status = lambda f, *_: plan(f, n); M.main()
    elif c == 'run': p = a.pop(0); FILM.choose = chooser(p); sys.argv = ['make_film.py', 'run', '--only', '0-1', *a]; M.main()      # --only: no video at the end
    elif c == 'pack': p = a.pop(0); k = a.index('--out'); out = a[k + 1]; del a[k:k + 2]; far = '--so-far' in a; far and a.remove('--so-far'); sys.argv = ['make_film.py', 'plan', *a]; M.status = lambda f, *_: pack(f, p, out, far); M.main()
    elif c in ('join', 'take'):
        D = []
        while a and not a[0].startswith('--'): D.append(a.pop(0))
        w = a[a.index('--work') + 1] if '--work' in a else HERE + '/../build/film'; q = [json.load(open(d + '/settings.json')) for d in D]; assert all(v == q[0] for v in q), 'the parts were made with different settings'; k = [M.read_json(d + '/check.json') for d in D];
        ok = set(filter(None, os.environ.get('FILM_CODES', '').split(',')))      # FILM_CODES=code,code: versions of the programs of which it is proven that only listed pictures differ; what is out of date is found by the fingerprints and made again
        assert all(k) and all({c: v[c] for c in ('town', 'assets')} == {c: k[0][c] for c in ('town', 'assets')} for v in k) and (all(v == k[0] for v in k) or all(v['all'] in ok for v in k)), 'the parts were made with different programs or data: ' + ', '.join(f"{d} {(v or {}).get('all')}" for d, v in zip(D, k)); os.makedirs(w + '/state', exist_ok=True); M.write_json(w + '/state/settings.json', q[0])
        sys.argv = ['make_film.py', 'merge', *D, '--work', w] + (['--project', a[a.index('--project') + 1]] if '--project' in a else []); M.main()
        if c == 'take': return
        FILM.choose = chooser(None); sys.argv = ['make_film.py', 'run', *(['--only', '0-1'] if os.environ.get('FILM_WINDOW') else []), *a]; M.main()
    else: sys.exit(__doc__)
if __name__ == '__main__': main()
