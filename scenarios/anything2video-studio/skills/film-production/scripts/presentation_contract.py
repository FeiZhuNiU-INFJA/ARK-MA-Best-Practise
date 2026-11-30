"""Task-appropriate narration and executable-renderer evidence for new films."""
import math
from pathlib import PurePosixPath
import re


def enabled(plan):
    return isinstance(plan, dict) and plan.get("presentation_version") == 1


def presentation_issues(plan):
    if not enabled(plan):
        return []
    issues = []
    p = plan.get("presentation", {})
    if not isinstance(p, dict):
        return ["presentation must be an object"]
    n, renderer = p.get("narration", {}), p.get("renderer", {})
    assets = {a.get("id"): a for a in plan.get("assets", []) if isinstance(a, dict)}
    if not p.get("format") or not isinstance(n, dict) or n.get("mode") not in ("required", "none"):
        return ["Declare presentation.format and narration.mode=required/none"]
    explanatory = plan.get("brief", {}).get("task_type") in ("explainer", "project_introduction", "tutorial") or p["format"] == "narrated_explainer"
    if n["mode"] == "none":
        quote = n.get("user_opt_out_quote")
        if explanatory and (not isinstance(quote, str) or not quote.strip() or quote not in plan.get("brief", {}).get("original_request", "")):
            issues.append("Explanatory films need narration unless an exact user opt-out quote is recorded")
        if not n.get("reason"):
            issues.append("Record the task-specific reason for no narration")
    else:
        if plan.get("audio", {}).get("mode") != "required":
            issues.append("Narration requires audio.mode=required")
        scripts = n.get("script_asset_ids", [n.get("script_asset_id")])
        if n.get("source") not in ("tts", "provided", "native") or not isinstance(scripts, list) or not scripts or not all(i in assets for i in scripts):
            issues.append("Narration requires source and a registered script/transcript asset")
        caption_mode = n.get("captions_mode", "burned_in")
        if caption_mode not in ("burned_in", "sidecar", "none"):
            issues.append("Declare narration captions_mode=burned_in/sidecar/none")
        for key in ("speech_asset_ids", "captions_asset_ids") if caption_mode != "none" else ("speech_asset_ids",):
            ids = n.get(key)
            if not isinstance(ids, list) or not ids or not all(i in assets for i in ids):
                issues.append("Narration requires registered " + key)
        if n.get("source") == "tts":
            ids = n.get("receipt_asset_ids")
            if not n.get("provider") or not isinstance(ids, list) or not ids or not all(i in assets for i in ids):
                issues.append("TTS requires provider and registered receipt_asset_ids")
        if n.get("caption_timing_source") not in (None, "provider", "external"):
            issues.append("字幕时间来源应为 provider 或 external")
    if not isinstance(renderer, dict) or not renderer.get("backend") or not renderer.get("reason"):
        issues.append("Record presentation.renderer backend and task-specific rationale")
    elif renderer["backend"] == "html_browser":
        preflight_id = renderer.get("preflight_asset_id")
        if not isinstance(preflight_id, str) or preflight_id not in assets:
            issues.append("Frontend route requires an actual browser preflight asset")
        else:
            preflight = assets[preflight_id]
            sha256 = preflight.get("sha256")
            if not isinstance(sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", sha256):
                issues.append(
                    f"浏览器预检资产 {preflight_id} 缺少有效的 SHA-256。"
                    "请先将实际预检 JSON 发布到 A2V_OUTPUT_DIR，再将发布文件的 SHA-256（64 位小写十六进制）写入该资产的 sha256。"
                )
    if isinstance(renderer, dict):
        for shot in plan.get("shots", []):
            base = shot.get("base") if isinstance(shot, dict) else None
            if isinstance(base, dict) and base.get("producer") == "code":
                if base.get("backend", renderer.get("backend")) not in ("html_browser", "remotion", "manim", "blender"):
                    issues.append(f"代码镜头 {shot.get('id')} 需要渲染后端 html_browser、remotion、manim 或 blender")
    if isinstance(renderer, dict) and renderer.get("backend") == "html_browser" and renderer.get("entry_asset_id") not in assets:
        issues.append("Register the actual HTML entry source asset")
    if isinstance(renderer, dict):
        receipt_ids = renderer.get("receipt_asset_ids", [])
        if not isinstance(receipt_ids, list) or not all(isinstance(i, str) for i in receipt_ids):
            issues.append("presentation.renderer.receipt_asset_ids 应为资产 ID 数组")
        else:
            for aid in receipt_ids:
                asset = assets.get(aid, {})
                name = asset.get("published_basename") or asset.get("path")
                if not isinstance(name, str) or PurePosixPath(name).suffix != ".json":
                    issues.append(f"渲染收据 {aid} 应指向已登记的 JSON；媒体文件登记为渲染产物")
    return issues


def voice_review_issues(plan, report, expected_hash):
    if not enabled(plan) or plan["presentation"]["narration"]["mode"] != "required":
        return []
    if not isinstance(report, dict) or report.get("reviewed_sha256") != expected_hash or report.get("coverage_complete") is not True:
        return ["Perform real review_media on the final narrated video"]
    findings = [c.get("findings", {}) for c in report.get("chunks", [])]
    if not any(f.get("speech_present") is True and f.get("heard_speech_excerpt") for f in findings):
        return ["Actual final audio review did not verify spoken narration"]
    if plan["presentation"]["narration"].get("captions_mode", "burned_in") == "burned_in" and not any(isinstance(f.get("caption_speech_sync"), dict) and f["caption_speech_sync"].get("observed") is True for f in findings):
        return ["Actual final audio/video review did not verify narration-caption alignment"]
    return []


def evidence_asset_ids(plan):
    if not enabled(plan):
        return []
    p = plan["presentation"]; n = p["narration"]; r = p["renderer"]
    ids = list(n.get("receipt_asset_ids", [])) + list(r.get("receipt_asset_ids", []))
    if r.get("preflight_asset_id"):
        ids.append(r["preflight_asset_id"])
    ids.extend(a["audio_receipt_asset_id"] for a in plan.get("assets", [])
               if a.get("source") == "doubao_audio" and a.get("status") == "accepted"
               and isinstance(a.get("audio_receipt_asset_id"), str))
    return sorted(set(ids))


def required_artifact_ids(plan):
    if not enabled(plan):
        return []
    p = plan["presentation"]; n = p["narration"]; r = p["renderer"]
    ids = evidence_asset_ids(plan)
    if n["mode"] == "required":
        ids += n["speech_asset_ids"]+n.get("captions_asset_ids", [])+n.get("script_asset_ids", [n.get("script_asset_id")])
    if r.get("entry_asset_id"):
        ids.append(r["entry_asset_id"])
    return sorted(set(ids))


def adoption_issues(plan, edit, receipts):
    if not enabled(plan):
        return []
    issues = presentation_issues(plan)
    if issues:
        return issues
    p = plan["presentation"]; n = p["narration"]; r = p["renderer"]
    assets = {a["id"]: a for a in plan["assets"]}
    for track in edit.get("audio_tracks", []):
        asset = assets.get(track.get("asset_id"), {})
        if track.get("mute") or asset.get("source") != "doubao_audio":
            continue
        rid = asset.get("audio_receipt_asset_id")
        evidence = assets.get(rid, {})
        receipt = receipts.get(rid, {})
        if (evidence.get("status") != "accepted" or not re.fullmatch("[0-9a-f]{64}", str(evidence.get("sha256", "")))
                or not asset.get("sha256") or receipt.get("audio_sha256") != asset["sha256"]
                or receipt.get("status") != "completed" or receipt.get("provider") != "doubao_audio"
                or receipt.get("full_decode_pass") is not True or receipt.get("role") != track.get("role")
                or track.get("path") != asset.get("path")):
            issues.append("采用的豆包独立音轨需要真实、哈希匹配的音频与收据：" + asset["id"])
    if n["mode"] == "required":
        required_ids = n["speech_asset_ids"]+n.get("captions_asset_ids", [])+n.get("receipt_asset_ids", [])+n.get("script_asset_ids", [n.get("script_asset_id")])
        for aid in required_ids:
            if assets[aid].get("status") != "accepted" or not re.fullmatch("[0-9a-f]{64}", str(assets[aid].get("sha256", ""))):
                issues.append("Accept/hash the actual narration artifact before edit commit: " + aid)
        if edit.get("audio_mode") == "silent":
            issues.append("Required narration cannot use a silent edit")
        tracks = []
        shots = {s.get("shot_id"): s for s in edit["shots"]}
        for a in edit.get("audio_tracks", []):
            if a.get("mute") or a.get("role") not in ("narration", "dialogue"):
                continue
            track = dict(a)
            if a.get("shot_id") in shots:
                shot = shots[a["shot_id"]]
                track.update(asset_id=shot.get("asset_id"), path=shot.get("path"), source_start=shot.get("source_start", 0), frames=shot["frames"]-shot.get("freeze_tail_frames", 0), playback_rate=shot.get("playback_rate", 1))
            tracks.append(track)
        for aid in n["speech_asset_ids"]:
            asset = assets[aid]
            adopted = [t for t in tracks if t.get("asset_id") == aid and t.get("path") == asset.get("path")]
            if not adopted:
                issues.append("Adopt the required speech as a narration/dialogue track: " + aid)
            elif any(t.get("loop") or t.get("playback_rate", 1) != 1 for t in adopted):
                issues.append("Narration must use measured natural-rate speech, without loops or edit-time speedup")
        if n.get("source") == "tts":
            speech_hashes = {assets[i].get("sha256"): i for i in n["speech_asset_ids"]}
            covered = set()
            for aid in n["receipt_asset_ids"]:
                receipt = receipts.get(aid, {})
                sid = speech_hashes.get(receipt.get("audio_sha256"))
                script_hashes = {assets[i].get("sha256") for i in n.get("script_asset_ids", [n.get("script_asset_id")])}
                caption_mode = n.get("captions_mode", "burned_in")
                external = n.get("caption_timing_source") == "external"
                full_audio = (n["provider"] == "doubao_tts" and (caption_mode == "none" or external)
                              and receipt.get("timing_source") == "decoded_full_audio")
                if (receipt.get("status") != "completed" or receipt.get("provider") != n["provider"] or not sid
                        or receipt.get("text_sha256") not in script_hashes or receipt.get("full_decode_pass") is not True
                        or (not full_audio and receipt.get("text_alignment_verified") is not True)):
                    issues.append("Use an actual hash-matched TTS receipt: " + aid); continue
                covered.add(sid)
                if caption_mode != "none" and not external and receipt.get("captions_sha256") not in {assets[i].get("sha256") for i in n["captions_asset_ids"]}:
                    issues.append("Caption asset must match provider-timed TTS output")
                end, start = receipt.get("last_spoken_end_seconds"), receipt.get("first_spoken_start_seconds")
                if full_audio:
                    end, start = receipt.get("duration_seconds"), 0
                if type(end) not in (int, float) or type(start) not in (int, float) or not math.isfinite(end) or not 0 <= start < end:
                    issues.append("TTS receipt needs actual first/last spoken times"); continue
                if not any(t.get("source_start", 0) <= start+1/plan["fps"] and t.get("source_start", 0)+t.get("frames", 0)/plan["fps"] >= end-1/plan["fps"] for t in tracks if t.get("asset_id") == sid):
                    issues.append("Adopted narration truncates the measured script: " + sid)
            if covered != set(n["speech_asset_ids"]):
                issues.append("Every required speech asset needs actual TTS provenance")
    if r["backend"] == "html_browser":
        for aid in [r["preflight_asset_id"], r["entry_asset_id"]]+r.get("receipt_asset_ids", []):
            if not re.fullmatch("[0-9a-f]{64}", str(assets.get(aid, {}).get("sha256", ""))):
                issues.append("Hash the actual frontend evidence artifact: " + aid)
        preflight = receipts.get(r["preflight_asset_id"], {})
        if preflight.get("backend") != "html_browser" or preflight.get("ready") is not True or not preflight.get("browser_version") or not re.fullmatch("[0-9a-f]{64}", str(preflight.get("actual_render_sha256", ""))):
            issues.append("Use actual Chromium preflight evidence")
        frontend = {a.get("sha256") for a in assets.values() if a.get("source") == "html_browser" and a.get("status") == "accepted" and any(s.get("asset_id") == a["id"] for s in edit["shots"])}
        reports = [receipts.get(aid, {}) for aid in r.get("receipt_asset_ids", [])]
        entry = assets[r["entry_asset_id"]]
        for report in reports:
            if not any(s.get("path") == report.get("entry") and s.get("sha256") == entry.get("sha256") for s in report.get("sources", [])):
                issues.append("Frontend render receipt does not match the actual HTML entry")
        proven = {v.get("output_sha256") for v in reports if v.get("backend") == "html_browser" and v.get("status") == "completed" and v.get("determinism_probe_pass") is True and v.get("frame_clock") == "integer_frame" and v.get("offline_assets_only") is True}
        if not frontend or not frontend <= proven:
            issues.append("Adopt actual frontend output with its matching render receipt")
    return issues
