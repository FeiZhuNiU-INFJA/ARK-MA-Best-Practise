# VisualxIntelligence/motion-tools-and-skills

2026-11-24 取得主分支固定提交 `1d43beab2e6a49b6dbf6be1f77244ce94e36e179` 的完整源码归档，清点一级目录，抽读下列代表实现，并运行音画同步脚本。此前本场景的 research 未检出该仓库名，已有研究覆盖部分上游，如 video-shotcraft、pdoom-video 及 WhisperX。AaronAust1n 的本次中英文目录快照也未收录该仓库。它是此次单独指定的扩展来源。[Visualx 仓库快照](https://github.com/VisualxIntelligence/motion-tools-and-skills/tree/1d43beab2e6a49b6dbf6be1f77244ce94e36e179) · [AaronAust1n 目录快照](https://github.com/AaronAust1n/awesome-video-skills/blob/2003b5b3593e24d4cdd6bfc6ee0aca2097a79a92/README.md)

## 仓库收录结构

其作者从 10 月 6 日开始多轮取材，11 月 22–24 日加入 Blender、工程可视化、调色、照片视差、讲解语法和影片分析等内容。SOURCES 表有 118 条编号来源，包含移植代码、创作资料、许可受限仅作介绍的项目和作者自己的工作。条目数不可当作 118 套已在 Studio 验证的工具。根 MIT 的适用范围和各子目录的上游许可分别列在 README 与 SOURCES。[来源与版本登记](https://github.com/VisualxIntelligence/motion-tools-and-skills/blob/1d43beab2e6a49b6dbf6be1f77244ce94e36e179/SOURCES.md) · [根目录与许可说明](https://github.com/VisualxIntelligence/motion-tools-and-skills/blob/1d43beab2e6a49b6dbf6be1f77244ce94e36e179/README.md)

| 一级目录 | 固定快照的内容 | Studio 适用范围 |
|---|---|---|
| skills | 28 个直属目录，涉及产品片、文字动效、新闻插片、音乐片、等轴图、Blender 建模、配色、参考动效分析等。部分目录内含多项子 Skill | 按镜头选具体技巧或验收方法。例如成片要交独立透明字幕条时再查 lower-thirds |
| tools | 25 个直属目录。16 个仅有 NOTES.md，包括 WhisperX、Manim、Blender MCP、RIFE 等；其余 9 个含代码或相关资源，涉及无头渲染、音画同步、音乐分析、资产处理、网格与照片视差、影片分析等 | 先确认有脚本或可执行入口。NOTES 类型用于发现工具，实际接入要另行核对上游 |
| starters | 5 套，含 pdoom 音乐片引擎、15 种动效样片、纸片动画、WebGPU 水体、立体场景 | 挑与镜头相符的工程看真实时间函数和 GPU 要求 |
| engineering | 两项 Skill 和一项 AEC 指南，处理 brief 转 IFC 与建造顺序演示 | 用部件与楼层名称驱动出现次序，场景顺序由实际工程资料校正 |
| design | 3 个目录，涉及品牌视觉、字体和从网页采集设计依据 | 同一品牌跨片复用字号、颜色和字形；有原始品牌包时从原稿取值 |
| prompts | film-styles 和 video-prompts 两个目录，另有风格样例散在 starters | 创意选项用于比较候选，判断依据仍是需求和素材 |
| docs | 共通制作方法、引用边界、11 个专题指南目录与研究材料 | 教程按讲稿段落挑视觉表达，优先用真实数据和可核对的概念变化 |

计数按快照目录直接计算，排除 README。七部分入口分别可从仓库索引复核。[技能](https://github.com/VisualxIntelligence/motion-tools-and-skills/tree/1d43beab2e6a49b6dbf6be1f77244ce94e36e179/skills) · [工具](https://github.com/VisualxIntelligence/motion-tools-and-skills/tree/1d43beab2e6a49b6dbf6be1f77244ce94e36e179/tools) · [样板](https://github.com/VisualxIntelligence/motion-tools-and-skills/tree/1d43beab2e6a49b6dbf6be1f77244ce94e36e179/starters) · [工程](https://github.com/VisualxIntelligence/motion-tools-and-skills/tree/1d43beab2e6a49b6dbf6be1f77244ce94e36e179/engineering) · [设计](https://github.com/VisualxIntelligence/motion-tools-and-skills/tree/1d43beab2e6a49b6dbf6be1f77244ce94e36e179/design) · [提示](https://github.com/VisualxIntelligence/motion-tools-and-skills/tree/1d43beab2e6a49b6dbf6be1f77244ce94e36e179/prompts) · [文档](https://github.com/VisualxIntelligence/motion-tools-and-skills/tree/1d43beab2e6a49b6dbf6be1f77244ce94e36e179/docs)

## 对 Studio 有增量的四条路线

1. **单照片的小幅移镜。** photo-parallax 把地面和天空留在有深度的底板，借助可选分割将整件物体按中位深度归入同一前景层，导出裁切边界、深度与待补洞掩码。Three.js 页面用主体深度缩放运镜幅度，并在实际路径上做边缘检查。适合老照片或产品平面图的缓推、轻移；视差最大帧要检查遮挡后露出的像素，拟补画内容不能当成真实产品背面。Studio 可以先用已有 Seedream 分层和浏览器渲染验证镜头收益，再决定是否引入深度模型。上游模板按**秒**接收 renderFrame，移植到 Studio 时需由帧号除以 fps。[分层逻辑](https://github.com/VisualxIntelligence/motion-tools-and-skills/blob/1d43beab2e6a49b6dbf6be1f77244ce94e36e179/tools/photo-parallax/layers.py) · [视差镜头与时间入口](https://github.com/VisualxIntelligence/motion-tools-and-skills/blob/1d43beab2e6a49b6dbf6be1f77244ce94e36e179/tools/photo-parallax/template/parallax.js#L96-L166)
2. **透明字幕条与包装。** lower-thirds 导出后同时查看像素格式或 alpha 标记，并解码中间帧统计真实可透过面积。适合识别“工程内透明、导出后变黑底”的交付事故。用在 Studio 时，透明度标准应取决于设计；半幅标题、遮罩转场、全幅字幕背景的覆盖面积差异很大。成片内最终合成仍需查看深浅两种底色上的边缘。[输出 alpha 的解码检查](https://github.com/VisualxIntelligence/motion-tools-and-skills/blob/1d43beab2e6a49b6dbf6be1f77244ce94e36e179/skills/lower-thirds/scripts/render.mjs#L195-L209)
3. **同一场景多镜色差。** color-grade 的 match_grade 以参考镜头为目标，测量全局亮度与色彩描述，拟合通道平衡、曝光、黑位及饱和度，再输出 .cube。适合实拍和生成内容相接处的局部返工。项目说明限制了对数素材的处理；两镜内容分布不同时，全局调色可能把有意的光线或品牌色一并改掉，采用前应在目标区域与原图稿对照。[匹配目标与描述量](https://github.com/VisualxIntelligence/motion-tools-and-skills/blob/1d43beab2e6a49b6dbf6be1f77244ce94e36e179/skills/color-grade/match_grade.py#L32-L100) · [输入与适用边界](https://github.com/VisualxIntelligence/motion-tools-and-skills/blob/1d43beab2e6a49b6dbf6be1f77244ce94e36e179/skills/color-grade/NOTES.md)
4. **技术讲解的正确性。** 建造顺序样板从网格名提取楼层与阶段，据此编排结构、机电、围护和屋顶；给出一份可复查的先后关系。对设备组装、产品拆解也可先从 CAD 或真实手册写清部件先后与依赖，再按时间轴可视化。样板中“围护滞后两层”是该模板的默认值，应用到特定建筑前需取得项目依据。对于概念型讲解，八种语法卡的可迁移办法是按本段需要展示的因果关系选择画法，贯穿公式与图示的同一变量使用同一颜色。[按楼层构造时间线](https://github.com/VisualxIntelligence/motion-tools-and-skills/blob/1d43beab2e6a49b6dbf6be1f77244ce94e36e179/engineering/skills/build-sequence-film/template/film.js#L31-L66) · [八种讲解语法](https://github.com/VisualxIntelligence/motion-tools-and-skills/blob/1d43beab2e6a49b6dbf6be1f77244ce94e36e179/docs/guides/explainer-grammar/NOTES.md)

## 本地验证：同步检查器能证明什么

使用固定提交的 Node 脚本、已有 FFmpeg 和 ffprobe，无额外模型。构造 4 秒、24 fps、96×64 黑画面和 12 kHz 单声道 PCM 的 MKV。音轨为 240 Hz 正弦波，振幅从 0.09 在第 2.00–2.05 秒升至 0.18，再回原值；三次传同一音画文件，分别把 `[2.0]`、`[2.4]`、`[0.5]` 作为 `--cues-file`。通过传入标记测试时间差，实际视觉内容保持一致。[受测脚本](https://github.com/VisualxIntelligence/motion-tools-and-skills/blob/1d43beab2e6a49b6dbf6be1f77244ce94e36e179/tools/sync-check/sync-check.mjs)

| 指定视觉事件 | 上游实际输出 | 可得结论 |
|---|---|---|
| 2.00 秒 | 音频瞬态 2.00 秒，偏移 0 ms，1/1，退出 0 | 能找到与指定时刻重合的音量起点 |
| 2.40 秒 | 最近瞬态仍为 2.00 秒，偏移 −400 ms，0/1，退出 1 | 默认 ±100 ms 容差可检出此例的错位 |
| 0.50 秒 | 实际检查 0/0，退出 0 | 首秒事件会被过滤，成功退出可能没有覆盖任何目标事件 |

源代码还过滤末尾 0.6 秒，并用音量变化标记突然变响或切入安静。这三组输出支持一项具体改进：报告同时记“期望检查几个事件、实际测了几个、偏差是多少”。有声卡扣或按键应取定稿中的真实接触帧，并在混音中听是否恰好一次；明确静音、无拟音或故意错拍的镜头沿用其创作意图。黑画面也能通过第一组，说明此工具不会替人判断接触动作是否真的出现在画面。[过滤和判分逻辑](https://github.com/VisualxIntelligence/motion-tools-and-skills/blob/1d43beab2e6a49b6dbf6be1f77244ce94e36e179/tools/sync-check/sync-check.mjs#L64-L92)

## 哪些建议需保留原适用范围

film_gate 对切点和字幕区域作排除，并输出需回看的低运动或空画面。源码中的快速运动比例来自上游小样偏好，蓝紫色占比也可触发红灯。Studio 可以采用“疑点＋时间范围”的输出方式，纪录片证词、静止图表与品牌配色仍按用户需求审片。上游收录的 Blender 5.2/5.3 资料要在实际二进制上验证 API；当前沙箱还保有 3.0.1 备用安装器。此类资料适合进入深层专题，保持现有默认工具入口。上文小样仅运行同步检查器，未下载深度模型，未部署 Blender、Unreal 或 MCP 服务。[film_gate 的标定与限制](https://github.com/VisualxIntelligence/motion-tools-and-skills/blob/1d43beab2e6a49b6dbf6be1f77244ce94e36e179/tools/film-analysis/film_gate.py#L1-L80) · [Blender 收录说明](https://github.com/VisualxIntelligence/motion-tools-and-skills/blob/1d43beab2e6a49b6dbf6be1f77244ce94e36e179/skills/blender-agent-skills/NOTES.md) · [Studio 离线渲染](../../skills/film-production/references/offline-scene.md)
