"""验证无必说句的真实声音来源或用户明确静音；不伪造语音结果。"""
from fractions import Fraction
import json
from pathlib import Path
import wave

import numpy as np


def verify_sources(path, policy, final_samples, duration, work, run, digest, required):
    mapping = json.loads(Path(path).read_text())
    if mapping.get("contract_version") != "a2v.audio-source-map/1" or mapping.get("policy") != policy:
        raise ValueError("无必说句/用户静音需当前a2v.audio-source-map/1与匹配policy")
    if required:
        raise ValueError("有必说原文不能使用无语音核验分支")
    evidence = mapping["requirement_evidence"]
    if digest(evidence["path"]) != evidence["sha256"] or not evidence.get("quote", "").strip():
        raise ValueError("声音政策须绑定当前需求/计划字节与原文")
    if evidence["quote"] not in Path(evidence["path"]).read_text():
        raise ValueError("声音政策原文未出现在当前依据文件")
    events = mapping.get("events")
    if not isinstance(events, list):
        raise ValueError("真实声音events须为数组")
    if policy == "user_silent":
        if events or mapping.get("authorization") != "explicit_user_request":
            raise ValueError("静音仅接受用户明确原文且不混任何声音")
        if np.max(np.abs(final_samples), initial=0) > 1:
            raise ValueError("用户静音成片仍有真实非零声音")
        return [], mapping
    if not events or len({e["event_id"] for e in events}) != len(events):
        raise ValueError("无必说句视频仍需非空、唯一的真实声音来源事件")
    checks = []
    for index, event in enumerate(events):
        if event.get("role") not in {"native_audio", "environment", "music"} or event.get("line_ids"):
            raise ValueError("无语音分支不接人物/旁白句；有语音须另核原生或TTS映射")
        source = Path(event["asset_path"])
        if digest(source) != event["asset_sha256"]:
            raise ValueError("真实声音源字节改变")
        origin = event["origin_evidence"]
        if digest(origin["path"]) != origin["sha256"]:
            raise ValueError("声音来源记录字节改变")
        origin_record = json.loads(Path(origin["path"]).read_text())
        bound = origin_record.get("source") or {}
        if (bound.get("sha256") != event["asset_sha256"]
                or Path(bound.get("path", "")).resolve() != source.resolve()):
            raise ValueError("来源记录未绑定当前实际声音容器/WAV")
        rate = Fraction(event.get("rate", "1/1"))
        samples = event["source_samples"]
        source_rate = event["source_sample_rate"]
        start, end = samples["start"], samples["end"]
        target = Fraction(event["target_start_exact_s"])
        if (rate != 1 or type(source_rate) is not int or source_rate <= 0
                or type(start) is not int or type(end) is not int
                or not 0 <= start < end or target < 0
                or target + Fraction(end - start, source_rate) > duration):
            raise ValueError("真实声源样本范围/目标范围不符")
        reference = work / f"source-{index}.wav"
        run(f"source-{index}-decode", ["ffmpeg", "-nostdin", "-v", "error", "-i", source,
            "-map", "0:a:0", "-af",
            f"atrim=start={float(Fraction(start, source_rate)):.12f}:end={float(Fraction(end, source_rate)):.12f},asetpts=PTS-STARTPTS,aresample=48000",
            "-ac", "1", "-c:a", "pcm_s16le", reference])
        with wave.open(str(reference), "rb") as wav:
            expected = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").astype(np.float64)
        if abs(len(expected) - round(Fraction(end-start, source_rate)*48000)) > 1:
            raise ValueError("真实声音源不覆盖登记范围")
        offset = round(target * 48000)
        best, best_lag = 0.0, None
        for lag in range(-1024, 1025, 16):
            lo, hi = max(0, -offset-lag), min(len(expected), len(final_samples)-offset-lag)
            if hi-lo < 4800:
                continue
            x, y = expected[lo:hi], final_samples[offset+lag+lo:offset+lag+hi]
            active = np.abs(x) > 100
            if np.count_nonzero(active) < 2400:
                continue
            x, y = x[active]-np.mean(x[active]), y[active]-np.mean(y[active])
            denominator = float(np.linalg.norm(x)*np.linalg.norm(y))
            correlation = float(np.dot(x, y)/denominator) if denominator else 0.0
            if correlation > best:
                best, best_lag = correlation, lag
        if best < 0.45:
            raise ValueError(f"未确认真实声音混入：{event['event_id']}, correlation={best}")
        checks.append({"event_id": event["event_id"], "role": event["role"],
                       "asset_sha256": event["asset_sha256"], "correlation": best,
                       "lag_samples_48000": best_lag, "status": "pass"})
    return checks, mapping
