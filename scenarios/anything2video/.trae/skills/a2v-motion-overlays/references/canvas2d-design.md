# 复杂屏幕层的Canvas2D制作方法

准确中文、界面卡片、路径形变和组合反馈适合Canvas2D。选择它是为了像素坐标、字形、局部运动和透明层控制；不是测试时简化制作或替代实体产品建模。内置Pillow的text/callout/panel/rule已满足需求时直接用正常render入口；复杂工程才独立实现当前可用的Canvas2D，不引用或调用其他技能。

逐层写purpose、局部帧窗、目标窗、z_order、锚点与保护区。每个frame从规格和固定seed重算完整画面；不用墙钟、CSS自主动画或累积随机状态。画布与CSS均按正式目标像素，输出全部count幅连续RGBA，不减少帧或降低fps。字体与图片按本次实际路径/hash加载，全部ready后才捕获。

画布每帧恢复identity、source-over、alpha=1、无阴影/filter后清屏，各组save/restore隔离。图卡托底、线和文字先在透明离屏画布组合，再一次应用整组opacity；不能在每个重叠原语上重复应用同一入退场alpha。稳定z序，最后在identity坐标清除有效保护区。

静态Path2D、文字排版与不变组可以缓存；缓存边界必须含实际字形、线宽、阴影偏移和blur padding，像素密度与正式规格一致。改变文字、字体、材质色、几何或滤镜时更新缓存。动态进度仍从本帧求值，不能用上一帧残影求运动。优化复用等价结果，不删图形细节、缩分辨率、少采样或跳帧。

组内预烘焙光晕仍交straight RGBA/normal-over；不能称对底片实施additive、screen或背景模糊。预烘焙的组淡入不得在合成重复应用。没有真实mask时仍只是屏幕前景，没有实测点轨迹时不称tracked_point。

独立工程输出与内置制作同样交`a2v.source-frames/1`及`a2v.overlay-result/1`，真实路径、尺寸、fps、count、逐帧hash和alpha范围完整登记。遵守自有合同的局部窗、目标窗和discard_layer_preserve_base政策；下游真正消费该序列后才能称进入成片。用户要求观察时看当前源层与实际合成，记录文字、边缘、遮挡、接点及未看范围。

本次方法来自固定commit的Konva离屏组alpha、Motion Canvas缓存边界、Fabric清屏与层序。具体来源登记于本技能`sources/git-canvas2d-adoption.json`；没有引入这些框架或外部技能。当前源码结构核与MA运行证据分开记录，教材收录不等于已跑通。
