# 端到端 AI 视频生成：开源项目、Agent Skills 与工作流调研

> 调研范围：仅研究基于外部大模型 API（例如 Seedance、Seedream、Kling
> 等）、代码（Python、Three.js、Remotion 等）和第三方工具 API（例如
> Blender Python API）的端到端 AI 视频生产系统。
>
> 不包含：本地部署扩散模型、训练或微调视频模型、单纯的视频生成模型介绍，以及只负责剪辑的孤立工具。
>
> 说明：本文是基于项目公开介绍、README
> 和此前初筛结果整理的技术调研。项目功能、模型
> Provider、许可证和维护状态可能变化，正式选型前应检查对应仓库的当前版本、文档和
> License。

------------------------------------------------------------------------

## 1. 目标定义：什么是端到端 AI 视频生成

这里的
End-to-End（E2E）不是指单个模型一次性生成完整视频，而是指用户输入一个创意或主题，系统能够自主完成从创意到最终成片的全过程。

例如：

**输入：**

> 制作一条 60 秒的电影级汽车广告，突出速度感、科技感和豪华感。

**输出：**

完整的 60 秒 MP4 视频，包括脚本、分镜、场景与产品素材、AI
视频镜头、配音、音乐、字幕、剪辑和最终合成。

### 1.1 技术边界

  -------------------------------------------------------------------------
  纳入范围                              排除范围
  ------------------------------------- -----------------------------------
  Agent 驱动的完整视频生产              单纯的视频生成模型

  Script → Storyboard → Assets → Video  仅图片转视频的工具
  → Final Cut                           

  Seedance、Seedream、Kling 等外部 API  本地部署 ComfyUI、SD、WAN
                                        等生成模型

  Python、Three.js、Remotion、Blender   自己训练或微调视频生成模型
  API                                   

  自动质量评估、返工和最终合成          仅提供剪辑功能的工具
  -------------------------------------------------------------------------

### 1.2 E2E 能力分级

-   **A级：** 输入创意，系统能够自动完成视频生产并输出成片。
-   **B级：** 完整制作流程已具备，但部分阶段需要人工确认或参与。
-   **C级：** 只覆盖部分生产环节，不作为主要 E2E 研究对象。

------------------------------------------------------------------------

## 2. 值得研究的开源项目

### 2.1 完整视频生产系统

#### 1. OpenMontage

-   仓库：https://github.com/charliewwdev/OpenMontage
-   定位：从创意到短剧、短视频、产品广告的 AI 视频生产工作流。
-   关注能力：
    -   Script、Cast、Storyboard 等前期制作环节。
    -   Seedream、Seedance 等外部模型 API 接入。
    -   角色和场景参考图。
    -   Voice、Edit、Export 等后期环节。
    -   分阶段执行和自动化执行。
-   研究价值：外部模型 API 与完整视频生产 Pipeline 的结合，尤其适合研究
    Seedance、Seedream 的实际工作流集成。
-   核查事项：确认仓库当前 Provider
    实现、模型版本、异步任务处理方式和许可证。

#### 2. NodeTool

-   仓库：https://github.com/nodetool-ai/nodetool
-   定位：Agent-first Creative Workspace / AI 创作工作空间。
-   关注能力：
    -   Agent 辅助故事和镜头规划。
    -   角色、分镜和视频片段生成。
    -   先审核静态分镜，再生成成本更高的视频片段。
    -   自定义模型 Provider 和工作流节点。
-   研究价值：研究 Agent
    如何组织创作步骤，以及如何通过"先审核关键帧，再生成视频"控制成本和质量。
-   核查事项：确认当前版本的端到端视频导出路径，以及外部 API Provider
    的具体支持情况。

#### 3. LumenX

-   仓库：https://github.com/alibaba/lumenx
-   定位：Pipeline-first 的 AI 漫剧和视频生产平台。
-   典型流程：
    -   剧本分析
    -   角色、场景、道具提取
    -   视觉风格定义
    -   分镜生成
    -   资产生成
    -   视频生成
    -   合成与导出
-   关注能力：
    -   Character Sheet 和角色一致性。
    -   多模型适配。
    -   I2V、R2V 等视频生成模式。
    -   批量生成和任务状态追踪。
