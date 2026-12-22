// Playa de Fi.OS: mar, arena, palmeras, kiosco, tabla de surf, sombrilla, tumbona y pelota. Todo se dibuja por código
// (sin imágenes que descargar) y va en pocas mallas: cielo, nubes, suelo (arena y mar en un solo sombreador), objetos y pelota.
import * as THREE from 'three';

export const SUN = new THREE.Vector3(-0.72, 1, 0.42).normalize();
const SHORE = -8.4;                                   // z donde empieza el mar
const NC = 17;                                        // cápsulas de la sombra (15 de Fia, el asiento y la pelota)
const REG = [-8, -8.6, 14.5];                         // zona con sombras fijas: x, z y lado (m)
const AMB = [0.5, 0.58, 0.72], KEY = [0.58, 0.44, 0.22]; // luz de los objetos: sombra azulada y sol cálido

const _c = new THREE.Color(), _p = new THREE.Vector3(), _n = new THREE.Vector3(), _m = new THREE.Matrix4(), _m3 = new THREE.Matrix3(), _q = new THREE.Quaternion();
const hex = (h) => { _c.set(h); return [_c.r, _c.g, _c.b]; };
const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const mat = (x, y, z, ry = 0, rx = 0, rz = 0, s = 1) => new THREE.Matrix4().compose(V(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz, 'YXZ')), V(s, s, s));
function rng(s) { return () => { s = (s * 16807) % 2147483647; return s / 2147483647; }; }

// ------------------------------------------------------------------ texturas
const AW = 2048, AH = 1024;
const CELL = { wood: [0, 0, 1024, 512], sign: [1024, 0, 660, 216], back: [1024, 224, 256, 352], ball: [0, 520, 640, 320], bark: [648, 520, 256, 256], board: [1700, 0, 340, 1024], cooler: [912, 584, 512, 220], white: [1300, 240, 24, 24] };
const uvOf = ([x, y, w, h], u, v) => [(x + 1.5 + u * (w - 3)) / AW, 1 - (y + 1.5 + (1 - v) * (h - 3)) / AH];

function logo(g, x, y, size, { os = false, color = '#fff', dot = '#38c6ff' } = {}) { // "Fi" o "Fi.OS" con su punto celeste
  g.save(); g.font = `800 ${size}px system-ui, "Segoe UI", Roboto, sans-serif`; g.textBaseline = 'alphabetic'; g.textAlign = 'left';
  const a = g.measureText('F').width, b = g.measureText('ı').width, c = os ? g.measureText('.').width : 0, d = os ? g.measureText('OS').width : 0, w = a + b + c + d; let X = x - w / 2; const Y = y + size * 0.36;
  g.fillStyle = color; g.fillText('F', X, Y); g.fillText('ı', X + a, Y); if (os) g.fillText('OS', X + a + b + c, Y);
  g.fillStyle = dot; g.beginPath(); g.arc(X + a + b / 2, Y - size * 0.68, size * 0.088, 0, 7); g.fill(); if (os) { g.beginPath(); g.arc(X + a + b + c / 2, Y - size * 0.075, size * 0.085, 0, 7); g.fill(); }
  g.restore();
}

function atlas() {
  const cv = document.createElement('canvas'); cv.width = AW; cv.height = AH; const g = cv.getContext('2d'), R = rng(11);
  g.fillStyle = '#fff'; g.fillRect(0, 0, AW, AH);
  // madera: 8 tablas distintas
  const [wx, wy, ww] = CELL.wood;
  for (let r = 0; r < 8; r++) {
    const y = wy + r * 64; g.fillStyle = ['#a87447', '#96653b', '#b5804f', '#8c5c35', '#a06d42', '#b98a5b', '#7f5330', '#9b6a40'][r]; g.fillRect(wx, y, ww, 64);
    g.save(); g.beginPath(); g.rect(wx, y, ww, 64); g.clip();
    for (let i = 0; i < 46; i++) { // veta
      const yy = y + R() * 64, a = 1 + R() * 3, f = 0.004 + R() * 0.008, ph = R() * 7; g.strokeStyle = R() < 0.6 ? `rgba(70,38,16,${0.1 + R() * 0.2})` : `rgba(240,200,150,${0.08 + R() * 0.14})`; g.lineWidth = 0.7 + R() * 1.8; g.beginPath();
      for (let x = 0; x <= ww; x += 24) g.lineTo(wx + x, yy + Math.sin(x * f + ph) * a); g.stroke();
    }
    for (let i = 0; i < 2; i++) { const kx = wx + R() * ww, ky = y + 16 + R() * 32; for (let k = 5; k > 0; k--) { g.strokeStyle = `rgba(66,34,14,${0.32 - k * 0.04})`; g.lineWidth = 1.4; g.beginPath(); g.ellipse(kx, ky, k * 4.4, k * 2, 0, 0, 7); g.stroke(); } }
    g.restore(); g.fillStyle = 'rgba(40,20,8,0.5)'; g.fillRect(wx, y, ww, 3); g.fillRect(wx, y + 61, ww, 3); g.fillStyle = 'rgba(255,225,180,0.22)'; g.fillRect(wx, y + 3, ww, 2);
  }
  { const [x, y, w, h] = CELL.sign, gr = g.createLinearGradient(0, y, 0, y + h); gr.addColorStop(0, '#1b2230'); gr.addColorStop(1, '#0c1019'); g.fillStyle = gr; g.fillRect(x, y, w, h); g.strokeStyle = '#2f80e8'; g.lineWidth = 7; g.strokeRect(x + 9, y + 9, w - 18, h - 18); logo(g, x + w / 2, y + h / 2, 168, { os: true }); }
  { const [x, y, w, h] = CELL.back; g.fillStyle = '#121824'; g.fillRect(x, y, w, h); g.strokeStyle = '#2f80e8'; g.lineWidth = 5; g.strokeRect(x + 7, y + 7, w - 14, h - 14); logo(g, x + w / 2, y + h * 0.36, 118); }
  { // pelota: gajos azules y blancos con el Fi (en el centro de un gajo blanco)
    const [x, y, w, h] = CELL.ball; for (let i = 0; i < 6; i++) { g.fillStyle = i % 2 ? '#1f7fe8' : '#fbfdff'; g.fillRect(x + (i * w) / 6, y, w / 6 + 1, h); g.fillStyle = 'rgba(10,50,120,0.25)'; g.fillRect(x + (i * w) / 6 - 1, y, 2, h); }
    logo(g, x + w * (2.5 / 6), y + h * 0.5, 74, { color: '#10233f', dot: '#1f8af0' }); g.fillStyle = '#eef6ff'; g.fillRect(x, y, w, 16); g.fillRect(x, y + h - 16, w, 16);
  }
  { // corteza de palmera: anillos
    const [x, y, w, h] = CELL.bark; g.fillStyle = '#a98a66'; g.fillRect(x, y, w, h); for (let i = 0; i < 11; i++) { const yy = y + (i * h) / 11; const gr = g.createLinearGradient(0, yy, 0, yy + h / 11); gr.addColorStop(0, 'rgba(66,42,22,0.75)'); gr.addColorStop(0.25, 'rgba(90,62,36,0.2)'); gr.addColorStop(1, 'rgba(240,214,170,0.35)'); g.fillStyle = gr; g.fillRect(x, yy, w, h / 11); }
    for (let i = 0; i < 160; i++) { g.fillStyle = `rgba(50,30,14,${R() * 0.25})`; g.fillRect(x + R() * w, y + R() * h, 2, 6 + R() * 12); }
  }
  { // tabla de surf: ondas azules y el Fi
    const [x, y, w, h] = CELL.board; g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip(); g.fillStyle = '#f7fbff'; g.fillRect(x, y, w, h);
    const band = (y0, a, th, col) => { g.fillStyle = col; g.beginPath(); for (let i = 0; i <= 20; i++) { const t = i / 20; g.lineTo(x + t * w, y + y0 * h - a * h * Math.sin(t * 2.4 - 0.4)); } for (let i = 20; i >= 0; i--) { const t = i / 20; g.lineTo(x + t * w, y + (y0 + th * (0.55 + 0.6 * t)) * h - a * h * Math.sin(t * 2.4 - 0.4)); } g.fill(); };
    g.fillStyle = '#1f86ee'; g.fillRect(x, y, w, h * 0.17); band(0.13, 0.05, 0.05, '#0d3f96'); band(0.3, 0.07, 0.3, '#1f86ee'); band(0.33, 0.07, 0.05, '#0d3f96'); band(0.66, 0.08, 0.05, '#4db4ff'); band(0.78, 0.08, 0.17, '#0f5fc6'); band(0.99, 0.05, 0.1, '#1f86ee');
    g.fillStyle = 'rgba(20,60,120,0.25)'; g.fillRect(x + w / 2 - 1.5, y, 3, h); logo(g, x + w / 2, y + h * 0.46, 150, { dot: '#bfeaff' }); g.restore();
  }
  { const [x, y, w, h] = CELL.cooler; g.fillStyle = '#f7fbff'; g.fillRect(x, y, w, h); g.fillStyle = '#1f86ee'; g.fillRect(x, y + h * 0.72, w, h * 0.08); logo(g, x + w / 2, y + h * 0.38, 116, { color: '#10233f', dot: '#1f8af0' }); }
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}

