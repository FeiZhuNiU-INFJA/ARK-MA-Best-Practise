---
name: a2v-motion-overlays
description: 制作遮罩揭字、字距收拢、空心转实心、压印、字内高光、渐变与标记字样，以及强调笔划、箭头、进度、光效和轨迹透明层；可局部处理真实底片。输出完整源帧与真实绑定，不生成主体、声音或最终成片，不做美学审查。
---

# 为画面增加有用途、有边界的透明层

完整视频默认主动为关键点制作可见前景增强，Seedance、用户素材与代码底片均适用。粒子先选动机：动作结果用一次性`burst`，移动方向用短`trail`，环境散粒用限定短窗的`particles`；不要把循环散粒用于单次接触。配色取自场景，触发锚定实际事件，控制尺度、密度、峰值与退场，给脸、主体和字幕留空间；工程以真实RGBA清单回交。两段画面交接需要读取像素时按真实底片处理，不能以透明光雾冒充转场。

目录合同：`output_dir/--output-dir`由调用者传入已授权的内部制作根绝对路径；`delivery_dir/--delivery-dir`由调用者传入可见交付根绝对路径。本技能只保存内部source下的工程、帧、轨迹、结果和证据，不向可见outputs发布中间态。完整视频基础outputs为剧本、导演表和final.mp4。不自行解析环境变量、列目录或搜索任务位置。

本技能独立制作叠层，不读取、引用或调用其他技能。输入是实际底片信息、目标规格、逐层设计与必要的图片、字体或轨迹；输出是可复核RGBA序列、`a2v.source-frames/1`清单和`a2v.overlay-result/1`。先读[设计与制作](references/overlay-production.md)及[合同](references/contracts.md)。来源研读登记于`sources/reading-notes.json`。

非字幕强调字按本次内容自由选择字体与字形、字重、版式、字面和运动，允许多个字族有目的地搭配。[字效工艺](references/type-craft.md)说明同一render入口的kind=typography；六种入场与五种表面只是内置方法，可复用但不是创作上限。内置未覆盖的设计用当前可用renderer制作完整工程，交相同RGBA合同，不填写未知参数。真实字体先测墨迹与展开字距，不自动缩字。人物字幕仍完整逐句，标题不重复旁白报题；代码主片和真人底片都能消费同一RGBA合同。

叠层用于提供行动反馈、指引注意、显示技术界面、解释商品、统一片头片尾或组织图片。它可以跨全片、跨数镜或只覆盖一个动作。固定FUI、自由粒子、图片和装饰边缘都不依赖跟踪。每层写用途、目标半开帧窗、坐标方式、z序和保护区，不因为有能力就加层。

加强真实视频表面设计时读[动态文字与动作增强](references/motion-language.md)。同一render入口新增`kinetic_text/marker/burst/arrow/progress/light_leak`，先设计事件与阅读窗，再选择原语。逐字错峰有完整原文和真实字体，最后一字落稳后才退场；强调笔划揭示路径，爆发线只在动作结果短释放，箭头指向实际解释关系，进度条只表示真实流程。光泄漏的`travel_px`是二维像素数组`[dx,dy]`，缺省`[0,0]`，不能给单个数。它们都是前景RGBA，不冒称底片扭曲。

真人表演继续消费实际底片；外框、圈线、短光扫和状态说明是画面增强，不替换人物动作。此类层默认无声，保Seedance原生对白与现场声，不派程序拟音。屏幕空间波纹、折射、模糊或跨视频转场须绑定真正被处理的源画面；独立透明图形不能冒称已经扭曲底片。复杂效果按本次已部署renderer实现并交相同真实帧合同，不增加跨技能调用。

## 正常制作入口

Python、Pillow、NumPy、FFmpeg与点跟踪所需OpenCV由调用者预装；Agent直接使用正常制作入口，不先读环境报告或查包版本。运行命令保完整日志。所有窗口为半开区间，RGBA使用straight alpha，帧按`000000.png`起连续编号。

```bash
"$A2V_PYTHON" /mnt/skills/a2v-motion-overlays/scripts/render_overlays.py \
  render --spec "$TASK/source/overlays/fui/spec.json" \
  --output-dir "$TASK/source/overlays/fui/v001"
```

render正常回执直接给`result_path`、`result_sha256`、`frame_manifest`与`frame_manifest_sha256`。先消费回执，再Read这两个真实文件；`a2v.overlay-result/1`是合同标识，不是文件名。当前实际结果文件为调用者本次`--output-dir/result.json`，不得从合同标识拼`overlay-result.json`。后续帧、图层登记与合成只消费该回执字段。

内置确定性绘制支持`fui`、`ring`、`particles`、`trail`、`image`、`light_sweep`；一帧可独立求值，粒子种子固定。准确文字用真实字体文件，图片用真实文件与hash，不画占位图。需要复杂3D、矢量形变或交互工程时自行实现当前可用renderer，仍交同版RGBA合同，不能把不透明底片当alpha。

