# 单份设计草稿与确定性计划发布

有剧本的发布入口只接受`--draft`、`--script`、`--script-version`、`--plan-version`、`--output-dir`、`--delivery-dir`与可选`--derive-timing`。前六项均须给值。下面的完整命令是实际调用合同；task_id、compiled-input和evidence-dir由JSON/入口负责，不能转成同名CLI选项：

```bash
"$A2V_PYTHON" /mnt/skills/a2v-direction-plan/scripts/publish_plan.py \
  --draft <实际完整草稿JSON> --script <实际当前script.md> \
  --script-version v001 --plan-version v001 \
  --output-dir <实际内部任务根> --delivery-dir /mnt/session/outputs \
  --derive-timing
```

输入、内部根和可见根均消费调用者已给的绝对路径，不解析环境变量或搜索目录。当前字段合同就是草稿依据；需要完整结构实例时直接读本技能`examples/bag-ad.json`，按本次内容改写。普通制作不列examples/fixtures目录，也不读取回归fixture找模板。

新完整视频先对每个镜头核实际图层开始和结束的位置。没有层覆盖的每一段，在草稿 `overlay_design` 中写本镜帧窗、`decision:"none"`、`layer_ids:[]` 和具体 `reason`。例如“此处先让观众看清钥匙从掌心转到指尖，提示线会盖住接触点”。同镜后半段用了层也须解释前半段留白；发布失败会指出尚未解释的镜头和帧窗。详见[叠层规划](overlay-planning.md)。

正式输出仍是`a2v.director/2`。制作设计先写一份`a2v.director-draft/2` JSON，不临时编写`build_plan.py`，也不重复手写生产者、依赖、参考消费清单、当前指针或导演表。有实际剧本时使用自带`scripts/publish_plan.py`显式准备剧本快照与计划版本，再由同技能`scripts/compile_plan.py`从资产输入输出及实际参考绑定生成关系；这是正常发布步骤，没有重试、别名猜测或失败恢复。旧`director-draft/1`保留为历史，不作当前生产输入。

直接使用当前文件写入工具保存JSON正文，逐个声明shots、jobs、subjects、assets与其命名字段；不先写Python/Bash构造器再执行生成草稿。临时构造函数会增加一份与JSON合同无关的调用签名：例如视频条目漏传identity时，声音、参考和动作保护位置全部错位，直到执行才报参数缺项。JSON中这些规格各有明确键；导演创作只需填写本次设计，发布入口承担已有的正常序列化、关系生成和合同检查。

创作输入可以保存在调用者work_dir，或输出中的`source/projects/plan/director-draft.vNNN.json`。它是只读消费的当前创作稿；发布器不把该输入当作已发布版本。显式绑定后保`director-input`原字节、`director-prepared`版本绑定及`director-compiled-input`实际编译输入；这三项与正式计划、证据仍须是新的版本位置。输入与编译输入使用不同文件名，不覆盖草稿，也不放宽已有正式版本保护。

第一次给外部媒体job设计ratio或request_duration_s前，读取并保存当前相应工具的真实完整允许值与限制。构图比例只能在该工具允许范围内选择；图像与视频分别核，不将常见4:5画幅或另一工具枚举当本工具能力。job.capability指向实际当前定义证据，环境报告没有图像/视频工具schema时不能用它证明这些字段。正式发布入口只检查导演内部合同，不代替外呼前的真实请求参数检查。

各视频job在spec分别写统一人物规格、原生声音方向、附图职责/顺序和保护动作，不能把这些内容放入位置参数元组或`vjob(*args)`调用。字段名称按本次实现及正常化合同选择，不增加第二套声音权威。已有JSON示例是直接可读设计资料，不需要转成Python的shot/job构造器。正常执行顺序为：写完整草稿JSON、读取当前JSON与源文、执行自带发布CLI、消费实际返回的正式计划和证据。

这里的“读取当前JSON”是第一次发布前用Read重新读取实际保存的完整文件，不能拿Write的成功回执或记忆中的生成文本代替。JSON对象用`{}`，数组用`[]`；同一嵌套层的闭括号必须与开括号同类。`audio_plan.music`是对象，`audio_plan.lines/sfx`是数组，句子与声点里的`source`是对象；没有音乐时`music.source`与`active_frames`为null，不能把整个music变成数组。字符串里的双引号、换行与反斜线使用JSON转义，源码不含注释、行号、省略号或尾逗号。实际回读源码的准备步骤不证明导演语义、运行发布或媒体已经完成。

帧窗口的JSON类型始终是`{"start":整数,"end":整数}`，不是两个数的数组。镜头frames、job.timeline_frames、segment.local_frames、图层source_local_frames/target_frames及protected_regions[].frames遵守同一结构。文字中的`[2100,2400)`仅表示区间，实际保存为`{"start":2100,"end":2400}`。保护区必须区分时间对象与坐标数组，例如：

