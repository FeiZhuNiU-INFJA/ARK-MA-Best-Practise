"""MA全量解码：明确从0开始命名真实帧，保存输入与序列映射。"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess


def decode(source, frames, evidence):
    source, frames, evidence = map(Path, (source, frames, evidence))
    frames.mkdir(parents=True, exist_ok=False)
    evidence.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg", "-hide_banner", "-nostdin", "-v", "error", "-xerror",
        "-err_detect", "explode", "-i", str(source), "-map", "0:v:0",
        "-vsync", "0", "-start_number", "0", str(frames / "%06d.png")]
    with (evidence / "decode-frames.log").open("wb") as log:
        subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
    files = sorted(frames.glob("*.png"))
    if not files or [f.name for f in files] != [f"{i:06d}.png" for i in range(len(files))]:
        raise ValueError("解码帧序列不是完整0起编号")
    probe = subprocess.run(["ffprobe", "-v", "error", "-count_frames",
        "-show_streams", "-show_format", "-of", "json", str(source)],
        capture_output=True, text=True, check=True)
    (evidence / "decode-source.ffprobe.json").write_text(probe.stdout)
    video = next(s for s in json.loads(probe.stdout)["streams"] if s["codec_type"] == "video")
    if int(video["nb_read_frames"]) != len(files):
        raise ValueError("真实解码帧数与探测数不符")
    result = {"sampled_at": datetime.now(timezone.utc).isoformat(),
        "input_path": str(source.resolve()), "input_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "frames_dir": str(frames.resolve()), "first_file": files[0].name, "last_file": files[-1].name,
        "count": len(files), "index_origin": 0, "fps": video["r_frame_rate"],
        "time_base": video["time_base"], "command": command, "status": "pass"}
    (evidence / "decoded-frames.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--frames", required=True)
    parser.add_argument("--evidence", required=True)
    args = parser.parse_args()
    decode(args.input, args.frames, args.evidence)
