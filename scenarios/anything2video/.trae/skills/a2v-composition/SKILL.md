---
name: a2v-composition
description: 按既定时间线剪接实片、处理后的视频层、动态透明层和声音，人物对白默认由code2video逐句加字幕并清退，保原生声音；旁白默认无逐字字幕。交成片和真实源包，不补生成片段、改台词或做画面效果审查。
---

# 用两套时钟把已有资产组装为可交付成片

最终合成主动兑现导演的后期设计，审视 Seedance、用户素材和代码底片是否已在动作、揭示、镜间或收尾获得有效增强。锁定实际切点后核至少抽查各类已计划效果的入场、峰值和清退帧：先按源和目标映射放入像素转场/淡化并替换原窗，再叠RGBA粒子、光扫、尾迹和图卡，字幕最后；保原声、音频政策、时长与前景保护区。将实际来源、目标窗、层序、清单/视频哈希和当前整片末处理链放在正常回执或工程记录。计划或独立预览不算进片；真实底片无有效handle时缩短、改切或换有用途的前景方案，更新计划和证据，不硬拉帧或丢掉全部增强。

人物对白默认全部加后期字幕，只有用户明确关闭才省略；视频生成器不负责字幕。源画面处理层先消费，动态标题/标注随后叠加，人物逐句字幕最后烧录，保可读位置。实际source surface视频按video层消费，其RGB帧不能当透明RGBA；完整交接见[视频层](references/video-layers.md)，最终包同时登记源绑定、效果帧与合成消费。
声音和字幕分别消费：旁白默认不显示全文，export_narration_subtitles省略`--caption-policy`或给none时只保真实audio-map和空caption-map，返回ass/srt=null，不因此漏混音。用户明确要求旁白字幕才给`--caption-policy speech`。合并字幕默认排除旁白，明确要求才给`--include-narration`。人物字幕使用`a2v.native-subtitles-input/2`的cue_windows逐句局部窗，每个end清退；RMS只作源声音活动证据。无对白且未要求旁白字幕时不运行字幕烧录，encode的ASS与caption_map为null，仍完整核真实旁白混入。下面有关旁白SRT/ASS的参数合同仅用于已明确要求的字幕制作。

所有原始片、直出片和未完成最后一次code2video处理/当前核验的视频只叫draft。正常encode_final完成真实帧时间线、fps/像素、样本混音及当前字幕等处理后先输出内部draft.mp4，并保存a2v.code2video-final-pass/1回执和完整命令日志。最终发布必须给出同版code2video-result及技术/声音报告；缺失、过期或只提供原片不能叫final。完整源包可以先保存当前候选，最终final名称仅在发布门槛通过后使用；一段code主片不代替整片末处理。

当前ViewMedia可能在可见outputs产生32位十六进制文件名的媒体预览副本。正常package_source与publish_delivery入口将这些实际副本移入本任务`source/previews/platform`，保原名、字节、哈希与来源；归档在source内保它们，避免预览副本阻断最终发布。此规则只识别平台散列名媒体，不删除或移动用户制作文件、环境报告或未知文件。最终可见交付集合仍由本次显式发布选项决定。

MA真实输出根含平台维护的`.staging`目录；它不属于用户可见交付集合。正常发布入口仅将同名真实目录排除在集合比较之外，保路径及类型回执，不读取、移动、归档或删除其内容；同名普通文件/符号链接及其他未知条目仍严格检查。此目录事实已在独立MA发布回归中观察，不能因此放宽所有隐藏目录。

导演source_use.clock=planned_timeline表示目标CFR计划时间，不能直接用来裁真实摄影源帧。生产完成后读取该资产当前真实回执的fps/PTS、帧数和共同音画origin，把计划局部边界按秒映射实际源并登记actual_source与hash；若已经归一化成目标fps片段，则按那份实际片段的回执消费。例如目标60fps计划[0,270)是4.5秒，24fps真实源对应[0,108)，不是270个源帧。无实测范围不能开始合成，旁白/原生声音仍各保真实样本和时戳。

package_source的--work-dir是本次授权帧来源的根边界，可是尚未占用的路径；入口不需要在此写缓存。实际帧仍须已经存在，并逐项严格解析、核字节/hash，不因边界未创建而跳过帧验证。用户要求直接可下载GLB时，正常publish_delivery另传`--export-model-glb <本任务实际GLB路径>`，额外发布同字节model.glb并登记hash/bytes；它必须是真实GLB2，不用HTML或视频改扩展名。源包仍保工程和所有模型版本。

目录合同：`output_dir/--output-dir`由调用者传入已授权的内部制作根绝对路径，成片先在内部完成合成与核验；`delivery_dir`由调用者传入可见交付根绝对路径，完整视频默认发布script.md、director-breakdown.md、final.mp4。其余字幕、片段、声音、图层、源包、报告、索引和工程全部留内部根，供真实依赖读取。不自行解析环境变量、列目录或搜索任务位置。

自写混音、声音包络或媒体整理脚本须在首次写入WAV、映射和日志前创建各文件最终父目录：`Path(path).parent.mkdir(parents=True, exist_ok=True)`。创建另一个相似目录不满足此要求；shell重定向前先创建准确日志目录。正常公开入口按合同消费即可，不为此预读源码、探查目录或另写编码驱动。

完整广告的正常源包入口为本目录`scripts/package_source.py`，参数`--spec/--output-dir/--work-dir/--version`；实际输入见本文源包合同。单步源包只交该步真实范围，不执行此完整广告核验入口。字幕回执的`font_path`与字体报告`path`是当前source/fonts副本，不能改写为输出根fonts路径。进入执行时按本文与自有教材的完整公开参数直接调用，不Read入口源码或运行--help，不从实现或产物名推算文件名。

先锁定输入版本与实际流，再建立视觉帧、音频样本及字幕/层的源到目标映射。按计划裁切、转场、混音、贴层与编码，测量实际输出并登记完整交付。关键是每个目标时段能回查来源，声音不被静默替换，短层不截断底片，字幕不靠计划时长猜。

正式合成与技术检查在调用者授权执行环境完成；本项目该环境为MA。主控多次尝试后选定最佳可用草稿时，本技能继续完成全部既定后续字幕、信息文字、特效图层、声音及整片末处理，再核验、归档和发布；不以效果欠佳为由停在草稿阶段或提前交付半成品。技术/来源/源包通过后可带quality_note发布final，创作差距单独保partial；仅真实技术无法修复时，在全部可行后续处理完成后交真实draft并说明缺项。本技能消费主控修订后的当前计划，不自行改锁定台词，不用占位素材、未授权静音或旧成片伪造当前完成。可独立完成整片，也可只做字幕或一层叠加。

## 按剪辑难点读取自己的教材

本次要求精美广告或能力展示时先读[设计交接](references/design-handover.md)，让实际动作、视点、主文字、字幕与真实视频层沿同一观看顺序连接。它只指导本次已有资产的剪辑，不补生成、不改变锁定台词或声音来源。

