// Flat 2D character: round head, dot eyes, thick brows, bean body, rounded limbs, dark ink outline.
import React from 'react';
import type {Actor, CastMember, Expression} from '../../core/types';
import {limbPath, skeleton, scaleFor, type P} from '../../core/rig';
import {blink, mouthOpen, shade} from '../../core/util';

const INK = '#2b2350';
const LW = 2.2;

export function hairShape(style: string, h: P, r: number, back: boolean): string | null {
  const {x, y} = h;
  switch (style) {
    case 'long':
      return back
        ? `M${x - r * 1.1},${y - r * 0.2} Q${x - r * 1.3},${y + r * 2.2} ${x - r * 0.4},${y + r * 2.4} L${x + r * 0.4},${y + r * 2.4} Q${x + r * 1.3},${y + r * 2.2} ${x + r * 1.1},${y - r * 0.2} Z`
        : `M${x - r * 1.05},${y + r * 0.1} Q${x - r * 1.1},${y - r * 1.25} ${x},${y - r * 1.12} Q${x + r * 1.1},${y - r * 1.25} ${x + r * 1.05},${y + r * 0.1} Q${x + r * 0.5},${y - r * 0.55} ${x - r * 0.1},${y - r * 0.5} Q${x - r * 0.7},${y - r * 0.3} ${x - r * 1.05},${y + r * 0.1} Z`;
    case 'bob':
      return back
        ? `M${x - r * 1.15},${y - r * 0.1} Q${x - r * 1.25},${y + r * 1.0} ${x - r * 0.8},${y + r * 1.0} L${x + r * 0.8},${y + r * 1.0} Q${x + r * 1.25},${y + r * 1.0} ${x + r * 1.15},${y - r * 0.1} Z`
        : `M${x - r * 1.1},${y + r * 0.3} Q${x - r * 1.15},${y - r * 1.25} ${x},${y - r * 1.15} Q${x + r * 1.15},${y - r * 1.25} ${x + r * 1.1},${y + r * 0.3} L${x + r * 0.9},${y - r * 0.35} Q${x},${y - r * 0.6} ${x - r * 0.9},${y - r * 0.35} Z`;
    case 'bun':
      return back
        ? `M${x - r * 0.45},${y - r * 1.25} a${r * 0.45},${r * 0.45} 0 1 1 ${r * 0.9},0 a${r * 0.45},${r * 0.45} 0 1 1 ${-r * 0.9},0 Z`
        : `M${x - r * 1.03},${y - r * 0.05} Q${x - r * 1.0},${y - r * 1.15} ${x},${y - r * 1.06} Q${x + r},${y - r * 1.15} ${x + r * 1.03},${y - r * 0.05} Q${x + r * 0.4},${y - r * 0.55} ${x - r * 1.03},${y - r * 0.05} Z`;
    case 'curly': {
      // one fluffy mass: scalloped outline around the head (behind), a scalloped fringe (front)
      const n = back ? 14 : 7;
      const pts = Array.from({length: n + 1}).map((_, i) => {
        const a = back ? Math.PI * (0.85 + (i / n) * 1.3) : Math.PI * (1.08 + (i / n) * 0.84);
        const rr = back ? r * 1.32 : r * 1.02;
        return [x + Math.cos(a) * rr, y + Math.sin(a) * rr + (back ? r * 0.1 : 0)];
      });
      let d = `M${pts[0][0]},${pts[0][1]}`;
      for (let i = 1; i < pts.length; i++) d += ` Q${(pts[i - 1][0] + pts[i][0]) / 2 + (pts[i][1] - pts[i - 1][1]) * 0.45},${(pts[i - 1][1] + pts[i][1]) / 2 - (pts[i][0] - pts[i - 1][0]) * 0.45} ${pts[i][0]},${pts[i][1]}`;
      return back ? d + ' Z' : d + ` Q${x},${y - r * 0.35} ${pts[0][0]},${pts[0][1]} Z`;
    }
    case 'spiky':
      if (back) return null;
      return `M${x - r * 1.05},${y - r * 0.05} L${x - r * 1.2},${y - r * 0.9} L${x - r * 0.6},${y - r * 0.85} L${x - r * 0.55},${y - r * 1.45} L${x},${y - r * 1.0} L${x + r * 0.35},${y - r * 1.5} L${x + r * 0.55},${y - r * 0.95} L${x + r * 1.2},${y - r * 1.05} L${x + r * 1.05},${y - r * 0.05} Q${x},${y - r * 0.7} ${x - r * 1.05},${y - r * 0.05} Z`;
    case 'bald':
      return null;
    default: // short
      if (back) return null;
      return `M${x - r * 1.04},${y - r * 0.0} Q${x - r * 1.1},${y - r * 1.2} ${x + r * 0.1},${y - r * 1.12} Q${x + r * 1.15},${y - r * 1.05} ${x + r * 1.04},${y - r * 0.0} Q${x + r * 0.7},${y - r * 0.6} ${x - r * 0.2},${y - r * 0.55} Q${x - r * 0.8},${y - r * 0.45} ${x - r * 1.04},${y} Z`;
  }
}