/** Ruido que se repite sin costuras: 4 escalas en RGBA (grande, media, fina y grano). */
function noiseTex(S = 256) {
  const R = rng(5), d = new Uint8Array(S * S * 4), oct = (n) => { const g = Float32Array.from({ length: n * n }, () => R()); return (x, y) => { const X = (x / S) * n, Y = (y / S) * n, i = X | 0, j = Y | 0; let a = X - i, b = Y - j; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b); const q = (u, v) => g[(v % n) * n + (u % n)]; return (q(i, j) * (1 - a) + q(i + 1, j) * a) * (1 - b) + (q(i, j + 1) * (1 - a) + q(i + 1, j + 1) * a) * b; }; };
  const o = [4, 8, 16, 32, 64, 128].map(oct), f = (x, y, k) => (o[k](x, y) * 0.55 + o[k + 1](x, y) * 0.28 + o[k + 2](x, y) * 0.17);
  for (let y = 0, k = 0; y < S; y++) for (let x = 0; x < S; x++) { d[k++] = f(x, y, 0) * 255; d[k++] = f(x, y, 1) * 255; d[k++] = f(x, y, 2) * 255; d[k++] = R() * 255; }
  const t = new THREE.DataTexture(d, S, S, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t;
}

/** Nubes de verano: bollos grandes con bollos pequeños en el borde, blancas arriba y azuladas abajo (4 distintas). */
function cloudTex() {
  const cv = document.createElement('canvas'); cv.width = 1024; cv.height = 512; const g = cv.getContext('2d'), R = rng(23);
  const puff = (x, y, r, col, hard) => { const q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, `rgba(${col},1)`); q.addColorStop(hard, `rgba(${col},0.92)`); q.addColorStop(1, `rgba(${col},0)`); g.fillStyle = q; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); };
  [[1, [0.35, 0.62]], [0.8, [0.6, 0.3]], [0.62, [0.45, 0.8]], [0.42, [0.5, 0.25]]].forEach(([k, tops], c) => {
    const X = (c % 2) * 512, Y = (c >> 1) * 256, cx = X + 256, by = Y + 206, W = 205 * (0.45 + 0.55 * k), n = Math.round((2 * W) / (44 * k)); g.save(); g.beginPath(); g.rect(X, Y, 512, 256); g.clip(); const P = [];
    for (let i = 0; i < n; i++) { // torres: más altas cerca de "tops"
      const t = (i + 0.5) / n, e = Math.max(...tops.map((q, j) => (j ? 0.72 : 1) * Math.exp(-(((t - q) / 0.17) ** 2)))), h = (26 + 118 * e) * k, x = cx + (t - 0.5) * 2 * W; for (let y = 0; y < h; y += 17 * k + 4) P.push([x + (R() - 0.5) * 30 * k, by - 12 * k - y * 0.86, (30 + 17 * R()) * k * (1 - 0.35 * (y / (h + 1))) * Math.min(1, 0.55 + 2.6 * Math.min(t, 1 - t))]);
    }
    const S = []; for (const [x, y, r] of P) for (let j = 0; j < 9; j++) { const a = -Math.PI * (0.02 + 0.96 * R()), q = r * (0.24 + 0.26 * R()); S.push([x + Math.cos(a) * r * 0.86, y + Math.sin(a) * r * 0.86, q]); }
    const all = [...P, ...S].sort((a, b) => a[1] - b[1]); for (const [x, y, r] of all) puff(x, y, r * 1.04, '196,220,245', 0.8);
    for (const [x, y, r] of all) { const u = Math.min(1, Math.max(0, (by - y) / (70 * k))), m = [224 + 28 * u, 236 + 17 * u, 250 + 4 * u].map(Math.round).join(','); puff(x - r * 0.1, y - r * 0.14, r * 0.9, m, 0.62); if (u > 0.25) puff(x - r * 0.24, y - r * 0.3, r * 0.62, '255,255,255', 0.3); }
    const y0 = by - 62 * k, f = g.createLinearGradient(0, y0, 0, by + 16 * k); for (const [q, v] of [[0, 0], [0.45, 0.3], [0.8, 0.82], [1, 1]]) f.addColorStop(q, `rgba(0,0,0,${v})`); g.globalCompositeOperation = 'destination-out'; g.fillStyle = f; g.fillRect(X, y0, 512, 160); g.restore();
  });
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.premultiplyAlpha = true; return t;
}

/** Palmeral lejano, tierra adentro: matorral y palmeras recortadas contra el cielo (se repite). */
function groveTex() {
  const cv = document.createElement('canvas'); cv.width = 1024; cv.height = 256; const g = cv.getContext('2d'), R = rng(77), W = 1024, dup = (f, x) => { f(x); if (x < 160) f(x + W); if (x > W - 160) f(x - W); };
  const leaf = (x, y, a, l, c) => { g.strokeStyle = c; g.lineWidth = 5; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + Math.cos(a) * l * 0.6, y + Math.sin(a) * l * 0.6 - l * 0.25, x + Math.cos(a) * l, y + Math.sin(a) * l + l * 0.25); g.stroke(); };
  for (const [n, c, h0, k] of [[9, ['#3f8f6a', '#5aa87c'], 118, 0.8], [8, ['#2f7a3c', '#6cae45'], 100, 1]]) for (let i = 0; i < n; i++) { const X = ((i + R() * 0.7) / n) * W, H = h0 + R() * 56, lean = (R() - 0.5) * 60; dup((x) => { g.strokeStyle = '#7b6a55'; g.lineWidth = 5 * k; g.beginPath(); g.moveTo(x, 256); g.quadraticCurveTo(x + lean * 0.2, 256 - H * 0.6, x + lean, 256 - H); g.stroke(); for (let j = 0; j < 11; j++) leaf(x + lean, 256 - H, (j / 11) * 6.28, 34 * k + 8 * Math.sin(j * 5), c[j % 2]); }, X); }
  for (const [c, y, r, n] of [['#2c7048', 214, 24, 60], ['#2f7d38', 226, 22, 70], ['#4b9a3c', 238, 18, 90], ['#7dba4e', 247, 11, 110]]) { g.fillStyle = c; for (let i = 0; i < n; i++) { const X = R() * W, Y = y + (R() - 0.5) * 20, q = r * (0.6 + 0.7 * R()); dup((x) => { g.beginPath(); g.arc(x, Y, q, 0, 7); g.fill(); }, X); } g.fillRect(0, y + 6, W, 256 - y); }
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping; t.anisotropy = 4; return t;
}

