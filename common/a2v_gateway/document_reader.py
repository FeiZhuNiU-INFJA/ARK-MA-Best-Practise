"""Provision short-lived isolated MA sessions for sender-authorized document reads."""
import json
import logging
import os
from pathlib import Path
import re
import shlex
import threading
import time
import uuid

from .tos_download import tos_client


TOOL = {"type": "custom", "name": "authorize_feishu_doc",
        "description": "仅当本轮任务需要飞书文档正文时调用。传本轮用户消息中的原始链接。"
                       "授权后由独立沙箱读取，返回生产沙箱内的正文路径。只需展示或引用链接时不要调用。",
        "input_schema": {"type": "object", "properties": {"url": {"type": "string"}},
                         "required": ["url"], "additionalProperties": False}}


def gateway_agent(client, agent_id):
    agent = client.request("GET", "/agents/" + agent_id)
    return {"type": "agent_with_overrides", "id": agent_id, "version": agent["version"], "model": agent["model"],
            "tools": [t for t in agent["tools"] if t.get("name") != TOOL["name"]] + [TOOL]}


def save(path, record):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(record))
    tmp.replace(path)


def delete(client, path):
    try:
        client.request("DELETE", path, timeout=20)
    except RuntimeError as exc:
        if not str(exc).startswith("HTTP 404 "):
            raise


def cleanup(client, storage, path):
    record = json.loads(path.read_text())
    if record.get("credential"):
        delete(client, "/vaults/" + record["vault"] + "/credentials/" + record["credential"])
        record.pop("credential")
        save(path, record)
    if record.get("session"):
        endpoint = "/sessions/" + record["session"]
        try:
            delete(client, endpoint)
        except RuntimeError as exc:
            if "InvalidAction" not in str(exc) and not str(exc).startswith("HTTP 409 "):
                raise
            client.request("POST", endpoint + "/events", {"events": [{"type": "user.interrupt"}]})
            for _ in range(15):
                if client.request("GET", endpoint)["status"] in ("idle", "terminated"):
                    break
                time.sleep(1)
            delete(client, endpoint)
        record.pop("session")
        save(path, record)
    if record.get("vault"):
        delete(client, "/vaults/" + record["vault"])
        record.pop("vault")
        save(path, record)
    if storage is None:
        storage = tos_client(os.environ["A2V_TOS_ACCOUNT_ID"])
    for name in (".mount", "status", "document.txt"):
        storage.delete_object(record["bucket"], record["prefix"] + name)
    path.unlink()


_agent_lock = threading.Lock()
_active = set()
_journal_lock = threading.Lock()


def reader_agent(client, model, root):
    # A production base agent may require enabling unrelated multimedia tools.
    # Use a separate base with only one confirmation-gated tool.
    path = root / "document-reader-agent.json"
    with _agent_lock:
        if not path.exists():
            bash = {"type": "agent_toolset_20260916", "default_config": {"enabled": False,
                    "permission_policy": {"type": "always_ask"}}, "configs": [{"name": "bash", "enabled": True,
                    "permission_policy": {"type": "always_ask"}}]}
            agent = client.request("POST", "/agents", {
                "name": "feishu-document-reader", "model": model,
                "system": "只调用一次 Bash，command 必须严格为 true，然后结束。", "tools": [bash]})
            save(path, {"id": agent["id"], "version": agent["version"]})
        return {"type": "agent_with_overrides", **json.loads(path.read_text()), "model": model}


def recover(client, root):
    for path in (root / "document-readers").glob("*.json"):
        with _journal_lock:
            if path in _active:
                continue
            _active.add(path)
        try:
            cleanup(client, None, path)
        except Exception as exc:
            logging.getLogger(__name__).warning("读取资源清理将在下一轮重试：%s", type(exc).__name__)
        finally:
            with _journal_lock:
                _active.discard(path)


