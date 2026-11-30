#!/usr/bin/env python3
"""Generate a planned Seed Audio track directly in the MA sandbox."""
import argparse
import base64
import fcntl
import hashlib
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image

from doubao_voice import (
    AUDIO_MODEL, AUDIO_PROVIDER, VoiceRejected, audio_request, check_fields,
    generate_audio, headers_for, inspect_audio, new_request_id, sha,
    timed_cues, verify_audio, write_srt,
)

MAX_REFERENCE_BYTES = 10 * 1024 * 1024


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    pending = path.with_name(path.name + ".part")
    pending.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    pending.replace(path)


def references_for(root, request, plan):
    references = request.get("references", [])
    if not isinstance(references, list) or len(references) > 3:
        raise ValueError("最多可提供三条音频参考或一张图片")
    assets = {asset["id"]: asset for asset in plan["assets"]}
    inputs, provenance = [], []
    for reference in references:
        check_fields(reference, "asset_id type")
        kind = reference.get("type")
        asset = assets.get(reference.get("asset_id"))
        if kind not in ("audio", "image") or not asset:
            raise ValueError("参考须为计划中登记的音频或图片资产")
        path = Path(asset["path"])
        path = (root / path).resolve()
        if not (path.is_relative_to(root) or path.is_relative_to(Path("/mnt/session/uploads"))):
            raise ValueError("参考文件须位于工程目录或会话上传目录")
        with path.open("rb") as stream:
            content = stream.read(MAX_REFERENCE_BYTES + 1)
        if len(content) > MAX_REFERENCE_BYTES:
            raise ValueError("参考文件超过 10 MiB")
        actual_hash = hashlib.sha256(content).hexdigest()
        if actual_hash != asset.get("sha256"):
            raise ValueError("参考文件 SHA-256 与制作计划不一致")
        if kind == "image":
            with Image.open(BytesIO(content)) as image:
                if image.format not in ("JPEG", "PNG", "WEBP"):
                    raise ValueError("参考图片请用 JPEG、PNG 或 WebP")
                image.verify()
        else:
            duration, formats = inspect_audio(path)
            if duration > 30 or not {"wav", "mp3", "ogg"}.intersection(formats):
                raise ValueError("参考音频请用不超过 30 秒的 WAV、MP3 或 Ogg")
        inputs.append({kind + "_data": base64.b64encode(content).decode("ascii")})
        provenance.append({"asset_id": asset["id"], "type": kind, "sha256": actual_hash})
    speaker = request.get("speaker")
    if any(ref["type"] == "image" for ref in provenance) and (len(inputs) != 1 or speaker):
        raise ValueError("参考图片须单独使用")
    if speaker:
        if len(inputs) == 3:
            raise ValueError("预置音色也占一个音频参考名额")
        inputs.append({"speaker": speaker})
    return inputs, provenance