最终烧录字幕、样本级混音与编码使用本目录`scripts/encode_final.py --spec <a2v.final-encode/1 JSON> --output-dir <内部新版本目录>`，按[完整音频封装合同](references/final-encode.md)组织输入，不以读取脚本源码作为每次运行的前置步骤。消费已合叠层底片、真实ASS/字体和当前audio-map；入口先制作整条48k音频主轨，再封装视频，视频filter精确裁帧而封装不用-frames:v。不要手写替代编码驱动或重复音轨探针；入口成功后按verify_final与package_source交付，编码报告不能替代主声核验。

Seedance片默认保原生人物句、环境与动作声，叠层或叠化不触发程序补声；没有核听证据不能把声点写为缺失或确认已存在。独立旁白按真实映射在允许窗口混入，不重复混已保在底片的人物声音。只有本次实际规划新增音效时另用`a2v.sfx-map/1`，encode spec填`sfx_map_path/sfx_map_sha256`；保完整WAV、锚点、显式gain_db/pan、独立SFX stem与完整主轨，语音映射和字幕保持独立。含独立音效的终片按[音效实际混入](references/sfx-mix.md)执行`scripts/verify_sfx_mix.py --final-result <编码回执result.json> --evidence <新证据目录> --work-dir <授权缓存目录>`，保源hash、stem重建和最终AAC相关性；无独立音效时不制造映射或要求该核验。实际核听/视觉同步未观察仍pending。

有声音的中间底片、叠层合成和终片均不使用-frames:v或shortest作为音画封装上限；视觉源在filter内选定准确帧窗，声音按真实源样本/时戳组织完整目标时间线。无声PNG代码片段可保原帧计数入口。字幕ASS和音轨长度已有正常入口证据时直接消费，不再运行临时探针或手写驱动重复制作。

独立RGBA叠层的正常入口为本目录`scripts/apply_overlays.py --stack <a2v.overlay-stack/1 JSON> --output-dir <内部source新版本目录>`，按[叠层合成合同](references/overlay-stack.md)组织输入，不要求每次读取脚本源码。它消费真实frame_manifest而非重新制作效果，支持多层全片/局部窗口和不同z序，保底片音频包与完整帧数。内置范围是同尺寸同fps、straight alpha、normal over；其他混合/遮挡要求须有明确实现与技术证据。overlaid.mp4为内部中间态，字幕或混音改变后仍重核当前final并按正常入口发布。

读[剪辑与声音组织实例](references/editing-and-sound-recipes.md)，确定怎样删无信息等待、保动作接触/结果、组织J/L-cut、使用叠化和处理字幕/短层。方法先由内容目的决定，再转为本文的帧、样本和源到目标映射。

输入已经足够的单步任务直接完成；不重新生成片段、旁白或参考图。字幕转写/对齐、文字排版及层消费属于当前合成范围时由本调用执行。

导演v2从assembly取视觉/层/转场与音频政策，shots.frames给目标窗口，audio_plan的typed lines/SFX/music给声源与预算；结合真实生产测量正常化为本文visual_items/audio_events等。v2 job就是单元，不要求production_groups；计划source_use不当作真实源测量。

MA的Python脚本使用`A2V_PYTHON`。旁白从当前`current-narration.json→result_path→units[].asset.path`取真实WAV，句界从同unit.alignment.segments取真实源样本，不按unit名拼目录；原稿不替代转写。代码主片由visual_items消费，屏幕图片/动效/透明3D层由layers消费，语音字幕由subtitles消费；按本次设计检查真实角色，不强制每条广告有独立代码主片。模型材质贴图已由上游渲染消费，本技能不把屏幕粘图冒称3D表面贴合。自然表达未核听单独披露，默认不阻止内容与边界合格的声音合成；用户明确要求自然度验收通过时保该必需项。

已核实旁白的SRT/ASS与音频/字幕映射使用本技能自带`scripts/export_narration_subtitles.py`，完整参数为`--result <已核实声音结果> --output-dir <内部任务根> --version vNNN --width <宽> --height <高> --font-file <实际字体> --font-family <真实family> --font-license <实际许可文件> --font-size <整数像素> --margin-lr <整数像素> --margin-v <整数像素> --mix-sample-rate 48000`。直接按此合同执行，不为取得参数预读脚本。当前MA中文常规字体为`$A2V_FONT_DIR/NotoSansCJKsc-Regular.otf`，family为`Noto Sans CJK SC`，许可为`/usr/share/doc/fonts-noto-cjk/copyright`；粗体为同目录`NotoSansCJKsc-Bold.otf`。这些是部署公开的实际资源位置，不先运行fc-list或查字体目录；正常入口读取并测当前字体字节、family、cmap及许可。按当前画幅设计字号和边距，不套用大画幅默认值。

它消费units[].asset.path与真实样本句界，覆盖全部line，保实际字体与cmap核。导出回执给出font_path、font_report_path及maps.font；字体报告的path是已经复制到source/fonts的本次字体，original_path是安装原件。混音、烧录、角色登记和打包直接消费这些真实路径，不检查或创建另一套输出根fonts路径。产品字标另用的字重也按其真实制作报告准备源副本后登记，不从文件名猜未来路径。不要现场另写make_subtitles再用源码字符串替换修时间。它只导出字幕/映射；最终混音、烧录与成片验证仍须实际完成。

每次导出以声源角色和版本共同命名：旁白为`subtitles/narration.vNNN.srt/ass`，原生对白为`subtitles/native-dialogue.vNNN.srt/ass`，audio-map、caption-map与字体报告也含相同角色和版本。同根同版本的两种角色可以并存；同角色不同版本保原字节，同角色同版本不能覆盖。多段原生片分别选择不同导出版本。消费者一律使用实际回执路径，不猜`final.ass`或无角色map路径。

成片同时含多个字幕来源时使用`scripts/merge_subtitles.py --caption-map <本次实际caption-map> --caption-map <另一个本次实际caption-map> --output-dir <内部任务根> --version vNNN`，每个当前采用来源只传一次。入口核源字幕hash、fps与画幅，保原样式、时间、line_ids和content_status，输出`subtitles/combined.vNNN.srt/ass`与合并来源映射。烧录消费合并回执的ass及真实字体目录；源audio-map仍各自保留并分别核声音，字幕合并不混音、不替代原声来源或把pending改为通过。

`--font-license`默认`/usr/share/doc/fonts-noto-cjk/copyright`，使用上述部署字体时可省略；使用其他实际字体时传其许可位置。许可路径是部署资源合同，不需要为了固定路径增加前置探测。

字体可直接来自本任务已经登记的source/fonts；旁白与原生字幕共用入口核真实字体后，同一路径或同一文件身份直接保留，不复制到自己；外部实际来源才复制归档并核字节。返回的font_path与字体报告始终指向实际使用文件，不为规避复制行为另造字体、提取TTC或换family。部署公开字体按上述A2V_FONT_DIR合同直接消费。

Seedance原生人物对白按[原生声音字幕合同](references/native-speech.md)使用`scripts/export_native_subtitles.py`。输入为`a2v.native-subtitles-input/2`，每句一个独立cue_windows，保同片连续原声与全部line_id；各句end清退，不合并为挂到片尾的对话块，不为了字幕拆生成job。窗可为有依据的planned或observed，planned只证明显示安排，不证明实际同步。入口解码实际使用窗并测20ms音频活动，输出原生WAV、逐句字幕、font_path与audio-map；RMS不分配句界，内容、实际发音与自然度未核听保持pending。

