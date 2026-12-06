// Effects for the 2D styles. ScreenFx = full-frame weather/particles; ActorFx = things attached to a person's head.
import React from 'react';
import type {Fx} from '../../core/types';
import type {Cam} from '../../core/camera2d';
import {clamp, hash} from '../../core/util';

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

export type Box = {x0: number; y0: number; x1: number; y1: number};
const overlap = (a: Box, b: Box) =>
  Math.max(0, Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0)) * Math.max(0, Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0));

/** above-the-head effects, drawn in SCREEN space: (hx, hy) is the head in set space and `cam` maps it onto the frame.
 * Clouds grow with zoom only up to 1.6x. Each cloud tries a few spots (above the head first, then beside it) and takes
 * the first that, kept inside the frame, covers neither the face nor the brand tag; if none is clear, the one that
 * covers least. So a close-up can't push a cloud off the top, over the brand, or onto a face. `others` = the other
 * actors' heads (set space), so a cloud moved aside doesn't land on someone else. */
export const ActorFx: React.FC<{fx: Fx[]; hx: number; hy: number; u: number; t: number; anime: boolean; cam: Cam; W: number; H: number; brand: Box; others: {x: number; y: number}[]}> = ({fx, hx, hy, u, t, anime, cam, W, H, brand, others}) => {
  const out: React.ReactNode[] = [];
  const ink = anime ? 'rgba(40,30,70,0.6)' : '#2b2350';
  const z = cam.z;
  const toScreen = (x: number, y: number) => [W / 2 + z * (x - cam.cx), H / 2 + z * (y - cam.cy)];
  const [sx, sy] = toScreen(hx, hy);
  const s = u * Math.min(z, 1.6);
  const hw = 17 * u * z; // head + hair half width
  const ht = 20 * u * z; // head + hair height above the head centre
  const faceAt = (x: number, y: number): Box => ({x0: x - hw, y0: y - ht, x1: x + hw, y1: y + 15 * u * z});
  const avoid = [faceAt(sx, sy), brand, ...others.map((o) => faceAt(...(toScreen(o.x, o.y) as [number, number])))];
  const m = Math.min(W, H) * 0.03;
  // half = half width, up/down = extent above/below the centre, all in s units; flip = mirror (tail points left)
  const pick = (cands: {x: number; y: number; flip: boolean}[], half: number, up: number, down: number) => {
    let best = {x: sx, y: sy, flip: false, cost: Infinity};
    for (const c of cands) {
      const x = clamp(c.x, m + half * s, W - m - half * s);
      const y = clamp(c.y, m + up * s, H - m - down * s);
      const box = {x0: x - half * s, y0: y - up * s, x1: x + half * s, y1: y + down * s};
      const cost = avoid.reduce((sum, b) => sum + overlap(box, b), 0);
      if (cost < best.cost) best = {x, y, flip: c.flip, cost};
      if (cost === 0) break;
    }
    return best;
  };
  if (fx.includes('thought_cloud')) {
    const y = sy - ht - 18 * s;
    const side = sy - ht * 0.6;
    const c = pick(
      [
        {x: sx + 16 * s, y, flip: false},
        {x: sx - 16 * s, y, flip: true},
        {x: sx + hw + 27 * s, y: side, flip: false},
        {x: sx - hw - 27 * s, y: side, flip: true},
      ],
      25,
      23,
      9,
    );
    out.push(
      <g key="tc" transform={`translate(${c.x} ${c.y + Math.sin(t * 1.5) * s * 1.5}) scale(${c.flip ? -1 : 1} 1)`}>
        <circle cx={-s * 10} cy={s * 22} r={s * 2.2} fill="#fff" stroke={ink} strokeWidth={s * 0.8} />
        <circle cx={-s * 5} cy={s * 15} r={s * 3.6} fill="#fff" stroke={ink} strokeWidth={s * 0.8} />
        <path d={`M${-s * 22},0 a${s * 9},${s * 9} 0 0 1 ${s * 10},${-s * 12} a${s * 12},${s * 12} 0 0 1 ${s * 22},${-s * 2} a${s * 9},${s * 9} 0 0 1 ${s * 8},${s * 16} a${s * 8},${s * 8} 0 0 1 ${-s * 14},${s * 8} a${s * 10},${s * 10} 0 0 1 ${-s * 18},${-s * 2} a${s * 7},${s * 7} 0 0 1 ${-s * 8},${-s * 8} z`} fill="#fff" stroke={ink} strokeWidth={s * 0.9} />
        {/* the worry scribble */}
        <path d={Array.from({length: 7}).map((_, i) => `${i ? 'L' : 'M'}${-s * 12 + i * s * 4 + Math.sin(t * 6 + i) * s},${-s * 3 + (i % 2 ? -s * 4 : s * 3)}`).join(' ')} stroke="#6b5ca5" strokeWidth={s * 1.1} fill="none" strokeLinejoin="round" />
      </g>,
    );
  }
  if (fx.includes('storm_cloud')) {
    const side = sy - ht * 0.6;
    const c = pick(
      [
        {x: sx, y: sy - ht - 14 * s, flip: false},
        {x: sx + hw + 26 * s, y: side, flip: false},
        {x: sx - hw - 26 * s, y: side, flip: false},
      ],
      24,
      21,
      2,
    );
    const flash = Math.sin(t * 9) > 0.93;
    out.push(
      <g key="sc" transform={`translate(${c.x} ${c.y})`}>
        <path d={`M${-s * 20},0 a${s * 9},${s * 9} 0 0 1 ${s * 8},${-s * 12} a${s * 12},${s * 12} 0 0 1 ${s * 22},${-s * 2} a${s * 9},${s * 9} 0 0 1 ${s * 10},${s * 14} z`} fill={flash ? '#8e8aa8' : '#5d5875'} stroke={ink} strokeWidth={s * 0.8} />
        {Array.from({length: 6}).map((_, i) => {
          const yy = (t * 40 * s + i * s * 4) % (s * 14);
          return <line key={i} x1={-s * 14 + i * s * 6} y1={s * 2 + yy} x2={-s * 15 + i * s * 6} y2={s * 5 + yy} stroke="#8fb3ff" strokeWidth={s * 0.8} />;
        })}
        {flash && <path d={`M${s * 2},${s * 1} l${-s * 4},${s * 7} h${s * 3} l${-s * 3},${s * 7}`} stroke="#ffe066" strokeWidth={s * 1.1} fill="none" />}
      </g>,
    );
  }
  if (fx.includes('heart_glow')) {
    // on the chest, so it zooms with the body
    const pulse = z * (1 + 0.08 * Math.sin(t * 4));
    out.push(
      <g key="hg" transform={`translate(${sx} ${sy + u * 30 * z}) scale(${pulse})`}>
        <circle r={u * 22} fill="#ffb3c7" opacity={0.25} />
        <path d={`M0,${u * 5} C${-u * 12},${-u * 4} ${-u * 6},${-u * 13} 0,${-u * 6} C${u * 6},${-u * 13} ${u * 12},${-u * 4} 0,${u * 5} Z`} fill="#ff6b8b" opacity={0.85} />
      </g>,
    );
  }
  return <>{out}</>;
};
