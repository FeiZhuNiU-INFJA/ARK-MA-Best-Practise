# 豆包音频生成与语音合成

最近核对：2026-11-27。音频生成原文增加印尼语和瑞典语；三份 TTS 原文无变化。

四份 API 文档按“一页一文件”保留官方 Markdown 原文。本页是接入摘要，参数、限制和协议细节以各页原文为准。

| 本地文档 | 官方来源 | 输入与输出 |
| --- | --- | --- |
| [音频生成（HTTP）](audio-generation-http.md) | [官方页面](https://docs.volcengine.com/docs/doubao-voice/audio-generation-http?lang=zh) | 提示词，可结合参考音频或图片；非流式生成音频 |
| [单向流式语音合成（HTTP）](unidirectional-streaming-text-to-speech-http.md) | [官方页面](https://docs.volcengine.com/docs/doubao-voice/unidirectional-streaming-text-to-speech-http?lang=zh) | 一次性输入文本，HTTP Chunked 流式返回音频 |
| [单向流式语音合成（WebSocket）](unidirectional-streaming-text-to-speech-websocket.md) | [官方页面](https://docs.volcengine.com/docs/doubao-voice/unidirectional-streaming-text-to-speech-websocket?lang=zh) | 一次性输入文本，WebSocket 流式返回音频 |
| [双向流式语音合成（WebSocket）](bidirectional-streaming-text-to-speech-websocket.md) | [官方页面](https://docs.volcengine.com/docs/doubao-voice/bidirectional-streaming-text-to-speech-websocket?lang=zh) | 文本流式输入，音频流式输出，适合实时交互 |

## 鉴权：使用豆包语音 API Key

**这四个接口使用豆包语音控制台生成的 API Key，不直接使用方舟的 `ARK_API_KEY`。**

四份官方文档的请求头均要求 `X-Api-Key`，并明确指向同一个 [豆包语音控制台 → API Key 管理](https://console.volcengine.com/speech/new/setting/apikeys?projectName=default.)。接口地址均在 `openspeech.bytedance.com`。

| 项目 | 接入方式 |
| --- | --- |
| 获取密钥 | 在豆包语音新版控制台创建 API Key |
| 传入密钥 | HTTP 请求或 WebSocket 握手的 `X-Api-Key` 请求头 |
| 本地环境变量 | 建议单独命名为 `DOUBAO_VOICE_API_KEY`；这是本地配置约定，不是服务端字段 |
| 方舟密钥 | `ARK_API_KEY` 继续用于方舟 API；不要把方舟生成的密钥直接填入这里 |
| 旧版兼容 | 音频生成和 WebSocket 文档另列旧版鉴权参考；音频生成文档说明旧版使用 `X-Api-App-Id` + `X-Api-Access-Key` |

新接入按新版 `X-Api-Key` 方式配置。旧版参数、示例和迁移说明见 [官方旧版控制台鉴权参考](https://docs.volcengine.com/docs/6561/2534847?lang=zh)。密钥通过环境变量或配置文件注入，不写入源码或文档。

## 接口与模型选择

| API | 地址 | 模型选择 |
| --- | --- | --- |
| 音频生成 | `POST https://openspeech.bytedance.com/api/v3/tts/create` | 请求体 `model: "seed-audio-1.0"` |
| HTTP 单向 TTS | `POST https://openspeech.bytedance.com/api/v3/tts/unidirectional` | 请求头 `X-Api-Resource-Id` |
| WebSocket 单向 TTS | `wss://openspeech.bytedance.com/api/v3/tts/unidirectional/stream` | 握手请求头 `X-Api-Resource-Id` |
| WebSocket 双向 TTS | `wss://openspeech.bytedance.com/api/v3/tts/bidirection` | 握手请求头 `X-Api-Resource-Id` |

三种 TTS 接口的 `X-Api-Resource-Id` 可选：

- `seed-tts-2.0`：豆包语音合成 2.0，使用对应预置音色。
- `seed-icl-2.0`：豆包声音复刻 2.0，使用已克隆的音色。

TTS 的请求体 `req_params.model` 与上述资源 ID 是不同字段。官方文档将其默认值列为 `seed-tts-2.0-standard`，说明仅在使用复刻音色时需指定，指定后不支持语音指令 `context_texts`；具体约束见各接口原文。

## 视频旁白接入要点

已有完整讲稿时，可先用 HTTP 单向流式 TTS；输入仍是一次完整文本，把返回的音频流保存为文件即可用于后续剪辑。

- **字幕时间戳**：这三份当前 TTS 文档提供 `req_params.audio_params.enable_subtitle: true`，返回字级别时间戳，仅支持中文和英文。应使用实际返回时间生成 SRT 与安排镜头，不按字数估算。
- **语音指令**：TTS 的 `context_texts` 可用于控制演绎；留意音色和模型版本约束，以及 `additions` 要求传入 JSON 序列化字符串的说明。
- **音频生成**：`seed-audio-1.0` 按提示词生成定制音频，支持参考音频和图片，单次最长 120 秒；人声、音效等需求的具体写法与限制见原文。
- **实时交互**：需要边生成文本边播放时，再选双向 WebSocket，并遵守连接、会话和事件协议。

字幕参数应以本目录对应接口为准；不要把旧接口的 `enable_timestamp` 限制套用到这里的 `enable_subtitle`。

## 更新

在仓库根目录执行（Python 3.9+，无额外依赖，无需语音 API Key）：

```bash
python3 common/scripts/sync_seed_docs.py --category doubao-voice
```

来源及官方 Markdown 地址登记在 [sources.json](../sources.json)。脚本先抓取并验证所选全部页面，再写入；原文只补来源信息、修正网页相对链接，代码示例保留原样。

[返回文档索引](../README.md)
