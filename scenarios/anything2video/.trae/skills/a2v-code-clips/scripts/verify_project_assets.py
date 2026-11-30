"""MA单次完整验证：生产同源瓶体、相对贴图/字体、迁移工程及真实连续渲染。"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import zipfile

from fontTools.ttLib import TTCollection


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--package", type=Path, required=True)
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    output = args.output.resolve()
    source = output / "source/projects/path-regression"
    evidence = output / "source/evidence/path-regression"
    cache = Path(os.environ["A2V_WORK_DIR"]) / "v028-project-path-regression"
    source.mkdir(parents=True, exist_ok=True)
    evidence.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    copied = {}
    names = (
        "build_blender_preview.py", "build_blender_project.py", "capture_blender.py",
        "build_scene.py", "original-build_scene.py", "make_label.py",
        "original-make_label.py", "inspect_packed_project.py", "failure-source.json",
        "verify_project_assets.py",
    )
    package = args.package.resolve(strict=True)
    shutil.copyfile(package, source / "input-source-package.zip")
    with zipfile.ZipFile(package) as archive:
        if set(archive.namelist()) != set(names):
            raise ValueError("候选源包文件名与当前合同不符")
        for name in names:
            content = archive.read(name)
            target = source / name
            target.write_bytes(content)
            copied[name] = {"path": str(target), "sha256": sha(target),
                            "input_sha256": hashlib.sha256(content).hexdigest()}
    if (source / "verify_project_assets.py").read_bytes() != Path(__file__).read_bytes():
        raise ValueError("执行核验入口与包内入口不是同一字节")
    runtime = json.loads(args.runtime.read_text())
    shutil.copyfile(args.runtime, evidence / "runtime-capabilities.json")
    assets = cache / "assets"
    assets.mkdir()
    font_files = (
        ("NotoSerifCJK-Bold.ttc", "NotoSerifCJKsc-Bold.otf"),
        ("NotoSerifCJK-Regular.ttc", "NotoSerifCJKsc-Regular.otf"),
        ("NotoSansCJK-Regular.ttc", "NotoSansCJKsc-Regular.otf"),
    )
    for collection_name, output_name in font_files:
        collection = TTCollection("/usr/share/fonts/opentype/noto/" + collection_name)
        family = collection.fonts[2]["name"].getDebugName(1)
        if "CJK SC" not in family:
            raise ValueError("已观测的简体中文字体位置不符")
        collection.fonts[2].save(assets / output_name)
    commands = []
    python, binary = os.environ["A2V_PYTHON"], os.environ["A2V_BLENDER"]

    def invoke(command, name, cwd=cache):
        log = evidence / (name + ".log")
        with log.open("w") as stream:
            result = subprocess.run(command, cwd=cwd, stdout=stream, stderr=subprocess.STDOUT)
        commands.append({
            "name": name, "command": command, "cwd": str(cwd),
            "exit_code": result.returncode, "log": str(log), "log_sha256": sha(log),
        })
        (evidence / "commands.json").write_text(
            json.dumps(commands, ensure_ascii=False, indent=2) + "\n")
        if result.returncode != 0:
            raise RuntimeError(f"单次验证命令退出{result.returncode}；完整日志：{log}")

    invoke([
        python, str(source / "make_label.py"),
        "--serif-bold", "assets/NotoSerifCJKsc-Bold.otf",
        "--serif", "assets/NotoSerifCJKsc-Regular.otf",
        "--sans", "assets/NotoSansCJKsc-Regular.otf",
        "--output", "assets/label.png",
    ], "make-label")
    blend = source / "built/scene.blend"
    previews = output / "references/path-regression-previews"
    invoke([
        python, str(source / "build_blender_preview.py"),
        "--script", str(source / "build_scene.py"), "--blend", str(blend),
        "--previews", str(previews), "--evidence", str(evidence / "preview"),
        "--frame", "1", "--frame", "100", "--frame", "144",
        "--width", "1920", "--height", "1080", "--",
        "--shot", "endcard", "--blend", str(blend),
        "--label", "assets/label.png", "--serif-bold", "assets/NotoSerifCJKsc-Bold.otf",
        "--serif-regular", "assets/NotoSerifCJKsc-Regular.otf",
        "--count", "144", "--samples", "16",
    ], "build-packed-production-scene")
    preview_path = evidence / "preview/preview-result.json"
    preview = json.loads(preview_path.read_text())
    manifest_path = Path(preview["project_assets_path"])
    manifest = json.loads(manifest_path.read_text())
    relocated = source / "relocated/scene.blend"
    relocated.parent.mkdir()
    shutil.copyfile(blend, relocated)
    retained = source / "original-assets"
    shutil.move(str(assets), str(retained))
    inspection_path = evidence / "relocated-assets.json"
    invoke([
        binary, "--background", str(relocated), "--python-exit-code", "1",
        "--python", str(source / "inspect_packed_project.py"), "--",
        "--manifest", str(manifest_path), "--output", str(inspection_path),
    ], "inspect-relocated-packed-project")
    inspection = json.loads(inspection_path.read_text())
    invoke([
        python, str(source / "capture_blender.py"), "--blend", str(relocated),
        "--frames", str(source / "relocated-frames"),
        "--output", str(output / "clips/relocated-path-regression.mp4"),
        "--evidence", str(evidence / "capture"), "--start", "100", "--count", "3",
        "--width", "1920", "--height", "1080", "--fps", "24/1",
    ], "capture-relocated-packed-project")
    capture_path = evidence / "capture/capture-result.json"
    capture = json.loads(capture_path.read_text())
    checks = {
        "runtime_actual_blender_report_preserved": bool(runtime["blender"]["validated_render_settings"])
            and sha(evidence / "runtime-capabilities.json") == sha(args.runtime),
        "same_production_geometry_source_only_save_authority_changed":
            (source / "original-build_scene.py").read_text().replace(
                '    bpy.ops.wm.save_as_mainfile(filepath=str(args.blend))',
                "    # 完整构建入口在当前进程中打包实际资产并统一保存工程。",
            ) == (source / "build_scene.py").read_text(),
        "all_source_bytes_preserved": all(v["sha256"] == v["input_sha256"] for v in copied.values()),
        "all_commands_exit_zero": all(c["exit_code"] == 0 for c in commands),
        "three_real_1080p_keyframes": [v["scene_frame"] for v in preview["outputs"]] == [1, 100, 144]
            and all(v["width"] == 1920 and v["height"] == 1080 for v in preview["outputs"]),
        "normal_entry_owns_packing_and_save": manifest["status"] == "ready"
            and manifest["blend_sha256"] == sha(blend),
        "one_label_and_two_fonts_packed": sorted(a["kind"] for a in manifest["assets"])
            == ["font", "font", "image"],
        "all_packed_bytes_match_real_inputs": all(a["packed"] and a["packed_bytes"] == a["bytes"]
            for a in manifest["assets"]),
        "relocated_blend_same_bytes": sha(relocated) == sha(blend),
        "original_input_paths_absent": all(not a["source_path_exists"] for a in inspection["assets"]),
        "relocated_packed_bytes_match": all(a["packed"] and a["matches_manifest"]
            for a in inspection["assets"]),
        "Chinese_font_objects_preserved": len(inspection["texts"]) >= 2
            and any("岩语" in t["body"] for t in inspection["texts"]),
        "three_contiguous_1080p_frames": capture["count"] == 3 and capture["width"] == 1920
            and capture["height"] == 1080,
        "encode_probe_and_full_decode_exit_zero": all(c["exit_code"] == 0 for c in capture["commands"]),
        "real_frames_and_media_hashes": Path(capture["first_file"]).exists()
            and sha(Path(capture["output"])) == capture["output_sha256"],
    }
    if not all(checks.values()):
        raise ValueError(json.dumps(checks, ensure_ascii=False))
    report = {
        "status": "single_run_pass", "observed_at": datetime.now(timezone.utc).isoformat(),
        "scope": "真实瓶体贴图与中文字体路径/字节打包及迁移后渲染技术验证；不证明广告或审美通过",
        "checks": checks, "commands": commands, "copied_sources": copied,
        "preview_report": {"path": str(preview_path), "sha256": sha(preview_path)},
        "assets_report": {"path": str(manifest_path), "sha256": sha(manifest_path)},
        "inspection_report": {"path": str(inspection_path), "sha256": sha(inspection_path)},
        "capture_report": {"path": str(capture_path), "sha256": sha(capture_path)},
        "preview_outputs": preview["outputs"], "capture": capture,
    }
    report_path = evidence / "project-path-regression.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"report_path": str(report_path), **report}, ensure_ascii=False))


if __name__ == "__main__":
    main()
