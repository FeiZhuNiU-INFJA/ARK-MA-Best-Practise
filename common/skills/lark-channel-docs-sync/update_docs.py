#!/usr/bin/env python3
"""兼容原命令入口；Channel SDK 文档同步逻辑由 ARK_DOCS submodule 维护。"""
from pathlib import Path
import runpy


if __name__ == "__main__":
    script = Path(__file__).resolve().parents[2] / "docs/scripts/sync_lark_channel_docs.py"
    if not script.is_file():
        raise SystemExit("请先执行：git submodule update --init --recursive")
    runpy.run_path(str(script), run_name="__main__")
