---
name: a2v-text-review
description: 剧本创意只审钩子、剧情吸引力与结尾兑现；另核导演合同、时间和DAG、当前工具参数及交付技术证据。给出简短可定位结论，不逐句审剧本与下游对齐，不生成媒体或审生成画面效果。
---

# 把“写了什么、将做什么、实际完成什么”分别审清

完整视频技术检查对 Seedance 与代码底片同样核动效计划和实际消费。导演应考虑钩子、关键动作、揭示、交接和收尾的可见增强；逐个真实镜头接点核转场计划与实际消费；硬切仅作具体动作、节奏、表演、素材条件或用户约束的有据例外。连续镜头不造接点，复用源内转场须有实际源窗；零帧/仅有标签、整段无理由硬切或漏接点不得视为兑现。已承诺的局部粒子、尾迹或光扫核生产资产、帧窗、合成层序和当前末处理证据；像素淡化/转场核真实源、目标窗以及可用handle。只写在计划、未进入成片、重复计入或者误当字幕均不算兑现；检查无固定数量，也不据技术证据宣称效果好看或已审片。

建模路线按所有renderer一致检查：需新建实体的job必须有真实参考图→Seed3D mesh→导入渲染DAG，精确模型ID、输入输出资产和实际来源哈希分别核。包括Blender；不能由程序造主实体替代。拆解需要独立节点/部件或独立生成资产的证据，整个单节点mesh不等于语义零件。字幕核人物句局部end和清退；旁白默认无字幕但声音映射完整。只有明确旁白字幕要求才接受narration_captions=explicit。RMS、请求计划窗和听测句界分别标明，不把planned字幕窗叫实测同步。

final命名额外核最后一步code2video处理：实际正常入口回执a2v.code2video-final-pass/1、末处理输入/输出hash、完整命令日志、当前同字节技术/声音核验和最终发布final_eligibility。原生直出、只有代码主片、仅写计划或已完整解码都不能代替整片末处理。无回执、未完成或过期只能draft/partial；内部候选draft在正常发布通过后才晋级final，不把人工fixture核验作为真实final证据。

终片音轨须覆盖整条视频时间线；保持现有最终验证的样本/时长阈值。消费正常编码入口的完整音频主轨、真实音频流时长与帧数报告，再核主声混入。旧Session发生真实技术失败后继续修复生成的版本不计单次端到端通过；合成层技术通过与完整交付通过分别报告。

按实际声音分工核来源和时间：Seedance原声床默认保留，不因未逐声点核听判缺音或追加程序拟音；人物口语与独立旁白可混用，分别核其真实来源、主声窗与字幕，不把声音总数等同TTS句数。边框、圈线、普通字幕和叠化无需独立音效，audio_plan.sfx=[]合法。仅实际规划code_sfx时核独立audio_generation job、真实WAV/hash、a2v.sfx-map/1及当前SFX混入报告。音效不进入语音units或字幕。技术通过只证明来源与样本混入，未观察的发音、自然度和声画同步保pending，不据此启动审片或重拍。一般广告不强制独立代码主片。

新完整视频按每镜与assembly实际图层目标窗的交集核查。未覆盖时段各有本镜显式none、空layer_ids及具体reason，导演表可按镜头号和帧窗找到；只写“无需”、重复全片套话或拿同镜另一个效果的用途解释留白，返回该镜与区间订正。审查理由是否说明该段实际动作、反应、阅读需要或用户要求；不设最低层数。字幕、转场和转码不抵层。交付前用实际合成回执核计划：层缺失或缩短先补做，或按授权修订该窗选择与理由，不能沿用旧设计宣称已叠。历史正式v2保原样读取。实测跟随仍核底片hash、轨迹依赖、源/目标时钟、z序、保护区及真实合成音画证据，不据此做美感判断。

目录合同：`output_dir`由调用者传入已授权的内部制作根绝对路径；审查说明、绑定、请求证据和机器报告均在内部source。完整视频基础可见script.md、director-breakdown.md、final.mp4。本次要求可下载源包时核正常发布选项与已登记真实source.zip/source-frames.zip。其余证据仍保内部真实路径。不自行解析环境变量、列目录或搜索任务位置。

