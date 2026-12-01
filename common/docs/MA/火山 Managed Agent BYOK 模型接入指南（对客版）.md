# 火山 Managed Agent BYOK 模型接入指南（对客版）

> 核对日期：2026-12-01。Agent / Session 通用流程对照公开 API；BYOK 的 Provider 注册、
> Direct 模型字段与凭证透传规则沿用已确认的邀测接入口径，具体可用范围以接入阶段约定为准。

## 1. 需要准备什么

### 1.1 Direct 模式说明

| 模式 | 适用情况 | 客户需提供 |
| --- | --- | --- |
| Direct | 客户已有 OpenAI/Anthropic 兼容的模型 Endpoint，希望由 Gateway 直接转发请求。仅支持 `anthropic_messages` 和 `openai_chat_completions` 两种协议。 | - 模型 Endpoint<br>- 模型 ID 与 Provider 名称<br>- 模型协议<br>- 模型鉴权 Header 完整值 |

### 1.2 准备接入步骤

**For 销售、行解、产解**

1. 提供要开白的火山账号，以及约定的 Provider name。

   `provider` 是客户与平台在接入前约定并注册的模型网关或模型平台标识，用于识别请求来源并匹配相应的访问权限。只有请求中填写的 `provider` 与已注册名称一致时，Managed Agent 才能访问对应的模型服务；即使使用相同的 `base_url`，未注册或填写错误的 `provider` 也无法访问。因此，`provider` 不是可随意填写的备注字段，请使用接入阶段双方确认的名称。

2. 填写邀测申请，待审批通过后功能即可使用：  
   <https://www.doubao.com/share/base/form/shrcnKcGA2kXgqH6sgyCLcT8jkh>

## 2. 如何使用（重点）

### 2.1 步骤 1：创建 Agent

请将占位符替换为客户实际信息，并根据底层模型真实能力填写 `token_limits`。

先配置方舟 API 地址与平台凭证。`ARK_BASE_URL` 已包含 `/api/v3`，后续不要重复拼接：

```bash
export ARK_BASE_URL="https://ark.cn-beijing.volces.com/api/v3"
export ARK_API_KEY="<your-ark-api-key>"
```

子账号需具备 `ArkAgentDevAccess` 或更高权限；按项目隔离时还需
`ArkGlobalInitAccess` 和项目级 `ArkAgentDevAccess`。仅有 `ArkAgentDevAccess`
不能创建或查看 API Key 明文，应联系账号管理员获取。

创建 Direct 模式 Agent：

```bash
curl --silent --show-error \
  --request POST "${ARK_BASE_URL}/agents" \
  --header "Authorization: Bearer ${ARK_API_KEY}" \
  --header "Content-Type: application/json" \
  --data-binary '{
    "name": "my-agent-direct",
    "base_agent": "ark_agent_preview",
    "model": {
      "id": "<your-model-id>",
      "provider": "<your-provider-name>",
      "service_tier": "default",
      "base_url": "https://<your-model-endpoint>/v1/chat/completions",
      "protocol": "openai_chat_completions",
      "token_limits": {
        "context_window": 128000,
        "max_input_token_length": 128000,
        "max_output_token_length": 4096
      }
    },
    "mcp_servers": [],
    "tools": [],
    "skills": [],
    "tags": []
  }'
```

`model` 参数说明：

`base_agent` 是可选字段；通用 Agent 默认 `ark_agent_preview`。示例中的 JSON 不支持注释。
`model.base_url` 是客户模型的完整接口地址，与方舟平台的 `ARK_BASE_URL` 是两个独立配置。

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `id` | 是 | 客户模型的实际模型 ID，须与该 Endpoint 接受的模型标识一致。 |
| `provider` | 是 | 模型服务提供方或客户网关的名称，用于标识模型来源和定位问题；按客户实际约定填写。 |
| `service_tier` | 否 | 模型服务层级。网关不支持可不填。 |
| `base_url` | 是 | 客户模型的完整服务地址，必须可由公网 Gateway 访问，并与 `protocol` 对应。 |
| `protocol` | 是 | 客户模型接口采用的协议，必须与 Endpoint 的请求、响应、Tool Call 和 SSE 格式一致。仅支持 `anthropic_messages` 和 `openai_chat_completions` 两种协议。 |
| `token_limits` | 是 | 必须显式填写模型的 Token 能力：`context_window` 为上下文窗口，`max_input_token_length` 为最大输入长度，`max_output_token_length` 为最大输出长度。三个值均须为大于 0 的整数，并按底层模型真实能力填写。 |

创建成功后，保存返回体中的 `id`：

```bash
export AGENT_ID="<上一步返回的 agent id>"
```

### 2.2 步骤 2：创建 Session

可直接使用方舟预置的代码执行场景模板，无需先创建 Environment：

```bash
export ENVIRONMENT_ID="env_preset_code-runner"
```

