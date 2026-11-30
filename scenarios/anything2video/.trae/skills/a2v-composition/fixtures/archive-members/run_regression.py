"""在MA执行正常打包CLI，核一份/三份帧清单的真实成员与CRC；不生成媒体。"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid
import zipfile


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def main():
    skill = Path(__file__).resolve().parents[2]
    base = Path("/mnt/session/storage/tests") / (
        "archive-members-" + uuid.uuid4().hex
    )
    base.mkdir(parents=True, exist_ok=False)
    cases = []
    for count, external in ((1, False), (3, False), (3, True)):
        root = base / f"manifests-{count}-external-{external}"
        (root / "source").mkdir(parents=True)
        video = root / "fixture-video.bin"
        video.write_bytes(b"EXPLICIT PACKAGE FIXTURE; NOT VIDEO OR AUDIO\n")
        asset = root / "source/asset.txt"
        asset.write_text("Explicit source-package integration fixture.\n")
        verification = root / "source/fixture-verification.json"
        write(verification, {
            "technical_status": "pass", "source_and_mix_status": "pass",
            "video": str(video), "video_sha256": sha(video),
            "scope": "artificial_package_precondition_not_media_validation",
        })
        manifests = []
        for number in range(count):
            rows = []
            for local_frame in range(2):
                frame = root / f"work/source-{number}/{local_frame:06d}.png"
                frame.parent.mkdir(parents=True, exist_ok=True)
                frame.write_bytes(
                    f"ARTIFICIAL FRAME BYTES {number}:{local_frame}\n".encode()
                )
                rows.append({
                    "local_frame": local_frame, "path": str(frame),
                    "bytes": frame.stat().st_size, "sha256": sha(frame),
                })
            manifest = root / f"source/manifest-{number}.json"
            write(manifest, {"contract_version": "a2v.source-frames/1",
                             "count": len(rows), "frames": rows})
            manifests.append(str(manifest))
        spec = root / "source/package-input.json"
        write(spec, {
            "contract_version": "a2v.source-package-input/1",
            "task_id": f"archive-members-{count}",
            "include_paths": [str(root / "source")],
            "current_roles": [{
                "role": "fixture_asset", "path": str(asset),
                "version": "v001", "dependencies": [],
            }],
            "final_verification_path": str(verification),
            "frame_manifest_paths": manifests,
        })
        command = [
            sys.executable, str(skill / "scripts/package_source.py"),
            "--spec", str(spec), "--output-dir", str(root),
            "--work-dir", str(root / "work"), "--version", "v001",
        ]
        if external:
            command.extend(["--archive-dir", str(Path(os.environ["A2V_OUTPUT_DIR"])
                           / "source/archive-members" / base.name)])
        omitted = root / "source/package-omitted.json"
        omitted_spec = json.loads(spec.read_text())
        omitted_spec["frame_manifest_paths"] = []
        write(omitted, omitted_spec)
        rejected_command = list(command)
        rejected_command[rejected_command.index(str(spec))] = str(omitted)
        rejected_command[rejected_command.index("v001")] = "v000"
        rejected = subprocess.run(rejected_command, capture_output=True, text=True)
        (root / "omitted.stdout.log").write_text(rejected.stdout)
        (root / "omitted.stderr.log").write_text(rejected.stderr)
        if rejected.returncode == 0 or "遗漏已登记的真实源帧清单" not in rejected.stderr:
            raise ValueError("遗漏完整源帧的输入未被正常入口拒绝")
        completed = subprocess.run(command, capture_output=True, text=True)
        (root / "package.stdout.log").write_text(completed.stdout)
        (root / "package.stderr.log").write_text(completed.stderr)
        if completed.returncode:
            raise RuntimeError(f"MA package CLI failed; full logs: {root}")
        result = json.loads(completed.stdout)
        snapshot = json.loads(Path(result["source_snapshot_path"]).read_text())
        frames = next(row for row in result["archives"]
                      if row["role"] == "source_frames_archive")
        inventory = result["source_frame_inventory"]
        if (inventory["status"] != "pass" or inventory["frame_count"] != count * 2
                or inventory["discovered_manifest_count"] != count
                or inventory["supplied_manifest_count"] != count):
            raise ValueError("实际帧完整性登记不符")
        aliases = result["current_archive_aliases"]
        if external:
            if aliases or result["archive_storage"]["mode"] != "session_output_source":
                raise ValueError("外部归档仍复制回工作盘")
        elif len(aliases) != 2 or any(
                sha(Path(row["path"])) != sha(Path(row["source_path"]))
                for row in aliases):
            raise ValueError("内部归档入口与版本包字节不符")
        expected_manifests = (
            ["source-frame-manifest.json"] if count == 1
            else [f"manifests/source-{n}.json" for n in range(count)]
        )
        if frames["manifest_members"] != expected_manifests:
            raise ValueError("Actual manifest member names differ")
        actual_paths = [row["archive_path"] for row in snapshot["source_frames"]]
        expected_paths = [
            (f"frames/{n:06d}.png" if count == 1
             else f"frames/source-{number}/{n:06d}.png")
            for number in range(count) for n in range(2)
        ]
        if actual_paths != expected_paths:
            raise ValueError("Actual snapshot paths differ from fixture source names")
        for archive in result["archives"]:
            validation = archive["member_validation"]
            if (validation["status"] != "pass" or validation["crc_status"] != "pass"
                    or validation["actual_count"] != archive["members"]
                    or validation["expected_count"] != archive["members"]):
                raise ValueError("MA archive validation does not cover all members")
        with zipfile.ZipFile(root / frames["path"]) as archive:
            if sorted(archive.namelist()) != sorted(expected_paths + expected_manifests):
                raise ValueError("Actual fixture archive layout differs")
        cases.append({
            "manifest_count": count, "result_path": result["report_path"],
            "external_archive_storage": external,
            "omitted_frames_rejected_exit_code": rejected.returncode,
            "source_frame_inventory": inventory, "current_archive_aliases": aliases,
            "result_sha256": sha(Path(result["report_path"])),
            "frame_members": actual_paths, "manifest_members": expected_manifests,
            "archives": result["archives"], "status": "pass",
        })
    report = {
        "contract_version": "a2v.archive-members-regression/1",
        "status": "pass", "execution_location": "MA",
        "scope": "actual_package_CLI_and_archive_members_with_artificial_bytes",
        "media_render_or_effect_pass_claimed": False,
        "fixture_media_is_artificial": True, "evidence_root": str(base),
        "cases": cases,
    }
    destination = Path(os.environ["A2V_OUTPUT_DIR"]) / (
        "package-members-regression-report.json"
    )
    write(destination, report)
    print(json.dumps({"report_path": str(destination), **report}, ensure_ascii=False))


if __name__ == "__main__":
    main()
