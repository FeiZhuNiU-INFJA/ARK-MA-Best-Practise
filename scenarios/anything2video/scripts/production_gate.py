"""Automatic pre-generation plan validation, independent of media renderers."""
from pathlib import PurePosixPath

from contract import manifest_issues


def routing_issues(manifest):
    """Validate chosen roles and reference dependencies, not creative merit."""
    issues = []
    if type(manifest.get("routing_version")) is not int or manifest["routing_version"] != 1:
        issues.append("routing_version must be 1 for new production plans")
    shots = manifest.get("shots", [])
    if not isinstance(shots, list):
        return issues
    assets = manifest.get("assets", [])
    if not isinstance(assets, list):
        issues.append("assets must be a list")
        assets = []
    asset_by_id = {}
    for asset in assets:
        if isinstance(asset, dict) and isinstance(asset.get("id"), str):
            if asset["id"] in asset_by_id:
                issues.append("duplicate asset id: " + asset["id"])
            asset_by_id[asset["id"]] = asset
    shot_by_id = {}
    for shot in shots:
        if isinstance(shot, dict) and isinstance(shot.get("id"), str) and shot["id"]:
            if shot["id"] in shot_by_id:
                issues.append("duplicate shot id: " + shot["id"])
            shot_by_id[shot["id"]] = shot
        else:
            issues.append("each shot needs a nonempty string id")
    jobs = manifest.get("reference_jobs", [])
    if not isinstance(jobs, list):
        issues.append("reference_jobs must be a list")
        jobs = []
    producers = {}
    job_ids = set()
    for index, job in enumerate(jobs):
        label = f"reference_jobs[{index}]"
        if not isinstance(job, dict):
            issues.append(label + " must be an object")
            continue
        jid = job.get("id")
        if not isinstance(jid, str) or not jid:
            issues.append(label + " needs a nonempty id")
            jid = None
        elif jid in job_ids or jid in shot_by_id:
            issues.append(label + " id must be unique across jobs and shots")
        else:
            job_ids.add(jid)
        if job.get("producer") not in ("blender", "code"):
            issues.append(label + " producer must be blender or code")
        aid = job.get("output_asset_id")
        asset = asset_by_id.get(aid) if isinstance(aid, str) else None
        if not asset or asset.get("kind") != "video" or asset.get("usage") != "reference_only":
            issues.append(label + " output must name a video asset with usage=reference_only")
        if isinstance(aid, str):
            if aid in producers:
                issues.append(label + " output asset already has a producer")
            producers[aid] = job
        count, fps = job.get("total_frames"), job.get("fps")
        if type(count) is not int or count <= 0:
            issues.append(label + " needs positive total_frames")
        if type(fps) not in (int, float) or fps <= 0:
            issues.append(label + " needs positive fps")
        for key in ("preserve", "replace"):
            values = job.get(key)
            if not isinstance(values, list) or not values or not all(
                    isinstance(value, str) and value.strip() for value in values):
                issues.append(label + " needs a nonempty " + key + " constraint list")
        events = job.get("events")
        if not isinstance(events, list) or not events:
            issues.append(label + " needs timed action/camera events")
        else:
            for event in events:
                if (not isinstance(event, dict)
                        or type(event.get("frame")) is not int
                        or type(count) is not int
                        or not 0 <= event["frame"] < count
                        or not isinstance(event.get("action"), str)
                        or not event["action"].strip()
                        or type(event.get("tolerance_frames")) is not int
                        or event["tolerance_frames"] < 0):
                    issues.append(label + " events need valid frame, action and tolerance_frames")
        consumers = job.get("consumer_shot_ids")
        if not isinstance(consumers, list) or not consumers:
            issues.append(label + " needs consumer_shot_ids")
            continue
        for sid in consumers:
            shot = shot_by_id.get(sid) if isinstance(sid, str) else None
            if not shot:
                issues.append(label + " has an unknown consumer shot")
                continue
            deps = shot.get("dependencies")
            if not isinstance(deps, list) or jid not in deps:
                issues.append(label + " consumer must depend on the reference job id")
            refs = shot.get("reference_inputs", [])
            if not isinstance(refs, list) or not any(
                    isinstance(ref, dict) and ref.get("asset_id") == aid
                    and ref.get("purpose") in ("motion", "camera") for ref in refs):
                issues.append(label + " consumer must attach its output as motion/camera reference")
    for index, shot in enumerate(shots):
        if not isinstance(shot, dict):
            continue
        label = f"shots[{index}]"
        routing = shot.get("routing")
        if not isinstance(routing, dict):
            issues.append(label + " needs routing decisions for blender/code/seedance")
            routing = {}
        for key, allowed in (
                ("blender", ("none", "final", "reference", "both")),
                ("code", ("none", "overlay", "scene", "reference", "mixed")),
                ("seedance", ("none", "direct", "motion_guided"))):
            if routing.get(key) not in allowed:
                issues.append(label + ".routing." + key + " must be one of " + "/".join(allowed))
        refs = shot.get("reference_inputs", [])
        if not isinstance(refs, list):
            issues.append(label + " reference_inputs must be a list")
            refs = []
        motion_refs = []
        for ref in refs:
            if not isinstance(ref, dict):
                issues.append(label + " reference_inputs entries must be objects")
                continue
            aid = ref.get("asset_id")
            asset = asset_by_id.get(aid) if isinstance(aid, str) else None
            if not asset:
                issues.append(label + " reference input must name a registered asset")
            if ref.get("purpose") not in ("identity", "motion", "camera", "composition"):
                issues.append(label + " reference input needs a supported purpose")
            if ref.get("purpose") in ("motion", "camera"):
                if not asset or asset.get("kind") != "video":
                    issues.append(label + " motion/camera reference must be a video, not a first-frame image")
                else:
                    motion_refs.append(aid)
            if isinstance(aid, str) and aid in producers:
                consumers = producers[aid].get("consumer_shot_ids", [])
                if not isinstance(consumers, list) or shot.get("id") not in consumers:
                    issues.append(label + " is missing from its reference job consumers")
        if routing.get("seedance") == "motion_guided" and not motion_refs:
            issues.append(label + " motion_guided generation requires a motion/camera video reference")
        if any(aid in producers for aid in motion_refs) and routing.get("seedance") != "motion_guided":
            issues.append(label + " blockout consumption needs seedance=motion_guided")
        for producer, roles in (("blender", ("reference", "both")), ("code", ("reference",))):
            if routing.get(producer) in roles and not any(
                    producers.get(aid, {}).get("producer") == producer for aid in motion_refs):
                issues.append(label + " reference role needs a connected " + producer + " reference job")
        base = shot.get("base")
        if isinstance(base, dict):
            aid = base.get("asset_id")
            if isinstance(aid, str) and asset_by_id.get(aid, {}).get("usage") == "reference_only":
                issues.append(label + " cannot use a reference-only asset as final footage")
    return issues


