import hashlib
import importlib.util
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import zipfile
from email.parser import BytesParser
from email.policy import default

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parents[1]))
sys.path.insert(0, str(ROOT / "scripts"))
from ma import Client, load, skill_files, skill_fingerprint
from production_gate import user_budget_approval

spec = importlib.util.spec_from_file_location("studio", ROOT / "skills/film-production/scripts/studio.py")
studio = importlib.util.module_from_spec(spec)
spec.loader.exec_module(studio)


class SandboxProductionTests(unittest.TestCase):
    def test_sandbox_plan_uses_project_budget_without_session_lookup(self):
        from copy import deepcopy
        with TemporaryDirectory() as directory:
            client = studio.SandboxClient(Path(directory))
            manifest = {"workflow_version": 2, "presentation_version": 1, "revision": 1}
            with patch("production_gate.plan_issues", return_value=[]), patch(
                "strategy_review.review_strategy", return_value={"accepted": True}
            ), patch.object(client, "request", side_effect=AssertionError("unexpected network request")):
                result, ok = studio.execute(client, None, "submit_production_plan", {
                    "manifest": manifest, "expected_revision": 0, "budget_caps": {"max_video_calls": 1}})
                self.assertTrue(ok, result)
                saved = load(client.ledger / "plan.json")
                self.assertEqual(saved["_controller_budget_approval"]["caps"], {"max_video_calls": 1})
                updated = deepcopy(saved)
                updated.update(revision=2)
                result, ok = studio.execute(client, None, "submit_production_plan", {
                    "manifest": updated, "expected_revision": 1})
                self.assertTrue(ok, result)
                revised = load(client.ledger / "plan.json")
                self.assertNotIn("budget", revised)
                self.assertEqual(revised["_controller_budget_approval"], saved["_controller_budget_approval"])

    def test_strategy_review_sends_cast_sample_and_invalidates_cache_when_recast(self):
        from strategy_review import review_strategy
        with TemporaryDirectory() as directory:
            project = Path(directory)
            client = studio.SandboxClient(project)
            sample = project / "boy.mp3"
            asset = {"id": "boy-test", "path": sample.name}
            plan = {"brief": {}, "shots": [], "assets": [asset], "presentation": {
                "narration": {"voice_cast": [{"role": "小宇", "target": "男童", "sample_asset_id": "boy-test"}]},
                "renderer": {"backend": "other"}}}
            response = {"status": "completed", "output": [{"content": [
                {"type": "output_text", "text": '{"accepted":true,"issues":[],"observations":[]}'}]}]}
            with patch("studio_runtime.PRIVATE", project), patch.object(client, "request", return_value=response) as request:
                for waveform, encoded in [(b"one", "b25l"), (b"two", "dHdv")]:
                    sample.write_bytes(waveform)
                    asset["sha256"] = hashlib.sha256(waveform).hexdigest()
                    review_strategy(client, "session", plan)
                    contents = request.call_args_list[-2].args[2]["input"][0]["content"]
                    self.assertNotIn("小宇", str(contents))
                    self.assertNotIn("男童", str(contents))
                    self.assertEqual(contents[-1], {"type": "input_audio", "audio_url": "data:audio/mpeg;base64," + encoded})
                    review_strategy(client, "session", plan)
                self.assertEqual(request.call_count, 4)

    def test_session_budget_is_read_from_user_event(self):
        class EventSource:
            def request(self, method, path, **kwargs):
                return {"data": [
                    {"type": "agent.message", "content": [{"type": "text", "text": "授权总预算：视频=5"}]},
                    {"type": "user.message", "id": "user-1",
                     "content": [{"type": "text", "text": "授权总预算：视频=1"}]},
                ]}
        approval = user_budget_approval(EventSource(), "sesn-test", None)
        self.assertEqual(approval["caps"], {"max_video_calls": 1})

    def test_packaged_skill_has_shared_provider_and_reviewer_modules(self):
        skill = ROOT / "skills/film-production"
        files = dict(skill_files(skill))
        self.assertEqual(files[Path("scripts/production_gate.py")], skill / "scripts/production_gate.py")
        self.assertEqual(files[Path("config/reviewer.json")], skill / "config/reviewer.json")
        self.assertIn(Path("scripts/studio.py"), files)
        self.assertIn(Path("scripts/studio_runtime.py"), files)
        self.assertNotIn(Path("scripts/ma.py"), files)
        self.assertTrue(all(path.is_relative_to(skill) for path in files.values()))

    def test_uploaded_zip_runs_without_the_local_controller(self):
        skill = ROOT / "skills/film-production"
        client = object.__new__(Client)
        with patch.object(client, "request", return_value={"id": "skill-test"}) as request:
            client.upload_skill(skill)
        kwargs = request.call_args.kwargs
        message = BytesParser(policy=default).parsebytes(
            ("Content-Type: " + kwargs["content_type"] + "\r\n\r\n").encode() + kwargs["raw"])
        archive_bytes = next(message.iter_parts()).get_payload(decode=True)
        with TemporaryDirectory() as temp:
            root = Path(temp)
            with zipfile.ZipFile(BytesIO(archive_bytes)) as archive:
                expected = {str(Path(skill.name) / relative) for relative, _ in skill_files(skill)}
                self.assertEqual(set(archive.namelist()), expected)
                archive.extractall(root)
            extracted = root / skill.name
            project = root / "project"
            project.mkdir()
            env = dict(os.environ, A2V_PROJECT_ROOT=str(project), A2V_PRIVATE_DIR=str(project / ".studio"))
            env.pop("PYTHONPATH", None)
            probe = (
                "import sys; from pathlib import Path; "
                "sys.path.insert(0, sys.argv[1]); "
                "import studio, seed_media, seed_media_request, speech_tool, strategy_review, "
                "media_review, review_reference_consistency, seed_audio; "
                "from studio_runtime import REVIEWER_CONFIG, load; "
                "assert 'ma' not in sys.modules; "
                "assert load(REVIEWER_CONFIG)['model']; "
                "assert all(Path(m.__file__).is_relative_to(Path(sys.argv[1])) "
                "for m in (studio, seed_media, speech_tool, media_review)); "
                "print('isolated imports passed')"
            )
            result = subprocess.run([sys.executable, "-I", "-c", probe, str(extracted / "scripts")],
                                    cwd=root, env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            # Exercise the actual extracted CLI using project-local, hash-bound evidence.
            payload = b"test final media"
            (project / "final.mp4").write_bytes(payload)
            digest = hashlib.sha256(payload).hexdigest()
            ledger = project / ".studio"
            ledger.mkdir()
            (ledger / "plan.json").write_text(json.dumps({
                "revision": 1, "_controller_edit": {"revision": 1},
                "_controller_media_reviews": {digest: {"coverage_complete": True, "chunks": []}},
            }))
            call = project / "call.json"
            call.write_text(json.dumps({"basename": "final.mp4", "sha256": digest}))
            result = subprocess.run(
                [sys.executable, str(extracted / "scripts/studio.py"), "--project", str(project),
                 "export_evidence", str(call)],
                cwd=root, env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertEqual(json.loads(result.stdout)["edit_commit"]["revision"], 1)

    def test_fingerprint_tracks_nested_files_and_skips_python_cache(self):
        with TemporaryDirectory() as temp:
            skill = Path(temp) / "film-production"
            (skill / "scripts").mkdir(parents=True)
            module = skill / "scripts/tool.py"
            module.write_text("first")
            initial = skill_fingerprint(skill)
            cache = skill / "scripts/__pycache__"
            cache.mkdir()
            (cache / "tool.pyc").write_bytes(b"cache")
            self.assertEqual(skill_fingerprint(skill), initial)
            module.write_text("second")
            self.assertNotEqual(skill_fingerprint(skill), initial)

    def test_local_results_and_recovery_never_use_files_api(self):
        with TemporaryDirectory() as temp:
            project = Path(temp)
            client = studio.SandboxClient(project)
            cache = client.ledger / "provider-cache"
            cache.mkdir(parents=True)
            payload = b"provider media"
            (cache / "clip.mp4").write_bytes(payload)
            digest = hashlib.sha256(payload).hexdigest()
            receipt = {"files": [{"basename": "clip.mp4", "sha256": digest, "bytes": len(payload)}]}
            (cache / "seed-receipt.json").write_text(json.dumps(receipt))
            with patch.object(client, "request", side_effect=AssertionError("Unexpected HTTP")):
                client.publish_seed(cache, {"output_path": "assets/clip.mp4"}, receipt)
                client.publish_seed(cache, {"output_path": "assets/clip.mp4"}, receipt)
                path = client.artifact_path("clip.mp4", digest)
                self.assertEqual(path.read_bytes(), payload)
                self.assertEqual(load(project / "assets/clip.mp4.seed/seed-receipt.json"), receipt)
                path.write_bytes(b"wrong")
                with self.assertRaisesRegex(ValueError, "目标路径"):
                    client.publish_seed(cache, {"output_path": "assets/clip.mp4"}, receipt)
                with self.assertRaisesRegex(ValueError, "SHA-256"):
                    client.artifact_path("clip.mp4", digest)

if __name__ == "__main__":
    unittest.main()
