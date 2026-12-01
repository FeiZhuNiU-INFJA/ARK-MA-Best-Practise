"""Locate possible internal cuts and physical interactions on the final CFR timeline."""
import argparse
import os
from pathlib import Path
import re
import subprocess


def generated(shot):
    return shot.get("base", {}).get("producer") == "seedance"


def needs_shot_review(shot):
    visual = shot.get("visual_contract", {})
    return generated(shot) or visual.get("interaction") is True or "contact_frames" in visual


def abrupt_frames(video, start, frames, fps):
    """FFmpeg scene scores nominate transitions. Frame numbers are relative to this shot."""
    if fps <= 0 or frames < 1 or start < 0:
        raise ValueError("Expected a nonempty shot on a positive frame clock")
    result = subprocess.run(
        [os.environ.get("FFMPEG_BINARY", "ffmpeg"), "-nostdin", "-hide_banner", "-v", "info",
         "-ss", str(start/fps), "-i", str(video), "-an", "-vf",
         f"fps={fps},trim=end_frame={frames},setpts=PTS-STARTPTS,scale=240:-2,"
         "select='gt(scene,0.24)',showinfo", "-f", "null", "-"],
        capture_output=True, text=True, check=True, timeout=300)
    return [round(float(t)*fps) for t in re.findall(r"\bpts_time:([\d.eE+-]+)", result.stderr)]


def shot_observations(video, plan, shots):
    fps = plan["fps"]
    observations = []
    for shot in plan.get("shots", []):
        if not needs_shot_review(shot):
            continue
        sid = shot["id"]
        if sid in shots:
            start, selected = shots[sid]
            frames = selected["frames"]
        else:
            start = shot["start_frame"]
            frames = shot["end_frame"] - start
        if not 0 <= start < start + frames <= plan["total_frames"]:
            raise ValueError("Invalid selected shot range: " + sid)
        if generated(shot):
            for frame in abrupt_frames(video, start, frames, fps):
                observations.append((f"cut/{sid}/{start+frame}", (start+max(0,frame-3))/fps,
                                     (start+min(frames,frame+4))/fps, None))
        visual = shot.get("visual_contract", {})
        if visual.get("interaction") is True or "contact_frames" in visual:
            lo, hi = visual.get("contact_frames", [0, frames])
            if type(lo) != int or type(hi) != int or not 0 <= lo < hi <= frames:
                raise ValueError("Invalid shot-relative contact_frames: " + sid)
            observations.append(("contact/"+sid, (start+max(0,lo-2))/fps,
                                 (start+min(frames,hi+2))/fps, None))
    return observations


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--fps", required=True, type=float)
    parser.add_argument("--start-frame", default=0, type=int)
    parser.add_argument("--frames", required=True, type=int)
    args = parser.parse_args()
    for frame in abrupt_frames(args.video, args.start_frame, args.frames, args.fps):
        print(f"frame={frame+args.start_frame} seconds={(frame+args.start_frame)/args.fps:.4f}")
