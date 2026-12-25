#!/usr/bin/env python3
"""One command from the scene to the finished video. Stop it whenever you like (Ctrl-C, kill, power cut) and give it again: it goes on where it was.

make_film.py plan                the stretches, key pictures and expected hours; renders nothing
make_film.py run                 makes everything that is missing, then the video build/steamboat.mp4
make_film.py status              what is done, what is left, how long that takes at the measured pace; may be asked while run is working
make_film.py verify              reads every finished file again and throws out damaged ones (run also notices files that changed)
make_film.py merge DIR ...       takes finished items from other machines' work folders (copying those folders over this one does the same)
make_film.py clean               deletes results that the present scene and settings no longer use
make_film.py selftest DIR [step] a toy film of a few seconds through the whole chain, with kills, a changed module, damaged files, two machines

  --alone          this machine is ours: Blender keeps the render lock as long as it likes (otherwise under 5 minutes a turn)
  --thin           for a small disk: throws away key pictures and sleigh pictures as soon as every frame made from them is finished (halves the
                   space needed; but if a grading or blending change comes later, they must all be rendered again)
  --part i/n       only part i of n of the work; every machine needs the same files and settings. Copy the work folders together, then run once more
  --only a-b       only the film between seconds a and b, without the video at the end
  --work DIR       default build/film
  --set k=v ...    settings, remembered in the work folder; see DEFAULTS below. A changed setting redoes only what it touches

Stages: hero (the sleigh's scene), life (places for the small movements), crest (the snow the sleigh comes to rest on), slope (the hill with its chairlift); town (one stretch's scene) > keys (pictures of the still town) and light (what lights the sleigh, light0 raw, light baked) > layers (the sleigh) and chairs (the moving chairs of the lift, only while they are in the picture)
> frames (combined, with the small movements of life.py, snow, colour) > joins (measured difference where two stretches meet) and clips > audio > video. Every result is WORK/stage/name.FINGERPRINT.*
with a .json written last. The fingerprint covers the code, scene modules, route, settings and results it came from, so an unfinished, stale or damaged
file is never taken for a good one, and a change redoes what depends on it and nothing else."""
import sys, os, json, time, math, hashlib, ast, io, re, tokenize, signal, subprocess, fcntl, threading, shutil, argparse, base64, socket, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); FPS = 24
DEFAULTS = dict(
    size='1280x720', key_scale=2., key_spp=4, key_spacing=2., still_passes=8,      # still_passes: a picture that stands on screen for long is the mean of this many renders
    layer_spp=16, chair_spp=16, light_spacing=20., light_size=768, light_spp=24, overlap=2, max_full=26, full_px=390., max_keys=120,  # cycle: resting loops until smoke, cars and snow repeat (the sleigh repeats every loop); overlap: key intervals shared by two stretches; full_px: a front larger than this (pixels at 1280 wide) is built in full detail
    fstop=3.2, shutter=.5, rides=4, every=3600., cycle=5, fade=5., crf=18, preset='slow', music='build/music/soundtrack.flac', clip=240)
# herolayer.street instead of the usual shadow picture, in frames of this route: (first changed, first wholly so, last wholly so, first unchanged again). Begin and end where the usual picture is clean
STREETS = ((503, 517, 640, 652),          # climbing away from the first street: a dark speck on the open snow beside a tree
           (1632, 1648, 1783, 1800),      # coming down over the street: glare on trees and a lamp at the left
           (3732, 3748, 3916, 3932))      # climbing away over the lit trees of the main street: from 3751 their trunks were black
SMOKE = (975, 986), (1148, 1196), (1221, 1243)      # frames in which the smoke of a near chimney vanished in one frame, because life.smoke leaves out a chimney that is itself out of the picture (near_smoke)
# where the change from one light capture to the next showed as a jump of the reflections in the red lacquer: (first frame with the new surroundings, frames of slow change before it, and from it on), herolayer.crossfade
FADES = ((1734, 20, 41), (3808, 0, 30), (3890, 0, 15))      # the slope needs none: its jumps came from invented snow, see TRUE. Over the town the new surroundings really are brighter: hold the old ones and go over late. A range ends where the next capture begins, and never overlaps with TRUE, whose picture would replace the mixed one
# frames of this route whose sleigh is rendered among measured ground only (herolayer.true_ground): high over a steep slope a light capture saw less than half of the snow patch, and the level sheet that filled the rest
# swept over the red lacquer when the sleigh climbed past its height: (first, first no longer). Begin and end where both ways look the same
TRUE = (3905, 4005), (4854, 5497)
SPIKES = (5399, 5408, 5409, 5415, 5419, 5420, 5427, 5441, 5442, 5443, 5445, 5447, 5450, 5454, 5456, 5457, 5464, 5471, 5475, 5483, 5490, 5494, 5495)      # frames whose snow for the shadow has a spike (see herolayer.sound), found with find_spikes.py on the finished light
CALM = 4854, 5401      # frames of the high flight over the ski slope whose shadow picture is cleaned of thin outlines (herolayer.unlined) when the frame is put together; from 8.7 m above the snow downwards no longer
BIG_LOCK = os.environ.get('FILM_BIG_LOCK', '/tmp/blender-render.lock'); TURN = 270; HARD = 292; SMALL_TURN = 230
STAGES = 'hero life crest slope town light0 light keys layers chairs frames joins clips audio video'.split(); LANE = dict(hero='small', town='big', light0='big', keys='big', light='small', layers='small', life='small', crest='small', slope='small', chairs='small')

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
def touched(n):
    """Names that a loop or += at the top of a module changes: it counts for whoever uses one of them. None if that is not clear"""
    out = set(); base = lambda q: base(q.value) if isinstance(q, (ast.Subscript, ast.Attribute)) else q.id if isinstance(q, ast.Name) else None
    for q in ast.walk(n):
        if isinstance(q, (ast.Assign, ast.AugAssign)): out |= {base(t) for t in (q.targets if isinstance(q, ast.Assign) else [q.target])}
        elif isinstance(q, ast.Expr): out.add(base(q.value.func) if isinstance(q.value, ast.Call) and isinstance(q.value.func, ast.Attribute) else None)
    return out if out and None not in out else None
class Code:
    """Fingerprints of program parts. whole(): modules with everything they import from this project; part(): only the named functions of a module and what they use in it."""
    def __init__(s, root): s.root = root; s.dirs = [root + '/blender', root + '/scripts']; s.m, s.li, s.ha = {}, {}, {}
    def path(s, mod): return next((p for d in s.dirs for p in (f"{d}/{mod.replace('.', '/')}.py",) if os.path.exists(p)), None)
    def load(s, mod):
        if mod not in s.m:
            text = open(s.path(mod), encoding='utf8').read(); L = text.splitlines(keepends=True); T = ast.parse(text); st = []
            for n in T.body:      # several short statements may share a line: cut exactly
                a = min([n.lineno] + [d.lineno for d in getattr(n, 'decorator_list', [])]); seg = '\n'.join(L[a - 1:n.end_lineno]) if isinstance(n, (ast.FunctionDef, ast.ClassDef)) else ast.get_source_segment(text, n)
                names = {n.name} if isinstance(n, (ast.FunctionDef, ast.ClassDef)) else {q.id for t in n.targets for q in ast.walk(t) if isinstance(q, ast.Name)} if isinstance(n, ast.Assign) and all(isinstance(q, (ast.Name, ast.Tuple)) for q in n.targets) else touched(n) if isinstance(n, (ast.For, ast.AugAssign)) else None
                main = isinstance(n, ast.If) and '__name__' in ast.dump(n.test); doc = isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)
                if not main and not doc: st.append((names, {q.id for q in ast.walk(n) if isinstance(q, ast.Name)}, n, seg))
            s.m[mod] = text, st
        return s.m[mod]
    def imports(s, nodes):
        out = set()
        for n in nodes:
            for q in ast.walk(n):
                if isinstance(q, ast.Import): out |= {a.name for a in q.names}
                elif isinstance(q, ast.ImportFrom) and q.module: out |= {q.module} | {f'{q.module}.{a.name}' for a in q.names}
        return {m for m in out if s.path(m)}
    def links(s, m):
        if m not in s.li: s.li[m] = s.imports([n for _, _, n, _ in s.load(m)[1]])
        return s.li[m]
    def borrowed(s, m, of='hero'):
        """The functions that a module takes out of hero.py by name (a shop's carved figures use its modelling tools), or None if it uses it in another way.
        They alone count then: the sleigh changes often, and that must not rebuild the town"""
        N = [q for _, _, n, _ in s.load(m)[1] for q in ast.walk(n)]; F = {a.name for q in N if isinstance(q, ast.ImportFrom) and q.module == of for a in q.names}; own = {x for names, *_ in s.load(of)[1] for x in names or ()}
        return F if F and F <= own and not any(isinstance(q, ast.Import) and of in [a.name for a in q.names] for q in N) else None
    def closure(s, mods, skip=('journey',), loans=None):
        todo, got = set(mods), set()
        while todo:
            m = todo.pop()
            if m in got or m in skip: continue
            got.add(m); L = s.links(m); F = s.borrowed(m) if loans is not None and m != 'hero' and 'hero' in L else None
            if F: loans |= F; L = (L | s.links('hero')) - {'hero'}
            todo |= L
        return got
    def whole(s, mods, skip=('journey',)):
        loans = set(); out = {m: s.ha.get(m) or s.ha.setdefault(m, h(tokens(s.load(m)[0]))) for m in sorted(s.closure(mods, skip, loans))}
        if loans and 'hero' not in out: out['hero:' + ','.join(sorted(loans))] = s.part('hero', loans)
        return out
    def pick(s, mod, roots, without=()):
        st = s.load(mod)[1]; use, want, had = [], set(roots), None
        missing = set(roots) - {n for names, *_ in st for n in names or ()}; assert not missing, f'{mod}.py no longer has {missing}: make_film.py must be adapted'
        while had != len(use):
            had = len(use); use = [q for q in st if q[0] is None and not isinstance(q[2], (ast.Import, ast.ImportFrom)) or q[0] and q[0] & want]; want |= {x for q in use for x in q[1]} - set(without)
        return use
    def part(s, mod, roots, without=()): return h([tokens(q[3] + '\n') for q in s.pick(mod, roots, without)])
    def text(s, *names):
        """Only these functions of this program, without its helpers: tidying the conductor must not throw away days of rendering"""
        q = [tokens(q[3] + '\n') for q in s.load('make_film')[1] if q[0] and q[0] & set(names)]; assert len(q) == len(names), names; return h(q)
    def const(s, mod, name):
        """A table or list written out in a module, read without running the module"""
        for names, _, n, seg in s.load(mod)[1]:
            if names and name in names: ns = {'__builtins__': {'dict': dict}}; exec(seg, ns); return ns[name]
    def dictkeys(s, mod, name): return [ast.literal_eval(k) for names, _, n, _ in s.load(mod)[1] if names and name in names and isinstance(n.value, ast.Dict) for k in n.value.keys]
    def uses(s, mods, of='journey'):
        """Which names of the route the scene modules look at"""
        N = lambda m: [n for _, _, n, _ in s.load(m)[1]]
        out = {q.attr for m in mods if of in s.links(m) for n in N(m) for q in ast.walk(n) if isinstance(q, ast.Attribute) and isinstance(q.value, ast.Name) and q.value.id in ('J', of)}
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
    def fp0(s):
        if not hasattr(s, '_f0'): s._f0 = h(s.kind, s.parts)
        return s._f0
    def make_fp(s, ids): d = read_json(f'{s.st.work}/deps/{s.kind}-{s.fp0}.json'); return d and h(s.fp0, [(f, s.st.data(f)) for f in d['files']])
    @property
    def have(s): return s.done and all(os.path.exists(s.base + e) for e in s.side['files']) and s.st.good(s.kind, f'{s.name}.{s.fp}', s.side)      # the scene file may have been deleted to save space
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
        if isinstance(side, dict) and {'id', 'files', 'info'} <= set(side) and s.good(kind, stem, side, deep, kind == 'town' or side.get('thrown', False)): return side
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
        return dict(hero=60, life=40, crest=30, town=200, light0=100, light=8, keys=70 + 90 * k, layers=3 + 9 * px * s.set['layer_spp'] / 16, slope=40, chairs=1.5 + 2.5 * px * s.set['chair_spp'] / 16, frames=3.5 * px, joins=5, clips=30 * px * s.set['clip'] / 240, audio=240, video=120)[kind]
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
        k = h(code.whole(['journey'], ()), code.part('keys', ['plan']), st.set['key_spacing'], [st.data(f) for f in ('build/steamboat/dem_near.npz', 'build/steamboat/dem_far.npz')]); p = f'{st.work}/state/route-{k}.npz'; s.id = k
        try: z = dict(np.load(p))
        except Exception:
            T = np.arange(-1, s.N + 2) / FPS; cam = lambda t: (lambda c: np.r_[c[0], c[1], c[2]])(J.camera(t)); z = dict(cam=np.array([cam(t) for t in T]), half=np.array([cam(t + st.set['shutter'] / FPS) for t in T]) if st.set['shutter'] else 0, pose=np.array([np.r_[(lambda q: [*q[0], *q[1:]])(J.sleigh(t)), J.gait(t)] for t in T], float), way=np.array([J.at(t)[1] for t in T], float), shutter=st.set['shutter'], plan=keys.plan(st.set['key_spacing'], 0, s.N))
            if os.path.isdir(f'{st.work}/state'): t = f'{p}.{os.getpid()}.npz'; np.savez(t, **z); os.replace(t, p)
        if float(z['shutter']) != st.set['shutter']: z['half'] = np.array([np.r_[J.camera(t)[0], J.camera(t)[1], J.camera(t)[2]] for t in np.arange(-1, s.N + 2) / FPS + st.set['shutter'] / FPS])
        s._c, s._h, s.pose, s.way, s.plan = z['cam'], z['half'], z['pose'], z['way'], [int(k) for k in z['plan'] if k <= s.N]
    def cam(s, f, late=False): return (s._h if late else s._c)[f + 1]
    def still(s, a, b): import numpy as np; return bool(np.abs(s.cam(a) - s.cam(b)).max() < 1e-4)
    def look(s, f, W, H, late=False): c = s.cam(f, late); return s.keys.look(c[:3], c[3:6], c[6], W, H)
    def sees(s, f, P):
        """Points in the world -> picture x, y (at 1280x720) and distance along the view"""
        import numpy as np; k = s.look(f, 1280, 720); M = np.array(k['M']); q = (np.asarray(P, float) - M[:3, 3]) @ M[:3, :3]; F = k['lens'] / 36 * 1280; z = -q[..., 2]; n = np.maximum(z, .5); return 640 + F * q[..., 0] / n, 360 - F * q[..., 1] / n, z
