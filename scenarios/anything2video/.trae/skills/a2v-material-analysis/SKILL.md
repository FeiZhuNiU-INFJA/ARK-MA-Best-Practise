---
name: a2v-material-analysis
description: 盘点并理解用户视频、图片、音频或文本，记录真实覆盖、源时码、镜头事件、声音文字和证据缺口。用于整片理解、节奏拆解、动作检索与细节取证；不编剧情、不生成参考、不审生成效果。
---

# 先说明看了哪里，再说明发生了什么

涉及动作跟随的技术输入时记录实际源hash、fps/PTS、连续源segment、可定位对象/点与覆盖范围；用户素材观察可帮助选择初始点，但不能把计划箭头或图片中心当实测轨迹。对当前新生成视频只消费技术帧/轨迹测量，不借此启用画面或效果审查；完整生成后语义归属仍记未核。

目录合同：`output_dir`由调用者传入已授权的内部制作根绝对路径，分析说明、抽帧、输入副本、证据和记录均保这里供制作读取。完整视频默认可见outputs为剧本、导演表和final.mp4；单步只有用户明确要求额外可见分析文件时才按其范围发布。不自行解析环境变量、列目录或搜索任务位置。

按问题选择证据路径：文件清单只需盘点，声音问题需核听，整片内容需跨全源观察，节奏替换需定位动作与反馈。先保存源元数据与实际覆盖，再从概览定位信息变化区，补关键证据，最后把观察、测量、推断和未知分开交付。

这份记录回答素材里真实可确认的内容。自然问题加真实文件即可独立使用，无需其他技能或完整制作计划。不要补故事、品类用途、广告主张或制作路线，也不评价生成素材的表演、美感或身份相似。分析结果不是复用授权；用户源素材的范围由调用者指定。

## 按问题读取自己的教材

- 需要整片理解、节奏复刻、人物/道具追踪或不确定时码时，读[深度观察方法](references/deep-observation.md)，按“概览定位→关键窗口→事件与状态→证据范围”工作。
- 单纯盘点按正文完成；完整输出、源定位和命令形状仍在本文。教材不能替代真实媒体观察。

## 一、不同问题用不同分析深度

| 问题 / `mode` | 实际做法 | 不应多做或误称的内容 |
|---|---|---|
| `inventory` 有哪些文件 | 路径、大小、哈希、类型与必要元数据，区分可访问/可探测/可解码 | 不为文件列表做声音核听或“整片理解” |
| `overview` 整片讲了什么 | 首尾与跨全源概览，切点候选与声音段帮助定位，再补信息变化区 | 台词摘要不能代表整片视觉，几张截图不能证明全片无遗漏 |
| `rhythm` 保留节奏换人物/背景 | 确认剪辑点，逐事件找起势、接触、反馈峰值、结束及停顿；保存方向和对象状态 | 平均镜长不能还原动作节奏，不改原片时长 |
| `search` 找动作或某句话 | 在问题相关范围先定位，再密看或核听命中段与上下文 | 无命中只能说明已检查范围未见；语音问题不顺带猜画面 |
| `detail` 小字、细结构、帧边界 | 原始清晰帧与局部裁切，切点前后相邻帧，必要时连续解码窄窗口 | 不靠瓶型补品牌，不把推算时码当实际抽中帧 |

`mode`可以由自然问题归一化；不是让用户先造请求文件。只给一张图时用图像观察，不虚构`shots`和音轨。没有媒体而只有文字，保存用户文本与适用范围，媒体数组为空；文件存在但打不开时写失败，不能说“无素材”。

调用者已给输入清单或平台已给附件准确路径时直接消费，不读取环境报告获取素材，不猜上传子目录。纯文字需求按文字输入处理，媒体数组为空；只有明确有附件却没有可定位路径时才盘点授权上传目录一次，不检查假设存在的`.user`目录。后续附件按平台给出的准确路径读取。

### 把指定参考交给对应的制作任务

本轮要求采用参考素材时，在现有分析记录按真实 `file_id` 区分可访问、已读取（标实际画面／页段与观察）、待下游确认采用、已采用或未采用。对每项已读取的证据注明用户指定用途，并给需要它的镜头、章节或决策；只有下游能给实际采用位置才确认已采用。挂载、读到路径或探测成功均不能当作已读取内容。

