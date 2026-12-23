// Cuerpo entero: posturas de piernas, caminar, correr, girar, saltar y desplazarse.
// Los pies mandan: cada pie se clava en un punto del suelo y las piernas se resuelven con cinemática
// inversa (cadera-rodilla-tobillo). Por eso no patinan aunque Fia se balancee, gire o camine.
import * as THREE from 'three';

const V3 = THREE.Vector3, Q4 = THREE.Quaternion, D = Math.PI / 180, TAU = Math.PI * 2;
const X = new V3(1, 0, 0), Y = new V3(0, 1, 0), Z = new V3(0, 0, 1);
const ease = (u) => { u = Math.min(1, Math.max(0, u)); return u * u * (3 - 2 * u); };
const lerp = (a, b, u) => a + (b - a) * u, clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const wrap = (a) => a - TAU * Math.round(a / TAU);
const eul = (x, y, z, out = new Q4()) => out.setFromEuler(new THREE.Euler(x, y, z, 'YXZ'));
/** Rotación que lleva el marco (dir, bisagra) de reposo al nuevo. */
function basis(dir, hinge, out) {
  const y = dir.clone().normalize().negate(), x = hinge.clone().addScaledVector(y, -hinge.dot(y)).normalize(), z = new V3().crossVectors(x, y);
  return out.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z));
}

/* Posturas. Metros y grados, en el espacio de Fia (x+ = su izquierda, z+ = hacia delante).
   hip: [x, y, z] desvío de la cadera · rot: [inclinar, girar, ladear] cadera · spine: lo mismo para la espalda
   L / R: pie {x, z: dónde pisa (bola del pie), y: altura si va en el aire, yaw: punta hacia fuera, pitch: talón arriba,
   knee: hacia dónde apunta la rodilla} · arms: manos apoyadas · head: [bajar, girar, ladear] */
export const STANCES = {
  base: null, // la de siempre (sale de poses.json): rodilla derecha hacia dentro, de puntillas
  relax: { hip: [0.055, -0.016, 0], rot: [0, -6, 6], spine: [0, 5, -8], head: [0, 0, 5], L: { x: 0.075, z: 0.03, yaw: 8 }, R: { x: -0.115, z: 0.085, yaw: -20, knee: -14 } },
  relaxR: { hip: [-0.055, -0.016, 0], rot: [0, 6, -6], spine: [0, -5, 8], head: [0, 0, -5], L: { x: 0.115, z: 0.085, yaw: 20, knee: 14 }, R: { x: -0.075, z: 0.03, yaw: -8 } },
  crossed: { hip: [0.03, -0.012, 0], rot: [0, 5, 2], spine: [0, -4, -2], L: { x: 0.055, z: 0.02, yaw: 6 }, R: { x: 0.125, z: 0.135, yaw: 8, pitch: 38, knee: 6 } },
  tiptoe: { hip: [0.03, -0.006, 0.01], rot: [2, -6, 2.5], spine: [1, 5, -3], head: [0, 0, 6], L: { x: 0.05, z: 0.04, yaw: 5 }, R: { x: -0.055, z: -0.13, y: 0.0, yaw: -6, pitch: 62, knee: 4 } },
  kickback: { hip: [0.045, -0.01, 0.01], rot: [5, 0, 4], spine: [-3, 0, -5], head: [0, 0, 8], L: { x: 0.045, z: 0.04, yaw: 4 }, R: { x: -0.05, z: -0.36, y: 0.3, yaw: 0, pitch: 100, knee: 2, air: 1 } },
  lean: { hip: [0, -0.015, -0.07], rot: [11, 0, 0], spine: [15, 0, 0], head: [-18, 0, 7], arms: 'back', L: { x: 0.055, z: 0.05, yaw: 3 }, R: { x: -0.055, z: 0.05, yaw: -3 } },
  crouch: { hip: [0, -0.5, -0.1], rot: [12, 0, 0], spine: [10, 0, 0], head: [-10, 0, 5], arms: 'knees', L: { x: 0.036, z: 0.06, yaw: 0, pitch: 32, knee: -8 }, R: { x: -0.036, z: 0.03, yaw: 0, pitch: 40, knee: 8 } },
  sit: { seat: 0.4, hip: [0, 0, -0.2], rot: [-3, 0, 0], spine: [3, 0, 0], head: [2, 0, 4], arms: 'lap', L: { x: 0.032, z: 0.25, yaw: 0, knee: -7 }, R: { x: -0.042, z: 0.2, yaw: 0, pitch: 18, knee: 7 } },
};
/** Gira una postura baja hacia un lado (piernas juntas en diagonal, el torso sigue de frente). */
const turned = (s, deg) => {
  const c = Math.cos(deg * D), n = Math.sin(deg * D), f = (o) => ({ ...o, x: o.x * c + o.z * n, z: -o.x * n + o.z * c, yaw: (o.yaw || 0) + deg, knee: (o.knee || 0) + deg });
  return { ...s, hip: [s.hip[0] * c + s.hip[2] * n, s.hip[1], -s.hip[0] * n + s.hip[2] * c], rot: [s.rot[0], deg, 0], spine: [s.spine[0], -deg * 0.75, 0], head: [s.head[0], -deg * 0.25, s.head[2]], L: f(s.L), R: f(s.R) };
};
STANCES.crouch = turned(STANCES.crouch, -34); STANCES.sit = turned(STANCES.sit, -26);
const STAND = { L: { x: 0.075, z: 0.05, yaw: 5 }, R: { x: -0.075, z: 0.05, yaw: -5 } }; // pisada neutra al caminar
const GAIT = {
  walk: { period: 1.02, duty: 0.62, lift: 0.055, off: 46, on: -14, bob: 0.014, drop: 0.018, sway: 0.016, arm: 24, elbow: 12, lean: 2.5, twist: 6 },
  run: { period: 0.64, duty: 0.4, lift: 0.17, off: 60, on: -4, bob: 0.036, drop: 0.045, sway: 0.008, arm: 38, elbow: 78, lean: 9, twist: 9 },
};
export const SPEED = { walk: 0.72, run: 1.75 };

