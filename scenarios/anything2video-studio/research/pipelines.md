# 流水线项目源码核查

2026-11-21；5项目真实源码阅读，未运行上游付费模型或完整渲染。默认分支均main。采纳的是机制，独立实现，不复制上游源码。

## charliewwdev/OpenMontage

Commit `481aeca47491b095274bb93ad96b9e82d1b8a19e`；许可证 AGPL-3.0。

- [tools/base_tool.py:86](https://github.com/charliewwdev/OpenMontage/blob/481aeca47491b095274bb93ad96b9e82d1b8a19e/tools/base_tool.py#L86)：工具契约区分执行位置、确定性、恢复、资源和重试策略。
- [tools/video/seedance_ark.py:567](https://github.com/charliewwdev/OpenMontage/blob/481aeca47491b095274bb93ad96b9e82d1b8a19e/tools/video/seedance_ark.py#L567)：真实Ark create/query/cancel/download/probe；668处保留已有task ID后query恢复，付费POST不自动重试。
- [lib/checkpoint.py:293](https://github.com/charliewwdev/OpenMontage/blob/481aeca47491b095274bb93ad96b9e82d1b8a19e/lib/checkpoint.py#L293)：前序阶段、批准证据与阶段状态同步落盘；临时文件替换与历史保存。
- [tools/pipeline/shot_job_manager.py:278](https://github.com/charliewwdev/OpenMontage/blob/481aeca47491b095274bb93ad96b9e82d1b8a19e/tools/pipeline/shot_job_manager.py#L278)：镜头状态和成本账本；失败写preferred_provider只是hint，不是真实fallback执行。
- [tools/analysis/drama_visual_qa.py:102](https://github.com/charliewwdev/OpenMontage/blob/481aeca47491b095274bb93ad96b9e82d1b8a19e/tools/analysis/drama_visual_qa.py#L102)：文件检查+三帧采样+接收agent_findings；不等于工具自己调用视觉模型。
- [tools/audio/audio_mixer.py:479](https://github.com/charliewwdev/OpenMontage/blob/481aeca47491b095274bb93ad96b9e82d1b8a19e/tools/audio/audio_mixer.py#L479)：FFmpeg旁白/音乐/SFX独立轨、sidechain ducking、时长和响度。
- [tools/video/video_compose.py:2285](https://github.com/charliewwdev/OpenMontage/blob/481aeca47491b095274bb93ad96b9e82d1b8a19e/tools/video/video_compose.py#L2285)：导出后检查时长漂移/黑帧/音量/制作承诺。

取舍：采用工件、分步恢复、音轨和证据门禁，独立实现；不引入本地扩散全集，也不照搬默认人工审批。

## nodetool-ai/nodetool

Commit `48b371b8695052506ec25f0e7102cb5ba19d979e`；许可证 AGPL-3.0。

- [packages/agents/src/capabilities/video-production.ts:381](https://github.com/nodetool-ai/nodetool/blob/48b371b8695052506ec25f0e7102cb5ba19d979e/packages/agents/src/capabilities/video-production.ts#L381)：冻结reviewed plan fingerprint；1557核对revision/provider/输入，变更时不提交。
- [packages/agents/src/capabilities/video-production.ts:1505](https://github.com/nodetool-ai/nodetool/blob/48b371b8695052506ec25f0e7102cb5ba19d979e/packages/agents/src/capabilities/video-production.ts#L1505)：恢复已有candidate，生成selected=false，先保存再采用；没有持久资产则失败。
- [packages/agents/src/capabilities/video-production.ts:1895](https://github.com/nodetool-ai/nodetool/blob/48b371b8695052506ec25f0e7102cb5ba19d979e/packages/agents/src/capabilities/video-production.ts#L1895)：采用候选重新核对目标revision、授权范围及target。
- [packages/runtime/src/providers/byteplus-provider.ts:473](https://github.com/nodetool-ai/nodetool/blob/48b371b8695052506ec25f0e7102cb5ba19d979e/packages/runtime/src/providers/byteplus-provider.ts#L473)：视频创建返回ID后记录收据，付费POST不自动重试；507查询/下载retry和AbortSignal。
- [packages/agents/src/capabilities/jobs.ts:164](https://github.com/nodetool-ai/nodetool/blob/48b371b8695052506ec25f0e7102cb5ba19d979e/packages/agents/src/capabilities/jobs.ts#L164)：任务日志与trace关联，本地cancel与上游cancel分开。
- [packages/agents/src/capabilities/timeline-audio-bake.ts:43](https://github.com/nodetool-ai/nodetool/blob/48b371b8695052506ec25f0e7102cb5ba19d979e/packages/agents/src/capabilities/timeline-audio-bake.ts#L43)：音频source time明确映射到时间线和目标素材时间。

取舍：采用候选/选择分离、输入签名、收据与时间映射；普通大仓库克隆未完成，取得blob:none元数据与固定commit关键公开源文件；未完整审计所有导出/GPU路径。

## alibaba/lumenx

Commit `f2a02e23171447c939e7d8e1386b24d17049bbf1`；许可证 MIT。

- [src/apps/comic_gen/pipeline.py:72](https://github.com/alibaba/lumenx/blob/f2a02e23171447c939e7d8e1386b24d17049bbf1/src/apps/comic_gen/pipeline.py#L72)：project/series/library JSON持久化与RLock，部分后台任务仍内存dict。
- [src/apps/comic_gen/pipeline.py:111](https://github.com/alibaba/lumenx/blob/f2a02e23171447c939e7d8e1386b24d17049bbf1/src/apps/comic_gen/pipeline.py#L111)：重启将pending/processing标failed，明确不自动重跑避免计费；新实现保存ID后恢复查询。
- [src/apps/comic_gen/models.py:126](https://github.com/alibaba/lumenx/blob/f2a02e23171447c939e7d8e1386b24d17049bbf1/src/apps/comic_gen/models.py#L126)：图像视频variants与VideoTask；收藏标签不等于通过QA。
- [src/models/factory.py:8](https://github.com/alibaba/lumenx/blob/f2a02e23171447c939e7d8e1386b24d17049bbf1/src/models/factory.py#L8)：默认Seedance经MuleRouter；旧doubao.py:66另有真实Ark SDK但无限轮询/参数写prompt。
- [src/apps/comic_gen/audio.py:63](https://github.com/alibaba/lumenx/blob/f2a02e23171447c939e7d8e1386b24d17049bbf1/src/apps/comic_gen/audio.py#L63)：对白、voiceID、instructions快照hash判断音频过期；BGM目录实际只有catalog。
- [src/apps/comic_gen/export.py:27](https://github.com/alibaba/lumenx/blob/f2a02e23171447c939e7d8e1386b24d17049bbf1/src/apps/comic_gen/export.py#L27)：ExportManager写dummy video content，不作为可用导出。
- [src/apps/comic_gen/pipeline.py:2854](https://github.com/alibaba/lumenx/blob/f2a02e23171447c939e7d8e1386b24d17049bbf1/src/apps/comic_gen/pipeline.py#L2854)：另一路merge_videos有真实FFmpeg concat/H264/AAC/faststart/timeout。

取舍：采用资产库、多候选和音频stale机制；排除默认下载Demucs、dummy export、跳过缺镜头和自动取首个候选。

## seme-org/open-director

Commit `16922ab34c905b6c2983fbb844fc62c9cc3ed2c9`；许可证 LGPL-3.0。

- [apps/web/src/app/api/agent-chat/route.ts:31](https://github.com/seme-org/open-director/blob/16922ab34c905b6c2983fbb844fc62c9cc3ed2c9/apps/web/src/app/api/agent-chat/route.ts#L31)：confirmDirectorBrief决定graph起点与needsConfirmation；生产brief值得采用，审批策略由本项目授权决定。
- [apps/web/src/server/agent/media-provider.ts:55](https://github.com/seme-org/open-director/blob/16922ab34c905b6c2983fbb844fc62c9cc3ed2c9/apps/web/src/server/agent/media-provider.ts#L55)：已核查接口只支持image/TTS/BGM，没有I2V/T2V；成片可以是图像合成。
- [apps/web/src/server/agent/providers/wavespeed.ts:77](https://github.com/seme-org/open-director/blob/16922ab34c905b6c2983fbb844fc62c9cc3ed2c9/apps/web/src/server/agent/providers/wavespeed.ts#L77)：真实submit/prediction轮询、状态归一和deadline；提交未知恢复未核实。
- [apps/web/src/server/agent/media-provider.ts:130](https://github.com/seme-org/open-director/blob/16922ab34c905b6c2983fbb844fc62c9cc3ed2c9/apps/web/src/server/agent/media-provider.ts#L130)：toolCall状态、asset来源和任务依赖数据库记录；runner-executor按task ID复用。
- [apps/web/src/server/queue/adapter.ts:65](https://github.com/seme-org/open-director/blob/16922ab34c905b6c2983fbb844fc62c9cc3ed2c9/apps/web/src/server/queue/adapter.ts#L65)：BullMQ真实渲染队列，attempts=1，无自动重试。
- [apps/render/src/asset-processor.ts:225](https://github.com/seme-org/open-director/blob/16922ab34c905b6c2983fbb844fc62c9cc3ed2c9/apps/render/src/asset-processor.ts#L225)：下载/探测/拼接音频，过长时加速；不默认采用无限加速旁白。
- [apps/render/src/renderer.ts:75](https://github.com/seme-org/open-director/blob/16922ab34c905b6c2983fbb844fc62c9cc3ed2c9/apps/render/src/renderer.ts#L75)：FFCreator真实渲染，worker保存RENDER资产与完成状态。

取舍：采用数据库任务资产关联和独立渲染执行；不把宣传解释为已有真实I2V。中止大量LFS媒体下载，源码已取得；上游render环境未运行验证。

## ThinkFlowLab/OpenDirector

Commit `bf47361486398905bec3f0cb019bd2ba7555b340`；许可证 Apache-2.0。

- [packages/core/src/opendirector/domain/creation/generation.py:285](https://github.com/ThinkFlowLab/OpenDirector/blob/bf47361486398905bec3f0cb019bd2ba7555b340/packages/core/src/opendirector/domain/creation/generation.py#L285)：生命周期/执行阶段/恢复策略分离；325 submission_unknown要求review且不自动resume，remote恢复需要externalTaskId。
- [packages/core/src/opendirector/application/creation_generation.py:327](https://github.com/ThinkFlowLab/OpenDirector/blob/bf47361486398905bec3f0cb019bd2ba7555b340/packages/core/src/opendirector/application/creation_generation.py#L327)：Job与InputSnapshot冻结adapter参数；OS锁避免多进程发现同一job。
- [packages/core/src/opendirector/integrations/volcengine.py:145](https://github.com/ThinkFlowLab/OpenDirector/blob/bf47361486398905bec3f0cb019bd2ba7555b340/packages/core/src/opendirector/integrations/volcengine.py#L145)：有externalTaskId只query，不再POST；submitted回调立即持久化，result_ready先登记后下载，retry仅read。
- [packages/core/src/opendirector/application/creation_generation.py:622](https://github.com/ThinkFlowLab/OpenDirector/blob/bf47361486398905bec3f0cb019bd2ba7555b340/packages/core/src/opendirector/application/creation_generation.py#L622)：remote/download/local分别恢复，核查模型连接快照；取消意图不能变新提交。
- [packages/core/src/opendirector/application/creation_generation.py:504](https://github.com/ThinkFlowLab/OpenDirector/blob/bf47361486398905bec3f0cb019bd2ba7555b340/packages/core/src/opendirector/application/creation_generation.py#L504)：保存bytes与采用分离，revision冲突只重试注册；537 fingerprint核查迟到结果，保留而不覆盖当前编辑。
- [src/canvas/timelineRender.ts:26](https://github.com/ThinkFlowLab/OpenDirector/blob/bf47361486398905bec3f0cb019bd2ba7555b340/src/canvas/timelineRender.ts#L26)：真实Canvas+Mediabunny浏览器MP4编码；creation_canvas.py:444后端检查上传成片规格。
- [packages/core/src/opendirector/application/creation_timeline_packages.py:68](https://github.com/ThinkFlowLab/OpenDirector/blob/bf47361486398905bec3f0cb019bd2ba7555b340/packages/core/src/opendirector/application/creation_timeline_packages.py#L68)：按editor revision导出timeline、带fingerprint媒体、字体许可证与包体积限制。

取舍：重点采用未知提交保护、分步恢复、输入签名/下游失效、多版本与可编辑工程包；本项目使用独立FFmpeg渲染，不依赖浏览器页面保持打开。

## 本项目的实施映射

阶段工件与镜头任务账本 → film-production/references/contract.md、scripts/jobs.py；未知提交禁止重提 → jobs.py 状态机；reference/edit内容签名及下游失效 → jobs.py configure；候选与选用分离 → manifest candidates与selected_candidate_id；画面判断和技术检查分开 → measure.py与quality-review.json；正式交付检查 → 本地MA控制器与verify_run.py。
