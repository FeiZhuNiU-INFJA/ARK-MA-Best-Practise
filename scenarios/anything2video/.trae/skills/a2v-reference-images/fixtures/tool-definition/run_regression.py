"""MA integration replay of the observed definition-record contract failure."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

SKILL = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SKILL / "scripts"))
from preflight_media_request import validate_request


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def main():
    original = json.loads((Path(__file__).parent / "original-data.json").read_text())
    task = Path(os.environ["A2V_WORK_DIR"]) / ("tool-definition-regression-" + os.environ.get(
        "A2V_SESSION_ID", datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")))
    task.mkdir(parents=True, exist_ok=False)
    fixtures = {}
    for role, row in original["originals"].items():
        path = task / "inputs" / (role + ".json")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(row["text"])
        if sha(path) != row["sha256"]:
            raise ValueError("Original observed fixture bytes changed")
        fixtures[role] = json.loads(row["text"])

    image_definition = {
        "tool_name": "GenImage",
        "definition_source": {
            "kind": "current_session_tool_definition",
            "session_source": original["session_id"],
            "derivation": "历史失败输入的集成复放；不作为当前会话媒体外呼依据",
        },
        "input_schema": fixtures["image_schema"],
    }
    video_definition = {
        **deepcopy(image_definition), "tool_name": "GenVideo",
        "input_schema": fixtures["video_schema"],
    }
    reports = []
    for name, definition, arguments in [
        ("image", image_definition, fixtures["image_arguments"]),
        ("video", video_definition, {
            "prompt": "人工字段检查，不生成视频", "ratio": "16:9", "duration": 8,
            "output_path": str(task / "never-generated.mp4"),
            "run_in_background": True, "task_description": "人工请求字段检查",
        }),
    ]:
        definition_path = task / "inputs" / (name + ".definition.json")
        arguments_path = task / "inputs" / (name + ".arguments.json")
        report_path = task / "reports" / (name + ".preflight.json")
        save(definition_path, definition)
        save(arguments_path, arguments)
        command = [
            os.environ["A2V_PYTHON"], str(SKILL / "scripts/preflight_media_request.py"),
            "--tool-name", definition["tool_name"], "--definition", str(definition_path),
            "--arguments", str(arguments_path), "--report", str(report_path),
        ]
        result = subprocess.run(command, capture_output=True, text=True)
        logs = task / "logs"
        logs.mkdir(exist_ok=True)
        (logs / (name + ".stdout.log")).write_text(result.stdout)
        (logs / (name + ".stderr.log")).write_text(result.stderr)
        if result.returncode:
            raise RuntimeError(f"Normal preflight CLI failed; complete logs: {logs}")
        report = json.loads(report_path.read_text())
        if (report["contract_version"] != "a2v.media-request-preflight/2"
                or report["status"] != "pass"
                or report["definition_sha256"] != sha(definition_path)
                or report["arguments_sha256"] != sha(arguments_path)):
            raise ValueError("Normal CLI did not bind the actual definition and arguments")
        reports.append({"case": name + "_normal_cli", "status": "pass", "report": report})

    unknown = {**fixtures["image_arguments"], "identity_lock": True}
    bad_ratio = {**fixtures["image_arguments"], "ratio": "4:5"}
    missing_source = deepcopy(image_definition)
    missing_source["definition_source"] = {}
    video_without_description = {
        "prompt": "人工字段检查", "ratio": "16:9", "duration": 8,
        "output_path": str(task / "never-generated.mp4"), "run_in_background": True,
    }
    negatives = [
        ("original_bare_schema", fixtures["image_schema"], fixtures["image_arguments"], "GenImage"),
        ("wrong_tool_identity", image_definition, fixtures["image_arguments"], "GenVideo"),
        ("missing_definition_source", missing_source, fixtures["image_arguments"], "GenImage"),
        ("unknown_argument", image_definition, unknown, "GenImage"),
        ("undeclared_ratio", image_definition, bad_ratio, "GenImage"),
        ("background_description_required", video_definition, video_without_description, "GenVideo"),
    ]
    for name, definition, arguments, tool in negatives:
        try:
            validate_request(definition, arguments, tool)
        except ValueError as error:
            reports.append({"case": name, "status": "pass", "expected_rejection": str(error)})
        else:
            raise ValueError("Invalid request unexpectedly accepted: " + name)
    # The real default differs from an explicitly true background field.
    omitted_background = {key: value for key, value in video_without_description.items()
                          if key != "run_in_background"}
    validate_request(video_definition, omitted_background, "GenVideo")
    reports.append({"case": "omitted_background_preserves_actual_condition", "status": "pass"})
    target = Path(os.environ["A2V_OUTPUT_DIR"]) / "image-definition-regression-report.json"
    report = {
        "contract_version": "a2v.regression-evidence/1", "status": "pass",
        "execution_location": "MA", "local_media_render_or_test": False,
        "report_path": str(target), "observed_at": datetime.now(timezone.utc).isoformat(),
        "entrypoint_sha256": sha(SKILL / "scripts/preflight_media_request.py"),
        "original_session_id": original["session_id"], "results": reports,
        "scope": "actual_normal_CLI_and_original_definition_shape_replay_no_media_calls",
        "limitations": ["历史字段fixture不证明当前工具能力", "没有生成媒体，不代表广告或画质通过"],
    }
    save(target, report)
    print(json.dumps(report, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
