"""按当前会话工具定义检查纯媒体请求；不改参数、不提交请求。"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from jsonschema import Draft202012Validator


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate_request(definition_record, arguments, tool_name):
    if not isinstance(definition_record, dict) or not {
        "tool_name", "definition_source", "input_schema"
    }.issubset(definition_record):
        raise ValueError("definition须为含tool_name、definition_source、input_schema的完整定义记录")
    if definition_record.get("tool_name") != tool_name:
        raise ValueError("工具定义与本次请求名称不一致")
    source = definition_record.get("definition_source")
    if not isinstance(source, dict) or source.get("kind") != "current_session_tool_definition":
        raise ValueError("需登记当前会话真实工具定义来源")
    schema = definition_record.get("input_schema")
    if not isinstance(schema, dict):
        raise ValueError("需从当前真实定义整理input_schema")
    Draft202012Validator.check_schema(schema)
    if schema.get("type") != "object" or schema.get("additionalProperties") is not False:
        raise ValueError("纯工具参数须使用封闭object schema")
    properties = schema.get("properties") or {}
    if "ratio" in properties and not properties["ratio"].get("enum"):
        raise ValueError("ratio须按当前定义明列允许值，string类型不能替代枚举")
    if not isinstance(arguments, dict):
        raise ValueError("arguments须为当前工具的纯参数object")
    errors = sorted(Draft202012Validator(schema).iter_errors(arguments),
                    key=lambda error: str(list(error.path)))
    if errors:
        error = errors[0]
        locator = "$" + "".join(f"[{json.dumps(key)}]" for key in error.path)
        raise ValueError(f"{locator}: {error.message}")
    return {"tool_schema": True, "closed_arguments": True,
            "declared_ratio_enum": "ratio" not in properties or bool(properties["ratio"]["enum"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tool-name", required=True)
    parser.add_argument("--definition", type=Path, required=True,
                        help="含tool_name、definition_source、input_schema的完整定义记录")
    parser.add_argument("--arguments", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    definition = json.loads(args.definition.read_text())
    arguments = json.loads(args.arguments.read_text())
    checks = validate_request(definition, arguments, args.tool_name)
    report = {
        "contract_version": "a2v.media-request-preflight/2",
        "status": "pass", "tool_name": args.tool_name,
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "definition_path": str(args.definition.resolve()),
        "definition_sha256": digest(args.definition),
        "arguments_path": str(args.arguments.resolve()),
        "arguments_sha256": digest(args.arguments),
        "checks": checks,
        "scope": "当前记录的字段、类型、必填、枚举与限制；不证明资产存在、服务受理或画面效果",
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    if args.report.exists():
        raise ValueError("保留旧报告，本次须传新的报告路径")
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
