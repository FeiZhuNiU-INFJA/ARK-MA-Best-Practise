# 制作契约

制作计划草稿可省略 `schema_version`，提交时 Studio 自动补为 `"2"`。显式填写的版本须受支持。完整工程交付的 manifest.json 使用已受理计划（沙箱内为 `.studio/plan.json`）中的格式版本。类型和默认策略服从用户。已有素材或纯代码任务可无需生成图片。没有题材白名单或子 Agent 要求。

在工程保存 `runtime.json` 与 `manifest.json`，计划使用 `presentation_version=1`。逐字保留用户的强制要求，事实性陈述核实来源，虚构内容记录假设；按任务填写 `audio.mode`（required、optional 或 silent）。

沿用 canvas、fps、total_frames、brief、shots、assets。首份计划的 revision=1，首次调用的 expected_revision=0。每次被接受的变更递增一次版本，后续传当前 expected_revision。在工程保存 JSON，用 `studio.py submit_production_plan` 传内联 manifest 和 expected_revision。以返回 revision 为准，保留校验器管理的内部字段。生成任务的实际调用和结果随工程记录。

## 首份计划的字段和帧号

顶层分别写 `canvas: {width, height}`、`fps`、`total_frames`；帧率和总帧数在顶层。`brief` 的 `original_request`、`task_type`、`subject`、`audience`、`objective`、`mandatory_requirements`、`verified_claims` 写在同一个对象里。`mandatory_requirements` 是原始明确要求组成的非空字符串数组。`verified_claims` 是 `[{text,source}]`，没有实际宣称时用空数组。普通镜头用如下结构，`base.producer` 根据实际路线填写。

```json
{
  "id": "shot-01", "start_frame": 0, "end_frame": 120, "entity_ids": [],
  "base": {"producer": "code"}, "route_reason": "按原始数据逐帧推进",
  "action": "标记从起点沿路径移动到终点",
  "duration_reason": "留出观察完整运动的时间", "cut_motivation": "抵达后进入下一段",
  "visual_contract": {
    "entry_state": "标记位于起点", "action_phases": ["启动", "移动", "抵达"],
    "exit_state": "标记在终点停留", "camera_intent": "固定构图，完整保留路径",
    "critical_visibility": []
  }
}
```

