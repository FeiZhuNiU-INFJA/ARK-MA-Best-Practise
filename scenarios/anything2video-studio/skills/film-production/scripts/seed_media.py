"""Seed APIs with session-scoped inputs, bounded spend and durable results."""
import base64
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile

from seed_media_request import MODELS, build_request, fields, integer, require

MIB = 1024 * 1024
TERMINAL = {"failed", "cancelled", "expired"}


def _entry(work, output):
    return work / hashlib.sha256(output.encode()).hexdigest()


def _download(url, path, limit, expected=None):
    parsed = urllib.parse.urlsplit(url)
    require(parsed.scheme == "https" and parsed.hostname and not parsed.username and not parsed.password,
            "Seed media URL must use HTTPS")
    digest = hashlib.sha256()
    size = 0
    partial = path.with_suffix(path.suffix + ".part")
    try:
        with urllib.request.urlopen(url, timeout=40) as response, partial.open("wb") as out:
            require(urllib.parse.urlsplit(response.geturl()).scheme == "https", "Expected HTTPS download")
            while block := response.read(MIB):
                size += len(block)
                require(size <= limit, "Seed artifact exceeds download limit")
                digest.update(block)
                out.write(block)
        actual = digest.hexdigest()
        require(size and (expected is None or expected == actual), "Seed artifact SHA-256 or size mismatch")
        partial.replace(path)
        return actual
    finally:
        partial.unlink(missing_ok=True)


def _references(client, session, plan, refs):
    from PIL import Image
    from studio_runtime import artifact_url, output_records
    assets = {asset["id"]: asset for asset in plan["assets"]}
    sandbox = bool(getattr(type(client), "artifact_path", None))
    records = output_records(client, session) if refs and not sandbox else []
    result = []
    with tempfile.TemporaryDirectory(prefix="seed-refs-") as temp:
        for index, ref in enumerate(refs):
            role = ref["role"]
            asset = assets[ref["asset_id"]]
            basename = asset.get("published_basename") or PurePosixPath(asset["path"]).name
            expected = asset.get("sha256")
            require(isinstance(expected, str) and re.fullmatch(r"[0-9a-f]{64}", expected),
                    "Seed references need a published SHA-256: " + ref["asset_id"])
            limit = 30 * MIB - 1
            if sandbox:
                path = client.artifact_path(basename, expected, limit)
            else:
                path = Path(temp) / (str(index) + Path(basename).suffix.lower())
                for record in records:
                    if (record.get("filename") != basename or record.get("status") != "active"
                            or (record.get("scope") or {}).get("id", session) != session):
                        continue
                    url = artifact_url(client, record)
                    if _download(url, path, limit) == expected:
                        break
                else:
                    raise ValueError("Publish the registered reference with matching SHA-256: " + basename)
            with Image.open(path) as image:
                width, height = image.size
                require(300 <= min(width, height) <= max(width, height) <= 6000 and
                        0.4 <= width/height <= 2.5, "Seed3D reference image dimensions are out of range")
                require(image.format in {"JPEG", "PNG", "WEBP", "BMP", "TIFF", "GIF"},
                        "Unsupported reference image format")
                image.verify()
            if sandbox:
                url = client.seed_reference(path)
            result.append((role, url))
    return result


def _file_digest(path):
    with path.open("rb") as handle:
        digest = hashlib.sha256()
        for block in iter(lambda: handle.read(MIB), b""):
            digest.update(block)
        return digest.hexdigest()


