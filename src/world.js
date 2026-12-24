// The village: route, terrain, buildings, props and the list of lights to bake.
import * as THREE from 'three';
import { Batch, K, v } from './batch.js';
import { rng } from './textures.js';
const PI = Math.PI, ss = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const mix = (a, b, t) => a + (b - a) * t;

// ---------- route: a closed loop, main street (+x) -> bridge -> riverside (-x) -> bridge ----------
const pts = [[-100, 0], [-50, 1.2], [0, -1.2], [50, 1.2], [96, 0], [122, 9], [134, 32], [135, 59], [126, 81], [100, 88], [50, 86], [0, 88], [-50, 86], [-98, 88], [-126, 81], [-135, 59], [-134, 32], [-122, 9]];
export const curve = new THREE.CatmullRomCurve3(pts.map(p => v(p[0], 0, p[1])), true, 'centripetal'); curve.arcLengthDivisions = 4000;
export const LEN = curve.getLength();
export const WATER = -1.7;
export const riverZ = x => 58 + 2.2 * Math.sin(x * 0.027) * ss(135, 90, Math.abs(x));
const RW = 9;
const NS = 1600, S = []; for (let i = 0; i < NS; i++) { const u = i / NS, p = curve.getPointAt(u), t = curve.getTangentAt(u); S.push({ x: p.x, z: p.z, tx: t.x, tz: t.z, s: u * LEN }); }
const grid = new Map(), GC = 12; S.forEach((p, i) => { const k = Math.floor(p.x / GC) + ',' + Math.floor(p.z / GC); if (!grid.has(k)) grid.set(k, []); grid.get(k).push(i); });
export function near(x, z) {
  let best = 1e9, b = -1; const cx = Math.floor(x / GC), cz = Math.floor(z / GC);
  for (let r = 0; r < 3 && b < 0; r++) for (let i = -r - 1; i <= r + 1; i++) for (let j = -r - 1; j <= r + 1; j++) for (const q of grid.get((cx + i) + ',' + (cz + j)) || []) { const d = (S[q].x - x) ** 2 + (S[q].z - z) ** 2; if (d < best) { best = d; b = q; } }
  if (b < 0) return { d: 99, s: 0, on: 0 };
  const p = S[b]; return { d: (x - p.x) * -p.tz + (z - p.z) * p.tx, s: p.s, x: p.x, z: p.z, dist: Math.sqrt(best) };
}
const bridgeAt = (x, z) => (Math.abs(x) > 105 ? 1.5 * ss(23, 5, Math.abs(z - 58)) : 0);
const isMain = (x, z) => z < 20 && Math.abs(x) < 108;
const halfW = (x, z) => mix(2.9, 4.6, ss(112, 98, Math.abs(x)) * (z < 25 ? 1 : 0));
const N1 = (x, z) => Math.sin(x * 0.11 + 1.3 * Math.sin(z * 0.07)) * Math.cos(z * 0.13 + Math.sin(x * 0.05)) * 0.5 + Math.sin(x * 0.31 + z * 0.23) * 0.2;
export const roadY = (x, z) => bridgeAt(x, z);
export function ground(x, z, n = near(x, z)) {
  const ad = Math.abs(n.d), hw = halfW(x, z), rd = Math.abs(z - riverZ(x)); let y = 0.32 + 0.22 * N1(x, z), side = 0;
  const outer = Math.max(0, Math.max(-z - 34, z - 116, (Math.abs(x) - 158) * 0.9)); y += 0.0035 * outer ** 1.75 * (1 + 0.35 * N1(x * 0.3, z * 0.3)); y = Math.min(y, 60);
  if (isMain(x, z) && ad < 11.5) { y = 0.16; side = ss(5.4, 5.9, ad) * ss(11.6, 10.8, ad); }
  if (z > 70 && n.d < 0 && ad < 9 && Math.abs(x) < 108) { y = mix(0.1, y, ss(8, 9, ad)); side = ss(4, 5, ad) * 0.6 * ss(9, 8, ad); }
  y += (0.34 + 0.2 * Math.sin(n.s * 1.9) * Math.sin(n.s * 0.7 + 1)) * Math.exp(-(((ad - hw - 0.55) / 0.42) ** 2));
  y = mix(roadY(x, z) + 0.02 * Math.sin(n.s * 0.9 + n.d * 2), y + bridgeAt(x, z) * ss(9, 4, ad), ss(hw - 0.35, hw + 0.45, ad));
  if (rd < RW + 6) { const bank = ss(RW - 1.5, RW + 6, rd + 0.8 * N1(x * 3, 0)); y = mix(WATER + 0.12, y, bank); if (rd < RW - 1.2 + 1.3 * N1(x * 2.2, z)) y = WATER - 0.8; }
  return { y, side, hw };
}
export function pathPoint(s) { const u = (((s / LEN) % 1) + 1) % 1, p = curve.getPointAt(u), t = curve.getTangentAt(u); return { p: v(p.x, roadY(p.x, p.z), p.z), t: v(t.x, 0, t.z), r: v(-t.z, 0, t.x) }; }

