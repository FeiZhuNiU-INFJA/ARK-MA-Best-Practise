# 共用源时钟与多轨剪辑

compose.py 使用相对路径。剪辑尺寸、帧率和镜头帧数以 edit 为准，源素材生成时长另计。使用整数半开帧区间和有动机的切点。

```json
{"canvas":{"width":720,"height":1280},"fps":24,"audio_mode":"required",
 "shots":[{"shot_id":"s1","asset_id":"a1","path":"assets/a1.mp4",
   "sha256":"实际 SHA","source_start":0.5,"playback_rate":1,"frames":72}],
 "audio_tracks":[
   {"id":"native-s1","shot_id":"s1","role":"native","gain_db":-3,
     "fade_in_frames":3,"fade_out_frames":4},
   {"id":"music","path":"assets/music.wav","asset_id":"music",
     "role":"music","start_frame":0,"frames":72,"source_start":0,
     "gain_db":-9,"loop":true,"duck_under":["dialogue"],"duck_gain_db":-9,
     "envelope":[{"frame":0,"gain_db":-12},{"frame":12,"gain_db":0},
       {"frame":72,"gain_db":-18}]}],
 "copy":[{"text":"清晨的工艺","start":0.2,"end":2.8,"placement":"top"}],
 "font":"assets/font.ttc"}
```

与镜头关联的音频继承视频 path、source_start、playback_rate、帧数和时间位置。修剪、变速、换序后动作声仍同步。freeze_tail_frames 停格时镜头原声只用实际活动区间，环境与音乐可继续。独立轨有 start_frame/frames/source_start/playback_rate，可用实际哈希。变速使用 atempo，loop 显式控制，淡入淡出和相对帧音量包络需校验。音乐可按指定角色压低，静音模式不可有活动音轨。

audio_tracks 与旧 audio:{path,start} 二选一。混合轨的 contains_asset_ids 声明已包含哪些原声，避免重复。保存实际音频映射、哈希、响度和输入文件供重放。在混音预览时听关键片段，确认音乐、语音和动作声。有分歧时单独听抽出的真实音频并记录不确定。声音问题优先修声音。

字幕跟实际语音源时钟，换算为 `track_start + (source_caption_time-source_start)/playback_rate`。把映射后的字幕写到 `edit.json` 的 `captions:[{text,start,end,placement}]`，默认在底部，保留服务给出的短句时长。广告文案继续使用独立的 `copy` 字段并保留至少 1.2 秒的阅读时间。烧录时使用真实字体，并错开字幕和其他图层的排版位置。
