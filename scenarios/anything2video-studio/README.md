# Anything2Video Film Director

一个基于方舟 Managed Agents 的通用视频制作 Agent。输入主题、要求与任意组合的文本、图片、视频、音频，Agent 自行确定叙事和制作路线，交付完整 MP4 与可重放工程。电商广告用于本项目验收，广告规范仅在广告任务中启用。

交互讲解页：[当前 Agent 实现方案](docs/agent-implementation.html)，包含路线选择、单会话架构、工具与 Skill、制作流程、验收与源码入口；可直接用浏览器打开。

主循环当前使用 方舟原生 **DeepSeek V4.1 Flash**。制作流程遵循[制作契约](skills/film-production/references/contract.md)，使用 presentation_version=1，提供豆包 TTS、Seed Audio 和 HTML/CSS/JS Chromium 渲染。旧话题续聊沿用原会话的模型快照。

新版项目讲解：[79.7秒中文成片](outputs/project-introduction-seed-evolving/run/final.mp4)、[可离线合成重放的工程包](outputs/project-introduction-seed-evolving/run/source.zip)、[实际验收记录](acceptance/project-introduction-seed-evolving.json)。由Agent10原生Seed Evolving在同一session制作，采用前端动画与微软旁白；制作中的调用方介入和验证范围见UPGRADE.md。

本目录有独立的云端 Agent、环境、Skill 和运行状态。新会话通过 `ARK_API_KEY` 访问方舟并调用原生主模型。恢复会话时按模型快照选择凭据。飞书 Bot Gateway 使用本目录的部署配置和凭据。豆包语音另用控制器 `DOUBAO_VOICE_API_KEY`。`.env` 不入库。

## 制作方式

Agent 逐镜、逐图层选择制作方式，并记录理由和备选方案：

- 复用已有素材与实际动作区间。
- GenImage 使用 Seedream 5.5 生成图像。
- GenVideo 使用 Seedance 2.5 生成视频。
- Seed3D 从一张图重建带材质的静态 GLB 网格，供 Three.js 转台、新视角、遮挡和动作预演。精确包装与尺寸使用真实图稿或几何。
- Code2video 制作精确文字、字幕、图表、UI 和可重复的时间线。数学推导使用 Manim，品牌动效 JSON 可用 Lottie Web，TypeScript 二维场景可用 Motion Canvas。[模板和渲染命令](skills/film-production/references/animation-tools.md)
- Three.js 制作三维结构、空间关系、精确相机和动作预演，既可作为最终画面，也可作为生成模型的参考。
- 已配置的第三方工具/API，以及上述方式在同一镜头中的组合。

主题没有白名单。故事、讲解、纪录、音乐视频、素材混剪和广告规范辅助导演决策；不能代替用户的实际要求。没有固定镜头数，也不要求每条视频使用所有工具。

## 固定配置

| 能力 | 配置 |
|---|---|
| MA 主模型 | 方舟原生 DeepSeek V4.1 Flash（`deepseek-v4-1-flash-261017`） |
| 主模型认证 | `ARK_API_KEY` 用于方舟 MA 和原生主模型 |
| 主模型推理与压缩 | `reasoning_effort: high`，`compact_threshold: 192000` |
| 图像生成 | `doubao-seedream-5-5-261028` |
| 视频生成 | `doubao-seedance-2-5-260628` |
| 图生三维 | `doubao-seed3d-2-0-260328`，GLB/OBJ/USD/USDZ 与三档网格密度 |
| 独立音画理解 | Ark `doubao-seed-2-1-lite-260915`，真实音频与2fps视频采样 |
| 旁白与精确对白 | 豆包 TTS 2.0 `synthesize_speech`，实际 MP3、讲稿、收据及中英原生字幕 |
| 环境与独立音效 | 豆包 `seed-audio-1.0`，沙箱脚本 `seed_audio.py`，支持本地参考图或音频和独立音轨 |
| 前端渲染 | HTML/CSS/SVG/JS + Playwright Chromium，整数帧驱动、实际预检与输出收据 |
| 沙箱 | cloud / `spec: 8x`，16 vCPU / 32 GiB |
| 执行工具 | FFmpeg、Chromium/WebGL2、Three.js、[Remotion（按镜头安装）](skills/film-production/references/remotion.md)、Node.js/npm、Pillow、NumPy、OpenCV、Noto CJK 字体 |

