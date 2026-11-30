# OpenMontage 的纪录片补画面与素材选择

合集第 85 项以旧地址 `calesthio/OpenMontage` 收录。2026-11-24 核对现地址的 HEAD 为 `2e003e65fa99a0f329478a2c1cdcf26bc481933a`，与上次相同。该提交共 141 个名为 `SKILL.md` 的路径，此外还有按主题命名的制作指南。此前核查过商品外观与接触动作、提示词构建和异步音效恢复，本次补看纪录片剪辑链路。[上轮源码核查](../followup/generation-shotcraft.md) · [固定快照](https://github.com/OpenMontageInc/OpenMontage/tree/2e003e65fa99a0f329478a2c1cdcf26bc481933a)

| 上游材料 | 具体做法 | Studio 的取舍 |
|---|---|---|
| [B-roll planning](https://github.com/OpenMontageInc/OpenMontage/blob/2e003e65fa99a0f329478a2c1cdcf26bc481933a/skills/creative/broll-planning.md) | 从每段旁白抽出需要看见的对象、动作、时长、画幅和机位，搜索时把主题与观察角度组合 | 先确定这句旁白需要事实证据、环境交代还是机制示意。历史事件和具体操作优先找对应源片；抽象机制可用前端图示 |
| [素材来源指南](https://github.com/OpenMontageInc/OpenMontage/blob/2e003e65fa99a0f329478a2c1cdcf26bc481933a/skills/creative/stock-sourcing-usage.md)与[素材库记录](https://github.com/OpenMontageInc/OpenMontage/blob/2e003e65fa99a0f329478a2c1cdcf26bc481933a/lib/corpus.py#L40) | 记录素材 ID、链接和许可等字段，候选可在项目内多次检索 | 采用时保存具体条目、使用条件和原片区间。平台级介绍不能证明某一条素材的来源或适用条件 |
| [候选多样性算法](https://github.com/OpenMontageInc/OpenMontage/blob/2e003e65fa99a0f329478a2c1cdcf26bc481933a/lib/corpus.py#L384) | 在已有候选排名与候选相似度之间取舍，避免重复镜头占据多个位置 | 用于有多个合格备选的段落。先确认画面与旁白说的是同一件事，再看片决定是否需要换景别、机位或动作阶段 |
| [剪辑决定格式](https://github.com/OpenMontageInc/OpenMontage/blob/2e003e65fa99a0f329478a2c1cdcf26bc481933a/schemas/artifacts/edit_decisions.schema.json) | 每个切段记录来源和入出点，还能描述速度、层和裁切 | 沿用 Studio 的帧时间线；在最终画幅回看拟采用的区间，确认叙述所指的动作仍可见 |

**局部验证。** 从同一提交提取 `lib/corpus.py` 和上游测试，运行 `python -m pytest -q tests/lib/test_corpus_diversify_scale.py`，6 项通过。测试用合成向量覆盖重复素材、候选池变大、权重两端、空输入和无效 ID。它验证候选排序行为，不能判定历史影像中的人物、地点或事件。这次没有接入素材商或渲染整片。[测试源码](https://github.com/OpenMontageInc/OpenMontage/blob/2e003e65fa99a0f329478a2c1cdcf26bc481933a/tests/lib/test_corpus_diversify_scale.py)

**给导演的例子。** 旁白说“这列列车在 1998 年首次通车”，普通列车外景可交代氛围；要把画面当作首发事件本身，需要能确认该事件的档案。如果只有现在的实拍，画面说明拍摄时期，或改用可溯源的时间线图。具体选片规则已并入[已有素材再剪辑](../../skills/film-production/references/reediting.md)。