该导出的audio-map事件有`target_start_exact_s`、`source_sample_rate`、`source_samples.start/end`和`rate`，没有`target_end_s`。声段长度来自源样本差除以采样率，再按rate映射到目标；caption-map的cue另有`global_exact_s.start/end`。Read完整实际JSON与正式验证报告即可，不为打印摘要另写假定字段的索引脚本。

当前有声成片使用自带`scripts/verify_final.py`，必需参数为`--video <真实成片路径> --audio-map <真实映射JSON路径> --evidence <新验证目录> --work-dir <新验证工作目录> --count <整数帧数> --fps <有理帧率> --width <整数宽> --height <整数高>`。默认从当前声音结果的`normalized_job.lines[].display_text`按原顺序读取必说原文，不另造重复文本文件。需要显式对照时二选一：`--required-text '轻轻一放，整齐了。'`直接给单句，或`--required-text '["第一句。","第二句。"]'`直接给JSON字符串数组；已有原文JSON文件则用`--required-text-file <真实JSON文件路径>`。`--required-text`是内容而非路径，两参数互斥。

入口区分豆包TTS2旁白映射和Seedance2.5原生声音映射，核完整解码、最终音轨非静音、当前源哈希与样本、必说句来源绑定和主声实际混入。原生映射还从原始视频重新解码同一实际源窗核WAV字节；请求原句只证明生成要求，原生内容和活动外窗精度保持pending。服务文字与混入验证不冒称独立核听，发音与自然度未核听保pending。

无必说句且保真实环境/音乐/原声音轨时，verify_final增加`--audio-policy native_bed`，`--audio-map`传`a2v.audio-source-map/1`；不是假的语音结果。明确用户静音时增加`--audio-policy user_silent`并传当前用户原文授权映射。完整声音政策、真实来源/样本和静音编码输入见[声音政策](references/audio-policy.md)。两分支不接受必说文本；有人物或旁白仍分别按原生/TTS映射核实际混入。完整广告不能因缺语音结果自行改为无语音。

本次明确要求草稿也加字幕时，保人物逐句字幕，有旁白启用`--caption-policy speech`与`--include-narration`；无语音用当前内容对应的场景/叙事文字，不编造语音字幕。已设计效果用真实层进入当前视频，再做整片末处理。旧draft和上一轮final的迁移、partial标注与可见发布参数见[版本发布](references/publication.md)。

所有时间计算内部可用Fraction；JSON的frame/sample须整数、fps/rate须有理字符串、秒值须有限数值，精确秒值另存有理字符串。音频、字幕、图层和timeline的每个嵌套字段都遵守同一规则；在写文件前实际序列化整个payload，不直接将Fraction/Path/NumPy标量塞进json.dumps。不得用default=str把秒值偷偷改成字符串。

## 一、选范围，再选实现

| mode | 输入和输出边界 |
|---|---|
| `full` | 消费计划与全部当前资产，交final.mp4、请求的字幕/图层、映射和真实中间态源包 |
| `cut` | 只剪接、计划转场与要求的声音，交cut.mp4；不默认添加字幕 |
| `subtitles_only` | 从已有媒体/语音与实际转写对齐交SRT/ASS及映射；请求burn时另交处理后视频 |
| `overlay_only` | 在已有底片上叠加给定准确文字/图或已渲层，保留指定原声音轨，交处理后片段与层映射 |

单步请求给真实底片、规格、输入哈希、目标范围、输出角色和声音政策即可。字幕导出不要求导演计划、渲染项目或全片源包；full任务则不能用仅有一个MP4代替中间态交付。

| implementation | 什么时候选 | 必须确认 |
|---|---|---|
| `ffmpeg` | 精确裁切、非整秒、VFR、独立声段、ASS、短alpha或多流 | 当前滤镜/编码器、真实流与timebase，明确filter graph |
| `remotion` | 组件版式、多层文字动画、未来需要可编辑时间线 | 当前API、媒体seek、帧驱动组件、编码与音频导出 |
| 当前简化合成工具的真实名称 | 合同要求恰好被本次schema完整表达 | 是否支持裁切、时长精度、原声、逐句字幕、叠层及输出 |

不固定ComposeVideo字段或整数秒限制。若本次工具确实只支持整段/整秒，就只接恰好符合的素材；不能四舍五入时间、删掉原声或换成段级字幕迁就它。记录具体选择理由与未支持项。

Remotion不自动等于更精确；它仍须有真实源时间映射和音频处理。已有稳定底片只贴一层，可用直接filter graph，不为了两秒文字搭复杂全片项目。

### 仅取件、派生版、局部制作的交付分流

- 用户只要求找回或交回已上传／已交付的同一份成片：定位用户指明的版本和实际回执，交付原件或同字节副本；交前核原始字节数与 SHA-256，写明所用版本。无需走成片制作、转码或审片入口；无法定位原件时说明缺了哪一份，不自行重做冒充原件。
- 用户只要求缩小体积或换容器等交付派生：先确认约束与当前源文件，另产派生件并核解码、时长、画幅与实际声音范围，记录父件与派生件的哈希和适用渠道，保留原始成片。没有派生授权的取件不切到这一路。
- 用户只改指定镜头、色彩或叠层：从最近的有效成片及对应源包对照列出受影响窗、底片、图层、声音、字幕和依赖。保留未受影响的素材与版本引用；只更新所需的上游资产再执行本次仍须的完整合成末处理，核变更窗及相邻接点；未变源保持同一标识，不把整片重编码误写成源资产重新生成。

## 二、先读媒体，再建时间线

每件当前资产读取实际文件/序列、哈希、流索引、codec、尺寸、SAR、rotation、色彩标签、alpha、帧PTS、视频起点、音频起点、采样率及可解码范围。保存probe和解码日志；文件名、容器duration和`nb_frames`标签不足以证明全帧范围。

目标fps为正有理字符串，如`60/1`或用户明确规格`30000/1001`。目标帧范围半开 `[start,end)`，目标第n帧时刻=n/fps。源CFR帧与VFR时间戳分别处理：

- 真CFR可用真实帧索引裁源，源帧率与目标不同时再明确重采样。
- VFR按解码PTS与真实时间基选择范围，保frame-PTS表；不能用平均fps把帧号当精确源时间。
- 保持原始展示时间关系，取共同源origin；视频和音频不能各自随意归零。
- `r_frame_rate`与`avg_frame_rate`不等只是线索，实际PTS决定是否变帧率。

先按源时钟裁，再进行约定的fps转换、目标布局与PTS放置。若先`fps`再`trim=start_frame`，这个帧号已经属于重采样后的流，不能拿原源帧号直接套。

画幅转换写`crop/pad/scale`、锚点和允许区域；禁止从横屏默认居中裁掉重要内容。rotation与SAR处理后才算目标坐标。色域、transfer、matrix和range分别确认，改BT.709标签不等于把HDR或BT.2020像素转换成SDR。

