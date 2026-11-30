"""Explicit MA regression of the retained failed draft; no media generation."""
from datetime import datetime, timezone
import json
from copy import deepcopy
from pathlib import Path
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "scripts"))
from publish_plan import publish_bound
from compile_plan import project_overlay_decisions

fixture = json.loads((HERE / "fixture.json").read_text())
task = Path("/mnt/session/storage/tasks/overlay-projection-regression99")
task.mkdir(parents=True, exist_ok=False)
inputs = task / "source/input"
inputs.mkdir(parents=True)
draft_path, script_path = inputs / "draft.json", inputs / "script.md"
original = fixture["draft"]
candidate = deepcopy(original)
endcard = candidate["overlay_design"].pop()
reason = "先看瓶肩的光扫到泵头，标题要等这个变化结束再出现。"
candidate["overlay_design"] += [
    {"decision_id": "od06_hold", "frames": {"start": 1740, "end": 1800},
     "decision": "none", "reason": reason, "layer_ids": []},
    {**endcard, "frames": {"start": 1800, "end": 2100}},
]
draft_path.write_text(json.dumps(candidate, ensure_ascii=False, indent=2) + "\n")
script_path.write_text(fixture["script"])
output, delivery = task / "publication", task / "visible-fixture"
result = publish_bound(draft_path, script_path, "v001", "v001", output, delivery, True)
plan = json.loads((output / "source/plans/director-plan.v001.json").read_text())
assert plan["video_spec"] == original["video_spec"]
assert plan["creative_brief"] == original["creative_brief"]
assert plan["shots"] == original["shots"]
assert [r["text"] for r in plan["audio_plan"]["lines"]] == [r["text"] for r in original["audio_plan"]["lines"]]
for before, after in zip(original["assembly"]["layers"], plan["assembly"]["layers"]):
    for key, value in before.items():
        assert after[key] == value, key
none = next(r for r in plan["overlay_design"] if r["frames"] == {"start": 1740, "end": 1800})
active = next(r for r in plan["overlay_design"] if r["frames"] == {"start": 1800, "end": 2100})
assert none["decision"] == "none" and not none["layer_ids"]
assert active["decision"] == "layers" and active["layer_ids"] == ["cta_layer"]
assert none["reason"] == reason
assert active["reason"] == original["overlay_design"][-1]["reason"]
human = (delivery / "director-breakdown.md").read_text()
assert "主画面的事件与反馈" in human and "未提供事件秒窗" in human
layers = {"a": {"target_frames": {"start": 10, "end": 20}},
          "b": {"target_frames": {"start": 30, "end": 40}}}
decisions = [{"decision_id": "purpose", "frames": {"start": 0, "end": 50},
              "decision": "layers", "reason": "two real overlays", "layer_ids": ["a", "b"]}]
parts = project_overlay_decisions(decisions, layers, 50)
assert [(r["frames"]["start"], r["frames"]["end"], r["layer_ids"]) for r in parts] == [
    (0, 10, []), (10, 20, ["a"]), (20, 30, []), (30, 40, ["b"]), (40, 50, []),
]
rejections = []
for label, bad in (
    ("none_with_active_layers", [{**decisions[0], "decision": "none", "layer_ids": []}]),
    ("missing_active_layer", [{**decisions[0], "layer_ids": ["a"]}]),
    ("unknown_layer", [{**decisions[0], "layer_ids": ["a", "b", "unknown"]}]),
    ("uncovered_prefix", [{**decisions[0], "frames": {"start": 1, "end": 50}}]),
):
    try:
        project_overlay_decisions(bad, layers, 50)
    except ValueError as error:
        rejections.append({"case": label, "status": "pass", "actual_error": str(error)})
    else:
        raise AssertionError(label)
report = {
    "contract_version": "a2v.regression-evidence/1", "status": "pass",
    "execution_location": "MA", "local_media_render_or_test": False,
    "observed_at": datetime.now(timezone.utc).isoformat(), "fixture_origin": fixture["origin"],
    "results": [
        {"case": "historical_perfume_with_authored_endcard_hold", "status": "pass", "result": result,
         "retained": ["shots", "video_spec", "creative_brief", "all_layer_values", "spoken_text"],
         "projected_endcard_decisions": [none, active]},
        {"case": "report_exposes_missing_code_events", "status": "pass"},
        {"case": "two_real_layers_with_gap", "status": "pass", "parts": parts},
        *rejections,
    ],
    "limitations": ["未生成广告，不代表成片节奏、画质、自然度或账号配额已通过"],
}
visible = Path("/mnt/session/outputs")
(visible / "overlay-regression-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
with zipfile.ZipFile(visible / "overlay-regression-evidence.zip", "w", zipfile.ZIP_DEFLATED) as archive:
    for path in task.rglob("*"):
        if path.is_file():
            archive.write(path, path.relative_to(task))
print(json.dumps(report, ensure_ascii=False), flush=True)
