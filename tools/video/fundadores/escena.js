// Escena del video de fundadores. Cada parte del guion tiene su función: recibe el segundo de esa escena y deja listo el cuadro.
import * as THREE from 'three';
import { createFia, GESTURES, EXPRESSIONS } from '../../../fia3d/src/avatar.js';
import MAPA from './mapa.json';

const FPS = 30, W = 540, H = 960, PULSO = 0.6, D = Math.PI / 180, V3 = THREE.Vector3;
const $ = (s) => document.querySelector(s), cl = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), lerp = (a, b, u) => a + (b - a) * u;
const E = {
  s: (u) => { u = cl(u); return u * u * (3 - 2 * u); }, l: (u) => cl(u), out: (u) => 1 - (1 - cl(u)) ** 3, in: (u) => cl(u) ** 3,
  expo: (u) => (u >= 1 ? 1 : 1 - 2 ** (-10 * cl(u))), back: (u, k = 2.1) => { u = cl(u) - 1; return 1 + u * u * ((k + 1) * u + k); }, io: (u) => { u = cl(u); return u < 0.5 ? 4 * u ** 3 : 1 - (-2 * u + 2) ** 3 / 2; },
};
const pr = (t, a, b) => cl((t - a) / (b - a)), rnd = (n) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
/** Valores por momentos: [[segundo, {x: 1…}], [segundo, {…}, 'curva']…]. */
function kf(t, K) { let i = K.length - 1; while (i > 0 && t < K[i][0]) i--; const a = K[i], b = K[i + 1]; if (!b) return { ...a[1] }; const u = E[b[2] || 's']((t - a[0]) / (b[0] - a[0])), o = {}; for (const k in a[1]) o[k] = lerp(a[1][k], b[1][k] ?? a[1][k], u); return o; }

// ------------------------------------------------------------------ Fia
GESTURES.teBusco = [[0, 'te_busco'], [1.4, 'te_busco']]; EXPRESSIONS.sonrisa = { smileSoft: 1, fiaHappy: 0.16 };
const fia = await createFia($('#c'), { base: '/fia3d/', manual: true, outfit: 'beach', scene: 'beach', stage: { adaptive: false, maxPixelRatio: 2 } });
await fia._load('uniform'); const stage = fia.stage, scene = stage.scene, cam = stage.camera, body = fia.anim.body; stage.freeLights = true; window.fia = fia;
{ // "te busco a ti": brazo derecho hacia la cámara con el índice extendido y la otra mano en la cadera
  const P = fia.anim.poses, q = (x, y, z) => new THREE.Quaternion().setFromEuler(new THREE.Euler(x * D, y * D, z * D, 'YXZ')).toArray(), n = { ...P.idle };
  for (const [b, v] of Object.entries(P.point)) { const m = b.match(/^left(Index|Middle|Ring|Little|Thumb)(.*)$/); if (m) n['right' + m[1] + m[2]] = [v[0], -v[1], -v[2], v[3]]; }
  for (const f of ['Proximal', 'Intermediate', 'Distal']) n['rightIndex' + f] = [0, 0, 0, 1];
  n.rightShoulder = q(0, 12, 0); n.rightUpperArm = q(0, 74, 2); n.rightLowerArm = q(0, 5, -14); n.rightHand = q(0, 8, -6); n.leftUpperArm = q(8, 22, -52); n.leftLowerArm = q(0, -104, 0); n.leftHand = q(0, -10, -28); P.te_busco = n;
}

/** Cámara: centro (x, y, z), alto visible h (m), giro, altura y ladeo en grados. */
let golpe = 0; const _d = new V3();
function camara(c, T) {
  const fov = c.fov ?? 28, d = c.h / 2 / Math.tan(fov * D / 2), a = (c.yaw || 0) * D, p = (c.pitch ?? 3) * D, k = c.quieta ? 0 : 1;
  const tg = new V3((c.x || 0) + k * 0.006 * Math.sin(T * 1.3) + golpe * 0.02 * Math.sin(T * 97), c.y + k * 0.005 * Math.sin(T * 1.7 + 1) + golpe * 0.024 * Math.sin(T * 113 + 2), c.z || 0);
  _d.set(Math.sin(a) * Math.cos(p), Math.sin(p), Math.cos(a) * Math.cos(p)).multiplyScalar(d).add(tg);
  const r = ((c.roll || 0) + golpe * 1.6 * Math.sin(T * 89)) * D; cam.up.set(Math.sin(r) * Math.cos(a), Math.cos(r), -Math.sin(r) * Math.sin(a)); stage.setCamera(_d, tg, fov);
}

// ------------------------------------------------------------------ texturas y objetos
const lienzo = (w, h, f) => { const c = document.createElement('canvas'); c.width = w; c.height = h; f(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
const rr = (g, x, y, w, h, r) => { g.beginPath(); g.roundRect(x, y, w, h, r); };
const X3 = {}; const nuevo = (k, o) => { o.visible = false; scene.add(o); return (X3[k] = o); }, ver = (...k) => k.forEach((n) => { X3[n].visible = true; });

// pantallas: se cargan antes de empezar; en la memoria de video solo las últimas
const FOTOS = {}, TX = new Map();
async function fotos(l) { await Promise.all(l.map(async ([k, n]) => { FOTOS[k] = await Promise.all(Array.from({ length: n }, (_, i) => fetch(`/tools/video/out/fundadores/app/${k}/${String(i).padStart(3, '0')}.jpg`).then((r) => r.blob()).then(createImageBitmap))); })); }
function pantalla(k, i) {
  const l = FOTOS[k]; i = cl(Math.round(i), 0, l.length - 1); const id = k + i; let t = TX.get(id);
  if (!t) { t = new THREE.Texture(l[i]); t.colorSpace = THREE.SRGBColorSpace; t.minFilter = t.magFilter = THREE.LinearFilter; t.generateMipmaps = false; t.flipY = false; t.needsUpdate = true; if (TX.size > 14) { const [a, b] = TX.entries().next().value; b.dispose(); TX.delete(a); } } else TX.delete(id);
  TX.set(id, t); return t;
}
const SDF = 'float sdRB(vec2 p, vec2 b, float r){ vec2 q = abs(p) - b + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }', VS = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }', ASP = 390 / 844;
/** Teléfono con borde de luz (alto = 1). por(k, i): pantalla; mezcla(a, b, u): funde dos. */
const dorso = lienzo(390, 844, (g, w, h) => { const l = g.createLinearGradient(0, 0, w, h); l.addColorStop(0, '#16387f'); l.addColorStop(1, '#081538'); g.fillStyle = l; g.fillRect(0, 0, w, h); rr(g, w / 2 - 70, h / 2 - 70, 140, 140, 36); g.strokeStyle = '#4fb0ff'; g.lineWidth = 7; g.stroke(); g.fillStyle = '#eaf6ff'; g.font = '900 86px Inter'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('Fi', w / 2, h / 2 + 4); });
function telefono() {
  const G = new THREE.Group(), u = { mapA: { value: dorso }, mapB: { value: dorso }, mz: { value: 1 }, op: { value: 1 }, br: { value: 0 } }, ub = { op: u.op, t: { value: 0 } };
  const cara = (un, flip) => new THREE.ShaderMaterial({ transparent: true, uniforms: un, vertexShader: VS, fragmentShader: `${SDF} uniform sampler2D mapA, mapB; uniform float mz, op, br; varying vec2 vUv;
    void main(){ const float A = ${ASP.toFixed(5)}; vec2 p = (vUv - 0.5) * vec2(A, 1.0); float d = sdRB(p, vec2(A * 0.5, 0.5), 0.052), fw = fwidth(d), a = 1.0 - smoothstep(-fw, fw, d);
      vec2 uv = vec2(vUv.x, ${flip ? 'vUv.y' : '1.0 - vUv.y'}); vec3 c = mix(texture2D(mapA, uv).rgb, texture2D(mapB, uv).rgb, mz); float di = sdRB(p - vec2(0.0, 0.476), vec2(0.06, 0.0125), 0.0125); ${flip ? '' : 'c = mix(c, vec3(0.0), 1.0 - smoothstep(-fw, fw, di));'}
      c += smoothstep(0.16, 0.0, abs(vUv.x * 0.5 + vUv.y - br)) * 0.1; gl_FragColor = vec4(c, a * op); }` });
  const marco = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: ub, vertexShader: VS, fragmentShader: `${SDF} uniform float op, t; varying vec2 vUv;
    void main(){ const float A = ${ASP.toFixed(5)}; vec2 p = (vUv - 0.5) * vec2(A, 1.0) * 1.24; float d = sdRB(p, vec2(A * 0.5 + 0.02, 0.52), 0.072), fw = fwidth(d), i = 1.0 - smoothstep(-fw, fw, d); vec3 col = mix(vec3(0.012, 0.03, 0.085), vec3(0.03, 0.07, 0.17), vUv.y) * i;
      float rim = exp(-abs(d) / 0.0042) * 1.9, halo = exp(-max(d, 0.0) / 0.05) * 0.24 * (1.0 - i); col += vec3(0.2, 0.58, 1.0) * (rim + halo); gl_FragColor = vec4(col, clamp(i + rim + halo, 0.0, 1.0) * op); }` });
  const a = new THREE.Mesh(new THREE.PlaneGeometry(ASP, 1), cara(u)), z = new THREE.Mesh(new THREE.PlaneGeometry(ASP, 1), cara({ mapA: { value: dorso }, mapB: { value: dorso }, mz: { value: 1 }, op: u.op, br: { value: 0 } }, true)), m = new THREE.Mesh(new THREE.PlaneGeometry(ASP * 1.24, 1.24), marco);
  a.position.z = 0.006; z.position.z = -0.006; z.rotation.y = Math.PI; m.renderOrder = 1; a.renderOrder = z.renderOrder = 2; G.add(m, a, z);
  G.por = (k, i) => { u.mapB.value = pantalla(k, i); u.mz.value = 1; }; G.mezcla = (A, B, x) => { u.mapA.value = A; u.mapB.value = B; u.mz.value = x; }; G.op = (v) => { u.op.value = v; }; G.brillo = (v) => { u.br.value = v; }; return G;
}
nuevo('tel', telefono()); for (const k of ['f0', 'f1', 'f2']) nuevo(k, telefono());

