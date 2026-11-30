#!/usr/bin/env python3
"""Generate upload archives and reviewable MA requests; make no network calls."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile


ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def skill_files(directory):
    return sorted(
        p for p in directory.rglob("*")
        if p.is_file() and p.name != ".DS_Store"
        and "__pycache__" not in p.parts and p.suffix != ".pyc"
    )


def environment_config(root):
    environment = load(root / "config/environment.json")
    for field in ("build_script", "setup_script"):
        environment["config"][field] = (root / "environment" / f"{field}.sh").read_text(encoding="utf-8")
    return environment


def prepare(args):
    build = ROOT / "build"
    build.mkdir(exist_ok=True)
    save(build / "create-environment.json", environment_config(ROOT))

    agent = load(ROOT / "config/agent.json")
    if args.model_config:
        agent["model"] = load(Path(args.model_config).resolve())
    if not agent.get("model", {}).get("id"):
        raise ValueError("model.id 不能为空，请填写当前账户可用模型。")
    if agent["model"].get("reasoning_effort") != "high":
        raise ValueError("Seedance Managed Agent 需要 reasoning_effort=high。")
    agent["system"] = (ROOT / "prompts/system.md").read_text(encoding="utf-8")

    catalog = []
    for directory in sorted((ROOT / ".trae/skills").iterdir()):
        skill = directory / "SKILL.md"
        if not skill.is_file():
            continue
        text = skill.read_text(encoding="utf-8")
        frontmatter = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|$)", text, re.S)
        if frontmatter is None:
            raise ValueError(f"缺少 frontmatter: {skill}")
        fields = frontmatter.group(1)
        name_match = re.search(r"^name:\s*(\S+)\s*$", fields, re.M)
        desc_match = re.search(r"^description:\s*(.+)$", fields, re.M)
        if name_match is None or desc_match is None or not desc_match.group(1).strip():
            raise ValueError(f"缺少 name/description: {skill}")
        if name_match.group(1) != directory.name:
            raise ValueError(f"技能 name 与目录名不一致: {skill}")
        files = skill_files(directory)
        archive_path = build / "skills" / f"{directory.name}.zip"
        archive_path.parent.mkdir(exist_ok=True)
        with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in files:
                archive.write(path, path.relative_to(directory.parent).as_posix())
        catalog.append({
            "name": directory.name,
            "description": desc_match.group(1).strip(),
            "source": skill.relative_to(ROOT).as_posix(),
            "upload_zip": archive_path.relative_to(ROOT).as_posix(),
            "file_count": len(files),
            "sha256": hashlib.sha256(archive_path.read_bytes()).hexdigest(),
        })
    if not catalog:
        raise ValueError("没有发现技能。")
    save(build / "skill-uploads.json", catalog)

    bindings = load(Path(args.bindings).resolve()) if args.bindings else None
    if bindings is None:
        agent["skills"] = [
            {"type": "custom", "skill_id": f"<SKILL_ID:{s['name']}>", "version": "1"}
            for s in catalog
        ]
        save(build / "create-agent.draft.json", agent)
        print(json.dumps({
            "status": "prepared_locally_no_cloud_calls",
            "skill_count": len(catalog),
            "environment": "build/create-environment.json",
            "agent_draft": "build/create-agent.draft.json",
            "next": "上传技能后填写 config/bindings.json，再传 --bindings。",
        }, ensure_ascii=False))
        return

    skills = bindings.get("skills")
    if not isinstance(skills, dict):
        raise ValueError("bindings.skills 必须是按技能名索引的对象。")
    refs = []
    for item in catalog:
        value = skills.get(item["name"])
        if not isinstance(value, dict):
            raise ValueError(f"缺少技能绑定: {item['name']}")
        skill_id, version = value.get("id"), value.get("version")
        if not isinstance(skill_id, str) or not skill_id or "<" in skill_id:
            raise ValueError(f"填写实际 skill id: {item['name']}")
        if not isinstance(version, str) or not version or "<" in version:
            raise ValueError(f"填写服务返回的技能版本字符串: {item['name']}")
        refs.append({"type": "custom", "skill_id": skill_id, "version": version})
    agent["skills"] = refs
    save(build / "create-agent.json", agent)

    agent_ref = bindings.get("agent") or {}
    agent_id = agent_ref.get("id")
    environment_id = bindings.get("environment_id")
    if not agent_id or not environment_id:
        print(json.dumps({
            "status": "agent_request_prepared_no_cloud_calls",
            "agent": "build/create-agent.json",
            "next": "创建 Environment 与 Agent 后填写返回的 ID/version，再生成 Session 请求。",
        }, ensure_ascii=False))
        return
    if not isinstance(agent_id, str) or "<" in agent_id:
        raise ValueError("填写实际 Agent ID。")
    if not isinstance(environment_id, str) or "<" in environment_id:
        raise ValueError("填写实际 Environment ID。")
    version = agent_ref.get("version")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise ValueError("Agent version 必须为服务返回的正整数。")
    vault_ids = bindings.get("vault_ids", [])
    if not isinstance(vault_ids, list) or not all(
        isinstance(v, str) and v and "<" not in v for v in vault_ids
    ):
        raise ValueError("vault_ids 必须是实际 Vault ID 字符串数组。")
    resources = bindings.get("resources", [])
    if not isinstance(resources, list):
        raise ValueError("resources 必须是数组。")
    for resource in resources:
        if not isinstance(resource, dict) or resource.get("type") != "file":
            raise ValueError("此模板的 resources 仅接受 type=file。")
        file_id = resource.get("file_id")
        mount = resource.get("mount_path")
        if not isinstance(file_id, str) or not file_id or "<" in file_id:
            raise ValueError("素材 file_id 必须填写上传返回的实际 ID。")
        if (
            not isinstance(mount, str) or not mount
            or mount.startswith("/") or "\\" in mount
            or any(part in ("", ".", "..") for part in mount.split("/"))
        ):
            raise ValueError("素材 mount_path 必须是正常的相对路径。")
    workspace = bindings.get("workspace") or {}
    if not workspace.get("tos_bucket") or not (workspace.get("tos_key") or "").endswith("/"):
        raise ValueError("Provide an existing private per-session TOS prefix in bindings.workspace")
    resources = [*resources, {"type": "tos", "access": "read_write",
                              "tos_bucket": workspace["tos_bucket"], "tos_key": workspace["tos_key"]}]
    session = {
        "agent": {"type": "agent", "id": agent_id, "version": version},
        "environment_id": environment_id,
        "title": bindings.get("title") or "Anything2Video 首次制作",
        "vault_ids": vault_ids,
        "resources": resources,
    }
    save(build / "create-session.json", session)
    print(json.dumps({
        "status": "requests_prepared_no_cloud_calls",
        "agent": "build/create-agent.json",
        "session": "build/create-session.json",
        "note": "Session 请求不带 initial_events；创建后先核对快照，再发任务。",
    }, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bindings", help="本人账号的技能/Agent/Environment/Vault/素材绑定 JSON")
    parser.add_argument("--model-config", help="完整替换 Agent model 的 JSON 文件")
    prepare(parser.parse_args())
