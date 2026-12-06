// Small three.js building blocks for the toon 3D style: toon material, outlined bones, primitives.
import React, {useMemo} from 'react';
import * as THREE from 'three';

let gradient: THREE.DataTexture | null = null;
/** 3-step toon ramp (shadow / mid / lit) shared by every toon material */
export function toonRamp(): THREE.DataTexture {
  if (gradient) return gradient;
  const data = new Uint8Array([90, 90, 90, 255, 180, 180, 180, 255, 255, 255, 255, 255]);
  gradient = new THREE.DataTexture(data, 3, 1, THREE.RGBAFormat);
  gradient.minFilter = THREE.NearestFilter;
  gradient.magFilter = THREE.NearestFilter;
  gradient.needsUpdate = true;
  return gradient;
}

export const Toon: React.FC<{color: string; emissive?: string; emissiveIntensity?: number}> = ({color, emissive, emissiveIntensity}) => (
  <meshToonMaterial color={color} gradientMap={toonRamp()} emissive={emissive ?? '#000000'} emissiveIntensity={emissiveIntensity ?? 0} />
);

export const INK3 = '#231a3a';

const UP = new THREE.Vector3(0, 1, 0);

/** a capsule from a to b (world units) with an inverted-hull ink outline */
export const Bone: React.FC<{a: THREE.Vector3; b: THREE.Vector3; r: number; color: string; outline?: number}> = ({a, b, r, color, outline = 0.014}) => {
  const {pos, quat, len} = useMemo(() => {
    const d = new THREE.Vector3().subVectors(b, a);
    const l = Math.max(0.001, d.length());
    const q = new THREE.Quaternion().setFromUnitVectors(UP, d.clone().normalize());
    return {pos: new THREE.Vector3().addVectors(a, b).multiplyScalar(0.5), quat: q, len: l};
  }, [a, b]);
  return (
    <group position={pos} quaternion={quat}>
      <mesh castShadow>
        <capsuleGeometry args={[r, len, 4, 10]} />
        <Toon color={color} />
      </mesh>
      {outline > 0 && (
        <mesh>
          <capsuleGeometry args={[r + outline, len, 4, 10]} />
          <meshBasicMaterial color={INK3} side={THREE.BackSide} />
        </mesh>
      )}
    </group>
  );
};

export const Ball: React.FC<{p: [number, number, number]; r: number; color: string; outline?: number; scale?: [number, number, number]}> = ({p, r, color, outline = 0.014, scale}) => (
  <group position={p} scale={scale}>
    <mesh castShadow>
      <sphereGeometry args={[r, 24, 16]} />
      <Toon color={color} />
    </mesh>
    {outline > 0 && (
      <mesh>
        <sphereGeometry args={[r + outline, 24, 16]} />
        <meshBasicMaterial color={INK3} side={THREE.BackSide} />
      </mesh>
    )}
  </group>
);

export const Box: React.FC<{
  p: [number, number, number];
  s: [number, number, number];
  color: string;
  rot?: [number, number, number];
  emissive?: string;
  ei?: number;
  shadow?: boolean;
}> = ({p, s, color, rot, emissive, ei, shadow = true}) => (
  <mesh position={p} rotation={rot} castShadow={shadow} receiveShadow>
    <boxGeometry args={s} />
    <Toon color={color} emissive={emissive} emissiveIntensity={ei} />
  </mesh>
);

export const Cyl: React.FC<{p: [number, number, number]; r: number; h: number; color: string; r2?: number; seg?: number; rot?: [number, number, number]; emissive?: string; ei?: number}> = ({
  p,
  r,
  h,
  color,
  r2,
  seg = 16,
  rot,
  emissive,
  ei,
}) => (
  <mesh position={p} rotation={rot} castShadow receiveShadow>
    <cylinderGeometry args={[r2 ?? r, r, h, seg]} />
    <Toon color={color} emissive={emissive} emissiveIntensity={ei} />
  </mesh>
);

/** big inside-out sphere with a vertical gradient: the sky */
export const SkyDome: React.FC<{top: string; bottom: string}> = ({top, bottom}) => {
  const mat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        side: THREE.BackSide,
        depthWrite: false,
        uniforms: {top: {value: new THREE.Color(top)}, bottom: {value: new THREE.Color(bottom)}},
        vertexShader: 'varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
        fragmentShader: 'uniform vec3 top; uniform vec3 bottom; varying vec3 vP; void main(){ float k = smoothstep(-0.05, 0.6, vP.y); gl_FragColor = vec4(mix(bottom, top, k), 1.0); }',
      }),
    [top, bottom],
  );
  return (
    <mesh material={mat}>
      <sphereGeometry args={[60, 32, 16]} />
    </mesh>
  );
};
