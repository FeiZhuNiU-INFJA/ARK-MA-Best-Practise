#!/usr/bin/env python3
"""Managed Agents deployment, execution and download client (Python stdlib)."""
import argparse
import contextlib
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
import _bootstrap
from contract import manifest_issues
from review_contract import review_issues
from production_gate import action_response
from studio_runtime import load, load_env, output_records, safe_basename, save, upload_asset

ROOT = Path(os.environ.get("A2V_PROJECT_ROOT", Path(__file__).resolve().parents[1])).resolve()


sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.a2v_gateway import tos_download
from common.a2v_gateway.video_request import is_video_file


def download_url(record):
    return tos_download.download_url(record, ROOT)


load_env(ROOT / ".env")
STATE_PATH = ROOT / "config/deployment.json"
BASE = os.environ.get("ARK_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3").rstrip("/")
PRIVATE = Path(os.environ.get("A2V_PRIVATE_DIR", ROOT / ".runtime"))


def digest(value):
    return hashlib.sha256(value).hexdigest()


def external_model(model):
    """Native platform models do not need an external model authorization."""
    return model.get("provider") == "openrouter" or bool(model.get("base_url"))


class Client:
    download_url = staticmethod(download_url)

    def __init__(self, model_config=None):
        stored = load(PRIVATE / "credentials.json", {})
        self.ark = os.environ.get("ARK_API_KEY") or stored.get("ark_api_key")
        self.internal_key = os.environ.get("ARK_API_KEY_INTERNAL")
        self.tokenlinks_key = os.environ.get("TOKENLINKS_API_KEY") or stored.get("model_api_key")
        self.openrouter_key = os.environ.get("OPENROUTER_API_KEY") or stored.get("openrouter_api_key")
        self.voice_key = os.environ.get("DOUBAO_VOICE_API_KEY")
        self.default_model = model_config or load(ROOT / "config/agent.json", {}).get("model", {})
        self.session_models = {}
        if not self.ark:
            raise ValueError("Set ARK_API_KEY or private credentials.json ark_api_key.")
        self.model = self.model_key(self.default_model, required=False)

    def model_key(self, model, required=True):
        if not external_model(model):
            return None
        if model.get("base_url") in ("https://ark-cn-beijing.bytedance.net/api/v3/responses",
                                     "https://ark-cn-beijing.bytedance.net/api/v3/chat/completions"):
            if required and not self.internal_key:
                raise ValueError("Missing ARK_API_KEY_INTERNAL for the employee Ark endpoint.")
            return self.internal_key
        host = urllib.parse.urlparse(model.get("base_url", "")).hostname
        official = host in (None, "openrouter.ai")
        if host and host not in ("openrouter.ai", "www.tokenlinks.ai", "tokenlinks.ai"):
            raise ValueError("No credential binding configured for model endpoint " + host)
        key = self.openrouter_key if official else self.tokenlinks_key
        if required and not key:
            field = "OPENROUTER_API_KEY / openrouter_api_key" if official else "TOKENLINKS_API_KEY / model_api_key"
            raise ValueError("Missing " + field + "; credentials are never shared across providers.")
        return key

    def clean(self, value):
        def redact(item):
            if isinstance(item, dict):
                return {key: redact(val) for key, val in item.items()}
            if isinstance(item, list):
                return [redact(val) for val in item]
            if not isinstance(item, str):
                return item
            for secret in (self.ark, self.internal_key, self.tokenlinks_key, self.openrouter_key, self.voice_key):
                if secret:
                    item = item.replace(secret, "[REDACTED]")
            return re.sub(r'https://[^\s"<>\\]*[?][^\s"<>\\]*', "[SIGNED_URL]", item)

        cleaned = redact(value)
        return cleaned if isinstance(cleaned, str) else json.dumps(cleaned, ensure_ascii=False)

    def request(self, method, path, data=None, raw=None, content_type=None,
                stream=False, content_length=None, timeout=None):
        if not path.startswith("/") or path.startswith("//"):
            raise ValueError("Expected a relative MA API path")
        headers = {"Authorization": "Bearer " + self.ark}
        # Only external session models receive an external authorization header.
        if path.startswith("/sessions"):
            match = re.match(r"^/sessions/([^/?]+)", path)
            model = self.default_model
            if match:
                sid = match.group(1)
                snapshot_path = "/sessions/" + sid
                if sid not in self.session_models and path != snapshot_path:
                    self.request("GET", snapshot_path, timeout=30)
                model = self.session_models.get(sid, model)
            elif method == "POST" and data:
                agent = data.get("agent", {})
                if isinstance(agent, str):
                    model = self.request("GET", "/agents/" + agent)["model"]
                else:
                    model = agent.get("model") or model
            # Reading a snapshot needs Ark authorization; once known, all model
            # execution requests are bound to that snapshot's endpoint.
            read_snapshot = bool(match and path == "/sessions/" + match.group(1) and method == "GET")
            key = None if read_snapshot else self.model_key(model)
            if key:
                headers["X-User-Model-Header-Authorization"] = "Bearer " + key
        if data is not None:
            raw = json.dumps(data).encode()
            content_type = "application/json"
        if content_type:
            headers["Content-Type"] = content_type
        if content_length is not None:
            headers["Content-Length"] = str(content_length)
        if stream:
            headers["Accept"] = "text/event-stream"
        req = urllib.request.Request(BASE + path, data=raw, headers=headers, method=method)
        try:
            response = urllib.request.urlopen(
                req, timeout=timeout if timeout is not None else (60 if stream else 120))
        except urllib.error.HTTPError as error:
            raise RuntimeError(f"HTTP {error.code} {path}: {self.clean(error.read().decode())}") from None
        if stream:
            return response
        with response:
            body = response.read()
            parsed = json.loads(body) if body else {}
            if path.startswith("/sessions/") and isinstance(parsed, dict):
                snapshot_model = parsed.get("agent", {}).get("model")
                if snapshot_model and parsed.get("id"):
                    self.session_models[parsed["id"]] = snapshot_model
            return parsed if parsed is not None else {}

    def upload_skill(self, directory, skill_id=None):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            for relative, file in skill_files(directory):
                archive.write(file, str(Path(directory.name) / relative))
        boundary = "a2v-" + uuid.uuid4().hex
        body = (
            f'--{boundary}\r\nContent-Disposition: form-data; name="files"; '
            f'filename="{directory.name}.zip"\r\nContent-Type: application/zip\r\n\r\n'
        ).encode() + buffer.getvalue() + f"\r\n--{boundary}--\r\n".encode()
        path = f"/skills/{skill_id}/versions" if skill_id else "/skills"
        return self.request("POST", path, raw=body,
                            content_type=f"multipart/form-data; boundary={boundary}")

    def upload_asset(self, path):
        tos = load(ROOT / "config/environment.json", {}).get("config", {}).get("tos")
        return upload_asset(self, path, tos=tos)

    def production_state(self):
        return state()



