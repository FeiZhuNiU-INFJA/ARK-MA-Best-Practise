#!/usr/bin/env python3
"""Generate real Microsoft speech, provider-timed captions and a pinned receipt."""
import argparse
import asyncio
import hashlib
import html
import importlib.metadata
import json
import os
from pathlib import Path
import re
import subprocess


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def timestamp(seconds):
    ms = round(seconds * 1000)
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"


def probe(path):
    binary = os.environ.get("FFPROBE_BINARY", "ffprobe")
    result = subprocess.run([binary, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)], capture_output=True, text=True, check=True)
    info = json.loads(result.stdout)
    if not any(s.get("codec_type") == "audio" for s in info["streams"]):
        raise ValueError("Speech response has no audio stream")
    subprocess.run([os.environ.get("FFMPEG_BINARY", "ffmpeg"), "-v", "error", "-xerror", "-i", str(path), "-f", "null", "-"], capture_output=True, check=True)
    return float(info["format"]["duration"])


def captions(boundaries, duration):
    cues = []
    for b in boundaries:
        if b.get("type") not in ("SentenceBoundary", "WordBoundary"):
            continue
        start = b["offset"] / 10_000_000
        end = start + b["duration"] / 10_000_000
        if not 0 <= start < end <= duration + .25:
            raise ValueError("Provider speech boundary lies outside decoded audio")
        cues.append({"start_seconds": start, "end_seconds": end, "text": html.unescape(b["text"])})
    if not cues:
        raise ValueError("Speech response has no provider timing evidence")
    adjustments = []
    for i, cue in enumerate(cues[:-1]):
        if cue["end_seconds"] > cues[i+1]["start_seconds"]:
            adjustments.append({"cue": i, "original_end_seconds": cue["end_seconds"], "reason": "Provider sentence boundaries overlap; end clipped to next observed onset"})
            cue["end_seconds"] = cues[i+1]["start_seconds"]
    if any(c["start_seconds"] >= c["end_seconds"] for c in cues):
        raise ValueError("Non-increasing provider caption boundaries")
    return cues, adjustments


async def synthesize(request_path, prefix):
    import edge_tts
    data = json.loads(Path(request_path).read_text())
    text = data.get("text")
    if not isinstance(text, str) or not text.strip() or len(text) > 16000:
        raise ValueError("Request needs nonempty text of at most 16000 characters")
    text = text.strip()
    voice = data.get("voice", "zh-CN-XiaoxiaoNeural")
    options = {"voice": voice, "rate": data.get("rate", "+0%"), "volume": data.get("volume", "+0%"), "pitch": data.get("pitch", "+0Hz")}
    version = importlib.metadata.version("edge-tts")
    signature = hashlib.sha256(json.dumps({"text": text, "options": options, "edge_tts": version}, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    prefix = Path(prefix).resolve()
    prefix.parent.mkdir(parents=True, exist_ok=True)
    paths = {k: Path(str(prefix)+suffix) for k, suffix in {"audio": ".mp3", "text": ".txt", "captions": ".srt", "boundaries": ".boundaries.json", "receipt": ".speech.json"}.items()}
    if paths["receipt"].exists():
        previous = json.loads(paths["receipt"].read_text())
        if previous.get("request_signature") == signature and previous.get("status") == "completed" and all(paths[k].exists() and sha(paths[k]) == previous.get(k+"_sha256") for k in ("audio", "text", "captions", "boundaries")):
            return dict(previous, reused=True)
    temp_audio = Path(str(prefix)+".pending.mp3")
    temp_metadata = Path(str(prefix)+".pending.jsonl")
    communicate = edge_tts.Communicate(text, boundary="SentenceBoundary", connect_timeout=10, receive_timeout=45, **options)
    # The library save() metadata output is JSONL, not SRT. Convert actual events.
    await asyncio.wait_for(communicate.save(str(temp_audio), str(temp_metadata)), timeout=100)
    duration = probe(temp_audio)
    raw = [json.loads(line) for line in temp_metadata.read_text().splitlines() if line.strip()]
    cues, adjustments = captions(raw, duration)
    normalized = lambda s: re.sub(r"\s+", "", html.unescape(s))
    if normalized("".join(c["text"] for c in cues)) != normalized(text):
        raise ValueError("Provider spoken-text boundaries do not cover the requested script")
    paths["text"].write_text(text)
    paths["captions"].write_text("\n\n".join(f"{i+1}\n{timestamp(c['start_seconds'])} --> {timestamp(c['end_seconds'])}\n{c['text']}" for i, c in enumerate(cues))+"\n")
    paths["boundaries"].write_text(json.dumps({"timing_source": "Microsoft streamed SentenceBoundary events", "cues": cues, "raw_events": raw, "adjustments": adjustments}, ensure_ascii=False, indent=2)+"\n")
    temp_audio.replace(paths["audio"])
    receipt = {"schema_version": 1, "status": "completed", "provider": "microsoft_edge_tts", "edge_tts_version": version, "request_signature": signature, "voice": voice, "options": options, "duration_seconds": duration, "timing_source": "tts_boundaries", "text_alignment_verified": True, "boundary_count": len(cues), "last_spoken_end_seconds": max(c["end_seconds"] for c in cues), "first_spoken_start_seconds": min(c["start_seconds"] for c in cues), "full_decode_pass": True, "reused": False}
    for key in ("audio", "text", "captions", "boundaries"):
        receipt[key+"_basename"] = paths[key].name
        receipt[key+"_sha256"] = sha(paths[key])
    paths["receipt"].write_text(json.dumps(receipt, ensure_ascii=False, indent=2)+"\n")
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path, help="JSON with text, voice, rate, volume and pitch")
    parser.add_argument("prefix", type=Path, help="Output prefix, e.g. assets/narration")
    args = parser.parse_args()
    try:
        report = asyncio.run(synthesize(args.request, args.prefix))
        print(json.dumps({k: report[k] for k in ("status", "provider", "voice", "duration_seconds", "boundary_count", "audio_sha256", "reused")}, ensure_ascii=False))
    except Exception as error:
        print(json.dumps({"status": "failed", "error_type": type(error).__name__, "message": str(error)[:300]}, ensure_ascii=False))
        raise SystemExit(1)
