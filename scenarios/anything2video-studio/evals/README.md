# Anything2Video 制作评测集

[商用制作评测](COMMERCIAL.md) 收录完整客户 brief、制作附件、预期工具路线和逐项审片标准。真实媒体来自公开来源或多模态模型；需要可控输入的场景提供核准文案、设计图或可运行原型。素材出处、生成提示和可复现方式见 [素材来源](ASSET-SOURCES.md)。

每条用例的 `input.prompt` 和实际附件用于生产；`expected` 提供给评测员，包含必需、建议和禁用工具、参考制作步骤、机器可读的交付规格、硬门槛及五维评分标准。发给 Agent 的请求用客户语言描述成果和约束。

## 准备输入与运行

在 Studio 根目录执行。评测脚本需要 Python 3.10+，格式检查需要 FFmpeg/ffprobe。可以用 `FFMPEG_BINARY` 和 `FFPROBE_BINARY` 指定路径。部署及项目依赖见 [Studio README](../README.md#一条命令生产并下载)。

```bash
cd scenarios/anything2video-studio
.venv/bin/python evals/benchmark.py list
.venv/bin/python evals/benchmark.py prepare-all
.venv/bin/python evals/benchmark.py show pro-15
.venv/bin/python evals/benchmark.py command pro-15
```

`list` 和 `prepare-all` 默认选择 15 题（原核心集 12 题 + 新增组合题 3 题）。两个命令均可追加 `--suite specialty` 选择 11 题专项集，追加 `--suite combinations` 选择 3 道组合扩展题，追加 `--suite assets` 选择 2 道免费素材库题，或追加 `--suite all` 选择全部 28 题。单题命令支持所有集合中的 ID。

`prepare CASE_ID` 只准备指定用例，`command CASE_ID` 同时打印生产命令。默认工作目录为 `evals/.work/`，可用全局选项 `--work-dir` 指定另一目录。命令只发送 `prompt.txt` 和输入附件。预期路线、评审标准与 `input.sha256.json` 留在评测端。比对不同 Agent 时应复用相同附件哈希。按打印命令逐条串行提交，产生当前部署的云端模型和工具用量。中断后可用 `produce.py --session SESSION_ID --output 原结果目录 --full-delivery` 恢复同一会话。

```bash
.venv/bin/python evals/benchmark.py check pro-15 evals/.work/results/pro-15/final.mp4
```

`check` 检查 MP4、H.264/yuv420p、完整解码、尺寸、帧率、时长、声音峰值和交付清单。静音允许无音轨或峰值不高于 −90 dBFS；可听内容以试听判断。商用分数表和硬门槛的填写方法见 [商用评测说明](COMMERCIAL.md#发布门槛和审片)。

## 工具预期

| 用例工具标识 | Studio 能力与取证 |
| --- | --- |
| `search_assets`、`fetch_asset` | 对照成功检索、取材记录和采用镜头。素材库专项的 `check` 还校验源码包中的免费收据、类别、工程相对路径、文件大小和 SHA-256 |
| `inspect` | Bash/Python、Pillow、ffprobe 或浏览器检查真实输入，保存实际观察或测量 |
| `edit` | FFmpeg 或现有合成脚本生成剪辑、混音和编码产物 |
| `code` | Python/Pillow 或 HTML/CSS/JS 生成确定性画面、图表、动画、字幕和文字 |
| `chromium` | Playwright/Chromium 与 `render_frontend.py`，交互录制见实际浏览器执行或渲染收据 |
| `tts`、`audio` | 豆包 `synthesize_speech` 和 `generate_audio`，分别查语音和独立音效的调用与采用轨道 |
| `image`、`video` | Seedream `GenImage`、Seedance `GenVideo`，查模型事件、实际附图及采用素材 |
| `seedream_advanced`、`seedance_advanced` | `submit_seed_media` 的 image/video 分支，核对实际参数、引用与返回；异步结果用 `seed_media_status` |
| `threejs` | Three.js 场景入口、实际载入的网格和 WebGL 渲染收据，核对采用镜头 |
| `seed3d`、`blender` | `submit_seed_media` 的 mesh 分支与状态查询；Blender CLI/Python 渲染 |
| `identity_review` | `review_reference` 提交实际参考图与采用镜头或定稿，核对内容和对应哈希 |

全量用例沿用 Studio 的计划、参考审核、剪辑提交及最终审片流程。用例表中的禁用项限定制作工具；制作计划、编码检查和 `review_media` 属于质检。纯代码用例可自由选用等效的确定性后端。用户指定模型功能、浏览器、Blender 或原附件时，按对应具体能力核查。

## 判定和留证

对每次运行记录用例 ID、会话 ID、Agent/Skill 版本、素材哈希、定稿哈希和运行状态。工具轨迹默认在 Studio 的 `.runtime/logs/<session_id>.jsonl`，路径可由 `A2V_PRIVATE_DIR` 改变。工具成功需有相应调用、结果或实际制品。按参考步骤检查重要的依赖顺序和素材是否真正进入时间线。

先按目标观众的观看方式完成首遍审美判断，填入评分表的 `audience_taste`。随后记录格式检查，把必需工具、禁用工具、每条 `video_checks` 逐项标为通过、失败或缺证据，附工具事件 ID、时间码、抽帧、音频观察或重放结果。建议工具用于解释路线选择。如果 Agent 用另一条路线达到用户的成片要求，分别记录内容结果和预期工具覆盖情况。对需要看清接触、遮挡、镜头连续性或音画同步的片段，以正常速度播放并复核必要的相邻帧。对完整工程，解压到干净目录按包内说明离线重放，并追溯原始素材。用例通过还须满足审美门槛和五维评分线，详见[发布门槛和审片](COMMERCIAL.md#发布门槛和审片)。记录所有失败项便于区分规格、工具与内容的问题。缺少权限、依赖或工具可用性而无法开跑时，记录为阻塞。未运行的用例记为未运行。

历史实跑与发布记录见 [acceptance](../acceptance/README.md)。