QUARTERS = dict(aspen='blocks.aspen', home='blocks.aspen_house', oldtown='blocks.oldtown', valley='blocks.valley')      # what film.VIEW calls the detailed quarters beside Lincoln
HEAVY = lambda n: 1 + .25 * max(0, n - 1)      # a picture with more quarters in the scene takes longer: 95 to 119 s with one of them, 211 s with four
class Film:
    """All items of the film and how they hang together"""
    def __init__(s, src, st, cfg):
        import numpy as np; s.st, s.src, s.cfg = st, src, cfg; st.set = cfg; st.size = s.W, s.H = tuple(map(int, cfg['size'].split('x'))); C = s.code = Code(src); s.R = R = Route(st, C); s.missing_music = False; s.slope = None
        # --- key pictures: where they are taken; places that the camera does not leave share one
        s.kf = kf = np.array(R.plan); s.same = {}
        for k in kf: s.same[int(k)] = next((q for q in s.same.values() if R.still(q, k)), int(k))
        s.long = {k for k in set(s.same.values()) if sum(R.still(k, f) for f in range(0, R.N, 6)) * 6 > 1.5 * FPS}
        s.cuts()
        # --- code fingerprints
        land = [n for n in ('settle', 'snow') if any(q[0] and n in q[0] for q in C.load('film')[1])]      # film.py stands the team in the snow of the crest, at the very end of the route
        way_end = R.way[1:] - R.J.A_[-1] if land else np.full(R.N + 1, -1e3); crest = way_end >= -62      # how far the end of the route is
        tools = dict(key=(C.part('keys', ['look', 'shoot', 'film_cam']), C.part('fast', ['apply'] + ['far_bulbs'] * any(q[0] == {'far_bulbs'} for q in C.load('fast')[1]))), cap=(C.part('herolayer', ['capture']), C.part('fast', ['quiet_emitters'])), pose=[C.part('film', ['pose'], land), C.part('film', ['pose'])], bake=(C.part('herolayer', ['bake']), C.part('fast', ['quiet_emitters'])),
                     layer=(C.part('herolayer', ['attach', 'layers', 'setup', 'keyed', 'sideways']), C.part('fast', ['thin_fur', 'quiet_emitters'])), look=(C.whole(['warp', 'grade']), C.part('herolayer', ['lay']), [(f, st.data('blender/' + f)) for f in sorted(os.listdir(src + '/blender')) if f.endswith('.c')], C.text('picture'), C.path('life') and h(tokens(C.load('life')[0]))),
                     join=C.text('do_join'), clip=C.text('do_clip'), video=C.text('do_video'), build=(C.text('do_town'), C.part('lean', ['lean'])), hero=C.text('do_hero'))
        build = C.pick('film', ['build']); base = C.imports([q[2] for q in build]) - {'hero', 'journey', 'fast', 'lean', 'film'}; built = C.part('film', ['build'])
        s.hero = Scene(st, 'hero', 'sleigh', [tools['hero'], C.whole(['hero'])]); s.life = Scene(st, 'life', 'places', [C.part('life', ['bake']), C.whole(['terrain'])]) if C.path('life') else None
        s.crest = Scene(st, 'crest', 'snow', [C.text('do_crest'), C.whole(['terrain']), rd(R.J.P[-1][:2], 2)]) if land else None; q = R.J.A_[-1] + np.arange(-34, .01, .5) if land else 0; end = rd(np.r_[np.interp(q, R.J.A_, R.J.P[:, 0]), np.interp(q, R.J.A_, R.J.P[:, 1]), R.J.way(R.J.ARR)[:2]], 3) if land else 0
        s.chairs = s.plan_lift() if C.path('liftlayer') else {}
        # --- stretches
        s.towns = []
        built = C.part('film', ['build'], ['VIEW', 'CLOSE', 'parts']) if s.view else built      # which quarters are in it counts by itself, so that a corrected time does not redo everything
        for q in s.stretch:
            mods = (base - {m for k, m in QUARTERS.items() if s.view and k not in q['parts']} - ({'blocks.rooftops'} if s.view and 'lincoln' not in q['parts'] else set())) | {'blocks.' + b for b in q['blocks']}; code = C.whole(mods); q['mods'] = sorted(code); use = sorted(C.uses([m for m in code if ':' not in m])); parts = dict(tool=tools['build'], film=built, code=code, route={n: s.route_value(n) for n in use + ['Z', 'trail'] if n}, full=q['full'], ground=q['ground'], y0=rd(q['y0'], 2), end=end)
            if s.view: parts.update(quarters=q['parts'], near=q['near'])
            t = Scene(st, 'town', f"t{q['f0']:05d}-{q['f1']:05d}", parts, t0=q['t0'], t1=q['f1'] / FPS, full=q['full'], quarters=' '.join(q['parts']), W=s.W, H=s.H); t.q = q; t.weight = 1 + .35 * max(0, len(q['parts']) - 1); t.keys, t.caps = [], []; s.towns.append(t)
        s.keys = {}
        for n, t in enumerate(s.towns):
            for k in t.q['keys']:
                f = s.same[k]; ps = cfg['still_passes'] if f in s.long else 1; c = R.look(f, s.W, s.H); now = rd(max(way_end[min(f, R.N)], -60), 2)      # the tracks in the snow of the crest reach as far as the sleigh has come
                if (n, f) in s.keys: continue
                s.keys[n, f] = [Item(st, 'keys', f'k{f:05d}' + (f'p{p:02d}' if ps > 1 else ''), [tools['key'], rd(c['M']), rd(c['lens']), s.W, s.H, cfg['key_scale'], cfg['key_spp'], p, now], [t], now=now, cam=c, scale=cfg['key_scale'], spp=cfg['key_spp'], seed=p) for p in range(ps)]; [setattr(i, 'weight', HEAVY(len(t.q['parts']))) for i in s.keys[n, f]]; t.keys += s.keys[n, f]
        # --- what lights the sleigh: looked at every so many metres of its way
        W = R.way[1:]; last = int(np.argmax(W >= W[-1] - .02)); clr = R.pose[1:, 2] - np.array([R.J.near(p[1], p[0])[0] for p in R.pose[1:]]); l = np.r_[0, np.cumsum(np.diff(W) / (cfg['light_spacing'] * np.clip(clr[1:] / 6, 1, 4)))]
        cf = sorted({0, last} | {int(np.searchsorted(l, v)) for v in np.linspace(0, l[last], max(2, math.ceil(l[last]) + 1))[1:-1]}); s.cf = np.array([f for i, f in enumerate(cf) if i == 0 or f == last or last - f > 3]); s.light = {}
        for f in map(int, s.cf):
            n = s.home(f); raw = Item(st, 'light0', f'c{f:05d}', [tools['cap'], cfg['light_size'], cfg['light_spp'], rd(R.pose[f + 1], 4), tools['pose'][int(crest[f])]], [s.towns[n]], now=rd(way_end[f]), frame=f, tool=h(tools['cap'], cfg['light_size'], cfg['light_spp']), size=cfg['light_size'], spp=cfg['light_spp']); s.towns[n].caps.append(raw); s.light[f] = Item(st, 'light', f'c{f:05d}', [tools['bake']], [raw], raw=lambda raw=raw: raw.base); s.light[f].raw = raw
        # --- the sleigh, the frames
        s.layers, s.frames = [], []; steep = s.steep(); even = C.part('herolayer', ['even']) if steep else None; town = s.streets(); sound = C.part('herolayer', ['sound']); true = C.part('herolayer', ['true_ground']); truly = lambda f: any(q <= f < v for q, v in TRUE); street = C.part('herolayer', ['street']) if town else None
        for f in range(R.N):
            i = int(np.searchsorted(s.cf, f, 'right')) - 1; a = int(s.cf[i]); b = int(s.cf[i + 1]) if i + 1 < len(s.cf) else None; mix = 0. if b is None else float((W[f] - W[a]) / max(W[b] - W[a], 1e-6))
            if mix < 1e-6: b = None
            A, B = s.light[a], s.light.get(b); s.layers.append(Item(st, 'layers', f'f{f:05d}', [tools['layer'], tools['pose'][int(crest[f])], rd(R._c[f:f + 3]), rd(R.pose[f:f + 3]), f, rd(R.J.LOOP), rd(mix), s.W, s.H, cfg['layer_spp']] + [['even', even, steep.get(f)]] * (f in steep) + [['street', street, town.get(f)]] * (f in town and f not in steep) + [['sound', sound]] * (f in SPIKES) + [['true', true]] * truly(f) + [['fade', C.part('herolayer', ['crossfade']), s.fade(f, mix)]] * (b is not None and s.fade(f, mix) > 0), [s.hero, A, B, s.crest if crest[f] else None], crest=lambda f=f: s.crest.base + '.npz' if crest[f] else None, frame=f, a=lambda A=A: A.base, b=lambda B=B: B and B.base, mix=mix, W=s.W, H=s.H, spp=cfg['layer_spp'], even=steep.get(f), sound=f in SPIKES, true=truly(f), street=None if f in steep else town.get(f), fade=s.fade(f, mix) if b is not None else 0.))
        loops = max(1, round((cfg['every'] * FPS - R.R) / R.L)); s.cyc = cyc = max(1, min(int(cfg['cycle']), loops))      # the still town and the sleigh of the first resting loop serve all the others
        for f in range(R.N + (cyc - 1) * R.L):
            real, f = f, f if f < R.N else R.R + (f - R.R) % R.L; sc, up = [], []
            for n, w in s.cover(f):
                m = s.between(n, f); ks = [s.keys[n, k] for k, _ in m]; up += [q for k in ks for q in k]; sc.append(dict(keys=ks, u=[v for _, v in m], w=w))
            late = R.look(f, s.W, s.H, True) if cfg['shutter'] and not R.still(f, min(f + 1, R.N)) else None; cam = R.look(f, s.W, s.H); foc = float(np.linalg.norm(R.pose[f + 1, :3] - R.cam(f)[:3])); lay, ch = s.layers[f], s.chairs.get(f)
            par = dict(frame=real, period=60 * cyc, W=s.W, H=s.H, cam=cam, late=late, fstop=cfg['fstop'], focus=foc, layer=lambda lay=lay: lay.base, lift=lambda ch=ch: ch and ch.base, scenes=lambda sc=sc: [dict(u=q['u'], w=q['w'], keys=[dict(cam=k[0].par['cam'], files=[i.base + '.exr' for i in k]) for k in q['keys']]) for q in sc])
            s.frames.append(Item(st, 'frames', f'f{real:05d}', [tools['look'], cyc, rd(cam['M']), rd(R.cam(f)[3:]), late and rd(late['M']), real, rd(foc, 3), cfg['fstop'], [(len(q['keys']), rd(q['u']), rd(q['w'])) for q in sc], s.W, s.H] + [s.lift_look] * bool(ch) + [['calm', C.part('herolayer', ['unlined', 'calm'])]] * (CALM[0] <= real < CALM[1]) + [['smoke', C.text('near_smoke')]] * any(a <= real < b for a, b in SMOKE), up + [lay, s.life, ch], calm=CALM[0] <= real < CALM[1], smoke=any(a <= real < b for a, b in SMOKE), life=lambda: s.life and s.life.base + '.npz', **par)); s.frames[-1].weight = 1. if late else .4
        # --- joins
        s.joins = []
        for n in range(len(s.towns) - 1):
            for k in sorted(set(s.towns[n].q['keys']) & set(s.towns[n + 1].q['keys'])): a, b = (s.keys[m, s.same[k]] for m in (n, n + 1)); s.joins.append(Item(st, 'joins', f'j{k:05d}', [tools['join']], a + b, a=lambda a=a: [i.base + '.exr' for i in a], b=lambda b=b: [i.base + '.exr' for i in b], frame=k))
        # --- clips: as scripts/assemble_video.py, in short pieces
        X = round(cfg['fade'] * FPS); q = cfg['clip']; r = R.R; enc = [tools['clip'], cfg['crf'], cfg['preset'], s.W, s.H]; assert 0 < X < min(R.R, R.L), 'the fade must be shorter than the ride and the resting loop'
        def clip(name, kind, F, G=()): c = Item(st, 'clips', name, enc + [kind, len(F)], [s.frames[f] for f in (*F, *G)], mode=kind, n=len(F), crf=cfg['crf'], preset=cfg['preset'], W=s.W, H=s.H, files=lambda: [(s.frames[f].base + '.png', s.frames[f].side['files']['.png'][1]) for f in (*F, *G)]); c.weight = len(F) / q; c.n = len(F); c.F = (*F, *G); return c
        cut = lambda a, b, w: [clip(f'{w}{i:05d}', 'plain', range(i, min(i + q, b))) for i in range(a, b, q)]
        s.open, s.ride, s.rest, s.back = clip('open', 'open', range(X)), cut(X, r, 'ride'), [cut(r + i * R.L, r + (i + 1) * R.L, 'rest') for i in range(cyc)], clip('back', 'back', range(r + loops % cyc * R.L, r + loops % cyc * R.L + X), range(X)); s.clips = [s.open] + s.ride + sum(s.rest, []) + [s.back]; seq = []
        for i in range(int(cfg['rides'])): seq += [s.back if i else s.open] + s.ride + sum((s.rest[j % cyc] for j in range(loops)), [])
        s.seq = seq; s.total = sum(c.n for c in seq); mus = cfg['music'] if os.path.isabs(cfg['music']) else f"{s.src}/{cfg['music']}"; s.audio = s.video = None; s.loops = loops
        if os.path.exists(mus):
            s.audio = Item(st, 'audio', 'music', [st.data(cfg['music']) if not os.path.isabs(cfg['music']) else filehash(mus), s.total, tools['video']], [], music=os.path.realpath(mus), seconds=s.total / FPS)
            probe = [(0, None), (X + (r - X) // 2, None), (r, None), (r + (R.L if loops > 1 else 0), None)] + ([(r + loops * R.L + X // 2, 'mix'), (r + loops * R.L + X, None)] if cfg['rides'] > 1 else []) + [(s.total - 1, None)]
            s.video = Item(st, 'video', 'film', [tools['video'], [c.name for c in seq]], s.clips + [s.audio], order=lambda: [c.base + '.mp4' for c in seq], audio=lambda: s.audio.base + '.m4a', total=s.total, W=s.W, H=s.H, probe=lambda: [(n, m, [s.frames[f].base + '.png' for f in s.shown(n, X)]) for n, m in probe if n >= X])
        s.items = [s.hero, *[i for i in (s.life, s.crest, s.slope) if i], *s.towns, *[c for t in s.towns for c in t.caps], *s.light.values(), *[k for v in s.keys.values() for k in v], *s.layers, *s.chairs.values(), *s.frames, *s.joins, *s.clips, *[i for i in (s.audio, s.video) if i]]
        s.targets = set(map(id, s.items))
    def plan_lift(s):
        """The chairs of the lift: one small scene for the whole film and one layer for every frame that shows some; the first resting loop serves all the others"""
        C, R, st, cfg = s.code, s.R, s.st, s.cfg; land = C.whole(['terrain']); seen = lift_seen(st, s.src, h(land, R.id, C.part('liftlayer', ['seen'])), R.N)
        s.lift_look = C.part('liftlayer', ['lay']), C.text('with_lift')
        if not seen['k'].any(): return {}
        assert seen['ok'], 'the lift does not stand as before after one resting loop: its chairs would jump there (journey.LOOP must be whole minutes, see terrain.lift_places)'
        s.slope = Scene(st, 'slope', 'lift', [C.text('do_slope'), C.part('liftlayer', ['build']), land, C.part('film', ['sky']), C.part('blocks.valley', ['carve'])]); tool = C.part('liftlayer', ['prepare', 'layer']), C.part('herolayer', ['setup', '_go']), C.part('fast', ['quiet_emitters'])
        return {f: Item(st, 'chairs', f'f{f:05d}', [tool, rd(R._c[f:f + 3]), f, rd(R.J.LOOP), s.W, s.H, cfg['chair_spp']], [s.slope], frame=f, W=s.W, H=s.H, spp=cfg['chair_spp'], n=int(n)) for f, n in enumerate(seen['k']) if n}
    def lift_problems(s):
        """Chairs that are gone, or many more, in one layer only"""
        import numpy as np; out = []; a = np.full(s.R.N, np.nan)
        for f, i in s.chairs.items():
            if i._side: a[f] = i.side['info']['px']
        for f in s.chairs:
            q = np.r_[a[max(0, f - 3):f], a[f + 1:f + 4]]; q = q[np.isfinite(q)]
            if np.isfinite(a[f]) and len(q) > 2 and abs(a[f] - np.median(q)) > 40 * s.W * s.H / 921600 + .3 * np.median(q): out.append(f'lift at frame {f} ({f / FPS:.2f} s): the chairs cover {a[f]:.0f} pixels, in the frames around it {np.median(q):.0f}')
        return out
    def shown(s, n, X):
        """Which film frames are on screen at frame n of the video"""
        per = s.R.R + s.loops * s.R.L; i, q = divmod(n, per); r = s.R.R; f = q if q < r else r + (q - r) % (s.cyc * s.R.L); return [r + s.loops % s.cyc * s.R.L + q, q] if i and q < X else [f]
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
        """Which key pictures make frame f and with what share, strongest first: the neighbours by place on the way and, if warp.py knows how, a third one, so that
        fine things do not turn sharp and soft once per key. Where the camera stands it is the one picture taken there; towards that place the others fade out"""
        import numpy as np, warp; K = s.stretch[n]['keys']; i = max(i for i, k in enumerate(K) if k <= f); j = min(i + 1, len(K) - 1); p = lambda q: s.R.cam(q)[:3]; stands = lambda q: s.R.still(q, min(q + 1, s.R.N)) or q and s.R.still(q, q - 1)
        for q in (K[i], K[j]):
            if s.R.still(q, f) and (stands(q) or len(K) == 1): return [(s.same[q], 1.)]
        u, v = np.linalg.norm(p(f) - p(K[i])), np.linalg.norm(p(f) - p(K[j])); x = float(u / max(u + v, 1e-6)); m = {i: 1 - x, j: x}
        if hasattr(warp, 'spread'):
            rest = [abs(i + x - q) for q in range(max(i - 1, 0), min(i + 3, len(K))) if stands(K[q])]; e = min([1., *rest]); e = e * e * (3 - 2 * e); m = {q: v * (1 - e) for q, v in m.items()}
            for q, v in warp.spread(i + x, len(K)): m[q] = m.get(q, 0) + e * v
        o = {}
        for q, v in m.items(): o[s.same[K[q]]] = o.get(s.same[K[q]], 0) + float(v)
        o = {k: v for k, v in o.items() if v > 1e-4}; t = sum(o.values()); return sorted(((k, v / t) for k, v in o.items()), key=lambda q: -q[1])
    def fade(s, f, mix):
        """Share of the picture with the OTHER capture's surroundings (not those that attach() takes by itself) in frame f, see FADES"""
        for c, a, b in FADES:
            if c - a <= f < c + b: w = (f - c + a + .5) / (a + b); w = w * w * (3 - 2 * w); return rd(1 - w if mix >= .5 else w, 4)
        return 0.
    def streets(s):
        """Frame -> (strength, share of the usual shadow picture) for herolayer.street: stretches of the flight over a street where a capture, looking down from 1.7 m above the sleigh, takes crowns, cars and roofs for snow"""
        import numpy as np; near = s.R.J.near; out = {}
        for a, b, c, d in STREETS:
            for f in range(a, min(d, s.R.N)): p = s.R.pose[f + 1]; q = min(max((11 - float(p[2] - near(p[1], p[0])[0])) / 4.5, 0), 1); out[f] = rd(q * q * (3 - 2 * q), 4), rd(max(0, 1 - (f - a + 1) / (b - a + 1), (f - c) / (d - c)), 4)      # from 6.5 to 11 m above the ground, higher than the street lamps, the shadow goes
        return out
    def steep(s):
        """Frame -> (strength, share of the usual shadow picture) for herolayer.even: where the snow patch is in the picture and reaches over ground that one of its two light captures did not see, and on until the sleigh is down. A capture looks from 1.7 m above the sleigh 12 m down"""
        import numpy as np; R, near = s.R, s.R.J.near; GX, WY, GY = (-6.4, 6.4), (-8., 19.), (-19., 30.); W = R.way[1:]
        def ground(f, along):
            X, Y = np.meshgrid(np.linspace(*GX, 9), np.arange(along[0], along[1] + .1, 1.)); p = R.pose[f + 1]; c, n = math.cos(p[3]), math.sin(p[3]); x, y = p[0] + c * X - n * Y, p[1] + n * X + c * Y; return x.ravel(), y.ravel(), near(y.ravel(), x.ravel())
        def got(f, z): return (z < R.pose[f + 1][2] + 1.7) & (z > R.pose[f + 1][2] - 10.3)
        part = {f: got(f, ground(f, GY)[2]).mean() for f in map(int, s.cf)}; out = {}; hit = set(); clear = R.pose[1:, 2] - np.array([near(p[1], p[0])[0] for p in R.pose[1:]])
        for a, b in zip(s.cf[:-1], s.cf[1:]):
            a, b = int(a), int(b)
            if min(part[a], part[b]) > .999 or min(part[a], part[b]) < .18: continue      # both saw everything, or one saw too little for a patch: then only the other one is used
            for f in range(a + 1, b):
                if W[f] - W[a] < 1e-6 * max(W[b] - W[a], 1e-6): continue
                x, y, z = ground(f, WY)
                if (got(a, z) & got(b, z)).all(): continue
                c = R.look(f, s.W, s.H); M = np.array(c['M'], float).reshape(4, 4); q = (np.stack([x, y, z], -1) - M[:3, 3]) @ M[:3, :3]; d = np.maximum(-q[:, 2], 1e-3); k = 2 * c['lens'] / 36
                if ((q[:, 2] < -.3) & (abs(q[:, 0] / d * k) < 1.1) & (abs(q[:, 1] / d * k) < 1.1 * s.H / s.W)).any(): hit.add(f)
        runs = []
        for f in sorted(hit):      # the frame of a capture itself needs no cure, but the picture must not change there
            if runs and f <= runs[-1][1] + 3: runs[-1][1] = f
            else: runs.append([f, f])
        for f0, f1 in runs:
            i = int(np.searchsorted(s.cf, f0 - 2, 'right')) - 1; fade = part[int(s.cf[i])] < .18
            if fade: a, b = int(s.cf[i]), int(s.cf[i + 1]); f0 = next(f for f in range(a, b + 1) if W[f] - W[a] >= .5 * (W[b] - W[a]))      # from here on layers() has snow under the sleigh
            while f1 < R.N - 20 and clear[f1] > 0: f1 += 1      # until it is down: a flying team throws its shadow past the side of the patch
            for f in range(f0, f1 + 17): out[f] = (rd(min(1, (f - f0) / 48), 4) if fade else 1., rd(max(0, f - f1) / 17, 4))
        return out
    def cuts(s):
        """Divides the route into stretches: each builds in full detail only the shopfronts that are ever large in its pictures. A join is only allowed where both sides
        show the same things in the same detail; where the finer road of the street gives way to the coarse one of the air, it is put as far from the road as it can be."""
        import numpy as np; C, R, cfg, kf = s.code, s.R, s.cfg, s.kf; J = R.J; B = {}; n = len(kf); s.view = V = C.const('film', 'VIEW'); near = C.const('film', 'CLOSE') or {}; meets = lambda w, a, b: w[0] <= b and a <= w[1]
        W = [(k, w, k in near and meets(w, *near[k])) for k, q in (V or {}).items() for w in q]; T = kf / FPS; eyes = [sum(1 << j for j, (_, w, _) in enumerate(W) if meets(w, T[i], T[min(i + 1, n - 1)])) for i in range(n)]      # which spells of which quarter each key interval sees
        clash = [sum(1 << j for j in range(len(W)) if W[j][0] == k and W[j][2] == v) for k in near for v in (True, False)]; clash = list(zip(clash[::2], clash[1::2])); count = lambda m: len({W[j][0] for j in range(len(W)) if m >> j & 1})      # near by and far away a quarter is built differently: never both in one stretch
        for b in C.const('film', 'BLOCKS'):
            for k in C.dictkeys('blocks.' + b, 'BUILDINGS'): B[k] = b
        F = {k: v for k, v in C.const('film', 'FRONT').items() if k in B and isinstance(v, (int, float))}; names = sorted(F, key=lambda k: (F[k], k)); side = lambda k: [-1, 1] if not k.isdigit() else [-1] if int(k) % 2 == 0 else [1]
        area = np.zeros((n, len(names))); seen = np.zeros((n, len(names)), bool); road = np.zeros(n, bool); low = np.full(n, 1e9); gap = np.zeros(n); y = np.zeros(n); axis = np.arange(372, 941, 8.); pole = np.array([(x, v, float(J.Z(v)) + 3) for v in axis for x in (-5, 5)]); G, own = [], []
        for j, k in enumerate(names):      # each front as a grid of 6 x 8 patches, 9 m high, as wide as the distance to its neighbours says
            for sd in side(k): w = min(max(min([abs(F[q] - F[k]) for q in names if q != k and sd in side(q)] or [10]), 6), 26) / 2; G.append(np.stack([np.full((7, 9), sd * 13.), *np.meshgrid(F[k] + np.linspace(-w, w, 9), float(J.Z(F[k])) + np.linspace(0, 9, 7))], -1)); own.append(j)
        G = np.array(G).reshape(-1, 7, 9, 3); own = np.array(own, int)
        for i, f in enumerate(kf if len(G) else ()):
            X, Y, z = R.sees(int(f), G); c4 = lambda v: (v[:, :-1, :-1], v[:, 1:, 1:], v[:, 1:, :-1], v[:, :-1, 1:]); fr = np.min(c4(z), 0) > 1; (x0, x1, x2, x3), (y0_, y1_, y2_, y3_) = c4(X), c4(Y); a = np.abs((x1 - x0) * (y2_ - y3_) - (y1_ - y0_) * (x2 - x3)) / 2; mx, my = (x0 + x1) / 2, (y0_ + y1_) / 2
            box = lambda m: fr & (mx > -m) & (mx < 1280 + m) & (my > -m) & (my < 720 + m); np.maximum.at(area[i], own, (a * box(40)).sum((1, 2))); np.logical_or.at(seen[i], own, box(200).any((1, 2)) | (np.linalg.norm(G - R.cam(int(f))[:3], axis=-1).min((1, 2)) < 60))
        for i, f in enumerate(kf):
            c = R.cam(int(f))[:3]; y[i] = c[1]; road[i] = abs(c[0]) < 14; X, Y, z = R.sees(int(f), pole); v = (z > 1) & (z < 800) & (X > -60) & (X < 1340) & (Y > -60) & (Y < 780); low[i] = pole[v, 1].min() if v.any() else 1e9; gap[i] = np.linalg.norm(pole - c, axis=1).min()
        full = area > cfg['full_px']; ov = int(cfg['overlap']); st = s.st; tk, tb = st.model('keys'), st.model('town'); quiet = np.array([R.still(int(kf[i]), int(kf[i + 1])) for i in range(n - 1)] + [True]); bits = [sum(1 << j for j in np.flatnonzero(r)) for r in full]
        for lim in range(int(cfg['max_full']), len(names) + 2, 2):
            best = {(0, None): (0., None)}      # (last key of the stretches so far, was that one on the road) -> cost, the way there
            for a in range(0, n - 1):
                ends = {k: v for k, v in best.items() if k[0] == (a + ov if a else 0) and (a or k[1] is None)}
                if not ends or a and quiet[a:a + ov].any(): continue
                m, g, y0, lo, eye = 0, False, 1e9, 1e9, 0
                for e in range(a, min(a + int(cfg['max_keys']), n - 1) + 1):
                    m |= bits[e]; g |= bool(road[e]); lo = min(lo, low[e]); y0 = min(y0, y[e] - 14) if road[e] else y0
                    if m.bit_count() > lim: break
                    eye |= eyes[e] if e < n - 1 or not e else 0
                    if any(eye & u and eye & v for u, v in clash): break
                    if e <= a + ov or g and max(y0, 372) > lo + 8: continue
                    for (k, was), (c, way) in ends.items():
                        if way and way[0][0] >= a: continue
                        p = 6000 * (20 / (20 + gap[a:a + ov + 1].min())) ** 2 if was is not None and was != g else 0; q = count(eye); v = c + tb * (1 + .35 * max(0, q - 1)) + (e - a + 1) * tk * HEAVY(q) + p
                        if v < best.get((e, g), (1e18,))[0]: best[e, g] = (v, ((a, e, g), way))
            fin = [v for k, v in best.items() if k[0] == n - 1]
            if fin: break
        else: raise SystemExit('no way to divide the route was found')
        way = min(fin, key=lambda v: v[0])[1]; s.lim = lim; s.stretch = []
        while way: s.stretch.insert(0, way[0]); way = way[1]
        out = []
        for a, e, g in s.stretch:
            m = full[a:e + 1].any(0); v = seen[a:e + 1].any(0); t0 = kf[a] / FPS
            for _ in range(8):      # film.build leaves out what stands behind the camera at the start. Its lamps still light the picture, so on the road the scene begins 4 seconds earlier
                if abs(J.camera(t0)[0][0]) < 14 and t0 >= .5 and abs(J.camera(t0 - .5)[0][0]) < 14: t0 -= .5
            here = [k for k, q in (V or {}).items() if any(meets(w, T[a], T[e]) for w in q)]; v = v if not V or 'lincoln' in here else v & False; m = m if not V or 'lincoln' in here else m & False
            t = np.linspace(t0, kf[e] / FPS, 24); c = np.array([J.camera(q)[0] for q in t]); r = np.abs(c[:, 0]) < 14
            out.append(dict(parts=here, near={k: meets(near[k], t0, T[e]) for k in here if k in near}, t0=float(t0), f0=int(kf[a]), f1=int(kf[e]), keys=[int(k) for k in kf[a:e + 1]], ground=bool(r.any()), y0=float(c[r, 1].min() - 14) if r.any() else 0., full=[names[j] for j in np.flatnonzero(m)], blocks=sorted({B[names[j]] for j in np.flatnonzero(v)} | {B[k] for k in B if k not in F and (not V or 'lincoln' in here)}), areas=area[a:e + 1]))
        s.names = names; s.stretch = out
    def choose(s, part=None, only=None):
        """Which items to make: everything, one machine's share, or a piece of the film"""
        if only:
            a, b = (round(float(v) * FPS) for v in only.split('-')); F = s.frames[max(a, 0):b + 1]; s.want(F); s.targets |= {id(j) for j in s.joins if all(id(u) in s.targets for u in j.up)}      # a join inside this piece is measured too
        if part:
            i, n = map(int, part.split('/')); assert 1 <= i <= n; import numpy as np; c = np.zeros(s.R.N)       # cost along the film, then n equal pieces, cut at the nearest border of two stretches if that is close
            for f in range(s.R.N): c[f] = s.layers[f].est() + (s.chairs[f].est() if f in s.chairs else 0)
            for f, q in enumerate(s.frames): c[min(f, s.R.N - 1)] += q.est()
            for t in s.towns:
                c[t.q['f0']] += t.est()
                for k in t.keys: c[min(int(k.name[1:6]), s.R.N - 1)] += k.est()
                for k in t.caps: c[min(k.par['frame'], s.R.N - 1)] += k.est()
            c = np.r_[0, np.cumsum(c)]; edge = [0]; B = [t.q['f0'] for t in s.towns[1:]]
            for j in range(1, n): v = c[-1] * j / n; f = int(np.searchsorted(c, v)); g = min(B, key=lambda q: abs(c[q] - v), default=f); edge.append(g if abs(c[g] - v) < .15 * c[-1] / n else f)
            a, b = (edge + [s.R.N])[i - 1:i + 1]; s.range = a, b; mine = lambda f: a <= f < b or i == n and f >= b; T = {id(s.hero), id(s.life), id(s.crest), id(s.slope)} | {id(i) for f, i in s.chairs.items() if a <= f < b}
            for t in s.towns: T |= {id(k) for k in t.keys if mine(int(k.name[1:6]))} | {id(k) for k in t.caps if mine(k.par['frame'])}
            T |= {id(l) for f, l in s.light.items() if mine(f)}; T |= {id(s.layers[f]) for f in range(a, b) if all(id(u) in T or u is s.hero for u in s.layers[f].up)}; T |= {id(s.frames[f]) for f in range(a, b if i < n else len(s.frames)) if all(id(u) in T for u in s.frames[f].up)}; T |= {id(c) for c in s.clips + s.joins if all(id(u) in T for u in c.up)}
            s.targets = T | {id(t) for t in s.towns if any(id(k) in T for k in t.keys + t.caps)}
    def outdated(s):
        out = {}
        for k in STAGES:
            I = [i for i in s.items if i.kind == k and id(i) in s.targets]; good = {f'{i.name}.{i.fp}.json' for i in I if i.fp}; old = {q.rsplit('.', 2)[0] for q in os.listdir(f'{s.st.work}/{k}') if q.endswith('.json') and q not in good} if os.path.isdir(f'{s.st.work}/{k}') else (); n = sum(i.name in old and not i.done for i in I)
            if n: out[k] = n
        return out
    def want(s, items):
        T, todo = set(), list(items)
        while todo:
            i = todo.pop()
            if id(i) not in T: T.add(id(i)); todo += i.up
        s.targets = T
    def problems(s):
        """What the checks found in the results so far"""
        import numpy as np; out = []; N = len(s.frames); m = s.cfg['music']; m = read_json((m if os.path.isabs(m) else f'{s.src}/{m}').rsplit('.', 1)[0] + '.json')
        if isinstance(m, dict) and 'film' in m:
            J = s.R.J; clips = [s.R.R, s.R.L, round(s.cfg['fade'] * FPS), s.loops, int(s.cfg['rides'])]; way = [round(float(getattr(J, k)), 4) for k in ('HOLD', 'TDOWN', 'TLIFT', 'ARR') if hasattr(J, k)] + [round(float(v), 4) for v in J.LOOP]
            if m['film'].get('clips', clips) != clips or m.get('route', way) != way: out.append('the soundtrack was made for another cut or route of the film: run music/soundtrack.py build again')
        for j in s.joins:
            if j._side and (j.side['info']['broad'] > 8 or j.side['info']['shift'] > 40): i = j.side['info']; out.append(f"join at {j.par['frame'] / FPS:.1f} s: the still town differs by {i['broad']:.1f} of 255 over a tenth of the width, by {i['shift']:.1f} in the worst small patch (picture {j.base}.jpg)")
        for l in s.light.values():
            q = l._side and np.ravel(l.side['info'].get('ratio') or [1.]).astype(float)
            if q is not None and len(q) and not .6 < float(np.median(q)) < 1.6: out.append(f'light at {int(l.name[1:]) / FPS:.1f} s: the sleigh gets {np.median(q):.2f} times the light it should')
        out += s.lift_problems(); un = lambda v: np.frombuffer(base64.b64decode(v), '<u2').astype('f4').reshape(18, 32) / 256
        for what, name in (('bare', 'still town'), ('thumb', 'finished picture')):
            T = np.full((N, 18, 32), np.nan, 'f4')
            for f, i in enumerate(s.frames):
                if i._side: T[f] = un(i.side['info'][what])
            e = np.nanmax(np.abs(T[1:-1] - (T[:-2] + T[2:]) / 2).reshape(N - 2, -1), 1, initial=0) if N > 2 else np.zeros(0); ok = np.isfinite(T[1:-1, 0, 0] + T[:-2, 0, 0] + T[2:, 0, 0]); e = np.where(ok, e, 0); g = np.abs(np.nan_to_num(T[1:-1] - (T[:-2] + T[2:]) / 2).mean((1, 2))) if N > 2 else e; lim = 1.5 if what == 'bare' else 4.
            r = s.R.R; seam = np.abs(T[N - 1] + T[min(r + 1, N - 1)] - 2 * T[r]).max() / 2
            if seam > lim + 5 * np.median(e[r:] if len(e[r:]) else [0]): out.append(f'{name} jumps by {seam:.1f} of 255 where the resting loop starts again')
            for k in np.flatnonzero(ok):
                near = slice(max(0, k - 24), k + 25); on = ok[near]; m, q = np.median(e[near][on]), np.median(g[near][on])      # only frames that are there: missing ones counted as 0 and made every moving frame a "jump"
                if g[k] > .4 + 6 * q: out.append(f'{name} flashes at frame {k + 1} ({(k + 1) / FPS:.2f} s): all of it by {g[k]:.1f} of 255')
                elif e[k] > lim + 3 * m: out.append(f'{name} jumps at frame {k + 1} ({(k + 1) / FPS:.2f} s) by {e[k]:.1f} of 255')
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
    def unlock(s):
        if s.job.get('lock'): s.job['hard'] = 0; fcntl.flock(s.lk, fcntl.LOCK_UN); print('UNLOCKED after', round(time.time() - s.locked), 's', flush=True)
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
    if it.get('quarters'): os.environ['PARTS'] = it['quarters']      # as planned, not as film.py would choose for a start some seconds earlier
    for b in film.BLOCKS:
        m = importlib.import_module('blocks.' + b)
        for k, f in list(m.BUILDINGS.items()):
            if k not in film.FRONT: continue
            def one(*a, f=f, lod=0 if k in it['full'] else 1, **kw): facade.F.lod = lod; return f(*a, **kw)
            m.BUILDINGS[k] = one
    film.build(it['t0'], it['t1'], it['W'], it['H'], 24); files = note(); lean.lean(bpy.context.scene); bpy.data.orphans_purge(do_recursive=True); bpy.context.scene['route_end'] = float(getattr(film.J, 'A_', [0])[-1]); scene_file(s, it, lambda: files, t, dict(objects=len(bpy.data.objects)))
def scene_file(s, it, note, t, info):
    import bpy; files = note(); p = s.tmp + '/s.blend'
    for i in bpy.data.images:      # the file is moved after saving, and the copy of the programs it was made with goes away: only full, real paths last
        if i.filepath and not i.packed_file: i.filepath = os.path.realpath(bpy.path.abspath(i.filepath))
    bpy.ops.wm.save_as_mainfile(filepath=p, compress=False, relative_remap=False)
    top = peak(); bpy.ops.wm.read_factory_settings(use_empty=True); s.unlock()      # checking a file of a gigabyte needs neither the memory nor the lock
    learned(s, it, files); s.finish(it, {'.blend': p}, time.time() - t, dict(info, peak=top))
def learned(s, it, files):
    """Writes down which data files a scene opened and gives it its final fingerprint"""
    os.makedirs(f'{s.work}/deps', exist_ok=True); write_json(f"{s.work}/deps/{it['kind']}-{it['fp0']}.json", dict(files=files)); d = Data(ROOT, s.work); it['fp'] = h(it['fp0'], [(f, d(f)) for f in files]); it['base'] = f"{s.work}/{it['kind']}/{it['name']}.{it['fp']}"
def do_life(s, job):
    """Where chimneys, windows, streets and river are, for the small movements that life.py lays over every frame"""
    it = job['items'][0]; t = time.time(); note = watch_files(); import life; p = s.tmp + '/life.npz'; life.bake(p); learned(s, it, note()); s.finish(it, {'.npz': p}, time.time() - t, dict(peak=peak()))
def do_crest(s, job):
    """The snow surface where the sleigh comes to rest. It counts by its shape, so that other changes to the terrain leave the sleigh pictures alone"""
    it = job['items'][0]; t = time.time(); note = watch_files(); import bpy, numpy as np, terrain, journey as J; bpy.ops.wm.read_factory_settings(use_empty=True); c = bpy.data.collections.new('terrain'); bpy.context.scene.collection.children.link(c); terrain.hill(c); m = bpy.data.objects['hill'].data
    V = np.empty(len(m.vertices) * 3, 'f4'); m.vertices.foreach_get('co', V); V = V.reshape(-1, 3); near = (np.abs(V[:, :2] - J.P[-1][:2]) < 100).all(1); F = [list(p.vertices) for p in m.polygons if near[list(p.vertices)].all()]; assert F and all(len(f) == 4 for f in F), 'the snow of the crest is not made of squares'
    F = np.array(F, 'i4'); use, i = np.unique(F, return_inverse=True); p = s.tmp + '/snow.npz'; np.savez(p, V=V[use], F=i.reshape(-1, 4).astype('i4')); learned(s, it, note()); s.finish(it, {'.npz': p}, time.time() - t, dict(peak=peak()), id=h(rd(V[use], 3), i.ravel().tolist()))
def do_slope(s, job):
    """The hill with its lift, its trees and floods, for the layers with the moving chairs"""
    it = job['items'][0]; t = time.time(); note = watch_files(); import bpy, liftlayer; liftlayer.build(); scene_file(s, it, note, t, dict(objects=len(bpy.data.objects)))
def do_chairs(s, job):
    """The lift's chairs by themselves, cut out by everything on the hill that stands in front of them; needs little memory"""
    import bpy, numpy as np, liftlayer, herolayer, journey as J; t = time.time(); open_scene(job['blend']); S = bpy.context.scene; n, last = 0, 0.; s.load = time.time() - t
    for it in job['items']:
        if n and s.time_left(last * 1.2) < 0: break
        if not n: liftlayer.prepare(S, it['spp'])
        t = time.time(); p = s.tmp + '/c'; assert liftlayer.layer(S, it['frame'] / J.FPS, p, it['W'], it['H'], it['spp']), f"no chair in the picture at frame {it['frame']}, where the plan counts {it['n']}"
        q = herolayer.read(p + '_lift.exr'); a = q['Combined']; assert a.shape == (it['H'], it['W'], 4) and np.isfinite(a).all() and 'Vector' in q and 'Depth' in q, 'the picture of the chairs is broken'; px = float(a[..., 3].sum()); d = q['Depth'][a[..., 3] > .4]
        assert px >= 1 or it['n'] < 10, f"{it['n']} chairs should be in the picture at frame {it['frame']}, and there is none"
        last = time.time() - t; s.finish(it, {'_lift.exr': p + '_lift.exr'}, last, dict(px=round(px, 1), near=round(float(d.min()), 1) if d.size else None, peak=peak())); n += 1
def lift_seen(st, src, key, n):
    """How many chairs each frame shows. Asked in a process of its own, because the hill's program brings Blender with it; remembered like the route"""
    import numpy as np; p = f'{st.work}/state/lift-{key}.npz'; keep = os.path.isdir(f'{st.work}/state')
    try: return dict(np.load(p))
    except Exception:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            q = f'{p}.{os.getpid()}.npz' if keep else d + '/seen.npz'; r = subprocess.run([sys.executable, src + '/blender/liftlayer.py', 'seen', q, str(n)], capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1')); assert r.returncode == 0, 'liftlayer.py seen: ' + r.stderr[-800:]; z = dict(np.load(q)); keep and os.replace(q, p); return z
def with_lift(it, rgb, z):
    """The still town with the chairs in it. They go under the sleigh, so that the reindeer hide them; a frame that should have chairs is never made without"""
    if not it.get('lift'): return rgb, z
    import liftlayer; assert os.path.exists(it['lift'] + '_lift.exr'), f"the chairs of the lift are missing for frame {it['frame']}: {it['lift']}"; return liftlayer.lay(rgb, z, it['lift'])
def lay_snow(path):
    """Puts the crest where film.pose looks for it ('hill'). It belongs to no collection, so it is in no picture"""
    import bpy, numpy as np
    if not path or 'hill' in bpy.data.objects: return
    z = np.load(path); m = bpy.data.meshes.new('hill'); m.from_pydata(z['V'].tolist(), [], z['F'].tolist()); o = bpy.data.objects.new('hill', m); o.use_fake_user = True
def uncover(S, now):
    """Sets how far the tracks on the crest reach, counted from the end of the route as it was when this scene was built"""
    import bpy; m = bpy.data.materials.get('crest_tracks')
    if m: m.node_tree.nodes['NOW'].outputs[0].default_value = S['route_end'] + now
def watch_files():
    """Notes every data file of the project that gets opened from now on, by Python or by Blender"""
    seen = set(); roots = [(os.path.realpath(f'{ROOT}/build/{q}'), q) for q in os.listdir(ROOT + '/build')]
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
            for real, name in roots:
                if q.startswith(real + '/') and os.path.isfile(q): r = [name] + q[len(real) + 1:].split('/'); out.add('build/' + '/'.join(r[:3] if r[:2] == ['assets', 'models'] else r))      # a model with its pictures counts as one
        return sorted(o for o in out if not o.startswith('build/film/') and '__pycache__' not in o)
    return note
def open_scene(path):
    """Opens a finished scene and makes sure that its pictures are there; on another machine they lie in that machine's build folder"""
    import bpy; bpy.ops.wm.open_mainfile(filepath=path)
    for i in bpy.data.images:
        if i.source != 'FILE' or not i.filepath or i.packed_file or not i.users: continue
        p = bpy.path.abspath(i.filepath)
        if not os.path.exists(p): q = f"{ROOT}/build/{p.split('/build/', 1)[-1]}"; assert os.path.exists(q), f'picture {p} is missing'; i.filepath = os.path.realpath(q)
def do_views(s, job):
    """Key pictures and light of one stretch, from its finished scene; as many as fit in this turn. A key picture is rendered in job['cut'] bands that are kept
    one by one: on a busy machine a whole one can take longer than a turn under the lock may last, and would then never be finished"""
    import bpy, film, fast, keys, herolayer, journey as J; t = time.time(); open_scene(job['blend']); S = bpy.context.scene; [setattr(o, 'hide_render', True) for o in herolayer.hero_objects()]; fast.apply(S, 'static'); load = time.time() - t; print('LOAD', round(load), 's', flush=True); last, warm = {}, None; first = []; bpy.app.handlers.render_stats.append(lambda *a: not first and any('Sample' in str(q) for q in a) and first.append(time.time())); cut = job.get('cut', 1)
    def net(t):
        """Seconds of work since t. Getting the scene ready for the first picture is counted apart: it comes once per turn"""
        nonlocal warm; w = max(0, first[0] - t) if first else 0; print(f'  {w:.1f} s to get ready, {time.time() - t - w:.1f} s of rendering', flush=True); first.clear(); once = warm is None; warm = w if once else warm; s.load = load + warm; return time.time() - t - w * once
    for it in job['items']:
        est = last.get(it['kind'], it['est'] / (cut if it['kind'] == 'keys' else 1)) * 1.1
        if last and s.time_left(est) < 0: break
        t = time.time(); p = s.tmp + '/v'
        if it['kind'] == 'keys':
            S.cycles.seed = it['seed']; uncover(S, it['now']); K = band_files(it['base'], cut)
            for k in range(cut):
                if k in K: continue
                if last and s.time_left(last.get('keys', est)) < 0: break
                t = time.time(); C, z = it['cam'], it['scale']; H = round(C['H'] * z); a, b = band(H, cut, k) if cut > 1 else (0, H); S.camera.data.shift_y = (H - a - b) / 2 / round(C['W'] * z)      # the same rays as in the whole picture
                keys.shoot(S, dict(C, H=(b - a) / z), p + '.exr', it['spp'], z); S.camera.data.shift_y = 0; last['keys'] = net(t)
                if cut > 1: fd = os.open(p + '.exr', os.O_RDONLY); os.fsync(fd); os.close(fd); os.makedirs(os.path.dirname(it['base']), exist_ok=True); K[k] = f"{it['base']}.band{cut}-{k}-{last['keys']:.1f}.exr"; os.replace(p + '.exr', K[k]); print('BAND', it['name'], k + 1, 'of', cut, round(last['keys'], 1), 's', flush=True)
            if cut > 1:
                if len(K) < cut: break
                join_bands(sorted(set(K.values())), p + '.exr', round(it['cam']['H'] * it['scale']))
            s.finish(it, {'.exr': p + '.exr'}, sum(float(q[:-4].rsplit('-', 1)[1]) for q in set(K.values())) if cut > 1 else last['keys'], dict(peak=peak()))
            for q in os.listdir(os.path.dirname(it['base'])):
                if q.startswith(os.path.basename(it['base']) + '.band'): os.remove(f"{os.path.dirname(it['base'])}/{q}")
        else:
            root = bpy.data.objects['ROOT']; root.rotation_mode = 'QUATERNION'; film.pose(S, it['frame'] / J.FPS); uncover(S, it['now']); bpy.context.view_layer.update(); r = herolayer.capture(S, root, p, it['size'], it['spp']); fast.apply(S, 'static'); old = same_light(s, it, p + '.npz')
            if old: shutil.copyfile(old[0], p + '.npz'); print('light at', it['name'], 'is as before: the sleigh pictures made with it stay', flush=True)
            last['light0'] = net(t); s.finish(it, {'.npz': p + '.npz'}, last['light0'], dict(lamps=r['lamps'], tool=it['tool'], peak=peak()), id=old and old[1])
LAP = 32
def band(H, n, k):
    """Rows of band k of n, from the top, with some rows shared with its neighbours"""
    return max(0, k * H // n - LAP), min(H, (k + 1) * H // n + LAP)
def band_id(f): return tuple(map(int, f.rsplit('.band', 1)[1].split('-')[:2]))
def band_files(base, n):
    """{band number: file} of what there is of this picture in n bands. A band of an earlier, coarser division stands for all the finer ones it covers"""
    d, b = os.path.split(base); out = {}
    for m, k, q in sorted((*band_id(q), q) for q in (os.listdir(d) if os.path.isdir(d) else ()) if q.startswith(b + '.band')):
        if n % m == 0: [out.setdefault(i, f'{d}/{q}') for i in range(k * n // m, (k + 1) * n // m)]
    return out
def join_bands(F, out, H):
    """One key picture from its bands. They melt into each other over the shared rows, because each was cleaned of grain by itself; distances are not mixed"""
    import numpy as np, warp, OpenEXR; rgb = z = wt = None
    for f in F:
        n, k = band_id(f); e = warp.exr(f); c, d = e['Combined'], e['Depth']; a, b = band(H, n, k); W = d.shape[1]; assert d.shape[0] == b - a, (f, d.shape); y = np.arange(a, b, dtype='f4'); w = np.minimum(np.clip((y - a - 2) / (2 * LAP - 4), 0, 1) if a else 1, np.clip((b - 3 - y) / (2 * LAP - 4), 0, 1) if b < H else 1).astype('f4')[:, None, None]
        if rgb is None: rgb, z, wt = np.zeros((H, W, 3), 'f4'), np.zeros((H, W), 'f4'), np.zeros((H, 1, 1), 'f4')
        rgb[a:b] += c[..., :3] * w; wt[a:b] += w; u, v = k * H // n, (k + 1) * H // n; z[u:v] = d[u - a:v - a]
    assert wt.min() > .5, 'the bands do not cover the picture'; OpenEXR.File({'compression': OpenEXR.DWAA_COMPRESSION, 'type': OpenEXR.scanlineimage}, {'Combined.' + c: np.ascontiguousarray((rgb / wt)[..., i]).astype('f2') for i, c in enumerate('RGB')} | {'Depth.V': z}).write(out)
def same_light(s, it, new):
    """An earlier look round from the same place that lit the sleigh in the same way: then a change to a shop sign does not redo thousands of sleigh pictures"""
    import numpy as np, glob; st = Store(ROOT, s.work, True); a = dict(np.load(new)); small = lambda v: v[:v.shape[0] // 32 * 32, :v.shape[1] // 32 * 32, :3].astype('f4').clip(0, 50).reshape(v.shape[0] // 32, 32, v.shape[1] // 32, 32, 3).mean((1, 3)); lamps = lambda z: {tuple(np.round([r[3] for r in l['m'][:3]], 1)): (l['energy'], np.ravel(l['through'])) for l in json.loads(str(z['lamps']))}
    for j in sorted(glob.glob(f"{s.work}/light0/{it['name']}.*.json"), key=os.path.getmtime, reverse=True):
        stem = os.path.basename(j)[:-5]; side = st.check('light0', stem)
        if not side or stem.endswith('.' + it['fp']) or side['info'].get('tool') != it['tool']: continue
        b = dict(np.load(f'{s.work}/light0/{stem}.npz')); A, B = lamps(a), lamps(b)
        if a['rgb'].shape != b['rgb'].shape or np.abs(a['T'] - b['T']).max() > 1e-3 or set(A) != set(B): continue
        p, q = small(a['rgb']), small(b['rgb']); z = np.abs(a['Z'] - b['Z']); z = z[np.isfinite(z)]
        if np.abs(p - q).mean() < .03 * q.mean() and np.abs(p - q).max() < .15 * q.max() and all(abs(A[k][0] - B[k][0]) < 1e-3 * B[k][0] and np.abs(A[k][1] - B[k][1]).max() < .06 for k in A) and (not len(z) or np.percentile(z, 99) < .01): return f'{s.work}/light0/{stem}.npz', side['id']
def do_sleigh(s, job):
    """Bakes light and renders the sleigh by itself; needs little memory"""
    import bpy, film, herolayer, journey as J; t = time.time(); its = job['items']; n, last = 0, 0.
    if job['blend']: open_scene(job['blend']); S = bpy.context.scene; root = bpy.data.objects['ROOT']; herolayer.setup(S)
    s.load = time.time() - t
    for it in its:
        if n and s.time_left(last * 1.2) < 0: break
        t = time.time(); p = f"{s.tmp}/{it['name']}"      # a name of its own: the picture of the surroundings is remembered by it
        if it['kind'] == 'light': shutil.copyfile(it['raw'] + '.npz', p + '.npz'); herolayer._cap.clear(); r = herolayer.bake(p); s.finish(it, {'.npz': p + '.npz'}, time.time() - t, dict(ratio=r if isinstance(r, list) else None))
        else:
            for o in bpy.data.objects:
                if o.animation_data and (o is S.camera or o == S.camera or o == root or 'ph' in o): o.animation_data_clear()
            # sleigh and shadow with the same number of samples: Cycles keeps the noise pattern of the render before, so with two numbers the first picture of every turn had other edges than the rest, a flicker every 20 frames
            lay_snow(it['crest']); q = it['frame'] / J.FPS; film.pose(S, q); bpy.context.view_layer.update(); v = herolayer.sideways(S, root)
            if v: herolayer.keyed(S, lambda x: film.pose(S, x), q)
            g = herolayer.attach(S, it['a'], it['b'], it['mix']); ev = it.get('even') or it.get('street'); near = it['b'] if it['b'] and it['mix'] >= .5 else it['a']; true = it.get('true') and herolayer.true_ground(S, root, p, near, it['W'], it['H'], it['spp'], vectors=v); herolayer.layers(S, root, p, it['W'], it['H'], it['spp'], shadow_spp=it['spp'], ground=g and (not ev or ev[1] > 0), vectors=v); how = herolayer.even if it.get('even') else herolayer.street; ev and (herolayer.sound if it.get('sound') else how)(S, root, p, it['b'] if it['b'] and it['mix'] >= .5 else it['a'], J.near, it['W'], it['H'], it['spp'], strength=ev[0], plain=ev[1], **(dict(how=how) if it.get('sound') else {})); it.get('fade') and herolayer.crossfade(S, root, p, it['a'], it['b'], it['mix'], it['fade'], it['W'], it['H'], it['spp'], vectors=v, bare=bool(ev)); true and os.replace(p + '_true_hero.exr', p + '_hero.exr'); s.finish(it, {e: p + e for e in ('_hero.exr', '_shadow.exr') if os.path.exists(p + e)}, time.time() - t, dict(blur=v, peak=peak()))
        last = time.time() - t; n += 1
def tiny(im):
    """18 x 32 brightness values of a picture, for finding jumps between frames"""
    import numpy as np; H, W = im.shape[:2]; a = im.mean(-1); b = np.add.reduceat(np.add.reduceat(a, np.arange(18) * H // 18, 0), np.arange(32) * W // 32, 1) / (np.diff(np.r_[np.arange(18) * H // 18, H])[:, None] * np.diff(np.r_[np.arange(32) * W // 32, W])[None]); return base64.b64encode((b * 256).clip(0, 65535).astype('<u2').tobytes()).decode()
_keys, _plate = {}, {}
def picture(it, out):
    """One finished frame: the still town between its key pictures, camera blur, the sleigh laid over it, the small movements of life.py, then haze, snow, glow and film colour from grade.py"""
    os.environ['LIFE_PERIOD'] = str(it['period']); import numpy as np, warp, grade, herolayer, journey as J; from PIL import Image; W, H, cam = it['W'], it['H'], it['cam']; info = {}
    def key(k):
        q = tuple(k['files'])
        if q not in _keys:
            while len(_keys) >= max(4, sum(len(c['keys']) for c in it['scenes'])): _keys.pop(next(iter(_keys)))
            E = [warp.exr(f) for f in q]; rgb = sum(e['Combined'][..., :3] for e in E) / len(E); _keys[q] = warp.Key(rgb, E[0]['Depth'], k['cam'])      # several renders of one place: their mean has less grain
        _keys[q] = _keys.pop(q); return _keys[q]
    tag = json.dumps([it['scenes'], cam, it['late'], it['focus'], it['fstop']])
    if _plate.get('tag') != tag:
        rgb = z = mist = 0; big = 0
        if 'V' not in _plate: _plate['V'] = warp.Warp(W, H)
        for q in it['scenes']:
            V = _plate['V']; r, d, m = V.view(cam, [key(k) for k in q['keys']], weights=q['u']); info['holes'] = int(V.holes); rgb, mist = rgb + q['w'] * r, mist + q['w'] * m
            if q['w'] > big: z, big = d, q['w']
        rgb, z, mist = (np.ascontiguousarray(v, 'f4') for v in (rgb, z, mist))
        if it['late']: rgb = warp.shutter(rgb, z, cam, it['late'])
        rgb = warp.dof(rgb, z, cam, it['fstop'], it['focus']); _plate.update(tag=tag, p=(rgb, z, mist), bare=tiny(grade.agx(np.maximum(rgb, 0) * 2 ** .75) * 255))
    rgb, z, mist = _plate['p']; rgb, e = with_lift(it, rgb, z); o, d = herolayer.lay(rgb, e, it['layer']); F = cam['lens'] / 36 * W; ray = np.sqrt(1 + ((np.arange(W) + .5 - W / 2) / F)[None] ** 2 + ((np.arange(H) + .5 - H / 2) / F)[:, None] ** 2); mist = np.where(d < z, np.minimum(d * ray / 400, 1), mist).astype('f4'); bad = ~np.isfinite(o).all(-1); info['nan'] = int(bad.sum()); o = np.nan_to_num(o, nan=0., posinf=0., neginf=0.)
    if it['life']: os.environ['LIFE_DATA'] = it['life']; import life; o = life.overlay(o.astype('f4'), np.minimum(d, 1e9).astype('f4'), it['frame'] / J.FPS, cam)
    im = grade.finish(o, mist * 400, it['frame'] / J.FPS, J.camera); assert im.shape == (H, W, 3) and im.dtype == np.uint8; Image.fromarray(im).save(out, compress_level=2); im = im.astype('f4'); info.update(mean=round(float(im.mean()), 2), thumb=tiny(im), bare=_plate['bare'], sleigh=round(float((d < e).mean()), 4), chairs=round(float((e < z).mean()), 5)); return info
def near_smoke(it):
    """life.smoke for this frame: with it['smoke'] a chimney nearer than 150 m counts even when it is itself outside the picture, for its smoke may still hang in it. Without changing life.py, which would make every frame of the film again"""
    if not it['life'] or not it['smoke'] and 'life' not in sys.modules: return
    os.environ.update(LIFE_PERIOD=str(it['period']), LIFE_DATA=it['life']); import life, numpy as np
    if not hasattr(life, 'smoke_itself'): life.smoke_itself = life.smoke
    def smoke(V, *a, **k):
        pt = V.pt
        def seen(p): V.pt = pt; x, y, z = pt(p); n = (z > -60) & (z < 150); return np.where(n, V.W / 2, x), np.where(n, V.H / 2, y), np.where(n, np.maximum(z, 31), z)      # only the first question, for the chimneys themselves
        V.pt = seen
        try: return life.smoke_itself(V, *a, **k)
        finally: V.pt = pt
    life.smoke = smoke if it['smoke'] else life.smoke_itself
def do_frames(s, job):
    import herolayer
    for it in job['items']: t = time.time(); p = s.tmp + '/f'; herolayer.calm(it['calm']); near_smoke(it); i = picture(it, p + '.png'); s.finish(it, {'.png': p + '.png'}, time.time() - t, dict(i, peak=peak()))
def do_join(s, job):
    """The same view out of two neighbouring stretches: how much do they differ, as seen in the finished picture. Small patches show grain and lost details (two real joins with 4 samples: 22 at most, with the
    opposite sign at the next join, so grain); patches a tenth of the width show another light or a missing thing (there: 5)"""
    import numpy as np, warp, grade; from PIL import Image
    for it in job['items']:
        t = time.time(); a, b = (grade.agx(sum(np.maximum(warp.exr(f)['Combined'][..., :3], 0) for f in q) / len(q) * 2 ** .75) * 255 for q in (it['a'], it['b'])); H, W = a.shape[:2]; k = max(4, W // 80); m = lambda v, k=k: v[:H // k * k, :W // k * k].reshape(H // k, k, W // k, k, -1).mean((1, 3)); d = b - a; sh = np.abs(m(d)).max(-1); de = m(np.abs(d)).max(-1); y, x = np.unravel_index(sh.argmax(), sh.shape)
        im = np.concatenate([a, b, np.clip(128 + 4 * d, 0, 255)], 1)[::max(1, W // 960), ::max(1, W // 960)]; p = s.tmp + '/j.jpg'; Image.fromarray(im.clip(0, 255).astype('u1')).save(p, quality=90); s.finish(it, {'.jpg': p}, time.time() - t, dict(shift=float(sh.max()), broad=float(np.abs(m(d, W // 10)).max()), detail=float(de.max()), typical=float(np.median(sh)), at=[int(x * k * 1280 / W), int(y * k * 1280 / W)]))
def ffmpeg():
    p = shutil.which('ffmpeg')
    if not p: import imageio_ffmpeg; p = imageio_ffmpeg.get_ffmpeg_exe()      # setup_machine.sh installs this one
    return p
def ff(*a, **k):
    import ctypes; return subprocess.Popen([ffmpeg(), '-v', 'error', '-nostdin', '-y', *map(str, a)] if 'stdin' not in k else [ffmpeg(), '-v', 'error', '-y', *map(str, a)], preexec_fn=lambda: ctypes.CDLL(None).prctl(1, signal.SIGKILL), **k)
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
WORK = dict(hero=do_hero, life=do_life, crest=do_crest, slope=do_slope, chairs=do_chairs, town=do_town, views=do_views, sleigh=do_sleigh, frames=do_frames, joins=do_join, clips=do_clip, video=do_video)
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
def sources(root): L = sorted([os.path.relpath(os.path.join(d, f), root) for q in ('blender', 'scripts') for d, _, F in os.walk(f'{root}/{q}') for f in F if f.endswith(('.py', '.c', '.sh')) and '__pycache__' not in d and '/.' not in d]); return L, h([(f, filehash(f'{root}/{f}')) for f in L])
def snapshot(root, work):
    """A copy of the programs as they are now, so that nobody's edits during a long run mix into it. build/ stays shared, except the small compiled helpers."""
    L, k = sources(root); d = f'{work}/state/src-{k}'; here = h(os.path.realpath(root), next((l for l in open('/proc/cpuinfo') if l.startswith(('flags', 'Features'))), ''))
    if not os.path.exists(d + '/ready') or sources(d)[1] != k:      # a copy cut by a power cut is made again
        shutil.rmtree(d, ignore_errors=True)
        for f in L: os.makedirs(os.path.dirname(f'{d}/{f}'), exist_ok=True); shutil.copy2(f'{root}/{f}', f'{d}/{f}')
        os.makedirs(d + '/build')
    else:      # compiled again at every start: they may be for another processor (a copied work folder), or cut by a power cut
        for f in os.listdir(d + '/build'):
            if f.endswith('.so'): os.remove(f'{d}/build/{f}')
    for f in os.listdir(root + '/build'):      # looked at every time: something may be new in build/, and links of another machine lead nowhere
        q, t = os.path.realpath(f'{root}/build/{f}'), f'{d}/build/{f}'
        if f.endswith(('.so', '.part')) or q == os.path.realpath(work) or os.path.islink(t) and os.readlink(t) == q: continue
        if os.path.lexists(t): os.remove(t)
        os.symlink(q, t)
    open(d + '/ready', 'w').write(here)
    for f in os.listdir(f'{work}/state'):
        if f.startswith('src-') and f != f'src-{k}': shutil.rmtree(f'{work}/state/{f}', ignore_errors=True)
    return d
class Run:
    """Keeps three lanes busy side by side: big Blender steps under the render lock, sleigh pictures in the small lane, and frames and clips on what is left of the processor"""
    def __init__(s, film, a, src):
        s.f, s.st, s.a, s.src = film, film.st, a, src; s.jobs = {}; s.fail = {}; s.n = 0; s.stop = s.starved = s.found = False; s.t0 = time.time(); s.cool = 0; s.T = [i for i in film.items if id(i) in film.targets]; s.asked = set(); s.dead = set(); s.first = {}; s.last = time.time() - 240; s.changed = False; s.cut = 1 if a.alone else read_json(film.st.work + '/state/cut.json') or 2      # bands per key picture
        s.small = [] if a.alone else os.environ.get('FILM_SMALL_CMD', f'{src}/scripts/small.sh').split()
        for i in s.T: i.done
        s.open = {k: [i for i in s.T if i.kind == k and not i._side] for k in STAGES}
    def todo(s, i):
        """True: can be made now. None: must still wait for what it is made from. False: finished, in work or given up."""
        if i._side or id(i) in s.dead or any(id(i) in j['ids'] for j in s.jobs.values()): return False
        if any(u._side is None for u in i.up): return None
        if id(i) not in s.asked: s.asked.add(id(i)); s.found |= i.done      # its fingerprint is known only now: perhaps it is there from an earlier run or another machine
        if i._side: return False
        return None if any(u._side.get('thrown') for u in i.up) and s.missing(i) else True
    def missing(s, i):
        """To make i again, pictures are needed that --thin has thrown away: they become open work once more"""
        q = [u for u in i.up if u._side.get('thrown') and not s.st.good(u.kind, f'{u.name}.{u.fp}', u._side)]
        for u in q: s.st.drop(u.kind, f'{u.name}.{u.fp}'); u._side = None; s.f.targets.add(id(u)); u in s.T or s.T.append(u); u in s.open[u.kind] or s.open[u.kind].append(u)
        s.found |= bool(q); return q
    def thin(s, items):
        """Throws away the key and sleigh pictures among these that no unfinished frame or join needs"""
        if not hasattr(s, 'down'):
            s.down = {}
            for i in s.f.items:
                if i.kind in ('frames', 'joins'): [s.down.setdefault(id(u), []).append(i) for u in i.up]
        for u in {id(u): u for u in items if u.kind in ('keys', 'layers', 'chairs') and u._side}.values():
            if all(i._side or i.done for i in s.down.get(id(u), ())):
                if not u._side.get('thrown'): u._side['thrown'] = True; write_json(u.base + '.json', u._side)      # the note first: a stop in between loses nothing
                for e in u._side['files']: os.path.exists(u.base + e) and os.remove(u.base + e)
    def can(s, kind): s.open[kind] = [i for i in s.open[kind] if not i._side]; return [i for i in s.open[kind] if s.todo(i)]
    def start(s, lane, do, items, cmd=(), nice=0, mb=500, **par):
        s.n += 1; w = s.st.work; p = f'{w}/state/jobs/{s.n:06d}-{do}.json'; J = []
        for i in items:
            j = i.job(); J.append(j)
            if isinstance(i, Scene): j['fp0'] = i.fp0
        write_json(p, dict(do=do, items=J, work=w, boss=[os.getpid(), started(os.getpid())], **par)); log = open(p[:-5] + '.log', 'w'); env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
        if lane == 'cpu': env.update(OMP_NUM_THREADS='1', WARP_THREADS='1', OPENBLAS_NUM_THREADS='1')
        P = subprocess.Popen([*cmd, *(['nice', '-n', str(nice)] if nice else []), sys.executable, f'{s.src}/scripts/make_film.py', '_step', p], stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True, env=env); s.jobs[s.n] = dict(p=P, lane=lane, do=do, items=items, ids={id(i) for i in items}, path=p, t=time.time(), mb=mb)
    def kill(s, n, why):
        j = s.jobs[n]; j['why'] = why
        try: os.killpg(j['p'].pid, signal.SIGKILL)
        except ProcessLookupError: pass
    def reap(s):
        for n, j in list(s.jobs.items()):
            code = j['p'].poll()
            if code is None: continue
            del s.jobs[n]; its = j['items']; log = j['path'][:-5] + '.log'; e = read_json(j['path'] + '.end') or {}; key = (j['do'], its[0].name); t = time.time() - s.t0
            for i in its: i._side = None; i._fp = None if isinstance(i, Scene) else i._fp
            got = [i for i in its if i.done and not (isinstance(i, Scene) and not i.have)]; [os.path.exists(q) and os.remove(q) for q in (j['path'], j['path'] + '.end')]
            say = f"{clock(t)}  {j['do']}: {len(got)} of {len(its)} done, " + (f'{got[0].name} to {got[-1].name}' if len(got) > 1 else its[0].name) + (f", {e['busy']:.0f} s work" if e else '') + (f", {e['wait']:.0f} s waiting for the lock" if e.get('wait', 0) > 5 else '')
            print(say + (f", stopped: {j['why']}" if j.get('why') else f', ended with {code}' if code else ''), flush=True)
            if e: open(f'{s.st.work}/state/turns.jsonl', 'a').write(json.dumps(dict(lane=j['lane'], do=j['do'], n=len(got), at=int(time.time()), **e)) + '\n')
            if j['do'] == 'views':      # a scene of a gigabyte whose pictures are all there is not needed any more
                for t in s.f.towns:
                    if t.have and all(i._side or i.done for i in t.keys + t.caps): os.remove(t.base + '.blend')
            if j['do'] == 'views' and (code == 3 or not got) and not j.get('why'):      # no whole picture, but perhaps some bands of one
                new = [q for i in its[len(got):len(got) + 3] for q in band_files(i.base, s.cut).values() if i.kind == 'keys' and os.stat(q).st_mtime > j['t']]
                if code == 3 and not new and s.cut < 8 and not s.a.alone: s.cut *= 2; write_json(f'{s.st.work}/state/cut.json', s.cut); print(f'  a key picture does not fit in a turn of 5 minutes: from now on in {s.cut} bands', flush=True); continue
                if new: s.fail.pop(key, None); continue
            if s.a.thin and j['do'] in ('frames', 'joins'): s.thin([u for i in got for u in i.up])
            if code == 0 and got: os.remove(log); s.fail.pop(key, None); continue
            if ' MB are free' in tail(log) or ' MB are free' in ''.join(open(log, errors='replace').readlines()[-3:]): s.cool = time.time() + 30; continue      # small.sh stopped it to make room for others: no fault of this job
            if j.get('why'): s.cool = time.time() + 20; continue
            hurt = 0      # no success: is one of the files it read damaged?
            for u in {id(u): u for i in its[len(got):len(got) + 60] for u in i.up}.values():
                if u._side and not s.st.good(u.kind, f'{u.name}.{u.fp}', u.side, True):
                    print('  damaged, will be made again:', u.kind, u.name, flush=True); hurt += 1
                    if u.kind == 'town': os.path.exists(u.base + '.blend') and os.remove(u.base + '.blend')
                    else: s.st.drop(u.kind, f'{u.name}.{u.fp}'); u._side = None; u in s.open[u.kind] or s.open[u.kind].append(u)
            if hurt or got: continue
            s.fail[key] = s.fail.get(key, 0) + 1; print('  no progress; see', log, '|', tail(log), flush=True); s.cool = time.time() + 2
            if s.fail[key] >= (2 if code == 3 and j['do'] == 'town' else 3): s.dead.add(id(its[0])); print(f'  given up after {s.fail[key]} attempts:', *key, '(what does not need it goes on)' + ('; it does not fit in a turn of 5 minutes, --alone would let it finish' if code == 3 and not s.a.alone else ''), flush=True)
    def guard(s):
        """When memory gets short, our own newest helper is stopped; it loses one frame at most"""
        f = free_mb(); mine = {q: [n for n, j in s.jobs.items() if j['lane'] == q and not j.get('why')] for q in ('cpu', 'small', 'big')}
        if f < 1000 and mine['cpu']: s.kill(max(mine['cpu']), f'only {f} MB of memory were free')
        elif f < 800 and mine['small'] and s.a.alone: s.kill(mine['small'][0], f'only {f} MB of memory were free')
        elif f < 600 and mine['big']: s.kill(mine['big'][0], f'only {f} MB of memory were free')
        return f
    def feed(s, free):
        lanes = [j['lane'] for j in s.jobs.values()]; al = s.a.alone; f = s.f; s.starved = False
        if time.time() < s.cool: s.starved = True; return
        lim = dict(turn=3000) if al else dict(turn=TURN, hard=HARD)
        if 'big' not in lanes and not s.a.no_big:
            need = {t: [i for i in t.caps + t.keys if id(i) in f.targets and s.todo(i) is not False] for t in f.towns if id(t) not in s.dead}; have = {t for t in need if t.have}
            for t in sorted((t for t in need if need[t]), key=lambda t: t not in have):      # a finished scene is used up before the next one is built
                if t not in have: s.start('big', 'town', [t], lock=True, mb=6000, **({} if al else dict(hard=HARD))); break
                its = [i for i in need[t] if s.todo(i)]
                if its: s.start('big', 'views', its, lock=True, cut=s.cut, blend=t.base + '.blend', mb=max([i.side['info'].get('peak', 0) for q in f.towns for i in q.keys + q.caps if i._side] or [10500]), **lim); break
        px = f.W * f.H; big = px * f.cfg['key_scale'] ** 2; promised = sum(max(0, j['mb'] - rss(j['p'].pid)) for j in s.jobs.values())
        if 'small' not in lanes and al and free - promised < 3000: s.starved = True
        elif 'small' not in lanes:
            par = dict(cmd=s.small, nice=5 if al else 0, turn=900 if al else SMALL_TURN, mb=2300); light, pics, lift = s.can('light'), s.can('layers'), s.can('chairs')
            if s.open['layers'] and not f.hero.have and id(f.hero) not in s.dead: s.start('small', 'hero', [f.hero], **par)
            elif f.life and s.open['life'] and s.todo(f.life): s.start('small', 'life', [f.life], **par)
            elif f.crest and s.open['crest'] and s.todo(f.crest): s.start('small', 'crest', [f.crest], **par)
            elif f.slope and s.open['chairs'] and not f.slope.have and id(f.slope) not in s.dead: s.start('small', 'slope', [f.slope], **par)
            elif light: s.start('small', 'sleigh', light[:20], blend=None, **par)
            elif (pics or lift) and s.a.thin and shutil.disk_usage(s.st.work).free < 6e9 and s.can('frames'): s.starved = True      # first use up what is there
            elif lift and (not pics or lift[0].par['frame'] <= pics[0].par['frame']): s.start('small', 'chairs', lift[:300 if al else 80], blend=f.slope.base + '.blend', **par)
            elif pics: s.start('small', 'sleigh', pics[:300 if al else 80], blend=f.hero.base + '.blend', **par)
        promised = sum(max(0, j['mb'] - rss(j['p'].pid)) for j in s.jobs.values())
        for k, do, mb, many in (('video', 'video', 400, 1), ('audio', 'video', 200, 1), ('clips', 'clips', int(300 + 500 * px / 921600), 1), ('joins', 'joins', int(300 + 150 * big / 1e6), 4), ('frames', 'frames', int(600 + 600 * big / 1e6), 48)):
            if lanes.count('cpu') >= s.a.cpu: break
            q = s.can(k)
            if k == 'frames' and q:      # neighbours in one go, because they share key pictures
                run = q[:1]
                for i in q[1:many]:
                    if i.par['frame'] != run[-1].par['frame'] + 1: break
                    run.append(i)
                q = run if len(run) >= 12 or time.time() - s.first.setdefault(run[0].name, time.time()) > 45 or not s.open['layers'] + s.open['chairs'] else []; s.starved |= not q
            if not q: continue
            if free - promised - 1200 < mb: s.starved = True; continue
            s.start('cpu', do, q[:many], nice=10, mb=mb); break
    def go(s):
        for g in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP): signal.signal(g, lambda *_: setattr(s, 'stop', True))
        if s.a.thin: s.thin(s.f.items)
        while not s.stop:
            s.found = False; s.reap(); s.feed(s.guard()); s.st.save()
            if time.time() - s.last > 300:
                s.last = time.time(); print(short(s), flush=True)
                if not s.changed and os.path.basename(s.src) != 'src-' + sources(os.path.abspath(s.a.project))[1]: s.changed = True; print('note: programs were edited since this run began. It goes on with the copy it made; stop and start again to use the new ones', flush=True)
            if shutil.disk_usage(s.st.work).free < 3e9: print('stopped: less than 3 GB of disk are free', flush=True); s.stop = True
            if not s.jobs and not s.starved and not s.found: break      # found: something turned out to be there already, so what needs it can now begin
            time.sleep(.3)
        for n in list(s.jobs): s.kill(n, 'the run was stopped')
        for j in s.jobs.values(): j['p'].wait()
        s.reap(); s.st.save(); shutil.rmtree(f'{s.st.work}/tmp', ignore_errors=True); rest = {k: sum(not i._side for i in s.T if i.kind == k) for k in STAGES if k != 'town'}; return {k: v for k, v in rest.items() if v}
def rss(pid):
    """Memory in MB of a process and what it started"""
    try: kids = open(f'/proc/{pid}/task/{pid}/children').read().split(); return int(open(f'/proc/{pid}/statm').read().split()[1]) * 4 // 1024 + sum(rss(k) for k in kids)
    except (OSError, IndexError): return 0
def tail(p):
    try: L = [l.strip() for l in open(p, errors='replace') if l.strip()]; return L[-1][:300] if L else 'no message'
    except OSError: return ''
clock = lambda t: f'{int(t // 3600)}:{int(t % 3600 // 60):02d}:{int(t % 60):02d}'
def hours(t): return f'{t:.0f} s' if t < 100 else f'{t / 60:.0f} min' if t < 5400 else f'{t / 3600:.1f} h'
def turns(p):
    """The notes about finished jobs; a line damaged by a power cut is passed over"""
    out = []
    try: L = open(p, errors='replace').readlines()
    except OSError: return out
    for l in L:
        try: q = json.loads(l)
        except ValueError: continue
        if isinstance(q, dict) and {'lane', 'do', 'busy', 'wait'} <= set(q): out.append(q)
    return out
def left_time(f, items, cpus=2, alone=False):
    """Seconds left in each of the three lanes that work side by side, from measured seconds where there are any"""
    un = [i for i in items if not i.done]; E = {k: sum(i.est() for i in un if i.kind == k) for k in STAGES}; T = f.st.work + '/state/turns.jsonl'; L = turns(T)[-400:]; out = {}
    ids = set(map(id, un)); towns = [t for t in f.towns if any(id(i) in ids for i in t.caps + t.keys)]; E['town'] = sum(t.est() for t in towns if not t.have); load = [q['load'] for q in L if q['do'] == 'views' and q.get('load')]; load = sorted(load)[len(load) // 2] if load else 12
    big = E['town'] + E['light0'] + E['keys']; big += (len(towns) if alone else math.ceil((E['light0'] + E['keys']) / (TURN - load - 20))) * (load + 12) if big else 0; small = (E['hero'] if not f.hero.done else 0) + E['light'] + E['layers'] + E['slope'] + E['chairs']; small *= 1.06; cpu = sum(E[k] for k in ('frames', 'joins', 'clips')) / max(cpus, 1); end = E['audio'] + E['video']
    for lane, v in (('big', big), ('small', small)):
        q = [x for x in L if x['lane'] == lane][-30:]; b, w = sum(x['busy'] for x in q), sum(x['wait'] for x in q); out[lane] = (v, v * (1 + w / b) if b > 60 else v)
    out['cpu'] = cpu, cpu; out['end'] = end, end; return out
def short(s): e = left_time(s.f, s.T, s.a.cpu, s.a.alone); n = {k: (sum(i.done for i in s.T if i.kind == k), sum(i.kind == k for i in s.T)) for k in ('keys', 'layers', 'chairs', 'frames')}; return f"{clock(time.time() - s.t0)}  " + ', '.join(f'{k} {a}/{b}' for k, (a, b) in n.items() if b) + f"; about {hours(max(e['big'][1], e['small'][1], e['cpu'][1]) + e['end'][1])} to go; {free_mb()} MB free; working on " + (', '.join(f"{j['do']} {j['items'][0].name}" for j in s.jobs.values()) or 'nothing')

# ---------- commands ----------
def hold(work):
    os.makedirs(work + '/state', exist_ok=True); lk = open(work + '/state/run.lock', 'w')
    try: fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB); return lk
    except BlockingIOError: raise SystemExit('another make_film.py is working in ' + work)
def running(work):
    try:
        with open(work + '/state/run.lock') as q: fcntl.flock(q, fcntl.LOCK_SH | fcntl.LOCK_NB); return False
    except BlockingIOError: return True
    except OSError: return False
def make(a, read_only=False):
    root = os.path.abspath(a.project); work = os.path.abspath(a.work or f'{root}/build/film'); [os.makedirs(f'{work}/{d}', exist_ok=True) for d in ['state', 'state/jobs', 'deps', 'tmp', *STAGES]] if not read_only else None
    cfg = dict(DEFAULTS, **{k: v for k, v in (read_json(work + '/state/settings.json') or {}).items() if k in DEFAULTS})
    for q in a.set or ():
        k, v = q.split('=', 1); assert k in DEFAULTS, f'unknown setting {k}; there are {", ".join(DEFAULTS)}'; cfg[k] = type(DEFAULTS[k])(v)
    if not read_only: write_json(work + '/state/settings.json', cfg)
    now = [f'{work}/state/{q}' for q in os.listdir(work + '/state') if q.startswith('src-') and os.path.exists(f'{work}/state/{q}/ready')] if read_only and running(work) else []; src = snapshot(root, work) if not read_only else now[0] if now else root; st = Store(src, work, read_only); st.set = cfg; f = Film(src, st, cfg); f.choose(a.part, a.only); return f
def table(f, a):
    print(f"{f.R.N} sleigh pictures ({f.R.R} ride, {f.R.L} resting loop), {len(f.frames)} finished frames (smoke, cars and snow repeat after {f.cyc} loops), {f.W}x{f.H}; key pictures {round(f.W * f.cfg['key_scale'])}x{round(f.H * f.cfg['key_scale'])}, {f.cfg['key_spp']} samples; {len(f.towns)} stretches; the lift's chairs in {len(f.chairs)} pictures" + (f", {min(f.chairs) / FPS:.1f} to {(max(f.chairs) + 1) / FPS:.1f} s" if f.chairs else '') + f"; at most {f.lim} shopfronts in full detail in one stretch")
    for t in f.towns: q = t.q; print(f"  {t.name}  {q['f0'] / FPS:6.1f} to {q['f1'] / FPS:6.1f} s  {'street' if q['ground'] else 'air   '}  {len(t.keys):3d} key renders, {len(t.caps):2d} lights, {len(q['full']):2d} fronts in full ({q['full'][0] + ' to ' + q['full'][-1] if q['full'] else '-'}), {' '.join(q['parts']) or 'looks at ' + ' '.join(q['blocks'])}{'  (*)' if len(q['parts']) > 2 and 'lincoln' in q['parts'] else ''}")
    if not a.alone and any(len(t.q['parts']) > 2 and 'lincoln' in t.q['parts'] for t in f.towns): print('  (*) too much to build in one turn of 5 minutes (the last stretch took 285 s and was stopped before it was saved, on 4 busy cores): give --alone on a machine that is ours')
def status(f, a, plan=False):
    I = [i for i in f.items if id(i) in f.targets]; dn = [i.done for i in I]; f.st.learn(I); cp = a.cpu
    if plan: table(f, a)
    print(f"{'':10s}{'done':>7s} {'of':>6s}   {'seconds each':>12s}   left, one after another")
    for k in STAGES:
        q = [i for i in I if i.kind == k]
        if q: n = sum(i.done for i in q); av = sum(i.est() for i in q) / len(q); print(f"{k:10s}{n:7d} {len(q):6d}   {av:9.1f} {'(measured)' if k in f.st.pace else '(guess)   '} {hours(sum(i.est() for i in q if not i.done))}")
    e = left_time(f, I, cp, a.alone); print('three things go on side by side:'); [print(f'  {n:34s} {hours(v[0]):>8s}' + (f', {hours(v[1])} with the waiting for the lock seen lately' if v[1] > v[0] * 1.05 else '')) for n, v in (('town scenes, light, key pictures', e['big']), ('sleigh pictures', e['small']), (f'frames and clips, {cp} at a time', e['cpu']), ('sound, video, last check', e['end']))]
    shared = max(e['big'][1], e['small'][1], e['cpu'][1]) + e['end'][1]; print(f"time left: at least {hours(shared)}, at most {hours(e['big'][1] + e['small'][1] + e['cpu'][1] + e['end'][1])} (they share {os.cpu_count()} cores)"); b = a_disk(f, I, a.thin); du = shutil.disk_usage(f.st.work if os.path.isdir(f.st.work) else ROOT).free / 1e9; print(f'disk: about {b:.0f} GB more needed, {du:.0f} GB free' + ('   NOT ENOUGH' + ('' if a.thin else f'; with --thin about {a_disk(f, I, True):.0f} GB') if b > du else ''))
    if a.command == 'status' and not running(f.st.work): print('no run is working at the moment')
    elif a.command == 'status':
        print('a run is working now:')
        for p in sorted(os.listdir(f.st.work + '/state/jobs')):
            if p.endswith('.log') and os.path.exists(f'{f.st.work}/state/jobs/{p[:-4]}.json'): print('  ', p[7:-4], '-', tail(f'{f.st.work}/state/jobs/{p}'))
    P = f.problems(); print(f'{len(P)} things to look at:' if P else 'checks so far: nothing to report'); [print('  ', x) for x in P[:40]]
    if f.joins and any(j.done for j in f.joins): print('joins measured (largest difference over a tenth of the width, of 255):', ', '.join(f"{j.par['frame'] / FPS:.1f} s {j.side['info']['broad']:.1f}" for j in f.joins if j.done))
    if f.audio is None: print('there is no soundtrack at', f.cfg['music'], 'yet (music/soundtrack.py build makes it): the video waits for it')
MB_FRAME = .02      # one encoded picture of 1280x720 with snow: .012 measured on a soft picture, more for a detailed one; the clips themselves count as soon as there are some
def a_disk(f, I, thin=False):
    """GB still to be written, from the size of what is there"""
    g = dict( keys=16 * f.W * f.H * f.cfg['key_scale'] ** 2 / 3.69e6, light0=5, light=6, layers=1.1 * f.W * f.H / 921600, chairs=.3 * f.W * f.H / 921600, life=1, frames=1. * f.W * f.H / 921600)       # measured: layers .5 and 1.1, a soft frame .6
    for k in g:
        q = [sum(v[0] for v in i.side['files'].values()) / 1e6 for i in I if i.kind == k and i.done]
        if q: g[k] = sum(q) / len(q)
    c = [(i.side['files']['.mp4'][0] / 1e6, i.n) for i in f.clips if i.done]; rate = sum(v[0] for v in c) / sum(v[1] for v in c) if c else MB_FRAME * f.W * f.H / 921600
    g['clips'] = rate * sum(i.n for i in f.clips) / len(f.clips); g['video'] = sum(i.side['files']['.mp4'][0] / 1e6 if i.done else rate * i.n for i in f.seq) + f.total / FPS * .032      # the resting loop is in there over and over
    v = {k: sum(g.get(k, 0) for i in I if i.kind == k and not i.done) / 1e3 for k in g}
    if thin: v['keys'], v['layers'], v['chairs'] = min(v['keys'], 1), min(v['layers'], 2), min(v['chairs'], 1)
    return sum(v.values()) + 2      # and a scene or two
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('command', choices='plan run status verify merge clean selftest _step'.split()); p.add_argument('dirs', nargs='*'); p.add_argument('--alone', action='store_true'); p.add_argument('--thin', action='store_true'); p.add_argument('--part'); p.add_argument('--only'); p.add_argument('--work'); p.add_argument('--project', default=ROOT); p.add_argument('--set', nargs='+', action='extend'); p.add_argument('--out'); p.add_argument('--cpu', type=int, default=max(1, os.cpu_count() // 2), help='frame and clip workers beside the rendering'); p.add_argument('--no-big', action='store_true', help='nothing that needs the render lock'); a = p.parse_args()
    if a.command == '_step': return step(a.dirs[0])
    if a.command == 'selftest': sys.exit(selftest(*a.dirs) or 0)
    root = os.path.abspath(a.project); work = os.path.abspath(a.work or f'{root}/build/film')
    if a.command in ('plan', 'status'):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL); f = make(a, True); status(f, a, a.command == 'plan'); return
    lk = hold(work)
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
    b, du = a_disk(f, [i for i in f.items if id(i) in f.targets], a.thin), shutil.disk_usage(work).free / 1e9
    if b > du: print(f'note: about {b:.0f} GB will be needed and {du:.0f} GB are free' + ('' if a.thin else '; --thin needs much less'))
    if not (a.part or a.only) and not shutil.which('ffprobe'): print('note: ffprobe is missing on this machine; the last check of the video needs it')
    if a.part: print(f'part {a.part}: film seconds {f.range[0] / FPS:.1f} to {f.range[1] / FPS:.1f}')
    old = f.outdated()
    if old: print('finished earlier, but no longer fitting the present scene, route or settings, or waiting for something that must be made again:', ', '.join(f'{v} {k}' for k, v in old.items()), '(clean deletes the old ones; undo the change and they count again)', flush=True)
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
# ---------- the toy film ----------
TOY_LIFT = '''from journey import LOOP
def lift_rope(): l = np.arange(0, 120.1, 5.); return dict(P=np.c_[-9 + 0 * l, 430 + np.abs(l - 60) / 2, 7 + 0 * l], l=l)      # a rope along the street, up and down again; it stands as before after 1.2 s
def lift_places(t): u = (np.arange(6) * 20 + (t - LOOP[0]) / 1.2 * 20) % 120; R = lift_rope(); return np.stack([np.interp(u, R['l'], R['P'][:, j]) for j in range(3)], 1) - [0, 0, 900 * (t < 1.2)], 0 * u, 0 * u, 0 * u      # not in the picture for the first 1.2 s
def lift_pose(t):
    for o in bpy.data.collections['lift_chairs'].objects: o.location = lift_places(t)[0][o['chair']]
def jumps(col):
    C = bpy.data.collections.new('lift_chairs'); bpy.context.scene.collection.children.link(C); C.hide_render = True
    for i in range(6): b = kit.Build(C, 'liftchair'); b.box(-.9, .9, -.4, .4, -2.4, -1.6, kit.glow((.2, .5, 1), 1.5), 0); o = b.finish()[0]; o['chair'] = i; o.rotation_mode = 'QUATERNION'
'''
TOY = {
'journey.py': '''"""Toy route: 12 m along the street, then rest"""
import numpy as np
FPS = 24; HOLD = .3; ARR = 2.6; LOOP = (3.2, 4.4); DUR = LOOP[1]; FRAMES = int(DUR * FPS)
A_ = np.linspace(0, 12, 25); P = np.c_[0 * A_, 430 + A_, 0 * A_]
def way(t): return np.array([0., 1., 0.])
def gone(t): k = float(np.clip((t - HOLD) / (ARR - HOLD), 0, 1)); return 12 * k * k * (3 - 2 * k)
def at(t): l = gone(t); return np.array([0., 430 + l, 0.]), l
def Z(s): return 0. * s
def near(s, d): return 0. * np.atleast_1d(np.asarray(s, float))
def trail(s): return 0., 1.
def gait(t): return float(np.clip((gone(t + .05) - gone(t - .05)) * 5, 0, 1))
def sleigh(t): p, l = at(t); return p, 0., 0., 0., l / 2.5, 0.
def camera(t): p = at(t)[0]; return p + np.array([1.6 + .02 * p[1] - 8.6, -8.5, 3.2]), p + np.array([0, 6., 1.]), 28.
''',
'facade.py': 'class F: lod = 0\n', 'street.py': 'class M:\n    def flush(s, col): pass\nMERGE = M()\n',
'terrain.py': 'import kit\n' + TOY_LIFT + 'def hill(col): b = kit.Build(col, "ridge"); b.box(-300, 300, 1050, 1100, -5, 60, kit.plain((.3, .35, .5)), 0); b.finish(); x, y = [v.ravel() for v in np.meshgrid(np.arange(-60, 61, 5.), np.arange(320, 561, 5.))]; i = np.arange(49 * 25).reshape(49, 25); mesh(col, "hill", np.c_[x, y, .02 + .01 * np.sin(y / 3)], [np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)], [kit.plain((.8, .84, .95), .8)])\n',
'hero.py': '''import bpy, math, kit
def team(col):
    red = kit.plain((.5, .02, .02)); b = kit.Build(col, 'sleigh'); b.box(-.7, .7, -1, 1, .3, 1.2, red, .03); b.box(-.3, .3, -.4, .2, 1.2, 2.2, red, .03); b.finish(); A = []
    l = bpy.data.lights.new('lantern', 'POINT'); l.energy = 60; l.color = (1, .7, .4); l.shadow_soft_size = .1; o = bpy.data.objects.new('lantern', l); o.location = (.8, 1.2, 1.5); col.objects.link(o)
    for i in range(3):
        for s in (-1, 1): c = kit.Build(col, 'deer'); c.box(-.2, .2, -.7, .7, .8, 1.4, kit.plain((.25, .14, .07)), .03); c.box(-.05, .05, .6, .8, 0, 1.9, kit.plain((.2, .1, .05)), .01); q = c.finish(); q[0].location = (s * .5, 3 + i * 2.5, 0); q[0]['ph'] = (i * .2 + (s > 0) * .07); A.append(q[0]); [setattr(z, 'parent', q[0]) for z in q[1:]]
    return A
def set_pose(a, ph, amp=1., nod=(0, 0)): a.rotation_euler = (.05 * amp * math.sin(6.283 * ph) + nod[0] * .2, 0, 0)
''',
'life.py': '''import os, numpy as np
def bake(path): np.savez(path, gain=np.array([1.02, 1., 1.]))
def overlay(rgb, depth, t, cam): return rgb * np.load(os.environ['LIFE_DATA'])['gain'].astype('f4')
''', 'blocks/__init__.py': '', 'blocks/aspen.py': 'EXCLUDE = []\ndef carve(col): pass\ndef fir(*a): pass\ndef ground(col, step): import bpy; o = bpy.data.objects.new("aspen", None); col.objects.link(o)\ndef street(col): pass\ndef homes(col): pass\n',
'blocks/aspen_house.py': 'def house(col): pass\ndef yard(col): pass\n', 'blocks/oldtown.py': 'EXCLUDE = []\nFIRS = True\ndef carve(col): pass\n', 'blocks/valley.py': 'EXCLUDE = []\nHILLS = 100\ndef carve(col): pass\n', 'blocks/streetscape.py': '''import bpy, kit, numpy as np
BULB_STEPS, BULB_GROW = 1, 1.25
def ground(col, s0, s1, fine, Z, trail): b = kit.Build(col, 'road'); b.box(-60, 60, s0, s1, -.3, 0, kit.plain((.8, .84, .95), .8), 0); b.finish()
def dress(col, s0, s1, Z):
    b = kit.Build(col, 'lamps')
    for s in np.arange(int(s0 // 26 + 1) * 26, min(s1, 560), 26):
        for x in (-6, 6):
            b.box(x - .06, x + .06, s - .06, s + .06, 0, 4, kit.plain((.05, .05, .05)), 0); l = bpy.data.lights.new('lamp', 'POINT'); l.energy = 300; l.color = (1, .75, .45); l.shadow_soft_size = .2; o = bpy.data.objects.new('lamp', l); o.location = (x, s, 4.3); col.objects.link(o)
    b.finish()
'''}
TOY_BLOCK = '''import kit, facade
def house(x, s, w, c):
    def f(col, z):
        b = kit.Build(col, 'house'); e = 1 if x > 0 else -1; b.box(*sorted((x, x + 10 * e)), s - w, s + w, 0, 8, kit.plain(c), 0)
        for q in (-.6, 0, .6):
            for h in (1, 4.5):
                b.box(*sorted((x - .05 * e, x)), s + q * w - .8, s + q * w + .8, h, h + 2, kit.glow((1, .6, .25), 2.5), 0)
                if not facade.F.lod: b.box(*sorted((x - .1 * e, x)), s + q * w - .04, s + q * w + .04, h, h + 2, kit.plain((.1, .1, .1)), 0)
        b.finish()
    return f
BUILDINGS = {%s}
'''
def selftest(d, only='all', budget='100000'):
    """Toy film through the real programs of blender/ (film, lean, fast, keys, warp, grade, herolayer) with a toy street. Goes on where it was, so it can itself be run in pieces: it begins nothing new after budget seconds."""
    T0 = time.time(); left = lambda: float(budget) - (time.time() - T0)
    import random; d = os.path.abspath(d); P = d + '/proj'; B = P + '/blender'; W = d + '/work'; log = lambda *a: print('TEST', *a, flush=True); rows = dict(b900=[('942', -13, 396, 8, (.4, .1, .08)), ('912', -13, 443, 5, (.1, .3, .15)), ('902', -13, 462, 6, (.5, .4, .3)), ('929', 13, 411, 7, (.3, .3, .4)), ('917', 13, 431, 7, (.5, .15, .1)), ('911', 13, 450, 7, (.35, .3, .2)), ('903', 13, 464, 6, (.2, .3, .4))], b800l=[('842', -13, 501, 9, (.45, .2, .1))], b800r=[('843', 13, 505, 9, (.2, .25, .3))], b700=[('744', -13, 614, 9, (.3, .1, .1))], b500=[('644', -13, 300, 9, (.3, .3, .1))])
    if not os.path.exists(d + '/ready'):
        shutil.rmtree(P, ignore_errors=True); os.makedirs(B + '/blocks'); os.makedirs(P + '/scripts'); os.makedirs(P + '/build'); os.symlink(os.path.realpath(ROOT + '/build/assets'), P + '/build/assets')
        for f in 'film.py lean.py fast.py keys.py warp.py grade.py herolayer.py kit.py village.py liftlayer.py'.split() + [f for f in os.listdir(ROOT + '/blender') if f.endswith('.c')]: shutil.copy2(f'{ROOT}/blender/{f}', B)
        t = open(B + '/film.py').read(); assert "'644': 730" in t; t = t.replace("'644': 730", "'644': 300"); t, k = re.subn(r'(?m)^VIEW = .*$', 'VIEW = dict(lincoln=[(0, 999)], aspen=[(0, .9)], home=[], oldtown=[], valley=[])', t); assert k == 1; open(B + '/film.py', 'w').write(t)      # 120 m behind the camera from the start (within 60 m the planner counts a house: its windows light the snow)
        for f, t in TOY.items(): open(f'{B}/{f}', 'w').write(t)
        for n in {a.name for q in ast.walk(ast.parse(open(B + '/film.py').read())) if isinstance(q, ast.ImportFrom) and q.module == 'blocks' for a in q.names}:      # parts of the town the toy knows nothing of: they do nothing
            if not os.path.exists(f'{B}/blocks/{n}.py'): open(f'{B}/blocks/{n}.py', 'w').write('EXCLUDE = []\ndef __getattr__(n):\n    if n[:2] == "__": raise AttributeError(n)\n    return lambda *a, **k: None\n')
        t = open(B + '/terrain.py').read(); open(B + '/terrain.py', 'w').write('import bpy, numpy as np\n' + next(q[3] for q in Code(ROOT).load('terrain')[1] if q[0] == {'mesh'}) + '\n' + t)      # the real way of making a mesh
        for b, r in rows.items(): open(f'{B}/blocks/{b}.py', 'w').write(TOY_BLOCK % ', '.join(f"'{n}': house({x}, {s}, {w}, {c})" for n, x, s, w, c in r))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'sine=f=220:d=7:r=48000', '-af', 'volume=.1', '-ac', '2', P + '/build/music.flac'], check=True); open(d + '/ready', 'w').close()
    shutil.copy2(__file__, P + '/scripts/make_film.py'); env = dict(os.environ, FILM_BIG_LOCK=d + '/big.lock', FILM_SMALL_CMD=' '); cfg = 'size=480x270 key_scale=1 key_spp=4 key_spacing=1 still_passes=2 layer_spp=4 light_spacing=100 light_size=256 light_spp=8 max_full=5 full_px=9000 max_keys=7 rides=2 every=9 cycle=2 fade=.5 clip=24 preset=veryfast music=build/music.flac'.split()
    def cmd(c, w=W, *a): return [sys.executable, P + '/scripts/make_film.py', c, '--work', w, *a, '--cpu', '1', '--set', *cfg]
    def run(w=W, *a, kill=None):
        t = time.time(); p = subprocess.Popen(cmd('run', w, *a), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); out = []; th = threading.Thread(target=lambda: [out.append(l.rstrip()) for l in p.stdout]); th.start()
        if kill:
            try: p.wait(kill[0])
            except subprocess.TimeoutExpired: p.send_signal(kill[1])
        p.wait(); th.join(); open(d + '/runs.log', 'a').write('\n'.join(['', f'== run {a} kill {kill}'] + out) + '\n'); return p.returncode, out, time.time() - t
    def state(w=W): return {f'{k}/{f[:-5]}': os.stat(f'{w}/{k}/{f}').st_mtime_ns for k in STAGES if os.path.isdir(f'{w}/{k}') for f in os.listdir(f'{w}/{k}') if f.endswith('.json')}
    count = lambda q: {k: n for k in STAGES if (n := sum(x.startswith(k + '/') for x in q))}
    def alive(): return [l for l in subprocess.run(['ps', '-eo', 'pid,args'], capture_output=True, text=True).stdout.splitlines() if f'{d}/' in l and '_step' in l]
    def shot(w=W): return {f.split('.')[0]: f'{w}/frames/{f}' for f in sorted(os.listdir(w + '/frames')) if f.endswith('.png')}
    note = read_json(d + '/note.json') or {}
    def edit(f, pat, new):      # a real change every time, also when the stage is given again after a failure
        f = f'{B}/{f}'; t = open(f).read(); q, n = re.subn(pat, new % random.randint(100, 899), t); assert n and q != t, f; open(f, 'w').write(q)
    def done(k, v=1): note[k] = v; write_json(d + '/note.json', note)
    if only in ('all', 'kills') and 'kills' not in note:
        for i in range(note.get('tries', 0), 99):
            if left() < 10: log('not finished yet: give the same command again'); return 1
            before = state(); sec = min(random.uniform(12, 90), left()); sig = random.choice([signal.SIGKILL, signal.SIGKILL, signal.SIGTERM, signal.SIGINT]); r, out, t = run(kill=(sec, sig)); time.sleep(1.5); a = alive(); now = state(); assert not a, f'left running: {a}'
            lost = set(before) - set(now); assert not lost, f'finished items disappeared: {lost}'; assert all(now[k] == v for k, v in before.items() if k[:4] != 'town'), 'finished items were made twice'
            log(f'attempt {i + 1}: ' + ('finished' if r == 0 else f'{signal.Signals(sig).name} after {t:.0f} s'), 'finished items', len(now), 'new', count(set(now) - set(before)))
            if r == 0: assert os.path.exists(P + '/build/steamboat.mp4'), out[-3:]; done('kills', i + 1); break
            done('tries', i + 1)
            assert r in (-9, 130, 1), out[-5:]
            if r == 1: log(*out[-6:]); return 1
    if only in ('all', 'again') and 'again' not in note and left() > 0:
        b = state(); f = B + '/blocks/b900.py'; t = open(f).read(); open(f, 'w').write('# a remark\n' + t.replace('def house', '# another\ndef house', 1)); r, out, s = run(); n = state(); assert r == 0 and b == n, (r, count(set(n) ^ set(b)), out[-4:]); log(f'nothing changed but a remark in a scene module: nothing was made again, {s:.0f} s'); done('again')
    if only in ('all', 'module') and 'module' not in note and left() > 0:
        b = state(); edit('blocks/b500.py', r'300, 9, \(.*?\)', '300, 9, (0.9, 0.1, 0.%d)'); r, out, s = run(); n = state(); assert r == 0 and n == b, count(set(n) - set(b)); edit('blocks/valley.py', r'HILLS = \d+', 'HILLS = %d'); r, out, s = run(); assert r == 0 and state() == b, 'a quarter that is not in the picture'; log('changed a house that is never in the picture, and a quarter of the town that no stretch sees: nothing was made again')
        edit('blocks/b800r.py', r'505, 9, \(.*?\)', '505, 9, (0.7, 0.1, 0.%d)'); r, out, s = run(); n = state(); assert r == 0, out[-5:]; assert set(n) - set(b); log(f'changed a house that is seen from everywhere, {s:.0f} s: made again', count(set(n) - set(b)))
        b = n; edit('grade.py', r'2 \*\* [.\d]+', '2 ** .7%d'); r, out, s = run(); n = state(); assert r == 0, out[-5:]; c = count(set(n) - set(b)); assert c.get('frames') and not set(c) & {'town', 'keys', 'light', 'layers', 'hero', 'slope', 'chairs'}, c; log(f'changed the grading, {s:.0f} s: made again', c); done('module')
    if only in ('all', 'damage') and 'damage' not in note and left() > 0:
        r, out, s = run(); assert r == 0, out[-5:]; q = len(state()); v = subprocess.run(cmd('clean'), env=env, capture_output=True, text=True).stdout.strip(); b = state(); r, out, s = run(); assert r == 0 and state() == b, 'clean took something that is needed'; log(f'clean: {q - len(b)} of {q} items were of earlier versions, {v}; the film is still complete')
        pick = lambda k, e: sorted(f'{W}/{k}/{f}' for f in os.listdir(f'{W}/{k}') if f.endswith(e)); hurt = {}
        for k, e, how in (('keys', '.exr', 'flip'), ('layers', '_hero.exr', 'cut'), ('chairs', '_lift.exr', 'cut'), ('frames', '.png', 'flip'), ('clips', '.mp4', 'gone'), ('light', '.npz', 'cut')):
            p = pick(k, e); j = read_json(W + '/state/settings.json'); p = p[len(p) // 2]; q = open(p, 'rb').read(); hurt[k] = os.path.basename(p)
            if how == 'gone': os.remove(p)
            else: open(p, 'wb').write(q[:len(q) // 2] if how == 'cut' else q[:len(q) // 2] + bytes([q[len(q) // 2] ^ 255]) + q[len(q) // 2 + 1:])
        r, out, s = run(); n = state(); assert r == 0, out[-5:]; again = {k for k in n if n[k] != b.get(k)}; miss = [k for k, f in hurt.items() if not any(x.startswith(k + '/' + f.split('.')[0] + '.') for x in again)]; assert not miss, miss; log(f'damaged {hurt}, {s:.0f} s: made again', count(again))
        p = pick('frames', '.png')[30]; st = os.stat(p); q = bytearray(open(p, 'rb').read()); q[len(q) // 2] ^= 255; open(p, 'wb').write(q); os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns)); v = subprocess.run(cmd('verify')[:5], env=env, capture_output=True, text=True).stdout; assert '1 damaged' in v, v; r, out, s = run(); assert r == 0, out[-5:]; log('damage that keeps size and date: found by verify, repaired'); done('damage')
    if only in ('all', 'parts') and 'parts' not in note and left() > 0:
        for i in (1, 2):
            if f'part{i}' in note: continue
            r, out, s = run(f'{d}/m{i}', '--part', f'{i}/2'); assert r == 0, out[-6:]; log(f'machine {i} of 2, {s:.0f} s:', count(state(f'{d}/m{i}'))); done(f'part{i}')
        M = d + '/merged'; shutil.rmtree(M, ignore_errors=True)
        for i in (1, 2): subprocess.run(['cp', '-rn', f'{d}/m{i}/.', M], check=False)
        b = state(M); r, out, s = run(M); n = state(M); assert r == 0, out[-5:]; import numpy as np; from PIL import Image; A, C = shot(), shot(M); common = [k for k in A if k in C]; e = [np.abs(np.asarray(Image.open(A[k]), 'f4') - np.asarray(Image.open(C[k]), 'f4')) for k in common[::7]]
        log(f'folders copied together, {s:.0f} s more: made', count(set(n) - set(b)), f'; {len(common)} frames, against the single machine: mean difference {np.mean([v.mean() for v in e]):.3f}, largest {max(v.max() for v in e):.0f} of 255'); assert max(v.max() for v in e) < 60 and max(v.mean() for v in e) < .1, 'the same frame comes out differently on another machine or in another turn'; done('parts')
    if only in ('all', 'thin') and 'thin' not in note and left() > 0:
        files = lambda k: len([f for f in os.listdir(f'{W}/{k}') if f.endswith('.exr')]); r, out, s = run(W, '--thin'); b = state(); assert r == 0 and not files('keys') and not files('layers') and not files('chairs'), out[-5:]; r, out, s = run(); assert r == 0 and {k: v for k, v in state().items()} == b, out[-5:]
        p = sorted(f'{W}/frames/{f}' for f in os.listdir(W + '/frames') if f.endswith('.png')); [os.remove(p[i]) for i in (20, 70)]; r, out, s = run(W, '--thin'); n = state(); assert r == 0 and set(n) == set(b), out[-5:]; log(f'--thin threw away all key and sleigh pictures and the film stayed finished; two lost frames, {s:.0f} s: made again', count([k for k in n if n[k] != b[k]])); done('thin')
    if only in ('all', 'copied') and 'copied' not in note and left() > 0:      # a work folder that comes from another place and another processor
        r, out, s = run(); d2 = [f'{W}/state/{f}' for f in os.listdir(W + '/state') if f.startswith('src-')]; assert r == 0 and len(d2) == 1, out[-5:]; b = state(); q = d2[0]; open(q + '/build/warp.so', 'w').write('not for this processor'); open(q + '/ready', 'w').write('elsewhere')
        for f in os.listdir(q + '/build'):
            if os.path.islink(f'{q}/build/{f}'): os.remove(f'{q}/build/{f}'); os.symlink('/elsewhere/build/' + f, f'{q}/build/{f}')
        p = sorted(f'{W}/frames/{f}' for f in os.listdir(W + '/frames') if f.endswith('.png')); os.remove(p[30]); r, out, s = run(); assert r == 0 and set(state()) == set(b), out[-5:]; log(f'work folder of another machine, with its helpers and links, {s:.0f} s: goes on'); done('copied')
    if only == 'all' or len([k for k in ('kills', 'again', 'module', 'damage', 'parts', 'thin', 'copied') if k in note]) == 7: log('all passed')
if __name__ == '__main__': main()
