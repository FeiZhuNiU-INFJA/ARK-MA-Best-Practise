# 工作室、编辑与代码渲染：候选 11、13、14、17、18、19、20

2026-11-21。七仓库源码均已核查；只有 OpenCreator 是本组新项目，其余六个与原研究的固定 HEAD 相同，本次深化具体模块。提交与许可证见 [source-index.json](source-index.json)。未执行第三方代码、构建、渲染或收费调用。

## 保留现有能力，补足真正差距

现有 jobs.py 已有输入 SHA、依赖失效、未知提交保护和尝试限制；production_gate.py 已核验实际参考路径/哈希/附件；verify_run.py 已核验采用资产和工程包。新工具不应替换这些更强的保护。

目前可深化的部分是：多实体和身份版本；selected_candidate/base/审核哈希/edit输入的交叉绑定；可回滚的完整创作快照；默认合成器的多轨音频与同步媒体；通用参考对照。默认 compose.py 实际是视频拼接、静态文字和一个接受音源，多轨混音仍由本次 MA 临时写脚本实现。新增本地参考对照提示词已去除咖啡机专属检查，但仍限制31秒，并非完整的长片多实体评测器。

## krillinai/OpenCreator

`f6160b6ec249c4568f616f8ef138ec92c20aabf5`，Apache-2.0。真实 TS daemon/protocol/Web，包含 Go CLI 与 Remotion package。

