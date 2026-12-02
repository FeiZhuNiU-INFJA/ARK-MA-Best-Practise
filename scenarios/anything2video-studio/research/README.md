# 全部文档项目的源码调研

[历次研究的仓库、完整 Skill 原文与 Studio 调用方式](skill-library/README.md) · [导演按制作问题选读](../skills/film-production/references/library/README.md)

[播放《折响》九秒声音展片头](foldtone/foldtone.mp4) · [制作取舍与三张实际样帧](../skills/film-production/references/style-frames.md)。

[16 仓源码深查与 Studio 样片对照](video-aesthetic-source-study.md) · [视频审美、艺术指导与镜头判断](video-aesthetic-skills.md)（2026-12-01）覆盖 16 个指定仓库，按参考片分析、创意、电影语言、剪辑与动态设计比较具体 skill。

**本轮源码复查（2026-11-26）**　[按制作环节查方法](source-study/production.md) · [516 项原清单的下载与历史恢复结果](source-study/README.md) · [逐仓方法与代码位置](source-study/source-locators.csv)。

[Studio 设计取舍与可复用 Skill](awesome-video-skills/studio-design.md) · [479 项逐仓文件与采用判断](awesome-video-skills/repository-review.csv) · [479 个视频工具逐项实践与四个指定仓库深查](awesome-video-skills/README.md)（2026-11-24），含可复核的源码、实验、项目级 Skill 与生产 Skill 对照。

**按工具查制片实践**　[视频制作工具调研与镜头选型](production-tools/README.md)（2026-11-24）。覆盖 Seed 视觉与声音模型、Three.js、Blender、浏览器渲染、剪辑和审片，含开源实现与本仓库样片复核。

依据 [端到端研究文档](../../end_to_end_ai_video_research.md)，逐一核查其中18个文档列出的GitHub仓库。日期2026-11-21。既读README，也核查具体代码、任务状态、provider、资产、音频、QA和导出。仓库commit固定，声明/实现/未验证行为在专题报告中分别标注。

- [流水线项目](pipelines.md)：OpenMontage、NodeTool、LumenX与两个不同OpenDirector。
- [工作室项目](studios.md)：AI Video Production Editor、Toon Studio、AI Video Studio、OpenFilm、Production Crew、FireRed。
- [技能与执行工具](skills-tools.md)：sb-dev、Shotcraft、Remotion skills、Hyperframes、Scenario、MoviePy、Blender MCP。
- [源码快照索引](source-index.json)。
- Firecrawl 网页抓取过程索引 `web-index.json`、`followup/web-index.json` 和原始网页缓存 `.firecrawl/` 仅保存在本地，不入库；仓库保留整理后的研究报告与固定提交源码索引。

