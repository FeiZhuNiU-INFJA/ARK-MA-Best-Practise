---
name: a2v-neural-narration
description: 用自带豆包语音合成2.0官方HTTP或双向WebSocket脚本制作逐字旁白，处理声线、口语表达、读法、时窗、真实请求与样本级边界。用于MA独立解说配音；不代写台词、不补人物对白、不做整片混音。
category: general
---

# 让每一句旁白说得清楚，并有真实时间依据

正常结果`units[].asset.listening_path`为承载本次真实声音的MP4：黑帧不是产品画面，当前ViewMedia不直接读取WAV/PCM。容器打开或含音轨不证明当前模型听到了声音；只有工具返回可辨认音频内容才能核听发音和自然度。只返回画面时如实保pending，各资产的已打开状态须有各自真实调用。工作WAV仍从`asset.path`供字幕、样本映射与最终混音；原样试听WAV另在`asset.listening_audio_path`保留。每个job有独立narration/job目录及说明，不覆盖另一job。不能为核听另猜或手写试听路径。

本文的声线、合成单位、语速、停顿与目录组织等默认约定，只在用户未另行指定时生效；用户明确要求的输出路径、文件名、声线、结构、格式、范围或内容优先于这些默认约定，冲突时以用户为准。来源 Agent 的系统硬约束（合同版本与枚举、固定证据标识、豆包语音合成2.0唯一提供者、输入模态与pending边界）不属可覆盖默认，本段声明不降低其要求。

目录合同：`output_dir`由调用者传入已授权的内部制作根绝对路径；声音、试听副本、说明、请求、对齐和结果均保这里。完整视频默认可见outputs为剧本、导演表、final.mp4，旁白不单独复制到可见目录。不自行解析环境变量、列目录或搜索任务位置。

接收逐字句和表达目的，确定声线、发音、合成单位与时间预算，再按当前真实TTS接口提交。保留原始声音，以实际解码音频测量时长、核对内容和定位句界。交付可用于合成的声段与来源清单；没有真实语音时只交准备结果或阻塞原因。

正式调用与声音测量在调用者授权执行环境完成；本项目该环境为MA。本技能不依赖尚未生成的视频或其他技能。自然语言加逐字稿可以整理为一个旁白job；有既定job则保台词、目标窗及已授权声线。人物对白默认来自视频原生声音，即使人物暂时在画外也不自动改用TTS。

混合声音广告只消费独立旁白句，不接管整片声音。人物口语负责现场关系与选择，旁白可在其前后串联结果、省去等待或接下一场，通常交替主声窗；不复述刚说过的人物句，不生成开盖、碰撞等现场拟音。紧节奏靠意群、动作并行与清楚的承接，不把全片铺满解说或压缩成急读。

## 按表达难点读取自己的教材

读[旁白表达与读法实例](references/delivery-and-pronunciation.md)，处理技术解说、生活旁白、快节奏表达、多音字、数字单位和段落承接。先写表达目的，再给少量重音/停顿方向，不把提供者字段当配音方法。

执行请求、真实内容核对、样本边界和交付按本文；只准备配音方向的任务交准备稿，不造声音测量。

当前项目使用 `doubao_tts2_http`（官方单向HTTP），也保留 `doubao_tts2_ws`（官方双向WebSocket）。必须读[豆包语音2.0接入](references/doubao-tts2.md)，使用本技能自带 `scripts/doubao_tts2.py` 在MA运行。MA中WebSocket曾返回空正文Envoy403，HTTP是同一模型/资源/voice的合法传输方式，不是其他语音替代。凭证由Session Vault的 `DOUBAO_TTS_API_KEY` 注入；只检查非空，不打印、不归档、不将沙箱占位符形状当鉴权失败。code2video语音与独立旁白只使用豆包语音合成2.0，合同不接受其他提供者。接口不可用时保真实阻塞。

新流式请求优先24kHz PCM，正式请求不使用WAV；保留服务原始PCM，以s16le、真实采样率和单声道完整解码成工作WAV，PCM不传bit_rate。这个格式约定同时适用于prepare、preflight、actual与示例，解码仍严格核验，不忽略损坏声包。

## 一、先判定声音任务和制作单位

