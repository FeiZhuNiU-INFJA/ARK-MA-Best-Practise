# 导演v2：字段归属、交接与旧稿迁移

Seedance原生对白、环境与动作声保原声床，独立旁白另用narration来源；两者可在同片交替，不能把原声重配为TTS。边框、圈线与短叠化可无独立音效，audio_plan.sfx=[]合法，不因动画存在强制补声。仅实际新增设计声时用audio_plan.sfx；source.kind=code_sfx绑定独立kind=audio/method=audio_generation job，implementation=procedural_sfx，spec给48k、完整时长、固定seed、cue/包络/增益/声像。真实WAV与a2v.sfx-map/1交接，不进入语音units/line_ids。无核听证据不能把保留的原生床登记成已确认单声点。

正常publish_plan入口绑定正式生产元数据：草稿example_only可省略，缺省为false，并在剧本绑定报告登记来源；显式true仍拒绝作为正式current发布。正式a2v.director/2保该必需布尔字段，低层compile_plan直接输入仍遵守完整结构合同。

正常publish_plan显式`--derive-timing`时，草稿job.segments可只给shot_id，入口由shot/job交集及job原点生成local_frames；planned主片source_use可省，统一派生目标CFR计划坐标，带clock=planned_timeline。该标志不改shots.frames、job.timeline_frames、创意、声音或既有真实source_range/变速。原始输入与派生记录保a2v.timing-derivation/1。正式schema的source_use.clock可为planned_timeline/actual_source；前者只用于planned资产且fps等于目标fps，生成后按实测源映射再消费，不能声明摄影源原生帧率。

overlay_design逐窗记录none/layers、用途理由与实际layer_id。历史v2可不含此字段；新完整计划按每个镜头与assembly.layers.target_frames求无层区间，草稿须对这些区间显式写本镜none与具体理由。活动层可按相交关系投影细分；发布器不替作者为无层段生成理由。跨镜总理由、只有层用途、遗漏或错误绑定均不能覆盖无层段。assembly.layers保原字段与layer_id/purpose/coverage/attachment/base_asset_id/trajectory_asset_id/blend_mode/protected_regions；实测轨迹的实际源hash与时间映射由制作回执确认。具体见本目录overlay-planning.md及同版schema。

帧范围与样本编号为整数，fps/rate为有理字符串，秒值为有限数值；内部Fraction等计算对象不能进入JSON。完整payload写出前序列化；精确秒值可另保有理字符串，不改变当前数值字段类型。

本合同让“内容、制作、控制、合成”各有一处权威。它是内部计划，不是GenVideo/GenImage/TTS请求。完整结构见本目录director-plan.v2.schema.json，正式计划外层不接受额外字段，job.spec是实现相关扩展区。草稿job的扩展设计由发布入口原值归入spec，同名异值拒绝；正式字段和声音权威不因此增加。

`reference_requirements`的每个对象中，`subject_ids/shot_ids/provides/does_not_provide/asset_ids/consumer_job_ids`均为字符串数组。provides/does_not_provide即使只有一句也写`["一句说明"]`，无内容写`[]`；不能用自然语言段落代替数组。requirement_id、role、resolution、reason为字符串，枚举照当前schema；派生职责不改变这些字段类型。

正式制作计划从`a2v.director-draft/2`草稿通过自带编译入口发布。生产者、DAG、reference资产/消费/覆盖和look消费者等派生字段统一从当前绑定生成，草稿携带的同名值不作为输入，规则见本技能自有plan-authoring.md；下游继续只消费正式`a2v.director/2`。编译入口按实际job.references、segments和色卡输入生成消费范围，再生成表、版本稿与current-plan，不现场编写build_plan.py，也不手写重复指针。单张参考按当前资产ID取直接消费方，不把多资产控制项的消费者并集当成每张图的消费范围。look.skin_treatment合法null仍在正式正文保null，人读表仅显示“未指定”。

草稿由当前文件写入工具直接保存完整JSON，shot/job/spec按明确字段填写；不执行临时Python/Bash构造器或位置参数批量调用。身份、原生音声、参考顺序和保护动作分别进入本job的明确规格；JSON合同不增加辅助函数调用签名，也不依赖这些参数的排列位置。

首次发布前Read实际保存的完整JSON，核对象与数组闭合、字符串转义、逗号与null，不以写入成功证明语法合法。audio_plan.music为对象，lines/sfx为数组；无音乐时music内部source=null，不改变music的对象类型。正式发布直接走正常入口，合同与语法无效时保实际非0及完整错误，订正新版本输入、回读并重核后继续。