| 项目 | 固定提交 | 根许可证核查 |
|---|---|---|
| [FireRedTeam/FireRed-OpenStoryline](https://github.com/FireRedTeam/FireRed-OpenStoryline) | [c9e945215586](https://github.com/FireRedTeam/FireRed-OpenStoryline/tree/c9e945215586f45c12a61c1951ee9a8e9c43a027) | Apache-2.0 |
| [LudwigKienle/ai-video-production-editor](https://github.com/LudwigKienle/ai-video-production-editor) | [ecef50e164fb](https://github.com/LudwigKienle/ai-video-production-editor/tree/ecef50e164fb0c9b58f73babe01ea3a5dacbde02) | GPL v3 |
| [ThinkFlowLab/OpenDirector](https://github.com/ThinkFlowLab/OpenDirector) | [bf4736148639](https://github.com/ThinkFlowLab/OpenDirector/tree/bf47361486398905bec3f0cb019bd2ba7555b340) | Apache-2.0 |
| [Vincentwei1021/video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft) | [075b548c2405](https://github.com/Vincentwei1021/video-shotcraft/tree/075b548c2405a07b77129eb448b0b504fc60dea3) | Apache-2.0 |
| [Zulko/moviepy](https://github.com/Zulko/moviepy) | [211e4b15f6ce](https://github.com/Zulko/moviepy/tree/211e4b15f6ce4f34a6a9efbfff40590e43a68f77) | MIT |
| [adityapratap0077-cloud/ai-video-studio](https://github.com/adityapratap0077-cloud/ai-video-studio) | [75325616aa7a](https://github.com/adityapratap0077-cloud/ai-video-studio/tree/75325616aa7a17251c76a33b20dae49c327bee37) | MIT |
| [ahujasid/blender-mcp](https://github.com/ahujasid/blender-mcp) | [a5a8acf2c6ae](https://github.com/ahujasid/blender-mcp/tree/a5a8acf2c6ae44a73670e0caf34663f16456d645) | MIT |
| [alibaba/lumenx](https://github.com/alibaba/lumenx) | [f2a02e231714](https://github.com/alibaba/lumenx/tree/f2a02e23171447c939e7d8e1386b24d17049bbf1) | MIT |
| [aroga2/toon-studio](https://github.com/aroga2/toon-studio) | [38734fa8fdbc](https://github.com/aroga2/toon-studio/tree/38734fa8fdbc05fae343654a275639957ac83923) | MIT |
| [charliewwdev/OpenMontage](https://github.com/charliewwdev/OpenMontage) | [481aeca47491](https://github.com/charliewwdev/OpenMontage/tree/481aeca47491b095274bb93ad96b9e82d1b8a19e) | AGPL-3.0 |
| [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | [2f23fbd3649c](https://github.com/heygen-com/hyperframes/tree/2f23fbd3649c4adc5e29fb82c0ceadfd0b3587f0) | Apache-2.0 |
| [nodetool-ai/nodetool](https://github.com/nodetool-ai/nodetool) | [48b371b86950](https://github.com/nodetool-ai/nodetool/tree/48b371b8695052506ec25f0e7102cb5ba19d979e) | AGPL-3.0 |
| [openfilm/openfilm](https://github.com/openfilm/openfilm) | [a1b8d751f897](https://github.com/openfilm/openfilm/tree/a1b8d751f8979f0175902ddf113e5e14c5ea71c8) | MIT |
| [remotion-dev/skills](https://github.com/remotion-dev/skills) | [6f55706d1069](https://github.com/remotion-dev/skills/tree/6f55706d1069e512430582ad86e4e57dc07afe1b) | 未核实 |
| [sb-dev/video-production-skills](https://github.com/sb-dev/video-production-skills) | [5e82bb9a188d](https://github.com/sb-dev/video-production-skills/tree/5e82bb9a188d3cfc83cae0979cc39737011411b9) | Apache-2.0 |
| [scenario-labs/skills](https://github.com/scenario-labs/skills) | [76cbc0b314b8](https://github.com/scenario-labs/skills/tree/76cbc0b314b8baeea180bb2193f6ee44a415b49b) | MIT |
| [seme-org/open-director](https://github.com/seme-org/open-director) | [16922ab34c90](https://github.com/seme-org/open-director/tree/16922ab34c905b6c2983fbb844fc62c9cc3ed2c9) | LGPL-3.0 |
| [shuffleo/production-crew](https://github.com/shuffleo/production-crew) | [4660d354082c](https://github.com/shuffleo/production-crew/tree/4660d354082c69a6c88aad96d1b8e5a8bfc565d3) | AGPL v3 |

## 核查限制

NodeTool普通克隆因仓库规模中止，改取blob:none元数据及固定提交公开关键文件；seme-org大量LFS素材未下载，代码已读取。其他16个取得浅克隆。Firecrawl对18项目网页均取得内容，初次请求遇到限流后按同批失败项重试；原始网页保存在不入库的.firecrawl目录。

没有运行18个上游项目的完整依赖、收费生成或全部渲染器；源码存在不等于服务已验证。本项目采用平台无关机制独立实现。许可证核查覆盖根LICENSE文本，外部服务、素材、字体和引擎另有条款。Remotion技能仓库未发现许可证文件，不能宣称MIT或直接复制其源码。

## 实际影响设计的发现

OpenFilm/ThinkFlowLab的任务收据、输入快照与分步恢复优于仅按文件存在复用。NodeTool将候选保存与采用分开。LumenX有真实merge路径，也有dummy export，不可混称。AI Video Studio的video provider仍为Stub，输出MP4可能包含占位素材。OpenMontage/Production Crew的QA工具主要做探测/抽帧与接收Agent findings，不能冒称独立自动视觉评分。Scenario的Quality Gate仅图像且企业版。Toon及多工作室修改上游后未完整失效下游，因此本实现用输入hash和依赖传播。

这些差异使新Agent采用真实制品、受限任务账本、可追溯候选、输入变更失效、按缺陷归属局部修复、编码实测与实际内容审查分离。各种制作方式按主题需要选择，电商规则仅作为测试与广告profile。

## 后续20仓库融合研究

复杂咖啡机广告测试完成后的新增候选已逐项核查，见 [融合研究与详细源码证据](followup/README.md)。20个均取得源码，9个为同提交深化，11个为新增候选或不同owner版本；该研究不代表安装或运行验证。
