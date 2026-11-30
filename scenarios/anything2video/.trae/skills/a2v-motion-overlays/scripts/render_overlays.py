"""MA独立透明层制作与实片点轨迹；不生成底片或最终合成。"""
import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont
import type_design


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def window(value, count):
    a, b = value["start"], value["end"]
    if type(a) is not int or type(b) is not int or not 0 <= a < b <= count:
        raise ValueError("局部半开帧窗无效")
    return a, b


def interpolate(rows, at, key):
    if not rows or at < rows[0][key] or at > rows[-1][key]:
        raise ValueError("路径或轨迹未覆盖所需实际帧")
    for left, right in zip(rows, rows[1:]):
        if left[key] <= at <= right[key]:
            u = (at - left[key]) / (right[key] - left[key])
            return tuple(a + (b - a) * u for a, b in zip(left["xy"], right["xy"]))
    return tuple(rows[-1]["xy"])


DESIGN_KINDS = ("text", "kinetic_text", "callout", "panel", "rule", "typography")
ACCENT_KINDS = ("marker", "burst", "arrow", "progress", "light_leak")


def prepare_design(effect, register, fonts):
    """Measure the actual font before drawing; never shrink or replace wording."""
    scale = effect.get("render_scale", 2)
    if type(scale) is not int or scale not in (1, 2):
        raise ValueError("render_scale只允许1或2")
    metrics = []
    for line in effect.get("lines", []):
        text, size = line["text"], line["size_px"]
        if not isinstance(text, str) or not text or "\n" in text:
            raise ValueError("lines[].text须为非空单行原文，多行分别声明")
        if type(size) is not int or size <= 0:
            raise ValueError("lines[].size_px须为正整数")
        if line.get("align", "left") not in ("left", "center", "right"):
            raise ValueError("文字align无效")
        if len(line.get("offset_px", [0, 0])) != 2:
            raise ValueError("文字offset_px须为两个坐标")
        path = register(line["font_path"], "font")
        key = (str(path), size, scale)
        fonts[key] = ImageFont.truetype(str(path), size * scale)
        box = fonts[key].getbbox(text)
        width, height = (box[2] - box[0]) / scale, (box[3] - box[1]) / scale
        if width > line["max_width_px"]:
            raise ValueError(f"实际文字超出max_width_px：{text!r}，{width}px")
        metrics.append({"text": text, "font_path": str(path), "size_px": size,
                        "ink_width_px": width, "ink_height_px": height,
                        "max_width_px": line["max_width_px"],
                        "offset_px": line.get("offset_px", [0, 0]),
                        "align": line.get("align", "left")})
    if effect["kind"] in ("text", "kinetic_text", "callout") and not metrics:
        raise ValueError("text/callout须给真实lines")
    if effect["kind"] == "callout" and len(effect["leader_points_px"]) < 2:
        raise ValueError("callout须给至少两个leader_points_px")
    if effect["kind"] == "panel" and min(effect["width_px"], effect["height_px"]) <= 0:
        raise ValueError("panel尺寸须正数")
    if effect["kind"] == "rule" and len(effect["points_px"]) < 2:
        raise ValueError("rule须给至少两个points_px")
    motion = effect.get("motion", {})
    for key in ("enter_frames", "exit_frames"):
        if type(motion.get(key, 0)) is not int or motion.get(key, 0) < 0:
            raise ValueError("motion帧数须为非负整数")
    if len(motion.get("offset_px", [0, 0])) != 2:
        raise ValueError("motion.offset_px须为两个坐标")
    if effect["kind"] == "kinetic_text":
        stagger = motion.get("stagger_frames", 2)
        if type(stagger) is not int or stagger < 0:
            raise ValueError("motion.stagger_frames须为非负整数")
        start, end = effect["frames"]["start"], effect["frames"]["end"]
        arrival = motion.get("enter_frames", 8)
        departure = motion.get("exit_frames", 6)
        glyph_count = sum(len(line["text"]) for line in effect["lines"])
        if (glyph_count - 1) * stagger + arrival + departure > end - start:
            raise ValueError("逐字入场未给最后一字完整落稳与退场时间")
    return {"render_scale": scale, "lines": metrics}


