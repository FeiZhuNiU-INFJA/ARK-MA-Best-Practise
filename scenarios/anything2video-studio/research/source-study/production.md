# 从选题到交付：按现场问题查源码

这些做法来自本地源码、上游测试和制作指引。每一条把上游的实现或约定与建议在 Studio 做的检查放在一起。链接固定到本次取得的提交。本地查同一文件时，在 `sources/作者/仓库/` 下按链接中的路径打开即可。

## 前期：先消除会让整条片返工的不确定性

| 现场问题 | 怎么做，交给下一环节什么 | 怎么判断可以继续 |
|---|---|---|
| 解说词改了数字，字幕和封面还在用旧口径 | 建一份主张表，每条写出原始出处、页码或时间码、单位、计算口径、对应台词。旁白、图卡、标题共享这一行。把估算标在观众能看到或听到的位置。 | 挑片中一个倍数，从封面一直回查到分子和分母。缺出处就改稿，省下录音和重排版。 [simon-skills · fact-check.md](https://github.com/trustfuture/simon-skills/blob/cc2b45da836db0fa78b77357f96faafcaad19c16/skills/video-common/references/fact-check.md#L1) |
| 广告列了五个卖点，镜头却只能拍包装 | 把 brief 写成“谁遇到了什么问题，观众能看见哪一个动作证明产品有效”。每个节拍写时长、动作、口播和所需道具。把会再出现的人、产品、地点登记为实体，并在镜头说明中点名。 | 去掉旁白试看演示镜头，确认仍看得出机制。核对产品形状、文案和参考图；模型最短生成时长超过节拍时，先考虑从较长 take 裁切。 [nodetool · SKILL.md](https://github.com/nodetool-ai/nodetool/blob/48b371b8695052506ec25f0e7102cb5ba19d979e/packages/system-skills/commercial-beat-sheet/SKILL.md#L1) |
| 剧本有对白，但演员和美术无法据此准备 | 把场次、内外景与日夜、人物、动作、说话者、台词和括注分开。复现的角色、地点和道具另设编号及版本，逐场登记使用哪一版。 | 抽一个跨场出现的角色，从台词追到当场造型；如果“同一个人换衣服”会被当作新角色，先改拆场表。 [screenplay-agent · test_core.py](https://github.com/596600892/screenplay-agent/blob/2ec85d6f7988ba529a8df253fade9114787e66ae/tests/test_core.py#L177) [film-studio-skills · SKILL.md](https://github.com/machina-exm/film-studio-skills/blob/314517381b1be72c1404c068a9e37a064ec4215c/skills/asset-passport/SKILL.md#L1) |
| 各张分镜单看漂亮，接起来却越轴或跳动作 | 每镜写一个目的、起止动作、景别、视线、行进方向、主光方向和出镜道具。保险镜头可用全景交代空间、中景跟动作、近景看反应；人物行走方向和脸朝向要分别记录。 | 把前镜末帧和后镜首帧并排看，回答“人在哪一边、看谁、手里的东西变了吗”。有意越轴时安排能交代空间变化的画面。 [seedance-2.0 · shot-list-continuity.md](https://github.com/Emily2040/seedance-2.0/blob/4668457e560eee06e95d7fcfdf441c8c0bba802e/references/shot-list-continuity.md#L1) [Toonflow-app · shotCoverage.ts](https://github.com/HBAI-Ltd/Toonflow-app/blob/eecf51547af47eb504822186bd3f2dee369125ff/packages/nodes/trumanMap/src/shotCoverage.ts#L16) |
| 导演和剪辑对节奏没有共识 | 先用分镜静帧、稳定镜号、预计长度和临时对白做动态分镜。听台词能否说完、反应镜头是否留够、镜头顺序能否解释动作。顺序错返分镜，单镜动作塞不下返镜头计划。 | 输出带时间码的粗剪和待改镜号；记录本轮确认的是哪些节拍。对白长短已定且镜间关系简单时可以直接试拍。 [video-production-skills · create-animatic.md](https://github.com/sb-dev/video-production-skills/blob/5e82bb9a188d3cfc83cae0979cc39737011411b9/skills/video-production/commands/create-animatic.md#L1) |

## 制作：同一条片里的不同镜头可以走不同路线

| 镜头类型 | 素材和操作 | 看哪处最容易发现问题 |
|---|---|---|
| 参考片拆解、实拍素材筛选 | 用低分辨率分析运动、清晰度和候选边界，再回原片看边界前后。给切换、移焦、同一镜内主体移动分别做标记。 | 闪光、快速摇镜和遮挡都可能制造大幅帧差。保留时间码和前后帧供剪辑师复判，再决定进素材箱还是作为转场参考。 [dissect · timeline.py](https://github.com/0xpratzyy/dissect/blob/66993ef6cc4d0688601c4b7dcab7b2ab5f9e4805/plugins/dissect/skills/dissect/scripts/timeline.py#L591) |
| 同一角色换动作、已有画面局部改造 | 把参考静图、源视频、逐帧遮罩按职责登记。VACE 的推理入口把三者分别预处理，并可把实际输入另存；把运行用的素材随 take 留档，便于只换一个条件重试。 | 比较遮罩内动作是否达意，遮罩外身份、背景和相机是否意外变化。对照保存的输入排查时间偏移或遮罩反转。 [VACE · vace_wan_inference.py](https://github.com/ali-vilab/VACE/blob/48eb44f1c4be87cc65a98bff985a26976841e9f3/vace/vace_wan_inference.py#L285) |
| 三维产品、景深和布光 | 先摆灯和产品。BlenderProc 示例单独放一个对焦对象，用兴趣点计算相机朝向，另输出法线和深度。这样在换机位时可以分别控制“看向哪里”和“哪里清楚”。 | 锁一个机位试渲，检查商标、操作部件和材质反光。轮廓不对先看几何与深度；焦点落在背板先修对焦对象。 [BlenderProc · main.py](https://github.com/DLR-RM/BlenderProc/blob/76bd8b82ee19489843578ff045298642197bf883/examples/advanced/camera_depth_of_field/main.py#L27) |
| 动画资产交给另一引擎 | 将网格、骨架、变形目标、动画采样器及其输入输出一起导出。glTF Validator 有专门针对动画通道缺失变形目标和采样器引用失效的测试数据。 | 先查结构报告，再在目标播放器定位形变最大的一帧。文件能打开只说明解析成功，口型、材质和骨架还需分别回放。 [glTF-Validator · channel_node_no_morphs.gltf.report.json](https://github.com/KhronosGroup/glTF-Validator/blob/40a561dad1bfaee4f1adbcb3d0fb0718fdf6b200/test/base/data/animation/channel_node_no_morphs.gltf.report.json#L1) |
| 网页动效、软件演示、知识图卡 | 把画面变化绑定到可定位的时间；截帧前等字体加载，决定是否隐藏输入光标。Playwright 对禁用动画还有专门的截图准备逻辑，采集动效过程时需显式控制目标帧。 | 同一时间先正序定位，再从后面跳回，检查排版和可见图层。首帧字体替换或闪现光标时先修采集环境。 [playwright · screenshotter.ts](https://github.com/microsoft/playwright/blob/81f985211281bf435a112eaf6532293d3c7523fb/packages/playwright-core/src/server/screenshotter.ts#L262) |
| 人像抠像与替换背景 | RobustVideoMatting 让前一批帧的循环状态进入下一批，同时输出前景与透明度。连续表演按时间顺序处理，独立镜头分别初始化。 | 把结果放在深浅两种底色上看头发、手指以及分块交界。若只在分块边界闪动，优先检查状态交接。 [RobustVideoMatting · inference.py](https://github.com/PeterL1n/RobustVideoMatting/blob/53d74c6826735f01f4406b5ca9075eee27bec094/inference.py#L120) |
| 数字人和多语配音 | 在目标剪辑长度内先定配音，保留分句音频，再以音频帧驱动相应人脸区域。重点取闭唇音、张口峰值、转头和遮挡位置看同步。 | 如果整句都迟，先查声音入点；仅歪头时嘴形破损，检查该段人脸裁切及合成，可换反应镜或插画承接。 [facefusion · core.py](https://github.com/facefusion/facefusion/blob/decc6c9d8f8e014878624452c6e8fe208726b4ec/facefusion/processors/modules/lip_syncer/core.py#L183) |
| 二维角色表演没有重心，镜头一直在滑 | 先画起势、动作峰值、落定三个姿态，再给最重要的镜头分配更多独立原画。html-anime 示例在 24 fps 下让角色一拍二，雨和火花一拍一；这是该片的风格预算。 | 回看轮廓是否读得出动作，落定后留可读的停顿。 [html-anime · SKILL.md](https://raw.githubusercontent.com/Prashantparmar07/html-anime/6ba3a05a2d16c857e5be291501d886440d47c7b2/skills/html-anime-timing/SKILL.md) |
| 科普动画一转相机，公式就读不清 | 先正面、固定画框讲清公式，变量映射到几何之后才让相机绕行。为近似步骤和模型适用条件留单独的可见标记。 | 把动画停在任一步，检查观众能否指出符号对应的对象。 [Math-To-Manim · beat_sheet.md](https://github.com/HarleyCoops/Math-To-Manim/blob/0457f8c0f2e060aca6c8a15f3742f479495bed03/archive/paper_visualizations/prl-130-041601-casimir-sie/storyboards/beat_sheet.md) |
| 同一节点图换了素材，导出仍像上一版 | 把影响输出的输入纳入节点变更判断。 | ComfyUI 执行器支持节点的输入指纹；借来上游工作流后，用两张差异明显的参考图跑最小片段，先验缓存和端口，再做长镜。 [ComfyUI · execution.py](https://github.com/Comfy-Org/ComfyUI/blob/4a4b3409792d499cc36626d76a24fe425f40b5e7/execution.py) |

## 后期：让画面、声音、字幕对得上同一个事件

| 剪辑问题 | 做法与验收 |
|---|---|
| 多机位帧号相同，拍到的瞬间不同 | 保存素材原生帧率、源时间码、裁入点和序列帧率。先换算到同一时刻再安放机位。OpenChatCut 的测试把 24 fps 和 30000/1001 的素材放在同一序列，校验相同实际入点的偏移为零。上片再用掌声或触碰帧对齐。 [OpenChatCut · timecodeSync.verify.ts](https://github.com/0xsline/OpenChatCut/blob/f96502a18e65a09c19324b10feb671bb505056bd/src/multicam/timecodeSync.verify.ts#L49) |
| 去停顿后嘴形、字幕和 B-roll 分家 | 把识别出的静音源区间与实际使用窗口求交，再换算为片段内帧。保留删段表，让字幕和 B-roll 用相同映射。审听每次切口前后一个词，包含句意转折的停顿可单独保留。 [OpenChatCut · silenceRebuild.verify.ts](https://github.com/0xsline/OpenChatCut/blob/f96502a18e65a09c19324b10feb671bb505056bd/src/editor/silenceRebuild.verify.ts#L1) |
| 溶解交给别的剪辑软件后错位 | 写清剪点、入侧和出侧的过渡长度，以及两边可用余量。OTIO 测试在 30 fps 的第 50 帧剪点前取 7 帧、后取 10 帧，过渡在父轨从 43 帧开始，长度 17 帧。可用这个小例子验证往返导出。 [OpenTimelineIO · test_transition.py](https://github.com/AcademySoftwareFoundation/OpenTimelineIO/blob/36e8d4c8fd5d55f0e0aefea07bc1e626ea3a2794/tests/test_transition.py#L99) |
| 教学录屏每个按钮都配了同一种提示音 | 实际点击从录屏事件取点，解说强调音从词出现的时间取点，同词多次出现要标明第几次。持续打字声按打字段落长度裁切。只给帮助观众理解的事件留声。 [ai-video-production-editor · foley.ts](https://github.com/LudwigKienle/ai-video-production-editor/blob/ecef50e164fb0c9b58f73babe01ea3a5dacbde02/tutorials/first-10-minutes/remotion/src/foley.ts#L16) |
| 生成拟音的尾巴对不上画面 | MMAudio 分别抽取语义与同步用的帧，按双方可用的较短时长裁齐。给拟音器的片段保留源入点、实际可解码时长；回填时再换到成片坐标。监听关门、落地等瞬态及尾音。 [MMAudio · eval_utils.py](https://github.com/hkchengrex/MMAudio/blob/974010a026c731054592d8f777218bd9d85a6c24/mmaudio/eval_utils.py#L168) |
| 口播听清了，下一次导出音乐又盖住人声 | 保存声音来源、配乐增益、成片时长和混音滤镜。相同输入重混后比较 PCM；调换旁白或改时长后重新出混音。对发行编码再量响度和峰值，最后在对白最弱处实听。 [adu-motion-video · test_mix_recipe.py](https://github.com/adunext/adu-motion-video/blob/4ae737a04107083288c02eab5c0861834fcc0364/tests/test_mix_recipe.py#L48) [ffmpeg-normalize · test_verification.py](https://github.com/slhck/ffmpeg-normalize/blob/ee283937f6d5c60b719b2aaf59a6e59cc47edd48/tests/test_verification.py#L51) |
| 中文字幕横版正常，竖版越界 | 按画幅、字号与文字宽度重算行容量；对中日文检查禁则，对无空格长句检查是否漏字。断行后拼接文字应能还原原句。带时间轴的字幕在剪完画面后检查每段首尾。 [VideoLingo · test_subtitle_wrap.py](https://github.com/Huanshere/VideoLingo/blob/d2d5a046d97526ae4950294cc5663ad520b22f52/tests/test_subtitle_wrap.py#L44) |
| 慢动作补帧把硬切变成融化 | Practical-RIFE 对相邻帧先算相似度，低相似度有独立处理分支。制作时把确认的硬切作为镜头边界，每镜内补帧；格外抽查遮挡穿越和快速手部动作，实测时长再贴回声音。 [Practical-RIFE · inference_video.py](https://github.com/hzwer/Practical-RIFE/blob/bbfd2ea90910789a860ea3e2b32a240cd577b75e/inference_video.py#L239) |

## 音乐、美术与镜头之间的衔接

| 现场问题 | 做法与验收 |
|---|---|
| 歌词 MV 的副歌重复，剪辑总跳回第一遍 | 为歌词记录出现次序，从对应词头回到最近的前一拍，句尾可吸附到最近的强拍。pdoom-video 为抢拍的词单独放宽容差，避免剪断前一词。先试听切口，再让灯光强度随能量连续变化，场景只在段落边界切换。 [pdoom-video · timeline.ts](https://github.com/mexicat/pdoom-video/blob/fa164b74fd0b26a99375715b619c55b4a0fb3d05/app/src/timeline.ts#L15) [frontier-friday-video · timeline.py](https://github.com/earlvanze/frontier-friday-video/blob/d9c5db6ca44019814a9067c936a38367cb699d74/claude-3d/src/timeline.py#L44) |
| 产品桌面的木纹过大，看起来像模型 | 将材质的真实覆盖尺寸随资产保存，按桌面尺寸决定铺贴比例。Blender MCP 的测试专门防止把模型包围盒当成纹理尺寸。拿产品上已知尺寸的部件做参照，再判断纹理与高光。 [blender-mcp · test_polyhaven.py](https://github.com/ahujasid/blender-mcp/blob/a5a8acf2c6ae44a73670e0caf34663f16456d645/tests/test_polyhaven.py#L2090) |
| 实拍背景加 CG 后，边缘对上了，主体仍像浮在空中 | 拍摄端记录镜头、分辨率和标定板图像；OpenCV 的标定示例拆分径向、切向畸变。先让背景与虚拟相机使用一致的投影，再以地面接触点和投影方向调灯，回看画面四角的线条。 [opencv · camera_calibration.markdown](https://github.com/opencv/opencv/blob/17683cab81d9f196abbc80a5b1e6f9a496983b03/doc/tutorials/calib3d/camera_calibration/camera_calibration.markdown#L1) |
| 两个机位拍同一人物，肤色在切点跳变 | 先辨认素材是 Log 还是显示域，选择同场的一帧作基准，在相同变换下比较曝光与肤色。三维后期链还要写明何处做色调映射和输出色域转换；需要 sRGB 输入的效果放在转换之后。用同一帧对照原片、预览和导出。 [motion-tools-and-skills · SKILL.md](https://github.com/VisualxIntelligence/motion-tools-and-skills/blob/69eb0c3d362d4740cacf7b619b1bdf40d3c2c752/skills/color-grade/SKILL.md#L1) [three.js · OutputPass.js](https://github.com/mrdoob/three.js/blob/47b80abe3eab50614e2b85e4fa61ae903786638f/examples/jsm/postprocessing/OutputPass.js#L18) |
| 骨骼资产单个动作正确，接入角色后肢体却扭曲 | 用一个带多动作的标准资产先验播放器。Khronos 的 Fox 样例中观察、走、跑三段驱动同一组关节，示例要求每次只激活一个。再用实际角色检验切换和有意设计的混合。 [glTF-Sample-Assets · README.md](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea/Models/Fox/README.md#L1) |
| 配音与字卡要跨语言交付 | 同一份台词保留段号、说话人、声音版本和专名读法；字幕单独指定语言字体。Noto CJK 的不同地区字形及在发行平台上的字体名需要分别匹配。用人名、生僻字、货币符号和全角标点做一次真实输出抽检。 [noto-cjk · README.md](https://github.com/notofonts/noto-cjk/blob/f8d157532fbfaeda587e826d4cd5b21a49186f7c/README.md#L1) [doubao-speech · test_api.py](https://github.com/Hypnus-Yuan/doubao-speech/blob/949f2de8ce6dcca36e8d3f4ff55c30ffb5df30db/tests/unit/test_api.py#L1) |

## 审片、母版与返工

| 交付问题 | 复核动作与返工位置 |
|---|---|
| 模型打高分，观众仍看到角色逐镜变脸 | VBench 的主体一致性同时比较当前帧与前帧、首帧。借这个思路，为每个 take 看起点、变化峰值和终点，再跨镜对照角色卡。面向商品还要看标签、接口和结构；通用特征相似度无法证明这些细节正确。 [VBench · subject_consistency.py](https://github.com/Vchitect/VBench/blob/fd18b3d055cb0fc6f066ca90fe2c3c8cbb698490/vbench/subject_consistency.py#L58) |
| 镜头在运动，闪烁指标异常 | VBench 的闪烁实现依赖相邻帧像素差。先按固定机位、运动镜头、硬切分组，回看静止区域的纹理是否真的跳变。需要修的是材质、曝光、生成 take 还是剪点，由时码和画面决定。 [VBench · temporal_flickering.py](https://github.com/Vchitect/VBench/blob/fd18b3d055cb0fc6f066ca90fe2c3c8cbb698490/vbench/temporal_flickering.py#L45) |
| 横版已批准，要出竖版 | 保留节拍、动作窗口、音效点、场景顺序和结束帧，单独改构图、字号、主体位置。导出前对照计划画幅。若裁切会丢失双人关系或产品操作，给该镜另做竖版景别。 [adu-motion-video · test_portrait_layout.py](https://github.com/adunext/adu-motion-video/blob/4ae737a04107083288c02eab5c0861834fcc0364/tests/test_portrait_layout.py#L43) |
| 母版标称 SDR、总帧数正确，播放器里仍色偏或跳帧 | 从实际交付文件读色彩参数并检查逐帧时间戳。上游测试既构造了把 HLG/BT.2020 当成 BT.709 交付的情况，也构造了帧数正确但时钟偏移的文件。HDR 转 SDR 再用原素材和目标屏对看肤色、高光与品牌色。 [adu-motion-video · test_verify_delivery.py](https://github.com/adunext/adu-motion-video/blob/4ae737a04107083288c02eab5c0861834fcc0364/tests/test_verify_delivery.py#L119) |
| 多个生成任务失败，不清楚该重跑哪一个 | 按镜号保存输入、候选、选用版本、任务状态和错误。LumenX 的恢复测试保护已完成任务，并检查参考生成是否真的带入相应参考。重启后逐项核对返回制品，只对缺失或失效镜头重新排队。 [lumenx · test_video_task_recovery.py](https://github.com/alibaba/lumenx/blob/f2a02e23171447c939e7d8e1386b24d17049bbf1/tests/test_video_task_recovery.py#L145) |
| 生成超时，继续等待还是再花一次预算 | 保存提交状态和任务 ID。OpenDirector 的回归用例要求已知 ID 的任务重新查询、结果已落盘时从本地恢复；若远端是否接单仍未知，先对账。可只重取丢失的成片文件。 [OpenDirector · test_generation_recovery.py](https://github.com/ThinkFlowLab/OpenDirector/blob/bf47361486398905bec3f0cb019bd2ba7555b340/tests/test_generation_recovery.py) |

## 选片和留档

保留候选镜头时记录**可用区间**。同一条 6 秒素材可能前 4 秒手部动作正常，后 2 秒标签变形。让审片者给出缺陷时码、最佳入点和对应镜号，优先试剪可用段。对于只能整段交付的长镜，再比较重拍或重生成的成本。realaman90 的选片脚本保留同一镜位的全部候选和最佳入点；其中评分来自模型，片中事实和文字仍需按画面核对。 [ai-film-skills · pick_takes.py](https://github.com/realaman90/ai-film-skills/blob/0ec2599124ebe0ac477b951f51b6246cbd49a66c/scripts/pick_takes.py#L57)

归档时一起交付工程、选用素材清单、音频分轨、字幕、字体和第三方素材的来源与使用条件，并记录本片实际用到的版本。可拿一套标准资产做一次跨机回放：例如 Fox 的资料把模型、动作名称、作者和许可写在同一页。需要交给客户继续剪时，再从导出的时间线抽查一个转场、一个改速片段和一处字体回退。 [glTF-Sample-Assets · README.md](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea/Models/Fox/README.md#L1) [OpenTimelineIO · test_transition.py](https://github.com/AcademySoftwareFoundation/OpenTimelineIO/blob/36e8d4c8fd5d55f0e0aefea07bc1e626ea3a2794/tests/test_transition.py#L99)

## 两种实际排片顺序

**有真人访谈和双机素材，交付横竖两个版本。** 导入时保留原生时间码，挑一个两机都拍到的动作同步；从带源时间码的逐字稿剪出叙事线，保留必要呼吸，用 B-roll 覆盖确实需要遮住的跳切。锁住选用声音后做分语言字幕和竖版构图。终审各查一处剪点、一处两人同框、一条最长字幕和一处低声对白，再回读两份实际编码文件。

**只有产品参考图，要做带演示动作的广告。** 先从 brief 提取一个可观察卖点。静帧粗剪确认观众有时间看懂“操作前—动作—结果”；标签特写用实拍或可验证的几何与排字，氛围镜可用参考图生成。用实际接触帧安排拟音，字幕避开手和操作部件。若结果难以辨认，优先补结果镜；若只在竖版看不清，先改该版机位和字卡。这两种排法是基于上表做的制作建议。
