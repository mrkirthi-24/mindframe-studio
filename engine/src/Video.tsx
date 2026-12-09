import React from 'react';
import {AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import type {Plan} from './core/types';
import {beatAt} from './core/util';
import {Brand, Captions, EndCard, Grade, OverlayCard, Tag, Transition} from './core/Overlays';
import {Scene2D} from './styles/flat2d/Scene2D';
import {Scene3D} from './styles/toon3d/Scene3D';
import './fonts.css';

export const Video: React.FC<{plan: Plan}> = ({plan}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const {beat, index} = beatAt(plan, t);
  return (
    <AbsoluteFill style={{background: '#14102a', overflow: 'hidden'}}>
      {plan.style === '3d' ? (
        <Scene3D plan={plan} beat={beat} t={t} />
      ) : (
        <Scene2D plan={plan} beat={beat} index={index} t={t} art={plan.style === 'anime' ? 'anime' : plan.style === 'toon' ? 'toon' : plan.style === 'kahani' ? 'kahani' : 'flat'} />
      )}
      <Grade plan={plan} strength={plan.style === 'anime' ? 0.25 : plan.style === 'toon' ? 0.18 : plan.style === 'kahani' ? 0.22 : 0.32} />
      <OverlayCard plan={plan} beat={beat} t={t} />
      <Captions plan={plan} t={t} />
      <Brand plan={plan} />
      <Tag plan={plan} />
      <Transition plan={plan} t={t} />
      <EndCard plan={plan} t={t} />
      {plan.audio ? <Audio src={staticFile(plan.audio)} /> : null}
    </AbsoluteFill>
  );
};