/** mouth path by expression; open = 0..1 talking */
export function mouthPath(ex: Expression, x: number, y: number, w: number, open: number): {d: string; fill: boolean} {
  if (open > 0.05) {
    const h = 1 + open * 4.2;
    if (ex === 'sad' || ex === 'anxious' || ex === 'tired') {
      // talking while upset: narrow mouth, corners low, top lip arched, so it never reads as a grin
      const n = w * 0.72;
      return {d: `M${x - n},${y + 1.1} Q${x},${y - 1.6} ${x + n},${y + 1.1} Q${x},${y + 1.1 + h * 1.25} ${x - n},${y + 1.1} Z`, fill: true};
    }
    return {d: `M${x - w},${y} Q${x},${y - 0.6} ${x + w},${y} Q${x},${y + h * 2} ${x - w},${y} Z`, fill: true};
  }
  switch (ex) {
    case 'happy':
    case 'hopeful':
      return {d: `M${x - w},${y - 0.5} Q${x},${y + w * 1.1} ${x + w},${y - 0.5}`, fill: false};
    case 'calm':
      return {d: `M${x - w * 0.8},${y} Q${x},${y + w * 0.5} ${x + w * 0.8},${y}`, fill: false};
    case 'sad':
    case 'tired':
      return {d: `M${x - w * 0.8},${y + 1.2} Q${x},${y - w * 0.6} ${x + w * 0.8},${y + 1.2}`, fill: false};
    case 'anxious':
      return {d: `M${x - w},${y} q${w * 0.33},-1.2 ${w * 0.66},0 t${w * 0.66},0 t${w * 0.66},0`, fill: false};
    case 'surprised':
      return {d: `M${x - 1.8},${y + 0.5} a1.8,2.4 0 1 0 3.6,0 a1.8,2.4 0 1 0 -3.6,0`, fill: true};
    case 'angry':
      return {d: `M${x - w * 0.8},${y + 1} Q${x},${y - w * 0.4} ${x + w * 0.8},${y + 1}`, fill: false};
    default:
      return {d: `M${x - w * 0.7},${y} L${x + w * 0.7},${y}`, fill: false};
  }
}

export function browAngles(ex: Expression): [number, number] {
  // [inner raise, outer raise] in units: positive = up
  switch (ex) {
    case 'sad':
    case 'anxious':
      return [1.6, -0.6];
    case 'angry':
      return [-1.4, 0.8];
    case 'surprised':
      return [1.8, 1.8];
    case 'happy':
    case 'hopeful':
      return [0.8, 0.8];
    case 'tired':
      return [0.2, -0.4];
    default:
      return [0, 0];
  }
}

