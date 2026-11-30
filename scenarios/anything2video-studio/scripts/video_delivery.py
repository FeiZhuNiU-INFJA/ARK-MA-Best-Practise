"""Check and deliver the current MP4 without requiring an engineering archive."""
from pathlib import Path
import re
import shutil
import tempfile
import urllib.parse
import urllib.request

import ma


def delivery_mode(text):
    """Recognize explicit requests for production files in the user's own text."""
    for clause in re.split(r"[，。！？；,!?;\n]", text or ""):
        if re.search(
            r"只(?:要|交付|发)(?:一个)?(?:最终)?(?:成片|视频)|"
            r"(?:不用|无需|不要|不需要|不交付|不必).{0,12}(?:工程|分镜|源码|源文件|交付包|source\.zip)|"
            r"\b(?:no|without)\b.{0,25}(?:storyboard|source files|project files)",
            clause, re.I,
        ):
            continue
        if re.search(
            r"完整交付包|可重放工程|可复现工程|可编辑工程|工程包|工程文件|工程源码|\bsource\.zip\b|"
            r"\b(?:editable project|project files|source files|full delivery package)\b",
            clause, re.I,
        ):
            return "full"
        if re.search(
            r"(?:一并|一起|也|同时|另外|请|要|需要|附上|附带|提供|交付|导出|给我|发我)\s*"
            r"(?:一份|一张|完整的?|可编辑的?)?\s*(?:分镜图|分镜表|分镜|源码|源文件|联系表|审核报告)|"
            r"(?:加上|以及|和|与)\s*(?:分镜图|分镜表|源码|源文件|联系表|审核报告)|"
            r"(?:分镜图|分镜表|源码|源文件).{0,8}(?:也要|一并交付|一起发|也发我)|"
            r"\b(?:include|deliver|send|provide)\b.{0,30}\bstoryboard\b",
            clause, re.I,
        ):
            return "full"
    return "video"


def video_records(client, session, *, names=("final.mp4",), file_id=None):
    return [r for r in ma.output_records(client, session)
            if (r.get("filename") in names if file_id is None else
                r.get("id") == file_id and str(r.get("filename", "")).lower().endswith(".mp4"))
            and r.get("status") == "active"
            and r.get("bytes", 0) > 0 and (r.get("scope") or {}).get("id", session) == session]


def download_video(client, session, directory, *, previous_ids=(), file_id=None, names=("final.mp4",)):
    candidates = video_records(client, session, names=names, file_id=file_id)
    record = next((r for r in sorted(candidates, key=lambda item: item["filename"] != "final-feishu.mp4")
                   if r["id"] not in previous_ids and
                   (r["filename"] != "final-feishu.mp4" or r["bytes"] < 50_000_000)), None)
    if record is None:
        return None
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / "final.mp4"
    existing = ma.load(directory / "download-manifest.json", {})
    saved = next((r for r in existing.get("files", []) if r.get("id") == record["id"]
                  and r.get("filename") == target.name), None)
    if (existing.get("session_id") == session and saved and target.is_file()
            and target.stat().st_size == record["bytes"]
            and ma.digest(target.read_bytes()) == saved.get("sha256")):
        return saved
    url = ma.download_url(record)
    if urllib.parse.urlparse(url).scheme != "https":
        raise ma.DownloadLinkUnavailable("成片缺少 HTTPS 下载地址")
    with tempfile.TemporaryDirectory(prefix="download-", dir=directory) as temporary:
        partial = Path(temporary) / target.name
        with urllib.request.urlopen(url, timeout=120) as response, partial.open("wb") as out:
            shutil.copyfileobj(response, out)
        if partial.stat().st_size != record["bytes"]:
            raise ValueError("下载后的成片大小与文件记录不符")
        sha256 = ma.digest(partial.read_bytes())
        partial.replace(target)
    item = {"id": record["id"], "filename": target.name, "original_filename": record["filename"],
            "bytes": record["bytes"], "sha256": sha256}
    if record["filename"] == "final-feishu.mp4":
        masters = [r for r in candidates if r["filename"] == "final.mp4" and r["id"] not in previous_ids]
        if len(masters) == 1:
            item["original_video_id"] = masters[0]["id"]
    return item


def check_video_delivery(client, session, directory, *, previous_ids=(), file_id=None, names=("final.mp4",)):
    """Download and pin the current published MP4 for transport."""
    directory = Path(directory)
    item = download_video(client, session, directory, previous_ids=previous_ids, file_id=file_id, names=names)
    if item is None:
        return ["请登记本轮定稿的非空 final.mp4。"], None
    ma.save(directory / "download-manifest.json",
            {"session_id": session, "delivery_mode": "video", "files": [item]})
    return [], item
