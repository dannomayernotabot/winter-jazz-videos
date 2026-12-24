// Everything painted: noise, shop/living-room interiors, signs, soft sprites.
import * as THREE from 'three';
export function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const canvas = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return [c, c.getContext('2d')]; };

export function noiseTex() {
  const S = 256, d = new Uint8Array(S * S * 4), R = rng(7);
  for (let ch = 0; ch < 4; ch++) {
    const acc = new Float32Array(S * S); let amp = 1;
    for (let f = 4 << (ch % 2); f <= 128; f *= 2) {
      const g = Array.from({ length: f * f }, R);
      for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
        const X = x / S * f, Y = y / S * f, i = X | 0, j = Y | 0; let u = X - i, w = Y - j; u = u * u * (3 - 2 * u); w = w * w * (3 - 2 * w);
        const G = (a, b) => g[(b % f) * f + (a % f)]; acc[y * S + x] += amp * ((G(i, j) * (1 - u) + G(i + 1, j) * u) * (1 - w) + (G(i, j + 1) * (1 - u) + G(i + 1, j + 1) * u) * w);
      } amp *= 0.55;
    }
    let lo = 1e9, hi = -1e9; for (const a of acc) { lo = Math.min(lo, a); hi = Math.max(hi, a); }
    for (let i = 0; i < S * S; i++) d[i * 4 + ch] = 255 * (acc[i] - lo) / (hi - lo);
  }
  const t = new THREE.DataTexture(d, S, S); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.needsUpdate = true; return t;
}

