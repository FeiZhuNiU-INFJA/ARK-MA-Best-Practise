# 旁白、同步音效与混音

**先确定哪一条时间线做主。** 有逐字讲稿的讲解片，先合成旁白，再按说话和停顿的实际时间排画面。有接触动作的镜头，先选定画面，再按接触帧安排音效。两类需求在同一镜头出现时，各自出轨，剪辑时汇合。[场景声音工作流](../../skills/film-production/references/doubao-audio.md) · [共用源时钟与多轨剪辑](../../skills/film-production/references/timeline-audio.md)

| 拍摄或剪辑需求 | 具体选择 | 决定是否采用的检查 |
|---|---|---|
| 指定中文台词、角色发言、字幕 | `studio.py synthesize_speech` 调豆包 TTS 2.0。按意义完整的话轮、角色或需要独立返工的段落合成，保留相邻句的情绪和停顿 | 试听人名、型号、数字、单位和中英混读。对照实际首字、末字、停顿与字幕。时长超出画面窗口时优先精简讲稿、重新合成并更新字幕。[TTS 2.0 HTTP 文档快照](../../../../common/docs/doubao-voice/unidirectional-streaming-text-to-speech-http.md) |
| 画面已有机械声、脚步或口型表演 | 先听 Seedance 或实拍原声。可采用的声音以 `shot_id` 绑定镜头，沿用镜头的裁切点、变速和有效帧数 | 同时播放声音与画面，逐个核对敲击、落脚和嘴型。换镜、停格后检查尾音，另铺连续环境声；混合原声含有同一动作声时只采用一份。[本地混音实现](../../skills/film-production/scripts/audio_mix.py) |
| 缺少单个点击、蒸汽声、房间底噪 | `seed_audio.py` 调 Seed Audio 1.0。环境、可移动的瞬态音效分别请求，明确材质、距离、空间、动作次数和排除的声音 | 独听是否混入人声、音乐、重复动作，定位首次瞬态，保留衰减尾音。在成片上下文复听。持续音乐需连贯时优先剪已有授权整轨。[火山音频生成 API](https://docs.volcengine.com/docs/doubao-voice/audio-generation-http?lang=zh) · [场景音频脚本](../../skills/film-production/scripts/seed_audio.py) |

## 同一镜头的制作示例

假设制作一段 24 fps 的咖啡机操作讲解，讲稿为“扣紧手柄，开始萃取”。以下时间为演算用示例。

1. 用 `seed-tts-2.0` 的指定音色合成完整句，启用支持音色的 `enable_subtitle`。保存音频、讲稿、逐字时间和 SRT。假设采用音轨从成片 2.00 秒进入，并裁去源音频开头 0.25 秒空白，源字幕 0.75–1.25 秒对应成片 2.50–3.00 秒。先按此映射烧录字幕，再查看两端是否切字。场景对 TTS 保持 1× 播放。其他语种或音色没有原生时间戳时，可对干净人声做外部强制对齐并登记来源。[当前 TTS 请求与时间处理](../../scripts/doubao_voice.py) · [字幕时间换算](../../skills/film-production/references/timeline-audio.md)
2. 假设手柄锁止发生在成片第 72 帧，即 3.00 秒。可给 Seed Audio 写“近距录音，一次短促的金属卡扣锁止，稍有弹簧回响，安静室内，无说话、无音乐”。若解码试听表明源波形在 0.18 秒出现主瞬态，可裁到该位置，把动作轨放在第 72 帧；如果前导摩擦也要保留，可将整轨提前约 4 帧，并试听误差。将环境底噪另铺，镜头重剪后只移动动作音效。[独立轨编辑字段](../../skills/film-production/references/timeline-audio.md) · [Seed Audio 1.0 接口](https://docs.volcengine.com/docs/doubao-voice/audio-generation-http?lang=zh)
3. 在背景轨设置 `duck_under: ["narration"]`，对白轨用 `dialogue` 时相应加入该角色。当前混音器按所选语音轨占用的时间区间生成音量包络，长段内部的停顿仍可能压低背景；需要听见蒸汽声的停顿可拆分语音段或编辑背景包络。混音后检查内容、重音和音效衰减，再在最终 AAC 文件上测响度及真峰。完整测量默认以 −15 LUFS、±3 LU、最高 −1 dBTP 为场景目标，具体值可由 manifest 指定。普通有声片的 `--quick` 路径不会测出这两个值。[混音器](../../skills/film-production/scripts/audio_mix.py) · [成片实测](../../skills/film-production/scripts/measure.py)

## 接口选择与失败恢复

TTS 当前路径使用 HTTP 单向流，一次提交已定稿文本，接收音频块和可选时间事件。中英文适配音色可返回字级边界；生成其他语言前分别确认音色支持和字幕支持。内置音色和复刻音色使用不同资源标识。保留使用的音色、语言、语速、实测时长和文件摘要，便于同角色补录。直接对接时以 2.0 的请求字段和响应格式为依据。[官方单向流接口](https://docs.volcengine.com/docs/doubao-voice/unidirectional-streaming-text-to-speech-http?lang=zh) · [场景适配器](../../scripts/doubao_voice.py)

Seed Audio 1.0 使用非流式 HTTP，请求可用文字、一张场景参考图，或至多三条音频参考。参考音频按上传顺序在提示词中指明用途，例如房间混响和机械材质。单次生成最长 120 秒，项目制作独立动作时可请求短音轨并给足尾音。服务端生成时长、解码时长、听到事件的起点分别记录。场景脚本把请求签名与成品 SHA 一并检查后才能复用已完成文件；遇到未知提交先核查原候选的状态和内容。[官方音频生成参数](https://docs.volcengine.com/docs/doubao-voice/audio-generation-http?lang=zh) · [沙箱提交及收据](../../skills/film-production/scripts/seed_audio.py)

**实际故障案例。** 2026-11-23 的历史控制器流程中，五份 WAV 全部生成、全量解码成功，但向方舟 Files 上传时遇到存储配额错误。最终 47 秒成片用了本地替代混音。遇到类似情况，先查生成收据与实物 SHA，再查交付工程是否能读取同一文件，最后确认采用的音轨。这样能定位应该重试的阶段，并能准确告诉用户最终听到的是哪个版本。[五条音轨的复盘与对账](../../docs/seed-audio-delivery-incident-2026-11-23.md)

## 开源实现可以借鉴什么

以下四个仓库都核对了固定提交的实现与根许可证。MMAudio 的代码许可证只描述代码，采用预训练权重或训练数据需另查相应条款。本调研未部署这些项目或重新调用收费语音服务。

| 开源项目及检查位置 | 可以搬到制作流程中的做法 | 适用边界 |
|---|---|---|
| [doubao-speech，MIT，WebSocket 文件写入](https://github.com/Hypnus-Yuan/doubao-speech/blob/949f2de8ce6dcca36e8d3f4ff55c30ffb5df30db/src/doubao_speech/_ws_client.py#L683) | 音频流先写相邻临时文件，成功后原子替换目标文件，可避免后续剪辑把半段旁白当作完整素材。 | 直接接入同系列豆包 TTS 2.0，使用双向 WebSocket。当前场景选用 HTTP，借鉴文件交付方式即可。 |
| [WhisperX，BSD-2-Clause，强制对齐](https://github.com/m-bain/whisperX/blob/8d8e43bf3698dd1df4b011c0f1a8dd1d468ae365/whisperx/alignment.py#L152) | 给实际音频和带粗略时间的文稿段，按语言选择对齐模型。复核数字、混合语言、行业词和叠声，字幕编辑时保留原始对齐文件。 | 实现有中文无空格分支、未能对齐时的回退与缺值插值。插值所得边界应标记为估计。本场景优先采用可用的 TTS 原生时间戳。 |
| [MMAudio，MIT，视频与声音同步示例](https://github.com/hkchengrex/MMAudio/blob/974010a026c731054592d8f777218bd9d85a6c24/demo.py#L96) | 示例从视频抽取表意帧和同步帧，用解码片段时长约束生成，同时保存独立 FLAC 和带音频的预览视频。可借鉴“一份干声音轨、一份带画面试听件”的评审方式。 | 此项目直接以视频为条件。当前 Seed Audio 接收文字、图或音频参考，同步须在剪辑轴核对；MMAudio 没有接入本场景。 |
| [ffmpeg-normalize，MIT，两遍响度处理](https://github.com/slhck/ffmpeg-normalize/blob/ee283937f6d5c60b719b2aaf59a6e59cc47edd48/src/ffmpeg_normalize/_streams.py#L839) | 对已平衡的总混音先测节目响度、响度范围及真峰，再将 measured 值传入第二遍。若提高增益会超出真峰上限，回混音层处理突出的瞬态；编码交付后复测。 | 适合明确交付指标时的母带处理。直接对每条音效各自归一化会破坏远近关系；当前场景的测量脚本读取成片 loudnorm 的输入统计。 |
