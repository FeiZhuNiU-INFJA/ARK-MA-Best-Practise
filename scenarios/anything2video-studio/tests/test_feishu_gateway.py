"""Offline contract tests: no Feishu sends and no paid MA calls."""
import asyncio
from contextlib import contextmanager
from importlib.util import find_spec
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import AsyncMock, Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import feishu_gateway as g


def declaration(status, files=None):
    rows = [{"name": name, "sha256": digest} for name, digest in (files or {}).items()]
    return "<gateway-result>" + json.dumps({"status": status, "files": rows}) + "</gateway-result>"


class FakeChannel:
    def __init__(self):
        self.reaction_events = []
        self.sent, self.updates, self.media_requests, self.uploads = [], [], [], []
        self.client = NS(im=NS(v1=NS(message=NS(areply=self.reply_media))))

    async def add_reaction(self, mid, emoji):
        self.reaction_events.append(("add", mid, emoji))
        return NS(success=True, raw={"data": {"reaction_id": "reaction-" + mid}})

    async def remove_reaction(self, mid, reaction_id):
        self.reaction_events.append(("remove", mid, reaction_id))
        return NS(success=True)

    async def send(self, chat, content, opts):
        self.sent.append((chat, content, opts))
        return NS(success=True, message_id="bot-" + str(len(self.sent)),
                  raw={"code": 0, "data": {"thread_id": "omt-topic"}})

    async def upload_media(self, source, **kwargs):
        self.uploads.append((source, kwargs))
        return "img_cover" if kwargs["kind"] == "image" else "file_video"

    async def reply_media(self, request):
        self.media_requests.append(request)
        return NS(success=lambda: True, data=NS(message_id="om-video", thread_id="omt-topic"))

    async def update_card(self, mid, card):
        self.updates.append((mid, card))
        return NS(success=True)


def incoming(mid="user-1", thread=None, parent=None, root=None, bot=False, text="拍一个视频"):
    return NS(message_id=mid, chat_id="chat", chat_type="group", mentioned_bot=True, sender_id="user", sender_is_bot=bot,
              raw={"event": {"message": {"root_id": root}}},
              conversation=NS(thread_id=thread), reply_to_message_id=parent,
              body_text=text, resources=[])


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "state.db"
        self.store = g.Store(self.path)

    def tearDown(self):
        self.store.db.close()
        self.tmp.cleanup()

    def test_claim_survives_restart_and_aliases_remain(self):
        job = {"id": "one", "chat": "chat", "root": "root"}
        self.assertTrue(self.store.claim(job))
        self.store.alias("chat", "root", "omt-thread", "bot-message")
        second = g.Store(self.path)
        try:
            self.assertFalse(second.claim(job))
            self.assertEqual(second.resolve("chat", "bot-message"), "root")
            self.assertIsNone(second.resolve("other-chat", "bot-message"))
        finally:
            second.db.close()


