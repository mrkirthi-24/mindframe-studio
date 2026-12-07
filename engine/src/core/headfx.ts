// Where the above-head effects (thought cloud, storm cloud) go on screen. Shared by the 2D and 3D styles, so in every
// style a cloud stays inside the frame and off faces and the brand tag. All numbers are screen pixels.
import {clamp} from './util';

export type Box = {x0: number; y0: number; x1: number; y1: number};
export type Spot = {x: number; y: number; flip: boolean};

const overlap = (a: Box, b: Box) =>
  Math.max(0, Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0)) * Math.max(0, Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0));

/** each cloud's extent around its centre in s units: half width, above, below. The storm cloud counts only its body:
 * rain falling on the head is the point of it. */
const EXTENT = {thought: {half: 25, up: 23, down: 9}, storm: {half: 24, up: 21, down: 2}};

/** a head's screen box: half width, height above and below its centre */
export const faceBox = (x: number, y: number, half: number, up: number, down: number): Box => ({x0: x - half, y0: y - up, x1: x + half, y1: y + down});

/**
 * Spots for the clouds of a head at (sx, sy). s = px per cloud unit, face = that head's box, avoid = the other boxes
 * to keep off (brand tag, other people's heads). Each cloud tries above the head first, then beside it, and takes the
 * first spot that, kept inside the frame, covers nothing; if none is clear, the one that covers least.
 */
export function headFxSpots(o: {sx: number; sy: number; s: number; face: Box; avoid: Box[]; W: number; H: number}) {
  const {sx, sy, s, face, W, H} = o;
  const avoid = [face, ...o.avoid];
  const hw = Math.max(sx - face.x0, face.x1 - sx);
  const ht = sy - face.y0;
  const m = Math.min(W, H) * 0.03;
  const side = sy - ht * 0.6;
  const pick = (cands: Spot[], e: {half: number; up: number; down: number}): Spot => {
    let best: Spot = cands[0];
    let bestCost = Infinity;
    for (const c of cands) {
      const x = clamp(c.x, m + e.half * s, W - m - e.half * s);
      const y = clamp(c.y, m + e.up * s, H - m - e.down * s);
      const box = {x0: x - e.half * s, y0: y - e.up * s, x1: x + e.half * s, y1: y + e.down * s};
      const cost = avoid.reduce((sum, b) => sum + overlap(box, b), 0);
      if (cost < bestCost) {
        best = {x, y, flip: c.flip};
        bestCost = cost;
      }
      if (cost === 0) break;
    }
    return best;
  };
  const above = sy - ht - 18 * s;
  return {
    // flip = mirrored, so the trail of small puffs still points back at the head
    thought: pick(
      [
        {x: sx + 16 * s, y: above, flip: false},
        {x: sx - 16 * s, y: above, flip: true},
        {x: sx + hw + 27 * s, y: side, flip: false},
        {x: sx - hw - 27 * s, y: side, flip: true},
      ],
      EXTENT.thought,
    ),
    storm: pick(
      [
        {x: sx, y: sy - ht - 14 * s, flip: false},
        {x: sx + hw + 26 * s, y: side, flip: false},
        {x: sx - hw - 26 * s, y: side, flip: false},
      ],
      EXTENT.storm,
    ),
  };
}
