#!/usr/bin/env python3
"""Resume an existing production through durable events when SSE disconnects."""
import argparse
import json
import os
import time
import traceback

from ma import Client, PRIVATE, action_response, download, find_session_event, load, save
from common.a2v_gateway.ma_events import read_events, send_replies


def watch(session, timeout=2400, interval=4):
    client = Client()
    log_dir = PRIVATE / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"{session}.jsonl"
    plan_path = log_dir / f"{session}.plan.json"
    accepted_plan = load(plan_path)
    seen, handled, pending = set(), set(), {}
    deadline = time.monotonic() + timeout
    with log_path.open("a") as log:
        os.chmod(log_path, 0o600)
        while time.monotonic() < deadline:
            page = read_events(client, session)
            events = page.get("data", [])
            for event in reversed(events):
                eid = event.get("id")
                if not eid or eid in seen:
                    continue
                seen.add(eid)
                log.write(client.clean(event) + "\n")
                log.flush()
                kind = event.get("type")
                if kind in ("agent.tool_use", "agent.custom_tool_use"):
                    pending[eid] = event
                    print(time.strftime("%H:%M:%S"), kind, event.get("name"), flush=True)
                elif kind == "agent.message":
                    text = "\n".join(x.get("text", "") for x in event.get("content", [])
                                     if x.get("type") == "text")
                    print(client.clean(text)[:1400], flush=True)
                elif kind == "session.error":
                    print(client.clean(event), flush=True)
            status = next((e for e in events if e.get("type") in
                           ("session.status_idle", "session.status_running",
                            "session.status_terminated", "user.interrupt")), None)
            if status and status["id"] not in handled:
                kind = status["type"]
                if kind in ("user.interrupt", "session.status_terminated"):
                    print("Stopped:", kind, flush=True)
                    return False
                if kind == "session.status_idle":
                    reason = status.get("stop_reason") or {}
                    if reason.get("type") == "end_turn":
                        print("Production stage ended normally", session, flush=True)
                        return True
                    if reason.get("type") == "requires_action":
                        replies = []
                        for event_id in reason.get("event_ids", []):
                            use = pending.get(event_id) or find_session_event(client, session, event_id)
                            if not use:
                                raise RuntimeError("Cannot locate pending tool " + event_id)
                            reply, accepted_plan = action_response(use, accepted_plan, client, session)
                            if not reply:
                                raise RuntimeError("Unsupported pending action " + event_id)
                            replies.append(reply)
                        # Persist before the network write so reconnects retain the valid plan.
                        save(plan_path, accepted_plan)
                        send_replies(client, session, replies)
                        handled.add(status["id"])
                        print("Automatic production responses", session,
                              client.clean([{"type": r["type"], "is_error": r.get("is_error")}
                                            for r in replies]), flush=True)
                    elif reason:
                        raise RuntimeError("Production stopped: " + client.clean(reason))
            # This is an asynchronous remote process; poll only while it runs.
            time.sleep(min(interval, max(0, deadline-time.monotonic())))
    raise TimeoutError("Observer budget reached; remote session retained: " + session)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--session", required=True)
    p.add_argument("--timeout", type=int, default=2400)
    p.add_argument("--interval", type=float, default=4)
    p.add_argument("--output", help="Download completed source-stage artifacts after end_turn.")
    args = p.parse_args()
    try:
        ok = watch(args.session, args.timeout, args.interval)
        if ok and args.output:
            download(Client(), args.session, args.output, include_auxiliary=True)
    except Exception as exc:
        print("ERROR:", type(exc).__name__, Client().clean(traceback.format_exc()), flush=True)
        raise SystemExit(1)
    raise SystemExit(0 if ok else 1)
