// Telas de superficie suave (mangas y chaqueta). Una rejilla fina de partículas cosidas entre sí cae por gravedad y
// choca con el cuerpo; la malla la sigue con B-splines que calcula la tarjeta gráfica, así los pliegues salen redondos
// y no hacen falta huesos. Las rejillas vienen dentro del modelo (extras "fiaCloth", ver tools/blender/fia_rt.py).
import * as THREE from 'three';

export const DRAPE = {
  step: 1 / 120, iters: 4, maxSub: 12, jump: 0.15,
  sleeve: {
    gravity: 9.8, damp: 0.972, // damp: velocidad que queda en cada subpaso
    carry: 0.6,                // parte del movimiento del brazo que la tela acompaña sin retraso (0 = todo es inercia)
    mem: [1, 0.22, 0.05, 0.012, 0.004, 0.0025, 0.002, 0.002, 0.002], // memoria de su forma, por fila (desde el codo al puño)
    warp: 0.3, weft: 0.1,      // cuánto resiste a encogerse a lo largo y alrededor (al estirarse resiste del todo)
    shear: [0.12, 0.01], bendV: 0.05, bendU: 0.05,
    open: 0.36,                // la boca no se cierra más que esta fracción de su ancho
    roll: 0.5,                 // al levantar el brazo puede recogerse hacia el codo hasta esta fracción de su largo
    margin: 0.007, own: 0.004, // separación de la piel (y extra con su propio brazo)
  },
  // paño de la chaqueta de playa: cosido a las dos mangas, cuelga libre por la espalda
  cape: { gravity: 9.8, damp: 0.965, carry: 0.55, lift: 0.35, mem: [0], warp: 0.35, weft: 0.12, shear: [0.25, 0.02], bendV: 0.06, bendU: 0.09, margin: 0.012, settle: 1.2, side: [1, 1, 1, 1, 0.6, 0.25] }, // side: cuánto obliga a cada columna la regla _between · lift: no sube más que esto (fracción de su largo) sobre su costura
};
const _v = new THREE.Vector3(), _a = new THREE.Vector3(), _b = new THREE.Vector3(), _inv = new THREE.Matrix4();

// B-spline cúbica uniforme: pesos y derivadas
const W = (t, o) => { const s = 1 - t; o[0] = s * s * s / 6; o[1] = (3 * t * t * t - 6 * t * t + 4) / 6; o[2] = (-3 * t * t * t + 3 * t * t + 3 * t + 1) / 6; o[3] = t * t * t / 6; return o; };
const D = (t, o) => { const s = 1 - t; o[0] = -s * s / 2; o[1] = (3 * t * t - 4 * t) / 2; o[2] = (-3 * t * t + 2 * t + 1) / 2; o[3] = t * t / 2; return o; };

const VERT_PARS = /* glsl */ `
  attribute vec4 fcA; attribute vec4 fcB; attribute vec4 fcN; uniform highp sampler2D fcTex;
  vec4 fcW( float t ) { float s = 1.0 - t; return vec4( s * s * s, 3.0 * t * t * t - 6.0 * t * t + 4.0, - 3.0 * t * t * t + 3.0 * t * t + 3.0 * t + 1.0, t * t * t ) / 6.0; }
  vec4 fcD( float t ) { float s = 1.0 - t; return vec4( - s * s, 3.0 * t * t - 4.0 * t, - 3.0 * t * t + 2.0 * t + 1.0, t * t ) * 0.5; }
`;
const VERT_NORMAL = /* glsl */ `
  vec3 fcPos = vec3( 0.0 );
  if ( fcA.w > 0.0 ) {
    int fk = int( fcA.x + 0.5 ), fu = fk % 64, fv = fk / 64;
    vec4 wu = fcW( fcA.y ), du = fcD( fcA.y ), wv = fcW( fcA.z ), dv = fcD( fcA.z );
    vec3 S = vec3( 0.0 ), Su = vec3( 0.0 ), Sv = vec3( 0.0 );
    for ( int k = 0; k < 4; k ++ ) {
      mat4x3 P = mat4x3( texelFetch( fcTex, ivec2( fu, fv + k ), 0 ).xyz, texelFetch( fcTex, ivec2( fu + 1, fv + k ), 0 ).xyz, texelFetch( fcTex, ivec2( fu + 2, fv + k ), 0 ).xyz, texelFetch( fcTex, ivec2( fu + 3, fv + k ), 0 ).xyz );
      vec3 r = P * wu; S += r * wv[ k ]; Su += P * du * wv[ k ]; Sv += r * dv[ k ];
    }
    vec3 fT = normalize( Su + 1e-9 ), fNn = normalize( cross( Su, Sv ) + 1e-9 ), fB = cross( fNn, fT );
    fcPos = S + fT * fcB.x + fB * fcB.y + fNn * fcB.z;
    objectNormal = normalize( mix( normalize( objectNormal ), fT * fcN.x + fB * fcN.y + fNn * fcN.z, fcA.w ) );
  }
`;
const VERT_POS = 'if ( fcA.w > 0.0 ) transformed = mix( transformed, fcPos, fcA.w );';

