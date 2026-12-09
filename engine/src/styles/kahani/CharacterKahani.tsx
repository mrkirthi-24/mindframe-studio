// Kahani character: the storybook look of Hindi story reels. A round head with dot eyes and a big talking mouth,
// a tall pill-shaped body in one bold colour (plain, checks or stripes), thin stick arms and legs, small shoes,
// a glossy black hair cap. Kings get a crown, ministers a turban, a coach a cap; children are shorter with a
// bigger head. Poses, gestures and lip sync come from the toon rig, so every pose in the shared vocabulary works.
// Drawn on every frame (smooth), not on twos.
import React from 'react';
import type {Actor, CastMember, Expression, Look, Pose, Word} from '../../core/types';
import {blink, clamp, hash, mix, shade} from '../../core/util';
import {mouthAt, wordBeat} from '../../core/lipsync';
import {blendPose, ik, settle, toonPose, type Body, type P} from '../toon2d/toonRig';

export const KINK = '#2a1d17';
const LW = 1.9;

export function kahaniBody(look: Look): Body {
  const kid = !!look.kid;
  const round = look.body === 'round';
  const slim = look.body === 'slim';
  const female = look.outfit === 'kurti' || look.outfit === 'saree' || ['long', 'bob', 'bun'].includes(look.hairStyle);
  const leg = kid ? 25 : 38;
  return {
    R: kid ? 15.5 : 14.5,
    leg,
    torso: kid ? 25 : 35,
    sw: (kid ? 10.5 : 13) * (slim ? 0.9 : round ? 1.18 : 1),
    hw: 6.5,
    upper: kid ? 11 : 15,
    fore: kid ? 10 : 14,
    thigh: leg / 2 - 1.3,
    shin: leg / 2 - 1.3,
    round,
    female,
    long: look.outfit === 'saree',
  };
}

/** head centre in figure units above the feet (negative), for the camera and head effects */
export function kahaniHeadY(look: Look, pose: Pose): number {
  const b = kahaniBody(look);
  const hip = pose === 'sit' ? -34 : -b.leg;
  return (hip - b.torso - b.R * 0.85) * clamp(look.height || 1, 0.85, 1.12);
}

/** the body: a capsule a little wider at the bottom, following the lean from neck to hip */
const pill = (nx: number, ty: number, hx: number, by: number, hw: number) => {
  const tw = hw * 0.86;
  return `M${nx - tw},${ty + tw * 0.7} C${nx - tw},${ty - tw * 0.25} ${nx + tw},${ty - tw * 0.25} ${nx + tw},${ty + tw * 0.7} L${hx + hw},${by - hw * 0.75} C${hx + hw},${by + hw * 0.32} ${hx - hw},${by + hw * 0.32} ${hx - hw},${by - hw * 0.75} Z`;
};

