"""MA内按真实任务目录、当前角色与帧清单打包完整广告源文件；不生成或重测媒体。"""
import argparse
import errno
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import uuid
import zipfile
from delivery_paths import collect_platform_previews


ENVIRONMENT_NAMES = {
    "blender-probe.png", "blender-probe.log", "runtime-capabilities.json",
    "blender-capabilities.json", "renderer-capabilities.json",
    "prebuilt-runtime.json", "session-start.json", "build-manifest.json",
}


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def environment_file(path):
    return path.name in ENVIRONMENT_NAMES or any(
        part in ("runtime-build", "runtime-session") for part in path.parts
    )


def relative_member(value):
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise ValueError("归档成员须为安全包内相对路径")
    return path.as_posix()


def verify_archive(path, expected):
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if sorted(names) != sorted(expected):
            raise ValueError(f"真实归档成员不覆盖已登记清单：{path}")
        damaged = archive.testzip()
        if damaged is not None:
            raise ValueError(f"真实归档成员CRC不符：{path}：{damaged}")
    return {
        "status": "pass", "expected_count": len(expected),
        "actual_count": len(names), "crc_status": "pass",
        "scope": "actual_complete_archive_members_and_crc_not_media_rebuild",
    }


def link_current(source, destination):
    """Publish the legacy current filename while retaining the versioned archive."""
    temporary = destination.with_name(destination.name + ".link-" + uuid.uuid4().hex)
    try:
        try:
            os.link(source, temporary)
        except OSError as error:
            if error.errno not in (errno.EPERM, errno.EOPNOTSUPP, errno.ENOSYS, errno.EXDEV):
                raise
            temporary.symlink_to(os.path.relpath(source, temporary.parent))
            if temporary.resolve(strict=True) != source.resolve(strict=True):
                raise ValueError("归档入口指向了错误的版本包")
            operation = "relative_symlink"
        else:
            if not temporary.samefile(source):
                raise ValueError("归档硬链接与版本包不符")
            operation = "same_inode_hardlink"
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    return {"path": str(destination), "source_path": str(source),
            "operation": operation, "additional_archive_bytes": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--archive-dir", type=Path,
                        help="显式使用本会话outputs/source内的归档目录，减少工作盘占用")
    args = parser.parse_args()
    if not re.fullmatch(r"v[0-9]{3,}", args.version):
        raise ValueError("版本须为vNNN")
    root = args.output_dir.resolve(strict=True)
    # 这是授权帧来源的边界，不是必须已经存在的打包缓存目录。
    # 每个实际源帧仍在actual()中严格解析并核真实字节。
    work = args.work_dir.resolve()
    visible = os.environ.get("A2V_OUTPUT_DIR")
    if visible and root.is_relative_to(Path(visible).resolve()):
        raise ValueError("源包与索引必须写内部任务目录，不能写可见outputs")
    archive_dir = (root / "source/package/archives" if args.archive_dir is None
                   else args.archive_dir.resolve())
    external_archives = not archive_dir.is_relative_to(root)
    if external_archives and (
            not visible or not archive_dir.is_relative_to(Path(visible).resolve() / "source")):
        raise PermissionError("外部归档目录只允许本会话outputs/source下的显式目录")
    archive_storage = {
        "mode": "session_output_source" if external_archives else "internal_task",
        "directory": str(archive_dir),
        "output_source_directory": str(Path(visible).resolve() / "source")
        if external_archives else None,
        "archive_bytes_duplicated_in_work_disk": False,
    }
    spec_path = args.spec.resolve(strict=True)
    spec = json.loads(spec_path.read_text())
    if spec.get("contract_version") != "a2v.source-package-input/1":
        raise ValueError("需a2v.source-package-input/1")
    if not isinstance(spec.get("task_id"), str) or not spec["task_id"]:
        raise ValueError("task_id须为非空字符串")
    includes = spec.get("include_paths")
    current = spec.get("current_roles")
    if not isinstance(includes, list) or not includes or not isinstance(current, list) or not current:
        raise ValueError("include_paths和current_roles须为非空数组")
    # ViewMedia的散列名副本属于本任务预览，正常归入source后一起保全。
    # 用户制作文件或未知文件不在这一规则中。
    previews = collect_platform_previews(root, Path(visible)) if visible else []
    targets = {
        "source": root / "source.zip",
        "frames": root / "source-frames.zip",
        "archive_source": archive_dir / f"source.{args.version}.zip",
        "archive_frames": archive_dir / f"source-frames.{args.version}.zip",
        "snapshot": root / f"source/package/source-index.{args.version}.json",
        "input": root / f"source/package/package-input.{args.version}.json",
        "index": root / "source/index.json",
        "result": root / f"source/results/package/package-result.{args.version}.json",
    }
    if any(targets[key].exists() for key in ("archive_source", "archive_frames", "snapshot", "input", "result")):
        raise ValueError("本次归档版本已占用，须使用未占用的新版本")

    def actual(path, allowed_work=False):
        result = Path(path).resolve(strict=True)
        if not result.is_relative_to(root) and not (allowed_work and result.is_relative_to(work)):
            raise PermissionError(f"路径不属于本任务输出或授权工作目录：{result}")
        if environment_file(result):
            raise ValueError(f"环境证据不能作为制作源：{result}")
        return result

    verification = actual(spec["final_verification_path"])
    report = json.loads(verification.read_text())
    if report.get("technical_status") != "pass" or report.get("source_and_mix_status") != "pass":
        raise ValueError("完整广告的最终技术/主声混入核验须已通过")
    video = actual(report["video"])
    if sha(video) != report["video_sha256"]:
        raise ValueError("打包的当前成片与最终核验字节不符")

    roles = {}
    for row in current:
        if not isinstance(row, dict):
            raise ValueError("current_roles每项须为对象")
        role = row["role"]
        if role == "final_video":
            raise ValueError("发布前源包视频角色须为candidate_video；无末处理发布资格不能叫final")
        dependencies = row.get("dependencies", [])
        if not isinstance(role, str) or not role or role in roles:
            raise ValueError("当前role须为唯一非空字符串")
        if not isinstance(dependencies, list) or any(not isinstance(item, str) for item in dependencies):
            raise ValueError("dependencies须为role字符串数组")
        path = actual(row["path"])
        if not path.is_file() or not isinstance(row["version"], str):
            raise ValueError("当前角色须指向真实文件及明确版本")
        roles[role] = {
            "path": path.relative_to(root).as_posix(), "version": row["version"],
            "bytes": path.stat().st_size, "sha256": sha(path),
            "status": "ready", "dependencies": dependencies,
        }
    if any(dep not in roles for row in roles.values() for dep in row["dependencies"]):
        raise ValueError("当前角色引用了不存在的dependency")
    if "candidate_video" in roles:
        candidate = roles["candidate_video"]
        processing = roles.get("code2video_result")
        if processing is None or "code2video_result" not in candidate["dependencies"]:
            raise ValueError("当前draft候选须依赖已登记的code2video_result")
        if (root / candidate["path"] != video
                or candidate["sha256"] != report["video_sha256"]):
            raise ValueError("源包candidate_video与当前实际核验视频不符")
        result = json.loads((root / processing["path"]).read_text())
        if (result.get("contract_version") != "a2v.final-result/1"
                or Path(result["output"]).resolve(strict=True) != video
                or result["sha256"] != candidate["sha256"]
                or result.get("code2video_pass", {}).get("status") != "pass"):
            raise ValueError("源包末处理角色未绑定同一真实draft，只能交draft")

    excluded = {path.resolve() for path in targets.values()}
    archive_folders = {(root / "source/package/archives").resolve(), archive_dir}
    members = {}
    for value in includes:
        path = actual(value)
        files = [path] if path.is_file() else sorted(path.rglob("*"))
        for entry in files:
            if not entry.is_file() or entry.name == ".DS_Store" or "__pycache__" in entry.parts:
                continue
            resolved = actual(entry)
            if resolved in excluded or any(resolved.is_relative_to(folder) for folder in archive_folders):
                continue
            name = relative_member(entry.relative_to(root).as_posix())
            if name in members and members[name] != resolved:
                raise ValueError("归档成员路径冲突")
            members[name] = resolved
    for role, row in roles.items():
        if row["path"] not in members and root / row["path"] != video:
            raise ValueError(f"源归档未包含当前角色文件：{role}")

    frame_manifest_value = spec.get("frame_manifest_path")
    extra_manifests = spec.get("frame_manifest_paths", [])
    if not isinstance(extra_manifests, list):
        raise ValueError("frame_manifest_paths须为真实清单路径数组")
    frames = []
    frame_manifest = None
    manifests = []
    values = ([frame_manifest_value] if frame_manifest_value is not None else []) + extra_manifests
    if any(not isinstance(value, str) or not value for value in values):
        raise ValueError("源帧清单路径须为非空字符串")
    supplied = {actual(value) for value in values}
    discovered = set()
    for name, path in members.items():
        if path.suffix.lower() != ".json":
            continue
        try:
            document = json.loads(path.read_text())
        except (ValueError, UnicodeError):
            continue
        if not isinstance(document, dict):
            continue
        if document.get("contract_version") == "a2v.source-frames/1":
            discovered.add(path)
        # Capture/measurement receipts expose these actual production paths.
        reference = document.get("frame_manifest")
        if isinstance(reference, str) and reference:
            referenced = Path(reference)
            if not referenced.is_absolute():
                referenced = root / referenced
            discovered.add(actual(referenced))
    missing = discovered - supplied
    if missing:
        raise ValueError("源包输入遗漏已登记的真实源帧清单，须补齐后订正新版本："
                         + ", ".join(str(path) for path in sorted(missing)))
    for manifest_index, value in enumerate(dict.fromkeys(values)):
        current_manifest = actual(value)
        manifests.append(current_manifest)
        if frame_manifest is None:
            frame_manifest = current_manifest
        manifest = json.loads(current_manifest.read_text())
        if manifest.get("contract_version") != "a2v.source-frames/1":
            raise ValueError("源帧清单须为a2v.source-frames/1")
        rows = manifest.get("frames")
        if not isinstance(rows, list) or not rows or manifest.get("count") != len(rows):
            raise ValueError("真实源帧清单为空或count不符")
        if [row.get("local_frame") for row in rows] != list(range(len(rows))):
            raise ValueError("源帧局部编号不连续")
        for row in rows:
            path = actual(row["path"], allowed_work=True)
            if not path.is_file() or path.stat().st_size != row["bytes"] or sha(path) != row["sha256"]:
                raise ValueError(f"真实源帧字节与清单不符：{path}")
            prefix = "frames/" if len(set(values)) == 1 else f"frames/source-{manifest_index}/"
            name = relative_member(prefix + path.name)
            if any(name == item["archive_path"] for item in frames):
                raise ValueError("源帧归档成员名重复")
            frames.append({"path": path, "archive_path": name, "sha256": row["sha256"]})

    now = datetime.now(timezone.utc).isoformat()
    frame_inventory = {
        "status": "pass", "requirement": "all_registered_source_manifests",
        "discovered_manifest_count": len(discovered), "supplied_manifest_count": len(supplied),
        "missing_manifests": [], "frame_count": len(frames),
        "manifests": [{"path": str(path), "sha256": sha(path)}
                      for path in sorted(supplied)],
        "scope": "included_source_manifests_and_capture_receipts_to_actual_frame_bytes",
    }
    snapshot = {
        "contract_version": "a2v.source-snapshot/1", "task_id": spec["task_id"],
        "version": args.version, "observed_at": now, "roles": roles,
        "files": [{"archive_path": name, "bytes": path.stat().st_size, "sha256": sha(path)}
                  for name, path in sorted(members.items())],
        "frame_manifest_path": frame_manifest.relative_to(root).as_posix() if frame_manifest else None,
        "frame_manifest_paths": [path.relative_to(root).as_posix() for path in manifests],
        "source_frames": [{
            "original_path": str(row["path"]), "archive_path": row["archive_path"],
            "sha256": row["sha256"], "bytes": row["path"].stat().st_size,
        } for row in frames],
        "frame_count": len(frames), "visual_review": "not_requested",
        "source_frame_inventory": frame_inventory, "archive_storage": archive_storage,
        "scope": "归档前源资产快照；归档哈希由外部source/index.json记录，避免自哈希循环",
    }
    write(targets["snapshot"], snapshot)
    targets["input"].parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(spec_path, targets["input"])
    for key in ("snapshot", "input"):
        path = targets[key]
        members[path.relative_to(root).as_posix()] = path

    targets["archive_source"].parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(targets["archive_source"], "w", zipfile.ZIP_DEFLATED, allowZip64=True) as archive:
        for name, path in sorted(members.items()):
            archive.write(path, name)
    source_validation = verify_archive(targets["archive_source"], list(members))
    def archive_path(path):
        return str(path) if external_archives else path.relative_to(root).as_posix()

    archives = [{
        "role": "source_archive", "path": archive_path(targets["archive_source"]), "version": args.version,
        "bytes": targets["archive_source"].stat().st_size, "sha256": sha(targets["archive_source"]),
        "members": source_validation["actual_count"],
        "member_validation": source_validation,
        "member_paths_source": "source_snapshot.files[].archive_path及本版本snapshot/input",
    }]
    if frames:
        with zipfile.ZipFile(targets["archive_frames"], "w", zipfile.ZIP_STORED, allowZip64=True) as archive:
            for row in frames:
                archive.write(row["path"], row["archive_path"])
            for n, path in enumerate(manifests):
                name = "source-frame-manifest.json" if len(manifests) == 1 else f"manifests/source-{n}.json"
                archive.write(path, name)
        manifest_names = (["source-frame-manifest.json"] if len(manifests) == 1 else
                          [f"manifests/source-{n}.json" for n in range(len(manifests))])
        frame_validation = verify_archive(
            targets["archive_frames"],
            [row["archive_path"] for row in frames] + manifest_names,
        )
        archives.append({
            "role": "source_frames_archive", "path": archive_path(targets["archive_frames"]), "version": args.version,
            "bytes": targets["archive_frames"].stat().st_size, "sha256": sha(targets["archive_frames"]),
            "members": frame_validation["actual_count"], "frame_count": len(frames),
            "member_validation": frame_validation,
            "frame_paths_source": "source_snapshot.source_frames[].archive_path",
            "manifest_members": manifest_names,
        })
    # 内部同盘用硬链接；显式输出存储不复制回工作盘。
    current_aliases = []
    if not external_archives:
        current_aliases.append(link_current(targets["archive_source"], targets["source"]))
        if frames:
            current_aliases.append(link_current(targets["archive_frames"], targets["frames"]))
    index = {
        "contract_version": "a2v.source-index/1", "task_id": spec["task_id"],
        "version": args.version, "observed_at": now, "roles": roles,
        "current": {role: row["path"] for role, row in roles.items()}, "archives": archives,
        "source_snapshot": targets["snapshot"].relative_to(root).as_posix(),
        "source_frame_inventory": frame_inventory, "archive_storage": archive_storage,
        "current_archive_aliases": current_aliases,
        "environment_evidence_delivery": False, "visual_review": "not_requested",
    }
    write(targets["index"], index)
    result = {
        "contract_version": "a2v.source-package/1", "task_id": spec["task_id"],
        "result_version": args.version, "status": "complete", "observed_at": now,
        "source_index_path": str(targets["index"]), "source_index_sha256": sha(targets["index"]),
        "source_snapshot_path": str(targets["snapshot"]), "archives": archives,
        "current_roles": len(roles), "environment_evidence_delivery": False,
        "platform_previews_preserved": previews,
        "source_frame_inventory": frame_inventory, "archive_storage": archive_storage,
        "current_archive_aliases": current_aliases,
        "visual_review": "not_requested", "scope": "实际文件字节/成员与已通过最终报告；不重建、不审画面",
    }
    write(targets["result"], result)
    print(json.dumps({"report_path": str(targets["result"]), **result}, ensure_ascii=False))


if __name__ == "__main__":
    main()
