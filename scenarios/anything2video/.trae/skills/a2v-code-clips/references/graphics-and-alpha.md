# 二维、准确文字与透明图层

## Canvas

左上原点、x向右y向下；每帧完整清屏和重画。save/restore隔离transform、alpha、阴影和clip，不能让上一帧残留。CSS尺寸与drawing buffer同时按目标像素配置。

图卡、引线、图片和短促操作反馈先读[Canvas2D透明叠层](canvas2d-overlays.md)，用[完整透明工程](../examples/canvas2d-feedback-layer.html)学习整组alpha、含字形/阴影边界的正式像素缓存及独立帧状态。优化复用等价绘制，不降分辨率、fps、内容或源帧数量。

文字与对象坐标来自frame/spec，编号挂自己的对象。路径有明确控制点与时窗，聚合不融合。对象数量、尺度和标签始终保存；数据类动效不插值制造未发生指标。

源PNG可直接核当前帧号与对象位置；成片解码另用明确0起编号的真实序列与映射，不默认FFmpeg首文件为000000.png。全幅平均像素差不作为通用运动通过阈值，小对象的正常运动不能因画面均值小而判无效。

### 完整源码与捕获入口

Canvas使用[自足工程](../examples/canvas-scene.html)所示的完整结构：一个版本包含画布、常量、全部依赖和`window.renderFrame(frame)`。改变画面对象或设计时，先保旧文件，合并该版本所有变化，用Write整体写入未占用的新版本文件；不使用局部Edit。同一文件的写入与回读串行，不能同时修改多个位置。写入结果返回后Read实际全文，核声明、函数、入口和末尾，再让捕获命令指向新版本实际路径。不能以两个函数名或注释为边界，用字符串切片替换跨函数区间。函数顺序之间可能存在其他被调用函数，截掉它们会在真实浏览器中产生`ReferenceError`。Remotion、Manim和其他代码工程遵守相同版本与串行写入约定。

所有动画状态从指定帧重算，绘制函数只使用同版声明的常量与参数。浏览器工程启动时设`window.a2vReady=false`，完整await图片decode、纹理、字体load/ready与场景数据绑定，再设`window.a2vReady=true`。两种浏览器捕获入口均等待该布尔标志和`window.renderFrame`；顶层function可能在异步boot前已经存在，不能只等函数或document.fonts.ready。示例是完整结构教材，不是当前job已产出或已验证的媒体。目标尺寸、总帧和用途以当前规格为准，正式媒体用自带capture脚本在MA实际生成并完整解码。

先完成同版自足工程、层级、留白、字体与运动，再正常捕获。本次要求效果观察时实际看布局、字形、alpha和连续动作，另保结论。二维表达服务信息关系，不用圆点或教学水滴冒充真实产品棚拍。

## Remotion

用当前帧与composition fps求状态。Sequence内局部帧与全局帧有显式映射，组件按对象、文字项和编辑单位组织；时间、内容、样式进入props/config。

最终动画不由CSS transition/animation、墙钟或播放速度驱动。资源ready失败保真实日志与未就绪状态，不能无限等待。普通制作按本技能公开组件模板和capture_remotion参数执行，不先检查安装版本exports或运行help。源码保实际依赖清单、字体和资源；原生npm全局预装没有lockfile时，由正常入口登记部署生成的`installed-packages.json`，Agent不把读取安装清单设为开场步骤，也不伪造lockfile。

使用[完整注册模板](../examples/minimal-remotion-scene.tsx)的接口结构组织同版工程，按当前正式规格与完整设计改写Composition和画面，再使用`scripts/capture_remotion.mjs`公开入口。该入口消费`A2V_NODE_RUNTIME`模块根和初始化报告中的真实浏览器路径；相对node_modules搜索保留包内部子依赖的正常解析。原生全局包的esbuild、webpack、loader等不一定在runtime顶层；顶层ls/grep未匹配不能证明缺依赖，不做这种制作前检查，也不逐层探查子包。模板是源码教材，当前任务的真实生成、帧数与解码证据另存。

## Manim

使用本技能[公开接口模板](../examples/minimal-manim-scene.py)组织完整工程和实际设计。`A2V_SCENE_COUNT`明确为当前源总帧，帧率从capture_manim的当前config取得，公开ValueTracker动画持续完整count/fps秒。只用公开动画接口，实际帧数由正常捕获报告确认；不为打印时间步长去inspect Scene内部实现，也不导入manim.utils.iterables.get_time_progression。模板收录状态不是MA验证结果；正式通过证据保在当前制作报告。

先定义公式项对应与条件，再排转换。自动按文字形状匹配可能把变量对应错；关键项稳定命名，明确从哪项到哪项。中文正文和数学字形分别处理，LaTeX与字体依赖要真实存在。

run_time/wait是视频时间语义；并非墙钟等待。实际输出帧数与端点须测量，不能只把秒数相加宣称精确帧。必要裁切和局部使用范围保记录。

## 字体与排版

本地HTTP按显式工程资源根解析。字体在HTML子目录时用`fonts/字体文件`；多个HTML使用相邻公共字体时，capture_browser的`--project-root`传共同`source/projects`，HTML保各job子目录，`../fonts/字体文件`才有该根内的明确含义。缺省HTML父目录根不提供相邻目录。字体与许可复制后登记真实路径/hash，不把宿主cp成功当浏览器字体加载成功。

先加载实际family/weight，再测与绘制相同字号、字距、行高、基线。`document.fonts.ready/check`只证明加载状态，完整字形覆盖另查实际cmap/授权字形；不能默默换系统字体。

保存文字原文、用途、字体文件/哈希/许可与真实包围盒。中文避免闭标点行首，数字单位尽量同组。字体尺寸以目标画幅和层级决定，不能所有竖屏固定76px。

入场可短、保持须可读，出场为下一信息让位。文字不在全程抖动或被高光遮挡；主动作、说明、角标错开强度。准确图卡色值用明确显示色空间，不盲套摄影tone mapping。

## alpha是完整通路

交独立RGBA序列或当前真实支持的alpha容器；H.264/yuv420p不能保普通透明。ProRes4444/PNG等需实际编码/解码路径确认，不按名字登记可用。

正常浏览器入口capture_browser.py选择`--output-mode rgba_sequence`，不传movie；完整工程的body/canvas背景透明。它逐PNG核RGBA、尺寸、数量、真实alpha范围与可见内容，返回源清单和仅用于观察的棋盘contact-sheet。Blender入口capture_blender.py同样选择rgba_sequence、不传output，工程提前设透明背景和PNG RGBA。默认h264仍用于不透明主片；不能用其编码结果当透明层。

声明straight/premultiplied与颜色约定：预乘RGB已乘alpha，合成再乘会变暗；错误还原/背景污染可能产生黑白边。背景透明设置、通道存在和预期区域透明分别核对。

首尾全透明、静态相同帧允许。帧号完整和alpha数值要核；“有A通道”不能独自证明目标区域透明或整个合成路径正确。

## 短层只有局部时钟

60fps的2秒层为局部`[0,120)`，放目标`[600,720)`：源0对应目标600，源119对应目标719。完整渲120帧，不补600帧空padding；保`z_order/alpha_mode/audio_policy`和目标fps。

图卡文字不是语音字幕。语音字幕必须另取真实声音内容与时间；本任务不做TTS或人物对白。短层结束后长底片和原声继续，层时长不变成整片时长。
