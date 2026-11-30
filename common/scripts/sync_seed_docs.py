#!/usr/bin/env python3
"""按 common/docs/sources.json 同步 Seed 系列与豆包语音官方 Markdown。

仅依赖 Python 3.9+ 标准库；原文只补来源信息、修正网页相对链接。
先抓取全部所选页面，验证通过后再写文件；内容未变时不重写。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path
from urllib.parse import urljoin

DOCS_ROOT = Path(__file__).resolve().parents[1] / "docs"
MANIFEST = DOCS_ROOT / "sources.json"
ARK_DOCS = "https://ark.volcengine.com/region:cn-beijing/docs/"


def fetch_markdown(source: dict[str, str]) -> str:
    request = urllib.request.Request(
        source["markdown_url"],
        headers={"User-Agent": "Mozilla/5.0 (seed-docs-sync/1.0)"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        content_type = response.headers.get("Content-Type", "")
        body = response.read().decode("utf-8-sig").strip()
    if "text/markdown" not in content_type or len(body) < 200:
        raise RuntimeError(
            f"{source['markdown_url']} 未返回有效 Markdown（{content_type}）"
        )
    return body


def normalize_links(body: str, source: dict[str, str]) -> str:
    """仅修正文中的 /docs/ 相对链接，保留代码示例。"""
    in_fence = False
    lines = []

    def replace(match: re.Match[str]) -> str:
        prefix, target = match.group(1), match.group(2)
        if "/ark/region:" in source["url"]:
            url = ARK_DOCS + target.removeprefix("/docs/")
        else:
            url = urljoin(source["url"], target)
        return prefix + url

    for line in body.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
        if not in_fence:
            line = re.sub(
                r"""(\]\(|\b(?:href|src)=["'])(/docs/[^)\s"']+)""",
                replace,
                line,
            )
        lines.append(line)
    return "\n".join(lines)


def render(source: dict[str, str], body: str) -> str:
    body = normalize_links(body, source)
    first, separator, rest = body.partition("\n")
    if first.startswith("# "):
        title = first
        body = rest.lstrip() if separator else ""
    else:
        title = "# " + source["title"]
    metadata = "\n".join(
        [
            f"> 来源：[{source['url']}]({source['url']})",
            f"> 原文：[{source['markdown_url']}]({source['markdown_url']})",
            "> 本地快照由 `common/scripts/sync_seed_docs.py` 生成；正文保留官方原文，仅修正网页相对链接。",
        ]
    )
    return f"{title}\n\n{metadata}\n\n{body}\n"


def main() -> int:
    sources = json.loads(MANIFEST.read_text(encoding="utf-8"))
    categories = sorted({Path(source["path"]).parts[0] for source in sources})
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--category", choices=categories,
        help=f"只同步一个分类；默认同步全部 {len(sources)} 页",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="抓取并检查，不写文件"
    )
    args = parser.parse_args()
    if args.category:
        sources = [
            source for source in sources
            if Path(source["path"]).parts[0] == args.category
        ]
    pending = []
    try:
        for source in sources:
            target = (DOCS_ROOT / source["path"]).resolve()
            if not target.is_relative_to(DOCS_ROOT.resolve()):
                raise ValueError(f"输出路径超出 docs 目录：{source['path']}")
            body = fetch_markdown(source)
            pending.append((target, render(source, body)))
            print(f"已抓取 {source['path']}（{len(body)} 字符）", flush=True)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"同步失败，未写入文档：{exc}", file=sys.stderr)
        return 1
    if args.dry_run:
        print(f"检查通过：{len(pending)} 页，未写文件。")
        return 0
    for target, text in pending:
        if target.exists() and target.read_text(encoding="utf-8") == text:
            print(f"无变化 {target.relative_to(DOCS_ROOT)}")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        print(f"已更新 {target.relative_to(DOCS_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