源包成员与完整性消费实际package-result中的`archives[].member_validation`，以及source_snapshot内已登记的包内路径；多份帧清单的实际成员名由`archives[].manifest_members`给出。正常入口已经执行完整成员比较与整包CRC时，不再用`unzip | rg`、猜测编号或文件名增设同用途检查。旧回执未包含CRC字段时，只报告其真实覆盖范围，不补写已执行声明。

广告创意必查剧本“钩子”注释中的首幅动作、第一声原句、继续看的具体疑问及结尾兑现，并核正文真的演出。导演hook必须非null且两秒内建立、五秒内给核心内容；产品慢转/拿瓶/水珠或泛泛口号不自动通过。节奏核job.spec.tempo的有效动作与反馈秒窗，有无空入场、长等待、均分静陈或全段慢动作；这是文本设计检查，不观察生成画面或宣称留存效果。

色卡/故事板/运动图按实际控制缺口规划，不强制每镜或每对象一份。look属于整场景/连续视觉段；无实体色卡时palette_asset_id=null与直接色值消费合法，不能报告缺资产。已有色卡则核实际消费者与同场景共享用途；简单运动用确定性规格可成立。

先确定本次对象与权威版本。剧本创意仅看开头钩子、剧情是否吸引人和结尾兑现，用关键事件给短结论；不逐字逐句审它与导演/请求是否对齐，也不做全文状态、人物句或主张映射审计。导演结构、工具请求和真实交付另作必要技术检查，引用具体字段与证据。没有读到或没有运行的项目保留未查状态。

本技能只读输入、写新审查报告。修复建议给调用者，不自行改剧本、提交生成请求或选择生产候选。技能正文自含审查方法，不加载其他技能；生成画面的身份、造型、美感、动作效果与表演不在范围内。

正文和下列自有教材就是本技能入口；本技能没有`scripts/`目录，也没有需要寻找或执行的审查脚本。用Read读取正文明确给出的材料，按此处方法完成审查，再用Write保存新报告。已有导演编译、请求preflight或交付测量证据直接读取消费，不猜测本技能下存在同名执行器。

同版真实入口已给出的检查直接作为evidence_consumption引用。只要被测文件、依赖与范围未变，完成审查不再列可见目录、重算已给哈希、重复解码或重新遍历已核归档成员。核报告实际检查项及其绑定，不把单个status声明当证据；缺一项才只补该项，字节或依赖变化才重做受影响检查。既有报告的具体检查项不逐条复制进新审查报告，保简短结论、证据路径/哈希与限制即可。

## 按审查难点读取自己的教材

读[从原文得到结论](references/evidence-and-judgment.md)，按“要求→实际原文/字段→冲突或缺口→影响→具体修复”推导结论。教材包含范围判断、因果复核和结构化证据例，不用套通用检查表代替实际阅读。

独立给一份Markdown、计划、请求或结果即可正常化为审查范围；只缺未适用的其他阶段产物不阻塞，当前必需证据缺失则如实incomplete。未知合同不擅自发明，也不必须取得完整制作链。

## 一、选择审查阶段和实际范围

| phase | 此时能审什么 | 此时不能要求什么 |
|---|---|---|
| `planning` | 剧本钩子/吸引力/兑现；导演/单步合同、DAG、时间和已知能力 | 全文逐句对齐审计、未来媒体或actual已完成 |
| `preflight` | 当前job的真实输入、当前schema、已保存纯实际参数、文字与参考映射 | 当前请求自己生成的输出或无关未来job先完成 |
| `completion` | 当前任务已交文件、执行回执、文本检查、技术测量和映射是否齐备 | 未请求的整片、额外画面审查或无关未来阶段 |

只审一份导演计划可以缺剧本，不追加剧本逐句对照。单步TTS或字幕可以没有导演全计划，使用当前job合同；它们仍须核当前必说文字与实际语音。完整任务须核真实交付。