精美FUI和图卡先读[版式与运动工艺](references/visual-craft.md)。同一render入口另支持`text/callout/panel/rule`：实际中文字体测量、独立层级文字、部件引线、局部托底与精细边线，默认两倍绘制下采样；字段见自有合同，不创建新的脚本或工具。文字落稳、动作反馈和真实视频插入优先，无信息扫描环与粒子不默认全片铺满。

需要复杂路径、组合界面或独立Canvas2D工程时读自己的[Canvas2D设计方法](references/canvas2d-design.md)，先离屏绘完整组，再一次应用组alpha，静态缓存保正式像素密度与完整边界。内置Pillow范围仍用正常render入口；独立工程交同一RGBA合同。方法优化不减少正式尺寸、fps、细节或连续源帧，不引入其他技能或额外框架。

## 实际底片的表面处理

短波纹与色差使用独立正常入口，只处理已经完成的实际源视频局部窗，不生成或替换人物：

```bash
"$A2V_PYTHON" /mnt/skills/a2v-motion-overlays/scripts/render_surface.py \
  --spec "$TASK/source/overlays/surface/spec.json" \
  --output-dir "$TASK/source/overlays/surface/v001"
```

规格`a2v.surface-job/1`及完整例见本目录[合同](references/contracts.md)。入口在正式尺寸逐帧解码，按当前帧直接求波纹位移或RGB色差，指定保护区复制原像素；全部局部RGB帧保留并编码无声surface.mp4。回执给`result_path/result_sha256`、`frame_manifest/frame_manifest_sha256`及`video_path/video_sha256`。结果是`a2v.surface-result/1`，不是透明层；按真实视频层、全屏rect与原目标窗消费，保底片原声。先处理源画面，再叠标题与字幕，不能把文字一起扭曲。波纹和色差的首尾强度为零；不承诺物体三维折射或遮挡。真实底片hash、changed_frames、保护像素相等、完整解码与输出规格均实际登记。

实际运动跟随先取得实际生成片，明确片段与初始点：

```bash
"$A2V_PYTHON" /mnt/skills/a2v-motion-overlays/scripts/render_overlays.py \
  track --video "$VIDEO" --start-frame 0 --end-frame 72 \
  --point 320 180 --output-dir "$TASK/source/overlays/track/v001"
```

入口逐帧读取底片并做LK光流与反向误差检查，输出真实source_frame、像素中心及源视频hash。它只证明技术点轨迹，不证明识别到了某商品。选择清楚、无遮挡且有纹理的点；切镜处拆segment，点消失时不要伪造持续跟踪。设计路径使用`planned_path`，没有实际轨迹时不能标为`tracked_point`。轨迹按源fps、源使用速率、源局部帧与目标帧映射，不以生成请求时长代替实片。

track正常回执给实际`track_path`与`track_sha256`，下游据此Read、绑定及归档。轨迹文件当前为本次`--output-dir/track.json`；不要从method或合同名另造轨迹路径。

只需跟随实片技术点、尚未指定对象时，使用一次全片运动测量入口：

```bash
"$A2V_PYTHON" /mnt/skills/a2v-motion-overlays/scripts/render_overlays.py \
  measure --video "$VIDEO" --output-dir "$TASK/source/overlays/measurement/v001"
```

入口遍历实际全部帧，每半秒采样纹理点，逐帧双向LK测量连续运动窗口，选择满足误差和位移条件的实测轨迹。正常回执同时给`measurement_path/hash`、`track_path/hash`与真实`source_segment`。先Read回执文件，再把实际segment映射到成片局部窗口；不得把前20帧、生成提示词中的动作时刻或预设商品框当作实测动作窗口。测量记录采样、候选数、淘汰原因与完整解码帧数；没有合格窗口时保存测量证据，轨迹保持未就绪，调用者继续处理其余输入已就绪的制作项。它不分离镜头运动、不识别商品、不证明轨迹属于某物品。若要求贴某商品，须先核实商品上的初始点，再用明确点的track入口。

所有图层为屏幕前景；要在手、商品或人后面出现须有实际逐帧遮挡mask及验证，当前内置入口不承诺遮挡。保护字幕、脸和商品区域要给数值矩形与有效窗口；跟随的保护区可以由已验证轨迹逐帧派生。内置入口对指定区域清除alpha。

## 交付与技术验证

完整读每一PNG，记录尺寸、模式、alpha极值、字节和hash；至少有真实可见内容及透明像素。结果保留规格hash、输入图片/字体/轨迹hash、每帧清单、目标窗和保护区。没有最终合成证据时仅称“图层制作完成”；不能称贴合、无缝、没有遮挡或已经进入成片。真实入口失败保完整日志与已有资产，由调用者按本合同订正本任务的新版本并继续正式制作；入口不增加通用重试或静默替代流程。

## Optional reference experience

Optional: when relevant, consult the notes in `References/Experience/`. These notes do not change the Skill's required workflow or acceptance criteria.
