#!/usr/bin/env python3
"""Submit/resume a film, handle durable events, finish, download and verify."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

import _bootstrap
from ma import Client, ROOT, download, finish_delivery, load, run, state, update_state
from ma_watch import watch
from verify_run import verify
from media_review import direction_from_plan, review_file


def verify_final_media(client, output):
    manifest = json.loads((output/"manifest.json").read_text())
    evidence = load(output/"verification.json", {}).get("production_evidence", {})
    independent = evidence.get("media_review")
    if independent is None:
        independent = review_file(output/"final.mp4", manifest["brief"]["mandatory_requirements"], client,
                                  direction=direction_from_plan(manifest))
    else:
        with (output/"final.mp4").open("rb") as video:
            if independent.get("reviewed_sha256") != hashlib.file_digest(video, "sha256").hexdigest():
                raise ValueError("沙箱审查证据与本地定稿哈希不一致")
    (output/"media-review.json").write_text(json.dumps(independent, ensure_ascii=False, indent=2)+"\n")
    measured = verify(output)
    defects = [dict(d, chunk_start_seconds=c["start_seconds"]) for c in independent["chunks"]
               for d in c["findings"].get("defects", [])
               if d.get("severity") in ("medium", "high", "critical", "major", "severe")]
    if defects:
        measured["creative_issues"].append("Actual final media review has unresolved material defects: "
                                          + json.dumps(defects, ensure_ascii=False))
        measured["creative_contract_pass"] = measured["release_ready"] = False
        (output/"independent-verification.json").write_text(json.dumps(measured, ensure_ascii=False, indent=2)+"\n")
    return measured


def produce(args):
    started = time.monotonic()
    client = Client()
    if args.session:
        if args.brief or args.prompt_file or args.asset:
            raise ValueError("Resume the existing session without resubmitting its brief/assets")
        session = args.session
    else:
        if not args.brief and not args.prompt_file:
            raise ValueError("A new film needs --brief or --prompt-file")
        run(client, argparse.Namespace(model_config=None, prompt_file=args.prompt_file, brief=args.brief,
            asset=args.asset, file_id=[], session=None, title=args.title, timeout=args.timeout,
            detach=True, full_delivery=getattr(args, "full_delivery", False)))
        session = state()["latest_session_id"]
    print("Production session:", session, flush=True)
    if not watch(session, max(1, args.timeout-int(time.monotonic()-started))):
        raise RuntimeError("Session stopped; existing assets and session retained")
    output = Path(args.output) if args.output else ROOT / "outputs" / session
    item = next((item for item in state()["sessions"] if item["id"] == session), {})
    mode = "full" if getattr(args, "full_delivery", False) else item.get("delivery_mode", "full")
    result = finish_delivery(client, session, {"session_id": session, "end_turn": True, "stop_reason": "end_turn"},
                             delivery=mode, output=output, previous_video_ids=item.get("previous_video_ids", ()))
    update_state(lambda latest: [item.update(last_delivery=result) for item in latest["sessions"] if item["id"] == session])
    if not result.get("delivery_complete"):
        raise RuntimeError("交付有缺项：" + client.clean(result.get("gaps") or result.get("stop_reason")))
    if mode == "video":
        print("成片", output / "final.mp4", flush=True)
        return
    download(client, session, output)
    measured = verify_final_media(client, output)
    report = {"session_id": session, "output": str(output.resolve()), "elapsed_seconds": round(time.monotonic()-started, 1),
              "technical_pass": measured["technical_pass"], "creative_contract_pass": measured["creative_contract_pass"],
              "release_ready": measured["release_ready"],
              "review_scope": "Local media measurements and integrity checks; creative findings are recorded MA media inspection."}
    (output / "production-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")
    print(client.clean(report))
    if not report["release_ready"]:
        raise RuntimeError("Independent delivery verification failed; review the saved report")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--brief"); inputs.add_argument("--prompt-file")
    parser.add_argument("--asset", action="append", default=[])
    parser.add_argument("--session")
    parser.add_argument("--title", default="anything2video film")
    parser.add_argument("--timeout", type=int, default=3600)
    parser.add_argument("--repair-attempts", type=int, help=argparse.SUPPRESS)
    parser.add_argument("--output")
    parser.add_argument("--full-delivery", action="store_true")
    try:
        produce(parser.parse_args())
    except (OSError, ValueError, RuntimeError) as error:
        print("ERROR:", error, file=sys.stderr)
        raise SystemExit(1)
