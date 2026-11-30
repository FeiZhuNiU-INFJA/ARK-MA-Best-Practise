"""MA实际底片局部波纹/色差处理；完整RGB源帧，不生成主体或声音。"""
import argparse
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import subprocess

import cv2
import numpy as np
from PIL import Image


def sha(path):
    with Path(path).open("rb") as stream:
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
        return digest.hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    spec = json.loads(args.spec.read_text())
    if spec["contract_version"] != "a2v.surface-job/1":
        raise ValueError("surface合同版本无效")
    source = Path(spec["source_video"])
    if sha(source) != spec["source_sha256"]:
        raise ValueError("surface源视频hash不符")
    out = args.output_dir
    out.mkdir(parents=True, exist_ok=False)
    folder = out / "frames"
    folder.mkdir()
    commands = []

    def run(label, command):
        stdout, stderr = out / (label+".stdout.log"), out / (label+".stderr.log")
        with stdout.open("w") as a, stderr.open("w") as b:
            result = subprocess.run([str(x) for x in command], stdout=a, stderr=b)
        commands.append({"command": [str(x) for x in command], "exit_code": result.returncode,
                         "stdout": str(stdout), "stderr": str(stderr)})
        if result.returncode:
            save(out / "failed-commands.json", commands)
            raise RuntimeError(f"{label}: exit {result.returncode}; stderr={stderr}")
        return stdout

    probe = json.loads(run("source-probe", ["ffprobe", "-v", "error", "-count_frames",
        "-show_streams", "-of", "json", source]).read_text())
    video = next(s for s in probe["streams"] if s["codec_type"] == "video")
    canvas = spec["canvas"]
    width, height, count = canvas["width"], canvas["height"], canvas["count"]
    fps = Fraction(canvas["fps"])
    source_window, target = spec["source_frames"], spec["target_frames"]
    start, end = source_window["start"], source_window["end"]
    if (any(type(v) is not int or v <= 0 for v in (width, height, count)) or fps <= 0
            or (video["width"], video["height"]) != (width, height)
            or Fraction(video["avg_frame_rate"]) != fps
            or Fraction(video["r_frame_rate"]) != fps
            or not 0 <= start < end <= int(video["nb_read_frames"])
            or end-start != count or target["start"] < 0
            or target["end"]-target["start"] != count):
        raise ValueError("surface源实际尺寸/fps/帧窗与目标不一致")
    for effect in spec["effects"]:
        a, b = effect["frames"]["start"], effect["frames"]["end"]
        if not 0 <= a < b <= count or b-a < 3:
            raise ValueError("surface效果局部帧窗无效")
        if effect["kind"] not in ("shockwave", "chromatic"):
            raise ValueError("surface仅支持shockwave/chromatic")
        if not 0 <= effect.get("strength_px", 12) <= 64:
            raise ValueError("surface.strength_px须在0至64之间")
        if effect["kind"] == "shockwave" and effect.get("band_px", 40) <= 0:
            raise ValueError("shockwave.band_px须正数")
    for region in spec.get("protected_regions", []):
        a, b = region["frames"]["start"], region["frames"]["end"]
        x0, y0, x1, y1 = region["rect_px"]
        if not 0 <= a < b <= count or not 0 <= x0 < x1 <= width or not 0 <= y0 < y1 <= height:
            raise ValueError("surface保护窗/保护矩形无效")
    yy, xx = np.mgrid[:height, :width].astype(np.float32)
    maps = {}
    for index, effect in enumerate(spec["effects"]):
        if effect["kind"] == "shockwave":
            cx, cy = effect["center_px"]
            dx, dy = xx-cx, yy-cy
            distance = np.sqrt(dx*dx+dy*dy)
            safe = np.maximum(distance, .001)
            maps[index] = (distance, dx/safe, dy/safe)
    cap = cv2.VideoCapture(str(source))
    rows, changed, protected_equal, decoded = [], 0, True, 0
    try:
        for source_frame in range(end):
            ok, original = cap.read()
            if not ok:
                raise ValueError(f"surface源视频解码失败frame={source_frame}")
            decoded += 1
            if source_frame < start:
                continue
            local = source_frame-start
            pixels = original.copy()
            for index, effect in enumerate(spec["effects"]):
                a, b = effect["frames"]["start"], effect["frames"]["end"]
                if not a <= local < b:
                    continue
                progress = (local-a)/(b-a-1)
                envelope = math.sin(math.pi*progress)**2
                strength = effect.get("strength_px", 12)*envelope
                if effect["kind"] == "shockwave":
                    distance, ux, uy = maps[index]
                    radius = effect.get("radius_px", max(width, height)) * progress
                    band = effect.get("band_px", 40)
                    offset = strength*np.exp(-((distance-radius)/band)**2)
                    pixels = cv2.remap(pixels, xx-ux*offset, yy-uy*offset,
                                       cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
                else:
                    direction = math.radians(effect.get("direction_deg", 0))
                    dx, dy = math.cos(direction)*strength, math.sin(direction)*strength
                    blue = cv2.remap(pixels[..., 0], xx-dx, yy-dy, cv2.INTER_CUBIC,
                                     borderMode=cv2.BORDER_REFLECT_101)
                    red = cv2.remap(pixels[..., 2], xx+dx, yy+dy, cv2.INTER_CUBIC,
                                    borderMode=cv2.BORDER_REFLECT_101)
                    pixels = np.stack((blue, pixels[..., 1], red), axis=-1)
            for region in spec.get("protected_regions", []):
                a, b = region["frames"]["start"], region["frames"]["end"]
                if a <= local < b:
                    x0, y0, x1, y1 = region["rect_px"]
                    pixels[y0:y1, x0:x1] = original[y0:y1, x0:x1]
                    protected_equal &= bool(np.array_equal(pixels[y0:y1, x0:x1], original[y0:y1, x0:x1]))
            different = int(np.count_nonzero(np.any(pixels != original, axis=2)))
            changed += different > 0
            path = folder / f"{local:06d}.png"
            Image.fromarray(cv2.cvtColor(pixels, cv2.COLOR_BGR2RGB), "RGB").save(path)
            with Image.open(path) as check:
                check.load()
                if check.size != (width, height) or check.mode != "RGB":
                    raise ValueError("surface保存帧解码规格错误")
            rows.append({"local_frame": local, "frame": local, "source_frame": source_frame,
                         "path": str(path.resolve()), "bytes": path.stat().st_size,
                         "sha256": sha(path), "changed_pixels": different})
    finally:
        cap.release()
    if len(rows) != count or not changed or not protected_equal:
        raise ValueError("surface必须完整输出、实际改变源画面并保指定区域")
    manifest = {"contract_version": "a2v.source-frames/1", **canvas, "fps": str(fps),
                "pixel_mode": "RGB", "alpha_mode": "opaque", "frames": rows}
    save(out / "source-frame-manifest.json", manifest)
    movie = out / "surface.mp4"
    run("encode", ["ffmpeg", "-nostdin", "-v", "error", "-framerate", fps,
        "-i", folder/"%06d.png", "-frames:v", count, "-c:v", "libx264", "-crf", 0,
        "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart", movie])
    measured = json.loads(run("output-probe", ["ffprobe", "-v", "error", "-count_frames",
        "-show_streams", "-of", "json", movie]).read_text())
    v = next(s for s in measured["streams"] if s["codec_type"] == "video")
    if ((v["width"], v["height"]) != (width, height) or int(v["nb_read_frames"]) != count
            or Fraction(v["avg_frame_rate"]) != fps):
        raise ValueError("surface编码后规格错误")
    run("decode", ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", movie, "-f", "null", "-"])
    result = {"contract_version": "a2v.surface-result/1", "layer_id": spec["layer_id"],
        "purpose": spec["purpose"], "spec_path": str(args.spec.resolve()), "spec_sha256": sha(args.spec),
        "source_video": str(source), "source_sha256": sha(source), "source_frames": source_window,
        "target_frames": target, "canvas": canvas, "decoded_source_frames": decoded,
        "changed_frames": changed, "protected_pixels_equal": protected_equal,
        "frame_manifest": str((out/"source-frame-manifest.json").resolve()),
        "frame_manifest_sha256": sha(out/"source-frame-manifest.json"),
        "video_path": str(movie.resolve()), "video_sha256": sha(movie),
        "source_kind": "video", "audio_policy": "discard_layer_preserve_base",
        "effect_kinds": sorted({e["kind"] for e in spec["effects"]}), "commands": commands,
        "decode_status": "pass", "visual_review": "not_requested",
        "executed_at": datetime.now(timezone.utc).isoformat(),
        "result_path": str((out/"result.json").resolve())}
    save(out/"result.json", result)
    print(json.dumps({**result, "result_sha256": sha(out/"result.json")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
