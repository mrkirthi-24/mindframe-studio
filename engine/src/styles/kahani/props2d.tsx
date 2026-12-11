// Story props for the 2D styles: the objects a story needs on screen (a coin on the stumps, a bundle of newspapers,
// a rocket that lifts off, a pot hung far above a tiny fire). x is on the same story band as the cast (0..1), so a
// prop at the actor's x stands at their feet. Sky props (birds, airplane, stars) fly above the set.
import React from 'react';
import type {Prop} from '../../core/types';
import {bandX} from '../../core/world';
import {clamp, hash, smooth} from '../../core/util';

type PCtx = {W: number; H: number; ground: number; u: number; t: number; tb: number; dur: number; ink: string; sw: number; vertical: boolean; night: boolean};

const sh = (c: PCtx, x: number, w: number) => <ellipse cx={x} cy={c.ground + c.u * 1.5} rx={w} ry={c.u * 3.5} fill="#000" opacity={0.18} />;

function coin(c: PCtx, x: number, y: number, u: number, label?: string) {
  const spin = Math.cos(c.t * 3.2);
  const rx = 11 * u * Math.max(0.18, Math.abs(spin));
  return (
    <g stroke={c.ink} strokeWidth={c.sw * 0.8}>
      <circle cx={x} cy={y} r={20 * u} fill="#ffe680" opacity={0.25 + 0.15 * Math.sin(c.t * 5)} stroke="none" />
      <ellipse cx={x} cy={y} rx={rx} ry={11 * u} fill={spin > 0 ? '#f4c430' : '#d9a514'} />
      {Math.abs(spin) > 0.45 && (
        <text x={x} y={y + 4.5 * u} fontSize={12 * u} textAnchor="middle" fill="#7a5400" stroke="none" fontWeight={900} fontFamily="Nunito, sans-serif">
          {label ?? '₹1'}
        </text>
      )}
      {[0, 1, 2].map((k) => {
        const a = c.t * 2 + k * 2.1;
        return <path key={k} d={`M${x + Math.cos(a) * 18 * u},${y + Math.sin(a) * 14 * u} l${2 * u},${-4 * u} l${2 * u},${4 * u} l${-2 * u},${4 * u} Z`} fill="#fff6c8" stroke="none" />;
      })}
    </g>
  );
}

function stumps(c: PCtx, x: number, u: number) {
  const g = c.ground;
  return (
    <g stroke={c.ink} strokeWidth={c.sw * 0.8}>
      {sh(c, x, 14 * u)}
      {[-7, 0, 7].map((dx) => (
        <rect key={dx} x={x + dx * u - 2 * u} y={g - 46 * u} width={4 * u} height={46 * u} rx={1.5 * u} fill="#f1dcb0" />
      ))}
      <rect x={x - 9.5 * u} y={g - 48.5 * u} width={9 * u} height={2.6 * u} rx={1 * u} fill="#e0c48c" />
      <rect x={x + 0.5 * u} y={g - 48.5 * u} width={9 * u} height={2.6 * u} rx={1 * u} fill="#e0c48c" />
    </g>
  );
}

function bat(c: PCtx, x: number, u: number) {
  const g = c.ground;
  return (
    <g stroke={c.ink} strokeWidth={c.sw * 0.8} transform={`rotate(-14 ${x} ${g})`}>
      {sh(c, x, 8 * u)}
      <rect x={x - 5 * u} y={g - 40 * u} width={10 * u} height={40 * u} rx={3 * u} fill="#f0d7a1" />
      <rect x={x - 1.8 * u} y={g - 58 * u} width={3.6 * u} height={19 * u} fill="#2b2d42" />
    </g>
  );
}

function ball(c: PCtx, x: number, u: number) {
  const y = c.ground - 4 * u;
  return (
    <g stroke={c.ink} strokeWidth={c.sw * 0.7}>
      <circle cx={x} cy={y} r={4 * u} fill="#c1121f" />
      <path d={`M${x - 3 * u},${y - 2 * u} Q${x},${y} ${x - 3 * u},${y + 2.4 * u}`} fill="none" stroke="#fff" strokeWidth={c.sw * 0.4} />
    </g>
  );
}

function newspapers(c: PCtx, x: number, u: number) {
  const g = c.ground;
  return (
    <g stroke={c.ink} strokeWidth={c.sw * 0.7}>
      {sh(c, x, 24 * u)}
      {[0, 1, 2, 3, 4].map((k) => (
        <g key={k}>
          <rect x={x - 20 * u + (k % 2) * 2 * u} y={g - (k + 1) * 6 * u} width={40 * u} height={6 * u} fill={k % 2 ? '#f3efe4' : '#e6e0d0'} />
          <line x1={x - 14 * u} y1={g - (k + 0.5) * 6 * u} x2={x + 10 * u} y2={g - (k + 0.5) * 6 * u} stroke="#8d99ae" strokeWidth={c.sw * 0.4} />
        </g>
      ))}
      <rect x={x - 2 * u} y={g - 31 * u} width={4 * u} height={31 * u} fill="#c9a16a" />
      <rect x={x - 22 * u} y={g - 18 * u} width={44 * u} height={3 * u} fill="#c9a16a" stroke="none" />
    </g>
  );
}

