// One beat of the toon 3D style: primitive set + cast, solved camera, time-of-day light rig.
import React from 'react';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import type {Beat, Plan} from '../../core/types';
import {PLACES, SKIES} from '../../core/world';
import {hash} from '../../core/util';
import {stageMetrics} from '../../core/camera2d';
import {faceBox, headFxSpots} from '../../core/headfx';
import {brandSpot} from '../../core/Overlays';
import {Character3D, bodyPoints3d} from './Character3D';
import {Set3D, actorX, placeX} from './Set3D';
import {camera3d, projector, type Cam3} from './camera3d';
import {HeadFx3D, type CloudAt} from './Fx3D';
import {ScreenFx} from '../flat2d/Fx2D';

// seat things: [half width, z of a person sitting on it]
const SEAT: Record<string, [number, number]> = {sofa: [1.0, -1.65], bench: [0.85, -0.9], armchair: [0.35, -1.35], chair: [0.35, -1.35]};

/** points the render's camera at the solved view (camera3d) */
const CamRig: React.FC<{c: Cam3}> = ({c}) => {
  const {camera} = useThree();
  const cam = camera as THREE.PerspectiveCamera;
  cam.fov = c.fov;
  cam.position.set(...c.pos);
  cam.lookAt(...c.look);
  cam.updateProjectionMatrix();
  return null;
};

export const Scene3D: React.FC<{plan: Plan; beat: Beat; t: number}> = ({plan, beat, t}) => {
  const vertical = plan.height > plan.width;
  const sky = SKIES[beat.time];
  const def = PLACES[beat.place] ?? PLACES.living_room;
  const bed = def.items.find((i) => i.thing === 'bed');
  const sunCol = beat.time === 'evening' ? '#ffb27a' : beat.time === 'dawn' ? '#ffd2b0' : beat.time === 'night' ? '#8fa3ff' : '#fff6e5';
  const c3 = camera3d(plan, beat, t);
  // where each actor is: x, lying height, depth (on a seat / in bed), seat
  const stage = beat.cast.flatMap((a, i) => {
    const who = plan.cast.find((c) => c.id === a.id) ?? plan.cast[0];
    if (!who) return [];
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
    return [{a, i, who, x, lieY, seed, seat, z}];
  });
  // head effects on the focus actor (the first one if the beat names none), placed on screen like the 2D styles
  const headFx = (() => {
    if (!beat.fx.some((f) => f === 'thought_cloud' || f === 'storm_cloud' || f === 'heart_glow')) return null;
    const focus = beat.focus ? stage.find((e) => e.a.id === beat.focus) : stage[0];
    if (!focus) return null;
    const proj = projector(plan, c3);
    const pts = (e: (typeof stage)[number]) => bodyPoints3d(e.a, e.who, e.x, t, t - beat.start, e.seed, e.lieY, e.z);
    const onScreen = (e: (typeof stage)[number]) => {
      const b = pts(e);
      const h = proj.toScreen(b.head);
      const r = b.r / proj.perPx(h.depth); // head radius in px
      return {b, h, r, box: faceBox(h.x, h.y, r * 1.2, r * 1.35, r * 1.05)};
    };
    const me = onScreen(focus);
    const s = Math.min(me.r / 13, stageMetrics(plan).unit * 1.6);
    const spots = headFxSpots({sx: me.h.x, sy: me.h.y, s, face: me.box, avoid: [brandSpot(plan).box, ...stage.filter((e) => e !== focus).map((e) => onScreen(e).box)], W: plan.width, H: plan.height});
    const depth = Math.max(0.6, me.h.depth - 0.45); // just in front of the head
    const at = (spot: CloudAt['spot']): CloudAt => ({spot, depth, s});
    return {proj, thought: at(spots.thought), storm: at(spots.storm), chest: me.b.chest};
  })();
  return (
    <>
      <ThreeCanvas width={plan.width} height={plan.height} camera={{fov: 40, near: 0.1, far: 200, position: [0, 1.5, 7]}} shadows gl={{antialias: true, preserveDrawingBuffer: true}}>
        <CamRig c={c3} />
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
        {stage.map(({a, i, who, x, lieY, seed, seat, z}) => (
          <group key={a.id + i} position={[0, 0, z]}>
            {a.pose === 'sit' && !seat && (
              <mesh position={[x, 0.22, -0.05]} castShadow receiveShadow>
                <boxGeometry args={[0.7, 0.44, 0.6]} />
                <meshToonMaterial color={def.accent} />
              </mesh>
            )}
            <Character3D actor={a} who={who} x={x} t={t} tBeat={t - beat.start} seed={seed} lieY={lieY} />
          </group>
        ))}
        {headFx && <HeadFx3D fx={beat.fx} proj={headFx.proj} t={t} thought={headFx.thought} storm={headFx.storm} chest={headFx.chest} />}
        {beat.time === 'night' && <fog attach="fog" args={['#141b45', 8, 40]} />}
      </ThreeCanvas>
      <svg width={plan.width} height={plan.height} style={{position: 'absolute', left: 0, top: 0}}>
        <ScreenFx fx={beat.fx} W={plan.width} H={plan.height} t={t} anime={false} />
      </svg>
    </>
  );
};