// rayos detrás de Fia (azules o dorados)
const rayU = { t: { value: 0 }, op: { value: 1 }, c: { value: new THREE.Color(0.25, 0.62, 1) }, n: { value: 13 } };
nuevo('rayos', new THREE.Mesh(new THREE.PlaneGeometry(6, 6), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: rayU, vertexShader: VS, fragmentShader: `uniform float t, op, n; uniform vec3 c; varying vec2 vUv;
  void main(){ vec2 p = (vUv - 0.5) * 2.0; float r = length(p), a = atan(p.y, p.x), s = smoothstep(-0.12, 0.12, sin(a * n + t * 0.55)); float f = exp(-r * 2.7); gl_FragColor = vec4(c, op * (s * 0.62 * f + 0.6 * exp(-r * r * 14.0)) * smoothstep(1.0, 0.7, r)); }` }))).position.set(0, 1.3, -1.5);

// monedas "RD$"
const oro = lienzo(256, 256, (g) => { const r = g.createRadialGradient(96, 84, 6, 128, 128, 132); r.addColorStop(0, '#fffbe0'); r.addColorStop(0.22, '#ffe36e'); r.addColorStop(0.6, '#f5ad1c'); r.addColorStop(0.86, '#b06a08'); r.addColorStop(1, '#ffd45a'); g.fillStyle = r; g.fillRect(0, 0, 256, 256); });
const moneda = lienzo(256, 256, (g) => { g.fillStyle = '#ffd34a'; g.fillRect(0, 0, 256, 256); g.strokeStyle = '#b87708'; g.lineWidth = 11; g.beginPath(); g.arc(128, 128, 103, 0, 7); g.stroke(); g.strokeStyle = '#fff2b4'; g.lineWidth = 5; g.beginPath(); g.arc(128, 128, 112, 0, 7); g.stroke(); g.font = '900 96px BC'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = '#9a5f04'; g.fillText('RD$', 126, 138); g.fillStyle = '#fff4c0'; g.fillText('RD$', 122, 133); });
{ const lado = new THREE.MeshMatcapMaterial({ matcap: oro }), cara = new THREE.MeshMatcapMaterial({ matcap: oro, map: moneda }); cara.color.setScalar(1.25); const g = new THREE.CylinderGeometry(0.062, 0.062, 0.014, 36); g.rotateX(Math.PI / 2); const m = nuevo('monedas', new THREE.InstancedMesh(g, [lado, cara, cara], 26)); m.frustumCulled = false; }
const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _e = new THREE.Euler(), _p = new V3(), _s = new V3(), _c = new THREE.Color();
function monedas(t) { // salen de sus manos hacia arriba y caen (cámara lenta)
  const m = X3.monedas; m.visible = true; for (let i = 0; i < m.count; i++) { const r = (k) => rnd(i * 13 + k), a = r(1) * 6.283, v = 0.5 + 1.05 * r(2), x = t + 0.42 * r(3); _p.set((r(4) < 0.5 ? -1 : 1) * (0.23 + Math.abs(Math.cos(a)) * v * x * 0.2), 1.06 + (1.25 + 1.0 * r(5)) * x - 1.05 * x * x, 0.12 + Math.sin(a) * v * x * 0.7);
    _q.setFromEuler(_e.set(x * (3 + 5 * r(6)), x * (4 + 6 * r(7)) + r(8) * 6, r(9) * 3)); _m.compose(_p, _q, _s.setScalar(0.75 + 0.6 * r(10))); m.setMatrixAt(i, _m); } m.instanceMatrix.needsUpdate = true; }

// confeti
{ const m = nuevo('confeti', new THREE.InstancedMesh(new THREE.PlaneGeometry(0.026, 0.044), new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }), 260)); m.frustumCulled = false; const C = ['#ffd23f', '#ffffff', '#3fb4ff', '#1f6fff', '#ff4b55', '#ffb81f']; for (let i = 0; i < m.count; i++) m.setColorAt(i, _c.set(C[i % C.length])); }
function confeti(t) { const m = X3.confeti; m.visible = t > 0; if (t <= 0) return; const k = 1.9, g = 1.5; for (let i = 0; i < m.count; i++) { const r = (j) => rnd(i * 17 + j), sd = i % 2 ? 1 : -1, a = (58 + 44 * r(1)) * D, v = 3.4 + 4.4 * r(2), vx = -sd * Math.cos(a) * v * 0.62, vy = Math.sin(a) * v, q = (1 - Math.exp(-k * t)) / k;
    _p.set(sd * 0.72 + vx * q + 0.05 * Math.sin(t * 3 + i), 0.55 + (vy + g / k) * q - (g / k) * t, -0.7 + 1.35 * r(3)); if (_p.y < 0.01) _p.y = 0.01; _q.setFromEuler(_e.set(t * (3 + 7 * r(4)) + i, t * (2 + 6 * r(5)), i)); _m.compose(_p, _q, _s.setScalar(_p.y <= 0.01 ? 0.001 : 1)); m.setMatrixAt(i, _m); } m.instanceMatrix.needsUpdate = true; }

// mapa de República Dominicana en el piso: contorno real, puntos de luz y una columna por cabecera de provincia
const LAT0 = 18.78, LON0 = -70.17, KX = Math.cos(18.8 * D), MK = 0.63, xz = (lo, la) => [(lo - LON0) * KX * MK, -(la - LAT0) * MK];
const CIU = [['Santo Domingo', 18.4861, -69.9312], ['Santiago', 19.4517, -70.697], ['La Vega', 19.2221, -70.5296], ['San Pedro', 18.4539, -69.3086], ['La Romana', 18.4273, -68.9728], ['Puerto Plata', 19.7934, -70.6884], ['San Cristóbal', 18.4167, -70.1], ['Barahona', 18.2085, -71.1008], ['Higüey', 18.615, -68.708], ['San Francisco', 19.3008, -70.2526], ['San Juan', 18.8059, -71.2299], ['Samaná', 19.2056, -69.3369], ['Moca', 19.3935, -70.525], ['Baní', 18.2796, -70.3319], ['Monte Cristi', 19.8479, -71.65], ['Azua', 18.4532, -70.7349], ['Bonao', 18.9369, -70.4092], ['Mao', 19.5519, -71.0781], ['Dajabón', 19.5483, -71.7083], ['Nagua', 19.3832, -69.8474], ['Cotuí', 19.0528, -70.1494], ['Hato Mayor', 18.7667, -69.25], ['El Seibo', 18.7656, -69.0389], ['Monte Plata', 18.807, -69.785], ['Neiba', 18.4816, -71.4188], ['Jimaní', 18.4917, -71.85], ['Pedernales', 18.0384, -71.744], ['Elías Piña', 18.8766, -71.7076], ['Ocoa', 18.5466, -70.5063], ['Salcedo', 19.377, -70.4177], ['Sabaneta', 19.4779, -71.341]];
const MW = 3.0, MH = 2.1, mapU = { map: { value: null }, r: { value: 0 }, t: { value: 0 }, op: { value: 1 } };
mapU.map.value = lienzo(2048, Math.round(2048 * MH / MW), (g, w, h) => {
  const k = w / MW, f = ([lo, la]) => { const [x, z] = xz(lo, la); return [w / 2 + x * k, h / 2 + z * k]; }, via = () => { g.beginPath(); for (const p of MAPA) { p.forEach((q, i) => g[i ? 'lineTo' : 'moveTo'](...f(q))); g.closePath(); } };
  g.clearRect(0, 0, w, h); via(); g.save(); g.clip(); const l = g.createLinearGradient(0, 0, w, h); l.addColorStop(0, '#1450c8'); l.addColorStop(1, '#0b2f8c'); g.fillStyle = l; g.fillRect(0, 0, w, h);
  g.fillStyle = 'rgba(140,215,255,0.55)'; for (let y = 0, j = 0; y < h; y += 19, j++) for (let x = (j % 2) * 11; x < w; x += 22) { g.beginPath(); g.arc(x, y, 3.6, 0, 7); g.fill(); } g.restore();
  g.lineJoin = 'round'; g.shadowColor = '#39a7ff'; g.shadowBlur = 46; g.strokeStyle = '#7fd2ff'; g.lineWidth = 13; via(); g.stroke(); g.shadowBlur = 16; g.strokeStyle = '#f2fbff'; g.lineWidth = 5; via(); g.stroke(); });
{ const m = nuevo('mapa', new THREE.Mesh(new THREE.PlaneGeometry(MW, MH), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: mapU, vertexShader: VS, fragmentShader: `uniform sampler2D map; uniform float r, t, op; varying vec2 vUv;
    void main(){ vec4 c = texture2D(map, vUv); vec2 p = (vUv - 0.5) * vec2(${MW.toFixed(2)}, ${MH.toFixed(2)}); float d = length(p), a = 1.0 - smoothstep(r - 0.12, r, d), o = exp(-pow((d - r) / 0.05, 2.0)); float w = exp(-pow((d - mod(t * 1.5, 2.6)) / 0.07, 2.0)); gl_FragColor = vec4(c.rgb * (1.0 + 0.5 * w) + vec3(0.5, 0.85, 1.0) * o * c.a * 1.6, c.a * a * op); }` }))); m.rotation.x = -Math.PI / 2; m.position.y = 0.006; m.renderOrder = 1; }
{ const g = new THREE.PlaneGeometry(0.05, 1); g.translate(0, 0.5, 0); const m = nuevo('faros', new THREE.InstancedMesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.0); }',
    fragmentShader: 'varying vec2 vUv; void main(){ float x = abs(vUv.x - 0.5) * 2.0; float a = exp(-x * x * 9.0) * (1.0 - vUv.y) ; gl_FragColor = vec4(vec3(1.0, 0.8, 0.28) * (1.1 + 1.6 * exp(-x * x * 60.0)), a); }' }), CIU.length)); m.frustumCulled = false;
  const r = nuevo('anillos', new THREE.InstancedMesh(new THREE.RingGeometry(0.62, 1, 28), new THREE.MeshBasicMaterial({ color: new THREE.Color(1.7, 1.35, 0.5), transparent: true, opacity: 0.9, depthWrite: false }), CIU.length)); r.frustumCulled = false; }
