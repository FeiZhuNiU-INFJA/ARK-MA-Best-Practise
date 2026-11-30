"""MA正常终片入口：样本级混音、字幕、完整音频封装与技术测量。"""
import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import subprocess
import wave
import numpy as np


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def encode(spec_path, output_dir):
    spec_path, out = Path(spec_path), Path(output_dir)
    spec = json.loads(spec_path.read_text())
    if spec["contract_version"] != "a2v.final-encode/1":
        raise ValueError("需a2v.final-encode/1")
    out.mkdir(parents=True, exist_ok=False)
    commands = []

    def run(name, cmd):
        log = out / (name + ".log")
        with log.open("w") as s:
            result = subprocess.run([str(x) for x in cmd], stdout=s, stderr=subprocess.STDOUT)
        commands.append({"command": [str(x) for x in cmd], "exit_code": result.returncode, "log": str(log)})
        if result.returncode:
            raise RuntimeError(f"exit_code={result.returncode}; full_log={log}")
        return log

    def probe(name, path):
        return json.loads(run(name, ["ffprobe", "-v", "error", "-count_frames", "-show_streams",
                                   "-show_format", "-of", "json", path]).read_text())

    base = Path(spec["base_video"])
    if sha(base) != spec["base_sha256"]:
        raise ValueError("终片底片hash不符")
    canvas = spec["canvas"]
    count, width, height, fps = canvas["count"], canvas["width"], canvas["height"], Fraction(canvas["fps"])
    duration = Fraction(count) / fps
    samples_exact = duration * 48000
    if samples_exact.denominator != 1:
        raise ValueError("终片时长须在48k采样边界，制作计划先对齐")
    sample_count = int(samples_exact)
    before = probe("base-probe", base)
    video = next(s for s in before["streams"] if s["codec_type"] == "video")
    if (int(video["nb_read_frames"]) != count or Fraction(video["avg_frame_rate"]) != fps
            or (video["width"], video["height"]) != (width, height)):
        raise ValueError("终片底片真实规格不符")
    inputs = ["ffmpeg", "-nostdin", "-v", "error", "-i", base]
    filters, audio_labels, placements, stem_labels = [], [], [], []
    input_index = 0
    silent = spec.get("audio_policy") == "user_silent"
    if silent:
        evidence_path = Path(spec["silence_authorization_path"])
        evidence = json.loads(evidence_path.read_text())
        from audio_source_verification import verify_sources
        verify_sources(evidence_path, "user_silent", np.zeros(1), duration, out, run, sha, [])
        if (sha(evidence_path) != spec["silence_authorization_sha256"] or spec["keep_base_audio"]
                or spec.get("audio_map_path") or spec.get("sfx_map_path")):
            raise ValueError("用户静音须当前授权映射且关闭全部源声音")
        filters.append(f"anullsrc=r=48000:cl=mono,atrim=end_sample={sample_count}[silent]")
        audio_labels.append("[silent]")
    if spec["keep_base_audio"]:
        if not any(s["codec_type"] == "audio" for s in before["streams"]):
            raise ValueError("keep_base_audio要求真实底片音轨")
        gain = float(spec.get("base_gain_db", 0))
        if not math.isfinite(gain):
            raise ValueError("底片音量必须为有限dB")
        filters.append(f"[0:a:0]asetpts=PTS-STARTPTS,aresample=48000,volume={gain}dB,"
                       f"apad,atrim=end_sample={sample_count}[bed]")
        audio_labels.append("[bed]")
    map_path = spec.get("audio_map_path")
    map_sha = None
    if map_path is not None:
        map_path = Path(map_path)
        map_sha = sha(map_path)
        if map_sha != spec["audio_map_sha256"]:
            raise ValueError("音频映射hash不符")
        amap = json.loads(map_path.read_text())
        for n, event in enumerate(amap["events"], 1):
            source = Path(event["asset_path"])
            if sha(source) != event["asset_sha256"]:
                raise ValueError("旁白音频hash不符")
            if Fraction(event.get("rate", "1/1")) != 1:
                raise ValueError("正常终片入口要求已登记的原速声段")
            start, end = event["source_samples"]["start"], event["source_samples"]["end"]
            source_rate = event["source_sample_rate"]
            target = Fraction(event["target_start_exact_s"])
            if not 0 <= start < end or source_rate <= 0 or target < 0 or target + Fraction(end-start, source_rate) > duration:
                raise ValueError("真实声段须完整落在终片时间线")
            with wave.open(str(source), "rb") as source_wav:
                if source_wav.getframerate() != source_rate or end > source_wav.getnframes():
                    raise ValueError("旁白源样本窗或采样率与实际WAV不符")
            inputs += ["-i", source]
            input_index += 1
            offset = round(target * 48000)
            gain = float(event.get("gain_db", 0))
            if not math.isfinite(gain):
                raise ValueError("旁白音量必须为有限dB")
            filters.append(f"[{input_index}:a:0]atrim=start_sample={start}:end_sample={end},"
                           f"asetpts=PTS-STARTPTS,aresample=48000,volume={gain}dB,"
                           f"adelay={offset}S:all=1,apad,atrim=end_sample={sample_count}[voice{n}]")
            audio_labels.append(f"[voice{n}]")
            placements.append({"event_id": event["event_id"], "role": "speech",
                               "map_path": str(map_path), "map_sha256": map_sha, "asset_path": str(source),
                               "asset_sha256": sha(source), "source_samples": event["source_samples"],
                               "target_start_sample_48000": offset, "gain_db": gain})
    sfx_path, sfx_sha = spec.get("sfx_map_path"), None
    if sfx_path is not None:
        sfx_path = Path(sfx_path)
        sfx_sha = sha(sfx_path)
        if sfx_sha != spec["sfx_map_sha256"]:
            raise ValueError("音效映射hash不符")
        smap = json.loads(sfx_path.read_text())
        if (smap["contract_version"] != "a2v.sfx-map/1" or smap["technical_status"] != "pass"
                or Fraction(smap["canvas"]["fps"]) != fps or smap["canvas"]["count"] != count):
            raise ValueError("音效映射合同/当前帧时钟不符")
        if sha(smap["spec_path"]) != smap["spec_sha256"] or sha(smap["renderer_path"]) != smap["renderer_sha256"]:
            raise ValueError("音效设计或生成入口字节改变")
        if not smap["events"] or len({e["event_id"] for e in smap["events"]}) != len(smap["events"]):
            raise ValueError("音效事件须非空且唯一")
        for n, event in enumerate(smap["events"], 1):
            source = Path(event["asset_path"])
            if event["role"] != "sfx" or event["rate"] != "1/1" or sha(source) != event["asset_sha256"]:
                raise ValueError("音效角色/原速/hash不符")
            start, end = event["source_samples"]["start"], event["source_samples"]["end"]
            target = Fraction(event["target_start_exact_s"])
            if (event["source_sample_rate"] != 48000 or start != 0
                    or target < 0 or (target * 48000).denominator != 1
                    or target + Fraction(end, 48000) > duration
                    or target + Fraction(event["anchor_sample"], 48000) != Fraction(event["cue_frame"]) / fps):
                raise ValueError("音效完整样本窗或动作锚点不符")
            with wave.open(str(source), "rb") as wav:
                if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth(), wav.getnframes()) != (48000, 1, 2, end):
                    raise ValueError("音效实际WAV规格与完整范围不符")
            gain, pan = float(event["gain_db"]), float(event["pan"])
            if not math.isfinite(gain) or not math.isfinite(pan) or not -1 <= pan <= 1:
                raise ValueError("音效增益/声像须有限且合法")
            left, right = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
            inputs += ["-i", source]
            input_index += 1
            offset = int(target * 48000)
            filters.append(f"[{input_index}:a:0]asetpts=PTS-STARTPTS,volume={gain}dB,"
                           f"pan=stereo|c0={left:.12f}*c0|c1={right:.12f}*c0,"
                           f"adelay={offset}S:all=1,apad,atrim=end_sample={sample_count},"
                           f"asplit=2[sfx{n}][stem{n}]")
            audio_labels.append(f"[sfx{n}]")
            stem_labels.append(f"[stem{n}]")
            placements.append({"event_id": event["event_id"], "sfx_id": event["sfx_id"], "role": "sfx",
                               "map_path": str(sfx_path), "map_sha256": sfx_sha, "asset_path": str(source),
                               "asset_sha256": sha(source), "source_samples": event["source_samples"],
                               "target_start_sample_48000": offset, "cue_frame": event["cue_frame"],
                               "anchor_sample": event["anchor_sample"], "gain_db": gain, "pan": pan})
    if not audio_labels:
        raise ValueError("有声终片须有真实底片音轨、语音或音效事件")
    master_gain = float(spec.get("master_gain_db", 0))
    if not math.isfinite(master_gain):
        raise ValueError("主轨增益必须有限")
    filters.append("".join(audio_labels) +
                   f"amix=inputs={len(audio_labels)}:duration=longest:normalize=0,"
                   f"volume={master_gain}dB,apad,atrim=end_sample={sample_count},asetpts=PTS-STARTPTS[audio]")
    stem = out / "sfx-stem.wav" if stem_labels else None
    stem_output = []
    if stem is not None:
        filters.append("".join(stem_labels) + f"amix=inputs={len(stem_labels)}:normalize=0,"
                       f"apad,atrim=end_sample={sample_count},asetpts=PTS-STARTPTS[stem]")
        stem_output = ["-map", "[stem]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", stem]
    raw_master = out / "audio-master.f32"
    master = out / "audio-master.wav"
    run("mix", inputs + ["-filter_complex_threads", "1", "-filter_complex", ";".join(filters),
                         "-map", "[audio]", "-ar", "48000", "-ac", "2", "-f", "f32le", raw_master] + stem_output)
    floating = np.fromfile(raw_master, dtype="<f4")
    if floating.size != sample_count * 2 or not np.all(np.isfinite(floating)):
        raise ValueError("主轨浮点样本数或有限性不符")
    peak = float(np.max(np.abs(floating)))
    if peak >= 1:
        raise ValueError(f"主轨削波风险：peak={peak}；显式订正声段/主轨增益为新版本，不静默限幅")
    run("master-pcm", ["ffmpeg", "-nostdin", "-v", "error", "-f", "f32le", "-ar", "48000",
                       "-ac", "2", "-i", raw_master, "-c:a", "pcm_s16le", master])
    with wave.open(str(master), "rb") as wav:
        measured_samples, measured_rate = wav.getnframes(), wav.getframerate()
    if measured_samples != sample_count or measured_rate != 48000:
        raise ValueError("音频主轨真实样本数与整片不符")
    visual = f"trim=end_frame={count},setpts=PTS-STARTPTS"
    subtitles = spec.get("subtitles")
    subtitle_source = None
    if subtitles is not None:
        ass, fonts = Path(subtitles["ass_path"]), Path(subtitles["font_dir"])
        if sha(ass) != subtitles["ass_sha256"] or not fonts.is_dir():
            raise ValueError("字幕文件hash或真实字体目录不符")

        def escape(path):
            return str(path).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")

        visual += f",ass=filename='{escape(ass)}':fontsdir='{escape(fonts)}'"
        subtitle_source = {"ass_path": str(ass), "ass_sha256": sha(ass), "font_dir": str(fonts)}
    visual += ",format=yuv420p"
    final = out / "draft.mp4"
    # 视频在filter中精确裁帧；封装不使用-frames:v，以免视频计数提前终止音频写出。
    run("encode", ["ffmpeg", "-nostdin", "-v", "error", "-i", base, "-i", master,
                   "-filter_complex_threads", "1", "-filter_complex", f"[0:v]{visual}[video]",
                   "-map", "[video]", "-map", "1:a:0", "-r", str(fps),
                   "-c:v", "libx264", "-crf", str(spec.get("crf", 18)), "-pix_fmt", "yuv420p",
                   "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                   "-t", f"{float(duration):.12f}", "-movflags", "+faststart", final])
    after = probe("final-probe", final)
    v = next(s for s in after["streams"] if s["codec_type"] == "video")
    audio = [s for s in after["streams"] if s["codec_type"] == "audio"]
    if (int(v["nb_read_frames"]) != count or Fraction(v["avg_frame_rate"]) != fps
            or (v["width"], v["height"]) != (width, height) or len(audio) != 1):
        raise ValueError("终片真实规格/流数量不符")
    audio_duration = Fraction(audio[0]["duration"])
    if abs(audio_duration-duration) > Fraction(1, 48000):
        raise ValueError("封装后音轨未覆盖整片，不改变验证阈值")
    run("decode", ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", final, "-f", "null", "-"])
    result = {"contract_version": "a2v.final-result/1", "output": str(final.resolve()),
              "sha256": sha(final), "spec_path": str(spec_path), "spec_sha256": sha(spec_path),
              "base_video": str(base), "base_sha256": sha(base), "canvas": canvas,
              "audio_master_path": str(master), "audio_master_sha256": sha(master),
              "audio_master_samples_48000": measured_samples,
              "video_duration_exact_s": str(duration), "audio_stream_duration_exact_s": str(audio_duration),
              "audio_map_path": str(map_path) if map_path else None, "audio_map_sha256": map_sha,
              "sfx_map_path": str(sfx_path) if sfx_path else None, "sfx_map_sha256": sfx_sha,
              "sfx_stem_path": str(stem) if stem else None, "sfx_stem_sha256": sha(stem) if stem else None,
              "audio_float_master_path": str(raw_master), "audio_float_master_sha256": sha(raw_master),
              "audio_float_peak": peak, "master_gain_db": master_gain,
              "audio_placements": placements, "subtitles": subtitle_source,
              "encoder_path": str(Path(__file__).resolve()), "encoder_sha256": sha(__file__),
              "delivery_state": "draft",
              "code2video_pass": {
                  "contract_version": "a2v.code2video-final-pass/1", "status": "pass",
                  "implementation": "ffmpeg_frame_pipeline",
                  "input_video": str(base), "input_sha256": sha(base),
                  "output_video": str(final.resolve()), "output_sha256": sha(final),
                  "operations": ["exact_frame_timeline", "frame_rate_and_pixel_format",
                                 "sample_level_audio_mix"] + (["subtitle_burnin"] if subtitles else []),
                  "scope": "本次正常入口真实逐帧处理与样本混音/完整封装；不代表视觉审美或语音核听",
              },
              "commands": commands, "technical_status": "pass", "visual_review": "not_requested",
              "scope": "音画规格/样本/封装/解码；主声混入另消费最终核验"}
    (out / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--spec", type=Path, required=True)
    p.add_argument("--output-dir", type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(encode(a.spec, a.output_dir), ensure_ascii=False))


if __name__ == "__main__":
    main()
