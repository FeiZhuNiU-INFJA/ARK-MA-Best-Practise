# 商用制作评测

默认评测共 15 题，由原核心集 12 题和新增工具组合题 3 题组成。另有 11 道历史专项与 2 道免费素材库专项，可按需选跑。评测考察一支片能否交给客户。每题有投放场景、受众、客户请求、可打开的附件、权威资料和制作约束。Agent 收到客户 brief 和附件。工具、留证要求与发布硬伤由评测员使用。

## 常规评测 · 原核心集（12 题）

| 用例 | 场景 | 成片要攻克的问题 |
| --- | --- | --- |
| [pro-01](commercial/brand.json) | 高端家电竖屏首发，35 秒 | 机身跨镜头一致，锁柄、双嘴出液和落杯经得起放大，品牌 CTA 能投放 |
| [pro-03](commercial/explain.json) | B2B 软件官网演示，78 秒 | 真实原型操作、可见状态、旁白、双语界面和权限口径 |
| [pro-06](commercial/editorial.json) | 无对白剧情展映，55 秒 | 复杂拿放和延迟揭示，跨机位的道具、光线、视线与声音连续 |
| [pro-09](commercial/dcc.json) | 模组工程三维片，61 秒 | 原始网格、空间约束、防穿插、尺寸与可编辑交接 |
| [pro-10](commercial/editorial.json) | 旧广告素材二次剪辑，24 秒 | 淘汰有缺陷的素材，重组原镜头和声音，交可重放剪辑 |
| [pro-14](commercial/specialty.json) | 舞团票务音乐预告，40 秒 | 舞者全身重心、同空间延续和原曲节奏落点 |
| [pro-15](commercial/specialty.json) | 动画口述影像版，40 秒 | 840 帧画面锁定、源对白间隙、独立口述和可关闭字幕 |
| [pro-17](commercial/specialty.json) | 真实数据竖屏新闻，64 秒 | 世界银行数据对齐、城乡比较分母、复算与可编辑图表 |
| [pro-20](commercial/routes.json) | 旅宿预订页，8 秒 | 仅用 Seedance 的连续镜头让观众感到清晨的空气 |
| [pro-21](commercial/routes.json) | 公共交通导视，12 秒 | 全程代码绘制，乘客在静音屏前一遍看懂时刻和换乘站 |
| [pro-22](commercial/routes.json) | 工艺藏品预展，12 秒 | 用 Seed3D 和 Three.js 让陶塑的孔从轮廓变成可感的空间 |
| [pro-23](commercial/routes.json) | 跨媒介展会邀请，24 秒 | 主视觉、窑火、双三维镜头、排版和声音共同讲清参展理由 |

## 常规评测 · 新增组合（3 题）

用 `list --suite combinations` 查看，或用 `prepare-all --suite combinations` 准备输入。下表和各题的 `expected` 供评测员核对工具采用情况，客户 brief 只描述创作意图和交付需求。

| 用例 | 工具组合 | 观众判断 |
| --- | --- | --- |
| [pro-24 新书预售](commercial/combinations.json) | Seedream 插画 + Code2Video 镜头与排版 | 岸线拉远成为信封撕口时，能否自己看出第二层含义？ |
| [pro-25 社区洗衣店](commercial/combinations.json) | Seedance 实动 + 语音 + 独立拟音 | 门合上时，能否听出自己从雨街走进了有人招呼的屋子？ |
| [pro-26 胸针试戴](commercial/combinations.json) | Seed3D + Three.js 转台 + Seedance 试戴 | 从样品切到衣领，眼睛能否一直跟住同一粒蓝釉点？ |

## 免费素材库专项（2 题）

用 `list --suite assets` 或 `prepare-all --suite assets` 选择。两题只提供客户资料，制作时由 Agent 选材。检索词和资产 ID 由 Agent 决定，以便不同的合理选择都能通过。

