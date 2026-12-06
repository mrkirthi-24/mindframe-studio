// One beat of a 2D-style video (flat or anime): painted set + cast under a moving camera, effects on top.
import React from 'react';
import {AbsoluteFill} from 'remotion';
import type {Beat, Plan} from '../../core/types';
import {camera2d, camTransform, stageMetrics} from '../../core/camera2d';
import {PLACES, bandX} from '../../core/world';
import {hash} from '../../core/util';
import {Set2D, Seat, type Art} from './Set2D';
import {Character2D} from './Character2D';
import {CharacterAnime} from '../anime/CharacterAnime';
import {ActorFx, ScreenFx} from './Fx2D';

export const Scene2D: React.FC<{plan: Plan; beat: Beat; index: number; t: number; art: Art}> = ({plan, beat, index, t, art}) => {
  const {W, H, vertical, ground, unit} = stageMetrics(plan);
  const cam = camera2d(plan, beat, t);
  const def = PLACES[beat.place] ?? PLACES.living_room;
  const HALF: Record<string, number> = {sofa: 48, bench: 36, armchair: 14, chair: 14};
  const seatUnder = (px: number) => def.items.some((i) => HALF[i.thing] && Math.abs(i.x * W - px) < HALF[i.thing] * unit);
  const bed = def.items.find((i) => i.thing === 'bed');
  const Char = art === 'anime' ? CharacterAnime : Character2D;
  const anime = art === 'anime';
  const id = `${index}`;
  // auto anime flourish: a surprised close-up gets speed lines
  const fx = [...beat.fx];
  if (anime && beat.shot === 'close' && beat.cast.some((a) => a.expression === 'surprised') && !fx.includes('speed_lines')) fx.push('speed_lines');
  return (
    <AbsoluteFill>
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{position: 'absolute'}}>
        <g transform={camTransform(plan, cam)}>
          <Set2D place={beat.place} time={beat.time} W={W} H={H} ground={ground} u={unit} t={t} art={art} id={id} />
          {beat.cast.map((a, i) => {
            const who = plan.cast.find((c) => c.id === a.id) ?? plan.cast[0];
            if (!who) return null;
            let x = bandX(a.x, W, vertical);
            let lieY: number | undefined;
            if (a.pose === 'lie') {
              if (bed) {
                x = bed.x * W;
                lieY = ground - 32 * unit;
              } else lieY = ground - 11 * unit;
            }
            const seat = a.pose === 'sit' && !seatUnder(x);
            const seed = Math.floor(hash(who.id.length * 13 + i) * 1000);
            const headY = a.pose === 'lie' ? (lieY ?? ground) - 10 * unit : ground - (a.pose === 'sit' ? 74 : 88) * unit;
            return (
              <g key={a.id + i}>
                {seat && <Seat x={x} ground={ground} u={unit} color={def.accent} art={art} />}
                <Char actor={a} who={who} x={x} ground={ground} u={unit} t={t} tBeat={t - beat.start} seed={seed} lieY={lieY} />
                {(beat.focus ? beat.focus === a.id : i === 0) && <ActorFx fx={fx} hx={a.pose === 'lie' ? x - 40 * unit : x} hy={headY} u={unit} t={t} anime={anime} />}
              </g>
            );
          })}
        </g>
        <ScreenFx fx={fx} W={W} H={H} t={t} anime={anime} />
      </svg>
      {anime && (
        <AbsoluteFill
          style={{
            background:
              beat.time === 'night'
                ? 'linear-gradient(180deg, rgba(90,110,255,0.10), rgba(255,120,200,0.06))'
                : 'linear-gradient(180deg, rgba(255,255,255,0.16), rgba(255,180,210,0.08) 60%, rgba(255,140,90,0.10))',
            mixBlendMode: 'screen',
          }}
        />
      )}
    </AbsoluteFill>
  );
};
