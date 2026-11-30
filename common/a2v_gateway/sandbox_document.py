"""Runs inside an isolated MA reader sandbox, using a host-bound Vault placeholder."""
import json
import os
from pathlib import Path
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def read_document(url):
    parsed = urllib.parse.urlsplit(url)
    match = re.fullmatch(r"/(wiki|docx)/([a-zA-Z0-9_-]+)", parsed.path)
    if (parsed.scheme != "https" or not match or not re.fullmatch(
            r"(?:[a-z0-9-]+\.)*(?:feishu\.cn|larkoffice\.com|larksuite\.com|doubao\.com)", parsed.netloc)):
        raise ValueError("invalid_link")
    kind, doc_id = match.groups()
    token = os.environ.get("FEISHU_READER_TOKEN")
    if not token:
        raise ValueError("credential_unavailable")
    opener = urllib.request.build_opener(NoRedirect)

    def get(path):
        req = urllib.request.Request("https://open.feishu.cn/open-apis" + path,
                                     headers={"Authorization": "Bearer " + token})
        for attempt in range(3):
            try:
                with opener.open(req, timeout=25) as response:
                    result = json.load(response)
                break
            except urllib.error.HTTPError as exc:
                if exc.code not in (429, 500, 502, 503, 504) or attempt == 2:
                    raise
            except (urllib.error.URLError, TimeoutError):
                if attempt == 2:
                    raise
            time.sleep(2 ** attempt)
        if result.get("code") != 0:
            code = result.get("code")
            raise ValueError("feishu_" + (str(code) if type(code) is int else "error"))
        return result["data"]

    if kind == "wiki":
        node = get("/wiki/v2/spaces/get_node?token=" + doc_id)["node"]
        if node["obj_type"] != "docx" or not re.fullmatch("[a-zA-Z0-9_-]+", node["obj_token"]):
            raise ValueError("unsupported_wiki_node")
        doc_id = node["obj_token"]
    content = get("/docx/v1/documents/" + doc_id + "/raw_content")["content"]
    if not content.strip():
        raise ValueError("empty_document")
    return content


def main(url):
    storage = Path("/mnt/session/storage")
    try:
        (storage / "document.txt").write_text(read_document(url), encoding="utf-8")
        status = "ok"
    except urllib.error.HTTPError as exc:
        status = "http_" + str(exc.code)
    except (urllib.error.URLError, TimeoutError):
        status = "network_error"
    except ValueError as exc:
        status = str(exc) if re.fullmatch(r"feishu_\d+|unsupported_wiki_node|empty_document|credential_unavailable", str(exc)) else "read_error"
    except Exception:
        status = "read_error"
    (storage / "status").write_text(status, encoding="ascii")


if __name__ == "__main__":
    main(sys.argv[1])