def _image_outputs(response, work, output, options):
    from PIL import Image
    items = response.get("data") or []
    require(items, "Seedream returned no image results")
    files, metadata = [], []
    for index, item in enumerate(items):
        entry = {k: item[k] for k in ("size", "z_index", "layer_index", "bounding_box", "text_recognition", "error") if k in item}
        if item.get("error"):
            metadata.append(entry)
            continue
        path = work / (f"image-{index:03}.download")
        available = min(40*MIB, 460*MIB - sum(file.stat().st_size for file in files))
        require(available > 0, "Seedream result exceeds the Studio archive limit")
        if item.get("url"):
            _download(item["url"], path, available)
        else:
            data = base64.b64decode(item["b64_json"], validate=True)
            require(0 < len(data) <= available, "Invalid Seedream image size")
            path.write_bytes(data)
        with Image.open(path) as image:
            ext = {"PNG": ".png", "JPEG": ".jpg"}.get(image.format)
            require(ext, "Unexpected Seedream image format")
            entry.update(width=image.width, height=image.height, alpha="A" in image.getbands())
            image.verify()
        if index == 0:
            expected = ".jpg" if options.get("output_format") == "jpeg" else ".png"
            require(ext == expected, "Seedream primary image did not match output_format")
            if options.get("background") == "transparent":
                require(entry["alpha"], "Seedream did not return an alpha channel")
        name = output if index == 0 else f"layer-{index:03}{ext}"
        if index and name == output:
            name = "split-" + name
        final = path.with_name(name)
        path.replace(final)
        files.append(final)
        metadata.append(dict(entry, basename=name))
    require(files and files[0].name == output, "Seedream did not return the primary image")
    return files, {"images": metadata}


def _verify_mesh(path, format_name):
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        require(sum(item.file_size for item in members) <= 2*1024*MIB, "Seed3D ZIP expands beyond the Studio archive limit")
        for item in members:
            name = PurePosixPath(item.filename)
            require(not name.is_absolute() and not {"..", "."} & set(name.parts)
                    and "\\" not in item.filename and not re.match(r"^[A-Za-z]:", item.filename)
                    and not stat.S_ISLNK(item.external_attr >> 16), "Unsafe Seed3D archive member")
        require(any(PurePosixPath(item.filename).suffix.lower() == "." + format_name and item.file_size
                    for item in members), "Seed3D archive is missing the requested mesh format")
        require(archive.testzip() is None, "Seed3D ZIP has a corrupt member")


def _build_bundle(work, record, response, bundle=None):
    from studio_runtime import save
    output = PurePosixPath(record["output_path"]).name
    kind = record["kind"]
    if kind == "image":
        files, details = _image_outputs(response, work, output, record["options"])
    else:
        content = response["content"]
        path = work / output
        key = "file_url" if kind == "mesh" else "video_url"
        _download(content[key], path, 460*MIB)
        files, details = [path], {}
        if kind == "mesh":
            expected_format = record["options"].get("file_format", "glb")
            expected_density = record["options"].get("subdivision_level", "medium")
            provider_format = response.get("fileformat")
            provider_density = response.get("subdivisionlevel")
            require(provider_format in (None, expected_format) and provider_density in (None, expected_density),
                    "Seed3D 返回的格式或网格密度与请求不一致")
            _verify_mesh(path, expected_format)
            details = {"format": expected_format, "subdivision_level": provider_density,
                       "requested_subdivision_level": expected_density}
        else:
            details = {k: response[k] for k in ("duration", "ratio", "resolution", "seed", "generate_audio") if k in response}
            if content.get("last_frame_url"):
                tail = work / "last-frame.jpg"
                _download(content["last_frame_url"], tail, 30*MIB)
                files.append(tail)
    receipt = {
        "kind": kind, "mode": record["mode"], "configured_model": MODELS[kind],
        "returned_model": response.get("model"), "task_id": record.get("task_id"),
        "request_sha256": record["request_sha256"], "output_path": record["output_path"],
        "draft_task_id": record.get("draft_task_id"),
        "inputs": record["inputs"], "options": record["options"], "usage": response.get("usage"),
        "files": [{"basename": p.name, "sha256": _file_digest(p), "bytes": p.stat().st_size} for p in files],
        **details,
    }
    receipt_path = work / "seed-receipt.json"
    save(receipt_path, receipt)
    if bundle is not None:
        partial = bundle.with_suffix(".part")
        with zipfile.ZipFile(partial, "w") as archive:
            for path in files + [receipt_path]:
                archive.write(path, arcname=path.name)
        require(partial.stat().st_size <= 512*MIB, "Seed asset bundle exceeds the MA upload limit")
        partial.replace(bundle)
    return receipt


