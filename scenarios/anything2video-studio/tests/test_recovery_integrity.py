"""Exercise stale inputs, paid retries, receipt versions and false release cases."""
import base64
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from test_production import ROOT, module, plan
from production_gate import action_response
from ma import download
from session_artifacts import read_artifact
from verify_run import verify
from PIL import Image


class RecoveryTests(unittest.TestCase):
    def test_artifact_read_waits_for_registered_revision_and_still_pins_hash(self):
        old = {"id": "old", "filename": "request.json", "status": "active",
               "download_url": "https://mock/old"}
        current = dict(old, id="current", download_url="https://mock/current")
        objects = {"https://mock/old": b"old", "https://mock/current": b"current"}
        with patch("studio_runtime.output_records", side_effect=[[old], [old], [old, current]]), \
             patch("session_artifacts.time.sleep"), \
             patch("session_artifacts.urllib.request.urlopen",
                   side_effect=lambda url, **_: io.BytesIO(objects[url])) as fetch:
            result = read_artifact(None, "s", "request.json", hashlib.sha256(b"current").hexdigest())
        self.assertEqual(result, b"current")
        self.assertEqual(fetch.call_count, 2)

    def test_begin_detects_input_changes_without_explicit_configure(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); (root/"input").write_text("before")
            ledger = module("jobs").Ledger(root/"jobs.json")
            specs = [{"id": "shot", "inputs": ["input"], "output": "shot.mp4"}]
            ledger.configure(specs); ledger.begin("shot"); (root/"shot.mp4").write_bytes(b"output")
            ledger.update("shot", "succeeded"); (root/"input").write_text("after")
            with self.assertRaises(ValueError): ledger.begin("shot")

    def test_retry_clears_previous_provider_id(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); ledger = module("jobs").Ledger(root/"jobs.json")
            ledger.configure([{"id": "shot", "inputs": [], "output": "shot.mp4"}]); ledger.begin("shot")
            ledger.update("shot", "queued", "old-task"); ledger.update("shot", "failed", reason="Provider confirmed failure")
            ledger.begin("shot")
            with self.assertRaises(ValueError): ledger.update("shot", "queued")
            ledger.update("shot", "queued", "new-task")
            self.assertEqual(json.loads((root/"jobs.json").read_text())["jobs"]["shot"]["task_id"], "new-task")

    def test_retired_job_can_be_reintroduced(self):
        with tempfile.TemporaryDirectory() as temp:
            ledger = module("jobs").Ledger(Path(temp)/"jobs.json")
            specs = [{"id": "shot", "inputs": [], "output": "shot.mp4"}]
            ledger.configure(specs); ledger.configure([]); ledger.configure(specs)
            self.assertEqual(ledger.begin("shot")["action"], "submit")

    def test_reference_hash_change_invalidates_review(self):
        current = plan(); current["assets"][0]["sha256"] = "c" * 64; current["accepted_asset_review"] = {"accepted": True}
        revised = copy.deepcopy(current); revised["revision"] = 2; revised["assets"][0]["sha256"] = "d" * 64
        _, accepted = action_response({"type": "agent.custom_tool_use", "name": "submit_production_plan", "id": "plan2", "input": {"manifest": revised, "expected_revision": 1}}, current)
        self.assertFalse(accepted.get("accepted_asset_review"))

    def test_unrelated_image_review_is_rejected(self):
        reply, _ = action_response({"type": "agent.custom_tool_use", "name": "submit_asset_review", "id": "review", "input": {
            "review": {"accepted": True, "identity_asset_ids": ["subject"], "observations": ["Looks fine"], "inspected_paths": ["unrelated.png"]}}}, plan())
        self.assertTrue(reply["is_error"])

    def test_images_require_planned_job_with_multiple_attempts(self):
        current = plan(); event = {"type": "agent.tool_use", "id": "image1", "name": "GenImage", "input": {"output_path": "assets/image.png"}}
        self.assertEqual(action_response(event, current)[0]["result"], "deny")
        current["generation_jobs"].append({"id": "image", "kind": "image", "output_paths": ["assets/image.png"]})
        self.assertEqual(action_response(event, current)[0]["result"], "allow")
        event["id"] = "image2"; self.assertEqual(action_response(event, current)[0]["result"], "allow")
        event["id"] = "image3"; self.assertEqual(action_response(event, current)[0]["result"], "allow")

    def test_download_selects_receipt_version_and_replaces_old_canonical(self):
        receipt = json.dumps({"files": [{"basename": "final.mp4", "sha256": hashlib.sha256(b"new").hexdigest()}]}).encode()
        data = {"https://mock/receipt": receipt, "https://mock/old": b"old", "https://mock/new": b"new"}
        records = [{"id": "receipt", "filename": "delivery.json", "download_url": "https://mock/receipt", "bytes": len(receipt), "status": "active"},
                   {"id": "old", "filename": "final.mp4", "download_url": "https://mock/old", "bytes": 3, "status": "active"},
                   {"id": "new", "filename": "final.mp4", "download_url": "https://mock/new", "bytes": 3, "status": "active"}]
        class FakeClient:
            def request(self, *args, **kwargs): return {"data": records, "has_more": False}
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); (root/"final.mp4").write_bytes(b"old")
            with patch("urllib.request.urlopen", side_effect=lambda url, **kwargs: io.BytesIO(data[url])):
                download(FakeClient(), "session", root)
            self.assertEqual((root/"final.mp4").read_bytes(), b"new")
            self.assertTrue(list((root/".history").glob("*-final.mp4")))

    def test_pinned_partial_delivery_relays_available_files(self):
        digest = hashlib.sha256(b"video").hexdigest()
        receipt = json.dumps({"status": "partial", "release_ready": False,
                              "files": [{"basename": "final.mp4", "sha256": digest},
                                        {"basename": "source.zip", "sha256": digest}]}).encode()
        payloads = {"https://mock/newer": b"{}", "https://mock/pinned": receipt,
                    "https://mock/video": b"video"}
        records = [{"id": file_id, "filename": name, "status": "active",
                    "download_url": "https://mock/" + file_id, "bytes": len(payloads["https://mock/" + file_id])}
                   for file_id, name in (("newer", "delivery.json"), ("pinned", "delivery.json"), ("video", "final.mp4"))]

        class FakeClient:
            def request(self, *args, **kwargs):
                return {"data": records}

        with tempfile.TemporaryDirectory() as temp, \
             patch("urllib.request.urlopen", side_effect=lambda url, **kwargs: io.BytesIO(payloads[url])):
            root = Path(temp)
            download(FakeClient(), "session", root, delivery_file_id="pinned", allow_partial=True)
            self.assertEqual((root/"delivery.json").read_bytes(), receipt)
            self.assertEqual((root/"final.mp4").read_bytes(), b"video")
            manifest = json.loads((root/"download-manifest.json").read_text())
            self.assertEqual({item["id"] for item in manifest["files"]}, {"pinned", "video"})