主控给 `required_checks` 时可以追加具体要求，不能删除适用的最低项。缺必要检查输入，报告pending/missing与影响；不把它当“不适用”。非广告纯三球动画确认用户范围和lines=[]后，可将对白检查标有依据的not_applicable；完整广告不能从lines=[]反推语音不适用，这通常是漏规划。

## 二、先建立权威版本与要求清单

按优先次序读本次用户明确要求、调用者范围合同、当前可信事实与逐字稿、当前制作计划、当前请求/结果。用户最新修正覆盖旧选择；旧稿只是历史，不能与新稿拼成一个虚构一致版本。

为真正影响任务的要求给稳定 `requirement_id`，无需给每个普通字造ID。记录原文、来源、约束性质、适用对象和证明方式：

- 内容要求：核心事件、主题、逐字句、数据、对象数量/身份。
- 制作要求：真实人物、指定实现、参考用途、局部/目标时间、声音分工。
- 交付要求：final、源包、字幕、单步文件、当前版本及必需检查。

然后映射到beat/shot/job/line/asset/request-field/output-role。仅提到关键词不算覆盖：要求“编号跟随球”要在对象身份和运动规格落位，不能只在结尾说明写“编号清晰”。计划里写“字幕”也不证明声源和真实时间已安排。

对制作结构中的同一概念用稳定ID。导演可读表和JSON对同一镜/层有不同内容、时长或来源，即使分别格式正确也是矛盾。剧本以Markdown为唯一正文，按段落/角色/原句定位；不要求它提供beat、line_id、镜头或逐段时窗，也不要求一份平行剧本JSON。

剧本创意和导演技术分开检查，不要求shot/line/text覆盖全部文学段落。script_source只回查实际版本快照与指纹，不能将根script.md修改后仍携旧哈希或旧plan_version发布。显式版本绑定记录不证明创意或台词已审，script_map可省略或稀疏定位。拆镜数、帧窗口和制作单元由导演决定。

导演结构中的派生关系以正式编译结果为准：草稿携带的参考消费者、覆盖、色卡消费者或DAG不成为另一套权威清单。纯产品look.skin_treatment可为null，人读表写“未指定”不等于补成已设计肤色；真人look仍须给实际肤色设计。

导演草稿应由文件写入工具直接保存JSON并由正常入口发布，不运行临时构造器或位置参数批量函数。技术检查消费正式job的实际命名规格，核人物、声音、参考与保护动作各自的内容和用途；临时构造器失败后重跑成功不能作为原轮调用通过。本项不要求逐字映射剧本。

首次发布前须有实际保存草稿的完整Read回读；Write成功只证明写入，不证明JSON语法。对象/数组闭合、转义、逗号和null按实际源字节核，audio_plan.music不能以数组闭括号结束。完成阶段消费正常发布的实际证据与正式计划，不因补读源码抹去已经发生的JSONDecodeError或非0事件。

正式job外层保持封闭schema，实现扩展只在spec。草稿job扩展的原值归入spec是正常发布投影；同名异值必须拒绝。job.spec.audio_source等实现提示不另立声音绑定，仍核audio_plan中真实source及生产资产。不能将额外字段原稿被现场删改后的成功编译写作本轮一次通过。

## 三、结构和制作合同怎样审

### 类型与唯一性

对导演、请求和结果JSON读取当前contract_version及调用者提供合同，按根对象、数组、字符串、数字、null的语义检查；fps正有理，宽高/帧数正整数，有限数值，ID唯一。Markdown文学剧本按可读性、完整故事、逐字内容与依据检查，不套JSON schema。不要把null数组当空数组静默通过；未来path=null可合法，但现用输入不能null。

当前导演合同`a2v.director/2`使用creative_brief/subjects/shots/jobs/reference_requirements/audio_plan/display_text/assembly。未知版本先报告未支持/待提供，不能用旧schema或v1组字段核v2。v1历史稿只按其明确合同审，迁移须重做观众所得、控制覆盖、音声与字段映射，不只换contract_version。

