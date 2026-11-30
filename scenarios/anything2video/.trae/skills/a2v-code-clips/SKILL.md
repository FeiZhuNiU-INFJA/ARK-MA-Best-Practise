---
name: a2v-code-clips
description: 默认用Canvas、Three.js/WebGL等非Blender方式制作精准文字、二维特效、透明3D叠层和有解释用途的代码主画面；Blender仅在用户明确要求时启用。交可编辑工程与真实连续帧，按需制作代码UI设计声；不做真人表演、对白、TTS、最终合成或美学评分。
---

# 用可编辑工程做出有意图的画面

代码可增强 Seedance、用户素材和代码底片；完整制作默认从事件设计局部粒子、文字揭示、光扫或短转场等实际可见效果，优先实现能说明动作与结果的窗口。单源淡入淡出、双源方向推移、缓动叠化和过色复用[转场工程](examples/webgl-video-transition.html)及[参数和剪辑方法](references/webgl-video-effects.md)。透明粒子或尾迹交RGBA，处理底片像素的画面交不透明视频和源绑定。保完整帧与输出哈希供最终合成消费，视频特效默认无声。

Blender不是默认路线。只有本次用户明确要求时，才读取Blender专项教材并启动其构建、捕获、运动参考、预演、QA或预览；有job时核spec.renderer_request的explicit=true、source=user与user_text原文。用户未要求则从当前真实非Blender能力选择，不以需要3D、物理材质、质量或已部署推导授权，不以失败或耗时问题切换Blender。

所有新实体模型统一参考图→Seed3D，再由本技能导入、装配、材质、布光、相机与动画；适用于Blender、Three.js及其他renderer，不以脚本几何重新造主体。消费独立`a2v.mesh-asset/1`真实文件与来源，不调用模型生产技能。详见[模型导入、粒子与知识讲解](references/mesh-import-and-explanation.md)。文字、坐标轴、数学示意、粒子、轨迹和简单承影设施按解释用途确定性制作；拆解须有真实独立部件资产。知识画面每屏一个主变化，局部文字/粒子到end清退，旁白默认无逐字字幕。Blender参数模板现需显式`--mesh-result <真实模型结果JSON>`，导入资产后仍须按本次尺度和镜头完整设计。

GIS地图与地球使用预构建模块及同源静态资源，详见[GIS预装与确定性地图捕获](references/gis-browser-runtime.md)。预装库优先复用，Node解析失败先修模块根，不能默认重新安装。仅当用户原文明示安装/授权缺失包时可在本任务独立runtime目录安装精确版本并保存真实日志；不改只读挂载、预装根、冻结Environment或声音模型。地理数据图解不属于新实体建模，不能为地图坐标、地球椭球或路线强造实体模型任务。

代码主片、图层和独立声音是制作资产；已有这些资产不代表整条视频完成最后一次code2video处理。未完成整片末处理或缺真实当前回执只能交draft/片段，不能命名final或声明完整交付。

目录合同：`output_dir`由调用者传入已授权的内部制作根绝对路径；片段、图层、源帧、工程、字体、日志和结果均写这里。完整视频的基础可见outputs为剧本、导演表和final.mp4；代码片段不直接写可见输出。不自行解析环境变量、列目录或搜索任务位置。

自写场景、资产导出和辅助制作脚本，在打开每个输出文件前创建其最终父目录。Python用`Path(output_path).parent.mkdir(parents=True, exist_ok=True)`，Node用`mkdir(dirname(outputPath), {recursive: true})`；GLB、贴图、帧、JSON、工程和日志均按各自实际路径初始化，不因工程目录存在而假定资产目录存在。shell日志重定向前先创建准确父目录；不增加目录探查或失败后重跑。

制作完整落实本任务的形体、部件、材质贴图、布光、相机、文字和运动。测试、演示或模板文件不限制画面复杂度；按当前正式job显式绑定尺寸、fps、源总帧与质量设置，正常入口连续捕获全部源帧，不以耗时或测试身份降低画面要求。并行制作使用独立Session，renderer由本次具体控制问题选择。

Blender的[参数完整模板](examples/minimal-blender-scene.py)与Manim的[公开接口模板](examples/minimal-manim-scene.py)示范完整源码结构，按当前job完整设计并整体保存新版本再回读，示范几何不代替本任务产品与效果。模板的MA通过状态由本次实际结果登记，不能仅因已收录就称通过。Blender场景必须用`parser.parse_args(sys.argv[sys.argv.index("--")+1:])`，正常构建入口注入`[源路径,"--",源码参数...]`；不能解析sys.argv[1:]把分隔符当位置参数。场景参数名称来自实际源码，`--count`与`--frames`不能混用；工程保存仍由正常入口统一负责。Manim只用公开Scene、ValueTracker、Animation、run_time与当前config，不为控制帧数反复inspect或导入内部time_progression函数；由capture_manim正常入口测量真实PNG数量。

