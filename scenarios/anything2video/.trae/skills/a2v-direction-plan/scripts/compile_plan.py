"""从单份导演设计草稿生成生产者、DAG、导演表与当前指针；不生成媒体。"""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path

from jsonschema import Draft202012Validator


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def index(items, key):
    result = {}
    for item in items:
        value = item[key]
        if not isinstance(value, str) or not value or value in result:
            raise ValueError(f"{key}必须为唯一非空字符串：{value!r}")
        result[value] = item
    return result


def require_ids(values, registry, location):
    missing = set(values) - set(registry)
    if missing:
        raise ValueError(f"{location}引用了未声明ID：{sorted(missing)}")


def source_producer(source, assets):
    asset = assets[source["asset_id"]]
    source["producer_job_id"] = asset["producer_job_id"]


def require_protection_frame_objects(layers):
    """保护区帧字段与正式frames合同同型；区间记号不是JSON输入。"""
    for layer_index, layer in enumerate(layers):
        for region_index, region in enumerate(layer.get("protected_regions", [])):
            value = region.get("frames")
            if (not isinstance(value, dict) or set(value) != {"start", "end"}
                    or any(type(value[key]) is not int for key in ("start", "end"))):
                location = (
                    f"assembly.layers[{layer_index}].protected_regions[{region_index}].frames"
                )
                raise ValueError(
                    f'{location}须为{{"start":整数,"end":整数}}对象；'
                    f"半开区间[start,end)仅是说明记号，不能写成数组；实际={value!r}"
                )


def require_authored_empty_windows(plan):
    """新完整计划逐镜求实际层覆盖的补集，只承认草稿中本镜显式的none理由。"""
    if plan["task_type"] == "step" and not any(
            Path(name).name == "final.mp4" for name in plan["deliverables"]):
        return
    if not plan["shots"] or not plan["video_spec"]:
        raise ValueError("完整视频须有video_spec与镜头，才能核对逐段图层用途")
    placeholder = {"无", "无层", "不加层", "无图层", "无需", "无需叠层", "无须叠层", "不需要",
                   "无需图层", "不需要图层", "没有图层", "没有活动图层", "没有必要", "保持原画",
                   "不用特效", "不需要加层", "原片足够", "保持自然", "待补", "待定",
                   "none", "na", "todo", "tbd", "nolayers", "notneeded"}
    def authored(text):
        normalized = "".join(c for c in text.casefold() if c.isalnum())
        return (bool(normalized) and normalized not in placeholder
                and not normalized.startswith("此子窗没有活动图层原范围用途"))

    def interval(window):
        return window["start"], window["end"]

    layers = [interval(r["target_frames"]) for r in plan["assembly"]["layers"]]
    reasons = [interval(r["frames"]) for r in plan.get("overlay_design", [])
               if r["decision"] == "none" and not r["layer_ids"] and authored(r["reason"])]
    missing = []
    for shot in plan["shots"]:
        a, b = interval(shot["frames"])
        covered = [(max(a, x), min(b, y)) for x, y in layers if x < b and y > a]
        # 一句跨越多个镜头的总理由不能代替各镜头的设计选择。
        covered.extend((x, y) for x, y in reasons if a <= x < y <= b)
        cursor = a
        for x, y in sorted(covered) + [(b, b)]:
            if cursor < x:
                missing.append(f"{shot['shot_id']} [{cursor},{x})")
            cursor = max(cursor, y)
    if missing:
        raise ValueError("无图层段缺少本镜具体理由：" + "；".join(missing) +
                         "。逐段填写overlay_design的none、空layer_ids及reason，说明要让观众看清什么。")


def project_overlay_decisions(decisions, layers, total):
    """按实际层边界投影用途说明，保图层、源窗和原用途，不修复错误绑定。"""
    index(decisions, "decision_id")
    projected = []
    cursor = 0
    for decision in sorted(decisions, key=lambda value: value["frames"]["start"]):
        start, end = decision["frames"]["start"], decision["frames"]["end"]
        if start != cursor or not start < end <= total:
            raise ValueError("叠层决策须连续覆盖全片")
        require_ids(decision["layer_ids"], layers, "overlay_design.layer_ids")
        active = {
            key for key, layer in layers.items()
            if layer["target_frames"]["start"] < end and
            layer["target_frames"]["end"] > start
        }
        if set(decision["layer_ids"]) != active:
            raise ValueError("叠层决策与assembly实际活动层不一致")
        if (decision["decision"] == "none") != (not decision["layer_ids"]):
            raise ValueError("none为空；layers须有真实图层")
        boundaries = sorted({
            start, end,
            *(point for key in active for point in (
                layers[key]["target_frames"]["start"],
                layers[key]["target_frames"]["end"],
            ) if start < point < end),
        })
        for number, (a, b) in enumerate(zip(boundaries, boundaries[1:]), 1):
            ids = [
                key for key in decision["layer_ids"]
                if layers[key]["target_frames"]["start"] <= a and
                layers[key]["target_frames"]["end"] >= b
            ]
            part = deepcopy(decision)
            if len(boundaries) > 2:
                part["decision_id"] += f"_part_{number:03d}"
            part["frames"] = {"start": a, "end": b}
            part["layer_ids"] = ids
            part["decision"] = "layers" if ids else "none"
            if not ids and decision["layer_ids"]:
                part["reason"] = "此子窗没有活动图层；原范围用途：" + decision["reason"]
            projected.append(part)
        cursor = end
    if cursor != total:
        raise ValueError("叠层决策覆盖缺项")
    index(projected, "decision_id")
    return projected


