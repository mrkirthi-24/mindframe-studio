import React from 'react';
import {Composition} from 'remotion';
import {Video} from './Video';
import type {Plan} from './core/types';
import demo from './demo-plan.json';

export const Root: React.FC = () => (
  <Composition
    id="Video"
    component={Video}
    defaultProps={{plan: demo as unknown as Plan}}
    fps={30}
    width={1080}
    height={1920}
    durationInFrames={300}
    calculateMetadata={({props}) => {
      const p = props.plan as Plan;
      return {fps: p.fps, width: p.width, height: p.height, durationInFrames: Math.max(1, Math.round(p.duration * p.fps))};
    }}
  />
);
