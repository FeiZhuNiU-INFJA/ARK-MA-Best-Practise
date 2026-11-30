"""Recover a published MA video from its same-turn native media event."""
import hashlib
from pathlib import Path
import re
import tempfile
import urllib.error
import urllib.parse
import urllib.request

from .video_request import is_video_file


def recent_turn_events(client, session):
    params = {"limit": 100, "order": "desc"}
    for _ in range(10):
        page = client.request("GET", f"/sessions/{session}/events?" + urllib.parse.urlencode(params), timeout=10)
        for event in page.get("data", ()):
            if event.get("type") == "user.message":
                return
            yield event
        if not page.get("next_page"):
            return
        params["page"] = page["next_page"]


def displayed_video_hashes(text):
    digests = {}
    for entry in text.split("<display>")[1:]:
        path, closed, details = entry.partition("</display>")
        match = re.fullmatch(r"(?:sandbox:)?/mnt/session/outputs/([^/<>\\\r\n]+)", path.strip())
        if closed and match and is_video_file(match[1]):
            hashes = re.findall(r"<sha256>\s*([0-9a-f]{64})\s*</sha256>"
                                r"|\bSHA-?256[ \t]*[:：]?[ \t]*`?([0-9a-f]{64})\b",
                                details, re.IGNORECASE)
            hashes = {(tag or plain).lower() for tag, plain in hashes}
            digests[match[1]] = next(iter(hashes)) if len(hashes) == 1 else None
    # Some replies list scripts after the video, then label the video's hash separately.
    if len(digests) == 1 and None in digests.values():
        hashes = re.findall(r"(?:视频|成片)[ \t]*SHA-?256[ \t]*[:：][ \t]*"
                            r"<sha256>\s*([0-9a-f]{64})\s*</sha256>", text, re.IGNORECASE)
        if len(hashes) == 1:
            digests[next(iter(digests))] = hashes[0].lower()
    return digests


def turn_media(client, session, *, verified_hashes=None, read_only=False):
    digests = verified_hashes or {}
    names, media = tuple(digests), {}
    results = {}
    for event in recent_turn_events(client, session):
        if not names and event.get("type") == "agent.message":
            text = "\n".join(block.get("text", "") for block in event.get("content", ()) if block.get("type") == "text")
            # A reply can publish documents and videos together. Each digest belongs
            # to the preceding display entry, up to the next display tag.
            digests = displayed_video_hashes(text)
            names = tuple(digests)
        elif event.get("type") == "agent.tool_result" and not event.get("is_error"):
            results[event.get("tool_use_id")] = event
        elif event.get("type") == "agent.tool_use" and str(event.get("name", "")).lower() in ("viewmedia", "read"):
            if read_only and str(event.get("name", "")).lower() != "read":
                continue
            data = event.get("input") or {}
            path = data.get("path") or data.get("file_path")
            if isinstance(path, str) and path.startswith("/mnt/session/outputs/") and event["id"] in results:
                name = path.removeprefix("/mnt/session/outputs/")
                result = results[event["id"]]
                if read_only and not any(b.get("type") == "video" and (b.get("source") or {}).get("url")
                                         for b in result.get("content", ())):
                    continue
                digest = digests.get(name)
                if str(event.get("name", "")).lower() == "read" and not digest:
                    continue
                if digest:
                    result = dict(result, artifact_sha256=digest)
                media.setdefault(name, result)
                if names and all(name in media for name in names):
                    break
    return names, media


def download_snapshot(session, directory, event):
    for block in (event or {}).get("content", ()):
        if block.get("type") != "video":
            continue
        source = block.get("source") or {}
        address = urllib.parse.urlsplit(source.get("url", ""))
        if (source.get("type") != "url" or address.scheme != "https" or not address.query
                or not re.fullmatch(r"ark-[a-z0-9-]+-managed-agent\.tos-[a-z0-9-]+\.volces\.com", address.netloc)):
            continue
        limit = 512 * 1024 * 1024
        expected_hash = event.get("artifact_sha256")
        recorded_size = event.get("expected_bytes")
        expected = None
        if f"/{session}/.ses_snapshots/" in address.path:
            size = re.search(r"-([0-9]+)\.mp4$", address.path)
            if not size or not 0 < int(size[1]) <= limit:
                continue
            expected = int(size[1])
        else:
            scoped_artifact = re.fullmatch(r"/managed_agent/files/[0-9]+/[^/]+/"
                                          + re.escape(session) + r"/artifacts/[a-zA-Z0-9_-]+\.mp4", address.path)
            # Seedance's native ViewMedia returns an opaque short URL. Require
            # both the final reply's exact digest and its Files record size.
            short_media = address.path == "/s" and recorded_size is not None
            if (not expected_hash or not re.fullmatch(r"[0-9a-f]{64}", expected_hash)
                    or not (scoped_artifact or short_media)):
                continue
        if recorded_size is not None:
            if not 0 < recorded_size <= limit or (expected is not None and expected != recorded_size):
                continue
            expected = recorded_size
        directory.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=directory) as temporary:
            target = Path(temporary) / "final.mp4"
            sha = hashlib.sha256()
            received = 0
            try:
                with urllib.request.urlopen(address.geturl(), timeout=30) as response, target.open("wb") as out:
                    while chunk := response.read(1024 * 1024):
                        received += len(chunk)
                        if received > (expected or limit):
                            raise ValueError("方舟视频下载大小超过原始文件")
                        sha.update(chunk)
                        out.write(chunk)
            except (urllib.error.URLError, TimeoutError):
                continue
            if not received or (expected is not None and received != expected):
                raise ValueError("方舟视频下载大小与媒体结果不一致")
            if expected_hash and sha.hexdigest() != expected_hash:
                raise ValueError("方舟媒体结果与发布定稿的 SHA-256 不一致")
            target.replace(directory / target.name)
        item = {"id": event["id"], "filename": "final.mp4", "bytes": received, "sha256": sha.hexdigest()}
        manifest = {"session_id": session, "delivery_mode": "video", "files": [item]}
        return manifest
    return None


