import React, { useEffect, useState } from 'react';
import { Composition, continueRender, delayRender, staticFile } from 'remotion';
import './fonts.css';
import { MohiethReel, ReelProps } from './MohiethReel';
import { FPS, H, TOTAL_FRAMES, W } from './motion';

const FONT_DEFS = [
  { family: 'Anton', file: 'fonts/anton-latin-400-normal.woff2', weight: '400' },
  { family: 'Plus Jakarta Sans', file: 'fonts/plus-jakarta-sans-latin-wght-normal.woff2', weight: '200 800' },
  { family: 'Inter', file: 'fonts/inter-latin-wght-normal.woff2', weight: '100 900' },
  { family: 'Nothing You Could Do', file: 'fonts/nothing-you-could-do-latin-400-normal.woff2', weight: '400' },
];

export const RemotionRoot: React.FC = () => {
  const [handle] = useState(() => delayRender('Loading self-hosted portfolio fonts'));
  useEffect(() => {
    Promise.all(
      FONT_DEFS.map(async (f) => {
        const ff = new FontFace(f.family, `url(${staticFile(f.file)}) format('woff2')`, {
          weight: f.weight,
          style: 'normal',
        });
        const loaded = await ff.load();
        document.fonts.add(loaded);
      }),
    )
      .then(() => continueRender(handle))
      .catch((err) => {
        console.error('Font load failed:', err);
        continueRender(handle);
      });
  }, [handle]);

  return (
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
};