`a2v.director-draft/2`是尚未发布的创作草稿，不能用于派工或请求preflight；其生产者、DAG、reference消费与镜头覆盖、look消费者字段尚未生成。旧draft/1仅保历史。正式v2可附同版`source/evidence/plan/compile.vNNN.json`，只证明报告明列的schema/ID/生产者/实际参考绑定与覆盖/DAG/帧/色卡范围。消费时核真实plan/schema/compiler哈希，仍需按当前任务判断创意、请求与交付；不再另写一套重复断言来冒充同版编译证据。

### 时间、连续组与对象

目标帧 `[start,end)` 长度=end−start，结束边界不是最后采样帧。含主叙事画面的范围中shots连续覆盖目标范围，每shot.primary_job_id指唯一primary job；overlay只覆盖自己的窗口。独立参考/旁白/透明层可以没有shots；未放置旁白不要求视频时窗，纯sidecar字幕导出不要求画幅、fps或字体。须实际读当前范围后判断适用性，不能据其他模式字段缺失判本任务不合格。

v2 job本身为一次制作单元，segments只有shot_id/local_frames。局部范围加job.timeline_frames.start须落在对应shot范围；primary段恰好覆盖所属镜头，overlay可子窗口。不得再要求production_groups/covers_shot_ids或复制beat正文。request_duration_s是源长度，未确认可null；assembly.source_use是设计用途，须能在已选源预算内容纳，不能要求段落铺满请求余量。

正常publish的显式--derive-timing会生成局部segment和planned主片的目标CFR计划用途，核其真实派生回执与正式结构，不要求草稿再手填重复值。source_use.clock=planned_timeline只证明设计时间关系；完成/合成检查必须见实际源fps/PTS/帧窗及hash映射，不能以该计划字段声明原生60fps或直接裁24fps摄影源。明确变速和既有source_range仍按原设计严格核。

同空间/人物连续动作的拆组须有实际能力限制、场景、技术或用户理由；有理由文字还要能解释本次拆分。不要把每个shot当一次生成请求，也不对普通场景强制首尾帧参考。

精确对象保持ID、标签、颜色、尺度与运动身份。聚拢时不能隐含融合、变号、改数量；画面效果不审，但规格中互相冲突的对象关系必须审。

### DAG与真实资产依赖

每个planned资产只有一个producer，existing资产无生产者。job所有input/output/ref/covers等引用能解析；不能未知依赖、自依赖或成环。

从每个input的producer回溯，当前consumer须有直接或传递依赖。前段末帧用于后段时，通常有真实视频→抽帧派生→后段链；不能仅写“接上一镜”而无资产。两个独立分支共享角色图，不因此互相串行。

逐镜审reference_requirements覆盖人物/产品固定身份、空间、复杂动作、意象、跨job接点及精确字形的实际需求。resolution=reference须有asset/producer/consumer和job.references；正式资产、消费者与覆盖镜头按实际绑定生成，核requirement_id、asset_id和role表达的实际用途，不对草稿重复资产清单另做白名单审计，也不要求两处role字符串字面相同。派生静帧核真实生产者和消费用途，不当成初始参考图别名；单张图的消费范围按实际资产ID取直接绑定。text_spec或deterministic_spec须定位确切文字/代码规格，不能一句“无需参考”绕过关键缺口。同图可承担多个明确职责，不强制每职责一张图；无实际消费的图不强加。

原创任务在实际人像输入拒绝后改用当前允许的统一文字身份时，核用户未绑定必须保留的指定人像/精确身份、新版subjects与text_spec覆盖、实际附图重编号及旧请求/拒绝证据保留。合法路线修订不要求为一般实施选择另向用户审批，也不要求复投被拒图；它不证明人物跨段一致性，不抹去失败，不允许改图规避服务校验或删用户硬要求。

### 实现、能力与媒体时钟

