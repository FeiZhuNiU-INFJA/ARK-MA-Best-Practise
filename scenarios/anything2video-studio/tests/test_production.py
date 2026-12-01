"""Check general routing, evidence integrity and duplicate-spend prevention."""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import _bootstrap
from production_gate import action_response, plan_issues
from review_contract import review_issues
from media_tools import ffmpeg_binary
os.environ.setdefault("FFMPEG_BINARY", ffmpeg_binary())


def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "skills/film-production/scripts" / (name+".py"))
    result = importlib.util.module_from_spec(spec); spec.loader.exec_module(result)
    return result


def plan(task="story"):
    p = {"schema_version": "2", "revision": 1, "fps": 24,
        "canvas": {"width": 320, "height": 180}, "total_frames": 72,
        "brief": {"original_request": "A short scene", "task_type": task, "subject": "A character",
            "audience": "general", "objective": "Show an action", "mandatory_requirements": ["Movement"], "verified_claims": []},
        "audio": {"mode": "optional"}, "identity_asset_ids": ["subject"],
        "assets": [{"id": "subject", "path": "assets/subject.png"}],
        "generation_jobs": [{"id": "source", "kind": "video", "output_paths": ["assets/source.mp4"], "duration_seconds": 3}],
        "shots": [{"id": "shot", "start_frame": 0, "end_frame": 72, "purpose": "Show action", "action": "Character moves",
            "base": {"output_path": "assets/source.mp4"}, "overlays": [], "route_reason": "Photographic motion", "visual_contract": {"action": "Movement"}}]}
    p["assets"][0].update(sha256="a"*64,status="accepted",kind="image")
    p["assets"].append({"id":"clip","path":"assets/source.mp4","sha256":"b"*64,"kind":"video"})
    p["entities"]=[{"id":"actor","kind":"character","identity_version":"1","locked_features":[{"id":"face","description":"actual reference features","evidence_asset_id":"subject"}]}]
    p["reference_bindings"]=[{"entity_id":"actor","asset_id":"subject","controls":["identity"],"forbids":["motion","camera"]}]
    job=p["generation_jobs"][0];job.update(entity_ids=["actor"],shot_ids=["shot"],keyframe_asset_ids=["subject"])
    s=p["shots"][0];s.update(entity_ids=["actor"],duration_reason="Observe approach and reaction",cut_motivation="opening")
    s["base"]["asset_id"]="clip"
    s["visual_contract"]={"entry_state":"hand above control","exit_state":"hand released","camera_intent":"show contact","action_phases":["approach","contact","release"],"interaction":True,"contact_target":"control","critical_visibility":[{"feature_id":"actor:face","phases":["contact"]}]}
    s["selected_candidate_id"]="take"
    s["candidates"]=[{"id":"take","asset_id":"clip","usable_range":{"start_seconds":0,"end_seconds":3},"review":{"accepted":True,"reviewed_sha256":"b"*64,"observations":["actual source inspected"],"feature_checks":[{"feature_id":"actor:face","phase":"contact","time_seconds":1.5,"status":"consistent","evidence":"visible contact feature"}]}}]
    p["accepted_asset_review"]={"accepted":True,"identity_asset_ids":["subject"],"observations":["actual master"],"inspected_paths":["assets/subject.png"],"feature_checks":[{"feature_id":"actor:face","status":"consistent","evidence":"reference pixels"}],"keyframe_checks":[{"asset_id":"subject","sha256":"a"*64,"passed":True,"evidence":"real entry state"}]}
    return p


