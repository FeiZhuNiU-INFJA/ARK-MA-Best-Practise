#!/usr/bin/env python3
"""Run Studio production operations in the MA sandbox, with a project-local ledger."""
import argparse
import base64
from contextlib import redirect_stdout
import fcntl
import hashlib
import json
import mimetypes
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import NamedTemporaryFile
import urllib.error
import urllib.request

from doubao_voice import NoRedirect
from studio_runtime import load, save, upload_asset
from production_gate import action_response

ARK_BASE = "https://ark.cn-beijing.volces.com/api/v3"
POST_ROUTES = {"/responses", "/contents/generations/tasks", "/files"}
GET_ROUTES = re.compile(r"/(?:files/[^/?]+|contents/generations/tasks/[^/?]+)")
ACTIONS = (
    "submit_production_plan", "submit_asset_review", "commit_edit", "submit_seed_media",
    "seed_media_status", "synthesize_speech", "review_reference", "review_media", "export_evidence",
)


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


class SandboxClient:
    def __init__(self, project):
        self.project = project
        self.ledger = project / ".studio"
        self.key = os.environ.get("A2V_SANDBOX_ARK_API_KEY")

    def clean(self, value):
        rendered = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
        if self.key:
            rendered = rendered.replace(self.key, "[REDACTED]")
        return re.sub(r"https://[^\s\"<>\\]*\?[^\s\"<>\\]*", "[SIGNED_URL]", rendered)

    def request(self, method, path, data=None, *, raw=None, content_length=None, content_type=None, timeout=120):
        if not ((method == "POST" and path in POST_ROUTES) or (method == "GET" and GET_ROUTES.fullmatch(path))):
            raise ValueError("此方舟操作不属于沙箱制作流程")
        if not self.key:
            raise ValueError("当前会话缺少沙箱方舟 Vault 凭据")
        headers = {"Authorization": "Bearer " + self.key}
        if data is not None:
            raw = json.dumps(data).encode()
            if len(raw) > 63 * 1024 * 1024:
                raise ValueError("方舟请求超过工作室的 63 MiB 请求体上限，请缩小参考素材")
            content_type = "application/json"
        if content_type:
            headers["Content-Type"] = content_type
        if content_length is not None:
            headers["Content-Length"] = str(content_length)
        req = urllib.request.Request(ARK_BASE + path, data=raw, headers=headers, method=method)
        try:
            with urllib.request.build_opener(NoRedirect).open(req, timeout=timeout) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            with error:
                raise RuntimeError(f"HTTP {error.code} {path}: {self.clean(error.read(1500).decode(errors='replace'))}") from None

    def upload_asset(self, path):
        with redirect_stdout(sys.stderr):
            return upload_asset(self, path)

    def artifact_path(self, basename, digest, limit=512 * 1024 * 1024):
        if not isinstance(basename, str) or not basename or Path(basename).name != basename:
            raise ValueError("使用工程中实际存在的文件名")
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError("使用实际文件的 SHA-256")
        uploads = Path(os.environ.get("A2V_UPLOAD_DIR", "/mnt/session/uploads")).resolve()
        for directory in (self.project, uploads):
            for candidate in directory.rglob(basename if not any(c in basename for c in "*?[]") else "*"):
                if candidate.name != basename:
                    continue
                path = candidate.resolve()
                if (path.is_relative_to(directory) and not path.is_relative_to(self.ledger)
                        and not path.is_relative_to(self.project / ".seed-audio") and path.is_file()
                        and 0 < path.stat().st_size <= limit and file_hash(path) == digest):
                    return path
        raise ValueError(f"未找到 SHA-256 匹配且大小符合要求的文件：{basename}")

    def seed_reference(self, path):
        mime = mimetypes.guess_type(path.name)[0]
        if not mime:
            raise ValueError("无法识别参考文件的媒体类型")
        return "data:" + mime + ";base64," + base64.b64encode(path.read_bytes()).decode("ascii")

    def target(self, path):
        target = (self.project / path).resolve()
        if (not target.is_relative_to(self.project) or target.is_relative_to(self.ledger)
                or target.is_relative_to(self.project / ".seed-audio")):
            raise ValueError("产物必须写入工程目录")
        return target

    def copy_verified(self, source, target):
        expected = file_hash(source)
        if target.exists():
            if target.is_file() and file_hash(target) == expected:
                return
            raise ValueError("目标路径已有内容不同的文件：" + str(target.relative_to(self.project)))
        target.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=target.parent, delete=False) as staged:
            partial = Path(staged.name)
        try:
            shutil.copyfile(source, partial)
            partial.replace(target)
        finally:
            partial.unlink(missing_ok=True)

    def publish_seed(self, work, record, receipt):
        target = self.target(record["output_path"])
        directory = target.parent / (target.name + ".seed")
        files = receipt["files"]
        for index, item in enumerate(files):
            destination = target if index == 0 else self.target(directory / item["basename"])
            self.copy_verified(work / item["basename"], destination)
        self.copy_verified(work / "seed-receipt.json", self.target(directory / "seed-receipt.json"))
        return {"status": "completed", "task_id": record.get("task_id"), "output_path": record["output_path"],
                "receipt": str((directory / "seed-receipt.json").relative_to(self.project)), "files": files,
                "file_count": len(files)}

    def publish_speech(self, work, state):
        receipt = state["receipt"]
        target = self.target(Path("assets/speech") / Path(receipt["audio_basename"]).stem)
        files = []
        for name in state["names"]:
            path = self.target(target / name)
            source = work / name
            self.copy_verified(source, path)
            files.append({"basename": name, "path": str(path.relative_to(self.project)), "sha256": file_hash(source)})
        return dict(receipt, files=files)

    def save_plan(self, plan):
        save(self.ledger / "plan.json", plan)


