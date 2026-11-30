# 12秒洗发动作与准确文字层

这是独立使用片段教材，展示导演v2怎样分开镜头、job、声音和文字，不是完整卖货广告。计划JSON为同目录hybrid-wash.json；没有生成媒体或测量。

1080×1920、目标60fps、720帧。人物已湿发、泵头已解锁，展示取液到开始洗发；不宣称洗净。摄影源按真实fps/PTS映射，透明代码层原生60fps。

| 镜头/目标帧 | 观众所得 | 可见行动与初末态 | 实现/控制 | 声音/字/切点 |
|---|---|---|---|---|
| s01 [0,180) | 使用从已湿发和可操作瓶开始 | 左手拢发，右手取瓶，左掌伸平接液；仍未按泵 | video_wash｜video_generation / seedance_genvideo：真人湿发和接物表演；完整文字控制初态 | 无语音；180进入手部细节 |
| s02 [180,480) | 取液完成，人物关注自己 | 压泵一次、放稳瓶松手、看镜中；左掌有液体不自行起泡 | video_wash｜video_generation / seedance_genvideo：动作与原生人物句同一单元 | [320,440)人物原生“今天先到这里。”，按泵/放瓶声可选；480承接左掌液体 |
| s03 [480,720) | 洗发刚开始，主题邀请可读 | 揉开、抹入湿发发根、轻揉；未冲洗 | video_wash｜video_generation / seedance_genvideo底片；text_wash｜code_render / browser_canvas：120帧准确中文透明叠层 | [600,720)显示“给自己一点时间”；原生句字幕等实际对齐 |

video_wash覆盖三个内部镜头，job.segments只保存局部帧与镜头引用，不重复动作。text_wash完整局部[0,120)，放目标[600,720)。compose_wash等二者，FFmpeg保原声和长底片；短层不能冻结或截短12秒视频。

reference_requirements明确两项：连续单job的手/泵/湿发状态由完整文字解决；字形/字区由确定性规格控制，字体仍待真实文件与许可。没有跨job身份要求，不额外生成身份库存。

请求时长、实际源帧率、音长、字体/alpha、合成环境和语音字幕对齐均待生产证据。request_duration_s=null不等于接口支持12秒；719是最后目标采样帧。当前director-breakdown.md实际写输出根，版本JSON/MD与current-plan放source/plans。
