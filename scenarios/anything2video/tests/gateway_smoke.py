#!/usr/bin/env python3
"""Explicit live MA smoke test; creates one session, never sends Feishu messages."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import feishu_gateway as g


def main():
    g.RUNTIME.mkdir(parents=True, exist_ok=True)
    store = g.Store(g.RUNTIME / "smoke.sqlite3")
    deployed = g.ma.legacy_state()
    client = g.ma.Client(model_config=deployed["model"])
    session = client.request("POST", "/sessions", {
        "agent": {"type": "agent", "id": deployed["agent_id"],
                  "version": deployed["agent_version"]},
        "environment_id": deployed["environment_id"], "title": "Feishu gateway MA smoke"})
    prompt = ("这是网关工具事件测试，不是视频创作任务。请调用 Bash 执行 "
              "`printf A2V_GATEWAY_OK`，然后用中文回复测试成功。"
              "不要生成图片、视频、音频，不要提交生产计划，不要创建交付文件。")
    jid = "smoke-" + session["id"]
    store.claim({"id": jid, "chat": "offline", "root": jid, "session": session["id"],
                 "phase": "ready", "prompt": prompt, "seen": []})
    progress, events, preview_texts = g.Progress(prompt), [], []

    def emit(event):
        progress.apply(event)
        events.append(event)
        if event.get("type") == "event_delta" and progress.text:
            preview_texts.append(progress.text)
        if event.get("type") in ("event_start", "event_delta") and \
                not any(e.get("type") == event["type"] for e in events[:-1]):
            print("preview sample:", g.clean(event), flush=True)
        elif event.get("type") in ("agent.tool_use", "agent.tool_result", "session.status_idle"):
            print(g.clean({k: event[k] for k in ("type", "name", "is_error", "stop_reason")
                           if k in event}), flush=True)

    result = g.Runner(store, timeout=180).run(jid, emit)
    uses = [e for e in events if e.get("type") == "agent.tool_use"]
    results = [e for e in events if e.get("type") == "agent.tool_result"]
    bash_ids = {e["id"] for e in uses if e.get("name", "").lower() == "bash"}
    marker = any(e.get("tool_use_id") in bash_ids and "A2V_GATEWAY_OK" in g.text_of(e)
                 for e in results)
    report = {"session_id": session["id"], "end_turn": result["end_turn"],
              "bash_tool_seen": bool(bash_ids), "bash_marker_seen": marker,
              "model_errors": [g.clean(e.get("error", {})) for e in events
                               if e.get("type") == "session.error"],
              "preview_types": sorted({e["type"] for e in events
                                       if e.get("type") in ("event_start", "event_delta")}),
              "preview_text_rendered": bool(preview_texts),
              "card_tools": progress.tools, "feishu_test": "not tested by this MA-only smoke"}
    g.ma.save(g.ROOT / "config/gateway-verification.json", report)
    print(json.dumps(report, ensure_ascii=False), flush=True)
    if not result["end_turn"] or not bash_ids or not marker or not preview_texts:
        raise SystemExit("MA gateway smoke did not pass")


if __name__ == "__main__":
    main()