function faros(t, k = 1) { CIU.forEach(([, la, lo], i) => { const [x, z] = xz(lo, la), t0 = 0.1 + Math.hypot(x, z) * 0.42, u = E.back(pr(t, t0, t0 + 0.3)), big = i < 2 ? 1.35 : 1; _p.set(x, 0.01, z); _q.identity(); _m.compose(_p, _q, _s.set(big, Math.max(0.001, u * (0.42 + 0.16 * rnd(i)) * big * k), 1)); X3.faros.setMatrixAt(i, _m); _q.setFromEuler(_e.set(-Math.PI / 2, 0, 0)); _p.y = 0.012; _m.compose(_p, _q, _s.setScalar(Math.max(0.0001, 0.034 * u * big * (1 + 0.22 * Math.sin(t * 7 + i))))); X3.anillos.setMatrixAt(i, _m); }); X3.faros.instanceMatrix.needsUpdate = X3.anillos.instanceMatrix.needsUpdate = true; ver('mapa', 'faros', 'anillos'); }

// tarjeta de Miembro Fundador (la de la app) con brillo que la recorre
const carU = { map: { value: null }, br: { value: -1 }, t: { value: 0 }, op: { value: 1 } };
{ const f = (back) => new THREE.ShaderMaterial({ transparent: true, side: THREE.FrontSide, uniforms: carU, vertexShader: VS, fragmentShader: `${SDF} uniform sampler2D map; uniform float br, t, op; varying vec2 vUv;
    void main(){ const float A = 1.79; vec2 p = (vUv - 0.5) * vec2(A, 1.0); float d = sdRB(p, vec2(A * 0.5, 0.5), 0.11), fw = fwidth(d), a = 1.0 - smoothstep(-fw, fw, d); vec3 c = ${back ? 'mix(vec3(0.02, 0.05, 0.16), vec3(0.05, 0.13, 0.42), vUv.x)' : 'texture2D(map, vUv).rgb'};
      float b = vUv.x * 0.9 + vUv.y * 0.45, s = exp(-pow((b - br) / 0.07, 2.0)); vec3 ir = 0.5 + 0.5 * cos(6.283 * (b * 1.7 + vec3(0.0, 0.33, 0.67)) + t * 1.5); c += ir * 0.022 + vec3(1.0, 0.93, 0.7) * s * 0.75; float bo = exp(-abs(d + 0.012) / 0.008); c += vec3(1.0, 0.72, 0.22) * bo * 1.25; gl_FragColor = vec4(c, a * op); }` });
  const G = new THREE.Group(), a = new THREE.Mesh(new THREE.PlaneGeometry(1.79, 1), f(0)), z = new THREE.Mesh(new THREE.PlaneGeometry(1.79, 1), f(1)); z.rotation.y = Math.PI; a.position.z = 0.002; z.position.z = -0.002; a.renderOrder = z.renderOrder = 3; G.add(a, z); nuevo('carta', G); }

// letras de luz detrás de Fia
function placa(k, txt, { w = 1024, h = 512, alto = 0.6, px = 360, color = '#7fd2ff', luz = '#1f7bff', fuerza = 1.5, hueco = true } = {}) {
  const t = lienzo(w, h, (g) => { g.font = `italic 900 ${px}px BC`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round'; g.shadowColor = luz; g.shadowBlur = 60; g.strokeStyle = color; g.lineWidth = px * 0.045; if (hueco) { g.strokeText(txt, w / 2, h / 2 + px * 0.05); g.shadowBlur = 20; g.strokeText(txt, w / 2, h / 2 + px * 0.05); g.globalAlpha = 0.16; } g.fillStyle = color; g.fillText(txt, w / 2, h / 2 + px * 0.05); });
  return nuevo(k, new THREE.Mesh(new THREE.PlaneGeometry(alto * w / h, alto), new THREE.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false, color: new THREE.Color(fuerza, fuerza, fuerza) }))); }
for (const n of [1, 2, 3]) placa('n' + n, String(n), { w: 512, h: 512, alto: 0.95, px: 430 });
// escudo (confianza)
nuevo('escudo', new THREE.Mesh(new THREE.PlaneGeometry(1.5, 1.7), new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, color: new THREE.Color(1.35, 1.35, 1.35), map: lienzo(1024, 1160, (g) => { g.beginPath(); g.moveTo(512, 70); g.bezierCurveTo(640, 170, 800, 205, 930, 210); g.bezierCurveTo(940, 620, 830, 930, 512, 1090); g.bezierCurveTo(194, 930, 84, 620, 94, 210); g.bezierCurveTo(224, 205, 384, 170, 512, 70); g.closePath(); const l = g.createLinearGradient(0, 0, 0, 1160); l.addColorStop(0, 'rgba(40,120,255,0.42)'); l.addColorStop(1, 'rgba(10,40,130,0.12)'); g.fillStyle = l; g.fill(); g.shadowColor = '#2d8bff'; g.shadowBlur = 60; g.strokeStyle = '#79ccff'; g.lineWidth = 20; g.stroke(); g.shadowBlur = 18; g.stroke(); }) })));
// multitud: personas que se apagan y unas pocas que se quedan
const gente = document.createElement('canvas'); gente.width = 1024; gente.height = 900; const genteT = new THREE.CanvasTexture(gente); genteT.colorSpace = THREE.SRGBColorSpace;
nuevo('gente', new THREE.Mesh(new THREE.PlaneGeometry(1.62, 1.424), new THREE.MeshBasicMaterial({ map: genteT, transparent: true, depthWrite: false, color: new THREE.Color(1.3, 1.3, 1.3) })));
const ELEG = new Set([17, 22, 24, 31, 34, 37, 40, 47]);
function multitud(t, tSel) { const g = gente.getContext('2d'); g.clearRect(0, 0, 1024, 900); const C = 8, R = 6, dx = 1024 / C, dy = 900 / R; for (let i = 0; i < C * R; i++) { const x = (i % C + 0.5) * dx, y = ((i / C | 0) + 0.5) * dy, on = ELEG.has(i), a = E.back(pr(t, 0.05 + 0.5 * rnd(i), 0.25 + 0.5 * rnd(i))), s = pr(t, tSel + 0.25 * rnd(i + 90), tSel + 0.3 + 0.25 * rnd(i + 90)), al = on ? 1 : lerp(0.8, 0.13, s), z = a * (on ? 1 + 0.24 * E.back(s) : 1 - 0.18 * s);
    if (z <= 0.01) continue; g.save(); g.translate(x, y); g.scale(z, z); g.globalAlpha = al; const c = on ? `rgb(${lerp(95, 255, s) | 0},${lerp(165, 205, s) | 0},${lerp(255, 60, s) | 0})` : '#5fa5ff'; g.fillStyle = c; if (on && s > 0) { g.shadowColor = '#ffb81f'; g.shadowBlur = 40 * s; }
    g.beginPath(); g.arc(0, -27, 19, 0, 7); g.fill(); g.beginPath(); g.moveTo(-37, 42); g.bezierCurveTo(-37, -4, 37, -4, 37, 42); g.closePath(); g.fill(); g.shadowBlur = 0; if (on && s > 0.4) { g.scale(E.back(pr(s, 0.4, 1)), E.back(pr(s, 0.4, 1))); g.fillStyle = '#12a560'; g.beginPath(); g.arc(33, 27, 19, 0, 7); g.fill(); g.strokeStyle = '#fff'; g.lineWidth = 6; g.lineCap = 'round'; g.beginPath(); g.moveTo(24, 27); g.lineTo(31, 34); g.lineTo(43, 20); g.stroke(); } g.restore(); } genteT.needsUpdate = true; ver('gente'); }

