"""MA发布已存在的草稿视频，只命名draft，不冒称final或完整任务完成。"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from archive_publication import copy_publication
from delivery_paths import collect_platform_previews
from final_publication_gate import sha
from publication_transition import transition


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("task-dir", "delivery-dir", "video", "reason", "version"):
        parser.add_argument("--" + name, required=True, type=Path if name.endswith("dir") or name == "video" else str)
    parser.add_argument("--previous-publication", type=Path, action="append", default=[])
    args = parser.parse_args()
    task, delivery, video = Path(args.task_dir).resolve(strict=True), Path(args.delivery_dir).resolve(), Path(args.video).resolve(strict=True)
    if (not task.is_relative_to(Path(os.environ["A2V_WORK_DIR"]).resolve(strict=True))
            or task.is_relative_to(Path(os.environ["A2V_OUTPUT_DIR"]).resolve())
            or delivery != Path(os.environ["A2V_OUTPUT_DIR"]).resolve()
            or not video.is_relative_to(task) or not video.is_file() or video.stat().st_size == 0):
        raise PermissionError("draft只消费当前任务真实视频并发布到授权输出根")
    if not args.reason.strip():
        raise ValueError("draft须说明未完成末处理或核验的真实原因")
    collect_platform_previews(task, delivery)
    delivery.mkdir(parents=True, exist_ok=True)
    for prior in args.previous_publication:
        if not prior.resolve(strict=True).is_relative_to(Path(os.environ["A2V_WORK_DIR"]).resolve(strict=True)):
            raise PermissionError("旧发布回执须来自本Session授权工作区")
    history = transition(task, delivery, {"draft.mp4"}, args.version, args.previous_publication,
                         lambda p: p.name == ".staging" and p.is_dir() and not p.is_symlink()
                         or p.name == "source" and p.is_dir() and not p.is_symlink())
    files, _ = copy_publication({"draft.mp4": video}, delivery, task / f"work/draft-publication.{args.version}")
    receipt = {"contract_version": "a2v.visible-draft/1", "delivery_state": "draft", "status": "partial",
               "reason": args.reason, "version": args.version, "files": files,
               "source_video": str(video), "source_sha256": sha(video),
               "observed_at": datetime.now(timezone.utc).isoformat(),
               "final_eligibility": "not_proven", "scope": "只复制真实草稿；不代表最终技术或内容通过"}
    receipt["previous_publications_archived"] = history
    path = task / f"source/results/composition/visible-draft.{args.version}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"report_path": str(path), **receipt}, ensure_ascii=False))


if __name__ == "__main__":
    main()
