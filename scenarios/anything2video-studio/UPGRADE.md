# Agent升级：Workflow2

2026-11-21。Workflow2在Agent version7、film-production Skill version5实施；当前部署Agent version10、Skill version6，保持原Agent ID、8x环境、Seedream/Seedance生成绑定。Agent10主循环改用平台原生Seed Evolving；旧会话与验收记录保留原模型与语义。

## 已实施

- **实体/参考/动作契约。** 注册稳定实体ID、身份版本、观察到的locked_features、证据图和逐维reference_bindings。唯一参考权限、motion donor禁止覆盖身份、依赖DAG、动作起止/接触/关键可见阶段都有确定性检查。预检实际读取已发布图片的SHA并解码；未观察关键部件不能声明通过。
- **预算与版本。** revision/expected_revision防过期写入，总图像/视频调用跨改计划和新任务名保留，不允许降级workflow绕过控制。计划可通过已发布JSON文件名/SHA提交，减少重复大对象。
- **真实参考对照工具。** 新增review_reference，读取当前session内注册的候选视频和实体参考图片，按配置分段覆盖，不再固定31秒或咖啡机主题。缓存绑定实际字节、职责和任务；超出覆盖预算报错。原始模型输出保留，视觉-only的音频/工程包判断不作为视觉缺陷。
- **采用闭环。** 新增commit_edit，核对candidate/base/edit资产ID、实际源SHA、审核可用区间、关键阶段的观测时间与当前参考审核。返回edit_commit；交付需匹配实际控制器接受记录。包内资产字节与提交编辑内容再独立校验。
- **共享时间线与多轨声音。** compose.py支持playback_rate、明确freeze_tail_frames，以及audio_tracks。原声音轨继承视频裁切/速率/目标区间；音乐、对白、环境、SFX可独立配置gain、fade、loop、相对帧音量曲线和ducking。stem不能与已包含的源重复混合。输出mix receipt记录实际输入哈希与映射。
- **编码峰值修正。** 独立试用发现尖锐原声AAC编码后的真峰值超限。加入延迟补偿、关闭自动增益的-4dB样本峰值限幅，随后仍由实际成片测量决定是否通过；没有用波形代替声音语义审查。
- **按需Skill读取。** 新contract/timeline-audio模块集中规范，保留通用制作路线与广告专用profile，不将资源集合全部加入上下文。

## 实现入口

[production_contract.py](skills/film-production/scripts/production_contract.py)、[production_gate.py](skills/film-production/scripts/production_gate.py)、[session_artifacts.py](skills/film-production/scripts/session_artifacts.py)、[参考审查](skills/film-production/scripts/review_reference_consistency.py)、[合成器](skills/film-production/scripts/compose.py)、[混音器](skills/film-production/scripts/audio_mix.py)、[新契约](skills/film-production/references/contract.md)、[共享时间线](skills/film-production/references/timeline-audio.md)。

## 验证与实际边界

26项回归测试通过，包含真实调速/裁切编码和原声时间映射、独立音乐/loop/envelope/ducking、长于31秒的分段参考输入、范围外模型判断隔离、候选/哈希/修剪观测拒绝、过期revision及新任务名不能重置总预算。Skill规范校验和Python编译通过；云端audit匹配本地。

独立、无网络的10秒素材试用在/tmp完成，成功规划、选择、编码与测量；它正确保留未试听与遮挡问题，未伪造云端参考审核或edit_commit。此试用不等于完整线上验收。

线上Workflow2验证使用既有参考图、按键/出液素材和测试音乐，图像/视频生成预算均为零。Agent完成输入及动作帧检查后，主模型制作请求遇到provider错误；整个session日志记录7次模型请求失败，初次运行和同session恢复两轮重试耗尽。简短文本、内嵌参考图、MA工具返回图片URL的独立请求均成功，但完整制作请求的根因尚未定位。该session保留为sesn-20261121075807-6qly593wgn；尚未走到计划提交、真实reference review、edit_commit和完整交付，因此线上验收未通过。具体记录见[upgrade-verification.json](acceptance/upgrade-verification.json)。此次升级不能据此宣称新的端到端影片已验收成功，也不改变旧复杂广告的失败结论。