// ------------------------------------------------------------------ dibujo encima (ola, estrellas, líneas de velocidad)
const g2 = $('#fx').getContext('2d');
/** Ola de dibujo animado. n: 0 = debajo de la pantalla, 1 = la tapa entera. */
function ola(n, t, lado = 1) {
  if (n <= 0) return; const g = g2; g.save(); g.translate(W / 2, H / 2); g.rotate(-0.2 * lado); g.scale(lado, 1); g.translate(-W / 2, -H / 2);
  const base = lerp(H + 150, -420, n), C = [['#8fe3ff', 0, 30, 0.0125, 2.3], ['#35b4ff', 44, 30, 0.0108, -1.9], ['#1c86f2', 104, 32, 0.0092, 1.6], ['#0f5bd8', 184, 32, 0.0082, -1.3], ['#0b3fae', 290, 30, 0.007, 1.1]];
  const y = (i, x) => base + C[i][1] + C[i][2] * Math.sin(x * C[i][3] + t * C[i][4] + i) + 13 * Math.sin(x * 0.031 + t * 3.1 + i * 2) + 0.22 * (x - W / 2) * Math.sin(t * 1.2);
  C.forEach(([c], i) => { g.fillStyle = c; g.beginPath(); g.moveTo(-190, H + 420); for (let x = -190; x <= W + 190; x += 8) g.lineTo(x, y(i, x)); g.lineTo(W + 190, H + 420); g.fill();
    if (i > 0 && i < 4) { g.strokeStyle = 'rgba(214,244,255,0.5)'; g.lineWidth = 4.5; g.lineCap = 'round'; for (let k = 0; k < 7; k++) { const x0 = -170 + k * 130 + ((t * 46 * (i % 2 ? 1 : -1)) % 130), L = 46 + 40 * rnd(k + i * 9); g.beginPath(); for (let x = x0; x < x0 + L; x += 8) g.lineTo(x, y(i, x) + 17 + 9 * rnd(k * 3 + i)); g.stroke(); } } });
  const esp = (dy, col, m) => { g.fillStyle = col; g.beginPath(); for (let k = 0, x = -200; x < W + 200; k++) { const r = (13 + 15 * rnd(k * 3 + 1)) * m * (1 + 0.14 * Math.sin(t * 5 + k)); g.moveTo(x + r, y(0, x) + dy); g.arc(x, y(0, x) + dy, r, 0, 7); x += r * 1.12; } g.fill(); };
  esp(15, '#bfeaff', 1.12); esp(5, '#ffffff', 1); g.fillStyle = '#fff'; for (let k = 0; k < 34; k++) { const x = -120 + rnd(k + 40) * (W + 240), f = (t * (0.75 + 0.7 * rnd(k + 80)) + rnd(k + 120)) % 1, a = 34 + 120 * rnd(k + 160), r = (3 + 8 * rnd(k + 200)) * (1 - 0.6 * f); g.beginPath(); g.arc(x + (rnd(k) - 0.5) * 120 * f, y(0, x) - a * 4 * f * (1 - f) + 8, r, 0, 7); g.fill(); }
  g.restore();
  if (n > 0.8) { const a = pr(n, 0.8, 1); g.save(); g.globalAlpha = a * 0.5; for (let k = 0; k < 26; k++) { const f = (t * (0.16 + 0.24 * rnd(k)) + rnd(k + 7)) % 1, r = 5 + 15 * rnd(k + 3); g.strokeStyle = '#c9f1ff'; g.lineWidth = 2.6; g.beginPath(); g.arc(rnd(k + 11) * W + 10 * Math.sin(t * 2 + k), H * (1.05 - 1.15 * f), r, 0, 7); g.stroke(); } g.restore(); }
}
function lineas(op, t, { cx = W / 2, cy = H * 0.46, r0 = 250, col = '255,255,255', n = 74 } = {}) { if (op <= 0) return; const g = g2, f = Math.floor(t * 15); g.save(); g.translate(cx, cy); g.fillStyle = `rgba(${col},${op})`; for (let k = 0; k < n; k++) { const a = (k + rnd(k + f * 31)) / n * 6.2832, r = r0 * (0.9 + 0.75 * rnd(k * 7 + f * 13)), w = 0.006 + 0.02 * rnd(k * 5 + f * 3); g.beginPath(); g.moveTo(Math.cos(a) * r, Math.sin(a) * r * 1.35); g.lineTo(Math.cos(a - w) * 1200, Math.sin(a - w) * 1200); g.lineTo(Math.cos(a + w) * 1200, Math.sin(a + w) * 1200); g.fill(); } g.restore(); }
function estrella(x, y, r, op = 1, col = '#fff', gi = 0) { if (r <= 0 || op <= 0) return; const g = g2; g.save(); g.translate(x, y); g.rotate(gi); g.globalAlpha = op; g.fillStyle = col; g.shadowColor = '#8fd8ff'; g.shadowBlur = 26; g.beginPath(); for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4, q = i % 2 ? r * 0.24 : r; g.lineTo(Math.cos(a) * q, Math.sin(a) * q); } g.closePath(); g.fill(); g.restore(); }
function destellos(t, t0, n = 16, { x = 270, y = 520, a = 210, b = 330, dur = 0.8 } = {}) { for (let k = 0; k < n; k++) { const s = t0 + 0.5 * rnd(k + 5), u = (t - s) / dur; if (u <= 0 || u >= 1) continue; const an = rnd(k + 60) * 6.283, q = 0.55 + 0.5 * rnd(k + 30); estrella(x + Math.cos(an) * a * q, y + Math.sin(an) * b * q - 30 * u, (9 + 21 * rnd(k + 90)) * Math.sin(Math.PI * u), 1, k % 3 ? '#fff' : '#ffe27a', u); } }

// ------------------------------------------------------------------ letras con movimiento
const ENTRA = {
  golpe: (u) => ({ s: lerp(2.7, 1, E.expo(u)), o: cl(u * 4), r: lerp(-7, 0, E.expo(u)) }), pop: (u) => ({ s: Math.max(0.001, E.back(u, 2.6)), o: cl(u * 5) }), sube: (u) => ({ y: lerp(54, 0, E.out(u)), o: cl(u * 2) }),
  izq: (u) => ({ x: lerp(-620, 0, E.expo(u)), k: lerp(22, 0, E.expo(u)) }), der: (u) => ({ x: lerp(620, 0, E.expo(u)), k: lerp(-22, 0, E.expo(u)) }), cae: (u) => ({ y: lerp(-420, 0, E.back(u, 1.3)), o: 1 }), nada: () => ({}),
};
const SALE = { funde: (u) => ({ o: 1 - u }), sube: (u) => ({ y: -90 * E.in(u), o: 1 - u }), izq: (u) => ({ x: -640 * E.in(u), k: -20 * u }), der: (u) => ({ x: 640 * E.in(u), k: 20 * u }), zoom: (u) => ({ s: 1 + 1.6 * E.in(u), o: 1 - u }), encoge: (u) => ({ s: Math.max(0.001, 1 - E.in(u)), o: 1 - u * u }), nada: () => ({}) };
const PIEZAS = {}; let CAPAS = {};
/** Una pieza de texto: centro (x, y) en la pantalla de 540×960, segundo en que entra y sale. */
function pon(esc, html, o) { const e = document.createElement('div'); if (o.cls != null) e.className = o.cls; if (o.id) e.id = o.id; e.innerHTML = html; if (o.s) e.style.fontSize = o.s + 'px'; CAPAS[esc].appendChild(e); const p = { x: W / 2, y: 200, t0: 0, t1: 99, din: 0.24, dout: 0.18, in: 'golpe', out: 'funde', r: 0, ...o, e }; (PIEZAS[esc] ||= []).push(p); return p; }
const K = (esc, txt, o) => pon(esc, `<span>${txt}</span>`, { cls: 'k ' + (o.c || ''), late: 1, ...o });
function letras(esc, t, T) { const pulso = Math.exp(-((T % PULSO) / 0.11)) * 0.022;
  for (const p of PIEZAS[esc] || []) { const on = t >= p.t0 && t < p.t1 + p.dout; p.e.style.display = on ? '' : 'none'; if (!on) continue; const a = ENTRA[p.in]((t - p.t0) / p.din), z = t > p.t1 ? SALE[p.out]((t - p.t1) / p.dout) : {}, m = p.mueve ? p.mueve(t) : {};
    const x = p.x + (a.x || 0) + (z.x || 0) + (m.x || 0), y = p.y + (a.y || 0) + (z.y || 0) + (m.y || 0), s = (a.s ?? 1) * (z.s ?? 1) * (m.s ?? 1) * (p.late ? 1 + pulso : 1) * (p.fit || 1), r = p.r + (a.r || 0) + (m.r || 0), k = (a.k || 0) + (z.k || 0);
    p.e.style.opacity = (a.o ?? 1) * (z.o ?? 1) * (m.o ?? 1); p.e.style.transform = `translate(${x}px,${y}px) translate(${p.ax ?? -50}%,-50%) rotate(${r}deg) skewX(${k}deg) scale(${s})`; if (p.cada) p.cada(p.e, t); } }

// subtítulos: la palabra que suena va en amarillo
let subK = ''; const NOSUB = { '06-misiones': [2.7, 99], '08-ojo': [0, 0.86] };
function subs(sc, t) { let b = -1; const [n0, n1] = NOSUB[sc.id] || [99, 99]; if (!TL.sinSubs.includes(sc.id) && !(t >= n0 && t < n1)) for (let k = 0; k < sc.cues.length; k++) { const ix = sc.cues[k].w, a = sc.words[ix[0]].v0 - 0.1, n = sc.cues[k + 1] ? sc.words[sc.cues[k + 1].w[0]].v0 - 0.1 : sc.words[ix.at(-1)].v1 + 0.35; if (t >= a && t < n) b = k; }
  const e = $('#subs'); if (b < 0) { if (subK) { e.innerHTML = ''; subK = ''; } return; } const ix = sc.cues[b].w; let on = -1; for (const i of ix) if (t >= sc.words[i].v0 - 0.04) on = i; const k = sc.id + b + ':' + on; if (k === subK) return; subK = k;
  e.innerHTML = ix.map((i) => `<span class="${i === on ? 'on' : ''}">${sc.words[i].w}</span>`).join(''); e.style.transform = `translate(20px,${sc.subY ?? 762}px) translateY(-50%)`; }

