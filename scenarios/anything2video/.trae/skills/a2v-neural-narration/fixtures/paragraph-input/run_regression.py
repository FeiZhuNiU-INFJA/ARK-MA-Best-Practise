"""Explicit MA input regression; does not synthesize or claim audio quality."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from doubao_tts2 import normalize_ranges, validate_request

example = ROOT / "examples/doubao-natural-ad.json"
value = normalize_ranges(json.loads(example.read_text()))
validate_request(value)
assert len(value["job"]["units"]) == 1
assert value["job"]["units"][0]["line_ids"] == ["l1", "l2"]
assert all(line["unit_id"] == "u1" for line in value["job"]["lines"])
report = {
    "contract_version": "a2v.regression-evidence/1", "status": "pass",
    "execution_location": "MA", "observed_at": datetime.now(timezone.utc).isoformat(),
    "results": [{"case": "canonical_whole_paragraph_tts_input", "status": "pass",
                 "example_sha256": hashlib.sha256(example.read_bytes()).hexdigest(),
                 "unit_count": 1, "line_count": 2}],
    "audio_generated": False, "local_media_render_or_test": False,
    "limitations": ["只核输入合同，不代表发音、自然度或服务合成效果"],
}
(Path("/mnt/session/outputs") / "voice-input-regression-report.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(report, ensure_ascii=False), flush=True)