export class FiaBody {
  constructor(vrm, poses) {
    this.vrm = vrm; const h = (this.h = vrm.humanoid); this.node = (b) => this.h.getNormalizedBoneNode(b);
    const P = (b) => this.node(b).position.clone(); // en reposo: desvío respecto al padre humanoide (ejes del mundo)
    this.H0 = P('hips'); this.leg = {}; this.arm = {};
    const chainPos = (b) => { let p = new V3(), n = this.node(b); while (n && n !== h.normalizedHumanBonesRoot) { p.add(n.position); n = n.parent; } return p; };
    for (const [k, s] of [['L', 'left'], ['R', 'right']]) {
      const lo = P(s + 'LowerLeg'), ft = P(s + 'Foot'), toe = P(s + 'Toes');
      this.leg[k] = { s, U: P(s + 'UpperLeg'), lo, ft, toe, a: lo.length(), b: ft.length(), ballY: chainPos(s + 'Toes').y,
        ru: basis(lo, X, new Q4()).invert(), rl: basis(ft, X, new Q4()).invert(),
        cur: null, from: null, t: 1, dur: 0.3, swing: false };
      const la = P(s + 'LowerArm'), ha = P(s + 'Hand');
      this.arm[k] = { s, sx: k === 'L' ? 1 : -1, a: la.length(), b: ha.length(), rest: la.clone().normalize() };
    }
    this.skirt = !!vrm.scene.getObjectByName('J_Sec_Skirt00_01'); this.around = null; // around(lugar, dirección): rodea los objetos del escenario; null = no se puede pasar
    this.pos = new V3(); this.yaw = 0; this.v = new V3(); this.w = 0;     // lugar real de Fia (la escena la muestra ahí o fija)
    this.goalV = new V3(); this.goalYaw = null; this.gait = 'walk'; this.inPlace = false; this.shift = new V3(); this.limit = 1.25;
    this.phase = 0; this.mix = 0; this.air = 0; this.act = null; this.armW = 0; this.armMode = null; this.seatK = 0;
    this.fist = Object.entries(poses.cheer || {}).filter(([b]) => /(Thumb|Index|Middle|Ring|Little)/.test(b)).map(([b, q]) => [b, new Q4(...q)]);
    this.stances = { ...STANCES, base: this._fromPose(poses.idle) };
    this.setStance('base'); this.now = this._blank(this.goal); this.fromS = this.now; this.sT = 1; this.sDur = 0.6;
    for (const k of 'LR') { this.leg[k].cur = this._footTarget(k, this.goal); this.leg[k].from = this.leg[k].cur; }
  }

  /** Otro modelo con el mismo esqueleto (cambio de ropa): sigue en la misma pose y lugar. */
  rebind(vrm) { this.vrm = vrm; this.h = vrm.humanoid; this._names = null; this.skirt = !!vrm.scene.getObjectByName('J_Sec_Skirt00_01'); this._hipsTo = null; }

  _blank(s) { return { hip: [...(s.hip || [0, 0, 0])], rot: [...(s.rot || [0, 0, 0])], spine: [...(s.spine || [0, 0, 0])], head: [...(s.head || [0, 0, 0])] }; }

