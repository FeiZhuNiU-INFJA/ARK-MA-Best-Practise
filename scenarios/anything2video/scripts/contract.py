#!/usr/bin/env python3
"""Validate the shared, renderer-independent manifest contract."""
import json
import sys


def manifest_issues(manifest):
    if not isinstance(manifest, dict):
        return ["manifest must be an object"]
    issues = []
    if str(manifest.get("schema_version")) != "2":
        issues.append("schema_version must be '2'")
    if not isinstance(manifest.get("brief"), dict):
        issues.append("brief must be an object")
    canvas = manifest.get("canvas")
    if not isinstance(canvas, dict) or not all(
            isinstance(canvas.get(k), int) and canvas[k] > 0 and canvas[k] % 2 == 0
            for k in ("width", "height")):
        issues.append("canvas must contain positive even integer width and height")
    fps, total = manifest.get("fps"), manifest.get("total_frames")
    if not isinstance(fps, (int, float)) or fps <= 0:
        issues.append("fps must be a positive number at manifest root")
    if not isinstance(total, int) or total <= 0:
        issues.append("total_frames must be a positive integer at manifest root")
    shots = manifest.get("shots")
    if not isinstance(shots, list) or not shots:
        issues.append("shots must be a nonempty list")
        return issues
    cursor = 0
    for index, shot in enumerate(shots):
        if not isinstance(shot, dict):
            issues.append(f"shots[{index}] must be an object")
            continue
        start, end = shot.get("start_frame"), shot.get("end_frame")
        if not isinstance(start, int) or not isinstance(end, int) or not 0 <= start < end:
            issues.append(f"shots[{index}] needs integer start_frame/end_frame in [start,end) form")
        elif start != cursor:
            issues.append(f"shots[{index}] must start at frame {cursor}")
        if isinstance(end, int):
            cursor = end
        if not shot.get("base"):
            issues.append(f"shots[{index}] needs base asset/technique")
        if not shot.get("route_reason"):
            issues.append(f"shots[{index}] needs route_reason")
        overlays = shot.get("overlays", [])
        if not isinstance(overlays, list):
            issues.append(f"shots[{index}].overlays must be a list")
    if isinstance(total, int) and cursor != total:
        issues.append("shot timeline must end at total_frames")
    return issues


if __name__ == "__main__":
    with open(sys.argv[1]) as source:
        issues = manifest_issues(json.load(source))
    print(json.dumps({"valid": not issues, "issues": issues}, ensure_ascii=False))
    sys.exit(bool(issues))
