"""按实际解码帧表抽样，交付精确路径、PTS、源时间与概览图；不判断内容。"""
import argparse
from bisect import bisect_left
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw


def digest(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def command(args, output, error):
    with Path(output).open("w") as stdout, Path(error).open("w") as stderr:
        result = subprocess.run(args, stdout=stdout, stderr=stderr)
    if result.returncode:
        raise RuntimeError(
            f"exit_code={result.returncode}; stdout={output}; stderr={error}"
        )
    return {"parameters": args, "exit_code": result.returncode,
            "output_path": str(output), "error_path": str(error)}


def extract(source, output_dir, times=None, count=None):
    source, output_dir = Path(source).resolve(strict=True), Path(output_dir).resolve()
    if not source.is_file():
        raise ValueError("source必须是实际视频文件")
    if output_dir == source.parent or source.is_relative_to(output_dir):
        raise ValueError("证据目录必须与输入原件目录分开")
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = output_dir / "frame-manifest.json"
    if manifest_path.exists() or list(output_dir.glob("*.png")):
        raise ValueError("该目录已有抽帧证据；请传入新版本目录")
    tools = [command(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json",
         str(source)], output_dir / "source-probe.json", output_dir / "source-probe.stderr.log"
    ), command(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_frames",
         "-show_entries", "frame=best_effort_timestamp,best_effort_timestamp_time",
         "-of", "json", str(source)],
        output_dir / "source-frame-table.json", output_dir / "source-frame-table.stderr.log"
    )]
    probe = json.loads((output_dir / "source-probe.json").read_text())
    videos = [row for row in probe.get("streams", []) if row.get("codec_type") == "video"]
    table = json.loads((output_dir / "source-frame-table.json").read_text()).get("frames", [])
    if not videos or not table:
        raise ValueError("没有可用的视频流或真实帧表")
    video = videos[0]
    time_base = Fraction(video["time_base"])
    if any(row.get("best_effort_timestamp") is None for row in table):
        raise ValueError("帧表缺少实际PTS，不能用平均fps代替")
    pts = [int(row["best_effort_timestamp"]) for row in table]
    seconds = [(value - pts[0]) * time_base for value in pts]
    if any(right < left for left, right in zip(seconds, seconds[1:])):
        raise ValueError("帧显示时刻不单调")
    if times is not None:
        requested = [Fraction(str(value)) for value in times]
    else:
        if not isinstance(count, int) or count < 2:
            raise ValueError("count至少为2")
        requested = [seconds[-1] * index / (count - 1) for index in range(count)]
    if not requested or any(value < 0 or value > seconds[-1] for value in requested):
        raise ValueError(f"请求秒数必须位于0至最后可见帧{float(seconds[-1])}之间")
    selected = {}
    for value in requested:
        right = bisect_left(seconds, value)
        candidates = [index for index in (right - 1, right) if 0 <= index < len(seconds)]
        index = min(candidates, key=lambda item: (abs(seconds[item] - value), item))
        selected.setdefault(index, []).append(float(value))
    indices = sorted(selected)
    selector = "+".join(f"eq(n\\,{index})" for index in indices)
    tools.append(command(
        ["ffmpeg", "-nostdin", "-v", "error", "-i", str(source), "-map", "0:v:0",
         "-vf", f"select={selector}", "-vsync", "0",
         "-frames:v", str(len(indices)), "-start_number", "0",
         str(output_dir / "%06d.png")],
        output_dir / "extract.stdout.log", output_dir / "extract.stderr.log"
    ))
    paths = [output_dir / f"{slot:06d}.png" for slot in range(len(indices))]
    if sorted(output_dir.glob("*.png")) != paths:
        raise ValueError("实际抽帧文件数量或序列不符")
    frames = []
    for slot, (index, path) in enumerate(zip(indices, paths)):
        with Image.open(path) as image:
            image.load()
            width, height = image.size
        frames.append({
            "evidence_id": f"frame_{slot:06d}", "path": str(path),
            "requested_seconds": selected[index],
            "locator": {"frame_index": index, "pts": pts[index],
                        "time_base": str(time_base), "source_seconds": float(seconds[index])},
            "width": width, "height": height, "bytes": path.stat().st_size,
            "sha256": digest(path), "inspection": "not_inspected"
        })
    columns, thumb_width, thumb_height, caption_height = 3, 320, 180, 32
    rows = (len(frames) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * thumb_width, rows * (thumb_height + caption_height)),
                      "#101828")
    draw = ImageDraw.Draw(sheet)
    for slot, frame in enumerate(frames):
        x, y = slot % columns * thumb_width, slot // columns * (thumb_height + caption_height)
        with Image.open(frame["path"]) as image:
            thumbnail = image.convert("RGB")
            thumbnail.thumbnail((thumb_width, thumb_height))
            sheet.paste(thumbnail, (x + (thumb_width - thumbnail.width) // 2,
                                    y + (thumb_height - thumbnail.height) // 2))
        locator = frame["locator"]
        draw.text((x + 6, y + thumb_height + 6),
                  f"frame {locator['frame_index']}  source {locator['source_seconds']:.6f}s",
                  fill="white")
    sheet_path = output_dir / "contact-sheet.jpg"
    sheet.save(sheet_path, quality=90)
    report = {
        "contract_version": "a2v.material-frames/1",
        "source": {"path": str(source), "bytes": source.stat().st_size,
                   "sha256": digest(source), "video_stream_index": video["index"],
                   "time_base": str(time_base), "first_video_pts": pts[0],
                   "decoded_frame_count": len(table),
                   "last_frame_source_seconds": float(seconds[-1])},
        "method": "nearest_display_frame_from_actual_pts_decode_from_start",
        "frames": frames, "contact_sheet": str(sheet_path),
        "manifest_path": str(manifest_path), "tools": tools,
        "visual_inspection": "pending", "audio_inspection": "not_performed"
    }
    manifest_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True)
    parser.add_argument("--output-dir", required=True)
    sampling = parser.add_mutually_exclusive_group(required=True)
    sampling.add_argument("--times", help="源显示秒列表，用逗号分隔，支持小数")
    sampling.add_argument("--count", type=int, help="首帧至最后可见帧的均匀概览预算，至少2")
    args = parser.parse_args()
    report = extract(args.source, args.output_dir,
                     times=args.times.split(",") if args.times is not None else None,
                     count=args.count)
    print(json.dumps(report, ensure_ascii=False, indent=2))
