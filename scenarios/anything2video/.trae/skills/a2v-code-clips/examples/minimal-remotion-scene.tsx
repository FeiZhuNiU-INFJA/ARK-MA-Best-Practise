// 完整公开接口教材；当前任务按实际规格改写后在MA渲染，不作为通过证据。
import React from 'react';
import {
  AbsoluteFill,
  Composition,
  registerRoot,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';

const objects = [
  {id: 'ball_a', from: [0.19, 0.25], to: [0.32, 0.59], delay: 0},
  {id: 'ball_b', from: [0.52, 0.20], to: [0.50, 0.59], delay: 0.15},
  {id: 'ball_c', from: [0.85, 0.34], to: [0.68, 0.59], delay: 0.30},
];

const Balls: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const t = frame / fps;
  const radius = Math.min(width, height) * 0.065;
  return (
    <AbsoluteFill style={{backgroundColor: '#f2f0e9'}}>
      <AbsoluteFill style={{top: height * 0.65, backgroundColor: '#dddcd6'}} />
      {objects.map((object) => {
        const progress = Math.max(0, Math.min(1, (t - object.delay) / 1.25));
        const ease = 1 - Math.pow(1 - progress, 3);
        const x = (object.from[0] + (object.to[0] - object.from[0]) * ease) * width;
        const y = (object.from[1] + (object.to[1] - object.from[1]) * ease) * height
          - Math.sin(progress * Math.PI) * height * 0.06;
        return (
          <React.Fragment key={object.id}>
            <div style={{
              position: 'absolute',
              left: x - radius,
              top: height * 0.65 - radius * 0.10,
              width: radius * 2,
              height: radius * 0.22,
              borderRadius: '50%',
              backgroundColor: '#323b4638',
            }} />
            <div style={{
              position: 'absolute',
              left: x - radius,
              top: y - radius,
              width: radius * 2,
              height: radius * 2,
              borderRadius: '50%',
              background: 'radial-gradient(circle at 30% 25%, #65baff, #237bce 55%, #104675)',
            }} />
          </React.Fragment>
        );
      })}
    </AbsoluteFill>
  );
};

const Root: React.FC = () => (
  <Composition id="Balls" component={Balls} width={1920} height={1080} fps={60} durationInFrames={360} />
);

registerRoot(Root);