// ------------------------------------------------------------------ objetos
class Mesher {
  constructor() { this.P = []; this.C = []; this.U = []; this.S = []; this.I = []; }
  get n() { return this.P.length / 3; }
  /** Color con luz ya calculada: n = normal, k = oscurecido extra. */
  lit(c, n, y = 1, k = 1) { const d = Math.max(0, n.dot(SUN)), a = k * (0.72 + 0.28 * Math.min(1, Math.max(0, y / 0.25))); return [c[0] * (AMB[0] + KEY[0] * d) * a, c[1] * (AMB[1] + KEY[1] * d) * a, c[2] * (AMB[2] + KEY[2] * d) * a]; }
  v(p, c, uv = [0.5, 0.5], sway = 0, ph = 0) { this.P.push(p.x, p.y, p.z); this.C.push(...c); this.U.push(...uv); this.S.push(sway, ph); return this.n - 1; }
  /** Geometría de three colocada con una matriz. color: [r,g,b] o función(uv, normal). uv: función(u, v, cara). */
  add(geo, m, { color = [1, 1, 1], cell = CELL.white, uv, k = 1, twoSided } = {}) {
    const a = geo.attributes, b = this.n; _m3.getNormalMatrix(m);
    for (let i = 0; i < a.position.count; i++) {
      _p.fromBufferAttribute(a.position, i).applyMatrix4(m); _n.fromBufferAttribute(a.normal, i).applyMatrix3(_m3).normalize(); const u = a.uv.getX(i), v = a.uv.getY(i), [cu, cv] = uv ? uv(u, v, (i / 4) | 0) : [u, v];
      this.v(_p, this.lit(typeof color === 'function' ? color(u, v) : color, _n, _p.y, k), uvOf(cell, cu, cv));
    }
    const I = geo.index.array; for (let i = 0; i < I.length; i += 3) { this.I.push(b + I[i], b + I[i + 1], b + I[i + 2]); if (twoSided) this.I.push(b + I[i], b + I[i + 2], b + I[i + 1]); } return this;
  }
  /** Tabla de madera de largo L (eje x), alto h y fondo d. */
  plank(m, L, h, d, R, { tone = 1, row } = {}) {
    const r = row ?? (R() * 8) | 0, um = Math.min(0.99, L / 2.8), u0 = R() * (0.995 - um), t = tone * (0.9 + 0.2 * R());
    return this.add(new THREE.BoxGeometry(L, h, d), m, { cell: CELL.wood, color: [t, t, t], uv: (u, v, f) => f < 2 ? [u0 + u * 0.03, 1 - (r + 0.1 + v * 0.8) / 8] : [u0 + u * um, 1 - (r + 0.04 + v * 0.92) / 8] });
  }
  geometry() {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(this.C, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(this.U, 2)); g.setAttribute('sway', new THREE.Float32BufferAttribute(this.S, 2));
    g.setIndex(this.n > 65535 ? new THREE.Uint32BufferAttribute(this.I, 1) : new THREE.Uint16BufferAttribute(this.I, 1)); return g;
  }
}

/** Palmera: tronco curvo y hojas de tiras. */
function palm(M, base, top, seed, { fronds = 15, len = 2.0 } = {}) {
  const R = rng(seed), W = uvOf(CELL.white, 0.5, 0.5), N = 12, K = 8, mid = base.clone().lerp(top, 0.5).add(V((base.x - top.x) * 0.16, -0.1, (base.z - top.z) * 0.16)), at = (t) => base.clone().multiplyScalar((1 - t) ** 2).addScaledVector(mid, 2 * t * (1 - t)).addScaledVector(top, t * t);
  const b0 = M.n; for (let i = 0; i <= N; i++) { const t = i / N, c = at(t), r = 0.085 + 0.075 * (1 - t) ** 1.5 + (t < 0.08 ? 0.05 * (1 - t / 0.08) : 0); for (let j = 0; j <= K; j++) { const a = (j / K) * 2 * Math.PI, n = V(Math.cos(a), 0.12, Math.sin(a)).normalize(); M.v(V(c.x + Math.cos(a) * r, c.y, c.z + Math.sin(a) * r), M.lit([1, 1, 1], n, 1, t > 0.9 ? 0.8 : 1), uvOf(CELL.bark, j / K, (t * 3) % 1.0001), t * t * 0.12, seed); } }
  for (let i = 0; i < N; i++) for (let j = 0; j < K; j++) { const a = b0 + i * (K + 1) + j; M.I.push(a, a + K + 1, a + 1, a + 1, a + K + 1, a + K + 2); }
  for (let i = 0; i < 4; i++) { const a = i * 1.7 + R(); M.add(new THREE.SphereGeometry(0.085, 8, 6), mat(top.x + Math.cos(a) * 0.13, top.y - 0.1, top.z + Math.sin(a) * 0.13), { color: hex('#8a6a3a') }); }
  for (let f = 0; f < fronds; f++) {
    const a = f * 2.39996 + R() * 0.5, up = 0.15 + 0.75 * (1 - f / fronds) + R() * 0.15, L = len * (0.82 + 0.3 * R()), D = V(Math.cos(a), 0, Math.sin(a)), S = V(-D.z, 0, D.x), ph = seed + f * 1.3, sun = Math.max(0, D.dot(SUN)) * 0.35;
    const c = (s) => top.clone().addScaledVector(D, L * (s - 0.16 * s * s * (0.6 + up))).add(V(0, L * (up * s - (0.55 + up * 0.62) * s * s), 0)), old = f / fronds, g0 = mix(hex('#1c5216'), hex('#5f9d24'), 0.2 + sun * 1.6 + R() * 0.3 - old * 0.2), g1 = mix(hex('#4f9626'), hex('#cfe255'), R() * 0.45 + sun * 1.5 + 0.12 - old * 0.25);
    let p0 = c(0), i0 = M.v(p0.clone().addScaledVector(S, 0.018), g0, W, 0, ph), i1 = M.v(p0.clone().addScaledVector(S, -0.018), g0, W, 0, ph); // nervio
    for (let k = 1; k <= 8; k++) { const s = k / 8, p = c(s), w = 0.018 * (1 - s * 0.8), sw = s * s, a0 = M.v(p.clone().addScaledVector(S, w), mix(g0, g1, s), W, sw, ph), a1 = M.v(p.clone().addScaledVector(S, -w), mix(g0, g1, s), W, sw, ph); M.I.push(i0, a0, i1, i1, a0, a1); i0 = a0; i1 = a1; }
    const NL = 19; for (let k = 0; k < NL; k++) for (const sd of [-1, 1]) { // tiras de la hoja
      const s = 0.1 + (0.9 * (k + R() * 0.5)) / NL, p = c(s), T = c(Math.min(1, s + 0.03)).sub(c(s - 0.03)).normalize(), l = 0.62 * (L / 2) * Math.sin(Math.PI * Math.min(1, 0.16 + s * 0.8)) ** 0.8 * (0.85 + R() * 0.3), dir = S.clone().multiplyScalar(sd).addScaledVector(T, 0.55 + s * 0.75).add(V(0, -0.1 - 0.12 * s, 0)).normalize(), w = 0.03 + 0.01 * R(), side = 0.72 + 0.5 * Math.max(0, dir.dot(SUN) * 0.5 + 0.35);
      const m = p.clone().addScaledVector(dir, l * 0.55).add(V(0, -l * 0.05, 0)), e = p.clone().addScaledVector(dir, l).add(V(0, -l * (0.24 + 0.14 * R()), 0)), sw = s * s + 0.08, shade = (0.8 + 0.35 * R()) * side, cA = mix(g0, g1, s * 0.5).map((q) => q * shade * 0.85), cB = mix(g0, g1, 0.35 + s * 0.5).map((q) => q * shade), cC = mix(g1, hex('#e8efa0'), 0.25).map((q) => q * shade);
      const v0 = M.v(p.clone().addScaledVector(T, -w * 0.7), cA, W, s * s, ph), v1 = M.v(p.clone().addScaledVector(T, w * 0.7), cA, W, s * s, ph), v2 = M.v(m.clone().addScaledVector(T, -w), cB, W, sw, ph), v3 = M.v(m.clone().addScaledVector(T, w), cB, W, sw, ph), v4 = M.v(e, cC, W, sw + 0.1, ph); M.I.push(v0, v2, v1, v1, v2, v3, v2, v4, v3);
    }
  }
}