/** Una rejilla de tela. */
class Grid {
  constructor(vrm, def, cfg) {
    Object.assign(this, { def, cfg, NA: def.NA, NR: def.NR, wrap: def.wrap, side: def.side === 'L' ? 'left' : def.side === 'R' ? 'right' : null });
    const { NA, NR } = this, N = (this.N = NA * NR), id = (i, j) => i * NA + (this.wrap ? (j + NA) % NA : j);
    this.root = vrm.scene.getObjectByName(def.root); this.R = Float64Array.from(def.p); this.w = new Float64Array(N).fill(1); const rest = Array.from({ length: N }, (_, k) => new THREE.Vector3().fromArray(this.R, k * 3).applyMatrix4(vrm.scene.matrixWorld));
    if (def.pins) { // sujeta por puntos sueltos, cada uno a los huesos de la piel que tiene debajo
      const nodes = {}, bone = (n) => (nodes[n] ||= vrm.scene.getObjectByName(n)); this.pins = def.pins; for (const k of def.pins) this.w[k] = 0;
      this.rest = rest; this.restInv = this.root.matrixWorld.clone().invert();
      this.skin = def.skin.map((ws, k) => { const t = ws.reduce((a, q) => a + q[1], 0); return ws.map(([n, w]) => [bone(n), w / t, rest[k].clone().applyMatrix4(_inv.copy(bone(n).matrixWorld).invert())]); });
    } else {
      _inv.copy(this.root.matrixWorld).invert(); this.local = rest.map((p) => p.applyMatrix4(_inv)); this.pins = Array.from({ length: NA }, (_, j) => j); for (const j of this.pins) this.w[j] = 0;
    }
    this.mem = Float64Array.from({ length: N }, (_, k) => cfg.mem[Math.min(cfg.mem.length - 1, (k / NA) | 0)]);
    for (const n of ['x', 'p', 'g0', 'g1']) this[n] = new Float64Array(N * 3);
    // costuras: a, b, largo, rigidez al estirar y al encoger
    const C = [], len = (a, b) => Math.hypot(this.R[a * 3] - this.R[b * 3], this.R[a * 3 + 1] - this.R[b * 3 + 1], this.R[a * 3 + 2] - this.R[b * 3 + 2]);
    const link = (a, b, s, c, k = 1) => { if (this.w[a] + this.w[b] > 0) C.push([a, b, len(a, b) * k, s, c]); };
    for (let i = 0; i < NR; i++) for (let j = 0; j < NA; j++) {
      const r = this.wrap || j < NA - 1, r2 = this.wrap || j < NA - 2;
      if (i < NR - 1) { link(id(i, j), id(i + 1, j), 1, cfg.warp); if (r) { link(id(i, j), id(i + 1, j + 1), ...cfg.shear); link(id(i, j + 1), id(i + 1, j), ...cfg.shear); } }
      if (i < NR - 2) link(id(i, j), id(i + 2, j), 0, cfg.bendV);
      if (r) link(id(i, j), id(i, j + 1), 1, cfg.weft);
      if (r2) link(id(i, j), id(i, j + 2), 0, cfg.bendU);
    }
    if (cfg.open && this.wrap) for (let i = 1; i < NR; i++) for (let j = 0; j < NA / 2; j++) link(id(i, j), id(i, j + NA / 2), 0, 0.12, cfg.open);
    this.nc = C.length; this.ci = Int32Array.from(C.flatMap((c) => [c[0] * 3, c[1] * 3])); this.cl = Float64Array.from(C.map((c) => c[2])); this.cs = Float64Array.from(C.map((c) => c[3])); this.cc = Float64Array.from(C.map((c) => c[4]));
    this.near = []; this.sideOf = new Map(); // de qué lado de su propio brazo está cada partícula (ver _armSide)
  }