色彩直接消费整场景同版look；palette_asset_id=null合法，不因代码需要色值而要求实体色卡。广告运动消费job.spec.tempo的事件秒窗，主要动作短促、反馈紧接；不套每段短转后大部分静止的教学节奏。必要读字或结果保持才停稳，并写具体理由。

复杂打斗或走位需要运动参考时，读[白模攻防预演](references/fight-previs-production.md)。本次可以交参考视频而非主片，完整制作双人身体、手脚、刚性道具、支撑、接触、相机与全帧时钟；简洁白模是明确的参考设计，不降低正式尺寸、fps、采样或计划运动，也不替代最终真人画面。

代码主画面也必须有可辨的事件推进：例如头梁展开→独立耳罩转到佩戴角→接缝特写→合拢落稳，或瓶盖抬离→喷头露出→液体与瓶壁侧角→合盖接触。每次变化有接触或状态反馈，持续漂移的粒子、镜头慢转和微小水珠不能填满整段。5秒片尾不默认“主图渐入后保持”，应把原有故事的兑现、识别与行动句接在明确变化上；不能为了动起来捏造产品结构或把图卡当建模。

边框、圈线、文字动效和叠化默认无声捕获，保下游Seedance原声；不把真人片的开合、按压、碰撞或落稳自动转成程序拟音任务。独立代码UI确需操作反馈或用户明确要求设计声时，按[动作音效制作](references/procedural-sfx.md)执行独立WAV与映射入口，触发帧来自同版画面事件。不每帧重触发，不因有动画就强补声音。音效不是TTS、字幕或代码主画面。

接受独立视频需求、参考风格、已有模型或一个制作job。先确定观众要看清的形体、材质、关系和运动，再选择实现，搭建可编辑场景，按帧求状态并输出真实媒体。独立使用无需完整导演计划，也不加载其他技能。

本次要求画面效果观察时，实际读取生成图、源帧、连续动作窗及接点，按当前媒体哈希另存视觉结论。技术入口不代替视觉观察，未看项记pending；未要求效果观察时记not_requested。不组织自动重试或兜底。

本文列出的scripts、references、examples均相对于本SKILL.md所在目录。正文与自有教材已给正常制作的入口和参数，直接执行，不预读入口源码或运行--help；只有本次明确要求开发或修改入口源码时才读取对应脚本，不以想了解内部实现为调用前置。本技能消费调用者提供的look字段、精确色值和已有色卡资产，不包含静态色卡生产脚本；不能因制作需要色卡，就把其他来源的脚本名拼到本技能目录。静态输入资产由调用者准备并以真实路径、指纹和用途交接。

工程只用Write整体保存完整新版本；不使用Edit或Bash替换源码。同一文件的一切写入与读取按实际路径串行，不能在一批工具调用中同时修改同一文件的多个位置。一次写入前合并该版本所有设计变化，等待写入结果后Read实际全文，核函数/参数/声明、入口和文件末尾均完整，且没有重复尾段；下一次构建只引用已完整回读的版本。无读写依赖的不同工程可以并行制作。

工具只负责实现选择，质感由形体、光、材质、机位与运动共同决定。不能把一句“高级3D、电影感、丝滑”直接翻成默认球体、默认三点灯和一圈转台。

代码主片同样设计非字幕字与局部画面增强。主题标题已命名时声音解释原因/例子；字体与字形、字重、字距、版式、字面材质与运动自由设计，多个字族可有目的地搭配。遮罩揭示、字距收拢、空心转实心、压印、标记底色与一次高光只是示例，不是字效上限；当前入口未覆盖的表现可用本次实际可用代码能力实现完整工程，仍交相同资产与帧合同。原文准确、可读对比、阅读时间和避让保持明确。自有[字效方法](references/type-and-information.md)给场景适配；两侧真实源的brush_reveal/bokeh_dissolve/bloom_dissolve见[WebGL转场](references/webgl-video-effects.md)。没有内容动机不套整片同一种shader。

## 按任务读取自己的教材

本次要求精美广告、产品或FUI时，先读[画面设计与工艺](references/design-craft.md)，落实专属形体、材料反射、主体层级、中文排版与有信息的运动；实际工程必须实现这些选择，不以参数存在记品质通过。