// ------------------------------------------------------------------ escenas
const BAND = (h) => `<svg class="bandera" width="${h * 1.5}" height="${h}" viewBox="0 0 90 60"><rect width="90" height="60" rx="6" fill="#fff"/><path d="M6 0h31v23H0V6a6 6 0 0 1 6-6z" fill="#00308f"/><path d="M53 0h31a6 6 0 0 1 6 6v17H53z" fill="#d3122c"/><path d="M0 37h37v23H6a6 6 0 0 1-6-6z" fill="#d3122c"/><path d="M53 37h37v17a6 6 0 0 1-6 6H53z" fill="#00308f"/></svg>`;
const LOGO = '<span class="logo">Fi<i>.</i>OS</span>';
let TL = null, W0 = {}; const at = (id, ref, off = 0) => { const s = TL.scenes.find((x) => x.id === id), N = (w) => w.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9ñ]/g, ''), [w, n = '1'] = ref.replace(/>$/, '').split('#'); let k = 0; for (const x of s.words) if (N(x.w) === N(w) && ++k === +n) return (ref.endsWith('>') ? x.v1 : x.v0) + off; throw new Error('palabra ' + ref); };
const limpia = () => { for (const o of Object.values(X3)) o.visible = false; g2.setTransform(2, 0, 0, 2, 0, 0); g2.clearRect(0, 0, W, H); golpe = 0; };
const paneles = (v) => { for (const [m] of stage.panels) m.visible = v > 0.01, (m.material.opacity = v); };
const ropa = async (o, s) => { if (fia.outfit !== o) await fia.setOutfit(o); if (stage.sceneName !== s) fia.setScene(s); };
const flash = (v) => { $('#flash').style.opacity = cl(v); };
const barrido = (v) => { $('#bxg').setAttribute('stdDeviation', `${v.toFixed(1)} 0`); $('#c').style.filter = v > 0.3 ? 'url(#bx)' : ''; };
/** Golpe de cámara que se apaga. */
const temblor = (t, l) => { for (const [t0, a, d = 0.35] of l) if (t >= t0) golpe += a * Math.exp(-(t - t0) / (d / 3)); };

// título de paso + teléfono que gira en cada cambio de paso
const LADO = { x: 0.235, y: 1.26, h: 1.64, yaw: 0, pitch: 3 }, TELX = 0.4, TELY = 1.238, TELZ = 0.6, TELH = 0.775;
function pasoTel(t, { giro = true } = {}) { ver('tel'); const p = X3.tel, u = E.out(pr(t, -0.12, 0.42)), T = Math.sin(t * 1.25); p.position.set(TELX, TELY + 0.008 * T, TELZ); p.scale.setScalar(TELH); p.rotation.set(0.02, (-9 + 2.4 * T) * D + (giro ? (1 - u) * -Math.PI * 2 : 0), -1.2 * D); p.op(1); p.brillo(1.9 - 1.9 * pr(t, 0.5, 1.5)); return p; }
function paso(id, n, a, b, chico) { pon(id, `<i>${n}</i><div><span>${a}</span><span class="cie">${b}</span></div>`, { cls: 'paso', x: 26, y: 118, ax: 0, in: 'izq', t0: 0.02, din: 0.34, t1: TL.scenes.find((s) => s.id === id).dur - 0.16, out: 'izq', dout: 0.16 }); if (chico) pon(id, chico, { cls: 'pill', s: 23, y: 196, t0: 0.55, in: 'pop', t1: TL.scenes.find((s) => s.id === id).dur - 0.16, out: 'funde' }); }
const placaPaso = (k, t) => { ver(k); const m = X3[k], u = E.back(pr(t, 0, 0.35)); m.position.set(-0.13, 1.83, -0.55); m.scale.setScalar(Math.max(0.001, u)); m.rotation.z = lerp(-0.5, -0.06, u); m.material.opacity = 0.34; };

