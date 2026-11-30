---
name: a2v-reference-images
description: 按明确用途制作角色、产品、空间、边界参考、简笔运动板和精确sRGB色卡PNG。图像请求检查使用scripts/preflight_media_request.py的--tool-name/--definition/--arguments/--report，definition含工具名、定义来源和input_schema。色卡入口为scripts/palette_png.py。交真实图像、来源和请求记录；按任务另读实际生成图，不扩写剧情或生成视频。
---

# 为后续制作补一张真正有用的图

实体建模参考适用于所有后续renderer，包括Blender。为每个实际新实体或需独立运动的部件制作清晰单体图：完整轮廓、少遮挡、均匀照明、材质有依据、背景干净。不要把多个爆炸部件塞进单张图期待自动生成可动零件，也不要在模型参考中加箭头、文字或故事板线。保真实图像供独立模型资产任务消费；不可见表面和内部结构按未知或原创示意登记，不能当观测事实。

屏幕图片贴层也可作为明确的图像用途：只制作独立图源并登记真实alpha、尺寸与hash；目标位置、时窗和运动由调用者交接，图源本身不等于已进入成片。简笔运动箭头是设计参考，不是从实际Seedance视频测得的轨迹。图片可以局部或贯穿全片，不为每个叠层强制生成新图。

目录合同：`output_dir`由调用者传入已授权的内部制作根绝对路径，参考图、请求、测量和说明均保在这里。完整视频基础可见outputs为script.md、director-breakdown.md、final.mp4；不把参考图或色卡复制出去。不自行解析环境变量、列目录或搜索任务位置。

色卡用于共享整场景/连续视觉段的颜色，按导演明确用途制作；不为每个产品、材质、镜头或图层生成一张。用户本次明确要实体色卡或多个制作job需要同一场景颜色锚点时才制作有真实消费者的一张共享PNG。只需色值/材质规格时无需生成图片。故事板、运动轨迹图也按复杂动作、空间方向或接点的具体控制缺口动态规划，简单动作可直接用确定性坐标和轨迹规格。

本技能提供的正常执行入口如下。表中路径相对于当前这份SKILL.md所在目录；进入实际生产时直接使用这里的完整文件名与正常参数，不预读入口源码或运行--help。只有本次明确要求开发或修改入口源码时才读取对应脚本，不以想了解内部实现为制作前置。导演job的implementation是能力标识，不用它改写或推算脚本文件名。

| 本次工作 | 本技能真实入口 | 正常参数 |
|---|---|---|
| 精确sRGB色卡PNG，implementation=palette_png | `scripts/palette_png.py` | `--spec <实际spec.json> --output <本次PNG> --font <runtime实际字体> --evidence <本次测量JSON>` |
| 图像工具纯参数的请求前检查 | `scripts/preflight_media_request.py` | `--tool-name <本会话真实工具名> --definition <完整工具定义记录.json> --arguments <纯参数.json> --report <新版本报告.json>` |
| 精确双人攻防动作板，route=deterministic_sketch | `scripts/combat_motion_board.py` | `--spec <本次完整动作板.json> --font <真实字体> --output <PNG> --source <SVG> --evidence <测量.json>` |

图像外呼前，`--definition`文件顶层保存`tool_name`、`definition_source`和`input_schema`三个字段；当前工具的`type/properties/required`等JSON Schema内容全部放在`input_schema`内。`--arguments`才是提交给工具的参数对象。完整来源合同见[请求检查教材](references/request-preflight.md)，先按它保存定义记录，再执行上表入口并读取报告。工具可读定义、完整定义记录与纯调用参数各自保留，按同一当前工具绑定。

先确定谁会使用这张图、要从它得到什么。本次只消费用户明确提供的输入与当前Session内产生的真实依赖，不读取旧Session图片或工程补资产；需要当前输入的局部或真实边界就派生；摄影感身份或环境缺失才生成；精确位置、编号和箭头用代码画。交付真实图像与同版记录，不把文字说明或一份 JSON 当参考图完成。

只执行传入范围，不默认给每镜造全套参考。一句独立参考需求也可正常化制作。技术入口交解码、尺寸、哈希、字形与像素报告；用户要求效果观察时实际读取生成图核产品轮廓、姿态、空间、构图和字形，另保视觉结论。技术可用不代表图像符合意图。

