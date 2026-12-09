// Set pieces for the story places (village, mountain, palace, cricket ground, launch pad, lake). Every 2D art
// draws them (Set2D calls drawStoryThing for these things); the kahani art adds soft side faces and contact
// shadows so the sets read with depth, like a lit 3D street drawn in 2D.
import React from 'react';
import {hash, mix, shade} from '../../core/util';
import type {Item} from '../../core/world';
import type {Ctx} from '../flat2d/Set2D';

const shadow = (c: Ctx, x: number, w: number) => (
  <ellipse cx={x} cy={c.ground + c.u * 2} rx={w} ry={c.u * 5} fill="#000" opacity={c.art === 'kahani' ? 0.16 : 0.1} />
);

function hut(c: Ctx, x: number, u: number, i: number) {
  const g = c.ground;
  const wall = ['#e3b07a', '#d99a62', '#e8c48f', '#cf8f5a'][i % 4];
  const roof = ['#a0482f', '#8f5a3a', '#b0523a'][i % 3];
  const side = shade(wall, -0.18);
  return (
    <g stroke={c.ink} strokeWidth={c.sw} strokeLinejoin="round">
      {shadow(c, x, u * 60)}
      <path d={`M${x + 28 * u},${g - 55 * u} L${x + 50 * u},${g - 63 * u} L${x + 50 * u},${g - 8 * u} L${x + 28 * u},${g} Z`} fill={side} />
      <rect x={x - 48 * u} y={g - 55 * u} width={76 * u} height={55 * u} fill={wall} />
      <path d={`M${x - 52 * u},${g - 53 * u} L${x - 10 * u},${g - 92 * u} L${x + 32 * u},${g - 53 * u} Z`} fill={shade(wall, 0.08)} />
      <path d={`M${x - 10 * u},${g - 92 * u} L${x + 32 * u},${g - 53 * u} L${x + 54 * u},${g - 61 * u} L${x + 12 * u},${g - 100 * u} Z`} fill={roof} />
      {[0.25, 0.5, 0.75].map((q) => (
        <line key={q} x1={x - 10 * u + 42 * u * q} y1={g - 92 * u + 39 * u * q} x2={x + 12 * u + 42 * u * q} y2={g - 100 * u + 39 * u * q} stroke={shade(roof, -0.3)} strokeWidth={c.sw * 0.7} />
      ))}
      <rect x={x - 24 * u} y={g - 36 * u} width={17 * u} height={36 * u} fill="#5a3a26" />
      <rect x={x - 21 * u} y={g - 33 * u} width={11 * u} height={30 * u} fill="#3b2418" stroke="none" />
      <rect x={x + 4 * u} y={g - 40 * u} width={15 * u} height={14 * u} fill="#3b2418" />
      {[0, 1, 2].map((k) => (
        <line key={k} x1={x + (7.5 + k * 4) * u} y1={g - 40 * u} x2={x + (7.5 + k * 4) * u} y2={g - 26 * u} stroke="#c9a16a" strokeWidth={c.sw * 0.8} />
      ))}
      {/* a painted border and a little rangoli by the door */}
      <line x1={x - 48 * u} y1={g - 8 * u} x2={x + 28 * u} y2={g - 8 * u} stroke="#f4efe6" strokeWidth={u * 2.2} />
      <g stroke="none" opacity={0.85}>
        <ellipse cx={x - 15 * u} cy={g + 3 * u} rx={u * 10} ry={u * 2.4} fill="#e5383b" />
        <ellipse cx={x - 15 * u} cy={g + 3 * u} rx={u * 6} ry={u * 1.5} fill="#f4c430" />
        <ellipse cx={x - 15 * u} cy={g + 3 * u} rx={u * 2.4} ry={u * 0.7} fill="#ffffff" />
      </g>
    </g>
  );
}

