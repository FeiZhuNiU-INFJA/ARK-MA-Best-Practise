"""显式MA集成回归：人工测试信号，不调用TTS/GenVideo，不算真实语音或广告。"""
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import sys
import wave

task = Path("/mnt/session/storage/tasks/subtitle-coexistence-regression104")
task.mkdir(parents=True, exist_ok=False)
scripts = Path(__file__).resolve().parents[2] / "scripts"
font = Path(os.environ["A2V_FONT_DIR"]) / "NotoSansCJKsc-Regular.otf"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    return path


def run(name, command, expected=0):
    result = subprocess.run(command, capture_output=True, text=True)
    (task / (name + ".stdout.log")).write_text(result.stdout)
    (task / (name + ".stderr.log")).write_text(result.stderr)
    if result.returncode != expected:
        raise RuntimeError(f"{name}: exit_code={result.returncode}; full logs at {task}")
    return result.stdout


# 人工正弦测试信号，仅验证文件共存、样本映射和正常导出入口。
audio = task / "fixture-signal.wav"
with wave.open(str(audio), "wb") as wav:
    wav.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
    wav.writeframes(b"".join(struct.pack("<h", round(4000 * math.sin(2 * math.pi * 440 * n / 48000)))
                            for n in range(48000)))
video = task / "fixture-signal.mov"
run("fixture-container", ["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
    "color=c=black:s=320x180:r=60:d=1", "-i", str(audio), "-map", "0:v:0", "-map", "1:a:0",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", "-t", "1", str(video)])
video_result = save(task / "fixture-video-result.json", {
    "contract_version": "a2v.video/1", "test_fixture_only": True,
    "scope": "本地形状仅在MA fixture使用；未调用Seedance，无真实人物或语音",
    "normalized_job": {"implementation": "seedance_genvideo",
                       "dialogue": [{"line_id": "native_line", "text": "人物测试句。"}]},
    "source": {"asset_id": "fixture_video", "path": str(video), "sha256": sha(video)},
})
native_spec = save(task / "fixture-native-spec.json", {
    "contract_version": "a2v.native-subtitles-input/2",
    "video_result_path": str(video_result), "video_result_sha256": sha(video_result),
    "source_start_exact_s": "0", "source_end_exact_s": "1",
    "target_start_frame": 0, "fps": "60/1",
    "cue_windows": [{"line_id": "native_line", "source_start_exact_s": "0",
                     "source_end_exact_s": "1", "timing_status": "planned",
                     "evidence_ref": str(video_result)}],
})
text = "旁白测试句。"
narration = save(task / "fixture-narration-result.json", {
    "contract_version": "a2v.narration/1", "test_fixture_only": True,
    "scope": "人工测试信号与人工边界，只验证合同处理；不是TTS服务真实结果",
    "provider": {"resource_id": "seed-tts-2.0"},
    "normalized_job": {"fps": "60/1", "lines": [{"line_id": "narration_line",
        "display_text": text, "submitted_text_range": {"start": 0, "end": len(text)}}]},
    "units": [{"unit_id": "narration", "line_ids": ["narration_line"],
        "asset": {"asset_id": "fixture_signal", "path": str(audio), "sha256": sha(audio)},
        "source_samples": {"sample_rate": 48000, "start": 0, "end": 48000},
        "target_placement": {"start_frame": 60, "fps": "60/1"},
        "content_check": {"status": "confirmed", "evidence_ref": str(audio),
                          "test_fixture_only": True},
        "alignment": {"status": "confirmed", "evidence_ref": str(audio),
                      "test_fixture_only": True, "segments": [{
            "line_id": "narration_line", "source_samples": {"start": 0, "end": 48000},
            "text_range": {"start": 0, "end": len(text)}}]},
    }],
})


def options(version, actual_font):
    return ["--output-dir", str(task), "--version", version, "--width", "1920",
            "--height", "1080", "--font-file", str(actual_font),
            "--font-family", "Noto Sans CJK SC", "--font-size", "54",
            "--margin-lr", "120", "--margin-v", "84"]


native_reply = json.loads(run("native-v001", [sys.executable,
    str(scripts / "export_native_subtitles.py"), "--spec", str(native_spec),
    *options("v001", font)]))
retained_paths = [Path(native_reply[key]) for key in ("srt", "ass", "font_path")]
retained_paths += [Path(path) for path in native_reply["maps"].values()]
native_hashes = {str(path): sha(path) for path in retained_paths}
archived_font = Path(native_reply["font_path"])
replies = []
for version in ("v001", "v002"):
    replies.append(json.loads(run("narration-" + version, [sys.executable,
        str(scripts / "export_narration_subtitles.py"), "--result", str(narration),
        "--caption-policy", "speech",
        *options(version, archived_font)])))
all_paths = retained_paths + [Path(path) for reply in replies for path in
                             (reply["srt"], reply["ass"], *reply["maps"].values())]
all_hashes = {str(path): sha(path) for path in all_paths}
if any(sha(path) != digest for path, digest in native_hashes.items()):
    raise ValueError("后续旁白导出改写了原生对白或共用字体")
if len({reply["ass"] for reply in [native_reply, *replies]}) != 3:
    raise ValueError("不同声源或版本的ASS仍发生碰撞")
run("same-role-version-rejected", [sys.executable,
    str(scripts / "export_narration_subtitles.py"), "--result", str(narration),
    "--caption-policy", "speech",
    *options("v002", archived_font)], expected=1)
if any(sha(path) != digest for path, digest in all_hashes.items()):
    raise ValueError("拒绝重复导出时改写了已有文件")
merged = json.loads(run("merge-current", [sys.executable,
    str(scripts / "merge_subtitles.py"),
    "--include-narration",
    "--caption-map", native_reply["maps"]["caption"],
    "--caption-map", replies[1]["maps"]["caption"],
    "--output-dir", str(task), "--version", "v001"]))
captions = json.loads(Path(merged["caption_map"]).read_text())
if [cue["line_ids"] for cue in captions["cues"]] != [["native_line"], ["narration_line"]]:
    raise ValueError("合并遗漏或重复当前采用的字幕")
if [cue["content_status"] for cue in captions["cues"]] != ["pending", "confirmed"]:
    raise ValueError("合并改写了源内容状态")
if any(sha(path) != digest for path, digest in all_hashes.items()):
    raise ValueError("字幕合并改写了源文件")
report = {
    "contract_version": "a2v.regression-evidence/1", "status": "pass",
    "execution_location": "MA", "observed_at": datetime.now(timezone.utc).isoformat(),
    "checks": {"actual_native_cli_then_narration_cli": True,
               "same_root_same_version_different_roles": True,
               "same_role_new_version_preserves_prior": True,
               "same_role_same_version_rejected_without_changes": True,
               "shared_actual_archived_font_preserved": True,
               "both_current_captions_merged_once": True,
               "native_pending_state_preserved": True, "all_sources_unchanged": True},
    "export_receipts": [native_reply, *replies], "merged_receipt": merged,
    "source_hashes": all_hashes, "task_path": str(task),
    "limitations": ["人工正弦测试信号和人工TTS合同fixture，不是真实语音服务或广告",
                    "不评价发音、自然度、逐句原生时间或商业视频效果"],
    "production_advertisements_created": 0, "local_media_render_or_test": False,
}
report_path = save(Path("/mnt/session/outputs/subtitle-coexistence-regression-report.json"), report)
print(json.dumps({"report_path": str(report_path), **report}, ensure_ascii=False))