const CW = 512;
function person(g, x, y, s, c, hat) { g.fillStyle = c; g.beginPath(); g.ellipse(x, y, 34 * s, 62 * s, 0, Math.PI, 0); g.fill(); g.fillRect(x - 34 * s, y - 1, 68 * s, 70 * s); g.beginPath(); g.arc(x, y - 78 * s, 21 * s, 0, 7); g.fill(); if (hat) { g.fillStyle = hat; g.beginPath(); g.arc(x, y - 84 * s, 22 * s, Math.PI, 0); g.fill(); } }
function tree(g, x, y, s) { const R = rng(x | 0); for (let i = 0; i < 5; i++) { g.fillStyle = ['#1f4a2a', '#255a33'][i % 2]; g.beginPath(); const w = (110 - i * 19) * s, yy = y - i * 44 * s; g.moveTo(x - w, yy); g.lineTo(x + w, yy); g.lineTo(x, yy - 90 * s); g.fill(); } for (let i = 0; i < 46; i++) { const h = R(), w = (1 - h) * 95 * s; g.fillStyle = ['#ffd36b', '#ff6a4d', '#ffe9b0', '#7fd0ff'][i % 4]; g.beginPath(); g.arc(x + (R() * 2 - 1) * w, y - h * 240 * s, 4.5 * s, 0, 7); g.fill(); } g.fillStyle = '#fff3b0'; g.beginPath(); g.arc(x, y - 268 * s, 11 * s, 0, 7); g.fill(); }
function room(g, top, mid, bot) { const G = g.createLinearGradient(0, 0, 0, CW); G.addColorStop(0, top); G.addColorStop(0.55, mid); G.addColorStop(1, bot); g.fillStyle = G; g.fillRect(0, 0, CW, CW); }
function glow(g, x, y, r, c = '255,225,150', a = 0.9) { const G = g.createRadialGradient(x, y, 0, x, y, r); G.addColorStop(0, `rgba(${c},${a})`); G.addColorStop(1, `rgba(${c},0)`); g.fillStyle = G; g.fillRect(x - r, y - r, 2 * r, 2 * r); }
function pendant(g, x, y) { g.strokeStyle = '#3a2412'; g.lineWidth = 3; g.beginPath(); g.moveTo(x, 0); g.lineTo(x, y); g.stroke(); glow(g, x, y + 14, 110); g.fillStyle = '#4a2c14'; g.beginPath(); g.arc(x, y, 24, Math.PI, 0); g.fill(); g.fillStyle = '#fff6d8'; g.beginPath(); g.arc(x, y + 6, 11, 0, 7); g.fill(); }
function shelves(g, R, y0, y1, n, item) { for (let i = 0; i < n; i++) { const y = y0 + (y1 - y0) * (i + 1) / n; let x = 14; while (x < CW - 20) x += item(x, y, R); g.fillStyle = '#4b2b14'; g.fillRect(0, y, CW, 9); } }
const pick = (R, a) => a[(R() * a.length) | 0];
const interiors = [
  (g, R) => { room(g, '#8a4f22', '#d98f45', '#7a4218'); shelves(g, R, 60, 210, 2, (x, y) => { const h = 22 + R() * 26; g.fillStyle = pick(R, ['#f3e3c8', '#a33b2a', '#5d7a5a', '#e9b872', '#6b3d1e']); g.fillRect(x, y - h, 15, h); return 24 + R() * 14; }); [110, 256, 402].forEach(x => pendant(g, x, 120)); g.fillStyle = '#5a3216'; g.fillRect(0, 370, CW, 142); g.fillStyle = '#7d4a22'; g.fillRect(0, 362, CW, 16); person(g, 120, 330, 1, '#3b2520', '#8c2f2a'); person(g, 360, 330, 1, '#2f3a3f'); person(g, 440, 340, 0.95, '#55331f', '#2f4d3c'); },
  (g, R) => { room(g, '#75431d', '#c98240', '#6b3a16'); shelves(g, R, 10, 470, 6, (x, y) => { const h = 40 + R() * 24, w = 7 + R() * 9; g.fillStyle = pick(R, ['#8d2f2a', '#2f5366', '#d9b35c', '#3f6146', '#e8d9bb', '#6d3b5b', '#b5652a']); g.fillRect(x, y - h, w, h); return w + (R() < 0.07 ? 22 : 1.5); }); pendant(g, 150, 60); pendant(g, 370, 60); person(g, 300, 400, 1.15, '#2d2621', '#a9372f'); },
  (g, R) => { room(g, '#a0632c', '#efb465', '#8a5220'); shelves(g, R, 60, 330, 3, (x, y) => { g.fillStyle = pick(R, ['#c57a32', '#e0a258', '#a85c22', '#f0cf96']); g.beginPath(); g.ellipse(x + 20, y - 11, 23, 14 + R() * 6, 0, 0, 7); g.fill(); return 50; }); [130, 380].forEach(x => pendant(g, x, 50)); g.fillStyle = '#f6e4c4'; g.fillRect(0, 380, CW, 132); g.fillStyle = '#b77736'; g.fillRect(0, 372, CW, 12); person(g, 256, 340, 1, '#f2ead9', '#ffffff'); },
  (g, R) => { room(g, '#8a3f2c', '#de8a4e', '#7a3520'); shelves(g, R, 40, 360, 4, (x, y) => { const w = 26 + R() * 28, h = 24 + R() * 32; g.fillStyle = pick(R, ['#d8443a', '#2f8f6a', '#f1c24e', '#3f79b8', '#f3efe4']); g.fillRect(x, y - h, w, h); g.fillStyle = 'rgba(255,240,200,.85)'; g.fillRect(x + w / 2 - 2, y - h, 5, h); return w + 8; }); tree(g, 390, 505, 1.05); pendant(g, 140, 40); },
  (g, R) => { room(g, '#6f4a2a', '#c98f50', '#5e3b1d'); for (let i = 0; i < 15; i++) { g.fillStyle = pick(R, ['#c8402f', '#2e6da0', '#efc04b', '#2f7d5c', '#f1ece0', '#222']); g.beginPath(); g.roundRect(24 + i * 32, 100 + R() * 40, 15, 320, 8); g.fill(); } g.fillStyle = '#4d2e16'; g.fillRect(0, 240, CW, 10); g.fillRect(0, 420, CW, 92); [130, 380].forEach(x => pendant(g, x, 50)); person(g, 230, 400, 1.1, '#23303a', '#c4412f'); },
  (g, R) => { room(g, '#4a1f3a', '#b4542f', '#3a1524'); g.fillStyle = 'rgba(120,20,40,.55)'; for (let i = 0; i < 9; i++) g.fillRect(i * 60, 0, 32, 330); glow(g, 256, 210, 260, '255,190,110', 0.85); person(g, 150, 350, 1.15, '#1d1018', '#1d1018'); person(g, 262, 340, 1.2, '#1d1018'); person(g, 390, 350, 1.15, '#1d1018', '#1d1018'); g.fillStyle = '#5a2c12'; g.beginPath(); g.ellipse(262, 385, 40, 66, 0, 0, 7); g.fill(); g.fillRect(257, 190, 9, 190); g.strokeStyle = '#f0c050'; g.lineWidth = 12; g.beginPath(); g.moveTo(168, 288); g.lineTo(196, 380); g.quadraticCurveTo(222, 400, 226, 356); g.stroke(); g.fillStyle = '#2a120c'; g.fillRect(0, 430, CW, 82); [70, 256, 440].forEach(x => { glow(g, x, 440, 50); }); },
  (g) => { room(g, '#a8652f', '#f0b566', '#93541f'); tree(g, 330, 505, 1.25); glow(g, 90, 230, 150); g.fillStyle = '#8c2f2a'; g.fillRect(0, 0, 54, CW); g.fillRect(CW - 54, 0, 54, CW); },
  (g) => { room(g, '#c17b38', '#f5c077', '#a96529'); for (let i = 0; i < 5; i++) { g.fillStyle = i % 2 ? '#f0ddb8' : '#e4cb9c'; g.fillRect(i * 28, 0, 28, CW); g.fillRect(CW - 28 - i * 28, 0, 28, CW); } glow(g, 256, 330, 180); },
  (g) => { room(g, '#9b5b2a', '#e8a659', '#81491d'); g.fillStyle = '#6d3c1b'; g.fillRect(60, 80, 130, 100); g.fillStyle = '#3f6a72'; g.fillRect(70, 90, 110, 80); glow(g, 370, 260, 190); g.fillStyle = '#fbe6b4'; g.beginPath(); g.moveTo(320, 260); g.lineTo(420, 260); g.lineTo(396, 190); g.lineTo(344, 190); g.fill(); g.fillStyle = '#4b2b14'; g.fillRect(364, 260, 12, 160); g.fillRect(0, 440, CW, 72); },
  (g) => { room(g, '#b06f35', '#f2bb6c', '#92551f'); person(g, 210, 400, 1.7, '#5a3325'); person(g, 360, 440, 1.3, '#7a3d2a'); pendant(g, 270, 90); },
  (g) => { room(g, '#7f4a24', '#c98444', '#64371a'); for (let i = 0; i < 22; i++) { g.fillStyle = `rgba(60,30,12,${0.25 + 0.1 * (i % 2)})`; g.fillRect(0, i * 24, CW, 6); } for (let i = 0; i < 7; i++) { const x = 90 + i * 55, y = 400 - (3 - Math.abs(i - 3)) * 26; g.fillStyle = '#f7ecd0'; g.fillRect(x - 6, y, 12, 440 - y); glow(g, x, y - 10, 46, '255,220,130', 1); } g.fillStyle = '#6b3b1b'; g.fillRect(60, 440, 400, 16); },
  (g) => { room(g, '#141a2c', '#1c2338', '#121726'); g.fillStyle = 'rgba(150,170,215,.16)'; g.fillRect(0, 0, 120, CW); g.fillRect(CW - 120, 0, 120, CW); },
];
export function interiorTex() {
  const [c, g] = canvas(CW * 4, CW * 3); interiors.forEach((f, i) => { g.save(); g.translate((i % 4) * CW, ((i / 4) | 0) * CW); g.beginPath(); g.rect(0, 0, CW, CW); g.clip(); f(g, rng(i * 97 + 5)); g.restore(); });
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; t.minFilter = THREE.LinearMipmapLinearFilter; return t;
}
export const SIGNS = [['Snowdrift Coffee', 'Pacifico', '#3b2314', '#ffe2ae'], ['Powder & Page', 'Playfair Display', '#17372f', '#f7dc9b'], ['Flour & Frost', 'Pacifico', '#8a2f2a', '#ffeed0'], ['TIMBERLINE TOYS', 'Rye', '#1f3f5c', '#ffd67a'], ['OLD TOWN SKI & SLED', 'Rye', '#5a2417', '#ffe1a6'], ['The Velvet Elk', 'Pacifico', '#31162c', '#ffc873'], ['MERCANTILE', 'Rye', '#2c3b27', '#f6e0b0'], ['Hot Cocoa', 'Pacifico', '#6b2a1c', '#ffe9c9'], ['Copper Kettle', 'Playfair Display', '#1c2b38', '#ffb97a'], ['SADDLE & SPUR', 'Rye', '#4a2c14', '#ffdf9f'], ['Candle & Pine', 'Playfair Display', '#20402c', '#fff0c8'], ['CHOCOLATIER', 'Playfair Display', '#3a1a16', '#f9d49a'], ['Stroopwafels', 'Pacifico', '#17324d', '#ffd98a'], ['Boekwinkel', 'Playfair Display', '#123527', '#fbe5b2'], ['Bakkerij', 'Pacifico', '#74302a', '#ffeccc'], ['FIETSEN', 'Playfair Display', '#1b2733', '#ffcf7d'], ['Bloemen', 'Pacifico', '#2b4a35', '#ffe3c0'], ['Kaas & Wijn', 'Playfair Display', '#4b1f28', '#ffdc93'], ['LIVE JAZZ TONIGHT', 'Rye', '#1a1020', '#ffb550'], ['STEAMBOAT SPRINGS', 'Rye', '#1d3a2e', '#ffeab8']];
export function signTex() {
  const [c, g] = canvas(2048, 1024); g.fillStyle = '#222'; g.fillRect(0, 0, 2048, 1024);
  SIGNS.forEach(([t, f, bg, fg], i) => {
    const x = (i % 4) * 512, y = ((i / 4) | 0) * 128; g.fillStyle = bg; g.fillRect(x, y, 512, 128); g.strokeStyle = fg; g.globalAlpha = 0.65; g.lineWidth = 3; g.strokeRect(x + 10, y + 10, 492, 108); g.globalAlpha = 1;
    let s = 72; do { g.font = `${f === 'Playfair Display' ? 700 : 400} ${s--}px "${f}"`; } while (g.measureText(t).width > 440 && s > 16); g.fillStyle = fg; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(t, x + 256, y + 66);
  });
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.minFilter = THREE.LinearMipmapLinearFilter; return t;
}
