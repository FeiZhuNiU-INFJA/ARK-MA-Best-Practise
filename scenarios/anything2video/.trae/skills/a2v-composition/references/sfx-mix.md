# 独立动作声的真实消费

输入为当前`a2v.sfx-map/1`及其完整16bit/48k单声道WAV，映射保spec/renderer真实path/hash、canvas.fps/count、events[].role=sfx、asset_path/hash、source_samples、source_sample_rate、target_start_exact_s、rate=1/1、gain_db、pan、cue_frame与anchor_sample。完整音效从样本0到文件末尾，目标起点须精确到48k样本；target_start+anchor_sample/48000=cue_frame/fps。cue对应同版画面动作，设计帧映射不自动证明视觉同步。

在`a2v.final-encode/1`增加可选sfx_map_path/sfx_map_sha256；无需独立音效时省略或null。保持语音audio_map单独，音效没有line_id、narration_result或字幕。原生声点已经保底片时不重复加；多个独立map先选同版完整映射，不能混旧版本。声音增益和声像逐事件明确，pan=-1左、0中、1右，采用等功率声像。主轨master_gain_db可显式设置，默认0；所有轨相加后保浮点audio-master.f32并实测峰值，达到1时拒绝削波，不静默归一化/限幅或改验证阈值。调整当前增益为新版本后重新编码，保首次错误。

正常编码回执保存SFX stem、完整主轨、浮点峰值、当前声音角色/map/hash及样本placements。SFX stem不含语音、底片或音乐，保逐声点原件；它既供实际核听也供源包回查。最终封装仍保持整片音频覆盖与原有帧数/解码验证。

```bash
"$A2V_PYTHON" /mnt/skills/a2v-composition/scripts/verify_sfx_mix.py --final-result /mnt/session/storage/tasks/task/source/composition/final-v001/result.json --evidence /mnt/session/storage/tasks/task/source/review/sfx-mix-v001 --work-dir /mnt/session/storage/tasks/task/cache/sfx-check-v001
```

入口验证当前依赖字节、完整样本窗、声像、增益与cue，按当前映射重建单声道stem，量化误差须不超过2个16bit单位，stem不削波；再解码当前最终AAC，逐事件有效样本相关性至少0.15，允许±128样本AAC通路观测时差并记录实际lag，不改变映射。声音太低或被其他声遮住导致未确认时保真实错误，按实际混音订正新版本；不能因文件存在或命令里写了amix就判实际混入。

技术通过仅证明源、样本映射、stem与最终相关性，不证明声音主观悦耳、响度合适或画面动作一致。用户明确要求核听或同步观察时另用真实工具观察；未观察记pending。语音仍用verify_final独立核来源与必说原文。源包包含所有SFX原件、spec/map、制作入口、当前编码输入/输出/master/stem和核验回执；声音、画面动作或字幕修改后更新成片并核当前依赖。
