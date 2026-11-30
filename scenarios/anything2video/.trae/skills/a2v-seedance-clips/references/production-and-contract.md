# 实际生成、请求映射与结果合同

提示词创作完成后，用本合同执行并交可追溯源。独立需求可直接正常化为单job；有计划就读取指定job、生产组、内部beats、引用、声音和使用范围，不重写事件或按镜号擅自拆请求。

当前导演v2不含production_groups：job.segments对应引用shots，动作权威在shots.visual，摄影在camera，固定身份在subjects；取本视频producer的native_dialogue lines，按目标帧减job起点转换局部秒，组成本文local_beats/dialogue。job.references绑定控制需求与真实asset，reference_requirements补职责；assembly.source_use只是计划源用途。/1旧独立请求仍可使用，不把v2 job直接提交工具。

## 1. 输入正常化

输入合同`a2v.video-request/1`含`task_id/output_dir/job`；`plan_path`可为null，`assets`缺省[]，`retry_budget`按调用者授权。目录由调用者传入，遵守当前平台权限，不默认读写未授权位置。

| job字段 | 含义 |
|---|---|
| `job_id/implementation/output_asset_id/intent` | 当前制作单元、明确实现和画面目的 |
| `request_duration_s` | 当前工具实际请求时长，正式提交前须明确 |
| `target_spec` | 目标宽高、比例、fps；不是接口已有字段的证明 |
| `state_in/state_out/form` | 初末态、一镜或内部切镜形式 |
| `local_beats[]` | `beat_id/local_s/event`，单请求内部时序意图 |
| `dialogue[]` | `line_id/speaker/text/local_s/delivery/required` |
| `input_bindings[]` | 真实资产、媒体顺序、职责、作用窗与必需性 |
| `planned_use` | 计划源局部范围、目标范围、fps与映射 |
| `boundary/protected/music` | 边界意图与严格性、保护内容、音乐策略 |

`request_duration_s`、返回源实测时长与计划使用范围分开。用户8秒不自动取30秒；7.5秒若接口只收离散整数，按真实定义选择合规长度和源使用窗，保所有必要事件与句，不剪必说内容。

半开帧范围`[start,end)`需要真实源时基支持。请求60fps目标不表示服务输出60fps，480帧设计计划不填进实测frame_count；摄影源fps/PTS按实际回执保留。

完整8秒取液job、prompt及准备结果在技能根目录`examples/pump-result.json`；同版说明在`examples/pump-result.md`。例子`example_only=true`，未请求、无源、无测量。prompt专项教材中的A例与该job一致。

## 2. 读取当前定义并逐项映射

记录真实工具标识、字段/类型/必选/默认/枚举/限制、引用方式、返回方式、来源与读取时间。只有可读定义时如实保存其来源，不伪造供应商原始schema；历史snapshot只参考。

ratio与duration从本视频工具当前完整允许值选择，不能照抄图像工具允许值，也不能凭构图偏好造4:5等未声明值。时长字段的整数类型、离散值和边界模式的联合约束分别核；明确后台执行时按当前定义提供非空任务说明。将条件要求完整保在当前schema或专项检查记录，不能认为字段描述文字已由JSON结构检查执行。

如果本会话真实定义含run_in_background和task_description，两者均属于纯actual参数的合法字段，不能在封闭schema中遗漏。显式true需要描述、默认省略无需强制描述时，schema用`if.required=["run_in_background"]`加`properties.run_in_background.const=true`，`then.required=["task_description"]`；task_description本身按当前非空要求设置minLength=1。不要把默认true误当显式true，也不要省略后再在实际调用中擅自加字段。当前Session重新读完整定义，历史技术例只教条件表达。

| 计划意图 | 映射工作 |
|---|---|
| 时长与画幅 | 当前声明字段和允许值；近似会改内容时回报 |
| 图/视频/音频 | 用真实URL/handle/上传机制，分别保序号、哈希与窗口 |
| 内部beats/逐字句 | 编入prompt；音频开关只有当前定义存在才使用 |
| 首末/编辑/续写/延长 | 有专用字段用其格式，否则仅表达当前支持的一般引用意图 |
| 输出 | 按真实服务方式指定或接收资产，再取回到授权目录 |
| job/plan/status/checks | 内部元数据保存外层，不发成API参数 |

必需附件要真实进入工具。必要输入缺失时pending；口述、prompt里的路径或附件别名不能代替它。

下面是**假设接口映射教材**：只在当前工具恰好声明这些字段与允许值时适用，并非平台长期schema。

```json
{
  "prompt": "8秒竖屏真人生活场景，浴室镜前。原创成年女性头发已湿，右手握已解锁通用泵瓶，泵嘴朝左，左掌在嘴下；镜旁柔和灯使湿发束、皮肤细纹和棉布可读。0–3秒固定侧前手部近景，右拇指下压一次，液体随后落左掌；右手把瓶底放稳在右侧台面再松开。3–6秒切同侧上身，人物看回镜中，3.2–5.7秒自然轻声逐字说“今天先到这里。”句后留短反应。6–8秒双掌揉开液体，瓶留原处，不再取液。保持同侧方向与湿发状态。保留现场声和原生对白，不配音乐、旁白或画内字幕。",
  "ratio": "9:16",
  "duration": 8,
  "ref_images": [],
  "ref_videos": [],
  "ref_audios": [],
  "output_path": "/mnt/session/storage/tasks/pump-demo/clips/pump.mp4"
}
```

