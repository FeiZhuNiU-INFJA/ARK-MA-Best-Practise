#!/usr/bin/env python3
"""Review actual video and audio via Ark; retain full temporal coverage and hashes."""
import argparse
import base64
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
import urllib.parse
import urllib.request

from studio_runtime import Client, PRIVATE, REVIEWER_CONFIG, artifact_url, load, output_records, save
from media_tools import ffmpeg_binary


def command(args):
    result = subprocess.run(args, capture_output=True, text=True, timeout=300)
    if result.returncode:
        raise RuntimeError(result.stderr[-2000:])
    return result


def direction_from_plan(plan):
    return {"objective": plan["brief"].get("objective"),
            "shots": [{"id": shot.get("id"), "purpose": shot["purpose"]}
                      for shot in plan.get("shots", []) if shot.get("purpose")]}


def review_file(video, requirements, client=None, *, direction=None):
    client = client or Client()
    config = load(REVIEWER_CONFIG)
    video = Path(video).resolve()
    probe = json.loads(command([os.environ.get("FFPROBE_BINARY", "ffprobe"), "-v", "error", "-show_format", "-show_streams", "-of", "json", str(video)]).stdout)
    duration = float(probe["format"]["duration"])
    audio_present = any(s["codec_type"] == "audio" for s in probe["streams"])
    digest = hashlib.sha256(video.read_bytes()).hexdigest()
    cache_key = hashlib.sha256(json.dumps({"video_sha256": digest, "requirements": requirements, "direction": direction, "config": config, "scope_version": 6}, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    cache = PRIVATE/"reviews"/(cache_key+".json")
    existing = load(cache)
    if existing and existing.get("coverage_complete") is True:
        return dict(existing, reviewed_file=video.name)
    chunk_seconds = config["chunk_seconds"]
    count = math.ceil(duration/chunk_seconds)
    if count > config["max_chunks"]:
        raise ValueError("Review coverage exceeds configured chunk budget; no partial coverage is treated as full review")
    chunks = []
    ffmpeg = ffmpeg_binary()
    with tempfile.TemporaryDirectory(prefix="a2v-media-review-") as temporary:
        directory = Path(temporary)
        for index in range(count):
            start, span = index*chunk_seconds, min(chunk_seconds, duration-index*chunk_seconds)
            part_cache = PRIVATE/"reviews"/(cache_key+f"-{index}.json")
            part = load(part_cache)
            if part and part.get("status") == "completed":
                chunks.append(part)
                continue
            picture, audio = directory/"part.mp4", directory/"part.mp3"
            command([ffmpeg, "-y", "-v", "error", "-ss", str(start), "-i", str(video), "-t", str(span),
                "-map", "0:v:0", "-an", "-vf", "scale=w='min(720,iw)':h=-2", "-c:v", "libx264", "-preset", "fast", "-crf", "18", str(picture)])
            content = [{"type": "input_video", "video_url": "data:video/mp4;base64,"+base64.b64encode(picture.read_bytes()).decode(), "fps": config["sample_fps"]}]
            if index == 0 and direction:
                opening = directory / "opening.jpg"
                command([ffmpeg, "-y", "-v", "error", "-i", str(video), "-map", "0:v:0",
                         "-frames:v", "1", "-vf", "scale=w='min(1600,iw)':h='min(1600,ih)':force_original_aspect_ratio=decrease", "-q:v", "2", str(opening)])
                content.append({"type": "input_image", "image_url": "data:image/jpeg;base64," +
                                base64.b64encode(opening.read_bytes()).decode()})
            if audio_present:
                command([ffmpeg, "-y", "-v", "error", "-ss", str(start), "-i", str(video), "-t", str(span),
                         "-vn", "-c:a", "libmp3lame", "-b:a", "160k", str(audio)])
                content.append({"type": "input_audio", "audio_url": "data:audio/mpeg;base64,"+base64.b64encode(audio.read_bytes()).decode()})
            prompt = ("独立审查附带真实视频片段和对应音轨，不依据生成提示词猜测内容。该片段在成片中开始于 "
                + str(start)+" 秒，长度 "+str(span)+" 秒；完整成片时长为 "+str(duration)
                + " 秒，这是第 "+str(index+1)+"/"+str(count)+" 个连续审查片段。"
                + ("此段包含真实成片结尾。" if index == count-1 else "此段结束是审查切分点，后面还有连续片段；不能把切分造成的句子中断判为成片截尾。")
                + "声音存在："+str(audio_present)
                + "。实际要求："+json.dumps(requirements, ensure_ascii=False)
                + "。返回JSON：video_summary，audio_summary，speech_present，heard_speech_excerpt(实际听到的一小段原话，无语音则为空)，caption_speech_sync:{observed(是否实际观察到字幕与语音内容及时序相符),evidence}，"
                  "checks:[{requirement(原文),passed,evidence}]，observations:[{time_seconds(片段内数字秒),finding}]，"
                  "scores:{story,identity,space,time,rhythm,audiovisual}(1-5)，"
                  "defects:[{time_seconds,severity(low/medium/high/critical),owning_layer,finding}]，uncertainty:[]。"
                  "检查动作因果、主体、可读文字、实际声音内容和基本同步。"
                  "跨片段或静态约束无法在本片段证明时明确说明。没有音轨时按无声要求评判。"
                  "对完整时长、整片叙事、所有章节覆盖等全片要求，本片段不能证明时passed=null，不要因审查片段较短而判false。"
                  "收尾可以有阅读和听解说的停留；根据其叙事作用评价，不能仅凭尾段无位移就判整片没有动画。"
                  "没有提供工程包、字体或交付文件，不能把这些未提供的审查输入作为成片缺陷。"
                  "不要把仅凭听觉猜测的物体认作画面事实，不凭波形声称听过，不把2fps采样称为逐帧检查。")
            if direction:
                prompt += ("。导演意图供观察参考，仅把实际要求列入 checks。在 observations 记录片段内可见或可听的证据及时间点。"
                           "局部片段无法判定全片效果时写入 uncertainty。导演意图：" + json.dumps(direction, ensure_ascii=False))
            if index == 0 and direction:
                prompt += ("。附图为本次送审文件的实际首帧。请在 observations 定位第一眼可辨的主体、主次关系与具体美术选择；"
                           "结合随后的视频观察，指出运动或声音新揭示了什么。只有与本片观看意图相关时才建议改动，给出具体机位、造型、表演或剪点。"
                           "若为局部试片，只评此段；若首帧是黑场、渐显或先声后画，结合随后可辨的首个画面判断。")
            content.append({"type": "input_text", "text": prompt})
            response = client.request("POST", "/responses", {"model": config["model"], "thinking": {"type": "disabled"},
                "input": [{"role": "user", "content": content}], "max_output_tokens": 4096}, timeout=120)
            text = "\n".join(c.get("text", "") for m in response.get("output", []) for c in m.get("content", []) if c.get("type") == "output_text")
            if response.get("status") != "completed" or "{" not in text:
                raise RuntimeError("Media review did not complete; do not mark unreviewed media as passed")
            findings, _ = json.JSONDecoder().raw_decode(text[text.index("{"):])
            if not isinstance(findings.get("checks"), list) or not isinstance(findings.get("scores"), dict) or not isinstance(findings.get("observations"), list):
                raise ValueError("Media reviewer must return checks, scores and actual observations")
            raw_findings = json.loads(json.dumps(findings))
            outside=[];kept=[]
            for defect in findings.get("defects",[]):
                if any(w in str(defect.get("owning_layer", "")).lower() for w in ("delivery","package","交付","打包","来源包")):
                    outside.append(defect)
                else:kept.append(defect)
            findings["defects"]=kept
            part = {"status": "completed", "start_seconds": start, "end_seconds": start+span,
                    "response_id": response.get("id"), "returned_model": response.get("model"),
                    "usage": response.get("usage"), "findings": findings,"raw_findings":raw_findings,"raw_response":response,"excluded_out_of_scope_findings":outside}
            save(part_cache, part); chunks.append(part)
    result = {"reviewed_file": video.name, "reviewed_sha256": digest, "requested_model": config["model"],
        "method": "Ark Responses actual input_video plus input_audio; video sampled at "+str(config["sample_fps"])+" fps; not human audition or frame-by-frame review",
        "duration_seconds": duration, "audio_present": audio_present, "coverage_complete": len(chunks) == count,
        "requirements": requirements, "chunks": chunks}
    save(cache, result)
    return result


def review_session_file(client, session, basename, expected_hash, plan):
    if Path(basename).name != basename or Path(basename).suffix.lower() not in (".mp4", ".mov", ".mkv", ".webm"):
        raise ValueError("Review accepts a registered video basename, never arbitrary paths or URLs")
    if getattr(type(client), "artifact_path", None):
        video = client.artifact_path(basename, expected_hash)
        return review_file(video, plan["brief"]["mandatory_requirements"], client, direction=direction_from_plan(plan))
    for record in output_records(client, session):
        if record.get("filename") != basename or record.get("status") != "active":
            continue
        url = artifact_url(client, record)
        if urllib.parse.urlparse(url).scheme != "https":
            raise ValueError("Registered review input needs HTTPS")
        with tempfile.TemporaryDirectory(prefix="a2v-scoped-review-") as temporary:
            video = Path(temporary)/basename
            with urllib.request.urlopen(url, timeout=120) as response, video.open("wb") as target:
                while True:
                    block = response.read(1024*1024)
                    if not block:
                        break
                    target.write(block)
            if hashlib.sha256(video.read_bytes()).hexdigest() != expected_hash:
                continue
            return review_file(video, plan["brief"]["mandatory_requirements"], client, direction=direction_from_plan(plan))
    raise ValueError("Publish the current video to the session output store and supply its exact SHA-256 first")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path); parser.add_argument("manifest", type=Path); parser.add_argument("output", type=Path)
    args = parser.parse_args()
    plan = json.loads(args.manifest.read_text())
    report = review_file(args.video, plan["brief"]["mandatory_requirements"], direction=direction_from_plan(plan))
    save(args.output, report)
    print(json.dumps(report, ensure_ascii=False))
