"""Observed selection, aggregate spend and actual shared-clock audio regression."""
import array
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave
from unittest.mock import Mock, patch

from test_production import ROOT, plan, module
sys.path.insert(0,str(ROOT/"skills/film-production/scripts"))
from production_contract import selection_issues, reference_signature
from production_gate import action_response, plan_issues
from audio_mix import segments
import review_reference_consistency as reference_review


def selected_edit(p):
    return {"canvas":p["canvas"],"fps":24,"shots":[{"shot_id":"shot","asset_id":"clip","path":"assets/source.mp4","sha256":"b"*64,"source_start":0,"frames":72}]}


class UpgradeContracts(unittest.TestCase):
    def test_native_action_sound_survives_independent_music_and_sfx(self):
        p = plan()
        p["shots"][0]["native_action_audio"] = True
        edit = selected_edit(p)
        edit["audio_tracks"] = [{"id": "music", "role": "music", "path": "music.wav"},
                                {"id": "click", "role": "sfx", "path": "stone.wav"}]
        self.assertTrue(any("shot-linked" in issue for issue in selection_issues(p, edit)))
        track = {"id": "original", "shot_id": "shot", "role": "native", "mute": True}
        edit["audio_tracks"].append(track)
        self.assertTrue(selection_issues(p, edit))
        track["mute"] = False
        self.assertEqual(selection_issues(p, edit), [])
        track["role"] = "dialogue"
        self.assertEqual(selection_issues(p, edit), [])

    def test_generic_entity_contract_and_reference_conflict(self):
        p=plan();self.assertEqual(plan_issues(p),[])
        p["reference_bindings"].append(copy.deepcopy(p["reference_bindings"][0]))
        self.assertTrue(any("authority" in e for e in plan_issues(p)))
        p=plan();p["shots"][0]["depends_on"]=["shot"]
        self.assertTrue(any("cycle" in e for e in plan_issues(p)))
        p["reference_bindings"][0]["controls"]=[["identity"]]
        self.assertTrue(plan_issues(p))  # malformed input fails closed, not a crash

    def test_stale_revision_and_budget_cannot_be_reset_by_new_job(self):
        p=plan()
        evt={"type":"agent.tool_use","name":"GenVideo","id":"v1","input":{"duration":3,"output_path":"assets/source.mp4","ref_images":["assets/subject.png"]}}
        self.assertEqual(action_response(evt,p)[0]["result"],"allow")
        p["_controller_budget_approval"]={"caps":{"max_video_calls":1}}
        changed=copy.deepcopy(p);changed["revision"]=2;changed["generation_jobs"][0]["id"]="new-name"
        submit={"type":"agent.custom_tool_use","name":"submit_production_plan","id":"p2","input":{"manifest":changed,"expected_revision":1}}
        reply,next_plan=action_response(submit,p);self.assertFalse(reply["is_error"])
        evt["id"]="v2";self.assertEqual(action_response(evt,next_plan)[0]["result"],"deny")
        submit["input"]["expected_revision"]=0;self.assertTrue(action_response(submit,next_plan)[0]["is_error"])

    def test_legacy_estimate_is_removed_without_resetting_spend(self):
        current = plan()
        current["budget"] = {"max_video_calls": 1}
        current["_controller_spend"] = {"video": ["previous-run"]}
        current["_controller_submissions"] = {current["generation_jobs"][0]["id"]: ["previous-run"]}
        desired = copy.deepcopy(current)
        desired["revision"] = 2
        submit = {"type": "agent.custom_tool_use", "name": "submit_production_plan", "id": "p2",
                  "input": {"manifest": desired, "expected_revision": 1}}

        reply, accepted = action_response(submit, current)
        self.assertFalse(reply["is_error"], reply)
        self.assertNotIn("budget", accepted)
        self.assertEqual(accepted["_controller_spend"], current["_controller_spend"])
        self.assertEqual(accepted["_controller_submissions"], current["_controller_submissions"])

    def test_explicit_user_budget_remains_effective_on_later_revisions(self):
        current = plan()
        desired = copy.deepcopy(current)
        desired["revision"] = 2
        submit = {"type": "agent.custom_tool_use", "name": "submit_production_plan", "id": "p2",
                  "input": {"manifest": desired, "expected_revision": 1}}

        def history(text):
            return {"data": [
                {"type": "user.message", "id": "later", "content": [{"type": "text", "text": "授权总预算：图片=100，视频=100"}]},
                {"type": "agent.custom_tool_use", "id": "p2"},
                {"type": "agent.message", "id": "agent", "content": [{"type": "text", "text": "授权总预算：图片=100，视频=100"}]},
                {"type": "user.message", "id": "authorizer", "content": [{"type": "text", "text": text}]},
            ]}

        client = Mock()
        client.request.return_value = history("继续改用 Seedance\n授权总预算：图片=12，视频=8")
        reply, accepted = action_response(submit, current, client, "session")
        self.assertFalse(reply["is_error"], reply)
        self.assertNotIn("budget", accepted)
        self.assertEqual(accepted["_controller_budget_approval"]["user_event_id"], "authorizer")
        next_plan = copy.deepcopy(accepted)
        next_plan["revision"] = 3
        next_plan["_controller_budget_approval"] = {"caps": {"max_image_calls": 100}}
        submit["input"] = {"manifest": next_plan, "expected_revision": 2}
        client.request.return_value = history("继续生成")
        reply, retained = action_response(submit, accepted, client, "session")
        self.assertFalse(reply["is_error"])
        self.assertEqual(retained["_controller_budget_approval"]["caps"]["max_image_calls"], 12)

        client.request.return_value = history("授权总预算：自动")
        reply, without_cap = action_response(submit, accepted, client, "session")
        self.assertFalse(reply["is_error"], reply)
        self.assertNotIn("budget", without_cap)
        self.assertEqual(without_cap["_controller_budget_approval"]["caps"], {})

    def test_selection_rejects_trimmed_evidence_wrong_asset_and_stale_reference(self):
        p=plan();e=selected_edit(p)
        reviewed={"b"*64:{"reference_signature":reference_signature(p),"entity_ids":["actor"]}}
        self.assertEqual(selection_issues(p,e,reviewed),[])
        e["shots"][0].update(source_start=2,frames=24)
        self.assertTrue(selection_issues(p,e,reviewed))
        e=selected_edit(p);e["shots"][0]["asset_id"]="wrong"
        self.assertTrue(any("mismatch" in i for i in selection_issues(p,e,reviewed)))
        e=selected_edit(p);p["entities"][0]["identity_version"]="2"
        self.assertTrue(any("current references" in i for i in selection_issues(p,e,reviewed)))

    def test_changed_keyframe_rejects_stale_preflight_and_missing_attachment(self):
        p=plan();evt={"type":"agent.tool_use","id":"v1","name":"GenVideo","input":{"duration":3,"output_path":"assets/source.mp4","ref_images":["assets/subject.png"]}}
        p["assets"][0]["sha256"]="c"*64
        self.assertEqual(action_response(evt,p)[0]["result"],"deny")
        p=plan();evt["input"]["ref_images"]=[]
        self.assertEqual(action_response(evt,p)[0]["result"],"deny")

    def test_audio_mapping_for_reorder_rate_and_double_mix(self):
        p=plan();e=selected_edit(p)
        e["shots"][0].update(source_start=1,playback_rate=2)
        e["audio_tracks"]=[{"id":"native","role":"native","shot_id":"shot"}]
        t=segments(e)[0];self.assertEqual((t["source_start"],t["playback_rate"],t["start_frame"]),(1,2,0))
        e["audio_tracks"][0]["source_start"]=0
        with self.assertRaises(ValueError):segments(e)
        e["audio_tracks"]=[{"id":"stem","path":"mix.wav","contains_asset_ids":["clip"]},{"id":"native","shot_id":"shot"}]
        with self.assertRaises(ValueError):segments(e)
        e["audio_mode"]="silent"
        with self.assertRaises(ValueError):segments(e)

    def test_real_speed_trim_native_audio_and_music_share_timeline(self):
        compose=module("compose")
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);ffmpeg=os.environ["FFMPEG_BINARY"]
            subprocess.run([ffmpeg,"-y","-v","error","-f","lavfi","-i","testsrc2=size=160x90:rate=24","-f","lavfi","-i","sine=frequency=440:sample_rate=48000","-t","4","-af","volume='if(lt(t,2),0,1)':eval=frame","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac",str(p/"source.mp4")],check=True)
            subprocess.run([ffmpeg,"-y","-v","error","-f","lavfi","-i","sine=frequency=1000:sample_rate=48000","-t","2",str(p/"music.wav")],check=True)
            sha=hashlib.sha256((p/"source.mp4").read_bytes()).hexdigest()
            e={"canvas":{"width":160,"height":90},"fps":24,"audio_mode":"required","shots":[
                {"shot_id":"a","asset_id":"source","path":"source.mp4","sha256":sha,"frames":24},
                {"shot_id":"b","asset_id":"source","path":"source.mp4","sha256":sha,"source_start":1.5,"playback_rate":2,"frames":24}],
               "audio_tracks":[{"id":"native-a","shot_id":"a"},{"id":"native-b","shot_id":"b","role":"dialogue"},
                               {"id":"music","path":"music.wav","role":"music","gain_db":-30,"frames":48,"loop":True,
                                "duck_under":["dialogue"],"envelope":[{"frame":0,"gain_db":-12},{"frame":12,"gain_db":0},{"frame":48,"gain_db":0}]}]}
            (p/"edit.json").write_text(json.dumps(e));r=compose.compose(p/"edit.json",p/"final.mp4")
            self.assertEqual(r["frames"],48);self.assertEqual(len(r["audio_mix"]["tracks"]),3)
            subprocess.run([ffmpeg,"-y","-v","error","-i",str(p/"final.mp4"),"-vn","-c:a","pcm_s16le",str(p/"decoded.wav")],check=True)
            with wave.open(str(p/"decoded.wav")) as w:
                sr=w.getframerate();a=array.array('h',w.readframes(w.getnframes()));samples=a[::w.getnchannels()]
            def rms(start):
                v=samples[int(start*sr):int((start+.1)*sr)];return math.sqrt(sum(x*x for x in v)/len(v))
            self.assertGreater(rms(1.5),rms(.4)*4)  # native sound begins after source trim/rate at ~1.25s
            self.assertLess(rms(1.05),rms(1.5)/4)

    def test_freeze_tail_is_explicit_and_source_hash_enforced(self):
        p=plan();e=selected_edit(p)
        e["shots"][0]["freeze_tail_frames"]=24
        self.assertEqual(selection_issues(p,e),[])
        e["shots"][0]["sha256"]="c"*64
        self.assertTrue(any("hash" in x for x in selection_issues(p,e)))

    def test_complete_reference_chunks_exclude_unsupported_audio(self):
        import re
        from PIL import Image
        config={"model":"mock-review","chunk_seconds":30,"max_chunks":2,"sample_fps":2}
        class FakeClient:
            calls=0
            def request(self,method,path,payload,timeout):
                self.calls+=1
                text=payload['input'][0]['content'][-1]['text']
                span=float(re.search(r'长([0-9.]+)秒',text).group(1))
                findings={"identity_score":4,"visual_expression_score":4,"shots":[{"start_seconds":0,"end_seconds":span}],
                          "defects":[{"owning_layer":"audio","time_seconds":0,"finding":"no audio input"},
                                     {"owning_layer":"identity","time_seconds":span/2,"finding":"observed detail"}]}
                return {"status":"completed","output":[{"content":[{"type":"output_text","text":json.dumps(findings)}]}]}
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);Image.new('RGB',(64,64),'red').save(p/'ref.png')
            subprocess.run([os.environ['FFMPEG_BINARY'],'-y','-v','error','-f','lavfi','-i','color=red:size=64x64:rate=1','-t','32','-c:v','libx264',str(p/'source.mp4')],check=True)
            client=FakeClient()
            with patch.object(reference_review,'PRIVATE',p/'cache'),patch.object(reference_review,'load',side_effect=lambda path:config if path.name=='reviewer.json' else None):
                r=reference_review.review(p/'source.mp4',[p/'ref.png'],['Preserve subject'],client)
            self.assertEqual(client.calls,2);self.assertTrue(r['coverage_complete'])
            self.assertEqual(r['findings']['shots'][-1]['end_seconds'],32)
            self.assertEqual(r['findings']['defects'][-1]['time_seconds'],31)
            self.assertEqual(len(r['excluded_out_of_scope_findings']),2)

    def test_reference_inputs_with_same_basename_remain_distinct(self):
        data_a=b'first image';data_b=b'second image';sha_a=hashlib.sha256(data_a).hexdigest();sha_b=hashlib.sha256(data_b).hexdigest()
        p=plan();p['assets']=[{'id':'subject','kind':'image','path':'a/master.png','sha256':sha_a},
                                 {'id':'detail','kind':'image','path':'b/master.png','sha256':sha_b}]
        def read(client,session,name,sha,*rest):return data_a if sha==sha_a else data_b if sha==sha_b else b'video'
        def inspect(video,refs,requirements,client,context):
            self.assertNotEqual(refs[0],refs[1]);self.assertEqual([r.read_bytes() for r in refs],[data_a,data_b])
            self.assertEqual([r['asset_id'] for r in context['reference_images']],['subject','detail'])
            return {'coverage_complete':True}
        with patch('session_artifacts.read_artifact',side_effect=read),patch.object(reference_review,'review',side_effect=inspect):
            result=reference_review.review_session(object(),'session',{'basename':'clip.mp4','sha256':'v','reference_asset_ids':['subject','detail'],'entity_ids':['actor']},p)
        self.assertTrue(result['coverage_complete'])


if __name__=="__main__":unittest.main()