代码主画面与透明叠层按资产职责区分；FUI、粒子、图片、设计路径或实测跟随均可输出独立RGBA。复杂三维或浏览器效果使用本技能的实际renderer，交真实透明帧清单，不在底片里烘焙字幕以替代可控层。二维实测点轨迹必须由实际底片技术测量取得，工程消费轨迹hash与时间映射；预设动画不是实测跟随。图层可全片或局部，不要求每镜加层。一般广告允许只用代码叠层；用户本次明确要求代码主画面时，才另核主画面交付。

| 制作任务 | 读取文件 | 本次要落实 |
|---|---|---|
| Blender产品、道具、空间 | [Blender制作](references/blender-production.md) | 主次形、拓扑、材质节点、反射布光、动画与渲染 |
| 浏览器三维、程序化装置 | [Three.js制作](references/three-production.md) | 坐标、几何、PBR、环境、阴影、后处理与捕获 |
| 已有商品 GLB 或授权的 Seed3D 网格 | [GLB 转台模板](examples/glb-turntable.html) | 导入实有网格，用于多角度展示、可控机位或运动预演 |
| 想要明确渲染风格 | [风格与镜头配方](references/lookdev-recipes.md) | 棚拍、暗场、玻璃、黏土、toon、线框的具体方法 |
| 商业产品质感与真人接点 | [商业产品制作与lookdev](references/commercial-product-lookdev.md) | 生成前落实形体、表面层级、反射设计与切点规格 |
| 动画轨迹、动作质感、寻帧 | [运动设计](references/motion-design.md) | 视线层级、曲线、缓动、旋转、循环和模拟 |
| Canvas、Remotion、公式、中文、alpha | [二维与文字层](references/graphics-and-alpha.md) | 排版、字体、局部时间、字形、色彩与透明 |
| Canvas2D图卡、引线与操作反馈 | [Canvas2D透明叠层](references/canvas2d-overlays.md)与[完整透明工程](examples/canvas2d-feedback-layer.html) | 整组alpha、正式像素缓存、逐帧状态与真实合成交接 |
| 点击、状态切换、掠过、接触反馈 | [动作音效制作](references/procedural-sfx.md) | 原创非语音声、固定seed、真实触发帧、48k完整WAV与独立映射 |
| 真人视频外框、圈线与无声短特效 | [外框与画面融合](references/frame-effects.md) | 按正式规格输出透明层，保护表演主体，保底片声音 |
| WebGL画面处理、遮罩揭示与短转场 | [Shader与视频转场](references/webgl-video-effects.md) | 实际双方源帧、线性色混合、明确源窗与无声画面消费 |
| Three.js材质、灯光与后处理质量 | [商业三维与透明框工程](references/three-craft-upgrade.md) | 真实微结构、面积反射、清晰轮廓、相机、确定性运动和alpha |
| 字幕动效、图片/3D叠加、模型表面贴图 | [叠层与模型贴图](references/overlays-and-surface-textures.md) | 屏幕位置、RGBA、材质/UV、图源、相机遮挡与实际消费 |
| Canvas完整工程写法 | [自足Canvas工程](examples/canvas-scene.html) | 完整版本、同版函数依赖、逐帧状态；按本job内容整体改写 |
| 透明实体工程起点 | [实体导入参数模板](examples/minimal-blender-scene.py)与[透明材质设计](references/commercial-product-lookdev.md) | 导入实际Seed3D模型，保PBR/贴图与真实厚度依据，设计反射灯和完整动画 |
| job输入、真实执行和交付状态 | [生产与结果合同](references/production-and-contract.md) | 当前环境、帧规格、技术证据与源包 |

选中的实现专项和当前风格必须读；不同时安装全部实现。执行渲染时读生产与结果合同。示例代码只教方法，正式API和依赖以执行环境为准，教材不代表已跑通。

## 一、先把需求转成画面决定

写一条视觉目标：“从正侧三分之四角看见磨砂瓶轮廓、泵口与一次短转动后的停稳”。再确定：

- **内容**：对象数量、身份、形体/文字、必须发生的变化与末态。
- **事实**：已证尺寸与结构、可用模型/图片、未知背面与虚构设计。
- **画面**：主体占幅、安全区、背景、相机形式、光与材质方向。
- **运动**：起态、有效变化、触发反馈、停稳与读图窗口。
- **生产**：宽高、fps、总帧、alpha、输出形式、工作/输出目录。

只有品类或单张正面照片时，按通用或可见形体做创作；准确背面、接口和内部需资料。解释性爆炸图只拆已知部件，未证内部不能画成真实产品。

开头直接出现主体与核心变化。快节奏通过压缩无信息入场、快速推进、清楚反馈和必要保持建立，不是所有组件都弹、所有产品都飞。

来自既有计划时执行指定实现、对象和时窗；独立请求没有实现时按下面标准选。补齐制作细节可以，改对象、数字、故事结果或删必需结构须回报。

