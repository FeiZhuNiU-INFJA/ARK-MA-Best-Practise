#!/usr/bin/env python3
"""Create and submit one MA task; continue with ma_watch.py for tool confirmations."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from ma import Client, ROOT, create_session, load, system_prompt
p = argparse.ArgumentParser()
p.add_argument("--brief", required=True)
p.add_argument("--agent-id", required=True)
p.add_argument("--agent-version", type=int, required=True)
p.add_argument("--environment-id", required=True)
a = p.parse_args()
model = load(ROOT / "config/model-tokenlinks-sol.json")
c = Client(model)
r = create_session(c, {
    "agent": {"type": "agent_with_overrides", "id": a.agent_id,
              "version": a.agent_version, "model": model},
    "environment_id": a.environment_id, "title": "API invocation example", "resources": []})
sid = r["id"]
snapshot = c.request("GET", "/sessions/" + sid)
c.request("POST", f"/sessions/{sid}/events", {"events": [
    {"type": "user.message", "content": [{"type": "text", "text": a.brief}]},
    {"type": "system.message", "content": [{"type": "text",
        "text": snapshot.get("agent", {}).get("system") or system_prompt()}]}]})
print(sid)
