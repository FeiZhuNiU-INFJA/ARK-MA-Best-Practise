# Anything2Video

本地绑定的方舟 Agent 版本见 `config/deployment-v20261123.json`。部署入口使用 [系统提示词](prompts/system.md)、[Agent 配置](config/agent.json)、[14 个技能](.trae/skills)、[环境配置](config/environment.json)及其[预构建脚本](environment/build_script.sh)和[会话初始化脚本](environment/setup_script.sh)。默认主模型为方舟原生 DeepSeek V4.1 Flash（`deepseek-v4-1-flash-261017`）。

商品动作制作示例覆盖[接触参考、实用尾帧、独立拟音与三维预演](.trae/skills/a2v-direction-plan/references/product-action-workflow.md)。真实源片提帧和已有 GLB 渲染使用当前工具链，Seed Audio 与 Seed3D 现场生成依赖会话挂载对应的授权工具。

## 准备与运行

在本目录执行以下命令。第一条离线生成技能 ZIP、完整环境请求和 Agent 草稿。现有本地绑定保存在 `config/deployment-v20261123.json`。独立账号首次部署时，`deploy` 会创建本账号的资源。设置有权限的 `ARK_API_KEY` 后再部署。

```bash
python3 scripts/prepare.py
python3 scripts/ma.py deploy
python3 scripts/ma.py audit
```

工作区、运行时目录和启动脚本统一配置在 Environment。CLI 和网关创建会话时直接引用绑定的 Environment ID，并在当前 Environment 的 TOS 产物前缀下初始化独立的 `work/<uuid>/`，以读写权限挂载到 `/mnt/session/storage`。工程、源帧和中间归档写入 `/mnt/session/storage/tasks/<task_id>`；预装工具、字体与浏览器保留在本地运行目录。启动控制端需要 TOS SDK、已登录的 bytedcli、`A2V_TOS_ACCOUNT_ID` 以及该工作前缀的 PutObject 权限。离线生成原生 HTTP 请求时，在 `bindings.workspace` 填入已单独建立的会话专属桶与前缀。

当前部署已绑定现有豆包语音 Vault。独立账号使用豆包旁白时，先按[交接包的 Vault 步骤](../temp_files/README.md#5-为旁白创建-vault-凭证)创建 Vault，再通过 `python3 tools/create_tts_credential.py --vault-id '<本人 Vault ID>'` 写入凭证。创建 Session 时可用 `--vault-id` 或 `A2V_TTS_VAULT_ID` 指定 Vault。使用外部主模型时，可在新会话用 `--model-config config/model-tokenlinks-sol.json` 指定接入渠道，并配置相应的模型密钥。

```bash
python3 scripts/ma.py run --prompt-file examples/first-task.md
python3 scripts/ma.py status --session '<Session ID>'
python3 scripts/ma.py download --session '<Session ID>' --output outputs/demo
```

`run` 也支持 `--brief`、可重复的 `--asset` 和 `--detach`。完整视频默认发布 `script.md`、`director-breakdown.md` 和 `final.mp4`。按需求交付可下载源包；单步任务按实际范围交付。默认画幅为 1920×1080，默认帧率为 60 fps。

使用原生 HTTP 时可运行 `python3 scripts/prepare.py --bindings config/bindings.json` 生成请求；绑定字段参见 [示例](config/bindings.example.json)。[原交接说明](../temp_files/README.md)有 API 顺序和账号绑定细节，其中的目录、模板和准备脚本路径以本目录的说明为准。

## 飞书 Bot 与现有话题

Anything2Video Bot 的新话题使用 Agent `agent-20261120091555-ie6dtplwny` 的最新版本和 8x 环境 `anything2video-tos-prebuilt-20261127`（`env-20261127155926-h1p3ld1sci`）。默认回传本轮原片下载链接（普通消息），MP4 原片不超过 30 MiB 时同时发送可直接播放的视频。Agent 在最终回复的 `<gateway-result>` 中给出回合状态和用户需要的文件清单。网关核对同一会话内每个文件的 SHA-256，全部匹配后按清单发送。需要用户确认时等待答复，只有 Agent 显式请求续作才会继续制作。成片技术验收以 Agent 的交付证据为准。交付有缺项时可点「继续任务」。CLI 的 `finish` 和 `verify_run.py` 适用于旧交付合同。

飞书文档链接原样交给 MA。只展示链接时无需授权；需要正文时，Agent 调用 `authorize_feishu_doc`，使用本轮发送者的只读 OAuth 授权启动独立沙箱。该沙箱直接读取 docx 或 wiki 中的 docx，并将正文放入当前话题的生产工作区。生产会话只收到文件路径；已导入的正文会随该话题保留。工具在新建生产会话时注册。

A2V 与 Studio 共用仓库根目录的 `common/a2v_gateway/`。修改网关后，需运行共享测试和两个场景的网关测试，并重启两个场景的进程，分别确认飞书长连接就绪。

每轮创作或修改各发一张进度卡；同一轮持续更新，旧卡保留最终结果。发送 `/status` 会在话题底部收到当前状态。进度卡片使用 Studio 网关的布局，显示最新进度、正在进行的动作和最近三条更新，工具明细默认折叠。任务发起人可在卡片上「终止任务」，或在可恢复的异常停止后「继续任务」。也可发送 `/stop` 和 `/resume`。按钮通过飞书应用「事件与回调 → 回调配置」中的长连接回调 `card.action.trigger` 接收点击。

两个 Bot 共用 [飞书网关实现](../../common/a2v_gateway/gateway.py)。从仓库根目录启动 Anything2Video 时使用它自己的虚拟环境和配置：

```bash
scenarios/anything2video/.venv/bin/python -m common.a2v_gateway --profile anything2video
```

在本目录执行旧入口也会启动同一份实现。可加 `--check` 检查绑定。

```bash
.venv/bin/python -B scripts/feishu_gateway.py --check
```

## 开发机下载私有 TOS 产物

运行 CLI 或飞书网关的用户需要已登录的 `bytedcli`，以及对应对象的 `tos:GetObject` 权限。首次使用可在开发机解压 Studio 的 `temp/TOS_AKSK/tos-agent-service_v1.1.tar.gz`，运行包内安装脚本，再用 `~/.npm-global/bin/bytedcli auth login --qr-image` 登录。已有登录态可直接复用。

在本场景目录执行，Python 选择运行下载命令或网关的虚拟环境：

```bash
.venv/bin/python -m pip install tos
export A2V_TOS_ACCOUNT_ID=2127974345
.venv/bin/python scripts/ma.py download --session '<Session ID>' --output outputs/demo
```

网关可在场景的本地 `.env` 设置同一账号 ID，重启进程后对已有话题发送 `/files`。控制端优先使用 Files 返回的下载链接。缺少链接时，按当前场景配置的桶和前缀检查 `tos.object_key`，通过 bytedcli 获取内存中的 STS 凭据，为该对象签发最长 24 小时的 GET 链接，且至少比本次 STS 凭据提前 60 秒到期。登录授权到期时需重新扫码。
