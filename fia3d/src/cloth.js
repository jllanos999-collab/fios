// Tela de verdad para las mangas y la falda: tubos de partículas cosidas entre sí (Verlet + restricciones
// de distancia). La primera fila va sujeta al antebrazo o a la cadera; el resto cae por gravedad y choca con
// el cuerpo y el asiento. Los huesos J_Sec_*_Sleeve* y J_Sec_Skirt* del VRM siguen a las partículas, así
// la malla no cuesta nada extra.
import * as THREE from 'three';

export const CLOTH = {
  // damp: velocidad que queda en cada subpaso (tela ligera: se asienta sin rebotar) · shape: memoria de la forma por
  // fila (menos = cae más) · squash, bend: cuánto resiste a encogerse y doblarse (al estirarse resiste del todo) ·
  // open: la boca no se cierra más que esta fracción de su ancho · roll: cuánto puede recogerse hacia el codo
  sleeve: { gravity: 9.8, damp: 0.965, shape: [1, 0.028, 0.0095, 0.005], squash: 0.05, bend: 0.009, open: 0.55, roll: 0.55 },
  skirt: { gravity: 9.8, damp: 0.95, shape: [1, 0.08, 0.035, 0.02], squash: 0.12, bend: 0.02, open: 0, roll: 0, droop: 0.1 },
  jump: 0.15, margin: 0.006, iters: 4, step: 1 / 120,
};
const _v = new THREE.Vector3(), _a = new THREE.Vector3(), _b = new THREE.Vector3(), _d = new THREE.Vector3(), _t = new THREE.Vector3(), _n = new THREE.Vector3();
const _m3 = new THREE.Matrix3(), _m = new THREE.Matrix4(), _inv = new THREE.Matrix4(), _q = new THREE.Quaternion();

/** Marco (cuaternión) de una pieza de tela: d = hacia el puño, t = alrededor de la manga. */
function frame(d, t, out) {
  d.normalize(); t.addScaledVector(d, -t.dot(d)).normalize(); _n.crossVectors(d, t);
  return out.setFromRotationMatrix(_m.makeBasis(d, t, _n));
}

class Tube {
  /** root: hueso del que cuelga · name(columna, fila): nombre de cada hueso · NA columnas × NR filas */
  constructor(vrm, { root, hand, tip, side, name, NA, NR, cfg }) {
    Object.assign(this, { root, hand, tip, side, NA, NR, cfg, bones: [] });
    const rest = []; // posición en reposo de cada partícula, en el espacio del hueso raíz
    for (let i = 0; i < NR; i++) for (let j = 0; j < NA; j++) {
      const b = vrm.scene.getObjectByName(name(j, i === NR - 1 ? 'end' : '0' + (i + 1))); if (!b) throw new Error('faltan huesos de tela');
      const p = b.position.clone(); for (let o = b.parent; o !== root; o = o.parent) p.add(o.position);
      rest.push(p); this.bones.push(b);
    }
    this.rest = rest; const N = rest.length;
    // todos los huesos cuelgan directo del antebrazo: así cada uno se coloca justo en su partícula
    this.bones.forEach((b, k) => { this.root.add(b); b.position.copy(rest[k]); b.quaternion.identity(); b.matrixAutoUpdate = true; });
    this.f0 = []; for (let i = 0; i < NR - 1; i++) for (let j = 0; j < NA; j++) this.f0.push(this._frameOf((k, o) => o.copy(rest[k]), i, j, new THREE.Quaternion()).invert());
    if (cfg.droop) { // peso: la forma de reposo cae más recta que la modelada, sin cambiar su largo
      const c = rest.slice(0, NA).reduce((s, p) => s.add(p), new THREE.Vector3()).divideScalar(NA), o = rest.map((p) => p.clone());
      for (let k = NA; k < N; k++) {
        const w = o[k % NA], u = o[k - NA], d = o[k].clone().sub(u), l = d.length(), r = new THREE.Vector3(w.x - c.x, 0, w.z - c.z).normalize(), out = d.dot(r);
        d.addScaledVector(r, -out * cfg.droop); d.y = -Math.sqrt(Math.max(0, l * l - d.x * d.x - d.z * d.z)); rest[k].copy(rest[k - NA]).add(d);
      }
    }
    this.x = new Float64Array(N * 3); this.p = new Float64Array(N * 3); this.g0 = new Float64Array(N * 3); this.g1 = new Float64Array(N * 3);
    // costuras: [i, j, largo, rigidez al estirar, rigidez al encoger]
    this.con = []; const id = (i, j) => i * NA + ((j + NA) % NA);
    const link = (a, b, s, c) => this.con.push([a, b, rest[a].distanceTo(rest[b]), s, c]);
    for (let i = 0; i < NR; i++) for (let j = 0; j < NA; j++) {
      if (i < NR - 1) { link(id(i, j), id(i + 1, j), 1, 0.9); link(id(i, j), id(i + 1, j + 1), 0.12, 0.01); link(id(i, j), id(i + 1, j - 1), 0.12, 0.01); }
      if (i < NR - 2) link(id(i, j), id(i + 2, j), 0, 0.03);           // no se dobla en pico
      if (i > 0) { link(id(i, j), id(i, j + 1), 1, cfg.squash); link(id(i, j), id(i, j + 2), 0, cfg.bend); }
    }
    this.edges = []; for (let i = 0; i < NR; i++) for (let j = 0; j < NA; j++) { if (i > 0) this.edges.push([id(i, j), id(i, j + 1)]); if (i < NR - 1) this.edges.push([id(i, j), id(i + 1, j)]); }
    this.opp = []; if (cfg.open) for (let i = 1; i < NR; i++) for (let j = 0; j < NA / 2; j++) this.opp.push([id(i, j), id(i, j + NA / 2), rest[id(i, j)].distanceTo(rest[id(i, j + NA / 2)])]);
    if (hand) { const u = hand.position.clone().normalize(); this.ax = rest.map((p) => p.dot(u)); }
  }

