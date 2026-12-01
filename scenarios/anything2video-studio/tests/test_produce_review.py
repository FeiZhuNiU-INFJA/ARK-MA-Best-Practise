import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import produce


class FinalReviewTests(unittest.TestCase):
    def run_production(self, directory, versions, defects=None):
        downloads = iter(versions)
        reviewed = []
        verified = []

        def download(client, session, output):
            output.mkdir(exist_ok=True)
            (output/"final.mp4").write_bytes(next(downloads))
            (output/"manifest.json").write_text(json.dumps({"brief": {"mandatory_requirements": ["Explain the project"], "objective": "Show the edit"},
                                                             "shots": [{"id": "demo", "purpose": "See the change"}]}))

        def review(video, requirements, client, *, direction):
            self.assertEqual(direction["shots"], [{"id": "demo", "purpose": "See the change"}])
            self.assertEqual(requirements, ["Explain the project"])
            digest = hashlib.sha256(video.read_bytes()).hexdigest()
            reviewed.append(digest)
            return {"reviewed_sha256": digest, "chunks": [{"start_seconds": 0, "findings": {"defects": defects or []}}]}

        def verify(output):
            actual = hashlib.sha256((output/"final.mp4").read_bytes()).hexdigest()
            evidence = json.loads((output/"media-review.json").read_text())
            self.assertEqual(evidence["reviewed_sha256"], actual)
            verified.append(actual)
            ready = len(verified) == len(versions)
            return {"release_ready": ready, "technical_pass": True, "creative_contract_pass": True,
                    "creative_issues": [], "checks": {"test_condition": ready}}

        class Client:
            clean = staticmethod(lambda value: value)

        args = argparse.Namespace(session="existing", brief=None, prompt_file=None, asset=[],
                                  timeout=120, output=str(directory), repair_attempts=len(versions)-1)
        with ExitStack() as stack:
            for name, replacement in {
                "Client": Client, "watch": lambda *args: True, "download": download,
                "review_file": review, "verify": verify,
                "finish_delivery": lambda *args, **kwargs: {"delivery_complete": True},
                "update_state": lambda *args: None,
            }.items():
                stack.enter_context(patch.object(produce, name, replacement))
            stack.enter_context(patch("ma.output_records", return_value=[]))
            produce.produce(args)
        return reviewed, verified

    def test_published_bytes_receive_actual_review_before_verification(self):
        with tempfile.TemporaryDirectory() as temporary:
            reviewed, verified = self.run_production(Path(temporary), [b"published take"])
        self.assertEqual(reviewed, verified)
        self.assertEqual(len(set(reviewed)), 1)

    def test_measured_success_does_not_override_actual_major_defect(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            with self.assertRaisesRegex(RuntimeError, "Independent delivery verification failed"):
                self.run_production(directory, [b"technically valid"],
                                    [{"severity": "major", "finding": "Narration is missing"}])
            report = json.loads((directory/"independent-verification.json").read_text())
            self.assertFalse(report["release_ready"])
            self.assertIn("Narration is missing", report["creative_issues"][0])


if __name__ == "__main__":
    unittest.main()