-   研究价值：确定性生产
    Pipeline、跨镜头共享资产，以及如何管理角色、场景、道具等上下文。
-   核查事项：确认当前版本对 Seedance 等外部 Provider
    的实际适配情况，避免将路线图或演示能力误认为已交付能力。

#### 4. SEME OpenDirector

-   仓库：https://github.com/seme-org/open-director
-   定位：多 Agent 协作的 AI 视频制作流程。
-   关注能力：
    -   多 Agent 分工完成导演、脚本、分镜和制作任务。
    -   配音、背景音乐、分镜和成片流程。
-   研究价值：研究 Agent 自主决策、角色分工、阶段间交接和失败恢复。
-   核查事项：确认各 Agent 的实际职责、是否支持外部
    API，以及能否无人工干预完成完整视频导出。

#### 5. OpenDirector（ThinkFlowLab）

-   仓库：https://github.com/ThinkFlowLab/OpenDirector
-   定位：本地 AI 视频创作工作室。
-   关注能力：
    -   对话式创意生成。
    -   Canvas 素材管理。
    -   图片、视频、音频生成。
    -   素材编辑与迭代。
    -   Timeline 组织镜头。
    -   MP4 导出。
-   研究价值：Agent、Canvas 和 Timeline 结合的交互式制作环境。
-   核查事项：确认外部模型 Provider
    的覆盖范围、是否存在本地模型依赖，以及端到端自动化程度。

#### 6. AI Video Production Editor

-   仓库：https://github.com/LudwigKienle/ai-video-production-editor
-   定位：本地优先的 AI 视频制作工作站。
-   关注能力：
    -   Script → Director → Storyboard → Filming → Edit → Color →
        Export。
    -   不同镜头选择不同模型。
    -   3D Previsualization。
    -   镜头运动和 3D 场景预演。
    -   素材、镜头和项目文件管理。
-   研究价值：研究如何把导演规划、镜头预演和生成式视频生产结合起来。
-   核查事项：检查当前 Provider 支持和 3D 预演是否依赖特定本地组件。

#### 7. Toon Studio

-   仓库：https://github.com/aroga2/toon-studio
-   定位：脚本驱动的动画/视频自动化生产。
-   关注能力：
    -   JSON 剧本。
    -   角色和分镜。
    -   视频生成。
    -   配音、音乐。
    -   MP4 输出。
-   研究价值：确定性、结构化数据驱动的 E2E 生产流程。
-   核查事项：确认支持的外部 API、生成质量控制和项目维护状态。

#### 8. AI Video Studio

-   仓库：https://github.com/adityapratap0077-cloud/ai-video-studio
-   定位：支持 BYOK（Bring Your Own Key）的 AI 视频工作室。
-   关注能力：
    -   Provider 抽象。
    -   脚本、分镜、视频和配音流程。
-   研究价值：研究 API Key 管理、Provider 抽象和多模型接入。
-   核查事项：确认实际 E2E 自动化程度，而不只是前端工作台。

#### 9. OpenFilm

-   仓库：https://github.com/openfilm/openfilm
-   定位：通过 Coding Agent 编写和组织视频项目。
-   关注能力：
    -   Agent 编写整个视频项目。
    -   HTML 页面定义镜头。
    -   Three.js、WebGL、Canvas、CSS 制作画面。
    -   将生成的视频、图片、音频嵌入时间线。
    -   Studio 可视化编辑和导出。
-   研究价值：Code-first 视频生产。Agent
    可以编写可执行场景，再通过渲染和合成形成视频。
-   核查事项：确认项目实际能力、渲染机制和外部视频生成 API 的集成程度。

