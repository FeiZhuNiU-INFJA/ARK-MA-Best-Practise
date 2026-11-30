---
name: a2v-direction-plan
description: 从Markdown剧本或画面需求制定可派工导演计划，默认从非Blender能力选择实现，只有用户明确要求时使用Blender。逐镜确定动作、摄影、主画面及叠层，逐job绑定资产、参考、声音与合成；不写新台词、不生成媒体。
category: general
---

# 让每段画面、每张参考、每条声音都有明确去处

完整视频默认主动规划可见后期动效。对 Seedance、用户素材和代码底片一视同仁：在开头、动作接触、结果揭示、镜间和结尾逐段寻找机会，选多个有用途的窗口实际生产；每个真实镜头接点默认安排并落地转场；只有硬切更服务动作、节奏、表演或用户要求时才用，并写具体理由。连续不换镜段不造转场，源内已有可辨交接时直接登记实际消费区间。导演表给每处的事件锚点、帧窗、视觉落点、保护区、退场和实现归属，避免仅写“加点特效”。现有字段如何表达见[叠层规划](references/overlay-planning.md)。

**默认约定与用户要求的优先级**：本文的路径、版本号、镜头、声音、字幕与图层等默认约定，只在用户未另行指定时生效；用户明确提出的输出位置、文件名、结构、格式、范围或内容优先于这些默认，冲突时以用户要求为准。原始系统合同规定的schema、固定枚举、证据标识与输入模态处理属于硬约束，不被本声明降为可选。

人物对白字幕默认由确定性后期制作，Seedance只承担人物原生声音与表演，不生成任何屏幕文案。准确主标题与局部标注绑定代码制作job。用户要求加强画面时，按事件规划动态文字、强调路径、结果反馈、步骤与收尾信息；可选实际源画面短波纹/色差。具体方法与DAG见本目录[叠层规划](references/overlay-planning.md)，独立固定层与等待源片的处理分开依赖。

实体模型的字段与派工片段见[全渲染器模型DAG](references/mesh-route.md)；它是独立产物合同，不调用其他技能。

输入有`a2v.style-strategy/1`时消费其视觉世界、声画分工和选型理由，不调用策略生产者；没有时按本次内容直接做同样设计。屏幕大字已命名主题，原句提供因果/例子/反应，不能自行再加报题口播。非字幕字效与真实双源转场按用途选择，代码主片也可增强。look保整体体系；display_text.style记录具体字体、版式、字效与落稳阅读窗，information_units可选记录主题字和原句各自信息。

role=motion的外部参考在reference_requirements的does_not_provide完整排除身份、服装、背景、颜色、画风、线稿、箭头、文字、面板布局、白模材质和声音；job.spec.reference_transfer_scope记录motion_only。执行消费者须把约束写进真实prompt并核实际附件顺序，不能以导演字段存在声称已经送模。

默认不派Blender任务，主片、叠层、运动参考、预演、QA和预览都适用。只有本次用户明确要求用Blender时，相关job.spec.renderer_request才记录{"explicit":true,"source":"user","user_text":"本次用户要求Blender的原文"}；不得由3D、写实、高质量或技能可用推断。用户问是否支持或要求避免Blender不是使用授权。编译入口拒绝缺少明确请求记录的Blender实现；非Blender任务无需该字段。

所有需新建实体模型的场景，不论Blender、Three.js或其他renderer，规划图像→mesh→渲染真实依赖。图像job输出kind=image；模型job为method=mesh_generation、implementation=seed3d_image_to_mesh，spec.reference_image_asset_id绑定实际输入，spec.model_id=doubao-seed3d-2-0-260328，输出kind=mesh。实体code_render的spec.requires_entity_models=true、mesh_asset_ids给实际输入列表。已有用户模型可复用并登记来源；抽象数学图形、文字、粒子和轨迹不视为实体模型。整体mesh无独立部件时不能虚构拆解，按部件图和模型资产规划。参考图、整模、部件及消费者都在assets/jobs实际DAG中，不只写在备注。

字幕默认只选人物对白line_ids。旁白声音保实际映射，默认不显示全文；全部是旁白时subtitles.mode=none、line_ids=[]。本次用户明确要求旁白字幕才标narration_captions=explicit并选其line_ids。人物句显示窗各自结束清退；原生句界未听测时标planned，不能用整段RMS或均分伪装句界。知识讲解按“问题→一个可见变化→机制→结果”设计，每屏一个主概念，粒子方向、速率、颜色和去向说明量的关系，精确尺寸或技术内部结构须有资料。

整条视频的交付设计包含最后一次code2video处理与真实验证；每个上游生成结果和未完成处理版本都只是draft。已有代码主片不免除整片末处理，计划中明确后期消费当前片段、声音、字幕/层和时间线，final只在实际处理及同字节验证后发布。不能让GenVideo直出、文件改名或“技术解码通过”成为final交付路径。

