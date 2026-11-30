"""Save the last displayed source frame of a chosen half-open source range."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def extract(source, start_frame, end_frame_exclusive, output, evidence):
    if not 0 <= start_frame < end_frame_exclusive:
        raise ValueError("源帧范围必须是非空的零起半开区间")
    if output.suffix.lower() != ".png" or evidence.suffix.lower() != ".json":
        raise ValueError("边界图使用PNG，来源记录使用JSON")
    if output.exists() or evidence.exists():
        raise ValueError("新边界版本的图像与来源记录路径须为空")

    source = source.resolve(strict=True)
    source_sha256 = sha256(source)
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_frames", "-show_streams",
         "-show_entries", "stream=time_base:frame=best_effort_timestamp", "-of", "json", str(source)],
        check=True, capture_output=True, text=True,
    )
    stream_info = json.loads(probe.stdout)
    frames = stream_info.get("frames", [])
    if end_frame_exclusive > len(frames):
        raise ValueError(f"结束帧 {end_frame_exclusive} 超出实际解码的 {len(frames)} 帧")
    selected_frame = end_frame_exclusive - 1
    timestamp = frames[selected_frame].get("best_effort_timestamp")
    if timestamp is None:
        raise ValueError("选定源帧缺少显示时间戳")

    output.parent.mkdir(parents=True, exist_ok=True)
    evidence.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        image = Path(temporary) / "boundary.png"
        filter_expression = f"select=eq(n\\,{selected_frame})"
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-nostdin", "-v", "error", "-xerror", "-i", str(source),
             "-map", "0:v:0", "-vf", filter_expression, "-frames:v", "1",
             "-c:v", "png", "-threads:v", "1", str(image)],
            check=True,
        )
        if not image.is_file() or not image.stat().st_size:
            raise RuntimeError("未得到选定的真实源帧")
        if sha256(source) != source_sha256:
            raise RuntimeError("提取期间源片已变更")
        record = {
            "contract_version": "a2v.used-boundary/1",
            "source_path": str(source),
            "source_sha256": source_sha256,
            "source_use_frames": {"start": start_frame, "end": end_frame_exclusive},
            "source_frame_index": selected_frame,
            "source_pts": int(timestamp),
            "source_time_base": stream_info["streams"][0]["time_base"],
            "image_path": str(output.resolve()),
            "image_sha256": sha256(image),
        }
        encoded = json.dumps(record, ensure_ascii=False, indent=2) + "\n"
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=evidence.parent, delete=False
        ) as temporary_record:
            record_path = Path(temporary_record.name)
            temporary_record.write(encoded)
        try:
            image.replace(output)
            record_path.replace(evidence)
        finally:
            record_path.unlink(missing_ok=True)
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--start-frame", type=int, required=True)
    parser.add_argument("--end-frame-exclusive", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args()
    result = extract(args.input, args.start_frame, args.end_frame_exclusive, args.output, args.evidence)
    print(json.dumps(result, ensure_ascii=False))