/** Mata de hojas largas y arqueadas. */
function plant(M, x, z, size, seed, n = 11, y0 = 0) {
  const R = rng(seed), W = uvOf(CELL.white, 0.5, 0.5);
  for (let i = 0; i < n; i++) {
    const a = i * 2.4 + R(), L = size * (0.7 + 0.5 * R()), up = 0.55 + 0.75 * R(), D = V(Math.cos(a), 0, Math.sin(a)), S = V(-D.z, 0, D.x), ph = seed + i, c = (s) => V(x, y0, z).addScaledVector(D, L * (0.05 + 0.75 * s)).add(V(0, L * (up * s - 0.75 * up * s * s * (0.7 + 0.5 * R.k || 0.95)), 0)), g0 = hex('#1f6b2c'), g1 = mix(hex('#5fae3a'), hex('#b5dc5c'), R() * 0.7), sh = 0.75 + 0.4 * R(); let row = null;
    for (let k = 0; k <= 6; k++) { const s = k / 6, p = c(s), w = L * 0.075 * Math.sin(Math.PI * Math.min(1, 0.12 + 0.88 * s)) + 0.002, q = [-1, 0, 1].map((e) => M.v(p.clone().addScaledVector(S, e * w).add(V(0, Math.abs(e) * w * 0.45, 0)), mix(g0, g1, 0.2 + 0.8 * s).map((v) => v * sh * (e ? 1.08 : 0.82)), W, s * s * 0.5, ph)); if (row) for (const e of [0, 1]) M.I.push(row[e], q[e], row[e + 1], row[e + 1], q[e], q[e + 1]); row = q; }
  }
}

function kiosk(M, T) {
  const R = rng(41), at = (x, y, z, ry = 0, rx = 0, rz = 0) => T.clone().multiply(mat(x, y, z, ry, rx, rz)), post = (x, z, h) => M.plank(at(x, h / 2, z, 0, 0, Math.PI / 2), h, 0.11, 0.11, R, { tone: 0.92 });
  for (const x of [-1.05, 1.05]) { post(x, 0.75, 2.5); post(x, -0.75, 2.7); }
  for (let i = 0; i < 7; i++) M.plank(at(0, 0.07 + i * 0.137, 0.71), 2.0, 0.13, 0.05, R); // frente del mostrador
  for (let i = 0; i < 18; i++) M.plank(at(0, 0.07 + i * 0.143, -0.73), 2.0, 0.138, 0.04, R, { tone: 0.42 }); // pared del fondo (en sombra)
  for (const x of [-1.04, 1.04]) for (let i = 0; i < 7; i++) M.plank(at(x, 0.07 + i * 0.137, 0, Math.PI / 2), 1.44, 0.13, 0.045, R, { tone: 0.9 });
  M.plank(at(0, 1.0, 0.8), 2.4, 0.055, 0.46, R, { row: 5, tone: 1.12 }); M.plank(at(0, 1.42, -0.56), 1.9, 0.035, 0.26, R, { tone: 0.55 });
  M.plank(at(0, 2.44, 0.79), 2.4, 0.13, 0.1, R); M.plank(at(0, 2.63, -0.77), 2.4, 0.13, 0.1, R, { tone: 0.8 });
  for (let i = 0; i < 10; i++) M.plank(at(-1.3 + i * 0.289, 2.61 + (R() - 0.5) * 0.012, 0.02, Math.PI / 2, 0, 0.105), 2.2 + R() * 0.07, 0.045, 0.28, R, { tone: 1.05 }); // techo
  M.add(new THREE.BoxGeometry(1.86, 0.7, 0.05), at(0.06, 2.05, 0.875, 0, 0.05), { cell: CELL.sign, uv: (u, v, f) => f === 4 ? [u, v] : [0.02, 0.5] });
  for (const x of [-0.86, 0.98]) M.plank(at(x, 2.05, 0.85, 0, 0.05, Math.PI / 2), 0.78, 0.05, 0.04, R, { tone: 0.8 });
  // cosas del kiosco: maceta, vasos y botellas
  M.add(new THREE.CylinderGeometry(0.09, 0.065, 0.15, 12), at(0.62, 1.1, 0.74), { color: hex('#e9eef5') }); const pp = V(0.62, 1.16, 0.74).applyMatrix4(T); plant(M, pp.x, pp.z, 0.4, 77, 13, pp.y);
  ['#1f86ee', '#f4f8ff', '#38c6ff', '#1460c4', '#f4f8ff', '#1f86ee'].forEach((c, i) => { M.add(new THREE.CylinderGeometry(0.04, 0.034, 0.2, 10), at(-0.78 + i * 0.3, 1.54, -0.56), { color: hex(c), k: 0.62 }); M.add(new THREE.CylinderGeometry(0.014, 0.03, 0.07, 8), at(-0.78 + i * 0.3, 1.67, -0.56), { color: hex(c), k: 0.55 }); });
  M.add(new THREE.CylinderGeometry(0.042, 0.032, 0.13, 12), at(0.12, 1.095, 0.86), { color: hex('#7fd6ff') }); M.add(new THREE.CylinderGeometry(0.005, 0.005, 0.2, 6), at(0.13, 1.19, 0.86, 0, 0, -0.25), { color: hex('#1f86ee') }); // vaso con pajita
}

function stool(M, T) {
  const R = rng(9), at = (x, y, z, ry = 0, rx = 0, rz = 0) => T.clone().multiply(mat(x, y, z, ry, rx, rz)); M.plank(at(0, 0.76, 0), 0.38, 0.05, 0.36, R, { row: 2 });
  for (const x of [-1, 1]) for (const z of [-1, 1]) M.plank(at(x * 0.155, 0.37, z * 0.15, 0, -z * 0.05, Math.PI / 2 + x * 0.05), 0.76, 0.042, 0.042, R);
  for (const y of [0.24, 0.46]) { for (const z of [-1, 1]) M.plank(at(0, y, z * 0.158), 0.33, 0.032, 0.03, R); for (const x of [-1, 1]) M.plank(at(x * 0.165, y + 0.06, 0, Math.PI / 2), 0.32, 0.032, 0.03, R); }
}

function board(M, T) {
  const NY = 26, NX = 8, H = 1.8, W = (t) => 0.262 * Math.pow(Math.sin(Math.PI * Math.min(0.995, 0.02 + t * 0.94) ** 1.12), 0.62), g = new THREE.BufferGeometry(), P = [], U = [], I = [];
  for (const s of [1, -1]) for (let i = 0; i <= NY; i++) for (let j = 0; j <= NX; j++) { const t = i / NY, x = (j / NX) * 2 - 1, w = W(t); P.push(x * w, t * H, s * 0.032 * (1 - Math.abs(x) ** 3) * Math.min(1, 6 * Math.min(t + 0.02, 1.02 - t)) - 0.05 * (t - 0.4) ** 2); U.push(0.5 + (x * w) / 0.53, t); }
  const n = (NY + 1) * (NX + 1); for (let q = 0; q < 2; q++) for (let i = 0; i < NY; i++) for (let j = 0; j < NX; j++) { const a = q * n + i * (NX + 1) + j, b = a + NX + 1; q ? I.push(a, b, a + 1, a + 1, b, b + 1) : I.push(a, a + 1, b, a + 1, b + 1, b); }
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setIndex(I); g.computeVertexNormals(); M.add(g, T, { cell: CELL.board });
}

