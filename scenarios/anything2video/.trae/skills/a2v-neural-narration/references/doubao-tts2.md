# 豆包语音合成2.0：本技能自带的真实接入

当前试听合同：MA ViewMedia不支持直接WAV，正常synthesize返回`asset.listening_path`为黑帧MP4承载的当前声音。只返回视频画面时不能核听，成功打开和含音轨均不是听觉证据；逐资产保真实已打开状态，发音、停顿听感、句尾和广告腔保持pending。原样工作音频在`asset.path`，独立WAV试听副本在`asset.listening_audio_path`，不把它们传给ViewMedia。MP4的AAC供试听，不替代WAV样本或字幕源；结果保其实际hash与用途。所有试听与说明按job分目录，避免同名unit覆盖。

当前项目使用 `doubao_tts2_http`：[官方单向HTTP](https://docs.volcengine.com/docs/doubao-voice/unidirectional-streaming-text-to-speech-http?lang=zh)，POST `https://openspeech.bytedance.com/api/v3/tts/unidirectional`。同一脚本保留 `doubao_tts2_ws`：[双向流式WebSocket](https://docs.volcengine.com/docs/doubao-voice/bidirectional-streaming-text-to-speech-websocket?lang=zh)。两种方式资源ID均为 `seed-tts-2.0`，同一内置voice和语气字段；运行证据来自本次MA请求和返回，不能用文档存在宣称已产声。

## 环境和凭证

脚本为本目录上一级的 `scripts/doubao_tts2.py`。运行在MA，使用环境预配置的`A2V_PYTHON`、`websockets==15.0.1`、FFmpeg/ffprobe、豆包TTS2官方HTTP/WebSocket接入。标准依赖在Environment的`packages.apt/pip`原生声明并预装；Session启动与制作不安装包、不另建venv：

正常语音入口直接消费已部署的解释器、依赖与Vault配置，Agent不先读取环境报告、不查包版本或打印env。下面的CLI、内部请求合同与自有完整示例就是正常调用依据，不预读doubao_tts2.py/verify_narration.py源码，不运行--help或wc检查脚本。语音事实以本次真实请求、服务回执与音频证据判断。

```bash
"$A2V_PYTHON" /实际挂载路径/scripts/doubao_tts2.py --phase prepare --request /实际请求路径.json
```

MA Session绑定Vault；凭证从 `DOUBAO_TTS_API_KEY` 注入，仅传 `X-Api-Key`。Vault在沙箱里可能提供不透明占位符，真实值在授权出口替换，不检查UUID形状、不打印env、不启用HTTP/WebSocket DEBUG。保持默认TLS校验，不将密钥写源码、请求文件、日志、源包或重试命令。只需要已授权 `openspeech.bytedance.com` 出口。

## 内部请求

输入合同 `a2v.doubao-tts2-request/1` 是脚本输入，不可当提供者body。它在通用units/lines上加result_version和本次provider配置，implementation选择doubao_tts2_http或doubao_tts2_ws，见[合法独立旁白例](../examples/doubao-natural-ad.json)。直接逐字稿可以正常化；导演的每条独立旁白映射为unit、line、目标窗和真实声源ID。

内置voice从当前[官方声线表](https://docs.volcengine.com/docs/doubao-voice/tone-list-3?lang=zh)按内容自由选择，男女声均可。下面是2026-11-25核对到的部分例子，不是脚本允许列表；官方新增声线也可在确认其适用资源后选择，实际受理才是本账户证据。

| 声线例子 | voice_id |
|---|---|
| 女声 Vivi 2.0 | `zh_female_vv_uranus_bigtts` |
| 女声小何 2.0 | `zh_female_xiaohe_uranus_bigtts` |
| 女声邻家女孩 2.0 | `zh_female_linjianvhai_uranus_bigtts` |
| 女声知性灿灿 2.0 | `zh_female_cancan_uranus_bigtts` |
| 男声云舟 2.0 | `zh_male_m191_uranus_bigtts` |
| 男声小天 2.0 | `zh_male_taocheng_uranus_bigtts` |
| 男声少年梓辛 2.0 | `zh_male_shaonianzixin_uranus_bigtts` |
| 男声儒雅逸辰 2.0 | `zh_male_ruyayichen_uranus_bigtts` |

官方显示名可能更新，按voice_id与当前音色表对应，不把旧名“陶城”另当一款声线。相同解说者在同一视频内保持voice一致，不把上一条视频或示例女声固化到后续任务。语气进入 `req_params.additions` 的JSON字符串内 `context_texts`，绝不拼到text；串行unit共享section_id保持关系语境。它是方向请求，不保证天然达到拟人效果。

新请求优先24000Hz、PCM、speech_rate=0、enable_subtitle=true；同版正式actual必须显式给format和sample_rate。官方流式文档推荐PCM、不建议WAV；MA真实流式WAV曾在严格解码时报corrupt input packet，首错保留，不忽略损坏或重试旧请求。本项目流式入口只接受pcm/mp3，已有MP3仍完整保存；MP3可给160000bit/s，PCM不传bit_rate。读速范围[-50,100]是服务参数，不是准确时长控制。锁句不能通过截尾塞窗。音频原始格式保留，另完整解码为PCM WAV，测样本数、峰值和RMS。原始PCM没有容器，ffprobe与ffmpeg必须显式按s16le、实际采样率及单声道解释，不凭扩展名猜容器。

## 准备、文本核对、正式提交

```bash
"$A2V_PYTHON" /实际挂载路径/scripts/doubao_tts2.py --phase prepare --request /授权工作目录/voice-request.json
"$A2V_PYTHON" /实际挂载路径/scripts/doubao_tts2.py --phase preflight \
  --prepared /授权输出目录/source/requests/voice_job/prepared.v001.json \
  --review /授权输出目录/source/reviews/voice_job/preflight.v001.json
"$A2V_PYTHON" /实际挂载路径/scripts/doubao_tts2.py --phase synthesize \
  --prepared /授权输出目录/source/requests/voice_job/prepared.v001.json \
  --review /授权输出目录/source/reviews/voice_job/preflight.v001.json
```

路径用真实挂载脚本路径代替示例。prepare只落normalized、provider定义快照与纯actual请求。preflight用本脚本分别核HTTP和WebSocket的字段、声线、资源、逐字正文、句绑定及哈希，输出`a2v.review/1`且保`prepared_sha256`扩展字段；不要现场另写字符串搜索式检查。执行者还须读当前独立旁白与声音预算，不能把它当全片创意审查。正式阶段从这些同字节actual发送协议帧，不重新编一组隐藏参数。

这三个phase已经列全实际CLI参数：prepare只用--request；preflight/synthesize只用--prepared和--review。prepare返回真实prepared_path，preflight返回review_path，synthesize返回result_path；后续直接用这些路径，既不猜声音目录，也不为确认返回形状读安装入口。

HTTP只有单个POST：核`body.req_params.text`逐字正文、`speaker/audio_params/additions`；没有StartSession/TaskRequest事件。WebSocket才核StartSession的`req_params`无精确键`text`，TaskRequest的`req_params.text`为逐字正文。`context_texts`是合法语气键；用解析后的JSON键与路径检查，不对`json.dumps(body)`搜索`text`子串。JSON字符串`additions`须先解析再核结构，语气中的普通词不构成重复发声字段。

报告`bindings[]`每项统一含`role/path/sha256`，actual请求项另含`unit_id`；角色分别为prepared、normalized、schema、actual_request。准备稿的`actual_requests[]`不是报告bindings形状，写报告时明确正常化，不能直接拼接造成字段缺失。消费报告前先读取实际键/类型和非空样本。

HTTP准备稿是纯POST/body/headers，新增官方X-Api-Request-Id，req_params有逐字text、speaker、audio_params和additions。响应为流式JSON，data严格base64解码，保原始响应、sentence/words、块偏移与服务log ID。MA实际返回普通包code=0，最后包 `{"code":20000000,"message":"OK","data":null}`；此终止成功码已按本次真实响应修正，不能把它当失败后重复收费。其他非零码仍失败；成功终止、完整HTTP流正常结束、非空音频和完整严格解码分别记录。遇HTTP/服务错误或连接截断不当成功，不自动重复提交。

WebSocket状态：StartConnection→50→StartSession→150→TaskRequest→FinishSession→声音/句时戳→152→FinishConnection→52。逐包检查长度、JSON/二进制类型、压缩、事件和session_id，保原始协议包、事件、音频块偏移及服务log ID。中断、鉴权失败、SessionFailed或无声音都交失败回执，已有同版执行不自动重付费。MA中曾在握手收到空正文Envoy403（无合成事件），只说明该路径失败，不证明密钥无效；HTTP同模型传输由调用者基于实际证据选择，出新版本并重核请求。

## 服务时戳和内容证据

enable_subtitle与350/351/364事件只表示请求及返回机制。先读取本次事件小样本的真实keys/类型/空值，再依官方单位把真实时戳映射到当前解码样本，说明MP3 delay/padding与时间起点；不能猜字段或按字数平摊。逐句单unit可用完整声段与真实句界做句级字幕，若长句拆屏则需内部时戳证据。

服务返回文字和时戳用于服务一致性与样本边界。synthesize默认partial；运行自带verify_narration.py后，服务文字、真实样本边界与来源合格可记制作complete。其scope不包括逐字发音或自然度核听，`audio_listening_status`与`delivery_check`未核听保pending。不要仅凭脚本退出0改状态；读取实际结果、说明与当前哈希，合成消费当前来源与边界合格声段。

用自带`verify_narration.py --result <synthesize返回的真实result_path> --version <新版本>`核内容与句界。它直接读取units[].asset.path，不拼旁白目录；真实HTTP词时戳为sentence.words[].startTime/endTime秒，word可含标点。比较归一化全文和边界，不断言词数量等于含标点文本长度。核听未做如实披露，默认不阻止内容与边界合格声音进入合成；明确要求自然度验收的任务保相应未完成项。

完整广告中的混音依据是声段源样本→全局起点的映射。音频生成先完成可以与画面并行，最终合成时保连续环境音、必要接触声和真实旁白；不用另一个TTS自动替人物对白。

交接样本start/end/sample_rate与target.start_frame为整数，fps为有理字符串，秒值为有限数值；下游内部可用Fraction求时间，但写JSON前必须转为上述类型。不能将分数计算对象当机器合同值。

## 标准TTS2语音方向与已核官方字段

原入口已经发送context_texts和共享section_id；自然度问题不能简化为漏传指令。语音先定具体关系与生活处境，2–4句有承接的段落合一unit，保原line_id及Unicode跨度，避免逐句重新起广告调。声线依据当前官方表和内容选择，示例不限制男女或年龄感，实际受理与核听才是本账户证据。

合法独立旁白例使用一个paragraph unit承载两句，两个line仍分别保留逐字正文和实际Unicode跨度；整段正文一次提交，服务时戳再定位内部句界。不能照旧式逐句unit拆法把每个提醒都重新起调。仅当画面中有明确长间隔、说话关系变化或真实声音预算需要时分unit，理由写入delivery；不能仅因字幕要分两屏就拆语音请求。

provider.delivery_controls与unit.delivery_controls可选，后者覆盖前者：speech_rate[-50,100]、loudness_rate[-50,100]进入audio_params，pitch[-12,12]进入additions.post_process.pitch，HTTPsilence_duration[0,30000]毫秒进入additions。官方语速端点-50为0.5倍、100为2.0倍；这是全单元合成读速，不能据此保证某句精确秒数。尾静音不是句中停顿控制。unit.context_texts可明确非空方向数组，缺省仍合并base_delivery和delivery；方向不拼入发声text。默认读速0、音高0，按本次内容自由调节，不能用强行加速/升调冒称自然。标准内置音色不加仅克隆音色适用的model/tone_fidelity，不复制1.0emotion字段。本次要求核听时读asset.listening_path实际声音，分别记发音、停顿、句尾和广告腔证据。

节奏可以写成“起句利落；连接词轻快；关键原因稍放缓；结果前短停；句尾明确收下”，也可以随段落改变，但不把它变成固定语气模板。独立旁白按语速参数与context_texts组合表达，支持字段以当前接口为准。官方语音标签的抢先体验有特定音色范围，不能把所有声线都当支持，也不默认把方括号导演文字拼进锁定逐字稿。人物对白继续保视频原生声音，本入口只处理独立旁白。

官方[音色表](https://docs.volcengine.com/docs/doubao-voice/tone-list-3?lang=zh)及[语音指令](https://www.volcengine.com/docs/6561/1871062?lang=zh)说明字段，不能替代本次实际请求与核听。
