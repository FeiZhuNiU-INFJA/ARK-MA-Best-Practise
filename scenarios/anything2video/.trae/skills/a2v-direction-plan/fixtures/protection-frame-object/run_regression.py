"""Explicit MA integration replay of strict protection-frame objects; no media."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ENTRY = HERE.parent.parent / "scripts/publish_plan.py"
fixture_path = HERE / "original-data.json"
fixture = json.loads(fixture_path.read_text())
task = Path("/mnt/session/storage/tasks/protection-frame-object-regression110")
task.mkdir(parents=True, exist_ok=False)
script = task / "script.md"
script.write_text(fixture["script"])
results = []


def invoke(label, draft, expected_success):
    folder = task / label
    folder.mkdir()
    input_path = folder / "draft.json"
    input_path.write_text(json.dumps(draft, ensure_ascii=False, indent=2) + "\n")
    output, visible = folder / "publication", folder / "visible-fixture"
    call = [
        sys.executable, str(ENTRY), "--draft", str(input_path),
        "--script", str(script), "--script-version", "v001", "--plan-version", "v001",
        "--output-dir", str(output), "--delivery-dir", str(visible), "--derive-timing",
    ]
    completed = subprocess.run(call, capture_output=True, text=True)
    (folder / "stdout.log").write_text(completed.stdout)
    (folder / "stderr.log").write_text(completed.stderr)
    if expected_success:
        if completed.returncode:
            raise RuntimeError(
                f"正常发布CLI失败；完整日志：{folder}\n{completed.stdout}\n{completed.stderr}"
            )
        report = json.loads(completed.stdout)
        plan = json.loads((output / "source/plans/director-plan.v001.json").read_text())
        raw = (output / "source/projects/plan/director-input.v001.json").read_bytes()
        if raw != input_path.read_bytes():
            raise AssertionError("Normal publication changed the retained source draft bytes")
        if not (visible / "director-breakdown.md").is_file():
            raise AssertionError("Normal publication did not save the human director table")
        results.append({
            "case": label, "status": "pass", "returncode": 0,
            "result": report, "input_sha256": hashlib.sha256(raw).hexdigest(),
        })
        return plan
    if (completed.returncode == 0
            or "assembly.layers[0].protected_regions[0].frames" not in completed.stderr
            or "不能写成数组" not in completed.stderr):
        raise AssertionError(f"Expected the precise strict frame-object rejection: {folder}")
    if output.exists() or visible.exists():
        raise AssertionError("Invalid input created published artifacts")
    results.append({
        "case": label, "status": "pass", "returncode": completed.returncode,
        "stdout_path": str(folder / "stdout.log"), "stderr_path": str(folder / "stderr.log"),
        "published_artifacts_created": False,
    })
    return None


original = fixture["draft"]
if hashlib.sha256(fixture["original_text"].encode()).hexdigest() != fixture["origin"]["source_text_sha256"]:
    raise AssertionError("Original acknowledged draft text identity differs")
if json.loads(fixture["original_text"]) != original:
    raise AssertionError("Fixture JSON differs from the acknowledged draft reconstruction")
invoke("exact_original_array_rejected", original, False)
corrected = deepcopy(original)
corrected["assembly"]["layers"][0]["protected_regions"][0]["frames"] = {"start": 2100, "end": 2400}
# 保留历史输入原字节；新发布把旧跨镜总理由替换为各镜实际留白选择。
holds = [
    "看清右手扣上两侧耳罩的顺序，让手指与头梁保持可辨。",
    "把视线留给玻璃倒影中松开的嘴角，窗外灯线已引导注意。",
    "铜环本身已经在主画面合拢，不再用一圈前景重复强调。",
    "搬箱时要看清摘下的耳罩落在哪只手，不遮住行李箱轮与门槛。",
    "拇指沿耳垫压过的一圈是重新戴稳的证据，保留局部细节。",
    "窄光经过铜环后移焦至针织头梁，前景动效会抢掉纹理细节。",
    "先看他穿过柱影和人流，再出标题，避免观众提前转去读字。",
]
corrected["overlay_design"] = [
    {"decision_id": "hold_" + shot["shot_id"], "frames": {
        "start": shot["frames"]["start"], "end": min(2100, shot["frames"]["end"])},
     "decision": "none", "layer_ids": [], "reason": reason}
    for shot, reason in zip(corrected["shots"], holds)
] + [corrected["overlay_design"][-1]]
plan = invoke("corrected_frames_and_per_shot_holds_publish", corrected, True)
if plan["video_spec"] != original["video_spec"] or plan["shots"] != original["shots"]:
    raise AssertionError("Publication changed the actual design")
if [v["text"] for v in plan["audio_plan"]["lines"]] != [v["text"] for v in original["audio_plan"]["lines"]]:
    raise AssertionError("Publication changed the spoken text")
expected = corrected["assembly"]["layers"][0]["protected_regions"]
if plan["assembly"]["layers"][0]["protected_regions"] != expected:
    raise AssertionError("Canonical protection frames or rectangle changed")
global_request = deepcopy(corrected)
global_request["assembly"]["layers"][0]["protected_regions"][0]["frames"] = {"start": 0, "end": 2400}
projected = invoke("global_request_intersection_preserved", global_request, True)
if projected["assembly"]["layers"][0]["protected_regions"] != expected:
    raise AssertionError("Global protection request did not intersect the actual layer window")
for label, value in (
    ("missing_end_rejected", {"start": 2100}),
    ("extra_key_rejected", {"start": 2100, "end": 2400, "fps": 60}),
    ("boolean_start_rejected", {"start": True, "end": 2400}),
    ("float_start_rejected", {"start": 2100.0, "end": 2400}),
    ("string_start_rejected", {"start": "2100", "end": 2400}),
):
    variant = deepcopy(corrected)
    variant["assembly"]["layers"][0]["protected_regions"][0]["frames"] = value
    invoke(label, variant, False)
report = {
    "contract_version": "a2v.regression-evidence/1", "status": "pass",
    "execution_location": "MA", "local_media_render_or_test": False,
    "observed_at": datetime.now(timezone.utc).isoformat(),
    "entrypoint_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    "fixture_sha256": hashlib.sha256(fixture_path.read_bytes()).hexdigest(),
    "fixture_origin": fixture["origin"], "explicit_source_correction": fixture["explicit_source_correction"],
    "results": results,
    "limitations": ["仅验证正常导演发布CLI、严格类型与投影；未生成广告、不证明画面或核听通过"],
}
visible = Path("/mnt/session/outputs")
target = visible / "protection-frame-object-regression-report.json"
target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(report, ensure_ascii=False), flush=True)
