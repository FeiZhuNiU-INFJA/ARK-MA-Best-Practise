"""按真实RGBA或视频源与半开帧窗合成，支持画中画/分屏/叠化；保底片原音轨。"""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from PIL import Image


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def apply(stack_path, output_dir):
    stack_path, out = Path(stack_path), Path(output_dir)
    stack = json.loads(stack_path.read_text())
    if stack["contract_version"] not in ("a2v.overlay-stack/1", "a2v.overlay-stack/2"):
        raise ValueError("叠层合成合同版本不符")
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

    def probe(path, name):
        return json.loads(run(name, ["ffprobe", "-v", "error", "-count_frames", "-show_streams",
                                   "-of", "json", path]).read_text())

    base = Path(stack["base_video"])
    if sha(base) != stack["base_sha256"]:
        raise ValueError("底片hash不符")
    c = stack["canvas"]
    count, w, h, fps = c["count"], c["width"], c["height"], Fraction(c["fps"])
    original = probe(base, "base-probe")
    video = next(s for s in original["streams"] if s["codec_type"] == "video")
    if (int(video["nb_read_frames"]) != count or (video["width"], video["height"]) != (w, h)
            or Fraction(video["avg_frame_rate"]) != fps):
        raise ValueError("底片真实规格与目标不符")
    args = ["ffmpeg", "-nostdin", "-v", "error", "-i", base]
    filters = ["[0:v]setpts=PTS-STARTPTS,format=rgba[v0]"]
    records = []
    layers = sorted(stack["layers"], key=lambda a: a["z_order"])
    if len({a["layer_id"] for a in layers}) != len(layers) or len({a["z_order"] for a in layers}) != len(layers):
        raise ValueError("图层ID/z_order必须唯一")
    for n, layer in enumerate(layers, 1):
        use, target = layer["source_local_frames"], layer["target_frames"]
        a, b, start, end = use["start"], use["end"], target["start"], target["end"]
        if not 0 <= a < b or not 0 <= start < end <= count:
            raise ValueError("图层源窗/目标窗越界")
        offset, stop = float(Fraction(start) / fps), float(Fraction(end) / fps)
        source_kind = layer.get("source_kind", "rgba_sequence")
        if source_kind == "video":
            if stack["contract_version"] != "a2v.overlay-stack/2":
                raise ValueError("真实视频层使用a2v.overlay-stack/2")
            source = Path(layer["video_path"])
            if sha(source) != layer["video_sha256"]:
                raise ValueError("图层真实视频hash不符")
            measured = probe(source, f"layer-{n}-probe")
            stream = next(s for s in measured["streams"] if s["codec_type"] == "video")
            source_fps = Fraction(layer["source_fps"])
            rate = Fraction(layer.get("rate", "1/1"))
            if (source_fps != Fraction(stream["avg_frame_rate"]) or rate <= 0
                    or stream.get("r_frame_rate") != stream.get("avg_frame_rate")
                    or b > int(stream["nb_read_frames"])):
                raise ValueError("视频层须绑定真实CFR、范围及正速率")
            duration = Fraction(b-a) / source_fps / rate
            if duration != Fraction(end-start) / fps:
                raise ValueError("视频层源秒长/速率与目标窗不一致")
            if layer.get("audio_policy") != "discard_layer_preserve_base":
                raise ValueError("视频层原声另走显式音频事件；本入口只保底片音轨")
            rect = layer["rect_px"]
            if (len(rect) != 4 or any(type(x) is not int for x in rect)
                    or not 0 <= rect[0] < rect[2] <= w or not 0 <= rect[1] < rect[3] <= h):
                raise ValueError("视频层rect_px须为画布内[x0,y0,x1,y1]")
            x, y, x1, y1 = rect
            lw, lh = x1-x, y1-y
            fit = layer.get("fit", "cover")
            if fit not in ("cover", "contain"):
                raise ValueError("视频层fit为cover或contain")
            opacity = layer.get("opacity", 1.0)
            fade_in, fade_out = layer.get("fade_in_frames", 0), layer.get("fade_out_frames", 0)
            if (not isinstance(opacity, (int, float)) or not 0 <= opacity <= 1
                    or type(fade_in) is not int or type(fade_out) is not int
                    or min(fade_in, fade_out) < 0 or fade_in+fade_out > end-start):
                raise ValueError("视频层opacity/淡入淡出帧窗无效")
            args += ["-i", source]
            sizing = (f"scale={lw}:{lh}:force_original_aspect_ratio=increase,crop={lw}:{lh}"
                      if fit == "cover" else
                      f"scale={lw}:{lh}:force_original_aspect_ratio=decrease,format=rgba,"
                      f"pad={lw}:{lh}:(ow-iw)/2:(oh-ih)/2:color=black@0")
            effect = (f"trim=start_frame={a}:end_frame={b},"
                      f"setpts=(PTS-STARTPTS)/{float(rate):.12f},fps={fps},"
                      f"{sizing},format=rgba,colorchannelmixer=aa={opacity}")
            if fade_in:
                effect += f",fade=t=in:st=0:d={float(Fraction(fade_in)/fps):.12f}:alpha=1"
            if fade_out:
                effect += (f",fade=t=out:st={float(Fraction(end-start-fade_out)/fps):.12f}:"
                           f"d={float(Fraction(fade_out)/fps):.12f}:alpha=1")
            filters += [f"[{n}:v]{effect},setpts=PTS+{offset:.12f}/TB[l{n}]",
                        f"[v{n-1}][l{n}]overlay={x}:{y}:shortest=0:eof_action=pass:repeatlast=0:"
                        f"alpha=straight:format=rgb:enable='gte(t,{offset:.12f})*lt(t,{stop:.12f})'[v{n}]"]
            records.append({"layer_id": layer["layer_id"], "source_kind": "video",
                            "video_path": str(source), "video_sha256": sha(source),
                            "source_fps": str(source_fps), "rate": str(rate),
                            "target_frames": target, "source_local_frames": use,
                            "rect_px": rect, "fit": fit, "opacity": opacity,
                            "fade_in_frames": fade_in, "fade_out_frames": fade_out,
                            "audio_policy": layer["audio_policy"], "z_order": layer["z_order"]})
            continue
        if source_kind != "rgba_sequence":
            raise ValueError("图层source_kind为rgba_sequence或video")
        mp = Path(layer["frame_manifest"])
        if sha(mp) != layer["manifest_sha256"]:
            raise ValueError("图层清单hash不符")
        manifest = json.loads(mp.read_text())
        if (manifest["contract_version"] != "a2v.source-frames/1"
                or manifest["pixel_mode"] != "RGBA" or manifest["alpha_mode"] != "straight"
                or (manifest["width"], manifest["height"]) != (w, h) or Fraction(manifest["fps"]) != fps):
            raise ValueError("入口要求同尺寸同fps的straight RGBA")
        rows = manifest["frames"]
        if manifest["count"] != len(rows) or [r["local_frame"] for r in rows] != list(range(len(rows))):
            raise ValueError("图层真实局部帧不连续")
        if not 0 <= a < b <= len(rows) or not 0 <= start < end <= count or b-a != end-start:
            raise ValueError("图层源窗口、目标窗口与真实帧数不符")
        folder = out / f"layer-{n}"
        folder.mkdir()
        for local, row in enumerate(rows[a:b]):
            source = Path(row["path"])
            if sha(source) != row["sha256"]:
                raise ValueError("真实图层帧hash不符")
            with Image.open(source) as image:
                image.load()
                if image.mode != "RGBA" or image.size != (w, h):
                    raise ValueError("图层真实帧规格不符")
            shutil.copyfile(source, folder / f"{local:06d}.png")
        args += ["-framerate", str(fps), "-i", folder / "%06d.png"]
        filters += [f"[{n}:v]setpts=PTS-STARTPTS+{offset:.12f}/TB,format=rgba[l{n}]",
                    f"[v{n-1}][l{n}]overlay=0:0:shortest=0:eof_action=pass:repeatlast=0:"
                    f"alpha=straight:format=rgb:enable='gte(t,{offset:.12f})*lt(t,{stop:.12f})'[v{n}]"]
        records.append({"layer_id": layer["layer_id"], "target_frames": target,
                        "source_local_frames": use, "manifest_path": str(mp),
                        "manifest_sha256": sha(mp), "z_order": layer["z_order"]})
    filters.append(f"[v{len(layers)}]format=yuv420p[video]")
    result_video = out / "overlaid.mp4"
    args += ["-filter_complex_threads", "1", "-filter_complex", ";".join(filters),
             "-map", "[video]", "-map", "0:a?",
             "-r", str(fps), "-c:v", "libx264", "-crf", "0", "-pix_fmt", "yuv420p",
             "-c:a", "copy", "-movflags", "+faststart", result_video]
    run("compose", args)
    final = probe(result_video, "output-probe")
    v = next(s for s in final["streams"] if s["codec_type"] == "video")
    if (int(v["nb_read_frames"]) != count or Fraction(v["avg_frame_rate"]) != fps
            or (v["width"], v["height"]) != (w, h)):
        raise ValueError("合成输出帧数/fps/尺寸不符")
    run("decode", ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", result_video, "-f", "null", "-"])
    audio_original = [s for s in original["streams"] if s["codec_type"] == "audio"]
    audio_final = [s for s in final["streams"] if s["codec_type"] == "audio"]
    if len(audio_original) != len(audio_final):
        raise ValueError("底片音轨数量改变")
    audio_checks = []
    for n in range(len(audio_original)):
        files = []
        for label, path in (("base", base), ("output", result_video)):
            log = run(f"{label}-audio-{n}", ["ffprobe", "-v", "error", "-select_streams", f"a:{n}",
                      "-show_packets", "-show_data_hash", "sha256", "-of", "json", path])
            packets = json.loads(log.read_text()).get("packets", [])
            files.append([p["data_hash"] for p in packets])
        if files[0] != files[1] or not files[0]:
            raise ValueError("底片音频包hash改变或被截短")
        audio_checks.append({"stream": n, "packet_count": len(files[0]), "packet_hashes_equal": True})
    result = {"contract_version": "a2v.overlay-composition/1", "output": str(result_video.resolve()),
              "sha256": sha(result_video), "base_video": str(base), "base_sha256": sha(base),
              "stack_path": str(stack_path), "stack_sha256": sha(stack_path),
              "canvas": c, "layers": records, "audio_packet_checks": audio_checks,
              "decode_status": "pass", "commands": commands,
              "visual_review": "not_requested", "scope": "源字节/帧窗/alpha/规格/音频包；视觉结论须独立实际观察"}
    result["result_path"] = str((out / "result.json").resolve())
    (out / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stack", type=Path, required=True)
    p.add_argument("--output-dir", type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(apply(a.stack, a.output_dir), ensure_ascii=False))


if __name__ == "__main__":
    main()
