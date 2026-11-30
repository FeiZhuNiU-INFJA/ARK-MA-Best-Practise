"""MA内一次构建完整Blender工程，核资产并保全日志；不渲染预览或审画面。"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--script", type=Path, required=True)
    parser.add_argument("--blend", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("build_args", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    binary = Path(os.environ["A2V_BLENDER"]).resolve(strict=True)
    source = args.script.resolve(strict=True)
    blend = args.blend.resolve()
    evidence = args.evidence.resolve()
    if blend.exists() or evidence.exists() and any(evidence.iterdir()):
        raise ValueError("构建使用当前Session未占用的工程与证据目录")
    blend.parent.mkdir(parents=True, exist_ok=True)
    evidence.mkdir(parents=True, exist_ok=True)
    builder = Path(__file__).with_name("build_blender_project.py").resolve(strict=True)
    manifest = evidence / "project-assets.json"
    build_args = args.build_args[1:] if args.build_args[:1] == ["--"] else args.build_args
    command = [
        str(binary), "--background", "--factory-startup", "--python-exit-code", "1",
        "--python", str(builder), "--", "--script", str(source),
        "--blend", str(blend), "--manifest", str(manifest), "--", *build_args,
    ]
    log = evidence / "build-full.log"
    with log.open("w") as stream:
        result = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT, check=False)
    execution = {"command": command, "log": str(log), "exit_code": result.returncode,
                 "filtered": False}
    write_json(evidence / "commands.json", [execution])
    if result.returncode != 0:
        raise RuntimeError(f"构建退出{result.returncode}；完整日志：{log}")
    assets = json.loads(manifest.read_text())
    if assets["status"] != "ready" or assets["blend_sha256"] != sha256(blend):
        raise ValueError("真实工程与资产清单不符")
    report = {
        "contract_version": "a2v.blender-build/1", "status": "ready",
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "script": str(source), "script_sha256": sha256(source),
        "blend": str(blend), "blend_sha256": sha256(blend),
        "project_assets_path": str(manifest), "project_assets_sha256": sha256(manifest),
        "commands": [execution], "visual_review": "not_requested",
        "scope": "一次构建及资产字节打包；无预览、无生成画面审查",
    }
    report_path = evidence / "build-result.json"
    write_json(report_path, report)
    print(json.dumps({"report_path": str(report_path), **report}, ensure_ascii=False))


if __name__ == "__main__":
    main()