```json
{
  "protected_regions": [
    {
      "rect_px": [240, 900, 1680, 1070],
      "frames": {"start": 2100, "end": 2400}
    }
  ]
}
```

这段是1920×1080、2400帧成片中的全局保护需求结构，不是完整计划。正式编译只验证并投影合法对象，不把数组转换成帧对象。所属图层如果在第2100帧开始，生产规格中相同保护需求的局部frames为`{"start":0,"end":300}`；坐标不随时钟转换改变。

参考控制项按当前schema写类型，不能仅看字段语义推成自然语言段落。`subject_ids/shot_ids/provides/does_not_provide/asset_ids/consumer_job_ids`都是字符串数组，只有一个值也保数组。下面仅是一个未执行的结构片段；ID要替换为本次真实设计中的声明，不能直接拿它发布整份计划：

```json
{
  "requirement_id": "req_marker_motion",
  "role": "motion",
  "subject_ids": ["marker_left", "marker_right"],
  "shot_ids": ["shot_alignment"],
  "provides": ["两个标记的起点与终点坐标", "各标记移动和停稳的局部帧窗"],
  "does_not_provide": ["真实人物运动", "物理模拟或已生成的媒体"],
  "resolution": "deterministic_spec",
  "asset_ids": [],
  "consumer_job_ids": ["render_markers"],
  "reason": "代码坐标与帧函数直接控制本次二维关系"
}
```

这里的provides/does_not_provide是说明字符串的数组，不是一个说明字符串，也不是键值对象。reference方式的资产、消费者及镜头列表由真实job.references派生；text_spec/deterministic_spec仍按上面类型填写实际控制范围。不改schema、不在入口把错误类型转换成数组。

无音乐对象的合法语法片段如下；这里只演示music字段，不是完整可发布草稿：

```json
{
  "music": {
    "mode": "none",
    "source": null,
    "active_frames": null,
    "notes": "无音乐；旁白与现场声按真实时间线组织"
  }
}
```

草稿与正式v2的镜头、内容、job.spec、参考控制、声音与色彩设计相同。正常publish显式`--derive-timing`还承担局部segment和planned主片计划用途的确定性计算。以下派生字段不是重复设计输入：

| 位置 | 草稿填写 | 发布入口生成 |
|---|---|---|
| contract_version | `a2v.director-draft/2` | `a2v.director/2` |
| example_only | 正常生产可省略；教学实例显式true | publish_plan正式入口缺省绑定false；显式true仍拒绝发布，正式计划必含布尔字段 |
| planned资产 | asset_id/kind/source=planned/planned_path | path与known_duration_s始终null、producer_job_id取唯一job.outputs |
| existing资产 | 正式v2真实路径与测量字段 | producer_job_id=null |
| jobs | 正式v2内容字段与job.spec；依赖职责只在inputs及references绑定 | depends_on从当前输入资产的producer生成DAG；实现扩展统一保在spec |
| jobs.segments | --derive-timing时只给shot_id，不手算local_frames；shot/job目标窗照设计填写 | 所有带时间窗和镜头引用的job均由shot/job交集减job起点得到local_frames；primary须完整包含镜头，图层、声音与合成等job只取实际交集；没有镜头用途时segments为空 |
| assembly.visual_items.source_use | planned主片在--derive-timing时可省；实际源或明确变速按真实设计填写 | planned主片统一目标CFR计划坐标，clock=planned_timeline；原始值及派生值保timing-derivation，不冒充实测源 |
| resolution=reference控制项 | job.references逐项绑定已声明asset_id、requirement_id及本次role用途；不维护平行资产/消费清单 | asset_ids与consumer_job_ids从这些实际绑定生成，shot_ids从这些job.segments生成 |
| text_spec/deterministic_spec控制项 | 保shot_ids和consumer_job_ids，写明文字或代码规格的执行者 | 保原设计；它们没有资产参考绑定 |
| visual_design.looks | 同场景共享色值；按需色卡有实际inputs/references，无实体图则palette_asset_id=null | 有色卡从实际输入生成消费者；无色卡从shots.look_id和job.spec.look_id生成直接使用方 |
| audio_plan中的source | kind/asset_id/source_range | producer_job_id从资产生成 |

上述派生字段按其明确模式可以省略；草稿携带的重复值保原输入，入口在同一遍编译中按当前绑定或显式时钟派生规则生成。它们不能声明隐藏依赖、扩大参考覆盖或把planned资产写成真实就绪。未声明输入、无参考消费者、重复生产者、环、主镜头重叠、job未包含所用镜头等设计错误仍拒绝。计划音长放在job.request_duration_s或有效目标帧；planned资产没有实测音长，不给对象复制别名。

