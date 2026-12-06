import type {Beat, Plan} from './types';
import {bandX} from './world';
import {clamp, lerp, smooth} from './util';

export type Cam = {cx: number; cy: number; z: number};

/** size of one figure (100 local units -> px) and the ground line, per frame shape */
export function stageMetrics(plan: Plan) {
  const vertical = plan.height > plan.width;
  const W = plan.width;
  const H = plan.height;
  const ground = H * (vertical ? 0.79 : 0.86);
  const unit = (vertical ? H * 0.34 : H * 0.56) / 100;
  return {W, H, vertical, ground, unit};
}

const ZOOM = {wide: 1, medium: 1.55, close: 2.45};

export function camera2d(plan: Plan, beat: Beat, t: number): Cam {
  const {W, H, vertical, ground, unit} = stageMetrics(plan);
  const p = smooth(t, beat.start, beat.end);
  const focus = beat.cast.find((a) => a.id === beat.focus) ?? beat.cast[0];
  let z = ZOOM[beat.shot] ?? 1;
  let cx = W / 2;
  let cy = H / 2;
  if (beat.shot !== 'wide' && focus) {
    const ax = bandX(focus.x, W, vertical);
    const lying = focus.pose === 'lie';
    cx = ax;
    const headY = lying ? ground - 14 * unit : ground - (focus.pose === 'sit' ? 72 : 86) * unit;
    cy = beat.shot === 'close' ? headY + 8 * unit : headY + 30 * unit;
  } else if (beat.cast.length) {
    // wide: centre the group a little
    const xs = beat.cast.map((a) => bandX(a.x, W, vertical));
    cx = lerp(W / 2, (Math.min(...xs) + Math.max(...xs)) / 2, 0.35);
  }
  switch (beat.move) {
    case 'push_in':
      z *= lerp(1, 1.14, p);
      break;
    case 'pull_out':
      z *= lerp(1.14, 1, p);
      break;
    case 'pan_left':
      cx += lerp(0.07, -0.07, p) * W;
      break;
    case 'pan_right':
      cx += lerp(-0.07, 0.07, p) * W;
      break;
    case 'drift':
      cx += Math.sin(t * 0.35) * 0.015 * W;
      cy += Math.cos(t * 0.27) * 0.008 * H;
      z *= 1.03;
      break;
    default:
      z *= lerp(1, 1.025, p); // never fully static: a slow breath of motion
  }
  // keep the view inside the painted set (set spans -0.35W..1.35W, 0..H)
  const halfW = W / 2 / z;
  const halfH = H / 2 / z;
  cx = clamp(cx, -0.3 * W + halfW, 1.3 * W - halfW);
  cy = clamp(cy, halfH, H - halfH);
  return {cx, cy, z};
}

export const camTransform = (plan: Plan, c: Cam) =>
  `translate(${plan.width / 2} ${plan.height / 2}) scale(${c.z}) translate(${-c.cx} ${-c.cy})`;
