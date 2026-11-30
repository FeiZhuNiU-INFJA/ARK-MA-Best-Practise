#!/usr/bin/env python3
"""Managed Agents deployment, execution and download client (Python stdlib)."""
import argparse
import contextlib
import fcntl
import hashlib
import io
import json
import mimetypes
import os
from pathlib import Path
import re
import shlex
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from contract import manifest_issues
from prepare import environment_config, skill_files
from production_gate import action_response

ROOT = Path(os.environ.get("A2V_PROJECT_ROOT", Path(__file__).resolve().parents[1])).resolve()


def load_env(path):
    """Load the project .env without executing shell code; shell values take priority."""
    if not path.is_file():
        return
    for number, raw in enumerate(path.read_text().splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        key, separator, value = line.partition("=")
        key = key.strip()
        if not separator or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            raise ValueError(f"Invalid environment assignment at {path}:{number}")
        try:
            tokens = shlex.split(value, comments=True)
        except ValueError:
            raise ValueError(f"Invalid environment value at {path}:{number}") from None
        if len(tokens) > 1:
            raise ValueError(f"Quote values containing spaces at {path}:{number}")
        os.environ.setdefault(key, tokens[0] if tokens else "")


sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.a2v_gateway import tos_download
from common.a2v_gateway.video_request import is_video_file


def download_url(record):
    return tos_download.download_url(record, ROOT, max_age=24 * 60 * 60)


def has_download_source(record):
    return bool(record.get("download_url") or tos_download.private_object(record, ROOT))


load_env(ROOT / ".env")
STATE_PATH = ROOT / "config/deployment-v20261123.json"
LEGACY_STATE_PATH = ROOT / "config/deployment.json"
BASE = os.environ.get("ARK_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3").rstrip("/")
PRIVATE = Path(os.environ.get("A2V_PRIVATE_DIR", Path.home() / ".config/anything2video"))


def load(path, default=None):
    return json.loads(path.read_text()) if path.exists() else default


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    tmp.replace(path)


def digest(value):
    return hashlib.sha256(value).hexdigest()


def file_digest(path):
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


class Client:
    def __init__(self, model_config=None):
        stored = load(PRIVATE / "credentials.json", {})
        self.ark = os.environ.get("ARK_API_KEY") or stored.get("ark_api_key")
        self.tokenlinks_key = os.environ.get("TOKENLINKS_API_KEY") or stored.get("model_api_key")
        self.openrouter_key = os.environ.get("OPENROUTER_API_KEY") or stored.get("openrouter_api_key")
        self.default_model = model_config or load(ROOT / "config/agent.json", {}).get("model", {})
        self.session_models = {}
        if not self.ark:
            raise ValueError("Set ARK_API_KEY or private credentials.json ark_api_key.")
        self.model = self.model_key(self.default_model, required=False)

    def model_key(self, model, required=True):
        host = urllib.parse.urlparse(model.get("base_url", "")).hostname
        if not host:
            return None
        official = host == "openrouter.ai"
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
            for secret in (self.ark, self.tokenlinks_key, self.openrouter_key):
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
        # Session requests use the user-provided external model authorization.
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
            key = self.model_key(model, required=not read_snapshot)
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
            for file in skill_files(directory):
                archive.write(file, str(file.relative_to(directory.parent)))
        boundary = "a2v-" + uuid.uuid4().hex
        body = (
            f'--{boundary}\r\nContent-Disposition: form-data; name="files"; '
            f'filename="{directory.name}.zip"\r\nContent-Type: application/zip\r\n\r\n'
        ).encode() + buffer.getvalue() + f"\r\n--{boundary}--\r\n".encode()
        path = f"/skills/{skill_id}/versions" if skill_id else "/skills"
        return self.request("POST", path, raw=body,
                            content_type=f"multipart/form-data; boundary={boundary}")

    def upload_asset(self, path):
        path = path.resolve()
        if not path.is_file() or path.stat().st_size == 0:
            raise ValueError(f"Missing or empty material: {path}")
        if path.stat().st_size > 512 * 1024 * 1024:
            raise ValueError("Files above 512 MiB need an authorized TOS input resource.")
        boundary = "a2v-" + uuid.uuid4().hex
        filename = safe_basename(path.name)
        mime = mimetypes.guess_type(filename)[0] or "application/octet-stream"
        fields = {"purpose": "agent"}
        tos = load(ROOT / "config/environment.json", {}).get("config", {}).get("tos")
        if tos:
            fields["tos[bucket]"] = tos["bucket"]
            fields["tos[prefix]"] = tos["prefix"].rstrip("/") + "/inputs/"
        with tempfile.TemporaryFile() as body, path.open("rb") as source:
            for field, value in fields.items():
                if "\r" in value or "\n" in value:
                    raise ValueError("Invalid multipart upload field")
                body.write(f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"\r\n\r\n{value}\r\n'.encode())
            body.write((f"--{boundary}\r\n"
                        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
                        f"Content-Type: {mime}\r\n\r\n").encode())
            for block in iter(lambda: source.read(1024 * 1024), b""):
                body.write(block)
            body.write(f"\r\n--{boundary}--\r\n".encode())
            size = body.tell()
            body.seek(0)
            result = self.request("POST", "/files", raw=body, content_length=size,
                                  content_type=f"multipart/form-data; boundary={boundary}")
        deadline = time.monotonic() + 180
        while result.get("status") == "processing":
            if time.monotonic() >= deadline:
                raise RuntimeError(f"Asset still processing: {result['id']}; reuse with --file-id.")
            time.sleep(2)
            result = self.request("GET", "/files/" + result["id"])
        if result.get("status") != "active":
            raise RuntimeError(self.clean(result))
        print("Uploaded material", filename, result["id"], flush=True)
        return {"type": "file", "file_id": result["id"],
                "mount_path": result["id"] + "-" + filename}


def safe_basename(name):
    cleaned = re.sub(r'[^\w.\-]', "_", Path(name).name, flags=re.UNICODE)
    return cleaned if cleaned not in ("", ".", "..") else "material"


def system_prompt():
    return (ROOT / "prompts/system.md").read_text(encoding="utf-8")


def task_events(prompt, snapshot):
    events = [{"type": "user.message", "content": [{"type": "text", "text": prompt}]}]
    system = snapshot.get("agent", {}).get("system") or ""
    if "submit_production_plan" in system:
        events.append({"type": "system.message", "content": [{"type": "text", "text": system}]})
    return {"events": events}


def skill_fingerprint(directory):
    return digest(b"".join(str(p.relative_to(directory)).encode() + b"\0" +
                          p.read_bytes() for p in skill_files(directory)))


def skill_refs(current):
    return [{"type": "custom", "skill_id": x["id"], "version": x["version"]}
            for name, x in current["skills"].items()
            if (ROOT / ".trae/skills" / name / "SKILL.md").exists()]


def sync_skills(client, current):
    for directory in sorted((ROOT / ".trae/skills").iterdir()):
        if not (directory / "SKILL.md").exists():
            continue
        fingerprint = skill_fingerprint(directory)
        existing = current["skills"].get(directory.name)
        if existing and existing["sha256"] == fingerprint:
            continue
        result = client.upload_skill(directory, existing["id"] if existing else None)
        current["skills"][directory.name] = {
            "id": result.get("skill_id") or result["id"],
            "version": result.get("version", result.get("latest_version")),
            "sha256": fingerprint}
        save(STATE_PATH, current)
        print("Published skill", directory.name,
              current["skills"][directory.name]["version"], flush=True)


def state():
    return load(STATE_PATH, {"skills": {}, "sessions": []})


def legacy_state():
    return load(LEGACY_STATE_PATH, {})


def session_payload(current, title, resources, model_override=None, vault_ids=None, *, latest_agent=False):
    if latest_agent:
        agent = current["agent_id"]
    else:
        agent = {"type": "agent_with_overrides", "id": current["agent_id"],
             "version": current["agent_version"], "system": system_prompt()}
        if model_override:
            agent["model"] = model_override
    payload = {"agent": agent, "environment_id": current["environment_id"],
               "title": title, "resources": resources}
    if vault_ids is None:
        default_vault = os.environ.get("A2V_TTS_VAULT_ID")
        vault_ids = [default_vault] if default_vault else current.get("vault_ids", [])
    if vault_ids:
        payload["vault_ids"] = vault_ids
    return payload


def create_session(client, payload):
    account = os.environ.get("A2V_TOS_ACCOUNT_ID")
    if not account:
        raise ValueError("Set A2V_TOS_ACCOUNT_ID to create an Anything2Video workspace")
    environment_id = payload["environment_id"]
    config = client.request("GET", "/environments/" + environment_id)["config"]
    tos = config.get("tos") or {}
    if not tos.get("bucket") or not tos.get("prefix"):
        raise ValueError("Configure the environment TOS bucket and prefix for workspaces")
    key = tos["prefix"].rstrip("/") + "/work/" + uuid.uuid4().hex + "/"
    workspace = {"type": "tos", "access": "read_write", "tos_bucket": tos["bucket"], "tos_key": key}
    # MA validates that the mounted prefix already exists.
    tos_download.tos_client(account).put_object(tos["bucket"], key + ".mount", content=b"a2v")
    body = dict(payload, resources=[*payload["resources"], workspace])
    return client.request("POST", "/sessions", body)


def update_state(change):
    PRIVATE.mkdir(parents=True, exist_ok=True)
    with (PRIVATE / "deployment.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        latest = state()
        change(latest)
        save(STATE_PATH, latest)


def deploy(client):
    current = state()
    for directory in sorted((ROOT / ".trae/skills").iterdir()):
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
        config = environment_config(ROOT)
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
            reply, accepted_plan = action_response(use, accepted_plan)
            if reply:
                replies.append(reply)
    if replies:
        client.request("POST", f"/sessions/{session}/events", {"events": replies})
        save(plan_path, accepted_plan)
        print("Recovered pending production actions", session, len(replies), flush=True)


def stream_turn(client, session, prompt=None, max_seconds=2400):
    log_dir = PRIVATE / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(log_dir, 0o700)
    log_path = log_dir / f"{session}.jsonl"
    plan_path = log_dir / f"{session}.plan.json"
    accepted_plan = load(plan_path)
    pending = {}
    started = time.monotonic()
    sent = prompt is None
    interrupted = False
    seen = set()
    request_body = None
    if prompt is not None:
        snapshot = client.request("GET", f"/sessions/{session}")
        request_body = task_events(prompt, snapshot)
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
                    client.request("POST", f"/sessions/{session}/events", request_body)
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
                                reply, updated_plan = action_response(use, accepted_plan)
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
    if sync and not current.get("reuse_environment"):
        environment = environment_config(ROOT)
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
        directory = ROOT / ".trae/skills" / name
        checks["local_skill:" + name] = skill_fingerprint(directory) == item["sha256"]
    report = {
        "agent_id": remote["id"], "version": remote["version"],
        "matches_local_configuration": all(checks.values()), "checks": checks,
        "model": remote["model"], "tools": remote.get("tools", []),
        "provenance_note": "Tool model bindings are configuration evidence; per-task model IDs may not be returned."
    }
    print(client.clean(report))
    if not report["matches_local_configuration"]:
        raise RuntimeError("Cloud configuration differs from saved local files.")


def output_records(client, session):
    params = {"scope_id": session, "purpose": "agent", "limit": 100}
    records = []
    while True:
        result = client.request("GET", "/files?" + urllib.parse.urlencode(params))
        records.extend(item for item in (result.get("data") or [])
                       if ".staging" not in Path(item.get("description") or "").parts)
        if not result.get("has_more"):
            return records
        params["after"] = result["last_id"]


def delivery_gaps(client, session, previous_delivery=None):
    """Check registered artifacts, not just an end_turn model response."""
    records = output_records(client, session)
    by_name = {}
    for item in records:
        if item.get("status") == "active" and item.get("bytes", 0) > 0:
            by_name.setdefault(item["filename"], item)
    required = ("final.mp4", "storyboard.png", "contact-sheet.jpg", "manifest.json",
                "verification.json", "source.zip", "delivery.json")
    gaps = ["Missing registered deliverable: " + name for name in required if name not in by_name]
    if previous_delivery and by_name.get("delivery.json", {}).get("id") == previous_delivery:
        gaps.append("delivery.json still points to the previous turn; publish an updated delivery receipt.")
    if "verification.json" in by_name:
        url = download_url(by_name["verification.json"])
        if urllib.parse.urlparse(url).scheme != "https":
            gaps.append("Verification has no HTTPS download URL.")
        else:
            try:
                with urllib.request.urlopen(url, timeout=30) as response:
                    report = json.load(response)
                if report.get("technical_pass") is not True:
                    gaps.append("verification.json must contain measured technical_pass=true, or an honest unresolved partial result.")
            except (ValueError, OSError) as error:
                gaps.append("Could not read verification.json: " + type(error).__name__)
    if "manifest.json" in by_name:
        url = download_url(by_name["manifest.json"])
        try:
            if urllib.parse.urlparse(url).scheme != "https":
                raise ValueError("Expected HTTPS")
            with urllib.request.urlopen(url, timeout=30) as response:
                manifest = json.load(response)
            issues = manifest_issues(manifest)
            if issues:
                gaps.append("manifest.json does not follow shared schema 2: " +
                            "; ".join(issues) +
                            ". Update archive and delivery hashes after repair.")
        except (ValueError, OSError) as error:
            gaps.append("Could not read manifest.json: " + type(error).__name__)
    return gaps


def finish_delivery(client, session, result, max_seconds, repair_attempts, previous_delivery=None):
    repairs = []
    deadline = time.monotonic() + max_seconds
    for attempt in range(repair_attempts + 1):
        if not result["end_turn"]:
            if result.get("stop_reason") not in ("retries_exhausted", "max_tokens", "error"):
                return dict(result, delivery_complete=False, repairs=repairs)
            gaps = ["Previous model turn stopped: " + str(result.get("stop_reason"))]
        else:
            gaps = delivery_gaps(client, session, previous_delivery)
        if not gaps:
            return dict(result, delivery_complete=True, repairs=repairs)
        remaining = int(deadline - time.monotonic())
        if attempt == repair_attempts or remaining <= 0:
            return dict(result, delivery_complete=False, gaps=gaps, repairs=repairs)
        repairs.append({"attempt": attempt + 1, "gaps": gaps})
        print("Automatic delivery repair", attempt + 1, client.clean(gaps), flush=True)
        prompt = (
            "Continue the already authorized video task. The automatic delivery check found:\n"
            + "\n".join("- " + gap for gap in gaps)
            + "\nReuse completed assets and existing task IDs; do not restart production. "
              "Follow the attached production and delivery skills, finish the required files "
              "in the configured output directory, and measure technical checks. Exact text "
              "belongs in code overlays. Report genuine unresolved failures as partial; "
              "never change a failed check to true without fixing and verifying it."
        )
        result = stream_turn(client, session, prompt, remaining)
    raise AssertionError("Unreachable")


def run(client, args):
    current = state()
    if not args.session and not current.get("agent_id"):
        raise ValueError("Deploy the current Agent first with scripts/ma.py deploy.")
    if args.session and args.vault_id:
        raise ValueError("--vault-id applies to a new Session only.")
    if args.repair_attempts >= 0:
        snapshot = client.request("GET", f"/sessions/{args.session}") if args.session else {}
        if "submit_production_plan" not in (snapshot.get("agent", {}).get("system") or ""):
            raise ValueError("--repair-attempts requires a legacy Session that publishes delivery.json.")
    model_override = None
    if args.model_config:
        if args.session:
            raise ValueError("--model-config applies to a new Session, not a running snapshot.")
        model_override = load(Path(args.model_config))
        required = {"id", "provider", "base_url", "protocol", "reasoning_effort"}
        if not isinstance(model_override, dict) or not required <= model_override.keys():
            raise ValueError("Model config needs id, provider, base_url, protocol and reasoning_effort.")
        if model_override["protocol"] not in ("anthropic_messages", "openai_responses"):
            raise ValueError("Use a verified MA protocol: anthropic_messages or openai_responses.")
        if model_override["reasoning_effort"] != "high":
            raise ValueError("Seedance MA requires reasoning_effort=high.")
    prompt = Path(args.prompt_file).read_text() if args.prompt_file else args.brief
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
        if not model_override:
            client.default_model = current.get("model") or client.default_model
        result = create_session(client, session_payload(
            current, args.title, resources, model_override=model_override,
            vault_ids=args.vault_id or None))
        session = result["id"]
        def record_session(latest):
            latest["sessions"].append({"id": session, "title": args.title,
                                      "created_at": result.get("created_at"), "status": result.get("status"),
                                      "agent_version": current["agent_version"], "inputs": resources,
                                      "model_override": model_override})
            latest["latest_session_id"] = session
        update_state(record_session)
        print("Created session", session, flush=True)
    else:
        session = args.session
        for resource in resources:
            client.request("POST", f"/sessions/{session}/resources", resource)
        if not prompt:
            resume_pending_actions(client, session)
    if resources:
        prompt += "\n\nAttached materials (relative to the runtime uploads directory):\n" + "\n".join(
            "- " + item["mount_path"] for item in resources)
    previous_delivery = None
    if args.session and prompt and args.repair_attempts >= 0:
        previous_delivery = next((item["id"] for item in output_records(client, session)
                                  if item["filename"] == "delivery.json"), None)
    started = time.monotonic()
    if getattr(args, "detach", False):
        if prompt:
            snapshot = client.request("GET", f"/sessions/{session}")
            client.request("POST", f"/sessions/{session}/events", task_events(prompt, snapshot))
        print(json.dumps({"session_id": session, "submitted": bool(prompt),
                          "observer": "scripts/ma_watch.py"}), flush=True)
        return
    result = stream_turn(client, session, prompt, args.timeout)
    if args.repair_attempts >= 0:
        result = finish_delivery(client, session, result,
                                 max(0, args.timeout - int(time.monotonic() - started)),
                                 args.repair_attempts, previous_delivery)
    def record_turn(latest):
        for item in latest["sessions"]:
            if item["id"] == session:
                item["last_turn"] = result
    update_state(record_turn)
    print(json.dumps(result), flush=True)
    if not result["end_turn"]:
        raise RuntimeError("Turn did not finish normally; inspect stop_reason.")
    if result.get("delivery_complete") is False:
        raise RuntimeError("Delivery incomplete after bounded recovery; inspect gaps and partial outputs.")


class DownloadLinkUnavailable(RuntimeError):
    """An output is registered but Files did not provide a usable link."""


def download(client, session, output, include_staging=False, include_auxiliary=False, *,
             file_ids=None, delivery_file_id=None, allow_partial=False, publication_files=None, gateway_links=False):
    if file_ids is not None:
        file_ids = set(file_ids)
    directory = Path(output).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    allowed = None
    receipt_id = None
    expected_hashes = {}
    if file_ids is None and not include_auxiliary and not include_staging:
        receipt = next((item for item in output_records(client, session)
                        if item.get("filename") == "delivery.json"
                        and item.get("status") == "active"
                        and (delivery_file_id is None or item["id"] == delivery_file_id)), None)
        if delivery_file_id and not receipt:
            raise RuntimeError("The published delivery receipt is no longer available.")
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
                if not name or name in (".", "..") or Path(name).name != name:
                    raise ValueError("Delivery receipt must list plain file basenames.")
                if name == "delivery.json":
                    continue
                allowed.add(name)
                sha256 = item.get("sha256")
                if isinstance(sha256, str) and re.fullmatch(r"[0-9a-fA-F]{64}", sha256):
                    expected_hashes[name] = sha256.lower()
                elif delivery_file_id:
                    raise ValueError(f"Delivery file is missing a valid SHA-256: {name}")
    params = {"scope_id": session, "purpose": "agent", "limit": 100}
    records = []
    selected_names = set()
    previous = load(directory / "download-manifest.json", {})
    cached = ({item["id"]: item for item in previous.get("files", [])}
              if previous.get("session_id") == session else {})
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
            if file_ids is not None and item["id"] not in file_ids:
                continue
            # ViewMedia registers temporary previews under this directory too.
            if not include_staging and ".staging" in Path(item.get("description") or "").parts:
                continue
            if (item.get("scope") or {}).get("id") not in (None, session):
                raise RuntimeError("File scope mismatch")
            if item.get("status") != "active":
                print("Not ready", item["id"], item.get("status"), flush=True)
                continue
            filename = Path(item["filename"]).name
            if filename in ("", ".", ".."):
                raise ValueError("Invalid output filename")
            if allowed is not None and filename not in allowed:
                continue
            if allowed is not None and (filename in selected_names or
                    (filename == "delivery.json" and item["id"] != receipt_id)):
                continue
            if not include_auxiliary and filename.endswith("_meta.json"):
                continue
            expected_hash = expected_hashes.get(filename)
            if publication_files is not None:
                pinned = publication_files[item["id"]]
                if pinned["name"] != filename or pinned["bytes"] != item["bytes"]:
                    raise ValueError("文件登记与本轮发布回执不符：" + filename)
                expected_hash = pinned["sha256"]
            if gateway_links and filename == "final-feishu.mp4":
                selected_names.add(filename)
                continue
            if gateway_links and item["id"] in unique_video_ids:
                records.append({"id": item["id"], "filename": filename, "bytes": item["bytes"],
                                "mime_type": item.get("mime_type"), "sha256": expected_hash})
                selected_names.add(filename)
                continue
            target = directory / filename
            saved = cached.get(item["id"], {})
            cached_name = saved.get("filename", "")
            if ((file_ids is not None or expected_hash) and cached_name
                    and Path(cached_name).name == cached_name and cached_name not in (".", "..")
                    and (file_ids is not None or cached_name == filename)):
                saved_path = directory / cached_name
                if (saved_path.is_file() and saved_path.stat().st_size == item.get("bytes")
                        and file_digest(saved_path) == (expected_hash or saved.get("sha256"))):
                    records.append(saved)
                    selected_names.add(filename)
                    continue
            url = download_url(item)
            if not url or urllib.parse.urlparse(url).scheme != "https":
                raise DownloadLinkUnavailable(f"No HTTPS download URL for {item['id']}")
            if target.exists() and not expected_hash and file_ids != {item["id"]}:
                # Never overwrite a different artifact with a colliding basename.
                filename = item["id"] + "-" + filename
                target = directory / filename
            partial = target.with_suffix(target.suffix + ".part")
            hasher = hashlib.sha256()
            try:
                with urllib.request.urlopen(url, timeout=120) as response, partial.open("wb") as file:
                    while True:
                        block = response.read(1024 * 1024)
                        if not block:
                            break
                        file.write(block)
                        hasher.update(block)
                expected = item.get("bytes")
                if partial.stat().st_size == 0 or (expected and partial.stat().st_size != expected):
                    raise RuntimeError(f"Download size mismatch: {filename}")
                if expected_hash and hasher.hexdigest() != expected_hash:
                    partial.unlink()
                    continue
                partial.replace(target)
            except urllib.error.HTTPError as error:
                raise RuntimeError(f"Download failed HTTP {error.code} for {item['id']}") from None
            record = {k: item.get(k) for k in ("id", "bytes", "mime_type", "description")}
            record.update(filename=filename, original_filename=item["filename"], sha256=hasher.hexdigest())
            records.append(record)
            selected_names.add(filename)
            print("Downloaded", filename, target.stat().st_size, flush=True)
        if not result.get("has_more"):
            break
        params["after"] = result["last_id"]
    if not records:
        raise RuntimeError("Session has no downloadable outputs yet.")
    if file_ids is not None and {record["id"] for record in records} != file_ids:
        raise RuntimeError("Some selected output files are no longer available.")
    missing = sorted(allowed - selected_names) if allowed is not None else []
    if delivery_file_id and missing and not allow_partial:
        raise RuntimeError("Receipt versions were not downloaded: " + ", ".join(missing))
    manifest = {"session_id": session, "files": records}
    if receipt_id:
        manifest.update(delivery_file_id=receipt_id, missing_files=missing)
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
    p.add_argument("--vault-id", action="append", default=[],
                   help="Vault ID for a new Session; repeat as needed. Falls back to A2V_TTS_VAULT_ID.")
    p.add_argument("--repair-attempts", type=int, default=-1,
                   help="Legacy delivery.json repair budget; for old Sessions only.")
    p = sub.add_parser("finish", help="Check and repair an idle legacy Session using delivery.json.")
    p.add_argument("--session")
    p.add_argument("--repair-attempts", type=int, default=2)
    p.add_argument("--timeout", type=int, default=2400)
    p = sub.add_parser("status")
    p.add_argument("--session")
    p = sub.add_parser("download")
    p.add_argument("--session")
    p.add_argument("--output", default=str(ROOT / "outputs"))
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
            if "submit_production_plan" not in (info.get("agent", {}).get("system") or ""):
                raise ValueError("The current Agent publishes delivery.md and source/index.json; use download to inspect its output.")
            if info["status"] != "idle":
                raise ValueError("Session is not idle; keep listening with run --session.")
            result = finish_delivery(client, session,
                                     {"session_id": session, "stop_reason": "end_turn", "end_turn": True},
                                     args.timeout, args.repair_attempts)
            update_state(lambda latest: [
                item.update(last_delivery=result) for item in latest["sessions"] if item["id"] == session])
            print(client.clean(result))
            if not result["delivery_complete"]:
                raise RuntimeError("Delivery remains incomplete after bounded recovery.")
        else:
            download(client, session, args.output, args.include_staging, args.include_auxiliary)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError, KeyError, OSError, urllib.error.URLError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
