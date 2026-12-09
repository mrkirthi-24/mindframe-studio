// 2D skeleton shared by the flat 2D and anime styles (the 3D style maps the same angles onto its own joints).
// Local units: the figure is 100 tall, feet at y = 0, y grows DOWN (SVG). Angles in degrees, 0 = limb hangs down,
// positive = outward (away from the body's centre line). Elbow/knee bend is relative to the upper limb.
import type {Look, Pose} from './types';
import {breath, clamp} from './util';

export type P = {x: number; y: number};
export type Limb = {a: P; b: P; c: P}; // shoulder/hip -> elbow/knee -> hand/foot

export type Skeleton = {
  rot: number; // whole-body rotation (lie = -90)
  lift: number; // root y offset (sit lowers the body)
  lean: number; // torso lean in degrees
  hip: P;
  neck: P;
  head: P;
  headTilt: number;
  arms: [Limb, Limb]; // [screen-left, screen-right]
  legs: [Limb, Limb];
  shoulderW: number;
  hipW: number;
  seat: boolean;
};

const UPPER = 17;
const FORE = 16;
const THIGH = 23;
const SHIN = 22;

type Angles = {
  arm: [[number, number], [number, number]]; // [left, right] x [shoulder, elbow]
  leg: [[number, number], [number, number]];
  lean: number;
  tilt: number;
  lift: number;
  rot: number;
  seat?: boolean;
};

function base(): Angles {
  return {
    arm: [
      [9, 8],
      [9, 8],
    ],
    leg: [
      [4, 0],
      [4, 0],
    ],
    lean: 0,
    tilt: 0,
    lift: 0,
    rot: 0,
  };
}

/** pose angles at time t (seconds since the beat started; tt = absolute time for idle motion) */
export function poseAngles(pose: Pose, t: number, tt: number, seed: number): Angles {
  const a = base();
  const b = breath(tt, seed);
  const sway = Math.sin(tt * 1.3 + seed) * 1.5;
  a.tilt = sway * 0.6;
  switch (pose) {
    case 'talk': {
      const g = Math.sin(t * 2.6 + seed) * 0.5 + 0.5;
      a.arm[1] = [30 + g * 22, 60 + g * 30];
      a.arm[0] = [12 + g * 6, 18];
      break;
    }
    case 'walk': {
      const s = Math.sin(t * Math.PI * 2 * 0.9);
      a.arm = [
        [9 + s * 10, 12],
        [9 - s * 10, 12],
      ];
      a.leg = [
        [4 + s * 12, Math.max(0, -s) * 25],
        [4 - s * 12, Math.max(0, s) * 25],
      ];
      a.lift = -Math.abs(Math.cos(t * Math.PI * 2 * 0.9)) * 1.6;
      break;
    }
    case 'sit':
      a.leg = [
        [12, -12],
        [12, -12],
      ];
      a.lift = 15;
      a.seat = true;
      a.arm = [
        [14, 40],
        [14, 40],
      ];
      break;
    case 'lie':
      a.rot = -90;
      a.arm = [
        [14, 6],
        [14, 6],
      ];
      a.leg = [
        [3, 0],
        [3, 0],
      ];
      break;
    case 'hug_self':
      a.arm = [
        [-38, 112],
        [-38, 112],
      ];
      a.tilt = -4 + sway;
      a.lean = 3;
      break;
    case 'head_in_hands':
      a.arm = [
        [-18, 158],
        [-18, 158],
      ];
      a.tilt = 10;
      a.lean = 6;
      a.lift = 2;
      break;
    case 'breathe': {
      a.arm = [
        [18 + b * 48, 18],
        [18 + b * 48, 18],
      ];
      a.tilt = -3 * b;
      break;
    }
    case 'work': {
      const w = (t * 1.5 + seed * 0.01) % 1;
      const up = w < 0.65 ? Math.sin((w / 0.65) * Math.PI * 0.5) : 1 - Math.pow((w - 0.65) / 0.35, 2);
      a.arm[1] = [60 + up * 100, 20 + up * 30];
      a.arm[0] = [55, 25];
      a.tilt = -4;
      break;
    }
    case 'wave': {
      const w = Math.sin(t * Math.PI * 2 * 1.6);
      a.arm[1] = [150 + w * 12, 25 + w * 15];
      break;
    }
    case 'point':
      a.arm[1] = [84, 4];
      break;
    case 'phone':
      a.arm[1] = [-14, 132];
      a.arm[0] = [-8, 112];
      a.tilt = 12;
      break;
    case 'cheer': {
      const c = Math.sin(t * Math.PI * 2 * 1.2) * 6;
      a.arm = [
        [148 + c, 12],
        [148 - c, 12],
      ];
      a.lift = -Math.abs(Math.sin(t * Math.PI * 2 * 1.2)) * 3;
      break;
    }
    case 'hug':
      a.arm = [
        [-60, 70],
        [-60, 70],
      ];
      a.lean = 4;
      break;
    default:
      a.arm[0][0] += b * 2;
      a.arm[1][0] += b * 2;
  }
  return a;
}