function lounger(M, T) {
  const R = rng(31), at = (x, y, z, ry = 0, rx = 0, rz = 0) => T.clone().multiply(mat(x, y, z, ry, rx, rz)); // de lado a lado: x = largo (respaldo hacia +x)
  for (const z of [-0.31, 0.31]) { M.plank(at(0, 0.31, z), 1.86, 0.075, 0.05, R); for (const x of [-0.8, 0.12, 0.72]) M.plank(at(x, 0.15, z, 0, 0, Math.PI / 2), 0.31, 0.055, 0.05, R); }
  for (let i = 0; i < 9; i++) M.plank(at(-0.86 + i * 0.14, 0.335, 0, Math.PI / 2), 0.62, 0.022, 0.09, R, { tone: 0.95 });
  M.add(new THREE.BoxGeometry(1.2, 0.07, 0.56), at(-0.3, 0.385, 0), { color: hex('#1f6fe0') }); M.add(new THREE.BoxGeometry(1.205, 0.012, 0.565), at(-0.3, 0.386, 0), { color: hex('#9fd4ff') });
  const c = Math.cos(1.02), s = Math.sin(1.02); // respaldo inclinado
  for (const z of [-0.31, 0.31]) { M.plank(at(0.3 + 0.44 * c, 0.34 + 0.44 * s, z, 0, 0, 1.02), 0.9, 0.055, 0.045, R); M.plank(at(0.72, 0.5, z, 0, 0, 1.95), 0.44, 0.035, 0.03, R); }
  M.plank(at(0.3 + 0.88 * c, 0.34 + 0.88 * s, 0, Math.PI / 2), 0.66, 0.05, 0.045, R);
  M.add(new THREE.BoxGeometry(0.84, 0.03, 0.56), at(0.3 + 0.45 * c, 0.345 + 0.45 * s, 0, 0, 0, 1.02), { cell: CELL.back, uv: (u, v, f) => f === 2 ? [1 - v, u] : [0.04, 0.02] });
}

function parasol(M, T) {
  const at = (x, y, z, ry = 0, rx = 0, rz = 0) => T.clone().multiply(mat(x, y, z, ry, rx, rz)), top = at(0, 0, 0); M.add(new THREE.CylinderGeometry(0.02, 0.024, 2.5, 8), at(0, 1.25, 0), { color: hex('#e8d9c0') });
  const G = 8, r1 = 1.3, W = uvOf(CELL.white, 0.5, 0.5), P = (a, r, y) => V(Math.cos(a) * r, y, Math.sin(a) * r).applyMatrix4(top), nt = new THREE.Matrix3().getNormalMatrix(top);
  for (let i = 0; i < G; i++) for (const under of [0, 1]) {
    const S = 6, rows = [[0, 2.52], [0.45, 2.42], [0.9, 2.24], [1, 2.17], [1.0, 2.03]], col = (k) => hex(k > 3 ? '#1f86ee' : '#fffaf0'), ix = [];
    rows.forEach(([k, y], q) => { const l = []; for (let j = 0; j <= S; j++) { const t = j / S, a = ((i + t) / G) * 2 * Math.PI, sag = Math.sin(Math.PI * t), r = k * r1 * (1 - 0.045 * sag), n = V(Math.cos(a) * (q > 2 ? 1 : 0.35), q > 2 ? 0.1 : 1, Math.sin(a) * (q > 2 ? 1 : 0.35)).applyMatrix3(nt).normalize(); if (under) n.negate(); l.push(M.v(P(a, r - under * 0.004, y - 0.035 * sag * k - under * 0.004 + (q === 4 ? 0.05 * (1 - sag) : 0)), under ? mix(col(q), hex('#9cc4ee'), 0.45).map((v) => v * 0.78) : M.lit(col(q), n), W)); } ix.push(l); });
    for (let q = 0; q < 4; q++) for (let j = 0; j < S; j++) { const a = ix[q][j], b = ix[q][j + 1], c = ix[q + 1][j], d = ix[q + 1][j + 1]; under ? M.I.push(a, b, c, b, d, c) : M.I.push(a, c, b, b, c, d); }
  }
  M.add(new THREE.SphereGeometry(0.035, 10, 8), at(0, 2.55, 0), { color: hex('#1f86ee') });
}

/** Nevera de playa: el asiento de Fia. */
export function cooler() {
  const M = new Mesher(), B = (w, h, d, y, o) => M.add(new THREE.BoxGeometry(w, h, d), mat(0, y, 0), o), face = { cell: CELL.cooler, uv: (u, v, f) => f === 4 || f === 5 ? [u, v] : f < 2 ? [0.02 + 0.1 * u, v] : [0.02, 0.9] };
  B(0.46, 0.29, 0.4, 0.145, face); B(0.475, 0.085, 0.415, 0.3375, { color: hex('#1f7fe8') }); B(0.478, 0.012, 0.418, 0.296, { color: hex('#0d3f96') }); for (const x of [-0.235, 0.235]) M.add(new THREE.BoxGeometry(0.018, 0.035, 0.16), mat(x, 0.24, 0), { color: hex('#1460c4') }); return M.geometry();
}

