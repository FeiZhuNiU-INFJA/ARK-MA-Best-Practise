# 字幕以外的叠层规划

全片从事件找增强：首幅已有动作时可加短文字揭示，按压/卡合可以有局部爆发或粒子，快速运动可接尾迹，主题切换可用方向推移或遮挡揭示，结尾先停稳信息再短淡出。真人与代码底片均可增强。按真实用途取舍，不固定每镜或每片的效果数；字幕与重复角标不计。导演表落具体起因、峰值帧、结束帧和保护区，注明由源内生成、透明前景还是像素处理承担。同一个效果只做一次。

每个真实换镜点先找自然遮挡、同向运动或构图呼应，选最轻且能完成交接的转场。硬切是例外：写清服务哪一拍、哪个动作、口型、反差或用户约束。源内可见过渡写实际源窗；若源内只是突然换镜，仍须按硬切例外判断，不能用`continuous`改名充数。不足双方handle时先考虑更短的转场或单侧实物遮挡；必要时才用有理由的硬切。导演表逐接点记录方式与理由，层级动效仍按事件选择。

沿用现有v2字段：独立粒子、短爆发和光扫登记`overlay_design`与`assembly.layers`；双源推移/遮挡按`assembly.transitions.type=wipe`、叠化/过色按`dissolve`，用executor job的`spec`登记真实模式、方向或过色帧、缓动、双方输入与帧窗。片头/片尾的单源淡化属于局部源画面处理，保单一底片输入与目标替换窗，按已有全画幅视频处理映射交接，不造第二个shot或虚构handle。具体shader模式不写入封闭的`transition.type`。时间线预算不增长；声音另定。

画面强调字与声音分别提供信息：标题已报主题，原句直接解释原因/证据/例子，不再报题；人物字幕保全句。display_text.style记录本次自由选择的字族搭配、字重、字距、版式、字面工艺、运动方式及落稳阅读窗，不规定全片一种字体或固定字效集合。kind=typography的mask_reveal/tracking_settle/outline_fill/stamp/sheen/fade与solid/outline/gradient/highlight/badge只是内置方法示例；未覆盖的创意可用当前确定性renderer制作完整工程，交相同真实RGBA/帧合同，不向封闭入口填写未知参数。连贯通过主次、比例、色彩关系和变化动机建立，固定准确原文、实际字形资产来源、可读对比、阅读时间与避让。代码主片也可叠加有用途的字和关系线。

视觉策略可由独立`a2v.style-strategy/1`输入，不调用生产者。visual_design.information_units可选逐项记录unit_id、screen_text_ids、spoken_line_ids、spoken_advance与redundancy_reason；命名与解释互补，必要术语强化说明理由。屏幕标签和全句字幕是不同角色。双源WebGL转场根据内容选择方向揭示、短刷揭、散焦叠化或亮部叠化；inputs同时绑定真实双方源handle，代码底片和真人底片均可消费，输出仅替换原目标窗不加长全片。

人物对白字幕默认全句进入assembly.subtitles，mode=speech、dialogue_captions=code2video；只有本次用户原文明确关闭才用disabled_by_user。Seedance请求明确不生成字幕或屏幕文案；display_text的producer必须是确定性制作job。主标题、局部标签和逐字字幕各有读字窗与位置，不合并成整屏全文。

用户要求增强视频上的文字和表面效果时，每个场景围绕观看事件给多处有用途的设计：开头短意群动态标题、动作结果强调笔划/短爆发线、解释引线/箭头/步骤进度、收尾行动文字。具体数目按本次需求，不把所有片统一成装饰FUI。每窗写触发、显现、落稳、阅读与清退，保护脸、产品正面和字幕。代码字幕不算额外增强窗口，反复同一角标不算多种效果。

内置RGBA实现rgba_overlay_pillow支持kinetic_text、marker、burst、arrow、progress、light_leak及原有图卡/粒子。实际源画面短波纹与色差使用implementation=opencv_surface、method=code_render、kind=overlay，inputs绑定真实底片资产，输出surface视频资产；assembly.layers用source_kind=video、alpha_mode=none、attachment=screen、base_asset_id、全画幅rect_px、rate=1/1与原目标窗。把源画面处理放在其他说明层之前，字幕最后烧录。底片准备job→surface→assembly的DAG不能让assembly输入自己输出；需要整片底片时先独立base assembly，再作末合成。独立RGBA可提前生产，surface等待其真正输入。

计划中的layer_id、合同标识和未来资产路径只表达设计，不代替实际制作回执。生产完成后按result_path/result_sha256、frame_manifest/frame_manifest_sha256和必要的track_path/track_sha256登记真实结果；下游Read与合成消费这些字段，不从合同名推算结果文件名。

新完整视频逐镜检查 `assembly.layers[].target_frames`。每个没有任何层覆盖的连续时段都由编导在 `overlay_design` 显式写 `decision=none`、`layer_ids=[]` 和具体 `reason`；两镜相连也分别写。交代观众此时要看什么，以及再加一层会遮住、重复或提前揭示什么。原生画面已有反馈可作为理由，说明哪一个动作或反馈；只写“无层”“保持自然”、复制全片概述，或引用同镜另一段的加层用途，均不能交代这个取舍。字幕、镜间转场、整片转码均不能抵这项检查。使用层的窗写 `layers`、实际层 ID 和用途；活动层重叠变化仍由发布器按帧拆分。没有最低层数，单步独立资产不填整片时间线；历史正式计划可照原版读取。