审明确implementation、理由与本job规格；不能只写code/AI。Blender要有三维实际规格，Canvas要有二维对象/帧/字体，TTS要有句/声线/读法，不能换名字掩盖缺输入。

同场短问答审真实时长与空间连续性，不能为逐句字幕拆视频job。当前原生字幕按a2v.native-subtitles-input/2的cue_windows逐句回查原文、局部窗和同一连续源声，各句end清退，不接受多句连续挂到片尾的旧字幕块。planned/observed及依据必须如实保存；RMS只证明声音活动，不代表句级语音同步或内容核听。原文、人物与主声绑定保全，未核内容/发音/自然度仍pending。

director-breakdown逐镜须直接展开job.method/implementation/reason，明确底片与叠层；只写video_home或code2video即缺派工信息，不能因JSON有路由而通过人读表。对完整广告审visual_design、shot.look_id、具体hex/用途/比例（合计1）与光/肤色；色卡asset/producer及style控制项/consumer输入/引用/DAG齐全。palette_png的spec与同版look颜色一致，实际PNG与消费映射在完成阶段检查，不以未来图缺失阻塞规划。

只核本次实际要求与选定实现，不强制完整广告有code_render primary或固定renderer。代码主画面、屏幕图片/透明3D叠层、语音字幕与模型材质贴图分别核生产者、具体用途、有效窗口/坐标、真实输入与消费方；完成阶段按角色核确实进入final或其渲染工程。模型贴图须绑定object/material与UV/投射，不把屏幕矩形叠图当3D表面贴合；未具备跟踪/深度时不宣称已支持。

证据层级按具体能力分别判断：schema声明只证明字段和允许值；受理只证明本请求被接收；输出测量只证明本次已测指标。不能一个`verified=true`代表真人、严格边界、所有时长与GPU都已验证。

时长、参考槽、首尾帧、延展和编辑以当前schema及证据为准。不固定30秒、ratio=auto、ref_images等历史参数；普通参考表达边界意图不等于专用边界保证。严格匹配要求缺可用证明则阻塞该要求，不把整个视频工具判不可用。

源CFR帧、VFR PTS、目标帧、音频样本分开。源范围不能越真实解码边界；未来源范围标计划意图，不能伪造测量。短alpha源0–48在目标240–288是合法偏移，不需要源里有240帧空白。

## 四、剧本创意只审三件事

执行者完整读故事后给三个短结论，每项引用一处关键事件即可，不逐段列证据：

| 检查 | 判断 |
|---|---|
| hook | 首幅画面与第一声有没有具体吸引点，前五秒是否让人知道核心处境 |
| interest | 问题或关系是否继续变化，观众有没有看后续的理由，节奏是否被无信息等待拖住 |
| payoff | 结尾是否回答开场问题，产品或核心对象进入同一因果链，反转是否顺畅 |

不要求每场状态表、全文主张表、剧本到导演的逐句/逐段映射、全面锁句对照或遍历下游提示词审文学忠实度。纯图形或产品展示按其变化与兑现判断，不硬套人物冲突。发现明显无依据的精确SKU主张可指出具体一句，不扩成全稿事实审计。

工具请求的主体、时长、声音字段、参考职责与互斥参数属于当前job技术检查；字幕/语音仍须消费真实内容与时间证据。两类检查不能混为扩大的剧本创意审查。

## 五、正式请求前逐项读纯实际参数

本阶段最低必须完成：当前范围/版本、合同结构、实际请求一致性、提示词/文字、授权与真实输入、能力表达及请求就绪。规划通过不能代替这一轮。