const ESC = {
  '01-ola': {
    prep(id) { const q = 128; K(id, '¿La quincena', { c: 'sun', s: 92, y: 118, t0: -1, in: 'nada', t1: 2.05, out: 'izq' }); K(id, 'se te va', { c: 'sun', s: 78, y: 200, t0: at(id, 'se', -0.05), in: 'der', t1: 2.05, out: 'der' }); K(id, 'como una', { c: 'sun', s: 78, y: 276, t0: at(id, 'como', -0.05), in: 'izq', t1: 2.05, out: 'izq' });
      const v0 = 20000; pon(id, '<small><span>TU QUINCENA</span><span id="pc">100%</span></small><b></b><u><s></s></u>', { cls: null, id: 'cont', x: 270, y: 742, t0: -1, in: 'nada', t1: 2.35, out: 'encoge', cada: (e, t) => { const u = E.s(pr(t, 0.45, 2.05)), v = Math.round(v0 * (1 - u) / 50) * 50, m = `rgb(${lerp(255, 255, u) | 0},${lerp(255, 90, u) | 0},${lerp(255, 95, u) | 0})`; e.children[1].textContent = 'RD$ ' + v.toLocaleString('en-US'); e.children[1].style.color = m; e.querySelector('#pc').textContent = Math.round(100 * (1 - u)) + '%'; const s = e.querySelector('s'); s.style.width = 100 * (1 - u) + '%'; s.style.background = u < 0.45 ? '#4ff0a0' : u < 0.75 ? '#ffc02e' : '#ff4b55'; }, mueve: (t) => ({ r: 1.4 * Math.sin(t * 31) * pr(t, 0.9, 2.2), x: 4 * Math.sin(t * 43) * pr(t, 1.2, 2.2) }) }); void q; },
    async inicio() { await ropa('beach', 'beach'); body.place(0, 0); fia.stance('relax', 0.01); },
    cuadro(t, T) { camara(kf(t, [[0, { x: 0.03, y: 1.42, h: 1.2, yaw: -17, pitch: 3, roll: 5 }], [0.55, { x: 0, y: 1.36, h: 1.58, yaw: -11, pitch: 4, roll: 1.5 }, 'expo'], [3, { x: 0, y: 1.33, h: 1.86, yaw: -5, pitch: 5, roll: -1 }]]), T); monedas(t + 0.34); temblor(t, [[at('01-ola', 'ola?'), 0.5]]);
      ola(E.io(pr(t, 1.86, 2.86)), T); },
  },
  '02-hola': {
    prep(id) { const z = at(id, 'Soy', -0.06); K(id, 'Soy <b class="oro">Fia</b>', { s: 142, y: 142, t0: z, t1: 3.42, out: 'izq' }); K(id, 'tu asistente en', { s: 50, y: 238, t0: at(id, 'tu', -0.05), in: 'izq', t1: 3.42, out: 'izq' }); K(id, LOGO, { c: 'nor', s: 96, y: 312, t0: at(id, 'Fi.OS.', -0.05), in: 'pop', t1: 3.42, out: 'izq' }); },
    async inicio() { await ropa('uniform', 'studio'); body.place(0, 0); fia.stance('base', 0.01); fia.stop(); },
    cuadro(t, T) { camara(kf(t, [[0, { x: 0, y: 1.16, h: 2.5, pitch: 5, roll: -3 }], [0.5, { x: 0, y: 1.18, h: 2.4, pitch: 5, roll: -2 }], [1.5, { x: 0, y: 1.44, h: 1.98, pitch: 4, roll: 0 }, 'out'], [3.6, { x: 0, y: 1.46, h: 1.84, pitch: 4, roll: 1 }]]), T); ver('rayos'); rayU.c.value.setRGB(0.22, 0.58, 1); rayU.op.value = 0.75; paneles(0); temblor(t, [[0, 0.9], [at('02-hola', 'Fia,'), 0.5]]);
      ola(1 - E.io(pr(t, 0.42, 1.12)), T, -1); destellos(t, 0.8, 26); flash(0.8 * (1 - pr(t, 0, 0.16))); },
  },
  '03-busco': {
    prep(id) { const a = at(id, 'en', -0.16); K(id, 'Busco', { s: 104, y: 116, t0: at(id, 'Busco', -0.05), in: 'izq', t1: a, out: 'zoom' }); K(id, 'fundadores', { c: 'oro', s: 118, y: 212, t0: at(id, 'fundadores', -0.05), t1: a, out: 'zoom' });
      K(id, 'en toda', { s: 72, x: 218, y: 96, t0: a + 0.12, in: 'cae', t1: 2.9, out: 'nada', dout: 0.01 }); K(id, 'República', { s: 100, y: 182, t0: at(id, 'República', -0.05), t1: 2.9, out: 'nada', dout: 0.01 }); K(id, 'Dominicana', { s: 100, y: 268, t0: at(id, 'Dominicana:', -0.05), t1: 2.9, out: 'nada', dout: 0.01 }); pon(id, BAND(50), { x: 388, y: 94, t0: at(id, 'Dominicana:', 0.1), in: 'pop', t1: 2.9, dout: 0.01, late: 1 });
      for (const [n, la, lo] of CIU.filter((c) => ['Santiago', 'Santo Domingo', 'Puerto Plata', 'Barahona', 'Higüey', 'San Juan', 'Samaná', 'Monte Cristi', 'La Romana'].includes(c[0]))) { const [x, z] = xz(lo, la); pon(id, n, { cls: 'et', t0: 1.75 + 0.35 * Math.hypot(x, z), in: 'pop', t1: 2.9, dout: 0.01, x: 0, y: 0, mueve: () => { const p = _p.set(x, 0.0, z + 0.075).project(cam); return { x: (p.x + 1) / 2 * W, y: (1 - p.y) / 2 * H + (n === 'La Romana' ? 26 : 6) }; } }); }
      K(id, 'gente que pruebe la app', { s: 47, y: 640, t0: 3.02, in: 'sube', t1: 5.8, out: 'izq' }); K(id, 'antes que nadie', { c: 'oro', s: 84, y: 707, t0: at(id, 'antes', -0.05), t1: 5.8, out: 'izq' }); pon(id, 'PRUEBA DE 14 A 21 DÍAS', { cls: 'pill', s: 31, y: 787, t0: 4.75, in: 'pop', t1: 5.8, out: 'izq', late: 1 }); },
    inicio() { stage.dust.visible = true; },
    cuadro(t, T) { paneles(0); stage.rings.forEach((r) => { r.visible = t < 1.2 || t >= 3; });
      if (t < 3) { const a = at('03-busco', 'en', -0.16); camara(kf(t, [[0, { x: 0, y: 1.46, h: 1.84, pitch: 4, yaw: 0, roll: 1 }], [0.35, { x: 0, y: 1.43, h: 1.6, pitch: 3, yaw: 6, roll: -1 }, 'out'], [a, { x: 0, y: 1.41, h: 1.66, pitch: 4, yaw: 5, roll: 0 }], [a + 0.62, { x: 0, y: 1.06, h: 4.3, pitch: 48, yaw: 0, roll: 0 }, 'io'], [3, { x: 0, y: 1.0, h: 4.0, pitch: 45, yaw: 3, roll: 0 }, 'l']]), T); mapU.r.value = E.out(pr(t, a, a + 0.75)) * 2.4; mapU.t.value = Math.max(0, t - a - 0.5); if (t > a) faros(t - a - 0.15); if (t < a + 0.3) { ver('rayos'); rayU.op.value = 0.5 * (1 - pr(t, a, a + 0.3)); } temblor(t, [[at('03-busco', 'fundadores'), 0.5], [at('03-busco', 'República'), 0.45]]); }
      else { const z = t - 3; camara(kf(t, [[3, { x: 0, y: 1.42, h: 1.72, pitch: 3, yaw: -5, roll: -2.5 }], [3.4, { x: 0, y: 1.35, h: 2.0, pitch: 3, yaw: -2, roll: 0 }, 'expo'], [6, { x: 0, y: 1.34, h: 1.9, pitch: 3, yaw: 3, roll: 0.6 }]]), T); [['f0', -0.35, 1.62, 0.13, 12], ['f1', 0, 1.79, 0.02, 0], ['f2', 0.35, 1.62, -0.13, -12]].forEach(([k, x, y, ro, yw], i) => { const u = E.back(pr(z, 0.05 + 0.15 * (i === 1 ? 0 : i ? 2 : 1), 0.5 + 0.15 * (i === 1 ? 0 : i ? 2 : 1)), 1.5), p = X3[k]; ver(k); p.position.set(x * u, lerp(0.7, y, u) + 0.012 * Math.sin(t * 1.6 + i * 2), -0.34 - (i === 1 ? 0.12 : 0)); p.scale.setScalar(0.77); p.rotation.set(0, yw * D * u, ro * u); p.op(cl(u * 3)); p.por('fan', [0, 1, 2][i]); p.brillo(2 - 2 * pr(z, 0.6 + 0.2 * i, 1.5 + 0.2 * i)); }); flash(0.7 * (1 - pr(z, 0, 0.14))); lineas(0.2 * (1 - pr(z, 0, 0.5)), t); temblor(t, [[at('03-busco', 'antes'), 0.45]]); } },
  },
  '04-solicitud': {
    prep(id) { paso(id, 1, 'Envía', 'tu solicitud', 'Llenas tus datos y firmas el acuerdo'); pon(id, '✔ ENVIADA', { cls: 'pill o', s: 34, x: 388, y: 560, r: -7, t0: 3.05, in: 'golpe', out: 'nada' }); },
    inicio() { stage.rings.forEach((r) => { r.visible = true; }); },
    cuadro(t, T) { paneles(0); placaPaso('n1', t); camara(kf(t, [[0, { ...LADO, x: 0.75, roll: 0 }], [0.4, { ...LADO, roll: 0 }, 'expo'], [3.6, { ...LADO, h: 1.58, roll: 0.5 }]]), T); barrido(26 * (1 - pr(t, 0, 0.3)));
      const p = pasoTel(t); p.por('solicitud', t < 0.5 ? 0 : t < 1.85 ? lerp(0, 32, pr(t, 0.5, 1.8)) : lerp(33, 54, pr(t, 2.0, 2.95))); temblor(t, [[3.1, 0.5]]); },
  },
  '05-id': {
    prep(id) { paso(id, 2, 'Te llega', 'tu ID y tu enlace', 'Revisamos cada solicitud, una por una'); },
    inicio() {},
    cuadro(t, T) { paneles(0); placaPaso('n2', t); camara(kf(t, [[0, { ...LADO, h: 1.58, roll: 0.5 }], [0.4, { ...LADO, roll: 0 }, 'out'], [1.7, { ...LADO, roll: 0 }], [2.3, { ...LADO, x: 0.27, h: 1.53, roll: -0.8 }], [4.8, { ...LADO, x: 0.26, h: 1.5, roll: 0.3 }]]), T); const a = at('05-id', 'te#2'), m = at('05-id', 'mensaje'), i = at('05-id', 'ID', -0.08), l = at('05-id', 'enlace', -0.05), p = pasoTel(t), k = t < a - 0.35 ? 0 : t < m ? 1 : t < i ? 2 : t < l ? 3 : 4, t0 = [0, a - 0.35, m, i, l][k]; p.mezcla(pantalla('mensaje', Math.max(0, k - 1)), pantalla('mensaje', k), pr(t, t0, t0 + 0.12)); const s = [m, i, l].reduce((q, x) => q + (t > x ? Math.exp(-(t - x) / 0.09) * 0.035 : 0), 0); p.scale.multiplyScalar(1 + s); temblor(t, [[i, 0.35]]); },
  },
  '06-misiones': {
    prep(id) { const w = at(id, 'Tú', -0.12); pon(id, `<i>3</i><div><span>Cumple</span><span class="cie">tus misiones</span></div>`, { cls: 'paso', x: 26, y: 118, ax: 0, in: 'izq', t0: 0.02, din: 0.34, t1: w - 0.1, out: 'izq', dout: 0.16 }); pon(id, '6 retos cortos la primera semana', { cls: 'pill', s: 23, y: 196, t0: 0.55, in: 'pop', t1: w - 0.1 });
      K(id, 'Tú pruebas', { s: 60, x: 270, y: 88, t0: at(id, 'pruebas,', -0.06), in: 'izq', t1: 6.42, out: 'izq' }); K(id, 'me dices qué falla', { c: 'cie', s: 60, x: 270, y: 150, t0: at(id, 'dices', -0.06), in: 'der', t1: 6.42, out: 'der' }); K(id, '¡lo mejoramos juntos!', { c: 'oro', s: 60, x: 270, y: 212, t0: at(id, 'mejoramos', -0.06), t1: 6.42, out: 'izq' }); },
    inicio() {},
    cuadro(t, T) { paneles(0); const id = '06-misiones', f = at(id, 'dices'), j = at(id, 'mejoramos', 0.1); placaPaso('n3', t); X3.n3.material.opacity = 0.34 * (1 - pr(t, at(id, 'Tú', -0.3), at(id, 'Tú'))); camara(kf(t, [[0, { ...LADO, h: 1.5, x: 0.26, roll: 0.3 }], [0.4, { ...LADO, roll: 0 }, 'out'], [2.6, { ...LADO, roll: 0 }], [6.6, { ...LADO, h: 1.56, roll: -0.6 }]]), T);
      const p = pasoTel(t); const n = [0.55, 0.8, 1.05, 1.3, 1.55, 1.8].filter((x) => t >= x).length; if (t < f - 0.1) p.por('misiones', n); else if (t < j) p.por('misiones', t < f + 0.15 ? 7 : lerp(8, 18, pr(t, f + 0.15, j - 0.15))); else p.por('misiones', 19); const l = [0.55, 0.8, 1.05, 1.3, 1.55, 1.8, f - 0.1, j].filter((x) => t >= x).at(-1); if (l) p.scale.multiplyScalar(1 + 0.02 * Math.exp(-(t - l) / 0.08)); if (t > j) destellos(t, j, 14, { x: 380, y: 430, a: 150, b: 270 }); temblor(t, [[j - 0.1, 0.45]]); },
  },
  '07-premio': {
    prep(id) { K(id, '¿Y qué ganas', { s: 88, y: 124, t0: 0.14, in: 'izq', t1: 2.86, out: 'zoom', dout: 0.13 }); K(id, 'al terminar?', { c: 'cie', s: 88, y: 208, t0: at(id, 'al', -0.05), in: 'der', t1: 2.86, out: 'zoom', dout: 0.13 }); const c = at(id, 'tarjeta', -0.2);
      K(id, '1 año', { c: 'oro', s: 178, y: 150, t0: 2.97, t1: c, out: 'sube' }); K(id, 'de Plan Pro', { s: 90, y: 268, t0: at(id, 'Plan', -0.05), in: 'pop', t1: c, out: 'sube' }); pon(id, 'cuando lancemos la app', { cls: 'pill', s: 28, y: 338, t0: at(id, 'cuando', -0.02), in: 'pop', t1: c, out: 'sube' });
      K(id, 'tu tarjeta de', { s: 58, y: 92, t0: at(id, 'tarjeta', -0.06), in: 'sube', t1: 7.62, out: 'izq' }); K(id, 'Miembro', { c: 'oro', s: 96, y: 160, t0: at(id, 'Miembro', -0.05), t1: 7.62, out: 'izq' }); K(id, 'Fundador', { c: 'oro', s: 96, y: 246, t0: at(id, 'Fundador.', -0.05), t1: 7.62, out: 'izq' });
      pon(id, 'Premio al completar la prueba y las misiones mínimas.<br>Sujeto al lanzamiento del servicio.', { cls: 'nota', y: 850, t0: 3.1, in: 'nada', t1: 7.62 }); },
    inicio() {},
    cuadro(t, T) { const id = '07-premio', c = at(id, 'tarjeta', -0.2); paneles(0); ver('rayos'); const n = pr(t, 1.8, 2.95); if (t < 2.98) { rayU.c.value.setRGB(1, 0.72, 0.2); rayU.op.value = 0.12 + 0.65 * n * n; rayU.t.value = t * 6 * n; golpe += 0.35 * n * n; } else { rayU.c.value.setRGB(1, 0.72, 0.22); rayU.op.value = 0.95 - 0.35 * pr(t, 3, 4); }
      camara(kf(t, [[0, { x: 0.1, y: 1.36, h: 1.66, pitch: 3, yaw: 0, roll: -0.6 }], [0.4, { x: 0, y: 1.38, h: 1.62, pitch: 3, yaw: -4, roll: 0 }, 'out'], [1.8, { x: 0, y: 1.4, h: 1.5, pitch: 3, yaw: -6, roll: 0 }], [2.95, { x: 0, y: 1.44, h: 1.05, pitch: 3, yaw: -2, roll: 2 }, 'in'], [2.99, { x: 0, y: 1.42, h: 2.35, pitch: 4, yaw: 0, roll: -1.5 }], [3.5, { x: 0, y: 1.4, h: 2.12, pitch: 4, yaw: 0, roll: 0 }, 'expo'], [c, { x: 0, y: 1.4, h: 2.0, pitch: 4, yaw: 3, roll: 0 }], [c + 0.6, { x: 0, y: 1.37, h: 1.62, pitch: 3, yaw: 0, roll: 0 }, 'io'], [7.8, { x: 0, y: 1.37, h: 1.52, pitch: 3, yaw: -3, roll: 0.5 }]]), T);
      confeti(t - 3.0); if (t >= 2.98) { flash(0.95 * (1 - pr(t, 2.98, 3.22))); lineas(0.35 * (1 - pr(t, 3, 3.6)), t, { col: '255,226,140' }); } temblor(t, [[3.0, 1.2, 0.5], [at(id, 'Plan'), 0.4], [at(id, 'Miembro'), 0.45]]);
      if (t > c) { const u = E.out(pr(t, c, c + 0.8)), g = X3.carta; ver('carta'); g.position.set(lerp(1.2, 0, u), lerp(2.2, 1.105, u) + 0.008 * Math.sin(t * 1.7), lerp(0.9, 0.55, u)); g.scale.setScalar(lerp(0.2, 0.335, u)); g.rotation.set(-0.06, (1 - u) * -Math.PI * 4 - 0.06 + 0.2 * Math.sin(t * 1.5), -0.05 + (1 - u) * 1.2); carU.br.value = lerp(-0.4, 1.8, pr((t - c - 0.9) % 1.5, 0, 0.8)); carU.t.value = t; destellos(t, c + 0.55, 16, { x: 270, y: 665, a: 250, b: 150 }); } },
  },
  '08-ojo': {
    prep(id) { const L = at(id, 'Recuerda', -0.25), f = (html, y, t0, i) => pon(id, html, { cls: 'lin', x: 270, y, t0, in: i % 2 ? 'der' : 'izq', din: 0.3, t1: L, out: i % 2 ? 'der' : 'izq', dout: 0.22, r: i % 2 ? 0.8 : -0.8 }), X = '<svg width="38" height="38" viewBox="0 0 24 24" stroke="#fff" stroke-width="4" stroke-linecap="round"><path d="M5 5l14 14M19 5L5 19"/></svg>', C = '<svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.7" stroke-linecap="round"><rect x="4.5" y="10.5" width="15" height="10" rx="2.6"/><path d="M8 10V7.4a4 4 0 0 1 8 0V10"/></svg>';
      K(id, '¡Ojo!', { c: 'oro', s: 208, y: 712, t0: 0.02, din: 0.2, t1: 0.8, out: 'zoom', dout: 0.12 }); f(`<i>${X}</i><b>No es una <span class="oro">inversión</span></b>`, 112, at(id, 'no', -0.05), 0); f(`<i class="v">RD$0</i><b>No pagas <span class="oro">ni un chele</span></b>`, 206, at(id, 'pagas', -0.1), 1); f(`<i class="a">${C.replaceAll('#fff', '#2a1700')}</i><b>Cero <span class="oro">claves del banco</span></b>`, 300, at(id, 'pido', -0.1), 2);
      K(id, 'Todo es de', { s: 68, y: 78, t0: at(id, 'todo', -0.05), in: 'izq', t1: 9.98, out: 'izq' }); K(id, 'práctica', { c: 'oro', s: 134, y: 192, t0: at(id, 'práctica:', -0.05), t1: 9.98, out: 'izq' }); pon(id, 'AQUÍ NO SE MUEVE DINERO REAL', { cls: 'pill', s: 32, y: 288, t0: at(id, 'aquí', -0.05), in: 'pop', t1: 9.98, out: 'izq', late: 1 }); },
    inicio() {},
    cuadro(t, T) { const id = '08-ojo', a = at(id, 'no', -0.1), R = at(id, 'Recuerda', -0.2); paneles(0);
      if (t < a) { camara(kf(t, [[0, { x: 0.012, y: 1.475, h: 0.62, pitch: 2, yaw: 0, roll: -6 }], [0.12, { x: 0.012, y: 1.468, h: 0.36, pitch: 2, yaw: 0, roll: -3 }, 'out'], [a, { x: 0.012, y: 1.468, h: 0.33, pitch: 2, yaw: 0, roll: 2 }]]), T); lineas(0.28, t, { col: '255,214,70', r0: 285, cy: 420 }); temblor(t, [[0.02, 0.35]]); flash(0.6 * (1 - pr(t, 0, 0.1))); }
      else { camara(kf(t, [[a, { x: 0, y: 1.44, h: 1.36, pitch: 3, yaw: 5, roll: 2 }], [a + 0.35, { x: 0, y: 1.46, h: 1.62, pitch: 3, yaw: 3, roll: 0 }, 'expo'], [R, { x: 0, y: 1.46, h: 1.56, pitch: 3, yaw: -3, roll: 0 }], [R + 0.6, { x: 0, y: 1.44, h: 1.66, pitch: 3, yaw: 0, roll: 0 }, 'io'], [10.2, { x: 0, y: 1.45, h: 1.48, pitch: 3, yaw: 2, roll: 0 }]]), T); temblor(t, [[at(id, 'inversión.'), 0.7], [at(id, 'chele,'), 0.6], [at(id, 'claves'), 0.4], [at(id, 'práctica:'), 0.5]]);
        if (t > R) { ver('escudo', 'rayos'); rayU.c.value.setRGB(0.22, 0.58, 1); const u = E.back(pr(t, R, R + 0.5), 1.4), m = X3.escudo; m.position.set(0, 1.36, -0.6); m.scale.setScalar(Math.max(0.001, 0.72 * u * (1 + 0.012 * Math.sin(t * 3)))); m.material.opacity = 0.95; rayU.op.value = 0.5 * u; } } },
  },
  '09-final': {
    prep(id) { const v = at(id, '¿Eres', -0.32), e = at(id, 'Escríbeme', -0.2), o = 8.02; K(id, 'No busco a', { s: 60, y: 86, t0: at(id, 'No', -0.05), in: 'izq', t1: at(id, 'busco#2', -0.12), out: 'sube' }); K(id, 'mucha gente', { s: 92, y: 156, t0: at(id, 'mucha', -0.05), t1: at(id, 'busco#2', -0.12), out: 'sube' }); K(id, 'busco gente', { s: 74, y: 92, t0: at(id, 'busco#2', -0.02), in: 'sube', t1: v, out: 'zoom' }); K(id, 'que cumpla', { c: 'oro', s: 112, y: 176, t0: at(id, 'que', -0.05), t1: v, out: 'zoom' });
      K(id, '¿Eres tú?', { c: 'oro', s: 148, y: 760, t0: at(id, '¿Eres', -0.05), t1: e, out: 'zoom' });
      K(id, 'Escríbeme', { s: 92, y: 116, t0: e + 0.12, in: 'izq', t1: o, out: 'sube' }); K(id, 'la palabra', { c: 'cie', s: 66, y: 190, t0: at(id, 'la', -0.05), in: 'der', t1: o, out: 'sube' }); const f = at(id, 'fundador.'), z = at(id, 'fundador.>', 0.12);
      pon(id, `<div class="in"><div class="bx"><em>Escribe aquí…</em><span></span><u></u></div><div class="go"><svg width="46" height="46" viewBox="0 0 24 24" fill="#fff"><path d="M3 11.5 21 3l-6.5 18-3-7.5z"/></svg></div></div>`, { cls: null, id: 'chat', x: 270, y: 282, t0: at(id, 'palabra:', -0.1), in: 'pop', t1: o, out: 'encoge', cada: (d, t) => { const s = 'FUNDADOR', n = t < f - 0.05 ? 0 : t > z ? 0 : Math.ceil(lerp(0, 8, pr(t, f - 0.05, f + 0.66))); d.querySelector('em').style.display = n ? 'none' : ''; d.querySelector('.bx span').textContent = s.slice(0, n); d.querySelector('u').style.opacity = (t * 2.2) % 1 < 0.55 ? 1 : 0; d.querySelector('.go').style.transform = `scale(${1 - 0.2 * Math.exp(-(((t - z) / 0.06) ** 2))})`; } });
      pon(id, `FUNDADOR<svg width="50" height="34" viewBox="0 0 34 22" fill="none" stroke="#d8f3ff" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"><path d="M2 12l6 6L20 5M14 17l1.5 1.5L29 5"/></svg>`, { cls: null, id: 'bub', x: 300, y: 384, t0: z, din: 0.3, in: 'pop', t1: o, out: 'encoge', late: 1 }); pon(id, 'CUPOS LIMITADOS', { cls: 'pill o', s: 35, x: 270, y: 760, t0: z + 0.3, in: 'pop', t1: o, out: 'encoge', late: 1 });
      K(id, LOGO, { c: 'nor sun', s: 132, y: 132, t0: 8.42, t1: 99 }); K(id, 'Programa de Fundadores', { c: 'sun', s: 52, y: 226, t0: 8.6, in: 'izq', t1: 99 }); pon(id, `${BAND(30)} &nbsp;República Dominicana · Cupos limitados`, { cls: 'pill', s: 25, y: 292, t0: 8.8, in: 'pop' }); pon(id, 'Escribe FUNDADOR y te cuento cómo entrar', { cls: 'pill o', s: 28, y: 752, t0: 9.0, in: 'pop', late: 1 }); pon(id, 'App en beta, con datos simulados · Voz: elevenlabs.io', { cls: 'nota', y: 812, t0: 8.8, in: 'nada' }); },
    inicio() {},
    async cuadro(t, T) { const id = '09-final', v = at(id, '¿Eres', -0.32), e = at(id, 'Escríbeme', -0.2); if (t >= 8.3) await ropa('beach', 'beach'); else await ropa('uniform', 'studio'); if (t < 8.3) paneles(0);
      if (t < v) { multitud(t, at(id, 'busco#2')); X3.gente.position.set(0, 1.77, -0.5); X3.gente.scale.setScalar(0.8); camara(kf(t, [[0, { x: 0, y: 1.3, h: 1.9, pitch: 3, yaw: -4, roll: -1 }], [0.4, { x: 0, y: 1.32, h: 2.0, pitch: 3, yaw: -2, roll: 0 }, 'out'], [v, { x: 0, y: 1.33, h: 1.86, pitch: 3, yaw: 3, roll: 0 }]]), T); barrido(22 * (1 - pr(t, 0, 0.26))); temblor(t, [[at(id, 'cumpla.'), 0.5]]); }
      else if (t < e) { camara(kf(t, [[v, { x: 0, y: 1.36, h: 1.7, pitch: 3, yaw: 0, roll: 3 }], [v + 0.42, { x: 0.02, y: 1.33, h: 1.14, pitch: 2, yaw: 0, roll: -2, fov: 50 }, 'expo'], [e, { x: 0.02, y: 1.33, h: 1.04, pitch: 2, yaw: 0, roll: 0.5, fov: 53 }]].map(([a, b, c]) => [a, { fov: 28, ...b }, c])), T); ver('rayos'); rayU.c.value.setRGB(0.22, 0.58, 1); rayU.op.value = 0.9; lineas(0.42, t, { r0: 300 }); temblor(t, [[at(id, 'tú?'), 1]]); flash(0.75 * (1 - pr(t, v, v + 0.12))); }
      else if (t < 8.3) { camara(kf(t, [[e, { x: 0, y: 1.5, h: 1.5, pitch: 3, yaw: 3, roll: -1.5 }], [e + 0.45, { x: 0, y: 1.6, h: 1.82, pitch: 3, yaw: 0, roll: 0 }, 'expo'], [8.3, { x: 0, y: 1.59, h: 1.72, pitch: 3, yaw: -3, roll: 0 }]]), T); ver('rayos'); rayU.c.value.setRGB(0.22, 0.58, 1); rayU.op.value = 0.55; const z = at(id, 'fundador.>', 0.12); if (t > z) destellos(t, z, 14, { x: 300, y: 384, a: 210, b: 90 }); temblor(t, [[z, 0.5]]); flash(0.4 * (1 - pr(t, e, e + 0.1))); ola(E.io(pr(t, 7.72, 8.3)), T); }
      else { camara(kf(t, [[8.3, { x: 0, y: 1.36, h: 2.2, pitch: 5, yaw: -10, roll: -1 }], [12, { x: 0, y: 1.34, h: 1.94, pitch: 4, yaw: -16, roll: 1.5 }, 'out']]), T); ola(1 - E.io(pr(t, 8.32, 8.95)), T, -1); destellos(t, 8.8, 18, { y: 560 }); } },
  },
};
// ¡OLA → HOLA!: las tres letras se quedan flotando en la ola y la H cae justo cuando Fia saluda
function holaLetras(si, t) { const e = $('#ho'), a = at('01-ola', 'ola?', -0.06), on = (si === 0 && t >= a) || (si === 1 && t < 0.98); e.style.display = on ? '' : 'none'; if (!on) return; let S = 1; const x = si === 0 ? t - a : 3 - a + t, h = si === 1 ? E.back(pr(t, -0.03, 0.2), 2.4) : 0, u0 = E.expo(pr(x, 0, 0.26)), ch = [...e.children], w = ch.map((c) => c.offsetWidth * 0.84), L = [h, h, 1, 1, 1, 1], q = (i) => L[i]; const tot = w.reduce((s, z, i) => s + z * q(i), 0); S *= Math.min(1, 506 / (tot * S)); let X = 270 - tot / 2 * S;
  const sal = si === 1 ? pr(t, 0.76, 0.98) : 0; ch.forEach((c, i) => { const W1 = w[i] * q(i) * S, cx = X + W1 / 2; X += W1; const caeH = i === 1 ? lerp(-560, 0, E.back(pr(t, -0.02, 0.17), 0.9)) : 0, y = lerp(590, 470, si === 1 ? 1 : E.s(pr(x, 0.55, 1.2))) + 15 * Math.sin(x * 5 + i * 0.9) + caeH - 640 * E.in(sal), s = S * lerp(3, 1, u0) * (i < 2 ? (si === 0 ? 0.001 : i ? 1 : Math.max(0.001, h)) : 1) * (si === 1 ? 1 + 0.16 * Math.exp(-t / 0.08) : 1);
    c.style.opacity = cl(u0 * 3); c.style.transform = `translate(${cx}px,${y}px) translate(-50%,-50%) rotate(${5 * Math.sin(x * 4 + i)}deg) scale(${s})`; }); ch[5].firstChild.textContent = si === 1 ? '!' : '?'; }