def draw_design(effect, x, y, w, h, fonts, opacity, age, length):
    """Pixel layout in straight RGBA; entrance settles, exit makes room."""
    scale = effect.get("render_scale", 2)
    motion = effect.get("motion", {})
    enter, leave = motion.get("enter_frames", 0), motion.get("exit_frames", 0)
    arrival = min(1.0, (age + 1) / enter) if enter else 1.0
    departure = min(1.0, (length - age) / leave) if leave else 1.0
    settled = 1 - (1 - arrival) ** 3
    dx, dy = motion.get("offset_px", [0, 0])
    x, y = x + dx * (1 - settled), y + dy * (1 - settled)
    opacity *= arrival * departure
    layer = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    def point(value):
        return ((x + value[0]) * scale, (y + value[1]) * scale)

    def color(value):
        rgba = ImageColor.getcolor(value, "RGBA")
        return (*rgba[:3], round(rgba[3] * opacity))

    stroke = color(effect.get("color", "#F2EFE9"))
    line_width = max(1, round(effect.get("stroke_px", 1.5) * scale))
    kind = effect["kind"]
    if kind == "panel":
        pw, ph = effect["width_px"], effect["height_px"]
        rect = (*point([-pw / 2, -ph / 2]), *point([pw / 2, ph / 2]))
        draw.rounded_rectangle(rect, radius=effect.get("corner_px", 16) * scale,
            fill=color(effect.get("fill_color", "#151B22")),
            outline=stroke if effect.get("stroke_px", 0) > 0 else None, width=line_width)
    elif kind == "rule":
        draw.line([point(p) for p in effect["points_px"]], fill=stroke, width=line_width)
    elif kind == "callout":
        points = [point(p) for p in effect["leader_points_px"]]
        draw.line(points, fill=stroke, width=line_width)
        px, py = points[0]
        r = effect.get("dot_radius_px", 3) * scale
        draw.ellipse((px-r, py-r, px+r, py+r), fill=stroke)
    glyph_index = 0
    for line in effect.get("lines", []):
        font = fonts[(str(Path(line["font_path"]).resolve()), line["size_px"], scale)]
        box = font.getbbox(line["text"])
        tx, ty = point(line.get("offset_px", [0, 0]))
        align = line.get("align", "left")
        tx -= (box[2] - box[0]) * {"left": 0, "center": .5, "right": 1}[align]
        # Coordinates specify the top-left of actual ink, including CJK bearings.
        ink_color = line.get("color", effect.get("color", "#F2EFE9"))
        if kind == "kinetic_text":
            stagger = motion.get("stagger_frames", 2)
            for index, glyph in enumerate(line["text"]):
                local_age = age - glyph_index * stagger
                glyph_index += 1
                if local_age < 0:
                    continue
                u = min(1.0, (local_age + 1) / max(1, enter))
                eased = 1 - (1 - u) ** 3
                gx = tx - box[0] + font.getlength(line["text"][:index])
                gy = ty - box[1] + motion.get("glyph_offset_px", 18) * scale * (1 - eased)
                rgba = ImageColor.getcolor(ink_color, "RGBA")
                draw.text((gx, gy), glyph, font=font,
                          fill=(*rgba[:3], round(rgba[3] * opacity * u)))
        else:
            draw.text((tx-box[0], ty-box[1]), line["text"], font=font,
                      fill=color(ink_color))
    if scale != 1:
        layer = layer.resize((w, h), Image.Resampling.LANCZOS)
    return layer


def prepare_accent(effect):
    kind = effect["kind"]
    for key in ("reveal_frames", "fade_frames"):
        value = effect.get(key, 0)
        if type(value) is not int or value < 0:
            raise ValueError(f"{key}须为非负整数")
    if kind in ("marker", "arrow"):
        points = effect["points_px"]
        if len(points) < 2 or any(len(p) != 2 for p in points):
            raise ValueError("marker/arrow须给至少两个二维points_px")
        if sum(math.dist(a, b) for a, b in zip(points, points[1:])) <= 0:
            raise ValueError("路径须有实际长度")
    if kind in ("progress", "marker", "arrow") and effect.get("stroke_px", 6) <= 0:
        raise ValueError("stroke_px须为正数")
    if kind == "progress" and effect["width_px"] <= 0:
        raise ValueError("progress.width_px须为正数")
    if kind == "burst":
        if type(effect.get("count", 12)) is not int or effect.get("count", 12) < 2:
            raise ValueError("burst.count须为至少2的整数")
        if not 0 <= effect.get("inner_radius_px", 18) < effect.get("radius", 120):
            raise ValueError("burst内外半径无效")
    if kind == "light_leak":
        if effect.get("radius", 200) <= 0:
            raise ValueError("light_leak.radius须正数")
        travel = effect.get("travel_px", [0, 0])
        if (not isinstance(travel, list) or len(travel) != 2
                or any(type(value) not in (int, float) or not math.isfinite(value)
                       for value in travel)):
            raise ValueError("light_leak.travel_px须为二维有限像素数组[dx,dy]，缺省[0,0]；不能给单个数")


