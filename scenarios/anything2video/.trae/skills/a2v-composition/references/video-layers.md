# 真实视频层、画中画与叠化

实际源画面波纹或色差结果`a2v.surface-result/1`也按真实视频层消费：直接用回执video_path/video_sha256，source_fps=canvas.fps、source_local_frames=[0,count)对象、target_frames=原处理目标窗、rect_px=[0,0,width,height]、fit=cover、opacity=1、rate=1/1，audio_policy=discard_layer_preserve_base。surface的RGB源帧不是RGBA，不能塞进rgba_sequence。先全屏处理源片，再覆盖主标题、标签与图卡，逐句人物字幕最后由code2video烧录；保原生音频包，不能把无声surface片替换整片声音。源保护区保原像素，透明保护区清alpha，两者各自核验。

精美广告和能力展示先读本目录[设计交接](design-handover.md)，按实际动作与观看锚点选择接点，主标题、字幕和双画面分别留可读空间。

叠层应带来可说清的信息：人物正在使用时显出细节，前后效果并列，或同一形状从生活片过渡到模型。细线、环形粒子和无用途光扫不能单独证明叠层有价值。Seedance2.5返回的真实片可以做视频层，不能把生成job设想当可用视频。

正常入口为本目录上一级`scripts/apply_overlays.py --stack <真实stack.json> --output-dir <未占用版本目录>`。原`a2v.overlay-stack/1`的straight RGBA合同继续有效。`a2v.overlay-stack/2`增加真实视频源，两种层可以混排，底片与最终规格仍用目标时钟。

```json
{
  "contract_version": "a2v.overlay-stack/2",
  "base_video": "/本任务/clips/base.mp4",
  "base_sha256": "实际hash",
  "canvas": {"width":1920,"height":1080,"count":1800,"fps":"60/1"},
  "layers": [{
    "layer_id":"detail", "source_kind":"video",
    "video_path":"/本任务/clips/detail.mp4", "video_sha256":"实际hash",
    "source_fps":"24/1", "source_local_frames":{"start":0,"end":72},
    "rate":"1/1", "target_frames":{"start":300,"end":480},
    "rect_px":[1120,90,1840,630], "fit":"cover", "opacity":1.0,
    "fade_in_frames":12, "fade_out_frames":12, "z_order":1,
    "audio_policy":"discard_layer_preserve_base"
  }]
}
```

以上路径/hash只是合同说明，正式输入全部换成回执中的实际值。rect_px是目标画布[x0,y0,x1,y1]；cover裁切填充，contain保持比例并透明留边。source_fps是真实CFR；源秒长除rate须精确等于目标窗秒长。不把24fps片以60fps速度播放。rgba_sequence层继续用frame_manifest/manifest_sha256/source_local_frames/target_frames，尺寸与fps保持旧合同要求。

全屏层的fade_in_frames/ fade_out_frames形成真实alpha叠化。通常让两侧有效画面有0.15–0.35秒重叠，明确过渡在讲什么；无动机的长叠化会增加拖沓。半屏/画中画使用足够尺寸，字幕和商品关键部位在设计时避让。普通视频没有人物抠像alpha，不声称已经自动抠人或位于人物后方；此入口不做mask推断。

计划coverage是时间覆盖，full_video仅表示[0,total_frames)全片连续；局部时间窗的全屏视频仍为partial，几何铺满由rect_px=[0,0,width,height]表达。底片主时间线不因此重复镜头或缩短总帧数。

本入口丢弃视频层原声并逐包保持底片音轨。需层中对白时先按显式音频事件混入底片，再贴视觉层；不能默认混两份对白或将原声覆盖。输出result.json给实际视频路径/hash、源绑定、几何、alpha窗、完整解码和音频包一致证据。视觉可辨性、遮挡和叠化动机须实际观察，不由技术通过自动得出。
