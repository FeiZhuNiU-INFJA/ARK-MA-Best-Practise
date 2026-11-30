"""MA regression of the exact same-file font case; no speech/media generation."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from export_narration_subtitles import retain_font
from export_native_subtitles import export as native_export
from export_narration_subtitles import export as narration_export

assert native_export is narration_export
task = Path("/mnt/session/storage/tasks/subtitle-font-identity-regression100")
task.mkdir(parents=True, exist_ok=False)
original = Path(os.environ["A2V_FONT_DIR"]) / "NotoSansCJKsc-Regular.otf"
font = task / "source/fonts/NotoSansCJKsc-Regular.otf"
retain_font(original, font)
digest = hashlib.sha256(font.read_bytes()).hexdigest()
assert digest == hashlib.sha256(original.read_bytes()).hexdigest()
retain_font(font, font)
symlink = task / "same-font-link.otf"
symlink.symlink_to(font)
retain_font(symlink, font)
# The sandbox runtime volume supports the POSIX hard-link case.
with tempfile.TemporaryDirectory(dir=os.environ["A2V_RUNTIME_DIR"]) as tmp:
    local_font = Path(tmp) / font.name
    retain_font(font, local_font)
    hardlink = Path(tmp) / "same-font-hardlink.otf"
    os.link(local_font, hardlink)
    retain_font(hardlink, local_font)
    assert hashlib.sha256(local_font.read_bytes()).hexdigest() == digest
distinct = task / "source/fonts/copied-font.otf"
retain_font(font, distinct)
assert digest == hashlib.sha256(font.read_bytes()).hexdigest()
assert digest == hashlib.sha256(distinct.read_bytes()).hexdigest()
report = {
    "contract_version": "a2v.regression-evidence/1", "status": "pass",
    "execution_location": "MA", "observed_at": datetime.now(timezone.utc).isoformat(),
    "local_media_render_or_test": False, "font_sha256": digest,
    "results": [{"case": case, "status": "pass"} for case in (
        "public_font_copy", "same_source_and_destination", "same_file_symlink",
        "same_inode_hardlink", "distinct_destination_copy", "both_subtitle_sources_share_export",
    )],
    "limitations": ["只核真实字体保全，不生成字幕/声音/成片，不代表广告完整通过"],
}
(Path("/mnt/session/outputs") / "font-regression-report.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(report, ensure_ascii=False), flush=True)