def draw_accent(effect, x, y, w, h, opacity, age, length):
    """Frame driven foreground graphics; no source distortion is claimed."""
    scale = 2
    layer = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    rgb = ImageColor.getrgb(effect.get("color", "#F7BB65"))[:3]
    reveal = effect.get("reveal_frames", 8)
    u = min(1.0, (age + 1) / max(1, reveal))
    u = 1 - (1 - u) ** 3
    color = (*rgb, round(255 * opacity))
    width = max(1, round(effect.get("stroke_px", 6) * scale))
    kind = effect["kind"]
    if kind in ("marker", "arrow"):
        points = [(x + a, y + b) for a, b in effect["points_px"]]
        distances = [math.dist(a, b) for a, b in zip(points, points[1:])]
        remaining = sum(distances) * u
        drawn = [points[0]]
        tangent = (1, 0)
        for left, right, distance in zip(points, points[1:], distances):
            if distance == 0:
                continue
            used = min(distance, remaining)
            tangent = ((right[0]-left[0])/distance, (right[1]-left[1])/distance)
            drawn.append((left[0] + tangent[0]*used, left[1] + tangent[1]*used))
            remaining -= used
            if remaining <= 0:
                break
        coords = [(a*scale, b*scale) for a, b in drawn]
        draw.line(coords, fill=color, width=width, joint="curve")
        radius = width / 2
        for px, py in (coords[0], coords[-1]):
            draw.ellipse((px-radius, py-radius, px+radius, py+radius), fill=color)
        if kind == "arrow":
            tip = drawn[-1]
            size = effect.get("head_px", 18)
            tx, ty = tangent
            left = (tip[0]-tx*size-ty*size*.55, tip[1]-ty*size+tx*size*.55)
            right = (tip[0]-tx*size+ty*size*.55, tip[1]-ty*size-tx*size*.55)
            draw.polygon([(a*scale, b*scale) for a, b in (tip, left, right)], fill=color)
    elif kind == "burst":
        progress = age / max(1, length-1)
        expansion = 1 - (1-progress) ** 3
        rng = np.random.default_rng(effect.get("seed", 1))
        count = effect.get("count", 12)
        inner, outer = effect.get("inner_radius_px", 18), effect.get("radius", 120)
        for i in range(count):
            angle = i * math.tau / count + rng.uniform(-.06, .06)
            endpoint = inner + (outer-inner) * expansion * rng.uniform(.75, 1)
            begin = max(inner, endpoint - (outer-inner)*.28*(1-progress))
            a = (x + math.cos(angle)*begin, y + math.sin(angle)*begin)
            b = (x + math.cos(angle)*endpoint, y + math.sin(angle)*endpoint)
            draw.line(tuple(v*scale for p in (a, b) for v in p),
                      fill=(*rgb, round(color[3]*(1-progress))), width=width)
    elif kind == "progress":
        bar_width = effect["width_px"]
        y0 = y * scale
        draw.line((x*scale, y0, (x+bar_width)*scale, y0),
                  fill=(*rgb, round(color[3]*.18)), width=width)
        progress = (age + 1) / length
        draw.line((x*scale, y0, (x+bar_width*progress)*scale, y0),
                  fill=color, width=width)
    elif kind == "light_leak":
        # Gaussian light is evaluated at the actual canvas resolution, not a preview grid.
        yy, xx = np.ogrid[:h, :w]
        progress = age / max(1, length-1)
        dx, dy = effect.get("travel_px", [0, 0])
        cx, cy = x + dx*progress, y + dy*progress
        radius = effect.get("radius", 200)
        intensity = np.exp(-((xx-cx)**2 + (yy-cy)**2) / (2*radius**2))
        intensity *= opacity * math.sin(math.pi * progress) ** 2
        pixels = np.empty((h, w, 4), dtype=np.uint8)
        pixels[..., :3] = rgb
        pixels[..., 3] = np.rint(intensity*255).astype(np.uint8)
        return Image.fromarray(pixels, "RGBA")
    return layer.resize((w, h), Image.Resampling.LANCZOS)


