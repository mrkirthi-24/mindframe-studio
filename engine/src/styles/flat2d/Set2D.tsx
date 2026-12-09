// Painted sets for the 2D styles. art='flat' = pastel shapes with a dark ink outline (explainer look);
// art='anime' = soft painted gradients, big clouds, glow, thin lines (anime background look).
// art='toon' = 90s TV-cartoon backgrounds: flat colour bands, thick black lines, retro wall patterns.
// art='kahani' = storybook sets with depth: soft sky, hazy far hills, lit ground with texture and contact shadows,
// thinner warm-dark lines (the look of a lit 3D street drawn in 2D).
import React from 'react';
import type {Place, Prop, TimeOfDay} from '../../core/types';
import {drawStoryThing} from '../kahani/storyThings';
import {PLACES, SKIES, type Item, type PlaceDef} from '../../core/world';
import {hash, mix, shade} from '../../core/util';

export type Art = 'flat' | 'anime' | 'toon' | 'kahani';

export type Ctx = {
  W: number;
  H: number;
  ground: number;
  u: number;
  def: PlaceDef;
  time: TimeOfDay;
  art: Art;
  t: number;
  ink: string;
  sw: number;
  id: string;
};

const INK = '#2b2350';
const TOON_INK = '#141414';
const KAHANI_INK = '#2a1d17';

function SkyFill({c, top}: {c: Ctx; top: number}) {
  const sky = SKIES[c.time];
  const gid = `sky-${c.id}`;
  if (c.art === 'toon') {
    const n = 5;
    return (
      <>
        {Array.from({length: n}).map((_, i) => (
          <rect key={i} x={-0.4 * c.W} y={-c.H * 0.2 + ((top + c.H * 0.2) * i) / n} width={c.W * 1.8} height={(top + c.H * 0.2) / n + 1} fill={mix(sky.top, sky.bottom, i / (n - 1))} />
        ))}
        {!sky.sunUp &&
          Array.from({length: 40}).map((_, i) => {
            const x = -0.35 * c.W + hash(i) * 1.7 * c.W;
            const y = hash(i + 99) * top * 0.8;
            const r = c.u * (1.2 + hash(i + 7) * 1.6) * (0.7 + 0.3 * Math.abs(Math.sin(c.t * (0.5 + hash(i + 3)) + i)));
            return <path key={i} d={`M${x},${y - r * 2} L${x + r * 0.5},${y - r * 0.5} L${x + r * 2},${y} L${x + r * 0.5},${y + r * 0.5} L${x},${y + r * 2} L${x - r * 0.5},${y + r * 0.5} L${x - r * 2},${y} L${x - r * 0.5},${y - r * 0.5} Z`} fill="#fff6c8" />;
          })}
      </>
    );
  }
  return (
    <>
      <defs>
        <linearGradient id={gid} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={sky.top} />
          <stop offset="1" stopColor={sky.bottom} />
        </linearGradient>
      </defs>
      <rect x={-0.4 * c.W} y={-c.H * 0.2} width={c.W * 1.8} height={top + c.H * 0.2} fill={`url(#${gid})`} />
      {!sky.sunUp &&
        Array.from({length: 60}).map((_, i) => (
          <circle
            key={i}
            cx={-0.35 * c.W + hash(i) * 1.7 * c.W}
            cy={hash(i + 99) * top * 0.8}
            r={(1 + hash(i + 7) * 2.2) * (c.art === 'anime' ? 1.2 : 1)}
            fill="#fff"
            opacity={0.4 + 0.6 * Math.abs(Math.sin(c.t * (0.5 + hash(i + 3)) + i))}
          />
        ))}
    </>
  );
}

function Clouds({c, y, n = 5}: {c: Ctx; y: number; n?: number}) {
  const sky = SKIES[c.time];
  const col = c.time === 'night' ? '#4a5590' : c.time === 'evening' ? '#ffc6a8' : '#ffffff';
  return (
    <g opacity={c.art === 'anime' ? 0.95 : 0.85}>
      {Array.from({length: n}).map((_, i) => {
        const x = (((hash(i + 40) * 1.7 - 0.35) * c.W + c.t * (6 + i * 2)) % (1.9 * c.W)) - 0.35 * c.W;
        const yy = y + hash(i + 50) * c.H * 0.12;
        const s = (c.art === 'anime' ? 1.6 : 1) * (0.7 + hash(i + 60)) * c.u;
        return (
          <g key={i} transform={`translate(${x} ${yy}) scale(${s})`}>
            {c.art === 'anime' ? (
              <>
                <ellipse cx={0} cy={0} rx={60} ry={22} fill={col} />
                <circle cx={-22} cy={-14} r={22} fill={col} />
                <circle cx={8} cy={-24} r={28} fill={col} />
                <circle cx={34} cy={-8} r={18} fill={col} />
                <ellipse cx={0} cy={10} rx={58} ry={10} fill={mix(col, sky.top, 0.35)} />
              </>
            ) : (
              <path d="M-40,8 a16,16 0 0 1 10,-26 a22,22 0 0 1 40,-4 a16,16 0 0 1 28,30 z" fill={col} stroke={c.ink} strokeWidth={c.sw / s} />
            )}
          </g>
        );
      })}
    </g>
  );
}

