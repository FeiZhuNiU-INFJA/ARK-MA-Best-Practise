---
name: film-production
description: 根据主题、要求和文本、图片、视频或音频制作完整成片，支持广告、故事、讲解、纪录片、音乐视频、混剪及返工。通过素材复用、Seed 生成工具与确定性渲染完成可验收、可重放的交付。
---

# 制作完整视频

先按[任务场景](references/profiles.md)选择入口。有锁定素材、指定源工程或明确改版要求时，从输入和交付约束进入；从零创作时按叙事目的进入。场景决定观众需要看到或听到什么，具体镜头的输入决定使用哪种工具。混合任务可逐镜进入另一个分支。例如产品广告里的软件操作镜头沿用真实界面，片尾系列图卡则可以共用一个可编辑模板。续作已有工程时优先保留它的格式、时间线和已采用素材。

## 各场景共用的制作流程

- **规划。** 先把观众应看懂的变化或感受到的转折写进 brief.objective，在关键镜头的 purpose 写清由哪个画面或声音让它成立。按[制作契约](references/contract.md)记录计划、音频意图、稳定 ID、参考和生成任务。用[沙箱命令](references/sandbox-production.md)在同一会话与工程中执行。
- **选材。** 分镜需要环境光、台面材质、道具、人形动作或粒子时，按[免费素材库](references/asset-library.md)调用 `search_assets` 和 `fetch_asset`，比较预览，在目标机位试用并登记采用的工程文件。
- **先有参考，再写画面代码。** 每个用代码制作或修改画面的镜头、图层，都先按[代码画面的参考流程](references/routes.md#代码画面的参考流程)取得并检查 GenImage 关键帧或 Seed3D 网格，关联到镜头后再动手。二维代码画面可用浏览器或 Remotion。数学推导、品牌动效 JSON 和程序化二维动画见 [Manim、Lottie Web 与 Motion Canvas](references/animation-tools.md)；三维镜头可用 Three.js 或 [Blender 离线渲染](references/offline-scene.md)（含 bpy 脚本）。用 Python 编写画面时走 Manim Scene/Cairo 或 Blender bpy；Python 也可编排工具和验收。禁止直接用 Pillow、OpenCV、Matplotlib 或 MoviePy 绘制成片帧、图层与字幕。改模板、叠字幕和混合镜头同样遵循此流程。
- **制作。** 对每镜写出可观察的动作、信息或声音。生图用 MA 内置 GenImage，生视频用 GenVideo。需比较多种方案时读[镜头与图层选型](references/routes.md)。生成前查看真实参考，用 `submit_asset_review` 登记观察，把已采用的身份、动作和机位参考传入实际工具参数。只复用已接受的实际端点。开始付费任务或恢复中断任务前核对[任务与恢复](references/recovery.md)。
- **语音、因果与材质。** 用户指定角色音色时，先按[配音选角](references/doubao-audio.md#指定角色音色)提交代表干声试音再批量。镜内对白可自由演绎时先试原生有声镜头，指定录音时用定稿语音驱动。批量制作前用一个代表镜头验证说话者、嘴型与换人；定稿只抽查有疑点或改过音画关系的段落，见[定稿局部复核](references/focused-review.md#镜内对白与口型)。同一讲解者优先合成连续母带，分段按[旁白规范](references/doubao-audio.md)试听接缝。Seedance 连续镜头、人物操作机关和机械拆装按采用区间核对镜内换景、接触与运动净空。有必听词尾、跨镜状态变化或依赖真实外观的镜头时，按[定稿局部复核](references/focused-review.md)登记采用区间、事件或试片，快速交付同样执行。
- **剪辑。** 保留候选、弃用理由、实际采用区间与帧映射。需要核对身份时使用 `review_reference`；按当前工作流要求提交 `commit_edit`。多轨、变速、字幕和原声同步见[剪辑时间线](references/timeline-audio.md)。
- **交付。** 对编码后的实际成片做[测量与审片](references/rendering.md)，核对规格、用户要求及关键动作或声音。返工定位到具体选段、画层或音轨。默认交付通过快速验收的 MP4，按用户要求提供全片详审或包含实际源文件的可重放工程。