接导演v2时，从job.spec取对象/轨迹/材料/字体/画布，job.timeline_frames确定使用窗口，segments引用shots.visual/camera，display_text取锁定文案与窗口，正常化为独立render job的spec/objects/motion/layers。没有旧production_groups也可执行；代码对象编号不是额外字幕层。底片有外部旁白时保其音声职责，不因代码输出无音轨就判全广告可静音。

job.implementation须为当前实际可执行的具体实现，并与工程一致，不能只写code2video。当前入口候选包含browser_canvas/browser_webgl/remotion/three_webgl/blender_cycles/blender_eevee/manim；这是能力说明，不是场景的唯一创意选择。shots.look_id关联色彩/光/材质方案时，按明确用途将sRGB hex转换到真实CSS或材质输入，保存实际字段与色彩通路；不要把色卡PNG贴成叙事画面。代码叠层与真人底片分开登记，不自行把Seedance真人动作改成三维动画。

实际当前片段或alpha放`output_dir/clips/`或`layers/`，可编辑工程/帧序列/版本源放`source/projects/<job_id>/`，result/指针放`source/results/render/<job_id>/`，执行命令和测量放`source/evidence/<job_id>/`。单步人读说明为render-notes.md，完整任务并入交付说明。缓存、依赖、临时帧放work_dir，完整任务源包保真正用到的工程与最终源序列，不在输出根铺JSON。

## 二、选实现时先看控制问题

| 实现 | 优先用途 | 关键代价 |
|---|---|---|
| `blender_cycles` | 仅用户明确要求：实体产品、折射、多次反射、离线真实材质 | 明确请求原文、光路时间、样本/噪声/运动模糊 |
| `blender_eevee` | 仅用户明确要求：当前能力能满足的实时3D、toon/风格化 | 明确请求原文、实际GPU、阴影/透射与节点能力限制 |
| `three_webgl` | 程序化完整三维场景、透视关系与部件动画 | WebGL与浏览器、资源ready、后处理/透明捕获 |
| `browser_webgl` | 原生GLSL波纹、光场与程序化效果 | shader编译/链接、真实context、frame/fps时钟和捕获 |
| `browser_canvas` | 二维关系、准确中文、图片图卡、路径与操作反馈透明层 | 布局与字体测量、组alpha、局部缓存与逐帧完整重画 |
| `remotion` | 多组件文字、可编辑视频版式 | 组件/props/局部时间和真实依赖 |
| `manim` | 数学符号、几何推演、公式对应 | 公式对象身份、字体/LaTeX与时间换算 |

这些实现可用于增强真人片，主画面不是唯一输出。OGL适合较小的shader工程，R3F/drei适合React三维组件，Babylon.js或PlayCanvas适合其实际场景需求，Rapier/cannon-es适合需预计算的物理运动；仅在当前预部署模块及正常入口真正支持时使用。库名记job.spec.library与工程实际导入，implementation仍为宿主browser_webgl/three_webgl/remotion等。不临时安装全部库，不凭“预装”声明各库已经验证。普通边框与短叠化无需重建整场3D。

### 当前MA的浏览器、Remotion与Manim入口

固定依赖由调用者在环境构建期准备。Agent按本job选择下面的正常入口直接制作，不以读取runtime-capabilities、确认包版本、查浏览器或字体目录作为前置步骤，默认复用预装包不重装；用户明确授权的任务依赖按本技能独立目录合同安装并继续。入口自行消费已部署的实际程序、模块、浏览器与字体配置；本次版本、帧与资源事实由真实制作回执登记。正常主片编码与RGBA测量回执均直接给`frame_manifest/frame_manifest_sha256`，下游用这两个实际值交接，不另计算同一份哈希或补编码。

当前MA中文常规字体为`$A2V_FONT_DIR/NotoSansCJKsc-Regular.otf`，粗体为同目录`NotoSansCJKsc-Bold.otf`，family为`Noto Sans CJK SC`，许可原件为`/usr/share/doc/fonts-noto-cjk/copyright`。按这些已公开的实际路径使用并登记本次真实字节，不运行fc-list、ls字体目录或环境探针找默认字体；本次用户提供的其他字体则按其准确输入路径处理。

浏览器工程的HTTP资源根由`--project-root`明确指定，HTML必须在其中。多个job共用`source/projects/fonts`时，正常capture_browser传`--project-root <内部任务根>/source/projects`，`--html`给`source/projects/<job_id>/index.html`；HTML中的`../fonts/...`由这个共同根提供。单个自足job可以不传，缺省根为HTML所在目录，此时字体/图片必须在其`fonts/`或`assets/`子目录，不能用`../`访问根外文件。宿主文件存在不等于HTTP可读；入口保资源根、加载文件和404，帧生成在资源ready之后开始。不要为每个job猜新的字体路径或放宽根外访问。