目录合同：`output_dir/--output-dir`由调用者传入已授权的内部制作根绝对路径；`delivery_dir/--delivery-dir`由调用者传入可见交付根绝对路径。正常发布入口只把当前director-breakdown.md写可见输出；JSON、指针、版本表、草稿与绑定证据均在内部source。完整视频基础outputs为剧本、导演表和final.mp4。不自行解析环境变量、列目录或搜索任务位置。

有剧本的正常发布命令固定使用下面全部六个取值参数与设计时钟开关；只将路径和版本替换成本次实际值，不能另添参数。task_id来自草稿，编译输入和证据路径由入口生成：

```bash
"$A2V_PYTHON" /mnt/skills/a2v-direction-plan/scripts/publish_plan.py \
  --draft <实际完整草稿JSON> \
  --script <实际当前script.md> \
  --script-version v001 \
  --plan-version v001 \
  --output-dir <实际内部任务根> \
  --delivery-dir /mnt/session/outputs \
  --derive-timing
```

其中`--script-version`与`--delivery-dir`都是必填。该CLI没有`--task-id`、`--compiled-input`、`--evidence-dir`或`--version`；不能根据内部JSON字段猜命令选项。先读自己的[草稿发布教材](references/plan-authoring.md)并完整回读实际JSON，随后直接执行上面接口。

先完整读剧本和要求，找出观众为什么继续看、产品或核心对象如何改变事件、结尾兑现什么；再确定镜头、制作单元、参考、声音和剪辑。交一份能直接派工的计划，以及人能看懂的导演表。不能用“氛围高级”“自然过渡”替代具体设计。

先按场景分工声音：Seedance真人片保原生人物句、环境与动作声，不另派程序拟音；没有核听时只说明保留原声床，具体声点未核，不写已确认或缺失。人物口语和独立旁白可混用，分别有真实生产者和不叠说的主声窗。边框、圈线、普通字幕与叠化默认只动画面，audio_plan.sfx可为空。只有独立代码UI需要明确操作反馈，或用户要求新增设计声时，才登记event、active_frames、required和source。程序设计声用source.kind=code_sfx、独立kind=audio/method=audio_generation/implementation=procedural_sfx的job，spec明确48k、固定seed、cue、音色、包络、增益及声像；不把它当Seedance现场声、人物语音或音乐。真实WAV与独立映射在生产后交接，完整尾声落在时间线内。不为每帧、每字或所有可见动作发声。

本技能独立做导演设计，不加载或调用其他技能。输入可以是一句话、Markdown剧本或单步图层需求；只做本次范围。未取得当前能力证据时可交完整候选设计，但明确哪些问题须在生产前解决，不把计划当实际请求或媒体。

## 自有教材

本次为广告、精美产品或界面展示设计时，读[美术派工](references/art-direction.md)，把产品世界、主焦点、材料、留白、字形与运动交到当前look和job.spec；不只增加“高级、电影感”等形容词。

本次有打斗、追逐、多人快速接触或复杂走位时，读[攻防动作与运动参考派工](references/combat-action-design.md)。先排清有效攻防、接触反馈、优势变化与机位，再按控制缺口规划实际简笔动作板、白模运动预演或两者。精美落实在剪影、构图、材质和光；动作参考只交运动职责，不把最终真人画面变成白模。

下面的references/examples链接均属于本技能，按本SKILL.md所在目录解析；不能沿用另一技能的文件名。本技能背包计划配套的完整文学剧本是[examples/bag-ad-script.md](examples/bag-ad-script.md)，不是另一技能的示例。

字幕之外逐窗决定是否增加FUI、粒子、图片、光扫或动作反馈层，读[叠层规划](references/overlay-planning.md)。新完整视频逐镜核 `assembly.layers.target_frames`：每个没有活动图层的时段须在草稿 `overlay_design` 显式写本镜 `none`、空 `layer_ids` 及具体理由，说清此刻要看清的动作、表情、信息或用户约束。导演表按镜头号和帧窗展示。无最低层数；既有正式v2仍可读取，重新发布按新规则。实测跟随绑定实际底片与轨迹；固定层可并行。

同一镜头有层也可能有留白：只在末尾12帧叠层，前面仍要单独写不加层的理由；一个none窗不能跨镜代签。连续有层的范围仍可由发布器按实际层起止点投影细分；草稿原文、源窗、绑定均保留。字幕、转场和转码不算这一段的layers。

轨迹JSON、RGBA帧和合成底片通过jobs.inputs消费，轨迹job为asset_derivation。仅为这种输入依赖时不创建resolution=reference的控制需求；该resolution要求实际job.references绑定。完整叠层草稿示例见叠层规划，发布前同时核实际资产输入与视觉参考绑定。

正式发布前用Read完整回读已保存草稿，核JSON对象/数组闭合、字符串转义与null；Write成功不能代替语法合法。audio_plan.music是对象，lines/sfx是数组。入口真实非0保原稿与完整错误；调用者按本合同订正为新稿、完整回读并重新发布后继续，未通过的草稿不能作为正式生产输入。

