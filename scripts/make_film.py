#!/usr/bin/env python3
"""One command from the scene to the finished video. Stop it whenever you like (Ctrl-C, kill, power cut) and give it again: it goes on where it was.

make_film.py plan                the stretches, key pictures and expected hours; renders nothing
make_film.py run                 makes everything that is missing, then the video build/steamboat.mp4
make_film.py status              what is done, what is left, how long that takes at the measured pace; may be asked while run is working
make_film.py verify              reads every finished file again and throws out damaged ones (run also notices files that changed)
make_film.py merge DIR ...       takes finished items from other machines' work folders (copying those folders over this one does the same)
make_film.py clean               deletes results that the present scene and settings no longer use
make_film.py selftest DIR [step] a toy film of a few seconds through the whole chain, with kills, a changed module and a damaged file

  --alone          this machine is ours: Blender keeps the render lock as long as it likes (otherwise under 5 minutes a turn)
  --part i/n       only part i of n of the work; every machine needs the same files and settings. Copy the work folders together, then run once more
  --only a-b       only the film between seconds a and b, without the video at the end
  --work DIR       default build/film
  --set k=v ...    settings, remembered in the work folder; see DEFAULTS below. A changed setting redoes only what it touches

Stages: town (one stretch's scene) > keys (pictures of the still town) and light (what lights the sleigh, light0 raw, light baked) > layers (the sleigh)
> frames (combined, snow, colour) > joins (measured difference where two stretches meet) and clips > audio > video. Every result is WORK/stage/name.FINGERPRINT.*
with a .json written last. The fingerprint covers the code, scene modules, route, settings and results it came from, so an unfinished, stale or damaged
file is never taken for a good one, and a change redoes what depends on it and nothing else."""
import sys, os, json, time, math, hashlib, ast, io, re, tokenize, signal, subprocess, fcntl, threading, shutil, argparse, base64, socket, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); FPS = 24
DEFAULTS = dict(
    size='1280x720', key_scale=2., key_spp=4, key_spacing=2., still_passes=8,      # still_passes: a picture that stands on screen for long is the mean of this many renders
    layer_spp=16, light_spacing=20., overlap=2, max_full=26, full_px=390., max_keys=120,  # overlap: key intervals shared by two stretches; full_px: a front larger than this (pixels at 1280 wide) is built in full detail
    fstop=3.2, shutter=.5, rides=4, every=3600., fade=5., crf=18, preset='slow', music='build/music/set.flac', clip=240)
BIG_LOCK = os.environ.get('FILM_BIG_LOCK', '/tmp/blender-render.lock'); TURN = 270; HARD = 292; SMALL_TURN = 230
STAGES = 'hero town light0 light keys layers frames joins clips audio video'.split(); LANE = dict(hero='small', town='big', light0='big', keys='big', light='small', layers='small')

# ---------- fingerprints ----------
def h(*a): return hashlib.blake2b(json.dumps(a, sort_keys=True, separators=(',', ':'), default=str).encode(), digest_size=6).hexdigest()
def rd(a, n=5):
    """Numbers rounded for a fingerprint, so that the last bits of another machine's arithmetic do not matter"""
    import numpy as np; return (np.round(np.asarray(a, float), n) + 0.).tolist()
def filehash(p):
    with open(p, 'rb') as f: return hashlib.file_digest(f, lambda: hashlib.blake2b(digest_size=12)).hexdigest()
def tokens(text):
    """The program text without comments, documentation and blank lines"""
    out, start = [], True
    for t in tokenize.generate_tokens(io.StringIO(text).readline):
        if t.type in (tokenize.COMMENT, tokenize.NL): continue
        if t.type == tokenize.STRING and start: continue
        start = t.type in (tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT); out.append(('<%d>' % t.type) if start else t.string)
    return ' '.join(out)
class Code:
    """Fingerprints of program parts. whole(): modules with everything they import from this project; part(): only the named functions of a module and what they use in it."""
    def __init__(s, root): s.root = root; s.dirs = [root + '/blender', root + '/scripts']; s.m = {}
    def path(s, mod): return next((p for d in s.dirs for p in (f"{d}/{mod.replace('.', '/')}.py",) if os.path.exists(p)), None)
    def load(s, mod):
        if mod not in s.m:
            text = open(s.path(mod), encoding='utf8').read(); L = text.splitlines(keepends=True); T = ast.parse(text); st = []
            for n in T.body:      # several short statements may share a line: cut exactly
                a = min([n.lineno] + [d.lineno for d in getattr(n, 'decorator_list', [])]); seg = '\n'.join(L[a - 1:n.end_lineno]) if isinstance(n, (ast.FunctionDef, ast.ClassDef)) else ast.get_source_segment(text, n)
                names = {n.name} if isinstance(n, (ast.FunctionDef, ast.ClassDef)) else {q.id for q in ast.walk(n) if isinstance(q, ast.Name) and isinstance(q.ctx, ast.Store)} if isinstance(n, ast.Assign) and all(isinstance(q, (ast.Name, ast.Tuple)) for q in n.targets) else None
                main = isinstance(n, ast.If) and '__name__' in ast.dump(n.test); doc = isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)
                if not main and not doc: st.append((names, {q.id for q in ast.walk(n) if isinstance(q, ast.Name)} | {q.attr for q in ast.walk(n) if isinstance(q, ast.Attribute)}, n, seg))
            s.m[mod] = text, st
        return s.m[mod]
    def imports(s, nodes):
        out = set()
        for n in nodes:
            for q in ast.walk(n):
                if isinstance(q, ast.Import): out |= {a.name for a in q.names}
                elif isinstance(q, ast.ImportFrom) and q.module: out |= {q.module} | {f'{q.module}.{a.name}' for a in q.names}
        return {m for m in out if s.path(m)}
    def closure(s, mods, skip=('journey',)):
        todo, got = set(mods), set()
        while todo:
            m = todo.pop()
            if m in got or m in skip: continue
            got.add(m); todo |= s.imports([n for _, _, n, _ in s.load(m)[1]])
        return got
    def whole(s, mods, skip=('journey',)): return {m: h(tokens(s.load(m)[0])) for m in sorted(s.closure(mods, skip))}
    def pick(s, mod, roots):
        st = s.load(mod)[1]; use, want, had = [], set(roots), None
        missing = set(roots) - {n for names, *_ in st for n in names or ()}; assert not missing, f'{mod}.py no longer has {missing}: make_film.py must be adapted'
        while had != len(use):
            had = len(use); use = [q for q in st if q[0] is None and not isinstance(q[2], (ast.Import, ast.ImportFrom)) or q[0] and q[0] & want]; want |= {x for q in use for x in q[1]}
        return use
    def part(s, mod, roots): return h([tokens(q[3] + '\n') for q in s.pick(mod, roots)])
    def const(s, mod, name):
        """A table or list written out in a module, read without running the module"""
        for names, _, n, seg in s.load(mod)[1]:
            if names and name in names: ns = {'__builtins__': {}}; exec(seg, ns); return ns[name]
    def dictkeys(s, mod, name): return [ast.literal_eval(k) for names, _, n, _ in s.load(mod)[1] if names and name in names and isinstance(n.value, ast.Dict) for k in n.value.keys]
    def uses(s, mods, of='journey'):
        """Which names of the route the scene modules look at"""
        out = set()
        for m in mods:
            for _, _, n, _ in s.load(m)[1]:
                al = {a.asname or a.name for q in ast.walk(n) if isinstance(q, ast.Import) for a in q.names if a.name == of}
                s.alias = getattr(s, 'alias', set()) | al
            out |= {q.attr for _, _, n, _ in s.load(m)[1] for q in ast.walk(n) if isinstance(q, ast.Attribute) and isinstance(q.value, ast.Name) and q.value.id in ('J', 'journey')} if of in s.imports([n for _, _, n, _ in s.load(m)[1]]) else set()
        return out
class Data:
    """Hashes of pictures, models, map data; remembered as long as size and date stay the same."""
    def __init__(s, root, work): s.root, s.f = root, f'{work}/state/data.json'; s.c = read_json(s.f) or {}
    def __call__(s, rel):
        p = f'{s.root}/{rel}'
        if os.path.isdir(p): return h(sorted((q, s(f'{rel}/{q}')) for q in os.listdir(p) if not q.endswith(('.blend1', '.pyc'))))
        try: st = os.stat(p)
        except OSError: return 'missing'
        k = [st.st_size, st.st_mtime_ns]
        if s.c.get(rel, [0, 0, 0])[:2] != k: s.c[rel] = k + [filehash(p)]; os.path.isdir(os.path.dirname(s.f)) and write_json(s.f, s.c)
        return s.c[rel][2]
def read_json(p):
    try: return json.load(open(p))
    except (OSError, ValueError): return None
def write_json(p, x):
    t = f'{p}.{os.getpid()}.part'; open(t, 'w').write(json.dumps(x, default=float)); os.replace(t, p)

# ---------- items: one finished thing each ----------
class Item:
    """parts: what it is made with. up: the items it is made from. Its fingerprint exists once those are finished; its id is what later items see."""
    def __init__(s, st, kind, name, parts, up=(), **par): s.st, s.kind, s.name, s.parts, s.up, s.par = st, kind, name, parts, [u for u in up if u], par; s._fp = s._side = None; s.weight = 1.
    @property
    def fp(s):
        if s._fp is None:
            ids = [u.id for u in s.up]
            if None not in ids: s._fp = s.make_fp(ids)
        return s._fp
    def make_fp(s, ids): return h(s.kind, s.parts, ids)
    @property
    def base(s): return f'{s.st.work}/{s.kind}/{s.name}.{s.fp}'
    @property
    def side(s):
        if s._side is None and s.fp: s._side = s.st.check(s.kind, f'{s.name}.{s.fp}')
        return s._side
    @property
    def done(s): return s.side is not None
    @property
    def id(s): return s.side and s.side['id']
    def job(s): return dict(kind=s.kind, name=s.name, fp=s.fp, base=s.base, est=s.est(), **{k: v() if callable(v) else v for k, v in s.par.items()})
    def est(s): return s.st.model(s.kind) * s.weight * s.st.pace.get(s.kind, 1.)
class Scene(Item):
    """An item made by scene programs, which open data files nobody lists. The first build notes them; from then on they belong to the fingerprint."""
    @property
    def fp0(s): return h(s.kind, s.parts)
    def make_fp(s, ids): d = read_json(f'{s.st.work}/deps/{s.kind}-{s.fp0}.json'); return d and h(s.fp0, [(f, s.st.data(f)) for f in d['files']])
    @property
    def have(s): return s.done and os.path.exists(s.base + '.blend') and s.st.good(s.kind, f'{s.name}.{s.fp}', s.side)      # the scene file may have been deleted to save space
