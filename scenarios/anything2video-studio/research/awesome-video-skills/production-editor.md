# AI Video Production Editor 的生成、保存与真实导出

2026-11-24 核查 LudwigKienle/ai-video-production-editor。上游 `main` 是 11 月 20 日的 `ecef50e164fb0c9b58f73babe01ea3a5dacbde02`，与[此前工作室调研](../studios.md)相同。本轮增加了从 React 工作区到 Electron 主进程的调用链，以及对导出设置和音频滤镜的本地实验。该仓库按用户补充单独纳入，本次核查的 awesome 英文 README 中没有这个 owner/repo 链接。[上游固定快照](https://github.com/LudwigKienle/ai-video-production-editor/tree/ecef50e164fb0c9b58f73babe01ea3a5dacbde02)

## 生成按钮真正提交了什么

VideoGenerationWorkspace 将 2.5 的文生、首帧和参考模式分开，根据选项传画幅、时长、分辨率、是否生成声音。参考模式把图、视频、音频分别装入数组。服务层会根据素材类型和配置选择通道：有视频或音频参考时走 fal；满足 BytePlus 条件的纯图参考可分派给 BytePlus。因此，单看 UI 选项里带的 “fal” 或最终素材的显示标签不能判定实际供应通道。拿到结果后，工作区用回调把素材加入工程，并把最近候选限制在 12 条。生成和进入剪辑时间线是两个不同的时刻。[工作区参数](https://github.com/LudwigKienle/ai-video-production-editor/blob/ecef50e164fb0c9b58f73babe01ea3a5dacbde02/src/workspaces/VideoGenerationWorkspace.tsx#L1185-L1217) · [分派与真实请求字段](https://github.com/LudwigKienle/ai-video-production-editor/blob/ecef50e164fb0c9b58f73babe01ea3a5dacbde02/src/services/falAiService.ts#L2270-L2307) · [完成回调](https://github.com/LudwigKienle/ai-video-production-editor/blob/ecef50e164fb0c9b58f73babe01ea3a5dacbde02/src/workspaces/VideoGenerationWorkspace.tsx#L1470-L1483)

BytePlus 分支将输入图编码到 `first_frame/last_frame` 或 `reference_image`，首帧路线使用 adaptive 画幅。提交获得任务 ID 后每五秒轮询，直到成功或达次数上限。返回素材的 ID 由本地时间生成，字段含 URL、提示词及解析时长；探测失败时有服务响应时长、请求时长和缺省时长的回退。因此应分别保存服务请求 ID、实际媒体哈希和时长依据。Studio 已有沙箱持久任务账本，适合继续用它解决提交成功但结果未回写的恢复问题。[BytePlus 调用与结果](https://github.com/LudwigKienle/ai-video-production-editor/blob/ecef50e164fb0c9b58f73babe01ea3a5dacbde02/src/services/byteplusService.ts#L161-L239) · [Studio 恢复约定](../../skills/film-production/references/recovery.md)

## 保存工程到底保存了什么

点击保存后，应用从当前状态创建 snapshot。项目服务逐个读取实际媒体字节，构造项目内相对路径，并将媒体记录中的 URL 替换为 path。版本 2 的工程 JSON 同时保存轨道、片段、序列标记、审片数据、使用记录和节点图；随后通过 Electron IPC 将文件清单与 JSON 交给主进程。[前端保存入口](https://github.com/LudwigKienle/ai-video-production-editor/blob/ecef50e164fb0c9b58f73babe01ea3a5dacbde02/src/App.tsx#L3314-L3346) · [媒体收集](https://github.com/LudwigKienle/ai-video-production-editor/blob/ecef50e164fb0c9b58f73babe01ea3a5dacbde02/src/services/projectService.ts#L681-L700) · [持久化字段](https://github.com/LudwigKienle/ai-video-production-editor/blob/ecef50e164fb0c9b58f73babe01ea3a5dacbde02/src/services/projectService.ts#L1233-L1267)

主进程先逐文件写资产，再将临时 JSON 重命名为主档，并写一份相同内容的 backup。加载时主档损坏可以从 backup 恢复。这个保证仅覆盖 JSON 的替换，逐个写入的媒体和整份清单没有被包进同一次文件系统事务。若保存中断，应核对相对路径及媒体字节；该 backup 通常对应最近成功快照，不能作为上一次创作修订的替代。[主档原子替换](https://github.com/LudwigKienle/ai-video-production-editor/blob/ecef50e164fb0c9b58f73babe01ea3a5dacbde02/electron/main.js#L94-L106) · [资产保存及回读](https://github.com/LudwigKienle/ai-video-production-editor/blob/ecef50e164fb0c9b58f73babe01ea3a5dacbde02/electron/main.js#L266-L312)

## 预览效果能否进入定稿

| 路径 | 可核查的行为 | 制作启示 |
|---|---|---|
| 桌面 Deliver | ExportWorkspace 需要项目目录和 Electron IPC；取得实时剪辑轨、媒体和 soundMix，部分 GPU 效果先用预览渲染器烘焙，再传入导出任务。后端按 `settings.delivery` 切换渲染路径。[前端提交](https://github.com/LudwigKienle/ai-video-production-editor/blob/ecef50e164fb0c9b58f73babe01ea3a5dacbde02/src/workspaces/ExportWorkspace.tsx#L318-L374) · [渲染分派](https://github.com/LudwigKienle/ai-video-production-editor/blob/ecef50e164fb0c9b58f73babe01ea3a5dacbde02/electron/ffmpeg-handler.js#L1627-L1648) | 需要特定特效时可先将该镜头烘焙为可校验片段，再进入通用合成；工程中要保留烘焙所用的源场景和范围。 |
| 传统 HQ 导出 | 缺少 delivery 块时走经典合成；初始化信息会明确提示忽略活动音轨。前端预检会对文字片段、转场、chroma key、非 normal 混合、片段自定义 LUT 和透明度关键帧逐片段报问题。交付级输出 LUT 与片段 LUT 属于不同层。[后端提示](https://github.com/LudwigKienle/ai-video-production-editor/blob/ecef50e164fb0c9b58f73babe01ea3a5dacbde02/electron/ffmpeg-handler.js#L1673-L1691) · [按片段预检](https://github.com/LudwigKienle/ai-video-production-editor/blob/ecef50e164fb0c9b58f73babe01ea3a5dacbde02/src/workspaces/export-pro/preflight.ts) | 按所选导出路径建立能力表。某一具体后端无法还原效果时，可定位到片段、烘焙或给出明确失败；验收仍针对带声音的最终文件。此上游限制不代表 Studio 自己的 FFmpeg 排版和混音能力。 |

## 实际验证：设置测试通过，片段同步仍须读回音频

在固定提交的临时检出运行 `node --test electron/export-settings.test.js`，13 项通过，零跳过。覆盖区间、画幅适配、音画滤镜构造、输出编码与元数据。其混音断言检查滤镜字符串。另用项目的 `buildAudioGraph` 生成音频图，送入本机 FFmpeg n9.0.2-17 渲染 48 kHz 单声道 PCM，再以绝对采样值大于 350 的首末点检查真实落点。[设置测试](https://github.com/LudwigKienle/ai-video-production-editor/blob/ecef50e164fb0c9b58f73babe01ea3a5dacbde02/electron/export-settings.test.js#L89-L113) · [实际构图](https://github.com/LudwigKienle/ai-video-production-editor/blob/ecef50e164fb0c9b58f73babe01ea3a5dacbde02/electron/export-settings.js#L248-L285)

| 条件 | 预期 | 本机实际 |
|---|---|---|
| 在总时间线 2.0–2.5 秒放单轨纯音，截取总时间线 [1, 3)，1× 播放，源长 0.5 秒 | 输出 2 秒，纯音在输出 1.0–1.5 秒 | 每 0.25 秒统计峰值，只有 1.0–1.5 秒非零 |
| 同一时间线与输出范围，2× 播放，源长 1 秒 | 输出 2 秒，纯音仍在输出 1.0–1.5 秒 | 输出确为 2 秒，但纯音阈值范围约 0.00004–0.49998 秒 |

可在固定快照根目录复核，`FFMPEG_BINARY` 指向实测版本。这个实验只覆盖单轨、指定速度和指定 FFmpeg；它定位到需要实片检查的组合，尚未确认具体原因，亦未验证 Electron 打包的 FFmpeg 是否有相同行为。

```javascript
const { buildAudioGraph } = require('./electron/export-settings');
const { execFileSync } = require('node:child_process');
for (const speed of [1, 2]) {
  const { filters } = buildAudioGraph({
    range: {start: 1, end: 3, duration: 2},
    entries: [{inputIndex: 0, start: 2, end: 2.5, sourceIn: 0,
      sourceOut: 0.5 * speed, speed, volume: 1}], channels: 1,
  });
  const pcm = execFileSync(process.env.FFMPEG_BINARY, ['-v', 'error', '-f', 'lavfi',
    '-i', 'sine=frequency=440:sample_rate=48000:duration=1',
    '-filter_complex', filters.join(';'), '-map', '[aout]', '-c:a', 'pcm_s16le',
    '-ac', '1', '-ar', '48000', '-f', 's16le', 'pipe:1']);
  let first, last;
  for (let i = 0; i < pcm.length / 2; i++) {
    if (Math.abs(pcm.readInt16LE(i * 2)) > 350) { first ??= i; last = i; }
  }
  console.log(speed, pcm.length / 96000, first / 48000, last / 48000);
}
```

对 Studio 最值得采用的是三条可观察的检查：交接生成素材时分别登记真实供应商和采用的媒体，输出前按后端逐片段排查不能还原的效果，对变速或局部区间导出的动作声在编码后查实际发声位置。本轮没有启动 Electron 图形界面、调用付费生成或运行整套上游集成测试。文中的源码链接均固定该提交。