export const Character2D: React.FC<{
  actor: Actor;
  who: CastMember;
  x: number;
  ground: number;
  u: number;
  t: number; // absolute seconds
  tBeat: number; // seconds into the beat
  seed: number;
  lieY?: number; // y of the surface a lying actor rests on
}> = ({actor, who, x, ground, u, t, tBeat, seed, lieY}) => {
  const look = who.look;
  const R = 13;
  const sk = skeleton(look, actor.pose, tBeat, t, seed, R);
  const k = u * scaleFor(look);
  const face = actor.facing === 'left' ? -3 : actor.facing === 'right' ? 3 : 0;
  const open = actor.talking ? mouthOpen(t, actor.speech) : 0;
  const shut = blink(t, seed) || actor.expression === 'calm' && actor.pose === 'breathe';
  const ex = actor.expression;
  const h = sk.head;
  const lie = sk.rot !== 0;
  const tf = lie
    ? `translate(${x + 50 * k} ${lieY ?? ground - 5 * u}) scale(${k}) rotate(-90)`
    : `translate(${x} ${ground}) scale(${k}) translate(0 ${sk.lift})`;
  const skin = look.skin;
  const top = look.top;
  const bottom = look.bottom;
  const torso = `M${sk.neck.x - sk.shoulderW},${sk.neck.y + 2} Q${sk.neck.x - sk.shoulderW - 2},${sk.hip.y - 2} ${sk.hip.x - sk.hipW - 2},${sk.hip.y + 3} L${sk.hip.x + sk.hipW + 2},${sk.hip.y + 3} Q${sk.neck.x + sk.shoulderW + 2},${sk.hip.y - 2} ${sk.neck.x + sk.shoulderW},${sk.neck.y + 2} Q${sk.neck.x},${sk.neck.y - 3} ${sk.neck.x - sk.shoulderW},${sk.neck.y + 2} Z`;
  const [bi, bo] = browAngles(ex);
  const ey = h.y + 1.5;
  const ex1 = h.x + face - 4.6;
  const ex2 = h.x + face + 4.6;
  const eyeOpen = !shut && ex !== 'happy' && ex !== 'calm';
  const mouth = mouthPath(ex, h.x + face * 1.1, h.y + 6.5, 3.2, open);
  const back = hairShape(look.hairStyle, h, R, true);
  const front = hairShape(look.hairStyle, h, R, false);
  const limb = (d: string, col: string, w: number) => (
    <>
      <path d={d} stroke={INK} strokeWidth={w + LW * 2} fill="none" strokeLinecap="round" strokeLinejoin="round" />
      <path d={d} stroke={col} strokeWidth={w} fill="none" strokeLinecap="round" strokeLinejoin="round" />
    </>
  );
  return (
    <g transform={tf}>
      {/* soft ground shadow */}
      {!lie && <ellipse cx={0} cy={-sk.lift} rx={16} ry={2.6} fill="#000" opacity={0.15} />}
      {back && <path d={back} fill={look.hair} stroke={INK} strokeWidth={LW} />}
      {sk.legs.map((l, i) => (
        <g key={`l${i}`}>
          {limb(limbPath(l), bottom, 7.5)}
          <ellipse cx={l.c.x + (i ? 1.5 : -1.5)} cy={l.c.y} rx={5} ry={2.8} fill="#2f2f3a" stroke={INK} strokeWidth={LW} />
        </g>
      ))}
      <path d={torso} fill={top} stroke={INK} strokeWidth={LW} strokeLinejoin="round" />
      <path d={`M${sk.neck.x - 4},${sk.neck.y + 1} L${sk.neck.x},${sk.neck.y + 6} L${sk.neck.x + 4},${sk.neck.y + 1}`} fill={shade(top, -0.15)} stroke={INK} strokeWidth={LW * 0.7} />
      <rect x={sk.hip.x - sk.hipW - 2} y={sk.hip.y - 1} width={(sk.hipW + 2) * 2} height={4} fill={bottom} stroke={INK} strokeWidth={LW * 0.8} />
      {/* neck + head */}
      <rect x={sk.neck.x - 2.6} y={sk.neck.y - 3} width={5.2} height={5} fill={skin} stroke={INK} strokeWidth={LW * 0.8} />
      <g transform={`rotate(${sk.headTilt} ${h.x} ${h.y + R})`}>
        <circle cx={h.x} cy={h.y} r={R} fill={skin} stroke={INK} strokeWidth={LW} />
        <ellipse cx={h.x - R * 0.98} cy={h.y + 1.5} rx={2} ry={3} fill={skin} stroke={INK} strokeWidth={LW * 0.8} />
        <ellipse cx={h.x + R * 0.98} cy={h.y + 1.5} rx={2} ry={3} fill={skin} stroke={INK} strokeWidth={LW * 0.8} />
        {front && <path d={front} fill={look.hair} stroke={INK} strokeWidth={LW} strokeLinejoin="round" />}
        {/* cheeks */}
        {(ex === 'happy' || ex === 'hopeful' || ex === 'calm') && (
          <>
            <ellipse cx={ex1 - 1} cy={h.y + 5} rx={2.4} ry={1.4} fill="#ff8f8f" opacity={0.5} />
            <ellipse cx={ex2 + 1} cy={h.y + 5} rx={2.4} ry={1.4} fill="#ff8f8f" opacity={0.5} />
          </>
        )}
        {/* eyes */}
        {eyeOpen ? (
          <>
            <ellipse cx={ex1} cy={ey} rx={1.6} ry={ex === 'surprised' ? 2.6 : ex === 'tired' ? 1.0 : 2.1} fill={INK} />
            <ellipse cx={ex2} cy={ey} rx={1.6} ry={ex === 'surprised' ? 2.6 : ex === 'tired' ? 1.0 : 2.1} fill={INK} />
            <circle cx={ex1 + 0.6} cy={ey - 0.8} r={0.55} fill="#fff" />
            <circle cx={ex2 + 0.6} cy={ey - 0.8} r={0.55} fill="#fff" />
          </>
        ) : (
          <>
            <path d={ex === 'happy' || ex === 'hopeful' ? `M${ex1 - 2},${ey + 0.6} q2,-2.6 4,0` : `M${ex1 - 2},${ey} q2,1.6 4,0`} stroke={INK} strokeWidth={1.3} fill="none" strokeLinecap="round" />
            <path d={ex === 'happy' || ex === 'hopeful' ? `M${ex2 - 2},${ey + 0.6} q2,-2.6 4,0` : `M${ex2 - 2},${ey} q2,1.6 4,0`} stroke={INK} strokeWidth={1.3} fill="none" strokeLinecap="round" />
          </>
        )}
        {/* brows */}
        <path d={`M${ex1 - 2.6},${ey - 4.2 - bo} L${ex1 + 2.2},${ey - 4.2 - bi}`} stroke={INK} strokeWidth={1.6} strokeLinecap="round" />
        <path d={`M${ex2 - 2.2},${ey - 4.2 - bi} L${ex2 + 2.6},${ey - 4.2 - bo}`} stroke={INK} strokeWidth={1.6} strokeLinecap="round" />
        {look.glasses && (
          <g stroke={INK} strokeWidth={0.9} fill="rgba(255,255,255,0.25)">
            <circle cx={ex1} cy={ey} r={3.4} />
            <circle cx={ex2} cy={ey} r={3.4} />
            <line x1={ex1 + 3.4} y1={ey} x2={ex2 - 3.4} y2={ey} />
          </g>
        )}
        {look.beard && <path d={`M${h.x - 8},${h.y + 4} Q${h.x},${h.y + 15} ${h.x + 8},${h.y + 4} Q${h.x},${h.y + 9} ${h.x - 8},${h.y + 4} Z`} fill={look.hair} stroke={INK} strokeWidth={LW * 0.6} />}
        <path d={mouth.d} stroke={INK} strokeWidth={1.4} fill={mouth.fill ? '#7a2e3a' : 'none'} strokeLinecap="round" strokeLinejoin="round" />
        {ex === 'anxious' && <path d={`M${h.x + R * 0.8},${h.y - R * 0.6} q1.2,2 0,3.2 q-1.2,-1.2 0,-3.2`} fill="#8fd3ff" stroke={INK} strokeWidth={0.6} />}
      </g>
      {sk.arms.map((a, i) => (
        <g key={`a${i}`}>
          {limb(limbPath(a), top, 6.2)}
          <circle cx={a.c.x} cy={a.c.y} r={3.1} fill={skin} stroke={INK} strokeWidth={LW} />
        </g>
      ))}
      {actor.pose === 'phone' && (
        <rect x={sk.arms[1].c.x - 3} y={sk.arms[1].c.y - 7} width={6} height={10} rx={1.2} fill="#2c2f3a" stroke={INK} strokeWidth={LW * 0.6} />
      )}
    </g>
  );
};