Remotion的浏览器路径与启动模式由正常入口内部加载并一同传递。完整Chromium使用chrome-for-testing；真实headless shell使用headless-shell。selectComposition/renderFrames消费同一模式，结果登记实际chrome_mode；环境构建负责启动检查，Agent不另读报告或再跑探针。

- Canvas、Three.js或原生WebGL：使用`scripts/capture_browser.py`，传`--html`完整工程、`--frames`工作帧目录、`--movie`成片段、`--evidence`、`--width/--height/--count/--fps`和`--implementation browser_canvas/three_webgl/browser_webgl`。工程在启动时设`window.a2vReady=false`；await全部图片decode、纹理加载、字体load/ready及场景对象绑定后，才设`window.a2vReady=true`。同时定义`window.renderFrame(frame)`，每次由指定帧求完整状态。入口等待该布尔标志与函数共同就绪；顶层函数声明会提前成为全局函数，函数存在不能替代资源就绪。Three模块使用导入映射`three=/_a2v_modules/three/build/three.module.js`、`three/addons/=/_a2v_modules/three/examples/jsm/`，由入口从预装node_modules受限加载；本地字体/其他资源相对工程目录。
- Remotion：使用`A2V_NODE`执行`scripts/capture_remotion.mjs <capture-request.json>`。完整Composition结构见`examples/minimal-remotion-scene.tsx`。请求对象明确`entry/composition_id/frames_dir/normalized_frames_dir/evidence_dir/bundle_dir/width/height/count/fps`及可选`input_props`；fps须正整数。完整TSX注册Composition，规格与请求一致；静态资源在entry旁的`public/`中用staticFile加载，字体用delayRender/continueRender等待。入口内部加载真实浏览器配置，bundle、选Composition、renderFrames，保源帧编号并正常化；Agent无需先读环境报告。随后用`scripts/encode_rendered_frames.py --frames <normalized_frames_dir> --output <片段> --evidence <证据> --width/--height/--count/--fps`编码并完整解码。子依赖按正常模块解析，不逐个探查esbuild、webpack或loader目录。
- Manim：使用`A2V_PYTHON`执行`scripts/capture_manim.py --script <完整源文件> --scene <Scene类名> --frames <工作帧目录> --media <工作媒体目录> --output <片段> --evidence <证据> --width/--height/--count/--fps`。当前实现是预装Cairo；Text使用实际中文family，MathTex使用预装LaTeX。构建与动画时长合计须为count/fps秒，入口按实际file_writer输出取PNG并核数量，不猜电影缓存路径。保源文件、字体、公式正文和实际帧。

入口测量仅证明真实规格、资源与完整解码。本次要求画面效果观察时，实际读取生成图、源帧、连续动作窗及接点，按当前媒体哈希另存视觉结论。技术入口不代替视觉观察，未看项记pending；未要求效果观察时记not_requested。不组织自动重试或兜底。代码画面不制作语音，独立配音使用本次已授权真实声音及映射。

Canvas/Three/WebGL的capture_browser.py可显式选择`--output-mode rgba_sequence`，不传movie，交真实透明PNG而非H.264。Blender的capture_blender.py也支持同一输出模式，不传output；工程须film_transparent=True、PNG RGBA。两者返回实际源帧、alpha数值检查与棋盘contact-sheet；棋盘不写入真实资产。默认h264主片方式及原参数保持可用。具体叠层和模型材质贴图制作读自有[叠层与模型贴图](references/overlays-and-surface-textures.md)，按本次用途选用。

经典`<script>`的顶层变量不能用`location`等浏览器已有全局名声明const/let；WebGL属性索引用positionAttribute等局部职责名称。Remotion工程可在输出目录，bundle的rootDir使用已预装的A2V_NODE_RUNTIME；webpack保留相对`node_modules`搜索以消费原生npm全局包内嵌的子依赖，并另给runtime/node_modules绝对根。模块解析与工程资源目录分别明确，不能依赖输出目录旁碰巧存在node_modules，也不为补子依赖在制作时安装包。

三球二维聚散不因“高级”升级成3D；明确折射主题不因缺环境降成平面。固定依赖由部署者在Environment原生packages与预构建中准备，默认制作不安装；用户明确授权任务包时按独立目录与真实日志合同处理。换实现会影响结果时记录修改后的规格，不静默替代。

本项目实际制作在MA，遵守调用者权限。本机稿件不是运行证据；正常制作入口登记实际执行与输出，不另开环境确认步骤。