function well(c: Ctx, x: number, u: number) {
  const g = c.ground;
  const top = g - 26 * u;
  return (
    <g stroke={c.ink} strokeWidth={c.sw} strokeLinejoin="round">
      {shadow(c, x, u * 32)}
      <path d={`M${x - 28 * u},${top} L${x - 28 * u},${g - 3 * u} Q${x},${g + 7 * u} ${x + 28 * u},${g - 3 * u} L${x + 28 * u},${top} Z`} fill="#b9a58c" />
      {[0, 1, 2].map((r) => (
        <path key={r} d={`M${x - 28 * u},${top + 8 * u * (r + 1)} Q${x},${top + 8 * u * (r + 1) + 9 * u} ${x + 28 * u},${top + 8 * u * (r + 1)}`} fill="none" stroke={shade('#b9a58c', -0.3)} strokeWidth={c.sw * 0.6} />
      ))}
      <ellipse cx={x} cy={top} rx={28 * u} ry={8 * u} fill="#d3c2a8" />
      <ellipse cx={x} cy={top} rx={21 * u} ry={5 * u} fill="#1d2b3a" />
      <rect x={x - 26 * u} y={top - 46 * u} width={5 * u} height={46 * u} fill="#7a4f2f" />
      <rect x={x + 21 * u} y={top - 46 * u} width={5 * u} height={46 * u} fill="#7a4f2f" />
      <rect x={x - 30 * u} y={top - 50 * u} width={60 * u} height={6 * u} rx={2 * u} fill="#8b5a36" />
      <circle cx={x} cy={top - 47 * u} r={5 * u} fill="#5a3a26" />
      <line x1={x} y1={top - 47 * u} x2={x} y2={top - 20 * u} stroke="#3b2418" strokeWidth={c.sw * 0.7} />
      <path d={`M${x - 6 * u},${top - 20 * u} L${x + 6 * u},${top - 20 * u} L${x + 4.5 * u},${top - 9 * u} L${x - 4.5 * u},${top - 9 * u} Z`} fill="#9aa3ad" />
    </g>
  );
}

function palm(c: Ctx, x: number, u: number, i: number) {
  const g = c.ground;
  const lean = (hash(i + 3) - 0.5) * 30 * u;
  const tx = x + lean;
  const ty = g - 150 * u;
  return (
    <g stroke={c.ink} strokeWidth={c.sw} strokeLinejoin="round">
      {shadow(c, x, u * 20)}
      <path d={`M${x - 5 * u},${g} Q${x + lean * 0.2},${g - 80 * u} ${tx - 3 * u},${ty} L${tx + 3 * u},${ty} Q${x + lean * 0.2 + 8 * u},${g - 80 * u} ${x + 5 * u},${g} Z`} fill="#a07850" />
      {[0, 1, 2, 3, 4, 5].map((k) => {
        const a = (k / 6) * Math.PI * 2 + Math.sin(c.t * 0.8 + k) * 0.05;
        const ex = tx + Math.cos(a) * 48 * u;
        const ey = ty + Math.sin(a) * 18 * u + 14 * u;
        return <path key={k} d={`M${tx},${ty} Q${(tx + ex) / 2},${ty - 22 * u} ${ex},${ey} Q${(tx + ex) / 2},${ty - 6 * u} ${tx},${ty}`} fill={k % 2 ? '#3f8f4a' : '#4fa65a'} />;
      })}
      <circle cx={tx - 3 * u} cy={ty + 4 * u} r={4 * u} fill="#6b8f3a" />
      <circle cx={tx + 4 * u} cy={ty + 5 * u} r={4 * u} fill="#6b8f3a" />
    </g>
  );
}

