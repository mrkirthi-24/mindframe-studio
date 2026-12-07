// Toon 3D character (chibi proportions, cel shading, ink outline). Uses the same skeleton as the 2D styles,
// so a pose means the same thing in every style.
import React from 'react';
import * as THREE from 'three';
import type {Actor, CastMember} from '../../core/types';
import {skeleton, scaleFor, type P} from '../../core/rig';
import {blink, lerp, mouthOpen, shade} from '../../core/util';
import {browAngles} from '../flat2d/Character2D';
import {Ball, Bone, INK3, Toon} from './parts';

export const S3 = 0.0175; // world units per rig unit (figure ~1.75 tall)
const HEAD_R = 14.5; // head radius in rig units

const yawOf = (a: Actor) => (a.facing === 'left' ? -0.45 : a.facing === 'right' ? 0.45 : 0);
const bodyWidth = (look: CastMember['look']) => (look.body === 'slim' ? 0.85 : look.body === 'round' ? 1.25 : 1);

/** world points of an actor's head centre (+ its radius) and chest front, placed exactly as Character3D draws them
 * inside a group at z = gz. Used to put effects on people. */
export function bodyPoints3d(actor: Actor, who: CastMember, x: number, t: number, tBeat: number, seed: number, lieY: number | undefined, gz: number) {
  const look = who.look;
  const sk = skeleton(look, actor.pose, tBeat, t, seed, HEAD_R);
  const k = S3 * scaleFor(look);
  const head = new THREE.Vector3(sk.head.x * k, -sk.head.y * k, 0);
  const chest = new THREE.Vector3(lerp(sk.neck.x, sk.hip.x, 0.35) * k, -lerp(sk.neck.y, sk.hip.y, 0.35) * k, 0.16 * bodyWidth(look) + 0.06);
  const r = HEAD_R * k;
  if (sk.rot !== 0) {
    // lying: the body sits 0.85 down inside a group at (x, lieY) turned a quarter turn about z
    const turn = (q: THREE.Vector3) => new THREE.Vector3(x - (q.y - 0.85), (lieY ?? 0.15) + q.x, gz + q.z);
    return {head: turn(head), chest: turn(chest), r};
  }
  const up = new THREE.Vector3(0, 1, 0);
  const base = new THREE.Vector3(x, -sk.lift * k, gz);
  const place = (q: THREE.Vector3) => q.applyAxisAngle(up, yawOf(actor) * 0.5).add(base);
  return {head: place(head), chest: place(chest), r};
}