// ---------- builders ----------
export function buildWorld() {
  const B = new Batch(), F = new Batch(); // B casts baked shadows, F does not
  const lights = [], bulbs = [], glows = [], smokes = [], R = rng(20241224);
  const pick = a => a[(R() * a.length) | 0];
  const wp = (b, x, y, z) => v(x, y, z).applyMatrix4(b.m);
  const addLight = (b, x, y, z, c, i, r = 16, n = null) => lights.push({ p: wp(b, x, y, z), c: new THREE.Color(c), i, r, n: n && n.clone().transformDirection(b.m) });
  const WARM = '#ffb060', XM = ['#ffcf80', '#ff4a35', '#46d07a', '#4aa8ff', '#ffb02e'];
  const bulb = (p, c, size = 0.05, amp = 1) => bulbs.push({ p, c: new THREE.Color(c), size, amp, ph: R() });
  function string(a, b, sag, n, colors, size = 0.05) { for (let i = 0; i <= n; i++) { const t = i / n; bulb(v().lerpVectors(a, b, t).add(v(0, -sag * 4 * t * (1 - t), 0)), colors[i % colors.length], size); } }
  const wire = (a, b, sag, n = 10) => { for (let i = 0; i < n; i++) { const f = t => v().lerpVectors(a, b, t).add(v(0, -sag * 4 * t * (1 - t), 0)); F.tube(f(i / n), f((i + 1) / n), 0.012, 0.012, { color: '#111511' }, 3); } };
  const win = (b, x, y, z, w, h, cell, em, shop = 0) => { b.quad(v(x - w / 2, y, z), v(x + w / 2, y, z), v(x + w / 2, y + h, z), v(x - w / 2, y + h, z), { unit: true, kind: K.WINDOW, color: b.trim || '#e9e2d2', em, aux: [cell, w, h, shop], tess: 2 }); };
  const sign = (b, x, y, z, w, id, em = 0.35) => { const h = w / 4; b.quad(v(x - w / 2, y, z), v(x + w / 2, y, z), v(x + w / 2, y + h, z), v(x - w / 2, y + h, z), { unit: true, kind: K.SIGN, em, aux: [id, 0, 0, 0] }); };
  const homeWin = () => (R() < 0.72 ? [pick([6, 7, 7, 8, 9, 10, 8]), 0.75 + R() * 0.75] : [11, 0.5]);
  const wreath = (b, x, y, z, r = 0.26) => { const g = new THREE.TorusGeometry(r, r * 0.3, 6, 14); b.geom(g, new THREE.Matrix4().makeTranslation(x, y, z), { color: '#1d4427' }); b.ball(x, y - r, z + r * 0.3, r * 0.3, { color: '#c3221e' }, 1.5, 1, 0.6, 6); for (let i = 0; i < 7; i++) bulb(wp(b, x + Math.cos(i * 0.9) * r, y + Math.sin(i * 0.9) * r, z + r * 0.32), '#ffd890', 0.028); };

  function shop(o) {
    const { w, h, d = 13, wall, kind, trim, sgn, cell, roof = 'flat', aw } = o; F.trim = B.trim = trim; const W = { color: wall, kind };
    B.box(0, 0, -d / 2, w, h, d, { ...W, skip: 'ut' });
    // shopfront: painted surround, big windows, recessed door
    const fh = 3.15; B.box(0, 0, 0.09, w - 0.3, 0.55, 0.18, { color: trim2(trim) }); B.box(0, fh, 0.16, w - 0.1, 0.75, 0.32, { color: trim2(trim) });
    [-w / 2 + 0.22, w / 2 - 0.22, -0.85, 0.85].forEach(x => B.box(x, 0, 0.12, 0.26, fh, 0.24, { color: trim2(trim) }));
    const ww = w / 2 - 1.45; for (const s of [-1, 1]) { win(F, s * (0.98 + ww / 2 + 0.05), 0.58, 0.1, ww, fh - 0.62, cell, 1.5, 1); addLight(F, s * (1 + ww / 2), 1.7, 1.0, WARM, 2.1, 9, v(0, -0.25, 1)); }
    F.quad(v(-0.72, 0, 0.05), v(0.72, 0, 0.05), v(0.72, 2.7, 0.05), v(-0.72, 2.7, 0.05), { color: pick(['#5d1f1a', '#173a2c', '#1d2f45', '#4a2a14']), tess: 1 }); win(F, 0, 1.0, 0.07, 0.95, 1.45, cell, 1.2); wreath(F, 0, 1.95, 0.14, 0.24);
    sign(F, 0, fh + 0.02 - 0.09, 0.34, Math.min(w - 0.8, 3.7), sgn, 0.42);
    for (const s of [-1, 1]) addLight(F, s * 1.2, fh + 1.0, 0.9, WARM, 0.55, 5);
    if (aw) { const n = 10; for (let i = 0; i < n; i++) for (const s of [-1, 1]) { const x0 = s * (0.98 + ww * 0.5) - ww / 2 + ww * i / n, x1 = x0 + ww / n; B.quad(v(x0, 2.45, 1.35), v(x1, 2.45, 1.35), v(x1, 3.15, 0.2), v(x0, 3.15, 0.2), { color: i % 2 ? '#efe6d6' : aw }); B.quad(v(x0, 2.22, 1.35), v(x1, 2.22, 1.35), v(x1, 2.45, 1.35), v(x0, 2.45, 1.35), { color: i % 2 ? '#efe6d6' : aw }); } }
    // upstairs
    const floors = Math.max(1, Math.round((h - 4.2) / 3)), nx = Math.max(2, Math.round(w / 2.4));
    for (let f = 0; f < floors; f++) for (let i = 0; i < nx; i++) { const x = (i + 0.5 - nx / 2) * (w - 0.8) / nx, y = 4.75 + f * 3; if (y + 1.7 > h - 0.4) continue; const [c, e] = homeWin(); win(F, x, y, 0.05, 1.05, 1.65, c, e); B.box(x, y - 0.14, 0.12, 1.35, 0.14, 0.26, { color: trim }); B.snow(x, y, 0.13, 1.3, 0.1, 0.26); B.box(x, y + 1.65, 0.08, 1.35, 0.2, 0.18, { color: trim }); }
    // top
    if (roof === 'flat') { B.box(0, h, -0.05, w + 0.15, 0.5, 0.75, { color: trim }); B.box(0, h - 0.35, 0.12, w, 0.35, 0.35, { color: trim2(trim) }); B.snow(0, h + 0.5, -0.05, w + 0.2, 0.26, 0.85); for (let i = 0; i < w / 0.9; i++) B.box(-w / 2 + 0.45 + i * 0.9, h - 0.6, 0.2, 0.16, 0.26, 0.24, { color: trim }); B.quad(v(-w / 2, h - 0.1, -0.4), v(w / 2, h - 0.1, -0.4), v(w / 2, h - 0.1, -d), v(-w / 2, h - 0.1, -d), { color: '#f1f5ff', kind: K.SNOW }); }
    else { const top = h + 1.7; B.box(0, h, -0.12, w * 0.62, 1.55, 0.24, W); B.box(0, h + 1.5, -0.08, w * 0.68, 0.2, 0.45, { color: trim }); for (const s of [-1, 1]) { B.box(s * w * 0.405, h, -0.12, w * 0.19, 0.2, 0.4, { color: trim }); B.snow(s * w * 0.41, h + 0.2, -0.1, w * 0.2, 0.2, 0.45); } B.snow(0, top, -0.08, w * 0.7, 0.24, 0.5); gable(w, h - 0.3, 2.0, d, 0.25, -0.3); }
    const yb = roof === 'flat' ? h + 0.42 : h + 0.1; string(wp(F, -w / 2, yb, 0.42), wp(F, w / 2, yb, 0.42), 0, (w / 0.36) | 0, R() < 0.55 ? ['#ffd08a'] : XM, 0.042);
    if (R() < 0.6) string(wp(F, -w / 2 + 0.2, 3.98, 0.42), wp(F, w / 2 - 0.2, 3.98, 0.42), 0.05, (w / 0.3) | 0, ['#ffd9a0'], 0.032);
    if (R() < 0.75) chimney(pick([-1, 1]) * w * 0.3, h - 0.3, -d * 0.45, 1.9);
  }
  const trim2 = t => new THREE.Color(t).multiplyScalar(0.55);
  function gable(w, y, rise, d, over = 0.45, z0 = 0) { // snow-laden pitched roof, ridge running back from the facade
    const T = 0.32, W = w / 2 + over, za = z0 + over, zb = z0 - d - over, k = rise / (w / 2), ye = y - k * over;
    for (const s of [-1, 1]) {
      const e = v(s * W, ye, za), r = v(0, y + rise, za), e2 = v(s * W, ye, zb), r2 = v(0, y + rise, zb), up = v(0, T, 0), q = (a, b, c, d2, o) => (s > 0 ? B.quad(a, b, c, d2, o) : B.quad(b, a, d2, c, o)); const sn = { color: '#f3f7ff', kind: K.SNOW }, wd = { color: '#4a2f1d' };
      q(e.clone().add(up), e2.clone().add(up), r2.clone().add(up), r.clone().add(up), sn); q(e.clone().setY(ye - 0.05), e2.clone().setY(ye - 0.05), e2.clone().add(up), e.clone().add(up), sn);
      s > 0 ? B.quad(r, e, e.clone().add(up), r.clone().add(up), sn) : B.quad(e, r, r.clone().add(up), e.clone().add(up), sn);
      const dn = v(0, -0.2, 0); s > 0 ? B.quad(r.clone().add(dn), e.clone().add(dn), e, r, wd) : B.quad(e.clone().add(dn), r.clone().add(dn), r, e, wd);
      q(e2.clone().add(dn), e.clone().add(dn), r.clone().add(dn), r2.clone().add(dn), wd);
    }
  }
  function gableWall(w, y, rise, z, o) { const n = 6; for (let i = 0; i < n; i++) { const a = i / n, b = (i + 1) / n; B.quad(v(-w / 2 * (1 - a), y + rise * a, z), v(w / 2 * (1 - a), y + rise * a, z), v(w / 2 * (1 - b), y + rise * b, z), v(-w / 2 * (1 - b), y + rise * b, z), { ...o }); } }
  function chimney(x, y, z, h = 2) { B.box(x, y, z, 0.75, h, 0.75, { color: '#6d3c2c', kind: K.BRICK }); B.snow(x, y + h, z, 0.95, 0.2, 0.95); smokes.push({ p: wp(B, x, y + h + 0.2, z), size: 1, kind: 0, seed: R() }); }

  function cabin(o) {
    const { w = 7.5, d = 8, h = 3, wall = '#6b4226', kind = K.CLAP, rise = 3 } = o; F.trim = B.trim = '#e8dcc4'; const W = { color: wall, kind };
    B.box(0, -0.6, -d / 2, w, h + 0.6, d, { ...W, skip: 'ut' }); gableWall(w, h, rise, 0, W); B.push(new THREE.Matrix4().makeRotationY(PI).setPosition(0, 0, -d)); gableWall(w, h, rise, 0, W); B.pop(); gable(w, h, rise, d, 0.6);
    for (const s of [-1, 1]) { const [c, e] = [pick([6, 7, 8, 9]), 1.25]; win(F, s * w * 0.29, 0.95, 0.06, 1.5, 1.35, c, e); B.box(s * w * 0.29, 0.8, 0.13, 1.8, 0.14, 0.3, { color: '#e8dcc4' }); B.snow(s * w * 0.29, 0.94, 0.14, 1.75, 0.1, 0.3); addLight(F, s * w * 0.29, 1.5, 0.9, WARM, 1.1, 8, v(0, -0.25, 1)); }
    win(F, 0, h + 0.35, 0.06, 1.15, 1.2, pick([7, 8, 10]), 1.1); F.quad(v(-0.5, 0, 0.05), v(0.5, 0, 0.05), v(0.5, 2.1, 0.05), v(-0.5, 2.1, 0.05), { color: pick(['#8f2a22', '#1f4a38', '#28405c']) }); wreath(F, 0, 1.5, 0.1, 0.24);
    B.box(0, 2.35, 0.75, 2.3, 0.12, 1.7, { color: '#4a2f1d' }); B.snow(0, 2.47, 0.75, 2.45, 0.3, 1.85); for (const s of [-1, 1]) B.box(s * 1.0, -0.4, 1.45, 0.14, 2.8, 0.14, { color: '#5b3a22' }); B.box(0, -0.5, 0.9, 2.4, 0.5, 1.8, { color: '#6a4a30' }); addLight(F, 0, 2.1, 0.9, WARM, 1.0, 8); bulb(wp(F, 0, 2.2, 0.8), '#ffcf88', 0.1);
    for (const s of [-1, 1]) string(wp(F, s * (w / 2 + 0.55), h - 0.5, 0.68), wp(F, 0, h + rise - 0.02, 0.68), 0, 26, pick([['#ffd08a'], XM, XM]), 0.05);
    chimney(w * 0.27, h + 0.6, -d * 0.55, rise * 0.95); for (const s of [-1, 1]) for (const z of [0.3, 0.7]) { B.push(new THREE.Matrix4().makeRotationY(s * PI / 2).setPosition(s * w / 2, 0, -d * z)); const [c, e] = homeWin(); win(F, 0, 0.95, 0.05, 1.2, 1.3, c, e); B.pop(); F.push(new THREE.Matrix4()).pop(); }
  }
  function dutch(o) {
    const { w, h, wall, style, sgn = -1, cell = 7 } = o, d = 10; const TR = '#efe8da'; F.trim = B.trim = TR; const W = { color: wall, kind: K.BRICK }, gh = style === 'step' ? 3.3 : 3.4;
    B.box(0, -0.4, -d / 2, w, h + 0.4, d, { ...W, skip: 'ut' });
    const prof = t => style === 'step' ? 1 - Math.floor(t * 5) / 5 * 0.84 : style === 'bell' ? (t < 0.8 ? 0.36 + 0.64 * Math.pow(1 - t / 0.8, 1.9) : 0.36 * (1 - ss(0.8, 1.02, t) * 0.75)) : t < 0.72 ? (t < 0.4 ? 0.44 + 0.56 * Math.sqrt(Math.max(0, 1 - (t / 0.4) ** 1.2)) : 0.44) : 0.5 * (1 - (t - 0.72) / 0.28 * 0.9);
    const n = style === 'step' ? 5 : 20; for (let i = 0; i < n; i++) { const wa = w * prof((i + 0.02) / n), wb = style === 'step' ? wa : w * prof((i + 1) / n), ya = h + gh * i / n, yb = h + gh * (i + 1) / n; B.quad(v(-wa / 2, ya, 0), v(wa / 2, ya, 0), v(wb / 2, yb, 0), v(-wb / 2, yb, 0), W); for (const s of [-1, 1]) { const a = v(s * wa / 2, ya, 0.05), b = v(s * wb / 2, yb, 0.05), c = b.clone().setZ(-0.4), e = a.clone().setZ(-0.4); s > 0 ? B.quad(a, e, c, b, { color: TR }) : B.quad(e, a, b, c, { color: TR }); }
      const wn = i < n - 1 ? w * prof((i + 1.02) / n) : 0; if (style === 'step') for (const s of [-1, 1]) { const sw = Math.max(0.3, (wa - wn) / 2); B.box(s * (wa / 2 - sw / 2 + 0.03), yb - 0.1, -0.17, sw + 0.1, 0.12, 0.5, { color: TR }); B.snow(s * (wa / 2 - sw / 2 + 0.03), yb + 0.02, -0.17, sw + 0.12, 0.16, 0.52); }
      else if (i % 2 === 0) for (const s of [-1, 1]) B.ball(s * wa / 2, ya + 0.1, -0.16, 0.2, { color: '#f4f7ff', kind: K.SNOW }, 0.8, 0.7, 1.3, 7); }
    if (style !== 'step') B.snow(0, h + gh, -0.16, w * 0.3, 0.22, 0.5);
    gable(w - 0.1, h - 0.2, gh - 0.5, d, 0.05, -0.4);
    const fl = Math.round((h - 3.4) / 2.75), nx = w > 5.6 ? 3 : 2; for (let f = 0; f < fl; f++) for (let i = 0; i < nx; i++) { const x = (i + 0.5 - nx / 2) * (w - 0.5) / nx, y = 3.95 + f * 2.75; const [c, e] = homeWin(); win(F, x, y, 0.05, 1.05, 1.9, c, e * 1.05); B.box(x, y - 0.12, 0.1, 1.25, 0.12, 0.22, { color: TR }); B.snow(x, y, 0.12, 1.2, 0.09, 0.22); B.box(x, y + 1.9, 0.07, 1.25, 0.18, 0.14, { color: TR }); }
    { const [c, e] = homeWin(); win(F, 0, h + 0.35, 0.05, 0.95, 1.35, c, e); } B.tube(v(0, h + gh * 0.72, -0.2), v(0, h + gh * 0.72, 0.95), 0.07, 0.07, { color: '#2c2019' }, 6);
    const dx = -w / 2 + 1.05; B.box(dx, -0.4, 0.55, 1.6, 0.62, 1.1, { color: '#77736f' }); B.snow(dx - 0.72, 0.2, 0.55, 0.2, 0.12, 1.0); F.quad(v(dx - 0.5, 0.22, 0.05), v(dx + 0.5, 0.22, 0.05), v(dx + 0.5, 2.5, 0.05), v(dx - 0.5, 2.5, 0.05), { color: pick(['#15402e', '#16304c', '#5b1c1b', '#20242b']) }); win(F, dx, 2.55, 0.05, 1, 0.5, 7, 1.3); wreath(F, dx, 1.65, 0.1, 0.24); bulb(wp(F, dx, 2.95, 0.35), '#ffd08a', 0.09); addLight(F, dx, 2.8, 0.8, WARM, 0.9, 8);
    const ww = w - 2.4, wx = w / 2 - ww / 2 - 0.3; win(F, wx, 0.65, 0.06, ww, 2.2, cell, 1.45, 1); B.box(wx, 0.5, 0.1, ww + 0.2, 0.14, 0.25, { color: TR }); addLight(F, wx, 1.6, 1.0, WARM, 2.2, 9, v(0, -0.25, 1)); B.box(0, 3.12, 0.1, w - 0.1, 0.16, 0.22, { color: TR }); if (sgn >= 0) sign(F, wx, 3.0, 0.25, Math.min(ww + 0.3, 3), sgn, 0.42);
    string(wp(F, -w / 2, 3.4, 0.3), wp(F, w / 2, 3.4, 0.3), 0.04, (w / 0.3) | 0, ['#ffd59a'], 0.034); if (R() < 0.7) chimney(w * 0.22, h + 0.4, -d * 0.6, 2.7);
  }
  // ---------- pines ----------
  function pine(x, z, h, y = ground(x, z).y, lit = 0) {
    const n = Math.max(4, Math.round(h / 0.95)), r0 = h * 0.27, b = lit ? B : B; b.at(x, y - 0.1, z, R() * 6); if (h > 3) b.tube(v(0, 0, 0), v(0, h * 0.25, 0), 0.05 * h * 0.5, 0.04 * h * 0.5, { color: '#3b2818' }, 6);
    for (let i = 0; i < n; i++) {
      const t = i / n, r = r0 * Math.pow(1 - t, 0.85) + 0.12, y0 = h * (0.12 + 0.86 * t), hh = h / n * 1.75, seg = 13, g = new THREE.BufferGeometry(), P = [], C = [], I = [];
      const gr = new THREE.Color('#1b3d2b').multiplyScalar(0.8 + R() * 0.4), sn = new THREE.Color('#eef3ff');
      for (let j = 0; j <= seg; j++) { const a = j / seg * PI * 2, k = (j % seg) % 2 ? 0.72 : 1.06, rr = r * k * (0.9 + 0.2 * Math.sin(j * 5.1 + i)); P.push(0, hh, 0, Math.cos(a) * rr * 0.52, hh * 0.36, Math.sin(a) * rr * 0.52, Math.cos(a) * rr, -0.13 * r - (k > 1 ? 0.1 * r : 0), Math.sin(a) * rr, Math.cos(a) * rr * 0.4, -0.02, Math.sin(a) * rr * 0.4); }
      for (let j = 0; j < seg; j++) { const a = j * 4, c = a + 4; I.push(a, c + 1, a + 1, a + 1, c + 1, a + 2, c + 1, c + 2, a + 2, a + 2, c + 2, a + 3, c + 2, c + 3, a + 3); }
      g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P), 3)); g.setIndex(I); g.computeVertexNormals(); let id = 0;
      b.geom(g, new THREE.Matrix4().makeTranslation(0, y0, 0), { tint: () => { const q = id++ % 4; return q === 0 ? sn : q === 1 ? sn.clone().lerp(gr, 0.12 + R() * 0.25) : q === 2 ? gr.clone().lerp(sn, R() * 0.4) : gr.clone().multiplyScalar(0.5); } });
    } b.pop();
    if (lit) { const N = lit; for (let i = 0; i < N; i++) { const t = Math.pow(i / N, 1.25), a = i * 2.399, r = r0 * Math.pow(1 - t, 0.85) * 1.0 + 0.1; bulb(v(x + Math.cos(a) * r, y + h * (0.1 + 0.88 * t), z + Math.sin(a) * r), h > 8 ? (i % 3 ? '#ffd48a' : XM[(i * 7) % 5]) : pick(XM), h > 8 ? 0.085 : 0.045); } }
  }
  // ---------- street furniture ----------
  function lamp(x, z, two, y = ground(x, z).y, ry = 0) {
    F.at(x, y, z, ry); const I = { color: '#15191c' }; F.tube(v(0, 0, 0), v(0, 0.5, 0), 0.13, 0.09, I); F.tube(v(0, 0.5, 0), v(0, 3.3, 0), 0.055, 0.045, I); const heads = two ? [-0.42, 0.42] : [0]; if (two) F.tube(v(-0.45, 3.2, 0), v(0.45, 3.2, 0), 0.03, 0.03, I, 5);
    for (const q of heads) { F.tube(v(q, 3.25, 0), v(q, 3.42, 0), 0.05, 0.09, I, 6); F.tube(v(q, 3.42, 0), v(q, 3.82, 0), 0.1, 0.15, { color: '#ffc884', em: 3.4 }, 6); F.tube(v(q, 3.82, 0), v(q, 4.0, 0), 0.2, 0.03, I, 6); F.ball(q, 3.94, 0, 0.17, { color: '#f4f7ff', kind: K.SNOW }, 1, 0.5, 1, 8); glows.push({ p: wp(F, q, 3.6, 0), r: 1.7, c: new THREE.Color('#ff9f48'), a: 0.3 }); }
    wreath(F, 0, 2.55, 0.1, 0.27); addLight(F, 0, 3.55, 0, '#ffa652', two ? 9.5 : 8, 21); F.pop();
  }
  function bench(x, z, ry) { B.at(x, ground(x, z).y, z, ry); for (let i = 0; i < 3; i++) B.box(0, 0.45, -0.18 + i * 0.17, 1.6, 0.05, 0.13, { color: '#5a3a20' }); for (let i = 0; i < 2; i++) B.box(0, 0.62 + i * 0.17, -0.3, 1.6, 0.12, 0.05, { color: '#5a3a20' }); for (const s of [-0.7, 0.7]) B.box(s, 0, -0.05, 0.06, 0.45, 0.45, { color: '#16191b' }); B.snow(0, 0.5, 0, 1.6, 0.14, 0.5); B.pop(); }
  function snowman(x, z, ry) { F.at(x, ground(x, z).y, z, ry); const w = { color: '#f6f8ff', kind: K.SNOW }, k = { color: '#15151a' }; F.ball(0, 0.38, 0, 0.45, w); F.ball(0, 0.95, 0, 0.32, w); F.ball(0, 1.37, 0, 0.22, w); F.tube(v(0, 1.37, 0.2), v(0, 1.35, 0.45), 0.035, 0.004, { color: '#e8762a' }, 6); for (const s of [-0.08, 0.08]) F.ball(s, 1.43, 0.195, 0.025, k, 1, 1, 1, 6); F.tube(v(0, 1.54, 0), v(0, 1.56, 0), 0.27, 0.27, k, 12); F.tube(v(0, 1.55, 0), v(0, 1.82, 0), 0.17, 0.18, k, 12); F.geom(new THREE.TorusGeometry(0.2, 0.06, 6, 14), new THREE.Matrix4().makeRotationX(PI / 2).setPosition(0, 1.18, 0), { color: '#c4302a' }); F.tube(v(0.25, 1.0, 0), v(0.8, 1.35, 0.1), 0.02, 0.012, { color: '#3b2818' }, 5); F.tube(v(-0.25, 1.0, 0), v(-0.8, 1.2, 0.1), 0.02, 0.012, { color: '#3b2818' }, 5); F.pop(); }
  function person(x, z, ry, o = {}) { const y = o.y ?? ground(x, z).y; F.at(x, y, z, ry, o.s || 0.95 + R() * 0.1); figure(F, { coat: o.coat || pick(['#7a2b26', '#27435e', '#3c5a43', '#a8752e', '#463a55', '#2b2d33', '#8a6b52']), hat: o.hat || pick(['#c9402f', '#e8e2d2', '#2f5a48', '#e0a83a', '#33506e']), scarf: pick(['#d9b04a', '#b5312b', '#e9e3d6', '#3d7a63']) }); F.pop(); }
  function truck(x, z, ry) { B.at(x, 0.02, z, ry); const r = { color: '#8f2a22' }, k = { color: '#121316' }; B.box(-1.4, 0.55, 0, 2.3, 0.55, 1.75, r); B.box(0.25, 0.55, 0, 1.3, 0.75, 1.7, r); B.box(0.2, 1.3, 0, 1.15, 0.62, 1.5, { color: '#26303c' }); B.box(0.2, 1.9, 0, 1.25, 0.1, 1.6, r); B.box(1.5, 0.55, 0, 1.35, 0.6, 1.25, r); for (const s of [-1, 1]) { B.ball(1.5, 0.72, s * 0.72, 0.46, r, 1.25, 0.75, 0.5); B.ball(-1.5, 0.72, s * 0.9, 0.46, r, 1.2, 0.75, 0.35); for (const q of [1.5, -1.5]) B.geom(new THREE.CylinderGeometry(0.38, 0.38, 0.22, 14), new THREE.Matrix4().makeRotationX(PI / 2).setPosition(q, 0.38, s * 0.78), k); F.ball(2.2, 0.95, s * 0.5, 0.13, { color: '#ffdca0', em: 0.4 }, 0.6); F.ball(-2.56, 0.8, s * 0.7, 0.07, { color: '#ff3020', em: 0.5 }, 0.6); } B.box(2.22, 0.55, 0, 0.12, 0.16, 1.7, { color: '#9aa2aa' }); B.snow(0.2, 2.0, 0, 1.3, 0.2, 1.65); B.snow(1.5, 1.15, 0, 1.3, 0.14, 1.2);
    B.push(new THREE.Matrix4().makeRotationZ(1.35).setPosition(-0.7, 1.2, 0)); for (let i = 0; i < 5; i++) B.geom(new THREE.ConeGeometry(0.62 - i * 0.1, 0.9, 9), new THREE.Matrix4().makeTranslation(0, 0.4 + i * 0.45, 0), { color: i % 2 ? '#1f4a30' : '#285a3a' }); B.pop(); B.pop(); }
  function stall(x, z, ry, c, id) { B.at(x, ground(x, z).y, z, ry); F.at(x, ground(x, z).y, z, ry); B.box(0, 0, -0.3, 2.8, 0.95, 1.1, { color: '#6b4426', kind: K.BOARD }); B.box(0, 0, -1.6, 2.8, 2.5, 0.1, { color: '#5c3a20', kind: K.BOARD }); for (const s of [-1.35, 1.35]) { B.box(s, 0, 0.3, 0.1, 2.5, 0.1, { color: '#4a2e18' }); } for (let i = 0; i < 10; i++) B.quad(v(-1.6 + i * 0.32, 2.35, 0.75), v(-1.28 + i * 0.32, 2.35, 0.75), v(-1.28 + i * 0.32, 3.05, -1.7), v(-1.6 + i * 0.32, 3.05, -1.7), { color: i % 2 ? '#f0e8da' : c }); B.snow(0, 2.85, -0.9, 3.1, 0.22, 1.4); for (let i = 0; i < 18; i++) F.ball(-1.25 + (i % 9) * 0.31, 1.02, -0.5 + ((i / 9) | 0) * 0.35, 0.1, { color: pick(['#c8402f', '#e8b54a', '#3f8a5e', '#e9dcc0', '#a65a2a']) }, 1, 1, 1, 7); sign(F, 0, 1.95, 0.34, 2.0, id, 0.5); addLight(F, 0, 2.1, -0.4, WARM, 3.2, 9); bulb(wp(F, 0, 2.15, -0.3), '#ffd8a0', 0.13); string(wp(F, -1.6, 2.33, 0.8), wp(F, 1.6, 2.33, 0.8), 0.06, 16, XM, 0.045); B.pop(); F.pop(); person(x + Math.sin(ry) * -0.95, z + Math.cos(ry) * -0.95, ry, {}); }

  // ---------- Main Street ----------
  const brick = ['#8c4a35', '#9a5a3f', '#7a3f33', '#a56a4a', '#80503c'], wood = ['#5d7468', '#8a3a2e', '#c2a56e', '#4d6478', '#7d5a3c', '#a9553a'], trims = ['#e9dfc8', '#d9cdb2', '#efe8da', '#c9b48c'];
  const shopKinds = [[0, 0], [1, 1], [2, 2], [3, 3], [4, 4], [5, 5], [6, 3], [7, 0], [8, 0], [9, 4], [10, 10], [11, 2]]; let si = 0;
  for (const side of [-1, 1]) {
    let x = -104 + (side > 0 ? 3 : 0); while (x < 100) {
      let w = 7 + R() * 4; if (side < 0 && x + w > 4 && x < 34) { x = 34; continue; } if (x + w > 105) break;
      const cx = x + w / 2, rot = side < 0 ? 0 : PI, z = side * 10.6, b = R() < 0.55, two = R() < 0.62; const [sg, ce] = shopKinds[(si++ * (side > 0 ? 1 : 1)) % 12];
      B.at(cx, 0.14, z, rot); F.at(cx, 0.14, z, rot); shop({ w: w - 0.1, h: two ? 7.6 + R() * 1.0 : b ? 5.6 : 6.9 + R() * 0.5, wall: b ? pick(brick) : pick(wood), kind: b ? K.BRICK : R() < 0.6 ? K.CLAP : K.BOARD, trim: pick(trims), sgn: sg, cell: ce, roof: b ? 'flat' : 'false', aw: R() < 0.4 ? pick(['#a5332b', '#2b5a44', '#2c4a6b']) : null }); B.pop(); F.pop();
      x += w + (R() < 0.12 ? 2.2 : 0);
    }
  }
  for (let x = -96; x <= 98; x += 18) { const n = near(x, 0), p = pathPoint(n.s); for (const s of [-1, 1]) lamp(p.p.x, p.p.z + s * 5.75, true, 0.16); }
  // overhead light garlands
  for (let x = -87; x <= 90; x += 18) { if (x > 2 && x < 32) { continue; } const a = v(x, 6.2, -10.4), b = v(x, 6.2, 10.4), m = v(x, 5.35, 0); wire(a, m, 0.35); wire(m, b, 0.35); string(a, m, 0.35, 26, ['#ffd796'], 0.05); string(m, b, 0.35, 26, ['#ffd796'], 0.05); for (let i = 0; i < 5; i++) for (let q = 0; q < 5; q++) bulb(v(x, 4.85 + Math.cos(i * PI * 0.4) * q * 0.11, Math.sin(i * PI * 0.4) * q * 0.11), '#ffe3a8', 0.045); addLight(F, x, 4.9, 0, '#ffc57a', 1.6, 11); }
  // town square: tree, bandstand, market
  pine(19, -23, 15, undefined, 620); F.geom(new THREE.IcosahedronGeometry(0.55, 0), new THREE.Matrix4().makeTranslation(19, 15.6, -23), { color: '#ffd070', em: 3 }); glows.push({ p: v(19, 15.6, -23), r: 3.4, c: new THREE.Color('#ffb850'), a: 0.4 });
  for (let i = 0; i < 10; i++) { const a = i / 10 * PI * 2, h = 1.4 + (i % 4) * 2.6; addLight(F, 19 + Math.cos(a) * 4.8, h, -23 + Math.sin(a) * 4.8, i % 3 ? '#ffbe70' : '#ff8a50', 2.4, 13); }
  bandstand(9.5, -16.5); stall(28.6, -14.5, -0.35, '#a5332b', 7); stall(30.2, -20.5, -1.0, '#2b5a44', 12); stall(30, -27, -1.5, '#2c4a6b', 14);
  function bandstand(x, z) {
    const y = 0.2; B.at(x, y, z); F.at(x, y, z); const cyl = (r, h, yy, o) => B.geom(new THREE.CylinderGeometry(r, r, h, 8), new THREE.Matrix4().makeTranslation(0, yy, 0), o); cyl(3.1, 0.7, 0.35, { color: '#d8cdb8' }); cyl(3.2, 0.1, 0.72, { color: '#7a5434' });
    for (let i = 0; i < 8; i++) { const a = (i + 0.5) / 8 * PI * 2 - PI / 8 * 0, X = Math.cos(a) * 2.9, Z = Math.sin(a) * 2.9; B.tube(v(X, 0.75, Z), v(X, 3.5, Z), 0.08, 0.08, { color: '#efe8da' }, 6); const a2 = (i + 1.5) / 8 * PI * 2, X2 = Math.cos(a2) * 2.9, Z2 = Math.sin(a2) * 2.9; string(wp(F, X * 1.1, 3.5, Z * 1.1), wp(F, X2 * 1.1, 3.5, Z2 * 1.1), 0.15, 9, ['#ffd796'], 0.05); if (i !== 1 && i !== 0) { B.tube(v(X, 1.5, Z), v(X2, 1.5, Z2), 0.04, 0.04, { color: '#efe8da' }, 5); for (let q = 1; q < 5; q++) B.tube(v(mix(X, X2, q / 5), 0.75, mix(Z, Z2, q / 5)), v(mix(X, X2, q / 5), 1.5, mix(Z, Z2, q / 5)), 0.022, 0.022, { color: '#efe8da' }, 4); } }
    F.geom(new THREE.ConeGeometry(3.7, 1.7, 8, 3, true), new THREE.Matrix4().makeTranslation(0, 4.45, 0), { color: '#f3f7ff', kind: K.SNOW }); F.geom(new THREE.ConeGeometry(3.65, 1.6, 8, 1, false), new THREE.Matrix4().makeTranslation(0, 4.32, 0), { color: '#7a3a2a' }); addLight(F, 0, 3.2, 0.3, '#ffb868', 7, 14); glows.push({ p: wp(F, 0, 3.1, 0), r: 2.6, c: new THREE.Color('#ffa850'), a: 0.22 });
    // trio: bass, sax, keys
    F.at(-1.1, 0.77, 0.3, 0.2); figure(F, { coat: '#22242c', hat: '#22242c', scarf: '#b5312b' }); F.ball(0.42, 0.62, 0.3, 0.34, { color: '#7a3f1c' }, 0.85, 1.35, 0.4); F.ball(0.42, 1.05, 0.3, 0.25, { color: '#7a3f1c' }, 0.85, 1.1, 0.4); F.tube(v(0.42, 1.2, 0.34), v(0.36, 2.0, 0.26), 0.035, 0.03, { color: '#2b1a10' }, 6); F.tube(v(0.05, 1.4, 0.05), v(0.38, 1.65, 0.3), 0.06, 0.05, { color: '#22242c' }, 6); F.pop();
    F.at(0.45, 0.77, 1.0, -0.1); figure(F, { coat: '#6d2c28', hat: '#1b1c22', scarf: '#e0a83a' }); F.tube(v(0, 1.5, 0.16), v(0.02, 1.35, 0.42), 0.02, 0.03, { color: '#e2ae48' }, 6); F.tube(v(0.02, 1.35, 0.42), v(0.05, 0.85, 0.36), 0.035, 0.07, { color: '#e2ae48' }, 8); F.tube(v(0.05, 0.85, 0.36), v(0.09, 1.08, 0.6), 0.08, 0.14, { color: '#e2ae48' }, 8); F.pop();
    F.at(1.55, 0.77, -0.3, -0.5); figure(F, { coat: '#2c4a3a', hat: '#d9cdb2', scarf: '#33506e' }); F.box(0, 0.85, 0.5, 1.2, 0.12, 0.36, { color: '#15161a' }); F.box(0, 0.97, 0.45, 1.1, 0.02, 0.2, { color: '#f2ece0' }); for (const s of [-0.45, 0.45]) F.tube(v(s, 0, 0.5), v(-s, 0.85, 0.5), 0.02, 0.02, { color: '#222' }, 4); F.pop(); B.pop(); F.pop();
  }
  [[4, -12.6, 2.4], [6.5, -11.8, 3.0], [12.6, -11.4, 3.4], [13.4, -11.9, 3.7], [23, -14.5, 2.2], [25.7, -13.4, 1.9], [15.5, -15.5, 3.1], [27.2, -17.6, 1.3]].forEach(p => person(p[0], p[1], p[2])); snowman(21.5, -12.6, 0.2); bench(16.2, -11.6, 0);
  // folks along main street
  [[-88, -8.4, 3.3], [-87, -8.5, 2.8], [-71, 8.6, 0.3], [-52, -8.6, 1.4], [-51, -8.2, -1.5], [-35, 8.6, 0], [-34, 8.4, -0.3], [-15, 8.3, 1.2], [44, 8.5, 0.4], [58, -8.5, 3.0], [59.1, -8.6, 3.4], [80, 8.4, -1.2], [81, 8.7, 1.8], [92, -8.4, 2.9]].forEach(p => person(p[0], p[1], p[2]));
  for (const [x, z, r] of [[-62, -7.4, 0], [-28, 7.3, PI], [52, 7.4, PI], [70, -7.4, 0]]) bench(x, z, r); truck(-42, 3.55, 0); snowman(-10, 7.4, PI - 0.4); snowman(66, 7.2, PI);
  for (const [x, z] of [[-79, -7.5], [-79, 7.5], [-24, -7.5], [40, 7.5], [76, -7.5], [-6, -7.4], [94, 7.5], [-61, 7.6]]) { B.tube(v(x, 0.1, z), v(x, 0.65, z), 0.28, 0.36, { color: '#6b3f22' }, 10); pine(x, z, 2.3, 0.6, 46); addLight(F, x, 1.6, z * 0.86, '#ffb468', 0.7, 6); }
  // ---------- riverside: canal houses ----------
  { const styles = ['step', 'neck', 'bell', 'step', 'bell', 'neck'], walls = ['#7b3a2e', '#40342f', '#9a5b40', '#5e2f2a', '#a4694a', '#59443a', '#8b4636'], sg = [[12, 2], [13, 1], [-1, 7], [14, 2], [15, 4], [-1, 6], [16, 10], [17, 0], [-1, 8]]; let x = 101, i = 0;
    while (x > -98) { const w = 5 + R() * 1.7; const q = sg[i % 9]; const gap = i === 7 || i === 16 || i === 24; if (gap) { pine(x - 3, 101, 7 + R() * 2, undefined, 90); x -= 6; } B.at(x - w / 2, 0.1, 96.6, PI); F.at(x - w / 2, 0.1, 96.6, PI); dutch({ w: w - 0.04, h: [9, 9, 11.7, 9, 11.7][(R() * 5) | 0], wall: walls[i % 7], style: styles[(i * 5 + ((i / 6) | 0)) % 6], sgn: q[0], cell: q[1] }); B.pop(); F.pop(); x -= w; i++; } }
  let prev = null; for (let x = 104; x >= -104; x -= 16) { const n = near(x, 87), p = pathPoint(n.s), q = v(p.p.x, 0, p.p.z).addScaledVector(p.r, 3.75); lamp(q.x, q.z, false); const top = v(q.x, 3.5, q.z); if (prev) { wire(prev, top, 0.55); string(prev, top, 0.55, 34, ['#ffd796'], 0.05); } prev = top; }
  for (const x of [84, 83.2, 82.3, 60, 59.1, 36, 35.2, 34.4, 12, 11.1, -52, -53, -76, -76.8, -77.7]) { const n = near(x, 87), p = pathPoint(n.s), q = p.p.clone().addScaledVector(p.r, 4.35); F.at(q.x, ground(q.x, q.z).y - 0.02, q.z, PI / 2 + 0.25 * (R() - 0.5)); bike(F, { frame: pick(['#1c2024', '#23483c', '#7d2a24', '#28486a']), snow: true }); F.pop(); }
  for (const [x, r] of [[70, 1], [26, 1], [-8, 1], [-62, 1]]) { const p = pathPoint(near(x, 87).s), q = p.p.clone().addScaledVector(p.r, 4.4); bench(q.x, q.z, PI); }
  [[88, 91.9, 0.5], [87.2, 92, -0.6], [64, 93.4, 0.2], [42, 92.2, 1.4], [18, 93.4, 0.1], [17, 93.2, -0.2], [-20, 92.5, 1.2], [-44, 93.5, 0.2], [-70, 92.6, 1.5], [-71.1, 92.7, -1.5]].forEach(p => person(p[0], p[1], p[2])); snowman(30, 91.9, PI); snowman(-58, 92, PI + 0.4);
  // hot springs pool on the river bank
  const pool = { x: -26, z: 76.2, rx: 7.2, rz: 3.0, y: 0.05 }; for (let i = 0; i < 46; i++) { const a = i / 46 * PI * 2, r = 0.42 + R() * 0.3; B.ball(pool.x + Math.cos(a) * (pool.rx + 0.3), 0.08, pool.z + Math.sin(a) * (pool.rz + 0.3), r, { color: pick(['#6f6a68', '#857d78', '#5d5a5c']) }, 1.2, 0.75, 1, 7); if (R() < 0.8) B.ball(pool.x + Math.cos(a) * (pool.rx + 0.45), 0.34, pool.z + Math.sin(a) * (pool.rz + 0.45), r * 0.75, { color: '#f4f7ff', kind: K.SNOW }, 1.2, 0.5, 1, 7); }
  for (const [x, z, c] of [[-23, 75.4, '#d9a37a'], [-28, 76.8, '#b67a55'], [-29.2, 76.4, '#e2b28d']]) { F.ball(x, 0.28, z, 0.14, { color: c }); F.ball(x, 0.36, z, 0.15, { color: pick(['#c9402f', '#e8e2d2', '#2f5a48']) }, 1, 0.8, 1); F.ball(x, 0.02, z, 0.24, { color: c }, 1.2, 0.6, 0.8); }
  for (let i = 0; i < 5; i++) addLight(F, pool.x - 5 + i * 2.5, 0.8, pool.z, '#5fd8d0', 1.3, 8); for (let i = 0; i < 7; i++) smokes.push({ p: v(pool.x - 5.4 + i * 1.8, 0.2, pool.z + (R() - 0.5) * 3), size: 1.35, kind: 1, seed: R() });
  // ---------- cabins on the two bends ----------
  const put = (s, side, off, o) => { const p = pathPoint(s), q = p.p.clone().addScaledVector(p.r, side * off), dir = p.p.clone().sub(q), ry = Math.atan2(dir.x, dir.z), y = ground(q.x, q.z).y; B.at(q.x, y + 0.25, q.z, ry); F.at(q.x, y + 0.25, q.z, ry); cabin(o); B.pop(); F.pop(); return q; };
  const sAt = (x, z) => near(x, z).s, cab = ['#6b4226', '#7d2f26', '#4f5f52', '#7a5230', '#3f5468'];
  [[111, 3, -1], [128, 17, -1], [134, 34, -1], [117, 86, -1], [129, 76, -1], [-129, 76, -1], [-117, 86, -1], [-134, 34, -1], [-128, 17, -1], [-111, 3, -1]].forEach((c, i) => put(sAt(c[0], c[1]), c[2], 11.5 + (i % 3) * 1.4, { wall: cab[i % 5], kind: i % 2 ? K.BOARD : K.CLAP, rise: 3 + (i % 2) * 0.6, w: 7 + (i % 3) }));
  // red barn, a Steamboat nod, off the far bend
  { const q = put(sAt(-122, 9) + 1, 1, 17, { wall: '#8a2a22', kind: K.BOARD, w: 10, d: 13, h: 4.2, rise: 4.2 }); snowman(q.x + 1, q.z + 8, 2); }
  for (const [x, z] of [[113, 4], [129, 18], [134.4, 38], [129, 77], [116, 86], [-116, 86], [-129, 77], [-134.4, 38], [-129, 18], [-113, 4]]) { const p = pathPoint(sAt(x, z)), q = p.p.clone().addScaledVector(p.r, 3.9); lamp(q.x, q.z, false); }
  // ---------- bridges ----------
  for (const sg of [1, -1]) {
    const s0 = sAt(sg * 135, 58), A = []; for (let i = -14; i <= 14; i++) A.push(pathPoint(s0 + i * 1.0)); const stone = { color: '#8a8078', kind: K.BRICK }, HW = 3.5;
    for (let i = 0; i < 28; i++) for (const s of [-1, 1]) {
      const a = A[i], b = A[i + 1], off = (q, o, y) => q.p.clone().addScaledVector(q.r, s * o).setY(q.p.y + y), Q = (p1, p2, p3, p4, o) => (s > 0 ? B.quad(p1, p2, p3, p4, o) : B.quad(p2, p1, p4, p3, o)); const under = i0 => { const t = Math.abs(i0 - 14) / 8.6; return t < 1 ? WATER - 0.3 + 2.45 * Math.sqrt(1 - t * t) : WATER - 0.6; };
      const o1 = off(a, HW + 0.3, 0.85), o2 = off(b, HW + 0.3, 0.85); Q(o1.clone().setY(under(i)), o2.clone().setY(under(i + 1)), o2, o1, { ...stone, tess: 0.9 }); Q(off(b, HW, -0.1), off(a, HW, -0.1), off(a, HW, 0.85), off(b, HW, 0.85), stone);
      Q(off(a, HW + 0.36, 0.85), off(b, HW + 0.36, 0.85), off(b, HW + 0.32, 1.05), off(a, HW + 0.32, 1.05), { color: '#f4f7ff', kind: K.SNOW }); Q(off(b, HW - 0.08, 0.85), off(a, HW - 0.08, 0.85), off(a, HW, 1.05), off(b, HW, 1.05), { color: '#f4f7ff', kind: K.SNOW }); Q(off(a, HW + 0.32, 1.05), off(b, HW + 0.32, 1.05), off(b, HW, 1.05), off(a, HW, 1.05), { color: '#f4f7ff', kind: K.SNOW });
      string(off(a, HW + 0.4, 0.75), off(b, HW + 0.4, 0.75), 0.03, 4, ['#ffd08a'], 0.04); string(off(a, HW - 0.1, 0.72), off(b, HW - 0.1, 0.72), 0.03, 4, ['#ffd08a'], 0.035);
      if (s > 0) { B.quad(off(a, -HW, 0).setY(under(i)), off(a, HW, 0).setY(under(i)), off(b, HW, 0).setY(under(i + 1)), off(b, -HW, 0).setY(under(i + 1)), stone); for (let q = -4; q < 4; q++) { const y = 0.03, e = (z, m) => m.p.clone().addScaledVector(m.r, z * HW / 4).setY(m.p.y + y), n0 = B.count; B.quad(e(q + 1, a), e(q + 1, b), e(q, b), e(q, a), { color: '#fff', kind: K.GROUND, aux: [2.9, 0, 0, 0], tess: 0.6 }); for (let c = n0; c < B.count; c++) { const m = near(B.p[c * 3], B.p[c * 3 + 2]); B.uv[c * 2] = m.s; B.uv[c * 2 + 1] = m.d; } } }
    }
    for (const i of [2, 26]) for (const s of [-1, 1]) { const q = A[i].p.clone().addScaledVector(A[i].r, s * (HW + 0.16)); B.box(q.x, A[i].p.y - 0.6, q.z, 0.6, 1.9, 0.6, stone); B.snow(q.x, A[i].p.y + 1.3, q.z, 0.7, 0.16, 0.7); lamp(q.x, q.z, false, A[i].p.y + 1.3 - 1.4); }
  }
  // ---------- forest ----------
  const clear = (x, z, r) => { const n = near(x, z); if (Math.abs(n.d) < r + 4.2 && n.dist < r + 5) return false; if (Math.abs(z - riverZ(x)) < RW + 3) return false; if (Math.abs(x) < 109 && z < 28 && z > -29) return false; if (Math.abs(x) < 107 && z > 78 && z < 109) return false; if (((x - pool.x) / 11) ** 2 + ((z - pool.z) / 6) ** 2 < 1) return false; return true; };
  const houses = []; for (const L of lights) if (L.p.y < 3.5 && Math.abs(L.p.x) > 100) houses.push(L.p); const free = (x, z) => houses.every(h => (h.x - x) ** 2 + (h.z - z) ** 2 > 60);
  let placed = 0; for (let i = 0; i < 6000 && placed < 430; i++) { const x = (R() * 2 - 1) * 190, z = -75 + R() * 235; if (!clear(x, z, 2.2) || (Math.abs(x) > 100 && !free(x, z))) continue; const mid = z > 26 && z < 50 && Math.abs(x) < 125; if (mid && R() < 0.65) continue; pine(x, z, 4 + R() * 7.5, undefined, !mid && Math.abs(near(x, z).d) < 12 && R() < 0.22 ? 80 : 0); placed++; }
  // terrain
  const G = new Batch(); { const xs = [], zs = []; const ax = (a, lo, hi, f, c, e0, e1) => { for (let q = e0; q <= e1;) { a.push(q); q += q > lo && q < hi ? f : Math.min(c, 1.2 + 0.1 * Math.max(0, lo - q, q - hi)); } }; ax(xs, -152, 152, 0.85, 9, -300, 300); ax(zs, -14, 98, 0.6, 9, -200, 260); const nx = xs.length, C = new THREE.Color('#fff');
    const e = 0.35; for (const z of zs) for (const x of xs) { const n = near(x, z), g = ground(x, z, n), hx = ground(x + e, z).y - ground(x - e, z).y, hz = ground(x, z + e).y - ground(x, z - e).y; G.vert(v(x, g.y - (Math.abs(x) > 105 && Math.abs(z - 58) < 13 && Math.abs(n.d) < 3.4 ? 0.12 + (Math.abs(z - 58) < 10.5 ? 9 : 0) : 0), z), v(-hx / (2 * e), 1, -hz / (2 * e)).normalize(), n.s, n.dist < 14 ? n.d : 99, C, K.GROUND, [g.hw, g.side, 0, 0]); }
    for (let j = 0; j < zs.length - 1; j++) for (let i = 0; i < nx - 1; i++) { const a = j * nx + i; G.i.push(a, a + nx, a + 1, a + 1, a + nx, a + nx + 1); } }
  return { B, F, G, lights, bulbs, glows, smokes, pool };
}