function windowView(c: Ctx, x: number, y: number, w: number, h: number) {
  const sky = SKIES[c.time];
  return (
    <g>
      <rect x={x - w / 2} y={y} width={w} height={h} rx={c.u * 2} fill={sky.top} stroke={c.ink} strokeWidth={c.sw} />
      <rect x={x - w / 2} y={y + h * 0.55} width={w} height={h * 0.45} fill={sky.bottom} opacity={0.9} />
      {sky.sunUp ? (
        <circle cx={x + w * 0.2} cy={y + h * 0.35} r={w * 0.1} fill="#fff3c4" />
      ) : (
        <circle cx={x + w * 0.22} cy={y + h * 0.28} r={w * 0.08} fill="#f5f1d0" />
      )}
      <path d={`M${x - w / 2},${y + h * 0.85} q${w * 0.25},${-h * 0.25} ${w * 0.5},0 t${w * 0.5},0 v${h * 0.15} h${-w} z`} fill={c.def.indoor ? '#7fae8a' : c.def.wall2} opacity={0.8} />
      <line x1={x} y1={y} x2={x} y2={y + h} stroke={c.ink} strokeWidth={c.sw * 0.8} />
      <line x1={x - w / 2} y1={y + h / 2} x2={x + w / 2} y2={y + h / 2} stroke={c.ink} strokeWidth={c.sw * 0.8} />
      <rect x={x - w / 2 - c.u * 3} y={y - c.u * 2} width={c.u * 6} height={h + c.u * 4} fill={c.def.accent} opacity={0.75} rx={c.u} />
      <rect x={x + w / 2 - c.u * 3} y={y - c.u * 2} width={c.u * 6} height={h + c.u * 4} fill={c.def.accent} opacity={0.75} rx={c.u} />
    </g>
  );
}

function tree(c: Ctx, x: number, s: number, i: number) {
  const g = c.ground;
  const u = c.u * s;
  const leaf = c.time === 'night' ? '#2f5a4a' : i % 2 ? '#5fae6a' : '#4f9d62';
  if (c.art === 'kahani') {
    // a bushy storybook tree: shaded leaf clumps with a soft outline, a forked trunk, a contact shadow
    const dark = shade(leaf, -0.22);
    const clumps = [[-26, 92, 30], [24, 96, 28], [0, 122, 34], [-34, 62, 22], [34, 66, 24], [6, 70, 30]];
    return (
      <g>
        <ellipse cx={x} cy={g + u * 2} rx={u * 40} ry={u * 5} fill="#000" opacity={0.16} />
        <path d={`M${x - u * 6},${g} L${x - u * 4},${g - u * 60} L${x - u * 18},${g - u * 82} M${x + u * 6},${g} L${x + u * 4},${g - u * 64} L${x + u * 16},${g - u * 88}`} stroke={c.ink} strokeWidth={c.sw} fill="none" />
        <path d={`M${x - u * 6},${g} L${x - u * 4},${g - u * 66} L${x + u * 4},${g - u * 66} L${x + u * 6},${g} Z`} fill="#8a5a44" stroke={c.ink} strokeWidth={c.sw} />
        {clumps.map(([dx, dy, r], k) => (
          <circle key={k} cx={x + dx * u} cy={g - dy * u} r={r * u} fill={k % 2 ? dark : leaf} stroke={c.ink} strokeWidth={c.sw} />
        ))}
        {clumps.map(([dx, dy, r], k) => (
          <circle key={`h${k}`} cx={x + dx * u - r * u * 0.3} cy={g - dy * u - r * u * 0.3} r={r * u * 0.45} fill={mix(leaf, '#e9ffb0', 0.35)} opacity={0.55} />
        ))}
      </g>
    );
  }
  if (c.art === 'anime')
    return (
      <g>
        <rect x={x - u * 4} y={g - u * 60} width={u * 8} height={u * 60} fill="#6b4a3a" />
        {[0, 1, 2, 3, 4].map((k) => (
          <circle key={k} cx={x + (hash(i * 9 + k) - 0.5) * u * 46} cy={g - u * (70 + hash(k + i) * 40)} r={u * (22 + hash(k * 3 + i) * 10)} fill={mix(leaf, '#d8ffb0', k * 0.06)} />
        ))}
        <circle cx={x - u * 8} cy={g - u * 98} r={u * 10} fill="#d8ffb0" opacity={0.35} />
      </g>
    );
  return (
    <g stroke={c.ink} strokeWidth={c.sw}>
      <rect x={x - u * 4} y={g - u * 55} width={u * 8} height={u * 55} fill="#8a5a44" rx={u * 2} />
      <circle cx={x} cy={g - u * 80} r={u * 32} fill={leaf} />
      <circle cx={x - u * 10} cy={g - u * 88} r={u * 8} fill={shade(leaf, 0.25)} stroke="none" />
    </g>
  );
}