当前环境Python统一用`A2V_PYTHON`，Chromium从`PLAYWRIGHT_BROWSERS_PATH`读取预装浏览器。Canvas正常入口为本技能`scripts/capture_canvas.py --html <实际HTML> --frames <空的新版本工作帧目录> --movie <新片段路径> --evidence <本次证据目录> --width <宽> --height <高> --count <局部帧数> --fps <源fps>`，直接使用这些参数。HTML遵守同一`window.a2vReady`资源就绪合同并暴露`window.renderFrame(frame)`，所有状态由该帧重画。入口一次捕获并编码不透明H.264，保全部源PNG、完整解码与帧数/尺寸/fps实测；同一回执给result_path、frame_manifest和frame_manifest_sha256。打包与下游直接消费这些真实字段，不为补清单再编码或另调用media_frames内部函数。透明层按自己的RGBA合同制作，不能用该H.264当alpha。环境依赖由部署配置解决，不加失败处理或兜底。

执行后台构建或渲染先核本会话Bash定义。当前MA显式`run_in_background=true`时必须同时传非空`task_description`，`description`不能代替；命令、超时和描述各保在真实调用参数中。受理后保task_id，等待完成通知再取完整结果，不重复提交。无后台需要时正常前台执行，不能给未启动命令登记工程或样帧成功。

Canvas工程以完整版本保存：先按当前规格写齐画布、常量、全部绘制函数与`window.renderFrame`，同一版本的所有调用都须有定义。修改时保旧版，整体写入新版本文件并让捕获入口读取该文件；不能用`index/split`找到两个函数名后替换其间整段源码，这会连带删除中间的绘制函数。自足示例可教完整结构，必须按本job的对象、运动、色彩和总帧改写，不能直接把教学水滴当所有广告主片。

本次工程源码修改先确定实际变更，合并到完整新版本并用Write保存，再Read实际全文；不做局部Edit、同文件并发修改或相同内容的空修改。仅查看或确认本次工程的既有函数时Read该工程源码，没有变更就直接执行下一项；这不要求回读已安装的入口实现。完整新版本交自带捕获入口，源码可读不代表已运行。

商业产品段先完成主次形、真实材质与光路、机位、字号和快速动作反馈，完整回读后正常构建与捕获。不能用更多bloom、默认球体或无目的转台替代具体设计。用户要求效果观察时按当前真实媒体给具体结论；实际调用错误保完整证据，调用者订正本任务的新版本、回读并重核后继续。

以下Blender入口只在用户明确要求时启用。当前MA的Blender使用`A2V_BLENDER`指向预装的实际二进制，直接使用下面的正常构建与捕获入口。Agent不读取初始或专项环境报告，不另启动Blender探测引擎、降噪器或色彩look。工程按实际实例设置属性，例如`scene.cycles`，不能假设`bpy.types.CyclesRenderSettings`存在。节点与动画API在正常场景构建中按真实实例处理；动态枚举为空不能证明功能缺失，也不触发额外探针。支持与产出事实由本次正常构建、全帧渲染及其实际回执记录，不用部署诊断报告充当本job的制作输入。Python构建命令带`--python-exit-code 1`。

先用自带`scripts/build_blender.py --script <完整源码> --blend <新工程> --evidence <新构建证据目录> -- <源码实际参数>`一次构建完整工程。入口保存全日志、实际退出码、.blend与project-assets.json，直接Read返回的build-result.json。再用`scripts/capture_blender.py --blend <返回的同版blend> --frames <新的工作帧目录> --output <新片段> --evidence <新捕获证据目录> --start 1 --count <源帧数> --width <宽> --height <高> --fps <源fps>`一次渲染连续PNG、编码、完整解码并产源帧清单；联系图只为索引。RGBA模式改传`--output-mode rgba_sequence`且不传--output，其他规格仍显式给出。使用A2V_PYTHON执行这两个正常入口，不裸调blender，不另写inspect/preview/渲染驱动。project源码、.blend、实际资产与正常入口保存入源包。vendor/blender/qa_check.py及build_blender_preview.py只供明确要求的专项技术回归，不加入广告制作，也不自动渲染材料/线框多视角图。

本入口统一拥有工程保存职责：完整建模源码只完成场景与资源，不调用save_as_mainfile；它通过自有`build_blender_project.py`在同一Blender进程中解析FILE贴图/外部字体的实际路径、核输入字节、pack_all、核打包字节，再保存绝对.blend路径。输入为已有.blend相对资源时用`//`明确语义，普通相对路径按此次构建工作目录解析。返回的project_assets_path指向真实a2v.blender-project-assets/1清单，不另按目录猜；原图/字体、两个构建入口和同版工程都保入源包。序列、缓存、链接库不因贴图打包自动获得齐备性，按本job实际依赖另登记。重开工程后品红标签或字体路径失效是技术失败，保事件与旧版；订正当前工程的新版本、完整回读并重核受影响依赖后继续，不伪装为美术修订。

