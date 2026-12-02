#!/usr/bin/env python3
"""Feishu topics ↔ anything2video MA, with durable state and streaming cards."""
from __future__ import annotations

import argparse
import asyncio
from datetime import datetime
import fcntl
import hashlib
import http.client
import json
import logging
import os
from pathlib import Path
import re
import signal
import shutil
import sqlite3
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

import gateway_profile as profile
from gateway_profile import ma
from .ma_events import send_replies
from .feishu_docs import SenderAuthorization, requested_document
from .video_request import is_video_file
from . import document_reader, turn_result

ROOT = profile.ROOT
RUNTIME = ROOT / ".gateway"
UPLOAD_LIMIT = 30 * 1024 * 1024
LOG = logging.getLogger(ROOT.name + ".gateway")
NETWORK_ERRORS = (TimeoutError, urllib.error.URLError, ConnectionError,
                  http.client.IncompleteRead)
STATUS_TYPES = {"session.status_running", "session.status_idle",
                "session.status_rescheduled", "session.status_terminated",
                "session.deleted", "user.interrupt"}
RECOVERABLE_STOPS = {"retries_exhausted", "max_tokens", "error", "model_request_failed_error"}
ACTIVE_PHASES = {"queued", "creating", "ready", "submitting", "running",
                 "turn_ended", "checking", "delivering"}
RESUME_PROMPT = ("从当前会话的中断处继续原任务。复用已有素材、生成任务 ID、配音、"
                 "渲染帧和可用成片。先核对已完成步骤，只补齐剩余工作并交付。")
COMMANDS = {"/help", "/status", "/stop", "/resume", "/files"}
HELP = ("群聊请 @机器人 发送需求或命令，私聊可直接发送。话题内补充需求会沿用会话。\n"
        "在群话题中可先上传素材，再 @机器人 发送创作需求。\n"
        "需要文档正文时，Agent 会按需读取；首次请在私聊中授权。\n"
        "/status 查看进度 · /files 取回交付文件 · /stop 停止当前任务 · "
        "/resume 继续当前任务 · /help 查看帮助")


def transfer_directory():
    root = RUNTIME / "transfers"
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    return tempfile.TemporaryDirectory(dir=root)


def turn_outputs(job):
    return turn_result.resolve(ma, ma.Client(), job["session"], (job.get("result") or {}).get("last_message"))


def redact_secrets(value):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    for key in ("ARK_API_KEY", "ARK_API_KEY_INTERNAL", "TOKENLINKS_API_KEY", "OPENROUTER_API_KEY",
                "FEISHU_APP_SECRET", "DOUBAO_TTS_API_KEY", "DOUBAO_VOICE_API_KEY"):
        secret = os.environ.get(key)
        if secret:
            text = text.replace(secret, "[REDACTED]")
    return re.sub(r'https://[^\s"<>\\)]*[?][^\s"<>\\)]*', "[SIGNED_URL]", text)


def clean(value):
    text = redact_secrets(value)
    text = re.sub(r"<display>\s*((?:sandbox:)?/mnt/session/outputs/[^<]+)\s*</display>",
                  lambda m: Path(m[1].strip()).name + "（见本话题交付消息）", text)
    text = re.sub(r"!?\[([^\]]*)\]\((?:sandbox:)?/mnt/session/[^)]+\)", r"\1", text)
    return re.sub(r"(?:sandbox:)?/mnt/session/outputs/[^\s<>\"')]+",
                  lambda m: Path(m[0]).name + "（见本话题交付消息）", text)


def card_message(text):
    """Keep production updates readable; file receipts stay in the MA transcript."""
    # Drop artifact listings, including partial tags while a reply is streaming.
    lines = []
    evidence_level = 0
    for line in turn_result.visible_text(text).splitlines():
        title = line.strip().lstrip("#").strip().strip("*").strip()
        if re.match(r"^核验依据(?:$|[：:\s])", title):
            evidence_level = len(line.strip()) - len(line.strip().lstrip("#")) or 6
            continue
        if evidence_level:
            heading = re.match(r"^\s*(#{1,6})\s+", line)
            next_section = ((heading and len(heading[1]) <= evidence_level)
                            or re.fullmatch(r"\s*\*\*[^*]+\*\*\s*[：:]?\s*", line)
                            or re.match(r"^(?:已知限制|仍未满足|待确认|保留项|下一步|注意事项)[：:]|^\*\*(?:已知限制|待确认|保留项|下一步)\*\*[：:]", line.strip()))
            if not next_section:
                continue
            evidence_level = 0
        if re.search(r"<display\b|/mnt/session/outputs/|(?:script|director-breakdown)\.md\b"
                     r"|见本话题交付消息|(?:^|\s)(?:源包|制作源包).*(?:内部|\.zip)", line, re.I):
            if re.search(r"缺少可校验的交付文件|文件校验失败|哈希不匹配|哈希不一致|文件下载失败", line):
                lines.append("部分交付文件未通过取件校验。")
            continue
        line = re.sub(r"(?:视频|文件|成片)?\s*(?:SHA[-‐‑]?256|哈希值?)\s*[:：=]?\s*"
                      r"(?=<sha256|[`*]*[a-f0-9]{6,}|$)", "", line, flags=re.I)
        line = re.sub(r"<sha256\b[^>]*>.*?(?:</sha256>|$)|</?sha256>?|\b[a-f0-9]{64}\b",
                      "", line, flags=re.I)
        line = re.sub(r"(?:文件大小|大小)?\s*[:：]?\s*[\d,]+\s*(?:字节|bytes\b)", "", line, flags=re.I)
        if re.fullmatch(r"[\s#*\-]*(?:交付文件|交付产物|产物清单|交付|文件大小)[\s*：:]*", line):
            continue
        if line.strip() and not re.search(r"\w", line):
            continue
        lines.append(line.rstrip())
    return clean(re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip())


def text_of(event):
    return "\n".join(block.get("text", "") for block in event.get("content") or []
                     if isinstance(block, dict) and block.get("type") == "text")


def turn_history(history, job):
    # Server history is chronological. Use the original submission boundary even
    # when a turn includes internal retries or follow-up production instructions.
    if "history_after" in job:
        boundary = job["history_after"]
        if boundary is None:
            return history
        return history[next((i + 1 for i, e in enumerate(history) if e.get("id") == boundary), len(history)):]
    prompt = job.get("submitted_prompt") or job.get("prompt") or job.get("text")
    for index in range(len(history) - 1, -1, -1):
        if history[index].get("type") == "user.message" and text_of(history[index]) == prompt:
            return history[index:]
    return history if not any(e.get("type") == "user.message" for e in history) else []


def card_actions(job):
    if not job or job.get("stop_requested") or job.get("superseded"):
        return ()
    phase = job.get("phase")
    outcome = job.get("result") or {}
    if phase == "paused" or (phase == "complete" and
                            (outcome.get("stop_reason") in RECOVERABLE_STOPS or outcome.get("gaps") or outcome.get("incomplete_reason"))):
        return ("resume", "stop")
    return ("stop",) if phase in ACTIVE_PHASES else ()


def registered_file(session, item):
    record = ma.Client().request("GET", "/files/" + urllib.parse.quote(item["id"], safe=""), timeout=30)
    name = record.get("filename") or ""
    expected_name = item.get("original_filename") or item.get("filename")
    if (record.get("id") != item["id"] or record.get("status") != "active"
            or (record.get("scope") or {}).get("id") != session or not name or Path(name).name != name
            or (expected_name and name != expected_name)
            or not isinstance(record.get("bytes"), int) or record["bytes"] <= 0
            or (item.get("bytes") and record["bytes"] != item["bytes"])):
        raise RuntimeError("原文件归属、大小或状态校验失败")
    return record


def original_download_message(record, url):
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise RuntimeError("原文件没有可用的 HTTPS 下载链接")
    label = "下载原片" if is_video_file(record["filename"], record.get("mime_type")) else "下载原文件"
    rows = [
        [{"tag": "text", "text": f"{record['filename']}（{record['bytes'] / 1024 / 1024:.1f} MiB）"},
         {"tag": "a", "text": label, "href": url}],
        [{"tag": "text", "text": "链接过期后，请在本话题发送 /files 重新获取。"}],
    ]
    return {"post": {"zh_cn": {"title": "", "content": rows}}}


def video_cover(source):
    for name in ("storyboard.png", "contact-sheet.jpg"):
        cover = source.parent / name
        if cover.is_file():
            return cover
    executable = os.environ.get("FFMPEG_BINARY") or shutil.which("ffmpeg")
    if not executable:
        try:
            import imageio_ffmpeg
        except ImportError:
            raise RuntimeError("生成飞书视频封面需要 ffmpeg") from None
        executable = imageio_ffmpeg.get_ffmpeg_exe()
    directory = source.parent / ".feishu-preview"
    directory.mkdir(exist_ok=True)
    cover = directory / (source.stem + "-cover.jpg")
    if not cover.is_file():
        with tempfile.TemporaryDirectory(prefix="cover-", dir=directory) as temporary:
            frame = Path(temporary) / "cover.jpg"
            result = subprocess.run(
                [executable, "-v", "error", "-i", str(source), "-frames:v", "1",
                 "-vf", "scale='min(720,iw)':-2", "-threads", "1", str(frame)],
                capture_output=True, timeout=30)
            if result.returncode or not frame.is_file() or not frame.stat().st_size:
                raise RuntimeError("无法从已下载的视频生成飞书封面")
            frame.replace(cover)
    return cover