def track(args):
    import cv2
    out = args.output_dir
    out.mkdir(parents=True, exist_ok=False)
    log = out / "ffprobe.log"
    with log.open("w") as stream:
        subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_streams",
                        "-of", "json", str(args.video)], stdout=stream, check=True)
    streams = json.loads(log.read_text())["streams"]
    video = next(s for s in streams if s["codec_type"] == "video")
    fps, count = Fraction(video["avg_frame_rate"]), int(video["nb_read_frames"])
    width, height = video["width"], video["height"]
    if Fraction(video["r_frame_rate"]) != fps:
        raise ValueError("点轨迹入口要求恒定fps，变速源先明确重采样")
    if not 0 <= args.start_frame < args.end_frame <= count:
        raise ValueError("源片轨迹窗口无效")
    if not 0 <= args.point[0] < width or not 0 <= args.point[1] < height:
        raise ValueError("初始点不在源画面")
    cap = cv2.VideoCapture(str(args.video))
    previous, point, rows = None, np.array([[args.point]], dtype=np.float32), []
    try:
        for frame in range(args.end_frame):
            ok, pixels = cap.read()
            if not ok:
                raise ValueError(f"源视频无法解码frame={frame}")
            if frame < args.start_frame:
                continue
            gray = cv2.cvtColor(pixels, cv2.COLOR_BGR2GRAY)
            error = 0.0
            if previous is not None:
                nxt, status, _ = cv2.calcOpticalFlowPyrLK(previous, gray, point, None,
                    winSize=(31, 31), maxLevel=3)
                if nxt is None or status is None or not status[0, 0]:
                    raise ValueError(f"实际点跟踪不可见frame={frame}")
                back, back_status, _ = cv2.calcOpticalFlowPyrLK(gray, previous, nxt, None,
                    winSize=(31, 31), maxLevel=3)
                if back is None or back_status is None or not back_status[0, 0]:
                    raise ValueError(f"反向点跟踪失败frame={frame}")
                error = float(np.linalg.norm(back - point))
                if not math.isfinite(error) or error > args.max_error:
                    raise ValueError(f"双向光流误差超限frame={frame}: {error}")
                point = nxt
            x, y = map(float, point[0, 0])
            if not math.isfinite(x + y) or not 0 <= x < width or not 0 <= y < height:
                raise ValueError(f"轨迹离开画面frame={frame}")
            rows.append({"source_frame": frame, "xy": [x, y], "forward_backward_error": error})
            previous = gray
    finally:
        cap.release()
    result = {"contract_version": "a2v.motion-track/1", "method": "opencv_lk_bidirectional",
              "source_video": {"path": str(args.video.resolve()), "sha256": sha(args.video),
                               "fps": str(fps), "width": width, "height": height, "count": count},
              "source_segment": {"start": args.start_frame, "end": args.end_frame},
              "max_error_px": args.max_error, "frames": rows,
              "semantic_identity": "not_verified", "occlusion": "not_supported"}
    save(out / "track.json", result)
    print(json.dumps({"track_path": str((out / "track.json").resolve()),
                      "track_sha256": sha(out / "track.json"), "count": len(rows)}))


