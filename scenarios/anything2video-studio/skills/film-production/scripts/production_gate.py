"""Production and reference gates shared by the sandbox and local controllers."""
import json
import re
import subprocess
import urllib.parse
import zipfile
from contract import plan_issues, submission_manifest
from production_contract import identity_refs, reference_signature, selection_issues


BUDGET_FIELDS = {"图片": "max_image_calls", "视频": "max_video_calls",
                 "网格": "max_mesh_calls", "音频": "max_audio_calls"}


def user_budget_approval(client, session, tool_event_id):
    """Read the actual user event preceding this call, never the plan's prose."""
    params = {"limit": 100, "order": "desc"}
    found_call = tool_event_id is None
    while True:
        page = client.request("GET", f"/sessions/{session}/events?" + urllib.parse.urlencode(params), timeout=20)
        for event in page.get("data") or []:
            if event.get("id") == tool_event_id and event.get("type") == "agent.custom_tool_use":
                found_call = True
            if not found_call or event.get("type") != "user.message":
                continue
            lines = [line.strip() for part in event.get("content") or [] if part.get("type") == "text"
                     for line in part.get("text", "").splitlines()]
            approvals = [match[1] for line in lines
                         if (match := re.fullmatch(r"(?:@\S+\s+)?授权总预算\s*[：:]\s*(.+)", line))]
            if len(approvals) != 1:
                return None
            if approvals[0].strip() == "自动":
                return {"user_event_id": event["id"], "caps": {}}
            caps = {}
            for field in re.split("[，,]", approvals[0]):
                match = re.fullmatch(r"\s*(图片|视频|网格|音频)\s*[=＝]\s*([0-9]+)\s*", field)
                if not match or BUDGET_FIELDS[match[1]] in caps:
                    return None
                caps[BUDGET_FIELDS[match[1]]] = int(match[2])
            return {"user_event_id": event["id"], "caps": caps}
        if not page.get("next_page"):
            return None
        params["page"] = page["next_page"]