`config/agent.json` 和 `config/environment.json` 是配置来源。第三方图像/视频模型不加入路由。后期采用 FFmpeg/Pillow。三维镜头用 Three.js 在 Chromium 中逐帧渲染，详见 [Three.js 三维渲染](skills/film-production/references/three.md)。

## 部署源码

| 路径 | 用途 |
|---|---|
| [config/agent.json](config/agent.json) | 主模型、工具、压缩和 Agent 配置 |
| [config/environment.json](config/environment.json) | 方舟沙箱及其依赖 |
| [prompts/system.md](prompts/system.md) | 注入方舟 Agent 的系统提示词 |
| [skills/film-production/](skills/film-production/) | 自包含制作 Skill，含提示词、参考、全部制作脚本及审查配置 |
| [scripts/](scripts/) | 本地部署、会话、Gateway 与交付核验入口，导入 Skill 内的制作模块 |

`skills/film-production/scripts/` 保存生成、配音、审查、合成和契约模块；`studio_runtime.py` 提供制作所需的文件、素材上传与原生方舟客户端，`config/reviewer.json` 位于 Skill 内。外层 `scripts/_bootstrap.py` 为本地入口加载这些模块。部署直接遍历 Skill 目录生成 ZIP 和内容指纹，仅排除 Python 缓存，无需额外拼入外层文件。可将完整 `skills/film-production/` 目录独立打包。

`config/deployment.json` 保存本地绑定的方舟资源 ID 和版本。凭据与运行状态保存在 `.env`、`.runtime/` 和 `.gateway/`，由 Git 忽略。

## Seed 高级制作工具

Studio 与 Anything2Video 使用相同的 MA 工具配置。生图调用内置 `GenImage`，生视频调用 `GenVideo`，可用参数以会话中的工具定义为准。Seed3D 重建使用沙箱命令 `submit_seed_media` 提交，按计划输出路径用 `seed_media_status` 查询结果。

Seed3D 适合需要反复使用同一静态物体的镜头，例如商品转台、从正面绕到侧面、多镜头统一布光或将 Three.js 画面作为 Seedance 运动参考。先检验正、侧、后视图，品牌文字用原图稿贴图。隐藏部分是模型推断，严格尺寸和机械结构优先用实物资料、CAD 或手工建模。具体参数及步骤见 [Seed 工具 Skill](skills/film-production/references/seed-media.md)。

## 豆包语音与声音设计

画外旁白可用豆包 TTS，按实测声音排镜头与字幕。出镜对白优先用原生有声镜头；指定录音时，将采用的录音输入生成模型来驱动表演。Seedance 原声由镜头继承以保持同步。脚步、机关接触和碰撞随 Seedance 镜头生成，剪辑保留原声。配乐、持续环境底和界面提示等可用 Seed Audio 独立生成，在时间线分轨混音、对白期间压低背景，并检查最终实际声音。[音频选型和请求示例](skills/film-production/references/doubao-audio.md)

## 一条命令生产并下载

部署/会话控制器使用 Python 3.10+ 标准库。完整生产入口还需要 FFmpeg/ffprobe 进行本地音画审查与验收；本目录已创建独立 `.venv`。系统 FFmpeg 过旧时，客户端会自动选取项目环境中的 imageio-ffmpeg 二进制，也可用 `FFMPEG_BINARY` 指定。云端使用沙箱内的 FFmpeg。

```bash
cd scenarios/anything2video-studio
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
python3 scripts/ma.py deploy
python3 scripts/ma.py audit
python3 scripts/produce.py \
  --brief '用动画解释月相形成原因，30秒，16:9，中文标签，强调太阳、地球、月球的相对位置。' \
  --timeout 3600
```

素材参数可重复：

```bash
python3 scripts/produce.py \
  --brief '依据这些产品照片和真实参数，制作20秒竖屏广告，有中文文案和音乐。' \
  --asset /path/to/product.png \
  --asset /path/to/product-facts.txt
```

复杂商品一致性测试可先生成外部参考图，再作为真实上传素材交给 MA。`scripts/generate_reference_pack.py OUTPUT_DIR` 使用 Seedream 生成咖啡机主参考与两个基于主图的辅助视角；这是虚构产品测试夹具，通用 Agent 本身不绑定咖啡机。生成记录保留提示词、输入与输出哈希；视角与结构仍需检查，不能仅因请求成功就认定参考图一致。