例如结尾镜头 `[1740,2100)` 的标题从第 1800 帧出现，草稿写两个时段：`[1740,1800)` 不加层，理由是“让观众先看到瓶肩的反光移到泵头，标题此时出现会抢走视线”；`[1800,2100)` 使用标题层，写明实际层 ID。漏写前 60 帧，发布器会指出镜头号与缺理由的帧窗；不会替编导编理由。

assembly.layers原有asset_id/source_local_frames/target_frames/fps/z_order/alpha_mode/audio_policy不变。新增层另给layer_id、purpose、coverage(full_video/partial)、attachment(screen/planned_path/tracked_point)、blend_mode(normal_over)。source_local_frames、target_frames及protected_regions[].frames全部是`{"start":整数,"end":整数}`对象；`[a,b)`只是说明半开区间的记号。protected_regions用成片全局帧；所有rect_px严格为[x0,y0,x1,y1]四元素数组，即左上与右下边界，右下不包含。须0≤x0<x1≤width且0≤y0<y1≤height。1920×1080画布中，左上(240,900)、宽1440高170的字幕区应写[240,900,1680,1070]。内置制作规格使用局部帧，调用者明确减层target.start；不可把全局保护帧直接塞局部spec。

coverage描述时间覆盖。full_video只用于target_frames对象的start=0、end=total_frames；局部时间层用partial，包括铺满整个屏幕的短视频层。铺满屏幕由rect_px=[0,0,width,height]表达。8秒60fps中第225帧开始至480帧的全屏层应为coverage=partial、`target_frames={"start":225,"end":480}`、rect_px=[0,0,1920,1080]，不能因全屏而标full_video。

1920×1080、2400帧成片中，第2100帧开始的层保护字幕区时，导演字段写`protected_regions=[{"rect_px":[240,900,1680,1070],"frames":{"start":2100,"end":2400}}]`。生产规格的同一区域写`frames={"start":0,"end":300}`。这两处frames都是对象；不能因rect_px是数组，就把时间也写成`[2100,2400]`。

屏幕固定、设计路径层无需等待底片，图片只依赖真实图源。tracked_point须给base_asset_id和trajectory_asset_id。轨迹job method=asset_derivation、kind=derivation，inputs消费真实底片；叠层job kind=overlay、method=code_render、implementation=rgba_overlay_pillow等当前实现，inputs消费实测轨迹与底片。编译自动派生层制作与assembly的输入依赖；轨迹生产本身须显式绑定源片输入。不把计划运动箭头、故事板或手写keyframe描述为实测点。

轨迹JSON是普通制作资产输入。只有inputs消费轨迹时，不再为它声明resolution=reference控制项；reference_requirements里的reference必须有对应job.references条目。图片和底片用于绘制或合成也可只是inputs。视觉身份图、空间锚点、生成运动参考等作为外部生成参考时才按实际用途填写reference_requirements及job.references。

以下是完整草稿中三个job的依赖字段示例（各job的其他正式字段按v2合同完整填写）。资产声明同时给live_clip→job_live、track_json→job_track、ring_frames→job_ring：

```json
{
  "reference_requirements": [],
  "jobs": [
    {"job_id": "job_live", "kind": "primary", "method": "video_generation", "implementation": "seedance_genvideo", "inputs": [], "outputs": ["live_clip"], "references": []},
    {"job_id": "job_track", "kind": "derivation", "method": "asset_derivation", "implementation": "opencv_lk_bidirectional", "inputs": ["live_clip"], "outputs": ["track_json"], "references": []},
    {"job_id": "job_ring", "kind": "overlay", "method": "code_render", "implementation": "rgba_overlay_pillow", "inputs": ["live_clip", "track_json"], "outputs": ["ring_frames"], "references": []}
  ]
}
```

该片段的reference_requirements=[]表示三个job没有外部视觉参考；完整草稿其他已存在的控制项保持其真实绑定。assembly.layers里ring给base_asset_id=live_clip、trajectory_asset_id=track_json，合成job输入消费实际ring_frames。编译据此派生job_live→job_track→job_ring→assembly；不把asset_ids/consumer_job_ids手写成另一套消费证明。

未指定商品身份的技术点可先计划全片纹理点运动测量，生产后消费`a2v.motion-measurement/1`与实际`a2v.motion-track/1`回执；跟随层实际时间由测得的source_segment映射，不能将设计动作时刻或固定ROI当作事实。明确要求跟某商品时需核实其初始点；光流测量不证明身份，不分离相机运动。实际窗与计划有变化时更新当前计划和overlay_design，使assembly与真实层一致。

层制作在spec中给canvas、target_frames、effects、protected_regions、purpose与当前可执行合同。RGBA清单与真实输入hash由生产时产生，计划只能给planned_path，不预填假路径/hash。一个source segment对应一个连续源片；剪辑变速以实际source_fps、source_start、rate映射到目标帧；实际生成有内部切镜时不允许假设跟随跨切连续。

显示图片写来源资产、目标位置/尺寸/透明度；短光扫和正常over不要冒称物理照明或additive发光。真实遮挡需要逐帧mask和绑定，本次内置二维入口只做屏幕前景。人物脸、字幕、商品正面如需保护给数值区域；已证实轨迹可派生逐帧保护区。图层音轨默认弃用，动作声另在audio_plan给来源，不随RGBA出现便声称已配声。

人读导演表单列每窗是否叠、用途、layer_id和实际implementation。最终消费从RGBA源窗到成片目标窗回查，图层只在计划存在不算完成。