所有renderer的工程都保完整逻辑依赖：镜头target、相机、显隐、背景、灯和动画必须在同版内可用。删除某个水花/粒子对象时整体改写该逻辑块，不能用`index`找到对象创建语句和后面的相机调用再截掉中间源码；其中可能还有镜头目标和对象显隐。执行命令不接tail/head过滤管道；正常入口会在命令退出后保存真实退出码，完整日志保在证据目录。`scripts/verify_blender_preview.py`与fixtures是专项回归入口，只在部署验证中按显式输入运行，不加入广告生产流程。

另需PNG解码序列时用自带`scripts/decode_frames.py`，它明确0起编号并返回真实frames_dir/first_file/count。检查只消费实际返回路径和编号，不能把默认1起的序列按0读。对象与运动按真实规格定位，不追加无依据的整幅像素差阈值。

## 三、形体先立住，细节才有效

从blockout开始：主形决定剪影和比例，次形决定接口与接缝，微细节决定近看表面。先给可读相机，再判断哪些细节真会入画。

倒角让实体边缘捕光；宽度依尺度和镜头决定。共面标签容易z-fighting；玻璃需要壳厚与内外表面；布尔切割保留可编辑对象。几何预算取决于轮廓和变形，不给每瓶机械分配64段，也不强制所有道具全四边面。

所有renderer的实体产品、人物、道具与复杂场景物件都先消费真实Seed3D资产或有来源的既有模型，保层级、pivot、尺度、材料与贴图分区。曲线、原始几何和挤出只用于解释图形、运动轨迹和简单渲染设施；不得重新造主体或可动实体部件。Blender对已导入模型的必要拓扑、倒角和法线订正保原件与处理记录；非均匀scale先明确处理再设计倒角距离。

形体不能靠材质掩盖：泵嘴是几何，瓶身反光是材质与光，标签是独立表面/贴图，缺失接口不是加bloom能修好。

凝结水珠按当前高度的真实外轮廓与法线放置，不在收肩/瓶颈套用瓶身固定半径。下滑每帧重求接触位置和朝向；标签表面另用实际半径，修改器后的模型用求值表面。源码中落实肩部、动作极值与末态的接触关系，不把独立悬浮意象的设计说明套给表面水珠，不另渲染检查图。

## 四、材质和光必须一起设计

给每种材质明确base color、roughness、metalness/透射、厚度、IOR和纹理职责。颜色贴图用颜色空间，法线、粗糙度、金属与AO用数据空间；不要让数据贴图被sRGB变换。

高反物在看环境。窄条亮面读曲率，黑卡/负补分开相邻反射，宽软光读磨砂表面；玻璃靠后方明暗、厚度与折射，不能靠降低opacity替代。发光不等于照亮周围，屏幕bloom不等于真实光源。

先定主光从哪里来、为什么在这里、哪一面应亮。填光负责保必要信息而不压平明暗；轮廓光只在需要分离时加。阴影负责接地和方向，AO只补近接触，不能当全部照明。

灯的尺寸改变软硬与高光宽度，距离和强度共同决定亮度。先修反射和光源分布，再加样本或曝光。避免用极亮小灯制造噪声后靠强降噪抹平产品。

## 五、机位先解释主体，再制造变化

选择观察面、相机距离、透视或正交，再定焦距/FOV与构图。距离改变透视；焦距在同一位置主要改变视角，不是“85mm天然真实”。

主体轮廓、接口与文字都要入画时控制焦面，不能一律极浅DOF。相机绕物与物体转台会改变不同的反射关系，明确谁动、谁固定；光扫过物体也须说明移动的是光。

短产品片可用“小角度揭形→材质变化→停稳读结果”，比无目的完整转一圈更集中。技术示意可以正交和干净底；真实棚拍可以透视和有来源的阴影。保主方向，避免背景和标题同时旋转争夺注意。

### 原理演示：对照证明变化，解释镜头把机制露出来

当任务要求讲清工作原理或实验结果时，先在画面设计里分清现象、改变的量、保持不变的量、真正产生结果的部件或关系。需要证明同一机位下的变化时，锁定相机、主体坐标与参照，先后只改实验规定的变量；同一镜头不暗中移动参照、放大主体或挪动被遮物。单独做剖面、拆解、底部视角或慢动作解释时，标注示意视角，把真正操作的部件露出来，画清输入→局部变化→传递路径→结果，再回到可对照的原视图。不要用效果粒子、品牌外观或字幕替代需要可见的机构变化，不把示意的夸张比例或辅助线画成实际运动。

