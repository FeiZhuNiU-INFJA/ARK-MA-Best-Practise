"""本技能各renderer共用真实PNG测量、编码和完整解码；不实现绘制。"""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw


def run(command, log):
    with Path(log).open("w") as stream:
        result = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f"exit_code={result.returncode}; full_log={log}")
    return {"command": command, "exit_code": result.returncode, "log": str(log)}


def encode_frames(frames, output, evidence, count, width, height, fps):
    frames, output, evidence = map(Path, (frames, output, evidence))
    evidence.mkdir(parents=True, exist_ok=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    expected = [frames / f"{index:06d}.png" for index in range(count)]
    if sorted(frames.glob("*.png")) != expected:
        raise ValueError("PNG序列编号或数量不符")
    rows = []
    for index, path in enumerate(expected):
        with Image.open(path) as image:
            image.load()
            if image.size != (width, height):
                raise ValueError(f"PNG尺寸不符: {path}")
        rows.append({"local_frame": index, "frame": index, "path": str(path), "bytes": path.stat().st_size,
                     "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    manifest = evidence / "source-frame-manifest.json"
    manifest.write_text(json.dumps({"contract_version": "a2v.source-frames/1",
                                   "count": count, "fps": fps, "width": width,
                                   "height": height, "frames": rows}, indent=2)+"\n")
    commands = [run(["ffmpeg", "-nostdin", "-v", "error", "-framerate", fps,
                     "-i", str(frames / "%06d.png"), "-frames:v", str(count), "-an",
                     "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
                     "-movflags", "+faststart", str(output)], evidence / "encode.log")]
    probe_path = evidence / "ffprobe.json"
    with probe_path.open("w") as stream, (evidence / "ffprobe.stderr.log").open("w") as error:
        subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_streams",
                        "-show_format", "-of", "json", str(output)],
                       stdout=stream, stderr=error, check=True)
    probe = json.loads(probe_path.read_text())
    videos = [stream for stream in probe.get("streams", []) if stream.get("codec_type") == "video"]
    if len(videos) != 1:
        raise ValueError("视频流数量不符")
    video = videos[0]
    if (int(video["nb_read_frames"]) != count or (video["width"], video["height"]) != (width, height)
            or Fraction(video["avg_frame_rate"]) != Fraction(fps)):
        raise ValueError("成片帧数、尺寸或fps不符")
    commands.append(run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-err_detect", "explode",
                         "-i", str(output), "-map", "0:v:0", "-f", "null", "-"], evidence / "decode.log"))
    sheet = Image.new("RGB", (width * 2, (height + 30) * 3), "#101828")
    draw = ImageDraw.Draw(sheet)
    for slot, index in enumerate(sorted(set([0, count // 4, count // 2, count * 3 // 4, count - 1]))):
        x, y = (slot % 2) * width, (slot // 2) * (height + 30)
        with Image.open(expected[index]) as image:
            sheet.paste(image.convert("RGB"), (x, y))
        draw.text((x + 8, y + height + 4), f"frame {index}", fill="white")
    sheet_path = evidence / "contact-sheet.png"
    sheet.save(sheet_path)
    return {"output": str(output), "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
            "bytes": output.stat().st_size, "count": count, "width": width, "height": height,
            "fps": str(Fraction(fps)), "duration_seconds": float(Fraction(count) / Fraction(fps)),
            "frame_manifest": str(manifest),
            "frame_manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
            "contact_sheet": str(sheet_path),
            "decode_status": "pass", "commands": commands, "visual_review": "not_requested"}


def measure_rgba_frames(files, evidence, width, height, fps, alpha_mode="straight", scene_start=None):
    """完整读取真实RGBA序列并给透明/可见样本与清单，不转为丢alpha的视频。"""
    files, evidence = [Path(path) for path in files], Path(evidence)
    if not files or Fraction(fps) <= 0 or min(width, height) <= 0:
        raise ValueError("RGBA序列、尺寸与fps须有效")
    if alpha_mode not in ("straight", "premultiplied"):
        raise ValueError("alpha_mode须明确")
    evidence.mkdir(parents=True, exist_ok=True)
    rows, visible, transparent = [], False, False
    for index, path in enumerate(files):
        with Image.open(path) as image:
            image.load()
            if image.mode != "RGBA" or image.size != (width, height):
                raise ValueError(f"真实帧不是目标RGBA规格: {path}")
            minimum, maximum = image.getchannel("A").getextrema()
            visible = visible or maximum > 0
            transparent = transparent or minimum < 255
        rows.append({"local_frame": index, "frame": index, "path": str(path), "bytes": path.stat().st_size,
                     "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                     "alpha_min": minimum, "alpha_max": maximum})
        if scene_start is not None:
            if type(scene_start) is not int:
                raise ValueError("scene_start须为整数")
            rows[-1]["scene_frame"] = scene_start + index
    if not visible or not transparent:
        raise ValueError("透明层须有实际可见内容与透明像素；全透明或全不透明不满足")
    manifest = evidence / "source-frame-manifest.json"
    manifest.write_text(json.dumps({
        "contract_version": "a2v.source-frames/1",
        "count": len(files), "width": width, "height": height,
        "fps": str(Fraction(fps)), "pixel_mode": "RGBA", "alpha_mode": alpha_mode,
        "scene_start": scene_start,
        "frames": rows,
    }, ensure_ascii=False, indent=2) + "\n")
    sheet = Image.new("RGB", (width * 2, (height + 30) * 3), "#101828")
    draw = ImageDraw.Draw(sheet)
    samples = sorted(set([0, len(files) // 4, len(files) // 2, len(files) * 3 // 4, len(files) - 1]))
    for slot, index in enumerate(samples):
        x, y = slot % 2 * width, slot // 2 * (height + 30)
        background = Image.new("RGBA", (width, height), "#d8d8d8")
        checker = ImageDraw.Draw(background)
        for row in range(0, height, 24):
            for col in range(0, width, 24):
                if (row // 24 + col // 24) % 2:
                    checker.rectangle((col, row, col + 23, row + 23), fill="#f3f3f3")
        with Image.open(files[index]) as image:
            background.alpha_composite(image)
        sheet.paste(background.convert("RGB"), (x, y))
        draw.text((x + 8, y + height + 4), f"local frame {index}", fill="white")
    sheet_path = evidence / "contact-sheet.png"
    sheet.save(sheet_path)
    return {
        "output_kind": "rgba_sequence", "frames_dir": str(files[0].parent),
        "first_file": str(files[0]), "count": len(files), "width": width, "height": height,
        "fps": str(Fraction(fps)), "alpha_mode": alpha_mode,
        "duration_seconds": float(Fraction(len(files)) / Fraction(fps)),
        "frame_manifest": str(manifest),
        "frame_manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
        "contact_sheet": str(sheet_path),
        "decode_status": "pass", "alpha_channel_status": "pass",
        "scope": "真实逐PNG解码与alpha数值；不证明遮挡、跟踪或合成边缘",
        "visual_review": "not_requested",
    }
