// The toon 3D camera, solved from the beat (shot, focus, move) as plain numbers, so the camera rig and anything that
// has to find a point on the frame (the head effects) use the very same view.
import * as THREE from 'three';
import type {Beat, Plan} from '../../core/types';
import {PLACES} from '../../core/world';
import {lerp, smooth} from '../../core/util';
import {actorX, placeX} from './Set3D';

export type Cam3 = {pos: [number, number, number]; look: [number, number, number]; fov: number};

export function camera3d(plan: Plan, beat: Beat, t: number): Cam3 {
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
  return {pos: [tx + side, ty + dist * 0.12, dist], look: [tx + side * 0.3, ty, 0], fov: vertical ? 42 : 36};
}

/** a three camera set up like the render's, with helpers to go between world points and screen pixels */
export function projector(plan: Plan, c: Cam3) {
  const W = plan.width;
  const H = plan.height;
  const cam = new THREE.PerspectiveCamera(c.fov, W / H, 0.1, 200);
  cam.position.set(...c.pos);
  cam.lookAt(...c.look);
  cam.updateProjectionMatrix();
  cam.updateMatrixWorld(true);
  const fwd = cam.getWorldDirection(new THREE.Vector3());
  const tan = Math.tan(THREE.MathUtils.degToRad(c.fov / 2));
  return {
    cam,
    /** screen pixels of a world point, and its depth along the view */
    toScreen(p: THREE.Vector3) {
      const n = p.clone().project(cam);
      return {x: ((n.x + 1) / 2) * W, y: ((1 - n.y) / 2) * H, depth: p.clone().sub(cam.position).dot(fwd)};
    },
    /** world units per screen pixel at a view depth */
    perPx: (depth: number) => (2 * depth * tan) / H,
    /** the world point under screen pixel (x, y) at a view depth */
    toWorld(x: number, y: number, depth: number) {
      const dir = new THREE.Vector3((x / W) * 2 - 1, 1 - (y / H) * 2, 0.5).unproject(cam).sub(cam.position).normalize();
      return cam.position.clone().add(dir.multiplyScalar(depth / dir.dot(fwd)));
    },
  };
}

export type Projector = ReturnType<typeof projector>;