  /** Brazo propio: para recoger la manga hacia el codo y dejarle sitio junto al torso. */
  setArm(hand, tip) {
    this.hand = hand; this.tip = tip; const u = hand.position.clone(); // eje del antebrazo en el espacio del hueso
    for (let o = hand.parent; o && o !== this.root; o = o.parent) u.applyMatrix4(o.matrix); u.normalize(); this.ax = this.local.map((p) => p.dot(u));
  }

  /** Chaqueta: brazos entre los que cuelga. */
  setArms(caps, h) {
    this.arms = [['left', -1], ['right', 1]].map(([s, dir]) => {
      const up = h.getRawBoneNode(s + 'UpperArm'), m = new Float64Array(this.NA); this.cfg.side.forEach((k, i) => { m[dir > 0 ? i : this.NA - 1 - i] = k; });
      return { up, m, down: new THREE.Vector3(0, -1, 0).applyQuaternion(up.getWorldQuaternion(new THREE.Quaternion()).invert()), dir: new THREE.Vector3(), seg: caps.filter((c) => c.own === s).map((c) => ({ c, r: c.r })) };
    });
  }

  _goals(out) {
    if (this.local) { const m = this.root.matrixWorld; for (let k = 0; k < this.N; k++) _v.copy(this.local[k]).applyMatrix4(m).toArray(out, k * 3); return; }
    for (const k of this.pins) { _v.set(0, 0, 0); for (const [b, w, p] of this.skin[k]) _v.addScaledVector(_a.copy(p).applyMatrix4(b.matrixWorld), w); _v.toArray(out, k * 3); } // (el resto no tiene memoria de forma)
  }

  /** Chaqueta: colgada recta desde los dos brazos, tal como estén ahora. */
  _hang(out) {
    const { NA, NR, rest, pins } = this, e = _inv.multiplyMatrices(this.root.matrixWorld, this.restInv).elements, yaw = Math.atan2(e[8], e[10]), up = new THREE.Vector3(0, 1, 0), n = pins.length / 2, a = pins[n - 1], b = pins[n];
    const off = (i, j) => _b.copy(rest[i]).sub(rest[j]).applyAxisAngle(up, yaw);
    for (let j = a + 1; j < b; j++) { const t = (j - a) / (b - a); _v.copy(rest[j]).addScaledVector(rest[a], t - 1).addScaledVector(rest[b], -t).applyAxisAngle(up, yaw); for (let c = 0; c < 3; c++) out[j * 3 + c] = out[a * 3 + c] * (1 - t) + out[b * 3 + c] * t + _v.getComponent(c); }
    for (let k = NA; k < NA * NR; k++) { const j = k % NA; off(k, j); for (let c = 0; c < 3; c++) out[k * 3 + c] = out[j * 3 + c] + _b.getComponent(c); }
  }

  reset() { this.sideOf.clear(); this.fix = 0; this._goals(this.g1); if (!this.local) this._hang(this.g1); this.g0.set(this.g1); this.x.set(this.g1); this.p.set(this.g1); this.fresh = this.cfg.settle || 0; }

  begin(caps) {
    const { g0, g1, x, N } = this; g0.set(g1); this._goals(g1);
    // salto brusco (carga, cambio de lugar): la tela empieza de nuevo en su forma en vez de dar un latigazo
    let far = 0; for (const k of this.pins) { const q = k * 3; far = Math.max(far, Math.hypot(g1[q] - g0[q], g1[q + 1] - g0[q + 1], g1[q + 2] - g0[q + 2])); }
    if (far > DRAPE.jump) { this.reset(); for (const c of caps) c.q0.set(c.q1); }
    // solo se prueban los choques con lo que está cerca
    let cx = 0, cy = 0, cz = 0; for (let q = 0; q < N * 3; q += 3) { cx += x[q]; cy += x[q + 1]; cz += x[q + 2]; } cx /= N; cy /= N; cz /= N;
    let r = 0; for (let q = 0; q < N * 3; q += 3) r = Math.max(r, Math.hypot(x[q] - cx, x[q + 1] - cy, x[q + 2] - cz)); r += 0.06 + far;
    this.near.length = 0;
    if (this.arms) for (const A of this.arms) {
      A.dir.copy(A.down).transformDirection(A.up.matrixWorld);
      for (const s of A.seg) { // sitio que hay entre el brazo y el torso
        let m = 9; const q = s.c.q1; for (const c of caps) if (!c.own) for (const t of [0.25, 0.6, 1]) m = Math.min(m, segDist(c.q1, q[0] + (q[3] - q[0]) * t, q[1] + (q[4] - q[1]) * t, q[2] + (q[5] - q[2]) * t) - c.r);
        s.r = Math.min(s.c.r + 0.004, Math.max(0.004, m - this.cfg.margin));
      }
    }
    for (const c of caps) {
      if (this.arms && c.own) continue;
      const own = this.side && c.own === this.side; if (segDist(c.q1, cx, cy, cz) > r + c.r && segDist(c.q0, cx, cy, cz) > r + c.r) continue;
      const R = own ? c.r + this.cfg.own : Math.min(c.r, this._room(c)); if (R > 0) this.near.push({ c, r: R + this.cfg.margin, own });
    }
  }

