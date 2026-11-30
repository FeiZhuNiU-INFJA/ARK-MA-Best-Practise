"""核豆包TTS2提交文字、服务文字与真实WAV句界；不调用其他语音模型。"""
import argparse
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import wave


def now():
    return datetime.now(timezone.utc).isoformat()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def verify(result_path, version):
    result_path = Path(result_path).resolve()
    prior = json.loads(result_path.read_text())
    job = prior["normalized_job"]
    out = result_path.parents[4]
    evidence_dir = out / "source/evidence" / job["job_id"] / version
    evidence_dir.mkdir(parents=True, exist_ok=False)
    if prior["provider"].get("resource_id") != "seed-tts-2.0":
        raise ValueError("code2video语音仅允许豆包语音合成2.0")
    normalize = lambda text: "".join(c for c in text.lower() if c.isalnum())
    units = {u["unit_id"]: u for u in job["units"]}
    lines = {line["line_id"]: line for line in job["lines"]}
    rows = []
    for unit in prior["units"]:
        spec = units[unit["unit_id"]]
        asset = unit["asset"]
        audio = Path(asset["path"]).resolve()
        if sha(audio) != asset["sha256"]:
            raise ValueError("当前asset.path与真实音频指纹不符")
        expected = spec["submitted_text"]
        a = normalize(expected)
        events_path = Path(unit["alignment"]["evidence_ref"])
        records = [json.loads(line) for line in events_path.read_text().splitlines() if line.strip()]
        words, seen = [], set()
        for record in records:
            sentence = record.get("sentence")
            if not isinstance(sentence, dict) or not sentence.get("words"):
                continue
            for word in sentence["words"]:
                key = (word["word"], word["startTime"], word["endTime"])
                if key not in seen:
                    seen.add(key)
                    words.append(word)
        rate = unit["source_samples"]["sample_rate"]
        count = unit["source_samples"]["end"]
        with wave.open(str(audio), "rb") as wav:
            if wav.getframerate() != rate or wav.getnframes() != count:
                raise ValueError("真实WAV采样率/样本数与当前结果不符")
        spans, cursor = [], 0
        for word in words:
            text = normalize(word["word"])
            start, end = float(word["startTime"]), float(word["endTime"])
            if not math.isfinite(start + end) or not 0 <= start <= end <= count / rate:
                raise ValueError("服务时戳越过真实音频范围")
            if spans and start < spans[-1]["source_samples"]["start"] / rate:
                raise ValueError("服务词时戳顺序不符")
            spans.append({"text": text, "start_char": cursor, "end_char": cursor + len(text),
                          "source_samples": {"start": round(start * rate),
                                             "end": round(end * rate), "sample_rate": rate}})
            cursor += len(text)
        aligned_text = "".join(s["text"] for s in spans)
        content_path = evidence_dir / f"{unit['unit_id']}.provider-text.json"
        write(content_path, {"sampled_at": now(), "audio_path": str(audio),
            "audio_sha256": asset["sha256"], "provider": prior["provider"],
            "provider_events_path": str(events_path), "provider_events_sha256": sha(events_path),
            "submitted_text": expected, "service_text": "".join(word["word"] for word in words),
            "normalized_equal": aligned_text == a,
            "scope": "provider_returned_text_matches_submission_not_independent_audio_listening"})
        unit["content_check"] = {"status": "confirmed" if aligned_text == a else "mismatch",
            "method": "doubao_tts2_service_text", "expected_lines": unit["line_ids"],
            "observed_text": "".join(word["word"] for word in words),
            "differences": [] if aligned_text == a else [{"expected": a, "service": aligned_text}],
            "evidence_ref": str(content_path),
            "scope": "service_text_not_independent_audio_content",
            "audio_listening_status": "pending"}
        line_segments = []
        if aligned_text == a and spans:
            for line_id in unit["line_ids"]:
                line = lines[line_id]
                text_range = line["submitted_text_range"]
                first = len(normalize(expected[:text_range["start"]]))
                last = len(normalize(expected[:text_range["end"]]))
                selected = [s for s in spans if s["end_char"] > first and s["start_char"] < last]
                if not selected:
                    raise ValueError("必说句缺服务时戳范围")
                line_segments.append({"line_id": line_id, "text_range": text_range,
                    "source_samples": {"start": selected[0]["source_samples"]["start"],
                                       "end": selected[-1]["source_samples"]["end"],
                                       "sample_rate": rate}, "confidence": None})
        timing_path = evidence_dir / f"{unit['unit_id']}.alignment.json"
        write(timing_path, {"sampled_at": now(), "audio_path": str(audio),
            "audio_sha256": asset["sha256"], "provider_events_path": str(events_path),
            "provider_events_sha256": sha(events_path), "service_time_unit": "seconds",
            "word_count": len(words), "words": words, "normalized_service_text": aligned_text,
            "normalized_submitted_text": a, "segments": line_segments,
            "note": "词记录可带标点；核归一化文字与实测边界，不比较词数与原稿字符数。"})
        unit["alignment"] = {"status": "confirmed" if line_segments else "pending",
            "method": "provider_word_times_seconds", "evidence_ref": str(timing_path),
            "segments": line_segments}
        if unit.get("target_placement"):
            fps = Fraction(unit["target_placement"]["fps"])
            unit["target_placement"]["end_frame"] = math.ceil(
                unit["target_placement"]["actual_end_s"] * fps)
        rows.append({"unit_id": unit["unit_id"], "audio_path": str(audio),
                     "duration_s": asset["measurements"]["duration_s"],
                     "content_status": unit["content_check"]["status"],
                     "alignment_status": unit["alignment"]["status"]})
    current = dict(prior)
    current["result_version"] = version
    current["verified_at"] = now()
    current["status"] = "complete" if (len(rows) == len(job["units"]) and
        all(r["content_status"] == "confirmed" and r["alignment_status"] == "confirmed"
            for r in rows) and not current["unresolved"]) else "partial"
    current["requirements_state"] = "met" if current["status"] == "complete" else "pending"
    current["checks"] = [c for c in prior["checks"] if c["check_id"] != "content_and_alignment"]
    current["checks"].append({"check_id": "content_and_alignment",
                             "status": "pass" if current["status"] == "complete" else "pending",
                             "evidence_ref": str(evidence_dir)})
    current["delivery_check"] = {"status": "pending", "method": None, "evidence_ref": None,
        "findings": "已核豆包服务文字与真实样本边界；发音与自然表达尚未核听。"}
    destination = result_path.parent / f"narration-result.{version}.json"
    if destination.exists():
        raise ValueError("输出版本已存在")
    write(destination, current)
    notes = out / "narration-notes.md"
    notes.write_text("豆包语音2.0实际声音已生成，服务文字与句界检查：" + current["status"] +
        "。音频路径来自当前结果asset.path；逐字发音与自然表达尚未核听。\n")
    write(result_path.parent / "current-narration.json", {
        "contract_version": "a2v.current-narration/1", "task_id": current["task_id"],
        "result_version": version, "result_path": str(destination),
        "result_sha256": sha(destination), "notes_path": str(notes), "status": current["status"]})
    print(json.dumps({"status": current["status"], "result_path": str(destination),
                      "sampled_at": now(), "units": rows}, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--result", required=True)
    parser.add_argument("--version", required=True)
    args = parser.parse_args()
    verify(args.result, args.version)