本次不改变主模型或生成供应商，不接Gateway，不复制整套上游pipeline/UI，不安装HyperFrames/Remotion。它们仍是下一步的可选后端；字幕源时钟转换在规范中明确，但当前合成器使用显式文字cue，不包含自动ASR转录。实体scope/identity_version已成为契约，但尚未引入跨项目的集中资产服务。

这些升级提高检查、恢复和剪辑的一致性；远端生成模型仍可能发生几何漂移。严格机械证明应使用足够视角/真实素材/可控表达，不能把更强字段或审核工具宣称为模型必然成功。

## 后续项目介绍片与上下文配置

Agent7在同一个MA session制作了45秒Anything2Video介绍片，采用代码动画和原创程序配乐，完成真实计划/剪辑提交、音画审查及重放。首版偏PPT，返工版用同一brief展开分镜、进入时间线、局部替换并汇成交付。补充审查阶段provider请求重试耗尽；已下载成片保留，本地交付控制器修正标准重放入口与报告字段，并保留全部审美意见、来源限制和修正前文件。实际证据见[项目介绍片](outputs/project-introduction/run/final.mp4)及其同目录验收文件；这不是现实主体reference review或新Seedance生成一致性的验收。

Agent8仅增加较早的上下文压缩策略，阈值从平台默认192,000调整为API允许的50,000 token，云端audit匹配。既有失败session不满足升级所需end_turn条件，因此介绍片session仍使用Agent7。尚未以新会话验证压缩策略的恢复效果，不能宣称provider故障已解决。本片工程另对云端旧FFmpeg不支持的limiter latency参数作了局部兼容修正；发布Skill5本身未同步该局部修改。

## Agent9：传播方案、旁白与前端工具

用户拒收无旁白的介绍片后，确认了三类缺口：brief主动允许省略旁白，规划规则未从解释目的推导语音，前端/TTS只在候选清单里且验收主要核对自填记录。旧介绍片的技术记录保留，但其用户验收标为拒收。

新增synthesize_speech自定义工具，实际调用Microsoft Edge TTS，将MP3、规范TXT、provider-timed SRT、原始句子边界和哈希收据挂载到当前session。新增HTML/CSS/JS Chromium帧渲染器，检查实际浏览器、逆向seek确定性、本地输入、编码帧数及源码/输出哈希。介绍/教程/机制讲解默认规划实际语音，明确无旁白/音乐/静音需求仍优先。字幕按用户目标选择烧录、侧挂或不显示。

新presentation_version=1加入独立传播方案审查；commit_edit核对语音/字幕收据、完整自然速率采用、浏览器预检和前端输出。最终要求实际音轨中的语音及字幕关系证据，不以声波或文件名替代。音画工具完整结果留在缓存，传给主模型的结果不重复原始响应；低严重度审美意见不再无条件触发一轮冗长补充审查。合成器兼容旧版limiter并补偿lookahead。

32项回归通过，Skill验证和云端audit通过；真实微软语音8.832秒、两个句子边界及SRT已验证，48帧浏览器实际渲染通过。独立10秒前端/已有旁白短片技术通过，保留旧FFmpeg失败及未做听审记录。

正式介绍片已在同一个Agent9 MA session完成：HTML/CSS/JS经Chromium渲染，微软Xiaoxiao中文旁白，provider句子时间戳字幕；65.5秒、1280×720、24fps、1572帧。初稿静态构图和尾段停留经实际检查后返工，最终编辑提交为revision4。新目录解压后完整重放的MP4与交付文件SHA-256一致。本地独立检查确认解码、工程素材、源码收据、提交编辑、交付哈希及旁白审查匹配；实测−15.10LUFS、真峰−3.97dBTP。详见[正式介绍片验收](acceptance/project-introduction-narrated.json)、[成片](outputs/project-introduction-narrated/run/final.mp4)和[工程包](outputs/project-introduction-narrated/run/source.zip)。用户观看验收仍待反馈；本次未调用生图或生视频模型，不构成新生成素材一致性的验收。

本轮另发现审核切片被误当全片、返工后仍读取旧成片审查的问题。音画审查scope_version4提供完整时长和连续切片边界，明确全片约束无法在单片段证明时记录未知，不将审查切分判为成片截尾；保留旧审查及其与测量证据的分歧。produce每次下载最终文件后刷新实际音画审查，显著质量缺陷可阻止仅有技术成功的交付；新增两项回归覆盖返工字节更新和major缺陷。实际音画审查使用Ark视频/音频输入和2fps视频采样，未宣称人工试听或逐帧审核。

