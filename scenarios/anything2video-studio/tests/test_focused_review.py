"""Regressions for adopted speech, encoded endings and frame-bound state."""
import copy
import hashlib
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_production import module
from audio_mix import mix, speech_windows
from continuity import event_frames

measure = module("measure").measure


class FocusedReviewTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "source.wav"
        subprocess.run([os.environ["FFMPEG_BINARY"], "-v", "error", "-f", "lavfi", "-i",
                        "sine=frequency=480:duration=2", str(self.source)], check=True)
        self.track = dict(id="reply", role="dialogue", mouth_visibility="off_screen", required=True, path=self.source.name,
                          speech_interval=[0.1, 1.95], frames=48, expected_ending="结束")
        self.edit = dict(fps=24, shots=[dict(shot_id="s", frames=48)], audio_tracks=[self.track])

    def test_visible_dialogue_requires_correct_speaker_and_visual_landmarks(self):
        from focused_review import lip_review_passed
        intent = dict(visibility="visible", speaker="guest", frames=[12, 36])
        seen = dict(mouth_result="aligned", speaker="guest", landmarks=[
            dict(frame=14, heard="永", mouth="开始张口"),
            dict(frame=32, heard="陆", mouth="口形收窄后停止")])
        self.assertTrue(lip_review_passed(intent, seen))
        for wrong in (dict(speaker="host"), dict(mouth_result="off_screen"),
                      dict(landmarks=seen["landmarks"][:1]), dict(landmarks=None),
                      dict(landmarks=[dict(frame=11,heard="永",mouth="开口"),seen["landmarks"][1]])):
            self.assertFalse(lip_review_passed(intent, {**seen, **wrong}))

    def test_soft_and_hard_duration_and_music(self):
        self.edit["shots"][0]["frames"] = 60
        self.track["start_frame"] = 12
        self.assertEqual(speech_windows(self.edit, {}, self.root)[0]["end"], 2.45)
        self.edit["shots"][0]["frames"] = 48
        self.track["frames"] = 36
        with self.assertRaisesRegex(ValueError, "truncates speech"):
            speech_windows(self.edit, {}, self.root)
        self.track.update(speech_interval=[.1, 1.4])
        self.edit["audio_tracks"].append(dict(id="bed", path="music.wav", role="music",
                                              frames=36, fade_out_frames=12))
        self.assertEqual(len(speech_windows(self.edit, {}, self.root)), 1)
        self.track.update(source_start=.2)
        with self.assertRaisesRegex(ValueError, "reply"):
            speech_windows(self.edit, {}, self.root)

    def test_tts_receipt_drives_actual_mix(self):
        digest = hashlib.sha256(self.source.read_bytes()).hexdigest()
        self.track.pop("speech_interval")
        self.track.update(asset_id="voice", frames=24)
        evidence = dict(audio_sha256=digest, first_spoken_start_seconds=.2,
                        last_spoken_end_seconds=1.9, full_decode_pass=True)
        receipt = self.root/"receipt.json"
        receipt.write_text(json.dumps(evidence))
        plan = {"fps":24, "total_frames":48, "canvas":{"width":160, "height":90},
                "assets":[{"id":"voice","path":self.source.name,"sha256":digest},
                          {"id":"receipt","path":receipt.name,"sha256":hashlib.sha256(receipt.read_bytes()).hexdigest()}],
                "presentation":{"narration":{"mode":"required","source":"tts",
                                            "speech_asset_ids":["voice"],"receipt_asset_ids":["receipt"]}}}
        (self.root/"manifest.json").write_text(json.dumps(plan))
        with self.assertRaisesRegex(ValueError, "truncates speech: reply"):
            mix(self.edit, self.root, self.root/"mixed.wav")
        self.track["frames"] = 48
        self.assertEqual(mix(self.edit, self.root, self.root/"mixed.wav")["speech_windows"][0]["end"], 1.9)
        receipt.write_text("{}")
        with self.assertRaisesRegex(ValueError, "receipt changed"):
            speech_windows(self.edit, plan, self.root)

    def test_encoded_tail_review_invalidated_even_with_aac(self):
        video = self.root/"final.mp4"
        plan = dict(fps=24, total_frames=48, canvas=dict(width=160,height=90), audio=dict(mode="required"))
        (self.root/"edit.json").write_text(json.dumps(self.edit))
        for duration in (2, 1):
            subprocess.run([os.environ["FFMPEG_BINARY"], "-v", "error", "-y", "-f", "lavfi", "-i",
                            "color=size=160x90:rate=24:duration=2", "-t", str(duration), "-i",
                            str(self.source), "-c:v", "libx264", "-c:a", "aac", str(video)], check=True)
            result = measure(video, plan, quick=True)
            self.assertTrue(result["checks"]["audio"])
            self.assertFalse(result["quick_check_pass"])
            self.assertEqual(result["checks"]["audio_range/reply"], duration == 2)
            if duration == 2:
                folder = self.root/"focused-review"
                report = json.loads((folder/"binding.json").read_text())
                report["observations"] = {"speech/reply":dict(heard_ending="结束", finding="test fixture", **{"pass":True})}
                (folder/"observations.json").write_text(json.dumps(report))
                self.assertNotIn("lip/reply", result["checks"])
                self.assertTrue(measure(video, plan, quick=True)["quick_check_pass"])
                self.track["lip_review"] = True
                (self.root/"edit.json").write_text(json.dumps(self.edit))
                marked = measure(video, plan, quick=True)
                self.assertFalse(marked["checks"]["lip/reply"])
                report.update(json.loads((folder/"binding.json").read_text()))
                report["observations"]["lip/reply"] = dict(mouth_result="off_screen", finding="no face in frame", **{"pass":True})
                (folder/"observations.json").write_text(json.dumps(report))
                self.assertTrue(measure(video, plan, quick=True)["quick_check_pass"])
                report["observations"]["speech/reply"]["heard_ending"] = "结"
                (folder/"observations.json").write_text(json.dumps(report))
                self.assertFalse(measure(video, plan, quick=True)["checks"]["speech/reply"])

    def test_material_change_invalidates_representative_preview(self):
        video = self.root/"final.mp4"
        subprocess.run([os.environ["FFMPEG_BINARY"], "-v", "error", "-f", "lavfi", "-i",
                        "testsrc2=size=160x90:rate=24:duration=2", "-c:v", "libx264", str(video)],
                       check=True)
        preview = self.root/"preview.mp4"
        preview.write_bytes(video.read_bytes())
        plan = dict(fps=24, total_frames=48, canvas=dict(width=160, height=90),
                    material_proofs=[dict(shot_id="macro", frame=12, source="test pattern",
                                          criterion="visible detail", finding="readable edges",
                                          preview_path=preview.name,
                                          preview_sha256=hashlib.sha256(preview.read_bytes()).hexdigest())])
        (self.root/"edit.json").write_text(json.dumps(dict(fps=24, shots=[dict(shot_id="macro", frames=48)])))
        result = measure(video, plan, quick=True)
        self.assertTrue(result["checks"]["material/macro/preview"])
        self.assertFalse(result["checks"]["material/macro"])
        preview.write_bytes(b"new candidate")
        self.assertFalse(measure(video, plan, quick=True)["checks"]["material/macro/preview"])

    def test_state_changes_share_adopted_source_and_clock(self):
        sha = hashlib.sha256(b"clip").hexdigest()
        shots = [dict(shot_id=s, sha256=sha, frames=24) for s in ("a","b")]
        base = dict(entity="key", property="holder", trigger="take", asset_sha256=sha,
                    source_seconds=.25, before="table", after="actor", shot_id="a", frame=6, id="take")
        inherit = dict(base, id="carry", before="actor", frame=30, shot_id="b")
        count = dict(inherit, entity="tutorial", property="count", before=4, after=5, delta=1, id="increment")
        plan = dict(continuity_events=[base, inherit, count])
        edit = dict(shots=shots, fps=24)
        self.assertEqual(event_frames(plan, edit)["carry"], 30)
        for patch in ({"frame":7}, {"asset_sha256":"changed"}, {"shot_id":"b"}):
            bad = copy.deepcopy(plan)
            bad["continuity_events"][0].update(patch)
            with self.assertRaisesRegex(ValueError, "take"):
                event_frames(bad, edit)
        count["after"] = 6
        with self.assertRaisesRegex(ValueError, "increment"):
            event_frames(plan, edit)
        inherit["before"] = "table"
        with self.assertRaisesRegex(ValueError, "carry"):
            event_frames(plan, edit)
