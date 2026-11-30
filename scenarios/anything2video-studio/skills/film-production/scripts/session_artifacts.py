"""Read only registered artifacts in the active MA session, pinned by SHA."""
import hashlib
import json
from pathlib import Path
import time
import urllib.parse
import urllib.request


def read_artifact(client, session, basename, sha256, max_bytes=512*1024*1024):
    if getattr(type(client), "artifact_path", None):
        return client.artifact_path(basename, sha256, max_bytes).read_bytes()
    from studio_runtime import artifact_url, output_records
    if not isinstance(basename, str) or Path(basename).name != basename:
        raise ValueError("Use a registered output basename")
    # The sandbox output mount can finish writing before the file index catches up.
    checked = set()
    for delay in (0, 0.5, 1.5, 3, 5):
        if delay:
            time.sleep(delay)
        for record in output_records(client, session):
            if record.get("filename") != basename or record.get("status") != "active":
                continue
            url = artifact_url(client, record)
            if urllib.parse.urlparse(url).scheme != "https":
                raise ValueError("已登记的文件缺少可用的 HTTPS 下载地址")
            identifier = record.get("id") or url
            if identifier in checked:
                continue
            with urllib.request.urlopen(url, timeout=120) as response:
                data = response.read(max_bytes+1)
            if len(data) > max_bytes:
                raise ValueError("文件大小超过当前检查上限")
            if hashlib.sha256(data).hexdigest() == sha256:
                return data
            checked.add(identifier)
    if checked:
        raise ValueError(f"已登记的 {basename} 与提供的 SHA-256 不匹配，请核对输出区文件。")
    raise ValueError(f"文件 {basename} 尚未登记。请将文件写入 A2V_OUTPUT_DIR（默认 /mnt/session/outputs）。")


def read_json(client, session, basename, sha256):
    if Path(basename).suffix != ".json": raise ValueError("Expected JSON artifact")
    return json.loads(read_artifact(client, session, basename, sha256, 2*1024*1024))
