# 旁白与前端动画

凡需编写或修改画面代码，先完成[代码画面的参考流程](routes.md#代码画面的参考流程)，再实现对应镜头或图层。

从传播目的确定信息形式。操作与结果能从录屏和标注看清时，可用画面独立讲解；画面难以表达的因果关系可用解说串联。优先遵循用户对旁白、原声或静音的要求。尊重字幕意图。信息型影片的界面与文字可用 HTML/CSS/SVG/JS 和 Chromium，实际素材、生成画面或 [Three.js 三维画面](three.md) 可作为独立图层。

## 让观众看见解释发生在哪里

先找出观众最容易猜错的一步。录屏教程若要教“撤销发布”，保留让人认得当前位置的导航，再在点击时引视线到按钮，停到状态变化可读。机制动画若要解释电池如何脱离车身，可固定侧剖机位，让托盘抬升、锁销退出、电池下降共享一个空间参照。需要讲深度时再换视角。数学推导沿用同一变量的记号和颜色；数据对比保留可比较的刻度、单位与时间范围，给要比较的两项足够的同屏时间。

挑解释最密的一段按交付画幅正常播放一次。听到“锁已打开”时能否指到锁销？如果箭头已飞向下一个部件，延后标注；如果还要遍寻整页，收紧取景或降低次要元素对比。看完让观众可以复述因果，或照着画面在界面上重做操作。

## 脚本、语音和时间

按观众要解决的问题组织内容。例如，换电站原理可以跟随电池从解锁到装回的过程；排障教程可以从屏幕上的报错讲到如何确认修复。需要解说时写适合朗读的短句，论点可核对。字幕配合旁白，避免大段重复。实测语音后定镜头时长，安排片头片尾余量。不要为凑片长在剪辑时截断或强行加速。

出镜讲解沿用[镜内对白路线](routes.md)，保留原生有声表演或用定稿音频驱动。采用原生对白时，剪辑用 `role="dialogue"` 和对应的 `shot_id` 绑定源镜头。以下为独立合成画外旁白的步骤。

在工程保存 speech-request.json，含实际纯文本讲稿、豆包音色和可选语气控制。用 basename、SHA 和 output_prefix 调用 `studio.py synthesize_speech`。中文默认音色为 zh_female_vv_uranus_bigtts。在返回的本地路径登记真实 TXT、MP3、语音收据及可用 SRT、字级时间戳。以工具返回的规范 TXT 哈希为准。日本语等非中英文字幕用真实外部对齐证据。参数、参考与声音组合见 [豆包语音与音频](doubao-audio.md)。

语音边界采用豆包实际 `sentence.words`。按 `audio.start_frame/fps + (source_cue_time-source_start)/playback_rate` 映射到剪辑轨。用真实句段安排字幕和镜头，正常采用 playback_rate=1。修改语速时改讲稿或 TTS 请求，重新实测。旁白放独立轨，音乐可 duck_under ["narration","dialogue"]。

**数据图表。** 将指标绑定到源表的行、列、单位和统计窗口，区分实测、预测与示意数据。确定显示精度后，回查一个普通标签和极值标签；比较镜头还要核对两组口径。来源只给了风格样图时，向用户取得数据或在画面中标明示意。

## 前端渲染

通过挂载获取 SKILL_DIR。首次提交使用 `html_browser` 的计划前，在工程目录执行实际预检，把生成的 JSON 留在工程中，并对实际文件计算 SHA-256。`presentation.renderer.preflight_asset_id` 指向 `assets` 中的预检资产，条目记录工程内的实际 `path` 和发布文件的 `sha256`（64 位小写十六进制）。如果发布文件名与工程文件名不同，在条目中填写 `published_basename`。提交计划时的顶层 `sha256` 单独取自发布后的计划 JSON。

```bash
python3 "$SKILL_DIR/scripts/render_frontend.py" doctor --output browser.json &&
  cp browser.json "${A2V_OUTPUT_DIR:-/mnt/session/outputs}/browser.json" &&
  sha256sum "${A2V_OUTPUT_DIR:-/mnt/session/outputs}/browser.json"
```

完整渲染前检查代表帧和片段。

```bash
python3 "$SKILL_DIR/scripts/render_frontend.py" preview --html index.html --frame 120 --total-frames 1440 --output preview.png
python3 "$SKILL_DIR/scripts/render_frontend.py" render --html index.html --frames 144 --start-frame 0 --total-frames 1440 --workers 4 --output assets/scene-1.mp4
```

HTML 定义 async window.renderFrame(frame, context)，context 有 fps、width、height、totalFrames。每帧根据 frame/fps 重算可见状态，暂停和 seek CSS/Web Animations。避开定时器、Date.now、增量 append/toggle 与非固定随机。视频显式定位并等解码。预演可选字幕最密、界面高亮切换的一小段，以目标画幅检查中文断行、数字和按钮遮挡。单帧预览正确但分段后画面重复时，核查每段是否使用全片帧坐标和相同的 totalFrames。可复制 frame-utils.js 到工程，离线源码引用相对路径。

多层 UI 交接时，从旧层淡出到新层完整出现渲染一小段，检查交接帧前后是否仍有承载信息的图层。两端帧都正确时，中途也可能露出空底。

工程根目录放 index.html，使用本地字体或文档注明 Noto CJK，渲染期间不访问 CDN、远程字体或在线接口。渲染器检查外部请求、反向 seek、帧数和编码，写 output.mp4.render.json，记录浏览器与源码哈希。视频资产标记 source="html_browser" 并登记收据。各叙事段有层级和镜头信息，先做一段带实际语音的预览。

## 传播契约

制作计划使用 presentation_version=1，实际制作方案由独立策略审查。先在计划注册预期资产，采用前补已哈希的实际产物和收据。

```json
{
  "presentation_version": 1,
  "presentation": {
    "format": "narrated_explainer",
    "narration": {
      "mode": "required", "source": "tts", "provider": "doubao_tts",
      "script_asset_id": "narration_text", "speech_asset_ids": ["narration_audio"],
      "captions_mode": "burned_in", "captions_asset_ids": ["narration_srt"],
      "receipt_asset_ids": ["narration_receipt"]
    },
    "renderer": {
      "backend": "html_browser", "reason": "界面和文字准确，动画用于解释",
      "preflight_asset_id": "browser_preflight", "entry_asset_id": "frontend_entry",
      "receipt_asset_ids": ["scene1_render_receipt"]
    }
  }
}
```

多角色使用 script_asset_ids。供应语音或原生语音用 source=provided/native，真实登记文本和音频。无旁白时用 narration.mode=none，在 reason 说明哪些动作、画面或标注承担讲解，或记录用户的声音要求。若填写 user_opt_out_quote，须引用 brief.original_request 中的原话。captions_mode 按需使用 burned_in、sidecar 或 none。

软件演示先从实际界面量取目标控件、光标或点击区域，用真实旁白里的关键词安排状态变化。例如在“导出完成”说出口时，画面应已显示已完成状态；复查竖版裁切后仍能同时看清按钮、反馈和字幕。过长的译句回到讲稿精简，保留用户指定的参数和操作词。

配音作为 audio_tracks 的 narration/dialogue，路径、asset_id 和实测帧数需匹配。按要求放入完整话语。commit_edit 前确认工程内全部收据及选用素材可读取。工程包含入口、全部渲染输入、语音、讲稿、字幕、收据与 REPLAY.md。

渲染产物（如 MP4）登记为素材。renderer.receipt_asset_ids 只填实际 JSON 收据；无需提交渲染收据的本地路线可以留空。使用前端渲染时按前端规范保留预检和逐段渲染收据。

默认成片按[定稿局部复核](focused-review.md)从编码音轨试听最后一句及剪口，核对预期词尾和实际字幕。完整交付包的 quality-review.json 另加 narration_review:{speech_present,script_checked,captions_checked,method,observations:[{time_seconds,heard_excerpt,finding}]}。用实际审核和可听证据核对真实讲话及字幕对齐。必需旁白缺失、错位时阻止交付。

先写一道观众看完应能回答的问题，再找到给出答案的画面。软件演示有真实录屏时从[源片](reediting.md)选操作和结果；已有 React 工程或需要多版图卡时进入[Remotion](remotion.md)。章节重渲后复核必讲点、可读标签和实际发声。