class ProgressTests(unittest.TestCase):
    @staticmethod
    def visible(card):
        def visible_text(elements):
            for element in elements:
                if element["tag"] == "markdown":
                    yield element["content"]
                elif element["tag"] == "div":
                    yield element["text"]["content"]
                elif element["tag"] == "column_set":
                    for column in element["columns"]:
                        yield from visible_text(column["elements"])
        return "\n".join(visible_text(card["body"]["elements"]))

    def test_buttons_match_running_retryable_and_completed_states(self):
        job = {"id": "one", "owner": "user", "phase": "running"}
        def buttons():
            return [e["behaviors"][0]["value"] for e in g.Progress().card(job)["body"]["elements"]
                    if e["tag"] == "button"]
        self.assertEqual(buttons(), [{"a2v_action": "confirm_stop", "job_id": "one", "epoch": 0}])
        job.update(phase="complete", result={"stop_reason": "retries_exhausted"}, control_epoch=3)
        self.assertEqual([b["a2v_action"] for b in buttons()], ["resume", "confirm_stop"])
        self.assertTrue(all(b["epoch"] == 3 for b in buttons()))
        resume, stop = [e for e in g.Progress().card(job)["body"]["elements"] if e["tag"] == "button"]
        self.assertNotIn("confirm", resume)
        self.assertEqual(stop["confirm"]["title"]["content"], "确定终止任务？")
        job["result"] = {"end_turn": True}
        self.assertEqual(buttons(), [])

    def test_preview_then_final_replaces_text_without_duplication(self):
        progress = g.Progress()
        progress.apply({"type": "event_start", "event": {"id": "e", "type": "agent.message"}})
        for text in ("正在", "制作"):
            progress.apply({"type": "event_delta", "event_id": "e",
                            "delta": {"index": 0, "type": "content_delta",
                                      "content": {"type": "text", "text": text}}})
        self.assertEqual(progress.text, "正在制作")
        progress.apply({"id": "e", "type": "agent.message",
                        "content": [{"type": "text", "text": "已完成"}]})
        self.assertEqual(progress.text, "已完成")
        self.assertFalse(progress.previews)

    def test_real_preview_content_blocks_use_nested_index(self):
        progress = g.Progress()
        progress.apply({"type": "event_start", "event": {"id": "e", "type": "agent.message"}})
        for index, text in ((0, "第一块"), (1, "第二块"), (0, "补充")):
            progress.apply({"type": "event_delta", "event_id": "e",
                            "delta": {"index": index, "type": "content_delta",
                                      "content": {"type": "text", "text": text}}})
        self.assertEqual(progress.text, "第一块补充第二块")

    def test_tool_lifecycle_and_command_redaction(self):
        progress = g.Progress()
        progress.apply({"id": "tool", "type": "agent.tool_use", "name": "Bash",
                        "input": {"description": "检查素材", "command": "cat skills/film-production/SKILL.md https://example.com/?token=secret"}})
        progress.apply({"type": "agent.tool_result", "tool_use_id": "tool", "is_error": True})
        card = json.dumps(progress.card(), ensure_ascii=False)
        self.assertIn("Bash", card)
        self.assertIn("失败", card)
        self.assertIn("$ cat skills/film-production/SKILL.md [SIGNED_URL]", card)
        self.assertNotIn("token=secret", card)

    def test_file_arguments_survive_restore(self):
        progress = g.Progress()
        for name, inputs in (
                ("Read", {"file_path": "skills/film-production/references/rendering.md", "offset": 0, "limit": 20}),
                ("Write", {"file_path": "/mnt/session/outputs/script.md", "content": "private body"})):
            progress.apply({"id": name, "type": "agent.tool_use", "name": name, "input": inputs})
        restored = g.Progress()
        restored.restore(progress.snapshot())
        panel = restored.card()["body"]["elements"][-1]
        rows = panel["elements"]
        self.assertIn("最近发起的调用在最上面，越往下越早。", rows[0]["content"])
        self.assertIn("最新调用 · Write", rows[1]["content"])
        self.assertNotIn("最新调用", rows[4]["content"])
        self.assertEqual(rows[2]["text"]["content"], "file_path = /mnt/session/outputs/script.md\ncontent = private body")
        self.assertEqual(rows[3]["tag"], "hr")
        self.assertIn("Read", rows[4]["content"])
        self.assertEqual(rows[5]["text"]["content"],
                         "file_path = skills/film-production/references/rendering.md\noffset = 0\nlimit = 20")
        for event_type in ("agent.tool_use", "agent.custom_tool_use", "agent.mcp_tool_use"):
            restored.apply({"id": event_type, "type": event_type, "name": "OtherTool",
                            "input": {"settings": {"layers": [0, False], "api_key": "hidden"},
                                      "prompt": "镜头说明", "optional": None}})
        card = json.dumps(restored.card(), ensure_ascii=False)
        self.assertEqual(card.count("prompt = 镜头说明"), 3)
        self.assertIn("[0, false]", card)
        self.assertIn("optional = null", card)
        self.assertNotIn("hidden", card)

    def test_messages_lead_the_card_and_tools_are_collapsed(self):
        progress = g.Progress("讲解发动机")
        for index, text in enumerate(("开始制作", "先核实原理", "原理已核实，准备旁白", "旁白实测约 41 秒")):
            progress.apply({"id": f"m{index}", "type": "agent.message",
                            "content": [{"type": "text", "text": text}]})
            if index == 0:
                self.assertNotIn("查看此前进度", str(progress.card()))
        progress.apply({"id": "tool", "type": "agent.tool_use", "name": "Bash",
                        "input": {"description": "渲染单缸剖面", "command": "private command"}})
        card = progress.card()
        self.assertEqual(card["header"]["title"]["content"], "讲解发动机")
        self.assertIn("已用", card["header"]["subtitle"]["content"])
        visible = self.visible(card)
        self.assertLess(visible.index("旁白实测"), visible.index("正在进行"))
        self.assertIn("旁白实测约 41 秒", visible)
        self.assertIn("制作进度", visible)
        self.assertNotIn("先核实原理", visible)
        self.assertIn("渲染单缸剖面", visible)
        self.assertNotIn("Bash", visible)
        self.assertNotIn("private command", visible)
        panels = {e["header"]["title"]["content"]: e for e in card["body"]["elements"]
                  if e["tag"] == "collapsible_panel"}
        history = panels["查看此前进度"]
        self.assertFalse(history["expanded"])
        self.assertEqual(history["elements"][0]["content"], "• 先核实原理\n• 原理已核实，准备旁白")
        panel = panels["任务记录"]
        self.assertFalse(panel["expanded"])
        self.assertEqual("任务记录", panel["header"]["title"]["content"])
        self.assertIn("工具详情", str(panel["elements"]))
        self.assertIn("$ private command", str(panel["elements"]))
        self.assertNotIn("先核实原理", str(panel["elements"]))

    def test_stream_preview_keeps_previous_message_until_text_arrives(self):
        progress = g.Progress()
        progress.apply({"id": "old", "type": "agent.message",
                        "content": [{"type": "text", "text": "旁白已完成"}]})
        progress.apply({"type": "event_start", "event": {"id": "new", "type": "agent.message"}})
        self.assertEqual(progress.text, "旁白已完成")
        progress.apply({"type": "event_delta", "event_id": "new",
                        "delta": {"index": 0, "type": "content_delta",
                                  "content": {"type": "text", "text": "开始渲染"}}})
        self.assertIn("旁白已完成", json.dumps(progress.card(), ensure_ascii=False))
        progress.apply({"id": "new", "type": "agent.message",
                        "content": [{"type": "text", "text": "开始渲染成片"}]})
        self.assertEqual(list(progress.messages), ["old", "new"])
        self.assertEqual(self.visible(progress.card()).count("开始渲染成片"), 1)
        progress.apply({"type": "event_start", "event": {"id": "new", "type": "agent.message"}})
        progress.apply({"id": "empty", "type": "agent.message", "content": None})
        self.assertEqual(progress.text, "开始渲染成片")
        self.assertFalse(progress.previews)

    def test_custom_tool_result_and_replayed_uses_do_not_leave_false_running_state(self):
        progress = g.Progress()
        use = {"id": "speech", "type": "agent.custom_tool_use", "name": "synthesize_speech",
               "input": {"basename": "request.json"}}
        progress.apply(use)
        self.assertIn("生成旁白与字幕", self.visible(progress.card()))
        progress.apply({"id": "result", "type": "user.custom_tool_result",
                        "custom_tool_use_id": "speech", "is_error": False})
        progress.apply(use)
        self.assertEqual(progress.tools["speech"]["status"], "完成")
        self.assertNotIn("正在进行", self.visible(progress.card()))
        self.assertEqual(len(progress.tools), 1)

    def test_thinking_counts_unique_events_without_showing_reasoning(self):
        progress = g.Progress()
        before = progress.signature()
        event = {"id": "thought", "type": "agent.thinking",
                 "content": [{"type": "text", "text": "private reasoning"}]}
        progress.apply(event)
        progress.apply(event)
        self.assertNotEqual(progress.signature(), before)
        self.assertIn("分析 1 次", self.visible(progress.card()))
        self.assertNotIn("private reasoning", json.dumps(progress.card()))
        progress.apply({"id": "message", "type": "agent.message",
                        "content": [{"type": "text", "text": "开始制作动画"}]})
        self.assertEqual(progress.status, "正在制作")

    def test_long_messages_and_failed_calls_remain_accessible(self):
        progress = g.Progress()
        text = "完整进度说明。" * 200
        progress.apply({"id": "m", "type": "agent.message",
                        "content": [{"type": "text", "text": text}]})
        progress.apply({"id": "t", "type": "agent.tool_use", "name": "Read",
                        "input": {"file_path": "/private/.env"}})
        progress.apply({"type": "agent.tool_result", "tool_use_id": "t", "is_error": True,
                        "content": [{"type": "text", "text": "private tool output"}]})
        card = progress.card()
        panels = [e for e in card["body"]["elements"] if e["tag"] == "collapsible_panel"]
        self.assertEqual(panels[0]["header"]["title"]["content"], "完整回复")
        self.assertEqual(panels[0]["elements"][0]["content"], text)
        self.assertIn("失败或拒绝 1 项", self.visible(card))
        self.assertIn("/private/.env", json.dumps(card))
        self.assertNotIn("private tool output", json.dumps(card))

    def test_redacts_secrets_and_signed_urls(self):
        with patch.dict(os.environ, {"FEISHU_APP_SECRET": "test-secret"}):
            self.assertEqual(g.clean("test-secret https://example.com/x?token=abc"),
                             "[REDACTED] [SIGNED_URL]")

    def test_sandbox_display_becomes_visible_delivery_label(self):
        text = "<display>/mnt/session/outputs/final.mp4</display>"
        self.assertEqual(g.clean(text), "final.mp4（见本话题交付消息）")
        self.assertNotIn("/mnt/session", g.clean("文件：/mnt/session/outputs/source.zip"))


class GatewayTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = g.Store(Path(self.tmp.name) / "state.db")
        self.channel = FakeChannel()
        self.gateway = g.Gateway(self.channel, self.store, interval=1)
        self.scheduled = []
        self.gateway.schedule = self.scheduled.append

    async def asyncTearDown(self):
        self.store.db.close()
        self.tmp.cleanup()

    async def test_wait_reaction_lasts_until_turn_finishes(self):
        for mid, fails in [("normal", False), ("error", True)]:
            self.store.claim({"id": mid, "phase": "queued"})
            started, finish = asyncio.Event(), asyncio.Event()

            async def turn(jid):
                started.set()
                await finish.wait()
                if fails:
                    raise RuntimeError("turn failed")

            with patch.object(self.gateway, "handle_turn", side_effect=turn):
                task = asyncio.create_task(self.gateway.handle(mid))
                await started.wait()
                self.assertEqual(self.channel.reaction_events[-1], ("add", mid, "OneSecond"))
                self.assertEqual(self.store.get(mid)["wait_reaction_id"], "reaction-" + mid)
                finish.set()
                if fails:
                    with self.assertRaisesRegex(RuntimeError, "turn failed"):
                        await task
                else:
                    await task
                self.assertEqual(self.channel.reaction_events[-1], ("remove", mid, "reaction-" + mid))
                self.assertIsNone(self.store.get(mid)["wait_reaction_id"])

    async def test_running_card_reaction_and_retirement_while_topic_is_busy(self):
        self.store.claim({"id": "old", "chat": "chat", "root": "root", "phase": "running",
                          "owner": "user", "text": "第一轮"})
        progress = g.Progress("第一轮")
        self.gateway.progress["old"] = progress
        self.gateway.interval = 0.01
        done = asyncio.Event()
        reporter = asyncio.create_task(self.gateway.reporter("old", progress, done))
        await asyncio.sleep(0)
        card = self.store.get("old")["card"]
        self.assertEqual(self.channel.reaction_events, [("add", card, "STRIVE")])
        self.store.claim({"id": "new", "chat": "chat", "root": "root", "phase": "queued", "text": "第二轮"})
        lock = self.gateway.locks.setdefault(("chat", "root"), asyncio.Lock())
        async with lock:
            pending = asyncio.create_task(self.gateway.handle_turn("new"))
            await asyncio.sleep(0)
            await asyncio.sleep(0)
            updated = next(payload for mid, payload in self.channel.updates if mid == card)
            self.assertFalse(any(e["tag"] == "button" for e in updated["body"]["elements"]))
            self.assertFalse(any(event[1] != card for event in self.channel.reaction_events))
            pending.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await pending
        done.set()
        await reporter
        await self.gateway.clear_turn_reactions(self.store.get("old"))
        self.assertEqual(self.channel.reaction_events[-1], ("remove", card, "reaction-" + card))
        self.assertIsNone(self.store.get("old")["strive_reaction_id"])

    async def test_group_requires_mention_and_stages_files_until_next_brief(self):
        for text in ("普通消息", "/files"):
            msg = incoming("unmentioned", root="root", text=text)
            msg.mentioned_bot = False
            self.gateway.accept(msg)
        file = incoming("file", root="root")
        file.mentioned_bot = False
        file.resources = [NS(type="file", file_key="key", file_name="参考.pdf")]
        self.gateway.accept(file)
        self.assertEqual(self.store.jobs(), [])
        self.gateway.accept(incoming("cmd", root="root", text="/status"))
        self.gateway.accept(incoming("elsewhere", root="other"))
        self.gateway.accept(incoming("brief", root="root"))
        self.gateway.accept(file)
        self.gateway.accept(incoming("next", root="root"))
        dm = incoming("dm")
        dm.chat_type, dm.mentioned_bot = "p2p", False
        self.gateway.accept(dm)
        await asyncio.sleep(0)
        self.assertEqual(self.scheduled, ["cmd", "elsewhere", "brief", "next", "dm"])
        self.assertEqual([r["message_id"] for r in self.store.get("brief")["resources"]], ["file"])
        for mid in ("cmd", "elsewhere", "next", "dm"):
            self.assertEqual(self.store.get(mid)["resources"], [])

    async def test_document_read_is_bound_to_request_and_sender(self):
        url = "https://test.feishu.cn/wiki/Node"
        client = Mock()
        self.gateway.doc_auth.token = AsyncMock(side_effect=["token-A", "token-B"])
        for jid, owner in [("a", "ou_A"), ("b", "ou_B")]:
            self.store.claim({"id": jid, "chat": "same", "root": "same", "owner": owner,
                              "session": "production", "text": "请参考 " + url})
        event = {"id": "call-A", "input": {"url": url}}
        with patch.object(g.ma, "Client", return_value=client), patch.object(g.ma, "state", return_value={}), \
             patch.object(g.document_reader, "read_in_sandbox", side_effect=[
                 "/mnt/session/storage/feishu-documents/A.txt", RuntimeError("飞书沙箱读取失败：http_403")]) as read:
            rejected = await self.gateway.read_document("a", {"id": "other", "input": {"url": url + "XX"}})
            self.assertTrue(rejected["is_error"])
            self.gateway.doc_auth.token.assert_not_awaited()
            first = await self.gateway.read_document("a", event)
            self.assertIn("A.txt", first["content"][0]["text"])
            self.assertEqual(await self.gateway.read_document("a", event), first)
            denied = await self.gateway.read_document("b", dict(event, id="call-B"))
            self.assertTrue(denied["is_error"])
            self.assertNotIn("A.txt", str(denied))
            self.assertEqual([call.args[5] for call in read.call_args_list], ["token-A", "token-B"])
        self.assertEqual([call.args[:2] for call in self.gateway.doc_auth.token.await_args_list],
                         [("ou_A", True), ("ou_B", True)])

    async def test_document_authorization_rejects_another_account(self):
        from common.a2v_gateway import feishu_docs as docs
        flow = {"verification_uri_complete": "https://accounts.feishu.cn/", "device_code": "code",
                "interval": 1, "expires_in": 600}
        with patch.dict(os.environ, FEISHU_APP_ID="app", FEISHU_APP_SECRET="secret"), \
                patch.object(docs, "request", side_effect=[flow, {"access_token": "user", "expires_in": 300}]), \
                patch.object(docs.asyncio, "sleep", new_callable=AsyncMock), \
                patch.object(docs, "user_data", return_value={"open_id": "ou_other"}):
            with self.assertRaisesRegex(RuntimeError, "发送者不一致"):
                await self.gateway.doc_auth.token("ou_sender", False, AsyncMock(), lambda: False)
        self.assertFalse(self.gateway.doc_auth.tokens)

    async def test_reply_mounts_file_from_original_message_in_existing_session(self):
        original = incoming("file-msg", root="root")
        original.resources = [NS(type="video", file_key="vid", file_name="clip.mp4")]
        self.channel.fetch_inbound_message = AsyncMock(return_value=original)
        self.channel.download_resource_to_file = AsyncMock(return_value=Path("clip.mp4"))
        previous = {"id": "root", "chat": "chat", "root": "root", "text": "开始", "session": "sid"}
        self.store.claim(previous)
        self.gateway.accept(incoming("instruction", root="root", parent="file-msg"))
        resource = {"type": "file", "file_id": "f", "mount_path": "f-clip.mp4"}
        client = Mock()
        client.upload_asset.return_value = resource
        client.request.return_value = {"status": "idle"}
        with patch.object(g.ma, "Client", return_value=client), patch.object(g.ma, "output_records", return_value=[]):
            job = await self.gateway.prepare(self.store.get("instruction"), g.Progress())
        self.assertEqual(self.channel.download_resource_to_file.await_args.kwargs["message_id"], "file-msg")
        self.assertEqual(self.channel.download_resource_to_file.await_args.kwargs["resource_type"], "file")
        client.request.assert_called_with("POST", "/sessions/sid/resources", resource)
        self.assertIn("/mnt/session/uploads/f-clip.mp4", job["prompt"])

    async def test_each_top_level_message_creates_independent_topic(self):
        self.gateway.accept(incoming("a"))
        self.gateway.accept(incoming("b"))
        self.gateway.accept(incoming("a"))  # Feishu redelivery.
        self.gateway.accept(incoming("bot", bot=True))
        await asyncio.sleep(0)
        self.assertEqual(self.scheduled, ["a", "b"])
        self.assertEqual([j["root"] for j in self.store.jobs()], ["a", "b"])

    async def test_topic_reply_reuses_session_aliases(self):
        self.gateway.accept(incoming())
        await asyncio.sleep(0)
        job = self.store.get("user-1")
        self.store.update(job["id"], session="session-1", phase="complete")
        await self.gateway.send(job, {"text": "hello"})
        self.gateway.accept(incoming("user-2", thread="omt-topic", parent="bot-1"))
        await asyncio.sleep(0)
        self.assertEqual(self.store.get("user-2")["root"], job["root"])
        self.assertEqual(self.store.latest("chat", job["root"])["session"], "session-1")
        self.assertTrue(self.channel.sent[0][2]["reply_in_thread"])
        self.assertEqual(self.channel.sent[0][2]["reply_target_gone"], "fail")

    async def test_flattened_sdk_message_uses_actual_root_not_thread_id(self):
        message = incoming("om-child", thread="omt-topic")
        message.raw = {"message_id": "om-child", "root_id": "om-root", "parent_id": "om-root"}
        self.gateway.accept(message)
        await asyncio.sleep(0)
        self.assertEqual(self.store.get("om-child")["root"], "om-root")

    async def test_unknown_thread_never_becomes_reply_message_id(self):
        self.gateway.accept(incoming("om-child", thread="omt_unknown"))
        await asyncio.sleep(0)
        self.assertEqual(self.store.get("om-child")["root"], "om-child")
        legacy = {"id": "om-child", "chat": "chat", "root": "omt_legacy"}
        await self.gateway.send(legacy, {"text": "recovered"})
        self.assertEqual(self.channel.sent[-1][2]["reply_to"], "om-child")

    @unittest.skipUnless(find_spec("lark_channel"), "requires requirements-gateway.txt")
    async def test_native_video_has_cover_and_stays_in_topic(self):
        await self.gateway.send({"id": "om-job", "chat": "chat", "root": "om-root"},
                                {"video": {"source": "/tmp/final.mp4", "cover": "/tmp/cover.png"}})
        request = self.channel.media_requests[0]
        self.assertEqual(request.message_id, "om-root")
        self.assertEqual(request.request_body.msg_type, "media")
        self.assertTrue(request.request_body.reply_in_thread)
        self.assertEqual(json.loads(request.request_body.content),
                         {"file_key": "file_video", "image_key": "img_cover"})
        self.assertEqual(self.channel.uploads[0][1]["file_type"], "mp4")

    @unittest.skipUnless(find_spec("lark_channel"), "requires requirements-gateway.txt")
    async def test_receipt_files_are_removed_after_delivery_and_failure(self):
        job = {"id": "receipt", "root": "root", "chat": "chat", "session": "sid"}
        self.store.claim(job)
        record = {"id": "script", "filename": "script.md", "bytes": 6, "sha256": g.ma.digest(b"script")}
        result = {"delivery_complete": True, "delivery_files": [record]}
        directories = []
        def fetch(url, path, size, digest):
            directories.append(path.parent)
            path.write_bytes(b"script")
        with patch.object(g, "registered_file", return_value=dict(record, download_url="https://files.test/script")), \
             patch.object(g, "fetch_video", side_effect=fetch):
            await self.gateway.deliver(job, g.Progress(), result)
            with patch.object(self.gateway, "send", side_effect=RuntimeError("send failed")):
                with self.assertRaisesRegex(RuntimeError, "send failed"):
                    await self.gateway.deliver(self.store.get(job["id"]), g.Progress(), result, request_id="files")
        self.assertEqual(len(set(directories)), 2)
        self.assertFalse(any(path.exists() for path in directories))

    async def test_original_links_and_native_upload_size_boundary(self):
        for filename, size, inline in [("clip.mp4", 9, True), ("clip.mp4", 10, True),
                                       ("clip.mp4", 11, False), ("black-video.avi", 100468114, False),
                                       ("small.AVI", 9, False)]:
            fid = f"{filename}-{size}"
            record = {"id": fid, "filename": filename, "bytes": size, "status": "active",
                      "scope": {"id": "sid"}, "download_url": "https://files.test/clip?sig=a"}
            job = {"id": "job-" + fid, "root": "om-root", "chat": "chat", "session": "sid"}
            self.store.claim(job)
            calls = len(self.channel.media_requests)
            with patch.object(g, "UPLOAD_LIMIT", 10), patch.object(g, "RUNTIME", Path(self.tmp.name)), \
                 patch.object(g.ma, "Client") as client, patch.object(g, "video_cover", return_value=Path("cover")), \
                 patch.object(g.urllib.request, "urlopen", side_effect=lambda *a, **k: io.BytesIO(b"x" * size)) as fetch:
                client.return_value.request.return_value = record
                result = {"delivery_complete": True, "delivery_files": [{"id": fid, "filename": filename, "bytes": size}]}
                await self.gateway.deliver(job, g.Progress(), result)
                await self.gateway.deliver(self.store.get(job["id"]), g.Progress(), result)
                record["download_url"] = "https://files.test/clip?sig=b"
                await self.gateway.deliver(self.store.get(job["id"]), g.Progress(), result, request_id="files")
                self.assertEqual(len(self.channel.media_requests) - calls, 2 if inline else 0)
                self.assertEqual(fetch.call_count, 2 if inline else 0)
                message = self.channel.sent[-1][1]
                self.assertEqual(set(message), {"post"})
                link = message["post"]["zh_cn"]["content"][0][1]
                self.assertEqual(link, {"tag": "a", "text": "下载原片", "href": record["download_url"]})
                self.assertNotIn("sig=", json.dumps(self.store.get(job["id"])))

    async def test_reporter_updates_one_card_and_flushes_final(self):
        self.store.claim({"id": "job", "chat": "chat", "root": "root"})
        progress, done = g.Progress("需求"), asyncio.Event()
        task = asyncio.create_task(self.gateway.reporter("job", progress, done))
        await asyncio.sleep(0)
        progress.status = "完成"
        done.set()
        await task
        self.assertEqual(len(self.channel.sent), 1)
        self.assertEqual(len(self.channel.updates), 1)
        self.assertIn("完成", json.dumps(self.channel.updates[0][1], ensure_ascii=False))

    async def test_new_queued_turn_owns_status_and_blocks_old_card_controls(self):
        self.store.claim({"id": "old", "chat": "chat", "root": "root", "card": "old-card",
                          "owner": "user", "session": "sid", "card_history": g.Progress("第一轮").snapshot(),
                          "phase": "paused", "text": "第一轮"})
        self.store.claim({"id": "next", "chat": "chat", "root": "root", "phase": "queued", "text": "修改片尾"})
        self.store.claim({"id": "query", "chat": "chat", "root": "root", "phase": "queued", "text": "/status"})
        for action in ("resume", "confirm_stop"):
            with patch.object(self.gateway.runner, "interrupt") as interrupt, patch.object(g.ma, "Client") as client:
                await self.gateway.action("old", "user", "chat", "old-card", action, 0)
                interrupt.assert_not_called()
                client.assert_not_called()
        self.assertEqual(self.scheduled, [])
        self.assertEqual(self.store.get("old")["phase"], "paused")
        await self.gateway.command(self.store.get("query"))
        self.assertIn("修改片尾", self.channel.sent[-1][1]["text"])
        self.assertIn("排队中", self.channel.sent[-1][1]["text"])

    async def test_resume_preserves_ambiguous_submission(self):
        self.store.claim({"id": "work", "chat": "chat", "root": "root",
                          "session": "sid", "phase": "submitting"})
        self.store.claim({"id": "command", "chat": "chat", "root": "root",
                          "text": "/resume"})
        await self.gateway.command(self.store.get("command"))
        self.assertEqual(self.store.get("work")["phase"], "submitting")
        self.assertEqual(self.scheduled, ["work"])

    async def test_card_resume_uses_same_session_once_for_an_unexpected_stop(self):
        self.store.claim({"id": "work", "chat": "chat", "root": "root",
                          "card": "card", "owner": "user", "text": "需求",
                          "session": "sid", "phase": "complete", "producing": True,
                          "result": {"end_turn": False, "stop_reason": "retries_exhausted"}})
        with patch.object(g.ma, "Client") as client, patch.object(self.gateway, "refresh_card"):
            client.return_value.request.return_value = {"status": "idle"}
            await self.gateway.action("work", "other", "chat", "card", "resume", 0)
            await self.gateway.action("work", "user", "chat", "fake-card", "resume", 0)
            client.return_value.request.assert_not_called()
            await self.gateway.action("work", "user", "chat", "card", "resume", 0)
            await self.gateway.action("work", "user", "chat", "card", "resume", 0)
            client.return_value.request.assert_called_once_with("GET", "/sessions/sid", timeout=30)
        job = self.store.get("work")
        self.assertEqual(self.scheduled, ["work"])
        self.assertEqual((job["phase"], job["session"], job["prompt"]), ("ready", "sid", g.RESUME_PROMPT))
        self.assertTrue(job["producing"])

    async def test_card_stop_interrupts_running_session_without_duplicating_request(self):
        self.store.claim({"id": "work", "chat": "chat", "root": "root", "card": "card",
                          "owner": "user", "text": "需求", "session": "sid", "phase": "running"})
        with patch.object(g.ma, "Client") as client, patch.object(self.gateway, "refresh_card"):
            await self.gateway.action("work", "user", "chat", "card", "confirm_stop", 0)
            await self.gateway.action("work", "user", "chat", "card", "confirm_stop", 0)
            client.return_value.request.assert_called_once_with("POST", "/sessions/sid/events",
                {"events": [{"type": "user.interrupt"}]}, timeout=30)
        self.assertEqual(self.store.get("work")["result"]["stop_reason"], "user_interrupt")
        self.assertEqual(g.card_actions(self.store.get("work")), ())