const rad = (d: number) => (d * Math.PI) / 180;
// outward side: s = -1 for the screen-left limb, +1 for the screen-right limb
const dirOf = (deg: number, s: number): P => ({x: Math.sin(rad(deg)) * s, y: Math.cos(rad(deg))});

function limb(origin: P, s: number, a1: number, a2: number, l1: number, l2: number): Limb {
  const d1 = dirOf(a1, s);
  const b = {x: origin.x + d1.x * l1, y: origin.y + d1.y * l1};
  const d2 = dirOf(a1 + a2, s);
  const c = {x: b.x + d2.x * l2, y: b.y + d2.y * l2};
  return {a: origin, b, c};
}

export function skeleton(look: Look, pose: Pose, t: number, tt: number, seed: number, headR = 13): Skeleton {
  const an = poseAngles(pose, t, tt, seed);
  const bw = look.body === 'slim' ? 0.86 : look.body === 'round' ? 1.22 : 1;
  const shoulderW = 11 * bw;
  const hipW = 7 * bw;
  const b = breath(tt, seed);
  const hip = {x: 0, y: -(THIGH + SHIN)};
  const torso = 30;
  const leanX = Math.sin(rad(an.lean)) * torso;
  const neck = {x: hip.x + leanX, y: hip.y - torso - b * 0.8};
  const head = {x: neck.x + Math.sin(rad(an.tilt)) * 4, y: neck.y - headR - 1};
  const sh = (s: number) => ({x: neck.x + s * shoulderW, y: neck.y + 3});
  const hp = (s: number) => ({x: hip.x + s * hipW * 0.6, y: hip.y});
  const sit = !!an.seat;
  // sitting in a front view: thighs come toward the camera (short), shins hang down
  const thigh = sit ? THIGH * 0.35 : THIGH;
  return {
    rot: an.rot,
    lift: an.lift,
    lean: an.lean,
    hip,
    neck,
    head,
    headTilt: an.tilt,
    arms: [limb(sh(-1), -1, an.arm[0][0], an.arm[0][1], UPPER, FORE), limb(sh(1), 1, an.arm[1][0], an.arm[1][1], UPPER, FORE)],
    legs: [
      limb(hp(-1), -1, an.leg[0][0], an.leg[0][1], thigh, SHIN),
      limb(hp(1), 1, an.leg[1][0], an.leg[1][1], thigh, SHIN),
    ],
    shoulderW,
    hipW,
    seat: sit,
  };
}

export const limbPath = (l: Limb) => `M${l.a.x},${l.a.y} L${l.b.x},${l.b.y} L${l.c.x},${l.c.y}`;
export const scaleFor = (look: Look) => clamp(look.height || 1, 0.8, 1.15);
