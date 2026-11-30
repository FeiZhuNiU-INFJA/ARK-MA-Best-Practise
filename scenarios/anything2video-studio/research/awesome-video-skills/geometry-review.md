# 三维镜头与画面质检：五个上游实现

这组项目针对三个难判断的镜头：装配时两个零件应如何相连，人物的脚何时应固定在地面，商品画面里的变化是有意运镜还是闪烁。下面按本轮固定提交核读代码；本组未启动 Blender、动捕模型或 VBench 推理。

| 上游 | 源码能证明什么 | 对 Studio 的取舍 |
|---|---|---|
| **blender-production-skills** | 装配校验器读零件 ID、物理作用、连接方式和装配接口；检查关系端点是否存在，标为拓扑通过时还检查线框图文件、连通分量等证据字段。阶段不同，检查也不同。[零件图校验](https://github.com/XliuXjianX/blender-production-skills/blob/0da972636c85598bebfb3080cf7768d01b41cf99/blender-assembly-structure/scripts/validate_part_graph.py#L61-L164) | 对可动卡扣或爆炸图，可先画一张只含可见零件的连接图，标出谁固定、谁移动、何处接触，再到峰值机位查穿插。JSON 字段合格仍需验证实际网格。这个做法也适用于 Three.js 分件场景。 |
| **3DModelTurntableMaker** | 脚本收集网格、归一最大尺度，用约束让相机跟踪主体，再渲染 1001–1048 帧并用 FFmpeg 编码。编码入口只先检查第一帧是否存在。[模型与相机](https://github.com/TuesdayPoetry/3DModelTurntableMaker/blob/3fec1f5b812668e566f8acc0e2a0456692c5232d/3DModelTurntableMaker_2.4.py#L149-L240) · [编码与失败处理](https://github.com/TuesdayPoetry/3DModelTurntableMaker/blob/3fec1f5b812668e566f8acc0e2a0456692c5232d/3DModelTurntableMaker_2.4.py#L375-L409) | 适合快速比较单个网格的外形。多件商品须保留相对尺寸；装配镜头须保留层级和轴心。交付时检查序列完整性、最终帧数、各角度标签是否可见。当前 Three.js 模板已能做单体转台，新增价值主要在交接检查。 |
| **blender-auto-render** | 入口把场景脚本、画幅、fps、时长和编码参数组装成后台 Blender 命令，以子进程退出码报告成功；此入口未做最终媒体探测。[渲染入口](https://github.com/miolini/blender-auto-render/blob/cf62f93da2a915c4e4e44b2be4a924c6bb5bbfb8/pipeline.py#L68-L124) | 可借鉴参数记录方法。项目已有按帧续渲、最终成片测量的做法；保留逐帧序列有助于局部返工。直接输出一个视频更适合短预演。 |
| **mixamo-llm-mocap** | 校验读取实际骨骼曲线和分段动作说明；单脚支撑时看支撑脚高度及水平漂移，腾空段看双脚离地。脚本末尾输出 verdict，部分项目只打印提示。[支撑阶段检查](https://github.com/squall01337/mixamo-llm-mocap/blob/da5e7cc48557f0272832429a8df3fbf2b3c1273d/pipeline/qa_clip.py#L95-L128) | 可把分阶段的验收语言用于人物动画：“右脚在地面的哪几帧应保持固定”。数值阈值依赖骨架比例、坐标系和动作，不能直接拿项目默认值判断普通生成视频。没有骨骼时按画面中可见的脚底、地面标志做局部复核。 |
| **VBench** | 主体一致性实现比较当前帧特征与首帧及前一帧，再取平均；闪烁实现读取相邻帧计算像素绝对差，并明确假设画面静止。[主体一致性](https://github.com/Vchitect/VBench/blob/fd18b3d055cb0fc6f066ca90fe2c3c8cbb698490/vbench/subject_consistency.py#L49-L76) · [闪烁](https://github.com/Vchitect/VBench/blob/fd18b3d055cb0fc6f066ca90fe2c3c8cbb698490/vbench/temporal_flickering.py#L29-L49) | 商品镜头可同时与权威主图、上一时刻比对，抓缓慢漂移和突然跳变。静机位可检查稳定背景局部；运动镜头、合法切镜、烟雾和灯光变化会改变差分。一个高均分仍可能漏掉一帧的按钮位置错误，关键动作要回到原帧查。 |

**对应现有工程。** 制作多机位转台已有代表帧预演，完整工程也有实测和内容审查；能增加的信息是“哪个零件的哪条连接”“哪一只脚在哪几帧”“哪个区域本应静止”。将这些信息放在具体镜头的检查项，便于定位返工。默认三维选型和 Blender 入口沿用现有配置。[三维制作](../../skills/film-production/references/three.md) · [离线工程续作](../../skills/film-production/references/offline-scene.md) · [成片检查](../../skills/film-production/references/rendering.md)