  _frameOf(get, i, j, out) {
    const { NA } = this;
    const id = (r, c) => r * NA + ((c + NA) % NA);
    get(id(i + 1, j), _d).sub(get(id(i, j), _v));
    get(id(i + 1, j + 1), _t).sub(get(id(i + 1, j - 1), _v)).add(get(id(i, j + 1), _a)).sub(get(id(i, j - 1), _v));
    return frame(_d, _t, out);
  }

  _targets(out) {
    for (let k = 0; k < this.rest.length; k++) {
      _v.copy(this.rest[k]).applyMatrix4(this.root.matrixWorld);
      const w = this.legW && this.legW[k]; // falda: su forma de reposo acompaña a los muslos
      if (w && w[0] + w[1] > 0) { _t.copy(_v).multiplyScalar(1 - w[0] - w[1]); for (let i = 0; i < 2; i++) if (w[i]) { const top = (k % this.NA) * 3; _t.addScaledVector(_a.copy(this.legRest[i][k]).applyMatrix3(_m3.setFromMatrix4(this.thighs[i].up.matrixWorld)).add(_b.fromArray(out, top)), w[i]); } _v.copy(_t); }
      out[k * 3] = _v.x; out[k * 3 + 1] = _v.y; out[k * 3 + 2] = _v.z; }
  }

  reset() { this._targets(this.g1); this.g0.set(this.g1); this.x.set(this.g1); this.p.set(this.g1); }

  begin() {
    const { NA } = this;
    this.g0.set(this.g1); this._targets(this.g1);
    // salto brusco (carga, cambio de lugar): la tela empieza de nuevo en su forma en vez de dar un latigazo
    let far = 0; for (let k = 0; k < NA * 3; k += 3) far = Math.max(far, Math.hypot(this.g1[k] - this.g0[k], this.g1[k + 1] - this.g0[k + 1], this.g1[k + 2] - this.g0[k + 2]));
    if (far > CLOTH.jump) this.reset();
  }