成片可以额外执行真实参考图对照审查：

```bash
.venv/bin/python skills/film-production/scripts/review_reference_consistency.py \
  outputs/demo/final.mp4 outputs/demo/manifest.json outputs/demo/reference-review.json \
  --reference /path/to/product-master.png \
  --reference /path/to/product-front.png
```

此工具把真实参考图与分段视频一起发送给Ark，按配置覆盖完整时长；独立使用时第一张为主参考，Agent工具按实体职责绑定参考。缓存绑定视频/图片字节、职责和要求，超出分段预算报错。仅评视觉，声音由media_review.py检查。模型结论仍需具体帧佐证，不自动改写发布状态。

`produce.py` 创建会话、处理工具确认和检查交付文件。交付问题会返回缺项，后续修改由用户在原会话发起。默认下载定稿到 `outputs/<session_id>/final.mp4`。需要可重放工程时在需求里写明，或加 `--full-delivery`。

### 沙箱内执行制作

新会话绑定两个 Vault，分别为 `A2V_SANDBOX_ARK_VAULT_ID` 和 `A2V_SEED_AUDIO_VAULT_ID`。方舟与豆包语音凭据只向各自的 HTTPS 主机注入。Agent 用 [沙箱制作命令](skills/film-production/references/sandbox-production.md) 在工程内校验计划、生成素材、合成旁白并审查成片。飞书网关在收到输入后提交任务，随后可以观察进度并在定稿时取件。旧会话继续使用它创建时保存的工具版本。

## 恢复与独立命令

关闭本地观察器不会取消云端任务。保留会话 ID，恢复同一会话，不重发 brief 或重复上传素材：

```bash
python3 scripts/produce.py --session SESSION_ID --timeout 3600
python3 scripts/ma.py status --session SESSION_ID
```

也可以分别提交、观察、检查与下载：

```bash
python3 scripts/ma.py run --brief '你的需求' --detach
python3 scripts/ma_watch.py --session SESSION_ID --timeout 3600
python3 scripts/ma.py finish --session SESSION_ID --timeout 3600
python3 scripts/ma.py download --session SESSION_ID --output outputs/demo
python3 scripts/verify_run.py outputs/demo
```

本地修改配置/Skill 后运行 `python3 scripts/ma.py sync` 和 `audit`。主模型协议变更只对新会话生效，不能改变既有会话的模型快照。

## 飞书 Bot Gateway

在本目录运行下列命令。Gateway 通过飞书长连接收消息，使用 `.env` 的 `FEISHU_APP_ID`、`FEISHU_APP_SECRET`、`ARK_API_KEY` 和 `config/deployment.json` 中的 Studio Agent ID 和环境 ID。每个新话题使用平台最新发布的 Agent 和该环境的当前配置，实际 Agent 版本记录在会话条目中。可选的 `A2V_ALLOWED_OPEN_IDS` 接受逗号分隔的飞书用户 open ID。

```bash
.venv/bin/python -m pip install -r requirements-gateway.txt
.venv/bin/python scripts/feishu_gateway.py --connect-test
.venv/bin/python scripts/feishu_gateway.py
```

此入口和 Anything2Video 共用 [飞书网关实现](../../common/a2v_gateway/gateway.py)。也可从仓库根目录启动 Studio 配置：

```bash
scenarios/anything2video-studio/.venv/bin/python -m common.a2v_gateway --profile anything2video-studio
```

- 每条新消息开启一个创作话题，话题内续聊沿用 MA 会话。图片、视频、音频和文件可作为输入素材。每轮创作或修改各发一张进度卡；发送 `/status` 会在话题底部收到当前状态。进度卡片优先显示 Agent 最新进度、正在执行的具体动作和最近三条更新；工具明细默认折叠，按需展开。
- 分析与工具次数按实际事件 ID 统计，不展示思考正文，不推测完成百分比。流式预览由完整回复替换，恢复观察会还原已处理的历史进度。见 [真实轨迹卡片预览](docs/progress-card-preview.html) 和 [来源与验证记录](acceptance/progress-card.json)。
- Agent 在会话内按默认快速验收检查技术规格、抽样画面和用户要求。Agent 在最终回复的 `<gateway-result>` 中给出回合状态和用户需要的文件清单。Gateway 核对同一会话内每个文件的 SHA-256，全部匹配后按清单发送。需要用户确认时等待答复，只有 Agent 显式请求续作才会继续制作。需要分镜、源码或可复现工程时在飞书需求里明确写出。飞书先用普通消息发送原片下载链接，MP4 原片不超过 30 MiB 时还会发送可直接播放的原视频。

