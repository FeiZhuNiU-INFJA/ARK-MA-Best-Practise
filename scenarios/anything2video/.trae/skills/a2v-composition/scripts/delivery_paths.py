"""把平台媒体预览副本归入本任务source，保留原字节和来源。"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import uuid


def collect_platform_previews(task, delivery):
    task = Path(task).resolve(strict=True)
    delivery = Path(delivery).resolve()
    if not delivery.exists():
        return []
    rows = []
    preview = re.compile(r"[0-9a-f]{32}\.(?:png|jpg|jpeg|webp|mp4|wav)\Z")
    for source in sorted(delivery.iterdir()):
        if not source.is_file() or not preview.fullmatch(source.name):
            continue
        destination = task / "source/previews/platform" / uuid.uuid4().hex / source.name
        destination.parent.mkdir(parents=True, exist_ok=True)
        with source.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        size = source.stat().st_size
        shutil.move(str(source), str(destination))
        with destination.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError("平台预览归档字节不符")
        rows.append({"original_path": str(source), "path": str(destination),
                     "bytes": size, "sha256": digest})
    if rows:
        record = task / "source/previews/platform" / (
            "collection-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f") + ".json"
        )
        record.write_text(json.dumps({"operation": "preserve_platform_preview_bytes",
                                     "files": rows}, ensure_ascii=False, indent=2) + "\n")
    return rows
