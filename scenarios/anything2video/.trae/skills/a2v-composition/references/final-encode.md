# 终片编码与完整音频

输入`a2v.final-encode/1`：

```json
{
  "contract_version": "a2v.final-encode/1",
  "base_video": "/mnt/session/storage/tasks/task/source/composition/overlaid/overlaid.mp4",
  "base_sha256": "实际底片hash",
  "canvas": {"width": 1920, "height": 1080, "fps": "60/1", "count": 360},
  "keep_base_audio": true,
  "base_gain_db": 0,
  "audio_map_path": "/mnt/session/storage/tasks/task/source/maps/audio-map.narration.v001.json",
  "audio_map_sha256": "实际映射hash",
  "sfx_map_path": "/mnt/session/storage/tasks/task/source/audio/sfx-v001/sfx-map.json",
  "sfx_map_sha256": "实际独立音效映射hash",
  "master_gain_db": 0,
  "subtitles": {"ass_path": "/mnt/session/storage/tasks/task/subtitles/combined.v001.ass", "ass_sha256": "实际ASS hash", "font_dir": "/mnt/session/storage/tasks/task/source/fonts"},
  "crf": 18
}
```

路径和hash为合同形状示意，生产时只填当前真实值。底片已经按目标尺寸、fps和总帧数拼接并合叠层。keep_base_audio=true须有实际底片音轨，base_gain_db显式给出混音音量；旁白由当前audio-map.events的asset_path/hash、source_samples、source_sample_rate、target_start_exact_s、rate和gain_db消费。rate=1/1，原声段必须完全包含于终片；当前入口消费实际WAV及其真实样本范围，不重新生成声音。无需旁白时audio_map_path=null；无需字幕时subtitles=null。有声终片至少有真实底片声音或明确旁白。

字幕导出按角色与版本保留；旁白默认只保audio-map、不烧全文，人物字幕按逐句局部窗。明确要求旁白字幕才启用导出speech及合并include-narration。采用多份当前字幕时合并其实际caption-map，烧录用实际ASS回执/hash。原生声音已在底片、旁白从独立WAV混入时，keep_base_audio=true，audio_map只传旁白来源；verify_final分别核两类实际audio-map，不重复混原声。

动作音效使用独立sfx_map_path/hash，完整合同与核验见[音效实际混入](sfx-mix.md)；无需独立音效时省略或null。audio_map仍只传语音，不把SFX塞入语音unit/字幕。入口输出SFX stem、浮点主轨峰值与按角色登记的placements，显式master_gain_db控制总增益；削波报错保源并订正新版本。

Seedance原生音频按[原生声音合同](native-speech.md)取得逐句cue_windows字幕与来源映射；若已经保在底片音轨，encode_final保底片声音并令audio_map_path=null，verify_final仍消费原生audio-map确认实际混入。旁白与原生来源合同分别核验，不能因无TTS结果要求重生人物声音；planned显示窗不证明实际语音同步，内容未核听保pending。无必说句的真实原声及明确用户静音分别按[声音政策](audio-policy.md)处理，不伪造语音结果；版本迁移与效果欠佳后的完整交付按[版本发布](publication.md)处理。

先把每条声音重采样至48k，按真实目标起点移位、显式音量混合，补足连续时间线并裁到`total_frames/fps×48000`的精确样本数，保存无削波的audio-master.wav。补齐未发声的空窗是混音，设计音效来自真实完整WAV，不可补假的人物声音、拟音或旁白。再将准确裁帧的底片与完整音频主轨编码；不使用-frames:v控制有声封装。视频在filter内trim=end_frame控制，封装用目标时长，同时验证真实视频帧数、fps、音频流时长和全片解码。

MA实测曾出现：6秒144帧视频用-frames:v限制封装后，音轨仅5.952秒。即使源混音WAV为6秒，视频输出计数仍可能提前停止音频写出。正常入口分开主轨与封装，保持短音轨验证阈值，修订版本重新封装并核当前真实依赖。

同一约束覆盖合成中间底片与透明层消费：有声中间态在filter内裁准视频帧窗，音频按样本/时戳选窗并完整编码；透明层入口保持主视频自然EOF并copy底片全部音频包，输出后核实帧数。不能先把源声音截短，再用终片补静音冒称原声完整。

输出仍用向后兼容的`a2v.final-result/1`合同名，但实际视频为内部draft.mp4，delivery_state=draft；其中code2video_pass是实际a2v.code2video-final-pass/1，记录当前正常入口源码、真实输入/输出hash、帧处理/样本混音/字幕等操作及完整命令日志。合同名不授予final资格。主声实际混入仍用verify_final核验，SFX另核当前混入；原音轨阈值保持原值。发布须给当前--code2video-result、同字节--verification、源包，含独立音效再给--sfx-verification，正常发布通过才复制晋级为可见final.mp4。缺末处理或未核版本只能用draft发布入口。源包保本入口、spec、master、当前映射和全部验证；声音/字幕/图层变化时重输出并核当前依赖。

源包当前candidate_video依赖code2video_result，两个角色必须指向本次末处理结果与已核draft。发布消费真实package-result、source_index_path/hash及当前角色；不能用旧源包配新版视频或孤立result宣称final。下载方以MA实际发布回执和相同视频SHA256保final，缺末处理证据时下载名为draft。

飞书网关根据已登记的原片签发下载链接；原片符合上传大小限制时，同时在话题内发送原片供直接播放。