## Agent10：主循环切换平台原生 Seed Evolving

根据用户要求，将model配置从TokenLinks Terra替换为`{"id":"doubao-seed-evolving"}`，保留原Agent ID并更新到version10。平台返回`protocol=ark_responses`、`thinking=enabled`、`reasoning_effort=high`、`service_tier=default`；未指定外部provider或base_url。Skill6、8x环境和Seedream/Seedance生成工具绑定保持原配置。

客户端原生模型请求仅发送Ark认证，不再要求或传递TokenLinks/OpenRouter模型认证。恢复旧会话时先用Ark读取模型快照，再为外部模型会话选择对应凭据；不把旧会话改写成新模型。`--model-config`同时接受原生模型ID配置，原外部模型的端点、协议与凭据检查保留。新增四项认证回归；完整36项回归在本地默认Python解释器通过。

真实新会话`sesn-20261121132222-z7dt1txdvn`中，调用方未提供TokenLinks/OpenRouter凭据，Seed Evolving依次成功完成Bash写文件、Read读取、Bash计算SHA并利用工具结果正常end_turn。实际模型快照和云端audit均确认Agent10使用原生Seed Evolving。证据见[模型迁移验证](acceptance/seed-evolving-model-migration.json)；此前介绍片仍保留Agent9/Terra的真实来源。

2026-11-22，Agent10在同一MA session `sesn-20261121135620-lvaqignt2r`完成新版项目讲解片：新讲稿、真实微软Xiaoxiao旁白与句子时间戳字幕、HTML/CSS/SVG/JS经Chromium渲染、FFmpeg合成，79.667秒、1280×720、24fps、1912帧；无运行时subagent，生图/生视频调用均为零。实际计划和编辑提交为revision2，最终成片经整片连续区间音画分析、抽帧和独立技术/交付验证通过。新目录离线合成重放逐字节复现成片；从HTML重新渲染的命令单独提供，未宣称在新目录执行了完整前端再生成。证据见[新版验收](acceptance/project-introduction-seed-evolving.json)、[成片](outputs/project-introduction-seed-evolving/run/final.mp4)和[工程包](outputs/project-introduction-seed-evolving/run/source.zip)。用户观看验收仍待反馈，未改变复杂广告一致性验证结论。

此次生产仍需要调用方介入恢复TTS环境、稳定浏览器抓帧、规范计划与最终交付元数据；运行中反复读取契约与压缩上下文导致制作缓慢。这是有介入的端到端交付证据，不代表任意主题已验证或全流程无人干预。浏览器修正使用该影片工程内的局部renderer副本，当前部署仍为Skill6，未据此宣称公共技能已更新。

## Agent 11：恢复 TokenLinks GPT-6.1 Terra