def require_mesh_routes(jobs, assets):
    """所有渲染器按同一模型资产合同检查真实图→mesh→消费依赖。"""
    for job_id, job in jobs.items():
        spec = job["spec"]
        if job["implementation"] in {"blender_cycles", "blender_eevee"}:
            request = spec.get("renderer_request")
            if (not isinstance(request, dict) or request.get("explicit") is not True
                    or request.get("source") != "user"
                    or not isinstance(request.get("user_text"), str)
                    or "blender" not in request["user_text"].casefold()):
                raise ValueError(f"{job_id}默认不使用Blender，只有用户明确要求并保renderer_request原文时才允许")
        if job["method"] == "mesh_generation":
            if job["implementation"] != "seed3d_image_to_mesh":
                raise ValueError(f"{job_id}新实体模型必须使用seed3d_image_to_mesh")
            image_id = spec.get("reference_image_asset_id")
            if image_id not in job["inputs"]:
                raise ValueError(f"{job_id}缺实际参考图输入")
            image = assets[image_id]
            producer = jobs.get(image["producer_job_id"])
            if image["kind"] not in {"image", "reference_image", "image_reference"}:
                raise ValueError(f"{job_id}参考输入须为图像资产")
            if image["source"] == "planned" and producer["method"] != "image_generation":
                raise ValueError(f"{job_id}参考图生产者须为image_generation")
            if spec.get("model_id") != "doubao-seed3d-2-0-260328":
                raise ValueError(f"{job_id}Seed3D精确模型ID不符")
            if not job["outputs"] or any(assets[aid]["kind"] != "mesh" for aid in job["outputs"]):
                raise ValueError(f"{job_id}输出须为mesh资产")
        if job["method"] == "code_render" and spec.get("requires_entity_models"):
            model_ids = spec.get("mesh_asset_ids")
            if not model_ids:
                raise ValueError(f"{job_id}实体场景须绑定mesh_asset_ids")
            for asset_id in model_ids:
                if asset_id not in job["inputs"] or assets[asset_id]["kind"] != "mesh":
                    raise ValueError(f"{job_id}mesh须为实际输入")
                asset = assets[asset_id]
                producer = jobs.get(asset["producer_job_id"])
                if asset["source"] == "planned" and (
                        producer["method"] != "mesh_generation" or
                        producer["implementation"] != "seed3d_image_to_mesh"):
                    raise ValueError(f"{job_id}新实体mesh必须有Seed3D生产者")
    for asset_id, asset in assets.items():
        if asset["kind"] == "mesh" and asset["source"] == "planned":
            producer = jobs[asset["producer_job_id"]]
            if producer["method"] != "mesh_generation":
                raise ValueError(f"{asset_id}新实体mesh不得由渲染job程序建模")


