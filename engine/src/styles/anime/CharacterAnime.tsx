// Anime-style character: big glossy eyes, pointed chin, layered bangs with a shine band, cel shadows, blush hatching.
import React from 'react';
import type {Actor, CastMember} from '../../core/types';
import {limbPath, skeleton, scaleFor} from '../../core/rig';
import {blink, mouthOpen, shade} from '../../core/util';
import {browAngles, mouthPath} from '../flat2d/Character2D';

const LINE = '#3a2d55';
const LW = 1.25;

function bangs(x: number, y: number, R: number, style: string, seed: number): string {
  const pts: string[] = [];
  pts.push(`M${x - R * 1.12},${y + R * (style === 'short' || style === 'spiky' ? 0.05 : 0.55)}`);
  pts.push(`Q${x - R * 1.25},${y - R * 1.35} ${x},${y - R * 1.3}`);
  pts.push(`Q${x + R * 1.25},${y - R * 1.35} ${x + R * 1.12},${y + R * (style === 'short' || style === 'spiky' ? 0.05 : 0.55)}`);
  // locks across the forehead, right -> left
  const n = 6;
  for (let i = 0; i <= n; i++) {
    const fx = x + R * 1.0 - (i / n) * R * 2.0;
    const tip = y - R * 0.05 + Math.sin(seed + i * 1.7) * R * 0.14 + (i % 2 ? R * 0.1 : 0);
    const root = y - R * 0.6;
    pts.push(`L${fx + R * 0.12},${root} L${fx},${tip}`);
  }
  pts.push('Z');
  let d = pts.join(' ');
  if (style === 'spiky') {
    d += ` M${x - R * 0.9},${y - R * 0.9} L${x - R * 1.35},${y - R * 1.6} L${x - R * 0.4},${y - R * 1.2} L${x - R * 0.2},${y - R * 1.85} L${x + R * 0.25},${y - R * 1.25} L${x + R * 0.8},${y - R * 1.7} L${x + R * 0.85},${y - R * 1.0} Z`;
  }
  if (style === 'bun') d += ` M${x - R * 0.5},${y - R * 1.35} a${R * 0.5},${R * 0.5} 0 1 1 ${R},0 a${R * 0.5},${R * 0.5} 0 1 1 ${-R},0 Z`;
  return d;
}

function backHair(x: number, y: number, R: number, style: string): string | null {
  if (style === 'long')
    return `M${x - R * 1.15},${y - R * 0.4} Q${x - R * 1.5},${y + R * 2.6} ${x - R * 0.6},${y + R * 2.9} L${x - R * 0.2},${y + R * 2.5} L${x + R * 0.2},${y + R * 2.95} L${x + R * 0.6},${y + R * 2.5} Q${x + R * 1.5},${y + R * 2.6} ${x + R * 1.15},${y - R * 0.4} Z`;
  if (style === 'bob' || style === 'curly')
    return `M${x - R * 1.2},${y - R * 0.3} Q${x - R * 1.35},${y + R * 1.2} ${x - R * 0.8},${y + R * 1.25} L${x + R * 0.8},${y + R * 1.25} Q${x + R * 1.35},${y + R * 1.2} ${x + R * 1.2},${y - R * 0.3} Z`;
  return null;
}

