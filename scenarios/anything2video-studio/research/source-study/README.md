# 视频制作源码复查 · 2026-11-26

**做片时先查[制作方法手册](production.md)**。表中按现场问题给出操作、验收点和固定版本证据，末尾把这些做法串成「双机访谈交付横竖版」和「产品参考图做演示广告」两条路径。

**查某个仓库时打开[逐仓方法与源码定位表](source-locators.csv)**。每行给出可用于制作的判断、查过的文件和来源。按 `catalog_category` 查同类工具，按 `scan_topic` 查跨项目实现；例如先找「声音母版」，再查看具体项目调用的是编码前的滤镜还是编码后测量。旧调查的编号保留在 `prior_review_number`，可接着查[原机制与采用理由](../awesome-video-skills/repository-review.csv)。

## 源码放在哪里

原始范围是 [repositories.md](../repositories.md) 的 516 项。旧材料中的 `calesthio/OpenMontage` 对应清单里的 `OpenMontageInc/OpenMontage`；另一份公开副本 `Khaledik/cinematic-film` 单列补充，因此快照表与逐仓表均为 517 行。

| 原清单的取得情况 | 项数 | 本地资料 |
|---|---:|---|
| 取得固定 Git 提交或核对提交号的 GitHub 源码归档 | 510 | `sources/作者/仓库/`；含代码、测试、工作流、提示词及项目自带文档。部分上游只发布目录或素材，例如 aimv-studio 的提交只有一张图片。 |
| 原 Git 地址无法取回，按历史文件清单恢复全部纳入范围的文件 | 4 | `sources/.history/作者/仓库/`。NullMotion 91、html-anime 22、剪映助手 165、cinematic-film 63 个文件，逐一与原清单 SHA-256 比对。 |
| 按原清单仅恢复部分文件 | 1 | `mushigaite/short-video-maker` 取得 6/22。找回的 `src/base/whisper.py` 实际执行价格筛选；转写和高光识别缺少可采用的实现证据。 |
| 只取得后继项目 | 1 | `animspark/animspark` 原版本未取到。可对照 `sources/openfilm/openfilm/` 的公开渲染实现。 |

[下载清单](snapshots.csv)记录每项提交、Git/归档状态及工作树条目数。365 个 Git 工作树和 146 个提交归档合计 335,920 个条目，包含额外副本。状态 `failed` 专指原地址的 Git 和 GitHub 归档获取失败，六项的后续恢复结果见上表。[历史文件清单](historic-files.csv)记录原路径、SHA-256、找回状态及可重新下载的来源。公开副本只用于恢复与历史哈希完全相同的文件。

源码保存在本机，Git 忽略 `sources/`。在新的工作区用以下命令恢复本次固定版本：

```sh
cd scenarios/anything2video-studio/research/source-study
python3 fetch.py
python3 restore_history.py
```

需要 Python 3 和 Git。Git 使用浅取、稀疏工作树和 LFS 指针；归档回退只展开普通文件。主仓所引用的子模块、LFS 内容、被排除的视频、音频、模型权重等需要运行上游时按需补齐。具体扩展名在 [fetch.py](fetch.py) 的 `MEDIA` 和个别仓库的过滤项中。全套模型运行环境、素材与样片不计入本次下载覆盖率。

## 如何使用证据

逐仓表中的 `evidence_origin` 标明来源。473 项沿用已有逐仓走读并在本轮核对本地路径，38 项在本轮读取相应源码、测试或上游制作指引并写出判断，5 项使用历史哈希证据，1 项使用后继项目。制作手册另行深读了其中的代表性项目，因此这些数量不能用来推算手册覆盖了多少个制作环节。

此外，在固定快照的代码、测试与文档中检索时间线、音频、生成种子、色彩、编码等实现，459 项找到与旧证据文件不同的补充入口或首次定位。逐仓表的 `scan_*` 列保留文件、行号与命中原文，供二次排查。词法命中可能来自测试、示例、文档甚至不同用途的同名调用；具体制作决定以 `reviewed_file`、上下文和手册为准。单文件目录等未取得补充定位的项目留空。

## 本机实跑了哪些行为

| 上游样例 | 结果 | 能用于制作的判断 |
|---|---|---|
| adu-motion-video 横竖版合同 | 6/6 通过，包括切换画幅后场景、音效点、结束帧一致，以及错用导出视口会被拒绝 | 可独立迭代版式，再针对新构图复审文字、主体和视线。 |
| adu-motion-video 混音配方 | 默认 FFmpeg 缺少 `acompressor`，3/4 通过；换用包含该滤镜的 FFmpeg 7.0.2 后 4/4 通过，两次用同一增益混出的 WAV 哈希一致 | 在目标机器上验证具体滤镜，并把增益、时长和配方随母版保存。 |
| NullMotion 历史快照的编辑测试 | 3/3 通过，覆盖参考片分段、边界寻帧和重排 | 改镜序后检查每段仍能回到对应原片时刻。 |
| html-anime 历史快照的编译测试 | 脚本全部断言通过，覆盖 8、12、20 秒模板的镜头预算和总长 | 高成本作画集中到一个镜头，其余镜头通过姿态和停顿维持节奏。 |

复跑前两个测试可在 `sources/adunext/adu-motion-video/` 运行 `python3 tests/test_portrait_layout.py -v` 和 `python3 tests/test_mix_recipe.py -v`；混音测试从 PATH 取 FFmpeg。后两个分别在对应历史仓的目录运行 `node --test test/editor.test.js` 和 `node harness/compile.test.mjs`。其余项目的源码走读、上游测试定义和本机执行结果各有不同的证据范围。
