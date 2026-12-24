// Dumps the generated village to flat binaries that Blender can load.
import { buildWorld, LEN, pathPoint, WATER } from '../src/world.js';
import fs from 'fs';
const out = process.argv[2]; fs.mkdirSync(out, { recursive: true });
const w = buildWorld(), meta = { LEN, WATER, pool: w.pool, batches: {} };
for (const n of ['B', 'F', 'G']) { const b = w[n]; const f = (k, a, T) => fs.writeFileSync(`${out}/${n}.${k}`, Buffer.from(new T(a).buffer)); f('pos', b.p, Float32Array); f('nor', b.n, Float32Array); f('uv', b.uv, Float32Array); f('col', b.c, Float32Array); f('kind', b.k, Float32Array); f('aux', b.a, Float32Array); f('idx', b.i, Uint32Array); meta.batches[n] = { verts: b.count, tris: b.i.length / 3 }; }
const V = p => [p.x, p.y, p.z], C = c => [c.r, c.g, c.b];
meta.lights = w.lights.map(l => ({ p: V(l.p), c: C(l.c), i: l.i, r: l.r, n: l.n ? V(l.n) : null })); meta.bulbs = w.bulbs.map(b => ({ p: V(b.p), c: C(b.c), size: b.size, ph: b.ph })); meta.smokes = w.smokes.map(s => ({ p: V(s.p), size: s.size, kind: s.kind }));
meta.path = []; for (let i = 0; i < 2000; i++) { const q = pathPoint(LEN * i / 2000); meta.path.push([...V(q.p), ...V(q.t)]); }
fs.writeFileSync(`${out}/meta.json`, JSON.stringify(meta)); console.log(LEN, meta.batches, w.lights.length, w.bulbs.length, w.smokes.length);
