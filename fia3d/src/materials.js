// Acabado de los materiales MToon: neón con bloom, brillo anisotrópico del pelo y luz de borde azul.
import * as THREE from 'three';

export const LOOK = {
  neon: 0.42,         // brillo de líneas, logos y suelas (1 = el máximo guardado en el atlas)
  rim: 1.0,           // multiplica la luz de borde azul de todos los materiales
  hairSpec: 0.55,     // fuerza del brillo del pelo
};

// Brillo de pelo tipo anime (Kajiya-Kay): una banda de luz que corre a lo largo de los mechones.
// La dirección del mechón se aproxima con "hacia abajo" proyectado en la superficie (el pelo cae).
const HAIR_SPEC = /* glsl */ `
  {
    vec3 upV = normalize( ( viewMatrix * vec4( 0.0, 1.0, 0.0, 0.0 ) ).xyz );
    vec3 T = normalize( upV - normal * dot( normal, upV ) + 1e-4 );
    #ifdef USE_MAP
      float strand = dot( texture2D( map, mapUv ).rgb, vec3( 0.299, 0.587, 0.114 ) );
    #else
      float strand = 0.5;
    #endif
    vec3 L = normalize( ( viewMatrix * vec4( -0.35, 0.75, 0.55, 0.0 ) ).xyz );
    vec3 H = normalize( L + viewDir );
    vec3 T1 = normalize( T + normal * ( 0.18 + ( strand - 0.5 ) * 0.9 ) );
    vec3 T2 = normalize( T + normal * ( -0.12 + ( strand - 0.5 ) * 0.5 ) );
    float th1 = dot( T1, H ), th2 = dot( T2, H );
    float s1 = pow( sqrt( max( 0.0, 1.0 - th1 * th1 ) ), 110.0 );
    float s2 = pow( sqrt( max( 0.0, 1.0 - th2 * th2 ) ), 28.0 ) * 0.25;
    float lit = smoothstep( -0.1, 0.4, dot( normal, L ) );
    col += hairSpecStrength * lit * ( s1 * vec3( 0.78, 0.93, 1.0 ) + s2 * vec3( 0.35, 0.65, 1.0 ) );
  }
`;

// Todo lo que no es emisivo se limita a 1.0 antes de sumar la emisión: así el bloom (umbral 1.0)
// solo toca neones y logos, no el pelo ni la piel iluminados. En pantalla no cambia nada más,
// porque sin tone mapping la pantalla ya corta en 1.0.
const LDR_CLAMP = /* glsl */ `
  col = min( col, vec3( 1.0 ) );
`;

function patchMToon(mat, { hair = false } = {}) {
  if (hair) mat.uniforms.hairSpecStrength = { value: LOOK.hairSpec };
  const prev = mat.onBeforeCompile;
  mat.onBeforeCompile = (sh, r) => {
    prev && prev.call(mat, sh, r);
    let inject = LDR_CLAMP;
    if (hair) {
      sh.uniforms.hairSpecStrength = mat.uniforms.hairSpecStrength;
      sh.fragmentShader = 'uniform float hairSpecStrength;\n' + sh.fragmentShader;
      inject = HAIR_SPEC + inject;
    }
    sh.fragmentShader = sh.fragmentShader.replace('col += rimMix * rim;', 'col += rimMix * rim;\n' + inject);
  };
  // la clave de MToon ya distingue contorno/texturas: le agregamos la nuestra
  const prevKey = mat.customProgramCacheKey;
  mat.customProgramCacheKey = () => prevKey.call(mat) + (hair ? ',fia-hair' : ',fia-ldr');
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
      const e = { m, name, rim0: m.parametricRimColorFactor.clone(), em0: m.emissiveIntensity };
      if (name.startsWith('Fia_Outfit')) {
        m.emissiveIntensity = 6.0;
        e.em0 = 6.0;
        if (m.emissiveMap) { m.emissiveMap.generateMipmaps = false; m.emissiveMap.minFilter = THREE.LinearFilter; }
        if (m.map) { m.map.generateMipmaps = false; m.map.minFilter = THREE.LinearFilter; }
      }
      patchMToon(m, { hair: name.startsWith('Hair_00') && !m.isOutline });
      list.push(e);
    }
  });
  applyLook(list);
  return list;
}

export function applyLook(list) {
  for (const e of list) {
    e.m.parametricRimColorFactor.copy(e.rim0).multiplyScalar(LOOK.rim);
    if (e.name.startsWith('Fia_Outfit')) e.m.emissiveIntensity = e.em0 * LOOK.neon;
    if (e.m.uniforms.hairSpecStrength) e.m.uniforms.hairSpecStrength.value = LOOK.hairSpec;
  }
}
