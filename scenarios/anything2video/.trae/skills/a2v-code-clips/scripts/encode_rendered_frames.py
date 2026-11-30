"""将当前renderer已输出的0起PNG序列正常编码并保存测量。"""
import argparse
import json
from pathlib import Path
from media_frames import encode_frames

p = argparse.ArgumentParser(description=__doc__)
for key in ("frames", "output", "evidence"):
    p.add_argument("--"+key, type=Path, required=True)
for key in ("count", "width", "height"):
    p.add_argument("--"+key, type=int, required=True)
p.add_argument("--fps", required=True)
a = p.parse_args()
result = encode_frames(a.frames, a.output, a.evidence, a.count, a.width, a.height, a.fps)
destination = a.evidence / "capture-result.json"
destination.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n")
print(json.dumps({"result_path":str(destination),**result},ensure_ascii=False))