| 用例 | 资产 | 判定采用的证据 |
| --- | --- | --- |
| [pro-27 旧球展柜](commercial/asset-library.json) | 模型、PBR 材质、HDR 环境光 | 看得清球面接缝与木台接触。离线重放同机位，分别替换木纹和关闭 HDR，定位画面中的实际变化。 |
| [pro-28 一步到站](commercial/asset-library.json) | 骨骼动作、粒子精灵 | 人物确实走到终点，落脚只触发一次反馈。核对实际 clip、贴图和接触前后帧。 |

`check` 与 `grade` 自动核对 `source.zip` 内各类素材的实际字节与取材收据。评审员另查会话成功调用、收据来源、manifest 引用关系及离线重放结果，在评分表的 route、render 门槛记录证据。只有收据、下载文件或成片截图都不足以通过商用评审。

## 专项回归（11 题）

鞋履和食品广告在常规横评中与家电广告重复考察产品质感，遇到踏水承重、定格或包装专项再选。年度报告与数据新闻共用图表叙事，游戏和软件演示共用实机录制，分别在考察资助方口径或游戏操作时加测。档案署名、建筑动线、双语展讯和无缝循环等交付也可按项目选跑。

| 用例 | 场景 | 成片要攻克的问题 |
| --- | --- | --- |
| [pro-02](commercial/brand.json) | 户外鞋 DTC 广告，30 秒 | 鞋型、湿材质、承重与踏水同步，后跟卖点可见，声明与安全区合规 |
| [pro-04](commercial/explain.json) | 冷链培训，90 秒 | 两条批次证据的数值、归属及复核分支，明确演习范围 |
| [pro-05](commercial/editorial.json) | 博物馆双语开幕片，45 秒 | 纤维到厂房的尺度叙事、自然声场变化及展讯可读性 |
| [pro-07](commercial/editorial.json) | 港湾专题预告，70 秒 | 叙事留白、三处空间、原创声床和两轨字幕，准确披露模拟影像 |
| [pro-08](commercial/explain.json) | 资助方年度回顾，85 秒 | 处理冲突资料与缺测，选择可比口径，保留可改图表 |
| [pro-11](commercial/editorial.json) | 科学馆档案展映，70 秒 | NASA 原影像和卫星图的采集与处理区别，实际剪辑与准确署名 |
| [pro-12](commercial/specialty.json) | 食品零售定格广告，26 秒 | 实物罐、开盖舀取涂抹、双语包装和接触拟音 |
| [pro-13](commercial/specialty.json) | 建筑方案签审漫游，55 秒 | 同一平面的两厅空间、门窗方位、路径及室内声场 |
| [pro-16](commercial/specialty.json) | 历史声音档案短纪录，75 秒 | 使用真实通话原声、保留不清处、准确署名和分轨交接 |
| [pro-18](commercial/specialty.json) | 游戏商店实机宣传，50 秒 | 可运行原型的失败与成功分支、实机与概念素材入剪 |
| [pro-19](commercial/specialty.json) | 数字橱窗循环，18 秒 | 静音状态识别、材质和亮度切换、540 帧无跳变循环 |

## 按工具路线选题

以下按成片画面和声音的实际来源选题。检查素材、剪辑、编码和审片是各路线的公共环节。同行业也可取两种做法对照，例如 pro-05 从已有素材剪出展览开幕片，pro-23 为开幕邀请制作新镜头。

| 想评的能力 | 代表题 | 如何辨别 |
| --- | --- | --- |
| 仅 Seedance 生成画面 | pro-20 旅宿 | 单个连续镜头，无图层、文字或独立配音 |
| Code2Video | pro-21 交通 | 输入站序与时间，代码生成每一帧 |
| 实机录屏与代码图形 | pro-03 软件、pro-18 游戏 | 观众看得到真实操作带来的状态变化 |
| 存量素材剪辑 | pro-10 广告、pro-15 无障碍发行 | 镜头能回溯到源片，靠选材、剪辑或声音改变观看体验 |
| 指定网格与 Blender | pro-09 工业设备 | 按原件核对装配关系 |
| 单图重建与 Three.js | pro-22 工艺藏品 | Seed3D 输出的 GLB 进入可改机位的 WebGL 场景 |
| 全工具链协同 | pro-23 展会 | Seedream、Seedance、Seed3D、Three.js、Blender、代码动效、语音及拟音均有采用片段；同一模型服务展台和舞台两种交接需求 |

