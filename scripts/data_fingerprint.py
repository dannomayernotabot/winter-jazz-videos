"""Prints a short fingerprint of each downloaded data set, so that two machines can prove that they will render the same town."""
import hashlib, json, os, numpy as np
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build')
def h(b): return hashlib.sha256(b).hexdigest()[:12]
for n in ('buildings', 'land', 'places', 'roads'): print(n, h(json.dumps(json.load(open(f'{B}/steamboat/{n}.json')), sort_keys=True).encode()))
for n in ('dem_near', 'dem_far', 's2'): z = np.load(f'{B}/steamboat/{n}.npz'); print(n, h(b''.join(z[k].tobytes() for k in sorted(z.files))))
print('frontages', h(open(f'{B}/steamboat/frontages.txt', 'rb').read()))
F = sorted(os.path.relpath(os.path.join(d, f), f'{B}/assets') for d, _, fs in os.walk(f'{B}/assets') for f in fs if not f.endswith('.part') and '/sounds' not in d); print('assets', len(F), h(''.join(f'{f}:{os.path.getsize(os.path.join(B, "assets", f))}\n' for f in F).encode()))
print('fonts', h(b''.join(open(f'{B}/assets/{f}', 'rb').read() for f in F if f.startswith('fonts/'))))
