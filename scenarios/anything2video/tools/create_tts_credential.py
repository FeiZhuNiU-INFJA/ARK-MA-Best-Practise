#!/usr/bin/env python3
"""Create the TTS Vault credential; keep secret values in memory only."""
import argparse
import getpass
import json
import os
import urllib.error
import urllib.parse
import urllib.request


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vault-id", required=True)
    parser.add_argument("--base-url", default="https://ark.cn-beijing.volces.com/api/v3")
    args = parser.parse_args()
    parsed = urllib.parse.urlparse(args.base_url)
    if (
        parsed.scheme != "https" or parsed.hostname != "ark.cn-beijing.volces.com"
        or parsed.path.rstrip("/") != "/api/v3" or parsed.query or parsed.fragment
        or parsed.username or parsed.password
    ):
        raise ValueError("此凭证入口仅允许北京 MA 官方 HTTPS 地址。")
    if not args.vault_id.startswith("vlt-") or "/" in args.vault_id:
        raise ValueError("请填写实际 Vault ID。")
    ark = os.environ.get("ARK_API_KEY") or getpass.getpass("本人 ARK_API_KEY: ")
    tts = os.environ.get("DOUBAO_TTS_API_KEY") or getpass.getpass("本人豆包语音2.0 API Key: ")
    if not ark.strip() or not tts.strip():
        raise ValueError("API Key 不能为空。")
    payload = {
        "display_name": "Anything2Video 豆包语音2.0",
        "auth": {
            "type": "environment_variable",
            "secret_name": "DOUBAO_TTS_API_KEY",
            "secret_value": tts,
            "networking": {
                "type": "limited",
                "allowed_hosts": ["openspeech.bytedance.com"],
            },
        },
    }
    request = urllib.request.Request(
        args.base_url.rstrip("/") + f"/vaults/{args.vault_id}/credentials",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": "Bearer " + ark, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            result = json.load(response)
    except urllib.error.HTTPError as error:
        # The request contains a secret; do not echo server bodies or auto retry.
        raise SystemExit(
            f"凭证创建返回 HTTP {error.code}；查询 Vault 凭证列表确认状态。"
        ) from None
    except urllib.error.URLError:
        raise SystemExit("请求未确认完成；先查询 Vault 凭证列表，不重复创建。") from None
    print(json.dumps({
        "id": result.get("id"),
        "display_name": result.get("display_name"),
        "secret_name": (result.get("auth") or {}).get("secret_name"),
        "secret_value_saved_locally": False,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
