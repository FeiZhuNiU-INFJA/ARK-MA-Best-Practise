#!/usr/bin/env python3
"""Verify a downloaded ad against its own manifest, without forcing all engines."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys
import zipfile

from verify_outputs import ffmpeg_path, inspect_video
from contract import manifest_issues


def sha256(path):
    hasher = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


def verify(directory):
    manifest = json.loads((directory / "manifest.json").read_text())
    required = ["final.mp4", "storyboard.png", "contact-sheet.jpg", "manifest.json",
                "verification.json", "source.zip"]
    if str(manifest.get("schema_version")) == "2":
        required.append("delivery.json")
    missing = [name for name in required if not (directory / name).is_file()
               or not (directory / name).stat().st_size]
    videos = {p.name: inspect_video(ffmpeg_path(), p) for p in sorted(directory.glob("*.mp4"))}
    final = videos.get("final.mp4", {})
    original_canvas = manifest.get("canvas", {})
    nested = original_canvas if isinstance(original_canvas, dict) else {}
    fps = float(manifest.get("fps", nested.get("fps", 0)))
    frames = manifest.get("total_frames", manifest.get("target_frames",
                          manifest.get("frames", nested.get("total_frames"))))
    frames = int(frames if frames is not None else round(manifest.get("target_duration", 0) * fps))
    canvas = manifest.get("canvas", {})
    if isinstance(canvas, list) and len(canvas) == 2:
        canvas = dict(zip(("width", "height"), canvas))
    if not isinstance(canvas, dict):
        canvas = {}
    schema_checks = {
        "schema_version_2": str(manifest.get("schema_version")) == "2",
        "canvas_object": isinstance(manifest.get("canvas"), dict),
        "total_frames": isinstance(manifest.get("total_frames"), int),
        "brief": isinstance(manifest.get("brief"), dict),
        "shots": isinstance(manifest.get("shots"), list) and bool(manifest.get("shots")),
    }
    checks = {
        "required_deliverables": not missing,
        "final_decodes": final.get("full_decode_pass", False),
        "all_downloaded_videos_decode": bool(videos) and all(v["full_decode_pass"] for v in videos.values()),
        "canvas_matches_manifest": (final.get("width"), final.get("height")) ==
                                   (canvas.get("width"), canvas.get("height")),
        "fps_matches_manifest": abs((final.get("fps") or 0) - fps) < .01,
        "frames_match_manifest": final.get("decoded_frames") == frames,
        "duration_matches_manifest": fps > 0 and abs((final.get("duration_seconds") or 0) - frames / fps) <= 1/fps + .01,
        "h264_yuv420p": bool(final.get("h264") and final.get("yuv420p")),
    }
    audio = manifest.get("audio", {})
    if not isinstance(audio, dict) or audio.get("required", True):
        checks["aac_audio"] = bool(final.get("aac") and final.get("audio_present"))
    shots = manifest.get("shots", [])
    if shots:
        spans = [(x.get("start_frame"), x.get("end_frame")) for x in shots if isinstance(x, dict)]
        checks["contiguous_timeline"] = (
            bool(spans) and len(spans) == len(shots)
            and all(isinstance(a, int) and isinstance(b, int) for a, b in spans)
            and spans[0][0] == 0 and spans[-1][1] == frames
            and all(a < b for a, b in spans)
            and all(left[1] == right[0] for left, right in zip(spans, spans[1:])))
    archive = {"valid": False, "members": [], "portability_warnings": []}
    archive_path = directory / "source.zip"
    if archive_path.exists():
        with zipfile.ZipFile(archive_path) as zipped:
            archive["members"] = zipped.namelist()
            archive["valid"] = zipped.testzip() is None and all(
                not PurePosixPath(name).is_absolute() and ".." not in PurePosixPath(name).parts
                for name in archive["members"])
            for item in zipped.infolist():
                name = item.filename
                if name.endswith((".py", ".js", ".ts", ".tsx", ".sh", ".json", ".md")) and item.file_size < 2_000_000:
                    text = zipped.read(item).decode(errors="replace")
                    if re.search(r"https://[^\s\"'<>]+\?[^\s\"'<>]*(?:Signature|Credential|token)=", text, re.I):
                        archive["portability_warnings"].append(name + ": signed URL")
                    if name.endswith((".py", ".js", ".ts", ".tsx", ".sh")) and re.search(r"/(?:Users|workspace|mnt/session)/", text):
                        archive["portability_warnings"].append(name + ": machine path in script")
    checks["source_zip_integrity"] = archive["valid"]
    delivery_path = directory / "delivery.json"
    hashes = []
    if delivery_path.exists():
        delivery = json.loads(delivery_path.read_text())
        items = delivery.get("files", [])
        if isinstance(items, dict):
            items = [dict(value, basename=key) for key, value in items.items()]
        for item in items:
            name = item.get("basename") or item.get("filename") or item.get("path") or item.get("name")
            if not name or Path(name).name != name:
                hashes.append({"filename": name, "matches": False, "reason": "expected basename"})
                continue
            path = directory / name
            expected = item.get("sha256")
            hashes.append({"filename": name, "matches": bool(path.is_file() and expected and sha256(path) == expected)})
        checks["delivery_hashes"] = bool(hashes) and all(x["matches"] for x in hashes)
    report = {"technical_pass": all(checks.values()), "checks": checks, "missing": missing,
              "manifest_contract_pass": not manifest_issues(manifest), "manifest_checks": schema_checks,
              "manifest_issues": manifest_issues(manifest),
              "videos": videos, "archive": archive, "delivery_hashes": hashes,
              "visual_review": "Not performed by this script; review contact sheets and source events.",
              "route_coverage": "Compare actual MA tool calls and source layers separately."}
    (directory / "independent-verification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    result = verify(args.directory)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0 if result["technical_pass"] and result["manifest_contract_pass"] else 1)
