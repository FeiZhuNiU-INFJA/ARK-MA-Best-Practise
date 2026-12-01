# 通用视频制作架构与取舍

用户目标决定内容与工具，Pipeline 保证依赖、状态和可恢复性，MA Agent 承担导演与阶段决策，工具负责真实生成、确定性执行和测量。

```mermaid
flowchart LR
  I[主题 / 要求 / 文本 / 图像 / 视音频] --> B[理解目标与来源]
  B --> D[导演规划：叙事 / 镜头 / 图层 / 制作路线]
  D --> G[计划与能力检查]
  G --> A[必要的参考 / 关键帧 / 原型审查]
  A --> P[任务与资产账本]
  P --> R[素材复用]
  P --> S[Seedream / Seedance]
  P --> C[Code2video]
  P --> T[Seed3D 网格 / Blender / 第三方工具]
  R --> E[同一时间线：剪辑 / 文字 / 配音 / 音乐 / 音效]
  S --> E
  C --> E
  T --> E
  E --> Q[编码实测 + 实际视听与要求审查]
  Q -->|局部缺陷| P
  Q -->|通过| O[完整视频 + 可重放工程 + 验收证据]
```

## 源码机制到本实现的映射

| 上游证据 | 采纳机制 | 本实现 |
|---|---|---|
| OpenMontage / Production Crew / sb-dev | 阶段制品、明确工具边界、按问题归属返工 | film-production 契约与参考规范 |
| ThinkFlowLab / OpenFilm / NodeTool | 单次付费提交、收据、任务 ID、未知提交保护、分步恢复 | jobs.py 状态机；MA 持久事件控制器 |
| LumenX / ThinkFlowLab / OpenFilm | 输入签名、多候选、采用分离、过期检查 | jobs.py 内容指纹与依赖失效；manifest candidates |
| Scenario | 模型 schema 先查、视觉锚、边界状态、有限单变量迭代 | visual_contract、asset_review、尝试预算 |
| LudwigKienle / sb-dev | concept/shot/video 缺陷定位、实际运动与终检 | 六维时序审查、定向局部修复 |
| Toon / FireRed / seme-org / OpenMontage | 实测配音时长、时间线音频、独立混音、语音溢出处理 | 音频制作规范；compose.py 和可自编混音 |
| MoviePy / Remotion skills / Shotcraft | 单一时间线、逐帧时间、精确信息图层 | edit.json、FFmpeg/Pillow 合成；可选代码后端 |
| Hyperframes | 输出能力预检、确定性渲染、实际采样 | 代表帧/片段先验、编码检查；HTML 后端按需 |
| Blender MCP | DCC 与导演分离、串行场景执行、帧条验收 | 沙箱 Blender CLI 与路线规范 |
| AI Video Studio | 格式修复、工件打包；Stub/占位不能算成片 | plan validation、完整交付关卡与source.zip |

## 不采用的行为

不把 README 功能声明当实现；不使用 dummy export、缺镜头默认跳过、final占位、不经签名核验的文件缓存、未知提交自动重试、缺配置静默换供应商、无界加速旁白、或者把技术检查称为自动语义审片。人审是否启用由用户授权决定，不继承上游默认审批流程。

## 当前边界

新会话在沙箱内运行 Studio 制作命令，计划、预算、生成状态和审查报告保留在工程账本；没有为了短片加入 Redis/PostgreSQL/第二套 Agent 服务。需要团队并发和多实例调度时，可把账本事务替换为数据库租约与对象存储，而不改内容契约。

制作代码与配置集中在 `skills/film-production/`。`scripts/studio.py` 是沙箱入口，`scripts/studio_runtime.py` 提供独立文件、素材上传、方舟客户端与缓存路径，`config/reviewer.json` 提供审查配置。制作模块不依赖本地部署控制器。项目外层的 `scripts/` 保留部署、会话、飞书、下载和核验入口，通过 `_bootstrap.py` 导入 Skill 内的模块；会话版本信息由本地客户端回调提供。打包和内容指纹只遍历 Skill 目录，排除 Python 缓存，不再维护跨目录拼包名单或重复契约文件。

FFmpeg/Pillow 是已运行测试的默认合成工具。Blender 在 8x 环境配置中安装，Agent 可编写场景并执行；Remotion 按镜头使用[工程模板与本地 CLI](skills/film-production/references/remotion.md)。Hyperframes、其他第三方 API 仍按任务核实能力、依赖与授权，不把“允许选择”写成“全部后端已接入”。长片分块渲染可沿 OpenFilm 机制扩展；当前主要恢复粒度是镜头/资产/编辑任务。

模型绑定为 Seedream 5.5、Seedance 2.5 和 Seed3D 2.0。图片和视频由 MA 内置 GenImage 和 GenVideo 生成，Seed3D 网格重建由沙箱调用方舟模型 API。独立审查模型由沙箱发起调用。飞书网关提交任务和附件、展示进度并取件交付。生成网格交由 Blender 做导入、检查、布光、预演或成片渲染，实际渲染的图像和视频可以再作为 Seedance 输入。

## 飞书进度卡片

Gateway 的 `Progress` 将 MA 事件投影为飞书原生 JSON 2.0 卡片，最新业务进度在工具明细之前展示。

| 内容 | 数据来源与规则 |
| --- | --- |
| 最新进度、最近三条更新 | `agent.message.content` 中的文本；直接保留公开回复，不再额外调用模型概括 |
| 流式预览 | `event_start` / `event_delta`；首个文本片段到来前保留已有进度，完整消息按事件 ID 替换预览 |
| 正在进行 | 未结束的工具调用，优先用 `input.description`，缺失时用中文用途标签 |
| 工具详情 | 最近 12 次调用及匹配结果；使用默认折叠的 `collapsible_panel`，展开后可见 Bash 命令、Read 和 Write 文件路径及 Read 的读取范围。参数值超过 400 字符时截断，写入正文和工具结果正文省略 |
| 分析、工具计数 | 去重后的 `agent.thinking` / 工具调用 ID；思考事件只计数，不展示正文 |
| 状态与时长 | MA 制作状态事件和 Gateway 的文件回传状态；线上时长为本次 Gateway 观察的墙钟时间，不是 MA 累计 `active_seconds` |

Reporter 在内容变化时更新原卡片，并每 15 秒刷新计时。恢复观察首次补查历史时也恢复已消费事件的展示；后续 SSE 重连保持去重。展示恢复沿用历史事件、工具去重记录与已发布的文件版本。

公开回复仍是过程说明，不代表成片通过验收。来源对照、原生卡片 JSON 和离线回放证据见 [progress-card.json](acceptance/progress-card.json)；[交互预览](docs/progress-card-preview.html) 可切换真实轨迹节点并展开工具详情。
