#!/usr/bin/env python3
"""Compare a delivered video with real reference images through Ark vision."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import tempfile

from studio_runtime import Client, PRIVATE, REVIEWER_CONFIG, load, save
from media_review import command
from media_tools import ffmpeg_binary


def review(video, references, requirements, client=None, context=None):
    from PIL import Image
    import io
    import math
    client = client or Client()
    video = Path(video).resolve()
    refs = [Path(p).resolve() for p in references]
    config = load(REVIEWER_CONFIG)
    if not refs or len(refs) > config.get("max_reference_images", 8):
        raise ValueError("Reference images exceed the configured review budget or are absent")
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    identity = {"video_sha256": digest(video), "references": [{"name": p.name, "sha256": digest(p)} for p in refs],
                "requirements": requirements, "config": config, "context": context, "review_version": 5}
    cache_key = hashlib.sha256(json.dumps(identity, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    cache = PRIVATE / "reviews" / ("reference-" + cache_key + ".json")
    existing = load(cache)
    if existing and existing.get("coverage_complete"): return existing
    probe = json.loads(command(["ffprobe", "-v", "error", "-show_format", "-of", "json", str(video)]).stdout)
    duration = float(probe["format"]["duration"])
    count = math.ceil(duration / config["chunk_seconds"])
    if count > config["max_chunks"]: raise ValueError("Reference review exceeds configured complete coverage budget")
    reference_content = []
    for i, p in enumerate(refs):
        reference_content.append({"type": "input_text", "text": f"Reference {i + 1}: {p.name}. Follow the entity/reference bindings below; without bindings reference1 is primary."})
        with Image.open(p) as original:
            im = original.convert("RGB"); im.thumbnail((1024,1024)); buffer = io.BytesIO(); im.save(buffer, format="PNG")
        reference_content.append({"type": "input_image", "image_url": "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()})
    chunks, all_shots, all_defects, excluded = [], [], [], []
    with tempfile.TemporaryDirectory(prefix="a2v-reference-review-") as tmp:
        for index in range(count):
            start = index*config["chunk_seconds"]; span = min(config["chunk_seconds"], duration-start)
            part = Path(tmp) / "video.mp4"
            command([ffmpeg_binary(), "-y", "-v", "error", "-ss", str(start), "-i", str(video), "-t", str(span),
                     "-an", "-vf", "scale=w='min(720,iw)':h=-2", "-c:v", "libx264", "-preset", "fast", "-crf", "18", str(part)])
            content = list(reference_content) + [{"type": "input_video", "video_url": "data:video/mp4;base64," + base64.b64encode(part.read_bytes()).decode(), "fps": config["sample_fps"]}]
            content.append({"type": "input_text", "text":
                "比较真实参考图与视频，只评可见身份/空间/动作/视觉。不要用普通产品或人物知识替代参考中的独特设计。"
                "遵守逐实体reference bindings，identity不能被motion/camera donor覆盖。"
                "没有声音与工程包输入，不能评价音频或交付缺失；看不清/遮挡写not_visible或uncertain，不算已证明drift或consistent。"
                "每项drift明确指出参考图与具体视频时间点的可见差异。用附带真实镜头帧边界，不猜测剪辑时长。"
                f"片段成片起点{start}秒，长{span}秒。所有返回时间均为本片段内数字秒，不能超出片段。"
                + "要求：" + json.dumps(requirements,ensure_ascii=False) + "。实体/镜头/参考职责：" + json.dumps(context,ensure_ascii=False)
                + "。返回JSON：overall_assessment,identity_score(1-5),visual_expression_score(1-5),reference_features:[],"
                  "shots:[{start_seconds,end_seconds,description,identity_checks:[{feature,status:consistent|drift|not_visible|uncertain,evidence}],action_findings,visual_expression}],"
                  "defects:[{time_seconds,severity,owning_layer,finding,recommended_fix}],strengths:[],limitations:[]。"
                  "没有声称逐帧审查或人审；采样可能漏掉短暂接触，需明确限制。"})
            response = client.request("POST", "/responses", {"model": config["model"], "thinking": {"type": "disabled"},
                "input": [{"role": "user", "content": content}], "max_output_tokens": 6000}, timeout=180)
            text = "\n".join(c.get("text", "") for m in response.get("output", []) for c in m.get("content", []) if c.get("type") == "output_text")
            if response.get("status") != "completed" or "{" not in text: raise RuntimeError("Reference review did not complete")
            findings, _ = json.JSONDecoder().raw_decode(text[text.index("{"):])
            if not isinstance(findings.get("shots"), list) or not isinstance(findings.get("defects"), list):
                raise ValueError("Reference reviewer omitted shot evidence")
            raw = json.loads(json.dumps(findings))
            for key in ("identity_score", "visual_expression_score"):
                if type(findings.get(key)) not in (int,float) or not 1 <= findings[key] <= 5:
                    raise ValueError("Reference review score must be a real number1..5")
            for shot in findings["shots"]:
                a,b=shot.get("start_seconds"),shot.get("end_seconds")
                if type(a) not in (int,float) or type(b) not in (int,float) or not 0<=a<b<=span+.05:
                    raise ValueError("Reference review has invalid temporal evidence")
                shot["start_seconds"] += start; shot["end_seconds"] += start
            kept=[]
            for defect in findings["defects"]:
                layer=str(defect.get("owning_layer", "")).lower()
                if any(w in layer for w in ("audio","sound","music","音频","声音","混音","音乐","delivery","package","交付","打包","来源包")):
                    excluded.append(defect);continue
                t=defect.get("time_seconds")
                if type(t) not in (int,float) or not 0<=t<=span: raise ValueError("Reference defect time outside observed video")
                defect["time_seconds"] += start; kept.append(defect)
            findings["defects"]=kept; all_shots.extend(findings["shots"]);all_defects.extend(kept)
            chunks.append({"start_seconds":start,"end_seconds":start+span,"response_id":response.get("id"),
                           "returned_model":response.get("model"),"usage":response.get("usage"),"raw_findings":raw,"findings":findings})
    result=dict(identity,duration_seconds=duration,coverage_complete=len(chunks)==count,chunks=chunks,
                method="Ark actual reference images downsampled to1024 plus complete video sampled at configured fps; visual-only",
                excluded_out_of_scope_findings=excluded,
                findings={"shots":all_shots,"defects":all_defects,
                          "identity_score":min(c["findings"].get("identity_score",1) for c in chunks),
                          "visual_expression_score":min(c["findings"].get("visual_expression_score",1) for c in chunks)})
    save(cache,result);return result


def review_session(client, session, data, plan):
    from session_artifacts import read_artifact
    from production_contract import identity_refs
    assets={a["id"]:a for a in plan.get("assets",[]) if a.get("id")}
    ids=data.get("reference_asset_ids",[]); entities=data.get("entity_ids",[])
    if not isinstance(ids,list) or not ids or any(i not in assets for i in ids): raise ValueError("Use registered reference asset IDs")
    if not set(entities)<=set(e["id"] for e in plan.get("entities",[])): raise ValueError("Unknown review entity")
    if not set(identity_refs(plan,entities))<=set(ids):
        raise ValueError("Attach every reviewed entity's canonical identity reference")
    with tempfile.TemporaryDirectory(prefix="a2v-scoped-identity-") as temp:
        directory=Path(temp); video=directory/"review.mp4"
        video.write_bytes(read_artifact(client,session,data["basename"],data["sha256"]))
        paths=[]
        for i,aid in enumerate(ids):
            a=assets[aid]
            if a.get("kind")!="image" or not a.get("sha256"): raise ValueError("Reference must be registered image with actual SHA")
            basename=a.get("published_basename") or Path(a["path"]).name
            p=directory/(str(i)+"-"+basename)
            p.write_bytes(read_artifact(client,session,basename,a["sha256"],20*1024*1024));paths.append(p)
        context={"entities":[e for e in plan.get("entities",[]) if e["id"] in entities],
                 "reference_images":[{"index":i+1,"asset_id":aid,"sha256":assets[aid]["sha256"]} for i,aid in enumerate(ids)],
                 "bindings":[b for b in plan.get("reference_bindings",[]) if b["asset_id"] in ids],
                 "shots":[s for s in plan.get("shots",[]) if set(s.get("entity_ids",[]))&set(entities) and
                    (assets.get(s.get("base",{}).get("asset_id"),{}).get("sha256")==data["sha256"] or
                     any(assets.get(c.get("asset_id"),{}).get("sha256")==data["sha256"] for c in s.get("candidates",[])))],
                 "time_semantics":"Reviewing source clip: shot frame bounds are final editorial positions; report source-local times"}
        result=review(video,paths,plan["brief"]["mandatory_requirements"],client,context)
        result["entity_ids"]=entities;return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reference", type=Path, action="append", required=True)
    args = parser.parse_args()
    result = review(args.video, args.reference, load(args.manifest)["brief"]["mandatory_requirements"])
    save(args.output, result)
    print(json.dumps(result["findings"], ensure_ascii=False, indent=2))