def compile_draft(draft):
    plan = deepcopy(draft)
    if plan["contract_version"] != "a2v.director-draft/2":
        raise ValueError("输入必须为a2v.director-draft/2，正式计划与旧草稿不是当前生产输入")
    schema_path = Path(__file__).resolve().parent.parent / "references/director-plan.v2.schema.json"
    schema = json.loads(schema_path.read_text())
    job_fields = set(schema["$defs"]["job"]["properties"])
    # 草稿job的实现扩展统一归spec，正式结构只保合同字段。
    # 正常单次投影保全部设计值，不吞字段、不改值、不覆盖spec同名设计。
    for job in plan["jobs"]:
        extensions = {key: value for key, value in job.items() if key not in job_fields}
        for key, value in extensions.items():
            if key in job["spec"] and json.dumps(job["spec"][key], sort_keys=True, allow_nan=False) != json.dumps(value, sort_keys=True, allow_nan=False):
                raise ValueError(f"{job['job_id']}的实现扩展与spec同名设计冲突：{key}")
            job["spec"][key] = value
        for key in extensions:
            del job[key]
    plan["contract_version"] = "a2v.director/2"
    assets = index(plan["assets"], "asset_id")
    jobs = index(plan["jobs"], "job_id")
    shots = index(plan["shots"], "shot_id")
    requirements = index(plan["reference_requirements"], "requirement_id")
    subjects = index(plan["subjects"], "subject_id")
    lines = index(plan["audio_plan"]["lines"], "line_id")
    texts = index(plan["display_text"], "text_id")
    facts = index(plan["creative_brief"]["facts"], "fact_id")
    looks = index(plan.get("visual_design", {}).get("looks", []), "look_id")
    reference_consumers = {}
    reference_assets = {}
    for req_id, req in requirements.items():
        if req["resolution"] == "reference":
            reference_consumers[req_id] = []
            reference_assets[req_id] = []
    # 派生字段不参与设计：始终从本份草稿的实际资产绑定重新生成。
    # 这是一遍编译的正常投影，不读取旧计划，也不尝试修复无效绑定。
    producers = {}
    for job_id, job in jobs.items():
        require_ids(job["outputs"], assets, f"{job_id}.outputs")
        for asset_id in job["outputs"]:
            if assets[asset_id]["source"] != "planned" or asset_id in producers:
                raise ValueError(f"输出必须是唯一生产者的planned资产：{asset_id}")
            producers[asset_id] = job_id
    for asset_id, asset in assets.items():
        if asset["source"] == "planned":
            asset.update(producer_job_id=producers[asset_id], path=None, known_duration_s=None)
        elif asset["source"] == "existing":
            asset["producer_job_id"] = None
        else:
            raise ValueError(f"未知资产source：{asset['source']}")
    # 图层与实测轨迹的制作依赖在派生DAG前绑定；固定叠层无需底片依赖。
    assembly = plan["assembly"]
    if assembly["job_id"] is not None:
        require_ids([assembly["job_id"]], jobs, "assembly.job_id")
    overlay_ids = {}
    for layer in assembly["layers"]:
        require_ids([layer["asset_id"]], assets, "assembly.layers")
        if "layer_id" in layer:
            if layer["layer_id"] in overlay_ids:
                raise ValueError("重复layer_id")
            overlay_ids[layer["layer_id"]] = layer
            if not all(key in layer for key in ("purpose", "coverage", "attachment", "blend_mode")):
                raise ValueError("新叠层须给用途、覆盖、附着与混合模式")
        dependencies = []
        for key in ("base_asset_id", "trajectory_asset_id"):
            if layer.get(key) is not None:
                require_ids([layer[key]], assets, "layer." + key)
                dependencies.append(layer[key])
        if layer.get("attachment") == "tracked_point" and (
                layer.get("base_asset_id") is None or layer.get("trajectory_asset_id") is None):
            raise ValueError("实测运动跟随须绑定底片与轨迹资产")
        if layer.get("attachment") == "tracked_point":
            track_producer = assets[layer["trajectory_asset_id"]]["producer_job_id"]
            if track_producer is not None and layer["base_asset_id"] not in jobs[track_producer]["inputs"]:
                raise ValueError("轨迹生产必须消费它绑定的实际底片")
        producer = assets[layer["asset_id"]]["producer_job_id"]
        if producer is not None:
            jobs[producer]["inputs"] = list(dict.fromkeys(jobs[producer]["inputs"] + dependencies))
        if assembly["job_id"] is not None:
            jobs[assembly["job_id"]]["inputs"] = list(dict.fromkeys(
                jobs[assembly["job_id"]]["inputs"] + [layer["asset_id"]] + dependencies))
    for job_id, job in jobs.items():
        refs = job["references"]
        for ref in refs:
            require_ids([ref["requirement_id"]], requirements, f"{job_id}.references")
            require_ids([ref["asset_id"]], assets, f"{job_id}.references")
            req = requirements[ref["requirement_id"]]
            if req["resolution"] != "reference":
                raise ValueError(f"{job_id}资产参考必须绑定resolution=reference控制需求")
            reference_consumers[ref["requirement_id"]].append(job_id)
            reference_assets[ref["requirement_id"]].append(ref["asset_id"])
        job["inputs"] = list(dict.fromkeys(job["inputs"] + [ref["asset_id"] for ref in refs]))
        require_ids(job["inputs"], assets, f"{job_id}.inputs")
        job["depends_on"] = list(dict.fromkeys(
            assets[asset_id]["producer_job_id"] for asset_id in job["inputs"]
            if assets[asset_id]["producer_job_id"] is not None
        ))
        if job_id in job["depends_on"]:
            raise ValueError(f"{job_id}消费了自己的输出")
    require_mesh_routes(jobs, assets)
    for req_id, req in requirements.items():
        if req["resolution"] == "reference":
            req["asset_ids"] = list(dict.fromkeys(reference_assets[req_id]))
            req["consumer_job_ids"] = list(dict.fromkeys(reference_consumers[req_id]))
            if not req["consumer_job_ids"]:
                raise ValueError(f"{req_id}没有实际job.references消费者")
            used_shots = {
                segment["shot_id"]
                for consumer in req["consumer_job_ids"]
                for segment in jobs[consumer]["segments"]
            }
            require_ids(used_shots, shots, f"{req_id}.reference_segments")
            req["shot_ids"] = [shot_id for shot_id in shots if shot_id in used_shots]
        require_ids(req["asset_ids"], assets, f"{req_id}.asset_ids")
        require_ids(req["consumer_job_ids"], jobs, f"{req_id}.consumer_job_ids")
        require_ids(req["subject_ids"], subjects, f"{req_id}.subject_ids")
        require_ids(req["shot_ids"], shots, f"{req_id}.shot_ids")
    sources = [line["source"] for line in lines.values()]
    sources += [sfx["source"] for sfx in plan["audio_plan"]["sfx"]]
    if plan["audio_plan"]["music"]["source"] is not None:
        sources.append(plan["audio_plan"]["music"]["source"])
    for source in sources:
        require_ids([source["asset_id"]], assets, "audio.source")
        source_producer(source, assets)
        if source["kind"] == "generated_audio":
            producer_id = source["producer_job_id"]
            if producer_id is None or jobs[producer_id]["method"] != "audio_generation":
                raise ValueError("generated_audio必须绑定audio_generation生产任务；已提供的音频用existing")
        if source["kind"] == "code_sfx":
            producer = jobs.get(source["producer_job_id"])
            if producer is None or producer["kind"] != "audio" or producer["method"] != "audio_generation":
                raise ValueError("code_sfx须绑定kind=audio/method=audio_generation的真实独立声音任务")
    for line in lines.values():
        source = line["source"]
        if line["kind"] == "narration" and source["kind"] not in ("tts", "existing"):
            raise ValueError("独立旁白仅由豆包TTS2或已有授权声音承担")
        if line["kind"] == "dialogue" and source["kind"] not in ("native_dialogue", "existing"):
            raise ValueError("人物对白由Seedance原生声音或已有授权对白承担")
        producer = jobs.get(source["producer_job_id"])
        if source["kind"] == "tts" and (producer is None or producer["method"] != "tts"):
            raise ValueError("豆包语音必须绑定实际TTS制作job")
        if source["kind"] == "native_dialogue" and (producer is None or producer["method"] != "video_generation"):
            raise ValueError("原生人物对白必须绑定视频生成job")
    for shot_id, shot in shots.items():
        require_ids([shot["primary_job_id"]], jobs, f"{shot_id}.primary_job_id")
        require_ids(shot["line_ids"], lines, f"{shot_id}.line_ids")
        require_ids(shot["text_ids"], texts, f"{shot_id}.text_ids")
        require_ids(shot["fact_ids"], facts, f"{shot_id}.fact_ids")
        require_ids(shot["visual"]["subject_ids"], subjects, f"{shot_id}.subject_ids")
        if "look_id" in shot:
            require_ids([shot["look_id"]], looks, f"{shot_id}.look_id")
    for text in texts.values():
        require_ids([text["producer_job_id"]], jobs, "display_text.producer")
        if jobs[text["producer_job_id"]]["method"] == "video_generation":
            raise ValueError("准确屏幕文字由确定性后期制作，不由视频生成job生产")
    information = index(plan.get("visual_design", {}).get("information_units", []), "unit_id")
    for unit_id, unit in information.items():
        require_ids(unit["screen_text_ids"], texts, f"{unit_id}.screen_text_ids")
        require_ids(unit["spoken_line_ids"], lines, f"{unit_id}.spoken_line_ids")
    assembly = plan["assembly"]
    if assembly["job_id"] is not None:
        require_ids([assembly["job_id"]], jobs, "assembly.job_id")
    require_ids(assembly["subtitles"]["line_ids"], lines, "subtitles.line_ids")
    subtitle_spec = assembly["subtitles"]
    if subtitle_spec["mode"] == "none" and subtitle_spec["line_ids"]:
        raise ValueError("字幕关闭时line_ids须为空")
    dialogue_ids = {lid for lid, line in lines.items() if line["kind"] == "dialogue"}
    if dialogue_ids and subtitle_spec.get("dialogue_captions") != "disabled_by_user":
        if subtitle_spec["mode"] != "speech" or not dialogue_ids <= set(subtitle_spec["line_ids"]):
            raise ValueError("人物对白默认全部由code2video加字幕；只有用户明确关闭可省略")
    if any(lines[lid]["kind"] == "narration" for lid in subtitle_spec["line_ids"]) and (
            subtitle_spec.get("narration_captions") != "explicit"):
        raise ValueError("旁白默认无字幕；明确要求时标narration_captions=explicit")
    for item in assembly["visual_items"]:
        require_ids([item["shot_id"]], shots, "visual_items.shot_id")
        require_ids([item["asset_id"]], assets, "visual_items.asset_id")
        primary = jobs[shots[item["shot_id"]]["primary_job_id"]]
        if item["asset_id"] not in primary["outputs"] + primary["inputs"]:
            raise ValueError("合成主片资产不属于镜头的主job")
    for layer in assembly["layers"]:
        require_ids([layer["asset_id"]], assets, "assembly.layers")
    for transition in assembly["transitions"]:
        require_ids([transition["from_shot_id"], transition["to_shot_id"]], shots, "transition")
        require_ids([transition["executor_job_id"]], jobs, "transition.executor")
    if plan["creative_brief"]["hook"] is not None:
        require_ids(plan["creative_brief"]["hook"]["proof_shot_ids"], shots, "hook.proof")
    if plan["task_type"] == "advertisement" and shots:
        hook = plan["creative_brief"]["hook"]
        if hook is None or not hook["proof_shot_ids"]:
            raise ValueError("广告必须有具体开场钩子、继续看的理由及兑现镜头")
        deadline = min(Fraction(2), Fraction(plan["video_spec"]["duration_s"]))
        if Fraction(hook["established_by_frame"], 1) / Fraction(plan["video_spec"]["fps"]) > deadline:
            raise ValueError("广告钩子须在开头两秒内建立；前五秒呈现核心内容")
    for mapping in plan.get("script_map", []):
        require_ids(mapping["shot_ids"], shots, "script_map.shots")
        require_ids(mapping["line_ids"], lines, "script_map.lines")
        require_ids(mapping["text_ids"], texts, "script_map.texts")
    for look_id, look in looks.items():
        palette_id = look["palette_asset_id"]
        if palette_id is None:
            # 同一场景的文字色彩方案可直接供主画面/图层使用，不强造PNG资产。
            used_jobs = {shot["primary_job_id"] for shot in shots.values()
                         if shot.get("look_id") == look_id}
            used_jobs.update(job_id for job_id, job in jobs.items()
                             if job["spec"].get("look_id") == look_id)
            look["consumer_job_ids"] = [job_id for job_id in jobs if job_id in used_jobs]
        else:
            require_ids([palette_id], assets, f"{look_id}.palette")
            look["consumer_job_ids"] = [
                job_id for job_id, job in jobs.items() if palette_id in job["inputs"]
            ]
            if not look["consumer_job_ids"]:
                raise ValueError(f"{look_id}实体色卡没有实际输入消费者")
    require_protection_frame_objects(assembly["layers"])
    Draft202012Validator(schema).validate(plan)
    require_authored_empty_windows(plan)
    visited, active, order = set(), set(), []

    def visit(job_id):
        if job_id in active:
            raise ValueError(f"DAG存在环：{job_id}")
        if job_id in visited:
            return
        active.add(job_id)
        for dependency in jobs[job_id]["depends_on"]:
            visit(dependency)
        active.remove(job_id)
        visited.add(job_id)
        order.append(job_id)

    for job_id in jobs:
        visit(job_id)
    video = plan["video_spec"]
    if video is not None:
        total, fps = video["total_frames"], Fraction(video["fps"])
        if abs(float(Fraction(total) / fps) - video["duration_s"]) > 1e-8:
            raise ValueError("video_spec帧数与秒数不一致")
        for layer in assembly["layers"]:
            use, target = layer["source_local_frames"], layer["target_frames"]
            if not 0 <= use["start"] < use["end"] or not 0 <= target["start"] < target["end"] <= total:
                raise ValueError("图层源窗/目标窗无效")
            rate = Fraction(layer.get("rate", "1/1"))
            if rate <= 0 or Fraction(use["end"] - use["start"]) / Fraction(layer["fps"]) / rate != Fraction(target["end"] - target["start"]) / fps:
                raise ValueError("图层源使用时长与目标窗不符")
            if layer.get("coverage") == "full_video" and target != {"start": 0, "end": total}:
                raise ValueError("full_video须覆盖全片")
            normalized_regions = []
            for region in layer.get("protected_regions", []):
                x0, y0, x1, y1 = region["rect_px"]
                if not 0 <= x0 < x1 <= video["width"] or not 0 <= y0 < y1 <= video["height"]:
                    raise ValueError(
                        f"图层保护区rect_px须为[x0,y0,x1,y1]两角边界，"
                        f"满足0≤x0<x1≤{video['width']}、0≤y0<y1≤{video['height']}；"
                        f"实际={region['rect_px']}")
                original = dict(region["frames"])
                if not 0 <= original["start"] < original["end"] <= total:
                    raise ValueError("保护区须使用全片目标时钟且位于全片内")
                a = max(target["start"], original["start"])
                b = min(target["end"], original["end"])
                if a < b:
                    normalized_regions.append({**region, "frames": {"start": a, "end": b}})
            # 创作稿的全片保护需求投影为当前层的活动窗；消费者只接正式局部交集。
            layer["protected_regions"] = normalized_regions
        decisions = plan.get("overlay_design")
        if decisions is not None:
            if len(overlay_ids) != len(assembly["layers"]):
                raise ValueError("使用叠层决策时所有层须有layer_id")
            decisions = project_overlay_decisions(decisions, overlay_ids, total)
            plan["overlay_design"] = decisions
            index(decisions, "decision_id")
            cursor = 0
            consumed = set()
            for decision in sorted(decisions, key=lambda d: d["frames"]["start"]):
                a, b = decision["frames"]["start"], decision["frames"]["end"]
                if a != cursor or not a < b <= total:
                    raise ValueError("叠层决策须连续覆盖全片")
                require_ids(decision["layer_ids"], overlay_ids, "overlay_design.layer_ids")
                if (decision["decision"] == "none") != (not decision["layer_ids"]):
                    raise ValueError("none为空；layers须有真实图层")
                active_ids = {key for key, value in overlay_ids.items()
                              if value["target_frames"]["start"] < b and value["target_frames"]["end"] > a}
                if set(decision["layer_ids"]) != active_ids:
                    raise ValueError("叠层决策与assembly实际活动层不一致")
                for key in decision["layer_ids"]:
                    target = overlay_ids[key]["target_frames"]
                    if not target["start"] <= a < b <= target["end"]:
                        raise ValueError("决策窗口须按层开始/结束点拆分")
                consumed.update(decision["layer_ids"])
                cursor = b
            if cursor != total or consumed != set(overlay_ids):
                raise ValueError("叠层决策覆盖或消费缺项")
        cursor = 0
        for shot in sorted(shots.values(), key=lambda s: s["frames"]["start"]):
            if shot["frames"]["start"] != cursor or shot["frames"]["end"] <= cursor:
                raise ValueError(
                    f"shots须按半开帧范围独占连续覆盖；镜头={shot['shot_id']}，"
                    f"期望start={cursor}，实际={shot['frames']}。"
                    "叠化重叠另用转场handles或视频层，不重叠主镜头frames")
            cursor = shot["frames"]["end"]
        if shots and cursor != total:
            raise ValueError("shots未覆盖目标总帧数")
        if sorted(item["shot_id"] for item in assembly["visual_items"]) != sorted(shots):
            raise ValueError("assembly必须逐镜消费唯一主片")
        for item in assembly["visual_items"]:
            use, target = item["source_use"], shots[item["shot_id"]]["frames"]
            if use.get("clock") == "planned_timeline":
                if assets[item["asset_id"]]["source"] != "planned" or Fraction(use["fps"]) != fps:
                    raise ValueError("planned_timeline只用于planned资产的目标CFR计划坐标")
            source_time = Fraction(use["local_frames"]["end"] - use["local_frames"]["start"])
            source_time /= Fraction(use["fps"]) * Fraction(use.get("rate", "1/1"))
            if source_time != Fraction(target["end"] - target["start"]) / fps:
                raise ValueError(
                    f"合成时长不符：shot={item['shot_id']}，source_use={use}，"
                    f"目标frames={target}，目标fps={fps}。"
                    "源帧除源fps/rate；目标帧除目标fps，不能混用")
        for job in jobs.values():
            for segment in job["segments"]:
                require_ids([segment["shot_id"]], shots, "segments.shot_id")
                window, local = job["timeline_frames"], segment["local_frames"]
                target = shots[segment["shot_id"]]["frames"]
                if window is None or not 0 <= local["start"] < local["end"] <= window["end"] - window["start"]:
                    raise ValueError(
                        f"segment超出job：job={job['job_id']}，shot={segment['shot_id']}，"
                        f"job.timeline_frames={window}，local_frames={local}。"
                        "局部时钟只减job起点；正常发布可显式--derive-timing派生")
                if job["kind"] == "primary" and (
                    window["start"] + local["start"] != target["start"]
                    or window["start"] + local["end"] != target["end"]
                ):
                    raise ValueError("primary局部segment与目标shot不对应")
    for look_id, look in looks.items():
        if abs(sum(color["weight"] for color in look["palette"]) - 1) > 1e-8:
            raise ValueError(f"{look_id}色彩比例之和不是1")
        if look["palette_asset_id"] is None:
            continue
        palette_asset = assets[look["palette_asset_id"]]
        if palette_asset["source"] == "planned":
            palette_job = jobs[palette_asset["producer_job_id"]]
            if palette_job["implementation"] != "palette_png" or palette_job["spec"]["palette"] != look["palette"]:
                raise ValueError("色卡制作规格与look不一致")
        for consumer in look["consumer_job_ids"]:
            if look["palette_asset_id"] not in jobs[consumer]["inputs"]:
                raise ValueError(f"{consumer}没有消费对应色卡")
    json.dumps(plan, ensure_ascii=False, allow_nan=False)
    return plan, order, schema_path