可选的 `audio_generation` 属于 `kind=audio`，用于生产环境声或拟音。用 `audio_plan.sfx[].source.kind=generated_audio` 引用该 job 的计划音频资产；已有声音档案使用 `existing`，人物对白和旁白按各自来源处理。可选的 `mesh_generation` 属于 `kind=reference` 或 `derivation`，让独立的代码渲染 job 通过 `inputs` 消费网格。生成实现是否可用由会话实际工具定义决定。配套依赖示例见[商品动作制作](product-action-workflow.md)。

本次确定性代码合成的原创音乐也登记`kind=audio/method=audio_generation`生产job，implementation写具体实现（如python_pcm_synthesis），spec保存采样率、声道、连续时长、乐句和输出路径；计划音频资产绑定这个producer。`audio_plan.music.source.kind`用`code_sfx`，其语义包含确定性代码音轨，音乐角色由music字段表达。generated_audio是生成服务环境声/拟音来源，当前music合同不接受它；existing只描述已有真实授权输入。不能为了绕开来源枚举提前合成再把本次产物伪装成无producer的已有输入。脚本按最终输出路径创建父目录，音乐只沿时间线连续消费，不能替代必需语音。

## 字段归属

| 位置 | 只负责什么 | 不应写什么 |
|---|---|---|
| creative_brief | 谁看、一个核心信息、开场与兑现、约束和事实 | 重复每镜动作 |
| script_source/script_map | 实际版本MD快照与指纹；可选关键事件/原句定位 | 易变根文件绑定、全文逐段逐句审计、虚构script JSON或上游beat |
| subjects | 人物/产品/图形的稳定身份与来源 | 每镜临时动作 |
| visual_design / shots.look_id | 整场景共享的色彩、用途/比例、光/对比/肤色；实体色卡按需，palette_asset_id可null | 每产品/材质一张色卡、空泛风格或已测色差保证 |
| shots.viewer_takeaway | 看完理解的关系或变化 | 抄action或空泛“好看” |
| shots.visual | 场景、主体、可见动作、初末态 | 工具请求、营销效果结论 |
| shots.camera | 观察方式、运动、光与色 | 重复完整动作 |
| jobs | 一次制作单元、具体实现、输入输出、DAG、局部镜头映射 | 平行生产组与重复beats正文 |
| jobs.spec | 本实现真正需要的对象/轨迹、参考制作、配音或派生规格 | 真实请求schema之外的虚构参数 |
| reference_requirements | 逐项控制缺口、覆盖范围、解决方式、消费方 | 没有用途的参考库存 |
| audio_plan.lines | 唯一逐字句、类型、表达、帧预算和主声源 | 计划音长冒充实测 |
| display_text | 准确文案、样式、窗口与生产者 | 假装语音转写 |
| assembly | 底片源使用、层、转场、全局声音政策、字幕 | 未声明重叠或shortest截底片 |
| unresolved | 哪个对象缺什么、生产前还是合成前解决 | 一句笼统“待优化” |

目标范围均半开整数帧。shots.frames、job.timeline_frames、segments.local_frames统一使用video_spec.fps。job的segments由shot_id和local_frames组成；该段局部加job.timeline_frames.start，应落在该shot目标范围内。primary段恰好覆盖其镜头；overlay可只覆盖子窗口。local_frames仅把目标起点归零，不表示renderer或外部视频的源帧。非画面job允许timeline=null、segments=[]。

segment局部原点是job.timeline_frames.start，不是所属shot起点。镜头[1560,2100)中的片尾层job=[2020,2100)只有80目标帧，segment必须用[0,80)；局部加2020才得到真实全片窗。不能填相对镜头的[460,540)。同一job跨多个镜头时，各segment都仍减该job的同一个起点。

`assembly.visual_items`每项给shot_id、资产ID、source_use。目标范围继承shot.frames，不再抄target_frames。source_use={local_frames,fps,note}是计划规范化源范围；实际源CFR/VFR/样本映射由生产记录提供。全片有效镜头连续覆盖video_spec.total_frames；有叠化时额外handles和窗口在transitions明确，不能算两次总长。

shots.frames严格分割目标时间线：相邻镜头的前镜end必须等于后镜start。60fps的35秒共2100帧，可分[0,300)、[300,660)、[660,1020)、[1020,1500)、[1500,1920)、[1920,2100)。叠化的12帧画面重叠由转场源handles或真实视频层另表达，不能把第二镜start写成288而第一镜仍到300，也不能为叠化减少或重复主时间线帧数。主片source_use时长始终对应其独占目标窗；叠化所需额外源范围另存真实消费记录。

