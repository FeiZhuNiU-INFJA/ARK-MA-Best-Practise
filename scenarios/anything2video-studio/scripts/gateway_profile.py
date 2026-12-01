"""Managed Agents integration for Studio's shared Feishu gateway."""

import _bootstrap
import ma
from common.a2v_gateway.document_reader import gateway_agent

ROOT = ma.ROOT
LATEST_AGENT = True
SHOW_TOOL_ARGUMENTS = True


def create_session(client, title, resources):
    return ma.create_session(client, title, resources, record_latest=False, latest_agent=LATEST_AGENT,
                             agent_override=gateway_agent(client, ma.state()["agent_id"]))


def confirm_action(event, plan, client, session):
    return ma.action_response(event, plan, client, session)


def vault_bound(deployed):
    return bool(ma.seed_audio_vault_id() and
                (not deployed.get("sandbox_production") or ma.sandbox_ark_vault_id()))