def plan_issues(manifest):
    issues = manifest_issues(manifest)
    if not isinstance(manifest, dict):
        return issues
    issues.extend(routing_issues(manifest))
    requirements = manifest.get("source_requirements", [])
    if not isinstance(requirements, list):
        issues.append("source_requirements must be a list")
    else:
        paths = set()
        declared_assets = manifest.get("assets")
        declared_assets = declared_assets if isinstance(declared_assets, list) else []
        asset_ids = {a.get("id") for a in declared_assets
                     if isinstance(a, dict) and isinstance(a.get("id"), str)}
        for index, requirement in enumerate(requirements):
            label = f"source_requirements[{index}]"
            if not isinstance(requirement, dict):
                issues.append(label + " must be an object")
                continue
            path = requirement.get("output_path")
            if not isinstance(path, str) or not path.strip() or ".." in PurePosixPath(path).parts:
                issues.append(label + " needs a safe output_path")
            elif path in paths:
                issues.append(label + " repeats an output_path")
            else:
                paths.add(path)
            duration = requirement.get("duration_seconds")
            if type(duration) not in (int, float) or duration <= 0:
                issues.append(label + " needs a positive raw duration_seconds")
            identities = requirement.get("identity_asset_ids", [])
            if not isinstance(identities, list) or any(
                    not isinstance(aid, str) or aid not in asset_ids for aid in identities):
                issues.append(label + " identity_asset_ids must name registered assets")
    shots = manifest.get("shots", [])
    if not isinstance(shots, list):
        return issues
    for index, shot in enumerate(shots):
        if not isinstance(shot, dict):
            continue
        for field in ("purpose", "action"):
            if not shot.get(field):
                issues.append(f"shots[{index}] needs a concrete {field}")
        for layer in shot.get("overlays", []) if isinstance(shot.get("overlays", []), list) else []:
            if not isinstance(layer, dict):
                issues.append(f"shots[{index}] overlays must be objects")
                continue
            start, end = layer.get("start_frame"), layer.get("end_frame")
            shot_start, shot_end = shot.get("start_frame"), shot.get("end_frame")
            if (type(start) is not int or type(end) is not int
                    or type(shot_start) is not int or type(shot_end) is not int
                    or not shot_start <= start < end <= shot_end):
                issues.append(f"shots[{index}] overlay ranges must lie inside their shot")
    return issues


def is_media_generation(name):
    return name.lower().replace("_", "") in {
        "genimage", "genvideo", "imagegenerate", "videogenerate"}


def _matches_asset_path(submitted, planned):
    """Allow a runtime prefix for a relative planned path, not a new basename."""
    if not isinstance(submitted, str) or not isinstance(planned, str):
        return False
    if not submitted.strip() or not planned.strip():
        return False
    actual, expected = PurePosixPath(submitted), PurePosixPath(planned)
    if ".." in actual.parts or ".." in expected.parts:
        return False
    if expected.is_absolute():
        return actual == expected
    return bool(expected.parts) and actual.parts[-len(expected.parts):] == expected.parts