function building(c: Ctx, x: number, s: number, i: number) {
  const u = c.u;
  const w = u * 70 * (0.8 + hash(i) * 0.4);
  const h = u * 150 * s;
  const night = c.time === 'night' || c.time === 'evening';
  const col = mix(c.def.wall2, '#6f7ea0', hash(i + 4) * 0.6);
  const rows = Math.floor(h / (u * 22));
  return (
    <g>
      <rect x={x - w / 2} y={c.ground - h} width={w} height={h} fill={col} stroke={c.art !== 'anime' ? c.ink : 'none'} strokeWidth={c.sw} />
      {Array.from({length: rows}).map((_, r) =>
        [0, 1, 2].map((k) => {
          const lit = night ? hash(i * 31 + r * 7 + k) > 0.45 : false;
          return (
            <rect
              key={`${r}-${k}`}
              x={x - w / 2 + w * (0.12 + k * 0.3)}
              y={c.ground - h + u * 10 + r * u * 22}
              width={w * 0.18}
              height={u * 11}
              fill={lit ? '#ffe08a' : shade(col, 0.35)}
              opacity={lit ? 0.95 : 0.7}
            />
          );
        }),
      )}
    </g>
  );
}

function drawItem(c: Ctx, it: Item, i: number): React.ReactNode {
  const x = it.x * c.W;
  const s = it.s ?? 1;
  const u = c.u * s;
  const g = c.ground;
  const ink = c.ink;
  const sw = c.sw;
  const night = c.time === 'night';
  switch (it.thing) {
    case 'window':
      return windowView(c, x, g - c.u * 120, c.u * 58, c.u * 62);
    case 'frame':
      return (
        <g stroke={ink} strokeWidth={sw}>
          <rect x={x - u * 14} y={g - u * 115} width={u * 28} height={u * 22} fill="#fff" rx={u} />
          <path d={`M${x - u * 11},${g - u * 96} l${u * 8},${-u * 10} l${u * 6},${u * 6} l${u * 4},${-u * 4} l${u * 4},${u * 8} z`} fill={c.def.accent} />
        </g>
      );
    case 'bed':
      return (
        <g stroke={ink} strokeWidth={sw}>
          <rect x={x - u * 48} y={g - u * 40} width={u * 8} height={u * 40} fill="#8a6a55" rx={u * 2} />
          <rect x={x - u * 44} y={g - u * 22} width={u * 92} height={u * 16} fill="#fff" rx={u * 4} />
          <rect x={x - u * 10} y={g - u * 26} width={u * 58} height={u * 16} fill={c.def.accent} rx={u * 5} />
          <rect x={x - u * 40} y={g - u * 30} width={u * 22} height={u * 10} fill="#fff" rx={u * 5} />
          <rect x={x - u * 44} y={g - u * 7} width={u * 92} height={u * 7} fill="#8a6a55" />
        </g>
      );
    case 'lamp':
      return (
        <g>
          {(night || c.time === 'evening') && <circle cx={x} cy={g - u * 62} r={u * 45} fill="#ffd98a" opacity={0.28} />}
          <g stroke={ink} strokeWidth={sw}>
            <line x1={x} y1={g} x2={x} y2={g - u * 55} />
            <path d={`M${x - u * 10},${g - u * 55} l${u * 4},${-u * 16} h${u * 12} l${u * 4},${u * 16} z`} fill={night ? '#ffe9a8' : '#f7d58b'} />
            <ellipse cx={x} cy={g} rx={u * 8} ry={u * 2} fill="#555" />
          </g>
        </g>
      );
    case 'plant':
      return (
        <g stroke={ink} strokeWidth={sw}>
          {[-1, 0, 1].map((k) => (
            <path key={k} d={`M${x},${g - u * 14} q${k * u * 14},${-u * 20} ${k * u * 8},${-u * 34}`} fill="none" stroke="#3f8f5a" strokeWidth={u * 3} />
          ))}
          {[-1, 0, 1].map((k) => (
            <ellipse key={`l${k}`} cx={x + k * u * 9} cy={g - u * (36 + Math.abs(k) * -6)} rx={u * 6} ry={u * 11} fill="#5fb36d" transform={`rotate(${k * 25} ${x + k * u * 9} ${g - u * 36})`} />
          ))}
          <path d={`M${x - u * 9},${g - u * 16} h${u * 18} l${-u * 3},${u * 16} h${-u * 12} z`} fill="#d9825b" />
        </g>
      );
    case 'shelf':
      return (
        <g stroke={ink} strokeWidth={sw}>
          <rect x={x - u * 22} y={g - u * 90} width={u * 44} height={u * 90} fill="#a9785b" rx={u * 2} />
          {[0, 1, 2].map((r) => (
            <g key={r}>
              <rect x={x - u * 19} y={g - u * (84 - r * 28)} width={u * 38} height={u * 22} fill="#7d5640" />
              {[0, 1, 2, 3].map((b) => (
                <rect key={b} x={x - u * (17 - b * 8)} y={g - u * (80 - r * 28)} width={u * 6} height={u * 18} fill={['#e07a5f', '#81b29a', '#f2cc8f', '#3d405b'][(b + r) % 4]} strokeWidth={sw * 0.5} />
              ))}
            </g>
          ))}
        </g>
      );
    case 'desk':
      return (
        <g stroke={ink} strokeWidth={sw}>
          <rect x={x - u * 34} y={g - u * 36} width={u * 68} height={u * 6} fill="#b98b62" rx={u} />
          <rect x={x - u * 30} y={g - u * 30} width={u * 5} height={u * 30} fill="#8a6a55" />
          <rect x={x + u * 25} y={g - u * 30} width={u * 5} height={u * 30} fill="#8a6a55" />
          <rect x={x - u * 12} y={g - u * 58} width={u * 26} height={u * 18} fill="#33415c" rx={u * 1.5} />
          <rect x={x - u * 10} y={g - u * 56} width={u * 22} height={u * 14} fill={night ? '#8fd3ff' : '#cde8ff'} />
          <rect x={x - u * 2} y={g - u * 40} width={u * 6} height={u * 4} fill="#33415c" />
        </g>
      );
    case 'chair':
    case 'armchair': {
      const arm = it.thing === 'armchair';
      return (
        <g stroke={ink} strokeWidth={sw}>
          <rect x={x - u * 16} y={g - u * (arm ? 46 : 52)} width={u * 32} height={u * (arm ? 28 : 30)} fill={arm ? c.def.accent : '#5c6b8a'} rx={u * 6} />
          <rect x={x - u * 18} y={g - u * 24} width={u * 36} height={u * 10} fill={arm ? shade(c.def.accent, -0.15) : '#4a5672'} rx={u * 4} />
          {arm && <rect x={x - u * 22} y={g - u * 34} width={u * 8} height={u * 26} fill={shade(c.def.accent, -0.1)} rx={u * 4} />}
          {arm && <rect x={x + u * 14} y={g - u * 34} width={u * 8} height={u * 26} fill={shade(c.def.accent, -0.1)} rx={u * 4} />}
          <rect x={x - u * 15} y={g - u * 14} width={u * 4} height={u * 14} fill="#3b3b3b" />
          <rect x={x + u * 11} y={g - u * 14} width={u * 4} height={u * 14} fill="#3b3b3b" />
        </g>
      );
    }
    case 'sofa':
      return (
        <g stroke={ink} strokeWidth={sw}>
          <rect x={x - u * 52} y={g - u * 46} width={u * 104} height={u * 26} fill={c.def.accent} rx={u * 8} />
          <rect x={x - u * 56} y={g - u * 26} width={u * 112} height={u * 16} fill={shade(c.def.accent, -0.12)} rx={u * 6} />
          <rect x={x - u * 60} y={g - u * 38} width={u * 12} height={u * 30} fill={shade(c.def.accent, -0.2)} rx={u * 5} />
          <rect x={x + u * 48} y={g - u * 38} width={u * 12} height={u * 30} fill={shade(c.def.accent, -0.2)} rx={u * 5} />
          <rect x={x - u * 30} y={g - u * 40} width={u * 18} height={u * 14} fill="#fff4d6" rx={u * 4} />
        </g>
      );
    case 'rug':
      return <ellipse cx={x} cy={g + u * 6} rx={u * 70} ry={u * 8} fill={shade(c.def.accent, 0.35)} opacity={0.7} />;
    case 'counter':
      return (
        <g stroke={ink} strokeWidth={sw}>
          <rect x={x - u * 60} y={g - u * 40} width={u * 120} height={u * 40} fill="#f4efe6" />
          <rect x={x - u * 62} y={g - u * 44} width={u * 124} height={u * 6} fill="#c9b8a6" />
          {[0, 1, 2].map((k) => (
            <rect key={k} x={x - u * (56 - k * 40)} y={g - u * 34} width={u * 32} height={u * 28} fill="none" />
          ))}
          <circle cx={x - u * 30} cy={g - u * 52} r={u * 7} fill="#e9a15c" />
          <rect x={x + u * 20} y={g - u * 60} width={u * 10} height={u * 16} fill="#81b29a" rx={u * 2} />
        </g>
      );
    case 'fridge':
      return (
        <g stroke={ink} strokeWidth={sw}>
          <rect x={x - u * 20} y={g - u * 100} width={u * 40} height={u * 100} fill="#eaf3f7" rx={u * 4} />
          <line x1={x - u * 20} y1={g - u * 62} x2={x + u * 20} y2={g - u * 62} />
          <rect x={x + u * 12} y={g - u * 90} width={u * 3} height={u * 20} fill="#999" />
        </g>
      );
    case 'board':
      return (
        <g stroke={ink} strokeWidth={sw}>
          <rect x={x - u * 70} y={g - u * 125} width={u * 140} height={u * 62} fill="#2f5d4a" rx={u * 2} />
          <path d={`M${x - u * 55},${g - u * 105} q${u * 20},${-u * 10} ${u * 40},0 M${x - u * 55},${g - u * 92} h${u * 60}`} stroke="#eaf5ee" fill="none" strokeWidth={sw * 0.8} />
        </g>
      );
    case 'table':
      return (
        <g stroke={ink} strokeWidth={sw}>
          <ellipse cx={x} cy={g - u * 34} rx={u * 26} ry={u * 5} fill="#c9a27e" />
          <rect x={x - u * 2.5} y={g - u * 32} width={u * 5} height={u * 32} fill="#6f5444" />
        </g>
      );
    case 'mug':
      return (
        <g stroke={ink} strokeWidth={sw * 0.7}>
          <rect x={x - u * 4} y={g - u * 46} width={u * 8} height={u * 9} fill="#fff" rx={u} />
          <path d={`M${x - u},${g - u * 50} q${u * 2},${-u * 4} 0,${-u * 8}`} fill="none" stroke="#fff" opacity={0.6 + 0.3 * Math.sin(c.t * 2)} />
        </g>
      );
    case 'clock': {
      const a = c.t * 6;
      return (
        <g stroke={ink} strokeWidth={sw}>
          <circle cx={x} cy={g - u * 118} r={u * 9} fill="#fff" />
          <line x1={x} y1={g - u * 118} x2={x + Math.sin(a) * u * 6} y2={g - u * 118 - Math.cos(a) * u * 6} />
          <line x1={x} y1={g - u * 118} x2={x + u * 4} y2={g - u * 118} />
        </g>
      );
    }
    case 'tree':
      return tree(c, x, s, i);
    case 'building':
      return building(c, x, s, i);
    case 'bench':
      return (
        <g stroke={ink} strokeWidth={sw}>
          <rect x={x - u * 40} y={g - u * 40} width={u * 80} height={u * 7} fill="#a8734f" rx={u * 2} />
          <rect x={x - u * 40} y={g - u * 24} width={u * 80} height={u * 6} fill="#a8734f" rx={u * 2} />
          <rect x={x - u * 34} y={g - u * 18} width={u * 4} height={u * 18} fill="#444" />
          <rect x={x + u * 30} y={g - u * 18} width={u * 4} height={u * 18} fill="#444" />
        </g>
      );
    case 'streetlight':
      return (
        <g>
          {(night || c.time === 'evening') && <ellipse cx={x + u * 10} cy={g - u * 40} rx={u * 34} ry={u * 70} fill="#ffe7a1" opacity={0.18} />}
          <g stroke={ink} strokeWidth={sw}>
            <rect x={x - u * 2} y={g - u * 130} width={u * 4} height={u * 130} fill="#3d405b" />
            <path d={`M${x},${g - u * 130} q${u * 6},${-u * 6} ${u * 14},0`} fill="none" />
            <ellipse cx={x + u * 14} cy={g - u * 127} rx={u * 6} ry={u * 3} fill={night ? '#fff3b0' : '#d9d9d9'} />
          </g>
        </g>
      );
    case 'railing':
      return (
        <g stroke={ink} strokeWidth={sw} opacity={0.9}>
          <line x1={-0.4 * c.W} y1={g - u * 40} x2={1.4 * c.W} y2={g - u * 40} strokeWidth={sw * 2} />
          {Array.from({length: 40}).map((_, k) => (
            <line key={k} x1={-0.4 * c.W + k * c.W * 0.045} y1={g - u * 40} x2={-0.4 * c.W + k * c.W * 0.045} y2={g} />
          ))}
        </g>
      );
    case 'bus_sign':
      return (
        <g stroke={ink} strokeWidth={sw}>
          <rect x={x - u * 2} y={g - u * 110} width={u * 4} height={u * 110} fill="#3d405b" />
          <rect x={x - u * 12} y={g - u * 126} width={u * 24} height={u * 22} fill={c.def.accent} rx={u * 3} />
          <text x={x} y={g - u * 110} fontSize={u * 12} textAnchor="middle" fill="#fff" stroke="none" fontFamily="Nunito" fontWeight={900}>
            BUS
          </text>
        </g>
      );
    case 'sea':
      return (
        <g>
          <rect x={-0.4 * c.W} y={g - c.u * 40} width={c.W * 1.8} height={c.u * 40} fill={c.time === 'night' ? '#1d3b6a' : '#3fa3c9'} />
          {Array.from({length: 7}).map((_, k) => (
            <path
              key={k}
              d={`M${-0.4 * c.W + ((k * 0.27 * c.W + c.t * 20) % (1.8 * c.W))},${g - c.u * (8 + (k % 3) * 10)} q${c.u * 8},${-c.u * 3} ${c.u * 16},0`}
              stroke="#fff"
              strokeWidth={c.u * 1.2}
              fill="none"
              opacity={0.6}
            />
          ))}
        </g>
      );
    case 'sun':
      return SKIES[c.time].sunUp ? (
        <g>
          <circle cx={x} cy={g - c.u * 120} r={c.u * 40} fill="#fff1b8" opacity={0.35} />
          <circle cx={x} cy={g - c.u * 120} r={c.u * 22} fill="#ffe27a" />
        </g>
      ) : (
        <circle cx={x} cy={g - c.u * 130} r={c.u * 16} fill="#f3efd0" />
      );
    case 'clouds':
      return <Clouds c={c} y={c.ground - c.u * 170} />;
    case 'orbs':
      return (
        <g>
          {Array.from({length: 24}).map((_, k) => {
            const ox = (-0.3 + hash(k) * 1.6) * c.W;
            const oy = hash(k + 13) * c.ground;
            const r = c.u * (4 + hash(k + 3) * 14);
            return <circle key={k} cx={ox + Math.sin(c.t * 0.4 + k) * c.u * 8} cy={oy + Math.cos(c.t * 0.3 + k) * c.u * 6} r={r} fill={k % 3 ? '#ffd1f0' : '#9fe7ff'} opacity={0.18 + 0.15 * hash(k + 5)} />;
          })}
        </g>
      );
    default:
      return drawStoryThing(c, it, i);
  }
}