class OriginalDownloadTests(unittest.TestCase):
    def test_download_link_hides_signed_url_and_keeps_refresh_hint(self):
        record = {"filename": "original.mp4", "bytes": 10}
        url = "https://files.test/a?token=example&signature=a%2Bb"
        rows = g.original_download_message(record, url)["post"]["zh_cn"]["content"]
        visible = "".join(node["text"] for row in rows for node in row)
        self.assertIn("original.mp4", visible)
        self.assertIn("/files", visible)
        self.assertNotIn(url, visible)
        self.assertEqual(rows[0][1], {"tag": "a", "text": "下载原片", "href": url})
        with self.assertRaises(RuntimeError):
            g.original_download_message(record, "http://files.test/a")

    def test_metadata_must_match_session_id_and_pinned_filename(self):
        record = {"id": "vid", "status": "active", "scope": {"id": "sid"}, "filename": "clip.mp4", "bytes": 10}
        with patch.object(g.ma, "Client") as client:
            client.return_value.request.return_value = record
            for item, session in [({"id": "other"}, "sid"), ({"id": "vid"}, "other"),
                                  ({"id": "vid", "filename": "other.mp4"}, "sid")]:
                with self.assertRaises(RuntimeError):
                    g.registered_file(session, item)


class FakeMA:
    def __init__(self, pages, streams):
        self.pages, self.streams, self.writes = pages, streams, []

    def request(self, method, path, data=None, **kwargs):
        if method == "POST":
            self.writes.append(data)
            return {"data": []}
        if "/events/stream?" in path:
            return self.streams.pop(0)
        if "/events?" in path:
            return self.pages.pop(0)
        return {"id": "sid", "status": "running", "agent": {"system": "system"}}