### job结构与实现扩展

正式job结构只含`job_id/kind/method/implementation/reason/unit_reason/inputs/outputs/depends_on/timeline_frames/segments/request_duration_s/capability/references/spec`。编译从当前正式schema读取这些字段；必需字段、类型、枚举和关系仍完整校验。

本次实现需要的补充设计放`job.spec`。草稿job外层若有合同以外的实现扩展，入口在同一次编译中将其原值归入`spec`，原始草稿逐字保留；正式job外层不泄漏扩展键。例如草稿job的`audio_source="tts"`发布为`job.spec.audio_source="tts"`，唯一声音绑定仍是`audio_plan.lines[].source`，不凭这一提示创造、替换或静音声源。外层扩展与已有spec同名同值只保一份，异值直接拒绝；不优先任选一个。

这不是别名转换或未知字段吞掉：拼错`method`等必需结构字段仍因缺项拒绝，正式schema没有放宽，设计值不被删除或改写。只在草稿job层定义这一个实现扩展区；其他对象仍按当前合同。不能在失败后现场删字段重跑。

先声明每个job输出的资产ID，再用完全相同ID填写实际输入、job.references与合成消费。reference绑定必须给已经声明的非空asset_id及`resolution=reference`控制项，role说明本次实际用途；`text_spec/deterministic_spec`控制项只在reference_requirements声明，job.references里没有空资产占位。reference控制项的asset_ids、consumer_job_ids和shot_ids均为派生字段，草稿可以省略，携带旧清单时也只从当前实际绑定生成；正式计划保完整值，不以旧清单作平行白名单。既有role字符串原样保留，例如product_identity仍可表达product控制项的产品身份用途，不做字面别名转换或要求两个字段字符串完全相同。

仅通过job.inputs消费的实测轨迹JSON、RGBA帧、音频或合成底片是普通输入资产。不要因“下游依赖此资产”就创建resolution=reference控制项；该项只由实际job.references派生。叠层的底片与轨迹输入按assembly.layers依赖合同绑定。

同一个产品控制项可绑定初始产品图和后续Blender导出静帧，只要二者都在assets声明、各有真实/计划来源、明确生产者与job.references用途。例如hero_render引用product_ref、endcard引用hero_still时，只在二者job.references绑定同一个产品控制项，发布入口生成该控制项的asset_ids=[product_ref,hero_still]及直接消费者、覆盖镜头，DAG包含hero_still的实际生产者。入口不替换参考、扩大用途或创造资产；未声明资产/控制项、非reference控制方式、无消费者和依赖环仍拒绝。单张图的consumer_job_ids从当前output_asset_id匹配实际job.references获得，不能直接照抄整个控制项中多张资产的消费者并集。

增加、删除参考使用者或派生静帧时，声明实际资产并改其job.references与segments，不另维护reference控制项的资产/消费清单。正式参考覆盖只表示直接消费该参考的job及其segments；上游产品图继承色卡不等于下游真人片直接消费色卡。需要真人片共享色彩参考时在其真实输入中绑定色卡，不能用扩大覆盖镜头清单代替附图。没有任何实际绑定的reference控制项不能发布。

例如：

```json
{
  "asset_id": "product_anchor",
  "kind": "image",
  "source": "planned",
  "planned_path": "/mnt/session/storage/tasks/实际任务/实际版本/references/product.png"
}
```

它的唯一生产job.outputs含`product_anchor`；consumer.inputs或references也用`product_anchor`。不另填生产job名，不创造`ref_product/product_ref`两种拼法。每个planned资产必须恰有一个输出声明。非资产序列关系需明确派生结果再作为输入，不能用一条无输入依据的调度边代替真实依赖。

写完草稿先读实际声明和引用，确认时间、控制方式与视觉制作规格；然后在MA运行：

下面列出正常完整视频publish_plan的公开CLI，包含显式`--derive-timing`；不先运行--help或预读入口源码。publish_plan在内部保存剧本快照及正式计划，在delivery_dir只写director-breakdown.md，**不复制script.md，也不生成final.mp4**。完整视频的可见文件按后续实际发布回执登记。

```bash
"$A2V_PYTHON" /mnt/skills/a2v-direction-plan/scripts/publish_plan.py \
  --draft "调用者work_dir/director-draft.v001.json" \
  --script "调用者delivery_dir/script.md" \
  --script-version v001 \
  --plan-version v001 \
  --output-dir "调用者内部output_dir" \
  --delivery-dir "调用者delivery_dir" \
  --derive-timing
```

