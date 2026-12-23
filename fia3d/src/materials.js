// Acabado de los materiales MToon: neón con bloom, brillo del pelo, piel cálida y luz de borde azul.
import * as THREE from 'three';

export const LOOK = {
  neon: 0.42,         // brillo de líneas, logos y suelas (1 = el máximo guardado en el atlas)
  rim: 1.0,           // multiplica la luz de borde azul de todos los materiales
  sceneRim: 1.0,      // lo ajusta cada escenario (en la playa, menos borde de neón)
  sceneSkin: [1, 1, 1], // y también el tono de la piel (cada luz la tiñe distinto)
  hairSpec: 0.3,      // fuerza del brillo del pelo que se mueve con la cámara (el fijo va pintado en la textura)
  skin: 0.85,         // cuánto se le quita a la piel el tinte azul del escenario (0 = nada, 1 = todo)
  skinGain: 1.12,     // claridad de la piel
};

// Luz sin tinte: la piel (y en parte el pelo) conserva su color aunque el escenario la ilumine de azul.
const CLEAN_LIGHT = /* glsl */ `
  {
    vec3 li = max( reflectedLight.directSpecular, vec3( 1e-3 ) );
    vec3 tintL = li / dot( li, vec3( 0.3, 0.5, 0.2 ) );
    col /= mix( vec3( 1.0 ), tintL, lightClean );
  }
`;

// Brillo de pelo tipo anime (Kajiya-Kay): recorre los mechones con la cámara, pero roto por las hebras pintadas
// (nunca una franja lisa, como de plástico). La dirección del mechón se aproxima con "hacia abajo" sobre la superficie.
const HAIR_SPEC = /* glsl */ `
  {
    vec3 upV = normalize( ( viewMatrix * vec4( 0.0, 1.0, 0.0, 0.0 ) ).xyz );
    vec3 T = normalize( upV - normal * dot( normal, upV ) + 1e-4 );
    #ifdef USE_MAP
      float strand = dot( texture2D( map, mapUv ).rgb, vec3( 0.299, 0.587, 0.114 ) );
    #else
      float strand = 0.25;
    #endif
    vec3 L = normalize( ( viewMatrix * vec4( -0.35, 0.75, 0.55, 0.0 ) ).xyz );
    vec3 H = normalize( L + viewDir );
    float th = dot( normalize( T + normal * ( 0.1 + ( strand - 0.22 ) * 2.5 ) ), H );
    float s = pow( sqrt( max( 0.0, 1.0 - th * th ) ), 70.0 ) * smoothstep( 0.17, 0.3, strand );
    float lit = smoothstep( 0.0, 0.5, dot( normal, L ) );
    col += hairSpecStrength * lit * s * vec3( 0.42, 0.72, 0.95 );
  }
`;

// Todo lo que no es emisivo se limita a 1.0 antes de sumar la emisión: así el bloom (umbral 1.0)
// solo toca neones y logos, no el pelo ni la piel iluminados. En pantalla no cambia nada más,
// porque sin tone mapping la pantalla ya corta en 1.0.
const LDR_CLAMP = /* glsl */ `
  col = min( col, vec3( 1.0 ) );
`;

// Tela transparente (chaqueta de playa): casi invisible de frente, blanca y más densa en los pliegues, con un brillo suave.
const SHEER = /* glsl */ `
  {
    float fz = pow( 1.0 - abs( dot( normal, viewDir ) ), 1.6 );
    vec3 L = normalize( ( viewMatrix * vec4( -0.35, 0.75, 0.55, 0.0 ) ).xyz ), H = normalize( L + viewDir );
    float sp = pow( max( abs( dot( normal, H ) ), 0.0 ), 60.0 );
    float li = clamp( dot( reflectedLight.directSpecular, vec3( 0.4 ) ), 0.25, 1.0 );
    col = mix( col, vec3( 0.93, 0.97, 1.0 ) * li, fz * 0.75 + sp * 0.5 );
    diffuseColor.a = clamp( mix( diffuseColor.a, 0.86, fz ) + sp * 0.3, 0.0, 0.92 );
  }
`;

// Con bordes suaves (MSAA) un píxel del borde puede quedar fuera de su triángulo; así se calcula dentro y no salen puntitos claros.
const centroid = (src) => src.replace('#include <normal_pars_fragment>', THREE.ShaderChunk.normal_pars_fragment)
  .replace(/^(\s*)varying (vec2 vUv|vec3 vNormal|vec3 vViewPosition);/gm, '$1centroid varying $2;');

