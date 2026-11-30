"""Explicit MA rendering integration fixture; no external media or speech calls."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from PIL import Image


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def main():
    if not Path("/mnt/skills").is_dir() or "A2V_PYTHON" not in os.environ:
        raise RuntimeError("This fixture must run in the configured MA environment")
    root = Path("/mnt/session/storage/tasks/aesthetic-render-regression111")
    root.mkdir(parents=True, exist_ok=False)
    overlay_root = Path("/mnt/skills/a2v-motion-overlays")
    code_root = Path("/mnt/skills/a2v-code-clips")
    compose_root = Path("/mnt/skills/a2v-composition")
    python = os.environ["A2V_PYTHON"]
    fonts = Path("/workspace/anything2video/fonts")
    reports, checks = [], []

    def check(name, passed, evidence):
        if not passed:
            raise AssertionError(name)
        checks.append({"name": name, "status": "pass", "evidence": evidence})

    def run(label, argv):
        log_dir = root / "source/logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        completed = subprocess.run(argv, capture_output=True, text=True)
        (log_dir / (label+".stdout.log")).write_text(completed.stdout)
        (log_dir / (label+".stderr.log")).write_text(completed.stderr)
        if completed.returncode:
            raise RuntimeError(f"{label}: exit {completed.returncode}; {completed.stderr}")
        return completed.stdout

    # All four new primitives, distinct fonts, actual measured Chinese and protection.
    spec = {
        "contract_version": "a2v.overlay-job/1", "layer_id": "craft",
        "purpose": "MA实际中文/细线/局部托底与透明保护验证，不声明广告效果",
        "canvas": {"width": 960, "height": 540, "fps": "60/1", "count": 30},
        "target_frames": {"start": 0, "end": 30},
        "effects": [
            {"kind": "panel", "frames": {"start": 0, "end": 30},
             "anchor": {"mode": "screen", "xy": [710, 210]}, "width_px": 340,
             "height_px": 170, "corner_px": 14, "fill_color": "#162023",
             "color": "#677674", "stroke_px": 1, "opacity": .92},
            {"kind": "text", "frames": {"start": 0, "end": 30},
             "anchor": {"mode": "screen", "xy": [65, 132]}, "opacity": 1,
             "motion": {"enter_frames": 7, "exit_frames": 5, "offset_px": [0, 12]},
             "lines": [{"text": "自己的空间", "font_path": str(fonts/"NotoSansCJKsc-Bold.otf"),
                        "size_px": 50, "max_width_px": 420}]},
            {"kind": "callout", "frames": {"start": 0, "end": 30},
             "anchor": {"mode": "screen", "xy": [500, 225]}, "color": "#DFB08A",
             "opacity": 1, "stroke_px": 1.5, "leader_points_px": [[-35, 55], [67, 55], [67, -32], [210, -32]],
             "lines": [{"text": "软垫开口", "font_path": str(fonts/"NotoSansCJKsc-Regular.otf"),
                        "size_px": 24, "max_width_px": 180, "offset_px": [67, -72]}]},
            {"kind": "rule", "frames": {"start": 0, "end": 30},
             "anchor": {"mode": "screen", "xy": [65, 430]}, "color": "#DFB08A",
             "points_px": [[0, 0], [820, 0]], "stroke_px": 1.5, "opacity": 1}],
        "protected_regions": [{"rect_px": [20, 425, 940, 535],
                               "frames": {"start": 0, "end": 30}}],
    }
    spec_path = root / "source/spec.json"
    save(spec_path, spec)
    first = root / "source/overlays/v001"
    run("render", [python, str(overlay_root/"scripts/render_overlays.py"), "render",
                   "--spec", str(spec_path), "--output-dir", str(first)])
    result = json.loads((first/"result.json").read_text())
    manifest = json.loads(Path(result["frame_manifest"]).read_text())
    check("four_primitives_and_actual_fonts", len(result["design_metrics"]) == 4 and
          len([r for r in result["inputs"] if r["kind"] == "font"]) == 2,
          result["design_metrics"])
    check("complete_RGBA_sequence", len(manifest["frames"]) == 30 and
          [r["local_frame"] for r in manifest["frames"]] == list(range(30)),
          {"manifest_path": result["frame_manifest"], "sha256": digest(result["frame_manifest"])})
    for row in manifest["frames"]:
        with Image.open(row["path"]) as image:
            check_pixels = image.convert("RGBA")
            if check_pixels.size != (960, 540) or check_pixels.getchannel("A").getextrema()[1] == 0:
                raise AssertionError("RGBA尺寸或可见内容")
            if check_pixels.getchannel("A").crop((20, 425, 940, 535)).getextrema() != (0, 0):
                raise AssertionError("保护区未完整清alpha")
    check("all_frames_protection_and_visible_content", True, {"count": 30})

    # Out-of-order seeks exercise fonts, pure frame motion and no accumulated state.
    module_spec = importlib.util.spec_from_file_location(
        "a2v_fixture_overlay", overlay_root/"scripts/render_overlays.py")
    renderer = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(renderer)
    loaded_fonts = {}
    renderer.prepare_design(spec["effects"][1], lambda p, k: Path(p).resolve(), loaded_fonts)
    def seek(frame):
        return renderer.draw_design(spec["effects"][1], 65, 132, 960, 540,
                                    loaded_fonts, 1, frame, 30).tobytes()
    same = seek(12)
    seek(29); seek(0); seek(6)
    check("out_of_order_seek_byte_identity", same == seek(12),
          {"frame": 12, "sha256": hashlib.sha256(same).hexdigest()})
    check("independent_enter_exit_changes", seek(0) != seek(12) and seek(29) != seek(12),
          {"frames": [0, 12, 29]})
    narrow = deepcopy(spec["effects"][1])
    narrow["lines"][0]["max_width_px"] = 1
    try:
        renderer.prepare_design(narrow, lambda p, k: Path(p).resolve(), {})
    except ValueError as error:
        check("overwidth_rejected_without_copy_change", "超出max_width_px" in str(error),
              {"error": str(error), "text": narrow["lines"][0]["text"]})
    else:
        raise AssertionError("超宽文字未拒绝")

    project = root / "source/projects/editorial"
    (project/"fonts").mkdir(parents=True)
    for name in ("NotoSansCJKsc-Regular.otf", "NotoSansCJKsc-Bold.otf"):
        shutil.copyfile(fonts/name, project/"fonts"/name)
    shutil.copyfile("/usr/share/doc/fonts-noto-cjk/copyright", project/"fonts/LICENSE")
    html = project/"index.html"
    shutil.copyfile(code_root/"examples/editorial-device.html", html)
    capture_dir = root / "source/evidence/editorial"
    movie = root / "clips/editorial.mp4"
    run("capture", [python, str(code_root/"scripts/capture_browser.py"),
        "--html", str(html), "--frames", str(root/"source/frames/editorial"),
        "--movie", str(movie), "--evidence", str(capture_dir),
        "--width", "1920", "--height", "1080", "--count", "240",
        "--fps", "60/1", "--implementation", "browser_canvas"])
    captured = json.loads((capture_dir/"capture-result.json").read_text())
    check("normal_1080_60fps_capture_and_font_ready",
          captured["readiness"]["ready"] and captured["readiness"]["fonts_status"] == "loaded"
          and captured["project_evidence"]["spec"]["count"] == 240,
          {"capture_result": str(capture_dir/"capture-result.json"), "source_sha256": digest(html)})
    # Full-size short layer placed on a real captured base, normal composition entry.
    large = deepcopy(spec)
    large["layer_id"] = "caption_craft"
    large["canvas"].update(width=1920, height=1080)
    large["target_frames"] = {"start": 180, "end": 210}
    large["effects"] = [deepcopy(spec["effects"][1])]
    large["effects"][0]["anchor"]["xy"] = [1300, 820]
    large["effects"][0]["lines"][0].update(text="结构说明", size_px=36)
    large["protected_regions"] = [{"rect_px": [132, 910, 1788, 1060],
                                   "frames": {"start": 0, "end": 30}}]
    large_path = root/"source/spec-large.json"
    save(large_path, large)
    second = root/"source/overlays/v002"
    run("render-large", [python, str(overlay_root/"scripts/render_overlays.py"), "render",
        "--spec", str(large_path), "--output-dir", str(second)])
    large_result = json.loads((second/"result.json").read_text())
    stack_path = root/"source/stack.json"
    save(stack_path, {"contract_version": "a2v.overlay-stack/1",
        "base_video": str(movie), "base_sha256": digest(movie),
        "canvas": {"width": 1920, "height": 1080, "fps": "60/1", "count": 240},
        "layers": [{"layer_id": "caption_craft", "frame_manifest": large_result["frame_manifest"],
                    "manifest_sha256": large_result["frame_manifest_sha256"],
                    "source_local_frames": {"start": 0, "end": 30},
                    "target_frames": {"start": 180, "end": 210}, "z_order": 1}]})
    stdout = run("compose", [python, str(compose_root/"scripts/apply_overlays.py"),
        "--stack", str(stack_path), "--output-dir", str(root/"source/composite/v001")])
    response = json.loads(stdout)
    check("normal_short_overlay_composition", bool(response["result_path"]),
          {"result_path": response["result_path"], "stack_sha256": digest(stack_path)})
    reports = [str(first/"result.json"), str(capture_dir/"capture-result.json"),
               response["result_path"]]
    report = {"status": "pass", "execution_location": "MA", "checks": checks,
        "passed": len(checks), "observed_at": datetime.now(timezone.utc).isoformat(),
        "entrypoint_sha256": digest(__file__), "reports": reports,
        "preview_video": str(movie), "preview_frames": [
            str(root/"source/frames/editorial"/f"{f:06d}.png") for f in (0, 72, 135, 210)],
        "aesthetic_pass_claimed": False, "speech_or_advertisement_test": False}
    report_path = root/"source/reviews/aesthetic-render-regression-report.json"
    save(report_path, report)
    print(json.dumps({"report_path": str(report_path), **report}, ensure_ascii=False))


if __name__ == "__main__":
    main()
