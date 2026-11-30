# 20 个候选仓库的融合研究

2026-11-21。先完成复杂咖啡机广告测试，再进行本轮源码研究。20个仓库均取得可读源码；19个通过Git快照，YGtemple通过固定提交归档且用公开Git HEAD复核。9个与原18仓库研究为相同提交，本轮深化模块；11个为新增候选或不同owner版本。完整提交、许可证、类型与验证边界见 [source-index.json](source-index.json)。

**优先融合身份/状态/动作契约和时间线，再扩充渲染能力。** 最有直接增量的是 Emily 的逐维参考权限、ai-film-skills 的道具与世界状态、OpenMontageInc 的商品制作契约、sb-dev 的空间检查与按层返工。ViMax/lumenx补充多实体与依赖；Shotcraft/Remotion/HyperFrames补充代码表现和共享时钟。资源列表用于发现，不作为生产执行器安装。

本轮没有安装这些仓库、执行其代码或模型服务，也没有替换当前Agent/生成模型。生成固定Seedream/Seedance，运行仍是8x、单MA session。以下是可审查的融合方案，不能当作已部署能力。

## 逐仓库结论

| # | 仓库 | 实际类型 | 可融合内容及判断 | 优先级 |
|---|---|---|---|---|
| 1 | AaronAust1n/awesome-video-skills | README资源索引 | 扩充code/3D/生成/编辑的发现分类；没有执行Skill | P3 |
| 2 | clonn/awesome-agent-video-skills | 结构化资源目录、卡片、目录生成脚本 | 能力/依赖/来源/许可/验证状态索引；卡片不是工具本体 | P2 |
| 3 | sasateguh/awesome-ai-video-for-creators | 资源清单与生成器 | 字幕、粗剪、重构图等候选发现；stars不是质量 | P3 |
| 4 | token360-community/awesome-video-audio-hacks | 带证据字段的目录 | source/last_checked/runtime_verified；不引入Token360路由 | P3 |
| 5 | YGtemple/video-skills-collection | 20个中文Skill及部分模板/脚本 | 视觉圣经、故事因果、起止动作、代码动画；剥离作者个人门控/无BGM等偏好 | P1/P2 |
| 6 | 62656456/ai-film-skills | 导演/道具/分镜Skill与离线工具 | locked_features、view_plan、state_contract、内容驱动时长、观看顺序 | **P0** |
| 7 | HKUDS/ViMax | Python端到端pipeline与Agent运行时 | 相机/镜头依赖、分层参考、实体ID、上下文工件摘要；保留MA运行时 | P1 |
| 8 | Emily2040/seedance-2.0 | Seedance工作流与检查脚本 | 逐维参考权限、accepted endpoint/canon、动作分解、返工选择 | **P0** |
| 9 | dexhunter/seedance2-skill | 中英文提示词Skill | 参考角色与镜头词汇；没有可靠执行/恢复机制 | P2/P3 |
| 10 | Vincentwei1021/video-shotcraft | 镜头卡、真实代码视频demo/template | 从意图选运动机制、节奏/文字/有限2.5D；不伪造实体背面 | P1 |
| 11 | krillinai/OpenCreator | 创作workspace/daemon/Go CLI | revision/idempotency创作动作、音频排帧、按需字幕工具 | P1/P2 |
| 12 | calesthio/OpenMontage → OpenMontageInc/OpenMontage | 多路线pipeline/studio | 产品invariants、接触/峰值检查、代码工件缓存；与旧owner分别记录 | **P0/P1** |
| 13 | alibaba/lumenx | 漫剧pipeline与资产库 | Character/Prop/Scene、persona、Episode/Series/Global解析；不采dummy/缺镜头跳过 | P1 |
| 14 | shuffleo/production-crew | Agent工作流manifest与工具 | 高成本代表性样片、阶段职责、HTML字段映射；保留当前SHA与严格关卡 | P2 |
| 15 | sb-dev/video-production-skills | 全流程Skill与确定性检查脚本 | landmarks/attachment/axis、动作原型、按工件所属层返工；validator只读声明 | **P0** |
| 16 | remotion-dev/skills | 代码视频规范/例子 | 视频/原声/字幕共享trim/rate时钟、多轨/音量曲线、精确文字与OTIO边界 | P1 |
| 17 | heygen-com/hyperframes | 完整HTML/CSS/JS视频CLI渲染器 | 精确图表/文字/UI、多轨音频、无界面渲染；需先验证8x依赖 | P1/P2 |
| 18 | FireRedTeam/FireRed-OpenStoryline | Agent/MCP素材剪辑workflow | 真实配音/节拍排镜、ASR粗剪、字幕重映射；不引入第二套Agent服务 | P1/P2 |
| 19 | openfilm/openfilm | 代码电影workspace/renderer | 回合创作快照、长渲染恢复；当前SHA/未知提交机制更强 | P2 |
| 20 | aroga2/toon-studio | 剧本到动画pipeline | cast/voice preview、探测时长混音；多人参考实际只取第一个角色是反例 | P2 |

你标出的重点1、2、5、7、8、10、12、15均已核查；额外提升6的优先级，是因为它的道具、状态与时长契约直接对应本次真实测试问题。

## 源码详细证据

