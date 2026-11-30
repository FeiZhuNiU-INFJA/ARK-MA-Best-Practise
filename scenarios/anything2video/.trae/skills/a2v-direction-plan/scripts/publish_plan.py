"""显式绑定剧本版本并一次发布导演计划；不改内容，不恢复失败。"""
import argparse
from copy import deepcopy
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import re

from compile_plan import compile_draft, digest, publish


def version_name(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", value):
        raise ValueError("版本只能含字母、数字、点、下划线或连字符，且以字母数字开头")
    return value


def derive_timing(draft):
    """从设计时间窗生成局部时钟；计划CFR坐标不冒充实测摄影源帧。"""
    shots = {shot["shot_id"]: shot for shot in draft["shots"]}
    assets = {asset["asset_id"]: asset for asset in draft["assets"]}
    producers = {}
    changes = []
    fps = draft["video_spec"]["fps"]
    for job in draft["jobs"]:
        for asset_id in job["outputs"]:
            if asset_id in producers:
                raise ValueError(f"重复资产生产者：{asset_id}")
            producers[asset_id] = job
        window = job["timeline_frames"]
        # segments的正式schema对所有job都要求local_frames。声音与合成job
        # 有明确时间窗及镜头引用时，也使用相同的目标fps局部时钟。
        if window is None:
            continue
        segments = job.get("segments", [])
        requested = [row["shot_id"] for row in segments]
        if len(requested) != len(set(requested)):
            raise ValueError(f"重复segment镜头：{job['job_id']}")
        derived = []
        for shot_id in requested:
            if shot_id not in shots:
                raise ValueError(f"未声明镜头：{shot_id}")
            target = shots[shot_id]["frames"]
            start = max(window["start"], target["start"])
            end = min(window["end"], target["end"])
            if start >= end:
                raise ValueError(f"job与segment镜头无交集：{job['job_id']}/{shot_id}")
            if job["kind"] == "primary" and (start, end) != (target["start"], target["end"]):
                raise ValueError(f"primary job未完整包含镜头：{job['job_id']}/{shot_id}")
            derived.append({
                "shot_id": shot_id,
                "local_frames": {"start": start - window["start"], "end": end - window["start"]},
            })
        if segments != derived:
            changes.append({"role": "job_segments", "job_id": job["job_id"],
                            "input": deepcopy(segments), "derived": deepcopy(derived)})
        job["segments"] = derived
    for item in draft["assembly"]["visual_items"]:
        asset = assets.get(item["asset_id"])
        if asset is None or asset["source"] != "planned":
            continue
        job = producers.get(item["asset_id"])
        if job is None or job["kind"] != "primary" or job["timeline_frames"] is None:
            raise ValueError(f"主片须绑定实际primary生产job：{item['asset_id']}")
        original = deepcopy(item.get("source_use"))
        use = original or {}
        # 明确变速/外部源时戳属于设计输入，仍交原有严格检查，不改其值。
        if Fraction(use.get("rate", "1/1")) != 1 or use.get("source_range") is not None:
            continue
        segment = next((row for row in job["segments"] if row["shot_id"] == item["shot_id"]), None)
        if segment is None:
            raise ValueError(f"合成镜头不属于资产生产job：{item['shot_id']}/{item['asset_id']}")
        item["source_use"] = {
            "local_frames": deepcopy(segment["local_frames"]),
            "fps": fps, "rate": "1/1", "clock": "planned_timeline",
            "note": "计划CFR时间坐标，非实测源fps/源帧；生成后按真实回执重新映射为actual_source再消费",
        }
        changes.append({"role": "planned_source_use", "shot_id": item["shot_id"],
                        "asset_id": item["asset_id"], "input": original,
                        "derived": deepcopy(item["source_use"])})
    return {
        "contract_version": "a2v.timing-derivation/1",
        "source": "explicit_derive_timing_option",
        "clock": "video_spec_fps",
        "changes": changes,
        "scope": "设计时间窗的确定性派生，不生成媒体、不修改内容或实际源范围",
    }


def publish_bound(draft_path, script_path, script_version, plan_version, output, delivery_dir=None,
                  derive_timing_fields=False):
    draft_path, script_path, output = map(Path, (draft_path, script_path, output))
    visible = os.environ.get("A2V_OUTPUT_DIR")
    if visible and output.resolve().is_relative_to(Path(visible).resolve()):
        raise ValueError("内部版本和计划不写可见outputs")
    script_version, plan_version = map(version_name, (script_version, plan_version))
    original = draft_path.read_bytes()
    script = script_path.read_bytes()
    if not script.strip():
        raise ValueError("剧本不能是空文件")
    draft = json.loads(original)
    prepared = deepcopy(draft)
    # 正式发布入口绑定生产元数据；未声明时是实际制作，不是教学示例。
    # 显式true仍由下方教学草稿检查拒绝，不改变创作设计或媒体要求。
    prepared.setdefault("example_only", False)
    snapshot = output / f"source/scripts/script.{script_version}.md"
    prepared["plan_version"] = plan_version
    prepared["script_source"] = {
        "contract_version": "a2v.script-md/1", "path": str(snapshot),
        "version": script_version, "sha256": hashlib.sha256(script).hexdigest(),
    }
    timing = derive_timing(prepared) if derive_timing_fields else None
    # 先检查全部设计与新版本位置，再创建本次发布所需文件。
    plan, _, _ = compile_draft(prepared)
    if plan["example_only"]:
        raise ValueError("教学草稿不能作为正式current发布")
    raw_copy = output / f"source/projects/plan/director-input.{plan_version}.json"
    prepared_path = output / f"source/projects/plan/director-prepared.{plan_version}.json"
    binding_path = output / f"source/evidence/plan/script-binding.{plan_version}.json"
    timing_path = output / f"source/evidence/plan/timing-derivation.{plan_version}.json"
    new_paths = [
        raw_copy, prepared_path, binding_path,
        output / f"source/plans/director-plan.{plan_version}.json",
        output / f"source/plans/director-breakdown.{plan_version}.md",
        output / f"source/evidence/plan/compile.{plan_version}.json",
        output / f"source/projects/plan/director-compiled-input.{plan_version}.json",
    ]
    if timing is not None:
        new_paths.append(timing_path)
    for path in new_paths:
        if path.exists():
            raise FileExistsError(f"保留旧版；明确选择新的plan-version：{path}")
    reused = snapshot.exists()
    if reused and snapshot.read_bytes() != script:
        raise FileExistsError(f"剧本版本已有不同字节；明确选择新的script-version：{snapshot}")
    for path in (snapshot, raw_copy, prepared_path, binding_path):
        path.parent.mkdir(parents=True, exist_ok=True)
    if not reused:
        snapshot.write_bytes(script)
    raw_copy.write_bytes(original)
    prepared_path.write_text(
        json.dumps(prepared, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )
    result = publish(prepared_path, output, delivery_dir)
    binding = {
        "contract_version": "a2v.script-binding/1",
        "task_id": plan["task_id"], "plan_version": plan_version,
        "observed_at": result["observed_at"],
        "input_draft_path": str(draft_path), "input_draft_sha256": digest(raw_copy),
        "input_draft_copy": str(raw_copy),
        "input_plan_version": draft.get("plan_version"),
        "input_example_only": draft.get("example_only"),
        "bound_example_only": prepared["example_only"],
        "example_only_source": "declared" if "example_only" in draft else "production_entry_default",
        "input_script_source": draft.get("script_source"),
        "selected_script_path": str(script_path),
        "bound_script_source": prepared["script_source"],
        "snapshot_reused_same_bytes": reused,
        "prepared_draft_path": str(prepared_path),
        "prepared_draft_sha256": digest(prepared_path),
        "content_rewritten": False,
        "timing_fields_derived": derive_timing_fields,
        "scope": "explicit_versions_immutable_script_snapshot_not_content_review",
    }
    binding_path.write_text(json.dumps(binding, ensure_ascii=False, indent=2) + "\n")
    result["script_binding_path"] = str(binding_path)
    result["script_binding_sha256"] = digest(binding_path)
    result["script_source"] = prepared["script_source"]
    if timing is not None:
        timing_path.write_text(json.dumps(timing, ensure_ascii=False, indent=2) + "\n")
        result["timing_derivation_path"] = str(timing_path)
        result["timing_derivation_sha256"] = digest(timing_path)
    evidence = output / f"source/evidence/plan/compile.{plan_version}.json"
    evidence.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--draft", required=True)
    parser.add_argument("--script", required=True)
    parser.add_argument("--script-version", required=True)
    parser.add_argument("--plan-version", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--delivery-dir", required=True)
    parser.add_argument("--derive-timing", action="store_true")
    args = parser.parse_args()
    print(json.dumps(publish_bound(
        args.draft, args.script, args.script_version, args.plan_version,
        args.output_dir, args.delivery_dir, args.derive_timing
    ), ensure_ascii=False))


if __name__ == "__main__":
    main()