| 输入目的 | 制作选择 | 需要保留 |
|---|---|---|
| 单句解说、独立结尾句 | 一句一个合成单元 | line_id、完整句、原始音频与句界 |
| 连续解释、前后呼应的段落 | 同一声线合成一段，保逐句锚点 | line顺序、段内对应文本范围、每句真实时间 |
| 分散在不同镜头的短句 | 可批量提交独立单元 | 不同unit_id和请求，不能按完成顺序替代句序 |
| 已有授权旁白音频 | 导入并测量，不重新TTS | 原来源、文件哈希、转写及使用区间 |
| 画内/画外人物表演对白 | 返回来源不匹配 | 不用旁白补嘴型、替角色说话 |

独立逐句利于换一句，但容易每句重置呼吸和情绪。连续段落利于连贯，但改一句可能要重做整段。按表达关系和未来编辑需要选择，不把“一句一文件”当不可变规则。

长文本按完整意群和段落拆，不在否定词、数字单位、姓名或一句关键因果中间截断。提供者有长度限制时，先按真实计量规则计算；字数、字节、token、时长不是同一个限制。

声线由本次内容、说话关系与当前可用内置音色决定，男女声、年龄感与表达气质都允许选择，不把教材示例或上一条视频的voice当默认限制。同一角色/解说者在同一视频内保持voice与基础风格一致，速度、轻重和句尾可随段落变化，不为每句随机换声音。已有音频可以只消费，不伪称本次TTS产物；跨来源拼接时明确音色、房间感和采样差异。

## 二、逐字稿、读法和提交文本分开

每句保存三个层次：

- `display_text`：当前逐字原文，供内容核对及字幕文字候选，不能静默改。
- `pronunciation[]`：词、期望读法和理由；不会自行出现在字幕中。
- `submitted_text`：实际送给服务的内容。等于原文，或是已记录并允许的口语读法展开。

中文读法优先解决本次会出现的歧义：

| 类型 | 怎样决定 |
|---|---|
| 多音字 | 看词义和语境，例如“重新”读chóng，不仅看单字 |
| 人名、品牌、地名 | 有提供者或用户读法就从其要求；未知标待定，不编官方发音 |
| 英文缩写 | 明确逐字母、英文单词或中文读法；如MA是字母名还是一个词 |
| 数字 | 年份、号码、数量、序号分别读；手机号不能读成一个大整数 |
| 单位与符号 | 5V、24fps、百分比、范围按语义展开，保量值和单位 |
| 否定、比较、条件 | 重音不能把“可能”“在……条件下”弱化到改变主张 |

例如原文“MA支持24fps输出。”若已定读法是“字母M、字母A，二十四帧每秒”，记录展开及映射；字幕仍保原文。没有读法展开授权时，优先用真实支持的发音字段/字典；不支持又影响必说内容，报告未解决。

不要把“读作……”“轻声”“停半秒”拼进要朗读的字符串。SSML只在当前接口明确支持时用，保存实际标签与合法字段；普通文本接口收到`<break>`可能直接读出来。拼音、连字符和标点能否控制发音也要看实际输出，不能当保证。

术语提示只用于请求发音。豆包返回文字与时戳用于服务一致性和边界检查，逐字发音仍需实际核听。

## 三、用表达目的安排重音、停顿和速度

每句先写“听众此刻需要听懂什么”，再给短而不冲突的方向：

1. 声线基调：清楚、克制、自然解释，或任务明确要求的风格。
2. 本句重心：只标真正改变意思或承接画面的少数词。
3. 意群：主语与关键动作连起来，条件和结果有自然分界。
4. 停顿：换概念、对照、揭示结果处停，不在每个逗号等长机械停。
5. 句尾：收束、疑问或引出下一句；避免每句都像广告宣告。

### 自然广告声线怎样选

先描述人与听众的关系，例如“像同事在出门前提醒一句”，再从当前官方声线表选择可用的中文内置voice，男女均可；知识解说、生活提醒、少年叙事与产品介绍可以选不同声线。优先清晰、有自然轻重与句尾变化、符合情境的声音；不要仅按男女或“磁性”标签决定。允许自主选授权内置voice，不让用户逐项挑参数。教材中的名字和voice_id只作示例，不形成封闭菜单。

表达按内容变化：问题句带轻微疑问，操作句紧接，感受句稍松，CTA清楚落下。重音落在用途或行动词，不每个商品名都用力。保自然意群与少量停顿，避免等长停顿、字字播报、统一上扬、夸张呻吟和刻意模拟真人瑕疵。