  /** Postura original: se lee dónde pisan los pies en la pose de reposo de Blender. */
  _fromPose(pose) {
    const q = (b) => { const p = pose[b]; return p ? new Q4(p[0], p[1], p[2], p[3]) : new Q4(); }; const out = { hip: [0, 0, 0] };
    const hq = q('hips');
    for (const k of 'LR') {
      const l = this.leg[k], qu = hq.clone().multiply(q(l.s + 'UpperLeg')), ql = qu.clone().multiply(q(l.s + 'LowerLeg')), qf = ql.clone().multiply(q(l.s + 'Foot'));
      const hip = this.H0.clone().add(l.U.clone().applyQuaternion(hq)), kn = hip.clone().add(l.lo.clone().applyQuaternion(qu)), an = kn.clone().add(l.ft.clone().applyQuaternion(ql));
      const ball = an.clone().add(l.toe.clone().applyQuaternion(qf)), f = Z.clone().applyQuaternion(qf), kf = Z.clone().applyQuaternion(qu);
      out[k] = { x: ball.x, z: ball.z, yaw: Math.atan2(f.x, f.z) / D, pitch: Math.max(0, -Math.asin(f.y) / D), knee: Math.atan2(kf.x, kf.z) / D };
    }
    return out;
  }

  // ---------------------------------------------------------------- órdenes
  /** Postura: base, relax, relaxR, crossed, tiptoe, kickback, lean, crouch, sit. */
  setStance(name, dur) {
    if (!this.stances[name]) return; const s = this.stances[name];
    this.stance = name; this.goal = s; this.fromS = this.now; this.sT = 0; this.sDur = dur || (s.seat || Math.abs((s.hip || [0, 0])[1]) > 0.2 ? 0.95 : 0.6);
    if (s.seat || s.arms) this.armMode = s.arms;
  }

  /** Camina o corre. x, z: dirección en el mundo (z+ = hacia la cámara); se gira sola hacia allá salvo con strafe.
   *  inPlace: en el sitio (como en una cinta). */
  move({ x = 0, z = 1, run = false, inPlace = false, strafe = false } = {}) {
    const l = Math.hypot(x, z) || 1, s = run ? SPEED.run : SPEED.walk * (strafe ? 0.62 : 1);
    if (this.stance !== 'base' && this.stance !== 'relax') this.setStance('base', 0.4);
    this.gait = run ? 'run' : 'walk'; this.goalV.set(x / l * s, 0, z / l * s);
    if (inPlace !== this.inPlace) { this.shift.copy(this.scenePos()).sub(this.pos); this.inPlace = inPlace; }
    if (!strafe) this.goalYaw = this.yaw + wrap(Math.atan2(x, z) - this.yaw); // siempre por el lado más corto
    this.wish = { x: x / l, z: z / l, s, strafe };
  }
  stop() { this.goalV.set(0, 0, 0); this.wish = null; }
  /** Rodea los objetos del escenario: desvía la dirección pedida antes de chocar. */
  _steer() {
    const w = this.wish, d = this.around(this.scenePos(), w); if (!d) return this.stop(); this.goalV.set(d.x * w.s, 0, d.z * w.s);
    if (!w.strafe) this.goalYaw = this.yaw + wrap(Math.atan2(d.x, d.z) - this.yaw);
  }
  /** La lleva de golpe a un punto del escenario (al cambiar de fondo). */
  place(x = 0, z = 0) { const p = this.scenePos(); this.goHome = false; this.stop(); this.v.set(0, 0, 0); this.shift.x += x - p.x; this.shift.z += z - p.z; }
  /** Mira hacia un ángulo (grados: 0 = de frente, 90 = hacia la derecha de la pantalla, 180 = de espaldas). */
  turnTo(deg) { this.goalYaw = this.yaw + wrap(deg * D - this.yaw); }
  turn(deg) { this.goalYaw = (this.goalYaw ?? this.yaw) + deg * D; }
  /** Vuelve al centro del escenario, caminando. */
  home() { this.goHome = true; }
  _start(name, dur, o = {}) { if (this.act && this.act.done) this.act.done(); this.stop(); if (this.goal.seat || this.goal.arms) this.setStance('base', 0.35); return new Promise((done) => (this.act = { name, t: 0, dur, yaw0: this.yaw, done, ...o })); }
  /** Salta (con giro: vueltas completas en el aire). */
  jump({ height = 0.2, turns = 0 } = {}) { return this._start('jump', 1.15, { height, turns }); }
  /** Vuelta completa sobre la punta del pie. */
  spin(turns = 1) { return this._start('spin', 1.25 * Math.abs(turns) + 0.35, { turns }); }
  /** Pasitos a los lados, con ritmo. */
  dance(beats = 8) { return this._start('dance', beats * 0.46, {}); }
  get moving() { return this.goalV.lengthSq() > 1e-4 || this.v.lengthSq() > 0.004 || Math.abs(this.w) > 0.25; }
  scenePos() { return this.pos.clone().add(this.shift); }

