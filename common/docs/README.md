# 通用文档

按产品分类存放，官方页面按“一页一文件”保留本地 Markdown 快照。

最近核对：**2026-12-01**。共核对 41 页官方原文：MA 19 页、Channel SDK 11 页、
Seed 系列与豆包语音 11 页；并同步审阅 BYOK 指南、飞书权限说明和交互式架构图。
上游未变的快照保留原文件内容。

| 分类 | 内容 | 入口 |
| --- | --- | --- |
| MA | Managed Agents、BYOK 接入、飞书 Channel SDK 与 Bot 权限、交互式架构全景 | [MA/](MA/README.md) |
| Seedance | Seedance 2.5 系列教程与提示词指南 | [seedance/](seedance/README.md) |
| Seedream | Seedream 5.5 教程 | [seedream/](seedream/README.md) |
| Seed3D | 创建任务、查询任务、查询列表、取消或删除任务 | [seed3D/](seed3D/README.md) |
| 豆包语音 | 音频生成、HTTP / WebSocket 语音合成与鉴权说明 | [doubao-voice/](doubao-voice/README.md) |

本次更新要点：

- MA：新增预置场景模板、构建快照有效期、内联创建资源和独立沙箱绑定；架构图同步补齐。
- BYOK：可直接用 `env_preset_code-runner` 创建 Session，无需先创建 Environment。
- Seedance：更新页内跳转与示例排版；Seedream 补充 16:9 下最高 3840 × 2160 的生成规格。
- 飞书权限、Channel SDK、Seedance 提示词、Seed3D 和四份豆包语音原文无变化。

另核对了 8 份 MA API / 架构补充文档与 7 份飞书权限、事件原文。内联 Agent 的
默认工具说明与普通 Agent 的 Tools 页口径不同；涉及工具范围时显式配置工具，
并核对创建响应，详见 [MA 核对说明](MA/README.md)。

## 同步官方文档

Seedance、Seedream、Seed3D、豆包语音的来源配置见 [sources.json](sources.json)。脚本使用页面提供的官方 Markdown 入口，补上来源链接，并修正文中的网页相对链接。代码示例保留原样。

在仓库根目录执行（Python 3.9+，无额外依赖）：

```bash
# 同步全部 11 页
python3 common/scripts/sync_seed_docs.py

# 只同步一个分类；也可选择 seedream、seed3D、doubao-voice
python3 common/scripts/sync_seed_docs.py --category seedance

# 只同步豆包音频生成与语音合成的 4 页
python3 common/scripts/sync_seed_docs.py --category doubao-voice

# 只抓取检查，不写文件
python3 common/scripts/sync_seed_docs.py --dry-run
```

MA 文档继续使用已有维护入口：

```bash
python3 common/skills/volc-docs-sync/update_docs.py
python3 common/skills/lark-channel-docs-sync/update_docs.py
python3 common/skills/feishu-bot-perms-sync/check_doc.py
```

以上 MA 脚本的默认路径均已调整为 `common/docs/MA/`。
Channel SDK 脚本在 GitHub 目录 API 限流时自动改用官方源码包。
Bot 权限脚本只做本地校验；权限原文通过官方页面的 `.md` 入口核对。
MA 合集更新后，还需对照原文审阅 BYOK 指南和交互式架构图。