本假设只传画幅和秒数，目标像素/fps未传，内部句窗是prompt意图。源产出前不保证192帧、准时逐字句或真实质感。

能力状态`unknown/schema_declared/request_accepted/output_measured`分别表示未知、定义能表达、受理与源技术测量，不表示画面效果通过。缺接口可交prepared稿并记录执行blocked，不改用未授权供应商客户端绕过当前平台。

## 3. 请求前检查与异步生产

对照当前job、prompt、真实schema、纯实际参数、参考顺序、必需文件与权限完成文本检查，保存证据后提交同一参数。需求指定独立审查产物时完成并绑定它；本技能不调用其他技能。

含参考输入时按本目录[运动职责合同](reference-scope.md)保存同一actual对象的职责检查。动作板/轨迹图/白模role=motion_only，隔离句须真实出现在送模prompt；内部input_bindings元数据不能替代。结果actual_call另登记reference_scope_path及reference_scope_check_path，两个文件保真实hash，供应商arguments不增加这些字段。

保存请求与回执；后台任务保存真实ID。排队、运行和暂未取回不是失败，不重发同job。当前工具有完成通知优先等待，查询遵循其真实接口与任务ID。

成功后取真实媒体，源原件保留；转换/裁切另登记派生、窗口和原因。真实技术错误保完整证据，不添加重试或兜底分支。鉴权、签名凭据不进公开源包。

## 4. 技术、声音和要求分别核实

技术证据包括路径、非零字节、哈希、容器、宽高/旋转、视频/音频起点、时长、fps/time_base、帧数或PTS、声道/采样率。元数据探测不等于完整解码；完整解码给命令、范围和日志。

比较源是否容纳planned_use，记录`duration_delta_s`。不虚构缺帧，也不要求所有服务与请求误差统一≤1帧。

`speech_status`为`not_required/track_missing/silent/content_unverified/text_verified/text_mismatch`。非静音检测只证明声轨活动；原句正确需实际核听/转写、逐字比对与证据引用。未知transcript=null。

人物对白不能靠字幕、静音或TTS口型替代；声音类型改变须更新授权内容。音乐和原生现场声是混音资产，不冒称已分离独立声效。

严格首末帧、相似或接缝要求不由普通引用保证。生成入口的visual_review=not_requested只表示技术范围；本次要求效果观察时用真实媒体和范围独立登记。用户要求但未能验证的严格保证另记unresolved，不能把文件产生写为全部要求已满足，也不凭普通引用承诺边界严格匹配。

## 5. 输出合同

核心为真实片段、`video-result.vNNN.json`、`video-notes.vNNN.md`及`current-video.json`。请求/回执/日志实际产生后保留，不强制造空失败清单。

上述为角色文件名，实际结果/指针位于source/results/video/<job_id>，请求在source/requests/<job_id>，技术和声音证据在source/evidence/<job_id>，当前片段在clips，原始/历史在source/clips。实际output_path使用调用者传入位置。

结果合同`a2v.video/1`：

| 字段 | 形状 |
|---|---|
| `task_id/result_version/status/example_only` | prepared/running/complete/partial/blocked/failed |
| `normalized_job/prompt` | 完整本次job及最终提示词 |
| `actual_call` | null或tool_name/schema_ref/arguments_path/receipt_path/task_id/attachment_bindings |
| `attempts[]` | 实际请求、任务状态、时间和错误证据 |
| `source` | asset_id/path/planned_path/sha256/bytes/measurements/technical_status |
| `planned_use` | 源局部与目标范围、fps、映射依据 |
| `dialogue_evidence[]` | line_id/expected_text/speech_status/transcript/verification_ref |
| `requirements_state` | met/pending/unmet，独立于文件状态 |
| `errors[]/unresolved[]/visual_review` | 具体技术缺项与影响；生成入口visual_review=not_requested、visual_review_ref=null仅为其范围，本次独立观察另绑当前报告 |

`measurements`产出后含真实width/height/fps/time_base/frame_count/duration/video_start/audio_streams/decode_status/probe_ref。未产出path、哈希与测量null；planned_path不是就绪文件。

`current-video.json`保存合同、task_id、result_version、result_path、notes_path、status，指向同版结果。必说文本未确认时人物语音内容保pending、transcript=null；真实源文件技术就绪可供后续合成，不能将请求原句写成核听通过。用户明确要求逐字核听验收通过时，未完成该必需项不能complete；未审视觉属性不宣称通过，严格要求未证时不能写requirements_state=met。

交接说明让消费方知道真实源、使用范围、原声是否确认与剩余要求；只写prompt的任务交prepared提示词，不强制这份完整媒体结果。
