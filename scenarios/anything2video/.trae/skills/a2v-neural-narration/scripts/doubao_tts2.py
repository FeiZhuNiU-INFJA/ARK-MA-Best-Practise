#!/usr/bin/env python3
"""Doubao TTS 2.0 HTTP/WebSocket与协议专用preflight；凭证留在环境。"""
import argparse
import base64
import array
import asyncio
from copy import deepcopy
import gzip
import hashlib
import json
import logging
import math
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import uuid
import urllib.request
import urllib.error
import wave
from datetime import datetime, timezone
from fractions import Fraction

ENDPOINT = "wss://openspeech.bytedance.com/api/v3/tts/bidirection"
RESOURCE = "seed-tts-2.0"
DOC = "https://docs.volcengine.com/docs/doubao-voice/bidirectional-streaming-text-to-speech-websocket?lang=zh"
HTTP_ENDPOINT = "https://openspeech.bytedance.com/api/v3/tts/unidirectional"
HTTP_DOC = "https://docs.volcengine.com/docs/doubao-voice/unidirectional-streaming-text-to-speech-http?lang=zh"
EVENTS = {50: "ConnectionStarted", 51: "ConnectionFailed", 52: "ConnectionFinished",
          150: "SessionStarted", 151: "SessionCanceled", 152: "SessionFinished",
          153: "SessionFailed", 154: "UsageResponse", 350: "TTSSentenceStart",
          351: "TTSSentenceEnd", 352: "TTSResponse", 364: "TTSSubtitle"}


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def clean(value):
    text = json.dumps(value, ensure_ascii=False)
    secret = os.environ.get("DOUBAO_TTS_API_KEY", "")
    if secret:
        text = text.replace(secret, "[REDACTED]")
    return json.loads(text)


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(clean(value), ensure_ascii=False, indent=2) + "\n")


def load(path):
    return json.loads(Path(path).read_text())