已有源可在source_use补`source_range={clock,start,end,rate,time_base_ref}`，使用真实CFR帧、VFR PTS或秒/样本；未知不编。source_use.local_frames指规范化后的设计源时钟，与同对象的fps成对；不能据此冒称VFR实测源帧，也不能复制到segments。播放速率可补rate正有理数，缺省1/1；改变速率在note写理由，源使用长度/源fps除以rate等于目标长度/目标fps，保必要对白。原生同容器音画使用共同origin。

例如目标60fps、`shot.frames={"start":240,"end":480}`、`job.timeline_frames={"start":240,"end":480}`，`segments.local_frames={"start":0,"end":240}`。若本次代码按120fps采样，job.spec的fps=120/1、total_frames=480，assembly.source_use的`local_frames={"start":0,"end":480}`、fps=120/1、rate=1/1。目标与源都是4秒；局部segment不能改成480个源帧。此例只说明时钟换算，实际源fps按本次正式job确定。所有帧窗口是start/end对象，文中的[a,b)仅为区间记号。构建/capture入口消费源帧数，导演覆盖检查仍核240个目标帧。

existing_media primary job可直接输入已有asset，outputs=[]，assembly引用该输入；已有asset无producer，仍由shot.primary_job_id说明消费职责。需要转换/裁切导出新片段时才建planned输出与真实派生记录。独立参考/未放置旁白等step允许video_spec=null、shots=[]、assembly空视觉/层，不为其造全片。

`audio_plan.speech_policy=required/optional/user_silent`。advertisement必须required，除非有明确用户无语音原文依据；user_silent也可表示用户明确“无语音但有音效”，reason须区分。optional只用于确无语音要求的其他范围，不从lines=[]反推广告可无声。audio_plan.sound_required独立表示最终必须有真实非静音声音；完整广告固定true，即使用户要求无语音也保有据的音效/音乐，用户明确整片静音才可false并登记其授权。

## 单job交接

完整广告必需visual_design及每shot.look_id；look按整场景或连续视觉段共享，palette比例合计1，颜色为六位sRGB hex。palette_asset_id=null表示直接消费色值/光线规格，无需色卡asset或job；其消费者由shot.look_id和job.spec.look_id派生。明确需要实体色卡时才绑定真实/计划PNG，producer为asset_derivation/palette_png，spec与look同版，实际消费者inputs/references和依赖齐全。同场景共用一张，不能按产品或材质机械分张。故事板和运动图也只为导演已明确的控制缺口动态设计。此合同不保证生成片色差。

人读director-breakdown必须逐镜展开主job的method、implementation和reason；叠层列独立job及具体renderer。只写job名、code2video或“混合”不满足可派工要求。派工总表从jobs展开，不在JSON给shots复制第二套路由；更换实现后同时更新人读表、输入规格、DAG与检查。

不强制完整广告含code_render primary或固定renderer。每个实际选用的实现保非空具体名称、理由和本次能力证据；候选建议不限制有理由的创意选择。主画面经assembly.visual_items消费，屏幕图片/透明3D/动效层经assembly.layers消费，语音字幕经assembly.subtitles消费，3D材质贴图经渲染job.inputs与spec中的对象/材质/UV绑定消费。只有主画面才登记primary，叠层与贴图不能冒称主片。`script_map`为可选稀疏回查字段，缺省等同无额外映射；source_quote也可省略。剧本创意审查只看开场钩子、剧情吸引力、结尾兑现，不按该字段逐句审计。

商业产品的lookdev与接点设计放job.spec，包含几何、材质、反射光、摄影、有效运动和真实参考用途；不增加平行shot路由表。本次要求效果观察时，导演表明确关键视角、完整动作窗和切点两侧范围，实际报告在媒体就绪后独立形成，不增加非法生产job类型或技能调用。代码产品参考可由该code job的真实输出源帧承担，必须有明确asset及consumer依赖。计划结构检查与技术产出分别成立，不能宣布画质或接缝效果已通过。

执行者可独立接受自己范围的自然语言或请求，不强制读取完整计划。调用者使用v2计划时，传当前job、它引用的shots/subjects/lines/text/reference_requirements和assets，以及video_spec/assembly中与它相关的条目；包含真实版本指纹。

| 执行职责 | v2→独立输入的正常化 |
|---|---|
| 视频 | primary job.segments→local_beats；shots.visual/camera→画面事件；audio lines中本producer的native_dialogue→dialogue；job.references→真实input_bindings；source_use→planned_use |
| 参考 | reference job.spec→purpose/route/provides/必须可见项/构图；outputs→output_asset_id；正式控制项的资产/消费者/镜头从job.references绑定生成→按当前资产ID取直接消费范围 |
| 代码 | job.spec中的画布/对象/轨迹/材质/字体→独立render job；源总帧=目标窗口长度/video_spec.fps×render fps，整数并与source_use对应；segments仍用目标fps；显示字从display_text取锁定内容并按秒换到源采样 |
| 旁白 | 本producer的tts lines→units/lines；delivery和job.spec.voice→配音方向；active_frames为预算，非真实声长 |
| 合成 | assembly视觉/层/转场+真实测量→visual_items/layers/transitions；audio lines/SFX/music+真实源边界→audio_events；字幕消费真实转写/对齐 |

