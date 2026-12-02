"""Workflow 2: entities, reference authority, observed selection and edit mapping."""
import hashlib
import json
import math
import re


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def identity_refs(plan, entity_ids=None):
    return sorted({b["asset_id"] for b in plan.get("reference_bindings", [])
                   if isinstance(b, dict) and isinstance(b.get("asset_id"), str) and "identity" in b.get("controls", []) and
                   (entity_ids is None or b.get("entity_id") in entity_ids)})


def reference_signature(plan):
    ids = set(identity_refs(plan))
    ids.update(b.get("asset_id") for b in plan.get("reference_bindings", []) if isinstance(b, dict))
    ids.update(f.get("evidence_asset_id") for e in plan.get("entities", []) for f in e.get("locked_features", []))
    return hashlib.sha256(json.dumps({
        "entities": plan.get("entities", []), "bindings": plan.get("reference_bindings", []),
        "assets": [(a.get("id"), a.get("path"), a.get("sha256")) for a in plan.get("assets", []) if a.get("id") in ids]
    }, sort_keys=True).encode()).hexdigest()


def workflow_issues(plan):
    if plan.get("workflow_version", 2) != 2:
        return ["Unsupported production workflow; submit a plan using the current contract"]
    issues = []
    if not finite(plan.get("fps")) or plan["fps"] <= 0:
        issues.append("Production plan fps must be finite positive number")
    entities = plan.get("entities")
    assets = plan.get("assets", [])
    if not isinstance(entities, list) or not isinstance(assets, list):
        return ["Production plan requires entities and assets lists"]
    entity_map, asset_map, features = {}, {}, set()
    for a in assets:
        if not isinstance(a, dict) or not a.get("id") or not a.get("path"):
            issues.append("assets require id/path"); continue
        if a["id"] in asset_map:
            issues.append("Duplicate asset id: " + a["id"])
        asset_map[a["id"]] = a
    for a in asset_map.values():
        sources = a.get("source_asset_ids", [])
        if not isinstance(sources, list) or not all(
                isinstance(source, str) and source in asset_map and source != a["id"] for source in sources):
            issues.append("Asset source_asset_ids must name registered source assets: " + a["id"])
    for e in entities:
        if not isinstance(e, dict) or not isinstance(e.get("id"), str) or not e["id"] or ":" in e["id"] or not e.get("kind") or not e.get("identity_version"):
            issues.append("entities require id/kind/identity_version"); continue
        if e["id"] in entity_map:
            issues.append("Duplicate entity id: " + e["id"])
        entity_map[e["id"]] = e
        locks = e.get("locked_features")
        if not isinstance(locks, list):
            issues.append("entity needs locked_features list"); continue
        for f in locks:
            if not isinstance(f, dict) or not f.get("id") or not f.get("description") or f.get("evidence_asset_id") not in asset_map:
                issues.append("locked feature requires id/description/registered evidence_asset_id"); continue
            key = e["id"] + ":" + f["id"]
            if key in features:
                issues.append("Duplicate locked feature: " + key)
            features.add(key)
    bindings = plan.get("reference_bindings")
    authorities = {}
    if not isinstance(bindings, list):
        issues.append("Production plan requires reference_bindings list"); bindings = []
    for b in bindings:
        if not isinstance(b, dict) or b.get("entity_id") not in entity_map or b.get("asset_id") not in asset_map:
            issues.append("reference binding needs registered entity/asset"); continue
        controls, forbids = b.get("controls"), b.get("forbids")
        if not isinstance(controls, list) or not controls or not isinstance(forbids, list):
            issues.append("reference binding needs controls and forbids lists"); continue
        if set(controls) & set(forbids) or not set(controls + forbids) <= {"identity", "state", "motion", "camera", "style", "audio"}:
            issues.append("Invalid/conflicting reference dimensions")
        for dimension in controls:
            key = (b["entity_id"], dimension)
            if key in authorities:
                issues.append("Only one authority per entity/dimension: " + ":".join(key))
            authorities[key] = b["asset_id"]
        if set(controls) & {"motion", "camera"} and "identity" not in controls and "identity" not in forbids:
            issues.append("Motion/camera donor must explicitly forbid identity transfer")
    for eid, e in entity_map.items():
        if e.get("locked_features") and (eid, "identity") not in authorities:
            issues.append("Persistent entity needs identity authority: " + eid)
    expected = identity_refs(dict(plan, reference_bindings=bindings))
    if sorted(plan.get("identity_asset_ids", [])) != expected:
        issues.append("identity_asset_ids must equal identity binding assets")
    for aid in expected:
        a = asset_map.get(aid, {})
        if a.get("status") != "accepted" or not re.fullmatch("[0-9a-f]{64}", str(a.get("sha256", ""))):
            issues.append("Identity authority requires accepted asset and SHA-256: " + aid)
    shots = plan.get("shots", [])
    shot_ids = {s.get("id") for s in shots if isinstance(s, dict)}
    if len(shot_ids) != len(shots) or None in shot_ids:
        issues.append("Shots require unique IDs")
    graph = {}
    for s in shots:
        if not isinstance(s, dict):
            continue
        if "native_action_audio" in s and type(s["native_action_audio"]) is not bool:
            issues.append("native_action_audio must be boolean")
        ids = s.get("entity_ids")
        if not isinstance(ids, list) or not set(ids) <= set(entity_map):
            issues.append("Shot requires registered entity_ids"); ids = []
        for key in ("duration_reason", "cut_motivation"):
            if not s.get(key): issues.append("Shot needs " + key)
        v = s.get("visual_contract", {})
        if not isinstance(v, dict):
            issues.append("visual_contract must be object"); continue
        for key in ("entry_state", "exit_state", "camera_intent"):
            if not isinstance(v.get(key), str) or not v[key]: issues.append("visual_contract needs " + key)
        if not isinstance(v.get("action_phases"), list) or not v["action_phases"] or not all(isinstance(p, str) and p for p in v["action_phases"]):
            issues.append("visual_contract needs observable action_phases")
        visibility = v.get("critical_visibility", [])
        if not isinstance(visibility, list):
            issues.append("critical_visibility must be a list"); visibility = []
        if v.get("interaction") is True and (not v.get("contact_target") or not visibility):
            issues.append("Interaction needs contact_target and critical_visibility")
        for c in visibility:
            if not isinstance(c, dict) or c.get("feature_id") not in features or not c.get("phases") or not set(c["phases"]) <= {"entry", "contact", "exit"}:
                issues.append("critical_visibility needs known feature_id and entry/contact/exit phases")
            elif c["feature_id"].split(":", 1)[0] not in ids:
                issues.append("Visible feature must belong to an entity in this shot")
        deps = s.get("depends_on", [])
        if not isinstance(deps, list) or not set(deps) <= shot_ids:
            issues.append("Unknown shot dependency"); deps = []
        graph[s.get("id")] = deps
    active, visited = set(), set()
    def visit(node):
        if node in active: return True
        if node in visited: return False
        active.add(node)
        cyclic = any(visit(dep) for dep in graph.get(node, []))
        active.remove(node); visited.add(node)
        return cyclic
    if any(visit(s) for s in graph): issues.append("Shot dependencies contain a cycle")
    for job in plan.get("generation_jobs", []):
        if not isinstance(job, dict): continue
        if not isinstance(job.get("entity_ids"), list) or not set(job["entity_ids"]) <= set(entity_map):
            issues.append("Generation job needs registered entity_ids")
        if not isinstance(job.get("shot_ids"), list) or not job["shot_ids"] or not set(job["shot_ids"]) <= shot_ids:
            issues.append("Generation job needs registered shot_ids")
        if job.get("kind") == "video" and not isinstance(job.get("keyframe_asset_ids"), list):
            issues.append("Video job needs keyframe_asset_ids list")
        if job.get("kind") == "mesh" and (
                not isinstance(job.get("keyframe_asset_ids"), list) or len(job["keyframe_asset_ids"]) != 1):
            issues.append("Mesh job needs one reviewed keyframe")
        if job.get("kind") == "video" and any(s["id"] in job.get("shot_ids", []) and s.get("visual_contract", {}).get("interaction") for s in shots) and not job.get("keyframe_asset_ids"):
            issues.append("Interaction video requires a reviewed start keyframe")
        if any(a not in asset_map for a in job.get("keyframe_asset_ids", [])):
            issues.append("Keyframes must be registered assets")
    from presentation_contract import presentation_issues
    issues.extend(presentation_issues(plan))
    return issues


