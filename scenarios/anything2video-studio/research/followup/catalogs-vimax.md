# 资源发现、中文技能集合与 ViMax：候选 1、2、5、7

2026-11-21。源码固定版本见 [source-index.json](source-index.json)。本组通过 Git 浅克隆取得三个项目；YGtemple 首次克隆临时失败，随后公开 Git HEAD 核验与固定提交归档取源成功，提取340个文本文件。没有执行上游代码、安装上游 Skill 或调用它们的模型服务。

## AaronAust1n/awesome-video-skills

`2003b5b3593e24d4cdd6bfc6ee0aca2097a79a92`。仓库实际只有英文/中文 README，本次未发现独立 LICENSE 或执行 Skill。它以代码渲染为中心，将 Remotion、HyperFrames、Blender、Manim、FFmpeg 等渲染/编辑/控制/生成方法分类；[README.md:5](https://github.com/AaronAust1n/awesome-video-skills/blob/2003b5b3593e24d4cdd6bfc6ee0aca2097a79a92/README.md#L5) 明确把 prompt 模型工作流另列。

可采用“先判断表达/素材需要，再选制作方式”的发现分类，契合通用 anything2video 的 hybrid route。没有自己的生成器、任务账本或验收器，不作为可安装的生产执行 Skill。README 的 stars/活跃度是2026-10-07快照，不能当作本次实时统计。它给出的新下游项目仍是待核查线索；本轮不扩张到数百个仓库。P3，来源目录。

## clonn/awesome-agent-video-skills

`5747288335fffc2f599cde0d41f0dd54d700f51d`，根 LICENSE 为 MIT。它比单 README 更有工程价值：data/repos.json、来源/判断缓存、catalog、skills卡片、离线 build/validate 脚本。[scripts/build.py:1](https://github.com/clonn/awesome-agent-video-skills/blob/5747288335fffc2f599cde0d41f0dd54d700f51d/scripts/build.py#L1) 明确从数据生成 README/catalog/卡片，不是在渲染影片；skills/*.md 是描述卡片，不是打包了被索引工具的执行实现。

[docs/choosing-a-stack.md:1](https://github.com/clonn/awesome-agent-video-skills/blob/5747288335fffc2f599cde0d41f0dd54d700f51d/docs/choosing-a-stack.md#L1) 先分“已有素材剪辑、解说、宣传、故事、数字人”，再选渲染底座。适合 P2 维护 `capability_catalog`：能力、适用任务、依赖、许可证、来源、实测状态；只把已配置/实测项暴露给运行时，不让 Agent看到链接就宣称工具可用。

[docs/methodology.md:1](https://github.com/clonn/awesome-agent-video-skills/blob/5747288335fffc2f599cde0d41f0dd54d700f51d/docs/methodology.md#L1) 明确分类、SAFE/CAUTION 来源与README审查边界。它未安装/运行所列仓库，小 holdout 的分类与安装选择实验也不能证明影片质量。采用“来源判断与本项目验证分开”，不把模型置信度或星数变成质量门槛，不加入 TypeSafe 等额外凭据。

## YGtemple/video-skills-collection

`1123a648e5549df77ef448bc0e44a412fa2bf4bc`，MIT。真实提供20个顶层 Skill、参考文档及部分脚本/模板。**可选择性借鉴产品视觉圣经、故事因果链与代码动画机制；不适合原样安装。**

[module-a-product-tvc.md:20](https://github.com/YGtemple/video-skills-collection/blob/1123a648e5549df77ef448bc0e44a412fa2bf4bc/skills/video-prompt-master/references/module-a-product-tvc.md#L20) 从真实参考图提取比例、部件数量/排列、材质、标志、附件及4–8个身份锚点，未知功能不当卖点。第36行把广告概念绑定产品形态、材质、操作和结果，不靠随机炫光；后续要求起点/过程/终点、单主动作、声音桥与稳定英雄镜头。适合广告 profile 的提示词编译参考，但其30秒/6–9镜/16:9默认不是通用硬规则，文本提示词不是30秒实际调用成功证明。

[video-ref-image-master/SKILL.md:110](https://github.com/YGtemple/video-skills-collection/blob/1123a648e5549df77ef448bc0e44a412fa2bf4bc/skills/video-ref-image-master/SKILL.md#L110) 分角色/场景/道具参考，逐镜复述核心特征；仍主要是文本策略，不能只凭写“多角度一致”就认定图像一致。其 `@image` 和 image_reference_url_list 必须转换当前 Ark实际附件 schema，MJ 的 stylize/weird/chaos 不当作 Seedream参数。

**明显的个人规范污染。** [video-generation-preferences/SKILL.md:20](https://github.com/YGtemple/video-skills-collection/blob/1123a648e5549df77ef448bc0e44a412fa2bf4bc/skills/video-generation-preferences/SKILL.md#L20) 禁止自动端到端、要求逐阶段确认和用户自制资产，固定无字幕/无BGM/禁TTS，并含作者机器绝对路径。video-ref-image-master第20行亦继承这些限制。这些是上游个人偏好，不能覆盖本项目用户已授权的自动生图、生视频、代码字幕和音乐要求。研究这些文件不等于调用其 Skill或接受其操作指令。

**真正的代码模块与限制。** [render_frames.js:1](https://github.com/YGtemple/video-skills-collection/blob/1123a648e5549df77ef448bc0e44a412fa2bf4bc/skills/pure-code-animation/assets/engine-template/render_frames.js#L1) 使用 Playwright、window.render(t)、字体等待和有限浏览器重建，有实际逐帧渲染；timeline.js 是画面/音效单一时间表。模板硬编码1920×1080/30fps并按帧文件存在续渲，不能继承这种弱缓存，需当前内容指纹和任务配置。

[jy_wrapper.py:1](https://github.com/YGtemple/video-skills-collection/blob/1123a648e5549df77ef448bc0e44a412fa2bf4bc/skills/jianying-editor/scripts/jy_wrapper.py#L1) 有真实多轨草稿封装；Windows导出服务与macOS人工打开/导出路径见 core/windows_export_agent.py。8x Linux不是Windows剪映桌面，草稿写成功不等于已导出MP4。暂不迁入桌面依赖或其绝对路径。P1/P2选择契约，保留现有无界面交付。

## HKUDS/ViMax

`fd4b72e7731be6e5f88486206d25ea59849b0285`，MIT。真实 Python多阶段 Idea2Video/Script2Video/Novel2Video，以及独立 Agent Loop、TUI/Web和生成适配器。值得借鉴依赖/参考/实体机制，不建议用它替换 Managed Agent运行时。

**镜头依赖与分层参考，P1。** [camera_image_generator.py:20](https://github.com/HKUDS/ViMax/blob/fd4b72e7731be6e5f88486206d25ea59849b0285/agents/camera_image_generator.py#L20) 建立父子机位/内容包含关系；[script2video_pipeline.py:268](https://github.com/HKUDS/ViMax/blob/fd4b72e7731be6e5f88486206d25ea59849b0285/pipelines/script2video_pipeline.py#L268) 按依赖生成帧/镜头并 asyncio.gather。相同产品场景先确定广景、再制作细节/操作，相关镜头从已接受的父参考继承；独立镜头可并行，不能依赖未审素材。

上游相机规则倾向单一根和景别逐级过渡，不是所有主题适用。当前应使用允许多个独立场景的 DAG，不强制所有影片都用同一机位树，不强迫为父机位额外花钱生成无用转场。原生工具调用的实际并发能力也需独立验证，Python gather 不能证明 MA工具在服务端并行。

[reference_image_selector.py:153](https://github.com/HKUDS/ViMax/blob/fd4b72e7731be6e5f88486206d25ea59849b0285/agents/reference_image_selector.py#L153) 先对大参考库文字筛选、再真正用图像选择，输出索引和元素到参考的绑定。比所有图片塞进prompt更有价值；但文字筛选不得丢弃本镜关键 canonical identity，数量限制由当前 API surface决定，不照搬其8图。

**实体与多视图，P1。** global_information_planner.py 通过稳定ID合并同一角色的跨场景名字，把静态特征与动态服装分开；character_portraits_generator.py 以正面参考生成侧/背面。可推广为角色/道具/场景实体和参考版本；新视角仍是生成候选，不能自动成为产品真相，未知背面需设计依据。

**上下文与工件恢复，P1/P2。** [context_compactor.py:70](https://github.com/HKUDS/ViMax/blob/fd4b72e7731be6e5f88486206d25ea59849b0285/agent_runtime/context_compactor.py#L70) 保留近期消息、已完成操作、文件、错误、剩余工作，并将摘要标成 reference context。当前 MA 可借鉴按需读取和小型工件摘要，避免不断重读完整分镜/Skill。不要为此引入第二套AgentLoop或把工具图像观察伪装成新用户请求。

**保留当前更强的恢复保护。** pipeline多处按路径存在复用；[seedance_yunwu_api.py:14](https://github.com/HKUDS/ViMax/blob/fd4b72e7731be6e5f88486206d25ea59849b0285/tools/video_generator_doubao_seedance_yunwu_api.py#L14) 仍有1.0模型、单/双帧、5/10秒、create retry 与 Yunwu端点。采用 protocol/依赖思想，不复制缓存、自动付费重提或旧参数，不引入新供应商。[tools/protocols.py:1](https://github.com/HKUDS/ViMax/blob/fd4b72e7731be6e5f88486206d25ea59849b0285/tools/protocols.py#L1) 的可注入图像/视频接口可映射当前 Ark native 工具。

源码存在不代表 ViMax在当前8x已端到端验证。角色类名称也不证明每阶段需要独立MA session或runtime subagent。优先在已有一个 MA session内增加工件、参考选择和依赖计划。
