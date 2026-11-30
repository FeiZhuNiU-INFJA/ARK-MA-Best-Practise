// Optional local helpers. All visible state derives from the requested frame.
window.A2V = {
  clamp: (x, lo=0, hi=1) => Math.max(lo, Math.min(hi, x)),
  ease: x => { x=Math.max(0, Math.min(1, x)); return x*x*(3-2*x); },
  lerp: (a,b,p) => a+(b-a)*Math.max(0,Math.min(1,p)),
  cueAt: (cues, seconds) => cues.find(c => c.start_seconds<=seconds && seconds<c.end_seconds),
  seekAnimations(seconds) { for (const a of document.getAnimations()) { a.pause(); a.currentTime=seconds*1000; } },
  async seekVideo(video, seconds) {
    video.pause(); video.muted=true;
    if (!video.readyState) await new Promise((resolve,reject) => { video.addEventListener('loadedmetadata',resolve,{once:true}); video.addEventListener('error',reject,{once:true}); });
    const target=Math.max(0,Math.min(seconds, Math.max(0,video.duration-.04)));
    if (Math.abs(video.currentTime-target)>.0005) await new Promise((resolve,reject) => { video.addEventListener('seeked',resolve,{once:true}); video.addEventListener('error',reject,{once:true}); video.currentTime=target; });
    await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
  }
};