[creator-tools.ts:124](https://github.com/krillinai/OpenCreator/blob/f6160b6ec249c4568f616f8ef138ec92c20aabf5/apps/daemon/src/agent-tools/creator-tools.ts#L124) 的 apply_action 带 expectedRevision/idempotencyKey 并调用 dispatcher；[lineage.ts:57](https://github.com/krillinai/OpenCreator/blob/f6160b6ec249c4568f616f8ef138ec92c20aabf5/apps/daemon/src/creator/stickman/lineage.ts#L57) 将角色、风格、prompt pack、前镜头 SHA 纳入指纹。timeline-executor.ts 第59行从实测旁白 timing 排帧；[commands.go:84](https://github.com/krillinai/OpenCreator/blob/f6160b6ec249c4568f616f8ef138ec92c20aabf5/runtime/krillinai/internal/cli/commands.go#L84) 真正提供字幕、clip、speech、render等 CLI。

P1 借鉴创作动作的 revision/CAS：采用候选、改时间线和更新审核都拒绝过期版本。P2 有明确字幕精修/翻译需求时包装单任务 CLI，不迁入整套 daemon/UI。

兼容边界：video-generation/service.ts 第500、763行真实调用 Ark，但直接路径为单图、5/10秒，多模态要求其 official service；image-generation/provider.ts 的 jimeng/edits 不是当前 Seedream generations 参考请求。不能直接替换现有生成工具。stickman 合同是单角色，不能据“多个参考”声称完整多角色映射。

## alibaba/lumenx

`f2a02e23171447c939e7d8e1386b24d17049bbf1`，MIT，旧 HEAD 未变。**P1 采用实体资产库与作用域解析。** [models.py:236](https://github.com/alibaba/lumenx/blob/f2a02e23171447c939e7d8e1386b24d17049bbf1/src/apps/comic_gen/models.py#L236) 有 Character persona/reference_sheet；第352行镜头含 character_ids/prop_ids/scene_id。[pipeline.py:4570](https://github.com/alibaba/lumenx/blob/f2a02e23171447c939e7d8e1386b24d17049bbf1/src/apps/comic_gen/pipeline.py#L4570) 按 Episode > Series > Global 解析 ID，适合多角色故事、系列与反复出现的道具。

当前可增加 entity_id/kind/identity_version/scope/reference_bindings，并记录实际解析版本；不是名字相同就覆盖。第413行 selected_video/pin/lock 可映射现有 candidates，is_consistent只是状态，不能替代视觉证据。

不采用其整套 pipeline、自动预下载和生成 adapter。[export.py:28](https://github.com/alibaba/lumenx/blob/f2a02e23171447c939e7d8e1386b24d17049bbf1/src/apps/comic_gen/export.py#L28) 有 dummy/pass；实际 merge 虽调用 FFmpeg，仍可能跳过缺失镜头。旧 doubao.py 为单图/固定720p/5秒及无限轮询，聚合服务也与固定 Ark 不同。

## shuffleo/production-crew

`4660d354082c69a6c88aad96d1b8e5a8bfc565d3`，AGPL-3.0，旧 HEAD 未变。P1 借鉴高成本任务的代表性样片，而不是每个短片多生一段。

[cinematic.yaml:93](https://github.com/shuffleo/production-crew/blob/4660d354082c69a6c88aad96d1b8e5a8bfc565d3/pipeline_defs/cinematic.yaml#L93) 定义情绪、渲染器、成本及 sample 阶段；AGENT_GUIDE.md 第89行明确由 Agent 读 manifest/导演 Skill 操作工具，不是独立 Python 多 Agent 编排器。阶段导演可作为当前 MA 的职责。

[hyperframes_compose.py:457](https://github.com/shuffleo/production-crew/blob/4660d354082c69a6c88aad96d1b8e5a8bfc565d3/tools/video/hyperframes_compose.py#L457) 真正把 edit/asset manifest 映射 HTML，再 lint/validate/render；第795行 basename+size 暂存可能误复用同名同大小的不同内容，默认非 strict lint也可能继续。只借鉴字段映射，采用 asset_id/hash、严格检查与当前任务恢复，暂不复制 AGPL实现。

## FireRedTeam/FireRed-OpenStoryline

`c9e945215586f45c12a61c1951ee9a8e9c43a027`，Apache-2.0，旧 HEAD 未变。P1 借鉴实测声音/节拍时间线与源字幕重映射。

[plan_timeline_pro.py:13](https://github.com/FireRedTeam/FireRed-OpenStoryline/blob/c9e945215586f45c12a61c1951ee9a8e9c43a027/src/open_storyline/nodes/core_nodes/plan_timeline_pro.py#L13) 根据配音 duration 或 beats 分配 clip时长、速度、margin；第80、167行的随机余量必须保存为已决定的 edit，不能重放时重算。[speech_rough_cut.py:106](https://github.com/FireRedTeam/FireRed-OpenStoryline/blob/c9e945215586f45c12a61c1951ee9a8e9c43a027/src/open_storyline/nodes/core_nodes/speech_rough_cut.py#L106) 由 ASR 句子范围实际 FFmpeg 剪辑并校准删段后的字幕。

适用于讲话素材、旁白和已有素材剪辑；增添 segment_id/source_range/target_frames/caption mapping。节拍不能牺牲动作可理解性。node_manager按kind取最新不如当前具体上游哈希；不复制第二套Agent/MCP或其他生成供应商。

## openfilm/openfilm

`a1b8d751f8979f0175902ddf113e5e14c5ea71c8`，MIT，旧 HEAD 未变。P1 创作回合快照，P2 长片分块恢复。

[auto-versions.mjs:3](https://github.com/openfilm/openfilm/blob/a1b8d751f8979f0175902ddf113e5e14c5ea71c8/packages/openfilm/studio/server/auto-versions.mjs#L3) 在回合前后和静止期保存版本，但依赖 Studio 观察，脱离 UI 不会自动运行。当前应自行保存 manifest/edit/审核/采用资产哈希的制作快照，区别于 jobs 的提交恢复。

[get.mjs:416](https://github.com/openfilm/openfilm/blob/a1b8d751f8979f0175902ddf113e5e14c5ea71c8/packages/openfilm/studio/server/get.mjs#L416) 真正保存 journal/来源，部分初始化失败会回退null；第541行用size/mtime而非内容SHA。现有提交前持久账本和SHA继续保留。CLI look/render/get 可单独调用，HTML共享时间线；暂不同时引入 OpenFilm 与 HyperFrames 两套框架。

## aroga2/toon-studio

`38734fa8fdbc05fae343654a275639957ac83923`，MIT，旧 HEAD 未变。P2 借鉴 cast/voice preview 与局部处理，注意参考不足的反例。

[studio.py:780](https://github.com/aroga2/toon-studio/blob/38734fa8fdbc05fae343654a275639957ac83923/studio.py#L780) 虽描述多人，实际只读 characters[0] 参考；文字多人不等于真实多身份条件。第1294行每 speaker 首句预听会真实调用语音服务，纳入预算；第1238行用英文单词数估时不能当中文配音证明。[第1030行](https://github.com/aroga2/toon-studio/blob/38734fa8fdbc05fae343654a275639957ac83923/studio.py#L1030) 有真实探测时长、atempo、delay、sidechain混音。

不整体调用依赖其他聚合供应商和交互流程的 build。优先明确各实体的实际附件和声音来源，配音按真实时长。不能为了借鉴 preview 强迫所有任务额外使用 TTS。

## heygen-com/hyperframes

`2f23fbd3649c4adc5e29fb82c0ceadfd0b3587f0`，Apache-2.0，旧 HEAD 未变。**P1/P2 可选的真正 HTML/CSS/JS 渲染后端。** 不需要 Studio UI，但需要 Node≥22、无头浏览器系统库、字体与 FFmpeg；源码构建还涉及 Bun。本轮没有验证当前8x的该依赖链。

[renderOrchestrator.ts:13](https://github.com/heygen-com/hyperframes/blob/2f23fbd3649c4adc5e29fb82c0ceadfd0b3587f0/packages/producer/src/services/renderOrchestrator.ts#L13) 实际编译HTML、探测媒体、取视频帧、混音、捕获、编码mux；[audioMixer.ts:625](https://github.com/heygen-com/hyperframes/blob/2f23fbd3649c4adc5e29fb82c0ceadfd0b3587f0/packages/engine/src/services/audioMixer.ts#L625) 支持源起点、rate、loop、fade、FX、automation、group、视频原声，多轨能力相对默认compose有明显增量。

[timeline.ts:52](https://github.com/heygen-com/hyperframes/blob/2f23fbd3649c4adc5e29fb82c0ceadfd0b3587f0/packages/cli/src/commands/timeline.ts#L52) 支持atomic apply和receipt undo；HTML时间由当前半开帧区间/fps推导。htmlCompiler会本地化远程资源，但不等同已冻结的工程包；需要记录HTML/脚本/字体/资产及浏览器/编码器版本。

包装器必须 fail closed：[render.ts:336](https://github.com/heygen-com/hyperframes/blob/2f23fbd3649c4adc5e29fb82c0ceadfd0b3587f0/packages/cli/src/commands/render.ts#L336) 默认 best-effort=true、strict=false，JSON不是保证成功 envelope；doctor JSON也不能只看退出码。建议拟议链路为冻结资产→lint→check no-cache→snapshot→strict/no-best-effort render→当前全解码/响度/语义审查。compare是截图拼图，不是身份识别器。

仅消费现有 Seedream/Seedance 素材，精确图表、文字、UI和动效用该后端；不启用其额外生成路由。它不会修复源视频中的硬件漂移。

## 先后顺序

先补实体/参考/候选采用与版本关系，再提升默认多轨时间线和创作快照；选择一个 HTML后端做小规模无界面运行验证。讲话粗剪、字幕加工和长片分块按任务启用。阶段角色先留在一个MA会话里，不新增整套协调服务。模型、凭据和8x保持当前约束。