  // ---------------------------------------------------------------- pies
  _footTarget(k, s) { // en el mundo
    const f = s[k], c = Math.cos(this.yaw), n = Math.sin(this.yaw);
    return { x: this.pos.x + f.x * c + f.z * n, z: this.pos.z - f.x * n + f.z * c, y: f.y || 0, yaw: this.yaw + (f.yaw || 0) * D, pitch: (f.pitch || 0) * D, knee: ((f.knee ?? f.yaw * 0.6) || 0) * D, toe: f.air ? 0 : 1 };
  }
  _mixFoot(a, b, u, lift) {
    const e = ease(u), arc = Math.sin(Math.PI * u);
    return { x: lerp(a.x, b.x, e), z: lerp(a.z, b.z, e), y: lerp(a.y, b.y, e) + lift * arc, yaw: a.yaw + wrap(b.yaw - a.yaw) * e, pitch: lerp(a.pitch, b.pitch, e) + lift * 4 * arc * (1 - e), knee: lerp(a.knee, b.knee, e), toe: lerp(a.toe, b.toe, e) };
  }

  _idleFeet(dt) {
    const L = this.leg.L, R = this.leg.R;
    for (const [l, o, k] of [[L, R, 'L'], [R, L, 'R']]) {
      const tg = this._footTarget(k, this.goal);
      if (l.swing) {
        l.t += dt / l.dur; l.cur = this._mixFoot(l.from, tg, Math.min(1, l.t), l.lift);
        if (l.t >= 1) l.swing = false;
      } else {
        const err = Math.hypot(tg.x - l.cur.x, tg.z - l.cur.z) + Math.abs(wrap(tg.yaw - l.cur.yaw)) * 0.12 + Math.abs(tg.pitch - l.cur.pitch) * 0.05 + Math.abs(tg.y - l.cur.y);
        const oErr = o.swing ? 1 - o.t : 0;
        if (err > 0.012 && oErr < 0.45) { l.swing = true; l.from = l.cur; l.t = 0; l.dur = this.act ? 0.26 : clamp(0.26 + err * 0.5, 0.28, 0.5); l.lift = clamp(err * 0.35, 0.012, 0.05); }
      }
    }
  }

  _gaitFeet(dt) {
    const g = GAIT[this.gait], sp = Math.max(this.v.length(), Math.abs(this.w) * 0.12);
    const full = SPEED[this.gait], T = g.period * lerp(1.12, 1, clamp(sp / full, 0, 1)); this.T = T;
    this.phase = (this.phase + dt / T) % 1;
    const c = Math.cos(this.yaw), n = Math.sin(this.yaw), fwd = (this.v.x * n + this.v.z * c) / full, amp = clamp(sp / full, 0.25, 1); this.fwd = fwd;
    for (const [k, off] of [['L', 0], ['R', 0.5]]) {
      const l = this.leg[k], p = (this.phase + off) % 1;
      if (p < g.duty) { // apoyado: clavado al suelo; al final levanta el talón
        if (l.swing) { l.swing = false; l.cur = { ...l.cur, y: 0 }; }
        const u = p / g.duty; let pitch = 0;
        if (u < 0.14) pitch = lerp(l.land ?? 0, 0, u / 0.14); else if (u > 0.6) pitch = ease((u - 0.6) / 0.4) * g.off * D * clamp(Math.max(fwd, 0.25 * amp), 0, 1);
        l.cur.pitch = pitch; l.cur.toe = 1; l.cur.y = 0;
      } else {
        const u = (p - g.duty) / (1 - g.duty);
        if (!l.swing) { l.swing = true; l.from = { ...l.cur }; }
        // dónde va a pisar: su sitio neutro cuando aterrice, adelantado media zancada
        const rem = (1 - u) * (1 - g.duty) * T + g.duty * T * 0.5, st = STAND[k], yw = this.yaw + this.w * rem * 0.8, cc = Math.cos(yw), nn = Math.sin(yw);
        const nx = st.x * (Math.abs(fwd) > 0.5 ? 0.55 : 1), tg = { x: this.pos.x + this.v.x * rem + nx * cc + st.z * nn, z: this.pos.z + this.v.z * rem - nx * nn + st.z * cc };
        const e = ease(u), arc = Math.sin(Math.PI * Math.pow(u, 0.8)); l.land = g.on * D * clamp(fwd, 0, 1);
        l.cur = { x: lerp(l.from.x, tg.x, e), z: lerp(l.from.z, tg.z, e), y: g.lift * arc * lerp(0.5, 1, amp), yaw: l.from.yaw + wrap(yw + st.yaw * D - l.from.yaw) * e,
          pitch: u < 0.35 ? lerp(l.from.pitch, l.from.pitch * 1.1, u / 0.35) : lerp(l.from.pitch * 1.1, l.land, ease((u - 0.35) / 0.65)), knee: st.yaw * 0.4 * D, toe: 1 - ease(u * 2) };
      }
    }
  }

