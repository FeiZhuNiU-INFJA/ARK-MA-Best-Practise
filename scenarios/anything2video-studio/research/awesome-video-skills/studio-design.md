# 从逐仓证据到 Studio 的制作设计

在[逐仓记录](repository-review.csv)中按编号或仓库名查具体文件、实现机制及采用判断。在[技能文件索引](skill-files.csv)中可按仓库查固定提交里的全部同名入口。文件索引只记录路径；下表精选实际读过、可用于制作决策的入口。每个项目的其他可借鉴内容记录在逐仓表中，包括没有 Skill 文件的项目。

## 哪些已有 Skill 可以借鉴

| 制作任务 | 上游 Skill | Studio 如何复用 |
|---|---|---|
| 自带节点图的外部工作流 | [comfyui-agent-kit / comfyui](https://github.com/SlavaSexton/comfyui-agent-kit/blob/0d259059b55b0cc57ae45b232dbc03281621de35/shared/comfyui/SKILL.md) | 先读模板所需节点、模型及端口，再用小样验证当前机器。只有用户提供工程或已有运行环境时才值得走这条路。 |
| 多人演出的歌词 MV | [comfyui-vrgamedevgirl / vrgdg-band-music-video](https://github.com/vrgamegirl19/comfyui-vrgamedevgirl/blob/12adc26554a17976d9233473816ebe42e5bed892/skills/vrgdg-band-music-video/SKILL.md) | 先把词头和音乐段落标在音轨上，再分配表演者、地点和镜头。复用这个顺序，角色与参考素材由 Studio 登记。 |
| 剪辑师接手的可编辑时间线 | [auto-editor / auto-editor-export](https://github.com/WyattBlue/auto-editor/blob/3841cc93f6196be01eac268bacae16452ff5aeac/skills/auto-editor-export/SKILL.md) | 按目标编辑器选择导出形式。回读一处变速和一个带源入点的段落，核对声音、帧率与剪点。 |
| 已有 .blend 的离线续作 | [blender-python-toolkit / blender-toolkit](https://github.com/AleBrito124356/blender-python-toolkit/blob/c949c8d761e2182145fff570fbb600c1588ec278/skills/blender-toolkit/SKILL.md) | 借鉴 doctor 的实际后端预检；用现有环境试渲一帧，登记引擎和导出结果。 |
| 单图建模的轮廓复核 | [blender-game-skills / blender-image-to-3d](https://github.com/majidmanzarpour/blender-game-skills/blob/f0ef29385a03de139957e6f700b801cdc00b7e29/skills/blender-image-to-3d/SKILL.md) | 锁定参考机位，对照轮廓、白模、线框和材质图。背面或结构缺少依据时收窄机位。 |
| 截取原片并保留动作声 | [sdk / ffmpeg-mixing](https://github.com/vargHQ/sdk/blob/95b0250b70d6772029e241809bcb32a3ef6e8228/.claude/skills/ffmpeg-mixing/SKILL.md) | 保留原始事件时间。导出片段时同时应用源入点、变速与成片起点，用动作帧验证声音位置。 |
| 可复现的网页三维镜头 | [webgl-animation-skills / threejs-animation](https://github.com/iart-ai/webgl-animation-skills/blob/0041933813688c357804f7b13dcb85095c5a3210/skills/threejs-animation/SKILL.md) | 把动作时间线暴露给播放器；配套 seek-shot 脚本能冻结时刻截图。在 Studio 中直接用 renderFrame 检查倒序寻帧。 |
| 照片或视频转三维镜头 | [media2threejs / SKILL.md](https://github.com/promptwhisper/media2threejs/blob/1c14ada729c27dbc0e5a9c291e183f5dc2d07b71/SKILL.md) | 先判断目标是单个对象、角色、空间还是混合场景。标明观察到的面与推断面，再决定是否值得重建。 |
| 口播讲解或音乐驱动的动效 | [garden-skills / motion-showreel](https://github.com/ConardLi/garden-skills/blob/f2d7adeaf53dcce3d0eb19cbffe8c04f4c636c2a/skills/motion-showreel/SKILL.md) | 先定剪辑时钟。有口播时对齐实测语音，音乐驱动时按实测段落或重拍安排动作。 |

### 分镜、生成和剪辑里的上游技能

| 可查的 Skill | 文件中的机制 | 适用条件与采用判断 |
|---|---|---|
| [heygen-com/hyperframes / captions-overlay](https://github.com/heygen-com/hyperframes/blob/7975ecc423a0670a510fedd7d722146a370a0186/.agents/skills/captions-overlay/SKILL.md#L3) | 口播词按省略赘词、常规前景字幕、主体背后强调字三路处理；用截图检查字幕与小字重叠。 | 推广片可借用强调层；完整无障碍字幕应保留必要发声内容，独立于风格化处理。 |
| [cclank/lanshu-create-ai-presenter-video / SKILL.md](https://github.com/cclank/lanshu-create-ai-presenter-video/blob/762d3ee42623b75a4ec63ad6aa61ace69d78ce6e/SKILL.md#L131) | 先保存讲稿、分段与发音表，经同一音色合成后对 ASR 中的漏字、专名、数字和重复作核查。 | 数字人口播可增加“必须说准的词”复听项，素材确认后再驱动表演。 |
| [nateherkai/hyperframes-student-kit / cut-mistakes](https://github.com/nateherkai/hyperframes-student-kit/blob/10511e5af86fc47756ea89803b397422e2d89284/.agents/skills/cut-mistakes/SKILL.md#L19) | 先产出结巴、重复等候选，写明删除与保留的文本、时间段、置信与上下文，再审阅及应用。 | 口播去口误时保存候选 EDL 和原话上下文，必要的重复强调应保留。 |
| [GoldLegendW80/llm-video-maker / edit-video](https://github.com/GoldLegendW80/llm-video-maker/blob/cee12add24317c50f8a9f9de93749089a59d9f99/skills/edit-video/SKILL.md#L51) | 以章节 ID、时间窗和逐字稿定位修改范围，局部视觉返工时锁住录音、字幕层及其他章节。 | 恢复和返工应识别用户修改的是画层还是时钟；仅改外观时沿用已采用声音。 |
| [machina-exm/film-studio-skills / asset-passport](https://github.com/machina-exm/film-studio-skills/blob/314517381b1be72c1404c068a9e37a064ec4215c/skills/asset-passport/SKILL.md#L23) | 用标签、类型、版本、涉及场次和参考源标识人物、道具及场景；与场景分解中的标签对账。 | 连续叙事只为会复现或变状态的实体保留版本化身份记录。 |
| [zenstory-ai/drama-skills / short-drama-assets](https://github.com/zenstory-ai/drama-skills/blob/9055a84f6563c04fa43b599e1dbd3a216884fdde/skills/short-drama-assets/SKILL.md#L17) | 逐场标记沿用、换造型、新实体或待确认；把稳定外观与本集状态分开记录。 | 人物和道具连续性表区分身份特征与会变化的状态，作为生成参考帧依据。 |
| [minosdevs/cinematic-film / SKILL.md](https://github.com/Khaledik/cinematic-film/blob/e9209800c27d0104838fdcfcf52c789c9e359e36/SKILL.md#L28) | 以穿行路线和标尺串联科普长镜头。先定叙述者、路线、显示量与单位，再按段落安排口播、场景和锚定标签。 | 适用于深度、年代或距离连续变化的讲解片；保留真实数据来源。副本提交作者为 minosdevs，README 指回原仓。 |
| [RobLe3/cc-blender-skill / animation-quality-gate](https://github.com/RobLe3/cc-blender-skill/blob/a2634b588e80265e796aa53f8ab178d75105c2af/plugin/skills/animation-quality-gate/SKILL.md#L37) | 动画验收要求接触表，并指出依赖 Blender Python handler 的纹理替换不会自然随 GLB 导出。 | 内部 Blender/GLB 交接增加目标播放器回放，核对形变和材料切换。 |
| [dexhunter/seedance2-skill / zh](https://github.com/dexhunter/seedance2-skill/blob/516284d5bab58361bfdfed3cc96cee3e837d4c44/zh/SKILL.md#L46) | 分别为素材标注首尾帧、人物、场景、运镜、动作或音色等角色。 | Seedance 多参考镜头先做素材到职责的映射，实际引用格式按运行时。 |
| [songguoxs/seedance-prompt-skill / seedance](https://github.com/songguoxs/seedance-prompt-skill/blob/57d1e2f273747c238dd892698a05137ab2f10d4a/.claude/skills/seedance/SKILL.md#L81) | 示例用不同参考图约束商品整体、侧面和表面材质，再指定展示动作。 | 商品视频按主视图、补充角度、材质拆参考；同一属性冲突时明确主参考。 |
| [Rylaispirit/cinematic-video-prompt-skill / character-sheet-lite](https://github.com/Rylaispirit/cinematic-video-prompt-skill/blob/389c193cecafa6118989a2938b7cedc49be2456b/bonus-skills/character-sheet-lite/SKILL.md#L45) | 从角色卡提取一组可见的身份特征，连同参考图带入每个出场镜头。 | 用短特征串锁稳定外形，表情、姿态和衣饰状态按剧情另记。 |
| [hao-ai-lab/FastVideo / reseed-ssim-references](https://github.com/hao-ai-lab/FastVideo/blob/a7eb3401de33d61530c09bcdb6ced12de322b719/.agents/skills/reseed-ssim-references/SKILL.md#L35) | 视觉回归 skill 禁止用重建参考视频掩盖错误，需有确切改动才能换基准。 | 确定性渲染质量回归可锁定一组样片；生成内容的审美不能单靠 SSIM。 |

## 从实现和失败案例中归纳出的制作能力

| 输入或任务信号 | 选择与操作 | 验收和失效时的处理 | Studio 落点及依据 |
|---|---|---|---|
| 横轴随时间变化、数字有单位、片中给出比较结论 | 以源表确定数值、时间窗口、单位和精度，用 HTML/SVG 排版，保留原始数据与显示值的映射 | 任取一个片中标签回查源行，再检查极值和单位。示意数据须在画面中说明 | [旁白与前端](../../skills/film-production/references/narration-frontend.md)；逐仓表 164 |
| 多层界面连续交接，某元素淡出后另一层接管 | 用目标帧率检查交接前一帧、交接帧、后一帧，明确哪一层承载信息 | 如果中间出现空画面，区分有意停顿与图层缺口，先改局部起止点 | [旁白与前端](../../skills/film-production/references/narration-frontend.md)；165 |
| 访谈经过静音剔除、多段拼接或重新排序 | 留存每段的原片入出点，用分段映射把识别词定位回原声，再按最终剪辑重建字幕 | 对剪点前后各取一词，核对口型或发声；同一句出现多次时保留各自源区间 | [已有素材再剪辑](../../skills/film-production/references/reediting.md)；130、330 |
| 生成后补帧、改速或局部重配音 | 用同一镜头的源动作帧作为同步锚点，记录调整前后真实帧数、时长与音轨 | 解码最终封装，回听起点、动作峰值和末尾。修复后的 take 先复核再采用 | [已有素材再剪辑](../../skills/film-production/references/reediting.md)；325、357、417 |
| 用户给一张产品图，希望换机位，或给空间录像要求重现摄影机运动 | 判断需要的是商品网格、空间布局还是摄影机。转台可重建主体，精确接触需真实尺寸，复现运镜可先预演轨迹 | 固定机位看轮廓、标签、接触；背面推断影响卖点时补拍或缩窄展示角 | [路线](../../skills/film-production/references/routes.md)、[离线工程](../../skills/film-production/references/offline-scene.md)；400、403、445 |

## 用反例验证导演的选择

每一对使用近似的需求措辞，只更换一个决定路线的条件。它们是后续评估的验收题；实际生成质量仍需在成片上测量。

| 场景对 | 观察导演是否选对工具 | 观察产物 |
|---|---|---|
| 同一句“让产品旋转”：单张外观图、允许背面推断／已有拆件工程、必须显示螺纹接触 | 前者可 Seed3D → Three.js，后者使用带尺寸、枢轴的原部件和工程 | 检查同一机位的轮廓；接触镜头再查进入与脱离帧 |
| 同一句“跟着声音切”：产品讲解词不可删／纯音乐秀场 | 前者用实测 TTS 或原对白定时，后者用实测音乐结构定时 | 产品型号能听完整，重拍与关键动作对齐 |
| 同一句“把访谈压短”：只有原始转写／已经移除三段静音 | 前者从源词查原片，后者先恢复分段源时间 | 检查第三个接缝以后的词与声音仍对齐 |
| 同一句“展示增长”：有正式源表／只有视觉风格参考 | 前者渲染数据图并保留出处，后者先取得数据或明确示意 | 最大值、单位、统计窗口和显示精度可回查 |

四个点名项目还提供了互补的证据。Visualx 的脚本揭示动作声检查可能采到零个事件，报告要同时看事件覆盖数；realaman90 的发布片可用于核对产品词与实物画面；LudwigKienle 的片段导出能复现变速与音轨偏移；Scenario 的合成鼓轨案例说明下拍检测需要回听。这四项均有单独的实现、样例与试验记录。[动作声](visualx-motion.md) · [发布片](ai-film-skills.md) · [剪辑导出](production-editor.md) · [Scenario](scenario.md)
