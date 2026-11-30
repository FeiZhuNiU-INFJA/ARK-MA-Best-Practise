"""MA-only lossless archive publication regression; no media generation."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import zipfile
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "scripts"))
from archive_publication import (
    MAX_ARCHIVE_PART_BYTES, publication_names, copy_publication,
)

assert MAX_ARCHIVE_PART_BYTES == 96 * 1024 * 1024
assert MAX_ARCHIVE_PART_BYTES < 104857600
task = Path("/mnt/session/storage/tasks") / ("archive-publication-" + uuid.uuid4().hex)
task.mkdir(parents=True, exist_ok=False)
originals = task / "original"
originals.mkdir()
small, large = originals / "small.zip", originals / "large.zip"
with zipfile.ZipFile(small, "w", zipfile.ZIP_STORED) as archive:
    archive.writestr("readme.txt", "真实归档字节的小包")
payload = bytes(range(256)) * 1000
with zipfile.ZipFile(large, "w", zipfile.ZIP_STORED) as archive:
    archive.writestr("actual-bytes.bin", payload)
readme = originals / "script.md"
readme.write_text("字节传输fixture，不是影片剧本或成片。")
sources = {"source.zip": large, "source-frames.zip": small, "script.md": readme}
delivery, work = task / "visible-fixture", task / "work"
limit = 65536
names = publication_names(sources, limit)
files, exports = copy_publication(sources, delivery, work, limit)
assert {row["name"] for row in files} == names == {p.name for p in delivery.iterdir()}
index = json.loads((delivery / "source-parts.json").read_text())
assert index["media_changed"] is False and index["status"] == "complete"
large_result = next(row for row in exports if row["filename"] == "source.zip")
small_result = next(row for row in exports if row["filename"] == "source-frames.zip")
assert len(large_result["parts"]) == 4 and not small_result["parts"]
assert (delivery / "source-frames.zip").read_bytes() == small.read_bytes()
assert not (delivery / "source.zip").exists()
restored = task / "restored.zip"
offset = 0
with restored.open("xb") as output:
    for number, part in enumerate(large_result["parts"]):
        assert part["part_index"] == number and part["offset"] == offset
        source = delivery / part["filename"]
        data = source.read_bytes()
        assert len(data) == part["bytes"] <= limit
        assert hashlib.sha256(data).hexdigest() == part["sha256"]
        output.write(data)
        offset += len(data)
assert restored.read_bytes() == large.read_bytes()
assert offset == large_result["bytes"] == large.stat().st_size
assert hashlib.sha256(restored.read_bytes()).hexdigest() == large_result["sha256"]
with zipfile.ZipFile(restored) as archive:
    assert archive.testzip() is None
    assert archive.read("actual-bytes.bin") == payload
assert publication_names({"source.zip": large}, large.stat().st_size) == {"source.zip"}
assert not list(work.glob("*.part[0-9][0-9][0-9]"))
repeat_files, repeat_exports = copy_publication(sources, delivery, task / "work-v002", limit)
assert {row["name"] for row in repeat_files} == names
assert repeat_exports[0]["sha256"] == large_result["sha256"]
assert not list((task / "work-v002").glob("*.part[0-9][0-9][0-9]"))
report = {
    "contract_version": "a2v.regression-evidence/1", "status": "pass",
    "execution_location": "MA", "local_media_render_or_test": False,
    "observed_at": datetime.now(timezone.utc).isoformat(),
    "results": [
        {"case": "bounded_archive_parts", "status": "pass", "files": files},
        {"case": "whole_zip_reconstruction_crc_bytes_hash", "status": "pass",
         "original_bytes": large.stat().st_size, "sha256": large_result["sha256"],
         "part_count": len(large_result["parts"])},
        {"case": "small_archive_and_threshold_remain_whole", "status": "pass"},
        {"case": "direct_output_parts_without_work_disk_copy_and_version_republication",
         "status": "pass"},
    ],
    "production_limit_bytes": MAX_ARCHIVE_PART_BYTES, "fixture_limit_bytes": limit,
    "scope": "正常发布共用字节入口；fixture缩小阈值覆盖分片逻辑，默认96MiB低于本次Session挂载100MiB真实上限，不冒称完成大文件挂载",
    "limitations": ["未生成媒体，未恢复账号配额，不代表广告或公开文件注册通过"],
}
visible = Path("/mnt/session/outputs")
(visible / "archive-regression-report.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n")
with zipfile.ZipFile(visible / "archive-regression-evidence.zip", "w", zipfile.ZIP_DEFLATED) as archive:
    for path in task.rglob("*"):
        if path.is_file():
            archive.write(path, path.relative_to(task))
print(json.dumps(report, ensure_ascii=False), flush=True)
