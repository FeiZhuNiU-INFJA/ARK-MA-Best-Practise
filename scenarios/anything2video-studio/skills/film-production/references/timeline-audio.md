# 共用源时钟与多轨剪辑

compose.py 使用相对路径。剪辑尺寸、帧率和镜头帧数以 edit 为准，源素材生成时长另计。使用整数半开帧区间和有动机的切点。

```json
{"canvas":{"width":1080,"height":1920},"fps":24,"audio_mode":"required",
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

计划标记 `native_action_audio: true` 的镜头，剪辑须包含以其 shot_id 绑定的有效原声轨，如上例的 native-s1；同镜原生对白可承担这一轨。单独加音乐和环境底时也要显式保留原声。

与镜头关联的音频继承视频 path、source_start、playback_rate、帧数和时间位置。修剪、变速、换序后动作声仍同步。freeze_tail_frames 停格时镜头原声只用实际活动区间，环境与音乐可继续。独立轨有 start_frame/frames/source_start/playback_rate，可用实际哈希。变速使用 atempo，loop 显式控制，淡入淡出和相对帧音量包络需校验。音乐可按指定角色压低，静音模式不可有活动音轨。

audio_tracks 与旧 audio:{path,start} 二选一。混合轨的 contains_asset_ids 声明已包含哪些原声，避免重复。保存实际音频映射、哈希、响度和输入文件供重放。在混音预览时听关键片段，确认音乐、语音和动作声。有分歧时单独听抽出的真实音频并记录不确定。声音问题优先修声音。

字幕跟实际语音源时钟，换算为 `track_start + (source_caption_time-source_start)/playback_rate`。把映射后的字幕写到 `edit.json` 的 `captions:[{text,start,end,placement}]`，默认在底部，保留服务给出的短句时长。广告文案继续使用独立的 `copy` 字段并保留至少 1.2 秒的阅读时间。烧录时使用真实字体，并错开字幕和其他图层的排版位置。

## 完整粗剪与首次观看

在工作目录按预期片长和观看顺序接出一版能从头播到尾的粗剪。缺画面可用静帧，缺解说可用临时旁白；决定观众能否理解的证词、操作结果或声音转折尽量使用真实素材。若只能用占位卡写出“这里将展示结果”，把该处的说服力留待实镜验证。静音委托按静音观看，锁画委托直接使用锁定画面。

按目标观众的条件正常速度完整播放一遍，先只给看片所需的背景，保留预期答案到复盘时再对照。用自己的话复述看到了什么、在哪一刻明白关键变化、从哪里开始跟不上。把这些时刻与 `brief.objective` 对照，区分有意的悬念与缺失的前提。例如教程到第 18 秒才说明原设置，观众在第 9 秒看见数值变化却无法解释原因，就把原设置移到操作前；两段提供同一证据时，删去较弱的一段。

修改后从头连播，检查换序有没有提前泄露答案或留下失去指代的旁白。观看顺序成立后再精制受影响镜头；只有局部接缝存疑时，直接按下节比对相邻镜头。

## 按信息和反应落刀

先从动作或声音找到使下一镜成立的时刻。访谈可以停在听者刚露出的反应，下一句话先入声再切回说话人；演示要等指针动作产生真实结果并可读，再切下一步；音乐片可让一整个乐句建立重复，在转折留一拍安静。参考片有镜长数据时，分段看快慢落在何处，尤其注意峰值前留了什么。最终切点服从本片动作、词尾、操作结果和用户定时要求。

反馈“太满”时，分辨是换镜太频繁、镜内移动过大，还是文字、主体和图表在同一时刻争抢视线。先在现有时间线上只改最可能的一项。例如保留剪点和音乐，把右侧标注延后到主体动作完成。带声对比同一区间，若信息顺序已经清楚就保留；若拖沓来自读完后的空等，只缩短停留。锁画任务在可改的配音、音量或停顿范围试。