// ---------- shared little models ----------
export function figure(b, o) { // standing person, faces +z, ~1.75 m
  const c = { color: o.coat }, d = { color: new THREE.Color(o.coat).multiplyScalar(0.45) }, sk = { color: '#d9a27c' };
  if (!o.noLegs) for (const s of [-0.1, 0.1]) { b.tube(v(s, 0.05, 0), v(s, 0.6, 0), 0.075, 0.085, { color: '#23252e' }, 7); b.ball(s, 0.06, 0.05, 0.085, { color: '#2e1f16' }, 0.9, 0.8, 1.6, 7); }
  const g = new THREE.LatheGeometry([[0.0, 0.5], [0.27, 0.5], [0.25, 0.7], [0.205, 1.0], [0.225, 1.25], [0.215, 1.4], [0.12, 1.49], [0, 1.5]].map(p => new THREE.Vector2(p[0], p[1])), 12); b.geom(g, new THREE.Matrix4().makeScale(1, 1, 0.78), c);
  if (!o.noArms) for (const s of [-1, 1]) { b.tube(v(s * 0.2, 1.38, 0), v(s * 0.29, 1.08, 0.04), 0.07, 0.06, c, 7); b.tube(v(s * 0.29, 1.08, 0.04), v(s * 0.2, 0.92, 0.2), 0.06, 0.05, c, 7); b.ball(s * 0.19, 0.91, 0.22, 0.05, d, 1, 1, 1, 6); }
  b.geom(new THREE.TorusGeometry(0.115, 0.055, 6, 12), new THREE.Matrix4().makeRotationX(PI / 2).setPosition(0, 1.48, 0), { color: o.scarf }); b.tube(v(0.06, 1.46, 0.13), v(0.08, 1.12, 0.19), 0.045, 0.05, { color: o.scarf }, 6);
  b.ball(0, 1.62, 0.01, 0.115, sk, 0.95, 1.12, 1); b.ball(0, 1.67, -0.01, 0.13, { color: o.hat }, 1, 0.92, 1); b.geom(new THREE.TorusGeometry(0.118, 0.028, 6, 14), new THREE.Matrix4().makeRotationX(PI / 2 - 0.12).setPosition(0, 1.65, 0), { color: new THREE.Color(o.hat).multiplyScalar(0.8) }); b.ball(0, 1.81, -0.01, 0.045, { color: '#f0ebe0' }, 1, 1, 1, 7);
}
export function bike(b, o = {}, parts = 'all') { // heads along +x, wheels at x=±0.55
  const f = { color: o.frame || '#23483c' }, k = { color: '#14161a' }, m = { color: '#a8adb3' }, R = 0.35, t = (a, c, r, q = f, s = 7) => b.tube(v(...a), v(...c), r, r, q, s);
  if (parts !== 'nowheels') for (const x of [-0.55, 0.55]) { b.push(new THREE.Matrix4().makeTranslation(x, R, 0)); wheel(b); b.pop(); }
  t([-0.55, R, 0], [-0.08, 0.3, 0], 0.015); t([-0.55, R, 0], [-0.2, 0.82, 0], 0.013); t([-0.08, 0.3, 0], [-0.24, 0.95, 0], 0.02); t([-0.08, 0.3, 0], [0.34, 0.78, 0], 0.022); t([-0.17, 0.62, 0], [0.35, 0.86, 0], 0.018); t([0.36, 0.72, 0], [0.33, 1.05, 0], 0.022);
  for (const s of [-0.05, 0.05]) t([0.55, R, s], [0.38, 0.74, s * 0.8], 0.013);
  t([0.33, 1.05, 0], [0.31, 1.13, 0], 0.016, m); t([0.31, 1.13, -0.1], [0.31, 1.13, 0.1], 0.014, m); for (const s of [-1, 1]) { t([0.31, 1.13, s * 0.1], [0.2, 1.16, s * 0.28], 0.014, m); t([0.2, 1.16, s * 0.28], [0.06, 1.12, s * 0.3], 0.02, { color: '#5a3820' }); }
  b.ball(-0.27, 0.98, 0, 0.12, { color: '#5a3820' }, 1.15, 0.42, 0.85); b.ball(0.5, 0.86, 0, 0.055, { color: '#ffe8bd', em: o.lit ? 5 : 0.1 }, 1.1, 1, 1, 8);
  for (const x of [-0.55, 0.55]) b.geom(new THREE.TorusGeometry(R + 0.045, 0.028, 5, 18, PI * 0.85), new THREE.Matrix4().makeRotationZ(x < 0 ? 0.35 : 0.1).setPosition(x, R, 0), { color: '#14161a' });
  t([-0.9, 0.74, -0.08], [-0.25, 0.76, -0.08], 0.01, k, 5); t([-0.9, 0.74, 0.08], [-0.25, 0.76, 0.08], 0.01, k, 5); for (const s of [-0.09, 0.09]) t([-0.55, R, s], [-0.72, 0.74, s], 0.009, k, 5); b.ball(-0.98, 0.66, 0, 0.045, { color: '#ff2a1a', em: o.lit ? 6 : 0.05 }, 0.7, 1, 1, 8);
  if (o.snow) { b.snow(-0.27, 1.0, 0, 0.3, 0.09, 0.2); b.snow(-0.58, 0.75, 0, 0.6, 0.1, 0.22); }
}
export function wheel(b) { const R = 0.35; b.geom(new THREE.TorusGeometry(R - 0.02, 0.022, 6, 26), null, { color: '#15171a' }); b.geom(new THREE.TorusGeometry(R - 0.05, 0.011, 4, 26), null, { color: '#b9bec4' }); for (let i = 0; i < 10; i++) { const a = i / 10 * PI * 2; b.tube(v(0, 0, (i % 2 ? 1 : -1) * 0.025), v(Math.cos(a) * (R - 0.05), Math.sin(a) * (R - 0.05), 0), 0.004, 0.004, { color: '#b9bec4' }, 3); } b.tube(v(0, 0, -0.05), v(0, 0, 0.05), 0.025, 0.025, { color: '#8d9298' }, 7); }