调用者当前制作范围指定原创人物text_only时，本次只制作明确会被消费的产品、无人空间、色卡或示意图，不另造人物照片；无人空间图也不放背景人物、镜中人或人物海报。该范围可来自首次选择，或未绑定指定人像/精确身份的原创任务在真实人像输入拒绝后的合法路线修订；本技能只消费明确的新版本范围，保已产人物图及拒绝记录，不改造它规避校验，不重做已成功的产品/场景资产。指定真人身份的独立人物图需求仍按其实际范围处理，不能将此选择扩大为全局禁用。输入是否可被视频服务接受与图片生成成功是两件事。

接已发布导演v2时，读取当前reference job.spec和它解决的reference_requirements，正常化为本文route/purpose/必须可见项/构图/input_bindings及consumer_job_ids。正式reference资产、消费者与覆盖镜头由实际job.references/segments生成，不消费尚无这些字段的设计草稿；一个控制项含初始图与派生静帧时，当前图的consumer_job_ids由其output_asset_id匹配实际job.references获得，不能照抄整个控制项的消费者并集。逐项覆盖人物、产品、空间、动作、意象或接点的实际缺口；不能省成一张泛用美图，也不要求旧production_groups。每张图的消费职责必须与当前consumer job.references对应。

## 按图像任务读取自己的教材

本次制作精美产品或风格参考时读[美术锚点](references/art-direction-anchors.md)，明确剪影、装配、材料响应、光向与负空间。只在下游确有控制缺口时产图，不把泛用美图、全白高光或霓虹背景当一致性依据。

制作角色卡、产品图、空间图、边界图或箭头故事板时，读[参考设计与完整提示词](references/anchor-design-and-prompts.md)。先明确单图要让后续制作看清什么，再写主体、冻结状态、构图、光和附图职责。

复杂攻防、多人接触或走位使用[简笔攻防动作板](references/combat-motion-board.md)，按起势、接触、反馈与转势绘制真实PNG和可编辑源。人物ID、脚接地、武器刚性、动作箭头及镜头轴线明确；姿态板提供设计关系，不能冒称实际视频轨迹或连续速度保证。

只复用已有原图可直接按正文登记；其余路线自行完成本次图像工作，不加载或调用其他技能。精确简笔板的可编辑源与PNG由本调用实际绘制和导出。

MA的Pillow及绘图脚本统一使用`A2V_PYTHON`；字体从实际已安装路径读取，不用未装依赖的系统Python猜执行。环境由部署配置预装，不在制作中增加失败处理、自动重试或兜底。

## 一、先判断缺口，再选路线

| `route` | 适用情况 | 实际工作与边界 |
|---|---|---|
| `reuse` | 用户原图已能提供需要的身份、外形或场景 | 登记真实源及用途，必要时原样复制到可见输出。没有发生重绘，不写成生成图。 |
| `crop` | 原图有足够像素，只需去掉无关部分或突出局部 | 保存原图、原像素裁切矩形、输出和派生关系。裁切不能增加结构证据。 |
| `extract` | 下游确实需要已产视频的某个真实帧 | 根据真实显示帧表定位并抽取；保留源哈希、PTS、时基和抽中帧。源未就绪就等待。 |
| `image_generation` | 原创角色身份、有必要的环境或授权改动帧缺失 | 用当前真实图像工具，附必要输入并写职责。输出只是候选视觉输入，不保证身份或边界匹配。 |
| `deterministic_sketch` | 精确位置、轨迹、编号、箭头或空间关系 | 用 SVG/Canvas 等画出实际 PNG；保留可编辑源和面板数据。只有计划数据未渲染不能完成。 |
| `deterministic_palette` | 指定sRGB hex、色块用途/比例，需要共享色彩参考 | 用自带Pillow脚本实际绘制PNG，测色块中心像素，保spec、字体和真实消费者；不外呼生图近似颜色。 |

已有产品正面实拍足够时直接用原图。为了“准备齐全”再生成背面，会增加资料中不存在的结构。只给洗发水品类，故事也没有跨段固定包装的需要，不必先设计具体 SKU。

图的格式由来源和用途决定。原生 PNG、JPEG、WebP 等保留实际格式；派生边界通常选无损 PNG；alpha 有用时保留，不一律转 JPEG。下游只收某格式时另做有记录的转换，保留原件。