- [资源目录、中文集合与ViMax](catalogs-vimax.md)：候选1、2、5、7。
- [生成控制、镜头语法和返工](generation-shotcraft.md)：候选8、9、10、12、15。
- [技能、时间线与声音](skills-collections.md)：候选3、4、6、16。
- [工作室、编辑与渲染](studios-editors.md)：候选11、13、14、17、18、19、20。

证据为固定提交的实际文件/实现。GitHub metadata API在本轮返回403，因此不虚构实时stars、archived标记或fork parent。calesthio URL的301与共享源码分别核实；不能据共享文件与浅克隆断言完整分叉祖先。

## 对当前Agent的具体融合方案

### 第一层：实体、参考与动作的可执行契约

复用已有 assets、identity_asset_ids、asset review、jobs；不要另建重复状态机。增加可选实体字段与逐镜约束：

```text
entity: id, kind, scope, identity_version, locked_features, known_views
reference_binding: asset_id, target_entity, controls, forbids
shot: entry_state, action_phases, contact_target, exit_state,
      landmarks, attachments, camera_side, critical_visibility
```

每个实体/维度只有一个权威参考，运动参考不能覆盖几何，新的Seedream视角先作为候选。高风险机械接触先查起点摆位，动作峰值和结果必须实际可见；遮挡不能成为证明。人物、道具、场景、图表都可使用这些字段，电商只是一个profile。

结构检查只能说明计划自洽。随后用真实参考图和起点/峰值/终点帧核验。序列只继承已接受的实际endpoint，拒绝片不得进入canon。失败记录criterion、证据、owning_artifact、preserve_set和具体修改，返回参考/计划/生成/剪辑/声音层。

### 第二层：内容驱动时间线与多轨声音

将原始生成段与编辑镜头分开。shot增加duration_reason、cut_motivation、usable_range；按动作准备/关键变化/辨认/反应分配时间，避免固定5秒拼接。

默认edit扩展媒体源范围、playback_rate、source-synchronized captions/overlays和音频segments。对白/原声、环境/SFX、音乐按需求分轨；共用真实时间映射，音乐独立连续，不重复混入已包含源的stem。当前FFmpeg也能实施，不必先安装Remotion。

音乐、语音和声音设计要由实际音轨理解判断；响度/波形不是音乐存在证据。审查工具按输入范围返回结果：视觉-only不得判断声音或工程包；工程完整性由文件/哈希/引用检查负责。

### 第三层：创作版本与候选采用闭环

明确 `selected_candidate_id → asset_id/hash → usable_range → edit input → review hash`，检查所有引用可解析。本次测试实际发现了采用视频文件存在但manifest漏登记ID的问题，已在原MA会话修正，不能仅看ZIP能解压就过关。

采用/编辑/审核动作加expectedRevision，保存manifest/edit/选用/审核的完整制作回合快照；jobs的付费任务恢复继续保留。输入、实体版本和父工件变化时只失效对应下游，不以size/mtime或文件存在替代内容指纹。

### 第四层：按需代码/HTML后端

自然人物、液体与环境镜头继续Seedance；图像/关键帧继续Seedream。精确文案、图表、UI、展示图区域和设计转场交给代码。实体几何要求极严时优先用户真实素材或经核实的可控模型/Blender，不能从未见背面凭空制作准确CAD。

先选择HyperFrames作为一个可选HTML后端做小样验证，沿用当前manifest、冻结资产、半开帧区间和交付关卡；不同时搬入OpenFilm/Remotion/多个UI。拟议验证链为doctor→lint→check no-cache→snapshot→strict render→实际解码/响度/语义审核。浏览器、Node、字体、FFmpeg版本与资源哈希需保存。8x不等于GPU/WebGPU或浏览器已验证。

### 第五层：按需技能读取与评测

保留一个MA session，导演/美术/剪辑/审片先作为阶段职责。小型参考职责、空间、声音、渲染模块按需读，完整状态在工件中，不把数百个索引/镜头卡装进system prompt。ViMax的摘要思想可借鉴，不能用新的AgentLoop替换Managed Agent。

优先回归复杂商品动作、双角色同框、用户素材重剪、纯代码解释、无声视频和声音驱动时间线。采用结构/动作/视觉/声音分别评价，记录首次结果与返工次数，不以单片成功推导通用成功率。

## 已做与未做

本轮完成20仓库源码研究、固定来源索引和上述设计映射。视频验证中新增外部Seedream参考图生成脚本、真实参考对照工具，并修正实例资产登记；本地参考工具已去除咖啡机专属提示，保留31秒短片边界。没有宣称完成通用多实体评测器、默认多轨合成器或HTML后端接入。

未安装这20个仓库、未部署新Skill、未改变主模型或生成绑定、未新增runtime subagent、未接Gateway。上游许可/素材与引擎许可分开记录；选机制自行实现优先，AGPL/未找到独立许可的代码不直接复制。上游个人批准流程和模型参数不覆盖当前用户授权与Ark实际surface。

## 复查输入

`workflow=firecrawl-workflows/deep-research`，范围为本表20仓库与固定提交；方法为Git/source reading和已知GitHub页面核查，输出为本目录Markdown/JSON。后续升级应以当前 `film-production`、production_gate、compose、review/verify契约为基础，保留Seedream/Seedance、8x、旧目录和既有凭据约束。