有当前工具可用试听/历史授权声音证据时，按实际支持确认合适声线；没有则先按定义选，首次真实合成后依据实际核听/音频理解记录清晰度、意群、重音、句尾与自然表达。服务返回文字一致不能证明发音与自然度。无音频理解/核听证据时将delivery_check记pending，不称“已拟人化”。

完整广告必须消费当前实际逐字旁白，不能因无voice默认值、没有人物对白或TTS暂不可用而交静音占位。接口问题交明确阻塞，保准备稿；不能擅自删除句或改供应商绕过。

高节奏来自少废词、短起势、清晰重心和快承接。快速并不要求吞尾音，也不把一段塞满语音。可以让普通连接词稍快、关键术语与对照结果稍放缓，利用意群、停顿和句尾安排节奏，再用服务语速参数调节整体读速；没有逐词控制字段时，将这些方向写入合法context_texts，并以真实输出核听。动作和声音的落点要服务理解；需要看图或看结果时给听众一点空白。

产品解释强调有据的动作/用途，别无依据把声音变成夸张承诺。技术说明先保证术语和条件听清，再加快普通连接词。温和段落不把每个名词都重读，结尾也不统一上扬。

服务支持语速、情绪或instructions时，只映射已声明字段。缺某项不静默丢掉决定成败的方向；说明用文本标点能表达哪些、哪些尚无保证。每次尝试保留同一逐字稿和不变声线，只改变要解决的读法、速度或停顿。

## 四、目标窗是预算，真实声音才是时长

目标窗由 `fps/target_frames` 确定，内部可再给 `speech_window_frames`。解说无需占满整窗：头部承接、尾部结果保持和转场都可能要留余量。

汉字数或每秒字数只能用于准备阶段粗估。合成后以解码后的样本数量、sample_rate、有效声段和尾音为准；容器时长不能精确代表最后一个音节。保留原始前后静段，再决定消费范围。

| 实测情况 | 处理 |
|---|---|
| 声段短于预算 | 按指定位置放置，可留自然空白；不循环一句填满 |
| 超窗主要是头尾空白 | 在不切呼吸/尾音的真实边界裁消费区间，原文件保留 |
| 语音本体超窗 | 先检查句/段单位和停顿；允许范围内改读速再合成 |
| 仍不能清楚容纳 | 给出实测超出量，回传改文本或时间线的具体需求 |
| 句已锁定 | 不删词，不加速到失真，不截尾；不能满足写partial/blocked |

不自动把非锁定句当作可任意删除。改句或延长镜头必须有调用者授权并更新当前文本/计划版本，声音制作不独立改故事。

采样率 `R` 的源区间用半开 `[source_start_sample,source_end_sample)`；时间秒为样本数/R。目标第 `F` 帧开始放置，对应目标时刻 `F/fps`。声段最后一帧可用 `ceil((F/fps + N/R)×fps)`给展示范围，但实际混音以样本时钟为准，不把音频裁到帧边界吞掉尾音。

有损编码的encoder delay、padding和时间戳需按真实解码路径记录。优先保存服务原始返回，再提供无损工作副本；给MP3改名.wav不算转换。重采样后保存新asset_id、实际样本范围与原样本映射，旧索引不能原样套到新采样率。

## 五、当前提供者与实际请求

调用前取得当前真实工具/提供者定义：工具名、字段、必选项、语言/voice、输出格式、长度、速率、是否支持SSML/发音/对齐、异步状态与输出取回方式。可用性来自本会话能力和实际返回，不把Git上的模型、voice列表或默认参数当MA能力。

声线用当前授权的voice。用户已有录音不等于授权克隆；明确请求与工具支持都具备才制作自定义voice。声线来源登记在元数据，凭证由平台安全注入，不进入请求归档和源包。

提交前保存：

- `normalized-request.vNNN.json`：旁白意图、句映射、读法、目标窗与实现选择。
- `provider-schema.vNNN.json`：实际字段来源、版本/快照与哈希。
- `actual-request.vNNN.json`：纯工具参数，不混入task_id、审核状态或内部合同字段。
- `request-map.vNNN.json`：每项要求怎样表达；不支持的关键项不能写已支持。

教材的内部合同与真实提供者请求分开。自带豆包脚本依次执行prepare、preflight、synthesize，使用自带协议字段检查，不现场另写子串检测脚本。HTTP核单POST的req_params.text；WebSocket才核StartSession无text与TaskRequest逐字text。context_texts是合法语气键，不是text正文；按解析后的键和路径检查。实际请求必须通过本次必需文本与绑定检查，回执绑定这些版本/哈希；检查通过不证明已产声或自然度。

