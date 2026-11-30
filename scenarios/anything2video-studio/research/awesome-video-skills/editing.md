# 剪辑、字幕翻译与素材修复的七个源码样本

2026-11-24，从合集的剪辑 Agent、字幕、翻译、视频增强与 CLI 分区选七个项目，逐个取得 Git 快照并核读下列实现。Studio 已有基于源时钟的剪辑、确定性裁切、字幕叠加、原声与独立轨混音。下面重点考察用户自带的长访谈、手机录像、旧字幕、译制任务，以及这些输入会在哪里令现有流程失手。[现有合成器](../../skills/film-production/scripts/compose.py) · [已有剪辑与审片调研](../production-tools/editing-review.md)

## 剪辑候选怎样落到源帧

| 项目 | 读到的实现 | 对 Studio 的价值和适用条件 |
|---|---|---|
| FunClip | `proc` 把 ASCII 大小写归一，扫描识别文本的所有非重叠精确匹配，用首尾 token 的时间换算为 16 kHz 采样点。上游测试专门覆盖相同短语多次出现以及显式传区间。[匹配实现](https://github.com/modelscope/FunClip/blob/cdcb53fe3d4b37365178ae4f779296e72b7beb6a/funclip/utils/trans_utils.py#L31-L55) · [重复台词测试](https://github.com/modelscope/FunClip/blob/cdcb53fe3d4b37365178ae4f779296e72b7beb6a/tests/test_duplicate_text_matching.py#L41-L92) | 访谈同一句讲了三次，应把三个区间连同上下文交给选材，再确定采用哪次。先统一采样点、秒和成片帧的单位。ASR 把型号识别错时，拿原声或邻近上下文重新定位。 |
| CutClaw | 源片段内部出现切点时，函数取容差范围内的**第一个**切点作为新入点，并维持片长。竖版裁切把多帧主体检测框中心按面积加权，得到单个中心。[切点与裁切源码](https://github.com/GVCLab/CutClaw/blob/db48d08b0d48881df0dda0b207b6873148c88077/render/render_video.py#L239-L338) | 对长片提取连续 B-roll、人物访谈转竖版，可生成初始选段与裁切建议。镜头右移后要重查源尾、语音完整性和下一个切点；主体离开画面或操作点偏离人物中心时，需要分段重构图。 |
| Auto-Editor | 编辑表达式可以组合声音和运动，音频分析显式处理无音轨输入；OTIO 导出按播放速度推回源范围，保留素材可用范围，变速镜头才写速度效果。[判定条件](https://github.com/WyattBlue/auto-editor/blob/3841cc93f6196be01eac268bacae16452ff5aeac/src/edit.nim#L186-L208) · [OTIO 源范围与变速](https://github.com/WyattBlue/auto-editor/blob/3841cc93f6196be01eac268bacae16452ff5aeac/src/exports/otio.nim#L337-L391) | 裁访谈空白可同时保留静默中的有效演示。已有 edit.json 能记录入点和变速；额外价值在用户要交给剪辑师时，可按真实源区间组织可编辑时间线。目标 NLE 的效果与转场兼容性须回读验证。 |
| video-use | 手机录像常以横向编码并附旋转矩阵；渲染器用 ffprobe 读取 display matrix，遇 90°/270° 交换显示宽高。帧率经有理数规范化，可保留 30000/1001。[方向与帧率实现](https://github.com/browser-use/video-use/blob/43cfc566833548093455c9d4a46bd69913b7e552/helpers/render.py#L149-L224) | 用显示宽高决定候选构图，按工程规定的输出帧率合成。可变帧率录像仍按时间戳取材，平均帧率只说明总体节奏。先预览最长字幕及手指接触点，再确认 9:16 裁切。 |

## 旧字幕对齐与译制配音是两类问题

**ffsubsync 用于已经有字幕、但文件和成片并非同一剪辑版。** 默认全局对齐适合整片固定偏移；源码还实现了以断点为代价的动态规划，使字幕可在删减或插入段之后采用新偏移。每条字幕与参考语音的重叠程度参与打分。质量门槛相关测试覆盖大偏移、异常分数及启用门槛时写回原字幕。建议先在开场、插段前后、片尾各核对一句，发现恒定偏移才整体平移；口型、人名和文字内容仍需另验。Studio 自己生成且拥有原生时间戳的 TTS，可直接沿已有轨道映射。[分段对齐](https://github.com/smacke/ffsubsync/blob/de310ac6944b8260431a48ee741e7063cec49b0f/ffsubsync/split_aligner.py#L1-L44) · [低质量结果的处理测试](https://github.com/smacke/ffsubsync/blob/de310ac6944b8260431a48ee741e7063cec49b0f/tests/test_quality_gate.py#L115-L143)

**VideoLingo 用于已有画面、要配目标语言的场景。** `process_chunk` 以实际生成语音总时长、句间停顿和可用时段推算整体倍率；调度时逐条测处理后的音频并写回字幕时间。该版本达到速度上限后会从尾部截断超时语音，并保存被截的行与保留时长。Studio 值得借鉴的是将超时定位到具体译句：有必须说出的参数、操作步骤时，缩短译文后重配；若画面可扩展，可延长对应镜头。验收要逐条核对超时句是否完整。[时长调度与截断日志](https://github.com/Huanshere/VideoLingo/blob/d2d5a046d97526ae4950294cc5663ad520b22f52/core/_10_gen_audio.py#L141-L245) · [Studio 的旁白与声音工作流](../../skills/film-production/references/doubao-audio.md)

## 人像抠像需要保留时间状态

**RobustVideoMatting** 在推理循环中把四份递归状态传给下一批帧，分别写前景和 alpha。其组合视频采用有色底，组合 PNG 序列才写 RGBA。作者说明预降采样比例会影响轮廓细节，建议按半身/全身和目标画面调整。将主讲人从实拍背景中分离时，可以先试一段手遮住脸、手指穿过发丝或身体快速移动的镜头，分别叠到浅色与深色背景。分段执行若丢失状态，应检查连接处连续性。该方法针对人像；商品透明玻璃、包装边缘仍需原始透明素材或单独验证。当前 Studio 有透明静图和后期合成，这里新增的是视频人像的时序遮罩能力，需要模型权重和适配的推理环境。[实际输出与状态传递](https://github.com/PeterL1n/RobustVideoMatting/blob/53d74c6826735f01f4406b5ca9075eee27bec094/inference.py#L110-L143) · [降采样和状态说明](https://github.com/PeterL1n/RobustVideoMatting/blob/53d74c6826735f01f4406b5ca9075eee27bec094/documentation/inference.md#L21-L68)

## 验证范围与采用顺序

本次在上述固定提交运行了 video-use 的方向测试 6 项、帧率测试 10 项，全部通过。测试使用构造流信息与模拟探测输出，覆盖旋转方向、有理数与回退等分支。其余项目为源码和上游测试阅读，没有运行 ASR、译制或抠像模型，也没有做真实访谈质量或吞吐对比。[方向测试](https://github.com/browser-use/video-use/blob/43cfc566833548093455c9d4a46bd69913b7e552/tests/test_render_orientation.py) · [帧率测试](https://github.com/browser-use/video-use/blob/43cfc566833548093455c9d4a46bd69913b7e552/tests/test_render_fps.py)

优先试验三项低成本决策：手机源按显示方向预览，重复台词列出全部源区间，译制片把超时定位到具体句子。这三项能沿用现有 FFmpeg、素材审核和 TTS 接口。用户带旧字幕时再试分段校时；要交 NLE 工程或抠真人背景时，再分别评估 OTIO 往返和时序遮罩所需依赖。技术取舍来自固定快照的实现；真正上线前应以同一原素材与定稿比较误切、漏词和遮罩边缘。