/** Mughal arches across the back wall of a court */
function arches(c: Ctx) {
  const g = c.ground;
  const u = c.u;
  const L = -0.4 * c.W;
  const step = 78 * u;
  const n = Math.ceil((c.W * 1.8) / step) + 1;
  const top = g - 175 * u;
  return (
    <g stroke={c.ink} strokeWidth={c.sw} strokeLinejoin="round">
      <rect x={L} y={top - 40 * u} width={c.W * 1.8} height={28 * u} fill={shade(c.def.wall, -0.08)} />
      {Array.from({length: 26}).map((_, k) => (
        <path key={`m${k}`} d={`M${L + k * 34 * u},${top - 12 * u} l${8 * u},${-14 * u} l${8 * u},${14 * u} Z`} fill={c.def.accent} strokeWidth={c.sw * 0.6} />
      ))}
      {Array.from({length: n}).map((_, k) => {
        const ax = L + k * step + step / 2;
        return (
          <g key={k}>
            <path d={`M${ax - 26 * u},${g - 8 * u} L${ax - 26 * u},${top + 70 * u} Q${ax - 26 * u},${top + 30 * u} ${ax},${top + 12 * u} Q${ax + 26 * u},${top + 30 * u} ${ax + 26 * u},${top + 70 * u} L${ax + 26 * u},${g - 8 * u} Z`} fill={shade(c.def.wall2, -0.12)} />
            <path d={`M${ax - 18 * u},${g - 8 * u} L${ax - 18 * u},${top + 74 * u} Q${ax - 18 * u},${top + 42 * u} ${ax},${top + 28 * u} Q${ax + 18 * u},${top + 42 * u} ${ax + 18 * u},${top + 74 * u} L${ax + 18 * u},${g - 8 * u} Z`} fill={shade(c.def.wall2, -0.32)} strokeWidth={c.sw * 0.6} />
            {/* jali screen in the lower half of each arch */}
            {Array.from({length: 5}).map((_, r) =>
              [0, 1, 2].map((q) => <circle key={`${r}-${q}`} cx={ax + (q - 1) * 11 * u} cy={g - 20 * u - r * 12 * u} r={3.2 * u} fill="none" stroke={shade(c.def.wall2, 0.25)} strokeWidth={c.sw * 0.5} />),
            )}
            <rect x={ax + step / 2 - 6 * u} y={top} width={12 * u} height={g - top} fill={c.def.wall} />
            <rect x={ax + step / 2 - 9 * u} y={top - 4 * u} width={18 * u} height={8 * u} fill={c.def.accent} />
          </g>
        );
      })}
      <rect x={L} y={g - 8 * u} width={c.W * 1.8} height={8 * u} fill={shade(c.def.wall2, -0.2)} />
    </g>
  );
}

function pillar(c: Ctx, x: number, u: number) {
  const g = c.ground;
  return (
    <g stroke={c.ink} strokeWidth={c.sw}>
      {shadow(c, x, u * 20)}
      <rect x={x - 12 * u} y={g - 230 * u} width={24 * u} height={230 * u} fill={shade(c.def.wall, 0.06)} />
      <rect x={x + 4 * u} y={g - 230 * u} width={8 * u} height={230 * u} fill={shade(c.def.wall, -0.14)} stroke="none" />
      <rect x={x - 17 * u} y={g - 14 * u} width={34 * u} height={14 * u} fill={c.def.accent} />
      <rect x={x - 17 * u} y={g - 236 * u} width={34 * u} height={12 * u} fill={c.def.accent} />
      {[0, 1, 2].map((k) => (
        <path key={k} d={`M${x - 12 * u},${g - (60 + k * 55) * u} l${12 * u},${-8 * u} l${12 * u},${8 * u}`} fill="none" stroke={c.def.accent} strokeWidth={c.sw * 0.8} />
      ))}
    </g>
  );
}