已受理请求先查状态与取回音频，不因等待重复付费。环境和真实路径由部署配置解决，不在本技能中添加失败处理、自动重试或兜底分支。

## 六、三个检查分别给证据

### 声音确实产生了

取回文件后检查存在、字节、哈希、解码、流类型、采样率、声道、样本数、时长。保存完整测量日志，非静音只证明信号存在。

底噪阈值和静段最短长度按源素材选择，记录实际值。音量峰值接近0dBFS不自动证明削波；结合连续满幅样本、true peak和实际编码通路判断。轻声、句中停顿与纯净尾部静段不是生成失败；全静音不能交作旁白。

### 逐字内容和读法已核对

先核豆包请求逐字文本、服务返回文字和实际音频指纹，记录服务一致性证据。这个检查可供合成与字幕消费，不能冒称已独立核听逐字发音。

实际核听内容、读法、自然表达时记录真实声音证据，未核听记pending。用户指定数值、否定、条件和术语优先核听；不能拿计划稿填回去当声音观察。真实内容修改需新版本及修改规格，更新受影响依赖。

### 句界可以用于合成和字幕

句界来自豆包服务返回时戳或已授权的实际核听标记，保存单位、文本跨度和原始证据。没有逐词时戳，可用实测句界，不按字数平摊造字界。

每个边界在源样本范围内、顺序正确、与当前文件哈希绑定。对不上可能是读法展开、服务文字跨度或样本时钟变化，不能仅为“过检查”挪边界。

如果只确认句界，字幕只能声称句级对齐。长句需要分屏/分句字幕但缺内部时间证据时，给出待补对齐，不能凭估计宣布逐词同步。

## 七、输入合同

`a2v.narration-request/1`接一个job，或一个job内多个unit。最小完整准备例：

```json
{
  "contract_version": "a2v.narration-request/1", "task_id": "balls_explain",
  "output_dir": "/mnt/session/storage/tasks/balls-voice", "work_dir": null, "plan_path": null,
  "job": {
    "job_id": "voice_balls", "implementation": "doubao_tts2_http", "fps": "60/1",
    "voice": {"voice_id": null, "source_ref": null, "language": "zh-CN", "base_delivery": "清楚自然，不喊"},
    "units": [{
      "unit_id": "u1", "mode": "sentence", "line_ids": ["l1"],
      "submitted_text": "三个小球先聚拢，再各自回到原位。",
      "delivery": "聚拢和各自回到原位是重心；两个意群自然承接，句尾落下",
      "target_frames": {"start": 30, "end": 420},
      "speech_window_frames": {"start": 30, "end": 390}, "placement": "start",
      "output_asset_id": "voice_u1"
    }],
    "lines": [{
      "line_id": "l1", "kind": "narration", "speaker": "解说",
      "display_text": "三个小球先聚拢，再各自回到原位。", "locked": true, "required": true,
      "pronunciation": [], "unit_id": "u1", "submitted_text_range": {"start": 0, "end": 16}
    }]
  },
  "provider_binding": null, "existing_assets": [], "text_review_ref": null
}
```

已绑定视频时间窗时，`fps`为正有理字符串（如`24/1`、`30/1`），帧范围为目标时钟的半开整数区间；payload写出前把内部Fraction/Path转成字符串或null，不能直接序列化None/Fraction对象，也不能用`float('1/2')`解析有理字符串。独立旁白只要求音频、未指定放置时间时，允许fps/target_frames/speech_window_frames=null、placement=unplaced；仍测真实声音和句界，不编视频或时窗。null时钟只适用于不进入帧时钟下游的独立音频；结果要供字幕导出、整片混音等按帧消费时，调用者必须补真实有理fps与放置窗，或明确登记不放置/无字幕路径，不能让下游对null执行Fraction解析。`submitted_text_range`按Unicode码点、半开索引，本例16个码点；段落的每句范围分别给，不按UTF-8字节误数。

`voice_id/source_ref/provider_binding=null`是尚待确定，不能正式提交。用户未指定声线时可以从当前允许的内置voice选合适的一种并记录，无需逐项问用户；不据已有录音自动克隆。`provider_binding`实际含tool_name/schema_ref/schema_sha256/voice_ref/capability_evidence_ref；`existing_assets[]`含asset_id/path/sha256/source_ref/authorization_ref。`placement=start/end/explicit/unplaced`，explicit另给实际目标起点。`mode=sentence/paragraph/existing_audio`；导入模式给真实asset_id和源范围，不构造TTS actual。