def video_submission_issues(event, plan):
    """Check the current MA ref_videos/ref_images adapter against the saved route.

    This checks attachments, not file contents or the provider's use of them.
    Mixed generation plans must identify output paths so a direct shot remains
    distinguishable from a motion-guided one.
    """
    if event.get("name", "").lower().replace("_", "") not in ("genvideo", "videogenerate"):
        return []
    shots = [shot for shot in plan.get("shots", [])
             if shot.get("routing", {}).get("seedance") in ("direct", "motion_guided")]
    if not any(shot["routing"]["seedance"] == "motion_guided" for shot in shots):
        return []
    data = event.get("input", {})
    if not isinstance(data, dict):
        return ["Video-generation input must be an object."]
    assets = {asset["id"]: asset for asset in plan.get("assets", [])
              if isinstance(asset, dict) and isinstance(asset.get("id"), str)}
    if len(shots) == 1:
        target = shots[0]
    else:
        matches = []
        for shot in shots:
            base = shot.get("base", {})
            if not isinstance(base, dict):
                base = {}
            asset_id = base.get("asset_id")
            asset = assets.get(asset_id, {}) if isinstance(asset_id, str) else {}
            output = base.get("output_path") or asset.get("path")
            if _matches_asset_path(data.get("output_path"), output):
                matches.append(shot)
        if len(matches) != 1:
            return ["Cannot map this video call to one planned shot. Submit a plan with "
                    "distinct base.output_path (or output asset paths) for video shots, "
                    "then use that output_path in the call."]
        target = matches[0]
    if target["routing"]["seedance"] != "motion_guided":
        return []
    issues = []
    for ref in target.get("reference_inputs", []):
        purpose = ref.get("purpose")
        if purpose not in ("motion", "camera", "identity"):
            continue
        asset = assets.get(ref["asset_id"], {})
        field = "ref_videos" if purpose in ("motion", "camera") else "ref_images"
        paths = data.get(field)
        if (not isinstance(paths, list) or not paths
                or not any(_matches_asset_path(path, asset.get("path")) for path in paths)):
            issues.append(f"{target['id']} requires asset {ref['asset_id']} in {field}; "
                          "attach its planned file path, not a filename in prompt text.")
    return issues


def source_submission_issues(event, plan):
    """Keep raw-source requirements distinct from edited timeline spans."""
    if event.get("name", "").lower().replace("_", "") not in ("genvideo", "videogenerate"):
        return []
    requirements = plan.get("source_requirements")
    if not requirements:
        return []
    data = event.get("input", {})
    if not isinstance(data, dict):
        return ["Video-generation input must be an object."]
    matches = [r for r in requirements
               if _matches_asset_path(data.get("output_path"), r.get("output_path"))]
    if len(matches) != 1:
        return ["Video output must match exactly one declared source_requirements entry."]
    target = matches[0]
    issues = []
    if data.get("duration") != target.get("duration_seconds"):
        issues.append(f"Raw source {target['output_path']} needs "
                      f"{target['duration_seconds']} seconds; do not use its edited hold duration.")
    assets = {a["id"]: a for a in plan.get("assets", []) if isinstance(a, dict) and "id" in a}
    for ref_id in target.get("identity_asset_ids", []):
        asset = assets.get(ref_id, {})
        references = data.get("ref_images")
        if not isinstance(references, list) or not any(
                _matches_asset_path(path, asset.get("path")) for path in references):
            issues.append(f"Raw source must attach identity asset {ref_id} in ref_images.")
    return issues


def action_response(event, plan):
    """Return (event reply, accepted manifest); no human approval involved."""
    if event.get("type") == "agent.custom_tool_use" and event.get("name") == "submit_production_plan":
        candidate = event.get("input", {}).get("manifest")
        issues = plan_issues(candidate)
        import json
        content = {"accepted": not issues, "issues": issues,
                   "scope": "Structural plan validation; actual execution and aesthetics require QA."}
        return {"type": "user.custom_tool_result", "custom_tool_use_id": event["id"],
                "is_error": bool(issues), "content": [{"type": "text", "text": json.dumps(content)}]}, (
                    candidate if not issues else None)
    if event.get("type") == "agent.tool_use" and is_media_generation(event.get("name", "")):
        submission_issues = (
            video_submission_issues(event, plan) + source_submission_issues(event, plan)
            if plan is not None else [])
        accepted = plan is not None and not submission_issues
        reply = {"type": "user.tool_confirmation", "tool_use_id": event["id"],
                 "result": "allow" if accepted else "deny"}
        if submission_issues:
            reply["deny_message"] = (
                "Automatic production check: " + " ".join(submission_issues)
                + " Preserve the accepted source and motion constraints. If a reference cannot be "
                  "completed, report that branch as partial; do not silently switch to direct generation."
            )
        elif not accepted:
            reply["deny_message"] = (
                "Automatic production check: save and submit the schema 2 manifest with "
                "submit_production_plan first. Include routing_version=1, per-shot routing "
                "roles, contiguous shots, purpose/action, base, overlays and route_reason. "
                "For blockouts connect reference_jobs, assets and consumer reference_inputs. "
                "Fix returned errors, then retry."
            )
        return reply, plan
    return None, plan
