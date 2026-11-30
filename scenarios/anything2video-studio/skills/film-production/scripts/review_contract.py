#!/usr/bin/env python3
"""Validate final review evidence and thresholds without pretending to see media."""
import argparse
import hashlib
import json
from pathlib import Path

DIMENSIONS = ("story", "identity", "space", "time", "rhythm", "audiovisual")


def review_issues(review, expected_hash=None, requirements=None, duration_seconds=None, presentation=None):
    if not isinstance(review, dict):
        return ["Review must be an object"]
    issues, scores = [], []
    if review.get("reviewed_file") != "final.mp4" or not review.get("review_method"):
        issues.append("Review must identify final.mp4 and actual inspection method")
    if not review.get("reviewed_sha256") or (expected_hash and review.get("reviewed_sha256") != expected_hash):
        issues.append("Review hash does not identify current final.mp4")
    for name in DIMENSIONS:
        dimension = review.get("dimensions", {}).get(name, {})
        score = dimension.get("score")
        if type(score) not in (int, float) or not 1 <= score <= 5:
            issues.append(name + " needs a score 1..5")
        else:
            scores.append(score)
            if score < 3:
                issues.append(name + " has a material defect")
        observations = dimension.get("observations")
        if not isinstance(observations, list) or not observations or any(
            not isinstance(o, dict) or type(o.get("time_seconds")) not in (int, float)
            or o["time_seconds"] < 0 or not o.get("finding") for o in observations):
            issues.append(name + " needs timestamped observations")
        elif duration_seconds is not None and any(o["time_seconds"] >= duration_seconds for o in observations):
            issues.append(name + " observations lie outside the reviewed video")
    if len(scores) == 6 and sum(scores)/6 < 4:
        issues.append("Average score is below 4/5")
    checks = review.get("task_checks")
    if not isinstance(checks, list) or not checks:
        issues.append("Review needs task-specific checks")
    else:
        for check in checks:
            if not isinstance(check, dict) or not check.get("requirement") or not check.get("evidence") or check.get("passed") is not True:
                issues.append("Each task criterion needs requirement, passed=true and actual evidence")
        if requirements:
            observed = {c.get("requirement") for c in checks if isinstance(c, dict)}
            for requirement in requirements:
                if requirement not in observed:
                    issues.append("Missing mandatory requirement review: " + requirement)
    if review.get("mandatory_requirements_pass") is not True:
        issues.append("Mandatory requirements have not passed")
    if review.get("unresolved") != []:
        issues.append("Unresolved findings must be explicitly recorded and empty for release")
    if isinstance(presentation, dict) and presentation.get("narration", {}).get("mode") == "required":
        speech = review.get("narration_review", {})
        captions_needed = presentation["narration"].get("captions_mode", "burned_in") != "none"
        if not isinstance(speech, dict) or speech.get("speech_present") is not True or speech.get("script_checked") is not True or (captions_needed and speech.get("captions_checked") is not True) or not speech.get("method"):
            issues.append("Review actual narration, script content and spoken-caption alignment")
        elif not isinstance(speech.get("observations"), list) or not speech["observations"] or not all(isinstance(o, dict) and type(o.get("time_seconds")) in (int, float) and o["time_seconds"] >= 0 and o.get("heard_excerpt") and o.get("finding") for o in speech["observations"]):
            issues.append("Narration review needs timestamped heard excerpts and caption observations")
    return issues


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review", type=Path)
    parser.add_argument("video", type=Path)
    args = parser.parse_args()
    issues = review_issues(json.loads(args.review.read_text()), hashlib.sha256(args.video.read_bytes()).hexdigest())
    print(json.dumps({"creative_contract_pass": not issues, "issues": issues,
                      "scope": "Validate recorded inspection, not independent aesthetic evaluation"}))
    raise SystemExit(bool(issues))