// ------------------------------------------------------------------ sombreadores
const GROUND_FRAG = /* glsl */ `
  uniform float t; uniform sampler2D nz; uniform sampler2D sh; uniform vec3 L; uniform vec4 cA[ ${NC} ]; uniform vec4 cB[ ${NC} ]; uniform vec4 who; uniform vec3 haze; varying vec3 P;
  float cap( vec3 p, vec3 a, vec3 ba, float r, out float s ) {
    vec3 pa = p - a; float bb = dot( ba, ba ), bl = dot( ba, L ), bp = dot( ba, pa ), lp = dot( L, pa ), h = clamp( ( bp - bl * lp ) / ( bb - bl * bl + 1e-5 ), 0.0, 1.0 ); s = h * bl - lp; return length( pa + s * L - h * ba ) - r;
  }
  void main() {
    vec2 p = P.xz; float D = distance( cameraPosition, P );
    // orilla: la ola va y viene
    float sw = sin( t * 0.6 + sin( p.x * 0.21 ) * 1.3 ), ed = ${SHORE.toFixed(1)} + ( texture2D( nz, vec2( p.x * 0.031, t * 0.004 ) ).r - 0.5 ) * 3.0 + ( texture2D( nz, vec2( p.x * 0.12 + 0.3, t * 0.008 ) ).g - 0.5 ) * 1.1, w = ed + 0.38 * sw - p.y;
    // arena: relieve suave iluminado por el sol
    vec2 e = L.xz * 0.06; float g1 = texture2D( nz, p * 0.17 ).g, g2 = texture2D( nz, p * 0.52 + 0.37 ).g, g3 = texture2D( nz, p * 1.6 + 0.11 ).b;
    float up = ( texture2D( nz, ( p + e ) * 0.17 ).g - g1 ) * 1.5 + ( texture2D( nz, ( p + e ) * 0.52 + 0.37 ).g - g2 ) * 0.55 + ( texture2D( nz, ( p + e * 0.4 ) * 1.6 + 0.11 ).b - g3 ) * 0.22;
    float li = clamp( 0.66 - up * 3.4, 0.0, 1.0 ); vec3 col = mix( vec3( 0.7, 0.52, 0.4 ), vec3( 0.955, 0.8, 0.645 ), smoothstep( 0.05, 0.8, li ) ) * ( 0.94 + 0.12 * g1 );
    float nearK = clamp( 1.0 - D / 9.0, 0.0, 1.0 ); col *= 1.0 + ( texture2D( nz, p * 1.9 ).a - 0.5 ) * 0.22 * nearK;
    // sombras fijas (palmeras y objetos) y la de Fia y la pelota
    vec2 q = ( p - vec2( ${REG[0].toFixed(2)}, ${REG[1].toFixed(2)} ) ) / ${REG[2].toFixed(2)}; float s = 0.0;
    if ( q.x > 0.0 && q.x < 1.0 && q.y > 0.0 && q.y < 1.0 ) s = texture2D( sh, q ).r;
    vec2 a = p - who.xy, b = p - who.zw; int k0 = dot( a, a ) < 7.0 ? 0 : ${NC - 1};
    if ( k0 == 0 || dot( b, b ) < 0.8 ) { float f = 0.0, hh; for ( int k = 0; k < ${NC}; k ++ ) { if ( k < k0 ) continue; float d = cap( P, cA[ k ].xyz, cB[ k ].xyz, cA[ k ].w, hh ), so = 0.008 + 0.022 * max( hh, 0.0 ); if ( hh > - 0.05 ) f = max( f, 1.0 - smoothstep( - so, so, d ) ); } s = max( s, f ); }
    col *= mix( vec3( 1.0 ), vec3( 0.57, 0.55, 0.69 ), s );
    // arena mojada
    float wet = smoothstep( - 1.7, - 0.15, w ); col = mix( col, col * vec3( 0.62, 0.6, 0.62 ) + vec3( 0.03, 0.08, 0.12 ), wet );
    // mar
    if ( w > - 0.05 ) {
      float d = max( w, 0.0 ); vec3 c = mix( vec3( 0.2, 0.74, 0.8 ), vec3( 0.028, 0.45, 0.88 ), smoothstep( 0.4, 6.0, d ) ); c = mix( c, vec3( 0.012, 0.2, 0.72 ), smoothstep( 5.0, 60.0, d ) );
      float v1 = texture2D( nz, vec2( p.x * 0.045, p.y * 0.15 + t * 0.022 ) ).g, v2 = texture2D( nz, vec2( p.x * 0.1 + t * 0.004, p.y * 0.36 + t * 0.045 ) ).b, v3 = texture2D( nz, vec2( p.x * 0.27 - t * 0.006, p.y * 0.95 + t * 0.075 ) ).b, v = v1 * 0.42 + v2 * 0.34 + v3 * 0.24;
      c *= 0.72 + 0.56 * smoothstep( 0.36, 0.64, v ); c = mix( c, vec3( 0.36, 0.84, 1.0 ), smoothstep( 0.545, 0.62, v ) * 0.6 * ( 1.0 - 0.5 * smoothstep( 20.0, 70.0, d ) ) );
      // crestas de espuma que llegan a la orilla
      float ph = p.y * 0.95 + t * 0.42 + ( v1 - 0.5 ) * 7.0, cr = smoothstep( 0.9, 1.0, sin( ph ) ) * smoothstep( 0.47, 0.6, v2 + 0.12 * ( 1.0 - smoothstep( 1.0, 9.0, d ) ) ) * ( 1.0 - smoothstep( 16.0, 60.0, d ) ) * smoothstep( 0.8, 1.8, d );
      float la = texture2D( nz, p * 0.5 + vec2( 0.0, t * 0.015 ) ).b * 0.6 + texture2D( nz, p * 1.25 ).b * 0.4, rim = 1.0 - smoothstep( 0.0, 0.16, d ), fo = max( rim, ( 1.0 - smoothstep( 0.25, 1.5, d ) ) * smoothstep( 0.47, 0.56, la ) );
      float w2 = ed + 0.38 * sin( t * 0.6 + 2.1 + sin( p.x * 0.17 + 1.0 ) * 1.3 ) - p.y - 1.55; fo = max( fo, smoothstep( - 0.05, 0.05, w2 ) * ( 1.0 - smoothstep( 0.08, 0.9, w2 ) ) * smoothstep( 0.4, 0.52, la + 0.12 * ( 1.0 - smoothstep( 0.0, 0.3, w2 ) ) ) );
      c = mix( c, vec3( 0.93, 0.98, 1.0 ), clamp( max( cr * 0.9, fo ), 0.0, 1.0 ) ); float gl = smoothstep( 0.66, 0.72, v3 ) * smoothstep( 0.5, 0.6, v2 ); c += gl * 0.5 * ( 1.0 - smoothstep( 10.0, 50.0, d ) );
      col = mix( col, c, clamp( smoothstep( - 0.05, 0.5, w ) * 0.75 + smoothstep( 0.3, 1.8, w ) * 0.25 + fo * 0.5, 0.0, 1.0 ) );
    }
    col = mix( col, haze, 1.0 - exp( - max( D - 14.0, 0.0 ) / ( w > 0.0 ? 210.0 : 60.0 ) ) );
    gl_FragColor = vec4( min( col, vec3( 1.0 ) ), 1.0 );
  }
`;
const SKY_FRAG = /* glsl */ `
  uniform vec3 L; varying vec3 dir;
  void main() {
    vec3 d = normalize( dir ); float e = d.y; vec3 c = mix( vec3( 0.42, 0.72, 0.95 ), vec3( 0.075, 0.36, 0.96 ), smoothstep( - 0.01, 0.15, e ) ); c = mix( c, vec3( 0.022, 0.205, 0.86 ), smoothstep( 0.1, 0.34, e ) ); c = mix( c, vec3( 0.008, 0.11, 0.6 ), smoothstep( 0.35, 0.95, e ) );
    c = mix( vec3( 0.02, 0.2, 0.66 ), c, smoothstep( - 0.004, 0.001, e ) ); float s = max( dot( d, L ), 0.0 ); c += vec3( 1.0, 0.86, 0.6 ) * ( pow( s, 900.0 ) * 1.2 + pow( s, 30.0 ) * 0.16 ); gl_FragColor = vec4( c, 1.0 );
  }
`;
// objetos: hojas que se mecen, y lo que queda entre la cámara y Fia se difumina para no taparla
const PROP_VERT = /* glsl */ `
  attribute vec2 sway; uniform float t; varying vec3 vC; varying vec2 vU; varying vec3 vP; attribute vec3 color;
  void main() { vec4 w = modelMatrix * vec4( position, 1.0 ); float k = sway.x, f = sway.y; w.xyz += vec3( sin( t * 1.15 + f ) * 0.075, sin( t * 1.7 + f * 1.9 ) * 0.055, cos( t * 0.95 + f ) * 0.05 ) * k; vP = w.xyz; vC = color; vU = uv; gl_Position = projectionMatrix * viewMatrix * w; }
`;
const PROP_FRAG = /* glsl */ `
  uniform sampler2D map; uniform vec4 who; varying vec3 vC; varying vec2 vU; varying vec3 vP;
  void main() {
    vec3 ax = vec3( who.x, 0.95, who.y ) - cameraPosition; float D = length( ax ); ax /= D; vec3 d = vP - cameraPosition; float s = dot( d, ax );
    if ( s < D - 0.55 ) { float l = length( d - ax * s ), k = smoothstep( 0.35, 0.8, l / ( 0.35 + 0.85 * clamp( s / D, 0.0, 1.0 ) ) ); if ( k < 0.98 && k < fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) ) ) discard; }
    gl_FragColor = vec4( min( texture2D( map, vU ).rgb * vC, vec3( 1.0 ) ), 1.0 );
  }
`;