  /** La manga puede recogerse hacia el codo, pero no darse la vuelta. */
  _roll() {
    if (!this.hand) return; const { NA } = this;
    const x = this.x, e = this.root.matrixWorld.elements, w = this.hand.matrixWorld.elements;
    let ux = w[12] - e[12], uy = w[13] - e[13], uz = w[14] - e[14]; const l = Math.hypot(ux, uy, uz); ux /= l; uy /= l; uz /= l;
    for (let k = NA; k < this.rest.length; k++) {
      const q = k * 3, s = (x[q] - e[12]) * ux + (x[q + 1] - e[13]) * uy + (x[q + 2] - e[14]) * uz, lim = this.ax[k % NA] + (this.ax[k] - this.ax[k % NA]) * this.cfg.roll;
      if (s < lim) { const d = (lim - s) * 0.5; x[q] += ux * d; x[q + 1] += uy * d; x[q + 2] += uz * d; }
    }
  }

  sub(u, h, caps, seat) {
    const { x, p, g0, g1, NA, cfg: C } = this, N = this.rest.length, gy = C.gravity * h * h;
    for (let k = 0; k < N; k++) {
      const s = C.shape[(k / NA) | 0];
      for (let c = 0; c < 3; c++) {
        const q = k * 3 + c, goal = g0[q] + (g1[q] - g0[q]) * u;
        if (k < NA) { p[q] = x[q] = goal; continue; }
        const v = (x[q] - p[q]) * C.damp; p[q] = x[q];
        x[q] += v + (goal - x[q]) * s - (c === 1 ? gy : 0);
      }
    }
    for (let it = 0; it < CLOTH.iters; it++) {
      for (const [a, b, L, s, c] of this.con) this._dist(a, b, L, s, c);
      for (const [a, b, L] of this.opp) this._dist(a, b, L * C.open, 0, 0.1);
      this._roll(); this._collide(caps); if (this.sin) this._outside(this.thighs); this._ground(seat);
    }
  }

  _dist(a, b, L, s, c) {
    const NA = this.NA, x = this.x, A = a * 3, B = b * 3, wa = a < NA ? 0 : 1, wb = b < NA ? 0 : 1; if (!(wa + wb)) return;
    const dx = x[B] - x[A], dy = x[B + 1] - x[A + 1], dz = x[B + 2] - x[A + 2], d = Math.sqrt(dx * dx + dy * dy + dz * dz) || 1e-9;
    const e = (d - L) / d * (d > L ? s : c) / (wa + wb); if (!e) return;
    x[A] += dx * e * wa; x[A + 1] += dy * e * wa; x[A + 2] += dz * e * wa; x[B] -= dx * e * wb; x[B + 1] -= dy * e * wb; x[B + 2] -= dz * e * wb;
  }

  /** Radio máximo del cuerpo que deja sitio al propio brazo: si el brazo está pegado al torso, la tela no sale disparada. */
  _room(c) {
    if (!this.hand) return 9;
    const e = this.root.matrixWorld.elements, w = this.hand.matrixWorld.elements, f = this.tip.matrixWorld.elements; let m = 9;
    const ax = c.p[0], ay = c.p[1], az = c.p[2], bx = c.p[3] - ax, by = c.p[4] - ay, bz = c.p[5] - az, l2 = bx * bx + by * by + bz * bz || 1e-9;
    for (let i = 0; i <= 4; i++) {
      const [A, B, k] = i < 3 ? [e, w, 0.3 + i * 0.35] : [w, f, i === 3 ? 0.5 : 1];
      const px = A[12] + (B[12] - A[12]) * k - ax, py = A[13] + (B[13] - A[13]) * k - ay, pz = A[14] + (B[14] - A[14]) * k - az;
      const t = Math.min(1, Math.max(0, (px * bx + py * by + pz * bz) / l2)); m = Math.min(m, Math.hypot(px - bx * t, py - by * t, pz - bz * t));
    }
    return m - 0.036;
  }

  /** Falda: cada pliegue se queda por fuera de su muslo (el de delante, encima al sentarse), aunque la pierna suba deprisa. */
  _outside(thighs) {
    const { x, NA } = this;
    for (const T of thighs) for (let k = NA; k < this.rest.length; k++) {
      const j = k % NA, sn = this.sin[j], cs = this.cos[j]; if (sn * T.side < -0.1 || cs < -0.35) continue;
      const q = k * 3, px = x[q] - T.o[0], py = x[q + 1] - T.o[1], pz = x[q + 2] - T.o[2], s = (px * T.d[0] + py * T.d[1] + pz * T.d[2]) / T.len;
      const g = Math.min(1, Math.max(0, (s + 0.02) / 0.12)); if (!g || s > 1.05) continue;
      const nx = sn * T.x[0] + cs * T.n[0], ny = sn * T.x[1] + cs * T.n[1], nz = sn * T.x[2] + cs * T.n[2], e = T.r - (px * nx + py * ny + pz * nz);
      if (e > 0) { const m = e * g * 0.6; x[q] += nx * m; x[q + 1] += ny * m; x[q + 2] += nz * m; for (let i = 0; i < 3; i++) this.p[q + i] += (x[q + i] - this.p[q + i]) * 0.25; }
    }
  }

