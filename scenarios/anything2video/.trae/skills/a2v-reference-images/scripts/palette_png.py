#!/usr/bin/env python3
"""Draw exact sRGB swatches on MA; no image-model color approximation."""
import argparse
import hashlib
import json
from pathlib import Path
import re


def render(input_path, output_path, font_path, evidence_path):
    from PIL import Image, ImageDraw, ImageFont
    spec = json.loads(Path(input_path).read_text())
    palette = spec["palette"]
    if not 2 <= len(palette) <= 8:
        raise ValueError("色卡须有2–8个确切色块")
    if len({x["name"] for x in palette}) != len(palette):
        raise ValueError("色块名称重复")
    for color in palette:
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", color["hex"]):
            raise ValueError("需六位sRGB hex")
        if not 0 < color["weight"] <= 1 or not color["role"]:
            raise ValueError("色块缺用途或合法比例")
    if abs(sum(c["weight"] for c in palette) - 1) > 1e-6:
        raise ValueError("色块相对比例之和须为1")
    font_path = Path(font_path).resolve(strict=True)
    width, height = spec.get("canvas_px", [1600, 720])
    if width < 800 or height < 600:
        raise ValueError("画布太小，色卡标签无法可靠阅读")
    font = ImageFont.truetype(str(font_path), 28)
    small = ImageFont.truetype(str(font_path), 20)
    image = Image.new("RGB", (width, height), "#F5F5F2")
    draw = ImageDraw.Draw(image)
    draw.text((36, 24), spec["look_id"] + "  " + spec["name"], font=font, fill="#20252A")
    left, right, top, bottom = 36, width - 36, 112, 384
    centers = []
    cumulative = 0.0
    for index, color in enumerate(palette):
        x0 = left + round((right - left) * cumulative)
        cumulative += color["weight"]
        x1 = right if index == len(palette) - 1 else left + round((right - left) * cumulative)
        if x1 <= x0:
            raise ValueError("色块比例过小，不能形成像素；须增大画布或修改比例")
        draw.rectangle((x0, top, x1 - 1, bottom), fill=color["hex"])
        centers.append({"name": color["name"], "hex": color["hex"].upper(),
                        "center_px": [(x0 + x1 - 1) // 2, (top + bottom) // 2]})
    text_y = 402
    for index, color in enumerate(palette):
        column, row = index % 2, index // 2
        x, y = 36 + column * ((width - 72) // 2), text_y + row * 53
        label = f"{color['name']}  {color['hex'].upper()}  {round(color['weight'] * 100)}%  {color['role']}"
        draw.text((x, y), label, font=small, fill="#20252A")
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path, format="PNG")
    with Image.open(output_path) as decoded:
        decoded.load()
        for color in centers:
            rgb = tuple(int(color["hex"][i:i + 2], 16) for i in (1, 3, 5))
            if decoded.getpixel(tuple(color["center_px"])) != rgb:
                raise ValueError("导出色块像素与指定hex不同")
    evidence = {"look_id": spec["look_id"], "path": str(output_path),
                "sha256": hashlib.sha256(output_path.read_bytes()).hexdigest(),
                "width": width, "height": height, "format": "PNG", "color_space": "sRGB",
                "font_path": str(font_path), "font_sha256": hashlib.sha256(font_path.read_bytes()).hexdigest(),
                "input_sha256": hashlib.sha256(Path(input_path).read_bytes()).hexdigest(),
                "swatches": centers, "exact_center_pixels": True, "visual_review": "not_requested"}
    evidence_path = Path(evidence_path)
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    evidence_path.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(evidence, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--font", required=True)
    parser.add_argument("--evidence", required=True)
    args = parser.parse_args()
    render(args.spec, args.output, args.font, args.evidence)
