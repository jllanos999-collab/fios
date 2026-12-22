// Carga del VRM de Fia y API pública del componente.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { VRMLoaderPlugin, VRMUtils } from '@pixiv/three-vrm';
import { Stage } from './stage.js';
import { FiaAnimator, GESTURES, EXPRESSIONS } from './animator.js';
import { STANCES } from './body.js';
import { FiaCloth } from './cloth.js';
import { tuneMaterials, applyLook, LOOK } from './materials.js';

const LOOK_CALM = 0.22; // parte del impulso que llega al pelo (0 = nada, 1 = todo)
export { GESTURES, EXPRESSIONS, LOOK, STANCES };

/**
 * Crea a Fia dentro de un <canvas>.
 * @param {HTMLCanvasElement} canvas
 * @param {{model?: string, poses?: string, onProgress?: (f:number)=>void, stage?: object}} opts
 * @returns {Promise<FiaAvatar>}
 */
export async function createFia(canvas, opts = {}) {
  const base = opts.base || new URL('.', import.meta.url).href;
  const stage = new Stage(canvas, opts.stage);
  const loader = new GLTFLoader();
  loader.register((p) => new VRMLoaderPlugin(p));
  const [gltf, poses] = await Promise.all([
    loader.loadAsync(opts.model || base + 'fia.vrm', (e) => opts.onProgress && e.total && opts.onProgress(e.loaded / e.total)),
    fetch(opts.poses || base + 'poses.json').then((r) => r.json()),
  ]);
  const vrm = gltf.userData.vrm;
  VRMUtils.removeUnnecessaryVertices(gltf.scene);
  VRMUtils.combineSkeletons(gltf.scene);
  vrm.scene.traverse((o) => { if (o.isMesh) o.frustumCulled = false; });
  // cabeza un poco más grande (proporción anime, igual que en los renders)
  const head = vrm.humanoid.getRawBoneNode('head'); if (head) head.scale.setScalar(1.06);
  stage.scene.add(vrm.scene);
  const looks = tuneMaterials(vrm);
  const anim = new FiaAnimator(vrm, poses, stage.camera);
  const fia = new FiaAvatar(stage, vrm, anim, looks);
  const cloth = (fia.cloth = new FiaCloth(vrm));
  // pelo y corbata: sienten solo una parte del impulso al saltar, correr o girar (si no, salen disparados)
  const calm = new THREE.Object3D(), headB = vrm.humanoid.getRawBoneNode('head'), hd = new THREE.Vector3(), hipB = vrm.humanoid.getRawBoneNode('hips'), hp = new THREE.Vector3(), lag = new THREE.Vector3(); let lagYaw = 0, first = true, headUp = 0; stage.scene.add(calm);
  const follow = (dt) => {
    vrm.humanoid.update(); hipB.updateWorldMatrix(true, false); headB.updateWorldMatrix(true, false); hp.setFromMatrixPosition(hipB.matrixWorld); const yaw = anim.body.yaw;
    hd.setFromMatrixPosition(headB.matrixWorld); if (first) headUp = hd.y - hp.y; hd.y -= headUp; hp.lerp(hd, anim.body.mix); // al caminar y correr, el pelo va con la cabeza
    if (first || hp.distanceTo(lag) > 1) { lag.copy(hp); lagYaw = yaw; first = false; }
    const k = 1 - Math.exp(-dt / 0.1); lag.lerp(hp, k); let d = yaw - lagYaw; d -= 2 * Math.PI * Math.round(d / (2 * Math.PI)); lagYaw += d * k; d *= 1 - k;
    calm.position.copy(hp).lerp(lag, LOOK_CALM); calm.rotation.y = yaw - d * LOOK_CALM; calm.updateMatrixWorld();
  };
  follow(0);
  if (vrm.springBoneManager) for (const j of vrm.springBoneManager.joints) if (!/Bust/.test(j.bone.name)) j.center = calm;
  if (vrm.springBoneManager) { vrm.scene.updateMatrixWorld(true); vrm.springBoneManager.reset(); }
  fia._tick = (dt) => {
    anim.update(dt);
    const b = anim.body; stage.setSeat(b.seatK, vrm.scene.position, b.yaw); cloth.seat = b.seatK > 0.3 ? stage.seatBox : null; // la falda se apoya en el asiento
    follow(dt); vrm.update(dt); cloth.update(dt);
  };
  // manual: sin bucle propio; quien la usa llama fia.step(dt) (render de video cuadro a cuadro)
  if (!opts.manual) stage.start(fia._tick);
  return fia;
}

export class FiaAvatar {
  constructor(stage, vrm, anim, looks) { this.stage = stage; this.vrm = vrm; this.anim = anim; this.looks = looks; }
  /** Gesto: wave, explain, point, think, surprise, cheer, heart, peace, selfie, present, pointSide */
  play(gesture, opts) { return this.anim.play(gesture, opts); }
  /** Postura de piernas: base, relax, relaxR, crossed, tiptoe, kickback, lean, crouch, sit. */
  stance(name, dur) { this.anim.body.setStance(name, dur); }
  /** Camina o corre hacia una dirección del escenario: {x, z, run, inPlace, strafe}. z+ = hacia la cámara. */
  move(o) { this.anim.body.move(o); }
  stop() { this.anim.body.stop(); }
  /** Se gira dando pasitos: 0 = de frente, 90 = hacia la derecha de la pantalla, 180 = de espaldas. */
  turnTo(deg) { this.anim.body.turnTo(deg); }
  /** Acciones: jump({height, turns}), spin(vueltas), dance(tiempos). Devuelven una promesa. */
  jump(o) { return this.anim.body.jump(o); }
  spin(n) { return this.anim.body.spin(n); }
  dance(n) { return this.anim.body.dance(n); }
  /** Vuelve caminando al centro y se pone de frente. */
  home() { this.anim.body.home(); }
  /** Expresión de la app: neutral, happy, wink, think, concern, surprise */
  setExpression(name) { this.anim.setExpression(name); this.anim._faceLock = 0; }
  /** Habla sin audio (la boca sigue el texto). */
  say(text, opts) { return this.anim.say(text, opts); }
  /** Habla con tiempos exactos por letra (ElevenLabs with-timestamps). */
  sayAligned(alignment, opts) { return this.anim.sayAligned(alignment, opts); }
  /** Avanza dt segundos y dibuja (solo con createFia(..., {manual: true})); draw=false solo avanza. */
  step(dt, { draw = true } = {}) { this._t = (this._t || 0) + dt; this.stage.step(dt, this._t, this._tick, draw); }
  /** Habla con audio real: un <audio> que ya está sonando (p. ej. voz de ElevenLabs). */
  attachAudio(el) { return this.anim.attachAudio(el); }
  /** Respuesta completa de la API de Fia ({reply, expression}): cara + gesto + boca. */
  react({ reply = '', expression = 'neutral' } = {}) {
    const g = { happy: 'cheer', surprise: 'surprise', think: 'think', wink: 'peace', concern: 'heart' }[expression] || 'explain';
    this.setExpression(expression);
    this.play(g, { face: expression });
    return this.say(reply);
  }
  set look(v) { Object.assign(LOOK, v); applyLook(this.looks); }
  stats() { return this.stage.stats(); }
}
