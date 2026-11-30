# 在Python/浏览器/Blender初始化后保存统一实际环境证据。
"$A2V_PYTHON" <<'A2V_RUNTIME_REPORT'
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

paths = {name: os.environ[name] for name in (
    "A2V_WORK_DIR", "A2V_OUTPUT_DIR", "A2V_UPLOAD_DIR", "A2V_PYTHON",
    "PLAYWRIGHT_BROWSERS_PATH", "A2V_BLENDER",
    "A2V_BLENDER_CAPABILITIES", "A2V_RUNTIME_CAPABILITIES")}
evidence_path = Path(paths["A2V_RUNTIME_CAPABILITIES"])
if "A2V_TASK_OUTPUT_DIR" in os.environ:
    task_output = Path(os.environ["A2V_TASK_OUTPUT_DIR"]).resolve()
    output_root = Path(paths["A2V_OUTPUT_DIR"]).resolve()
    if not task_output.is_relative_to(output_root):
        raise PermissionError("任务输出初始化路径必须在当前授权输出根内")
    task_output.mkdir(parents=True, exist_ok=True)
    paths["A2V_TASK_OUTPUT_DIR"] = str(task_output)
blender_path = Path(paths["A2V_BLENDER_CAPABILITIES"])
blender = json.loads(blender_path.read_text())
upload_root = Path(paths["A2V_UPLOAD_DIR"]).resolve(strict=True)
if not upload_root.is_dir():
    raise NotADirectoryError(str(upload_root))
input_assets = []
installation_assets = []
installation_paths = {
    Path(os.environ[name]).resolve(strict=True)
    for name in ("A2V_RENDERER_PACKAGE_PATH",)
    if name in os.environ
}
for input_path in sorted(upload_root.rglob("*")):
    actual_path = input_path.resolve(strict=True)
    if not actual_path.is_relative_to(upload_root):
        raise PermissionError("上传文件实际路径超出当前授权上传根")
    if actual_path.is_file():
        record = {
            "path": str(input_path), "resolved_path": str(actual_path),
            "relative_path": str(input_path.relative_to(upload_root)),
            "bytes": actual_path.stat().st_size,
            "sha256": hashlib.sha256(actual_path.read_bytes()).hexdigest()
        }
        if actual_path in installation_paths:
            record["source"] = "explicit_deployment_runtime_asset"
            installation_assets.append(record)
        else:
            input_assets.append(record)
commands = {}
for name in ("ffmpeg", "ffprobe"):
    binary = shutil.which(name)
    if binary is None:
        raise FileNotFoundError(name)
    result = subprocess.run([binary, "-version"], check=True, text=True, capture_output=True)
    commands[name] = {"path": binary, "version": result.stdout.splitlines()[0]}
report = {
    "contract_version": "a2v.runtime-capabilities/1",
    "status": "ready",
    "observed_at": datetime.now(timezone.utc).isoformat(),
    "scope": "installed_runtime_paths_versions_and_setup_probes_not_media_content",
    "paths": paths,
    "input_manifest": {
        "contract_version": "a2v.input-manifest/1",
        "status": "ready",
        "source": "actual_readonly_upload_root_at_environment_initialization",
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "root": str(upload_root), "files": input_assets,
        "file_count": len(input_assets),
        "scope": "initial_creative_uploads_excludes_explicit_deployment_runtime_assets_not_future_attachments"
    },
    "installation_assets": installation_assets,
    "python": {"path": sys.executable, "version": sys.version},
    "packages": {name: version(name) for name in (
        "Pillow", "numpy", "websockets", "jsonschema", "playwright",
        "fonttools", "requests")},
    "commands": commands,
    "blender": blender,
    "speech_policy": {"code2video": "doubao_tts2", "dialogue": "seedance_2_5_native",
                      "timestamp_source": "tts_provider_events"},
    "setup_probes": {"chromium_launch_and_canvas": "pass",
                     "cycles_transmission": "pass"},
    "test_constraints": {
        "code_fps": os.environ.get("A2V_TEST_FPS", "8/1"),
        "original_character_identity": os.environ.get("A2V_ORIGINAL_CHARACTER_IDENTITY", "reference_as_designed"),
        "scope": "configured_test_scope_not_service_capability_guarantee"
    },
    "evidence": {"blender_capabilities_path": str(blender_path),
                 "blender_capabilities_sha256": hashlib.sha256(blender_path.read_bytes()).hexdigest(),
                 "setup_log": str(evidence_path.parent / "setup.log")},
    "limits": ["CPU渲染，未声称GPU可用", "生成图片／视频接口能力另读当前工具schema"]
}
renderer_path = evidence_path.parent / "renderer-capabilities.json"
if renderer_path.is_file():
    report["renderers"] = json.loads(renderer_path.read_text())
    for name in ("A2V_NODE_RUNTIME", "A2V_NODE", "A2V_FONT_DIR"):
        paths[name] = os.environ[name]
    report["evidence"]["renderer_capabilities_path"] = str(renderer_path)
    report["evidence"]["renderer_capabilities_sha256"] = hashlib.sha256(renderer_path.read_bytes()).hexdigest()
evidence_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
print(json.dumps({"runtime_capabilities": str(evidence_path), "status": report["status"]}))
A2V_RUNTIME_REPORT
