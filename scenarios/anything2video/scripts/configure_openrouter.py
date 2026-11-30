#!/usr/bin/env python3
"""Validate and privately store the user's official OpenRouter API key."""
import getpass
import json
import os
from pathlib import Path
import tempfile
import urllib.error
import urllib.request


def main():
    key = getpass.getpass("OpenRouter API Key（输入隐藏）: ").strip()
    if not key:
        raise ValueError("未输入密钥。")
    request = urllib.request.Request(
        "https://openrouter.ai/api/v1/key",
        headers={"Authorization": "Bearer " + key},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.load(response)
    except urllib.error.HTTPError as error:
        raise ValueError(f"OpenRouter 验证失败（HTTP {error.code}），未保存密钥。") from None
    if not isinstance(result.get("data"), dict):
        raise ValueError("OpenRouter 返回格式不符，未保存密钥。")
    private = Path(os.environ.get("A2V_PRIVATE_DIR", Path.home() / ".config/anything2video"))
    private.mkdir(parents=True, exist_ok=True)
    target = private / "credentials.json"
    stored = json.loads(target.read_text()) if target.exists() else {}
    stored["openrouter_api_key"] = key
    fd, temporary = tempfile.mkstemp(prefix="credentials-", dir=private)
    try:
        with os.fdopen(fd, "w") as stream:
            json.dump(stored, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    print("OpenRouter 密钥已通过官方接口验证，保存在本机私有配置中。")
    print("现有 TokenLinks 密钥已保留，未修改旧会话。")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, urllib.error.URLError) as error:
        print(str(error))
        raise SystemExit(1)
