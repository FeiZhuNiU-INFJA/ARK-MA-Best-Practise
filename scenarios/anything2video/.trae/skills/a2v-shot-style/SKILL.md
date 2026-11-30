---
name: a2v-shot-style
description: 为知识讲解、生活剧情、产品展示、抽象原理与代码视频选择视觉风格、摄影语法、声画信息分工和文字特效。输出独立视觉策略合同及人读策略，不生成媒体、不安排制作DAG、不调用其他技能、不做生成后审片。
---

# 用画面和声音分别推进理解

输入本次需求、已定剧本或实际素材事实、目标时长/画幅与当前可用能力摘要。调用者提供已授权output_dir；只写该目录source/style内的新版本`style-strategy.vNNN.json`及同版Markdown，不探查环境或目录，不调用其他技能。完整内容由当前需求决定，不能沿用教材的尺寸、帧率、时长或假设能力。

先回答三个问题：观众第一眼要看到什么，理解在哪一刻发生变化，最后记住什么。把主视觉选成一个明确世界：自然生活摄影、暖白编辑图解、材料工作室、纸张手绘、暗色光学实验等。选一种主体系再加有目的的变化，不把蓝紫HUD、持续粒子或大字弹跳当作普适高级感。具体方法见[场景与工具](references/scene-craft.md)及[声画与文字](references/information-and-type.md)。

## 正常工作

1. 读取给定需求及完整剧本；事实不足的精确数字保未知。按内容组织开场、解释/冲突、反馈及收尾，不逐字复述可见动作。
2. 每个内容单元填写观众问题、screen_message、spoken_advance和visual_event。screen_message通常是一个短概念；spoken_advance提供原因、证据、例子、关系或人物反应。二者同义复述时改写声音。人物全句字幕是可访问性文字，不参与此去重删减。
3. 按可见任务选当前摘要中真实可用的工具类别。真人、生活口语与接触动作优先摄影生成；实体模型优先实际图生3D资产；精确文字、抽象因果、箭头、粒子场与屏幕效果用确定性代码。Three负责导入实体资产后的布光、相机、动画及逐帧渲染；WebGL适合光场、像素处理与双源交接；Canvas/矢量适合清楚图解；Remotion适合复杂字排/组动画。不能因要覆盖能力名称给每条片塞所有工具。未明确要求时不选Blender。
4. 写风格依据与反例边界：光从何处来，材料如何区分，镜头怎样指向主焦点，文字如何避让脸/商品/字幕。具体叠层只解释事件，代码主片同样可加标题、关系线和短光效；主工程已讲清的内容不再复制一层。
5. 给需要精确画面文字的单元自由设计字体与字形、字重、层级、字距、版式、材质和运动，并落实实际字体或字形资产来源。允许多个字族搭配、场景间有动机地换字形；用主次角色、比例、色彩关系与转变动机保持连贯，不要求全片一个字族。先保证墨迹边界、对比和阅读时间，再落实表现。遮罩揭字、字距收拢、空心转实心、短压印、标记底色与一次高光只作方法示例，type_treatment可描述这些之外的原创工艺；不把内置参数枚举当作创作菜单或创意上限。

## 输出合同

`a2v.style-strategy/1`：

- task_id、revision、output_dir、input_sources：实际输入与来源；未生产的文件只标planned。
- visual_world：主世界、palette、lighting、materials、camera_language、typography_system。
- content_units[]：unit_id、audience_question、screen_message、spoken_advance、visual_event、redundancy_decision、suggested_capability_class、selection_reason、overlay_intent、type_treatment、protected_content。
- asset_constraints：实体模型来源、运动参考职责、准确文字与人物原声边界。
- unknowns、scope：本策略只做设计；未知原理或资产不假装已验证。

正文不强制逐帧镜表。下游读取策略后自行落实正式规格、真实工具参数、生产依赖和图层消费。合同不预填provider字段、不硬编码技能名、不把建议工具当已制作结果。

## Optional reference experience

Optional: when relevant, consult the notes in `References/Experience/`. These notes do not change the Skill's required workflow or acceptance criteria.
