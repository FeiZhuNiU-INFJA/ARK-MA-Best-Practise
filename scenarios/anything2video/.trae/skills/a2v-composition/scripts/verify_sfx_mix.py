"""MA核真实音效WAV、完整映射、SFX stem与最终AAC实际混入；不代替核听。"""
import argparse
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess
import wave

import numpy as np


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def mono(path):
    with wave.open(str(path), "rb") as wav:
        if wav.getframerate() != 48000 or wav.getsampwidth() != 2:
            raise ValueError("混入检查要求16bit/48k PCM")
        data = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").astype(np.float64)
        return data.reshape(-1, wav.getnchannels()).mean(axis=1)


def verify(result_path, evidence, work_dir):
    result_path, out, work = Path(result_path), Path(evidence), Path(work_dir)
    result = json.loads(result_path.read_text())
    if result["contract_version"] != "a2v.final-result/1" or not result.get("sfx_map_path"):
        raise ValueError("需当前含音效的a2v.final-result/1")
    for path_key, sha_key in (("output", "sha256"), ("sfx_map_path", "sfx_map_sha256"),
                              ("sfx_stem_path", "sfx_stem_sha256"),
                              ("audio_master_path", "audio_master_sha256"),
                              ("spec_path", "spec_sha256")):
        if sha(result[path_key]) != result[sha_key]:
            raise ValueError("当前终片依赖字节改变：" + path_key)
    smap = json.loads(Path(result["sfx_map_path"]).read_text())
    spec = json.loads(Path(result["spec_path"]).read_text())
    if spec["sfx_map_sha256"] != result["sfx_map_sha256"] or smap["contract_version"] != "a2v.sfx-map/1":
        raise ValueError("编码来源与当前音效映射不符")
    for path_key in ("spec", "renderer"):
        if sha(smap[path_key + "_path"]) != smap[path_key + "_sha256"]:
            raise ValueError("音效生成依赖改变")
    out.mkdir(parents=True, exist_ok=False)
    work.mkdir(parents=True, exist_ok=True)
    final_wav, log = work / "sfx-final-mono.wav", out / "decode.log"
    command = ["ffmpeg", "-nostdin", "-v", "error", "-i", result["output"], "-map", "0:a:0",
               "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(final_wav)]
    with log.open("w") as stream:
        process = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT)
    if process.returncode:
        raise RuntimeError(f"exit_code={process.returncode}; full_log={log}")
    final, stem = mono(final_wav), mono(result["sfx_stem_path"])
    expected_count = result["audio_master_samples_48000"]
    if len(stem) != expected_count or abs(len(final) - expected_count) > 2048:
        raise ValueError("音效stem或终片样本覆盖不符")
    placements = {event["event_id"]: event for event in result["audio_placements"] if event["role"] == "sfx"}
    checks = []
    reconstructed = np.zeros(expected_count)
    for event in smap["events"]:
        placement = placements[event["event_id"]]
        if sha(event["asset_path"]) != event["asset_sha256"] or placement["asset_sha256"] != event["asset_sha256"]:
            raise ValueError("当前音效源字节不符")
        reference = mono(event["asset_path"])
        start = Fraction(event["target_start_exact_s"]) * 48000
        if start.denominator != 1:
            raise ValueError("音效起点不是精确样本")
        start = int(start)
        if (placement["target_start_sample_48000"] != start or placement["gain_db"] != event["gain_db"]
                or placement["pan"] != event["pan"] or event["source_samples"] != {"start": 0, "end": len(reference)}
                or start + event["anchor_sample"] != Fraction(event["cue_frame"]) / Fraction(smap["canvas"]["fps"]) * 48000
                or start < 0 or start + len(reference) > expected_count):
            raise ValueError("当前音效完整范围、增益、声像或cue映射不符")
        angle = (event["pan"] + 1) * np.pi / 4
        gain = 10**(event["gain_db"] / 20) * (np.cos(angle) + np.sin(angle)) / 2
        reconstructed[start:start + len(reference)] += reference * gain
        active = np.abs(reference) > max(50, float(np.max(np.abs(reference))) * .03)
        if np.count_nonzero(active) < 96:
            raise ValueError("音效有效样本不足")
        x = reference[active] - np.mean(reference[active])
        best, best_lag = -1, None
        for lag in range(-128, 129, 8):
            pos = start + lag
            if pos < 0 or pos + len(reference) > len(final):
                continue
            y = final[pos:pos + len(reference)][active]
            y = y - np.mean(y)
            norm = float(np.linalg.norm(x) * np.linalg.norm(y))
            correlation = float(np.dot(x, y) / norm) if norm else 0
            if correlation > best:
                best, best_lag = correlation, lag
        if best < .15:
            raise ValueError(f"未在最终音轨确认音效：{event['event_id']}, correlation={best}；保错误并订正真实混音")
        checks.append({"event_id": event["event_id"], "source_sha256": event["asset_sha256"],
                       "cue_frame": event["cue_frame"], "correlation": best,
                       "lag_samples_48000": best_lag, "status": "pass"})
    stem_error = float(np.sqrt(np.mean((stem - reconstructed)**2)))
    if stem_error > 2 or np.max(np.abs(reconstructed)) >= 32767:
        raise ValueError(f"SFX stem未按当前映射准确混入或削波：rms_error_s16={stem_error}")
    report = {"contract_version": "a2v.sfx-mix-verification/1", "technical_status": "pass",
              "final_result_path": str(result_path), "final_result_sha256": sha(result_path),
              "video_sha256": result["sha256"], "sfx_map_sha256": result["sfx_map_sha256"],
              "stem_error_rms_s16": stem_error, "mix_checks": checks,
              "observed_at": datetime.now(timezone.utc).isoformat(),
              "listening_status": "pending", "visual_sync_status": "pending",
              "scope": "源/当前cue样本映射、完整stem重建与最终AAC相关性；非感知音量、核听或视觉观察",
              "command": command, "exit_code": process.returncode, "full_log": str(log)}
    path = out / "sfx-mix-verification.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    return {"report_path": str(path), "technical_status": "pass", "event_count": len(checks)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final-result", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--work-dir", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.final_result, args.evidence, args.work_dir), ensure_ascii=False))


if __name__ == "__main__":
    main()