### 2.2 补充项目

  -----------------------------------------------------------------------------------------------------------------------
  项目                    仓库                                                   主要研究价值
  ----------------------- ------------------------------------------------------ ----------------------------------------
  Production Crew         https://github.com/shuffleo/production-crew            Seedance/Kling API、DaVinci
                                                                                 MCP、Remotion、FFmpeg 的制作编排

  Video Production Skills https://github.com/sb-dev/video-production-skills      面向 Agent
                                                                                 的导演、分镜、镜头、连续性、剪辑和评估
                                                                                 Skills

  FireRed-OpenStoryline   https://github.com/FireRedTeam/FireRed-OpenStoryline   MCP 视频编辑工具、自然语言剪辑、Style
                                                                                 Skills、人工介入

  Video Shotcraft         https://github.com/Vincentwei1021/video-shotcraft      产品宣传片和电影化镜头设计

  Remotion Skills         https://github.com/remotion-dev/skills                 Agent 使用 React/Remotion 编写视频

  HyperFrames             https://github.com/heygen-com/hyperframes              HTML/CSS 动画转视频，适合代码生成画面

  Scenario Skills         https://github.com/scenario-labs/skills                图片、视频、音频、3D 生成与工具协作

  MoviePy                 https://github.com/Zulko/moviepy                       Python 视频编辑和合成

  Blender MCP             https://github.com/ahujasid/blender-mcp                Agent 通过 MCP 操作 Blender
  -----------------------------------------------------------------------------------------------------------------------

> 补充项目中有些只覆盖 E2E
> 的某一环节，应作为工具或方法论参考，不应直接认定为完整端到端系统。

------------------------------------------------------------------------

## 3. 三种 E2E 系统架构路线

### 3.1 Agent-first

代表：NodeTool、SEME OpenDirector。

核心思想：

-   Agent 自主理解创意。
-   自主规划制作步骤。
-   根据当前结果决定下一步。
-   调用图像、视频、音频和剪辑工具。
-   发现问题后自主调整和重试。

优势： - 灵活，适合创意探索。 - 能处理非标准化任务。 -
可根据生成结果动态调整方案。

挑战： - 执行路径不稳定。 - 难以保证每次输出的一致性。 -
成本、时延和失败恢复较难控制。

### 3.2 Pipeline-first

代表：LumenX、OpenMontage、Toon Studio。

核心思想：

-   预先定义生产阶段。
-   每个阶段有明确输入和输出。
-   通过结构化数据在阶段间传递信息。
-   Agent 在每个阶段内完成决策和工具调用。

优势： - 可追踪、可复现。 - 易于并发、重试和断点续跑。 -
方便管理任务状态和生产成本。

挑战： - 流程设计需要较多前期工作。 - 面对开放式创意时可能不够灵活。

### 3.3 Code-first

代表：OpenFilm、Remotion、Three.js 相关工作流。

核心思想：

-   Agent 通过代码描述场景、动画、镜头和时间线。
-   使用浏览器、Three.js、Remotion 或 Blender 执行。
-   将外部生成式视频素材与程序化画面组合。

优势： - 精确控制布局、运动、文字、图表和转场。 -
可版本管理、测试和重复渲染。 - 对确定性视觉内容控制力强。

挑战： - 复杂写实画面仍需要外部生成模型。 - Agent
编写的代码需要运行时验证。 - 渲染资源和性能需要管理。

### 3.4 推荐的混合架构

成熟系统建议采用：

**Pipeline 负责总体生产，Agent 负责阶段决策，Code Tools
负责确定性执行。**

-   Pipeline：管理阶段、状态、依赖、并发、重试。
-   Agent：生成创意、脚本、分镜、Prompt，判断和迭代。
-   Tools：调用图像/视频/音频 API、Blender、Remotion、FFmpeg。
-   Human-in-the-loop：在关键节点允许人工审核和修改。

------------------------------------------------------------------------

## 4. 端到端视频生产方法论

### Stage 0：Creative Brief

输入： - 视频主题和创意。 - 目标受众。 - 视频时长。 - 视频比例。 -
视觉风格。 - 发布平台和用途。 - 品牌、产品或人物参考资料。

输出：结构化 Creative Brief。

### Stage 1：Pre-production

主要任务： 1. 创意理解和故事构思。 2. 生成脚本和旁白。 3. 拆分场景。 4.
规划镜头。 5. 定义视觉风格和角色。 6. 确定镜头时长、景别、运镜和转场。

输出： - Script - Scene List - Storyboard - Shot List - Style Guide

### Stage 2：Visual Development

主要任务： 1. 生成角色参考图。 2. 生成场景参考图。 3.
生成道具和产品参考图。 4. 生成关键帧。 5. 检查角色和场景的一致性。 6.
审核分镜，必要时修改。