1. 确认目标job、当前计划或单步合同、normalized、actual及schema为同一版本。actual已落盘而尚未提交。
2. 按真实参数定义核字段、类型、枚举、范围、条件必选项和路径。ratio须按本工具当前完整允许值核，不能将string类型当任意比例，也不把图像枚举照抄给视频。内部job_id、review状态、素材职责等不塞进纯参数；例外只有真实工具定义确实有该字段。选中制作能力已提供正常请求检查入口时，消费它的实际执行报告并核schema/actual哈希一致；报告未执行或未绑定当前字节不能用模型回读替代通过。
3. 核当前job合同中的必说文字是否进入实际发声字段、speaker与读法是否正确；这项只核本请求，不遍历文学稿逐句对照下游。仅在备注或字幕出现不算声音已送达。
   字段核查用解析后的精确JSON键与路径；`context_texts`等合法键含有`text`子串不代表重复正文。HTTP只核单POST发声字段；StartSession/TaskRequest检查只适用WebSocket。已提供协议专用检查脚本时消费其真实报告，不另造笼统字符串搜索检查。
4. 按实际数组索引核每个参考asset、路径/hash、用途与提示词“图N”。排序改变必须重审；相同文件名后缀不能证明相同字节。
5. 检查首尾帧、运动参考、视频编辑/延展意图有合法表达；关键不支持项不能静默丢掉，不能声称严格已保证。
6. 当前必需输入、权限、字体/voice及输出新位置可用；不能拿planned_path作为现用文件。必需输出尚未生成不反向阻塞当前请求。
7. 确认无已受理相同请求被重复提交，记录实际检查范围和时间；通过后只提交绑定的同一参数。

参数schema中的未知关键字或文档约束不能忽略。没有可靠通用validator时由已具备能力的执行者明确核对适用规则；调用方明确要求自动校验则必须实际运行并保日志，未运行不能用模型结论替代。

本重写版不附带旧固定路由校验器，不宣称自动门禁已部署。可用检查工具执行结构/哈希/数值，但实际语义仍要读原文；未用工具的结构回读记录`method=model_read`，不能冒称`validator_executed`。

## 六、报告绑定、时序和过期

所有实际读取材料保存角色、版本和真实指纹 `{path,bytes,sha256}`；输入媒体另有asset_id/stream。同版正常入口已经给真实路径、bytes与sha256且材料未改时直接绑定其实际值，不为建立bindings再运行一次sha256sum；缺真实指纹时才计算对应文件一次。核指纹所绑定的实际版本与当前材料，不用“已审批”字符串替代。

preflight报告绑定task/job、权威范围/计划、适用剧本、normalized、纯actual、schema、全部当前输入及已采用规划审查。`reviewed_at/issued_at`用真实带时区时间；模型名未暴露则明确unknown，不编执行者身份。

审查时间使用当前真实工具或宿主提供的本次时戳；未提供时`reviewed_at/issued_at=null`并说明，不为填写报告另运行查钟命令。生产报告的observed_at可原值引用为该证据时间，不能冒称审查时间。不要手填猜测钟点或把本地钟点标成UTC，不根据文件版本推日期。

适用剧本只绑定当前Markdown及真实指纹。script_map只作可选回查，不核全文映射是否齐全；当前actual按本job合同核，不沿用已移除的script_json、story-plan或上游beat表要求。

通过报告与提交记录分开。提交前已产生报告，提交后记录原报告哈希、actual哈希、宿主回执和request/task ID。排队只代表受理，不等于生成完成；不知道时间精度或可信来源就保限制，不要求两个事件必须在时间字符串上严格差一毫秒。

同一内容/plan/request/schema/输入/读法/字体改了，旧绑定失效；只重审受影响对象和下游，保旧报告历史。无关分支不重复全片审核。新报告不能倒填到旧提交时间之前。

文件与时序证明可发现已知不一致，不是平台强制hook、数字签名或防造假证明。不要为此自创“安全门禁通过”产品能力。

## 七、完成检查核证据，不能复述结果声明

完成阶段至少核：范围与要求、当前版本及依赖、真实执行/输出证据、声音/字幕/层映射、必需文本检查与限制披露。只读completion.status=complete不算完成检查。

制作前的剧本/请求审查、工程、声音映射和最终技术报告先保存，再由正常入口归档并发布。completion审查消费已经完成的归档与发布回执，其报告保在内部source/reviews；它不属于所审归档的输入，不为把自身或其current指针放回同一个归档而重新打包或重新发布。仅新增完成说明而制作资产字节未变，继续消费原源包。确有制作输入改变才选未占用的新归档版本，旧测试的实际失败仍不能现场重跑。

