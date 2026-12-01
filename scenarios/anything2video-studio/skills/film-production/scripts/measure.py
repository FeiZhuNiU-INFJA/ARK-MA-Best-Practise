#!/usr/bin/env python3
"""Measure final media and save timestamped evidence; no aesthetic inference."""
import argparse
import hashlib
import json
import os
import math
from pathlib import Path
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageOps


def run(args):
    return subprocess.run(args, capture_output=True, text=True, timeout=300)


def measure(video, manifest, sheet=None, *, quick=False, project=None, edit_path=None, review_dir=None):
    probe_args = [os.environ.get("FFPROBE_BINARY", "ffprobe"), "-v", "error"]
    if not quick:
        probe_args.append("-count_frames")
    probe = run([*probe_args, "-show_streams", "-show_format", "-of", "json", str(video)])
    if probe.returncode:
        raise RuntimeError(probe.stderr)
    metadata = json.loads(probe.stdout)
    visual = next(s for s in metadata["streams"] if s["codec_type"] == "video")
    audio = next((s for s in metadata["streams"] if s["codec_type"] == "audio"), None)
    numerator, denominator = map(int, visual["avg_frame_rate"].split("/"))
    fps = numerator / denominator
    frame_count = visual.get("nb_frames") if quick else visual["nb_read_frames"]
    frames = int(frame_count) if str(frame_count).isdigit() else None
    duration = float(metadata["format"]["duration"])
    checks = {"canvas": (visual["width"], visual["height"]) == (manifest["canvas"]["width"], manifest["canvas"]["height"]),
              "fps": abs(fps - manifest["fps"]) < .01,
              "duration": abs(duration - manifest["total_frames"] / manifest["fps"]) <= 1 / fps + .01,
              "codec": visual["codec_name"] == "h264" and visual["pix_fmt"] == "yuv420p"}
    if quick:
        if frames is not None:
            checks["container_frames"] = frames == manifest["total_frames"]
        video_duration = float(visual.get("duration") or duration)
        tail = max(0, min(video_duration, duration) - 2 / fps)
        evidence_times = sorted({0, tail / 2, tail})
    else:
        decode = run([os.environ.get("FFMPEG_BINARY", "ffmpeg"), "-v", "error", "-xerror", "-i", str(video), "-f", "null", "-"])
        checks.update(full_decode=decode.returncode == 0, frames=frames == manifest["total_frames"])
        evidence_times = sorted({0, max(0, (frames - 1) / fps), *[min(duration-1/fps, (s["start_frame"]+s["end_frame"])/2/fps) for s in manifest["shots"]],
                                 *[max(0, (s["start_frame"]-1)/fps) for s in manifest["shots"][1:]],
                                 *[s["start_frame"]/fps for s in manifest["shots"][1:]]})
    loudness = None
    audio_config = manifest.get("audio", {})
    mode = audio_config.get("mode", "silent" if audio_config.get("type") == "digital_silence" or audio_config.get("silent") is True
                            else "required" if audio_config.get("required") is True else "optional")
    if mode == "required":
        checks["audio"] = bool(audio and audio["codec_name"] == "aac")
    if mode == "silent" and not audio:
        checks["requested_silence"] = True
    if audio and (not quick or mode == "silent"):
        result = run([os.environ.get("FFMPEG_BINARY", "ffmpeg"), "-v", "info", "-i", str(video), "-vn", "-af",
                      "loudnorm=I=-15:TP=-1:LRA=9:print_format=json", "-f", "null", "-"])
        loudness, _ = json.JSONDecoder().raw_decode(result.stderr[result.stderr.rfind('{\n'):])
        integrated, peak = float(loudness["input_i"]), float(loudness["input_tp"])
        if mode == "silent":
            checks["requested_silence"] = peak <= -90
        elif mode == "required" or math.isfinite(integrated):
            checks["audible_loudness"] = math.isfinite(integrated) and abs(integrated-audio_config.get("loudness_target_lufs", -15)) <= audio_config.get("loudness_tolerance_lu", 3)
            checks["true_peak"] = peak <= audio_config.get("true_peak_max_db", -1)
    project = Path(project or Path(video).parent)
    edit_path = Path(edit_path or project / "edit.json")
    focused = []
    required = manifest.get("presentation", {}).get("narration", {}).get("mode") == "required"
    from shot_inspection import needs_shot_review
    if (edit_path.exists() or required or manifest.get("continuity_events") or manifest.get("material_proofs")
            or any(needs_shot_review(s) for s in manifest.get("shots", []))):
        from focused_review import review
        try:
            edit = json.loads(edit_path.read_text())
            extra, focused = review(Path(video), manifest, edit, edit_path.parent,
                                    Path(review_dir or project / "focused-review"), audio)
            checks.update(extra)
        except (ValueError, OSError, KeyError, TypeError, ZeroDivisionError, subprocess.SubprocessError) as error:
            checks["adopted_timeline"] = False
            focused = [{"error": str(error)}]
    if sheet:
        thumb_w, thumb_h = 240, round(240 * visual["height"] / visual["width"])
        columns = 4
        frame_width = 240
        if quick:
            columns = len(evidence_times)
            thumb_w = frame_width = 384
            thumb_h = min(480, round(thumb_w * visual["height"] / visual["width"]))
        board = Image.new("RGB", (thumb_w * columns, (thumb_h+28) * math.ceil(len(evidence_times)/columns)), "#161616")
        draw = ImageDraw.Draw(board)
        with tempfile.TemporaryDirectory() as temp:
            for index, stamp in enumerate(evidence_times):
                path = Path(temp) / f"frame-{index}.png"
                result = run([os.environ.get("FFMPEG_BINARY", "ffmpeg"), "-y", "-v", "error", "-ss", str(stamp), "-i", str(video),
                              "-frames:v", "1", "-vf", f"scale={frame_width}:-2", "-threads", "1", str(path)])
                if result.returncode or not path.exists():
                    raise RuntimeError("Cannot extract evidence frame")
                x, y = index % columns * thumb_w, index // columns * (thumb_h+28)
                with Image.open(path) as frame:
                    board.paste(ImageOps.pad(frame.convert("RGB"), (thumb_w, thumb_h), color="#161616"), (x, y))
                draw.text((x+8, y+thumb_h+6), f"{stamp:.3f}s", fill="white")
        board.save(sheet)
        if quick:
            checks["sampled_frames_decode"] = True
    if quick:
        return {"quick_check_pass": all(checks.values()), "checks": checks, "scope": "sampled", "focused_review": focused,
                "frames_from_container": frames, "fps": fps, "duration_seconds": duration,
                "audio_present": audio is not None, "evidence_times": evidence_times,
                "preview_sheet": str(sheet) if sheet else None}
    return {"technical_pass": all(checks.values()), "checks": checks, "focused_review": focused,
            "sha256": hashlib.sha256(video.read_bytes()).hexdigest(), "frames": frames,
            "fps": fps, "duration_seconds": duration, "probe": metadata,
            "loudness": loudness, "evidence_times": evidence_times,
            "visual_review": "Pending actual media inspection"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--sheet", type=Path)
    parser.add_argument("--quick", action="store_true", help="快速检查规格并抽查少量实际帧")
    parser.add_argument("--edit", type=Path, help="实际采用时间线，默认在 manifest 旁读取 edit.json")
    args = parser.parse_args()
    sheet = args.sheet or (args.output.with_suffix(".jpg") if args.quick else None)
    report = measure(args.video, json.loads(args.manifest.read_text()), sheet, quick=args.quick, project=args.manifest.parent, edit_path=args.edit, review_dir=args.output.parent/"focused-review")
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")
    result = "quick_check_pass" if args.quick else "technical_pass"
    print(json.dumps({result: report[result], "checks": report["checks"]}))
    raise SystemExit(0 if report[result] else 1)