不能将director job原样提交工具。独立请求合同仍为其各自的/1；导演版本升级不伪装成所有服务接口升级。每个执行正文自带正常化规则，不要求读取另一技能。

## 旧v1迁移

旧合同保作历史，不能只改contract_version：

| v1 | v2 | 必须重做的部分 |
|---|---|---|
| requirements | creative_brief | 补audience/core_message/真正的hook |
| shots.goal | viewer_takeaway | 若与action相同，重新写理解关系 |
| shots.scene/action/state_in/state_out | shots.visual | 补subject稳定身份，不凭旧文字猜 |
| shots.primary_group_id→group.job_id | primary_job_id | 核唯一底片生产者 |
| production_groups.beats | job.segments | 仅保shot与局部帧；动作留shots |
| jobs.covers_shot_ids | 由segments解析 | 去掉第二份镜头列表 |
| instructions/implementation_parameters | spec | 合并具体约束；视频动作不要抄两遍 |
| jobs.final_use_duration_s | 从timeline_frames/fps派生 | 不保平行时长 |
| planned资产path | path=null/planned_path | 防止未来路径被当ready |
| references零散描述 | reference_requirements + job.references | 逐镜查身份、空间、动作、意象、接点是否漏 |
| audio_plan | 加sound_required/speech_policy/reason、typed lines | 为广告补真实语音生产者，不以none自免 |
| shots.cut/bridge + postproduction | assembly | 切点/转场集中，补handles和音声政策 |

旧审查、请求与hash绑定迁移后失效；受影响项重审，不把旧pass复制到新合同。旧教学反例可以保其旧字段位置，但必须标清所审版本。

## 可见目录与当前指针

可见delivery_dir仅当前director-breakdown.md给人读；JSON、指针、版本稿放内部output_dir/source/plans。正常CLI明确分别传--output-dir与--delivery-dir。current-plan形状：

```json
{
  "contract_version": "a2v.current-plan/2",
  "task_id": "真实task", "plan_version": "v001",
  "plan_path": "调用者output_dir/source/plans/director-plan.v001.json",
  "breakdown_path": "调用者delivery_dir/director-breakdown.md",
  "versioned_breakdown_path": "调用者output_dir/source/plans/director-breakdown.v001.md",
  "plan_sha256": "写完真实文件后测量",
  "breakdown_sha256": "当前与版本MD须同字节",
  "versioned_breakdown_sha256": "内部版本MD实际哈希"
}
```

正文不把未来计划路径写进正式current。脚本/素材/请求/结果/字幕/日志保在source相应子目录或work的缓存区；最终源包包含真实中间态，当前MD与字幕保外部入口。

正常发布回执直接返回plan_path/hash、breakdown_path/hash、versioned_breakdown_path/hash、current_plan_path/hash与evidence_path。下游打包消费versioned_breakdown_path的真实内部文件，不按plan-version推算路径，也不从可见outputs把文件搬回工作区。evidence_path用于回读完整报告，不在报告内部记录自身哈希。

## 保护区的全片需求与活动层窗口

protected_regions.frames一律用目标全片时钟，JSON为`{"start":整数,"end":整数}`对象；例如`{"start":2100,"end":2400}`，不能写成`[2100,2400]`。rect_px才是[x0,y0,x1,y1]数组。可在创作稿中描述全片保护需求。正常编译验证原窗在[0,total_frames)内，并与所属层target_frames取交集；不相交的需求对该层不活动，正式层只保非空交集，原完整需求保在绑定的创作稿。渲染生产合同使用该层局部帧时再减target.start，转换结果仍是start/end对象，不得把全片帧直接当局部帧。图层源fps可与成片不同，真实视频层在assembly声明source_kind/rect_px/fit/opacity/fade窗与rate，生产入口另绑定真实路径和hash。

所有rect_px为[x0,y0,x1,y1]的两角像素边界，右下不包含，须0≤x0<x1≤width、0≤y0<y1≤height。若设计写左上位置和宽高，创作时先计算x1=x0+宽、y1=y0+高再存字段；1920×1080的(240,900)起点、1440×170区域应存[240,900,1680,1070]。该定义同时适用于保护区与视频层显示矩形。

coverage只描述时间覆盖：full_video须从0连续到total_frames，其他时间窗均为partial。全屏是rect_px=[0,0,width,height]的几何选择，局部全屏叠化仍用coverage=partial。
