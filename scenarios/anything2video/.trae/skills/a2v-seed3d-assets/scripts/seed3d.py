"""MA Seed3D图生3D：独立提交、已受理查询、原包下载和GLB清点。"""
import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import struct
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile

MODEL = "doubao-seed3d-2-0-260328"
API = "https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks"


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def save(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    return str(path)


def read(path):
    return json.loads(Path(path).read_text())


def now():
    return datetime.now(timezone.utc).isoformat()


def api(method, url, payload, error_path):
    key = os.environ.get("A2V_SEED3D_API_KEY")
    if not key:
        raise ValueError("MA Vault未注入A2V_SEED3D_API_KEY")
    body = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(url, data=body, method=method, headers={
        "Authorization": "Bearer " + key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        raw = error.read().decode(errors="replace").replace(key, "[REDACTED]")
        save(error_path, {"http_status": error.code, "body": raw, "method": method,
                          "url": url, "queried_at": now()})
        raise RuntimeError(f"Seed3D HTTP {error.code}; complete_error={error_path}") from None


def prepare(a):
    from PIL import Image
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", a.asset_id) or not re.fullmatch(r"v[0-9]{3,}", a.version):
        raise ValueError("asset-id需安全名称，version需vNNN")
    image = Path(a.image).resolve(strict=True)
    with Image.open(image) as im:
        width, height, fmt = im.width, im.height, im.format.lower()
        im.verify()
    if fmt not in {"jpeg", "png", "webp", "bmp"} or image.stat().st_size > 10 * 1024**2:
        raise ValueError("官方输入需jpg/png/webp/bmp且不超过10MB")
    if width * height >= 4096**2 or not 0.4 < width / height < 2.5:
        raise ValueError("图像像素或宽高比超出官方输入合同")
    out = Path(a.output_dir).resolve()
    stem = a.asset_id + "." + a.version
    request_path = out / f"source/requests/{stem}.request.json"
    if request_path.exists():
        raise ValueError("当前请求版本已存在，复用或订正新版本")
    copy = out / "source/references" / (stem + "." + fmt)
    copy.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(image, copy)
    if digest(copy) != digest(image):
        raise ValueError("参考图归档字节不同")
    payload = {"model": MODEL, "content": [
        {"type": "image_url", "image_url": {"url": "data:image/" + fmt + ";base64," +
                                           base64.b64encode(image.read_bytes()).decode()}},
        {"type": "text", "text": f"--subdivisionlevel {a.subdivision_level} --fileformat glb"}]}
    metadata = {"contract_version": "a2v.mesh-request/1", "asset_id": a.asset_id,
                "version": a.version, "purpose": a.purpose,
                "reference": {"path": str(copy), "source_path": str(image),
                              "sha256": digest(copy), "width": width, "height": height},
                "specification": {"subdivision_level": a.subdivision_level, "format": "glb",
                                  "requested_faces": {"low": 100000, "medium": 500000,
                                                      "high": 1000000}[a.subdivision_level]},
                "api": API, "payload": payload}
    save(request_path, metadata)
    return {"status": "prepared", "request": str(request_path), "reference_sha256": digest(copy)}


def submit(a):
    path = Path(a.request).resolve(strict=True)
    spec = read(path)
    if spec.get("contract_version") != "a2v.mesh-request/1" or spec["payload"]["model"] != MODEL:
        raise ValueError("需当前独立mesh请求且精确模型匹配")
    if digest(spec["reference"]["path"]) != spec["reference"]["sha256"]:
        raise ValueError("参考图已变")
    out = Path(a.output_dir).resolve()
    receipt = out / f"source/requests/{spec['asset_id']}.{spec['version']}.receipt.json"
    if receipt.exists():
        raise ValueError("已有受理回执，禁止再次提交")
    # 存在attempt但无回执时先核真实状态，不能自动重复不确定的付费提交。
    attempt = receipt.with_suffix(".attempt.json")
    if attempt.exists():
        raise ValueError("已有提交attempt且无receipt，先核服务端，不能重复提交")
    save(attempt, {"request": str(path), "sha256": digest(path), "submitted_at": now()})
    response = api("POST", API, spec["payload"], receipt.with_suffix(".error.json"))
    record = {"contract_version": "a2v.mesh-task/1", "request": str(path),
              "request_sha256": digest(path), "task_id": response.get("id"),
              "response": response, "accepted_at": now()}
    save(receipt, record)
    if not isinstance(record["task_id"], str) or not re.fullmatch(r"[A-Za-z0-9_-]+", record["task_id"]):
        raise ValueError("创建响应缺真实task_id；回执已保留")
    return {"status": "accepted", "task_id": record["task_id"], "receipt": str(receipt)}


def status(a):
    receipt = read(a.receipt)
    if receipt.get("contract_version") != "a2v.mesh-task/1":
        raise ValueError("需mesh受理回执")
    task_id = receipt["task_id"]
    if not isinstance(task_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", task_id):
        raise ValueError("非法task_id")
    out = Path(a.output_dir).resolve()
    query_path = out / f"source/tasks/{task_id}/{time.time_ns()}.status.json"
    response = api("GET", API + "/" + task_id, None, query_path.with_suffix(".error.json"))
    save(query_path, {"contract_version": "a2v.mesh-status/1", "receipt": str(Path(a.receipt).resolve()),
                     "receipt_sha256": digest(a.receipt), "queried_at": now(), "response": response})
    return {"status": response.get("status"), "task_id": task_id, "status_path": str(query_path)}


def glb_inventory(path):
    data = Path(path).read_bytes()
    magic, version, length = struct.unpack_from("<4sII", data)
    if magic != b"glTF" or version != 2 or length != len(data):
        raise ValueError("GLB header/size非法")
    offset, doc = 12, None
    while offset < length:
        size, kind = struct.unpack_from("<II", data, offset)
        offset += 8
        if offset + size > length:
            raise ValueError("GLB chunk越界")
        if kind == 0x4E4F534A:
            doc = json.loads(data[offset:offset+size].decode().rstrip(" \0"))
        offset += size
    if doc is None or not doc.get("meshes"):
        raise ValueError("GLB缺实际mesh")
    accessors = doc.get("accessors", [])
    meshes = []
    total_vertices, total_triangles = 0, 0
    for index, mesh in enumerate(doc["meshes"]):
        primitives = []
        for primitive in mesh.get("primitives", []):
            position = primitive.get("attributes", {}).get("POSITION")
            if position is None:
                raise ValueError("mesh primitive缺POSITION")
            acc = accessors[position]
            vertices = acc["count"]
            mode = primitive.get("mode", 4)
            indices = accessors[primitive["indices"]]["count"] if "indices" in primitive else vertices
            tris = indices // 3 if mode == 4 else max(0, indices - 2) if mode in (5, 6) else 0
            total_vertices += vertices
            total_triangles += tris
            primitives.append({"vertices": vertices, "triangles": tris, "mode": mode,
                               "material": primitive.get("material"), "attributes": primitive["attributes"],
                               "min": acc.get("min"), "max": acc.get("max")})
        meshes.append({"index": index, "name": mesh.get("name"), "primitives": primitives})
    return {"path": str(path), "sha256": digest(path), "bytes": len(data),
            "vertices": total_vertices, "triangles": total_triangles, "meshes": meshes,
            "nodes": doc.get("nodes", []), "scenes": doc.get("scenes", []),
            "materials": doc.get("materials", []), "textures": doc.get("textures", []),
            "images": doc.get("images", []), "extensions_used": doc.get("extensionsUsed", []),
            "semantic_parts_verified": False}


def collect(a):
    state = read(a.status)
    if state.get("contract_version") != "a2v.mesh-status/1":
        raise ValueError("需当前查询结果")
    response = state["response"]
    if response.get("status") != "succeeded" or response.get("model") != MODEL:
        raise ValueError("真实task未成功或精确模型不匹配")
    receipt = read(state["receipt"])
    if digest(state["receipt"]) != state["receipt_sha256"] or response.get("id") != receipt["task_id"]:
        raise ValueError("状态/回执task链不同")
    spec = read(receipt["request"])
    if digest(receipt["request"]) != receipt["request_sha256"]:
        raise ValueError("当前请求hash不符")
    url = response.get("content", {}).get("file_url")
    if not isinstance(url, str) or urllib.parse.urlparse(url).scheme != "https":
        raise ValueError("成功响应缺真实HTTPS file_url")
    out = Path(a.output_dir).resolve()
    stem = spec["asset_id"] + "." + spec["version"]
    asset_root = out / "source/models" / stem
    result_path = out / "source/results" / (stem + ".mesh.json")
    if result_path.exists():
        if read(result_path)["task_id"] != receipt["task_id"]:
            raise ValueError("已存在其他task产物")
        return {"status": "complete", "result": str(result_path), "reused": True}
    asset_root.mkdir(parents=True, exist_ok=True)
    archive = asset_root / "original.zip"
    if not archive.exists():
        with urllib.request.urlopen(url, timeout=240) as remote, archive.with_suffix(".part").open("wb") as local:
            shutil.copyfileobj(remote, local)
        archive.with_suffix(".part").replace(archive)
    expanded = asset_root / "expanded"
    expanded.mkdir(exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        if sum(i.file_size for i in z.infolist()) > 4 * 1024**3:
            raise ValueError("ZIP展开规模超过4GiB")
        for info in z.infolist():
            name = PurePosixPath(info.filename)
            if name.is_absolute() or ".." in name.parts or "\\" in info.filename:
                raise ValueError("ZIP路径越界")
            if stat.S_ISLNK(info.external_attr >> 16):
                raise ValueError("ZIP含符号链接")
            target = expanded.joinpath(*name.parts)
            if not target.resolve().is_relative_to(expanded.resolve()):
                raise ValueError("ZIP目标越界")
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with z.open(info) as source, target.open("wb") as dest:
                    shutil.copyfileobj(source, dest)
    glbs = [glb_inventory(p) for p in sorted(expanded.rglob("*.glb"))]
    if not glbs or not all(g["triangles"] > 0 for g in glbs):
        raise ValueError("原包缺有效GLB")
    files = [{"path": str(p), "bytes": p.stat().st_size, "sha256": digest(p)}
             for p in sorted(expanded.rglob("*")) if p.is_file()]
    result = {"contract_version": "a2v.mesh-asset/1", "asset_id": spec["asset_id"],
              "version": spec["version"], "purpose": spec["purpose"], "model_id": MODEL,
              "task_id": receipt["task_id"], "reference": spec["reference"],
              "specification": spec["specification"], "request": receipt["request"],
              "request_sha256": receipt["request_sha256"], "receipt": state["receipt"],
              "receipt_sha256": state["receipt_sha256"], "status_path": str(Path(a.status).resolve()),
              "status_sha256": digest(a.status), "archive": {"path": str(archive), "sha256": digest(archive)},
              "files": files, "glbs": glbs, "completed_at": now(),
              "checks": {"actual_model": True, "archive_retained": True, "glb_parsed": True,
                         "renderer_import": "pending", "geometry_qa": "pending",
                         "visual_review": "pending", "semantic_parts": "pending"}}
    save(result_path, result)
    return {"status": "complete", "task_id": receipt["task_id"], "result": str(result_path),
            "glbs": [{k: g[k] for k in ("path", "sha256", "vertices", "triangles")} for g in glbs]}


def wait(a):
    deadline = time.monotonic() + a.timeout_seconds
    while True:
        result = status(a)
        print(json.dumps(result, ensure_ascii=False), flush=True)
        if result["status"] == "succeeded":
            a.status = result["status_path"]
            return collect(a)
        if result["status"] in {"failed", "cancelled", "expired"}:
            raise RuntimeError(f"真实task结束为{result['status']}; full_status={result['status_path']}")
        if result["status"] not in {"queued", "running"}:
            raise ValueError("未知服务端状态，完整结果已保")
        if time.monotonic() >= deadline:
            return dict(result, observation="timeout_task_kept")
        time.sleep(min(20, max(0, deadline - time.monotonic())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--image", required=True)
    p.add_argument("--asset-id", required=True)
    p.add_argument("--purpose", required=True)
    p.add_argument("--version", required=True)
    p.add_argument("--subdivision-level", choices=["medium", "high", "low"], default="medium")
    for name, flag in (("submit", "request"), ("status", "receipt"),
                       ("collect", "status"), ("wait", "receipt")):
        q = sub.add_parser(name)
        q.add_argument("--" + flag, required=True)
        q.add_argument("--output-dir", required=True)
        if name == "wait":
            q.add_argument("--timeout-seconds", type=int, default=2400)
    p.add_argument("--output-dir", required=True)
    args = parser.parse_args()
    print(json.dumps(globals()[args.command](args), ensure_ascii=False), flush=True)