// Dónde va cada cosa [x, y, z, giro…]: 'narrow' = pantalla vertical, 'wide' = horizontal
const LAYOUT = {
  narrow: {
    kiosk: [-1.63, 0, -6.1, 0.98], stool: [-0.95, 0, -4.5, 0.5], board: [-1.06, -0.12, -3.5, 0.35, -0.1, 0.05], lounger: [0.92, 0, -5.5, 1.0], parasol: [1.72, 0, -6.1, 0.2, 0.05, -0.08], ball: [0.6, -1.9, -0.75],
    palms: [[[-2.7, -0.05, -8.3], [-1.35, 3.25, -8.0], 3, 2.0, 17], [[-5.4, -0.05, 3.3], [-4.35, 4.5, 2.5], 8, 2.2, 15]], plants: [[-0.98, -1.5, 0.62, 51, 13], [-1.5, -2.3, 0.6, 52, 11], [2.2, -6.6, 0.6, 53, 11], [-2.9, -3.6, 0.9, 54, 13]],
    blocks: [[-1.63, -6.1, 1.35], [-1.06, -3.5, 0.32], [-0.95, -4.5, 0.25], [0.95, -5.5, 0.95], [-0.98, -1.5, 0.15]],
  },
  wide: {
    kiosk: [-2.55, 0, -4.9, 0.62], stool: [-1.35, 0, -3.75, 0.5], board: [-1.75, -0.12, -1.95, 0.3, -0.1, 0.05], lounger: [1.9, 0, -4.3, 0.42], parasol: [2.75, 0, -5.1, 0.2, 0.05, -0.08], ball: [1.05, -1.15, -0.95],
    palms: [[[-3.9, -0.05, -7.2], [-2.6, 3.7, -6.9], 3, 2.2, 17], [[-5.4, -0.05, 3.3], [-4.35, 4.5, 2.5], 8, 2.2, 15]], plants: [[-2.1, -1.35, 0.75, 51, 13], [-2.55, -1.9, 0.6, 52, 11], [3.9, -5.9, 0.7, 53, 11], [-4.5, -3.6, 0.9, 54, 13]],
    blocks: [[-2.55, -4.9, 1.35], [-1.75, -1.95, 0.32], [-1.35, -3.75, 0.25], [1.9, -4.3, 0.95], [-2.1, -1.35, 0.2]],
  },
};
// palmeras del fondo de la playa (detrás de la cámara)
const PALMS = [[[4.6, -0.05, 4.8], [3.9, 4.9, 4.1], 15, 2.3, 15], [[7.6, 0, 9.5], [8.6, 5.4, 9], 21, 2.4, 13], [[-2.8, 0, 11.5], [-3.8, 5.8, 11.2], 27, 2.5, 13], [[-10.5, 0, 6.5], [-9.6, 5.2, 6.1], 33, 2.4, 13], [[2.4, 0, 13], [3.1, 6.2, 12.6], 39, 2.6, 13]];

