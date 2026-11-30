"""在MA内通过官方Files API上传实际交付字节，保无损分片及真实文件ID。"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import urlencode
import uuid
from archive_publication import MAX_ARCHIVE_PART_BYTES


MAX_PART = MAX_ARCHIVE_PART_BYTES
API = "https://ark.cn-beijing.volces.com/api/v3/files"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def range_sha(path, offset, size):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        stream.seek(offset)
        remaining = size
        while remaining:
            chunk = stream.read(min(1024 * 1024, remaining))
            if not chunk:
                raise ValueError("真实原文件字节区间提前结束")
            digest.update(chunk)
            remaining -= len(chunk)
    return digest.hexdigest()


def registered_file(file_id, scope=None):
    """Only read the documented list endpoint; acceptance is never reuploaded."""
    params = {"purpose": "agent", "limit": 100}
    if isinstance(scope, dict) and scope.get("type") == "session" and scope.get("id"):
        params["scope_id"] = scope["id"]
    while True:
        request = Request(API + "?" + urlencode(params), headers={
            "Authorization": "Bearer " + os.environ["A2V_FILE_EXPORT_API_KEY"],
        })
        with urlopen(request, timeout=60) as response:
            page = json.load(response)
        if not isinstance(page, dict) or not isinstance(page.get("data"), list):
            raise ValueError("官方Files列表响应不是实际文件数组")
        matches = [row for row in page["data"] if row.get("id") == file_id]
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            raise ValueError("官方Files列表返回重复身份")
        if not page.get("has_more"):
            raise ValueError("官方Files列表未找到已受理ID，保ID不重传：" + file_id)
        cursor = page.get("last_id")
        if not cursor or cursor == params.get("after"):
            raise ValueError("官方Files分页未前进")
        params["after"] = cursor


def readback_receipt(receipt_path):
    record = json.loads(receipt_path.read_text())
    item = registered_file(record["file_id"], record.get("scope"))
    if (item.get("filename") != record["filename"] or item.get("bytes") != record["bytes"]
            or item.get("status") != "active"):
        raise ValueError("实际列表身份与已受理回执不符；保ID不重传")
    present = (isinstance(item.get("download_url"), str)
               and item["download_url"].startswith("https://"))
    record.update({
        "download_url_present": present, "download_url_source": "actual_GET_list_files",
        "readback_status": "pass" if present else "missing_download_url",
        "scope": item.get("scope"),
    })
    receipt_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
    if not present:
        raise ValueError("官方Files列表缺HTTPS下载地址；保ID不重传：" + record["file_id"])
    return record


def upload(path, filename, receipt_path, offset=0, size=None, digest=None):
    if Path(filename).name != filename or any(c in filename for c in ('"', "\r", "\n")):
        raise ValueError("上传文件名须为安全basename")
    boundary = "a2v" + uuid.uuid4().hex
    # 当前交付需要Files提供真实下载地址，明确写官方托管存储。
    # 自定义TOS在本账户返回了文件ID但缺download_url，不作隐式替换路径。
    prefix = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"purpose\"\r\n\r\nagent\r\n"
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
        f"filename=\"{filename}\"\r\nContent-Type: application/octet-stream\r\n\r\n"
    ).encode()
    suffix = f"\r\n--{boundary}--\r\n".encode()
    size = path.stat().st_size if size is None else size
    digest = range_sha(path, offset, size) if digest is None else digest

    def body():
        yield prefix
        with path.open("rb") as stream:
            stream.seek(offset)
            remaining = size
            while remaining:
                chunk = stream.read(min(1024 * 1024, remaining))
                if not chunk:
                    raise ValueError("上传真实字节区间提前结束")
                yield chunk
                remaining -= len(chunk)
        yield suffix

    request = Request(API, data=body(), method="POST", headers={
        "Authorization": "Bearer " + os.environ["A2V_FILE_EXPORT_API_KEY"],
        "Content-Type": "multipart/form-data; boundary=" + boundary,
        "Content-Length": str(len(prefix) + size + len(suffix)),
    })
    try:
        with urlopen(request, timeout=600) as response:
            result = json.load(response)
    except HTTPError as error:
        body_text = error.read(65536).decode("utf-8", errors="replace")
        body_text = body_text.replace(os.environ["A2V_FILE_EXPORT_API_KEY"], "[REDACTED]")
        body_text = re.sub(r"https?://[^\s\"<>]+", "[URL]", body_text)
        raise RuntimeError(
            "官方Files上传真实响应 " + str(error.code) + ": " + body_text[:4000]
        ) from error
    if not isinstance(result, dict) or not result.get("id") or result.get("status") == "failed":
        raise ValueError("官方Files上传没有成功文件ID")
    # 不落盘或打印带临时凭证的download_url。
    record = {
        "file_id": result["id"], "filename": result.get("filename"),
        "bytes": result.get("bytes"), "status": result.get("status"), "sha256": digest,
        "storage": "ark_managed",
        "scope": result.get("scope"), "readback_status": "pending",
        "download_url_present": isinstance(result.get("download_url"), str)
        and result["download_url"].startswith("https://"),
    }
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
    if result.get("bytes") != size:
        raise ValueError("官方Files上传字节数与实际源不符；保已受理文件ID：" + result["id"])
    return readback_receipt(receipt_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path)
    parser.add_argument("--task-dir", type=Path, required=True)
    parser.add_argument("--version")
    parser.add_argument("--readback-accepted", type=Path,
                        help="只查询已有accepted回执的正式列表，不上传")
    args = parser.parse_args()
    task = args.task_dir.resolve(strict=True)
    authorized = Path(os.environ["A2V_WORK_DIR"]).resolve(strict=True)
    if not task.is_relative_to(authorized):
        raise PermissionError("任务不在当前MA授权工作区")
    if args.readback_accepted is not None:
        receipt = args.readback_accepted.resolve(strict=True)
        if not receipt.is_relative_to(task) or args.spec is not None or args.version is not None:
            raise ValueError("只读回查须使用本任务accepted回执，不给新上传参数")
        print(json.dumps({
            "contract_version": "a2v.file-export-readback/1", "status": "complete",
            "execution_location": "MA", "uploaded": False,
            "receipt_path": str(receipt), "file": readback_receipt(receipt),
        }, ensure_ascii=False))
        return
    if args.spec is None or not re.fullmatch(r"v[0-9]{3,}", args.version or ""):
        raise ValueError("上传须给spec与vNNN版本")
    spec_path = args.spec.resolve(strict=True)
    if not spec_path.is_relative_to(task):
        raise PermissionError("导出合同须保在本任务")
    spec = json.loads(spec_path.read_text())
    if spec.get("contract_version") != "a2v.file-export-input/1" or not spec.get("files"):
        raise ValueError("需非空a2v.file-export-input/1")
    result_path = task / f"source/results/export/file-export.{args.version}.json"
    if result_path.exists():
        raise ValueError("导出版本已占用，不重复上传")
    work = task / f"source/work/export.{args.version}"
    work.mkdir(parents=True, exist_ok=False)
    exported = []
    for file_index, row in enumerate(spec["files"]):
        source = Path(row["path"]).resolve(strict=True)
        if not source.is_relative_to(task) or not source.is_file() or not source.stat().st_size:
            raise PermissionError("导出源须为本任务内的真实非空文件")
        digest = sha(source)
        if digest != row["sha256"]:
            raise ValueError("导出源与当前合同哈希不同")
        original_name = row.get("filename", source.name)
        parts = []
        reused = row.get("accepted_receipts", {})
        if not isinstance(reused, dict):
            raise ValueError("accepted_receipts须为part_index到本任务原accepted路径的对象")
        expected_indices = {str(number) for number in range(
            (source.stat().st_size + MAX_PART - 1) // MAX_PART)}
        if not set(reused) <= expected_indices:
            raise ValueError("已有受理回执的part_index超出原文件字节区间")
        offset = 0
        while offset < source.stat().st_size:
            number = len(parts)
            size = min(MAX_PART, source.stat().st_size - offset)
            filename = (original_name if source.stat().st_size <= MAX_PART else
                        f"{source.name}.part{number + 1:03d}.bin")
            part_digest = digest if source.stat().st_size <= MAX_PART else range_sha(source, offset, size)
            previous = reused.get(str(number))
            if previous is not None:
                receipt_path = Path(previous).resolve(strict=True)
                if not receipt_path.is_relative_to(task):
                    raise PermissionError("只能复用本任务保留的实际accepted回执")
                record = readback_receipt(receipt_path)
                if (record["filename"] != filename or record["bytes"] != size
                        or record["sha256"] != part_digest):
                    raise ValueError("已有受理回执与当前实际源字节区间不符")
                record = {**record, "reused_accepted_receipt": str(receipt_path),
                          "uploaded_in_this_version": False}
            else:
                receipt_path = work / f"accepted-file-{file_index:03d}-part{number:03d}.json"
                record = {**upload(source, filename, receipt_path, offset, size, part_digest),
                          "uploaded_in_this_version": True}
            parts.append({"part_index": number, "offset": offset, **record})
            offset += size
        assert sum(p["bytes"] for p in parts) == source.stat().st_size
        exported.append({"filename": original_name, "source_path": str(source),
                         "bytes": source.stat().st_size, "sha256": digest,
                         "parts": parts, "reconstruction": "concatenate_parts_in_part_index_order"})
    result = {
        "contract_version": "a2v.file-export/1", "status": "complete",
        "execution_location": "MA", "version": args.version,
        "observed_at": datetime.now(timezone.utc).isoformat(), "files": exported,
        "api": API, "max_part_bytes": MAX_PART, "media_changed": False,
        "storage": "ark_managed", "download_url_presence_verified": True,
        "upload_body": "bounded_stream_from_original_byte_range",
        "work_disk_part_or_multipart_body_copy": False,
        "scope": "官方Files上传与原字节传输；不渲染、不改媒体、不声明效果通过",
    }
    result_path.parent.mkdir(parents=True, exist_ok=True)
    result_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"report_path": str(result_path), **result}, ensure_ascii=False))


if __name__ == "__main__":
    main()