@contextmanager
def stream(events=()):
    yield iter([b": ready\n", b"\n"] + [
        line for event in events for line in
        [("data: " + json.dumps(event) + "\n").encode(), b"\n"]])


def event(eid, kind, **fields):
    return dict(id=eid, type=kind, **fields)


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = g.Store(Path(self.tmp.name) / "state.db")
        self.store.claim({"id": "job", "chat": "chat", "root": "root", "phase": "running",
                          "session": "sid", "prompt": "brief", "seen": []})
        self.runner = g.Runner(self.store, 15)

    def tearDown(self):
        self.store.db.close()
        self.tmp.cleanup()

    def test_exhausted_provider_resumes_same_session_once(self):
        failure = {"end_turn": False, "stop_reason": "retries_exhausted"}
        self.store.update("job", phase="turn_ended", result=failure, turn_error="model_request_failed_error",
                          expects_video=False)
        with patch.object(self.runner, "turn", return_value=failure) as turn:
            self.assertEqual(self.runner.run("job", lambda _: None), failure)
        turn.assert_called_once()
        self.assertEqual(self.store.get("job")["session"], "sid")

    def test_provider_recovery_respects_stop(self):
        self.store.update("job", phase="turn_ended", result={"end_turn": False, "stop_reason": "retries_exhausted"},
                          turn_error="model_request_failed_error", stop_requested=True)
        with patch.object(self.runner, "turn") as turn:
            self.assertEqual(self.runner.run("job", lambda _: None)["stop_reason"], "user_interrupt")
        turn.assert_not_called()

    def test_reconnect_replays_history_without_resubmitting(self):
        tool = event("t", "agent.tool_use", name="Bash", input={})
        end = event("end", "session.status_idle", stop_reason={"type": "end_turn"})
        client = FakeMA([{"data": [tool]}, {"data": [end, tool]}],
                        [stream([tool]), stream()])
        emitted = []
        with patch.object(g.ma, "Client", return_value=client), patch.object(g.time, "sleep"):
            result = self.runner.turn("job", "brief", emitted.append)
        self.assertTrue(result["end_turn"])
        self.assertEqual(len([e for e in emitted if e.get("id") == "t"]), 1)
        self.assertFalse(client.writes)
        self.assertEqual(self.store.get("job")["phase"], "turn_ended")

    def test_resume_restores_seen_messages_and_tools_without_reexecuting_actions(self):
        use = event("t", "agent.tool_use", name="Bash", input={"description": "检查素材"})
        result = event("r", "agent.tool_result", tool_use_id="t", is_error=False)
        message = event("m", "agent.message", content=[{"type": "text", "text": "素材检查完毕"}])
        self.store.update("job", seen=["t", "r", "m"])
        end = event("end", "session.status_idle", stop_reason={"type": "end_turn"})
        client = FakeMA([{"data": [end, message, result, use]}], [stream()])
        progress = g.Progress()
        with patch.object(g.ma, "Client", return_value=client), \
             patch.object(g.ma, "action_response") as action:
            finished = self.runner.turn("job", "brief", progress.apply)
        self.assertTrue(finished["end_turn"])
        self.assertEqual(progress.text, "素材检查完毕")
        self.assertEqual(progress.tools["t"]["status"], "完成")
        action.assert_not_called()
        self.assertFalse(client.writes)

    def test_requires_action_uses_studio_production_gate_with_session_context(self):
        tool = event("t", "agent.tool_use", name="GenVideo", input={})
        idle = event("idle", "session.status_idle",
                     stop_reason={"type": "requires_action", "event_ids": ["t"]})
        end = event("end", "session.status_idle", stop_reason={"type": "end_turn"})
        client = FakeMA([{"data": [idle, tool]}], [stream([end])])
        with patch.object(g.ma, "Client", return_value=client), \
             patch.object(g.ma, "save"), patch.object(g, "send_replies") as replies, \
             patch.object(g.ma, "action_response", wraps=g.ma.action_response) as gate:
            result = self.runner.turn("job", "brief", lambda e: None)
        self.assertTrue(result["end_turn"])
        reply = replies.call_args.args[2][0]
        self.assertEqual(reply["tool_use_id"], "t")
        self.assertEqual(reply["result"], "deny")  # No accepted plan.
        gate.assert_called_once_with(tool, None, client, "sid")

    def test_interruption_does_not_restart_production(self):
        interrupt = event("stop", "user.interrupt")
        end = event("end", "session.status_idle", stop_reason={"type": "end_turn"})
        client = FakeMA([{"data": [end, interrupt]}], [stream()])
        with patch.object(g.ma, "Client", return_value=client):
            result = self.runner.turn("job", "brief", lambda e: None)
        self.assertFalse(result["end_turn"])
        self.assertEqual(result["stop_reason"], "user_interrupt")
        self.assertFalse(client.writes)

    def test_interruption_survives_restart_before_idle_arrives(self):
        self.store.update("job", interrupted=True, seen=["stop"])
        interrupt = event("stop", "user.interrupt")
        end = event("end", "session.status_idle", stop_reason={"type": "end_turn"})
        client = FakeMA([{"data": [end, interrupt]}], [stream()])
        with patch.object(g.ma, "Client", return_value=client):
            result = self.runner.turn("job", "brief", lambda e: None)
        self.assertFalse(result["end_turn"])
        self.assertEqual(result["stop_reason"], "user_interrupt")

    def test_resume_reads_saved_attachment_list_without_new_model_turn(self):
        digest = g.ma.digest(b"clip")
        message = declaration("complete", {"clip.avi": digest})
        self.store.update("job", phase="checking", result={"end_turn": True, "last_message": message})
        record = {"id": "v", "filename": "clip.avi", "description": "/mnt/session/outputs/clip.avi",
                  "bytes": 4, "status": "active", "download_url": "https://files.test/clip"}
        with patch.object(g.ma, "output_records", return_value=[record]), \
             patch.object(g.urllib.request, "urlopen", return_value=io.BytesIO(b"clip")), \
             patch.object(self.runner, "turn") as turn:
            result = self.runner.run("job", lambda _: None)
        turn.assert_not_called()
        self.assertEqual(result["delivery_files"][0]["id"], "v")

    def test_user_submission_preserves_text_and_adds_system_contract(self):
        self.store.update("job", phase="ready")
        end = event("end", "session.status_idle", stop_reason={"type": "end_turn"})
        client = FakeMA([{"data": []}], [stream([end])])
        with patch.object(g.ma, "Client", return_value=client):
            self.assertTrue(self.runner.turn("job", "实际用户消息", lambda e: None)["end_turn"])
        user, system = client.writes[0]["events"]
        self.assertEqual(user["content"][0]["text"], "实际用户消息")
        self.assertEqual(system["type"], "system.message")
        self.assertIn("<gateway-result>", system["content"][0]["text"])

    def test_confirmation_write_failure_reuses_saved_reply_on_resume(self):
        tool = event("t", "agent.tool_use", name="GenVideo", input={})
        idle = event("idle", "session.status_idle",
                     stop_reason={"type": "requires_action", "event_ids": ["t"]})
        client = FakeMA([{"data": [idle, tool]}], [stream()])
        with patch.object(g.ma, "Client", return_value=client), patch.object(g.ma, "save"), \
             patch.object(g, "send_replies", side_effect=RuntimeError("write unresolved")) as send:
            with self.assertRaisesRegex(RuntimeError, "write unresolved"):
                self.runner.turn("job", "brief", lambda e: None)
        replies = send.call_args.args[2]
        self.assertNotIn("idle", self.store.get("job")["seen"])
        end = event("end", "session.status_idle", stop_reason={"type": "end_turn"})
        resumed = FakeMA([{"data": [idle, tool]}], [stream([end])])
        with patch.object(g.ma, "Client", return_value=resumed), patch.object(g.ma, "save"), \
             patch.object(g.ma, "action_response") as gate, patch.object(g, "send_replies") as send:
            result = self.runner.turn("job", "brief", lambda e: None)
        gate.assert_not_called()
        send.assert_called_once_with(resumed, "sid", replies)
        self.assertTrue(result["end_turn"])
        self.assertIsNone(self.store.get("job")["pending_action"])

    def test_ambiguous_submission_is_reconciled_without_second_write(self):
        self.store.update("job", phase="ready")
        message = event("user", "user.message", content=[{"type": "text", "text": "brief"}])
        end = event("end", "session.status_idle", stop_reason={"type": "end_turn"})
        client = FakeMA([{"data": []}, {"data": [end, message]}], [stream(), stream()])
        original = client.request
        def ambiguous(method, path, data=None, **kwargs):
            if method == "POST":
                client.writes.append(data)
                raise TimeoutError("reply lost")
            return original(method, path, data, **kwargs)
        client.request = ambiguous
        with patch.object(g.ma, "Client", return_value=client), patch.object(g.time, "sleep"):
            result = self.runner.turn("job", "brief", lambda e: None)
        self.assertTrue(result["end_turn"])
        self.assertEqual(len(client.writes), 1)


if __name__ == "__main__":
    unittest.main()