def presentation_receipts(client, session, plan):
    from presentation_contract import evidence_asset_ids, enabled
    if not enabled(plan):
        return {}
    from session_artifacts import read_json, read_artifact
    from pathlib import Path
    import tempfile
    import subprocess
    import os
    assets = {a["id"]: a for a in plan["assets"]}
    result = {}
    for aid in evidence_asset_ids(plan):
        asset = assets[aid]
        basename = asset.get("published_basename") or Path(asset["path"]).name
        try:
            result[aid] = read_json(client, session, basename, asset["sha256"])
        except ValueError as error:
            raise ValueError(f"无法读取收据 {aid}（{basename}）：{error}") from error
        if not isinstance(result[aid], dict):
            raise ValueError(f"收据 {aid}（{basename}）必须是 JSON 对象")
    n = plan["presentation"]["narration"]
    if n.get("source") == "tts" and n.get("mode") == "required":
        for aid in n["speech_asset_ids"]:
            asset = assets[aid]
            data = read_artifact(client, session, asset.get("published_basename") or Path(asset["path"]).name, asset["sha256"])
            with tempfile.TemporaryDirectory(prefix="speech-adoption-") as temporary:
                path = Path(temporary)/Path(asset["path"]).name; path.write_bytes(data)
                decoded = subprocess.run([os.environ.get("FFPROBE_BINARY", "ffprobe"), "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)], capture_output=True, text=True, check=True)
                info = json.loads(decoded.stdout)
                if not any(s.get("codec_type") == "audio" for s in info["streams"]):
                    raise ValueError("Actual speech asset has no audio stream")
                duration = float(info["format"]["duration"])
                matching = [r for r in result.values() if r.get("audio_sha256") == asset["sha256"]]
                if not matching or any(abs(r.get("duration_seconds", -1)-duration) > .1 for r in matching):
                    raise ValueError("Speech receipt does not match actual measured audio duration")
    return result


def inspected_path(expected, paths):
    return isinstance(expected, str) and any(isinstance(p, str) and (p == expected or p.endswith("/"+expected)) for p in paths)


def is_media_generation(name):
    return name.lower().replace("_", "") in ("genvideo", "videogenerate", "genimage", "imagegenerate", "gen3d", "genaudio")


def action_response(event, plan, client=None, session=None):
    name = event.get("name", "")
    sandbox = bool(getattr(type(client), "artifact_path", None))
    has_project = client and (sandbox or session)
    if plan is not None and plan.get("workflow_version", 2) != 2 and name != "submit_production_plan":
        message = "Submit a current production plan before continuing"
        if event.get("type") == "agent.tool_use" and is_media_generation(name):
            return {"type": "user.tool_confirmation", "tool_use_id": event["id"],
                    "result": "deny", "deny_message": message}, plan
        if event.get("type") == "agent.custom_tool_use":
            return {"type": "user.custom_tool_result", "custom_tool_use_id": event["id"],
                    "is_error": True, "content": [{"type": "text", "text": message}]}, plan
    if event.get("type") == "agent.custom_tool_use" and name in ("submit_seed_media", "seed_media_status"):
        try:
            from seed_media import run_tool
            result = run_tool(client, session, event, plan)
            error = result["status"] in {"failed", "cancelled", "expired", "submission_unknown"}
        except (OSError, ValueError, KeyError, TypeError, AttributeError, ArithmeticError, RuntimeError,
                subprocess.SubprocessError, zipfile.BadZipFile) as exc:
            result = {"status": "error", "message": client.clean(str(exc)) if client else str(exc)}
            error = True
        text = client.clean(result) if client else json.dumps(result, ensure_ascii=False)
        return {"type": "user.custom_tool_result", "custom_tool_use_id": event["id"], "is_error": error,
                "content": [{"type": "text", "text": text}]}, plan
    if event.get("type") == "agent.custom_tool_use" and name in ("synthesize_speech", "generate_audio"):
        try:
            if not has_project:
                raise ValueError("音频工具需要有效的制作会话")
            from speech_tool import generate_session_audio, synthesize_session
            result = (synthesize_session(client, session, event.get("input", {})) if name == "synthesize_speech"
                      else generate_session_audio(client, session, event, plan))
            error = result["status"] != "completed"
        except Exception as exc:
            result = {"status": "failed", "error_type": type(exc).__name__, "message": client.clean(str(exc)) if client else str(exc)}
            error = True
        return {"type": "user.custom_tool_result", "custom_tool_use_id": event["id"], "is_error": error, "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}]}, plan
    if event.get("type") == "agent.custom_tool_use":
        if name == "submit_production_plan":
            data = event.get("input", {})
            candidate = data.get("manifest")
            strategy_review = None
            budget_approval = (plan or {}).get("_controller_budget_approval")
            artifact_issue = None
            if candidate is None and has_project:
                from session_artifacts import read_json
                if not data.get("basename") or not data.get("sha256"):
                    artifact_issue = "请提供内联 manifest，或同时提供已登记计划的 basename 和 SHA-256。"
                else:
                    try:
                        candidate = read_json(client, session, data["basename"], data["sha256"])
                    except (ValueError, OSError):
                        artifact_issue = ("计划文件尚未登记、内容无法读取或 SHA-256 不匹配。"
                                          "请用新文件名登记当前 JSON，或直接提交内联 manifest。")
            candidate = submission_manifest(candidate)
            issues = [artifact_issue] if artifact_issue else plan_issues(candidate)
            required_presentation = bool(plan and plan.get("presentation_version") == 1)
            if sandbox:
                required_presentation = True
            elif client and session and getattr(type(client), "production_state", None):
                required_presentation |= any(s.get("id") == session and s.get("presentation_version") == 1
                                             for s in client.production_state().get("sessions", []))
            if required_presentation and isinstance(candidate, dict) and candidate.get("presentation_version") != 1:
                issues.append("This session requires presentation_version=1; do not bypass narration/renderer planning")
            if isinstance(candidate, dict):
                revision = plan.get("revision", 0) if plan else 0
                if data.get("expected_revision") != revision or candidate.get("revision") != revision+1:
                    issues.append("Stale plan: expected_revision must equal current revision; new revision increments once")
                if not issues:
                    caps = (budget_approval or {}).get("caps", {})
                    if sandbox and "budget_caps" in data:
                        # The agent records explicit user limits from its conversation context.
                        limits = data["budget_caps"]
                        if isinstance(limits, dict) and all(
                            key in BUDGET_FIELDS.values() and type(value) is int and value >= 0
                            for key, value in limits.items()
                        ):
                            caps = {**caps, **limits} if limits else {}
                            budget_approval = {"caps": caps}
                        else:
                            issues.append("budget_caps 须为各类累计调用上限的非负整数对象")
                    elif not sandbox and client and session:
                        try:
                            current_approval = user_budget_approval(client, session, event["id"])
                        except (OSError, ValueError, KeyError, TypeError, RuntimeError):
                            current_approval = None
                        if current_approval:
                            caps = {**caps, **current_approval["caps"]} if current_approval["caps"] else {}
                            budget_approval = dict(current_approval, caps=caps)
            if not issues and has_project and candidate.get("presentation_version") == 1:
                try:
                    from strategy_review import review_strategy
                    review = review_strategy(client, session, candidate)
                    if not review["accepted"]:
                        issues.extend("Production strategy: "+str(i) for i in review["issues"] or ["Strategy does not meet the task"])
                    else:
                        strategy_review = review
                except (OSError, ValueError, KeyError, RuntimeError) as exc:
                    issues.append("Complete actual production strategy review: "+str(exc))
            if not issues:
                candidate.pop("budget", None)  # Retire estimates from older plans on revision.
                candidate.pop("accepted_asset_review", None)
                for key in list(candidate):
                    if key.startswith("_controller_"): candidate.pop(key)
                if plan:
                    for key, value in plan.items():
                        if key.startswith("_controller_") and key != "_controller_edit": candidate[key] = value
                if strategy_review is not None:
                    candidate["_controller_strategy_review"] = strategy_review
                if budget_approval is not None:
                    candidate["_controller_budget_approval"] = budget_approval
                # Preserve reviews only for identical reference asset identities and paths.
                if plan and plan.get("identity_asset_ids") == candidate.get("identity_asset_ids"):
                    previous = {a.get("id"): (a.get("path"), a.get("sha256")) for a in plan.get("assets", []) if isinstance(a, dict)}
                    updated = {a.get("id"): (a.get("path"), a.get("sha256")) for a in candidate.get("assets", []) if isinstance(a, dict)}
                    if all(previous.get(a) == updated.get(a) for a in plan.get("identity_asset_ids", [])) and reference_signature(plan) == reference_signature(candidate):
                        candidate["accepted_asset_review"] = plan.get("accepted_asset_review")
                plan = candidate
        elif name == "submit_asset_review":
            review = event.get("input", {}).get("review", {})
            if not isinstance(review, dict):
                review = {}
            issues = []
            if plan is None:
                issues.append("Submit the production plan first")
            if review.get("accepted") is not True or not review.get("observations") or not review.get("inspected_paths"):
                issues.append("Review must accept actual inspected images and record observations and inspected_paths")
            ids = review.get("identity_asset_ids")
            if not isinstance(ids, list):
                issues.append("Review needs identity_asset_ids (empty allowed if no persistent identity)")
            elif plan and set(ids) != set(plan.get("identity_asset_ids", [])):
                issues.append("Review IDs must match the plan identity_asset_ids")
            if plan and isinstance(ids, list):
                assets = {a.get("id"): a for a in plan.get("assets", []) if isinstance(a, dict)}
                inspected = review.get("inspected_paths", [])
                if not isinstance(inspected, list):
                    issues.append("inspected_paths must be a list")
                else:
                    for aid in ids:
                        path = assets.get(aid, {}).get("path")
                        if not path or not any(p == path or (isinstance(p, str) and p.endswith("/" + path)) for p in inspected):
                            issues.append("Review must inspect the actual identity asset path: " + aid)
            if not issues:
                for entity in plan.get("entities", []):
                    for feature in entity.get("locked_features", []):
                        fid = entity["id"] + ":" + feature["id"]
                        if not any(c.get("feature_id") == fid and c.get("status") == "consistent" and c.get("evidence") for c in review.get("feature_checks", [])):
                            issues.append("Observe locked reference feature before accepting: " + fid)
                        evidence = next((a for a in plan["assets"] if a["id"] == feature["evidence_asset_id"]), {})
                        if not inspected_path(evidence.get("path"), review.get("inspected_paths", [])):
                            issues.append("Inspect feature evidence asset: " + fid)
                if has_project:
                    from session_artifacts import read_artifact
                    from io import BytesIO
                    from pathlib import Path
                    from PIL import Image
                    evidence_ids = set(identity_refs(plan))
                    evidence_ids.update(f["evidence_asset_id"] for e in plan.get("entities", []) for f in e.get("locked_features", []))
                    evidence_ids.update(c.get("asset_id") for c in review.get("keyframe_checks", []))
                    try:
                        asset_map = {a["id"]: a for a in plan["assets"]}
                        for aid in evidence_ids:
                            a = asset_map[aid]
                            data = read_artifact(client, session, a.get("published_basename") or Path(a["path"]).name, a["sha256"], 20*1024*1024)
                            with Image.open(BytesIO(data)) as image: image.verify()
                    except (OSError, ValueError, KeyError) as exc:
                        issues.append("Publish/decode actual hash-pinned reference images before preflight: " + str(exc))
            if not issues:
                plan["accepted_asset_review"] = review
        elif name == "commit_edit":
            issues = []
            try:
                from session_artifacts import read_json
                data = event.get("input", {})
                if not plan: raise ValueError("Submit production plan first")
                if data.get("expected_revision") != plan["revision"]: raise ValueError("Stale edit revision")
                edit = data.get("edit") or read_json(client, session, data["basename"], data["sha256"])
                receipts = presentation_receipts(client, session, plan)
                issues = selection_issues(plan, edit, plan.get("_controller_reference_reviews", {}), receipts)
                if not issues:
                    import hashlib
                    plan["_controller_edit"] = {"revision": plan["revision"], "edit_sha256": hashlib.sha256(json.dumps(edit, sort_keys=True).encode()).hexdigest()}
            except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.CalledProcessError) as exc: issues.append(str(exc))
        elif name == "review_reference":
            try:
                if not plan or not has_project: raise ValueError("Submit plan and publish review artifacts first")
                from review_reference_consistency import review_session
                data = event.get("input", {})
                report = review_session(client, session, data, plan)
                plan.setdefault("_controller_reference_reviews", {})[data["sha256"]] = {"reference_signature": reference_signature(plan), "entity_ids": report["entity_ids"], "report": report}
                return {"type": "user.custom_tool_result", "custom_tool_use_id": event["id"], "is_error": False,
                        "content": [{"type": "text", "text": json.dumps(report, ensure_ascii=False)}]}, plan
            except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
                issues = [str(exc)]
        elif name == "review_media":
            try:
                if plan is None or not has_project:
                    raise ValueError("Submit the production plan and publish a review video first")
                from media_review import review_session_file
                data = event.get("input", {})
                report = review_session_file(client, session, data["basename"], data["sha256"], plan)
                plan.setdefault("_controller_media_reviews", {})[data["sha256"]] = report
                summary = {k: v for k, v in report.items() if k != "chunks"}
                summary["chunks"] = [{k: v for k, v in c.items() if k not in ("raw_response", "raw_findings")} for c in report["chunks"]]
                content = {"accepted": report["coverage_complete"], "review": summary,
                           "scope": "基于真实音轨和视频采样，供导演结合实际画面审查。"}
                error = False
            except (OSError, ValueError, RuntimeError, KeyError, TypeError) as exc:
                content = {"accepted": False, "error": client.clean(str(exc)) if client else str(exc)}
                error = True
            return {"type": "user.custom_tool_result", "custom_tool_use_id": event["id"], "is_error": error,
                    "content": [{"type": "text", "text": json.dumps(content, ensure_ascii=False)}]}, plan
        else:
            return None, plan
        return {"type": "user.custom_tool_result", "custom_tool_use_id": event["id"],
                "is_error": bool(issues), "content": [{"type": "text", "text": json.dumps(
                    {"accepted": not issues, "issues": issues,
                     "revision": plan.get("revision") if plan else None,
                     "edit_commit": plan.get("_controller_edit") if plan and name == "commit_edit" and not issues else None,
                     "scope": "校验观察记录的结构，画面观察另有实际证据。"})}]}, plan
    if event.get("type") == "agent.tool_use" and is_media_generation(name):
        issues = []
        if plan is None:
            issues.append("Submit a production plan and wait for submit_production_plan to accept it before generation")
        elif name.lower().replace("_", "") in ("genvideo", "videogenerate"):
            if not plan.get("accepted_asset_review"):
                issues.append("Inspect visual references/keyframes and submit_asset_review before video generation")
        if plan is not None:
            data = event.get("input", {}) if isinstance(event.get("input"), dict) else {}
            normalized = name.lower().replace("_", "")
            kind = {"gen3d": "mesh", "genaudio": "audio", "genvideo": "video",
                    "videogenerate": "video"}.get(normalized, "image")
            jobs = plan.get("generation_jobs", [])
            matches = [j for j in jobs if j.get("kind") == kind and any(
                data.get("output_path") == p or (isinstance(data.get("output_path"), str) and data["output_path"].endswith("/" + p))
                for p in j.get("output_paths", []))]
            if len(matches) != 1:
                issues.append("Map " + kind + " output_path to exactly one generation_jobs entry")
            else:
                job = matches[0]
                if kind in ("image", "video"):
                    reference_paths = data.get("ref_images", []) if kind == "video" else data.get("ref_image_paths", [])
                    assets_by_id = {a.get("id"): a for a in plan.get("assets", [])}
                    for aid in identity_refs(plan, job.get("entity_ids", [])):
                        if not any(p == assets_by_id[aid]["path"] or p.endswith("/"+assets_by_id[aid]["path"]) for p in reference_paths):
                            issues.append("Attach canonical identity to actual generation input: " + aid)
                        if not plan.get("accepted_asset_review"):
                            issues.append("Review canonical references before conditional generation")
                if kind in ("video", "mesh"):
                    reference_paths = data.get("ref_images", [])
                    for aid in job.get("keyframe_asset_ids", []):
                        asset = {a.get("id"): a for a in plan.get("assets", [])}.get(aid, {})
                        review = plan.get("accepted_asset_review") or {}
                        if not asset.get("sha256") or not inspected_path(asset.get("path"), review.get("inspected_paths", [])) or not any(x.get("asset_id") == aid and x.get("sha256") == asset.get("sha256") and x.get("passed") is True and x.get("evidence") for x in review.get("keyframe_checks", [])):
                            label = "video" if kind == "video" else "Seed3D reconstruction"
                            issues.append("Inspect and review the actual job keyframe before " + label + ": " + aid)
                        if not inspected_path(asset.get("path"), reference_paths):
                            issues.append("Attach the planned keyframe in actual ref_images: " + aid)
                    if kind == "mesh" and (len(job.get("keyframe_asset_ids", [])) != 1 or len(reference_paths) != 1):
                        issues.append("Seed3D needs exactly one reviewed, planned mesh source image")
                if kind == "video" and job.get("duration_seconds") is not None and data.get("duration") != job["duration_seconds"]:
                    issues.append("Video duration must match the planned raw source duration")
                submitted = plan.setdefault("_controller_submissions", {}).setdefault(job["id"], [])
                spend = plan.setdefault("_controller_spend", {}).setdefault(kind, [])
                cap = plan.get("_controller_budget_approval", {}).get("caps", {}).get("max_" + kind + "_calls")
                if event["id"] not in spend and cap is not None and len(spend) >= cap:
                    issues.append(f"Aggregate {kind} budget exhausted. 已达到用户设置的累计上限。")
                parents = job.get("parent_asset_ids", [])
                assets_by_id = {a.get("id"): a for a in plan.get("assets", [])}
                if any(assets_by_id.get(a, {}).get("status") != "accepted" or not assets_by_id.get(a, {}).get("observed_endpoint") for a in parents):
                    issues.append("Sequence parents require accepted observed_endpoint")
                if not issues and event["id"] not in submitted:
                    submitted.append(event["id"])
                    if event["id"] not in spend: spend.append(event["id"])
        reply = {"type": "user.tool_confirmation", "tool_use_id": event["id"],
                 "result": "deny" if issues else "allow"}
        if issues:
            reply["deny_message"] = "Automatic production check: " + "; ".join(issues)
        return reply, plan
    return None, plan
