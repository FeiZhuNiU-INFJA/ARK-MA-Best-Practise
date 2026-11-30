# 无必说句与明确用户静音

默认verify_final的audio-policy=speech，沿用当前原生或豆包TTS2映射。人物与旁白混用时分别核两份当前映射；不能因语音缺项而把广告改成无语音。

普通视频当前计划没有必说句、只有真实原声/环境/音乐时，采用`a2v.audio-source-map/1`：

```json
{
  "contract_version": "a2v.audio-source-map/1",
  "policy": "native_bed",
  "requirement_evidence": {"path": "当前需求或有效计划路径", "sha256": "真实hash", "quote": "文件内无必说句的原文"},
  "events": [{
    "event_id": "真实声源事件",
    "role": "native_audio",
    "asset_path": "当前源视频或WAV路径",
    "asset_sha256": "真实源hash",
    "origin_evidence": {"path": "当前来源JSON路径", "sha256": "来源JSON hash"},
    "source_sample_rate": 48000,
    "source_samples": {"start": 0, "end": 240000},
    "target_start_exact_s": "0",
    "rate": "1/1"
  }]
}
```

role允许native_audio、environment、music，events非空且event_id唯一。origin_evidence真实JSON的`source.path/sha256`必须绑定上述源容器/WAV；可直接消费已有video-result.source。样本与目标长度必须来自实际源，例子不替代测量。无line_ids，不提供虚构normalized_job/units/语音provider。全片仍核解码、声音时间线、非静音、源字节和目标混入相关性；不宣称已核听无对白。

`verify_final.py --video <内部实际视频> --audio-map <上述真实映射> --audio-policy native_bed --evidence <新目录> --work-dir <新工作目录> --count <真实帧数> --fps <有理帧率> --width <宽> --height <高>`。原声已在底片时encode的keep_base_audio=true、audio_map_path=null，验证映射不会再混一次声音。若无声源应修复来源/声音；不能拿静音假装native_bed。

用户明确整片静音或无语音且无任何声音时，保存同合同`policy=user_silent`、`authorization=explicit_user_request`、`events=[]`，requirement_evidence绑定真实用户原文。encode spec另加`audio_policy=user_silent`、`silence_authorization_path/sha256`，keep_base_audio=false，audio_map_path及sfx_map_path为null。正常入口制作完整零样本主轨、帧处理与封装；verify_final用`--audio-policy user_silent`与同一授权映射核完整时间线和实际零声音。两种特殊分支都不能传非空required-text。