  // ---------------------------------------------------------------- cuadro a cuadro
  /** cur: rotaciones de la pose (se modifican); gestW: 1 si los brazos están ocupados con un gesto. Devuelve la posición de la cadera. */
  update(dt, cur, gestW, bounce) {
    // postura
    this.sT = Math.min(1, this.sT + dt / this.sDur); const su = ease(this.sT), G = this._blank(this.goal), seatGoal = this.goal.seat ? 1 : 0;
    for (const f of ['hip', 'rot', 'spine', 'head']) G[f] = G[f].map((v, i) => lerp(this.fromS[f][i], v, su));
    if (this.goal.seat) G.hip[1] = lerp(this.fromS.hip[1], this.goal.seat + 0.1 - this.H0.y, su);
    this.now = G; this.seatK += clamp(seatGoal - this.seatK, -dt * 2.6, dt * 2.6);

    // desplazamiento y giro
    if (this.goHome) { const d = this.scenePos(); if (Math.hypot(d.x, d.z) > 0.12) this.move({ x: -d.x, z: -d.z }); else { this.goHome = false; this.stop(); this.turnTo(0); } }
    if (this.around && this.wish && !this.inPlace) this._steer();
    const k = 1 - Math.exp(-dt / 0.16); this.v.lerp(this.goalV, k);
    if (this.goalV.lengthSq() < 1e-6 && this.v.length() < 0.05) this.v.set(0, 0, 0);
    if (this.goalYaw != null && !this.act) {
      const e = this.goalYaw - this.yaw, ww = clamp(e * 5, -3.6, 3.6); this.w = lerp(this.w, ww, 1 - Math.exp(-dt / 0.1));
      if (Math.abs(e) < 0.012 && Math.abs(this.w) < 0.12) { this.yaw = wrap(this.goalYaw); this.goalYaw = null; this.w = 0; }
    } else this.w = 0;
    this.yaw += this.w * dt; const step = this.v.clone().multiplyScalar(dt);
    this.pos.add(step); if (this.inPlace) this.shift.sub(step);
    else { const s = this.scenePos(), r = Math.hypot(s.x, s.z); if (r > this.limit && s.dot(this.v) > 0) { this.stop(); this.v.multiplyScalar(0.8); } } // borde del escenario

    // acciones (saltar, girar, pasitos)
    let air = 0, dip = 0, tuck = 0; const A = this.act;
    if (A) {
      A.t += dt; const t = A.t;
      if (A.name === 'jump') {
        const a = 0.3, b = 0.82; // agacharse, vuelo, aterrizar
        if (t < a) dip = -0.11 * ease(t / a) * (1 - 0.75 * ease((t - 0.22) / 0.08)); else if (t < b) { const u = (t - a) / (b - a); air = A.height * 4 * u * (1 - u); tuck = Math.sin(Math.PI * u); dip = -0.03; if (A.turns) this.yaw = A.yaw0 + A.turns * TAU * ease(u); }
        else dip = -0.1 * Math.sin(Math.PI * Math.min(1, (t - b) / 0.32)) - 0.03 * (1 - ease((t - b) / 0.32));
      } else if (A.name === 'spin') {
        const u = clamp((t - 0.25) / (A.dur - 0.45), 0, 1); this.yaw = A.yaw0 + A.turns * TAU * ease(u); A.k = ease(t / 0.25) * (1 - ease((t - A.dur + 0.3) / 0.3)); tuck = A.k;
      }
      if (t >= A.dur) { this.yaw = wrap(this.yaw); for (const l of Object.values(this.leg)) l.cur.yaw = this.yaw + wrap(l.cur.yaw - this.yaw); this.act = null; A.done(); }
    }

    // pies
    const mv = this.moving && !A; this.mix += ((mv ? 1 : 0) - this.mix) * (1 - Math.exp(-dt / 0.14));
    if (mv) { if (!this._wasMv) { this.phase = GAIT[this.gait].duty; for (const l of Object.values(this.leg)) l.swing = false; } this._gaitFeet(dt); }
    else {
      if (this._wasMv) for (const l of Object.values(this.leg)) if (l.swing) { l.from = { ...l.cur }; l.t = 0; l.dur = 0.28; l.lift = 0.01; }
      if (A && A.name === 'dance') this._danceFeet(A, dt); else if (A && (A.name === 'spin' || (A.name === 'jump' && air > 0))) this._carryFeet(A, air, tuck); else this._idleFeet(dt);
    }
    this._wasMv = mv;

    // cadera y espalda
    const g = GAIT[this.gait], m = this.mix, ph = this.phase * TAU, fw = clamp(this.fwd || 0, -1, 1) * m;
    const hip = this.H0.clone().add(new V3(...G.hip)); hip.y += dip + air + bounce;
    if (m > 0.001) {
      hip.x = lerp(hip.x, this.H0.x, m) + g.sway * m * Math.sin(ph + 0.6); hip.y += m * (-g.drop + g.bob * Math.cos(2 * ph + (this.gait === 'run' ? Math.PI * 0.35 : 0.9)));
      hip.z += 0.02 * m;
    }
    if (A && A.name === 'dance') { const b = A.t / 0.46; hip.x += 0.05 * Math.sin(Math.PI * b - 0.4) * A.w; hip.y += -0.02 - 0.018 * Math.cos(TAU * b); G.rot[2] += 5 * Math.sin(Math.PI * b - 0.4) * A.w; G.spine[2] -= 8 * Math.sin(Math.PI * b - 0.4) * A.w; G.head[2] += 6 * Math.sin(Math.PI * b - 0.4) * A.w; }
    const tw = g.twist * fw * Math.cos(ph + 0.3);
    const hq = eul((G.rot[0] + g.lean * 0.5 * fw) * D, (G.rot[1] - tw) * D, (G.rot[2] + m * 1.6 * Math.sin(ph + 0.6)) * D);
    cur.hips.premultiply(hq);
    const addL = (b, x, y, z) => cur[b] && cur[b].premultiply(eul(x * D, y * D, z * D));
    addL('spine', (G.spine[0] + g.lean * fw * 0.6) * 0.5, (G.spine[1] + tw * 0.9) * 0.5, G.spine[2] * 0.5); addL('upperChest', (G.spine[0] + g.lean * fw * 0.4) * 0.5, (G.spine[1] + tw * 0.9) * 0.5, G.spine[2] * 0.5);
    addL('head', G.head[0] - g.lean * 0.6 * fw, G.head[1], G.head[2]);

    // la cadera baja lo justo para que las dos piernas lleguen al suelo
    const T = {}; for (const kk of 'LR') T[kk] = this._ankle(kk);
    let dy = 0; for (const kk of 'LR') { const l = this.leg[kk], h = hip.clone().add(l.U.clone().applyQuaternion(cur.hips)), a = T[kk].p, max = (l.a + l.b) * 0.997, hz = Math.hypot(h.x - a.x, h.z - a.z); if (l.cur.air !== true) dy = Math.min(dy, a.y + Math.sqrt(Math.max(0.01, max * max - hz * hz)) - h.y); }
    this._dy = dy < (this._dy ?? 0) ? dy : lerp(this._dy ?? 0, dy, 1 - Math.exp(-dt / 0.08)); hip.y += this._dy;
    for (const kk of 'LR') this._solveLeg(kk, hip, T[kk], cur);

    // brazos: balanceo al caminar y manos apoyadas según la postura
    const free = 1 - gestW;
    const run0 = this.gait === 'run'; if (run0 && m > 0.01) for (const [b, q] of this.fist) if (cur[b]) cur[b].slerp(q, 0.8 * m * free);
    if (m > 0.001 && free > 0.001) for (const [s, sg] of [['left', 1], ['right', -1]]) {
      // la palma mira hacia el cuerpo; al correr, puños
      cur[s + 'LowerArm'].multiply(eul((run0 ? -75 : -80) * D * m * free, 0, 0));
      const a = g.arm * fw * free * sg * Math.cos(ph + 0.35), run = this.gait === 'run';
      this._world(cur, s + 'LowerArm', eul(-g.elbow * Math.abs(fw) * free * D * (1 + 0.25 * Math.sign(-a) * Math.min(1, Math.abs(a) / 20)), 0, 0));
      this._world(cur, s + 'UpperArm', eul((a + (run ? 12 * fw * free : 0)) * D, 0, (run ? 5 : 0) * sg * D * free));
    }
    const wantArm = this.goal.arms && this.sT > 0.25 && !mv && !A ? free : 0; this.armW += (wantArm - this.armW) * (1 - Math.exp(-dt / 0.16));
    if (this.armW > 0.01 && this.armMode) this._restArms(hip, cur, this.armW);
    if (this.skirt) this._clearSkirt(hip, cur);
    if (A && (A.name === 'spin' || (A.name === 'jump' && A.turns))) for (const [s, sg] of [['left', 1], ['right', -1]]) this._world(cur, s + 'UpperArm', eul(0, 0, sg * 38 * D * tuck * free));

    // lugar en la escena
    const sp = this.scenePos(); this.vrm.scene.position.set(sp.x, 0, sp.z); this.vrm.scene.rotation.y = this.yaw;
    return hip;
  }

