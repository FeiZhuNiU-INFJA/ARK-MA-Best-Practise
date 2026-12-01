# MA

Managed Agents 与相关飞书接入资料。

最近核对：2026-12-01。MA 合集已刷新 19 页；Channel SDK 已核对 11 页，原文无变化。
BYOK、Bot 权限说明和架构全景已同步审阅。

| 文档 | 内容 |
| --- | --- |
| [Managed Agents 官方文档合集](火山方舟_ManagedAgents_docs.md) | 官方参数、配置与运行流程 |
| [Managed Agents 交互式架构全景](managed-agents-architecture-atlas.html) | 组件关系、权限门禁、运行与生命周期 |
| [BYOK 模型接入指南（对客版）](火山%20Managed%20Agent%20BYOK%20模型接入指南（对客版）.md) | 自有模型接入 MA |
| [飞书 Channel SDK 官方文档合集](lark_channel_sdk_docs.md) | MA 与飞书 Channel 的连接 |
| [飞书 Bot 权限说明](feishu_bot_permissions.md) | OpenAPI scope 与权限错误码 |

本次重点：预置场景模板、环境构建快照、内联创建 Agent / Environment、独立沙箱绑定与生命周期。
BYOK 示例可直接使用预置场景模板；飞书权限与事件原文均无变化。

预置模板 ID（如 `env_preset_code-runner`）可用于 Session 的 `environment_id`；
`config.template_id` 仍只表示 `base` / `browser` 镜像类别。构建静态快照有效期为最后使用时间
加 120 小时，动态快照为创建后 24 小时。独立沙箱由业务方管理，Session 归档或删除不会删除它。

工具默认值需按创建入口核对：[创建会话 API](https://ark.volcengine.com/region:cn-beijing/docs/create-session-api)
与「启动 Session」页将内联 Agent 的默认工具集列为 `agent_toolset_20260701`，并说明
`tools: []` 不启用工具；「Tools」页则说明主 Agent 缺少基础工具集时会回退启用全部基础工具。
这两处官方说明目前存在口径差异。需要限制工具时，显式配置
`agent_toolset_20260916` 的 `default_config.enabled: false`，逐项启用必要工具并核对创建响应。

更新命令与维护方式见 [通用文档同步说明](../README.md#同步官方文档)。

[返回文档索引](../README.md)