class IndependentReleaseTests(unittest.TestCase):
    def test_audio_intent_allows_no_track_and_digital_silence(self):
        meter = module("measure")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); binary = os.environ["FFMPEG_BINARY"]
            base = {"canvas": {"width": 320, "height": 180}, "fps": 24, "total_frames": 24,
                    "shots": [{"start_frame": 0, "end_frame": 24}], "audio": {"mode": "silent"}}
            for name, audio_filter in [("absent", None), ("zero", "anullsrc=r=48000:cl=stereo"), ("tone", "sine=frequency=440:sample_rate=48000")]:
                command = [binary, "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=red:size=320x180:rate=24"]
                if audio_filter: command += ["-f", "lavfi", "-i", audio_filter, "-c:a", "aac"]
                command += ["-t", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(root/(name+".mp4"))]
                subprocess.run(command, check=True, capture_output=True)
                report = meter.measure(root/(name+".mp4"), base)
                self.assertEqual(report["technical_pass"], name != "tone", report)
            base["audio"]["mode"] = "required"
            self.assertFalse(meter.measure(root/"absent.mp4", base)["technical_pass"])

    def test_media_review_caches_actual_bytes_and_requirement_scope(self):
        import media_review
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); video = root/"final.mp4"
            subprocess.run([os.environ["FFMPEG_BINARY"], "-y", "-v", "error", "-f", "lavfi", "-i",
                "color=c=red:size=320x180:rate=24", "-t", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(video)], check=True, capture_output=True)
            class FakeClient:
                calls = 0
                def request(self, method, path, data, **kwargs):
                    self.calls += 1
                    assert path == "/responses" and data["input"][0]["content"][0]["type"] == "input_video"
                    images = [item["image_url"] for item in data["input"][0]["content"] if item["type"] == "input_image"]
                    self.opening_images = images
                    findings = {"checks": [{"requirement": "Silent", "passed": True, "evidence": "Test fixture"}],
                        "scores": {"story": 4}, "observations": [{"time_seconds": 0, "finding": "Known red fixture"}], "defects": []}
                    return {"status": "completed", "id": "test-only", "model": "test-only",
                        "output": [{"content": [{"type": "output_text", "text": json.dumps(findings)}]}]}
            client = FakeClient()
            with patch.object(media_review, "PRIVATE", root/"private"):
                a = media_review.review_file(video, ["Silent"], client)
                b = media_review.review_file(video, ["Silent"], client)
                self.assertEqual(a["reviewed_sha256"], b["reviewed_sha256"]); self.assertEqual(client.calls, 1)
                media_review.review_file(video, ["Silent", "Red"], client); self.assertEqual(client.calls, 2)
                self.assertEqual(client.opening_images, [])
                direction = {"objective": "Establish the red field", "shots": []}
                media_review.review_file(video, ["Silent"], client, direction=direction)
                self.assertEqual(len(client.opening_images), 1)
                prefix, payload = client.opening_images[0].split(",", 1)
                self.assertEqual(prefix, "data:image/jpeg;base64")
                with Image.open(io.BytesIO(base64.b64decode(payload))) as opening:
                    self.assertEqual(opening.size, (320, 180))
                    red, green, blue = opening.convert("RGB").getpixel((160, 90))
                    self.assertGreater(red, max(green, blue) + 150)

    def test_independent_verifier_accepts_real_package_then_rejects_forged_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); binary = os.environ.get("FFMPEG_BINARY", "ffmpeg")
            result = subprocess.run([binary, "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=24",
                "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000", "-t", "3", "-af", "loudnorm=I=-15:TP=-1:LRA=9",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(root/"final.mp4")], capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            manifest = plan()
            subject = manifest["assets"][0]
            Image.new("RGB", (32, 32), "white").save(root/"subject.png")
            subject["sha256"] = hashlib.sha256((root/"subject.png").read_bytes()).hexdigest()
            manifest["accepted_asset_review"]["keyframe_checks"][0]["sha256"] = subject["sha256"]
            clip = manifest["assets"][1]
            clip["sha256"] = hashlib.sha256((root/"final.mp4").read_bytes()).hexdigest()
            manifest["shots"][0]["candidates"][0]["review"]["reviewed_sha256"] = clip["sha256"]
            edit = {"canvas": manifest["canvas"], "fps": 24, "shots": [{
                "shot_id": "shot", "asset_id": clip["id"], "sha256": clip["sha256"],
                "path": clip["path"], "frames": 72}], "audio": {"path": clip["path"]}}
            manifest["edit_commit"] = {"revision": 1, "edit_sha256":
                hashlib.sha256(json.dumps(edit, sort_keys=True).encode()).hexdigest()}
            (root/"manifest.json").write_text(json.dumps(manifest))
            (root/"verification.json").write_text(json.dumps({"technical_pass": True}))
            Image.new("RGB", (320,180), "white").save(root/"storyboard.png")
            Image.new("RGB", (320,180), "white").save(root/"contact-sheet.jpg")
            review = {"reviewed_file": "final.mp4", "reviewed_sha256": hashlib.sha256((root/"final.mp4").read_bytes()).hexdigest(),
                "review_method": "Test fixture inspection", "dimensions": {name: {"score": 4, "observations": [{"time_seconds": 1, "finding": "Known moving test source"}]}
                    for name in ("story", "identity", "space", "time", "rhythm", "audiovisual")},
                "task_checks": [{"requirement": "Movement", "passed": True, "evidence": "Test source changes over time"}],
                "mandatory_requirements_pass": True, "unresolved": []}
            (root/"quality-review.json").write_text(json.dumps(review))
            with zipfile.ZipFile(root/"source.zip", "w") as archive:
                archive.writestr("manifest.json", json.dumps(manifest)); archive.write(root/"final.mp4", clip["path"])
                archive.write(root/"subject.png", subject["path"])
                archive.write(ROOT/"skills/film-production/scripts/compose.py", "scripts/compose.py")
                archive.writestr("edit.json", json.dumps(edit))
                archive.writestr("README.md", "Install Pillow and FFmpeg; run python3 scripts/compose.py edit.json replay.mp4")
            required = ["final.mp4", "manifest.json", "verification.json", "quality-review.json", "storyboard.png", "contact-sheet.jpg", "source.zip"]
            def receipt(names=required, status="complete", ready=True):
                (root/"delivery.json").write_text(json.dumps({"status": status, "release_ready": ready, "files": [
                    {"basename": name, "sha256": hashlib.sha256((root/name).read_bytes()).hexdigest()} for name in names]}))
            receipt(); good = verify(root); self.assertTrue(good["release_ready"], good)
            # Give every forged artifact a fresh valid hash so hashes cannot mask missing checks.
            (root/"storyboard.png").write_text("This is not a PNG")
            (root/"contact-sheet.jpg").write_text("This is not a JPEG")
            (root/"verification.json").write_text(json.dumps({"technical_pass": False}))
            with zipfile.ZipFile(root/"source.zip", "w") as archive: archive.writestr("README.md", "No usable source")
            for dimension in review["dimensions"].values(): dimension["observations"][0]["time_seconds"] = 999
            (root/"quality-review.json").write_text(json.dumps(review)); receipt(status="partial", ready=False)
            bad = verify(root)
            self.assertFalse(bad["release_ready"])
            for key in ("valid_image:storyboard.png", "valid_image:contact-sheet.jpg", "cloud_technical_pass", "source_zip_replayable_contents", "delivery_complete"):
                self.assertFalse(bad["checks"][key], key)
            self.assertFalse(bad["creative_contract_pass"])
            receipt(names=["final.mp4"]); self.assertFalse(verify(root)["checks"]["delivery_covers_required_files"])


if __name__ == "__main__":
    unittest.main()