function birds(c: PCtx, x: number, u: number) {
  return (
    <g stroke={c.ink} strokeWidth={c.sw * 0.9} fill="none" strokeLinecap="round">
      {Array.from({length: 7}).map((_, k) => {
        const bx = ((x + (hash(k) - 0.5) * 300 * u + c.tb * (40 + k * 6) * u) % (c.W * 1.6)) - 0.2 * c.W;
        const by = c.ground - (230 + hash(k + 5) * 120) * u + Math.sin(c.t * 2 + k) * 6 * u;
        const flap = Math.sin(c.t * 10 + k * 1.3) * 5 * u;
        const s = (0.8 + hash(k + 9) * 0.5) * u;
        return <path key={k} d={`M${bx - 10 * s},${by - flap / u * s} Q${bx - 4 * s},${by - 6 * s} ${bx},${by} Q${bx + 4 * s},${by - 6 * s} ${bx + 10 * s},${by - flap / u * s}`} stroke="#2b2d42" />;
      })}
    </g>
  );
}

function rocket(c: PCtx, x: number, u: number, launch: boolean) {
  const g = c.ground;
  const k = launch ? smooth(c.tb, 0.8, Math.max(1.6, c.dur)) : 0;
  const lift = k * k * 700 * u;
  const y = g - lift;
  const shake = launch && c.tb > 0.4 ? Math.sin(c.t * 60) * 1.2 * u : 0;
  const flame = launch ? 1 + 0.25 * Math.sin(c.t * 40) : 0;
  return (
    <g stroke={c.ink} strokeWidth={c.sw * 0.9} strokeLinejoin="round" transform={`translate(${shake} 0)`}>
      {launch && c.tb > 0.3 &&
        Array.from({length: 9}).map((_, i) => (
          <circle key={i} cx={x + (hash(i) - 0.5) * 90 * u} cy={g - hash(i + 3) * 30 * u} r={(16 + hash(i + 7) * 18) * u * (0.6 + k)} fill="#e9ecef" opacity={0.85 - k * 0.4} stroke="none" />
        ))}
      {launch && <path d={`M${x - 9 * u},${y - 4 * u} Q${x},${y + 60 * u * flame} ${x + 9 * u},${y - 4 * u} Z`} fill="#ffb703" stroke="none" />}
      {launch && <path d={`M${x - 5 * u},${y - 4 * u} Q${x},${y + 30 * u * flame} ${x + 5 * u},${y - 4 * u} Z`} fill="#fff3b0" stroke="none" />}
      <path d={`M${x - 14 * u},${y - 6 * u} L${x - 26 * u},${y} L${x - 14 * u},${y - 34 * u} Z`} fill="#d62828" />
      <path d={`M${x + 14 * u},${y - 6 * u} L${x + 26 * u},${y} L${x + 14 * u},${y - 34 * u} Z`} fill="#d62828" />
      <rect x={x - 14 * u} y={y - 150 * u} width={28 * u} height={146 * u} fill="#f8f9fa" />
      <path d={`M${x - 14 * u},${y - 150 * u} Q${x},${y - 200 * u} ${x + 14 * u},${y - 150 * u} Z`} fill="#d62828" />
      <rect x={x - 14 * u} y={y - 60 * u} width={28 * u} height={8 * u} fill="#ff9933" />
      <rect x={x - 14 * u} y={y - 52 * u} width={28 * u} height={8 * u} fill="#ffffff" />
      <rect x={x - 14 * u} y={y - 44 * u} width={28 * u} height={8 * u} fill="#138808" />
      <circle cx={x} cy={y - 110 * u} r={6 * u} fill="#8ecae6" />
    </g>
  );
}

function airplane(c: PCtx, x: number, u: number) {
  const px = x + (c.tb - 1.5) * 60 * u;
  const py = c.ground - 300 * u - c.tb * 8 * u;
  return (
    <g stroke={c.ink} strokeWidth={c.sw * 0.8} strokeLinejoin="round">
      <path d={`M${px - 40 * u},${py} Q${px - 40 * u},${py - 8 * u} ${px - 30 * u},${py - 8 * u} L${px + 30 * u},${py - 8 * u} Q${px + 44 * u},${py - 4 * u} ${px + 30 * u},${py + 2 * u} L${px - 30 * u},${py + 2 * u} Z`} fill="#f1f3f5" />
      <path d={`M${px - 4 * u},${py - 4 * u} L${px - 18 * u},${py + 22 * u} L${px - 8 * u},${py + 22 * u} L${px + 10 * u},${py - 2 * u} Z`} fill="#adb5bd" />
      <path d={`M${px - 34 * u},${py - 6 * u} L${px - 42 * u},${py - 22 * u} L${px - 34 * u},${py - 22 * u} L${px - 24 * u},${py - 8 * u} Z`} fill="#3f88c5" />
      {[0, 1, 2, 3].map((k) => (
        <circle key={k} cx={px + (k * 10 - 8) * u} cy={py - 3.5 * u} r={2 * u} fill="#8ecae6" strokeWidth={c.sw * 0.4} />
      ))}
    </g>
  );
}

