# 检查点和任务恢复

## 局部返修先看接缝

把已接受版本中问题段连同前后两镜作为对照，指出在哪个时间点，观众的注意力或听感被什么打断。替换一个人物近景时，沿用相邻镜头的主光、视线方向和背景声；若只是一声扣响早了，先移动该音轨。只修导出故障时，对照已有定稿的同帧颜色、字体、声道和片长。

新旧版从相同切点正常连播一次。留意修好的动作有没有带来新的跳光，或配音接缝有没有突换空间感。局部仍抢眼时先针对差异调色、裁切或调音，再决定是否值得重生成。

## 恢复任务执行

用 `scripts/jobs.py` 跟踪付费生成和下游渲染。jobs-spec.json 保存任务 ID、kind、提示词、模型/参数、相对输入路径、depends_on、相对输出路径。ID 保持稳定，输入按实际内容哈希。

```json
[{"id":"shot-1","kind":"video","model":"已配置的 Seedance",
"prompt":"展现一个具体动作","inputs":["assets/identity.png"],
"depends_on":[],"output":"assets/shot-1.mp4"},
{"id":"edit","kind":"render","inputs":["edit.json"],
"depends_on":["shot-1"],"output":"final.mp4"}]
```

```bash
python scripts/jobs.py jobs.json configure jobs-spec.json
python scripts/jobs.py jobs.json begin shot-1
# action=reuse 时复查并复用已有输出。需要提交时立即保存供应商 ID。
python scripts/jobs.py jobs.json update shot-1 queued --task-id PROVIDER_TASK_ID
python scripts/jobs.py jobs.json update shot-1 succeeded
```

请求超时且结果未知时记录 `submission_unknown`，先按已知事件/ID 对账。排队、运行或未知期间不能开始重复尝试。确定失败时记录原因。只有输出哈希一致才能复用成功。修改参数、参考或剪辑会使相关任务和下游失效，活跃任务先明确状态。覆盖采用路径前保留旧候选和元数据。

账本可以防止本地重复提交。供应商实际是否受理由其任务或事件证明。SSE 断开时恢复原会话、读持久事件再继续确认。GenImage 和 GenVideo 以原会话工具事件和实际输出为准。Seed3D 重建按原 `output_path` 调用 `seed_media_status`，其控制器另保存任务 ID 和挂载收据。