def file_sha256(path):
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


def fetch_video(url, path, size, expected_hash):
    with urllib.request.urlopen(url, timeout=120) as response, path.open("wb") as target:
        while block := response.read(1024 * 1024):
            if target.tell() + len(block) > size:
                raise ValueError("原片下载超过登记大小")
            target.write(block)
    if path.stat().st_size != size or (expected_hash and file_sha256(path) != expected_hash):
        raise ValueError("原片与发布记录不一致")


class Store:
    """One writer lock protects callback threads and the asyncio loop."""
    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.lock = threading.RLock()
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY, data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS aliases (
                chat TEXT, alias TEXT, root TEXT, PRIMARY KEY(chat, alias));
            CREATE TABLE IF NOT EXISTS topic_files (
                message_id TEXT PRIMARY KEY, chat TEXT, root TEXT, resources TEXT, claimed_by TEXT);
            CREATE INDEX IF NOT EXISTS pending_topic_files ON topic_files(chat, root)
                WHERE claimed_by IS NULL;
        """)
        self.db.commit()
        os.chmod(path, 0o600)

    def remember_topic_files(self, chat, root, mid, resources):
        with self.lock, self.db:
            self.db.execute("INSERT OR IGNORE INTO topic_files VALUES (?,?,?,?,NULL)",
                            (mid, chat, root, json.dumps(resources)))

    def claim(self, job, *, include_topic_files=False):
        with self.lock, self.db:
            result = self.db.execute("INSERT OR IGNORE INTO jobs VALUES (?,?)",
                                     (job["id"], json.dumps(job, ensure_ascii=False)))
            if not result.rowcount:
                return False
            if include_topic_files:
                topic = (job["chat"], job["root"])
                rows = self.db.execute("SELECT resources FROM topic_files WHERE chat=? AND root=? "
                                       "AND claimed_by IS NULL ORDER BY rowid", topic).fetchall()
                if rows:
                    resources = [r for (raw,) in rows for r in json.loads(raw)] + job["resources"]
                    self.db.execute("UPDATE jobs SET data=? WHERE id=?",
                                    (json.dumps(dict(job, resources=resources), ensure_ascii=False), job["id"]))
                    self.db.execute("UPDATE topic_files SET claimed_by=?, resources='[]' "
                                    "WHERE chat=? AND root=? AND claimed_by IS NULL", (job["id"], *topic))
            return True

    def get(self, jid):
        with self.lock:
            row = self.db.execute("SELECT data FROM jobs WHERE id=?", (jid,)).fetchone()
            return json.loads(row[0]) if row else None

    def update(self, jid, **changes):
        with self.lock, self.db:
            job = self.get(jid)
            job.update(changes)
            self.db.execute("UPDATE jobs SET data=? WHERE id=?",
                            (json.dumps(job, ensure_ascii=False), jid))
            return job

    def jobs(self):
        with self.lock:
            return [json.loads(row[0]) for row in
                    self.db.execute("SELECT data FROM jobs ORDER BY rowid")]

    def alias(self, chat, root, *aliases):
        with self.lock, self.db:
            for alias in (root, *aliases):
                if alias:
                    self.db.execute("INSERT OR REPLACE INTO aliases VALUES (?,?,?)",
                                    (chat, alias, root))

    def resolve(self, chat, *aliases):
        with self.lock:
            for alias in aliases:
                row = self.db.execute("SELECT root FROM aliases WHERE chat=? AND alias=?",
                                      (chat, alias)).fetchone() if alias else None
                if row:
                    return row[0]
        return None

    def latest(self, chat, root, *, require_session=True, before=None):
        with self.lock:
            rows = self.db.execute("""
                SELECT data FROM jobs
                WHERE json_extract(data, '$.chat') = ? AND json_extract(data, '$.root') = ?
                  AND (? IS NULL OR rowid < (SELECT rowid FROM jobs WHERE id = ?))
                ORDER BY rowid DESC
            """, (chat, root, before, before))
            for (raw,) in rows:
                job = json.loads(raw)
                if ((not require_session or job.get("session"))
                        and job.get("text", "").strip().lower() not in COMMANDS):
                    return job
        return None


class Progress:
    TOOL_LABELS = {
        "Read": "阅读制作资料", "Write": "编写工程文件", "Edit": "修改工程文件",
        "Bash": "执行制作步骤", "Skill": "加载制作规范", "TodoWrite": "更新制作计划",
        "GeneralSearch": "搜索参考资料", "WebFetch": "查阅参考资料",
        "record_search_quality": "记录参考核验",
        "synthesize_speech": "生成旁白与字幕", "generate_audio": "生成音频",
        "GenImage": "生成图片", "GenVideo": "生成视频",
        "image_generate": "生成图片", "video_generate": "生成视频",
        "compose_video": "合成视频", "todo_write": "更新制作计划",
        "general_search": "搜索参考资料", "visual_search": "搜索视觉参考",
        "submit_seed_media": "提交素材生成", "seed_media_status": "查询素材生成状态",
        "submit_production_plan": "提交制作方案", "commit_edit": "提交剪辑结果",
        "review_media": "检查音画效果", "review_reference": "核对参考一致性",
    }
    ACTIVE = {"执行中", "已批准，执行中"}

    def __init__(self, brief=""):
        self.brief = clean(brief)[:300]
        self.status = "已收到，准备启动"
        self.text = ""
        self.tools = {}
        self.messages = {}
        self.message_id = None
        self.thinking = set()
        self.previews = {}
        self.session = ""
        self.started = time.monotonic()

    def snapshot(self):
        return {"brief": self.brief, "messages": dict(self.messages), "tools": self.tools.copy(),
                "thinking": list(self.thinking), "message_id": self.message_id, "text": self.text,
                "elapsed": time.monotonic() - self.started}

    def restore(self, snapshot):
        self.brief = snapshot["brief"]
        self.messages = snapshot["messages"]
        self.tools = snapshot["tools"]
        self.thinking = set(snapshot["thinking"])
        self.message_id = snapshot["message_id"]
        self.text = snapshot["text"]
        self.started -= snapshot["elapsed"]

    @staticmethod
    def excerpt(text, limit):
        text = clean(text).strip()
        return text if len(text) <= limit else text[:limit].rstrip() + "…"

    @staticmethod
    def tool_arguments(inputs):
        sensitive = re.compile(r"(?:token|password|secret|authorization|cookie|api[_-]?key|private[_-]?key)$", re.I)

        def redact(value):
            if isinstance(value, dict):
                return {key: "[REDACTED]" if sensitive.search(key) else redact(item)
                        for key, item in value.items()}
            if isinstance(value, list):
                return [redact(item) for item in value]
            return redact_secrets(value) if isinstance(value, str) else value

        arguments = {}
        for key, value in redact(inputs if isinstance(inputs, dict) else {"input": inputs}).items():
            text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
            encoded = text.encode()
            if len(encoded) > 12000:
                text = encoded[:11997].decode(errors="ignore") + "…"
            arguments[key] = text if text else '""'
        return arguments

    @classmethod
    def tool_rows(cls, tools):
        count = len(tools)
        caption = f"最近 12 次 / 共 {count} 次" if count > 12 else f"共 {count} 次"
        rows = [{"tag": "markdown", "content": f"**工具详情**　{caption}\n最近发起的调用在最上面，越往下越早。"}]
        actions = {"Bash": "Bash · 执行命令", "Read": "Read · 读取文件", "Write": "Write · 写入文件"}
        recent = tools[-12:]
        # Share the argument text budget among visible calls, including multibyte text.
        call_budget = 12000 // max(1, len(recent))
        for index, tool in enumerate(reversed(recent)):
            if index:
                rows.append({"tag": "hr"})
            name, status = tool["name"], tool["status"]
            marker = "✅" if status == "完成" else "⏳" if status in cls.ACTIVE else "❌"
            action = actions.get(name) or (name if tool["label"] == "执行制作工具" else f'{tool["label"]} · {name}')
            prefix = "最新调用 · " if index == 0 else ""
            rows.append({"tag": "markdown", "content": f"**{prefix}{action}**　{marker} {status}"})
            lines = []
            arguments = tool.get("arguments", {})
            if tool["detail"] and (not isinstance(arguments, dict) or "description" not in arguments):
                lines.append(tool["detail"])
            if isinstance(arguments, str):
                lines.append(arguments)  # Previously persisted card history.
            else:
                remaining = call_budget
                # Short values leave their unused space for prompts, code and other long inputs.
                limits = {}
                for index_left, (key, value) in enumerate(sorted(arguments.items(), key=lambda item: len(item[1].encode()))):
                    limit = remaining // (len(arguments) - index_left)
                    size = len(value.encode())
                    limits[key] = limit
                    remaining -= min(limit, size)
                for key, value in arguments.items():
                    encoded = value.encode()
                    if len(encoded) > limits[key]:
                        value = encoded[:max(0, limits[key] - 3)].decode(errors="ignore") + "…"
                    prefix = "$ " if name == "Bash" and key == "command" else ""
                    lines.append(f"{key} = {prefix}{value}")
            if lines:
                rows.append({"tag": "div", "text": {"tag": "plain_text", "content": "\n".join(lines)}})
        return rows

    @staticmethod
    def panel(title, elements, element_id):
        return {
            "tag": "collapsible_panel", "element_id": element_id, "expanded": False,
            "header": {"title": {"tag": "plain_text", "content": title},
                       "icon": {"tag": "standard_icon", "token": "down-small-ccm_outlined"},
                       "icon_position": "right", "icon_expanded_angle": -180},
            "vertical_spacing": "8px", "elements": elements,
        }

    def signature(self):
        """Content signature excludes the clock, which uses a 15-second heartbeat."""
        return (self.status, self.text, self.message_id, len(self.thinking),
                json.dumps(self.messages, ensure_ascii=False),
                json.dumps(self.tools, ensure_ascii=False))

    def apply(self, event):
        kind = event.get("type", "")
        if kind == "gateway.status":
            self.status = event["text"]
        elif kind == "event_start":
            item = event.get("event") or {}
            if item.get("type") == "agent.message":
                eid = item.get("id")
                if not eid or eid in self.messages or eid in self.previews:
                    return
                blocks = {i: block.get("text", "") for i, block in
                          enumerate(item.get("content") or []) if block.get("type") == "text"}
                self.previews[eid] = blocks
                if blocks:
                    self.text = "".join(blocks[i] for i in sorted(blocks))
                    self.message_id = eid
        elif kind == "event_delta":
            eid = event.get("event_id")
            if eid in self.previews:
                delta = event.get("delta") or {}
                if delta.get("type") != "content_delta":
                    return
                content = delta.get("content") or {}
                if content.get("type") != "text":
                    return
                chunk = content.get("text", "")
                if isinstance(chunk, str):
                    blocks = self.previews[eid]
                    index = delta.get("index", 0)
                    blocks[index] = blocks.get(index, "") + chunk
                    self.text = "".join(blocks[i] for i in sorted(blocks))
                    self.message_id = eid
        elif kind == "agent.message":
            eid = event.get("id")
            self.previews.pop(eid, None)
            text = text_of(event)
            if not text.strip():
                return
            self.text = text
            self.message_id = eid
            if eid and self.text:
                self.messages[eid] = self.text
            if self.status == "正在分析与规划":
                self.status = "正在制作"
        elif kind == "agent.thinking":
            if event.get("id"):
                self.thinking.add(event["id"])
            if not any(t["status"] in self.ACTIVE for t in self.tools.values()):
                self.status = "正在分析与规划"
        elif kind in ("agent.tool_use", "agent.custom_tool_use", "agent.mcp_tool_use"):
            if event["id"] in self.tools:
                return
            name = clean(event.get("name", "工具"))[:80]
            inputs = event.get("input", event.get("arguments", {}))
            detail = inputs.get("description", "") if isinstance(inputs, dict) else ""
            self.tools[event["id"]] = {
                "name": name, "status": "执行中",
                "detail": self.excerpt(card_message(detail), 120),
                "label": self.TOOL_LABELS.get(name, "执行制作工具")}
            if profile.SHOW_TOOL_ARGUMENTS:
                arguments = self.tool_arguments(inputs)
                if arguments:
                    self.tools[event["id"]]["arguments"] = arguments
            self.status = "正在制作"
        elif kind in ("agent.tool_result", "agent.custom_tool_result", "agent.mcp_tool_result",
                       "user.custom_tool_result", "user.mcp_tool_result", "user.tool_confirmation"):
            eid = (event.get("tool_use_id") or event.get("custom_tool_use_id")
                   or event.get("mcp_tool_use_id"))
            if eid in self.tools:
                self.tools[eid]["status"] = (
                    "校验拒绝" if event.get("result") == "deny" else
                    "失败" if event.get("is_error") else
                    "已批准，执行中" if event.get("result") == "allow" else "完成")
                if not any(t["status"] in self.ACTIVE for t in self.tools.values()):
                    self.status = "正在继续制作"
        elif kind == "session.status_running":
            self.status = "正在制作"
        elif kind == "session.status_idle":
            reason = (event.get("stop_reason") or {}).get("type")
            self.status = "正在校验生产计划与工具参数" if reason == "requires_action" else "本轮结束"
        elif kind == "session.status_rescheduled":
            self.status = "方舟正在恢复任务"
        elif kind == "session.error":
            self.status = "执行遇到问题，等待 Agent 状态"
            self.text = clean((event.get("error") or {}).get("message", "执行错误"))[:1200]
        elif kind in ("session.deleted", "session.status_terminated", "user.interrupt"):
            self.status = "任务已停止"

    def card(self, job=None):
        minutes, seconds = divmod(int(time.monotonic() - self.started), 60)
        tools = list(self.tools.values())
        active = [t for t in tools if t["status"] in self.ACTIVE]
        failed = [t for t in tools if t["status"] in {"失败", "校验拒绝"}]
        stats = [f"分析 {len(self.thinking)} 次", f"工具 {len(tools)} 次"]
        if active:
            stats.append(f"进行中 {len(active)} 项")
        if failed:
            stats.append(f"失败或拒绝 {len(failed)} 项")
        job = job or {}
        phase = job.get("phase")
        outcome = job.get("result") or {}
        attention = (phase in ("paused", "failed") or outcome.get("incomplete_reason")
                     or outcome.get("gaps") or outcome.get("stop_reason") in RECOVERABLE_STOPS
                     or job.get("deferred_files") or job.get("preview_errors"))
        if phase == "failed":
            color = "red"
        elif attention:
            color = "orange"
        elif job.get("stop_requested") or outcome.get("stop_reason") == "user_interrupt":
            color = "grey"
        elif phase == "complete" and outcome.get("delivery_complete") and job.get("sent_files"):
            color = "green"
        elif phase == "delivering":
            color = "purple"
        else:
            color = "blue"
        title = self.excerpt(" ".join(self.brief.split()), 40) or "视频制作"
        header = {"title": {"tag": "plain_text", "content": title}, "template": color,
                  "subtitle": {"tag": "plain_text",
                               "content": f"{clean(self.status)}　·　已用 {minutes:02d}:{seconds:02d}"}}
        elements = []
        message = card_message(self.text)
        if message:
            label = "制作进度"
            if attention:
                label = "处理说明"
            elif phase == "complete":
                label = "本轮结果"
            elements.append({"tag": "markdown", "content": f"**{label}**\n" + self.excerpt(message, 180)})
            if len(message) > 180:
                elements.append(self.panel("完整回复", [
                    {"tag": "markdown", "content": self.excerpt(message, 6500)}],
                    "progress-full-message"))
        if active and not attention and phase not in ("complete", "delivering"):
            current = [t["detail"] or t["label"] for t in reversed(active[-2:])]
            if len(active) > 2:
                current.append(f"另有 {len(active) - 2} 项进行中")
            elements.append({
                "tag": "column_set", "columns": [{
                    "tag": "column", "width": "weighted", "weight": 1,
                    "background_style": "blue-50", "padding": "12px", "vertical_spacing": "4px",
                    "elements": [
                        {"tag": "markdown", "text_size": "notation", "content": "正在进行"},
                        {"tag": "div", "text": {"tag": "plain_text", "content": "\n".join(current)}},
                    ],
                }],
            })
        previous = [summary for eid, text in self.messages.items()
                    if eid != self.message_id and (summary := card_message(text))]
        if previous:
            history = "\n".join("• " + self.excerpt(text, 85) for text in previous[-2:])
            elements.append(self.panel("查看此前进度", [{"tag": "markdown", "content": history}],
                                       "progress-history"))
        if job.get("control_feedback"):
            elements.append({"tag": "markdown", "content": clean(job["control_feedback"])})
        if elements:
            elements.append({"tag": "hr"})
        elements.append({"tag": "markdown", "text_size": "notation", "content": " · ".join(stats)})
        details = self.tool_rows(tools) if tools else []
        if self.brief:
            details.append({"tag": "markdown", "content": "**任务需求**\n" + self.brief})
        session = job.get("session") or self.session
        if session:
            console_url = ("https://console.volcengine.com/ark/region:cn-beijing/managed-agents/sessions/"
                           + urllib.parse.quote(session, safe="") + "/view")
            elements.append({"tag": "markdown", "text_size": "notation",
                             "content": f"Session ID：[{session}]({console_url})"})
        if details:
            elements.append(self.panel("任务记录", details, "progress-details"))
        actions = card_actions(job) if job.get("owner") else ()
        for action in actions:
            resume = action == "resume"
            button = {
                "tag": "button", "type": "primary" if resume else "default",
                "text": {"tag": "plain_text", "content": "继续任务" if resume else "终止任务"},
                "behaviors": [{"type": "callback", "value": {
                    "a2v_action": action if resume else "confirm_stop",
                    "job_id": job["id"], "epoch": job.get("control_epoch", 0)}}],
            }
            if not resume:
                button["confirm"] = {
                    "title": {"tag": "plain_text", "content": "确定终止任务？"},
                    "text": {"tag": "plain_text", "content": "确认后将终止当前任务。"},
                }
            elements.append(button)
        if actions:
            elements.append({"tag": "markdown", "text_size": "notation", "content": "仅任务发起人可操作。"})
        return {
            "schema": "2.0", "config": {"wide_screen_mode": True},
            "header": header, "body": {"padding": "16px", "vertical_spacing": "12px", "elements": elements}}



class Runner:
    """SSE carries previews; durable events drive confirmations and completion."""
    def __init__(self, store, timeout=7200, read_document=None):
        self.read_document = read_document
        self.store, self.timeout = store, timeout
        self.halt = threading.Event()
        self.submissions = {}

    def interrupt(self, jid):
        # Wait for any in-flight user.message so the interrupt lands after it.
        with self.submissions.setdefault(jid, threading.Lock()):
            job = self.store.get(jid)
            phase = job.get("resume_phase") if job["phase"] == "paused" else job["phase"]
            if job.get("session") and phase in ("running", "submitting"):
                ma.Client().request("POST", f"/sessions/{job['session']}/events",
                                    {"events": [{"type": "user.interrupt"}]}, timeout=30)
            self.store.update(jid, stop_requested=True)

    def history(self, client, sid):
        params = {"limit": 100, "order": "desc"}
        events = []
        while True:
            page = client.request("GET", f"/sessions/{sid}/events?" +
                                  urllib.parse.urlencode(params), timeout=30)
            events.extend(page.get("data") or [])
            if not page.get("next_page"):
                return list(reversed(events))
            params["page"] = page["next_page"]

    def turn(self, jid, prompt, emit):
        client = ma.Client()
        job = self.store.get(jid)
        sid = job["session"]
        stopped = {"end_turn": False, "stop_reason": "user_interrupt", "session_id": sid}
        if job.get("stop_requested"):
            return stopped
        plan_path = ma.PRIVATE / "logs" / f"{sid}.plan.json"
        plan = ma.load(plan_path)
        pending, seen = {}, set(job.get("seen", []))
        deadline = time.monotonic() + self.timeout
        submitted = job["phase"] in ("submitting", "running", "checking", "delivering")
        interrupted = job.get("interrupted", False)

        last_message = ""

        def consume(event, latest=True):
            nonlocal plan, interrupted, last_message
            eid, kind = event.get("id"), event.get("type")
            if kind == "user.message":
                last_message = ""
            elif kind == "agent.message":
                last_message = text_of(event)
            if kind in ("event_start", "event_delta"):
                emit(event)
                return
            if not eid or eid in seen:
                return
            actionable = kind == "session.status_idle" and latest and submitted
            if not actionable:
                seen.add(eid)
                changes = {}
                if kind == "session.error":
                    changes["turn_error"] = (event.get("error") or {}).get("type")
                self.store.update(jid, seen=list(seen), **changes)
            emit(event)
            if kind in ("agent.tool_use", "agent.custom_tool_use", "agent.mcp_tool_use"):
                pending[eid] = event
            if kind == "user.interrupt":
                interrupted = True
                self.store.update(jid, interrupted=True)
            if kind == "session.deleted":
                raise RuntimeError("Session 已删除")
            if kind == "session.status_terminated":
                raise RuntimeError("Session 已终止")
            if not actionable:
                return
            reason = event.get("stop_reason") or {}
            if interrupted or self.store.get(jid).get("stop_requested"):
                return {"end_turn": False, "stop_reason": "user_interrupt"}
            if reason.get("type") == "requires_action":
                action = self.store.get(jid).get("pending_action") or {}
                if action.get("idle_id") == eid:
                    replies, plan = action["replies"], action["plan"]
                else:
                    replies = []
                    for use_id in reason.get("event_ids", []):
                        use = pending.get(use_id) or ma.find_session_event(client, sid, use_id)
                        if not use:
                            raise RuntimeError("无法定位待确认工具")
                        if use.get("type") == "agent.custom_tool_use" and use.get("name") == document_reader.TOOL["name"]:
                            if not self.read_document:
                                raise RuntimeError("文档授权需要飞书网关身份")
                            reply = self.read_document(jid, use)
                        else:
                            reply, plan = profile.confirm_action(use, plan, client, sid)
                        if not reply:
                            raise RuntimeError("当前生产校验器不支持此工具确认：" + use.get("name", ""))
                        replies.append(reply)
                    if not replies:
                        raise RuntimeError("方舟要求确认工具，但未返回调用 ID")
                    self.store.update(jid, pending_action={"idle_id": eid, "replies": replies, "plan": plan})
                ma.save(plan_path, plan)
                send_replies(client, sid, replies)
                for reply in replies:
                    emit(reply)
                seen.add(eid)
                self.store.update(jid, seen=list(seen), pending_action=None)
                return
            if reason.get("type"):
                return {"end_turn": reason["type"] == "end_turn",
                        "stop_reason": reason["type"], "last_message": last_message}

        reconnects, restored = 0, False
        while time.monotonic() < deadline and not self.halt.is_set():
            if self.store.get(jid).get("stop_requested"):
                return stopped
            try:
                with client.request("GET", f"/sessions/{sid}/events/stream?"
                                    "event_deltas=agent.message", stream=True) as response:
                    payload = []
                    for raw in response:
                        if self.halt.is_set():
                            raise TimeoutError("网关已关闭，云端会话保留")
                        if self.store.get(jid).get("stop_requested"):
                            return stopped
                        if time.monotonic() >= deadline:
                            raise TimeoutError("观察时间已到，会话保留；可用 /resume 继续")
                        line = raw.decode().rstrip("\r\n")
                        if line == ": ready":
                            # Subscribe first, then replay, so no reconnect gap remains.
                            history = self.history(client, sid)
                            restore_seen = not restored
                            restored = True
                            if not submitted:
                                seen.update(e["id"] for e in history if e.get("id"))
                                body = turn_result.task_events(prompt)
                                with self.submissions.setdefault(jid, threading.Lock()):
                                    if self.store.get(jid).get("stop_requested"):
                                        return stopped
                                    if "history_after" not in job:
                                        boundary = next((e["id"] for e in reversed(history) if e.get("id")), None)
                                        self.store.update(jid, history_after=boundary)
                                        job["history_after"] = boundary
                                    self.store.update(jid, phase="submitting", seen=list(seen),
                                                      submitted_prompt=prompt, turn_error=None)
                                    submitted = True
                                    client.request("POST", f"/sessions/{sid}/events", body, timeout=30)
                                    self.store.update(jid, phase="running")
                            else:
                                if self.store.get(jid)["phase"] == "submitting":
                                    accepted = any(e.get("type") == "user.message"
                                                   and text_of(e) == job.get("submitted_prompt", prompt)
                                                   and e.get("id") not in seen for e in history)
                                    if not accepted:
                                        raise RuntimeError("提交结果未确认，已保留会话，未重复提交")
                                    self.store.update(jid, phase="running")
                                last_status = next((e.get("id") for e in reversed(history)
                                                    if e.get("type") in STATUS_TYPES), None)
                                for event in turn_history(history, job):
                                    if restore_seen and event.get("id") in seen:
                                        if event.get("type") == "user.message":
                                            last_message = ""
                                        elif event.get("type") == "agent.message":
                                            last_message = text_of(event)
                                        emit(event)
                                        continue
                                    result = consume(event, event.get("id") == last_status)
                                    if result:
                                        self.store.update(jid, phase="turn_ended",
                                                          result=dict(result, session_id=sid))
                                        return dict(result, session_id=sid)
                            continue
                        if line.startswith("data:"):
                            payload.append(line[5:].lstrip())
                        elif not line and payload:
                            event = json.loads("\n".join(payload))
                            payload = []
                            result = consume(event)
                            if result:
                                self.store.update(jid, phase="turn_ended",
                                                  result=dict(result, session_id=sid))
                                return dict(result, session_id=sid)
                reconnects += 1
            except NETWORK_ERRORS:
                reconnects += 1
                if time.monotonic() >= deadline or self.halt.is_set():
                    break
            emit({"type": "gateway.status", "text": f"连接恢复中，补齐历史事件（{reconnects}）"})
            time.sleep(min(3, max(0, deadline - time.monotonic())))
        raise TimeoutError("观察时间已到，会话保留；可用 /resume 继续")

    def run(self, jid, emit):
        job = self.store.get(jid)
        while True:
            result = (job["result"] if job["phase"] in ("checking", "turn_ended")
                      and job.get("result") else self.turn(jid, job.get("provider_resume_prompt") or job.get("continuation_prompt") or job["prompt"], emit))
            current = self.store.get(jid)
            if current.get("stop_requested"):
                return dict(result, end_turn=False, stop_reason="user_interrupt")
            if not result["end_turn"]:
                reason = result.get("stop_reason")
                provider_failure = reason == "model_request_failed_error" or (
                    reason == "retries_exhausted" and current.get("turn_error") == "model_request_failed_error")
                if not provider_failure or current.get("provider_recoveries", 0) >= 1:
                    return result
                emit({"type": "gateway.status", "text": "模型服务暂时失败，正在原会话恢复"})
                job = self.store.update(jid, phase="ready", result=None, provider_recoveries=1,
                                        provider_resume_prompt=(
                    "继续当前用户原先授权的任务。先核对已提交任务和已完成的产物，复用结果，"
                    "不要重复提交。在原定范围内完成交付；需要用户决定时提出具体问题。"))
                continue
            job = self.store.update(jid, phase="checking", result=result)
            emit({"type": "gateway.status", "text": "正在读取 MA 发布的文件"})
            files = turn_outputs(job)
            if self.store.get(jid).get("stop_requested"):
                return dict(result, end_turn=False, delivery_complete=False, stop_reason="user_interrupt")
            outcome = dict(result, **files)
            status = files["turn_status"]
            if status in ("awaiting_input", "blocked"):
                return dict(outcome, incomplete_reason=turn_result.visible_text(result.get("last_message")) or
                            ("等待用户答复" if status == "awaiting_input" else "MA 报告任务受阻"))
            if status == "invalid" and not job.get("result_repair"):
                # Repair metadata only; do not implicitly authorize production.
                job = self.store.update(jid, phase="ready", result=None, result_repair=True,
                                        provider_resume_prompt="仅补齐上轮飞书交付声明并保留给用户的答复。"
                                        "复用现有产物与证据，不启动新制作。")
                continue
            if status != "continue":
                return outcome
            if job.get("continuation_prompt"):
                return dict(outcome, incomplete_reason="MA 续作后仍有未完成事项，请查看本轮回复。")
            emit({"type": "gateway.status", "text": "MA 请求继续执行本轮任务"})
            job = self.store.update(jid, phase="ready", result=None, provider_resume_prompt=None,
                                    continuation_prompt="继续完成当前用户已授权的任务，复用已有产物。")


class Gateway:
    def __init__(self, channel, store, timeout=7200, interval=1.5):
        self.channel, self.store = channel, store
        self.runner = Runner(store, timeout, self.read_document_from_worker)
        self.doc_auth = SenderAuthorization()
        self.interval = interval
        self.locks, self.controls, self.tasks, self.progress = {}, {}, set(), {}
        self.card_locks = {}
        self.scheduled = set()
        self.loop = asyncio.get_running_loop()
        self.allowed = set(filter(None, os.environ.get("A2V_ALLOWED_OPEN_IDS", "").split(",")))

    @staticmethod
    def message_resources(msg):
        return [{"type": r.type, "key": r.file_key, "name": r.file_name,
                 "message_id": msg.message_id}
                for r in msg.resources if r.type != "sticker"]

    def accept(self, msg):
        if msg.sender_is_bot or not msg.message_id or (self.allowed and msg.sender_id not in self.allowed):
            return
        raw = msg.raw or {}
        # Channel SDK exposes a flattened message in raw; raw event envelopes
        # remain supported for older callers.
        message = (raw.get("event") or {}).get("message") or raw.get("message") or raw
        root = self.store.resolve(msg.chat_id, message.get("root_id"),
                                  msg.conversation.thread_id, msg.reply_to_message_id)
        root = root or message.get("root_id")
        if not root or root.startswith("omt_"):
            root = msg.message_id
        resources = self.message_resources(msg)
        group = msg.chat_type != "p2p"
        if group and not msg.mentioned_bot:
            if resources and (message.get("root_id") or msg.conversation.thread_id or msg.chat_type == "topic"):
                self.store.remember_topic_files(msg.chat_id, root, msg.message_id, resources)
                self.store.alias(msg.chat_id, root, msg.message_id, msg.conversation.thread_id)
            return
        job = {"id": msg.message_id, "chat": msg.chat_id, "root": root,
               "text": msg.body_text or "", "phase": "queued", "owner": msg.sender_id,
               "parent": msg.reply_to_message_id, "resources": resources}
        if self.store.claim(job, include_topic_files=group and job["text"].strip().lower() not in COMMANDS):
            self.store.alias(job["chat"], root, msg.message_id, msg.conversation.thread_id)
            self.loop.call_soon_threadsafe(self.schedule, job["id"])

    def schedule(self, jid):
        if jid in self.scheduled:
            return
        self.scheduled.add(jid)
        task = self.loop.create_task(self.handle(jid))
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)
        task.add_done_callback(lambda _: self.scheduled.discard(jid))

    def accept_action(self, event):
        value = event.action.value
        if not isinstance(value, dict) or value.get("a2v_action") not in ("resume", "stop", "confirm_stop"):
            return
        jid, operator = value.get("job_id"), event.operator.open_id
        if not isinstance(jid, str) or not operator or type(value.get("epoch")) is not int:
            return
        LOG.info("收到卡片操作 %s job=%s epoch=%s", value["a2v_action"], jid, value["epoch"])
        self.loop.call_soon_threadsafe(self.schedule_action, jid, operator, event.chat_id,
                                       event.message_id, value["a2v_action"], value.get("epoch"))

    def schedule_action(self, jid, operator, chat, message, action, epoch):
        task = self.loop.create_task(self.action(jid, operator, chat, message, action, epoch))
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)

    async def action(self, jid, operator, chat, message, action, epoch):
        job = self.store.get(jid)
        if (not job or not message or job.get("card") != message or job["chat"] != chat
                or job.get("owner") != operator
                or (self.allowed and operator not in self.allowed)):
            LOG.info("忽略卡片操作 %s job=%s：任务、来源卡片或操作者校验未通过", action, jid)
            return
        if action == "stop":
            # Previously issued cards sent this value without displaying a dialog.
            await self.refresh_card(jid)
            return
        if action == "confirm_stop":
            action = "stop"
        try:
            feedback = await self.control(jid, action, epoch=epoch)
            LOG.info("卡片操作 %s job=%s：%s", action, jid, feedback or "卡片版本已过期")
            if feedback and self.store.get(jid).get("control_epoch", 0) == epoch:
                self.store.update(jid, control_feedback=feedback)
        except Exception as error:
            LOG.warning("卡片操作失败 %s: %s", jid, clean(str(error)))
            feedback = "操作结果未确认，请稍后重试。"
            self.store.update(jid, control_feedback=feedback)
        if jid not in self.progress and jid not in self.scheduled:
            await self.refresh_card(jid)

    async def card_progress(self, job):
        progress = Progress(job["text"])
        progress.session = job.get("session") or ""
        if job.get("card_history"):
            progress.restore(job["card_history"])
            progress.brief = clean(job["text"])[:300]
        elif progress.session and job.get("card"):
            # Cards created by older gateways have no local snapshot.
            history = await asyncio.to_thread(self.runner.history, ma.Client(), progress.session)
            history = turn_history(history, job)
            for event in history:
                progress.apply(event)
            if history and history[0].get("created_at") and history[-1].get("created_at"):
                start, end = (datetime.fromisoformat(e["created_at"].replace("Z", "+00:00"))
                              for e in (history[0], history[-1]))
                progress.started -= max(0, (end - start).total_seconds())
        return progress

    async def refresh_card(self, jid):
        job = self.store.get(jid)
        if not job.get("card"):
            return
        try:
            progress = self.progress.get(jid) or await self.card_progress(job)
        except Exception as error:
            LOG.warning("读取卡片历史失败 %s: %s", jid, clean(str(error)))
            progress = Progress(job.get("text", ""))
        job = self.store.get(jid)
        if (job.get("phase") == "complete" and not (job.get("result") or {}).get("incomplete_reason")
                and "resume" in card_actions(job)
                and not job.get("control_feedback")):
            progress.status = "任务意外停止，可继续原会话"
        else:
            progress.status = job.get("summary") or progress.status
        try:
            if job.get("card"):
                await self.patch_progress_card(jid, job["card"], progress)
        except Exception as error:
            LOG.warning("刷新任务卡片失败 %s: %s", jid, clean(str(error)))

    async def send_progress_card(self, job, progress):
        latest = self.store.latest(job["chat"], job["root"], require_session=False)
        card = progress.card(dict(job, superseded=bool(latest and latest["id"] != job["id"])))
        mid = await self.send(job, {"card": card}, "progress")
        self.store.update(job["id"], card=mid, card_history=progress.snapshot())
        current = self.store.latest(job["chat"], job["root"], require_session=False)
        if latest and latest["id"] == job["id"] and current and current["id"] != job["id"]:
            await self.patch_progress_card(job["id"], mid, progress)

    async def patch_progress_card(self, jid, card_id, progress):
        async with self.card_locks.setdefault(card_id, asyncio.Lock()):
            job = self.store.get(jid)
            if job.get("card") == card_id:
                latest = self.store.latest(job["chat"], job["root"], require_session=False)
                card = progress.card(dict(job, superseded=bool(latest and latest["id"] != jid)))
                result = await self.channel.update_card(card_id, card)
                if not result.success:
                    raise RuntimeError(clean(str(result.error)))

    async def control(self, jid, action, *, epoch=None):
        job = self.store.get(jid)
        async with self.controls.setdefault((job["chat"], job["root"]), asyncio.Lock()):
            job = self.store.get(jid)
            if epoch is not None and epoch != job.get("control_epoch", 0):
                return ""
            latest = self.store.latest(job["chat"], job["root"], require_session=False)
            if latest and latest["id"] != jid:
                return "这个话题已有更新的任务。"
            phase = job["phase"]
            if action not in card_actions(job) and not (action == "resume" and phase == "submitting"):
                return "当前任务仍在运行。" if phase in ACTIVE_PHASES else "本轮已结束。"
            next_epoch = job.get("control_epoch", 0) + 1
            if action == "stop":
                self.store.update(jid, control_epoch=next_epoch, control_feedback="正在终止任务。")
                try:
                    await asyncio.to_thread(self.runner.interrupt, jid)
                except Exception:
                    self.store.update(jid, control_feedback="终止请求未确认，可重试。")
                    raise
                if jid not in self.progress:
                    self.store.update(jid, phase="complete", summary="任务已终止",
                                      result={"end_turn": False, "stop_reason": "user_interrupt"},
                                      control_feedback=None)
                elif self.store.get(jid)["phase"] != "complete":
                    self.store.update(jid, control_feedback="已收到终止请求。")
                return "已收到终止请求。"
            if jid in self.progress or jid in self.scheduled:
                return "当前任务仍在观察中。"
            if phase == "complete":
                snapshot = await asyncio.to_thread(ma.Client().request, "GET",
                                                    f"/sessions/{job['session']}", timeout=30)
                if snapshot["status"] == "terminated":
                    self.store.update(jid, stop_requested=True, summary="云端会话已终止")
                    return "云端会话已终止。"
                updates = {"phase": "running"}
                if snapshot["status"] == "idle":
                    updates = {"phase": "ready", "prompt": RESUME_PROMPT, "result": None,
                               "interrupted": False, "pending_action": None, "continuation_prompt": None,
                               "provider_resume_prompt": None, "provider_recoveries": 0}
            else:
                updates = {"phase": job.get("resume_phase", "running") if phase == "paused" else phase}
            if self.store.latest(job["chat"], job["root"], require_session=False)["id"] != jid:
                return "这个话题已有更新的任务。"
            self.store.update(jid, **updates, control_epoch=next_epoch,
                              control_feedback="正在继续原会话。", summary="正在恢复任务")
            self.schedule(jid)
            return "正在继续原会话。"

    async def send_video(self, target, video, message_uuid):
        """Send native media with a cover; Channel SDK's video helper omits it."""
        from lark_channel.channel.types import MediaSource, SendResult
        from lark_channel.api.im.v1.model.reply_message_request import (
            ReplyMessageRequest, ReplyMessageRequestBody)
        file_key = await self.channel.upload_media(
            MediaSource(kind="file", path=video["source"]), kind="file", file_type="mp4",
            file_name=Path(video["source"]).name)
        image_key = await self.channel.upload_media(
            MediaSource(kind="file", path=video["cover"]), kind="image")
        body = (ReplyMessageRequestBody.builder().msg_type("media").reply_in_thread(True)
                .uuid(message_uuid).content(json.dumps({"file_key": file_key, "image_key": image_key}))
                .build())
        request = ReplyMessageRequest.builder().message_id(target).request_body(body).build()
        response = await self.channel.client.im.v1.message.areply(request)
        if not response.success():
            raise RuntimeError(f"飞书视频回传失败 {response.code}: {clean(response.msg)}")
        data = response.data
        return SendResult.ok(message_id=data.message_id, raw={"data": {
            "message_id": data.message_id, "thread_id": getattr(data, "thread_id", None)}})

    async def send(self, job, content, suffix="reply"):
        target = job["root"]
        if target.startswith("omt_"):
            target = self.store.resolve(job["chat"], target)
            if not target or target.startswith("omt_"):
                target = job["id"]
        message_uuid = str(uuid.uuid5(uuid.NAMESPACE_URL, job["id"] + "/" + suffix))
        if "video" in content:
            result = await self.send_video(target, content["video"], message_uuid)
        else:
            result = await self.channel.send(job["chat"], content, {
                "reply_to": target, "reply_in_thread": True,
                "reply_target_gone": "fail", "uuid": message_uuid})
        if not result.success:
            raise RuntimeError("飞书发送失败：" + clean(str(result.error)))
        raw = result.raw or {}
        data = raw.get("data") or raw
        message = raw.get("message") or data.get("message") or data
        self.store.alias(job["chat"], target, job["root"], result.message_id, message.get("thread_id"))
        return result.message_id

    async def command(self, job):
        command = job["text"].strip().lower()
        current = self.store.latest(job["chat"], job["root"], require_session=command == "/files")
        if command == "/help":
            await self.send(job, {"text": HELP})
        elif not current:
            await self.send(job, {"text": "这个话题还没有 MA 会话。直接发送创作需求即可。"})
        elif command in ("/stop", "/resume"):
            if current.get("owner") and current["owner"] != job.get("owner"):
                await self.send(job, {"text": "请由发起任务的用户操作。"})
            else:
                await self.send(job, {"text": await self.control(current["id"], command[1:])})
                if command == "/stop" and current["id"] not in self.progress:
                    await self.refresh_card(current["id"])
        elif command == "/files":
            result = current.get("result") or {}
            if (current["phase"] == "complete" and result.get("end_turn") and result.get("output_pending")
                    and not current.get("stop_requested")):
                files = await asyncio.to_thread(turn_outputs, current)
                result = dict(result, **files)
                if result.get("delivery_complete"):
                    result.pop("incomplete_reason", None)
            if not result.get("delivery_files"):
                message = ("交付清单中的文件尚未全部通过校验，可稍后再用 /files 查询。"
                           if result.get("output_pending") else "当前回合没有可重发的交付文件。")
                await self.send(job, {"text": message})
            else:
                progress = Progress()
                await self.deliver(current, progress, result, request_id=job["id"])
                self.store.update(current["id"], phase="complete", summary=progress.status)
        else:
            progress = self.progress.get(current["id"])
            phase_names = {"queued": "排队中", "creating": "正在建立会话", "ready": "准备中",
                           "submitting": "正在提交", "running": "处理中", "turn_ended": "正在核对产物",
                           "checking": "正在核对产物", "delivering": "正在交付", "paused": "已暂停",
                           "failed": "执行失败", "complete": "本轮已结束"}
            status = progress.status if progress else current.get("summary") or phase_names.get(current["phase"], "处理中")
            lines = [Progress.excerpt(current.get("text", ""), 60), clean(status)]
            if progress:
                active = [t["detail"] or t["label"] for t in progress.tools.values() if t["status"] in Progress.ACTIVE]
                detail = active[-1] if active else card_message(progress.text)
                if detail:
                    lines.append(Progress.excerpt(detail, 180))
            await self.send(job, {"text": "\n".join(line for line in lines if line)})
        self.store.update(job["id"], phase="complete")

    async def reporter(self, jid, progress, done):
        last, last_tick = None, 0.0
        failures = 0
        strive_attempted = False
        while True:
            job = self.store.get(jid)
            now = time.monotonic()
            final_update = done.is_set()
            # Heartbeat every 15 seconds; content changes update at the configured interval.
            content = (progress.signature(), job.get("session"), card_actions(job), job.get("control_epoch"),
                       job.get("control_feedback"))
            if content != last or now - last_tick >= 15 or final_update:
                try:
                    if job.get("card"):
                        await self.patch_progress_card(jid, job["card"], progress)
                    else:
                        await self.send_progress_card(job, progress)
                    current = self.store.get(jid)
                    if (not final_update and not strive_attempted and not current.get("strive_reaction_id")
                            and not current.get("stop_requested") and current.get("phase") in ACTIVE_PHASES):
                        strive_attempted = True
                        await self.add_turn_reaction(jid, current["card"], "STRIVE", "strive_reaction_id")
                    self.store.update(jid, card_history=progress.snapshot())
                    last, last_tick, failures = content, now, 0
                except Exception as error:
                    failures += 1
                    LOG.warning("卡片更新失败 %s: %s", jid, clean(str(error)))
                    if failures >= 3:
                        raise RuntimeError("飞书进度卡片连续更新失败") from error
            if final_update and not failures:
                return
            try:
                await asyncio.wait_for(done.wait(), self.interval)
            except TimeoutError:
                pass

    async def input_resources(self, job, previous):
        resources = list(job["resources"])
        parent = job.get("parent")
        if not parent:
            return resources
        prior = self.store.get(parent)
        if prior:
            if (prior["chat"] != job["chat"] or prior["root"] != job["root"]
                    or previous and previous["session"] == prior.get("session")):
                return resources
            quoted = [dict(r, message_id=r.get("message_id") or parent) for r in prior["resources"]]
        else:
            # Replies to our own cards/files have aliases but no inbound job.
            if parent != job["root"] and self.store.resolve(job["chat"], parent):
                return resources
            try:
                msg = await self.channel.fetch_inbound_message(parent)
                if msg is None:
                    raise ValueError("message unavailable")
            except Exception as error:
                if resources:
                    return resources
                raise RuntimeError("无法读取被回复的消息。请把所需素材与 @机器人 放在同一条消息中重新发送。") from error
            if (msg.chat_id != job["chat"] or msg.sender_is_bot
                    or self.allowed and msg.sender_id not in self.allowed):
                return resources
            quoted = self.message_resources(msg)
        keys = {r["key"] for r in resources}
        resources.extend(r for r in quoted if r["key"] not in keys)
        return resources

    def read_document_from_worker(self, jid, event):
        future = asyncio.run_coroutine_threadsafe(self.read_document(jid, event), self.loop)
        return future.result()

    async def read_document(self, jid, event):
        job = self.store.get(jid)
        results = dict(job.get("document_tool_results") or {})
        if event["id"] in results:
            return results[event["id"]]

        def stopped():
            return self.runner.halt.is_set() or self.store.get(jid).get("stop_requested")

        async def notify(authorization_url):
            message = ("请用发送这条消息的飞书账号授权只读访问。正文会放入当前话题的制作会话。\n"
                       + authorization_url)
            response = await self.channel.send(job["owner"], {"text": message})
            if not response.success:
                raise RuntimeError("无法私发文档授权链接，请先在机器人私聊中发送 /help。")

        reply = {"type": "user.custom_tool_result", "custom_tool_use_id": event["id"]}
        try:
            if stopped():
                raise RuntimeError("任务已停止")
            url, wiki = requested_document(job["text"], (event.get("input") or {}).get("url"))
            token = await self.doc_auth.token(job.get("owner"), wiki, notify, stopped)
            path = await asyncio.to_thread(document_reader.read_in_sandbox, ma.Client(), ma.state(), RUNTIME,
                                           job["session"], url, token, stopped)
            text = "正文已保存到生产沙箱：" + path
        except (ValueError, RuntimeError) as exc:
            reply["is_error"] = True
            text = clean(str(exc)) if not str(exc).startswith("HTTP ") else "文档读取服务请求失败。"
        except Exception as exc:
            LOG.warning("沙箱文档读取失败：%s", type(exc).__name__)
            reply["is_error"] = True
            text = "文档读取服务暂不可用。"

        reply["content"] = [{"type": "text", "text": text}]
        results[event["id"]] = reply
        self.store.update(jid, document_tool_results=results)
        return reply

    async def prepare(self, job, progress):
        if job.get("session"):
            return job
        if job["phase"] == "creating":
            raise RuntimeError("上次创建会话结果未确认；请发新消息开启任务")
        client = ma.Client()
        previous = self.store.latest(job["chat"], job["root"])
        resources = []
        for resource in await self.input_resources(job, previous):
            progress.status = "正在接收参考素材"
            with transfer_directory() as temporary:
                path = await self.channel.download_resource_to_file(
                    resource["key"], resource_type="image" if resource["type"] == "image" else "file",
                    message_id=resource.get("message_id") or job["id"],
                    dest_dir=Path(temporary),
                    file_name=ma.safe_basename(resource["name"]) if resource["name"] else None)
                resources.append(await asyncio.to_thread(client.upload_asset, path))
        prompt = job["text"].strip()
        if not prompt:
            prompt = ("已上传参考素材。请先理解素材；若缺少创作需求，向我询问，暂不开始生成。"
                      if resources else "请说明如何使用视频创作助手。")
        if resources:
            prompt += "\n\n已挂载的参考素材\n" + "\n".join(
                "- " + str(Path("/mnt/session/uploads") / resource["mount_path"]) for resource in resources)
        current = self.store.get(job["id"])
        if current.get("stop_requested"):
            return current
        if previous:
            sid = previous["session"]
            snapshot = await asyncio.to_thread(client.request, "GET", f"/sessions/{sid}")
            if snapshot.get("status") != "idle":
                raise RuntimeError("此会话尚未空闲；用 /resume 恢复观察，或 /stop 停止")
            for resource in resources:
                await asyncio.to_thread(client.request, "POST", f"/sessions/{sid}/resources", resource)
        else:
            self.store.update(job["id"], phase="creating")
            response = await asyncio.to_thread(profile.create_session, client,
                                               clean(job["text"])[:80] or "飞书视频创作", resources)
            sid = response["id"]
        return self.store.update(job["id"], session=sid, phase="ready", prompt=prompt)

    async def deliver(self, job, progress, result, request_id=None):
        if not result.get("delivery_complete"):
            return
        with transfer_directory() as temporary:
            await self.send_delivery(job, progress, result, request_id, Path(temporary))

    async def send_delivery(self, job, progress, result, request_id, directory):
        self.store.update(job["id"], phase="delivering", result=result)
        files = result["delivery_files"]
        progress.status = "正在发送 MA 指定的交付文件"
        sent = set(job.get("sent_files") or [])
        media = set(job.get("sent_media") or [])
        links = dict(job.get("original_links") or {})
        playback_errors = {}
        linked_videos = 0
        for item in files:
            if self.store.get(job["id"]).get("stop_requested"):
                return
            fid = item["id"]
            name = item.get("original_filename") or item.get("filename")
            if name == "final-feishu.mp4":
                continue
            video = is_video_file(name, item.get("mime_type"))
            path = directory / (item.get("filename") or "final.mp4")
            kind = "video" if video else "image" if path.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp") else "file"
            key = fid + ":" + kind
            suffix = key + ("/" + request_id if request_id else "")
            record = await asyncio.to_thread(registered_file, job["session"], item)
            url = await asyncio.to_thread(ma.download_url, record)
            if video or record["bytes"] > UPLOAD_LIMIT:
                if video and (not is_video_file(record["filename"], record.get("mime_type")) or record["filename"] == "final-feishu.mp4"):
                    raise ValueError("未找到本轮登记的原始视频")
                message = original_download_message(record, url)
                if request_id or fid not in links:
                    mid = await self.send(job, message, suffix + "/download")
                    links[fid] = {"message_id": mid}
                sent.add(fid)
                self.store.update(job["id"], original_links=links, sent_files=list(sent))
                if video:
                    linked_videos += 1
                if (not video or not record["filename"].lower().endswith(".mp4")
                        or record["bytes"] > UPLOAD_LIMIT or (not request_id and key in media)):
                    continue
                try:
                    with tempfile.TemporaryDirectory(dir=directory) as tmp:
                        source = Path(tmp) / record["filename"]
                        await asyncio.to_thread(fetch_video, url, source, record["bytes"], item.get("sha256"))
                        cover = await asyncio.to_thread(video_cover, source)
                        await self.send(job, {"video": {"source": str(source), "cover": str(cover)}}, suffix)
                except Exception as error:
                    playback_errors[fid] = clean(str(error))
                    LOG.warning("原片飞书直传失败 %s: %s", job["id"], clean(str(error)))
                    continue
            elif request_id or key not in media:
                await asyncio.to_thread(fetch_video, url, path, record["bytes"], item["sha256"])
                content = {kind: {"source": str(path)}}
                if kind == "file":
                    content[kind]["file_name"] = path.name
                await self.send(job, content, suffix)
            sent.add(fid)
            media.add(key)
            self.store.update(job["id"], sent_files=list(sent), sent_media=list(media))
        self.store.update(job["id"], preview_errors=playback_errors, deferred_files=[], result=result)
        if playback_errors:
            progress.status = "原片下载链接已发送，飞书内播放可用 /files 重试"
        elif linked_videos:
            progress.status = "原片下载链接已发送"
        else:
            progress.status = "本轮产物已回传"

    async def add_turn_reaction(self, jid, message_id, emoji, field):
        try:
            result = await self.channel.add_reaction(message_id, emoji)
            if not result.success:
                raise RuntimeError(result.error)
            self.store.update(jid, **{field: result.raw["data"]["reaction_id"]})
        except Exception as error:
            LOG.warning("添加表情 %s 失败 %s: %s", emoji, jid, clean(str(error)))

    async def clear_turn_reactions(self, job):
        for field, message_id in (("strive_reaction_id", job.get("card")), ("wait_reaction_id", job["id"])):
            reaction_id = job.get(field)
            if not reaction_id or not message_id:
                continue
            for attempt in range(3):
                try:
                    result = await self.channel.remove_reaction(message_id, reaction_id)
                    if not result.success:
                        raise RuntimeError(result.error)
                    self.store.update(job["id"], **{field: None})
                    break
                except Exception as error:
                    if attempt == 2:
                        LOG.warning("撤下表情失败 %s: %s", message_id, clean(str(error)))
                    else:
                        await asyncio.sleep(2 ** attempt)

    async def handle(self, jid):
        job = self.store.get(jid)
        if not job.get("wait_reaction_id"):
            await self.add_turn_reaction(jid, jid, "OneSecond", "wait_reaction_id")
        try:
            await self.handle_turn(jid)
        finally:
            if not self.runner.halt.is_set():
                await self.clear_turn_reactions(self.store.get(jid))

    async def retire_previous_card(self, job):
        prior = self.store.latest(job["chat"], job["root"], require_session=False, before=job["id"])
        if not prior or not prior.get("card"):
            return
        live = self.progress.get(prior["id"])
        if live:
            await self.patch_progress_card(prior["id"], prior["card"], live)
        else:
            await self.refresh_card(prior["id"])

    async def handle_turn(self, jid):
        job = self.store.get(jid)
        if job["text"].strip().lower() in COMMANDS:
            try:
                await self.command(job)
            except Exception as error:
                self.store.update(jid, phase="failed", summary=clean(str(error)))
                LOG.error("命令失败：%s", clean(str(error)))
            return
        key = (job["chat"], job["root"])
        retirement = asyncio.create_task(self.retire_previous_card(job))
        self.tasks.add(retirement)
        retirement.add_done_callback(self.tasks.discard)
        topic_lock = self.locks.setdefault(key, asyncio.Lock())
        if topic_lock.locked() and not job.get("card"):
            queued = Progress(job["text"])
            queued.status = "已排队，等待上一轮结束"
            pending_card = asyncio.create_task(self.send_progress_card(job, queued))
        else:
            pending_card = None
        async with topic_lock:
            if pending_card:
                try:
                    await pending_card
                except Exception as error:
                    LOG.warning("发送排队卡片失败 %s: %s", jid, clean(str(error)))
            # Finish any earlier card control before starting work on the shared session.
            async with self.controls.setdefault(key, asyncio.Lock()):
                try:
                    await retirement
                except Exception as error:
                    LOG.warning("归档上轮卡片失败 %s: %s", jid, clean(str(error)))
            job = self.store.get(jid)
            try:
                progress = await self.card_progress(job)
            except Exception as error:
                LOG.warning("读取旧版卡片历史失败 %s: %s", jid, clean(str(error)))
                progress = Progress(job["text"])
            if progress.session:
                progress.status = "正在继续原会话"
            done = asyncio.Event()
            self.progress[jid] = progress
            reporter = self.loop.create_task(self.reporter(jid, progress, done))
            try:
                job = self.store.get(jid)
                if not job.get("stop_requested"):
                    job = await self.prepare(job, progress)
                def emit(event):
                    self.loop.call_soon_threadsafe(progress.apply, event)
                current = self.store.get(jid)
                if current.get("stop_requested"):
                    result = {"end_turn": False, "stop_reason": "user_interrupt"}
                else:
                    progress.session = job["session"]
                    progress.status = "会话已建立，Agent 正在处理"
                    LOG.info("已建立 MA 会话 %s", job["session"])
                    if job.get("phase") == "delivering" and job.get("result"):
                        result = job["result"]
                    else:
                        result = await asyncio.to_thread(self.runner.run, jid, emit)
                        # A fast worker can finish before its queued progress callbacks run.
                        await asyncio.sleep(0)
                    current = self.store.get(jid)
                    if not current.get("stop_requested"):
                        await self.deliver(current, progress, result)
                if self.store.get(jid).get("stop_requested"):
                    result = {"end_turn": False, "stop_reason": "user_interrupt"}
                if not result.get("delivery_complete"):
                    progress.status = ("本轮完成，可继续补充需求" if result["end_turn"]
                                       else "任务已停止：" + str(result.get("stop_reason")))
                    if result.get("output_pending"):
                        progress.status = "交付清单中的文件尚未全部通过校验，可用 /files 重新查询"
                    if result.get("stop_reason") == "user_interrupt":
                        progress.status = "任务已终止"
                    elif result.get("stop_reason") in RECOVERABLE_STOPS:
                        progress.status = "任务意外停止，可继续原会话"
                if result.get("incomplete_reason"):
                    progress.status = ("待确认" if result.get("turn_status") == "awaiting_input" else "本轮尚未完成")
                    progress.text = result["incomplete_reason"]
                if result.get("gaps"):
                    progress.status = "交付有缺项，可继续任务或在话题内补充要求"
                    progress.text = "\n".join(result["gaps"])
                self.store.update(jid, phase="complete", result=result, summary=progress.status,
                                  control_feedback=None)
            except Exception as error:
                progress.status = "任务暂停，可查看 /status 或 /resume"
                progress.text = clean(str(error))
                current = self.store.get(jid)
                phase = current["phase"] if current["phase"] in ("creating", "submitting") else "paused"
                self.store.update(jid, phase=phase, summary=progress.text,
                                  resume_phase=current["phase"])
                LOG.error("任务 %s: %s", jid, clean(str(error)))
            finally:
                done.set()
                try:
                    await reporter
                except Exception as error:
                    LOG.error("最终状态发送失败：%s", clean(str(error)))
                self.progress.pop(jid, None)


