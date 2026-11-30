# 视频工作室项目源码核查

核查日期2026-11-21。6仓库均存在，浅克隆成功；以下来自真实源码与固定HEAD，不是README能力转述。没有运行上游生成或渲染。固定本项目生图Seedream、生视频Seedance；其他模型仅研究接口机制。

## LudwigKienle/ai-video-production-editor

Commit `ecef50e164fb0c9b58f73babe01ea3a5dacbde02`；根许可证 GPL v3。

- [src/services/byteplusService.ts:161](https://github.com/LudwigKienle/ai-video-production-editor/blob/ecef50e164fb0c9b58f73babe01ea3a5dacbde02/src/services/byteplusService.ts#L161)：真实首尾帧/参考图POST→ID→5秒轮询→结果URL→usage；ID局部变量，未展示重启恢复。
- [src/services/taskCenter.ts:9](https://github.com/LudwigKienle/ai-video-production-editor/blob/ecef50e164fb0c9b58f73babe01ea3a5dacbde02/src/services/taskCenter.ts#L9)：queued/running/done/failed/cancelled使用内存Map，非持久账本。
- [src/mcp/modules/reviewTools.ts:28](https://github.com/LudwigKienle/ai-video-production-editor/blob/ecef50e164fb0c9b58f73babe01ea3a5dacbde02/src/mcp/modules/reviewTools.ts#L28)：concept/shot/video作用域，redo/replace/remove关联镜头与资产；不是自动评分后重生成完整闭环。
- [src/workspaces/export-pro/preflight.ts:9](https://github.com/LudwigKienle/ai-video-production-editor/blob/ecef50e164fb0c9b58f73babe01ea3a5dacbde02/src/workspaces/export-pro/preflight.ts#L9)：编辑器显示能力与FFmpeg导出能力不同；明确不支持某些文本/转场/抠像/LUT/混合。

取舍：采用分层返工单和输出能力预检；独立实现，排除桌面依赖与默认每次收费确认。

## aroga2/toon-studio

Commit `38734fa8fdbc05fae343654a275639957ac83923`；根许可证 MIT。

- [studio.py:842](https://github.com/aroga2/toon-studio/blob/38734fa8fdbc05fae343654a275639957ac83923/studio.py#L842)：story→角色参考→分镜→动画→voice/music→合成；图/视频3线程、配音4线程。
- [studio.py:803](https://github.com/aroga2/toon-studio/blob/38734fa8fdbc05fae343654a275639957ac83923/studio.py#L803)：先分镜审核再动画；EOF默认接受且重生成后不强制复审，不采用这些默认行为。
- [studio.py:746](https://github.com/aroga2/toon-studio/blob/38734fa8fdbc05fae343654a275639957ac83923/studio.py#L746)：缓存仅判断文件存在非空；1348换still没有失效旧clip，919仍复用。
- [studio.py:1030](https://github.com/aroga2/toon-studio/blob/38734fa8fdbc05fae343654a275639957ac83923/studio.py#L1030)：实测配音时长、loudnorm/atempo/adelay/sidechain；超语速阈值仅警告。
- [studio.py:1169](https://github.com/aroga2/toon-studio/blob/38734fa8fdbc05fae343654a275639957ac83923/studio.py#L1169)：单视频、单句配音或混音局部返工并重合成。

取舍：采用依赖分阶段/有限并发/逐句配音/局部修复；不采用卡通默认、仅文件缓存、超语音长度只警告。

## adityapratap0077-cloud/ai-video-studio

Commit `75325616aa7a17251c76a33b20dae49c327bee37`；根许可证 MIT。

- [src/lib/providers/registry.ts:182](https://github.com/adityapratap0077-cloud/ai-video-studio/blob/75325616aa7a17251c76a33b20dae49c327bee37/src/lib/providers/registry.ts#L182)：始终StubVideoProvider；stubs.ts:40 generateVideo抛ProviderNotConfiguredError，不是真实生成后端。
- [src/lib/pipeline/gates.ts:35](https://github.com/adityapratap0077-cloud/ai-video-studio/blob/75325616aa7a17251c76a33b20dae49c327bee37/src/lib/pipeline/gates.ts#L35)：pending/generating/review/approved/skipped阶段门。
- [src/lib/pipeline/generate.ts:99](https://github.com/adityapratap0077-cloud/ai-video-studio/blob/75325616aa7a17251c76a33b20dae49c327bee37/src/lib/pipeline/generate.ts#L99)：抽JSON、schema校验、有限模型修复；只验证格式不验证事实/质量。
- [src/lib/pipeline/actions.ts:914](https://github.com/adityapratap0077-cloud/ai-video-studio/blob/75325616aa7a17251c76a33b20dae49c327bee37/src/lib/pipeline/actions.ts#L914)：编辑只把当前阶段置review，未展示下游自动失效。
- [src/lib/video/ffmpeg.ts:464](https://github.com/adityapratap0077-cloud/ai-video-studio/blob/75325616aa7a17251c76a33b20dae49c327bee37/src/lib/video/ffmpeg.ts#L464)：缺素材可以生成占位段后输出MP4；编码成功不证明资产完整。
- [src/lib/exports/package.ts:171](https://github.com/adityapratap0077-cloud/ai-video-studio/blob/75325616aa7a17251c76a33b20dae49c327bee37/src/lib/exports/package.ts#L171)：打包project/script/storyboard/prompts/assets/subtitles/metadata，清理敏感字段记录missingAssets。

取舍：采用schema返修与生产包；不采用Stub、占位final或手动点全阶段批准。

## openfilm/openfilm

Commit `a1b8d751f8979f0175902ddf113e5e14c5ea71c8`；根许可证 MIT。

- [packages/openfilm/src/timeline.mjs:1](https://github.com/openfilm/openfilm/blob/a1b8d751f8979f0175902ddf113e5e14c5ea71c8/packages/openfilm/src/timeline.mjs#L1)：film.html sections/video/img/audio建立时间线，预览与渲染读取同一表示。
- [packages/openfilm/studio/server/providers/contract.mjs:63](https://github.com/openfilm/openfilm/blob/a1b8d751f8979f0175902ddf113e5e14c5ea71c8/packages/openfilm/studio/server/providers/contract.mjs#L63)：文件/临时URL/receipt/checkpoint/resume契约分离。
- [packages/openfilm/studio/server/providers/volcengine.mjs:175](https://github.com/openfilm/openfilm/blob/a1b8d751f8979f0175902ddf113e5e14c5ea71c8/packages/openfilm/studio/server/providers/volcengine.mjs#L175)：ctx.resume继续旧任务，新任务立即checkpoint再query/download/usage；116校验参考/首尾帧/时长/画幅。
- [packages/openfilm/src/render-resume.mjs:39](https://github.com/openfilm/openfilm/blob/a1b8d751f8979f0175902ddf113e5e14c5ea71c8/packages/openfilm/src/render-resume.mjs#L39)：按帧网格分块、settings/source签名、依赖记录、临时块原子提交；小文件hash，大文件metadata。
- [packages/openfilm/src/render.mjs:374](https://github.com/openfilm/openfilm/blob/a1b8d751f8979f0175902ddf113e5e14c5ea71c8/packages/openfilm/src/render.mjs#L374)：从同一时间线收集音频/混音/响度/取消/容器编码。

取舍：采用任务收据、恢复、输入指纹、原子输出和代码工程；短片先资产级恢复，长渲染可扩充分块。未证明自动语义审片闭环。

## shuffleo/production-crew

Commit `4660d354082c69a6c88aad96d1b8e5a8bfc565d3`；根许可证 AGPL v3。

- [AGENT_GUIDE.md:89](https://github.com/shuffleo/production-crew/blob/4660d354082c69a6c88aad96d1b8e5a8bfc565d3/AGENT_GUIDE.md#L89)：当前文档名OpenMontage；instruction-driven，Python工具/持久化，Agent按manifest/checkpoint推进。
- [lib/checkpoint.py:30](https://github.com/shuffleo/production-crew/blob/4660d354082c69a6c88aad96d1b8e5a8bfc565d3/lib/checkpoint.py#L30)：阶段对应research/proposal/script/scene/assets/edit/render/publish工件schema，completed需制品。
- [lib/checkpoint.py:310](https://github.com/shuffleo/production-crew/blob/4660d354082c69a6c88aad96d1b8e5a8bfc565d3/lib/checkpoint.py#L310)：恢复只查阶段状态，没有证明输入指纹下游失效。
- [lib/scoring.py:21](https://github.com/shuffleo/production-crew/blob/4660d354082c69a6c88aad96d1b8e5a8bfc565d3/lib/scoring.py#L21)：taskfit/control/reliability/cost/latency等启发式评分不是实测质量；tts_selector.py:120选中失败直接失败，无逐家fallback。
- [tools/video/video_compose.py:971](https://github.com/shuffleo/production-crew/blob/4660d354082c69a6c88aad96d1b8e5a8bfc565d3/tools/video/video_compose.py#L971)：渲染器选择进入代码，1069 final_review失败变ToolResult失败；存在纯cuts时的_compose分支，不能只信严格锁定注释。
- [tools/analysis/visual_qa.py:43](https://github.com/shuffleo/production-crew/blob/4660d354082c69a6c88aad96d1b8e5a8bfc565d3/tools/analysis/visual_qa.py#L43)：真实探测与抽帧；视觉语义仍需Agent。

取舍：采用工件schema/可解释方法选择/实际final review；不照搬所有导演角色、桌面DaVinci、多供应商或默认审批。

## FireRedTeam/FireRed-OpenStoryline

Commit `c9e945215586f45c12a61c1951ee9a8e9c43a027`；根许可证 Apache-2.0。

- [src/open_storyline/agent.py:211](https://github.com/FireRedTeam/FireRed-OpenStoryline/blob/c9e945215586f45c12a61c1951ee9a8e9c43a027/src/open_storyline/agent.py#L211)：MCP连接取得工具技能并create_agent；借鉴工具边界，不引入第二套Agent运行时。
- [src/open_storyline/nodes/node_manager.py:52](https://github.com/FireRedTeam/FireRed-OpenStoryline/blob/c9e945215586f45c12a61c1951ee9a8e9c43a027/src/open_storyline/nodes/node_manager.py#L52)：node_kind/优先级/前置kind；node_interceptors.py:170递归补前置。
- [src/open_storyline/storage/agent_memory.py:77](https://github.com/FireRedTeam/FireRed-OpenStoryline/blob/c9e945215586f45c12a61c1951ee9a8e9c43a027/src/open_storyline/storage/agent_memory.py#L77)：每执行JSON/meta版本，按created_at取最新；没有证明下游绑定上游具体版本。
- [src/open_storyline/nodes/core_nodes/generate_voiceover.py:114](https://github.com/FireRedTeam/FireRed-OpenStoryline/blob/c9e945215586f45c12a61c1951ee9a8e9c43a027/src/open_storyline/nodes/core_nodes/generate_voiceover.py#L114)：脚本分组到TTS组，WAV实测duration；配置不足会默认MiniMax，不采用默认换供应商。
- [src/open_storyline/utils/ai_transition_client.py:98](https://github.com/FireRedTeam/FireRed-OpenStoryline/blob/c9e945215586f45c12a61c1951ee9a8e9c43a027/src/open_storyline/utils/ai_transition_client.py#L98)：真实AI转场提交/query/cancelchecker；HTTP无显式timeout，ID持久恢复未展示。
- [src/open_storyline/nodes/core_nodes/render_video.py:698](https://github.com/FireRedTeam/FireRed-OpenStoryline/blob/c9e945215586f45c12a61c1951ee9a8e9c43a027/src/open_storyline/nodes/core_nodes/render_video.py#L698)：结构化video/subtitles/voice/bgm时间线，MoviePy线程写H264/AAC并回报规格。

取舍：采用节点制品/真实音频时长/时间线与进度；不采用只选latest、无限隐式递归、配置缺失静默换模型。

## 综合机制

任务与制品分开；请求/输入hash与provider ID立即持久化；stage completed或文件存在不能证明与当前输入一致。修改分镜失效视频，修改配音失效字幕/时间线/混音，修改设置失效渲染。真实运动交生成模型，精确信息交代码，空间控制交可选Blender；技术检测与带证据内容审核分别记录；有预算的局部返工与完整工程包。

上游模型权限、参数、价格和运行成功率本次未验证；代码中的测试文件不代表本轮已执行。采用机制为独立实现，没有复制GPL/AGPL或其他项目源代码。
