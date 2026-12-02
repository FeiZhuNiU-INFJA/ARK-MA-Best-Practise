"""Offline contract tests: no Feishu sends and no paid MA calls."""
import asyncio
from contextlib import contextmanager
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

    def test_session_id_in_live_and_restored_cards(self):
        progress = g.Progress()
        self.assertNotIn("Session ID", self.visible(progress.card({"phase": "queued"})))
        sid = "sesn-20261124081330-yjuxoauub1"
        link = (f"[{sid}](https://console.volcengine.com/ark/region:cn-beijing/"
                f"managed-agents/sessions/{sid}/view)")
        for phase in ("running", "paused", "complete"):
            self.assertIn(link, self.visible(progress.card({"phase": phase, "session": sid})))
        progress.session = sid
        self.assertIn(link, self.visible(progress.card()))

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

    def test_redacts_secrets_and_signed_urls(self):
        with patch.dict(os.environ, {"FEISHU_APP_SECRET": "test-secret"}):
            self.assertEqual(g.clean("test-secret https://example.com/x?token=abc"),
                             "[REDACTED] [SIGNED_URL]")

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

    def test_card_hides_delivery_receipts_in_current_and_previous_messages(self):
        progress = g.Progress()
        digest = "abc12345" * 8
        receipt = ("<display>/mnt/session/outputs/script.md</display>\n"
                   "[导演说明](<display>/mnt/session/outputs/director-breakdown.md</display>)\n"
                   f"文件大小：1,462,017 字节\n视频 SHA-256：<sha256>{digest}</sha256>")
        for index, text in enumerate(["旁白已完成。", "完整解码通过。" + "这是制作说明。" * 60]):
            progress.apply({"type": "agent.message", "id": str(index),
                            "content": [{"type": "text", "text": text + "\n" + receipt}]})
        card = json.dumps(progress.card(), ensure_ascii=False)
        for hidden in ("script.md", "director-breakdown.md", digest, "SHA-256", "1,462,017", "见本话题交付消息"):
            self.assertNotIn(hidden, card)
        for visible in ("旁白已完成", "完整解码通过", "完整回复"):
            self.assertIn(visible, card)
        self.assertIn(digest, progress.text)

    def test_evidence_section_ends_at_the_next_section(self):
        for heading in ("## 核验依据", "**核验依据**", "核验依据："):
            text = ("成片已生成。\n" + heading + "\n- 技术报告 PASS\n"
                    "- 末处理回执：已记录\n\n**已知限制**\n旁白尚未人工核听。")
            self.assertEqual(g.card_message(text), "成片已生成。\n**已知限制**\n旁白尚未人工核听。")
        text = "## 核验依据\n### 工具输出\ntechnical_status=pass\n## 下一步\n请确认配色。"
        self.assertEqual(g.card_message(text), "## 下一步\n请确认配色。")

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

    async def test_resend_reuses_registered_final_after_production_observer_paused(self):
        self.store.claim({"id": "old", "chat": "chat", "root": "root", "text": "检查穿模",
                          "phase": "paused", "session": "sid"})
        job = {"id": "resend", "chat": "chat", "root": "root", "phase": "queued",
               "resources": [], "text": "给我最后一版视频"}
        self.store.claim(job)
        record = {"id": "v2", "filename": "final.mp4", "description": "/mnt/session/outputs/final.mp4",
                  "bytes": 4, "status": "active", "created_at": 2, "scope": {"id": "sid"},
                  "download_url": "https://files.test/final.mp4"}
        records = [dict(record, id="draft", description="/mnt/session/outputs/draft/final.mp4",
                        created_at=3), record, dict(record, id="v1", created_at=1)]
        with patch.object(g.ma, "Client") as client, patch.object(g.ma, "output_records", return_value=records), \
             patch.object(g, "RUNTIME", Path(self.tmp.name)), patch.object(g, "video_cover", return_value=Path("cover")), \
             patch.object(g.urllib.request, "urlopen", return_value=io.BytesIO(b"film")):
            client.return_value.request.return_value = {"status": "idle"}
            prepared = await self.gateway.prepare(job, g.Progress())
            self.assertEqual(prepared["phase"], "ready")
            self.assertNotIn("expects_video", prepared)
            digest = g.ma.digest(b"film")
            prepared["result"] = {"last_message": declaration("complete", {"final.mp4": digest})}
            with patch.object(g.urllib.request, "urlopen", return_value=io.BytesIO(b"film")):
                result = g.turn_outputs(prepared)
            self.assertEqual(result["delivery_files"][0]["id"], "v2")
            client.return_value.request.return_value = record
            await self.gateway.deliver(prepared, g.Progress(), result)
            self.assertEqual(len(self.channel.media_requests), 1)
            self.assertEqual(self.store.get("resend")["sent_media"], ["v2:video"])

    def test_previous_file_requires_same_turn_identity_and_matching_bytes(self):
        digest = g.ma.digest(b"film")
        record = {"id": "previous", "status": "active", "bytes": 4, "filename": "final.mp4",
                  "description": "/mnt/session/outputs/final.mp4", "download_url": "https://files.test/file"}
        job = {"previous_file_ids": ["previous"], "text": "刚才那条再贴一下"}
        for message, reads in [(declaration("complete", {"final.mp4": digest}), 1),
                               (declaration("awaiting_input"), 0), ("正在修改画面", 0)]:
            job.update(session="sid", result={"last_message": message})
            with patch.object(g.turn_result.time, "sleep"), patch.object(g.ma, "Client"), \
                 patch.object(g.ma, "output_records", return_value=[record]), \
                 patch.object(g.urllib.request, "urlopen", return_value=io.BytesIO(b"oops")) as fetch:
                result = g.turn_outputs(job)
            self.assertFalse(result["delivery_complete"])
            self.assertEqual(fetch.call_count, reads)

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

    async def test_new_topic_uses_deployed_agent_environment_and_vault(self):
        deployed = {"agent_id": "agent", "agent_version": 52, "environment_id": "env",
                    "vault_ids": ["vlt"], "model": {"id": "native"}}
        self.gateway.accept(incoming())
        await asyncio.sleep(0)
        job = self.store.get("user-1")
        with patch.object(g.ma, "state", return_value=deployed), \
             patch.object(g.ma, "Client") as client, \
             patch.object(g.ma.tos_download, "tos_client") as storage, \
             patch.dict(os.environ, {"A2V_TTS_VAULT_ID": "", "A2V_TOS_ACCOUNT_ID": "test"}):
            client.return_value.request.side_effect = [{"version": 52, "model": {}, "tools": []}, {"config": {"env": {"A2V_WORK_DIR": "/workspace/tools"},
                "tos": {"bucket": "test", "prefix": "a2v/"}}}, {"id": "session"}]
            updated = await self.gateway.prepare(job, g.Progress())
        self.assertEqual(updated["session"], "session")
        method, path, body = client.return_value.request.call_args.args
        self.assertEqual((method, path), ("POST", "/sessions"))
        self.assertEqual(body["agent"]["id"], "agent")
        self.assertIn(g.document_reader.TOOL, body["agent"]["tools"])
        self.assertEqual(body["environment_id"], "env")
        self.assertNotIn("environment", body)
        mount, = body["resources"]
        self.assertEqual(mount["access"], "read_write")
        storage.return_value.put_object.assert_called_once_with("test", mount["tos_key"] + ".mount", content=b"a2v")
        self.assertEqual(body["vault_ids"], ["vlt"])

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

    async def test_followup_gets_a_new_card_and_status_replies_in_thread(self):
        def run(jid, emit):
            emit({"id": jid, "type": "agent.tool_use", "name": "Read"})
            emit({"type": "agent.tool_result", "tool_use_id": jid})
            emit({"id": "msg-" + jid, "type": "agent.message",
                  "content": [{"type": "text", "text": "已完成 " + jid}]})
            return {"end_turn": True}

        for jid, prompt in (("first", "制作对战短片"), ("next", "接受")):
            self.store.claim({"id": jid, "chat": "chat", "root": "first", "owner": "user",
                              "text": prompt, "session": "sid", "phase": "ready"})
            with patch.object(self.gateway.runner, "run", side_effect=run):
                await self.gateway.handle(jid)
        latest = self.channel.updates[-1][1]
        self.assertIn("接受", latest["header"]["title"]["content"])
        rendered = json.dumps(latest, ensure_ascii=False)
        self.assertIn("工具 1 次", rendered)
        self.assertIn("已完成 next", rendered)
        self.assertNotIn("已完成 first", rendered)
        card = self.store.get("next")["card"]
        self.assertNotEqual(self.store.get("first")["card"], card)
        self.assertEqual(len(self.channel.sent), 2)
        updates = len(self.channel.updates)
        await self.gateway.patch_progress_card("first", card, g.Progress("old"))
        self.store.claim({"id": "status", "chat": "chat", "root": "first", "text": "/status"})
        await self.gateway.command(self.store.get("status"))
        self.assertIn("接受", self.channel.sent[-1][1]["text"])
        self.assertEqual(len(self.channel.updates), updates)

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

    async def test_superseded_card_displays_control_feedback(self):
        for jid in ("old", "new"):
            self.store.claim({"id": jid, "chat": "chat", "root": "root", "card": jid,
                              "owner": "user", "session": jid, "phase": "paused", "text": "需求"})
        with patch.object(self.gateway, "refresh_card") as refresh:
            await self.gateway.action("old", "user", "chat", "old", "resume", 0)
        refresh.assert_awaited_once_with("old")
        self.assertEqual(self.store.get("old")["control_feedback"], "这个话题已有更新的任务。")
        self.assertEqual(self.scheduled, [])

    async def test_legacy_stop_click_refreshes_card_without_interrupt(self):
        self.store.claim({"id": "work", "chat": "chat", "card": "card", "owner": "user"})
        with patch.object(self.gateway, "refresh_card") as refresh, patch.object(self.gateway, "control") as control:
            await self.gateway.action("work", "user", "chat", "card", "stop", 0)
        refresh.assert_awaited_once_with("work")
        control.assert_not_awaited()

    async def test_sdk_card_callback_routes_job_operator_and_epoch(self):
        event = NS(action=NS(value={"a2v_action": "confirm_stop", "job_id": "work", "epoch": 3}),
                   operator=NS(open_id="owner"), chat_id="chat", message_id="card")
        with patch.object(self.gateway, "schedule_action") as schedule:
            self.gateway.accept_action(event)
            await asyncio.sleep(0)
        schedule.assert_called_once_with("work", "owner", "chat", "card", "confirm_stop", 3)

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


