"""在同一Blender进程中执行完整构建源码，打包实际贴图/字体并保存工程。"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import runpy
import sys

import bpy


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--script", type=Path, required=True)
    parser.add_argument("--blend", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("build_args", nargs=argparse.REMAINDER)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    source = args.script.resolve(strict=True)
    output = args.blend.resolve()
    manifest = args.manifest.resolve()
    source_args = args.build_args[1:] if args.build_args[:1] == ["--"] else args.build_args
    sys.argv = [str(source), "--", *source_args]
    runpy.run_path(str(source), run_name="__main__")
    assets = []
    blocks = [
        ("image", block) for block in bpy.data.images
        if block.source == "FILE" and block.filepath
    ] + [
        ("font", block) for block in bpy.data.fonts
        if block.filepath and block.filepath != "<builtin>"
    ]
    for kind, block in blocks:
        if block.library is not None:
            raise ValueError(f"当前单文件工程须使用本地资产：{block.name}")
        actual = Path(bpy.path.abspath(block.filepath)).resolve(strict=True)
        content = actual.read_bytes()
        if not content:
            raise ValueError(f"空资产：{actual}")
        block.filepath = str(actual)
        assets.append({
            "kind": kind, "name": block.name, "source_path": str(actual),
            "bytes": len(content), "sha256": sha(content),
        })
    result = bpy.ops.file.pack_all()
    if result != {"FINISHED"}:
        raise RuntimeError(f"资产打包未完成：{result}")
    for item, (_, block) in zip(assets, blocks):
        packed = block.packed_file
        if packed is None or sha(bytes(packed.data)) != item["sha256"]:
            raise ValueError(f"打包资产字节不符：{block.name}")
        item["packed"] = True
        item["packed_bytes"] = packed.size
    output.parent.mkdir(parents=True, exist_ok=True)
    saved = bpy.ops.wm.save_as_mainfile(
        filepath=str(output), relative_remap=False, check_existing=False,
    )
    if saved != {"FINISHED"}:
        raise RuntimeError(f"工程保存未完成：{saved}")
    report = {
        "contract_version": "a2v.blender-project-assets/1",
        "status": "ready", "observed_at": datetime.now(timezone.utc).isoformat(),
        "script": str(source), "script_sha256": sha(source.read_bytes()),
        "blend": str(output), "blend_sha256": sha(output.read_bytes()),
        "assets": assets,
        "scope": "当前本地FILE贴图与外部字体的实际字节打包；缓存、序列、链接库另行登记",
    }
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"project_assets_path": str(manifest), **report}, ensure_ascii=False))


if __name__ == "__main__":
    main()
