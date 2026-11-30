# WebGL赋能与短视频转场

真实镜头接点默认做短转场：同向运动可短推移，动作过框可遮挡揭示，构图接近可轻叠化，过暗处或实色遮挡才走过色。高节奏镜间先试0.15–0.35秒；片尾先给信息停留，最后约0.35–0.65秒短收，依表演和用户时长调整。只有瞬发动作、揭晓、口型或刻意反差确实靠瞬切更清楚时，才选硬切并说明。源内已有真实交接且满足节奏时直接复用，不重复处理。动效不覆盖开头核心动作、商品正面、口型或字幕。

新增`easing`支持`linear/smooth/ease_in/ease_out`，原模式缺省`linear`，以下新模式缺省`smooth`。规格的画幅、fps、count、真实`source_bindings`不变。`fade_in`仅传`to_frames`，`fade_out`仅传`from_frames`，`matte_srgb`是0–1范围的RGB三项，缺省为黑；仍用同一局部输出窗。`dip_color`需要双源，`dip_frame`指定从0算起的内部实色帧（不能是首尾），两侧独立计时。`match_push`需要双源，`direction=left/right/up/down`是画面朝向，用同一曲线联动两帧组。新模式精确输出两端源图或实色，单源模式不伪造第二路真实素材。记录缓动、方向、实色帧和输出hash。

方法来源（均为独立复现，未引入运行依赖）：[Motion Canvas 淡入和联动推移，MIT](https://github.com/motion-canvas/motion-canvas/tree/7b91435c301d530351dcf5ebb91dd139c002e405/packages/core/src/transitions)；[GL Transitions FadeColor，gre，MIT](https://github.com/gl-transitions/gl-transitions/blob/eb1b3fe569d133eab4c15cb3eeb5ede7ae7329bc/transitions/FadeColor.glsl)。

当前完整工程另支持brush_reveal（静态空间噪声的短刷揭）、bokeh_dissolve（亮部加权圆盘散焦再恢复）与bloom_dissolve（克制亮部扩散叠化）。纸张/工艺可选brush，花香/水汽/柔和空间可选bokeh，材料亮部交接可选bloom；知识因果多用短方向/遮罩，生活对白多用切或轻fade。选择由内容、真实源handle和受保护表演决定，不每镜遍历效果。效果读取实际双源像素，代码底片也适用。

bloom以真实源亮部决定揭示顺序，只对高亮采样生成少量同色扩散；阴影延后交接，不加全屏白雾。bokeh中段会散焦，通常只用于不需要读字的短氛围桥，≤0.4秒不是强制时长而是设计上限建议；有口型、关键动作或必须读的概念时选切、方向揭示或轻fade。字幕和关键字在源画面转场后制作，不能一起模糊。实际效果需观察本次源画面，工程名与端点通过不证明适配。

屏幕shader可处理真正的底片像素：轻波纹、局部折射、光带揭示、亮度遮罩、方向擦入、径向揭示和小幅变焦。先确定变化与故事的关系，例如开门遮挡接下一空间、开罐圆形接聚会俯拍、一次选择被边框收住。高节奏通常保0.15–0.35秒交接，具体时长来自本次动作与源handle，不能用长叠化补内容。

透明光线不读取底片时只是一层图形，不能称已做折射、模糊或扭曲。需要完整画面效果时，消费实际底片源帧、真实源范围与哈希；本次两侧有效窗经过明确的源到目标映射后输出同尺寸同fps的连续帧。人脸区域谨慎使用变形，短转场不要把连续嘴型拆开或重置动作状态。

[完整转场工程](../examples/webgl-video-transition.html)读取工程根`transition.json`：

```json
{
  "width":1920,"height":1080,"fps":"60/1","count":18,
  "mode":"directional_wipe",
  "from_frames":["assets/from/000000.png"],
  "to_frames":["assets/to/000000.png"],
  "source_bindings":[{"asset_id":"a","path":"本次真实源","sha256":"实际哈希"}]
}
```

这里仅示意字段，正式from_frames/to_frames各有count个真实URL，且每帧为目标尺寸。source_bindings登记两侧实际视频、源范围与抽帧/重采样回执，不填假哈希。工程完整await所有图片decode后ready，renderFrame只上传指定帧图像并从frame计算进度，支持crossfade/directional_wipe/radial_reveal/luma_wipe/soft_zoom。首末帧分别为A/B，不使用自动播放video、墙钟seek或未完成的requestVideoFrameCallback。

处理RGB时先按sRGB传递函数转线性，再混合，最后编码为sRGB；遮罩进度和透明度是数据，不做gamma。UV翻转、像素中心和宽高比显式处理，细边用实际像素宽度抗锯齿。progress到端点须准确给源图，不继续扭曲。noise/dissolve固定空间种子，不在每次寻帧重新随机。

转场输出按正文正常capture_browser用browser_webgl/h264完整捕获；该资产是无声画面处理，不是一段新拍的故事。替换的目标窗与原主时间线相同，不能把两段各18帧相加后额外增长片长。源handle覆盖转场，shot独占窗仍连续，assembly.transitions另记额外源消费。普通透明边框则走RGBA，不能把不透明转场冒充透明层。

声音与shader分开：保Seedance原生对白、现场声和原时钟；旁白有独立主声窗。视觉crossfade不自动acrossfade整条声音，不消掉开罐瞬态，也不叠说两个人物句。先按明确映射组织完整声音底片，再由视频层或正常末处理消费；效果资产本身无音轨。

方法研读来自gl-transitions的Fade、DirectionalWipe、CircleOpen、CrossWarp及LumaWipe，以及Three.js的ShaderMaterial/OutputPass。固定commit、实际研读范围和许可登记于本技能`sources/git-video-effects-adoption.json`。示例是独立实现，不安装或调用第三方技能；WebGPU/TSL不当作当前WebGL接口使用。
