"""请求前核对运动参考职责、实际附件顺序与逐字隔离句；不提交工具。"""
import argparse
import hashlib
import json
from pathlib import Path


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check(scope, arguments):
    if scope.get("contract_version") != "a2v.reference-scope/1":
        raise ValueError("参考职责合同版本无效")
    prompt = arguments.get(scope["prompt_field"])
    if not isinstance(prompt, str) or not prompt:
        raise ValueError("职责合同须指向实际非空prompt字段")
    bindings = scope.get("bindings", [])
    if not isinstance(bindings, list):
        raise ValueError("bindings须为数组")
    reference_fields = scope.get("reference_fields")
    if not isinstance(reference_fields, list) or not reference_fields or any(
            not isinstance(field, str) or not field for field in reference_fields):
        raise ValueError("reference_fields须列当前工具真实媒体参考数组字段")
    expected = set()
    for field in reference_fields:
        values = arguments.get(field, [])
        if not isinstance(values, list):
            raise ValueError("当前参考字段须为数组")
        expected.update((field, i) for i in range(len(values)))
    seen, checked = set(), []
    for binding in bindings:
        field, index = binding["array_field"], binding["index"]
        if field not in reference_fields:
            raise ValueError("职责引用了未声明的参考字段")
        values = arguments.get(field)
        if not isinstance(values, list) or type(index) is not int or not 0 <= index < len(values):
            raise ValueError("参考职责未绑定实际附件数组与零起索引")
        if (field, index) in seen:
            raise ValueError("同一附件的职责须在一个binding中完整声明")
        seen.add((field, index))
        if values[index] != binding["actual_value"]:
            raise ValueError("参考顺序或实际附件值已改变，须更新职责合同")
        tag = binding["prompt_tag"]
        if not isinstance(tag, str) or not tag or tag not in prompt:
            raise ValueError("实际prompt缺少对应参考标签")
        role = binding["role"]
        if role not in ("motion_only", "identity", "product", "space", "style", "boundary", "audio"):
            raise ValueError("参考role无效")
        if role == "motion_only":
            scope_clause = (
                f"{tag}仅用于参考人物运动轨迹、关键姿态、动作顺序和相对节奏；"
                "不参考其人物身份、服装、背景、颜色、画风、线稿、白模材质、箭头、文字、面板布局或声音，"
                "这些参考标记不得出现在成片中。最终人物、场景和摄影风格按本次正文描述。"
            )
            if scope_clause not in prompt:
                raise ValueError("运动参考的完整隔离句必须真实出现在本次送模prompt中")
            checked.append({"array_field": field, "index": index, "prompt_tag": tag,
                            "role": role, "scope_clause": scope_clause})
    if seen != expected:
        raise ValueError("每个实际参考附件都须有职责绑定，不能遗漏运动图")
    return {"motion_only_count": len(checked), "bindings_count": len(bindings),
            "motion_bindings": checked, "attachment_order": "checked",
            "generated_visual_contamination": "not_observed"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope", type=Path, required=True)
    parser.add_argument("--arguments", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    scope = json.loads(args.scope.read_text())
    arguments = json.loads(args.arguments.read_text())
    checks = check(scope, arguments)
    report = {"contract_version": "a2v.reference-scope-check/1", "status": "pass",
              "scope_path": str(args.scope.resolve()), "scope_sha256": digest(args.scope),
              "arguments_path": str(args.arguments.resolve()),
              "arguments_sha256": digest(args.arguments), "checks": checks,
              "limitation": "证明实际附件和prompt隔离句，不保证生成模型完全遵从"}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    if args.report.exists():
        raise ValueError("须传未占用的新版本报告路径")
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
