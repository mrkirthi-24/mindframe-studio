// Rig for the toon style (90s TV-cartoon look): big head, short body, rubber-hose limbs placed by 2-bone IK.
// Local units: feet at y = 0, y grows DOWN, the figure is ~97 tall (the camera and effects expect ~100).
// Poses are hand/foot TARGETS, so changing pose is a matter of moving targets: easy to blend with overshoot.
import type {Look, Pose} from '../../core/types';
import {breath, clamp, hash, lerp} from '../../core/util';

export type P = {x: number; y: number};

export type Body = {
  R: number; // head radius
  leg: number; // hip height when standing
  torso: number;
  sw: number; // shoulder half width
  hw: number; // hip half width
  upper: number;
  fore: number;
  thigh: number;
  shin: number;
  round: boolean;
  female: boolean;
  long: boolean; // a floor-length garment hides the legs (saree)
};

export function bodyOf(look: Look): Body {
  const round = look.body === 'round';
  const slim = look.body === 'slim';
  const female = look.outfit === 'kurti' || look.outfit === 'saree' || ['long', 'bob', 'bun'].includes(look.hairStyle);
  const leg = round ? 31 : 36;
  return {
    R: 15,
    leg,
    torso: round ? 30 : 27,
    sw: (female ? 8.6 : 10) * (slim ? 0.93 : round ? 1.12 : 1),
    hw: (female ? 8 : 7.4) * (slim ? 0.93 : round ? 1.25 : 1),
    upper: 13.5,
    fore: 12.5,
    thigh: leg / 2,
    shin: leg / 2 - 1.5,
    round,
    female,
    long: look.outfit === 'saree',
  };
}

/** head centre in figure units above the feet (negative), for the camera and the head effects */
export function toonHeadY(look: Look, pose: Pose): number {
  const b = bodyOf(look);
  const hip = pose === 'sit' ? -34 : -b.leg;
  const nod = pose === 'head_in_hands' ? 3 : pose === 'phone' ? 2.4 : pose === 'hug_self' ? 1.8 : 0;
  return (hip - b.torso - b.R * 0.95 + nod) * clamp(look.height || 1, 0.85, 1.12);
}

export type TPose = {
  hands: [P, P]; // [screen-left, screen-right], x relative to the neck, y absolute
  feet: [P, P];
  hipY: number;
  lean: number; // neck x offset from the hip (units)
  tilt: number; // head tilt (deg)
  nod: number; // head drop (units, + = down)
  rot: number; // -90 = lying
  sit: boolean;
  squash: number; // 1 = none
  gaze: number; // pupils: -1 down .. +1 up
};

const backOut = (k: number) => {
  const c = 1.9;
  return 1 + (c + 1) * Math.pow(k - 1, 3) + c * Math.pow(k - 1, 2);
};
export const ease = (k: number) => (k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2);

/** hand pairs for talking: [left, right] when the speaker's open side is screen-right */
function gesture(i: number, b: Body, ny: number, hy: number): [P, P] {
  const restL = {x: -(b.sw + 3), y: hy + 0.5};
  const restR = {x: b.sw + 3, y: hy + 0.5};
  switch (i % 6) {
    case 0: // open palm toward the listener
      return [restL, {x: b.sw + 9, y: ny + 14}];
    case 1: // both hands open
      return [{x: -(b.sw + 9), y: ny + 16}, {x: b.sw + 9, y: ny + 16}];
    case 2: // hand on the chest ("main")
      return [restL, {x: 2.5, y: ny + 9}];
    case 3: // a raised finger, making a point
      return [restL, {x: b.sw + 7, y: ny - 1}];
    case 4: // small shrug, palms up low
      return [{x: -(b.sw + 8), y: hy - 9}, {x: b.sw + 8, y: hy - 9}];
    default: // toward the listener, lower
      return [restL, {x: b.sw + 13, y: ny + 9}];
  }
}

const mirror = (h: [P, P], d: number): [P, P] => (d < 0 ? [{x: -h[1].x, y: h[1].y}, {x: -h[0].x, y: h[0].y}] : h);

/**
 * pose at time t (s into the beat) / tt (absolute s). dir = -1/0/+1: where the character faces (or looks),
 * talking adds hand gestures that change every ~1.2 s, held in between (pose-to-pose, like hand-drawn animation).
 */