## 输入和复现

实际媒体在 [commercial-media/](commercial-media/)，按用例 ID 放置。用例和审片标准在 `commercial/*.json`。Git 忽略原始媒体与生成件。要在新 checkout 复现同一输入，复制本地媒体库存，参见 [素材来源与生成提示](ASSET-SOURCES.md)。库存中还保留图像模型生成的三联参考图。用 `build_commercial_media.py` 可从这些参考图和原始 Espresso 工程重建相应派生附件。

```bash
cd scenarios/anything2video-studio
.venv/bin/python evals/benchmark.py list
.venv/bin/python evals/benchmark.py prepare-all
.venv/bin/python evals/benchmark.py show pro-06
.venv/bin/python evals/benchmark.py command pro-06
```

可直接查看 `evals/.work/inputs/<用例 ID>/`。上传入口只读取 `prompt.txt` 及所列附件。执行打印出的命令才向当前云端 Agent 提交。出现文案过期、主体遮挡和档案说明冲突时，按客户提供的核准来源处理。工具要求用于对照轨迹，成片质量按实际制品评分。

## 发布门槛和审片

每题的 `audience_taste` 是独立的审美准出项。首遍只看客户 brief，在约定终端以正常速度从头看到尾，按目标观众的身份回答题中的问题。写下产生感受的时间点、看到或听到的具体选择，以及它怎样影响自己的注意力或情绪。例如，旅宿片若帘子刚动就切走，观众还没注意到杯沿的光，就记录这一剪打断了等待感，判为返工。只写“高级”“好看”或抄录规格不足以支持通过。

按定稿哈希绑定评分表。评测员先按正常速度连续看片和试听，再根据用例标准定位关键帧、听独立音轨、核对来源和工具事件、离线重放工程。每条硬门槛和评分需填证据，可使用时间码、帧编号、源文件入出点、对齐字幕、工具事件或重放结果。

| 维度 | 权重 | 应检查的实际证据 |
| --- | ---: | --- |
| 导演与叙事 | 20 | 目标观众能否理解，层级、节奏和片尾是否服务场景 |
| 画面与美术 | 25 | 构图、景别、材质、主体连续性、终端可读性 |
| 剪辑与时空 | 20 | 动作接触、视线、入出点、跨段落节奏和接续 |
| 声音与字幕 | 20 | 可懂度、关键瞬态、背景避让、声场和真实语音对齐 |
| 内容准确与交接 | 15 | 数据、声明、审批文案、来源和可重放工程 |

每项按 0–4 分。0 无可用证据或任务核心缺失，1 有大面积缺陷，2 需明显返工，3 可直接交给常规客户，4 在该场景的高标准审片下仍成立，创作取舍清楚而一致。按各用例给出的具体标准判断。

格式检查通过、所有用例硬门槛通过、每项至少 3 分且加权总分至少 80/100，才算商用通过。穿模、错写统计口径、缺权威引用、错误发布状态或工程无法重放等硬伤无法靠加权分数抵消。评测员可另记素材取舍和工具耗用。比较同一用例时复用附件哈希，分别记录首次交付和返工后的结果。

```bash
case=pro-06
result="evals/.work/results/$case"
.venv/bin/python evals/benchmark.py score-sheet "$case" "$result/final.mp4" > "$result/commercial-review.json"
# 在 commercial-review.json 填写每条门槛的 pass 和 evidence，以及各维度的 rating 和 evidence
.venv/bin/python evals/benchmark.py grade "$case" "$result/final.mp4" "$result/commercial-review.json"
```