export const CharacterKahani: React.FC<{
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
  prev?: {actor: Actor; tEnd: number};
  lookAt?: number;
}> = ({actor, who, x, ground, u, t, tBeat, seed, lieY, words, prev, lookAt = 0}) => {
  const look = who.look;
  const B = kahaniBody(look);
  const R = B.R;
  const dir = actor.facing === 'left' ? -1 : actor.facing === 'right' ? 1 : 0;
  const faceDir = dir || lookAt;
  const isWork = actor.pose === 'work';
  let P = toonPose(actor.pose, B, tBeat, t, seed, faceDir, actor.talking);
  if (prev && prev.actor.pose !== actor.pose && tBeat < 0.36) {
    const pd = prev.actor.facing === 'left' ? -1 : prev.actor.facing === 'right' ? 1 : 0;
    P = blendPose(toonPose(prev.actor.pose, B, prev.tEnd, t, seed, pd || lookAt, prev.actor.talking), P, settle(clamp(tBeat / 0.36)));
  }
  const wph = (t * 1.5 + hash(seed)) % 1;
  const hit = isWork && wph > 0.62 && wph < 0.75;
  const ex: Expression = actor.expression;
  const talking = actor.talking && !!actor.speech?.length;
  const m = talking ? mouthAt(t, words, actor.speech) : {open: 0, shape: 'M' as const};
  const beatNod = talking ? wordBeat(t, words, actor.speech) : 0;
  const lp = (t + hash(seed + 4) * 3) % 2.7;
  const listenNod = !talking && lookAt ? (lp < 0.35 ? Math.sin((lp / 0.35) * Math.PI) : 0) : 0;
  const take = ex === 'surprised' && tBeat < 0.4 ? Math.sin((tBeat / 0.4) * Math.PI) : 0;
  const shut = blink(t, seed) > 0;

  const k = u * clamp(look.height || 1, 0.85, 1.12);
  const lie = P.rot !== 0;
  const sq = P.squash * (1 + take * 0.04);
  // a little bounce on every spoken word keeps a talking body alive
  const bounce = talking ? beatNod * 0.8 : 0;
  const tf = lie
    ? `translate(${x + 55 * k} ${lieY ?? ground - 5 * u}) scale(${k}) rotate(-90)`
    : `translate(${x} ${ground}) scale(${k}) scale(${(1 / Math.sqrt(sq)).toFixed(4)} ${sq.toFixed(4)})`;

  const hipX = Math.sin(t * 0.7 + seed) * 0.5;
  const hip: P = {x: hipX, y: P.hipY - bounce * 0.4};
  const neck: P = {x: hipX + P.lean, y: P.hipY - B.torso - bounce * 0.4};
  const head: P = {x: neck.x + Math.sin((P.tilt * Math.PI) / 180) * 3, y: neck.y - R * 0.85 + P.nod + beatNod * 1.1 + listenNod * 1.1};
  const f = faceDir < 0 ? -1 : 1;
  const fo = dir * R * 0.22 + (dir ? 0 : lookAt * R * 0.08);
  const skin = look.skin;
  const top = look.top;
  const cid = `kc${who.id}${seed}`;
  const kid = !!look.kid;

  // ---- limbs
  const shoulder = (s: number): P => ({x: neck.x + s * (B.sw - 3.5), y: neck.y + 7});
  const arms = [-1, 1].map((s, i) => {
    const h = P.hands[i];
    const a = shoulder(s);
    return {a, ...ik(a, {x: neck.x + h.x, y: h.y}, B.upper, B.fore, {x: s, y: 0.7})};
  });
  const legs = [-1, 1].map((s, i) => {
    const a = {x: hip.x + s * 5, y: hip.y + 2};
    if (P.sit) {
      const fx = dir || 1;
      const knee = {x: a.x + fx * 13 + s * 1.5, y: a.y + 1};
      return {a, b: knee, c: {x: knee.x + fx * 1.5, y: -1}};
    }
    return {a, ...ik(a, P.feet[i], B.thigh, B.shin, {x: s * 0.3, y: -1})};
  });
  const stick = (p: P[], col: string, w: number, key: string) => {
    const d = `M${p[0].x},${p[0].y} ` + p.slice(1).map((q) => `L${q.x},${q.y}`).join(' ');
    return (
      <g key={key}>
        <path d={d} stroke={KINK} strokeWidth={w + LW * 1.6} fill="none" strokeLinecap="round" strokeLinejoin="round" />
        <path d={d} stroke={col} strokeWidth={w} fill="none" strokeLinecap="round" strokeLinejoin="round" />
      </g>
    );
  };
  const longSleeve = look.outfit === 'shirt' || look.outfit === 'hoodie' || look.outfit === 'kurti';
  const arm = (l: {a: P; b: P; c: P}, i: number) => (
    <g key={`arm${i}`}>
      {stick([l.a, l.b, l.c], skin, 3.1, `as${i}`)}
      {longSleeve ? (
        <path d={`M${l.a.x},${l.a.y} L${l.b.x},${l.b.y} L${(l.b.x * 2 + l.c.x) / 3},${(l.b.y * 2 + l.c.y) / 3}`} stroke={top} strokeWidth={3.6} fill="none" strokeLinecap="round" strokeLinejoin="round" />
      ) : (
        <path d={`M${l.a.x},${l.a.y} L${(l.a.x + l.b.x) / 2},${(l.a.y + l.b.y) / 2}`} stroke={top} strokeWidth={4.6} fill="none" strokeLinecap="round" />
      )}
      <circle cx={l.c.x} cy={l.c.y} r={2.9} fill={skin} stroke={KINK} strokeWidth={LW * 0.8} />
    </g>
  );

  // ---- torso
  const ty = neck.y - 2;
  const by = hip.y + (B.long ? 30 : 7);
  const hw = B.sw;
  const torsoD = pill(neck.x, ty, hip.x, by, hw);
  const pattern = look.pattern ?? 'plain';
  const shoe = kid ? '#e63946' : B.female ? '#7a3e2a' : '#1d1d24';

  // ---- face
  const ey = head.y - R * 0.02;
  const eyes = [-1, 1].map((s) => ({x: head.x + fo + s * R * 0.33 * (dir ? 0.9 : 1), s}));
  const sac = Math.floor((t + hash(seed + 2) * 2) / 1.7);
  const gx = clamp(dir * 0.5 + lookAt * 0.4 + (hash(sac * 3.1 + seed) - 0.5) * 0.3, -1, 1);
  const gy = clamp(-P.gaze * 0.6 + (ex === 'sad' ? 0.4 : ex === 'hopeful' ? -0.4 : 0), -1, 1);
  const happyEyes = (ex === 'happy' && !talking) || ex === 'calm';
  const big = ex === 'surprised' ? 1.5 + take * 0.3 : ex === 'anxious' ? 1.2 : 1;
  const mx = head.x + fo * 1.2;
  const my = head.y + R * 0.47;
  const MW = R * 0.38;
  const open = talking ? Math.max(0.12, m.open) : 0;
  const mh = open * R * 0.5;
  const shapeW = m.shape === 'O' && talking ? 0.6 : m.shape === 'E' && talking ? 1.15 : 1;
  const hat = look.hat ?? 'none';

  const hairCap = () => {
    if (look.hairStyle === 'bald' || hat === 'crown' || hat === 'turban' || hat === 'gamchha') return null;
    const capTop = head.y - R * 1.04;
    const side = look.hairStyle === 'receding' ? 0.55 : 1;
    if (look.hairStyle === 'receding')
      return [-1, 1].map((s) => <path key={s} d={`M${head.x + s * R * 0.98},${head.y + R * 0.05} Q${head.x + s * R * 1.05},${head.y - R * 0.6} ${head.x + s * R * 0.55},${head.y - R * 0.8} L${head.x + s * R * 0.7},${head.y - R * 0.3} Z`} fill={look.hair} stroke={KINK} strokeWidth={LW * 0.8} />);
    const curly = look.hairStyle === 'curly';
    const spiky = look.hairStyle === 'spiky';
    let d = `M${head.x - R * 1.02},${head.y - R * 0.05 * side} Q${head.x - R * 1.08},${capTop} ${head.x + f * R * 0.1},${capTop} Q${head.x + R * 1.08},${capTop} ${head.x + R * 1.02},${head.y - R * 0.05} Q${head.x + R * 0.6},${head.y - R * 0.62} ${head.x + f * R * 0.25},${head.y - R * 0.5} Q${head.x - R * 0.5},${head.y - R * 0.66} ${head.x - R * 1.02},${head.y - R * 0.05 * side} Z`;
    if (curly) {
      const bumps = Array.from({length: 9}).map((_, i) => {
        const a = Math.PI * (1.05 + (i / 8) * 0.9);
        return `${head.x + Math.cos(a) * R * 1.08},${head.y - R * 0.15 + Math.sin(a) * R * 1.02}`;
      });
      d = `M${head.x - R * 1.04},${head.y} ` + bumps.map((b) => `A${R * 0.26},${R * 0.26} 0 0 1 ${b}`).join(' ') + ` A${R * 0.26},${R * 0.26} 0 0 1 ${head.x + R * 1.04},${head.y} Q${head.x},${head.y - R * 0.62} ${head.x - R * 1.04},${head.y} Z`;
    }
    return (
      <g>
        <path d={d} fill={look.hair} stroke={KINK} strokeWidth={LW * 0.9} strokeLinejoin="round" />
        {spiky &&
          [-0.5, 0, 0.5].map((q) => <path key={q} d={`M${head.x + (q - 0.2) * R},${capTop + R * 0.15} L${head.x + q * R},${capTop - R * 0.35} L${head.x + (q + 0.2) * R},${capTop + R * 0.15} Z`} fill={look.hair} stroke={KINK} strokeWidth={LW * 0.7} />)}
        {/* the glossy highlight stroke of the reference look */}
        <path d={`M${head.x - R * 0.5 * f},${capTop + R * 0.3} Q${head.x - R * 0.2 * f},${capTop + R * 0.16} ${head.x + R * 0.08 * f},${capTop + R * 0.2}`} stroke="#ffffff" strokeWidth={1.05} fill="none" strokeLinecap="round" opacity={0.55} />
      </g>
    );
  };
  const hairBack = () => {
    if (hat !== 'none' && hat !== 'cap') return null;
    if (look.hairStyle === 'long') return <path d={`M${head.x - R * 1.02},${head.y - R * 0.2} L${head.x - R * 1.15},${head.y + R * 1.25} L${head.x + R * 1.15},${head.y + R * 1.25} L${head.x + R * 1.02},${head.y - R * 0.2} Z`} fill={look.hair} stroke={KINK} strokeWidth={LW * 0.8} />;
    if (look.hairStyle === 'bob') return <path d={`M${head.x - R * 1.06},${head.y - R * 0.3} Q${head.x - R * 1.2},${head.y + R * 0.7} ${head.x - R * 0.7},${head.y + R * 0.75} L${head.x + R * 0.7},${head.y + R * 0.75} Q${head.x + R * 1.2},${head.y + R * 0.7} ${head.x + R * 1.06},${head.y - R * 0.3} Z`} fill={look.hair} stroke={KINK} strokeWidth={LW * 0.8} />;
    if (look.hairStyle === 'bun') return <circle cx={head.x - f * R * 0.55} cy={head.y - R * 1.05} r={R * 0.42} fill={look.hair} stroke={KINK} strokeWidth={LW * 0.8} />;
    return null;
  };
  const headwear = () => {
    if (hat === 'crown') {
      const y0 = head.y - R * 0.72;
      return (
        <g stroke={KINK} strokeWidth={LW * 0.8} strokeLinejoin="round">
          <path d={`M${head.x - R * 0.95},${y0} L${head.x - R * 1.0},${y0 - R * 0.95} L${head.x - R * 0.5},${y0 - R * 0.5} L${head.x},${y0 - R * 1.15} L${head.x + R * 0.5},${y0 - R * 0.5} L${head.x + R * 1.0},${y0 - R * 0.95} L${head.x + R * 0.95},${y0} Z`} fill="#f4c430" />
          <rect x={head.x - R * 0.98} y={y0 - R * 0.12} width={R * 1.96} height={R * 0.3} fill="#e0a800" />
          {[-0.5, 0, 0.5].map((q) => (
            <circle key={q} cx={head.x + q * R} cy={y0 + R * 0.03} r={R * 0.09} fill={q ? '#2a9d8f' : '#d62828'} strokeWidth={0.5} />
          ))}
        </g>
      );
    }
    if (hat === 'turban') {
      const y0 = head.y - R * 0.5;
      const col = look.accent;
      return (
        <g stroke={KINK} strokeWidth={LW * 0.8} strokeLinejoin="round">
          <path d={`M${head.x - R * 1.08},${y0 + R * 0.1} Q${head.x - R * 1.25},${y0 - R * 1.0} ${head.x},${y0 - R * 1.08} Q${head.x + R * 1.25},${y0 - R * 1.0} ${head.x + R * 1.08},${y0 + R * 0.1} Q${head.x},${y0 - R * 0.25} ${head.x - R * 1.08},${y0 + R * 0.1} Z`} fill={col} />
          <path d={`M${head.x - R * 0.9},${y0 - R * 0.3} Q${head.x},${y0 - R * 0.75} ${head.x + R * 0.95},${y0 - R * 0.55}`} fill="none" stroke={shade(col, -0.3)} strokeWidth={1.2} />
          <path d={`M${head.x - R * 0.95},${y0 - R * 0.6} Q${head.x},${y0 - R * 1.0} ${head.x + R * 0.8},${y0 - R * 0.85}`} fill="none" stroke={shade(col, -0.3)} strokeWidth={1.2} />
          <circle cx={head.x + f * R * 0.15} cy={y0 - R * 0.42} r={R * 0.13} fill="#e9c46a" strokeWidth={0.6} />
        </g>
      );
    }
    if (hat === 'gamchha') {
      const y0 = head.y - R * 0.62;
      return (
        <g stroke={KINK} strokeWidth={LW * 0.8}>
          <path d={`M${head.x - R * 1.04},${y0 + R * 0.25} Q${head.x - R * 1.1},${y0 - R * 0.7} ${head.x},${y0 - R * 0.72} Q${head.x + R * 1.1},${y0 - R * 0.7} ${head.x + R * 1.04},${y0 + R * 0.25} Q${head.x},${y0 - R * 0.05} ${head.x - R * 1.04},${y0 + R * 0.25} Z`} fill="#d62828" />
          {[-0.5, 0, 0.5].map((q) => (
            <line key={q} x1={head.x + q * R} y1={y0 - R * 0.6} x2={head.x + q * R} y2={y0 + R * 0.05} stroke="#fff" strokeWidth={0.9} />
          ))}
        </g>
      );
    }
    if (hat === 'cap') {
      const y0 = head.y - R * 0.55;
      return (
        <g stroke={KINK} strokeWidth={LW * 0.8} strokeLinejoin="round">
          <path d={`M${head.x - R * 1.02},${y0} Q${head.x - R},${y0 - R * 0.85} ${head.x},${y0 - R * 0.85} Q${head.x + R},${y0 - R * 0.85} ${head.x + R * 1.02},${y0} Z`} fill={look.accent} />
          <path d={`M${head.x + f * R * 0.2},${y0} L${head.x + f * R * 1.6},${y0 + R * 0.12} L${head.x + f * R * 1.5},${y0 + R * 0.3} L${head.x + f * R * 0.2},${y0 + R * 0.22} Z`} fill={shade(look.accent, -0.2)} />
        </g>
      );
    }
    return null;
  };

  return (
    <g transform={tf}>
      <defs>
        <clipPath id={`${cid}-t`}>
          <path d={torsoD} />
        </clipPath>
      </defs>
      {!lie && <ellipse cx={0} cy={0} rx={17} ry={2.8} fill="#000" opacity={0.2} />}
      {hairBack()}
      {/* legs + shoes (a saree hides them) */}
      {!B.long &&
        legs.map((l, i) => (
          <g key={`l${i}`}>
            {stick([l.a, l.b, l.c], look.bottom, 3.3, `ls${i}`)}
            <path
              d={`M${l.c.x - 3.4 + f * 1.4},${l.c.y + 0.4} Q${l.c.x - 3.6 + f * 1.4},${l.c.y - 3.6} ${l.c.x + f * 1.4},${l.c.y - 3.6} Q${l.c.x + 4.6 + f * 2.2},${l.c.y - 3.2} ${l.c.x + 4.6 + f * 2.2},${l.c.y + 0.4} Z`}
              fill={shoe}
              stroke={KINK}
              strokeWidth={LW * 0.8}
              strokeLinejoin="round"
            />
          </g>
        ))}
      {B.long &&
        legs.map((l, i) => <ellipse key={`f${i}`} cx={l.c.x + f * 1.5} cy={l.c.y - 1.4} rx={3.6} ry={1.8} fill={shoe} stroke={KINK} strokeWidth={LW * 0.7} />)}
      {/* back arm first when facing sideways */}
      {dir !== 0 && arm(arms[dir > 0 ? 0 : 1], dir > 0 ? 0 : 1)}
      {/* torso */}
      <path d={torsoD} fill={top} stroke={KINK} strokeWidth={LW} strokeLinejoin="round" />
      <g clipPath={`url(#${cid}-t)`}>
        <path d={`M${neck.x + hw * 0.55},${ty} Q${hip.x + hw * 1.05},${(ty + by) / 2} ${hip.x + hw * 0.5},${by}`} stroke={shade(top, -0.22)} strokeWidth={hw * 0.55} fill="none" opacity={0.45} />
        {pattern === 'checks' &&
          Array.from({length: 9}).map((_, i) => (
            <g key={i} opacity={0.55}>
              <line x1={neck.x - hw * 1.6 + i * 4.5} y1={ty - 4} x2={hip.x - hw * 1.6 + i * 4.5} y2={by + 4} stroke={shade(top, -0.35)} strokeWidth={1.1} />
              <line x1={neck.x - hw * 1.4} y1={ty + i * 5.5} x2={neck.x + hw * 1.4} y2={ty + i * 5.5} stroke={mix(top, '#ffffff', 0.45)} strokeWidth={1.1} />
            </g>
          ))}
        {pattern === 'stripes' &&
          Array.from({length: 8}).map((_, i) => <line key={i} x1={neck.x - hw * 1.6} y1={ty + 4 + i * 5.5} x2={neck.x + hw * 1.6} y2={ty + 4 + i * 5.5} stroke={look.accent} strokeWidth={2} opacity={0.8} />)}
        {look.outfit === 'shirt' && (
          <g>
            <line x1={neck.x} y1={ty + 3} x2={hip.x} y2={by} stroke={shade(top, -0.35)} strokeWidth={0.9} />
            {[0.25, 0.45, 0.65].map((q) => (
              <circle key={q} cx={neck.x + (hip.x - neck.x) * q + 1.2} cy={ty + (by - ty) * q} r={0.8} fill={KINK} />
            ))}
          </g>
        )}
        {look.outfit === 'kurti' && <path d={`M${neck.x - 3},${ty + 1} L${neck.x},${ty + 8} L${neck.x + 3},${ty + 1}`} stroke={look.accent} strokeWidth={1.6} fill="none" />}
        {B.long && <path d={`M${neck.x - hw},${ty + 4} L${hip.x + hw},${by - 14}`} stroke={look.accent} strokeWidth={6} opacity={0.95} />}
      </g>
      {/* neck + head */}
      <rect x={neck.x - 2.3} y={neck.y - 4.5} width={4.6} height={5} fill={skin} stroke={KINK} strokeWidth={LW * 0.7} />
      <g transform={`rotate(${P.tilt.toFixed(2)} ${neck.x} ${neck.y})`}>
        {[-1, 1]
          .filter((s) => dir === 0 || s === -dir)
          .map((s) => (
            <ellipse key={s} cx={head.x + s * R * 0.97 - fo * 0.4} cy={head.y + R * 0.08} rx={R * 0.18} ry={R * 0.24} fill={skin} stroke={KINK} strokeWidth={LW * 0.8} />
          ))}
        <circle cx={head.x} cy={head.y} r={R} fill={skin} stroke={KINK} strokeWidth={LW} transform={take ? `translate(0 ${head.y + R}) scale(1 ${1 + take * 0.07}) translate(0 ${-(head.y + R)})` : undefined} />
        <ellipse cx={head.x + R * 0.35 * -f} cy={head.y + R * 0.15} rx={R * 0.55} ry={R * 0.7} fill={shade(skin, -0.1)} opacity={0.35} />
        {look.beard && <path d={`M${head.x - R * 0.92},${head.y + R * 0.1} Q${head.x - R * 0.8},${head.y + R * 1.35} ${head.x},${head.y + R * 1.45} Q${head.x + R * 0.8},${head.y + R * 1.35} ${head.x + R * 0.92},${head.y + R * 0.1} Q${head.x},${head.y + R * 0.75} ${head.x - R * 0.92},${head.y + R * 0.1} Z`} fill={look.hair} stroke={KINK} strokeWidth={LW * 0.7} />}
        {hairCap()}
        {/* eyes */}
        {eyes.map((e) =>
          shut || happyEyes ? (
            <path key={e.s} d={happyEyes && !shut ? `M${e.x - R * 0.16},${ey + R * 0.04} Q${e.x},${ey - R * 0.2} ${e.x + R * 0.16},${ey + R * 0.04}` : `M${e.x - R * 0.15},${ey} Q${e.x},${ey + R * 0.1} ${e.x + R * 0.15},${ey}`} stroke={KINK} strokeWidth={1.7} fill="none" strokeLinecap="round" />
          ) : (
            <g key={e.s}>
              {ex === 'surprised' && <circle cx={e.x} cy={ey} r={R * 0.2 * big * 0.9} fill="#fff" stroke={KINK} strokeWidth={LW * 0.6} />}
              <ellipse cx={e.x + gx * R * 0.06} cy={ey + gy * R * 0.06} rx={R * 0.085 * big} ry={R * (ex === 'tired' ? 0.06 : 0.12) * big} fill={KINK} />
              <circle cx={e.x + gx * R * 0.06 + R * 0.03} cy={ey + gy * R * 0.06 - R * 0.05} r={R * 0.03} fill="#fff" />
            </g>
          ),
        )}
        {/* brows */}
        {eyes.map((e) => {
          const inner = -e.s;
          const lift = (ex === 'surprised' ? 3 : ex === 'sad' || ex === 'anxious' ? 1.2 : ex === 'hopeful' ? 1.4 : 0) + beatNod * 0.8 + take * 1.2;
          const slant = ex === 'angry' ? 2.2 : ex === 'sad' || ex === 'anxious' ? -1.8 : 0;
          const yb = ey - R * 0.38 - lift;
          return <path key={`b${e.s}`} d={`M${e.x - inner * R * 0.2},${yb - slant * 0.2} L${e.x + inner * R * 0.16},${yb + slant}`} stroke={KINK} strokeWidth={2.1} strokeLinecap="round" />;
        })}
        {/* nose */}
        <path d={dir === 0 ? `M${head.x + fo - R * 0.07},${head.y + R * 0.24} Q${head.x + fo},${head.y + R * 0.32} ${head.x + fo + R * 0.07},${head.y + R * 0.24}` : `M${head.x + fo * 1.3},${head.y + R * 0.06} Q${head.x + fo * 1.3 + dir * R * 0.2},${head.y + R * 0.24} ${head.x + fo * 1.3},${head.y + R * 0.3}`} stroke={KINK} strokeWidth={LW * 0.75} fill="none" strokeLinecap="round" />
        {/* mouth: a big open D when talking or smiling, a small line otherwise */}
        {mh > 0.6 ? (
          <g>
            <path d={`M${mx - MW * shapeW},${my - mh * 0.15} Q${mx},${my - mh * 0.3} ${mx + MW * shapeW},${my - mh * 0.15} Q${mx + MW * shapeW * 0.9},${my + mh} ${mx},${my + mh * 1.05} Q${mx - MW * shapeW * 0.9},${my + mh} ${mx - MW * shapeW},${my - mh * 0.15} Z`} fill="#7a1f2b" stroke={KINK} strokeWidth={LW * 0.9} strokeLinejoin="round" />
            {mh > 2.4 && <ellipse cx={mx} cy={my + mh * 0.68} rx={MW * shapeW * 0.5} ry={mh * 0.3} fill="#e86a7a" />}
            {mh > 2 && <path d={`M${mx - MW * shapeW * 0.8},${my - mh * 0.12} Q${mx},${my - mh * 0.22} ${mx + MW * shapeW * 0.8},${my - mh * 0.12} L${mx + MW * shapeW * 0.7},${my + mh * 0.12} Q${mx},${my + mh * 0.05} ${mx - MW * shapeW * 0.7},${my + mh * 0.12} Z`} fill="#fff" />}
          </g>
        ) : ex === 'surprised' ? (
          <ellipse cx={mx} cy={my + R * 0.06} rx={R * 0.13} ry={R * 0.17} fill="#7a1f2b" stroke={KINK} strokeWidth={LW * 0.8} />
        ) : (
          <path
            d={
              ex === 'sad' || ex === 'anxious' || ex === 'angry' || ex === 'tired'
                ? `M${mx - MW * 0.55},${my + R * 0.1} Q${mx},${my - R * 0.06} ${mx + MW * 0.55},${my + R * 0.1}`
                : ex === 'happy' || ex === 'hopeful'
                  ? `M${mx - MW * 0.85},${my - R * 0.06} Q${mx},${my + R * 0.3} ${mx + MW * 0.85},${my - R * 0.06}`
                  : `M${mx - MW * 0.6},${my} Q${mx},${my + R * 0.1} ${mx + MW * 0.6},${my}`
            }
            stroke={KINK}
            strokeWidth={2}
            fill="none"
            strokeLinecap="round"
          />
        )}
        {look.mustache && <path d={`M${mx - MW * 1.0},${my - R * 0.04} Q${mx - MW * 0.5},${my - R * 0.28} ${mx},${my - R * 0.14} Q${mx + MW * 0.5},${my - R * 0.28} ${mx + MW * 1.0},${my - R * 0.04} Q${mx + MW * 0.5},${my - R * 0.1} ${mx},${my - R * 0.06} Q${mx - MW * 0.5},${my - R * 0.1} ${mx - MW * 1.0},${my - R * 0.04} Z`} fill={look.hair} stroke={KINK} strokeWidth={LW * 0.6} />}
        {(ex === 'happy' || ex === 'hopeful' || kid) && eyes.map((e) => <ellipse key={`c${e.s}`} cx={e.x + e.s * R * 0.12} cy={ey + R * 0.3} rx={R * 0.14} ry={R * 0.07} fill="#ff7b8a" opacity={0.5} />)}
        {look.bindi && <circle cx={head.x + fo} cy={head.y - R * 0.42} r={R * 0.07} fill="#d62839" />}
        {look.glasses && eyes.map((e) => <circle key={`g${e.s}`} cx={e.x} cy={ey} r={R * 0.26} fill="rgba(255,255,255,0.15)" stroke={KINK} strokeWidth={LW * 0.8} />)}
        {headwear()}
        {ex === 'anxious' && <path d={`M${head.x + R * 0.95 * (dir || 1)},${head.y - R * 0.5 + ((t * 6) % 4)} q1.4,2.4 0,3.6 q-1.4,-1.2 0,-3.6 Z`} fill="#8fd3ff" stroke={KINK} strokeWidth={0.7} />}
        {take > 0 &&
          [-1, 1].map((s) => (
            <g key={`tk${s}`} stroke={KINK} strokeWidth={1.1} strokeLinecap="round">
              <line x1={head.x + s * R * 1.2} y1={head.y - R * 0.9} x2={head.x + s * R * (1.2 + 0.3 * take)} y2={head.y - R * (1.1 + 0.25 * take)} />
              <line x1={head.x + s * R * 1.3} y1={head.y - R * 0.45} x2={head.x + s * R * (1.35 + 0.35 * take)} y2={head.y - R * 0.5} />
            </g>
          ))}
      </g>
      {/* front arm(s) */}
      {dir === 0 ? arms.map(arm) : arm(arms[dir > 0 ? 1 : 0], dir > 0 ? 1 : 0)}
      {(() => {
        const hold = actor.hold ?? (isWork ? 'hammer' : undefined);
        if (!hold) return null;
        const fd = faceDir < 0 ? -1 : 1;
        const hnd = arms[fd < 0 ? 0 : 1].c;
        const lo = arms[fd < 0 ? 1 : 0].c;
        if (hold === 'hammer')
          return (
            <g stroke={KINK} strokeWidth={LW * 0.8}>
              {isWork && <rect x={lo.x - 1} y={lo.y - 2} width={2} height={9} fill="#adb5bd" transform={`rotate(${fd * 30} ${lo.x} ${lo.y})`} />}
              <g transform={`rotate(${fd * -20} ${hnd.x} ${hnd.y})`}>
                <rect x={hnd.x - 1.1} y={hnd.y - 2} width={2.2} height={13} fill="#8b5a36" />
                <rect x={hnd.x - 5} y={hnd.y - 5} width={10} height={4.5} rx={1} fill="#6c757d" />
              </g>
              {hit && [0, 1, 2].map((q) => <line key={q} x1={lo.x + fd * 5} y1={lo.y + 4} x2={lo.x + fd * (9 + q * 2)} y2={lo.y + 2 - q * 3} strokeWidth={1} />)}
            </g>
          );
        if (hold === 'bat')
          return (
            <g stroke={KINK} strokeWidth={LW * 0.8} transform={`rotate(${fd * (isWork ? -60 : 12)} ${hnd.x} ${hnd.y})`}>
              <rect x={hnd.x - 1.2} y={hnd.y - 4} width={2.4} height={9} fill="#2b2d42" />
              <rect x={hnd.x - 3} y={hnd.y + 4} width={6} height={24} rx={2} fill="#f0d7a1" />
            </g>
          );
        if (hold === 'newspaper')
          return (
            <g stroke={KINK} strokeWidth={LW * 0.7}>
              <rect x={hnd.x - 7} y={hnd.y - 3} width={14} height={9} fill="#f3efe4" transform={`rotate(${fd * -12} ${hnd.x} ${hnd.y})`} />
              <line x1={hnd.x - 4} y1={hnd.y} x2={hnd.x + 4} y2={hnd.y - 1} stroke="#8d99ae" strokeWidth={0.8} />
              <line x1={hnd.x - 4} y1={hnd.y + 2.5} x2={hnd.x + 3} y2={hnd.y + 1.5} stroke="#8d99ae" strokeWidth={0.8} />
            </g>
          );
        if (hold === 'coin')
          return (
            <g stroke={KINK} strokeWidth={LW * 0.7}>
              <circle cx={hnd.x} cy={hnd.y - 6} r={9} fill="#ffe680" opacity={0.3 + 0.15 * Math.sin(t * 5)} stroke="none" />
              <circle cx={hnd.x} cy={hnd.y - 6} r={4.6} fill="#f4c430" />
              <text x={hnd.x} y={hnd.y - 4.2} fontSize={5} textAnchor="middle" fill="#7a5400" stroke="none" fontWeight={900}>
                1
              </text>
            </g>
          );
        if (hold === 'egg')
          return <ellipse cx={hnd.x} cy={hnd.y - 4} rx={3.4} ry={4.4} fill="#fffaf0" stroke={KINK} strokeWidth={LW * 0.6} />;
        if (hold === 'javelin')
          // a long spear held high over the shoulder, tip forward
          return (
            <g stroke={KINK} strokeWidth={LW * 0.7}>
              <line x1={hnd.x - fd * 30} y1={hnd.y + 9} x2={hnd.x + fd * 34} y2={hnd.y - 13} stroke={KINK} strokeWidth={3.4} strokeLinecap="round" />
              <line x1={hnd.x - fd * 30} y1={hnd.y + 9} x2={hnd.x + fd * 34} y2={hnd.y - 13} stroke="#e9c46a" strokeWidth={1.8} strokeLinecap="round" />
              <path d={`M${hnd.x + fd * 34},${hnd.y - 13} l${fd * 7},${-2.4} l${-fd * 5},${4.6} Z`} fill="#adb5bd" />
            </g>
          );
        if (hold === 'pot') {
          // a clay matka balanced on the head (Sheikh Chilli style), with a little wobble
          const py = head.y - R * 1.42;
          return (
            <g stroke={KINK} strokeWidth={LW * 0.8} transform={`rotate(${Math.sin(t * 3) * 3} ${head.x} ${head.y - R})`}>
              <ellipse cx={head.x} cy={head.y - R * 0.98} rx={R * 0.5} ry={R * 0.12} fill="#f1e3c6" />
              <ellipse cx={head.x} cy={py} rx={R * 0.82} ry={R * 0.62} fill="#b5651d" />
              <path d={`M${head.x - R * 0.74},${py + R * 0.05} Q${head.x},${py + R * 0.22} ${head.x + R * 0.74},${py + R * 0.05}`} fill="none" stroke="#f4efe6" strokeWidth={LW * 0.9} />
              <rect x={head.x - R * 0.3} y={py - R * 0.86} width={R * 0.6} height={R * 0.32} fill="#a0521a" />
              <ellipse cx={head.x} cy={py - R * 0.86} rx={R * 0.4} ry={R * 0.1} fill="#7a3d12" />
              <ellipse cx={head.x - R * 0.35} cy={py - R * 0.2} rx={R * 0.12} ry={R * 0.2} fill="#ffffff" opacity={0.35} stroke="none" />
            </g>
          );
        }
        if (hold === 'book') return <rect x={hnd.x - 6} y={hnd.y - 4} width={12} height={9} rx={1} fill="#3f88c5" stroke={KINK} strokeWidth={LW * 0.7} />;
        // rope: from both hands down past the feet (pulling a bucket up a well)
        return <path d={`M${lo.x},${lo.y} L${hnd.x},${hnd.y} L${hnd.x + fd * 14},${hnd.y + 40}`} stroke="#c9a16a" strokeWidth={1.6} fill="none" />;
      })()}
      {actor.pose === 'phone' && (
        <g>
          <rect x={arms[1].c.x - 3} y={arms[1].c.y - 8} width={6} height={9.5} rx={1.3} fill="#2c2f3a" stroke={KINK} strokeWidth={LW * 0.7} />
          <rect x={arms[1].c.x - 2.1} y={arms[1].c.y - 7} width={4.2} height={6.2} fill="#9fd8ff" />
        </g>
      )}
    </g>
  );
};
