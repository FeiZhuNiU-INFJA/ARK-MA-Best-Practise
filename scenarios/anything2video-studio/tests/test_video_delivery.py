"""Exercise the video-only contract without cloud calls or Feishu sends."""
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import feishu_gateway
from verify_outputs import ffmpeg_path
import video_delivery as v


class VideoDeliveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as directory:
            clip = Path(directory) / "fixture.mp4"
            subprocess.run([ffmpeg_path(), "-v", "error", "-f", "lavfi", "-i",
                            "color=blue:s=160x90:r=24", "-t", "1", "-c:v", "libx264",
                            "-pix_fmt", "yuv420p", str(clip)], check=True)
            cls.clip = clip.read_bytes()

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.record = {"id": "current", "filename": "final.mp4", "status": "active",
                       "scope": {"id": "session"}, "bytes": len(self.clip),
                       "download_url": "https://files.example.test/clip"}
        self.plan_path = self.directory / "logs/session.plan.json"
        for mock in (
            patch.object(v.ma, "PRIVATE", self.directory),
            patch.object(v.ma, "output_records", return_value=[self.record]),
            patch.object(v.urllib.request, "urlopen", side_effect=lambda *a, **k: io.BytesIO(self.clip)),
        ):
            mock.start()
            self.addCleanup(mock.stop)

    def test_video_alone_passes_and_produces_a_feishu_cover(self):
        output = self.directory / "output"
        gaps, video = v.check_video_delivery(None, "session", output)
        self.assertEqual(gaps, [])
        self.assertEqual(video["id"], "current")
        manifest = json.loads((output / "download-manifest.json").read_text())
        self.assertEqual([item["filename"] for item in manifest["files"]], ["final.mp4"])
        cover = feishu_gateway.video_cover(output / "final.mp4")
        self.assertEqual(cover.read_bytes()[:2], b"\xff\xd8")

    def test_playback_pins_the_original_from_the_same_turn(self):
        playback = dict(self.record, id="playback", filename="final-feishu.mp4")
        previous = dict(self.record, id="previous")
        with patch.object(v.ma, "output_records", return_value=[playback, previous, self.record]):
            item = v.download_video(None, "session", self.directory, previous_ids=["previous"],
                                    names=("final-feishu.mp4", "final.mp4"))
        self.assertEqual(item["id"], "playback")
        self.assertEqual(item["original_video_id"], "current")
        self.assertEqual(item["original_filename"], "final-feishu.mp4")

    def test_old_id_does_not_satisfy_a_new_turn(self):
        gaps, video = v.check_video_delivery(None, "session", self.directory, previous_ids=["current"])
        self.assertTrue(gaps)
        self.assertIsNone(video)
        self.assertFalse((self.directory / "download-manifest.json").exists())

    def test_custom_name_is_downloadable_when_declared_or_pinned(self):
        self.record["filename"] = "product-promo.mp4"
        self.assertIsNone(v.download_video(None, "session", self.directory))
        _, video = v.check_video_delivery(None, "session", self.directory, names=("product-promo.mp4",))
        self.assertEqual(video["id"], "current")
        self.assertEqual(video["filename"], "final.mp4")
        self.assertEqual(v.download_video(None, "session", self.directory, file_id="current"), video)

    def test_transport_does_not_rerun_the_agents_sound_review(self):
        v.ma.save(self.plan_path, {"audio": {"mode": "required"}})
        gaps, video = v.check_video_delivery(None, "session", self.directory)
        self.assertEqual(gaps, [])
        self.assertEqual(video["id"], "current")

    def test_request_routes_to_the_full_contract_only_for_explicit_deliverables(self):
        for prompt in ("做个 16 秒牙膏广告", "先把分镜想清楚，给我视频", "发我视频，不用工程包",
                       "给我一个广告，只有成片，不要 source.zip"):
            with self.subTest(prompt=prompt):
                self.assertEqual(v.delivery_mode(prompt), "video")
        for prompt in ("做个广告，分镜图也要", "交付视频和源码", "附 source.zip", "提供可复现工程"):
            with self.subTest(prompt=prompt):
                self.assertEqual(v.delivery_mode(prompt), "full")