class Store:
    def __init__(s, root, work, read_only=False): s.root, s.work, s.ro = root, work, read_only; s.seen = read_json(f'{work}/state/seen.json') or {}; s.pace = {}; s.set = {}; s.data = Data(root, work); s.dirty = False
    def good(s, kind, stem, side, deep=False, gone_ok=False):
        for ext, (size, hsh, mt) in side['files'].items():
            p = f'{s.work}/{kind}/{stem}{ext}'
            try: q = os.stat(p)
            except OSError:
                if gone_ok: continue
                return False
            if q.st_size != size: return False
            rel = f'{kind}/{stem}{ext}'
            if deep or q.st_mtime_ns != mt and s.seen.get(rel) != q.st_mtime_ns:
                if filehash(p) != hsh: return False
                s.seen[rel] = q.st_mtime_ns; s.dirty = True
        return True
    def check(s, kind, stem, deep=False):
        side = read_json(f'{s.work}/{kind}/{stem}.json')
        if side and 'id' in side and s.good(kind, stem, side, deep, kind == 'town'): return side
        if side is not None and not s.ro: print('  damaged, will be made again:', f'{kind}/{stem}', flush=True); s.drop(kind, stem)
    def drop(s, kind, stem):
        for e in ['.json'] + [f[len(stem):] for f in os.listdir(f'{s.work}/{kind}') if f.startswith(stem) and f != stem + '.json']:
            try: os.remove(f'{s.work}/{kind}/{stem}{e}')
            except OSError: pass
    def save(s):
        if s.dirty and not s.ro: write_json(f'{s.work}/state/seen.json', s.seen); s.dirty = False
    def model(s, kind):
        """Seconds for one item before anything was measured here. The render times are from 4 cores that other jobs were using too."""
        W, H = s.size; px = W * H / 921600; k = px * s.set['key_scale'] ** 2 * s.set['key_spp'] / 16
        return dict(hero=60, town=140, light0=60, light=8, keys=25 + 90 * k, layers=5 + 5.8 * px * s.set['layer_spp'] / 16, frames=6. * px, joins=5, clips=30 * px * s.set['clip'] / 240, audio=240, video=120)[kind]
    def learn(s, items):
        """Real seconds replace the model, stage by stage"""
        for k in STAGES:
            r = [i.side['secs'] / max(s.model(k) * i.weight, 1e-6) for i in items if i.kind == k and i._side and i.side.get('secs')]
            if r: r = sorted(r[-80:]); s.pace[k] = r[len(r) // 2]

# ---------- the plan ----------
class Route:
    """Everything the film needs to know about the journey, once per frame"""
    def __init__(s, st, code):
        import numpy as np; sys.path[:0] = [d for d in code.dirs if d not in sys.path]; import journey as J, keys
        s.J, s.keys = J, keys; s.R = round(J.LOOP[0] * FPS); s.L = round((J.LOOP[1] - J.LOOP[0]) * FPS); s.N = s.R + s.L
        k = h(code.whole(['journey'], ()), [st.data(f) for f in ('build/steamboat/dem_near.npz', 'build/steamboat/dem_far.npz')]); p = f'{st.work}/state/route-{k}.npz'; s.id = k
        try: z = dict(np.load(p))
        except Exception:
            T = np.arange(-1, s.N + 2) / FPS; cam = lambda t: (lambda c: np.r_[c[0], c[1], c[2]])(J.camera(t)); z = dict(cam=np.array([cam(t) for t in T]), half=np.array([cam(t + st.set['shutter'] / FPS) for t in T]) if st.set['shutter'] else 0, pose=np.array([np.r_[(lambda q: [*q[0], *q[1:]])(J.sleigh(t)), J.gait(t)] for t in T], float), way=np.array([J.at(t)[1] for t in T], float), shutter=st.set['shutter'])
            if os.path.isdir(f'{st.work}/state') and not st.ro: t = f'{p}.{os.getpid()}.npz'; np.savez(t, **z); os.replace(t, p)
        if float(z['shutter']) != st.set['shutter']: z['half'] = np.array([np.r_[J.camera(t)[0], J.camera(t)[1], J.camera(t)[2]] for t in np.arange(-1, s.N + 2) / FPS + st.set['shutter'] / FPS])
        s._c, s._h, s.pose, s.way = z['cam'], z['half'], z['pose'], z['way']
    def cam(s, f, late=False): return (s._h if late else s._c)[f + 1]
    def still(s, a, b): import numpy as np; return bool(np.abs(s.cam(a) - s.cam(b)).max() < 1e-4)
    def look(s, f, W, H, late=False): c = s.cam(f, late); return s.keys.look(c[:3], c[3:6], c[6], W, H)
    def sees(s, f, P):
        """Points in the world -> picture x, y (at 1280x720) and distance along the view"""
        import numpy as np; k = s.look(f, 1280, 720); M = np.array(k['M']); q = (np.asarray(P, float) - M[:3, 3]) @ M[:3, :3]; F = k['lens'] / 36 * 1280; z = -q[..., 2]; n = np.maximum(z, .5); return 640 + F * q[..., 0] / n, 360 - F * q[..., 1] / n, z
class Film:
    """All items of the film and how they hang together"""
    def __init__(s, src, st, cfg):
        import numpy as np; s.st, s.src, s.cfg = st, src, cfg; st.set = cfg; st.size = s.W, s.H = tuple(map(int, cfg['size'].split('x'))); C = s.code = Code(src); s.R = R = Route(st, C); s.missing_music = False
        # --- key pictures: where they are taken; places that the camera does not leave share one
        plan = [k for k in R.keys.plan(cfg['key_spacing'], 0, R.N) if k <= R.N]; s.kf = kf = np.array(plan); s.same = {}
        for k in kf: s.same[int(k)] = next((q for q in s.same.values() if R.still(q, k)), int(k))
        move = np.linalg.norm(np.diff(R._c[1:, :3], axis=0), axis=1); s.long = {k for k in set(s.same.values()) if sum(R.still(k, f) for f in range(0, R.N, 6)) * 6 > 1.5 * FPS}
        s.cuts()
        # --- code fingerprints
        tools = dict(key=(C.part('keys', ['look', 'shoot', 'film_cam', 'hide_sleigh']), C.part('fast', ['apply'])), cap=(C.part('herolayer', ['capture']), C.part('fast', ['quiet_emitters'])), bake=(C.part('herolayer', ['bake']), C.part('fast', ['quiet_emitters'])),
                     layer=(C.part('herolayer', ['attach', 'layers', 'setup', 'keyed', 'sideways']), C.part('film', ['pose']), C.part('fast', ['thin_fur', 'quiet_emitters'])), look=(C.whole(['warp', 'grade']), C.part('herolayer', ['lay']), [st.data('blender/' + f) for f in ('warp.c', 'herolayer.c') if os.path.exists(f'{src}/blender/{f}')], C.part('make_film', ['picture'])),
                     join=C.part('make_film', ['do_join']), clip=C.part('make_film', ['do_clip']), video=C.part('make_film', ['do_video']), build=(C.part('make_film', ['do_town']), C.part('lean', ['lean'])), hero=C.part('make_film', ['do_hero']))
        build = C.pick('film', ['build']); base = C.imports([q[2] for q in build]) - {'hero', 'journey', 'fast', 'lean', 'film'}; built = C.part('film', ['build'])
        s.hero = Scene(st, 'hero', 'sleigh', [tools['hero'], C.whole(['hero'])])
        # --- stretches
        s.towns = []
        for q in s.stretch:
            mods = base | {'blocks.' + b for b in q['blocks']}; code = C.whole(mods); q['mods'] = sorted(code); use = sorted(C.uses(code)); parts = dict(tool=tools['build'], film=built, code=code, route={n: s.route_value(n) for n in use + ['Z', 'trail'] if n}, full=q['full'], ground=q['ground'], y0=rd(q['y0'], 2))
            t = Scene(st, 'town', f"t{q['f0']:05d}-{q['f1']:05d}", parts, t0=q['f0'] / FPS, t1=q['f1'] / FPS, full=q['full'], W=s.W, H=s.H); t.q = q; t.keys, t.caps = [], []; s.towns.append(t)
        s.keys = {}
        for n, t in enumerate(s.towns):
            for k in t.q['keys']:
                f = s.same[k]; ps = cfg['still_passes'] if f in s.long else 1; c = R.look(f, s.W, s.H)
                if (n, f) in s.keys: continue
                s.keys[n, f] = [Item(st, 'keys', f'k{f:05d}' + (f'p{p:02d}' if ps > 1 else ''), [tools['key'], rd(c['M']), rd(c['lens']), s.W, s.H, cfg['key_scale'], cfg['key_spp'], p], [t], cam=c, scale=cfg['key_scale'], spp=cfg['key_spp'], seed=p) for p in range(ps)]; t.keys += s.keys[n, f]
        # --- what lights the sleigh: looked at every so many metres of its way
        W = R.way[1:]; last = int(np.argmax(W >= W[-1] - .02)); clr = R.pose[1:, 2] - np.array([R.J.near(p[1], p[0])[0] for p in R.pose[1:]]); l = np.r_[0, np.cumsum(np.diff(W) / (cfg['light_spacing'] * np.clip(clr[1:] / 6, 1, 4)))]
        cf = sorted({0, last} | {int(np.searchsorted(l, v)) for v in np.linspace(0, l[last], max(2, math.ceil(l[last]) + 1))[1:-1]}); s.cf = np.array([f for i, f in enumerate(cf) if i == 0 or f == last or last - f > 3]); s.light = {}
        for f in map(int, s.cf):
            n = s.home(f); raw = Item(st, 'light0', f'c{f:05d}', [tools['cap'], rd(R.pose[f + 1], 4)], [s.towns[n]], frame=f); s.towns[n].caps.append(raw); s.light[f] = Item(st, 'light', f'c{f:05d}', [tools['bake']], [raw], raw=lambda raw=raw: raw.base); s.light[f].raw = raw
        # --- the sleigh, the frames
        s.layers, s.frames = [], []
        for f in range(R.N):
            i = int(np.searchsorted(s.cf, f, 'right')) - 1; a = int(s.cf[i]); b = int(s.cf[i + 1]) if i + 1 < len(s.cf) else None; mix = 0. if b is None else float((W[f] - W[a]) / max(W[b] - W[a], 1e-6))
            if mix < 1e-6: b = None
            A, B = s.light[a], s.light.get(b); s.layers.append(Item(st, 'layers', f'f{f:05d}', [tools['layer'], rd(R._c[f:f + 3]), rd(R.pose[f:f + 3]), f, rd(R.J.LOOP), rd(mix), s.W, s.H, cfg['layer_spp']], [s.hero, A, B], frame=f, a=lambda A=A: A.base, b=lambda B=B: B and B.base, mix=mix, W=s.W, H=s.H, spp=cfg['layer_spp']))
            sc, up = [], []
            for n, w in s.cover(f):
                a, b, u = s.between(n, f); ks = [s.keys[n, a]] + ([s.keys[n, b]] if b is not None else []); up += [q for k in ks for q in k]; sc.append(dict(n=n, keys=ks, u=u, w=w))
            late = R.look(f, s.W, s.H, True) if cfg['shutter'] and not R.still(f, min(f + 1, R.N)) else None; cam = R.look(f, s.W, s.H); foc = float(np.linalg.norm(R.pose[f + 1, :3] - R.cam(f)[:3])); lay = s.layers[f]
            par = dict(frame=f, W=s.W, H=s.H, cam=cam, late=late, fstop=cfg['fstop'], focus=foc, layer=lambda lay=lay: lay.base, scenes=lambda sc=sc: [dict(n=q['n'], u=q['u'], w=q['w'], keys=[dict(cam=k[0].par['cam'], files=[i.base + '.exr' for i in k]) for k in q['keys']]) for q in sc])
            s.frames.append(Item(st, 'frames', f'f{f:05d}', [tools['look'], rd(cam['M']), rd(R.cam(f)[3:]), late and rd(late['M']), f, rd(foc, 3), cfg['fstop'], [(q['n'] if len(sc) > 1 else 0, rd(q['u']), rd(q['w'])) for q in sc], s.W, s.H], up + [lay], **par)); s.frames[f].scenes = sc
        # --- joins
        s.joins = []
        for n in range(len(s.towns) - 1):
            for k in sorted(set(s.towns[n].q['keys']) & set(s.towns[n + 1].q['keys'])): a, b = (s.keys[m, s.same[k]] for m in (n, n + 1)); s.joins.append(Item(st, 'joins', f'j{k:05d}', [tools['join']], a + b, a=lambda a=a: [i.base + '.exr' for i in a], b=lambda b=b: [i.base + '.exr' for i in b], frame=k))
        # --- clips: as scripts/assemble_video.py, in short pieces
        X = round(cfg['fade'] * FPS); q = cfg['clip']; r, n = R.R, R.N; enc = [tools['clip'], cfg['crf'], cfg['preset'], s.W, s.H]; assert 0 < X < min(R.R, R.L), 'the fade must be shorter than the ride and the resting loop'
        def clip(name, kind, F, G=()): c = Item(st, 'clips', name, enc + [kind, len(F)], [s.frames[f] for f in (*F, *G)], mode=kind, n=len(F), crf=cfg['crf'], preset=cfg['preset'], W=s.W, H=s.H, files=lambda: [(s.frames[f].base + '.png', s.frames[f].side['files']['.png'][1]) for f in (*F, *G)]); c.weight = len(F) / q; c.n = len(F); c.F = (*F, *G); return c
        cut = lambda a, b, w: [clip(f'{w}{i:05d}', 'plain', range(i, min(i + q, b))) for i in range(a, b, q)]
        s.open, s.ride, s.rest, s.back = clip('open', 'open', range(X)), cut(X, r, 'ride'), cut(r, n, 'rest'), clip('back', 'back', range(r, r + X), range(X)); s.clips = [s.open] + s.ride + s.rest + [s.back]
        loops = max(1, round((cfg['every'] * FPS - r) / R.L)); seq = []
        for i in range(int(cfg['rides'])): seq += [s.back if i else s.open] + s.ride + s.rest * loops
        s.total = sum(c.n for c in seq); mus = cfg['music'] if os.path.isabs(cfg['music']) else f"{s.src}/{cfg['music']}"; s.audio = s.video = None; s.loops = loops
        if os.path.exists(mus):
            s.audio = Item(st, 'audio', 'music', [st.data(cfg['music']) if not os.path.isabs(cfg['music']) else filehash(mus), s.total, tools['video']], [], music=os.path.realpath(mus), seconds=s.total / FPS)
            probe = [(0, None), (X + (r - X) // 2, None), (r, None), (r + (R.L if loops > 1 else 0), None)] + ([(r + loops * R.L + X // 2, 'mix'), (r + loops * R.L + X, None)] if cfg['rides'] > 1 else []) + [(s.total - 1, None)]
            s.video = Item(st, 'video', 'film', [tools['video'], [c.name for c in seq]], s.clips + [s.audio], order=lambda: [c.base + '.mp4' for c in seq], audio=lambda: s.audio.base + '.m4a', total=s.total, W=s.W, H=s.H, probe=lambda: [(n, m, [s.frames[f].base + '.png' for f in s.shown(n, X)]) for n, m in probe if n >= X])
        s.items = [s.hero, *s.towns, *[c for t in s.towns for c in t.caps], *s.light.values(), *[k for v in s.keys.values() for k in v], *s.layers, *s.frames, *s.joins, *s.clips, *[i for i in (s.audio, s.video) if i]]
        s.targets = set(map(id, s.items))
    def shown(s, n, X):
        """Which film frames are on screen at frame n of the video"""
        per = s.R.R + s.loops * s.R.L; i, q = divmod(n, per); r = s.R.R; f = q if q < r else r + (q - r) % s.R.L; return [r + q, q] if i and q < X else [f]
    def route_value(s, n):
        import numpy as np; J = s.R.J; g = dict(Z=np.arange(300, 1010, 2.), ZA=np.arange(420, 660, 2.), trail=np.arange(330, 1000, 2.)); v = getattr(J, n, None)
        if n in g and callable(v): return h(rd(np.array([np.ravel(v(float(q))) for q in g[n]], float), 4))
        return 'data' if n in ('near', 'DATUM') else h(rd(v, 4)) if isinstance(v, (int, float, tuple, list, np.ndarray)) else s.R.id      # anything else: the route as a whole
    def home(s, f): return max(n for n, q in enumerate(s.stretch) if q['f0'] <= f) if f < s.R.N else len(s.stretch) - 1
    def cover(s, f):
        """Stretches that show frame f, with their share: in an overlap one gives way slowly to the next"""
        c = [n for n, q in enumerate(s.stretch) if q['f0'] <= f and (f <= q['f1'] or n == len(s.stretch) - 1)]
        if len(c) == 1: return [(c[0], 1.)]
        a, b = c[-2:]; x = (f - s.stretch[b]['f0']) / (s.stretch[a]['f1'] - s.stretch[b]['f0']); w = x * x * (3 - 2 * x); return [(n, v) for n, v in ((a, 1 - w), (b, w)) if v > 1e-6]
    def between(s, n, f):
        """The key pictures before and after frame f and how far it is from one to the other; one alone if the camera stands where it was taken"""
        import numpy as np; K = s.stretch[n]['keys']; a = max(k for k in K if k <= f); b = min((k for k in K if k > f), default=a); p = lambda q: s.R.cam(q)[:3]; at = lambda q: s.R.still(q, f)
        if at(a) or b == a: return s.same[a], None, 0.
        if at(b): return s.same[b], None, 0.
        u, v = np.linalg.norm(p(f) - p(a)), np.linalg.norm(p(f) - p(b)); return s.same[a], s.same[b], float(u / max(u + v, 1e-6))
    def cuts(s):
        """Divides the route into stretches: each builds in full detail only the shopfronts that are ever large in its pictures. A join is only allowed where both sides
        show the same things in the same detail; where the finer road of the street gives way to the coarse one of the air, it is put as far from the road as it can be."""
        import numpy as np; C, R, cfg, kf = s.code, s.R, s.cfg, s.kf; J = R.J; B = {}; n = len(kf)
        for b in C.const('film', 'BLOCKS'):
            for k in C.dictkeys('blocks.' + b, 'BUILDINGS'): B[k] = b
        F = {k: v for k, v in C.const('film', 'FRONT').items() if k in B and isinstance(v, (int, float))}; names = sorted(F, key=lambda k: (F[k], k)); side = lambda k: [-1, 1] if not k.isdigit() else [-1] if int(k) % 2 == 0 else [1]
        area = np.zeros((n, len(names))); seen = np.zeros((n, len(names)), bool); road = np.zeros(n, bool); low = np.full(n, 1e9); gap = np.zeros(n); y = np.zeros(n); axis = np.arange(372, 941, 8.); pole = np.array([(x, v, float(J.Z(v)) + 3) for v in axis for x in (-5, 5)])
        for j, k in enumerate(names):
            for sd in side(k):
                near = [abs(F[q] - F[k]) for q in names if q != k and set(side(q)) & {sd}]; w = min(max(min(near or [10]), 6), 26) / 2; u = np.linspace(-w, w, 9); v = np.linspace(0, 9, 7); G = np.stack([np.full((7, 9), sd * 13.), *np.meshgrid(F[k] + u, float(J.Z(F[k])) + v)], -1)
                for i, f in enumerate(kf):
                    X, Y, z = R.sees(int(f), G); ok = (z > 1)[:-1, :-1] & (z > 1)[1:, 1:] & (z > 1)[1:, :-1] & (z > 1)[:-1, 1:]; ax, ay, bx, by = X[1:, 1:] - X[:-1, :-1], Y[1:, 1:] - Y[:-1, :-1], X[1:, :-1] - X[:-1, 1:], Y[1:, :-1] - Y[:-1, 1:]; mx, my = (X[1:, 1:] + X[:-1, :-1]) / 2, (Y[1:, 1:] + Y[:-1, :-1]) / 2
                    a = float((np.abs(ax * by - ay * bx) / 2 * (ok & (mx > -40) & (mx < 1320) & (my > -40) & (my < 760))).sum()); area[i, j] = max(area[i, j], a); d = np.linalg.norm(G - R.cam(int(f))[:3], axis=-1).min(); seen[i, j] |= d < 60 or bool((ok & (mx > -200) & (mx < 1480) & (my > -200) & (my < 920)).any())
        for i, f in enumerate(kf):
            c = R.cam(int(f))[:3]; y[i] = c[1]; road[i] = abs(c[0]) < 14; X, Y, z = R.sees(int(f), pole); v = (z > 1) & (z < 800) & (X > -60) & (X < 1340) & (Y > -60) & (Y < 780); low[i] = pole[v, 1].min() if v.any() else 1e9; gap[i] = np.linalg.norm(pole - c, axis=1).min()
        full = area > cfg['full_px']; ov = int(cfg['overlap']); st = s.st; tk, tb = st.model('keys'), st.model('town'); quiet = np.array([R.still(int(kf[i]), int(kf[i + 1])) for i in range(n - 1)] + [True]); bits = [sum(1 << j for j in np.flatnonzero(r)) for r in full]
        for lim in range(int(cfg['max_full']), len(names) + 2, 2):
            best = {(0, None): (0., None)}      # (last key of the stretches so far, was that one on the road) -> cost, the way there
            for a in range(0, n - 1):
                ends = {k: v for k, v in best.items() if k[0] == (a + ov if a else 0) and (a or k[1] is None)}
                if not ends or a and quiet[a:a + ov].any(): continue
                m, g, y0, lo = 0, False, 1e9, 1e9
                for e in range(a, min(a + int(cfg['max_keys']), n - 1) + 1):
                    m |= bits[e]; g |= bool(road[e]); lo = min(lo, low[e]); y0 = min(y0, y[e] - 14) if road[e] else y0
                    if m.bit_count() > lim: break
                    if e <= a + ov or g and max(y0, 372) > lo + 8 or e < n - 1 and e + 1 < n and n - 1 - e < 1: continue
                    for (k, was), (c, way) in ends.items():
                        if way and way[0][0] >= a: continue
                        p = 6000 * (20 / (20 + gap[a:a + ov + 1].min())) ** 2 if was is not None and was != g else 0; v = c + tb + (e - a + 1) * tk + p
                        if v < best.get((e, g), (1e18,))[0]: best[e, g] = (v, ((a, e, g), way))
            fin = [v for k, v in best.items() if k[0] == n - 1]
            if fin: break
        else: raise SystemExit('no way to divide the route was found')
        way = min(fin, key=lambda v: v[0])[1]; s.lim = lim; s.stretch = []
        while way: s.stretch.insert(0, way[0]); way = way[1]
        out = []
        for a, e, g in s.stretch:
            m = full[a:e + 1].any(0); v = seen[a:e + 1].any(0); t = np.linspace(kf[a], kf[e], 24) / FPS; c = np.array([J.camera(q)[0] for q in t]); r = np.abs(c[:, 0]) < 14
            out.append(dict(f0=int(kf[a]), f1=int(kf[e]), keys=[int(k) for k in kf[a:e + 1]], ground=bool(r.any()), y0=float(c[r, 1].min() - 14) if r.any() else 0., full=[names[j] for j in np.flatnonzero(m)], blocks=sorted({B[names[j]] for j in np.flatnonzero(v)} | {B[k] for k in B if k not in F}), areas=area[a:e + 1]))
        s.names = names; s.stretch = out
    def choose(s, part=None, only=None):
        """Which items to make: everything, one machine's share, or a piece of the film"""
        if only:
            a, b = (round(float(v) * FPS) for v in only.split('-')); F = s.frames[max(a, 0):b + 1]; s.want(F)
        if part:
            i, n = map(int, part.split('/')); assert 1 <= i <= n; import numpy as np; c = np.zeros(s.R.N)       # cost along the film, then n equal pieces, cut at the nearest border of two stretches if that is close
            for f in range(s.R.N): c[f] = s.layers[f].est() + s.frames[f].est()
            for t in s.towns:
                c[t.q['f0']] += t.est()
                for k in t.keys: c[min(int(k.name[1:6]), s.R.N - 1)] += k.est()
                for k in t.caps: c[min(k.par['frame'], s.R.N - 1)] += k.est()
            c = np.r_[0, np.cumsum(c)]; edge = [0]; B = [t.q['f0'] for t in s.towns[1:]]
            for j in range(1, n): v = c[-1] * j / n; f = int(np.searchsorted(c, v)); g = min(B, key=lambda q: abs(c[q] - v), default=f); edge.append(g if abs(c[g] - v) < .15 * c[-1] / n else f)
            a, b = (edge + [s.R.N])[i - 1:i + 1]; s.range = a, b; mine = lambda f: a <= f < b or i == n and f >= b; T = set()
            for t in s.towns: T |= {id(k) for k in t.keys if mine(int(k.name[1:6]))} | {id(k) for k in t.caps if mine(k.par['frame'])}
            T |= {id(l) for f, l in s.light.items() if mine(f)}; T |= {id(s.layers[f]) for f in range(a, b) if all(id(u) in T or u is s.hero for u in s.layers[f].up)}; T |= {id(s.frames[f]) for f in range(a, b) if all(id(u) in T for u in s.frames[f].up)}; T |= {id(c) for c in s.clips if all(id(u) in T for u in c.up)} | {id(s.hero)}
            s.targets = T | {id(t) for t in s.towns if any(id(k) in T for k in t.keys + t.caps)}
    def want(s, items):
        T, todo = set(), list(items)
        while todo:
            i = todo.pop()
            if id(i) not in T: T.add(id(i)); todo += i.up
        s.targets = T
    def problems(s):
        """What the checks found in the results so far"""
        import numpy as np; out = []; N = s.R.N
        for j in s.joins:
            if j._side and j.side['info']['shift'] > 5: i = j.side['info']; out.append(f"join at {j.par['frame'] / FPS:.1f} s: a patch of the still town differs by {i['shift']:.1f} of 255 (picture {j.base}.jpg)")
        for l in s.light.values():
            q = l._side and np.ravel(l.side['info'].get('ratio') or [1.]).astype(float)
            if q is not None and len(q) and not .6 < float(np.median(q)) < 1.6: out.append(f'light at {int(l.name[1:]) / FPS:.1f} s: the sleigh gets {np.median(q):.2f} times the light it should')
        un = lambda v: np.frombuffer(base64.b64decode(v), '<u2').astype('f4').reshape(18, 32) / 256
        for what, name in (('bare', 'still town'), ('thumb', 'finished picture')):
            T = np.full((N, 18, 32), np.nan, 'f4')
            for f, i in enumerate(s.frames):
                if i._side: T[f] = un(i.side['info'][what])
            e = np.nanmax(np.abs(T[1:-1] - (T[:-2] + T[2:]) / 2).reshape(N - 2, -1), 1, initial=0) if N > 2 else np.zeros(0); ok = np.isfinite(T[1:-1, 0, 0] + T[:-2, 0, 0] + T[2:, 0, 0]); e = np.where(ok, e, 0); lim = 1.5 if what == 'bare' else 4.
            for k in np.flatnonzero(ok):
                m = np.median(e[max(0, k - 24):k + 25]);
                if e[k] > lim + 5 * m: out.append(f'{name} jumps at frame {k + 1} ({(k + 1) / FPS:.2f} s) by {e[k]:.1f} of 255')
        for f, i in enumerate(s.frames):
            if i._side:
                n = i.side['info']
                if n.get('nan'): out.append(f"frame {f}: {n['nan']} broken pixels")
                if n['mean'] < 3: out.append(f"frame {f} is nearly black ({n['mean']:.1f} of 255)")
        return out

# ---------- the work itself: each step runs in its own process ----------
class Step:
    """Runs a list of items. Ends by itself when the time of this turn is over or when the conductor that started it is gone."""
    def __init__(s, job):
        s.job, s.t0, s.work, s.tmp = job, time.time(), job['work'], f"{job['work']}/tmp/{os.getpid()}"; s.locked = None; os.makedirs(s.tmp, exist_ok=True); s.boss = job['boss']; threading.Thread(target=s.watch, daemon=True).start()
    def watch(s):
        while True:
            time.sleep(.5)
            if started(s.boss[0]) != s.boss[1]: os._exit(9)
            if s.job.get('hard') and s.locked and time.time() - s.locked > s.job['hard']: print('OVER', s.job['hard'], 's', flush=True); os._exit(3)
    def lock(s):
        s.lk = open(BIG_LOCK, 'w'); print('WAIT for the render lock', flush=True); fcntl.flock(s.lk, fcntl.LOCK_EX); s.locked = time.time(); os.environ['HAVE_LOCK'] = '1'; print('LOCKED', flush=True)
    def time_left(s, need): return s.job.get('turn', 1e9) - (time.time() - (s.locked or s.t0)) - need
    def finish(s, it, files, secs, info=None, id=None):
        """files: {ending: temporary file}. The note with sizes and hashes comes last: without it nothing counts as finished."""
        base = it['base']; os.makedirs(os.path.dirname(base), exist_ok=True); F = {}
        for e, p in files.items():
            hsh = filehash(p); fd = os.open(p, os.O_RDONLY); os.fsync(fd); os.close(fd); os.replace(p, base + e); st = os.stat(base + e); F[e] = [st.st_size, hsh, st.st_mtime_ns]
        write_json(base + '.json', dict(id=id or it['fp'], files=F, secs=round(secs, 2), at=int(time.time()), host=socket.gethostname(), info=info or {})); print('DONE', it['kind'], it['name'], round(secs, 1), 's', flush=True)
def started(pid):
    try: return open(f'/proc/{pid}/stat').read().rsplit(')', 1)[1].split()[19]
    except OSError: return None
def peak():
    """Largest memory this process has used, MB"""
    return next(int(l.split()[1]) // 1024 for l in open('/proc/self/status') if l.startswith('VmHWM'))
def do_hero(s, job):
    """The sleigh by itself, set up as film.build does it"""
    import bpy, hero, kit, numpy as np; it = job['items'][0]; t = time.time(); note = watch_files(); bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; c = bpy.data.collections.new('hero'); S.collection.children.link(c); hero.team(c); root = bpy.data.objects.new('ROOT', None); c.objects.link(root); root.rotation_mode = 'QUATERNION'
    for o in list(c.objects):
        if o is not root and not o.parent: o.parent = root
    cd = bpy.data.cameras.new('c'); cd.clip_end = 30000; cd.dof.use_dof = True; cd.dof.aperture_fstop = 3.2; co = bpy.data.objects.new('c', cd); S.collection.objects.link(co); S.camera = co; S.render.engine = 'CYCLES'; scene_file(s, it, note, t, {})
def do_town(s, job):
    """One stretch of town. film.build decides everything except which shopfronts get full detail: those are the ones the plan found large in the pictures."""
    import bpy; it = job['items'][0]; t = time.time(); note = watch_files(); import kit, facade, importlib, film, lean
    for b in film.BLOCKS:
        m = importlib.import_module('blocks.' + b)
        for k, f in list(m.BUILDINGS.items()):
            if k not in film.FRONT: continue
            def one(*a, f=f, lod=0 if k in it['full'] else 1, **kw): facade.F.lod = lod; return f(*a, **kw)
            m.BUILDINGS[k] = one
    film.build(it['t0'], it['t1'], it['W'], it['H'], 24); files = note(); lean.lean(bpy.context.scene); bpy.data.orphans_purge(do_recursive=True); scene_file(s, it, lambda: files, t, dict(objects=len(bpy.data.objects)))
def scene_file(s, it, note, t, info):
    import bpy; files = note(); p = s.tmp + '/s.blend'; os.makedirs(f'{s.work}/deps', exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=p, compress=False)
    write_json(f"{s.work}/deps/{it['kind']}-{it['fp0']}.json", dict(files=files)); d = Data(ROOT, s.work); it['fp'] = h(it['fp0'], [(f, d(f)) for f in files]); it['base'] = f"{s.work}/{it['kind']}/{it['name']}.{it['fp']}"; s.finish(it, {'.blend': p}, time.time() - t, dict(info, peak=peak()))
def watch_files():
    """Notes every data file of the project that gets opened from now on, by Python or by Blender"""
    seen = set(); root = os.path.realpath(ROOT + '/build') + '/'
    def hook(e, a):
        if e == 'open' and a and isinstance(a[0], str) and (len(a) < 2 or a[1] is None or not set(str(a[1])) & set('wax+')): seen.add(a[0])
    sys.addaudithook(hook); import kit
    if hasattr(kit, 'lib'):
        old = kit.lib
        def lib(name, *a, **k): seen.add(f'{kit.A}/models/{name}/{name}.blend'); return old(name, *a, **k)
        kit.lib = lib
    def note():
        import bpy; out = set()
        for p in list(seen) + [bpy.path.abspath(i.filepath) for i in bpy.data.images if i.filepath] + [bpy.path.abspath(i.filepath) for i in bpy.data.fonts if i.filepath and i.filepath[0] != '<']:
            q = os.path.realpath(p)
            if q.startswith(root) and os.path.isfile(q) and not q.endswith(('.so', '.blend@')): r = q[len(root):].split('/'); out.add('build/' + ('/'.join(r[:3]) if r[:2] == ['assets', 'models'] else '/'.join(r)))      # a model with its pictures counts as one
        return sorted(o for o in out if not o.startswith('build/film/'))
    return note
def do_views(s, job):
    """Key pictures and light of one stretch, from its finished scene; as many as fit in this turn"""
    import bpy, film, fast, keys, herolayer, journey as J; t = time.time(); bpy.ops.wm.open_mainfile(filepath=job['blend']); S = bpy.context.scene; keys.hide_sleigh(); fast.apply(S, 'static'); load = time.time() - t; print('LOAD', round(load), 's', flush=True); n, last = 0, {}
    for it in job['items']:
        if n and s.time_left(last.get(it['kind'], it['est']) * 1.1) < 0: break
        t = time.time(); p = s.tmp + '/v'
        if it['kind'] == 'keys': S.cycles.seed = it['seed']; keys.shoot(S, it['cam'], p + '.exr', it['spp'], it['scale']); s.finish(it, {'.exr': p + '.exr'}, time.time() - t, dict(peak=peak()))
        else:
            root = bpy.data.objects['ROOT']; root.rotation_mode = 'QUATERNION'; film.pose(S, it['frame'] / J.FPS); bpy.context.view_layer.update(); r = herolayer.capture(S, root, p, 768, 24); fast.apply(S, 'static'); old = same_light(s, it, p + '.npz')
            if old: shutil.copyfile(old[0], p + '.npz'); print('light at', it['name'], 'is as before: the sleigh pictures made with it stay', flush=True)
            s.finish(it, {'.npz': p + '.npz'}, time.time() - t, dict(lamps=r['lamps'], peak=peak()), id=old and old[1])
        last[it['kind']] = time.time() - t; n += 1
    s.load = load
def same_light(s, it, new):
    """An earlier look round from the same place that lit the sleigh in the same way: then a change to a shop sign does not redo thousands of sleigh pictures"""
    import numpy as np, glob; st = Store(ROOT, s.work, True); a = dict(np.load(new)); small = lambda v: v[:v.shape[0] // 32 * 32, :v.shape[1] // 32 * 32, :3].astype('f4').clip(0, 50).reshape(v.shape[0] // 32, 32, v.shape[1] // 32, 32, 3).mean((1, 3)); lamps = lambda z: {tuple(np.round([r[3] for r in l['m'][:3]], 1)): (l['energy'], np.ravel(l['through'])) for l in json.loads(str(z['lamps']))}
    for j in sorted(glob.glob(f"{s.work}/light0/{it['name']}.*.json"), key=os.path.getmtime, reverse=True):
        stem = os.path.basename(j)[:-5]; side = st.check('light0', stem)
        if not side or stem.endswith('.' + it['fp']) or side.get('info', {}).get('tool') not in (None, it.get('tool')): continue
        b = dict(np.load(f'{s.work}/light0/{stem}.npz')); A, B = lamps(a), lamps(b)
        if a['rgb'].shape != b['rgb'].shape or np.abs(a['T'] - b['T']).max() > 1e-3 or set(A) != set(B): continue
        p, q = small(a['rgb']), small(b['rgb']); z = np.abs(a['Z'] - b['Z']); z = z[np.isfinite(z)]
        if np.abs(p - q).mean() < .03 * q.mean() and np.abs(p - q).max() < .15 * q.max() and all(abs(A[k][0] - B[k][0]) < 1e-3 * B[k][0] and np.abs(A[k][1] - B[k][1]).max() < .06 for k in A) and (not len(z) or np.percentile(z, 99) < .01): return f'{s.work}/light0/{stem}.npz', side['id']
def do_sleigh(s, job):
    """Bakes light and renders the sleigh by itself; needs little memory"""
    import bpy, film, herolayer, journey as J; t = time.time(); its = job['items']; n, last = 0, 0.
    if job['blend']: bpy.ops.wm.open_mainfile(filepath=job['blend']); S = bpy.context.scene; root = bpy.data.objects['ROOT']; herolayer.setup(S)
    s.load = time.time() - t
    for it in its:
        if n and s.time_left(last * 1.2) < 0: break
        t = time.time(); p = s.tmp + '/l'
        if it['kind'] == 'light': shutil.copyfile(it['raw'] + '.npz', p + '.npz'); herolayer._cap.clear(); r = herolayer.bake(p); s.finish(it, {'.npz': p + '.npz'}, time.time() - t, dict(ratio=r if isinstance(r, list) else None))
        else:
            for o in bpy.data.objects:
                if o.animation_data and (o is S.camera or o == S.camera or o == root or 'ph' in o): o.animation_data_clear()
            q = it['frame'] / J.FPS; film.pose(S, q); bpy.context.view_layer.update(); v = herolayer.sideways(S, root)
            if v: herolayer.keyed(S, lambda x: film.pose(S, x), q)
            g = herolayer.attach(S, it['a'], it['b'], it['mix']); herolayer.layers(S, root, p, it['W'], it['H'], it['spp'], ground=g, vectors=v); s.finish(it, {e: p + e for e in ('_hero.exr', '_shadow.exr') if os.path.exists(p + e)}, time.time() - t, dict(blur=v, peak=peak()))
        last = time.time() - t; n += 1
def tiny(im):
    """18 x 32 brightness values of a picture, for finding jumps between frames"""
    import numpy as np; H, W = im.shape[:2]; a = im.mean(-1); b = np.add.reduceat(np.add.reduceat(a, np.arange(18) * H // 18, 0), np.arange(32) * W // 32, 1) / (np.diff(np.r_[np.arange(18) * H // 18, H])[:, None] * np.diff(np.r_[np.arange(32) * W // 32, W])[None]); return base64.b64encode((b * 256).clip(0, 65535).astype('<u2').tobytes()).decode()
_keys, _plate = {}, {}
def picture(it, out, tmp):
    """One finished frame: the still town between its key pictures, camera blur, the sleigh laid over it, then haze, snow, glow and film colour from grade.py"""
    import numpy as np, warp, grade, herolayer, journey as J, OpenEXR; W, H, cam = it['W'], it['H'], it['cam']; info = {}
    def key(k):
        q = tuple(k['files'])
        if q not in _keys:
            while len(_keys) > 3: _keys.pop(next(iter(_keys)))
            E = [warp.exr(f) for f in q]; rgb = sum(e['Combined'][..., :3] for e in E) / len(E); _keys[q] = warp.Key(rgb, E[0]['Depth'], k['cam'])      # several renders of one place: their mean has less grain
        _keys[q] = _keys.pop(q); return _keys[q]
    tag = json.dumps([it['scenes'], cam, it['late'], it['focus'], it['fstop']])
    if _plate.get('tag') != tag:
        rgb = z = mist = 0; big = 0
        if 'V' not in _plate: _plate['V'] = warp.Warp(W, H)
        for q in it['scenes']:
            V = _plate['V']; r, d, m = V.view(cam, [key(k) for k in q['keys']], q['u']); info['holes'] = int(V.holes); rgb, mist = rgb + q['w'] * r, mist + q['w'] * m
            if q['w'] > big: z, big = d, q['w']
        rgb, z, mist = (np.ascontiguousarray(v, 'f4') for v in (rgb, z, mist))
        if it['late']: rgb = warp.shutter(rgb, z, cam, it['late'])
        rgb = warp.dof(rgb, z, cam, it['fstop'], it['focus']); _plate.update(tag=tag, p=(rgb, z, mist), bare=tiny(grade.agx(np.maximum(rgb, 0) * 2 ** .75) * 255))
    rgb, z, mist = _plate['p']; o, d = herolayer.lay(rgb, z, it['layer']); F = cam['lens'] / 36 * W; ray = np.sqrt(1 + ((np.arange(W) + .5 - W / 2) / F)[None] ** 2 + ((np.arange(H) + .5 - H / 2) / F)[:, None] ** 2); mist = np.where(d < z, np.minimum(d * ray / 400, 1), mist).astype('f4'); bad = ~np.isfinite(o).all(-1); info['nan'] = int(bad.sum()); o = np.nan_to_num(o, nan=0., posinf=0., neginf=0.)
    OpenEXR.File({'compression': OpenEXR.NO_COMPRESSION, 'type': OpenEXR.scanlineimage}, {'Combined.' + c: np.ascontiguousarray(o[..., i]).astype('f4') for i, c in enumerate('RGB')} | {'Mist.V': np.ascontiguousarray(mist)}).write(tmp); grade.grade(tmp, out, it['frame'] / J.FPS, J.camera); os.remove(tmp)
    from PIL import Image; im = np.asarray(Image.open(out).convert('RGB')).astype('f4'); assert im.shape == (H, W, 3); info.update(mean=round(float(im.mean()), 2), thumb=tiny(im), bare=_plate['bare'], sleigh=round(float((d < z).mean()), 4)); return info
def do_frames(s, job):
    for it in job['items']: t = time.time(); p = s.tmp + '/f'; i = picture(it, p + '.png', p + '.exr'); s.finish(it, {'.png': p + '.png'}, time.time() - t, dict(i, peak=peak()))
def do_join(s, job):
    """The same view out of two neighbouring stretches: how much do they differ, as seen in the finished picture"""
    import numpy as np, warp, grade; from PIL import Image
    for it in job['items']:
        t = time.time(); a, b = (grade.agx(sum(np.maximum(warp.exr(f)['Combined'][..., :3], 0) for f in q) / len(q) * 2 ** .75) * 255 for q in (it['a'], it['b'])); H, W = a.shape[:2]; k = max(4, W // 80); m = lambda v: v[:H // k * k, :W // k * k].reshape(H // k, k, W // k, k, -1).mean((1, 3)); d = b - a; sh = np.abs(m(d)).max(-1); de = m(np.abs(d)).max(-1); y, x = np.unravel_index(sh.argmax(), sh.shape)
        im = np.concatenate([a, b, np.clip(128 + 4 * d, 0, 255)], 1)[::max(1, W // 960), ::max(1, W // 960)]; p = s.tmp + '/j.jpg'; Image.fromarray(im.clip(0, 255).astype('u1')).save(p, quality=90); s.finish(it, {'.jpg': p}, time.time() - t, dict(shift=float(sh.max()), detail=float(de.max()), typical=float(np.median(sh)), at=[int(x * k * 1280 / W), int(y * k * 1280 / W)]))
def ff(*a, **k):
    import ctypes; return subprocess.Popen(['ffmpeg', '-v', 'error', '-nostdin', '-y', *map(str, a)] if 'stdin' not in k else ['ffmpeg', '-v', 'error', '-y', *map(str, a)], preexec_fn=lambda: ctypes.CDLL(None).prctl(1, signal.SIGKILL), **k)
def ok(p):
    if p.wait(): raise RuntimeError('ffmpeg failed')
def do_clip(s, job):
    """Encodes one piece as scripts/assemble_video.py does (open: out of black, back: the resting view dissolves into the ride) and looks at the result"""
    import numpy as np; from PIL import Image
    for it in job['items']:
        t = time.time(); n, W, H = it['n'], it['W'], it['H']; p = s.tmp + '/c.mp4'; test = {}
        def load(k):
            f, hsh = it['files'][k]; b = open(f, 'rb').read()
            if hashlib.blake2b(b, digest_size=12).hexdigest() != hsh: raise RuntimeError('damaged picture ' + f)
            return np.asarray(Image.open(io.BytesIO(b)).convert('RGB'))
        e = ff('-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', FPS, '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-an', '-c:v', 'libx264', '-preset', it['preset'], '-crf', it['crf'], '-pix_fmt', 'yuv420p', '-threads', 2, '-x264-params', f'keyint={2 * FPS}:open-gop=0:stitchable=1', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-video_track_timescale', FPS * 512, p, stdin=subprocess.PIPE)
        for k in range(n):
            a = load(k)
            if it['mode'] == 'open': a = (a * (k / n) + .5).astype('u1')
            if it['mode'] == 'back': b = load(n + k); w = .5 - .5 * math.cos(math.pi * (k + .5) / n); a = (a + (b.astype('f4') - a) * w + .5).astype('u1')
            if k in (0, n // 2, n - 1): test[k] = a
            e.stdin.write(a.tobytes())
        e.stdin.close(); ok(e); d = ff('-i', p, '-vf', 'scale=in_color_matrix=bt709:in_range=tv', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-', stdout=subprocess.PIPE); k = 0; q = []
        while len(b := d.stdout.read(W * H * 3)) == W * H * 3:
            if k in test: q.append(round(float(10 * math.log10(65025 / max(1e-3, ((np.frombuffer(b, 'u1').astype('f4') - test[k].ravel()) ** 2).mean()))), 1))
            k += 1
        ok(d); assert k == n, f'{k} frames in the clip instead of {n}'; assert min(q) > 28, f'the clip does not look like its frames: {q} dB'; s.finish(it, {'.mp4': p}, time.time() - t, dict(db=q, mb=os.path.getsize(p) / 1e6))
def do_video(s, job):
    """Soundtrack to length, then everything joined without encoding again, then the last look: number and spacing of frames, sound, and pictures from both sides of every kind of join"""
    import numpy as np
    for it in job['items']:
        t = time.time()
        if it['kind'] == 'audio': n = it['seconds']; end = min(12, n / 8); p = s.tmp + '/a.m4a'; ok(ff('-stream_loop', -1, '-i', it['music'], '-map', '0:a', '-t', f'{n:.6f}', '-af', f'afade=in:d={min(3, n / 8)},afade=out:st={n - end:.3f}:d={end}', '-c:a', 'aac', '-b:a', '256k', '-ar', 48000, p)); s.finish(it, {'.m4a': p}, time.time() - t); continue
        L, p = s.tmp + '/list.txt', s.tmp + '/v.mp4'; open(L, 'w').write(''.join(f"file '{f}'\n" for f in it['order'])); ok(ff('-f', 'concat', '-safe', 0, '-i', L, '-i', it['audio'], '-map', '0:v', '-map', '1:a', '-c', 'copy', '-t', f"{it['total'] / FPS:.6f}", '-movflags', '+faststart', p))
        ask = lambda *a: subprocess.check_output(['ffprobe', '-v', 'error', *a, '-of', 'csv=p=0', p], text=True); T = np.sort([float(v.strip(',')) for v in ask('-select_streams', 'v:0', '-show_entries', 'packet=pts_time').split() if v.strip(',')]); a = float(ask('-select_streams', 'a:0', '-show_entries', 'stream=duration').strip().strip(','))
        assert len(T) == it['total'], f"{len(T)} frames instead of {it['total']}"; assert np.abs(np.diff(T) - 1 / FPS).max() < .002, 'frames are not evenly spaced'; assert abs(a - it['total'] / FPS) < .1, f'the sound is {a:.2f} s long'; from PIL import Image; db = []
        for n, mode, F in it['probe']:
            w, hh = it['W'], it['H']; P = [np.asarray(Image.open(f).convert('RGB')).astype('f4') for f in F]; d = ff('-ss', f'{max(0, n / FPS - .01):.4f}', '-i', p, '-frames:v', 1, '-vf', 'scale=in_color_matrix=bt709:in_range=tv', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-', stdout=subprocess.PIPE); b = np.frombuffer(d.stdout.read(), 'u1').astype('f4'); ok(d); assert b.size == w * hh * 3, f'no picture at {n / FPS:.2f} s'; b = b.reshape(hh, w, 3)
            if mode == 'mix': b = b - P[0]; g = P[1] - P[0]; v = float((b * g).sum() / max((g * g).sum(), 1e-6)); assert .3 < v < .7 or (g * g).mean() < 1, f'the dissolve is wrong at {n / FPS:.2f} s: {v:.2f}'; db.append(['dissolve', round(v, 2)]); continue
            v = 10 * math.log10(65025 / max(1e-3, ((b - P[0]) ** 2).mean())); db.append([round(n / FPS, 2), round(v, 1)]); assert v > 27, f'the picture at {n / FPS:.2f} s is not the right one ({v:.1f} dB)'
        s.finish(it, {'.mp4': p}, time.time() - t, dict(db=db, seconds=it['total'] / FPS, mb=os.path.getsize(p) / 1e6))
WORK = dict(hero=do_hero, town=do_town, views=do_views, sleigh=do_sleigh, frames=do_frames, joins=do_join, clips=do_clip, video=do_video)
def step(path):
    job = json.load(open(path)); s = Step(job); sys.path[:0] = [ROOT + '/blender', ROOT + '/scripts']
    try:
        if job.get('lock'): s.lock()
        else: s.locked = time.time()
        WORK[job['do']](s, job); write_json(path + '.end', dict(wait=round(s.locked - s.t0, 1), busy=round(time.time() - s.locked, 1), load=round(getattr(s, 'load', 0), 1), peak=peak()))
    except BaseException: traceback.print_exc(); sys.stdout.flush(); code = 1
    else: code = 0
    shutil.rmtree(s.tmp, ignore_errors=True); sys.stdout.flush(); os._exit(code)      # Blender's own clean-up takes long and can crash; everything is on disk

# ---------- the conductor ----------
def free_mb():
    """Memory that can still be used, by the machine and by this container's limit; counted as scripts/small.sh does"""
    v = [int(l.split()[1]) // 1024 for l in open('/proc/meminfo') if l.startswith('MemAvailable')][0]
    try: g = next(l.split(':')[2].strip() for l in open('/proc/self/cgroup') if l.split(':')[1] == 'memory')
    except (StopIteration, OSError): return v
    for d in (f'/sys/fs/cgroup/memory{g}', '/sys/fs/cgroup/memory'):
        try: lim = int(open(d + '/memory.limit_in_bytes').read()); use = sum(int(l.split()[1]) for l in open(d + '/memory.stat') if l.split()[0] in ('total_rss', 'total_shmem')); return min(v, (lim - use) >> 20)
        except OSError: pass
    return v
def snapshot(root, work):
    """A copy of the programs as they are now, so that nobody's edits during a long run mix into it. build/ stays shared, except the small compiled helpers."""
    L = sorted([os.path.relpath(os.path.join(d, f), root) for q in ('blender', 'scripts') for d, _, F in os.walk(f'{root}/{q}') for f in F if f.endswith(('.py', '.c', '.sh')) and '__pycache__' not in d and '/.' not in d]); k = h([(f, filehash(f'{root}/{f}')) for f in L]); d = f'{work}/state/src-{k}'
    if not os.path.exists(d + '/ready'):
        shutil.rmtree(d, ignore_errors=True)
        for f in L: os.makedirs(os.path.dirname(f'{d}/{f}'), exist_ok=True); shutil.copy2(f'{root}/{f}', f'{d}/{f}')
        os.makedirs(d + '/build')
        for f in os.listdir(root + '/build'):
            if not f.endswith('.so') and os.path.realpath(f'{root}/build/{f}') != os.path.realpath(work): os.symlink(os.path.realpath(f'{root}/build/{f}'), f'{d}/build/{f}')
        open(d + '/ready', 'w').close()
    for f in os.listdir(f'{work}/state'):
        if f.startswith('src-') and f != f'src-{k}': shutil.rmtree(f'{work}/state/{f}', ignore_errors=True)
    return d
class Run:
    def __init__(s, film, a, src):
        s.f, s.st, s.a, s.src = film, film.st, a, src; s.jobs = {}; s.fail = {}; s.n = 0; s.stop = False; s.t0 = time.time(); s.cool = 0; s.note = {}; s.T = [i for i in film.items if id(i) in film.targets]; s.open = {k: [i for i in s.T if i.kind == k] for k in STAGES}; s.last = 0; s.first = {}
        s.cores = os.cpu_count(); s.small = [] if a.alone else os.environ.get('FILM_SMALL_CMD', f'{src}/scripts/small.sh').split(); s.dead = set()
    def left(s, kind): s.open[kind] = L = [i for i in s.open[kind] if not i.done]; return [i for i in L if id(i) not in s.dead]
    def busy(s, i): return any(id(i) in j['ids'] for j in s.jobs.values())
    def ready(s, i): return i.fp is not None and not s.busy(i)
    def start(s, lane, do, items, cmd=(), nice=0, mb=500, **par):
        s.n += 1; w = s.st.work; p = f'{w}/state/jobs/{s.n:06d}-{do}.json'; J = []
        for i in items: j = i.job(); j.update(fp0=i.fp0) if isinstance(i, Scene) else None; J.append(j)
        write_json(p, dict(do=do, items=J, work=w, boss=[os.getpid(), started(os.getpid())], **par)); log = open(p[:-5] + '.log', 'w'); env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
        if lane == 'cpu': env.update(OMP_NUM_THREADS='1', WARP_THREADS='1', OPENBLAS_NUM_THREADS='1')
        P = subprocess.Popen([*cmd, *(['nice', '-n', str(nice)] if nice else []), sys.executable, f'{s.src}/scripts/make_film.py', '_step', p], stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True, env=env); s.jobs[s.n] = dict(p=P, lane=lane, do=do, items=items, ids={id(i) for i in items}, path=p, t=time.time(), mb=mb)
    def kill(s, n, why):
        j = s.jobs[n]; j['why'] = why
        try: os.killpg(j['p'].pid, signal.SIGKILL)
        except ProcessLookupError: pass
    def reap(s):
        for n, j in list(s.jobs.items()):
            if j['p'].poll() is None: continue
            del s.jobs[n]; got = [i for i in j['items'] if i.done]; e = read_json(j['path'] + '.end') or {}; key = (j['do'], j['items'][0].name); code = j['p'].returncode
            for x in ('.json', '.json.end'):
                try: os.remove(j['path'][:-5] + x)
                except OSError: pass
            print(f"{clock(time.time() - s.t0)}  {j['do']}: {len(got)} of {len(j['items'])} done, {got[0].name + ' to ' + got[-1].name if len(got) > 1 else j['items'][0].name}, {e.get('busy', 0):.0f} s work" + (f", {e['wait']:.0f} s waiting for the lock" if e.get('wait', 0) > 5 else '') + (f", stopped: {j['why']}" if j.get('why') else '' if code == 0 else f', ended with {code}'), flush=True)
            if e: open(f'{s.st.work}/state/turns.jsonl', 'a').write(json.dumps(dict(lane=j['lane'], do=j['do'], n=len(got), at=int(time.time()), **e)) + '\n')
            if code == 0 or got: s.fail.pop(key, None); (not got or code == 0) and os.path.exists(j['path'][:-5] + '.log') and code == 0 and os.remove(j['path'][:-5] + '.log')
            if j.get('why') or code == 0 and got: s.cool = max(s.cool, time.time() + 20) if j.get('why') else s.cool; continue
            # no progress: is one of the files it read damaged?
            hurt = 0
            for i in j['items'][:80]:
                for u in i.up:
                    if u._side and (isinstance(u, Scene) or u.kind in ('keys', 'layers', 'frames', 'light', 'light0', 'clips', 'audio')) and not s.st.good(u.kind, f'{u.name}.{u.fp}', u.side, True):
                        print('  damaged, will be made again:', u.kind, u.name, flush=True); os.path.exists(u.base + '.json') and s.st.drop(u.kind, f'{u.name}.{u.fp}'); u._side = None; hurt += 1; (u in s.open[u.kind]) or s.open[u.kind].append(u); s.forget()
            if hurt: continue
            s.fail[key] = s.fail.get(key, 0) + 1; print('  no progress; see', j['path'][:-5] + '.log', '|', tail(j['path'][:-5] + '.log'), flush=True)
            if s.fail[key] >= 3: s.dead.add(id(j['items'][0])); print('  given up after three attempts:', *key, '(everything that does not need it goes on)' + ('' if s.a.alone or code != 3 else '; it does not fit in a turn of 5 minutes, --alone would let it finish'), flush=True)
    def forget(s):
        """After something was thrown out, fingerprints that rest on it must be found again"""
        for i in s.f.items: i._fp = None if i.up and (i._side is None) else i._fp
    def guard(s):
        f = free_mb(); mine = {'cpu': [], 'small': [], 'big': []}; [mine[j['lane']].append(n) for n, j in s.jobs.items()]
        if f < 1000 and mine['cpu']: s.kill(max(mine['cpu']), f'only {f} MB of memory were free')
        elif f < 600 and mine['big'] and not mine['cpu']: s.kill(mine['big'][0], f'only {f} MB of memory were free')
        return f
    def feed(s, free):
        lanes = [j['lane'] for j in s.jobs.values()]; al = s.a.alone; now = time.time(); lim = dict(turn=3000) if al else dict(turn=TURN, hard=HARD); f = s.f
        if now < s.cool: return
        if 'big' not in lanes and not s.a.no_big:
            need = {t: [i for i in t.caps + t.keys if id(i) in f.targets and id(i) not in s.dead and not i.done] for t in f.towns}; T = [t for t in f.towns if need[t] and id(t) not in s.dead]; T.sort(key=lambda t: not (t.done and t.have))
            for t in T:
                if not (t.done and t.have): s.start('big', 'town', [t], lock=not al, mb=6000, **({} if al else dict(hard=HARD))); break
                its = [i for i in need[t] if s.ready(i)]
                if its: s.start('big', 'views', its, lock=not al, blend=t.base + '.blend', mb=8000, **lim); break
        # sleigh pictures: small memory, beside the big step
        if lanes.count('small') < (2 if al and s.cores > 4 else 1):
            par = dict(cmd=s.small, nice=5 if al else 0, turn=600 if al else SMALL_TURN, mb=2000); L = s.left('light'); L = [i for i in L if s.ready(i)]
            if s.left('hero') and f.layers and not f.hero.have and s.open['layers']: s.busy(f.hero) or s.start('small', 'hero', [f.hero], **par)
            elif L: s.start('small', 'sleigh', L[:20], blend=None, **par)
            elif f.hero.done:
                if s.left('layers') and not f.hero.have: s.start('small', 'hero', [f.hero], **par)
                else:
                    q = [i for i in s.left('layers') if s.ready(i)][:60]; q and s.start('small', 'sleigh', q, blend=f.hero.base + '.blend', **par)
        room = lambda mb: lanes.count('cpu') < s.a.cpu and free - sum(max(0, j['mb'] - rss(j['p'].pid)) for j in s.jobs.values()) - 1200 > mb
        px = f.W * f.H; kmb = int(450 + 3 * 44 * px * f.cfg['key_scale'] ** 2 / 1e6 + 150 * px / 1e6)
        for k, do, mb, many in (('video', 'video', 400, 1), ('audio', 'video', 200, 1), ('clips', 'clips', int(300 + 500 * px / 921600), 1), ('joins', 'joins', int(300 + 150 * px * f.cfg['key_scale'] ** 2 / 1e6), 4), ('frames', 'frames', kmb, 48)):
            if not room(mb): continue
            q = [i for i in s.left(k) if s.ready(i)]
            if k == 'frames' and q:
                run = [q[0]]
                for i in q[1:]:
                    if i.par['frame'] != run[-1].par['frame'] + 1 or len(run) == many: break
                    run.append(i)
                w = s.first.setdefault(run[0].name, now); q = run if len(run) >= 12 or now - w > 45 or not s.left('layers') else []
            if q: s.start('cpu', do, q[:many], nice=10, mb=mb); lanes.append('cpu'); return
    def go(s):
        for g in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP): signal.signal(g, lambda *_: setattr(s, 'stop', True))
        seen = 0
        while not s.stop:
            s.reap(); free = s.guard(); s.feed(free); s.st.save()
            if time.time() - s.last > 300: s.last = time.time(); print(short(s), flush=True)
            if not s.jobs and time.time() > s.cool:
                if not any(s.left(k) for k in STAGES if k != 'town') or seen > 5: break
                seen += 1
            else: seen = 0
            time.sleep(.3)
        for n in list(s.jobs): s.kill(n, 'the run was stopped')
        for j in s.jobs.values(): j['p'].wait()
        s.reap(); s.st.save(); shutil.rmtree(f'{s.st.work}/tmp', ignore_errors=True); rest = {k: len([i for i in s.open[k] if not i.done]) for k in STAGES if k != 'town'}; return {k: v for k, v in rest.items() if v}
def rss(pid):
    """Memory in MB of a process and what it started"""
    try: kids = open(f'/proc/{pid}/task/{pid}/children').read().split(); return int(open(f'/proc/{pid}/statm').read().split()[1]) * 4 // 1024 + sum(rss(k) for k in kids)
    except (OSError, IndexError): return 0
def tail(p):
    try: L = [l.strip() for l in open(p, errors='replace') if l.strip()]; return L[-1][:300] if L else 'no message'
    except OSError: return ''
clock = lambda t: f'{int(t // 3600)}:{int(t % 3600 // 60):02d}:{int(t % 60):02d}'
def hours(t): return f'{t:.0f} s' if t < 100 else f'{t / 60:.0f} min' if t < 5400 else f'{t / 3600:.1f} h'
def left_time(f, items, cpus=2, alone=False):
    """Seconds left in each of the three lanes that work side by side, from measured seconds where there are any"""
    un = [i for i in items if not i.done]; E = {k: sum(i.est() for i in un if i.kind == k) for k in STAGES}; T = f.st.work + '/state/turns.jsonl'; L = [json.loads(l) for l in open(T)][-400:] if os.path.exists(T) else []; out = {}
    towns = [t for t in f.towns if any(not i.done and id(i) in map(id, un) for i in t.caps + t.keys)] if len(un) < 40000 else f.towns; E['town'] = sum(t.est() for t in towns if not t.have); load = [q['load'] for q in L if q['do'] == 'views' and q.get('load')]; load = sorted(load)[len(load) // 2] if load else 12
    big = E['town'] + E['light0'] + E['keys']; big += (len(towns) if alone else math.ceil((E['light0'] + E['keys']) / (TURN - load - 20))) * (load + 12) if big else 0; small = (E['hero'] if not f.hero.done else 0) + E['light'] + E['layers']; small *= 1.06; cpu = sum(E[k] for k in ('frames', 'joins', 'clips')) / max(cpus, 1); end = E['audio'] + E['video']
    for lane, v in (('big', big), ('small', small)):
        q = [x for x in L if x['lane'] == lane][-30:]; b, w = sum(x['busy'] for x in q), sum(x['wait'] for x in q); out[lane] = (v, v * (1 + w / b) if b > 60 else v)
    out['cpu'] = cpu, cpu; out['end'] = end, end; return out
def short(s): e = left_time(s.f, s.T, s.a.cpu, s.a.alone); n = {k: (sum(i.done for i in s.T if i.kind == k), sum(i.kind == k for i in s.T)) for k in ('keys', 'layers', 'frames')}; return f"{clock(time.time() - s.t0)}  " + ', '.join(f'{k} {a}/{b}' for k, (a, b) in n.items()) + f"; about {hours(max(e['big'][1], e['small'][1], e['cpu'][1]) + e['end'][1])} to go; {free_mb()} MB free; working on " + (', '.join(f"{j['do']} {j['items'][0].name}" for j in s.jobs.values()) or 'nothing')

# ---------- commands ----------
def make(a, read_only=False):
    root = os.path.abspath(a.project); work = os.path.abspath(a.work or f'{root}/build/film'); [os.makedirs(f'{work}/{d}', exist_ok=True) for d in ['state', 'state/jobs', 'deps', 'tmp', *STAGES]] if not read_only else None
    cfg = dict(DEFAULTS, **{k: v for k, v in (read_json(work + '/state/settings.json') or {}).items() if k in DEFAULTS})
    for q in a.set or ():
        k, v = q.split('=', 1); assert k in DEFAULTS, f'unknown setting {k}; there are {", ".join(DEFAULTS)}'; cfg[k] = type(DEFAULTS[k])(v)
    if not read_only: write_json(work + '/state/settings.json', cfg)
    lk = None
    if a.command in ('run', 'clean', 'verify', 'merge'):
        lk = open(work + '/state/run.lock', 'w')
        try: fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError: raise SystemExit('another make_film.py is working in ' + work)
    run = a.command in ('run', 'clean'); src = snapshot(root, work) if run else root; st = Store(src, work, read_only); st.set = cfg; f = Film(src, st, cfg); f.choose(a.part, a.only); f.lk = lk; return f
def table(f):
    print(f"{f.R.N} frames ({f.R.R} ride, {f.R.L} resting loop), {f.W}x{f.H}; key pictures {round(f.W * f.cfg['key_scale'])}x{round(f.H * f.cfg['key_scale'])}, {f.cfg['key_spp']} samples; {len(f.towns)} stretches; at most {f.lim} shopfronts in full detail in one stretch")
    for t in f.towns: q = t.q; print(f"  {t.name}  {q['f0'] / FPS:6.1f} to {q['f1'] / FPS:6.1f} s  {'street' if q['ground'] else 'air   '}  {len(t.keys):3d} key renders, {len(t.caps):2d} lights, {len(q['full']):2d} fronts in full ({q['full'][0] + ' to ' + q['full'][-1] if q['full'] else '-'}), looks at {' '.join(q['blocks'])}")
def status(f, a, plan=False):
    I = [i for i in f.items if id(i) in f.targets]; dn = [i.done for i in I]; f.st.learn(I); cp = a.cpu
    if plan: table(f)
    print(f"{'':10s}{'done':>7s} {'of':>6s}   {'seconds each':>12s}   left, one after another")
    for k in STAGES:
        q = [i for i in I if i.kind == k]
        if q: n = sum(i.done for i in q); av = sum(i.est() for i in q) / len(q); print(f"{k:10s}{n:7d} {len(q):6d}   {av:9.1f} {'(measured)' if k in f.st.pace else '(guess)   '} {hours(sum(i.est() for i in q if not i.done))}")
    e = left_time(f, I, cp, a.alone); print('three things go on side by side:'); [print(f'  {n:34s} {hours(v[0]):>8s}' + (f', {hours(v[1])} with the waiting for the lock seen lately' if v[1] > v[0] * 1.05 else '')) for n, v in (('town scenes, light, key pictures', e['big']), ('sleigh pictures', e['small']), (f'frames and clips, {cp} at a time', e['cpu']), ('sound, video, last check', e['end']))]
    shared = max(e['big'][1], e['small'][1], e['cpu'][1]) + e['end'][1]; print(f"time left: at least {hours(shared)}, at most {hours(e['big'][1] + e['small'][1] + e['cpu'][1] + e['end'][1])} (they share {os.cpu_count()} cores)"); b = a_disk(f, I); du = shutil.disk_usage(f.st.work if os.path.isdir(f.st.work) else ROOT).free / 1e9; print(f'disk: about {b:.0f} GB more needed, {du:.0f} GB free' + ('   NOT ENOUGH' if b > du else ''))
    lk = f.st.work + '/state/run.lock'
    if os.path.exists(lk) and a.command == 'status':
        with open(lk) as q:
            try: fcntl.flock(q, fcntl.LOCK_SH | fcntl.LOCK_NB); print('no run is working at the moment')
            except BlockingIOError:
                print('a run is working now:')
                for p in sorted(os.listdir(f.st.work + '/state/jobs')):
                    if p.endswith('.log') and os.path.exists(f'{f.st.work}/state/jobs/{p[:-4]}.json'): print('  ', p[7:-4], '-', tail(f'{f.st.work}/state/jobs/{p}'))
    P = f.problems(); print(f'{len(P)} things to look at:' if P else 'checks so far: nothing to report'); [print('  ', x) for x in P[:40]]
    if f.joins and any(j.done for j in f.joins): print('joins measured (largest patch difference, of 255):', ', '.join(f"{j.par['frame'] / FPS:.1f} s {j.side['info']['shift']:.1f}" for j in f.joins if j.done))
    if f.audio is None: print('there is no soundtrack at', f.cfg['music'], 'yet: the video waits for it')
def a_disk(f, I):
    """GB still to be written, from the size of what is there"""
    g = dict(town=1000, keys=16 * f.W * f.H * f.cfg['key_scale'] ** 2 / 3.69e6, light0=5, light=6, layers=2 * f.W * f.H / 921600, frames=1.5 * f.W * f.H / 921600, clips=5, video=4000)
    for k in g:
        q = [sum(v[0] for v in i.side['files'].values()) / 1e6 for i in I if i.kind == k and i.done]
        if q: g[k] = sum(q) / len(q)
    return sum(g.get(i.kind, 0) for i in I if not i.done) / 1e3
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('command', choices='plan run status verify merge clean selftest _step'.split()); p.add_argument('dirs', nargs='*'); p.add_argument('--alone', action='store_true'); p.add_argument('--part'); p.add_argument('--only'); p.add_argument('--work'); p.add_argument('--project', default=ROOT); p.add_argument('--set', nargs='+', action='extend'); p.add_argument('--out'); p.add_argument('--cpu', type=int, default=max(1, os.cpu_count() // 2), help='frame and clip workers beside the rendering'); p.add_argument('--no-big', action='store_true', help='nothing that needs the render lock'); a = p.parse_args()
    if a.command == '_step': return step(a.dirs[0])
    if a.command == 'selftest': return selftest(*a.dirs)
    root = os.path.abspath(a.project); work = os.path.abspath(a.work or f'{root}/build/film')
    if a.command in ('plan', 'status'):
        f = make(a, True); status(f, a, a.command == 'plan'); return
    if a.command == 'merge': return merge(a, work)
    if a.command == 'verify':
        st = Store(root, work); bad = n = 0
        for k in STAGES:
            for j in sorted(os.listdir(f'{work}/{k}')) if os.path.isdir(f'{work}/{k}') else ():
                if j.endswith('.json'): n += 1; bad += st.check(k, j[:-5], True) is None
        st.save(); print(n, 'finished items read again,', bad, 'damaged'); return
    f = make(a)
    if a.command == 'clean':
        keep = {f'{i.kind}/{i.name}.{i.fp}' for i in f.items if i.fp}; b = 0
        for k in STAGES:
            for q in os.listdir(f'{work}/{k}'):
                m = re.match(r'(.+?\.[0-9a-f]{12})', q)
                if not m or f'{k}/{m[1]}' not in keep or k == 'town' and q.endswith('.blend') and all(i.done for t in f.towns if q.startswith(t.name) for i in t.keys + t.caps): p = f'{work}/{k}/{q}'; b += os.path.getsize(p); os.remove(p)
        print('freed', round(b / 1e9, 2), 'GB'); return
    b, du = a_disk(f, [i for i in f.items if id(i) in f.targets]), shutil.disk_usage(work).free / 1e9
    if b > du: print(f'note: about {b:.0f} GB will be needed and {du:.0f} GB are free')
    if a.part: print(f'part {a.part}: film seconds {f.range[0] / FPS:.1f} to {f.range[1] / FPS:.1f}')
    f.st.learn(f.items); shutil.rmtree(work + '/tmp', ignore_errors=True); os.makedirs(work + '/tmp'); [os.remove(f'{work}/state/jobs/{q}') for q in os.listdir(work + '/state/jobs')]; r = Run(f, a, f.src); rest = r.go(); P = f.problems()
    for x in P[:20]: print('look at:', x)
    if rest: print('not finished:', ', '.join(f'{v} {k}' for k, v in rest.items()) + ('' if r.stop else '' if f.audio else '; no soundtrack at ' + f.cfg['music'])); sys.exit(130 if r.stop else 1)
    if a.part or a.only or not f.video: print('this part is finished'); return
    out = os.path.abspath(a.out or f'{root}/build/steamboat.mp4'); t = out + '.part'
    if os.path.exists(t): os.remove(t)
    try: os.link(f.video.base + '.mp4', t)
    except OSError: shutil.copyfile(f.video.base + '.mp4', t)
    os.replace(t, out); i = f.video.side['info']; print(f"finished: {out}, {i['seconds'] / 3600:.3f} h, {i['mb']:.0f} MB; {len(P)} things to look at")
def merge(a, work):
    """Only complete, undamaged items are taken; what is already here stays"""
    n = bad = 0; mine = Store(a.project, work)
    for d in a.dirs:
        st = Store(a.project, os.path.abspath(d), True)
        for k in ['deps', *STAGES]:
            os.makedirs(f'{work}/{k}', exist_ok=True)
            for j in sorted(os.listdir(f'{d}/{k}')) if os.path.isdir(f'{d}/{k}') else ():
                if not j.endswith('.json'): continue
                if k == 'deps': os.path.exists(f'{work}/{k}/{j}') or (read_json(f'{d}/{k}/{j}') and shutil.copyfile(f'{d}/{k}/{j}', f'{work}/{k}/{j}')); continue
                if mine.check(k, j[:-5]): continue
                side = st.check(k, j[:-5])
                if not side: bad += 1; continue
                for e in side['files']:
                    if os.path.exists(f'{d}/{k}/{j[:-5]}{e}'): p = f'{work}/{k}/{j[:-5]}{e}'; shutil.copyfile(f'{d}/{k}/{j[:-5]}{e}', p + '.part'); os.replace(p + '.part', p)
                write_json(f'{work}/{k}/{j}', side); n += 1
    mine.save(); print(n, 'items taken,', bad, 'left out because they were incomplete or damaged')
if __name__ == '__main__': main()
