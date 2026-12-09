// One beat of a 2D-style video (flat, anime or toon): painted set + cast under a moving camera, effects on top.
import React from 'react';
import {AbsoluteFill} from 'remotion';
import type {Actor, Beat, Plan} from '../../core/types';
import {camera2d, camTransform, stageMetrics} from '../../core/camera2d';
import {PLACES, bandX} from '../../core/world';
import {hash} from '../../core/util';
import {Set2D, Seat, type Art} from './Set2D';
import {Character2D} from './Character2D';
import {CharacterAnime} from '../anime/CharacterAnime';
import {CharacterToon} from '../toon2d/CharacterToon';
import {toonHeadY} from '../toon2d/toonRig';
import {CharacterKahani, kahaniHeadY} from '../kahani/CharacterKahani';
import {FrontProps2D, Props2D} from '../kahani/props2d';
import {FONT} from '../../core/Overlays';
import {spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {ActorFx, ScreenFx} from './Fx2D';
import {brandSpot} from '../../core/Overlays';

export const Scene2D: React.FC<{plan: Plan; beat: Beat; index: number; t: number; art: Art}> = ({plan, beat, index, t, art}) => {
  const {W, H, vertical, ground, unit} = stageMetrics(plan);
  const cam = camera2d(plan, beat, t);
  const def = PLACES[beat.place] ?? PLACES.living_room;
  const HALF: Record<string, number> = {sofa: 48, bench: 36, armchair: 14, chair: 14, throne: 30};
  const seatUnder = (px: number) => def.items.some((i) => HALF[i.thing] && Math.abs(i.x * W - px) < HALF[i.thing] * unit);
  const bed = def.items.find((i) => i.thing === 'bed');
  const Char = art === 'anime' ? CharacterAnime : Character2D;
  const anime = art === 'anime';
  const toon = art === 'toon';
  const kahani = art === 'kahani';
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const before = index > 0 ? plan.beats[index - 1] : undefined;
  const same = before && before.place === beat.place ? before : undefined;
  const talker = beat.cast.find((a) => a.talking && a.speech?.length);
  const id = `${index}`;
  // where an actor stands (or lies) and where their head is, in set space
  const spot = (a: Actor) => {
    let x = bandX(a.x, W, vertical);
    let lieY: number | undefined;
    if (a.pose === 'lie') {
      if (bed) {
        x = bed.x * W;
        lieY = ground - 32 * unit;
      } else lieY = ground - 11 * unit;
    }
    const look = (toon || kahani) && a.pose !== 'lie' ? plan.cast.find((c) => c.id === a.id)?.look : undefined;
    const headY = a.pose === 'lie' ? (lieY ?? ground) - 10 * unit : look ? ground + (kahani ? kahaniHeadY(look, a.pose) : toonHeadY(look, a.pose)) * unit : ground - (a.pose === 'sit' ? 74 : 88) * unit;
    return {x, lieY, headY};
  };
  const focus = beat.focus ? beat.cast.find((a) => a.id === beat.focus) : beat.cast[0];
  const fs = focus ? spot(focus) : null;
  const headX = (a: Actor, x: number) => (a.pose === 'lie' ? x - 40 * unit : x);
  const others = beat.cast.filter((a) => a !== focus).map((a) => {
    const o = spot(a);
    return {x: headX(a, o.x), y: o.headY};
  });
  // auto anime flourish: a surprised close-up gets speed lines
  const fx = [...beat.fx];
  if ((anime || toon || kahani) && beat.shot === 'close' && beat.cast.some((a) => a.expression === 'surprised') && !fx.includes('speed_lines')) fx.push('speed_lines');
  return (
    <AbsoluteFill>
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{position: 'absolute'}}>
        <g transform={camTransform(plan, cam)}>
          <Set2D place={beat.place} time={beat.time} W={W} H={H} ground={ground} u={unit} t={t} art={art} id={id} props={beat.props} />
          {beat.props?.length ? (
            <Props2D props={beat.props} W={W} H={H} ground={ground} u={unit} t={t} tb={t - beat.start} dur={beat.end - beat.start} ink={kahani ? '#2a1d17' : '#141414'} sw={unit * (kahani ? 0.95 : 1.3)} vertical={vertical} night={beat.time === 'night'} />
          ) : null}
          {beat.cast.map((a, i) => {
            const who = plan.cast.find((c) => c.id === a.id) ?? plan.cast[0];
            if (!who) return null;
            const {x, lieY} = spot(a);
            const seat = a.pose === 'sit' && !seatUnder(x);
            const seed = Math.floor(hash(who.id.length * 13 + i) * 1000);
            return (
              <g key={a.id + i}>
                {seat && <Seat x={x} ground={ground} u={unit} color={def.accent} art={art} />}
                {kahani ? (
                  <CharacterKahani
                    actor={a}
                    who={who}
                    x={x}
                    ground={ground}
                    u={unit}
                    t={t}
                    tBeat={t - beat.start}
                    seed={seed}
                    lieY={lieY}
                    words={plan.words}
                    prev={(() => {
                      const pa = same?.cast.find((b) => b.id === a.id);
                      return pa && same ? {actor: pa, tEnd: same.end - same.start} : undefined;
                    })()}
                    lookAt={talker && talker.id !== a.id ? Math.sign(spot(talker).x - x) : 0}
                  />
                ) : toon ? (
                  <CharacterToon
                    actor={a}
                    who={who}
                    x={x}
                    ground={ground}
                    u={unit}
                    t={t}
                    tBeat={t - beat.start}
                    seed={seed}
                    lieY={lieY}
                    words={plan.words}
                    prev={(() => {
                      const pa = same?.cast.find((b) => b.id === a.id);
                      return pa && same ? {actor: pa, tEnd: same.end - same.start} : undefined;
                    })()}
                    lookAt={talker && talker.id !== a.id ? Math.sign(spot(talker).x - x) : 0}
                  />
                ) : (
                  <Char actor={a} who={who} x={x} ground={ground} u={unit} t={t} tBeat={t - beat.start} seed={seed} lieY={lieY} />
                )}
              </g>
            );
          })}
          {beat.place === 'lake' && (
            <g>
              <rect x={-0.4 * W} y={ground - 16 * unit} width={W * 1.8} height={H - ground + 30 * unit} fill="#2f5d7c" opacity={0.72} />
              {Array.from({length: 9}).map((_, k) => (
                <path key={k} d={`M${-0.3 * W + k * W * 0.2 + Math.sin(t + k) * 10 * unit},${ground - 16 * unit} q${10 * unit},${-3 * unit} ${20 * unit},0 t${20 * unit},0`} stroke="#bfe4f7" strokeWidth={unit * 1.2} fill="none" opacity={0.7} />
              ))}
            </g>
          )}
          {beat.props?.length ? <FrontProps2D props={beat.props} W={W} H={H} ground={ground} u={unit} t={t} ink="#2a1d17" sw={unit * 0.95} /> : null}
        </g>
        {focus && fs && (
          <ActorFx fx={fx} hx={headX(focus, fs.x)} hy={fs.headY} u={unit} t={t} anime={anime} cam={cam} W={W} H={H} brand={brandSpot(plan).box} others={others} chest={toon ? 21 : kahani ? 24 : 30} />
        )}
        <ScreenFx fx={fx} W={W} H={H} t={t} anime={anime} />
      </svg>
      {beat.bubble && talker && (() => {
        const sp = spot(talker);
        const sx = W / 2 + (sp.x - cam.cx) * cam.z;
        const sy = H / 2 + (sp.headY - 24 * unit - cam.cy) * cam.z;
        const local = frame - Math.round(beat.start * fps);
        const k = spring({frame: local - 3, fps, config: {damping: 12, stiffness: 170}});
        const bw = Math.min(W * 0.62, 90 + beat.bubble.length * (vertical ? 26 : 22));
        const left = Math.max(W * 0.06, Math.min(W * 0.94 - bw, sx - bw / 2));
        const bottom = Math.max(H * 0.22, Math.min(H * 0.62, sy));
        const tailX = Math.max(left + 40, Math.min(left + bw - 40, sx));
        return (
          <div style={{position: 'absolute', left, top: 0, width: bw, transform: `translateY(${bottom}px) translateY(-100%) scale(${k})`, transformOrigin: `${tailX - left}px 100%`}}>
            <div
              style={{
                background: '#ffffff',
                border: '6px solid #1e1410',
                borderRadius: 48,
                padding: vertical ? '20px 30px' : '16px 24px',
                fontFamily: FONT,
                fontWeight: 900,
                fontSize: vertical ? 44 : 36,
                lineHeight: 1.18,
                color: '#1e1410',
                textAlign: 'center',
                boxShadow: '0 8px 0 rgba(30,20,16,0.25)',
              }}
            >
              {beat.bubble}
            </div>
            <svg width={60} height={44} style={{position: 'absolute', left: tailX - left - 30, bottom: -38}}>
              <path d="M8,0 L30,40 L44,0 Z" fill="#ffffff" stroke="#1e1410" strokeWidth={6} strokeLinejoin="round" />
              <rect x={10} y={-6} width={32} height={10} fill="#ffffff" />
            </svg>
          </div>
        );
      })()}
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
