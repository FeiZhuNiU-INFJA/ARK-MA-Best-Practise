"""真实字形的离屏排版与确定性字效；由本目录render入口消费。"""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFont


ENTRANCES = ("fade", "mask_reveal", "tracking_settle", "outline_fill", "stamp", "sheen")
SURFACES = ("solid", "outline", "gradient", "highlight", "badge")


def rgba(value):
    return ImageColor.getcolor(value, "RGBA")


def gradient(size, colors):
    left, right = map(rgba, colors)
    t = np.linspace(0, 1, size[0], dtype=np.float64)[None, :, None]
    pixels = np.rint(np.asarray(left)[None, None, :] * (1-t) +
                     np.asarray(right)[None, None, :] * t).astype(np.uint8)
    return Image.fromarray(np.broadcast_to(pixels, (size[1], size[0], 4)).copy(), "RGBA")


def ink(text, font, cfg, scale, surface):
    stroke = round(cfg.get("stroke_px", 2) * scale)
    bbox = font.getbbox(text, stroke_width=stroke)
    pad = round(cfg.get("pad_px", 8) * scale)
    size = (bbox[2]-bbox[0]+pad*2, bbox[3]-bbox[1]+pad*2)
    mask = Image.new("L", size)
    draw = ImageDraw.Draw(mask)
    position = (pad-bbox[0], pad-bbox[1])
    draw.text(position, text, font=font, fill=255)
    outer = Image.new("L", size)
    ImageDraw.Draw(outer).text(position, text, font=font, fill=255,
                              stroke_width=stroke, stroke_fill=255)
    border = ImageChops.subtract(outer, mask)
    plane = Image.new("RGBA", size)
    outline = Image.new("RGBA", size, rgba(cfg.get("stroke_color", "#17232D")))
    outline.putalpha(ImageChops.multiply(border, outline.getchannel("A")))
    if surface in ("highlight", "badge"):
        bd = ImageDraw.Draw(plane)
        bg = rgba(cfg.get("background_color", "#F3BC4A" if surface == "highlight" else "#17232D"))
        if surface == "highlight":
            bd.rounded_rectangle((0, 0, size[0]-1, size[1]-1),
                                 radius=scale*3, fill=bg)
        else:
            bd.rounded_rectangle((0, 0, size[0]-1, size[1]-1),
                                 radius=cfg.get("corner_px", 10)*scale, fill=bg,
                                 outline=rgba(cfg.get("background_stroke_color", "#6D8394")),
                                 width=max(1, round(1.5*scale)))
    fill = gradient(size, cfg.get("gradient_colors", ["#FFE8AF", "#E1A55D"])) if surface == "gradient" else Image.new("RGBA", size, rgba(cfg.get("color", "#F2EFE9")))
    fill.putalpha(ImageChops.multiply(mask, fill.getchannel("A")))
    if surface != "outline":
        plane.alpha_composite(fill)
    if stroke and surface not in ("highlight", "badge"):
        plane.alpha_composite(outline)
    return {"plane": plane, "fill": fill, "outline": outline, "mask": mask,
            "offset": (bbox[0]-pad, bbox[1]-pad), "bbox": bbox}


def prepare(effect, register):
    scale = effect.get("render_scale", 2)
    if type(scale) is not int or scale not in (1, 2):
        raise ValueError("typography.render_scale须为1或2")
    cfg = effect.get("typography", {})
    entrance = cfg.get("entrance", "mask_reveal")
    if entrance not in ENTRANCES:
        raise ValueError("typography.entrance无效")
    enter, leave = cfg.get("enter_frames", 12), cfg.get("exit_frames", 8)
    if any(type(v) is not int or v < 0 for v in (enter, leave)):
        raise ValueError("typography出入场帧数须为非负整数")
    length = effect["frames"]["end"] - effect["frames"]["start"]
    hold = cfg.get("min_hold_frames", 12)
    if type(hold) is not int or hold < 1 or enter+leave+hold > length:
        raise ValueError("字效须给完整入场、落稳阅读和清退时间")
    for key, default, maximum in (("stroke_px", 2, 12), ("pad_px", 8, 80),
                                  ("tracking_px", 16, 80)):
        value = cfg.get(key, default)
        if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= maximum:
            raise ValueError(f"typography.{key}数值无效")
    if not isinstance(effect.get("lines"), list) or not effect["lines"]:
        raise ValueError("typography须有非空lines")
    records, metrics = [], []
    for line in effect["lines"]:
        text, size = line["text"], line["size_px"]
        if not isinstance(text, str) or not text or "\n" in text:
            raise ValueError("typography每行须为非空单行原文")
        if type(size) is not int or size <= 0:
            raise ValueError("typography字号须为正整数")
        align = line.get("align", "left")
        if align not in ("left", "center", "right") or len(line.get("offset_px", [0, 0])) != 2:
            raise ValueError("typography行坐标或对齐无效")
        override = line.get("typography", {})
        if not isinstance(override, dict) or set(override)-{
                "surface", "background_color", "background_stroke_color",
                "gradient_colors", "stroke_color"}:
            raise ValueError("逐行typography只允许表面与颜色覆盖，尺寸/运动在effect统一给")
        local = {**cfg, **override}
        surface = local.get("surface", "solid")
        if surface not in SURFACES:
            raise ValueError("typography.surface无效")
        local["color"] = line.get("color", cfg.get("color", effect.get(
            "color", "#17232D" if surface == "highlight" else "#F2EFE9")))
        if len(local.get("gradient_colors", ["#FFE8AF", "#E1A55D"])) != 2:
            raise ValueError("gradient_colors须为两个颜色")
        path = register(line["font_path"], "font")
        font = ImageFont.truetype(str(path), size*scale)
        box = font.getbbox(text)
        width = (box[2]-box[0])/scale
        expanded = width + max(0, len(text)-1)*cfg.get("tracking_px", 16) if entrance == "tracking_settle" else width
        if expanded + 2*local.get("pad_px", 8) + 2*local.get("stroke_px", 2) > line["max_width_px"]:
            raise ValueError(f"字效实际墨迹/字距/边界超出max_width_px：{text!r}")
        record = {"line": line, "box": box, "width": width*scale,
                  "art": ink(text, font, local, scale, surface)}
        if entrance == "tracking_settle":
            record["glyphs"] = [ink(g, font, local, scale, surface) for g in text]
            record["advances"] = [font.getlength(text[:i]) for i in range(len(text))]
        records.append(record)
        metrics.append({"text": text, "font_path": str(Path(path).resolve()), "size_px": size,
                        "ink_width_px": width, "animated_bound_width_px": expanded,
                        "max_width_px": line["max_width_px"], "surface": surface,
                        "entrance": entrance, "min_hold_frames": hold})
    return {"scale": scale, "cfg": cfg, "records": records, "metrics": metrics}


