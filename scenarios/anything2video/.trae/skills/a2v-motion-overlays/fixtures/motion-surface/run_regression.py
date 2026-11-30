"""MA正式像素规格的文字/前景/源画面效果集成，不计入15条制作视频。"""
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess

from PIL import Image


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def main():
    if "A2V_PYTHON" not in os.environ or not Path("/mnt/skills").is_dir():
        raise RuntimeError("必须在MA运行")
    root = Path("/mnt/session/storage/tasks/motion-surface-regression-20261125")
    root.mkdir(parents=True, exist_ok=False)
    python = os.environ["A2V_PYTHON"]
    overlay = Path("/mnt/skills/a2v-motion-overlays")
    composition = Path("/mnt/skills/a2v-composition")
    canvas = {"width": 1920, "height": 1080, "fps": "60/1", "count": 120}
    protection = {"rect_px": [120, 910, 1800, 1060], "frames": {"start": 0, "end": 120}}
    commands, checks = [], []

    def check(name, value, evidence):
        if not value:
            raise AssertionError(name)
        checks.append({"name": name, "status": "pass", "evidence": evidence})

    def run(name, command):
        a, b = root/"source/logs"/(name+".stdout.log"), root/"source/logs"/(name+".stderr.log")
        a.parent.mkdir(parents=True, exist_ok=True)
        with a.open("w") as out, b.open("w") as err:
            result = subprocess.run([str(x) for x in command], stdout=out, stderr=err)
        commands.append({"command": [str(x) for x in command], "exit_code": result.returncode,
                         "stdout": str(a), "stderr": str(b)})
        save(root/"source/commands.json", commands)
        if result.returncode:
            raise RuntimeError(f"{name}: exit {result.returncode}; stdout={a}; stderr={b}")
        return a.read_text()

    def effect(kind, start, end, xy, **extra):
        return {"kind": kind, "frames": {"start": start, "end": end},
                "anchor": {"mode": "screen", "xy": xy}, "opacity": 1, **extra}

    spec = {"contract_version": "a2v.overlay-job/1", "layer_id": "motion_language",
        "purpose": "完整规格实际制作六种新增透明效果，核字体与保护；无美学声明",
        "canvas": canvas, "target_frames": {"start": 0, "end": 120},
        "effects": [
            effect("kinetic_text", 0, 90, [150, 160], color="#F4EEE6",
                motion={"enter_frames": 10, "exit_frames": 8, "offset_px": [0, 0],
                        "stagger_frames": 3, "glyph_offset_px": 25},
                lines=[{"text": "向前一步", "font_path": "/workspace/anything2video/fonts/NotoSansCJKsc-Bold.otf",
                        "size_px": 92, "max_width_px": 640}]),
            effect("marker", 12, 90, [150, 282], points_px=[[0, 0], [160, -5], [360, 0]],
                color="#F0BC75", stroke_px=13, reveal_frames=16, fade_frames=8),
            effect("burst", 36, 65, [1030, 540], count=16, seed=19,
                inner_radius_px=45, radius=240, stroke_px=4, color="#A6E0CC"),
            effect("arrow", 60, 115, [1260, 470], points_px=[[0, 0], [120, -80], [300, -80]],
                stroke_px=6, head_px=24, reveal_frames=14, color="#F0BC75", fade_frames=6),
            effect("progress", 0, 120, [150, 850], width_px=900, stroke_px=6, color="#A6E0CC"),
            effect("light_leak", 84, 115, [1700, 350], radius=290, travel_px=[-100, 70],
                opacity=.45, color="#F2A570")],
        "protected_regions": [protection]}
    spec_path = root/"source/overlay-spec.json"
    save(spec_path, spec)
    invalid = json.loads(json.dumps(spec))
    invalid["effects"][-1]["travel_px"] = 100
    invalid_path = root/"source/overlay-spec.invalid-travel.json"
    save(invalid_path, invalid)
    invalid_output = root/"source/overlays/invalid-travel"
    invalid_command = [str(x) for x in [
        python, overlay/"scripts/render_overlays.py", "render",
        "--spec", invalid_path, "--output-dir", invalid_output,
    ]]
    invalid_stdout = root/"source/logs/invalid-travel.stdout.log"
    invalid_stderr = root/"source/logs/invalid-travel.stderr.log"
    invalid_stdout.parent.mkdir(parents=True, exist_ok=True)
    with invalid_stdout.open("w") as out, invalid_stderr.open("w") as err:
        invalid_run = subprocess.run(invalid_command, stdout=out, stderr=err)
    commands.append({
        "command": invalid_command, "exit_code": invalid_run.returncode,
        "stdout": str(invalid_stdout), "stderr": str(invalid_stderr),
        "expected_failure": "reject_scalar_travel_before_source_frames",
    })
    save(root/"source/commands.json", commands)
    check("scalar_travel_rejected_before_render",
          invalid_run.returncode != 0
          and "light_leak.travel_px" in invalid_stderr.read_text()
          and not any(invalid_output.rglob("*.png")),
          {"stdout": str(invalid_stdout), "stderr": str(invalid_stderr),
           "exit_code": invalid_run.returncode, "source_frames_written": 0})
    receipt = json.loads(run("render", [python, overlay/"scripts/render_overlays.py", "render",
        "--spec", spec_path, "--output-dir", root/"source/overlays/v001"]))
    check("six_actual_effect_kinds", set(receipt["effect_kinds"]) == {
        "kinetic_text", "marker", "burst", "arrow", "progress", "light_leak"}, receipt["effect_kinds"])
    manifest = json.loads(Path(receipt["frame_manifest"]).read_text())
    check("complete_1080p60_RGBA", len(manifest["frames"]) == 120 and manifest["width"] == 1920
        and manifest["height"] == 1080 and manifest["fps"] == "60", receipt["frame_manifest"])
    for row in manifest["frames"]:
        with Image.open(row["path"]) as image:
            image.load()
            if image.mode != "RGBA" or image.size != (1920, 1080):
                raise AssertionError("正式RGBA规格错误")
            if image.getchannel("A").crop(tuple(protection["rect_px"])).getextrema() != (0, 0):
                raise AssertionError("文字/效果保护区错误")
    check("every_RGBA_frame_decoded_and_protected", True, {"count": 120})
    module_spec = importlib.util.spec_from_file_location("overlay_fixture", overlay/"scripts/render_overlays.py")
    renderer = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(renderer)
    fonts = {}
    renderer.prepare_design(spec["effects"][0], lambda p, k: Path(p).resolve(), fonts)

    def seek(frame):
        return renderer.draw_design(spec["effects"][0], 150, 160, 1920, 1080, fonts, 1, frame, 90).tobytes()

    expected = seek(25)
    seek(88); seek(0)
    check("kinetic_text_out_of_order_identity", expected == seek(25), hashlib.sha256(expected).hexdigest())
    base = root/"source/base.mp4"
    run("base", ["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
        "testsrc2=size=1920x1080:rate=60:duration=2", "-f", "lavfi", "-i",
        "sine=frequency=440:sample_rate=48000:duration=2", "-frames:v", 120,
        "-c:v", "libx264", "-crf", 0, "-pix_fmt", "yuv420p", "-c:a", "aac", base])
    surface_spec = {"contract_version": "a2v.surface-job/1", "layer_id": "surface",
        "purpose": "绑定实际抽象测试底片的完整局部波纹与色差，不生成实体",
        "source_video": str(base), "source_sha256": sha(base), "canvas": canvas,
        "source_frames": {"start": 0, "end": 120}, "target_frames": {"start": 0, "end": 120},
        "effects": [
            {"kind": "shockwave", "frames": {"start": 30, "end": 70}, "center_px": [970, 540],
             "radius_px": 800, "band_px": 70, "strength_px": 18},
            {"kind": "chromatic", "frames": {"start": 42, "end": 66},
             "strength_px": 4, "direction_deg": 0}], "protected_regions": [protection]}
    surface_path = root/"source/surface-spec.json"
    save(surface_path, surface_spec)
    surface = json.loads(run("surface", [python, overlay/"scripts/render_surface.py",
        "--spec", surface_path, "--output-dir", root/"source/surface/v001"]))
    check("source_pixels_changed_and_protected", surface["changed_frames"] > 0
        and surface["protected_pixels_equal"], surface["result_path"])
    surface_manifest = json.loads(Path(surface["frame_manifest"]).read_text())
    check("complete_RGB_source_bound", len(surface_manifest["frames"]) == 120
        and surface_manifest["pixel_mode"] == "RGB" and surface["source_sha256"] == sha(base),
        surface["frame_manifest"])
    stack = {"contract_version": "a2v.overlay-stack/2", "base_video": str(base),
        "base_sha256": sha(base), "canvas": canvas, "layers": [
            {"layer_id": "surface", "source_kind": "video", "video_path": surface["video_path"],
             "video_sha256": surface["video_sha256"], "source_fps": "60/1",
             "source_local_frames": {"start": 0, "end": 120}, "rate": "1/1",
             "target_frames": {"start": 0, "end": 120}, "rect_px": [0, 0, 1920, 1080],
             "fit": "cover", "opacity": 1, "z_order": 1,
             "audio_policy": "discard_layer_preserve_base"},
            {"layer_id": "motion_language", "source_kind": "rgba_sequence",
             "frame_manifest": receipt["frame_manifest"], "manifest_sha256": receipt["frame_manifest_sha256"],
             "source_local_frames": {"start": 0, "end": 120},
             "target_frames": {"start": 0, "end": 120}, "z_order": 2}]}
    stack_path = root/"source/stack.json"
    save(stack_path, stack)
    composed = json.loads(run("compose", [python, composition/"scripts/apply_overlays.py",
        "--stack", stack_path, "--output-dir", root/"source/composite/v001"]))
    check("source_effect_and_RGBA_consumed", len(composed["layers"]) == 2
        and composed["decode_status"] == "pass", composed["result_path"])
    check("base_audio_packet_identity", bool(composed["audio_packet_checks"])
        and all(r["packet_hashes_equal"] for r in composed["audio_packet_checks"]),
        composed["audio_packet_checks"])
    report = {"status": "pass", "execution_location": "MA", "canvas": canvas,
        "checks": checks, "passed": len(checks), "source_results": [
            receipt["result_path"], surface["result_path"], composed["result_path"]],
        "entrypoint_sha256": sha(__file__), "blender_invoked": False,
        "speech_model_invoked": False, "visual_review": "not_requested", "production_case": False,
        "executed_at": datetime.now(timezone.utc).isoformat()}
    report_path = root/"source/reviews/motion-surface-regression.json"
    save(report_path, report)
    print(json.dumps({"report_path": str(report_path), "report_sha256": sha(report_path), **report}, ensure_ascii=False))


if __name__ == "__main__":
    main()