function rocks(c: PCtx, x: number, u: number, label?: string) {
  const g = c.ground;
  const hit = Math.max(0, Math.sin(c.t * 7)) ** 8;
  return (
    <g stroke={c.ink} strokeWidth={c.sw * 0.8} strokeLinejoin="round">
      {sh(c, x, 40 * u)}
      <path d={`M${x - 40 * u},${g} L${x - 34 * u},${g - 34 * u} L${x - 12 * u},${g - 52 * u} L${x + 16 * u},${g - 46 * u} L${x + 36 * u},${g - 22 * u} L${x + 40 * u},${g} Z`} fill="#8d7b6c" />
      <path d={`M${x - 12 * u},${g - 52 * u} L${x - 4 * u},${g - 30 * u} L${x + 8 * u},${g - 24 * u} M${x - 4 * u},${g - 30 * u} L${x - 16 * u},${g - 14 * u}`} fill="none" stroke="#4a3f36" />
      <path d={`M${x + 30 * u},${g} L${x + 34 * u},${g - 12 * u} L${x + 48 * u},${g - 10 * u} L${x + 52 * u},${g} Z`} fill="#a08f80" />
      {label !== 'still' &&
        Array.from({length: 6}).map((_, k) => (
          <circle key={k} cx={x - 30 * u + hash(k) * 20 * u - hit * k * 3 * u} cy={g - 30 * u - hit * hash(k + 4) * 30 * u} r={(2 + hash(k + 2) * 3) * u * hit} fill="#d6c7b5" stroke="none" />
        ))}
    </g>
  );
}

function hammer(c: PCtx, x: number, u: number) {
  const g = c.ground;
  return (
    <g stroke={c.ink} strokeWidth={c.sw * 0.8} transform={`rotate(-20 ${x} ${g})`}>
      <rect x={x - 2 * u} y={g - 30 * u} width={4 * u} height={30 * u} fill="#8b5a36" />
      <rect x={x - 10 * u} y={g - 36 * u} width={20 * u} height={8 * u} rx={1.5 * u} fill="#6c757d" />
    </g>
  );
}

function potFire(c: PCtx, x: number, u: number) {
  const g = c.ground;
  const potY = g - 205 * u;
  const sway = Math.sin(c.t * 1.3) * 3;
  const f = 1 + 0.25 * Math.sin(c.t * 18);
  return (
    <g stroke={c.ink} strokeWidth={c.sw * 0.8} strokeLinejoin="round">
      {sh(c, x + 30 * u, 30 * u)}
      {/* a tall bamboo pole with a hook, the pot hung at the very top */}
      <rect x={x + 26 * u} y={g - 250 * u} width={6 * u} height={250 * u} fill="#c9a227" />
      {[60, 120, 180].map((k) => (
        <line key={k} x1={x + 26 * u} y1={g - k * u} x2={x + 32 * u} y2={g - k * u} stroke="#7f6a1a" />
      ))}
      <rect x={x - 10 * u} y={g - 250 * u} width={42 * u} height={5 * u} fill="#c9a227" />
      <g transform={`rotate(${sway} ${x} ${g - 245 * u})`}>
        <line x1={x} y1={g - 245 * u} x2={x} y2={potY - 18 * u} stroke="#5a3a26" />
        <path d={`M${x - 16 * u},${potY - 16 * u} L${x + 16 * u},${potY - 16 * u} Q${x + 22 * u},${potY + 14 * u} ${x},${potY + 16 * u} Q${x - 22 * u},${potY + 14 * u} ${x - 16 * u},${potY - 16 * u} Z`} fill="#8d5524" />
        <rect x={x - 18 * u} y={potY - 20 * u} width={36 * u} height={5 * u} rx={2 * u} fill="#a0632c" />
      </g>
      {/* the tiny fire far below */}
      <g>
        {[-6, 0, 6].map((dx) => (
          <rect key={dx} x={x + dx * u - 6 * u} y={g - 4 * u} width={12 * u} height={3 * u} rx={1 * u} fill="#6f4518" transform={`rotate(${dx * 3} ${x} ${g})`} />
        ))}
        <path d={`M${x - 5 * u},${g - 4 * u} Q${x - 4 * u},${g - 14 * u * f} ${x},${g - 18 * u * f} Q${x + 4 * u},${g - 12 * u * f} ${x + 5 * u},${g - 4 * u} Z`} fill="#f77f00" />
        <path d={`M${x - 2.5 * u},${g - 4 * u} Q${x},${g - 11 * u * f} ${x + 2.5 * u},${g - 4 * u} Z`} fill="#ffd166" stroke="none" />
      </g>
    </g>
  );
}

