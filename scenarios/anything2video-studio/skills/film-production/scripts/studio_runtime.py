"""Shared file, Ark API and artifact helpers for the self-contained production Skill."""
import json
import mimetypes
import os
from pathlib import Path
import re
import shlex
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

SKILL_ROOT = Path(__file__).resolve().parents[1]
ROOT = Path(os.environ.get("A2V_PROJECT_ROOT", SKILL_ROOT.parents[1])).resolve()
REVIEWER_CONFIG = SKILL_ROOT / "config/reviewer.json"


def load(path, default=None):
    return json.loads(path.read_text()) if path.exists() else default


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    tmp.replace(path)


def load_env(path):
    """Read environment assignments without executing shell code."""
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


load_env(ROOT / ".env")
PRIVATE = Path(os.environ.get("A2V_PRIVATE_DIR", ROOT / ".runtime"))


def safe_basename(name):
    cleaned = re.sub(r'[^\w.\-]', "_", Path(name).name, flags=re.UNICODE)
    return cleaned if cleaned not in ("", ".", "..") else "material"


def artifact_url(client, record):
    resolver = getattr(type(client), "download_url", None)
    return client.download_url(record) if resolver else record.get("download_url", "")


def output_records(client, session):
    params = {"scope_id": session, "purpose": "agent", "limit": 100}
    records = []
    while True:
        result = client.request("GET", "/files?" + urllib.parse.urlencode(params))
        records.extend(item for item in (result.get("data") or [])
                       if ".staging" not in Path(item.get("description", "")).parts)
        if not result.get("has_more"):
            return records
        params["after"] = result["last_id"]


def upload_asset(client, path, tos=None):
    """Upload through the caller's API client, including the sandbox Vault client."""
    path = path.resolve()
    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"Missing or empty material: {path}")
    if path.stat().st_size > 512 * 1024 * 1024:
        raise ValueError("Files above 512 MiB need an authorized TOS input resource.")
    boundary = "a2v-" + uuid.uuid4().hex
    filename = safe_basename(path.name)
    mime = mimetypes.guess_type(filename)[0] or "application/octet-stream"
    fields = {"purpose": "agent"}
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
        result = client.request("POST", "/files", raw=body, content_length=size,
                                content_type=f"multipart/form-data; boundary={boundary}")
    deadline = time.monotonic() + 180
    while result.get("status") == "processing":
        if time.monotonic() >= deadline:
            raise RuntimeError(f"Asset still processing: {result['id']}; reuse with --file-id.")
        time.sleep(2)
        result = client.request("GET", "/files/" + result["id"])
    if result.get("status") != "active":
        raise RuntimeError(client.clean(result))
    print("Uploaded material", filename, result["id"], flush=True)
    return {"type": "file", "file_id": result["id"],
            "mount_path": result["id"] + "-" + filename}


class Client:
    """Native Ark client for standalone production and review commands."""
    def __init__(self):
        load_env(ROOT / ".env")
        stored = load(PRIVATE / "credentials.json", {})
        self.ark = os.environ.get("ARK_API_KEY") or stored.get("ark_api_key")
        if not self.ark:
            raise ValueError("Set ARK_API_KEY or private credentials.json ark_api_key.")
        self.base = os.environ.get("ARK_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3").rstrip("/")

    def clean(self, value):
        rendered = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
        rendered = rendered.replace(self.ark, "[REDACTED]")
        return re.sub(r'https://[^\s"<>\\]*[?][^\s"<>\\]*', "[SIGNED_URL]", rendered)

    def request(self, method, path, data=None, *, raw=None, content_type=None,
                content_length=None, timeout=120):
        if not path.startswith("/") or path.startswith("//"):
            raise ValueError("Expected a relative Ark API path")
        headers = {"Authorization": "Bearer " + self.ark}
        if data is not None:
            raw = json.dumps(data).encode()
            content_type = "application/json"
        if content_type:
            headers["Content-Type"] = content_type
        if content_length is not None:
            headers["Content-Length"] = str(content_length)
        req = urllib.request.Request(self.base + path, data=raw, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                body = response.read()
                return json.loads(body) if body else {}
        except urllib.error.HTTPError as error:
            with error:
                raise RuntimeError(f"HTTP {error.code} {path}: {self.clean(error.read().decode())}") from None

    def upload_asset(self, path):
        return upload_asset(self, path)
