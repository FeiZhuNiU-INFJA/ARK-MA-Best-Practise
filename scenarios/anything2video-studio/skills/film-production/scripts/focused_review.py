"""Evidence from the encoded master for speech cuts, state events and materials."""
import hashlib
import json
import os
import subprocess

from audio_mix import segments, speech_windows
from continuity import event_frames
from shot_inspection import needs_shot_review, shot_observations


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else hashlib.sha256(stream.read()).hexdigest()


def lip_review_passed(intent, seen):
    """Evidence is a viewing record bound to the master, never an audio-only score."""
    if intent["visibility"] == "off_screen":
        return seen.get("mouth_result") == "off_screen"
    if seen.get("mouth_result") != "aligned" or not seen.get("speaker"):
        return False
    if intent["speaker"] and seen["speaker"] != intent["speaker"]:
        return False
    first, stop = intent["frames"]
    landmarks = seen.get("landmarks")
    if not isinstance(landmarks, list):
        return False
    frames = []
    for point in landmarks:
        if not isinstance(point, dict):
            return False
        frame = point.get("frame")
        if type(frame) != int or not first <= frame < stop or not point.get("heard") or not point.get("mouth"):
            return False
        frames.append(frame)
    return bool(frames) and min(frames) <= (first+stop-1)/2 <= max(frames)


def review(video, plan, edit, project, directory, audio_stream):
    checks = {}
    observations = []
    windows = speech_windows(edit, plan, project)
    dialogue = []
    if any(t.get("lip_review") is True for t in edit.get("audio_tracks", [])):
        dialogue = [t for t in segments(edit) if t.get("lip_review") is True]
    events = event_frames(plan, edit)
    materials = plan.get("material_proofs", [])
    if not (windows or dialogue or events or materials or any(needs_shot_review(s) for s in plan.get("shots", []))):
        return checks, observations
    fps = plan["fps"]
    total = plan["total_frames"]
    if edit["fps"] != fps or sum(s["frames"] for s in edit["shots"]) != total:
        raise ValueError("Adopted edit and delivery timeline differ")
    directory.mkdir(parents=True, exist_ok=True)
    report_path = directory / "observations.json"
    report = json.loads(report_path.read_text()) if report_path.is_file() else {}
    review_key = hashlib.sha256(json.dumps([plan, edit], sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    binding = {"video_sha256": digest(video), "timeline_sha256": review_key}
    (directory / "binding.json").write_text(json.dumps(binding, indent=2))
    actual = report.get("observations", {}) if all(report.get(k) == v for k, v in binding.items()) else {}
    cuts = []
    cursor = 0
    shots = {}
    for shot in edit["shots"]:
        shots[shot.get("shot_id")] = (cursor, shot)
        cursor += shot["frames"]
        cuts.append(cursor/fps)
    lip_intents = {}
    for track in dialogue:
        visibility = track.get("mouth_visibility", "visible")
        if visibility not in ("visible", "off_screen"):
            raise ValueError("Unknown mouth_visibility: " + track["id"])
        first = track["start_frame"]
        stop = first + track["frames"]
        label = "lip/"+track["id"]
        lip_intents[label] = {"speaker": track.get("speaker_id"), "visibility": visibility,
                              "frames": [first, stop]}
        observations.append((label, max(0, first-4)/fps, min(total, stop+4)/fps, None))
    observations.extend(shot_observations(video, plan, shots))
    last = max((w["end"] for w in windows), default=None)
    if windows:
        audio_start = float((audio_stream or {}).get("start_time", 0))
        audio_duration = float((audio_stream or {}).get("duration", 0))
        for w in windows:
            checks["audio_range/"+w["id"]] = (audio_start <= w["start"] + 1/fps
                                               and audio_start + audio_duration >= w["end"] - 1/fps)
    for w in windows:
        if w["end"] == last or any(w["start"]-.3 <= c <= w["end"]+.3 for c in cuts):
            observations.append(("speech/"+w["id"], max(w["start"]-.2, w["end"]-3), w["end"]+.25, w["expected"]))
    previous = {}
    for w in sorted(windows, key=lambda item: item["start"]):
        narrator = w["narrator"]
        if narrator is None:
            continue
        prior = previous.get(narrator)
        if prior and prior["source_sha256"] != w["source_sha256"]:
            # Keep each side short even when a long scene separates the lines.
            label = f"voice/{prior['id']}/{w['id']}"
            observations.extend([(label+"/out", max(prior["start"], prior["end"]-2), prior["end"], None),
                                 (label+"/in", w["start"], min(w["start"]+2, w["end"]), None)])
        previous[narrator] = w
    for sid in {e["shot_id"] for e in plan.get("continuity_events", [])}:
        _, shot = shots[sid]
        if digest(project / shot["path"]) != shot["sha256"]:
            raise ValueError("Adopted event source changed: " + sid)
    for eid, frame in events.items():
        observations.append(("event/"+eid, (frame-2)/fps, (frame+3)/fps, None))
    for item in materials:
        label = "material/"+item["shot_id"]
        start, shot = shots[item["shot_id"]]
        proof = project / item["preview_path"]
        checks[label+"/preview"] = bool(item.get("source") and item.get("criterion") and item.get("finding")
                                        and proof.is_file() and digest(proof) == item.get("preview_sha256"))
        offset = item["frame"]
        if type(offset) != int or not 0 <= offset < shot["frames"]:
            raise ValueError("Material frame outside shot: " + label)
        observations.append((label, (start+offset)/fps, min(start+shot["frames"],start+offset+fps)/fps, None))
    evidence = []
    for i, (label, start, end, expected) in enumerate(observations):
        start, end = max(0, start), min(total/fps, end)
        path = directory / f"clip-{i+1}.mp4"
        subprocess.run([os.environ.get("FFMPEG_BINARY", "ffmpeg"), "-nostdin", "-loglevel", "error", "-y",
                        "-ss", str(start), "-i", str(video), "-t", str(end-start),
                        "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", str(path)], check=True)
        seen = actual.get(label, {})
        passed = seen.get("pass") is True and bool(seen.get("finding"))
        if label.startswith("speech/"):
            passed = passed and bool(expected and expected.strip()) and seen.get("heard_ending") == expected
        record = dict(id=label, path=str(path), start_seconds=start, end_seconds=end)
        if label in lip_intents:
            record["dialogue"] = lip_intents[label]
            passed = passed and bool(audio_stream) and lip_review_passed(lip_intents[label], seen)
        if expected is not None:
            record["expected_ending"] = expected
        evidence.append(record)
        checks[label] = passed
    return checks, evidence
