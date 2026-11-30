"""在MA调用已配置Blender渲染保存的场景，保全帧源与技术证据。"""
import argparse
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw
from media_frames import measure_rgba_frames


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def run(command, log):
    with log.open("w") as stream:
        result = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"command exit={result.returncode}; full log: {log}")
    return {"command": command, "log": str(log), "exit_code": result.returncode}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--blend", type=Path, required=True)
    p.add_argument("--frames", type=Path, required=True)
    p.add_argument("--output", type=Path)
    p.add_argument("--output-mode", choices=["h264", "rgba_sequence"], default="h264")
    p.add_argument("--evidence", type=Path, required=True)
    p.add_argument("--start", type=int, default=1)
    p.add_argument("--count", type=int, required=True)
    p.add_argument("--width", type=int, required=True)
    p.add_argument("--height", type=int, required=True)
    p.add_argument("--fps", required=True)
    args = p.parse_args()
    fps = Fraction(args.fps)
    if args.count <= 0 or args.width <= 0 or args.height <= 0 or fps <= 0:
        raise ValueError("尺寸、帧数和fps须为正数")
    if args.output_mode == "h264" and args.output is None:
        raise ValueError("H.264主片须明确--output")
    binary = Path(os.environ["A2V_BLENDER"]).resolve(strict=True)
    blend = args.blend.resolve(strict=True)
    args.frames.mkdir(parents=True, exist_ok=True)
    args.evidence.mkdir(parents=True, exist_ok=True)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
    if list(args.frames.glob("*.png")) or args.output is not None and args.output.exists():
        raise ValueError("新版本输出路径须为空，避免混合帧")
    end = args.start + args.count - 1
    commands = []
    commands.append(run([
        str(binary), "--background", str(blend), "--python-exit-code", "1",
        "-o", str(args.frames / "frame_######"), "-F", "PNG",
        "-s", str(args.start), "-e", str(end), "-a"
    ], args.evidence / "blender-full.log"))
    expected = [args.frames / f"frame_{i:06d}.png" for i in range(args.start, end + 1)]
    actual = sorted(args.frames.glob("*.png"))
    if actual != expected:
        raise ValueError("真实源PNG编号不完整或有额外帧")
    rows = []
    for local, path in enumerate(expected):
        with Image.open(path) as im:
            im.load()
            if im.size != (args.width, args.height):
                raise ValueError(f"真实源帧尺寸不符: {path}")
        rows.append({"local_frame": local, "scene_frame": args.start + local,
                     "path": str(path), "bytes": path.stat().st_size,
                     "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    write(args.evidence / "source-frame-manifest.json", {
        "contract_version": "a2v.source-frames/1",
        "fps": str(fps), "width": args.width, "height": args.height,
        "count": len(rows), "scene_start": args.start, "frames": rows})
    if args.output_mode == "rgba_sequence":
        measured = measure_rgba_frames(expected, args.evidence, args.width, args.height,
                                       str(fps), scene_start=args.start)
        result = {
            "observed_at": datetime.now(timezone.utc).isoformat(),
            "blend": str(blend), "blend_sha256": hashlib.sha256(blend.read_bytes()).hexdigest(),
            "scene_start": args.start, "commands": commands, **measured,
        }
        write(args.evidence / "capture-result.json", result)
        print(json.dumps(result, ensure_ascii=False))
        return
    commands.append(run([
        "ffmpeg", "-nostdin", "-v", "error", "-framerate", str(fps),
        "-start_number", str(args.start), "-i", str(args.frames / "frame_%06d.png"),
        "-frames:v", str(args.count), "-an", "-c:v", "libx264", "-crf", "16",
        "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(args.output)
    ], args.evidence / "encode.log"))
    probe_command = ["ffprobe", "-v", "error", "-count_frames", "-show_streams",
                     "-show_format", "-of", "json", str(args.output)]
    with (args.evidence / "ffprobe.json").open("w") as stream, \
            (args.evidence / "ffprobe.stderr.log").open("w") as error:
        subprocess.run(probe_command, stdout=stream, stderr=error, check=True)
    probe = json.loads((args.evidence / "ffprobe.json").read_text())
    videos = [s for s in probe.get("streams", []) if s.get("codec_type") == "video"]
    if len(videos) != 1:
        raise ValueError("视频流数量不符")
    video = videos[0]
    if (int(video["nb_read_frames"]) != args.count or
            (video["width"], video["height"]) != (args.width, args.height) or
            Fraction(video["avg_frame_rate"]) != fps):
        raise ValueError("编码后帧数/尺寸/fps不符")
    commands.append(run([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(args.output),
        "-map", "0:v:0", "-f", "null", "-"
    ], args.evidence / "full-decode.log"))
    sample_frames = sorted(set([0, args.count // 4, args.count // 2,
                                args.count * 3 // 4, args.count - 1]))
    sheet = Image.new("RGB", (640 * 2, 390 * 3), "#18232b")
    draw = ImageDraw.Draw(sheet)
    for slot, local in enumerate(sample_frames):
        with Image.open(expected[local]) as im:
            sample = im.convert("RGB")
            sample.thumbnail((640, 360))
        x, y = (slot % 2) * 640, (slot // 2) * 390
        sheet.paste(sample, (x, y))
        draw.text((x + 8, y + 365), f"local frame {local} / scene {args.start + local}",
                  fill="white")
    sheet_path = args.evidence / "contact-sheet.png"
    sheet.save(sheet_path)
    result = {
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "blend": str(blend), "blend_sha256": hashlib.sha256(blend.read_bytes()).hexdigest(),
        "frames_dir": str(args.frames), "first_file": str(expected[0]),
        "scene_start": args.start, "count": args.count, "fps": str(fps),
        "width": args.width, "height": args.height, "output": str(args.output),
        "output_sha256": hashlib.sha256(args.output.read_bytes()).hexdigest(),
        "output_bytes": args.output.stat().st_size, "contact_sheet": str(sheet_path),
        "frame_manifest": str(args.evidence / "source-frame-manifest.json"),
        "frame_manifest_sha256": hashlib.sha256(
            (args.evidence / "source-frame-manifest.json").read_bytes()).hexdigest(),
        "commands": commands, "visual_review": "not_requested",
        "note": "真实全帧与完整解码已核；联系图仅为源帧索引，不触发画面审查或返工"}
    write(args.evidence / "capture-result.json", result)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