同一素材有云文档链接和实际挂载副本时，按用户指定范围核对可读版本，记录此次实际读取的来源及覆盖，不因链接失败忽略已授权且可读的副本。后续只换某项参考时更新受影响映射；保留其他仍有效来源和上一版证据。打不开或覆盖不全，指出具体受影响用途；采用替代素材时明确来源，不把替代物当用户原件。

## 二、先辨认源，不急着描述内容

给每个文件稳定`file_id`，保存真实路径、字节数和SHA-256。同名不同哈希是不同源。记录本次工具与实际参数，不从旧配置推断当前工具可用。

必要预查包括：

- 容器时长与各流时长，视频流/音频流起点，音轨索引与语言；多音轨先确定分析哪条。
- 分辨率、旋转元数据及实际显示方向，SAR/DAR；截图尺寸不一定等于显示尺寸。
- 平均/标称帧率、time_base、真实PTS间隔及CFR/VFR状态。不能只看`avg_frame_rate`认定CFR。
- HDR/色彩空间影响显示，解码和观看采用了什么转换；不能凭未经说明的显示色彩判断原素材色调。
- 音频采样率、声道和轨道。存在音轨不表示其中有人说话。

文件存在、ffprobe成功、局部解码成功、全源连续解码是四种不同证据。`decode_status`写`not_checked/partial/ok/failed`，`ok`需明确检查范围；ffprobe成功不能写全解码ok。缺值为null，不能用0秒、0帧或“无声”填未知。

缺工具时先确认当前任务的真实可用接口。无法核听仍可继续视觉，无法看图仍可给元数据和具体缺项；不反复猜安装命令，也不把失败当观察。所有正式分析与环境验证在调用方指定的MA环境完成。

## 三、把覆盖作为结论的一部分

先建覆盖记录，再做语义总结。`requested_ranges`是要求范围，`visual_inspected`是实际看过的采样或连续窗口，`audio_inspected`是实际核听/转录范围，`uninspected`保存缺口。解码过一帧不等于模型看过该帧。

概览可以先用首尾、均匀跨源样本与切点候选，再放大高活动区、对象变化区、文字出现区或声音变化区。采样预算要随时长和问题调整；固定15张、120张或每5秒一帧不能保证短镜和瞬时动作被覆盖。预算不足只能降低结论范围，不能降低采样后仍称“完整逐镜”。

记录采样实际抽中的`frame_index/pts/time_base/source_seconds`，保留解码后的显示时刻和提取方法。请求`1.25秒`不表示一定抽中1.25秒；有工具把小数秒截整数或按采样编号猜时码，不能直接把它的文件名当证据时码。

“抽样帧未见产品”与“整段没有产品”不是同一结论。后者需要足以覆盖相关事件的连续证据；证据有限时写“所检查帧未见，其他区间未确认”。整片概览可以覆盖全片时间范围而仍是抽样，必须同时说明两件事。

### 剪辑镜头与镜内事件分开

自动场景检测只提供切点候选。闪光、遮挡、快摇和画面剧变可能误检；复核候选前一帧、后一帧及邻近窗口。硬切边界归后镜，前镜末证据必须取边界之前。

同一固定机位从取瓶变成按泵是镜内事件，不自动成为新shot。叠化保存混合开始、结束及边界不确定范围，不强行指定一帧为“准确切点”。黑场和坏帧是可报告区间，不能无声跳过。

镜头区间可覆盖全源，但未检查段必须标`inspection=uninspected`；不要把完整区间表误当全源已观察。复杂转场若需互斥镜区间，说明采用中点或其他归属约定，同时保存真实转场区间。

## 四、写能支持复刻的动作与状态

观察动作时记录：谁、从哪里、往哪边、哪只手、接触什么、出现什么反馈、最后在哪里。遮挡中只记录可见部分，不能从起终帧推断完整路径。

`rhythm`模式特别定位：

1. **起势**：身体或物体开始运动，前面有多长等待。
2. **接触**：手碰按钮、拳碰目标、球触边界的实际窗口。
3. **反馈峰值**：声点、粒子、目标位移、表情改变或数值更新；可与接触有延迟。
4. **结束及保持**：动作是否完成、对象终态、结果停留多长。

这些不是固定四段模板；没有接触的镜内运动可`contact=null`。记录点或短范围与证据，分清清楚时刻和不确定窗口。速度数值只有真实位移/时间测量时才写；主观“快”记录相对特征及依据。

人物可写服装、可见表情、视线和握持手，空间写前中后景、进出画面方向、可见光向；不要猜亲属、动机、演员身份、品牌或摄影设备。画风可写“二维平涂、黑描边”“可见皮肤纹理与湿发反光”，不要倒推模型名称。焦距只能写可见透视特征，精确毫米数未知。

