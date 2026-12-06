// Effects for the 2D styles. ScreenFx = full-frame weather/particles; ActorFx = things attached to a person's head.
import React from 'react';
import type {Fx} from '../../core/types';
import {hash} from '../../core/util';

export const ScreenFx: React.FC<{fx: Fx[]; W: number; H: number; t: number; anime: boolean}> = ({fx, W, H, t, anime}) => {
  const out: React.ReactNode[] = [];
  if (fx.includes('rain'))
    out.push(
      <g key="rain" stroke={anime ? '#cfe6ff' : '#9fb8e8'} strokeWidth={3} opacity={0.65}>
        {Array.from({length: 110}).map((_, i) => {
          const x = hash(i) * W * 1.2 - W * 0.1;
          const sp = 1400 + hash(i + 5) * 600;
          const y = ((hash(i + 9) * H + t * sp) % (H + 200)) - 100;
          return <line key={i} x1={x} y1={y} x2={x - 14} y2={y + 46} />;
        })}
      </g>,
    );
  if (fx.includes('snow'))
    out.push(
      <g key="snow" fill="#fff" opacity={0.9}>
        {Array.from({length: 90}).map((_, i) => {
          const y = ((hash(i + 3) * H + t * (60 + hash(i) * 80)) % (H + 40)) - 20;
          const x = hash(i) * W + Math.sin(t + i) * 24;
          return <circle key={i} cx={x} cy={y} r={3 + hash(i + 1) * 5} />;
        })}
      </g>,
    );
  if (fx.includes('petals'))
    out.push(
      <g key="petals">
        {Array.from({length: 40}).map((_, i) => {
          const y = ((hash(i + 3) * H + t * (90 + hash(i) * 60)) % (H + 60)) - 30;
          const x = ((hash(i) * W + t * 50 + Math.sin(t * 1.5 + i) * 40) % (W + 60)) - 30;
          const r = (t * 90 + i * 40) % 360;
          return <ellipse key={i} cx={x} cy={y} rx={11} ry={6} fill={i % 3 ? '#ffc4dd' : '#ffe1ee'} transform={`rotate(${r} ${x} ${y})`} opacity={0.9} />;
        })}
      </g>,
    );
  if (fx.includes('sparkles'))
    out.push(
      <g key="sparkles">
        {Array.from({length: 26}).map((_, i) => {
          const x = hash(i + 20) * W;
          const y = hash(i + 40) * H * 0.75;
          const a = Math.max(0, Math.sin(t * (1.5 + hash(i) * 2) + i * 2));
          const s = 10 + hash(i + 2) * 16;
          return (
            <path key={i} d={`M${x},${y - s} Q${x},${y} ${x + s},${y} Q${x},${y} ${x},${y + s} Q${x},${y} ${x - s},${y} Q${x},${y} ${x},${y - s} Z`} fill="#fff6c2" opacity={a} />
          );
        })}
      </g>,
    );
  if (fx.includes('dust'))
    out.push(
      <g key="dust" fill="#fff" opacity={0.35}>
        {Array.from({length: 50}).map((_, i) => (
          <circle key={i} cx={hash(i) * W + Math.sin(t * 0.3 + i) * 30} cy={hash(i + 8) * H + Math.cos(t * 0.25 + i) * 30} r={2 + hash(i + 4) * 3} />
        ))}
      </g>,
    );
  if (fx.includes('light_rays'))
    out.push(
      <g key="rays" opacity={0.22}>
        {[0, 1, 2, 3, 4].map((i) => (
          <polygon key={i} points={`${W * (0.65 + i * 0.07)},${-50} ${W * (0.72 + i * 0.07)},${-50} ${W * (0.2 + i * 0.1)},${H} ${W * (0.05 + i * 0.1)},${H}`} fill="#fff7d6" opacity={0.4 + 0.3 * Math.sin(t * 0.8 + i)} />
        ))}
      </g>,
    );
  if (fx.includes('speed_lines'))
    out.push(
      <g key="speed" stroke={anime ? '#1d1736' : '#2b2350'} opacity={0.5}>
        {Array.from({length: 70}).map((_, i) => {
          const a = hash(i) * Math.PI * 2 + Math.floor(t * 12) * 0.1;
          const r1 = Math.max(W, H) * (0.42 + hash(i + 1) * 0.15);
          const r2 = Math.max(W, H) * 0.9;
          return (
            <line key={i} x1={W / 2 + Math.cos(a) * r1} y1={H / 2 + Math.sin(a) * r1} x2={W / 2 + Math.cos(a) * r2} y2={H / 2 + Math.sin(a) * r2} strokeWidth={2 + hash(i + 3) * 7} />
          );
        })}
      </g>,
    );
  return <>{out}</>;
};