### 每张图的职责要落到消费方

输出职责含 `purpose/provides/does_not_provide/scope/consumer_job_ids`。例如身份图提供脸型、发型与本次固定眼镜，不继承背景、光线和姿态；如果本片固定服装也由它提供，就不能又声明“服装不继承”。

输入图另给 `input_bindings`：`asset_id/order/role/provides/does_not_provide/priority/must_attach`。`order` 是准备提交的附图顺序，从1开始。实际调用记录另写实际位置；没有调用不能说已附图。

多图先分职责：图1脸与发型，图2新外套，图3空间。图2不能又声明“保持图2的脸”。冲突先去掉无用图或指定明确的主次，不把“保持所有参考”当解决方法。附图数量不决定成图人数。

## 二、角色图按后续可见范围制作

近脸对白主要需要脸、发型和必要上身；跑动、服装轮廓或鞋参与识别才需要全身。不要将85mm、膝上、全身、3/4视角同时作为所有任务默认。透视和裁切由需要看清的特征决定。

把稳定身份与临时造型分开：

- 稳定项：少量关键脸型、发型、年龄感、身形比例和明确识别点。原创设定可以决定；来源不可见部分不猜。
- 临时项：本段衣服、表情、姿态、背景、光线。用户明确要全程固定时再升为固定项。
- 主身份来源保持可追溯。上次生成的变体不能自动替换用户原图，也不能因为“最新”变成身份主图。

身份卡用可读的中性姿态与简洁背景，脸和必要服装不互相遮挡。光线保留脸部起伏和轮廓；不为了“高级”制造深暗半脸、浓雾或强运动模糊。需要多个角度时说明每个角度补什么，增加角度本身不保证一致性。

原创人物提示词例：

> 制作一张供后续近景对白使用的单人身份参考。原创成年女性，短直发至下颌，偏圆脸，细框圆眼镜；穿浅灰棉质上衣。本次固定脸型、发型和眼镜，上衣只用于当前场景。平视胸像，头部与双肩完整，面向镜头，神情平常。浅灰背景，柔和侧前光，脸部两侧均可读。图中不安排剧情动作、其他人物或显示文字。

此例是创作意图，不是实测身份，也没有承诺生成后相似度。用户给实拍且要求参考它时，实际图必须进入调用；不能只描述照片后做纯文本生成。

## 三、产品与空间图保留可证关系

### 产品

先保轮廓、比例、接口、盖/泵结构、接缝及标签所在面。透明物体靠透射、折射和边缘反射读形；磨砂塑料靠宽软高光与柔和透光读表面，不用同一套“镜面超精细”词。

原图看不见的背面、内部、精确尺寸保持未知。用户授权原创通用瓶可设计，但登记为虚构外形，不能升级为特定品牌资料。精确 logo、中文标签、认证与参数优先保留真实原图或已授权排版资产；生成参考不能证明文字准确。

为看轮廓，让主体与背景有可读分离；为看表面，光源要使表面响应可见。是否需要棚拍多灯、接触阴影或侧面，由这次目的决定。不要无条件加烟、霓虹、悬浮和旋转。

### 场景

只有跨机位、走位或道具关系难描述才建空间参考。写固定地标、门窗方向、地面/台面支撑、可走路线、机位方向和光向。复杂关系优先俯视平面图；漂亮空房间不能替代明确的台面与人物位置。

俯视图使用一个共同坐标系，先声明上方代表什么、单位是什么；画出行动轴、相机朝向和门开范围。摄影感空间图使用一个明确机位，不能同时“正面、侧面、俯视”。平面图与摄影图如都有需要，分别声明职责。

风格参考只传递选中的笔触、线条、材质响应、色板或摄影处理，不默认继承人物、字样和道具。用户要求某种画风时保留它，不能清理提示词时统一改成写实。

### 精确色卡

`route=deterministic_palette/purpose=color_palette/implementation=palette_png` 输入spec含look_id/name/palette/canvas_px，每色有name/hex/role/weight，2–8色相对比例合计1。可从当前visual_design.looks某look正常化；spec只是绘制副本，不能私自改另一套颜色。sRGB hex仅控制色块及代码样式，不保证生成片同色差。

