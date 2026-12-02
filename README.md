# 火山方舟 Managed Agents · 最佳实践仓库

> 一组围绕**火山方舟 Managed Agents（MA）**的可运行最佳实践：按**场景**组织，通用件下沉到 `common/`。

每个场景是一个独立目录（含自己的 README、代码、案例）；通用文档由
[ARK_DOCS](https://github.com/FeiZhuNiU-INFJA/ARK_DOCS) 独立维护，通过 Git submodule
挂在 `common/docs/`。想上手某个场景，直接进它的目录看 README。

## 顶层结构

```text
ark-agent-feishu-bot/
├── README.md                         # 本文件：最佳实践索引
├── index.html                        # 交互式场景与架构文档入口
├── pyproject.toml                    # 打包入口（指向 scenarios/feishu-bot）
├── environment.yml                   # MA × 飞书 Bot 的 conda 环境
├── debug-oauth-vault-token-limit.md  # OAuth Vault Token 上限排查记录
├── common/                           # 跨场景共享的文档与维护工具
│   ├── docs/                        # ARK_DOCS submodule，固定文档版本
│   │   ├── README.md                 # 分类文档索引
│   │   ├── MA/                       # MA 官方文档、架构全景、BYOK 与飞书接入
│   │   ├── seedance/                 # Seedance 2.5 系列教程与提示词指南
│   │   ├── seedream/                 # Seedream 5.5 教程
│   │   ├── seed3D/                   # 3D 生成任务 API
│   │   ├── doubao-voice/             # 豆包音频生成、语音合成与鉴权说明
│   │   └── scripts/                  # 文档仓库独立维护的同步与校验脚本
│   ├── scripts/
│   │   └── sync_seed_docs.py         # 兼容入口，调用文档仓库脚本
│   └── skills/                       # 上述文档的同步与校验 skill
│       ├── volc-docs-sync/
│       ├── lark-channel-docs-sync/
│       └── feishu-bot-perms-sync/
└── scenarios/
    ├── feishu-bot/                   # 场景1：MA × 飞书 Bot
    │   ├── arkagent/                 # Gateway、CLI 与 MA 客户端
    │   ├── mock_mcp/                 # 客户 A 示例 MCP
    │   ├── node-helper/              # 扫码创建飞书应用
    │   ├── cases/                    # Topicx 统一入口、Topic5/6、数字员工、Seedance、客户 A
    │   └── tests/
    ├── ma-replica/                   # 场景2：客户 Agent 轨迹在 MA 重放对比
    └── maimai-fde-browser/           # 场景3：MA × headless 浏览器扫码登录脉脉抓 FDE 职位
```

## 浏览入口

访问 **[GitHub Pages 在线站点](https://feizhuniu-infja.github.io/ARK-MA-Best-Practise/)**
可浏览场景索引，并进入
[Managed Agents 交互式架构全景](common/docs/MA/managed-agents-architecture-atlas.html)、
[Topicx 统一入口架构](scenarios/feishu-bot/cases/topicx/topicx_architecture/topicx_architecture.html)、
[Topic5 营销复盘架构](scenarios/feishu-bot/cases/topic5/topic5_ma_architecture.html)和
[Topic6 热点周报架构](scenarios/feishu-bot/cases/topic6/topic6_ma_architecture.html)。
本地也可以直接打开 [index.html](index.html)。

## 场景

| 场景 | 一句话 | 目录 |
| --- | --- | --- |
| **MA × 飞书 Bot** | 把飞书对话机器人接到 MA；Topicx 以独立 Router Agent 统一识别意图，再分别启动 Topic5 营销复盘或 Topic6 热点周报 Business Session，另含数字员工阿 J 与客户 A 四卡点案例。 | [scenarios/feishu-bot/](scenarios/feishu-bot/) |
| **客户 Agent 轨迹重放** | 将客户自研 Agent 的运行轨迹在 MA 上模拟重放，对比耗时、token、cache 与结果等效性。 | [scenarios/ma-replica/](scenarios/ma-replica/) |
| **MA × headless 浏览器** | 在 MA 云端沙箱跑 headless 浏览器：扫码登录脉脉（二维码回传客户端由你扫）、搜「FDE」抓前 10 个职位；额外验证时暂停通知。 | [scenarios/maimai-fde-browser/](scenarios/maimai-fde-browser/) |

## 通用件（common/）

- **分类文档索引**：[common/docs/](common/docs/README.md) —— MA、Seedance、Seedream、Seed3D、豆包语音五类资料。
- **MA 交互式架构全景**：[common/docs/MA/managed-agents-architecture-atlas.html](common/docs/MA/managed-agents-architecture-atlas.html) —— 从组件关系、运行逻辑、权限门禁和生命周期理解 MA。
- **MA 官方文档合集**：[common/docs/MA/火山方舟_ManagedAgents_docs.md](common/docs/MA/火山方舟_ManagedAgents_docs.md) —— 从火山方舟文档中心抓取拼接的 Managed Agents 文档。
- **飞书 Channel SDK 文档合集**：[common/docs/MA/lark_channel_sdk_docs.md](common/docs/MA/lark_channel_sdk_docs.md) —— 飞书官方 Python Channel SDK 文档快照。
- **飞书 Bot 权限说明**：[common/docs/MA/feishu_bot_permissions.md](common/docs/MA/feishu_bot_permissions.md) —— 汇总本项目实际使用的 OpenAPI scope 与常见错误码。
- **Seed 系列官方文档**：[Seedance](common/docs/seedance/README.md)、[Seedream](common/docs/seedream/README.md)、[Seed3D](common/docs/seed3D/README.md)。更新：`python3 common/scripts/sync_seed_docs.py`。
- **豆包音频与语音文档**：[doubao-voice](common/docs/doubao-voice/README.md) —— 音频生成与三种流式 TTS 接口，使用豆包语音 API Key。更新：`python3 common/scripts/sync_seed_docs.py --category doubao-voice`。
- **文档维护 skill**：[common/skills/](common/skills/) —— 分别负责同步 MA 文档、同步 Channel SDK 文档及校验 Bot 权限说明。常用命令：

  ```bash
  python3 common/skills/volc-docs-sync/update_docs.py
  python3 common/skills/lark-channel-docs-sync/update_docs.py
  python3 common/skills/feishu-bot-perms-sync/check_doc.py
  ```

## 上手

首次克隆时同时获取文档 submodule：

```bash
git clone --recurse-submodules https://github.com/FeiZhuNiU-INFJA/ARK-MA-Best-Practise.git
```

已有克隆在仓库根目录执行以下命令，获取主项目记录的文档版本：

```bash
git submodule update --init --recursive
```

升级到 ARK_DOCS 最新 `main` 时，执行 `git submodule update --remote common/docs`，
再提交 `common/docs` 的版本指针。文档同步脚本在文档仓库内维护，
上面的原命令入口继续可用；详情见 [文档维护说明](common/docs/README.md#独立维护与项目引用)。

每个场景自带完整的环境搭建与运行说明——进对应目录看 README。跨场景**没有统一的一键安装**：各场景的依赖与环境相互独立。

- **场景1（MA × 飞书 Bot）**：conda 环境、`pip install -e .`（打包配置在仓库根，`package-dir` 把包目录指到 `scenarios/feishu-bot/`，import 名仍是 `arkagent` / `mock_mcp`，故安装/测试命令**从仓库根执行**）、扫码建应用及按 case 运行 Gateway —— 见 [scenarios/feishu-bot/README.md](scenarios/feishu-bot/README.md)。
- **Topicx 统一入口**：环境配置、资源更新、启动及冒烟测试统一参考 [TOPICX_DEBUG_QUICKSTART.md](scenarios/feishu-bot/cases/topicx/TOPICX_DEBUG_QUICKSTART.md)。
- **Seedance 视觉创作 Bot**：话题卡片、图片／视频创作、参考素材输入、产物回传及独立启动，见 [Seedance case](scenarios/feishu-bot/cases/seedance/README.md)。
- **场景2（客户 Agent 轨迹重放）**：最小环境（仅依赖 `httpx`，不碰场景1 的包）、轨迹抽取 / mock / MA 实跑 / 对比报告 —— 见 [scenarios/ma-replica/README.md](scenarios/ma-replica/README.md)。

> 外部一手文档（火山方舟 / 飞书官网链接）随场景收录在各自 README 的「参考资料」；跨场景权威出处是上面 `common/` 里的 MA 文档合集。