把关键步骤各绑到一个相机位、主变化和可定位时间点：动作前、动作发生、结果稳定。计划需可指定动作所在的真实部件，剖面只用有依据的部件几何；缺内部结构资料就标「原理示意」或保留未知。复核首尾的同一参照、过程中的可见性和示意方向；并列两种视角时按同一事件时钟对应，不用后补动画改写时间顺序。向合成端交当前版本的源帧和映射，旁白说明原因，画面给能验证的变化。

## 六、运动先有节拍，再写曲线

每对象固定ID、颜色、标签、尺度与层级，标签跟随自己的对象。聚合是位置变化，不默认融合或重编号。

按“引眼→主要变化→反馈→停稳”安排强度。主动作与辅助标题错开或区分幅度；机械运动可线性，入场减速读落位，离场加速让位，弹性只在物性允许时使用。

先block关键pose和事件，再修轨迹与缓动。位置从固定起终态求值，不每次从当前点累加。旋转明确单轴整圈还是任意方向姿态；整圈不能用四元数最短路径把360°抹成静止。

fps用正有理字符串，总帧用整数，区间`[start,end)`。每帧状态由`frame/spec/seed`给出。物理或布料先从固定初态固定步长求解/烘焙，保缓存；随机粒子保seed与生死窗。不能用墙钟、CSS动画或预览播放速度驱动成片。

## 七、风格选择要能落到工程

写一条主风格与具体手段，不堆互斥形容词：

| 主风格 | 主要手段 |
|---|---|
| 干净商业棚拍 | 可读轮廓、软条反射、适量接地、受控高光、停稳 |
| 暗场金属 | 深背景、长条反射与负补、真实倒角、少量局部光 |
| 透明产品 | 实体厚度、透射与IOR、后方亮面、暗边和实际背景 |
| 黏土/柔和玩具 | 简化主次形、非金属高粗糙、宽软光、克制回弹 |
| Toon/NPR | 明确明暗分档、稳定轮廓、受控色块与有限细节 |
| 技术线框/拆解 | 已证结构、清楚层级、部件归属、标签与线条一致 |

主风格和参考冲突时保用户明确的关键项。toon是可选风格，不替代要求真实产品/真人的需求。风格配方给起点和调节方法，不提供“通用最佳”样本或灯功率。

## 八、渲染链与交付不能靠猜

正式捕获前等待资产、纹理、字体与shader就绪，确认指定帧可seek和输出通路。每帧完整设置状态、渲染、取像素；固定目标像素，不随屏幕DPR变化。后处理时间、随机和历史缓冲也纳入帧控制。

渲染到显示只做预定色彩转换，避免重复gamma/tone mapping。准确图卡使用明确显示色，摄影使用合适显示变换；不能用同一曝光要求两类颜色都精确。

透明层保独立RGBA序列或真实支持alpha的格式，声明straight/premultiplied；H.264/yuv420p不承载普通alpha。短层用局部帧和目标偏移，不填一长串空帧，不截短底片。

交真实帧/片段、配置、可编辑工程、实际依赖/字体/资产、命令与同版`a2v.render/1`结果。Blender保.blend及脚本，Three保源与捕获入口；命令未重跑不称可重建已验证。

必需检查包括帧号覆盖、真实帧数/时基、完整解码、所需字形/几何/alpha与源登记。生成画面检查记not_requested，数值通过不冒称“高端质感已验收”。静态同像素帧允许，动态产品的计划运动由完整工程落实。未生成、未测项保持null/not_run，不能交未来路径当实际片段。环境初始化报告与blender-probe等探针只保工作区，不能作为本job源资产复制或打包。

## 高品质非Blender造型与真实模型文件

本次选择Three.js产品建模、光学材质或高帧率展示时，读自有[商业Three制作](references/three-commercial-quality.md)。具体轮廓、独立部件、反射环境、接地和多机位必须落实。正常capture_browser.py可加--model-glb输出同场景实际GLB2，工程提供a2vExportGLB函数；具体合同与完整例在该教材。不用MP4或HTML冒称3D模型。未指定模型导出时参数可省。

水、清冰、玻璃或液体按商业Three教材的光学段落先设计可辨成像：附着水珠与表面接触、透明主体传递背景、冰块倒角折射、液体体积色与瓶壁区分。不要把装饰珠、乳白方块、悬空零件或纯数值材质称为真实质感。产品结构与功能状态是画面主信息，粒子与微小水珠只作辅助。

## Optional reference experience

Optional: when relevant, consult the notes in `References/Experience/`. These notes do not change the Skill's required workflow or acceptance criteria.
