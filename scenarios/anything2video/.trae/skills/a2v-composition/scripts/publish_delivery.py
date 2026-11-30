"""MA内核当前内部成片与制作记录，按显式选项发布真实源归档。"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from delivery_paths import collect_platform_previews
from archive_publication import publication_names, copy_publication
from final_publication_gate import final_gate
from publication_transition import transition


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("task-dir", "delivery-dir", "script", "director", "video", "verification", "package",
                 "code2video-result"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--export-source-archives", action="store_true")
    parser.add_argument("--export-model-glb", type=Path)
    parser.add_argument("--sfx-verification", type=Path)
    parser.add_argument("--previous-publication", type=Path, action="append", default=[])
    parser.add_argument("--quality-note", default="")
    args = parser.parse_args()
    task = args.task_dir.resolve(strict=True)
    delivery = args.delivery_dir.resolve()
    authorized_work = Path(os.environ["A2V_WORK_DIR"]).resolve(strict=True)
    authorized_output = Path(os.environ["A2V_OUTPUT_DIR"]).resolve()
    if not task.is_relative_to(authorized_work) or task.is_relative_to(authorized_output):
        raise PermissionError("内部任务目录必须在本Session授权工作区")
    if delivery != authorized_output:
        raise PermissionError("可见交付直接使用本Session的A2V_OUTPUT_DIR，不建任务子目录")
    for prior in args.previous_publication:
        if not prior.resolve(strict=True).is_relative_to(authorized_work):
            raise PermissionError("旧发布回执须来自本Session授权工作区")
    for path in (args.video, args.verification, args.code2video_result):
        if not path.resolve(strict=True).is_relative_to(task):
            raise ValueError("末处理与验证回执须来自当前任务")
    if args.sfx_verification is not None and not args.sfx_verification.resolve(strict=True).is_relative_to(task):
        raise ValueError("音效核验须来自当前任务")
    eligibility = final_gate(args.video, args.code2video_result, args.verification, args.sfx_verification)
    previews = collect_platform_previews(task, delivery)
    sources = {"script.md": args.script, "director-breakdown.md": args.director,
               "final.mp4": args.video}
    if args.export_model_glb is not None:
        model = args.export_model_glb.resolve(strict=True)
        if not model.is_relative_to(task):
            raise PermissionError("模型须是本任务内的实际GLB")
        import struct
        with model.open("rb") as stream:
            header = stream.read(12)
        if len(header) != 12:
            raise ValueError("GLB缺真实容器头")
        magic, version, length = struct.unpack("<4sII", header)
        if magic != b"glTF" or version != 2 or length != model.stat().st_size:
            raise ValueError("模型导出不是完整GLB2")
        sources["model.glb"] = model
    for path in [*sources.values(), args.verification, args.package, args.code2video_result]:
        actual = path.resolve(strict=True)
        if not actual.is_relative_to(task) or not actual.is_file() or actual.stat().st_size == 0:
            raise ValueError(f"当前制作源必须为任务目录内真实非空文件：{path}")
    report = json.loads(args.verification.read_text())
    if report.get("technical_status") != "pass" or report.get("source_and_mix_status") != "pass":
        raise ValueError("发布须有最终规格、音轨和主声混入的实际通过报告")
    if Path(report["video"]).resolve() != args.video.resolve() or report["video_sha256"] != sha(args.video):
        raise ValueError("发布视频与最终核验不是同一版本")
    package = json.loads(args.package.read_text())
    if package.get("status") != "complete" or package.get("environment_evidence_delivery") is not False:
        raise ValueError("内部真实源包尚未完成，或混入环境文件")
    index_path = Path(package["source_index_path"]).resolve(strict=True)
    if not index_path.is_relative_to(task) or sha(index_path) != package["source_index_sha256"]:
        raise ValueError("源包当前索引不符，只能交draft")
    index = json.loads(index_path.read_text())
    inventory = package.get("source_frame_inventory")
    if (not isinstance(inventory, dict) or inventory.get("status") != "pass"
            or inventory.get("missing_manifests") != []
            or index.get("source_frame_inventory") != inventory):
        raise ValueError("源包缺实际源帧完整性登记，只能交draft并补齐归档")
    storage = package.get("archive_storage") or {}
    external_archive_dir = None
    if storage.get("mode") == "session_output_source":
        external_archive_dir = Path(storage["directory"]).resolve(strict=True)
        if (not external_archive_dir.is_relative_to(authorized_output / "source")
                or storage.get("output_source_directory") != str(authorized_output / "source")
                or index.get("archive_storage") != storage):
            raise PermissionError("源归档的输出存储边界或当前索引不符")
    roles = index.get("roles") or {}
    expected_roles = {
        "candidate_video": args.video,
        "code2video_result": args.code2video_result,
    }
    for role, actual in expected_roles.items():
        row = roles.get(role)
        if (not isinstance(row, dict) or (task / row["path"]).resolve(strict=True) != actual.resolve(strict=True)
                or row.get("sha256") != sha(actual) or row.get("status") != "ready"):
            raise ValueError("源包未绑定本次实际" + role + "，只能交draft")
    if "code2video_result" not in roles["candidate_video"].get("dependencies", []):
        raise ValueError("源包候选未依赖当前末处理角色，只能交draft")
    if args.export_source_archives:
        for row in package["archives"]:
            if row["role"] not in ("source_archive", "source_frames_archive"):
                continue
            source = (task / row["path"]).resolve(strict=True)
            authorized_archive = (source.is_relative_to(task)
                                  or external_archive_dir is not None
                                  and source.parent == external_archive_dir)
            if not authorized_archive or sha(source) != row["sha256"]:
                raise ValueError("实际源归档路径或hash不符")
            name = "source.zip" if row["role"] == "source_archive" else "source-frames.zip"
            sources[name] = source
    allowed = publication_names(sources)
    def is_platform_staging(path):
        return path.name == ".staging" and path.is_dir() and not path.is_symlink()

    def is_archive_storage(path):
        return (external_archive_dir is not None and path.name == "source"
                and path.is_dir() and not path.is_symlink()
                and path.resolve() == authorized_output / "source")

    def preserved_directory(path):
        return is_platform_staging(path) or is_archive_storage(path)

    history = transition(task, delivery, allowed, args.version,
                         args.previous_publication, preserved_directory)
    platform_entries = [
        {"name": path.name, "path": str(path), "kind": "platform_staging_directory",
         "operation": "preserved_without_reading_moving_or_deleting"}
        for path in delivery.iterdir() if is_platform_staging(path)
    ] if delivery.exists() else []
    unexpected = [
        {"name": path.name, "path": str(path),
         "kind": "file" if path.is_file() else "non_file",
         "bytes": path.stat().st_size if path.is_file() else None,
         "sha256": sha(path) if path.is_file() else None}
        for path in sorted(delivery.iterdir())
        if not preserved_directory(path) and (not path.is_file() or path.name not in allowed)
    ] if delivery.exists() else []
    if unexpected:
        diagnostic = task / f"source/evidence/publication/undeclared-outputs.{args.version}.json"
        diagnostic.parent.mkdir(parents=True, exist_ok=True)
        diagnostic.write_text(json.dumps({
            "contract_version": "a2v.publication-path-evidence/1",
            "allowed_names": sorted(allowed), "unexpected": unexpected,
            "operation": "read_only_identity_evidence_no_move_or_delete",
        }, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps({"diagnostic_path": str(diagnostic),
                          "unexpected_outputs": unexpected}, ensure_ascii=False), flush=True)
        raise ValueError("可见outputs存在本次声明交付集合以外的内容")
    files, archive_exports = copy_publication(
        sources, delivery, task / f"work/publication.{args.version}")
    if {p.name for p in delivery.iterdir() if not preserved_directory(p)} != allowed:
        raise ValueError("可见outputs须恰好包含本次声明的真实交付文件")
    receipt = {
        "contract_version": "a2v.visible-delivery/1", "status": "complete",
        "version": args.version, "observed_at": datetime.now(timezone.utc).isoformat(),
        "files": files, "internal_task_dir": str(task),
        "package_result_path": str(args.package), "visual_review": "not_requested",
        "source_archives_exported": args.export_source_archives,
        "archive_exports": archive_exports,
        "model_glb_exported": args.export_model_glb is not None,
        "platform_previews_preserved": previews,
        "platform_internal_entries_preserved": platform_entries,
        "scope": "只核发布路径及字节；媒体技术证据来自MA已有最终核验",
        "delivery_state": "final", "final_eligibility": eligibility,
        "source_index_path": str(index_path), "source_index_sha256": sha(index_path),
        "source_frame_inventory": inventory, "archive_storage": storage,
        "feishu_preferred_filename": "final.mp4",
        "previous_publications_archived": history,
        "creative_status": "partial" if args.quality_note.strip() else "not_independently_reviewed",
        "quality_note": args.quality_note.strip() or None,
    }
    path = task / f"source/results/composition/visible-delivery.{args.version}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"report_path": str(path), **receipt}, ensure_ascii=False))


if __name__ == "__main__":
    main()