function diya(c: PCtx, x: number, y: number, u: number) {
  const f = 1 + 0.2 * Math.sin(c.t * 16);
  return (
    <g stroke={c.ink} strokeWidth={c.sw * 0.7}>
      <circle cx={x} cy={y - 10 * u} r={18 * u * f} fill="#ffcf5a" opacity={0.25} stroke="none" />
      <path d={`M${x - 10 * u},${y - 4 * u} Q${x},${y + 6 * u} ${x + 10 * u},${y - 4 * u} Z`} fill="#b5651d" />
      <path d={`M${x},${y - 18 * u * f} Q${x + 4 * u},${y - 9 * u} ${x},${y - 5 * u} Q${x - 4 * u},${y - 9 * u} ${x},${y - 18 * u * f} Z`} fill="#ffb703" />
    </g>
  );
}

function chest(c: PCtx, x: number, u: number, open: boolean) {
  const g = c.ground;
  return (
    <g stroke={c.ink} strokeWidth={c.sw * 0.8} strokeLinejoin="round">
      {sh(c, x, 28 * u)}
      <rect x={x - 24 * u} y={g - 26 * u} width={48 * u} height={26 * u} fill="#8b5a2b" />
      {open ? (
        <>
          {Array.from({length: 6}).map((_, k) => (
            <circle key={k} cx={x - 16 * u + k * 6.5 * u} cy={g - 27 * u - (k % 2) * 3 * u} r={5 * u} fill="#9e9e9e" />
          ))}
          <path d={`M${x - 24 * u},${g - 26 * u} L${x - 28 * u},${g - 50 * u} L${x + 20 * u},${g - 50 * u} L${x + 24 * u},${g - 26 * u} Z`} fill="#a0693a" />
        </>
      ) : (
        <path d={`M${x - 24 * u},${g - 26 * u} Q${x},${g - 42 * u} ${x + 24 * u},${g - 26 * u} Z`} fill="#a0693a" />
      )}
      {[-14, 14].map((dx) => (
        <rect key={dx} x={x + dx * u - 2 * u} y={g - 26 * u} width={4 * u} height={26 * u} fill="#d4a017" />
      ))}
      <rect x={x - 3.5 * u} y={g - 20 * u} width={7 * u} height={7 * u} fill="#d4a017" />
    </g>
  );
}

function bucket(c: PCtx, x: number, u: number) {
  const g = c.ground;
  const drop = (c.t * 1.6) % 1;
  return (
    <g stroke={c.ink} strokeWidth={c.sw * 0.8}>
      {sh(c, x, 14 * u)}
      <path d={`M${x - 11 * u},${g - 22 * u} L${x + 11 * u},${g - 22 * u} L${x + 8 * u},${g} L${x - 8 * u},${g} Z`} fill="#adb5bd" />
      <ellipse cx={x} cy={g - 22 * u} rx={11 * u} ry={3 * u} fill="#4ea8de" />
      <path d={`M${x - 10 * u},${g - 22 * u} Q${x},${g - 38 * u} ${x + 10 * u},${g - 22 * u}`} fill="none" />
      <path d={`M${x + 12 * u},${g - 20 * u + drop * 18 * u} q${2 * u},${3 * u} 0,${4 * u} q${-2 * u},${-1 * u} 0,${-4 * u}`} fill="#4ea8de" opacity={1 - drop} />
    </g>
  );
}

function books(c: PCtx, x: number, u: number) {
  const g = c.ground;
  const cols = ['#d62828', '#3f88c5', '#2a9d8f', '#f4a261'];
  return (
    <g stroke={c.ink} strokeWidth={c.sw * 0.7}>
      {sh(c, x, 20 * u)}
      {cols.map((col, k) => (
        <rect key={k} x={x - 16 * u + (k % 2) * 3 * u} y={g - (k + 1) * 7 * u} width={32 * u} height={7 * u} rx={1 * u} fill={col} />
      ))}
    </g>
  );
}

function trophy(c: PCtx, x: number, u: number) {
  const g = c.ground;
  return (
    <g stroke={c.ink} strokeWidth={c.sw * 0.8}>
      <circle cx={x} cy={g - 34 * u} r={26 * u} fill="#ffe680" opacity={0.25 + 0.1 * Math.sin(c.t * 4)} stroke="none" />
      <rect x={x - 12 * u} y={g - 8 * u} width={24 * u} height={8 * u} fill="#6c4f1d" />
      <rect x={x - 3 * u} y={g - 22 * u} width={6 * u} height={14 * u} fill="#e9c46a" />
      <path d={`M${x - 16 * u},${g - 50 * u} L${x + 16 * u},${g - 50 * u} Q${x + 16 * u},${g - 22 * u} ${x},${g - 22 * u} Q${x - 16 * u},${g - 22 * u} ${x - 16 * u},${g - 50 * u} Z`} fill="#f4c430" />
      <path d={`M${x - 16 * u},${g - 46 * u} q${-10 * u},${2 * u} ${-4 * u},${14 * u} M${x + 16 * u},${g - 46 * u} q${10 * u},${2 * u} ${4 * u},${14 * u}`} fill="none" />
    </g>
  );
}