- plan/job实现与实际tool/command/runtime一致；软件渲染不写硬件GPU。
- 生成受理记录、取回文件和完整解码分别有证据；未测宽高/帧数/音长/alpha不预填数字。
- 音频来源和句界绑定真实asset/stream；非静音不证明必说句正确。实际语音内容核对/对齐的既有证据可以消费，不在这里重做媒体生成。
- 豆包语音2.0核实际资源ID/声线、同版prepared/actual/preflight、SessionFinished、原始音频/完整解码及字幕事件；HTTP受理、enable_subtitle和输入文字不证明产声或说对。凭证不入交付，Vault占位符不作key格式错误结论。
- 时间机器合同中的frame/sample为整数、fps/rate为有理字符串、秒值为有限数值；内部Fraction等不能直接进入JSON。完成报告须保整个任务实际非零退出事件，不能以同Session改写后成功覆盖失败记录。
- 完整广告默认sound_required=true、speech_policy=required并有说服性逐字句及真实主声producer。只有用户明确无语音/静音原文才能豁免相应要求；lines=[]、无音乐或产品展示不能作依据。完成核最终mux的真实音轨/非静音、主声实际混入和必说内容证据，不能只看某个源片有声。
- delivery_check消费真实核听/音频理解证据，豆包服务文字一致不证明语气自然。默认自然表达是制作方向，未核则记pending并披露，不阻止已核内容、边界和技术合格的声音用于合成；用户明确要求自然度验收通过时才将该验收列必检，不捏造通过。
- 字幕cue、源范围与全局映射一致，不能按shot重置长组时钟；display层不是必说声音。
- alpha源与目标、z序、声音政策和总视频长度成立。数值技术检查不证明层的视觉效果。
- 交付每个必需角色真实存在，源包中确有本次真实源文件；复现命令保存不等于重建已验证。
- 完整任务基础可见script.md、director-breakdown.md、final.mp4且与内部当前源同字节。本次要求保存可下载源包时另核发布回执逐项归档字节/hash。内部source保版本、请求、索引、字幕、映射与证据，不递归复制目录到outputs。
- ASS、字体、图层、音声或合成命令修改后须有重输出final的当前依赖/哈希与测量；修改字幕后搭配旧final不能complete。同轨cue重叠除非明确多说话者/设计，不默认两行堆在同一位置。
- 上游报告仍绑定当前版本；必检项not_run/pending/skipped/missing/fail均不能冒充pass。

本技能不替代真实媒体观察。只有用户明确要求生成后审片、指定媒体观察或核听时，才核相应独立报告的当前媒体指纹、范围和未完成项；精美展示、端到端制作或一般生成测试不自动触发视觉检查。未要求的视觉检查记not_requested，不因没有抽帧/视觉报告要求partial、返工或重拍。已明确要求的观察不由技术入口替代。剧本仍只判断钩子、剧情吸引力和结尾兑现，必要技术检查另按合同执行。

## 八、输入与报告合同

输入 `a2v.review-request/1`：

```json
{
  "contract_version": "a2v.review-request/1", "task_id": "balls_demo",
  "output_dir": "/mnt/session/storage/tasks/balls-review", "phase": "planning", "job_id": null,
  "scope": {"task_scope": "planning", "objective": "三球聚拢后按同一编号回原位", "required_roles": ["director-plan","director-table"]},
  "documents": [],
  "inline_material": {"user_requirement": "三个小球编号1、2、3，全程跟随自己的小球", "plan_excerpt": "聚拢时球3隐藏；散开后球1改标3"},
  "input_assets": [], "runtime_evidence": [], "required_checks": [],
  "submission_state": "not_submitted", "prior_review_refs": [], "example_only": true
}
```

