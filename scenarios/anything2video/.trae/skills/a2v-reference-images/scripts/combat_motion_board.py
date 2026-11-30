"""独立绘制PNG与可编辑SVG；不生成视频、不调用其他技能。"""
import argparse
from fractions import Fraction
import hashlib
from html import escape
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("spec", "font", "output", "source", "evidence"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    spec = json.loads(args.spec.read_text())
    if spec["contract_version"] != "a2v.motion-board/1":
        raise ValueError("动作板合同版本不符")
    width, height = spec["canvas_px"]
    panels = spec["panels"]
    fps = Fraction(spec["clock"]["fps"])
    count = spec["clock"]["count"]
    if (width, height) != (1920, 1080) or len(panels) != 6 or fps <= 0 or count <= 0:
        raise ValueError("此六格入口要求1920×1080及完整正数时钟")
    if not math.isclose(count / float(fps), spec["clock"]["duration_s"]):
        raise ValueError("时钟不一致")
    times = [panel["at_s"] for panel in panels]
    if times != sorted(set(times)) or times[0] < 0 or times[-1] >= count / float(fps):
        raise ValueError("关键姿态时序不合法")
    fonts = {size: ImageFont.truetype(str(args.font), size) for size in (18, 22, 26)}
    image = Image.new("RGB", (width, height), "#fbfbf7")
    draw = ImageDraw.Draw(image)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
           '<rect width="1920" height="1080" fill="#fbfbf7"/>']
    lengths = {}

    def text(point, value, size=22, color="#222832"):
        draw.text(point, value, font=fonts[size], fill=color)
        svg.append(f'<text x="{point[0]}" y="{point[1]+size}" font-size="{size}" fill="{color}" font-family="sans-serif">{escape(value)}</text>')

    def line(a, b, color, weight=5, style="solid"):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        if style == "solid" or length == 0:
            draw.line([a, b], fill=color, width=weight)
            dash = ""
        else:
            on, off = (12, 8) if style == "dash" else (3, 8)
            for start in range(0, int(length), on + off):
                end = min(length, start + on)
                draw.line([(a[0]+dx*start/length, a[1]+dy*start/length),
                           (a[0]+dx*end/length, a[1]+dy*end/length)], fill=color, width=weight)
            dash = f' stroke-dasharray="{on} {off}"'
        svg.append(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="{color}" stroke-width="{weight}" stroke-linecap="round"{dash}/>')

    def circle(center, radius, color):
        draw.ellipse((center[0]-radius, center[1]-radius, center[0]+radius, center[1]+radius), outline=color, width=5)
        svg.append(f'<circle cx="{center[0]}" cy="{center[1]}" r="{radius}" fill="none" stroke="{color}" stroke-width="5"/>')

    for index, panel in enumerate(panels):
        origin_x, origin_y = (index % 3) * 640, (index // 3) * 540
        line((origin_x+14, origin_y+12), (origin_x+626, origin_y+12), "#c9cdd2", 2)
        text((origin_x+24, origin_y+24), f'{index+1:02d} · {panel["at_s"]:.2f}s · {panel["label"]}', 26)
        text((origin_x+24, origin_y+64), panel["support"], 18)

        def point(pair):
            if len(pair) != 2 or any(not 0 <= value <= 1 for value in pair):
                raise ValueError("面板归一化坐标越界")
            return origin_x+40+pair[0]*560, origin_y+100+pair[1]*380

        line(point((0.03, 0.85)), point((0.97, 0.85)), "#a5abb2", 2)
        if {actor["id"] for actor in panel["actors"]} != {"A", "B"}:
            raise ValueError("每格须明确A/B双方")
        for actor in panel["actors"]:
            color = "#255ba5" if actor["id"] == "A" else "#b54a3b"
            hip = point(actor["hip"])
            shoulder = (hip[0], hip[1]-75)
            head = (shoulder[0], shoulder[1]-43)
            hand = point(actor["hand"])
            sign = 1 if actor["id"] == "A" else -1
            elbow = ((shoulder[0]+hand[0])/2-sign*17, (shoulder[1]+hand[1])/2+23)
            guard = (shoulder[0]+sign*22, shoulder[1]+38)
            circle(head, 18, color)
            line((head[0], head[1]+18), hip, color, 7)
            line(shoulder, elbow, color)
            line(elbow, hand, color)
            line(shoulder, (shoulder[0]-sign*19, shoulder[1]+24), color)
            line((shoulder[0]-sign*19, shoulder[1]+24), guard, color)
            for foot_data in actor["feet"]:
                foot = point(foot_data)
                knee = ((hip[0]+foot[0])/2+sign*10, (hip[1]+foot[1])/2)
                line(hip, knee, color, 6)
                line(knee, foot, color, 6)
                line((foot[0]-12, foot[1]), (foot[0]+12, foot[1]), color, 6)
            weapon = actor["weapon"]
            old_length = lengths.setdefault(actor["id"], weapon["length_px"])
            if old_length != weapon["length_px"] or old_length <= 0:
                raise ValueError("同一角色刃长须固定")
            angle = math.radians(weapon["angle_deg"])
            tip = hand[0]+old_length*math.cos(angle), hand[1]+old_length*math.sin(angle)
            line(hand, tip, "#252a31", 7)
            text((head[0]-9, head[1]-42), actor["id"], 22, color)
        for arrow in panel["arrows"]:
            a, b = point(arrow["from"]), point(arrow["to"])
            styles = {"attack": ("#252a31", "solid"), "response": ("#b54a3b", "dash"), "camera": ("#57805e", "dot")}
            color, style = styles[arrow["style"]]
            line(a, b, color, 3, style)
            angle = math.atan2(b[1]-a[1], b[0]-a[0])
            for delta in (-0.5, 0.5):
                line(b, (b[0]-15*math.cos(angle+delta), b[1]-15*math.sin(angle+delta)), color, 3)
        if panel["contact"] is not None:
            x, y = point(panel["contact"])
            for dx, dy in ((12, 0), (0, 12), (9, 9), (9, -9)):
                line((x-dx, y-dy), (x+dx, y+dy), "#d29425", 3)
    text((28, 1050), "实线：进攻路径   虚线：响应   点线：机位   ✳：设计接触    秒数为设计时钟；颜色不提供身份", 18)
    svg.append("</svg>")
    for path in (args.output, args.source, args.evidence):
        path.parent.mkdir(parents=True, exist_ok=True)
    image.save(args.output, format="PNG")
    args.source.write_text("\n".join(svg)+"\n")
    with Image.open(args.output) as saved:
        saved.load()
        actual = {"width": saved.width, "height": saved.height, "mode": saved.mode}
    report = {
        "contract_version": "a2v.motion-board-result/1",
        "purpose": spec["purpose"], "consumer_job_ids": spec["consumer_job_ids"],
        "png": {"path": str(args.output), "sha256": digest(args.output), **actual},
        "source": {"path": str(args.source), "sha256": digest(args.source)},
        "spec": {"path": str(args.spec), "sha256": digest(args.spec)},
        "font": {"path": str(args.font), "sha256": digest(args.font)},
        "panel_count": len(panels), "clock": spec["clock"], "camera_side": spec["camera_side"],
        "rigid_weapon_lengths_px": lengths,
        "visual_review": "not_requested", "continuous_motion_measured": False
    }
    args.evidence.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")
    print(json.dumps({"result_path": str(args.evidence), "png_path": str(args.output)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
