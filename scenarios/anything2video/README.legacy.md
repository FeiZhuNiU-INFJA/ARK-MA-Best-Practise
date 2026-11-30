# anything2video 运行与 API 调用说明

本目录复刻自[飞书交接文档](https://bytedance.larkoffice.com/docx/Un1xdI3PgoyGsqxmBHLc9GNAnXb)中的 `anything2video-运行调用包-20261119.zip`，包含完整客户端、系统提示词与 11 个视频技能。以下实测结论和 `test-evidence.json` 来自原交接包。

本地 Python 客户端会自动加载本目录的 `.env`，从其他工作目录执行也生效；终端已设置的同名环境变量优先。你的方舟与飞书变量已保留，交接包授权共享的两类模型密钥已写入同一个 `.env`。代码与模板中只保留占位值。飞书变量用于消息 Gateway 和读取交接文档；视频生产仍由方舟 MA 执行。

在本目录启动独立部署：

```bash
python3 scripts/ma.py deploy
python3 scripts/ma.py audit
python3 scripts/ma.py run \
  --brief '做一段10秒跑鞋广告，节奏利落，中文字幕和声音。' \
  --timeout 2400
```

`deploy` 会在你的方舟账号创建技能、环境和 Agent，并保存 `config/deployment.json`。本目录已完成独立部署和沙箱工具验收，资源 ID 与验证范围见文末；完整广告仍需单独验收。

本地复刻已验证：18 个 Python 文件与全部 JSON 的语法检查、6 个命令入口、跨工作目录 `.env` 加载、终端变量优先级、模型密钥按渠道选择，以及方舟 MA Agent 列表的真实只读请求。系统提示词和 11 个技能与原包逐字节一致；上述检查不代表成片验收。

## 实测结论与适用范围

2026-11-19 22:27，TokenLinks 恢复后，现有完整 anything2video Agent 创建新会话并执行 Bash，输出 TOKENLINKS_STUDIO_OK，随后以 end_turn 正常结束。另一会话执行沙箱网络请求也通过，HTTP 200。这两项证明主模型与 MA 工具循环可用；本轮没有重新生成并验收一条完整广告。

OpenRouter 官方接口的直接 Responses 调用已通过；同一官方渠道接入 MA 的会话仍返回 model_request_failed / provider 问题。交接包因此默认采用已实测通过的 TokenLinks。原交接包的既有 Agent 默认仍为官方渠道，调用该 Agent 时必须带 TokenLinks 覆写文件。本次独立部署默认已绑定 TokenLinks。

用户所说的“openlink”在这里对应两个不同服务：TokenLinks 转发渠道，以及 OpenRouter 官方渠道。provider=openrouter 是 MA 适配标识，实际请求地址与密钥决定访问及计费渠道。

> 推荐运行路径：方舟 MA + TokenLinks GPT-6.2-Sol。模型调用通过不等于完整成片验收通过。

| 验证项 | 结果 | 证据 |
| --- | --- | --- |
| 完整 Agent → TokenLinks → Bash | 通过 | sesn-20261119142648-efnm7j4ahw；TOKENLINKS_STUDIO_OK；end_turn |
| MA 沙箱联网 | 通过 | sesn-20261119114100-ffanpgcqx6；SANDBOX_OPENROUTER_HTTP200 |
| OpenRouter 官方直接模型调用 | 通过 | 已完成认证、余额查询、Responses 函数调用及流式调用 |
| MA → OpenRouter 官方 | 尚未通过 | sesn-20261119110630-j58edbkz1q；provider 请求失败 |

## 接口、模型与凭证

运行需要两层授权：ARK_API_KEY 访问方舟 MA、云环境、文件及多模态工具；TOKENLINKS_API_KEY 或 OPENROUTER_API_KEY 授权外部主模型。密钥统一保存在不入库的 `.env` 中，ARK_API_KEY 由接收者提供其有权限的方舟平台密钥。

方舟平台密钥还需具备 MA 使用权限，并有相应模型与环境资源的额度。只有外部模型密钥，无法独立使用 MA 视频生成流程。

| 用途 | 完整端点 / 配置 | 模型 / 授权 |
| --- | --- | --- |
| 方舟 MA | https://ark.cn-beijing.volces.com/api/v3 | Authorization: Bearer $ARK_API_KEY |
| TokenLinks 主模型（推荐） | https://www.tokenlinks.ai/v1/responses | gpt-6.2-sol；TOKENLINKS_API_KEY |
| OpenRouter 官方主模型 | https://openrouter.ai/api/v1/responses | openai/gpt-6.2-sol；OPENROUTER_API_KEY |
| MA 外部模型请求头 | X-User-Model-Header-Authorization: Bearer 模型密钥 | 与 Authorization 的平台密钥不同 |
| 图像模型 | MA image_generate 工具绑定 | doubao-seedream-5-5-261028 |
| 视频模型 | MA video_generate 工具绑定 | doubao-seedance-2-5-260628 |
| 云计算环境 | cloud / spec=8x | 16 vCPU / 32 GiB；Blender、FFmpeg、Pillow、NumPy、OpenCV |

## 密钥配置

TokenLinks 与 OpenRouter 密钥分别用于对应渠道。本目录 `.env` 已配置交接包中的共享模型密钥；`.env.shared.example` 是去敏模板，转发项目时接收者应自行填写其有权限的密钥。

```bash
# .env 示例，以下均为占位值。
export ARK_API_KEY='REPLACE_WITH_YOUR_AUTHORIZED_ARK_KEY'
export TOKENLINKS_API_KEY='REPLACE_WITH_YOUR_TOKENLINKS_API_KEY'
export OPENROUTER_API_KEY='REPLACE_WITH_YOUR_OPENROUTER_API_KEY'
```

## 解压与部署：推荐独立账号运行

本地使用 macOS 或 Linux、Python 3.10+。MA 客户端只用 Python 标准库；云端环境部署会安装渲染依赖。若在本地验收成片，需另外安装 FFmpeg、ffprobe。Windows 可用 WSL。

在终端进入 anything2video 目录，确认 `.env` 中包含有权限的方舟平台密钥与模型密钥。Python 客户端自动加载 `.env`；以下命令都在项目根目录执行。

deploy 会在当前方舟账号下上传 11 个技能、创建云环境与 Agent，并保存 config/deployment.json；独立部署默认使用 TokenLinks，不需要访问原账号。首次环境创建耗时取决于平台初始化进度。

```bash
python3 scripts/ma.py deploy
python3 scripts/ma.py audit
```

## 复用原交接部署：先确认账号资源权限

原交接 Agent：agent-20261118033809-mkssun2gad；环境：env-20261118033739-gwwi318rrv；交接包实测使用 Agent 版本 22。跨账号不能仅凭 ID 使用这些资源，ARK_API_KEY 必须有访问权限。

在未部署的新解压目录执行 bind_existing.py。它先读取 Agent 与环境以核验访问，再保存当前版本；不会上传或修改云端资源。这个模式只用于复用运行，后续更新请使用独立部署的完整状态。

原交接 Agent 默认为官方 OpenRouter；复用它时每个新任务都显式传 --model-config config/model-tokenlinks-sol.json，使用已验证的渠道。改变默认配置或换密钥不会改变已创建会话的模型快照。本次独立部署无需该覆写。

```bash
python3 scripts/bind_existing.py
python3 scripts/ma.py run \
  --model-config config/model-tokenlinks-sol.json \
  --brief '做一段30秒产品广告，前5秒展示核心卖点，中文字幕和声音。'
```

## 最小运行与素材输入

一句自然语言需求即可发起生产。未指定广告时长时默认 30 秒；--asset 可重复，支持图片、视频、音频、文本。单文件本地上传上限 512 MiB，单会话最多 100 个素材；更大文件需要已授权的 TOS 输入资源。

同步 run 监听事件、自动答复生产计划与工具确认，并在回合结束后检查交付文件，最多执行配置次数的修复。真实广告耗时依赖素材数量、生成模型及镜头复杂度，不能用本轮 Bash 测试时延估算。

```bash
# 纯文本
python3 scripts/ma.py run \
  --model-config config/model-tokenlinks-sol.json \
  --brief '做一段10秒跑鞋广告，节奏利落，中文字幕和声音。' \
  --timeout 2400

# 多素材：替换为你的实际文件路径
python3 scripts/ma.py run \
  --model-config config/model-tokenlinks-sol.json \
  --brief '以产品图保持外观，参考原视频动作节奏，做30秒真人质感广告。' \
  --asset '/path/to/product.jpg' \
  --asset '/path/to/reference.mp4' \
  --asset '/path/to/product-facts.txt'
```

## 异步提交、查看状态与恢复

--detach 只提交一次并返回 session_id；后台 MA 会话在遇到工具确认时需要客户端答复，必须持续运行 ma_watch.py 或同等事件处理器。观察器自动答复生产计划和工具确认；end_turn 仅表示回合结束，仍需 finish 检查成片交付。

SSE 断线或观察超时不意味着云端任务失败。保留 session_id，恢复监听同一会话，避免重新创建任务产生重复生成。--model-config 只用于新会话，不能与 --session 一起改变已有模型快照。

停止任务时向 /sessions/{session_id}/events 提交 user.interrupt；仅关闭本地观察进程不会停止云端。遇到模型余额、渠道或授权问题先修复原因，再判断是否续跑原会话；只有确需换模型快照时才创建新会话。

```bash
python3 scripts/ma.py run \
  --model-config config/model-tokenlinks-sol.json \
  --brief '做一段30秒产品广告' --detach

# 以下 SESSION_ID 替换为上一步实际返回值
python3 scripts/ma_watch.py --session SESSION_ID --timeout 2400
python3 scripts/ma.py status --session SESSION_ID
python3 scripts/ma.py finish --session SESSION_ID --timeout 2400

# 同步模式中断线后恢复监听；不附带新的 brief
python3 scripts/ma.py run --session SESSION_ID --timeout 2400
```

## 下载成片与本地验收

成功交付应包含 final.mp4、storyboard.png、contact-sheet.jpg、manifest.json、verification.json、source.zip、delivery.json。download 按 delivery.json 下载正式文件，并生成下载清单；--include-auxiliary 可下载诊断和素材阶段文件。

本地 verify_run.py 检查解码、时长、画幅、帧数、音轨、镜头连续性、清单与源文件哈希；还要人工或视频审查检查人物、动作逻辑、字体、参考一致性。仅 end_turn 或模型自报完成不能判定成片通过。

```bash
python3 scripts/ma.py download --session SESSION_ID --output outputs/demo
python3 scripts/verify_run.py outputs/demo
```

## 原生 HTTP 接口：创建会话

POST /sessions 创建会话，JSON 的 agent_with_overrides 覆写主模型。下面 JSON 复用现有资源；独立部署请改为 config/deployment.json 内的 agent_id、agent_version 和 environment_id。

MA 的 model.base_url 必须填写完整的 /responses 端点，protocol=openai_responses、reasoning_effort=high。不能只改 ID 而沿用另一种协议。

```json
{
  "agent": {
    "type": "agent_with_overrides",
    "id": "agent-20261118033809-mkssun2gad",
    "version": 22,
    "model": {
      "id": "gpt-6.2-sol",
      "provider": "openrouter",
      "base_url": "https://www.tokenlinks.ai/v1/responses",
      "protocol": "openai_responses",
      "reasoning_effort": "high"
    }
  },
  "environment_id": "env-20261118033739-gwwi318rrv",
  "title": "anything2video API run",
  "resources": []
}
```

```bash
# 原生 curl 不会自动加载 .env，需要在终端导出环境变量。
set -a
source .env
set +a
export MA_BASE='https://ark.cn-beijing.volces.com/api/v3'
curl -sS "$MA_BASE/sessions" \
  -H "Authorization: Bearer $ARK_API_KEY" \
  -H "X-User-Model-Header-Authorization: Bearer $TOKENLINKS_API_KEY" \
  -H 'Content-Type: application/json' \
  --data-binary @examples/create-session.json
```

## 原生 HTTP 接口：提交事件与处理工具循环

创建后读取会话快照，取 agent.system；再 POST /sessions/{session_id}/events 提交 user.message 与 system.message。当前客户端显式注入本轮 system.message，使完整技能路由与交付规则在运行时生效。ZIP 的 examples/invoke_api.py 已实现这两步。

监听 GET /sessions/{session_id}/events/stream（Accept: text/event-stream），或分页 GET /sessions/{session_id}/events?limit=40&order=desc。遇到 session.status_idle 且 stop_reason.type=requires_action，按 event_ids 定位待确认工具调用，提交对应 user.tool_result 或 user.custom_tool_result。现成的 ma_watch.py 与 production_gate.py 负责这部分；单条 curl 不构成完整自动生产客户端。

status_idle/end_turn 后检查已注册文件与 verification.json；session.error、retries_exhausted 或 terminated 需要保存错误并恢复。HTTP 超时后的事件写入不要直接重发，先查询持久事件确认是否已写入。

```bash
# version 按实际绑定或部署结果填写
python3 examples/invoke_api.py \
  --agent-id agent-20261118033809-mkssun2gad \
  --agent-version 22 \
  --environment-id env-20261118033739-gwwi318rrv \
  --brief '做一段10秒产品广告，中文字幕和声音。'
python3 scripts/ma_watch.py --session SESSION_ID --timeout 2400
python3 scripts/ma.py finish --session SESSION_ID

# 查询持久事件
curl -sS "$MA_BASE/sessions/$SESSION_ID/events?limit=40&order=desc" \
  -H "Authorization: Bearer $ARK_API_KEY" \
  -H "X-User-Model-Header-Authorization: Bearer $TOKENLINKS_API_KEY"

# 主动停止云端任务
curl -sS "$MA_BASE/sessions/$SESSION_ID/events" \
  -H "Authorization: Bearer $ARK_API_KEY" \
  -H "X-User-Model-Header-Authorization: Bearer $TOKENLINKS_API_KEY" \
  -H 'Content-Type: application/json' \
  --data '{"events":[{"type":"user.interrupt"}]}'
```

## 直接调用 TokenLinks / OpenRouter 模型

只需主模型推理时，可以绕过 MA 直接请求 Responses；这不包括云端工具、素材上传和视频生产。两个渠道的模型 ID 不同，密钥也不互通。官方直接调用已通过，但 MA 官方路径仍需排查。

```bash
# TokenLinks
curl -sS 'https://www.tokenlinks.ai/v1/responses' \
  -H "Authorization: Bearer $TOKENLINKS_API_KEY" \
  -H 'Content-Type: application/json' \
  --data '{"model":"gpt-6.2-sol","input":"仅回复 TOKENLINKS_OK","max_output_tokens":128,"reasoning":{"effort":"high"}}'

# OpenRouter 官方
curl -sS 'https://openrouter.ai/api/v1/responses' \
  -H "Authorization: Bearer $OPENROUTER_API_KEY" \
  -H 'Content-Type: application/json' \
  --data '{"model":"openai/gpt-6.2-sol","input":"仅回复 OPENROUTER_OK","max_output_tokens":128,"reasoning":{"effort":"high"}}'
```

## 常见问题与交接包内容

| 现象 / 文件 | 处理 / 用途 |
| --- | --- |
| 401 / 403 | 检查平台与模型两类密钥、请求头及当前账号对 MA / Agent / 环境的访问权限 |
| 余额不足 / no available channel / 503 | 检查实际 endpoint 对应渠道的余额和模型分组；provider 名称不代表官网计费 |
| 官方直调正常，MA model_request_failed | 当前仍未通过；新会话使用 TokenLinks 覆写 |
| idle / requires_action | 保持 ma_watch.py 运行，自动处理生产计划和工具确认 |
| end_turn 但缺成片 | 运行 finish；检查 delivery_complete 与 gaps，必要时下载辅助文件排查 |
| scripts/ | 部署、运行、异步观察、文件下载、生产校验客户端 |
| prompts/ + .trae/skills/ | 完整系统提示词与 11 个独立视频技能 |
| config/ | 默认 TokenLinks Agent、云环境、两种渠道模型覆写 |
| .env / .env.shared.example | 本地密钥配置（不入库）/ 去敏模板 |
| examples/ + test-evidence.json | 最小需求、原生 API 示例、本轮去敏实测事件 |

## 交付与运行建议

接收者用自己的方舟 MA 账号独立部署，是最容易复现的路径；有原账号资源权限时，可绑定现有 Agent 并显式覆写 TokenLinks。先确认主模型工具循环，再跑一条短广告，最后下载并核验交付文件。

本目录包含完整调用包，实际密钥保存在 `.env`。原交接材料确认的是 TokenLinks 的 MA 工具链恢复可用；OpenRouter 官方在 MA 内仍未通过，完整广告质量仍以每次成片验收为准。

> 可转发交接：复制项目 → 配置 .env → deploy → run → download → verify。

## 交互式项目全景

打开 [panorama.html](panorama.html)，查看运行架构、制作路线、事件闭环、11 个 Skill、共享契约和交付边界。点击节点展开职责和原始源码片段；HTML 不依赖网络，可单独转发。

源码更新后，运行 `python3 scripts/build_panorama.py` 刷新内嵌证据；`python3 scripts/build_panorama.py --check` 检查文件快照是否过期。此图描述源码与交接证据，不展示实时会话状态。

## 飞书 Bot Gateway

入口：[scripts/feishu_gateway.py](scripts/feishu_gateway.py)。使用官方 `lark-channel-sdk` 长连接，无需公网回调服务器。依赖与状态均在本目录中，不依赖其他 case。

在本目录执行：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-gateway.txt
.venv/bin/python scripts/feishu_gateway.py --check
.venv/bin/python scripts/feishu_gateway.py
```

读取现有 `.env` 的 `FEISHU_APP_ID`、`FEISHU_APP_SECRET`、`ARK_API_KEY` 与 `TOKENLINKS_API_KEY`，以及 `config/deployment.json` 的 Agent 版本、环境 ID。终端同名变量优先。`--check` 只认证和读取资源；`--connect-test` 验证长连接就绪后退出。可选 `A2V_ALLOWED_OPEN_IDS=ou_xxx,ou_yyy` 限制调用人，默认处理 Bot 实际收到的所有用户消息。

| 飞书动作 | Gateway 行为 |
| --- | --- |
| 新消息 | 在该消息下回复并开启话题，建立独立 MA 会话 |
| 话题内继续发送 | 沿用会话，依次处理；普通聊天中的下一条新消息仍创建新话题 |
| 图片、视频、音频、文件 | 下载素材，通过 MA Files API 挂载到会话；只有素材时先询问需求 |
| MA 回复增量、状态变化 | 更新本轮同一张进度卡片，默认最多每 1.5 秒一次，15 秒刷新耗时 |
| 工具调用与结果 | 展示工具名、描述、执行中/完成/失败；卡片保留最近 12 次调用 |
| 生产计划与生成确认 | 复用 `production_gate.py` 自动检查与答复 |
| 视频生产结束 | 校验正式交付，最多补齐两轮，再从 `delivery.json` 下载；MP4 回传为带封面的视频，超过 30 MB 自动生成完整时长的压缩播放版，PNG/JPG 回传为图片，其余作为附件 |
| `/status`、`/files`、`/stop`、`/resume`、`/help` | 查看、补发已验收交付、停止、恢复事件观察、帮助 |

`/stop` 会发送 `user.interrupt`；关闭本地 Gateway 不会停止云端任务。`.gateway/state.sqlite3` 保存消息去重、话题别名、会话、提交阶段和文件回传记录，重启可继续观察和回传。SSE 重连先订阅再补查历史，按事件 ID 去重。提交响应超时时先查已受理事件，不自动重发无法确认的请求。

`.gateway/` 内含私有任务状态、素材和下载文件，已加入 `.gitignore`。超过飞书 30 MB 上传限制的原文件保留在 `.gateway/outputs/<触发消息 ID>/`，不计入已发送文件；Gateway 校验文件归属后，将方舟文件存储的 HTTPS 下载链接作为独立卡片发回原话题。链接有时效，`/files` 可重新获取仍在保存期内的文件链接。这是方舟托管的临时存储，长期固定链接需另接用户自己的 TOS 桶。

对于超限 MP4，Gateway 使用本地 `ffmpeg` 和 `ffprobe` 生成压缩播放版，保留完整时长、分辨率、帧率和声音；上传前校验实际大小与音画规格。播放版及编码日志保存在该任务的 `.feishu-preview/`，不覆盖原片。播放版发送状态单独记录，`/files` 可补发；编码或上传失败会明确提示并继续回传其他文件。需要观察更长任务可设置 `--timeout 14400`，调整卡片刷新可设置 `--interval 2`。

飞书话题标识 `omt_...` 只用于关联会话，回复 API 使用真实消息标识 `om_...`。SDK 的 `raw` 是平铺消息对象，Gateway 从中读取 `root_id`，并记录回复结果 `data.thread_id`，确保话题续聊与交付留在正确位置。卡片将 `<display>/mnt/session/outputs/...</display>` 和沙箱路径改为文件名提示，实际内容通过本话题的视频、图片或附件消息查看。

飞书应用需启用机器人能力，选择“使用长连接接收事件”，订阅 `im.message.receive_v1`。申请 `im:message`、`im:message:send_as_bot`、`im:message:update`、`im:resource`；要接收群内所有用户消息，还需 `im:message.group_msg`。发布应用版本，并将 Bot 加入目标群；此入口用普通交互卡片原地更新，不依赖 CardKit 或卡片按钮回调。

验证：

```bash
.venv/bin/python -m unittest discover -s tests -v
# 可选真实 MA 测试：创建一个会话，仅调用 Bash，不发送飞书消息，不生成媒体。
.venv/bin/python tests/gateway_smoke.py
```

2026-11-20 当前配置的真实验证结果：飞书认证、长连接和 MA Bash 测试通过；MA 会话 `sesn-20261120033106-sljm1m5lz2` 返回 `A2V_GATEWAY_OK` 并正常 `end_turn`。真实 `event_delta.delta` 使用 `content_delta`，文本位于 `content.text`，块序号位于 `delta.index`；解析器已按此结构验证逐步显示文本。28 项离线测试通过，包含超限视频播放版、原片保留、`/files` 补发、编码失败处理，以及下载链接的会话归属和 HTTPS 校验。

两条真实牛奶广告任务的交付已在原话题补发，修复了将话题 ID 当成消息 ID、所有媒体作为普通附件发送的问题。成片改为带封面的视频，分镜和联系表改为图片，卡片移除沙箱路径。最新任务有一个 33 MB 的源码包超出飞书上传上限，完整七项文件已按下载哈希核对并导出到 [outputs/bright-dairy-20261120/](outputs/bright-dairy-20261120/)，可在开发工作区直接下载。详见 [config/gateway-verification.json](config/gateway-verification.json)。

60 秒跑鞋广告的原片和源码包均超限，已补发约 27 MiB 的完整播放版。飞书消息读回确认它是原话题中带封面的视频；本地整片解码通过，时长约 60 秒、720×1280、24 fps、AAC 音轨。七项原文件哈希均保持不变，已导出至 [outputs/running-shoes-20261120/](outputs/running-shoes-20261120/)，其中另附 `feishu-preview.mp4`。本机 FFmpeg 2.4.3 已实测完成压缩；两遍编码统一禁用自动补帧，避免音轨时间戳导致帧数不一致。

跑鞋原片和源码包的云端下载卡片已发回原话题，读回确认卡片包含实际链接。原片 HTTP Range 下载返回 206，总大小 35,533,054 字节，抽样与本地已验收原片一致；当前链接有效至 2026-11-21 12:28（北京时间），文件保存期至 2026-11-27 12:28。下载卡片采用兼容版本，签名链接仅用于交付，不写入公开配置或日志。

## 本次独立部署与验收（2026-11-20）

使用本目录 `.env` 中的授权凭证，已创建 11 个 Skill、8x 云环境与 Agent。原环境名已被占用，本次资源名使用 `20261120-0244` 后缀。

| 资源 | 当前绑定 |
| --- | --- |
| Agent | `agent-20261120024453-ex8uzgi4po`，版本 `1` |
| Environment | `env-20261120024453-uz4tr0ht1u`，`8x` |
| Skills | 全部 11 个已上传并挂载，版本均为 `1` |
| 主模型 | TokenLinks `gpt-6.2-sol`，Responses / high |
| 图像 / 视频 | Seedream `doubao-seedream-5-5-261028` / Seedance `doubao-seedance-2-5-260628` |
| 验收 Session | `sesn-20261120024609-2mn1ss5ecz` |

云端 Agent、系统提示词、工具绑定、技能文件指纹和 Environment 配置均与本地一致。新会话真实加载 `anything2video-intake`，执行 Bash 检查 Python 依赖、Blender/FFmpeg/ffprobe、Noto CJK 字体、目录写权限与模型变量；真实 stdout 输出 `A2V_DEPLOY_OK`，随后正常 `end_turn`。Blender 的版本命令正常退出，但首行是色彩管理提示，因此没有把该行当作版本号。

当前默认资源保存在 [config/deployment.json](config/deployment.json)，去敏验收记录在 [config/deployment-verification.json](config/deployment-verification.json)。此次验收未调用媒体生成或验收完整广告。
