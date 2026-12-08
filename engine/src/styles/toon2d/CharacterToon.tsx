// Toon character: an original cast drawn in the look of 90s TV cartoons. Geometric heads, big white eyes with dot
// pupils and lids that act, thick black outlines, flat colour, rubber-hose limbs, chunky shoes.
// Animation: drawn "on twos" (15 drawings a second, like hand-drawn TV animation), pose-to-pose gestures with
// overshoot, syllable lip sync, a head nod on each spoken word, listeners who look at the speaker and nod.
import React from 'react';
import type {Actor, CastMember, Expression, Look, Word} from '../../core/types';
import {blink, clamp, hash, mix, shade} from '../../core/util';
import {mouthAt, wordBeat, type MouthShape} from '../../core/lipsync';
import {blendPose, bodyOf, ik, settle, toonPose, type Body, type P} from './toonRig';

export const INK = '#141414';
const LW = 2.3;
const ON_TWOS = 15;

type Ex = {lid: number; low: number; slant: number; pupil: number; bi: number; bo: number; size: number};
const EX: Record<Expression, Ex> = {
  neutral: {lid: 0.2, low: 0, slant: 0, pupil: 1, bi: 0, bo: 0, size: 1},
  happy: {lid: 0.12, low: 0.36, slant: 0, pupil: 1, bi: 1.3, bo: 1.1, size: 1},
  sad: {lid: 0.36, low: 0.04, slant: -2.4, pupil: 1, bi: 2.6, bo: -0.9, size: 1},
  anxious: {lid: 0.02, low: 0, slant: -1.3, pupil: 0.7, bi: 2.3, bo: -0.2, size: 1.08},
  calm: {lid: 0.5, low: 0.14, slant: 0, pupil: 1, bi: 0.5, bo: 0.5, size: 1},
  surprised: {lid: 0, low: 0, slant: 0, pupil: 0.6, bi: 3.2, bo: 3.2, size: 1.18},
  tired: {lid: 0.58, low: 0.06, slant: -0.8, pupil: 1, bi: -0.3, bo: -0.9, size: 1},
  angry: {lid: 0.34, low: 0.1, slant: 2.8, pupil: 0.85, bi: -2.4, bo: 1.1, size: 1},
  hopeful: {lid: 0.1, low: 0.16, slant: -0.6, pupil: 1.05, bi: 1.7, bo: 0.6, size: 1.04},
};

const HEAD_W: Record<string, number> = {round: 0.98, square: 1.0, oval: 0.9, wide: 1.1, tall: 0.86};

function rrect(x0: number, y0: number, x1: number, y1: number, rt: number, rb: number) {
  return `M${x0 + rt},${y0} H${x1 - rt} Q${x1},${y0} ${x1},${y0 + rt} V${y1 - rb} Q${x1},${y1} ${x1 - rb},${y1} H${x0 + rb} Q${x0},${y1} ${x0},${y1 - rb} V${y0 + rt} Q${x0},${y0} ${x0 + rt},${y0} Z`;
}

export function headPath(shape: string, x: number, y: number, R: number): string {
  switch (shape) {
    case 'square':
      return rrect(x - R, y - R * 0.98, x + R, y + R * 0.96, R * 0.42, R * 0.46);
    case 'wide':
      return rrect(x - R * 1.1, y - R * 0.9, x + R * 1.1, y + R * 0.94, R * 0.5, R * 0.55);
    case 'tall':
      return rrect(x - R * 0.86, y - R * 1.06, x + R * 0.86, y + R * 1.02, R * 0.46, R * 0.56);
    case 'oval':
      return `M${x},${y - R * 1.06} C${x + R * 0.62},${y - R * 1.06} ${x + R * 0.92},${y - R * 0.6} ${x + R * 0.9},${y + R * 0.05} C${x + R * 0.88},${y + R * 0.7} ${x + R * 0.5},${y + R * 1.04} ${x},${y + R * 1.04} C${x - R * 0.5},${y + R * 1.04} ${x - R * 0.88},${y + R * 0.7} ${x - R * 0.9},${y + R * 0.05} C${x - R * 0.92},${y - R * 0.6} ${x - R * 0.62},${y - R * 1.06} ${x},${y - R * 1.06} Z`;
    default:
      return `M${x - R * 0.98},${y} a${R * 0.98},${R * 0.98} 0 1 1 ${R * 1.96},0 a${R * 0.98},${R * 0.98} 0 1 1 ${-R * 1.96},0 Z`;
  }
}

/** polygon from points in head units (x scaled to the head's width, mirrored when facing left) */
function poly(pts: number[][], x: number, y: number, R: number, hw: number, f: number) {
  return pts.map(([a, b], i) => `${i ? 'L' : 'M'}${(x + a * R * hw * f).toFixed(2)},${(y + b * R).toFixed(2)}`).join(' ') + ' Z';
}

function scallop(cx: number, cy: number, rx: number, ry: number, a0: number, a1: number, n: number, bump: number) {
  let d = '';
  for (let i = 0; i <= n; i++) {
    const a = a0 + ((a1 - a0) * i) / n;
    const px = cx + Math.cos(a) * rx;
    const py = cy + Math.sin(a) * ry;
    if (!i) d += `M${px},${py}`;
    else {
      const am = a0 + ((a1 - a0) * (i - 0.5)) / n;
      d += ` Q${cx + Math.cos(am) * (rx + bump)},${cy + Math.sin(am) * (ry + bump)} ${px},${py}`;
    }
  }
  return d;
}

