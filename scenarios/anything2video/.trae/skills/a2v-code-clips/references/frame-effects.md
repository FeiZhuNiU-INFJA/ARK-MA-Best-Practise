# 让代码成为真人画面的组成部分

外框用于统一画面或框定一次选择，圈线用于引导注意，透明图卡用于准确信息。先写用途、主体位置和有效窗口，再选Canvas、WebGL或有真实体积的Three.js。特效可以多用，但每一处应增加信息或帮助交接，别让所有镜头共用一圈泛用粒子。

二维直线、圆角和准确文字用Canvas；像素距离场、细光带与波纹用WebGL；需要角度、金属反射、厚度与真实转动时用Three.js。主体是Seedance真人表演时保底片，不把原演员重建成代码角色。无需跟随的边框不做点跟踪，真实跟随则消费已测轨迹；没有mask不声称位于手或脸后面。

完整可寻帧工程在[WebGL边框](../examples/webgl-frame-accent.html)与[金属透明框](../examples/three-sculpted-frame.html)。前者是距离场圆角边、局部行进光带与受控透明晕；后者有挤出闭环、圆角厚度、拉丝微结构和独立环境反射。两者是原创教材，规格、色彩和窗口必须按本次job整体改写，不将其称为已验收画面。

按正文capture_browser入口输出`rgba_sequence`，不传movie。完整设置width/height/fps/count，保每帧、清单和真实alpha报告。窗内全部局部帧正常输出，结束后底片与声音继续。消费者使用straight/normal-over和discard_layer_preserve_base；边框不产生音轨，不为入退场另加whoosh或提示音。

原生WebGL直接写straight RGBA，关闭混合以避免重复预乘；Three.js让透明canvas输出链保持一致，不对PNG再乘alpha。色彩转换仅在显示输出发生一次。边缘允许少量柔光，但普通normal-over不能称加色或底片光照；需要折射或真实背景模糊时绑定底片像素另做画面处理。

画面保护区、描边厚度、圆角半径和相机投影以目标像素设计。不要只写“别遮脸”，也不要通过降低尺寸、fps或少出帧缩短耗时。技术alpha合格不证明画面更漂亮，未要求独立审片时如实记not_requested。