在MA授权工作区用预装Pillow和实际字体运行本技能的`scripts/palette_png.py --spec ... --output ... --font ... --evidence ...`。PNG放references，输入spec/脚本副本/字体留source/references，测量放source/evidence；输出实际尺寸、哈希和每个色块中心像素。固定依赖在Environment创建时准备，制作不安装包，不在只读技能目录写缓存，不本地绘制替代MA。

此相对入口仅相对于本SKILL.md所在目录解析。直接使用上面的正常参数，不为首次调用另读脚本或运行--help；不能将palette_png.py移接到消费者的技能目录，也不靠猜路径寻找它。消费方获得的是本次真实PNG路径、palette_spec和测量，生产入口的所属目录不随消费者改变。

色卡消费者明确是主视频或身份/场景图，附图说明“仅参考色彩与明暗，不出现色块、hex标签或分栏版式”。consumer_job_ids与真实附图/输入一致；没有实际消费不能声明风格已生效。代码消费者用精确hex传入材质/CSS并登记，不把色卡贴进最终叙事画面。

## 四、边界图保留真实来源，状态另记意图

边界需求写清：目标起点或终点、主体位置、身体/头部朝向、握持手、道具状态、地标、光向、机位与画幅。不要只写“保持上一镜一样”。

前段真实视频可用时，抽指定帧，保留像素派生关系；不要先重绘一张“差不多的最后一帧”。前段未产出，依赖没有满足，本 job 为 `blocked`，其他不依赖它的参考仍可继续。

动作参考能同时看清道具、接触面和反馈路径时，优先改变机位、物体间距或手势来锁定这些关系。商品图负责外观，动作初态图负责当前摆位。连续接镜使用实际采用区间的最后显示帧，来源记录由 Seedance 技能的 `extract_used_boundary.py` 提供。

抽帧以实际显示帧和 PTS 定位。目标 `[0,192)` 的结束边界192不对应一幅采样图；最后采样帧是191，但只有源映射已确认才可用源191。源有裁切、转速或不同帧率时不能照抄目标索引。

`derivation` 保存 `source_asset_id/source_sha256/operation/source_locator/crop_rect_px/color_transform`。定位器含 `frame_index/pts/time_base/source_seconds`，未知值为null；源秒数说明零点。VFR不以平均fps推算源帧。

导演的状态文字不能证明抽中图真的符合那个状态。此处只核对源定位和请求登记，`visual_review=not_requested`。外部已观察报告可以引用为原源证据，但不能扩大到新生成图。

下游有专用边界字段时按当前定义绑定；只有普通图片参考时只能表达边界意图。不给固定 `ratio=auto`，不写“首帧锁定、无缝延长、严格匹配已保证”。

## 五、简笔运动板把关系实际画出来

按行动阶段决定格数，不固定6–9格。三格可说明出发、中央保持、返回；拿杯需要伸手、握持、抬起、放稳四格。每格一个清楚状态，箭头表示接下来或本格内发生的路径，明确哪一种。

运动板用简单轮廓、少量编号、可辨箭头与接触标记。人物箭头、物件箭头和镜头箭头用不同线型或颜色，并给图例；不靠箭头数量营造运动。镜头不动就写固定，不画假相机轨迹。

`sketch_spec` 含 `canvas/layout/panel_space/legend/panels`。每格含 `panel_id/local_frames/action/objects/arrows/contacts/camera_note`。坐标为该格内0–1，左上(0,0)，x向右、y向下；局部帧属于当前生产组，不冒充真实源时间。

对象含 `object_id/shape/at/size/label`；`at`为对象中心，`size`为宽高，水平线的at为线段中点。`shape` 使用实际绘图实现能解释的简单轮廓。箭头含 `owner/from/to/path/direction/label`，`path=straight/arc`，弧线给控制点；接触含 `at/object_a/object_b/event`。无接触可空，不为几何移动编接触。

绘制时先画台面/地标，再对象，再轨迹、接触符号和短标签。字体必须来自真实文件或当前已确认字体，编号与箭头由代码确定。保留 SVG/Canvas 源、PNG和面板数据。只交面板JSON、口述“箭头已画”或未导出的SVG，均不算可供工具消费的PNG。

拿杯例：右手从杯柄旁向杯柄移动，握住后杯底离开台面，杯与手共同下移，杯底接触台面后手松开。若第四格要求放稳，不能画手已离开而杯还悬空。

## 六、提示词与真实请求分开