documents每项含role/path/version/contract_version；实际读后记录指纹。inline材料只适合文本审查，其内容指纹要绑定规范化保存的输入文件，不能生成一个虚拟media asset。上例仅提供片段，能发现明确矛盾，但不能声称完整计划结构、DAG或时间线已审通过。

`job_id`仅当前job preflight必填；`input_assets[]`含asset_id/path/sha256/bytes/source_ref/required_for_current_job。`runtime_evidence[]`含evidence_id/path/kind/hash/scope。未来媒介状态用计划数据，不构造真实证据。preflight还需documents中有normalized/actual/schema及权威job或plan。

输出独立 `review-report.vNNN.json`、`review-notes.vNNN.md`、`current-review.json`。正式preflight通过报告可供提交记录引用，不另造一套形状不同的成功receipt。

实际机器报告/指针与历史说明放`output_dir/source/reviews/<phase>/<job_id或task>/`；当前人读审查说明在单步根为review-notes.md，完整任务并入delivery说明。preflight文件仍独立可回查，不只藏ZIP；normalized/actual/schema在source/requests/<job_id>。这是位置规则，不改变a2v.review/1报告形状。

`current-review.json`含`contract_version=a2v.current-review/1`、task_id、review_version、report_path、notes_path、report_sha256、phase、status，引用已写完的同版报告。不同phase分别保存当前入口，不能用规划报告覆盖请求前结果。

| `a2v.review/1` 字段 | 含义 |
|---|---|
| task_id/review_version/phase/job_id/status/example_only | status=pass/fail/incomplete/not_run |
| reviewer/reviewed_at/issued_at | 可见身份/真实时间，无事实为null及说明 |
| scope/requirements[]/coverage[]/bindings[] | 当前要求映射与实际指纹 |
| checks[] | check_id/layer/required/applicability/status/performed/method/references[]/evidence/finding_ids[] |
| findings[] | finding_id/rule_id/severity/object_id/locations[]/expected/observed/impact/required_fix |
| summary | structure_pass/semantic_pass/preflight_pass/completion_pass，未审对应null |
| missing[]/limitations[]/recheck_targets[] | 具体缺材料/能力、报告范围与修复后需重审对象 |

`bindings[]`每项统一有`role/path/sha256`；请求绑定可加job_id/unit_id等定位。不同产物的原始记录正常化成此形状，不直接拼接只有unit_id/path/sha256的prepared.actual_requests。消费真实JSON先读小样本的键/类型、空集合与可选字段，再索引，不按字段名称相似猜结构。

check.status=pass/fail/pending/not_run/not_applicable；适用性为`applicable/not_applicable`，不适用需已做范围判断、依据和理由。必检适用项只有实际performed=true、可定位证据且pass才满足；空findings不代表通过。

layer=structure/semantic/evidence，method=model_read/tool_execution/evidence_consumption；真正读和跑过才登记。findings按blocker/warning/info，blocker给具体责任产物、字段与改法；语气偏好不自动升阻塞。

结构通过只表示结构必需项已满足；语义通过只表示本scope文字项已审完；preflight通过另需当前actual与输入检查；completion通过另需当前交付证据。任一必需项缺失，overall status不能pass；完全没执行为not_run，已做部分但缺输入为incomplete。

完整反例报告和可读说明见 [三球身份矛盾](examples/balls-identity-review.json) 与 [修复说明](examples/balls-identity-review.md)。example_only教材不作为真实审查回执。

## 九、报告要能指导一次具体修复

同因问题合并，但列受影响对象；别用数十条相同“缺证据”淹没核心。优先报改变要求、不可执行、错误声源/参考和无依据事实，再报措辞/冗余。通过项也保能支撑结论的定位，不能整段通用套话。

输出先说本scope是否能进入下一动作、有哪些阻塞；正文写原文冲突与具体改法；结尾列需重审的当前版本和已知限制。无问题也要明确检查范围与未涉及内容，不报告尚未执行的媒体/环境测试。

## Optional reference experience

Optional: when relevant, consult the notes in `References/Experience/`. These notes do not change the Skill's required workflow or acceptance criteria.
