"""Publish real archives in bounded, lossless parts without changing media."""
import hashlib
import json
from pathlib import Path
import shutil
import uuid

# 本次MA Session resources真实拒绝超过100MiB的文件；留4MiB边界余量。
MAX_ARCHIVE_PART_BYTES = 96 * 1024 * 1024
ARCHIVE_NAMES = {"source.zip", "source-frames.zip"}


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def publication_names(sources, max_part_bytes=MAX_ARCHIVE_PART_BYTES):
    if type(max_part_bytes) is not int or max_part_bytes <= 0:
        raise ValueError("归档分片大小须为正整数")
    names = set()
    split = False
    for name, source in sources.items():
        size = Path(source).stat().st_size
        if name in ARCHIVE_NAMES and size > max_part_bytes:
            count = (size + max_part_bytes - 1) // max_part_bytes
            names.update(f"{name}.part{number:03d}" for number in range(1, count + 1))
            split = True
        else:
            names.add(name)
    if split:
        names.add("source-parts.json")
    return names


def copy_publication(sources, delivery, work, max_part_bytes=MAX_ARCHIVE_PART_BYTES):
    """Use validated source paths; return actual files and reconstruction data."""
    delivery, work = Path(delivery), Path(work)
    expected = publication_names(sources, max_part_bytes)
    delivery.mkdir(parents=True, exist_ok=True)
    files, archives = [], []

    def copy(source, name):
        target = delivery / name
        shutil.copyfile(source, target)
        digest = sha(source)
        if digest != sha(target):
            raise ValueError("可见交付与当前源字节不一致")
        row = {"name": name, "path": str(target), "source_path": str(source),
               "bytes": target.stat().st_size, "sha256": digest}
        files.append(row)
        return row

    for name, value in sources.items():
        source = Path(value)
        if name not in ARCHIVE_NAMES or source.stat().st_size <= max_part_bytes:
            row = copy(source, name)
            if name in ARCHIVE_NAMES:
                archives.append({"filename": name, "bytes": row["bytes"],
                                 "sha256": row["sha256"], "parts": [],
                                 "published_path": row["path"]})
            continue
        work.mkdir(parents=True, exist_ok=True)
        parts, offset = [], 0
        full = hashlib.sha256()
        with source.open("rb") as stream:
            while offset < source.stat().st_size:
                part_name = f"{name}.part{len(parts) + 1:03d}"
                part_path = delivery / part_name
                receipt = work / (part_name + ".json")
                if receipt.exists():
                    raise ValueError("本版本分片已存在，不重复发布")
                temporary = delivery / ("." + part_name + ".pending-" + uuid.uuid4().hex)
                remaining = min(max_part_bytes, source.stat().st_size - offset)
                with temporary.open("xb") as output:
                    while remaining:
                        chunk = stream.read(min(1024 * 1024, remaining))
                        if not chunk:
                            raise ValueError("归档源读取提前结束")
                        output.write(chunk)
                        full.update(chunk)
                        remaining -= len(chunk)
                temporary.replace(part_path)
                row = {"name": part_name, "path": str(part_path), "source_path": str(source),
                       "bytes": part_path.stat().st_size, "sha256": sha(part_path)}
                receipt.write_text(json.dumps(row, ensure_ascii=False, indent=2) + "\n")
                files.append(row)
                parts.append({"part_index": len(parts), "offset": offset,
                              "filename": part_name, "bytes": row["bytes"],
                              "sha256": row["sha256"], "published_path": row["path"]})
                offset += row["bytes"]
        if offset != source.stat().st_size or full.hexdigest() != sha(source):
            raise ValueError("无损分片与完整归档字节不一致")
        archives.append({"filename": name, "source_path": str(source), "bytes": offset,
                         "sha256": full.hexdigest(), "parts": parts,
                         "reconstruction": "concatenate_parts_in_part_index_order_then_verify_full_sha256"})
    if "source-parts.json" in expected:
        work.mkdir(parents=True, exist_ok=True)
        index = work / "source-parts.json"
        if index.exists():
            raise ValueError("本版本分片索引已存在，不重复发布")
        index.write_text(json.dumps({
            "contract_version": "a2v.archive-parts/1", "status": "complete",
            "media_changed": False, "max_part_bytes": max_part_bytes, "archives": archives,
            "instructions": "下载对应归档的全部part，按part_index从小到大拼接成filename；核完整bytes和sha256后解压。",
        }, ensure_ascii=False, indent=2) + "\n")
        copy(index, "source-parts.json")
    if {row["name"] for row in files} != expected:
        raise ValueError("发布文件与无损归档声明集合不一致")
    return files, archives