  /** Radio máximo del cuerpo que deja sitio al propio brazo: si el brazo está pegado al torso, la tela no sale disparada. */
  _room(c) {
    if (!this.hand) return 9;
    const e = this.root.matrixWorld.elements, w = this.hand.matrixWorld.elements, f = this.tip.matrixWorld.elements; let m = 9;
    for (let i = 0; i <= 4; i++) { const [A, B, k] = i < 3 ? [e, w, 0.2 + i * 0.4] : [w, f, i === 3 ? 0.5 : 1]; m = Math.min(m, segDist(c.q1, A[12] + (B[12] - A[12]) * k, A[13] + (B[13] - A[13]) * k, A[14] + (B[14] - A[14]) * k)); }
    return m - 0.036;
  }

  sub(u, n, h, seat) {
    const { x, p, g0, g1, w, mem, N, cfg } = this, gy = cfg.gravity * h * h, damp = cfg.damp, cf = cfg.carry / n;
    for (let k = 0, q = 0; k < N; k++) for (let c = 0; c < 3; c++, q++) {
      const goal = g0[q] + (g1[q] - g0[q]) * u; if (!w[k]) { p[q] = x[q] = goal; continue; }
      const mv = (g1[q] - g0[q]) * cf; x[q] += mv; p[q] += mv; // la tela acompaña en parte al brazo
      const v = (x[q] - p[q]) * damp; p[q] = x[q]; x[q] += v + (goal - x[q]) * (this.fix > 0 ? Math.max(mem[k], 0.14) : mem[k]) - (c === 1 ? gy : 0);
    }
    for (let it = 0; it < DRAPE.iters; it++) {
      const { ci, cl, cs, cc, nc } = this;
      for (let k = 0; k < nc; k++) {
        const A = ci[k * 2], B = ci[k * 2 + 1], dx = x[B] - x[A], dy = x[B + 1] - x[A + 1], dz = x[B + 2] - x[A + 2], d = Math.sqrt(dx * dx + dy * dy + dz * dz) || 1e-9, L = cl[k], s = d > L ? cs[k] : cc[k];
        if (!s) continue; const wa = w[A / 3], wb = w[B / 3], e = (d - L) / d * s / (wa + wb);
        x[A] += dx * e * wa; x[A + 1] += dy * e * wa; x[A + 2] += dz * e * wa; x[B] -= dx * e * wb; x[B + 1] -= dy * e * wb; x[B + 2] -= dz * e * wb;
      }
      if (this.hand) this._roll();
      if (this.arms) { this._between(); this._lift(); }
      for (const o of this.near) if (!o.own) this._collide(o.c.p, o.r);
      if (!(this.fix > 0)) for (const o of this.near) if (o.own) this._armSide(o.c, o.r); // el propio brazo, lo último: nadie empuja la tela a través de él
      this._ground(seat);
    }
    if (this.fix > 0) this.fix -= h; else if (this.hand) for (const o of this.near) if (o.own) this._armSide(o.c, o.r, true);
  }