def identifier(text):
    if not isinstance(text, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", text):
        raise ValueError("ID须为字母数字下划线或连字符")
    return text


def packet(event, session_id, payload):
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
    result = bytes([0x11, 0x14, 0x10, 0]) + struct.pack(">i", event)
    if event not in (1, 2):
        sid = session_id.encode()
        result += struct.pack(">I", len(sid)) + sid
    return result + struct.pack(">I", len(data)) + data


def parse_packet(data):
    if not isinstance(data, bytes) or len(data) < 4:
        raise ValueError("服务消息不是完整二进制协议")
    header_len = (data[0] & 15) * 4
    if data[0] >> 4 != 1 or header_len < 4 or header_len > len(data):
        raise ValueError("不支持的协议版本或头长度")
    kind, flags, serial, compression = data[1] >> 4, data[1] & 15, data[2] >> 4, data[2] & 15
    if kind not in (9, 11, 12, 15) or flags not in (0, 1, 2, 3, 4):
        raise ValueError("未知服务消息类型或flags")
    offset = header_len

    def take(size):
        nonlocal offset
        if size < 0 or offset + size > len(data):
            raise ValueError("服务协议被截短")
        value = data[offset:offset + size]
        offset += size
        return value

    def u32():
        return struct.unpack(">I", take(4))[0]

    result = {"type": kind, "flags": flags, "serialization": serial, "compression": compression}
    if kind == 15:
        result["error_code"] = u32()
    elif flags in (1, 3):
        result["sequence"] = struct.unpack(">i", take(4))[0]
    if flags == 4:
        result["event"] = struct.unpack(">i", take(4))[0]
        key = "connect_id" if result["event"] in (50, 51, 52) else "session_id"
        result[key] = take(u32()).decode("utf-8")
    payload = take(u32())
    if offset != len(data):
        raise ValueError("服务协议含未消费字节")
    if compression == 1:
        payload = gzip.decompress(payload)
    elif compression != 0:
        raise ValueError("未知压缩方式")
    result["payload"] = payload
    return result


def normalize_ranges(request):
    """按已锁原文和句序派生跨度；有显式跨度时仍保留给严格校验。"""
    request = deepcopy(request)
    job = request["job"]
    lines = {line["line_id"]: line for line in job["lines"]}
    for unit in job["units"]:
        cursor = 0
        text = unit["submitted_text"]
        for lid in unit["line_ids"]:
            line = lines[lid]
            if "submitted_text_range" in line:
                cursor = line["submitted_text_range"]["end"]
                continue
            if line.get("authorized_expansion_ref"):
                raise ValueError("授权读法展开须明确提交原文跨度")
            display = line["display_text"]
            if not isinstance(display, str) or not display:
                raise ValueError("缺逐字原文，无法派生跨度")
            start = text.find(display, cursor)
            if start < 0 or text.find(display, start + 1) >= 0:
                raise ValueError("逐字原文缺失或有歧义，须明确提交跨度")
            line["submitted_text_range"] = {"start": start, "end": start + len(display)}
            cursor = start + len(display)
    return request


def validate_request(request):
    if request.get("contract_version") != "a2v.doubao-tts2-request/1":
        raise ValueError("需要a2v.doubao-tts2-request/1请求")
    identifier(request["task_id"])
    job = request["job"]
    identifier(job["job_id"])
    if job["implementation"] not in ("doubao_tts2_ws", "doubao_tts2_http"):
        raise ValueError("当前脚本只执行豆包TTS2官方WebSocket或HTTP")
    identifier(request["result_version"])
    if not re.fullmatch(r"v[0-9]{3,}", request["result_version"]):
        raise ValueError("结果版本需要vNNN")
    voice = job["voice"]
    if not voice.get("voice_id") or not voice.get("source_ref"):
        raise ValueError("缺已授权内置声线及官方来源")
    provider = request["provider"]
    if provider.get("resource_id") != RESOURCE or provider.get("format") not in ("mp3", "pcm"):
        raise ValueError("本项目流式请求使用seed-tts-2.0及pcm或mp3；新请求优先pcm，不提交流式wav")
    if provider.get("sample_rate") not in (8000, 16000, 22050, 24000, 32000, 44100, 48000):
        raise ValueError("采样率不在当前文档列举值内")
    speed = provider.get("speech_rate", 0)
    if not isinstance(speed, int) or not -50 <= speed <= 100:
        raise ValueError("speech_rate须为[-50,100]整数")
    units, lines = job["units"], job["lines"]
    if not units or len({u["unit_id"] for u in units}) != len(units):
        raise ValueError("缺unit或重复unit_id")
    line_map = {l["line_id"]: l for l in lines}
    if len(line_map) != len(lines) or not lines:
        raise ValueError("缺line或重复line_id")
    assigned = []
    for unit in units:
        identifier(unit["unit_id"])
        identifier(unit["output_asset_id"])
        controls = {**provider.get("delivery_controls", {}), **unit.get("delivery_controls", {})}
        limits = {"speech_rate": (-50, 100), "loudness_rate": (-50, 100),
                  "pitch": (-12, 12), "silence_duration": (0, 30000)}
        if set(controls) - set(limits):
            raise ValueError("delivery_controls仅接受官方TTS2读速、音量、后处理音高与HTTP尾静音")
        for key, value in controls.items():
            lo, hi = limits[key]
            if type(value) is not int or not lo <= value <= hi:
                raise ValueError(f"{key}须为[{lo},{hi}]整数")
        if "silence_duration" in controls and job["implementation"] != "doubao_tts2_http":
            raise ValueError("silence_duration只用于本项目HTTP合同")
        context = unit.get("context_texts")
        if context is not None and (not isinstance(context, list) or not context
                                   or any(not isinstance(t, str) or not t.strip() for t in context)):
            raise ValueError("context_texts须为非空语音方向字符串数组，不是发声正文")
        text = unit["submitted_text"]
        if not isinstance(text, str) or not text.strip() or not unit["line_ids"]:
            raise ValueError("unit缺逐字文本或line绑定")
        for lid in unit["line_ids"]:
            line = line_map[lid]
            identifier(lid)
            if line["kind"] != "narration" or line["unit_id"] != unit["unit_id"]:
                raise ValueError("不能用TTS替人物对白或错绑unit")
            span = line["submitted_text_range"]
            if not 0 <= span["start"] < span["end"] <= len(text):
                raise ValueError("原文Unicode跨度越界")
            submitted = text[span["start"]:span["end"]]
            if submitted != line["display_text"] and not line.get("authorized_expansion_ref"):
                raise ValueError("提交文字与逐字原文不同且缺读法展开授权")
            assigned.append(lid)
        for key in ("target_frames", "speech_window_frames"):
            frames = unit.get(key)
            if frames and (not job.get("fps") or not 0 <= frames["start"] < frames["end"]):
                raise ValueError("目标时窗缺fps或非法")
        if job.get("fps") and Fraction(job["fps"]) <= 0:
            raise ValueError("fps必须为正数")
    if len(assigned) != len(set(assigned)) or set(assigned) != set(line_map):
        raise ValueError("旁白句漏绑或重复绑定")


def directories(request):
    out = Path(request["output_dir"]).resolve()
    job = request["job"]["job_id"]
    return {"out": out, "audio": out / "source/audio" / job,
            "requests": out / "source/requests" / job,
            "evidence": out / "source/evidence" / job,
            "results": out / "source/results/narration" / job,
            "listen": out / "narration" / job}


def delivery_params(job, provider, unit, section_id):
    """一次正常化官方方向字段，prepare与preflight使用同一合同。"""
    context = unit.get("context_texts", [
        job["voice"].get("base_delivery", "") + "。" + unit["delivery"]])
    additions = {"context_texts": context, "section_id": section_id}
    if unit.get("pronunciation_dict"):
        additions["pronunciation_dict"] = unit["pronunciation_dict"]
    controls = {**provider.get("delivery_controls", {}), **unit.get("delivery_controls", {})}
    audio = {"format": provider["format"], "sample_rate": provider["sample_rate"],
             "speech_rate": controls.get("speech_rate", provider.get("speech_rate", 0)),
             "enable_subtitle": True}
    if "loudness_rate" in controls:
        audio["loudness_rate"] = controls["loudness_rate"]
    if "pitch" in controls:
        additions["post_process"] = {"pitch": controls["pitch"]}
    if "silence_duration" in controls:
        additions["silence_duration"] = controls["silence_duration"]
    if provider["format"] == "mp3":
        audio["bit_rate"] = provider.get("bit_rate", 160000)
    return audio, additions


def prepare(request_path):
    request = normalize_ranges(load(request_path))
    validate_request(request)
    paths = directories(request)
    version = request["result_version"]
    prepared_path = paths["requests"] / f"prepared.{version}.json"
    if prepared_path.exists():
        raise ValueError("已有同版准备稿；保旧版并改result_version")
    normalized = paths["requests"] / f"normalized-request.{version}.json"
    save(normalized, request)
    provider = request["provider"]
    session_requests = []
    section_id = uuid.uuid4().hex
    for unit in request["job"]["units"]:
        session_id = str(uuid.uuid4())
        audio, additions = delivery_params(request["job"], provider, unit, section_id)
        params = {"speaker": request["job"]["voice"]["voice_id"],
                  "audio_params": audio,
                  "additions": json.dumps(additions, ensure_ascii=False)}
        # StartSession config has no text; TaskRequest sends the locked text.
        body = {"event": 100, "req_params": params}
        task = deepcopy(body)
        task["event"] = 200
        task["req_params"]["text"] = unit["submitted_text"]
        actual = {"endpoint": ENDPOINT, "headers": {"X-Api-Key": "${DOUBAO_TTS_API_KEY}",
                   "X-Api-Resource-Id": RESOURCE, "X-Api-Connect-Id": str(uuid.uuid4())},
                  "session_id": session_id, "events": [{"event": 1, "payload": {}},
                   {"event": 100, "payload": body}, {"event": 200, "payload": task},
                   {"event": 102, "payload": {}}, {"event": 2, "payload": {}}]}
        if request["job"]["implementation"] == "doubao_tts2_http":
            http_params = deepcopy(params)
            http_params["text"] = unit["submitted_text"]
            actual = {"endpoint": HTTP_ENDPOINT, "method": "POST",
                      "headers": {"X-Api-Key": "${DOUBAO_TTS_API_KEY}", "X-Api-Resource-Id": RESOURCE,
                                  "X-Api-Request-Id": session_id, "Content-Type": "application/json"},
                      "body": {"req_params": http_params}}
        path = paths["requests"] / f"{unit['unit_id']}.actual.{version}.json"
        save(path, actual)
        session_requests.append({"unit_id": unit["unit_id"], "path": str(path), "sha256": digest(path)})
    schema_path = paths["requests"] / f"provider-schema.{version}.json"
    use_http = request["job"]["implementation"] == "doubao_tts2_http"
    save(schema_path, {"provider": "doubao-tts2", "implementation": request["job"]["implementation"],
                      "source_url": HTTP_DOC if use_http else DOC, "resource_id": RESOURCE, "prepared_at": now(),
                      "wire_protocol": "HTTP chunked JSON lines" if use_http else "version1/event4/JSON/no-compression",
                      "completion": "audio frames code=0 + terminal code=20000000/OK/data=null + clean HTTP EOF + decoded audio" if use_http else "SessionFinished=152",
                      "sdk": "Python urllib" if use_http else "websockets==15.0.1",
                      "authentication": "X-Api-Key from environment; MA Vault injects at egress"})
    prepared = {"normalized_path": str(normalized), "normalized_sha256": digest(normalized),
                "provider_schema_path": str(schema_path), "provider_schema_sha256": digest(schema_path),
                "actual_requests": session_requests}
    save(prepared_path, prepared)
    print(json.dumps({"status": "prepared", "prepared_path": str(prepared_path),
                      "review_required": "逐字文本、声源、voice、字段及当前请求哈希检查"}, ensure_ascii=False))


def command(args, log_path):
    with Path(log_path).open("wb") as log:
        process = subprocess.run(args, stdout=log, stderr=subprocess.STDOUT, check=False)
    if process.returncode:
        raise RuntimeError("音频命令失败，完整日志：" + str(log_path))

def preflight(prepared_path, review_path):
    """按本脚本真实协议逐字段核准备稿；不提交、不重新生成actual。"""
    prepared_path, review_path = Path(prepared_path), Path(review_path)
    if review_path.exists():
        raise ValueError("已有同版检查；保旧版并指定新review路径")
    prepared = load(prepared_path)
    request = load(prepared["normalized_path"])
    validate_request(request)
    job, provider = request["job"], request["provider"]
    use_http = job["implementation"] == "doubao_tts2_http"
    schema = load(prepared["provider_schema_path"])
    checks = []

    def check(name, ok, path, description):
        checks.append({"check_id": name, "layer": "structure", "required": True,
                       "applicability": "applicable", "performed": True,
                       "method": "tool_execution", "status": "pass" if ok else "fail",
                       "references": [str(path)], "evidence": description,
                       "finding_ids": [] if ok else ["F_" + name]})

    check("normalized_hash", digest(prepared["normalized_path"]) == prepared["normalized_sha256"],
          prepared["normalized_path"], "当前normalized字节与prepared绑定一致")
    check("schema_hash", digest(prepared["provider_schema_path"]) == prepared["provider_schema_sha256"],
          prepared["provider_schema_path"], "当前协议定义快照字节与prepared绑定一致")
    check("protocol", schema["implementation"] == job["implementation"] and
          schema["resource_id"] == RESOURCE and schema["source_url"] == (HTTP_DOC if use_http else DOC),
          prepared["provider_schema_path"], "HTTP与WebSocket分别按实际协议字段检查")
    check("unit_count", len(job["units"]) == len(prepared["actual_requests"]),
          prepared_path, "每个当前unit恰有一份actual")
    for unit, item in zip(job["units"], prepared["actual_requests"]):
        uid, actual_path = unit["unit_id"], Path(item["path"])
        actual = load(actual_path)
        check(uid + "_binding", item["unit_id"] == uid and digest(actual_path) == item["sha256"],
              actual_path, "unit顺序和actual实际字节均与prepared一致")
        headers = actual.get("headers", {})
        check(uid + "_headers", headers.get("X-Api-Key") == "${DOUBAO_TTS_API_KEY}" and
              headers.get("X-Api-Resource-Id") == RESOURCE,
              actual_path, "凭证只存环境占位符，资源为seed-tts-2.0")
        if use_http:
            check(uid + "_http", set(actual) == {"endpoint", "method", "headers", "body"} and
                  actual.get("endpoint") == HTTP_ENDPOINT and actual.get("method") == "POST" and
                  set(actual.get("body", {})) == {"req_params"} and
                  set(headers) == {"X-Api-Key", "X-Api-Resource-Id", "X-Api-Request-Id", "Content-Type"} and
                  bool(headers.get("X-Api-Request-Id")) and headers.get("Content-Type") == "application/json",
                  actual_path, "单个HTTP POST，无StartSession或TaskRequest事件")
            params = actual["body"]["req_params"]
        else:
            events = actual["events"]
            check(uid + "_ws", actual["endpoint"] == ENDPOINT and
                  [e["event"] for e in events] == [1, 100, 200, 102, 2] and
                  set(actual) == {"endpoint", "headers", "session_id", "events"} and
                  bool(actual["session_id"]),
                  actual_path, "WebSocket连接/会话/任务/完成事件分别表达")
            config = events[1]["payload"]["req_params"]
            params = events[2]["payload"]["req_params"]
            check(uid + "_session_no_text", "text" not in config and
                  config == {k: v for k, v in params.items() if k != "text"},
                  actual_path, "精确检查StartSession.req_params的键；不搜索序列化字符串子串")
        check(uid + "_params", set(params) == {"speaker", "audio_params", "additions", "text"} and
              params["speaker"] == job["voice"]["voice_id"] and params["text"] == unit["submitted_text"],
              actual_path, "逐字正文只在当前发声req_params.text，voice与当前job一致")
        additions = json.loads(params["additions"])
        expected_audio, expected_additions = delivery_params(
            job, provider, unit, additions.get("section_id"))
        check(uid + "_audio", params["audio_params"] == expected_audio,
              actual_path, "音频配置与当前provider一致")
        check(uid + "_tone", additions == expected_additions and bool(additions.get("section_id")),
              actual_path, "additions是JSON字符串；context_texts为合法语气字段，与正文分离")
    passed = all(c["status"] == "pass" for c in checks)
    findings = [{"finding_id": c["finding_ids"][0], "rule_id": c["check_id"], "severity": "blocker",
                 "object_id": job["job_id"], "locations": c["references"],
                 "expected": c["evidence"], "observed": "当前字段检查不满足",
                 "impact": "当前请求未就绪", "required_fix": {"artifact_role": "actual-request",
                 "fields": [c["check_id"]], "action": "直接修当前源合同，在新版本准备并重核"}}
                for c in checks if c["status"] != "pass"]
    report = {"contract_version": "a2v.review/1", "task_id": request["task_id"],
              "job_id": job["job_id"], "review_version": request["result_version"], "phase": "preflight",
              "status": "pass" if passed else "fail", "example_only": False,
              "reviewer": {"kind": "script", "model": None, "identity_note": "MA A2V_PYTHON · doubao_tts2.py"},
              "reviewed_at": now(), "issued_at": now(), "prepared_path": str(prepared_path),
              "prepared_sha256": digest(prepared_path),
              "scope": "当前旁白normalized/actual的字段、正文、声源与协议结构",
              "requirements": [], "coverage": [],
              "bindings": [{"role": "prepared", "path": str(prepared_path), "sha256": digest(prepared_path)},
                           {"role": "normalized", "path": prepared["normalized_path"],
                            "sha256": prepared["normalized_sha256"]},
                           {"role": "schema", "path": prepared["provider_schema_path"],
                            "sha256": prepared["provider_schema_sha256"]}] +
                          [{"role": "actual_request", "unit_id": item["unit_id"],
                            "path": item["path"], "sha256": item["sha256"]}
                           for item in prepared["actual_requests"]],
              "checks": checks, "findings": findings,
              "summary": {"structure_pass": passed, "semantic_pass": None,
                          "preflight_pass": passed, "completion_pass": None},
              "missing": [], "limitations": ["不证明已产声、说对或自然度；不审全稿逐句映射"],
              "recheck_targets": [] if passed else [str(prepared_path)]}
    save(review_path, report)
    print(json.dumps({"status": report["status"], "review_path": str(review_path),
                      "prepared_sha256": report["prepared_sha256"], "findings": findings}, ensure_ascii=False))
    if not passed:
        raise SystemExit(1)


def measure(original, working, evidence, provider):
    probe = ["ffprobe", "-v", "error"]
    if provider["format"] == "pcm":
        probe += ["-f", "s16le", "-ar", str(provider["sample_rate"]), "-ac", "1"]
    command(probe + ["-show_streams", "-show_format", "-of", "json", str(original)],
            evidence.with_suffix(".ffprobe.json"))
    cmd = ["ffmpeg", "-hide_banner", "-nostdin", "-v", "error", "-xerror", "-err_detect", "explode"]
    if provider["format"] == "pcm":
        cmd += ["-f", "s16le", "-ar", str(provider["sample_rate"]), "-ac", "1"]
    cmd += ["-i", str(original), "-map", "0:a:0", "-ac", "1", "-ar", str(provider["sample_rate"]),
            "-c:a", "pcm_s16le", "-y", str(working)]
    command(cmd, evidence.with_suffix(".decode.log"))
    with wave.open(str(working), "rb") as wav:
        rate, channels, count = wav.getframerate(), wav.getnchannels(), wav.getnframes()
        if wav.getsampwidth() != 2:
            raise ValueError("工作WAV必须为16bit PCM")
        samples = array.array("h", wav.readframes(count))
    if sys.byteorder != "little":
        samples.byteswap()
    if not samples or max(abs(x) for x in samples) == 0:
        raise ValueError("声音为空或完全静音")
    peak = max(abs(x) for x in samples) / 32768
    rms = math.sqrt(sum((x / 32768) ** 2 for x in samples) / len(samples))
    metrics = {"codec": "pcm_s16le", "sample_rate": rate, "channels": channels,
               "decoded_samples": count, "duration_s": count / rate,
               "peak": peak, "rms_dbfs": 20 * math.log10(rms), "decode_status": "pass",
               "probe_ref": str(evidence.with_suffix(".ffprobe.json"))}
    save(evidence.with_suffix(".measure.json"), metrics)
    return metrics


async def generate(actual, audio_path, event_path, packet_path):
    from websockets.asyncio.client import connect
    # Never enable WebSocket HTTP/header DEBUG logging.
    logging.getLogger("websockets").setLevel(logging.WARNING)
    secret = os.environ.get("DOUBAO_TTS_API_KEY")
    if not secret:
        raise ValueError("MA Vault未注入DOUBAO_TTS_API_KEY")
    headers = dict(actual["headers"])
    headers["X-Api-Key"] = secret
    session_id = actual["session_id"]
    receipt = {"started_at": now(), "session_id": session_id,
               "connect_id": headers["X-Api-Connect-Id"], "session_finished": False,
               "audio_bytes": 0, "events": []}
    with audio_path.open("xb") as audio, event_path.open("x") as log, packet_path.open("xb") as raw:
        async with connect(ENDPOINT, additional_headers=headers, open_timeout=30, close_timeout=10,
                           ping_interval=20, max_size=16 * 1024 * 1024) as ws:
            receipt["response_headers"] = {
                key: ws.response.headers.get(key) for key in ("X-Tt-Logid", "X-Logid")
                if ws.response and ws.response.headers.get(key)}

            async def receive():
                data = await asyncio.wait_for(ws.recv(), timeout=90)
                message = parse_packet(data)
                raw.write(struct.pack(">I", len(data)) + data)
                raw.flush()
                event = message.get("event")
                incoming_sid = message.get("session_id")
                if incoming_sid and incoming_sid != session_id:
                    raise ValueError("服务返回了不匹配的session_id")
                payload = message.pop("payload")
                if message["type"] == 11:
                    audio.write(payload)
                    audio.flush()
                    message["audio_offset_bytes"] = receipt["audio_bytes"]
                    receipt["audio_bytes"] += len(payload)
                    message["audio_bytes"] = len(payload)
                    message["payload_sha256"] = hashlib.sha256(payload).hexdigest()
                else:
                    try:
                        message["payload"] = json.loads(payload) if payload else {}
                    except (ValueError, UnicodeDecodeError):
                        message["payload_utf8"] = payload.decode("utf-8", errors="replace")
                message["received_at"] = now()
                message["event_name"] = EVENTS.get(event)
                log.write(json.dumps(clean(message), ensure_ascii=False) + "\n")
                log.flush()
                receipt["events"].append(event)
                if message["type"] == 15 or event in (51, 151, 153):
                    raise RuntimeError("服务拒绝或取消：" + json.dumps(clean(message), ensure_ascii=False))
                return event

            async def expect(event):
                got = await receive()
                if got != event:
                    raise ValueError(f"期望事件{event}，实际{got}")

            events = actual["events"]
            await ws.send(packet(1, "", events[0]["payload"]))
            await expect(50)
            await ws.send(packet(100, session_id, events[1]["payload"]))
            await expect(150)
            await ws.send(packet(200, session_id, events[2]["payload"]))
            await ws.send(packet(102, session_id, events[3]["payload"]))
            while True:
                event = await receive()
                if event == 152:
                    receipt["session_finished"] = True
                    break
                if event == 52:
                    raise ValueError("连接先于SessionFinished结束")
            await ws.send(packet(2, "", events[4]["payload"]))
            while await receive() != 52:
                pass
    if not receipt["session_finished"] or receipt["audio_bytes"] == 0:
        raise ValueError("没有SessionFinished与非空声音")
    receipt["finished_at"] = now()
    return receipt


def generate_http(actual, audio_path, event_path, raw_path):
    secret = os.environ.get("DOUBAO_TTS_API_KEY")
    if not secret:
        raise ValueError("MA Vault未注入DOUBAO_TTS_API_KEY")
    if actual["endpoint"] != HTTP_ENDPOINT or actual["method"] != "POST":
        raise ValueError("HTTP endpoint/method不一致")
    headers = dict(actual["headers"])
    headers["X-Api-Key"] = secret
    body = json.dumps(actual["body"], ensure_ascii=False, separators=(",", ":")).encode()
    req = urllib.request.Request(HTTP_ENDPOINT, data=body, headers=headers, method="POST")
    receipt = {"started_at": now(), "request_id": headers["X-Api-Request-Id"],
               "transport": "http", "audio_bytes": 0, "response_count": 0,
               "terminal_success": False, "clean_eof": False}
    with audio_path.open("xb") as audio, event_path.open("x") as log, raw_path.open("xb") as raw:
        try:
            response = urllib.request.urlopen(req, timeout=120)
        except urllib.error.HTTPError as error:
            details = {"http_status": error.code, "body": error.read().decode("utf-8", errors="replace"),
                       "response_headers": {k: error.headers.get(k) for k in ("X-Tt-Logid", "Server", "Content-Type")}}
            raise RuntimeError("HTTP服务拒绝：" + json.dumps(clean(details), ensure_ascii=False)) from None
        with response:
            receipt["http_status"] = response.status
            receipt["response_headers"] = {k: response.headers.get(k) for k in ("X-Tt-Logid", "Server", "Content-Type")}
            for line in response:
                if not line.strip():
                    continue
                # Raw provider JSON includes base64 audio; credentials aren't present.
                message = json.loads(line)
                raw.write(json.dumps(clean(message), ensure_ascii=False).encode() + b"\n")
                raw.flush()
                if not isinstance(message, dict):
                    raise ValueError("HTTP响应不是JSON对象")
                if receipt["terminal_success"]:
                    raise ValueError("HTTP成功终止后仍有响应包")
                code = message.get("code")
                if code == 20000000 and message.get("message") == "OK" and message.get("data") is None:
                    receipt["terminal_success"] = True
                elif code != 0:
                    raise RuntimeError("HTTP服务非成功状态：" + json.dumps(clean(message), ensure_ascii=False))
                encoded = message.get("data")
                if encoded:
                    if not isinstance(encoded, str):
                        raise ValueError("HTTP audio data不是base64字符串")
                    chunk = base64.b64decode(encoded, validate=True)
                    audio.write(chunk)
                    audio.flush()
                    message["audio_offset_bytes"] = receipt["audio_bytes"]
                    message["audio_bytes"] = len(chunk)
                    message["payload_sha256"] = hashlib.sha256(chunk).hexdigest()
                    receipt["audio_bytes"] += len(chunk)
                    message.pop("data")
                receipt["response_count"] += 1
                message["received_at"] = now()
                log.write(json.dumps(clean(message), ensure_ascii=False) + "\n")
                log.flush()
            receipt["clean_eof"] = True
    if not receipt["clean_eof"] or not receipt["terminal_success"] or not receipt["response_count"] or not receipt["audio_bytes"]:
        raise ValueError("HTTP响应缺成功终止、完整结束或真实声音")
    receipt["finished_at"] = now()
    return receipt


def synthesize(prepared_path, review_path):
    prepared = load(prepared_path)
    review = load(review_path)
    if review.get("status") != "pass" or review.get("prepared_sha256") != digest(prepared_path):
        raise ValueError("缺当前准备稿哈希绑定的实际文本preflight pass")
    normalized_path = prepared["normalized_path"]
    if digest(normalized_path) != prepared["normalized_sha256"]:
        raise ValueError("normalized已改变，须新版本准备与检查")
    if digest(prepared["provider_schema_path"]) != prepared["provider_schema_sha256"]:
        raise ValueError("提供者定义快照已改变")
    request = load(normalized_path)
    validate_request(request)
    if len(request["job"]["units"]) != len(prepared["actual_requests"]):
        raise ValueError("prepared中unit数量与当前稿不同")
    for unit, item in zip(request["job"]["units"], prepared["actual_requests"], strict=True):
        if unit["unit_id"] != item["unit_id"] or digest(item["path"]) != item["sha256"]:
            raise ValueError("提交前发现actual已改变或unit错配，须重审")
    paths, version = directories(request), request["result_version"]
    result_path = paths["results"] / f"narration-result.{version}.json"
    if result_path.exists():
        raise ValueError("本版已执行；不得因等待或未知状态重复付费")
    for path in paths.values():
        path.mkdir(parents=True, exist_ok=True)
    result = {"contract_version": "a2v.narration/1", "task_id": request["task_id"],
              "result_version": version, "status": "running", "example_only": False,
              "job_id": request["job"]["job_id"], "normalized_job": request["job"],
              "provider": {"implementation": request["job"]["implementation"], "resource_id": RESOURCE,
                           "voice": request["job"]["voice"],
                           "source_url": HTTP_DOC if request["job"]["implementation"] == "doubao_tts2_http" else DOC},
              "input_assets": [], "requests": prepared["actual_requests"],
              "attempts": [], "units": [], "checks": [], "unresolved": [], "errors": [],
              "requirements_state": "pending"}
    save(result_path, result)
    try:
        for unit, item in zip(request["job"]["units"], prepared["actual_requests"], strict=True):
            if unit["unit_id"] != item["unit_id"] or digest(item["path"]) != item["sha256"]:
                raise ValueError("actual请求已改变或unit错配")
            actual = load(item["path"])
            uid = unit["unit_id"]
            original = paths["audio"] / f"{uid}.original.{version}.{request['provider']['format']}"
            working = paths["audio"] / f"{uid}.working.{version}.wav"
            events = paths["evidence"] / f"{uid}.events.{version}.jsonl"
            receipt_path = paths["requests"] / f"{uid}.receipt.{version}.json"
            attempt = {"unit_id": uid, "status": "submitted", "actual_sha256": item["sha256"],
                       "started_at": now(), "receipt_path": str(receipt_path)}
            result["attempts"].append(attempt)
            save(result_path, result)
            try:
                if request["job"]["implementation"] == "doubao_tts2_http":
                    receipt = generate_http(actual, original, events,
                        paths["evidence"] / f"{uid}.http-response.{version}.jsonl")
                else:
                    receipt = asyncio.run(generate(actual, original, events,
                        paths["evidence"] / f"{uid}.packets.{version}.bin"))
                save(receipt_path, receipt)
                metrics = measure(original, working, paths["evidence"] / f"{uid}.{version}.audio", request["provider"])
            except Exception as error:
                attempt.update(status="failed", error=clean(str(error)))
                save(receipt_path, {"status": "failed", "error": str(error), "ended_at": now(),
                                   "actual_sha256": item["sha256"],
                                   "request_id": actual.get("session_id") or actual["headers"].get("X-Api-Request-Id"),
                                   "events_path": str(events), "partial_audio_path": str(original)})
                raise
            listen_audio = paths["listen"] / f"{uid}.{version}.wav"
            listen_audio.write_bytes(working.read_bytes())
            # 当前MA ViewMedia消费视频容器，不支持直接WAV。正常生成独立试听MP4；
            # 黑画面仅承载本次真实声音，工作WAV仍是字幕/合成的唯一原样本来源。
            listen = paths["listen"] / f"{uid}.listening.{version}.mp4"
            command(["ffmpeg", "-hide_banner", "-nostdin", "-v", "error",
                     "-f", "lavfi", "-i", "color=c=black:s=320x180:r=2",
                     "-i", str(working), "-map", "0:v:0", "-map", "1:a:0",
                     "-c:v", "libx264", "-preset", "fast", "-crf", "28",
                     "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                     str(listen)], paths["evidence"] / f"{uid}.{version}.listening.log")
            placement = None
            if unit.get("target_frames"):
                fps = Fraction(request["job"]["fps"])
                start = unit["target_frames"]["start"]
                if unit.get("placement") == "end":
                    start = unit["target_frames"]["end"] - math.ceil(metrics["duration_s"] * fps)
                end_s = float(Fraction(start, 1) / fps) + metrics["duration_s"]
                placement = {"fps": request["job"]["fps"], "start_frame": start,
                             "actual_end_s": end_s, "end_frame": math.ceil(end_s * fps)}
                window = unit.get("speech_window_frames") or unit["target_frames"]
                if start < window["start"] or end_s > float(Fraction(window["end"], 1) / fps):
                    result["unresolved"].append({"unit_id": uid, "description": "实测声音超出预算；须改读速/制作单位或回传时间线，不能截尾"})
            result["units"].append({"unit_id": uid, "line_ids": unit["line_ids"],
                "asset": {"asset_id": unit["output_asset_id"], "path": str(working),
                          "planned_path": None, "sha256": digest(working), "bytes": working.stat().st_size,
                          "measurements": metrics, "original_path": str(original),
                          "original_sha256": digest(original), "listening_path": str(listen),
                          "listening_sha256": digest(listen),
                          "listening_audio_path": str(listen_audio),
                          "listening_scope": "黑帧MP4承载当前真实声音；容器打开不证明模型收到音频，AAC试听不替代工作WAV样本"},
                "source_samples": {"start": 0, "end": metrics["decoded_samples"], "sample_rate": metrics["sample_rate"]},
                "target_placement": placement,
                "content_check": {"status": "pending", "expected_lines": unit["line_ids"],
                                  "observed_text": None, "differences": [], "evidence_ref": None},
                "alignment": {"status": "pending", "method": "provider_events_retained",
                              "evidence_ref": str(events), "segments": []}})
            attempt.update(status="audio_measured", finished_at=now())
            save(result_path, result)
        result["status"] = "partial"
        result["delivery_check"] = {"status": "pending", "method": None, "evidence_ref": None,
                                    "findings": "非静音与完整解码通过；内容、读法、自然表达及服务时戳映射待独立核对"}
        result["checks"] = [{"check_id": "decoded_audio", "status": "pass"},
                            {"check_id": "actual_request", "status": "pass", "evidence_ref": str(review_path)},
                            {"check_id": "content_and_alignment", "status": "pending"}]
    except Exception as error:
        result["status"] = "failed"
        result["errors"].append({"at": now(), "message": clean(str(error))})
    save(result_path, result)
    notes = paths["listen"] / f"narration-notes.{version}.md"
    notes.write_text("# 豆包语音2.0旁白\n\n实际合成与测量：" + result["status"] +
                    "。内容、读法、自然度与时戳映射需按真实证据补核；未据输入文字宣称说对。\n")
    save(paths["results"] / "current-narration.json",
         {"contract_version": "a2v.current-narration/1", "task_id": request["task_id"],
          "result_version": version, "result_path": str(result_path), "result_sha256": digest(result_path),
          "notes_path": str(notes), "status": result["status"]})
    print(json.dumps(clean({"status": result["status"], "result_path": str(result_path),
                            "audio_units": len(result["units"]), "errors": result["errors"]}), ensure_ascii=False))
    if result["status"] == "failed":
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=("prepare", "preflight", "synthesize"), required=True)
    parser.add_argument("--request")
    parser.add_argument("--prepared")
    parser.add_argument("--review")
    args = parser.parse_args()
    if args.phase == "prepare":
        if not args.request:
            parser.error("prepare requires --request")
        prepare(args.request)
    elif args.phase == "preflight":
        if not args.prepared or not args.review:
            parser.error("preflight requires --prepared and --review")
        preflight(args.prepared, args.review)
    else:
        if not args.prepared or not args.review:
            parser.error("synthesize requires --prepared and --review")
        synthesize(args.prepared, args.review)