function hairBack(look: Look, x: number, y: number, R: number, hw: number, f: number): string | null {
  switch (look.hairStyle) {
    case 'long':
      return poly([[-1.14, -0.7], [-1.24, 0.5], [-1.32, 1.6], [1.32, 1.6], [1.24, 0.5], [1.14, -0.7], [0.62, -1.2], [-0.62, -1.2]], x, y, R, hw, f);
    case 'bob':
      return poly([[-1.18, -0.6], [-1.24, 0.66], [1.24, 0.66], [1.18, -0.6], [0.62, -1.2], [-0.62, -1.2]], x, y, R, hw, f);
    case 'bun': {
      const bx = x - 0.18 * R * f;
      const by = y - R * 1.18;
      return `M${bx - R * 0.44},${by} a${R * 0.44},${R * 0.4} 0 1 1 ${R * 0.88},0 a${R * 0.44},${R * 0.4} 0 1 1 ${-R * 0.88},0 Z`;
    }
    case 'curly':
      return scallop(x, y - R * 0.18, R * hw * 1.18, R * 1.12, Math.PI * 0.86, Math.PI * 2.14, 11, R * 0.2) + ' Z';
    default:
      return null;
  }
}

function hairFront(look: Look, x: number, y: number, R: number, hw: number, f: number): string | null {
  switch (look.hairStyle) {
    case 'short':
      return poly([[-1.04, -0.12], [-1.09, -0.76], [-0.8, -1.13], [-0.15, -1.31], [0.6, -1.28], [1.15, -1.0], [1.05, -0.18], [0.88, -0.18], [0.86, -0.7], [0.48, -0.56], [0.12, -0.72], [-0.32, -0.58], [-0.76, -0.68], [-0.84, -0.12]], x, y, R, hw, f);
    case 'spiky':
      return poly([[-1.04, -0.15], [-1.2, -0.9], [-0.72, -0.96], [-0.62, -1.5], [-0.15, -1.1], [0.25, -1.56], [0.5, -1.06], [1.12, -1.25], [0.98, -0.72], [1.05, -0.15], [0.86, -0.15], [0.8, -0.62], [0.3, -0.55], [-0.2, -0.66], [-0.7, -0.55], [-0.84, -0.15]], x, y, R, hw, f);
    case 'long':
      return poly([[-1.02, 0.8], [-1.07, -0.62], [-0.76, -1.1], [0, -1.22], [0.76, -1.1], [1.07, -0.62], [1.02, 0.8], [0.84, 0.8], [0.84, -0.48], [0.22, -0.64], [-0.3, -0.48], [-0.84, -0.52], [-0.86, 0.8]], x, y, R, hw, f);
    case 'bob':
      return poly([[-1.06, 0.6], [-1.1, -0.65], [-0.7, -1.12], [0.1, -1.25], [0.85, -1.08], [1.1, -0.6], [1.06, 0.6], [0.86, 0.6], [0.84, -0.26], [0.3, -0.46], [-0.5, -0.64], [-0.84, -0.6], [-0.87, 0.6]], x, y, R, hw, f);
    case 'bun':
      return poly([[-1.04, -0.04], [-1.08, -0.7], [-0.7, -1.12], [0, -1.2], [0.7, -1.12], [1.08, -0.7], [1.04, -0.04], [0.86, -0.1], [0.68, -0.66], [0.1, -0.78], [0, -1.0], [-0.12, -0.78], [-0.68, -0.66], [-0.86, -0.1]], x, y, R, hw, f);
    case 'curly':
      return scallop(x, y - R * 0.35, R * hw * 1.02, R * 0.88, Math.PI * 1.02, Math.PI * 1.98, 6, R * 0.16) + ` Q${x},${y - R * 0.5} ${x - R * hw * 1.02},${y - R * 0.35} Z`;
    case 'receding':
      return poly([[-1.06, -0.02], [-1.1, -0.6], [-0.86, -0.82], [-0.8, -0.1]], x, y, R, hw, 1) + ' ' + poly([[1.06, -0.02], [1.1, -0.6], [0.86, -0.82], [0.8, -0.1]], x, y, R, hw, 1);
    default:
      return null;
  }
}