def _mounted(client, path, mount_path):
    params = {"limit": 100}
    while True:
        page = client.request("GET", path + "?" + urllib.parse.urlencode(params), timeout=30)
        for item in page.get("data", []):
            if item.get("mount_path") in (mount_path, "/mnt/session/uploads/" + mount_path):
                return True
        if not page.get("has_more"):
            return False
        params["after"] = page["last_id"]


def _publish(client, session, work, record, response):
    from studio_runtime import load, save
    if getattr(type(client), "publish_seed", None):
        receipt = _build_bundle(work, record, response)
        return client.publish_seed(work, record, receipt)
    bundle = work / ("seed-" + work.name[:16] + ".zip")
    receipt = load(work/"seed-receipt.json") if bundle.exists() else _build_bundle(work, record, response, bundle)
    resource = record.get("resource")
    path = f"/sessions/{session}/resources"
    if not resource:
        resource = client.upload_asset(bundle)
        record["resource"] = resource
        save(work/"state.json", record)
    elif _mounted(client, path, resource["mount_path"]):
        return _result(record, receipt, bundle, resource)
    client.request("POST", path, resource, timeout=40)
    return _result(record, receipt, bundle, resource)


def _result(record, receipt, bundle, resource):
    return {"status": "completed", "output_path": record["output_path"], "task_id": record.get("task_id"),
            "bundle_mount_path": "/mnt/session/uploads/" + resource["mount_path"],
            "bundle_sha256": _file_digest(bundle), "files": receipt["files"][:4],
            "file_count": len(receipt["files"]), "provider_issues": [item["error"] for item in
            receipt.get("images", []) if item.get("error")],
            "receipt": "seed-receipt.json"}


def _refresh(client, session, work, record, wait_seconds=0):
    from studio_runtime import load, save
    if record["status"] == "completed" and getattr(type(client), "publish_seed", None):
        return client.publish_seed(work, record, load(work / "seed-receipt.json"))
    if record["status"] in TERMINAL | {"completed"}:
        return record["result"]
    response = load(work/"response.json")
    if record["status"] == "submission_unknown" and response is None:
        return record["result"]
    if response is None:
        deadline = time.monotonic() + wait_seconds
        while True:
            response = client.request("GET", "/contents/generations/tasks/" +
                                      urllib.parse.quote(record["task_id"], safe=""), timeout=30)
            status = response.get("status")
            if status not in ("queued", "running") or time.monotonic() + 3 > deadline:
                break
            time.sleep(3)
        if status in ("queued", "running"):
            return {"status": status, "task_id": record["task_id"], "output_path": record["output_path"]}
        if status in TERMINAL:
            result = {"status": status, "task_id": record["task_id"],
                      "error": json.loads(client.clean(response.get("error") or {}))}
            save(work/"state.json", dict(record, status=status, result=result))
            return result
        require(status == "succeeded", f"Unexpected Seed generation status: {status}")
        save(work/"response.json", response)
    result = _publish(client, session, work, record, response)
    save(work/"state.json", dict(record, status="completed", result=result))
    return result