def measure(args):
    """一次全片测量纹理点及其运动窗口；不做商品身份识别。"""
    import cv2
    out = args.output_dir
    out.mkdir(parents=True, exist_ok=False)
    with (out / "ffprobe.log").open("w") as stream:
        subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_streams",
                        "-of", "json", str(args.video)], stdout=stream, check=True)
    streams = json.loads((out / "ffprobe.log").read_text())["streams"]
    video = next(s for s in streams if s["codec_type"] == "video")
    fps, count = Fraction(video["avg_frame_rate"]), int(video["nb_read_frames"])
    width, height = video["width"], video["height"]
    if fps <= 0 or Fraction(video["r_frame_rate"]) != fps:
        raise ValueError("运动测量要求恒定正fps")
    if not all(math.isfinite(v) and v > 0 for v in
               (args.max_error, args.min_displacement, args.window_seconds)):
        raise ValueError("测量参数须为有限正数")
    minimum = max(3, math.ceil(float(fps) * 0.5))
    maximum = max(minimum, math.ceil(float(fps) * args.window_seconds))
    stride = max(1, round(float(fps) * 0.5))
    active, candidates, samples = [], [], []
    previous, decoded, seeded = None, 0, 0
    rejected = {"short": 0, "little_motion": 0, "invalid_tracking": 0}

    def finish(candidate, reason):
        rows = candidate["frames"]
        if reason == "invalid_tracking":
            rejected["invalid_tracking"] += 1
        if len(rows) < minimum:
            rejected["short"] += 1
            return
        xy = np.asarray([r["xy"] for r in rows])
        displacement = float(np.linalg.norm(xy[-1] - xy[0]))
        if displacement < args.min_displacement:
            rejected["little_motion"] += 1
            return
        candidate.update(displacement_px=displacement,
                         path_length_px=float(np.linalg.norm(np.diff(xy, axis=0), axis=1).sum()),
                         finish_reason=reason)
        candidates.append(candidate)

    cap = cv2.VideoCapture(str(args.video))
    try:
        for frame in range(count):
            ok, pixels = cap.read()
            if not ok:
                raise ValueError(f"源视频无法解码frame={frame}")
            decoded += 1
            gray = cv2.cvtColor(pixels, cv2.COLOR_BGR2GRAY)
            if active:
                points = np.asarray([[c["frames"][-1]["xy"]] for c in active], dtype=np.float32)
                nxt, status, _ = cv2.calcOpticalFlowPyrLK(
                    previous, gray, points, None, winSize=(31, 31), maxLevel=3)
                if nxt is None or status is None:
                    for candidate in active:
                        finish(candidate, "invalid_tracking")
                    active = []
                else:
                    back, back_status, _ = cv2.calcOpticalFlowPyrLK(
                        gray, previous, nxt, None, winSize=(31, 31), maxLevel=3)
                    continuing = []
                    for i, candidate in enumerate(active):
                        xy = nxt[i, 0]
                        error = float(np.linalg.norm(back[i] - points[i])) if back is not None else math.inf
                        valid = (bool(status[i, 0]) and back_status is not None and
                                 bool(back_status[i, 0]) and math.isfinite(error) and
                                 error <= args.max_error and np.isfinite(xy).all() and
                                 0 <= xy[0] < width and 0 <= xy[1] < height)
                        if not valid:
                            finish(candidate, "invalid_tracking")
                            continue
                        candidate["frames"].append({"source_frame": frame,
                            "xy": list(map(float, xy)), "forward_backward_error": error})
                        if len(candidate["frames"]) >= maximum:
                            finish(candidate, "window_complete")
                        else:
                            continuing.append(candidate)
                    active = continuing
            if frame % stride == 0:
                points = cv2.goodFeaturesToTrack(gray, maxCorners=80, qualityLevel=0.02,
                                                minDistance=12, blockSize=7)
                points = [] if points is None else points[:, 0]
                samples.append({"source_frame": frame, "texture_points": len(points)})
                for xy in points:
                    active.append({"seed_frame": frame, "frames": [{"source_frame": frame,
                        "xy": list(map(float, xy)), "forward_backward_error": 0.0}]})
                    seeded += 1
            previous = gray
        for candidate in active:
            finish(candidate, "source_end")
    finally:
        cap.release()
    source = {"path": str(args.video.resolve()), "sha256": sha(args.video),
              "fps": str(fps), "width": width, "height": height, "count": count}
    candidates.sort(key=lambda c: (c["displacement_px"], len(c["frames"])), reverse=True)
    measurement = {"contract_version": "a2v.motion-measurement/1",
        "source_video": source, "decoded_frames": decoded, "seed_samples": samples,
        "seeded_points": seeded, "qualified_windows": len(candidates), "rejected": rejected,
        "parameters": {"max_error_px": args.max_error, "min_displacement_px": args.min_displacement,
                       "window_seconds": args.window_seconds, "minimum_frames": minimum},
        "selection": "maximum_measured_endpoint_displacement_then_duration",
        "semantic_identity": "not_verified", "camera_motion_separation": "not_performed",
        "status": "ready" if candidates else "no_qualified_motion_window",
        "candidates": [{"start": c["frames"][0]["source_frame"],
                       "end": c["frames"][-1]["source_frame"] + 1,
                       "point": c["frames"][0]["xy"], "displacement_px": c["displacement_px"],
                       "path_length_px": c["path_length_px"], "finish_reason": c["finish_reason"]}
                      for c in candidates[:20]]}
    save(out / "measurement.json", measurement)
    if not candidates:
        raise ValueError("全片测量未取得满足参数的可见运动窗；详见measurement.json")
    selected = candidates[0]
    result = {"contract_version": "a2v.motion-track/1", "method": "opencv_lk_bidirectional",
        "source_video": source,
        "source_segment": {"start": selected["frames"][0]["source_frame"],
                           "end": selected["frames"][-1]["source_frame"] + 1},
        "max_error_px": args.max_error, "frames": selected["frames"],
        "semantic_identity": "not_verified", "occlusion": "not_supported",
        "measurement_path": str((out / "measurement.json").resolve()),
        "measurement_sha256": sha(out / "measurement.json")}
    save(out / "track.json", result)
    print(json.dumps({"track_path": str((out / "track.json").resolve()),
        "track_sha256": sha(out / "track.json"), "count": len(selected["frames"]),
        "source_segment": result["source_segment"],
        "measurement_path": result["measurement_path"],
        "measurement_sha256": result["measurement_sha256"]}, ensure_ascii=False))