def selection_issues(plan, edit, reference_reviews=None, presentation_receipts=None):
    """Validate recorded source review and selected ranges, not semantic pixels."""
    issues = workflow_issues(plan)
    if issues: return issues
    assets = {a["id"]: a for a in plan.get("assets", []) if isinstance(a, dict) and a.get("id")}
    edited = {s.get("shot_id"): s for s in edit.get("shots", [])}
    if len(edited) != len(plan["shots"]) or len(edited) != len(edit.get("shots", [])):
        issues.append("Edit requires exactly one selected segment per shot_id")
    edit_canvas = edit.get("canvas", {"width": 1920, "height": 1080})
    if edit.get("fps") != plan.get("fps") or edit_canvas != plan.get("canvas"):
        issues.append("Edit canvas/fps differ from plan")
    linked_sound = {track.get("shot_id") for track in edit.get("audio_tracks", [])
                    if isinstance(track, dict) and track.get("role") in ("native", "dialogue")
                    and not track.get("mute")}
    for shot in plan["shots"]:
        if shot.get("native_action_audio") and (edit.get("audio_mode") == "silent" or shot["id"] not in linked_sound):
            issues.append("Keep the selected shot audio via a shot-linked native/dialogue track: " + shot["id"])
        chosen = [c for c in shot.get("candidates", []) if c.get("id") == shot.get("selected_candidate_id")]
        if len(chosen) != 1:
            issues.append("Select exactly one candidate: " + shot["id"]); continue
        candidate = chosen[0]; asset = assets.get(candidate.get("asset_id"), {})
        review = candidate.get("review", {}); item = edited.get(shot["id"], {})
        if not asset.get("sha256") or review.get("reviewed_sha256") != asset["sha256"] or review.get("accepted") is not True or not review.get("observations"):
            issues.append("Candidate needs accepted observations bound to actual asset SHA: " + shot["id"])
        if shot.get("base", {}).get("asset_id") != candidate.get("asset_id") or item.get("asset_id") != candidate.get("asset_id") or item.get("path") != asset.get("path"):
            issues.append("Selected candidate/base/edit asset mismatch: " + shot["id"])
        if item.get("sha256") != asset.get("sha256") or item.get("frames") != shot["end_frame"]-shot["start_frame"]:
            issues.append("Edit hash/frame range differs from selected shot: " + shot["id"])
        start, rate = item.get("source_start", 0), item.get("playback_rate", 1)
        usable = candidate.get("usable_range", {})
        stop = start + (item.get("frames", 0)-item.get("freeze_tail_frames",0)) / plan["fps"] * rate if finite(rate) and finite(start) else -1
        if not finite(start) or not finite(rate) or rate <= 0 or not finite(usable.get("start_seconds")) or not finite(usable.get("end_seconds")) or not 0 <= usable["start_seconds"] <= start < stop <= usable["end_seconds"]+1e-6:
            issues.append("Edit outside reviewed usable source range: " + shot["id"])
        for c in shot["visual_contract"].get("critical_visibility", []):
            for phase in c["phases"]:
                checks = [x for x in review.get("feature_checks", []) if x.get("feature_id") == c["feature_id"] and x.get("phase") == phase]
                if not any(x.get("status") == "consistent" and x.get("evidence") and finite(x.get("time_seconds")) and finite(start) and start <= x["time_seconds"] <= stop for x in checks):
                    issues.append("Critical feature not observed in selected range: " + c["feature_id"] + "/" + phase)
        if reference_reviews is not None and identity_refs(plan, shot.get("entity_ids", [])) and asset.get("kind") == "video":
            observed = reference_reviews.get(asset.get("sha256"), {})
            if observed.get("reference_signature") != reference_signature(plan) or not set(shot["entity_ids"]) <= set(observed.get("entity_ids", [])):
                issues.append("Call real review_reference on selected candidate/current references first: " + shot["id"])
    if plan.get("continuity_events"):
        from continuity import event_frames
        try:
            event_frames(plan, edit)
        except (KeyError, ValueError, TypeError, ZeroDivisionError) as error:
            issues.append(str(error))
    if presentation_receipts is not None:
        from presentation_contract import adoption_issues
        issues.extend(adoption_issues(plan, edit, presentation_receipts))
    return issues