飞书文档链接原样交给 MA。只展示链接时无需授权；需要正文时，Agent 调用 `authorize_feishu_doc`，使用本轮发送者的只读 OAuth 授权启动独立沙箱。该沙箱直接读取 docx 或 wiki 中的 docx，并将正文放入当前话题的生产工作区。生产会话只收到文件路径；已导入的正文会随该话题保留。工具在新建生产会话时注册。

A2V 与 Studio 共用仓库根目录的 `common/a2v_gateway/`。修改网关后，需运行共享测试和两个场景的网关测试，并重启两个场景的进程，分别确认飞书长连接就绪。
- 进度卡片的「终止任务」停止本轮工作。可恢复的异常停止会显示「继续任务」，在原 MA 会话复用已有素材和进度。`/stop` 和 `/resume` 执行同样的操作，`/status` 查看进度，`/files` 补发交付，`/help` 查看帮助。Gateway 的消息去重、会话映射和文件保存在 `.gateway/`。关闭 Gateway 会保留云端任务。

飞书应用需启用机器人，使用长连接模式订阅 `im.message.receive_v1`，在「事件与回调 → 回调配置」以长连接方式添加新版卡片回传交互 `card.action.trigger`，并发布带 `im:message`、`im:message:send_as_bot`、`im:message:update` 和 `im:resource` 权限的版本。需要收群内所有消息时加入 `im:message.group_msg`。同一个飞书应用由一个 Gateway 提供服务。

`--check` 只检查飞书认证及 Studio 部署，`--connect-test` 另外验证长连接。可运行 `.venv/bin/python tests/gateway_smoke.py` 验证真实 MA 事件流，该测试只建一条 MA 会话并执行 Bash。

## 生产与质量契约

Pipeline 保存 brief、脚本/逐镜计划、视觉锚与关键帧、候选镜头、采用区间、时间线、实际审查、交付。Agent 决定创意和路线，工具执行生成与确定性操作。

`skills/film-production/scripts/production_gate.py` 自动检查计划、任务要求、时间线和引用。视频调用必须附带已审查的身份图，输出路径和原始时长必须对应计划。生成调用按实际次数记录，用户明确设置的上限持续生效。没有持续身份的任务允许空身份列表，仍需审查必要的视觉表示。普通代码渲染或素材任务不会被要求生成一张产品图。

Skill 中的 `scripts/jobs.py` 保存任务指纹、状态、供应商 ID、输出哈希及历史。未知提交保持 `submission_unknown`，禁止盲目重提；已完成输出先核验再复用。修改输入使相应任务和下游失效。账本不能代替供应商幂等保证，未知状态需查询或对账。

技术检查与内容审查分开。机器测量完整解码、尺寸、时长、帧率、帧数、编码、音轨、响度与哈希；Agent 用实际视频/帧检查叙事、身份、空间、时间、节奏和音画关系，记录时间戳与观察，再逐项核对用户要求。`review_contract.py` 校验记录完整性与评分门槛，不自行判断画面审美。

默认交付定稿 MP4，技术测量和审查记录留在后台。修订时只重做受影响的镜头、文案、配音或剪辑。

完整交付包还要求六维评分均不低于 3/5、均值不低于 4/5，核对明确要求和未解决问题。文件包括：

```text
final.mp4
storyboard.png
contact-sheet.jpg
manifest.json
verification.json
quality-review.json
source.zip
delivery.json
```

有真实语音时附带时间对齐字幕。`source.zip` 包含实际使用的媒体、代码、字体或字体安装说明、编辑数据和离线重放命令；不会包含 `.env`、密钥、签名 URL 或私有日志。下载后还产生 `independent-verification.json` 和 `production-report.json`。

## 视频制作评测集