function crowd(c: PCtx, u: number) {
  const n = 16;
  const y0 = c.H + 6 * u;
  return (
    <g stroke={c.ink} strokeWidth={c.sw * 0.7}>
      {Array.from({length: n}).map((_, k) => {
        const x = -0.1 * c.W + (k / (n - 1)) * 1.2 * c.W;
        const jump = Math.max(0, Math.sin(c.t * 6 + k * 1.7)) * 6 * u;
        const col = ['#e76f51', '#2a9d8f', '#e9c46a', '#264653', '#f4a261', '#8ecae6'][k % 6];
        const skin = ['#c68b62', '#a66e4a', '#e0ac84', '#7d4f33'][k % 4];
        const y = y0 - (k % 2 ? 40 : 30) * u - jump;
        return (
          <g key={k}>
            <path d={`M${x - 18 * u},${y0} L${x - 14 * u},${y + 14 * u} Q${x},${y + 6 * u} ${x + 14 * u},${y + 14 * u} L${x + 18 * u},${y0} Z`} fill={col} />
            <circle cx={x} cy={y} r={11 * u} fill={skin} />
            <path d={`M${x - 11 * u},${y - 2 * u} Q${x},${y - 18 * u} ${x + 11 * u},${y - 2 * u} Z`} fill="#1f1a24" />
            {k % 3 === 0 && <line x1={x + 12 * u} y1={y + 12 * u} x2={x + 22 * u} y2={y - 12 * u - jump} strokeWidth={c.sw * 1.6} />}
          </g>
        );
      })}
    </g>
  );
}

function plants(c: PCtx, x: number, u: number, wet: boolean) {
  const g = c.ground;
  return (
    <g stroke={c.ink} strokeWidth={c.sw * 0.7}>
      <rect x={x - 70 * u} y={g - 4 * u} width={140 * u} height={10 * u} rx={4 * u} fill={wet ? '#5c4033' : '#9c7a5b'} />
      {Array.from({length: 7}).map((_, k) => {
        const px = x - 60 * u + k * 20 * u;
        const sway = Math.sin(c.t * 2 + k) * 2;
        const h = (wet ? 34 : 24) * u;
        return (
          <g key={k} transform={`rotate(${sway} ${px} ${g})`}>
            <line x1={px} y1={g} x2={px} y2={g - h} stroke="#2d6a4f" />
            <ellipse cx={px - 6 * u} cy={g - h * 0.6} rx={7 * u} ry={3.5 * u} fill={wet ? '#52b788' : '#95a35a'} transform={`rotate(-30 ${px - 6 * u} ${g - h * 0.6})`} />
            <ellipse cx={px + 6 * u} cy={g - h * 0.8} rx={7 * u} ry={3.5 * u} fill={wet ? '#40916c' : '#8a9550'} transform={`rotate(30 ${px + 6 * u} ${g - h * 0.8})`} />
            {wet && k % 2 === 0 && <circle cx={px} cy={g - h - 4 * u} r={5 * u} fill={['#ff595e', '#ffca3a', '#ff924c'][k % 3]} />}
          </g>
        );
      })}
    </g>
  );
}

function stars(c: PCtx) {
  return (
    <g>
      {Array.from({length: 18}).map((_, k) => {
        const x = hash(k + 70) * c.W;
        const y = c.ground - (160 + hash(k + 90) * 300) * c.u;
        const r = c.u * (2.5 + hash(k) * 2.5) * (0.6 + 0.4 * Math.abs(Math.sin(c.t * 2 + k)));
        return <path key={k} d={`M${x},${y - r * 2} L${x + r * 0.5},${y - r * 0.5} L${x + r * 2},${y} L${x + r * 0.5},${y + r * 0.5} L${x},${y + r * 2} L${x - r * 0.5},${y + r * 0.5} L${x - r * 2},${y} L${x - r * 0.5},${y - r * 0.5} Z`} fill="#fff3b0" />;
      })}
    </g>
  );
}

function chalkLine(c: PCtx, x: number, u: number, two: boolean) {
  // a chalk line on the floor; with 'two' a longer one is drawn under it while the beat plays
  const y = c.ground + 10 * u;
  const grow = Math.min(1, Math.max(0, (c.tb - 0.6) / 1.4));
  return (
    <g stroke="#ffffff" strokeLinecap="round" opacity={0.92}>
      <line x1={x - 60 * u} y1={y} x2={x + 60 * u} y2={y} strokeWidth={5 * u} />
      {two && <line x1={x - 110 * u} y1={y + 14 * u} x2={x - 110 * u + 220 * u * grow} y2={y + 14 * u} strokeWidth={5 * u} />}
    </g>
  );
}