输出： - Character Sheets - Scene References - Prop References -
Keyframes - Visual Assets

### Stage 3：Video Generation

主要任务： 1. 根据镜头特点选择 T2V、I2V 或多参考图视频生成。 2.
为镜头选择视频模型和参数。 3. 生成 Prompt 和参考素材。 4.
并发生成多个候选视频。 5. 自动评估候选片段。 6. 不合格镜头重新生成。

输出：Shot Clips。

### Stage 4：Audio & Post-production

主要任务： 1. 生成旁白和角色对白。 2. 生成或选择背景音乐。 3. 生成音效。
4. 组织镜头顺序和时长。 5. 添加转场。 6. 处理字幕。 7.
调整音画同步和音量。 8. 进行必要的调色和画面处理。

输出：Final Timeline。

### Stage 5：Final Rendering

主要任务： - 按目标分辨率和帧率渲染。 - 混合音频。 - 封装 MP4/MOV。 -
检查文件完整性、时长、分辨率、音画同步。 - 输出最终成片。

------------------------------------------------------------------------

## 5. 端到端系统必须解决的六类质量问题

生成一组镜头并拼接起来，不等于生成了一部完整视频。完整 E2E
系统还需要解决：

1.  **故事连续性：** 前后镜头讲述同一个故事，叙事逻辑成立。
2.  **角色连续性：** 人物外观、服装、身份在不同镜头中保持一致。
3.  **空间连续性：** 场景、物体和人物的位置关系合理。
4.  **时间连续性：** 镜头衔接、动作和时间逻辑自然。
5.  **叙事节奏：** 镜头时长、信息密度和情绪变化符合视频目的。
6.  **音画一致性：** 旁白、对白、动作、音乐和画面匹配。

建议将这些维度纳入自动质量评价体系，并结合人工审核。

------------------------------------------------------------------------

## 6. 核心技术栈建议

  ----------------------------------------------------------------------------------
  层次                    建议技术                作用
  ----------------------- ----------------------- ----------------------------------
  Agent Orchestration     LangGraph               Agent 工作流、状态管理、人工介入

  Skills                  Markdown + JSON Schema  描述制作方法、约束和工具调用规范

  Tool Interface          MCP + Python Functions  统一外部工具调用

  Backend                 FastAPI                 API 和任务服务

  Task Queue              Celery / Redis          异步任务、并发、重试

  Project State           PostgreSQL              项目、镜头、任务、版本状态

  Asset Storage           MinIO / S3              图片、视频、音频和渲染文件

  Image Generation        Seedream 等外部 API     角色、场景、道具、关键帧

  Video Generation        Seedance、Kling 等外部  镜头视频生成
                          API                     

  Audio Generation        外部 TTS / 音频 API     旁白、对白、音乐、音效

  3D Production           Blender Python API      3D 场景、精确运镜、预演

  Programmatic Video      Remotion / Three.js     动画、文字、图表、程序化画面

  Video Processing        FFmpeg                  拼接、混音、转码、封装
  ----------------------------------------------------------------------------------

### 6.1 不要让视频生成模型承担所有工作

例如，一段 30 秒的科技产品宣传片可以采用：

-   Seedream：生成产品和场景视觉素材。
-   Blender：制作精确的 3D 产品运动和摄像机轨迹。
-   Seedance：将关键帧和运动参考转化为具有真实感的视频镜头。
-   Remotion：制作文字、图表、转场和品牌动画。
-   FFmpeg：完成音视频混合、剪辑和最终封装。

核心原则：

**AI 负责难以程序化的创意和真实感；代码负责可控性、精确性和重复性。**

------------------------------------------------------------------------

## 7. 镜头级生产单元：核心数据设计

建议把每个镜头设计成独立、可持久化的生产任务。

示例：

``` json
{
  "project_id": "project_001",
  "shot_id": "shot_001",
  "scene_id": "scene_001",
  "duration_seconds": 5,
  "description": "产品从黑暗中缓缓显现",
  "camera": {
    "shot_type": "close_up",
    "movement": "slow_dolly_in"
  },
  "visual_style": "cinematic",
  "generation": {
    "mode": "image_to_video",
    "provider": "seedance",
    "model": "configured_model_id",
    "prompt_version": 1
  },
  "references": {
    "character_ids": [],
    "scene_id": "scene_001",
    "asset_ids": ["asset_product_001"],
    "keyframe_ids": ["keyframe_001"]
  },
  "status": "pending",
  "candidates": [],
  "selected_candidate_id": null,
  "evaluation": null
}
```