// ------------------------------------------------------------------ un cuadro
let idx = -1, dados = new Set(), vuelve = 0;
window.setup = async (tl) => { TL = tl; await document.fonts.ready; await fotos([['fan', 3], ['solicitud', 55], ['mensaje', 5], ['misiones', 20]]);
  carU.map.value = await fetch('/tools/video/out/fundadores/app/tarjeta/carta.png').then((r) => r.blob()).then((b) => createImageBitmap(b, { imageOrientation: 'flipY' })).then((b) => { const t = new THREE.Texture(b); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 8; t.needsUpdate = true; return t; });
  for (const s of TL.scenes) { const d = document.createElement('div'); d.className = 'esc'; $('#ui').appendChild(d); CAPAS[s.id] = d; ESC[s.id].prep(s.id); }
  const h = document.createElement('div'); h.id = 'ho'; for (const c of ['¡', 'H', 'O', 'L', 'A', '?']) { const e = document.createElement('div'); e.className = 'k sun'; e.style.fontSize = '218px'; e.innerHTML = `<span${c === 'H' ? ' class="oro"' : ''}>${c}</span>`; h.appendChild(e); } $('#ui').appendChild(h); await Promise.all([800, 900].flatMap((w) => [document.fonts.load(`${w} 40px BC`), document.fonts.load(`italic ${w} 40px BC`)]));
  // letras más anchas que la pantalla: se encogen lo justo
  for (const [id, l] of Object.entries(PIEZAS)) { CAPAS[id].style.display = 'block'; for (const p of l) if (/^(k|pill)\b/.test(p.cls || '')) { p.e.style.display = ''; p.fit = Math.min(1, 524 / p.e.offsetWidth); } CAPAS[id].style.display = 'none'; } };
