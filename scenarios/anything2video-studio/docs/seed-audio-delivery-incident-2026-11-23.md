# Seed Audio 生成成功、回写 MA 沙箱失败

2026 年 11 月 23 日，北京时间  
MA 会话 `sesn-20261123134347-cnt7mu9rfc` · Anything2Video Studio · Agent v40

## 结论

**五条 Seed Audio 音轨均已由豆包生成并落盘。失败发生在把音频包上传到方舟 Files 的阶段。** 五次 `POST /files` 均返回 `HTTP 403 OperationDenied.FileQuotaExceeded`，错误明确指向方舟账户的文件存储配额。上传失败后没有拿到文件 ID，程序无法把音频包挂载到会话的 `/mnt/session/uploads/`，Agent 也就无法在沙箱内读取这五条音轨。

这次使用的是 `generate_audio` 和 `seed-audio-1.0`，用于生成配乐、环境声和音效。会话未调用 `synthesize_speech`，因此本次结果不涉及豆包 TTS 可用性。

## 故障过程

| 时间 | 环节 | 事实和定位证据 |
| --- | --- | --- |
| 22:27:41–22:27:52 | 首次读取生成请求 | 音乐请求 JSON 尚未被 Files 登记，该次未进入豆包生成。工具调用 `sevt-20261123142741-swdwz2s2du`，结果 `sevt-20261123142752-8mm8qpk3cq`。 |
| 22:29:12–22:29:17 | 重新发布并提交请求 | Agent 重发五份请求 JSON，五条调用均通过请求读取，进入实际生成流程。 |
| 22:29–22:31 | 豆包返回音频 | 五份 WAV、提供方日志和生成收据均保存在控制器本地。复核确认 WAV SHA-256 与收据一致，ZIP 完整，且每条 WAV 全量解码成功。 |
| 22:31:59 | 上传方舟 Files | 五个 `voice-bundle.zip` 在 `POST /files` 均被拒绝，返回 `OperationDenied.FileQuotaExceeded`。五份本地状态均没有上传成功后的 `resource`，也没有挂载完成的 `mounted.json`。 |
| 22:32–22:56 | 制作降级 | Agent 改用沙箱内的 `code/audio_build.py` 生成配乐和音效，再用 `code/mix_audio.py` 和 FFmpeg 混音。音轨落盘和混音事件为 `sevt-20261123145327-8tn4p2v9t9`、`sevt-20261123145625-cuoixh6adh`。 |
| 23:34–23:57 | 成片与飞书回传 | 47 秒定稿使用降级后的本地混音，包含 AAC 立体声 48 kHz。定稿实测平均音量约 −16.8 dBFS、峰值约 −1.6 dBFS，见 `sevt-20261123153434-2d1x3ggah5`。定稿后续通过 `ViewMedia` 快照取回并由 A2V2 补发，飞书消息 ID 为 `om_x100b7f72685904a4cfd1bf0549b8c85`。 |

## 五条音轨的对账信息

| 音轨 | 解码时长 | 豆包日志 ID | MA 工具调用事件 ID | MA 工具结果事件 ID |
| --- | ---: | --- | --- | --- |
| 配乐 `music.wav` | 47.0 秒 | `202611232229238E35BB1A859E0DA33243` | `sevt-20261123142917-n1uy7b8q2s` | `sevt-20261123143158-udq1z3t8g9` |
| 丛林环境 `jungle-amb.wav` | 6.0 秒 | `202611232230137A64E7D93782ADD19CD7` | `sevt-20261123142917-n1uy7b8q2u` | `sevt-20261123143158-udq1z3t8ga` |
| 金属脚步 `bridge-footsteps.wav` | 5.5 秒 | `2026112322302664F013364A8DE7214ABF` | `sevt-20261123142917-n1uy7b8q2v` | `sevt-20261123143158-udq1z3t8gb` |
| 实体化确认 `materialize.wav` | 4.0 秒 | `20261123223107677F87FFDE7F795F2886` | `sevt-20261123142917-n1uy7b8q2w` | `sevt-20261123143158-udq1z3t8gc` |
| 警报及伺服 `alarm-servo.wav` | 5.0 秒 | `20261123223129DC56E6554693D5270F2B` | `sevt-20261123142917-n1uy7b8q2x` | `sevt-20261123143158-udq1z3t8gd` |

## 为什么工具显示“生成失败”

`generate_audio` 一次调用串起了读取请求、调用豆包、验证 WAV，以及上传和挂载四个阶段。`speech_tool._execute` 在解码验证通过后已保存 WAV 和收据，随后调用 `speech_tool._mount`。后者先通过 `ma.Client.upload_asset` 调用 `POST /files`，取得文件 ID 后再向会话登记资源。这次失败发生在取得文件 ID 之前。最外层 `production_gate.action_response` 把这类异常统一返回为 `status: failed`，使 Agent 收到的结果没有区分生成成功和回写失败。

当前对应实现位于 `skills/film-production/scripts/speech_tool.py` 的 `_execute`、`_mount`，`skills/film-production/scripts/studio_runtime.py` 的 `upload_asset`（本地 `scripts/ma.py` 的 `Client.upload_asset` 调用此方法），以及 `skills/film-production/scripts/production_gate.py` 对 `generate_audio` 的处理。

## 建议相关同学核对

- **方舟侧**确认发生错误时的账户存储用量、配额和可恢复方式。历史文件清理和扩容应由账户所有者决定。
- **工具侧**在返回值中标明失败阶段，保留已生成音轨的 `request_id`、`log_id` 和哈希。现有代码遇到同一请求且本地已有收据时，会跳过豆包生成，直接重试上传和挂载。配额恢复后可以用这条路径补传五条原始音轨。
- **验收**用同一请求验证补传后能够取得活动文件 ID、挂载到原会话并解包出同哈希的 WAV。应核对重试期间没有新增豆包请求。补传音轨与是否替换已发送的定稿是两个决定，当前飞书定稿仍是本地合成版。