特效写可见发生点、扩散方向、颜色、遮挡关系和消散过程。接触前冒光、接触后出现冲击圈与漂浮粒子是不同事实，不用“酷炫特效”概括。编号、队伍、道具开合、产品正背面保持身份追踪；未拍内部或背面，保持未知。

## 五、声音和文字分别取证

声音问题优先核听实际音轨，记录所用音轨、源零点、说话者是否可辨、语音/音乐/环境声/音效区间；区间可以重叠，不把混合声源强行排成无重叠表。

- `listened`：真实核听的内容。听不清保留`[不清]`或不确定片段。
- `machine_transcript`：机器转写，保留原响应和时段；数字、专名、音乐人声、多人重叠需关注，静音里转出整句可能是幻觉。
- `text_from_subtitle`：字幕文件或画内字幕，证明文本存在，不证明人物真的说了这句。

静音检测是给定阈值与窗口下的测量，不等于绝对无声。仅测到音轨长度、响度或波形，不足以给语义转写。真实证据没有词级时间就不要发明词级时间；不能把转写词“优化”后仍叫逐字原声。

OCR从确实看过的帧或原始分辨率裁切转写。模糊字符写`?`并列`uncertain_spans`，不要结合商品常识补全标签。裁切要保存源帧定位、像素矩形和真实输出路径；过度放大不增加原始证据。

文字既可为字幕，也可为画内标题、标签、参数。单独记录`origin=subtitle_file/in_frame_ocr/manual_read`，不要在音频表里把它当核听语音。

## 六、源定位与必要命令

当前MA的正常抽帧入口是本技能自有的[scripts/extract_frames.py](scripts/extract_frames.py)。使用`A2V_PYTHON`及本文正常参数直接执行，不为首次调用预读入口源码或运行--help；只有本次明确要求开发或修改入口源码时才读取对应脚本。参数`--source`为原件真实路径，`--output-dir`为本次新版本证据目录，抽样方式二选一：`--times 0,1.25,6.5`或`--count 12`。秒数从首个实际显示帧起算，count只是概览预算，不承诺完整观察。入口读取真实解码帧表与time_base，按最近显示帧抽取，不把请求秒数当实测时刻；输出`frame-manifest.json`、概览图、逐帧PNG、源探测与完整日志。

当前MA预装FFmpeg为4.4系列，入口用`-vsync 0`保选中帧的显示顺序，不写该环境不支持的`-fps_mode`。真实PTS和源时码仍来自已解码帧表；输出PNG编号只是资产序号。

每张实际帧使用返回`frames[].path`和`frames[].locator`登记进`evidence[]`。需要哪张图就按manifest中源时间和实际帧索引选其完整path；不得把`6.5`等请求秒数、源片名、evidence_id或旧帧名重新拼成路径。后续若需复制，由manifest的path作为源参数，记录目标实际路径；不得先猜一串未来文件名再cp。概览图必须实际查看才能记visual_inspected，成功抽帧仍为not_inspected。抽帧不处理语音，不安装声音模型。

报告展示秒数以该源显示时间为基准，并保存其零点对应PTS。不同源各自计时，不先串成新片。源CFR帧编号、VFR显示顺序frame_index和PTS不是同一单位：

- CFR定位例：`{"frame_index":30,"pts":45000,"time_base":"1/36000","source_seconds":1.25}`，假设该源24fps且零点PTS=0；需实际数据证明。
- VFR定位例：`{"frame_index":17,"pts":129600,"time_base":"1/90000","source_seconds":1.44}`；下一帧间隔可变化，不能用17除平均fps替代1.44秒。

以下仅为生产环境中工具已确认可用时的操作示例，不是工具可用证明。参数是shell示例，不是平台生成工具请求。真实路径由调用方传入，保存完整输出与错误。

```bash
ffprobe -v error -show_streams -show_format -of json "$SOURCE_PATH"
```

需要真实显示时刻时按选定流读取帧表，保留索引、PTS与time_base：

```bash
ffprobe -v error -select_streams v:0 -show_frames \
  -show_entries frame=best_effort_timestamp,best_effort_timestamp_time,pkt_duration_time \
  -of json "$SOURCE_PATH"
```

连续窄窗口或准确显示顺序帧提取可从头解码后select，避免近似seek被误当准确定位。下例的42来自真实帧表，不从平均fps猜：