提示词按“用途→主体或冻结状态→必要空间/光/材质→实际图N职责→本次限制”写。每条信息只占一个主要位置，不反复换词强调。保留本次唯一的细节，删掉历史失败对象和无关默认场景；实际用户锁定文字单独保护。

生成前读取当前会话工具定义，确认输入形式、参考槽位、比例/尺寸、输出形式和路径规则。ratio从当前完整允许值中选择，不凭目标构图发明比例，也不把string类型当任意字符串。内部的 `route/purpose/priority/target_spec` 不是原始API字段；不发未声明的seed、weight、identity_lock或negative_prompt。

归一化请求保留全部设计，`actual_call` 保存真正提交的字段、工具标识、定义证据、回执和实际附图。不能用示例snapshot证明当前能力，也不能把准备好的JSON当已调用。

正式image_generation外呼按[当前请求检查教材](references/request-preflight.md)保存当前可读定义、完整`definition.json`记录、normalized和纯actual，直接执行自带`scripts/preflight_media_request.py --tool-name <真实工具名> --definition <完整定义记录> --arguments <纯actual> --report <新报告>`。定义顶层三字段与嵌套`input_schema`均保全；ratio的完整enum与参考数量上限来自本会话真实定义，历史例子不当当前能力。读取通过报告后另核逐字要求、图N顺序、职责、输入哈希和输出范围，再把同一actual对象原值提交。报告绑定当前字节；参数或输入改变须新版本重审，不能先生成再补前置通过记录，也不现场重写同用途检查脚本。

派生和代码画不必外呼图像模型，登记真实操作、命令或源文件。真实错误保留原始证据，策略拒绝记录而不绕过；不在本技能中添加失败处理、自动重试或兜底分支。

## 七、输入、产物与完成状态

自然语言可以正常化为以下独立请求。`task_id/output_dir/job`必选；`plan_path/capabilities_path`可选null；`assets`缺省[]，`retry_budget`可选null。

```json
{
  "contract_version": "a2v.reference-request/1",
  "task_id": "char_reference",
  "output_dir": "/mnt/session/storage/tasks/char-reference",
  "plan_path": null,
  "capabilities_path": null,
  "retry_budget": null,
  "job": {
    "job_id": "ref_a", "route": "image_generation", "purpose": "character_identity",
    "output_asset_id": "char_a", "consumer_job_ids": ["video_a", "video_b"],
    "intent": "同一原创人物供两个近景对白段使用",
    "provides": ["脸型", "下颌短发", "细框圆眼镜"],
    "does_not_provide": ["背景", "光线", "姿态", "跨场景服装"],
    "scope": "人物A的两个近景对白段",
    "target_spec": {"ratio": "3:4", "width": null, "height": null, "alpha": false},
    "input_bindings": [],
    "instructions": "按第二节原创胸像示例制作",
    "derivation": null, "sketch_spec": null
  },
  "assets": []
}
```

`purpose` 取 `character_identity/product_identity/scene_space/style_anchor/first_frame/last_frame/motion_storyboard/color_palette`。`route`取第一节六类；数组为真实ID或字符串。资产输入含 `asset_id/kind/path/sha256/source/authorization_ref`，哈希未知可null但执行前应实测。`derivation/sketch_spec`依路线必需，色卡另有palette_spec（上述spec），其他路线可null；独立原创建图无需假造输入资产。

输出只需要 `reference-result.vNNN.json`、`reference-notes.vNNN.md`、`current-reference.json`，以及本次真实生成/派生图和必要源。版本递增，旧文件保留。请求、回执、日志实际产生才登记，不造五份空报告。

真实图放`output_dir/references/`，版本原图/可编辑简笔板放`source/references/<job_id>/`；结果/指针放`source/results/reference/<job_id>/`，请求/回执放`source/requests/<job_id>/`，测量/定位证据放`source/evidence/<job_id>/`。单步人读说明写`reference-notes.md`，完整任务并入交付说明。示例里的media路径是旧/1教学位置，新的实际调用按上述目录，由调用者传入，不能再把全部JSON放输出根。

结果合同固定 `a2v.reference/1`：

