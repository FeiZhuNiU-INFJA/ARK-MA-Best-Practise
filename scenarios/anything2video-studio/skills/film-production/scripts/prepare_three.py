#!/usr/bin/env python3
"""为影片源码准备固定版本的 Three.js 和 glTF、HDR 加载器。"""
import argparse
import fcntl
import os
from pathlib import Path
import shutil
import subprocess


VERSION = "0.180.0"
FILES = {
    "build/three.module.min.js": "three.module.min.js",
    "build/three.core.min.js": "three.core.min.js",
    "examples/jsm/loaders/GLTFLoader.js": "addons/loaders/GLTFLoader.js",
    "examples/jsm/loaders/HDRLoader.js": "addons/loaders/HDRLoader.js",
    "examples/jsm/utils/BufferGeometryUtils.js": "addons/utils/BufferGeometryUtils.js",
    "LICENSE": "LICENSE",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True, help="HTML 渲染入口所在目录")
    args = parser.parse_args()
    workspace = Path(os.environ.get("A2V_RUNTIME_DIR") or os.environ.get("A2V_WORK_DIR", Path.cwd()))
    cache = workspace / ".render-tools" / f"three-{VERSION}"
    cache.mkdir(parents=True, exist_ok=True)
    package = cache / "node_modules/three"
    target = args.project.resolve() / "vendor/three"
    with (cache / "install.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not all((package / source).is_file() for source in FILES):
            subprocess.run([
                "npm", "install", "--prefix", str(cache.resolve()), "--ignore-scripts",
                "--no-audit", "--no-fund", "--no-save", "--no-package-lock", f"three@{VERSION}",
            ], check=True)
        for source, destination in FILES.items():
            path = target / destination
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(package / source, path)
    print(f"Three.js {VERSION} 已准备到 {target}")


if __name__ == "__main__":
    main()