  /** La manga puede recogerse hacia el codo, pero no darse la vuelta. */
  _roll() {
    const { x, NA, N, ax, cfg } = this, e = this.root.matrixWorld.elements, w = this.hand.matrixWorld.elements;
    let ux = w[12] - e[12], uy = w[13] - e[13], uz = w[14] - e[14]; const l = Math.hypot(ux, uy, uz); ux /= l; uy /= l; uz /= l;
    for (let k = NA; k < N; k++) {
      const q = k * 3, s = (x[q] - e[12]) * ux + (x[q + 1] - e[13]) * uy + (x[q + 2] - e[14]) * uz, a0 = ax[k % NA], lim = a0 + (ax[k] - a0) * cfg.roll;
      if (s < lim) { const d = (lim - s) * 0.5; x[q] += ux * d; x[q + 1] += uy * d; x[q + 2] += uz * d; }
    }
  }

  /** Chaqueta: al girar o saltar se abre y ondea, pero no se da la vuelta por encima de su borde. */
  _lift() {
    const { x, p, N, NA, NR, cfg } = this, L = this.def.p[1] - this.def.p[(N - NA) * 3 + 1];
    for (let k = NA; k < N; k++) { const q = k * 3 + 1, i = (k / NA) | 0, top = x[(k % NA) * 3 + 1] - L * cfg.lift * i / (NR - 1); if (x[q] > top) { x[q] += (top - x[q]) * 0.5; p[q] += (x[q] - p[q]) * 0.5; } }
  }

  /** Chaqueta: la tela de cada lado se queda entre su brazo y el torso (o cuelga debajo si lo levanta); nunca lo cruza por fuera. */
  _between() {
    const { x, p, w, N, NA } = this;
    for (const { m, dir, seg } of this.arms) for (let n = 0; n < seg.length; n++) {
      const { c, r } = seg[n], a = c.p, bx = a[3] - a[0], by = a[4] - a[1], bz = a[5] - a[2], l2 = bx * bx + by * by + bz * bz || 1e-9, al = (dir.x * bx + dir.y * by + dir.z * bz) / l2;
      let ix = dir.x - bx * al, iy = dir.y - by * al, iz = dir.z - bz * al; const il = Math.hypot(ix, iy, iz); if (il < 0.35) continue; ix /= il; iy /= il; iz /= il; // hacia el torso
      const t0 = c.r > 0.039 ? 0.35 : 0; // (del brazo, solo desde donde empieza la manga)
      for (let k = NA, q = NA * 3; k < N; k++, q += 3) {
        const mk = m[k % NA]; if (!mk) continue; let px = x[q] - a[0], py = x[q + 1] - a[1], pz = x[q + 2] - a[2]; const t = (px * bx + py * by + pz * bz) / l2; if (t < t0 || t > 1) continue;
        px -= bx * t; py -= by * t; pz -= bz * t; const u = px * ix + py * iy + pz * iz, f = Math.sqrt(Math.max(0, px * px + py * py + pz * pz - u * u)), g = f < r ? Math.sqrt(r * r - f * f) : r - f;
        if (u >= g) continue; const e = (g - u) * mk * 0.6; x[q] += ix * e; x[q + 1] += iy * e; x[q + 2] += iz * e; for (let i = 0; i < 3; i++) p[q + i] += (x[q + i] - p[q + i]) * 0.4;
      }
    }
  }

  _collide(c, r) {
    const { x, p, w, N } = this, ax = c[0], ay = c[1], az = c[2], bx = c[3] - ax, by = c[4] - ay, bz = c[5] - az, l2 = bx * bx + by * by + bz * bz || 1e-9, r2 = r * r;
    for (let k = 0, q = 0; k < N; k++, q += 3) {
      if (!w[k]) continue; let px = x[q] - ax, py = x[q + 1] - ay, pz = x[q + 2] - az;
      let t = (px * bx + py * by + pz * bz) / l2; t = t < 0 ? 0 : t > 1 ? 1 : t; px -= bx * t; py -= by * t; pz -= bz * t;
      const d2 = px * px + py * py + pz * pz; if (d2 >= r2) continue;
      const d = Math.sqrt(d2) || 1e-9, e = (r - d) / d; x[q] += px * e; x[q + 1] += py * e; x[q + 2] += pz * e;
      p[q] += (x[q] - p[q]) * 0.3; p[q + 1] += (x[q + 1] - p[q + 1]) * 0.3; p[q + 2] += (x[q + 2] - p[q + 2]) * 0.3; // roce
    }
  }

