"""Regression fixtures for shot boundaries, narrator joins and swept clearance."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from test_production import module
from mechanical_clearance import first_penetration
from shot_inspection import abrupt_frames
from focused_review import review


class QualityChecks(unittest.TestCase):
    def test_cut_inside_generated_shot_and_bounds_for_contact(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            video = project/"final.mp4"
            subprocess.run([os.environ["FFMPEG_BINARY"], "-v", "error", "-f", "lavfi", "-i",
                            "color=black:s=160x90:r=24:d=1", "-vf",
                            "drawbox=color=white:t=fill:enable='eq(n,12)'", "-c:v", "libx264", str(video)], check=True)
            self.assertIn(12, abrupt_frames(video, 0, 24, 24))
            self.assertNotIn(0, abrupt_frames(video, 12, 12, 24))
            plan = dict(fps=24, total_frames=24, shots=[dict(id="s",base=dict(producer="seedance"),
                        visual_contract=dict(interaction=True,contact_frames=[8,16]))])
            edit = dict(fps=24, shots=[dict(shot_id="s",frames=24)])
            checks, clips = review(video,plan,edit,project,project/"review",None)
            self.assertFalse(checks["cut/s/12"])
            self.assertFalse(checks["contact/s"])
            contact = next(c for c in clips if c["id"]=="contact/s")
            self.assertEqual(contact["start_seconds"], .25)
            self.assertEqual(contact["end_seconds"], .75)

    def test_same_narrator_other_source_requires_comparison(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            video = project/"final.mp4"
            ff = os.environ["FFMPEG_BINARY"]
            subprocess.run([ff,"-v","error","-f","lavfi","-i","color=s=160x90:r=24:d=2",
                            "-f","lavfi","-i","sine=d=2","-c:v","libx264","-c:a","aac",str(video)],check=True)
            tracks = []
            for i in range(2):
                path = f"v{i}.wav"
                subprocess.run([ff,"-v","error","-f","lavfi","-i",f"sine=frequency={440+20*i}:d=1",str(project/path)],check=True)
                tracks.append(dict(id=f"v{i}",role="narration",path=path,frames=24,start_frame=i*24,
                                   speech_interval=[.1,.9],expected_ending="done"))
            edit = dict(fps=24,shots=[dict(shot_id="s",frames=48)],audio_tracks=tracks)
            plan = dict(fps=24,total_frames=48)
            def keys():
                checks,_ = review(video,plan,edit,project,project/"review",{"duration":2})
                return [k for k in checks if k.startswith("voice/")]
            self.assertEqual(keys(),["voice/v0/v1/out","voice/v0/v1/in"])
            tracks[1]["narrator_id"] = "guest"
            self.assertEqual(keys(),[])

    def test_swap_path_hits_between_endpoints_but_permits_flush_contact(self):
        solid = {"column": ((4,-2),(5,2))}
        self.assertEqual(first_penetration([(0,0),(8,0)], (2,1), solid),(0,"column"))
        self.assertIsNone(first_penetration([(0,0),(0,3),(8,3)],(2,1),solid))
        self.assertEqual(first_penetration([(0,0),(0,2.9),(8,2.9)],(2,1),solid),(1,"column"))