主模型恢复为 `gpt-6.1-terra`，使用 TokenLinks Responses 和 `reasoning_effort: high`。压缩阈值为 `787500` token，按 [OpenAI 的 GPT-6.1 Terra 模型规格](https://developers.openai.com/api/docs/models/gpt-6.1-terra)所列的 1,050,000 token 上下文窗口乘以 75% 计算。

云端 audit 和新会话快照读回了 Agent 11 的模型与阈值。真实 MA 会话 `sesn-20261122132816-zruw03953k` 完成 Bash 调用、流式回复和正常 `end_turn`。牙膏广告会话继续使用创建时保存的 Seed Evolving 和 50,000 token 阈值。新阈值已通过配置检查，长上下文下的实际压缩与 TokenLinks 代理容量仍需生产日志验证。

## Agent 12：切换至 TokenLinks GPT-6.1 Sol

主模型切换为 `gpt-6.1-sol`，继续使用 TokenLinks Responses 和 `reasoning_effort: high`。[GPT-6.1 Sol 的官方 API 上下文窗口](https://developers.openai.com/api/docs/models/gpt-6.1-sol)为 1,050,000 token，75% 对应 `787500` token。云端 audit 和新会话 `sesn-20261122134551-a7fdvwf4lx` 的快照均已核对。

## Agent 13 / Skill 7：高级 Seed 工具与中文提示词

原生 GenImage、GenVideo 继续绑定既有模型。新增 `submit_seed_media` 与 `seed_media_status`，按已发布的请求 JSON 和活动计划调用 Seedream 5.5、Seedance 2.5 及 Seed3D 2.0。控制器统一校验参考、单任务和总预算，保存供应商任务 ID，转存实际素材包及哈希收据。Seed3D 重建后由 Blender 检查、布光及渲染，供转台、遮挡、动画预演或生成视频参考。可重放工程通过 source_asset_ids 追踪采用素材依赖的网格、贴图和收据。

系统 prompt、生产 Skill、引用文档和 Studio 自定义工具说明均改为中文。主模型仍为 TokenLinks GPT-6.1 Sol，压缩阈值 787,500 token。Studio Gateway 已加载新控制器。Blender 使用系统 Python 3.10，云环境补装系统 `python3-numpy` 供 glTF 导入器使用。

方舟 API 实测返回真实 RGBA PNG、含富文本 OCR 的拆层、可完整解码的 4 秒 Seedance MOV 与尾帧，以及包含纹理和材质的 GLB。Seed3D 实测发现请求顶层密度参数被按默认档处理。控制器改用文档中的参数命令，并校对返回的网格规格。Seedance 编辑、延长和 Draft 转正式已有参数校验，本轮没有为这些模式逐一生成。

真实 MA 会话 `sesn-20261122140811-n83pip5u3y` 提交并查询 Seed3D，挂载网格 ZIP 和收据。在该会话补齐 Blender 所用的 NumPy 后，实际导入 GLB 得到一个包含 50 万多边形的网格。该次提交用来验证挂载和 Blender 导入，供应商实际使用 medium。新环境会话 `sesn-20261122141807-9aijbsdm7t` 使用环境配置自带的 NumPy 1.21.5，真实导入结果为一个网格和一个材质。

修改参数编码后，方舟任务 `cgt-20261122221235-fnqsb` 实际返回 `fileformat=obj` 和 `subdivisionlevel=low`。

## Agent 15 / Skill 9：豆包语音与独立音频

新会话的 `synthesize_speech` 使用豆包语音合成 2.0 的 HTTP 单向流，保存实际音频、规范讲稿、请求和解码收据。中英文采用实际逐字时间戳生成字幕。旧会话按 Agent 快照保留原语音契约。新增 `generate_audio`，通过 Seed Audio 生成独立音频，支持文本、已发布参考音频或单张参考图。它使用首版计划的 `max_audio_calls`，采用时校验音轨角色及实际收据哈希。

保留 Seedance 中与镜头同步的可用原声。在混音时间线上保留独立旁白、对白、背景与音效轨，按实际时间剪和混。合成器增加独立的 `captions` 用于源字幕，保留短句的实际时间。循环音轨按选定源范围计算有限循环，并限制输出总时长。

真实 MA 会话 `sesn-20261122150306-p17b2cmacv` 生成、挂载并实测 4.440 秒旁白和 4.000 秒环境音。采用新版合成器混合两轨并烧录两段真实字幕，输出 6 秒、144 帧测试 MP4，完整解码通过。方舟独立音画审查识别了实际中文旁白，确认两段字幕时序匹配。77 项本地回归通过，包括此前的循环混音测试。

## Gateway：进度卡片可读性

对照 `sesn-20261122153218-5bv5hyes0t` 的真实轨迹，后台截图的四段进度文字均来自 `agent.message`。原卡片将最近 12 次工具调用置于最后一条回复之前，且不保留之前的公开更新。

卡片改为先展示最新进度、正在进行的具体动作和最近三条更新；工具明细改用飞书原生折叠面板。思考事件只统计次数，完整消息替换流式预览。修正首次恢复观察时已处理的历史进度未还原的问题，后续重连仍按事件 ID 去重。

36 项 Gateway 回归通过，覆盖流式与完整消息、空消息、工具结果关联、计数去重、失败提示、折叠明细、原卡片更新和恢复观察不重复执行工具。真实轨迹离线重放两次得到相同展示状态，保留五个公开进度节点供预览。Chromium 实际验证节点切换、工具展开与收起，以及 390px 手机版无横向溢出、优先展示优化卡片；预览内嵌带许可的中文字体。本轮只修改本地 Gateway，未重启当前进程、未发送飞书测试消息、未修改云端 Agent 或 Skill 版本；飞书客户端实际呈现仍待运行验证。见 [卡片预览](docs/progress-card-preview.html) 和 [来源与验证记录](acceptance/progress-card.json)。