export function toonPose(pose: Pose, b: Body, t: number, tt: number, seed: number, dir: number, talking: boolean): TPose {
  const br = breath(tt, seed);
  const d = dir || (hash(seed) > 0.5 ? 1 : -1);
  let hipY = -b.leg;
  const ny = () => hipY - b.torso;
  const sway = Math.sin(tt * 0.7 + seed) * 0.7;
  const rest = (): [P, P] => [
    {x: -(b.sw + 3), y: hipY + 0.5 + br * 0.6},
    {x: b.sw + 3, y: hipY + 0.5 + br * 0.6},
  ];
  const p: TPose = {hands: rest(), feet: [{x: -5, y: 0}, {x: 5, y: 0}], hipY, lean: sway * 0.4, tilt: sway * 0.8, nod: 0, rot: 0, sit: false, squash: 1, gaze: 0};
  const talkHands = (calmer: boolean): [P, P] => {
    const len = 1.15 + hash(seed + 3) * 0.3;
    const x = tt / len + hash(seed + 1) * 5;
    const seg = Math.floor(x);
    const pick = (s: number) => {
      const r = hash(s * 7.31 + seed * 0.37);
      return calmer && r < 0.4 ? -1 : Math.floor(r * 6);
    };
    const at = (s: number): [P, P] => (pick(s) < 0 ? rest() : mirror(gesture(pick(s), b, ny(), hipY), d));
    const a = at(seg - 1);
    const c = at(seg);
    const k = backOut(clamp(((x - seg) * len) / 0.24));
    return [
      {x: lerp(a[0].x, c[0].x, k), y: lerp(a[0].y, c[0].y, k)},
      {x: lerp(a[1].x, c[1].x, k), y: lerp(a[1].y, c[1].y, k)},
    ];
  };
  switch (pose) {
    case 'talk':
      p.hands = talking ? talkHands(false) : rest();
      p.lean = d * 1.2 + sway * 0.4;
      break;
    case 'stand':
      if (talking) p.hands = talkHands(true);
      break;
    case 'walk': {
      const w = tt * Math.PI * 2 * 1.5;
      const s = Math.sin(w);
      hipY = -b.leg - Math.abs(Math.cos(w)) * 1.4;
      p.hipY = hipY;
      p.feet = [
        {x: -4.5 + d * s * 4.5, y: -Math.max(0, s) * 4},
        {x: 4.5 - d * s * 4.5, y: -Math.max(0, -s) * 4},
      ];
      p.hands = [
        {x: -(b.sw + 3) - d * s * 4, y: hipY},
        {x: b.sw + 3 + d * s * 4, y: hipY},
      ];
      p.lean = d * 1.6;
      break;
    }
    case 'sit':
      hipY = -34;
      p.hipY = hipY;
      p.sit = true;
      p.hands = talking ? talkHands(true) : [{x: -(b.sw - 1.5), y: hipY - 1}, {x: b.sw - 1.5, y: hipY - 1}];
      p.feet = [{x: -6, y: hipY + 4 + b.shin}, {x: 6, y: hipY + 4 + b.shin}];
      break;
    case 'lie':
      p.rot = -90;
      p.tilt = 0;
      p.lean = 0;
      break;
    case 'hug_self': {
      const rock = Math.sin(tt * 1.4 + seed) * 1.1;
      p.hands = [{x: b.sw - 1, y: ny() + 8}, {x: -(b.sw - 1), y: ny() + 10}];
      p.lean = rock;
      p.tilt = -d * 4 + rock;
      p.nod = 1.8;
      p.squash = 0.97;
      p.gaze = -0.6;
      break;
    }
    case 'head_in_hands':
      p.hands = [{x: -b.R * 0.8, y: ny() - b.R * 0.62}, {x: b.R * 0.8, y: ny() - b.R * 0.62}];
      p.nod = 3;
      p.tilt = 0;
      p.lean = 0;
      p.squash = 0.97;
      p.gaze = -1;
      break;
    case 'breathe':
      p.hands = [
        {x: -(b.sw + 2.6 + br * 10), y: hipY - 3 - br * 16},
        {x: b.sw + 2.6 + br * 10, y: hipY - 3 - br * 16},
      ];
      p.nod = -1.6 * br;
      p.squash = 1 + 0.025 * br;
      p.gaze = 0.5 * br;
      break;
    case 'wave': {
      const w = Math.sin(tt * Math.PI * 2 * 1.8);
      p.hands = mirror([rest()[0], {x: b.sw + 11 + w * 3.5, y: ny() - 21 + Math.abs(w) * 1.5}], d);
      p.tilt = d * 4;
      break;
    }
    case 'point':
      p.hands = mirror([rest()[0], {x: b.sw + 24, y: ny() + 5}], d);
      p.lean = d * 1.5;
      break;
    case 'phone':
      p.hands = [{x: -3, y: ny() + 16}, {x: 3.5, y: ny() + 14}];
      p.nod = 2.4;
      p.tilt = 5 * d;
      p.gaze = -1;
      break;
    case 'cheer': {
      const c = Math.abs(Math.sin(tt * Math.PI * 2 * 1.3));
      hipY = -b.leg - c * 3;
      p.hipY = hipY;
      p.hands = [{x: -(b.sw + 9), y: ny() - 30 - c * 2}, {x: b.sw + 9, y: ny() - 30 - c * 2}];
      p.squash = 1 + (c - 0.5) * 0.05;
      p.gaze = 0.4;
      break;
    }
    case 'work': {
      // hammering: the near hand holds the chisel low, the far hand swings up and strikes down
      const w = (tt * 1.5 + hash(seed)) % 1;
      const up = w < 0.65 ? Math.sin((w / 0.65) * Math.PI * 0.5) : 1 - Math.pow((w - 0.65) / 0.35, 2);
      p.hands = mirror([{x: b.sw + 8, y: hipY - 4}, {x: b.sw + 12 - up * 4, y: hipY - 2 - up * (b.torso + 16)}], d);
      p.lean = d * (2.5 - up * 1.5);
      p.nod = 1.5;
      p.tilt = d * 3;
      p.gaze = -0.7;
      break;
    }
    case 'hug':
      p.hands = mirror([{x: b.sw + 4, y: ny() + 13}, {x: b.sw + 12, y: ny() + 9}], d);
      p.lean = d * 3;
      p.tilt = d * 6;
      p.nod = 1;
      break;
  }
  return p;
}

