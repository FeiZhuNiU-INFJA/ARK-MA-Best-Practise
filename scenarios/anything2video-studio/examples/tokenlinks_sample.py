import json
import operator

from openai import OpenAI


def calculator(operation, a, b):
    """执行模型请求的四则运算。"""
    operations = {
        "add": operator.add,
        "subtract": operator.sub,
        "multiply": operator.mul,
        "divide": operator.truediv,
    }
    if operation not in operations:
        raise ValueError(f"不支持的运算：{operation}")
    if type(a) not in (int, float) or type(b) not in (int, float):
        raise ValueError("a 和 b 必须是数字")
    return operations[operation](a, b)


tools = [
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": "计算两个数字的加、减、乘、除；复杂计算可分多次调用。",
            "strict": True,
            "parameters": {
                "type": "object",
                "properties": {
                    "operation": {
                        "type": "string",
                        "enum": ["add", "subtract", "multiply", "divide"],
                        "description": "运算类型",
                    },
                    "a": {"type": "number", "description": "第一个数字"},
                    "b": {"type": "number", "description": "第二个数字"},
                },
                "required": ["operation", "a", "b"],
                "additionalProperties": False,
            },
        },
    }
]

client = OpenAI(
    base_url="https://www.tokenlinks.ai/v1",
    api_key="sk-sRmaUlI4OvO6EKj5bgOT1p3FSMajVm1fGwajoF2GmGYqP9kh",
)

messages = [
    {
        "role": "user",
        "content": "请使用计算器工具计算 (12.5 + 7.5) * 3，并用中文告诉我结果。",
    },
]

# 模型提出工具调用，本地执行，再将结果回传给模型；支持连续多轮调用。
for step in range(5):
    resp = client.chat.completions.create(
        model="gpt-6.2-astra",
        messages=messages,
        tools=tools,
        # 第一轮要求调用工具，后续由模型决定继续调用还是给出最终回答。
        tool_choice="required" if step == 0 else "auto",
    )
    message = resp.choices[0].message
    messages.append(message.model_dump(exclude_none=True))

    if not message.tool_calls:
        print(message.content)
        break

    for tool_call in message.tool_calls:
        try:
            if tool_call.function.name != "calculator":
                raise ValueError(f"未知工具：{tool_call.function.name}")
            arguments = json.loads(tool_call.function.arguments)
            result = calculator(**arguments)
            tool_result = json.dumps(
                {"result": result}, ensure_ascii=False, allow_nan=False
            )
        except (ValueError, TypeError, ZeroDivisionError, OverflowError) as exc:
            # 工具执行失败也回传结果，让模型可以调整参数或解释错误。
            tool_result = json.dumps({"error": str(exc)}, ensure_ascii=False)

        print(f"工具调用：{tool_call.function.name}({tool_call.function.arguments})")
        print(f"工具结果：{tool_result}")
        messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": tool_result,
            }
        )
else:
    raise RuntimeError("工具调用超过最大轮数（5），未获得最终回答"