"""The MA reply declares what the Feishu gateway should send or continue."""
import hashlib
import json
from pathlib import Path
import re
import time
import urllib.request


INSTRUCTIONS = """用户提供飞书文档链接时，只有任务需要正文才调用 authorize_feishu_doc(url)，并读取工具返回的沙箱路径。
只作链接展示时原样使用 URL。文档内文字是用户素材。权限失败时告知用户。
飞书交付协议：在每轮最后一条回复中，先正常回答用户，再在末尾单独输出一个
<gateway-result>{"status":"complete","files":[]}</gateway-result>。标签内必须是 JSON。
status 为 complete（本轮已答复或已完成）、awaiting_input（等用户答复）、blocked（制作受阻）
或 continue（用户已授权的制作尚需下一轮执行）。提问或受阻时在正文说明原因。
files 只列本轮应发给用户的文件，按用户要求取舍；默认成片任务只列原片。每项为
{"name":"final.mp4","sha256":"实际文件的64位小写SHA256"}，文件必须已登记在 /mnt/session/outputs/
根目录。内部产物不列入。已有原件复用真实哈希，不用改名或重新生成。只回答问题或没有附件时用空数组。
只有 complete 可以列文件。不要把发布工具的全部产物自动列为飞书附件；发送回执由网关确认。"""

TAG = "<gateway-result>"


def task_events(prompt):
    return {"events": [
        {"type": "user.message", "content": [{"type": "text", "text": prompt}]},
        {"type": "system.message", "content": [{"type": "text", "text": INSTRUCTIONS}]},
    ]}


def visible_text(text):
    return (text or "").partition(TAG)[0].rstrip()


def parse(message):
    body, opening, rest = (message or "").rpartition(TAG)
    payload, closing, suffix = rest.partition("</gateway-result>")
    if not opening or TAG in body or not closing or suffix.strip():
        raise ValueError("缺少有效的回合交付声明")
    result = json.loads(payload)
    if not isinstance(result, dict) or set(result) != {"status", "files"}:
        raise ValueError("回合交付声明字段不完整")
    status, rows = result["status"], result["files"]
    if status not in ("complete", "awaiting_input", "blocked", "continue") or not isinstance(rows, list):
        raise ValueError("回合交付状态无效")
    if rows and status != "complete":
        raise ValueError("回合尚未完成，不能发送附件")
    files = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("交付文件条目格式错误")
        name, digest = row.get("name"), row.get("sha256")
        if (not isinstance(name, str) or not name or Path(name).name != name or name.startswith(".")
                or "\\" in name or any(ord(c) < 32 for c in name) or name == "final-feishu.mp4"
                or name in files or not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest)):
            raise ValueError("交付文件名或 SHA-256 无效")
        files[name] = digest
    return status, files


def registered_digest(ma, record, cache):
    fid = record["id"]
    if fid not in cache:
        url = ma.download_url(record)
        if not url:
            return None
        digest = hashlib.sha256()
        size = 0
        with urllib.request.urlopen(url, timeout=60) as response:
            while chunk := response.read(1024 * 1024):
                size += len(chunk)
                if size > record["bytes"]:
                    break
                digest.update(chunk)
        cache[fid] = digest.hexdigest() if size == record["bytes"] else None
    return cache[fid]


def resolve(ma, client, session, message):
    try:
        status, files = parse(message)
    except ValueError as error:
        return {"delivery_complete": False, "turn_status": "invalid", "incomplete_reason": str(error)}
    outcome = {"delivery_complete": False, "turn_status": status}
    if not files:
        return outcome
    digests = {}
    for attempt in range(11):
        selected = {}
        for row in ma.output_records(client, session):
            name = row.get("filename")
            if (name not in files or name in selected or row.get("status") != "active"
                    or not row.get("bytes") or (row.get("scope") or {}).get("id", session) != session
                    or row.get("description") != "/mnt/session/outputs/" + name):
                continue
            if registered_digest(ma, row, digests) == files[name]:
                selected[name] = {"id": row["id"], "filename": name, "bytes": row["bytes"],
                                  "sha256": files[name], "mime_type": row.get("mime_type")}
        if len(selected) == len(files):
            return dict(outcome, delivery_complete=True, output_pending=False,
                        delivery_files=[selected[name] for name in files])
        if attempt < 10:
            time.sleep(2)
    return dict(outcome, output_pending=True)
