---
name: a2v-visual-review
description: 仅当用户明确要求生成后审片、画面效果审查或指定媒体观察时，读取真实图片、源帧与视频并给有帧号和哈希的视觉结论。精美、高品质、正式制作或生成测试不触发本技能；不生成或重拍媒体、不改剧本、不审全文逐字映射、不调用其他技能。
---

# 从真实画面判断品质与衔接

仅接受用户明确授权的画面观察任务，先登记该授权原文和具体范围，再读取相应单幅图、片段、源帧、参考或成片并报告。制作任务中的“精美”“高品质”“正式环境”“完整交付”与一般测试都不构成审片授权；没有明确观察请求时不抽帧、不执行本技能，visual_review=not_requested。独立使用不要求完整导演计划，不加载其他技能。

读取自有[商业品质观察](references/commercial-quality.md)。输入路径与输出目录由调用者传入；本项目抽帧、媒体处理和运行测试在MA。本机下载图可查看，不能替代MA的运行和渲染证据。

已明确授权美术或FUI效果审查时同时读[美术实现观察](references/art-direction-observation.md)，看该范围的主体、层级、结构、材料、排版与叠化是否成立，不以空泛风格词给通过。报告只提供发现与建议，不自行追加付费重拍、重渲或版本选优；用户明确要求按问题修正时由调用者安排制作。

## 真实输入

自然语言或`a2v.visual-review-request/1`：task_id/output_dir必需；assets[]每项asset_id/path/sha256/kind，requirements[]为本次具体品质和连贯要求。reference_assets、plan_ref、source_frames、cut_points可省略；未知项为空，不编参考。

观察前读取真实元数据、图片/源帧存在性与内容。视频保源到帧映射：源fps、实际帧号、PTS/时间码与媒体哈希。CFR按真实帧定位，VFR按PTS，不能平均fps推精确源帧。

## 观察步骤

1. 写本次要求：产品轮廓/材质、主体层级、光色、动作与接点中的适用项。有人物身份要求才观察身份，不替用户补严格相似度目标。
2. 实际用图像读取能力打开首、中、极值、末关键帧和多视角材料/线框图。报告每图实际路径与来源。代码注释、prompt、渲染数值和文件大小均不是观察。
3. 动作看完整动作窗的连续帧/可用视频理解。运动稳定必须涵盖起势、路径、接触、反馈和停稳；只有四张图不能写全段无闪烁。
   高节奏广告的开头分别定位首次产品操作及即时反馈，核前五秒有没有真正发生；产品只在背景出现、人物完成无关准备不算用途兑现。采样只能证明对应时点可见状态，完整动作是否拖沓仍需连续窗。联系表空格不能当源视频黑帧。
4. 接点看cut前后各实际短窗，逐项看产品盖色与轮廓、位置占幅、光向、动作方向、背景关系和字幕留白。明确有动机的切换和需要连续的状态。
5. 提供pass/revise/pending/not_applicable。每结论给帧/时间码、可见事实及对要求的影响。有缺陷列具体修订对象和原因，不用无依据审美分数。

可检查代码lookdev，再检查合成当前版。更改媒体、灯、模型、字幕/字体或剪辑后旧报告只属历史，重新观察受影响范围并绑定当前哈希。审查不生成、不重试、不替换资产，也不在技能中组织失败恢复。

剧本创意由实际开头、事件吸引力和结尾兑现判断；本技能不做全文逐字逐句对照。人物图拒绝、服务技术失败属于别的问题，不把其pending误写成产品审美缺陷。

## 结果与完成条件

`output_dir/source/reviews/visual/visual-review.vNNN.json`及同版.md：

```json
{
  "contract_version": "a2v.visual-review/1",
  "task_id": "实际task",
  "version": "v001",
  "status": "pending",
  "observed_at": null,
  "observer": null,
  "bindings": [],
  "observations": [],
  "findings": [],
  "scope": {"still_frames": [], "motion_windows": [], "cut_points": []},
  "limitations": []
}
```

bindings[]统一role/path/sha256；observations[]含asset_id/frame或PTS/image_path/visible_fact；findings[]含requirement_id/status/evidence_refs/reason/change_request。时间由脚本读，执行者身份取真实会话，不虚构人审。

所有适用硬要求实际观察且满足才pass；未读图、缺运动窗、缺真人接点输入则对应pending。静帧通过可单独报告，但不能冒充全片验收。报告记录有依据的品质判断，不声称已证明广告转化率或用户认可。

## Optional reference experience

Optional: when relevant, consult the notes in `References/Experience/`. These notes do not change the Skill's required workflow or acceptance criteria.