  /** Apoyo en el asiento (seat = {x, y, z, c, n, w, d}: caja girada) y en el suelo. */
  _ground(seat) {
    const x = this.x, p = this.p;
    for (let q = this.NA * 3; q < x.length; q += 3) {
      let y = 0.008;
      if (seat) { const dx = x[q] - seat.x, dz = x[q + 2] - seat.z, a = dx * seat.c - dz * seat.n, b = dx * seat.n + dz * seat.c; if (Math.abs(a) < seat.w && Math.abs(b) < seat.d && x[q + 1] > seat.y - 0.12) y = seat.y + 0.008; }
      if (x[q + 1] < y) { x[q + 1] = y; p[q] += (x[q] - p[q]) * 0.4; p[q + 2] += (x[q + 2] - p[q + 2]) * 0.4; p[q + 1] = y; }
    }
  }

  _collide(caps) {
    const { x, p, NA } = this;
    for (const c0 of caps) {
      const c = c0.own ? (c0.own === this.side ? c0 : { p: c0.p, r: c0.r }) : c0; const ax = c.p[0], ay = c.p[1], az = c.p[2], bx = c.p[3] - ax, by = c.p[4] - ay, bz = c.p[5] - az, l2 = bx * bx + by * by + bz * bz || 1e-9, r = Math.min(c.r, c.own ? 9 : this._room(c)) + CLOTH.margin; if (r <= CLOTH.margin) continue;
      for (let k = NA; k < this.rest.length; k++) {
        const q = k * 3; let px = x[q] - ax, py = x[q + 1] - ay, pz = x[q + 2] - az;
        const t = Math.min(1, Math.max(0, (px * bx + py * by + pz * bz) / l2)); px -= bx * t; py -= by * t; pz -= bz * t;
        const d2 = px * px + py * py + pz * pz; if (d2 >= r * r) continue;
        const d = Math.sqrt(d2) || 1e-9, e = (r - d) / d; x[q] += px * e; x[q + 1] += py * e; x[q + 2] += pz * e;
        for (let i = 0; i < 3; i++) p[q + i] += (x[q + i] - p[q + i]) * 0.3; // roce
      }
      // el propio brazo también choca con las costuras (a la mitad entre dos puntos): no se sale entre los puntos
      if (!this.hand || c0.own === this.side) for (const [i, j] of this.edges) {
        const a = i * 3, b = j * 3; let px = (x[a] + x[b]) / 2 - ax, py = (x[a + 1] + x[b + 1]) / 2 - ay, pz = (x[a + 2] + x[b + 2]) / 2 - az;
        const t = Math.min(1, Math.max(0, (px * bx + py * by + pz * bz) / l2)); px -= bx * t; py -= by * t; pz -= bz * t;
        const d = Math.hypot(px, py, pz) || 1e-9; if (d >= r) continue;
        const wa = i < NA ? 0 : 1, wb = j < NA ? 0 : 1, e = (r - d) / d * 2 / (wa + wb);
        x[a] += px * e * wa; x[a + 1] += py * e * wa; x[a + 2] += pz * e * wa; x[b] += px * e * wb; x[b + 1] += py * e * wb; x[b + 2] += pz * e * wb;
      }
    }
  }

  apply() {
    const { NA, NR } = this;
    _inv.copy(this.root.matrixWorld).invert(); const x = this.x;
    const get = (k, o) => o.set(x[k * 3], x[k * 3 + 1], x[k * 3 + 2]).applyMatrix4(_inv);
    for (let i = 0; i < NR; i++) for (let j = 0; j < NA; j++) {
      const k = i * NA + j, b = this.bones[k]; get(k, b.position);
      if (i < NR - 1) { this._frameOf(get, i, j, _q); b.quaternion.copy(_q).multiply(this.f0[k]); }
      b.updateMatrixWorld(true);
    }
  }
}