/** kahani ground: lit near the horizon, darker toward the camera, with texture that fits the place */
function KahaniGround({c, place, L, span}: {c: Ctx; place: Place; L: number; span: number}) {
  const g = c.ground;
  const u = c.u;
  const gid = `kg-${c.id}`;
  const floor = c.def.floor;
  const water = place === 'lake';
  return (
    <g>
      <defs>
        <linearGradient id={gid} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={mix(floor, '#ffffff', water ? 0.12 : 0.18)} />
          <stop offset="1" stopColor={shade(floor, -0.22)} />
        </linearGradient>
      </defs>
      <rect x={L} y={g} width={span} height={c.H - g + 10} fill={`url(#${gid})`} />
      {water
        ? Array.from({length: 22}).map((_, k) => {
            const y = g + (k * k * 0.45 + 4) * u;
            const x = L + hash(k + 3) * span + Math.sin(c.t * 0.8 + k) * 12 * u;
            return <path key={k} d={`M${x - 30 * u},${y} q${15 * u},${-3 * u} ${30 * u},0 t${30 * u},0`} stroke="#9fd3ef" strokeWidth={u * 1.1} fill="none" opacity={0.45} />;
          })
        : Array.from({length: 46}).map((_, k) => {
            const x = L + hash(k + 21) * span;
            const y = g + (4 + hash(k + 41) ** 1.6 * 150) * u;
            const grassy = place === 'cricket_ground' || place === 'village' || place === 'park' || place === 'forest' || place === 'mountain';
            return grassy && k % 3 === 0 ? (
              <path key={k} d={`M${x},${y} l${-3 * u},${-7 * u} M${x},${y} l${0},${-9 * u} M${x},${y} l${3 * u},${-7 * u}`} stroke={shade(floor, place === 'cricket_ground' ? -0.25 : -0.3)} strokeWidth={u * 0.9} />
            ) : (
              <ellipse key={k} cx={x} cy={y} rx={(2 + hash(k) * 5) * u} ry={(1 + hash(k + 5)) * u} fill={shade(floor, -0.14)} opacity={0.55} />
            );
          })}
      {place === 'cricket_ground' && (
        <g>
          <path d={`M${c.W * 0.5 - 40 * u},${g + 6 * u} L${c.W * 0.5 + 40 * u},${g + 6 * u} L${c.W * 0.5 + 95 * u},${c.H + 10} L${c.W * 0.5 - 95 * u},${c.H + 10} Z`} fill="#d9c38f" />
          <line x1={c.W * 0.5 - 52 * u} y1={g + 40 * u} x2={c.W * 0.5 + 52 * u} y2={g + 40 * u} stroke="#ffffff" strokeWidth={u * 1.6} />
        </g>
      )}
      {place === 'palace' && (
        <g>
          <path d={`M${c.W * 0.5 - 60 * u},${g} L${c.W * 0.5 + 60 * u},${g} L${c.W * 0.5 + 140 * u},${c.H + 10} L${c.W * 0.5 - 140 * u},${c.H + 10} Z`} fill="#c1121f" />
          <path d={`M${c.W * 0.5 - 52 * u},${g} L${c.W * 0.5 - 122 * u},${c.H + 10} M${c.W * 0.5 + 52 * u},${g} L${c.W * 0.5 + 122 * u},${c.H + 10}`} stroke="#f4c430" strokeWidth={u * 2.4} />
        </g>
      )}
      {place === 'village' && (
        <path d={`M${L},${g + 50 * u} Q${c.W * 0.5},${g + 20 * u} ${L + span},${g + 60 * u} L${L + span},${g + 80 * u} Q${c.W * 0.5},${g + 44 * u} ${L},${g + 72 * u} Z`} fill={shade(floor, 0.1)} opacity={0.6} />
      )}
      {/* soft light from the sun's side */}
      <rect x={L} y={g} width={span} height={c.H - g + 10} fill="#ffffff" opacity={0.05} />
    </g>
  );
}