  /** Propio brazo: cada punto de la manga recuerda de qué lado está, así un movimiento rápido no lo pasa al otro lado. */
  _armSide(cap, r, keep) {
    const { x, p, w, N } = this, c = cap.p, ax = c[0], ay = c[1], az = c[2], bx = c[3] - ax, by = c[4] - ay, bz = c[5] - az, l2 = bx * bx + by * by + bz * bz || 1e-9, far = r * 2.6;
    let U = this.sideOf.get(cap); if (!U) this.sideOf.set(cap, (U = new Float64Array(N * 3)));
    for (let k = 0, q = 0; k < N; k++, q += 3) {
      if (!w[k]) continue; let px = x[q] - ax, py = x[q + 1] - ay, pz = x[q + 2] - az;
      let t = (px * bx + py * by + pz * bz) / l2; const inside = t > 0 && t < 1; t = t < 0 ? 0 : t > 1 ? 1 : t; px -= bx * t; py -= by * t; pz -= bz * t;
      const d2 = px * px + py * py + pz * pz, d = Math.sqrt(d2) || 1e-9;
      if (keep) { if (inside) { U[q] = px / d; U[q + 1] = py / d; U[q + 2] = pz / d; } else U[q] = U[q + 1] = U[q + 2] = 0; continue; }
      const ux = U[q], uy = U[q + 1], uz = U[q + 2], a = px * ux + py * uy + pz * uz, crossed = inside && a < 0 && d < far;
      if (d >= r && !crossed) continue;
      let ex, ey, ez; // de vuelta a su lado, hasta la superficie del brazo
      if (crossed || (inside && a > 0 && d < r * 0.5)) { const sx = px - ux * a, sy = py - uy * a, sz = pz - uz * a, s2 = Math.min(1, r / (Math.hypot(sx, sy, sz) || 1e-9)), m = Math.sqrt(Math.max(0, r * r - (d2 - a * a) * s2 * s2)); ex = ux * m + sx * s2 - px; ey = uy * m + sy * s2 - py; ez = uz * m + sz * s2 - pz; }
      else { const m = (r - d) / d; ex = px * m; ey = py * m; ez = pz * m; }
      x[q] += ex; x[q + 1] += ey; x[q + 2] += ez; for (let i = 0; i < 3; i++) p[q + i] += (x[q + i] - p[q + i]) * (crossed ? 0.8 : 0.3); // roce
    }
  }

  /** ¿El antebrazo atraviesa la tela? (cruces del eje codo-muñeca con la manga) */
  pierced() {
    const { x, NA, NR } = this, e = this.root.matrixWorld.elements, h = this.hand.matrixWorld.elements; let dx = h[12] - e[12], dy = h[13] - e[13], dz = h[14] - e[14]; const L = Math.hypot(dx, dy, dz); dx /= L; dy /= L; dz /= L;
    const ox = e[12] + dx * 0.03, oy = e[13] + dy * 0.03, oz = e[14] + dz * 0.03;
    const hit = (a, b, c) => {
      const ux = x[b] - x[a], uy = x[b + 1] - x[a + 1], uz = x[b + 2] - x[a + 2], vx = x[c] - x[a], vy = x[c + 1] - x[a + 1], vz = x[c + 2] - x[a + 2], px = dy * vz - dz * vy, py = dz * vx - dx * vz, pz = dx * vy - dy * vx, det = ux * px + uy * py + uz * pz;
      if (Math.abs(det) < 1e-12) return false; const tx = ox - x[a], ty = oy - x[a + 1], tz = oz - x[a + 2], u = (tx * px + ty * py + tz * pz) / det; if (u < 0 || u > 1) return false;
      const qx = ty * uz - tz * uy, qy = tz * ux - tx * uz, qz = tx * uy - ty * ux, v = (dx * qx + dy * qy + dz * qz) / det; if (v < 0 || u + v > 1) return false;
      const t = (vx * qx + vy * qy + vz * qz) / det; return t > 0 && t < L - 0.02;
    };
    for (let i = 0; i < NR - 1; i++) for (let j = 0; j < NA; j++) { const a = (i * NA + j) * 3, b = (i * NA + (j + 1) % NA) * 3, c = b + NA * 3, d = a + NA * 3; if (hit(a, b, c) || hit(a, c, d)) return true; }
    return false;
  }

