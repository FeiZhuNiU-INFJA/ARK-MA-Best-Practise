# 确定性合成

凡需编写或修改画面代码，先完成[代码画面的参考流程](routes.md#代码画面的参考流程)，再实现对应镜头或图层。

复制脚本至工程 scripts/，将实际 Noto CJK 或授权字体放入 assets/，写相对路径 edit.json。

```bash
python scripts/compose.py edit.json final.mp4
```

compose.py 归一化尺寸和帧率，按源时钟、确切帧数和时间线连接素材，叠加由 Chromium 排版的透明文字层，并按音轨约束处理混音。需要追踪图形、精确商品动画时可生成相应图层。用户要求声音时补入真实音轨。

横版转竖版时先按最终画幅预览；当前合成器会放大并居中裁切，主体偏侧或接触点出框时先做有意图的重构图。字幕使用实际字体，对照讲稿复核混排、数字与单位，在最密帧查看是否挡住动作。

镜头计划记录镜头目标、动作方向和排版位置。最终交付目录放正式文件，中间候选保留在工程或独立子目录。保留生成来源和任务 ID，凭据、签名链接和私有日志留在控制器。

## 成片与完整交付包

### 默认成片快速验收

```bash
python "$SKILL_DIR/scripts/measure.py" final.mp4 manifest.json quick-check.json --quick
```

一次命令检查容器规格、H.264 / yuv420p、画幅、帧率、时长和应有音轨，并用开头、中段、结尾的实际帧生成 `quick-check.jpg`。静音要求遇到已有音轨时扫描音频确认。看一次合图，结合已审核素材、实际时间线和用户明确要求决定是否交付；测量和合图留在工作目录。默认将成片复制到 `$A2V_OUTPUT_DIR/final.mp4`，核对实际文件非空，使用 `<display>` 指向该输出路径。

在定稿对应时间点回看 brief.objective 和关键镜头的 purpose。例如“放票之后才发现窗内无人”，就从放票前连播到反应停顿，观察椅子第一次可辨的时刻以及纸票触盘的声音。把时间点、实际观察和需要修的镜头写入已有审片记录。

必需语音、关键状态和代表材质按[定稿局部复核](focused-review.md)检查实际编码片段。抽样有疑点时先定位时间点，只看相关画面或试听对应短段。包装字样等需要看清时打开原尺寸帧。已有证据可说明用户要求时直接复用。仍需工具辅助时，对疑点选择 `review_media` 或 `review_reference`，优先使用从定稿截取的短段并记录全片时间偏移。抽帧或降帧率的代理需保留原素材入点和源帧映射；变帧率输入按真实 PTS 查回。用户点名要听到一次点击时，把画面实际接触帧与最终混音里的瞬态对应，记录要求的事件数和实际覆盖数。加速、换序、局部导出后从编码成片核对，检查项返回零个事件则仍待核。

疑似闪帧或接触错位时，在切点两侧逐帧看原尺寸画面；2 fps 的语义抽样可能错过短动作。静止或静音检测命中时，结合讲稿和时间线区分有意落版与意外中断。用户指定响度或真峰目标时对最终编码音轨测量，普通有声片的快速检查仅确认音轨及编码。只修影响用户明确要求或正常播放的问题，修后复验受影响项。不例行运行全片语义审查、全文评分或完整解码。

### 完整工程包与指定详审

用户明确要求全片音画审查或技术全检时，按用户指定范围执行。完整工程包用完整测量及审片流程。用定稿调用 `review_media`，有已确认的身份参考时调用 `review_reference`。

```bash
python scripts/measure.py final.mp4 manifest.json verification.json --sheet contact-sheet.jpg
python scripts/review_contract.py quality-review.json final.mp4
```

- 用户明确要求分镜、工程文件或可复现素材时，登记完整交付包。包括 `final.mp4`、`storyboard.png`、`contact-sheet.jpg`、`manifest.json`、`verification.json`、`quality-review.json`、`source.zip`、`delivery.json`。审核报告使用六维评分和时间点证据，回执记录非空文件及 SHA-256。离线包使用相对路径，包含实际使用的媒体、脚本、字体、编辑数据、重放命令以及适用的网格、材质和渲染源。完整工程先在沙箱提交剪辑、审查定稿，再用 `studio.py export_evidence` 导出证据至 `verification.json` 的 `production_evidence`。缺少强制证据时记录实际状态及待解决问题。
