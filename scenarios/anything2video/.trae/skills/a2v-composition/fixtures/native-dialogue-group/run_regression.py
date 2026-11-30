"""显式MA回归：使用真实多句原生视频和明确逐句窗核清退、原声与line来源。"""
import argparse
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

p = argparse.ArgumentParser()
p.add_argument("--video-result", type=Path, required=True)
p.add_argument("--cue-windows", type=Path, required=True, help="当前逐句显示窗JSON数组；不自动均分原声")
p.add_argument("--work-dir", type=Path, required=True)
p.add_argument("--line", action="append",
               help="本次真实生成请求的line_id=逐字原句；按请求顺序重复传入")
a = p.parse_args()
video_result = a.video_result.resolve(strict=True)
result = json.loads(video_result.read_text())
dialogue = result["normalized_job"]["dialogue"]
expected = ([tuple(line.split("=", 1)) for line in a.line] if a.line
            else [("give", "给你。"), ("receive", "我收好了。")])
if (len(expected) < 2 or any(len(line) != 2 or not all(line) for line in expected)
        or len({line[0] for line in expected}) != len(expected)):
    raise ValueError("回归原句需至少两条、非空原文和唯一line_id")
if [(line["line_id"], line["text"]) for line in dialogue] != expected:
    raise ValueError("回归须与本次明确的真实生成原句及顺序一致")
if (result["contract_version"] != "a2v.video/1"
        or result["normalized_job"]["implementation"] != "seedance_genvideo"
        or result["example_only"] or not result["actual_call"]):
    raise ValueError("不能用未执行示例或无实际调用视频")
if any(text not in result["prompt"] for _, text in expected):
    raise ValueError("回归原句须保留在真实生成prompt中")
expected_ids = [line_id for line_id, _ in expected]
windows = json.loads(a.cue_windows.read_text())
source = result["source"]
video = Path(source["path"]).resolve(strict=True)
digest = hashlib.sha256(video.read_bytes()).hexdigest()
if digest != source["sha256"] or Fraction(str(source["measurements"]["duration"])) < 8:
    raise ValueError("实际原生源hash或时长不符")
task = a.work_dir
task.mkdir(parents=True, exist_ok=False)
spec_path = task / "native-export.v001.json"
spec = {
    "contract_version": "a2v.native-subtitles-input/2",
    "video_result_path": str(video_result),
    "video_result_sha256": hashlib.sha256(video_result.read_bytes()).hexdigest(),
    "source_start_exact_s": "0", "source_end_exact_s": "8",
    "target_start_frame": 0, "fps": "60/1",
    "cue_windows": windows,
}
spec_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n")
script = Path(__file__).resolve().parents[2] / "scripts/export_native_subtitles.py"
command = [
    sys.executable, str(script), "--spec", str(spec_path), "--output-dir", str(task),
    "--version", "v001", "--width", "1920", "--height", "1080",
    "--font-file", str(Path(os.environ["A2V_FONT_DIR"]) / "NotoSansCJKsc-Regular.otf"),
    "--font-family", "Noto Sans CJK SC", "--font-size", "54",
    "--margin-lr", "160", "--margin-v", "90",
]
completed = subprocess.run(command, capture_output=True, text=True)
(task / "export.stdout.log").write_text(completed.stdout)
(task / "export.stderr.log").write_text(completed.stderr)
if completed.returncode:
    raise RuntimeError(f"exit_code={completed.returncode}; full logs at {task}")
reply = json.loads(completed.stdout)
captions = json.loads(Path(reply["maps"]["caption"]).read_text())
audio = json.loads(Path(reply["maps"]["audio"]).read_text())
native = json.loads(Path(audio["native_speech_result"]).read_text())
cues = captions["cues"]
if [cue["line_ids"] for cue in cues] != [[line_id] for line_id in expected_ids]:
    raise ValueError("每句须有独立cue并保原顺序")
if ([cue["text"] for cue in cues] != [text for _, text in expected]
        or any(cue["content_status"] != "pending" for cue in cues)):
    raise ValueError("原文或未核内容状态被改变")
if any(cue["timing_scope"] not in {"explicit_planned_local_window", "explicit_observed_local_window"} for cue in cues):
    raise ValueError("不能把整段活动窗冒称逐句时戳")
if any(Fraction(cue["global_exact_s"]["start"]) != Fraction(window["source_start_exact_s"])
       or Fraction(cue["global_exact_s"]["end"]) != Fraction(window["source_end_exact_s"])
       for cue, window in zip(cues, windows)):
    raise ValueError("逐句显示/清退没有按明确窗口执行")
if len(audio["events"]) != 1 or audio["events"][0]["line_ids"] != expected_ids:
    raise ValueError("原声须只映射一次且保两句来源")
if [line["line_id"] for line in native["normalized_job"]["lines"]] != expected_ids:
    raise ValueError("正常化丢了原句ID")
checks = {
    "actual_video_source_hash": True, "two_original_lines_retained": True,
    "original_lines_present_in_generation_prompt": True,
    "per_line_caption_and_clear": True, "one_audio_event": True,
    "content_pending_retained": True, "sentence_timestamps_not_claimed": True,
    "exact_8_second_source_sample_window": native["units"][0]["source_samples"]["end"] == 384000,
}
if not all(checks.values()):
    raise ValueError("源样本窗不完整")
report = {
    "status": "pass", "execution_location": "MA", "checks": checks,
    "actual_source_video": str(video), "actual_source_sha256": digest,
    "expected_original_lines": [{"line_id": line_id, "text": text}
                                for line_id, text in expected],
    "actual_video_result": str(video_result), "export_spec": str(spec_path),
    "export_receipt": reply, "command": command, "exit_code": completed.returncode,
    "audio_listening_status": "pending", "production_advertisements_created": 0,
    "scope": "多句局部窗与清退/line来源/一次连续原声映射，不是发音、自然度或实测句级同步验收",
}
path = task / "native-group-regression-report.json"
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({"report_path": str(path), **report}, ensure_ascii=False))
