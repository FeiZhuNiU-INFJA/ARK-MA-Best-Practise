"""验证 Seed 工具的参数映射、预算和恢复。"""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import _bootstrap
import studio_runtime
from production_gate import action_response
from seed_media_request import build_request


class RequestTests(unittest.TestCase):
    def test_seed3d_defaults_to_glb_and_preserves_existing_formats(self):
        request = {"kind": "mesh", "mode": "reconstruct", "output_path": "assets/mesh.zip"}
        refs = [("reference_image", "https://example.com/image.png")]
        _, payload = build_request(request, refs)
        self.assertEqual(payload["content"][0]["text"], "--subdivisionlevel medium --fileformat glb")
        for legacy_format in ("obj", "usd", "usdz"):
            legacy = dict(request, options={"file_format": legacy_format})
            with self.assertRaisesRegex(ValueError, "file_format=glb"):
                build_request(legacy, refs)
            _, payload = build_request(legacy, refs, existing_task=True)
            self.assertTrue(payload["content"][0]["text"].endswith("--fileformat " + legacy_format))



class FakeArk:
    def __init__(self):
        self.calls = []
        self.post_error = None

    @staticmethod
    def clean(value):
        return value if isinstance(value, str) else json.dumps(value)

    def request(self, method, path, data=None, **kwargs):
        self.calls.append((method, path, data))
        if method == "POST" and path == "/contents/generations/tasks":
            if self.post_error:
                raise self.post_error
            return {"id": "mesh-1"}
        if method == "GET" and path.endswith("/mesh-1"):
            return {"status": "succeeded", "content": {"file_url": "https://example.com/mesh.zip"}}
        if method == "POST" and path.endswith("/resources"):
            return {}
        raise AssertionError((method, path))

    @staticmethod
    def upload_asset(path):
        with zipfile.ZipFile(path) as archive:
            assert {"mesh.zip", "seed-receipt.json"} == set(archive.namelist())
        return {"type": "file", "file_id": "bundle", "mount_path": "bundle.zip"}


class ControllerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.request = {"kind": "mesh", "mode": "reconstruct", "output_path": "assets/mesh.zip",
                        "references": [{"asset_id": "front", "role": "reference_image"}],
                        "options": {"file_format": "glb", "subdivision_level": "low"}}
        self.plan = {"workflow_version": 2, "revision": 1,
                     "_controller_budget_approval": {"caps": {"max_mesh_calls": 1}},
                     "assets": [{"id": "front", "path": "assets/front.png", "sha256": "a"*64}],
                     "generation_jobs": [{"id": "mesh", "kind": "mesh", "keyframe_asset_ids": ["front"],
                                          "output_paths": ["assets/mesh.zip", "assets/retry.zip"]}],
                     "accepted_asset_review": {"inspected_paths": ["assets/front.png"],
                                               "keyframe_checks": [{"asset_id": "front", "sha256": "a"*64,
                                                                    "passed": True, "evidence": "实际正面"}]}}
        for item in (patch.object(studio_runtime, "PRIVATE", Path(temp.name)),
                     patch("session_artifacts.read_json", return_value=self.request),
                     patch("seed_media._references", return_value=[("reference_image", "https://example.com/front.png")])):
            item.start()
            self.addCleanup(item.stop)
        self.client = FakeArk()

    def call(self, name, data):
        event = {"type": "agent.custom_tool_use", "id": "event", "name": name, "input": data}
        result, _ = action_response(event, self.plan, self.client, "session")
        return json.loads(result["content"][0]["text"])

    def submit(self):
        return self.call("submit_seed_media", {"basename": "seed.json", "expected_revision": 1,
                         "sha256": hashlib.sha256(json.dumps(self.request).encode()).hexdigest()})

    def test_image_and_video_use_native_tools(self):
        for kind, tool in (("image", "GenImage"), ("video", "GenVideo")):
            with self.subTest(kind=kind):
                self.request["kind"] = kind
                self.assertIn(tool, self.submit()["message"])
                self.assertEqual(self.client.calls, [])

    def test_review_and_mesh_budget(self):
        review = self.plan.pop("accepted_asset_review")
        self.assertIn("review", self.submit()["message"])
        self.assertEqual(self.client.calls, [])
        self.plan["accepted_asset_review"] = review
        self.assertEqual(self.submit()["status"], "submitted")
        self.assertEqual(self.client.calls[0][2]["content"][0]["text"], "--subdivisionlevel low --fileformat glb")
        self.request["output_path"] = "assets/retry.zip"
        self.assertIn("Aggregate mesh budget exhausted", self.submit()["message"])
        self.assertEqual(len(self.client.calls), 1)

    def test_bundle_and_replay_without_duplicate_generation(self):
        self.assertEqual(self.submit()["status"], "submitted")

        def mesh_download(url, path, limit):
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("model.glb", b"fixture")

        with patch("seed_media._download", mesh_download):
            result = self.call("seed_media_status", {"output_path": self.request["output_path"]})
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["bundle_mount_path"], "/mnt/session/uploads/bundle.zip")
        self.assertEqual(self.submit()["status"], "completed")
        self.assertEqual(sum(path == "/contents/generations/tasks" for _, path, _ in self.client.calls), 1)

    def test_ambiguous_submission_is_not_retried(self):
        self.client.post_error = TimeoutError("write result lost")
        self.assertEqual(self.submit()["status"], "error")
        self.assertEqual(self.submit()["status"], "submission_unknown")
        self.assertEqual(len(self.client.calls), 1)