def system_prompt():
    return (ROOT / "prompts/system.md").read_text()


def skill_files(directory):
    return sorted((p.relative_to(directory), p) for p in directory.rglob("*")
                  if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc")


def skill_fingerprint(directory):
    return digest(b"".join(str(relative).encode() + b"\0" + file.read_bytes()
                          for relative, file in skill_files(directory)))


def skill_refs(current):
    return [{"type": "custom", "skill_id": x["id"], "version": x["version"]}
            for name, x in sorted(current["skills"].items())
            if (ROOT / "skills" / name / "SKILL.md").exists()]


def sync_skills(client, current):
    for directory in sorted((ROOT / "skills").iterdir()):
        if not (directory / "SKILL.md").exists():
            continue
        fingerprint = skill_fingerprint(directory)
        existing = current["skills"].get(directory.name)
        if existing and existing["sha256"] == fingerprint:
            continue
        result = client.upload_skill(directory, existing["id"] if existing else None)
        current["skills"][directory.name] = {
            "id": result.get("skill_id", result["id"]),
            "version": result.get("version", result.get("latest_version")),
            "sha256": fingerprint}
        save(STATE_PATH, current)
        print("Published skill", directory.name,
              current["skills"][directory.name]["version"], flush=True)


def state():
    return load(STATE_PATH, {"skills": {}, "sessions": []})


def update_state(change):
    PRIVATE.mkdir(parents=True, exist_ok=True)
    with (PRIVATE / "deployment.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        latest = state()
        change(latest)
        save(STATE_PATH, latest)


def deploy(client):
    current = state()
    for directory in sorted((ROOT / "skills").iterdir()):
        if not (directory / "SKILL.md").exists():
            continue
        fingerprint = skill_fingerprint(directory)
        existing = current["skills"].get(directory.name)
        if existing:
            if existing["sha256"] != fingerprint:
                raise RuntimeError(f"Skill changed after deployment: {directory.name}; run sync to publish a new version.")
            continue
        result = client.upload_skill(directory)
        current["skills"][directory.name] = {
            "id": result["id"], "version": result["latest_version"], "sha256": fingerprint}
        save(STATE_PATH, current)
        print("Created skill", directory.name, result["id"], flush=True)
    if not current.get("environment_id"):
        config = load(ROOT / "config/environment.json")
        result = client.request("POST", "/environments", config)
        current["environment_id"] = result["id"]
        current["environment_spec"] = result.get("config", {}).get("spec")
        save(STATE_PATH, current)
        print("Created environment", result["id"], current["environment_spec"], flush=True)
    if not current.get("agent_id"):
        config = load(ROOT / "config/agent.json")
        config["system"] = system_prompt()
        config["skills"] = skill_refs(current)
        result = client.request("POST", "/agents", config)
        current["agent_id"] = result["id"]
        current["agent_version"] = result.get("version", 1)
        current["model"] = result.get("model", config["model"])
        current["sandbox_production"] = config.get("metadata", {}).get("sandbox_production") == "1"
        save(STATE_PATH, current)
        print("Created agent", result["id"], client.clean(current["model"]), flush=True)
    result = client.request("GET", "/agents/" + current["agent_id"])
    print(client.clean({k: result.get(k) for k in ("id", "version", "base_agent", "model", "skills")}))


def find_session_event(client, session, event_id):
    params = {"limit": 100, "order": "desc"}
    while True:
        page = client.request("GET", f"/sessions/{session}/events?" +
                              urllib.parse.urlencode(params))
        for item in page.get("data") or []:
            if item["id"] == event_id:
                return item
        if not page.get("next_page"):
            return None
        params["page"] = page["next_page"]


def event_lines(client, session, deadline):
    """Reconnect an idle SSE socket without resending the user's task."""
    while time.monotonic() < deadline:
        try:
            with client.request("GET", f"/sessions/{session}/events/stream", stream=True) as response:
                yield from response
            return
        except (TimeoutError, urllib.error.URLError) as error:
            if isinstance(error, urllib.error.URLError) and not isinstance(error.reason, TimeoutError):
                raise
            if time.monotonic() >= deadline:
                raise TimeoutError(f"Stream time budget reached; session retained: {session}") from None
            print("Reconnecting event stream", session, flush=True)
    raise TimeoutError(f"Stream time budget reached; session retained: {session}")


def resume_pending_actions(client, session):
    """Recover confirmations that occurred while no SSE listener was attached."""
    snapshot = client.request("GET", f"/sessions/{session}")
    if snapshot.get("status") != "idle":
        return
    events = client.request("GET", f"/sessions/{session}/events?limit=10&order=desc")
    latest = next((e for e in events.get("data", [])
                   if e.get("type") in ("session.status_idle", "session.status_running",
                                        "session.status_terminated", "user.interrupt")), {})
    if latest.get("type") != "session.status_idle":
        return
    reason = latest.get("stop_reason") or {}
    if reason.get("type") != "requires_action":
        return
    plan_path = PRIVATE / "logs" / f"{session}.plan.json"
    accepted_plan = load(plan_path)
    replies = []
    for event_id in reason.get("event_ids", []):
        use = find_session_event(client, session, event_id)
        if use:
            reply, accepted_plan = action_response(use, accepted_plan, client, session)
            if reply:
                replies.append(reply)
    if replies:
        client.request("POST", f"/sessions/{session}/events", {"events": replies})
        save(plan_path, accepted_plan)
        print("Recovered pending production actions", session, len(replies), flush=True)


def stream_turn(client, session, task=None, max_seconds=2400):
    log_dir = PRIVATE / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(log_dir, 0o700)
    log_path = log_dir / f"{session}.jsonl"
    plan_path = log_dir / f"{session}.plan.json"
    accepted_plan = load(plan_path)
    pending = {}
    started = time.monotonic()
    sent = task is None
    interrupted = False
    seen = set()
    with contextlib.closing(event_lines(client, session, started + max_seconds)) as response:
        with log_path.open("a") as log:
            os.chmod(log_path, 0o600)
            payload = []
            for raw in response:
                if time.monotonic() - started > max_seconds:
                    raise TimeoutError(f"Stream time budget reached; session retained: {session}")
                line = raw.decode().rstrip("\r\n")
                if line == ": ready":
                    payload = []
                if line == ": ready" and not sent:
                    client.request("POST", f"/sessions/{session}/events", task)
                    sent = True
                    print("Task sent", session, flush=True)
                if line.startswith("data:"):
                    payload.append(line[5:].lstrip())
                    continue
                if line or not payload:
                    continue
                event = json.loads("\n".join(payload))
                payload = []
                event_id = event.get("id")
                if event_id and event_id in seen:
                    continue
                if event_id:
                    seen.add(event_id)
                log.write(client.clean(event) + "\n")
                log.flush()
                event_type = event.get("type", "")
                if event_type == "user.interrupt":
                    # MA may report the following idle as end_turn. Preserve the
                    # stop request so delivery recovery cannot restart production.
                    interrupted = True
                    print("Production interrupted", session, flush=True)
                if event_type in ("agent.tool_use", "agent.custom_tool_use"):
                    pending[event["id"]] = event
                if event_type == "agent.message":
                    message = "\n".join(x.get("text", "") for x in event.get("content", [])
                                        if x.get("type") == "text")
                    print(client.clean(message)[:1400], flush=True)
                elif event_type in ("agent.tool_use", "agent.custom_tool_use", "agent.tool_result", "session.error",
                                     "session.status_running", "session.status_idle",
                                     "session.status_terminated"):
                    summary = {k: event[k] for k in ("type", "name", "is_error", "stop_reason", "error")
                               if k in event}
                    print(time.strftime("%H:%M:%S"), client.clean(summary), flush=True)
                if event_type == "session.status_idle" and sent:
                    if interrupted:
                        return {"session_id": session, "stop_reason": "user_interrupt",
                                "end_turn": False}
                    reason = event.get("stop_reason", {}).get("type")
                    if reason == "requires_action":
                        replies = []
                        for event_id in event["stop_reason"].get("event_ids", []):
                            use = pending.get(event_id)
                            if not use:
                                # A resumed stream may not replay the tool-use event.
                                use = find_session_event(client, session, event_id)
                            if use:
                                reply, updated_plan = action_response(use, accepted_plan, client, session)
                                if reply:
                                    replies.append(reply)
                                    accepted_plan = updated_plan
                                    save(plan_path, accepted_plan)
                        if replies:
                            client.request("POST", f"/sessions/{session}/events", {"events": replies})
                            print("Automatic production check", client.clean(
                                [{"type": r["type"], "result": r.get("result"),
                                  "is_error": r.get("is_error")} for r in replies]), flush=True)
                            continue
                    return {"session_id": session, "stop_reason": reason,
                            "end_turn": reason == "end_turn"}
                if event_type == "session.status_terminated":
                    raise RuntimeError("Session terminated; inspect saved events.")
    raise RuntimeError(f"Stream closed before a terminal event. Resume {session}; do not resend the task.")


def sync_agent(client, sync=False):
    current = state()
    if sync:
        sync_skills(client, current)
        environment = load(ROOT / "config/environment.json")
        client.request("POST", "/environments/" + current["environment_id"], environment)
    agent_id = current["agent_id"]
    existing = client.request("GET", "/agents/" + agent_id)
    config = load(ROOT / "config/agent.json")
    if config.pop("base_agent") != existing.get("base_agent"):
        raise ValueError("base_agent cannot change after creation")
    config["version"] = existing["version"]
    config["system"] = system_prompt()
    config["skills"] = skill_refs(current)
    result = client.request("POST", "/agents/" + agent_id, config)
    current["agent_version"] = result["version"]
    current["model"] = result["model"]
    current["sandbox_production"] = config.get("metadata", {}).get("sandbox_production") == "1"
    save(STATE_PATH, current)
    print(client.clean({"id": agent_id, "version": result["version"], "model": result["model"]}))


def audit(client):
    """Check that the deployed agent still matches the saved local configuration."""
    current = state()
    remote = client.request("GET", "/agents/" + current["agent_id"])
    expected = load(ROOT / "config/agent.json")
    expected["system"] = system_prompt()
    expected["skills"] = skill_refs(current)

    def matches(wanted, actual):
        if isinstance(wanted, dict):
            return isinstance(actual, dict) and all(
                key in actual and matches(value, actual[key])
                for key, value in wanted.items())
        if isinstance(wanted, list):
            return isinstance(actual, list) and len(wanted) == len(actual) and all(
                matches(left, right) for left, right in zip(wanted, actual))
        return wanted == actual

    checks = {key: matches(value, remote.get(key)) for key, value in expected.items()}
    for name, item in current["skills"].items():
        directory = ROOT / "skills" / name
        fingerprint = skill_fingerprint(directory)
        checks["local_skill:" + name] = fingerprint == item["sha256"]
    report = {
        "agent_id": remote["id"], "version": remote["version"],
        "matches_local_configuration": all(checks.values()), "checks": checks,
        "model": remote["model"], "tools": remote.get("tools", []),
        "provenance_note": "Tool model bindings are configuration evidence; per-task model IDs may not be returned."
    }
    print(client.clean(report))
    if not report["matches_local_configuration"]:
        raise RuntimeError("Cloud configuration differs from saved local files.")


def delivery_gaps(client, session, previous_delivery=None):
    """Check registered artifacts, not just an end_turn model response."""
    records = output_records(client, session)
    by_name = {}
    for item in records:
        if item.get("status") == "active" and item.get("bytes", 0) > 0:
            by_name.setdefault(item["filename"], item)
    required = ("final.mp4", "storyboard.png", "contact-sheet.jpg", "manifest.json",
                "verification.json", "quality-review.json", "source.zip", "delivery.json")
    gaps = ["Missing registered deliverable: " + name for name in required if name not in by_name]
    if previous_delivery and by_name.get("delivery.json", {}).get("id") == previous_delivery:
        gaps.append("delivery.json still points to the previous turn; publish an updated delivery receipt.")
    verification = {}
    sandbox = any(item.get("id") == session and item.get("sandbox_production")
                  for item in state()["sessions"])
    if "verification.json" in by_name:
        url = download_url(by_name["verification.json"])
        if urllib.parse.urlparse(url).scheme != "https":
            gaps.append("Verification has no HTTPS download URL.")
        else:
            try:
                with urllib.request.urlopen(url, timeout=30) as response:
                    report = json.load(response)
                verification = report
                if report.get("technical_pass") is not True:
                    gaps.append("verification.json must contain measured technical_pass=true, or an honest unresolved partial result.")
            except (ValueError, OSError) as error:
                gaps.append("Could not read verification.json: " + type(error).__name__)
    manifest = {}
    receipt = {}
    evidence = verification.get("production_evidence", {}) if sandbox else {}
    if "delivery.json" in by_name:
        try:
            url = download_url(by_name["delivery.json"])
            if urllib.parse.urlparse(url).scheme != "https":
                raise ValueError("Expected HTTPS receipt URL")
            with urllib.request.urlopen(url, timeout=30) as response:
                receipt = json.load(response)
            if receipt.get("status") != "complete" or receipt.get("release_ready") is not True:
                gaps.append("Delivery is not marked complete and release_ready by actual review")
            files = receipt.get("files", [])
            if not isinstance(files, list) or any(not isinstance(f, dict) for f in files):
                gaps.append("Delivery receipt must list its files")
            else:
                names = [next((f.get(k) for k in ("basename", "name", "filename", "path") if f.get(k)), None)
                         for f in files]
                for name in required:
                    if name != "delivery.json" and names.count(name) != 1:
                        gaps.append("Delivery receipt must list exactly one " + name)
        except (ValueError, OSError) as error:
            gaps.append("Could not read delivery.json: " + type(error).__name__)
    if "manifest.json" in by_name:
        url = download_url(by_name["manifest.json"])
        try:
            if urllib.parse.urlparse(url).scheme != "https":
                raise ValueError("Expected HTTPS")
            with urllib.request.urlopen(url, timeout=30) as response:
                manifest = json.load(response)
            issues = manifest_issues(manifest)
            if sandbox:
                committed = evidence.get("edit_commit")
            else:
                controller = load(PRIVATE / "logs" / f"{session}.plan.json") or {}
                committed = controller.get("_controller_edit")
            if not committed or manifest.get("edit_commit") != committed or manifest.get("revision") != committed.get("revision"):
                issues.append("Commit the selected edit against the active revision before delivery")
            if issues:
                gaps.append("manifest.json does not follow shared schema 2: " +
                            "; ".join(issues) +
                            ". Update archive and delivery hashes after repair.")
        except (ValueError, OSError) as error:
            gaps.append("Could not read manifest.json: " + type(error).__name__)
    if "quality-review.json" in by_name:
        try:
            url = download_url(by_name["quality-review.json"])
            if urllib.parse.urlparse(url).scheme != "https":
                raise ValueError("Expected HTTPS review URL")
            with urllib.request.urlopen(url, timeout=30) as response:
                review = json.load(response)
            expected_hash = next((f.get("sha256") for f in receipt.get("files", [])
                                  if f.get("basename", f.get("filename")) == "final.mp4"), None)
            if not expected_hash:
                gaps.append("Delivery receipt must hash final.mp4")
            presentation = manifest.get("presentation") if manifest.get("presentation_version") == 1 else None
            for issue in review_issues(review, expected_hash, manifest.get("brief", {}).get("mandatory_requirements"), presentation=presentation):
                gaps.append("Creative review: " + issue)
            if presentation is not None:
                from presentation_contract import voice_review_issues
                if sandbox:
                    report = evidence.get("media_review")
                    if not report or report.get("reviewed_sha256") != expected_hash or not report.get("coverage_complete"):
                        gaps.append("缺少与定稿哈希匹配的沙箱完整审查证据。")
                else:
                    controller = load(PRIVATE / "logs" / f"{session}.plan.json") or {}
                    report = controller.get("_controller_media_reviews", {}).get(expected_hash)
                gaps.extend(voice_review_issues(manifest, report, expected_hash))
        except (ValueError, OSError) as error:
            gaps.append("Could not read quality-review.json: " + type(error).__name__)
    return gaps


def finish_delivery(client, session, result, previous_delivery=None, *,
                    delivery="full", output=None, previous_video_ids=()):
    if not result["end_turn"]:
        return dict(result, delivery_complete=False)
    if delivery == "full":
        gaps = delivery_gaps(client, session, previous_delivery)
    else:
        from video_delivery import check_video_delivery
        gaps, item = check_video_delivery(client, session, output or ROOT / "outputs" / session,
                                          previous_ids=previous_video_ids)
        if item:
            result = dict(result, delivery_mode=delivery, video_file_id=item["id"], video_sha256=item["sha256"])
    return dict(result, delivery_complete=not gaps, gaps=gaps)


def seed_audio_vault_id():
    configured = os.environ.get("A2V_SEED_AUDIO_VAULT_ID")
    return configured or load(PRIVATE / "seed-audio-vault.json", {}).get("vault_id")


def sandbox_ark_vault_id():
    return os.environ.get("A2V_SANDBOX_ARK_VAULT_ID") or load(PRIVATE / "sandbox-ark-vault.json", {}).get("vault_id")


def task_events(prompt):
    return {"events": [{"type": "user.message", "content": [{"type": "text", "text": prompt}]}]}


def create_session(client, title, resources, model_override=None, *, record_latest=True, latest_agent=False, agent_override=None):
    current = state()
    agent = {"type": "agent", "id": current["agent_id"], "version": current["agent_version"]}
    if latest_agent:
        del agent["version"]
    if model_override:
        agent.update(type="agent_with_overrides", model=model_override)
    elif latest_agent:
        agent = current["agent_id"]
    account = os.environ.get("A2V_TOS_ACCOUNT_ID")
    if not account:
        raise ValueError("Set A2V_TOS_ACCOUNT_ID to create a Studio workspace")
    environment_id = current["environment_id"]
    config = client.request("GET", "/environments/" + environment_id)["config"]
    tos = config.get("tos") or {}
    if not tos.get("bucket") or not tos.get("prefix"):
        raise ValueError("Configure the Studio environment TOS bucket and prefix for workspaces")
    key = tos["prefix"].rstrip("/") + "/work/" + uuid.uuid4().hex + "/"
    workspace = {"type": "tos", "access": "read_write",
                 "tos_bucket": tos["bucket"], "tos_key": key}
    # MA checks that the prefix exists before creating the session.
    tos_download.tos_client(account).put_object(tos["bucket"], key + ".mount", content=b"a2v2")
    env = dict(config["env"], A2V_RUNTIME_DIR=config["env"]["A2V_WORK_DIR"],
               A2V_WORK_DIR="/mnt/session/storage")
    body = {
        "agent": agent_override or agent, "title": title, "resources": [*resources, workspace],
        "environment": {"type": "environment_with_overrides", "id": environment_id,
                        "config": {"type": "cloud", "env": env}},
    }
    vaults = [seed_audio_vault_id()]
    if current.get("sandbox_production"):
        vault_id = sandbox_ark_vault_id()
        if not vault_id:
            raise ValueError("沙箱制作需要配置 A2V_SANDBOX_ARK_VAULT_ID")
        vaults.append(vault_id)
    if any(vaults):
        body["vault_ids"] = list(dict.fromkeys(vault_id for vault_id in vaults if vault_id))
    result = client.request("POST", "/sessions", body)
    presentation_version = int(load(ROOT / "config/agent.json").get("metadata", {}).get("presentation_version", "0"))

    def record_session(latest):
        latest["sessions"].append({
            "id": result["id"], "title": title, "created_at": result.get("created_at"),
            "status": result.get("status"), "agent_id": current["agent_id"],
            "environment_id": current["environment_id"], "agent_version": result["agent"]["version"] if latest_agent else current["agent_version"],
            "inputs": resources, "workspace": workspace, "presentation_version": presentation_version,
            "sandbox_production": bool(current.get("sandbox_production")),
            "model_override": model_override})
        if record_latest:
            latest["latest_session_id"] = result["id"]

    update_state(record_session)
    return result


def run(client, args):
    from video_delivery import delivery_mode, video_records
    model_override = None
    if args.model_config:
        if args.session:
            raise ValueError("--model-config applies to a new Session, not a running snapshot.")
        model_override = load(Path(args.model_config))
        if not isinstance(model_override, dict) or not model_override.get("id"):
            raise ValueError("Model config needs a model id.")
        if external_model(model_override):
            required = {"provider", "base_url", "protocol", "reasoning_effort"}
            if not required <= model_override.keys():
                raise ValueError("External model config needs provider, base_url, protocol and reasoning_effort.")
            if model_override["protocol"] not in ("anthropic_messages", "openai_chat_completions", "openai_responses"):
                raise ValueError("Expected anthropic_messages, openai_chat_completions or openai_responses.")
            if model_override["reasoning_effort"] != "high":
                raise ValueError("External film models require reasoning_effort=high.")
    prompt = Path(args.prompt_file).read_text() if args.prompt_file else args.brief
    deployed = state()
    recorded = next((item for item in deployed["sessions"] if item["id"] == args.session), {})
    mode = ("full" if getattr(args, "full_delivery", False) else delivery_mode(prompt)
            if prompt else recorded.get("delivery_mode", "full"))
    if (args.asset or args.file_id) and not prompt:
        raise ValueError("Materials require --brief or --prompt-file.")
    if len(args.asset) + len(args.file_id) > 100:
        raise ValueError("A Session supports at most 100 materials.")
    resources = [client.upload_asset(Path(path)) for path in args.asset]
    for file_id in args.file_id:
        item = client.request("GET", "/files/" + file_id)
        if item.get("status") != "active" or item.get("purpose") != "agent":
            raise ValueError(f"Input file must be active with purpose=agent: {file_id}")
        resources.append({"type": "file", "file_id": file_id,
                          "mount_path": file_id + "-" + safe_basename(item["filename"])})
    if not args.session:
        if not prompt:
            raise ValueError("A new run requires --brief or --prompt-file")
        session = create_session(client, args.title, resources, model_override)["id"]
        print("Created session", session, flush=True)
    else:
        session = args.session
        for resource in resources:
            client.request("POST", f"/sessions/{session}/resources", resource)
        if not prompt:
            resume_pending_actions(client, session)
    if resources:
        prompt += "\n\n已上传素材（相对于会话上传目录）\n" + "\n".join(
            "- " + item["mount_path"] for item in resources)
    previous_delivery = None
    previous_video_ids = recorded.get("previous_video_ids", []) if not prompt else []
    if args.session and prompt:
        if mode == "video":
            previous_video_ids = [item["id"] for item in video_records(client, session)]
        else:
            previous_delivery = next((item["id"] for item in output_records(client, session)
                                      if item["filename"] == "delivery.json"), None)
    def record_delivery_mode(latest):
        for item in latest["sessions"]:
            if item["id"] == session:
                item.update(delivery_mode=mode, previous_video_ids=previous_video_ids)
                item.pop("last_delivery", None)
                item.pop("last_turn", None)
    if prompt:
        update_state(record_delivery_mode)
    if prompt and getattr(args, "full_delivery", False):
        prompt += "\n\n请交付完整可重放工程包。"
    task = task_events(prompt) if prompt else None
    if getattr(args, "detach", False):
        if task:
            client.request("POST", f"/sessions/{session}/events", task)
        print(json.dumps({"session_id": session, "submitted": bool(prompt),
                          "observer": "scripts/ma_watch.py"}), flush=True)
        return
    result = stream_turn(client, session, task, args.timeout)
    if args.repair_attempts >= 0:
        result = finish_delivery(client, session, result, previous_delivery, delivery=mode,
                                 previous_video_ids=previous_video_ids)
    def record_turn(latest):
        for item in latest["sessions"]:
            if item["id"] == session:
                item["last_turn"] = result
    update_state(record_turn)
    print(json.dumps(result), flush=True)
    if not result["end_turn"]:
        raise RuntimeError("Turn did not finish normally; inspect stop_reason.")
    if result.get("delivery_complete") is False:
        raise RuntimeError("Delivery incomplete; inspect gaps and send an explicit follow-up if needed.")


class DownloadLinkUnavailable(RuntimeError):
    """An output is registered but Files did not provide a usable link."""


def download(client, session, output, include_staging=False, include_auxiliary=False, *,
             delivery_file_id=None, allow_partial=False, gateway_links=False):
    directory = Path(output).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    allowed = None
    expected_hashes = {}
    receipt_id = None
    if not include_auxiliary and not include_staging:
        receipt = next((item for item in output_records(client, session)
                        if item.get("filename") == "delivery.json"
                        and item.get("status") == "active"
                        and (delivery_file_id is None or item["id"] == delivery_file_id)), None)
        if delivery_file_id is not None and receipt is None:
            raise RuntimeError("The published delivery file list is no longer available.")
        if receipt:
            receipt_id = receipt["id"]
            url = download_url(receipt)
            if urllib.parse.urlparse(url).scheme != "https":
                raise DownloadLinkUnavailable("Delivery receipt has no HTTPS URL.")
            with urllib.request.urlopen(url, timeout=30) as response:
                receipt_bytes = response.read()
                delivery = json.loads(receipt_bytes)
            expected_hashes["delivery.json"] = digest(receipt_bytes)
            items = delivery.get("files", [])
            if not isinstance(items, list):
                raise ValueError("delivery.json files must be a list.")
            allowed = {"delivery.json"}
            for item in items:
                name = next((item.get(k) for k in ("basename", "name", "filename", "path")
                             if item.get(k)), None)
                if not name or Path(name).name != name:
                    raise ValueError("Delivery receipt must list plain file basenames.")
                allowed.add(name)
                if not item.get("sha256"):
                    raise ValueError("Delivery files need SHA-256 hashes")
                expected_hashes[name] = item["sha256"]
    previous = load(directory / "download-manifest.json", {})
    cached_ids = ({item["filename"]: item["id"] for item in previous.get("files", [])}
                  if previous.get("session_id") == session else {})
    params = {"scope_id": session, "limit": 100}
    records = []
    selected_names = set()
    unique_video_ids = set()
    if gateway_links:
        # Older receipts bind content hashes rather than Files IDs. Use their
        # existing hash-based download path when revisions share a basename.
        by_name = {}
        for record in output_records(client, session):
            name = record.get("filename", "")
            if record.get("status") == "active" and is_video_file(name, record.get("mime_type")):
                by_name.setdefault(name, []).append(record["id"])
        unique_video_ids = {ids[0] for ids in by_name.values() if len(ids) == 1}
    while True:
        result = client.request("GET", "/files?" + urllib.parse.urlencode(params))
        for item in result.get("data") or []:
            # ViewMedia registers temporary previews under this directory too.
            if not include_staging and ".staging" in Path(item.get("description", "")).parts:
                continue
            if item.get("scope", {}).get("id") not in (None, session):
                raise RuntimeError("File scope mismatch")
            if item.get("status") != "active":
                print("Not ready", item["id"], item.get("status"), flush=True)
                continue
            filename = Path(item["filename"]).name
            if filename in ("", ".", ".."):
                raise ValueError("Invalid output filename")
            if allowed is not None and filename not in allowed:
                continue
            if filename in selected_names:
                continue
            if filename == "delivery.json" and receipt_id and item["id"] != receipt_id:
                continue
            if not include_auxiliary and filename.endswith("_meta.json"):
                continue
            if gateway_links and filename == "final-feishu.mp4":
                selected_names.add(filename)
                continue
            if gateway_links and item["id"] in unique_video_ids:
                records.append({"id": item["id"], "filename": filename, "bytes": item["bytes"],
                                "mime_type": item.get("mime_type"), "sha256": expected_hashes.get(filename)})
                selected_names.add(filename)
                continue
            target = directory / filename
            url = download_url(item)
            if not url or urllib.parse.urlparse(url).scheme != "https":
                raise DownloadLinkUnavailable(f"No HTTPS download URL for {item['id']}")
            expected_hash = expected_hashes.get(filename)
            if (cached_ids.get(filename) == item["id"] and target.exists() and expected_hash
                    and digest(target.read_bytes()) == expected_hash):
                selected_names.add(filename)
                records.append({"id": item["id"], "filename": filename, "bytes": target.stat().st_size,
                                "sha256": expected_hash, "reused": True})
                continue
            if target.exists() and not expected_hash:
                # Never overwrite a different artifact with a colliding basename.
                filename = item["id"] + "-" + filename
                target = directory / filename
            partial = target.with_suffix(target.suffix + ".part")
            try:
                with urllib.request.urlopen(url, timeout=120) as response, partial.open("wb") as file:
                    while True:
                        block = response.read(1024 * 1024)
                        if not block:
                            break
                        file.write(block)
                expected = item.get("bytes")
                if partial.stat().st_size == 0 or (expected and partial.stat().st_size != expected):
                    raise RuntimeError(f"Download size mismatch: {filename}")
                if expected_hash and digest(partial.read_bytes()) != expected_hash:
                    print("Skipped obsolete registered version", filename, item["id"], flush=True)
                    partial.unlink()
                    continue
                if target.exists():
                    history = directory / ".history"
                    history.mkdir(exist_ok=True)
                    target.replace(history / (digest(target.read_bytes()) + "-" + target.name))
                partial.replace(target)
            except urllib.error.HTTPError as error:
                raise RuntimeError(f"Download failed HTTP {error.code} for {item['id']}") from None
            record = {k: item.get(k) for k in ("id", "bytes", "mime_type", "description")}
            record.update(filename=filename, sha256=digest(target.read_bytes()))
            records.append(record)
            selected_names.add(filename)
            print("Downloaded", filename, target.stat().st_size, flush=True)
        if not result.get("has_more"):
            break
        params["after"] = result["last_id"]
    if not records:
        raise RuntimeError("Session has no downloadable outputs yet.")
    if allowed is not None and not allow_partial and not allowed <= selected_names:
        raise RuntimeError("Receipt versions were not downloaded: " + ", ".join(sorted(allowed-selected_names)))
    manifest = {"session_id": session, "files": records}
    if receipt_id:
        manifest.update(delivery_file_id=receipt_id, missing_files=sorted(allowed - selected_names))
    save(directory / "download-manifest.json", manifest)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("deploy")
    sub.add_parser("sync-agent")
    sub.add_parser("sync", help="Publish changed skills, update environment and agent.")
    sub.add_parser("audit")
    p = sub.add_parser("run")
    brief = p.add_mutually_exclusive_group()
    brief.add_argument("--prompt-file")
    brief.add_argument("--brief", help="A short natural-language request; routing is autonomous.")
    p.add_argument("--asset", action="append", default=[], help="Local material; repeat for multiple inputs.")
    p.add_argument("--file-id", action="append", default=[], help="Reuse an active Files API input.")
    p.add_argument("--session")
    p.add_argument("--model-config", help="JSON model configuration for a new Session only.")
    p.add_argument("--title", default="anything2video integration")
    p.add_argument("--timeout", type=int, default=2400)
    p.add_argument("--detach", action="store_true",
                   help="Submit once without SSE; observe with ma_watch.py.")
    p.add_argument("--full-delivery", action="store_true", help="Require a replayable production package.")
    p.add_argument("--no-delivery-check", action="store_const", const=-1, dest="repair_attempts",
                   help="Skip delivery checks after the requested turn.")
    p.add_argument("--repair-attempts", type=int, default=0, help=argparse.SUPPRESS)
    p = sub.add_parser("finish", help="Check the deliverables in an idle Session.")
    p.add_argument("--session")
    p.add_argument("--full-delivery", action="store_true", help="Require a replayable production package.")
    p.add_argument("--repair-attempts", type=int, help=argparse.SUPPRESS)
    p.add_argument("--timeout", type=int, help=argparse.SUPPRESS)
    p = sub.add_parser("status")
    p.add_argument("--session")
    p = sub.add_parser("download")
    p.add_argument("--session")
    p.add_argument("--output")
    p.add_argument("--include-staging", action="store_true",
                   help="Also download temporary ViewMedia previews for diagnostics.")
    p.add_argument("--include-auxiliary", action="store_true",
                   help="Include files outside delivery.json, including provider metadata.")
    args = parser.parse_args()
    model_config = load(Path(args.model_config)) if getattr(args, "model_config", None) else None
    client = Client(model_config=model_config)
    if args.command == "deploy":
        deploy(client)
    elif args.command == "sync-agent":
        sync_agent(client)
    elif args.command == "sync":
        sync_agent(client, sync=True)
    elif args.command == "audit":
        audit(client)
    elif args.command == "run":
        run(client, args)
    else:
        session = args.session or state().get("latest_session_id")
        if not session:
            raise ValueError("No session recorded; supply --session")
        if args.command == "status":
            result = client.request("GET", "/sessions/" + session)
            print(client.clean({k: result.get(k) for k in
                               ("id", "status", "stop_reason", "usage", "error", "created_at", "updated_at")}))
        elif args.command == "finish":
            info = client.request("GET", "/sessions/" + session)
            if info["status"] != "idle":
                raise ValueError("Session is not idle; keep listening with run --session.")
            item = next((item for item in state()["sessions"] if item["id"] == session), {})
            mode = "full" if args.full_delivery else item.get("delivery_mode", "full")
            result = finish_delivery(client, session,
                                     {"session_id": session, "stop_reason": "end_turn", "end_turn": True},
                                     delivery=mode,
                                     previous_video_ids=item.get("previous_video_ids", []))
            update_state(lambda latest: [
                item.update(last_delivery=result, delivery_mode=mode)
                for item in latest["sessions"] if item["id"] == session])
            print(client.clean(result))
            if not result["delivery_complete"]:
                raise RuntimeError("Delivery remains incomplete; inspect the reported gaps.")
        else:
            item = next((item for item in state()["sessions"] if item["id"] == session), {})
            if item.get("delivery_mode") == "video" and not (args.include_staging or args.include_auxiliary):
                from video_delivery import check_video_delivery
                result = item.get("last_delivery") or item.get("last_turn") or {}
                output = Path(args.output) if args.output else ROOT / "outputs" / session
                gaps, video = check_video_delivery(client, session, output,
                                                   previous_ids=item.get("previous_video_ids", ()),
                                                   file_id=result.get("video_file_id"))
                if gaps:
                    raise RuntimeError("；".join(gaps))
                print("成片", output / video["filename"])
            else:
                download(client, session, args.output or ROOT / "outputs", args.include_staging, args.include_auxiliary)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError, KeyError, OSError, urllib.error.URLError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