需要自定义依赖、网络或产物存储时，先按 [配置云环境](https://ark.volcengine.com/region:cn-beijing/docs/configure-cloud-environment)
创建 Environment，再将上述变量替换为其 ID。`environment_id` 同时接受用户 Environment ID
和预置场景模板 ID，创建 Session 时冻结实际版本与配置；预置 ID 不能写进 `config.template_id`。

创建会话时引用 Agent，并选择运行环境。当前公开接口使用 `agent` 引用字段：

```bash
curl --silent --show-error \
  --request POST "${ARK_BASE_URL}/sessions" \
  --header "Authorization: Bearer ${ARK_API_KEY}" \
  --header "Content-Type: application/json" \
  --data-binary "{\"agent\": \"${AGENT_ID}\", \"environment_id\": \"${ENVIRONMENT_ID}\"}"
```

创建成功后，保存返回体中的 `id`：

```bash
export SESSION_ID="<上一步返回的 session id>"
```

### 2.3 步骤 3：发送消息（重点）

调用 Send events 接口时，需要带上网关支持的 API key。

发送消息（Direct）：

```bash
export TURN_ID="req_$(date +%s)"
export MODEL_AUTH_KEY="Bearer <your-model-token>"

curl --silent --show-error \
  --request POST "${ARK_BASE_URL}/sessions/${SESSION_ID}/events" \
  --header "Authorization: Bearer ${ARK_API_KEY}" \
  --header "Content-Type: application/json" \
  --header "X-Client-Request-Id: ${TURN_ID}" \
  --header "X-Request-Id: ${TURN_ID}" \
  --header "X-User-Model-Header-Authorization: ${MODEL_AUTH_KEY}" \
  --data-binary '{
    "events": [{
      "type": "user.message",
      "content": [{"type": "text", "text": "你好"}]
    }]
  }'
```

### 2.4 步骤 4：查询事件流并验证输出

消息提交成功后，Agent Loop 异步运行。调用以下接口查询模型输出、工具调用和最终回答：

```bash
curl --silent --show-error \
  --request GET "${ARK_BASE_URL}/sessions/${SESSION_ID}/events" \
  --header "Authorization: Bearer ${ARK_API_KEY}"
```

正常情况下，历史中会出现完整的 `agent.message`、工具调用和 Session 状态事件。

以上 GET 返回已持久化的事件历史；多页结果将返回的 `next_page` 原样传入下一次请求的 `page` 参数。
`event_start` / `event_delta` 预览帧不写入历史。需要实时增量时，应在步骤 3 发送消息前，
先订阅 `GET /sessions/${SESSION_ID}/events/stream` 并等待 `: ready`；断线后先重建流，再补查历史。

提交成功的 HTTP 200 只表示事件已受理。再查询 Session 状态：

```bash
curl --silent --show-error \
  --request GET "${ARK_BASE_URL}/sessions/${SESSION_ID}" \
  --header "Authorization: Bearer ${ARK_API_KEY}"
```

正常完成应满足 `status: "idle"` 且 `stop_reason.type: "end_turn"`；
`requires_action` 表示仍需处理工具确认或外部工具结果，不能当作任务成功。

## 3. 注意事项

### 3.1 Provider

`provider` 是客户与平台在接入前约定并注册的模型网关或模型平台标识，用于识别请求来源并匹配相应的访问权限。

只有请求中填写的 `provider` 与已注册名称一致时，Managed Agent 才能访问对应的模型服务；即使使用相同的 `base_url`，未注册或填写错误的 `provider` 也无法访问。因此，`provider` 不是可随意填写的备注字段，请使用接入阶段双方确认的名称。

例如双方在接入阶段已注册 `modelcenter_A`，请求中就填写 `provider: "modelcenter_A"`。

### 3.2 鉴权与 Header 规则

- 区分两类凭证：
  - `Authorization: Bearer ${ARK_API_KEY}` 用于方舟平台鉴权。
  - `X-User-Model-Header-*` 用于向客户模型服务传递请求级凭证。
- 按请求传递：客户模型凭证仅放在消息请求 Header 中，不要写入 Agent 或 Session 的持久配置。
- Header 转换：`X-User-Model-Header-<原始 Header 名>` 校验通过后会去掉前缀，并以原始 Header 名转发给客户模型服务。

🔑 通用透传规则：客户 Gateway 需要哪个鉴权 Header，就把该 Header 的原始名称拼接到 `X-User-Model-Header-` 后。Runtime 校验通过后移除该前缀，并将 Header 名和值原样转发；不会改名、补充 `Bearer` 或解析凭证内容。需要多个 Header 时，每个 Header 分别按此规则传入。

示例：客户 Gateway 使用 `openai-apikey` 鉴权。

- 客户 Gateway 期望收到：`openai-apikey: ${MODEL_API_KEY}`
- 调用 Events API 时传入：`X-User-Model-Header-openai-apikey: ${MODEL_API_KEY}`
- Runtime 去掉前缀后，实际转发：`openai-apikey: ${MODEL_API_KEY}`

同理，如果客户 Gateway 要求 `Authorization: Bearer xxx`，则传入 `X-User-Model-Header-Authorization: Bearer xxx`。

这里的 `Authorization` 属于客户模型凭证，与方舟平台鉴权使用的 `Authorization: Bearer ${ARK_API_KEY}` 相互独立。

### 3.3 Token 参数必须真实有效

💡 Direct 模式属于非 Ark Provider。创建或更新 Agent 时必须显式提供 `model.token_limits`；`context_window`、`max_input_token_length`、`max_output_token_length` 均须为大于 0 的整数，并按底层模型真实能力填写。

> 注：部分内容由豆包工作 AI 生成。

## 4. 核对来源

- [创建智能体](https://ark.volcengine.com/region:cn-beijing/docs/create-agent-api)：通用 Agent 字段与基础类型。
- [创建会话](https://ark.volcengine.com/region:cn-beijing/docs/create-session-api)：`agent` 与 Environment 绑定方式。
- [Session 事件流](https://ark.volcengine.com/region:cn-beijing/docs/session-event-stream)：事件提交、实时流、历史补查与完成判据。
- [查询会话事件列表](https://ark.volcengine.com/region:cn-beijing/docs/list-events-api)：历史事件的分页参数。
- [管理 Session](https://ark.volcengine.com/region:cn-beijing/docs/manage-session)：状态及数据保留规则。
