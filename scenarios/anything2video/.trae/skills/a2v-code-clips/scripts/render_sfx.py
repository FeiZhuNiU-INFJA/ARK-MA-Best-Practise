"""MA独立设计音效：固定seed、48k完整PCM、真实瞬态与时间线映射；不生成语音。"""
import argparse
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import wave

import numpy as np


RATE = 48000
PRESETS = {
    "click": (1500, 900, .35, 250, 6500),
    "pop": (520, 160, .18, 90, 3500),
    "confirm": (660, 990, .04, 150, 5000),
    "switch": (850, 440, .48, 200, 5500),
    "whoosh": (180, 650, .92, 160, 8000),
    "impact": (130, 65, .68, 45, 6000),
    "settle": (260, 110, .38, 70, 3200),
}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def exact(value, name):
    if not isinstance(value, str):
        raise ValueError(name + "须为精确有理数字符串")
    return Fraction(value)


def finite(value, name, lo, hi):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(name + "须为数值")
    value = float(value)
    if not math.isfinite(value) or not lo <= value <= hi:
        raise ValueError(name + "超出正常设计范围")
    return value


def render(spec_path, output_dir):
    spec_path, out = Path(spec_path), Path(output_dir)
    spec = json.loads(spec_path.read_text())
    if spec.get("contract_version") != "a2v.sfx-spec/1":
        raise ValueError("需a2v.sfx-spec/1")
    canvas = spec["canvas"]
    fps = exact(canvas["fps"], "fps")
    count = canvas["count"]
    if isinstance(count, bool) or not isinstance(count, int) or count <= 0 or fps <= 0:
        raise ValueError("帧时钟须正值")
    total = Fraction(count) / fps
    if (total * RATE).denominator != 1:
        raise ValueError("整片须对齐48k样本边界")
    events = spec["events"]
    if not isinstance(events, list) or not events:
        raise ValueError("音效events须非空数组")
    ids = [event["event_id"] for event in events]
    if any(not isinstance(value, str) or not value for value in ids) or len(set(ids)) != len(ids):
        raise ValueError("event_id须非空且唯一")
    out.mkdir(parents=True, exist_ok=False)
    mapped = []
    for index, event in enumerate(events):
        preset = event["preset"]
        f0, f1, noise_mix, hp, lp = PRESETS[preset]
        cue = event["cue_frame"]
        seed = event["seed"]
        if (isinstance(cue, bool) or not isinstance(cue, int) or not 0 <= cue < count
                or isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed < 2**32):
            raise ValueError("cue_frame/seed须合法整数")
        sync = event["sync"]
        if sync not in ("onset", "peak"):
            raise ValueError("sync须onset或peak")
        length = exact(event["duration_exact_s"], "duration_exact_s") * RATE
        attack = exact(event["attack_exact_s"], "attack_exact_s") * RATE
        if (length.denominator != 1 or attack.denominator != 1
                or not 480 <= length <= RATE * 3 or not 1 <= attack < length - 240):
            raise ValueError("音效长度10ms–3s，attack须精确样本并留至少5ms尾")
        n, attack_n = int(length), int(attack)
        f0 = finite(event.get("frequency_hz", f0), "frequency_hz", 30, 16000)
        f1 = finite(event.get("end_frequency_hz", f1), "end_frequency_hz", 30, 16000)
        noise_mix = finite(event.get("noise_mix", noise_mix), "noise_mix", 0, 1)
        gain = finite(event["gain_db"], "gain_db", -60, 6)
        pan = finite(event["pan"], "pan", -1, 1)
        t = np.arange(n, dtype=np.float64) / RATE
        frequency = f0 + (f1 - f0) * np.linspace(0, 1, n)
        phase = np.cumsum(frequency) * (2 * np.pi / RATE)
        tonal = np.sin(phase) + .16 * np.sin(phase * 2.01)
        white = np.random.default_rng(seed).standard_normal(n)
        bins = np.fft.rfftfreq(n, 1 / RATE)
        # 独立频域带宽设计，非声源录音或物理测量。
        transfer = (bins / np.maximum(bins + hp, 1)) / np.sqrt(1 + (bins / lp)**4)
        noise = np.fft.irfft(np.fft.rfft(white) * transfer, n)
        noise /= max(float(np.std(noise)), 1e-12)
        envelope = np.ones(n)
        envelope[:attack_n] = np.sin(np.linspace(0, np.pi / 2, attack_n))**2
        envelope[attack_n:] = np.exp(-np.linspace(0, 7, n - attack_n))
        if preset == "whoosh":
            envelope = np.sin(np.linspace(0, np.pi, n))**2
        tail_n = min(n // 4, max(240, n // 10))
        envelope[-tail_n:] *= np.cos(np.linspace(0, np.pi / 2, tail_n))**2
        envelope[0] = envelope[-1] = 0
        signal = ((1 - noise_mix) * tonal + noise_mix * noise) * envelope
        peak = float(np.max(np.abs(signal)))
        if peak <= 1e-12:
            raise ValueError("音效未产生真实非静音样本")
        pcm = np.rint(signal / peak * .65 * 32767).astype("<i2")
        pcm[0] = pcm[-1] = 0
        peak_sample = int(np.argmax(np.abs(pcm.astype(np.int32))))
        anchor_sample = peak_sample if sync == "peak" else 0
        target = Fraction(cue) / fps - Fraction(anchor_sample, RATE)
        if target < 0 or target + Fraction(n, RATE) > total or (target * RATE).denominator != 1:
            raise ValueError("音效真实起点/完整尾部须位于48k整片边界内；按动作调整cue或长度")
        asset = out / f"event-{index + 1:04d}.wav"
        with wave.open(str(asset), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(RATE)
            wav.writeframes(pcm.tobytes())
        with wave.open(str(asset), "rb") as wav:
            if (wav.getnframes(), wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) != (n, RATE, 1, 2):
                raise ValueError("导出PCM规格不符")
            actual = np.frombuffer(wav.readframes(n), dtype="<i2")
        mapped.append({
            "event_id": event["event_id"], "sfx_id": event["sfx_id"], "job_id": event["job_id"],
            "role": "sfx", "event": event["event"], "source_kind": "code_sfx",
            "source_description": "原创程序设计声，非采录拟音；numpy固定seed/带宽/包络/扫频",
            "asset_path": str(asset.resolve()), "asset_sha256": digest(asset),
            "source_samples": {"start": 0, "end": n}, "source_sample_rate": RATE,
            "target_start_exact_s": str(target), "rate": "1/1", "gain_db": gain, "pan": pan,
            "cue_frame": cue, "sync": sync, "anchor_sample": anchor_sample,
            "peak_sample": peak_sample, "seed": seed, "preset": preset,
            "measured": {"samples": n, "peak_s16": int(np.max(np.abs(actual.astype(np.int32)))),
                         "rms_s16": float(np.sqrt(np.mean(actual.astype(np.float64)**2))),
                         "first_sample": int(actual[0]), "last_sample": int(actual[-1])},
        })
    map_path = out / "sfx-map.json"
    result = {"contract_version": "a2v.sfx-map/1", "spec_path": str(spec_path.resolve()),
              "spec_sha256": digest(spec_path), "renderer_path": str(Path(__file__).resolve()),
              "renderer_sha256": digest(__file__), "canvas": canvas, "events": mapped,
              "observed_at": datetime.now(timezone.utc).isoformat(), "technical_status": "pass",
              "listening_status": "pending", "visual_sync_status": "pending",
              "scope": "真实WAV/样本/设计cue映射，不证明感知质量或实际画面触发"}
    map_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    return {"sfx_map_path": str(map_path.resolve()), "sfx_map_sha256": digest(map_path),
            "event_count": len(mapped), "technical_status": "pass"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(render(args.spec, args.output_dir), ensure_ascii=False))


if __name__ == "__main__":
    main()
