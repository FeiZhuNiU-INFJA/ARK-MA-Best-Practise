# A2V2 定稿回归

## 街机动作与状态

原定稿《落日港口：冰火对决》共 1440 帧，24 fps。用下列命令下载对应会话，并以原片作为单一连续渲染源。时间线与观察使用零起算帧号。命令在 anything2video-studio 目录运行。

```bash
project=.runtime/quality-fixtures/arcade
.venv/bin/python scripts/ma.py download --session sesn-20261130023224-if2ptqlyx2 --output "$project"
cp evals/focused-review/arcade-edit.json "$project/edit.json"
cp evals/focused-review/arcade-manifest.json "$project/manifest.json"
.venv/bin/python skills/film-production/scripts/measure.py "$project/final.mp4" "$project/manifest.json" "$project/quick.json" --quick
```

选择环境里的 FFmpeg 4+。源片 SHA-256 记录在 edit 中。用生成的 clips 和原尺寸连续帧复查以下观察，再按 Skill 填写绑定该版本的 observations.json。历史样片预期在 K.O. 处失败。

| 事件 | 帧 | 可核对的观察 |
| --- | ---: | --- |
| 高踢命中 | 31 | 第 30 帧正在抬腿，第 31 帧脚触及红衣角色头部，第 32 帧有火花。 |
| 护盾格挡 | 911 | 第 910 帧拳已伸出，第 911 帧拳与蓝衣角色间出现盾面，第 912 帧盾仍可见。扣血量需要结合本片规则单独验证。 |
| K.O. | 1315 | 第 1314 帧已倒地，第 1315 帧首次出现 K.O.，直到第 1439 帧停表 07。红衣倒地角色的黄色血条仍有余量。 |

`test_focused_review.py` 在换序、替换来源、移动状态帧和前镜持物者不匹配时核对事件 ID，包含教程数值变化的样例。在本机提取和检查三个事件片段用时 1.07 秒，未计入观看时间。

## 必听词尾

同仓库旧项目介绍片的真实末句位于 `outputs/project-introduction-narrated/run/source/assets/intro_speech.mp3` 的 55.925–63.275 秒，预期词尾为“可检查的作品”。复验时将其作为独立对白放入 177 帧、24 fps 的 MP4。负例保留相同画面与 AAC 时长，从源入点起 5.6 秒处剪断对白，再补静音。

两版均通过容器和音轨时长检查。对各自定稿的最后三秒进行独立音画审查，完整版识别出“从输入走向可检查的作品”，截尾版未听到预期词尾。前者通过快速验收，后者在 speech/voice 处失败。两次提取均约 0.1 秒，远程试听及复测分别用时 7.95 秒和 9.18 秒。两版复测记录保存在 `.runtime/quality-fixtures/spoken/`。这些数字来自本机单次运行。

```bash
.venv/bin/python -m unittest discover -s tests -p test_focused_review.py
```

## 皮肤外观与默认 MP4 交付

2026-11-30 发布 film-production 47、Studio Agent 13。新会话 `sesn-20261130050719-1e2t5najfs` 交付了一条 1280×720、24 fps、288 帧的 12 秒 MP4，SHA-256 为 `947d34d5f3d09ebf0ce67dd31425a35f80168946bc1553f9f266027e987badb0`。对照取自原风扇会话 `sesn-20261130034517-s46wti5wu9` 的 18–30 秒；原片 SHA-256 为 `d0fba15c78c9bc088c764c80cdf560c5a814e242caba57418e0ae3ad9b6d6d88`。

| 时间 | 左侧原片 | 右侧新版 |
| --- | --- | --- |
| 2 秒 | 气流叠在平面皮肤色块上。 | 生成式微距底片可见皮纹、离散水珠、珠面高光和阴影。 |
| 6 秒 | 继续展示气流。 | 剖面可辨表皮、真皮、汗腺和皮表汗滴，空气向右流动。 |
| 10 秒 | 蒸发箭头与文字说明。 | 汗滴缩小与蒸发箭头、状态标注共用事件进度，并落到结论。 |

在交付版上，必听词尾、汗滴事件及三镜材质的快速验收均通过。独立音画复查耗时 19.49 秒，识别到完整词尾“蒸发带走热量”。其观察还指出，微距开场显示离散水珠，配音采用了“一层薄汗”的概括。真实感来自生成素材；镜头无法鉴别液体成分。

云端从提交到成片约 36 分钟。首次默认定稿测量至完成复核约 3 分半，包含补登记事件与材质、抽段和复测；没有同工程关闭复核的对照计时。主要返工发生在浏览器渲染切点，同帧重复渲染曾出现像素差异。期间向同一会话追加过一次拆镜建议。最终保留通过预检的渲染和同一编码定稿。该运行验证了默认 MP4 流程，包含上述人为介入。

并排视频左侧为旧片、右侧为新版，音轨取自新版。[并排视频](../../outputs/quality-regression/skin-comparison.mp4) · [三处代表帧](../../outputs/quality-regression/skin-comparison.jpg) · [新版成片](../../outputs/quality-regression/skin.mp4)

## 导演意图与试片选择

这次用已有定稿回看前两例，再用《最后一张票》的原始参考做揭示顺序对照。表中区分实际观察与建议提前检查的环节。

| 案例与看片问题 | 实际观察及可提前检查的环节 | 返工范围与时间依据 |
|---|---|---|
| 皮肤科普：第一句描述的皮肤与开场看到的一致吗？ | 2 秒的微距可辨离散汗滴，旁白用“一层薄汗”概括。前次定稿复查记录了这一差异；选代表帧时读出对应台词即可比较。 | 可调整一句台词并复听对应区间。本次沿用已有观察，未重做镜头。 |
| 街机对打：倒地、血量和 K.O. 是否让观众认同同一个胜负结果？ | 第 1315 帧出现 K.O.，倒地方仍有黄色血量。带 HUD 看终结动作短段即可发现，单看动作参考不足以判断。 | 优先查终结事件和 HUD 的状态继承。本次复用原片及既有逐帧记录，未重做整场。 |
| 无对白剧情：空椅什么时候第一次可辨？ | 用 pro-06 的 ticket.png 和 tray.png 做两版 6 秒静帧粗剪。两版都先看旧票；第 2 秒左版切到窗口全景，已能看见椅子，右版只见黄铜托盘。第 4 秒两版同看全景，只有右版在此处首次揭示空椅。 | 在动态分镜阶段改中间一镜的取景，复用同一张参考。两版并排编码一次实测 0.97 秒。静帧验证了揭示顺序；手部接触、纸声和演员停顿仍需带声动作试片。 |

[剧情简报与资产说明](../commercial/editorial.json) · [揭示顺序并排样片](../../outputs/quality-regression/ticket-reveal-comparison.mp4)。以上是局部验证，未做三条完整影片的制作工时对照。