  /** Suelo y asiento ({x, y, z, c, n, w, d}: caja girada). */
  _ground(seat) {
    const { x, p, w, N } = this;
    for (let k = 0, q = 0; k < N; k++, q += 3) {
      if (!w[k]) continue; let y = 0.008;
      if (seat) { const dx = x[q] - seat.x, dz = x[q + 2] - seat.z, a = dx * seat.c - dz * seat.n, b = dx * seat.n + dz * seat.c; if (Math.abs(a) < seat.w && Math.abs(b) < seat.d && x[q + 1] > seat.y - 0.12) y = seat.y + 0.008; }
      if (x[q + 1] < y) { x[q + 1] = y; p[q] += (x[q] - p[q]) * 0.4; p[q + 2] += (x[q + 2] - p[q + 2]) * 0.4; p[q + 1] = y; }
    }
  }

  /** Escribe la rejilla (con una fila y columna extra por cada lado) en la textura que lee la malla. */
  write(tex, width, src, inv) {
    const { NA, NR, row, wrap } = this, m = inv && inv.elements;
    const put = (i, j, a, b, k) => { const o = ((row + i + 1) * width + j + 1) * 4; for (let c = 0; c < 3; c++) tex[o + c] = b < 0 ? tex[a + c] : k * tex[a + c] - tex[b + c]; };
    const at = (i, j) => ((row + i + 1) * width + j + 1) * 4;
    for (let i = 0; i < NR; i++) {
      for (let j = 0; j < NA; j++) {
        const q = (i * NA + j) * 3, o = at(i, j), X = src[q], Y = src[q + 1], Z = src[q + 2];
        if (m) { tex[o] = m[0] * X + m[4] * Y + m[8] * Z + m[12]; tex[o + 1] = m[1] * X + m[5] * Y + m[9] * Z + m[13]; tex[o + 2] = m[2] * X + m[6] * Y + m[10] * Z + m[14]; } else { tex[o] = X; tex[o + 1] = Y; tex[o + 2] = Z; }
      }
      if (wrap) { put(i, -1, at(i, NA - 1), -1); put(i, NA, at(i, 0), -1); put(i, NA + 1, at(i, 1), -1); }
      else { put(i, -1, at(i, 0), at(i, 1), 2); put(i, NA, at(i, NA - 1), at(i, NA - 2), 2); }
    }
    for (let j = -1; j < NA + 2; j++) { put(-1, j, at(0, j), at(1, j), 2); put(NR, j, at(NR - 1, j), at(NR - 2, j), 2); }
  }
}

function segDist(c, x, y, z) {
  const bx = c[3] - c[0], by = c[4] - c[1], bz = c[5] - c[2], px = x - c[0], py = y - c[1], pz = z - c[2], l2 = bx * bx + by * by + bz * bz || 1e-9;
  const t = Math.min(1, Math.max(0, (px * bx + py * by + pz * bz) / l2)); return Math.hypot(px - bx * t, py - by * t, pz - bz * t);
}

export class Drapes {
  /** caps: cápsulas del cuerpo (ver cloth.js). */
  constructor(vrm, caps) {
    this.vrm = vrm; this.caps = caps; this.grids = []; const defs = vrm.scene.userData.fiaCloth || [], h = vrm.humanoid; if (!defs.length) return;
    for (const d of defs) { const g = new Grid(vrm, d, DRAPE[d.name.replace(/[LR]$/, '')]); if (g.side) g.setArm(h.getRawBoneNode(g.side + 'Hand'), h.getRawBoneNode(g.side + 'MiddleProximal')); else if (g.cfg.side) g.setArms(caps, h); this.grids.push(g); }
    this.width = Math.max(...this.grids.map((g) => g.NA)) + 3; let rows = 0; for (const g of this.grids) { g.row = rows; rows += g.NR + 2; }
    this.data = new Float32Array(this.width * rows * 4); this.tex = new THREE.DataTexture(this.data, this.width, rows, THREE.RGBAFormat, THREE.FloatType);
    for (const g of this.grids) g.write(this.data, this.width, g.R); // en reposo: para saber dónde cae cada vértice
    vrm.scene.traverse((o) => { if (o.isMesh && o.geometry.attributes._fc) this._bind(o); });
    this.reset(); this.apply();
  }