def check():
    """Read-only auth check; never send a test message on the user's behalf."""
    from lark_channel import FeishuChannel  # Verify dependency before network calls.
    for key in ("FEISHU_APP_ID", "FEISHU_APP_SECRET"):
        if not os.environ.get(key):
            raise ValueError("缺少环境变量 " + key)
    request = urllib.request.Request(
        "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
        data=json.dumps({"app_id": os.environ["FEISHU_APP_ID"],
                         "app_secret": os.environ["FEISHU_APP_SECRET"]}).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        auth = json.load(response)
    if auth.get("code") != 0:
        raise RuntimeError("飞书认证失败：" + clean(auth.get("msg", "")))
    request = urllib.request.Request("https://open.feishu.cn/open-apis/bot/v3/info",
                                    headers={"Authorization": "Bearer " + auth["tenant_access_token"]})
    with urllib.request.urlopen(request, timeout=30) as response:
        bot = json.load(response)
    if bot.get("code") != 0:
        raise RuntimeError("读取机器人身份失败：" + clean(bot.get("msg", "")))
    deployed = ma.state()
    client = ma.Client()
    path = "/agents/" + deployed["agent_id"]
    latest_agent = getattr(profile, "LATEST_AGENT", False)
    if not latest_agent:
        path += "?" + urllib.parse.urlencode({"version": deployed["agent_version"]})
    agent = client.request("GET", path, timeout=30)
    if not latest_agent and str(agent["version"]) != str(deployed["agent_version"]):
        raise RuntimeError("未能查询部署绑定的 Agent 版本")
    client.request("GET", "/environments/" + deployed["environment_id"], timeout=30)
    model_key = client.model_key(agent["model"])
    print(json.dumps({"feishu_bot": bot.get("bot", {}).get("app_name"),
                      "feishu_auth": "ok", "agent_id": deployed["agent_id"],
                      "agent_version": agent["version"],
                      "environment_id": deployed["environment_id"],
                      "vault_bound": profile.vault_bound(deployed),
                      "model_credential": "present" if model_key else "ark_native"}, ensure_ascii=False), flush=True)


async def cleanup_document_readers(stop):
    while not stop.is_set():
        try:
            if any((RUNTIME / "document-readers").glob("*.json")):
                await asyncio.to_thread(document_reader.recover, ma.Client(), RUNTIME)
        except Exception as exc:
            LOG.warning("独立文档读取资源待重试清理：%s", type(exc).__name__)
        try:
            await asyncio.wait_for(stop.wait(), timeout=30)
        except asyncio.TimeoutError:
            pass


async def serve(args):
    from lark_channel import FeishuChannel, LogLevel, PolicyConfig, SafetyConfig
    from lark_channel.channel.config import ChatQueueConfig
    channel = FeishuChannel(
        app_id=os.environ["FEISHU_APP_ID"], app_secret=os.environ["FEISHU_APP_SECRET"],
        transport="ws", log_level=LogLevel.WARNING,
        policy=PolicyConfig(require_mention=False, dm_policy="open", group_policy="open"),
        safety=SafetyConfig(chat_queue=ChatQueueConfig(enabled=False)))
    if args.connect_test:
        try:
            await channel.connect_until_ready(timeout=40)
            LOG.info("飞书长连接已就绪")
        finally:
            await channel.disconnect()
        return
    # Under the gateway lock, any remaining transfers belong to an exited process.
    transfers = RUNTIME / "transfers"
    if transfers.exists():
        shutil.rmtree(transfers)
    store = Store(RUNTIME / "state.sqlite3")
    gateway = Gateway(channel, store, args.timeout, args.interval)
    channel.on("message", gateway.accept)
    channel.on("cardAction", gateway.accept_action)
    await channel.connect_until_ready(timeout=40)
    LOG.info("飞书长连接已就绪，等待消息")
    for job in store.jobs():
        if job["phase"] in ("queued", "ready", "running", "submitting",
                            "turn_ended", "checking", "delivering"):
            gateway.schedule(job["id"])
        elif job.get("wait_reaction_id") or job.get("strive_reaction_id"):
            await gateway.clear_turn_reactions(job)
    stop = asyncio.Event()
    maintenance = asyncio.create_task(cleanup_document_readers(stop))
    for sig in (signal.SIGINT, signal.SIGTERM):
        asyncio.get_running_loop().add_signal_handler(sig, stop.set)
    await stop.wait()
    gateway.runner.halt.set()
    await maintenance
    await channel.disconnect()
    # A local shutdown does not send user.interrupt; cloud tasks and state survive.
    for task in gateway.tasks:
        task.cancel()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="只读验证飞书和 MA 凭证")
    parser.add_argument("--connect-test", action="store_true", help="验证长连接后退出")
    parser.add_argument("--timeout", type=int, default=7200, help="单轮观察时间，默认两小时")
    parser.add_argument("--interval", type=float, default=1.5, help="卡片刷新间隔（秒）")
    args = parser.parse_args()
    if args.timeout <= 0 or args.interval < 1:
        parser.error("timeout 必须为正；interval 必须至少为 1 秒")
    os.umask(0o077)
    RUNTIME.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    for name in ("httpx", "websockets"):
        logging.getLogger(name).setLevel(logging.WARNING)
    if args.check:
        try:
            check()
        except Exception as error:
            LOG.error("%s: %s", type(error).__name__, clean(str(error)))
            raise SystemExit(1)
        return
    with (RUNTIME / "gateway.lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("此目录已有 Gateway 在运行")
        try:
            check()
            asyncio.run(serve(args))
        except Exception as error:
            LOG.error("%s: %s", type(error).__name__, clean(str(error)))
            raise SystemExit(1)


if __name__ == "__main__":
    main()
