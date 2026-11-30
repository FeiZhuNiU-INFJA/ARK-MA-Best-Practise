# 原生声音、逐句局部字幕与最终消费

人物对白默认由code2video逐句烧录字幕，保Seedance原生声音；禁止让Seedance在画面生成字幕。只有本次用户原文明确关闭人物字幕才省略，并在导演assembly.subtitles.dialogue_captions记disabled_by_user。旁白默认仍不显示逐字字幕。字幕、主标题、标注的层级和位置独立；烧录在画面增强之后，字幕不会再被源画面色差或波纹扭曲。

原生人物声音不转TTS。输入必须是当前实际`a2v.video/1`结果，`normalized_job.implementation=seedance_genvideo`且`dialogue`含非空逐字句、唯一line_id；源视频已经就绪，`source.path/sha256/asset_id`均真实。同片可以有多人连续对话，不为了字幕入口把一个可容纳的小场景按句拆成不同视频job。

每句一个局部cue，不将多句合并挂到源片结尾。每窗不超过6秒，文字最多两行/56字，各窗不重叠，end时立即退场。同片保连续人物原声，不为了字幕把场景重生成。源窗里的每个line_id给独立cue_windows；时间状态为planned或observed并绑定依据。planned来自明确局部显示计划，不证明实际语音同步；observed来自本次听测记录，内容验收仍另记。绝不均分对白或用整段RMS伪装句界。

导出规格`a2v.native-subtitles-input/2`：

```json
{
  "contract_version": "a2v.native-subtitles-input/2",
  "video_result_path": "当前内部真实video-result路径",
  "video_result_sha256": "当前结果实际hash",
  "source_start_exact_s": "0",
  "source_end_exact_s": "5",
  "target_start_frame": 60,
  "fps": "60/1",
  "cue_windows": [
    {
      "line_id": "当前真实dialogue line_id",
      "source_start_exact_s": "1",
      "source_end_exact_s": "3",
      "timing_status": "planned",
      "evidence_ref": "当前局部显示计划路径"
    }
  ]
}
```

源窗来自本次实际采用的片段，目标帧为该窗在最终时间线的起点；本例形状只示意1秒代码片后接5秒原生片。不能直接照抄尚未测量的源长度。流起点差须在实际源使用合同中保留，未能完整解码所选窗时不能报成功。

正常CLI：

```bash
"$A2V_PYTHON" /mnt/skills/a2v-composition/scripts/export_native_subtitles.py \
  --spec <上述规格路径> --output-dir <内部任务根> \
  --version v001 --width <成片宽> --height <成片高> \
  --font-file "$A2V_FONT_DIR/NotoSansCJKsc-Regular.otf" --font-family "Noto Sans CJK SC" \
  --font-size <整数像素> --margin-lr <整数像素> --margin-v <整数像素>
```

`--font-license`默认`/usr/share/doc/fonts-noto-cjk/copyright`；`--mix-sample-rate`默认48000。按画幅给字号和边距。直接调用，不能预读安装源码或运行--help。

入口用ffmpeg解码实际原声窗并保RMS活动测量；字幕时间直接按各cue_windows换算至真实源样本和目标帧，不采用RMS外窗。content_status=pending、text_origin=generation_request_not_transcript，timing_scope标explicit_planned_local_window或explicit_observed_local_window。它不是ASR或语义逐字验证，实际发音/同步/自然度仍需真实核听依据。

结果包括`source/evidence/native-speech/vNNN/measurement.json`、`native-speech.json`与提取日志，`source/audio/native-dialogue.vNNN.wav`、`subtitles/native-dialogue.vNNN.srt/ass`、真实font_path，及`source/maps/audio-map.native-dialogue.vNNN.json`、`caption-map.native-dialogue.vNNN.json`。`audio-map`使用`native_speech_result/native_speech_result_sha256`；事件结构与旁白事件相同，role为native_dialogue。旁白同版本另保narration角色文件；多段原生声音分别用新导出版本。使用导出回执路径，不推算另一个结果位置。

旁白默认不参与字幕合并，真实audio-map照常混入。只有本次明确要求旁白字幕才在导出时给caption-policy=speech、合并时给include-narration。最终ASS来自本次实际采用来源；各audio-map分别保留，不混成失去provider来源的结果。

若原声音轨已随拼接底片进入终片，encode_final的`keep_base_audio=true`、`audio_map_path=null`，防止重复混同一句；verify_final仍传本原生audio-map验证来源与实际混入。若明确只从独立WAV组织声音，`keep_base_audio=false`并传本audio-map。两种方式由当前声音组织选择，不同时使用同一句。

verify_final完整核音画规格、解码、音轨覆盖与非静音，从原视频同窗再解码WAV核字节，比较当前源声与成片相应位置的相关性。`source_and_mix_status=pass`只证明源声进入成片；原生字幕内容、实际发音与自然度保持pending。源包登记原始视频、真实结果、导出规格、原生WAV、测量与提取日志、字幕/字体、audio-map、终片spec和验证；不能生成假的旁白结果或改写provider来通过入口。