def attenuate(image, amount):
    image = image.copy()
    image.putalpha(image.getchannel("A").point(lambda a: round(a*amount)))
    return image


def draw(effect, prepared, x, y, w, h, opacity, age, length):
    scale, cfg = prepared["scale"], prepared["cfg"]
    entrance = cfg.get("entrance", "mask_reveal")
    enter, leave = cfg.get("enter_frames", 12), cfg.get("exit_frames", 8)
    u = min(1., (age+1)/enter) if enter else 1.
    eased = 1-(1-u)**3
    exit_alpha = min(1., (length-age)/leave) if leave else 1.
    group = Image.new("RGBA", (w*scale, h*scale))
    for record in prepared["records"]:
        line, box = record["line"], record["box"]
        offset = line.get("offset_px", [0, 0])
        tx, ty = (x+offset[0])*scale, (y+offset[1])*scale
        align = {"left": 0, "center": .5, "right": 1}[line.get("align", "left")]
        tx -= record["width"]*align
        # Coordinates are actual ink tops, consistent with the older text contract.
        art = record["art"]
        px, py = tx-box[0]+art["offset"][0], ty-box[1]+art["offset"][1]
        plane = art["plane"].copy()
        if entrance == "mask_reveal" and u < 1:
            cut = round(plane.width*eased)
            plane.paste((0, 0, 0, 0), (cut, 0, plane.width, plane.height))
        elif entrance == "outline_fill":
            plane = art["outline"].copy()
            plane.alpha_composite(attenuate(art["fill"], max(0., min(1., (u-.35)/.65))))
        elif entrance == "tracking_settle" and u < 1:
            spacing = cfg.get("tracking_px", 16)*scale*(1-eased)
            tx -= (len(line["text"])-1)*spacing*align
            for i, glyph in enumerate(record["glyphs"]):
                gx = tx-box[0]+record["advances"][i]+i*spacing+glyph["offset"][0]
                gy = ty-box[1]+glyph["offset"][1]
                group.alpha_composite(attenuate(glyph["plane"], opacity*exit_alpha*u),
                                      (round(gx), round(gy)))
            continue
        elif entrance == "stamp" and u < 1:
            zoom = 1 + .16*math.exp(-5*u)*math.cos(2*math.pi*u)
            original = plane.size
            plane = plane.resize((max(1, round(plane.width*zoom)), max(1, round(plane.height*zoom))),
                                 Image.Resampling.LANCZOS)
            plane = plane.rotate(-3*(1-eased), Image.Resampling.BICUBIC, expand=True)
            px -= (plane.width-original[0])/2
            py -= (plane.height-original[1])/2
        elif entrance == "sheen":
            # One glyph-clipped sweep. It finishes before the stable reading period.
            center = (-.25+1.5*u)*plane.width
            axis = np.arange(plane.width)[None, :]
            alpha = np.exp(-((axis-center)/max(1, plane.width*.07))**2)*130*math.sin(math.pi*u)
            sweep = Image.new("RGBA", plane.size, (255, 255, 240, 255))
            sweep_alpha = Image.fromarray(np.broadcast_to(np.rint(alpha).astype(np.uint8),
                                           (plane.height, plane.width)).copy(), "L")
            sweep.putalpha(ImageChops.multiply(sweep_alpha, art["mask"]))
            plane.alpha_composite(sweep)
        fade = u if entrance in ("fade", "stamp", "sheen", "outline_fill") else 1.
        group.alpha_composite(attenuate(plane, opacity*exit_alpha*fade), (round(px), round(py)))
    if scale != 1:
        group = group.resize((w, h), Image.Resampling.LANCZOS)
    return group
