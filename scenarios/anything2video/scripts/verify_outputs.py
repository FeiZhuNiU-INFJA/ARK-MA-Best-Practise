#!/usr/bin/env python3
"""Independently decode downloaded artifacts and check the hybrid smoke contract."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys


def ffmpeg_path():
    binary = shutil.which("ffmpeg")
    if binary:
        return binary
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise RuntimeError("Install FFmpeg or the imageio-ffmpeg Python package.") from None


def inspect_video(binary, path):
    result = subprocess.run(
        [binary, "-v", "info", "-xerror", "-i", str(path), "-map", "0:v:0", "-map", "0:a?",
         "-progress", "pipe:1", "-f", "null", "-"],
        capture_output=True, text=True, timeout=180)
    # Read input metadata only; output decode streams have a different codec.
    source = result.stderr.split("Stream mapping:")[0]
    duration_match = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", source)
    video_match = re.search(r"Stream .*Video: ([^\n]+)", source)
    stream = video_match.group(1) if video_match else ""
    size_match = re.search(r"(?<!\w)(\d{2,5})x(\d{2,5})(?!\w)", stream)
    fps_match = re.search(r"(\d+(?:\.\d+)?) fps", stream)
    frame_matches = re.findall(r"(?m)^frame=(\d+)", result.stdout)
    duration = (sum(float(v) * unit for v, unit in zip(duration_match.groups(), (3600, 60, 1)))
                if duration_match else None)
    return {
        "filename": path.name,
        "bytes": path.stat().st_size,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "full_decode_pass": result.returncode == 0 and bool(frame_matches),
        "duration_seconds": duration,
        "width": int(size_match.group(1)) if size_match else None,
        "height": int(size_match.group(2)) if size_match else None,
        "fps": float(fps_match.group(1)) if fps_match else None,
        "decoded_frames": int(frame_matches[-1]) if frame_matches else None,
        "h264": stream.startswith("h264"),
        "yuv420p": "yuv420p" in stream,
        "audio_present": bool(re.search(r"Stream .*Audio:", source)),
        "aac": bool(re.search(r"Stream .*Audio: aac", source)),
        "error": None if result.returncode == 0 else result.stderr[-2000:]
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--duration", type=float, default=10)
    args = parser.parse_args()
    binary = ffmpeg_path()
    required = ("final.mp4", "seedream-reference.jpg", "seedance-source.mp4",
                "blender-insert.mp4", "storyboard.png", "contact-sheet.jpg",
                "manifest.json", "verification.json", "source.zip")
    missing = [name for name in required
               if not (args.directory / name).is_file() or (args.directory / name).stat().st_size == 0]
    videos = {name: inspect_video(binary, args.directory / name)
              for name in required if name.endswith(".mp4") and (args.directory / name).exists()}
    final = videos.get("final.mp4", {})
    checks = {
        "required_files": not missing,
        "all_video_sources_decode": len(videos) == 3 and all(x["full_decode_pass"] for x in videos.values()),
        "canvas_1280x720": (final.get("width"), final.get("height")) == (1280, 720),
        "fps_24": final.get("fps") == 24,
        "duration": final.get("duration_seconds") is not None and
                    abs(final["duration_seconds"] - args.duration) <= 1 / 24 + 0.001,
        "frame_count": final.get("decoded_frames") == round(args.duration * 24),
        "h264_yuv420p": bool(final.get("h264") and final.get("yuv420p")),
        "aac_audio": bool(final.get("audio_present") and final.get("aac")),
    }
    report = {
        "technical_pass": all(checks.values()), "checks": checks, "missing": missing,
        "videos": videos,
        "visual_quality": "Not evaluated by this script; inspect video/contact sheets separately.",
        "provenance": "Confirm model and renderer provenance against MA events and source project."
    }
    (args.directory / "local-technical-check.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["technical_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
