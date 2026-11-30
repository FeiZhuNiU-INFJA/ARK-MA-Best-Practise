"""显式专项技术回归入口；常规制作使用build_blender.py，不生成预览。"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess

from PIL import Image


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def run(command, log, commands):
    with log.open("w") as stream:
        result = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT, check=False)
    entry = {"command": command, "log": str(log), "exit_code": result.returncode}
    commands.append(entry)
    write_json(log.parent / "commands.json", commands)
    if result.returncode != 0:
        raise RuntimeError(f"命令退出{result.returncode}；完整日志：{log}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--script", type=Path, required=True)
    p.add_argument("--blend", type=Path, required=True)
    p.add_argument("--previews", type=Path, required=True)
    p.add_argument("--evidence", type=Path, required=True)
    p.add_argument("--frame", type=int, action="append", required=True)
    p.add_argument("--width", type=int, required=True)
    p.add_argument("--height", type=int, required=True)
    p.add_argument("build_args", nargs=argparse.REMAINDER)
    args = p.parse_args()
    frames = sorted(set(args.frame))
    if min(frames) < 1 or args.width <= 0 or args.height <= 0:
        raise ValueError("当前样帧使用正整数Blender帧号及正尺寸")
    binary = Path(os.environ["A2V_BLENDER"]).resolve(strict=True)
    script = args.script.resolve(strict=True)
    blend = args.blend.resolve()
    previews, evidence = args.previews.resolve(), args.evidence.resolve()
    if blend.exists() or previews.exists() and any(previews.iterdir()):
        raise ValueError("完整新版本使用未占用的blend与样帧目录")
    blend.parent.mkdir(parents=True, exist_ok=True)
    previews.mkdir(parents=True, exist_ok=True)
    evidence.mkdir(parents=True, exist_ok=True)
    build_args = args.build_args[1:] if args.build_args[:1] == ["--"] else args.build_args
    commands = []
    project_builder = Path(__file__).with_name("build_blender_project.py").resolve(strict=True)
    project_manifest = evidence / "project-assets.json"
    build = [str(binary), "--background", "--python-exit-code", "1",
             "--python", str(project_builder), "--", "--script", str(script),
             "--blend", str(blend), "--manifest", str(project_manifest), "--"]
    run(build + build_args, evidence / "build-full.log", commands)
    blend = blend.resolve(strict=True)
    outputs = []
    for frame in frames:
        run([str(binary), "--background", str(blend), "--python-exit-code", "1",
             "-o", str(previews / "frame_######"), "-F", "PNG", "-f", str(frame)],
            evidence / f"render-{frame:06d}-full.log", commands)
        actual = previews / f"frame_{frame:06d}.png"
        actual = actual.resolve(strict=True)
        with Image.open(actual) as image:
            image.load()
            if image.size != (args.width, args.height):
                raise ValueError(f"实际样帧尺寸不符：{actual}")
        outputs.append({"scene_frame": frame, "path": str(actual), "bytes": actual.stat().st_size,
                        "sha256": sha256(actual), "width": args.width, "height": args.height})
    report = {
        "contract_version": "a2v.blender-preview/1", "status": "ready",
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "script": str(script), "script_sha256": sha256(script),
        "blend": str(blend), "blend_sha256": sha256(blend),
        "outputs": outputs, "commands": commands, "visual_review": "not_requested",
        "project_assets_path": str(project_manifest),
        "project_assets_sha256": sha256(project_manifest),
        "scope": "完整工程构建与指定样帧；不证明全段运动、合成或审美通过",
    }
    report_path = evidence / "preview-result.json"
    write_json(report_path, report)
    print(json.dumps({"report_path": str(report_path), **report}, ensure_ascii=False))


if __name__ == "__main__":
    main()
