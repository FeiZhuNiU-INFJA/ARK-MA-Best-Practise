"""显式MA发布入口回归；人工接口fixture，不是广告或真实声音验收。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import zlib

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--phase", choices=("prepare", "publish"), required=True)
args = parser.parse_args()
task = Path(os.environ["A2V_WORK_DIR"]) / "tasks/publication-visibility-regression105"
visible = Path(os.environ["A2V_OUTPUT_DIR"])
scripts = Path(__file__).resolve().parents[2] / "scripts"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


if args.phase == "prepare":
    task.mkdir(parents=True, exist_ok=False)
    (task / "script.md").write_text("人工发布接口fixture，不是广告。")
    (task / "director-breakdown.md").write_text("1秒人工黑帧，只核发布路径与字节。")
    image = task / "fixture-preview.png"

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(
            ">I", zlib.crc32(kind + body) & 0xffffffff)

    pixels = b"".join(b"\0" + bytes([40, 120, 200]) * 64 for _ in range(64))
    image.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(
        b"IHDR", struct.pack(">IIBBBBB", 64, 64, 8, 2, 0, 0, 0)
    ) + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b""))
    video = task / "fixture.mp4"
    command = ["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
               "color=c=black:s=320x180:r=60:d=1", "-c:v", "libx264",
               "-pix_fmt", "yuv420p", str(video)]
    result = subprocess.run(command, capture_output=True, text=True)
    (task / "fixture.stdout.log").write_text(result.stdout)
    (task / "fixture.stderr.log").write_text(result.stderr)
    if result.returncode:
        raise RuntimeError("MA fixture creation failed; read full fixture logs")
    save(task / "verification-fixture.json", {
        "technical_status": "pass", "source_and_mix_status": "pass",
        "video": str(video), "video_sha256": sha(video), "test_fixture_only": True,
        "scope": "发布接口正向条件fixture；未运行真实最终媒体核验或主声验收",
    })
    save(task / "package-fixture.json", {
        "status": "complete", "environment_evidence_delivery": False,
        "archives": [], "test_fixture_only": True,
        "scope": "人工发布接口fixture；不称真实广告源包完成",
    })
    print(json.dumps({"phase": "prepared", "preview_image": str(image),
                      "preview_video": str(video), "test_fixture_only": True}))
else:
    before = [
        {"name": path.name, "kind": "file" if path.is_file() else "non_file",
         "bytes": path.stat().st_size if path.is_file() else None,
         "sha256": sha(path) if path.is_file() else None}
        for path in sorted(visible.iterdir())
    ] if visible.exists() else []
    save(task / "actual-visible-before-publication.json", before)
    print(json.dumps({"actual_visible_before_publication": before}, ensure_ascii=False), flush=True)
    command = [
        sys.executable, str(scripts / "publish_draft.py"),
        "--task-dir", str(task), "--delivery-dir", str(visible),
        "--video", str(task / "fixture.mp4"),
        "--reason", "人工发布路径fixture没有code2video末处理与真实主声核验，只能draft",
        "--version", "v001",
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    (task / "publication.stdout.log").write_text(result.stdout)
    (task / "publication.stderr.log").write_text(result.stderr)
    print(result.stdout, end="")
    print(result.stderr, end="", file=sys.stderr)
    if result.returncode:
        sys.exit(result.returncode)
    receipt = json.loads(result.stdout)
    staging = visible / ".staging"
    staging_observed = any(item["name"] == ".staging" for item in before)
    if staging_observed and (not staging.is_dir() or staging.is_symlink()):
        raise ValueError("平台.staging未保为原类型目录")
    if receipt["delivery_state"] != "draft" or (visible / "final.mp4").exists():
        raise ValueError("人工接口fixture不得发布final")
    for item in receipt["files"]:
        if sha(Path(item["path"])) != item["sha256"]:
            raise ValueError("实际发布字节与回执不符")
    save(visible / "publication-visibility-regression-report.json", {
        "contract_version": "a2v.regression-evidence/1",
        "status": "pass", "execution_location": "MA", "test_fixture_only": True,
        "checks": {"actual_publication_cli": True, "actual_published_byte_identity": True,
                   "platform_staging_preserved": staging_observed},
        "actual_before": before, "receipt": receipt,
        "limitations": ["人工接口fixture；不是广告、真实最终媒体核验或自然度通过"],
    })
    print(json.dumps({"report_path": str(visible / "publication-visibility-regression-report.json")}))