所有帧窗口字段按schema写`{"start":整数,"end":整数}`对象，包含`frames`、`timeline_frames`、`local_frames`、`source_local_frames`、`target_frames`与`protected_regions[].frames`。文中的`[a,b)`仅表示半开区间，不是数组格式。保护区示例为`{"rect_px":[240,900,1680,1070],"frames":{"start":2100,"end":2400}}`；坐标`rect_px`才用四元素数组。导演保护帧使用成片全局时钟，生产规格使用转换后的局部时钟，两者仍都写start/end对象。

- [镜头与制作设计](references/shot-and-production-design.md)：景别、信息顺序、动作反馈、连续单元与制作选择。
- [广告视听手法](references/commercial-visual-grammar.md)：开场、产品动机、意象、转场、声音落点及实施条件。
- [商品动作制作](references/product-action-workflow.md)：从接触参考、真实尾帧到拟音和可选三维预演。
- [v2字段与迁移](references/director-contract-v2.md)：各字段负责什么、怎样转换旧稿、怎样交接单job。
- [v2 JSON Schema](references/director-plan.v2.schema.json)：结构合同；ID、时间、依赖和语义仍须单独核。
- [单份草稿与发布入口](references/plan-authoring.md)：派生字段统一从当前绑定生成，自带编译入口发布生产者、DAG、人读表和指针。

使用本文合同交计划时读字段及草稿发布教材，广告另读广告视听教材。有剧本用`scripts/publish_plan.py --draft <完整草稿> --script <当前剧本> --script-version vNNN --plan-version vNNN --output-dir <内部根> --delivery-dir <可见根> --derive-timing`；入口从设计时窗派生job局部segment及planned主片计划CFR用途，保原输入与逐项派生证据，再编译正式v2。草稿segments只需shot_id，planned主片source_use可省，不能把猜测摄影fps填成实测。明确变速/已有源范围仍显式填写并严格校验。入口保剧本快照、原始与准备草稿，在可见目录只写director-breakdown.md，不复制script.md或生成final.mp4。按此完整公开CLI直接执行，不预读安装入口源码或运行--help；不另写构建/断言脚本，先设计a2v.director-draft/2。无剧本用`scripts/compile_plan.py --draft ... --output-dir <内部根> --delivery-dir <可见根>`，无--version参数；该低层入口保完整时钟显式合同。参考、look消费者、生产者和DAG由当前绑定派生，不重复维护。纯产品skin_treatment可null，人读表写未指定。

草稿的实际创作动作是用当前文件写入工具直接保存完整JSON对象，例如当前Write工具；每个shot、job及其spec使用命名键。不要生成或执行build_draft.py等临时Python/Bash构造器，也不定义shot/vjob辅助函数或用位置参数元组、`*args`批量构造条目。人物身份、原生声音方向、参考顺序和动作保护分别写到本job的明确规格，不能靠参数位置交接。已有完整JSON可直接读取并另存新版本，再执行正常发布入口。

创作输入`director-draft.vNNN.json`可位于工作目录或`source/projects/plan`，入口只读消费。发布器另存`director-input`、`director-prepared`与`director-compiled-input`，不占用创作稿文件名；这些发布产物和正式计划仍不覆盖已有版本。

当用户要游戏实机画面、拟实机片段或完整关卡时，读[游戏画面与关卡设计](references/gameplay-direction.md)，把玩法、机位、角色、地图与交互状态沿本次时间线对齐。只要游戏宣传片时走同一教材的宣传分支；不套满屏 HUD。将状态表和验证帧窗写进当前导演交接，沿用已有草稿字段和发布入口。

## 一、先把作品设计清楚

从Markdown辨认事件、逐字句、显示文字、必要状态、事实来源和结尾；写作注释不读成台词。导演首次建立shot/line/text ID和帧窗口，正式`script_source`绑定`source/scripts/script.vNNN.md`的不可变快照及真实指纹，不绑定会随修改变化的根script.md。修改正文时保旧稿、更新受影响设计，明确新script-version和plan-version再发布；只改机位等设计可沿用同字节剧本版本，但仍选择新的plan-version。入口只准备版本绑定，不改台词、声音权威或设计正文。`script_map`可省略或只定位开场、关键事件和结尾，供回查，不要求全文逐段逐句映射审计。段落不等于镜头，换行不触发新请求；不能为均分时间改写锁句。

广告先确定一个具体人群/使用时刻和一个有据的核心用途。开场不只是“出现瓶子”或“人物进入浴室”：

1. 首幅画面给正在发生的摩擦、迫近结果、感官动作或可信揭示。
2. 第一声给处境、疑问或行动邀请；画面与声音合起来说明为何要继续看。
3. 前五秒确认主体及核心使用动机；后段沿同一个问题展开，结尾兑现。

广告的`creative_brief.hook`必须非null，写首幅实际触发、第一声原句、继续看的理由、兑现镜头和建立的目标帧；开头两秒内建立，前五秒呈现核心内容。与剧本“钩子”注释一致，不能把慢转、拿瓶或泛泛口号当吸引理由。发布器核必填与两秒窗口，吸引力仍按实际文本判断，不声称已证明留存或转化。

