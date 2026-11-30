# 只消费环境完成标记；不安装、下载、解压、导字体、渲染或扫描上传媒体。
set -eu
export A2V_RUNTIME_DIR="${A2V_RUNTIME_DIR:-$A2V_WORK_DIR}"
mkdir -p "$A2V_RUNTIME_DIR/runtime-session/reports"
exec > "$A2V_RUNTIME_DIR/runtime-session/reports/setup.log" 2>&1
"$A2V_PYTHON" <<'A2V_SESSION_READY'
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import time
import uuid

begin = time.perf_counter()
started_at = datetime.now(timezone.utc).isoformat()
root = Path(os.environ["A2V_RUNTIME_DIR"]).resolve(strict=True)
target = root / "runtime-session/reports"
manifest_path = Path(os.environ["A2V_PREBUILD_MANIFEST"])
raw = manifest_path.read_bytes()
manifest = json.loads(raw)
if manifest["contract_version"] != "a2v.prebuilt-runtime/1" or manifest["status"] != "ready":
    raise ValueError("Environment预构建尚未完成")
checked = []
for row in manifest["artifacts"]:
    actual = Path(row["path"]).resolve(strict=True)
    if not actual.is_relative_to(root) or str(actual) != row["resolved_path"]:
        raise PermissionError("预装资产路径不符")
    if not actual.is_file() or actual.stat().st_size != row["bytes"]:
        raise ValueError(f"预装资产缺失或尺寸不符：{actual}")
    checked.append({"path": row["path"], "check": "path_and_size", "status": "pass"})
for name in ("blender-capabilities.json", "renderer-capabilities.json"):
    shutil.copyfile(manifest["reports"][name], target / name)
shutil.copyfile(manifest_path, target / "prebuilt-runtime.json")
receipt = {
    "contract_version": "a2v.session-runtime-start/1", "startup_id": str(uuid.uuid4()),
    "started_at": started_at, "finished_at": datetime.now(timezone.utc).isoformat(),
    "startup_validation_seconds": time.perf_counter() - begin,
    "build_id": manifest["build_id"], "built_at": manifest["built_at"],
    "prebuilt_manifest": str(manifest_path),
    "prebuilt_manifest_sha256": hashlib.sha256(raw).hexdigest(),
    "installation_stage": manifest["installation_stage"],
    "startup_dependency_install": False, "artifact_checks": checked,
    "startup_binary_hash_scan": False, "startup_upload_scan": False,
    "font_export": False, "blender_invoked": False, "render_executed": False,
    "scope": "directories_and_completed_prebuild_manifest_only",
}
(target / "session-start.json").write_text(json.dumps(receipt, indent=2) + "\n")
paths = {key: os.environ[key] for key in (
    "A2V_WORK_DIR", "A2V_OUTPUT_DIR", "A2V_UPLOAD_DIR", "A2V_PYTHON", "A2V_NODE",
    "A2V_NODE_RUNTIME", "A2V_FONT_DIR", "PLAYWRIGHT_BROWSERS_PATH", "A2V_BLENDER",
    "A2V_BLENDER_CAPABILITIES", "A2V_RUNTIME_CAPABILITIES", "A2V_PREBUILD_MANIFEST")}
paths["A2V_BROWSER_MODULE_ROOT"] = str(Path(os.environ["A2V_NODE_RUNTIME"]) / "node_modules")
report = {
    "contract_version": "a2v.runtime-capabilities/1", "status": "ready",
    "observed_at": datetime.now(timezone.utc).isoformat(),
    "scope": "completed_Environment_prebuild_evidence_and_light_Session_start",
    "paths": paths, "python": {"path": sys.executable, "version": sys.version},
    "packages": manifest["packages"], "commands": manifest["commands"],
    "available_implementations": manifest["available_implementations"],
    "blender": json.loads((target / "blender-capabilities.json").read_text()),
    "renderers": json.loads((target / "renderer-capabilities.json").read_text()),
    "prebuilt_runtime": manifest, "session_start": receipt,
    "speech_policy": {"code2video": "doubao_tts2", "dialogue": "seedance_2_5_native"},
    "input_inventory_scope": "deferred_to_material_analysis_of_actual_task_inputs",
    "setup_probes": {"scope": "none_in_Session", "render_executed": False},
}
Path(os.environ["A2V_RUNTIME_CAPABILITIES"]).write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(receipt), flush=True)
A2V_SESSION_READY