| 顶层字段 | 形状与含义 |
|---|---|
| `task_id/result_version/status/example_only` | 字符串/布尔；状态 `prepared/complete/partial/blocked/failed` |
| `requested_job` | 完整本次job，不依赖旧计划才能看懂 |
| `input_assets/input_bindings` | 真实源登记与计划附图职责，缺省[] |
| `actual_call` | null或`{tool_name,schema_ref,arguments,receipt_ref,attachment_bindings}`；敏感鉴权不入记录 |
| `operations[]` | 派生/复用/绘制的`operation,input_asset_ids,source_ref,log_ref,status` |
| `assets[]` | 输出`asset_id,path,source,sha256,bytes,width,height,format,has_alpha,derivation,provides,does_not_provide,scope,consumer_job_ids,technical_checks,visual_review` |
| `errors[]/unresolved[]` | 错误`code,message,affects,retryable`；未决`description,affects,required_before` |

`assets[].source=existing/derived/generated`。`technical_checks`含 `exists/decodable/metadata_recorded/request_binding_consistent`，值为布尔或未测null；需要时附尺寸/alpha对比详情。像素方差只是统计，不自动将白底线稿判为空图，不证明主体存在。`visual_review=not_requested`。

`complete`需要本次资产真实可访问、可解码、尺寸/格式/哈希已测且引用一致；还需必需请求文本检查完成。生成画面内容仍未审查。准备阶段路径为null，预期位置放 `planned_path`，不把未来文件登记成现有资产。

### 完整结果例：身份图请求已准备，尚未调用

以下是教材，工具未知、未生成、未测量。为避免重复，上例job在本例完整重新保存。

```json
{
  "contract_version": "a2v.reference/1", "task_id": "char_reference",
  "result_version": "v001", "status": "prepared", "example_only": true,
  "requested_job": {
    "job_id": "ref_a", "route": "image_generation", "purpose": "character_identity",
    "output_asset_id": "char_a", "consumer_job_ids": ["video_a", "video_b"],
    "intent": "同一原创人物供两个近景对白段使用",
    "provides": ["脸型", "下颌短发", "细框圆眼镜"],
    "does_not_provide": ["背景", "光线", "姿态", "跨场景服装"],
    "scope": "人物A的两个近景对白段",
    "target_spec": {"ratio": "3:4", "width": null, "height": null, "alpha": false},
    "input_bindings": [],
    "instructions": "原创成年女性，短直发至下颌，偏圆脸，细框圆眼镜，浅灰棉质上衣；平视胸像，浅灰背景，柔和侧前光，面部均可读，单人无剧情动作和显示文字。",
    "derivation": null, "sketch_spec": null
  },
  "input_assets": [], "input_bindings": [], "actual_call": null, "operations": [],
  "assets": [{
    "asset_id": "char_a", "path": null,
    "planned_path": "/mnt/session/storage/tasks/char-reference/references/char-a.png",
    "source": "generated", "sha256": null, "bytes": null,
    "width": null, "height": null, "format": null, "has_alpha": null, "derivation": null,
    "provides": ["脸型", "下颌短发", "细框圆眼镜"],
    "does_not_provide": ["背景", "光线", "姿态", "跨场景服装"],
    "scope": "人物A的两个近景对白段", "consumer_job_ids": ["video_a", "video_b"],
    "technical_checks": {"exists": null, "decodable": null, "metadata_recorded": null, "request_binding_consistent": null},
    "visual_review": "not_requested"
  }],
  "errors": [],
  "unresolved": [{"description": "尚未读取执行会话的真实图像工具定义并提交", "affects": ["ref_a"], "required_before": "generation"}]
}
```

可读说明写用途、真实源/输出、消费方、实际路线和未核项；准备例明确“身份图未产出，不能用于两个视频请求”。`current-reference.json`含 `contract_version/task_id/result_version/result_path/notes_path/status`，指向同版文件。

另外两种单步处理：已有产品图走reuse，保留原哈希且注明仅可见正面；已有前段视频走extract，登记真实源定位，后段只引用抽出的实际边界资产。四格拿杯的完整面板设计见 `examples/cup-storyboard.json`；它是绘制输入教材，图像需在正式执行时实际输出。

完成意味着下游已拿到所需的可追溯图像，或明确知道哪个依赖仍缺失；不由“写了提示词”和“字段齐全”推导生成效果成功。

## Optional reference experience

Optional: when relevant, consult the notes in `References/Experience/`. These notes do not change the Skill's required workflow or acceptance criteria.