默认广告提高有效操作与反馈密度，减少走近、找物和无信息等待。每个主画面job.spec写`tempo`，用命名字段`intent/events`保存节奏意图与关键事件；每个event有`at_s/action/feedback`，秒值是本job局部设计时间，不是实测。起始刺激、有效动作、接触反馈和结果揭示按顺序出现，动作后及时反馈；没有新信息的长静陈须删减或缩短。保理解反应、接触落点和读字，不倍速对白，不按镜头均分总时长。专项测试按本次正式需求选择job与renderer，完整落实结构、材质、灯光和运动；不因测试身份限制几何或画面复杂度。

高节奏的事件表同时覆盖真人与代码主画面。有效事件是观众能辨认的新操作、接触结果、选择或信息揭示；水珠继续下滑、相机缓慢拉开、背景粒子漂移和字幕入场不能单独充当剧情推进。一个制作job可以包含多个短观察镜头，不因接口请求为5秒就把同一动作演满5秒。先按故事排使用窗口，再选择合法请求长度；多余生成帧保在源包，计划不能用无信息镜头补总时长。完整导演表逐主job展开局部事件秒窗，缺项明确显示，不能由渲染fps或“动作快”概括替代。

30–60秒广告优先让取物、操作、接触、反馈紧接，之后再给下一项用途或选择。短结果识别通常约0.4–0.8秒，具体依动作、文字和真实声音需要决定；较长停顿写清期间仍在到达的信息。不单开4–5秒关灯、松肩、走远、看窗外或静态产品尾屏。结尾在兑现、产品识别和行动句中完成，最后一个结果落点就收；必说长句提前铺在有动作的画面上。以上是设计起点，不是实际生成时戳或硬性读字上限。

只给品类可设计传统常见用途与原创人物情境；SKU价格、精确功效、认证、保证和具体水源等须有真实依据。意象表达感受，不把想象画面变成来源/功效证据。

## 二、镜头只写观众所得与画面事实

每镜一个主要观察任务。`viewer_takeaway`写看完后理解的关系，例如“她把注意力从工作转回自己”；`visual.action`写可见行动，例如“她扣下手机，右拇指压泵，液体落到左掌”。两者不能复制同一句，也不能只有抽象情绪。

`visual`同时写场景、主体ID、初态、行动和终态。动作要有起势、路径、必要接触、反馈与落点；信息揭示、图形变化不硬凑物理接触。确定左右手、道具开合、湿/干状态、对象位置，后镜继承或明确重置。

`camera`写景别、观察方向、运动、光线和色调。近景为看清接触，反应景为读到理解，拉开为揭示关系；固定就写固定，不同时“固定且环绕”。真人质感靠皮肤、材质、真实支撑和合理光源，不靠反复堆“电影感”。

切点和跨镜联系统一写在`assembly.transitions`，不用shot.cut/bridge再抄一遍。声音跨镜在音声时间线表达，不因J/L-cut改说话者。反应必须在人物收到刺激之后；观众先知不等于人物先知。

## 三、制作单元直接归job，去掉重复组表

`shots[].primary_job_id`明确谁负责底片；一个job可以覆盖多个内部镜头。v2不再输出`production_groups`、平行beats正文或复制的generation_prompts。job本身就是一次制作单元。

主/辅助画面job用`segments[]`保存`shot_id/local_frames`：只有镜头引用与目标计划的局部时钟，不再重写动作。local_frames与shots.frames统一使用video_spec.fps，只把job.timeline_frames的目标起点减掉；不能填代码渲染或视频源的帧数。动作权威在shots，精确对象/轨迹在job.spec，正式prompt在生产时由两者组织。两处约束冲突必须修计划，不能让执行者猜。

同空间、人物与连续动作优先一份视频job覆盖多个镜头。只有当前能力限制、场景变化、技术改变或用户要求才拆，`unit_reason`给具体原因；不按镜头机械请求。叠准确中文拆底片、透明文字和合成job，各自明确职责。

同场短问答能被当前单次真实时长容纳时，在一个production job内按顺序写双方原句、听者反应与道具承接。字幕导出的单句示例不是视频生成的句数限制，不能据此拆人物组、改剧本台词或引入多次面部参考修补。每句分别设计短局部显示窗并清退，保全部原句ID和真实源样本映射；没有实测句界时标planned，不能合成整块长留或均分冒称实测，逐句内容与自然度未核仍pending。