def cell(value):
    return str(value).replace("|", "／").replace("\n", "<br>")


def breakdown(plan):
    jobs = index(plan["jobs"], "job_id")
    assets = index(plan["assets"], "asset_id")
    lines = ["# 导演表", "", plan["creative_brief"]["core_message"], "",
             "## 镜头与制作", "",
             "|镜头／目标帧|观众所得|可见动作|摄影|主画面制作与原因|声音／显示字|",
             "|---|---|---|---|---|---|"]
    for shot in plan["shots"]:
        job = jobs[shot["primary_job_id"]]
        camera = shot["camera"]
        fields = [f"{shot['shot_id']} [{shot['frames']['start']},{shot['frames']['end']})",
                  shot["viewer_takeaway"], shot["visual"]["action"],
                  "；".join(camera.values()),
                  f"{job['method']} / {job['implementation']}：{job['reason']}",
                  "；".join(shot["line_ids"] + shot["text_ids"])]
        lines.append("|" + "|".join(cell(value) for value in fields) + "|")
    lines += ["", "## 主画面的事件与反馈", "",
              "以下为局部设计秒窗；实际动作与节奏仍需观察真实媒体。",
              "", "|job|局部秒|观众可见的新动作或信息|即时反馈|",
              "|---|---|---|---|"]
    for job in plan["jobs"]:
        if job["kind"] != "primary":
            continue
        tempo = job["spec"].get("tempo")
        events = tempo.get("events") if isinstance(tempo, dict) else None
        if not isinstance(events, list) or not events:
            lines.append("|" + "|".join(cell(value) for value in (
                job["job_id"], "未提供", "未提供事件秒窗", "未提供")) + "|")
            continue
        for event in events:
            if not isinstance(event, dict):
                lines.append("|" + "|".join(cell(value) for value in (
                    job["job_id"], "未提供", str(event), "未提供")) + "|")
                continue
            lines.append("|" + "|".join(cell(value) for value in (
                job["job_id"], event.get("at_s", "未提供"),
                event.get("action", "未提供"), event.get("feedback", "未提供"))) + "|")
    lines += ["", "## 色彩与光线", ""]
    for look in plan.get("visual_design", {}).get("looks", []):
        palette_id = look["palette_asset_id"]
        if palette_id is None:
            palette_path = "未生成实体色卡；使用同版场景色彩规格"
        else:
            palette_asset = assets[palette_id]
            palette_path = palette_asset["path"] if palette_asset["source"] == "existing" else palette_asset["planned_path"]
        lines += [f"### {look['name']}", "",
                  "；".join(f"{c['name']} {c['hex']} {c['weight']:.0%}：{c['role']}" for c in look["palette"]),
                  "", look["lighting"] + "；" + look["contrast"], "",
                  "肤色：" + (look["skin_treatment"] if look["skin_treatment"] is not None else "未指定"), "",
                  f"色卡：{palette_path}；消费者：" + "、".join(look["consumer_job_ids"]), ""]
    lines += ["## 字幕以外的叠层", "",
              "|镜头|目标帧|是否叠层及理由|图层|", "|---|---|---|---|"]
    for decision in plan.get("overlay_design", []):
        for shot in plan["shots"]:
            a = max(decision["frames"]["start"], shot["frames"]["start"])
            b = min(decision["frames"]["end"], shot["frames"]["end"])
            if a < b:
                lines.append("|" + "|".join(cell(x) for x in (
                    shot["shot_id"], f"[{a},{b})",
                    ("不加层" if decision["decision"] == "none" else "叠层") + "；" + decision["reason"],
                    "、".join(decision["layer_ids"]))) + "|")
    for layer in plan["assembly"]["layers"]:
        producer = assets[layer["asset_id"]]["producer_job_id"]
        implementation = jobs[producer]["implementation"] if producer else "已有真实图层"
        lines.append(f"\n图层 {layer.get('layer_id', layer['asset_id'])}：{layer.get('purpose', '按原计划消费')}；"
                     f"{implementation}；{layer['target_frames']}；{layer.get('attachment', '按原合同')}；z={layer['z_order']}")
    lines += ["", "## 派工与输入输出", "",
              "|job|制作方法／具体实现|选择原因|目标窗口／镜头|输入|输出|依赖|",
              "|---|---|---|---|---|---|---|"]
    for job in plan["jobs"]:
        fields = [job["job_id"], f"{job['method']} / {job['implementation']}",
                  job["reason"], str(job["timeline_frames"]) + "；" + "、".join(s["shot_id"] for s in job["segments"]),
                  "、".join(job["inputs"]), "、".join(job["outputs"]), "、".join(job["depends_on"])]
        lines.append("|" + "|".join(cell(value) for value in fields) + "|")
    lines += ["", "## 控制需求与参考", "",
              "|控制项|覆盖镜头|解决方式与理由|消费方|", "|---|---|---|---|"]
    for req in plan["reference_requirements"]:
        fields = [req["role"] + "：" + "、".join(req["provides"]), "、".join(req["shot_ids"]),
                  req["resolution"] + "；" + req["reason"], "、".join(req["consumer_job_ids"])]
        lines.append("|" + "|".join(cell(value) for value in fields) + "|")
    lines += ["", "## 逐字声音与准确显示字", "",
              "|句ID|说话者／来源|逐字正文|表达／目标帧|", "|---|---|---|---|"]
    for line in plan["audio_plan"]["lines"]:
        fields = [line["line_id"], line["speaker"] + " / " + line["source"]["kind"],
                  line["text"], line["delivery"] + "；" + str(line["active_frames"])]
        lines.append("|" + "|".join(cell(value) for value in fields) + "|")
    for text in plan["display_text"]:
        lines.append(f"\n显示字 {text['text_id']}：{text['content']}；目标帧 {text['frames']}；制作 {text['producer_job_id']}")
    for unit in plan.get("visual_design", {}).get("information_units", []):
        lines.append(f"\n声画分工 {unit['unit_id']}：显示字 {'、'.join(unit['screen_text_ids'])}；"
                     f"原句 {'、'.join(unit['spoken_line_ids'])}；声音新增 {unit['spoken_advance']}；"
                     f"重复取舍 {unit['redundancy_reason']}")
    lines += ["", "声音组织：" + plan["assembly"]["audio_policy"],
              "", "## 切点与待完成项", ""]
    for transition in plan["assembly"]["transitions"]:
        lines.append(f"- 帧{transition['cut_frame']}：{transition['from_shot_id']}→{transition['to_shot_id']}，"
                     f"{transition['type']}；{transition['match']}；声音：{transition['audio_policy']}")
    for issue in plan["unresolved"]:
        lines.append(f"- {issue['required_before']}：{issue['description']}")
    lines += ["", "当前为制作设计；媒体、实际语音边界和视觉效果由生产后证据确认。", ""]
    return "\n".join(lines)