function mouthShape(ex: Expression, mx: number, my: number, W: number, R: number, open: number, shape: MouthShape) {
  const upset = ex === 'sad' || ex === 'anxious' || ex === 'tired';
  if (open > 0.06 && shape !== 'M' && upset) {
    // upset and talking: a small arched mouth with low corners (a frown that opens), never a grin
    const w = W * (shape === 'O' ? 0.48 : shape === 'E' ? 0.8 : 0.68);
    const h = 1 + open * R * 0.24;
    const c = my + 1.6;
    return {d: `M${mx - w},${c} Q${mx},${c - 3.4 - h * 0.45} ${mx + w},${c} Q${mx},${c + h * 0.85} ${mx - w},${c} Z`, fill: true, h: 0};
  }
  if (open > 0.06 && shape !== 'M') {
    if (shape === 'O') {
      const rx = W * (0.42 + 0.1 * open);
      const ry = 1 + open * R * 0.3;
      return {d: `M${mx - rx},${my + ry * 0.4} a${rx},${ry} 0 1 0 ${rx * 2},0 a${rx},${ry} 0 1 0 ${-rx * 2},0 Z`, fill: true, h: ry * 2};
    }
    const w = W * (shape === 'E' ? 1.12 : 0.88 + 0.12 * open);
    const h = 1 + open * R * (shape === 'E' ? 0.22 : 0.42);
    const top = my - 0.6;
    const cy = my;
    return {d: `M${mx - w},${cy} Q${mx},${top} ${mx + w},${cy} Q${mx + w * 0.92},${cy + h} ${mx},${cy + h} Q${mx - w * 0.92},${cy + h} ${mx - w},${cy} Z`, fill: true, h};
  }
  switch (ex) {
    case 'happy':
      return {d: `M${mx - W * 1.05},${my - 1.4} Q${mx},${my - 0.8} ${mx + W * 1.05},${my - 1.4} Q${mx + W * 0.7},${my + W * 1.15} ${mx},${my + W * 1.15} Q${mx - W * 0.7},${my + W * 1.15} ${mx - W * 1.05},${my - 1.4} Z`, fill: true, h: W * 1.4};
    case 'hopeful':
    case 'calm':
      return {d: `M${mx - W * 0.75},${my - 0.6} Q${mx},${my + W * 0.6} ${mx + W * 0.75},${my - 0.6}`, fill: false, h: 0};
    case 'sad':
    case 'tired':
      return {d: `M${mx - W * 0.7},${my + 1.6} Q${mx},${my - 2.2} ${mx + W * 0.7},${my + 1.6}`, fill: false, h: 0};
    case 'anxious':
      return {d: `M${mx - W * 0.8},${my} l${W * 0.27},-1.3 l${W * 0.27},1.3 l${W * 0.27},-1.3 l${W * 0.27},1.3 l${W * 0.27},-1.3 l${W * 0.26},1.3`, fill: false, h: 0};
    case 'surprised':
      return {d: `M${mx - W * 0.34},${my + 1} a${W * 0.34},${W * 0.5} 0 1 0 ${W * 0.68},0 a${W * 0.34},${W * 0.5} 0 1 0 ${-W * 0.68},0 Z`, fill: true, h: W};
    case 'angry':
      return {d: `M${mx - W * 0.8},${my - 1.2} H${mx + W * 0.8} V${my + 2.4} H${mx - W * 0.8} Z`, fill: true, h: 3.6};
    default:
      return {d: `M${mx - W * 0.55},${my} Q${mx},${my + 0.7} ${mx + W * 0.55},${my}`, fill: false, h: 0};
  }
}

