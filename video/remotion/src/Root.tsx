import React from 'react';
import { Composition } from 'remotion';
import './fonts.css';
import { MohiethReel, ReelProps } from './MohiethReel';
import { FPS, H, TOTAL_FRAMES, W } from './motion';

export const RemotionRoot: React.FC = () => (
  <Composition<any, ReelProps>
    id="MohiethReel"
    component={MohiethReel}
    durationInFrames={TOTAL_FRAMES}
    fps={FPS}
    width={W}
    height={H}
    defaultProps={{
      showSafeZone: false,
      audioMode: 'full',
      hasBlenderBookends: true,
    }}
  />
);
