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
  return <Composition id="StudioShot" component={Shot} durationInFrames={60}
    fps={30} width={1920} height={1080} defaultProps={{title: 'Studio', fps: 30}}
    calculateMetadata={({props}) => ({fps: props.fps, durationInFrames: Math.round(2 * props.fps)})} />;
}

registerRoot(Root);
