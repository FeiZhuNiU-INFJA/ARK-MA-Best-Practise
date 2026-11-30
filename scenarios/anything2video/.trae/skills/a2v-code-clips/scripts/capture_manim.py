"""在MA用预装Manim Cairo渲染独立Scene，保存真实PNG、电影与测量。"""
import argparse
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import runpy
import sys

from manim import config, tempconfig
from media_frames import encode_frames


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("script", "frames", "media", "output", "evidence"):
        p.add_argument("--"+key, type=Path, required=True)
    p.add_argument("--scene", required=True)
    for key in ("width", "height", "count"):
        p.add_argument("--"+key, type=int, required=True)
    p.add_argument("--fps", required=True)
    a = p.parse_args()
    fps = Fraction(a.fps)
    if min(a.width,a.height,a.count) <= 0 or fps <= 0:
        raise ValueError("尺寸、帧数和fps须为正数")
    a.frames.mkdir(parents=True, exist_ok=True)
    a.evidence.mkdir(parents=True, exist_ok=True)
    if list(a.frames.glob("*.png")) or a.output.exists():
        raise ValueError("新版本帧目录与电影路径须为空")
    source = a.script.resolve(strict=True)
    with tempconfig({"pixel_width":a.width,"pixel_height":a.height,"frame_rate":float(fps),
                     "renderer":"cairo","media_dir":str(a.media.resolve()),
                     "disable_caching":True,"format":"png","write_to_movie":False,
                     "save_last_frame":False,"zero_pad":6,
                     "output_file":"scene","verbosity":"INFO"}):
        namespace = runpy.run_path(str(source),run_name="a2v_manim_scene")
        scene_type = namespace.get(a.scene)
        if scene_type is None:
            raise ValueError("完整源文件缺指定Scene")
        scene = scene_type()
        scene.render()
        image_path = Path(scene.renderer.file_writer.image_file_path)
        native_images = image_path.parent
    # 文件编号按本次实际输出排序，不猜缓存电影或目录名。
    candidates = sorted(native_images.glob(image_path.stem + "[0-9]*.png"))
    if len(candidates) != a.count:
        raise ValueError(f"实际Manim PNG数量{len(candidates)}与计划{a.count}不符；{native_images}")
    rows = []
    for index, candidate in enumerate(candidates):
        target = a.frames / f"{index:06d}.png"
        target.write_bytes(candidate.read_bytes())
        rows.append({"frame":index,"source":str(candidate),"path":str(target)})
    measured = encode_frames(a.frames,a.output,a.evidence,a.count,a.width,a.height,a.fps)
    result = {"observed_at":datetime.now(timezone.utc).isoformat(),"implementation":"manim","renderer":"cairo",
              "source":str(source),"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
              "native_images":str(native_images),"frame_map":rows,**measured}
    target = a.evidence / "capture-result.json"
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"result_path":str(target),**result},ensure_ascii=False))


if __name__ == "__main__":
    main()
