import io
import json
import os
from pathlib import Path
import tempfile
import unittest
import urllib.error
from unittest.mock import Mock, patch

from common.a2v_gateway import document_reader, feishu_docs, sandbox_document


class DocumentReaderTests(unittest.TestCase):
    def test_original_link_is_bound_to_kind_tenant_and_id(self):
        link = "https://tenant.feishu.cn/wiki/Node42"
        text = "根据 " + link + "?from=share 制作"
        self.assertEqual(feishu_docs.requested_document(text, link + "?from=share"), (link, True))
        for other in (link.replace("tenant", "someone"), link.replace("wiki", "docx"),
                      link + "Other", "https://open.feishu.cn/open-apis/authen/v1/user_info"):
            with self.assertRaises(ValueError):
                feishu_docs.requested_document(text, other)

    def test_same_wiki_document_uses_only_current_readers_identity(self):
        requests = []
        def open_request(req, timeout):
            requests.append((req.full_url, req.get_header("Authorization")))
            if req.get_header("Authorization") == "Bearer user-b":
                raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", None, None)
            if "/wiki/" in req.full_url:
                data = {"node": {"obj_type": "docx", "obj_token": "Document42"}}
            else:
                data = {"content": "发送者 A 可读的内容"}
            return io.BytesIO(json.dumps({"code": 0, "data": data}).encode())
        link = "https://tenant.feishu.cn/wiki/Node42"
        with patch.object(sandbox_document.urllib.request, "build_opener") as opener:
            opener.return_value.open.side_effect = open_request
            with patch.dict(os.environ, FEISHU_READER_TOKEN="user-a"):
                self.assertEqual(sandbox_document.read_document(link), "发送者 A 可读的内容")
            with patch.dict(os.environ, FEISHU_READER_TOKEN="user-b"), self.assertRaises(urllib.error.HTTPError):
                sandbox_document.read_document(link)
        self.assertEqual(requests, [
            ("https://open.feishu.cn/open-apis/wiki/v2/spaces/get_node?token=Node42", "Bearer user-a"),
            ("https://open.feishu.cn/open-apis/docx/v1/documents/Document42/raw_content", "Bearer user-a"),
            ("https://open.feishu.cn/open-apis/wiki/v2/spaces/get_node?token=Node42", "Bearer user-b")])

    def test_orphan_cleanup_revokes_credential_before_deleting_session_and_vault(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "job.json"
            document_reader.save(path, {"vault": "v", "credential": "c", "session": "s",
                                        "bucket": "b", "prefix": "test/"})
            client, storage = Mock(), Mock()
            document_reader.cleanup(client, storage, path)
            self.assertEqual([call.args for call in client.request.call_args_list],
                             [("DELETE", "/vaults/v/credentials/c"), ("DELETE", "/sessions/s"),
                              ("DELETE", "/vaults/v")])
            self.assertEqual(storage.delete_object.call_count, 3)
            self.assertFalse(path.exists())
