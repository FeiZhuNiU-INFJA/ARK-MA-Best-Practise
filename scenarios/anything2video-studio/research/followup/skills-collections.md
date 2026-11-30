# 技能与资源集合：候选 3、4、6、16

2026-11-21。固定提交见 [source-index.json](source-index.json)。只读源码，未执行第三方脚本、安装依赖、构建或调用这些项目的收费服务。下面区分实现、文档建议和当前 Ark 运行验证。

## sasateguh/awesome-ai-video-for-creators

提交 `419850d5f34958f75aa72701550b4aa54a12537d`，CC0。它是 `senarai.toml` 候选清单与 `senarai.py` 目录生成器，未包含清单里各工具的生产实现。[senarai.py:1](https://github.com/sasateguh/awesome-ai-video-for-creators/blob/419850d5f34958f75aa72701550b4aa54a12537d/senarai.py#L1) 和第414行的评分公式是 stars 对数与活跃度，不能衡量影片质量。

可采纳字幕同步、静默移除、重构图、程序化视频等发现分类：[senarai.toml:345](https://github.com/sasateguh/awesome-ai-video-for-creators/blob/419850d5f34958f75aa72701550b4aa54a12537d/senarai.toml#L345)。列出的 ffsubsync、FunClip、ffmpeg-skill 仍是待独立核查线索，不能升为已接入能力。优先级 P3；CC0 不覆盖被链接工具。

## token360-community/awesome-video-audio-hacks

提交 `6ed6994fe5568b39a8008d6701e8b1dafc18f6c8`，CC0。实际提供 `data/catalog.json` 与目录生成/统计脚本。[generate_readme.py:29](https://github.com/token360-community/awesome-video-audio-hacks/blob/6ed6994fe5568b39a8008d6701e8b1dafc18f6c8/scripts/generate_readme.py#L29) 定义 Repo/Skill/MCP/Node 等类型，以及 source、last_checked、license class；第191行检查过期和证据缺失。

适合借鉴来源索引，把 `source_reviewed`、`upstream_claim`、`runtime_verified`、`verification_scope` 分开。它不是音乐识别器。[catalog.json:4211](https://github.com/token360-community/awesome-video-audio-hacks/blob/6ed6994fe5568b39a8008d6701e8b1dafc18f6c8/data/catalog.json#L4211) 的 sonic-match-mcp 记录仍是 ready=false、untested、machine-draft，不能据此解决本次音乐误判。保留 Ark，勿采用 Token360 quickstart 替换现有凭据或生成路由。优先级 P3。

## 62656456/ai-film-skills

提交 `5fda5740853969c3dcb690b5b386dd1acc4c5f02`，Apache-2.0。这是本组最值得融合的真实 Skill/契约/离线辅助实现。

**道具身份与状态契约，P0。** [prop-asset/SKILL.md:48](https://github.com/62656456/ai-film-skills/blob/5fda5740853969c3dcb690b5b386dd1acc4c5f02/skills/prop-asset/SKILL.md#L48) 要求 confirmed locked_features 与设计推定分开；局部和整体保持左右、形状、数量与材料分界。第189行的接口包含 version、reference_images、locked_features、design_basis、view_plan、state_contract、reference_role。映射到现有 assets/asset review/shot contract，记录主体、可见细部、参考职责和允许变化。看不见的背面或内部不能临时编造。

**同一世界状态推导机位和动作，P0。** [reference-design-and-handoff.md:9](https://github.com/62656456/ai-film-skills/blob/5fda5740853969c3dcb690b5b386dd1acc4c5f02/skills/ai-storyboard-director/references/reference-design-and-handoff.md#L9) 区分空间参考、首尾画框和风格参考；端点不能证明中间路径。ai-storyboard-director/SKILL.md 第67行要求重新推导换机位后的左右、纵深、遮挡和受光，并分开事件速度、相机速度、播放速度和剪辑密度。适合增加 entry_state、contact_target、action_phases、exit_state、critical_visibility。

**事件决定时长，P0。** [produce-ai-video/SKILL.md:43](https://github.com/62656456/ai-film-skills/blob/5fda5740853969c3dcb690b5b386dd1acc4c5f02/skills/produce-ai-video/SKILL.md#L43) 明确镜头不等于生成 clip；[qualified-video-acceptance.md:28](https://github.com/62656456/ai-film-skills/blob/5fda5740853969c3dcb690b5b386dd1acc4c5f02/skills/produce-ai-video/references/qualified-video-acceptance.md#L28) 要求非机械等分、切镜有动机。第69行的观众遍/质量遍先记录最早失去信任的位置，再局部修复。应给当前 shot 增加 duration_reason、cut_motivation、usable_range，把原始生成时长与采用时长分开；不强制新的固定均值。

**按观看任务检索运镜机制，P1。** 摄影库有117条 source_records、115个 motions，并定义 viewing purpose、operation types、phases、变量与 common_errors。[fcml_motion.py:160](https://github.com/62656456/ai-film-skills/blob/5fda5740853969c3dcb690b5b386dd1acc4c5f02/skills/ai-storyboard-director/scripts/fcml_motion.py#L160) 有真实离线 shortlist 和变量绑定。库中明确未执行媒体生成/审看，不能称115个镜头均经 Seedance 验证。按需读少量机制，避免整库进入 system prompt。

design_memory.py 第193、355行有 source hash/revision CAS，可借鉴版本绑定；现有 jobs 状态机继续复用。experimental whitebox-previs-executor 有主体类型限制，不能保证任意产品机械动作。上游的用户逐阶段批准、风格模板、MJ 或原站素材条款不迁入当前自主制作流程；只融合判断机制，权限由当前会话控制。

## remotion-dev/skills

提交仍为 `6f55706d1069e512430582ad86e4e57dc07afe1b`，与旧研究相同。Git tree 未发现独立授权文件，引擎另有许可；选择性自行实现契约，勿把技能仓库与引擎许可混为一谈。

**共享时钟，P0/P1。** [video-editing.md:24](https://github.com/remotion-dev/skills/blob/6f55706d1069e512430582ad86e4e57dc07afe1b/skills/remotion-best-practices/remotion-markup/video-editing.md#L24)、[display-captions.md:36](https://github.com/remotion-dev/skills/blob/6f55706d1069e512430582ad86e4e57dc07afe1b/skills/remotion-captions/display-captions.md#L36) 将视频、原声、字幕与源同步 overlay 放在共同 timing boundary，统一 trim、rate、duration、from。当前 FFmpeg 后端也能采用，音乐与独立片头字卡另用 timeline 时钟。

**多轨音频与避免双重混音，P1。** [audio.md:10](https://github.com/remotion-dev/skills/blob/6f55706d1069e512430582ad86e4e57dc07afe1b/skills/remotion-best-practices/remotion-markup/audio.md#L10) 使用实测音频时长、独立音轨和帧驱动音量曲线；[opentimeline.md:66](https://github.com/remotion-dev/skills/blob/6f55706d1069e512430582ad86e4e57dc07afe1b/skills/remotion-render/opentimeline.md#L66) 记录 mute、gain、trim、rate、loop、声道与区间，stem 替换其源而不能重复叠加。优先升级默认 edit schema，而不是每次临时写一个混音脚本。该模块不能识别音乐内容，仍需真实声音理解。

**精确文字与导出边界，P1/P2。** measuring-text.md 第20行在字体加载后测量布局；transitions.md 第10行区分 overlap 与 overlay。opentimeline.md 第87行明确 renderer inclusive 帧区间，与当前半开 `[start,end)` 必须转换。可编辑时间线有需求时再引入 OTIO，优先烘焙不支持的局部。GPU/WebGPU 转录示例未在8x验证，不列为默认依赖。

## 采纳边界

先融合道具/世界状态、内容驱动时长和媒体共享时钟，再扩充运镜库、文字边界与可选导出。两个 awesome 项目进入研究目录。所有生成继续走当前 Seedream/Seedance；没有安装整套集合，没有增加 runtime Agent，没有证明任何新增后端在当前8x可运行。
