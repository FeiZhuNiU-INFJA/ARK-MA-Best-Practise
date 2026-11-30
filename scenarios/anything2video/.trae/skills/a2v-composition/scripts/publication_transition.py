"""只迁移同Session实际发布回执证明的旧字节，保留历史再发布新版本。"""
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
from archive_publication import sha


def transition(task, delivery, allowed, version, previous=(), preserved=lambda p: False):
    receipts = list((task / "source/results/composition").glob("visible-*.json"))
    # 显式跨任务回执仍须由调用者在授权工作区检查。
    receipts.extend(Path(p) for p in previous)
    proven = {}
    for path in receipts:
        data = json.loads(path.read_text())
        if data.get("contract_version") not in {"a2v.visible-delivery/1", "a2v.visible-draft/1"}:
            continue
        for row in data.get("files", []):
            name = row.get("name")
            if not name or Path(name).name != name or Path(row["path"]).resolve() != (delivery/name).resolve():
                continue
            proven.setdefault(name, []).append((path, row))
    entries = [p for p in delivery.iterdir() if not preserved(p)] if delivery.exists() else []
    planned = []
    for path in entries:
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"未知或非普通输出保留，不能迁移：{path}")
        matches = [(receipt, row) for receipt, row in proven.get(path.name, [])
                   if row.get("bytes") == path.stat().st_size and row.get("sha256") == sha(path)]
        if not matches:
            if path.name not in allowed:
                raise ValueError(f"退役输出没有同Session实际发布回执与当前字节证明：{path}")
            receipt, row = None, {"bytes": path.stat().st_size, "sha256": sha(path)}
        else:
            receipt, row = matches[-1]
        planned.append((path, receipt, row))
    if not planned:
        return []
    archive = task / f"source/history/publication/{version}"
    archive.mkdir(parents=True, exist_ok=False)
    rows = []
    for path, receipt, row in planned:
        target = archive/path.name
        shutil.copyfile(path, target)
        if sha(target) != row["sha256"]:
            raise ValueError("历史发布备份字节不符；旧输出保留")
        record = {"name": path.name, "sha256": row["sha256"], "bytes": row["bytes"],
                  "prior_receipt": str(receipt) if receipt else None,
                  "prior_receipt_sha256": sha(receipt) if receipt else None,
                  "ownership": "proven_publication" if receipt else "explicit_current_target",
                  "archived_path": str(target),
                  "operation": "archive_before_replace" if path.name in allowed else "archive_then_retire"}
        rows.append(record)
    evidence = archive/"transition.json"
    evidence.write_text(json.dumps({"contract_version": "a2v.publication-transition/1",
        "observed_at": datetime.now(timezone.utc).isoformat(), "files": rows,
        "allowed_names": sorted(allowed)}, ensure_ascii=False, indent=2)+"\n")
    for path, _, row in planned:
        if sha(path) != row["sha256"]:
            raise ValueError("输出在迁移期间发生改变；保留当前文件")
    for path, _, _ in planned:
        if path.name not in allowed:
            path.unlink()
    return rows
