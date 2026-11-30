#!/usr/bin/env python3
"""从真实旁白句界或原生音频活动窗导出字幕/映射，不生成或混合声音。"""
import argparse
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import wave


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def retain_font(font, font_copy):
    """字体已是归档目标或同一文件时直接保留；其他来源正常复制。"""
    font, font_copy = Path(font), Path(font_copy)
    font_copy.parent.mkdir(parents=True, exist_ok=True)
    if not font_copy.exists() or not font.samefile(font_copy):
        shutil.copy2(font, font_copy)
    if sha(font) != sha(font_copy):
        raise ValueError("字幕字体归档字节与实际源不一致")


def integer(value, name):
    if type(value) is not int:
        raise ValueError(name + "须为整数")
    return value


def timestamp(value, units, separator):
    ticks = math.floor(value * units + Fraction(1, 2))
    hours, ticks = divmod(ticks, 3600 * units)
    minutes, ticks = divmod(ticks, 60 * units)
    seconds, ticks = divmod(ticks, units)
    if units == 1000:
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}{separator}{ticks:03d}"
    return f"{hours}:{minutes:02d}:{seconds:02d}{separator}{ticks:02d}"


def export(args):
    result_path = Path(args.result).resolve()
    result = json.loads(result_path.read_text())
    native = result.get("contract_version") == "a2v.native-speech/1"
    if result.get("contract_version") not in ("a2v.narration/1", "a2v.native-speech/1") or not result.get("units"):
        raise ValueError("需真实旁白或原生声音结果和非空units")
    if not re.fullmatch(r"v[0-9]{3,}", args.version):
        raise ValueError("版本须为vNNN")
    out = Path(args.output_dir).resolve()
    maps = out / "source/maps"
    role = "native-dialogue" if native else "narration"
    stem = f"{role}.{args.version}"
    srt_path, ass_path = out / f"subtitles/{stem}.srt", out / f"subtitles/{stem}.ass"
    paths = {"audio": maps / f"audio-map.{stem}.json",
             "caption": maps / f"caption-map.{stem}.json",
             "font": out / f"source/evidence/subtitles/fonts.{stem}.json"}
    if any(p.exists() for p in [srt_path, ass_path, *paths.values()]):
        raise ValueError("本输出已有同声源角色同版本文件；保旧版本，使用新版本或新输出根")
    job = result["normalized_job"]
    if not native and result["provider"].get("resource_id") != "seed-tts-2.0":
        raise ValueError("代码旁白只消费豆包语音合成2.0实际结果")
    if native and result["provider"].get("model_id") != "doubao-seedance-2-5":
        raise ValueError("人物声音只消费Seedance2.5原生音轨")
    fps = Fraction(job["fps"])
    if fps <= 0 or args.width <= 0 or args.height <= 0 or args.font_size <= 0:
        raise ValueError("fps、画幅及字号须为正")
    lines = {line["line_id"]: line for line in job["lines"]}
    show_captions = native or getattr(args, "caption_policy", "none") == "speech"
    cues, audio_events = [], []
    for unit in result["units"]:
        if not native and (unit["content_check"]["status"] != "confirmed" or unit["alignment"]["status"] != "confirmed"):
            raise ValueError("当前声音内容或真实句界尚未confirmed")
        if native and (unit["content_check"]["status"] != "pending" or unit["alignment"]["status"] != "measured"):
            raise ValueError("本原生入口只登记实测活动窗，内容须保持pending")
        asset = unit["asset"]
        audio = Path(asset["path"])
        if not audio.is_file() or sha(audio) != asset["sha256"]:
            raise ValueError("真实asset.path文件缺失或字节已改变")
        source = unit["source_samples"]
        rate = integer(source["sample_rate"], "sample_rate")
        start = integer(source["start"], "source.start")
        end = integer(source["end"], "source.end")
        target_frame = integer(unit["target_placement"]["start_frame"], "target.start_frame")
        if unit["target_placement"]["fps"] != job["fps"] or not 0 <= start < end or rate <= 0:
            raise ValueError("样本范围或target时基不符")
        with wave.open(str(audio), "rb") as wav:
            if wav.getframerate() != rate or wav.getnframes() < end:
                raise ValueError("源样本范围与真实WAV不符")
        base = Fraction(target_frame, 1) / fps
        event_id = "a_" + unit["unit_id"]
        audio_events.append({
            "event_id": event_id, "role": "native_dialogue" if native else "narration", "line_ids": unit["line_ids"],
            "asset_id": asset["asset_id"], "asset_path": str(audio), "asset_sha256": asset["sha256"],
            "stream_index": 0, "source_sample_rate": rate,
            "source_samples": {"start": start, "end": end},
            "target_start_frame": target_frame, "target_start_s": float(base),
            "target_start_exact_s": str(base), "rate": "1/1", "gain_db": 0,
            "content_evidence_ref": unit["content_check"]["evidence_ref"],
            "alignment_evidence_ref": unit["alignment"]["evidence_ref"]
        })
        for segment in unit["alignment"]["segments"]:
            if not show_captions:
                continue
            grouped = native and segment.get("caption_policy") == "group_block"
            cue_lines = segment["line_ids"] if grouped else [segment["line_id"]]
            if (not cue_lines or len(set(cue_lines)) != len(cue_lines)
                    or any(lid not in lines or lid not in unit["line_ids"] for lid in cue_lines)):
                raise ValueError("句界错绑line")
            line_id = cue_lines[0]
            span = segment["source_samples"]
            ss, se = integer(span["start"], "speech.start"), integer(span["end"], "speech.end")
            if span.get("sample_rate", rate) != rate or not start <= ss < se <= end:
                raise ValueError("句界样本越界或采样率不符")
            global_start = base + Fraction(ss - start, rate)
            global_end = base + Fraction(se - start, rate)
            if grouped:
                text = "\n".join(lines[lid]["display_text"] for lid in cue_lines)
            else:
                line = lines[line_id]
                text_range = segment["text_range"]
                whole_range = line["submitted_text_range"]
                lo = integer(text_range["start"], "text.start") - whole_range["start"]
                hi = integer(text_range["end"], "text.end") - whole_range["start"]
                if not 0 <= lo < hi <= len(line["display_text"]):
                    raise ValueError("句界文字跨度越界")
                text = line["display_text"][lo:hi]
            cues.append({
                "cue_id": f"c_{unit['unit_id']}_{len(cues) + 1}", "line_id": line_id,
                "line_ids": cue_lines,
                "asset_id": asset["asset_id"], "audio_event_id": event_id, "text": text,
                "source_role": "native_dialogue" if native else "narration",
                "content_status": unit["content_check"]["status"],
                "text_origin": "generation_request_not_transcript" if native else "tts_service_text",
                "timing_scope": ("explicit_" + segment.get("timing_status", "unverified") + "_local_window" if native
                                 else "service_sentence_timestamps"),
                "source_samples": {"start": ss, "end": se, "sample_rate": rate},
                "global_s": {"start": float(global_start), "end": float(global_end)},
                "global_exact_s": {"start": str(global_start), "end": str(global_end)},
                "target_frames": {"start": math.ceil(global_start * fps), "end": math.ceil(global_end * fps)},
                "srt": {"start": timestamp(global_start, 1000, ","), "end": timestamp(global_end, 1000, ",")},
                "ass": {"start": timestamp(global_start, 100, "."), "end": timestamp(global_end, 100, ".")},
                "rounding": "非负时间half-up；SRT毫秒，ASS百分秒；帧为首个进入/退出边界"
            })
    if show_captions and (not cues or {lid for cue in cues for lid in cue["line_ids"]} != set(lines)):
        raise ValueError("真实句界未覆盖当前旁白lines")
    if not show_captions:
        generated = datetime.now(timezone.utc).isoformat()
        audio_map = {"generated_at": generated, "fps": job["fps"],
                     "mix_sample_rate": args.mix_sample_rate, "narration_result": str(result_path),
                     "narration_result_sha256": sha(result_path), "events": audio_events}
        caption_map = {"generated_at": generated, "fps": job["fps"], "source_role": "narration",
                       "narration_result": str(result_path), "narration_result_sha256": sha(result_path),
                       "caption_policy": "none", "cues": [], "subtitles": None}
        for path, value in ((paths["audio"], audio_map), (paths["caption"], caption_map)):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
        print(json.dumps({"status": "complete", "role": role, "caption_policy": "none",
                          "maps": {"audio": str(paths["audio"]), "caption": str(paths["caption"])},
                          "srt": None, "ass": None, "cues": 0}, ensure_ascii=False))
        return
    cues.sort(key=lambda c: (Fraction(c["global_exact_s"]["start"]), c["cue_id"]))
    font = Path(args.font_file).resolve()
    if not font.is_file():
        raise ValueError("实际字体文件不存在")
    from fontTools.ttLib import TTCollection, TTFont
    if font.suffix.lower() in (".ttc", ".otc"):
        collection = TTCollection(str(font))
        faces = collection.fonts
    else:
        collection = None
        faces = [TTFont(str(font))]
    face = None
    for candidate in faces:
        names = {n.toUnicode() for n in candidate["name"].names if n.nameID in (1, 16)}
        if args.font_family in names:
            face = candidate
            break
    if face is None:
        raise ValueError("指定family不在真实字体文件")
    weight = int(face["OS/2"].usWeightClass)
    ass_bold = -1 if weight >= 700 else 0
    cmap = face.getBestCmap() or {}
    missing = sorted({char for c in cues for char in c["text"] if not char.isspace() and ord(char) not in cmap})
    if collection:
        collection.close()
    else:
        faces[0].close()
    if missing:
        raise ValueError("真实字体缺字：" + "".join(missing))
    srt = "\n".join(f"{i}\n{c['srt']['start']} --> {c['srt']['end']}\n{c['text']}\n"
                    for i, c in enumerate(cues, 1))
    header = (
        "[Script Info]\nScriptType: v4.00+\n"
        f"PlayResX: {args.width}\nPlayResY: {args.height}\nWrapStyle: 0\nScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Default,{args.font_family},{args.font_size},&H00FFFFFF,&H000000FF,&H00101010,&H64000000,{ass_bold},0,0,0,100,100,0,0,1,3,0,2,{args.margin_lr},{args.margin_lr},{args.margin_v},1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    ass_lines = []
    for cue in cues:
        text = cue["text"].replace("{", r"\{").replace("}", r"\}").replace("\n", r"\N")
        ass_lines.append(f"Dialogue: 0,{cue['ass']['start']},{cue['ass']['end']},Default,,0,0,0,,{text}")
    ass = header + "\n".join(ass_lines) + "\n"
    generated = datetime.now(timezone.utc).isoformat()
    font_copy = out / "source/fonts" / font.name
    payloads = {
        paths["audio"]: {"generated_at": generated, "fps": job["fps"], "mix_sample_rate": args.mix_sample_rate,
                         ("native_speech_result" if native else "narration_result"): str(result_path),
                         ("native_speech_result_sha256" if native else "narration_result_sha256"): sha(result_path),
                         "events": audio_events},
        paths["caption"]: {"generated_at": generated, "fps": job["fps"],
                           "source_role": "native_dialogue" if native else "narration",
                           "caption_policy": "speech",
                           ("native_speech_result" if native else "narration_result"): str(result_path),
                           ("native_speech_result_sha256" if native else "narration_result_sha256"): sha(result_path),
                           "subtitles": {"srt": str(srt_path), "srt_sha256": hashlib.sha256(srt.encode()).hexdigest(),
                                         "ass": str(ass_path), "ass_sha256": hashlib.sha256(ass.encode()).hexdigest()},
                           "cues": cues},
        paths["font"]: {"generated_at": generated, "original_path": str(font), "path": str(font_copy),
                        "family": args.font_family, "weight": weight, "ass_bold": ass_bold,
                        "sha256": sha(font), "glyph_coverage": "pass",
                        "license": args.font_license, "used_by": str(ass_path)}
    }
    # 在写任何产物前序列化全部映射：内部Fraction不进入JSON；秒值float，精确秒值另为字符串。
    texts = {p: json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
             for p, data in payloads.items()}
    for path in [srt_path, ass_path, font_copy, *paths.values()]:
        path.parent.mkdir(parents=True, exist_ok=True)
    retain_font(font, font_copy)
    srt_path.write_text(srt, encoding="utf-8")
    ass_path.write_text(ass, encoding="utf-8")
    for path, text in texts.items():
        path.write_text(text, encoding="utf-8")
    print(json.dumps({"status": "complete", "role": role, "version": args.version,
                      "srt": str(srt_path), "ass": str(ass_path),
                      "font_path": str(font_copy), "font_report_path": str(paths["font"]),
                      "maps": {k: str(v) for k, v in paths.items()}, "cues": len(cues),
                      "sampled_at": generated}, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--result", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--width", type=int, required=True)
    parser.add_argument("--height", type=int, required=True)
    parser.add_argument("--font-file", required=True)
    parser.add_argument("--font-family", required=True)
    parser.add_argument("--font-license", default="/usr/share/doc/fonts-noto-cjk/copyright")
    parser.add_argument("--font-size", type=int, required=True)
    parser.add_argument("--margin-lr", type=int, default=90)
    parser.add_argument("--margin-v", type=int, default=110)
    parser.add_argument("--mix-sample-rate", type=int, default=48000)
    parser.add_argument("--caption-policy", choices=["none", "speech"], default="none",
                        help="旁白默认只交声音映射；本次明确要求字幕才选speech")
    export(parser.parse_args())