```bash
ffmpeg -i "$SOURCE_PATH" -vf "select=eq(n\,42)" -frames:v 1 "$FRAME_PATH"
```

将选定音轨导出供核听时，保存原音轨起点与导出零点映射。`a:0`只是例中的已选轨，不默认代替多音轨判断：

```bash
ffmpeg -i "$SOURCE_PATH" -map 0:a:0 -vn -c:a pcm_s16le "$AUDIO_PATH"
```

音轨导出、抽帧和裁切只产生分析证据，不改用户原媒体。实际派生文件保留，失败日志保留；不用这些步骤生成新剧情或参考画面。

## 七、输入和输出

```json
{
  "contract_version": "a2v.material-request/1",
  "task_id": "material_demo",
  "input_paths": ["/mnt/session/uploads/source.mp4"],
  "output_dir": "/mnt/session/storage/tasks/material-demo",
  "mode": "rhythm",
  "question": "按镜头记录取物、接触、反馈和结束，保留原节奏",
  "ranges": [],
  "audio_tracks": [],
  "focus": ["手部动作", "标签"],
  "sampling_budget": null
}
```

`task_id/output_dir`必选。`input_paths`为真实媒体路径数组，缺省[]；只分析用户文字时可传`text`字符串并令input_paths=[]，不要求媒体。至少有实际文本或一个真实输入路径。`mode/question`至少一个；未给mode按问题归一化。`ranges`缺省`[]`表示请求覆盖全源，不代表实际逐帧检查。范围条目为`{file_id,start_s,end_s}`。`audio_tracks/focus`缺省`[]`，前者在发现多轨后登记选定流；`sampling_budget`缺省null，限制资源时须降低覆盖声明。自然文字+文件路径也可正常化成此形状。

输出独立文件`material-analysis.vNNN.json`、`material-notes.vNNN.md`、`current-material.json`。JSON固定`a2v.material/1`，版本不可覆盖。实际抽帧、裁切、音轨及核听记录登记到`evidence[]`，无需创建空frame_index文件。

当前人读说明写`output_dir/material-notes.md`；机器分析/指针/历史说明放`source/results/material/`，实际抽帧/裁切/音声观察证据放`source/evidence/material/`，授权输入副本放source/inputs。临时帧、缓存和依赖放work_dir。所有真实证据仍独立可回查，不只藏ZIP；文中旧/1路径例不定义新输出根目录。

| 顶层字段 | 类型及关键形状 |
|---|---|
| `contract_version/task_id/material_version/status` | 字符串；运行状态`complete/partial/blocked/not_applicable`，教学样例专用`example_only` |
| `input` | `mode/question/paths[]/requested_ranges[]` |
| `assets[]` | `file_id/path/media_type/bytes/sha256/probe_status/decode_status/metadata` |
| `coverage[]` | `file_id/requested_ranges/visual_inspected/audio_inspected/uninspected/method/limitations` |
| `observations[]` | `observation_id/file_id/type/range/text/evidence_ids/basis/uncertainty`；type为`measured/visual/audio/subtitle/inferred` |
| `shots[]` | `shot_id/file_id/range/inspection/scene/subjects/action/camera/events/boundary/evidence_ids/unknown_ids` |
| `audio_segments[]` | `segment_id/file_id/track/range/kind/text/transcript_source/evidence_ids/uncertain_spans` |
| `text_segments[]` | `text_id/file_id/range/text/origin/rect_px/evidence_ids/uncertain_spans` |
| `evidence[]` | `evidence_id/file_id/kind/path/locator/derivation` |
| `unknowns[]` | `unknown_id/file_id/range/item/reason/needed_evidence` |
| `tools[]` | `name/version/runtime_ref/actual_parameters/output_path/error_path`，无运行不编工具版本 |

`metadata`含`container_duration_s/stream_duration_s/width/height/rotation_deg/avg_frame_rate/r_frame_rate/time_base/first_video_pts/audio_tracks/cfr_vfr/color`，数值未知null。`audio_tracks`项含`stream_index/codec/sample_rate/channels/first_pts/time_base/language`。`probe_status=not_checked/ok/failed`。图片只填适用字段，不造音轨；`media_type=video/image/audio/text`。

`metadata`可补`sar/dar/display_transform`，分别为比例字符串或null、实际显示转换说明。纯文字输入保存在可选`input.text`中，缺省null；不为文字创作媒体观察。`input.requested_ranges`使用`{file_id,start_s,end_s}`，单文件`coverage.requested_ranges`使用`{start_s,end_s}`。`audio_segments.kind`取`speech/music/sfx/environment/silence`，`track`是源流索引，未知null；没有语义转写时`text/transcript_source=null`，不要把未检查记成无语音。

