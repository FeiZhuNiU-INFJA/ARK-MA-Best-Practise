"""Upload an original file to Feishu Drive in blocks."""

import json
import re
import urllib.error
import urllib.parse
import urllib.request
import uuid


BASE = "https://open.feishu.cn/open-apis"


def folder_location(url):
    parsed = urllib.parse.urlsplit(url)
    match = re.fullmatch(r"/drive/folder/([A-Za-z0-9_-]+)/?", parsed.path)
    if (parsed.scheme != "https" or not match or not re.fullmatch(
            r"[A-Za-z0-9-]+\.(?:feishu\.cn|larksuite\.com|larkoffice\.com)", parsed.netloc)):
        raise ValueError("A2V_FEISHU_DRIVE_FOLDER_URL 必须是飞书云盘文件夹链接")
    return parsed.netloc, match[1]


def post(path, payload, token=None, content_type="application/json"):
    headers = {"Content-Type": content_type}
    if token:
        headers["Authorization"] = "Bearer " + token
    data = json.dumps(payload).encode() if isinstance(payload, dict) else payload
    request = urllib.request.Request(BASE + path, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            result = json.load(response)
    except urllib.error.HTTPError as error:
        with error:
            result = json.load(error)
    if result.get("code") != 0:
        raise RuntimeError(f"飞书云盘 {path.rsplit('/', 1)[-1]} 失败：{result.get('code')}")
    return result


def upload_original(path, name, location, app_id, app_secret):
    _, folder = location
    auth = post("/auth/v3/tenant_access_token/internal", {"app_id": app_id, "app_secret": app_secret})
    token = auth["tenant_access_token"]
    size = path.stat().st_size
    prefix = "/drive/v1/files/"
    upload = post(prefix + "upload_prepare", {
        "file_name": name, "parent_type": "explorer", "parent_node": folder, "size": size,
    }, token)["data"]
    upload_id, block_size, count = upload["upload_id"], upload["block_size"], upload["block_num"]
    if not upload_id or block_size <= 0 or count != (size + block_size - 1) // block_size:
        raise RuntimeError("飞书云盘返回了无效的分片参数")
    with path.open("rb") as stream:
        for seq in range(count):
            expected = min(block_size, size - seq * block_size)
            block = stream.read(expected)
            if len(block) != expected:
                raise RuntimeError("成片在上传过程中变更")
            boundary = uuid.uuid4().hex
            fields = {"upload_id": upload_id, "seq": seq, "size": expected}
            form = "".join(f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'
                           for key, value in fields.items())
            form += (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="part"\r\n'
                     "Content-Type: application/octet-stream\r\n\r\n")
            post(prefix + "upload_part", form.encode() + block + f"\r\n--{boundary}--\r\n".encode(),
                 token, f"multipart/form-data; boundary={boundary}")
        if stream.read(1):
            raise RuntimeError("成片在上传过程中变更")
    result = post(prefix + "upload_finish", {"upload_id": upload_id, "block_num": count}, token)
    file_token = result["data"]["file_token"]
    if not re.fullmatch(r"[A-Za-z0-9_-]+", file_token):
        raise RuntimeError("飞书云盘返回了无效的文件 token")
    metadata = post("/drive/v1/metas/batch_query", {
        "request_docs": [{"doc_type": "file", "doc_token": file_token}], "with_url": True,
    }, token)["data"]
    for meta in metadata.get("metas", []):
        if meta.get("doc_token") == file_token and meta.get("url"):
            return meta["url"]
    raise RuntimeError("飞书已接收原片，但未返回文件访问链接")
