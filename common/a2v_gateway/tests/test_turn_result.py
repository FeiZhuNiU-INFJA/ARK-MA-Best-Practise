import hashlib
import io
import json
import unittest
from unittest.mock import Mock, patch

from common.a2v_gateway import turn_result


def digest(data):
    return hashlib.sha256(data).hexdigest()


def reply(status, files):
    return "本轮回复\n<gateway-result>" + json.dumps({"status": status, "files": files}) + "</gateway-result>"


def record(fid, name, data, session="topic"):
    return {"id": fid, "filename": name, "bytes": len(data), "scope": {"id": session},
            "description": "/mnt/session/outputs/" + name, "status": "active"}


class TurnResultTests(unittest.TestCase):
    def test_only_declared_files_in_declared_order_after_registration(self):
        ma = Mock()
        video = record("movie", "final.mp4", b"film")
        boards = record("boards", "boards.pdf", b"boards")
        source = record("source", "source.zip", b"source")
        old = record("wrong", "final.mp4", b"oops")
        foreign = record("foreign", "final.mp4", b"film", "other-topic")
        rows = [foreign, old, source, video]
        ma.output_records.side_effect = [rows, rows + [boards]]
        ma.download_url.side_effect = lambda r: r["id"]
        payloads = {"wrong": b"oops", "movie": b"film", "boards": b"boards"}
        message = reply("complete", [{"name": "boards.pdf", "sha256": digest(b"boards")},
                                     {"name": "final.mp4", "sha256": digest(b"film")}])
        with patch.object(turn_result.time, "sleep") as wait, patch.object(turn_result.urllib.request,
                "urlopen", side_effect=lambda fid, **kwargs: io.BytesIO(payloads[fid])) as fetch:
            result = turn_result.resolve(ma, None, "topic", message)
        self.assertTrue(result["delivery_complete"])
        self.assertEqual([item["id"] for item in result["delivery_files"]], ["boards", "movie"])
        self.assertEqual(fetch.call_count, 3)
        wait.assert_called_once()

    def test_invalid_or_incomplete_declarations_cannot_send_or_continue(self):
        row = {"name": "final.mp4", "sha256": digest(b"film")}
        for text in [reply("continue", [row]), reply("awaiting_input", [row]), reply("unknown", []),
                     reply("complete", [row, row]), reply("complete", [dict(row, name="../final.mp4")]),
                     reply("complete", [dict(row, sha256="abcd")]), reply("continue", []) + " trailing",
                     "做个视频", "怎么把素材剪成视频？"]:
            ma = Mock()
            result = turn_result.resolve(ma, None, "topic", text)
            self.assertEqual(result["turn_status"], "invalid")
            ma.output_records.assert_not_called()

    def test_missing_member_of_declared_set_never_sends_a_partial_delivery(self):
        ma = Mock()
        ma.output_records.return_value = [record("v", "final.mp4", b"film")]
        message = reply("complete", [{"name": "final.mp4", "sha256": digest(b"film")},
                                     {"name": "boards.pdf", "sha256": digest(b"boards")}])
        with patch.object(turn_result.time, "sleep"), patch.object(turn_result.urllib.request,
                "urlopen", return_value=io.BytesIO(b"film")) as fetch:
            result = turn_result.resolve(ma, None, "topic", message)
        fetch.assert_called_once()
        self.assertTrue(result["output_pending"])
        self.assertFalse(result["delivery_complete"])
