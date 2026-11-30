"""Map observed source events to adopted shots and check carried state."""
import math


def event_frames(plan, edit):
    events = plan.get("continuity_events", [])
    if not events:
        return {}
    shots = {}
    cursor = 0
    for shot in edit["shots"]:
        shots[shot.get("shot_id")] = (cursor, shot)
        cursor += shot["frames"]
    states = {}
    frames = {}
    previous = -1
    for event in events:
        sid = event["shot_id"]
        eid = event["id"]
        label = f"{eid} ({sid})"
        if sid not in shots or eid in frames:
            raise ValueError("Unknown shot or duplicate event: " + label)
        start, shot = shots[sid]
        source = event["source_seconds"]
        if not isinstance(source, (int, float)) or not math.isfinite(source):
            raise ValueError("Invalid source time: " + label)
        relative = (source - shot.get("source_start", 0)) / shot.get("playback_rate", 1) * edit["fps"]
        frame = start + round(relative)
        if (not 0 <= relative or not 0 <= frame-start < shot["frames"]-shot.get("freeze_tail_frames", 0)
                or frame < previous or event["frame"] != frame or not event.get("trigger")
                or not event.get("asset_sha256") or event["asset_sha256"] != shot.get("sha256")):
            raise ValueError("Event timing or adopted source changed: " + label)
        key = (event["entity"], event["property"])
        if key in states and states[key] != event["before"] and not event.get("reset_reason"):
            raise ValueError("Inherited state mismatch: " + label)
        if "delta" in event and event["after"] - event["before"] != event["delta"]:
            raise ValueError("State delta mismatch: " + label)
        states[key] = event["after"]
        frames[eid] = previous = frame
    return frames
