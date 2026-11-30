import React from 'react';
import {AbsoluteFill, Composition, interpolate, registerRoot, useCurrentFrame, useVideoConfig} from 'remotion';

function Shot({title}) {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const progress = interpolate(frame, [0, durationInFrames - 1], [0, 1]);
  return (
    <AbsoluteFill style={{backgroundColor: '#182132', color: 'white', justifyContent: 'center', padding: 64}}>
      <div style={{font: '56px sans-serif'}}>{title}</div>
      <div style={{marginTop: 24, height: 8, width: progress * 480, backgroundColor: '#73dbcf'}} />
    </AbsoluteFill>
  );
}

function Root() {
  return <Composition id="StudioShot" component={Shot} durationInFrames={48}
    fps={24} width={1280} height={720} defaultProps={{title: 'Studio'}} />;
}

registerRoot(Root);
