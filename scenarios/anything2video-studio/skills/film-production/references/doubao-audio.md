# 豆包语音、生成音频与成片

## 先决定声音职责

- 旁白、产品名称、精确对白、需要字幕的朗读，用 `synthesize_speech` 调豆包 TTS 2.0。讲稿先定，语音实测后再锁分镜和字幕。多角色对话按角色拆请求，选不同音色并保留各自时间戳。
- 身体动作、碰撞、呼吸、环境变化与画面紧密同步时，先检查 Seedance 原声。合适的原声绑定镜头源时钟，剪切和变速一并映射。镜头声音缺失、难以控制或需要干净分轨时，在沙箱运行 `scripts/seed_audio.py` 生成独立环境声或音效，再把声音的实际起点放到剪辑时间线上。
- 需要按时间提示生成带空间感的对白、声音段落或短循环时，可用 Seed Audio。环境和音效任务明确要求无人声、无音乐、单一声音和尾部空间，避免把背景声、台词和提示词混在同一轨。模型对具体时长、声音起点和音乐风格的服从需实际检查。音乐优先满足要求的用户素材、可用原声或已有授权素材，Seed Audio 可试短声音床。
- 参考可以是 Seedance 提取的实测短音频，也可以是 Seedream 图片、Three.js 渲染静帧或实际素材。图片用来表达场景，音频用来体现音色、空间或节奏。成片通常在编辑轴叠加豆包旁白。写实表演需要语音节奏或嘴型时，先核对 GenVideo 当前支持的参考类型。支持音频参考时附上实际语音片段，生成后复核同步。
- 无旁白、纯音乐和静音以用户意图为准。静音无需调用音频生成或语音合成。

## 旁白和精确对白

把纯文本、可选音色和语气写成工程内 JSON。用 `studio.py synthesize_speech` 传 basename、sha256 与短 ASCII `output_prefix`。接口使用已完成讲稿的 HTTP 单向流。WS 双向适用于实时对话，本视频工作流按文件制作。

```json
{
  "text": "欢迎来到工作室。我们先听旁白，再确定镜头节奏。",
  "speaker": "zh_female_vv_uranus_bigtts",
  "language": "zh-cn",
  "context_texts": ["请用清楚、自然的产品讲解语气朗读。"],
  "speech_rate": 0,
  "loudness_rate": 0,
  "enable_subtitle": true
}
```

账号已有且本任务获准使用复刻音色时，提供 `resource_id:"seed-icl-2.0"` 与实际 `speaker`，省略 `context_texts`。中英以外用支持该语种的音色和 `enable_subtitle:false`。没有原生字幕时，使用真实外部对齐的字幕并标 `caption_timing_source:"external"`，或在用户允许时设 `captions_mode:"none"`。只保留实际时间证据。

输出实测 MP3、规范讲稿 TXT、语音收据，有原生字幕时另有 SRT 和逐字时间戳 JSON。在 `presentation.narration` 用 `source:"tts"` 和 `provider:"doubao_tts"`，以实际哈希注册讲稿、语音、字幕和收据。工程需保留逐字时间戳包里的证据。字幕根据实际采用源区间映射到成片轴，烧录用 `edit.json` 的 `captions` 或前端逐帧字幕。语音在剪辑中保持 1×；要改语速，先改讲稿或服务参数再合成。

## 生成独立声音轨

为音轨注册 kind=audio 的 generation_job，填用途相关 shot_ids、entity_ids 和候选 output_paths。把最近受理的计划保存到同一工程目录，整个会话复用工程路径以保留生成记录和重试状态。请求 JSON 保存在工程目录，运行下面的命令，把版本号替换为最近受理的版本。

```bash
python3 /mnt/skills/film-production/scripts/seed_audio.py --project "$PWD" \
  --plan .studio/plan.json --request audio-request.json --expected-revision 1
```

```json
{
  "role": "sfx",
  "prompt": "单独生成约 4 秒音效。开始保持安静，第 1.3 秒有一声干净的塑料翻盖轻响。无旁白、无音乐，尾巴短。",
  "output_path": "assets/audio/cap-click.wav",
  "format": "wav",
  "sample_rate": 48000
}
```

支持角色 `ambience`、`sfx`、`dialogue` 和 `music`。输出 WAV、MP3 或 Ogg Opus。可设 speech_rate、loudness_rate、pitch_rate。对白可申请 provider 字幕，精确讲稿仍走 TTS。单次原始生成上限为 120 秒，按解码实际时长排剪辑。

`references` 为空时走文本生成；否则可用工程目录或会话上传目录中的一张 JPEG/PNG/WebP 图片，或最多三条 WAV/MP3/Ogg 音频。每项为 `{"type":"audio","asset_id":"room-ref"}` 或 `{"type":"image","asset_id":"room-view"}`，有实际 SHA。单项不超过 10 MB，音频不超过 30 秒。音频提示词用 `@音频1`、`@音频2` 等引用实际顺序。账号可用的预置或已授权音色 ID 以 `speaker` 提供，占一个音频参考名额。图片参考单独使用。

脚本把实际音轨写到计划路径，在旁边保存 `.audio.json` 收据及可用字幕。资产登记 `source:"doubao_audio"`、`audio_receipt_asset_id`，在 source_asset_ids 链接实际输入和收据。使用实际哈希。采纳独立音轨时保留本地收据供 `commit_edit` 校验，完整工程交付时将音轨打包进工程。根据实际试听或音画审查选择段落，不直接采用请求中描述的起点或时长。初次提交结果不明时保留请求 ID，按同一个计划路径查询写入结果。只有已确认失败时才换候选路径重做。

## 混音和终检

音轨分别用 narration、dialogue、native、ambience、sfx、music。对白发生时音乐和持续环境可用 `duck_under` 下压。动作用 `start_frame` 对齐真实接触点，环境和音乐用有限循环与淡入淡出。保留合适的 Seedance 动作声，避免再叠一条重复动作或双旁白。例如 24 fps 工程的接触在第 72 帧，若拟音主瞬态在源轨 0.18 秒，可从该源位置裁入并放在第 72 帧；要保留前导摩擦声则将整轨提前约 4 帧，再带画试听。背景的 duck_under 按所选语音区间压低，长旁白的内部停顿若需突出动作声，可调整包络或分段。混音里缺声时依次查源文件可解码、工程可读、源区间被采用、最终混音可听，已有合格音轨可直接复用。

在混音预览抽查关键段的实际讲话、字幕同步、动作反馈、音乐接缝和人声可听性。定稿按[成片快速验收](rendering.md)复用证据，疑点按片段复核。完整工程包记录实测响度和真峰，打包真实源音轨、收据和重放工程。

Seed Audio 在创建会话时绑定方舟 Vault。沙箱中的环境变量只提供凭据占位符，方舟在出站请求中向 `openspeech.bytedance.com` 注入 API Key。旧会话中的 `generate_audio` 和 `synthesize_speech` 仍由控制端处理。
