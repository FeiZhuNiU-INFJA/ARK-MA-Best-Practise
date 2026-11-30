"""MA完整修复验证：沿用已完成负对照证据；正常构建/依赖/样帧/短窗编码。"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--original", type=Path, required=True)
    p.add_argument("--fixed", type=Path, required=True)
    p.add_argument("--helper", type=Path, required=True)
    p.add_argument("--capture", type=Path, required=True)
    p.add_argument("--inspect", type=Path, required=True)
    p.add_argument("--negative-log", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    out = args.output
    source, evidence = out / "source", out / "evidence"
    source.mkdir(parents=True, exist_ok=True)
    evidence.mkdir(parents=True, exist_ok=True)
    copied = {}
    for role in ("original", "fixed", "helper", "capture", "inspect"):
        path = getattr(args, role).resolve(strict=True)
        target = source / f"{role}.py"
        shutil.copyfile(path, target)
        copied[role] = {"path": str(target), "sha256": sha(target), "input_sha256": sha(path)}
    builder = args.helper.resolve(strict=True).with_name("build_blender_project.py").resolve(strict=True)
    builder_copy = source / "build_blender_project.py"
    shutil.copyfile(builder, builder_copy)
    copied["project_builder"] = {
        "path": str(builder_copy), "sha256": sha(builder_copy), "input_sha256": sha(builder),
    }
    shutil.copyfile(Path(__file__), source / "verify.py")
    prior_log = source / "prior-negative-control.log"
    shutil.copyfile(args.negative_log.resolve(strict=True), prior_log)
    if sha(Path(copied["original"]["path"])) != "22832ef2c62636a1c609c47507c97da15cc7c54cc1f02882c670eef647ca1b2c":
        raise ValueError("原稿不是前次MA负对照的同一转录源码")
    if sha(prior_log) != "4fd6977f562c4feaf526d230221ff413178c98d434d2fa04c122eac683a9f0b6":
        raise ValueError("沿用的负对照日志字节不符")
    commands = []

    def invoke(command, name, expected=0):
        log = evidence / f"{name}.log"
        with log.open("w") as stream:
            result = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT, check=False)
        record = {"name": name, "command": command, "exit_code": result.returncode,
                  "expected_exit_code": expected, "log": str(log), "log_sha256": sha(log)}
        commands.append(record)
        if result.returncode != expected:
            raise RuntimeError(f"诊断预期不符；完整日志：{log}")
        return log

    binary, python = os.environ["A2V_BLENDER"], os.environ["A2V_PYTHON"]
    blend = out / "fixed.blend"
    invoke([
        python, copied["helper"]["path"], "--script", copied["fixed"]["path"],
        "--blend", str(blend), "--previews", str(out / "previews"),
        "--evidence", str(evidence / "preview"), "--frame", "1", "--frame", "60",
        "--frame", "110", "--width", "1920", "--height", "1080", "--",
        "--shot", "pour", "--blend", str(blend), "--count", "120",
        "--width", "1920", "--height", "1080", "--samples", "32",
    ], "fixed-build-and-previews")
    preview_path = evidence / "preview/preview-result.json"
    preview = json.loads(preview_path.read_text())
    if preview["status"] != "ready" or [v["scene_frame"] for v in preview["outputs"]] != [1, 60, 110]:
        raise ValueError("正常入口未返回指定真实样帧")
    if any(c["exit_code"] != 0 for c in preview["commands"]):
        raise ValueError("正常入口存在非0子命令")
    for item in preview["outputs"]:
        path = Path(item["path"])
        if sha(path) != item["sha256"] or path.stat().st_size != item["bytes"]:
            raise ValueError("样帧路径或真实字节不符")
    invoke([binary, "--background", str(blend), "--python-exit-code", "1",
            "--python", copied["inspect"]["path"], "--", str(evidence / "scene-dependencies.json")],
           "fixed-scene-dependencies")
    dependencies = json.loads((evidence / "scene-dependencies.json").read_text())
    if dependencies["status"] != "pass" or dependencies["blend_sha256"] != sha(blend):
        raise ValueError("实际blend镜头依赖不符")
    invoke([
        python, copied["capture"]["path"], "--blend", str(blend),
        "--frames", str(out / "source/short-window-frames"), "--output",
        str(out / "short-window.mp4"), "--evidence", str(evidence / "capture"),
        "--start", "1", "--count", "3", "--width", "1920", "--height", "1080",
        "--fps", "30/1",
    ], "fixed-short-window-capture")
    capture_path = evidence / "capture/capture-result.json"
    capture = json.loads(capture_path.read_text())
    if capture["count"] != 3 or any(c["exit_code"] != 0 for c in capture["commands"]):
        raise ValueError("短窗全帧生产未完成")
    checks = [
        {"case": "prior_negative_control_source_and_log_same_bytes", "status": "pass",
         "scope": "前次MA负对照证据复用；本次不重新执行原稿"},
        {"case": "fixed_complete_scene_build", "status": "pass"},
        {"case": "sparse_previews_1_60_110_real_paths_and_hashes", "status": "pass"},
        {"case": "full_logs_preserve_real_return_codes", "status": "pass"},
        {"case": "three_contiguous_1080p_frames_encoding_and_full_decode", "status": "pass"},
        {"case": "actual_blend_camera_hidden_bottle_and_pour_background_restored", "status": "pass"},
    ]
    report = {
        "status": "pass", "observed_at": datetime.now(timezone.utc).isoformat(),
        "scope": "修复诊断与短窗技术验证；不证明4秒全段、语音字幕、广告、审美或真人接点",
        "commands": commands, "checks": checks, "copied_sources": copied,
        "previous_negative_control": {"session_id": "sesn-20261122212908-slejnkhmpt",
                                      "expected_exit": 1, "executions_this_session": 0,
                                      "log": str(prior_log), "log_sha256": sha(prior_log)},
        "positive_command_exits": [c["exit_code"] for c in commands],
        "preview_report": {"path": str(preview_path), "sha256": sha(preview_path)},
        "capture_report": {"path": str(capture_path), "sha256": sha(capture_path)},
        "preview_outputs": preview["outputs"],
    }
    report_path = out / "repair-regression.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"report_path": str(report_path), **report}, ensure_ascii=False))


if __name__ == "__main__":
    main()