export class FiaCloth {
  constructor(vrm) {
    this.vrm = vrm; const h = vrm.humanoid, B = (n) => h.getRawBoneNode(n), sec = (n) => vrm.scene.getObjectByName(n);
    // los resortes de las mangas del VRM (para otros visores) dejan paso a la tela
    const sm = vrm.springBoneManager; if (sm) for (const j of [...sm.joints]) if (/_(Sleeve|Skirt)\d/.test(j.bone.name)) sm.deleteJoint(j);
    vrm.scene.updateMatrixWorld(true);
    const sl = (side, S) => new Tube(vrm, { root: B(side + 'LowerArm'), hand: B(side + 'Hand'), tip: B(side + 'MiddleProximal'), side, name: (j, i) => `J_Sec_${S}_Sleeve${j}_${i}`, NA: 8, NR: 4, cfg: CLOTH.sleeve });
    this.sleeves = [sl('left', 'L'), sl('right', 'R')];
    this.skirt = new Tube(vrm, { root: B('hips'), name: (j, i) => `J_Sec_Skirt${String(j).padStart(2, '0')}_${i}`, NA: 12, NR: 4, cfg: CLOTH.skirt });
    // ángulo de cada pliegue (0 = delante) y ejes de cada muslo
    const hc = this.skirt.rest.slice(0, 12).reduce((a, p) => a.add(p), new THREE.Vector3()).divideScalar(12), hq = new THREE.Quaternion(); B('hips').getWorldQuaternion(hq);
    const rel = this.skirt.rest.slice(0, 12).map((p) => p.clone().sub(hc).applyQuaternion(hq)); this.skirt.sin = rel.map((p) => p.x / Math.hypot(p.x, p.z)); this.skirt.cos = rel.map((p) => p.z / Math.hypot(p.x, p.z));
    this.skirt.thighs = [['left', 1], ['right', -1]].map(([s, side]) => { const up = B(s + 'UpperLeg'), q = up.getWorldQuaternion(new THREE.Quaternion()).invert(); return { up, lo: B(s + 'LowerLeg'), side, r: 0.094, lx: new THREE.Vector3(1, 0, 0).applyQuaternion(q), ln: new THREE.Vector3(0, 0, 1).applyQuaternion(q), o: [], d: [], x: [], n: [], len: 1 }; });
    const sk = this.skirt; sk.legRest = sk.thighs.map((T) => { const m = new THREE.Matrix3().setFromMatrix4(T.up.matrixWorld.clone().invert().multiply(sk.root.matrixWorld)); return sk.rest.map((p, k) => p.clone().sub(sk.rest[k % 12]).applyMatrix3(m)); });
    sk.legW = sk.rest.map((_, k) => { const i = (k / 12) | 0, j = k % 12, f = [0, 0.8, 0.88, 0.92][i] * Math.min(1, Math.max(0, (sk.cos[j] + 0.75) / 0.9)), l = Math.min(1, Math.max(0, 0.5 + sk.sin[j] * 1.2)); return [f * l, f * (1 - l)]; });
    this.tubes = [...this.sleeves, this.skirt]; this.seat = null;
    // cápsulas del cuerpo: [hueso A, desvío, hueso B, desvío, radio] (desvíos en metros, ejes del mundo en reposo)
    this.caps = [];
    const cap = (a, oa, b, ob, r, own) => { if (!a || !b) return; const l = (n, o) => { const m = n.matrixWorld.clone().invert(); return new THREE.Vector3().setFromMatrixPosition(n.matrixWorld).add(_v.set(...o)).applyMatrix4(m); };
      this.caps.push({ a, b, la: l(a, oa), lb: l(b, ob), r, own, p: new Float64Array(6), q0: new Float64Array(6), q1: new Float64Array(6) }); };
    for (const [s, x] of [['left', 1], ['right', -1]]) {
      cap(B(s + 'LowerArm'), [0, 0, 0], B(s + 'Hand'), [0, 0, 0], 0.031, s); cap(B(s + 'Hand'), [0, 0, 0], B(s + 'MiddleProximal'), [0, 0, 0], 0.034, s);
      cap(B(s + 'MiddleProximal'), [0, 0, 0], B(s + 'MiddleDistal'), [0, 0, 0], 0.024, s);
      cap(B(s + 'UpperArm'), [0, 0, 0], B(s + 'LowerArm'), [0, 0, 0], 0.04, s);
      cap(B('upperChest'), [0.045 * x, 0.06, 0], B('chest'), [0.045 * x, 0, 0], 0.085); cap(B('chest'), [0.04 * x, 0, 0], B('hips'), [0.045 * x, 0, 0], 0.088);
      cap(sec(`J_Sec_${x > 0 ? 'L' : 'R'}_Bust1`), [0.008 * x, 0.028, 0.005], sec(`J_Sec_${x > 0 ? 'L' : 'R'}_Bust1`), [0.008 * x, 0.028, 0.005], 0.082);
      cap(B('hips'), [0.045 * x, 0.02, 0], B('hips'), [0.06 * x, -0.09, 0], 0.1); // falda
      cap(B(s + 'UpperLeg'), [0, -0.03, 0], B(s + 'LowerLeg'), [0, 0, 0], 0.085);
    }
    cap(B('head'), [0, 0.08, 0.01], B('head'), [0, 0.13, 0], 0.125);
    // la falda choca solo con piernas y cadera
    const all = this.caps; this.caps = []; const cs = this.caps;
    for (const [s, x] of [['left', 1], ['right', -1]]) {
      cap(B(s + 'UpperLeg'), [0, 0.0, 0], B(s + 'LowerLeg'), [0, 0.02, 0], 0.088);
      cap(B('hips'), [0.05 * x, -0.03, -0.035], B('hips'), [0.05 * x, -0.045, -0.035], 0.098);
      cap(B(s + 'UpperLeg'), [0, -0.05, -0.02], B(s + 'UpperLeg'), [0, -0.12, -0.015], 0.092);
    }
    this.caps = all; this.legCaps = cs; this.allCaps = [...all, ...cs];
    this.reset();
  }