def execute(client, session, action, payload):
    client.ledger.mkdir(mode=0o700, exist_ok=True)
    with (client.ledger / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        plan = load(client.ledger / "plan.json")
        if action == "export_evidence":
            client.artifact_path(payload["basename"], payload["sha256"])
            commit = (plan or {}).get("_controller_edit")
            review = (plan or {}).get("_controller_media_reviews", {}).get(payload["sha256"])
            if not commit or commit["revision"] != plan["revision"] or not review or not review.get("coverage_complete"):
                raise ValueError("完整交付需当前版本的剪辑提交及定稿的完整审查")
            chunks = [{k: v for k, v in chunk.items() if k not in ("raw_response", "raw_findings")}
                      for chunk in review["chunks"]]
            return {"edit_commit": commit, "media_review": dict(review, chunks=chunks)}, True
        if action == "submit_seed_media" and payload.get("basename") and payload.get("sha256"):
            request = json.loads(client.artifact_path(payload["basename"], payload["sha256"], 2 * 1024 * 1024).read_bytes())
            client.target(request["output_path"])
        event = {"type": "agent.custom_tool_use", "name": action, "id": "sandbox", "input": payload}
        reply, plan = action_response(event, plan, client, session)
        if reply is None:
            raise ValueError("未知沙箱制作操作")
        if plan is not None:
            client.save_plan(plan)
        result = json.loads(reply["content"][0]["text"])
        return result, not reply["is_error"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--session", help=argparse.SUPPRESS)  # Older projects used this cache subdirectory.
    parser.add_argument("action", choices=ACTIONS)
    parser.add_argument("request", type=Path, help="本地 JSON 文件，字段见 Skill")
    args = parser.parse_args()
    try:
        if args.session is not None and not re.fullmatch(r"sesn-[\w-]+", args.session):
            raise ValueError("请传入当前方舟会话 ID")
        project = args.project.resolve(strict=True)
        # Production modules cache reports and provider job states under this directory.
        # Each CLI invocation owns a single project.
        import studio_runtime
        studio_runtime.PRIVATE = project / ".studio"
        payload = load(args.request)
        if not isinstance(payload, dict):
            raise ValueError("请求文件须为 JSON 对象")
        result, ok = execute(SandboxClient(project), args.session, args.action, payload)
    except (OSError, RuntimeError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        result, ok = {"status": "failed", "message": str(error)}, False
    print(json.dumps(result, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
