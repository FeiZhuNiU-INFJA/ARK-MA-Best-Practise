# 短剧、重述、生成镜头与任务恢复

核查日期为 2026-11-24。从合集的短剧、制片流水线、Seedance 和 ComfyUI 四个分区抽取七个项目，只读固定提交的源码、测试或制作规程。仓库自带示例可说明它怎样组织任务；此处没有运行上游程序、调用模型或评价成片画质。下文针对 Studio 的建议均为调研推论。

## 编剧和剪辑能直接使用的做法

**zenstory-ai/drama-skills · 分开记录固定外观和剧情引起的状态变化。** 它的创作规程只登记会影响后续镜头的变化，并写明触发场景和有效范围。人物把钥匙交给同伴后，后续镜头使用新的持有者；回忆可沿用过去的状态，返回主线时再接回。它还提供了可执行的镜头配色流程：对同场景连续镜头的通道均值、离散程度取中位数，向目标做有界修正；显式调过色及标记保持原样的镜头不参加计算。Studio 已审核身份参考与镜头端点。新增价值是用“谁在何时改变了什么”复查隔镜、隔场的叙事；调色则适用于相同布光下的跳变。切到逆光、闪回或日夜变化时保留原本意图。[连戏规程](https://github.com/zenstory-ai/drama-skills/blob/9055a84f6563c04fa43b599e1dbd3a216884fdde/skills/short-drama-assets/references/continuity-and-locks.md#L3-L24) · [按场次匹配的实现](https://github.com/zenstory-ai/drama-skills/blob/9055a84f6563c04fa43b599e1dbd3a216884fdde/skills/short-drama-edit/scripts/edit_tool.py#L2915-L2964) · [Studio 现有镜头契约](../../skills/film-production/references/contract.md)

**zenstory-ai/video-recap-skills · 为原片中必须听见的话或声音留窗口。** 渲染器把源剪辑的 `keep_windows` 和采用区间取交集，再映射到成片时间，与解说起止逐段比对。冲突默认给警告，严格模式可拒绝。其 cover 裁切还允许每段指定 0–1 的焦点，生成相应 FFmpeg 裁切偏移；这是单个裁切焦点，连续追踪运动主体还需要随时间变化的构图。Studio 已能按实测配音排字幕、压低背景，混剪时可先圈证词、包袱、锁止声，再将新解说放进空档。若素材变速，换算保护窗还要纳入倍率；上游此处公式直接相减，不能照抄到变速轨。[窗口、告警和竖版裁切实现](https://github.com/zenstory-ai/video-recap-skills/blob/41597bf23c4b0782286705ad2726a690406d7165/skills/video-recap/scripts/render.py#L81-L141) · [Studio 时间线](../../skills/film-production/references/timeline-audio.md)

**ATH-MaaS/Pixelle-Video · 让素材能支持的画面决定台词。** 素材驱动分支先把已有文件及内容描述送进结构化脚本生成，再把每场映射回素材。适合用户交来一批实拍片，希望剪出人物或产品故事。实现中有一处影响事实准确性的降级行为：模型写错路径时按同名文件修正；仍找不到则拿索引第一项代替。Studio 可借鉴先做素材索引、后写解说，但引用失败应回到具体资产 ID、哈希和可见区间重新选择。同仓 Seedance 客户端默认型号为 2.0，模型参数应继续以本地 2.5 适配器为准。[选材、回退与镜头映射](https://github.com/ATH-MaaS/Pixelle-Video/blob/848b054e4fae40dabc62ec58e960b573e83793ac/pixelle_video/pipelines/asset_based.py#L345-L447) · [Seedance 客户端](https://github.com/ATH-MaaS/Pixelle-Video/blob/848b054e4fae40dabc62ec58e960b573e83793ac/pixelle_video/services/api_services/video_seedance.py#L47-L82)

## 生成前预演与生成后交接

**AtlasCloudAI/awesome-seedance-2.5-prompts-skills · 先用分镜板淘汰不成立的构图。** 脚本读取九宫格等分镜图的实际尺寸，按配置行列裁成候选帧；`GRID_ONLY` 和 `REFS_ONLY` 能在视频阶段前停下。多参考模式可为每段选择引用，再按镜头意图追加上段尾帧；指定保留原声时，拼接前逐段确认音轨存在，裁重复帧时声音也相应裁短。可先用这一方法排查轴线、遮挡和转场，再给需要精确身份的镜头提供独立清晰参考。上游固定按 30 fps 拼接，并在某些步骤按输出文件存在跳过生成。Studio 应沿用项目帧率与输入哈希，跨镜接续仍需看实际运动速度及切点。[分镜图裁切](https://github.com/AtlasCloudAI/awesome-seedance-2.5-prompts-skills/blob/26f7ff581b19bc46ba9dc94315a29158d483187b/skills/seedance-2-5-skill/scripts/generate.mjs#L174-L197) · [保留原声、分段参考与缓存判断](https://github.com/AtlasCloudAI/awesome-seedance-2.5-prompts-skills/blob/26f7ff581b19bc46ba9dc94315a29158d483187b/skills/seedance-2-5-skill/scripts/generate.mjs#L222-L290)

**woodfantasy/Seedance-ShotDesign-Skills · 把提示词里的冲突定位到同一时间段。** 校验脚本按时间片找同时出现的快/慢、推近/拉远，另查静音和保留对白冲突。可在拟生成的复杂运镜里先区分“先推后拉”和同一拍要求相反运动。脚本基于词表，语义完整性和画面是否做到要靠结果验收。其契约还列有最长 180 秒等供应面；Studio 的普通 2.5 视频请求按本地实现校验 4–30 秒或自动时长，超出的叙事可拆成镜头再合成。[冲突实现](https://github.com/woodfantasy/Seedance-ShotDesign-Skills/blob/05e5c3f1aded04d816d71a2c376d132b9a2f5aaf/scripts/validate_prompt.py#L445-L489) · [供应面规程](https://github.com/woodfantasy/Seedance-ShotDesign-Skills/blob/05e5c3f1aded04d816d71a2c376d132b9a2f5aaf/references/prompt-contracts.md#L62-L81) · [Studio 实际参数](../../skills/film-production/references/seed-media.md)

**Kosinkadink/ComfyUI-VideoHelperSuite · 分开原片与实际载入帧的时钟。** 视频加载节点按帧率、跳过开头和每 N 帧取一帧推导代理帧间隔，分别返回原始及载入帧率、帧数、时长和尺寸。若目标格式需要特定帧数余数，还可能截掉尾部。Studio 可在提供快速动作的视频参考或审片代理时同时记录源入点和采样率，回原片查接触点。例：24 fps 恒帧率源片从第 48 帧开始，每 3 帧取一帧，未额外重采样时，代理第 8 帧约对应源第 72 帧。含变帧率或额外重采样的素材应按实际显示时间戳查回。该节点依赖 ComfyUI、张量与其运行环境；上述时钟记录也可用现在的 FFmpeg 实现。[加载、截帧和两组元数据](https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite/blob/4d907bee61e92c2e65af3bd6383a4e4d356126d1/videohelpersuite/load_video_nodes.py#L388-L421)

## 制片任务中断时怎样判定能否续跑

**ArcReel/ArcReel · 将已写入素材版本和供应商仍在处理分开核对。** 进程恢复时，先用原任务 ID 在素材版本历史中查已提交的视频结果，可据此恢复任务成功状态。仍未完成的视频走另一条分支，检查提交检查点、供应商身份、任务 ID 与该供应商是否支持续跑。图片、声音或其他缺少可恢复凭证的运行中任务有单独的失败原因。Studio 已有任务哈希、异步状态和预算约束，可从中借鉴“供应商已完工、文件已写入、工程已采纳”三个阶段分别取证。特别适合排查生成成功但下载或挂载中断；是否能恢复仍取决于当前供应商实际返回的信息。[已提交版本回查](https://github.com/ArcReel/ArcReel/blob/1286ad8cf8ceffb498095896b0fed270cf6e2a95/lib/generation/restart_recovery.py#L50-L74) · [任务分类与续跑条件](https://github.com/ArcReel/ArcReel/blob/1286ad8cf8ceffb498095896b0fed270cf6e2a95/lib/generation/restart_recovery.py#L219-L304) · [Studio 恢复约定](../../skills/film-production/references/recovery.md)

## 可先验证的三个镜头

| 场景 | 建议的小规模比较 | 怎么判断是否有用 |
|---|---|---|
| 偏侧拍摄的操作教程转竖版 | 同一镜头对比中央裁切、按手和卡扣选焦点、完整画面加边；圈出闭合原声的保护窗 | 目标尺寸能看清卡扣，闭合时能听见一声，解说没有盖掉它 |
| 隔场出现的关键道具 | 分别用固定外观参考、固定外观加持有者及开合状态接力，复查间隔数镜后再次出现的一幕 | 道具本体外观稳定，持有者与动作结果能沿剧本追溯 |
| 已有连续镜头的追加生成 | 用分镜格决定构图，核准接点再生成；从定稿截取切点及两侧短段，核实视觉、运动和原声 | 接近共同端点时没有无意重复拍、漏一拍或突然断声 |

这些是后续可执行的对照条件，本轮只核过开源实现。
