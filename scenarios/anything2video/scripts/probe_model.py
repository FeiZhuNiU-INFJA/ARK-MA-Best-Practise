#!/usr/bin/env python3
"""Bounded gateway checks; no credentials or transport URLs in reports."""
import argparse
import base64
import io
import json
from pathlib import Path
import time
import urllib.error
import urllib.request

from ma import Client


def probe(model, protocol, image=False):
    client = Client()
    # #region debug-point A:probe-start
    with __import__("contextlib").suppress(Exception): urllib.request.urlopen(urllib.request.Request(__import__("os").environ["A2V_DEBUG_URL"], data=json.dumps({"sessionId": "agent-model-trials", "runId": __import__("os").environ.get("A2V_DEBUG_RUN", "pre-fix"), "hypothesisId": "A", "location": "probe_model:entry", "msg": "[DEBUG] probe start", "data": {"model": model, "protocol": protocol, "image": image}}).encode(), headers={"Content-Type": "application/json"}), timeout=1).close()
    # #endregion
    prompt = "Call report_result with value=42. Do not answer in prose."
    schema = {"type": "object", "properties": {"value": {"type": "integer"}},
              "required": ["value"], "additionalProperties": False}
    encoded = None
    if image:
        from PIL import Image
        out = io.BytesIO()
        Image.new("RGB", (64, 64), (255, 0, 0)).save(out, format="PNG")
        encoded = base64.b64encode(out.getvalue()).decode()
        prompt = ("If the attached square is red, call report_result with value=42; "
                  "otherwise use value=0. Do not answer in prose.")
    headers = {"Authorization": "Bearer " + client.model,
               "Content-Type": "application/json"}
    if protocol == "anthropic_messages":
        endpoint = "https://www.tokenlinks.ai/v1/messages"
        headers.update({"x-api-key": client.model, "anthropic-version": "2023-06-01"})
        content = [{"type": "text", "text": prompt}]
        if encoded:
            content.append({"type": "image", "source": {"type": "base64",
                           "media_type": "image/png", "data": encoded}})
        payload = {"model": model, "max_tokens": 2048,
                   "messages": [{"role": "user", "content": content}],
                   "tools": [{"name": "report_result", "description": "Report result.",
                              "input_schema": schema}]}
    else:
        endpoint = "https://www.tokenlinks.ai/v1/responses"
        content = [{"type": "input_text", "text": prompt}]
        if encoded:
            content.append({"type": "input_image",
                            "image_url": "data:image/png;base64," + encoded})
        payload = {"model": model, "max_output_tokens": 2048,
                   "reasoning": {"effort": "high"},
                   "input": [{"role": "user", "content": content}],
                   "tools": [{"type": "function", "name": "report_result",
                              "description": "Report result.",
                              "parameters": schema, "strict": True}]}
    result = {"model": model, "protocol": protocol, "endpoint": endpoint,
              "input": "inline_image_and_tool" if image else "text_and_tool",
              "time": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    start = time.monotonic()
    try:
        req = urllib.request.Request(endpoint, data=json.dumps(payload).encode(),
                                     headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=45) as response:
            data = json.load(response)
            result["http_status"] = response.status
        # #region debug-point C:probe-response
        with __import__("contextlib").suppress(Exception): urllib.request.urlopen(urllib.request.Request(__import__("os").environ["A2V_DEBUG_URL"], data=json.dumps({"sessionId": "agent-model-trials", "runId": __import__("os").environ.get("A2V_DEBUG_RUN", "pre-fix"), "hypothesisId": "C", "location": "probe_model:response", "msg": "[DEBUG] probe response", "data": {"model": model, "status": result["http_status"], "seconds": round(time.monotonic()-start, 3)}}).encode(), headers={"Content-Type": "application/json"}), timeout=1).close()
        # #endregion
        calls = data.get("content", []) if protocol == "anthropic_messages" else data.get("output", [])
        result["returned_model"] = data.get("model")
        result["tool_calls"] = [
            {"name": item.get("name"),
             "arguments": item.get("input", item.get("arguments"))}
            for item in calls if item.get("type") in ("tool_use", "function_call")]
        result["passed"] = any(
            call["name"] == "report_result" and
            (json.loads(call["arguments"]) if isinstance(call["arguments"], str)
             else call["arguments"]) == {"value": 42}
            for call in result["tool_calls"])
        result["response_status"] = data.get("status", data.get("stop_reason"))
    except urllib.error.HTTPError as exc:
        result.update(http_status=exc.code, passed=False,
                      error=client.clean(exc.read().decode())[:1800])
    except Exception as exc:
        result.update(passed=False, error=client.clean(str(exc))[:1800])
    result["seconds"] = round(time.monotonic() - start, 2)
    # #region debug-point D:probe-result
    with __import__("contextlib").suppress(Exception): urllib.request.urlopen(urllib.request.Request(__import__("os").environ["A2V_DEBUG_URL"], data=json.dumps({"sessionId": "agent-model-trials", "runId": __import__("os").environ.get("A2V_DEBUG_RUN", "pre-fix"), "hypothesisId": "D", "location": "probe_model:result", "msg": "[DEBUG] probe result", "data": result}).encode(), headers={"Content-Type": "application/json"}), timeout=1).close()
    # #endregion
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--protocol", choices=["anthropic_messages", "openai_responses"],
                        required=True)
    parser.add_argument("--image", action="store_true")
    parser.add_argument("--output")
    args = parser.parse_args()
    result = probe(args.model, args.protocol, args.image)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(text + "\n")
    print(text)
