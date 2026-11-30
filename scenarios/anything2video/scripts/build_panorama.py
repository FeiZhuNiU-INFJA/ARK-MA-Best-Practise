#!/usr/bin/env python3
"""Refresh the offline atlas's original-source excerpts; never read credentials."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "panorama.html"
# These ranges select evidence, not rewritten documentation. Every displayed line
# number comes from the source file. --check detects changed excerpts or hashes.
REFS = {
    "purpose": ("prompts/system.md", 3, 17, "目标与生成前置约束"),
    "defaults": ("prompts/system.md", 25, 38, "默认规格与原生音轨"),
    "orchestration": ("prompts/system.md", 42, 46, "Prompt 统筹，Skill 按需加载"),
    "runtime": ("prompts/system.md", 52, 65, "运行路径适配"),
    "bindings": ("prompts/system.md", 67, 73, "模型绑定与任务证据"),
    "filepaths": ("prompts/system.md", 75, 80, "输出注册与 Files API"),
    "assetcontract": ("prompts/system.md", 84, 93, "共享制作单与素材字段"),
    "shotcontract": ("prompts/system.md", 94, 107, "镜头、叠层与视觉契约"),
    "routingcontract": ("prompts/system.md", 99, 107, "每镜头路线角色"),
    "referencecontract": ("prompts/system.md", 108, 121, "上游参考与共享数据"),
    "planning": ("prompts/system.md", 125, 142, "先理解素材，再保存并提交计划"),
    "effectrules": ("prompts/system.md", 143, 151, "生成、叠层与原片动作效果"),
    "motionrules": ("prompts/system.md", 152, 171, "最终 3D 与动作参考的边界"),
    "preview": ("prompts/system.md", 160, 166, "先代表预览，再有界修复"),
    "assembly": ("prompts/system.md", 172, 182, "剪辑、路线检查与交付"),
    "deliverables": ("prompts/system.md", 178, 182, "正式交付名单"),
    "budget": ("prompts/system.md", 184, 189, "镜头尝试、局部修复与失败处理"),
    "exactcopy": ("prompts/system.md", 9, 17, "精确广告文案由代码叠层完成"),
    "envload": ("scripts/ma.py", 25, 55, "安全加载场景 .env 的代码"),
    "headers": ("scripts/ma.py", 111, 139, "平台和外部模型使用不同授权请求头"),
    "deploy": ("scripts/ma.py", 262, 299, "技能、环境与 Agent 部署"),
    "run": ("scripts/ma.py", 600, 685, "创建或恢复会话、运行与 finish"),
    "streamstart": ("scripts/ma.py", 360, 395, "SSE 就绪后提交两类消息"),
    "streamactions": ("scripts/ma.py", 416, 453, "定位工具事件并回传自动答复"),
    "streamend": ("scripts/ma.py", 428, 456, "工具确认与 end_turn"),
    "deliverygate": ("scripts/ma.py", 529, 567, "检查注册交付与报告基本契约"),
    "finish": ("scripts/ma.py", 570, 596, "同会话有限次数补齐交付"),
    "repairdefault": ("scripts/ma.py", 779, 790, "客户端交付修复预算参数"),
    "download": ("scripts/ma.py", 688, 763, "Files API 下载与回执白名单"),
    "gateplan": ("scripts/production_gate.py", 1, 104, "路线与 reference_jobs 的结构检查"),
    "gateaction": ("scripts/production_gate.py", 313, 346, "计划结果与媒体确认的真实事件类型"),
    "watch": ("scripts/ma_watch.py", 59, 123, "异步持续轮询和自动握手"),
    "watchwrite": ("scripts/ma_watch.py", 27, 56, "事件写入异常后的持久记录核对"),
    "independent": ("scripts/verify_run.py", 23, 73, "本地真实解码和时间线检查"),
    "visualreview": ("scripts/verify_run.py", 74, 114, "ZIP、哈希与视觉检查边界"),
    "modelconfig": ("config/agent.json", 1, 16, "默认主模型与 Responses 渠道"),
    "mediaconfig": ("config/agent.json", 30, 67, "图像 / 视频模型与确认策略"),
    "environment": ("config/environment.json", 1, 24, "云沙箱规格、依赖与路径"),
    "localstatus": ("README.md", 1, 24, "本地复刻已检查的范围"),
    "modelstatus": ("README.md", 21, 36, "原交接包模型与工具冒烟结论"),
    "resumeinstructions": ("README.md", 115, 135, "异步观察、恢复和中止说明"),
    "deploymentstatus": ("config/deployment-verification.json", 1, 65, "本次独立部署与真实工具验收记录"),
}

SKILLS = (
    "intake", "director", "reference-analysis", "seed-media", "blender",
    "code-motion", "footage-fx", "audio", "editing", "quality", "delivery",
)
for name in SKILLS:
    REFS[name] = (
        f".trae/skills/anything2video-{name}/SKILL.md",
        1, 42, f"{name} Skill 原始规约",
    )
REFS["identity"] = (
    ".trae/skills/anything2video-seed-media/SKILL.md", 75, 80,
    "优先复用身份图，缺失时才生成",
)
REFS["codeframes"] = (
    ".trae/skills/anything2video-code-motion/SKILL.md", 53, 77,
    "按帧驱动、规范编码与动画检查",
)


def snapshot():
    evidence = {}
    for key, (relative, start, end, title) in REFS.items():
        path = ROOT / relative
        raw = path.read_bytes()
        lines = raw.decode("utf-8").splitlines()
        if start < 1 or start > len(lines):
            raise ValueError(f"Invalid evidence range: {relative}:{start}")
        end = min(end, len(lines))
        evidence[key] = {
            "title": title, "path": relative, "start": start, "end": end,
            "sha256": hashlib.sha256(raw).hexdigest(),
            "lines": lines[start - 1:end],
        }
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if source evidence is stale")
    args = parser.parse_args()
    document = HTML.read_text()
    pattern = re.compile(
        r'(<script type="application/json" id="source-evidence">)(.*?)(</script>)',
        re.DOTALL,
    )
    match = pattern.search(document)
    if not match:
        raise ValueError("Missing source-evidence block")
    evidence = snapshot()
    used = set()
    # Node data uses explicit refs:[...], containing only reference identifiers.
    for ref_list in re.findall(r"refs:\[(.*?)\]", document):
        used.update(re.findall(r'"([^"]+)"', ref_list))
    if used - evidence.keys():
        raise ValueError("Unknown reference IDs: " + ", ".join(sorted(used - evidence.keys())))
    if args.check:
        if json.loads(match.group(2)) != evidence:
            raise SystemExit("Source evidence is stale; run scripts/build_panorama.py")
        print(f"OK: {len(evidence)} embedded source excerpts match current files")
        return
    payload = json.dumps(evidence, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    updated = document[:match.start(2)] + payload + document[match.end(2):]
    HTML.write_text(updated)
    print(f"Updated {HTML}: {len(evidence)} offline source excerpts")


if __name__ == "__main__":
    main()