function throne(c: Ctx, x: number, u: number) {
  const g = c.ground;
  const gold = '#e8b923';
  return (
    <g stroke={c.ink} strokeWidth={c.sw} strokeLinejoin="round">
      {shadow(c, x, u * 40)}
      <rect x={x - 46 * u} y={g - 12 * u} width={92 * u} height={12 * u} fill={shade(gold, -0.15)} />
      <path d={`M${x - 32 * u},${g - 12 * u} L${x - 32 * u},${g - 118 * u} Q${x},${g - 150 * u} ${x + 32 * u},${g - 118 * u} L${x + 32 * u},${g - 12 * u} Z`} fill={gold} />
      <path d={`M${x - 24 * u},${g - 40 * u} L${x - 24 * u},${g - 110 * u} Q${x},${g - 134 * u} ${x + 24 * u},${g - 110 * u} L${x + 24 * u},${g - 40 * u} Z`} fill="#b5172b" />
      <circle cx={x} cy={g - 118 * u} r={6 * u} fill="#2a9d8f" />
      <rect x={x - 38 * u} y={g - 40 * u} width={76 * u} height={14 * u} rx={4 * u} fill="#d62839" />
      <rect x={x - 40 * u} y={g - 28 * u} width={10 * u} height={16 * u} fill={gold} />
      <rect x={x + 30 * u} y={g - 28 * u} width={10 * u} height={16 * u} fill={gold} />
    </g>
  );
}

function pavilion(c: Ctx, x: number, u: number) {
  const g = c.ground;
  return (
    <g stroke={c.ink} strokeWidth={c.sw} strokeLinejoin="round">
      <rect x={x - 90 * u} y={g - 70 * u} width={180 * u} height={70 * u} fill="#f2efe6" />
      {[0, 1, 2, 3].map((r) => (
        <rect key={r} x={x - 84 * u} y={g - 62 * u + r * 14 * u} width={168 * u} height={8 * u} fill={r % 2 ? '#d64550' : '#3f88c5'} strokeWidth={c.sw * 0.5} />
      ))}
      <path d={`M${x - 100 * u},${g - 70 * u} L${x - 80 * u},${g - 96 * u} L${x + 80 * u},${g - 96 * u} L${x + 100 * u},${g - 70 * u} Z`} fill="#2d6a4f" />
      <line x1={x - 60 * u} y1={g - 96 * u} x2={x - 60 * u} y2={g - 130 * u} />
      <path d={`M${x - 60 * u},${g - 130 * u} l${22 * u},${6 * u} l${-22 * u},${6 * u} Z`} fill="#ff9933" transform={`skewY(${Math.sin(c.t * 3) * 4})`} style={{transformOrigin: `${x - 60 * u}px ${g - 124 * u}px`}} />
      <rect x={x + 30 * u} y={g - 128 * u} width={52 * u} height={30 * u} fill="#1b263b" />
      <text x={x + 56 * u} y={g - 107 * u} fontSize={16 * u} fill="#ffd166" stroke="none" textAnchor="middle" fontFamily="monospace" fontWeight={700}>
        0/0
      </text>
    </g>
  );
}

function launchTower(c: Ctx, x: number, u: number) {
  const g = c.ground;
  const h = 250 * u;
  return (
    <g stroke={c.ink} strokeWidth={c.sw * 0.9} strokeLinejoin="round">
      {shadow(c, x, u * 40)}
      <rect x={x - 22 * u} y={g - h} width={44 * u} height={h} fill="none" />
      <rect x={x - 22 * u} y={g - h} width={8 * u} height={h} fill="#d64550" />
      <rect x={x + 14 * u} y={g - h} width={8 * u} height={h} fill="#d64550" />
      {Array.from({length: 12}).map((_, k) => (
        <g key={k}>
          <line x1={x - 14 * u} y1={g - k * (h / 12)} x2={x + 14 * u} y2={g - (k + 1) * (h / 12)} stroke="#9b2c35" />
          <line x1={x + 14 * u} y1={g - k * (h / 12)} x2={x - 14 * u} y2={g - (k + 1) * (h / 12)} stroke="#9b2c35" />
        </g>
      ))}
      {[0.35, 0.6, 0.85].map((q) => (
        <rect key={q} x={x - 60 * u} y={g - h * q} width={40 * u} height={6 * u} fill="#f2efe6" />
      ))}
      <rect x={x - 70 * u} y={g - 14 * u} width={140 * u} height={14 * u} fill="#8d99ae" />
    </g>
  );
}

