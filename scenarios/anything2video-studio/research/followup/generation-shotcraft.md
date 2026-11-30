# 生成控制与镜头语法：候选 8、9、10、12、15

2026-11-21。本组五仓库均取得固定源码快照。未运行它们的脚本或模型调用。提交/许可证见 [source-index.json](source-index.json)。Shotcraft、sb-dev 与旧研究 HEAD 相同；OpenMontage 的请求 owner 与旧项目不同，需独立记录。

## Emily2040/seedance-2.0

`4668457e560eee06e95d7fcfdf441c8c0bba802e`，MIT。**优先融合参考权限与观察状态继承。** [reference-transfer-contract.md:11](https://github.com/Emily2040/seedance-2.0/blob/4668457e560eee06e95d7fcfdf441c8c0bba802e/references/reference-transfer-contract.md#L11) 将 identity/product、motion/camera、endpoint 暂态分开；固定身份几何由 canonical identity 控制，已接受前片控制瞬时姿态，运动 donor 不能覆盖产品外形。SKILL.md 第65行要求每个目标、每个受控维度只有一个 winning asset。

映射成 `reference_bindings:{asset_id,target,controls,forbids}`，先检查唯一权威，再把真实文件附给工具。当前“每视频附全局 master”已有效，增量是逐维职责与镜头相关实体；不能因缩小 scope 绕过身份闸门。

[shot-table.md:14](https://github.com/Emily2040/seedance-2.0/blob/4668457e560eee06e95d7fcfdf441c8c0bba802e/references/shot-table.md#L14) 声明地标、轴线、起始位置、朝向、机位、动作、终态。direct-for-the-model.md 第90行把倒/翻/递分解为手、握持点、倾斜、流向、终态；商品例卡保持机身固定、移动单部件，但标明是未生成教学概念。

**实际校验与限制。** [lineage_contract.py:875](https://github.com/Emily2040/seedance-2.0/blob/4668457e560eee06e95d7fcfdf441c8c0bba802e/scripts/lineage_contract.py#L875) 区分 planning edge 和可生成的 accepted parent，后者必须有 observed endpoint。shot_table_check.py 第43行只检查字段/禁词，passing 不证明空间方向正确，无镜头 block 的空 findings 也不代表已完整审核。retake-protocol.md 第13行区分 keep/post/edit/re-roll/rewrite/stop，拒绝片不进入 canon。

Atlas 脚本是真实单次 POST/原 ID GET，可借鉴提交恢复；不替换 Ark。multishot-grammar.md 第7行建议2.0采用事件顺序而非精确秒；这是特定版本经验，不直接成为当前2.5校验规则。

## dexhunter/seedance2-skill

`516284d5bab58361bfdfed3cc96cee3e837d4c44`，MIT。实际为中英文 Markdown Skill，没有生产 adapter、任务账本、媒体探测或连续性检查脚本。适合轻量词汇表，优先级 P2/P3。

[SKILL.md:46](https://github.com/dexhunter/seedance2-skill/blob/516284d5bab58361bfdfed3cc96cee3e837d4c44/SKILL.md#L46) 的主体、环境、运镜、动作、音频、产品参考角色可用于解析输入；第97行的 push/pull/orbit/overhead 用于表达已设计的空间方案。UI 的 @Image 标签不能代替 Ark 实际附件字段。

它在第85行推荐精确时间段，与 Emily 2.0建议存在冲突；只能保留为待验证语法，确定性时间线仍精确到帧。汉堡拆解重组、整圈旋转、生成品牌字等示例不能默认移植到真实机械产品。其默认加音频、真人/文件上限也不能覆盖用户 silent 意图或当前 API surface。

## Vincentwei1021/video-shotcraft

`075b548c2405a07b77129eb448b0b504fc60dea3`，Apache-2.0，旧 HEAD 未变。**优先借鉴有源码的镜头机制、节奏与精确落版，P1。** [SKILL.md:101](https://github.com/Vincentwei1021/video-shotcraft/blob/075b548c2405a07b77129eb448b0b504fc60dea3/SKILL.md#L101) 要求视觉语言来自产品，继承运动结构而重新适配字体、材质与色彩。

[Basic3DScene.tsx:40](https://github.com/Vincentwei1021/video-shotcraft/blob/075b548c2405a07b77129eb448b0b504fc60dea3/demos/camera/basic-3d-scene/Basic3DScene.tsx#L40) 有 POSES/FLIGHTS/camAt 纯函数和 inverse transform。它适合二维卡片、精确功能演示、真实参考图的可控裁切，不能推导未见实体背面，不用平面旋转伪造全周产品几何。

template/src/workbench.ts 从 Main 导入唯一时序表；[trailer-grammar-moves.md:19](https://github.com/Vincentwei1021/video-shotcraft/blob/075b548c2405a07b77129eb448b0b504fc60dea3/references/shots/rhythm/trailer-grammar-moves.md#L19) 给9f三连切/6f黑场，但明确真实素材须回验。采用切镜动机和张弛，勿固定每片帧数。final-review.md 要求真实成片、卡片、demo与参考；其干净上下文独立 Agent 要求不能被同 session 自评冒充。保留当前媒体审查，记录上下文独立性限制。

## calesthio/OpenMontage → OpenMontageInc/OpenMontage

`2e003e65fa99a0f329478a2c1cdcf26bc481933a`，AGPL-3.0。HTTP301跳转新 owner，而旧 charliewwdev URL为200。两个固定快照的 shot_prompt_builder.py 与 seedance_ark.py blob 相同，checkpoint/base_tool不同；只能确认共享源码与不同版本。GitHub metadata API403，不能据浅克隆宣称官方 fork 祖先关系。

**新增商品契约最直接，P0。** [commercial-product-video.md:20](https://github.com/OpenMontageInc/OpenMontage/blob/2e003e65fa99a0f329478a2c1cdcf26bc481933a/skills/creative/commercial-product-video.md#L20) 将 silhouette、比例、颜色、控制器、端口、盖子和标志等 invariants 与环境/光线/轨迹分开；缺背面、内部或打开状态时不承诺准确展示。第34行区分 hero、材质 insert、操作、效果和 packshot；第106行检查接触、遮挡、动作峰值，首帧正确不能替代中间几何审查。

但[shot_prompt_builder.py:95](https://github.com/OpenMontageInc/OpenMontage/blob/2e003e65fa99a0f329478a2c1cdcf26bc481933a/lib/shot_prompt_builder.py#L95) 只拼镜头、运动、描述、纹理、照明、style，未完整消费商品 metadata 的 invariants/start/end/acceptance。因此需要独立字段和编译器，不能把文档建议称为已自动强制。

base_tool.py 第579行的缓存 key 包含输入文件字节、工具版本与格式，asset_cache.py 第29行有锁、原子 manifest、blob复制、LRU；默认关闭、单机单输出且无依赖图。可借鉴代码工件缓存，不替代现有 jobs，也不证明远端生成幂等。AGPL部分采用机制，暂不复制实现。

## sb-dev/video-production-skills

`5e82bb9a188d3cfc83cae0979cc39737011411b9`，Apache-2.0，旧 HEAD 未变。**空间声明与按所属层返工，P0。** [continuity.md:21](https://github.com/sb-dev/video-production-skills/blob/5e82bb9a188d3cfc83cae0979cc39737011411b9/skills/video-production/references/continuity.md#L21) 声明 landmarks、attachment、轴线和 camera side。蒸汽棒→机身、喷嘴→冲煮头、杯子→滴水盘这类连接可在当前 plan 校验。

[validate-continuity.ts:3](https://github.com/sb-dev/video-production-skills/blob/5e82bb9a188d3cfc83cae0979cc39737011411b9/skills/video-evaluate/scripts/validate-continuity.ts#L3) 明确只读声明不读图；第159、250行检查未知地标、attachment矛盾、screen order与未声明越轴。采用作为预检，真实图像仍需另审。

[refine.md:18](https://github.com/sb-dev/video-production-skills/blob/5e82bb9a188d3cfc83cae0979cc39737011411b9/skills/video-production/commands/refine.md#L18) 保存 preserve set、stable shot ID与lineage，将参考、计划、生成、节奏、音频、编码分别路由。create-motion-prototype.md 第17行用高风险动作做真正的局部实验，不能为凑阶段生成无关便宜片。生成弱点可以影响构图，但不能以遮挡用户要求的关键接触点来过关。上游逐次human approval不迁入当前已授权自主流程。

## 综合顺序

先实现不可变身份、逐维参考权限、动作空间和可见结果的契约；再实现 observed endpoint/canon 与所属层返工；代码负责精确信息、图文与有限动效。当前已有真实参考附件、指纹、未知提交保护与有限修复，应保留。所有新增机制可在单 MA session 内使用，8x只改善本地分析/渲染资源，不保证远端模型几何能力。