## 八、结果与完成条件

输出 `narration-result.vNNN.json`、`narration-notes.vNNN.md`、原始与工作音频、请求/回执/测量/转写/对齐，`current-narration.json`指向唯一当前结果及哈希。只有真实产物才登记path和sha256；预期文件放planned_path。

目录统一：当前试听副本放`output_dir/narration/<job_id>/`，同job说明在该目录为`narration-notes.md`，完整任务并入delivery说明。结果/指针放`source/results/narration/<job_id>/`，原始和版本声音放`source/audio/<job_id>/`，请求/回执放`source/requests/<job_id>/`，核对/对齐/测量放`source/evidence/<job_id>/`。不在根目录铺开这些JSON，不只藏在ZIP；缓存与依赖放work_dir。

下游必须读取当前结果`units[].asset.path`，这是原始服务声音完整解码后的工作WAV；`asset.listening_path`是当前MP4试听副本，`asset.listening_audio_path`是原样WAV试听副本。逐unit按unit_id和line_ids查结果，只消费真实路径，不按目录模板猜路径。MA统一使用`A2V_PYTHON`。

本技能自带`scripts/verify_narration.py --result <synthesize真实返回的result_path> --version v002`，读取当前真实WAV与豆包sentence.words的word/startTime/endTime（秒），核服务文字、逐字请求与实测样本边界。它写新结果与当前指针，不能改旧版。`content_check.status=confirmed`的scope是服务文字一致性，不是独立核听；`audio_listening_status`与`delivery_check`未核听保pending。服务文字与句界合格可供合成。只有用户明确要求核听验收通过时才将其列为必要完成项。

接导演v2时，从本job的tts lines取text/line_id/delivery/active_frames与source.asset_id，job.spec.voice取声线方向，正常化为本文units/lines。v2无production_groups，不能要求旧组字段；active_frames是预算，不是实际音长。只接独立逐字稿时不强制有导演计划。

`current-narration.json`含`contract_version=a2v.current-narration/1`、task_id、result_version、result_path、notes_path、result_sha256、status，引用已写完的同版文件。

| `a2v.narration/1` 字段 | 内容 |
|---|---|
| task_id/result_version/status/example_only | prepared/running/complete/partial/blocked/failed |
| job_id/normalized_job/provider | 完整内部job；provider为null或实际tool/model/voice/schema来源 |
| input_assets[]/requests[]/attempts[] | 真实来源、纯实际请求文件与哈希、任务和错误状态 |
| units[] | unit_id/line_ids/asset/source_samples/target_placement/content_check/alignment |
| checks[]/unresolved[]/errors[] | 每项状态、范围、证据及下一步需要 |
| requirements_state | met/pending/unmet，独立于文件存在 |
| delivery_check | 可选{status,method,evidence_ref,findings}；用户要求自然广告表达时适用，核听证据与内容核对分开 |

`asset`含asset_id/path/planned_path/sha256/bytes/measurements；measurements实际含codec/sample_rate/channels/decoded_samples/duration_s/peak/decode_status/probe_ref。`source_samples`为null或{start,end,sample_rate}。`target_placement`含fps/start_frame/actual_end_s/end_frame，未测end为空；独立未放置音频为null并说明unplaced，不能因此把音频交付判缺视频。

`content_check`含status/expected_lines/observed_text/differences[]/evidence_ref，status=confirmed/pending/mismatch/not_applicable。`alignment`含status/method/evidence_ref/segments[]，segment含line_id/text_range/source_samples/confidence；没有置信度来源用null。

完整未生产结果见 [单句准备结果](examples/balls-voice.json)。这是教材，不是已执行成功回执。

完成必须有：真实可解码豆包声音、提交原文与服务文字一致性、必需句界、可消费时间范围、当前文本与实际请求检查、可用来源清单。只有文件但服务文字或必需句界未核对，写partial及requirements_state=pending；实际逐字发音和自然度核听独立披露。接口不可用或锁定句不能容纳，写具体阻塞；不交静音、提示音或字幕冒充语音。

交付说明用实际说了什么、时长多少、怎样放置和还缺什么收束。本文方法为中文原创重写；Git取材与取舍记录在sources，不需要执行者为读法规则再找外部参考。

## Optional reference experience

Optional: when relevant, consult the notes in `References/Experience/`. These notes do not change the Skill's required workflow or acceptance criteria.