[商用视频制作评测](evals/COMMERCIAL.md) 提供完整输入包、预期工具路线和定稿评分表。可通过现有制作入口逐条运行，详见 [运行说明](evals/README.md)。

## 调研与实现证据

制作中可从[导演选读](skills/film-production/references/library/README.md)进入完整原版 Skill 和案例，覆盖范围见[历次研究的总索引](research/skill-library/README.md)。

阅读 [research/README.md](research/README.md) 和 [ARCHITECTURE.md](ARCHITECTURE.md)。18 个文档项目已逐一核查源码与固定提交。采用机制由本项目独立实现，没有复制上游视频项目源码。原始模型探测结果 `config/model-loop-probe.json` 仅保存在本地。

历史外部模型核查中，TokenLinks `/responses` 的两轮工具循环曾失败：第一轮调用工具，第二轮收到工具结果后误称工具不可用。相同模型的 `/messages` 直连两轮通过，但 MA 中仍未稳定完成工具调用。随后 `gpt-6.1-terra` `/responses` 和 `claude-opus-5-5` `/messages` 均通过真实 MA 三步工具测试，Agent9介绍片使用Terra完成。原始历史证据 `config/model-alternatives-probe.json` 与 `config/ma-model-loop-verification.json` 仅保存在本地；Agent 10 使用平台原生 Seed Evolving，Agent 11 恢复 TokenLinks Terra，Agent 12 切换至 TokenLinks Sol。单轮 Bash 成功不足以证明整个生产链路可用。

本地工程测试：

```bash
.venv/bin/python -m unittest discover -s tests -v
```

测试需要 Pillow、FFmpeg/ffprobe；覆盖通用与广告规则分离、引用与调用记录、审查哈希、未知提交与下游失效，以及真实帧精确编码、声音测量和图文合成。测试媒体只是临时工程夹具，不作为广告验收成片。

广告验收输入见 [examples/ecommerce-brief.md](examples/ecommerce-brief.md)。实际成片、两种路线的验收与 Blender 自检结果见 [acceptance/README.md](acceptance/README.md)。

仓库保留源码、配置模板、示例、研究报告、固定提交源码索引和整理后的验收摘要。成片、运行缓存、部署状态、原始模型探测、逐次会话验收、离线重放产物及网页抓取过程索引只保存在本地；具体规则见 [.gitignore](.gitignore)。

## 在 TOS 挂载上制作

在 Studio 的控制端配置 `A2V_TOS_ACCOUNT_ID`，并按下节安装 TOS SDK、登录 bytedcli。控制端需要对 Environment 产物前缀下的 `work/` 具有 PutObject 权限。CLI 和飞书网关在创建新会话时，为该会话建立独立前缀并显式申请读写挂载。修改本地 `.env` 后，网关在下次启动时加载设置。

Agent 在 `$A2V_WORK_DIR`（`/mnt/session/storage`）下建立工程，已完成的交付件写入 `/mnt/session/outputs`。浏览器和渲染工具缓存使用本地工作盘。会话对应的 TOS 前缀可在 `config/deployment.json` 的会话记录中查到，工程文件的保留时间由自有桶的生命周期配置决定。

## 开发机下载私有 TOS 产物

运行 CLI 或飞书网关的用户需要已登录的 `bytedcli`，以及对应对象的 `tos:GetObject` 权限。首次使用可在开发机解压 Studio 的 `temp/TOS_AKSK/tos-agent-service_v1.1.tar.gz`，运行包内安装脚本，再用 `~/.npm-global/bin/bytedcli auth login --qr-image` 登录。已有登录态可直接复用。

在本场景目录执行，Python 选择运行下载命令或网关的虚拟环境：

```bash
.venv/bin/python -m pip install tos
export A2V_TOS_ACCOUNT_ID=2127974345
.venv/bin/python scripts/ma.py download --session '<Session ID>' --output outputs/demo
```

网关可在场景的本地 `.env` 设置同一账号 ID，重启进程后对已有话题发送 `/files`。控制端优先使用 Files 返回的下载链接。缺少链接时，按当前场景配置的桶和前缀检查 `tos.object_key`，通过 bytedcli 获取内存中的 STS 凭据，为该对象签发 15 分钟有效的 GET 链接。登录授权到期时需重新扫码。