function camel(c: PCtx, x0: number, u: number) {
  const x = x0 + c.tb * 14 * u; // ambles to the right
  const g = c.ground;
  const sw = (k: number) => Math.sin(c.t * 5 + k * Math.PI) * 7 * u;
  const fur = '#b9844f';
  return (
    <g stroke={c.ink} strokeWidth={c.sw * 0.9} strokeLinecap="round">
      <ellipse cx={x} cy={g + 2 * u} rx={46 * u} ry={5 * u} fill="rgba(0,0,0,0.12)" stroke="none" />
      {[-30, -18, 22, 34].map((lx, k) => (
        <line key={k} x1={x + lx * u} y1={g - 72 * u} x2={x + lx * u + sw(k)} y2={g} strokeWidth={6 * u} stroke={k % 2 ? fur : '#9c6b3c'} />
      ))}
      <path d={`M${x - 46 * u},${g - 92 * u} q${-12 * u},${8 * u} ${-8 * u},${28 * u}`} fill="none" />
      <ellipse cx={x} cy={g - 88 * u} rx={48 * u} ry={22 * u} fill={fur} />
      <ellipse cx={x - 6 * u} cy={g - 108 * u} rx={22 * u} ry={18 * u} fill={fur} />
      <path d={`M${x + 34 * u},${g - 100 * u} C${x + 62 * u},${g - 96 * u} ${x + 44 * u},${g - 140 * u} ${x + 66 * u},${g - 150 * u}`} fill="none" stroke={c.ink} strokeWidth={14 * u} />
      <path d={`M${x + 34 * u},${g - 100 * u} C${x + 62 * u},${g - 96 * u} ${x + 44 * u},${g - 140 * u} ${x + 66 * u},${g - 150 * u}`} fill="none" stroke={fur} strokeWidth={11 * u} />
      <ellipse cx={x + 76 * u} cy={g - 150 * u} rx={15 * u} ry={8 * u} fill={fur} />
      <circle cx={x + 76 * u} cy={g - 153 * u} r={1.6 * u} fill={c.ink} stroke="none" />
      <path d={`M${x + 64 * u},${g - 157 * u} l${-3 * u},${-6 * u}`} fill="none" />
    </g>
  );
}

function cart(c: PCtx, x: number, u: number) {
  const g = c.ground;
  return (
    <g stroke={c.ink} strokeWidth={c.sw * 0.8} strokeLinejoin="round">
      {sh(c, x, 50 * u)}
      <rect x={x - 50 * u} y={g - 40 * u} width={100 * u} height={10 * u} fill="#c1440e" />
      {Array.from({length: 11}).map((_, k) => (
        <circle key={k} cx={x - 42 * u + (k % 6) * 16 * u + (k >= 6 ? 8 * u : 0)} cy={g - (k >= 6 ? 54 : 45) * u} r={8 * u} fill={k % 4 ? '#70a83b' : '#f4a261'} />
      ))}
      <circle cx={x - 26 * u} cy={g - 13 * u} r={13 * u} fill="#2b2d42" />
      <circle cx={x - 26 * u} cy={g - 13 * u} r={5 * u} fill="#f4c430" />
      <circle cx={x + 26 * u} cy={g - 13 * u} r={13 * u} fill="#2b2d42" />
      <circle cx={x + 26 * u} cy={g - 13 * u} r={5 * u} fill="#f4c430" />
    </g>
  );
}

/** one diamond kite (two-colour sail, cross spars, a tail of little bows) centred at kx, ky */
function kiteSail(c: PCtx, kx: number, ky: number, s: number, tilt: number, a: string, b: string, k: number) {
  const tail = Array.from({length: 4}).map((_, j) => {
    const ty = ky + s * 1.2 + (j + 1) * s * 0.5;
    const tx = kx + Math.sin(c.t * 4 + j * 0.9 + k) * s * 0.22 * (j + 1) * 0.5;
    return {tx, ty};
  });
  return (
    <g transform={`rotate(${tilt} ${kx} ${ky})`} stroke={c.ink} strokeWidth={c.sw * 0.7} strokeLinejoin="round">
      <path d={`M${kx},${ky + s * 1.2} ${tail.map((p) => `L${p.tx},${p.ty}`).join(' ')}`} fill="none" strokeWidth={c.sw * 0.5} />
      {tail.slice(0, 3).map((p, j) => (
        <path key={j} d={`M${p.tx - s * 0.18},${p.ty - s * 0.12} L${p.tx + s * 0.18},${p.ty + s * 0.12} L${p.tx + s * 0.18},${p.ty - s * 0.12} L${p.tx - s * 0.18},${p.ty + s * 0.12} Z`} fill={j % 2 ? a : b} strokeWidth={c.sw * 0.45} />
      ))}
      <path d={`M${kx},${ky - s} L${kx - s * 0.8},${ky} L${kx},${ky + s * 1.2} Z`} fill={a} />
      <path d={`M${kx},${ky - s} L${kx + s * 0.8},${ky} L${kx},${ky + s * 1.2} Z`} fill={b} />
      <line x1={kx} y1={ky - s} x2={kx} y2={ky + s * 1.2} strokeWidth={c.sw * 0.5} />
      <path d={`M${kx - s * 0.8},${ky} Q${kx},${ky - s * 0.35} ${kx + s * 0.8},${ky}`} fill="none" strokeWidth={c.sw * 0.5} />
    </g>
  );
}