/** above-the-head effects, drawn in the camera's space at the head position (hx, hy) with size unit u */
export const ActorFx: React.FC<{fx: Fx[]; hx: number; hy: number; u: number; t: number; anime: boolean}> = ({fx, hx, hy, u, t, anime}) => {
  const out: React.ReactNode[] = [];
  const ink = anime ? 'rgba(40,30,70,0.6)' : '#2b2350';
  if (fx.includes('thought_cloud')) {
    const y = hy - u * 38;
    out.push(
      <g key="tc" transform={`translate(${hx + u * 16} ${y + Math.sin(t * 1.5) * u * 1.5})`}>
        <circle cx={-u * 10} cy={u * 22} r={u * 2.2} fill="#fff" stroke={ink} strokeWidth={u * 0.8} />
        <circle cx={-u * 5} cy={u * 15} r={u * 3.6} fill="#fff" stroke={ink} strokeWidth={u * 0.8} />
        <path d={`M${-u * 22},0 a${u * 9},${u * 9} 0 0 1 ${u * 10},${-u * 12} a${u * 12},${u * 12} 0 0 1 ${u * 22},${-u * 2} a${u * 9},${u * 9} 0 0 1 ${u * 8},${u * 16} a${u * 8},${u * 8} 0 0 1 ${-u * 14},${u * 8} a${u * 10},${u * 10} 0 0 1 ${-u * 18},${-u * 2} a${u * 7},${u * 7} 0 0 1 ${-u * 8},${-u * 8} z`} fill="#fff" stroke={ink} strokeWidth={u * 0.9} />
        {/* the worry scribble */}
        <path d={Array.from({length: 7}).map((_, i) => `${i ? 'L' : 'M'}${-u * 12 + i * u * 4 + Math.sin(t * 6 + i) * u},${-u * 3 + (i % 2 ? -u * 4 : u * 3)}`).join(' ')} stroke="#6b5ca5" strokeWidth={u * 1.1} fill="none" strokeLinejoin="round" />
      </g>,
    );
  }
  if (fx.includes('storm_cloud')) {
    const y = hy - u * 34;
    const flash = Math.sin(t * 9) > 0.93;
    out.push(
      <g key="sc" transform={`translate(${hx} ${y})`}>
        <path d={`M${-u * 20},0 a${u * 9},${u * 9} 0 0 1 ${u * 8},${-u * 12} a${u * 12},${u * 12} 0 0 1 ${u * 22},${-u * 2} a${u * 9},${u * 9} 0 0 1 ${u * 10},${u * 14} z`} fill={flash ? '#8e8aa8' : '#5d5875'} stroke={ink} strokeWidth={u * 0.8} />
        {Array.from({length: 6}).map((_, i) => {
          const yy = (t * 40 * u + i * u * 4) % (u * 14);
          return <line key={i} x1={-u * 14 + i * u * 6} y1={u * 2 + yy} x2={-u * 15 + i * u * 6} y2={u * 5 + yy} stroke="#8fb3ff" strokeWidth={u * 0.8} />;
        })}
        {flash && <path d={`M${u * 2},${u * 1} l${-u * 4},${u * 7} h${u * 3} l${-u * 3},${u * 7}`} stroke="#ffe066" strokeWidth={u * 1.1} fill="none" />}
      </g>,
    );
  }
  if (fx.includes('heart_glow')) {
    const pulse = 1 + 0.08 * Math.sin(t * 4);
    out.push(
      <g key="hg" transform={`translate(${hx} ${hy + u * 30}) scale(${pulse})`}>
        <circle r={u * 22} fill="#ffb3c7" opacity={0.25} />
        <path d={`M0,${u * 5} C${-u * 12},${-u * 4} ${-u * 6},${-u * 13} 0,${-u * 6} C${u * 6},${-u * 13} ${u * 12},${-u * 4} 0,${u * 5} Z`} fill="#ff6b8b" opacity={0.85} />
      </g>,
    );
  }
  return <>{out}</>;
};
