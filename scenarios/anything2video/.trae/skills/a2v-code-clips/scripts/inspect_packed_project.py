"""在已迁移且外部输入路径不存在的真实工程中读取打包字节。"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
    manifest = json.loads(args.manifest.read_text())
    observed = []
    for item in manifest["assets"]:
        collection = bpy.data.images if item["kind"] == "image" else bpy.data.fonts
        block = collection[item["name"]]
        packed = block.packed_file
        actual = hashlib.sha256(bytes(packed.data)).hexdigest() if packed else None
        observed.append({
            "kind": item["kind"], "name": item["name"],
            "source_path_exists": Path(item["source_path"]).exists(),
            "packed": packed is not None, "sha256": actual,
            "matches_manifest": actual == item["sha256"],
        })
    texts = [{"name": o.name, "body": o.data.body, "font": o.data.font.name}
             for o in bpy.data.objects if o.type == "FONT"]
    report = {"blend": bpy.data.filepath, "assets": observed, "texts": texts}
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
