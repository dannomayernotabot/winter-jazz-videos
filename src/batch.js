// Geometry accumulator: everything static ends up in a couple of these so the
// lighting can be baked per vertex and drawn in a handful of calls.
import * as THREE from 'three';
export const K = { PLAIN: 0, GROUND: 1, BRICK: 2, CLAP: 3, BOARD: 4, WINDOW: 6, SIGN: 7, SNOW: 8 };
const v = (x, y, z) => new THREE.Vector3(x, y, z);
const col = c => (c instanceof THREE.Color ? c : new THREE.Color(c));

export class Batch {
  constructor() { this.p = []; this.n = []; this.uv = []; this.c = []; this.k = []; this.a = []; this.i = []; this.m = new THREE.Matrix4(); this.stack = []; }
  push(m) { this.stack.push(this.m.clone()); this.m.multiply(m); return this; }
  pop() { this.m = this.stack.pop(); return this; }
  at(x, y, z, ry = 0, s = 1) {
    return this.push(new THREE.Matrix4().compose(v(x, y, z), new THREE.Quaternion().setFromAxisAngle(v(0, 1, 0), ry), v(s, s, s)));
  }
  get count() { return this.p.length / 3; }
  vert(p, n, u, w, c, k, a) {
    this.p.push(p.x, p.y, p.z); this.n.push(n.x, n.y, n.z); this.uv.push(u, w); this.c.push(c.r, c.g, c.b); this.k.push(k, 0);
    this.a.push(a[0], a[1], a[2], a[3]); return this.count - 1;
  }
  // a,b,c,d counter-clockwise seen from the front; em = emission
  quad(a, b, c, d, o = {}) {
    const { color = '#fff', kind = 0, em = 0, tess = 1.3, aux = [0, 0, 0, 0], unit = false } = o; const C = col(color);
    const [A, B, D, E] = [a, b, c, d].map(q => q.clone().applyMatrix4(this.m));
    const lu = A.distanceTo(B), lv = A.distanceTo(E), nu = Math.max(1, Math.ceil(lu / tess)), nv = Math.max(1, Math.ceil(lv / tess));
    const n = B.clone().sub(A).cross(E.clone().sub(A)).normalize(), base = this.count, q = v(), r = v();
    for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) {
      const s = i / nu, t = j / nv; q.lerpVectors(A, B, s); r.lerpVectors(E, D, s); q.lerp(r, t);
      const id = this.vert(q, n, unit ? s : a.x + (b.x - a.x) * s + (a.z + (b.z - a.z) * s), unit ? t : a.y + (d.y - a.y) * t, C, kind, aux); this.k[id * 2 + 1] = em;
    }
    for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const o0 = base + j * (nu + 1) + i; this.i.push(o0, o0 + 1, o0 + nu + 2, o0, o0 + nu + 2, o0 + nu + 1); }
    return this;
  }
  // box centred on x,z with its base at y
  box(x, y, z, w, h, d, o = {}) {
    const X0 = x - w / 2, X1 = x + w / 2, Y0 = y, Y1 = y + h, Z0 = z - d / 2, Z1 = z + d / 2, sk = o.skip || '';
    if (!sk.includes('f')) this.quad(v(X0, Y0, Z1), v(X1, Y0, Z1), v(X1, Y1, Z1), v(X0, Y1, Z1), o);
    if (!sk.includes('b')) this.quad(v(X1, Y0, Z0), v(X0, Y0, Z0), v(X0, Y1, Z0), v(X1, Y1, Z0), o);
    if (!sk.includes('r')) this.quad(v(X1, Y0, Z1), v(X1, Y0, Z0), v(X1, Y1, Z0), v(X1, Y1, Z1), o);
    if (!sk.includes('l')) this.quad(v(X0, Y0, Z0), v(X0, Y0, Z1), v(X0, Y1, Z1), v(X0, Y1, Z0), o);
    if (!sk.includes('t')) this.quad(v(X0, Y1, Z1), v(X1, Y1, Z1), v(X1, Y1, Z0), v(X0, Y1, Z0), { ...o, ...(o.top || {}) });
    if (!sk.includes('u')) this.quad(v(X0, Y0, Z0), v(X1, Y0, Z0), v(X1, Y0, Z1), v(X0, Y0, Z1), o);
    return this;
  }
  // puffy slab of snow sitting on something
  snow(x, y, z, w, h, d) {
    const nx = Math.max(3, Math.ceil(w / 0.7)), nz = Math.max(3, Math.ceil(d / 0.7));
    const g = new THREE.BoxGeometry(w, h, d, nx, 2, nz), P = g.attributes.position;
    for (let i = 0; i < P.count; i++) {
      let X = P.getX(i), Y = P.getY(i), Z = P.getZ(i); const ex = Math.max(0, 1 - (w / 2 - Math.abs(X)) / 0.22), ez = Math.max(0, 1 - (d / 2 - Math.abs(Z)) / 0.22), e = Math.max(ex, ez);
      if (Y > 0) { Y -= h * 0.55 * e * e; Y += h * 0.22 * Math.sin(X * 2.1 + x * 3 + z) * Math.cos(Z * 1.7 + z * 2) * (1 - e); }
      else if (Y > -h * 0.4) { X *= 1 + 0.05 / Math.max(w, 1); Z *= 1 + 0.05 / Math.max(d, 1); }
      P.setXYZ(i, X, Y, Z);
    }
    g.computeVertexNormals(); return this.geom(g, new THREE.Matrix4().makeTranslation(x, y + h / 2, z), { color: '#f4f7ff', kind: K.SNOW });
  }
  geom(g, mat, o = {}) {
    const { color = '#fff', kind = 0, em = 0, aux = [0, 0, 0, 0], tint } = o; const C = col(color), M = this.m.clone(); if (mat) M.multiply(mat);
    const N = new THREE.Matrix3().getNormalMatrix(M), P = g.attributes.position, Q = g.attributes.normal, U = g.attributes.uv, base = this.count, p = v(), n = v();
    for (let i = 0; i < P.count; i++) {
      p.fromBufferAttribute(P, i); const c2 = tint ? tint(p, n.fromBufferAttribute(Q, i)) : C; p.applyMatrix4(M); n.fromBufferAttribute(Q, i).applyMatrix3(N).normalize();
      const id = this.vert(p, n, U ? U.getX(i) : 0, U ? U.getY(i) : 0, c2, kind, aux); this.k[id * 2 + 1] = em;
    }
    const flip = M.determinant() < 0; const idx = g.index ? g.index.array : [...Array(P.count).keys()];
    for (let i = 0; i < idx.length; i += 3) flip ? this.i.push(base + idx[i], base + idx[i + 2], base + idx[i + 1]) : this.i.push(base + idx[i], base + idx[i + 1], base + idx[i + 2]);
    return this;
  }
  // cylinder between two points
  tube(a, b, r0, r1 = r0, o = {}, seg = 8) {
    const d = b.clone().sub(a), L = d.length(), g = new THREE.CylinderGeometry(r1, r0, L, seg, o.hs || 1);
    const m = new THREE.Matrix4().compose(a.clone().lerp(b, 0.5), new THREE.Quaternion().setFromUnitVectors(v(0, 1, 0), d.normalize()), v(1, 1, 1));
    return this.geom(g, m, o);
  }
  ball(x, y, z, r, o = {}, sx = 1, sy = 1, sz = 1, seg = 12) {
    return this.geom(new THREE.SphereGeometry(r, seg, Math.ceil(seg * 0.7)), new THREE.Matrix4().compose(v(x, y, z), new THREE.Quaternion(), v(sx, sy, sz)), o);
  }
  build() {
    const g = new THREE.BufferGeometry(), f = (a, n) => new THREE.BufferAttribute(new Float32Array(a), n);
    g.setAttribute('position', f(this.p, 3)); g.setAttribute('normal', f(this.n, 3)); g.setAttribute('uv', f(this.uv, 2)); g.setAttribute('albedo', f(this.c, 3)); g.setAttribute('kind', f(this.k, 2)); g.setAttribute('aux', f(this.a, 4));
    g.setIndex(new THREE.BufferAttribute(new Uint32Array(this.i), 1)); return g;
  }
}
export { v };