  /** Vuelta o vuelo: los pies van con el cuerpo. */
  _carryFeet(A, air, tuck) {
    const s = A.name === 'spin'
      ? { L: { x: 0.012, z: 0.02, yaw: 4, pitch: 34 * tuck }, R: { x: lerp(-0.075, 0.0, tuck), z: lerp(0.03, -0.09, tuck), y: 0.16 * tuck, yaw: -4, pitch: 62 * tuck, knee: -10 } }
      : { L: { x: 0.06, z: 0.03, y: air, yaw: 3, pitch: 42 * tuck }, R: { x: -0.06, z: 0.0 - 0.1 * tuck, y: air + 0.09 * tuck, yaw: -3, pitch: 62 * tuck } };
    const kf = A.name === 'spin' ? ease(A.t / 0.25) : ease((A.t - 0.3) / 0.12);
    for (const k of 'LR') { const l = this.leg[k], tg = this._footTarget(k, s); if (!A['f' + k]) A['f' + k] = { ...l.cur, rel: this._toLocal(l.cur) }; const f0 = this._fromLocal(A['f' + k].rel, l.cur); l.cur = this._mixFoot({ ...A['f' + k], x: f0.x, z: f0.z, yaw: f0.yaw, y: A.name === 'jump' ? air : 0 }, tg, kf, 0); l.cur.toe = A.name === 'spin' && k === 'L' ? 1 : 1 - tuck; l.swing = false; }
  }
  _toLocal(f) { const c = Math.cos(this.yaw), n = Math.sin(this.yaw), dx = f.x - this.pos.x, dz = f.z - this.pos.z; return { x: dx * c - dz * n, z: dx * n + dz * c, yaw: wrap(f.yaw - this.yaw) }; }
  _fromLocal(r) { const c = Math.cos(this.yaw), n = Math.sin(this.yaw); return { x: this.pos.x + r.x * c + r.z * n, z: this.pos.z - r.x * n + r.z * c, yaw: this.yaw + r.yaw }; }

