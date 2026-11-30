"""Resolve user-supplied document links and authorize the Feishu sender."""

import asyncio
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://open.feishu.cn/open-apis"
DEVICE = "https://accounts.feishu.cn/oauth/v1/device_authorization"
LINK = re.compile(
    r"https://(?:[a-z0-9-]+\.)*(?:feishu\.cn|larkoffice\.com|larksuite\.com|doubao\.com)"
    r"/(docx|wiki)/([A-Za-z0-9_-]+)", re.IGNORECASE | re.ASCII)


def requested_document(text, url):
    # Discard tracking query/fragment; the requested tenant, kind and document ID
    # must be present together in the original sender's message.
    if not isinstance(url, str):
        raise ValueError("只可读取本轮发送者提供的飞书文档链接")
    parsed = urllib.parse.urlsplit(url)
    canonical = urllib.parse.urlunsplit((parsed.scheme, parsed.netloc.lower(), parsed.path, "", ""))
    match = LINK.fullmatch(canonical)
    if not match or canonical not in {m.group(0) for m in LINK.finditer(text)}:
        raise ValueError("只可读取本轮发送者提供的飞书文档链接")
    return canonical, match.group(1).lower() == "wiki"


def request(url, form=None, token=None):
    headers = {"Authorization": "Bearer " + token} if token else {}
    body = urllib.parse.urlencode(form).encode() if form else None
    req = urllib.request.Request(url, data=body, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        with error:
            try:
                return json.load(error)
            except ValueError:
                raise RuntimeError(f"飞书接口暂时不可用（HTTP {error.code}）") from None


def user_data(path, token):
    result = request(BASE + path, token=token)
    if result.get("code") != 0:
        raise RuntimeError(f"无法以发送者身份读取飞书资料，请检查文档访问权限和应用的用户权限"
                           f"（飞书错误码 {result.get('code', 'unknown')}）")
    return result["data"]


class SenderAuthorization:
    def __init__(self):
        self.tokens = {}
        self.locks = {}

    async def token(self, owner, wiki, notify, stopped):
        if not owner or not owner.startswith("ou_"):
            raise RuntimeError("无法确认消息发送者的飞书身份。")
        key = (owner, wiki)
        async with self.locks.setdefault(key, asyncio.Lock()):
            cached, expiry = self.tokens.get(key, (None, 0))
            if stopped():
                raise RuntimeError("任务已停止")
            if time.monotonic() < expiry:
                return cached
            credentials = {"client_id": os.environ["FEISHU_APP_ID"],
                           "client_secret": os.environ["FEISHU_APP_SECRET"]}
            scope = "docx:document:readonly" + (" wiki:node:read" if wiki else "")
            flow = await asyncio.to_thread(request, DEVICE, dict(credentials, scope=scope))
            if not flow.get("verification_uri_complete") or not flow.get("device_code"):
                raise RuntimeError("未能发起飞书授权，请检查应用的文档用户权限。")
            await notify(flow["verification_uri_complete"])
            deadline = time.monotonic() + int(flow["expires_in"])
            interval = max(1, int(flow.get("interval", 5)))
            form = dict(credentials, grant_type="urn:ietf:params:oauth:grant-type:device_code",
                        device_code=flow["device_code"])
            while time.monotonic() < deadline:
                await asyncio.sleep(interval)
                if stopped():
                    raise RuntimeError("任务已停止")
                result = await asyncio.to_thread(request, BASE + "/authen/v2/oauth/token", form)
                if result.get("error") == "slow_down":
                    interval += 5
                    continue
                if result.get("error") == "authorization_pending":
                    continue
                token = result.get("access_token")
                if not token:
                    raise RuntimeError("飞书用户授权未完成，请重新发送需求。")
                info = await asyncio.to_thread(user_data, "/authen/v1/user_info", token)
                if info.get("open_id") != owner:
                    raise RuntimeError("授权账号与这条消息的发送者不一致。")
                self.tokens[key] = (token, time.monotonic() + max(0, int(result["expires_in"]) - 60))
                return token
            raise RuntimeError("飞书用户授权已过期，请重新发送需求。")