`range`是null或`{start_s,end_s,start_locator,end_locator}`，秒为源显示秒，定位器是null或`{frame_index,pts,time_base,source_seconds}`。半开边界`end_locator`可以表示后镜起点，证据帧必须真实落在本镜范围。静图range=null，位置用`rect_px=[x,y,w,h]`。

`visual_inspected/audio_inspected`均为`{range,method,evidence_ids}`数组，稀疏采样方法写`sparse_frames`，连续核看写`continuous_view`，音频写实际`listened/machine_transcript`等方法；`uninspected`为`{range,channel,reason}`数组。范围总包络不能当连续观察证据。

`events[]`含`event_id/name/onset/contact/feedback_peak/end/direction/end_state/evidence_ids`，各时间点用定位器或null，不确定时用`{earliest_s,latest_s}`窗口。`boundary`含`kind/at_s/uncertain_range/verification`，kind为`start/hard_cut/dissolve/unknown`。`inspection=sampled/continuous/uninspected`。

`basis`说明推断/测量依据，直接观察可null；`uncertainty`是定性说明或null，不编概率。`transcript_source`取第五节真实来源；`uncertain_spans`是`{text,reason}`数组。`derivation`是null或`{source_evidence_id,operation,parameters}`。证据文件真实存在才有path，纯播放器核看可无派生文件但须有源定位和方法。

### 完整教学例：4秒、两镜与一次接触反馈

这是虚拟教材的记录形状，不是本次真实媒体分析。设计为24fps，切点在2秒；大小、哈希、解码状态与工具不假填。运行时不能把这些虚拟观察作为真实证据。

```json
{
  "contract_version": "a2v.material/1",
  "task_id": "material_demo",
  "material_version": "v001",
  "status": "example_only",
  "input": {"mode": "rhythm", "question": "虚拟教材两镜动作记录", "paths": [], "requested_ranges": [{"file_id":"f1","start_s":0,"end_s":4}]},
  "assets": [{
    "file_id": "f1", "path": null, "media_type": "video", "bytes": null, "sha256": null,
    "probe_status": "not_checked", "decode_status": "not_checked",
    "metadata": {"container_duration_s": null, "stream_duration_s": null, "width": null, "height": null, "rotation_deg": null, "avg_frame_rate": null, "r_frame_rate": null, "time_base": null, "first_video_pts": null, "audio_tracks": [], "cfr_vfr": null, "color": null}
  }],
  "coverage": [{
    "file_id": "f1", "requested_ranges": [{"start_s":0,"end_s":4}],
    "visual_inspected": [], "audio_inspected": [], "uninspected": [{"range":{"start_s":0,"end_s":4,"start_locator":null,"end_locator":null},"channel":"all","reason":"教学例，无真实媒体"}],
    "method": "example_only", "limitations": ["下列为虚拟教材描述，非实际核看、核听或探测"]
  }],
  "observations": [
    {"observation_id":"o1","file_id":"f1","type":"visual","range":{"start_s":0,"end_s":2,"start_locator":null,"end_locator":null},"text":"教材第一镜：右手向下压盒盖，卡扣接触后合上","evidence_ids":["e1"],"basis":"虚拟教材设定","uncertainty":null},
    {"observation_id":"o2","file_id":"f1","type":"visual","range":{"start_s":2,"end_s":4,"start_locator":null,"end_locator":null},"text":"教材第二镜：盒子侧面标签被手遮挡，文字不可辨","evidence_ids":["e2"],"basis":"虚拟教材设定","uncertainty":"不能确认品牌与型号"}
  ],
  "shots": [
    {
      "shot_id":"s1","file_id":"f1","range":{"start_s":0,"end_s":2,"start_locator":null,"end_locator":null},"inspection":"uninspected",
      "scene":"教材浅色台面","subjects":["右手","盒子"],"action":"右手从盒盖上方落下，卡扣接触后盒盖闭合","camera":"教材固定俯视，非实测焦距",
      "events":[{
        "event_id":"ev1","name":"压盖闭合",
        "onset":{"frame_index":24,"pts":null,"time_base":null,"source_seconds":1},
        "contact":{"frame_index":30,"pts":null,"time_base":null,"source_seconds":1.25},
        "feedback_peak":{"frame_index":32,"pts":null,"time_base":null,"source_seconds":1.333333},
        "end":{"frame_index":36,"pts":null,"time_base":null,"source_seconds":1.5},
        "direction":"向下","end_state":"盒盖闭合，右手仍接触盒盖","evidence_ids":["e1"]
      }],
      "boundary":{"kind":"start","at_s":0,"uncertain_range":null,"verification":"教学设定，未实查"},
      "evidence_ids":["e1"],"unknown_ids":[]
    },
    {
      "shot_id":"s2","file_id":"f1","range":{"start_s":2,"end_s":4,"start_locator":null,"end_locator":null},"inspection":"uninspected",
      "scene":"同一台面侧面","subjects":["右手","闭合盒子"],"action":"右手遮住部分标签，盒盖保持闭合","camera":"教材固定侧面",
      "events":[],"boundary":{"kind":"hard_cut","at_s":2,"uncertain_range":null,"verification":"教学设定；实际需核查第47与48帧"},
      "evidence_ids":["e2"],"unknown_ids":["u1"]
    }
  ],
  "audio_segments": [],
  "text_segments": [{"text_id":"t1","file_id":"f1","range":{"start_s":2,"end_s":4,"start_locator":null,"end_locator":null},"text":"?","origin":"manual_read","rect_px":null,"evidence_ids":["e2"],"uncertain_spans":[{"text":"标签全段","reason":"教材设定遮挡；未识读真实媒体"}]}],
  "evidence": [
    {"evidence_id":"e1","file_id":"f1","kind":"example_description","path":null,"locator":{"frame_index":32,"pts":null,"time_base":null,"source_seconds":1.333333},"derivation":null},
    {"evidence_id":"e2","file_id":"f1","kind":"example_description","path":null,"locator":{"frame_index":60,"pts":null,"time_base":null,"source_seconds":2.5},"derivation":null}
  ],
  "unknowns": [{"unknown_id":"u1","file_id":"f1","range":{"start_s":2,"end_s":4,"start_locator":null,"end_locator":null},"item":"品牌与标签文字","reason":"手部遮挡，教材未提供其他视角","needed_evidence":"无遮挡清晰标签帧或真实产品资料"}],
  "tools": []
}
```