  _danceFeet(A, dt) {
    A.w = ease(A.t / 0.3) * (1 - ease((A.t - A.dur + 0.3) / 0.3)); const b = A.t / 0.46, i = Math.floor(b), side = i % 2 ? -1 : 1, W = A.w > 0.2 ? 1 : 0;
    const s = { L: { x: 0.085 + (side < 0 ? -0.0 : 0.07) * W, z: 0.04, yaw: 10, pitch: side < 0 ? 40 * W : 0, knee: side < 0 ? -6 : 8 }, R: { x: -0.085 - (side > 0 ? -0.0 : 0.07) * W, z: 0.04, yaw: -10, pitch: side > 0 ? 40 * W : 0, knee: side > 0 ? 6 : -8 } };
    const g0 = this.goal; this.goal = s; this._idleFeet(dt); this.goal = g0;
  }

  // ---------------------------------------------------------------- cinemática inversa
  _ankle(k) {
    const l = this.leg[k], f = l.cur, loc = this._toLocal(f), q = eul(f.pitch, loc.yaw, 0);
    // la bola del pie es el punto de apoyo; al pisar de talón, sube para que el talón no se hunda
    const p = new V3(loc.x, l.ballY + f.y + Math.max(0, -Math.sin(f.pitch)) * 0.15, loc.z).sub(l.toe.clone().applyQuaternion(q));
    return { p, q, knee: f.knee + (f.yaw - this.yaw - loc.yaw) };
  }
  _solveLeg(k, hip, T, cur) {
    const l = this.leg[k], h = hip.clone().add(l.U.clone().applyQuaternion(cur.hips)), d = T.p.clone().sub(h), len = clamp(d.length(), 0.08, (l.a + l.b) * 0.9995); d.normalize();
    const pole = new V3(Math.sin(T.knee), 0, Math.cos(T.knee)); pole.addScaledVector(d, -pole.dot(d)); if (pole.lengthSq() < 1e-5) pole.copy(Y); pole.normalize();
    const ca = clamp((l.a * l.a + len * len - l.b * l.b) / (2 * l.a * len), -1, 1), sa = Math.sqrt(1 - ca * ca);
    const kn = d.clone().multiplyScalar(ca).addScaledVector(pole, sa), up = kn.clone().multiplyScalar(l.a), lo = d.clone().multiplyScalar(len).sub(up);
    const hinge = new V3().crossVectors(d, pole).negate(); // eje de la rodilla
    const qu = basis(up, hinge, new Q4()).multiply(l.ru), ql = basis(lo, hinge, new Q4()).multiply(l.rl);
    l.kneeP = h.clone().add(up); l.hipP = h;
    cur[l.s + 'UpperLeg'].copy(cur.hips).invert().multiply(qu); cur[l.s + 'LowerLeg'].copy(qu).invert().multiply(ql); cur[l.s + 'Foot'].copy(ql).invert().multiply(T.q);
    if (cur[l.s + 'Toes']) eul(-l.cur.pitch * 0.85 * l.cur.toe * (l.cur.pitch > 0 ? 1 : 0), 0, 0, cur[l.s + 'Toes']);
  }
  /** Rotación acumulada del padre de un hueso (espacio de Fia). */
  _parentQ(cur, b) { const q = new Q4(); let n = this.node(b).parent; const names = this._names || (this._names = new Map(Object.keys(this.h.humanBones).map((k) => [this.node(k), k]))); while (n && names.has(n)) { q.premultiply(cur[names.get(n)]); n = n.parent; } return q; }
  _world(cur, b, r) { const p = this._parentQ(cur, b); cur[b].premultiply(p.clone().invert().multiply(r).multiply(p)); }
  _pointOf(cur, hip, b) { const names = (this._parentQ(cur, b), this._names), ch = []; let n = this.node(b); while (names.has(n)) { ch.unshift(n); n = n.parent; } const p = hip.clone(), q = cur.hips.clone(); for (const x of ch.slice(1)) { p.add(x.position.clone().applyQuaternion(q)); q.multiply(cur[names.get(x)]); } return p; }

