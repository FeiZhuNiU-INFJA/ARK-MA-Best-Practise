#!/usr/bin/env python3
"""兼容原命令入口；默认同时核对本项目注册脚本声明的 scope。"""
from pathlib import Path
import runpy
import sys


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[3]
    script = root / "common/docs/scripts/check_feishu_bot_permissions.py"
    if not script.is_file():
        raise SystemExit("请先执行：git submodule update --init --recursive")
    register = root / "scenarios/feishu-bot/node-helper/register_app.mjs"
    namespace = runpy.run_path(str(script))
    raise SystemExit(namespace["main"](["--register", str(register), *sys.argv[1:]]))
