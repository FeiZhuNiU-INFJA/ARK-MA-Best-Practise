#!/usr/bin/env python3
"""Verify a downloaded ad against its own manifest, without forcing all engines."""
import argparse
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import zipfile

from verify_outputs import ffmpeg_path, inspect_video
import _bootstrap
from contract import manifest_issues
from review_contract import review_issues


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
    required.append("quality-review.json")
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
    for name in ("storyboard.png", "contact-sheet.jpg"):
        image_path = directory / name
        if image_path.is_file():
            decoded = subprocess.run([ffmpeg_path(), "-v", "error", "-xerror", "-i", str(image_path),
                                      "-frames:v", "1", "-f", "null", "-"], capture_output=True, timeout=60)
            checks["valid_image:" + name] = decoded.returncode == 0
        else:
            checks["valid_image:" + name] = False
    cloud_path = directory / "verification.json"
    cloud_report = json.loads(cloud_path.read_text()) if cloud_path.is_file() else {}
    checks["cloud_technical_pass"] = cloud_report.get("technical_pass") is True
    audio = manifest.get("audio", {})
    audio = audio if isinstance(audio, dict) else {}
    mode = audio.get("mode", "silent" if audio.get("type") == "digital_silence" or audio.get("silent") is True
                     else "required" if audio.get("required") is True else "optional")
    if mode == "required":
        checks["aac_audio"] = bool(final.get("aac") and final.get("audio_present"))
    if mode == "silent" and not final.get("audio_present"):
        checks["requested_silence"] = True
    if final.get("audio_present"):
        scan = subprocess.run([ffmpeg_path(), "-v", "info", "-i", str(directory / "final.mp4"), "-vn", "-af",
                               "loudnorm=I=-15:TP=-1:LRA=9:print_format=json", "-f", "null", "-"],
                               capture_output=True, text=True, timeout=180)
        try:
            loudness, _ = json.JSONDecoder().raw_decode(scan.stderr[scan.stderr.rfind('{\n'):])
            integrated, peak = float(loudness["input_i"]), float(loudness["input_tp"])
            targets = audio if isinstance(audio, dict) else {}
            if mode == "silent":
                checks["requested_silence"] = peak <= -90
            elif mode == "required" or math.isfinite(integrated):
                checks["measured_audio_loudness"] = math.isfinite(integrated) and abs(integrated-targets.get("loudness_target_lufs", -15)) <= targets.get("loudness_tolerance_lu", 3)
                checks["measured_true_peak"] = math.isfinite(peak) and peak <= targets.get("true_peak_max_db", -1)
            final["independent_loudness"] = loudness
        except (ValueError, KeyError):
            checks["audio_measurement"] = False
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
    archive_issues = []
    archive_path = directory / "source.zip"
    if archive_path.exists():
        with zipfile.ZipFile(archive_path) as zipped:
            archive["members"] = zipped.namelist()
            archive["valid"] = zipped.testzip() is None and all(
                not PurePosixPath(name).is_absolute() and ".." not in PurePosixPath(name).parts
                for name in archive["members"])
            files = [n for n in archive["members"] if not n.endswith("/")]
            archive["contains_manifest"] = any(PurePosixPath(n).name == "manifest.json" for n in files)
            archive["contains_executable_source"] = any(n.endswith((".py", ".js", ".ts", ".tsx", ".html", ".blend")) for n in files)
            archive["contains_media"] = any(n.endswith((".mp4", ".mov", ".png", ".jpg", ".jpeg", ".wav", ".mp3")) for n in files)
            archive["contains_replay_instructions"] = any(PurePosixPath(n).name.lower() in
                ("readme.md", "readme.txt", "replay.md", "replay.txt", "replay.sh", "replay.py") for n in files)
            def bundled(relative):
                if not isinstance(relative, str) or PurePosixPath(relative).is_absolute() or ".." in PurePosixPath(relative).parts:
                    return False
                normalized = str(PurePosixPath(relative))
                return any((n == normalized or n.endswith("/" + normalized)) and zipped.getinfo(n).file_size > 0 for n in files)
            portable = {}
            edits = sorted((n for n in files if PurePosixPath(n).name == "edit.json"), key=lambda n: len(PurePosixPath(n).parts))
            edit = json.loads(zipped.read(edits[0])) if edits else None
            manifests = sorted((n for n in files if PurePosixPath(n).name == "manifest.json"), key=lambda n: len(PurePosixPath(n).parts))
            if manifests:
                portable = json.loads(zipped.read(manifests[0]))
                asset_by_id = {a.get("id"): a for a in portable.get("assets", []) if isinstance(a, dict)}
                needed = set(portable.get("identity_asset_ids", []))
                needed.update(s.get("base", {}).get("asset_id") for s in portable.get("shots", []) if isinstance(s, dict))
                if edit:
                    needed.update(t["asset_id"] for t in edit.get("audio_tracks", [])
                                  if not t.get("mute") and t.get("asset_id") in asset_by_id)
                needed.discard(None)
                if portable.get("presentation_version") == 1:
                    from presentation_contract import required_artifact_ids
                    needed.update(required_artifact_ids(portable))
                pending = list(needed)
                for aid in pending:
                    for source in asset_by_id.get(aid, {}).get("source_asset_ids", []):
                        if source not in needed:
                            needed.add(source)
                            pending.append(source)
                for aid in needed:
                    if not bundled(asset_by_id.get(aid, {}).get("path")):
                        archive_issues.append("Missing selected/reference asset: " + str(aid))
            if any(PurePosixPath(n).name == "compose.py" for n in files) and not edits:
                archive_issues.append("Default composer needs bundled edit.json")
            if edits:
                from production_contract import selection_issues
                try:
                    from presentation_contract import evidence_asset_ids
                    receipt_data = {}
                    asset_map = {a["id"]: a for a in portable["assets"]}
                    for aid in evidence_asset_ids(portable):
                        path = asset_map[aid]["path"]
                        found = next((n for n in files if n == path or n.endswith("/"+path)), None)
                        if not found:
                            raise ValueError("Missing presentation evidence: "+aid)
                        receipt_data[aid] = json.loads(zipped.read(found))
                    archive_issues.extend(selection_issues(portable, edit, presentation_receipts=receipt_data))
                    actual_edit_hash = hashlib.sha256(json.dumps(edit, sort_keys=True).encode()).hexdigest()
                    if portable.get("edit_commit", {}).get("edit_sha256") != actual_edit_hash:
                        archive_issues.append("Edit differs from committed selection")
                    for asset in portable.get("assets", []):
                        if not asset.get("sha256"): continue
                        matches = [n for n in files if n == asset.get("path") or n.endswith("/" + asset.get("path", ""))]
                        if matches and hashlib.sha256(zipped.read(matches[0])).hexdigest() != asset["sha256"]:
                            archive_issues.append("Bundled asset hash differs: " + asset["id"])
                    if portable.get("presentation_version") == 1 and portable["presentation"]["renderer"]["backend"] == "html_browser":
                        entry = asset_map[portable["presentation"]["renderer"]["entry_asset_id"]]["path"]
                        base = str(PurePosixPath(entry).parent)
                        for aid in portable["presentation"]["renderer"].get("receipt_asset_ids", []):
                            for source in receipt_data[aid].get("sources", []):
                                path = str(PurePosixPath(base)/source["path"])
                                found = next((n for n in files if n == path or n.endswith("/"+path)), None)
                                if not found or hashlib.sha256(zipped.read(found)).hexdigest() != source["sha256"]:
                                    archive_issues.append("Missing/changed frontend input: "+path)
                except (ValueError, TypeError, KeyError) as exc:
                    archive_issues.append("Invalid committed selection: " + str(exc))
                referenced = [s.get("path") for s in edit.get("shots", [])]
                if edit.get("font"):
                    referenced.append(edit["font"])
                if isinstance(edit.get("audio"), dict):
                    referenced.append(edit["audio"].get("path"))
                referenced.extend(a.get("path") for a in edit.get("audio_tracks", []) if a.get("path") and not a.get("mute"))
                for path in referenced:
                    if not bundled(path):
                        archive_issues.append("Missing replay input: " + str(path))
            for item in zipped.infolist():
                name = item.filename
                if name.endswith((".py", ".js", ".ts", ".tsx", ".sh", ".json", ".md")) and item.file_size < 2_000_000:
                    text = zipped.read(item).decode(errors="replace")
                    if re.search(r"https://[^\s\"'<>]+\?[^\s\"'<>]*(?:Signature|Credential|token)=", text, re.I):
                        archive["portability_warnings"].append(name + ": signed URL")
                    if name.endswith((".py", ".js", ".ts", ".tsx", ".sh")) and re.search(r"/(?:Users|workspace|mnt/session)/", text):
                        archive["portability_warnings"].append(name + ": machine path in script")
    checks["source_zip_integrity"] = archive["valid"]
    checks["source_zip_replayable_contents"] = all(archive.get(k, False) for k in
        ("contains_manifest", "contains_executable_source", "contains_replay_instructions"))
    checks["source_zip_portable"] = not archive["portability_warnings"]
    checks["source_zip_selected_assets"] = not archive_issues
    archive["issues"] = archive_issues
    delivery_path = directory / "delivery.json"
    hashes = []
    if delivery_path.exists():
        delivery = json.loads(delivery_path.read_text())
        checks["delivery_complete"] = delivery.get("status") == "complete" and delivery.get("release_ready") is True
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
        declared = [h["filename"] for h in hashes]
        checks["delivery_covers_required_files"] = set(required) - {"delivery.json"} <= set(declared)
        checks["unique_delivery_basenames"] = len(declared) == len(set(declared))
    creative_issues = ["Missing quality-review.json"]
    review_path = directory / "quality-review.json"
    if review_path.is_file() and (directory / "final.mp4").is_file():
        creative_issues = review_issues(json.loads(review_path.read_text()), sha256(directory / "final.mp4"),
                                       manifest.get("brief", {}).get("mandatory_requirements"), final.get("duration_seconds"), manifest.get("presentation") if manifest.get("presentation_version") == 1 else None)
        if manifest.get("presentation_version") == 1:
            from presentation_contract import voice_review_issues
            actual_review = directory/"media-review.json"
            creative_issues.extend(voice_review_issues(manifest, json.loads(actual_review.read_text()) if actual_review.exists() else None, sha256(directory/"final.mp4")))
    report = {"technical_pass": all(checks.values()), "checks": checks, "missing": missing,
              "creative_contract_pass": not creative_issues, "creative_issues": creative_issues,
              "release_ready": all(checks.values()) and not creative_issues and not manifest_issues(manifest),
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
    sys.exit(0 if result["release_ready"] else 1)