export class Beach {
  constructor(narrow = false) {
    const G = (this.group = new THREE.Group()); this.u = { t: { value: 0 }, L: { value: SUN }, who: { value: new THREE.Vector4() }, haze: { value: new THREE.Color(0.16, 0.5, 0.93) } };
    // cielo (siempre alrededor de la cámara)
    const sky = (this.sky = new THREE.Mesh(new THREE.SphereGeometry(100, 32, 24), new THREE.ShaderMaterial({ uniforms: { L: this.u.L }, side: THREE.BackSide, depthWrite: false, depthTest: false, vertexShader: 'varying vec3 dir; void main() { dir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 ); }', fragmentShader: SKY_FRAG }))); sky.renderOrder = -10; sky.frustumCulled = false; G.add(sky);
    // nubes: [azimut, altura, ancho] en grados · 0 = detrás de Fia, 90 = a la derecha
    const P = [], U = [], I = [], cl = [[11, 3.2, 15, 0], [-13, 2.2, 13, 1], [2.5, 1.3, 6, 3], [27, 1.6, 10, 2], [20, 12, 7, 3], [-6, 10.5, 5, 3], [-32, 2, 18, 0], [48, 3, 20, 1], [70, 2, 16, 2], [-55, 3, 15, 2], [-85, 4, 24, 0], [100, 4, 22, 0], [135, 5, 24, 1], [170, 6, 28, 0], [-150, 5, 22, 1], [-118, 7, 16, 2], [60, 18, 14, 2], [-45, 20, 15, 3], [155, 22, 18, 3]];
    for (const [az, el, wd, c] of cl) { const w = (wd * Math.PI) / 360, a = (az * Math.PI) / 180, h = w * 1.0, y0 = (el * Math.PI) / 180, b = P.length / 3; for (const [u, v] of [[0, 0], [1, 0], [1, 1], [0, 1]]) { const A = a + (u - 0.5) * 2 * w; P.push(Math.sin(A) * 90, Math.tan(y0 - h * 0.18 + v * h) * 90, -Math.cos(A) * 90); U.push(((c % 2) + u) / 2, 1 - ((c >> 1) + 1 - v) / 2); } I.push(b, b + 1, b + 2, b, b + 2, b + 3); }
    const cg = new THREE.BufferGeometry(); cg.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); cg.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); cg.setIndex(I);
    this.clouds = new THREE.Mesh(cg, new THREE.MeshBasicMaterial({ map: cloudTex(), blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, depthWrite: false, depthTest: false })); this.clouds.renderOrder = -9; this.clouds.frustumCulled = false; G.add(this.clouds);

    { // palmeral: arco del lado de tierra, más bajo hacia los extremos (donde la costa se aleja)
      const P = [], U = [], I = [], N = 40; for (let i = 0; i <= N; i++) { const t = i / N, a = (0.53 + 0.94 * t) * Math.PI, h = 8.5 * Math.min(1, 0.12 + 3 * Math.min(t, 1 - t)); P.push(Math.sin(a) * 75, -0.4, -Math.cos(a) * 75, Math.sin(a) * 75, h, -Math.cos(a) * 75); U.push(t * 7, 0, t * 7, 1); if (i) { const q = i * 2; I.push(q - 2, q, q - 1, q - 1, q, q + 1); } }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setIndex(I); const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ map: groveTex(), alphaTest: 0.4, side: THREE.DoubleSide, color: 0xd9ecff })); m.frustumCulled = false; G.add(m);
    }
    this.map = atlas(); const pm = (this.propMat = new THREE.ShaderMaterial({ uniforms: { t: this.u.t, who: this.u.who, map: { value: this.map } }, vertexShader: PROP_VERT, fragmentShader: PROP_FRAG, side: THREE.DoubleSide }));
    this.props = new THREE.Mesh(new THREE.BufferGeometry(), pm); this.props.frustumCulled = false; G.add(this.props);
    // pelota
    const bg = new THREE.SphereGeometry(0.2, 28, 18), uv = bg.attributes.uv; for (let i = 0; i < uv.count; i++) { const [a, b] = uvOf(CELL.ball, uv.getX(i), uv.getY(i)); uv.setXY(i, a, b); }
    this.ball = new THREE.Mesh(bg, new THREE.ShaderMaterial({ uniforms: { map: { value: this.map }, L: this.u.L }, vertexShader: 'varying vec2 vU; varying vec3 vN; void main() { vU = uv; vN = normalize( mat3( modelMatrix ) * normal ); gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 ); }', fragmentShader: `uniform sampler2D map; uniform vec3 L; varying vec2 vU; varying vec3 vN; void main() { vec3 n = normalize( vN ); float d = smoothstep( - 0.1, 0.35, dot( n, L ) ), s = pow( max( dot( n, normalize( L + vec3( 0.0, 0.2, 1.0 ) ) ), 0.0 ), 60.0 ); gl_FragColor = vec4( min( texture2D( map, vU ).rgb * mix( vec3( 0.5, 0.6, 0.8 ), vec3( 1.05, 1.0, 0.94 ), d ) + s * 0.5, vec3( 1.0 ) ), 1.0 ); }` }));
    G.add(this.ball);

    // suelo: arena y mar
    this.cA = Array.from({ length: NC }, () => new THREE.Vector4(0, -9, 0, 0)); this.cB = Array.from({ length: NC }, () => new THREE.Vector4());
    const gg = new THREE.CircleGeometry(400, 48); gg.rotateX(-Math.PI / 2);
    this.ground = new THREE.Mesh(gg, new THREE.ShaderMaterial({ uniforms: { ...this.u, nz: { value: noiseTex() }, sh: { value: null }, cA: { value: this.cA }, cB: { value: this.cB } }, vertexShader: 'varying vec3 P; void main() { vec4 w = modelMatrix * vec4( position, 1.0 ); P = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }', fragmentShader: GROUND_FRAG })); this.ground.renderOrder = -5; this.ground.frustumCulled = false; G.add(this.ground);
    this.layout(narrow);
  }

  /** Coloca los objetos. narrow: pantalla vertical (teléfono): todo más junto para que se vea a los lados de Fia. */
  layout(narrow) {
    if (this.narrow === narrow) return; this.narrow = narrow; const M = new Mesher(), N = narrow, R = rng(71), T = LAYOUT[N ? 'narrow' : 'wide'];
    kiosk(M, mat(...T.kiosk)); stool(M, mat(...T.stool)); board(M, mat(...T.board)); lounger(M, mat(...T.lounger)); parasol(M, mat(...T.parasol));
    for (const [a, b, seed, len, fronds] of [...T.palms, ...PALMS]) palm(M, V(...a), V(...b), seed, { len, fronds });
    for (const [x, z, size, seed, n] of T.plants) plant(M, x, z, size, seed, n);
    for (let i = 0; i < 34; i++) { const a = (-0.62 + 1.24 * (i / 33)) * Math.PI, r = 11.5 + R() * 3.5; plant(M, Math.sin(a) * r, Math.cos(a) * r * 0.95 + 0.5, 1.3 + R() * 1.1, 100 + i, 12); } // seto del fondo de la playa
    this.blocks = [...T.blocks, [-5.4, 3.3, 0.3], [4.6, 4.8, 0.3]]; // [x, z, radio] de lo que Fia rodea al caminar
    const g = M.geometry(), u = this.ground.material.uniforms.sh; this.props.geometry.dispose(); this.props.geometry = g; this.tris = M.I.length / 3; u.value && u.value.dispose(); u.value = this._shadows(g);
    this.b = { x: T.ball[0], z: T.ball[1], vx: 0, vz: 0 }; this.ball.position.set(T.ball[0], 0.198, T.ball[1]); this.ball.rotation.set(0.15, T.ball[2], 0.25);
  }

  /** Sombras fijas: cada triángulo de los objetos se proyecta sobre la arena en la dirección del sol. */
  _shadows(g, S = 1024) {
    const cv = document.createElement('canvas'); cv.width = cv.height = S; const c = cv.getContext('2d'), k = S / REG[2], P = g.attributes.position.array, I = g.index.array, sx = SUN.x / SUN.y, sz = SUN.z / SUN.y; c.fillStyle = '#000'; c.fillRect(0, 0, S, S); c.fillStyle = c.strokeStyle = '#fff'; c.lineWidth = 0.8;
    const pr = (i) => [(P[i * 3] - P[i * 3 + 1] * sx - REG[0]) * k, (P[i * 3 + 2] - P[i * 3 + 1] * sz - REG[1]) * k]; c.beginPath();
    for (let i = 0; i < I.length; i += 3) { const a = pr(I[i]), b = pr(I[i + 1]), d = pr(I[i + 2]); if (Math.max(a[0], b[0], d[0]) < 0 || Math.min(a[0], b[0], d[0]) > S || Math.max(a[1], b[1], d[1]) < 0 || Math.min(a[1], b[1], d[1]) > S) continue; const f = (b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0]) > 0; c.moveTo(...a); if (f) { c.lineTo(...b); c.lineTo(...d); } else { c.lineTo(...d); c.lineTo(...b); } c.closePath(); if (i % 3000 === 0) { c.fill(); c.beginPath(); } }
    c.fill(); const t = new THREE.CanvasTexture(cv); t.flipY = false; t.anisotropy = 4; return t;
  }

  /** Huesos de Fia que dan sombra: [hueso, hueso, radio]. */
  setBody(vrm) {
    const b = (n) => vrm.humanoid.getRawBoneNode(n); this.sh = [['hips', 'chest', 0.115], ['chest', 'neck', 0.1], ['leftShoulder', 'rightShoulder', 0.07], ['head', 'head', 0.165]]; for (const s of ['left', 'right']) this.sh.push([s + 'UpperArm', s + 'LowerArm', 0.045], [s + 'LowerArm', s + 'MiddleProximal', 0.036], [s + 'UpperLeg', s + 'LowerLeg', 0.082], [s + 'LowerLeg', s + 'Foot', 0.05], [s + 'Foot', s + 'Toes', 0.036]);
    this.sh = this.sh.slice(0, NC - 2).map(([a, c, r]) => ({ a: b(a), b: b(c), r, up: a === 'head' ? 0.11 : 0 })); this.feet = [b('leftFoot'), b('rightFoot')];
  }

  update(dt, t, camera, seat) {
    this.u.t.value = t; this.sky.position.copy(camera.position); this.clouds.position.copy(camera.position); this.clouds.rotation.y = -t * 0.0012; if (!this.sh) return;
    this.sh.forEach((s, i) => { _p.setFromMatrixPosition(s.a.matrixWorld); _n.setFromMatrixPosition(s.b.matrixWorld); if (s.up) { _p.y += s.up; _n.y += s.up; } this.cA[i].set(_p.x, _p.y, _p.z, s.r); this.cB[i].set(_n.x - _p.x, _n.y - _p.y, _n.z - _p.z, 0); });
    if (seat) { this.cA[NC - 2].set(seat.x - seat.c * 0.06, seat.y * 0.5, seat.z + seat.n * 0.06, 0.19); this.cB[NC - 2].set(seat.c * 0.12, 0, -seat.n * 0.12, 0); } else this.cA[NC - 2].set(0, -9, 0, 0);
    const w = this.u.who.value, b = this.b; w.x = this.cA[0].x; w.y = this.cA[0].z;
    // la pelota rueda si Fia la toca con el pie
    for (const f of this.feet) { _p.setFromMatrixPosition(f.matrixWorld); const dx = b.x - _p.x, dz = b.z - _p.z, d = Math.hypot(dx, dz); if (d < 0.33 && _p.y < 0.4) { const v = 1.5 + 1.4 * Math.random(); b.vx = (dx / d) * v; b.vz = (dz / d) * v; } }
    if (b.vx || b.vz) {
      const f = Math.exp(-dt * 0.9), mx = b.vx * dt, mz = b.vz * dt, m = Math.hypot(mx, mz); b.x += mx; b.z += mz; b.vx *= f; b.vz *= f; if (Math.hypot(b.vx, b.vz) < 0.04) b.vx = b.vz = 0; if (b.z < SHORE + 1.2) b.vz = Math.abs(b.vz); if (Math.hypot(b.x, b.z) > 7) { b.vx = -b.x * 0.2; b.vz = -b.z * 0.2; }
      for (const [x, z, r] of this.blocks) { const dx = b.x - x, dz = b.z - z, d = Math.hypot(dx, dz), R = r + 0.2; if (d < R) { b.x = x + (dx / d) * R; b.z = z + (dz / d) * R; const v = (b.vx * dx + b.vz * dz) / d; if (v < 0) { b.vx -= (1.6 * v * dx) / d; b.vz -= (1.6 * v * dz) / d; } } }
      if (m > 0) this.ball.quaternion.premultiply(_q.setFromAxisAngle(_p.set(mz / m, 0, -mx / m), m / 0.2)); this.ball.position.set(b.x, 0.198, b.z);
    }
    w.z = b.x; w.w = b.z; this.cA[NC - 1].set(b.x, 0.198, b.z, 0.2); this.cB[NC - 1].set(0, 0.001, 0, 0);
  }

  /** Fia rodea los objetos y no se mete al mar: desvía la dirección en que quiere caminar (null = hasta aquí). */
  steer(p, w) {
    let x = w.x, z = w.z; const cl = (v) => Math.min(1, Math.max(0, v));
    for (const [bx, bz, r] of this.blocks) {
      const dx = p.x - bx, dz = p.z - bz, d = Math.hypot(dx, dz) || 1e-6, nx = dx / d, nz = dz / d, R = r + 0.24, k = cl((R + 0.35 - d) / 0.35), into = -(x * nx + z * nz); if (!k || into <= 0) continue;
      const sd = nx * z - nz * x < 0 ? -1 : 1, l = Math.hypot(x, z); x += (-nz * sd * l - x) * k + nx * cl((R - d) * 5); z += (nx * sd * l - z) * k + nz * cl((R - d) * 5);
    }
    const edge = (v, o, a, b) => v < 0 ? v * cl((o - a) / 0.3) : v * cl((b - o) / 0.3); x = edge(x, p.x, -7, 7); z = edge(z, p.z, SHORE + 0.9, 3.4);
    const l = Math.hypot(x, z); return l < 0.3 ? null : { x: x / l, z: z / l };
  }
}