入口显式将传入剧本的实际字节保存到`source/scripts/script.<script-version>.md`，准备草稿的script_source指向该快照，plan_version取传入plan-version；原草稿字节与旧绑定另保，镜头、台词、声音和其他设计内容不改。相同剧本版本只能复用相同字节；变更剧本必须新script-version，任何设计变更都要新plan-version。随后从实际绑定生成参考消费者、覆盖镜头和色卡消费者，完整序列化后核schema、唯一ID、生产者、DAG、镜头覆盖、局部时钟、合成消费时长、code主片和色卡关系；通过才发布正式JSON、当前与版本导演表、current-plan和真实编译证据。草稿不能直接用于生产请求。输入无效返回真实非零与完整错误，由调用者订正新版本输入并重核后继续。

正常--derive-timing时segments只写`{"shot_id":"实际镜头"}`；局部值由shot/job目标窗计算，不手写源帧数。planned主片source_use可省，发布为目标fps的计划CFR时钟，clock=planned_timeline。目标60fps的4秒就是计划[0,240)；本例代码120fps在job.spec明确480个源帧，生产后按该真实回执映射实际使用[0,480)、fps=120/1、clock=actual_source。此例说明两个时钟的换算，实际源fps按本次正式job确定。摄影源fps也只在真实生成后登记。已有源与明确变速保显式source_use，未传--derive-timing的低层输入仍遵守原完整时钟检查。发布不生成媒体审查；本次效果观察独立绑定真实媒体，技术入口不能免除本次要求。

局部原点只相对job.timeline_frames.start。例：镜头s06=[1560,2100)，片尾层job=[2020,2100)，草稿在--derive-timing时只填shot_id=s06，正式segment自动得[0,80)；[460,540)是相对镜头的偏移。派生证据保原输入和逐项计算，不改变shot/job时窗、不扩大覆盖，也不恢复失败Session。

无剧本的独立设计使用低层`compile_plan.py --draft ... --output-dir <内部任务根> --delivery-dir <可见输出根>`，没有`--version`。它拒绝真实script_source哈希不一致与已存在版本，不自动修复旧绑定。正常改稿保新版本再发布，宿主保完整日志与真实退出码；不接过滤管道或改变退出状态。

实际输出：

- 可见delivery_dir只写`director-breakdown.md`；以下产物都在内部output_dir。
- `source/plans/director-plan.vNNN.json`、`director-breakdown.vNNN.md`、`current-plan.json`。
- `source/projects/plan/director-input.vNNN.json`（原草稿字节）、`director-prepared.vNNN.json`（显式版本绑定）、`director-compiled-input.vNNN.json`（实际编译输入）；调用者的`director-draft.vNNN.json`保持原字节。
- `source/evidence/plan/compile.vNNN.json`、`script-binding.vNNN.json`（原绑定、当前快照及真实哈希；不证明内容已审）。
- 显式--derive-timing另保`source/evidence/plan/timing-derivation.vNNN.json`，逐项记录原segment/source_use与派生值；正式计划带planned_timeline，实际源映射属于生成后的真实记录。
- `source/scripts/script.vNNN.md`（不可变剧本快照；根script.md保当前可读正文）。

已有版本不覆盖；设计改变写新plan_version。正文、模型、灯、动作、参考用途及每条声音仍由本次设计决定，编译入口不创作它们。编译通过仅是结构/关系证据，不代替钩子、故事吸引力、实际声音或商业画质判断。独立审查只消费正式v2与实际编译证据。

复用已产色卡时asset为existing、path为真实PNG、planned_path=null；导演表显示该真实path，计划色卡才显示planned_path。表保look.skin_treatment；合法null仅显示“未指定”，不补写肤色设计，正文仍保null。纯产品look可以不指定肤色，含真人的look须设计真实肤色处理。当前制作范围若规定原创人物text_only，identity控制项用统一subjects文字与text_spec，不声明人物图producer或空附件；用户指定具体真人身份不能靠这个范围删掉要求。真实输入拒绝后的合法路线修订另存新计划，保旧人像资产和拒绝回执，导演表明确文字身份及跨段一致性未观察，不能把历史图当新请求附件。

独立MA `sesn-20261122234423-6sdxsdkcuj`保留旧Write与两次Edit事件转录，把music对象末尾的一个`]`改为`}`，正常发布入口一次成功：13项MA检查true，60秒/1440帧/6镜、8个job、六句旁白及168帧Cycles主片计划消费均保留。下载回执8项核对通过，9份源字节一致；报告SHA256为7c15eb88270c86927abc9c0bdde6bb5a250159f1ffb7ce79716bc251cbb85120。[真实修复源包](../fixtures/v030-director-json-source.zip)保失败输入、修订输入、发布结果和日志，仅供语法与合同教材，不把历史路径、哈希或prepared资产当新Session就绪输入。该证据不覆盖视频生成、最终声音字幕或商业画质；编译器与发布器没有添加修复、重试或兜底。