确定性图形/文字层的sRGB/RGB与摄影YUV按实际通路转换。需要准确颜色时记录转换参数；预览截图色值不能替代成片通路的测量。

## 三、连续组、切点和转场

逐镜对照导演表与本次合成回执的实际层窗。如果计划层没有进入成片或实际范围缩短，先核实并补做；若确定取消或缩短，按授权修订计划，在新增的无层时段记录对应镜头、帧窗与具体理由，再按当前计划合成。字幕、转场、转码或孤立的图层文件都不能作为该段实际用了 layers 的证据。

逐个真实镜头接点核实际转场：默认消费导演安排的源内过渡或后期源画面处理；遇到已证实更适合硬切的情况，保切点、具体理由及声音映射。handles不够先缩短有效窗或换更轻的同向/遮挡交接；确实无法兼顾时才记硬切，不静默漏掉，不改片长。源内真实过渡不重复叠加。已渲染的双源转场或单源淡色，按普通不透明视频结果映射并替换目标半开窗；同步分割原视觉消费段，不再在同一位置二次叠化。独立全画幅源处理也可按现有`source_kind=video/alpha_mode=none`局部层合同覆盖原窗，登记真正被处理的`base_asset_id`，并置于说明层之下。透明粒子等按真实RGBA消费，两类证据均保来源和帧映射、输出hash及末处理实际输入。片尾有长停留与短落暗时分开记录，保原片长、可读字幕和独立声音时钟。

导演的多条shot可以来自一个连续生产组。合成按实际clip和源区间消费，不为分镜表每行都重复切入同一段、重播同一句或归零声音。

每个视觉项保存`item_id/asset_id/producer_job_id/source_range/target_frames/rate/transform`。无转场时主画面连续覆盖目标范围；叠化窗口允许两个主画面重叠，但只有计划声明的重叠，不能将意外重复当转场。

速率 `rate=源时间推进量/目标时间推进量`，默认1。改变fps的采样不等于改变播放速度。生成片段比计划长时按已定源使用范围裁；短时不能自动冻结、循环或补黑填满，只有明确设计的静态保持/循环可使用。

逐帧切点通常需解码重编码。`-ss -c copy`可能依赖关键帧、B帧、edit list与播放器，不自动满足帧级合同；只有实际验证精度与通路都满足时才说流拷贝满足。

| 切法 | 制作要求 |
|---|---|
| cut | 前项end等于后项start，明确保留帧与声源 |
| continuous | 作为计划连续关系保留真实组；跨文件不承诺已无缝，合成不审画面效果 |
| dissolve/xfade | 预留双方handle、重叠帧与声音政策；时长已计入目标 |
| J/L cut | 声音提前/延后独立映射，不移动视觉裁切后再误归零音频 |

两段源各96帧，12帧叠化，目标长度=96+96−12=180帧；第二段从目标84开始，重叠 `[84,96)`。如果要求192帧，就需不同源使用范围或时间设计，不能额外延尾掩盖。

`xfade`所需同尺寸/格式/fps/timebase按当前实现准备。offset从累计目标帧换算，保有理精度；只保三位小数可能将切点推到下一帧。每段独立秒数四舍五入后相加会累积误差，始终从全局帧累计计算。

## 四、原生声音与旁白用样本时钟放置

为每条声音保存asset/stream/source范围/目标起点/速率/增益，背景床、对白、旁白、音效和音乐各有角色。同一句line_id只绑定一个主声源，原生对白和同内容TTS不叠说。