| 需求 | 候选具体implementation | 必须交代 |
|---|---|---|
| 真人行动、自然对白、摄影感场景 | `seedance_genvideo` | 人物与听者、动作链、逐字句、质感和参考职责 |
| 精确文字、编号、二维轨迹、简图 | `browser_canvas` | 对象ID、坐标、局部帧、字体、透明与保持 |
| 组件版式、复杂多段信息动画 | `remotion` | 组件/层、帧驱动、读字与编辑需求 |
| 程序化完整三维场景、透视关系与部件动画 | `three_webgl` | 坐标系、比例、相机、材质和运动 |
| 程序化光场与原生GLSL效果 | `browser_webgl` | shader、真实context、帧时钟与捕获 |
| 实体模型、材质反射、空间接触 | Seed3D资产→`three_webgl` / 当前可用非Blender宿主 | 有据结构、完整PBR/贴图、尺度、反射与接触 |
| 用户明确要求Blender制作 | `blender_cycles` / `blender_eevee` | renderer_request中的用户原文与明确请求、布光和渲染器 |
| 公式与数学关系变形 | `manim` | 对象/公式身份、变换对应与读时 |
| 已有满足内容的片段 | `existing_media` | 真实资产、源时钟、使用区间和声音 |
| 裁切、转场、贴层、混音 | `ffmpeg` | handles、源到目标映射、层序、音频政策 |
| 独立解说旁白、code2video语音 | `doubao_tts2_http` / `doubao_tts2_ws` | 逐字句、授权声线、表达、读法、预算和实测 |
| 沿用前段实际画面接镜 | `extract_used_boundary` | 前段采用源片、半开源帧区间、PNG与后段的边界参考绑定 |
| 独立环境声或拟音 | `seed_audio`（会话实际支持时） | 声音角色、可见触发点、来源、目标放置与原声分工 |
| 产品转台或稳定新机位 | 已有 GLB 或 Seed3D→`three_webgl` / 当前可用非Blender宿主 | 真实图稿、网格假设、材质、机位、网格与渲染产物的用途 |
| 精确色卡PNG | `palette_png` | sRGB hex、色块用途/相对比例、字体、消费方与真实PNG |

这些是内部实现标识，不是实际工具参数。`method`取existing/video_generation/code_render/image_generation/asset_derivation/tts/composition/audio_generation/mesh_generation；不能只写code/mixed/AI。真人表演和生活动作优先seedance_genvideo；边框、圈线、精准文字和透明特效按需要用代码层，短叠化用有真实双方源窗的合成，不为了技能覆盖安排独立代码主片。job.reason解释本次选择，job.spec保存具体制作规格；非画面job的timeline与segments可为空。正式job外层只保schema字段，草稿job的实现扩展在同一次编译中原值归入spec，不能泄漏到正式外层；同名异值拒绝。声音来源只由audio_plan中的source绑定，不另靠job.audio_source声明第二套来源。

候选表是场景与控制问题的建议，不是固定路由或创意菜单。先确定观察目的、画面事件和感官表达，再选当前有证据可用的实现；可以组合不同方法，也可用表外但当前会话已具备的具体实现，写清选择理由和能力证据。更少的工具也能形成完整作品，不按品类、镜号、时长或工具数量决定创意。

人读导演表的“制作方法”是必需列。每个镜头直接展开 `primary_job_id→method→implementation` 和选择原因，例如“video_home｜Seedance视频生成 seedance_genvideo：真人收纳与开门”；不能只写video_home或“code2video”。有叠层另写“text｜代码视频 browser_canvas：准确中文透明层”；底片和叠层不能含混成mixed。代码可承担主画面、透明物件、图片动画、UI说明或文字层，不强制每条广告出现独立代码主片或某个renderer。选中的代码资产须有具体用途、有效窗口、执行规格和assembly消费；主片、字幕、屏幕图片与模型贴图分别登记，不能互相冒称。JSON的唯一路由仍在jobs，人读表由引用展开，不再给shots复制第二份实现字段。

`capability.level`取unknown/schema_declared/toolchain_probe/request_accepted/output_measured，引用当前实际可用证据。环境报告不作为job输入、DAG依赖或每段必读文件；未执行示例中的runtime_ref/evidence_ref为null，不将历史安装探针当本次证明。首次选择外部媒体job的ratio和请求时长前，保存该工具当前完整允许值，设计只从这些值选择；图像和视频定义分别核。未见当前接口，request_duration_s=null，不抄历史时长上限、首尾机制或参考数量。环境报告不证明媒体schema；定义能表达、请求被接收、输出实测分别记录，普通参考不保证严格边界或人物逐帧一致。

字幕的`alignment_source`在声音尚未取得时为`actual_audio_pending`，已有真实音频后更新设计可为`actual_audio_measured`，无语音字幕则为null。这只记录声音来源状态；实际字幕仍须消费本次声音样本、服务时戳与真实映射，不能凭该字段写核验通过。

## 四、参考覆盖逐项设计，不能靠“看情况”

先盘点每镜需要控制的内容：跨段人物身份/服装、产品外形、空间方向、关键动作、感官意象、跨job接点、风格与精确字形。每个实际控制需求进入`reference_requirements`，不是强制每镜七张图。

每项写role、覆盖subject/shot、provides/does_not_provide、消费job、解决方式与理由。`reference_requirements`是对象数组；每个对象的`subject_ids/shot_ids/provides/does_not_provide/asset_ids/consumer_job_ids`均为**字符串数组**，单项也写`["一项说明"]`，没有内容写`[]`，不能写成一段字符串。`requirement_id/role/resolution/reason`为字符串；role与resolution使用当前schema允许值。provides/does_not_provide不是自由段落字段，具体文字作为各数组元素。