/** a kite flown from the hand of the actor standing at x; 'cut' = its string is cut and it drifts away up and off;
 * 'many' = a festival sky with more kites flying far off */
function kite(c: PCtx, x: number, u: number, label?: string) {
  const cut = label === 'cut';
  const hx = x + 16 * u;
  const hy = c.ground - 70 * u; // about a child's hand
  const kx = x + (cut ? 30 : 55) * u + Math.sin(c.t * 1.1) * 6 * u + (cut ? c.tb * 16 * u : 0);
  const ky = c.ground - 150 * u + Math.sin(c.t * 1.7) * 6 * u - (cut ? c.tb * 5 * u : 0);
  const tilt = Math.sin(c.t * 1.4) * 8 + (cut ? Math.sin(c.tb * 3) * 25 + c.tb * 12 : 0);
  const far = label === 'many'
    ? [0, 1, 2, 3].map((k) => {
        const fx = c.W * (0.1 + k * 0.27) + Math.sin(c.t * 0.6 + k * 2) * 12 * u;
        const fy = c.ground - (165 + hash(k + 3) * 40) * u + Math.sin(c.t * 1.3 + k) * 8 * u;
        const pal = [['#06d6a0', '#118ab2'], ['#ef476f', '#ffd166'], ['#8338ec', '#ff006e'], ['#fb5607', '#3a86ff']][k];
        return <g key={k}>{kiteSail(c, fx, fy, 11 * u, Math.sin(c.t * 1.2 + k) * 10, pal[0], pal[1], k)}</g>;
      })
    : null;
  return (
    <g>
      {far}
      {cut ? (
        <path d={`M${kx},${ky} q${-6 * u},${40 * u} ${4 * u},${80 * u} t${-4 * u},${50 * u}`} fill="none" stroke={c.ink} strokeWidth={c.sw * 0.45} />
      ) : (
        <path d={`M${hx},${hy} Q${(hx + kx) / 2 + 40 * u},${(hy + ky) / 2 + 70 * u} ${kx},${ky}`} fill="none" stroke={c.ink} strokeWidth={c.sw * 0.45} />
      )}
      {kiteSail(c, kx, ky, 20 * u, tilt, '#e63946', '#ffb703', 9)}
    </g>
  );
}

/** a big festival bonfire: a ring of stones, stacked logs, tall flickering flames, a warm glow and rising sparks */
function bonfire(c: PCtx, x: number, u0: number) {
  const u = u0 * 0.5; // about as tall as a child, so the cast can stand beside it
  const g = c.ground;
  const fl = (k: number) => 1 + 0.1 * Math.sin(c.t * (9 + k * 2.3) + k) + 0.05 * Math.sin(c.t * 23 + k * 4);
  const flame = (h: number, w: number, k: number) => {
    const H = h * fl(k);
    const sw = Math.sin(c.t * 3 + k) * 4 * u;
    return `M${x - w},${g - 14 * u} C${x - w * 1.25},${g - H * 0.45} ${x - w * 0.55},${g - H * 0.55} ${x - w * 0.5 + sw},${g - H * 0.78}
      C${x - w * 0.3 + sw},${g - H * 0.62} ${x - w * 0.15 + sw},${g - H * 0.86} ${x + sw},${g - H}
      C${x + w * 0.2 + sw},${g - H * 0.84} ${x + w * 0.35 + sw},${g - H * 0.62} ${x + w * 0.55 + sw},${g - H * 0.74}
      C${x + w * 0.6},${g - H * 0.5} ${x + w * 1.25},${g - H * 0.42} ${x + w},${g - 14 * u} Z`;
  };
  return (
    <g stroke={c.ink} strokeWidth={c.sw * 0.8} strokeLinejoin="round">
      <circle cx={x} cy={g - 60 * u} r={150 * u} fill="#ffb347" opacity={(c.night ? 0.14 : 0.08) * fl(1)} stroke="none" />
      <circle cx={x} cy={g - 55 * u} r={95 * u} fill="#ffd166" opacity={(c.night ? 0.2 : 0.1) * fl(2)} stroke="none" />
      {sh(c, x, 70 * u)}
      {[-62, -40, -16, 16, 40, 62].map((dx, k) => (
        <ellipse key={k} cx={x + dx * u} cy={g - 4 * u} rx={13 * u} ry={8 * u} fill={k % 2 ? '#8d99ae' : '#adb5bd'} />
      ))}
      {[-24, -12, 12, 24].map((a, k) => (
        <rect key={k} x={x - 6 * u} y={g - 62 * u} width={12 * u} height={64 * u} rx={5 * u} fill={k % 2 ? '#7f4f24' : '#9c6644'} transform={`rotate(${a} ${x} ${g})`} />
      ))}
      <path d={flame(150 * u, 52 * u, 0)} fill="#e85d04" />
      <path d={flame(112 * u, 38 * u, 1)} fill="#f48c06" stroke="none" />
      <path d={flame(72 * u, 24 * u, 2)} fill="#ffd166" stroke="none" />
      {Array.from({length: 8}).map((_, k) => {
        const life = (c.t * 0.7 + hash(k)) % 1;
        const sx = x + (hash(k + 11) - 0.5) * 70 * u + Math.sin(c.t * 4 + k) * 10 * u * life;
        const sy = g - 120 * u - life * 170 * u;
        return <circle key={k} cx={sx} cy={sy} r={(2.6 - life * 1.4) * u} fill="#ffd166" opacity={1 - life} stroke="none" />;
      })}
    </g>
  );
}