export const Character3D: React.FC<{
  actor: Actor;
  who: CastMember;
  x: number;
  t: number;
  tBeat: number;
  seed: number;
  lieY?: number;
}> = ({actor, who, x, t, tBeat, seed, lieY}) => {
  const look = who.look;
  const R = HEAD_R;
  const sk = skeleton(look, actor.pose, tBeat, t, seed, R);
  const k = S3 * scaleFor(look);
  const sit = sk.seat;
  const v = (p: P, z = 0) => new THREE.Vector3(p.x * k, -p.y * k, z);
  const ex = actor.expression;
  const open = actor.talking ? mouthOpen(t, actor.speech) : 0;
  const shut = blink(t, seed) === 1 || (ex === 'calm' && actor.pose === 'breathe');
  const happy = ex === 'happy' || ex === 'hopeful';
  const yaw = yawOf(actor);
  const lie = sk.rot !== 0;
  const head = v(sk.head);
  const hr = R * k;
  const [bi, bo] = browAngles(ex);
  const hairCol = look.hair;
  const limbs = (
    <>
      {sk.legs.map((l, i) => {
        const knee = v(l.b, sit ? 0.32 : 0);
        const foot = v(l.c, sit ? 0.34 : 0);
        return (
          <group key={`l${i}`}>
            <Bone a={v(l.a)} b={knee} r={0.075} color={look.bottom} />
            <Bone a={knee} b={foot} r={0.07} color={look.bottom} />
            <Ball p={[foot.x, foot.y - 0.02, foot.z + 0.06]} r={0.085} color="#2f2f3a" scale={[1, 0.6, 1.5]} />
          </group>
        );
      })}
      {sk.arms.map((a, i) => {
        // arms crossing the body come forward so they never sink into the torso
        const inward = a.c.x * (i ? 1 : -1) < 4;
        const z = inward ? 0.2 : 0.02;
        const hand = v(a.c, z);
        return (
          <group key={`a${i}`}>
            <Bone a={v(a.a, 0.02)} b={v(a.b, z * 0.6)} r={0.06} color={look.top} />
            <Bone a={v(a.b, z * 0.6)} b={hand} r={0.055} color={look.top} />
            <Ball p={[hand.x, hand.y, hand.z]} r={0.065} color={look.skin} />
            {actor.pose === 'phone' && i === 1 && (
              <mesh position={[hand.x, hand.y + 0.08, hand.z + 0.06]} rotation={[-0.5, 0, 0]}>
                <boxGeometry args={[0.1, 0.18, 0.02]} />
                <meshBasicMaterial color="#9fd8ff" />
              </mesh>
            )}
          </group>
        );
      })}
    </>
  );
  const bw = bodyWidth(look);
  const torsoTop = v(sk.neck);
  const torsoBot = v(sk.hip);
  const face = (
    <group position={[head.x, head.y, head.z]} rotation={[sk.headTilt * -0.012, yaw, -sk.headTilt * 0.01]}>
      <Ball p={[0, 0, 0]} r={hr} color={look.skin} outline={0.018} />
      {/* eyes */}
      {[-1, 1].map((s) =>
        shut || happy ? (
          <mesh key={s} position={[s * hr * 0.36, hr * 0.08, hr * 0.93]} rotation={[0, 0, happy && !shut ? 0 : Math.PI]}>
            <torusGeometry args={[hr * 0.14, hr * 0.03, 6, 12, Math.PI]} />
            <meshBasicMaterial color={INK3} />
          </mesh>
        ) : (
          <group key={s} position={[s * hr * 0.36, hr * 0.06, hr * 0.9]}>
            <mesh scale={[1, ex === 'surprised' ? 1.5 : ex === 'tired' ? 0.6 : 1.25, 0.5]}>
              <sphereGeometry args={[hr * 0.15, 16, 12]} />
              <meshBasicMaterial color={INK3} />
            </mesh>
            <mesh position={[hr * 0.05, hr * 0.07, hr * 0.06]}>
              <sphereGeometry args={[hr * 0.05, 8, 8]} />
              <meshBasicMaterial color="#ffffff" />
            </mesh>
          </group>
        ),
      )}
      {/* brows */}
      {[-1, 1].map((s) => (
        <mesh key={`b${s}`} position={[s * hr * 0.36, hr * (0.36 + (bi + bo) * 0.02), hr * 0.9]} rotation={[0, 0, s * (bo - bi) * 0.12]}>
          <boxGeometry args={[hr * 0.3, hr * 0.06, hr * 0.05]} />
          <meshBasicMaterial color={shade(hairCol, -0.3)} />
        </mesh>
      ))}
      {/* cheeks */}
      {(happy || ex === 'calm') &&
        [-1, 1].map((s) => (
          <mesh key={`c${s}`} position={[s * hr * 0.55, -hr * 0.2, hr * 0.8]} scale={[1, 0.6, 0.3]}>
            <sphereGeometry args={[hr * 0.13, 12, 8]} />
            <meshBasicMaterial color="#ff9aa8" transparent opacity={0.6} />
          </mesh>
        ))}
      {/* mouth */}
      {open > 0.05 ? (
        <mesh position={[0, -hr * 0.38, hr * 0.92]} scale={[1, 0.4 + open * 0.9, 0.4]}>
          <sphereGeometry args={[hr * 0.13, 12, 10]} />
          <meshBasicMaterial color="#7a2e3a" />
        </mesh>
      ) : (
        <mesh position={[0, -hr * (ex === 'sad' || ex === 'tired' ? 0.45 : 0.32), hr * 0.93]} rotation={[0, 0, ex === 'sad' || ex === 'tired' || ex === 'anxious' ? 0 : Math.PI]}>
          <torusGeometry args={[hr * (ex === 'surprised' ? 0.08 : 0.16), hr * 0.03, 6, 12, ex === 'surprised' ? Math.PI * 2 : Math.PI]} />
          <meshBasicMaterial color={INK3} />
        </mesh>
      )}
      {look.glasses &&
        [-1, 1].map((s) => (
          <mesh key={`g${s}`} position={[s * hr * 0.36, hr * 0.06, hr * 0.98]}>
            <torusGeometry args={[hr * 0.2, hr * 0.025, 6, 16]} />
            <meshBasicMaterial color={INK3} />
          </mesh>
        ))}
      {/* hair */}
      {look.hairStyle !== 'bald' && (
        <group>
          <mesh rotation={[-0.35, 0, 0]} castShadow>
            <sphereGeometry args={[hr * 1.07, 28, 16, 0, Math.PI * 2, 0, Math.PI * (look.hairStyle === 'short' || look.hairStyle === 'spiky' ? 0.42 : 0.5)]} />
            <Toon color={hairCol} />
          </mesh>
          {(look.hairStyle === 'long' || look.hairStyle === 'bob') && (
            <mesh position={[0, look.hairStyle === 'long' ? -hr * 0.6 : -hr * 0.2, -hr * 0.35]} scale={[1.05, look.hairStyle === 'long' ? 1.6 : 0.9, 0.7]}>
              <sphereGeometry args={[hr, 20, 14]} />
              <Toon color={shade(hairCol, -0.08)} />
            </mesh>
          )}
          {look.hairStyle === 'bun' && <Ball p={[0, hr * 1.05, -hr * 0.2]} r={hr * 0.42} color={hairCol} />}
          {look.hairStyle === 'spiky' &&
            [-0.6, -0.2, 0.2, 0.6].map((s, i) => (
              <mesh key={i} position={[s * hr, hr * 0.95, -hr * 0.05]} rotation={[-0.2, 0, -s * 0.6]}>
                <coneGeometry args={[hr * 0.25, hr * 0.6, 6]} />
                <Toon color={hairCol} />
              </mesh>
            ))}
          {look.hairStyle === 'curly' &&
            Array.from({length: 8}).map((_, i) => {
              const a = (i / 8) * Math.PI * 2;
              return <Ball key={i} p={[Math.cos(a) * hr * 0.85, hr * 0.55 + Math.sin(a * 2) * hr * 0.1, Math.sin(a) * hr * 0.85]} r={hr * 0.32} color={hairCol} outline={0} />;
            })}
        </group>
      )}
      {look.beard && (
        <mesh position={[0, -hr * 0.55, hr * 0.6]} scale={[1, 0.6, 0.6]}>
          <sphereGeometry args={[hr * 0.6, 16, 10]} />
          <Toon color={hairCol} />
        </mesh>
      )}
    </group>
  );
  const body = (
    <group>
      {limbs}
      <Bone a={torsoBot} b={torsoTop} r={0.16 * bw} color={look.top} outline={0.016} />
      <Bone a={new THREE.Vector3(torsoTop.x, torsoTop.y - 0.02, 0)} b={new THREE.Vector3(torsoTop.x, torsoTop.y + 0.06, 0)} r={0.05} color={look.skin} outline={0} />
      {face}
    </group>
  );
  if (lie)
    return (
      <group position={[x, lieY ?? 0.15, 0]} rotation={[0, 0, Math.PI / 2]}>
        <group position={[0, -0.85, 0]}>{body}</group>
      </group>
    );
  return (
    <group position={[x, -sk.lift * k, 0]} rotation={[0, yaw * 0.5, 0]}>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.005 + sk.lift * k, 0]}>
        <circleGeometry args={[0.32, 24]} />
        <meshBasicMaterial color="#000" transparent opacity={0.18} />
      </mesh>
      {body}
    </group>
  );
};
