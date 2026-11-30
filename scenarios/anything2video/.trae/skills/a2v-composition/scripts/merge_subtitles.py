"""合并已导出的真实字幕，保声源映射、样式与未核状态，不改时间或声音。"""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def merge(args):
    if not args.caption_map or not re.fullmatch(r"v[0-9]{3,}", args.version):
        raise ValueError("需非空字幕映射与vNNN版本")
    out = Path(args.output_dir).resolve()
    srt = out / f"subtitles/combined.{args.version}.srt"
    ass = out / f"subtitles/combined.{args.version}.ass"
    report_path = out / f"source/maps/caption-map.combined.{args.version}.json"
    if any(path.exists() for path in (srt, ass, report_path)):
        raise ValueError("合并版本已存在，保旧版本并选择新版本")
    sources, cues, styles, events, excluded = [], [], [], [], []
    seen, info, fps = set(), None, None
    style_format = event_format = None
    for index, raw in enumerate(args.caption_map):
        path = Path(raw).resolve(strict=True)
        if path in seen:
            raise ValueError("同一字幕映射不能重复消费")
        seen.add(path)
        data = json.loads(path.read_text())
        narration = data.get("source_role") == "narration" or "narration_result" in data
        if narration and not getattr(args, "include_narration", False):
            excluded.append({"path": str(path), "sha256": sha(path),
                             "reason": "narration_captions_default_none"})
            continue
        if not data.get("cues"):
            raise ValueError("字幕映射需非空实际cues")
        current_fps = Fraction(data["fps"])
        if fps is not None and current_fps != fps:
            raise ValueError("字幕目标fps不一致")
        fps = current_fps
        source = data["subtitles"]
        for suffix in ("srt", "ass"):
            if sha(source[suffix]) != source[suffix + "_sha256"]:
                raise ValueError("源字幕字节与当前映射不符")
        text = Path(source["ass"]).read_text()
        parts = re.split(r"^\[V4\+ Styles\]\s*$|^\[Events\]\s*$", text, flags=re.M)
        if len(parts) != 3:
            raise ValueError("需导出入口的完整ASS章节")
        current_info = parts[0].strip()
        if info is not None and info != current_info:
            raise ValueError("字幕画幅与ASS布局信息不一致")
        info = current_info
        prefix = f"source{index}_"
        current_styles = set()
        for line in parts[1].splitlines():
            if line.startswith("Format:"):
                if style_format is not None and line != style_format:
                    raise ValueError("ASS样式字段不一致")
                style_format = line
            elif line.startswith("Style: "):
                fields = line[7:].split(",")
                current_styles.add(fields[0])
                fields[0] = prefix + fields[0]
                styles.append("Style: " + ",".join(fields))
        current_events = []
        for line in parts[2].splitlines():
            if line.startswith("Format:"):
                if event_format is not None and line != event_format:
                    raise ValueError("ASS事件字段不一致")
                event_format = line
            elif line.startswith("Dialogue: "):
                fields = line[10:].split(",", 9)
                if len(fields) != 10 or fields[3] not in current_styles:
                    raise ValueError("ASS事件或样式缺失")
                fields[3] = prefix + fields[3]
                current_events.append("Dialogue: " + ",".join(fields))
        if not current_styles or len(current_events) != len(data["cues"]):
            raise ValueError("源ASS事件未覆盖当前字幕cues")
        for cue, event in zip(data["cues"], current_events):
            lo, hi = (Fraction(cue["global_exact_s"][key]) for key in ("start", "end"))
            if not 0 <= lo < hi:
                raise ValueError("源字幕范围无效")
            item = dict(cue, source_caption_map=str(path), source_index=index)
            cues.append(item)
            events.append((lo, index, len(events), event))
        sources.append({"path": str(path), "sha256": sha(path),
                        "subtitles": source, "fps": data["fps"]})
    if not cues and excluded:
        report = {"contract_version": "a2v.combined-captions/1", "version": args.version,
                  "caption_policy": "none", "cues": [], "sources": [], "excluded": excluded,
                  "subtitles": None}
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        reply = {"status": "complete", "caption_policy": "none", "caption_map": str(report_path),
                 "ass": None, "srt": None}
        print(json.dumps(reply, ensure_ascii=False))
        return reply
    if style_format is None or event_format is None:
        raise ValueError("ASS格式缺失")
    cues.sort(key=lambda cue: (Fraction(cue["global_exact_s"]["start"]), cue["source_index"]))
    events.sort(key=lambda row: row[:3])
    srt_text = "\n".join(
        f"{index}\n{cue['srt']['start']} --> {cue['srt']['end']}\n{cue['text']}\n"
        for index, cue in enumerate(cues, 1))
    ass_text = (info + "\n\n[V4+ Styles]\n" + style_format + "\n"
                + "\n".join(styles) + "\n\n[Events]\n" + event_format + "\n"
                + "\n".join(row[3] for row in events) + "\n")
    report = {"contract_version": "a2v.combined-captions/1", "version": args.version,
              "fps": str(fps), "sources": sources, "cues": cues, "excluded": excluded,
              "subtitles": {"srt": str(srt), "ass": str(ass),
                            "srt_sha256": hashlib.sha256(srt_text.encode()).hexdigest(),
                            "ass_sha256": hashlib.sha256(ass_text.encode()).hexdigest()},
              "scope": "只合并源字幕；保每cue内容状态与时间范围，不生成或混合声音"}
    report_text = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    for path in (srt, ass, report_path):
        path.parent.mkdir(parents=True, exist_ok=True)
    srt.write_text(srt_text, encoding="utf-8")
    ass.write_text(ass_text, encoding="utf-8")
    report_path.write_text(report_text, encoding="utf-8")
    reply = {"status": "complete", "srt": str(srt), "ass": str(ass),
             "caption_map": str(report_path), "cues": len(cues), "sources": len(sources)}
    print(json.dumps(reply, ensure_ascii=False))
    return reply


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--caption-map", action="append", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--include-narration", action="store_true",
                        help="仅在本次明确要求旁白字幕时启用")
    merge(parser.parse_args())