export const CharacterAnime: React.FC<{
  actor: Actor;
  who: CastMember;
  x: number;
  ground: number;
  u: number;
  t: number;
  tBeat: number;
  seed: number;
  lieY?: number;
}> = ({actor, who, x, ground, u, t, tBeat, seed, lieY}) => {
  const look = who.look;
  const R = 15.5;
  const sk = skeleton(look, actor.pose, tBeat, t, seed, R);
  const k = u * scaleFor(look);
  const face = actor.facing === 'left' ? -3.2 : actor.facing === 'right' ? 3.2 : 0;
  const open = actor.talking ? mouthOpen(t, actor.speech) : 0;
  const ex = actor.expression;
  const shut = blink(t, seed) === 1 || (ex === 'calm' && actor.pose === 'breathe');
  const h = sk.head;
  const lie = sk.rot !== 0;
  const tf = lie
    ? `translate(${x + 50 * k} ${lieY ?? ground - 5 * u}) scale(${k}) rotate(-90)`
    : `translate(${x} ${ground}) scale(${k}) translate(0 ${sk.lift})`;
  const skin = look.skin;
  const skinShadow = shade(skin, -0.16);
  const top = look.top;
  const torso = `M${sk.neck.x - sk.shoulderW * 0.92},${sk.neck.y + 2} Q${sk.neck.x - sk.shoulderW},${sk.hip.y - 4} ${sk.hip.x - sk.hipW - 1.5},${sk.hip.y + 3} L${sk.hip.x + sk.hipW + 1.5},${sk.hip.y + 3} Q${sk.neck.x + sk.shoulderW},${sk.hip.y - 4} ${sk.neck.x + sk.shoulderW * 0.92},${sk.neck.y + 2} Q${sk.neck.x},${sk.neck.y - 2} ${sk.neck.x - sk.shoulderW * 0.92},${sk.neck.y + 2} Z`;
  const torsoShadow = `M${sk.neck.x + sk.shoulderW * 0.2},${sk.neck.y + 3} Q${sk.neck.x + sk.shoulderW * 0.95},${sk.hip.y - 4} ${sk.hip.x + sk.hipW + 1.5},${sk.hip.y + 3} L${sk.hip.x + sk.hipW * 0.2},${sk.hip.y + 3} Q${sk.neck.x + sk.shoulderW * 0.4},${sk.hip.y - 10} ${sk.neck.x + sk.shoulderW * 0.2},${sk.neck.y + 3} Z`;
  const headPath = `M${h.x - R},${h.y - 2} A${R},${R} 0 0 1 ${h.x + R},${h.y - 2} Q${h.x + R * 0.98},${h.y + R * 0.62} ${h.x + face * 0.3},${h.y + R * 1.08} Q${h.x - R * 0.98},${h.y + R * 0.62} ${h.x - R},${h.y - 2} Z`;
  const ey = h.y + 2.2;
  const e1 = h.x + face - 5.6;
  const e2 = h.x + face + 5.6;
  const eyeRY = ex === 'tired' ? 2.4 : ex === 'surprised' ? 5.4 : 4.7;
  const iris = look.accent;
  const [bi, bo] = browAngles(ex);
  const mouth = mouthPath(ex, h.x + face * 1.1, h.y + 9.5, 2.4, open);
  const happyEyes = ex === 'happy' || ex === 'hopeful' || (ex === 'calm' && !open);
  const bh = backHair(h.x, h.y, R, look.hairStyle);
  const gid = `iris-${who.id}`;
  const limb = (d: string, col: string, w: number) => (
    <>
      <path d={d} stroke={LINE} strokeWidth={w + LW * 2} fill="none" strokeLinecap="round" strokeLinejoin="round" />
      <path d={d} stroke={col} strokeWidth={w} fill="none" strokeLinecap="round" strokeLinejoin="round" />
    </>
  );
  const eye = (cx: number, flip: number) =>
    shut || happyEyes ? (
      <path
        d={happyEyes && !shut ? `M${cx - 3.6},${ey + 0.8} Q${cx},${ey - 3.4} ${cx + 3.6},${ey + 0.8}` : `M${cx - 3.6},${ey} Q${cx},${ey + 2.2} ${cx + 3.6},${ey}`}
        stroke={LINE}
        strokeWidth={1.6}
        fill="none"
        strokeLinecap="round"
      />
    ) : (
      <g>
        <ellipse cx={cx} cy={ey} rx={3.5} ry={eyeRY} fill="#fff" />
        <ellipse cx={cx + face * 0.15} cy={ey + 0.5} rx={2.6} ry={eyeRY * 0.82} fill={`url(#${gid})`} />
        <ellipse cx={cx + face * 0.15} cy={ey + 0.8} rx={1.3} ry={eyeRY * 0.42} fill="#1d1736" />
        <ellipse cx={cx + 1.1} cy={ey - eyeRY * 0.35} rx={1.1} ry={1.5} fill="#fff" />
        <circle cx={cx - 0.9} cy={ey + eyeRY * 0.4} r={0.6} fill="#fff" opacity={0.9} />
        {/* upper lash line */}
        <path d={`M${cx - 4.1 * flip},${ey - eyeRY * 0.55} Q${cx},${ey - eyeRY - 1.2} ${cx + 4.1 * flip},${ey - eyeRY * 0.7} L${cx + 4.6 * flip},${ey - eyeRY * 0.95}`} stroke="#1d1736" strokeWidth={1.7} fill="none" strokeLinecap="round" />
        {ex === 'sad' || ex === 'anxious' ? <path d={`M${cx - 2},${ey + eyeRY + 0.6} q0,2 0.8,3`} stroke="#8fd3ff" strokeWidth={1} fill="none" opacity={ex === 'sad' ? 0.9 : 0} /> : null}
      </g>
    );
  return (
    <g transform={tf}>
      <defs>
        <linearGradient id={gid} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={shade(iris, -0.45)} />
          <stop offset="1" stopColor={shade(iris, 0.25)} />
        </linearGradient>
      </defs>
      {!lie && <ellipse cx={0} cy={-sk.lift} rx={14} ry={2.2} fill="#1d1736" opacity={0.18} />}
      {bh && <path d={bh} fill={shade(look.hair, -0.12)} stroke={LINE} strokeWidth={LW} />}
      {sk.legs.map((l, i) => (
        <g key={`l${i}`}>
          {limb(limbPath(l), look.bottom, 6.2)}
          <ellipse cx={l.c.x + (i ? 1.2 : -1.2)} cy={l.c.y} rx={4.2} ry={2.3} fill="#f4f1ee" stroke={LINE} strokeWidth={LW} />
        </g>
      ))}
      <path d={torso} fill={top} stroke={LINE} strokeWidth={LW} />
      <path d={torsoShadow} fill={shade(top, -0.2)} opacity={0.8} />
      {/* sailor/hoodie collar accent */}
      <path d={`M${sk.neck.x - 5},${sk.neck.y + 1} L${sk.neck.x},${sk.neck.y + 8} L${sk.neck.x + 5},${sk.neck.y + 1}`} fill={look.accent} stroke={LINE} strokeWidth={LW * 0.8} />
      <rect x={sk.neck.x - 2.3} y={sk.neck.y - 4} width={4.6} height={6} fill={skinShadow} />
      <g transform={`rotate(${sk.headTilt} ${h.x} ${h.y + R})`}>
        <path d={headPath} fill={skin} stroke={LINE} strokeWidth={LW} />
        {/* hair shadow on the forehead */}
        <path d={`M${h.x - R * 0.95},${h.y - R * 0.2} Q${h.x},${h.y + R * 0.25} ${h.x + R * 0.95},${h.y - R * 0.2} L${h.x + R * 0.95},${h.y - R * 0.5} L${h.x - R * 0.95},${h.y - R * 0.5} Z`} fill={skinShadow} opacity={0.7} />
        {eye(e1, -1)}
        {eye(e2, 1)}
        {/* thin brows */}
        <path d={`M${e1 - 3.4},${ey - 7.2 - bo} Q${e1},${ey - 8.4 - (bi + bo) / 2} ${e1 + 3},${ey - 7.2 - bi}`} stroke={shade(look.hair, -0.3)} strokeWidth={1.1} fill="none" strokeLinecap="round" />
        <path d={`M${e2 - 3},${ey - 7.2 - bi} Q${e2},${ey - 8.4 - (bi + bo) / 2} ${e2 + 3.4},${ey - 7.2 - bo}`} stroke={shade(look.hair, -0.3)} strokeWidth={1.1} fill="none" strokeLinecap="round" />
        {/* blush hatching */}
        {ex !== 'angry' && ex !== 'tired' && (
          <g stroke="#ff7a9a" strokeWidth={0.8} opacity={ex === 'happy' || ex === 'hopeful' || ex === 'surprised' ? 0.9 : 0.45}>
            {[0, 1, 2].map((i) => (
              <line key={`b1${i}`} x1={e1 - 3 + i * 1.6} y1={ey + 6.4} x2={e1 - 4 + i * 1.6} y2={ey + 8.2} />
            ))}
            {[0, 1, 2].map((i) => (
              <line key={`b2${i}`} x1={e2 - 1 + i * 1.6} y1={ey + 6.4} x2={e2 - 2 + i * 1.6} y2={ey + 8.2} />
            ))}
          </g>
        )}
        <path d={mouth.d} stroke={LINE} strokeWidth={1.1} fill={mouth.fill ? '#b0405a' : 'none'} strokeLinecap="round" />
        {ex === 'anxious' && <path d={`M${h.x + R * 0.85},${h.y - R * 0.45} q1.6,2.6 0,4 q-1.6,-1.4 0,-4`} fill="#bfe6ff" stroke={LINE} strokeWidth={0.6} />}
        {ex === 'angry' && <path d={`M${h.x - R * 0.9},${h.y - R * 1.0} l2.5,0 m-1.25,-1.25 l0,2.5`} stroke="#e23b5a" strokeWidth={1.4} transform={`rotate(45 ${h.x - R * 0.8} ${h.y - R})`} />}
        {look.glasses && (
          <g stroke={LINE} strokeWidth={0.8} fill="rgba(200,230,255,0.25)">
            <rect x={e1 - 4.6} y={ey - 4} width={9.2} height={7.5} rx={2} />
            <rect x={e2 - 4.6} y={ey - 4} width={9.2} height={7.5} rx={2} />
            <line x1={e1 + 4.6} y1={ey - 1} x2={e2 - 4.6} y2={ey - 1} />
          </g>
        )}
        {look.hairStyle !== 'bald' && (
          <>
            <path d={bangs(h.x + face * 0.4, h.y, R, look.hairStyle, seed)} fill={look.hair} stroke={LINE} strokeWidth={LW} strokeLinejoin="round" />
            {/* shine band */}
            <path d={`M${h.x - R * 0.7},${h.y - R * 0.95} Q${h.x},${h.y - R * 1.2} ${h.x + R * 0.7},${h.y - R * 0.95}`} stroke={shade(look.hair, 0.45)} strokeWidth={2.2} fill="none" strokeDasharray="5 3" strokeLinecap="round" />
          </>
        )}
      </g>
      {sk.arms.map((a, i) => (
        <g key={`a${i}`}>
          {limb(limbPath(a), top, 5.2)}
          <circle cx={a.c.x} cy={a.c.y} r={2.5} fill={skin} stroke={LINE} strokeWidth={LW} />
        </g>
      ))}
      {actor.pose === 'phone' && <rect x={sk.arms[1].c.x - 2.8} y={sk.arms[1].c.y - 7} width={5.6} height={9.5} rx={1.2} fill="#ff9ec4" stroke={LINE} strokeWidth={LW * 0.6} />}
    </g>
  );
};