| 教材源区间 | 可见事件及节奏定位 | 声音/文字 | 证据与限制 |
|---|---|---|---|
| S1 [0,2) | 1.00起势、1.25接触、1.333反馈峰值、1.50结束；盒盖闭合，右手仍接触 | 无真实音轨记录 | 虚拟描述e1；没有真实帧文件或解码证据 |
| S2 [2,4) | 2秒切侧面，保持闭合，标签被手遮挡 | 标签`?`，品牌型号未知 | 虚拟描述e2；实际切点需查看前47/后48帧 |

运行记录的`evidence.kind`用`frame/crop/audio/transcript/probe/source_view`，上例`example_description`只能存在于教材。实际提取失败不得写`example_only`规避失败状态。

单张产品照片的完整形状见`examples/product-photo.json`：没有镜头、没有音轨、不推断内部与背面；关键是把可见正面与未展示面分开。

`current-material.json`在真实输出写完后保存：

```json
{
  "contract_version": "a2v.current-material/1",
  "task_id": "material_demo",
  "material_version": "v001",
  "analysis_path": "/mnt/session/storage/tasks/material-demo/source/results/material/material-analysis.v001.json",
  "notes_path": "/mnt/session/storage/tasks/material-demo/material-notes.md",
  "upstream_refs": [{"file_id":"f1","path":"/mnt/session/uploads/source.mp4","sha256":null}]
}
```

上述null仅示意未提供真实文件；运行中引用成功读取的原媒体应写实际哈希。可读记录开头给一句能支持的结论和覆盖限制，再列素材与拆解表，证据定位与JSON一致。

## 完成前核对证据范围

按文件核对要求范围、实际核看/核听、未检查区间和每条结论。检查硬切前后归属、源零点和音轨偏移、OCR与声音证据来源、对象身份、未知项是否被常识补全。失败文件继续登记，独立可分析文件继续处理；`partial`应指出哪种问题尚不能回答。

只有本次问题在声明范围和粒度内得到有证据支持的回答才能`complete`。稀疏概览可以完成概览任务，不能据此完成逐帧检索。完成表示分析文本可回查，不表示复用授权、制作路线或生成效果已通过。

## Optional reference experience

Optional: when relevant, consult the notes in `References/Experience/`. These notes do not change the Skill's required workflow or acceptance criteria.