def _submit(client, session, work, event, plan):
    from studio_runtime import load, save
    from production_gate import action_response
    from session_artifacts import read_json

    data = event["input"]
    require(plan and plan.get("workflow_version", 2) == 2, "Submit a current production plan first")
    require(type(data.get("expected_revision")) is int and data["expected_revision"] == plan["revision"],
            "Seed request must target the current plan revision")
    request = read_json(client, session, data["basename"], data["sha256"])
    require(isinstance(request, dict), "Seed request JSON must be an object")
    require(request.get("kind") == "mesh", "图像请使用 MA 内置 GenImage，视频请使用 GenVideo")
    refs = request.get("references", [])
    require(isinstance(refs, list) and len(refs) == 1, "Seed3D requires one reference image")
    for ref in refs:
        fields(ref, "asset_id role")
        require(isinstance(ref.get("asset_id"), str) and ref.get("role") == "reference_image",
                "Invalid Seed3D reference role or asset ID")
    output = request.get("output_path")
    require(isinstance(output, str), "Use a project-relative ASCII output_path")
    entry = _entry(work, output)
    record = load(entry/"state.json")
    # Validate cheap constraints before downloading input. Existing records can
    # still be reconciled, and their signatures are checked before any refresh.
    endpoint, payload = build_request(
        request, [(ref["role"], "") for ref in refs], existing_task=record is not None)
    kind = request["kind"]
    assets = {asset["id"]: asset for asset in plan["assets"]}
    inputs = [{"asset_id": ref["asset_id"], "role": ref["role"], "sha256": assets[ref["asset_id"]].get("sha256")}
              for ref in refs]
    signature = hashlib.sha256(json.dumps(
        {"request_sha256": data["sha256"], "references": inputs, "model": MODELS[kind]},
        sort_keys=True).encode()).hexdigest()
    require(record is None or signature == record["signature"],
            "This output path already has a different request; use a separate planned candidate path")

    if record is None:
        resolved = _references(client, session, plan, refs)
        endpoint, payload = build_request(request, resolved)
    image_refs = [assets[r["asset_id"]]["path"] for r in refs]
    gate_event = {
        "type": "agent.tool_use", "id": "seed-api:" + signature,
        "name": "Gen3D",
        "input": {"output_path": output,
                  "ref_images": image_refs, "ref_image_paths": image_refs},
    }
    confirmation, _ = action_response(gate_event, plan)
    require(confirmation["result"] == "allow", confirmation.get("deny_message"))
    if record is not None:
        return _refresh(client, session, entry, record)
    entry.mkdir(mode=0o700, exist_ok=True)
    unknown = {"status": "submission_unknown", "output_path": output,
               "message": "生成请求可能已受理。先对账供应商任务记录，再决定是否重新提交。"}
    record = {"status": "submission_unknown", "signature": signature, "result": unknown,
              "kind": kind, "mode": request["mode"], "output_path": output,
              "request_sha256": data["sha256"], "references": refs, "inputs": inputs,
              "options": request.get("options", {})}
    save(entry/"state.json", record)
    if getattr(type(client), "save_plan", None):
        client.save_plan(plan)
    try:
        response = client.request("POST", endpoint, payload, timeout=40)
    except RuntimeError as exc:
        if re.match(r"HTTP 4(?!08)\d{2} ", str(exc)):
            result = {"status": "failed", "output_path": output, "error": client.clean(str(exc))[:1500]}
            save(entry/"state.json", dict(record, status="failed", result=result))
            return result
        raise
    task_id = response.get("id")
    require(isinstance(task_id, str) and task_id, "Provider response has no task ID; reconcile before retry")
    save(entry/"state.json", dict(record, status="submitted", task_id=task_id))
    return {"status": "submitted", "task_id": task_id, "output_path": output}


def run_tool(client, session, event, plan):
    from studio_runtime import PRIVATE, load
    require(client and (session or getattr(type(client), "artifact_path", None)), "Seed media requires an active MA session and controller")
    work = PRIVATE/"seed-media"/(session or "")
    work.mkdir(parents=True, mode=0o700, exist_ok=True)
    with (work/"lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if event["name"] == "submit_seed_media":
            return _submit(client, session, work, event, plan)
        data = event["input"]
        seconds = data.get("wait_seconds", 0)
        require(integer(seconds, 0, 25), "wait_seconds must be an integer from 0 to 25")
        entry = _entry(work, data["output_path"])
        record = load(entry/"state.json")
        require(record is not None, "Unknown Seed media output_path in this session")
        return _refresh(client, session, entry, record, seconds)
