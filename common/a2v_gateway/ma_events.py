"""Read and acknowledge durable MA events across gateway profiles."""
import http.client
import urllib.error


def read_events(client, session, limit=40):
    for attempt in range(4):
        try:
            return client.request(
                "GET", f"/sessions/{session}/events?limit={limit}&order=desc", timeout=25)
        except (TimeoutError, urllib.error.URLError, ConnectionError,
                http.client.IncompleteRead) as error:
            print("Read-only event query", type(error).__name__,
                  "attempt", attempt + 1, flush=True)
            if attempt == 3:
                raise


def send_replies(client, session, replies):
    """Reconcile an ambiguous write against durable events before any resend."""
    for attempt in range(3):
        try:
            client.request("POST", f"/sessions/{session}/events",
                           {"events": replies}, timeout=30)
            return
        except (TimeoutError, urllib.error.URLError, ConnectionError,
                http.client.IncompleteRead):
            events = read_events(client, session, 100).get("data", [])
            def observed(reply):
                key = "custom_tool_use_id" if reply["type"] == "user.custom_tool_result" else "tool_use_id"
                return any(e.get("type") == reply["type"] and e.get(key) == reply[key]
                           for e in events)
            replies = [r for r in replies if not observed(r)]
            if not replies:
                print("Timed-out write confirmed in durable events", flush=True)
                return
            status = next((e for e in events if e.get("type") in
                           ("session.status_idle", "session.status_running",
                            "session.status_terminated")), {})
            reason = status.get("stop_reason") or {}
            ids = {r.get("tool_use_id") or r.get("custom_tool_use_id") for r in replies}
            if (status.get("type") != "session.status_idle"
                    or reason.get("type") != "requires_action"
                    or not ids <= set(reason.get("event_ids", []))):
                raise RuntimeError("Write outcome unresolved; session retained without resubmission.")
            print("Remote still awaits the same actions; safely retrying response",
                  attempt + 1, flush=True)
    raise TimeoutError("Action response could not be confirmed; remote session retained.")
