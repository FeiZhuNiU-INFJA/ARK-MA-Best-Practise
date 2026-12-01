#!/usr/bin/env python3
"""Validate the shared, renderer-independent manifest contract."""
import argparse
import json


SCHEMA_VERSION = "2"


def submission_manifest(plan):
    """Supply the current format only when a submitted draft omits it."""
    if isinstance(plan, dict) and "schema_version" not in plan:
        return dict(plan, schema_version=SCHEMA_VERSION)
    return plan


def manifest_issues(manifest):
    if not isinstance(manifest, dict):
        return ["manifest must be an object"]
    issues = []
    if str(manifest.get("schema_version")) != SCHEMA_VERSION:
        issues.append(f"schema_version must be '{SCHEMA_VERSION}'")
    if not isinstance(manifest.get("brief"), dict):
        issues.append("brief must be an object")
    canvas = manifest.get("canvas")
    if not isinstance(canvas, dict) or not all(
            isinstance(canvas.get(k), int) and canvas[k] > 0 and canvas[k] % 2 == 0
            for k in ("width", "height")):
        issues.append("canvas must contain positive even integer width and height")
    fps, total = manifest.get("fps"), manifest.get("total_frames")
    if not isinstance(fps, (int, float)) or fps <= 0:
        issues.append("fps must be a positive number at manifest root")
    if not isinstance(total, int) or total <= 0:
        issues.append("total_frames must be a positive integer at manifest root")
    shots = manifest.get("shots")
    if not isinstance(shots, list) or not shots:
        issues.append("shots must be a nonempty list")
        return issues
    cursor = 0
    for index, shot in enumerate(shots):
        if not isinstance(shot, dict):
            issues.append(f"shots[{index}] must be an object")
            continue
        start, end = shot.get("start_frame"), shot.get("end_frame")
        if not isinstance(start, int) or not isinstance(end, int) or not 0 <= start < end:
            issues.append(f"shots[{index}] needs integer start_frame/end_frame in [start,end) form")
        elif start != cursor:
            issues.append(f"shots[{index}] must start at frame {cursor}")
        if isinstance(end, int):
            cursor = end
        if not shot.get("base"):
            issues.append(f"shots[{index}] needs base asset/technique")
        if not shot.get("route_reason"):
            issues.append(f"shots[{index}] needs route_reason")
        overlays = shot.get("overlays", [])
        if not isinstance(overlays, list):
            issues.append(f"shots[{index}].overlays must be a list")
    if isinstance(total, int) and cursor != total:
        issues.append("shot timeline must end at total_frames")
    from production_contract import workflow_issues
    try:
        issues.extend(workflow_issues(manifest))
    except (TypeError, KeyError, ValueError, AttributeError):
        issues.append("Malformed production contract fields")
    return issues


def plan_issues(plan):
    if not isinstance(plan, dict):
        return ["manifest must be an object"]
    issues = manifest_issues(submission_manifest(plan))
    brief = plan.get("brief", {})
    if not isinstance(brief, dict):
        return issues + ["brief must be an object"]
    for key in ("original_request", "task_type", "subject", "audience", "objective", "mandatory_requirements"):
        if not brief.get(key):
            issues.append("brief needs " + key)
    requirements = brief.get("mandatory_requirements")
    if not isinstance(requirements, list) or not requirements or not all(isinstance(r, str) and r for r in requirements):
        issues.append("mandatory_requirements must be a nonempty list of exact requirement strings")
    claims = brief.get("verified_claims")
    if not isinstance(claims, list):
        issues.append("verified_claims must be a list; empty is allowed for concept ads")
    else:
        for claim in claims:
            if not isinstance(claim, dict) or not claim.get("text") or not claim.get("source"):
                issues.append("claims need text and an authoritative source")
    shots = plan.get("shots", [])
    if brief.get("task_type") == "advertisement" and brief.get("use_ad_structure") is True and isinstance(shots, list) and shots:
        roles = {s.get("ad_role") for s in shots if isinstance(s, dict)}
        if not {"hook", "benefit", "cta"} <= roles:
            issues.append("timeline needs hook, benefit and cta shots")
        if not isinstance(shots[0], dict) or shots[0].get("ad_role") != "hook":
            issues.append("first shot must be hook")
        if not isinstance(shots[-1], dict) or shots[-1].get("ad_role") != "cta":
            issues.append("last shot must be cta")
    if isinstance(shots, list):
        for index, shot in enumerate(shots):
            if not isinstance(shot, dict):
                continue
            if not shot.get("action") or not shot.get("visual_contract"):
                issues.append(f"shots[{index}] needs visible action and visual_contract")
            overlays = shot.get("overlays", [])
            if not isinstance(overlays, list):
                continue
            for overlay in overlays:
                if not isinstance(overlay, dict) or (overlay.get("text") and overlay.get("renderer") != "code"):
                    issues.append("exact-text overlays must use renderer=code")
    audio = plan.get("audio", {})
    if not isinstance(audio, dict) or audio.get("mode") not in ("required", "optional", "silent"):
        issues.append("Declare audio.mode=required/optional/silent from the actual user requirement")
    if not isinstance(plan.get("assets", []), list) or not isinstance(plan.get("identity_asset_ids", []), list):
        issues.append("assets and identity_asset_ids must be lists")
    jobs = plan.get("generation_jobs", [])
    if not isinstance(jobs, list):
        issues.append("generation_jobs must be a list")
    else:
        ids, paths = set(), set()
        for job in jobs:
            if not isinstance(job, dict) or not isinstance(job.get("id"), str) or job.get("kind") not in ("image", "video", "mesh", "audio"):
                issues.append("generation_jobs require id and kind=image/video/mesh/audio")
                continue
            if job["id"] in ids:
                issues.append("Duplicate generation job id")
            ids.add(job["id"])
            outputs = job.get("output_paths")
            if not isinstance(outputs, list) or not outputs or not all(isinstance(p, str) and p for p in outputs):
                issues.append("generation jobs need output_paths for bounded candidate attempts")
                continue
            if paths.intersection(outputs):
                issues.append("Generation output paths must be unique across jobs")
            paths.update(outputs)
    return issues


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest")
    parser.add_argument("--plan", action="store_true", help="检查首版或修订制作计划")
    args = parser.parse_args()
    with open(args.manifest, encoding="utf-8") as source:
        data = json.load(source)
    issues = plan_issues(data) if args.plan else manifest_issues(data)
    print(json.dumps({"valid": not issues, "issues": issues}, ensure_ascii=False))
    raise SystemExit(bool(issues))