/** a rock face that fills the back; s >= 2 draws it with a path cut clean through (the finished pass) */
function cliff(c: Ctx, cut: boolean) {
  const g = c.ground;
  const u = c.u;
  const L = -0.4 * c.W;
  const R = 1.4 * c.W;
  const mid = c.W * 0.5;
  const gap = cut ? 34 * u : 0;
  const hgt = (x: number) => g - (165 + 35 * Math.sin(x / (70 * u)) + 14 * Math.sin(x / (23 * u) + 1)) * u;
  const rock = '#9a8576';
  const face = (x0: number, x1: number, key: string) => {
    const pts: string[] = [];
    for (let x = x0; x < x1; x += 14 * u) pts.push(`L${x.toFixed(1)},${hgt(x).toFixed(1)}`);
    pts.push(`L${x1.toFixed(1)},${hgt(x1).toFixed(1)}`);
    return <path key={key} d={`M${x0},${g} ${pts.join(' ')} L${x1},${g} Z`} fill={rock} />;
  };
  return (
    <g stroke={c.ink} strokeWidth={c.sw} strokeLinejoin="round">
      {cut ? (
        <>
          {face(L, mid - gap, 'l')}
          {face(mid + gap, R, 'r')}
          <path d={`M${mid - gap},${g} L${mid - gap},${hgt(mid - gap)} L${mid - gap + 10 * u},${hgt(mid - gap) + 14 * u} L${mid - gap + 10 * u},${g} Z`} fill={shade(rock, -0.25)} />
          <path d={`M${mid + gap},${g} L${mid + gap},${hgt(mid + gap)} L${mid + gap - 10 * u},${hgt(mid + gap) + 14 * u} L${mid + gap - 10 * u},${g} Z`} fill={shade(rock, -0.3)} />
          <path d={`M${mid - gap + 10 * u},${g} L${mid - 12 * u},${g - 40 * u} L${mid + 12 * u},${g - 40 * u} L${mid + gap - 10 * u},${g} Z`} fill="#d8c3a0" />
        </>
      ) : (
        face(L, R, 'all')
      )}
      {/* cracks and strata */}
      {Array.from({length: 22}).map((_, k) => {
        const x = L + hash(k + 11) * (R - L);
        const y = g - (30 + hash(k + 31) * 110) * u;
        if (cut && Math.abs(x - mid) < gap + 12 * u) return null;
        return <path key={k} d={`M${x},${y} l${8 * u},${10 * u} l${-4 * u},${12 * u}`} fill="none" stroke={shade(rock, -0.35)} strokeWidth={c.sw * 0.6} />;
      })}
      {Array.from({length: 5}).map((_, k) => (
        <path key={`s${k}`} d={`M${L},${g - (40 + k * 26) * u} Q${mid},${g - (48 + k * 26) * u} ${R},${g - (36 + k * 26) * u}`} fill="none" stroke={shade(rock, 0.12)} strokeWidth={c.sw * 0.9} opacity={0.5} strokeDasharray={cut ? `${(mid - gap - L) * 0.98} ${gap * 2 + 20 * u}` : undefined} />
      ))}
    </g>
  );
}

