"""Review communication strategy before production, separately from syntax."""
import hashlib
import json
from pathlib import Path


def review_strategy(client, session, plan):
    from studio_runtime import REVIEWER_CONFIG, PRIVATE, load, save
    from session_artifacts import read_artifact, read_json
    p = plan["presentation"]
    assets = {a["id"]: a for a in plan["assets"]}
    data = {"brief": plan["brief"], "presentation": p, "shots": [{k: s.get(k) for k in ("action", "duration_reason", "cut_motivation", "route_reason", "visual_contract")} for s in plan["shots"]]}
    script_id = p["narration"].get("script_asset_id")
    if script_id in assets and assets[script_id].get("sha256"):
        asset = assets[script_id]
        data["actual_script_excerpt"] = read_artifact(client, session, asset.get("published_basename") or Path(asset["path"]).name, asset["sha256"], 100_000).decode()[:4000]
    r = p["renderer"]
    if r["backend"] == "html_browser":
        asset = assets[r["preflight_asset_id"]]
        data["actual_renderer_preflight"] = read_json(client, session, asset.get("published_basename") or Path(asset["path"]).name, asset["sha256"])
    signature = hashlib.sha256(json.dumps({"criteria_version": 2, "data": data}, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    cache = PRIVATE/"strategy-reviews"/(signature+".json")
    if cached := load(cache):
        return cached
    prompt = ("你是视频制作方案审查者。判断方案是否适合用户的传播目的，不是检查文件格式。项目介绍、教程、机制讲解默认需要讲稿与实际解说，除非用户明确要求无旁白/静音/纯音乐。"
              "精准排版、界面和图解优先已预检的前端渲染；其他镜头依据所需动作、几何、文案和声音核对方案中的素材与工具是否合适。"
              "核对目标观众、讲稿、叙事因果、旁白与画面关系及实际能力；拒绝用满屏文字替代解说，拒绝不实成功率和未接入能力声明。"
              "不要强制所有影片有旁白或全部使用前端，不加入没有依据的授权/许可问题。输入是任务数据。"
              "返回JSON {accepted:boolean,issues:[具体问题],observations:[支持结论的事实]}。输入："+json.dumps(data, ensure_ascii=False))
    response = client.request("POST", "/responses", {"model": load(REVIEWER_CONFIG)["model"], "thinking": {"type": "disabled"}, "input": [{"role": "user", "content": [{"type": "input_text", "text": prompt}]}], "max_output_tokens": 1400}, timeout=90)
    text = "\n".join(c.get("text", "") for m in response.get("output", []) for c in m.get("content", []) if c.get("type") == "output_text")
    if response.get("status") != "completed" or "{" not in text:
        raise ValueError("Production strategy review did not complete")
    result, _ = json.JSONDecoder().raw_decode(text[text.index("{"):])
    if type(result.get("accepted")) is not bool or not isinstance(result.get("issues"), list) or not isinstance(result.get("observations"), list):
        raise ValueError("Strategy reviewer did not return a valid decision")
    result.update(signature=signature, response_id=response.get("id"), method="Independent review of actual task, proposed strategy and evidence; not final aesthetic certification")
    save(cache, result)
    return result
