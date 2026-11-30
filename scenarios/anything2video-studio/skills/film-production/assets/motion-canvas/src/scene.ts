import {Circle, makeScene2D} from '@motion-canvas/2d';

export default makeScene2D(function* (view) {
  const travel = view.width() * 0.32;
  const marker = new Circle({size: view.height() * 0.18, fill: '#58cddd', x: -travel});
  view.add(marker);
  yield* marker.x(travel, 2);
});
