#!/usr/bin/env python3
"""Bind an existing MA deployment after verifying current account access."""
from ma import Client, LEGACY_STATE_PATH, load, save
c = Client()
existing = load(LEGACY_STATE_PATH, {})
if existing.get("agent_id") or existing.get("environment_id"):
    raise SystemExit("Deployment already exists; use a fresh bundle to bind another deployment.")
agent = c.request("GET", "/agents/agent-20261118033809-mkssun2gad")
env = c.request("GET", "/environments/env-20261118033739-gwwi318rrv")
save(LEGACY_STATE_PATH, {"agent_id": agent["id"], "agent_version": agent["version"],
     "environment_id": env["id"], "skills": {}, "sessions": [],
     "model": agent["model"], "existing_deployment": True})
print("Bound", agent["id"], "version", agent["version"], env["id"])