  _caps(k) {
    for (const c of this.allCaps) { _a.copy(c.la).applyMatrix4(c.a.matrixWorld).toArray(c[k], 0); _b.copy(c.lb).applyMatrix4(c.b.matrixWorld).toArray(c[k], 3); }
  }

  reset() { this.vrm.scene.updateMatrixWorld(true); this._caps('q1'); for (const s of this.tubes) s.reset(); }

  /** Avanza la tela dt segundos (siempre en subpasos fijos: igual a 30, 60 o 120 cuadros por segundo). */
  update(dt) {
    if (!(dt > 0)) return;
    this.vrm.scene.updateMatrixWorld(true);
    for (const c of this.allCaps) c.q0.set(c.q1); this._caps('q1');
    const n = Math.min(12, Math.max(1, Math.round(dt / CLOTH.step))), h = Math.min(dt / n, 1 / 90);
    for (const T of this.skirt.thighs) {
      _a.setFromMatrixPosition(T.up.matrixWorld).toArray(T.o); _b.setFromMatrixPosition(T.lo.matrixWorld).sub(_a); T.len = _b.length(); _b.normalize().toArray(T.d);
      T.up.getWorldQuaternion(_q); _v.copy(T.lx).applyQuaternion(_q); _v.addScaledVector(_b, -_v.dot(_b)).normalize().toArray(T.x); _v.copy(T.ln).applyQuaternion(_q); _v.addScaledVector(_b, -_v.dot(_b)).normalize().toArray(T.n);
    }
    for (const s of this.tubes) s.begin();
    for (let i = 1; i <= n; i++) {
      const u = i / n; for (const c of this.allCaps) for (let k = 0; k < 6; k++) c.p[k] = c.q0[k] + (c.q1[k] - c.q0[k]) * u;
      this.skirt.sub(u, h, this.legCaps, this.seat); for (const s of this.sleeves) s.sub(u, h, this.caps, this.seat);
    }
    for (const s of this.tubes) s.apply();
  }
}
