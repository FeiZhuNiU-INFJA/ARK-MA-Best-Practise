"""豆包语音 HTTP 接入、真实时间戳和音频实测。"""
import base64
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import time
import unicodedata
import urllib.error
import urllib.request
import uuid

from media_tools import ffmpeg_binary

API = "https://openspeech.bytedance.com/api/v3/tts/"
TTS_PROVIDER = "doubao_tts"
AUDIO_PROVIDER = "doubao_audio"
AUDIO_MODEL = "seed-audio-1.0"
DEFAULT_SPEAKER = "zh_female_vv_uranus_bigtts"
END_CODE = 20000000
MAX_RESPONSE = 100 * 1024 * 1024


class VoiceRejected(RuntimeError):
    """服务明确拒绝请求，或明确返回失败。"""


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def integer(value, low, high, label):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{label} 必须是 {low} 到 {high} 之间的整数")
    return value


def check_fields(data, allowed):
    if not isinstance(data, dict):
        raise ValueError("音频请求必须是 JSON 对象")
    fields = data.keys() - set(allowed.split())
    if fields:
        raise ValueError("不支持的音频请求字段：" + "、".join(sorted(fields)))


def speech_request(data):
    check_fields(data, "text speaker resource_id language speech_rate loudness_rate context_texts enable_subtitle")
    text = data.get("text")
    if not isinstance(text, str) or not text.strip() or len(text) > 16000:
        raise ValueError("讲稿必须为非空纯文本，单段至多 16000 字符")
    resource = data.get("resource_id", "seed-tts-2.0")
    speaker = data.get("speaker", DEFAULT_SPEAKER if resource == "seed-tts-2.0" else None)
    if resource not in ("seed-tts-2.0", "seed-icl-2.0") or not isinstance(speaker, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", speaker):
        raise ValueError("请使用已授权的豆包语音资源和音色 ID")
    if resource == "seed-icl-2.0" and not data.get("speaker"):
        raise ValueError("声音复刻需要指定账号中已授权的音色 ID")
    language = data.get("language")
    if language is not None and (not isinstance(language, str) or not re.fullmatch(r"[a-z]{2,3}(?:-[a-z]{2,8})?", language)):
        raise ValueError("language 需要使用豆包支持的语种代码")
    subtitles = data.get("enable_subtitle", True)
    if type(subtitles) is not bool or (subtitles and language and language not in ("zh-cn", "en")):
        raise ValueError("豆包 TTS 原生字级字幕仅支持中英文。其他语种请关闭原生字幕并使用实际对齐证据")
    context = data.get("context_texts", [])
    if not isinstance(context, list) or len(context) > 1 or any(not isinstance(c, str) or not c.strip() or len(c) > 500 for c in context):
        raise ValueError("context_texts 可提供一条简短的语气指令")
    if context and resource == "seed-icl-2.0":
        raise ValueError("显式复刻模型不支持 context_texts")
    params = {"text": text.strip(), "speaker": speaker, "audio_params": {
        "format": "mp3", "sample_rate": 24000, "enable_subtitle": subtitles,
        "speech_rate": integer(data.get("speech_rate", 0), -50, 100, "speech_rate"),
        "loudness_rate": integer(data.get("loudness_rate", 0), -50, 100, "loudness_rate"),
    }}
    additions = {}
    if language:
        additions["explicit_language"] = language
    if context:
        additions["context_texts"] = context
    if additions:
        params["additions"] = json.dumps(additions, ensure_ascii=False)
    if resource == "seed-icl-2.0":
        params["model"] = "seed-tts-2.0-standard"
    return {"req_params": params}, resource


def audio_request(data):
    check_fields(data, "prompt role output_path references speaker format sample_rate speech_rate loudness_rate pitch_rate enable_subtitle")
    prompt = data.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 3000:
        raise ValueError("音频生成提示词必须为非空文本，至多 3000 字符")
    if data.get("role") not in ("ambience", "sfx", "dialogue", "music"):
        raise ValueError("音频角色应为 ambience、sfx、dialogue 或 music")
    fmt = data.get("format", "wav")
    rates = {"wav": {8000, 16000, 24000, 32000, 40000, 44100, 48000},
             "mp3": {8000, 16000, 24000, 32000, 44100, 48000}, "ogg_opus": {48000}}
    rate = data.get("sample_rate", 48000)
    if fmt not in rates or type(rate) is not int or rate not in rates[fmt]:
        raise ValueError("音频格式或采样率不受支持")
    output = data.get("output_path")
    suffix = {"wav": ".wav", "mp3": ".mp3", "ogg_opus": ".ogg"}[fmt]
    if not isinstance(output, str) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./-]{0,179}", output) or any(p in ("", ".", "..") for p in output.split("/")) or not output.endswith(suffix):
        raise ValueError("请使用与音频格式匹配的工程相对 output_path")
    subtitle = data.get("enable_subtitle", False)
    if type(subtitle) is not bool or (subtitle and data["role"] != "dialogue"):
        raise ValueError("只有对白轨可以申请生成音频的原生字幕")
    speaker = data.get("speaker")
    if speaker is not None and (not isinstance(speaker, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", speaker)):
        raise ValueError("音色 ID 格式无效")
    return {"model": AUDIO_MODEL, "text_prompt": prompt.strip(), "audio_config": {
        "format": fmt, "sample_rate": rate, "enable_subtitle": subtitle,
        "speech_rate": integer(data.get("speech_rate", 0), -50, 100, "speech_rate"),
        "loudness_rate": integer(data.get("loudness_rate", 0), -50, 100, "loudness_rate"),
        "pitch_rate": integer(data.get("pitch_rate", 0), -12, 12, "pitch_rate"),
    }}


def headers_for(request_id, resource=None):
    key = os.environ.get("DOUBAO_VOICE_API_KEY")
    if not key:
        raise ValueError("在 Studio 控制器 .env 中设置 DOUBAO_VOICE_API_KEY")
    headers = {"Content-Type": "application/json", "X-Api-Key": key, "X-Api-Request-Id": request_id}
    if resource:
        headers.update({"X-Api-Resource-Id": resource, "X-Control-Require-Usage-Tokens-Return": "*"})
    return headers


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request(endpoint, payload, headers, timeout):
    req = urllib.request.Request(API + endpoint, json.dumps(payload, ensure_ascii=False).encode(), headers)
    try:
        return urllib.request.build_opener(NoRedirect).open(req, timeout=timeout)
    except urllib.error.HTTPError as exc:
        with exc:
            log = exc.headers.get("X-Tt-Logid", "")
            problem = exc.read(1200).decode(errors="replace").replace(headers["X-Api-Key"], "[REDACTED]")
        error = VoiceRejected if 400 <= exc.code < 500 and exc.code != 408 else RuntimeError
        raise error(f"豆包语音 HTTP {exc.code}（日志 ID {log}）：{problem[:500]}") from None


def inspect_audio(path, *, has_video=False):
    probe = subprocess.run([os.environ.get("FFPROBE_BINARY", "ffprobe"), "-v", "error", "-show_streams",
                            "-show_format", "-of", "json", str(path)], capture_output=True, text=True,
                           check=True, timeout=20)
    data = json.loads(probe.stdout)
    streams = data.get("streams", [])
    if not any(s.get("codec_type") == "audio" for s in streams) or (not has_video and any(
            s.get("codec_type") == "video" and not s.get("disposition", {}).get("attached_pic") for s in streams)):
        raise ValueError("预期独立的实际音频轨")
    duration = float(data["format"]["duration"])
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("音频实测时长无效")
    return duration, data["format"]["format_name"].split(",")


def verify_audio(path):
    duration, _ = inspect_audio(path)
    subprocess.run([ffmpeg_binary(), "-v", "error", "-xerror", "-i", str(path), "-map", "0:a:0",
                    "-f", "null", "-"], capture_output=True, check=True, timeout=50)
    return duration


def timestamp(seconds):
    ms = round(seconds * 1000)
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"


def write_srt(path, cues):
    path.write_text("\n\n".join(
        f"{i}\n{timestamp(c['start_seconds'])} --> {timestamp(c['end_seconds'])}\n{c['text']}"
        for i, c in enumerate(cues, 1)) + "\n", encoding="utf-8")


def normalize_text(text):
    return "".join(c for c in unicodedata.normalize("NFKC", text).casefold()
                   if not c.isspace() and not unicodedata.category(c).startswith("P"))


def timed_cues(entries, duration, *, millis=False):
    words = {}
    provider_sentences = []
    for entry in entries:
        text = entry.get("text", "")
        if millis:
            start, end = entry["start_time"]/1000, entry["end_time"]/1000
        else:
            timings = entry.get("words") or []
            if not timings:
                continue
            for w in timings:
                a, b, word = w["startTime"], w["endTime"], w["word"]
                if not 0 <= a <= b <= duration + .25 or not isinstance(word, str):
                    raise ValueError("豆包逐字时间戳超出实测音频")
                key = (round(a, 6), round(b, 6), word)
                words[key] = w
            start, end = min(w["startTime"] for w in timings), max(w["endTime"] for w in timings)
        if not 0 <= start < end <= duration + .25 or not isinstance(text, str) or not text.strip():
            raise ValueError("豆包句段超出实测音频或缺少文字")
        provider_sentences.append((start, end, text))
    # 服务可能重复推送同一段，在相同起点保留覆盖最完整的一条。
    cues = []
    for start, end, text in sorted(set(provider_sentences), key=lambda s: (s[0], -s[1], -len(s[2]))):
        if cues and start < cues[-1]["end_seconds"]:
            previous = cues[-1]
            if end <= previous["end_seconds"] + .001 and normalize_text(text) in normalize_text(previous["text"]):
                continue
            if start <= previous["start_seconds"]:
                raise ValueError("豆包返回互相冲突的字幕时间")
            previous["end_seconds"] = start
        end = min(end, duration)
        if start >= end:
            raise ValueError("豆包字幕没有落在可播放范围内")
        cues.append({"start_seconds": start, "end_seconds": end, "text": text})
    return cues, [words[key] for key in sorted(words)]


def stream_speech(payload, resource, headers, path):
    entries, usage, received = [], None, 0
    deadline = time.monotonic() + 150
    ended = False
    with request("unidirectional", payload, headers, 45) as response, path.open("wb") as output:
        log_id = response.headers.get("X-Tt-Logid")
        while line := response.readline(MAX_RESPONSE + 1):
            received += len(line)
            if time.monotonic() > deadline or received > MAX_RESPONSE:
                raise TimeoutError("豆包 TTS 流超时或超过最大读取量")
            if not line.strip():
                continue
            event = json.loads(line)
            code = event.get("code")
            if code not in (0, END_CODE):
                raise VoiceRejected(f"豆包 TTS 返回错误 {code}（日志 ID {log_id}）：{event.get('message', '')[:500]}")
            if event.get("data"):
                output.write(base64.b64decode(event["data"], validate=True))
            if event.get("sentence"):
                entries.append(event["sentence"])
            usage = event.get("usage") or usage
            if code == END_CODE:
                ended = True
                break
    if not ended or not path.stat().st_size:
        raise RuntimeError("豆包语音流未正常结束或没有音频")
    return {"log_id": log_id, "usage": usage, "resource_id": resource, "sentences": entries}


def generate_audio(payload, headers, path):
    with request("create", payload, headers, 150) as response:
        log_id = response.headers.get("X-Tt-Logid")
        raw = response.read(MAX_RESPONSE + 1)
    if len(raw) > MAX_RESPONSE:
        raise ValueError("豆包音频生成结果超过读取上限")
    data = json.loads(raw)
    if data.get("code") not in (None, 0, END_CODE):
        raise VoiceRejected(f"豆包音频返回错误 {data['code']}（日志 ID {log_id}）：{data.get('message', '')[:500]}")
    encoded = data.get("audio")
    if not isinstance(encoded, str) or not encoded:
        raise RuntimeError(f"豆包音频未返回音频数据（日志 ID {log_id}）")
    path.write_bytes(base64.b64decode(encoded, validate=True))
    return {"log_id": log_id, **{key: data.get(key) for key in ("duration", "original_duration", "subtitle") if key in data}}


def new_request_id():
    return str(uuid.uuid4())
