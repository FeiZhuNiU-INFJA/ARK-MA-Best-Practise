# Canvas2D：把提示、标注与反馈做成可合成的画面

Canvas2D适合屏幕文字、路径、图卡、图片、界面与短促操作反馈。它提供准确坐标、字形和逐帧控制；选择理由是观众需要看懂的信息关系。实体产品的立体结构、真实折射与空间阴影仍需对应的建模和材质实现，不能为了赶时间换成平面符号。

透明外框、圈线、字形与普通入退场默认无声，保下游Seedance原声。只有独立代码UI需要操作反馈或用户要求设计声时，才从同版renderFrame的事件取得cue，按本技能[动作音效制作](procedural-sfx.md)另交WAV与映射；捕获仍无声且确定性，不在renderFrame内播放Audio。未核听不判定原声缺音。

## 先设计层，再写绘制函数

每层确定用途、局部count/fps、目标半开帧窗、底片hash、z序、保护区及具体内容。动作反馈围绕真实接触或已给事件安排；说明文字留阅读窗；全片装饰必须说明为什么需要持续存在。设计路径不称实测跟随，没有逐帧mask时不承诺躲到手或商品后面。

[完整透明反馈工程](../examples/canvas2d-feedback-layer.html)示范1920×1080、60fps、480帧的8秒源层：两组独立反馈、中文说明、引线、局部托底及明确字幕/人物保护区。它是未执行的原创教材，文字描述原创设计，不是某SKU事实；正式制作按本job内容、底片位置、字体及窗口整体改写。需要更短的层时按导演给出的使用窗口制作全部局部帧，不用空padding填前段，也不擅自截短已定窗口。

## 确定性时钟与状态隔离

`window.renderFrame(frame)`必须能独立重画任意合法帧。位置、透明度、裁切、路径进度和粒子由frame/spec/固定seed求值；不依赖上次调用、墙钟、requestAnimationFrame、CSS自主动画或可变随机数。预建Path2D和静态排版，逐帧仍输出完整最终画布。

每帧先恢复identity transform、globalAlpha=1、source-over、无滤镜/阴影，再clearRect。各组用save/restore包住transform、clip、filter和alpha；保护区最后在identity坐标下clearRect。CSS与drawing buffer都是目标像素，devicePixelRatio不暗中改变尺寸。`window.a2vSpec`声明width/height/fps/count，正常capture核与调用规格一致；这不是更改规格的入口。

## 整组透明度要只应用一次

托底、引线、文字与光晕属于一组时，先在透明离屏画布用内部alpha绘成完整组，最后drawImage时应用组alpha。逐个原语应用入场alpha会在重叠区重复累计，形成不均匀托底或光晕。父子opacity用明确乘积；不要在预烘焙后再向合成声明同一组淡入。

缓存边界须包含实际字形墨迹、线宽、阴影偏移与blur padding。局部缓存使用正式目标像素密度；可以对准确文字/线条使用更高内部采样再下采样，不能缩小最终画布、删细节、降源fps或少出帧。缓存只复用不变的绘制结果；文字、字体、颜色、几何、尺度或滤镜改变时换缓存。动态进度由当前帧重新计算，不从累积离屏残影取得运动。

normal-over只会按RGBA覆盖底片。组内lighter可预烘焙彩色光效，但不等于消费者能对底片做additive、screen或背景模糊。RGBA输出约定straight alpha；浏览器内部预乘由PNG输出路径处理，工程不再手工把RGB乘alpha。

## 字体、图片和输出都是真实输入

FontFace使用工程资源根内的真实字体与字重，await load及document.fonts.ready后，以同一family/weight/size测量并绘制。measureText登记宽度与墨迹边界；字形覆盖按真实字体文件另核。图片await decode，保路径、hash、许可和裁切规则；不画占位图或调用未知远端资源。

工程从`window.a2vReady=false`开始，全部字体、图片及对象绑定完成才设true。按正文公开capture_browser入口选择`browser_canvas`及`--output-mode rgba_sequence`，明确width/height/count/fps，不传movie；保完整源PNG、真实manifest/hash、alpha报告、加载字节和工程。浏览器入口读取的实际Canvas buffer与context是技术证据，源码教材不是MA通过记录。

交接给合成的是源清单、局部窗、目标窗、fps、z_order、straight alpha与discard_layer_preserve_base政策。短层结束后底片和声音继续。用户要求观察时读取当前透明源、合成帧和连续动作窗，核文字、边缘、保护区与接点，按实际hash另记结论；数值通过不能代替看过画面。

## 本次Git方法回查

研读Konva的离屏组透明、Motion Canvas的缓存边界与过滤、Fabric的清屏和稳定绘制顺序；具体仓库、固定commit和文件登记在本技能`sources/git-canvas2d-adoption.json`。以上是独立方法实现，不引入这三个库，不读取或调用它们的技能；frame时钟与MA交付合同由本项目明确规定。
