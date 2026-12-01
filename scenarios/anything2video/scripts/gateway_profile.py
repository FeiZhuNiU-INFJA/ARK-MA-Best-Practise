"""Managed Agents integration for Anything2Video's shared Feishu gateway."""
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("A2V_PRIVATE_DIR", str(ROOT / ".gateway/ma"))
import ma
from common.a2v_gateway.document_reader import gateway_agent

LATEST_AGENT = True
SHOW_TOOL_ARGUMENTS = True


def create_session(client, title, resources):
    deployed = ma.state()
    payload = ma.session_payload(deployed, title, resources, latest_agent=LATEST_AGENT)
    payload["agent"] = gateway_agent(client, deployed["agent_id"])
    return ma.create_session(client, payload)


def confirm_action(event, plan, client, session):
    return ma.action_response(event, plan)


def vault_bound(deployed):
    return bool(ma.session_payload(deployed, "check", [], latest_agent=LATEST_AGENT).get("vault_ids"))
