#!/usr/bin/env python3
"""Replay a frame-accurate product ad from relative edit data and accepted assets."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
import hashlib
import math
import base64


def run(args):
    result = subprocess.run(args, capture_output=True, text=True, timeout=600)
    if result.returncode:
        raise RuntimeError(result.stderr[-4000:])
    return result


def peak_limiter(duration):
    """Keep limiter lookahead aligned on both old and new FFmpeg builds."""
    help_text = run([os.environ.get("FFMPEG_BINARY", "ffmpeg"), "-hide_banner", "-h", "filter=alimiter"]).stdout
    base = "alimiter=limit=0.630957:level=false:attack=5"
    if "latency" in help_text:
        return base+":latency=true"
    return base+f",atrim=start=0.005,asetpts=PTS-STARTPTS,apad,atrim=duration={duration}"


def write_copy_plate(text, canvas, font_path, placement, output):
    from playwright.sync_api import sync_playwright

    width, height = canvas
    size = max(24, round(width * .062))
    line_height = round(width * .085)
    top = round(height * {"top": .12, "center": .46, "bottom": .73}[placement])
    font_data = base64.b64encode(font_path.read_bytes()).decode("ascii")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": height})
        page.set_content(f"""<meta charset="utf-8"><style>
            @font-face {{ font-family: overlay; src: url(data:font/ttf;base64,{font_data}); }}
            #copy {{ position: absolute; top: {top}px; left: 10%; width: 80%;
                font: {size}px/{line_height}px overlay; color: white; text-align: center;
                white-space: pre-wrap; overflow-wrap: anywhere;
                -webkit-text-stroke: 4px rgba(0,0,0,.71); paint-order: stroke fill; }}
            </style><div id="copy"></div>""")
        copy = page.locator("#copy")
        copy.evaluate("(el, value) => el.textContent = value", text)
        page.evaluate("async () => { await document.fonts.load(getComputedStyle(document.querySelector('#copy')).font); }")
        if copy.bounding_box()["height"] > 3 * line_height:
            raise ValueError("Shorten copy to at most three readable lines")
        page.screenshot(path=str(output), omit_background=True)
        browser.close()


def compose(edit_path, output):
    edit_path = edit_path.resolve()
    project = edit_path.parent
    edit = json.loads(edit_path.read_text())
    canvas = edit.get("canvas", {"width": 1920, "height": 1080})
    width, height = canvas["width"], canvas["height"]
    fps = edit["fps"]
    if width % 2 or height % 2 or fps <= 0:
        raise ValueError("Canvas must be even and fps positive")
    total = sum(shot["frames"] for shot in edit["shots"])
    duration = total / fps
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="commerce-edit-") as temp:
        work = Path(temp)
        clips = []
        for index, shot in enumerate(edit["shots"]):
            clip = work / f"shot-{index:03}.mp4"
            if type(shot["frames"]) is not int or shot["frames"] <= 0:
                raise ValueError("Each shot needs positive integer frames")
            source = project / shot["path"]
            # Probe source duration: do not silently freeze a truncated source.
            info = json.loads(run([os.environ.get("FFPROBE_BINARY", "ffprobe"), "-v", "error", "-show_format", "-of", "json", str(source)]).stdout)
            rate=shot.get("playback_rate",1)
            if type(rate) not in (int,float) or not math.isfinite(rate) or rate<=0: raise ValueError("Invalid playback_rate")
            freeze=shot.get("freeze_tail_frames",0)
            if type(freeze) is not int or not 0<=freeze<shot["frames"]: raise ValueError("Invalid freeze_tail_frames")
            if shot.get("sha256") and hashlib.sha256(source.read_bytes()).hexdigest()!=shot["sha256"]: raise ValueError("Selected video hash changed")
            available = float(info["format"]["duration"]) - shot.get("source_start", 0)
            if available + 1 / fps < (shot["frames"]-freeze) / fps * rate:
                raise ValueError("Source shorter than selected shot: " + shot["path"])
            vf = (f"scale={width}:{height}:force_original_aspect_ratio=increase,"
                  f"crop={width}:{height},setsar=1,setpts=(PTS-STARTPTS)/{rate},fps={fps},trim=end_frame={shot['frames']-freeze}")
            if freeze:vf+=f",tpad=stop_mode=clone:stop_duration={freeze/fps}"
            run([os.environ.get("FFMPEG_BINARY", "ffmpeg"), "-y", "-v", "error", "-ss", str(shot.get("source_start", 0)),
                 "-i", str(source), "-an", "-vf", vf, "-frames:v", str(shot["frames"]),
                 "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", str(clip)])
            clips.append(clip)
        playlist = work / "concat.txt"
        playlist.write_text("".join("file '" + p.name + "'\n" for p in clips))
        base = work / "base.mp4"
        run([os.environ.get("FFMPEG_BINARY", "ffmpeg"), "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(playlist),
             "-c", "copy", str(base)])
        command = [os.environ.get("FFMPEG_BINARY", "ffmpeg"), "-y", "-v", "error", "-filter_complex_threads", "1", "-i", str(base)]
        copies = [(cue, "top", 1.2) for cue in edit.get("copy", [])]
        captions = [(cue, "bottom", 0) for cue in edit.get("captions", [])]
        overlays = copies + captions
        filters, label = [], "0:v"
        for index, (cue, default_position, minimum_hold) in enumerate(overlays, 1):
            if not 0 <= cue["start"] < cue["end"] <= duration:
                raise ValueError("Overlay text must be within the edit timeline")
            if cue["end"] - cue["start"] < minimum_hold:
                raise ValueError("Copy cues need valid timeline bounds and >=1.2s reading time")
            plate = work / f"copy-{index}.png"
            write_copy_plate(cue["text"], (width, height), project / edit["font"], cue.get("placement", default_position), plate)
            command += ["-loop", "1", "-framerate", str(fps), "-i", str(plate)]
            next_label = f"copy{index}"
            filters.append(f"[{label}][{index}:v]overlay=0:0:enable='gte(t,{cue['start']})*lt(t,{cue['end']})'[{next_label}]")
            label = next_label
        audio = edit.get("audio")
        audio_receipt=None
        if "audio_tracks" in edit:
            from audio_mix import mix
            mixed=work/"mixed.wav"
            audio_receipt=mix(edit,project,mixed)
            audio={"path":str(mixed),"start":0} if audio_receipt else None
        if audio:
            audio_path = project / audio["path"]
            start = audio.get("start", 0)
            analysis = run([os.environ.get("FFMPEG_BINARY", "ffmpeg"), "-v", "info", "-ss", str(start), "-i", str(audio_path),
                            "-t", str(duration), "-vn", "-af", "loudnorm=I=-15:TP=-1.5:LRA=9:print_format=json",
                            "-f", "null", "-"]).stderr
            begin = analysis.rfind('{\n')
            measured, _ = json.JSONDecoder().raw_decode(analysis[begin:])
            if measured["input_i"] in ("-inf", "inf"):
                raise ValueError("Accepted audio source is silent")
            command += ["-ss", str(start), "-i", str(audio_path)]
            audio_index = len(overlays) + 1
            normalize = ("loudnorm=I=-15:TP=-1.5:LRA=9:linear=true:"
                         f"measured_I={measured['input_i']}:measured_TP={measured['input_tp']}:"
                         f"measured_LRA={measured['input_lra']}:measured_thresh={measured['input_thresh']}:"
                         f"offset={measured['target_offset']}")
            fades = "" if audio_receipt and audio_receipt["speech_windows"] else (
                f"afade=t=in:d=0.15,afade=t=out:st={max(0,duration-.3)}:d=0.3,")
            filters.append(f"[{audio_index}:a]apad,atrim=duration={duration},{normalize},"
                           +fades+peak_limiter(duration)+"[a]")
        if filters:
            command += ["-filter_complex", ";".join(filters)]
        command += ["-map", f"[{label}]" if overlays else "0:v"]
        if audio:
            command += ["-map", "[a]", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k"]
        command += ["-t", str(duration), "-c:v", "libx264", "-preset", "fast",
                    "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
        run(command)
    receipt={"output": output.name, "frames": total, "duration": duration,
             "sha256":hashlib.sha256(output.read_bytes()).hexdigest(),"audio_mix":audio_receipt}
    if audio_receipt:
        output.with_suffix(".mix.json").write_text(json.dumps(audio_receipt,ensure_ascii=False,indent=2)+"\n")
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("edit", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(compose(args.edit, args.output)))