每个镜头应保留： - 镜头描述和参数。 - 参考图片及素材。 - 模型和 Prompt
版本。 - 多次生成的候选视频。 - 质量评估结果。 - 最终选定版本。 -
失败原因、重试次数和成本。

这样可以： - 并行生产镜头。 - 只重新生成失败镜头。 - 追踪不同模型和
Prompt 的效果。 - 支持断点续跑。 - 复用角色、场景和素材。 -
统计单镜头及整部视频成本。

------------------------------------------------------------------------

## 8. 推荐优先研究顺序

  优先级   项目                重点研究问题
  -------- ------------------- -----------------------------------------------
  1        OpenMontage         Seedance/Seedream API 与完整视频生产 Pipeline
  2        NodeTool            Agent 如何规划镜头、生成分镜和视频
  3        LumenX              角色、场景、资产管理和多阶段生产
  4        SEME OpenDirector   多 Agent 自主协作和阶段交接
  5        OpenFilm            代码生成视频、确定性动画和时间线合成
  6        Toon Studio         结构化脚本驱动的自动化生产

建议先对前三个项目做源码级分析，再用 SEME OpenDirector 对比多 Agent
架构，最后研究 OpenFilm 的 Code-first 方案。

------------------------------------------------------------------------

## 9. 源码级调研清单

对每个候选项目，建议统一回答以下问题：

  研究维度   需要确认的问题
  ---------- -----------------------------------------------
  创意输入   输入是自然语言、结构化 Brief，还是剧本？
  视频规划   如何将创意拆成场景和镜头？
  分镜生成   如何决定景别、运镜、构图和时长？
  资产管理   如何生成和复用人物、场景、道具参考素材？
  模型路由   如何针对不同镜头选择 Seedance、Kling 等模型？
  API 调度   如何管理异步任务、并发、轮询、超时和重试？
  一致性     如何保持人物、场景和产品跨镜头一致？
  自动审核   如何判断视频是否符合分镜要求？
  返工机制   如何只重做不合格镜头？
  音频       如何生成和安排旁白、对白、音乐和音效？
  后期合成   如何组织时间线、转场、字幕和最终渲染？
  状态管理   是否支持断点续跑、版本管理和任务恢复？
  成本管理   如何估算、记录和优化模型调用成本？
  人工介入   哪些环节需要审批，如何保存修改结果？
  许可证     是否允许商用、修改和集成？

### 9.1 核心衡量指标

**从用户输入创意到最终输出一条可发布视频，需要多少人工干预？**

建议同时衡量： - E2E 自动完成率。 - 单条视频人工干预次数。 -
镜头首次生成通过率。 - 镜头返工率。 - 角色/场景连续性评分。 -
音画同步质量。 - 最终成片可发布率。 - 单分钟成片成本。 - 总生产时长。

------------------------------------------------------------------------

## 10. 最终建议

建议将目标定义为：

**一个能够调用外部图像、视频、音频模型
API，自主完成导演、分镜、拍摄、后期和成片输出的通用 AI Film Agent。**

系统不把本地视频生成模型作为依赖。

架构上采用：

-   Pipeline 管理总体生产。
-   Agent 负责每个阶段的创意和决策。
-   Skills 固化专业制作方法。
-   MCP / Python Tools 提供外部能力。
-   外部模型 API 负责生成视觉和音频内容。
-   Blender、Three.js、Remotion 负责可控的程序化画面。
-   FFmpeg 负责最终音视频处理和封装。
-   质量评估和人工审核共同保证最终成片质量。

最重要的设计原则是：**将每个镜头作为独立、可追踪、可重试、可评估的生产单元；将整部视频作为有明确依赖关系的制作项目。**

这样系统才能从简单的"Prompt
拼接器"进化为真正具备导演、摄影、制作和后期能力的端到端视频生产 Agent。