  /** Calcula para cada vértice su sitio en la rejilla y lo que sobresale de ella; prepara los materiales. */
  _bind(mesh) {
    this.mesh = this.mesh || mesh; const G = mesh.geometry; if (!G.attributes.fcA) {
      const F = G.attributes._fc, P = G.attributes.position, Nn = G.attributes.normal, n = F.count, A = new Float32Array(n * 4), B = new Float32Array(n * 4), C = new Float32Array(n * 4);
      const wu = [], du = [], wv = [], dv = [], S = _v, Su = _a, Sv = _b, T = new THREE.Vector3(), Z = new THREE.Vector3(), Y = new THREE.Vector3(), r = new THREE.Vector3(), t = this.data, w = this.width;
      for (let k = 0; k < n; k++) {
        const g = F.getZ(k); if (!(g > 0)) continue;
        const gr = this.grids[Math.floor(F.getX(k) / 100)], u = F.getX(k) % 100, v = F.getY(k); let iu = Math.floor(u), iv = Math.floor(v);
        iu = gr.wrap ? iu % gr.NA : Math.min(gr.NA - 2, Math.max(0, iu)); iv = Math.min(gr.NR - 2, Math.max(0, iv)); const tu = Math.min(1, Math.max(0, gr.wrap ? u - Math.floor(u) : u - iu)), tv = Math.min(1, Math.max(0, v - iv));
        W(tu, wu); D(tu, du); W(tv, wv); D(tv, dv); S.set(0, 0, 0); Su.set(0, 0, 0); Sv.set(0, 0, 0);
        for (let a = 0; a < 4; a++) for (let b = 0; b < 4; b++) { const o = ((gr.row + iv + a) * w + iu + b) * 4; r.set(t[o], t[o + 1], t[o + 2]); S.addScaledVector(r, wv[a] * wu[b]); Su.addScaledVector(r, wv[a] * du[b]); Sv.addScaledVector(r, dv[a] * wu[b]); }
        const lu = Su.length(), lv = Sv.length(); T.copy(Su).normalize(); Z.crossVectors(Su, Sv).normalize(); Y.crossVectors(Z, T);
        A.set([iu + 64 * (gr.row + iv), tu, tv, g], k * 4); r.fromBufferAttribute(P, k).sub(S); B.set([r.dot(T), r.dot(Y), r.dot(Z), lu], k * 4); r.fromBufferAttribute(Nn, k); C.set([r.dot(T), r.dot(Y), r.dot(Z), lv], k * 4);
      }
      G.setAttribute('fcA', new THREE.BufferAttribute(A, 4)); G.setAttribute('fcB', new THREE.BufferAttribute(B, 4)); G.setAttribute('fcN', new THREE.BufferAttribute(C, 4)); G.deleteAttribute('_fc');
    }
    for (const m of Array.isArray(mesh.material) ? mesh.material : [mesh.material]) this._patch(m);
  }

  _patch(mat) {
    if (mat._fiaDrape) return; mat._fiaDrape = true; const prev = mat.onBeforeCompile, key = mat.customProgramCacheKey, tex = this.tex;
    mat.onBeforeCompile = (sh, r) => {
      prev && prev.call(mat, sh, r); sh.uniforms.fcTex = { value: tex };
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\n' + VERT_PARS).replace('#include <skinnormal_vertex>', '#include <skinnormal_vertex>\n' + VERT_NORMAL).replace('#include <skinning_vertex>', '#include <skinning_vertex>\n' + VERT_POS);
    };
    mat.customProgramCacheKey = () => key.call(mat) + ',fia-drape'; mat.needsUpdate = true;
  }

  reset() { for (const g of this.grids) g.reset(); }
  begin(seat) {
    for (const g of this.grids) {
      g.begin(this.caps);
      if (g.fresh > 0) { const n = Math.round(g.fresh / DRAPE.step); g.fresh = 0; for (const c of this.caps) c.p.set(c.q1); for (let i = 0; i < n; i++) { g.sub(1, 1, DRAPE.step, seat); if (i % 20 === 19) g.begin(this.caps); } } // recién puesta: cae hasta quedar quieta
    }
  }
  sub(u, n, h, seat) { for (const g of this.grids) g.sub(u, n, h, seat); }
  apply() {
    if (!this.mesh) return; _inv.copy(this.mesh.matrixWorld).invert();
    // si aun así el brazo quedó fuera de la manga, la tela vuelve a rodearlo en un instante
    for (const g of this.grids) if (g.hand && !(g.fix > 0) && g.pierced()) { g.fix = 0.2; g.sideOf.clear(); }
    for (const g of this.grids) g.write(this.data, this.width, g.x, _inv); this.tex.needsUpdate = true;
  }
}