  /** Brazos caídos: se separan lo justo para que manos y dedos queden por fuera de la falda. */
  _clearSkirt(hip, cur) {
    const inv = cur.hips.clone().invert(), H = (this._hipsTo ||= {});
    for (const [s, sx] of [['left', 1], ['right', -1]]) {
      const up = s + 'UpperArm', h = s + 'Hand', hq = this._parentQ(cur, h).multiply(cur[h]);
      const w = this._pointOf(cur, hip, h), tip = w.clone().add(this.node(s + 'MiddleProximal').position.clone().multiplyScalar(1.75).applyQuaternion(hq));
      const l = tip.clone().sub(hip).applyQuaternion(inv); let a = 0;
      if (l.y < 0.05) { // elipse de la falda a la altura de la mano: más ancha abajo
        const R = 0.2 + 0.035 * clamp(-l.y / 0.15, 0, 1), Z0 = R * 0.95, z = clamp((l.z + 0.02) / Z0, -1, 1), need = R * Math.sqrt(1 - z * z), gap = need - l.x * sx;
        if (gap > 0 && gap < 0.25) a = Math.asin(Math.min(0.5, gap / Math.max(0.2, this._pointOf(cur, hip, up).distanceTo(tip)))) * clamp((0.05 - l.y) / 0.06, 0, 1);
      }
      if (this.armMode) a *= 1 - Math.min(1, this.armW * 1.5); // con las manos apoyadas no hace falta
      H[s] = lerp(H[s] ?? a, a, 0.25); if (H[s] > 1e-3) this._world(cur, up, eul(0, 0, sx * H[s]));
    }
  }

  _restArms(hip, cur, w) {
    const mode = this.armMode, chest = this._parentQ(cur, 'leftShoulder');
    for (const k of 'LR') {
      const a = this.arm[k], l = this.leg[k], sx = a.sx; let p, dir, palm, pole;
      if (mode === 'lap' || mode === 'knees') { // manos sobre los muslos, hacia las rodillas
        const th = l.kneeP.clone().sub(l.hipP).normalize(), nrm = Y.clone().addScaledVector(th, -th.y).normalize(), u = mode === 'lap' ? 0.8 : 0.9;
        if (mode === 'knees') nrm.lerp(Z, 0.25).normalize();
        p = l.hipP.clone().lerp(l.kneeP, u).addScaledVector(nrm, mode === 'lap' ? 0.112 : 0.095).addScaledVector(th, -0.06); p.x += sx * (mode === 'lap' ? -0.012 : 0.0);
        dir = th.clone().addScaledVector(X, -sx * 0.45).normalize(); palm = nrm.negate(); pole = new V3(sx * 0.9, -0.25, -0.75);
      } else { // detrás de la espalda, cogidas
        p = hip.clone().add(new V3(sx * 0.035, 0.055, -0.175).applyQuaternion(cur.hips)); dir = new V3(-sx * 0.8, -0.45, -0.1).normalize(); palm = new V3(0, 0, -1).applyQuaternion(cur.hips); pole = new V3(sx * 0.95, 0, -0.5);
      }
      const sh = this._pointOf(cur, hip, a.s + 'UpperArm'), d = p.clone().sub(sh), len = clamp(d.length(), 0.1, (a.a + a.b) * 0.995); d.normalize(); pole.applyQuaternion(chest).addScaledVector(d, -pole.dot(d)).normalize();
      const ca = clamp((a.a * a.a + len * len - a.b * a.b) / (2 * a.a * len), -1, 1), up = d.clone().multiplyScalar(ca).addScaledVector(pole, Math.sqrt(1 - ca * ca)), lo = d.clone().multiplyScalar(len).addScaledVector(up, -a.a).normalize();
      // marco del brazo: eje a lo largo y "arriba" = lado opuesto a la palma
      const fr = (ax, upv) => { const x = ax.clone().multiplyScalar(sx), z = new V3().crossVectors(x, upv).normalize(), y = new V3().crossVectors(z, x); return new Q4().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z)); };
      const hq = fr(dir, palm.clone().negate()), lq = fr(lo, Y.clone().applyQuaternion(hq)), bend = new V3().crossVectors(up, lo).normalize(), uq0 = fr(up, Y.clone().applyQuaternion(lq)); void bend;
      const pq = this._parentQ(cur, a.s + 'UpperArm'); const e = ease(w);
      const lu = pq.clone().invert().multiply(uq0); cur[a.s + 'UpperArm'].slerp(lu, e); cur[a.s + 'LowerArm'].slerp(uq0.clone().invert().multiply(lq), e); cur[a.s + 'Hand'].slerp(lq.clone().invert().multiply(hq), e);
    }
  }
}
