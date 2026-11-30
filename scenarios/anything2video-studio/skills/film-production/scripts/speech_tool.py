"""在 MA 会话内生成豆包语音、独立音频和可核验的收据包。"""
import asyncio
import base64
import fcntl
import hashlib
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import tempfile
import zipfile

from doubao_voice import (
    AUDIO_MODEL, AUDIO_PROVIDER, TTS_PROVIDER, VoiceRejected, audio_request, check_fields,
    generate_audio, headers_for, inspect_audio, new_request_id, normalize_text, sha,
    speech_request, stream_speech, timed_cues, verify_audio, write_srt,
)


def _fingerprint(data):
    return hashlib.sha256(json.dumps(data, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def _output_prefix(data):
    prefix = data.get("output_prefix", "narration")
    if not isinstance(prefix, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,48}", prefix):
        raise ValueError("output_prefix 用简短 ASCII 文件名前缀，例如 narration")
    return prefix


def _legacy_speech(client, session, request, prefix):
    """旧快照仍可继续已采用的语音提供方。"""
    from importlib.metadata import version
    from legacy_edge_speech import synthesize
    from studio_runtime import PRIVATE, load, save
    signature = _fingerprint({"request": request, "prefix": prefix, "edge_tts_version": version("edge-tts")})
    work = PRIVATE / "speech" / session / signature
    work.mkdir(parents=True, exist_ok=True)
    cached = load(work/"mounted.json")
    if cached and client.request("GET", "/files/"+cached["bundle_file_id"]).get("status") == "active":
        return dict(cached, reused=True)
    save(work/"request.json", request)
    receipt = asyncio.run(synthesize(work/"request.json", work/prefix))
    names = [receipt[k+"_basename"] for k in ("audio", "text", "captions", "boundaries")] + [prefix+".speech.json"]
    state = {"receipt": receipt, "names": names}
    return _mount(client, session, work, state)


def _mount(client, session, work, state):
    if getattr(type(client), "publish_speech", None):
        return client.publish_speech(work, state)
    from studio_runtime import save
    from seed_media import _mounted
    bundle = work / "voice-bundle.zip"
    route = f"/sessions/{session}/resources"
    receipt = state["receipt"]
    files = state["names"]
    if not bundle.is_file():
        partial = bundle.with_suffix(".part")
        with zipfile.ZipFile(partial, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for name in files:
                archive.write(work/name, name)
        partial.replace(bundle)
    resource = state.get("resource")
    if resource:
        already_mounted = _mounted(client, route, resource["mount_path"])
    else:
        resource = client.upload_asset(bundle)
        state["resource"] = resource
        save(work/"state.json", state)
        already_mounted = False
    if not already_mounted:
        client.request("POST", route, resource, timeout=40)
    result = {k: receipt[k] for k in ("provider", "voice", "duration_seconds", "timing_source", "role",
                                      "audio_basename", "output_path", "request_id", "log_id") if k in receipt}
    result.update(status="completed", bundle_mount_path="/mnt/session/uploads/"+resource["mount_path"],
                  relative_mount_path=resource["mount_path"], bundle_file_id=resource["file_id"],
                  bundle_sha256=sha(bundle), files=[{"basename": name, "sha256": sha(work/name)} for name in files],
                  reused=False, next_step="解开挂载包，将实际音频放入计划路径，并保留收据与字幕源时间。")
    save(work/"mounted.json", result)
    return result


def _execute(client, session, work, signature, payload, resource, filename, options, *, references=None):
    from studio_runtime import load, save
    work.mkdir(parents=True, mode=0o700, exist_ok=True)
    is_tts = resource is not None
    with (work/"lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state_path = work/"state.json"
        state = load(state_path)
        if state and state["signature"] != signature:
            raise ValueError("该音频输出路径已经绑定另一份请求，请使用计划中的另一个候选路径")
        cached = load(work/"mounted.json")
        if cached:
            return dict(cached, reused=True)
        if state and state.get("receipt"):
            return _mount(client, session, work, state)
        if state and (state.get("status") == "failed" or not (work/"provider.json").is_file()):
            return dict(state["result"], reused=True)

        request_id = state["request_id"] if state else new_request_id()
        path = work/filename
        if not state:
            headers = headers_for(request_id, resource)
            state = {"signature": signature, "request_id": request_id,
                     "result": {"status": "submission_unknown", "request_id": request_id,
                                "message": "豆包可能已受理。先按请求 ID 对账，本工具不会自动重提。"}}
            save(state_path, state)
            try:
                pending = work/(path.stem+".pending"+path.suffix)
                provider = (stream_speech(payload, resource, headers, pending) if is_tts
                            else generate_audio(payload, headers, pending))
                pending.replace(path)
                save(work/"provider.json", provider)
            except VoiceRejected as exc:
                state.update(status="failed", result={"status": "failed", "message": client.clean(str(exc)),
                                                      "request_id": request_id})
                save(state_path, state)
                return state["result"]
            except (OSError, RuntimeError, ValueError) as exc:
                state["result"]["message"] += " " + client.clean(str(exc))[:600]
                save(state_path, state)
                return state["result"]
        else:
            provider = load(work/"provider.json")

        duration = verify_audio(path)
        receipt = {
            "schema_version": 1, "status": "completed", "provider": TTS_PROVIDER if is_tts else AUDIO_PROVIDER,
            "model": (payload["req_params"].get("model") or resource) if is_tts else AUDIO_MODEL,
            "request_signature": signature, "request_id": request_id, "log_id": provider["log_id"],
            "duration_seconds": duration, "full_decode_pass": True, "audio_basename": filename, "audio_sha256": sha(path),
            "options": options,
        }
        names = [filename]
        stem = path.stem
        if is_tts:
            params = payload["req_params"]
            text = params["text"]
            subtitled = params["audio_params"]["enable_subtitle"]
            cues, words = timed_cues(provider["sentences"], duration) if subtitled else ([], [])
            if subtitled and (not cues or normalize_text("".join(cue["text"] for cue in cues)) != normalize_text(text)):
                raise ValueError("豆包的实际字幕段未完整覆盖指定讲稿")
            receipt.update(voice=params["speaker"], resource_id=resource, usage=provider.get("usage"),
                           timing_source="doubao_word_timestamps" if subtitled else "decoded_full_audio",
                           text_alignment_verified=bool(cues))
            text_file = work/(stem+".txt")
            text_file.write_text(text, encoding="utf-8")
            receipt.update(text_basename=text_file.name, text_sha256=sha(text_file))
            names.append(text_file.name)
        else:
            receipt.update(role=options["role"], output_path=options["output_path"], references=references or [],
                           provider_duration_seconds=provider.get("duration"),
                           original_duration_seconds=provider.get("original_duration"))
            subtitle = provider.get("subtitle") or {}
            cues, words = timed_cues(subtitle.get("sentences", []), duration, millis=True)
            if payload["audio_config"]["enable_subtitle"] and not cues:
                raise ValueError("豆包生成的对白没有返回实际字幕")
            receipt["timing_source"] = "doubao_generated_subtitles" if cues else "decoded_full_audio"

        if cues:
            subtitles = work/(stem+".srt")
            boundaries = work/(stem+".boundaries.json")
            write_srt(subtitles, cues)
            save(boundaries, {"timing_source": receipt["timing_source"], "cues": cues, "words": words,
                              "provider_data": provider.get("sentences") if is_tts else provider.get("subtitle")})
            receipt.update(boundary_count=len(cues), first_spoken_start_seconds=cues[0]["start_seconds"],
                           last_spoken_end_seconds=cues[-1]["end_seconds"], captions_basename=subtitles.name,
                           captions_sha256=sha(subtitles), boundaries_basename=boundaries.name,
                           boundaries_sha256=sha(boundaries))
            names += [subtitles.name, boundaries.name]
        receipt_path = work/(stem+(".speech.json" if is_tts else ".audio.json"))
        save(receipt_path, receipt)
        state.update(receipt=receipt, names=names+[receipt_path.name])
        save(state_path, state)
        return _mount(client, session, work, state)


def synthesize_session(client, session, data):
    from studio_runtime import PRIVATE
    from session_artifacts import read_json
    request = read_json(client, session, data["basename"], data["sha256"])
    prefix = _output_prefix(data)
    if not getattr(type(client), "publish_speech", None):
        snapshot = client.request("GET", f"/sessions/{session}", timeout=20)
        if snapshot["agent"].get("metadata", {}).get("audio_provider") != TTS_PROVIDER:
            return _legacy_speech(client, session, request, prefix)
    payload, resource = speech_request(request)
    signature = _fingerprint({"provider": TTS_PROVIDER, "resource": resource, "payload": payload, "prefix": prefix})
    options = {key: value for key, value in request.items() if key != "text"}
    return _execute(client, session, PRIVATE/"speech"/(session or "")/signature, signature,
                    payload, resource, prefix+".mp3", options)


def _audio_references(client, session, request, plan):
    from PIL import Image
    from session_artifacts import read_artifact
    raw = request.get("references", [])
    if not isinstance(raw, list) or len(raw) > 3:
        raise ValueError("最多可附加三条音频参考或一张图片")
    inputs, provenance = [], []
    assets = {a.get("id"): a for a in plan["assets"]}
    for ref in raw:
        check_fields(ref, "asset_id type")
        kind = ref.get("type")
        if kind not in ("audio", "image") or ref.get("asset_id") not in assets:
            raise ValueError("参考须为计划中登记的 audio 或 image 资产")
        asset = assets[ref["asset_id"]]
        content = read_artifact(client, session, asset.get("published_basename") or PurePosixPath(asset["path"]).name,
                                asset["sha256"], 10*1024*1024)
        if kind == "image":
            with Image.open(BytesIO(content)) as image:
                if image.format not in ("JPEG", "PNG", "WEBP"):
                    raise ValueError("参考图片请用 JPEG、PNG 或 WebP")
                image.verify()
        else:
            with tempfile.TemporaryDirectory(prefix="doubao-voice-ref-") as directory:
                path = Path(directory)/"input"
                path.write_bytes(content)
                seconds, formats = inspect_audio(path)
                if seconds > 30 or not {"wav", "mp3", "ogg"}.intersection(formats):
                    raise ValueError("音频参考请用最长 30 秒的 WAV、MP3 或 Ogg Opus")
        inputs.append({kind+"_data": base64.b64encode(content).decode()})
        provenance.append({"asset_id": ref["asset_id"], "type": kind, "sha256": asset["sha256"]})
    image_count = sum(r["type"] == "image" for r in provenance)
    if image_count and (len(provenance) != 1 or request.get("speaker")):
        raise ValueError("图片参考单独使用，不能与声音参考或音色 ID 一起发送")
    if request.get("speaker"):
        if len(inputs) >= 3:
            raise ValueError("最多三项音频参考，含音色 ID")
        inputs.append({"speaker": request["speaker"]})
    return inputs, provenance


def generate_session_audio(client, session, event, plan):
    from studio_runtime import PRIVATE, load
    from production_gate import action_response
    from session_artifacts import read_json
    data = event["input"]
    if not plan or plan.get("workflow_version", 2) != 2 or type(data.get("expected_revision")) is not int or data["expected_revision"] != plan["revision"]:
        raise ValueError("请提交当前计划版本，再生成独立音频轨")
    if plan.get("audio", {}).get("mode") == "silent":
        raise ValueError("静音任务不生成音频")
    request = read_json(client, session, data["basename"], data["sha256"])
    payload = audio_request(request)
    output = request["output_path"]
    work = PRIVATE/"audio-generation"/(session or "")/_fingerprint(output)
    assets = {a["id"]: a for a in plan["assets"]}
    source_ids = [ref["asset_id"] for ref in request.get("references", [])]
    signature = _fingerprint({"provider": AUDIO_PROVIDER, "request_sha256": data["sha256"],
                              "inputs": [assets[aid].get("sha256") for aid in source_ids]})
    existing = load(work/"state.json")
    if existing and existing["signature"] != signature:
        raise ValueError("该音频输出路径已用于另一份请求")
    # Check credential and inputs before charging the shared production budget.
    if not existing:
        headers_for("preflight")
        inputs, provenance = _audio_references(client, session, request, plan)
        if inputs:
            payload["references"] = inputs
    else:
        provenance = None
    gate, _ = action_response({"type": "agent.tool_use", "name": "GenAudio",
                               "id": "doubao-audio:"+signature, "input": {"output_path": output}}, plan)
    if gate["result"] != "allow":
        raise ValueError(gate["deny_message"])
    options = {key: value for key, value in request.items() if key != "prompt"}
    return _execute(client, session, work, signature, payload, None, PurePosixPath(output).name,
                    options, references=provenance)
