"""MA原生对白：保真实原声映射，按明确局部句窗导出并清退字幕。"""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess
import wave

import numpy as np
from export_narration_subtitles import export


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--spec", type=Path, required=True)
    p.add_argument("--output-dir", required=True)
    p.add_argument("--version", required=True)
    p.add_argument("--width", type=int, required=True)
    p.add_argument("--height", type=int, required=True)
    p.add_argument("--font-file", required=True)
    p.add_argument("--font-family", required=True)
    p.add_argument("--font-license", default="/usr/share/doc/fonts-noto-cjk/copyright")
    p.add_argument("--font-size", type=int, required=True)
    p.add_argument("--margin-lr", type=int, required=True)
    p.add_argument("--margin-v", type=int, required=True)
    p.add_argument("--mix-sample-rate", type=int, default=48000)
    a = p.parse_args()
    spec = json.loads(a.spec.read_text())
    if spec["contract_version"] != "a2v.native-subtitles-input/2":
        raise ValueError("需a2v.native-subtitles-input/2及逐句cue_windows；整块RMS不作字幕句界")
    result_path = Path(spec["video_result_path"])
    if sha(result_path) != spec["video_result_sha256"]:
        raise ValueError("原生视频结果hash不符")
    video_result = json.loads(result_path.read_text())
    job = video_result["normalized_job"]
    if video_result["contract_version"] != "a2v.video/1" or job["implementation"] != "seedance_genvideo":
        raise ValueError("需当前Seedance真实视频结果")
    dialogue = job["dialogue"]
    if not dialogue or any(not line["text"] for line in dialogue):
        raise ValueError("原生源片段须有非空对白原文")
    line_ids = [line["line_id"] for line in dialogue]
    if len(set(line_ids)) != len(line_ids):
        raise ValueError("原生对白line_id不能重复")
    source = video_result["source"]
    video = Path(source["path"])
    if sha(video) != source["sha256"]:
        raise ValueError("原生源视频hash不符")
    fps = Fraction(spec["fps"])
    start, end = Fraction(spec["source_start_exact_s"]), Fraction(spec["source_end_exact_s"])
    target_frame = spec["target_start_frame"]
    if not 0 <= start < end or fps <= 0 or type(target_frame) is not int or target_frame < 0:
        raise ValueError("源使用窗和目标帧须为实际合法范围")
    out = Path(a.output_dir)
    evidence = out / f"source/evidence/native-speech/{a.version}"
    evidence.mkdir(parents=True, exist_ok=False)
    audio = out / f"source/audio/native-dialogue.{a.version}.wav"
    audio.parent.mkdir(parents=True, exist_ok=True)
    if audio.exists():
        raise ValueError("原生音频版本已存在")
    # 源共同时钟的窗口由当前实际使用范围传入；只解码本次原声音轨。
    command = ["ffmpeg", "-nostdin", "-v", "error", "-i", str(video),
               "-map", "0:a:0", "-af",
               f"atrim=start={float(start):.12f}:end={float(end):.12f},asetpts=PTS-STARTPTS",
               "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", str(audio)]
    log = evidence / "extract.log"
    with log.open("w") as stream:
        process = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT)
    if process.returncode:
        raise RuntimeError(f"exit_code={process.returncode}; full_log={log}")
    with wave.open(str(audio), "rb") as wav:
        samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").astype(np.float64)
    expected_count = round((end-start)*48000)
    if abs(len(samples)-expected_count) > 1:
        raise ValueError("解码的真实源音频未完整容纳本次源使用窗")
    window = 960
    spans = [(lo, min(lo+window, len(samples))) for lo in range(0, len(samples), window)]
    active = [(lo, hi) for lo, hi in spans if np.sqrt(np.mean(samples[lo:hi]**2)) >= 100]
    if not active:
        raise ValueError("原生源使用窗实际静音")
    speech_start, speech_end = active[0][0], active[-1][1]
    windows = spec.get("cue_windows")
    if not isinstance(windows, list) or not windows:
        raise ValueError("需非空逐句cue_windows")
    segments, previous_end, seen_lines = [], start, set()
    for cue in windows:
        line_id = cue["line_id"]
        lo, hi = Fraction(cue["source_start_exact_s"]), Fraction(cue["source_end_exact_s"])
        if line_id not in line_ids or line_id in seen_lines or not start <= lo < hi <= end or lo < previous_end:
            raise ValueError("局部句窗line_id重复、越界或重叠")
        timing_status = cue.get("timing_status")
        if timing_status not in {"planned", "observed"} or not cue.get("evidence_ref"):
            raise ValueError("逐句时窗需planned/observed及真实依据位置")
        if hi - lo > Fraction(6):
            raise ValueError("逐句显示窗超过6秒；用有依据的新短句窗，不能把整段挂屏")
        line = next(line for line in dialogue if line["line_id"] == line_id)
        if len(line["text"]) > 56 or len(line["text"].splitlines()) > 2:
            raise ValueError("单cue文字过密，需有依据的短文本范围")
        segments.append({"line_id": line_id,
                         "source_samples": {"start": round((lo-start)*48000),
                                            "end": round((hi-start)*48000), "sample_rate": 48000},
                         "text_range": {"start": 0, "end": len(line["text"])},
                         "timing_status": timing_status, "evidence_ref": cue["evidence_ref"]})
        seen_lines.add(line_id)
        previous_end = hi
    if seen_lines != set(line_ids):
        raise ValueError("本源窗的逐句显示窗未覆盖dialogue；先按真实使用窗整理当前结果")
    # 波形只证明活动与映射，不证明说了什么；对白原文来自生成请求。
    measurement = {
        "video_result_path": str(result_path), "video_result_sha256": sha(result_path),
        "source_video": str(video), "source_video_sha256": sha(video),
        "source_start_exact_s": str(start), "source_end_exact_s": str(end),
        "audio_path": str(audio), "audio_sha256": sha(audio),
        "sample_rate": 48000, "sample_count": len(samples),
        "activity_samples": {"start": speech_start, "end": speech_end},
        "window_samples": window, "rms_threshold_s16": 100,
        "alignment_method": "audio_activity_measured",
        "alignment_scope": "20ms声音活动外窗，可能含动作声；不是词级或语义语音边界",
        "content_status": "pending", "transcript": None,
        "dialogue_line_ids": line_ids,
        "caption_policy": "per_line_local_window",
        "cue_windows": windows,
        "caption_timing": "explicit_window_not_rms",
        "command": command, "exit_code": process.returncode, "log": str(log),
    }
    measurement_path = evidence / "measurement.json"
    measurement_path.write_text(json.dumps(measurement, ensure_ascii=False, indent=2)+"\n")
    native = {
        "contract_version": "a2v.native-speech/1",
        "provider": {"model_id": "doubao-seedance-2-5", "mode": "native_video_audio"},
        "origin": measurement,
        "normalized_job": {"fps": spec["fps"], "lines": [{
            "line_id": line["line_id"], "display_text": line["text"],
            "submitted_text_range": {"start": 0, "end": len(line["text"])}}
            for line in dialogue]},
        "units": [{
            "unit_id": "native", "line_ids": line_ids,
            "asset": {"asset_id": source["asset_id"]+"_native_audio", "path": str(audio), "sha256": sha(audio)},
            "source_samples": {"start": 0, "end": len(samples), "sample_rate": 48000},
            "target_placement": {"start_frame": target_frame, "fps": spec["fps"]},
            "content_check": {"status": "pending", "evidence_ref": str(result_path)},
            "alignment": {"status": "measured", "evidence_ref": str(measurement_path),
                          "segments": segments},
        }],
    }
    native_path = evidence / "native-speech.json"
    native_path.write_text(json.dumps(native, ensure_ascii=False, indent=2)+"\n")
    a.result = str(native_path)
    export(a)


if __name__ == "__main__":
    main()