window.renderFrame = async (n, { skip = false } = {}) => {
  const T = n / FPS; let si = TL.scenes.findIndex((s) => T >= s.start - 1e-6 && T < s.start + s.dur - 1e-6); if (si < 0) si = TL.scenes.length - 1; const sc = TL.scenes[si], t = T - sc.start, S = ESC[sc.id];
  if (si !== idx) { idx = si; dados = new Set(); vuelve = 0; for (const [k, d] of Object.entries(CAPAS)) d.style.display = k === sc.id ? 'block' : 'none'; await S.inicio(); fia.sayAligned(sc.lip, { delay: sc.lead }); }
  sc.fia.forEach((e, k) => { if (dados.has(k) || t < e.t - 1e-6) return; dados.add(k); const [c, v] = e.what.includes(':') ? e.what.split(':') : [e.what]; if (c === 'face') { fia.setExpression(v); vuelve = v === 'neutral' ? 0 : t + (e.opt.dur || 1.8); } else if (c === 'st') fia.stance(v, e.opt.dur); else if (c === 'spin') fia.spin(+v); else if (c === 'jump') fia.jump({ height: +v }); else if (c === 'turn') fia.turnTo(+v); else fia.play(c, e.opt); });
  if (vuelve && t >= vuelve) { vuelve = 0; fia.setExpression(fia.anim.seq ? 'sonrisa' : 'neutral'); }
  limpia(); flash(0); barrido(0); rayU.t.value = T; await S.cuadro(t, T);
  if (!skip) { letras(sc.id, t, T); holaLetras(si, t); subs(sc, t); }
  fia.step(1 / FPS, { draw: !skip }); if (!skip) await new Promise((r) => requestAnimationFrame(() => r())); return { scene: sc.id, t };
};
window.preroll = (k) => { for (let i = 0; i < k; i++) fia.step(1 / FPS, { draw: false }); };
/** Para mirar una escena suelta sin recorrer las anteriores (solo pruebas). */
window.salta = async (id) => { const k = TL.scenes.findIndex((s) => s.id === id), S = TL.scenes[k]; if (k > 0 && k < 9) await ropa('uniform', 'studio'); body.place(0, 0); fia.stance('relax', 0.01); preroll(20); return Math.round(S.start * FPS); };
window.ready = true;