export function blendPose(a: TPose, b: TPose, k: number): TPose {
  if (a.rot !== b.rot) return b; // lying down never morphs
  const P2 = (x: P, y: P) => ({x: lerp(x.x, y.x, k), y: lerp(x.y, y.y, k)});
  return {
    hands: [P2(a.hands[0], b.hands[0]), P2(a.hands[1], b.hands[1])],
    feet: [P2(a.feet[0], b.feet[0]), P2(a.feet[1], b.feet[1])],
    hipY: lerp(a.hipY, b.hipY, k),
    lean: lerp(a.lean, b.lean, k),
    tilt: lerp(a.tilt, b.tilt, k),
    nod: lerp(a.nod, b.nod, k),
    rot: b.rot,
    sit: k > 0.5 ? b.sit : a.sit,
    squash: lerp(a.squash, b.squash, k),
    gaze: lerp(a.gaze, b.gaze, k),
  };
}

export const settle = backOut;

/** 2-bone IK: joint placed on the side the pole points to (elbows out and down, knees out).
 *  Limbs are rubber hoses: a far target stretches them up to 35 % before the hand stops short. */
export function ik(a: P, target: P, l1: number, l2: number, pole: P): {b: P; c: P} {
  let dx = target.x - a.x;
  let dy = target.y - a.y;
  let d = Math.hypot(dx, dy) || 0.001;
  const stretch = clamp(d / ((l1 + l2) * 0.97), 1, 1.35);
  l1 *= stretch;
  l2 *= stretch;
  const max = (l1 + l2) * 0.995;
  const min = Math.abs(l1 - l2) + 0.5;
  const s = d > max ? max / d : d < min ? min / d : 1;
  dx *= s;
  dy *= s;
  d *= s;
  const c = {x: a.x + dx, y: a.y + dy};
  const A = Math.acos(clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1));
  const base = Math.atan2(dy, dx);
  const j1 = {x: a.x + Math.cos(base + A) * l1, y: a.y + Math.sin(base + A) * l1};
  const j2 = {x: a.x + Math.cos(base - A) * l1, y: a.y + Math.sin(base - A) * l1};
  const score = (j: P) => (j.x - a.x) * pole.x + (j.y - a.y) * pole.y;
  return {b: score(j1) >= score(j2) ? j1 : j2, c};
}