class ProductionTests(unittest.TestCase):
    def test_old_workflow_cannot_submit_or_resume_generation(self):
        old = dict(plan(), workflow_version=1)
        submit = {"type": "agent.custom_tool_use", "name": "submit_production_plan", "id": "plan",
                  "input": {"manifest": old, "expected_revision": 0}}
        reply, accepted = action_response(submit, None)
        self.assertTrue(reply["is_error"])
        self.assertIsNone(accepted)
        event = {"type": "agent.tool_use", "id": "call", "name": "GenVideo", "input": {
            "duration": 3, "output_path": "assets/source.mp4", "ref_images": ["assets/subject.png"]}}
        self.assertEqual(action_response(event, old)[0]["result"], "deny")

    def test_submitted_plan_defaults_only_an_absent_format_version(self):
        draft = plan()
        del draft["schema_version"]
        self.assertEqual(plan_issues(draft), [])
        event = {"type": "agent.custom_tool_use", "name": "submit_production_plan", "id": "plan",
                 "input": {"manifest": draft, "expected_revision": 0}}
        reply, accepted = action_response(event, None)
        self.assertFalse(reply["is_error"])
        self.assertEqual(accepted["schema_version"], "2")
        draft["revision"] = 2
        event["input"]["expected_revision"] = 1
        for unsupported in (None, "", "3"):
            draft["schema_version"] = unsupported
            reply, retained = action_response(event, accepted)
            self.assertTrue(reply["is_error"])
            self.assertEqual(retained, accepted)
        del draft["schema_version"]
        reply, revised = action_response(event, accepted)
        self.assertFalse(reply["is_error"])
        self.assertEqual((revised["schema_version"], revised["revision"]), ("2", 2))

    def test_ad_structure_is_opt_in(self):
        self.assertEqual(plan_issues(plan()), [])
        ad = plan("advertisement")
        self.assertEqual(plan_issues(ad), [])
        ad["brief"]["use_ad_structure"] = False
        self.assertEqual(plan_issues(ad), [])
        ad["brief"]["use_ad_structure"] = True
        self.assertIn("first shot must be hook", plan_issues(ad))
        self.assertIn("last shot must be cta", plan_issues(ad))

    def test_video_gate_requires_review_references_and_records_calls(self):
        state = plan()
        review = state.pop("accepted_asset_review")
        event = {"type": "agent.tool_use", "id": "call1", "name": "GenVideo", "input": {
            "duration": 3, "output_path": "assets/source.mp4", "ref_images": ["assets/subject.png"]}}
        self.assertEqual(action_response(event, state)[0]["result"], "deny")
        state["accepted_asset_review"] = review
        self.assertEqual(action_response(event, state)[0]["result"], "allow")
        self.assertEqual(action_response(event, state)[0]["result"], "allow")  # same event is idempotent
        event["id"] = "call2"; self.assertEqual(action_response(event, state)[0]["result"], "allow")
        event["id"] = "call3"; self.assertEqual(action_response(event, state)[0]["result"], "allow")
        self.assertEqual(state["_controller_spend"]["video"], ["call1", "call2", "call3"])
        event["input"]["ref_images"] = []; self.assertEqual(action_response(event, state)[0]["result"], "deny")

    def test_reference_changes_invalidate_review_but_keep_spend_count(self):
        state = plan(); state["accepted_asset_review"] = {"accepted": True}; state["_controller_submissions"] = {"source": ["call1"]}
        changed = copy.deepcopy(state); changed["revision"] = 2; changed["assets"][0]["path"] = "assets/replacement.png"; changed.pop("accepted_asset_review")
        _, accepted = action_response({"type": "agent.custom_tool_use", "name": "submit_production_plan", "id": "plan2", "input": {"manifest": changed, "expected_revision": 1}}, state)
        self.assertFalse(accepted.get("accepted_asset_review"))
        self.assertEqual(accepted["_controller_submissions"], {"source": ["call1"]})

    def test_plan_cannot_self_authorize_unperformed_review(self):
        candidate = plan(); candidate["accepted_asset_review"] = {"accepted": True}
        candidate["_controller_submissions"] = {"source": []}
        _, accepted = action_response({"type": "agent.custom_tool_use", "name": "submit_production_plan", "id": "plan", "input": {"manifest": candidate, "expected_revision": 0}}, None)
        self.assertNotIn("accepted_asset_review", accepted)
        self.assertNotIn("_controller_submissions", accepted)

    def test_review_checks_exact_output_and_all_mandatory_requirements(self):
        review = {"reviewed_file": "final.mp4", "reviewed_sha256": "hash", "review_method": "Actual frames",
            "dimensions": {name: {"score": 4, "observations": [{"time_seconds": 1, "finding": "Observed action"}]}
                for name in ("story", "identity", "space", "time", "rhythm", "audiovisual")},
            "task_checks": [{"requirement": "Movement", "passed": True, "evidence": "Visible at 1s"}],
            "mandatory_requirements_pass": True, "unresolved": []}
        self.assertEqual(review_issues(review, "hash", ["Movement"]), [])
        self.assertTrue(review_issues(review, "different", ["Movement"]))
        self.assertTrue(review_issues(review, "hash", ["Required spoken dialogue"]))
        review["dimensions"]["identity"]["score"] = 2
        self.assertTrue(review_issues(review, "hash"))

    def test_ledger_unknown_submission_prevents_duplicate_and_input_change_invalidates_downstream(self):
        jobs = module("jobs")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); (root/"input.txt").write_text("original")
            specs = [{"id": "source", "inputs": ["input.txt"], "output": "source.mp4", "max_attempts": 2},
                     {"id": "edit", "inputs": [], "depends_on": ["source"], "output": "final.mp4"}]
            ledger = jobs.Ledger(root/"jobs.json"); ledger.configure(specs); ledger.begin("source")
            ledger.update("source", "submission_unknown")
            with self.assertRaises(ValueError): ledger.begin("source")
            ledger.update("source", "queued", "task-1"); (root/"source.mp4").write_bytes(b"actual output")
            ledger.update("source", "succeeded"); self.assertEqual(ledger.begin("source")["action"], "reuse")
            ledger.begin("edit"); (root/"final.mp4").write_bytes(b"encoded output"); ledger.update("edit", "succeeded")
            (root/"input.txt").write_text("revised")
            self.assertEqual(ledger.configure(specs), ["edit", "source"])
            state = json.loads((root/"jobs.json").read_text()); self.assertEqual(state["jobs"]["edit"]["status"], "pending")

    def test_render_and_measure_exact_frames_audio_and_copy(self):
        compose, measure = module("compose"), module("measure")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); source = root/"source.mp4"
            result = subprocess.run([os.environ.get("FFMPEG_BINARY", "ffmpeg"), "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=24",
                "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000", "-t", "3", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(source)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            shutil.copyfile("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", root/"font.ttf")
            edit = {"canvas": {"width": 320, "height": 180}, "fps": 24,
                "shots": [{"path": "source.mp4", "frames": 36}, {"path": "source.mp4", "source_start": 1.5, "frames": 36}],
                "font": "font.ttf", "copy": [{"text": "Readable title", "start": .2, "end": 2.5, "placement": "top"}],
                "audio": {"path": "source.mp4"}}
            (root/"edit.json").write_text(json.dumps(edit)); compose.compose(root/"edit.json", root/"final.mp4")
            report = measure.measure(root/"final.mp4", {"canvas": edit["canvas"], "fps": 24, "total_frames": 72,
                "shots": [{"start_frame": 0, "end_frame": 36}, {"start_frame": 36, "end_frame": 72}]}, root/"sheet.jpg")
            self.assertTrue(report["technical_pass"], report["checks"]); self.assertTrue((root/"sheet.jpg").exists())


if __name__ == "__main__":
    unittest.main()