export const CharacterToon: React.FC<{
  actor: Actor;
  who: CastMember;
  x: number;
  ground: number;
  u: number;
  t: number;
  tBeat: number;
  seed: number;
  lieY?: number;
  words: Word[];
  prev?: {actor: Actor; tEnd: number}; // the same character in the previous beat of the same place
  lookAt?: number; // -1 / +1: side of the person speaking now (listeners turn to them)
}> = ({actor, who, x, ground, u, t, tBeat, seed, lieY, words, prev, lookAt = 0}) => {
  const look = who.look;
  const B: Body = bodyOf(look);
  const R = B.R;
  const tq = Math.floor(t * ON_TWOS) / ON_TWOS;
  const bq = Math.floor(tBeat * ON_TWOS) / ON_TWOS;
  const dir = actor.facing === 'left' ? -1 : actor.facing === 'right' ? 1 : 0;
  const faceDir = dir || lookAt;
  let P = toonPose(actor.pose, B, bq, tq, seed, faceDir, actor.talking);
  if (prev && prev.actor.pose !== actor.pose && bq < 0.36) {
    const pd = prev.actor.facing === 'left' ? -1 : prev.actor.facing === 'right' ? 1 : 0;
    P = blendPose(toonPose(prev.actor.pose, B, prev.tEnd, tq, seed, pd || lookAt, prev.actor.talking), P, settle(clamp(bq / 0.36)));
  }
  const ex = actor.expression;
  const E = EX[ex] ?? EX.neutral;
  const exChanged = !!prev && prev.actor.expression !== ex;
  const talking = actor.talking && !!actor.speech?.length;
  const m = talking ? mouthAt(tq, words, actor.speech) : {open: 0, shape: 'M' as MouthShape};
  const beatNod = talking ? wordBeat(tq, words, actor.speech) : 0;
  // listeners: a small nod every few seconds while someone else talks
  const lp = (tq + hash(seed + 4) * 3) % 2.7;
  const listenNod = !talking && lookAt ? (lp < 0.35 ? Math.sin((lp / 0.35) * Math.PI) : 0) : 0;
  // surprise take: the head stretches for a moment when the beat starts
  const take = ex === 'surprised' && bq < 0.4 ? Math.sin((bq / 0.4) * Math.PI) : 0;
  const shut = blink(tq, seed) > 0 || (exChanged && bq > 0.03 && bq < 0.16) || (ex === 'calm' && actor.pose === 'breathe');

  const k = u * Math.min(1.12, Math.max(0.85, look.height || 1));
  const lie = P.rot !== 0;
  const sq = P.squash * (1 + take * 0.04);
  const tf = lie
    ? `translate(${x + 50 * k} ${lieY ?? ground - 5 * u}) scale(${k}) rotate(-90)`
    : `translate(${x} ${ground}) scale(${k}) scale(${(1 / Math.sqrt(sq)).toFixed(4)} ${sq.toFixed(4)})`;

  const hipX = Math.sin(tq * 0.7 + seed) * 0.5;
  const hip: P = {x: hipX, y: P.hipY};
  const neck: P = {x: hipX + P.lean, y: P.hipY - B.torso - (P.sit ? 0 : 0)};
  const head: P = {x: neck.x + Math.sin((P.tilt * Math.PI) / 180) * 3, y: neck.y - R * 0.95 + P.nod + beatNod * 1.3 + listenNod * 1.2};
  const hw = HEAD_W[look.head ?? 'round'] ?? 1;
  const f = faceDir < 0 ? -1 : 1;
  const fo = dir * R * 0.2 + (dir ? 0 : lookAt * R * 0.08);
  const skin = look.skin;
  const top = look.top;
  const cid = `tc${who.id}${seed}`;

  // ---- limbs
  const sh = (s: number): P => ({x: neck.x + s * B.sw, y: neck.y + 3});
  const arms = [-1, 1].map((s, i) => {
    const h = P.hands[i];
    const a = sh(s);
    const target = {x: neck.x + h.x, y: h.y};
    return {a, ...ik(a, target, B.upper, B.fore, {x: s, y: 0.7})};
  });
  const legs = [-1, 1].map((s, i) => {
    const a = {x: hip.x + s * B.hw * 0.55, y: hip.y};
    if (P.sit) {
      const knee = {x: a.x + s * 2.2, y: a.y + 4};
      return {a, b: knee, c: {x: knee.x + s * 0.6, y: knee.y + B.shin}};
    }
    return {a, ...ik(a, P.feet[i], B.thigh, B.shin, {x: s * 0.4, y: -1})};
  });
  const sleeve = look.outfit === 'shirt' || look.outfit === 'hoodie' ? 'long' : look.outfit === 'kurti' ? 'mid' : look.outfit === 'saree' ? 'short-acc' : 'short';
  const sleeveCol = sleeve === 'short-acc' ? look.accent : top;
  const tube = (p: P[], col: string, w: number, key: string) => {
    const d = `M${p[0].x},${p[0].y} ` + p.slice(1).map((q) => `L${q.x},${q.y}`).join(' ');
    return (
      <g key={key}>
        <path d={d} stroke={INK} strokeWidth={w + LW * 2} fill="none" strokeLinecap="round" strokeLinejoin="round" />
        <path d={d} stroke={col} strokeWidth={w} fill="none" strokeLinecap="round" strokeLinejoin="round" />
      </g>
    );
  };
  const arm = (l: {a: P; b: P; c: P}, i: number) => {
    const mid = {x: (l.b.x + l.c.x) / 2, y: (l.b.y + l.c.y) / 2};
    const outline = `M${l.a.x},${l.a.y} L${l.b.x},${l.b.y} L${l.c.x},${l.c.y}`;
    return (
      <g key={`arm${i}`}>
        <path d={outline} stroke={INK} strokeWidth={5.4 + LW * 2} fill="none" strokeLinecap="round" strokeLinejoin="round" />
        <path d={outline} stroke={skin} strokeWidth={5.4} fill="none" strokeLinecap="round" strokeLinejoin="round" />
        <path
          d={sleeve === 'long' ? outline : sleeve === 'mid' ? `M${l.a.x},${l.a.y} L${l.b.x},${l.b.y} L${mid.x},${mid.y}` : `M${l.a.x},${l.a.y} L${(l.a.x + l.b.x * 2) / 3},${(l.a.y + l.b.y * 2) / 3}`}
          stroke={sleeveCol}
          strokeWidth={sleeve === 'long' || sleeve === 'mid' ? 5.4 : 7}
          fill="none"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <circle cx={l.c.x} cy={l.c.y} r={3.4} fill={skin} stroke={INK} strokeWidth={LW} />
        <circle cx={l.c.x + (i ? -1 : 1) * 2.4} cy={l.c.y - 1.6} r={1.3} fill={skin} stroke={INK} strokeWidth={LW * 0.6} />
      </g>
    );
  };

  // ---- torso by outfit
  const nx = neck.x;
  const ny = neck.y;
  const hy = hip.y;
  const sw = B.sw;
  const ww = B.hw;
  let torso: string;
  if (look.outfit === 'kurti') {
    torso = `M${nx - sw * 0.5},${ny + 0.5} L${nx - sw},${ny + 3.2} L${hip.x - ww * 1.45},${hy + 12} L${hip.x + ww * 1.45},${hy + 12} L${nx + sw},${ny + 3.2} L${nx + sw * 0.5},${ny + 0.5} Q${nx},${ny + 5} ${nx - sw * 0.5},${ny + 0.5} Z`;
  } else if (B.round) {
    torso = `M${nx - sw * 0.55},${ny + 0.5} L${nx - sw},${ny + 3} C${nx - sw - 5},${ny + 14} ${hip.x - ww - 4},${hy - 4} ${hip.x - ww},${hy + 2} L${hip.x + ww},${hy + 2} C${hip.x + ww + 4},${hy - 4} ${nx + sw + 5},${ny + 14} ${nx + sw},${ny + 3} L${nx + sw * 0.55},${ny + 0.5} Q${nx},${ny + 3.5} ${nx - sw * 0.55},${ny + 0.5} Z`;
  } else {
    torso = `M${nx - sw * 0.55},${ny + 0.5} L${nx - sw},${ny + 3} Q${nx - sw - 0.6},${ny + 9} ${hip.x - ww - 0.5},${hy + 2} L${hip.x + ww + 0.5},${hy + 2} Q${nx + sw + 0.6},${ny + 9} ${nx + sw},${ny + 3} L${nx + sw * 0.55},${ny + 0.5} Q${nx},${ny + 4} ${nx - sw * 0.55},${ny + 0.5} Z`;
  }
  const shoeCol = B.female ? '#6b3f2a' : '#22222b';

  // ---- face
  const ey = head.y - R * 0.04;
  const rx = R * 0.25 * E.size * (1 + take * 0.12);
  const ry = R * 0.31 * E.size * (1 + take * 0.18);
  const eyes = [-1, 1].map((s) => {
    const far = dir !== 0 && s === -dir;
    return {x: head.x + fo + s * R * 0.34 * (dir ? 0.92 : 1), rx: rx * (far ? 0.84 : 1), s};
  });
  const sac = Math.floor((tq + hash(seed + 2) * 2) / 1.7);
  const gx = clamp((dir * 0.55 + lookAt * 0.45 + (hash(sac * 3.1 + seed) - 0.5) * (ex === 'anxious' ? 0.9 : 0.3)), -1, 1);
  const gy = clamp(-P.gaze * 0.7 + (ex === 'sad' ? 0.45 : ex === 'hopeful' ? -0.35 : 0), -1, 1);
  const lid = shut ? 1 : E.lid;
  const mx = head.x + fo * 1.15;
  const my = head.y + R * 0.52;
  const MW = R * 0.36;
  const mouth = mouthShape(ex, mx, my, MW, R, m.open, m.shape);
  const brow = beatNod * 1.2 + (talking ? 0.4 : 0) + take * 1.5;
  const back = hairBack(look, head.x, head.y, R, hw, f);
  const front = hairFront(look, head.x, head.y, R, hw, f);
  const headD = headPath(look.head ?? 'round', head.x, head.y, R);
  const earX = (s: number) => head.x + s * R * hw * 0.98 - fo * 0.4;
  const showEar = (s: number) => dir === 0 || s === -dir;
  const sl = E.slant * R * 0.06;

  return (
    <g transform={tf}>
      <defs>
        <clipPath id={`${cid}-h`}>
          <path d={headD} />
        </clipPath>
        {eyes.map((e, i) => (
          <clipPath key={i} id={`${cid}-e${i}`}>
            <ellipse cx={e.x} cy={ey} rx={e.rx} ry={ry} />
          </clipPath>
        ))}
        <clipPath id={`${cid}-m`}>
          <path d={mouth.d} />
        </clipPath>
      </defs>
      {!lie && <ellipse cx={0} cy={0} rx={16} ry={2.6} fill="#000" opacity={0.18} />}
      {back && <path d={back} fill={look.hair} stroke={INK} strokeWidth={LW} strokeLinejoin="round" />}

      {/* legs, or a floor-length saree */}
      {B.long ? (
        <>
          {legs.map((l, i) => (
            <rect key={`f${i}`} x={l.c.x - 4 + f * 1.5} y={l.c.y - 3.6} width={8.5} height={4} rx={2} fill={shoeCol} stroke={INK} strokeWidth={LW * 0.8} />
          ))}
          <path
            d={`M${hip.x - ww * 1.05},${hy - 5} L${hip.x - ww * 1.4},${-2.5} Q${hip.x},${-0.5} ${hip.x + ww * 1.4},${-2.5} L${hip.x + ww * 1.05},${hy - 5} Z`}
            fill={top}
            stroke={INK}
            strokeWidth={LW}
            strokeLinejoin="round"
          />
          <path d={`M${hip.x - ww * 1.36},${-6} Q${hip.x},${-4} ${hip.x + ww * 1.36},${-6}`} stroke={look.accent} strokeWidth={2.4} fill="none" />
          <path d={`M${hip.x - ww * 0.2},${hy - 4} L${hip.x - ww * 0.35},${-3} M${hip.x + ww * 0.25},${hy - 4} L${hip.x + ww * 0.15},${-3}`} stroke={shade(top, -0.25)} strokeWidth={0.9} fill="none" />
        </>
      ) : (
        legs.map((l, i) => (
          <g key={`l${i}`}>
            {tube([l.a, l.b, l.c], look.bottom, 6.6, `lt${i}`)}
            <path
              d={`M${l.c.x - 4.2 + f * 1.6},${l.c.y + 0.4} Q${l.c.x - 4.4 + f * 1.6},${l.c.y - 4.4} ${l.c.x + f * 1.6},${l.c.y - 4.4} Q${l.c.x + 5.2 + f * 2.6},${l.c.y - 4} ${l.c.x + 5.2 + f * 2.6},${l.c.y + 0.4} Z`}
              fill={shoeCol}
              stroke={INK}
              strokeWidth={LW}
              strokeLinejoin="round"
            />
          </g>
        ))
      )}

      {/* hood sits behind the neck */}
      {look.outfit === 'hoodie' && <path d={`M${nx - sw * 0.85},${ny + 3} Q${nx - sw * 0.9},${ny - 5} ${nx},${ny - 5.5} Q${nx + sw * 0.9},${ny - 5} ${nx + sw * 0.85},${ny + 3} Z`} fill={shade(top, -0.16)} stroke={INK} strokeWidth={LW} />}
      <path d={torso} fill={B.long ? look.accent : top} stroke={INK} strokeWidth={LW} strokeLinejoin="round" />
      {/* outfit details */}
      {look.outfit === 'tee' && (
        <g>
          <path d={`M${nx - sw * 0.95},${ny + 10} L${nx + sw * 0.95},${ny + 10}`} stroke={look.accent} strokeWidth={3} />
          <path d={`M${nx - sw * 0.5},${ny + 1} Q${nx},${ny + 4.6} ${nx + sw * 0.5},${ny + 1}`} stroke={shade(top, -0.3)} strokeWidth={1.4} fill="none" />
        </g>
      )}
      {look.outfit === 'shirt' && (
        <g>
          <path d={`M${nx - 4.2},${ny + 0.5} L${nx},${ny + 4.5} L${nx - 1.2},${ny + 6.5} Z M${nx + 4.2},${ny + 0.5} L${nx},${ny + 4.5} L${nx + 1.2},${ny + 6.5} Z`} fill={shade(top, 0.45)} stroke={INK} strokeWidth={LW * 0.7} strokeLinejoin="round" />
          {[0, 1, 2, 3].map((b) => (
            <circle key={b} cx={nx + (hip.x - nx) * (b / 4)} cy={ny + 8 + b * ((hy - ny - 8) / 4)} r={0.8} fill={INK} />
          ))}
          <rect x={nx - sw * 0.72} y={ny + 8} width={5.5} height={5} fill={shade(top, -0.08)} stroke={INK} strokeWidth={LW * 0.6} />
          <rect x={nx - sw * 0.72 + 1.2} y={ny + 5.4} width={1.3} height={4.5} fill={look.accent} stroke={INK} strokeWidth={0.5} />
          <rect x={hip.x - ww - 0.5} y={hy - 0.6} width={(ww + 0.5) * 2} height={2.8} fill="#3a2a22" stroke={INK} strokeWidth={LW * 0.6} />
        </g>
      )}
      {look.outfit === 'hoodie' && (
        <g stroke={INK} strokeWidth={LW * 0.7}>
          <path d={`M${nx - 2},${ny + 3} L${nx - 2.4},${ny + 10} M${nx + 2},${ny + 3} L${nx + 2.4},${ny + 10}`} stroke="#f4f1ea" strokeWidth={1.2} />
          <path d={`M${hip.x - ww * 0.9},${hy - 1} L${hip.x - ww * 0.6},${hy - 8} L${hip.x + ww * 0.6},${hy - 8} L${hip.x + ww * 0.9},${hy - 1} Z`} fill={shade(top, -0.1)} />
        </g>
      )}
      {look.outfit === 'kurti' && (
        <g>
          <path d={`M${nx - sw * 0.5},${ny + 0.5} Q${nx},${ny + 6.5} ${nx + sw * 0.5},${ny + 0.5}`} stroke={look.accent} strokeWidth={2.2} fill="none" />
          <path d={`M${hip.x - ww * 1.4},${hy + 9.5} L${hip.x + ww * 1.4},${hy + 9.5}`} stroke={look.accent} strokeWidth={2.6} />
          {[0.25, 0.5, 0.75].map((q) => (
            <circle key={q} cx={nx + (q - 0.5) * sw * 0.9} cy={ny + 12 + (q === 0.5 ? 2 : 0)} r={0.9} fill={look.accent} />
          ))}
        </g>
      )}
      {B.long && (
        <g>
          <path d={`M${nx - sw},${ny + 2.5} L${nx - sw + 7},${ny + 1.5} L${hip.x + ww * 1.1},${hy - 3} L${hip.x + ww * 0.6},${hy + 3} Z`} fill={top} stroke={INK} strokeWidth={LW} strokeLinejoin="round" />
          <path d={`M${nx - sw + 7},${ny + 1.5} L${hip.x + ww * 1.1},${hy - 3}`} stroke={look.accent} strokeWidth={1.8} />
        </g>
      )}

      {/* neck + head */}
      <rect x={nx - 2.8} y={ny - 5} width={5.6} height={7} fill={skin} stroke={INK} strokeWidth={LW * 0.8} />
      <rect x={nx - 2.8} y={ny - 1.2} width={5.6} height={2.2} fill={shade(skin, -0.22)} />
      <g transform={`rotate(${P.tilt.toFixed(2)} ${neck.x} ${neck.y})`}>
        {[-1, 1].filter(showEar).map((s) => (
          <g key={`ear${s}`}>
            <ellipse cx={earX(s)} cy={head.y + R * 0.06} rx={R * 0.2} ry={R * 0.26} fill={skin} stroke={INK} strokeWidth={LW} />
            {look.earrings && <circle cx={earX(s)} cy={head.y + R * 0.38} r={R * 0.1} fill={look.accent} stroke={INK} strokeWidth={LW * 0.5} />}
          </g>
        ))}
        <path d={headD} fill={skin} stroke={INK} strokeWidth={LW} strokeLinejoin="round" transform={take ? `translate(0 ${head.y + R}) scale(1 ${1 + take * 0.08}) translate(0 ${-(head.y + R)})` : undefined} />
        {/* stubble / jaw shade, kept inside the head */}
        <g clipPath={`url(#${cid}-h)`}>
          {look.beard && <rect x={head.x - R * 1.3} y={head.y + R * 0.2} width={R * 2.6} height={R * 1.2} fill={mix(skin, look.hair, 0.42)} />}
          {ex === 'angry' && <rect x={head.x - R * 1.3} y={head.y - R * 1.2} width={R * 2.6} height={R * 2.4} fill="#e63946" opacity={0.16} />}
          {ex === 'sad' &&
            [-0.35, 0, 0.35].map((q) => <line key={q} x1={head.x + q * R} y1={head.y - R * 1.1} x2={head.x + q * R} y2={head.y - R * 0.62} stroke="#5b7bd5" strokeWidth={1.3} opacity={0.75} />)}
        </g>
        {/* eyes: white, pupil, lids that act */}
        {eyes.map((e, i) => {
          const inner = -e.s; // the nose side
          const base = ey - ry + 2 * ry * lid;
          const yIn = base + sl;
          const yOut = base - sl;
          const yL = inner < 0 ? yIn : yOut;
          const yR = inner < 0 ? yOut : yIn;
          const lowY = ey + ry - 2 * ry * E.low;
          return (
            <g key={`eye${i}`}>
              {!shut && <ellipse cx={e.x} cy={ey} rx={e.rx} ry={ry} fill="#fff" />}
              {!shut && <g clipPath={`url(#${cid}-e${i})`}>
                <circle cx={e.x + gx * e.rx * 0.45} cy={ey + gy * ry * 0.4 + (lid > 0.4 ? ry * 0.18 : 0)} r={R * 0.1 * E.pupil * (1 + take * 0.1)} fill={INK} />
                {lid > 0 && <path d={`M${e.x - e.rx * 1.4},${ey - ry * 1.4} H${e.x + e.rx * 1.4} V${yR} L${e.x - e.rx * 1.4},${yL} Z`} fill={skin} />}
                {lid > 0 && lid < 1 && <path d={`M${e.x - e.rx * 1.4},${yL} L${e.x + e.rx * 1.4},${yR}`} stroke={INK} strokeWidth={LW * 0.8} />}
                {E.low > 0 && !shut && <path d={`M${e.x - e.rx * 1.4},${ey + ry * 1.4} H${e.x + e.rx * 1.4} V${lowY} Q${e.x},${lowY - ry * 0.55} ${e.x - e.rx * 1.4},${lowY} Z`} fill={skin} stroke={INK} strokeWidth={LW * 0.7} />}
              </g>}
              {!shut && <ellipse cx={e.x} cy={ey} rx={e.rx} ry={ry} fill="none" stroke={INK} strokeWidth={LW} />}
              {shut && <path d={`M${e.x - e.rx},${ey + ry * 0.1} Q${e.x},${ey + ry * 0.55} ${e.x + e.rx},${ey + ry * 0.1}`} stroke={INK} strokeWidth={LW} fill="none" />}
              {ex === 'tired' && <path d={`M${e.x - e.rx * 0.8},${ey + ry * 1.25} Q${e.x},${ey + ry * 1.6} ${e.x + e.rx * 0.8},${ey + ry * 1.25}`} stroke={shade(skin, -0.35)} strokeWidth={1.2} fill="none" />}
            </g>
          );
        })}
        {front && <path d={front} fill={look.hair} stroke={INK} strokeWidth={LW} strokeLinejoin="round" />}
        {look.hairStyle === 'receding' && <ellipse cx={head.x - R * 0.3} cy={head.y - R * 0.72} rx={R * 0.22} ry={R * 0.1} fill="#fff" opacity={0.45} />}
        {/* brows: thick black wedges */}
        {eyes.map((e, i) => {
          const inner = -e.s;
          const yb = ey - ry - R * 0.13 - brow;
          const xi = e.x + inner * e.rx * 0.9;
          const xo = e.x - inner * e.rx * 1.15;
          const yi = yb - E.bi * 0.9;
          const yo = yb - E.bo * 0.9;
          return <path key={`b${i}`} d={`M${xo},${yo} L${xi},${yi} L${xi},${yi + 2.6} L${xo},${yo + 1.7} Z`} fill={INK} stroke={INK} strokeWidth={0.6} strokeLinejoin="round" />;
        })}
        {look.glasses && (
          <g>
            {eyes.map((e, i) => (
              <g key={`g${i}`}>
                <rect x={e.x - e.rx * 1.45} y={ey - ry * 1.22} width={e.rx * 2.9} height={ry * 2.44} rx={2.2} fill="rgba(255,255,255,0.14)" stroke={INK} strokeWidth={LW * 0.95} />
                <path d={`M${e.x + e.rx * 0.6},${ey - ry * 0.9} l${e.rx * 0.5},${ry * 0.5}`} stroke="#fff" strokeWidth={1} opacity={0.8} />
              </g>
            ))}
            <path d={`M${eyes[0].x + eyes[0].rx * 1.45},${ey - ry * 0.3} Q${(eyes[0].x + eyes[1].x) / 2},${ey - ry * 0.7} ${eyes[1].x - eyes[1].rx * 1.45},${ey - ry * 0.3}`} stroke={INK} strokeWidth={LW * 0.9} fill="none" />
          </g>
        )}
        {/* nose */}
        {dir === 0 ? (
          <path d={`M${head.x + fo * 1.5 - R * 0.1},${head.y + R * 0.3} Q${head.x + fo * 1.5},${head.y + R * 0.4} ${head.x + fo * 1.5 + R * 0.1},${head.y + R * 0.3}`} stroke={INK} strokeWidth={LW * 0.8} fill="none" strokeLinecap="round" />
        ) : (
          <path d={`M${head.x + fo * 1.5 - dir * R * 0.02},${head.y + R * 0.08} L${head.x + fo * 1.5 + dir * R * 0.2},${head.y + R * 0.3} L${head.x + fo * 1.5 - dir * R * 0.02},${head.y + R * 0.34}`} stroke={INK} strokeWidth={LW * 0.8} fill={skin} strokeLinejoin="round" />
        )}
        {look.bindi && <circle cx={head.x + fo} cy={head.y - R * 0.5} r={R * 0.075} fill="#d62839" stroke={INK} strokeWidth={0.4} />}
        {/* mouth: interior, teeth, tongue */}
        {mouth.fill ? (
          <g>
            <path d={mouth.d} fill="#4a1220" stroke={INK} strokeWidth={LW} strokeLinejoin="round" />
            <g clipPath={`url(#${cid}-m)`}>
              {(mouth.h > 3 || ex === 'angry') && m.shape !== 'O' && <rect x={mx - MW * 1.4} y={my - 4} width={MW * 2.8} height={ex === 'angry' ? 8 : m.shape === 'E' ? 6.4 : 5.4} fill="#fff" />}
              {mouth.h > 4.5 && ex !== 'angry' && <ellipse cx={mx} cy={my + mouth.h * 0.95} rx={MW * 0.6} ry={mouth.h * 0.4} fill="#e46a7d" />}
            </g>
            {ex === 'angry' && !talking && <line x1={mx - MW * 0.8} y1={my + 0.6} x2={mx + MW * 0.8} y2={my + 0.6} stroke={INK} strokeWidth={0.8} />}
          </g>
        ) : (
          <path d={mouth.d} stroke={INK} strokeWidth={LW * 0.95} fill="none" strokeLinecap="round" strokeLinejoin="round" />
        )}
        {look.mustache && (
          <path
            d={poly([[-0.48, 0.42], [-0.34, 0.27], [0, 0.32], [0.34, 0.27], [0.48, 0.42], [0.3, 0.45], [0, 0.41], [-0.3, 0.45]], mx, head.y, R, 1, 1)}
            fill={look.hair}
            stroke={INK}
            strokeWidth={LW * 0.7}
            strokeLinejoin="round"
          />
        )}
        {(ex === 'happy' || ex === 'hopeful') &&
          eyes.map((e, i) => <ellipse key={`c${i}`} cx={e.x - e.s * 0.6 + e.s * R * 0.08} cy={ey + ry * 1.5} rx={R * 0.16} ry={R * 0.08} fill="#ff7b8a" opacity={0.55} />)}
        {/* cartoon emotion marks */}
        {ex === 'anxious' && (
          <path
            d={`M${head.x + R * hw * 0.92 * (dir || 1)},${head.y - R * 0.55 + ((tq * 6) % 4)} q1.5,2.6 0,4 q-1.5,-1.4 0,-4 Z`}
            fill="#8fd3ff"
            stroke={INK}
            strokeWidth={0.8}
          />
        )}
        {ex === 'angry' && (
          <path
            d={(() => {
              const cx = head.x + R * 0.6 * (dir || 1);
              const cy = head.y - R * 0.72;
              return `M${cx - 2},${cy - 0.6} q1.4,-0.2 1.4,-2 M${cx + 0.6},${cy - 2} q0.2,1.4 2,1.4 M${cx + 2},${cy + 0.6} q-1.4,0.2 -1.4,2 M${cx - 0.6},${cy + 2} q-0.2,-1.4 -2,-1.4`;
            })()}
            stroke="#d62839"
            strokeWidth={1.3}
            fill="none"
            strokeLinecap="round"
          />
        )}
        {take > 0 &&
          [-1, 1].map((s) => (
            <g key={`tk${s}`} stroke={INK} strokeWidth={1.2} strokeLinecap="round">
              <line x1={head.x + s * R * 1.25} y1={head.y - R * 0.9} x2={head.x + s * R * (1.25 + 0.3 * take)} y2={head.y - R * (1.1 + 0.25 * take)} />
              <line x1={head.x + s * R * 1.35} y1={head.y - R * 0.5} x2={head.x + s * R * (1.4 + 0.35 * take)} y2={head.y - R * 0.55} />
            </g>
          ))}
      </g>
      {arms.map(arm)}
      {actor.pose === 'phone' && (
        <g>
          <rect x={arms[1].c.x - 3.4} y={arms[1].c.y - 9} width={6.8} height={10.5} rx={1.4} fill="#2c2f3a" stroke={INK} strokeWidth={LW * 0.7} />
          <rect x={arms[1].c.x - 2.4} y={arms[1].c.y - 8} width={4.8} height={7} fill="#9fd8ff" opacity={0.9} />
        </g>
      )}
    </g>
  );
};