/** a distant palace on the far shore with a single lamp glowing on its tower */
function fort(c: Ctx, x: number, u: number) {
  const y = c.ground - 4 * u;
  const col = '#2d3150';
  const glow = 0.75 + 0.25 * Math.sin(c.t * 6);
  return (
    <g stroke="none">
      <rect x={x - 70 * u} y={y - 40 * u} width={140 * u} height={40 * u} fill={col} />
      <rect x={x - 20 * u} y={y - 85 * u} width={40 * u} height={50 * u} fill={col} />
      <path d={`M${x - 26 * u},${y - 85 * u} Q${x},${y - 125 * u} ${x + 26 * u},${y - 85 * u} Z`} fill={col} />
      {[-55, 55].map((dx) => (
        <g key={dx}>
          <rect x={x + dx * u - 9 * u} y={y - 62 * u} width={18 * u} height={30 * u} fill={col} />
          <path d={`M${x + dx * u - 12 * u},${y - 62 * u} Q${x + dx * u},${y - 82 * u} ${x + dx * u + 12 * u},${y - 62 * u} Z`} fill={col} />
        </g>
      ))}
      {[-40, -10, 20, 45].map((dx) => (
        <rect key={dx} x={x + dx * u} y={y - 26 * u} width={6 * u} height={9 * u} fill="#ffd27a" opacity={0.7} />
      ))}
      <circle cx={x} cy={y - 128 * u} r={14 * u * glow} fill="#ffcf5a" opacity={0.25} />
      <circle cx={x} cy={y - 128 * u} r={4 * u} fill="#fff0b0" />
      <path d={`M${x},${y - 136 * u} q${3 * u},${5 * u} 0,${8 * u} q${-3 * u},${-3 * u} 0,${-8 * u}`} fill="#ffb703" />
      {/* reflection on the water */}
      <rect x={x - 3 * u} y={c.ground + 6 * u} width={6 * u} height={60 * u} fill="#ffd27a" opacity={0.25 * glow} />
    </g>
  );
}

function stall(c: Ctx, x: number, u: number, i: number) {
  const g = c.ground;
  const um = ['#e63946', '#f4a261', '#2a9d8f'][i % 3];
  return (
    <g stroke={c.ink} strokeWidth={c.sw} strokeLinejoin="round">
      {shadow(c, x, u * 40)}
      <rect x={x - 40 * u} y={g - 34 * u} width={80 * u} height={10 * u} fill="#8b5a36" />
      <rect x={x - 36 * u} y={g - 24 * u} width={5 * u} height={24 * u} fill="#5a3a26" />
      <rect x={x + 31 * u} y={g - 24 * u} width={5 * u} height={24 * u} fill="#5a3a26" />
      {Array.from({length: 9}).map((_, k) => (
        <circle key={k} cx={x - 30 * u + (k % 5) * 15 * u + (k >= 5 ? 7 * u : 0)} cy={g - (k >= 5 ? 47 : 39) * u} r={7.5 * u} fill={k % 3 ? '#7cb518' : '#f77f00'} />
      ))}
      <line x1={x} y1={g - 34 * u} x2={x} y2={g - 100 * u} />
      <path d={`M${x - 55 * u},${g - 86 * u} Q${x},${g - 120 * u} ${x + 55 * u},${g - 86 * u} Z`} fill={um} />
      {[-1, 1].map((s) => (
        <path key={s} d={`M${x},${g - 103 * u} Q${x + s * 14 * u},${g - 98 * u} ${x + s * 20 * u},${g - 88 * u}`} fill="none" stroke="#fff" strokeWidth={c.sw * 1.4} />
      ))}
    </g>
  );
}

export const STORY_THINGS = new Set(['hut', 'well', 'palm', 'arches', 'pillar', 'throne', 'pavilion', 'launch_tower', 'cliff', 'pass', 'fort', 'stall']);

export function drawStoryThing(c: Ctx, it: Item, i: number): React.ReactNode {
  const x = it.x * c.W;
  const u = c.u * (it.s ?? 1);
  switch (it.thing) {
    case 'hut':
      return hut(c, x, u, i);
    case 'well':
      return well(c, x, u);
    case 'palm':
      return palm(c, x, u, i);
    case 'arches':
      return arches(c);
    case 'pillar':
      return pillar(c, x, u);
    case 'throne':
      return throne(c, x, u);
    case 'pavilion':
      return pavilion(c, x, u);
    case 'launch_tower':
      return launchTower(c, x, u);
    case 'cliff':
      return cliff(c, false);
    case 'pass':
      return cliff(c, true);
    case 'fort':
      return fort(c, x, u);
    case 'stall':
      return stall(c, x, u, i);
    default:
      return null;
  }
}

export const tintFor = (c: Ctx, col: string) => mix(col, '#1b2550', c.time === 'night' ? 0.25 : 0);