- `resolution=reference`：在实际job.references绑定已声明asset_id、requirement_id及本次role用途；正式asset_ids、consumer_job_ids与shot_ids由这些绑定统一生成，草稿不维护平行资产白名单。派生静帧仍有声明的资产和生产者，consumer有相应输入与依赖；原role用途字符串保留，不做字面别名转换。
- `resolution=text_spec`：当前一段/简单关系由完整文字足以表达，列确切规格；不能用“无需参考”绕过用户指定具体身份或复杂动作缺口。当前制作范围明确原创人物text_only时，统一人物姓名、年龄段、脸部描述、发型、服装、体型和动作习惯，跨job消费同一subjects规格；不创建人物图生产job或空reference占位。范围可为首次设计，或未绑定指定人像/精确身份的原创任务在真实人像输入拒绝后的合法修订；新计划重排实际参考与依赖，保旧计划、原资产和拒绝证据，已成功资产按实际路径复用。人脸跨段一致性保持待实际观察，不把文字规格登记成已验证身份锚点。
- `resolution=deterministic_spec`：坐标、轨迹、字体或建模规格受代码控制，定位到具体job.spec。

同图可覆盖多个明确需求；必须看清的角度/布局未覆盖时追加有用参考。既有正面产品图不能证明背面；通用品类原创包装标fictional，不冒充真实SKU。

参考生产job的spec写用途、必须可见项、构图/冻结状态、范围、比例、输入职责和提示词方向。动作难表达时规划实际简笔箭头板，按行动阶段设格；板、空间图和身份图各有用途，不能相互顶替。

consumer的`references[]`只绑定`requirement_id/asset_id/role/required`；真实附图顺序在生产请求映射登记。末态依赖写真实视频→抽帧job→后段输入。未来帧路径不能当现用图；不凭“连续”两个字声称无缝。

### 色彩按场景共享，实体色卡按需制作

完整广告必填 `visual_design`，每个shot引用look_id。每个look写2–8个命名sRGB hex、用途与相对比例（合计1）、具体光源、对比和真人肤色处理；不只写“高级冷色”。不同空间可以同look，确有叙事变化再建第二look，不逐镜随机换色。

look表示整场景或连续视觉段的颜色，不按产品、材质、镜头或图层机械新建。仅在本次用户明确要求实体色卡或跨多个制作job需要场景颜色锚点时，将palette_asset_id绑定一张共享PNG及其实际消费者，producer用asset_derivation/palette_png，spec复制同版look；无需实体色卡时写palette_asset_id=null，不生成色卡asset、job、reference或虚构依赖。命名色值、光线和材质规格仍直接由消费者使用，不能因null丢掉场景颜色设计。

使用实体色卡的style控制项才绑定色卡asset，实际消费job在references/inputs接上producer；图N说明只继承场景色彩/明暗，不继承色块和版式。无实体图时style可用text_spec或deterministic_spec，直接定位同版look及job.spec，不造空asset。代码把hex转换为材质/CSS，登记实际使用。故事板和运动图也只为真实动作/空间/接点缺口动态设计；简单轨迹直接给确定性规格，不固定张数或格数。

人读表另给每个look的颜色/用途、光/肤色、色卡路径和消费者清单。色卡生成后沿真实路径与请求附图登记验证已消费，不能只列一张没有下游用途的图。

## 五、声音与图层必须有生产者

完整广告默认`speech_policy=required`，至少有推动使用动机、用途或CTA的真实人物句/旁白。没有对白并不等于不需要旁白，只有环境声/音乐也不能代替说服语音。用户明确要静音或无语音的任务才登记原文依据，不能自己选user_silent。

逐句在`audio_plan.lines`保存原文、kind、speaker、required、active_frames、delivery和source。人物对白包括同人物暂时画外的声，默认native_dialogue并绑定视频job；独立旁白默认tts并有独立音频job，已有授权音频可existing。同一句只绑定一个主声源，不以TTS自动补口型对白。

旁白用当前可用授权声线，方向描述为谁对谁说、此刻的状态、意群、重点和句尾。生活卖货可以像身边人提醒，动作处明快，感受处放松，CTA清楚收束；不要每句播音腔、每字等长，也不塞满呼吸/叹息指令。实际声线与自然度待真实声音证据，计划不能假填已核听。

SFX绑定事件帧、来源与是否必须，例如开合、放稳、摩擦、转场。节奏依内容需要设计，不能给每个切点统一whoosh。音乐默认none；需要则连续组织完整时间线。短静顿可服务揭示，不能让整片全静音。

参考视频可以提供原有动作和同步声音；已有原声已清楚表达接触时避免叠同一个瞬态。需要独立拟音时，草稿先给事件和声窗，合成在真实成片帧上定位触发点。Seed Audio 产物仅用于环境和拟音，使用 `audio_plan.sfx[].source.kind=generated_audio` 并绑独立 `audio_generation` job。已提供的独立音频用 `existing`。

