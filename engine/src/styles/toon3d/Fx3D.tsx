// Head effects for the toon 3D style: a puffy thought cloud, a storm cloud with rain and lightning, a glowing heart.
// They are real toon meshes, but where a cloud goes is decided on screen (core/headfx), as in the 2D styles: the head
// is projected, a spot is picked (in frame, off faces and the brand tag), and the cloud is put back into the world at
// that spot, just in front of the head, turned to face the camera. Cloud shapes use the 2D cloud units (y down).
import React, {useMemo} from 'react';
import * as THREE from 'three';
import type {Fx} from '../../core/types';
import type {Spot} from '../../core/headfx';
import type {Projector} from './camera3d';
import {INK3, toonRamp} from './parts';

/** a placed cloud: its spot on screen, the view depth it sits at, and px per cloud unit */
export type CloudAt = {spot: Spot; depth: number; s: number};

const UP = new THREE.Vector3(0, 1, 0);

/** one ball of cloud, flattened toward the camera, with an ink outline; casts no shadow */
const Puff: React.FC<{x: number; y: number; r: number; color: string; glow: number}> = ({x, y, r, color, glow}) => (
  <group position={[x, y, 0]} scale={[1, 1, 0.6]}>
    <mesh>
      <sphereGeometry args={[r, 20, 14]} />
      <meshToonMaterial color={color} gradientMap={toonRamp()} emissive={color} emissiveIntensity={glow} />
    </mesh>
    <mesh>
      <sphereGeometry args={[r + 0.9, 20, 14]} />
      <meshBasicMaterial color={INK3} side={THREE.BackSide} />
    </mesh>
  </group>
);

/** a flat-coloured stroke from a to b */
const Seg: React.FC<{a: [number, number]; b: [number, number]; r: number; color: string; z: number}> = ({a, b, r, color, z}) => {
  const d = new THREE.Vector3(b[0] - a[0], b[1] - a[1], 0);
  const len = Math.max(0.001, d.length());
  const q = new THREE.Quaternion().setFromUnitVectors(UP, d.normalize());
  return (
    <mesh position={[(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z]} quaternion={q}>
      <capsuleGeometry args={[r, len, 3, 8]} />
      <meshBasicMaterial color={color} />
    </mesh>
  );
};

/** a group at a cloud's place, facing the camera, 1 local unit = 1 cloud unit on screen */
const Billboard: React.FC<{proj: Projector; at: CloudAt; dy?: number; children: React.ReactNode}> = ({proj, at, dy = 0, children}) => {
  const pos = proj.toWorld(at.spot.x, at.spot.y + dy * at.s, at.depth);
  const k = proj.perPx(at.depth) * at.s;
  return (
    <group position={pos} quaternion={proj.cam.quaternion} scale={k}>
      {children}
    </group>
  );
};

// [x, y, r] in 2D cloud units, y down (flipped when drawn)
const THOUGHT: [number, number, number][] = [
  [-15, -1, 7.5],
  [-6, -9, 9.5],
  [7, -11, 10],
  [16, -3, 7.5],
  [6, 1, 8],
  [-5, 1, 7.5],
];
const TRAIL: [number, number, number][] = [
  [-5, 15, 3.6],
  [-10, 22, 2.2],
];
const STORM: [number, number, number][] = [
  [-11, -5, 7],
  [0, -9, 9],
  [11, -5, 7.5],
  [0, -4, 6],
];

/** a soft round glow: colour fading out from the centre, drawn over everything around it */
const glowMaterial = (color: string, opacity: number) =>
  new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    depthTest: false,
    uniforms: {c: {value: new THREE.Color(color)}, o: {value: opacity}},
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
    fragmentShader: 'uniform vec3 c; uniform float o; varying vec2 vUv; void main(){ float d = length(vUv - 0.5) * 2.0; gl_FragColor = vec4(c, o * (1.0 - smoothstep(0.15, 1.0, d))); }',
  });

export const HeadFx3D: React.FC<{fx: Fx[]; proj: Projector; t: number; thought?: CloudAt; storm?: CloudAt; chest?: THREE.Vector3}> = ({fx, proj, t, thought, storm, chest}) => {
  const glow = useMemo(() => glowMaterial('#ffb3c7', 0.55), []);
  const out: React.ReactNode[] = [];
  if (fx.includes('thought_cloud') && thought) {
    const fl = thought.spot.flip ? -1 : 1;
    const P = (x: number, y: number): [number, number] => [x * fl, -y];
    const scribble = Array.from({length: 7}).map((_, i) => P(-12 + i * 4 + Math.sin(t * 6 + i), -3 + (i % 2 ? -4 : 3)));
    out.push(
      <Billboard key="tc" proj={proj} at={thought} dy={Math.sin(t * 1.5) * 1.5}>
        {[...THOUGHT, ...TRAIL].map(([x, y, r], i) => (
          <Puff key={i} x={x * fl} y={-y} r={r} color="#ffffff" glow={0.3} />
        ))}
        {/* the worry scribble, in front of the puffs */}
        {scribble.slice(1).map((b, i) => (
          <Seg key={`w${i}`} a={scribble[i]} b={b} r={0.6} color="#6b5ca5" z={7} />
        ))}
      </Billboard>,
    );
  }
  if (fx.includes('storm_cloud') && storm) {
    const flash = Math.sin(t * 9) > 0.93;
    out.push(
      <Billboard key="sc" proj={proj} at={storm}>
        {STORM.map(([x, y, r], i) => (
          <Puff key={i} x={x} y={-y} r={r} color={flash ? '#8e8aa8' : '#5d5875'} glow={0.12} />
        ))}
        {Array.from({length: 6}).map((_, i) => {
          const yy = (t * 40 + i * 4) % 14;
          return <Seg key={`r${i}`} a={[-14 + i * 6, -(2 + yy)]} b={[-15 + i * 6, -(5 + yy)]} r={0.4} color="#8fb3ff" z={0} />;
        })}
        {flash &&
          ([
            [2, 1],
            [-2, 8],
            [1, 8],
            [-2, 15],
          ] as [number, number][])
            .map(([x, y]): [number, number] => [x, -y])
            .map((p, i, all) => (i ? <Seg key={`l${i}`} a={all[i - 1]} b={p} r={0.7} color="#ffe066" z={4} /> : null))}
      </Billboard>,
    );
  }
  if (fx.includes('heart_glow') && chest) {
    const pulse = 1 + 0.08 * Math.sin(t * 4);
    out.push(
      <group key="hg" position={chest} quaternion={proj.cam.quaternion} scale={pulse}>
        {/* soft glow, drawn over the body so it reads as light */}
        <mesh position={[0, 0, -0.04]} renderOrder={10} material={glow}>
          <circleGeometry args={[0.36, 32]} />
        </mesh>
        <group scale={[1, 1, 0.6]}>
          {[-1, 1].map((sd) => (
            <mesh key={sd} position={[sd * 0.042, 0.015, 0]}>
              <sphereGeometry args={[0.055, 18, 12]} />
              <meshToonMaterial color="#ff6b8b" gradientMap={toonRamp()} emissive="#ff6b8b" emissiveIntensity={0.45} />
            </mesh>
          ))}
          <mesh position={[0, -0.05, 0]} rotation={[0, 0, Math.PI]}>
            <coneGeometry args={[0.083, 0.11, 20]} />
            <meshToonMaterial color="#ff6b8b" gradientMap={toonRamp()} emissive="#ff6b8b" emissiveIntensity={0.45} />
          </mesh>
        </group>
      </group>,
    );
  }
  return <>{out}</>;
};
