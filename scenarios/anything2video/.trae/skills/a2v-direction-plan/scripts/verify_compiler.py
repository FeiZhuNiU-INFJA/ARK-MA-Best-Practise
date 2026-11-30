"""MA内的编译入口回归验证；不制作广告，不修改生产草稿。"""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

from jsonschema.exceptions import ValidationError

from compile_plan import breakdown, compile_draft, digest, publish


def draft_from_example(plan):
    draft = deepcopy(plan)
    draft["contract_version"] = "a2v.director-draft/2"
    for asset in draft["assets"]:
        if asset["source"] == "planned":
            for key in ("producer_job_id", "path", "known_duration_s"):
                del asset[key]
    for job in draft["jobs"]:
        del job["depends_on"]
    for requirement in draft["reference_requirements"]:
        if requirement["resolution"] == "reference":
            del requirement["consumer_job_ids"]
            del requirement["shot_ids"]
    for look in draft.get("visual_design", {}).get("looks", []):
        del look["consumer_job_ids"]
    sources = [line["source"] for line in draft["audio_plan"]["lines"]]
    sources += [sfx["source"] for sfx in draft["audio_plan"]["sfx"]]
    if draft["audio_plan"]["music"]["source"] is not None:
        sources.append(draft["audio_plan"]["music"]["source"])
    for source in sources:
        del source["producer_job_id"]
    return draft


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    checks, fixtures = [], {}
    for name in ("bag-ad", "hybrid-wash"):
        path = root / f"examples/{name}.json"
        draft = draft_from_example(json.loads(path.read_text()))
        plan, order, _ = compile_draft(draft)
        assert plan["contract_version"] == "a2v.director/2"
        assert len(order) == len(plan["jobs"])
        assert all(a["known_duration_s"] is None for a in plan["assets"] if a["source"] == "planned")
        fixtures[name] = draft
        checks.append({"case": name, "status": "pass",
                       "input_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                       "jobs": len(plan["jobs"]), "assets": len(plan["assets"])})
    base = fixtures["bag-ad"]
    measured_audio = deepcopy(base)
    measured_audio["assembly"]["subtitles"]["alignment_source"] = "actual_audio_measured"
    measured_plan, _, _ = compile_draft(measured_audio)
    assert measured_plan["assembly"]["subtitles"]["alignment_source"] == "actual_audio_measured"
    checks.append({"case": "measured_audio_plan_update_preserved", "status": "pass",
                   "scope": "声音已有后的计划更新；不代表字幕映射或声音核验已通过",
                   "original_failure_event": "sevt-20261123170645-2v76slcfaa"})
    invalid_alignment = deepcopy(base)
    invalid_alignment["assembly"]["subtitles"]["alignment_source"] = "estimated_from_script"
    try:
        compile_draft(invalid_alignment)
    except ValidationError:
        checks.append({"case": "script_estimated_alignment_rejected", "status": "pass"})
    else:
        raise AssertionError("未声明的估计时戳来源必须被拒绝")
    existing_primary = deepcopy(base)
    changed = []
    for job in existing_primary["jobs"]:
        if job["kind"] == "primary" and job["method"] == "code_render":
            output_ids = list(job["outputs"])
            for asset in existing_primary["assets"]:
                if asset["asset_id"] in output_ids:
                    asset.update(source="existing", path="/fixture/existing-primary.mp4",
                                 planned_path=None, producer_job_id=None, known_duration_s=None)
            job.update(method="existing", implementation="existing_media",
                       inputs=list(dict.fromkeys(job["inputs"] + output_ids)), outputs=[],
                       reason="已有媒体满足本镜头观察目的，无需独立代码主片",
                       spec={"fixture_only": True, "source_use": "原窗口保持"})
            changed.append(job["job_id"])
    formal, _, _ = compile_draft(existing_primary)
    assert changed and not any(j["kind"] == "primary" and j["method"] == "code_render"
                               for j in formal["jobs"])
    checks.append({"case": "advertisement_without_code_primary_allowed", "status": "pass",
                   "scope": "结构fixture，不要求已有媒体文件或冒称已生成广告"})
    capability_choice = deepcopy(base)
    selected = next(job for job in capability_choice["jobs"] if job["method"] == "code_render")
    selected["implementation"] = "fixture_current_capability_renderer"
    selected["capability"].update(level="unknown", evidence_ref=None)
    formal, _, _ = compile_draft(capability_choice)
    emitted = next(job for job in formal["jobs"] if job["job_id"] == selected["job_id"])
    assert emitted["implementation"] == selected["implementation"]
    checks.append({"case": "implementation_not_fixed_to_historical_renderer_menu", "status": "pass",
                   "scope": "只验证结构开放；unknown不代表能力可执行"})
    new_consumer = deepcopy(base)
    original_job = next(job for job in new_consumer["jobs"] if job["job_id"] == "video_out")
    extra_job = deepcopy(original_job)
    extra_job.update(job_id="video_extra", outputs=["extra_clip"],
                     timeline_frames={"start": 360, "end": 480},
                     segments=[{"shot_id": "s05", "local_frames": {"start": 0, "end": 120}}])
    new_consumer["jobs"].append(extra_job)
    extra_asset = deepcopy(next(a for a in new_consumer["assets"] if a["asset_id"] == original_job["outputs"][0]))
    extra_asset.update(asset_id="extra_clip", planned_path="/fixture/extra.mp4")
    new_consumer["assets"].append(extra_asset)
    extra_shot = deepcopy(new_consumer["shots"][-1])
    extra_shot.update(shot_id="s05", primary_job_id="video_extra",
                      frames={"start": 360, "end": 480})
    new_consumer["shots"].append(extra_shot)
    extra_use = deepcopy(new_consumer["assembly"]["visual_items"][-1])
    extra_use.update(shot_id="s05", asset_id="extra_clip")
    new_consumer["assembly"]["visual_items"].append(extra_use)
    new_consumer["video_spec"].update(total_frames=480, duration_s=20.0)
    formal, _, _ = compile_draft(new_consumer)
    product_requirement = next(r for r in formal["reference_requirements"] if r["requirement_id"] == "r_bag")
    assert "video_extra" in product_requirement["consumer_job_ids"]
    assert "s05" in product_requirement["shot_ids"]
    assert "video_extra" in formal["visual_design"]["looks"][0]["consumer_job_ids"]
    assert all("consumer_job_ids" not in r and "shot_ids" not in r
               for r in new_consumer["reference_requirements"] if r["resolution"] == "reference")
    checks.append({"case": "new_reference_consumer_and_shot_generated_from_binding", "status": "pass",
                   "regression": "v017_video_s6_missing_parallel_consumer_declaration",
                   "consumer": "video_extra", "shot": "s05",
                   "scope": "actual_reference_binding_and_palette_inputs_no_media"})
    existing_palette = deepcopy(base)
    look = existing_palette["visual_design"]["looks"][0]
    palette = next(a for a in existing_palette["assets"] if a["asset_id"] == look["palette_asset_id"])
    palette.update(source="existing", path="/fixture/palette-existing.png",
                   planned_path=None, producer_job_id=None, known_duration_s=None)
    existing_palette["jobs"] = [j for j in existing_palette["jobs"] if palette["asset_id"] not in j["outputs"]]
    formal, _, _ = compile_draft(existing_palette)
    text = breakdown(formal)
    assert "色卡：/fixture/palette-existing.png" in text and "色卡：None" not in text
    assert look["skin_treatment"] in text
    checks.append({"case": "existing_palette_path_and_skin_in_breakdown", "status": "pass",
                   "scope": "formatting_fixture_only_not_image_file_validation"})
    no_palette = deepcopy(base)
    palette_ids = {look["palette_asset_id"] for look in no_palette["visual_design"]["looks"]}
    no_palette["assets"] = [asset for asset in no_palette["assets"] if asset["asset_id"] not in palette_ids]
    no_palette["jobs"] = [job for job in no_palette["jobs"] if not set(job["outputs"]) & palette_ids]
    for job in no_palette["jobs"]:
        job["inputs"] = [asset for asset in job["inputs"] if asset not in palette_ids]
        job["references"] = [ref for ref in job["references"] if ref["asset_id"] not in palette_ids]
    for look in no_palette["visual_design"]["looks"]:
        look["palette_asset_id"] = None
    no_palette["reference_requirements"] = [
        req for req in no_palette["reference_requirements"]
        if req["role"] != "style"
    ]
    formal, _, _ = compile_draft(no_palette)
    assert all(look["palette_asset_id"] is None and look["consumer_job_ids"]
               for look in formal["visual_design"]["looks"])
    assert not any(job["implementation"] == "palette_png" for job in formal["jobs"])
    assert "未生成实体色卡；使用同版场景色彩规格" in breakdown(formal)
    checks.append({"case": "scene_colours_without_physical_palette_allowed", "status": "pass",
                   "scope": "shared_look_preserved_no_palette_asset_job_or_dependency"})
    for name, value in (("advertisement_missing_hook_rejected", None),
                        ("advertisement_late_hook_rejected",
                         {**base["creative_brief"]["hook"], "established_by_frame": 73})):
        invalid_hook = deepcopy(base)
        invalid_hook["creative_brief"]["hook"] = value
        try:
            compile_draft(invalid_hook)
        except ValueError:
            checks.append({"case": name, "status": "pass"})
        else:
            raise AssertionError(name)
    projected = deepcopy(base)
    for asset in projected["assets"]:
        if asset["source"] == "planned":
            asset.update(producer_job_id="obsolete_producer", path="/obsolete/media.mp4",
                         known_duration_s=8)
    for job in projected["jobs"]:
        job["depends_on"] = ["obsolete_dependency"]
    for requirement in projected["reference_requirements"]:
        if requirement["resolution"] == "reference":
            requirement.update(consumer_job_ids=["obsolete_consumer"], shot_ids=["obsolete_shot"])
    for look in projected["visual_design"]["looks"]:
        look["consumer_job_ids"] = None
    for line in projected["audio_plan"]["lines"]:
        line["source"]["producer_job_id"] = "obsolete_voice"
    for sound in projected["audio_plan"]["sfx"]:
        sound["source"]["producer_job_id"] = "obsolete_sound"
    if projected["audio_plan"]["music"]["source"] is not None:
        projected["audio_plan"]["music"]["source"]["producer_job_id"] = "obsolete_music"
    projected_bytes = json.dumps(projected, ensure_ascii=False, sort_keys=True)
    expected, _, _ = compile_draft(base)
    formal, _, _ = compile_draft(projected)
    assert formal == expected
    assert json.dumps(projected, ensure_ascii=False, sort_keys=True) == projected_bytes
    checks.append({"case": "derived_fields_projected_from_current_bindings", "status": "pass",
                   "scope": "reference_shots_palette_DAG_planned_state_audio_producer_input_immutable"})
    extension_draft = deepcopy(base)
    voice = next(job for job in extension_draft["jobs"] if job["method"] == "tts")
    voice["audio_source"] = "tts"
    voice["delivery_options"] = {"emphasis": ["手边"], "rate": 0, "enabled": True}
    immutable = json.dumps(extension_draft, ensure_ascii=False, sort_keys=True)
    formal, _, _ = compile_draft(extension_draft)
    emitted_voice = next(job for job in formal["jobs"] if job["job_id"] == voice["job_id"])
    assert "audio_source" not in emitted_voice and "delivery_options" not in emitted_voice
    assert emitted_voice["spec"]["audio_source"] == "tts"
    assert emitted_voice["spec"]["delivery_options"] == voice["delivery_options"]
    assert formal["audio_plan"] == expected["audio_plan"]
    assert json.dumps(extension_draft, ensure_ascii=False, sort_keys=True) == immutable
    checks.append({"case": "job_extensions_preserved_in_spec_without_audio_rebinding", "status": "pass",
                   "scope": "schema_closed_job_extensions_nested_values_audio_authority_input_immutable"})
    duplicate_extension = deepcopy(extension_draft)
    voice = next(job for job in duplicate_extension["jobs"] if job["method"] == "tts")
    voice["spec"]["delivery_options"] = deepcopy(voice["delivery_options"])
    coalesced, _, _ = compile_draft(duplicate_extension)
    assert coalesced == formal
    checks.append({"case": "equal_job_extension_and_spec_coalesced_once", "status": "pass"})
    invalid = deepcopy(base)
    consumer = next(job for job in invalid["jobs"] if job["references"])
    consumer["references"][0]["asset_id"] = "undeclared_product_ref"
    cases = [("unknown_product_asset_rejected", invalid)]
    invalid = deepcopy(base)
    consumer = next(job for job in invalid["jobs"] if job["references"])
    consumer["references"][0]["asset_id"] = None
    cases.append(("null_reference_rejected", invalid))
    invalid = deepcopy(base)
    asset = invalid["assets"][0]["asset_id"]
    second = next(job for job in invalid["jobs"] if asset not in job["outputs"])
    second["outputs"].append(asset)
    cases.append(("two_producers_rejected", invalid))
    invalid = deepcopy(base)
    reference = next(r for r in invalid["reference_requirements"] if r["resolution"] == "reference")
    for job in invalid["jobs"]:
        job["references"] = [r for r in job["references"] if r["requirement_id"] != reference["requirement_id"]]
    cases.append(("unused_reference_requirement_rejected", invalid))
    invalid = deepcopy(extension_draft)
    voice = next(job for job in invalid["jobs"] if job["method"] == "tts")
    voice["spec"]["audio_source"] = "native_dialogue"
    cases.append(("conflicting_job_extension_rejected", invalid))
    invalid = deepcopy(base)
    invalid["jobs"][0]["samples"] = 1
    invalid["jobs"][0]["spec"]["samples"] = True
    cases.append(("different_JSON_types_in_job_extension_rejected", invalid))
    invalid = deepcopy(base)
    invalid["jobs"][0]["methd"] = invalid["jobs"][0].pop("method")
    cases.append(("misspelled_required_job_field_still_rejected", invalid))
    for name, invalid in cases:
        # 以下是故意无效的回归fixture，预期拒绝；生产入口没有此捕获分支。
        try:
            compile_draft(invalid)
        except (ValueError, ValidationError) as error:
            checks.append({"case": name, "status": "pass", "expected_rejection": str(error)})
        else:
            raise AssertionError(f"无效设计未被拒绝：{name}")
    report_path = Path(args.report)
    fixture_dir = report_path.parent / "publication-fixture"
    fixture_dir.mkdir(parents=True, exist_ok=True)
    publication = deepcopy(base)
    publication.update(task_id="compiler_publication_fixture", plan_version="v001",
                       example_only=False, script_source=None)
    draft_path = fixture_dir / "director-draft.v001.json"
    draft_path.write_text(json.dumps(publication, ensure_ascii=False, indent=2) + "\n")
    output = fixture_dir / "output"
    emitted = publish(draft_path, output)
    pointer_path = output / "source/plans/current-plan.json"
    pointer = json.loads(pointer_path.read_text())
    assert pointer["plan_sha256"] == digest(pointer["plan_path"])
    assert pointer["breakdown_sha256"] == digest(pointer["breakdown_path"])
    assert Path(pointer["breakdown_path"]).read_bytes() == Path(pointer["versioned_breakdown_path"]).read_bytes()
    formal = json.loads(Path(pointer["plan_path"]).read_text())
    assert formal["contract_version"] == "a2v.director/2"
    assert formal["task_id"] == "compiler_publication_fixture"
    checks.append({"case": "publication_paths_table_pointer_hashes", "status": "pass",
                   "plan_sha256": emitted["plan_sha256"], "pointer_sha256": digest(pointer_path),
                   "output_dir": str(output), "scope": "fixture_plan_only_no_media"})
    original_path = root / "fixtures/v019-original-draft.json"
    original_bytes = original_path.read_bytes()
    original = json.loads(original_bytes)
    assert any("consumer_job_ids" in r or "shot_ids" in r for r in original["reference_requirements"]
               if r["resolution"] == "reference")
    assert any(look["skin_treatment"] is None for look in original["visual_design"]["looks"])
    # 原fixture字节保留；探针解除旧外部绑定，并将开场建立时间迁移到当前两秒规则。
    original["script_source"] = None
    original["creative_brief"]["hook"]["established_by_frame"] = 48
    original_draft = fixture_dir / "v019-original-publication.json"
    original_draft.write_text(json.dumps(original, ensure_ascii=False, indent=2) + "\n")
    original_output = fixture_dir / "original-output"
    original_emitted = publish(original_draft, original_output)
    original_pointer = json.loads((original_output / "source/plans/current-plan.json").read_text())
    original_formal = json.loads(Path(original_pointer["plan_path"]).read_text())
    assert original_formal["video_spec"]["total_frames"] == 1440
    assert Path(original_pointer["breakdown_path"]).read_bytes() == Path(original_pointer["versioned_breakdown_path"]).read_bytes()
    assert "肤色：未指定" in Path(original_pointer["breakdown_path"]).read_text()
    assert original_pointer["plan_sha256"] == digest(original_pointer["plan_path"])
    assert original_pointer["breakdown_sha256"] == digest(original_pointer["breakdown_path"])
    assert original_path.read_bytes() == original_bytes
    checks.append({"case": "v019_original_60s_draft_publication_with_null_skin", "status": "pass",
                   "original_fixture_sha256": digest(original_path),
                   "original_failure_events": ["sevt-20261122203930-tad6zup5vf", "sevt-20261122203933-ysn67xtl8e"],
                   "plan_sha256": original_emitted["plan_sha256"],
                   "output_dir": str(original_output),
                   "scope": "historical_structure_with_hook_window_migration_no_creative_or_media",
                   "external_script_binding": "not_in_probe_original_retained_in_fixture"})
    latest_original_path = root / "fixtures/v020-original-draft.json"
    latest_bytes = latest_original_path.read_bytes()
    latest = json.loads(latest_bytes)
    original_voice = next(job for job in latest["jobs"] if job["job_id"] == "voice_narration")
    assert original_voice["audio_source"] == "tts"
    # 原fixture与实现扩展保留；探针解除旧绑定并迁移当前钩子窗口，不制作媒体。
    latest["script_source"] = None
    latest["creative_brief"]["hook"]["established_by_frame"] = 48
    latest_path = fixture_dir / "v020-original-publication.json"
    latest_path.write_text(json.dumps(latest, ensure_ascii=False, indent=2) + "\n")
    latest_output = fixture_dir / "v020-original-output"
    latest_emitted = publish(latest_path, latest_output)
    pointer = json.loads((latest_output / "source/plans/current-plan.json").read_text())
    latest_formal = json.loads(Path(pointer["plan_path"]).read_text())
    latest_voice = next(job for job in latest_formal["jobs"] if job["job_id"] == "voice_narration")
    assert "audio_source" not in latest_voice and latest_voice["spec"]["audio_source"] == "tts"
    assert latest_formal["video_spec"]["total_frames"] == 1440
    assert Path(pointer["breakdown_path"]).read_bytes() == Path(pointer["versioned_breakdown_path"]).read_bytes()
    assert pointer["plan_sha256"] == digest(pointer["plan_path"])
    assert pointer["breakdown_sha256"] == digest(pointer["breakdown_path"])
    assert latest_original_path.read_bytes() == latest_bytes
    checks.append({"case": "v020_original_60s_draft_publication_with_job_extension", "status": "pass",
                   "original_fixture_sha256": digest(latest_original_path),
                   "original_failure_event": "sevt-20261122205517-dds6xawn8f",
                   "plan_sha256": latest_emitted["plan_sha256"],
                   "output_dir": str(latest_output),
                   "scope": "historical_structure_with_hook_window_migration_no_creative_or_media",
                   "external_script_binding": "not_in_probe_original_retained_in_fixture"})
    report = {"status": "pass", "scope": "compiler_regression_only_not_media_or_advertisement",
              "observed_at": datetime.now(timezone.utc).isoformat(),
              "runtime": {"python": sys.executable, "version": sys.version},
              "compiler_sha256": digest(root / "scripts/compile_plan.py"),
              "mounted_file_hashes": {str(path.relative_to(root)): digest(path) for path in (
                  root / "scripts/compile_plan.py", root / "scripts/verify_compiler.py",
                  root / "references/plan-authoring.md", root / "references/director-plan.v2.schema.json",
                  original_path, latest_original_path)},
              "checks": checks}
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    assert json.loads(report_path.read_text()) == report
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