def generate_track(project, plan_path, request_path, expected_revision):
    root = project.resolve()
    plan = read_json(plan_path)
    if plan.get("workflow_version", 2) != 2 or plan.get("revision") != expected_revision:
        raise ValueError("请使用当前已受理的制作计划")
    if plan.get("audio", {}).get("mode") == "silent":
        raise ValueError("静音任务不生成音轨")
    request = read_json(request_path)
    payload = audio_request(request)
    output = request["output_path"]
    audio = (root / output).resolve()
    if not audio.is_relative_to(root):
        raise ValueError("输出须位于工程目录")
    jobs = [job for job in plan["generation_jobs"]
            if job.get("kind") == "audio" and output in job.get("output_paths", ())]
    if len(jobs) != 1:
        raise ValueError("输出须匹配制作计划中的一个音频生成任务")
    job = jobs[0]
    inputs, provenance = references_for(root, request, plan)
    if inputs:
        payload["references"] = inputs
    signature = hashlib.sha256(json.dumps({
        "request": request, "references": provenance,
    }, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

    ledger = root / ".seed-audio"
    ledger.mkdir(mode=0o700, exist_ok=True)
    state_path = ledger / (hashlib.sha256(output.encode()).hexdigest() + ".json")
    receipt_path = audio.with_name(audio.stem + ".audio.json")
    with (ledger / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = read_json(state_path) if state_path.exists() else None
        if state:
            if state["signature"] != signature:
                raise ValueError("该路径已绑定另一份请求，请使用计划中的另一候选路径")
            if state["status"] != "received":
                return dict(state, reused=True)
            if receipt_path.is_file() and audio.is_file():
                receipt = read_json(receipt_path)
                if receipt.get("request_signature") != signature or receipt.get("audio_sha256") != sha(audio):
                    raise ValueError("已生成文件与收据不匹配")
                return dict(receipt, reused=True)
        else:
            if audio.exists() or receipt_path.exists():
                raise ValueError("目标音频或收据已存在，请选择其他候选路径")
            cap = plan.get("_controller_budget_approval", {}).get("caps", {}).get("max_audio_calls")
            if cap is not None and sum(1 for _ in ledger.glob("*.json")) >= cap:
                raise ValueError("已达到用户设置的音频生成上限")
            audio.parent.mkdir(parents=True, exist_ok=True)
            request_id = new_request_id()
            headers = headers_for(request_id)
            state = {"signature": signature, "job_id": job["id"],
                     "status": "submission_unknown", "request_id": request_id}
            write_json(state_path, state)
            pending = ledger / (state_path.stem + audio.suffix)
            try:
                provider = generate_audio(payload, headers, pending)
            except VoiceRejected as error:
                state.update(status="failed", message=str(error))
                write_json(state_path, state)
                return state
            state.update(status="received", provider=provider)
            write_json(state_path, state)

        pending = ledger / (state_path.stem + audio.suffix)
        provider = state["provider"]
        source = pending if pending.is_file() else audio
        duration = verify_audio(source)
        subtitle = provider.get("subtitle") or {}
        cues, words = timed_cues(subtitle.get("sentences", []), duration, millis=True)
        if payload["audio_config"]["enable_subtitle"] and not cues:
            raise ValueError("豆包生成的对白未返回实际字幕")
        receipt = {
            "schema_version": 1, "status": "completed", "provider": AUDIO_PROVIDER,
            "model": AUDIO_MODEL, "request_signature": signature, "request_id": state["request_id"],
            "log_id": provider["log_id"], "audio_basename": audio.name, "audio_sha256": sha(source),
            "duration_seconds": duration, "full_decode_pass": True, "role": request["role"],
            "output_path": output, "references": provenance,
            "provider_duration_seconds": provider.get("duration"),
            "original_duration_seconds": provider.get("original_duration"),
            "timing_source": "doubao_generated_subtitles" if cues else "decoded_full_audio",
            "options": {key: value for key, value in request.items() if key != "prompt"},
        }
        if cues:
            captions = audio.with_suffix(".srt")
            boundaries = audio.with_suffix(".boundaries.json")
            write_srt(captions, cues)
            write_json(boundaries, {"timing_source": receipt["timing_source"],
                                    "cues": cues, "words": words, "provider_data": subtitle})
            receipt.update(boundary_count=len(cues), first_spoken_start_seconds=cues[0]["start_seconds"],
                           last_spoken_end_seconds=cues[-1]["end_seconds"], captions_basename=captions.name,
                           captions_sha256=sha(captions), boundaries_basename=boundaries.name,
                           boundaries_sha256=sha(boundaries))
        if source == pending:
            pending.replace(audio)
        write_json(receipt_path, receipt)
        return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--expected-revision", type=int, required=True)
    args = parser.parse_args()
    try:
        receipt = generate_track(args.project, args.plan, args.request, args.expected_revision)
    except (OSError, RuntimeError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "failed", "message": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(receipt, ensure_ascii=False))
    return 0 if receipt["status"] == "completed" else 1


if __name__ == "__main__":
    sys.exit(main())