function patchMToon(mat, { hair = false, clean = 0, sheer = false } = {}) {
  if (hair) mat.uniforms.hairSpecStrength = { value: LOOK.hairSpec };
  if (clean) mat.uniforms.lightClean = { value: clean };
  const prev = mat.onBeforeCompile;
  mat.onBeforeCompile = (sh, r) => {
    prev && prev.call(mat, sh, r);
    let pre = '', post = LDR_CLAMP;
    sh.vertexShader = centroid(sh.vertexShader); sh.fragmentShader = centroid(sh.fragmentShader);
    if (clean) { sh.uniforms.lightClean = mat.uniforms.lightClean; sh.fragmentShader = 'uniform float lightClean;\n' + sh.fragmentShader; pre = CLEAN_LIGHT; }
    if (sheer) post = SHEER + post;
    if (hair) { sh.uniforms.hairSpecStrength = mat.uniforms.hairSpecStrength; sh.fragmentShader = 'uniform float hairSpecStrength;\n' + sh.fragmentShader; post = HAIR_SPEC + post; }
    sh.fragmentShader = sh.fragmentShader.replace('col += rimMix * rim;', pre + 'col += rimMix * rim;\n' + post);
  };
  // la clave de MToon ya distingue contorno/texturas: le agregamos la nuestra
  const prevKey = mat.customProgramCacheKey;
  mat.customProgramCacheKey = () => prevKey.call(mat) + (hair ? ',fia-hair' : sheer ? ',fia-sheer' : ',fia-ldr') + (clean ? '-clean' : '');
  mat.needsUpdate = true;
}

/** Ajusta todos los materiales del VRM. Devuelve una lista para cambiar LOOK en vivo con applyLook(). */
export function tuneMaterials(vrm) {
  const list = [];
  vrm.scene.traverse((o) => {
    if (!o.isMesh) return;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    for (const m of mats) {
      if (!m || !m.isMToonMaterial) continue;
      const name = m.name.replace(/ \(Outline\)$/, '');
      const e = { m, name, rim0: m.parametricRimColorFactor.clone(), em0: m.emissiveIntensity, lit0: m.color.clone(), shade0: m.shadeColorFactor.clone() };
      if (name.startsWith('Fia_Outfit')) {
        m.emissiveIntensity = 6.0;
        e.em0 = 6.0;
        if (m.emissiveMap) { m.emissiveMap.generateMipmaps = false; m.emissiveMap.minFilter = THREE.LinearFilter; }
        if (m.map) { m.map.generateMipmaps = false; m.map.minFilter = THREE.LinearFilter; }
      }
      // las caras casi de canto se empujan un poco hacia atrás: así la piel del brazo no asoma en puntitos a través de la manga
      if (/^(Fia_Outfit|Fia_Sheer|Body_00)/.test(name)) { m.polygonOffset = true; m.polygonOffsetFactor = 1; }
      const sheer = name.startsWith('Fia_Sheer'); if (sheer) { m.forceSinglePass = false; m.depthWrite = false; o.renderOrder = 5; } // primero la cara de atrás, luego la de delante
      const skin = /^(Body_00|Face_00|FaceMouth|FaceBrow|EyeWhite|EyeIris)/.test(name), hair = /^Hair/.test(name);
      e.clean = m.isOutline ? 0 : skin ? 1 : hair ? 0.6 : 0;
      patchMToon(m, { hair: name.startsWith('Hair_00') && !m.isOutline, clean: e.clean, sheer });
      list.push(e);
    }
  });
  applyLook(list);
  return list;
}

export function applyLook(list) {
  for (const e of list) {
    e.m.parametricRimColorFactor.copy(e.rim0).multiplyScalar(LOOK.rim * (e.name.startsWith('Fia_Sheer') ? 1 : LOOK.sceneRim));
    if (e.name.startsWith('Fia_Outfit')) e.m.emissiveIntensity = e.em0 * LOOK.neon;
    if (e.m.uniforms.hairSpecStrength) e.m.uniforms.hairSpecStrength.value = LOOK.hairSpec;
    if (/^(Body_00|Face_00)/.test(e.name) && !e.m.isOutline) for (const [c, c0] of [[e.m.color, e.lit0], [e.m.shadeColorFactor, e.shade0]]) { const k = LOOK.sceneSkin, g = LOOK.skinGain; c.setRGB(c0.r * k[0] * g, c0.g * k[1] * g, c0.b * k[2] * g); }
    if (e.m.uniforms.lightClean) e.m.uniforms.lightClean.value = e.clean * LOOK.skin;
  }
}
