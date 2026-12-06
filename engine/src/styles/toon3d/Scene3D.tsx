// One beat of the toon 3D style: primitive set + cast, solved camera, time-of-day light rig.
import React from 'react';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import type {Beat, Plan} from '../../core/types';
import {PLACES, SKIES} from '../../core/world';
import {hash, lerp, smooth} from '../../core/util';
import {Character3D} from './Character3D';
import {Set3D, actorX, placeX} from './Set3D';
import {ScreenFx} from '../flat2d/Fx2D';

// seat things: [half width, z of a person sitting on it]
const SEAT: Record<string, [number, number]> = {sofa: [1.0, -1.65], bench: [0.85, -0.9], armchair: [0.35, -1.35], chair: [0.35, -1.35]};

const CamRig: React.FC<{plan: Plan; beat: Beat; t: number}> = ({plan, beat, t}) => {
  const {camera} = useThree();
  const vertical = plan.height > plan.width;
  const p = smooth(t, beat.start, beat.end);
  const focus = beat.cast.find((a) => a.id === beat.focus) ?? beat.cast[0];
  let tx = 0;
  let ty = vertical ? 1.25 : 1.1;
  let dist = vertical ? 7.2 : 6.2;
  if (beat.shot !== 'wide' && focus) {
    tx = focus.pose === 'lie' ? placeX(PLACES[beat.place].items.find((i) => i.thing === 'bed')?.x ?? 0.5) - 0.5 : actorX(focus.x, vertical);
    const headY = focus.pose === 'lie' ? 0.9 : focus.pose === 'sit' ? 1.3 : 1.62;
    ty = beat.shot === 'close' ? headY - 0.12 : headY - 0.45;
    dist = (beat.shot === 'close' ? 3.1 : 4.6) * (vertical ? 1 : 0.85);
  } else if (beat.cast.length) {
    const xs = beat.cast.map((a) => actorX(a.x, vertical));
    tx = ((Math.min(...xs) + Math.max(...xs)) / 2) * 0.5;
  }
  let side = 0;
  switch (beat.move) {
    case 'push_in':
      dist *= lerp(1.12, 0.94, p);
      break;
    case 'pull_out':
      dist *= lerp(0.94, 1.12, p);
      break;
    case 'pan_left':
      side = lerp(0.6, -0.6, p);
      break;
    case 'pan_right':
      side = lerp(-0.6, 0.6, p);
      break;
    case 'drift':
      side = Math.sin(t * 0.3) * 0.4;
      break;
    default:
      dist *= lerp(1.0, 0.97, p);
  }
  const cam = camera as THREE.PerspectiveCamera;
  cam.fov = vertical ? 42 : 36;
  cam.position.set(tx + side, ty + dist * 0.12, dist);
  cam.lookAt(tx + side * 0.3, ty, 0);
  cam.updateProjectionMatrix();
  return null;
};

export const Scene3D: React.FC<{plan: Plan; beat: Beat; t: number}> = ({plan, beat, t}) => {
  const vertical = plan.height > plan.width;
  const sky = SKIES[beat.time];
  const def = PLACES[beat.place] ?? PLACES.living_room;
  const bed = def.items.find((i) => i.thing === 'bed');
  const sunCol = beat.time === 'evening' ? '#ffb27a' : beat.time === 'dawn' ? '#ffd2b0' : beat.time === 'night' ? '#8fa3ff' : '#fff6e5';
  return (
    <>
      <ThreeCanvas width={plan.width} height={plan.height} camera={{fov: 40, near: 0.1, far: 200, position: [0, 1.5, 7]}} shadows gl={{antialias: true, preserveDrawingBuffer: true}}>
        <CamRig plan={plan} beat={beat} t={t} />
        <hemisphereLight args={[sky.top, def.floor, 0.9 * sky.light + 0.3]} />
        <ambientLight intensity={0.35 + 0.25 * sky.light} />
        <directionalLight
          position={[4, 8, 6]}
          intensity={2.2 * sky.light}
          color={sunCol}
          castShadow
          shadow-mapSize-width={1024}
          shadow-mapSize-height={1024}
          shadow-camera-left={-8}
          shadow-camera-right={8}
          shadow-camera-top={8}
          shadow-camera-bottom={-8}
          shadow-bias={-0.0005}
        />
        <Set3D place={beat.place} time={beat.time} t={t} />
        {beat.cast.map((a, i) => {
          const who = plan.cast.find((c) => c.id === a.id) ?? plan.cast[0];
          if (!who) return null;
          let x = actorX(a.x, vertical);
          let lieY: number | undefined;
          if (a.pose === 'lie') {
            if (bed) {
              x = placeX(bed.x);
              lieY = 0.82;
            } else lieY = 0.18;
          }
          const seed = Math.floor(hash(who.id.length * 13 + i) * 1000);
          const seat = a.pose === 'sit' ? def.items.find((it) => SEAT[it.thing] && Math.abs(placeX(it.x) - x) < SEAT[it.thing][0]) : undefined;
          const z = a.pose === 'lie' && bed ? -1.7 : seat ? SEAT[seat.thing][1] : 0;
          return (
            <group key={a.id + i} position={[0, 0, z]}>
              {a.pose === 'sit' && !seat && (
                <mesh position={[x, 0.22, -0.05]} castShadow receiveShadow>
                  <boxGeometry args={[0.7, 0.44, 0.6]} />
                  <meshToonMaterial color={def.accent} />
                </mesh>
              )}
              <Character3D actor={a} who={who} x={x} t={t} tBeat={t - beat.start} seed={seed} lieY={lieY} />
            </group>
          );
        })}
        {beat.time === 'night' && <fog attach="fog" args={['#141b45', 8, 40]} />}
      </ThreeCanvas>
      <svg width={plan.width} height={plan.height} style={{position: 'absolute', left: 0, top: 0}}>
        <ScreenFx fx={beat.fx} W={plan.width} H={plan.height} t={t} anime={false} />
      </svg>
    </>
  );
};