function KahaniSkyExtras({c}: {c: Ctx}) {
  const sky = SKIES[c.time];
  const gid = `ks-${c.id}`;
  if (!sky.sunUp) return null;
  const sx = c.W * 0.82;
  const sy = c.ground - c.u * 300;
  return (
    <g>
      <defs>
        <radialGradient id={gid}>
          <stop offset="0" stopColor="#fff6d0" stopOpacity={0.9} />
          <stop offset="1" stopColor="#fff6d0" stopOpacity={0} />
        </radialGradient>
      </defs>
      <circle cx={sx} cy={sy} r={c.u * 120} fill={`url(#${gid})`} />
      <circle cx={sx} cy={sy} r={c.u * 22} fill="#fff3c4" />
    </g>
  );
}

export const Set2D: React.FC<{place: Place; time: TimeOfDay; W: number; H: number; ground: number; u: number; t: number; art: Art; id: string; props?: Prop[]}> = (p) => {
  const base = PLACES[p.place] ?? PLACES.living_room;
  // a story can swap a set piece: the mountain with the path cut through it
  const def = p.props?.some((q) => q.id === 'pass') ? {...base, items: base.items.map((it) => (it.thing === 'cliff' ? {...it, thing: 'pass' as const} : it))} : base;
  const kahani = p.art === 'kahani';
  const toon = p.art === 'toon';
  const c: Ctx = {...p, def, ink: p.art === 'anime' ? 'rgba(40,30,70,0.55)' : toon ? TOON_INK : kahani ? KAHANI_INK : INK, sw: p.art === 'anime' ? p.u * 0.5 : toon ? p.u * 1.45 : kahani ? p.u * 0.95 : p.u * 1.1};
  const sky = SKIES[p.time];
  const L = -0.4 * p.W;
  const span = p.W * 1.8;
  const wallTint = mix(def.wall, sky.tint === '#ffffff' ? def.wall : sky.tint, 0.18);
  return (
    <g>
      {def.indoor ? (
        <>
          <rect x={L} y={-p.H * 0.2} width={span} height={p.ground + p.H * 0.2} fill={wallTint} />
          {kahani ? (
            <>
              {/* plaster wall: soft blotches, a painted dado band, a skirting, a lit floor */}
              {Array.from({length: 30}).map((_, k) => (
                <ellipse key={k} cx={L + hash(k + 5) * span} cy={-p.H * 0.1 + hash(k + 17) * (p.ground + p.H * 0.1)} rx={p.u * (20 + hash(k) * 40)} ry={p.u * (8 + hash(k + 2) * 16)} fill={def.wall2} opacity={0.18} />
              ))}
              {p.place !== 'palace' && (
                <>
                  <rect x={L} y={p.ground - p.u * 44} width={span} height={p.u * 44} fill={shade(def.wall2, -0.05)} />
                  <rect x={L} y={p.ground - p.u * 46} width={span} height={p.u * 4} fill={def.accent} stroke={KAHANI_INK} strokeWidth={c.sw * 0.6} />
                </>
              )}
              <rect x={L} y={p.ground - p.u * 6} width={span} height={p.u * 6} fill={shade(def.floor, -0.3)} />
              <KahaniGround c={c} place={p.place} L={L} span={span} />
              {Array.from({length: 7}).map((_, i) => (
                <line key={i} x1={L} y1={p.ground + p.u * (10 + i * i * 4.5)} x2={L + span} y2={p.ground + p.u * (10 + i * i * 4.5)} stroke={shade(def.floor, -0.1)} strokeWidth={p.u * 0.7} opacity={0.6} />
              ))}
            </>
          ) : toon ? (
            <>
              {/* retro wallpaper: rows of little diamonds and boomerang ticks, a dado rail, a dark skirting board */}
              {Array.from({length: 14}).map((_, r) =>
                Array.from({length: 22}).map((_, k) => {
                  const x = L + (k + (r % 2) * 0.5) * (span / 22);
                  const y = -p.H * 0.18 + r * p.u * 16;
                  if (y > p.ground - p.u * 50) return null;
                  const q = p.u * 2.2;
                  return (r + k) % 3 ? (
                    <path key={`${r}-${k}`} d={`M${x},${y - q} L${x + q},${y} L${x},${y + q} L${x - q},${y} Z`} fill={def.wall2} opacity={0.75} />
                  ) : (
                    <path key={`${r}-${k}`} d={`M${x - q * 1.4},${y + q * 0.6} Q${x},${y - q * 1.4} ${x + q * 1.4},${y + q * 0.6}`} stroke={shade(def.wall2, -0.12)} strokeWidth={p.u * 0.8} fill="none" opacity={0.6} />
                  );
                }),
              )}
              <rect x={L} y={p.ground - p.u * 46} width={span} height={p.u * 46} fill={shade(def.wall2, -0.04)} />
              <line x1={L} y1={p.ground - p.u * 46} x2={L + span} y2={p.ground - p.u * 46} stroke={TOON_INK} strokeWidth={p.u * 1.2} />
              <rect x={L} y={p.ground - p.u * 7} width={span} height={p.u * 7} fill={shade(def.floor, -0.35)} stroke={TOON_INK} strokeWidth={p.u * 1.2} />
              <rect x={L} y={p.ground} width={span} height={p.H - p.ground + 10} fill={def.floor} />
              {Array.from({length: 9}).map((_, i) => (
                <line key={i} x1={L} y1={p.ground + p.u * (8 + i * i * 4)} x2={L + span} y2={p.ground + p.u * (8 + i * i * 4)} stroke={shade(def.floor, -0.14)} strokeWidth={p.u * 0.9} />
              ))}
            </>
          ) : (
            <>
              {/* wallpaper stripes */}
              {Array.from({length: 26}).map((_, i) => (
                <rect key={i} x={L + i * span / 26} y={-p.H * 0.2} width={span / 52} height={p.ground + p.H * 0.2} fill={def.wall2} opacity={0.35} />
              ))}
              <rect x={L} y={p.ground - p.u * 6} width={span} height={p.u * 6} fill={shade(def.floor, 0.4)} />
              <rect x={L} y={p.ground} width={span} height={p.H - p.ground + 10} fill={def.floor} />
              {Array.from({length: 18}).map((_, i) => (
                <line key={i} x1={L + i * span / 18} y1={p.ground} x2={L + i * span / 18 + (i - 9) * p.u * 6} y2={p.H} stroke={shade(def.floor, -0.12)} strokeWidth={p.u * 0.6} />
              ))}
            </>
          )}
        </>
      ) : (
        <>
          <SkyFill c={c} top={p.ground} />
          {p.art === 'anime' && sky.sunUp && <Clouds c={c} y={p.ground * 0.25} n={6} />}
          {kahani && <KahaniSkyExtras c={c} />}
          {kahani && sky.sunUp && <Clouds c={{...c, art: 'anime'}} y={p.ground * 0.22} n={5} />}
          {p.place !== 'mind_space' && (
            <>
              <path d={`M${L},${p.ground - p.u * 40} Q${p.W * 0.2},${p.ground - p.u * 85} ${p.W * 0.55},${p.ground - p.u * 45} T${L + span},${p.ground - p.u * 50} V${p.ground} H${L} Z`} fill={mix(def.wall, sky.top, kahani ? 0.5 : 0.35)} stroke={toon ? TOON_INK : 'none'} strokeWidth={c.sw} />
              <path d={`M${L},${p.ground - p.u * 18} Q${p.W * 0.35},${p.ground - p.u * 50} ${p.W * 0.8},${p.ground - p.u * 22} T${L + span},${p.ground - p.u * 20} V${p.ground} H${L} Z`} fill={mix(def.wall2, sky.top, 0.15)} stroke={toon ? TOON_INK : 'none'} strokeWidth={c.sw} />
            </>
          )}
          {kahani ? <KahaniGround c={c} place={p.place} L={L} span={span} /> : <rect x={L} y={p.ground} width={span} height={p.H - p.ground + 10} fill={def.floor} />}
          {toon && <line x1={L} y1={p.ground} x2={L + span} y2={p.ground} stroke={TOON_INK} strokeWidth={c.sw} />}
          {p.place === 'city_street' || p.place === 'bus_stop' ? (
            <>
              <rect x={L} y={p.ground} width={span} height={p.u * 10} fill="#b9bcc2" />
              {Array.from({length: 12}).map((_, i) => (
                <rect key={i} x={L + i * span / 12} y={p.ground + p.u * 30} width={p.u * 26} height={p.u * 3} fill="#f2f2f2" opacity={0.8} />
              ))}
            </>
          ) : null}
          {p.place === 'mind_space' &&
            Array.from({length: 7}).map((_, i) => (
              <circle key={i} cx={p.W / 2} cy={p.ground} r={p.u * (30 + i * 28 + ((p.t * 12) % 28))} fill="none" stroke={def.accent} strokeOpacity={0.12} strokeWidth={p.u * 1.5} />
            ))}
        </>
      )}
      {def.items.filter((it) => it.back).map((it, i) => (
        <g key={i}>{drawItem(c, it, i)}</g>
      ))}
      {/* time-of-day light */}
      {p.time !== 'day' && <rect x={L} y={-p.H * 0.2} width={span} height={p.H * 1.4} fill={sky.tint} opacity={0.12} style={{mixBlendMode: 'multiply'}} />}
      {p.time === 'night' && <rect x={L} y={-p.H * 0.2} width={span} height={p.H * 1.4} fill="#141b45" opacity={def.indoor ? 0.22 : 0.18} />}
    </g>
  );
};

/** a seat under a sitting actor when the set has none nearby */
export const Seat: React.FC<{x: number; ground: number; u: number; color: string; art: Art}> = ({x, ground, u, color, art}) => (
  <g stroke={art === 'anime' ? 'none' : art === 'toon' ? TOON_INK : art === 'kahani' ? KAHANI_INK : INK} strokeWidth={u * (art === 'toon' ? 1.45 : art === 'kahani' ? 0.95 : 1.1)}>
    <rect x={x - u * 20} y={ground - u * 32} width={u * 40} height={u * 10} fill={color} rx={u * 4} />
    <rect x={x - u * 16} y={ground - u * 22} width={u * 4} height={u * 22} fill="#5a4636" />
    <rect x={x + u * 12} y={ground - u * 22} width={u * 4} height={u * 22} fill="#5a4636" />
  </g>
);