def publish(draft_path, output, delivery_dir=None):
    draft_path, output = Path(draft_path), Path(output)
    visible = os.environ.get("A2V_OUTPUT_DIR")
    if visible and output.resolve().is_relative_to(Path(visible).resolve()):
        raise ValueError("计划、源文和证据必须写MA工作区任务目录，不能写可见outputs")
    plan, order, schema_path = compile_draft(json.loads(draft_path.read_text()))
    if plan["example_only"]:
        raise ValueError("教学草稿不能作为正式current发布")
    source = plan["script_source"]
    if source is not None and digest(source["path"]) != source["sha256"]:
        raise ValueError("真实剧本字节与script_source哈希不一致")
    version = plan["plan_version"]
    plan_path = output / f"source/plans/director-plan.{version}.json"
    versioned_md = output / f"source/plans/director-breakdown.{version}.md"
    current_md = (Path(delivery_dir) if delivery_dir is not None else output) / "director-breakdown.md"
    evidence_path = output / f"source/evidence/plan/compile.{version}.json"
    draft_copy = output / f"source/projects/plan/director-compiled-input.{version}.json"
    for path in (plan_path, versioned_md, evidence_path, draft_copy):
        if path.exists():
            raise FileExistsError(f"保留旧版；新设计需新plan_version：{path}")
    plan_bytes = (json.dumps(plan, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()
    md_bytes = breakdown(plan).encode()
    for path in (plan_path, versioned_md, evidence_path, draft_copy):
        path.parent.mkdir(parents=True, exist_ok=True)
    current_md.parent.mkdir(parents=True, exist_ok=True)
    plan_path.write_bytes(plan_bytes)
    versioned_md.write_bytes(md_bytes)
    current_md.write_bytes(md_bytes)
    draft_copy.write_bytes(draft_path.read_bytes())
    pointer = {
        "contract_version": "a2v.current-plan/2", "task_id": plan["task_id"], "plan_version": version,
        "plan_path": str(plan_path), "breakdown_path": str(current_md),
        "versioned_breakdown_path": str(versioned_md), "plan_sha256": digest(plan_path),
        "breakdown_sha256": digest(current_md), "versioned_breakdown_sha256": digest(versioned_md)
    }
    (output / "source/plans/current-plan.json").write_text(
        json.dumps(pointer, ensure_ascii=False, indent=2) + "\n")
    evidence = {
        "status": "pass", "scope": "schema_ID_producer_reference_binding_coverage_DAG_frame_palette_not_creative_or_visual",
        "observed_at": datetime.now(timezone.utc).isoformat(), "task_id": plan["task_id"],
        "plan_version": version, "draft_sha256": digest(draft_path), "plan_sha256": digest(plan_path),
        "compiler_sha256": digest(__file__), "schema_sha256": digest(schema_path),
        "topological_job_order": order, "jobs": len(plan["jobs"]), "assets": len(plan["assets"]),
        "plan_path": str(plan_path), "breakdown_path": str(current_md),
        "breakdown_sha256": digest(current_md),
        "versioned_breakdown_path": str(versioned_md),
        "versioned_breakdown_sha256": digest(versioned_md),
        "current_plan_path": str(output / "source/plans/current-plan.json"),
        "current_plan_sha256": digest(output / "source/plans/current-plan.json"),
        "evidence_path": str(evidence_path),
        "compiled_input_path": str(draft_copy), "compiled_input_sha256": digest(draft_copy)
    }
    evidence_path.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n")
    return evidence


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--draft", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--delivery-dir", required=True,
                        help="可见输出目录，只写director-breakdown.md")
    args = parser.parse_args()
    print(json.dumps(publish(args.draft, args.output_dir, args.delivery_dir), ensure_ascii=False))


if __name__ == "__main__":
    main()