`display_text`保存准确文案、目标帧、样式/字体与producer_job_id；`text_ids`只指额外显示字，不把代码对象编号虚构为贴层。语音字幕由真实声音及对齐生成；广告有说服语音时默认计划speech字幕，用户另有要求从其要求。

`assembly`负责底片消费、层、转场、音频政策和字幕。层局部[0,48)放目标[240,288)即可，不需要240帧透明padding；层结束保底片和声音，不截短。叠化预留双方handles、目标重叠、源消费范围和执行job；没有素材设计不能只写“淡一下”。

主动在表演底片上选择有用途的代码赋能：Canvas/Remotion做可编辑准确文字与图卡，browser_webgl做像素光场、波纹、遮罩揭示和短转场，three_webgl做有体积的框、部件或模型。当前预装OGL、Babylon.js、PlayCanvas、R3F/drei与物理库可在确有控制需求且正常入口实际兼容时选用，implementation仍绑定真实宿主与具体工程库，不新增虚构工具。没有需求不强制轮流覆盖所有库。3D按完整形体、材质纹理、面积反射和镜头落实质量，不用泛用光球、原始几何或过度bloom代表高级。纯视觉层默认discard_layer_preserve_base；shader转场单独处理画面，原生声与旁白按原时间线明确消费。

### 在底片上增加内容与在模型上贴图

按画面目的选用，不强制每片齐备。语音字幕进入assembly.subtitles，生产后消费真实声源/时戳；准确显示字和动效图卡用display_text及具体overlay job。图片贴层保存原图asset、定位/缩放/裁切、局部时钟、目标窗口、alpha、z_order、避让区及动作意图；assembly.layers消费真正产出的序列或图片。

3D物件叠加也可作为overlay：job.spec给建模、材质、相机、灯、透明背景、运动、遮挡/接地需求，再将真实RGBA序列交assembly.layers。没有真实镜头跟踪或深度时，只设计可完成的固定构图、屏幕悬浮或明确遮挡方案，不能凭提示词保证跟踪贴合。

3D表面贴图是渲染输入，不是后期屏幕层。job.spec中记录surface_attachment的目标object/material、图片asset、UV/投射坐标、颜色或法线/粗糙度职责、色彩空间、比例与边界；原图在job.inputs形成生产依赖，并声明asset作为材质输入的用途。瓶标、包装和屏幕可用此方法；文字精确时用真实字体制作贴图，保原图、字体、UV/节点与打包工程。

## 六、帧、资产与依赖的含义

目标fps为正有理字符串，帧范围半开[start,end)，最后采样是end−1。目标total_frames由整体时长计算并解释取整。shots.frames必须首镜start=0、相邻end=start、末镜end=total_frames；叠化重叠用转场handles或视频层表达，不让两个主镜头的frames重叠。源CFR帧、VFR PTS和音频样本另记，不能用平均fps推VFR源帧。

`assets.source=planned`时path=null、planned_path为未来位置、known_duration_s=null、producer_job_id明确；existing须真路径、无producer。未来媒体没有真实哈希/音长。

job.timeline_frames是目标使用窗口，segments局部只减该job起点；两者都使用video_spec.fps。例：镜头[1560,2100)中的短层job=[2020,2100)，segment写[0,80)，不写相对镜头的[460,540)。请求时长是源生成预算，两者可不同。`assembly.visual_items.source_use`写计划规范化源使用，实际生产后另登记真实源范围/测量，不将设计帧当已测源帧。

正常`--derive-timing`把上述局部计算交发布入口：shots.frames与job.timeline_frames仍是设计权威，segment指定shot_id即可。带时间窗及镜头引用的主片、图层、声音与合成等job统一派生local_frames；没有镜头用途时segments为空，非画面job无需为覆盖阶段凑镜头。planned主片以`clock=planned_timeline`及目标fps表示计划时间长度；这不是摄影源fps。生成后必须按真实回执映射实际源fps/PTS/帧窗并标`actual_source`，不能把计划坐标直接传裁源命令。原草稿与派生前后值保timing-derivation，明确变速或已有source_range不自动改写。

正式代码源按当前目标规格连续渲染，不为了耗时另设低采样fps。目标60fps的4秒镜头为240帧，primary job的segments.local_frames写`{"start":0,"end":240}`；代码job.spec明确fps=60/1、total_frames=240，assembly.source_use写`local_frames={"start":0,"end":240}`、fps=60/1、rate=1/1。源与目标均为4秒，240幅真实源帧全部生成。已存在的媒体保真实源fps并按时间映射，不能把重采样声称原生60fps；目标时长乘制作fps须为整数。

DAG边来自资产输入。每个planned资产唯一producer；所有input/ref/output/line/text/subject/shot引用能解析；consumer直接或传递依赖实际producer。无依赖的旁白、文字层和分支可并行，只有真实末帧链才等前段。

## 七、输入与实际交付

输入合同`a2v.direction-request/2`：