把观看意图写进已有字段。例如无对白的售票窗短片，brief.objective 可以写“让观众先以为她在等人，放票后才发现窗内无人”。关键镜头的 purpose 写“纸票触盘后才露出空椅，让停顿成为回应”；cut_motivation 据此决定何时切进去。有锁画或局部修订时，围绕允许改动的段落填写。选样片见[镜头选型](routes.md#为尚未确定的制作决定选试片)。

首个镜头从 0 开始，后一个镜头的 `start_frame` 等于前一个的 `end_frame`，最后一个 `end_frame` 等于顶层 `total_frames`。按 `fps` 把秒数计算成整数帧，提交前检查首尾和逐个镜头的字段。旁白、字幕和渲染入口按[传播契约](narration-frontend.md#传播契约)登记。

发布前用 `python3 "$SKILL_DIR/scripts/contract.py" --plan plan.json` 本地检查。通过后用 `studio.py submit_production_plan` 核对版本、实际文件和方案。

## 调用工具前核对参数

- `studio.py` 的 basename 是工程或会话上传目录中的实际文件名。sha256 必须对相同的文件计算。素材、收据和预检均使用实际哈希。示例见 [沙箱制作命令](sandbox-production.md)。
- `submit_production_plan.expected_revision` 首次填 0，后续填最近一次成功返回的版本，计划内的 `revision` 加 1。需要版本字段的沙箱命令（如 Seed3D 提交和剪辑提交）的 `expected_revision` 直接使用当前已接受的版本。网页渲染路线在首次提交计划前就需要实际预检证据，命令见[前端预检](narration-frontend.md#前端渲染)。
- 生图使用 MA 内置 GenImage，生视频使用 GenVideo。输出路径必须匹配计划中唯一的生成任务。实际附上已审核的身份和关键帧，视频 duration 必须等于计划中的原始 duration_seconds。
- Read、Write、Edit、Glob、Grep 使用沙箱路径。Bash 执行生成、校验和发布。前一步成功后再计算哈希、提交计划或启动下游任务。

## 实体与参考

```json
{
  "entities": [{"id":"subject","kind":"object","identity_version":"1",
    "locked_features":[{"id":"controls","description":"两个黑色圆形控制件",
      "evidence_asset_id":"master"}]}],
  "reference_bindings":[{"entity_id":"subject","asset_id":"master",
    "controls":["identity"],"forbids":["motion","camera"]}],
  "identity_asset_ids":["master"],
  "assets":[{"id":"master","kind":"image","path":"assets/master.png",
    "status":"accepted","sha256":"实际的 64 位十六进制 SHA","published_basename":"master.png"}]
}
```

实体可为角色、物体、地点或图形。无持续主体时用 entities=[]、reference_bindings=[] 和 identity_asset_ids=[]。每个控制维度一个权威，动作和镜头参考须明确禁止迁移其身份。锁定特征需要真实登记的证据图，只描述观察到的部分。先登记计划关键帧，生成后写实际哈希。运行时计划可使用绝对路径，离线工程的 manifest/edit 必须使用相对路径。identity_asset_ids 与身份绑定一致。

原创的二维图形或手工三维场景如果没有外部身份参考，可以登记实体并让 `locked_features`、`reference_bindings` 和 `identity_asset_ids` 各自为空。用于建模或渲染的脚本写在渲染入口和素材资产中。镜头的 `critical_visibility` 引用有真实证据图的 `实体ID:特征ID`；没有这类锁定特征时，把几何与动作观察点写入 `action_phases`。

`submit_asset_review` 写 accepted=true、identity_asset_ids、inspected_paths、observations 及 feature_checks:[{feature_id,status:"consistent",evidence}]。查看每项锁定特征证据，并在工程保留真实图，供脚本检查 SHA 和解码。关键帧另有 keyframe_checks:[{asset_id,sha256,passed:true,evidence}]。同路径内容变更后重审。字段检查与实际看图、看视频的观察各有证据。

## 镜头与生成

每镜头含 entity_ids、duration_reason、cut_motivation、可选 depends_on（无环）和 visual_contract。

```json
{"entry_state":"手指在左侧控制件上方",
 "action_phases":["接近","接触并按下","松开"],
 "exit_state":"手指移开，控制件复位",
 "camera_intent":"展现接触和金属质感",
 "interaction":true,"contact_target":"左控制件",
 "critical_visibility":[{"feature_id":"subject:controls",
   "phases":["entry","contact","exit"]}]}
```

镜头数量和时长由要求和内容决定。允许有意的静止、揭示或图解。涉及交互时要求关键接触和几何在声明阶段可见，遮挡的关键特征留作待核实。

generation_jobs 含 entity_ids、shot_ids、output_paths。视频另有 keyframe_asset_ids（空时解释理由）及原始 duration_seconds。把权威图像放入 Seed 请求的实际引用。需要实际附上已审核关键帧，多实体传入各自相关图。parent_asset_ids 须 accepted 且有 observed_endpoint。工具支持自动时长时用 duration_seconds=-1，采用前测实际长度。Mesh 任务用 kind=mesh、恰好一个已审核的 keyframe_asset_ids和计划 ZIP 路径。衍生素材用 source_asset_ids 链接实际网格、纹理和收据。

每个代码画面（含混合镜头中的代码图层）在编码前关联已审核的 GenImage 或 Seed3D 参考。新制参考在 `generation_jobs` 中登记 `kind=image` 或 `kind=mesh`，用 `shot_ids` 覆盖采用它的镜头。复用已有生成参考时登记资产、来源与对应镜头，无需重复提交生成任务。浏览器、Remotion、Manim 和 Blender 的本地渲染本身不占生成任务；由代码渲染的底层填 `base.producer="code"`，后端填 `html_browser`（含 Three.js、Lottie Web、Motion Canvas）、`remotion`、`manim` 或 `blender`。混合工程的主后端不同，给代码镜头的 `base.backend` 填实际渲染后端。

豆包独立音频任务用 kind=audio，候选路径和任务关联镜头在 generation_jobs 登记。采用音频登记 source=doubao_audio、audio_receipt_asset_id 和实际 SHA，并按生成角色放入 audio_tracks。精确 TTS 可在锁定镜头时长前合成，记录讲稿、字幕和语音收据。

## 采用候选并提交剪辑

采用生成候选、跨参考素材剪辑或交付完整工程时，每镜头选择一个 candidates 项。默认只交付成片，且画面来自一个连续的确定性本地渲染源、没有候选或外部身份参考时，保留实际时间线和渲染日志，最终按[成片快速验收](rendering.md)抽样检查。

```json
{"id":"take-1","asset_id":"source-1",
 "usable_range":{"start_seconds":0.2,"end_seconds":4.8},
 "review":{"accepted":true,"reviewed_sha256":"实际素材 SHA",
   "observations":["实际观察到的变化"],
   "feature_checks":[{"feature_id":"subject:controls","phase":"contact",
     "status":"consistent","time_seconds":1.3,"evidence":"手指接触正确控制件"}]}}
```

令 selected_candidate_id 指向目标候选，base.asset_id 指向该候选的同一素材。登记 id/path/kind/SHA 和实际来源。身份关键的视频和参考图就绪后，用沙箱命令调用 `review_reference`，传 basename、sha256、entity_ids、reference_asset_ids。以真实数据比对，采样应覆盖整段。看不清保持不确定；按实际帧判断差异。

需要剪辑回执时，edit.json 每镜头只有一个 segment，含 shot_id、asset_id/path/sha256、source_start、playback_rate、frames。实际使用在审核的 usable_range 内，关键证据的时间在采用区间和阶段内。freeze_tail_frames 显式停格。发布 edit.json 后用 basename、SHA 和 expected_revision 进行 `commit_edit`，记下 {revision,edit_sha256}。计划变更后重新提交。哈希按工具返回的键排序 JSON。控制器检查实际审核和版本，离线核验检查引用、区间、哈希、包和实际 edit。

真实合成、测量并审核音画。请求完整工程时，打包采用素材、参考、音频、字体、脚本、manifest/edit/审核和重放说明。使用 audio_tracks 时随包提供 audio_mix.py。缺强制证据时标 partial，保存真实评分与不确定性。