/** props in front of the set; `sky` props draw in a second pass so they cross over buildings */
export const Props2D: React.FC<{props: Prop[]; W: number; H: number; ground: number; u: number; t: number; tb: number; dur: number; ink: string; sw: number; vertical: boolean; night: boolean}> = (p) => {
  const c: PCtx = p;
  const stumpX = p.props.filter((q) => q.id === 'stumps').map((q) => bandX(q.x, p.W, p.vertical));
  return (
    <g>
      {p.props.map((q, i) => {
        const x = bandX(q.x, p.W, p.vertical);
        const u = p.u * clamp(q.s ?? 1, 0.4, 2.5);
        switch (q.id) {
          case 'coin': {
            const on = stumpX.find((sx) => Math.abs(sx - x) < 30 * p.u);
            return <g key={i}>{coin(c, on ?? x, on !== undefined ? p.ground - 56 * p.u : p.ground - 70 * u, u, q.label)}</g>;
          }
          case 'stumps':
            return <g key={i}>{stumps(c, x, u)}</g>;
          case 'bat':
            return <g key={i}>{bat(c, x, u)}</g>;
          case 'ball':
            return <g key={i}>{ball(c, x, u)}</g>;
          case 'newspapers':
            return <g key={i}>{newspapers(c, x, u)}</g>;
          case 'birds':
            return <g key={i}>{birds(c, x, u)}</g>;
          case 'rocket':
            return <g key={i}>{rocket(c, x, u, q.label === 'launch')}</g>;
          case 'airplane':
            return <g key={i}>{airplane(c, x, u)}</g>;
          case 'rocks':
            return <g key={i}>{rocks(c, x, u, q.label)}</g>;
          case 'hammer':
            return <g key={i}>{hammer(c, x, u)}</g>;
          case 'pot_fire':
            return <g key={i}>{potFire(c, x, u)}</g>;
          case 'diya':
            return <g key={i}>{diya(c, x, p.ground, u)}</g>;
          case 'chest':
            return <g key={i}>{chest(c, x, u, q.label === 'open')}</g>;
          case 'bucket':
            return <g key={i}>{bucket(c, x, u)}</g>;
          case 'books':
            return <g key={i}>{books(c, x, u)}</g>;
          case 'trophy':
            return <g key={i}>{trophy(c, x, u)}</g>;
          case 'plants':
            return <g key={i}>{plants(c, x, u, q.label === 'wet')}</g>;
          case 'stars':
            return <g key={i}>{stars(c)}</g>;
          case 'cart':
            return <g key={i}>{cart(c, x, u)}</g>;
          case 'chalk_line':
            return <g key={i}>{chalkLine(c, x, u, q.label === 'two')}</g>;
          case 'camel':
            return <g key={i}>{camel(c, x, u)}</g>;
          case 'kite':
            return <g key={i}>{kite(c, x, u, q.label)}</g>;
          case 'bonfire':
            return <g key={i}>{bonfire(c, x, u)}</g>;
          default:
            return null;
        }
      })}
    </g>
  );
};

/** props that sit in front of everyone (a cheering crowd along the bottom of the frame) */
export const FrontProps2D: React.FC<{props: Prop[]; W: number; H: number; ground: number; u: number; t: number; ink: string; sw: number}> = (p) => {
  if (!p.props.some((q) => q.id === 'crowd')) return null;
  const c = {...p, tb: 0, dur: 1, vertical: true, night: false} as PCtx;
  return <g>{crowd(c, p.u)}</g>;
};