```json
{
  "contract_version": "a2v.direction-request/2",
  "task_id": "example", "output_dir": "/mnt/session/storage/tasks/example",
  "delivery_dir": "/mnt/session/outputs",
  "work_dir": "/mnt/session/storage",
  "content": "需求文字或null", "script_path": null,
  "materials_path": null, "capabilities_path": null,
  "task_type": "advertisement",
  "video_spec": {"width": 1080, "height": 1920, "fps": "60/1", "duration_s": 20},
  "constraints": []
}
```

task_id/output_dir必选，content/script_path至少一个；其他可缺省null，constraints缺省[]。`task_type`是封闭枚举，只能逐字取当前schema允许值（如`advertisement`、`explainer`），不能自造`explanation`等近义值；知识讲解/解释类任务用`explainer`，并按schema同步填写`basis_kind`。未知task_type按实际目的选择并写依据，不默认全是广告；只有独立旁白/参考等无视频任务，video_spec可null。

实际落盘：

- `delivery_dir/director-breakdown.md`：当前可见导演表；含总意图、逐镜画面/所得/底片及叠层方法、参考、声音、切点、场景色彩、按需色卡、派工和未决项。派工表列method、implementation、原因、窗口/镜头、输入、输出和依赖。
- `output_dir/source/plans/director-plan.vNNN.json`：唯一机器计划，合同`a2v.director/2`。
- `output_dir/source/plans/director-breakdown.vNNN.md`：与当前表同字节的版本稿。
- `output_dir/source/plans/current-plan.json`：同版路径、版本和真实哈希入口，合同`a2v.current-plan/2`。

只有收到script_path且任务需交完整作品时，将当前Markdown逐字复制为delivery_dir/script.md，内部source/scripts保不可变版本。可见输出不写decision/storyboard/receipt等JSON，编导源表、计划与证据均独立保在内部任务根，供生产读取。

修改任何文本/窗口/实现/引用后出新计划版本，更新表和指针；旧稿保历史，不同版本不能拼。输出路径由调用者传入，不能在技能中固定另一个任务目录。

## 八、完成前按三个视角检查

观众视角：开头具体吸引理由、产品/核心事件、后段承接与兑现；每个viewer_takeaway能从行动推出来。广告有实际逐字语音计划，不能环境声替代。

执行视角：每镜主job明确、每个控制需求解决、参考有producer/consumer、spec够具体、DAG无环、时间覆盖与源预算成立、转场handles和音声/层映射完整。

交付视角：实际MD与JSON已落可见位置、同版对应、真实源文指纹可回查、schema/ID/帧与必要制作检查分别给证据，未决项具体。不核全文逐句映射；剧本创意只看钩子、吸引力和兑现。结构通过不等于广告效果通过。

商业产品质感在job.spec增加lookdev规格：主次形/材质分区、反射塑形、摄影、具体有效运动、关键帧观察和全帧预算。透明液体/产品摄影也默认按本次可用非Blender能力设计真实材质与镜头；只有用户明确要求才允许blender_cycles，不以二维水滴代替真实产品段。根据真实前后素材设计占幅、轮廓、光色与动作方向接点；代码渲染关键帧可作为明确用途的产品/边界参考，登记真实producer→consumer链。不要先生成不同包装再希望后期自动接上。

在jobs.spec中生成前一次落实产品形体、材质、摄影、运动和真人/代码切点设计。所有rect_px为左上/右下[x0,y0,x1,y1]，右下不包含；从位置和宽高设计时先计算右下坐标。1920×1080的字幕区可写[240,900,1680,1070]。只有用户明确要求生成后画面观察或声音核听时，人读导演表才登记相应观察范围；精美展示、端到端制作或一般测试不自动增加抽帧审核和返工，未要求的视觉检查记not_requested。生产DAG仍使用既有合法job类型，不发明review渲染job，也不引用或调用其他技能。导演表交代实际参考资产、正常构建、全帧渲染与技术证据；参考静帧须有明确下游消费者。计划本身不执行渲染或媒体观察。

完整教学例：[生活片](examples/hybrid-wash.md)与[计划JSON](examples/hybrid-wash.json)；[卖货广告](examples/bag-ad.md)与[完整v2计划](examples/bag-ad.json)。均为设计教材，未生成媒体或验证营销效果；二维代码例服务其信息任务，不作为透明产品商业棚拍的视觉模板。

Canvas2D适合准确中文、图片图卡、引线、界面和动作反馈。代码主画面与RGBA叠层分别建资产和用途；叠层明确局部源窗、目标窗、保护区与z_order，并在assembly.layers形成真正消费关系。不能只在导演表写“加层”却不进入合成；单纯透明叠层不计代码主画面。组alpha预烘焙后按straight/normal-over交接，不能另设未支持混合模式或重复同一淡入。选择Canvas2D基于信息控制需求，正式帧规格与画面细节照本次要求完整制作。

## Optional reference experience

Optional: when relevant, consult the notes in `References/Experience/`. These notes do not change the Skill's required workflow or acceptance criteria.