def render(args):
    spec = json.loads(args.spec.read_text())
    if spec["contract_version"] != "a2v.overlay-job/1":
        raise ValueError("叠层规格版本无效")
    out = args.output_dir
    out.mkdir(parents=True, exist_ok=False)
    frames_dir = out / "frames"
    frames_dir.mkdir()
    canvas = spec["canvas"]
    w, h, count, fps = canvas["width"], canvas["height"], canvas["count"], Fraction(canvas["fps"])
    if any(type(v) is not int or v <= 0 for v in (w, h, count)) or fps <= 0:
        raise ValueError("canvas无效")
    target = spec["target_frames"]
    if target["start"] < 0 or target["end"] - target["start"] != count:
        raise ValueError("目标窗口与帧数不符")
    inputs, tracks, images, fonts, design_metrics, type_cache = {}, {}, {}, {}, [], {}

    def register(path, kind):
        path = Path(path).resolve()
        key = str(path)
        inputs[key] = {"path": key, "kind": kind, "sha256": sha(path)}
        return path

    for effect_index, effect in enumerate(spec["effects"]):
        window(effect["frames"], count)
        if effect["kind"] not in ("fui", "ring", "particles", "trail", "image", "light_sweep",
                                  *DESIGN_KINDS, *ACCENT_KINDS):
            raise ValueError("未知效果类型")
        anchor = effect["anchor"]
        if anchor["mode"] == "tracked_point":
            p = register(anchor["track_path"], "motion_track")
            if sha(p) != anchor["track_sha256"]:
                raise ValueError("轨迹hash不符")
            tr = json.loads(p.read_text())
            if tr["contract_version"] != "a2v.motion-track/1":
                raise ValueError("轨迹合同不符")
            source = register(tr["source_video"]["path"], "tracked_source_video")
            if sha(source) != tr["source_video"]["sha256"]:
                raise ValueError("实测轨迹绑定源视频已改变")
            nums = [r["source_frame"] for r in tr["frames"]]
            if nums != list(range(tr["source_segment"]["start"], tr["source_segment"]["end"])):
                raise ValueError("轨迹帧不连续")
            tracks[str(p)] = tr
        elif anchor["mode"] == "planned_path":
            rows = anchor["keyframes"]
            if not rows or any(b["frame"] <= a["frame"] for a, b in zip(rows, rows[1:])):
                raise ValueError("设计路径帧必须递增")
        elif anchor["mode"] != "screen":
            raise ValueError("未知坐标方式")
        if effect["kind"] == "image":
            p = register(effect["image_path"], "image")
            with Image.open(p) as im:
                images[str(p)] = im.convert("RGBA").copy()
        if effect.get("label"):
            p = register(effect["font_path"], "font")
            fonts[str(p)] = ImageFont.truetype(str(p), effect.get("font_size", 18))
        if effect["kind"] == "typography":
            type_cache[effect_index] = type_design.prepare(effect, register)
            design_metrics.append({"effect_index": effect_index, "kind": "typography",
                                   "render_scale": type_cache[effect_index]["scale"],
                                   "lines": type_cache[effect_index]["metrics"]})
        elif effect["kind"] in DESIGN_KINDS:
            design_metrics.append({"effect_index": effect_index,
                                   "kind": effect["kind"],
                                   **prepare_design(effect, register, fonts)})
        if effect["kind"] in ACCENT_KINDS:
            prepare_accent(effect)
    for region in spec.get("protected_regions", []):
        window(region["frames"], count)
        x0, y0, x1, y1 = region["rect_px"]
        if not 0 <= x0 < x1 <= w or not 0 <= y0 < y1 <= h:
            raise ValueError("保护区超出画布")

    def center(effect, frame):
        a = effect["anchor"]
        if a["mode"] == "screen":
            return tuple(a["xy"])
        if a["mode"] == "planned_path":
            return interpolate(a["keyframes"], frame, "frame")
        tr = tracks[str(Path(a["track_path"]).resolve())]
        use = a["source_use"]
        rate = Fraction(use.get("rate", "1/1"))
        if rate <= 0:
            raise ValueError("源使用速率必须正数")
        at = Fraction(use["start_frame"]) + Fraction(frame) * Fraction(tr["source_video"]["fps"]) * rate / fps
        x, y = interpolate(tr["frames"], at, "source_frame")
        return x * w / tr["source_video"]["width"], y * h / tr["source_video"]["height"]

    rows, visible, transparent = [], False, False
    for f in range(count):
        image = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        for effect_index, e in enumerate(spec["effects"]):
            start, end = window(e["frames"], count)
            if not start <= f < end:
                continue
            layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            d = ImageDraw.Draw(layer)
            x, y = center(e, f)
            age, length = f - start, end - start
            fade = e.get("fade_frames", 0)
            opacity = e.get("opacity", 0.8)
            if not 0 <= opacity <= 1 or fade < 0:
                raise ValueError("opacity/fade无效")
            if fade:
                opacity *= min(1.0, (age + 1) / fade, (length - age) / fade)
            rgb = ImageColor.getrgb(e.get("color", "#56dfff"))
            color = (*rgb[:3], round(255 * opacity))
            r = e.get("radius", 30)
            kind = e["kind"]
            if kind == "typography":
                layer = type_design.draw(e, type_cache[effect_index], x, y, w, h, opacity, age, length)
            elif kind in DESIGN_KINDS:
                layer = draw_design(e, x, y, w, h, fonts, opacity, age, length)
            elif kind in ACCENT_KINDS:
                layer = draw_accent(e, x, y, w, h, opacity, age, length)
            elif kind == "ring":
                rr = r * (0.7 + 0.3 * math.sin(age * 0.15))
                d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=color, width=2)
                d.line((x - 6, y, x + 6, y), fill=color, width=1)
                d.line((x, y - 6, x, y + 6), fill=color, width=1)
            elif kind == "fui":
                for cx, cy, sx, sy in ((x-r,y-r,1,1),(x+r,y-r,-1,1),(x-r,y+r,1,-1),(x+r,y+r,-1,-1)):
                    d.line((cx, cy + sy * 18, cx, cy, cx + sx * 28, cy), fill=color, width=2)
                d.arc((x-r*.8,y-r*.8,x+r*.8,y+r*.8), age*2, age*2+70, fill=color, width=2)
                if e.get("label"):
                    d.text((x-r,y-r-25), e["label"], font=fonts[str(Path(e["font_path"]).resolve())], fill=color)
            elif kind == "particles":
                rng = np.random.default_rng(e.get("seed", 1))
                life = e.get("life_frames", 18)
                if life <= 0:
                    raise ValueError("粒子life_frames须正数")
                for _ in range(e.get("count", 20)):
                    phase, angle, speed = rng.uniform(0, life), rng.uniform(0, math.tau), rng.uniform(.4, 1)
                    t = (age + phase) % life / life
                    spread = e.get("spread", r) * t * speed
                    px, py = x+math.cos(angle)*spread, y+math.sin(angle)*spread
                    rr = max(1, e.get("particle_radius", 3) * (1-t))
                    d.ellipse((px-rr,py-rr,px+rr,py+rr), fill=(*rgb[:3], round(color[3]*(1-t))))
            elif kind == "trail":
                tail = e.get("tail_frames", 12)
                for back in range(min(age, tail), 0, -1):
                    ax, ay = center(e, f-back)
                    bx, by = center(e, f-back+1)
                    d.line((ax,ay,bx,by), fill=(*rgb[:3], round(color[3]*(1-back/(tail+1)))), width=3)
            elif kind == "image":
                art = images[str(Path(e["image_path"]).resolve())].copy()
                aw = e.get("width_px", art.width)
                art = art.resize((aw, max(1, round(art.height*aw/art.width))), Image.Resampling.LANCZOS)
                art = art.rotate(e.get("rotation_deg", 0), resample=Image.Resampling.BICUBIC, expand=True)
                art.putalpha(art.getchannel("A").point(lambda a: round(a * opacity)))
                layer.alpha_composite(art, (round(x-art.width/2), round(y-art.height/2)))
            elif kind == "light_sweep":
                dx = (age / max(1, length-1) - .5) * r * 2
                d.line((x+dx-20,y-r,x+dx+20,y+r), fill=color, width=e.get("width_px", 12))
                layer = layer.filter(ImageFilter.GaussianBlur(e.get("blur_px", 6)))
            image.alpha_composite(layer)
        for region in spec.get("protected_regions", []):
            a, b = window(region["frames"], count)
            if a <= f < b:
                x0, y0, x1, y1 = region["rect_px"]
                image.paste((0, 0, 0, 0), (x0, y0, x1, y1))
        p = frames_dir / f"{f:06d}.png"
        image.save(p)
        minimum, maximum = image.getchannel("A").getextrema()
        visible |= maximum > 0
        transparent |= minimum < 255
        rows.append({"local_frame": f, "frame": f, "path": str(p.resolve()), "bytes": p.stat().st_size,
                     "sha256": sha(p), "alpha_min": minimum, "alpha_max": maximum})
    if not visible or not transparent:
        raise ValueError("透明层需有实际可见内容与透明像素")
    manifest = {"contract_version": "a2v.source-frames/1", **canvas, "fps": str(fps),
                "pixel_mode": "RGBA", "alpha_mode": "straight", "frames": rows}
    save(out / "source-frame-manifest.json", manifest)
    result = {"contract_version": "a2v.overlay-result/1", "layer_id": spec["layer_id"],
              "purpose": spec["purpose"], "spec_path": str(args.spec.resolve()), "spec_sha256": sha(args.spec),
               "target_frames": target, "result_path": str((out / "result.json").resolve()),
               "frame_manifest": str((out / "source-frame-manifest.json").resolve()),
               "frame_manifest_sha256": sha(out / "source-frame-manifest.json"),
              "alpha_mode": "straight", "inputs": list(inputs.values()),
              "effect_kinds": sorted({e["kind"] for e in spec["effects"]}),
              "design_metrics": design_metrics,
              "protection": spec.get("protected_regions", []), "decode_status": "pass",
              "occlusion": "screen_foreground", "visual_review": "not_requested"}
    save(out / "result.json", result)
    print(json.dumps({**result, "result_sha256": sha(out / "result.json")}, ensure_ascii=False))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="command", required=True)
    r = subs.add_parser("render")
    r.add_argument("--spec", type=Path, required=True)
    r.add_argument("--output-dir", type=Path, required=True)
    t = subs.add_parser("track")
    t.add_argument("--video", type=Path, required=True)
    t.add_argument("--start-frame", type=int, required=True)
    t.add_argument("--end-frame", type=int, required=True)
    t.add_argument("--point", type=float, nargs=2, required=True)
    t.add_argument("--max-error", type=float, default=1.5)
    t.add_argument("--output-dir", type=Path, required=True)
    m = subs.add_parser("measure")
    m.add_argument("--video", type=Path, required=True)
    m.add_argument("--max-error", type=float, default=1.5)
    m.add_argument("--min-displacement", type=float, default=5.0)
    m.add_argument("--window-seconds", type=float, default=1.5)
    m.add_argument("--output-dir", type=Path, required=True)
    args = p.parse_args()
    {"render": render, "track": track, "measure": measure}[args.command](args)


if __name__ == "__main__":
    main()