商品接触声以实际采用画面的触发帧对齐到源音效的突发点。Seed Audio 或已有拟音按独立 `sfx` / `ambience` 轨消费，记录真实来源和映射；生成时需要当前会话真实提供授权能力。见[按画面接触做独立拟音](references/editing-and-sound-recipes.md#按画面接触做独立拟音)。

原生音频与视频同属一个源容器，但流起点可不同。若视频从0开始、声音从0.3秒开始，分别`PTS-STARTPTS`会把声音提前0.3秒；应按共同origin和真实流起点保差。有音频早于首幅画面时，是否消费那部分按计划决定。

独立旁白消费真实已核对声段，不用其静音尾当发声时间；保来源与读法核对。按源采样率给半开sample范围，目标放置从全局时刻换算到混音采样。重采样、变速、编码延迟分别登记，不能以“统一48k”解释所有漂移。

累计目标帧 `F` 映射混音样本位置 `round(F×R/fps)`，每个边界从F重新计算。比如有理fps下每段单独取整样本数再相加会漂移；全局累计边界之差给每段长度。需要更高精度时保存实际时间戳与误差。

旁白未能容纳时返回实测冲突；不截字、不自动重TTS。人物对白变速涉及声画同步和音色，未经要求不做。明确无声音要求的非广告纯图形/单步层可无音轨，不要求以静音文件“补齐声音”。

豆包语音2.0输入消费其实际PCM工作音频、源样本和已核句界。HTTP sentence.words.startTime/endTime为秒，WebSocket以原始事件为准；读取真实字段/零点及MP3解码delay记录，绑定当前音频哈希后映射到全局，不能用提交文字或字数均分代替时间证据。内容与自然表达核对pending时保明确限制，技术产声不能替代必说句检查。

完整广告默认必须有实际非静音声音与逐字说服语音，可由人物口语、独立旁白或两者共同承担；环境声/音乐不顶替必需语音。用户明确无语音或整片静音才按原文授权处理。合成前检查语音asset/stream、内容证据和样本范围；缺声音回报具体上游缺口，不静音导出后标完成。片段无对白而外部TTS负责时，应实际混入该旁白，不能因原生a:0不存在就丢掉它。

### 混音与响度

先明确主声源和重叠政策，再进行`atrim/asetpts/aresample/adelay/amix`或等价处理。样本延迟的实际语法查当前实现，不用毫秒四舍五入造成短片累计误差。

切点需要淡入淡出时不切音节或消掉音效瞬态。原生对白/环境混在一个轨里，不能假装可只duck环境；需要降低整轨时说明影响，不能自动压低另一句必说对白。

音乐默认none。需要时在整条时间线连续铺设，不随shot从头重启。音乐不足可按授权循环点与交叉淡化设计连续床，不凭空生成；循环、音量包络和来源均保存。

人声期间降低音乐/允许的背景床，保attack、release、深度和区间。depth按实际输入决定，不固定所有轨−12dB。两个主声源同时说话且任务不允许时，先回传时间冲突，不能靠其中一个极低音量当满足。

有响度交付目标才据此处理；可采用两遍loudnorm保存第一遍测量、第二遍参数与实际处理模式，成片编码后复测LUFS/true peak。`linear=true`可能因条件不满足进入动态模式，不能仅看参数写“已线性”。短于有效测量窗或近静音要标不适用，不把环境声提到人声目标。

音频比画面长时独立裁到明确目标范围、保计划尾音；短时可让没有声源的时间自然无事件。最终mux按全片视频时长和音轨政策，不能用`-shortest`截视频来迁就短旁白、字幕或数据流。

完整有声成片的最终音轨覆盖整个视频时间线。先将master按实际目标秒数apad/atrim到全片长度，最终mux用明确总时长并让完整视频输入自然结束；仅以`-frames:v`触发编码结束可能提前停止音频包写入，即使视频帧数正确也会短尾。严格帧数由源序列/视频裁切与最终ffprobe核，不把输出帧数上限当音轨完整证明。自带verify_final核48kHz实际解码音频样本总长，与视频count/fps相比仅允许2048样本的编码padding差；超出须保实际失败。没有声源的尾段允许自然静音，但音轨时钟仍完整。

## 五、字幕消费真实声源和映射

字幕模式 `none/speech/provided_transcript`；输出形式`sidecar/burn/both`。provided_transcript只有当前真实来源、时钟和内容能回查才算语音字幕。用户指定展示文案另用display层，不冒充说出来了。

每条cue须绑定`cue_id/line_id/asset_id/stream_index/role/source_range/audio_event_id`，并保原转写与确认状态。相同字串、差不多时刻、非静音不能替代同一源声段证据。

代码语音字幕消费豆包TTS2实际服务文字、词时戳与当前WAV样本映射。已核听的Seedance人物对白按真实来源与核听标记消费。服务时戳不能独自证明实际发音；缺必要时戳或来源时按要求标pending，不按字数平分造cue。

恒速映射：

```text
target_time = target_start + (source_time - source_in) / rate
```

变速曲线用分段/积分后的实际映射表，不能给所有词套一个平均rate。段内shot不是音频新起点；同一长组的转写保原始源时戳，只在全局放置时映射一次。

举例：源声段 `[4,6)`，裁入点2秒，目标起点10秒，rate=1，字幕全局为 `[12,14)`。下一shot在目标13秒不改变这条映射。变成rate=2时为 `[11,12)`，且必须已有真实允许的声音变速。

原转写文字可按核对结果恢复正确品牌字形、规范数值单位与标点，保diff；不能用原稿覆盖漏掉的必说句。锁定句内容不符时报告未满足，合成不自行重生成视频。

### 中文字幕怎样可读

先按语义分意群，再用真实字体/字号/字距在最终目标尺寸测宽。字数只是布局粗估，不强制16字；闭标点避免行首，数字单位、姓名和否定关系尽量不拆。通常最多两行，但长句宁可合理分cue，不缩到无法读。

时间窗来自实际声段；允许少量阅读延长时记录extend及与下句/切点的关系，不能强求每cue0.8秒或一帧间隙。高节奏短句可以紧邻；不同speaker允许重叠只有任务指定布局和声源确实重叠时。

逐词高亮需真实词/字界，只有句界就只做句级字幕。不能给中文每个字平摊英语word timestamp。confidence来自真实引擎，无来源为null。

SRT毫秒、ASS厘秒与目标帧各有量化误差，保存原秒/样本边界与导出舍入规则。检查量化后cue仍非零、单调、未越界；不能为了格式过检拉长到覆盖下一句。

先定最终画幅再烧字幕，不先在小中间分辨率烧完再放大。字体保存真实文件、字重、family、哈希和许可；字体ready不等于字形齐全。文本宽度、矩形安全区与指定避让区可做数值检查，不宣称已观察画面主体是否被挡。

## 六、短透明层有自己的局部时间

消费alpha层的`source_local_frames/target_frames/fps/z_order/alpha_mode/rect/transform`。源与目标长度不相等时必须给明确重采样/速率/保持策略，不静默拉满全片。RGBA序列、ProRes4444等按真实解码alpha消费；H.264不能替代普通透明中间态。

屏幕图片层、文字动效和透明3D物件均可以走此通路，保存原图/序列与真实源清单，再按指定窗口和位置叠到底片。静态PNG保持时由明确设计的源使用与目标窗控制，不冻结无此设计的动画尾帧。3D表面标签/屏幕贴图由渲染工程的材质与UV消费，合成只消费其真实渲染结果；没有镜头跟踪或深度输入时不声称空间贴合已验证。

straight与premultiplied分别处理，预乘不能再乘一次。颜色变换、缩放与合成顺序要保边缘，不能只读“有alpha”就写无黑边。影子/matte/depth是不同通道，3D层缺必要遮挡资料时报告具体限制，不现场建模补景。

Canvas2D透明层仍消费现有RGBA序列、manifest/hash及straight/normal-over合同。上游整组opacity或光晕已预烘焙时不重复同一alpha，不把组内加色误当对底片additive，也不增加未被当前入口支持的混合模式。先核局部/目标帧窗与真实fps，完整消费源帧；用户要求观察时查看当前合成帧与连续窗口，分别记录字形、边缘、保护区和接点。

30秒60fps底片 `[0,1800)`，两秒层局部 `[0,120)` 放到 `[600,720)`：源0对应目标600，源119对应719，目标720层已结束，底片继续到1799。完整制作120幅层图，不需前600帧透明padding。

overlay结束后应pass底片、不repeat最后一幅；底片结束决定视频长度。明确`eof_action/repeatlast/shortest`及启用区间，不能沿用默认冻结层或`shortest=1`。

下面只是**未执行命令教材**。假设底片已实测1800帧CFR60、视音起点均0、30秒，选择原生a:0；层120幅RGBA直通alpha，图片编号从0开始，当前FFmpeg支持这些选项：

```bash
ffmpeg -nostdin -i base.mp4 \
  -framerate 60 -start_number 0 -i 'text_%06d.png' \
  -filter_complex "[0:v]setpts=PTS-STARTPTS[b];[1:v]trim=start_frame=0:end_frame=120,setpts=PTS-STARTPTS+10/TB[l];[b][l]overlay=0:0:format=auto:alpha=straight:eof_action=pass:repeatlast=0:shortest=0:enable='gte(t,10)*lt(t,12)'[v]" \
  -map '[v]' -map '0:a:0?' -c:v libx264 -pix_fmt yuv420p \
  -c:a copy -t 30 -movflags +faststart overlay.mp4
```

正式执行须补当前色彩通路、编码参数和真实路径；原声起点不为0则上例不能直接用。只适用于可流拷贝的原声音轨；需要混音时另映射master。命令保存不代表1800帧或音轨已测量。

贴准确文字可直接按给定文案与真实字体排版，不需要新代码片段job；复杂已渲文字层只消费，不重改文案。层顺序和字幕顺序都记录；矩形是否与指定避让区重叠可数值检查，未经媒体观察不写“没有遮挡人物”。

## 七、输入合同

`a2v.composition-request/1`统一四种模式，`task_id/output_dir/mode/implementation/delivery`必填。产生或修改视频时video_spec必填；仅从音频/已有转写导出sidecar字幕时可为null，以当前真实声源及其零点作为目标时钟，不要求画幅或fps。`plan_ref`可null；`assets/visual_items/audio_events/layers/transitions/fonts`缺省[]；字幕缺省none。

| 字段 | 结构与含义 |
|---|---|
| `video_spec` | width/height正整数，fps正有理字符串，total_frames正整数，color_policy |
| `assets[]` | asset_id/kind/path/sha256/measurements/producer_ref/source_ref；正式消费必须真实 |
| `visual_items[]` | item_id/asset_id/producer_job_id/source_range/target_frames/rate/transform |
| `audio_events[]` | event_id/role/line_ids/asset_id/stream_index/source_range/target_start_s/rate/gain_db/fades/content_evidence_ref |
| `transitions[]` | transition_id/type/from_item_id/to_item_id/target_frames/audio_policy |
| `layers[]` | layer_id/asset_id/source_local_frames/target_frames/fps/z_order/alpha_mode/rect/transform/audio_policy |
| `subtitles` | mode/output/language/transcript_ref/alignment_ref/line_ids/layout/font_id |
| `fonts[]` | font_id/path/family/weight/sha256/license_ref |
| `delivery` | task_scope=full/step，output_role/source_mode/required_outputs[] |

`source_range`统一 `{clock,start,end,rate,time_base_ref}`：clock=frame/pts/sample/second；frame和sample是整数，rate分别是源fps或sample_rate，second为null，pts为真实timebase。`time_base_ref`指向源测量或frame-PTS表。源实际起点保在measurements，不把所有源写0。

`target_frames/source_local_frames`为半开整数对象。`rate`使用明确有理字符串；`transform`保存crop/pad/scale或层坐标变换，不能只写“自适应”。audio_event的target_start_s是目标秒，保按帧换算来源；fades为源/目标单位明确的对象。

`audio_policy`对层可为`discard_layer_preserve_base`，对主项可`native/none/explicit_events`；不是同一字符串全片通用。`role=dialogue/narration/original/ambience/sfx/music`；line_ids为空只适用于无台词床/音效。

sidecar-only不排字也不烧录时fonts可空、layout/font_id可null；cue仍核内容、源定位和导出量化。`subtitles.clock_ref`可引用真实源/目标时钟映射，缺省使用已声明字幕源的显示零点；需要剪辑后的目标字幕则必须有相应实际映射。没有视频的模式不执行视频总帧、alpha或画面尺寸检查，不能凭此标缺失。

`delivery.source_mode=full_task/used_inputs/none`。完整视频任务用full_task并取得已授权全部当前中间态；单步按范围使用used_inputs或none，不能因此宣称全项目源包。

### 单步合同例：保声音，完整贴120帧层

以下prepared教材尚未有真实媒体，正式消费前必须补path/hash/probe，不可直接执行：

```json
{
  "contract_version": "a2v.composition-request/1", "task_id": "short_alpha",
  "output_dir": "/mnt/session/storage/tasks/short-alpha", "mode": "overlay_only", "implementation": "ffmpeg", "example_only": true,
  "plan_ref": null,
  "video_spec": {"width": 1080, "height": 1920, "fps": "60/1", "total_frames": 1800, "color_policy": "SDR BT.709，RGBA sRGB按实际通路转换"},
  "assets": [
    {"asset_id": "base", "kind": "video", "path": null, "planned_path": "/mnt/session/storage/tasks/base.mp4", "sha256": null, "measurements": null, "producer_ref": null, "source_ref": null},
    {"asset_id": "end_text", "kind": "rgba_sequence", "path": null, "planned_path": "/mnt/session/storage/tasks/text/frame_%06d.png", "sha256": null, "measurements": null, "producer_ref": null, "source_ref": null}
  ],
  "visual_items": [{
    "item_id": "v1", "asset_id": "base", "producer_job_id": null,
    "source_range": {"clock": "frame", "start": 0, "end": 1800, "rate": "60/1", "time_base_ref": null},
    "target_frames": {"start": 0, "end": 1800}, "rate": "1/1", "transform": {"mode": "identity"},
    "audio_policy": "native", "native_audio_stream_index": 0
  }],
  "audio_events": [], "transitions": [],
  "layers": [{
    "layer_id": "t_end", "asset_id": "end_text", "source_local_frames": {"start": 0, "end": 120},
    "target_frames": {"start": 600, "end": 720}, "fps": "60/1", "z_order": 10,
    "alpha_mode": "straight", "rect": [0,0,1080,1920], "transform": {"mode": "identity"},
    "audio_policy": "discard_layer_preserve_base"
  }],
  "subtitles": {"mode": "none", "output": "sidecar", "language": "zh-CN", "transcript_ref": null, "alignment_ref": null, "line_ids": [], "layout": null, "font_id": null},
  "fonts": [], "text_review_ref": null,
  "delivery": {"task_scope": "step", "output_role": "overlay_result", "source_mode": "used_inputs", "required_outputs": ["overlay.mp4", "delivery.md", "source/index.json", "source/maps/layer-map.json", "source/results/composition/composition-result.v001.json", "source.zip"]}
}
```

fonts=[]只表示合成消费已渲层、不现场排字；上游字体与图层来源仍应随used_inputs登记。本例不新增字幕、TTS、音乐，也不把层自带声音混入。

## 八、输出合同与交付

每次新版本目录保原件。核心结果 `composition-result.vNNN.json`、`composition-notes.vNNN.md`和`current-composition.json`；请求、命令、日志、probe、时间线、声音/字幕/层映射均独立可回查。

完整任务默认可见delivery_dir发布`script.md`、`director-breakdown.md`、`final.mp4`。本次要求可下载源包时显式--export-source-archives，要求直接GLB时显式--export-model-glb实际路径，按回执额外发布声明的真实文件。内部output_dir保存最终当前源、delivery.md、source.zip、source-frames.zip、subtitles、references/clips/narration/layers与完整source；目录仅有实际产物才创建。可见文件与内部当前版本同字节，不递归复制工作区到outputs。

飞书网关根据已登记的原片签发下载链接；原片符合上传大小限制时，同时在话题内发送原片供直接播放。

Files存储容量与Session挂载上限分别核。本次MA Session resources真实返回`file too large (max 104857600 bytes)`，故正常发布与Files导出共用96MiB分片阈值，对超过该阈值的源归档按原字节切为source.zip.partNNN或source-frames.zip.partNNN，并发布source-parts.json；小归档仍直接发布原ZIP。不能从Files文档较大的单文件容量推断Session可挂载。内部完整ZIP始终保留，分片不重压缩、不删帧、不改fps。回执逐片给顺序、offset、bytes、sha256及完整原ZIP哈希，下载后顺序拼接核完整哈希再解压。分片是正常传输合同，不重试上传，也不能解除账号整体存储额度限制。Files依据：[官方Files容量说明](https://docs.volcengine.com/docs/ark/file-api?lang=zh)；挂载依据为本次MA API原始400错误。

如调用者要求用`scripts/upload_delivery_files.py --spec <真实a2v.file-export-input/1> --task-dir <授权内部任务根> --version <未占用vNNN>`导出当前字节，入口明确使用官方Files托管存储，不传自定义tos.bucket/tos.prefix。当前账户自定义TOS曾返回active文件ID而没有download_url，该路径不算可下载交付。入口逐个保无凭证accepted回执，再查询正式`GET /files?purpose=agent&scope_id=<响应实际Session ID>`列表并核相同ID、文件名、字节与HTTPS下载地址，完整结果才可标complete。本账户POST上传与GET详情没有download_url，不能据此判上传失败；只读回查已有accepted回执用同一入口`--task-dir <任务根> --readback-accepted <实际回执路径>`，不给spec/version，不重传。真实地址不进入日志/源包，调用者从正式列表读取后即刻下载。容量错误由部署者按具体旧对象清理，不静默切换存储、不重复上传已受理文件。跨存储订正传输由调用者明确授权，并保旧ID与同字节来源，不重新生成媒体。

导出大归档时，正常入口从原文件按实际offset/bytes流式上传，不在工作盘保存分片或multipart请求体。每文件可给`accepted_receipts`对象，键为从0开始的part_index字符串，值为本任务已有accepted回执实际路径；入口先核原字节区间hash、旧回执ID/名称/大小，再只读列表复用，只有没有受理回执的区间才上传。中途真实失败由调用者订正一个新版本合同，显式绑定已受理回执与首错，不能简单重跑原上传或循环重试。结果逐片登记uploaded_in_this_version，原始整包保留并核完整bytes/hash。

机器结果/指针在`source/results/composition/`，plan在source/plans，脚本历史在source/scripts，请求/回执在source/requests/<job_id>，映射在source/maps，检查/技术日志在source/evidence，工程在source/projects。当前manifest/版本入口合并为source/index.json，delivery机器数据并入composition-result；不再强制根目录另造manifest.json、delivery.json或多份空JSON。文本/请求/字幕/映射都有独立路径，source.zip不替代它们。

单步与完整任务只列各自真实范围内必要角色并使用上述路径。不擅自改用户显式指定的输出文件名；调用者指定其他名称时照做并在索引登记。

`current-composition.json`含`contract_version=a2v.current-composition/1`、task_id、result_version、result_path、notes_path、result_sha256、status；所有路径指向已写完的同版真实记录。

| `a2v.composition/1` 字段 | 内容 |
|---|---|
| task_id/result_version/status/example_only/mode/implementation | prepared/running/complete/partial/blocked/failed |
| request_ref/plan_ref/video_spec | 当前版本/哈希和目标规格 |
| input_assets[]/visual_items[]/audio_map[]/layer_map[] | 真实资产、实际消费及源到目标映射 |
| captions | mode/output/assets[]/map_ref/content_state/alignment_state |
| outputs[] | asset_id/role/path/planned_path/sha256/bytes/measurements |
| execution/checks[]/unresolved[]/errors[] | 真实命令/exit/log与每项证据，不测为not_run |
| delivery | task_scope/required_outputs/actual_files/source_archives/completeness/blockers |
| visual_review | 当前生成画面not_requested，visual_review_ref=null；历史状态可读取，不要求补审，不由技术结果推画质通过 |

`source/index.json`使用实际输入/输出与映射、唯一当前角色和版本，不再复制一份不同形状的虚拟时间线。`source/maps/`内的timeline/audio-map/caption-map/layer-map按用到的部分独立交，cue/map绑定当前asset哈希。输出同fps的整片严格核总帧数；容器音频padding造成duration差异另解释，不能以“一帧容差”掩盖缺帧。

完整prepared结果与可读说明见 [短层结果](examples/short-alpha-result.json) 和 [消费说明](examples/short-alpha-result.md)。教材尚未执行，没有媒体文件、哈希或测量值。

source.zip是当前真实资产的副本/工程包，不替代外部字幕、请求与报告入口。full_task保存片段、参考、旁白、字体、源项目、计划、实际请求/回执、字幕/对齐、图层与命令日志；代码主片必须含真正用于编码的完整源PNG/EXR序列及帧清单、.blend/浏览器源和构建/渲染入口，不能只打包MP4和脚本。序列可单独source-frames.zip，须在source/index.json列各包内容与真实哈希；交付前检查归档实际成员覆盖当前源帧。引用受限资产不能静默丢掉，明确不可打包及其对完整交付的影响。

代码捕获入口已交frame_manifest及其哈希时，打包输入直接引用该实际清单；不为取得清单再次编码、调用编码内部函数或重渲染底片。多段/多层及保留版本清单按实际回执进入frame_manifest_paths。入口从纳入源包的真实清单和捕获回执发现源序列，遗漏任何登记序列即保真实错误并要求订正，不能以不传frame_manifest省掉帧包；package-result与source/index.json共同登记source_frame_inventory，发布按同一登记核完整性。

完整广告用本技能的正常`scripts/package_source.py --spec <实际打包JSON> --output-dir <内部任务根> --work-dir <本任务授权工作目录> --version vNNN`生成内部source.zip、可选source-frames.zip与source/index.json。保存并完整回读本次输入后直接运行上述入口与参数，不预读入口源码，不另写打包/索引脚本。公开合同已覆盖正常制作，不以想了解内部归档方式为由补读安装入口。

工作盘容量不足时，可显式追加`--archive-dir <本会话A2V_OUTPUT_DIR/source/package/archives>`，版本归档直接写本会话已授权输出存储，索引、快照与源原件仍保内部任务；结果的archive_storage登记真实边界，archives[].path给实际归档路径，发布直接消费。不要在outputs/.staging写制作归档。内部同盘默认用硬链接保不可变版本包与当前source.zip入口，TOS 挂载使用指向版本包的相对符号链接；外部输出归档不再复制回工作盘。无损发布分片直接逐块写输出存储，工作盘只保小回执，不再写一份完整分片副本；原帧、历史版本和完整画面规格保持原要求。

完成内部末处理、当前核验和源包后，直接运行本技能`scripts/publish_delivery.py --task-dir <内部任务根> --delivery-dir <A2V_OUTPUT_DIR> --script <内部版本剧本> --director <内部版本导演表> --video <编码回执实际draft.mp4> --code2video-result <当前encode_final实际result.json> --verification <正常最终核验报告> --package <正常package-result> --version vNNN`。含独立SFX时同时给`--sfx-verification <当前sfx-mix-verification.json>`。本次要求可下载源包则加--export-source-archives，直接GLB则加--export-model-glb实际路径；不先预读入口源码。入口先核正常code2video末处理的源码/输入/输出/命令/日志与同字节技术报告，通过才复制晋级final.mp4；超过96MiB的源归档正常无损分片并发布索引。无末处理或未核版本用`scripts/publish_draft.py --task-dir <任务根> --delivery-dir <输出根> --video <实际草稿> --reason <真实未完成原因> --version vNNN`只交draft并继续已授权制作，不改名冒充final。发布回执保内部source/results/composition。

发布入口的目录集合证据包含实际未声明条目的名称、类型、字节与哈希，保在内部`source/evidence/publication/undeclared-outputs.vNNN.json`并随stdout返回。它不自动搬移、删除或吞掉未知文件；实际非0保完整证据，由调用者按本合同订正并重核后继续。`fixtures/visible-delivery/run_regression.py`只供明确的MA发布路径接口回归，分prepare、真实ViewMedia、publish三步；其中人工验证条件不是生产广告或真实媒体核验，不能加入正常广告流程。

发布回执已包含本次全部声明文件的实测数量、路径、bytes和SHA256，下游直接消费，不再运行ls或sha256sum核同一批未改文件。正常源包入口已逐项核成员清单并执行整包CRC，`archives[].member_validation`给实际数量与结果。源帧包内路径从`source_snapshot.source_frames[].archive_path`取，清单成员从`archives[].manifest_members`取；不能猜`source-1/frame-000001.png`等文件名，也不再用`unzip | rg`或`unzip -t`重查未改归档。最终解码与源包成员同样消费本次正常入口实际报告；审查结论只核要求、当前绑定与已执行检查的范围，不能把已经完成的测量又设成固定后续步骤。文件、字体、音轨或其他依赖确实改变时才重查对应项。

末处理、核验、打包和发布用后台Bash时，accepted不是执行成功。完成通知后取当前task_get成功状态，Read实际stdout/stderr和入口返回的JSON结果，保原始工具调用到后台任务再到日志的可追溯链。读取回执后才交付，不能在真实结果尚未读取时先用ViewMedia打开视频。当前模型若已拒绝视频输入，视觉观察使用MA从当前成片抽取的实际关键帧图像；原成片与源包按文件发布，整片ViewMedia不作为发布必需条件。

内部导演表直接消费计划发布回执的versioned_breakdown_path与versioned_breakdown_sha256；可见breakdown_path只用于人读，不能据版本号猜内部文件。终片编码正常入口提前创建自己的输出及日志目录并保存每条真实退出码，不用shell重定向到未来目录。最终技术通过与一次直出通过分开登记；本轮首次非零、宿主错误或必要核验失败须保留，后续成片不能把失败轮改为一次通过。

```json
{
  "contract_version": "a2v.source-package-input/1",
  "task_id": "本任务ID",
  "final_verification_path": "实际已通过的final-verification.json",
  "include_paths": ["实际script.md", "实际director-breakdown.md", "实际delivery.md", "实际source目录", "实际references目录", "实际clips目录", "实际subtitles目录"],
  "current_roles": [
    {"role": "candidate_video", "path": "编码回执实际draft.mp4", "version": "v001", "dependencies": ["code2video_result"]},
    {"role": "code2video_result", "path": "当前末处理实际result.json", "version": "v001", "dependencies": []},
    {"role": "subtitles", "path": "字幕回执实际ass路径", "version": "v001", "dependencies": []},
    {"role": "font", "path": "字体报告实际path", "version": "v001", "dependencies": []}
  ],
  "frame_manifest_path": "实际代码源帧清单，未使用序列时为null"
}
```

此为字段教材，不是完成输入。include_paths只列已经存在的本任务输出文件/目录；当前角色逐项登记实际剧本、计划、请求/结果、媒体、声音、映射、字体、代码工程与正常入口，dependencies引用真实role。不对尚未产生的成片、归档或字体执行stat/ls，不按unit名拼声音路径。额外需要交付的运行入口和字体原件先按真实来源复制入source，再在本次输入登记。

完整任务必须登记同一当前candidate_video与code2video_result，candidate_video.dependencies包含code2video_result。源包入口核候选、末处理结果与最终验证视频同路径/同字节；正式发布还核package-result绑定的当前source/index.json及这两个角色。其他任务、历史结果、只改角色名或缺依赖均不能授予final资格。

入口只读取本任务输出与明确授权的work_dir源帧，拒绝环境探针/报告；核已通过最终报告与当前成片哈希、当前角色文件字节、真实帧清单及归档成员。归档前保存包内source/package/source-index.vNNN.json资产快照，不把归档自己的哈希放回归档；默认不可变源包为source/package/archives/source.vNNN.zip及可选source-frames.vNNN.zip，根source.zip/source-frames.zip为当前同字节入口；显式archive-dir时只消费回执路径。历史归档不进入新归档。新版本只要求其版本文件未占用，已有当前入口不构成失败。归档完成后包外source/index.json登记实际版本包哈希和唯一当前角色。package-result位于source/results/package，Read正常报告后直接消费，不手写重复归档检查。完成审查在发布后消费源包与发布回执，报告留内部source/reviews，不为把审查自身纳入所审包而再次归档或发布。入口不重新渲染、不改变声音或字幕、不重建验证媒体。

复现路径用包内相对路径，保真实依赖/版本和工作目录说明；原始运行日志可留实际授权路径，复现入口另做路径映射。不得打包凭据、签名链接或浏览器配置。只保存复现命令写“未重建验证”，不能声称干净环境重建通过。

## 九、完成判定与恢复

完成必须具备当前任务必需的文本/结构检查、真实媒体、完整解码、帧规格、声音政策、字幕/层映射、技术测量与所要求的源包。字幕导出单步只检查其范围，不因没有final判失败；full缺必需字幕、声段或源工程不能complete。

最终成片按当前声音政策核完整音轨与时间线；默认speech核必说原文来源/混入，native_bed核真实原声/环境/音乐，user_silent仅按明确用户原文核真实零声音。不能用单段有声证明最终mux有声。正常verify_final报告的visual_status与visual_review为not_requested，仅说明技术范围。本次独立画面和声音观察按要求另存当前哈希、真实调用与时间窗；未核项保pending，不用音轨存在或黑帧播放替代核听。字幕/字体/图层或filtergraph修改后旧final失效，须重输出并测其当前哈希；不把修改后的ASS配旧成片交完整。

| 问题 | 具体恢复 |
|---|---|
| 源资产缺失/哈希变了 | 定位asset及consumer，等待正确版本；不能改哈希掩盖来源 |
| 视频短或目标有缺口 | 列出目标缺帧和上游job；只按授权保持/循环设计补 |
| 原声被提前或覆盖 | 查共同origin、stream index、归零及mux映射；不靠整体延迟猜 |
| 字幕漂移 | 查source_in、rate、长组起点和重采样/编码时钟，重建实际映射 |
| alpha层截短/冻结 | 修eof/repeat/shortest与启用范围，保底片总帧数 |
| 准确文字不齐/出界 | 查真实字体、字形、bbox和布局，保逐字内容 |
| 必说句缺失 | 报来源与内容要求未满足，不能删除cue后写完整 |
| 只有输出标签，没有测量 | 写not_run或partial，补实际技术证据后才能complete |

合成按当前计划与真实媒体完成，不在本技能中生成媒体或做美学评分。独立效果观察按本次要求消费真实成片、动作窗与接点；技术入口的not_requested不能免除该要求。字体/层、声音或裁切改变后重输出成片并更新技术测量、依赖与哈希。源包只包含本任务实际媒体、工程、字体及制作记录；环境探针、能力报告、安装日志、依赖目录不入outputs或source.zip。

## 实际视频叠层与可下载源包

真实视频层、画中画、分屏和alpha叠化按自有[视频层合同](references/video-layers.md)用正常apply_overlays.py入口，兼容旧RGBA序列；导演层声明对应实际video_generation或code_render资产，明确源时钟、目标窗、几何、alpha与音源政策。字幕和细线不能替代有用途的层。本次要求保存可下载源包时，在原publish_delivery.py全部必需参数后加--export-source-archives，发布已核真实源归档；大归档无损分片及索引、小归档直接ZIP，回执逐项给真实path/bytes/hash及完整ZIP复原哈希，其余文件仍保内部根。默认不传此选项时保基础交付与按原片大小触发的飞书播放派生版合同。

## Optional reference experience

Optional: when relevant, consult the notes in `References/Experience/`. These notes do not change the Skill's required workflow or acceptance criteria.
