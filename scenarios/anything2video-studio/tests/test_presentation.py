import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import _bootstrap
from presentation_contract import presentation_issues, adoption_issues, voice_review_issues


class PresentationTests(unittest.TestCase):
    def plan(self):
        assets = [{"id": i, "path": i+".json", "status": "accepted", "sha256": str(n)*64} for n, i in enumerate(("script", "voice", "captions", "receipt"), 1)]
        return {"presentation_version": 1, "brief": {"task_type": "explainer", "original_request": "介绍这个项目"}, "audio": {"mode": "required"}, "fps": 24, "assets": assets, "presentation": {"format": "narrated_explainer", "narration": {"mode": "required", "source": "tts", "provider": "microsoft_edge_tts", "script_asset_id": "script", "speech_asset_ids": ["voice"], "captions_asset_ids": ["captions"], "receipt_asset_ids": ["receipt"]}, "renderer": {"backend": "reuse", "reason": "User supplied adequate scene footage"}}}

    def test_visual_explanation_and_optional_user_quote(self):
        p = self.plan()
        p["presentation"]["narration"] = {"mode": "none"}
        self.assertTrue(presentation_issues(p))
        p["presentation"]["narration"]["reason"] = "录屏展示每次操作，标注指出设置生效的位置。"
        self.assertEqual(presentation_issues(p), [])
        p["brief"]["original_request"] = "介绍这个项目，但不要旁白"
        p["presentation"]["narration"]["user_opt_out_quote"] = "不要旁白"
        self.assertEqual(presentation_issues(p), [])
        p["presentation"]["narration"]["user_opt_out_quote"] = "只用音乐"
        self.assertTrue(presentation_issues(p))

    def test_code_shot_requires_supported_render_backend(self):
        plan = self.plan()
        plan["shots"] = [{"id": "diagram", "base": {"producer": "code"}}]
        renderer = plan["presentation"]["renderer"]
        for backend in ("other", "python", "pillow"):
            with self.subTest(backend=backend):
                renderer.update(backend=backend)
                self.assertTrue(any("diagram" in issue for issue in presentation_issues(plan)))
        for backend in ("remotion", "manim", "blender"):
            with self.subTest(backend=backend):
                plan["shots"][0]["base"].pop("backend", None)
                renderer.update(backend=backend)
                self.assertEqual(presentation_issues(plan), [])
                renderer.update(backend="reuse")
                plan["shots"][0]["base"]["backend"] = backend
                self.assertEqual(presentation_issues(plan), [])

    def test_tts_receipt_and_complete_natural_rate_adoption(self):
        p = self.plan()
        receipt = {"status": "completed", "provider": "microsoft_edge_tts", "audio_sha256": "2"*64, "text_sha256": "1"*64, "captions_sha256": "3"*64, "text_alignment_verified": True, "full_decode_pass": True, "first_spoken_start_seconds": .1, "last_spoken_end_seconds": 4.9}
        edit = {"shots": [], "audio_mode": "required", "audio_tracks": [{"id": "n", "asset_id": "voice", "path": "voice.json", "role": "narration", "frames": 120}]}
        self.assertEqual(adoption_issues(p, edit, {"receipt": receipt}), [])
        for patch in ({"frames": 60}, {"playback_rate": 1.3}, {"loop": True}, {"mute": True}):
            wrong = copy.deepcopy(edit); wrong["audio_tracks"][0].update(patch)
            self.assertTrue(adoption_issues(p, wrong, {"receipt": receipt}))
        bad = dict(receipt, text_sha256="9"*64)
        self.assertTrue(adoption_issues(p, edit, {"receipt": bad}))

    def test_optional_render_receipts_are_distinct_from_media_assets(self):
        p = self.plan()
        p["assets"].append({"id": "render", "path": "render.mp4"})
        renderer = p["presentation"]["renderer"]
        renderer.update(backend="blender", receipt_asset_ids=["render"])
        self.assertTrue(any("render" in issue and "JSON" in issue for issue in presentation_issues(p)))
        renderer["receipt_asset_ids"] = []
        self.assertEqual(presentation_issues(p), [])

    def test_browser_plan_requires_hash_of_published_preflight(self):
        plan = self.plan()
        preflight = {"id": "preflight", "path": "code/webgl.json"}
        plan["assets"].extend([preflight, {"id": "entry", "path": "code/index.html"}])
        plan["presentation"]["renderer"].update(
            backend="html_browser", preflight_asset_id="preflight", entry_asset_id="entry",
        )

        for fields in ({}, {"sha256": ""}, {"sha256": "abc"}, {"sha256": "g" * 64}):
            with self.subTest(fields=fields):
                preflight.pop("sha256", None)
                preflight.update(fields)
                self.assertTrue(any("预检资产 preflight" in issue and "SHA-256" in issue
                                    for issue in presentation_issues(plan)))

        preflight["sha256"] = "a" * 64
        self.assertEqual(presentation_issues(plan), [])

    def test_actual_review_cannot_be_replaced_with_music_or_old_hash(self):
        p = self.plan(); report = {"reviewed_sha256": "a"*64, "coverage_complete": True, "chunks": [{"findings": {"speech_present": False, "audio_summary": "Music"}}]}
        self.assertTrue(voice_review_issues(p, report, "a"*64))
        report["chunks"][0]["findings"].update(speech_present=True, heard_speech_excerpt="这个项目负责制作视频", caption_speech_sync={"observed": True})
        self.assertEqual(voice_review_issues(p, report, "a"*64), [])
        self.assertTrue(voice_review_issues(p, report, "b"*64))

    def test_native_speech_inherits_its_actual_shot(self):
        p = self.plan(); n = p["presentation"]["narration"]; n.update(source="native")
        edit = {"shots": [{"shot_id": "s1", "asset_id": "voice", "path": "voice.json", "frames": 120}], "audio_tracks": [{"id": "dialogue", "shot_id": "s1", "role": "dialogue"}]}
        self.assertEqual(adoption_issues(p, edit, {}), [])


if __name__ == "__main__":
    unittest.main()
