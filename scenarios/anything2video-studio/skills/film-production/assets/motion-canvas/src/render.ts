import {Player, Stage, Vector2} from '@motion-canvas/core';
import project from './project?project';

declare global {
  interface Window {
    renderFrame(frame: number, context: {width: number; height: number; fps: number}): Promise<void>;
  }
}

let player: Player;
const stage = new Stage();
document.body.appendChild(stage.finalBuffer);

window.renderFrame = async (frame, {width, height, fps}) => {
  if (!player) {
    const size = new Vector2(width, height);
    stage.configure({size, resolutionScale: 1, background: '#101725'});
    player = new Player(project, {size, fps});
    player.deactivate();
    await player.playback.recalculate();
    await player.playback.reset();
  }
  const playback = player.playback;
  if (frame >= playback.duration) throw new Error('Requested frame exceeds scene duration');
  await playback.seek(frame);
  await stage.render(playback.currentScene, playback.previousScene);
};