def read_in_sandbox(client, state, root, parent, url, token, stopped):
    if stopped():
        raise RuntimeError("任务已停止")
    parent_info = client.request("GET", "/sessions/" + parent)
    workspaces = [r for r in parent_info["resources"] if r["type"] == "tos" and r.get("access") == "read_write"]
    if len(workspaces) != 1:
        raise RuntimeError("生产会话缺少唯一可写工作区")
    parent_mount = workspaces[0]
    location = client.request("GET", "/environments/" + state["environment_id"])["config"]["tos"]
    base = location["prefix"].rstrip("/") + "/"
    bucket = location["bucket"]
    if parent_mount["tos_bucket"] != bucket or not parent_mount["tos_key"].startswith(base + "work/"):
        raise RuntimeError("生产会话工作区归属不符")
    storage = tos_client(os.environ["A2V_TOS_ACCOUNT_ID"])
    rid = uuid.uuid4().hex
    journal = root / "document-readers"
    journal.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = journal / (rid + ".json")
    prefix = base + "document-readers/" + rid + "/"
    record = {"bucket": bucket, "prefix": prefix}
    with _journal_lock:
        _active.add(path)
    try:
        save(path, record)
        storage.put_object(bucket, prefix + ".mount", content=b"reader")
        vault = client.request("POST", "/vaults", {"display_name": "feishu-reader-" + rid})["id"]
        record["vault"] = vault
        save(path, record)  # Record cleanup ownership before adding any credential.
        try:
            credential = client.request("POST", "/vaults/" + vault + "/credentials", {
                "display_name": "document-read", "auth": {"type": "env_oauth", "secret_name": "FEISHU_READER_TOKEN",
                "access_token": token, "networking": {"type": "limited", "allowed_hosts": ["open.feishu.cn"]}}})
        except Exception:
            raise RuntimeError("文档只读凭证配置失败") from None

        record["credential"] = credential["id"]
        save(path, record)

        script = Path(__file__).with_name("sandbox_document.py").read_text()
        setup = "python3 - " + shlex.quote(url) + " <<'FEISHU_READER_PY'\n" + script + "\nFEISHU_READER_PY"
        session = client.request("POST", "/sessions", {
            "agent": reader_agent(client, parent_info["agent"]["model"], root),
            "environment": {"type": "environment_with_overrides", "id": state["environment_id"],
                            "config": {"type": "cloud", "env": {}, "setup_script": setup}},
            "resources": [{"type": "tos", "access": "read_write", "tos_bucket": bucket, "tos_key": prefix}],
            "vault_ids": [vault], "title": "Feishu document reader " + rid})["id"]
        record["session"] = session
        save(path, record)
        endpoint = "/sessions/" + session + "/events"
        client.request("POST", endpoint, {"events": [{"type": "user.message", "content": [
            {"type": "text", "text": "调用 Bash 执行 true 来启动沙箱。"}]}]})
        deadline = time.monotonic() + 180
        approved = set()
        while time.monotonic() < deadline and not stopped():
            try:
                status = storage.get_object(bucket, prefix + "status").read(100).decode("ascii")
            except Exception as error:
                if getattr(error, "status_code", None) != 404:
                    raise
            else:
                if status != "ok":
                    code = status if re.fullmatch(r"(?:feishu|http)_\d+|unsupported_wiki_node|empty_document|network_error|credential_unavailable", status) else "read_error"
                    raise RuntimeError("飞书沙箱读取失败：" + code)
                dest = "feishu-documents/" + rid + ".txt"
                storage.copy_object(bucket, parent_mount["tos_key"].rstrip("/") + "/" + dest, bucket, prefix + "document.txt")
                return "/mnt/session/storage/" + dest
            events = client.request("GET", endpoint + "?limit=100&order=desc")["data"]
            idle = next((e for e in events if e["type"] == "session.status_idle"), {})
            reason = idle.get("stop_reason") or {}
            for eid in reason.get("event_ids", []):
                if eid in approved:
                    continue
                use = next((e for e in events if e.get("id") == eid), {})
                args = use.get("input") or {}
                if (str(use.get("name")).lower() != "bash" or args.get("command") != "true"
                        or set(args) - {"command", "description", "timeout"}):
                    raise RuntimeError("文档读取会话请求了预期外的工具操作")
                client.request("POST", endpoint, {"events": [{"type": "user.tool_confirmation",
                               "tool_use_id": eid, "result": "allow"}]})
                approved.add(eid)
            time.sleep(2)
        raise RuntimeError("文档读取已停止或超时")
    finally:
        try:
            cleanup(client, storage, path)
        finally:
            with _journal_lock:
                _active.discard(path)