class ReceiptDownloadTests(unittest.TestCase):
    def test_separately_labelled_hash_requires_one_displayed_video(self):
        video = "<display>/mnt/session/outputs/final.mp4</display>"
        script = "<display>/mnt/session/outputs/script.md</display>"
        digest = g.ma.digest(b"video")
        label = f"视频 SHA-256：<sha256>{digest}</sha256>"
        from common.a2v_gateway.media_recovery import displayed_video_hashes as parse
        self.assertEqual(parse(video + script + label), {"final.mp4": digest})
        playback = "<display>/mnt/session/outputs/final-feishu.mp4</display>"
        self.assertEqual(parse(video + playback + script + label),
                         {"final.mp4": None, "final-feishu.mp4": None})

    def test_read_video_cannot_use_a_document_digest(self):
        events = {"data": [
            event("reply", "agent.message", content=[{"type": "text", "text":
                "<display>/mnt/session/outputs/final.mp4</display>"
                "<display>/mnt/session/outputs/script.md</display>"
                f"<sha256>{g.ma.digest(b'script')}</sha256>"}]),
            event("result", "agent.tool_result", tool_use_id="read"),
            event("read", "agent.tool_use", name="Read",
                  input={"file_path": "/mnt/session/outputs/final.mp4"}),
        ]}
        client = NS(request=lambda *args, **kwargs: events)
        from common.a2v_gateway.media_recovery import turn_media
        self.assertEqual(turn_media(client, "sid"), (("final.mp4",), {}))

    def test_receipt_download_matches_hash_and_reports_missing_files(self):
        final = b"current"
        receipt = json.dumps({"files": [
            {"name": "final.mp4", "sha256": g.ma.digest(final)},
            {"name": "source.zip", "sha256": g.ma.digest(b"source")},
        ]}).encode()
        payloads = {"receipt": receipt, "old": b"outdate", "new": final}

        def record(file_id, filename):
            return {"id": file_id, "filename": filename, "status": "active",
                    "bytes": len(payloads[file_id]), "scope": {"id": "sid"},
                    "download_url": "https://example.test/" + file_id}

        records = [record("receipt", "delivery.json"), record("old", "final.mp4"),
                   record("new", "final.mp4")]
        client = NS(request=lambda *args: {"data": records})
        with tempfile.TemporaryDirectory() as temp, \
             patch.object(g.ma.urllib.request, "urlopen", side_effect=lambda url, **kw:
                          io.BytesIO(payloads[url.rsplit("/", 1)[-1]])):
            root = Path(temp)
            manifest = g.ma.download(client, "sid", root, delivery_file_id="receipt", allow_partial=True)
            self.assertEqual([item["id"] for item in manifest["files"]], ["receipt", "new"])
            self.assertEqual(manifest["missing_files"], ["source.zip"])
            self.assertEqual((root / "final.mp4").read_bytes(), final)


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

    def test_only_explicit_continue_starts_another_turn(self):
        for status in ("complete", "awaiting_input", "blocked", "continue"):
            self.store.update("job", phase="turn_ended", text="怎么把素材剪成视频？",
                              result={"end_turn": True, "last_message": "请确认配色。"+declaration(status)})
            with patch.object(g.ma, "output_records") as records, patch.object(self.runner, "turn",
                    return_value={"end_turn": True, "last_message": declaration("complete")}) as turn:
                result = self.runner.run("job", lambda _: None)
            records.assert_not_called()
            self.assertEqual(turn.call_count, int(status == "continue"))
            self.assertEqual(result.get("incomplete_reason"), "请确认配色。" if status in ("awaiting_input", "blocked") else None)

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

    def test_requires_action_uses_original_production_gate(self):
        tool = event("t", "agent.tool_use", name="GenVideo", input={})
        idle = event("idle", "session.status_idle",
                     stop_reason={"type": "requires_action", "event_ids": ["t"]})
        end = event("end", "session.status_idle", stop_reason={"type": "end_turn"})
        client = FakeMA([{"data": [idle, tool]}], [stream([end])])
        with patch.object(g.ma, "Client", return_value=client), \
             patch.object(g.ma, "save"), patch.object(g, "send_replies") as replies:
            result = self.runner.turn("job", "brief", lambda e: None)
        self.assertTrue(result["end_turn"])
        reply = replies.call_args.args[2][0]
        self.assertEqual(reply["tool_use_id"], "t")
        self.assertEqual(reply["result"], "deny")  # No accepted plan.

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

    def test_saved_result_repairs_only_missing_metadata_once(self):
        self.store.update("job", phase="checking", result={"end_turn": True, "last_message": "已答复"})
        with patch.object(self.runner, "turn", return_value={"end_turn": True, "last_message": "缺声明"}) as turn:
            result = self.runner.run("job", lambda _: None)
        turn.assert_called_once()
        self.assertIn("仅补齐", turn.call_args.args[1])
        self.assertEqual(result["turn_status"], "invalid")

    def test_confirmation_write_failure_retains_idle_for_resume(self):
        tool = event("t", "agent.tool_use", name="GenVideo", input={})
        idle = event("idle", "session.status_idle",
                     stop_reason={"type": "requires_action", "event_ids": ["t"]})
        client = FakeMA([{"data": [idle, tool]}], [stream()])
        with patch.object(g.ma, "Client", return_value=client), patch.object(g.ma, "save"), \
             patch.object(g, "send_replies", side_effect=RuntimeError("write unresolved")):
            with self.assertRaisesRegex(RuntimeError, "write unresolved"):
                self.runner.turn("job", "brief", lambda e: None)
        self.assertNotIn("idle", self.store.get("job")["seen"])
        saved = self.store.get("job")["pending_action"]
        self.assertEqual(saved["idle_id"], "idle")
        end = event("end", "session.status_idle", stop_reason={"type": "end_turn"})
        resumed = FakeMA([{"data": [idle, tool]}], [stream([end])])
        with patch.object(g.ma, "Client", return_value=resumed), patch.object(g.ma, "save"), \
             patch.object(g.ma, "action_response") as gate, patch.object(g, "send_replies") as send:
            result = self.runner.turn("job", "brief", lambda e: None)
        gate.assert_not_called()
        send.assert_called_once_with(resumed, "sid", saved["replies"])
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
