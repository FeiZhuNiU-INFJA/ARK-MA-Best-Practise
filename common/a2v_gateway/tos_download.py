"""Resolve private Files objects on the controller using short-lived TSP credentials."""
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import threading
import time

_lock = threading.Lock()
_client = None
_expires_at = 0
_refresh_at = 0
_account = None
_CLOCK_MARGIN = 60
_DEFAULT_LINK_TTL = 900


def private_object(record, root):
    account = os.environ.get("A2V_TOS_ACCOUNT_ID")
    location = record.get("tos") or {}
    key = location.get("object_key")
    if not account or record.get("status") != "active" or not isinstance(key, str) or not key:
        return None
    config = json.loads((root / "config/environment.json").read_text())["config"].get("tos") or {}
    prefix = (config.get("prefix") or "").rstrip("/")
    if (config.get("bucket") and location.get("bucket") == config["bucket"]
            and prefix and key.startswith(prefix + "/")):
        return account, config["bucket"], key
    return None


def _client_and_expiry(account):
    global _client, _expires_at, _refresh_at, _account
    try:
        import tos
    except ImportError:
        raise RuntimeError("Install the tos Python SDK in the controller environment.") from None

    with _lock:
        if _account != account or time.time() >= _refresh_at:
            cli = (os.environ.get("BYTEDCLI_BIN") or shutil.which("bytedcli")
                   or str(Path.home() / ".npm-global/bin/bytedcli"))
            try:
                result = subprocess.run(
                    [cli, "--json", "tsp", "sts", "user-token", "get", "--account-id", account],
                    capture_output=True, check=True, timeout=60)
                payload = json.loads(result.stdout)
                if payload["status"] != "success":
                    raise ValueError()
                sts = payload["data"]["Result"]
                expires = float(sts["ExpiredTimestamp"])
                remaining = expires - time.time()
                if not math.isfinite(remaining) or remaining < _CLOCK_MARGIN + 1:
                    raise ValueError()
                if not all(sts.get(k) for k in ("AccessKey", "SecretKey", "SessionToken")):
                    raise ValueError()
            except (OSError, subprocess.SubprocessError, KeyError, TypeError, ValueError):
                raise RuntimeError("TSP credentials unavailable. Check bytedcli auth login and the account ID.") from None
            _client = tos.TosClientV2(sts["AccessKey"], sts["SecretKey"],
                                      "https://tos-cn-beijing.volces.com", "cn-beijing",
                                      security_token=sts["SessionToken"])
            _expires_at = expires
            # A refresh can return the same short-lived token. Cache it for
            # half its usable lifetime instead of refreshing on every file.
            usable = remaining - _CLOCK_MARGIN
            _refresh_at = min(expires - min(1800, _CLOCK_MARGIN + usable / 2), time.time() + 36000)
            _account = account
        return _client, _expires_at


def tos_client(account):
    client, _ = _client_and_expiry(account)
    return client


def _sign(account, bucket, key, max_age=_DEFAULT_LINK_TTL):
    client, expires_at = _client_and_expiry(account)
    ttl = min(max_age, int(expires_at - time.time()) - _CLOCK_MARGIN)
    if ttl < 1:
        raise RuntimeError("TSP credentials expired before the download URL could be signed.")
    from tos.enum import HttpMethodType
    return client.pre_signed_url(HttpMethodType.Http_Method_Get, bucket, key, expires=ttl).signed_url


def download_url(record, root, *, max_age=_DEFAULT_LINK_TTL):
    url = record.get("download_url")
    if url:
        return url
    location = private_object(record, root)
    return _sign(*location, max_age=max_age) if location else ""
