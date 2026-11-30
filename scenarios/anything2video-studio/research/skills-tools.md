# 视频技能与执行工具：源码核查

核查日期：2026-11-21。7个仓库全部取得浅克隆并固定HEAD；仅源码阅读，没有运行上游Provider或渲染器。以下采用项是本项目独立实现的设计借鉴，不是代码复制。

## sb-dev/video-production-skills

- Commit：`5e82bb9a188d3cfc83cae0979cc39737011411b9`；许可证：Apache-2.0。
- [skills/video-production/SKILL.md:65](https://github.com/sb-dev/video-production-skills/blob/5e82bb9a188d3cfc83cae0979cc39737011411b9/skills/video-production/SKILL.md#L65)：制品决定最小制作路径；分镜语义与可执行镜头计划分离；scene/object sheet 作为连续性锚。
- [skills/video-production/commands/refine.md:18](https://github.com/sb-dev/video-production-skills/blob/5e82bb9a188d3cfc83cae0979cc39737011411b9/skills/video-production/commands/refine.md#L18)：按缺陷所属层返工，保留已接受属性和版本 lineage。
- [skills/video-evaluate/scripts/detect-motion-artifacts.ts:151](https://github.com/sb-dev/video-production-skills/blob/5e82bb9a188d3cfc83cae0979cc39737011411b9/skills/video-evaluate/scripts/detect-motion-artifacts.ts#L151)：亮度差尖峰、周期与事件合并是实际运动异常检测；不是通用视觉模型评分。
- 取舍/限制：上游昂贵生成需人工审批不照搬；现有用户授权自主完成。亮度差不能证明动作语义/物理正确。

## Vincentwei1021/video-shotcraft

- Commit：`075b548c2405a07b77129eb448b0b504fc60dea3`；许可证：Apache-2.0。
- [references/shots/ui-entrance/row-embed.md:1](https://github.com/Vincentwei1021/video-shotcraft/blob/075b548c2405a07b77129eb448b0b504fc60dea3/references/shots/ui-entrance/row-embed.md#L1)：意图、能量、参数、声音和准确 demo 建立表达机制到实现的镜头卡索引。
- [template/src/workbench.ts:1](https://github.com/Vincentwei1021/video-shotcraft/blob/075b548c2405a07b77129eb448b0b504fc60dea3/template/src/workbench.ts#L1)：镜头/转场/字幕/SFX 时序表只保留一个事实来源。
- [references/final-review.md:3](https://github.com/Vincentwei1021/video-shotcraft/blob/075b548c2405a07b77129eb448b0b504fc60dea3/references/final-review.md#L3)：终检对照制作基准、成片与准确参考；缺输入写无法验证。
- 取舍/限制：固定hold与发布会品牌结尾来自产品宣传片经验，不作所有类型的统一硬门。

## remotion-dev/skills

- Commit：`6f55706d1069e512430582ad86e4e57dc07afe1b`；许可证：未核实：Git tree 无许可证文件。
- [skills/remotion-best-practices/remotion-markup/multi-scene-video.md:3](https://github.com/remotion-dev/skills/blob/6f55706d1069e512430582ad86e4e57dc07afe1b/skills/remotion-best-practices/remotion-markup/multi-scene-video.md#L3)：场景组件与显式from/durationInFrames；转场总时长计算重叠。
- [skills/remotion-best-practices/remotion-markup/calculate-metadata.md:10](https://github.com/remotion-dev/skills/blob/6f55706d1069e512430582ad86e4e57dc07afe1b/skills/remotion-best-practices/remotion-markup/calculate-metadata.md#L10)：以素材实测结果计算时长和尺寸，不凭文字猜测。
- [skills/remotion-best-practices/remotion-saas/rendering.md:23](https://github.com/remotion-dev/skills/blob/6f55706d1069e512430582ad86e4e57dc07afe1b/skills/remotion-best-practices/remotion-saas/rendering.md#L23)：bundle、selectComposition、renderMedia和进度回调属于代码示例；本次不是渲染引擎源码审计。
- 取舍/限制：不复制未核实授权的代码；采用时间线/API机制，自行实现。只在图文动效需要时可选接入，端到端任务已授权导出。

## heygen-com/hyperframes

- Commit：`2f23fbd3649c4adc5e29fb82c0ceadfd0b3587f0`；许可证：Apache-2.0；素材另有声明。
- [skills/hyperframes/SKILL.md:18](https://github.com/heygen-com/hyperframes/blob/2f23fbd3649c4adc5e29fb82c0ceadfd0b3587f0/skills/hyperframes/SKILL.md#L18)：秒制半开时间区间、稳定ID/素材路径、禁止实时网络或非种子随机影响可见结果。
- [packages/lint/src/shouldBlockRender.ts:5](https://github.com/heygen-com/hyperframes/blob/2f23fbd3649c4adc5e29fb82c0ceadfd0b3587f0/packages/lint/src/shouldBlockRender.ts#L5)：errors/warnings与strict flags决定是否阻断render。
- [packages/engine/src/services/riskFrames.ts:9](https://github.com/heygen-com/hyperframes/blob/2f23fbd3649c4adc5e29fb82c0ceadfd0b3587f0/packages/engine/src/services/riskFrames.ts#L9)：风险帧扫描有预算，覆盖过高回退到截图；frameCapture.ts:479处理新背景图decode等待和超时。
- 取舍/限制：真实Puppeteer+FFmpeg引擎可作可选HTML后端；不复制品牌推广/default1080p/30fps或无测量地复制内部阈值。

## scenario-labs/skills

- Commit：`76cbc0b314b8baeea180bb2193f6ee44a415b49b`；许可证：MIT。
- [skills/scenario-video/SKILL.md:24](https://github.com/scenario-labs/skills/blob/76cbc0b314b8baeea180bb2193f6ee44a415b49b/skills/scenario-video/SKILL.md#L24)：先发现模型schema、上传和估价，再异步run/wait；等待超时不重复提交。
- [skills/scenario-seedance-storyboard/references/chained-lane.md:14](https://github.com/scenario-labs/skills/blob/76cbc0b314b8baeea180bb2193f6ee44a415b49b/skills/scenario-seedance-storyboard/references/chained-lane.md#L14)：N镜头N+1边界帧，按能力约束时长；边界姿态chain适合连续运动。
- [skills/scenario-refine-loop/SKILL.md:25](https://github.com/scenario-labs/skills/blob/76cbc0b314b8baeea180bb2193f6ee44a415b49b/skills/scenario-refine-loop/SKILL.md#L25)：固定baseline、只变化一项、局部修复、可验证rubric和迭代上限。
- 取舍/限制：Quality Gate只支持图像且为Enterprise add-on（skills/scenario-quality-gate/SKILL.md:11）；不能宣称视频评分。采用机制，生成仍固定Seedream/Seedance。

## Zulko/moviepy

- Commit：`211e4b15f6ce4f34a6a9efbfff40590e43a68f77`；许可证：MIT（LICENCE.txt）。
- [moviepy/video/compositing/CompositeVideoClip.py:298](https://github.com/Zulko/moviepy/blob/211e4b15f6ce4f34a6a9efbfff40590e43a68f77/moviepy/video/compositing/CompositeVideoClip.py#L298)：明确时间线、素材引用与duration累加，按时间选择源帧。
- [moviepy/video/io/ffmpeg_writer.py:262](https://github.com/Zulko/moviepy/blob/211e4b15f6ce4f34a6a9efbfff40590e43a68f77/moviepy/video/io/ffmpeg_writer.py#L262)：writer context逐帧写FFmpeg，显式codec/preset/threads/audio/pixel format。
- [moviepy/video/compositing/CompositeVideoClip.py:217](https://github.com/Zulko/moviepy/blob/211e4b15f6ce4f34a6a9efbfff40590e43a68f77/moviepy/video/compositing/CompositeVideoClip.py#L217)：资源所有权清晰，调用方仍需关闭其他源clip。
- 取舍/限制：是编辑库，不是导演/生成/连续性判断。默认chain不校尺寸、compose取最大画幅和最高fps，因此先显式conform；本实现先用FFmpeg避免Python逐帧开销。

## ahujasid/blender-mcp

- Commit：`a5a8acf2c6ae44a73670e0caf34663f16456d645`；许可证：MIT。
- [src/blender_mcp/server.py:774](https://github.com/ahujasid/blender-mcp/blob/a5a8acf2c6ae44a73670e0caf34663f16456d645/src/blender_mcp/server.py#L774)：工具返回执行结果、exception_type、message、traceback。
- [src/blender_mcp/server.py:215](https://github.com/ahujasid/blender-mcp/blob/a5a8acf2c6ae44a73670e0caf34663f16456d645/src/blender_mcp/server.py#L215)：send+receive串行锁防止同一Blender连接返回串线；不并行修改同一场景。
- [src/blender_mcp/guides/animation.md:64](https://github.com/ahujasid/blender-mcp/blob/a5a8acf2c6ae44a73670e0caf34663f16456d645/src/blender_mcp/guides/animation.md#L64)：帧条/相机视图检查popping、穿插、脚滑和循环接缝。
- 取舍/限制：safe_mode.py:1说明默认任意代码执行且仅MCP路径可选限制，bundled/addon.py:2445实际exec；MCP不是隔离沙箱。只采用可选3D执行思想，默认直接沙箱Blender CLI。

## 综合取舍

采用阶段制品、逐镜可验证动作、按缺陷归属的局部修复、单一时间线、能力schema发现、持久化任务与受限迭代。将技术有效性、视觉语义符合性和时间连续性分开验收；静态抽帧不能替代完整运动与音画审查。FFmpeg是默认确定性编辑后端；Remotion/Hyperframes/Blender按需要选择，不强制每条视频使用所有技法。

复跑：`git clone --depth 1 https://github.com/<owner>/<repo> /tmp/a2v-research/<owner>--<repo>`，记录HEAD，读取上述路径与许可证。所有外部模型/素材/引擎服务条款需独立核查；本项目不复制上游源码。
