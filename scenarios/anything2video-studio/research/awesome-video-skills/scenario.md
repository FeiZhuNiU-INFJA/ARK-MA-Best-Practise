# scenario-labs/skills：哪些制作经验能带回方舟

上次核读的是 0.62.0，已有研究覆盖模型发现、估价、异步任务恢复、连续镜头的边界帧和单变量返工。本次取 0.63.0，比较两棵提交树，共 99 个文件变化。当前 skills/ 下有 173 个 SKILL.md，其中直接以 Scenario 场景组织的有 86 个，DCC 专题 35 个，游戏引擎专题 52 个。仓库根许可证为 MIT。这里深读与 Studio 最相关的图像、分镜、音乐、调色、离线几何和验收路径。[旧调研](../skills-tools.md) · [版本差异](https://github.com/scenario-labs/skills/compare/76cbc0b314b8baeea180bb2193f6ee44a415b49b...3c4d18cd0be2e5280a5accebfeef9ddc98b9a15b) · [当前仓库](https://github.com/scenario-labs/skills/tree/3c4d18cd0be2e5280a5accebfeef9ddc98b9a15b)

## 一条镜头的三个判断

**透明商品素材。** 本版更新了 Seedream 成员和拆层路由，特别区分“生成透明背景”和“编辑后保住半透明材质”。下载 PNG 检查 alpha 通道及其取值，再在玻璃、薄纱、软阴影等目标区域和原图局部对照。背景有全透明像素的图，瓶身仍可能已变成完全不透明。对于 Studio，这比再次检查 PNG 后缀更能发现真实损失。Scenario 的成员替换、计费单位和层数规则仅适用于其平台；方舟仍用本地请求校验器里的模型 ID、参数和预算。[5.5 透明输出与拆层](https://github.com/scenario-labs/skills/blob/3c4d18cd0be2e5280a5accebfeef9ddc98b9a15b/skills/scenario-seedream/SKILL.md#L70-L114) · [Studio 的 Seed 工具](../../skills/film-production/references/seed-media.md)

**连续动作和多个候选。** 需要共同端点时，除姿态外，明确主体应在屏幕哪一侧。样片筛选先并排看相同时刻、接触点和关键道具，再实时播放入选片段，检查头发、手、惯性和声音。保留原始 Draft 标识，避免误拿衍生预览作为升级对象。文中列出的 CU、七天窗口及 Scenario 专用 API 来自该平台；移植工作法时以 Studio 实际返回的任务 ID、收据和采用区间为准。[连续端点](https://github.com/scenario-labs/skills/blob/3c4d18cd0be2e5280a5accebfeef9ddc98b9a15b/skills/scenario-seedance-storyboard/references/chained-lane.md#L33-L49) · [样片选拔与升级](https://github.com/scenario-labs/skills/blob/3c4d18cd0be2e5280a5accebfeef9ddc98b9a15b/skills/scenario-seedance-drafts/SKILL.md#L27-L67)

**调色与跨镜复用。** match.py 从源镜头抽样，计算 Lab 均值、标准差，并允许从参考图裁去边条和界面。可用同一实拍机位的基准帧辅助镜头匹配；品牌色、肤色和小字仍应在目标区域单独看。换源片或改参考裁切后重新计算，色调一致只是连续性的一部分。[统计与采样源码](https://github.com/scenario-labs/skills/blob/3c4d18cd0be2e5280a5accebfeef9ddc98b9a15b/skills/scenario-video-color-grade/scripts/match.py#L23-L60)

## 音乐、动效和交付的取舍

- **歌词进入前的静音。** 新版对齐脚本检查识别词起点和第一个响段中间是否有静音，把误落在空白里的词头移向实际发声；弱起渐强另行处理。可借鉴到已有音乐素材的歌词片。精确 TTS 仍沿用原生逐字时间；先保留原始结果，改对齐后回听词头。[空白修正](https://github.com/scenario-labs/skills/blob/3c4d18cd0be2e5280a5accebfeef9ddc98b9a15b/skills/scenario-kinetic-music-video/scripts/lyrics_align.py#L48-L65)
- **节拍实测。** 在临时 checkout 用 NumPy 和 FFmpeg 跑仓库自带的合成鼓轨测试。命令为 `python -m unittest discover -s tests/scenario-kinetic-film -p test_beat_grid.py -v`。13 项中 11 项通过，另 2 项为上游标注并实际复现的预期失败：下拍判定提早约 70 ms，以及长底鼓叠反拍踩镲时可能偏半拍。音乐片可先用 beat_grid 提出剪点，再结合真实乐句、试听和视觉接触调整；不宜把自动估计当作逐帧权威。[节拍分析](https://github.com/scenario-labs/skills/blob/3c4d18cd0be2e5280a5accebfeef9ddc98b9a15b/skills/scenario-kinetic-film/scripts/beat_grid.py) · [合成鼓轨测试及已知问题](https://github.com/scenario-labs/skills/blob/3c4d18cd0be2e5280a5accebfeef9ddc98b9a15b/tests/scenario-kinetic-film/test_beat_grid.py)
- **片尾、静帧与竖版。** 该动效片交付器按类型约束，把片尾卡排除后检查长停顿；所谓竖版输出实际是横向构图上下加黑边。静态讲义、慢动作演示和主动停格应依据镜头目的分析；用户需要原生竖版时要回到主体位置及字幕版式重构图。[交付器与竖版处理](https://github.com/scenario-labs/skills/blob/3c4d18cd0be2e5280a5accebfeef9ddc98b9a15b/skills/scenario-kinetic-film/scripts/finish.py#L47-L125)
- **远端媒体服务的适用范围。** scenario-video-assembly 区分顺接和叠层，文中记录过保留原声的拼接出现漂移，建议核实际时长和同步点。quality-gate 依赖企业服务且仅接受图像。Studio 已有本地合成与定稿音画审查，可借鉴验证思路。这里没有调用 Scenario MCP 或验证该服务当前可用性。[顺接与同步](https://github.com/scenario-labs/skills/blob/3c4d18cd0be2e5280a5accebfeef9ddc98b9a15b/skills/scenario-video-assembly/SKILL.md#L19-L48) · [Quality Gate 范围](https://github.com/scenario-labs/skills/blob/3c4d18cd0be2e5280a5accebfeef9ddc98b9a15b/skills/scenario-quality-gate/SKILL.md#L119-L135)

## 已有三维工程的局部复核

新版 Blender 审计针对单个资产的连接、浮件和负尺度做分项检查，距离容差随包围盒对角线缩放；显式给地面高度时，可按各部分与地面的关系判断。把多件独立道具当作一个零件集合会导致误报。适合在指定三维工程交接时对可疑部件运行同类检查，再从成片机位看接触与遮挡。仓库提供 Blender Python 实现，本轮未安装或执行该 DCC 流程。[资产交接检查实现](https://github.com/scenario-labs/skills/blob/3c4d18cd0be2e5280a5accebfeef9ddc98b9a15b/skills/dcc/blender/scenario-blender-expert/scripts/bx_audit.py#L485-L548) · [Studio 离线制作](../../skills/film-production/references/offline-scene.md)
